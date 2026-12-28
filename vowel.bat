@echo off
rem Vowel check: places the vowel of your own recordings on a vowel chart beside the reference recordings of the same words, and opens the report.
rem Your recordings go in media\my_voice\<sound>\ (take.wav for the whole list, or 01.wav, 02.wav ...). Nothing is recorded or uploaded and no lesson file is changed.
setlocal
chcp 65001 >nul
set PYTHONUTF8=1
cd /d "%~dp0"
python -E tools\vowel.py %* --open
pause
