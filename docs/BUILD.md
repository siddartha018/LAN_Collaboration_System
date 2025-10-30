# LAN Collaboration System - Build Guide

## Building Executables with PyInstaller

This guide explains how to create standalone executables for the LAN Collaboration System.

## Prerequisites

```bash
pip install pyinstaller
```

## Server Build

### Basic Build

```bash
cd server
pyinstaller --onefile --name lan-collab-server main.py
```

### Advanced Build with Config

```bash
pyinstaller --onefile \
    --name lan-collab-server \
    --add-data "config.yaml:." \
    --hidden-import structlog \
    --hidden-import yaml \
    --hidden-import asyncio \
    main.py
```

### Output

Executable will be in `dist/lan-collab-server` (Linux/macOS) or `dist/lan-collab-server.exe` (Windows)

## Client Build

### Basic Build

```bash
cd client
pyinstaller --onefile --windowed --name lan-collab-client main.py
```

### Advanced Build with Config and Resources

```bash
pyinstaller --onefile \
    --windowed \
    --name lan-collab-client \
    --add-data "config.yaml:." \
    --hidden-import PySide6 \
    --hidden-import structlog \
    --hidden-import yaml \
    --hidden-import asyncio \
    main.py
```

### Output

Executable will be in `dist/lan-collab-client` (Linux/macOS) or `dist/lan-collab-client.exe` (Windows)

## Spec Files (Advanced)

### Create Spec File

```bash
pyinstaller --name lan-collab-server --onefile main.py
# This creates lan-collab-server.spec
```

### Edit Spec File

Edit `lan-collab-server.spec` to customize build:

```python
# -*- mode: python ; coding: utf-8 -*-

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[('config.yaml', '.')],
    hiddenimports=['structlog', 'yaml', 'asyncio'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='lan-collab-server',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
)
```

### Build from Spec

```bash
pyinstaller lan-collab-server.spec
```

## Platform-Specific Notes

### Windows

- May need Visual C++ Redistributable
- Codecs may need to be bundled separately
- Consider using `--icon` for custom icon

### Linux

- May need to bundle system libraries
- Use `ldd` to check dependencies
- Consider AppImage format for distribution

### macOS

- May need code signing for distribution
- Bundle as .app for better integration
- Use `--icon` for .icns file

## Troubleshooting Builds

### Missing Modules

Add to `--hidden-import`:
```bash
--hidden-import missing_module_name
```

### Data Files Not Found

Use `--add-data`:
```bash
--add-data "source:dest"
# Linux/macOS use colon (:)
# Windows use semicolon (;)
```

### Large Executable Size

- Use `--exclude-module` to remove unused modules
- Consider `--onedir` instead of `--onefile`
- Use UPX compression: `--upx-dir=/path/to/upx`

## Distribution

### Creating Installer

**Windows**: Use Inno Setup or NSIS  
**Linux**: Create .deb/.rpm package  
**macOS**: Create .dmg installer

### Including Dependencies

- Bundle config files
- Include README/User Guide
- Provide setup instructions

---

**Build Guide Version**: 1.0  
**Last Updated**: 2024

