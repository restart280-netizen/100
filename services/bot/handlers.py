"""Bot command and callback handlers."""

from typing import Dict, Any
from aiogram import F, Router
from aiogram.types import Message, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.enums import ParseMode
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

from .models import User, UserSession, FilterTemplate, VacancyMatch
from .config import bot_settings
from shared.logging import get_logger

logger = get_logger(__name__)

# Create router
router = Router()


# Command Handlers
@router.message(F.text == "/start")
async def start_command(message: Message, user: User, db_session: AsyncSession) -> None:
    """Handle /start command - register user and send onboarding."""
    try:
        # Get default filter template
        result = await db_session.execute(
            select(FilterTemplate).where(
                FilterTemplate.is_default == True,
                FilterTemplate.is_active == True
            )
        )
        default_template = result.scalar_one_or_none()
        
        if default_template and not user.filter_template_id:
            # Assign default filter template
            user.filter_template_id = default_template.id
            await db_session.commit()
            
            template_info = f"\n🔧 *Default filter:* {default_template.name}"
        else:
            template_info = ""
        
        # Create onboarding keyboard
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="📋 Help", callback_data="help"),
                InlineKeyboardButton(text="🔔 Notifications", callback_data="notifications")
            ],
            [
                InlineKeyboardButton(text="⚙️ Settings", callback_data="settings"),
                InlineKeyboardButton(text="📊 Stats", callback_data="stats")
            ]
        ])
        
        welcome_text = (
            f"👋 Welcome, {user.first_name or 'User'}!\n\n"
            f"I'm your personal vacancy notification bot. "
            f"I'll help you stay updated with relevant job opportunities.{template_info}\n\n"
            f"Use the buttons below to get started or type /help for available commands."
        )
        
        await message.answer(
            welcome_text,
            reply_markup=keyboard,
            parse_mode=ParseMode.MARKDOWN
        )
        
        logger.info(
            "Start command processed",
            user_id=user.telegram_id,
            username=user.username
        )
        
    except Exception as e:
        logger.error(
            "Error in start command",
            error=str(e),
            user_id=user.telegram_id
        )
        await message.answer("❌ An error occurred. Please try again.")


@router.message(F.text == "/help")
async def help_command(message: Message, user: User) -> None:
    """Handle /help command."""
    help_text = (
        "🤖 *Bot Commands*\n\n"
        "• `/start` - Start using the bot and get onboarding\n"
        "• `/help` - Show this help message\n"
        "• `/notifications` - Toggle notifications or send test\n"
        "• `/settings` - Configure your preferences\n"
        "• `/stats` - View your statistics\n\n"
        "📝 *Features*\n"
        "• 🔔 Real-time vacancy notifications\n"
        "• 🎯 Personalized job matching\n"
        "• 📊 Statistics and insights\n"
        "• ⚙️ Customizable filters\n\n"
        "❓ *Need help?* Contact an administrator."
    )
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🔔 Toggle Notifications", callback_data="notifications"),
            InlineKeyboardButton(text="⚙️ Settings", callback_data="settings")
        ]
    ])
    
    await message.answer(help_text, reply_markup=keyboard, parse_mode=ParseMode.MARKDOWN)


@router.message(F.text == "/notifications")
async def notifications_command(message: Message, user: User, db_session: AsyncSession) -> None:
    """Handle /notifications command."""
    status = "🟢 Enabled" if user.notifications_enabled else "🔴 Disabled"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="🔔 Toggle Notifications" if not user.notifications_enabled else "🔕 Disable Notifications",
                callback_data="toggle_notifications"
            ),
            InlineKeyboardButton(text="📧 Send Test", callback_data="test_notification")
        ],
        [
            InlineKeyboardButton(text="⬅️ Back", callback_data="help")
        ]
    ])
    
    text = (
        f"🔔 *Notification Settings*\n\n"
        f"Status: {status}\n\n"
        f"Choose an action below:"
    )
    
    await message.answer(text, reply_markup=keyboard, parse_mode=ParseMode.MARKDOWN)


@router.message(F.text == "/settings")
async def settings_command(message: Message, user: User, db_session: AsyncSession) -> None:
    """Handle /settings command."""
    # Get user's filter template
    result = await db_session.execute(
        select(FilterTemplate).where(FilterTemplate.id == user.filter_template_id)
    )
    template = result.scalar_one_or_none()
    
    template_name = template.name if template else "None"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🎯 Change Filter", callback_data="change_filter"),
            InlineKeyboardButton(text="🔔 Notifications", callback_data="notifications")
        ],
        [
            InlineKeyboardButton(text="📊 Stats", callback_data="stats"),
            InlineKeyboardButton(text="⬅️ Back", callback_data="help")
        ]
    ])
    
    text = (
        f"⚙️ *Settings*\n\n"
        f"👤 *User:* {user.first_name or 'N/A'}\n"
        f"🎯 *Filter Template:* {template_name}\n"
        f"🔔 *Notifications:* {'Enabled' if user.notifications_enabled else 'Disabled'}\n\n"
        f"Choose an option below:"
    )
    
    await message.answer(text, reply_markup=keyboard, parse_mode=ParseMode.MARKDOWN)


@router.message(F.text == "/stats")
async def stats_command(message: Message, user: User, db_session: AsyncSession) -> None:
    """Handle /stats command."""
    # Get vacancy match stats
    from sqlalchemy import func
    
    result = await db_session.execute(
        select(
            func.count(VacancyMatch.id).label('total'),
            func.sum(func.case((VacancyMatch.status == 'sent', 1), else_=0)).label('sent'),
            func.sum(func.case((VacancyMatch.status == 'pending', 1), else_=0)).label('pending')
        ).where(VacancyMatch.user_id == user.id)
    )
    stats = result.first()
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🔄 Refresh", callback_data="stats"),
            InlineKeyboardButton(text="⬅️ Back", callback_data="help")
        ]
    ])
    
    text = (
        f"📊 *Your Statistics*\n\n"
        f"📨 *Total Matches:* {stats.total or 0}\n"
        f"✅ *Sent:* {stats.sent or 0}\n"
        f"⏳ *Pending:* {stats.pending or 0}\n\n"
        f"👤 *Account Info*\n"
        f"🆔 *Telegram ID:* `{user.telegram_id}`\n"
        f"📅 *Joined:* {user.created_at.strftime('%Y-%m-%d') if user.created_at else 'N/A'}\n"
        f"🔔 *Notifications:* {'Enabled' if user.notifications_enabled else 'Disabled'}"
    )
    
    await message.answer(text, reply_markup=keyboard, parse_mode=ParseMode.MARKDOWN)


# Callback Handlers
@router.callback_query(F.data == "help")
async def help_callback(callback: CallbackQuery) -> None:
    """Handle help callback."""
    await callback.answer()
    await help_command(callback.message, callback.from_user)


@router.callback_query(F.data == "notifications")
async def notifications_callback(callback: CallbackQuery, user: User, db_session: AsyncSession) -> None:
    """Handle notifications callback."""
    await callback.answer()
    await notifications_command(callback.message, user, db_session)


@router.callback_query(F.data == "toggle_notifications")
async def toggle_notifications_callback(callback: CallbackQuery, user: User, db_session: AsyncSession) -> None:
    """Handle toggle notifications callback."""
    try:
        user.notifications_enabled = not user.notifications_enabled
        await db_session.commit()
        
        status = "🟢 Enabled" if user.notifications_enabled else "🔴 Disabled"
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="📧 Send Test", callback_data="test_notification"),
                InlineKeyboardButton(text="⬅️ Back", callback_data="notifications")
            ]
        ])
        
        text = f"🔔 Notifications {status}\n\nChoose an action below:"
        
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode=ParseMode.MARKDOWN)
        await callback.answer(f"Notifications {status.lower()}")
        
    except Exception as e:
        logger.error(
            "Error toggling notifications",
            error=str(e),
            user_id=user.telegram_id
        )
        await callback.answer("❌ Error occurred", show_alert=True)


@router.callback_query(F.data == "test_notification")
async def test_notification_callback(callback: CallbackQuery, user: User) -> None:
    """Handle test notification callback."""
    try:
        test_vacancy = {
            "title": "Senior Python Developer",
            "company": "Tech Company",
            "location": "Remote",
            "salary": "$120,000 - $180,000",
            "description": "We're looking for an experienced Python developer...",
            "url": "https://example.com/job/123",
            "match_score": 95
        }
        
        await send_vacancy_notification(callback.message.chat.id, test_vacancy)
        await callback.answer("✅ Test notification sent!")
        
    except Exception as e:
        logger.error(
            "Error sending test notification",
            error=str(e),
            user_id=user.telegram_id
        )
        await callback.answer("❌ Failed to send test notification", show_alert=True)


@router.callback_query(F.data == "settings")
async def settings_callback(callback: CallbackQuery, user: User, db_session: AsyncSession) -> None:
    """Handle settings callback."""
    await callback.answer()
    await settings_command(callback.message, user, db_session)


@router.callback_query(F.data == "stats")
async def stats_callback(callback: CallbackQuery, user: User, db_session: AsyncSession) -> None:
    """Handle stats callback."""
    await callback.answer()
    await stats_command(callback.message, user, db_session)


@router.callback_query(F.data == "change_filter")
async def change_filter_callback(callback: CallbackQuery, user: User, db_session: AsyncSession) -> None:
    """Handle change filter callback."""
    try:
        # Get available filter templates
        result = await db_session.execute(
            select(FilterTemplate).where(FilterTemplate.is_active == True)
        )
        templates = result.scalars().all()
        
        if not templates:
            await callback.answer("No filter templates available", show_alert=True)
            return
        
        # Create keyboard with templates
        keyboard_buttons = []
        for template in templates:
            is_current = "✅ " if template.id == user.filter_template_id else ""
            keyboard_buttons.append([
                InlineKeyboardButton(
                    text=f"{is_current}{template.name} ({template.role})",
                    callback_data=f"select_filter_{template.id}"
                )
            ])
        
        keyboard_buttons.append([InlineKeyboardButton(text="⬅️ Back", callback_data="settings")])
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
        
        text = (
            "🎯 *Select Filter Template*\n\n"
            "Choose a filter template that matches your role:\n\n"
            "✅ = Currently selected"
        )
        
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode=ParseMode.MARKDOWN)
        await callback.answer()
        
    except Exception as e:
        logger.error(
            "Error changing filter",
            error=str(e),
            user_id=user.telegram_id
        )
        await callback.answer("❌ Error occurred", show_alert=True)


@router.callback_query(F.data.startswith("select_filter_"))
async def select_filter_callback(callback: CallbackQuery, user: User, db_session: AsyncSession) -> None:
    """Handle filter selection callback."""
    try:
        filter_id = int(callback.data.split("_")[-1])
        
        # Update user's filter template
        user.filter_template_id = filter_id
        await db_session.commit()
        
        # Get selected template
        result = await db_session.execute(
            select(FilterTemplate).where(FilterTemplate.id == filter_id)
        )
        template = result.scalar_one_or_none()
        
        if template:
            await callback.answer(f"✅ Filter updated to: {template.name}")
            await settings_callback(callback, user, db_session)
        else:
            await callback.answer("❌ Filter not found", show_alert=True)
            
    except Exception as e:
        logger.error(
            "Error selecting filter",
            error=str(e),
            user_id=user.telegram_id
        )
        await callback.answer("❌ Error occurred", show_alert=True)


async def send_vacancy_notification(chat_id: int, vacancy_data: Dict[str, Any]) -> None:
    """Send formatted vacancy notification."""
    from aiogram import Bot
    
    bot = Bot.get_current()
    
    # Format vacancy details
    title = vacancy_data.get("title", "Unknown Position")
    company = vacancy_data.get("company", "Unknown Company")
    location = vacancy_data.get("location", "Not specified")
    salary = vacancy_data.get("salary", "Not specified")
    description = vacancy_data.get("description", "")[:200] + "..." if len(vacancy_data.get("description", "")) > 200 else vacancy_data.get("description", "")
    url = vacancy_data.get("url", "#")
    match_score = vacancy_data.get("match_score", 0)
    
    # Create message
    text = (
        f"🎯 *New Vacancy Match*\n\n"
        f"📌 *{title}*\n"
        f"🏢 {company}\n"
        f"📍 {location}\n"
        f"💰 {salary}\n"
        f"🎯 Match Score: {match_score}%\n\n"
        f"📝 *Description:*\n{description}\n\n"
        f"[🔗 View Job]({url})"
    )
    
    # Create keyboard
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🔗 View Job", url=url),
            InlineKeyboardButton(text="🔔 Mute", callback_data="mute_notifications")
        ],
        [
            InlineKeyboardButton(text="⚙️ Settings", callback_data="settings")
        ]
    ])
    
    await bot.send_message(
        chat_id=chat_id,
        text=text,
        reply_markup=keyboard,
        parse_mode=ParseMode.MARKDOWN,
        disable_web_page_preview=False
    )


# Default message handler
@router.message()
async def default_message_handler(message: Message, user: User) -> None:
    """Handle unknown messages."""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📋 Help", callback_data="help"),
            InlineKeyboardButton(text="⚙️ Settings", callback_data="settings")
        ]
    ])
    
    await message.answer(
        "🤔 I didn't understand that. Use /help to see available commands.",
        reply_markup=keyboard
    )