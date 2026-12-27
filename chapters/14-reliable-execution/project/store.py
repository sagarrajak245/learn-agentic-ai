"""
CHAPTER 14 PROJECT, part 1 - The job store: queue, steps, events and dead letters in one SQLite file

  jobs     one line per job. status: queued -> running -> done, or dead (the dead-letter queue)
  steps    the saved result of every finished step. A new worker continues there and does not start again
  events   what the user sees. Saved, so that a browser can reconnect (topic 09)

Design choices to notice:
  * Job and event are written in one transaction. The queue is in the same database, so no outbox is needed (topic 07).
  * A worker owns a job only for LEASE seconds. Every saved step renews the lease.
  * `attempts` is the fencing token (topic 06): a slow old worker has a lower number and cannot write any more.
  * attempts is counted when the job is TAKEN. So a job that kills the whole process also ends in the dead letters.

With several servers you would use Postgres (SELECT ... FOR UPDATE SKIP LOCKED), or Redis Streams for the queue. The ideas
are the same.
"""
import json
import os
import sqlite3
import time
from collections.abc import Callable
from contextlib import contextmanager
from pathlib import Path

DATA = Path(os.getenv("SHOP_DATA", Path(__file__).parent))
LEASE = float(os.getenv("SHOP_LEASE", "20"))  # seconds. Must be longer than the longest step
MAX_ATTEMPTS = 4


class KeyReused(Exception):
    """Same idempotency key, other content."""


class LostLease(Exception):
    """Another worker has the job now. Stop, and write nothing."""


class Store:
    def __init__(self) -> None:
        self.db = sqlite3.connect(DATA / "jobs.db", timeout=10, isolation_level=None, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS jobs (id INTEGER PRIMARY KEY, key TEXT UNIQUE, request TEXT, status TEXT,
                attempts INTEGER DEFAULT 0, free_at REAL, worker TEXT, error TEXT);
            CREATE TABLE IF NOT EXISTS steps (job INTEGER, name TEXT, result TEXT, PRIMARY KEY (job, name));
            CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, job INTEGER, text TEXT);
        """)

    def close(self) -> None:
        self.db.close()

    @contextmanager
    def transaction(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.execute("COMMIT")
        except BaseException:
            self.db.execute("ROLLBACK")
            raise

    def event(self, job: int, text: str) -> None:
        self.db.execute("INSERT INTO events (job, text) VALUES (?, ?)", (job, text))

    # --- for the web server ---
    def submit(self, key: str, request: dict) -> tuple[int, bool]:
        """Returns the job and if it is new."""
        text = json.dumps(request, sort_keys=True)
        with self.transaction():
            old = self.db.execute("SELECT id, request FROM jobs WHERE key = ?", (key,)).fetchone()
            if old:
                if old["request"] != text:
                    raise KeyReused(key)
                return old["id"], False
            job = self.db.execute("INSERT INTO jobs (key, request, status, free_at) VALUES (?, ?, 'queued', ?)",
                                  (key, text, time.time())).lastrowid
            self.event(job, "accepted")
        return job, True

    def job(self, job: int) -> dict | None:
        row = self.db.execute("SELECT id, status, attempts, error FROM jobs WHERE id = ?", (job,)).fetchone()
        return dict(row) if row else None

    def events_after(self, job: int, last: int) -> list[tuple[int, str]]:
        return [tuple(r) for r in self.db.execute(
            "SELECT id, text FROM events WHERE job = ? AND id > ? ORDER BY id", (job, last))]

    # --- for the worker ---
    def take(self, worker: str) -> dict | None:
        """The next job that is waiting, or whose worker has died."""
        now = time.time()
        with self.transaction():
            lost = self.db.execute("SELECT id FROM jobs WHERE status = 'running' AND free_at < ? AND attempts >= ?",
                                   (now, MAX_ATTEMPTS)).fetchall()
            for row in lost:
                self._to_dead(row["id"], "the worker died in every attempt")
            row = self.db.execute("SELECT * FROM jobs WHERE status IN ('queued', 'running') AND free_at <= ? "
                                  "ORDER BY free_at LIMIT 1", (now,)).fetchone()
            if row is None:
                return None
            self.db.execute("UPDATE jobs SET status = 'running', worker = ?, attempts = attempts + 1, free_at = ? "
                            "WHERE id = ?", (worker, now + LEASE, row["id"]))
            if row["status"] == "running":
                self.event(row["id"], f"{worker} takes over from {row['worker']}")
        return {"id": row["id"], "attempt": row["attempts"] + 1, "request": json.loads(row["request"])}

    def _still_mine(self, job: dict) -> None:
        if not self.db.execute("UPDATE jobs SET free_at = ? WHERE id = ? AND status = 'running' AND attempts = ?",
                               (time.time() + LEASE, job["id"], job["attempt"])).rowcount:
            raise LostLease(job["id"])

    def step(self, job: dict, name: str, work: Callable[[], object]) -> object:
        """Runs `work` and saves the result. If a former attempt has already done it, only reads the result."""
        with self.transaction():
            self._still_mine(job)
            old = self.db.execute("SELECT result FROM steps WHERE job = ? AND name = ?", (job["id"], name)).fetchone()
        if old:
            return json.loads(old["result"])
        result = work()  # outside of the transaction: it can be slow. A crash HERE repeats the step
        with self.transaction():
            self._still_mine(job)
            self.db.execute("INSERT INTO steps VALUES (?, ?, ?)", (job["id"], name, json.dumps(result)))
            self.event(job["id"], f"{name}: {result}")
        return result

    def done(self, job: dict) -> None:
        with self.transaction():
            self._still_mine(job)
            self.db.execute("UPDATE jobs SET status = 'done', error = NULL WHERE id = ?", (job["id"],))
            self.event(job["id"], "done")

    def failed(self, job: dict, error: str, wait: float | None) -> bool:
        """wait=None: another try cannot help. Returns True if the job is dead now."""
        with self.transaction():
            self._still_mine(job)
            if wait is None or job["attempt"] >= MAX_ATTEMPTS:
                self._to_dead(job["id"], error)
                return True
            self.db.execute("UPDATE jobs SET status = 'queued', free_at = ?, error = ? WHERE id = ?",
                            (time.time() + wait, error, job["id"]))
            self.event(job["id"], "a problem, we try again")  # the details are for us, not for the user
        return False

    def _to_dead(self, job: int, error: str) -> None:
        self.db.execute("UPDATE jobs SET status = 'dead', error = ? WHERE id = ?", (error, job))
        self.event(job, "a colleague will look at this")

    # --- for people ---
    def dead(self) -> list[dict]:
        return [dict(r) for r in self.db.execute("SELECT id, request, attempts, error FROM jobs WHERE status = 'dead'")]

    def send_back(self, job: int) -> bool:
        """After the repair. Finished steps stay finished."""
        with self.transaction():
            ok = self.db.execute("UPDATE jobs SET status = 'queued', attempts = 0, free_at = ? "
                                 "WHERE id = ? AND status = 'dead'", (time.time(), job)).rowcount == 1
            if ok:
                self.event(job, "sent back to the queue")
        return ok
