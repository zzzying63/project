@echo off
setlocal
cd /d "%~dp0"
if exist "runtime\python.exe" (
  runtime\python.exe -B -X utf8 test_core.py --model
) else (
  echo Source tests only. Offline Qwen inference requires the full Windows package.
  python -B -X utf8 test_core.py
)
set "result=%errorlevel%"
if not defined SIGNAL_TEST pause
exit /b %result%
