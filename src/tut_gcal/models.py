from __future__ import annotations

from datetime import date, time
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


class SubjectStatus(str, Enum):
    ENROLLED = "enrolled"
    LOT_PENDING = "lot_pending"
    LOT_REJECTED = "lot_rejected"
    CANCELED = "canceled"


class DreamCampusSubject(BaseModel):
    lct_cd: str | None = None
    req_name: str | None = None
    credit: str | None = None
    term_name: str | None = None
    sbj_div_name: str | None = None
    sbj_name: str | None = None
    url: str | None = None
    cancel_name: str | None = None
    staff_name: str | None = None
    adjust_name: str | None = None
    lot_result_name: str | None = None


class Subject(BaseModel):
    id: str
    name: str
    url: str
    status: SubjectStatus
    required: str | None = None
    term: str | None = None
    units: str | None = None
    staff: str | None = None
    area: str | None = None
    faculty: str | None = None
    grade: str | None = None
    room: str | None = None


class Timetable(BaseModel):
    belong: str
    year: str
    term: Literal["spring", "fall"]
    first_half: list[list[Subject | None]]
    second_half: list[list[Subject | None]]
    intensive: list[list[Subject | None]]


class LectureSession(BaseModel):
    session_no: int
    date: date
    period: int | None = None
    start_time: time
    end_time: time
    room: str | None = None
    staff: str | None = None
    theme: str | None = None
    note: str | None = None


class LectureDetail(BaseModel):
    subject_id: str
    name: str
    year: str
    term_name: str | None = None
    day_period: str | None = None
    staff: str | None = None
    units: str | None = None
    url: str | None = None
    sessions: list[LectureSession] = Field(default_factory=list)


class TimetableData(BaseModel):
    timetable: Timetable
    lectures: dict[str, LectureDetail] = Field(default_factory=dict)


class SessionEvent(BaseModel):
    subject_id: str
    name: str
    session_no: int
    date: date
    start_time: time
    end_time: time
    room: str | None = None
    staff: str | None = None
    theme: str | None = None
    note: str | None = None
    url: str | None = None
    year: str
    term: Literal["spring", "fall"]
