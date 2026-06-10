from __future__ import annotations

from googleapiclient.discovery import build

from tut_gcal.calendar.events import session_to_google_payload, timetable_data_to_events
from tut_gcal.calendar.google_auth import get_credentials
from tut_gcal.config import AppConfig
from tut_gcal.models import SessionEvent, TimetableData


def _event_key(event: SessionEvent) -> str:
    return f"{event.year}:{event.term}:{event.subject_id}:{event.session_no}:{event.date.isoformat()}"


def _list_existing_managed_events(service, calendar_id: str) -> dict[str, str]:
    existing: dict[str, str] = {}
    page_token = None

    while True:
        result = (
            service.events()
            .list(
                calendarId=calendar_id,
                privateExtendedProperty="tut_gcal_managed=1",
                maxResults=2500,
                singleEvents=True,
                pageToken=page_token,
            )
            .execute()
        )

        for item in result.get("items", []):
            props = item.get("extendedProperties", {}).get("private", {})
            subject_id = props.get("tut_gcal_subject_id")
            year = props.get("tut_gcal_year")
            term = props.get("tut_gcal_term")
            session_no = props.get("tut_gcal_session_no")
            event_date = props.get("tut_gcal_date")
            if not all([subject_id, year, term, session_no, event_date]):
                continue
            key = f"{year}:{term}:{subject_id}:{session_no}:{event_date}"
            existing[key] = item["id"]

        page_token = result.get("nextPageToken")
        if not page_token:
            break

    return existing


def sync_events_to_google(data: TimetableData, config: AppConfig) -> dict[str, int]:
    creds = get_credentials(config)
    service = build("calendar", "v3", credentials=creds)

    events = timetable_data_to_events(data)
    existing = _list_existing_managed_events(service, config.google.calendar_id)

    stats = {"created": 0, "updated": 0, "deleted": 0}
    desired_keys = set()

    for event in events:
        key = _event_key(event)
        desired_keys.add(key)
        body = session_to_google_payload(event, config)

        if key in existing:
            service.events().patch(
                calendarId=config.google.calendar_id,
                eventId=existing[key],
                body=body,
            ).execute()
            stats["updated"] += 1
        else:
            created = (
                service.events()
                .insert(calendarId=config.google.calendar_id, body=body)
                .execute()
            )
            existing[key] = created["id"]
            stats["created"] += 1

    for key, event_id in existing.items():
        if key not in desired_keys:
            service.events().delete(
                calendarId=config.google.calendar_id,
                eventId=event_id,
            ).execute()
            stats["deleted"] += 1

    return stats
