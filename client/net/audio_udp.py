"""
UDP Audio Client for sending and receiving audio streams.
"""

import asyncio
import structlog
import time
import numpy as np
from typing import Optional

from ..config import Config
from ..media.capture_audio import AudioCapture
from ..media.encode_audio import OpusEncoder
from ..media.decode_audio import OpusDecoder
from ..media.playback_audio import AudioPlayback
from ..util.jitter_buffer import JitterBuffer
from common.protocol import create_audio_packet, UDPPacketHeader
from common.constants import (
    DEFAULT_AUDIO_SAMPLE_RATE,
    DEFAULT_AUDIO_FRAME_SIZE
)

logger = structlog.get_logger()


class AudioUDPClient:
    """UDP client for audio streaming."""
    
    def __init__(self, config: Config, client_id: Optional[str] = None):
        self.config = config
        self.client_id = client_id
        self.transport: Optional[asyncio.DatagramTransport] = None
        self.running = False
        
        # Audio components
        self.capture: Optional[AudioCapture] = None
        self.encoder: Optional[OpusEncoder] = None
        self.decoder: Optional[OpusDecoder] = None
        self.playback: Optional[AudioPlayback] = None
        self.jitter_buffer: Optional[JitterBuffer] = None
        
        # Sequence tracking
        self.sequence_number = 0
        self.audio_enabled = False
    
    async def start(self):
        """Start the audio UDP client."""
        if self.running:
            return
        
        if not self.client_id:
            logger.warning("Cannot start audio client without client_id")
            return
        
        self.running = True
        
        # Create jitter buffer
        self.jitter_buffer = JitterBuffer(max_delay_ms=120)
        
        # Create audio components
        try:
            self.encoder = OpusEncoder(
                sample_rate=self.config.media.audio_sample_rate,
                bitrate=self.config.media.audio_bitrate
            )
            self.decoder = OpusDecoder(
                sample_rate=self.config.media.audio_sample_rate
            )
            self.playback = AudioPlayback(
                sample_rate=self.config.media.audio_sample_rate
            )
            self.playback.start()
            
            logger.info("Audio UDP client started")
        except Exception as e:
            logger.error("Failed to start audio client", error=str(e))
            self.running = False
            raise
    
    async def stop(self):
        """Stop the audio UDP client."""
        self.running = False
        
        if self.capture:
            self.capture.stop()
            self.capture = None
        
        if self.playback:
            self.playback.stop()
            self.playback = None
        
        if self.transport:
            self.transport.close()
        
        if self.jitter_buffer:
            self.jitter_buffer.clear()
        
        logger.info("Audio UDP client stopped")
    
    def set_transport(self, transport: asyncio.DatagramTransport, server_addr: tuple):
        """Set the UDP transport and server address."""
        self.transport = transport
        self.server_addr = server_addr
    
    def enable_audio(self):
        """Enable audio capture and transmission."""
        if self.audio_enabled:
            return
        
        if not self.capture:
            try:
                self.capture = AudioCapture(
                    sample_rate=self.config.media.audio_sample_rate,
                    frame_size=DEFAULT_AUDIO_FRAME_SIZE
                )
                self.capture.start(callback=self._on_audio_frame)
                self.audio_enabled = True
                logger.info("Audio capture enabled")
            except Exception as e:
                logger.error("Failed to enable audio capture", error=str(e))
    
    def disable_audio(self):
        """Disable audio capture and transmission."""
        if not self.audio_enabled:
            return
        
        if self.capture:
            self.capture.stop()
            self.capture = None
        
        self.audio_enabled = False
        logger.info("Audio capture disabled")
    
    def _on_audio_frame(self, pcm_data: np.ndarray):
        """Callback for captured audio frame."""
        if not self.running or not self.encoder or not self.transport:
            return
        
        try:
            # Encode to Opus
            encoded = self.encoder.encode(pcm_data)
            
            # Create packet
            timestamp_ms = int(time.time() * 1000)
            stream_id = hash(self.client_id) & 0xFFFF  # Convert to 16-bit
            packet = create_audio_packet(
                stream_id=stream_id,
                sequence=self.sequence_number,
                timestamp_ms=timestamp_ms,
                payload=encoded
            )
            
            # Send to server
            if self.transport and self.server_addr:
                self.transport.sendto(packet, self.server_addr)
            
            self.sequence_number += 1
            
        except Exception as e:
            logger.error("Error processing audio frame", error=str(e))
    
    def handle_packet(self, data: bytes):
        """Handle incoming audio packet."""
        if not self.running or not self.decoder or not self.playback:
            return
        
        try:
            # Parse header
            header, payload = UDPPacketHeader.unpack(data)
            
            # Validate audio packet
            if header.packet_type != 1:  # Audio
                return
            
            # Add to jitter buffer
            if self.jitter_buffer:
                self.jitter_buffer.add_packet(
                    header.sequence,
                    payload,
                    header.timestamp_ms
                )
                
                # Try to get next packet for playback
                current_time_ms = int(time.time() * 1000)
                packet_data = self.jitter_buffer.get_next_packet(current_time_ms)
                
                if packet_data:
                    # Decode and play
                    pcm_data = self.decoder.decode(packet_data)
                    self.playback.play_frame(pcm_data)
        
        except Exception as e:
            logger.error("Error handling audio packet", error=str(e))

