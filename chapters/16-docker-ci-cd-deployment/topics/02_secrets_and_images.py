"""
FUNDAMENTALS - No secrets in images

An image is copied to a registry, to servers and to laptops. Everybody who can pull it can read every file in it. Three
famous mistakes:
  1. `COPY . .` also copies .env, .git and your notes. Use a .dockerignore, and better: copy only named folders
  2. COPY the key, use it, and RUN rm the key. The layer with the key is still there! Layers are never changed
  3. ARG or ENV with a key. Everybody can read it with `docker history` or `docker inspect`

The right way:
  * while building (private package): RUN --mount=type=secret. The file is there for one command, and in no layer
  * while running: the platform gives the secret to the container, as a file in /run/secrets or as a variable.
    A file is a bit better: variables often end up in error reports

If a key was in an image: deleting the image does not help. Change the key.

Read first:
  - Docker, build secrets: https://docs.docker.com/build/building/secrets/

Run:  python topics/02_secrets_and_images.py
"""
import fnmatch
import io
import tarfile

import _common  # noqa: F401

FOLDER = {"app/api.py": "code", "requirements.txt": "fastapi", ".env": "GROQ_API_KEY=not-a-real-key",
          ".git/config": "...", "notes/customers.csv": "Priya, Main Road 5"}


def layer(files: dict[str, str]) -> bytes:
    """A real layer is also just a tar file."""
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w") as tar:
        for name, text in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(text)
            tar.addfile(info, io.BytesIO(text.encode()))
    return buffer.getvalue()


def in_container(layers: list[bytes]) -> set[str]:
    """What a running container sees. A file '.wh.X' in a later layer hides X. It does not remove it."""
    seen = set()
    for data in layers:
        with tarfile.open(fileobj=io.BytesIO(data)) as tar:
            for name in tar.getnames():
                seen.discard(name[4:]) if name.startswith(".wh.") else seen.add(name)
    return seen


def thief(layers: list[bytes]) -> list[str]:
    """Somebody who opens every layer (`docker save` gives them to everybody)."""
    found = []
    for number, data in enumerate(layers, start=1):
        with tarfile.open(fileobj=io.BytesIO(data)) as tar:
            if ".env" in tar.getnames():
                found.append(f"layer {number}: {tar.extractfile('.env').read().decode()}")
    return found


def copy_all(ignore: list[str]) -> dict[str, str]:
    return {n: t for n, t in FOLDER.items() if not any(fnmatch.fnmatch(n, rule) for rule in ignore)}


if __name__ == "__main__":
    layers = [layer(copy_all([])), layer({".wh..env": ""})]  # COPY . .   and then   RUN rm .env
    print("container sees :", sorted(in_container(layers)))
    print("thief finds    :", thief(layers))

    ignored = [layer(copy_all([".env", ".git/*"]))]
    print("\nwith .dockerignore:", sorted(in_container(ignored)), "<- the customers are still there!")
    named = [layer({n: t for n, t in FOLDER.items() if n.startswith(("app/", "requirements.txt"))})]
    print("only named folders:", sorted(in_container(named)))

# BREAK IT: add a file "prod.env" to FOLDER and look at the version with .dockerignore. A list of forbidden things is
# never complete. A list of allowed things is.
