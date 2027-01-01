@echo off
rem Startet Thingymution. Beim ersten Mal laedt uv.exe Python und die Pakete, alles bleibt in diesem Ordner.
setlocal
title Thingymution
cd /d "%~dp0"
if not exist "client.py" goto zip
if not exist "uv.exe" goto zip
set "UV_NO_CONFIG=1"
set "UV_PYTHON_INSTALL_DIR=%~dp0.python"
set "UV_PYTHON_INSTALL_REGISTRY=0"
set "UV_PYTHON_INSTALL_BIN=0"
set "UV_CACHE_DIR=%~dp0.cache"
set "UV_LINK_MODE=copy"

if not exist ".venv\fertig" goto einrichten
".venv\Scripts\python.exe" -c "import pygame" >nul 2>nul && goto start

:einrichten
echo Erster Start: Python und Pakete werden geladen, das dauert ein paar Minuten ...
echo First start: downloading Python and packages, this takes a few minutes ...
echo.
if exist ".venv" rmdir /s /q ".venv"
uv.exe venv --managed-python --python 3.13 .venv || goto kaputt
uv.exe pip install --python ".venv\Scripts\python.exe" --only-binary :all: -r requirements-fest.txt || goto kaputt
if exist ".cache" rmdir /s /q ".cache"
echo ok> ".venv\fertig"

:start
echo Das Spiel startet. Dieses Fenster bitte offen lassen. / The game is starting. Please keep this window open.
".venv\Scripts\python.exe" client.py || goto fehler
exit /b 0

:zip
echo Bitte zuerst die ganze ZIP-Datei entpacken und dann start-windows.bat im neuen Ordner starten.
echo Please unpack the whole ZIP file first, then run start-windows.bat in the new folder.
goto fehler

:kaputt
echo.
echo Das hat nicht geklappt. Besteht eine Internetverbindung? / That failed. Are you online?

:fehler
echo.
pause
exit /b 1
