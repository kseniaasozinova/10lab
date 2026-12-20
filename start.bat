@echo off
setlocal
cd /d "%~dp0"

echo ==========================================
echo ISS Tracker - Variant 8
echo ==========================================
echo.

where py >nul 2>nul
if not errorlevel 1 (
    set "PYTHON=py -3"
) else (
    where python >nul 2>nul
    if errorlevel 1 (
        echo Python was not found.
        echo Install Python 3 from https://www.python.org/downloads/
        echo During setup, enable Add Python to PATH.
        pause
        exit /b 1
    )
    set "PYTHON=python"
)

echo Checking pip...
%PYTHON% -m ensurepip --upgrade
if errorlevel 1 (
    echo Could not prepare pip. Check your Python installation.
    pause
    exit /b 1
)

echo Installing required packages...
%PYTHON% -m pip install --disable-pip-version-check --retries 2 --timeout 20 Flask requests
if errorlevel 1 (
    echo.
    echo Package installation failed.
    echo Check your internet connection, then run this file again.
    pause
    exit /b 1
)

echo.
echo Starting the local ISS application...
start "" cmd /c "ping 127.0.0.1 -n 4 >nul & start http://127.0.0.1:5000/"
%PYTHON% app.py

echo.
echo The application has stopped.
pause
endlocal
