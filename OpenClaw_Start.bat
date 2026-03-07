@echo off
cd /d %~dp0

if exist venv\Scripts\activate.bat (
  call venv\Scripts\activate.bat
) else if exist .venv\Scripts\activate.bat (
  call .venv\Scripts\activate.bat
) else (
  echo No virtual environment found.
  echo Create one with: python -m venv venv
  echo Then install deps with: pip install -r requirements.txt
)

findstr /C:"CHANGE_ME" config\users.yaml >nul
if %ERRORLEVEL%==0 (
  echo First-run security setup is required.
  python runtime\setup_security.py
)

python runtime\main.py
