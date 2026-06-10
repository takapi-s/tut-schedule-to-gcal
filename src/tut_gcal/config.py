from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field


class PeriodTime(BaseModel):
    start: str
    end: str


class HalfDates(BaseModel):
    start: str | None = None
    end: str | None = None


class TermDates(BaseModel):
    first_half: HalfDates = Field(default_factory=HalfDates)
    second_half: HalfDates = Field(default_factory=HalfDates)


class GoogleConfig(BaseModel):
    credentials_file: str = "credentials.json"
    token_file: str = "token.json"
    calendar_id: str = "primary"
    # credentials.json の代わりに config.yaml で指定可能（初回セットアップ用）
    client_id: str | None = None
    client_secret: str | None = None


class AppConfig(BaseModel):
    data_dir: Path = Path.home() / ".tut-gcal"
    # default: Windows では既定ブラウザ（Edge/Chrome）を優先
    browser: Literal["default", "chromium", "chrome", "msedge"] = "default"
    headless: bool = True
    google: GoogleConfig = Field(default_factory=GoogleConfig)
    term: Literal["spring", "fall", "auto"] = "auto"
    half: Literal["first", "second", "both"] = "both"
    semester_dates: dict[str, TermDates] = Field(
        default_factory=lambda: {
            "spring": TermDates(),
            "fall": TermDates(),
        }
    )
    periods: dict[int, PeriodTime] = Field(
        default_factory=lambda: {
            1: PeriodTime(start="08:50", end="10:20"),
            2: PeriodTime(start="10:30", end="12:00"),
            3: PeriodTime(start="13:00", end="14:30"),
            4: PeriodTime(start="14:40", end="16:10"),
            5: PeriodTime(start="16:20", end="17:50"),
            6: PeriodTime(start="18:00", end="19:30"),
        }
    )
    event_prefix: str = "[TUT]"

    @property
    def session_file(self) -> Path:
        return self.data_dir / "kyomu_session.json"

    @property
    def local_credentials_path(self) -> Path:
        """プロジェクトルート（実行時 cwd）の credentials.json。"""
        return Path(self.google.credentials_file)

    @property
    def user_credentials_path(self) -> Path:
        """~/.tut-gcal/credentials.json（後方互換）。"""
        return self.data_dir / self.google.credentials_file

    def resolve_credentials_path(self) -> Path | None:
        """存在する credentials.json を探す（プロジェクトルート優先）。"""
        if self.local_credentials_path.exists():
            return self.local_credentials_path
        if self.user_credentials_path.exists():
            return self.user_credentials_path
        return None

    @property
    def credentials_save_path(self) -> Path:
        """対話式セットアップ時の保存先（プロジェクトルート）。"""
        return self.local_credentials_path

    @property
    def token_path(self) -> Path:
        return self.data_dir / self.google.token_file


def load_config(path: Path | None = None) -> AppConfig:
    if path is None:
        candidates = [
            Path("config.yaml"),
            Path.home() / ".tut-gcal" / "config.yaml",
        ]
        for candidate in candidates:
            if candidate.exists():
                path = candidate
                break

    if path is None or not path.exists():
        return AppConfig()

    with path.open(encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}

    if "periods" in raw:
        raw["periods"] = {int(k): v for k, v in raw["periods"].items()}

    if "data_dir" in raw:
        raw["data_dir"] = Path(raw["data_dir"]).expanduser()

    return AppConfig.model_validate(raw)


def ensure_data_dir(config: AppConfig) -> None:
    config.data_dir.mkdir(parents=True, exist_ok=True)
