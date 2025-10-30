"""
Audio mixing utilities for server-side audio processing.
"""

import numpy as np
import structlog
from typing import List, Dict, Optional

logger = structlog.get_logger()


class AudioMixer:
    """Mixes multiple audio streams into a single output stream."""
    
    def __init__(self, sample_rate: int = 48000, channels: int = 1):
        self.sample_rate = sample_rate
        self.channels = channels
        self.stream_decoders: Dict[int, any] = {}  # stream_id -> decoder
        self.stream_volumes: Dict[int, float] = {}  # stream_id -> volume (0.0 to 1.0)
    
    def add_stream(self, stream_id: int, decoder: any, volume: float = 1.0):
        """Add an audio stream to the mixer."""
        self.stream_decoders[stream_id] = decoder
        self.stream_volumes[stream_id] = max(0.0, min(1.0, volume))
        logger.debug("Added stream to mixer", stream_id=stream_id, volume=volume)
    
    def remove_stream(self, stream_id: int):
        """Remove an audio stream from the mixer."""
        if stream_id in self.stream_decoders:
            del self.stream_decoders[stream_id]
        if stream_id in self.stream_volumes:
            del self.stream_volumes[stream_id]
        logger.debug("Removed stream from mixer", stream_id=stream_id)
    
    def set_stream_volume(self, stream_id: int, volume: float):
        """Set the volume for a specific stream."""
        self.stream_volumes[stream_id] = max(0.0, min(1.0, volume))
    
    def mix_packets(self, packets: Dict[int, bytes], frame_size: int) -> Optional[np.ndarray]:
        """
        Mix multiple Opus packets into a single PCM stream.
        
        Args:
            packets: Dictionary of stream_id -> Opus packet bytes
            frame_size: Expected frame size in samples
        
        Returns:
            Mixed PCM audio as float32 array, or None if no packets
        """
        if not packets:
            return None
        
        mixed_audio = None
        
        for stream_id, opus_packet in packets.items():
            if stream_id not in self.stream_decoders:
                continue
            
            decoder = self.stream_decoders[stream_id]
            volume = self.stream_volumes.get(stream_id, 1.0)
            
            try:
                # Decode Opus packet
                pcm_data = decoder.decode(opus_packet)
                
                # Apply volume
                pcm_data = pcm_data * volume
                
                # Ensure correct shape
                if len(pcm_data.shape) == 1:
                    pcm_data = pcm_data.reshape(-1, 1)
                
                # Mix with other streams
                if mixed_audio is None:
                    mixed_audio = pcm_data.copy()
                else:
                    # Ensure same length
                    min_len = min(len(mixed_audio), len(pcm_data))
                    mixed_audio[:min_len] += pcm_data[:min_len]
            
            except Exception as e:
                logger.warning("Error decoding stream for mixing", stream_id=stream_id, error=str(e))
                continue
        
        if mixed_audio is None:
            return None
        
        # Normalize to prevent clipping
        max_val = np.abs(mixed_audio).max()
        if max_val > 1.0:
            mixed_audio = mixed_audio / max_val * 0.95  # Leave some headroom
        
        # Apply soft limiter
        threshold = 0.95
        if np.abs(mixed_audio).max() > threshold:
            # Soft clipping
            mixed_audio = np.tanh(mixed_audio * 1.5) / 1.5
        
        # Flatten if mono
        if self.channels == 1 and len(mixed_audio.shape) > 1:
            mixed_audio = mixed_audio.flatten()
        
        return mixed_audio.astype(np.float32)

