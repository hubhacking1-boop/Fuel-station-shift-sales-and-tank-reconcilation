@echo off
:: setup.bat - Fuel Station Project setup
echo ========================================
echo  Fuel Station Shift Sales & Tank Reconciliation
echo  Setup
echo ========================================
echo.

:: Check Python installation
echo [1/4] Checking Python installation...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python is not installed or not in PATH.
    echo Please install Python from https://www.python.org and try again.
    pause
    exit /b 1
)
echo Python found.

:: Check dependencies (standard library only)
echo [2/4] Checking dependencies...
echo No external libraries required. Using Python standard library only.

:: Create required directories
echo [3/4] Creating directories and data files...
if not exist "data" mkdir data
if not exist "reports" mkdir reports

:: Ensure JSON data files exist
if not exist "data\shifts.json" type nul > "data\shifts.json"
if not exist "data\sales.json" type nul > "data\sales.json"
if not exist "data\tanks.json" type nul > "data\tanks.json"

echo [4/4] Setup complete.
echo.
echo The project is ready. Press any key to launch the application...
pause >nul
call run.bat
