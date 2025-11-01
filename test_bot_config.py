#!/usr/bin/env python3
"""Simple test to verify bot configuration."""

import os
import sys

# Add the project root to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_bot_config():
    """Test bot configuration loading."""
    try:
        from services.bot.config import bot_settings, BotSettings
        print("✅ Bot configuration loaded successfully")
        
        # Test default values
        print(f"✅ Service name: {bot_settings.service_name}")
        print(f"✅ Polling timeout: {bot_settings.polling_timeout}")
        print(f"✅ Rate limit enabled: {bot_settings.rate_limit_enabled}")
        
        # Test with environment variables
        os.environ['TELEGRAM_BOT_TOKEN'] = 'test-token'
        os.environ['TELEGRAM_ADMIN_IDS'] = '123456789,987654321'
        
        test_settings = BotSettings()
        assert test_settings.bot_token == 'test-token'
        assert test_settings.admin_ids == [123456789, 987654321]
        print("✅ Environment variable configuration works")
        
        return True
        
    except Exception as e:
        print(f"❌ Bot configuration test failed: {e}")
        return False

def test_bot_models():
    """Test bot models can be imported."""
    try:
        from services.bot.models import User, FilterTemplate, VacancyMatch, UserSession
        print("✅ Bot models imported successfully")
        
        # Test model creation (without database)
        user = User(
            telegram_id=123456789,
            username="testuser",
            first_name="Test"
        )
        assert user.telegram_id == 123456789
        assert user.username == "testuser"
        print("✅ User model creation works")
        
        return True
        
    except Exception as e:
        print(f"❌ Bot models test failed: {e}")
        return False

def test_bot_handlers():
    """Test bot handlers can be imported."""
    try:
        from services.bot.handlers import router
        print("✅ Bot handlers imported successfully")
        
        # Test router exists
        assert router is not None
        print("✅ Handler router created successfully")
        
        return True
        
    except Exception as e:
        print(f"❌ Bot handlers test failed: {e}")
        return False

def test_bot_middleware():
    """Test bot middleware can be imported."""
    try:
        from services.bot.middleware import (
            DatabaseMiddleware,
            UserMiddleware,
            RateLimitMiddleware,
            ErrorHandlingMiddleware
        )
        print("✅ Bot middleware imported successfully")
        
        # Test middleware creation
        db_middleware = DatabaseMiddleware()
        user_middleware = UserMiddleware()
        rate_limit_middleware = RateLimitMiddleware()
        error_middleware = ErrorHandlingMiddleware()
        
        assert db_middleware is not None
        assert user_middleware is not None
        assert rate_limit_middleware is not None
        assert error_middleware is not None
        print("✅ Middleware instances created successfully")
        
        return True
        
    except Exception as e:
        print(f"❌ Bot middleware test failed: {e}")
        return False

def test_bot_notifications():
    """Test bot notification system can be imported."""
    try:
        from services.bot.notifications import NotificationDispatcher, NotificationQueue
        print("✅ Bot notification system imported successfully")
        
        return True
        
    except Exception as e:
        print(f"❌ Bot notification system test failed: {e}")
        return False

def test_bot_main():
    """Test bot main can be imported."""
    try:
        from services.bot.main import TelegramBot, bot_app
        print("✅ Bot main imported successfully")
        
        # Test bot app exists
        assert bot_app is not None
        print("✅ Bot app instance created")
        
        return True
        
    except Exception as e:
        print(f"❌ Bot main test failed: {e}")
        return False

if __name__ == "__main__":
    print("🧪 Testing Telegram Bot Implementation\n")
    
    tests = [
        test_bot_config,
        test_bot_models,
        test_bot_handlers,
        test_bot_middleware,
        test_bot_notifications,
        test_bot_main
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
        print()
    
    print(f"📊 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Bot implementation is ready.")
        sys.exit(0)
    else:
        print("❌ Some tests failed. Please check the implementation.")
        sys.exit(1)