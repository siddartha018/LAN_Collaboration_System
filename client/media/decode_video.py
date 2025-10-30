"""
H.264 video decoding using PyAV.
"""

import av
import numpy as np
import structlog
from typing import Optional

from common.constants import (
    DEFAULT_VIDEO_WIDTH,
    DEFAULT_VIDEO_HEIGHT,
    VIDEO_CODEC
)

logger = structlog.get_logger()


class H264Decoder:
    """Decodes H.264 video to frames."""
    
    def __init__(self,
                 width: int = DEFAULT_VIDEO_WIDTH,
                 height: int = DEFAULT_VIDEO_HEIGHT):
        self.width = width
        self.height = height
        
        # Create codec context
        self.codec = av.CodecContext.create(VIDEO_CODEC, "r")
        self.codec.width = width
        self.codec.height = height
        
        logger.info(
            "H.264 decoder created",
            width=width,
            height=height
        )
    
    def decode_frame(self, h264_data: bytes) -> Optional[np.ndarray]:
        """
        Decode H.264 data to video frame.
        
        Args:
            h264_data: Encoded H.264 bytes
        
        Returns:
            RGB frame as numpy array (height, width, 3), or None if not ready
        """
        try:
            # Create packet
            packet = av.Packet(h264_data)
            
            # Decode
            frames = self.codec.decode(packet)
            
            if not frames:
                return None
            
            # Get first frame (should only be one)
            frame = frames[0]
            
            # Convert to numpy array (RGB)
            frame_rgb = frame.to_ndarray(format='rgb24')
            
            # Resize if needed
            if frame_rgb.shape[1] != self.width or frame_rgb.shape[0] != self.height:
                import cv2
                frame_rgb = cv2.resize(frame_rgb, (self.width, self.height))
            
            return frame_rgb
        
        except Exception as e:
            logger.error("H.264 decoding error", error=str(e))
            return None
    
    def __del__(self):
        """Cleanup decoder."""
        if hasattr(self, 'codec'):
            try:
                del self.codec
            except:
                pass

