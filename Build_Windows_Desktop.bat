@echo off
setlocal
cd /d %~dp0

echo [1/4] Ensuring Python virtual environment...
if not exist venv\Scripts\python.exe (
  python -m venv venv
)
call venv\Scripts\activate.bat

echo [2/4] Installing Python dependencies...
pip install -r requirements.txt

echo [3/4] Installing Mission Control dependencies...
cd mission_control
npm install

echo [4/4] Building Windows installer...
npm run dist:win

echo Build complete. Check mission_control\dist for installer output.
endlocal
