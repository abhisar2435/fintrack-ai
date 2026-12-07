from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    type: str = Field(default="expense", pattern="^(income|expense|both)$")
    icon: str = Field(default="tag", max_length=48)
    color: str = Field(default="#10b981", max_length=24)


class CategoryOut(BaseModel):
    id: UUID
    name: str
    slug: str
    type: str
    icon: str
    color: str
    is_default: bool

    model_config = {"from_attributes": True}
