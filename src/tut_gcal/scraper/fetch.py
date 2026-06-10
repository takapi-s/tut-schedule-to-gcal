from __future__ import annotations

from tut_gcal.config import AppConfig
from tut_gcal.models import TimetableData
from tut_gcal.scraper.lecture_parser import parse_lecture_list
from tut_gcal.scraper.navigator import (
    fetch_lecture_list_html,
    fetch_regist_list_html,
    lecture_list_url_for_subject,
)
from tut_gcal.scraper.parser import parse_timetable
from tut_gcal.scraper.subjects import enrolled_subjects


def fetch_timetable_data(config: AppConfig) -> TimetableData:
    """時間割と各科目の授業明細を取得する（詳細取得がデフォルト）。"""
    regist_html = fetch_regist_list_html(
        config.session_file,
        headless=config.headless,
        browser=config.browser,
    )
    timetable = parse_timetable(regist_html)

    lectures = {}
    for subject in enrolled_subjects(timetable):
        lecture_url = lecture_list_url_for_subject(
            subject.url,
            lct_cd=subject.id,
            default_year=timetable.year,
        )
        lecture_html = fetch_lecture_list_html(
            config.session_file,
            lecture_url,
            headless=config.headless,
            browser=config.browser,
        )
        detail = parse_lecture_list(lecture_html, fallback_name=subject.name)
        detail.url = lecture_url
        lectures[subject.id] = detail

    return TimetableData(timetable=timetable, lectures=lectures)
