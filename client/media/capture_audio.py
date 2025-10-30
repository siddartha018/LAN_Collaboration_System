"""
Audio capture using sounddevice.
"""

import sounddevice as sd
import numpy as np
import structlog
from typing import Optional, Callable
from queue import Queue

from common.constants import (
    DEFAULT_AUDIO_SAMPLE_RATE,
    DEFAULT_AUDIO_CHANNELS,
    DEFAULT_AUDIO_FRAME_SIZE
)

logger = structlog.get_logger()


class AudioCapture:
    """Captures audio from microphone."""
    
    def __init__(self,
                 sample_rate: int = DEFAULT_AUDIO_SAMPLE_RATE,
                 channels: int = DEFAULT_AUDIO_CHANNELS,
                 frame_size: int = DEFAULT_AUDIO_FRAME_SIZE,
                 device: Optional[int] = None):
        self.sample_rate = sample_rate
        self.channels = channels
        self.frame_size = frame_size
        self.device = device
        self.stream: Optional[sd.InputStream] = None
        self.running = False
        self.callback: Optional[Callable] = None
        self.queue: Queue = Queue()
    
    def start(self, callback: Optional[Callable] = None):
        """Start audio capture."""
        if self.running:
            logger.warning("Audio capture already running")
            return
        
        self.callback = callback
        self.running = True
        
        def audio_callback(indata, frames, time, status):
            if status:
                logger.warning("Audio capture status", status=status)
            
            # Convert to mono if stereo
            if self.channels == 1 and indata.shape[1] > 1:
                audio_data = np.mean(indata, axis=1, dtype=np.float32)
            else:
                audio_data = indata[:, 0] if indata.shape[1] > 0 else indata.flatten()
            
            # Ensure float32
            audio_data = audio_data.astype(np.float32)
            
            if self.callback:
                try:
                    self.callback(audio_data)
                except Exception as e:
                    logger.error("Error in audio callback", error=str(e))
            else:
                self.queue.put(audio_data)
        
        try:
            self.stream = sd.InputStream(
                device=self.device,
                channels=self.channels,
                samplerate=self.sample_rate,
                blocksize=self.frame_size,
                dtype='float32',
                callback=audio_callback
            )
            self.stream.start()
            logger.info(
                "Audio capture started",
                sample_rate=self.sample_rate,
                channels=self.channels,
                device=self.device
            )
        except Exception as e:
            logger.error("Failed to start audio capture", error=str(e))
            self.running = False
            raise
    
    def stop(self):
        """Stop audio capture."""
        if not self.running:
            return
        
        self.running = False
        if self.stream:
            self.stream.stop()
            self.stream.close()
            self.stream = None
        
        logger.info("Audio capture stopped")
    
    def read_frame(self) -> Optional[np.ndarray]:
        """Read an audio frame from the queue (non-blocking)."""
        try:
            return self.queue.get_nowait()
        except:
            return None
    
    def get_available_devices(self) -> list:
        """Get list of available audio input devices."""
        try:
            devices = sd.query_devices()
            input_devices = []
            for i, device in enumerate(devices):
                if device['max_input_channels'] > 0:
                    input_devices.append({
                        'index': i,
                        'name': device['name'],
                        'channels': device['max_input_channels'],
                        'sample_rate': device['default_samplerate']
                    })
            return input_devices
        except Exception as e:
            logger.error("Error querying audio devices", error=str(e))
            return []

