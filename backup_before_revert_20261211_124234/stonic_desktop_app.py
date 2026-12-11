import os
import time
import logging
import subprocess
import urllib.request
import webview

BASE_DIR = r"E:\Personal-AI-Agent"
APP_SCRIPT = os.path.join(BASE_DIR, "app", "stonic_dashboard_app.py")
LOG_FILE = os.path.join(BASE_DIR, "desktop_app.log")
URL = "http://127.0.0.1:8088"
FULLSCREEN_URL = URL + "/stonic-fullscreen"
LOGO_URL = URL + "/logo_withoutbackground.png"
FALLBACK_LOGO_URL = URL + "/logo.png"

logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)


def server_ready(url: str) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=1.5) as resp:
            return resp.status in (200, 301, 302, 307, 308)
    except Exception:
        return False


def start_backend_if_needed():
    if server_ready(URL):
        logging.info("Backend already running on %s", URL)
        return None
    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    logging.info("Starting backend: %s", APP_SCRIPT)
    proc = subprocess.Popen(
        [r"E:\Personal-AI-Agent\venv\Scripts\python.exe", APP_SCRIPT],
        cwd=BASE_DIR,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        stdin=subprocess.DEVNULL,
        creationflags=creation_flags,
    )
    for _ in range(60):
        if server_ready(URL):
            logging.info("Backend is ready.")
            break
        time.sleep(0.4)
    return proc


class DesktopBridge:
    def open_url(self, target_url: str):
        if webview.windows:
            if not target_url.startswith("http"):
                target_url = URL.rstrip("/") + "/" + target_url.lstrip("/")
            logging.info("Navigating internal window to %s", target_url)
            webview.windows[0].load_url(target_url)

    def reload_app(self):
        if webview.windows:
            webview.windows[0].load_url(webview.windows[0].get_current_url() or URL)


def build_js() -> str:
    js = """
(function() {
    var logoPrimary = "__LOGO_PRIMARY__";
    var logoFallback = "__LOGO_FALLBACK__";
    var baseUrl = "__BASE_URL__";
    var fullUrl = "__FULL_URL__";

    if (document.getElementById("stonic-app-bar")) return;

    var bar = document.createElement("div");
    bar.id = "stonic-app-bar";
    bar.style.cssText = "position:fixed;bottom:14px;left:14px;z-index:2147483647;display:flex;align-items:center;gap:8px;padding:6px 12px;border-radius:999px;background:rgba(15,18,28,0.92);border:1px solid rgba(255,255,255,0.22);color:#fff;font-family:sans-serif;font-size:12px;";

    var img = document.createElement("img");
    img.src = logoPrimary + "?v=" + Date.now();
    img.alt = "Stonic AI Logo";
    img.style.cssText = "width:24px;height:24px;border-radius:50%;object-fit:contain;background:#fff;padding:2px;";
    img.onerror = function() {
        if (!img.dataset.fb) {
            img.dataset.fb = "1";
            img.src = logoFallback + "?v=" + Date.now();
        }
    };

    var lbl = document.createElement("span");
    lbl.textContent = "Stonic AI";
    lbl.style.fontWeight = "600";

    var fsBtn = document.createElement("button");
    fsBtn.textContent = "Full Screen";
    fsBtn.style.cssText = "border:none;border-radius:999px;padding:3px 9px;cursor:pointer;background:rgba(56,189,248,0.25);color:#e0f2fe;font-size:11px;";
    fsBtn.onclick = function() {
        if (window.pywebview && window.pywebview.api && window.pywebview.api.open_url) {
            window.pywebview.api.open_url(fullUrl);
        } else {
            window.location.href = fullUrl;
        }
    };

    var dashBtn = document.createElement("button");
    dashBtn.textContent = "Dashboard";
    dashBtn.style.cssText = "border:none;border-radius:999px;padding:3px 9px;cursor:pointer;background:rgba(255,255,255,0.16);color:#fff;font-size:11px;";
    dashBtn.onclick = function() {
        if (window.pywebview && window.pywebview.api && window.pywebview.api.open_url) {
            window.pywebview.api.open_url(baseUrl);
        } else {
            window.location.href = baseUrl;
        }
    };

    bar.appendChild(img);
    bar.appendChild(lbl);
    bar.appendChild(fsBtn);
    bar.appendChild(dashBtn);
    document.body.appendChild(bar);
})();
"""
    return (
        js.replace("__LOGO_PRIMARY__", LOGO_URL)
        .replace("__LOGO_FALLBACK__", FALLBACK_LOGO_URL)
        .replace("__BASE_URL__", URL)
        .replace("__FULL_URL__", FULLSCREEN_URL)
    )


def inject_ui(win):
    try:
        win.evaluate_js(build_js())
    except Exception as exc:
        logging.error("evaluate_js error: %s", exc)


def main():
    logging.info("Launching Stonic AI Desktop App")
    proc = start_backend_if_needed()
    bridge = DesktopBridge()
    window = webview.create_window(
        title="Stonic AI",
        url=FULLSCREEN_URL,
        width=1280,
        height=820,
        min_size=(960, 640),
        js_api=bridge,
    )
    window.events.loaded += lambda: inject_ui(window)
    try:
        webview.start(debug=False)
    except Exception as exc:
        logging.exception("webview.start crashed: %s", exc)
    finally:
        if proc is not None and proc.poll() is None:
            proc.terminate()
        logging.info("Stonic AI Desktop App exited.")


if __name__ == "__main__":
    main()
