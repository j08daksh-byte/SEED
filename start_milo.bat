@echo off
setlocal EnableDelayedExpansion
cd /d "%~dp0"

echo ==================================================
echo   MILO - Local Backend Launcher
echo ==================================================

if not exist ".env" (
    if exist ".env.example" (
        copy ".env.example" ".env" >nul
        echo [MILO] Created .env from .env.example
    )
)

set "PY_CMD="

REM 1. Prefer Python Launcher (py -3) when installed
py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3,10) else 1)" >nul 2>nul
if not errorlevel 1 (
    set "PY_CMD=py -3"
)

REM 2. Probe standard real Python installs (skipping broken WindowsApps Store stub)
if not defined PY_CMD (
    for %%P in (
        "%LOCALAPPDATA%\Python\bin\python.exe"
        "%LOCALAPPDATA%\Programs\Python\Python314\python.exe"
        "%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
        "%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
        "%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
    ) do (
        if not defined PY_CMD if exist %%P (
            %%P -c "import sys; raise SystemExit(0 if sys.version_info >= (3,10) else 1)" >nul 2>nul
            if not errorlevel 1 set "PY_CMD=%%~P"
        )
    )
)

REM 3. Fallback to PATH python only if it genuinely executes >= 3.10
if not defined PY_CMD (
    python -c "import sys; raise SystemExit(0 if sys.version_info >= (3,10) else 1)" >nul 2>nul
    if not errorlevel 1 set "PY_CMD=python"
)

if not defined PY_CMD (
    echo [ERROR] No working Python 3.10+ interpreter found ^(skipping Windows Store alias^).
    echo         Install Python 3.12+ from python.org or ensure 'py -3' works in CMD.
    pause
    exit /b 1
)

echo [MILO] Using Python: !PY_CMD!

!PY_CMD! -c "import fastapi, uvicorn, groq, googleapiclient, cryptography" >nul 2>nul
if errorlevel 1 (
    echo [MILO] Installing required dependencies...
    !PY_CMD! -m pip install -r requirements.txt
    if errorlevel 1 (
        echo [ERROR] Dependency installation failed.
        pause
        exit /b 1
    )
    !PY_CMD! -c "import fastapi, uvicorn, groq, googleapiclient, cryptography" >nul 2>nul
    if errorlevel 1 (
        echo [ERROR] Required packages still missing after pip install.
        pause
        exit /b 1
    )
)

echo [MILO] Starting FastAPI server on http://127.0.0.1:8788 ...
!PY_CMD! -c "from backend.main import app; from backend.config import settings; print('[MILO] Ready! Local Pairing Token:', settings.api_token)"
if errorlevel 1 (
    echo [ERROR] Backend import check failed. Fix configuration errors above before starting.
    pause
    exit /b 1
)

echo [MILO] Press Ctrl+C to stop.
!PY_CMD! -m uvicorn backend.main:app --host 127.0.0.1 --port 8788
pause
