"""Pydantic schemas for Filter Template operations."""

from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field


class FilterTemplateBase(BaseModel):
    """Base filter template schema."""
    name: str = Field(..., min_length=1, max_length=255, description="Template name")
    description: Optional[str] = Field(None, description="Template description")
    role: str = Field(..., min_length=1, max_length=100, description="Role (director, it, hr)")
    filter_schema: Dict[str, Any] = Field(..., description="Filter configuration schema")
    is_active: bool = Field(True, description="Whether the template is active")


class FilterTemplateCreate(FilterTemplateBase):
    """Schema for creating a filter template."""
    pass


class FilterTemplateUpdate(BaseModel):
    """Schema for updating a filter template."""
    name: Optional[str] = Field(None, min_length=1, max_length=255, description="Template name")
    description: Optional[str] = Field(None, description="Template description")
    role: Optional[str] = Field(None, min_length=1, max_length=100, description="Role (director, it, hr)")
    filter_schema: Optional[Dict[str, Any]] = Field(None, description="Filter configuration schema")
    is_active: Optional[bool] = Field(None, description="Whether the template is active")


class FilterTemplateResponse(FilterTemplateBase):
    """Schema for filter template response."""
    id: int = Field(..., description="Template ID")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: Optional[datetime] = Field(None, description="Last update timestamp")
    
    model_config = {"from_attributes": True}


class FilterTemplateListResponse(BaseModel):
    """Schema for filter template list response."""
    templates: list[FilterTemplateResponse] = Field(..., description="List of filter templates")
    total: int = Field(..., description="Total number of templates")
    page: int = Field(..., description="Current page number")
    size: int = Field(..., description="Page size")
