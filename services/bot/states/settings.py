from aiogram.fsm.state import State, StatesGroup


class SettingsState(StatesGroup):
    waiting_for_salary_input = State()
    waiting_for_location_search = State()
    waiting_for_custom_location = State()
