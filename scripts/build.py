#!/usr/bin/env python3
"""
Build script for creating standalone executables.
"""

import os
import sys
import subprocess
from pathlib import Path

def build_server():
    """Build server executable."""
    print("Building server executable...")
    server_dir = Path(__file__).parent.parent / "server"
    os.chdir(server_dir)
    
    cmd = [
        "pyinstaller",
        "--onefile",
        "--name", "lan-collab-server",
        "--add-data", "config.yaml:.",
        "--hidden-import", "structlog",
        "--hidden-import", "yaml",
        "--hidden-import", "asyncio",
        "main.py"
    ]
    
    try:
        subprocess.run(cmd, check=True)
        print("✓ Server executable built successfully!")
        print(f"  Location: {server_dir / 'dist' / 'lan-collab-server'}")
    except subprocess.CalledProcessError as e:
        print(f"✗ Server build failed: {e}")
        return False
    
    return True

def build_client():
    """Build client executable."""
    print("Building client executable...")
    client_dir = Path(__file__).parent.parent / "client"
    os.chdir(client_dir)
    
    cmd = [
        "pyinstaller",
        "--onefile",
        "--windowed",
        "--name", "lan-collab-client",
        "--add-data", "config.yaml:.",
        "--hidden-import", "PySide6",
        "--hidden-import", "structlog",
        "--hidden-import", "yaml",
        "--hidden-import", "asyncio",
        "main.py"
    ]
    
    try:
        subprocess.run(cmd, check=True)
        print("✓ Client executable built successfully!")
        print(f"  Location: {client_dir / 'dist' / 'lan-collab-client'}")
    except subprocess.CalledProcessError as e:
        print(f"✗ Client build failed: {e}")
        return False
    
    return True

def main():
    """Main build function."""
    if len(sys.argv) > 1:
        if sys.argv[1] == "server":
            build_server()
        elif sys.argv[1] == "client":
            build_client()
        else:
            print("Usage: python build.py [server|client|all]")
    else:
        print("Building both server and client...")
        build_server()
        build_client()
        print("\n✓ Build complete!")

if __name__ == "__main__":
    main()

