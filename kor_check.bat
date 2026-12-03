@echo off
rem Korean check: plays a Korean lesson's clips beside the same lines read by Supertonic, a Korean-made voice on this computer, and opens the report.
rem Or type a Korean sentence to hear it. Nothing is recorded with ElevenLabs and no lesson file is changed.
setlocal
chcp 65001 >nul
set PYTHONUTF8=1
cd /d "%~dp0"
python -E -c "import supertonic" 2>nul
if errorlevel 1 (
  echo First run: installing Supertonic, the free Korean reference voice. It runs on this computer.
  python -m pip install supertonic
  if errorlevel 1 (echo Could not install it. & pause & exit /b 1)
)
python -E tools\kor_check.py %* --open
pause
