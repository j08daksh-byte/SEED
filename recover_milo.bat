@echo off
setlocal EnableDelayedExpansion
cd /d "%~dp0"

echo ==================================================
echo   MILO - Presentation Recovery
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

set "PY_CMD="
py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3,10) else 1)" >nul 2>nul
if not errorlevel 1 set "PY_CMD=py -3"

if not defined PY_CMD (
    for %%P in (
        "%LOCALAPPDATA%\Python\bin\python.exe"
        "%LOCALAPPDATA%\Programs\Python\Python314\python.exe"
        "%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
        "%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
    ) do (
        if not defined PY_CMD if exist %%P (
            %%P -c "import sys; raise SystemExit(0 if sys.version_info >= (3,10) else 1)" >nul 2>nul
            if not errorlevel 1 set "PY_CMD=%%~P"
        )
    )
)

if not defined PY_CMD (
    python -c "import sys; raise SystemExit(0 if sys.version_info >= (3,10) else 1)" >nul 2>nul
    if not errorlevel 1 set "PY_CMD=python"
)

if not defined PY_CMD (
    echo [ERROR] No working Python 3.10+ interpreter found ^(Windows Store python alias is ignored^).
    pause
    exit /b 1
)

echo [MILO] Using Python: !PY_CMD!
!PY_CMD! -c "from backend.main import app; from backend.config import settings; print('[MILO] Ready! Local Pairing Token:', settings.api_token)"
if errorlevel 1 (
    echo [MILO] Repairing dependencies from requirements.txt...
    !PY_CMD! -m pip install -r requirements.txt
    if errorlevel 1 (
        echo [ERROR] Dependency repair failed.
        pause
        exit /b 1
    )
    !PY_CMD! -c "from backend.main import app; from backend.config import settings"
    if errorlevel 1 (
        echo [ERROR] Backend still failed to import cleanly.
        pause
        exit /b 1
    )
)

echo [MILO] Launching MILO backend on http://127.0.0.1:8788 ...
!PY_CMD! -m uvicorn backend.main:app --host 127.0.0.1 --port 8788
pause
