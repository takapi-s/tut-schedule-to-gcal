from tut_gcal.scraper.navigator import lecture_list_url_for_subject


def test_lecture_list_url_from_syllabus_link():
    url = lecture_list_url_for_subject(
        "https://kyomu.office.tut.ac.jp/Portal/Public/Syllabus/SyllabusSearchStart.aspx"
        "?student=1&lct_year=2026&lct_cd=M2011003c&je_cd=1",
        lct_cd="M2011003c",
        default_year="2026",
    )
    assert url.endswith("LectureList.aspx?lct_year=2026&lct_cd=M2011003c")
