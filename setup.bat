@echo off
cd /d "%~dp0"
echo === Lavender Tulip setup ===

where ffmpeg >nul 2>nul
if not errorlevel 1 goto python
echo Installing FFmpeg...
winget install Gyan.FFmpeg
echo.
echo Close this window and the terminal or VS Code, then run setup.bat again.
pause
exit /b

:python
if exist ".venv\Scripts\python.exe" goto packages
py -3 -m venv .venv
if not errorlevel 1 goto packages
python -m venv .venv
if errorlevel 1 goto nopython

:packages
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed

echo Rendering the video...
".venv\Scripts\python.exe" tulip.py
if errorlevel 1 goto failed

where code >nul 2>nul
if errorlevel 1 goto done
call code --install-extension tulip-player.vsix --force
".venv\Scripts\python.exe" play.py

:done
echo.
echo Done. Your video is tulip.mp4
echo If the player shows controls, press Ctrl+Shift+P in VS Code and run Reload Window.
pause
exit /b

:nopython
echo Python was not found. Run: winget install Python.Python.3.12
pause
exit /b 1

:failed
echo Setup failed. Read the error message above.
pause
exit /b 1
