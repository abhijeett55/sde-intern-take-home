def test_list_sessions_matches_sample(call):
    r = call("list_sessions", "ST001", "teen", {"student_id": "ST001", "status": "upcoming"})
    sessions = r["data"]["sessions"]
    assert [s["session_id"] for s in sessions] == ["S001", "S016"]
    assert sessions[0] == {
        "session_id": "S001", "student_id": "ST001", "type": "mentor_1on1",
        "mentor_name": "Karan Oberoi", "start": "2026-12-22T18:00:00+05:30",
        "duration_min": 45, "status": "scheduled", "summary": None,
    }


def test_stale_status_field_is_not_trusted(call):
    upcoming = call("list_sessions", "P002", "parent",
                    {"student_id": "ST002", "status": "upcoming"})
    assert [s["session_id"] for s in upcoming["data"]["sessions"]] == ["S020"]
    past = call("list_sessions", "P002", "parent", {"student_id": "ST002", "status": "past"})
    assert "S006" in [s["session_id"] for s in past["data"]["sessions"]]


def test_utc_timestamp_normalised_to_ist(call):
    r = call("list_sessions", "P008", "parent",
             {"student_id": "ST007", "status": "upcoming"})
    first = r["data"]["sessions"][0]
    assert first["session_id"] == "S007"
    assert first["start"] == "2026-12-21T11:30:00+05:30"


def test_cancelled_future_session_only_in_unfiltered_list(call):
    args = {"student_id": "ST004"}
    all_ids = [s["session_id"] for s in call("list_sessions", "P005", "parent", args)["data"]["sessions"]]
    assert "S009" in all_ids
    up = call("list_sessions", "P005", "parent", {**args, "status": "upcoming"})
    past = call("list_sessions", "P005", "parent", {**args, "status": "past"})
    assert "S009" not in [s["session_id"] for s in up["data"]["sessions"]]
    assert "S009" not in [s["session_id"] for s in past["data"]["sessions"]]


def test_duplicate_session_returned_once(call):
    ids = [s["session_id"] for s in
           call("list_sessions", "P012", "parent", {"student_id": "ST012"})["data"]["sessions"]]
    assert ids.count("S057") == 1
    assert len(ids) == len(set(ids))


def test_summary_mapping(call):
    r = call("list_sessions", "P003", "parent", {"student_id": "ST003", "status": "past"})
    s010 = [s for s in r["data"]["sessions"] if s["session_id"] == "S010"][0]
    assert s010["summary"] == "Presented app wireframes and got feedback."

    r = call("list_sessions", "P009", "parent", {"student_id": "ST009", "status": "past"})
    s011 = [s for s in r["data"]["sessions"] if s["session_id"] == "S011"][0]
    assert s011["summary"] is None


def test_invalid_status_arg(call):
    r = call("list_sessions", "P001", "parent",
             {"student_id": "ST001", "status": "cancelled"})
    assert r["error"]["code"] == "invalid_request"


def test_roadmap_matches_sample(call):
    r = call("get_roadmap", "ST001", "teen", {"student_id": "ST001"})
    assert r["ok"] is True
    assert [g["goal_id"] for g in r["data"]["goals"]] == ["ST001-G1", "ST001-G2"]


def test_student_without_roadmap_is_not_found(call):
    r = call("get_roadmap", "P015", "parent", {"student_id": "ST015"})
    assert r["error"]["code"] == "not_found"


def test_unknown_student_is_not_found(call):
    r = call("get_roadmap", "P015", "parent", {"student_id": "ST999"})
    assert r["error"]["code"] == "not_found"


def test_progress_matches_sample(call):
    r = call("get_progress", "P012", "parent",
             {"student_id": "ST012", "from": "2026-11-01", "to": "2026-12-21"})
    assert [e["log_id"] for e in r["data"]["entries"]] == ["L045", "L046", "L047", "L048"]


def test_progress_normalises_lowercase_id_and_sorts(call):
    r = call("get_progress", "P003", "parent", {"student_id": "ST003"})
    entries = r["data"]["entries"]
    assert [e["log_id"] for e in entries] == ["L010", "L009", "L011", "L012"]
    assert entries[0]["student_id"] == "ST003"
    assert entries[0]["date"] == "2026-11-02"


def test_progress_parses_dd_mm_yyyy(call):
    r = call("get_progress", "P002", "parent",
             {"student_id": "ST002", "from": "2026-12-01", "to": "2026-12-31"})
    entries = r["data"]["entries"]
    assert [e["log_id"] for e in entries] == ["L005", "L006", "L057"]
    assert entries[1]["date"] == "2026-12-17"


def test_progress_rejects_bad_ranges(call):
    r = call("get_progress", "P002", "parent",
             {"student_id": "ST002", "from": "2026-12-31", "to": "2026-12-01"})
    assert r["error"]["code"] == "invalid_request"
    r = call("get_progress", "P002", "parent",
             {"student_id": "ST002", "from": "2026-13-01"})
    assert r["error"]["code"] == "invalid_request"


def test_faq_best_match_first(call):
    r = call("search_faqs", "ST004", "teen", {"query": "how long is a mentor session"})
    assert r["data"]["results"][0]["faq_id"] == "F004"


def test_newest_duplicate_answer_ranks_first(call):
    r = call("search_faqs", "P001", "parent", {"query": "reschedule a session"})
    ids = [x["faq_id"] for x in r["data"]["results"]]
    assert ids.index("F017") < ids.index("F002")

    r = call("search_faqs", "P001", "parent", {"query": "refund policy"})
    ids = [x["faq_id"] for x in r["data"]["results"]]
    assert ids.index("F018") < ids.index("F003")


def test_no_match_returns_empty_not_a_guess(call):
    r = call("search_faqs", "P001", "parent", {"query": "quantum blockchain"})
    assert r["ok"] is True
    assert r["data"]["results"] == []


def test_empty_query_needs_clarification(call):
    r = call("search_faqs", "P001", "parent", {"query": "   "})
    assert r["error"]["code"] == "needs_clarification"


def test_name_filter_is_trimmed_and_case_insensitive(call):
    r = call("list_students", "C02", "coach", {"name": "AARAV"})
    assert [s["student_id"] for s in r["data"]["students"]] == ["ST003", "ST011"]