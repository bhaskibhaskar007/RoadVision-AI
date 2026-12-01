import importlib
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path, monkeypatch):
    db_file = tmp_path / "test_roadvision.db"
    storage_dir = tmp_path / "storage"

    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("SECRET_KEY", "test-secret-key-for-ci-only")
    monkeypatch.setenv("STORAGE_DIR", str(storage_dir))
    monkeypatch.setenv("CORS_ORIGINS", "https://roadvision-ai.vercel.app")
    monkeypatch.setenv("CORS_ORIGIN_REGEX", r"https://.*\.vercel\.app")
    monkeypatch.setenv("DEMO_MODE", "false")

    for mod in [
        "app.config",
        "app.database.database",
        "app.models.entities",
        "app.services.detector",
        "app.utils.security",
        "app.api.routes",
        "app.main",
    ]:
        sys.modules.pop(mod, None)

    main_mod = importlib.import_module("app.main")
    return TestClient(main_mod.app)


def test_full_api_flow_and_onnx_inference(client, tmp_path):
    # 1. Health endpoints
    r = client.get("/api/health")
    assert r.status_code == 200
    health = r.json()
    assert health["status"] == "ok"
    assert health["model_available"] is True
    assert health["demo_mode"] is False
    assert health["classes"] == {0: "Pothole", 1: "Crack", 2: "Manhole"} or health["classes"] == {"0": "Pothole", "1": "Crack", "2": "Manhole"}

    r_alias = client.get("/health")
    assert r_alias.status_code == 200

    # 2. CORS preflight for Vercel frontend
    cors = client.options(
        "/api/auth/login",
        headers={
            "Origin": "https://roadvision-ai-preview.vercel.app",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert cors.status_code == 200
    assert (
        cors.headers.get("access-control-allow-origin")
        == "https://roadvision-ai-preview.vercel.app"
    )

    # 3. Protected endpoint without token returns 401/403
    unauth = client.get("/api/inspections")
    assert unauth.status_code in (401, 403)

    # 4. Register user
    creds = {"email": "inspector@example.com", "password": "strongpassword123"}
    reg = client.post("/api/auth/register", json=creds)
    assert reg.status_code == 200
    assert "access_token" in reg.json()

    # Duplicate registration returns 409
    dup = client.post("/api/auth/register", json=creds)
    assert dup.status_code == 409

    # 5. Login
    login = client.post("/api/auth/login", json=creds)
    assert login.status_code == 200
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == creds["email"]

    # 6. Upload image with GPS coordinates and run real ONNX inference
    img = np.full((480, 640, 3), 120, dtype=np.uint8)
    cv2.circle(img, (320, 260), 65, (35, 35, 35), -1)
    ok, encoded = cv2.imencode(".jpg", img)
    assert ok

    upload = client.post(
        "/api/detection/image",
        headers=headers,
        files={"file": ("road_sample.jpg", encoded.tobytes(), "image/jpeg")},
        data={
            "latitude": "12.971598",
            "longitude": "77.594566",
            "location_accuracy": "15.0",
        },
    )
    assert upload.status_code == 200
    result = upload.json()
    assert result["model_available"] is True
    assert result["demo_notice"] is None
    assert result["latitude"] == pytest.approx(12.971598)
    assert result["longitude"] == pytest.approx(77.594566)
    assert result["result_url"].startswith("/api/files/results/")

    # 7. Fetch annotated result image
    media = client.get(result["result_url"])
    assert media.status_code == 200
    assert media.headers["content-type"].startswith("image/")

    # 8. Inspection history
    hist = client.get("/api/inspections", headers=headers)
    assert hist.status_code == 200
    items = hist.json()
    assert len(items) == 1
    assert items[0]["id"] == result["id"]

    # 9. Dashboard statistics
    stats = client.get("/api/dashboard/statistics", headers=headers)
    assert stats.status_code == 200
    assert stats.json()["total_inspections"] == 1

    # 10. PDF report generation & regeneration if removed from disk
    pdf = client.get(f"/api/reports/{result['id']}", headers=headers)
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content[:4] == b"%PDF"

    # Simulate ephemeral disk eviction of BOTH cached PDF and annotated image
    pdf_files = list((tmp_path / "storage" / "reports").glob("*.pdf"))
    assert len(pdf_files) == 1
    pdf_files[0].unlink()

    result_files = list((tmp_path / "storage" / "results").glob("*.jpg"))
    assert len(result_files) == 1
    result_files[0].unlink()

    media_restored = client.get(result["result_url"])
    assert media_restored.status_code == 200
    assert media_restored.headers["content-type"].startswith("image/")

    pdf_regen = client.get(f"/api/reports/{result['id']}", headers=headers)
    assert pdf_regen.status_code == 200
    assert pdf_regen.content[:4] == b"%PDF"
