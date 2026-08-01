@echo off
title Companion

echo Starting Companion Backend...

start "Companion Backend" cmd /k "cd /d D:\Projects\Companion\backend && uv run uvicorn app.main:app --reload --port 8000"


timeout /t 3 /nobreak > nul


echo Starting Companion Desktop...

start "Companion Desktop" cmd /k "cd /d D:\Projects\Companion\desktop && npm run dev"


exit