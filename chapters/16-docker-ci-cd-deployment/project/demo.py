"""
CHAPTER 16 PROJECT - The demo that breaks a real deployment

Builds the image, starts everything in its own compose project (port 8117, own database), and then:
  1. looks into the image: who is the user, and is there a secret in it?
  2. deploys a new version while an agent is working
  3. kills a worker the hard way
  4. deploys a version with a wrong configuration
  5. stops the database

At the end it deletes its containers, its database and its images. Needs Docker, but no API key. About 3 minutes, and a
little more the first time.

Run in the project folder:
  python demo.py
"""
import json
import os
import secrets
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
PASSWORD = secrets.token_hex(12)
os.environ.update(COMPOSE_PROJECT_NAME="ticket-agent-demo", PORT="8117", DB_PASSWORD=PASSWORD, GROQ_API_KEY="",
                  STEP_SECONDS="4")

import deploy  # noqa: E402
from deploy import docker  # noqa: E402

URL = "http://127.0.0.1:8117"
RUN = secrets.token_hex(3)  # part of all tags of this run
broken: list[str] = []


def check(text: str, ok: bool) -> None:
    print(f"   {'OK    ' if ok else 'BROKEN'} {text}")
    if not ok:
        broken.append(text)


def ask(path: str, body: dict | None = None, user: str = "demo") -> tuple[int, dict]:
    request = urllib.request.Request(URL + path, json.dumps(body).encode() if body else None,
                                     {"Content-Type": "application/json", "X-User": user})
    try:
        with urllib.request.urlopen(request, timeout=10) as reply:
            return reply.status, json.load(reply)
    except urllib.error.HTTPError as e:
        return e.code, json.load(e)


def wait_for(job: int, condition, seconds: int = 90) -> dict:
    for _ in range(seconds * 2):
        state = ask(f"/tickets/{job}")[1]
        if condition(state):
            return state
        time.sleep(0.5)
    raise TimeoutError(f"job {job}: {state}")


def story() -> None:
    first, second, bad = f"{RUN}-1.0", f"{RUN}-1.1", f"{RUN}-1.2"
    print("1. The first version")
    check("deployed", deploy.deploy(first, {}) == 0)
    image = f"ticket-agent:{first}"
    check("the program is not root", docker("compose", "exec", "api", "id", "-u").stdout.strip() == "10001")
    everything = docker("image", "inspect", image).stdout + docker("history", "--no-trunc", image).stdout
    check("no password in the image or in its history", bool(everything) and PASSWORD not in everything)
    files = docker("run", "--rm", image, "ls", "-A", "/srv").stdout.split()
    check(f"only our code is in the image: {files}", files == ["app"])

    print("\n2. A new version, while the agent is working")
    job = ask("/tickets", {"text": "My box arrived crushed and I want my money back."})[1]["job"]
    wait_for(job, lambda s: "read" in s["results"])
    check("deployed", deploy.deploy(second, {}) == 0)
    end = wait_for(job, lambda s: s["status"] == "done")
    check("the job is done, and giving it back did not count as a failure", end["attempts"] == 1)
    log = docker("compose", "logs", "--no-log-prefix", "worker").stdout
    check("the new worker continued and did not start again", "already done: ['read'" in log)

    print("\n3. kill -9 for the worker")
    job = ask("/tickets", {"text": "I cannot log in."})[1]["job"]
    wait_for(job, lambda s: "read" in s["results"])
    docker("compose", "kill", "worker")
    docker("compose", "up", "--detach", "--no-build", "worker", env={"IMAGE_TAG": second})
    print("   the new worker must wait until the lease is over (up to 60 seconds) ...")
    check("done in the second attempt", wait_for(job, lambda s: s["status"] == "done", 120)["attempts"] == 2)

    print("\n4. A version with a wrong configuration")
    check("deploy says no", deploy.deploy(bad, {"STEP_SECONDS": "fast"}) == 1)
    check("the version before is running", ask("/health/ready") == (200, {"version": second}))

    print("\n5. Too many requests, and then no database")
    codes = [ask("/tickets", {"text": "hello"}, user="greedy")[0] for _ in range(12)]
    check("10 requests are accepted, the others get 429", codes == [202] * 10 + [429] * 2)
    docker("compose", "stop", "db")
    check("not ready, but still alive (so nobody restarts it)",
          (ask("/health/ready")[0], ask("/health/live")[0]) == (503, 200))
    docker("compose", "start", "db")
    for _ in range(60):
        if ask("/health/ready")[0] == 200:
            break
        time.sleep(0.5)
    check("ready again, without any restart of the API", ask("/health/ready")[0] == 200)


def main() -> int:
    if docker("version").returncode != 0:
        print("Docker is not running")
        return 2
    with tempfile.TemporaryDirectory() as folder:
        deploy.STATE = Path(folder) / "deployed.json"  # your own deployment is not touched
        try:
            story()
        except Exception as e:
            broken.append(f"{type(e).__name__}: {e}")
            print(broken[-1])
            print(docker("compose", "logs", "--tail", "20").stdout)
        finally:
            print("\nclean up")
            docker("compose", "down", "--volumes", "--timeout", "5")
            docker("image", "rm", "--force", *[f"ticket-agent:{RUN}-1.{i}" for i in range(3)])
    print("RESULT:", f"{len(broken)} promises broken" if broken else "all promises kept")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())

# BREAK IT: in compose.yaml, start the worker through a shell: command: sh -c "python -m app.worker; true". Now the shell
# gets the SIGTERM, and the worker never hears it. It works on during the grace period, the deployment waits for it, and
# step 2 says BROKEN: nothing was given back. A longer job would be killed in the middle.
