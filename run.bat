@echo off
:: run.bat - Launch the Fuel Station application
cd /d "%~dp0"
echo Launching Fuel Station Shift Sales & Tank Reconciliation...
python main.py
if %errorlevel% neq 0 (
    echo.
    echo The application exited with an error.
    pause
    exit /b %errorlevel%
)
