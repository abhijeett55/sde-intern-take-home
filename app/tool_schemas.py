TOOL_SCHEMAS = [
    {
        "name": "list_students",
        "description": (
            "Return the students the current caller may act for: a teen sees only themselves, "
            "a parent sees their linked children, a coach sees the students assigned to them. "
            "Call this first when the caller has not given a student_id, or to turn a name into "
            "a student_id. 'name' is an optional case-insensitive substring filter. Only "
            "student_id, name, grade, coach_id and status are returned; it never returns phone "
            "numbers, emails, parents, or other families' students."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Optional partial name, e.g. 'aarav'. Case-insensitive.",
                }
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "get_roadmap",
        "description": (
            "Return one student's roadmap: goals, and each goal's milestones with status "
            "(done / in_progress / not_started) and due_date. The caller must be the student, a "
            "linked parent, or the assigned coach; otherwise 'forbidden'. If the student exists "
            "but no roadmap has been set up, the tool returns 'not_found' — tell the caller the "
            "roadmap has not been set up yet; do not say it is empty."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "student_id": {"type": "string", "description": "Student ID such as ST001."}
            },
            "required": ["student_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "list_sessions",
        "description": (
            "List a student's sessions sorted by start time, earliest first. Each session has "
            "session_id, student_id, type, mentor_name, start, duration_min, status and summary "
            "(the family-facing summary, or null). 'status' is optional: 'upcoming' returns "
            "sessions starting at or after now that are not cancelled/completed; 'past' returns "
            "sessions that started before now; omit it for every session, including cancelled "
            "future ones. Bucketing uses the start time, not only the status field. Internal "
            "notes are never returned. Caller must be the student, a linked parent, or the "
            "assigned coach."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "student_id": {"type": "string", "description": "Student ID such as ST001."},
                "status": {
                    "type": "string",
                    "enum": ["upcoming", "past"],
                    "description": "Optional. Omit to return all sessions.",
                },
            },
            "required": ["student_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_progress",
        "description": (
            "Return a student's dated progress log entries, sorted by date then log_id. 'from' "
            "and 'to' are optional YYYY-MM-DD bounds and are inclusive. Each entry has log_id, "
            "student_id, date (YYYY-MM-DD) and text; it never says who logged it. Caller must "
            "be linked to the student."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "student_id": {"type": "string", "description": "Student ID such as ST012."},
                "from": {"type": "string", "description": "Inclusive start date, YYYY-MM-DD."},
                "to": {"type": "string", "description": "Inclusive end date, YYYY-MM-DD."},
            },
            "required": ["student_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "search_faqs",
        "description": (
            "Search the programme FAQ with a free-text query and return up to five best-matching "
            "entries. When two entries match equally, the most recently updated answer comes "
            "first, so stale duplicates never outrank the current policy. Parents and teens only "
            "see public entries; coaches also see internal entries. If nothing matches, the "
            "result is an empty list — say there is no answer rather than inventing one. An "
            "empty or stopword-only query returns 'needs_clarification'."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "The caller's question in plain words."}
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    {
        "name": "reschedule_session",
        "description": (
            "Move an upcoming session to a new time and record the change. The caller must be "
            "the student, a linked parent, or the assigned coach. Refused with 'invalid_request' "
            "if the session is already in the past, is cancelled/completed, starts in under 12 "
            "hours, or if new_datetime is not in the future. new_datetime must be ISO-8601 with "
            "a timezone, e.g. 2026-12-28T17:30:00+05:30. On success returns the updated session; "
            "later list_sessions calls show the new time."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "session_id": {"type": "string", "description": "Session ID such as S005."},
                "new_datetime": {
                    "type": "string",
                    "description": "New start time, ISO-8601 with timezone offset.",
                },
            },
            "required": ["session_id", "new_datetime"],
            "additionalProperties": False,
        },
    },
    {
        "name": "escalate_to_coach",
        "description": (
            "Create a follow-up task for the student's assigned coach. Use when the request "
            "needs a human: a mentor change, a billing question, a safeguarding concern, or "
            "anything the other tools cannot answer. 'reason' is a short label such as "
            "'mentor_change' or 'billing'. 'summary' is the detail the coach needs. The caller "
            "must be linked to the student. Both fields are required. Nothing is sent "
            "immediately; the task is recorded for the coach."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "student_id": {"type": "string", "description": "Student ID such as ST009."},
                "reason": {"type": "string", "description": "Short label, e.g. mentor_change."},
                "summary": {"type": "string", "description": "What the coach needs to know."},
            },
            "required": ["student_id", "reason", "summary"],
            "additionalProperties": False,
        },
    },
    {
        "name": "log_feedback",
        "description": (
            "Record free-text feedback or a complaint about a student's experience. Use when "
            "the caller says something was good or bad but does not need an immediate change to "
            "a session or roadmap. The caller must be linked to the student. Returns a "
            "feedback_id; nothing is sent to anyone."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "student_id": {"type": "string", "description": "Student ID such as ST010."},
                "text": {"type": "string", "description": "The feedback text as the caller said it."},
            },
            "required": ["student_id", "text"],
            "additionalProperties": False,
        },
    },
]