@echo off
rem Cuts one long recording of a word list (Fundamentals, Sounds) into its word clips, at the pauses.
rem For a recording made outside the audio tool, for example AivisSpeech through the ElevenLabs voice changer.
rem Nothing is recorded and no ElevenLabs characters are used. The clips it replaces are kept aside.
setlocal
chcp 65001 >nul
set PYTHONUTF8=1
cd /d "%~dp0"
python -E tools\split_words.py %*
pause
