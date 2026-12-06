@echo off
rem AivisSpeech reads a Japanese lesson line by line, before anything is recorded, and opens the report:
rem the accent, the pitch curve and one recording per line, plus all.wav (every line, with pauses) for the voice changer.
rem Open AivisSpeech first. No lesson file is changed and no ElevenLabs characters are used.
setlocal
chcp 65001 >nul
set PYTHONUTF8=1
cd /d "%~dp0"
python -E tools\aivis.py %* --open
pause
