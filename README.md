# 🚧 RoadVision AI — Intelligent Road Infrastructure & Pothole Detection Platform

[![Live Demo](https://img.shields.io/badge/Live%20Demo-roadvision--ai.up.railway.app-0066cc?style=for-the-badge&logo=railway&logoColor=white)](https://roadvision-ai.up.railway.app)
[![YOLO](https://img.shields.io/badge/Model-Ultralytics%20YOLO-00FFFF?style=for-the-badge&logo=yolo&logoColor=black)](https://github.com/ultralytics/ultralytics)
[![OpenCV](https://img.shields.io/badge/Computer%20Vision-OpenCV-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white)](https://opencv.org/)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI%200.115-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/Frontend-React%2018%20+%20Vite-61dafb?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![Tailwind CSS](https://img.shields.io/badge/Styling-Tailwind%20CSS-38b2ac?style=for-the-badge&logo=tailwind-css&logoColor=white)](https://tailwindcss.com/)
[![License](https://img.shields.io/badge/License-MIT-green.svg?style=for-the-badge)]()

> **RoadVision AI** is a production-grade Computer Vision platform designed for municipal road safety audits, automated pothole identification, and structural damage severity scoring from live browser-camera feeds and static imagery.

---

## 🌐 Live Production Application

👉 **Live Production URL:** **[https://roadvision-ai.up.railway.app](https://roadvision-ai.up.railway.app)**  
👉 **Source Code:** **[https://github.com/bhaskibhaskar007/RoadVision-AI](https://github.com/bhaskibhaskar007/RoadVision-AI)**

---

## 🌟 Key Highlights & Innovations

1. **Real-Time Edge Inference**: Dual-mode inspection engine supporting high-resolution image uploads and continuous live browser-camera video streaming.
2. **Custom YOLO Vision Pipeline**: Integrated with Ultralytics YOLO models with dynamic non-maximum suppression (NMS), custom IOU thresholds, and confidence gating.
3. **Pixel-Relative Severity Classification**: Algorithmic assessment scoring bounding box surface area into **Low**, **Moderate**, and **Critical Risk** damage classifications.
4. **OpenCV Auto-Annotation**: Real-time bounding box rendering, label overlays, and visual highlighting of road distress points.
5. **Instant PDF Audit Reports**: Automated inspection reporting engine powered by ReportLab, embedding annotated visual evidence, risk metrics, and timestamps for municipal planning.
6. **Enterprise Security**: Cryptographic password hashing (Argon2), JWT token lifecycle, rate-limited REST endpoints, and multi-tenant user isolation.

---

## 🏛️ System Architecture

```mermaid
graph TD
    User(["User (Browser Camera / Image)"]) --> UI["React + Vite Frontend SPA"]
    UI -->|JWT Authenticated REST| API["FastAPI Gateway (/api/v1)"]
    
    subgraph Vision_Engine ["Computer Vision & AI Inference Pipeline"]
        API --> Preprocessor["Image & Frame Preprocessor (PIL / NumPy)"]
        Preprocessor --> YOLO["Ultralytics YOLO Neural Network"]
        YOLO --> PostProcessor["Non-Max Suppression & Threshold Filtering"]
        PostProcessor --> OpenCV["OpenCV Annotation & Severity Calculator"]
    end

    subgraph Data_Export_Layer ["Persistence & Reporting"]
        OpenCV --> DB[("PostgreSQL / SQLite Database")]
        OpenCV --> ReportLab["ReportLab PDF Report Generator"]
        DB --> Dashboard["Inspection History & Analytics"]
    end

    Dashboard --> UI
    ReportLab -->|Downloadable PDF Report| UI
```

---

## 🛠️ Tech Stack

| Domain | Technologies Used |
| :--- | :--- |
| **Computer Vision & ML** | Ultralytics YOLO, OpenCV, PyTorch, Pillow (PIL), NumPy |
| **Backend API** | FastAPI, Python 3.12, Uvicorn, Pydantic v2, ReportLab (PDF Engine) |
| **Database & ORM** | PostgreSQL (Production), SQLite (Development), SQLAlchemy 2.0, Alembic |
| **Frontend UI** | React 18, Vite, TypeScript, Tailwind CSS, Lucide Icons, Recharts |
| **Authentication** | JWT (JSON Web Tokens), Passlib with Argon2 hashing |
| **DevOps & Hosting** | Docker, Multi-stage Dockerfile, Railway PaaS |

---

## 🚀 Quickstart Guide (Local Setup)

### 1. Clone the Repository
```bash
git clone https://github.com/bhaskibhaskar007/RoadVision-AI.git
cd RoadVision-AI
```

### 2. Backend Setup
```powershell
cd backend
python -m venv venv

# On Windows:
venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate

pip install -r requirements.txt
Copy-Item .env.example .env

# Run database migrations
alembic upgrade head

# Start FastAPI server
uvicorn app.main:app --reload --port 8000
```
- API Health: `http://localhost:8000/health`
- Interactive Swagger Docs: `http://localhost:8000/docs`

### 3. Frontend Setup
Open a second terminal window:
```powershell
cd frontend
npm install
npm run dev
```
- Open `http://localhost:5173` in your browser.

---

## 📦 Model Training & Weights Setup

To train or plug in your custom YOLO road damage detection model:

1. Prepare your dataset in YOLO format (images and `.txt` bounding box labels).
2. Configure `training/data.yaml`:
   ```yaml
   train: ../dataset/images/train
   val: ../dataset/images/val
   nc: 4
   names: ['pothole', 'longitudinal_crack', 'transverse_crack', 'alligator_crack']
   ```
3. Run model training:
   ```bash
   yolo detect train data=training/data.yaml model=yolov8n.pt epochs=50 imgsz=640
   ```
4. Place the generated `best.pt` file inside `backend/app/weights/` and configure `YOLO_MODEL_PATH` in `backend/.env`.

---

## 📊 REST API Endpoints Overview

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/v1/auth/register` | Register a new inspector account |
| `POST` | `/api/v1/auth/login` | Authenticate and obtain JWT Bearer token |
| `POST` | `/api/v1/inspect/image` | Upload image for YOLO pothole detection & severity scoring |
| `POST` | `/api/v1/inspect/frame` | Stream live camera frame for real-time inference |
| `GET` | `/api/v1/inspections` | Retrieve paginated inspection history |
| `GET` | `/api/v1/inspections/{id}/pdf` | Generate and download formal PDF inspection audit report |

---

## 📄 License
This project is licensed under the MIT License.
