"""
FUNDAMENTALS - Database migrations without downtime

A MIGRATION changes the tables: new column, new name. During a deployment, the OLD and the NEW version of your program run
at the same time, for some seconds or minutes. So the database must fit both.

Renaming a column in one step breaks the old version at once. The safe way has three steps, called EXPAND and CONTRACT:
  1. expand     add the new column. The old one stays
  2. migrate    the new version writes both and reads the new one. Copy the old rows, in small portions
  3. contract   when no old version runs any more, and no rollback is planned: delete the old column

Rules:
  * a migration is a file in git with a number, and it runs exactly once. A table remembers which ones are done
  * it runs as an own step BEFORE the new version starts. Not in every container at the start: three containers would
    migrate at the same time. (A lock in the database is the second protection)
  * expand is safe for a rollback, contract is not. So never put both into one release

Read first:
  - Parallel change (expand and contract): https://martinfowler.com/bliki/ParallelChange.html

Run:  python topics/06_migrations.py
"""
import sqlite3

import _common  # noqa: F401


def old_version(db) -> str:
    db.execute("INSERT INTO tickets (text) VALUES ('from old')")
    return str([r[0] for r in db.execute("SELECT text FROM tickets")])


def new_version(db) -> str:  # knows only the new name
    db.execute("INSERT INTO tickets (message) VALUES ('from new')")
    return str([r[0] for r in db.execute("SELECT message FROM tickets")])


def new_version_careful(db) -> str:  # writes both, reads the new one, and the old one if it is empty
    db.execute("INSERT INTO tickets (text, message) VALUES ('from new', 'from new')")
    return str([r[0] for r in db.execute("SELECT COALESCE(message, text) FROM tickets")])


def rollout(title: str, migration: str, new) -> None:
    """The migration runs while the old version is still working. Then both work, then only the new one."""
    print(title)
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE tickets (text TEXT)")
    old_version(db)
    db.execute(migration)
    for name, version in (("old", old_version), ("new", new), ("old", old_version), ("new", new)):
        try:
            print(f"   {name}: {version(db)}")
        except sqlite3.OperationalError as e:
            print(f"   {name}: ERROR for the user: {e}")


def migrate(db, files: dict[str, str]) -> list[str]:
    """A tiny migration tool. Real ones (Alembic, Flyway) do the same."""
    db.execute("CREATE TABLE IF NOT EXISTS migrations (name TEXT PRIMARY KEY)")
    done = {r[0] for r in db.execute("SELECT name FROM migrations")}
    new = sorted(set(files) - done)
    for name in new:
        db.execute(files[name])
        db.execute("INSERT INTO migrations VALUES (?)", (name,))
    return new


if __name__ == "__main__":
    rollout("rename in one step", "ALTER TABLE tickets RENAME COLUMN text TO message", new_version)
    rollout("expand", "ALTER TABLE tickets ADD COLUMN message TEXT", new_version_careful)

    db = sqlite3.connect(":memory:")
    files = {"001_tickets.sql": "CREATE TABLE tickets (text TEXT)",
             "002_message.sql": "ALTER TABLE tickets ADD message TEXT"}
    print("first deployment :", migrate(db, files))
    print("second deployment:", migrate(db, files))

# BREAK IT: use new_version instead of new_version_careful in the "expand" case. No error at all, but the new version
# shows None, and the old one does not see the new tickets. Such quiet mistakes are the worst ones.
