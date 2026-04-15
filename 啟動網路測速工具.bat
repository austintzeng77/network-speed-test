@echo off
title Network Speed Test Tool v1.0.0

echo.
echo  =========================================
echo    Network Speed Test Tool  v1.0.0
echo  =========================================
echo.

:: Check Python
echo  [CHECK] Detecting Python...
python --version
if errorlevel 1 (
    echo.
    echo  [ERROR] Python not found.
    echo  Please install Python 3.8+ from: https://www.python.org/downloads/
    echo  Make sure to check "Add Python to PATH" during installation.
    echo.
    pause
    exit /b 1
)
echo  [OK] Python detected.
echo.

:: Upgrade pip
echo  -----------------------------------------
echo  [1/3] Upgrading pip...
echo  -----------------------------------------
python -m pip install --upgrade pip
echo.

:: Install speedtest-cli
echo  -----------------------------------------
echo  [2/3] Installing speedtest-cli...
echo  -----------------------------------------
python -m pip install speedtest-cli
if errorlevel 1 (
    echo.
    echo  [ERROR] Failed to install speedtest-cli.
    echo  Please check your internet connection and try again.
    pause
    exit /b 1
)
echo.

:: Install matplotlib
echo  -----------------------------------------
echo  [3/3] Installing matplotlib...
echo  -----------------------------------------
python -m pip install matplotlib
if errorlevel 1 (
    echo.
    echo  [ERROR] Failed to install matplotlib.
    echo  Please check your internet connection and try again.
    pause
    exit /b 1
)
echo.

echo  =========================================
echo  [OK] All packages installed successfully.
echo  Starting Network Speed Test Tool...
echo  =========================================
echo.

:: Launch main program
cd /d "%~dp0"
python main.py

if errorlevel 1 (
    echo.
    echo  =========================================
    echo  [ERROR] Program exited with an error.
    echo  Please check error.log in this folder.
    echo  =========================================
    echo.
    pause
) else (
    echo.
    echo  [OK] Program closed normally.
    pause
)
