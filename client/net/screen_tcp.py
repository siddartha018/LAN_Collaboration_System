"""
TCP Screen Sharing Client for sending and receiving screen content.
"""

import asyncio
import json
import structlog
import numpy as np

from ..config import Config
from ..media.capture_screen import ScreenCapture
from common.protocol import TCPFramer
from common.schemas import MessageType

logger = structlog.get_logger()


class ScreenTCPClient:
    """TCP client for screen sharing."""
    
    def __init__(self, config: Config, client_id: Optional[str] = None):
        self.config = config
        self.client_id = client_id
        self.reader: Optional[asyncio.StreamReader] = None
        self.writer: Optional[asyncio.StreamWriter] = None
        self.running = False
        
        # Screen capture
        self.capture: Optional[ScreenCapture] = None
        self.capture_task: Optional[asyncio.Task] = None
        self.is_presenter = False
        
        # Frame callback for UI
        self.frame_callback: Optional[callable] = None
    
    async def start(self):
        """Start the screen sharing client."""
        if self.running:
            return
        
        self.running = True
        
        try:
            # Connect to server
            self.reader, self.writer = await asyncio.open_connection(
                self.config.server.host,
                self.config.server.screen_port
            )
            
            logger.info("Screen sharing client connected")
            
            # Start receiver task
            asyncio.create_task(self._receive_frames())
        
        except Exception as e:
            logger.error("Failed to start screen sharing client", error=str(e))
            self.running = False
            raise
    
    async def stop(self):
        """Stop the screen sharing client."""
        self.running = False
        
        if self.is_presenter:
            await self.stop_sharing()
        
        if self.capture_task:
            self.capture_task.cancel()
            try:
                await self.capture_task
            except asyncio.CancelledError:
                pass
        
        if self.writer:
            self.writer.close()
            await self.writer.wait_closed()
        
        logger.info("Screen sharing client stopped")
    
    async def start_sharing(self):
        """Start sharing screen (presenter only)."""
        if not self.is_presenter:
            logger.warning("Only presenter can start sharing")
            return
        
        if self.capture:
            logger.warning("Screen sharing already started")
            return
        
        try:
            self.capture = ScreenCapture(
                fps=self.config.media.video_fps // 3  # Lower FPS for screen sharing
            )
            
            # Start capture task
            self.capture_task = asyncio.create_task(self._capture_loop())
            
            logger.info("Screen sharing started")
        except Exception as e:
            logger.error("Failed to start screen sharing", error=str(e))
    
    async def stop_sharing(self):
        """Stop sharing screen."""
        if self.capture_task:
            self.capture_task.cancel()
            try:
                await self.capture_task
            except asyncio.CancelledError:
                pass
            self.capture_task = None
        
        if self.capture:
            self.capture = None
        
        logger.info("Screen sharing stopped")
    
    async def _capture_loop(self):
        """Loop for capturing and sending screen frames."""
        framer = TCPFramer()
        frame_time = 1.0 / self.capture.fps
        
        try:
            while self.running and self.is_presenter:
                start_time = time.time()
                
                # Capture frame
                jpeg_bytes = self.capture.capture_frame()
                
                if jpeg_bytes:
                    # Get frame info
                    frame_info = self.capture.get_frame_info()
                    
                    # Create frame message
                    message = {
                        "type": MessageType.SCREEN_FRAME.value,
                        "width": frame_info['width'] if frame_info else 0,
                        "height": frame_info['height'] if frame_info else 0,
                        "size_bytes": len(jpeg_bytes),
                        "timestamp": time.time()
                    }
                    
                    # Send header
                    header_json = json.dumps(message).encode("utf-8")
                    if self.writer:
                        self.writer.write(framer.encode(header_json))
                        # Send image data
                        self.writer.write(framer.encode(jpeg_bytes))
                        await self.writer.drain()
                
                # Frame rate limiting
                elapsed = time.time() - start_time
                sleep_time = max(0, frame_time - elapsed)
                if sleep_time > 0:
                    await asyncio.sleep(sleep_time)
        
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error("Error in capture loop", error=str(e))
    
    async def _receive_frames(self):
        """Receive screen frames from server."""
        framer = TCPFramer()
        buffer = b""
        
        try:
            while self.running:
                data = await self.reader.read(4096)
                if not data:
                    break
                
                buffer += data
                
                # Process complete frames
                while True:
                    frame_data, buffer = framer.decode(buffer)
                    if frame_data is None:
                        break
                    
                    # Try to parse as JSON (header)
                    try:
                        header = json.loads(frame_data.decode("utf-8"))
                        if header.get("type") == MessageType.SCREEN_FRAME.value:
                            # Read image data
                            image_data, buffer = framer.decode(buffer)
                            if image_data:
                                await self._handle_frame(header, image_data)
                    except (json.JSONDecodeError, UnicodeDecodeError):
                        # Not JSON, might be binary frame data
                        # This shouldn't happen with proper framing, but handle gracefully
                        logger.debug("Received non-JSON frame data")
        
        except Exception as e:
            logger.error("Error receiving frames", error=str(e))
    
    async def _handle_frame(self, header: dict, image_data: bytes):
        """Handle received screen frame."""
        if self.frame_callback:
            try:
                # Decode JPEG
                from PIL import Image
                import io
                img = Image.open(io.BytesIO(image_data))
                frame = np.array(img)
                
                # Call callback
                self.frame_callback(frame, header)
            except Exception as e:
                logger.error("Error handling frame", error=str(e))
    
    def set_presenter(self, is_presenter: bool):
        """Set presenter status."""
        self.is_presenter = is_presenter
        if not is_presenter:
            # Stop sharing if no longer presenter
            asyncio.create_task(self.stop_sharing())

