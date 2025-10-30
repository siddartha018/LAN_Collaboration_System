"""
H.264 video encoding using PyAV.
"""

import av
import numpy as np
import structlog
from typing import Optional, List

from common.constants import (
    DEFAULT_VIDEO_WIDTH,
    DEFAULT_VIDEO_HEIGHT,
    DEFAULT_VIDEO_FPS,
    DEFAULT_VIDEO_BITRATE,
    VIDEO_CODEC
)

logger = structlog.get_logger()


class H264Encoder:
    """Encodes video frames to H.264."""
    
    def __init__(self,
                 width: int = DEFAULT_VIDEO_WIDTH,
                 height: int = DEFAULT_VIDEO_HEIGHT,
                 fps: int = DEFAULT_VIDEO_FPS,
                 bitrate: int = DEFAULT_VIDEO_BITRATE):
        self.width = width
        self.height = height
        self.fps = fps
        self.bitrate = bitrate
        
        # Create codec context
        self.codec = av.CodecContext.create(VIDEO_CODEC, "w")
        self.codec.width = width
        self.codec.height = height
        self.codec.pix_fmt = "yuv420p"
        self.codec.bit_rate = bitrate
        self.codec.time_base = (1, fps)
        self.codec.framerate = (fps, 1)
        
        # Set encoding options
        self.codec.options = {
            'preset': 'veryfast',
            'tune': 'zerolatency',
            'profile': 'baseline',
            'level': '3.1',
        }
        
        self.frame_count = 0
        
        logger.info(
            "H.264 encoder created",
            width=width,
            height=height,
            fps=fps,
            bitrate=bitrate
        )
    
    def encode_frame(self, frame: np.ndarray) -> List[bytes]:
        """
        Encode a video frame to H.264.
        
        Args:
            frame: RGB frame as numpy array (height, width, 3)
        
        Returns:
            List of encoded packets (may be multiple for keyframes)
        """
        try:
            # Convert RGB to YUV420P
            yuv_frame = self._rgb_to_yuv420p(frame)
            
            # Create AV frame
            av_frame = av.VideoFrame.from_ndarray(yuv_frame, format='yuv420p')
            av_frame.pts = self.frame_count
            
            # Encode
            packets = []
            for packet in self.codec.encode(av_frame):
                packets.append(packet.to_bytes())
            
            self.frame_count += 1
            
            # Force keyframe every 30 frames (1 second at 30fps)
            if self.frame_count % 30 == 0:
                self.codec.options['force_key_frame'] = True
            
            return packets
        
        except Exception as e:
            logger.error("H.264 encoding error", error=str(e))
            raise
    
    def _rgb_to_yuv420p(self, rgb_frame: np.ndarray) -> np.ndarray:
        """Convert RGB frame to YUV420P format."""
        # Convert RGB to YUV
        rgb = rgb_frame.astype(np.float32)
        
        # ITU-R BT.601 conversion
        y = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
        u = -0.169 * rgb[:, :, 0] - 0.331 * rgb[:, :, 1] + 0.5 * rgb[:, :, 2] + 128
        v = 0.5 * rgb[:, :, 0] - 0.419 * rgb[:, :, 1] - 0.081 * rgb[:, :, 2] + 128
        
        # Downsample U and V
        u_downsampled = u[::2, ::2]
        v_downsampled = v[::2, ::2]
        
        # Combine into YUV420P format
        yuv = np.zeros((self.height * 3 // 2, self.width), dtype=np.uint8)
        yuv[:self.height, :] = y.astype(np.uint8)
        yuv[self.height:self.height + self.height // 4, :self.width // 2] = u_downsampled.astype(np.uint8)
        yuv[self.height + self.height // 4:, :self.width // 2] = v_downsampled.astype(np.uint8)
        
        return yuv
    
    def __del__(self):
        """Cleanup encoder."""
        if hasattr(self, 'codec'):
            try:
                del self.codec
            except:
                pass

