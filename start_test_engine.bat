@echo off
REM Test Engine Application Startup Script
REM This script starts the Test Engine GUI application

echo ========================================
echo    Test Engine Application Launcher
echo ========================================
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.7+ and try again
    pause
    exit /b 1
)

REM Check if required directories exist
if not exist "src" (
    echo ERROR: src directory not found
    echo Please run this script from the ProjectTests directory
    pause
    exit /b 1
)

if not exist "data" (
    echo Creating data directory...
    mkdir data
)

REM Display startup information
echo Starting Test Engine Application...
echo.
echo Features:
echo - PDF and TXT question import
echo - Ollama AI validation
echo - Test bank management
echo - Automatic logging to logs.txt
echo.
echo Press Ctrl+C to stop the application
echo ========================================
echo.

REM Start the application
python src\main.py

REM Handle application exit
echo.
echo ========================================
echo Application has stopped.
if exist "logs.txt" (
    echo Check logs.txt for detailed information
)
echo ========================================
pause