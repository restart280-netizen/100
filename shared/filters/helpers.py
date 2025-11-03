from typing import List, Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from shared.db.models import Filter, User
from shared.db.repositories.filter import FilterRepository
from shared.db.repositories.user import UserRepository
from shared.schemas.filter import Filter as FilterSchema


class FilterHelpers:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.filter_repository = FilterRepository(session)
        self.user_repository = UserRepository(session)

    async def get_available_templates(self) -> List[Dict[str, Any]]:
        templates = await self.filter_repository.get_templates(limit=1000)
        return [
            {
                "id": t.id,
                "name": t.name,
                "description": self._generate_template_description(t),
                "category_tags": t.category_tags,
                "keywords_preview": t.keywords[:5] if t.keywords else [],
            }
            for t in templates
        ]

    async def get_template_details(self, template_id: int) -> Optional[Dict[str, Any]]:
        template = await self.filter_repository.get_template_by_id(template_id)
        if not template:
            return None
        
        return {
            "id": template.id,
            "name": template.name,
            "keywords": template.keywords,
            "employment_types": template.employment_types,
            "work_schedules": template.work_schedules,
            "work_formats": template.work_formats,
            "seniority_levels": template.seniority_levels,
            "min_salary": template.min_salary,
            "max_salary": template.max_salary,
            "locations": template.locations,
            "category_tags": template.category_tags,
        }

    async def get_user_filter_settings(self, user_id: int) -> List[Dict[str, Any]]:
        filters = await self.filter_repository.get_by_user_id(user_id, limit=1000)
        return [
            {
                "id": f.id,
                "name": f.name,
                "is_active": f.is_active,
                "keywords": f.keywords,
                "work_formats": f.work_formats,
                "seniority_levels": f.seniority_levels,
                "min_salary": f.min_salary,
                "category_tags": f.category_tags,
                "created_at": f.created_at.isoformat() if f.created_at else None,
            }
            for f in filters
        ]

    async def get_active_user_filters(self, user_id: int) -> List[Filter]:
        return await self.filter_repository.get_active_by_user_id(user_id, limit=1000)

    async def assign_template_to_user(self, template_id: int, user_id: int) -> Optional[Filter]:
        return await self.filter_repository.create_from_template(template_id, user_id)

    async def assign_multiple_templates_to_user(
        self, 
        template_ids: List[int], 
        user_id: int
    ) -> List[Filter]:
        created_filters = []
        for template_id in template_ids:
            filter_obj = await self.assign_template_to_user(template_id, user_id)
            if filter_obj:
                created_filters.append(filter_obj)
        return created_filters

    async def get_user_statistics(self, user_id: int) -> Dict[str, Any]:
        filters = await self.filter_repository.get_by_user_id(user_id, limit=1000)
        active_filters = [f for f in filters if f.is_active]
        
        return {
            "total_filters": len(filters),
            "active_filters": len(active_filters),
            "inactive_filters": len(filters) - len(active_filters),
        }

    async def search_templates_by_category(self, category: str) -> List[Dict[str, Any]]:
        templates = await self.filter_repository.get_templates(limit=1000)
        filtered_templates = [
            t for t in templates 
            if t.category_tags and category.lower() in [tag.lower() for tag in t.category_tags]
        ]
        
        return [
            {
                "id": t.id,
                "name": t.name,
                "description": self._generate_template_description(t),
                "category_tags": t.category_tags,
            }
            for t in filtered_templates
        ]

    async def get_templates_by_category(self) -> Dict[str, List[Dict[str, Any]]]:
        templates = await self.filter_repository.get_templates(limit=1000)
        
        categorized = {}
        for template in templates:
            if template.category_tags:
                for tag in template.category_tags:
                    if tag not in categorized:
                        categorized[tag] = []
                    categorized[tag].append({
                        "id": template.id,
                        "name": template.name,
                        "description": self._generate_template_description(template),
                    })
        
        return categorized

    async def deactivate_user_filter(self, filter_id: int, user_id: int) -> bool:
        filter_obj = await self.filter_repository.get_by_id(filter_id)
        if not filter_obj or filter_obj.user_id != user_id:
            return False
        
        await self.filter_repository.deactivate(filter_id)
        return True

    async def activate_user_filter(self, filter_id: int, user_id: int) -> bool:
        filter_obj = await self.filter_repository.get_by_id(filter_id)
        if not filter_obj or filter_obj.user_id != user_id:
            return False
        
        await self.filter_repository.activate(filter_id)
        return True

    async def delete_user_filter(self, filter_id: int, user_id: int) -> bool:
        filter_obj = await self.filter_repository.get_by_id(filter_id)
        if not filter_obj or filter_obj.user_id != user_id:
            return False
        
        return await self.filter_repository.delete_by_id(filter_id)

    def _generate_template_description(self, template: Filter) -> str:
        parts = []
        
        if template.keywords:
            parts.append(f"Keywords: {', '.join(template.keywords[:3])}")
        
        if template.seniority_levels:
            parts.append(f"Levels: {', '.join(template.seniority_levels)}")
        
        if template.work_formats:
            parts.append(f"Format: {', '.join(template.work_formats)}")
        
        return " | ".join(parts) if parts else "Custom filter template"

    async def validate_user_owns_filter(self, filter_id: int, user_id: int) -> bool:
        filter_obj = await self.filter_repository.get_by_id(filter_id)
        return filter_obj is not None and filter_obj.user_id == user_id

    async def get_filters_for_admin(self, user_id: Optional[int] = None) -> List[Dict[str, Any]]:
        if user_id:
            filters = await self.filter_repository.get_by_user_id(user_id, limit=1000)
        else:
            filters = await self.filter_repository.get_all(limit=1000)
        
        return [
            {
                "id": f.id,
                "user_id": f.user_id,
                "name": f.name,
                "is_active": f.is_active,
                "is_template": f.is_template,
                "keywords_count": len(f.keywords) if f.keywords else 0,
                "created_at": f.created_at.isoformat() if f.created_at else None,
            }
            for f in filters
        ]
