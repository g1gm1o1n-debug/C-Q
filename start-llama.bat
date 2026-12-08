@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist bridge.py (echo Не найден bridge.py. Распакуйте архив целиком: правой кнопкой - "Извлечь все...", и запускайте из распакованной папки.& pause & exit /b 1)
if not exist config.bat (echo Сначала запустите setup.bat & pause & exit /b 1)
call config.bat
if not exist "%MODEL%" (echo Модель не найдена: "%MODEL%"& echo Укажите правильный путь в config.bat ^(переменная MODEL^).& pause & exit /b 1)
where llama-server >nul 2>nul || (echo llama-server не найден. Установите: winget install llama.cpp и откройте новое окно.& pause & exit /b 1)
if "%THREADS%"=="" set /a THREADS=%NUMBER_OF_PROCESSORS%/2
echo Запускаю llama-server на порту %LLAMA_PORT%...
llama-server -m "%MODEL%" -ngl 99 --n-cpu-moe %N_CPU_MOE% -np 1 -c %CTX% -fa on -ctk q8_0 -ctv q8_0 -t %THREADS% --jinja --port %LLAMA_PORT% %EXTRA%
pause
