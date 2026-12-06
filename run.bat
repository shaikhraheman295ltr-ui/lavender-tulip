@echo off
setlocal
cd /d "%~dp0"
title Lavender Tulip

if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    py -3 -m venv .venv
    if not errorlevel 1 goto deps
    python -m venv .venv
    if errorlevel 1 goto nopython
)

:deps
".venv\Scripts\python.exe" -c "import cv2, numpy" >nul 2>nul
if errorlevel 1 (
    echo Installing requirements...
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 goto failed
)

if "%~1"=="" (
    where ffmpeg >nul 2>nul
    if errorlevel 1 goto noffmpeg
)

echo Running tulip.py...
".venv\Scripts\python.exe" tulip.py %*
if errorlevel 1 goto failed

if "%~1"=="" (
    echo Opening tulip.mp4...
    start "" tulip.mp4
)

echo.
echo Done. Your video is tulip.mp4
pause
exit /b 0

:nopython
echo Python was not found. Install it with: winget install Python.Python.3.12
pause
exit /b 1

:noffmpeg
echo FFmpeg was not found. Install it with: winget install Gyan.FFmpeg
echo Then reopen this window and run run.bat again.
pause
exit /b 1

:failed
echo Something failed. Read the error above.
pause
exit /b 1
