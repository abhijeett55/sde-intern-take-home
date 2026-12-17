# Project Structure

```text
alcovia-tools/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI app, routes
│   ├── auth.py              # Identity resolution & access control
│   ├── data_store.py        # Load/reset data, indexes, date parsing
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── students.py
│   │   ├── roadmap.py
│   │   ├── sessions.py
│   │   ├── progress.py
│   │   ├── faqs.py
│   │   └── actions.py       # Reschedule, escalate, feedback
│   └── errors.py            # Error helpers
├── data/                    # Copy of original data
├── tests/
│   ├── test_privacy.py
│   ├── test_sessions.py
│   ├── test_actions.py
│   ├── test_faqs.py
│   ├── test_progress.py
│   └── test_errors.py
├── actions_log.jsonl        # Created at runtime
├── requirements.txt
├── README.md
└── PLAN.md
```
