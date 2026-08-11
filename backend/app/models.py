from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, Field, field_validator, model_validator


class AnnotationType(StrEnum):
    BOX = "box"
    POLYGON = "polygon"


class Point(BaseModel):
    x: float = Field(ge=0)
    y: float = Field(ge=0)


class BoxGeometry(BaseModel):
    x: float = Field(ge=0)
    y: float = Field(ge=0)
    width: float = Field(gt=0)
    height: float = Field(gt=0)


class AnnotationCreate(BaseModel):
    image_id: str
    label: str = Field(min_length=1, max_length=80)
    type: AnnotationType
    box: BoxGeometry | None = None
    points: list[Point] | None = None

    @field_validator("label")
    @classmethod
    def normalize_label(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Label cannot be blank")
        return normalized

    @model_validator(mode="after")
    def validate_geometry(self) -> "AnnotationCreate":
        if self.type == AnnotationType.BOX and (self.box is None or self.points is not None):
            raise ValueError("Box annotations require box geometry only")
        if self.type == AnnotationType.POLYGON and (
            self.box is not None or self.points is None or len(self.points) < 3
        ):
            raise ValueError("Polygon annotations require at least three points")
        return self


class AnnotationRead(AnnotationCreate):
    id: str
    created_at: datetime


class ImageRead(BaseModel):
    id: str
    filename: str
    content_type: str
    width: int
    height: int
    size_bytes: int
    created_at: datetime
    annotation_count: int = 0
    content_url: str


class ImageDetail(ImageRead):
    annotations: list[AnnotationRead]


class DatasetExport(BaseModel):
    version: str = "1.0"
    exported_at: datetime
    images: list[ImageDetail]
