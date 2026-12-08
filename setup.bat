@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist bridge.py goto :notunzipped
call _python.bat || exit /b 1
echo === C and Q: установка ===
echo.
echo [1/3] Ставлю пакет mcp...
%PY% -m pip install --disable-pip-version-check -q -r requirements.txt || (echo Не удалось установить mcp. & pause & exit /b 1)
echo.
echo [2/3] Модель...
%PY% bridge.py configure
echo.
echo [3/3] Подключаю к Claude Desktop...
%PY% bridge.py install
echo.
where llama-server >nul 2>nul || echo ВНИМАНИЕ: llama-server не найден. Установите llama.cpp: winget install llama.cpp
echo.
echo Готово. Дальше: start-llama.bat, затем start-room.bat. Настройки — в config.txt.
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
