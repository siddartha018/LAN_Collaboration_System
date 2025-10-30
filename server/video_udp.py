"""
UDP Video Server for relaying video streams.
"""

import asyncio
import structlog
from typing import Dict, Optional

from .config import Config
from .control import ControlServer
from common.protocol import UDPPacketHeader


logger = structlog.get_logger()


class VideoUDPServer:
    """UDP server for video stream relay."""
    
    def __init__(self, config: Config, control_server: ControlServer):
        self.config = config
        self.control_server = control_server
        self.transport: Optional[asyncio.DatagramTransport] = None
        self.running = False
        
        # Track stream addresses: stream_id -> (ip, port)
        self.stream_addresses: Dict[int, tuple] = {}
    
    async def start(self):
        """Start the UDP video server."""
        loop = asyncio.get_event_loop()
        self.transport, _ = await loop.create_datagram_endpoint(
            lambda: VideoProtocol(self),
            local_addr=(self.config.server.host, self.config.server.video_udp_port)
        )
        self.running = True
        logger.info(
            "Video UDP server started",
            host=self.config.server.host,
            port=self.config.server.video_udp_port
        )
    
    async def stop(self):
        """Stop the UDP video server."""
        self.running = False
        if self.transport:
            self.transport.close()
        self.stream_addresses.clear()
        logger.info("Video UDP server stopped")
    
    def handle_packet(self, data: bytes, addr: tuple):
        """Handle incoming video packet."""
        try:
            # Parse header
            header, payload = UDPPacketHeader.unpack(data)
            
            stream_id = header.stream_id
            
            # Register stream address if new
            if stream_id not in self.stream_addresses:
                self.stream_addresses[stream_id] = addr
                logger.debug("New video stream registered", stream_id=stream_id, addr=addr)
            
            # Broadcast to all other clients
            self._broadcast_to_others(data, addr)
        
        except Exception as e:
            logger.error("Error handling video packet", error=str(e), exc_info=True)
    
    def _broadcast_to_others(self, packet: bytes, sender_addr: tuple):
        """Broadcast packet to all other clients."""
        if not self.transport:
            return
        
        # Get all client UDP addresses except sender
        clients = self.control_server.get_client_udp_addrs()
        for addr in clients:
            if addr != sender_addr:
                try:
                    self.transport.sendto(packet, addr)
                except Exception as e:
                    logger.warning("Failed to send video packet", addr=addr, error=str(e))
    
    def remove_stream(self, stream_id: int):
        """Remove a video stream."""
        if stream_id in self.stream_addresses:
            del self.stream_addresses[stream_id]
            logger.info("Video stream removed", stream_id=stream_id)


class VideoProtocol(asyncio.DatagramProtocol):
    """Protocol handler for video UDP packets."""
    
    def __init__(self, server: VideoUDPServer):
        self.server = server
    
    def datagram_received(self, data: bytes, addr: tuple):
        """Handle received datagram."""
        self.server.handle_packet(data, addr)

