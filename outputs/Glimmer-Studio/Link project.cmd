@echo off
"%USERPROFILE%\.unsloth\studio\unsloth_studio\Scripts\python.exe" -I -B "%~dp0link_project.py"
if errorlevel 1 pause
