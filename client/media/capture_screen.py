"""
Screen capture for screen sharing and presentations.
"""

import mss
import numpy as np
from PIL import Image
import structlog
from typing import Optional, Tuple
import time

from common.constants import (
    DEFAULT_SCREEN_FPS,
    MAX_SCREEN_WIDTH,
    MAX_SCREEN_HEIGHT,
    SCREEN_JPEG_QUALITY
)

logger = structlog.get_logger()


class ScreenCapture:
    """Captures screen or application window."""
    
    def __init__(self,
                 fps: int = DEFAULT_SCREEN_FPS,
                 max_width: int = MAX_SCREEN_WIDTH,
                 max_height: int = MAX_SCREEN_HEIGHT,
                 quality: int = SCREEN_JPEG_QUALITY):
        self.fps = fps
        self.max_width = max_width
        self.max_height = max_height
        self.quality = quality
        self.frame_time = 1.0 / fps
        
        self.monitor = None  # None = primary monitor, or dict with monitor bounds
        self.running = False
        self.last_capture_time = 0
    
    def set_monitor(self, monitor: Optional[dict] = None):
        """
        Set which monitor to capture.
        
        Args:
            monitor: None for primary monitor, or dict with {'top', 'left', 'width', 'height'}
        """
        self.monitor = monitor
    
    def capture_frame(self) -> Optional[bytes]:
        """
        Capture a single frame as JPEG bytes.
        
        Returns:
            JPEG encoded bytes, or None if capture failed
        """
        try:
            with mss.mss() as sct:
                # Determine monitor to capture
                if self.monitor is None:
                    # Capture primary monitor
                    monitor = sct.monitors[1]  # monitors[0] is all monitors
                else:
                    monitor = self.monitor
                
                # Capture screenshot
                screenshot = sct.grab(monitor)
                
                # Convert to PIL Image
                img = Image.frombytes("RGB", screenshot.size, screenshot.bgra, "raw", "BGRX")
                
                # Resize if needed
                width, height = img.size
                if width > self.max_width or height > self.max_height:
                    # Maintain aspect ratio
                    ratio = min(self.max_width / width, self.max_height / height)
                    new_width = int(width * ratio)
                    new_height = int(height * ratio)
                    img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
                
                # Convert to JPEG
                import io
                jpeg_buffer = io.BytesIO()
                img.save(jpeg_buffer, format='JPEG', quality=self.quality, optimize=True)
                jpeg_bytes = jpeg_buffer.getvalue()
                
                return jpeg_bytes
        
        except Exception as e:
            logger.error("Error capturing screen", error=str(e))
            return None
    
    def get_available_monitors(self) -> list:
        """Get list of available monitors."""
        try:
            with mss.mss() as sct:
                monitors = []
                for i, monitor in enumerate(sct.monitors):
                    if i == 0:
                        # Skip "All monitors" option
                        continue
                    monitors.append({
                        'index': i - 1,  # 0-indexed
                        'top': monitor['top'],
                        'left': monitor['left'],
                        'width': monitor['width'],
                        'height': monitor['height']
                    })
                return monitors
        except Exception as e:
            logger.error("Error getting monitors", error=str(e))
            return []
    
    def get_frame_info(self) -> Optional[dict]:
        """Get information about the current frame."""
        try:
            with mss.mss() as sct:
                if self.monitor is None:
                    monitor = sct.monitors[1]
                else:
                    monitor = self.monitor
                
                return {
                    'width': monitor['width'],
                    'height': monitor['height'],
                    'top': monitor['top'],
                    'left': monitor['left']
                }
        except Exception as e:
            logger.error("Error getting frame info", error=str(e))
            return None

