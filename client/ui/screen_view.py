"""
Screen display widget for showing shared screen content.
"""

from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap
import numpy as np
import structlog

logger = structlog.get_logger()


class ScreenDisplay(QWidget):
    """Widget for displaying shared screen content."""
    
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        
        # Display area
        self.display_label = QLabel()
        self.display_label.setAlignment(Qt.AlignCenter)
        self.display_label.setText("Screen Share\n(Waiting for presenter...)")
        self.display_label.setStyleSheet("""
            QLabel {
                background-color: #1e1e1e;
                color: white;
                border: 2px solid #444;
                border-radius: 5px;
                font-size: 16px;
            }
        """)
        layout.addWidget(self.display_label, 1)
        
        # Status label
        self.status_label = QLabel("No active presenter")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setStyleSheet("color: #888; font-size: 12px;")
        layout.addWidget(self.status_label)
    
    def update_frame(self, frame: np.ndarray, header: dict = None):
        """Update the displayed frame."""
        try:
            # Ensure RGB format
            if len(frame.shape) == 3 and frame.shape[2] == 3:
                height, width = frame.shape[:2]
                
                # Convert to QImage
                q_image = QImage(
                    frame.data,
                    width,
                    height,
                    width * 3,
                    QImage.Format_RGB888
                )
                
                # Convert to QPixmap and scale to fit label
                pixmap = QPixmap.fromImage(q_image)
                
                # Scale maintaining aspect ratio
                label_size = self.display_label.size()
                if label_size.width() > 0 and label_size.height() > 0:
                    scaled_pixmap = pixmap.scaled(
                        label_size,
                        Qt.KeepAspectRatio,
                        Qt.SmoothTransformation
                    )
                    self.display_label.setPixmap(scaled_pixmap)
                else:
                    self.display_label.setPixmap(pixmap)
                
                # Update status
                if header:
                    width_info = header.get('width', 0)
                    height_info = header.get('height', 0)
                    self.status_label.setText(f"Receiving: {width_info}x{height_info}")
        
        except Exception as e:
            logger.error("Error updating screen display", error=str(e))
    
    def set_presenter(self, presenter_name: str):
        """Set presenter status."""
        self.status_label.setText(f"Presenter: {presenter_name}")
    
    def clear(self):
        """Clear the display."""
        self.display_label.clear()
        self.display_label.setText("Screen Share\n(Waiting for presenter...)")
        self.status_label.setText("No active presenter")

