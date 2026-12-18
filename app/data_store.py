from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")
ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

# ACTIONS_LOG = ROOT / "actions_log.jsonl"
ACTIONS_LOG = Path("/tmp/actions_log.jsonl")

DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y")


def parse_dt(value: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("empty datetime")
    s = value.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=IST)
    return dt.astimezone(IST)


def format_dt(dt: datetime) -> str:
    return dt.astimezone(IST).isoformat(timespec="seconds")


def parse_date(value: str) -> date:
    s = str(value).strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"unsupported date format: {value!r}")


def norm_id(value) -> str:
    return str(value).strip().upper()


class Store:
    def __init__(self):
        self.reset()

    def reset(self) -> None:
        raw = {
            path.stem: json.loads(path.read_text(encoding="utf-8"))
            for path in DATA_DIR.glob("*.json")
        }
        self.raw = raw
        self.now = parse_dt(raw["meta"]["now"])

        self.students = {norm_id(s["student_id"]): s for s in raw["students"]}
        self.parents = {norm_id(p["parent_id"]): p for p in raw["parents"]}
        self.coaches = {norm_id(c["coach_id"]): c for c in raw["coaches"]}
        self.roadmaps = {norm_id(r["student_id"]): r for r in raw["roadmaps"]}
        self.sessions = self._load_sessions(raw["sessions"])
        self.sessions_by_id = {s["session_id"]: s for s in self.sessions}
        self.progress = self._load_progress(raw["progress_logs"])
        self.faqs = raw["faqs"]

        self._task_counter = 0
        self._feedback_counter = 0
        ACTIONS_LOG.write_text("", encoding="utf-8")

    @staticmethod
    def _load_sessions(rows):
        out, seen = [], set()
        for row in rows:
            sid = row["session_id"]
            if sid in seen:  # S057 appears twice in the source file
                continue
            seen.add(sid)
            record = dict(row)
            record["student_id"] = norm_id(record["student_id"])
            record["start_dt"] = parse_dt(record["start"])
            record["start"] = format_dt(record["start_dt"])  # normalise to IST
            out.append(record)
        return out

    @staticmethod
    def _load_progress(rows):
        out = []
        for row in rows:
            record = dict(row)
            record["student_id"] = norm_id(record["student_id"])
            parsed = parse_date(record["date"])  # handles DD/MM/YYYY
            record["date_obj"] = parsed
            record["date"] = parsed.isoformat()
            out.append(record)
        return out

    def log_action(self, caller, tool: str, args: dict, result: dict) -> None:
        record = {
            "timestamp": format_dt(self.now),
            "caller_id": caller.caller_id,
            "role": caller.role,
            "tool": tool,
            "args": args,
            "result": result,
        }
        with ACTIONS_LOG.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")