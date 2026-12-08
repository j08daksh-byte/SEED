@echo off
setlocal
cd /d "%~dp0"

echo ==================================================
echo   MILO Hackathon Edition - Presentation Recovery
echo ==================================================

echo [MILO] Checking for stale listener on port 8788...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8788" ^| findstr "LISTENING"') do (
    echo [MILO] Terminating stale PID %%a on port 8788...
    taskkill /F /PID %%a >nul 2>nul
)

if not exist ".env" (
    if exist ".env.example" (
        copy ".env.example" ".env" >nul
        echo [MILO] Restored .env from .env.example
    )
)

set "PYTHON_EXE=python"
where python >nul 2>nul
if errorlevel 1 (
    if exist "%LOCALAPPDATA%\Python\bin\python.exe" (
        set "PYTHON_EXE=%LOCALAPPDATA%\Python\bin\python.exe"
    )
)

echo [MILO] Verifying backend import integrity...
"%PYTHON_EXE%" -c "from backend.main import app; from backend.config import settings; print('[MILO] Ready! Local Pairing Token:', settings.api_token)"
if errorlevel 1 (
    echo [MILO] Repairing dependencies from requirements.txt...
    "%PYTHON_EXE%" -m pip install -r requirements.txt
)

echo [MILO] Launching MILO backend on http://127.0.0.1:8788 ...
"%PYTHON_EXE%" -m uvicorn backend.main:app --host 127.0.0.1 --port 8788
pause
