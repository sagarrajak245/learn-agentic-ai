"""The jobs in Postgres. The same ideas as in chapter 14, now for many workers on many machines."""
import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from app.settings import Settings

LEASE = 60  # seconds
MAX_ATTEMPTS = 4


class LostLease(Exception):
    pass


def connect(settings: Settings) -> psycopg.Connection:
    return psycopg.connect(host=settings.db_host, user="postgres", password=settings.db_password, connect_timeout=3,
                           row_factory=dict_row)


def create(db: psycopg.Connection, text: str) -> int:
    with db.transaction():
        return db.execute("INSERT INTO jobs (text) VALUES (%s) RETURNING id", (text,)).fetchone()["id"]


def get(db: psycopg.Connection, job: int) -> dict | None:
    with db.transaction():
        return db.execute("SELECT id, status, results, attempts FROM jobs WHERE id = %s", (job,)).fetchone()


def take(db: psycopg.Connection, worker: str) -> dict | None:
    """SKIP LOCKED: two workers that ask at the same moment get different jobs, and nobody waits."""
    with db.transaction():
        db.execute("UPDATE jobs SET status = 'dead' WHERE status = 'running' AND lease_until < now() AND attempts >= %s",
                   (MAX_ATTEMPTS,))
        return db.execute(
            """UPDATE jobs SET status = 'running', worker = %s, attempts = attempts + 1,
                      lease_until = now() + make_interval(secs => %s)
               WHERE id = (SELECT id FROM jobs
                           WHERE status = 'queued' OR (status = 'running' AND lease_until < now())
                           ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED)
               RETURNING id, text, results, attempts""", (worker, LEASE)).fetchone()


def save_step(db: psycopg.Connection, job: dict, name: str, result: str) -> None:
    """Saves and renews the lease. `attempts` is the fencing token: an old worker cannot write any more."""
    with db.transaction():
        changed = db.execute(
            """UPDATE jobs SET results = results || %s, lease_until = now() + make_interval(secs => %s)
               WHERE id = %s AND status = 'running' AND attempts = %s""",
            (Jsonb({name: result}), LEASE, job["id"], job["attempts"])).rowcount
    if not changed:
        raise LostLease


def end(db: psycopg.Connection, job: dict, status: str) -> None:
    """'done', or 'queued' to give it back. Giving back is no failure, so this attempt does not count.

    The next worker gets the same attempt number again. That is safe, because we have stopped working on the job.
    """
    with db.transaction():
        db.execute("""UPDATE jobs SET status = %s, attempts = attempts - %s WHERE id = %s AND status = 'running'
                      AND attempts = %s""", (status, int(status == "queued"), job["id"], job["attempts"]))
