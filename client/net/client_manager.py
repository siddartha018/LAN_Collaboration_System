"""
Integrated client manager coordinating all network components.
"""

import asyncio
import structlog
from typing import Optional

from ..config import Config
from ..ui.main_window import MainWindow
from .control_client import ControlClient
from .audio_udp import AudioUDPClient
from .video_udp import VideoUDPClient
from .screen_tcp import ScreenTCPClient
from .files_tcp import FilesTCPClient

logger = structlog.get_logger()


class ClientManager:
    """Manages all client network components."""
    
    def __init__(self, config: Config, main_window: MainWindow):
        self.config = config
        self.main_window = main_window
        
        # Network clients
        self.control_client: Optional[ControlClient] = None
        self.audio_client: Optional[AudioUDPClient] = None
        self.video_client: Optional[VideoUDPClient] = None
        self.screen_client: Optional[ScreenTCPClient] = None
        self.files_client: Optional[FilesTCPClient] = None
        
        self.running = False
    
    async def start(self):
        """Start all client components."""
        if self.running:
            return
        
        self.running = True
        
        try:
            # Initialize control client (must be first)
            self.control_client = ControlClient(self.config, self.main_window)
            await self.control_client.start()
            
            # Initialize other clients
            self.audio_client = AudioUDPClient(self.config)
            self.video_client = VideoUDPClient(self.config)
            self.screen_client = ScreenTCPClient(self.config)
            self.files_client = FilesTCPClient(self.config)
            
            # Set up UDP transports
            await self._setup_udp_transports()
            
            # Start other clients
            await self.audio_client.start()
            await self.video_client.start()
            await self.screen_client.start()
            await self.files_client.start()
            
            # Connect signals
            self._connect_signals()
            
            logger.info("All client components started")
        
        except Exception as e:
            logger.error("Failed to start client components", error=str(e))
            self.running = False
            raise
    
    async def stop(self):
        """Stop all client components."""
        self.running = False
        
        if self.screen_client:
            await self.screen_client.stop()
        if self.files_client:
            await self.files_client.stop()
        if self.video_client:
            await self.video_client.stop()
        if self.audio_client:
            await self.audio_client.stop()
        if self.control_client:
            await self.control_client.stop()
        
        logger.info("All client components stopped")
    
    async def _setup_udp_transports(self):
        """Setup UDP transports for audio and video."""
        import socket
        
        # Create UDP sockets
        audio_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        audio_sock.bind(('', 0))  # Bind to any available port
        
        video_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        video_sock.bind(('', 0))
        
        # Get server addresses
        server_addr = (self.config.server.host, self.config.server.audio_udp_port)
        video_server_addr = (self.config.server.host, self.config.server.video_udp_port)
        
        # Create transports
        loop = asyncio.get_event_loop()
        
        audio_transport, _ = await loop.create_datagram_endpoint(
            lambda: AudioProtocol(self.audio_client),
            sock=audio_sock
        )
        
        video_transport, _ = await loop.create_datagram_endpoint(
            lambda: VideoProtocol(self.video_client),
            sock=video_sock
        )
        
        # Set transports
        self.audio_client.set_transport(audio_transport, server_addr)
        self.video_client.set_transport(video_transport, video_server_addr)
    
    def _connect_signals(self):
        """Connect UI signals to network handlers."""
        # Video/Audio toggles
        self.main_window.signals.video_toggled.connect(self._on_video_toggle)
        self.main_window.signals.audio_toggled.connect(self._on_audio_toggle)
        
        # Presenter controls
        self.main_window.signals.presenter_requested.connect(self._on_presenter_request)
        self.main_window.signals.presenter_stopped.connect(self._on_presenter_stop)
        
        # File operations
        self.main_window.signals.file_upload_requested.connect(self._on_file_upload)
        self.main_window.signals.file_download_requested.connect(self._on_file_download)
        
        # Set frame callbacks
        if self.video_client:
            self.video_client.set_frame_callback(self.main_window.on_video_frame)
        
        if self.screen_client:
            self.screen_client.frame_callback = self.main_window.on_screen_frame
    
    def _on_video_toggle(self, enabled: bool):
        """Handle video toggle."""
        if enabled:
            if self.video_client:
                self.video_client.enable_video()
            if self.control_client:
                self.control_client.send_av_state(video_enabled=True, audio_enabled=None)
        else:
            if self.video_client:
                self.video_client.disable_video()
            if self.control_client:
                self.control_client.send_av_state(video_enabled=False, audio_enabled=None)
    
    def _on_audio_toggle(self, enabled: bool):
        """Handle audio toggle."""
        if enabled:
            if self.audio_client:
                self.audio_client.enable_audio()
            if self.control_client:
                self.control_client.send_av_state(video_enabled=None, audio_enabled=True)
        else:
            if self.audio_client:
                self.audio_client.disable_audio()
            if self.control_client:
                self.control_client.send_av_state(video_enabled=None, audio_enabled=False)
    
    def _on_presenter_request(self):
        """Handle presenter request."""
        # Send presenter request via control client
        if self.control_client:
            import json
            from common.protocol import TCPFramer
            from common.schemas import MessageType
            
            msg = json.dumps({
                "type": MessageType.PRESENTER_REQUEST.value
            }).encode("utf-8")
            
            framer = TCPFramer()
            if self.control_client.writer:
                self.control_client.writer.write(framer.encode(msg))
                asyncio.create_task(self.control_client.writer.drain())
        
        logger.info("Presenter requested")
    
    def _on_presenter_stop(self):
        """Handle presenter stop."""
        if self.screen_client:
            asyncio.create_task(self.screen_client.stop_sharing())
    
    def _on_file_upload(self, file_path: str):
        """Handle file upload."""
        if self.files_client:
            async def upload():
                def progress(file_id, sent, total):
                    percent = (sent / total * 100) if total > 0 else 0
                    logger.info("Upload progress", file_id=file_id, percent=percent)
                
                await self.files_client.upload_file(file_path, progress_callback=progress)
            
            asyncio.create_task(upload())
    
    def _on_file_download(self, file_id: str):
        """Handle file download."""
        if self.files_client:
            from PySide6.QtWidgets import QFileDialog
            save_path, _ = QFileDialog.getSaveFileName(
                self.main_window,
                "Save File"
            )
            if save_path:
                async def download():
                    def progress(file_id, received, total):
                        percent = (received / total * 100) if total > 0 else 0
                        logger.info("Download progress", file_id=file_id, percent=percent)
                    
                    await self.files_client.download_file(file_id, save_path, progress_callback=progress)
                
                asyncio.create_task(download())
    
    def on_login_success(self, client_id: str):
        """Handle successful login."""
        # Update client IDs
        if self.audio_client:
            self.audio_client.client_id = client_id
        if self.video_client:
            self.video_client.client_id = client_id
        if self.screen_client:
            self.screen_client.client_id = client_id
        if self.files_client:
            self.files_client.client_id = client_id
    
    def on_presenter_granted(self):
        """Handle presenter grant."""
        if self.screen_client:
            self.screen_client.set_presenter(True)
            asyncio.create_task(self.screen_client.start_sharing())
    
    def on_presenter_revoked(self):
        """Handle presenter revoke."""
        if self.screen_client:
            self.screen_client.set_presenter(False)


class AudioProtocol(asyncio.DatagramProtocol):
    """Protocol handler for audio UDP packets."""
    
    def __init__(self, audio_client: AudioUDPClient):
        self.audio_client = audio_client
    
    def datagram_received(self, data: bytes, addr: tuple):
        """Handle received datagram."""
        self.audio_client.handle_packet(data)


class VideoProtocol(asyncio.DatagramProtocol):
    """Protocol handler for video UDP packets."""
    
    def __init__(self, video_client: VideoUDPClient):
        self.video_client = video_client
    
    def datagram_received(self, data: bytes, addr: tuple):
        """Handle received datagram."""
        self.video_client.handle_packet(data)

