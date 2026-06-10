from pathlib import Path

from tut_gcal.scraper.lecture_parser import parse_lecture_list

FIXTURE = Path(__file__).parent / "fixtures" / "lecture_list_sample.html"


def test_parse_lecture_list_sample():
    html = FIXTURE.read_text(encoding="utf-8")
    detail = parse_lecture_list(html)

    assert detail.subject_id == "M2011003c"
    assert detail.name == "研究者倫理"
    assert detail.year == "2026"
    assert detail.day_period == "水1～1"
    assert len(detail.sessions) >= 2
    assert detail.sessions[0].date.isoformat() == "2026-04-15"
    assert detail.sessions[0].start_time.isoformat() == "08:50:00"
    assert detail.sessions[0].end_time.isoformat() == "10:20:00"
