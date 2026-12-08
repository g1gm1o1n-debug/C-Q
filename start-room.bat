@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist bridge.py (echo Не найден bridge.py. Распакуйте архив целиком: правой кнопкой - "Извлечь все...", и запускайте из распакованной папки.& pause & exit /b 1)
if exist config.bat call config.bat
if "%LLAMA_PORT%"=="" set "LLAMA_PORT=8080"
if "%ROOM_PORT%"=="" set "ROOM_PORT=8765"
set "LLAMA_URL=http://127.0.0.1:%LLAMA_PORT%"
set "PY="
where py >nul 2>nul && (py -3 -c "1" >nul 2>nul && set "PY=py -3")
if not defined PY (where python >nul 2>nul && (python -c "1" >nul 2>nul && set "PY=python"))
if not defined PY (echo Python не найден. Запустите setup.bat. & pause & exit /b 1)
if /i not "%~1"=="--quiet" set "ROOM_OPEN=1"
echo Комната: http://127.0.0.1:%ROOM_PORT%
%PY% bridge.py web
pause
