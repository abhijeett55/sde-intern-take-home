from __future__ import annotations

from fastapi import Body, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from . import auth
from .data_store import Store
from .errors import ToolError
from .tool_schemas import TOOL_SCHEMAS
from .tools import TOOLS

app = FastAPI(title="Alcovia Tool Layer", version="1.0")
store = Store()


def ok(data) -> dict:
    return {"ok": True, "data": data}


def fail(code: str, message: str) -> dict:
    return {"ok": False, "error": {"code": code, "message": message}}

@app.exception_handler(RequestValidationError)
async def on_validation_error(request, exc):
    return JSONResponse(fail(
        "invalid_request",
        "request body must be a JSON object with caller_id, role and args.",
    ))



@app.get("/tools")
def list_tools():
    return {"tools": TOOL_SCHEMAS}


@app.post("/reset")
def reset():
    store.reset()
    return ok({"reset": True})



@app.post("/tools/{tool_name}")
def call_tool(tool_name: str, body: dict = Body(...)):
    caller_id = body.get("caller_id")
    role = body.get("role")
    args = body.get("args", {})
    if not caller_id or not role or not isinstance(args, dict):
        return JSONResponse(fail(
            "invalid_request",
            "caller_id, role and args are required; args must be an object.",
        ))

    handler = TOOLS.get(tool_name)
    if handler is None:
        return JSONResponse(fail("not_found", f"unknown tool {tool_name!r}."))

    try:
        caller = auth.resolve_caller(caller_id, role, store)
        data = handler(caller, args, store)
    except ToolError as exc:
        return JSONResponse(fail(exc.code, exc.message))
    return JSONResponse(ok(data))