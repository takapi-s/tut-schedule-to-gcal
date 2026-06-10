"""LectureList.aspx（授業明細スケジュール）の HTML パーサー。"""

from __future__ import annotations

import re
from datetime import date, time

from bs4 import BeautifulSoup, Tag

from tut_gcal.models import LectureDetail, LectureSession


def _clean_text(value: str | None) -> str | None:
    if value is None:
        return None
    text = value.replace("\xa0", " ").strip()
    return text or None


def _parse_date(text: str) -> date | None:
    match = re.search(r"(\d{4})/(\d{2})/(\d{2})", text)
    if not match:
        return None
    return date(int(match[1]), int(match[2]), int(match[3]))


def _parse_time_range(text: str) -> tuple[time, time] | None:
    match = re.search(r"(\d{1,2}:\d{2})\s*[～~\-]\s*(\d{1,2}:\d{2})", text)
    if not match:
        return None
    start = time.fromisoformat(match[1])
    end = time.fromisoformat(match[2])
    return start, end


def _cell_text(cell: Tag | None) -> str | None:
    if cell is None:
        return None
    return _clean_text(cell.get_text(" ", strip=True))


def parse_lecture_list(html: str, *, fallback_name: str | None = None) -> LectureDetail:
    soup = BeautifulSoup(html, "html.parser")

    subject_id = _clean_text(
        soup.select_one("#ctl00_phContents_ucLctList_ucLctHeader_lblLctCd")
        and soup.select_one("#ctl00_phContents_ucLctList_ucLctHeader_lblLctCd").get_text()
    )
    year = _clean_text(
        soup.select_one("#ctl00_phContents_ucLctList_ucLctHeader_lblLctYear")
        and soup.select_one("#ctl00_phContents_ucLctList_ucLctHeader_lblLctYear").get_text()
    )
    name_el = soup.select_one("#ctl00_phContents_ucLctList_ucLctHeader_linkSbjNm")
    if name_el is None:
        name_el = soup.select_one("#ctl00_phContents_ucLctList_ucLctHeader_lblSbjNm a")
    if name_el is None:
        name_el = soup.select_one("#ctl00_phContents_ucLctList_ucLctHeader_lblSbjNm")
    name = _clean_text(name_el.get_text() if name_el else None) or fallback_name or subject_id or ""

    if subject_id is None or year is None:
        raise ValueError("LectureList.aspx から科目情報を取得できませんでした")

    sessions: list[LectureSession] = []
    table = soup.select_one("#ctl00_phContents_ucLctList_gv")
    if table is not None:
        for row in table.select("tr")[1:]:
            cells = row.find_all("td", recursive=False)
            if len(cells) < 5:
                continue

            session_no_text = _cell_text(cells[0])
            date_text = _cell_text(cells[1])
            period_text = _cell_text(cells[2])
            time_text = _cell_text(cells[3])
            room_text = _cell_text(cells[4])
            staff_text = _cell_text(cells[5]) if len(cells) > 5 else None
            theme_text = _cell_text(cells[6]) if len(cells) > 6 else None
            note_text = _cell_text(cells[7]) if len(cells) > 7 else None

            if not session_no_text or not date_text or not time_text:
                continue

            lecture_date = _parse_date(date_text)
            time_range = _parse_time_range(time_text)
            if lecture_date is None or time_range is None:
                continue

            start_time, end_time = time_range
            period = int(period_text) if period_text and period_text.isdigit() else None

            sessions.append(
                LectureSession(
                    session_no=int(session_no_text),
                    date=lecture_date,
                    period=period,
                    start_time=start_time,
                    end_time=end_time,
                    room=room_text,
                    staff=staff_text,
                    theme=theme_text,
                    note=note_text,
                )
            )

    return LectureDetail(
        subject_id=subject_id,
        name=name,
        year=year,
        term_name=_clean_text(
            soup.select_one("#ctl00_phContents_ucLctList_ucLctHeader_lblTermNm")
            and soup.select_one("#ctl00_phContents_ucLctList_ucLctHeader_lblTermNm").get_text()
        ),
        day_period=_clean_text(
            soup.select_one("#ctl00_phContents_ucLctList_ucLctHeader_lblDayPeriodShort")
            and soup.select_one(
                "#ctl00_phContents_ucLctList_ucLctHeader_lblDayPeriodShort"
            ).get_text()
        ),
        staff=_clean_text(
            soup.select_one("#ctl00_phContents_ucLctList_ucLctHeader_lblStaffNm")
            and soup.select_one("#ctl00_phContents_ucLctList_ucLctHeader_lblStaffNm").get_text()
        ),
        units=_clean_text(
            soup.select_one("#ctl00_phContents_ucLctList_ucLctHeader_lblCredits")
            and soup.select_one("#ctl00_phContents_ucLctList_ucLctHeader_lblCredits").get_text()
        ),
        sessions=sessions,
    )
