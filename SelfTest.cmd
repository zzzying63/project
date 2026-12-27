@echo off
cd /d "%~dp0"
if exist "runtime\python.exe" (
  runtime\python.exe -B -X utf8 test_core.py --model
) else (
  python -B -X utf8 test_core.py
)
if not defined SIGNAL_TEST pause
