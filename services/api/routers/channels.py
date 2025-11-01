"""Channels CRUD router."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete, func
from sqlalchemy.orm import selectinload

from ..models.database import get_db, Channel
from ..schemas.channels import (
    ChannelCreate,
    ChannelUpdate,
    ChannelResponse,
    ChannelListResponse
)
from ..core.auth import require_authorized_user
from ..core.redis import signal_ingest_reload
from shared.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(
    prefix="/channels",
    tags=["channels"],
    responses={404: {"description": "Not found"}},
)


@router.get("/", response_model=ChannelListResponse)
async def list_channels(
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(50, ge=1, le=100, description="Page size"),
    platform: Optional[str] = Query(None, description="Filter by platform"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_authorized_user)
) -> ChannelListResponse:
    """List all channels with pagination and filtering."""
    try:
        # Build query
        query = select(Channel)
        
        # Apply filters
        if platform:
            query = query.where(Channel.platform == platform)
        if is_active is not None:
            query = query.where(Channel.is_active == is_active)
        
        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await db.execute(count_query)
        total = total_result.scalar()
        
        # Apply pagination
        offset = (page - 1) * size
        query = query.offset(offset).limit(size)
        
        # Execute query
        result = await db.execute(query)
        channels = result.scalars().all()
        
        logger.info(
            "Listed channels",
            page=page,
            size=size,
            total=total,
            platform=platform,
            is_active=is_active
        )
        
        return ChannelListResponse(
            channels=[ChannelResponse.model_validate(channel) for channel in channels],
            total=total,
            page=page,
            size=size
        )
        
    except Exception as e:
        logger.error("Failed to list channels", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list channels"
        )


@router.post("/", response_model=ChannelResponse, status_code=status.HTTP_201_CREATED)
async def create_channel(
    channel_data: ChannelCreate,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_authorized_user)
) -> ChannelResponse:
    """Create a new channel."""
    try:
        # Check if channel name already exists
        existing_query = select(Channel).where(Channel.name == channel_data.name)
        existing_result = await db.execute(existing_query)
        if existing_result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Channel with name '{channel_data.name}' already exists"
            )
        
        # Create new channel
        channel = Channel(**channel_data.dict())
        db.add(channel)
        await db.commit()
        await db.refresh(channel)
        
        # Signal ingest reload
        await signal_ingest_reload(channel.id)
        
        logger.info("Created channel", channel_id=channel.id, name=channel.name)
        
        return ChannelResponse.model_validate(channel)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to create channel", error=str(e))
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create channel"
        )


@router.get("/{channel_id}", response_model=ChannelResponse)
async def get_channel(
    channel_id: int,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_authorized_user)
) -> ChannelResponse:
    """Get a specific channel by ID."""
    try:
        query = select(Channel).where(Channel.id == channel_id)
        result = await db.execute(query)
        channel = result.scalar_one_or_none()
        
        if not channel:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Channel not found"
            )
        
        logger.info("Retrieved channel", channel_id=channel_id)
        
        return ChannelResponse.model_validate(channel)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get channel", channel_id=channel_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get channel"
        )


@router.put("/{channel_id}", response_model=ChannelResponse)
async def update_channel(
    channel_id: int,
    channel_data: ChannelUpdate,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_authorized_user)
) -> ChannelResponse:
    """Update a channel."""
    try:
        # Get existing channel
        query = select(Channel).where(Channel.id == channel_id)
        result = await db.execute(query)
        channel = result.scalar_one_or_none()
        
        if not channel:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Channel not found"
            )
        
        # Check if name is being changed and if it conflicts
        if channel_data.name and channel_data.name != channel.name:
            existing_query = select(Channel).where(Channel.name == channel_data.name)
            existing_result = await db.execute(existing_query)
            if existing_result.scalar_one_or_none():
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Channel with name '{channel_data.name}' already exists"
                )
        
        # Update channel
        update_data = channel_data.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(channel, field, value)
        
        await db.commit()
        await db.refresh(channel)
        
        # Signal ingest reload
        await signal_ingest_reload(channel.id)
        
        logger.info("Updated channel", channel_id=channel_id)
        
        return ChannelResponse.model_validate(channel)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to update channel", channel_id=channel_id, error=str(e))
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update channel"
        )


@router.delete("/{channel_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_channel(
    channel_id: int,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_authorized_user)
) -> None:
    """Delete a channel."""
    try:
        # Get existing channel
        query = select(Channel).where(Channel.id == channel_id)
        result = await db.execute(query)
        channel = result.scalar_one_or_none()
        
        if not channel:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Channel not found"
            )
        
        # Delete channel
        await db.delete(channel)
        await db.commit()
        
        # Signal ingest reload
        await signal_ingest_reload(channel_id)
        
        logger.info("Deleted channel", channel_id=channel_id)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to delete channel", channel_id=channel_id, error=str(e))
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete channel"
        )
