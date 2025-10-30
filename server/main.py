"""
Main server application entry point.
"""

import asyncio
import sys
import yaml
import structlog
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).parent.parent))

from server.config import load_config
from server.control import ControlServer
from server.video_udp import VideoUDPServer
from server.audio_udp import AudioUDPServer
from server.screen_tcp import ScreenTCPServer
from server.files_tcp import FilesTCPServer


logger = structlog.get_logger()


class CollaborationServer:
    """Main server coordinator."""
    
    def __init__(self, config_path: Optional[str] = None):
        self.config = load_config(config_path)
        self.control_server: Optional[ControlServer] = None
        self.video_server: Optional[VideoUDPServer] = None
        self.audio_server: Optional[AudioUDPServer] = None
        self.screen_server: Optional[ScreenTCPServer] = None
        self.files_server: Optional[FilesTCPServer] = None
        self.running = False
    
    async def start(self):
        """Start all server components."""
        logger.info("Starting collaboration server", config=self.config)
        
        # Create file storage directory
        storage_path = Path(self.config.files.storage_path)
        storage_path.mkdir(parents=True, exist_ok=True)
        
        # Initialize servers
        self.control_server = ControlServer(self.config)
        self.video_server = VideoUDPServer(self.config, self.control_server)
        self.audio_server = AudioUDPServer(self.config, self.control_server)
        self.screen_server = ScreenTCPServer(self.config, self.control_server)
        self.files_server = FilesTCPServer(self.config, self.control_server)
        
        # Start servers
        await self.control_server.start()
        await self.video_server.start()
        await self.audio_server.start()
        await self.screen_server.start()
        await self.files_server.start()
        
        self.running = True
        logger.info("Server started successfully")
    
    async def stop(self):
        """Stop all server components."""
        logger.info("Stopping server...")
        self.running = False
        
        if self.files_server:
            await self.files_server.stop()
        if self.screen_server:
            await self.screen_server.stop()
        if self.audio_server:
            await self.audio_server.stop()
        if self.video_server:
            await self.video_server.stop()
        if self.control_server:
            await self.control_server.stop()
        
        logger.info("Server stopped")


async def main():
    """Main entry point."""
    # Setup logging
    import logging
import utils.transport
import utils.session
    logging.basicConfig(level=logging.INFO)
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer()
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )
    
    # Load config
    config_path = sys.argv[1] if len(sys.argv) > 1 else None
    
    # Create and start server
    server = CollaborationServer(config_path)
    
    try:
        await server.start()
        logger.info("Server is running. Press Ctrl+C to stop.")
        
        # Keep running
        while server.running:
            await asyncio.sleep(1)
    
    except KeyboardInterrupt:
        logger.info("Received shutdown signal")
    except Exception as e:
        logger.error("Server error", error=str(e), exc_info=True)
    finally:
        await server.stop()


if __name__ == "__main__":
    asyncio.run(main())

