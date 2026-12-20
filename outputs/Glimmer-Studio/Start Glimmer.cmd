@echo off
"%USERPROFILE%\.unsloth\studio\unsloth_studio\Scripts\python.exe" -I -B "%~dp0health.py" start
if errorlevel 1 pause
