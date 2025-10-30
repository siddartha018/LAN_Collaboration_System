"""
TCP Control Server for session management, chat, and coordination.
"""

import asyncio
import json
import structlog
from typing import Dict, Optional
from datetime import datetime
import uuid

from .config import Config
from .models import Session, ClientConnection, FileInfo
from common.protocol import TCPFramer
from common.schemas import (
    MessageType, LoginMessage, LoginOkMessage, ChatMessage,
    PresenceMessage, Message, User as UserSchema
)


logger = structlog.get_logger()


class ControlServer:
    """TCP control server for handling client connections and coordination."""
    
    def __init__(self, config: Config):
        self.config = config
        self.session = Session(room_id=config.session.room_id)
        self.connections: Dict[str, ClientConnection] = {}
        self.chat_history: list[ChatMessage] = []
        self.files: Dict[str, FileInfo] = {}
        self.server: Optional[asyncio.Server] = None
        self.running = False
    
    async def start(self):
        """Start the control server."""
        self.server = await asyncio.start_server(
            self._handle_client,
            self.config.server.host,
            self.config.server.control_port
        )
        self.running = True
        logger.info(
            "Control server started",
            host=self.config.server.host,
            port=self.config.server.control_port
        )
    
    async def stop(self):
        """Stop the control server."""
        self.running = False
        if self.server:
            self.server.close()
            await self.server.wait_closed()
        logger.info("Control server stopped")
    
    async def _handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        """Handle a new client connection."""
        client_addr = writer.get_extra_info("peername")
        logger.info("New client connected", address=client_addr)
        
        client_id = None
        framer = TCPFramer()
        buffer = b""
        
        try:
            while self.running:
                # Read data
                data = await reader.read(4096)
                if not data:
                    break
                
                buffer += data
                
                # Process complete messages
                while True:
                    message_data, buffer = framer.decode(buffer)
                    if message_data is None:
                        break
                    
                    # Process message
                    response = await self._process_message(
                        message_data, client_id, reader, writer
                    )
                    
                    # Update client_id if login successful
                    if response and client_id is None:
                        try:
                            msg_data = json.loads(response)
                            if msg_data.get("type") == MessageType.LOGIN_OK.value:
                                client_id = msg_data.get("client_id")
                        except:
                            pass
                    
                    # Send response if any
                    if response:
                        framed = framer.encode(response)
                        writer.write(framed)
                        await writer.drain()
        
        except Exception as e:
            logger.error("Client connection error", error=str(e), exc_info=True)
        finally:
            # Cleanup
            if client_id:
                await self._handle_disconnect(client_id)
            writer.close()
            await writer.wait_closed()
            logger.info("Client disconnected", client_id=client_id, address=client_addr)
    
    async def _process_message(self, message_data: bytes, client_id: Optional[str],
                               reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> Optional[bytes]:
        """Process a received message."""
        try:
            data = json.loads(message_data)
            msg_type = MessageType(data.get("type"))
            
            if msg_type == MessageType.LOGIN:
                return await self._handle_login(data, reader, writer)
            elif msg_type == MessageType.CHAT:
                return await self._handle_chat(data, client_id)
            elif msg_type == MessageType.AV_STATE:
                return await self._handle_av_state(data, client_id)
            elif msg_type == MessageType.PRESENTER_REQUEST:
                return await self._handle_presenter_request(data, client_id)
            elif msg_type == MessageType.PRESENTER_STOP:
                return await self._handle_presenter_stop(data, client_id)
            elif msg_type == MessageType.HEARTBEAT:
                return await self._handle_heartbeat(client_id)
            elif msg_type == MessageType.LOGOUT:
                await self._handle_disconnect(client_id)
                return None
            else:
                logger.warning("Unknown message type", type=msg_type)
                return None
        
        except Exception as e:
            logger.error("Error processing message", error=str(e), exc_info=True)
            return json.dumps({
                "type": MessageType.ERROR.value,
                "error": str(e)
            }).encode("utf-8")
    
    async def _handle_login(self, data: dict, reader: asyncio.StreamReader,
                           writer: asyncio.StreamWriter) -> bytes:
        """Handle login request."""
        username = data.get("username", "Anonymous")
        
        # Check room capacity
        if len(self.session.users) >= self.config.session.max_users:
            return json.dumps({
                "type": MessageType.LOGIN_ERROR.value,
                "error": "Room is full"
            }).encode("utf-8")
        
        # Create client ID
        client_id = str(uuid.uuid4())
        
        # Create user
        user = UserSchema(
            client_id=client_id,
            username=username,
            video_enabled=False,
            audio_enabled=False,
            is_presenter=False
        )
        
        # Add to session
        self.session.add_user(user)
        
        # Create connection
        conn = ClientConnection(
            client_id=client_id,
            username=username,
            reader=reader,
            writer=writer
        )
        self.connections[client_id] = conn
        
        # Create login response
        response = LoginOkMessage(
            client_id=client_id,
            room_id=self.session.room_id,
            users=self.session.get_all_users()
        )
        
        # Broadcast presence to others
        await self._broadcast_presence(exclude=client_id)
        
        logger.info("User logged in", client_id=client_id, username=username)
        return response.to_json()
    
    async def _handle_chat(self, data: dict, client_id: Optional[str]) -> Optional[bytes]:
        """Handle chat message."""
        if not client_id:
            return None
        
        user = self.session.get_user(client_id)
        if not user:
            return None
        
        message_text = data.get("message", "")
        if not message_text:
            return None
        
        # Create chat message
        chat_msg = ChatMessage(
            from_user=user,
            message=message_text
        )
        
        # Add to history
        self.chat_history.append(chat_msg)
        
        # Broadcast to all clients
        await self._broadcast_to_all(chat_msg.to_json())
        
        logger.info("Chat message", client_id=client_id, message=message_text[:50])
        return None
    
    async def _handle_av_state(self, data: dict, client_id: Optional[str]) -> Optional[bytes]:
        """Handle AV state update."""
        if not client_id:
            return None
        
        user = self.session.get_user(client_id)
        if not user:
            return None
        
        # Update user state
        user.video_enabled = data.get("video_enabled", False)
        user.audio_enabled = data.get("audio_enabled", False)
        
        # Broadcast state update
        await self._broadcast_presence()
        
        return None
    
    async def _handle_presenter_request(self, data: dict, client_id: Optional[str]) -> Optional[bytes]:
        """Handle presenter request."""
        if not client_id:
            return None
        
        success = self.session.set_presenter(client_id)
        if success:
            # Broadcast presenter grant
            await self._broadcast_to_all(json.dumps({
                "type": MessageType.PRESENTER_GRANTED.value,
                "client_id": client_id,
                "username": self.session.get_user(client_id).username
            }).encode("utf-8"))
            return None
        else:
            return json.dumps({
                "type": MessageType.ERROR.value,
                "error": "Failed to set presenter"
            }).encode("utf-8")
    
    async def _handle_presenter_stop(self, data: dict, client_id: Optional[str]) -> Optional[bytes]:
        """Handle presenter stop."""
        if not client_id:
            return None
        
        self.session.revoke_presenter(client_id)
        await self._broadcast_to_all(json.dumps({
            "type": MessageType.PRESENTER_REVOKED.value,
            "client_id": client_id
        }).encode("utf-8"))
        
        return None
    
    async def _handle_heartbeat(self, client_id: Optional[str]) -> Optional[bytes]:
        """Handle heartbeat."""
        if client_id and client_id in self.connections:
            self.connections[client_id].update_heartbeat()
        return json.dumps({"type": MessageType.HEARTBEAT.value}).encode("utf-8")
    
    async def _handle_disconnect(self, client_id: str):
        """Handle client disconnection."""
        if client_id in self.connections:
            del self.connections[client_id]
        self.session.remove_user(client_id)
        await self._broadcast_presence()
        logger.info("User disconnected", client_id=client_id)
    
    async def _broadcast_presence(self, exclude: Optional[str] = None):
        """Broadcast presence update to all clients."""
        presence = PresenceMessage(users=self.session.get_all_users())
        await self._broadcast_to_all(presence.to_json(), exclude=exclude)
    
    async def _broadcast_to_all(self, message: bytes, exclude: Optional[str] = None):
        """Broadcast message to all connected clients."""
        framer = TCPFramer()
        framed = framer.encode(message)
        
        disconnected = []
        for client_id, conn in self.connections.items():
            if exclude and client_id == exclude:
                continue
            if conn.writer and not conn.writer.is_closing():
                try:
                    conn.writer.write(framed)
                    await conn.writer.drain()
                except Exception as e:
                    logger.warning("Failed to send to client", client_id=client_id, error=str(e))
                    disconnected.append(client_id)
        
        # Cleanup disconnected clients
        for client_id in disconnected:
            await self._handle_disconnect(client_id)
    
    def register_udp_address(self, client_id: str, video_addr: Optional[tuple] = None,
                            audio_addr: Optional[tuple] = None):
        """Register UDP addresses for a client."""
        if client_id in self.connections:
            if video_addr:
                self.connections[client_id].udp_video_addr = video_addr
            if audio_addr:
                self.connections[client_id].udp_audio_addr = audio_addr
    
    def get_client_udp_addrs(self, exclude_client_id: Optional[str] = None) -> list[tuple]:
        """Get all client UDP addresses."""
        addrs = []
        for client_id, conn in self.connections.items():
            if exclude_client_id and client_id == exclude_client_id:
                continue
            if conn.udp_video_addr:
                addrs.append(conn.udp_video_addr)
        return addrs
    
    def get_client_audio_addrs(self, exclude_client_id: Optional[str] = None) -> list[tuple]:
        """Get all client audio UDP addresses."""
        addrs = []
        for client_id, conn in self.connections.items():
            if exclude_client_id and client_id == exclude_client_id:
                continue
            if conn.udp_audio_addr:
                addrs.append(conn.udp_audio_addr)
        return addrs
    
    def add_file(self, file_info: FileInfo):
        """Add a file to the available files list."""
        self.files[file_info.file_id] = file_info
    
    def get_file(self, file_id: str) -> Optional[FileInfo]:
        """Get file info by ID."""
        return self.files.get(file_id)

