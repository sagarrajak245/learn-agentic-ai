"""
FUNDAMENTALS - Tags, rollout and rollback

A TAG is a name for an image, and names can be moved. `latest` is only the image that somebody has pushed last. With
`latest` on the server you do not know what runs there, and you cannot go back.
  * tag with the git commit: ticket-agent:3f2a91c. One commit, one image, never overwritten
  * the exact name is the DIGEST (sha256:...). Nobody can move it

Three ways to change the version:
  RECREATE     stop old, start new. Simple, with a gap. Fine for workers with a queue
  ROLLING      one container after the other: start a new one, wait until it is READY, stop an old one
  BLUE-GREEN   a second complete set. Switch the traffic. The way back is another switch, but you pay twice for a while

In all cases: the health check decides, not the time. If the new one does not get ready, stop, and the old ones go on.

For agents: jobs that run for a long time meet a new version in the middle. The saved state of the old version must be
readable for the new one, the same rule as for the database (topic 06).

Read first:
  - Blue-green deployment: https://martinfowler.com/bliki/BlueGreenDeployment.html

Run:  python topics/08_tags_and_rollout.py
"""
import _common  # noqa: F401


class Registry:
    def __init__(self) -> None:
        self.tags = {}

    def push(self, tag: str, content: str) -> str:
        """Refuses to move a tag, except `latest`. Many registries have a switch for this."""
        if tag != "latest" and self.tags.get(tag, content) != content:
            return f"REFUSED, {tag} exists already"
        self.tags[tag] = content
        return "ok"


def rolling(new_is_healthy: bool, containers: int = 3) -> None:
    fleet = ["old"] * containers
    for i in range(containers):
        serving = len(fleet)  # the new one starts in addition, so there is no gap
        if not new_is_healthy:
            print(f"   new container is not ready -> STOP. {fleet}, {serving} are serving")
            return
        fleet[i] = "new"
        print(f"   {fleet}, never less than {serving} are serving")


def recreate(new_is_healthy: bool, containers: int = 3) -> None:
    print("   all old ones stopped, 0 are serving")
    print(f"   {['new' if new_is_healthy else 'BROKEN'] * containers}")


if __name__ == "__main__":
    registry = Registry()
    print("push 3f2a91c :", registry.push("3f2a91c", "good code"), "| again, other code:",
          registry.push("3f2a91c", "other code"))
    registry.push("latest", "good code")
    registry.push("latest", "bad code")
    print("latest       :", registry.tags["latest"], "<- and where is the good one?\n")
    for healthy in (True, False):
        print(f"new version is {'healthy' if healthy else 'broken'}")
        rolling(healthy)
        recreate(healthy)

# BREAK IT: ignore the health in rolling(): delete the `if` with its two lines. A broken version is rolled out in perfect
# order, one container after the other.
