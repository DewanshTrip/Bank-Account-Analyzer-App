@echo off
echo Starting Smart Bank Statement Analyzer...
python bank_analyzer_app.py
if %errorlevel% neq 0 (
    echo.
    echo ERROR: Failed to start the application.
    echo Make sure you have run install.bat first.
    pause
)
