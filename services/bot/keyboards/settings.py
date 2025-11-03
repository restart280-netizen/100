from __future__ import annotations

from typing import Iterable, Sequence

from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

from services.bot.constants import PAGE_SIZE


def _choice_label(value: str, active: bool, locale_texts: dict[str, str]) -> str:
    flag = "✅" if active else "➕"
    return f"{flag} {locale_texts.get(value, value)}"


def build_settings_menu_keyboard(locale_texts: dict[str, str]) -> InlineKeyboardBuilder:
    builder = InlineKeyboardBuilder()
    builder.button(text=locale_texts["menu_profession_categories"], callback_data="settings:categories:page=1")
    builder.button(text=locale_texts["menu_locations"], callback_data="settings:locations:page=1")
    builder.button(text=locale_texts["menu_salary"], callback_data="settings:salary")
    builder.button(text=locale_texts["menu_employment"], callback_data="settings:employment:page=1")
    builder.button(text=locale_texts["menu_work_format"], callback_data="settings:work_format:page=1")
    builder.button(text=locale_texts["menu_experience"], callback_data="settings:experience:page=1")
    builder.button(text=locale_texts["menu_close"], callback_data="settings:close")
    builder.adjust(1)
    return builder


def build_paginated_keyboard(
    *,
    values: Sequence[str],
    selected: Iterable[str],
    page: int,
    base_callback: str,
    locale_texts: dict[str, str],
    search_enabled: bool = False,
    custom_input_enabled: bool = False,
) -> InlineKeyboardBuilder:
    builder = InlineKeyboardBuilder()
    start = (page - 1) * PAGE_SIZE
    end = start + PAGE_SIZE
    chunk = values[start:end]
    selected_set = set(selected)

    for value in chunk:
        label = _choice_label(value, value in selected_set, locale_texts)
        builder.button(text=label, callback_data=f"{base_callback}:toggle:{value}:{page}")

    has_prev = page > 1
    has_next = end < len(values)

    nav_row: list[InlineKeyboardButton] = []
    if has_prev:
        nav_row.append(InlineKeyboardButton(text=locale_texts["prev_page"], callback_data=f"{base_callback}:page:{page - 1}"))
    if has_next:
        nav_row.append(InlineKeyboardButton(text=locale_texts["next_page"], callback_data=f"{base_callback}:page:{page + 1}"))
    if nav_row:
        builder.row(*nav_row)

    extra_row: list[InlineKeyboardButton] = []
    if search_enabled:
        extra_row.append(InlineKeyboardButton(text=locale_texts["search"], callback_data=f"{base_callback}:search:{page}"))
    if custom_input_enabled:
        extra_row.append(InlineKeyboardButton(text=locale_texts["enter_custom"], callback_data=f"{base_callback}:custom:{page}"))
    if extra_row:
        builder.row(*extra_row)

    builder.button(text=locale_texts["back"], callback_data="settings:menu")
    builder.adjust(1)
    return builder


def build_toggle_keyboard(
    *,
    values: Sequence[str],
    selected: Iterable[str],
    base_callback: str,
    locale_texts: dict[str, str],
) -> InlineKeyboardBuilder:
    builder = InlineKeyboardBuilder()
    selected_set = set(selected)
    for value in values:
        label = _choice_label(value, value in selected_set, locale_texts)
        builder.button(text=label, callback_data=f"{base_callback}:toggle:{value}")
    builder.button(text=locale_texts["back"], callback_data="settings:menu")
    builder.adjust(1)
    return builder


def build_close_keyboard(locale_texts: dict[str, str]) -> InlineKeyboardBuilder:
    builder = InlineKeyboardBuilder()
    builder.button(text=locale_texts["menu_close"], callback_data="settings:close")
    builder.adjust(1)
    return builder
