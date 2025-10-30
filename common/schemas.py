"""
Data schemas and message types for protocol communication.
"""

from dataclasses import dataclass
from typing import Optional, List, Dict, Any
from enum import Enum
import json
from datetime import datetime


class MessageType(str, Enum):
    """Control channel message types."""
    # Authentication
    LOGIN = "login"
    LOGIN_OK = "login_ok"
    LOGIN_ERROR = "login_error"
    LOGOUT = "logout"
    
    # Presence
    PRESENCE = "presence"
    USER_JOINED = "user_joined"
    USER_LEFT = "user_left"
    
    # Chat
    CHAT = "chat"
    CHAT_HISTORY = "chat_history"
    
    # AV State
    AV_STATE = "av_state"
    AV_STATE_UPDATE = "av_state_update"
    
    # Presenter Control
    PRESENTER_REQUEST = "presenter_request"
    PRESENTER_GRANTED = "presenter_granted"
    PRESENTER_REVOKED = "presenter_revoked"
    PRESENTER_START = "presenter_start"
    PRESENTER_STOP = "presenter_stop"
    
    # Screen Sharing
    SCREEN_FRAME = "screen_frame"
    SCREEN_START = "screen_start"
    SCREEN_STOP = "screen_stop"
    
    # File Sharing
    FILE_UPLOAD = "file_upload"
    FILE_META = "file_meta"
    FILE_CHUNK = "file_chunk"
    FILE_COMPLETE = "file_complete"
    FILE_AVAILABLE = "file_available"
    FILE_DOWNLOAD = "file_download"
    FILE_DOWNLOAD_CHUNK = "file_download_chunk"
    FILE_ERROR = "file_error"
    
    # System
    HEARTBEAT = "heartbeat"
    ERROR = "error"


@dataclass
class User:
    """User information."""
    client_id: str
    username: str
    video_enabled: bool = False
    audio_enabled: bool = False
    is_presenter: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "client_id": self.client_id,
            "username": self.username,
            "video_enabled": self.video_enabled,
            "audio_enabled": self.audio_enabled,
            "is_presenter": self.is_presenter,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "User":
        return cls(
            client_id=data["client_id"],
            username=data["username"],
            video_enabled=data.get("video_enabled", False),
            audio_enabled=data.get("audio_enabled", False),
            is_presenter=data.get("is_presenter", False),
        )


@dataclass
class Message:
    """Base message structure."""
    type: MessageType
    timestamp: Optional[float] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.type.value,
            "timestamp": self.timestamp or datetime.now().timestamp(),
        }
    
    def to_json(self) -> bytes:
        return json.dumps(self.to_dict()).encode("utf-8")
    
    @classmethod
    def from_json(cls, data: bytes) -> Dict[str, Any]:
        return json.loads(data.decode("utf-8"))


@dataclass
class LoginMessage(Message):
    """Login request message."""
    username: str
    passcode: Optional[str] = None
    
    def __post_init__(self):
        self.type = MessageType.LOGIN
    
    def to_dict(self) -> Dict[str, Any]:
        result = super().to_dict()
        result.update({
            "username": self.username,
        })
        if self.passcode:
            result["passcode"] = self.passcode
        return result


@dataclass
class LoginOkMessage(Message):
    """Login successful response."""
    client_id: str
    room_id: str
    users: List[User]
    
    def __post_init__(self):
        self.type = MessageType.LOGIN_OK
    
    def to_dict(self) -> Dict[str, Any]:
        result = super().to_dict()
        result.update({
            "client_id": self.client_id,
            "room_id": self.room_id,
            "users": [user.to_dict() for user in self.users],
        })
        return result


@dataclass
class ChatMessage(Message):
    """Chat message."""
    from_user: User
    message: str
    
    def __post_init__(self):
        self.type = MessageType.CHAT
    
    def to_dict(self) -> Dict[str, Any]:
        result = super().to_dict()
        result.update({
            "from_user": self.from_user.to_dict(),
            "message": self.message,
        })
        return result


@dataclass
class PresenceMessage(Message):
    """User presence update."""
    users: List[User]
    
    def __post_init__(self):
        self.type = MessageType.PRESENCE
    
    def to_dict(self) -> Dict[str, Any]:
        result = super().to_dict()
        result.update({
            "users": [user.to_dict() for user in self.users],
        })
        return result


@dataclass
class FileMetaMessage(Message):
    """File metadata."""
    file_id: str
    filename: str
    size_bytes: int
    mime_type: str
    sender_id: str
    sender_username: str
    
    def __post_init__(self):
        self.type = MessageType.FILE_META
    
    def to_dict(self) -> Dict[str, Any]:
        result = super().to_dict()
        result.update({
            "file_id": self.file_id,
            "filename": self.filename,
            "size_bytes": self.size_bytes,
            "mime_type": self.mime_type,
            "sender_id": self.sender_id,
            "sender_username": self.sender_username,
        })
        return result


@dataclass
class FileChunkMessage(Message):
    """File chunk data."""
    file_id: str
    offset: int
    size: int
    data: bytes
    
    def __post_init__(self):
        self.type = MessageType.FILE_CHUNK
    
    def to_dict(self) -> Dict[str, Any]:
        # Note: data is binary, handled separately
        result = super().to_dict()
        result.update({
            "file_id": self.file_id,
            "offset": self.offset,
            "size": self.size,
        })
        return result

