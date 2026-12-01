"""Local assets and Windows Explorer clipboard support for the desktop app."""

import base64
import ctypes
from ctypes import wintypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from secrets import token_hex
import time
from urllib.parse import unquote, urlsplit


FILE_TYPES = {".pdf", ".png", ".jpg", ".jpeg", ".jfif", ".webp", ".bmp", ".gif",
              ".avif", ".ico", ".svg", ".tif", ".tiff"}
CONTENT_TYPES = {".html": "text/html; charset=utf-8", ".mjs": "text/javascript",
                 ".js": "text/javascript", ".wasm": "application/wasm"}
CLIPBOARD_LIMIT = 64 * 1024 * 1024


def explorer_clipboard_paths():
    user32, shell32 = ctypes.windll.user32, ctypes.windll.shell32
    user32.GetClipboardData.argtypes = [wintypes.UINT]
    user32.GetClipboardData.restype = wintypes.HANDLE
    shell32.DragQueryFileW.argtypes = [
        wintypes.HANDLE, wintypes.UINT, wintypes.LPWSTR, wintypes.UINT,
    ]
    shell32.DragQueryFileW.restype = wintypes.UINT
    for _ in range(5):
        if user32.OpenClipboard(None):
            break
        time.sleep(.025)
    else:
        raise OSError("剪贴板正被占用，请重试")
    try:
        handle = user32.GetClipboardData(15)  # CF_HDROP
        if not handle:
            return []
        paths = []
        count = shell32.DragQueryFileW(handle, 0xFFFFFFFF, None, 0)
        for index in range(count):
            length = shell32.DragQueryFileW(handle, index, None, 0)
            buffer = ctypes.create_unicode_buffer(length + 1)
            if shell32.DragQueryFileW(handle, index, buffer, len(buffer)):
                paths.append(Path(buffer.value))
        return paths
    finally:
        user32.CloseClipboard()


def clipboard_files():
    files, skipped, remaining = [], 0, CLIPBOARD_LIMIT
    for source in explorer_clipboard_paths():
        if source.suffix.lower() not in FILE_TYPES:
            skipped += 1
            continue
        try:
            if not source.is_file() or source.stat().st_size > remaining:
                skipped += 1
                continue
            with source.open("rb") as stream:
                data = stream.read(remaining + 1)
            if len(data) > remaining:
                skipped += 1
                continue
        except OSError:
            skipped += 1
            continue
        files.append({"name": source.name, "data": base64.b64encode(data).decode("ascii")})
        remaining -= len(data)
    return {"files": files, "skipped": skipped}


class AppServer(ThreadingHTTPServer):
    def __init__(self, root):
        super().__init__(("127.0.0.1", 0), AppHandler)
        self.root = root.resolve()
        self.prefix = "/" + token_hex(24) + "/"
        self.origin = f"http://127.0.0.1:{self.server_port}"

    @property
    def url(self):
        return self.origin + self.prefix + "WatermarkTool.html"


class AppHandler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def reply(self, data, content_type):
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def route(self):
        if self.headers.get("Host") != self.server.origin.removeprefix("http://"):
            return ""
        path = unquote(urlsplit(self.path).path)
        return path.removeprefix(self.server.prefix) if path.startswith(self.server.prefix) else ""

    def do_GET(self):
        asset = self.route()
        if asset == "WatermarkTool.html":
            path = self.server.root / asset
        elif asset.startswith("pdfjs/"):
            directory = self.server.root / "pdfjs"
            path = (self.server.root / asset).resolve()
            if not path.is_relative_to(directory):
                self.send_error(404)
                return
        else:
            self.send_error(404)
            return
        try:
            data = path.read_bytes()
        except OSError:
            self.send_error(404)
            return
        self.reply(data, CONTENT_TYPES.get(path.suffix.lower(), "application/octet-stream"))

    def do_POST(self):
        if (self.route() != "clipboard" or self.headers.get("Origin") != self.server.origin or
                self.headers.get("X-Watermark-Clipboard") != "paste"):
            self.send_error(403)
            return
        try:
            result = clipboard_files()
        except OSError as error:
            result = {"error": str(error)}
        self.reply(json.dumps(result, ensure_ascii=False).encode("utf-8"),
                   "application/json; charset=utf-8")
