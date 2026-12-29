@echo off
rem Windows: double-click after 15:00 Vietnam time. Reads holdings.csv next to this file. Places no orders.
cd /d "%~dp0..\..\.."
python src\limitup_daily.py
pause
