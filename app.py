"""Model Seçici - bilgisayarına uygun yerel AI modellerini bulur.
Çalıştır: python app.py  ->  http://localhost:8765
Sadece Python standart kütüphanesi kullanır.
"""
import ctypes
import json
import os
import platform
import shutil
import subprocess
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("PORT", 8765))
KLASOR = os.path.dirname(os.path.abspath(__file__))


def ram_gb():
    if platform.system() == "Windows":
        class MEMSTAT(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("sullAvailExtendedVirtual", ctypes.c_ulonglong)]
        m = MEMSTAT()
        m.dwLength = ctypes.sizeof(MEMSTAT)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return round(m.ullTotalPhys / 1024**3, 1)
    try:
        return round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1024**3, 1)
    except (ValueError, OSError, AttributeError):
        return None


def gpu_bilgi():
    try:
        cikti = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=5).stdout.strip()
        if cikti:
            ad, mb = cikti.splitlines()[0].rsplit(",", 1)
            return {"ad": ad.strip(), "vram_gb": round(int(mb) / 1024, 1), "tip": "NVIDIA"}
    except (OSError, subprocess.SubprocessError, ValueError):
        pass
    return {"ad": "NVIDIA GPU bulunamadı (sadece CPU)", "vram_gb": 0, "tip": "Yok"}


def ollama_var():
    try:
        subprocess.run(["ollama", "--version"], capture_output=True, timeout=5)
        return True
    except (OSError, subprocess.SubprocessError):
        return False


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=KLASOR, **kw)

    def do_GET(self):
        if self.path == "/api/donanim":
            disk = shutil.disk_usage(os.path.expanduser("~"))
            veri = {"ram_gb": ram_gb(), "gpu": gpu_bilgi(), "cpu": platform.processor(),
                    "ollama": ollama_var(), "disk_bos_gb": round(disk.free / 1024**3),
                    "disk_toplam_gb": round(disk.total / 1024**3)}
            govde = json.dumps(veri, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(govde)
            return
        super().do_GET()


if __name__ == "__main__":
    print(f"Model Seçici çalışıyor: http://localhost:{PORT}")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
