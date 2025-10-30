"""
Server configuration management.
"""

import yaml
from dataclasses import dataclass
from pathlib import Path
from typing import Optional
from common.constants import (
    DEFAULT_CONTROL_PORT, DEFAULT_FILE_PORT, DEFAULT_SCREEN_PORT,
    DEFAULT_VIDEO_UDP_PORT, DEFAULT_AUDIO_UDP_PORT,
    DEFAULT_ROOM_ID, MAX_ROOM_SIZE,
    HEARTBEAT_INTERVAL, CONNECTION_TIMEOUT,
    DEFAULT_VIDEO_BITRATE, DEFAULT_AUDIO_BITRATE, DEFAULT_AUDIO_SAMPLE_RATE,
)


@dataclass
class ServerConfig:
    """Server network configuration."""
    host: str = "0.0.0.0"
    control_port: int = DEFAULT_CONTROL_PORT
    file_port: int = DEFAULT_FILE_PORT
    screen_port: int = DEFAULT_SCREEN_PORT
    video_udp_port: int = DEFAULT_VIDEO_UDP_PORT
    audio_udp_port: int = DEFAULT_AUDIO_UDP_PORT


@dataclass
class SessionConfig:
    """Session management configuration."""
    room_id: str = DEFAULT_ROOM_ID
    max_users: int = MAX_ROOM_SIZE
    heartbeat_interval: float = HEARTBEAT_INTERVAL
    connection_timeout: float = CONNECTION_TIMEOUT


@dataclass
class MediaConfig:
    """Media processing configuration."""
    video_bitrate: int = DEFAULT_VIDEO_BITRATE
    audio_bitrate: int = DEFAULT_AUDIO_BITRATE
    audio_sample_rate: int = DEFAULT_AUDIO_SAMPLE_RATE


@dataclass
class FilesConfig:
    """File storage configuration."""
    storage_path: str = "./files"
    max_file_size: int = 100 * 1024 * 1024  # 100MB
    cleanup_interval: int = 3600  # 1 hour


@dataclass
class LoggingConfig:
    """Logging configuration."""
    level: str = "INFO"
    file: Optional[str] = "server.log"


@dataclass
class Config:
    """Complete server configuration."""
    server: ServerConfig
    session: SessionConfig
    media: MediaConfig
    files: FilesConfig
    logging: LoggingConfig
    
    @classmethod
    def default(cls) -> "Config":
        """Create default configuration."""
        return cls(
            server=ServerConfig(),
            session=SessionConfig(),
            media=MediaConfig(),
            files=FilesConfig(),
            logging=LoggingConfig(),
        )


def load_config(config_path: Optional[str] = None) -> Config:
    """Load configuration from YAML file or use defaults."""
    if config_path is None:
        config_path = Path(__file__).parent / "config.yaml"
    else:
        config_path = Path(config_path)
    
    if not config_path.exists():
        # Create default config file
        default_config = Config.default()
        save_config(default_config, config_path)
        return default_config
    
    with open(config_path, "r") as f:
        data = yaml.safe_load(f)
    
    return Config(
        server=ServerConfig(**data.get("server", {})),
        session=SessionConfig(**data.get("session", {})),
        media=MediaConfig(**data.get("media", {})),
        files=FilesConfig(**data.get("files", {})),
        logging=LoggingConfig(**data.get("logging", {})),
    )


def save_config(config: Config, config_path: Path):
    """Save configuration to YAML file."""
    data = {
        "server": {
            "host": config.server.host,
            "control_port": config.server.control_port,
            "file_port": config.server.file_port,
            "screen_port": config.server.screen_port,
            "video_udp_port": config.server.video_udp_port,
            "audio_udp_port": config.server.audio_udp_port,
        },
        "session": {
            "room_id": config.session.room_id,
            "max_users": config.session.max_users,
            "heartbeat_interval": config.session.heartbeat_interval,
            "connection_timeout": config.session.connection_timeout,
        },
        "media": {
            "video_bitrate": config.media.video_bitrate,
            "audio_bitrate": config.media.audio_bitrate,
            "audio_sample_rate": config.media.audio_sample_rate,
        },
        "files": {
            "storage_path": config.files.storage_path,
            "max_file_size": config.files.max_file_size,
            "cleanup_interval": config.files.cleanup_interval,
        },
        "logging": {
            "level": config.logging.level,
            "file": config.logging.file,
        },
    }
    
    with open(config_path, "w") as f:
        yaml.dump(data, f, default_flow_style=False)

