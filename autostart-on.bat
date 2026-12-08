@echo off
rem Adds llama-server and the Room to Windows startup (minimized), so scheduled tasks run after login.
set "DIR=%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
 "$s=New-Object -ComObject WScript.Shell; $st=[Environment]::GetFolderPath('Startup');" ^
 "$a=@{'start-llama'='';'start-room'='--quiet'};" ^
 "foreach($n in $a.Keys){ $l=$s.CreateShortcut((Join-Path $st ('C and Q - '+$n+'.lnk'))); $l.TargetPath=(Join-Path '%DIR%' ($n+'.bat')); $l.Arguments=$a[$n]; $l.WorkingDirectory='%DIR%'; $l.WindowStyle=7; $l.Save() }"
if errorlevel 1 (echo Failed to create startup shortcuts.) else (echo Done: llama-server and the Room will start minimized after login.)
pause
