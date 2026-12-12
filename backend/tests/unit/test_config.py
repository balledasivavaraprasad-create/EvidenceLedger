from pathlib import Path

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_settings_defaults_are_safe() -> None:
    settings = Settings(_env_file=None)
    assert settings.app_env == "development"
    assert settings.app_debug is False
    assert settings.mongodb_db_name == "evidenceledger"
    assert settings.mongodb_server_selection_timeout_ms == 3000
    assert settings.mongodb_max_pool_size == 50
    assert settings.mongodb_min_pool_size == 5
    assert isinstance(settings.artifact_storage_dir, Path)


def test_settings_rejects_empty_db_name_and_unsafe_cors() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, mongodb_db_name="   ")

    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_cors_origins=["*"])
