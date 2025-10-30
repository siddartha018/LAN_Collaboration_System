"""
UDP Audio Server for mixing and relaying audio streams.
"""

import asyncio
import structlog
import numpy as np
import time
import opuslib
from typing import Dict, Optional
from collections import defaultdict

from .config import Config
from .control import ControlServer
from .mixing import AudioMixer
from common.protocol import UDPPacketHeader, create_audio_packet
from common.constants import (
    DEFAULT_AUDIO_SAMPLE_RATE,
    DEFAULT_AUDIO_CHANNELS,
    DEFAULT_AUDIO_FRAME_SIZE
)

logger = structlog.get_logger()


class AudioUDPServer:
    """UDP server for audio mixing and relay."""
    
    def __init__(self, config: Config, control_server: ControlServer):
        self.config = config
        self.control_server = control_server
        self.transport: Optional[asyncio.DatagramTransport] = None
        self.running = False
        
        # Audio mixing
        self.mixer = AudioMixer(
            sample_rate=config.media.audio_sample_rate,
            channels=DEFAULT_AUDIO_CHANNELS
        )
        
        # Stream tracking
        self.stream_decoders: Dict[int, opuslib.Decoder] = {}
        self.stream_encoders: Dict[int, opuslib.Encoder] = {}
        self.stream_addrs: Dict[int, tuple] = {}  # stream_id -> UDP address
        self.stream_sequences: Dict[int, int] = defaultdict(int)
        
        # Buffer for mixing
        self.packet_buffers: Dict[int, bytes] = {}  # stream_id -> latest packet
        self.mixing_task: Optional[asyncio.Task] = None
    
    async def start(self):
        """Start the UDP audio server."""
        loop = asyncio.get_event_loop()
        self.transport, _ = await loop.create_datagram_endpoint(
            lambda: AudioProtocol(self),
            local_addr=(self.config.server.host, self.config.server.audio_udp_port)
        )
        self.running = True
        
        # Start mixing task
        self.mixing_task = asyncio.create_task(self._mixing_loop())
        
        logger.info(
            "Audio UDP server started",
            host=self.config.server.host,
            port=self.config.server.audio_udp_port
        )
    
    async def stop(self):
        """Stop the UDP audio server."""
        self.running = False
        
        if self.mixing_task:
            self.mixing_task.cancel()
            try:
                await self.mixing_task
            except asyncio.CancelledError:
                pass
        
        # Cleanup decoders/encoders
        for decoder in self.stream_decoders.values():
            try:
                del decoder
            except:
                pass
        
        for encoder in self.stream_encoders.values():
            try:
                del encoder
            except:
                pass
        
        if self.transport:
            self.transport.close()
        
        logger.info("Audio UDP server stopped")
    
    def handle_packet(self, data: bytes, addr: tuple):
        """Handle incoming audio packet."""
        try:
            # Parse header
            header, payload = UDPPacketHeader.unpack(data)
            
            stream_id = header.stream_id
            
            # Register stream if new
            if stream_id not in self.stream_decoders:
                try:
                    decoder = opuslib.Decoder(
                        self.config.media.audio_sample_rate,
                        DEFAULT_AUDIO_CHANNELS
                    )
                    encoder = opuslib.Encoder(
                        self.config.media.audio_sample_rate,
                        DEFAULT_AUDIO_CHANNELS,
                        opuslib.APPLICATION_VOIP
                    )
                    encoder.bitrate = self.config.media.audio_bitrate
                    
                    self.stream_decoders[stream_id] = decoder
                    self.stream_encoders[stream_id] = encoder
                    self.stream_addrs[stream_id] = addr
                    self.mixer.add_stream(stream_id, decoder)
                    
                    logger.info("New audio stream registered", stream_id=stream_id, addr=addr)
                except Exception as e:
                    logger.error("Failed to create decoder/encoder", error=str(e))
                    return
            
            # Store packet for mixing
            self.packet_buffers[stream_id] = payload
        
        except Exception as e:
            logger.error("Error handling audio packet", error=str(e), exc_info=True)
    
    async def _mixing_loop(self):
        """Main mixing loop."""
        frame_duration_ms = (DEFAULT_AUDIO_FRAME_SIZE * 1000) // DEFAULT_AUDIO_SAMPLE_RATE  # ~20ms
        frame_duration_s = frame_duration_ms / 1000.0
        
        sequence = 0
        
        while self.running:
            try:
                await asyncio.sleep(frame_duration_s)
                
                if not self.packet_buffers or not self.stream_decoders:
                    continue
                
                # Mix all available packets
                mixed_pcm = self.mixer.mix_packets(
                    self.packet_buffers.copy(),
                    DEFAULT_AUDIO_FRAME_SIZE
                )
                
                if mixed_pcm is None:
                    continue
                
                # Encode mixed audio (use first available encoder)
                if not self.stream_encoders:
                    continue
                
                # Convert to int16 for encoding
                mixed_int16 = (mixed_pcm * 32767.0).astype(np.int16)
                if len(mixed_int16.shape) == 1:
                    mixed_int16 = mixed_int16.reshape(-1, 1)
                
                # Encode with first encoder (they're all the same config)
                encoder = next(iter(self.stream_encoders.values()))
                try:
                    encoded = encoder.encode(mixed_int16.T.flatten().tobytes(), DEFAULT_AUDIO_FRAME_SIZE)
                except:
                    encoded = encoder.encode(mixed_int16.flatten().tobytes(), DEFAULT_AUDIO_FRAME_SIZE)
                
                # Broadcast mixed audio to all clients
                timestamp_ms = int(time.time() * 1000)
                for stream_id, addr in self.stream_addrs.items():
                    packet = create_audio_packet(
                        stream_id=0,  # Server stream
                        sequence=sequence,
                        timestamp_ms=timestamp_ms,
                        payload=encoded
                    )
                    
                    try:
                        self.transport.sendto(packet, addr)
                    except Exception as e:
                        logger.warning("Failed to send mixed audio", addr=addr, error=str(e))
                
                sequence += 1
                self.packet_buffers.clear()  # Clear for next frame
            
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Error in mixing loop", error=str(e), exc_info=True)
    
    def remove_stream(self, stream_id: int):
        """Remove a stream from mixing."""
        if stream_id in self.stream_decoders:
            del self.stream_decoders[stream_id]
        if stream_id in self.stream_encoders:
            del self.stream_encoders[stream_id]
        if stream_id in self.stream_addrs:
            del self.stream_addrs[stream_id]
        if stream_id in self.packet_buffers:
            del self.packet_buffers[stream_id]
        
        self.mixer.remove_stream(stream_id)
        logger.info("Stream removed from audio mixer", stream_id=stream_id)


class AudioProtocol(asyncio.DatagramProtocol):
    """Protocol handler for audio UDP packets."""
    
    def __init__(self, server: AudioUDPServer):
        self.server = server
    
    def datagram_received(self, data: bytes, addr: tuple):
        """Handle received datagram."""
        self.server.handle_packet(data, addr)

