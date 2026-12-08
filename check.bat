@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist bridge.py (echo Не найден bridge.py. Распакуйте архив целиком: правой кнопкой - "Извлечь все...", и запускайте из распакованной папки.& pause & exit /b 1)
if exist config.bat call config.bat
if not "%LLAMA_PORT%"=="" set "LLAMA_URL=http://127.0.0.1:%LLAMA_PORT%"
set "PY=python"
where py >nul 2>nul && set "PY=py -3"
%PY% bridge.py check
pause
