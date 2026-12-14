@echo off
cd /d "%~dp0"
runtime\python.exe -B -X utf8 app.py
if errorlevel 1 pause
