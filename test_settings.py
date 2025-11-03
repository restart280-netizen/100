"""
Test script to validate the settings handlers and keyboard builders.
This is a utility script to verify functionality without running the full bot.
"""

from services.bot.constants import (
    EMPLOYMENT_TYPES,
    EXPERIENCE_LEVELS,
    LOCATIONS,
    PROFESSION_CATEGORIES,
    WORK_FORMATS,
)
from services.bot.keyboards.settings import (
    build_paginated_keyboard,
    build_settings_menu_keyboard,
    build_toggle_keyboard,
)

LOCALE_TEXTS_EN = {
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
    "Software Engineering": "Software Engineering",
    "Data Science": "Data Science",
}


def test_settings_menu_keyboard():
    print("Testing settings menu keyboard...")
    keyboard = build_settings_menu_keyboard(LOCALE_TEXTS_EN)
    markup = keyboard.as_markup()
    print(f"  Generated {len(markup.inline_keyboard)} rows")
    print(f"  Total buttons: {sum(len(row) for row in markup.inline_keyboard)}")
    print("  ✅ Settings menu keyboard test passed\n")


def test_paginated_keyboard():
    print("Testing paginated keyboard...")
    keyboard = build_paginated_keyboard(
        values=LOCATIONS,
        selected=["Moscow", "Berlin"],
        page=1,
        base_callback="settings:locations",
        locale_texts=LOCALE_TEXTS_EN,
        search_enabled=True,
        custom_input_enabled=True,
    )
    markup = keyboard.as_markup()
    print(f"  Generated {len(markup.inline_keyboard)} rows")
    print(f"  Total buttons: {sum(len(row) for row in markup.inline_keyboard)}")
    print("  ✅ Paginated keyboard test passed\n")


def test_toggle_keyboard():
    print("Testing toggle keyboard...")
    keyboard = build_toggle_keyboard(
        values=EMPLOYMENT_TYPES,
        selected=["Full-time", "Remote"],
        base_callback="settings:employment",
        locale_texts=LOCALE_TEXTS_EN,
    )
    markup = keyboard.as_markup()
    print(f"  Generated {len(markup.inline_keyboard)} rows")
    print(f"  Total buttons: {sum(len(row) for row in markup.inline_keyboard)}")
    print("  ✅ Toggle keyboard test passed\n")


def test_constants():
    print("Testing constants...")
    print(f"  Profession categories: {len(PROFESSION_CATEGORIES)}")
    print(f"  Locations: {len(LOCATIONS)}")
    print(f"  Employment types: {len(EMPLOYMENT_TYPES)}")
    print(f"  Work formats: {len(WORK_FORMATS)}")
    print(f"  Experience levels: {len(EXPERIENCE_LEVELS)}")
    print("  ✅ Constants test passed\n")


if __name__ == "__main__":
    print("=" * 60)
    print("Running Settings Handler Tests")
    print("=" * 60 + "\n")

    test_constants()
    test_settings_menu_keyboard()
    test_paginated_keyboard()
    test_toggle_keyboard()

    print("=" * 60)
    print("All tests passed! ✅")
    print("=" * 60)
