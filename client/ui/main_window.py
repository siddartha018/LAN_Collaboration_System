"""
Main window UI for the client application.
"""

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTabWidget, QLabel, QPushButton, QLineEdit, QTextEdit,
    QListWidget, QStatusBar
)
from PySide6.QtCore import Qt, Signal, QObject
from typing import Optional
from .config import Config
from .video_grid import VideoGrid
from .screen_view import ScreenDisplay


class Signals(QObject):
    """Signal container for communication between UI and network layer."""
    login_requested = Signal(str)  # username
    chat_message_sent = Signal(str)  # message
    video_toggled = Signal(bool)
    audio_toggled = Signal(bool)
    presenter_requested = Signal()
    presenter_stopped = Signal()
    file_upload_requested = Signal(str)  # file path
    file_download_requested = Signal(str)  # file_id


class MainWindow(QMainWindow):
    """Main application window."""
    
    def __init__(self, config: Config):
        super().__init__()
        self.config = config
        self.signals = Signals()
        self.client_id: Optional[str] = None
        self.username: Optional[str] = None
        self.setup_ui()
    
    def setup_ui(self):
        """Setup the user interface."""
        self.setWindowTitle("LAN Collaboration Client")
        self.setMinimumSize(1200, 800)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QHBoxLayout(central_widget)
        
        # Left sidebar
        sidebar = self._create_sidebar()
        main_layout.addWidget(sidebar, 1)
        
        # Right content area
        content_area = self._create_content_area()
        main_layout.addWidget(content_area, 3)
        
        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Disconnected")
    
    def _create_sidebar(self) -> QWidget:
        """Create the left sidebar."""
        sidebar = QWidget()
        sidebar_layout = QVBoxLayout(sidebar)
        
        # Login section
        login_label = QLabel("Login")
        sidebar_layout.addWidget(login_label)
        
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Enter username")
        sidebar_layout.addWidget(self.username_input)
        
        self.login_button = QPushButton("Connect")
        self.login_button.clicked.connect(self._on_login_clicked)
        sidebar_layout.addWidget(self.login_button)
        
        sidebar_layout.addSpacing(20)
        
        # Users list
        users_label = QLabel("Users")
        sidebar_layout.addWidget(users_label)
        
        self.users_list = QListWidget()
        sidebar_layout.addWidget(self.users_list)
        
        sidebar_layout.addSpacing(20)
        
        # Chat section
        chat_label = QLabel("Chat")
        sidebar_layout.addWidget(chat_label)
        
        self.chat_display = QTextEdit()
        self.chat_display.setReadOnly(True)
        sidebar_layout.addWidget(self.chat_display, 2)
        
        self.chat_input = QLineEdit()
        self.chat_input.setPlaceholderText("Type a message...")
        self.chat_input.returnPressed.connect(self._on_chat_send)
        sidebar_layout.addWidget(self.chat_input)
        
        sidebar_layout.addStretch()
        
        return sidebar
    
    def _create_content_area(self) -> QWidget:
        """Create the main content area with tabs."""
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        
        # Tab widget
        self.tabs = QTabWidget()
        
        # Conference tab (video grid)
        conference_tab = self._create_conference_tab()
        self.tabs.addTab(conference_tab, "Conference")
        
        # Screen tab
        screen_tab = self._create_screen_tab()
        self.tabs.addTab(screen_tab, "Screen Share")
        
        # Files tab
        files_tab = self._create_files_tab()
        self.tabs.addTab(files_tab, "Files")
        
        content_layout.addWidget(self.tabs)
        
        return content_widget
    
    def _create_conference_tab(self) -> QWidget:
        """Create the conference/video tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Video grid
        self.video_grid = VideoGrid()
        layout.addWidget(self.video_grid, 1)
        
        # Controls
        controls_layout = QHBoxLayout()
        
        self.video_button = QPushButton("Start Video")
        self.video_button.clicked.connect(self._on_video_toggle)
        controls_layout.addWidget(self.video_button)
        
        self.audio_button = QPushButton("Unmute Audio")
        self.audio_button.clicked.connect(self._on_audio_toggle)
        controls_layout.addWidget(self.audio_button)
        
        controls_layout.addStretch()
        
        layout.addLayout(controls_layout)
        
        return widget
    
    def _create_screen_tab(self) -> QWidget:
        """Create the screen sharing tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Screen display
        self.screen_display = ScreenDisplay()
        layout.addWidget(self.screen_display, 1)
        
        # Controls
        controls_layout = QHBoxLayout()
        
        self.presenter_button = QPushButton("Request Presenter")
        self.presenter_button.clicked.connect(self._on_presenter_request)
        controls_layout.addWidget(self.presenter_button)
        
        self.stop_presenter_button = QPushButton("Stop Presenting")
        self.stop_presenter_button.clicked.connect(self._on_presenter_stop)
        self.stop_presenter_button.setEnabled(False)
        controls_layout.addWidget(self.stop_presenter_button)
        
        controls_layout.addStretch()
        
        layout.addLayout(controls_layout)
        
        return widget
    
    def _create_files_tab(self) -> QWidget:
        """Create the files tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Available files
        files_label = QLabel("Available Files")
        layout.addWidget(files_label)
        
        self.files_list = QListWidget()
        layout.addWidget(self.files_list)
        
        # Controls
        controls_layout = QHBoxLayout()
        
        self.upload_button = QPushButton("Upload File")
        self.upload_button.clicked.connect(self._on_upload_file)
        controls_layout.addWidget(self.upload_button)
        
        self.download_button = QPushButton("Download Selected")
        self.download_button.clicked.connect(self._on_download_file)
        controls_layout.addWidget(self.download_button)
        
        controls_layout.addStretch()
        
        layout.addLayout(controls_layout)
        
        return widget
    
    def _on_login_clicked(self):
        """Handle login button click."""
        username = self.username_input.text().strip()
        if username:
            self.signals.login_requested.emit(username)
    
    def _on_chat_send(self):
        """Handle chat message send."""
        message = self.chat_input.text().strip()
        if message:
            self.signals.chat_message_sent.emit(message)
            self.chat_input.clear()
    
    def _on_video_toggle(self):
        """Handle video toggle."""
        is_enabled = self.video_button.text() == "Stop Video"
        self.signals.video_toggled.emit(not is_enabled)
    
    def _on_audio_toggle(self):
        """Handle audio toggle."""
        is_muted = self.audio_button.text() == "Unmute Audio"
        self.signals.audio_toggled.emit(is_muted)
    
    def _on_presenter_request(self):
        """Handle presenter request."""
        self.signals.presenter_requested.emit()
    
    def _on_presenter_stop(self):
        """Handle presenter stop."""
        self.signals.presenter_stopped.emit()
    
    def _on_upload_file(self):
        """Handle file upload."""
        from PySide6.QtWidgets import QFileDialog
        file_path, _ = QFileDialog.getOpenFileName(self, "Select File to Upload")
        if file_path:
            self.signals.file_upload_requested.emit(file_path)
    
    def _on_download_file(self):
        """Handle file download."""
        current_item = self.files_list.currentItem()
        if current_item:
            file_id = current_item.data(Qt.UserRole)
            if file_id:
                self.signals.file_download_requested.emit(file_id)
    
    # Public methods for updating UI from network layer
    def on_login_success(self, client_id: str, username: str):
        """Handle successful login."""
        self.client_id = client_id
        self.username = username
        self.status_bar.showMessage(f"Connected as {username}")
        self.login_button.setText("Disconnect")
        self.username_input.setEnabled(False)
    
    def on_users_updated(self, users: list):
        """Update users list."""
        self.users_list.clear()
        for user in users:
            username = user.get("username", "Unknown")
            self.users_list.addItem(username)
    
    def on_chat_message(self, from_user: str, message: str):
        """Add chat message to display."""
        self.chat_display.append(f"<b>{from_user}:</b> {message}")
    
    def on_video_state_changed(self, enabled: bool):
        """Update video button state."""
        self.video_button.setText("Stop Video" if enabled else "Start Video")
    
    def on_audio_state_changed(self, enabled: bool):
        """Update audio button state."""
        self.audio_button.setText("Mute Audio" if enabled else "Unmute Audio")
    
    def on_presenter_granted(self):
        """Handle presenter grant."""
        self.presenter_button.setEnabled(False)
        self.stop_presenter_button.setEnabled(True)
    
    def on_presenter_revoked(self):
        """Handle presenter revoke."""
        self.presenter_button.setEnabled(True)
        self.stop_presenter_button.setEnabled(False)
    
    def on_video_frame(self, stream_id: int, frame):
        """Handle video frame update."""
        if self.video_grid:
            self.video_grid.update_frame(stream_id, frame)
    
    def add_video_stream(self, stream_id: int, username: str = ""):
        """Add a video stream to the grid."""
        if self.video_grid:
            self.video_grid.add_stream(stream_id, username)
    
    def remove_video_stream(self, stream_id: int):
        """Remove a video stream from the grid."""
        if self.video_grid:
            self.video_grid.remove_stream(stream_id)
    
    def on_screen_frame(self, frame, header: dict = None):
        """Handle screen frame update."""
        if self.screen_display:
            self.screen_display.update_frame(frame, header)
    
    def set_presenter_name(self, presenter_name: str):
        """Set presenter name in screen display."""
        if self.screen_display:
            self.screen_display.set_presenter(presenter_name)
    
    def update_files_list(self, files: list):
        """Update the files list."""
        self.files_list.clear()
        for file_info in files:
            filename = file_info.get("filename", "Unknown")
            size_bytes = file_info.get("size_bytes", 0)
            file_id = file_info.get("file_id")
            sender = file_info.get("sender", "Unknown")
            
            # Format size
            size_str = self._format_file_size(size_bytes)
            item_text = f"{filename} ({size_str}) - {sender}"
            
            item = self.files_list.addItem(item_text)
            item.setData(Qt.UserRole, file_id)
    
    def _format_file_size(self, bytes: int) -> str:
        """Format file size in human-readable format."""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if bytes < 1024.0:
                return f"{bytes:.1f} {unit}"
            bytes /= 1024.0
        return f"{bytes:.1f} TB"

