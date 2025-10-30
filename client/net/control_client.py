"""
Control client for TCP communication with server.
"""

import asyncio
import json
import structlog
from typing import Optional

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from client.config import Config
from client.ui.main_window import MainWindow
from common.protocol import TCPFramer
from common.schemas import MessageType, LoginMessage, ChatMessage

logger = structlog.get_logger()


class ControlClient:
    """TCP control client for server communication."""
    
    def __init__(self, config: Config, main_window: MainWindow):
        self.config = config
        self.main_window = main_window
        self.reader: Optional[asyncio.StreamReader] = None
        self.writer: Optional[asyncio.StreamWriter] = None
        self.client_id: Optional[str] = None
        self.running = False
        
        # Connect signals (but don't handle video/audio here - manager does that)
        self.main_window.signals.login_requested.connect(self._on_login_requested)
        self.main_window.signals.chat_message_sent.connect(self._on_chat_message)
    
    async def start(self):
        """Start the control client."""
        self.running = True
        
        # Connect to server
        try:
            self.reader, self.writer = await asyncio.open_connection(
                self.config.server.host,
                self.config.server.control_port
            )
            logger.info("Connected to server", host=self.config.server.host)
            
            # Start message receiver
            await self._receive_messages()
        
        except Exception as e:
            logger.error("Failed to connect to server", error=str(e))
            self.main_window.status_bar.showMessage(f"Connection failed: {e}")
    
    async def stop(self):
        """Stop the control client."""
        self.running = False
        if self.writer:
            # Send logout
            if self.client_id:
                logout_msg = json.dumps({"type": MessageType.LOGOUT.value}).encode("utf-8")
                framer = TCPFramer()
                self.writer.write(framer.encode(logout_msg))
                await self.writer.drain()
            
            self.writer.close()
            await self.writer.wait_closed()
    
    async def _receive_messages(self):
        """Receive and process messages from server."""
        framer = TCPFramer()
        buffer = b""
        
        try:
            while self.running:
                data = await self.reader.read(4096)
                if not data:
                    break
                
                buffer += data
                
                # Process complete messages
                while True:
                    message_data, buffer = framer.decode(buffer)
                    if message_data is None:
                        break
                    
                    await self._process_message(message_data)
        
        except Exception as e:
            logger.error("Error receiving messages", error=str(e))
        finally:
            await self.stop()
    
    async def _process_message(self, message_data: bytes):
        """Process a received message."""
        try:
            data = json.loads(message_data)
            msg_type = MessageType(data.get("type"))
            
            if msg_type == MessageType.LOGIN_OK:
                self.client_id = data.get("client_id")
                username = data.get("username", "Unknown")
                users = data.get("users", [])
                self.main_window.on_login_success(self.client_id, username)
                self.main_window.on_users_updated(users)
            
            elif msg_type == MessageType.PRESENCE:
                users = data.get("users", [])
                self.main_window.on_users_updated(users)
            
            elif msg_type == MessageType.CHAT:
                from_user = data.get("from_user", {}).get("username", "Unknown")
                message = data.get("message", "")
                self.main_window.on_chat_message(from_user, message)
            
            elif msg_type == MessageType.PRESENTER_GRANTED:
                self.main_window.on_presenter_granted()
            
            elif msg_type == MessageType.PRESENTER_REVOKED:
                self.main_window.on_presenter_revoked()
            
            else:
                logger.debug("Unhandled message type", type=msg_type)
        
        except Exception as e:
            logger.error("Error processing message", error=str(e), exc_info=True)
    
    def _on_login_requested(self, username: str):
        """Handle login request from UI."""
        if not self.writer:
            # Need to connect first
            asyncio.create_task(self.start())
            return
        
        login_msg = LoginMessage(username=username)
        framer = TCPFramer()
        framed = framer.encode(login_msg.to_json())
        self.writer.write(framed)
        asyncio.create_task(self.writer.drain())
    
    def _on_chat_message(self, message: str):
        """Handle chat message from UI."""
        if not self.writer or not self.client_id:
            return
        
        chat_msg = json.dumps({
            "type": MessageType.CHAT.value,
            "message": message
        }).encode("utf-8")
        
        framer = TCPFramer()
        framed = framer.encode(chat_msg)
        self.writer.write(framed)
        asyncio.create_task(self.writer.drain())
    
    def send_av_state(self, video_enabled: Optional[bool] = None, audio_enabled: Optional[bool] = None):
        """Send AV state update."""
        if not self.writer or not self.client_id:
            return
        
        # Get current state from main window if not provided
        if video_enabled is None or audio_enabled is None:
            # We'd need to track state, for now just send what's provided
            pass
        
        av_state = {}
        if video_enabled is not None:
            av_state["video_enabled"] = video_enabled
        if audio_enabled is not None:
            av_state["audio_enabled"] = audio_enabled
        
        if not av_state:
            return
        
        av_state["type"] = MessageType.AV_STATE.value
        msg = json.dumps(av_state).encode("utf-8")
        
        framer = TCPFramer()
        framed = framer.encode(msg)
        self.writer.write(framed)
        asyncio.create_task(self.writer.drain())

