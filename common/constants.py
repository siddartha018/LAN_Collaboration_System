"""
Common constants shared between client and server.
"""

# Network Configuration
DEFAULT_SERVER_HOST = "0.0.0.0"  # Server listens on all interfaces
DEFAULT_CLIENT_HOST = "127.0.0.1"  # Client connects to localhost by default
DEFAULT_CONTROL_PORT = 6000
DEFAULT_FILE_PORT = 6001
DEFAULT_SCREEN_PORT = 6002
DEFAULT_VIDEO_UDP_PORT = 7000
DEFAULT_AUDIO_UDP_PORT = 7001

# Protocol Configuration
PROTOCOL_VERSION = 1
MAX_PACKET_SIZE = 65507  # Maximum UDP packet size
MAX_TCP_FRAME_SIZE = 10 * 1024 * 1024  # 10MB max TCP frame

# Video Configuration
DEFAULT_VIDEO_WIDTH = 1280
DEFAULT_VIDEO_HEIGHT = 720
DEFAULT_VIDEO_FPS = 24
DEFAULT_VIDEO_BITRATE = 1500000  # 1.5 Mbps
VIDEO_CODEC = "h264"

# Audio Configuration
DEFAULT_AUDIO_SAMPLE_RATE = 48000
DEFAULT_AUDIO_CHANNELS = 1  # Mono
DEFAULT_AUDIO_FRAME_SIZE = 960  # 20ms at 48kHz
AUDIO_CODEC = "opus"
AUDIO_BITRATE = 32000  # 32 kbps

# Screen Sharing Configuration
DEFAULT_SCREEN_FPS = 3
SCREEN_JPEG_QUALITY = 85
MAX_SCREEN_WIDTH = 1920
MAX_SCREEN_HEIGHT = 1080

# File Transfer Configuration
FILE_CHUNK_SIZE = 64 * 1024  # 64KB chunks
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB max file size

# Timeouts
HEARTBEAT_INTERVAL = 5.0  # seconds
CONNECTION_TIMEOUT = 30.0  # seconds
UDP_JITTER_BUFFER_DELAY = 200  # milliseconds

# Session Configuration
DEFAULT_ROOM_ID = "default"
MAX_ROOM_SIZE = 50

