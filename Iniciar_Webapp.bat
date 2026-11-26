@echo off
setlocal
set "APP_DIR=%~dp0webapp"
if not exist "%APP_DIR%\server.py" set "APP_DIR=%~dp0"

echo Iniciando Dablaan's War Box en http://127.0.0.1:8000 ...
start "Dablaan's War Box Backend" /MIN "%APP_DIR%\.venv\Scripts\python.exe" "%APP_DIR%\server.py"

timeout /t 2 /nobreak >nul

set "EDGE_EXE=%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"
if not exist "%EDGE_EXE%" set "EDGE_EXE=%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"
set "CHROME_EXE=%ProgramFiles%\Google\Chrome\Application\chrome.exe"

if exist "%CHROME_EXE%" (
    start "" "%CHROME_EXE%" --app=http://127.0.0.1:8000
) else if exist "%EDGE_EXE%" (
    start "" "%EDGE_EXE%" --app=http://127.0.0.1:8000
) else (
    start "" http://127.0.0.1:8000
)
