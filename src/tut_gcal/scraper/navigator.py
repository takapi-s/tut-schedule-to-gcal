"""Playwright を使った教務システムへの認証とページ遷移。"""

from __future__ import annotations

from pathlib import Path
from urllib.parse import parse_qs, urlparse

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Page, sync_playwright

from tut_gcal.browser import BrowserPreference, launch_headless_browser, launch_interactive_browser

PORTAL_HOST = "kyomu.office.tut.ac.jp"
TOP_URL = f"https://{PORTAL_HOST}/portal/StudentApp/Top.aspx"
REGIST_LIST_URL = f"https://{PORTAL_HOST}/portal/StudentApp/Regist/RegistList.aspx"

# TUTility と同じ遷移セレクタ
TOP_LINK_SELECTORS = [
    "#ctl00_bhHeader_ctl355_lnk",
    "#ctl00_bhHeader_ctl33_lnk",
]
REGIST_MENU_SELECTOR = "#ctl00_bhHeader_ctl47_lnk"
STUDENT_APP_BASE = f"https://{PORTAL_HOST}/portal/StudentApp"

NAVIGATION_TIMEOUT_MS = 120_000


def build_lecture_list_url(*, year: str, lct_cd: str) -> str:
    """授業明細スケジュール（LectureList.aspx）の URL を組み立てる。"""
    return f"{STUDENT_APP_BASE}/Lct/LectureList.aspx?lct_year={year}&lct_cd={lct_cd}"


def lecture_list_url_for_subject(subject_url: str, *, lct_cd: str, default_year: str) -> str:
    """RegistList 上のリンクはシラバスを指すことがあるため、科目コードから URL を構築する。"""
    params = parse_qs(urlparse(subject_url).query)
    year = (params.get("lct_year") or [default_year])[0]
    return build_lecture_list_url(year=year, lct_cd=lct_cd)


def _is_session_expired(page: Page) -> bool:
    title = page.title() or ""
    try:
        content = page.content()
    except Exception:
        content = ""
    return "タイムアウト" in title or "タイムアウト" in content


def _is_authenticated_student_app(url: str) -> bool:
    parsed = urlparse(url)
    if parsed.hostname != PORTAL_HOST:
        return False
    if "StudentApp" not in parsed.path:
        return False
    if "Login.aspx" in url or "Shibboleth" in url:
        return False
    return True


def _assert_not_expired(page: Page) -> None:
    if _is_session_expired(page):
        raise RuntimeError(
            "教務システムのセッションがタイムアウトしました。"
            "`tut-gcal login` を実行して再ログインしてください。"
        )


def _safe_goto(page: Page, url: str, *, timeout_ms: int = NAVIGATION_TIMEOUT_MS) -> None:
    """ASP.NET サイト向け。networkidle は使わず、中断された遷移も許容する。"""
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
    except PlaywrightError as exc:
        message = str(exc)
        if "ERR_ABORTED" not in message and "NS_BINDING_ABORTED" not in message:
            raise
    page.wait_for_load_state("domcontentloaded")


def _has_timetable_table(page: Page) -> bool:
    return page.locator("#tblLecture").count() > 0


def _wait_for_timetable_table(page: Page, *, timeout_ms: int = NAVIGATION_TIMEOUT_MS) -> None:
    page.locator("#tblLecture").wait_for(state="attached", timeout=timeout_ms)


def _click_if_visible(page: Page, selector: str, *, timeout_ms: int = 10_000) -> bool:
    locator = page.locator(selector).first
    try:
        locator.wait_for(state="visible", timeout=timeout_ms)
    except PlaywrightError:
        return False
    locator.click()
    page.wait_for_load_state("domcontentloaded")
    return True


def _click_first(page: Page, selectors: list[str]) -> bool:
    for selector in selectors:
        if _click_if_visible(page, selector):
            return True
    return False


def _wait_for_manual_login(page: Page, timeout_ms: int = 300_000) -> None:
    """Top.aspx から SSO リダイレクトを経て、認証完了後の StudentApp 到達を待つ。"""
    _safe_goto(page, TOP_URL)

    if _is_authenticated_student_app(page.url) and not _is_session_expired(page):
        return

    page.wait_for_url(
        lambda url: _is_authenticated_student_app(url),
        timeout=timeout_ms,
    )
    _assert_not_expired(page)
    page.wait_for_load_state("domcontentloaded")


def login_interactive(
    session_file: Path,
    *,
    headless: bool = False,
    browser: BrowserPreference = "default",
) -> None:
    """ブラウザを開き、SSO 認証完了まで待機してセッションを保存する。"""
    session_file.parent.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        if headless:
            browser_instance = launch_headless_browser(p)
        else:
            browser_instance = launch_interactive_browser(p, preference=browser)
        context = browser_instance.new_context(locale="ja-JP")
        page = context.new_page()

        _wait_for_manual_login(page)
        context.storage_state(path=str(session_file))
        browser_instance.close()


def _navigate_to_regist_list(page: Page) -> None:
    """TUTility と同様、Top → Blank → RegistList とクリック遷移する。"""
    _safe_goto(page, TOP_URL)
    _assert_not_expired(page)

    if not _is_authenticated_student_app(page.url):
        raise RuntimeError(
            "教務システムにログインしていません。"
            "`tut-gcal login` を実行して SSO 認証を行ってください。"
        )

    if _has_timetable_table(page):
        return

    if "Top.aspx" in page.url:
        if not _click_first(page, TOP_LINK_SELECTORS):
            raise RuntimeError("Top.aspx から履修登録メニューへのリンクが見つかりません")
        try:
            page.wait_for_url(
                lambda url: "Blank.aspx" in url or "RegistList.aspx" in url,
                timeout=NAVIGATION_TIMEOUT_MS,
            )
        except PlaywrightError:
            pass

    if _has_timetable_table(page):
        return

    if "Blank.aspx" in page.url:
        if not _click_if_visible(page, REGIST_MENU_SELECTOR, timeout_ms=30_000):
            raise RuntimeError(
                "履修登録一覧へのリンクが見つかりません。"
                f"現在の URL: {page.url}"
            )
        try:
            page.wait_for_url(
                lambda url: "RegistList.aspx" in url,
                timeout=NAVIGATION_TIMEOUT_MS,
            )
        except PlaywrightError:
            pass

    if not _has_timetable_table(page):
        _safe_goto(page, REGIST_LIST_URL)

    try:
        _wait_for_timetable_table(page)
    except PlaywrightError as exc:
        raise RuntimeError(
            "RegistList.aspx の時間割テーブルを取得できませんでした。"
            f"現在の URL: {page.url}\n"
            "セッション切れの場合は `tut-gcal login` を再実行してください。"
            "デバッグには `tut-gcal fetch --no-headless` や `tut-gcal dump-html` を試してください。"
        ) from exc


def _require_session(session_file: Path) -> None:
    if not session_file.exists():
        raise FileNotFoundError(
            f"セッションファイルが見つかりません: {session_file}\n"
            "先に `tut-gcal login` を実行してください。"
        )


def _fetch_html_with_session(
    session_file: Path,
    *,
    headless: bool,
    browser: BrowserPreference,
    prepare_page,
) -> str:
    _require_session(session_file)

    with sync_playwright() as p:
        browser_instance = (
            launch_headless_browser(p)
            if headless
            else launch_interactive_browser(p, preference=browser)
        )
        context = browser_instance.new_context(
            storage_state=str(session_file),
            locale="ja-JP",
        )
        page = context.new_page()
        prepare_page(page)
        html = page.content()
        browser_instance.close()
        return html


def fetch_regist_list_html(
    session_file: Path,
    *,
    headless: bool = True,
    dump_path: Path | None = None,
    browser: BrowserPreference = "default",
) -> str:
    """保存済みセッションを使って RegistList.aspx の HTML を取得する。"""

    def prepare(page: Page) -> None:
        _navigate_to_regist_list(page)
        if dump_path is not None:
            dump_path.parent.mkdir(parents=True, exist_ok=True)
            dump_path.write_text(page.content(), encoding="utf-8")

    html = _fetch_html_with_session(
        session_file,
        headless=headless,
        browser=browser,
        prepare_page=prepare,
    )
    return html


def fetch_lecture_list_html(
    session_file: Path,
    url: str,
    *,
    headless: bool = True,
    browser: BrowserPreference = "default",
) -> str:
    """保存済みセッションを使って LectureList.aspx の HTML を取得する。"""
    target_url = url

    def prepare(page: Page) -> None:
        _safe_goto(page, target_url)
        _assert_not_expired(page)
        if "LectureList.aspx" not in page.url:
            raise RuntimeError(f"LectureList.aspx を開けませんでした: {page.url}")
        page.locator("#ctl00_phContents_ucLctList_gv").wait_for(
            state="attached",
            timeout=NAVIGATION_TIMEOUT_MS,
        )

    return _fetch_html_with_session(
        session_file,
        headless=headless,
        browser=browser,
        prepare_page=prepare,
    )
