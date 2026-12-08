@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist bridge.py goto :notunzipped
call _python.bat || exit /b 1
echo === C and Q: setup ===
echo.
echo [1/3] Installing the mcp package...
%PY% -m pip install --disable-pip-version-check -q -r requirements.txt || (echo Could not install mcp. & pause & exit /b 1)
echo.
echo [2/3] Model...
%PY% bridge.py configure
echo.
echo [3/3] Connecting to Claude Desktop...
%PY% bridge.py install
echo.
where llama-server >nul 2>nul || echo WARNING: llama-server not found. Install llama.cpp: winget install llama.cpp
echo.
echo Done. Next: start-llama.bat, then start-room.bat. Settings are in config.txt.
pause
exit /b 0

:notunzipped
echo.
echo The other program files are missing next to this file.
echo It looks like it was started from inside the ZIP archive.
echo Right-click the archive - "Extract All..." - and run it from the extracted folder.
echo Started from: %~dp0
pause
exit /b 1
