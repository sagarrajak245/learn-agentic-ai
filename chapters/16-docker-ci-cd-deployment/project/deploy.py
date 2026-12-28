"""
CHAPTER 16 PROJECT - Deploy with health check and automatic rollback

  1. build the image with a new tag (never use a tag twice)
  2. migrate the database (only "expand", so the old version still works)
  3. start the new containers and wait until they are healthy
  4. ask the API for its version. If anything is wrong: start the old tag again

Run in the project folder (needs Docker, and .env, see .env.example):
  python deploy.py 1.0
  python deploy.py 1.1 --set STEP_SECONDS=fast      a release with a wrong configuration
  python deploy.py --back                           back to the version before

This is one machine, so there is a gap of some seconds. Several machines and a load balancer do the same, one container
after the other (topic 08).
"""
import argparse
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
STATE = HERE / ".deployed.json"  # {"now": tag, "before": tag}
NAME = "ticket-agent"


def docker(*args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(["docker", *args], cwd=HERE, env=os.environ | (env or {}), capture_output=True,
                          encoding="utf-8", errors="replace")


def version_from_api() -> str:
    address = docker("compose", "port", "api", "8000").stdout.strip()
    try:
        with urllib.request.urlopen(f"http://{address}/health/ready", timeout=5) as reply:
            return json.load(reply)["version"]
    except (OSError, ValueError):
        return "no answer"


def start(tag: str, extra: dict[str, str]) -> bool:
    result = docker("compose", "up", "--detach", "--wait", "--wait-timeout", "90", "--no-build",
                    env={"IMAGE_TAG": tag} | extra)
    if result.returncode != 0:
        print("   not healthy:", (result.stderr.strip().splitlines() or ["?"])[-1])
        return False
    return version_from_api() == tag


def deploy(tag: str, extra: dict[str, str]) -> int:
    state = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {"now": None, "before": None}
    if docker("image", "inspect", f"{NAME}:{tag}").returncode == 0:
        print(f"REFUSED: the image {NAME}:{tag} exists already. Take a new tag")
        return 1
    print(f"build {tag}")
    built = docker("compose", "build", "migrate", env={"IMAGE_TAG": tag})
    if built.returncode != 0:
        print(built.stderr[-2000:])
        return 1
    print(f"start {tag}")
    if start(tag, extra):
        STATE.write_text(json.dumps({"now": tag, "before": state["now"]}), encoding="utf-8")
        print(f"OK, {tag} is running")
        return 0
    if state["now"] is None:
        print("FAILED, and there is no old version. Look at: docker compose logs")
        return 1
    print(f"rollback to {state['now']}")
    ok = start(state["now"], {})
    print(f"FAILED, but {state['now']} is running again" if ok else "ROLLBACK FAILED, call a person!")
    return 1


def back() -> int:
    state = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}
    if not state.get("before"):
        print("there is no version to go back to")
        return 1
    if not start(state["before"], {}):
        return 1
    STATE.write_text(json.dumps({"now": state["before"], "before": None}), encoding="utf-8")
    print(f"OK, {state['before']} is running again")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Deploy the ticket agent on this machine")
    parser.add_argument("tag", nargs="?")
    parser.add_argument("--set", action="append", default=[], metavar="NAME=VALUE", help="other configuration")
    parser.add_argument("--back", action="store_true")
    args = parser.parse_args()
    if args.back:
        return back()
    if not args.tag:
        parser.error("a tag is needed, for example 1.0")
    if any("=" not in x for x in args.set):
        parser.error("--set needs NAME=VALUE")
    return deploy(args.tag, dict(x.split("=", 1) for x in args.set))


if __name__ == "__main__":
    sys.exit(main())
