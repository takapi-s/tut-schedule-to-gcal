"""OpenTUT/timetable-scraper のロジックを Python に移植。"""

from __future__ import annotations

from urllib.parse import urlparse, parse_qs

from bs4 import BeautifulSoup, Tag

from tut_gcal.models import DreamCampusSubject, Subject, SubjectStatus, Timetable


def _text_or_none(element: Tag | None) -> str | None:
    if element is None:
        return None
    text = element.get_text(strip=True)
    return text or None


def _parse_dream_campus_subject(element: Tag) -> DreamCampusSubject:
    sbj_name_el = element.select_one('span[id$="_lblSbjName"]')
    link = sbj_name_el.select_one("a") if sbj_name_el else None
    return DreamCampusSubject(
        lct_cd=_text_or_none(element.select_one('span[id$="_lblLctCd"]')),
        req_name=_text_or_none(element.select_one('span[id$="_lblReqName"]')),
        credit=_text_or_none(element.select_one('span[id$="_lblCredit"]')),
        term_name=_text_or_none(element.select_one('span[id$="_lblTermName"]')),
        sbj_div_name=_text_or_none(element.select_one('span[id$="_lblSbjDivName"]')),
        sbj_name=_text_or_none(sbj_name_el),
        url=link.get("href") if link else None,
        cancel_name=_text_or_none(element.select_one('span[id$="_lblCancelName"]')),
        staff_name=_text_or_none(element.select_one('span[id$="_lblStaffName"]')),
        adjust_name=_text_or_none(element.select_one('span[id$="_lblLotAdjustName"]')),
        lot_result_name=_text_or_none(element.select_one('span[id$="_lblLotResultName"]')),
    )


def _to_subject(raw: DreamCampusSubject) -> Subject | None:
    if raw.lct_cd is None or raw.sbj_name is None or raw.url is None:
        return None

    if raw.lot_result_name == "抽選対象":
        status = SubjectStatus.LOT_PENDING
    elif raw.lot_result_name == "抽選漏れ":
        status = SubjectStatus.LOT_REJECTED
    elif raw.cancel_name == "【履修取消】":
        status = SubjectStatus.CANCELED
    else:
        status = SubjectStatus.ENROLLED

    return Subject(
        id=raw.lct_cd,
        name=raw.sbj_name,
        url=raw.url,
        status=status,
        required=raw.sbj_div_name,
        term=raw.term_name,
        units=raw.credit,
        staff=raw.staff_name,
    )


def _parse_table_rows(soup: BeautifulSoup, table_id: str) -> list[list[list[DreamCampusSubject]]]:
    table = soup.select_one(f"#{table_id} > tbody")
    if table is None:
        return []

    rows = table.find_all("tr", recursive=False)
    result: list[list[list[DreamCampusSubject]]] = []

    for row in rows[2:]:
        cols = row.find_all("td", recursive=False)[1:]
        row_data: list[list[DreamCampusSubject]] = []
        for col in cols:
            details = col.select('div > div[id$="_divDetail"]')
            subjects = [_parse_dream_campus_subject(el) for el in details]
            row_data.append(subjects)
        result.append(row_data)

    return result


def _first_or_none(items: list):
    return items[0] if items else None


def _sort_enrolled(subjects: list[Subject]) -> list[Subject]:
    return sorted(subjects, key=lambda s: 0 if s.status == SubjectStatus.ENROLLED else 1)


def _filter_first_half(subjects: list[Subject], term: str) -> list[Subject]:
    if term == "spring":
        return [
            s
            for s in subjects
            if s.term
            and "前期２" not in s.term
            and "前２" not in s.term
        ]
    return [
        s
        for s in subjects
        if s.term
        and "後期２" not in s.term
        and "後２" not in s.term
    ]


def _filter_second_half(subjects: list[Subject], term: str) -> list[Subject]:
    if term == "spring":
        return [
            s
            for s in subjects
            if s.term
            and "前期１" not in s.term
            and "前１" not in s.term
        ]
    return [
        s
        for s in subjects
        if s.term
        and "後期１" not in s.term
        and "後１" not in s.term
    ]


def parse_timetable(html: str) -> Timetable:
    soup = BeautifulSoup(html, "html.parser")

    belong = _text_or_none(soup.select_one("#ctl00_bhHeader_lblBelong"))
    term_select = soup.select_one("#ctl00_phContents_ddlTerm")
    term_value = None
    if term_select is not None:
        term_value = term_select.get("value")
        if not term_value:
            selected = term_select.select_one("option[selected]")
            if selected is not None:
                term_value = selected.get("value")
    if term_value == "1":
        term = "spring"
    elif term_value == "2":
        term = "fall"
    else:
        raise ValueError("学期情報を取得できませんでした (#ctl00_phContents_ddlTerm)")

    lecture = _parse_table_rows(soup, "tblLecture")
    others = _parse_table_rows(soup, "tblOhters")

    years: list[str] = []
    for row in lecture:
        for col in row:
            for raw in col:
                if raw.url:
                    params = parse_qs(urlparse(raw.url).query)
                    year = params.get("lct_year", [None])[0]
                    if year:
                        years.append(year)

    year = _first_or_none(years)
    if belong is None or year is None:
        raise ValueError("所属または年度情報を取得できませんでした")

    normal = [
        [
            [_to_subject(raw) for raw in col if _to_subject(raw) is not None]
            for col in row[:5]
        ]
        for row in lecture[:6]
    ]

    first_half: list[list[Subject | None]] = []
    second_half: list[list[Subject | None]] = []

    for row in normal:
        first_row: list[Subject | None] = []
        second_row: list[Subject | None] = []
        for col in row:
            first_candidates = [s for s in _filter_first_half(col, term) if s]
            second_candidates = [s for s in _filter_second_half(col, term) if s]
            first_row.append(_first_or_none(_sort_enrolled(first_candidates)))
            second_row.append(_first_or_none(_sort_enrolled(second_candidates)))
        first_half.append(first_row)
        second_half.append(second_row)

    intensive: list[list[Subject | None]] = []
    for row in others:
        intensive_row: list[Subject | None] = []
        for col in row:
            subjects = [s for s in (_to_subject(raw) for raw in col) if s is not None]
            intensive_row.append(_first_or_none(_sort_enrolled(subjects)))
        intensive.append(intensive_row)

    return Timetable(
        belong=belong,
        year=year,
        term=term,
        first_half=first_half,
        second_half=second_half,
        intensive=intensive,
    )
