"""
Client configuration management.
"""

import yaml
from dataclasses import dataclass
from pathlib import Path
from typing import Optional
from common.constants import (
    DEFAULT_CLIENT_HOST, DEFAULT_CONTROL_PORT, DEFAULT_FILE_PORT,
    DEFAULT_SCREEN_PORT, DEFAULT_VIDEO_UDP_PORT, DEFAULT_AUDIO_UDP_PORT,
    DEFAULT_VIDEO_WIDTH, DEFAULT_VIDEO_HEIGHT, DEFAULT_VIDEO_FPS,
    DEFAULT_VIDEO_BITRATE, DEFAULT_AUDIO_SAMPLE_RATE, DEFAULT_AUDIO_BITRATE,
)


@dataclass
class ServerConfig:
    """Server connection configuration."""
    host: str = DEFAULT_CLIENT_HOST
    control_port: int = DEFAULT_CONTROL_PORT
    file_port: int = DEFAULT_FILE_PORT
    screen_port: int = DEFAULT_SCREEN_PORT
    video_udp_port: int = DEFAULT_VIDEO_UDP_PORT
    audio_udp_port: int = DEFAULT_AUDIO_UDP_PORT


@dataclass
class MediaConfig:
    """Media capture configuration."""
    video_width: int = DEFAULT_VIDEO_WIDTH
    video_height: int = DEFAULT_VIDEO_HEIGHT
    video_fps: int = DEFAULT_VIDEO_FPS
    video_bitrate: int = DEFAULT_VIDEO_BITRATE
    audio_sample_rate: int = DEFAULT_AUDIO_SAMPLE_RATE
    audio_bitrate: int = DEFAULT_AUDIO_BITRATE


@dataclass
class Config:
    """Complete client configuration."""
    server: ServerConfig
    media: MediaConfig
    
    @classmethod
    def default(cls) -> "Config":
        """Create default configuration."""
        return cls(
            server=ServerConfig(),
            media=MediaConfig(),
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
        media=MediaConfig(**data.get("media", {})),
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
        "media": {
            "video_width": config.media.video_width,
            "video_height": config.media.video_height,
            "video_fps": config.media.video_fps,
            "video_bitrate": config.media.video_bitrate,
            "audio_sample_rate": config.media.audio_sample_rate,
            "audio_bitrate": config.media.audio_bitrate,
        },
    }
    
    with open(config_path, "w") as f:
        yaml.dump(data, f, default_flow_style=False)

