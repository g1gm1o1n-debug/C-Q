@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === C and Q: установка ===
call :findpy || goto :eof
%PY% -c "import sys; sys.exit(0 if sys.version_info>=(3,10) else 1)" || (echo Нужен Python 3.10 или новее: winget install Python.Python.3.12 & pause & exit /b 1)
echo.
echo [1/3] Ставлю пакет mcp...
%PY% -m pip install --disable-pip-version-check -q -r requirements.txt || (echo Не удалось установить mcp. & pause & exit /b 1)
echo [2/3] Настройки...
if not exist config.bat (copy /y config.example.bat config.bat >nul & echo Создан config.bat — впишите в него путь к модели.) else (echo config.bat уже есть, не трогаю.)
call config.bat
set "LLAMA_URL=http://127.0.0.1:%LLAMA_PORT%"
echo [3/3] Подключаю к Claude Desktop...
%PY% bridge.py install
echo.
where llama-server >nul 2>nul || echo ВНИМАНИЕ: llama-server не найден. Установите llama.cpp: winget install llama.cpp
echo.
echo Дальше: откройте config.bat и укажите MODEL, затем запустите start-llama.bat и start-room.bat
pause
exit /b 0

:findpy
set "PY="
where py >nul 2>nul && (py -3 -c "1" >nul 2>nul && set "PY=py -3")
if not defined PY (where python >nul 2>nul && (python -c "1" >nul 2>nul && set "PY=python"))
if not defined PY (echo Python не найден. Установите: winget install Python.Python.3.12 и откройте новое окно. & pause & exit /b 1)
exit /b 0
