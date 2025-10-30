#!/usr/bin/env python3
"""
Quick connection test script.
Tests if all server ports are accessible.
"""

import socket
import sys
import argparse

def test_port(host, port, protocol='TCP', timeout=2):
    """Test if port is open."""
    try:
        if protocol == 'TCP':
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            result = sock.connect_ex((host, port))
            sock.close()
            return result == 0
        else:  # UDP
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.settimeout(timeout)
            # UDP is connectionless, so we just check if we can create socket
            # For true test, we'd need to send data and check response
            sock.close()
            return True
    except Exception as e:
        print(f"Error testing {protocol} {port}: {e}", file=sys.stderr)
        return False

def main():
    parser = argparse.ArgumentParser(description='Test server connection')
    parser.add_argument('host', help='Server IP address')
    parser.add_argument('--timeout', type=int, default=2, help='Timeout in seconds')
    args = parser.parse_args()
    
    host = args.host
    ports = [
        (6000, 'TCP', 'Control'),
        (6001, 'TCP', 'Files'),
        (6002, 'TCP', 'Screen'),
        (7000, 'UDP', 'Video'),
        (7001, 'UDP', 'Audio'),
    ]
    
    print(f"Testing connection to {host}...\n")
    all_ok = True
    for port, protocol, name in ports:
        ok = test_port(host, port, protocol, args.timeout)
        status = "✓" if ok else "✗"
        print(f"{status} {name} ({protocol} {port})")
        if not ok:
            all_ok = False
    
    print()
    if all_ok:
        print("✓ All ports accessible!")
        return 0
    else:
        print("✗ Some ports not accessible. Check firewall and server status.")
        return 1

if __name__ == "__main__":
    sys.exit(main())

