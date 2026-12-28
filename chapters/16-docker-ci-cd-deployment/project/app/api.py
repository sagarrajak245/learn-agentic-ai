"""
The web server: accepts tickets and shows the state. The work is done by the worker.

There is no login. X-User is only for the request limit. In a real system it comes from a checked token (chapter 12).
"""
from typing import Annotated

import psycopg
import redis
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from app import migrate, store
from app.settings import load

settings = load()  # a wrong configuration stops the container here, at the start
counter = redis.Redis.from_url(settings.redis_url, socket_timeout=1, socket_connect_timeout=1)
app = FastAPI(title="Ticket agent")
PER_MINUTE = 10


class Ticket(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


def allowed(user: str) -> bool:
    """In Redis and not in a variable: with three API containers, all of them must count together."""
    key = f"requests:{user}"
    try:
        with counter.pipeline() as p:  # both commands together, so there is never a counter without an end
            count, _ = p.incr(key).expire(key, 60, nx=True).execute()
    except redis.RedisError:
        return True  # without the limit we can still work. For a limit that protects MONEY, choose False
    return count <= PER_MINUTE


@app.post("/tickets", status_code=202)
def create(ticket: Ticket, x_user: Annotated[str, Header(max_length=50, pattern=r"^[\w-]+$")]) -> dict:
    if not allowed(x_user):
        raise HTTPException(429, "too many requests, wait a minute", headers={"Retry-After": "60"})
    with store.connect(settings) as db:
        return {"job": store.create(db, ticket.text)}


@app.get("/tickets/{job}")
def state(job: int) -> dict:
    with store.connect(settings) as db:
        found = store.get(db, job)
    if found is None:
        raise HTTPException(404, "no such ticket")
    return found


@app.get("/health/live")
def live() -> dict:
    return {"version": settings.version}  # asks nobody else (topic 04)


@app.get("/health/ready")
def ready() -> dict:
    """Database is there and has all migrations that this version needs."""
    try:
        with store.connect(settings) as db:
            done = {row["name"] for row in db.execute("SELECT name FROM migrations")}
    except psycopg.Error:
        raise HTTPException(503, "database is not ready") from None
    if missing := {f.name for f in migrate.FILES} - done:
        raise HTTPException(503, f"migrations are missing: {sorted(missing)}")
    return {"version": settings.version}
