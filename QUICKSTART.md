# Quick Start Commands

## 1. Install Dependencies

```bash
cd /Users/nallellasiddartha/projects/fims/lan-collab
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## 2. Start Server

```bash
# Terminal 1
cd /Users/nallellasiddartha/projects/fims/lan-collab
source venv/bin/activate
python scripts/start_server.py
```

**Get Server IP:**
```bash
# macOS
ipconfig getifaddr en0

# Linux
hostname -I | awk '{print $1}'

# Windows
ipconfig
```

## 3. Configure Client

```bash
# Edit client/config.yaml
# Change server.host to your server IP
nano client/config.yaml
```

## 4. Start Client

```bash
# Terminal 2
cd /Users/nallellasiddartha/projects/fims/lan-collab
source venv/bin/activate
python scripts/start_client.py
```

## 5. Test Connection

```bash
# Test if server ports are accessible
python scripts/test_connection.py YOUR_SERVER_IP
```

## 6. Basic Testing

1. **Connect**: Enter username, click "Connect"
2. **Chat**: Type message, press Enter
3. **Video**: Click "Start Video"
4. **Audio**: Click "Unmute Audio"
5. **Screen**: Click "Request Presenter" → "Start Presenting"
6. **Files**: Click "Upload File" → Select file

## Troubleshooting

```bash
# Check if ports are in use
lsof -i :6000
lsof -i :7000

# Test network connectivity
ping YOUR_SERVER_IP
telnet YOUR_SERVER_IP 6000
```

**See full testing guide:** `docs/TESTING.md`

