from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

import typer
from rich.console import Console

from tut_gcal.config import AppConfig, load_config

console = Console()


def _has_client_config(config: AppConfig) -> bool:
    if config.resolve_credentials_path() is not None:
        return True
    google = config.google
    if google.client_id and google.client_secret:
        return True
    return bool(
        os.environ.get("TUT_GCAL_GOOGLE_CLIENT_ID")
        and os.environ.get("TUT_GCAL_GOOGLE_CLIENT_SECRET")
    )


def _print_setup_guide() -> None:
    console.print("[bold]Google OAuth クライアントの初回セットアップ[/bold]")
    console.print()
    console.print("1. https://console.cloud.google.com/ でプロジェクトを作成")
    console.print("2. [bold]Google Calendar API[/bold] を有効化")
    console.print("3. OAuth 同意画面を設定（テストユーザーに自分の Gmail を追加）")
    console.print("4. [bold]OAuth クライアント ID（デスクトップアプリ）[/bold] を作成")
    console.print("5. JSON をダウンロード")
    console.print()


def _import_credentials_json(source: Path, dest: Path) -> None:
    with source.open(encoding="utf-8") as f:
        data = json.load(f)
    if "installed" not in data and "web" in data:
        raise ValueError("ウェブアプリ用の JSON です。デスクトップアプリ用を作成してください。")
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, dest)


def ensure_google_client_config(config: AppConfig) -> AppConfig:
    """OAuth クライアント情報がなければ対話式に取り込む。"""
    if _has_client_config(config):
        return config

    _print_setup_guide()
    json_path = Path(
        typer.prompt("ダウンロードした JSON のパス", default="").strip().strip('"')
    )
    if not json_path.exists():
        console.print(f"[red]ファイルが見つかりません:[/red] {json_path}")
        raise typer.Exit(1)

    try:
        dest = config.credentials_save_path
        _import_credentials_json(json_path, dest)
    except (json.JSONDecodeError, ValueError) as exc:
        console.print(f"[red]JSON の読み込みに失敗しました:[/red] {exc}")
        raise typer.Exit(1) from exc

    console.print(f"[green]認証情報を保存しました:[/green] {config.credentials_save_path}")
    return load_config()
