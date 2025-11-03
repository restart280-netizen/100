"""Test utility functions."""

from ai_legal_assistant.utils import greet


def test_greet() -> None:
    """Test greet function."""
    assert greet("World") == "Hello, World!"
    assert greet("AI Legal Assistant") == "Hello, AI Legal Assistant!"
