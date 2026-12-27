"""
FUNDAMENTALS - Tenant isolation

A TENANT is one customer company of your product. Its data must never reach another tenant. With memory this is
easy to get wrong, because one bad read puts somebody else's private data into a friendly answer.

The trap: store.search(namespace) matches a PREFIX, like searching a folder with all its subfolders.
    search(("shop-a", "priya"))  -> Priya's memories
    search(("shop-a",))          -> every user of shop-a
    search(())                   -> every tenant
One missing value and the search quietly returns too much. No error.

So do not let nodes or tools touch the store directly. Give them a small wrapper that:
  * is created once per request, from the LOGIN (never from the chat, never from an argument the model fills in)
  * adds tenant and user to every call, and refuses empty values
In production add a second wall in the database, such as row-level security or one store per tenant.

Read first:
  - Microsoft Foundry, what is memory (scope): https://learn.microsoft.com/azure/foundry/agents/concepts/what-is-memory

Run:  python topics/06_tenant_isolation.py
"""
import re

from langgraph.store.memory import InMemoryStore

import _common  # noqa: F401


class UserMemory:
    """The only door to the store. It can reach exactly one user of one tenant."""

    def __init__(self, store: InMemoryStore, tenant: str, user: str) -> None:
        for name, value in (("tenant", tenant), ("user", user)):
            if not re.fullmatch(r"[a-z0-9_-]+", value or ""):
                raise ValueError(f"invalid {name}: {value!r}")
        self._store = store
        self._folder = (tenant, user, "memories")

    def save(self, key: str, value: str) -> None:
        self._store.put(self._folder, key, {"value": value})

    def all(self) -> dict[str, str]:
        return {i.key: i.value["value"] for i in self._store.search(self._folder, limit=100)}


store = InMemoryStore()
UserMemory(store, "shop-a", "priya").save("phone", "555-0100")
UserMemory(store, "shop-a", "tom").save("phone", "555-0111")
UserMemory(store, "shop-b", "priya").save("phone", "555-0199")  # same name, another company, another person

if __name__ == "__main__":
    print("raw search, user forgotten  :", [i.value["value"] for i in store.search(("shop-a",))])
    print("raw search, empty namespace :", [i.value["value"] for i in store.search(())])
    print("wrapper, priya of shop-a    :", UserMemory(store, "shop-a", "priya").all())
    print("wrapper, priya of shop-b    :", UserMemory(store, "shop-b", "priya").all())
    try:
        UserMemory(store, "shop-a", "")
    except ValueError as e:
        print("wrapper, user forgotten     : ERROR,", e)

# BREAK IT: set self._folder = (user, "memories"). Both Priyas now share one memory: the second save replaced the
# first phone number, and shop-a sees the number of a stranger.
