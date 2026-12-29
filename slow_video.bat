@echo off
rem A long, slow, wide (16:9) video of a speaking lesson written for it: each scene's picture, its title, then its lines,
rem with a pause after every line. Written whole into G:\My Drive\_VIDEO\<course>-<slug>\ with its French and English
rem subtitle files and the chapter times. Uses no ElevenLabs characters. The takes: slow_takes.bat.
rem   slow_video.bat fr/speaking/f039_getting_around                     the video
rem   With no pictures in the folder yet it makes no video: it writes the sound (.mp3) and the subtitle files, to hear the pace.
rem   slow_video.bat fr/speaking/f039_getting_around --pause 2           seconds of silence after each line (1.8 if not said)
rem   slow_video.bat fr/speaking/f039_getting_around --per-second 0.2    more silence for each second a line lasts (0)
rem   slow_video.bat fr/speaking/f039_getting_around --beat 0.8          more silence before a scene's last line (0.6)
setlocal
chcp 65001 >nul
set PYTHONUTF8=1
cd /d "%~dp0"
set LESSON=%*
if "%~1"=="" set /p LESSON=Lesson (for example fr/speaking/f039_getting_around): 
python -E tools\slow_video.py %LESSON%
pause
