"""
Jitter buffer for audio/video packet reordering and smoothing.
"""

import time
import structlog
from typing import Optional, Dict
from collections import OrderedDict
import threading

logger = structlog.get_logger()


class JitterBuffer:
    """Jitter buffer for handling out-of-order packets and smoothing playback."""
    
    def __init__(self, max_delay_ms: int = 200, max_size: int = 100):
        """
        Initialize jitter buffer.
        
        Args:
            max_delay_ms: Maximum delay in milliseconds before playing packets
            max_size: Maximum number of packets to buffer
        """
        self.max_delay_ms = max_delay_ms
        self.max_size = max_size
        self.buffer: Dict[int, tuple] = OrderedDict()  # sequence -> (data, timestamp_ms)
        self.lock = threading.Lock()
        self.expected_sequence = 0
        self.last_playback_time = time.time() * 1000  # milliseconds
    
    def add_packet(self, sequence: int, data: bytes, timestamp_ms: int) -> bool:
        """
        Add a packet to the buffer.
        
        Args:
            sequence: Packet sequence number
            data: Packet data
            timestamp_ms: Packet timestamp in milliseconds
        
        Returns:
            True if packet was added, False if buffer is full
        """
        with self.lock:
            if len(self.buffer) >= self.max_size:
                # Buffer full, drop oldest packet
                if self.buffer:
                    oldest_seq = next(iter(self.buffer))
                    del self.buffer[oldest_seq]
                    logger.warning("Jitter buffer full, dropping packet", sequence=oldest_seq)
            
            self.buffer[sequence] = (data, timestamp_ms)
            return True
    
    def get_next_packet(self, current_time_ms: int) -> Optional[bytes]:
        """
        Get the next packet ready for playback.
        
        Args:
            current_time_ms: Current time in milliseconds
        
        Returns:
            Packet data if ready, None otherwise
        """
        with self.lock:
            if not self.buffer:
                return None
            
            # Check if we have the expected sequence
            if self.expected_sequence in self.buffer:
                data, timestamp_ms = self.buffer.pop(self.expected_sequence)
                self.expected_sequence += 1
                return data
            
            # Check if we should play a packet out of order (too old)
            oldest_seq = min(self.buffer.keys())
            oldest_data, oldest_timestamp = self.buffer[oldest_seq]
            
            age_ms = current_time_ms - oldest_timestamp
            
            if age_ms >= self.max_delay_ms:
                # Packet is too old, play it even if out of order
                del self.buffer[oldest_seq]
                if oldest_seq > self.expected_sequence:
                    # Skip ahead
                    self.expected_sequence = oldest_seq + 1
                logger.warning("Playing out-of-order packet", sequence=oldest_seq, age_ms=age_ms)
                return oldest_data
            
            return None
    
    def clear(self):
        """Clear the buffer."""
        with self.lock:
            self.buffer.clear()
            self.expected_sequence = 0
    
    def get_stats(self) -> dict:
        """Get buffer statistics."""
        with self.lock:
            return {
                'size': len(self.buffer),
                'expected_sequence': self.expected_sequence,
                'oldest_sequence': min(self.buffer.keys()) if self.buffer else None,
                'newest_sequence': max(self.buffer.keys()) if self.buffer else None,
            }

