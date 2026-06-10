"""ブラウザ起動のヘルパー（Windows では既定ブラウザに近い Edge/Chrome を優先）。"""

from __future__ import annotations

import sys
from typing import Literal

from playwright.sync_api import Browser, Playwright

BrowserPreference = Literal["default", "chromium", "chrome", "msedge"]


def _windows_default_channel() -> str | None:
    if sys.platform != "win32":
        return None

    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\Shell\Associations\UrlAssociations\https\UserChoice",
        ) as key:
            prog_id, _ = winreg.QueryValueEx(key, "ProgId")
    except OSError:
        return None

    prog_id_lower = prog_id.lower()
    if "chrome" in prog_id_lower:
        return "chrome"
    if "msedge" in prog_id_lower or "edge" in prog_id_lower:
        return "msedge"
    return None


def resolve_playwright_channel(preference: BrowserPreference) -> str | None:
    if preference == "chromium":
        return None
    if preference == "chrome":
        return "chrome"
    if preference == "msedge":
        return "msedge"
    return _windows_default_channel()


def launch_interactive_browser(
    playwright: Playwright,
    *,
    preference: BrowserPreference = "default",
) -> Browser:
    """対話ログイン用にブラウザを起動する。Windows では既定ブラウザに対応する channel を優先。"""
    channel = resolve_playwright_channel(preference)
    candidates: list[str | None] = []

    if channel:
        candidates.append(channel)
    if channel != "msedge":
        candidates.append("msedge")
    if channel != "chrome":
        candidates.append("chrome")
    candidates.append(None)  # Playwright 同梱 Chromium

    last_error: Exception | None = None
    for candidate in candidates:
        try:
            if candidate:
                return playwright.chromium.launch(channel=candidate, headless=False)
            return playwright.chromium.launch(headless=False)
        except Exception as exc:
            last_error = exc

    raise RuntimeError(
        "ブラウザを起動できませんでした。"
        " Microsoft Edge または Google Chrome をインストールするか、"
        "`playwright install chromium` を実行してください。"
    ) from last_error


def launch_headless_browser(playwright: Playwright) -> Browser:
    """スクレイピング用のヘッドレスブラウザ（同梱 Chromium）。"""
    return playwright.chromium.launch(headless=True)
