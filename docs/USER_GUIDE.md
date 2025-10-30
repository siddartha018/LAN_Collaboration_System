# LAN Collaboration System - User Guide

## Getting Started

### Initial Setup

1. **Install Python 3.11+**
   - Download from python.org
   - Verify installation: `python --version`

2. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Server**
   - Edit `server/config.yaml` if needed
   - Default settings work for most cases

4. **Configure Client**
   - Edit `client/config.yaml`
   - Set `server.host` to your server IP address

## Running the Application

### Starting the Server

1. Open terminal/command prompt
2. Navigate to project directory
3. Run: `python scripts/start_server.py`
4. Note the server IP address (shown in console)

### Starting Clients

1. On each client machine:
   - Update `client/config.yaml` with server IP
   - Run: `python scripts/start_client.py`
   - Application window will open

## Using the Application

### Connecting

1. **Enter Username**
   - Type your display name in the username field
   - Click "Connect"

2. **Verify Connection**
   - Status bar shows "Connected as [username]"
   - User list updates with all participants

### Video Conferencing

**Enable Video:**
1. Click "Start Video" button
2. Allow camera permissions if prompted
3. Your video appears in the grid
4. Other participants see your video

**Disable Video:**
- Click "Stop Video" button
- Video stream stops

**Video Grid:**
- Automatically arranges participant videos
- Layout adjusts based on number of participants
- Supports up to 16 visible streams

### Audio Conferencing

**Enable Audio:**
1. Click "Unmute Audio" button
2. Allow microphone permissions if prompted
3. Your audio is transmitted to all participants
4. You hear mixed audio from all participants

**Disable Audio:**
- Click "Mute Audio" button
- Microphone input stops

**Audio Quality:**
- Uses Opus codec (high quality, low latency)
- Server mixes all audio streams
- Automatic echo cancellation (basic)

### Screen Sharing

**Becoming Presenter:**
1. Click "Request Presenter" button
2. Wait for presenter role to be granted
3. Controls become available

**Starting Screen Share:**
1. Ensure you're the presenter
2. Click "Start Presenting" (if available)
3. Your screen is shared to all participants
4. FPS: ~3-5 frames per second

**Stopping Screen Share:**
1. Click "Stop Presenting" button
2. Screen sharing stops

**Viewing Shared Screen:**
- Automatically displays when presenter shares
- Full screen available (double-click)
- Status shows presenter name

### Chat

**Sending Messages:**
1. Type message in chat input field
2. Press Enter or click send
3. Message appears in chat history

**Chat Features:**
- Real-time delivery
- Shows sender username
- Timestamp (optional)
- Scrollable history

### File Sharing

**Uploading Files:**
1. Click "Upload File" button
2. Select file from dialog
3. File uploads in background
4. Progress shown in status (if implemented)
5. File becomes available to all participants

**Downloading Files:**
1. Select file from list
2. Click "Download Selected"
3. Choose save location
4. File downloads to selected location
5. Progress shown (if implemented)

**File Limits:**
- Maximum file size: 100MB (configurable)
- Supported formats: All file types
- Storage: Server stores files temporarily

## Interface Overview

### Main Window Layout

**Left Sidebar:**
- Login section
- User list
- Chat panel

**Right Content Area:**
- Conference tab (video grid)
- Screen Share tab (presenter screen)
- Files tab (file list)

**Bottom Status Bar:**
- Connection status
- Current user info
- Error messages

### Controls

**Conference Tab:**
- Start/Stop Video button
- Unmute/Mute Audio button

**Screen Share Tab:**
- Request Presenter button
- Stop Presenting button

**Files Tab:**
- Upload File button
- Download Selected button

## Tips and Best Practices

### Performance

- **Video Quality**: Lower resolution for better performance
- **Frame Rate**: 24fps is optimal balance
- **Bandwidth**: Ensure adequate LAN bandwidth
- **CPU**: Close unnecessary applications

### Audio Quality

- **Microphone**: Use good quality microphone
- **Environment**: Minimize background noise
- **Speakers**: Use headphones to prevent echo
- **Distance**: Stay close to microphone

### Screen Sharing

- **Resolution**: Lower resolution = better performance
- **Content**: Static content shares better
- **FPS**: 3-5 fps sufficient for presentations
- **Window**: Share specific window if possible

### Network

- **Latency**: Keep ping < 50ms for best experience
- **Bandwidth**: At least 2 Mbps per client for video
- **Switches**: Use managed switches for better performance
- **WiFi**: Wired connection preferred

## Troubleshooting

### Can't Connect to Server

**Symptoms:**
- "Connection failed" message
- Status shows "Disconnected"

**Solutions:**
1. Verify server IP in client config
2. Check server is running
3. Ping server: `ping [server-ip]`
4. Check firewall settings
5. Verify network connectivity

### Video Not Working

**Symptoms:**
- Black screen
- "No video" message
- Camera not detected

**Solutions:**
1. Check camera permissions
2. Verify camera is not in use by another app
3. Try different camera device
4. Check video codec installation
5. Restart application

### Audio Not Working

**Symptoms:**
- No sound
- Can't hear others
- Others can't hear you

**Solutions:**
1. Check microphone permissions
2. Verify audio device selection
3. Check volume levels
4. Test microphone in system settings
5. Verify Opus codec installation

### Screen Sharing Not Working

**Symptoms:**
- "Waiting for presenter" message
- Presenter controls disabled
- No screen displayed

**Solutions:**
1. Request presenter role
2. Wait for presenter grant
3. Check TCP port 6002 accessibility
4. Verify screen capture permissions (macOS)
5. Check presenter is sharing

### File Transfer Fails

**Symptoms:**
- Upload fails
- Download incomplete
- File not appearing

**Solutions:**
1. Check file size (max 100MB)
2. Verify server storage space
3. Check TCP port 6001 accessibility
4. Verify file permissions
5. Check network stability

## Keyboard Shortcuts

Currently, no keyboard shortcuts are implemented. Future versions may include:
- Ctrl+M: Toggle microphone
- Ctrl+V: Toggle video
- Ctrl+S: Start/stop screen share
- Enter: Send chat message

## Advanced Configuration

### Custom Video Settings

Edit `client/config.yaml`:
```yaml
media:
  video_width: 1920      # Higher resolution
  video_height: 1080
  video_fps: 30           # Higher frame rate
  video_bitrate: 3000000  # Higher bitrate
```

### Custom Audio Settings

```yaml
media:
  audio_sample_rate: 48000
  audio_bitrate: 64000    # Higher quality
```

### Server Tuning

Edit `server/config.yaml`:
```yaml
session:
  max_users: 100          # More users
  heartbeat_interval: 3.0 # Faster heartbeat

files:
  max_file_size: 500000000  # 500MB limit
```

## Limitations

### Known Limitations

- Single room only (no multi-room)
- No encryption (LAN-only assumption)
- No recording capabilities
- Limited error recovery
- No mobile client

### System Requirements

- Python 3.11+
- Windows 10/11, Linux, or macOS
- Camera/microphone (optional)
- LAN network connection
- Adequate bandwidth

## Getting Help

### Common Issues

Most issues are covered in the Troubleshooting section above.

### Logs

Check logs for detailed error information:
- Server: `server.log` (if configured)
- Client: Console output

### Configuration

Verify configuration files:
- `server/config.yaml`
- `client/config.yaml`

### Network

Test network connectivity:
```bash
ping [server-ip]
telnet [server-ip] 6000
```

---

**User Guide Version**: 1.0  
**Last Updated**: 2024

