# LAN Collaboration System - Setup Guide

## Installation

### Prerequisites

**Required:**
- Python 3.11 or higher
- pip (Python package manager)
- Network adapter (LAN connection)
- Operating System: Windows 10/11, Linux, or macOS

**Optional:**
- Camera (for video)
- Microphone (for audio)
- Speakers/Headphones (for audio)

### Step 1: Download/Clone Project

```bash
# If using git
git clone <repository-url>
cd lan-collab

# Or download and extract ZIP file
# Navigate to extracted directory
```

### Step 2: Create Virtual Environment (Recommended)

**Windows:**
```cmd
python -m venv venv
venv\Scripts\activate
```

**Linux/macOS:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

**Note**: Installation may take several minutes as it includes:
- PySide6 (large GUI framework)
- PyAV (video codecs)
- OpenCV (computer vision)

### Step 4: Verify Installation

```bash
python --version  # Should show 3.11+
python -c "import PySide6; print('PySide6 OK')"
python -c "import av; print('PyAV OK')"
python -c "import cv2; print('OpenCV OK')"
```

## Server Configuration

### Basic Setup

1. **Edit Server Config** (`server/config.yaml`):

```yaml
server:
  host: "0.0.0.0"  # Listen on all interfaces
  control_port: 6000
  file_port: 6001
  screen_port: 6002
  video_udp_port: 7000
  audio_udp_port: 7001
```

2. **Note Your Server IP Address:**

**Windows:**
```cmd
ipconfig
# Look for IPv4 Address under your network adapter
```

**Linux/macOS:**
```bash
ifconfig
# Or
ip addr show
# Look for inet address
```

### Firewall Configuration

**Windows:**
1. Open Windows Defender Firewall
2. Click "Advanced Settings"
3. Create Inbound Rules for:
   - TCP Ports: 6000, 6001, 6002
   - UDP Ports: 7000, 7001
4. Allow connections

**Linux (iptables):**
```bash
sudo iptables -A INPUT -p tcp --dport 6000 -j ACCEPT
sudo iptables -A INPUT -p tcp --dport 6001 -j ACCEPT
sudo iptables -A INPUT -p tcp --dport 6002 -j ACCEPT
sudo iptables -A INPUT -p udp --dport 7000 -j ACCEPT
sudo iptables -A INPUT -p udp --dport 7001 -j ACCEPT
```

**macOS:**
1. System Preferences → Security & Privacy → Firewall
2. Click "Firewall Options"
3. Add Python to allowed applications
4. Or disable firewall for testing

### Storage Setup

1. **Create Files Directory:**
```bash
mkdir server/files
```

2. **Set Permissions (Linux/macOS):**
```bash
chmod 755 server/files
```

## Client Configuration

### Basic Setup

1. **Edit Client Config** (`client/config.yaml`):

```yaml
server:
  host: "192.168.1.100"  # Replace with your server IP
  control_port: 6000
  file_port: 6001
  screen_port: 6002
  video_udp_port: 7000
  audio_udp_port: 7001
```

2. **Update Server IP:**
   - Replace `192.168.1.100` with your actual server IP
   - Save the file

### Device Selection

**Camera/Microphone:**
- Devices are auto-detected on startup
- Default devices are used automatically
- Can be changed in settings (future feature)

**Permissions (macOS):**
- System Preferences → Security & Privacy
- Grant camera and microphone access to Terminal/Python

## Running the Application

### Starting the Server

**Option 1: Direct Python**
```bash
cd server
python main.py
```

**Option 2: Using Script**
```bash
python scripts/start_server.py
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

### Starting Clients

**On Each Client Machine:**

1. **Update Config:**
   - Edit `client/config.yaml`
   - Set correct server IP

2. **Start Client:**
```bash
python scripts/start_client.py
```

**Expected Output:**
- GUI window opens
- Status shows "Disconnected"
- Ready to connect

## Network Setup

### LAN Requirements

**Minimum:**
- All devices on same network segment
- Switch/hub for multiple clients
- Adequate bandwidth (2+ Mbps per client for video)

**Recommended:**
- Gigabit Ethernet switch
- Wired connections (not WiFi)
- Low latency (< 50ms ping)

### Testing Connectivity

**From Client to Server:**
```bash
ping [server-ip]
# Should get replies

telnet [server-ip] 6000
# Should connect (Ctrl+] to exit)
```

**Verify Ports:**
```bash
# Linux/macOS
netstat -an | grep 6000
netstat -an | grep 7000

# Windows
netstat -an | findstr 6000
netstat -an | findstr 7000
```

## Troubleshooting Setup

### Python Issues

**Python not found:**
```bash
# Check installation
which python
which python3

# Use python3 explicitly
python3 scripts/start_server.py
```

**Permission denied:**
```bash
# Linux/macOS: Make scripts executable
chmod +x scripts/*.py
```

### Dependency Issues

**Import errors:**
```bash
# Verify virtual environment
which python  # Should show venv path

# Reinstall dependencies
pip install --upgrade -r requirements.txt
```

**PyAV issues:**
```bash
# May need system FFmpeg
# Ubuntu/Debian:
sudo apt-get install ffmpeg

# macOS:
brew install ffmpeg

# Windows:
# Download from ffmpeg.org
```

**Opuslib issues:**
```bash
# May need system Opus
# Ubuntu/Debian:
sudo apt-get install libopus-dev

# macOS:
brew install opus
```

### Network Issues

**Can't connect:**
1. Verify server IP is correct
2. Check server is running
3. Test ping connectivity
4. Verify firewall settings
5. Check network subnet

**Port already in use:**
```bash
# Find process using port
# Linux/macOS:
lsof -i :6000

# Windows:
netstat -ano | findstr :6000
```

### Permission Issues

**macOS Camera/Microphone:**
- System Preferences → Security & Privacy
- Grant access to Terminal/Python

**Linux Audio:**
```bash
# Add user to audio group
sudo usermod -a -G audio $USER
# Log out and back in
```

**File Permissions:**
```bash
# Server files directory
chmod 755 server/files
```

## Production Deployment

### Server as Service

**Linux (systemd):**
```ini
# /etc/systemd/system/lan-collab-server.service
[Unit]
Description=LAN Collaboration Server
After=network.target

[Service]
Type=simple
User=youruser
WorkingDirectory=/path/to/lan-collab/server
ExecStart=/path/to/venv/bin/python main.py
Restart=always

[Install]
WantedBy=multi-user.target
```

**Enable service:**
```bash
sudo systemctl enable lan-collab-server
sudo systemctl start lan-collab-server
```

### Client Auto-Start

**Windows:**
- Create shortcut in Startup folder
- Or use Task Scheduler

**Linux/macOS:**
- Add to desktop environment autostart
- Or use cron/systemd user service

### Logging

**Server Logs:**
```yaml
# server/config.yaml
logging:
  level: "INFO"
  file: "/var/log/lan-collab-server.log"
```

**Rotate Logs:**
```bash
# Use logrotate
# /etc/logrotate.d/lan-collab-server
/var/log/lan-collab-server.log {
    daily
    rotate 7
    compress
    missingok
    notifempty
}
```

## Building Executables

### Using PyInstaller

**Install PyInstaller:**
```bash
pip install pyinstaller
```

**Build Server:**
```bash
cd server
pyinstaller --onefile --name lan-collab-server \
    --add-data "config.yaml:." \
    main.py
```

**Build Client:**
```bash
cd client
pyinstaller --onefile --windowed --name lan-collab-client \
    --add-data "config.yaml:." \
    main.py
```

**Note**: Executables will be in `dist/` directory

### Including Codecs

**For PyAV:**
- May need to bundle FFmpeg libraries
- Use `--add-binary` option

**For Opus:**
- May need to bundle Opus libraries
- Platform-specific

## Security Considerations

### Current Implementation

- **No encryption**: Data transmitted in plaintext
- **LAN-only**: Designed for trusted networks
- **No authentication**: Username-only login

### Hardening (Future)

- Enable TLS for TCP connections
- Enable DTLS for UDP connections
- Certificate-based authentication
- End-to-end encryption

## Performance Tuning

### Server Optimization

```yaml
# server/config.yaml
session:
  max_users: 30  # Reduce if server can't handle 50

media:
  video_bitrate: 1000000  # Reduce bandwidth usage
  audio_bitrate: 24000    # Reduce audio quality
```

### Client Optimization

```yaml
# client/config.yaml
media:
  video_width: 640   # Lower resolution
  video_height: 480
  video_fps: 15      # Lower frame rate
```

## Maintenance

### Regular Tasks

- **Clean old files**: Remove files older than X days
- **Monitor logs**: Check for errors
- **Update dependencies**: Keep packages current
- **Backup config**: Save configuration files

### Backup

**Important files:**
- `server/config.yaml`
- `client/config.yaml`
- `server/files/` (if storing important files)

---

**Setup Guide Version**: 1.0  
**Last Updated**: 2024

