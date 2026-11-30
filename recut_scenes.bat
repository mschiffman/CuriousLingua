@echo off
rem Cuts a dialogue's scene recordings into its clips again, from the takes already on this computer.
rem Nothing is recorded and no ElevenLabs characters are used. The clips it replaces are kept aside. It offers to upload.
setlocal
chcp 65001 >nul
set PYTHONUTF8=1
cd /d "%~dp0"
python -E tools\scene.py --recut %*
:again
echo.
choice /c YN /n /m "Is there another project to process? (Y/N) "
if errorlevel 2 goto done
echo.
python -E tools\scene.py --recut
goto again
:done
pause
