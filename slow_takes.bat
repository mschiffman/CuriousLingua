@echo off
rem Slow, clear takes for a slow video (slow_video.bat): one take per line, in its speaker's voice, at ElevenLabs' own slow pace.
rem They are the lesson's clips (the page plays what the video plays): upload them afterwards with 2_audio.bat.
rem It lists the takes and asks before using any ElevenLabs characters. Not record_scenes.bat: that records at the natural pace.
rem   slow_takes.bat fr/speaking/f039_getting_around --test              one take only, to hear the pace first
rem   slow_takes.bat fr/speaking/f039_getting_around                     all the lines that have no take
rem   slow_takes.bat fr/speaking/f039_getting_around --redo 3 17         new takes of lines 3 and 17
rem   slow_takes.bat fr/speaking/f039_getting_around --stretch 0.8       slower: every clip again from its raw take, pitch kept (no characters)
setlocal
chcp 65001 >nul
set PYTHONUTF8=1
cd /d "%~dp0"
set LESSON=%*
if "%~1"=="" set /p LESSON=Lesson (for example fr/speaking/f039_getting_around): 
python -E tools\slow_video.py %LESSON% --record
pause
