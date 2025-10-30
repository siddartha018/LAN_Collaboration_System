"""
Server-side data models for session management.
"""

from dataclasses import dataclass, field
from typing import Dict, Optional
from datetime import datetime
import uuid
import asyncio
from common.schemas import User


@dataclass
class Session:
    """Represents a collaboration session."""
    room_id: str
    users: Dict[str, User] = field(default_factory=dict)
    presenter_id: Optional[str] = None
    
    def add_user(self, user: User):
        """Add a user to the session."""
        self.users[user.client_id] = user
    
    def remove_user(self, client_id: str):
        """Remove a user from the session."""
        if client_id in self.users:
            del self.users[client_id]
        if self.presenter_id == client_id:
            self.presenter_id = None
    
    def get_user(self, client_id: str) -> Optional[User]:
        """Get a user by client ID."""
        return self.users.get(client_id)
    
    def set_presenter(self, client_id: str) -> bool:
        """Set the presenter. Returns True if successful."""
        if client_id not in self.users:
            return False
        # Revoke previous presenter
        if self.presenter_id and self.presenter_id in self.users:
            self.users[self.presenter_id].is_presenter = False
        # Set new presenter
        self.presenter_id = client_id
        self.users[client_id].is_presenter = True
        return True
    
    def revoke_presenter(self, client_id: str) -> bool:
        """Revoke presenter status."""
        if self.presenter_id == client_id:
            self.presenter_id = None
            if client_id in self.users:
                self.users[client_id].is_presenter = False
            return True
        return False
    
    def get_all_users(self) -> list[User]:
        """Get all users as a list."""
        return list(self.users.values())


@dataclass
class ClientConnection:
    """Represents a client connection."""
    client_id: str
    username: str
    reader: Optional[asyncio.StreamReader] = None
    writer: Optional[asyncio.StreamWriter] = None
    last_heartbeat: datetime = field(default_factory=datetime.now)
    udp_video_addr: Optional[tuple] = None
    udp_audio_addr: Optional[tuple] = None
    
    def update_heartbeat(self):
        """Update heartbeat timestamp."""
        self.last_heartbeat = datetime.now()
    
    def is_alive(self, timeout: float) -> bool:
        """Check if connection is still alive."""
        elapsed = (datetime.now() - self.last_heartbeat).total_seconds()
        return elapsed < timeout


@dataclass
class FileInfo:
    """File metadata."""
    file_id: str
    filename: str
    size_bytes: int
    mime_type: str
    sender_id: str
    sender_username: str
    upload_complete: bool = False
    path: Optional[str] = None
    
    @classmethod
    def create(cls, filename: str, size_bytes: int, mime_type: str,
               sender_id: str, sender_username: str) -> "FileInfo":
        """Create a new file info."""
        return cls(
            file_id=str(uuid.uuid4()),
            filename=filename,
            size_bytes=size_bytes,
            mime_type=mime_type,
            sender_id=sender_id,
            sender_username=sender_username,
        )

