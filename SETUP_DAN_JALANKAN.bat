@echo off
setlocal EnableExtensions EnableDelayedExpansion
cd /d "%~dp0"
title Mediamaz AI Document Translator - Setup

 echo.
 echo ======================================================
 echo   MEDIAMAZ AI DOCUMENT TRANSLATOR - SETUP PERTAMA
 echo ======================================================
 echo.

where py >nul 2>nul
if %errorlevel%==0 (
  set "PY=py -3"
) else (
  where python >nul 2>nul
  if %errorlevel%==0 (
    set "PY=python"
  ) else (
    echo Python belum terpasang.
    echo Sistem akan mencoba memasang Python melalui Windows Package Manager.
    where winget >nul 2>nul
    if not %errorlevel%==0 (
      echo.
      echo GAGAL: winget tidak tersedia.
      echo Instal Python 3.12 dari python.org, centang Add Python to PATH,
      echo lalu jalankan file ini kembali.
      pause
      exit /b 1
    )
    winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
    if not %errorlevel%==0 (
      echo Instalasi Python gagal. Silakan instal Python 3.12 secara manual.
      pause
      exit /b 1
    )
    set "PY=py -3.12"
  )
)

if not exist ".venv\Scripts\python.exe" (
  echo [1/4] Membuat lingkungan aplikasi...
  %PY% -m venv .venv
  if not %errorlevel%==0 goto :error
)

 echo [2/4] Memasang komponen aplikasi...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if not %errorlevel%==0 goto :error

if not exist ".env" (
  echo.
  echo [3/4] Masukkan OpenAI API Key Anda.
  echo API key biasanya diawali sk-
  set /p "APIKEY=API Key: "
  if "!APIKEY!"=="" (
    echo API key tidak boleh kosong.
    pause
    exit /b 1
  )
  (
    echo OPENAI_API_KEY=!APIKEY!
    echo OPENAI_MODEL=gpt-4.1
    echo MAX_UPLOAD_MB=250
    echo RENDER_DPI=170
    echo WORKER_CONCURRENCY=1
    echo DATA_DIR=./data
  ) > .env
) else (
  echo [3/4] Konfigurasi .env sudah tersedia.
)

 echo [4/4] Menjalankan aplikasi...
start "" "http://127.0.0.1:8000"
".venv\Scripts\python.exe" run.py
exit /b 0

:error
 echo.
 echo Setup gagal. Salin pesan error di atas untuk diperiksa.
 pause
 exit /b 1
