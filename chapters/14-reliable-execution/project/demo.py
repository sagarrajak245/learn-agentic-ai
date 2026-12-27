"""
CHAPTER 14 PROJECT, part 5 - The demo that breaks things

Starts the real server and real worker processes, kills one in the worst moment, and then checks the facts: who got money,
how often, and which emails were sent. It uses a temporary folder and needs no API key. About 20 seconds.

Run:
  python project/demo.py

Exit code 1 if a promise is broken.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)  # our lines and those of the workers in order
folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ.update(SHOP_DATA=folder.name, SHOP_LEASE="3", SHOP_BACKOFF="0.2")  # short times, only for the demo

import httpx  # noqa: E402

import outside  # noqa: E402  (after SHOP_DATA is set)
from store import Store  # noqa: E402

HERE = Path(__file__).parent
URL = "http://127.0.0.1:8015"
broken: list[str] = []


def check(text: str, ok: bool) -> None:
    print(f"   {'OK    ' if ok else 'BROKEN'} {text}")
    if not ok:
        broken.append(text)


def paid(order: str) -> tuple[list[str], int]:
    """What the payment company has paid for this order, and how often it was called."""
    found = [v for k, v in outside.facts().items() if k.startswith(f"refund-{order}")]
    return [what for what, _ in found], sum(calls for _, calls in found)


def worker(name: str, *more: str) -> subprocess.Popen:
    return subprocess.Popen([sys.executable, HERE / "worker.py", "--name", name, *more])


def post(key: str, order: str, reason: str = "box was broken") -> httpx.Response:
    return httpx.post(f"{URL}/refunds", headers={"Idempotency-Key": key}, json={"order": order, "reason": reason})


def read_events(job: int, last: int = 0, stop_after: int | None = None) -> tuple[list[str], int]:
    texts = []
    with httpx.stream("GET", f"{URL}/refunds/{job}/events", headers={"Last-Event-ID": str(last)}, timeout=30) as r:
        for line in r.iter_lines():
            if line.startswith("id: "):
                last = int(line[4:])
            elif line == "event: end":
                break
            elif line.startswith("data: "):
                texts.append(json.loads(line[6:])["text"])
                if len(texts) == stop_after:
                    break
    return texts, last


def main() -> int:
    server = subprocess.Popen([sys.executable, "-m", "uvicorn", "server:app", "--port", "8015", "--log-level", "warning"],
                              cwd=HERE)
    try:
        for _ in range(100):
            try:
                httpx.get(f"{URL}/refunds/0")
                break
            except httpx.TransportError:
                time.sleep(0.1)

        print("1. The user clicks twice")
        first, second = post("click-0001", "A-100"), post("click-0001", "A-100")
        check("both clicks get the same job", first.json()["job"] == second.json()["job"] and not second.json()["new"])
        check("same key for another order is refused", post("click-0001", "A-102").status_code == 422)

        print("\n2. The worker dies after paying")
        job = first.json()["job"]
        check("the process is really dead", worker("anna", "--crash-after", "pay").wait() == 9)
        seen, last = read_events(job, stop_after=2)  # the browser loses the connection here
        ben = worker("ben", "--stop-when-idle", "4")
        rest, _ = read_events(job, last)
        print("   the user sees:", *seen, "| new connection |", *rest, sep="\n      ")
        ben.wait()
        check("the payment company was called twice and paid once", paid("A-100") == (["40 euros paid"], 2))
        check("no event twice, none missing", rest[-1] == "done" and len(set(seen + rest)) == len(seen + rest) == 7)

        print("\n3. Many jobs, two workers, and some trouble")
        post("click-0002", "A-100", "asked again, with a new key")  # a second job for the same order!
        post("click-0003", "A-101")  # the payment company answers 503 two times
        unknown = post("click-0004", "A-999").json()["job"]
        for i in range(8):
            post(f"click-1{i:03}", "A-103")
        for w in [worker("ben", "--stop-when-idle", "3"), worker("cleo", "--stop-when-idle", "3")]:
            w.wait()

        facts, store = outside.facts(), Store()
        check("A-100 was paid once, although there were two jobs", paid("A-100")[0] == ["40 euros paid"])
        check("A-101 was paid after two errors", paid("A-101") == (["15 euros paid"], 3))
        check("every finished job has sent exactly one email", sum(k.startswith("email") for k in facts) == 11
              and all(n == 1 for k, (_, n) in facts.items() if k.startswith("email")))
        check("the unknown order is in the dead letters", [j["id"] for j in store.dead()] == [unknown])
        store.close()
    finally:
        server.terminate()
        server.wait()
    print("\nRESULT:", f"{len(broken)} promises broken" if broken else "all promises kept")
    return 1 if broken else 0


if __name__ == "__main__":
    code = main()
    folder.cleanup()
    sys.exit(code)

# BREAK IT: in outside.py, give pay() a new key each time: f"refund-{order}-{uuid4()}" (from uuid import uuid4). The user
# sees nothing strange in part 2, but A-100 was paid twice, and the demo ends with broken promises.
