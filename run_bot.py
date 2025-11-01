#!/usr/bin/env python3
"""Runner script for the Telegram bot."""

import asyncio
import sys
import os

# Add the project root to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from services.bot.main import main

if __name__ == "__main__":
    asyncio.run(main())