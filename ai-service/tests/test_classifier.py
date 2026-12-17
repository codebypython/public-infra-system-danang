"""Unit and HTTP tests for the AI classification service."""

from __future__ import annotations

import hashlib
import io
import random
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app import __version__
from app.classifier import COCO_HINTS, INCIDENT_CLASSES, classify
from app.config import settings
from app.main import app

EXPECTED_CLASSES = (
    "littering",
    "pothole",
    "broken_lamp",
    "vandalism",
    "flooding",
    "crowd",
    "fallen_tree",
)


@pytest.fixture(autouse=True)
def use_mock_model(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep tests independent of model weights and optional ML dependencies."""
    monkeypatch.setattr(settings, "use_real_model", False)


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


def _make_image(image_format: str = "PNG") -> bytes:
    """Generate a valid, reproducible image above the minimum upload size."""
    rng = random.Random(42)
    pixels = rng.randbytes(64 * 64 * 3)
    buffer = io.BytesIO()
    with Image.frombytes("RGB", (64, 64), pixels) as image:
        image.save(buffer, format=image_format)
    content = buffer.getvalue()
    assert len(content) >= 256
    return content


@pytest.fixture
def png_bytes() -> bytes:
    return _make_image("PNG")


def test_incident_classes() -> None:
    assert INCIDENT_CLASSES == EXPECTED_CLASSES
    assert len(INCIDENT_CLASSES) == len(set(INCIDENT_CLASSES))
    assert set(COCO_HINTS.values()).issubset(INCIDENT_CLASSES)


def test_health(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["version"] == __version__
    assert payload["model"] == "mock"
    assert payload["model_path"] == str(settings.model_path)
    assert payload["classes"] == list(EXPECTED_CLASSES)


@pytest.mark.parametrize(
    ("image_format", "filename", "mime_type"),
    [
        ("PNG", "incident.png", "image/png"),
        ("JPEG", "incident.jpg", "image/jpeg"),
    ],
)
def test_classify_valid_image(
    client: TestClient,
    image_format: str,
    filename: str,
    mime_type: str,
) -> None:
    content = _make_image(image_format)
    response = client.post(
        "/classify",
        files={"file": (filename, content, mime_type)},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["model"] == "mock-yolov8"
    assert payload["is_valid_report"] is True
    assert payload["primary_class"] in INCIDENT_CLASSES
    assert 0.0 <= payload["confidence"] <= 1.0
    assert isinstance(payload["latency_ms"], int)
    assert payload["latency_ms"] >= 0
    assert payload["exif_gps"] is None

    detections = payload["detections"]
    assert 1 <= len(detections) <= 3
    assert detections[0]["class"] == payload["primary_class"]
    assert detections[0]["confidence"] == payload["confidence"]

    for detection in detections:
        assert detection["class"] in INCIDENT_CLASSES
        assert 0.0 <= detection["confidence"] <= 1.0
        assert len(detection["bbox"]) == 4
        x1, y1, x2, y2 = detection["bbox"]
        assert x1 < x2
        assert y1 < y2


def test_classify_identical_bytes_are_deterministic(
    client: TestClient,
    png_bytes: bytes,
) -> None:
    first = client.post(
        "/classify",
        files={"file": ("first.png", png_bytes, "image/png")},
    )
    second = client.post(
        "/classify",
        files={"file": ("renamed.png", png_bytes, "image/png")},
    )

    assert first.status_code == second.status_code == 200
    first_payload = first.json()
    second_payload = second.json()
    # Request timing is not part of the deterministic classification result.
    first_payload.pop("latency_ms")
    second_payload.pop("latency_ms")
    assert first_payload == second_payload


def test_classifier_uses_sha256_seed(png_bytes: bytes) -> None:
    seed = int(hashlib.sha256(png_bytes[:4096]).hexdigest(), 16) % (10**8)
    rng = random.Random(seed)
    expected_class = rng.choice(INCIDENT_CLASSES)
    expected_confidence = round(rng.uniform(0.62, 0.94), 3)

    result = classify(png_bytes)

    assert result["primary_class"] == expected_class
    assert result["confidence"] == expected_confidence
    assert result == classify(png_bytes, "different-name.png")


@pytest.mark.parametrize("use_real_model", [False, True])
def test_classifier_rejects_empty_bytes(
    monkeypatch: pytest.MonkeyPatch,
    use_real_model: bool,
) -> None:
    monkeypatch.setattr(settings, "use_real_model", use_real_model)

    def unexpected_model_load() -> None:
        pytest.fail("Empty input must be rejected before model loading")

    monkeypatch.setattr("app.classifier._load_real_model", unexpected_model_load)

    with pytest.raises(ValueError, match="empty"):
        classify(b"", "empty.png")


@pytest.mark.parametrize(
    "mime_type",
    ["text/plain", "application/pdf", "application/octet-stream", "image/gif"],
)
def test_classify_rejects_invalid_mime(
    client: TestClient,
    png_bytes: bytes,
    mime_type: str,
) -> None:
    response = client.post(
        "/classify",
        files={"file": ("incident.png", png_bytes, mime_type)},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Image must be JPEG/PNG/WEBP"


@pytest.mark.parametrize("content", [b"", b"tiny", b"x" * 255])
def test_classify_rejects_too_small_image(
    client: TestClient,
    content: bytes,
) -> None:
    response = client.post(
        "/classify",
        files={"file": ("tiny.png", content, "image/png")},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Image too small / corrupt"


def test_classify_rejects_oversized_image(
    client: TestClient,
    png_bytes: bytes,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "max_image_bytes", len(png_bytes) - 1)
    response = client.post(
        "/classify",
        files={"file": ("large.png", png_bytes, "image/png")},
    )

    assert response.status_code == 413
    assert "too large" in response.json()["detail"].lower()


def test_classify_requires_file(client: TestClient) -> None:
    response = client.post("/classify")
    assert response.status_code == 422


def test_analyze_video_stub(client: TestClient) -> None:
    params = {
        "camera_id": "camera-001",
        "video_url": "https://example.com/video.mp4",
    }
    response = client.post("/analyze-video", params=params)

    assert response.status_code == 200
    payload = response.json()
    assert payload["camera_id"] == params["camera_id"]
    assert payload["video_url"] == params["video_url"]
    assert payload["events"] == []
    assert "note" in payload