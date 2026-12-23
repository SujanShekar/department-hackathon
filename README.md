# PoshanAI — Integrated Platform (Module 1 + Module 2)

> **Disclaimer:** All individual 4/8/12-week projections, lifestyle clusters, and 3D avatar profiles in Module 2 are **estimates from synthetic data** for educational decision support only — **not medical advice**. Population survey estimates in Module 1 reflect NFHS-5 and CNNS aggregates.

## Architecture Overview
- **Next.js Frontend (`http://localhost:3000`)**:
  - **Map Explorer (`/`), AI Centre (`/ai`), Insights (`/insights`), Data Sources (`/sources`), Surveys (`/surveys`)**: Module 1 community/state/district nutrition intelligence.
  - **Community (`/community`)**: Hosts **Module 2 (Individual Nutrition Assessment, 4/8/12-Week Projections, What-If Explorer & Offline 3D AI Fitness Avatar)** as the primary workspace, alongside **Community Aggregate Surveys** in the second tab.
- **Module 1 FastAPI (`http://127.0.0.1:8000`)**: `services/poshan-ai/backend/api/main.py` (proxied via `/api/poshan/*`).
- **Module 2 FastAPI (`http://127.0.0.1:8002`)**: `src/poshanai/api/main.py` (proxied via `/api/mod2/*`, serving INDB + ICMR-NIN calculations and MLflow-registered regression/classification/clustering models).
- **Standalone Streamlit Dashboard (`http://localhost:8501`)**: Optional Python prototype UI (`src/poshanai/dashboard/app.py`).

## How to Run Everything (Windows PowerShell)

1. **Module 1 FastAPI (Terminal 1):**
   ```powershell
   Set-Location services\poshan-ai
   python -m uvicorn backend.api.main:app --host 127.0.0.1 --port 8000
   ```
2. **Module 2 FastAPI (Terminal 2):**
   ```powershell
   .\.venv\Scripts\uvicorn.exe poshanai.api.main:app --host 127.0.0.1 --port 8002
   ```
3. **Next.js Web App (Terminal 3):**
   ```powershell
   npm run dev
   ```
   Or launch all three terminals at once:
   ```powershell
   .\scripts\start-all.ps1
   ```
   Open `http://localhost:3000/community` for Module 2 inside the PoshanAI workspace.

## Verification Commands
```powershell
npm test
npm run build
.\.venv\Scripts\pytest.exe -v
```
