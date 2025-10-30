"""
TCP File Transfer Server for handling file uploads and downloads.
"""

import asyncio
import structlog
from typing import Dict, Optional
from pathlib import Path

from .config import Config
from .control import ControlServer
from common.protocol import TCPFramer


logger = structlog.get_logger()


class FilesTCPServer:
    """TCP server for file transfer."""
    
    def __init__(self, config: Config, control_server: ControlServer):
        self.config = config
        self.control_server = control_server
        self.server: Optional[asyncio.Server] = None
        self.running = False
        self.uploads: Dict[str, dict] = {}  # file_id -> upload info
    
    async def start(self):
        """Start the file transfer TCP server."""
        self.server = await asyncio.start_server(
            self._handle_client,
            self.config.server.host,
            self.config.server.file_port
        )
        self.running = True
        logger.info(
            "File transfer TCP server started",
            host=self.config.server.host,
            port=self.config.server.file_port
        )
    
    async def stop(self):
        """Stop the file transfer TCP server."""
        self.running = False
        if self.server:
            self.server.close()
            await self.server.wait_closed()
        logger.info("File transfer TCP server stopped")
    
    async def _handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        """Handle a file transfer client connection."""
        client_addr = writer.get_extra_info("peername")
        logger.info("File transfer client connected", address=client_addr)
        
        framer = TCPFramer()
        buffer = b""
        
        try:
            while self.running:
                data = await reader.read(4096)
                if not data:
                    break
                
                buffer += data
                
                # Process complete messages
                while True:
                    message_data, buffer = framer.decode(buffer)
                    if message_data is None:
                        break
                    
                    # Process file transfer message
                    await self._process_file_message(message_data, writer)
        
        except Exception as e:
            logger.error("File transfer error", error=str(e), exc_info=True)
        finally:
            writer.close()
            await writer.wait_closed()
            logger.info("File transfer client disconnected", address=client_addr)
    
    async def _process_file_message(self, message_data: bytes, writer: asyncio.StreamWriter):
        """Process a file transfer message."""
        import json
        try:
            data = json.loads(message_data)
            msg_type = data.get("type")
            
            if msg_type == "file_upload":
                await self._handle_file_upload(data, writer)
            elif msg_type == "file_download":
                await self._handle_file_download(data, writer)
            else:
                logger.warning("Unknown file message type", type=msg_type)
        
        except Exception as e:
            logger.error("Error processing file message", error=str(e), exc_info=True)
    
    async def _handle_file_upload(self, data: dict, writer: asyncio.StreamWriter):
        """Handle file upload."""
        file_id = data.get("file_id")
        filename = data.get("filename")
        size_bytes = data.get("size_bytes")
        
        # Create storage path
        storage_path = Path(self.config.files.storage_path)
        storage_path.mkdir(parents=True, exist_ok=True)
        
        file_path = storage_path / file_id
        
        # Store upload info
        self.uploads[file_id] = {
            "filename": filename,
            "size_bytes": size_bytes,
            "file_path": file_path,
            "received_bytes": 0,
            "writer": writer
        }
        
        logger.info("File upload started", file_id=file_id, filename=filename)
    
    async def _handle_file_download(self, data: dict, writer: asyncio.StreamWriter):
        """Handle file download."""
        file_id = data.get("file_id")
        file_info = self.control_server.get_file(file_id)
        
        if not file_info or not file_info.upload_complete:
            # Send error
            response = json.dumps({
                "type": "file_error",
                "error": "File not found"
            }).encode("utf-8")
            framer = TCPFramer()
            writer.write(framer.encode(response))
            await writer.drain()
            return
        
        # Read and send file chunks
        file_path = Path(file_info.path)
        if not file_path.exists():
            response = json.dumps({
                "type": "file_error",
                "error": "File not found on disk"
            }).encode("utf-8")
            framer = TCPFramer()
            writer.write(framer.encode(response))
            await writer.drain()
            return
        
        # Send file in chunks
        chunk_size = 64 * 1024  # 64KB
        offset = 0
        
        with open(file_path, "rb") as f:
            while True:
                chunk = f.read(chunk_size)
                if not chunk:
                    break
                
                chunk_msg = {
                    "type": "file_download_chunk",
                    "file_id": file_id,
                    "offset": offset,
                    "size": len(chunk)
                }
                
                framer = TCPFramer()
                header = json.dumps(chunk_msg).encode("utf-8")
"""
TCP File Transfer Server for handling file uploads and downloads.
"""

import asyncio
import structlog
import json
import uuid
from typing import Dict, Optional
from pathlib import Path
from datetime import datetime

from .config import Config
from .control import ControlServer
from .models import FileInfo
from common.protocol import TCPFramer
from common.constants import FILE_CHUNK_SIZE, MAX_FILE_SIZE


logger = structlog.get_logger()


class FilesTCPServer:
    """TCP server for file transfer."""
    
    def __init__(self, config: Config, control_server: ControlServer):
        self.config = config
        self.control_server = control_server
        self.server: Optional[asyncio.Server] = None
        self.running = False
        
        # Active uploads: client_id -> upload info
        self.active_uploads: Dict[str, dict] = {}
    
    async def start(self):
        """Start the file transfer TCP server."""
        self.server = await asyncio.start_server(
            self._handle_client,
            self.config.server.host,
            self.config.server.file_port
        )
        self.running = True
        logger.info(
            "File transfer TCP server started",
            host=self.config.server.host,
            port=self.config.server.file_port
        )
    
    async def stop(self):
        """Stop the file transfer TCP server."""
        self.running = False
        if self.server:
            self.server.close()
            await self.server.wait_closed()
        logger.info("File transfer TCP server stopped")
    
    async def _handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        """Handle a file transfer client connection."""
        client_addr = writer.get_extra_info("peername")
        logger.info("File transfer client connected", address=client_addr)
        
        framer = TCPFramer()
        buffer = b""
        current_upload = None
        
        try:
            while self.running:
                data = await reader.read(4096)
                if not data:
                    break
                
                buffer += data
                
                # Process complete messages
                while True:
                    message_data, buffer = framer.decode(buffer)
                    if message_data is None:
                        break
                    
                    # Try to parse as JSON
                    try:
                        msg = json.loads(message_data.decode("utf-8"))
                        msg_type = msg.get("type")
                        
                        if msg_type == "file_upload":
                            current_upload = await self._handle_file_upload_start(msg, writer)
                        elif msg_type == "file_chunk":
                            await self._handle_file_chunk(msg, writer, buffer, current_upload)
                        elif msg_type == "file_complete":
                            await self._handle_file_complete(msg, current_upload)
                            current_upload = None
                        elif msg_type == "file_download":
                            await self._handle_file_download(msg, writer)
                    
                    except (json.JSONDecodeError, UnicodeDecodeError):
                        # Binary data - might be chunk data, handle in next iteration
                        pass
        
        except Exception as e:
            logger.error("File transfer error", error=str(e), exc_info=True)
        finally:
            writer.close()
            await writer.wait_closed()
            logger.info("File transfer client disconnected", address=client_addr)
    
    async def _handle_file_upload_start(self, data: dict, writer: asyncio.StreamWriter) -> Optional[dict]:
        """Handle file upload start."""
        filename = data.get("filename")
        size_bytes = data.get("size_bytes", 0)
        mime_type = data.get("mime_type", "application/octet-stream")
        
        # Validate file size
        if size_bytes > MAX_FILE_SIZE:
            error_msg = json.dumps({
                "type": "file_error",
                "error": f"File too large (max {MAX_FILE_SIZE} bytes)"
            }).encode("utf-8")
            framer = TCPFramer()
            writer.write(framer.encode(error_msg))
            await writer.drain()
            return None
        
        # Generate file ID
        file_id = str(uuid.uuid4())
        
        # Create storage path
        storage_path = Path(self.config.files.storage_path)
        storage_path.mkdir(parents=True, exist_ok=True)
        
        file_path = storage_path / file_id
        
        # Create upload info
        upload_info = {
            "file_id": file_id,
            "filename": filename,
            "size_bytes": size_bytes,
            "mime_type": mime_type,
            "file_path": file_path,
            "received_bytes": 0,
            "file_handle": open(file_path, "wb")
        }
        
        # Store in active uploads (keyed by writer for now)
        self.active_uploads[id(writer)] = upload_info
        
        logger.info("File upload started", file_id=file_id, filename=filename, size=size_bytes)
        return upload_info
    
    async def _handle_file_chunk(self, chunk_data: bytes, current_upload: Optional[dict]):
        """Handle file chunk."""
        if not current_upload:
            return
        
        try:
            current_upload["file_handle"].write(chunk_data)
            current_upload["received_bytes"] += len(chunk_data)
        except Exception as e:
            logger.error("Error writing file chunk", error=str(e))
    
    async def _handle_file_complete(self, data: dict, current_upload: Optional[dict]):
        """Handle file upload completion."""
        if not current_upload:
            return
        
        file_id = current_upload["file_id"]
        
        # Close file
        try:
            current_upload["file_handle"].close()
        except:
            pass
        
        # Verify file size
        file_path = current_upload["file_path"]
        actual_size = file_path.stat().st_size
        
        if actual_size != current_upload["size_bytes"]:
            logger.warning("File size mismatch", expected=current_upload["size_bytes"], actual=actual_size)
        
        # Create FileInfo
        # Get sender info (would need client_id mapping)
        file_info = FileInfo.create(
            filename=current_upload["filename"],
            size_bytes=actual_size,
            mime_type=current_upload["mime_type"],
            sender_id="unknown",  # TODO: Get from connection mapping
            sender_username="Unknown"
        )
        file_info.upload_complete = True
        file_info.path = str(file_path)
        
        # Add to control server
        self.control_server.add_file(file_info)
        
        # Notify all clients
        await self._notify_file_available(file_info)
        
        logger.info("File upload completed", file_id=file_id, filename=current_upload["filename"])
    
    async def _notify_file_available(self, file_info: FileInfo):
        """Notify all clients about available file."""
        # This would be sent via control server to all clients
        logger.info("File available", file_id=file_info.file_id, filename=file_info.filename)
    
    async def _handle_file_download(self, data: dict, writer: asyncio.StreamWriter):
        """Handle file download."""
        file_id = data.get("file_id")
        file_info = self.control_server.get_file(file_id)
        
        if not file_info or not file_info.upload_complete:
            # Send error
            response = json.dumps({
                "type": "file_error",
                "error": "File not found"
            }).encode("utf-8")
            framer = TCPFramer()
            writer.write(framer.encode(response))
            await writer.drain()
            return
        
        # Read and send file chunks
        file_path = Path(file_info.path)
        if not file_path.exists():
            response = json.dumps({
                "type": "file_error",
                "error": "File not found on disk"
            }).encode("utf-8")
            framer = TCPFramer()
            writer.write(framer.encode(response))
            await writer.drain()
            return
        
        # Send file in chunks
        framer = TCPFramer()
        offset = 0
        
        with open(file_path, "rb") as f:
            while True:
                chunk = f.read(FILE_CHUNK_SIZE)
                if not chunk:
                    break
                
                chunk_msg = {
                    "type": "file_download_chunk",
                    "file_id": file_id,
                    "offset": offset,
                    "size": len(chunk)
                }
                
                header = json.dumps(chunk_msg).encode("utf-8")
                writer.write(framer.encode(header))
                writer.write(framer.encode(chunk))
                await writer.drain()
                
                offset += len(chunk)
        
        logger.info("File download completed", file_id=file_id)

