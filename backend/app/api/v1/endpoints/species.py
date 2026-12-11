"""
Species Endpoints
Catalogues the 12 core farming species with biological growth stages and baseline setpoints.
Supports domain filtering and custom species extensibility.
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.repositories.species_repository import SpeciesRepository
from backend.app.schemas.species import SpeciesSummary, SpeciesDetailResponse
from backend.app.schemas.common import APIResponse

router = APIRouter(prefix="/species", tags=["Species"])


@router.get("", response_model=APIResponse[List[SpeciesSummary]])
def list_species(
    domain: Optional[str] = Query(None, description="Filter species by domain code: aquaculture, poultry, mushroom"),
    domain_id: Optional[int] = Query(None, description="Filter species by domain ID: 1, 2, 3"),
    db: Optional[Session] = Depends(get_db),
):
    repo = SpeciesRepository(db)
    species_list = repo.get_all(domain_code=domain, domain_id=domain_id)
    return APIResponse(
        success=True,
        message=f"Retrieved {len(species_list)} species records",
        data=species_list,
    )


@router.get("/{species_id}", response_model=APIResponse[SpeciesDetailResponse])
def get_species_detail(species_id: str, db: Optional[Session] = Depends(get_db)):
    repo = SpeciesRepository(db)
    detail = repo.get_by_id(species_id)
    if not detail:
        raise HTTPException(
            status_code=404,
            detail=f"Species '{species_id}' not found in registry. Check /api/v1/species for all registered species.",
        )
    return APIResponse(
        success=True,
        message=f"Retrieved details and growth stages for {detail.common_name}",
        data=detail,
    )
