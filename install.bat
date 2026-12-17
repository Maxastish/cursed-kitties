@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

set "RUNPY="
if exist "runtime\python.exe" set "RUNPY=runtime\python.exe"

if not defined RUNPY if exist "runtime.zip" (
    echo Первый запуск: распаковка встроенного Python...
    if not exist "runtime" mkdir "runtime"
    tar -xf "runtime.zip" -C "runtime" 2>nul
    if not exist "runtime\python.exe" powershell -NoProfile -Command "Expand-Archive -Force -LiteralPath 'runtime.zip' -DestinationPath 'runtime'"
    if exist "runtime\python.exe" set "RUNPY=runtime\python.exe"
)

if not defined RUNPY (
    set "PY="
    where py >nul 2>nul && set "PY=py -3"
    if not defined PY where python >nul 2>nul && set "PY=python"
)
if not defined RUNPY if not defined PY (
    echo Не найден встроенный Python. Скачайте архив мода со страницы Releases
    echo или установите Python 3.10+ с python.org с отметкой "Add python.exe to PATH".
    pause
    exit /b 1
)
if not defined RUNPY (
    if not exist ".venv\Scripts\python.exe" %PY% -m venv .venv
    ".venv\Scripts\python.exe" -m pip install -q -r requirements.txt
    set "RUNPY=.venv\Scripts\python.exe"
)

"%RUNPY%" catmod.py
pause
