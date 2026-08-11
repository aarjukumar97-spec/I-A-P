from typing import Annotated, cast

from fastapi import APIRouter, File, HTTPException, Request, Response, UploadFile, status
from fastapi.responses import FileResponse, PlainTextResponse

from app.database import Repository
from app.models import AnnotationCreate, AnnotationRead, ImageDetail, ImageRead
from app.services import ImageService, coco_export, json_export, pretty_json, validate_annotation

router = APIRouter(prefix="/api")


def repository(request: Request) -> Repository:
    return cast(Repository, request.app.state.repository)


def image_service(request: Request) -> ImageService:
    return cast(ImageService, request.app.state.image_service)


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/images", response_model=ImageRead, status_code=status.HTTP_201_CREATED)
async def upload_image(request: Request, file: Annotated[UploadFile, File()]) -> ImageRead:
    return await image_service(request).save_upload(file)


@router.get("/images", response_model=list[ImageRead])
def list_images(request: Request) -> list[ImageRead]:
    return repository(request).list_images()


@router.get("/images/{image_id}", response_model=ImageDetail)
def get_image(image_id: str, request: Request) -> ImageDetail:
    image = repository(request).get_image_detail(image_id)
    if image is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Image not found")
    return image


@router.get("/images/{image_id}/content")
def get_image_content(image_id: str, request: Request) -> FileResponse:
    repo = repository(request)
    image = repo.get_image(image_id)
    stored_filename = repo.get_stored_filename(image_id)
    if image is None or stored_filename is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Image not found")
    path = request.app.state.settings.uploads_dir / stored_filename
    if not path.exists():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Image content not found")
    return FileResponse(path, media_type=image.content_type, filename=image.filename)


@router.delete("/images/{image_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_image(image_id: str, request: Request) -> Response:
    if not image_service(request).delete_image(image_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Image not found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/annotations", response_model=AnnotationRead, status_code=status.HTTP_201_CREATED)
def create_annotation(annotation: AnnotationCreate, request: Request) -> AnnotationRead:
    repo = repository(request)
    image = repo.get_image(annotation.image_id)
    if image is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Image not found")
    validate_annotation(annotation, image)
    return repo.create_annotation(annotation)


@router.delete("/annotations/{annotation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_annotation(annotation_id: str, request: Request) -> Response:
    if not repository(request).delete_annotation(annotation_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Annotation not found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/export/json", response_class=PlainTextResponse)
def export_json(request: Request) -> PlainTextResponse:
    return PlainTextResponse(
        pretty_json(json_export(repository(request))),
        media_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="annotations.json"'},
    )


@router.get("/export/coco", response_class=PlainTextResponse)
def export_coco(request: Request) -> PlainTextResponse:
    return PlainTextResponse(
        pretty_json(coco_export(repository(request))),
        media_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="annotations.coco.json"'},
    )
