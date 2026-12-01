@echo off
setlocal
if exist "%~dp0.venv\Scripts\python.exe" (
  "%~dp0.venv\Scripts\python.exe" "%~dp0patch.py" %*
) else (
  py -3 "%~dp0patch.py" %*
)
exit /b %ERRORLEVEL%
