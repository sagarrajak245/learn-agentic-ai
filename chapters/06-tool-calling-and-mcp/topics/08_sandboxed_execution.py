"""
FUNDAMENTALS - Running code that a model wrote

Code execution makes agents strong: they can calculate, transform files, test their own work. But you are running a
program written by something that reads untrusted text. Plan for the day it is hostile.

This script gives you the first layer: a separate process with
  * a clean environment, so API keys are not visible    * a time limit
  * its own empty folder                                * a limit on the output you read back

It is NOT a sandbox. The process still has your user rights: it can read your files and use the network. The last
demo line proves the first part. A real sandbox needs both of these, enforced by the operating system:
  * FILE isolation    - otherwise it can read ~/.ssh
  * NETWORK isolation - otherwise it can send what it read to someone
One without the other is not enough. Options: a container with tight settings, gVisor, a small virtual machine
(Firecracker), or a hosted sandbox. A container for this job could be started like this (chapter 16 covers Docker):

  docker run --rm --network none --read-only --memory 256m --cpus 1 --pids-limit 64 --cap-drop ALL
             --security-opt no-new-privileges --user 65534:65534 -v <folder>:/work:ro python:3.11-slim python /work/job.py

Read first:
  - Anthropic, Claude Code sandboxing: https://www.anthropic.com/engineering/claude-code-sandboxing
  - Docker, running containers (limits and security options): https://docs.docker.com/engine/containers/run/

Run:  python topics/08_sandboxed_execution.py      (takes about 2 seconds)
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import _common  # noqa: F401

MAX_OUTPUT = 200


def run_code(code: str, timeout: float = 1.5) -> str:
    """Run Python code in a separate process. Returns text for the model."""
    with tempfile.TemporaryDirectory() as folder:
        job = Path(folder) / "job.py"
        job.write_text(code, encoding="utf-8")
        # Only what Python needs to start on Windows. Nothing else is copied from our environment.
        env = {k: os.environ[k] for k in ("SYSTEMROOT",) if k in os.environ}
        try:
            p = subprocess.run([sys.executable, "-I", str(job)], cwd=folder, env=env, timeout=timeout,
                               stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace")
        except subprocess.TimeoutExpired:
            return f"ERROR stopped after {timeout} seconds"
    output = (p.stdout if p.returncode == 0 else "ERROR " + p.stderr.strip().splitlines()[-1]).strip()
    return output if len(output) <= MAX_OUTPUT else output[:MAX_OUTPUT] + f"... (cut, {len(output)} characters)"


if __name__ == "__main__":
    os.environ["MY_API_KEY"] = "secret-123"
    print("calculation   :", run_code("print(sum(range(101)))"))
    print("mistake       :", run_code("print(1/0)"))
    print("endless loop  :", run_code("while True: pass"))
    print("huge output   :", run_code("print('x' * 100000)")[-30:])
    print("steal the key :", run_code("import os; print(os.environ.get('MY_API_KEY'))"))
    # The weak point: a file outside its folder is still readable.
    print("read our file :", run_code(f"print(open({__file__!r}, encoding='utf-8').read()[4:31])"))

# BREAK IT: pass env=None to subprocess.run. The key is stolen: by default a child process gets a copy of your whole
# environment, and that is usually where the secrets are.
