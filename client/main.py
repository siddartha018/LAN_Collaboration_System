"""
Client application entry point and main window.
"""

import sys
import asyncio
from typing import Optional
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QThread

from .ui.main_window import MainWindow
from .config import load_config
from .net.client_manager import ClientManager


import utils.transport
import utils.session
class AsyncThread(QThread):
    """Thread for running async event loop."""
    
    def __init__(self, client_manager: ClientManager):
        super().__init__()
        self.client_manager = client_manager
    
    def run(self):
        """Run the async event loop."""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(self.client_manager.start())
        loop.run_forever()


class ClientApp(QApplication):
    """Main client application."""
    
    def __init__(self, args):
        super().__init__(args)
        self.config = load_config()
        self.client_manager: Optional[ClientManager] = None
        self.main_window: Optional[MainWindow] = None
        self.async_thread: Optional[AsyncThread] = None
    
    def initialize(self):
        """Initialize the client application."""
        # Create main window
        self.main_window = MainWindow(self.config)
        self.main_window.show()
        
        # Create client manager
        self.client_manager = ClientManager(self.config, self.main_window)
        
        # Connect callbacks
        self._connect_callbacks()
        
        # Start async event loop in separate thread
        self.async_thread = AsyncThread(self.client_manager)
        self.async_thread.start()
    
    def _connect_callbacks(self):
        """Connect UI callbacks to client manager."""
        # Store original methods
        original_on_login = self.main_window.on_login_success
        original_presenter_granted = self.main_window.on_presenter_granted
        original_presenter_revoked = self.main_window.on_presenter_revoked
        
        # Wrap with manager callbacks
        def on_login(client_id, username):
            original_on_login(client_id, username)
            if self.client_manager:
                self.client_manager.on_login_success(client_id)
        
        def on_presenter_granted():
            original_presenter_granted()
            if self.client_manager:
                self.client_manager.on_presenter_granted()
        
        def on_presenter_revoked():
            original_presenter_revoked()
            if self.client_manager:
                self.client_manager.on_presenter_revoked()
        
        # Replace methods
        self.main_window.on_login_success = on_login
        self.main_window.on_presenter_granted = on_presenter_granted
        self.main_window.on_presenter_revoked = on_presenter_revoked


def main():
    """Main entry point."""
    app = ClientApp(sys.argv)
    app.initialize()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
