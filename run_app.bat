@echo off
echo ============================================================
echo      Starting CrowdEcho System (End-to-End)
echo ============================================================
echo Starting Backend & Frontend Web Console on http://127.0.0.1:8000 ...

start "" http://127.0.0.1:8000

cd /d "d:\Crowd echo\backend"
set PIP_CACHE_DIR=d:\Crowd echo\.cache\pip
venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
pause
