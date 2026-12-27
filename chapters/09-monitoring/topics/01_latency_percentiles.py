"""
FUNDAMENTALS - Latency: P50, P95, P99

LATENCY is how long a user waits. The average hides the pain: nine answers in 1 second and one in 60 seconds have an
average of 7 seconds, and nobody had to wait 7 seconds.
PERCENTILES tell the truth:
  P50  half of the runs are faster than this. The normal experience.
  P95  1 of 20 runs is slower.
  P99  1 of 100 runs is slower. With 10,000 runs a day, that is 100 annoyed people.

Agents have a long TAIL, because some runs need many steps. So measure on two levels:
  * the whole run: what the user feels
  * every step: where the time goes
For chats, also measure the TIME TO FIRST TOKEN. A streamed answer feels faster (chapter 2).

Three traps:
  * Percentiles cannot be averaged. Two servers with P95 of 2 s and 10 s do not have a P95 of 6 s together.
  * P99 needs data. From 50 runs, P99 is only the slowest run.
  * Keep failed runs apart. A run that crashes after 0.1 s makes the average look great.

Read first:
  - Prometheus, why quantiles cannot be averaged: https://prometheus.io/docs/practices/histograms/
  - Google SRE book, monitoring: https://sre.google/sre-book/monitoring-distributed-systems/

Run:  python topics/01_latency_percentiles.py
"""
import random

from _common import percentile


def server(n: int, slow_share: float, seed: int) -> list[float]:
    """Seconds per run. Most runs take about 2 s, a few need many steps."""
    rng = random.Random(seed)
    return [rng.uniform(20, 40) if rng.random() < slow_share else rng.uniform(1, 3) for _ in range(n)]


def show(name: str, runs: list[float]) -> None:
    numbers = "  ".join(f"P{p} {percentile(runs, p):5.1f}s" for p in (50, 95, 99))
    print(f"{name:10} average {sum(runs) / len(runs):4.1f}s   {numbers}")


if __name__ == "__main__":
    a, b = server(900, 0.01, 1), server(100, 0.30, 2)
    show("server A", a)
    show("server B", b)
    show("together", a + b)
    wrong = (percentile(a, 95) + percentile(b, 95)) / 2
    print(f"\naverage of the two P95 values: {wrong:.1f}s, the real P95: {percentile(a + b, 95):.1f}s")

    crashed = [0.1] * 500
    print(f"P50 with 500 fast crashes mixed in: {percentile(a + b + crashed, 50):.1f}s")
    # The product is broken for one third of the users, and the latency chart looks better than before.

# BREAK IT: use server(20, 0.01, 1) for a and server(5, 0.30, 2) for b. For server B, P95 and P99 are now
# the same run, simply the slowest of 5. One single run decides the number. Always look at how many runs are behind it.
