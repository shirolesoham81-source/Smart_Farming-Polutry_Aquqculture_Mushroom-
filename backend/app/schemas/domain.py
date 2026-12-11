from typing import Optional
from datetime import datetime
from pydantic import BaseModel, ConfigDict


class DomainBase(BaseModel):
    code: str
    name: str
    description: Optional[str] = None


class DomainResponse(DomainBase):
    id: int
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
