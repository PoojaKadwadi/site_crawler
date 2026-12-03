@echo off
cd /d "%~dp0"
where python >nul 2>nul && (python sitecrawler.py) || (py sitecrawler.py)
pause
