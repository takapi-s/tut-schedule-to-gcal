from __future__ import annotations

import json
import os
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

from tut_gcal.config import AppConfig

SCOPES = ["https://www.googleapis.com/auth/calendar"]


def _installed_client_config(client_id: str, client_secret: str) -> dict:
    return {
        "installed": {
            "client_id": client_id,
            "client_secret": client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": ["http://localhost"],
        }
    }


def uses_custom_client(config: AppConfig) -> bool:
    """credentials.json / 環境変数 / config.yaml で上書きしているか。"""
    if config.resolve_credentials_path() is not None:
        return True
    if os.environ.get("TUT_GCAL_GOOGLE_CLIENT_ID") and os.environ.get(
        "TUT_GCAL_GOOGLE_CLIENT_SECRET"
    ):
        return True
    google = config.google
    return bool(google.client_id and google.client_secret)


def _load_client_config(config: AppConfig) -> dict:
    credentials_path = config.resolve_credentials_path()
    if credentials_path is not None:
        with credentials_path.open(encoding="utf-8") as f:
            return json.load(f)

    env_id = os.environ.get("TUT_GCAL_GOOGLE_CLIENT_ID")
    env_secret = os.environ.get("TUT_GCAL_GOOGLE_CLIENT_SECRET")
    if env_id and env_secret:
        return _installed_client_config(env_id, env_secret)

    google = config.google
    if google.client_id and google.client_secret:
        return _installed_client_config(google.client_id, google.client_secret)

    raise FileNotFoundError(
        "Google OAuth クライアント情報が未設定です。\n"
        "`tut-gcal auth-google` を実行すると対話式で設定できます。"
    )


def login_google_interactive(config: AppConfig) -> Credentials:
    """OAuth 2.0（デスクトップアプリ）でブラウザ認証し、トークンを保存する。"""
    client_config = _load_client_config(config)
    flow = InstalledAppFlow.from_client_config(client_config, SCOPES)
    creds = flow.run_local_server(
        port=0,
        open_browser=True,
        access_type="offline",
        prompt="consent",
        success_message="認証が完了しました。このタブを閉じてターミナルに戻ってください。",
    )
    config.token_path.parent.mkdir(parents=True, exist_ok=True)
    config.token_path.write_text(creds.to_json(), encoding="utf-8")
    return creds


def get_credentials(
    config: AppConfig,
    *,
    force_reauth: bool = False,
) -> Credentials:
    """保存済みトークンを返す。なければ OAuth 2.0 で自動取得する。"""
    token_path = config.token_path
    creds: Credentials | None = None

    if token_path.exists() and not force_reauth:
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)

    if creds and creds.valid:
        return creds

    if creds and creds.expired and creds.refresh_token and not force_reauth:
        creds.refresh(Request())
        token_path.write_text(creds.to_json(), encoding="utf-8")
        return creds

    return login_google_interactive(config)
