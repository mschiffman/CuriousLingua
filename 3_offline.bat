@echo off
rem Offline single-file lessons (fonts, pictures and audio inside) -> <course>\single\
rem English is given away: its new and changed copies are then offered for upload, so each page gets a Download button.
cd /d "%~dp0"
echo   Enter      English lessons whose offline copy is missing or out of date
echo   all        every English lesson
echo   or type a lesson, a strand or a course:  fr/expressions/greetings   eng/reading   fr
set "PICK="
set /p PICK=Build: 
if "%PICK%"=="" set "PICK=--changed"
python -E tools\offline.py %PICK%
pause
