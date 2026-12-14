@echo off
chcp 65001 >nul
title Nidaa - local server
cd /d "%~dp0"

REM ===== First run only (needs internet): create venv and install requirements =====
if not exist ".venv\Scripts\python.exe" (
    echo [1/2] Creating virtual environment...
    python -m venv .venv
    echo [2/2] Installing requirements...
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
)

if not exist ".env" copy ".env.example" ".env" >nul

REM Open the browser on the presentation page after 3 seconds
start "" cmd /c "timeout /t 3 >nul & start http://127.0.0.1:5000/presentation"

".venv\Scripts\python.exe" app.py
pause
