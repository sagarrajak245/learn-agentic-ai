"""
FUNDAMENTALS - The CI/CD pipeline

CI (continuous integration): each change is checked by a machine, before it is merged.
CD (continuous delivery or deployment): the checked result goes to the servers by a machine too.

A typical pipeline for an agent, cheap and fast checks first:
  lint          seconds    style, unused code, simple mistakes
  unit tests    seconds    tools, parsers, limits. No LLM
  build image   minutes    exactly ONCE. The same image goes through all next steps
  smoke test    minutes    start the image with a real database, do one job
  eval gate     minutes    golden cases, costs money (chapter 15)
  push          seconds    only from the main branch
  staging, then production

Security, because a pipeline has your keys:
  * the least rights: `permissions: contents: read`, and more only for the job that needs it
  * actions of others: use the full commit hash. A tag like v4 can be moved to bad code
  * code from strangers never sees a secret. Be careful with `pull_request_target`

Read first:
  - GitHub, secure use: https://docs.github.com/en/actions/reference/security/secure-use

Run:  python topics/07_ci_pipeline.py
"""
import _common  # noqa: F401

# name -> (minutes, cents, needs)
JOBS = {
    "lint": (0.5, 0, []),
    "unit tests": (1, 0, []),
    "build image": (3, 0, ["lint", "unit tests"]),
    "smoke test": (2, 0, ["build image"]),
    "eval gate": (5, 40, ["build image"]),
    "push": (0.5, 0, ["smoke test", "eval gate"]),
}


def run(jobs: dict, broken: str | None) -> tuple[float, int, dict[str, str]]:
    """Independent jobs run at the same time. Returns the minutes, the cents and the state of each job."""
    end, state, cents = {}, {}, 0
    for name, (minutes, price, needs) in jobs.items():
        if any(state[n] != "green" for n in needs):
            state[name] = "skipped"
            continue
        end[name] = max((end[n] for n in needs), default=0) + minutes
        cents += price
        state[name] = "RED" if name == broken else "green"
    return max(end.values()), cents, state


if __name__ == "__main__":
    everything_at_once = {name: (m, p, []) for name, (m, p, _) in JOBS.items() if name != "push"}
    for broken in (None, "unit tests", "smoke test"):
        minutes, cents, state = run(JOBS, broken)
        print(f"broken: {broken}\n   {minutes} minutes, {cents} cents, "
              f"skipped: {[n for n, s in state.items() if s == 'skipped'] or 'nothing'}")
        minutes, cents, _ = run(everything_at_once, broken)
        print(f"   without an order: {minutes} minutes, {cents} cents")

# BREAK IT: give "push" an empty list of needs. The broken image is in the registry, and it was even faster.
