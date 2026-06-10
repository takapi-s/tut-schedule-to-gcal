from __future__ import annotations

from datetime import datetime

from tut_gcal.config import AppConfig
from tut_gcal.models import SessionEvent, TimetableData


def timetable_data_to_events(data: TimetableData) -> list[SessionEvent]:
    """授業明細スケジュールからカレンダー用イベントを生成する。"""
    events: list[SessionEvent] = []
    timetable = data.timetable

    for detail in data.lectures.values():
        for session in detail.sessions:
            events.append(
                SessionEvent(
                    subject_id=detail.subject_id,
                    name=detail.name,
                    session_no=session.session_no,
                    date=session.date,
                    start_time=session.start_time,
                    end_time=session.end_time,
                    room=session.room,
                    staff=session.staff or detail.staff,
                    theme=session.theme,
                    note=session.note,
                    url=detail.url,
                    year=detail.year,
                    term=timetable.term,
                )
            )

    return sorted(events, key=lambda e: (e.date, e.start_time, e.subject_id, e.session_no))


def session_to_google_payload(event: SessionEvent, config: AppConfig) -> dict:
    start_dt = datetime.combine(event.date, event.start_time)
    end_dt = datetime.combine(event.date, event.end_time)

    description_parts = [
        f"科目コード: {event.subject_id}",
        f"回数: {event.session_no}",
        f"学期: {event.term}",
    ]
    if event.staff:
        description_parts.append(f"担当: {event.staff}")
    if event.theme:
        description_parts.append(f"題目: {event.theme}")
    if event.note:
        description_parts.append(f"備考: {event.note}")
    if event.url:
        description_parts.append(f"詳細: {event.url}")

    body: dict = {
        "summary": f"{config.event_prefix} {event.name}",
        "description": "\n".join(description_parts),
        "start": {
            "dateTime": start_dt.isoformat(),
            "timeZone": "Asia/Tokyo",
        },
        "end": {
            "dateTime": end_dt.isoformat(),
            "timeZone": "Asia/Tokyo",
        },
        "extendedProperties": {
            "private": {
                "tut_gcal_managed": "1",
                "tut_gcal_subject_id": event.subject_id,
                "tut_gcal_year": event.year,
                "tut_gcal_term": event.term,
                "tut_gcal_session_no": str(event.session_no),
                "tut_gcal_date": event.date.isoformat(),
            }
        },
    }
    if event.room:
        body["location"] = event.room
    return body
