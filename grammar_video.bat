@echo off
rem Reel files for the grammar chapters: joins each scene's recorded clips and writes its captions and script
rem into G:\My Drive\_VIDEO\<course>-<slug>\, ready for make_video.bat. Uses no ElevenLabs characters,
rem but for a chapter's opening question ("video_hook"): it asks before recording that one take. --redo-hook for a new take.
rem It lists the chapters and asks which ones: Enter = those with no video yet, or numbers such as 12 14, or all.
setlocal
chcp 65001 >nul
set PYTHONUTF8=1
cd /d "%~dp0"
python -E tools\chapter_video.py %*
pause
