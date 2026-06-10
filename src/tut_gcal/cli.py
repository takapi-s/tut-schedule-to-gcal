from __future__ import annotations

import json

import typer
from rich.console import Console
from rich.table import Table

from tut_gcal.calendar.events import timetable_data_to_events
from tut_gcal.calendar.sync import sync_events_to_google
from tut_gcal.config import ensure_data_dir, load_config
from tut_gcal.scraper.fetch import fetch_timetable_data
from tut_gcal.scraper.navigator import login_interactive

app = typer.Typer(
    name="tut-gcal",
    help="豊橋技術科学大学 教務システムの時間割を Google Calendar に同期",
    no_args_is_help=True,
)
console = Console()


def _cfg():
    config = load_config()
    ensure_data_dir(config)
    return config


@app.command()
def login() -> None:
    """教務システムにログインしてセッションを保存する。"""
    cfg = _cfg()
    console.print(
        "[bold]ブラウザが開きます。[/bold] 教務システム（Top.aspx）にアクセスします。"
    )
    console.print(
        "未ログインの場合、SSO 認証画面へ自動リダイレクトされます。"
        "表示された画面で大学アカウント等で認証してください。"
    )
    console.print("認証完了後、StudentApp に戻るとセッションが保存されます。")
    login_interactive(
        cfg.session_file,
        headless=False,
        browser=cfg.browser,
    )
    console.print(f"[green]教務セッションを保存しました:[/green] {cfg.session_file}")


def _ensure_google_auth(cfg):
    from tut_gcal.calendar.google_auth import get_credentials
    from tut_gcal.calendar.google_setup import ensure_google_client_config

    cfg = ensure_google_client_config(cfg)
    console.print("ブラウザで Google 認証を行います（OAuth 2.0）…")
    get_credentials(cfg)
    console.print(f"[green]Google トークンを保存しました:[/green] {cfg.token_path}")
    return cfg


@app.command("auth-google")
def auth_google() -> None:
    """Google Calendar 連携の OAuth 2.0 認証を行う。"""
    _ensure_google_auth(_cfg())


@app.command()
def fetch() -> None:
    """時間割と各科目の授業明細を取得して表示する。"""
    cfg = _cfg()
    console.print("時間割と授業明細を取得しています…")
    data = fetch_timetable_data(cfg)
    timetable = data.timetable

    table = Table(
        title=f"時間割 ({timetable.belong} / {timetable.year} / {timetable.term})"
    )
    table.add_column("時限", style="cyan")
    for day in ["月", "火", "水", "木", "金"]:
        table.add_column(day)

    for half_name, grid in [
        ("前期/後期 1", timetable.first_half),
        ("前期/後期 2", timetable.second_half),
    ]:
        table.add_row(f"[bold]{half_name}[/bold]", *([""] * 5))
        for period_idx, row in enumerate(grid, start=1):
            cells = []
            for subject in row:
                if subject is None:
                    cells.append("-")
                else:
                    detail = data.lectures.get(subject.id)
                    session_count = len(detail.sessions) if detail else 0
                    cells.append(f"{subject.name}\n({session_count}回)")
            table.add_row(str(period_idx), *cells)

    console.print(table)

    events = timetable_data_to_events(data)
    console.print(f"\n同期対象（授業回）: [bold]{len(events)}[/bold]")
    for event in events[:5]:
        room = event.room or "教室未定"
        console.print(
            f"  - {event.date} {event.name} "
            f"{event.start_time.strftime('%H:%M')}-{event.end_time.strftime('%H:%M')} @ {room}"
        )
    if len(events) > 5:
        console.print(f"  … 他 {len(events) - 5} 件")


@app.command()
def sync() -> None:
    """時間割と授業明細を取得して Google Calendar に同期する。"""
    cfg = _cfg()
    if not cfg.token_path.exists():
        console.print("Google 認証が未設定のため、先に認証を行います。")
        cfg = _ensure_google_auth(cfg)
    console.print("時間割と授業明細を取得しています…")
    data = fetch_timetable_data(cfg)
    stats = sync_events_to_google(data, cfg)
    console.print("[green]同期完了[/green]")
    console.print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    app()
