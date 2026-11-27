"""Stencil print server: serves index.html and prints PNG pages on the A40 over USB.
Run: python server.py   then open the printed URL on any device on the same Wi-Fi.
No auth: anyone on your network can print. Fine at home; don't expose it to the internet."""
import io, os, socket, subprocess, sys, threading
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from PIL import Image
import pp

PORT = int(os.environ.get("BEARPRINT_PORT", 8040))
MAX_UPLOAD = 20 * 1024 * 1024
HERE = Path(__file__).parent
lock = threading.Lock()                                    # one job at a time


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, body, ctype="text/plain; charset=utf-8"):
        body = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")             # always serve the latest page after an update
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            self.reply(200, (HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
        elif path == "/bear.svg":
            self.reply(200, (HERE / "bear.svg").read_bytes(), "image/svg+xml")
        elif path == "/address":
            self.reply(200, f"http://{lan_ip()}:{PORT}")
        else:
            self.reply(404, "not found")

    def do_POST(self):
        url = urlparse(self.path)
        if url.path == "/eject":
            return self.job(pp.eject, "ejected")
        if url.path != "/print":
            return self.reply(404, "not found")
        n = int(self.headers.get("Content-Length", 0))
        if not 0 < n <= MAX_UPLOAD:
            return self.reply(413, "page too large")
        try:
            img = Image.open(io.BytesIO(self.rfile.read(n))).convert("L")
        except Exception:
            return self.reply(400, "not an image")
        if img.width != pp.WIDTH or not 0 < img.height <= 65535:
            return self.reply(400, f"page must be {pp.WIDTH} px wide and at most 65535 tall")
        q = parse_qs(url.query)
        density = int(q.get("density", ["2"])[0])
        auto_eject = q.get("eject", ["0"])[0] == "1"
        if density not in (0, 1, 2):
            return self.reply(400, "density must be 0, 1 or 2")
        img = img.point(lambda p: 255 if p > 127 else 0)  # pages arrive pre-thresholded; make sure
        def run():
            pp.print_image(img, density=density)
            if auto_eject:
                waited = pp.wait_idle()
                print(f"printed; printer idle after {waited:.1f}s, ejecting")
                pp.eject()
        self.job(run, "printed")

    def job(self, fn, done):
        """Run one printer operation at a time, reconnecting first (survives replugging)."""
        if not lock.acquire(blocking=False):
            return self.reply(409, "printer busy")
        try:
            pp.connect()
            fn()
        except Exception as e:
            return self.reply(503, f"printer error: {e}")
        finally:
            lock.release()
        self.reply(200, done)


def lan_ip():
    for iface in ("en0", "en1") if sys.platform == "darwin" else ():   # macOS Wi-Fi/Ethernet; avoids picking a VPN tunnel
        try:
            ip = subprocess.run(["ipconfig", "getifaddr", iface], capture_output=True, text=True).stdout.strip()
            if ip:
                return ip
        except OSError:
            pass
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))                   # no packet sent; just picks the LAN interface
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def serve():
    print(f"Bearprint: http://{lan_ip()}:{PORT}  (this computer: http://localhost:{PORT})")
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()


if __name__ == "__main__":
    serve()
