"""Learning profile and conversation endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from app.api.response import ApiResponse
from app.application.learning_service import LearningService

router = APIRouter(tags=["learning"])


class CategoryRequest(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    description: str | None = Field(default=None, max_length=240)


class ProfileRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    summary: str | None = Field(default=None, max_length=500)
    categoryId: str | None = None


class ProfilePatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    summary: str | None = Field(default=None, max_length=500)
    categoryId: str | None = None
    status: str | None = Field(default=None, max_length=24)


class MessageRequest(BaseModel):
    content: str = Field(min_length=1, max_length=20000)


def get_service() -> LearningService:
    from app.main import learning_service

    return learning_service


@router.get("/profile-categories", response_model=ApiResponse[list[dict[str, Any]]])
def list_categories(service: LearningService = Depends(get_service)) -> ApiResponse[list[dict[str, Any]]]:
    return ApiResponse.success(service.list_categories())


@router.post("/profile-categories", response_model=ApiResponse[dict[str, Any]], status_code=status.HTTP_201_CREATED)
def create_category(request: CategoryRequest, service: LearningService = Depends(get_service)) -> ApiResponse[dict[str, Any]]:
    return ApiResponse.success(service.create_category(request.name, request.description), "category created")


@router.patch("/profile-categories/{category_id}", response_model=ApiResponse[dict[str, Any]])
def rename_category(category_id: str, request: CategoryRequest, service: LearningService = Depends(get_service)) -> ApiResponse[dict[str, Any]]:
    category = service.rename_category(category_id, request.name)
    if category is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="category not found or built-in")
    return ApiResponse.success(category, "category updated")


@router.delete("/profile-categories/{category_id}", response_model=ApiResponse[bool])
def delete_category(category_id: str, service: LearningService = Depends(get_service)) -> ApiResponse[bool]:
    if not service.delete_category(category_id):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="category is built-in, missing or not empty")
    return ApiResponse.success(True, "category deleted")


@router.get("/profiles", response_model=ApiResponse[list[dict[str, Any]]])
def list_profiles(query: str | None = Query(default=None), category_id: str | None = Query(default=None, alias="categoryId"), profile_status: str | None = Query(default=None, alias="status"), service: LearningService = Depends(get_service)) -> ApiResponse[list[dict[str, Any]]]:
    return ApiResponse.success(service.list_profiles(query, category_id, profile_status))


@router.post("/profiles", response_model=ApiResponse[dict[str, Any]], status_code=status.HTTP_201_CREATED)
def create_profile(request: ProfileRequest, service: LearningService = Depends(get_service)) -> ApiResponse[dict[str, Any]]:
    return ApiResponse.success(service.create_profile(request.name, request.summary, request.categoryId), "profile created")


@router.patch("/profiles/{profile_id}", response_model=ApiResponse[dict[str, Any]])
def update_profile(profile_id: str, request: ProfilePatch, service: LearningService = Depends(get_service)) -> ApiResponse[dict[str, Any]]:
    profile = service.update_profile(profile_id, {"name": request.name, "summary": request.summary, "category_id": request.categoryId, "status": request.status})
    if profile is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="profile not found")
    return ApiResponse.success(profile, "profile updated")


@router.delete("/profiles/{profile_id}", response_model=ApiResponse[bool])
def delete_profile(profile_id: str, service: LearningService = Depends(get_service)) -> ApiResponse[bool]:
    if not service.delete_profile(profile_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="profile not found")
    return ApiResponse.success(True, "profile deleted")


@router.get("/profiles/{profile_id}/conversation", response_model=ApiResponse[dict[str, Any]])
def get_conversation(profile_id: str, service: LearningService = Depends(get_service)) -> ApiResponse[dict[str, Any]]:
    conversation = service.conversation(profile_id)
    if conversation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="profile not found")
    return ApiResponse.success(conversation)


@router.post("/profiles/{profile_id}/messages", response_model=ApiResponse[dict[str, Any]])
def append_message(profile_id: str, request: MessageRequest, service: LearningService = Depends(get_service)) -> ApiResponse[dict[str, Any]]:
    exchange = service.append_message(profile_id, request.content)
    if exchange is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="profile not found")
    return ApiResponse.success(exchange, "message saved")
