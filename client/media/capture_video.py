"""
Video capture using OpenCV.
"""

import cv2
import numpy as np
import structlog
from typing import Optional, Callable
from threading import Thread
import time

from common.constants import (
    DEFAULT_VIDEO_WIDTH,
    DEFAULT_VIDEO_HEIGHT,
    DEFAULT_VIDEO_FPS
)

logger = structlog.get_logger()


class VideoCapture:
    """Captures video from webcam."""
    
    def __init__(self,
                 width: int = DEFAULT_VIDEO_WIDTH,
                 height: int = DEFAULT_VIDEO_HEIGHT,
                 fps: int = DEFAULT_VIDEO_FPS,
                 device: int = 0):
        self.width = width
        self.height = height
        self.fps = fps
        self.device = device
        self.cap: Optional[cv2.VideoCapture] = None
        self.running = False
        self.callback: Optional[Callable] = None
        self.capture_thread: Optional[Thread] = None
        self.frame_time = 1.0 / fps
    
    def start(self, callback: Optional[Callable] = None):
        """Start video capture."""
        if self.running:
            logger.warning("Video capture already running")
            return
        
        self.callback = callback
        self.running = True
        
        try:
            self.cap = cv2.VideoCapture(self.device)
            
            if not self.cap.isOpened():
                raise RuntimeError(f"Failed to open camera device {self.device}")
            
            # Set properties
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
            self.cap.set(cv2.CAP_PROP_FPS, self.fps)
            
            # Start capture thread
            self.capture_thread = Thread(target=self._capture_loop, daemon=True)
            self.capture_thread.start()
            
            logger.info(
                "Video capture started",
                device=self.device,
                width=self.width,
                height=self.height,
                fps=self.fps
            )
        except Exception as e:
            logger.error("Failed to start video capture", error=str(e))
            self.running = False
            raise
    
    def stop(self):
        """Stop video capture."""
        if not self.running:
            return
        
        self.running = False
        
        if self.capture_thread:
            self.capture_thread.join(timeout=1.0)
        
        if self.cap:
            self.cap.release()
            self.cap = None
        
        logger.info("Video capture stopped")
    
    def _capture_loop(self):
        """Main capture loop."""
        last_frame_time = time.time()
        
        while self.running:
            try:
                ret, frame = self.cap.read()
                
                if not ret:
                    logger.warning("Failed to read frame")
                    time.sleep(0.1)
                    continue
                
                # Resize if needed
                if frame.shape[1] != self.width or frame.shape[0] != self.height:
                    frame = cv2.resize(frame, (self.width, self.height))
                
                # Convert BGR to RGB
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                
                if self.callback:
                    try:
                        self.callback(frame_rgb)
                    except Exception as e:
                        logger.error("Error in video callback", error=str(e))
                
                # Frame rate limiting
                elapsed = time.time() - last_frame_time
                sleep_time = max(0, self.frame_time - elapsed)
                if sleep_time > 0:
                    time.sleep(sleep_time)
                last_frame_time = time.time()
            
            except Exception as e:
                logger.error("Error in capture loop", error=str(e))
                time.sleep(0.1)
    
    def get_available_devices(self) -> list:
        """Get list of available video devices."""
        devices = []
        for i in range(10):  # Check first 10 devices
            cap = cv2.VideoCapture(i)
            if cap.isOpened():
                width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                devices.append({
                    'index': i,
                    'name': f'Camera {i}',
                    'width': width,
                    'height': height
                })
                cap.release()
        return devices

