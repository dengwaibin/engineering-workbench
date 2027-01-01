@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PY=python
where python >nul 2>nul || set PY=py -3
if exist "%~dp0.venv\Scripts\python.exe" set PY=%~dp0.venv\Scripts\python.exe
if "%ENG_PORT%"=="" set ENG_PORT=18766
if not exist "%~dp0web\index.html" %PY% -X utf8 "%~dp0build_desktop_html.py"
start "EngineeringWorkbench" /B %PY% -X utf8 "%~dp0server.py" %ENG_PORT%
timeout /t 2 /nobreak >nul
start "" "http://127.0.0.1:%ENG_PORT%/"
