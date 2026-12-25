import pytest

from app.config import get_settings


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):
    monkeypatch.setenv("PUBLICSCOPE_DATABASE_PATH", str(tmp_path / "test.sqlite3"))
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
