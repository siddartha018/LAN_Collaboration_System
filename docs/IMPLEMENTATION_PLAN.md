# LAN Collaboration System - Implementation Plan

## Project Overview

A robust, standalone, server-based multi-user communication application that operates exclusively over a Local Area Network (LAN). This system provides real-time collaboration tools including video, audio, chat, presentation, and file-sharing functionalities.

## Current Status: Phase 0 & Phase 1 Complete ✅

### Completed Components

1. **Project Structure** ✅
   - Complete directory structure
   - Common protocols and constants
   - Configuration management
   - Message schemas

2. **Server Foundation** ✅
   - TCP control server (port 6000)
   - User session management
   - Login/logout functionality
   - Chat message broadcasting
   - Presence updates
   - UDP video relay skeleton (port 7000)
   - UDP audio relay skeleton (port 7001)
   - TCP screen sharing skeleton (port 6002)
   - TCP file transfer skeleton (port 6001)

3. **Client Foundation** ✅
   - PySide6 GUI framework
   - Login interface
   - Chat interface
   - User list display
   - Control buttons (video/audio/presenter/files)
   - TCP control client connection

## Next Steps - Implementation Phases

### Phase 2: Audio Implementation (Priority: HIGH)

**Tasks:**
1. Audio capture using `sounddevice`
   - Microphone selection
   - Audio stream capture
   - Sample rate configuration

2. Opus encoding/decoding
   - Integrate `pyogg` or `opuslib`
   - Encode PCM to Opus
   - Decode Opus to PCM
   - Frame size: 20ms (960 samples @ 48kHz)

3. UDP audio transmission
   - Packetize Opus frames
   - Send via UDP with headers
   - Sequence numbering

4. Server-side audio mixing
   - Receive audio from all clients
   - Decode Opus streams
   - Mix PCM streams (sum + normalization)
   - Apply limiter/compressor
   - Re-encode mixed audio
   - Broadcast to all clients

5. Audio playback
   - Receive mixed audio stream
   - Decode Opus
   - Play via `sounddevice`
   - Jitter buffer (60-120ms)

**Files to Create:**
- `client/media/capture_audio.py`
- `client/media/encode_audio.py`
- `client/media/decode_audio.py`
- `client/media/playback_audio.py`
- `client/net/audio_udp.py`
- `server/mixing.py`

**Estimated Time:** 3-5 days

### Phase 3: Video Implementation (Priority: HIGH)

**Tasks:**
1. Video capture using OpenCV
   - Webcam selection
   - Frame capture loop
   - Resolution/fps configuration

2. H.264 encoding using PyAV
   - Encode frames to H.264
   - Bitrate control
   - Keyframe interval
   - Frame fragmentation for UDP

3. UDP video transmission
   - Fragment large frames
   - Add sequence numbers
   - Send via UDP with headers
   - Handle packet loss

4. Video frame decoding
   - Receive UDP packets
   - Reassemble fragments
   - Decode H.264 frames
   - Handle missing packets

5. Video grid UI
   - Display multiple video streams
   - Auto-layout grid
   - Video controls (mute/unmute)
   - Jitter buffer (100-250ms)

**Files to Create:**
- `client/media/capture_video.py`
- `client/media/encode_video.py`
- `client/media/decode_video.py`
- `client/ui/video_grid.py`
- `client/net/video_udp.py`
- `client/util/jitter_buffer.py`

**Estimated Time:** 4-6 days

### Phase 4: Screen Sharing (Priority: MEDIUM)

**Tasks:**
1. Screen capture
   - Full screen capture
   - Window selection (optional)
   - Frame rate control (2-5 fps)

2. Image compression
   - JPEG encoding (quality 80-90%)
   - Size optimization
   - Delta compression (optional)

3. TCP relay
   - Reliable transmission
   - Frame streaming
   - Start/stop controls

4. Presenter controls
   - Request presenter role
   - Start/stop sharing
   - Permission management

5. Screen display UI
   - Display area
   - Fullscreen option
   - Quality indication

**Files to Create:**
- `client/media/capture_screen.py`
- `client/net/screen_tcp.py`
- `client/ui/screen_view.py`
- Enhance `server/screen_tcp.py`

**Estimated Time:** 2-3 days

### Phase 5: File Sharing (Priority: MEDIUM)

**Tasks:**
1. File upload
   - File selection dialog
   - Chunked upload (64KB chunks)
   - Progress tracking
   - Metadata transmission

2. File download
   - File list display
   - Download initiation
   - Progress tracking
   - Resume capability (optional)

3. File storage
   - Server-side storage
   - File metadata management
   - Cleanup old files

4. File UI
   - Upload/download buttons
   - Progress bars
   - File list with metadata

**Files to Create:**
- `client/net/files_tcp.py`
- `client/ui/files_panel.py`
- Enhance `server/files_tcp.py`

**Estimated Time:** 2-3 days

### Phase 6: UI Polish & Integration (Priority: MEDIUM)

**Tasks:**
1. Complete UI integration
   - Connect all features
   - Status indicators
   - Error messages
   - Loading states

2. Settings dialog
   - Device selection
   - Codec settings
   - Network configuration
   - Quality presets

3. Error handling
   - Connection failures
   - Media errors
   - Network issues
   - User-friendly messages

4. Performance optimization
   - UI responsiveness
   - Memory management
   - CPU usage optimization

**Files to Create:**
- `client/ui/settings_dialog.py`
- `client/ui/status_widget.py`
- Enhance existing UI files

**Estimated Time:** 2-3 days

### Phase 7: Packaging & Documentation (Priority: LOW)

**Tasks:**
1. PyInstaller packaging
   - Server executable
   - Client executable
   - Include dependencies
   - Cross-platform builds

2. Documentation
   - Architecture document
   - User guide
   - Setup instructions
   - Troubleshooting guide

3. Testing
   - Unit tests (optional)
   - Integration tests
   - Multi-client testing
   - Performance testing

**Files to Create:**
- `docs/ARCHITECTURE.md`
- `docs/USER_GUIDE.md`
- `docs/SETUP.md`
- `scripts/build.py`

**Estimated Time:** 2-3 days

## Quick Start Guide

### Prerequisites
```bash
pip install -r requirements.txt
```

### Running the Server
```bash
# Option 1: Direct Python
cd lan-collab/server
python main.py

# Option 2: Using script
python scripts/start_server.py
```

### Running the Client
```bash
# Option 1: Direct Python
cd lan-collab/client
python main.py

# Option 2: Using script
python scripts/start_client.py
```

### Testing Current Features
1. Start server (should see "Control server started")
2. Start client (GUI should appear)
3. Enter username and click "Connect"
4. Verify connection status
5. Send chat messages (should appear in chat panel)
6. Check user list updates

## Network Ports

- **TCP Control**: 6000 (login, chat, presence)
- **TCP File Transfer**: 6001 (file uploads/downloads)
- **TCP Screen Sharing**: 6002 (screen relay)
- **UDP Video**: 7000 (video streaming)
- **UDP Audio**: 7001 (audio streaming)

## Configuration

Server config: `server/config.yaml`
Client config: `client/config.yaml`

Edit these files to change:
- Server host/ports
- Media quality settings
- File storage paths
- Logging levels

## Known Limitations (Current)

1. **Audio/Video**: Not yet implemented (skeleton only)
2. **Screen Sharing**: Not yet implemented (skeleton only)
3. **File Transfer**: Not yet implemented (skeleton only)
4. **Heartbeat**: Basic implementation, needs improvement
5. **Error Recovery**: Limited error handling
6. **UDP Address Mapping**: Simplified, needs proper client-to-address tracking

## Future Enhancements

- Multi-room support
- End-to-end encryption
- Recording capabilities
- Whiteboard/annotation
- Text file editing
- Push-to-talk
- Bandwidth adaptation
- Hardware acceleration

## Development Notes

- All networking uses `asyncio`
- GUI uses PySide6 (Qt6)
- Media processing uses PyAV (FFmpeg)
- Logging uses `structlog`
- Configuration uses YAML

## Contact & Support

For issues or questions, refer to the project documentation or create an issue in the repository.

