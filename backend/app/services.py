import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

import cv2
import numpy as np
from fastapi import HTTPException, UploadFile, status

from app.config import Settings
from app.database import Repository
from app.models import AnnotationCreate, AnnotationType, DatasetExport, ImageRead


class ImageService:
    def __init__(self, repository: Repository, settings: Settings) -> None:
        self.repository = repository
        self.settings = settings

    async def save_upload(self, upload: UploadFile) -> ImageRead:
        content_type = upload.content_type or "application/octet-stream"
        if not content_type.startswith("image/"):
            raise HTTPException(
                status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Only image uploads are allowed"
            )
        payload = await upload.read(self.settings.max_upload_mb * 1024 * 1024 + 1)
        if len(payload) > self.settings.max_upload_mb * 1024 * 1024:
            raise HTTPException(
                status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                f"Image exceeds the {self.settings.max_upload_mb} MB limit",
            )
        decoded = cv2.imdecode(np.frombuffer(payload, dtype=np.uint8), cv2.IMREAD_UNCHANGED)
        if decoded is None or decoded.size == 0:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Image could not be decoded")
        height, width = decoded.shape[:2]
        suffix = self._safe_suffix(upload.filename or "image", content_type)
        stored_filename = f"{uuid4()}{suffix}"
        self.settings.uploads_dir.mkdir(parents=True, exist_ok=True)
        (self.settings.uploads_dir / stored_filename).write_bytes(payload)
        try:
            return self.repository.create_image(
                filename=Path(upload.filename or "image").name,
                stored_filename=stored_filename,
                content_type=content_type,
                width=width,
                height=height,
                size_bytes=len(payload),
            )
        except Exception:
            (self.settings.uploads_dir / stored_filename).unlink(missing_ok=True)
            raise

    def delete_image(self, image_id: str) -> bool:
        stored_filename = self.repository.delete_image(image_id)
        if stored_filename is None:
            return False
        (self.settings.uploads_dir / stored_filename).unlink(missing_ok=True)
        return True

    @staticmethod
    def _safe_suffix(filename: str, content_type: str) -> str:
        allowed = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
        suffix = Path(filename).suffix.lower()
        if suffix in allowed:
            return suffix
        return {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}.get(
            content_type, ".img"
        )


def validate_annotation(annotation: AnnotationCreate, image: ImageRead) -> None:
    if annotation.type == AnnotationType.BOX:
        box = annotation.box
        if box is None:  # pragma: no cover - guarded by model validation
            return
        if box.x + box.width > image.width or box.y + box.height > image.height:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Box exceeds image bounds")
    else:
        points = annotation.points or []
        if any(point.x > image.width or point.y > image.height for point in points):
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT, "Polygon exceeds image bounds"
            )
        contour = np.array([[point.x, point.y] for point in points], dtype=np.float32)
        if abs(float(cv2.contourArea(contour))) < 1:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Polygon area is too small")


def json_export(repository: Repository) -> DatasetExport:
    images = [repository.get_image_detail(image.id) for image in repository.list_images()]
    return DatasetExport(
        exported_at=datetime.now(UTC),
        images=[image for image in images if image is not None],
    )


def coco_export(repository: Repository) -> dict[str, Any]:
    details = [repository.get_image_detail(image.id) for image in repository.list_images()]
    images = [image for image in details if image is not None]
    labels = sorted({annotation.label for image in images for annotation in image.annotations})
    category_ids = {label: index + 1 for index, label in enumerate(labels)}
    coco_annotations: list[dict[str, Any]] = []
    annotation_id = 1
    for image_id, image in enumerate(images, start=1):
        for annotation in image.annotations:
            if annotation.type == AnnotationType.BOX:
                box = annotation.box
                if box is None:  # pragma: no cover - guarded by persisted model
                    continue
                bbox = [box.x, box.y, box.width, box.height]
                segmentation: list[list[float]] = []
                area = box.width * box.height
            else:
                points = annotation.points or []
                contour = np.array([[point.x, point.y] for point in points], dtype=np.float32)
                x, y, width, height = cv2.boundingRect(contour)
                bbox = [float(x), float(y), float(width), float(height)]
                segmentation = [
                    [coordinate for point in points for coordinate in (point.x, point.y)]
                ]
                area = abs(float(cv2.contourArea(contour)))
            coco_annotations.append(
                {
                    "id": annotation_id,
                    "image_id": image_id,
                    "category_id": category_ids[annotation.label],
                    "bbox": bbox,
                    "area": area,
                    "segmentation": segmentation,
                    "iscrowd": 0,
                }
            )
            annotation_id += 1
    return {
        "info": {
            "description": "Image Annotation Platform export",
            "version": "1.0",
            "date_created": datetime.now(UTC).isoformat(),
        },
        "licenses": [],
        "images": [
            {
                "id": index,
                "file_name": image.filename,
                "width": image.width,
                "height": image.height,
            }
            for index, image in enumerate(images, start=1)
        ],
        "annotations": coco_annotations,
        "categories": [
            {"id": category_ids[label], "name": label, "supercategory": "object"}
            for label in labels
        ],
    }


def pretty_json(payload: Any) -> str:
    if hasattr(payload, "model_dump"):
        payload = payload.model_dump(mode="json")
    return json.dumps(payload, indent=2)
