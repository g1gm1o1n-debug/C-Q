@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist bridge.py goto :notunzipped
call _python.bat || exit /b 1
if /i not "%~1"=="--quiet" set "ROOM_OPEN=1"
%PY% bridge.py web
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
