"""
Audio playback using sounddevice.
"""

import sounddevice as sd
import numpy as np
import structlog
from typing import Optional
from queue import Queue
import threading

from common.constants import (
    DEFAULT_AUDIO_SAMPLE_RATE,
    DEFAULT_AUDIO_CHANNELS,
    DEFAULT_AUDIO_FRAME_SIZE
)

logger = structlog.get_logger()


class AudioPlayback:
    """Plays audio to speakers/headphones."""
    
    def __init__(self,
                 sample_rate: int = DEFAULT_AUDIO_SAMPLE_RATE,
                 channels: int = DEFAULT_AUDIO_CHANNELS,
                 frame_size: int = DEFAULT_AUDIO_FRAME_SIZE,
                 device: Optional[int] = None):
        self.sample_rate = sample_rate
        self.channels = channels
        self.frame_size = frame_size
        self.device = device
        self.stream: Optional[sd.OutputStream] = None
        self.running = False
        self.queue: Queue = Queue(maxsize=100)  # Buffer ~2 seconds
        self.playback_thread: Optional[threading.Thread] = None
    
    def start(self):
        """Start audio playback."""
        if self.running:
            logger.warning("Audio playback already running")
            return
        
        self.running = True
        
        def audio_callback(outdata, frames, time, status):
            if status:
                logger.warning("Audio playback status", status=status)
            
            try:
                # Get audio data from queue
                if not self.queue.empty():
                    audio_data = self.queue.get_nowait()
                    
                    # Ensure correct shape
                    if len(audio_data.shape) == 1:
                        audio_data = audio_data.reshape(-1, 1)
                    
                    # Pad or truncate to match requested frames
                    if len(audio_data) < frames:
                        # Pad with zeros
                        padding = np.zeros((frames - len(audio_data), self.channels), dtype=np.float32)
                        audio_data = np.vstack([audio_data, padding])
                    elif len(audio_data) > frames:
                        # Truncate
                        audio_data = audio_data[:frames]
                    
                    outdata[:] = audio_data
                else:
                    # No data available, output silence
                    outdata.fill(0)
            except Exception as e:
                logger.error("Error in audio playback callback", error=str(e))
                outdata.fill(0)
        
        try:
            self.stream = sd.OutputStream(
                device=self.device,
                channels=self.channels,
                samplerate=self.sample_rate,
                blocksize=self.frame_size,
                dtype='float32',
                callback=audio_callback
            )
            self.stream.start()
            logger.info(
                "Audio playback started",
                sample_rate=self.sample_rate,
                channels=self.channels,
                device=self.device
            )
        except Exception as e:
            logger.error("Failed to start audio playback", error=str(e))
            self.running = False
            raise
    
    def stop(self):
        """Stop audio playback."""
        if not self.running:
            return
        
        self.running = False
        if self.stream:
            self.stream.stop()
            self.stream.close()
            self.stream = None
        
        # Clear queue
        while not self.queue.empty():
            try:
                self.queue.get_nowait()
            except:
                break
        
        logger.info("Audio playback stopped")
    
    def play_frame(self, audio_data: np.ndarray):
        """Queue an audio frame for playback."""
        if not self.running:
            return
        
        # Ensure float32
        audio_data = audio_data.astype(np.float32)
        
        # Try to add to queue, drop if full (prevent blocking)
        try:
            self.queue.put_nowait(audio_data)
        except:
            # Queue full, drop oldest frame
            try:
                self.queue.get_nowait()
                self.queue.put_nowait(audio_data)
            except:
                pass
    
    def get_available_devices(self) -> list:
        """Get list of available audio output devices."""
        try:
            devices = sd.query_devices()
            output_devices = []
            for i, device in enumerate(devices):
                if device['max_output_channels'] > 0:
                    output_devices.append({
                        'index': i,
                        'name': device['name'],
                        'channels': device['max_output_channels'],
                        'sample_rate': device['default_samplerate']
                    })
            return output_devices
        except Exception as e:
            logger.error("Error querying audio devices", error=str(e))
            return []

