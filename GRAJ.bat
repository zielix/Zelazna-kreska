@echo off
setlocal
cd /d "%~dp0"
title Zelazna Kreska

if not exist "main.py" (
  echo Najpierw rozpakuj caly plik ZIP, a potem uruchom GRAJ.bat z rozpakowanego folderu.
  goto fail
)

set "PY="
py -3 -c "import sys" >nul 2>&1 && set "PY=py -3"
if not defined PY python -c "import sys" >nul 2>&1 && set "PY=python"
if not defined PY (
  echo Nie znaleziono Pythona.
  echo Pobierz go z https://www.python.org/downloads/ i podczas instalacji
  echo zaznacz "Add python.exe to PATH". Potem uruchom GRAJ.bat jeszcze raz.
  goto fail
)

".venv\Scripts\python.exe" -c "import pygame" >nul 2>&1 && goto play
echo Pierwsze uruchomienie: przygotowuje gre, to potrwa chwile...
%PY% -m venv --clear .venv || goto fail
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt || goto fail

:play
".venv\Scripts\python.exe" main.py %* || goto fail
exit /b 0

:fail
echo.
echo Cos poszlo nie tak. Zrob zdjecie tego okna i wyslij je do Claude.
if not defined CI pause
exit /b 1
