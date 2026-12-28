@echo off
rem Printable transcripts (PDF) of the speaking lessons and the grammar chapters, each beside its page.
rem Printed by Microsoft Edge without opening it. Then the pages are rebuilt, so each one shows its button.
cd /d "%~dp0"
echo   Enter      speaking lessons and grammar chapters whose transcript is missing or out of date
echo   all        every speaking lesson and grammar chapter
echo   or type a lesson, a strand or a course:  fr/speaking/f013_disbelief   fr/grammar   jap
set "PICK="
set /p PICK=Make: 
if "%PICK%"=="" set "PICK=--changed"
python -E tools\transcript.py %PICK%
pause
