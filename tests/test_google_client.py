import json

import pytest

from tut_gcal.calendar.google_auth import uses_custom_client, _load_client_config
from tut_gcal.config import AppConfig


def _sample_creds() -> dict:
    return {
        "installed": {
            "client_id": "test.apps.googleusercontent.com",
            "client_secret": "secret",
        }
    }


def test_local_credentials_preferred(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    data_dir = tmp_path / ".tut-gcal"
    data_dir.mkdir()
    local = tmp_path / "credentials.json"
    user = data_dir / "credentials.json"
    local.write_text(json.dumps(_sample_creds()), encoding="utf-8")
    user.write_text(json.dumps({"installed": {"client_id": "other", "client_secret": "x"}}), encoding="utf-8")

    config = AppConfig(data_dir=data_dir)
    assert config.resolve_credentials_path().resolve() == local.resolve()
    assert uses_custom_client(config)
    assert _load_client_config(config) == _sample_creds()


def test_user_credentials_fallback(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    data_dir = tmp_path / ".tut-gcal"
    data_dir.mkdir()
    user = data_dir / "credentials.json"
    user.write_text(json.dumps(_sample_creds()), encoding="utf-8")

    config = AppConfig(data_dir=data_dir)
    assert config.resolve_credentials_path() == user
    assert uses_custom_client(config)
    assert _load_client_config(config) == _sample_creds()


def test_credentials_save_path_is_project_root(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    config = AppConfig(data_dir=tmp_path / ".tut-gcal")
    assert config.credentials_save_path.resolve() == (tmp_path / "credentials.json").resolve()


def test_missing_client_config_raises(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    config = AppConfig(data_dir=tmp_path / ".tut-gcal")
    assert not uses_custom_client(config)
    with pytest.raises(FileNotFoundError, match="OAuth クライアント情報が未設定"):
        _load_client_config(config)
