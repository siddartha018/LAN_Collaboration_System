"""
UDP Video Client for sending and receiving video streams.
"""

import asyncio
import structlog
import time
import numpy as np
from typing import Optional, Dict

from ..config import Config
from ..media.capture_video import VideoCapture
from ..media.encode_video import H264Encoder
from ..media.decode_video import H264Decoder
from ..util.jitter_buffer import JitterBuffer
from common.protocol import create_video_packet, UDPPacketHeader
from common.constants import (
    DEFAULT_VIDEO_WIDTH,
    DEFAULT_VIDEO_HEIGHT,
    DEFAULT_VIDEO_FPS,
    MAX_PACKET_SIZE
)

logger = structlog.get_logger()


class VideoUDPClient:
    """UDP client for video streaming."""
    
    def __init__(self, config: Config, client_id: Optional[str] = None):
        self.config = config
        self.client_id = client_id
        self.transport: Optional[asyncio.DatagramTransport] = None
        self.running = False
        
        # Video components
        self.capture: Optional[VideoCapture] = None
        self.encoder: Optional[H264Encoder] = None
        self.decoders: Dict[int, H264Decoder] = {}  # stream_id -> decoder
        
        # Sequence tracking
        self.sequence_number = 0
        self.frame_id = 0
        self.video_enabled = False
        
        # Jitter buffers per stream
        self.jitter_buffers: Dict[int, JitterBuffer] = {}
        
        # Frame callback for UI
        self.frame_callback: Optional[callable] = None
    
    async def start(self):
        """Start the video UDP client."""
        if self.running:
            return
        
        if not self.client_id:
            logger.warning("Cannot start video client without client_id")
            return
        
        self.running = True
        
        # Create encoder
        try:
            self.encoder = H264Encoder(
                width=self.config.media.video_width,
                height=self.config.media.video_height,
                fps=self.config.media.video_fps,
                bitrate=self.config.media.video_bitrate
            )
            
            logger.info("Video UDP client started")
        except Exception as e:
            logger.error("Failed to start video client", error=str(e))
            self.running = False
            raise
    
    async def stop(self):
        """Stop the video UDP client."""
        self.running = False
        
        if self.capture:
            self.capture.stop()
            self.capture = None
        
        if self.transport:
            self.transport.close()
        
        # Clear jitter buffers
        for buffer in self.jitter_buffers.values():
            buffer.clear()
        self.jitter_buffers.clear()
        
        # Clear decoders
        self.decoders.clear()
        
        logger.info("Video UDP client stopped")
    
    def set_transport(self, transport: asyncio.DatagramTransport, server_addr: tuple):
        """Set the UDP transport and server address."""
        self.transport = transport
        self.server_addr = server_addr
    
    def set_frame_callback(self, callback: callable):
        """Set callback for decoded frames."""
        self.frame_callback = callback
    
    def enable_video(self):
        """Enable video capture and transmission."""
        if self.video_enabled:
            return
        
        if not self.capture:
            try:
                self.capture = VideoCapture(
                    width=self.config.media.video_width,
                    height=self.config.media.video_height,
                    fps=self.config.media.video_fps
                )
                self.capture.start(callback=self._on_video_frame)
                self.video_enabled = True
                logger.info("Video capture enabled")
            except Exception as e:
                logger.error("Failed to enable video capture", error=str(e))
    
    def disable_video(self):
        """Disable video capture and transmission."""
        if not self.video_enabled:
            return
        
        if self.capture:
            self.capture.stop()
            self.capture = None
        
        self.video_enabled = False
        logger.info("Video capture disabled")
    
    def _on_video_frame(self, frame: np.ndarray):
        """Callback for captured video frame."""
        if not self.running or not self.encoder or not self.transport:
            return
        
        try:
            # Encode frame
            packets = self.encoder.encode_frame(frame)
            
            # Send each packet (may be multiple for keyframes)
            timestamp_ms = int(time.time() * 1000)
            stream_id = hash(self.client_id) & 0xFFFF
            
            for packet_idx, packet_data in enumerate(packets):
                # Fragment if packet is too large
                max_payload_size = MAX_PACKET_SIZE - UDPPacketHeader.HEADER_SIZE
                
                if len(packet_data) <= max_payload_size:
                    # Single packet
                    packet = create_video_packet(
                        stream_id=stream_id,
                        sequence=self.sequence_number,
                        timestamp_ms=timestamp_ms,
                        frame_id=self.frame_id,
                        fragment_index=0,
                        fragment_count=1,
                        payload=packet_data
                    )
                    
                    if self.transport and self.server_addr:
                        self.transport.sendto(packet, self.server_addr)
                    
                    self.sequence_number += 1
                else:
                    # Fragment packet
                    fragment_count = (len(packet_data) + max_payload_size - 1) // max_payload_size
                    
                    for frag_idx in range(fragment_count):
                        start = frag_idx * max_payload_size
                        end = min(start + max_payload_size, len(packet_data))
                        fragment = packet_data[start:end]
                        
                        packet = create_video_packet(
                            stream_id=stream_id,
                            sequence=self.sequence_number,
                            timestamp_ms=timestamp_ms,
                            frame_id=self.frame_id,
                            fragment_index=frag_idx,
                            fragment_count=fragment_count,
                            payload=fragment
                        )
                        
                        if self.transport and self.server_addr:
                            self.transport.sendto(packet, self.server_addr)
                        
                        self.sequence_number += 1
            
            self.frame_id += 1
        
        except Exception as e:
            logger.error("Error processing video frame", error=str(e))
    
    def handle_packet(self, data: bytes):
        """Handle incoming video packet."""
        if not self.running:
            return
        
        try:
            # Parse header
            header, payload = UDPPacketHeader.unpack(data)
            
            # Validate video packet
            if header.packet_type != 0:  # Video
                return
            
            stream_id = header.stream_id
            
            # Get or create decoder for this stream
            if stream_id not in self.decoders:
                self.decoders[stream_id] = H264Decoder(
                    width=self.config.media.video_width,
                    height=self.config.media.video_height
                )
                self.jitter_buffers[stream_id] = JitterBuffer(max_delay_ms=250)
            
            jitter_buffer = self.jitter_buffers[stream_id]
            
            # Handle fragmented frames
            if header.fragment_count > 1:
                # Store fragment
                if not hasattr(jitter_buffer, 'fragment_buffers'):
                    jitter_buffer.fragment_buffers = {}
                
                frame_key = header.frame_id
                if frame_key not in jitter_buffer.fragment_buffers:
                    jitter_buffer.fragment_buffers[frame_key] = {}
                
                jitter_buffer.fragment_buffers[frame_key][header.fragment_index] = payload
                
                # Check if all fragments received
                if len(jitter_buffer.fragment_buffers[frame_key]) == header.fragment_count:
                    # Reassemble
                    fragments = jitter_buffer.fragment_buffers[frame_key]
                    reassembled = b''.join(fragments[i] for i in range(header.fragment_count))
                    del jitter_buffer.fragment_buffers[frame_key]
                    
                    # Add to jitter buffer
                    jitter_buffer.add_packet(header.sequence, reassembled, header.timestamp_ms)
                else:
                    return  # Wait for more fragments
            else:
                # Single packet
                jitter_buffer.add_packet(header.sequence, payload, header.timestamp_ms)
            
            # Try to get next packet for decoding
            current_time_ms = int(time.time() * 1000)
            packet_data = jitter_buffer.get_next_packet(current_time_ms)
            
            if packet_data and stream_id in self.decoders:
                # Decode frame
                decoder = self.decoders[stream_id]
                frame = decoder.decode_frame(packet_data)
                
                if frame is not None and self.frame_callback:
                    try:
                        self.frame_callback(stream_id, frame)
                    except Exception as e:
                        logger.error("Error in frame callback", error=str(e))
        
        except Exception as e:
            logger.error("Error handling video packet", error=str(e))
    
    def remove_stream(self, stream_id: int):
        """Remove a video stream."""
        if stream_id in self.decoders:
            del self.decoders[stream_id]
        if stream_id in self.jitter_buffers:
            self.jitter_buffers[stream_id].clear()
            del self.jitter_buffers[stream_id]

