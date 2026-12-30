import sys
import os
import threading
import http.server
import socketserver
import ctypes
from ctypes import wintypes

from PySide6 import QtCore, QtGui, QtWidgets
from PySide6.QtWebEngineWidgets import QWebEngineView

user32 = ctypes.windll.user32

def get_workerw():
    """Find or spawn the WorkerW handle behind desktop icons."""
    progman = user32.FindWindowW("Progman", None)
    result = ctypes.c_ulong()
    # 0x052C spawns the WorkerW layer in Windows Explorer
    user32.SendMessageTimeoutW(progman, 0x052C, 0, 0, 0, 1000, ctypes.byref(result))

    target_workerw = None

    def enum_windows(hwnd, lparam):
        nonlocal target_workerw
        shell_view = user32.FindWindowExW(hwnd, 0, "SHELLDLL_DefView", None)
        if shell_view != 0:
            target_workerw = user32.FindWindowExW(0, hwnd, "WorkerW", None)
        return True

    WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    user32.EnumWindows(WNDENUMPROC(enum_windows), 0)

    return target_workerw or progman

class SilentServer(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass  # Suppress HTTP access logging

def start_local_server(directory):
    os.chdir(directory)
    # Bind to port 0 to automatically pick any free port
    server = socketserver.TCPServer(("127.0.0.1", 0), SilentServer)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    return port

class WallpaperWindow(QtWidgets.QMainWindow):
    def __init__(self, port):
        super().__init__()
        self.setWindowFlags(QtCore.Qt.FramelessWindowHint)

        self.web = QWebEngineView(self)
        self.setCentralWidget(self.web)

        # Allow WebGL hardware acceleration
        self.web.settings().setAttribute(
            self.web.settings().WebAttribute.WebGLEnabled, True
        )
        self.web.settings().setAttribute(
            self.web.settings().WebAttribute.Accelerated2dCanvasEnabled, True
        )

        self.web.setUrl(QtCore.QUrl(f"http://127.0.0.1:{port}/1.html"))

        # Poll mouse position so desktop movements still control the parallax
        self.mouse_timer = QtCore.QTimer(self)
        self.mouse_timer.setInterval(16)  # ~60 FPS
        self.mouse_timer.timeout.connect(self.sync_mouse)
        self.mouse_timer.start()

    def sync_mouse(self):
        pos = QtGui.QCursor.pos()
        # Injects global desktop cursor coordinates into the HTML engine
        self.web.page().runJavaScript(f"updatePointer({pos.x()}, {pos.y()});")

def main():
    app = QtWidgets.QApplication(sys.argv)
    script_dir = os.path.dirname(os.path.abspath(__file__))

    port = start_local_server(script_dir)
    window = WallpaperWindow(port)

    # Get primary screen resolution
    screen = app.primaryScreen().geometry()
    window.setGeometry(0, 0, screen.width(), screen.height())
    window.show()

    # Reparent window to WorkerW layer behind desktop icons
    hwnd = int(window.winId())
    workerw = get_workerw()

    GWL_STYLE = -16
    WS_CHILD = 0x40000000
    WS_VISIBLE = 0x10000000

    user32.SetParent(hwnd, workerw)
    user32.SetWindowLongW(hwnd, GWL_STYLE, WS_CHILD | WS_VISIBLE)
    user32.MoveWindow(hwnd, 0, 0, screen.width(), screen.height(), True)

    sys.exit(app.exec())

if __name__ == "__main__":
    main()