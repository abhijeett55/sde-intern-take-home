# Project Structure

```text
sde-intern-take-home/
│
├── app/
│   ├── __init__.py
│   ├── auth.py              # Caller identity and access control
│   ├── data_store.py        # Data loading, normalization and persistence
│   ├── errors.py            # Error handling and error codes
│   ├── main.py              # FastAPI application and API routes
│   ├── tool_schemas.py      # Model-facing tool descriptions and schemas
│   └── tools.py             # Eight tool handlers and dispatch logic
│
├── data/
│   ├── coaches.json
│   ├── faqs.json
│   ├── meta.json
│   ├── parents.json
│   ├── progress_logs.json
│   ├── roadmaps.json
│   ├── sample_calls.json
│   ├── sessions.json
│   └── students.json
│
├── tests/
│   ├── conftest.py          # Shared pytest configuration
│   ├── test_actions.py      # Action validation and persistence tests
│   ├── test_data.py         # Data normalization and edge-case tests
│   └── test_privacy.py      # Authorization and privacy tests
│
├── .gitignore
├── actions_log.jsonl        # Runtime action log
├── ASSIGNMENT.md            # Original take-home assignment
├── BUILD_PLAN.md            # Implementation plan
├── conftest.py              # Root pytest path configuration
├── README.md                # Project documentation
├── requirements.txt         # Python dependencies
└── structure.md              # Project structure documentation
```

## Key Components

- **app/** — Contains the FastAPI service, centralized authorization, data management, error handling, tool schemas, and tool implementations.
- **data/** — Contains the original synthetic JSON datasets provided with the assignment.
- **tests/** — Contains automated tests covering privacy, data handling, and action execution.
- **actions_log.jsonl** — Stores successful actions performed through the service.
- **README.md** — Explains installation, execution, architecture, and implementation decisions.
- **BUILD_PLAN.md** — Documents the development approach and implementation plan.
- **ASSIGNMENT.md** — Preserves the original assignment requirements.
