@echo off
rem Reel files for a hotspot picture: each thing lit up close with its word, then a recall round, written into
rem G:\My Drive\_VIDEO\<course>-<slug>\, ready for make_video.bat. Uses no ElevenLabs characters.
rem   vocab_video.bat eng/vocabulary/kitchen_hotspots
rem   vocab_video.bat eng/vocabulary/kitchen_hotspots --words fridge,toaster,oven,sink --name kitchen_a
setlocal
chcp 65001 >nul
set PYTHONUTF8=1
cd /d "%~dp0"
set LESSON=%*
if "%~1"=="" set /p LESSON=Lesson (for example eng/vocabulary/kitchen_hotspots): 
python -E tools\spot_video.py %LESSON%
pause
