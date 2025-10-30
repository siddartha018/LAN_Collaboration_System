# LAN Collaboration System - Architecture Documentation

## System Overview

The LAN Collaboration System is a distributed real-time communication platform designed to operate exclusively over Local Area Networks (LAN). It provides video conferencing, audio communication, screen sharing, chat, and file transfer capabilities without requiring internet connectivity.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                      CLIENT APPLICATION                      │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │   GUI Layer  │  │ Network Layer│  │ Media Layer  │     │
│  │              │  │              │  │              │     │
│  │ - MainWindow │  │ - Control    │  │ - Capture    │     │
│  │ - VideoGrid  │  │ - Audio UDP  │  │ - Encode     │     │
│  │ - ChatPanel  │  │ - Video UDP  │  │ - Decode     │     │
│  │ - FileList   │  │ - Screen TCP │  │ - Playback   │     │
│  └──────────────┘  │ - Files TCP  │  └──────────────┘     │
│                    │ - Manager    │                        │
│                    └──────────────┘                        │
└─────────────────────────────────────────────────────────────┘
                        │
                        │ TCP/UDP over LAN
                        │
┌─────────────────────────────────────────────────────────────┐
│                     SERVER APPLICATION                       │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │ Control      │  │ Media        │  │ Storage      │     │
│  │ Server       │  │ Processing   │  │              │     │
│  │              │  │              │  │              │     │
│  │ - Sessions   │  │ - Audio Mix  │  │ - Files      │     │
│  │ - Chat       │  │ - Video Relay│  │ - Metadata   │     │
│  │ - Presence   │  │ - Screen     │  │              │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
└─────────────────────────────────────────────────────────────┘
```

## Component Architecture

### Client Components

#### 1. GUI Layer (`client/ui/`)

**MainWindow** (`main_window.py`)
- Primary application window
- Tab-based interface (Conference, Screen, Files)
- Signal-based communication with network layer
- Status indicators and controls

**VideoGrid** (`video_grid.py`)
- Dynamic grid layout for video streams
- Auto-sizing and aspect ratio maintenance
- Stream add/remove management

**ScreenDisplay** (`screen_view.py`)
- Screen sharing display widget
- Frame rendering and scaling
- Presenter status display

#### 2. Network Layer (`client/net/`)

**ClientManager** (`client_manager.py`)
- Central coordinator for all network components
- Lifecycle management
- Signal routing
- UDP transport setup

**ControlClient** (`control_client.py`)
- TCP connection to control server
- Login/logout
- Chat messaging
- Presence updates
- AV state synchronization

**AudioUDPClient** (`audio_udp.py`)
- UDP audio transmission
- Opus encoding
- Packet creation
- Audio reception and playback

**VideoUDPClient** (`video_udp.py`)
- UDP video transmission
- H.264 encoding
- Packet fragmentation
- Video reception and decoding

**ScreenTCPClient** (`screen_tcp.py`)
- TCP screen sharing
- Screen capture coordination
- Frame transmission
- Frame reception

**FilesTCPClient** (`files_tcp.py`)
- TCP file transfer
- Chunked uploads/downloads
- Progress tracking
- File metadata management

#### 3. Media Layer (`client/media/`)

**Capture**
- `capture_audio.py`: Microphone capture (sounddevice)
- `capture_video.py`: Webcam capture (OpenCV)
- `capture_screen.py`: Screen capture (MSS)

**Encoding**
- `encode_audio.py`: PCM to Opus encoding
- `encode_video.py`: RGB to H.264 encoding

**Decoding**
- `decode_audio.py`: Opus to PCM decoding
- `decode_video.py`: H.264 to RGB decoding

**Playback**
- `playback_audio.py`: Audio playback (sounddevice)

### Server Components

#### 1. Control Server (`server/control.py`)

**Responsibilities:**
- Session management
- User authentication
- Chat message routing
- Presence management
- AV state tracking
- Presenter control

**Protocol:** TCP (Port 6000)

**Message Types:**
- Login/Logout
- Chat messages
- Presence updates
- AV state changes
- Presenter requests

#### 2. Video UDP Server (`server/video_udp.py`)

**Responsibilities:**
- Receive video packets from clients
- Track stream addresses
- Relay packets to all other clients

**Protocol:** UDP (Port 7000)

**Packet Format:**
- Header: 24 bytes (version, type, stream_id, sequence, timestamp, etc.)
- Payload: H.264 encoded video data

#### 3. Audio UDP Server (`server/audio_udp.py`)

**Responsibilities:**
- Receive audio packets from clients
- Decode Opus streams
- Mix all audio streams
- Re-encode mixed audio
- Broadcast to all clients

**Protocol:** UDP (Port 7001)

**Mixing Algorithm:**
1. Decode each Opus stream to PCM
2. Sum PCM samples
3. Normalize (prevent clipping)
4. Apply soft limiter
5. Re-encode to Opus
6. Broadcast

#### 4. Screen TCP Server (`server/screen_tcp.py`)

**Responsibilities:**
- Receive screen frames from presenter
- Relay frames to all viewers
- Track connections
- Manage presenter state

**Protocol:** TCP (Port 6002)

**Frame Format:**
- Header: JSON (type, width, height, size, timestamp)
- Payload: JPEG compressed image

#### 5. Files TCP Server (`server/files_tcp.py`)

**Responsibilities:**
- Receive file uploads
- Store files on disk
- Track file metadata
- Stream file downloads
- Notify clients of available files

**Protocol:** TCP (Port 6001)

**Transfer Protocol:**
- Upload: Metadata → Chunks → Completion
- Download: Request → Chunks → Completion

## Data Models

### User Model (`common/schemas.py`)

```python
@dataclass
class User:
    client_id: str
    username: str
    video_enabled: bool
    audio_enabled: bool
    is_presenter: bool
```

### Session Model (`server/models.py`)

```python
@dataclass
class Session:
    room_id: str
    users: Dict[str, User]
    presenter_id: Optional[str]
```

### File Info Model (`server/models.py`)

```python
@dataclass
class FileInfo:
    file_id: str
    filename: str
    size_bytes: int
    mime_type: str
    sender_id: str
    sender_username: str
    upload_complete: bool
    path: Optional[str]
```

## Communication Protocols

### TCP Protocol

**Framing:**
- 4-byte big-endian length prefix
- Followed by message data
- Maximum frame size: 10MB

**Control Messages (JSON):**
```json
{
  "type": "login",
  "username": "Alice",
  "timestamp": 1234567890.0
}
```

### UDP Protocol

**Packet Header (24 bytes):**
```
Version (1 byte)
Packet Type (1 byte) - 0=video, 1=audio
Stream ID (2 bytes)
Sequence (4 bytes)
Timestamp MS (8 bytes)
Frame ID (4 bytes)
Fragment Index (2 bytes)
Fragment Count (2 bytes)
Codec (1 byte)
```

**Payload:**
- Video: H.264 encoded data (may be fragmented)
- Audio: Opus encoded data

## Performance Characteristics

### Latency Targets

- **Audio**: < 100ms end-to-end
- **Video**: < 200ms end-to-end
- **Screen**: < 500ms per frame
- **Chat**: < 50ms

### Bandwidth Usage

- **Video**: ~1.5 Mbps per stream (720p @ 24fps)
- **Audio**: ~32 kbps per stream
- **Screen**: Variable (depends on content)
- **Control**: Minimal (< 1 kbps)

### Resource Usage

- **CPU**: Moderate (encoding/decoding)
- **Memory**: ~100-200MB per client
- **Network**: Configurable quality settings

## Security Model

### Current Implementation

- **LAN-only**: No internet connectivity
- **No encryption**: Plaintext transmission
- **No authentication**: Username-only login
- **Trust model**: LAN participants are trusted

### Future Enhancements

- TLS for TCP connections
- DTLS for UDP connections
- Certificate-based authentication
- End-to-end encryption (optional)

## Error Handling

### Connection Failures

- Automatic reconnection (future enhancement)
- Graceful degradation
- Error messages to user

### Media Errors

- Device failure handling
- Codec error recovery
- Frame drop on congestion

### Network Errors

- UDP packet loss tolerance (jitter buffers)
- TCP retry mechanisms
- Timeout handling

## Scalability

### Current Limits

- **Max Users**: 50 (configurable)
- **Single Room**: One room per server
- **File Size**: 100MB maximum

### Bottlenecks

- **Audio Mixing**: CPU-intensive with many users
- **Video Relay**: Bandwidth-intensive
- **Server Storage**: File storage capacity

### Optimization Strategies

- Adaptive bitrate based on network conditions
- Hardware acceleration (GPU encoding)
- Selective forwarding (video only to active participants)
- File storage cleanup

## Testing Strategy

### Unit Tests

- Individual component testing
- Protocol parsing
- Encoding/decoding

### Integration Tests

- Client-server communication
- Multi-client scenarios
- Error conditions

### Performance Tests

- Latency measurements
- Bandwidth utilization
- CPU/memory usage
- Concurrent user limits

## Deployment Considerations

### Server Deployment

- Dedicated machine recommended
- Static IP address preferred
- Adequate network bandwidth
- Sufficient storage for files

### Client Deployment

- Any LAN-connected device
- Camera/microphone recommended
- Adequate processing power
- Network bandwidth consideration

### Network Requirements

- Switch/hub for multiple clients
- Adequate bandwidth (at least 2 Mbps per client for video)
- Low latency (< 50ms ping)
- Firewall configuration

## Maintenance

### Logging

- Structured logging (structlog)
- JSON format for parsing
- Configurable log levels
- Separate log files

### Monitoring

- Connection counts
- Active streams
- Resource usage
- Error rates

### Updates

- Version compatibility
- Configuration migration
- Data migration (if needed)

---

**Document Version**: 1.0  
**Last Updated**: 2024

