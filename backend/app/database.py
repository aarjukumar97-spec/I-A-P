import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from app.models import (
    AnnotationCreate,
    AnnotationRead,
    AnnotationType,
    BoxGeometry,
    ImageDetail,
    ImageRead,
    Point,
)


class Repository:
    def __init__(self, database_path: Path) -> None:
        self.database_path = database_path

    def initialize(self) -> None:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as connection:
            connection.executescript(
                """
                PRAGMA journal_mode = WAL;
                PRAGMA foreign_keys = ON;
                CREATE TABLE IF NOT EXISTS images (
                    id TEXT PRIMARY KEY,
                    filename TEXT NOT NULL,
                    stored_filename TEXT NOT NULL UNIQUE,
                    content_type TEXT NOT NULL,
                    width INTEGER NOT NULL,
                    height INTEGER NOT NULL,
                    size_bytes INTEGER NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS annotations (
                    id TEXT PRIMARY KEY,
                    image_id TEXT NOT NULL REFERENCES images(id) ON DELETE CASCADE,
                    label TEXT NOT NULL,
                    type TEXT NOT NULL CHECK(type IN ('box', 'polygon')),
                    geometry TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS annotations_image_id_idx
                ON annotations(image_id);
                """
            )

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def create_image(
        self,
        *,
        filename: str,
        stored_filename: str,
        content_type: str,
        width: int,
        height: int,
        size_bytes: int,
    ) -> ImageRead:
        image_id = str(uuid4())
        created_at = datetime.now(UTC)
        with self.connection() as connection:
            connection.execute(
                """INSERT INTO images (
                       id, filename, stored_filename, content_type,
                       width, height, size_bytes, created_at
                   )
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    image_id,
                    filename,
                    stored_filename,
                    content_type,
                    width,
                    height,
                    size_bytes,
                    created_at.isoformat(),
                ),
            )
        image = self.get_image(image_id)
        if image is None:  # pragma: no cover - defensive database consistency check
            raise RuntimeError("Created image could not be loaded")
        return image

    def list_images(self) -> list[ImageRead]:
        with self.connection() as connection:
            rows = connection.execute(
                """SELECT images.*, COUNT(annotations.id) AS annotation_count
                   FROM images LEFT JOIN annotations ON annotations.image_id = images.id
                   GROUP BY images.id ORDER BY images.created_at DESC"""
            ).fetchall()
        return [self._image_from_row(row) for row in rows]

    def get_image(self, image_id: str) -> ImageRead | None:
        with self.connection() as connection:
            row = connection.execute(
                """SELECT images.*, COUNT(annotations.id) AS annotation_count
                   FROM images LEFT JOIN annotations ON annotations.image_id = images.id
                   WHERE images.id = ? GROUP BY images.id""",
                (image_id,),
            ).fetchone()
        return self._image_from_row(row) if row else None

    def get_image_detail(self, image_id: str) -> ImageDetail | None:
        image = self.get_image(image_id)
        if image is None:
            return None
        return ImageDetail(**image.model_dump(), annotations=self.list_annotations(image_id))

    def get_stored_filename(self, image_id: str) -> str | None:
        with self.connection() as connection:
            row = connection.execute(
                "SELECT stored_filename FROM images WHERE id = ?", (image_id,)
            ).fetchone()
        return str(row["stored_filename"]) if row else None

    def delete_image(self, image_id: str) -> str | None:
        stored_filename = self.get_stored_filename(image_id)
        if stored_filename is None:
            return None
        with self.connection() as connection:
            connection.execute("DELETE FROM images WHERE id = ?", (image_id,))
        return stored_filename

    def create_annotation(self, annotation: AnnotationCreate) -> AnnotationRead:
        annotation_id = str(uuid4())
        created_at = datetime.now(UTC)
        geometry: dict[str, Any]
        if annotation.type == AnnotationType.BOX:
            if annotation.box is None:  # pragma: no cover - guarded by model validation
                raise ValueError("Box geometry is required")
            geometry = annotation.box.model_dump()
        else:
            geometry = {"points": [point.model_dump() for point in annotation.points or []]}
        with self.connection() as connection:
            connection.execute(
                """INSERT INTO annotations (id, image_id, label, type, geometry, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    annotation_id,
                    annotation.image_id,
                    annotation.label,
                    annotation.type.value,
                    json.dumps(geometry),
                    created_at.isoformat(),
                ),
            )
        return AnnotationRead(id=annotation_id, created_at=created_at, **annotation.model_dump())

    def list_annotations(self, image_id: str) -> list[AnnotationRead]:
        with self.connection() as connection:
            rows = connection.execute(
                "SELECT * FROM annotations WHERE image_id = ? ORDER BY created_at", (image_id,)
            ).fetchall()
        return [self._annotation_from_row(row) for row in rows]

    def delete_annotation(self, annotation_id: str) -> bool:
        with self.connection() as connection:
            cursor = connection.execute("DELETE FROM annotations WHERE id = ?", (annotation_id,))
        return cursor.rowcount > 0

    @staticmethod
    def _image_from_row(row: sqlite3.Row) -> ImageRead:
        image_id = str(row["id"])
        return ImageRead(
            id=image_id,
            filename=row["filename"],
            content_type=row["content_type"],
            width=row["width"],
            height=row["height"],
            size_bytes=row["size_bytes"],
            created_at=datetime.fromisoformat(row["created_at"]),
            annotation_count=row["annotation_count"],
            content_url=f"/api/images/{image_id}/content",
        )

    @staticmethod
    def _annotation_from_row(row: sqlite3.Row) -> AnnotationRead:
        geometry = json.loads(row["geometry"])
        annotation_type = AnnotationType(row["type"])
        return AnnotationRead(
            id=row["id"],
            image_id=row["image_id"],
            label=row["label"],
            type=annotation_type,
            box=BoxGeometry(**geometry) if annotation_type == AnnotationType.BOX else None,
            points=[Point(**point) for point in geometry.get("points", [])]
            if annotation_type == AnnotationType.POLYGON
            else None,
            created_at=datetime.fromisoformat(row["created_at"]),
        )
