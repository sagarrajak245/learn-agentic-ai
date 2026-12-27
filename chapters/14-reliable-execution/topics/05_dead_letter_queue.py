"""
FUNDAMENTALS - Dead-letter queue

Some jobs never work: a damaged file, a bug, a text that crashes the parser. With "at least once" they come back for ever.
Such a job is called a POISON MESSAGE. It keeps the workers busy, and every try can cost LLM money.

So count the tries. After the last one, move the job to a DEAD-LETTER QUEUE (DLQ): a list for people. Keep with it
  * the original job, unchanged
  * the last error and the number of tries
  * the trace ID (chapter 9)

A DLQ is only useful if somebody looks at it: alarm if it is not empty, an owner, and a way to send jobs BACK after the
repair. Sending them back is a second try, so the work must be idempotent, again.

Errors that will never go away (order not found) do not need all the tries. Send them there directly.

Read first:
  - AWS, dead-letter queues: https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html

Run:  python topics/05_dead_letter_queue.py
"""
from collections import deque
from dataclasses import dataclass

import _common  # noqa: F401

MAX_TRIES = 3


@dataclass
class Job:
    text: str
    tries: int = 0
    error: str = ""


class NeverWorks(Exception):
    """Another try cannot help."""


def work(job: Job, euro_sign_fixed: bool) -> str:
    if job.text == "":
        raise NeverWorks("empty text")
    amount = job.text.split()[1]
    if euro_sign_fixed:
        amount = amount.strip("€")
    return f"paid {int(amount)}"  # int("40€") crashes: a bug in our code


def run(jobs: list[Job], euro_sign_fixed: bool = False) -> list[Job]:
    queue, dead = deque(jobs), []
    while queue:
        job = queue.popleft()
        job.tries += 1
        try:
            print(f"   {job.text!r:14} try {job.tries}: {work(job, euro_sign_fixed)}")
        except Exception as e:
            job.error = f"{type(e).__name__}: {e}"
            is_last = job.tries >= MAX_TRIES or isinstance(e, NeverWorks)
            print(f"   {job.text!r:14} try {job.tries}: {type(e).__name__}{' -> dead letter' if is_last else ''}")
            (dead if is_last else queue).append(job)
    return dead


if __name__ == "__main__":
    print("normal day")
    dead = run([Job("refund 15"), Job("refund 40€"), Job(""), Job("refund 20")])
    print("\nfor a person:")
    for job in dead:
        print(f"   {job.text!r:14} after {job.tries} tries: {job.error}")

    print("\nthe bug is fixed, send back what can work now")
    again = [Job(j.text) for j in dead if not j.error.startswith("NeverWorks")]
    print("left in the dead-letter queue:", len(run(again, euro_sign_fixed=True)) + len(dead) - len(again))

# BREAK IT: set MAX_TRIES = 1000 and count the lines. Now imagine that each try is an LLM call.
