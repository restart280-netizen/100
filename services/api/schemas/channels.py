"""Pydantic schemas for Channel operations."""

from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field


class ChannelBase(BaseModel):
    """Base channel schema."""
    name: str = Field(..., min_length=1, max_length=255, description="Channel name")
    description: Optional[str] = Field(None, description="Channel description")
    platform: str = Field(..., min_length=1, max_length=100, description="Platform (slack, discord, teams)")
    config: Optional[Dict[str, Any]] = Field(None, description="Channel-specific configuration")
    is_active: bool = Field(True, description="Whether the channel is active")


class ChannelCreate(ChannelBase):
    """Schema for creating a channel."""
    pass


class ChannelUpdate(BaseModel):
    """Schema for updating a channel."""
    name: Optional[str] = Field(None, min_length=1, max_length=255, description="Channel name")
    description: Optional[str] = Field(None, description="Channel description")
    platform: Optional[str] = Field(None, min_length=1, max_length=100, description="Platform (slack, discord, teams)")
    config: Optional[Dict[str, Any]] = Field(None, description="Channel-specific configuration")
    is_active: Optional[bool] = Field(None, description="Whether the channel is active")


class ChannelResponse(ChannelBase):
    """Schema for channel response."""
    id: int = Field(..., description="Channel ID")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: Optional[datetime] = Field(None, description="Last update timestamp")
    
    model_config = {"from_attributes": True}


class ChannelListResponse(BaseModel):
    """Schema for channel list response."""
    channels: list[ChannelResponse] = Field(..., description="List of channels")
    total: int = Field(..., description="Total number of channels")
    page: int = Field(..., description="Current page number")
    size: int = Field(..., description="Page size")
