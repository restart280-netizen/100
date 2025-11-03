from __future__ import annotations

import re
from typing import Optional

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import async_session_maker
from app.models import Filter, User
from services.bot.constants import (
    EMPLOYMENT_TYPES,
    EXPERIENCE_LEVELS,
    LOCATIONS,
    PROFESSION_CATEGORIES,
    WORK_FORMATS,
)
from services.bot.keyboards.settings import (
    build_close_keyboard,
    build_paginated_keyboard,
    build_settings_menu_keyboard,
    build_toggle_keyboard,
)
from services.bot.states.settings import SettingsState
from services.bot.utils.permissions import require_settings_permission
from services.bot.utils.users import get_or_create_user
from services.matching.reprocess import trigger_match_reprocess

settings_router = Router(name="settings")

LOCALES = {
    "en": {
        "settings_title": "⚙️ Settings",
        "settings_message": "Adjust your job search filters:",
        "menu_profession_categories": "👨‍💻 Profession Categories",
        "menu_locations": "📍 Locations",
        "menu_salary": "💰 Salary Floor",
        "menu_employment": "📄 Employment Type",
        "menu_work_format": "🏠 Work Format",
        "menu_experience": "📊 Experience Level",
        "menu_close": "✖️ Close",
        "prev_page": "⬅️ Previous",
        "next_page": "➡️ Next",
        "back": "🔙 Back to Settings",
        "search": "🔍 Search",
        "enter_custom": "✏️ Enter Custom",
        "saved": "✅ Saved!",
        "permission_denied": "❌ You don't have permission to access settings.",
        "profession_categories": "Select profession categories:",
        "locations": "Select locations:",
        "salary_floor": "💰 Current salary floor: {value}\n\nEnter new salary floor (number) or press Back:",
        "employment_types": "Select employment types:",
        "work_formats": "Select work formats:",
        "experience_levels": "Select experience levels:",
        "salary_invalid": "❌ Invalid salary. Please enter a positive number.",
        "salary_updated": "✅ Salary floor updated to: {value}",
        "search_prompt": "🔍 Enter search query:",
        "custom_location_prompt": "✏️ Enter custom location:",
        "location_added": "✅ Location '{value}' added!",
        "location_search_no_results": "❌ No results found for '{query}'.",
        "location_search_results": "Search results for '{query}':",
        "Software Engineering": "Software Engineering",
        "Data Science": "Data Science",
        "Product Management": "Product Management",
        "Design": "Design",
        "Quality Assurance": "Quality Assurance",
        "DevOps": "DevOps",
        "Human Resources": "Human Resources",
        "Sales": "Sales",
        "Marketing": "Marketing",
        "Full-time": "Full-time",
        "Part-time": "Part-time",
        "Contract": "Contract",
        "Internship": "Internship",
        "Temporary": "Temporary",
        "On-site": "On-site",
        "Hybrid": "Hybrid",
        "Remote": "Remote",
        "Entry": "Entry",
        "Junior": "Junior",
        "Mid": "Mid",
        "Senior": "Senior",
        "Lead": "Lead",
    },
    "ru": {
        "settings_title": "⚙️ Настройки",
        "settings_message": "Настройте фильтры поиска работы:",
        "menu_profession_categories": "👨‍💻 Категории профессий",
        "menu_locations": "📍 Локации",
        "menu_salary": "💰 Минимальная зарплата",
        "menu_employment": "📄 Тип занятости",
        "menu_work_format": "🏠 Формат работы",
        "menu_experience": "📊 Уровень опыта",
        "menu_close": "✖️ Закрыть",
        "prev_page": "⬅️ Назад",
        "next_page": "➡️ Вперед",
        "back": "🔙 Назад к настройкам",
        "search": "🔍 Поиск",
        "enter_custom": "✏️ Ввести вручную",
        "saved": "✅ Сохранено!",
        "permission_denied": "❌ У вас нет доступа к настройкам.",
        "profession_categories": "Выберите категории профессий:",
        "locations": "Выберите локации:",
        "salary_floor": "💰 Текущая минимальная зарплата: {value}\n\nВведите новую зарплату (число) или нажмите Назад:",
        "employment_types": "Выберите типы занятости:",
        "work_formats": "Выберите форматы работы:",
        "experience_levels": "Выберите уровни опыта:",
        "salary_invalid": "❌ Неверная зарплата. Введите положительное число.",
        "salary_updated": "✅ Минимальная зарплата обновлена на: {value}",
        "search_prompt": "🔍 Введите запрос для поиска:",
        "custom_location_prompt": "✏️ Введите произвольную локацию:",
        "location_added": "✅ Локация '{value}' добавлена!",
        "location_search_no_results": "❌ Ничего не найдено по запросу '{query}'.",
        "location_search_results": "Результаты поиска по запросу '{query}':",
        "Software Engineering": "Разработка ПО",
        "Data Science": "Наука о данных",
        "Product Management": "Продуктовый менеджмент",
        "Design": "Дизайн",
        "Quality Assurance": "Тестирование",
        "DevOps": "DevOps",
        "Human Resources": "HR",
        "Sales": "Продажи",
        "Marketing": "Маркетинг",
        "Full-time": "Полная занятость",
        "Part-time": "Частичная занятость",
        "Contract": "Контракт",
        "Internship": "Стажировка",
        "Temporary": "Временная",
        "On-site": "В офисе",
        "Hybrid": "Гибридный",
        "Remote": "Удаленно",
        "Entry": "Начальный",
        "Junior": "Младший",
        "Mid": "Средний",
        "Senior": "Старший",
        "Lead": "Ведущий",
    },
}


def get_locale_texts(language_code: str) -> dict[str, str]:
    return LOCALES.get(language_code, LOCALES["en"])


async def get_user_and_filter(session: AsyncSession, telegram_id: int) -> tuple[User, Filter]:
    from sqlalchemy.orm import selectinload

    result = await session.execute(select(User).where(User.telegram_id == telegram_id).options(selectinload(User.filter)))
    user: Optional[User] = result.scalar_one_or_none()
    if not user or not user.filter:
        raise ValueError("User or filter not found")
    return user, user.filter


@settings_router.message(Command("settings"))
async def cmd_settings(message: Message) -> None:
    if not await require_settings_permission(message):
        await message.answer(LOCALES["en"]["permission_denied"])
        return

    async with async_session_maker() as session:
        user = await get_or_create_user(session, message.from_user)
        await session.commit()

    locale_texts = get_locale_texts(user.language_code)
    keyboard = build_settings_menu_keyboard(locale_texts)
    await message.answer(locale_texts["settings_message"], reply_markup=keyboard.as_markup())


@settings_router.callback_query(F.data == "settings:menu")
async def settings_menu_callback(callback: CallbackQuery) -> None:
    if not await require_settings_permission(callback):
        await callback.answer(LOCALES["en"]["permission_denied"], show_alert=True)
        return

    async with async_session_maker() as session:
        user, _ = await get_user_and_filter(session, callback.from_user.id)

    locale_texts = get_locale_texts(user.language_code)
    keyboard = build_settings_menu_keyboard(locale_texts)
    await callback.message.edit_text(locale_texts["settings_message"], reply_markup=keyboard.as_markup())
    await callback.answer()


@settings_router.callback_query(F.data == "settings:close")
async def settings_close_callback(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.delete()
    await callback.answer()


@settings_router.callback_query(F.data.startswith("settings:categories:"))
async def settings_categories_callback(callback: CallbackQuery, state: FSMContext) -> None:
    if not await require_settings_permission(callback):
        await callback.answer(LOCALES["en"]["permission_denied"], show_alert=True)
        return

    await state.clear()
    data = callback.data
    match = re.search(r"page=(\d+)", data)
    page = int(match.group(1)) if match else 1

    answered = False
    async with async_session_maker() as session:
        user, filter_ = await get_user_and_filter(session, callback.from_user.id)
        locale_texts = get_locale_texts(user.language_code)

        if ":toggle:" in data:
            toggle_value = data.split(":toggle:")[1].split(":")[0]
            current_categories = list(filter_.profession_categories or [])
            if toggle_value in current_categories:
                current_categories.remove(toggle_value)
            else:
                current_categories.append(toggle_value)
            filter_.profession_categories = current_categories
            await session.commit()
            await trigger_match_reprocess(user.telegram_id)
            await callback.answer(locale_texts["saved"], show_alert=False)
            answered = True

        selected = filter_.profession_categories or []

    keyboard = build_paginated_keyboard(
        values=PROFESSION_CATEGORIES,
        selected=selected,
        page=page,
        base_callback="settings:categories",
        locale_texts=locale_texts,
        search_enabled=False,
        custom_input_enabled=False,
    )
    await callback.message.edit_text(locale_texts["profession_categories"], reply_markup=keyboard.as_markup())
    if not answered:
        await callback.answer()


@settings_router.callback_query(F.data.startswith("settings:locations:"))
async def settings_locations_callback(callback: CallbackQuery, state: FSMContext) -> None:
    if not await require_settings_permission(callback):
        await callback.answer(LOCALES["en"]["permission_denied"], show_alert=True)
        return

    data = callback.data
    match = re.search(r"page=(\d+)|page:(\d+)", data)
    page = int(match.group(1) or match.group(2)) if match else 1

    answered = False
    async with async_session_maker() as session:
        user, filter_ = await get_user_and_filter(session, callback.from_user.id)
        locale_texts = get_locale_texts(user.language_code)

        if ":toggle:" in data:
            toggle_value = data.split(":toggle:")[1].split(":")[0]
            current_locations = list(filter_.locations or [])
            if toggle_value in current_locations:
                current_locations.remove(toggle_value)
            else:
                current_locations.append(toggle_value)
            filter_.locations = current_locations
            await session.commit()
            await trigger_match_reprocess(user.telegram_id)
            await callback.answer(locale_texts["saved"], show_alert=False)
            answered = True
            await state.clear()
        elif ":search:" in data:
            await state.set_state(SettingsState.waiting_for_location_search)
            await state.update_data(return_page=page)
            await callback.message.edit_text(locale_texts["search_prompt"], reply_markup=build_close_keyboard(locale_texts).as_markup())
            await callback.answer()
            return
        elif ":custom:" in data:
            await state.set_state(SettingsState.waiting_for_custom_location)
            await state.update_data(return_page=page)
            await callback.message.edit_text(locale_texts["custom_location_prompt"], reply_markup=build_close_keyboard(locale_texts).as_markup())
            await callback.answer()
            return

        selected = filter_.locations or []
        values = list(LOCATIONS)
        for value in selected:
            if value not in values:
                values.append(value)

    keyboard = build_paginated_keyboard(
        values=values,
        selected=selected,
        page=page,
        base_callback="settings:locations",
        locale_texts=locale_texts,
        search_enabled=True,
        custom_input_enabled=True,
    )
    await callback.message.edit_text(locale_texts["locations"], reply_markup=keyboard.as_markup())
    if not answered:
        await callback.answer()


@settings_router.message(StateFilter(SettingsState.waiting_for_location_search))
async def process_location_search(message: Message, state: FSMContext) -> None:
    query = message.text.strip().lower()
    data = await state.get_data()
    page = data.get("return_page", 1)

    async with async_session_maker() as session:
        user, filter_ = await get_user_and_filter(session, message.from_user.id)
        locale_texts = get_locale_texts(user.language_code)
        selected = filter_.locations or []

    values = list(LOCATIONS)
    for value in selected:
        if value not in values:
            values.append(value)

    matches = [loc for loc in values if query in loc.lower()]
    if not matches:
        await message.answer(locale_texts["location_search_no_results"].format(query=query))
        keyboard = build_paginated_keyboard(
            values=values,
            selected=selected,
            page=page,
            base_callback="settings:locations",
            locale_texts=locale_texts,
            search_enabled=True,
            custom_input_enabled=True,
        )
        await message.answer(locale_texts["locations"], reply_markup=keyboard.as_markup())
        await state.clear()
        return

    keyboard = build_paginated_keyboard(
        values=matches,
        selected=selected,
        page=1,
        base_callback="settings:locations",
        locale_texts=locale_texts,
        search_enabled=True,
        custom_input_enabled=True,
    )
    await message.answer(locale_texts["location_search_results"].format(query=query), reply_markup=keyboard.as_markup())
    await state.clear()


@settings_router.message(StateFilter(SettingsState.waiting_for_custom_location))
async def process_custom_location(message: Message, state: FSMContext) -> None:
    location = message.text.strip()
    data = await state.get_data()
    page = data.get("return_page", 1)

    async with async_session_maker() as session:
        user, filter_ = await get_user_and_filter(session, message.from_user.id)
        locale_texts = get_locale_texts(user.language_code)

        current_locations = list(filter_.locations or [])
        if location not in current_locations:
            current_locations.append(location)
            filter_.locations = current_locations
            await session.commit()
            await trigger_match_reprocess(user.telegram_id)

    await message.answer(locale_texts["location_added"].format(value=location))

    values = list(LOCATIONS)
    for value in current_locations:
        if value not in values:
            values.append(value)

    keyboard = build_paginated_keyboard(
        values=values,
        selected=current_locations,
        page=page,
        base_callback="settings:locations",
        locale_texts=locale_texts,
        search_enabled=True,
        custom_input_enabled=True,
    )
    await message.answer(locale_texts["locations"], reply_markup=keyboard.as_markup())
    await state.clear()


@settings_router.callback_query(F.data == "settings:salary")
async def settings_salary_callback(callback: CallbackQuery, state: FSMContext) -> None:
    if not await require_settings_permission(callback):
        await callback.answer(LOCALES["en"]["permission_denied"], show_alert=True)
        return

    async with async_session_maker() as session:
        user, filter_ = await get_user_and_filter(session, callback.from_user.id)
        locale_texts = get_locale_texts(user.language_code)
        current_salary = filter_.salary_floor or 0

    await state.set_state(SettingsState.waiting_for_salary_input)
    keyboard = build_close_keyboard(locale_texts)
    await callback.message.edit_text(
        locale_texts["salary_floor"].format(value=current_salary),
        reply_markup=keyboard.as_markup(),
    )
    await callback.answer()


@settings_router.message(StateFilter(SettingsState.waiting_for_salary_input))
async def process_salary_input(message: Message, state: FSMContext) -> None:
    try:
        salary = int(message.text.strip())
        if salary < 0:
            raise ValueError("Negative salary")
    except (ValueError, AttributeError):
        async with async_session_maker() as session:
            user, _ = await get_user_and_filter(session, message.from_user.id)
            locale_texts = get_locale_texts(user.language_code)
        await message.answer(locale_texts["salary_invalid"])
        return

    async with async_session_maker() as session:
        user, filter_ = await get_user_and_filter(session, message.from_user.id)
        locale_texts = get_locale_texts(user.language_code)
        filter_.salary_floor = salary
        await session.commit()
        await trigger_match_reprocess(user.telegram_id)

    await message.answer(locale_texts["salary_updated"].format(value=salary))
    keyboard = build_settings_menu_keyboard(locale_texts)
    await message.answer(locale_texts["settings_message"], reply_markup=keyboard.as_markup())
    await state.clear()


@settings_router.callback_query(F.data.startswith("settings:employment:"))
async def settings_employment_callback(callback: CallbackQuery, state: FSMContext) -> None:
    if not await require_settings_permission(callback):
        await callback.answer(LOCALES["en"]["permission_denied"], show_alert=True)
        return

    await state.clear()
    data = callback.data
    match = re.search(r"page=(\d+)", data)
    page = int(match.group(1)) if match else 1

    answered = False
    async with async_session_maker() as session:
        user, filter_ = await get_user_and_filter(session, callback.from_user.id)
        locale_texts = get_locale_texts(user.language_code)

        if ":toggle:" in data:
            toggle_value = data.split(":toggle:")[1].split(":")[0]
            current_types = list(filter_.employment_types or [])
            if toggle_value in current_types:
                current_types.remove(toggle_value)
            else:
                current_types.append(toggle_value)
            filter_.employment_types = current_types
            await session.commit()
            await trigger_match_reprocess(user.telegram_id)
            await callback.answer(locale_texts["saved"], show_alert=False)
            answered = True

        selected = filter_.employment_types or []

    keyboard = build_toggle_keyboard(
        values=EMPLOYMENT_TYPES,
        selected=selected,
        base_callback="settings:employment",
        locale_texts=locale_texts,
    )
    await callback.message.edit_text(locale_texts["employment_types"], reply_markup=keyboard.as_markup())
    if not answered:
        await callback.answer()


@settings_router.callback_query(F.data.startswith("settings:work_format:"))
async def settings_work_format_callback(callback: CallbackQuery, state: FSMContext) -> None:
    if not await require_settings_permission(callback):
        await callback.answer(LOCALES["en"]["permission_denied"], show_alert=True)
        return

    await state.clear()
    data = callback.data
    match = re.search(r"page=(\d+)", data)
    page = int(match.group(1)) if match else 1

    answered = False
    async with async_session_maker() as session:
        user, filter_ = await get_user_and_filter(session, callback.from_user.id)
        locale_texts = get_locale_texts(user.language_code)

        if ":toggle:" in data:
            toggle_value = data.split(":toggle:")[1].split(":")[0]
            current_formats = list(filter_.work_formats or [])
            if toggle_value in current_formats:
                current_formats.remove(toggle_value)
            else:
                current_formats.append(toggle_value)
            filter_.work_formats = current_formats
            await session.commit()
            await trigger_match_reprocess(user.telegram_id)
            await callback.answer(locale_texts["saved"], show_alert=False)
            answered = True

        selected = filter_.work_formats or []

    keyboard = build_toggle_keyboard(
        values=WORK_FORMATS,
        selected=selected,
        base_callback="settings:work_format",
        locale_texts=locale_texts,
    )
    await callback.message.edit_text(locale_texts["work_formats"], reply_markup=keyboard.as_markup())
    if not answered:
        await callback.answer()


@settings_router.callback_query(F.data.startswith("settings:experience:"))
async def settings_experience_callback(callback: CallbackQuery, state: FSMContext) -> None:
    if not await require_settings_permission(callback):
        await callback.answer(LOCALES["en"]["permission_denied"], show_alert=True)
        return

    await state.clear()
    data = callback.data
    match = re.search(r"page=(\d+)", data)
    page = int(match.group(1)) if match else 1

    answered = False
    async with async_session_maker() as session:
        user, filter_ = await get_user_and_filter(session, callback.from_user.id)
        locale_texts = get_locale_texts(user.language_code)

        if ":toggle:" in data:
            toggle_value = data.split(":toggle:")[1].split(":")[0]
            current_levels = list(filter_.experience_levels or [])
            if toggle_value in current_levels:
                current_levels.remove(toggle_value)
            else:
                current_levels.append(toggle_value)
            filter_.experience_levels = current_levels
            await session.commit()
            await trigger_match_reprocess(user.telegram_id)
            await callback.answer(locale_texts["saved"], show_alert=False)
            answered = True

        selected = filter_.experience_levels or []

    keyboard = build_toggle_keyboard(
        values=EXPERIENCE_LEVELS,
        selected=selected,
        base_callback="settings:experience",
        locale_texts=locale_texts,
    )
    await callback.message.edit_text(locale_texts["experience_levels"], reply_markup=keyboard.as_markup())
    if not answered:
        await callback.answer()
