"""
Video grid widget for displaying multiple video streams.
"""

from PySide6.QtWidgets import QWidget, QGridLayout, QLabel
from PySide6.QtCore import Qt, Signal, QObject
from PySide6.QtGui import QImage, QPixmap
import numpy as np
import structlog

logger = structlog.get_logger()


class VideoGrid(QWidget):
    """Widget for displaying multiple video streams in a grid layout."""
    
    def __init__(self):
        super().__init__()
        self.layout = QGridLayout(self)
        self.layout.setSpacing(5)
        self.layout.setContentsMargins(5, 5, 5, 5)
        
        self.video_labels: dict = {}  # stream_id -> QLabel
        self.setStyleSheet("background-color: #1e1e1e;")
    
    def add_stream(self, stream_id: int, username: str = ""):
        """Add a video stream to the grid."""
        if stream_id in self.video_labels:
            return
        
        # Create label for video
        label = QLabel()
        label.setAlignment(Qt.AlignCenter)
        label.setText(f"{username}\n(Waiting for video...)" if username else f"Stream {stream_id}\n(Waiting for video...)")
        label.setStyleSheet("""
            QLabel {
                background-color: #2d2d2d;
                color: white;
                border: 2px solid #444;
                border-radius: 5px;
                font-size: 14px;
            }
        """)
        
        self.video_labels[stream_id] = label
        self._update_layout()
        
        logger.debug("Added video stream to grid", stream_id=stream_id, username=username)
    
    def remove_stream(self, stream_id: int):
        """Remove a video stream from the grid."""
        if stream_id in self.video_labels:
            label = self.video_labels[stream_id]
            self.layout.removeWidget(label)
            label.deleteLater()
            del self.video_labels[stream_id]
            self._update_layout()
            
            logger.debug("Removed video stream from grid", stream_id=stream_id)
    
    def update_frame(self, stream_id: int, frame: np.ndarray):
        """Update the frame for a stream."""
        if stream_id not in self.video_labels:
            return
        
        try:
            # Convert numpy array to QImage
            height, width, channels = frame.shape
            
            # Ensure RGB format
            if channels == 3:
                # Convert to QImage
                q_image = QImage(
                    frame.data,
                    width,
                    height,
                    width * channels,
                    QImage.Format_RGB888
                )
                
                # Convert to QPixmap and scale to fit label
                label = self.video_labels[stream_id]
                pixmap = QPixmap.fromImage(q_image)
                
                # Scale maintaining aspect ratio
                label_size = label.size()
                if label_size.width() > 0 and label_size.height() > 0:
                    scaled_pixmap = pixmap.scaled(
                        label_size,
                        Qt.KeepAspectRatio,
                        Qt.SmoothTransformation
                    )
                    label.setPixmap(scaled_pixmap)
                else:
                    label.setPixmap(pixmap)
        
        except Exception as e:
            logger.error("Error updating video frame", stream_id=stream_id, error=str(e))
    
    def _update_layout(self):
        """Update the grid layout based on number of streams."""
        # Clear layout
        while self.layout.count():
            item = self.layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        if not self.video_labels:
            return
        
        # Calculate grid dimensions
        count = len(self.video_labels)
        
        if count == 1:
            rows, cols = 1, 1
        elif count == 2:
            rows, cols = 1, 2
        elif count <= 4:
            rows, cols = 2, 2
        elif count <= 6:
            rows, cols = 2, 3
        elif count <= 9:
            rows, cols = 3, 3
        elif count <= 12:
            rows, cols = 3, 4
        else:
            rows, cols = 4, 4
        
        # Add labels to grid
        stream_ids = list(self.video_labels.keys())
        for idx, stream_id in enumerate(stream_ids):
            row = idx // cols
            col = idx % cols
            self.layout.addWidget(self.video_labels[stream_id], row, col)
        
        logger.debug("Updated video grid layout", count=count, rows=rows, cols=cols)

