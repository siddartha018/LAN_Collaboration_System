"""
Opus audio decoding using opuslib.
"""

import opuslib
import numpy as np
import structlog
from typing import Optional

from common.constants import (
    DEFAULT_AUDIO_SAMPLE_RATE,
    DEFAULT_AUDIO_CHANNELS,
    DEFAULT_AUDIO_FRAME_SIZE
)

logger = structlog.get_logger()


class OpusDecoder:
    """Decodes Opus audio to PCM."""
    
    def __init__(self,
                 sample_rate: int = DEFAULT_AUDIO_SAMPLE_RATE,
                 channels: int = DEFAULT_AUDIO_CHANNELS,
                 frame_size: int = DEFAULT_AUDIO_FRAME_SIZE):
        self.sample_rate = sample_rate
        self.channels = channels
        self.frame_size = frame_size
        
        # Create decoder
        try:
            self.decoder = opuslib.Decoder(
                sample_rate,
                channels
            )
            logger.info(
                "Opus decoder created",
                sample_rate=sample_rate,
                channels=channels
            )
        except Exception as e:
            logger.error("Failed to create Opus decoder", error=str(e))
            raise
    
    def decode(self, opus_data: bytes) -> np.ndarray:
        """
        Decode Opus audio data to PCM.
        
        Args:
            opus_data: Encoded Opus bytes
        
        Returns:
            PCM audio samples as float32 array (-1.0 to 1.0)
        """
        try:
            # Decode to int16 PCM
            pcm_int16 = self.decoder.decode(opus_data, self.frame_size)
            
            # Convert to numpy array
            pcm_array = np.frombuffer(pcm_int16, dtype=np.int16)
            
            # Reshape based on channels
            if self.channels == 1:
                pcm_array = pcm_array.reshape(-1, 1)
            else:
                pcm_array = pcm_array.reshape(-1, self.channels)
            
            # Convert int16 to float32 (-1.0 to 1.0)
            pcm_float32 = pcm_array.astype(np.float32) / 32767.0
            
            # Flatten if mono
            if self.channels == 1:
                pcm_float32 = pcm_float32.flatten()
            
            return pcm_float32
        except Exception as e:
            logger.error("Opus decoding error", error=str(e))
            raise
    
    def __del__(self):
        """Cleanup decoder."""
        if hasattr(self, 'decoder'):
            try:
                del self.decoder
            except:
                pass

