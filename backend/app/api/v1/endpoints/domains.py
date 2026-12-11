"""
Domains Endpoint
Lists registered agricultural domains: Aquaculture, Poultry, Mushroom Farming.
"""
from typing import List, Optional
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.repositories.domain_repository import DomainRepository
from backend.app.schemas.domain import DomainResponse
from backend.app.schemas.common import APIResponse

router = APIRouter(prefix="/domains", tags=["Domains"])


@router.get("", response_model=APIResponse[List[DomainResponse]])
def list_domains(db: Optional[Session] = Depends(get_db)):
    repo = DomainRepository(db)
    domains = repo.get_all()
    return APIResponse(
        success=True,
        message=f"Retrieved {len(domains)} agricultural domains",
        data=domains,
    )
