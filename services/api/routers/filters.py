"""Filter Templates CRUD router."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete, func

from ..models.database import get_db, FilterTemplate
from ..schemas.filters import (
    FilterTemplateCreate,
    FilterTemplateUpdate,
    FilterTemplateResponse,
    FilterTemplateListResponse
)
from ..core.auth import require_authorized_user
from shared.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(
    prefix="/filters/templates",
    tags=["filter-templates"],
    responses={404: {"description": "Not found"}},
)


@router.get("/", response_model=FilterTemplateListResponse)
async def list_filter_templates(
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(50, ge=1, le=100, description="Page size"),
    role: Optional[str] = Query(None, description="Filter by role"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_authorized_user)
) -> FilterTemplateListResponse:
    """List all filter templates with pagination and filtering."""
    try:
        # Build query
        query = select(FilterTemplate)
        
        # Apply filters
        if role:
            query = query.where(FilterTemplate.role == role)
        if is_active is not None:
            query = query.where(FilterTemplate.is_active == is_active)
        
        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await db.execute(count_query)
        total = total_result.scalar()
        
        # Apply pagination
        offset = (page - 1) * size
        query = query.offset(offset).limit(size)
        
        # Execute query
        result = await db.execute(query)
        templates = result.scalars().all()
        
        logger.info(
            "Listed filter templates",
            page=page,
            size=size,
            total=total,
            role=role,
            is_active=is_active
        )
        
        return FilterTemplateListResponse(
            templates=[FilterTemplateResponse.model_validate(template) for template in templates],
            total=total,
            page=page,
            size=size
        )
        
    except Exception as e:
        logger.error("Failed to list filter templates", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list filter templates"
        )


@router.get("/roles", response_model=List[str])
async def list_roles(
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_authorized_user)
) -> List[str]:
    """List all available roles."""
    try:
        query = select(FilterTemplate.role).distinct()
        result = await db.execute(query)
        roles = [row[0] for row in result.fetchall()]
        
        logger.info("Listed roles", count=len(roles))
        
        return roles
        
    except Exception as e:
        logger.error("Failed to list roles", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list roles"
        )


@router.get("/{template_id}", response_model=FilterTemplateResponse)
async def get_filter_template(
    template_id: int,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_authorized_user)
) -> FilterTemplateResponse:
    """Get a specific filter template by ID."""
    try:
        query = select(FilterTemplate).where(FilterTemplate.id == template_id)
        result = await db.execute(query)
        template = result.scalar_one_or_none()
        
        if not template:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Filter template not found"
            )
        
        logger.info("Retrieved filter template", template_id=template_id)
        
        return FilterTemplateResponse.model_validate(template)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get filter template", template_id=template_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get filter template"
        )


@router.get("/role/{role}", response_model=List[FilterTemplateResponse])
async def get_filter_templates_by_role(
    role: str,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_authorized_user)
) -> List[FilterTemplateResponse]:
    """Get filter templates by role."""
    try:
        query = select(FilterTemplate).where(
            FilterTemplate.role == role,
            FilterTemplate.is_active == True
        )
        result = await db.execute(query)
        templates = result.scalars().all()
        
        logger.info("Retrieved filter templates by role", role=role, count=len(templates))
        
        return [FilterTemplateResponse.model_validate(template) for template in templates]
        
    except Exception as e:
        logger.error("Failed to get filter templates by role", role=role, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get filter templates by role"
        )


@router.post("/", response_model=FilterTemplateResponse, status_code=status.HTTP_201_CREATED)
async def create_filter_template(
    template_data: FilterTemplateCreate,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_authorized_user)
) -> FilterTemplateResponse:
    """Create a new filter template."""
    try:
        # Check if template name already exists
        existing_query = select(FilterTemplate).where(FilterTemplate.name == template_data.name)
        existing_result = await db.execute(existing_query)
        if existing_result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Filter template with name '{template_data.name}' already exists"
            )
        
        # Create new template
        template = FilterTemplate(**template_data.dict())
        db.add(template)
        await db.commit()
        await db.refresh(template)
        
        logger.info("Created filter template", template_id=template.id, name=template.name)
        
        return FilterTemplateResponse.model_validate(template)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to create filter template", error=str(e))
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create filter template"
        )


@router.put("/{template_id}", response_model=FilterTemplateResponse)
async def update_filter_template(
    template_id: int,
    template_data: FilterTemplateUpdate,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_authorized_user)
) -> FilterTemplateResponse:
    """Update a filter template."""
    try:
        # Get existing template
        query = select(FilterTemplate).where(FilterTemplate.id == template_id)
        result = await db.execute(query)
        template = result.scalar_one_or_none()
        
        if not template:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Filter template not found"
            )
        
        # Check if name is being changed and if it conflicts
        if template_data.name and template_data.name != template.name:
            existing_query = select(FilterTemplate).where(FilterTemplate.name == template_data.name)
            existing_result = await db.execute(existing_query)
            if existing_result.scalar_one_or_none():
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Filter template with name '{template_data.name}' already exists"
                )
        
        # Update template
        update_data = template_data.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(template, field, value)
        
        await db.commit()
        await db.refresh(template)
        
        logger.info("Updated filter template", template_id=template_id)
        
        return FilterTemplateResponse.model_validate(template)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to update filter template", template_id=template_id, error=str(e))
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update filter template"
        )


@router.delete("/{template_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_filter_template(
    template_id: int,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_authorized_user)
) -> None:
    """Delete a filter template."""
    try:
        # Get existing template
        query = select(FilterTemplate).where(FilterTemplate.id == template_id)
        result = await db.execute(query)
        template = result.scalar_one_or_none()
        
        if not template:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Filter template not found"
            )
        
        # Delete template
        await db.delete(template)
        await db.commit()
        
        logger.info("Deleted filter template", template_id=template_id)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to delete filter template", template_id=template_id, error=str(e))
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete filter template"
        )
