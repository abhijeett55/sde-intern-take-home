import json

from app.data_store import ACTIONS_LOG


def test_reschedule_matches_sample_and_persists(call):
    r = call("reschedule_session", "P014", "parent",
             {"session_id": "S005", "new_datetime": "2026-12-28T17:30:00+05:30"})
    assert r["ok"] is True
    assert r["data"]["session"] == {
        "session_id": "S005", "student_id": "ST014", "type": "mentor_1on1",
        "mentor_name": "Nikhil Desai", "start": "2026-12-28T17:30:00+05:30",
        "duration_min": 45, "status": "scheduled", "summary": None,
    }
    after = call("list_sessions", "P014", "parent",
                 {"student_id": "ST014", "status": "upcoming"})
    starts = {s["session_id"]: s["start"] for s in after["data"]["sessions"]}
    assert starts["S005"] == "2026-12-28T17:30:00+05:30"


def test_cannot_reschedule_past_session(call):
    r = call("reschedule_session", "P002", "parent",
             {"session_id": "S006", "new_datetime": "2027-01-10T17:00:00+05:30"})
    assert r["error"]["code"] == "invalid_request"


def test_cannot_reschedule_cancelled_session(call):
    r = call("reschedule_session", "P005", "parent",
             {"session_id": "S009", "new_datetime": "2027-01-10T17:00:00+05:30"})
    assert r["error"]["code"] == "invalid_request"


def test_cannot_reschedule_within_12_hours(call):
    # S007 starts 2026-12-21T11:30 IST, only 90 minutes after meta.now
    r = call("reschedule_session", "P008", "parent",
             {"session_id": "S007", "new_datetime": "2027-01-10T17:00:00+05:30"})
    assert r["error"]["code"] == "invalid_request"


def test_cannot_reschedule_into_the_past(call):
    r = call("reschedule_session", "P014", "parent",
             {"session_id": "S005", "new_datetime": "2026-12-01T17:30:00+05:30"})
    assert r["error"]["code"] == "invalid_request"


def test_bad_datetime_is_rejected(call):
    r = call("reschedule_session", "P014", "parent",
             {"session_id": "S005", "new_datetime": "tomorrow evening"})
    assert r["error"]["code"] == "invalid_request"


def test_unknown_session_is_not_found(call):
    r = call("reschedule_session", "P014", "parent",
             {"session_id": "S999", "new_datetime": "2026-12-28T17:30:00+05:30"})
    assert r["error"]["code"] == "not_found"


def test_refused_action_changes_nothing(call):
    call("reschedule_session", "P002", "parent",
         {"session_id": "S006", "new_datetime": "2027-01-10T17:00:00+05:30"})
    r = call("list_sessions", "P002", "parent", {"student_id": "ST002"})
    s006 = [s for s in r["data"]["sessions"] if s["session_id"] == "S006"][0]
    assert s006["start"] == "2026-12-15T17:00:00+05:30"


def test_escalate_matches_sample_and_ids_are_unique(call):
    r = call("escalate_to_coach", "P009", "parent", {
        "student_id": "ST009",
        "reason": "mentor_change",
        "summary": "Parent asked to change Vivaan's mentor; prefers weekday evenings after 6 PM.",
    })
    assert r["ok"] is True
    task = r["data"]["task"]
    assert task == {"task_id": "T-0001", "student_id": "ST009",
                    "coach_id": "C02", "reason": "mentor_change"}

    second = call("escalate_to_coach", "P009", "parent", {
        "student_id": "ST009", "reason": "billing", "summary": "Ask about invoice."})
    assert second["data"]["task"]["task_id"] == "T-0002"


def test_escalate_requires_reason_and_summary(call):
    r = call("escalate_to_coach", "P009", "parent",
             {"student_id": "ST009", "reason": "", "summary": "x"})
    assert r["error"]["code"] == "needs_clarification"


def test_log_feedback_matches_sample(call):
    r = call("log_feedback", "ST010", "teen",
             {"student_id": "ST010", "text": "The last workshop was too fast."})
    assert r["data"]["feedback"] == {"feedback_id": "FB-0001", "student_id": "ST010"}


def test_log_feedback_requires_text(call):
    r = call("log_feedback", "ST010", "teen", {"student_id": "ST010", "text": "  "})
    assert r["error"]["code"] == "needs_clarification"


def test_action_log_and_reset(client, call):
    call("log_feedback", "ST010", "teen", {"student_id": "ST010", "text": "good"})
    call("escalate_to_coach", "P009", "parent",
         {"student_id": "ST009", "reason": "x", "summary": "y"})
    call("reschedule_session", "P014", "parent",
         {"session_id": "S005", "new_datetime": "2026-12-28T17:30:00+05:30"})

    lines = ACTIONS_LOG.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 3
    last = json.loads(lines[-1])
    assert last["tool"] == "reschedule_session"
    assert last["caller_id"] == "P014"

    assert client.post("/reset").json()["ok"] is True
    assert ACTIONS_LOG.read_text(encoding="utf-8").strip() == ""

    after = call("list_sessions", "P014", "parent",
                 {"student_id": "ST014", "status": "upcoming"})
    starts = {s["session_id"]: s["start"] for s in after["data"]["sessions"]}
    assert starts["S005"] == "2026-12-29T16:30:00+05:30"


def test_unknown_tool_and_malformed_requests(client):
    r = client.post("/tools/delete_everything",
                    json={"caller_id": "P001", "role": "parent", "args": {}}).json()
    assert r["error"]["code"] == "not_found"

    r = client.post("/tools/list_students", json={"args": {}}).json()
    assert r["error"]["code"] == "invalid_request"


def test_tools_listing(client):
    tools = client.get("/tools").json()["tools"]
    assert len(tools) == 8
    for t in tools:
        assert t["name"] and t["description"]
        assert t["parameters"]["type"] == "object"
    assert {t["name"] for t in tools} == {
        "list_students", "get_roadmap", "list_sessions", "get_progress",
        "search_faqs", "reschedule_session", "escalate_to_coach", "log_feedback",
    }