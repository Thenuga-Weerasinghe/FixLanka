@echo off
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel% equ 0 (
    py -3 start_fixlanka.py
) else (
    python start_fixlanka.py
)
if errorlevel 1 pause
