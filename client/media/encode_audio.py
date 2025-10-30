"""
Opus audio encoding using opuslib.
"""

import opuslib
import numpy as np
import structlog
from typing import Optional

from common.constants import (
    DEFAULT_AUDIO_SAMPLE_RATE,
    DEFAULT_AUDIO_CHANNELS,
    DEFAULT_AUDIO_FRAME_SIZE,
    AUDIO_BITRATE
)

logger = structlog.get_logger()


class OpusEncoder:
    """Encodes PCM audio to Opus."""
    
    def __init__(self,
                 sample_rate: int = DEFAULT_AUDIO_SAMPLE_RATE,
                 channels: int = DEFAULT_AUDIO_CHANNELS,
                 bitrate: int = AUDIO_BITRATE,
                 frame_size: int = DEFAULT_AUDIO_FRAME_SIZE):
        self.sample_rate = sample_rate
        self.channels = channels
        self.bitrate = bitrate
        self.frame_size = frame_size
        
        # Create encoder
        try:
            self.encoder = opuslib.Encoder(
                sample_rate,
                channels,
                opuslib.APPLICATION_VOIP
            )
            self.encoder.bitrate = bitrate
            logger.info(
                "Opus encoder created",
                sample_rate=sample_rate,
                channels=channels,
                bitrate=bitrate
            )
        except Exception as e:
            logger.error("Failed to create Opus encoder", error=str(e))
            raise
    
    def encode(self, pcm_data: np.ndarray) -> bytes:
        """
        Encode PCM audio data to Opus.
        
        Args:
            pcm_data: PCM audio samples as float32 array (-1.0 to 1.0)
        
        Returns:
            Encoded Opus bytes
        """
        # Ensure correct shape and type
        if len(pcm_data.shape) == 1:
            pcm_data = pcm_data.reshape(-1, 1)
        
        # Convert float32 (-1.0 to 1.0) to int16
        pcm_int16 = (pcm_data * 32767.0).astype(np.int16)
        
        # Flatten if mono
        if self.channels == 1:
            pcm_int16 = pcm_int16.flatten()
        else:
            pcm_int16 = pcm_int16.T.flatten()  # Interleave channels
        
        # Encode
        try:
            encoded = self.encoder.encode(pcm_int16.tobytes(), self.frame_size)
            return encoded
        except Exception as e:
            logger.error("Opus encoding error", error=str(e))
            raise
    
    def __del__(self):
        """Cleanup encoder."""
        if hasattr(self, 'encoder'):
            try:
                del self.encoder
            except:
                pass

