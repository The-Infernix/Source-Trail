from fastapi import APIRouter

from app.schemas.investigation import Investigation, InvestigationRequest
from app.services.investigation_service import create_investigation

router = APIRouter(prefix="/investigations", tags=["investigations"])


@router.post("", response_model=Investigation)
def create(request: InvestigationRequest) -> Investigation:
    """Start an investigation and return its full result."""
    return create_investigation(request)
