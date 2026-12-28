"""Runs the new files in migrations/, each one exactly once (topic 06). It is an own container and runs before the others."""
from pathlib import Path

from app import store
from app.settings import load

FILES = sorted((Path(__file__).parent / "migrations").glob("*.sql"))


def main() -> None:
    with store.connect(load()) as db:  # one transaction: all or nothing
        db.execute("SELECT pg_advisory_xact_lock(16)")  # a second migration at the same time waits here
        db.execute("SET LOCAL lock_timeout = '5s'")  # better fail than block the whole shop
        db.execute("CREATE TABLE IF NOT EXISTS migrations (name text PRIMARY KEY, at timestamptz DEFAULT now())")
        done = {row["name"] for row in db.execute("SELECT name FROM migrations")}
        for file in FILES:
            if file.name not in done:
                db.execute(file.read_text(encoding="utf-8"))
                db.execute("INSERT INTO migrations (name) VALUES (%s)", (file.name,))
                print("migrated", file.name)
    print("database is up to date")


if __name__ == "__main__":
    main()
