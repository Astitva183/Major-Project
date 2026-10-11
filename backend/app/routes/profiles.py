"""Validate in memory, without persistence, model inference, or provider calls."""

from fastapi import APIRouter

from backend.app.schemas.profiles import ProfileValidationResponse, StudentProfile

router = APIRouter(prefix="/profiles", tags=["profiles"])


@router.post("/validate", response_model=ProfileValidationResponse)
def validate_profile(profile: StudentProfile) -> ProfileValidationResponse:
    return ProfileValidationResponse(profile=profile)
