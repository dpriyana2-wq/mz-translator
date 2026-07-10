@echo off
setlocal EnableDelayedExpansion
cd /d "%~dp0"
title Ganti OpenAI API Key
set /p "APIKEY=Masukkan API Key baru: "
if "!APIKEY!"=="" exit /b 1
set "MODEL=gpt-4.1"
if exist .env for /f "tokens=1,* delims==" %%A in (.env) do if /I "%%A"=="OPENAI_MODEL" set "MODEL=%%B"
(
 echo OPENAI_API_KEY=!APIKEY!
 echo OPENAI_MODEL=!MODEL!
 echo MAX_UPLOAD_MB=250
 echo RENDER_DPI=170
 echo WORKER_CONCURRENCY=1
 echo DATA_DIR=./data
) > .env
echo API key sudah diperbarui.
pause
