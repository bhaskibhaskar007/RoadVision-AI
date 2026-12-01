# RoadVision AI — Intelligent Road Damage & Pothole Detection Platform

[![Live Frontend](https://img.shields.io/badge/Frontend-Vercel-000000?style=for-the-badge&logo=vercel&logoColor=white)](https://roadvision-ai-beta.vercel.app/)
[![Backend API](https://img.shields.io/badge/Backend-Render%20FastAPI-46E3B7?style=for-the-badge&logo=render&logoColor=black)](https://roadvision-ai-api.onrender.com/api/health)
[![ONNX Runtime](https://img.shields.io/badge/Inference-ONNX%20Runtime-005CED?style=for-the-badge&logo=onnx&logoColor=white)](https://onnxruntime.ai/)
[![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/UI-React%2018%20%2B%20Vite-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![License](https://img.shields.io/badge/License-MIT-green.svg?style=for-the-badge)]()

**RoadVision AI** is a full-stack computer vision inspection platform for detecting road surface damage (potholes, cracks, and manholes), capturing GPS inspection coordinates, scoring severity, storing inspection history, and generating downloadable PDF audit reports.

---

## Live Links & Repository

- **Live Web Application (Vercel):** [https://roadvision-ai-beta.vercel.app/](https://roadvision-ai-beta.vercel.app/)
- **Live Backend API (Render):** [https://roadvision-ai-api.onrender.com/api/health](https://roadvision-ai-api.onrender.com/api/health)
- **Interactive API Docs (Swagger):** [https://roadvision-ai-api.onrender.com/docs](https://roadvision-ai-api.onrender.com/docs)
- **GitHub Repository:** [https://github.com/bhaskibhaskar007/RoadVision-AI](https://github.com/bhaskibhaskar007/RoadVision-AI)

> **Note on Render Free Tier:** The backend runs on Render's Free tier and spins down after ~15 minutes of inactivity. The first request after an idle period may take 30–50 seconds while the container wakes up.

---

## Project Overview & Objectives

Municipal road audits often rely on manual photo logs without standardized severity scoring, geotagging, or structured reporting. RoadVision AI streamlines this workflow by:

1. Accepting **road images**, **uploaded videos**, and **live browser camera captures** from desktop or mobile devices.
2. Running **YOLO11n ONNX inference** on a Python/FastAPI backend without requiring heavy PyTorch runtime dependencies in production.
3. Annotating detected road defects with bounding boxes, confidence scores, and severity ratings (**Low**, **Medium**, **High**).
4. Attaching browser **GPS coordinates** (`latitude`, `longitude`, `location_accuracy`), reverse-geocoded place names, and interactive **Leaflet / OpenStreetMap** previews.
5. Exporting **ReportLab PDF inspection reports** containing inspection metadata, GPS coordinates, a Google Maps link, detection details, and the annotated image.

---

## Key Features

- **Image, Video & Live Camera Inspection:**
  - Image upload (`JPG`, `JPEG`, `PNG`, `WEBP`, up to 100 MB) via `POST /api/detection/image`.
  - Video upload (`MP4`, `AVI`, `MOV`, `MKV`, configurable frame stride via `PROCESS_EVERY_N_FRAMES`) via `POST /api/detection/video`.
  - Live browser camera frame capture (`navigator.mediaDevices.getUserMedia`) via `POST /api/detection/live`.
- **Real YOLO ONNX Inference & Transparent Demo Mode:**
  - Uses `onnxruntime` CPU inference with `backend/models/best.onnx` (and preserves transparent demo mode returning empty detections + `demo_notice` if model weights are missing or `DEMO_MODE=true`).
- **Severity Scoring & OpenCV Annotation:**
  - Combines relative bounding-box pixel area, detection confidence, and defect type weight (`backend/app/services/severity.py`) into `Low`, `Medium`, or `High` severity labels, rendered directly onto output media with OpenCV.
- **GPS Location Capture & Interactive Map:**
  - Captures browser Geolocation (`latitude`, `longitude`, `location_accuracy`), resolves addresses via OpenStreetMap Nominatim reverse geocoding, and displays markers via `react-leaflet`.
- **Dashboard Analytics & Inspection History:**
  - Summarizes total inspections, total detections, potholes, cracks, high-severity counts, average confidence, and damage distribution charts (`recharts`).
- **PDF Audit Reports:**
  - Lazily generates and caches PDF reports (`reportlab`), with automatic regeneration if evicted from ephemeral storage and DB-backed annotated image persistence (`stored_files`).
- **User Authentication:**
  - Email/password registration and login with Argon2 password hashing (`pwdlib[argon2]`), HS256 JWT bearer tokens (`PyJWT`), and per-user inspection isolation.

---

## Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 18, Vite 5, Axios, Recharts, Leaflet & `react-leaflet`, Lucide React, CSS3 |
| **Backend API** | Python 3.11+, FastAPI, Uvicorn, Pydantic v2 (`pydantic-settings`), ReportLab |
| **AI & Computer Vision** | ONNX Runtime (`onnxruntime`), Ultralytics YOLO11n (`best.onnx` / `best.pt`), OpenCV (`opencv-python-headless`), NumPy, Pillow |
| **Database & ORM** | SQLAlchemy 2.0, PostgreSQL (`psycopg2-binary` in production), SQLite (local development) |
| **Auth & Security** | PyJWT (HS256), `pwdlib[argon2]`, Email validation (`email-validator`), CORS middleware |
| **Hosting & DevOps** | Vercel (Frontend SPA), Render (Dockerized FastAPI Backend + PostgreSQL), Docker |

---

## System Architecture

### Frontend & Backend Architecture

```mermaid
graph TD
    User(["User Browser (Desktop / Mobile)"]) --> UI["React 18 + Vite SPA (Vercel)"]
    UI -->|JWT Bearer REST API + CORS| API["FastAPI + Uvicorn (Render Docker)"]

    subgraph Vision_Pipeline ["ONNX Inference & CV Pipeline"]
        API --> Decode["OpenCV Decode + Letterbox (416x416)"]
        Decode --> ONNX["ONNX Runtime Singleton (best.onnx)"]
        ONNX --> Post["Vectorized Confidence Filter + Class-Aware NMS"]
        Post --> Annotate["Severity Scoring + OpenCV Bounding Boxes"]
    end

    subgraph Persistence ["Database & Artifacts"]
        Annotate --> DB[("PostgreSQL / SQLite\nusers, inspections, detections, stored_files")]
        Annotate --> PDF["ReportLab PDF Generator"]
    end

    DB --> UI
    PDF -->|GET /api/reports/:id| UI
```

### Repository Structure

```text
RoadVision-AI/
├── backend/
│   ├── app/
│   │   ├── api/routes.py               # Auth, detection, history, stats, file & PDF routes
│   │   ├── database/database.py        # SQLAlchemy engine & session dependency
│   │   ├── models/entities.py          # User, Inspection, Detection, StoredFile ORM models
│   │   ├── schemas/common.py           # Pydantic request/response schemas
│   │   ├── services/
│   │   │   ├── detector.py             # Singleton RoadDamageDetector (ONNX Runtime)
│   │   │   ├── severity.py             # Pixel-area + confidence + type severity scoring
│   │   │   └── report_generator.py     # ReportLab PDF audit generator
│   │   ├── utils/security.py           # Argon2 hashing & HS256 JWT helpers
│   │   ├── config.py                   # Pydantic settings & storage/CORS configuration
│   │   └── main.py                     # FastAPI app, static mounts, CORS, /health
│   ├── models/
│   │   ├── best.onnx                   # Production YOLO11n ONNX model (10.5 MB)
│   │   └── best.pt                     # Trained PyTorch checkpoint (5.45 MB)
│   ├── tests/
│   │   ├── test_severity.py            # Severity calculation unit test
│   │   └── test_api_e2e.py             # End-to-end API + ONNX + PDF + CORS test
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── services/api.js             # Axios client, VITE_API_URL normalization, error & media helpers
│   │   ├── main.jsx                    # React app (Auth, Dashboard, Upload, Video, Live, History, Reports, Result)
│   │   └── style.css                   # Responsive dark theme styles
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   ├── vercel.json                     # Vercel SPA rewrite configuration
│   └── .env.example
├── training/
│   ├── data.yaml                       # Training dataset config
│   ├── train.py                        # Ultralytics YOLO training script
│   ├── validate.py                     # Validation runner
│   └── export.py                       # ONNX export script
├── docker/Dockerfile                   # Production Python 3.11-slim backend image
├── docs/                               # Architecture, API, training notes & screenshots
├── render.yaml                         # Render Free blueprint (web + Postgres)
├── railway.json                        # Alternative Railway Docker config
├── vercel.json                         # Root Vercel fallback config
└── DEPLOYMENT.md                       # Full Vercel + Render deployment & troubleshooting guide
```

---

## AI/ML Model Details

- **Model Architecture:** Ultralytics **YOLO11n** object detector exported to **ONNX** (`backend/models/best.onnx`, ~10.5 MB; corresponding PyTorch weights at `backend/models/best.pt`, ~5.45 MB).
- **Input Tensor:** `[1, 3, 416, 416]` (`RGB`, float32 normalized to `[0, 1]`, aspect-ratio-preserving letterbox padding with `(114, 114, 114)`).
- **Output Tensor:** `[1, 7, 3549]` (`4` box coordinates + `3` class probabilities).
- **Detection Classes (from `best.onnx` metadata):**
  - `0`: `Pothole`
  - `1`: `Crack`
  - `2`: `Manhole`
- **Default Inference Thresholds (`backend/app/config.py`):**
  - `CONFIDENCE_THRESHOLD=0.20`
  - `IOU_THRESHOLD=0.70` (class-aware `cv2.dnn.NMSBoxes`)
- **Memory Optimization:**
  - Production uses `onnxruntime` CPU execution instead of PyTorch/Ultralytics, keeping measured local RSS at **~134 MB** on startup and **~147 MB** after 12 MP inference so it fits within Render Free's 512 MB RAM limit.
  - Oversized uploaded photos (`>1600px` max dimension) are downscaled via `cv2.INTER_AREA` before annotation, and video uploads stream to disk in 1 MB chunks.

### Dataset Preparation, Training & Export Workflow

1. Prepare a YOLO-format dataset under `dataset/images/{train,val,test}` and `dataset/labels/{train,val,test}` matching `training/data.yaml` (see `docs/training.md`).
2. Install Ultralytics in a training environment and train:
   ```bash
   python training/train.py --model yolo11n.pt --epochs 80 --batch 4 --imgsz 640 --device cpu
   ```
3. Validate the trained checkpoint:
   ```bash
   python training/validate.py
   ```
4. Export to ONNX for lightweight production serving:
   ```bash
   python training/export.py
   ```
   Copy the exported `.onnx` model to `backend/models/best.onnx` (or configure `MODEL_PATH`).

### Inference Workflow

1. Client sends an authenticated image or camera frame (`POST /api/detection/image` or `/api/detection/live`).
2. FastAPI decodes the image with OpenCV, caps dimensions above `1600px` if needed, and calls the module-level singleton `RoadDamageDetector.infer()`.
3. `_preprocess()` applies `416x416` letterboxing, BGR→RGB conversion, and normalization.
4. `ort.InferenceSession.run()` executes ONNX inference; `_process_output()` performs vectorized confidence thresholding (`>= 0.20`), coordinate un-letterboxing, and class-aware NMS (`IoU 0.70`).
5. `calculate_severity()` scores each detection (`Low`, `Medium`, `High`), `draw_detections()` renders bounding boxes, and results are saved to the database (`inspections`, `detections`, and `stored_files`).

---

## Authentication, Security & GPS Inspection

- **Password Hashing:** Passwords (8–128 characters, validated via Pydantic) are hashed with **Argon2** using `pwdlib.PasswordHash.recommended()`.
- **JWT Tokens:** `POST /api/auth/register` and `POST /api/auth/login` return HS256-signed JWTs (`12`-hour expiration) verified on protected routes via `HTTPBearer`.
- **User Isolation:** Inspections, dashboard statistics, deletions, and PDF reports are scoped to `user.id`.
- **Frontend Session Handling:** Tokens are stored in `localStorage` (`roadvision_token`), attached via an Axios request interceptor, and automatically cleared on `401` responses from protected endpoints.
- **GPS Inspection:** In `UploadPage`, users can capture coordinates via `navigator.geolocation.getCurrentPosition` (with graceful fallback if GPS is unavailable or denied). Coordinates (`latitude`, `longitude`, `location_accuracy`) are stored on the `Inspection` record, displayed via `react-leaflet` + OpenStreetMap + Nominatim reverse geocoding, and embedded with a Google Maps link in the generated PDF report.

---

## Local Installation & Setup

### Prerequisites

- Python 3.11+
- Node.js 20+ and npm

### 1. Clone the Repository

```bash
git clone https://github.com/bhaskibhaskar007/RoadVision-AI.git
cd RoadVision-AI
```

### 2. Backend Setup

```bash
cd backend
python -m venv .venv

# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# Linux / macOS:
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env    # On Windows PowerShell: Copy-Item .env.example .env
uvicorn app.main:app --reload --port 8000
```

- Health check: `http://localhost:8000/api/health` (and `/health`)
- Swagger docs: `http://localhost:8000/docs`

### 3. Frontend Setup

In a second terminal:

```bash
cd frontend
npm ci
cp .env.example .env.local   # On Windows PowerShell: Copy-Item .env.example .env.local
npm run dev
```

- Open `http://localhost:5173` in your browser.

### 4. Run Tests & Production Build

```bash
# Backend tests
cd backend
python -m pytest -v

# Frontend production build
cd ../frontend
npm run build
```

---

## Environment Variables

### Frontend (`frontend/.env.local` / Vercel)

| Variable | Description | Example |
| :--- | :--- | :--- |
| `VITE_API_URL` | Backend API base URL (ending in `/api` or root host) | `https://roadvision-ai-api.onrender.com/api` |

### Backend (`backend/.env` / Render)

| Variable | Default | Description |
| :--- | :--- | :--- |
| `DATABASE_URL` | `sqlite:///./roadvision.db` | PostgreSQL or SQLite SQLAlchemy URL (`postgres://` normalized to `postgresql://`) |
| `SECRET_KEY` | `dev-only-change-me` | Strong random secret key for HS256 JWT signing |
| `MODEL_PATH` | `models/best.onnx` | Path to ONNX weights relative to `backend/` |
| `CONFIDENCE_THRESHOLD` | `0.20` | Minimum detection confidence |
| `IOU_THRESHOLD` | `0.70` | NMS IoU threshold |
| `MAX_UPLOAD_SIZE_MB` | `100` | Maximum upload size in MB |
| `PROCESS_EVERY_N_FRAMES` | `3` | Video frame stride |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated allowed browser origins |
| `CORS_ORIGIN_REGEX` | `^https://roadvision(-[a-z0-9-]+)*\.vercel\.app$` | Regex for Vercel production/preview origins |
| `STORAGE_DIR` | *(empty → `backend/`)* | Optional persistent disk root for `uploads/`, `results/`, `reports/` |
| `DEMO_MODE` | `false` | Force empty demo mode without loading weights |

---

## REST API Endpoints

All protected endpoints require `Authorization: Bearer <token>`.

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/health` (and `/health`) | Public | Service status, `model_available`, `demo_mode`, and loaded `classes` |
| `POST` | `/api/auth/register` | Public | Register user account and return JWT token |
| `POST` | `/api/auth/login` | Public | Authenticate user and return JWT token |
| `GET` | `/api/auth/me` | Bearer | Return authenticated user `id` and `email` |
| `POST` | `/api/detection/image` | Bearer | Upload image + optional GPS coordinates; run ONNX inference & store result |
| `POST` | `/api/detection/live` | Bearer | Analyze captured live camera frame + optional GPS |
| `POST` | `/api/detection/video` | Bearer | Stream video upload and process every Nth frame |
| `GET` | `/api/inspections` | Bearer | List user's inspection history (`skip`, `limit`) |
| `GET` | `/api/inspections/{id}` | Bearer | Get single inspection details & detections |
| `DELETE` | `/api/inspections/{id}` | Bearer | Delete an inspection record |
| `GET` | `/api/dashboard/statistics` | Bearer | Aggregate inspection counts, defect types, severities, and avg confidence |
| `GET` | `/api/reports/{id}` | Bearer | Download (and lazily generate/regenerate) PDF inspection report |
| `GET` | `/api/files/results/{name}` | Public | Serve annotated detection media (with DB fallback via `stored_files`) |

---

## Deployment Architecture (Vercel + Render)

- **Vercel (Frontend):** Root directory `frontend`, build command `npm run build`, output directory `dist`, SPA rewrites configured via [`frontend/vercel.json`](frontend/vercel.json), and `VITE_API_URL` pointing to Render.
- **Render (Backend):** Docker deployment from [`docker/Dockerfile`](docker/Dockerfile) defined in [`render.yaml`](render.yaml) on Render Free tier (`plan: free`) paired with PostgreSQL.

See [DEPLOYMENT.md](DEPLOYMENT.md) for complete setup, CORS, database, and troubleshooting instructions.

---

## Screenshots

| Dashboard & Overview | Image Detection & Results |
| :---: | :---: |
| ![Dashboard](docs/screenshots/dashboard1.png.png) | ![Detection Result](docs/screenshots/dashboard2.png.png) |
| **GPS Location & Map** | **Inspection History & Reports** |
| ![GPS Map](docs/screenshots/dashboard3.png.png) | ![History & Reports](docs/screenshots/dashboard4.png.png) |

---

## Future Enhancements

- Object storage integration (e.g., S3 / Cloudflare R2) for large annotated video persistence on stateless containers.
- Multi-class dataset expansion and retraining to cover additional crack subtypes and road markings.
- Batch inspection upload and municipal GIS (GeoJSON / CSV) export.
- Dedicated Alembic migration pipeline for zero-downtime schema evolution.

---

## Author & Contributions

**Author:** Bhaskar ([GitHub: @bhaskibhaskar007](https://github.com/bhaskibhaskar007))

Contributions, issues, and pull requests are welcome:
1. Fork the repository.
2. Create a feature branch (`git checkout -b feature/your-feature`).
3. Run backend tests (`python -m pytest -v`) and frontend build (`npm run build`).
4. Open a Pull Request describing your changes.

---

## License

This project is licensed under the MIT License.
