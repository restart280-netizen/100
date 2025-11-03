from functools import lru_cache

from aiogram.utils.i18n import I18n

from app.config import settings


def get_i18n() -> I18n:
    return I18n(path="localization/locales", default_locale=settings.default_locale, domain="bot")


@lru_cache()
def get_translator():
    return get_i18n().gettext
