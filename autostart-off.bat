@echo off
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
 "$st=[Environment]::GetFolderPath('Startup'); Get-ChildItem -LiteralPath $st -Filter 'C and Q - *.lnk' | Remove-Item -ErrorAction SilentlyContinue"
echo Done: autostart removed.
pause
