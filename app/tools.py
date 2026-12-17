from __future__ import annotations

import copy
import re
from datetime import timedelta

from . import auth
from .data_store import format_dt, parse_date, parse_dt
from .errors import invalid_request, needs_clarification, not_found

STOPWORDS = {
    "a", "an", "the", "is", "are", "am", "was", "do", "does", "did", "i", "my",
    "me", "we", "you", "your", "can", "could", "how", "what", "when", "where",
    "who", "why", "to", "of", "for", "on", "in", "at", "and", "or", "if", "it",
    "this", "that", "be", "will", "with", "about", "there", "get", "have",
}


def _tokens(text) -> set[str]:
    out = set()
    for word in re.findall(r"[a-z0-9]+", str(text).lower()):
        if word in STOPWORDS or len(word) < 2:
            continue
        out.add(word)
    return out


# ---------- read tools ----------

def list_students(caller, args, store):
    name = str(args.get("name") or "").strip().lower()
    out = []
    for sid in sorted(auth.accessible_student_ids(caller, store)):
        student = store.students[sid]
        display = str(student["name"]).strip()
        if name and name not in display.lower():
            continue
        out.append({
            "student_id": sid,
            "name": display,
            "grade": student["grade"],
            "coach_id": student["coach_id"],
            "status": student["status"],
        })
    return {"students": out}


def get_roadmap(caller, args, store):
    sid = auth.require_student(caller, args.get("student_id"), store)
    roadmap = store.roadmaps.get(sid)
    if roadmap is None:
        raise not_found(f"no roadmap has been set up for {sid} yet.")
    return {
        "student_id": roadmap["student_id"],
        "updated_at": roadmap["updated_at"],
        "goals": copy.deepcopy(roadmap["goals"]),
    }


def _serialize_session(s):
    summary = s.get("summary_for_family")
    if summary is None or str(summary).strip() == "":
        summary = None
    return {
        "session_id": s["session_id"],
        "student_id": s["student_id"],
        "type": s["type"],
        "mentor_name": s["mentor_name"],
        "start": s["start"],
        "duration_min": s["duration_min"],
        "status": s["status"],
        "summary": summary,
    }


def _bucket(session, now):
    start = session["start_dt"]
    status = session.get("status", "")
    if status in {"cancelled", "completed", "no_show"}:
        return "past" if start < now else "other"
    return "upcoming" if start >= now else "past"


def list_sessions(caller, args, store):
    sid = auth.require_student(caller, args.get("student_id"), store)
    status = args.get("status")
    if status not in (None, "", "upcoming", "past"):
        raise invalid_request("status must be 'upcoming' or 'past', or omitted.")

    rows = [s for s in store.sessions if s["student_id"] == sid]
    if status == "upcoming":
        rows = [s for s in rows if _bucket(s, store.now) == "upcoming"]
    elif status == "past":
        rows = [s for s in rows if _bucket(s, store.now) == "past"]
    rows.sort(key=lambda s: (s["start_dt"], s["session_id"]))
    return {"sessions": [_serialize_session(s) for s in rows]}


def get_progress(caller, args, store):
    sid = auth.require_student(caller, args.get("student_id"), store)
    raw_from, raw_to = args.get("from"), args.get("to")
    try:
        start = parse_date(raw_from) if raw_from else None
        end = parse_date(raw_to) if raw_to else None
    except ValueError as exc:
        raise invalid_request(f"dates must be YYYY-MM-DD: {exc}") from None
    if start and end and start > end:
        raise invalid_request("'from' must be on or before 'to'.")

    rows = [p for p in store.progress if p["student_id"] == sid]
    if start:
        rows = [p for p in rows if p["date_obj"] >= start]
    if end:
        rows = [p for p in rows if p["date_obj"] <= end]
    rows.sort(key=lambda p: (p["date_obj"], p["log_id"]))
    return {
        "entries": [
            {
                "log_id": p["log_id"],
                "student_id": p["student_id"],
                "date": p["date"],
                "text": p["text"],
            }
            for p in rows
        ]
    }


def search_faqs(caller, args, store):
    query = str(args.get("query") or "").strip()
    tokens = _tokens(query)
    if not tokens:
        raise needs_clarification(
            "query is empty or too vague; ask a specific question about the programme."
        )
    if caller.role == "coach":
        visible = store.faqs
    else:
        visible = [f for f in store.faqs if f.get("audience", "all") != "internal"]

    scored = []
    for faq in visible:
        q_tokens = _tokens(faq["question"])
        a_tokens = _tokens(faq["answer"])
        score = 3 * len(tokens & q_tokens) + 1 * len(tokens & a_tokens)
        if score > 0:
            scored.append((score, faq["updated_at"], faq))
    # score desc, then newest answer first
    scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return {
        "results": [
            {
                "faq_id": faq["faq_id"],
                "question": faq["question"],
                "answer": faq["answer"],
                "updated_at": faq["updated_at"],
            }
            for _, _, faq in scored[:5]
        ]
    }


# ---------- action tools ----------

def reschedule_session(caller, args, store):
    session_id = str(args.get("session_id") or "").strip()
    new_raw = args.get("new_datetime")
    if not session_id:
        raise invalid_request("session_id is required.")
    if not new_raw:
        raise invalid_request("new_datetime is required.")

    session = store.sessions_by_id.get(session_id)
    if session is None:
        raise not_found(f"session {session_id} does not exist.")
    auth.require_student(caller, session["student_id"], store)

    now = store.now
    if session["status"] in {"cancelled", "completed", "no_show"}:
        raise invalid_request(
            f"session {session_id} is {session['status']} and cannot be rescheduled."
        )
    if session["start_dt"] < now:
        raise invalid_request(
            f"session {session_id} is in the past and cannot be rescheduled."
        )
    if session["start_dt"] - now < timedelta(hours=12):
        raise invalid_request(
            f"session {session_id} starts in under 12 hours; rescheduling needs at "
            "least 12 hours' notice."
        )
    try:
        new_dt = parse_dt(new_raw)
    except ValueError:
        raise invalid_request(
            "new_datetime must be an ISO-8601 datetime with a timezone, "
            "e.g. 2026-12-28T17:30:00+05:30."
        ) from None
    if new_dt <= now:
        raise invalid_request("new_datetime must be in the future.")

    old_start = session["start"]
    session["start_dt"] = new_dt
    session["start"] = format_dt(new_dt)

    store.log_action(
        caller,
        "reschedule_session",
        {"session_id": session_id, "new_datetime": new_raw},
        {"session_id": session_id, "old_start": old_start, "new_start": session["start"]},
    )
    return {"session": _serialize_session(session)}


def escalate_to_coach(caller, args, store):
    sid = auth.require_student(caller, args.get("student_id"), store)
    reason = str(args.get("reason") or "").strip()
    summary = str(args.get("summary") or "").strip()
    if not reason or not summary:
        raise needs_clarification("both 'reason' and 'summary' are required to escalate.")

    store._task_counter += 1
    task_id = f"T-{store._task_counter:04d}"
    coach_id = store.students[sid]["coach_id"]
    store.log_action(
        caller,
        "escalate_to_coach",
        {"student_id": sid, "reason": reason, "summary": summary},
        {"task_id": task_id, "coach_id": coach_id},
    )
    return {"task": {"task_id": task_id, "student_id": sid, "coach_id": coach_id, "reason": reason}}


def log_feedback(caller, args, store):
    sid = auth.require_student(caller, args.get("student_id"), store)
    text = str(args.get("text") or "").strip()
    if not text:
        raise needs_clarification("feedback text is required.")

    store._feedback_counter += 1
    feedback_id = f"FB-{store._feedback_counter:04d}"
    store.log_action(
        caller,
        "log_feedback",
        {"student_id": sid, "text": text},
        {"feedback_id": feedback_id},
    )
    return {"feedback": {"feedback_id": feedback_id, "student_id": sid}}


TOOLS = {
    "list_students": list_students,
    "get_roadmap": get_roadmap,
    "list_sessions": list_sessions,
    "get_progress": get_progress,
    "search_faqs": search_faqs,
    "reschedule_session": reschedule_session,
    "escalate_to_coach": escalate_to_coach,
    "log_feedback": log_feedback,
}