from __future__ import annotations

from dataclasses import dataclass

from .data_store import norm_id
from .errors import forbidden, invalid_request, not_found

ROLES = {"teen", "parent", "coach"}


@dataclass(frozen=True)
class Caller:
    caller_id: str
    role: str


def resolve_caller(caller_id, role, store) -> Caller:
    if role not in ROLES:
        raise forbidden("role must be one of: teen, parent, coach.")
    cid = norm_id(caller_id)
    if role == "teen" and cid in store.students:
        return Caller(cid, role)
    if role == "parent" and cid in store.parents:
        return Caller(cid, role)
    if role == "coach" and cid in store.coaches:
        return Caller(cid, role)
    raise forbidden(f"caller {caller_id!r} is not a recognised {role}.")


def accessible_student_ids(caller: Caller, store) -> set[str]:
    if caller.role == "teen":
        return {caller.caller_id}
    if caller.role == "parent":
        return {norm_id(s) for s in store.parents[caller.caller_id]["student_ids"]}
    return {norm_id(s) for s in store.coaches[caller.caller_id]["student_ids"]}


def require_student(caller: Caller, student_id, store) -> str:
    if student_id is None or str(student_id).strip() == "":
        raise invalid_request("student_id is required.")
    sid = norm_id(student_id)
    if sid not in store.students:
        raise not_found(f"student {student_id!r} does not exist.")
    if sid not in accessible_student_ids(caller, store):
        raise forbidden(
            f"caller {caller.caller_id} ({caller.role}) is not allowed to act for {sid}."
        )
    return sid