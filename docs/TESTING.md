# Quick Start & Testing Guide

## Prerequisites Check

```bash
# Check Python version (must be 3.11+)
python3 --version

# Navigate to project directory
cd /Users/nallellasiddartha/projects/fims/lan-collab

# Create virtual environment (if not already done)
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies (if not already installed)
pip install -r requirements.txt
```

## Step 1: Start the Server

### Terminal 1 - Server

```bash
cd /Users/nallellasiddartha/projects/fims/lan-collab

# Activate virtual environment
source venv/bin/activate

# Start server
cd server
python main.py

# OR use the script
python ../scripts/start_server.py
```

**Expected Output:**
```
INFO: Control server started (host=0.0.0.0, port=6000)
INFO: Video UDP server started (host=0.0.0.0, port=7000)
INFO: Audio UDP server started (host=0.0.0.0, port=7001)
INFO: Screen TCP server started (host=0.0.0.0, port=6002)
INFO: File transfer TCP server started (host=0.0.0.0, port=6001)
INFO: Server is running. Press Ctrl+C to stop.
```

### Find Server IP Address

```bash
# macOS/Linux
ifconfig | grep "inet " | grep -v 127.0.0.1

# Or more specific
ipconfig getifaddr en0  # macOS
hostname -I | awk '{print $1}'  # Linux

# Windows
ipconfig
# Look for IPv4 Address under your network adapter
```

**Note the IP address** (e.g., `192.168.1.100`)

## Step 2: Configure Client

```bash
# Edit client config
cd /Users/nallellasiddartha/projects/fims/lan-collab
nano client/config.yaml  # or use your preferred editor

# Update this line:
server:
  host: "192.168.1.100"  # Replace with your server IP
```

## Step 3: Start Client(s)

### Terminal 2 - Client 1

```bash
cd /Users/nallellasiddartha/projects/fims/lan-collab

# Activate virtual environment
source venv/bin/activate

# Start client
cd client
python main.py

# OR use the script
python ../scripts/start_client.py
```

**Expected Output:**
- GUI window opens
- Status bar shows "Disconnected"
- Ready to connect

### Terminal 3 - Client 2 (for testing)

```bash
# Repeat the same steps on another machine or terminal
# (For testing, you can run multiple clients on same machine)
```

## Step 4: Testing All Functionality

### Test 1: Connection & Login

**Procedure:**
1. In Client 1 window:
   - Enter username: `Alice`
   - Click "Connect"
   - Status should show: "Connected as Alice"

2. In Client 2 window:
   - Enter username: `Bob`
   - Click "Connect"
   - Status should show: "Connected as Bob"

**Expected Result:**
- ✅ Both clients connected
- ✅ User list shows both users
- ✅ Status bar shows connection status

**Verify:**
```bash
# Check server logs - should show:
INFO: Client connected: client_id=...
INFO: Login successful: username=Alice
INFO: Login successful: username=Bob
```

### Test 2: Chat Functionality

**Procedure:**
1. In Client 1 (Alice):
   - Type message: `Hello everyone!`
   - Press Enter or click Send

2. In Client 2 (Bob):
   - Type message: `Hi Alice!`
   - Press Enter or click Send

**Expected Result:**
- ✅ Messages appear in both clients' chat panels
- ✅ Messages show sender username
- ✅ Chat history maintained

**Verify:**
- Check chat panel in both windows
- Messages should appear in chronological order

### Test 3: Audio Conferencing

**Procedure:**
1. In Client 1:
   - Click "Unmute Audio" button
   - Speak into microphone
   - Status should show audio enabled

2. In Client 2:
   - Click "Unmute Audio" button
   - Speak into microphone

**Expected Result:**
- ✅ Both clients can hear each other
- ✅ Audio mixed properly (both voices heard simultaneously)
- ✅ Low latency (< 100ms typically)

**Verify:**
- Check server logs for audio packets
- Audio should play in speakers/headphones
- Visual feedback in UI (if implemented)

**Troubleshooting:**
```bash
# Check audio devices
python -c "import sounddevice as sd; print(sd.query_devices())"

# Test microphone permissions (macOS)
# System Preferences → Security & Privacy → Microphone
```

### Test 4: Video Conferencing

**Procedure:**
1. In Client 1:
   - Click "Start Video" button
   - Allow camera permissions if prompted
   - Video should appear in grid

2. In Client 2:
   - Click "Start Video" button
   - Video should appear in grid

**Expected Result:**
- ✅ Video streams appear in both clients
- ✅ Grid layout adjusts automatically
- ✅ Video quality is acceptable
- ✅ Frame rate ~24 fps

**Verify:**
- Video grid shows both participants
- Video streams are smooth
- Resolution is 1280x720 (or configured)

**Troubleshooting:**
```bash
# Check camera permissions (macOS)
# System Preferences → Security & Privacy → Camera

# Test camera access
python -c "import cv2; cap = cv2.VideoCapture(0); print('Camera OK' if cap.isOpened() else 'Camera Failed'); cap.release()"
```

### Test 5: Screen Sharing

**Procedure:**
1. In Client 1 (Alice):
   - Click "Request Presenter" button
   - Wait for presenter role to be granted
   - Click "Start Presenting" (if available)
   - Screen should start sharing

2. In Client 2 (Bob):
   - Switch to "Screen Share" tab
   - Should see Alice's screen

**Expected Result:**
- ✅ Screen sharing starts
- ✅ Bob sees Alice's screen
- ✅ Frame rate ~3-5 fps
- ✅ Screen updates in real-time

**Verify:**
- Screen display widget shows shared screen
- Frame updates are visible
- Presenter status displayed

**Stop Screen Sharing:**
- Click "Stop Presenting" in Client 1
- Screen sharing stops

### Test 6: File Sharing

**Procedure:**
1. **Upload File (Client 1):**
   - Switch to "Files" tab
   - Click "Upload File" button
   - Select a test file (e.g., a small text file or image)
   - File should upload

2. **Download File (Client 2):**
   - Switch to "Files" tab
   - File should appear in list
   - Select the file
   - Click "Download Selected"
   - Choose save location
   - File should download

**Expected Result:**
- ✅ File appears in file list after upload
- ✅ File shows correct size and sender
- ✅ Download completes successfully
- ✅ Downloaded file matches original

**Verify:**
```bash
# Check server storage
ls -lh server/files/

# Verify file contents match
diff original_file.txt downloaded_file.txt
```

**Test with Different File Types:**
- Small text file (< 1MB)
- Image file (1-5MB)
- Larger file (up to 100MB)
- Multiple files simultaneously

### Test 7: Multiple Users (3+ Clients)

**Procedure:**
1. Start 3-4 clients on different machines
2. Connect all clients
3. Enable video/audio on all
4. Test chat with all users
5. Have one user share screen

**Expected Result:**
- ✅ All users appear in video grid
- ✅ Audio mixed properly (all voices heard)
- ✅ Chat works for all users
- ✅ Screen sharing visible to all

**Verify:**
- Grid layout adjusts for multiple users
- Performance remains acceptable
- No audio/video sync issues

### Test 8: Disconnection Handling

**Procedure:**
1. Connect multiple clients
2. Disconnect one client (close window)
3. Observe behavior

**Expected Result:**
- ✅ User removed from presence list
- ✅ Video stream stops
- ✅ Other clients handle gracefully
- ✅ Server logs show disconnection

**Verify:**
- Check server logs for cleanup messages
- Other clients' user lists update
- No errors in remaining clients

## Comprehensive Test Checklist

### Connection & Presence
- [ ] Server starts successfully
- [ ] Client connects to server
- [ ] Login with username works
- [ ] User appears in presence list
- [ ] Multiple users can connect
- [ ] Disconnection handled gracefully

### Chat
- [ ] Send message works
- [ ] Receive message works
- [ ] Multiple users can chat
- [ ] Chat history maintained
- [ ] Username displayed correctly

### Audio
- [ ] Microphone capture works
- [ ] Audio transmission works
- [ ] Audio reception works
- [ ] Audio playback works
- [ ] Multiple users' audio mixed
- [ ] Mute/unmute works
- [ ] Low latency (< 100ms)

### Video
- [ ] Camera capture works
- [ ] Video encoding works
- [ ] Video transmission works
- [ ] Video reception works
- [ ] Video decoding works
- [ ] Video display works
- [ ] Multiple users' video displayed
- [ ] Grid layout adjusts
- [ ] Start/stop video works

### Screen Sharing
- [ ] Presenter request works
- [ ] Presenter role granted
- [ ] Screen capture works
- [ ] Screen transmission works
- [ ] Screen reception works
- [ ] Screen display works
- [ ] Stop presenting works
- [ ] Presenter role revoked

### File Sharing
- [ ] File upload works
- [ ] File appears in list
- [ ] File download works
- [ ] File integrity maintained
- [ ] Multiple files supported
- [ ] File size limits enforced
- [ ] Progress tracking works

### Performance
- [ ] Low latency audio/video
- [ ] Acceptable frame rates
- [ ] Bandwidth usage reasonable
- [ ] CPU usage acceptable
- [ ] Memory usage reasonable
- [ ] No memory leaks

## Troubleshooting Commands

### Check Server Status

```bash
# Check if server is running
lsof -i :6000  # Control port
lsof -i :7000  # Video UDP port
lsof -i :7001  # Audio UDP port

# Or netstat
netstat -an | grep 6000
netstat -an | grep 7000
```

### Test Network Connectivity

```bash
# Test TCP connection
telnet 192.168.1.100 6000
# Should connect (Ctrl+] to exit)

# Test ping
ping 192.168.1.100

# Test UDP (need custom tool)
# Or check with tcpdump
sudo tcpdump -i any port 7000
```

### Check Dependencies

```bash
# Test all imports
python3 -c "import PySide6; print('PySide6 OK')"
python3 -c "import av; print('PyAV OK')"
python3 -c "import cv2; print('OpenCV OK')"
python3 -c "import sounddevice; print('sounddevice OK')"
python3 -c "import opuslib; print('opuslib OK')"
python3 -c "import mss; print('MSS OK')"
```

### Debug Mode

```bash
# Run with verbose logging
# Edit config.yaml to set log level to DEBUG

# Or set environment variable
export LOG_LEVEL=DEBUG
python server/main.py
```

## Quick Test Script

Create a test script `test_connection.py`:

```python
#!/usr/bin/env python3
"""Quick connection test."""
import socket
import sys

def test_port(host, port, protocol='TCP'):
    """Test if port is open."""
    try:
        if protocol == 'TCP':
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(2)
            result = sock.connect_ex((host, port))
            sock.close()
            return result == 0
        else:  # UDP
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.settimeout(2)
            sock.sendto(b'test', (host, port))
            return True
    except Exception as e:
        print(f"Error testing {protocol} {port}: {e}")
        return False

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python test_connection.py <server_ip>")
        sys.exit(1)
    
    host = sys.argv[1]
    ports = [
        (6000, 'TCP', 'Control'),
        (6001, 'TCP', 'Files'),
        (6002, 'TCP', 'Screen'),
        (7000, 'UDP', 'Video'),
        (7001, 'UDP', 'Audio'),
    ]
    
    print(f"Testing connection to {host}...")
    all_ok = True
    for port, protocol, name in ports:
        ok = test_port(host, port, protocol)
        status = "✓" if ok else "✗"
        print(f"{status} {name} ({protocol} {port})")
        if not ok:
            all_ok = False
    
    if all_ok:
        print("\n✓ All ports accessible!")
    else:
        print("\n✗ Some ports not accessible. Check firewall and server status.")
```

**Usage:**
```bash
python test_connection.py 192.168.1.100
```

## Automated Testing

For automated testing, you can create test scripts:

```bash
# Run all tests
python -m pytest tests/  # If pytest tests are created

# Or manual test script
python scripts/test_all.py
```

## Performance Testing

```bash
# Monitor CPU and memory
top -p $(pgrep -f "python.*main.py")

# Monitor network
sudo iftop -i en0  # macOS
sudo iftop -i eth0  # Linux

# Monitor bandwidth
sudo nethogs  # Per-process bandwidth
```

## Cleanup

```bash
# Stop server
Ctrl+C in server terminal

# Stop clients
Close GUI windows

# Clean up files
rm -rf server/files/*

# Clean logs
rm server.log  # if exists
```

---

**Testing Complete!** All features should work end-to-end. If any test fails, check the troubleshooting section or server logs.

