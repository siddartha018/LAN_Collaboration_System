"""
TCP File Transfer Client for uploading and downloading files.
"""

import asyncio
import json
import structlog
import os
from pathlib import Path
from typing import Optional, Callable

from ..config import Config
from common.protocol import TCPFramer
from common.schemas import MessageType, FileMetaMessage
from common.constants import FILE_CHUNK_SIZE

logger = structlog.get_logger()


class FilesTCPClient:
    """TCP client for file transfer."""
    
    def __init__(self, config: Config, client_id: Optional[str] = None):
        self.config = config
        self.client_id = client_id
        self.reader: Optional[asyncio.StreamReader] = None
        self.writer: Optional[asyncio.StreamWriter] = None
        self.running = False
        
        # Progress callbacks: file_id -> callback
        self.upload_callbacks: dict = {}
        self.download_callbacks: dict = {}
        
        # File metadata
        self.available_files: dict = {}  # file_id -> file_info
    
    async def start(self):
        """Start the file transfer client."""
        if self.running:
            return
        
        self.running = True
        
        try:
            # Connect to server
            self.reader, self.writer = await asyncio.open_connection(
                self.config.server.host,
                self.config.server.file_port
            )
            
            logger.info("File transfer client connected")
            
            # Start receiver task
            asyncio.create_task(self._receive_messages())
        
        except Exception as e:
            logger.error("Failed to start file transfer client", error=str(e))
            self.running = False
            raise
    
    async def stop(self):
        """Stop the file transfer client."""
        self.running = False
        
        if self.writer:
            self.writer.close()
            await self.writer.wait_closed()
        
        logger.info("File transfer client stopped")
    
    async def upload_file(self, file_path: str, 
                         progress_callback: Optional[Callable] = None) -> Optional[str]:
        """
        Upload a file to the server.
        
        Args:
            file_path: Path to file to upload
            progress_callback: Callback(file_id, bytes_sent, total_bytes)
        
        Returns:
            File ID if successful, None otherwise
        """
        try:
            file_path_obj = Path(file_path)
            if not file_path_obj.exists():
                logger.error("File not found", path=file_path)
                return None
            
            file_size = file_path_obj.stat().st_size
            filename = file_path_obj.name
            
            # Detect MIME type
            import mimetypes
            mime_type, _ = mimetypes.guess_type(file_path)
            if not mime_type:
                mime_type = "application/octet-stream"
            
            # Send file metadata
            file_meta = {
                "type": "file_upload",
                "filename": filename,
                "size_bytes": file_size,
                "mime_type": mime_type
            }
            
            framer = TCPFramer()
            meta_json = json.dumps(file_meta).encode("utf-8")
            
            if not self.writer:
                return None
            
            self.writer.write(framer.encode(meta_json))
            await self.writer.drain()
            
            # Wait for file_id from server
            # (In production, server should respond with file_id)
            # For now, generate a temporary ID
            file_id = f"upload_{self.client_id}_{filename}"
            
            if progress_callback:
                self.upload_callbacks[file_id] = progress_callback
            
            # Send file in chunks
            offset = 0
            with open(file_path, "rb") as f:
                while offset < file_size:
                    chunk = f.read(FILE_CHUNK_SIZE)
                    if not chunk:
                        break
                    
                    chunk_msg = {
                        "type": "file_chunk",
                        "file_id": file_id,
                        "offset": offset,
                        "size": len(chunk)
                    }
                    
                    header_json = json.dumps(chunk_msg).encode("utf-8")
                    self.writer.write(framer.encode(header_json))
                    self.writer.write(framer.encode(chunk))
                    await self.writer.drain()
                    
                    offset += len(chunk)
                    
                    if progress_callback:
                        progress_callback(file_id, offset, file_size)
            
            # Send completion message
            complete_msg = {
                "type": "file_complete",
                "file_id": file_id
            }
            complete_json = json.dumps(complete_msg).encode("utf-8")
            self.writer.write(framer.encode(complete_json))
            await self.writer.drain()
            
            logger.info("File upload completed", file_id=file_id, filename=filename)
            return file_id
        
        except Exception as e:
            logger.error("Error uploading file", error=str(e))
            return None
    
    async def download_file(self, file_id: str, save_path: str,
                           progress_callback: Optional[Callable] = None):
        """
        Download a file from the server.
        
        Args:
            file_id: ID of file to download
            save_path: Path to save downloaded file
            progress_callback: Callback(file_id, bytes_received, total_bytes)
        """
        try:
            # Request file download
            download_msg = {
                "type": "file_download",
                "file_id": file_id
            }
            
            framer = TCPFramer()
            download_json = json.dumps(download_msg).encode("utf-8")
            
            if not self.writer:
                return False
            
            self.writer.write(framer.encode(download_json))
            await self.writer.drain()
            
            if progress_callback:
                self.download_callbacks[file_id] = progress_callback
            
            # File will be received via _receive_messages
            # Store save path
            if not hasattr(self, '_download_paths'):
                self._download_paths = {}
            self._download_paths[file_id] = save_path
            
            return True
        
        except Exception as e:
            logger.error("Error requesting file download", error=str(e))
            return False
    
    async def _receive_messages(self):
        """Receive messages from server."""
        framer = TCPFramer()
        buffer = b""
        current_file_id = None
        current_file = None
        file_size = 0
        received_bytes = 0
        
        try:
            while self.running:
                data = await self.reader.read(4096)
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
                        
                        if msg_type == "file_available":
                            # New file available
                            file_info = {
                                "file_id": msg.get("file_id"),
                                "filename": msg.get("filename"),
                                "size_bytes": msg.get("size_bytes"),
                                "mime_type": msg.get("mime_type"),
                                "sender": msg.get("sender_username"),
                                "timestamp": msg.get("timestamp")
                            }
                            self.available_files[file_info["file_id"]] = file_info
                            logger.info("File available", file_id=file_info["file_id"])
                        
                        elif msg_type == "file_download_chunk":
                            # File chunk received
                            file_id = msg.get("file_id")
                            offset = msg.get("offset", 0)
                            size = msg.get("size", 0)
                            
                            # Read chunk data
                            chunk_data, buffer = framer.decode(buffer)
                            if chunk_data:
                                if file_id not in self._download_paths:
                                    continue
                                
                                save_path = self._download_paths[file_id]
                                
                                # Open file for writing
                                if current_file_id != file_id:
                                    if current_file:
                                        current_file.close()
                                    current_file = open(save_path, "wb")
                                    current_file_id = file_id
                                    received_bytes = 0
                                    file_size = self.available_files.get(file_id, {}).get("size_bytes", 0)
                                
                                # Write chunk
                                current_file.write(chunk_data)
                                received_bytes += len(chunk_data)
                                
                                # Progress callback
                                if file_id in self.download_callbacks:
                                    self.download_callbacks[file_id](file_id, received_bytes, file_size)
                                
                                # Check if complete
                                if received_bytes >= file_size:
                                    current_file.close()
                                    current_file = None
                                    current_file_id = None
                                    if file_id in self._download_paths:
                                        del self._download_paths[file_id]
                                    logger.info("File download completed", file_id=file_id)
                    
                    except (json.JSONDecodeError, UnicodeDecodeError):
                        # Binary data, continue buffering
                        pass
        
        except Exception as e:
            logger.error("Error receiving file messages", error=str(e))
        finally:
            if current_file:
                current_file.close()
    
    def get_available_files(self) -> list:
        """Get list of available files."""
        return list(self.available_files.values())

