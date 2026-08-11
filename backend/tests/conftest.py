from collections.abc import Iterator
from pathlib import Path

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    settings = Settings(data_dir=tmp_path, allowed_origins="http://test")
    with TestClient(create_app(settings)) as test_client:
        yield test_client


@pytest.fixture
def png_bytes() -> bytes:
    image = np.zeros((80, 120, 3), dtype=np.uint8)
    image[:, :] = (30, 90, 180)
    success, encoded = cv2.imencode(".png", image)
    assert success
    return encoded.tobytes()
