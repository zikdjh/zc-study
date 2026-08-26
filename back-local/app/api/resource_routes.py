"""Resource index and remote-reference endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.api.response import ApiResponse
from app.application.resource_service import ResourceService

router = APIRouter(prefix="/resources", tags=["resources"])

INLINE_MIME_TYPES = {
    "application/pdf",
    "application/json",
    "image/avif",
    "image/bmp",
    "image/gif",
    "image/jpeg",
    "image/png",
    "image/webp",
    "text/markdown",
    "text/plain",
    "video/mp4",
    "video/webm",
}


class ResourceCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=240)
    resourceType: str = Field(default="DOCUMENT", max_length=32)
    origin: str = Field(default="IMPORTED", max_length=24)
    storageMode: str | None = Field(default=None, max_length=24)
    summary: str | None = Field(default=None, max_length=4000)
    content: str | None = Field(default=None, max_length=100000)
    relativePath: str | None = Field(default=None, max_length=1024)
    sourceUrl: str | None = Field(default=None, max_length=2048)
    sourceSite: str | None = Field(default=None, max_length=240)
    author: str | None = Field(default=None, max_length=240)
    publishedAt: str | None = Field(default=None, max_length=64)
    previewUrl: str | None = Field(default=None, max_length=2048)
    folder: str | None = Field(default=None, max_length=160)
    tags: list[str] = Field(default_factory=list)
    mimeType: str | None = Field(default=None, max_length=120)
    metadata: dict[str, Any] = Field(default_factory=dict)


class ResourcePatchRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=240)
    status: str | None = Field(default=None, max_length=24)
    folder: str | None = Field(default=None, max_length=160)
    tags: list[str] | None = None
    isFavorite: bool | None = None
    summary: str | None = Field(default=None, max_length=4000)


def get_service() -> ResourceService:
    from app.main import resource_service

    return resource_service


def _create_values(request: ResourceCreateRequest) -> dict[str, Any]:
    return {
        "title": request.title,
        "resource_type": request.resourceType,
        "origin": request.origin,
        "storage_mode": request.storageMode,
        "summary": request.summary,
        "content": request.content,
        "relative_path": request.relativePath,
        "source_url": request.sourceUrl,
        "source_site": request.sourceSite,
        "author": request.author,
        "published_at": request.publishedAt,
        "preview_url": request.previewUrl,
        "folder": request.folder,
        "tags": request.tags,
        "mime_type": request.mimeType,
        "resource_metadata": request.metadata,
    }


@router.get("", response_model=ApiResponse[list[dict[str, Any]]])
def list_resources(
    query: str | None = None,
    resource_type: str | None = Query(default=None, alias="resourceType"),
    resource_status: str | None = Query(default=None, alias="status"),
    folder: str | None = None,
    storage_mode: str | None = Query(default=None, alias="storageMode"),
    service: ResourceService = Depends(get_service),
) -> ApiResponse[list[dict[str, Any]]]:
    return ApiResponse.success(service.list_resources(query=query, resource_type=resource_type, resource_status=resource_status, folder=folder, storage_mode=storage_mode))


@router.post("", response_model=ApiResponse[dict[str, Any]], status_code=status.HTTP_201_CREATED)
def create_resource(request: ResourceCreateRequest, service: ResourceService = Depends(get_service)) -> ApiResponse[dict[str, Any]]:
    try:
        if request.storageMode == "LOCAL_FILE" or request.relativePath:
            raise ValueError("本地文件必须通过 /api/resources/import 显式导入")
        return ApiResponse.success(service.create_resource(_create_values(request)), "resource created")
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(error)) from error


@router.post("/import", response_model=ApiResponse[dict[str, Any]], status_code=status.HTTP_201_CREATED)
def import_resource(
    file: UploadFile = File(...),
    title: str | None = Form(default=None, max_length=240),
    folder: str | None = Form(default=None, max_length=160),
    tags: str | None = Form(default=None, max_length=2000),
    service: ResourceService = Depends(get_service),
) -> ApiResponse[dict[str, Any]]:
    try:
        resource = service.import_local_file(
            file_name=file.filename or "resource.bin",
            content_type=file.content_type,
            source=file.file,
            title=title,
            folder=folder,
            tags=[item.strip() for item in (tags or "").split(",") if item.strip()],
        )
        return ApiResponse.success(resource, "resource imported")
    except (OSError, ValueError) as error:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(error)) from error
    finally:
        file.file.close()


@router.get("/index/status", response_model=ApiResponse[dict[str, Any]])
def resource_index_status(
    service: ResourceService = Depends(get_service),
) -> ApiResponse[dict[str, Any]]:
    return ApiResponse.success(service.index_status())


@router.post("/index/rebuild", response_model=ApiResponse[dict[str, Any]])
def rebuild_resource_index(
    service: ResourceService = Depends(get_service),
) -> ApiResponse[dict[str, Any]]:
    return ApiResponse.success(service.queue_index_rebuild(), "resource index rebuild queued")


@router.post("/index/process", response_model=ApiResponse[dict[str, Any]])
def process_resource_index(
    limit: int = Query(default=50, ge=1, le=500),
    service: ResourceService = Depends(get_service),
) -> ApiResponse[dict[str, Any]]:
    return ApiResponse.success(service.process_index_jobs(limit), "resource index jobs processed")


@router.get("/{resource_id}", response_model=ApiResponse[dict[str, Any]])
def get_resource(resource_id: str, service: ResourceService = Depends(get_service)) -> ApiResponse[dict[str, Any]]:
    resource = service.get_resource(resource_id)
    if resource is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="resource not found")
    return ApiResponse.success(resource)


@router.patch("/{resource_id}", response_model=ApiResponse[dict[str, Any]])
def update_resource(resource_id: str, request: ResourcePatchRequest, service: ResourceService = Depends(get_service)) -> ApiResponse[dict[str, Any]]:
    field_map = {
        "title": "title",
        "status": "status",
        "folder": "folder",
        "tags": "tags",
        "isFavorite": "is_favorite",
        "summary": "summary",
    }
    values = {
        field_map[field]: getattr(request, field)
        for field in request.model_fields_set
    }
    resource = service.update_resource(resource_id, values)
    if resource is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="resource not found")
    return ApiResponse.success(resource, "resource updated")


@router.delete("/{resource_id}", response_model=ApiResponse[bool])
def delete_resource(resource_id: str, service: ResourceService = Depends(get_service)) -> ApiResponse[bool]:
    try:
        deleted = service.delete_resource(resource_id)
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="resource not found")
    return ApiResponse.success(True, "resource deleted")


@router.get("/{resource_id}/open", response_model=ApiResponse[dict[str, Any]])
def open_resource(resource_id: str, service: ResourceService = Depends(get_service)) -> ApiResponse[dict[str, Any]]:
    try:
        resource = service.open_resource(resource_id)
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
    if resource is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="resource not found")
    return ApiResponse.success(resource)


@router.post("/{resource_id}/local-copy", response_model=ApiResponse[dict[str, Any]])
def save_local_copy(
    resource_id: str,
    service: ResourceService = Depends(get_service),
) -> ApiResponse[dict[str, Any]]:
    try:
        resource = service.save_remote_locally(resource_id)
    except (RuntimeError, ValueError, OSError) as error:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(error)) from error
    if resource is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="resource not found")
    return ApiResponse.success(resource, "remote resource saved locally")


@router.delete("/{resource_id}/local-copy", response_model=ApiResponse[dict[str, Any]])
def remove_local_copy(
    resource_id: str,
    service: ResourceService = Depends(get_service),
) -> ApiResponse[dict[str, Any]]:
    try:
        resource = service.remove_local_copy(resource_id)
    except (ValueError, OSError) as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
    if resource is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="resource not found")
    return ApiResponse.success(resource, "local copy removed")


@router.get("/{resource_id}/content", response_class=FileResponse)
def resource_content(
    resource_id: str,
    download: bool = False,
    service: ResourceService = Depends(get_service),
) -> FileResponse:
    try:
        result = service.get_local_file(resource_id)
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
    except FileNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_410_GONE, detail=str(error)) from error
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="resource not found")
    resource, path = result
    media_type = resource.get("mimeType") or "application/octet-stream"
    disposition = "inline" if not download and media_type in INLINE_MIME_TYPES else "attachment"
    original_name = (resource.get("metadata") or {}).get("originalFileName") or path.name
    return FileResponse(
        path,
        media_type=media_type,
        filename=original_name,
        content_disposition_type=disposition,
        headers={
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "sandbox; default-src 'none'",
            "Cache-Control": "private, max-age=300",
        },
    )
