"""
CHAPTER 14 PROJECT, part 4 - The web server (FastAPI)

It only accepts work and shows progress. It never works itself, so it always answers fast.

  POST /refunds               header Idempotency-Key. Answer 202 and the job number, at once
  GET  /refunds/{job}         the state
  GET  /refunds/{job}/events  live progress as server-sent events. Reconnect with Last-Event-ID

Run:
  python project/server.py            http://127.0.0.1:8014/docs is a page to try it

There is NO login here. In a real shop, check who asks, and if the order and the job belong to them (chapter 12).
"""
import asyncio
import json
import sys
from collections.abc import AsyncIterator
from typing import Annotated

import uvicorn
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from store import KeyReused, Store

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

app = FastAPI(title="Refund jobs")


class Refund(BaseModel):
    order: str = Field(pattern=r"^A-\d{3}$")
    reason: str = Field(max_length=300)


@app.post("/refunds", status_code=202)
def create(refund: Refund, idempotency_key: Annotated[str, Header(min_length=8, max_length=100)]) -> dict:
    store = Store()
    try:
        job, new = store.submit(idempotency_key, refund.model_dump())
    except KeyReused:
        raise HTTPException(422, "this Idempotency-Key was used for another request") from None
    finally:
        store.close()
    return {"job": job, "new": new, "events": f"/refunds/{job}/events"}


@app.get("/refunds/{job}")
def state(job: int) -> dict:
    store = Store()
    try:
        found = store.job(job)
    finally:
        store.close()
    if found is None:
        raise HTTPException(404, "no such job")
    return {"job": job, "status": "with a colleague" if found["status"] == "dead" else found["status"]}  # no internals


@app.get("/refunds/{job}/events")
def events(job: int, request: Request, last_event_id: Annotated[int, Header()] = 0) -> StreamingResponse:
    state(job)  # 404 if it does not exist

    async def stream() -> AsyncIterator[str]:
        store, last, quiet = Store(), last_event_id, 0
        try:
            while not await request.is_disconnected():
                status = store.job(job)["status"]  # first the status, then the events: so the last event is never missed
                for last, text in store.events_after(job, last):
                    yield f"id: {last}\nevent: progress\ndata: {json.dumps({'text': text})}\n\n"
                    quiet = 0
                if status in ("done", "dead"):
                    yield "event: end\ndata: {}\n\n"  # the browser must close now, or it connects again
                    return
                quiet += 1
                if quiet % 50 == 0:
                    yield ": still here\n\n"  # a comment every 15 seconds. Proxies close silent connections
                await asyncio.sleep(0.3)
        finally:
            store.close()

    return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8014)
