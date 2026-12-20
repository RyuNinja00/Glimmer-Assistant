@echo off
setlocal
set "PYTHONUTF8=1"
set "NODE_OPTIONS="
"%USERPROFILE%\.unsloth\studio\unsloth_studio\Scripts\python.exe" "%~dp0session.py" %*
exit /b %ERRORLEVEL%
