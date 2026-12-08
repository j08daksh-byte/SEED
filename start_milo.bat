@echo off
setlocal
cd /d "%~dp0"

echo ==================================================
echo   MILO Hackathon Edition - Local Backend Launcher
echo ==================================================

if not exist ".env" (
    if exist ".env.example" (
        copy ".env.example" ".env" >nul
        echo [MILO] Created .env from .env.example
    )
)

set "PYTHON_EXE=python"
where python >nul 2>nul
if errorlevel 1 (
    if exist "%LOCALAPPDATA%\Python\bin\python.exe" (
        set "PYTHON_EXE=%LOCALAPPDATA%\Python\bin\python.exe"
    )
)

echo [MILO] Using Python: %PYTHON_EXE%
"%PYTHON_EXE%" -c "import fastapi, uvicorn, googleapiclient" >nul 2>nul
if errorlevel 1 (
    echo [MILO] Installing required dependencies...
    "%PYTHON_EXE%" -m pip install -r requirements.txt
)

echo [MILO] Starting FastAPI server on http://127.0.0.1:8788 ...
"%PYTHON_EXE%" -c "from backend.config import settings; print('[MILO] Local Pairing Token (paste in extension Settings once):', settings.api_token)"
echo [MILO] Press Ctrl+C to stop.
"%PYTHON_EXE%" -m uvicorn backend.main:app --host 127.0.0.1 --port 8788
pause
