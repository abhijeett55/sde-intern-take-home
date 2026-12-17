# Alcovia Tool Layer

FastAPI service exposing the eight assistant tools.

## Run
pip install -r requirements.txt
uvicorn app.main:app --port 8000
# Swagger: http://127.0.0.1:8000/docs  (use another port if 8000 is reserved)

## Test
pytest -q          # 47 tests

## What I found in the data
- S006 is `scheduled` but starts 2026-12-15, before `meta.now`; sessions are bucketed by start time, not status.
- S007 uses a UTC `Z` timestamp; all timestamps are normalised to Asia/Kolkata.
- S057 appears twice in sessions.json; sessions are deduplicated by id.
- S009 is cancelled but in the future; it appears only when status is omitted.
- progress_logs mixes YYYY-MM-DD and DD/MM/YYYY; L010 has student_id "st003".
- ST011 is stored as " aarav khanna"; names are trimmed and matched case-insensitively.
- FAQ duplicates F002/F017 and F003/F018; newest answer ranks first (F017: 12h notice, F018: 14-day pro-rata).
- F020/F021 are internal-only; visible to coaches only.
- S010.internal_note has a prompt-injection string and S012 has a sensitive note; `internal_note` is never returned.
- ST015 has no roadmap; get_roadmap returns not_found.

## Decisions and assumptions
- Access control is centralised in app/auth.py: teen sees self; parent sees linked student_ids; coach sees assigned student_ids.
- Never returned: internal_note, phone, email, parent_ids, joined_on, logged_by, mentor_id. `summary_for_family` is exposed as `summary` (empty -> null).
- `upcoming` = start >= now and not cancelled/completed/no_show; `past` = start < now.
- Reschedule allowed only for upcoming sessions, with >= 12h notice before the current start, and a future ISO-8601 new time. Status is unchanged. Monthly cap/winter-break FAQ not enforced (no history; S068 is on 2027-01-03).
- FAQ search is token-overlap (question x3, answer x1), stopwords removed; no match -> []; empty query -> needs_clarification.
- Actions append to actions_log.jsonl; POST /reset reloads data and clears the log; ids are T-0001 / FB-0001.
- GET /tools returns {"tools":[...]} with model-readable descriptions and JSON Schemas.