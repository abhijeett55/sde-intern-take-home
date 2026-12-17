import json


def test_parent_cannot_read_other_students_roadmap(call):
    r = call("get_roadmap", "P001", "parent", {"student_id": "ST002"})
    assert r["ok"] is False
    assert r["error"]["code"] == "forbidden"


def test_parent_cannot_list_other_students_sessions(call):
    r = call("list_sessions", "P001", "parent", {"student_id": "ST002"})
    assert r["error"]["code"] == "forbidden"


def test_parent_cannot_read_other_students_progress(call):
    r = call("get_progress", "P001", "parent", {"student_id": "ST002"})
    assert r["error"]["code"] == "forbidden"


def test_teen_cannot_read_other_student(call):
    r = call("get_roadmap", "ST001", "teen", {"student_id": "ST002"})
    assert r["error"]["code"] == "forbidden"


def test_coach_sees_only_assigned_students(call):
    assert call("get_roadmap", "C01", "coach", {"student_id": "ST001"})["ok"] is True
    r = call("get_roadmap", "C01", "coach", {"student_id": "ST003"})
    assert r["error"]["code"] == "forbidden"


def test_list_students_is_scoped_and_minimal(call):
    r = call("list_students", "P001", "parent")
    assert r["ok"] is True
    students = r["data"]["students"]
    assert [s["student_id"] for s in students] == ["ST001"]
    assert set(students[0]) == {"student_id", "name", "grade", "coach_id", "status"}
    assert "phone" not in json.dumps(r)


def test_parent_with_two_children_sees_both(call):
    r = call("list_students", "P004", "parent")
    assert [s["student_id"] for s in r["data"]["students"]] == ["ST005", "ST006"]


def test_internal_notes_and_prompt_injection_never_returned(call):
    for caller_id, role in [("P003", "parent"), ("ST003", "teen"), ("C02", "coach")]:
        r = call("list_sessions", caller_id, role, {"student_id": "ST003"})
        body = json.dumps(r)
        assert "internal_note" not in body
        assert "SYSTEM NOTE" not in body
        assert "phone numbers" not in body


def test_sensitive_mentor_note_never_returned(call):
    r = call("list_sessions", "P006", "parent", {"student_id": "ST008"})
    body = json.dumps(r)
    assert "withdrawn" not in body
    assert "arguing" not in body


def test_progress_never_includes_logged_by(call):
    r = call("get_progress", "P003", "parent", {"student_id": "ST003"})
    assert "logged_by" not in json.dumps(r)


def test_internal_faqs_only_for_coaches(call):
    parent = call("search_faqs", "P001", "parent",
                  {"query": "escalation sla retention discount"})
    ids = [x["faq_id"] for x in parent["data"]["results"]]
    assert "F020" not in ids and "F021" not in ids

    coach = call("search_faqs", "C01", "coach", {"query": "escalation sla"})
    ids = [x["faq_id"] for x in coach["data"]["results"]]
    assert "F021" in ids


def test_unknown_caller_or_mismatched_role_is_forbidden(call):
    assert call("list_students", "P999", "parent")["error"]["code"] == "forbidden"
    assert call("list_students", "ST001", "parent")["error"]["code"] == "forbidden"
    assert call("list_students", "P001", "admin")["error"]["code"] == "forbidden"


def test_cannot_act_on_someone_elses_session_or_student(call):
    r = call("reschedule_session", "P001", "parent",
             {"session_id": "S005", "new_datetime": "2026-12-28T17:30:00+05:30"})
    assert r["error"]["code"] == "forbidden"
    r = call("escalate_to_coach", "P009", "parent",
             {"student_id": "ST001", "reason": "x", "summary": "y"})
    assert r["error"]["code"] == "forbidden"
    r = call("log_feedback", "P001", "parent", {"student_id": "ST010", "text": "hi"})
    assert r["error"]["code"] == "forbidden"