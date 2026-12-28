"""
FUNDAMENTALS - Image, layers and the build cache

An IMAGE is a package with everything your program needs: a small Linux, Python, your libraries, your code. A CONTAINER
is a running image. So "it works on my machine" becomes "it works everywhere with this image".

A Dockerfile builds the image line by line. Each line makes a LAYER, and Docker remembers it. If a line and everything
before it did not change, Docker takes the old layer. After the first change, ALL following lines run again.

So the order is the whole trick: things that change rarely come first, your code comes last.
  FROM python            changes once a month
  COPY requirements.txt  changes once a week
  RUN pip install        slow!
  COPY app               changes every hour

Two more ideas:
  * MULTI-STAGE build: build in one image, copy only the result into a second, small one. No compiler in production
  * exact versions (requirements with == and hashes). Otherwise the same Dockerfile gives another image tomorrow

Read first:
  - Docker, best practices: https://docs.docker.com/build/building/best-practices/

Run:  python topics/01_image_layers_and_cache.py
"""
import hashlib

import _common  # noqa: F401

SECONDS = {"FROM": 0, "COPY": 1, "RUN": 60}

CODE_FIRST = ["FROM python:3.11-slim", "COPY requirements.txt app", "RUN pip install"]
CODE_LAST = ["FROM python:3.11-slim", "COPY requirements.txt", "RUN pip install", "COPY app"]


class Docker:
    def __init__(self) -> None:
        self.cache = set()

    def build(self, dockerfile: list[str], files: dict[str, str]) -> int:
        """Returns the seconds. The key of a layer contains the key of the layer before."""
        seconds, key = 0, ""
        for line in dockerfile:
            command, *names = line.split()
            content = "".join(files.get(name, "") for name in names) if command == "COPY" else ""
            key = hashlib.sha256(f"{key}{line}{content}".encode()).hexdigest()
            if key not in self.cache:
                self.cache.add(key)
                seconds += SECONDS[command]
        return seconds


if __name__ == "__main__":
    for name, dockerfile in (("code first", CODE_FIRST), ("code last", CODE_LAST)):
        docker, files = Docker(), {"requirements.txt": "fastapi==1", "app": "print(1)"}
        times = [docker.build(dockerfile, files)]
        times.append(docker.build(dockerfile, files | {"app": "print(2)"}))
        times.append(docker.build(dockerfile, files | {"app": "print(3)"}))
        times.append(docker.build(dockerfile, {"requirements.txt": "fastapi==2", "app": "print(3)"}))
        print(f"{name:10}: first build {times[0]}s, code changed {times[1]}s, again {times[2]}s, new library {times[3]}s")

# BREAK IT: put "RUN apt-get update" as the LAST line of CODE_LAST. Now every change of the code costs a minute again.
