"""
Protocol utilities for framing and packet handling.
"""

import struct
import json
from typing import Tuple, Optional
from .constants import MAX_PACKET_SIZE, MAX_TCP_FRAME_SIZE


class TCPFramer:
    """Frames TCP messages with length prefix."""
    
    @staticmethod
    def encode(message: bytes) -> bytes:
        """Encode a message with length prefix."""
        length = len(message)
        if length > MAX_TCP_FRAME_SIZE:
            raise ValueError(f"Message too large: {length} bytes")
        return struct.pack(">I", length) + message
    
    @staticmethod
    def decode(data: bytes) -> Tuple[Optional[bytes], bytes]:
        """
        Decode a message from received data.
        Returns (message, remaining_data) or (None, data) if incomplete.
        """
        if len(data) < 4:
            return None, data
        
        length = struct.unpack(">I", data[:4])[0]
        if length > MAX_TCP_FRAME_SIZE:
            raise ValueError(f"Invalid message length: {length}")
        
        if len(data) < 4 + length:
            return None, data
        
        message = data[4:4+length]
        remaining = data[4+length:]
        return message, remaining


class UDPPacketHeader:
    """UDP packet header structure."""
    
    HEADER_SIZE = 24
    
    def __init__(self, 
                 version: int = 1,
                 packet_type: int = 0,
                 stream_id: int = 0,
                 sequence: int = 0,
                 timestamp_ms: int = 0,
                 frame_id: int = 0,
                 fragment_index: int = 0,
                 fragment_count: int = 1,
                 codec: int = 0):
        self.version = version
        self.packet_type = packet_type  # 0=video, 1=audio
        self.stream_id = stream_id  # Client ID
        self.sequence = sequence
        self.timestamp_ms = timestamp_ms
        self.frame_id = frame_id
        self.fragment_index = fragment_index
        self.fragment_count = fragment_count
        self.codec = codec  # 0=h264, 1=opus
    
    def pack(self) -> bytes:
        """Pack header into bytes."""
        return struct.pack(
            ">BBHIIIIIB",
            self.version,
            self.packet_type,
            self.stream_id,
            self.sequence,
            self.timestamp_ms,
            self.frame_id,
            self.fragment_index,
            self.fragment_count,
            self.codec
        )
    
    @classmethod
    def unpack(cls, data: bytes) -> Tuple["UDPPacketHeader", bytes]:
        """Unpack header from bytes."""
        if len(data) < cls.HEADER_SIZE:
            raise ValueError("Insufficient data for header")
        
        header_data = struct.unpack(">BBHIIIIIB", data[:cls.HEADER_SIZE])
        header = cls(
            version=header_data[0],
            packet_type=header_data[1],
            stream_id=header_data[2],
            sequence=header_data[3],
            timestamp_ms=header_data[4],
            frame_id=header_data[5],
            fragment_index=header_data[6],
            fragment_count=header_data[7],
            codec=header_data[8],
        )
        payload = data[cls.HEADER_SIZE:]
        return header, payload
    
    def __repr__(self):
        return (f"UDPPacketHeader(type={self.packet_type}, "
                f"stream={self.stream_id}, seq={self.sequence}, "
                f"frame={self.frame_id}, frag={self.fragment_index}/{self.fragment_count})")


def create_video_packet(stream_id: int, sequence: int, timestamp_ms: int,
                       frame_id: int, fragment_index: int, fragment_count: int,
                       payload: bytes) -> bytes:
    """Create a video UDP packet."""
    header = UDPPacketHeader(
        packet_type=0,  # Video
        stream_id=stream_id,
        sequence=sequence,
        timestamp_ms=timestamp_ms,
        frame_id=frame_id,
        fragment_index=fragment_index,
        fragment_count=fragment_count,
        codec=0,  # H264
    )
    return header.pack() + payload


def create_audio_packet(stream_id: int, sequence: int, timestamp_ms: int,
                       payload: bytes) -> bytes:
    """Create an audio UDP packet."""
    header = UDPPacketHeader(
        packet_type=1,  # Audio
        stream_id=stream_id,
        sequence=sequence,
        timestamp_ms=timestamp_ms,
        frame_id=0,  # Not used for audio
        fragment_index=0,
        fragment_count=1,
        codec=1,  # Opus
    )
    return header.pack() + payload

