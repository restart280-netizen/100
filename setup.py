from setuptools import setup, find_packages

setup(
    name="notification-dispatcher",
    version="1.0.0",
    description="Redis-based notification dispatch system for vacancy matches",
    packages=find_packages(),
    install_requires=[
        "redis[hiredis]==5.0.1",
        "python-telegram-bot==20.6",
        "pydantic==2.5.0",
        "structlog==23.2.0",
    ],
    extras_require={
        "dev": [
            "pytest==7.4.3",
            "pytest-asyncio==0.21.1",
            "pytest-mock==3.12.0",
            "black==23.11.0",
            "flake8==6.1.0",
            "mypy==1.7.1",
            "coverage==7.3.2",
        ]
    },
    entry_points={
        "console_scripts": [
            "notification-worker=shared.notifications.worker:main",
            "notification-cli=shared.notifications.cli:main",
        ]
    },
    python_requires=">=3.8",
)
