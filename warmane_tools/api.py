"""Optional local HTTP service. Run with uvicorn warmane_tools.api:app --no-access-log."""
import logging
import sqlite3
import time
from typing import Annotated, Literal

from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi import Depends, FastAPI, Query, Response
from html import escape
from fastapi.responses import HTMLResponse, JSONResponse

from warmane import ErrorCode, Warmane, WarmaneError, __version__

app = FastAPI(title="Warmane Wrapper", version=__version__,
              description="Public reads and local history. Check status on each returned record.")
log = logging.getLogger("uvicorn.error")


def client():
    with Warmane() as wrapper:
        yield wrapper


Client = Annotated[Warmane, Depends(client)]


@app.middleware("http")
async def log_request(request, call_next):
    started = time.monotonic()
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    route = getattr(request.scope.get("route"), "path", "unknown")
    log.info("%s %s %s %.3fs", request.method, route, response.status_code, time.monotonic()-started)
    return response


@app.exception_handler(RequestValidationError)
async def validation_failure(request, exc):
    response = await request_validation_exception_handler(request, exc)
    response.headers["X-Warmane-Error"] = ErrorCode.KHADGAR.name
    return response


@app.exception_handler(ValueError)
async def bad_input(request, exc):
    return JSONResponse({"detail": ErrorCode.KHADGAR.value, "code": ErrorCode.KHADGAR.name}, status_code=422)


@app.exception_handler(WarmaneError)
async def wrapper_failure(request, exc):
    return JSONResponse({"code": exc.code, "detail": ErrorCode[exc.code].value}, status_code=503)


@app.exception_handler(sqlite3.Error)
@app.exception_handler(OSError)
async def storage_failure(request, exc):
    return JSONResponse({"detail": ErrorCode.BOLVAR.value, "code": ErrorCode.BOLVAR.name}, status_code=503)


def result(records, response):
    if records and all(r["data"] is None for r in records):
        response.status_code = {"cache_miss": 404, "throttled": 429, "denied": 403,
                                "invalid": 502, "unavailable": 503}.get(records[0]["status"], 502)
    return records


@app.get("/health")
def health(c: Client):
    c.store.db.execute("SELECT 1 FROM cache LIMIT 1").fetchone()
    return {"status": "ok"}


@app.get("/characters/{realm}/{name}")
def character(realm: str, name: str, c: Client, response: Response,
              section: Annotated[list[Literal["snapshot","stats","progression","gearsets"]], Query()] = ["snapshot"]):
    """Repeat section to combine reads. This operation never records history."""
    return result(c.character(name, realm, section), response)


@app.get("/characters/{realm}/{name}/history")
def history(realm: str, name: str, c: Client):
    """Only locally tracked observations are available."""
    return c.history(name, realm)


@app.get("/uwu/{realm}/{name}/{spec}")
def uwu(realm: str, name: str, spec: Literal["1","2","3"], c: Client, response: Response):
    return result(c.uwu(name, realm, spec), response)


@app.get("/references/{kind}")
def reference(kind: Literal["gems","glyphs","enchants"], c: Client, response: Response):
    return result(c.reference(kind), response)


@app.get("/site/{page}")
def site(page: str, c: Client, response: Response,
         filters: Annotated[list[str] | None, Query()] = None):
    """Pass each ordered board filter as a separate filters parameter."""
    return result(c.site(page, *(filters or [])), response)


def derived(data, response):
    return result(data, response) if isinstance(data, list) else data


@app.get("/characters/{realm}/{name}/analysis")
def analyze(realm: str, name: str, c: Client, response: Response, resolve: bool = False):
    return derived(c.analyze(name, realm, resolve), response)


@app.get("/characters/{realm}/{name}/readiness")
def readiness(realm: str, name: str, c: Client, response: Response,
              minimum_gs: Annotated[int | None, Query(ge=0)] = None,
              minimum_ilvl: Annotated[float | None, Query(ge=0)] = None,
              required: Annotated[list[int] | None, Query()] = None):
    return derived(c.readiness(name, realm, minimum_gs, minimum_ilvl, required or []), response)


@app.get("/compare/{realm}/{name}/{other_realm}/{other}")
def compare(realm: str, name: str, other_realm: str, other: str, c: Client, response: Response):
    return derived(c.compare(name, realm, other, other_realm), response)


@app.get("/guilds/{realm}/{guild}")
def guild_data(realm: str, guild: str, c: Client):
    return c.guild(guild, realm)


@app.get("/guilds/{realm}/{guild}/dashboard", response_class=HTMLResponse)
def dashboard(realm: str, guild: str, c: Client):
    """Current tracked characters only. Personal achievements can predate membership."""
    members = c.guild(guild, realm)["members"]
    rows = []
    for member in members:
        char = member["character"]
        coverage = {True:"Complete", False:"Partial", None:"Unknown"}[member["complete"]]
        cells = [char.get("name"), char.get("class"), char.get("gearScore"),
                 member["earned"], coverage, member["sourceUpdatedAt"], member["progressionUpdatedAt"]]
        rows.append("<tr>"+"".join("<td>"+escape(str(value))+"</td>" if value is not None
                                   else "<td>Unknown</td>" for value in cells)+"</tr>")
    title = escape(guild)+" / "+escape(realm)
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{title} | Guild progression</title>
    <style>body{{background:#101923;color:#e5edf6;font:16px system-ui;margin:5%}}
    h1,th{{color:#7ce5cd}}table{{width:100%;border-collapse:collapse;text-align:left}}
    td,th{{padding:1rem;border-bottom:1px solid #41536a}}section{{overflow:auto}}
    caption{{text-align:left;font-size:1.3rem;margin:1rem 0}}</style>
    <h1>{title}</h1><p>Personal achievements can predate guild membership.
    Only locally tracked profiles appear here.</p>
    <section><table><caption>{len(rows)} tracked profiles</caption><thead><tr>
    <th>Character</th><th>Class</th><th>GearScore</th><th>Earned</th><th>Coverage</th>
    <th>Profile updated</th><th>Progression updated</th></tr></thead>
    <tbody>{''.join(rows)}</tbody></table></section></html>"""
