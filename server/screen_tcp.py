"""
TCP Screen Sharing Server for relaying presenter screen/slides.
"""

import asyncio
import structlog
import json
from typing import Dict, Optional, Set

from .config import Config
from .control import ControlServer
from common.protocol import TCPFramer
from common.schemas import MessageType


logger = structlog.get_logger()


class ScreenTCPServer:
    """TCP server for screen sharing relay."""
    
    def __init__(self, config: Config, control_server: ControlServer):
        self.config = config
        self.control_server = control_server
        self.server: Optional[asyncio.Server] = None
        self.running = False
        
        # Track connections: client_id -> writer
        self.connections: Dict[str, asyncio.StreamWriter] = {}
        self.presenter_id: Optional[str] = None
    
    async def start(self):
        """Start the screen sharing TCP server."""
        self.server = await asyncio.start_server(
            self._handle_client,
            self.config.server.host,
            self.config.server.screen_port
        )
        self.running = True
        logger.info(
            "Screen TCP server started",
            host=self.config.server.host,
            port=self.config.server.screen_port
        )
    
    async def stop(self):
        """Stop the screen sharing TCP server."""
        self.running = False
        
        # Close all connections
        for writer in self.connections.values():
            try:
                writer.close()
                await writer.wait_closed()
            except:
                pass
        
        self.connections.clear()
        
        if self.server:
            self.server.close()
            await self.server.wait_closed()
        
        logger.info("Screen TCP server stopped")
    
    async def _handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        """Handle a screen sharing client connection."""
        client_addr = writer.get_extra_info("peername")
        logger.info("Screen sharing client connected", address=client_addr)
        
        framer = TCPFramer()
        buffer = b""
        client_id = None
        header_buffer = None
        
        try:
            while self.running:
                data = await reader.read(4096)
                if not data:
                    break
                
                buffer += data
                
                # Process complete frames
                while True:
                    frame_data, buffer = framer.decode(buffer)
                    if frame_data is None:
                        break
                    
                    # Try to parse as JSON header, otherwise it's image data
                    try:
                        header = json.loads(frame_data.decode("utf-8"))
                        if header.get("type") == MessageType.SCREEN_FRAME.value:
                            header_buffer = frame_data
                            # Wait for image data
                            continue
                    except (json.JSONDecodeError, UnicodeDecodeError):
                        # This is image data, relay it
                        if header_buffer:
                            await self._relay_frame(header_buffer, frame_data, writer)
                            header_buffer = None
        
        except Exception as e:
            logger.error("Screen sharing error", error=str(e), exc_info=True)
        finally:
            # Remove connection
            if client_id and client_id in self.connections:
                del self.connections[client_id]
            
            writer.close()
            await writer.wait_closed()
            logger.info("Screen sharing client disconnected", address=client_addr)
    
    async def _relay_frame(self, header_data: bytes, image_data: bytes, sender_writer: asyncio.StreamWriter):
        """Relay screen frame to all other clients."""
        framer = TCPFramer()
        
        # Relay to all connections except sender
        disconnected = []
        for client_id, writer in self.connections.items():
            if writer == sender_writer:
                continue
            
            if writer.is_closing():
                disconnected.append(client_id)
                continue
            
            try:
                # Send header
                writer.write(framer.encode(header_data))
                # Send image data
                writer.write(framer.encode(image_data))
                await writer.drain()
            except Exception as e:
                logger.warning("Failed to relay frame", client_id=client_id, error=str(e))
                disconnected.append(client_id)
        
        # Cleanup disconnected clients
        for client_id in disconnected:
            if client_id in self.connections:
                del self.connections[client_id]
    
    def register_connection(self, client_id: str, writer: asyncio.StreamWriter):
        """Register a client connection."""
        self.connections[client_id] = writer
        logger.debug("Registered screen sharing connection", client_id=client_id)
    
    def set_presenter(self, client_id: str):
        """Set the presenter."""
        self.presenter_id = client_id
    
    def remove_connection(self, client_id: str):
        """Remove a client connection."""
        if client_id in self.connections:
            del self.connections[client_id]
        if self.presenter_id == client_id:
            self.presenter_id = None

