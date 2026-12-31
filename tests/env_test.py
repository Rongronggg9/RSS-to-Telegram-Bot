from __future__ import annotations

from pathlib import Path

import pytest

from tests.support.env_probe import run_env_probe


@pytest.mark.unit
def test_cwd_dotenv_overrides_config_dotenv(tmp_path: Path) -> None:
    result = run_env_probe(
        tmp_path,
        config_values={"HTTP_TIMEOUT": "21"},
        cwd_values={"HTTP_TIMEOUT": "34"},
    )

    assert result["HTTP_TIMEOUT"] == 34


@pytest.mark.unit
def test_postgresql_database_url_is_normalized_to_postgres(tmp_path: Path) -> None:
    result = run_env_probe(
        tmp_path,
        cwd_values={"DATABASE_URL": "postgresql://user:pass@db.test/app"},
    )

    assert result["DATABASE_URL"] == "postgres://user:pass@db.test/app"


@pytest.mark.unit
def test_selected_config_folder_anchors_implicit_sqlite_database(tmp_path: Path) -> None:
    result = run_env_probe(tmp_path)

    assert result["DATABASE_URL"] == (
        f"sqlite:{result['config_folder_path']}/db.sqlite3"
    )


@pytest.mark.unit
def test_media_user_agent_defaults_to_default_user_agent(tmp_path: Path) -> None:
    result = run_env_probe(tmp_path)

    assert result["USER_AGENT"].startswith("RSStT/")
    assert result["MEDIA_USER_AGENT"] == result["USER_AGENT"]


@pytest.mark.unit
def test_empty_media_user_agent_falls_back_to_custom_user_agent(tmp_path: Path) -> None:
    result = run_env_probe(
        tmp_path,
        cwd_values={"USER_AGENT": "Mozilla/5.0", "MEDIA_USER_AGENT": ""},
    )

    assert result["USER_AGENT"] == "Mozilla/5.0"
    assert result["MEDIA_USER_AGENT"] == "Mozilla/5.0"


@pytest.mark.unit
def test_media_user_agent_does_not_override_user_agent(tmp_path: Path) -> None:
    result = run_env_probe(
        tmp_path,
        cwd_values={
            "USER_AGENT": "Mozilla/5.0",
            "MEDIA_USER_AGENT": "TelegramBot (like TwitterBot)",
        },
    )

    assert result["USER_AGENT"] == "Mozilla/5.0"
    assert result["MEDIA_USER_AGENT"] == "TelegramBot (like TwitterBot)"
