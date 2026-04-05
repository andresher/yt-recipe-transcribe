"""Simple local HTTP server that serves a single rendered recipe HTML page."""

import socket
import subprocess
from http.server import HTTPServer, BaseHTTPRequestHandler


def get_local_ip() -> str:
    """Detect the machine's LAN IP address."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"


def get_tailscale_ip() -> str | None:
    """Detect the machine's Tailscale IP address, if available."""
    try:
        result = subprocess.run(
            ["tailscale", "ip", "-4"],
            capture_output=True, text=True, timeout=5,
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except Exception:
        pass
    return None


def serve_recipe(html: str, host: str = "0.0.0.0", port: int = 8080) -> None:
    """Start a local HTTP server that serves the given HTML for all GET requests."""

    class RecipeHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(html.encode("utf-8"))

        def log_message(self, format: str, *args: object) -> None:
            pass

    server = HTTPServer((host, port), RecipeHandler)

    lan_ip = get_local_ip()
    ts_ip = get_tailscale_ip()
    print("Recipe server running!")
    print(f"  Local:     http://127.0.0.1:{port}")
    print(f"  Network:   http://{lan_ip}:{port}")
    if ts_ip:
        print(f"  Tailscale: http://{ts_ip}:{port}  <-- use this in MealBoard")
    print("Press Ctrl+C to stop.")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
