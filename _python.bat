@rem Finds Python 3.10+ and stores the command in PY. Used by the other .bat files.
set "PY="
where py >nul 2>nul && (py -3 -c "import sys;sys.exit(sys.version_info<(3,10))" >nul 2>nul && set "PY=py -3")
if not defined PY (where python >nul 2>nul && (python -c "import sys;sys.exit(sys.version_info<(3,10))" >nul 2>nul && set "PY=python"))
if not defined PY (
  echo Python 3.10 or newer was not found.
  echo Install it: winget install Python.Python.3.12  - then open a new window.
  pause
  exit /b 1
)
exit /b 0
