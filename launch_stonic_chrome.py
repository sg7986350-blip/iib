from pathlib import Path
import subprocess, time, sys, webbrowser

root = Path(r"E:\Personal-AI-Agent")
url = "http://127.0.0.1:8088/stonic-fullscreen"
chrome = r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"

# Ensure backend is up on 127.0.0.1:8088
subprocess.Popen(
    [str(root / "venv" / "Scripts" / "pythonw.exe"), str(root / "app" / "stonic_dashboard_app.py")],
    cwd=str(root / "app"),
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL,
)
time.sleep(2.5)

if chrome and Path(chrome).exists():
    subprocess.Popen([chrome, url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
else:
    webbrowser.open(url, new=2)
