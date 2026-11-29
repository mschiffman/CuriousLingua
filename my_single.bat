@echo off
rem One-file offline copies for yourself, of any course (French, Japanese, Korean, Spanish, English):
rem built into <course>\single\, copied into G:\My Drive\SINGLES\<LANGUAGE>\ ("singles_dir" in site.json) and never
rem uploaded. Type a lesson, a strand or a whole course.
rem   my_single.bat                        asks what to build, again and again; Enter alone to stop
rem   my_single.bat fr/vocabulary/marche   builds that and stops
setlocal
chcp 65001 >nul
set PYTHONUTF8=1
cd /d "%~dp0"
set "PICK=%*"
if not "%PICK%"=="" goto build
:ask
echo.
echo   A lesson, a strand or a course:  fr/vocabulary/marche   fr/expressions   jap
echo   (the name is the lesson's address without .html; Enter alone to stop)
set "PICK="
set /p PICK=Build: 
if "%PICK%"=="" goto done
:build
python -E tools\offline.py %PICK% --no-upload --keep
if "%~1"=="" goto ask
:done
pause
