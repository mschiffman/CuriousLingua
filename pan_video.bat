@echo off
rem A moving video of one wide picture: the camera travels over it, stops at each thing, its word is said and shown;
rem then the Emma and Lucas scene, then a recall round. Written whole into G:\My Drive\_VIDEO\<course>-<slug>\ (nothing to stitch).
rem Uses no ElevenLabs characters. Slow takes for it: record_slow_clear.bat.
rem   pan_video.bat fr/vocabulary/montagne_hotspots              wide (16:9), for YouTube
rem   pan_video.bat fr/vocabulary/montagne_hotspots --tall       tall (9:16), for Facebook (--for youtube_shorts)
rem   pan_video.bat fr/vocabulary/montagne_hotspots --draft      half size, quick: to look at the camera
rem   pan_video.bat fr/vocabulary/montagne_hotspots --stills     one picture per stop: to check the boxes
setlocal
chcp 65001 >nul
set PYTHONUTF8=1
cd /d "%~dp0"
set LESSON=%*
if "%~1"=="" set /p LESSON=Lesson (for example fr/vocabulary/montagne_hotspots): 
python -E tools\pan_video.py %LESSON%
pause
