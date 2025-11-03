from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from shared.db.models import Filter, Vacancy, VacancyMatch
from shared.db.repositories.filter import FilterRepository
from shared.db.repositories.notification import VacancyMatchRepository


class VacancyMatcher:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.filter_repository = FilterRepository(session)
        self.match_repository = VacancyMatchRepository(session)

    def _match_keywords(self, vacancy: Vacancy, filter_obj: Filter) -> Tuple[bool, List[str]]:
        if not filter_obj.keywords:
            return True, []
        
        matched = []
        vacancy_text = " ".join(filter(None, [
            vacancy.title or "",
            vacancy.description or "",
            vacancy.company or "",
        ])).lower()
        
        for keyword in filter_obj.keywords:
            if keyword.lower() in vacancy_text:
                matched.append(keyword)
        
        return len(matched) > 0, matched

    def _match_exclude_keywords(self, vacancy: Vacancy, filter_obj: Filter) -> bool:
        if not filter_obj.exclude_keywords:
            return True
        
        vacancy_text = " ".join(filter(None, [
            vacancy.title or "",
            vacancy.description or "",
            vacancy.company or "",
        ])).lower()
        
        for keyword in filter_obj.exclude_keywords:
            if keyword.lower() in vacancy_text:
                return False
        
        return True

    def _match_employment_types(self, vacancy: Vacancy, filter_obj: Filter) -> bool:
        if not filter_obj.employment_types:
            return True
        if not vacancy.employment_type:
            return False
        return vacancy.employment_type.value in filter_obj.employment_types

    def _match_work_schedules(self, vacancy: Vacancy, filter_obj: Filter) -> bool:
        if not filter_obj.work_schedules:
            return True
        if not vacancy.work_schedule:
            return False
        return vacancy.work_schedule.value in filter_obj.work_schedules

    def _match_work_formats(self, vacancy: Vacancy, filter_obj: Filter) -> bool:
        if not filter_obj.work_formats:
            return True
        if not vacancy.work_format:
            return False
        return vacancy.work_format.value in filter_obj.work_formats

    def _match_seniority(self, vacancy: Vacancy, filter_obj: Filter) -> bool:
        if not filter_obj.seniority_levels:
            return True
        if not vacancy.seniority:
            return False
        return vacancy.seniority.value in filter_obj.seniority_levels

    def _match_salary(self, vacancy: Vacancy, filter_obj: Filter) -> bool:
        if filter_obj.min_salary is not None:
            if vacancy.salary_max is None:
                return False
            if vacancy.salary_max < filter_obj.min_salary:
                return False
        
        if filter_obj.max_salary is not None:
            if vacancy.salary_min is None:
                return False
            if vacancy.salary_min > filter_obj.max_salary:
                return False
        
        return True

    def _match_locations(self, vacancy: Vacancy, filter_obj: Filter) -> bool:
        if not filter_obj.locations:
            return True
        if not vacancy.location:
            return False
        
        vacancy_location = vacancy.location.lower()
        for location in filter_obj.locations:
            if location.lower() in vacancy_location:
                return True
        
        return False

    def _match_category_tags(self, vacancy: Vacancy, filter_obj: Filter) -> bool:
        if not filter_obj.category_tags:
            return True
        
        vacancy_skills = vacancy.skills or []
        if isinstance(vacancy_skills, list):
            vacancy_skills_lower = [str(s).lower() for s in vacancy_skills]
            for tag in filter_obj.category_tags:
                if tag.lower() in vacancy_skills_lower:
                    return True
        
        return False

    def _calculate_match_score(self, matched_criteria: Dict[str, Any], matched_keywords: List[str]) -> int:
        score = 0
        
        if matched_keywords:
            score += len(matched_keywords) * 10
        
        criteria_weights = {
            "employment_type": 5,
            "work_schedule": 5,
            "work_format": 10,
            "seniority": 8,
            "salary": 15,
            "location": 12,
            "category_tags": 7,
        }
        
        for criterion, weight in criteria_weights.items():
            if matched_criteria.get(criterion):
                score += weight
        
        return min(score, 100)

    async def match_vacancy_against_filter(
        self, 
        vacancy: Vacancy, 
        filter_obj: Filter
    ) -> Optional[Dict[str, Any]]:
        if not filter_obj.is_active:
            return None
        
        matched_criteria = {}
        matched_keywords = []
        
        keywords_match, matched_keywords = self._match_keywords(vacancy, filter_obj)
        if not keywords_match:
            return None
        
        if not self._match_exclude_keywords(vacancy, filter_obj):
            return None
        
        if self._match_employment_types(vacancy, filter_obj):
            matched_criteria["employment_type"] = True
        
        if self._match_work_schedules(vacancy, filter_obj):
            matched_criteria["work_schedule"] = True
        
        if self._match_work_formats(vacancy, filter_obj):
            matched_criteria["work_format"] = True
        
        if self._match_seniority(vacancy, filter_obj):
            matched_criteria["seniority"] = True
        
        if self._match_salary(vacancy, filter_obj):
            matched_criteria["salary"] = True
        
        if self._match_locations(vacancy, filter_obj):
            matched_criteria["location"] = True
        
        if self._match_category_tags(vacancy, filter_obj):
            matched_criteria["category_tags"] = True
        
        score = self._calculate_match_score(matched_criteria, matched_keywords)
        
        return {
            "score": score,
            "matched_keywords": matched_keywords,
            "matched_criteria": matched_criteria,
        }

    async def process_vacancy(self, vacancy: Vacancy) -> List[VacancyMatch]:
        active_filters = await self.filter_repository.get_active_filters(limit=1000)
        
        matches = []
        for filter_obj in active_filters:
            match_result = await self.match_vacancy_against_filter(vacancy, filter_obj)
            if match_result:
                existing_match, created = await self.match_repository.create_if_not_exists(
                    vacancy_id=vacancy.id,
                    filter_id=filter_obj.id,
                    score=match_result["score"],
                    matched_keywords=match_result["matched_keywords"],
                    matched_criteria=match_result["matched_criteria"],
                )
                if existing_match:
                    matches.append(existing_match)
        
        return matches

    async def get_unnotified_matches(self, skip: int = 0, limit: int = 100) -> List[VacancyMatch]:
        return await self.match_repository.get_unnotified(skip, limit)

    async def mark_as_notified(self, match_id: int) -> Optional[VacancyMatch]:
        return await self.match_repository.mark_as_notified(match_id)
