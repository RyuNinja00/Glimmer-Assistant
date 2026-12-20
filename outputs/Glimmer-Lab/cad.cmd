@echo off
setlocal
"%~dp0..\..\work\cad-env\Scripts\python.exe" -I "%~dp0cad.py" %*
exit /b %ERRORLEVEL%
