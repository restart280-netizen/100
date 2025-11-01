"""Test that all packages can be imported correctly."""


def test_services_package_imports():
    """Test that services package and subpackages can be imported."""
    import services
    import services.api
    import services.bot
    import services.ingest
    import services.worker

    assert services is not None
    assert services.api is not None
    assert services.bot is not None
    assert services.ingest is not None
    assert services.worker is not None


def test_shared_package_import():
    """Test that shared package can be imported."""
    import shared

    assert shared is not None


def test_service_main_modules():
    """Test that service main modules can be imported."""
    from services.api import main as api_main
    from services.bot import main as bot_main
    from services.ingest import main as ingest_main
    from services.worker import main as worker_main

    assert api_main is not None
    assert bot_main is not None
    assert ingest_main is not None
    assert worker_main is not None
