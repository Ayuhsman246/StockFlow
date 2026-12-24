from pathlib import Path

from backend.app.config import LOCAL_ENV_FILE, PROJECT_ROOT, Settings


def test_default_env_file_is_project_root():
    assert LOCAL_ENV_FILE == PROJECT_ROOT / ".env"
    assert Settings.model_config["env_file"] is None  # Tests do not load local credentials.
    assert PROJECT_ROOT == Path(__file__).resolve().parents[1]


def test_env_file_loading_and_url_encoding(tmp_path, monkeypatch):
    monkeypatch.delenv("DB_PASSWORD", raising=False)
    env_file = tmp_path / "test.env"
    env_file.write_text("DB_PASSWORD=test-only-password@symbol\n", encoding="utf-8")
    settings = Settings(_env_file=env_file)
    assert settings.db_password == "test-only-password@symbol"
    assert settings.database_url.password == settings.db_password


def test_empty_process_password_does_not_override_file(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PASSWORD", "")
    env_file = tmp_path / "test.env"
    env_file.write_text("DB_PASSWORD=test-only-value\n", encoding="utf-8")
    assert Settings(_env_file=env_file).db_password == "test-only-value"
