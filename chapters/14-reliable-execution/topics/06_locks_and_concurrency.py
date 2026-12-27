"""
FUNDAMENTALS - Locks and concurrency

Two workers change the same thing at the same time. Both read 100, both subtract 40, both write 60. One change is lost.

Three solutions, from simple to difficult:
  1. ONE STATEMENT   UPDATE ... SET money = money - 40 WHERE money >= 40. The database does it in one step
  2. VERSION         read the version, and write only if it is still the same. If not: read again. Good if conflicts are
                     rare, and if a slow LLM call is between reading and writing ("optimistic" locking)
  3. LOCK            only one may work. For things outside of the database, for example one browser session

A lock over the network (for example in Redis) needs an end time, because its owner can die. This makes a new problem: the
owner is only SLOW, the lock ends, a second worker starts, and then the first one wakes up and writes old data.
The solution is a FENCING TOKEN: each new lock gets a higher number, and the storage refuses lower numbers.

Read first:
  - Martin Kleppmann, how to do distributed locking: https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html

Run:  python topics/06_locks_and_concurrency.py
"""
import sqlite3

import _common  # noqa: F401


def new_db() -> sqlite3.Connection:
    db = sqlite3.connect(":memory:", isolation_level=None)
    db.execute("CREATE TABLE budget (money INTEGER, version INTEGER)")
    db.execute("INSERT INTO budget VALUES (100, 1)")
    return db


def read(db) -> tuple[int, int]:
    return db.execute("SELECT money, version FROM budget").fetchone()


def write_if_same(db, money: int, version: int) -> bool:
    return db.execute("UPDATE budget SET money = ?, version = version + 1 WHERE version = ?",
                      (money, version)).rowcount == 1


class Storage:
    """Remembers the highest fencing token that it has seen."""

    def __init__(self, check: bool) -> None:
        self.check, self.highest, self.text = check, 0, ""

    def write(self, token: int, text: str) -> str:
        if self.check and token < self.highest:
            return "refused, your lock is old"
        self.highest, self.text = max(self.highest, token), text
        return "written"


if __name__ == "__main__":
    db = new_db()
    a, b = read(db)[0], read(db)[0]  # both workers read before one of them writes
    db.execute("UPDATE budget SET money = ?", (a - 40,))
    db.execute("UPDATE budget SET money = ?", (b - 40,))
    print("read, think, write :", read(db)[0], "euros left. Two times 40 were spent!")

    db = new_db()
    results = [db.execute("UPDATE budget SET money = money - 40 WHERE money >= 40").rowcount for _ in range(3)]
    print("one statement      :", read(db)[0], "euros left, worked:", results)

    db = new_db()
    a, b = read(db), read(db)
    print("version, worker A  :", write_if_same(db, a[0] - 40, a[1]))
    print("version, worker B  :", write_if_same(db, b[0] - 40, b[1]), "-> read again")
    b = read(db)
    print("version, B again   :", write_if_same(db, b[0] - 40, b[1]), "->", read(db)[0], "euros left")

    for check in (False, True):
        storage = Storage(check)
        # Worker 1 gets the lock with token 1, and then hangs. The lock ends. Worker 2 gets token 2.
        storage.write(2, "new report")
        answer = storage.write(1, "old report")  # worker 1 wakes up and knows nothing
        print(f"fencing {check!s:5}      : late worker: {answer}. In the storage: {storage.text}")

# BREAK IT: delete `WHERE money >= 40` from the one statement. No update is lost, and the budget is -20. A correct
# calculation is not the same as a correct rule.
