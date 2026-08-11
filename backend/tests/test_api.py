from fastapi.testclient import TestClient


def upload(client: TestClient, payload: bytes) -> dict[str, object]:
    response = client.post("/api/images", files={"file": ("sample.png", payload, "image/png")})
    assert response.status_code == 201
    return response.json()


def test_health_and_empty_collection(client: TestClient) -> None:
    assert client.get("/api/health").json() == {"status": "ok"}
    assert client.get("/api/images").json() == []


def test_upload_read_content_and_delete(client: TestClient, png_bytes: bytes) -> None:
    image = upload(client, png_bytes)
    assert image["width"] == 120
    assert image["height"] == 80
    image_id = image["id"]

    detail = client.get(f"/api/images/{image_id}")
    assert detail.status_code == 200
    assert detail.json()["annotations"] == []
    assert client.get(f"/api/images/{image_id}/content").content == png_bytes
    assert client.delete(f"/api/images/{image_id}").status_code == 204
    assert client.get(f"/api/images/{image_id}").status_code == 404


def test_upload_rejects_invalid_file_and_media_type(client: TestClient) -> None:
    invalid = client.post("/api/images", files={"file": ("bad.png", b"not an image", "image/png")})
    assert invalid.status_code == 422
    text = client.post("/api/images", files={"file": ("note.txt", b"hello", "text/plain")})
    assert text.status_code == 415


def test_create_box_polygon_and_exports(client: TestClient, png_bytes: bytes) -> None:
    image_id = upload(client, png_bytes)["id"]
    box = client.post(
        "/api/annotations",
        json={
            "image_id": image_id,
            "label": "vehicle",
            "type": "box",
            "box": {"x": 10, "y": 12, "width": 40, "height": 30},
        },
    )
    assert box.status_code == 201
    polygon = client.post(
        "/api/annotations",
        json={
            "image_id": image_id,
            "label": "road",
            "type": "polygon",
            "points": [{"x": 0, "y": 70}, {"x": 120, "y": 70}, {"x": 60, "y": 40}],
        },
    )
    assert polygon.status_code == 201
    assert client.get(f"/api/images/{image_id}").json()["annotation_count"] == 2

    coco = client.get("/api/export/coco").json()
    assert {category["name"] for category in coco["categories"]} == {"road", "vehicle"}
    assert len(coco["annotations"]) == 2
    assert coco["annotations"][1]["segmentation"]
    native = client.get("/api/export/json").json()
    assert len(native["images"][0]["annotations"]) == 2

    assert client.delete(f"/api/annotations/{box.json()['id']}").status_code == 204
    assert client.delete("/api/annotations/missing").status_code == 404


def test_annotation_validation(client: TestClient, png_bytes: bytes) -> None:
    image_id = upload(client, png_bytes)["id"]
    missing_image = client.post(
        "/api/annotations",
        json={
            "image_id": "missing",
            "label": "thing",
            "type": "box",
            "box": {"x": 0, "y": 0, "width": 2, "height": 2},
        },
    )
    assert missing_image.status_code == 404
    out_of_bounds = client.post(
        "/api/annotations",
        json={
            "image_id": image_id,
            "label": "thing",
            "type": "box",
            "box": {"x": 100, "y": 20, "width": 30, "height": 20},
        },
    )
    assert out_of_bounds.status_code == 422
    flat_polygon = client.post(
        "/api/annotations",
        json={
            "image_id": image_id,
            "label": "line",
            "type": "polygon",
            "points": [{"x": 1, "y": 1}, {"x": 2, "y": 2}, {"x": 3, "y": 3}],
        },
    )
    assert flat_polygon.status_code == 422
    blank_label = client.post(
        "/api/annotations",
        json={
            "image_id": image_id,
            "label": "   ",
            "type": "box",
            "box": {"x": 1, "y": 1, "width": 5, "height": 5},
        },
    )
    assert blank_label.status_code == 422
