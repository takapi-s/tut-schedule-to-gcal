from __future__ import annotations

from tut_gcal.models import Subject, SubjectStatus, Timetable


def iter_subjects(timetable: Timetable):
    for grid in (timetable.first_half, timetable.second_half, timetable.intensive):
        for row in grid:
            for subject in row:
                if subject is not None:
                    yield subject


def enrolled_subjects(timetable: Timetable) -> list[Subject]:
    seen: set[str] = set()
    result: list[Subject] = []
    for subject in iter_subjects(timetable):
        if subject.status != SubjectStatus.ENROLLED:
            continue
        if subject.id in seen:
            continue
        seen.add(subject.id)
        result.append(subject)
    return result
