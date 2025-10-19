@echo off
echo ========================================
@echo off
echo ========================================
echo   FactFinder AI - Backend Startup
echo ========================================
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found! Please install Python 3.8+ and add to PATH.
    echo.
    pause
    exit /b 1
)

echo [OK] Python found
echo.
echo Starting backend server on http://127.0.0.1:8000
echo CORS enabled for ports: 8000, 8501, 5500 (Live Server)
echo.
echo Press Ctrl+C to stop the server
echo ========================================
echo.

python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
echo ========================================
echo.
echo Checking Python environment...
python --version
if %errorlevel% neq 0 (
    echo ERROR: Python not found! Please install Python 3.9+
    pause
    exit /b 1
)
echo.
echo Starting backend server on http://127.0.0.1:8000
echo.
echo Press Ctrl+C to stop the server
echo ========================================
echo.
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
