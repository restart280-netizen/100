#!/usr/bin/env python3
"""
Simple test to verify the basic setup works without external dependencies.
"""

import sys
import os

# Add the project directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_imports():
    """Test that all modules can be imported."""
    try:
        # Test core imports
        from src.config import settings
        from src.models import Channel, Vacancy, VacancyMatch, IngestCheckpoint
        from src.schemas import ChannelCreate, VacancyCreate, RawMessage
        from src.repositories import ChannelRepository, VacancyRepository
        from src.auth import create_access_token
        from src.bot_client import MockBotClient
        from src.ingest_service import IngestService
        from src.notification_service import NotificationService
        
        print("✅ All core imports successful")
        return True
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False

def test_basic_functionality():
    """Test basic functionality without database."""
    try:
        # Test configuration
        from src.config import settings
        assert hasattr(settings, 'database_url')
        assert hasattr(settings, 'redis_url')
        print("✅ Configuration loaded")
        
        # Test bot client
        from src.bot_client import MockBotClient
        import asyncio
        
        bot = MockBotClient()
        success = asyncio.run(bot.send_message("test", "test message"))
        assert success is True
        assert len(bot.sent_messages) == 1
        print("✅ Mock bot client working")
        
        # Test schemas
        from src.schemas import RawMessage
        message = RawMessage(
            channel_name="test",
            external_id="123",
            title="Test Job"
        )
        assert message.title == "Test Job"
        print("✅ Schemas working")
        
        # Test auth
        from src.auth import create_access_token
        token = create_access_token({"sub": "test"})
        assert isinstance(token, str)
        print("✅ JWT token creation working")
        
        return True
    except Exception as e:
        print(f"❌ Basic functionality test failed: {e}")
        return False

def main():
    """Run basic setup verification."""
    print("🔍 Running basic setup verification...")
    print()
    
    success = True
    
    # Test imports
    if not test_imports():
        success = False
    
    # Test basic functionality
    if not test_basic_functionality():
        success = False
    
    if success:
        print()
        print("🎉 Basic setup verification PASSED!")
        print("The project structure is correct and ready for testing.")
        print()
        print("Next steps:")
        print("  1. Run './setup_dev.sh' to set up services")
        print("  2. Run 'python run_tests.py unit' for basic tests")
        print("  3. Run 'python run_tests.py all' for full test suite")
    else:
        print()
        print("❌ Basic setup verification FAILED!")
        print("Please check the error messages above.")
        sys.exit(1)

if __name__ == "__main__":
    main()