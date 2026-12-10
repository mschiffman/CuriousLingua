@echo off
rem Slow, clear takes for a panning video (pan_video.bat): each word with its article, slowly and at the usual pace,
rem the recall question, and every line of the Emma and Lucas scene. They go into the video's own folder
rem (G:\My Drive\_VIDEO\<course>-<slug>\slow\); the site's clips are left as they are.
rem It lists the takes and asks before using any ElevenLabs characters.
rem   record_slow_clear.bat fr/vocabulary/montagne_hotspots --test     one take only, to hear the pace first
rem   record_slow_clear.bat fr/vocabulary/montagne_hotspots            all of them
rem   record_slow_clear.bat fr/vocabulary/montagne_hotspots --redo montagne line03
setlocal
chcp 65001 >nul
set PYTHONUTF8=1
cd /d "%~dp0"
set LESSON=%*
if "%~1"=="" set /p LESSON=Lesson (for example fr/vocabulary/montagne_hotspots, add --test for one take): 
python -E tools\slow_clear.py %LESSON%
pause
