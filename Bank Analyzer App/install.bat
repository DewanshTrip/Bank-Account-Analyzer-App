@echo off
echo ============================================
echo    Smart Bank Statement Analyzer Setup
echo ============================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python is not installed or not in PATH!
    echo Please install Python 3.10+ from https://python.org
    echo Make sure to check "Add Python to PATH" during installation.
    pause
    exit /b 1
)

echo Python found! Installing required packages...
echo.

REM Install requirements
pip install -r requirements.txt

if %errorlevel% neq 0 (
    echo.
    echo ERROR: Failed to install some packages.
    echo Try running: pip install pandas pdfplumber matplotlib customtkinter pillow
    pause
    exit /b 1
)

echo.
echo ============================================
echo    Installation Complete!
echo ============================================
echo.
echo To run the app, double-click "run_analyzer.bat"
echo Or run: python bank_analyzer_app.py
echo.
pause
