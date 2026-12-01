# RoadVision AI — Production Deployment Guide

## Architecture Overview

RoadVision AI uses a split production architecture:

- **Frontend (Vercel):** React 18 + Vite 5 SPA built into `frontend/dist/` and served via Vercel with SPA rewrites ([`frontend/vercel.json`](./frontend/vercel.json) and root [`vercel.json`](./vercel.json)).
- **Backend (Render):** Dockerized FastAPI + Uvicorn + ONNX Runtime (`onnxruntime`) + OpenCV + ReportLab service ([`docker/Dockerfile`](./docker/Dockerfile)), keeping `RoadDamageDetector` loaded once in memory (`backend/models/best.onnx`, 10.5 MB YOLO11n `416x416`).
- **Database & Persistence:** Managed PostgreSQL (`DATABASE_URL`). Annotated inspection JPEG images are saved both to local disk and to PostgreSQL (`stored_files` table), and PDF reports regenerate automatically if evicted on ephemeral container restarts.

### Why the AI Backend Runs on Render Instead of Vercel

1. **4.5 MB Payload Limit:** Vercel Serverless Functions hard-cap request bodies at 4.5 MB, whereas RoadVision AI supports image and video uploads up to 100 MB.
2. **250 MB Bundle Limit:** Computer vision dependencies (`onnxruntime`, `opencv-python-headless`, `numpy`, `Pillow`, `reportlab`, `fastapi`, `sqlalchemy`, `pwdlib[argon2]`) plus model weights exceed or crowd Vercel's 250 MB unzipped limit.
3. **Ephemeral `/tmp` Filesystem:** Vercel Functions cannot persist uploaded media or generated PDFs across invocations.
4. **Execution Timeouts & Cold Starts:** Frame-by-frame video processing exceeds serverless timeouts, whereas a single-worker container keeps the ONNX session warm in memory.

---

## Environment Variables

### Frontend (Vercel Project Settings → Environment Variables)

| Variable | Required | Value / Example | Description |
| :--- | :--- | :--- | :--- |
| `VITE_API_URL` | **Yes** | `https://roadvision-ai-api.onrender.com/api` | Backend API base URL (baked into the Vite bundle at build time; trailing `/api` is added automatically if omitted). |

### Backend (Render Dashboard → Environment)

| Variable | Required | Example / Default | Description |
| :--- | :--- | :--- | :--- |
| `DATABASE_URL` | **Yes** | `postgresql://user:pass@host:5432/roadvision` | PostgreSQL connection URL (`postgres://` is automatically normalized to `postgresql://`). |
| `SECRET_KEY` | **Yes** | `<64-char random hex>` | Secret key for signing HS256 JWT tokens. Always override the development default in production. |
| `CORS_ORIGINS` | **Yes** | `https://roadvision-ai-beta.vercel.app` | Comma-separated allowed frontend origins (no trailing slash). |
| `CORS_ORIGIN_REGEX` | Optional | `^https://roadvision(-[a-z0-9-]+)*\.vercel\.app$` | Regex matching Vercel production and preview deployment URLs. |
| `MODEL_PATH` | Optional | `models/best.onnx` | Path to ONNX weights relative to `backend/`. |
| `CONFIDENCE_THRESHOLD` | Optional | `0.20` | Minimum detection confidence threshold. |
| `IOU_THRESHOLD` | Optional | `0.70` | Non-Maximum Suppression IoU threshold. |
| `MAX_UPLOAD_SIZE_MB` | Optional | `100` | Maximum upload size in MB. |
| `PROCESS_EVERY_N_FRAMES` | Optional | `3` | Frame stride for video processing. |
| `STORAGE_DIR` | Optional | `/data` | Optional root directory for `uploads/`, `results/`, `reports/` when using a persistent disk. |
| `DEMO_MODE` | Optional | `false` | Set `true` only to force empty demo mode without loading weights. |

---

## 1. Vercel Frontend Deployment

### Dashboard Setup

1. Go to [Vercel Dashboard](https://vercel.com/new) and import `bhaskibhaskar007/RoadVision-AI`.
2. Configure Project Settings:
   - **Root Directory:** `frontend`
   - **Framework Preset:** `Vite`
   - **Build Command:** `npm run build`
   - **Output Directory:** `dist`
3. Add Environment Variable for **Production** (and **Preview**):
   - `VITE_API_URL=https://roadvision-ai-api.onrender.com/api`
4. Deploy. [`frontend/vercel.json`](./frontend/vercel.json) rewrites all routes to `/index.html`.

### Vercel CLI Setup & Redeployment

```powershell
cd frontend
npx vercel link --yes --project roadvision-ai
npx vercel env add VITE_API_URL production
npx vercel --prod --yes
```

> Because Vite embeds `VITE_API_*` variables at build time, always redeploy Vercel after changing `VITE_API_URL`.

---

## 2. Render Backend Deployment

### Blueprint Deployment (`render.yaml`)

1. Push the repository to GitHub (`main` branch).
2. Open the 1-click Blueprint link or create a Blueprint in [Render Dashboard](https://dashboard.render.com/blueprints):
   `https://render.com/deploy?repo=https://github.com/bhaskibhaskar007/RoadVision-AI`
3. [`render.yaml`](./render.yaml) configures (Free tier):
   - **Web Service (`roadvision-ai-api`):** `runtime: docker`, `dockerfilePath: ./docker/Dockerfile`, `dockerContext: .`, `plan: free`, `healthCheckPath: /api/health`.
   - **Database (`roadvision-db`):** Managed PostgreSQL (`plan: free`).
4. Verify deployment health at `https://<your-render-service>.onrender.com/api/health`.

### Manual Docker Web Service Setup on Render

If deploying the web service manually instead of via Blueprint:
1. Create a **Web Service** connected to `bhaskibhaskar007/RoadVision-AI`, Language **Docker**, Dockerfile Path `./docker/Dockerfile`, Docker Context `.`, Plan **Free**, Health Check Path `/api/health`.
2. Create or link a **PostgreSQL** database and copy its **Internal Database URL** into `DATABASE_URL` on the web service.
3. Set `SECRET_KEY`, `CORS_ORIGINS=https://roadvision-ai-beta.vercel.app`, `MODEL_PATH=models/best.onnx`, and `DEMO_MODE=false`.

---

## 3. CORS & Database Configuration

### CORS Configuration

[`backend/app/main.py`](./backend/app/main.py) configures `CORSMiddleware` with:
- Exact origins from `CORS_ORIGINS` (plus `http://localhost:5173` and `http://127.0.0.1:5173` for local development).
- `allow_origin_regex` from `CORS_ORIGIN_REGEX` (defaulting to `^https://roadvision(-[a-z0-9-]+)*\.vercel\.app$` in [`backend/app/config.py`](./backend/app/config.py) so Vercel production and preview URLs work out of the box).
- `allow_credentials=True`, `allow_methods=["*"]`, `allow_headers=["*"]`.

Always omit trailing slashes in `CORS_ORIGINS` (e.g. use `https://roadvision-ai-beta.vercel.app`, not `https://roadvision-ai-beta.vercel.app/`).

### Database Configuration

- [`backend/app/config.py`](./backend/app/config.py) normalizes legacy `postgres://...` URLs to `postgresql://...` for SQLAlchemy 2.0 compatibility.
- [`backend/app/database/database.py`](./backend/app/database/database.py) sets `pool_pre_ping=True` so idle database connections recover automatically without 500 errors.
- [`backend/requirements.txt`](./backend/requirements.txt) includes `psycopg2-binary>=2.9`.
- Tables (`users`, `inspections`, `detections`, `stored_files`) are created automatically on startup via `Base.metadata.create_all(bind=engine)`.

---

## 4. Production Troubleshooting

| Symptom | Cause | Resolution |
| :--- | :--- | :--- |
| Registration/login fails with `"Unable to sign in"` or `Network Error` | `VITE_API_URL` missing on Vercel or Render Free service is waking up | Verify `VITE_API_URL` in Vercel (`npx vercel env ls`), redeploy frontend (`npx vercel --prod --yes`), and wait 30–50s if Render was asleep. |
| Browser console shows CORS error / `400 Disallowed CORS origin` | Frontend domain not matched by `CORS_ORIGINS` or `CORS_ORIGIN_REGEX` | Add the exact Vercel URL (without trailing `/`) to `CORS_ORIGINS` on Render and redeploy/restart. |
| `ModuleNotFoundError: No module named 'psycopg2'` or `postgres://` dialect error | Missing driver or old URL prefix | Ensure `psycopg2-binary` is in `backend/requirements.txt` and `config.py` normalizes `postgres://` to `postgresql://`. |
| Users or inspections disappear after Render redeploy | `DATABASE_URL` not set (falling back to local SQLite on ephemeral disk) | Set `DATABASE_URL` to a managed PostgreSQL instance (Render Postgres / Neon / Supabase). |
| PDF report returns `500` after container restart | Cached PDF file evicted from ephemeral disk | Fixed in `routes.py`: `GET /api/reports/{id}` regenerates missing PDFs and restores annotated images from PostgreSQL `stored_files`. |
| Out-of-memory crash on 512 MB Render Free tier | Multiple Uvicorn workers, PyTorch bloat, or huge camera photos | Ensure `docker/Dockerfile` runs `--workers 1`, `MODEL_PATH=models/best.onnx`, and `OMP_NUM_THREADS=1`. |
| `401 Invalid or expired session` | Stale/expired JWT or rotated `SECRET_KEY` | Frontend clears `roadvision_token` automatically and redirects to sign in; keep `SECRET_KEY` stable across deploys. |
