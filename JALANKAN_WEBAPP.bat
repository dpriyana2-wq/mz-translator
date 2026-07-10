@echo off
setlocal
cd /d "%~dp0"
title Mediamaz AI Document Translator
if not exist ".venv\Scripts\python.exe" (
  echo Aplikasi belum disiapkan. Jalankan SETUP_DAN_JALANKAN.bat terlebih dahulu.
  pause
  exit /b 1
)
if not exist ".env" (
  echo API key belum disimpan. Jalankan SETUP_DAN_JALANKAN.bat terlebih dahulu.
  pause
  exit /b 1
)
start "" "http://127.0.0.1:8000"
".venv\Scripts\python.exe" run.py
pause
