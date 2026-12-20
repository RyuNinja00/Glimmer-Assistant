@echo off
"%USERPROFILE%\.unsloth\studio\unsloth_studio\Scripts\python.exe" -I -B "%~dp0bring_files.py"
if errorlevel 1 pause
