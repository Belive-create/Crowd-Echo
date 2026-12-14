@echo off
echo ============================================================
echo   CrowdEcho Backend -- Real-Time CV & Prediction Server
echo ============================================================
cd /d "d:\Crowd echo\backend"
set PIP_CACHE_DIR=d:\Crowd echo\.cache\pip
venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
pause
