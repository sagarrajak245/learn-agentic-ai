"""
FUNDAMENTALS - Show progress: SSE or WebSocket

The job runs in a worker, and the user looks at a web page. Three ways to show what happens:
  POLLING     ask every 2 seconds "ready?". Simple, robust, a bit slow. Often good enough
  SSE         Server-Sent Events: one long HTTP answer, the server writes line after line. One direction only
  WEBSOCKET   both directions. For voice, or if the user talks to the agent while it works

For the progress of an agent, SSE is usually right: normal HTTP, and browsers reconnect by themselves.

The format is plain text. An empty line ends an event:
    id: 3
    event: progress
    data: {"step": "write letter"}

The important part is the ID. If the connection breaks, the browser connects again and sends `Last-Event-ID: 3`. The
server continues with 4. This only works if the events are SAVED (in a table or a Redis Stream), and not only sent.

So the stream is a VIEW on the job, and never the job itself. If the user closes the page, the work goes on.

Read first:
  - MDN, using server-sent events: https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events

Run:  python topics/09_progress_streaming.py
"""
import json
from collections.abc import Iterator

import _common  # noqa: F401

SAVED = [(1, "order found"), (2, "40 euros paid"), (3, "letter written"), (4, "email sent"), (5, "done")]


def server(last_event_id: int = 0) -> Iterator[str]:
    """What comes over the line. Real servers wait here for new events."""
    for number, text in SAVED:
        if number > last_event_id:
            yield f"id: {number}\nevent: progress\ndata: {json.dumps({'text': text})}\n\n"


class Browser:
    """EventSource in a real browser does the same."""

    def __init__(self) -> None:
        self.last_id, self.shown = 0, []

    def connect(self, breaks_after: int | None = None) -> None:
        for count, block in enumerate(server(self.last_id), start=1):
            fields = dict(line.split(": ", 1) for line in block.strip().split("\n"))
            self.last_id = int(fields["id"])
            self.shown.append(json.loads(fields["data"])["text"])
            if count == breaks_after:
                return


if __name__ == "__main__":
    print("one event on the line:\n" + next(server()))
    browser = Browser()
    browser.connect(breaks_after=2)
    print("connection lost after:", browser.shown)
    browser.connect()
    print("after the reconnect  :", browser.shown)

# BREAK IT: ignore the ID: use server(0) in connect(). After the reconnect, the user sees "40 euros paid" twice and gets
# nervous.
