@echo off
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
 "$st=[Environment]::GetFolderPath('Startup'); Get-ChildItem -LiteralPath $st | Where-Object { $_.Name -like 'C&Q - *.lnk' } | Remove-Item -ErrorAction SilentlyContinue"
echo Done: autostart removed.
pause
