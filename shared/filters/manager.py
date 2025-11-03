from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from shared.db.models import Filter
from shared.db.repositories.filter import FilterRepository
from shared.schemas.filter import FilterCreate, FilterUpdate


class FilterManager:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = FilterRepository(session)

    async def create_filter(self, filter_data: FilterCreate) -> Filter:
        filter_obj = Filter(**filter_data.model_dump())
        return await self.repository.create(filter_obj)

    async def get_filter(self, filter_id: int) -> Optional[Filter]:
        return await self.repository.get_by_id(filter_id)

    async def update_filter(self, filter_id: int, filter_data: FilterUpdate) -> Optional[Filter]:
        update_dict = filter_data.model_dump(exclude_unset=True)
        if not update_dict:
            return await self.get_filter(filter_id)
        return await self.repository.update_by_id(filter_id, update_dict)

    async def delete_filter(self, filter_id: int) -> bool:
        return await self.repository.delete_by_id(filter_id)

    async def get_user_filters(self, user_id: int, skip: int = 0, limit: int = 100) -> List[Filter]:
        return await self.repository.get_by_user_id(user_id, skip, limit)

    async def get_active_user_filters(self, user_id: int, skip: int = 0, limit: int = 100) -> List[Filter]:
        return await self.repository.get_active_by_user_id(user_id, skip, limit)

    async def activate_filter(self, filter_id: int) -> Optional[Filter]:
        return await self.repository.activate(filter_id)

    async def deactivate_filter(self, filter_id: int) -> Optional[Filter]:
        return await self.repository.deactivate(filter_id)

    async def get_all_active_filters(self, skip: int = 0, limit: int = 100) -> List[Filter]:
        return await self.repository.get_active_filters(skip, limit)

    async def get_templates(self, skip: int = 0, limit: int = 100) -> List[Filter]:
        return await self.repository.get_templates(skip, limit)

    async def get_template(self, template_id: int) -> Optional[Filter]:
        return await self.repository.get_template_by_id(template_id)

    async def create_filter_from_template(self, template_id: int, user_id: int) -> Optional[Filter]:
        return await self.repository.create_from_template(template_id, user_id)

    async def assign_templates_to_user(self, user_id: int, template_ids: List[int]) -> List[Filter]:
        created_filters = []
        for template_id in template_ids:
            filter_obj = await self.create_filter_from_template(template_id, user_id)
            if filter_obj:
                created_filters.append(filter_obj)
        return created_filters
