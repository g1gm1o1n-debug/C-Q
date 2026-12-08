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
echo Рядом с этим файлом нет остальных файлов программы.
echo Похоже, он запущен прямо из ZIP-архива, не распакованного целиком.
echo Нажмите правой кнопкой по архиву - "Извлечь все..." - и запускайте из распакованной папки.
echo Сейчас запущено из: %~dp0
pause
exit /b 1
