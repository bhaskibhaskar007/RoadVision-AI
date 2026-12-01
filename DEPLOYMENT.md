# RoadVision AI — Production Deployment Guide

## Architecture Overview

RoadVision AI uses a split production architecture:

- **Frontend (Vercel):** React 18 + Vite 5 SPA served from `frontend/dist/` via Vercel's global CDN with SPA rewrites (`vercel.json` / `frontend/vercel.json`).
- **Backend (Render or Railway):** Dockerized FastAPI + ONNX Runtime (`onnxruntime`) + OpenCV + ReportLab service (`docker/Dockerfile`), keeping `RoadDamageDetector` loaded once in memory as a singleton (`backend/models/best.onnx`, 10.5 MB, YOLO11n `416x416` with classes `Pothole`, `Crack`, `Manhole`).
- **Database & Storage:** Managed PostgreSQL (`DATABASE_URL`). Annotated inspection images are persisted both on local disk and in PostgreSQL (`stored_files`), and PDF reports are regenerated automatically on demand if evicted on ephemeral free-tier restarts. For video persistence across restarts on paid tiers, mount a Persistent Disk at `/data` (`STORAGE_DIR=/data`).

### Why the FastAPI AI Backend Is Hosted on Render/Railway Instead of Vercel

1. **4.5 MB Payload Limit:** Vercel Serverless Functions cap incoming request bodies at 4.5 MB, whereas RoadVision AI accepts road images and videos up to 100 MB.
2. **250 MB Bundle Limit:** Python computer-vision dependencies (`onnxruntime`, `opencv-python-headless`, `numpy`, `Pillow`, `reportlab`, `fastapi`, `sqlalchemy`, `argon2`) plus model weights (`best.onnx` and `best.pt`) approach or exceed Vercel's 250 MB unzipped function limit.
3. **Ephemeral Filesystem:** Vercel Functions only allow writes to `/tmp` (non-persistent across cold starts), breaking stored uploads, annotated result images, and cached PDFs.
4. **Execution Timeouts & Cold Starts:** Frame-by-frame video inference exceeds serverless timeouts, whereas a container service keeps the ONNX session warm in memory across requests.

---

## Environment Variables

### Frontend (Vercel Project Settings → Environment Variables)

| Variable | Required | Example | Description |
| :--- | :--- | :--- | :--- |
| `VITE_API_URL` | **Yes** | `https://roadvision-ai-api.onrender.com/api` | Backend API base URL (trailing `/api` is normalized automatically if omitted). |

### Backend (Render / Railway Environment Variables)

| Variable | Required | Example / Default | Description |
| :--- | :--- | :--- | :--- |
| `DATABASE_URL` | **Yes** | `postgresql://user:pass@host:5432/roadvision` | PostgreSQL connection string (`postgres://` is normalized to `postgresql://`). |
| `SECRET_KEY` | **Yes** | `<64-char random hex>` | Secret key for signing HS256 JWT tokens. Never use the dev default in production. |
| `CORS_ORIGINS` | **Yes** | `https://roadvision-ai.vercel.app` | Comma-separated list of allowed frontend origins (no trailing slash). |
| `CORS_ORIGIN_REGEX` | Optional | `https://.*\.vercel\.app` | Regex for Vercel preview deployment URLs. |
| `STORAGE_DIR` | Recommended | `/data` | Root directory for `uploads/`, `results/`, and `reports/` (mount a persistent disk here). |
| `MODEL_PATH` | Optional | `models/best.onnx` | Path to YOLO ONNX model relative to `backend/`. |
| `CONFIDENCE_THRESHOLD` | Optional | `0.20` | Minimum detection confidence threshold. |
| `IOU_THRESHOLD` | Optional | `0.70` | Non-Maximum Suppression IoU threshold. |
| `MAX_UPLOAD_SIZE_MB` | Optional | `100` | Max upload size in MB. |
| `PROCESS_EVERY_N_FRAMES` | Optional | `3` | Frame stride for video detection. |
| `DEMO_MODE` | Optional | `false` | Set `true` only to force empty demo mode without loading weights. |

---

## 1. Deploy Backend (Render or Railway)

### Option A: Render (Blueprint via `render.yaml`)

1. Push the repository to GitHub.
2. In Render Dashboard, select **New → Blueprint** and connect your `RoadVision-AI` repository.
3. Render reads [`render.yaml`](./render.yaml) to provision (Free tier, `$0/mo`):
   - PostgreSQL database (`roadvision-db`, `plan: free`)
   - Docker web service (`roadvision-ai-api`, `plan: free`) with `healthCheckPath: /api/health` and `CORS_ORIGINS` pre-configured for Vercel.
4. Once deployed, verify `GET https://<your-render-service>.onrender.com/api/health`, then set `VITE_API_URL=https://<your-render-service>.onrender.com/api` in Vercel and redeploy the frontend.

### Option B: Railway (Docker via `railway.json`)

1. Create a new Railway project from your GitHub repository.
2. Add a **PostgreSQL** database service in the same project.
3. Configure the backend service (uses [`railway.json`](./railway.json) and [`docker/Dockerfile`](./docker/Dockerfile)):
   - Add a **Volume** mounted at `/data`.
   - Set environment variables: `DATABASE_URL=${{Postgres.DATABASE_URL}}`, `SECRET_KEY`, `STORAGE_DIR=/data`, `CORS_ORIGINS=https://your-app.vercel.app`, `CORS_ORIGIN_REGEX=https://.*\.vercel\.app`, `MODEL_PATH=models/best.onnx`, `DEMO_MODE=false`.
4. Generate a public domain for the backend service and verify `GET https://<your-backend-domain>/api/health`.

---

## 2. Deploy Frontend (Vercel)

1. In Vercel Dashboard, click **Add New → Project** and import the `RoadVision-AI` repository.
2. Configure Build & Output settings:
   - **Root Directory:** `frontend`
   - **Framework Preset:** `Vite`
   - **Build Command:** `npm run build`
   - **Output Directory:** `dist`
3. Add Environment Variable:
   - `VITE_API_URL=https://<your-backend-domain>/api`
4. Deploy. [`frontend/vercel.json`](./frontend/vercel.json) (and root [`vercel.json`](./vercel.json)) configures SPA rewrites to `/index.html`.
5. Copy the resulting `https://<your-app>.vercel.app` URL into the backend's `CORS_ORIGINS` environment variable and redeploy/restart the backend if needed.

---

## Future Redeployment

- **Frontend:** Push to `main` on GitHub (auto-deploys on Vercel) or run `npx vercel --prod` from `frontend/`.
- **Backend:** Push to `main` on GitHub (auto-deploys on Render/Railway). Note: Vite bakes `VITE_API_URL` at build time, so redeploy the Vercel frontend if you ever change the backend domain.
