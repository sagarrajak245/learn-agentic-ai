"""
FUNDAMENTALS - What is a release of an agent?

With normal software, the code decides what happens. With an agent, one word in the prompt can change everything. So a
RELEASE is everything that changes the behaviour, together:
  prompt + model + settings (temperature, reasoning effort) + tool descriptions + important data, for example the policy

Rules:
  * all parts live in version control (git) or in a prompt store with versions. Nobody edits a prompt in production
  * a release never changes. A small correction is a new release
  * give it a FINGERPRINT (hash) made from the content. A name can lie, a hash cannot
  * write the fingerprint into every trace (chapter 9). Then "since when are the answers bad?" has an answer

Attention: a model name without a date can point to a new model next month. If the provider has fixed versions, use them.

A prompt store (for example Langfuse) lets people change prompts without a deployment. That is comfortable, and it also
goes around your tests. So the gate of topic 02 must stand there too.

Read first:
  - Langfuse, prompt management: https://langfuse.com/docs/prompt-management/overview

Run:  python topics/01_what_is_a_release.py
"""
import hashlib
import json

import _common  # noqa: F401


def fingerprint(release: dict) -> str:
    text = json.dumps(release, sort_keys=True, ensure_ascii=False)  # sort_keys: the order of the fields must not matter
    return hashlib.sha256(text.encode()).hexdigest()[:8]


MONDAY = {
    "prompt": "You are the assistant of a snack shop. Refunds only within 14 days.",
    "model": "openai/gpt-oss-120b",
    "temperature": 0,
    "tools": {"get_order": "Get one order by its ID."},
}

if __name__ == "__main__":
    same = dict(reversed(MONDAY.items()))
    tuesday = {**MONDAY, "tools": {"get_order": "Get one order by its ID. Also use it for questions about refunds."}}
    wednesday = {**tuesday, "model": "openai/gpt-oss-20b"}
    everything = {"Monday": MONDAY, "same, other order": same, "Tuesday": tuesday, "Wednesday": wednesday}
    for name, release in everything.items():
        print(f"{name:18} {fingerprint(release)}")

    # From the traces: which release has the bad answers?
    log = [(MONDAY, True)] * 95 + [(MONDAY, False)] * 5 + [(tuesday, True)] * 70 + [(tuesday, False)] * 30
    print()
    for name, release in (("Monday", MONDAY), ("Tuesday", tuesday)):
        good = [ok for r, ok in log if fingerprint(r) == fingerprint(release)]
        print(f"{fingerprint(release)}: {sum(good)} of {len(good)} good. ({name}, prompt is the same!)")

# BREAK IT: make the fingerprint from release["prompt"] only. Monday, Tuesday and Wednesday look the same, and you search
# for the problem in the wrong place.
