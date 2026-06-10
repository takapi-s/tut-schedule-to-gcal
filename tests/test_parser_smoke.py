from tut_gcal.config import AppConfig
from tut_gcal.models import LectureDetail, LectureSession, TimetableData
from tut_gcal.calendar.events import timetable_data_to_events
from tut_gcal.scraper.parser import parse_timetable
from datetime import date, time

MINIMAL_HTML = """
<html><body>
<span id="ctl00_bhHeader_lblBelong">工学部</span>
<select id="ctl00_phContents_ddlTerm"><option value="1" selected></option></select>
<table id="tblLecture"><tbody>
<tr></tr><tr></tr>
<tr><td></td><td><div><div id="x_divDetail">
<span id="x_lblLctCd">ABC123</span>
<span id="x_lblTermName">前期１</span>
<span id="x_lblSbjName"><a href="?lct_year=2025&lct_cd=ABC123">線形代数</a></span>
<span id="x_lblStaffName">山田</span>
<span id="x_lblCredit">2</span>
</div></div></td><td></td><td></td><td></td><td></td></tr>
<tr><td></td><td></td><td></td><td></td><td></td><td></td></tr>
<tr><td></td><td></td><td></td><td></td><td></td><td></td></tr>
<tr><td></td><td></td><td></td><td></td><td></td><td></td></tr>
<tr><td></td><td></td><td></td><td></td><td></td><td></td></tr>
<tr><td></td><td></td><td></td><td></td><td></td><td></td></tr>
</tbody></table>
<table id="tblOhters"><tbody><tr></tr><tr></tr></tbody></table>
</body></html>
"""


def test_parse_minimal_html():
    timetable = parse_timetable(MINIMAL_HTML)
    assert timetable.year == "2025"
    assert timetable.term == "spring"
    assert timetable.first_half[0][0] is not None
    assert timetable.first_half[0][0].name == "線形代数"


def test_timetable_data_to_events():
    timetable = parse_timetable(MINIMAL_HTML)
    subject = timetable.first_half[0][0]
    assert subject is not None

    data = TimetableData(
        timetable=timetable,
        lectures={
            subject.id: LectureDetail(
                subject_id=subject.id,
                name=subject.name,
                year=timetable.year,
                sessions=[
                    LectureSession(
                        session_no=1,
                        date=date(2025, 4, 10),
                        period=1,
                        start_time=time(8, 50),
                        end_time=time(10, 20),
                        room="A101",
                    )
                ],
            )
        },
    )

    events = timetable_data_to_events(data)
    assert len(events) == 1
    assert events[0].room == "A101"
    assert events[0].date.isoformat() == "2025-04-10"
