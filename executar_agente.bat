@echo off

cd /d "%~dp0"

".venv\Scripts\python.exe" automacao.py

exit /b %errorlevel%

