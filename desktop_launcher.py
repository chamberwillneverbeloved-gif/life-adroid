import os
import json
import subprocess
import threading
import time
import webbrowser
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_FILE = ROOT / 'lifeos-data.json'
DATA_LOCK = threading.Lock()
PORT = 8765
URL = f"http://127.0.0.1:{PORT}/?build=20261208-persist1"

class QuietHandler(SimpleHTTPRequestHandler):
    def _json_response(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.split("?", 1)[0] == "/api/data":
            try:
                with DATA_LOCK:
                    if DATA_FILE.exists():
                        payload = json.loads(DATA_FILE.read_text(encoding="utf-8"))
                    else:
                        payload = None
                self._json_response(200, {"data": payload})
            except Exception as exc:
                self._json_response(500, {"error": "Could not read local LifeOS data"})
            return
        return super().do_GET()

    def do_POST(self):
        if self.path.split("?", 1)[0] != "/api/data":
            self._json_response(404, {"error": "Not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 10 * 1024 * 1024:
                self._json_response(413, {"error": "Invalid data size"})
                return
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(payload, dict):
                self._json_response(400, {"error": "LifeOS data must be a JSON object"})
                return
            encoded = json.dumps(payload, ensure_ascii=False, indent=2)
            temp = DATA_FILE.with_suffix(".json.tmp")
            with DATA_LOCK:
                temp.write_text(encoded, encoding="utf-8")
                temp.replace(DATA_FILE)
            self._json_response(200, {"saved": True})
        except Exception:
            self._json_response(400, {"error": "Could not save LifeOS data"})

    def end_headers(self):
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        super().end_headers()

def stop_old_lifeos_listener():
    # Only stop the process occupying LifeOS's dedicated port if it is a prior
    # LifeOS launcher. Do not terminate unrelated Python processes.
    command = (
        "$c=Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue | "
        "Select-Object -First 1; "
        "if($c){$p=Get-CimInstance Win32_Process -Filter ('ProcessId='+$c.OwningProcess); "
        "if($p -and $p.CommandLine -match 'desktop_launcher\\.py'){Stop-Process -Id $p.ProcessId -Force; Start-Sleep -Milliseconds 900}}"
    )
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", command],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=8, check=False
        )
    except Exception:
        pass

def create_server():
    os.chdir(ROOT)
    try:
        return ThreadingHTTPServer(("127.0.0.1", PORT), QuietHandler)
    except OSError:
        stop_old_lifeos_listener()
        return ThreadingHTTPServer(("127.0.0.1", PORT), QuietHandler)

server = create_server()
threading.Thread(target=server.serve_forever, daemon=True).start()
window = {"obj": None}

def show(icon=None, item=None):
    w = window["obj"]
    if w:
        try:
            w.show()
            return
        except Exception:
            pass
    webbrowser.open(URL)

def quit_app(icon=None, item=None):
    try:
        if icon:
            icon.stop()
        server.shutdown()
    finally:
        os._exit(0)

def tray():
    try:
        import pystray
        from PIL import Image, ImageDraw
        im = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((3, 3, 61, 61), radius=15, fill=(155, 140, 255, 255))
        d.text((21, 13), "L", fill=(18, 19, 30, 255))
        menu = pystray.Menu(
            pystray.MenuItem("Open LifeOS", show, default=True),
            pystray.MenuItem("Quit LifeOS", quit_app)
        )
        pystray.Icon("LifeOS", im, "LifeOS is running", menu).run()
    except Exception:
        while True:
            time.sleep(3600)

def main():
    threading.Thread(target=tray, daemon=True).start()
    try:
        import webview
        w = webview.create_window("LifeOS", URL, width=1200, height=820, min_size=(360, 600))
        window["obj"] = w
        try:
            def closing():
                w.hide()
                return False
            w.events.closing += closing
        except Exception:
            pass
        webview.start()
        while True:
            time.sleep(3600)
    except ImportError:
        webbrowser.open(URL)
        while True:
            time.sleep(3600)

if __name__ == "__main__":
    main()
