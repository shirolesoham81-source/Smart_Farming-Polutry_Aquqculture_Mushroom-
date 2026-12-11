"""
Domain Repository
Handles data access for farming domains (Aquaculture, Poultry, Mushroom Farming).
Supports MySQL queries with fallback to verified Phase 1 domain definitions.
"""
from typing import List, Optional
from sqlalchemy.orm import Session
from backend.app.models.domain import Domain
from backend.app.schemas.domain import DomainResponse

STATIC_DOMAINS = [
    {
        "id": 1,
        "code": "aquaculture",
        "name": "Aquaculture & Hydro-biological Systems",
        "description": "Freshwater and brackish finfish cultivation including ponds, raceways and biofloc tanks",
    },
    {
        "id": 2,
        "code": "poultry",
        "name": "Poultry & Avian Production Systems",
        "description": "Broiler, layer, desi and turkey poultry farming under controlled or semi-open housing",
    },
    {
        "id": 3,
        "code": "mushroom",
        "name": "Controlled-Environment Mushroom Cultivation",
        "description": "Solid-state substrate fungal cultivation across spawn-run, pinning and fruiting cropping rooms",
    },
]


class DomainRepository:
    def __init__(self, db: Optional[Session] = None):
        self.db = db

    def get_all(self) -> List[DomainResponse]:
        if self.db is not None:
            try:
                records = self.db.query(Domain).order_by(Domain.id).all()
                if records:
                    return [DomainResponse.model_validate(r) for r in records]
            except Exception:
                pass
        # Fallback to static seed data
        return [DomainResponse(**d) for d in STATIC_DOMAINS]

    def get_by_code(self, code: str) -> Optional[DomainResponse]:
        clean_code = code.strip().lower()
        if self.db is not None:
            try:
                record = self.db.query(Domain).filter(Domain.code == clean_code).first()
                if record:
                    return DomainResponse.model_validate(record)
            except Exception:
                pass
        for d in STATIC_DOMAINS:
            if d["code"] == clean_code:
                return DomainResponse(**d)
        return None
