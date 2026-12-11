@echo off
cd /d "E:\Personal-AI-Agent"
set "PYTHONPATH=E:\Personal-AI-Agent"
if exist "E:\Personal-AI-Agent\venv\Scripts\python.exe" (
    "E:\Personal-AI-Agent\venv\Scripts\python.exe" -m app.desktop_launcher >> "E:\Personal-AI-Agent\logs\launcher.log" 2>&1
) else (
    python -m app.desktop_launcher >> "E:\Personal-AI-Agent\logs\launcher.log" 2>&1
)
