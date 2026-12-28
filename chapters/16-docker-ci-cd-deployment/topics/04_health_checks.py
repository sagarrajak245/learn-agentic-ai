"""
FUNDAMENTALS - Health checks: alive or ready?

The platform asks your container again and again "how are you?". There are two different questions:
  LIVE    does the process still work, or does it hang?       no -> RESTART the container
  READY   can it do useful work now?                          no -> send no requests to it, but do not restart

The classic accident: the live check asks the database. The database is slow for a minute, ALL containers are "dead", all
are restarted at once, and now the database gets a storm of new connections.

So:
  live    no other system. Only "I can answer"
  ready   what this container needs for its own work: database, migrations are done
  never   the LLM provider. If Groq is down, a restart does not help, and all your containers would be unready at once.
          Use a breaker and a fallback (chapters 14 and 15)

A WORKER has no web server. It writes the time into a file in every round, and the check looks how old the file is. The
limit must be longer than the longest normal step: an LLM call can take a minute.

Read first:
  - Kubernetes, probes: https://kubernetes.io/docs/concepts/configuration/liveness-readiness-startup-probes/

Run:  python topics/04_health_checks.py
"""
import _common  # noqa: F401


def simulate(live_asks_database: bool, minutes: int = 8) -> None:
    """3 containers. The database does not answer in the minutes 2 and 3. A restart takes 2 minutes."""
    back_at, restarts = [0, 0, 0], 0
    line = []
    for minute in range(minutes):
        database = not 2 <= minute <= 3
        up = [minute >= t for t in back_at]
        ready = [u and database for u in up]
        line.append(f"{sum(ready)}")
        for i in range(3):
            if up[i] and live_asks_database and not database:
                back_at[i] = minute + 3
                restarts += 1
    print(f"   ready containers per minute: {' '.join(line)}, restarts: {restarts}")


def worker_alive(last_sign: int, now: int, limit: int) -> str:
    return "ok" if now - last_sign <= limit else "RESTART"


if __name__ == "__main__":
    print("live check asks the database:")
    simulate(True)
    print("live check asks only itself:")
    simulate(False)

    print("\nworker, last sign 45 seconds ago, because it waits for an LLM:")
    for limit in (30, 120):
        print(f"   limit {limit:3}s: {worker_alive(0, 45, limit)}")
    print("worker, last sign 10 minutes ago, it hangs:")
    print(f"   limit 120s: {worker_alive(0, 600, 120)}")

# BREAK IT: use limit 5000. A worker that hangs is found after more than an hour. Both directions cost something: too
# short kills honest work, too long hides a dead worker.
