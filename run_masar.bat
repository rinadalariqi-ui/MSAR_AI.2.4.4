@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo [MASAR] Creating Python virtual environment...
  py -3 -m venv .venv
  if errorlevel 1 python -m venv .venv
  if errorlevel 1 goto :error
)

echo [MASAR] Installing or updating required packages...
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto :error
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto :error

echo [MASAR] Starting the application...
".venv\Scripts\python.exe" -m streamlit run MASAR.py
if errorlevel 1 goto :error
goto :eof

:error
echo.
echo MASAR could not start. Check the Python installation and internet connection.
pause
exit /b 1
