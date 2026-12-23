# Start the integrated PoshanAI platform (Module 1 + Module 2 + Next.js)
$root = Split-Path -Parent $PSScriptRoot

Write-Host "Starting Module 1 API on http://127.0.0.1:8000 ..."
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\services\poshan-ai'; python -m uvicorn backend.api.main:app --host 127.0.0.1 --port 8000"

Write-Host "Starting Module 2 API on http://127.0.0.1:8002 ..."
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root'; .\.venv\Scripts\uvicorn.exe poshanai.api.main:app --host 127.0.0.1 --port 8002"

Write-Host "Starting Next.js Web App on http://localhost:3000 ..."
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root'; npm run dev"
