"""
CHAPTER 12 PROJECT, part 1 - Tokens that name the user AND the agent

  login(user)            what the user has after the login (topic 02 shows the login itself)
  exchange(...)          a small token for one agent, one user, one service, 5 minutes (topic 03)
  check(...)             what the service does with every token that arrives

A token can only contain rights that the user AND the agent have. The limits of the agent come from registry.json.
"""
import secrets
import time

import jwt  # PyJWT

KEY = secrets.token_hex(32)  # new for every start. Real systems sign with a private key in a key store
MINUTES = 5
SERVICE = "shop-tools"
RIGHT_FOR = {"get_order": "orders:read", "refund": "orders:refund"}  # tool -> the one right it needs
USERS = {
    "priya": {"orders:read", "orders:refund"},
    "tom": {"orders:read"},
}


def _sign(minutes: float, **claims) -> str:
    return jwt.encode({**claims, "exp": time.time() + minutes * 60}, KEY, algorithm="HS256")


def login(user: str) -> str:
    if user not in USERS:
        raise PermissionError(f"unknown user {user}")
    return _sign(60, sub=user, aud="login")


def exchange(user_token: str, agent: str, agent_tools: list[str], minutes: float = MINUTES) -> str:
    """The caller has already proven that it is this agent. (Here: control.py starts it.)"""
    user = jwt.decode(user_token, KEY, algorithms=["HS256"], audience="login")["sub"]
    granted = USERS[user] & {RIGHT_FOR[t] for t in agent_tools}
    if not granted:
        raise PermissionError(f"{agent} can do nothing for {user}")
    return _sign(minutes, sub=user, act={"sub": agent}, aud=SERVICE, scope=" ".join(sorted(granted)),
                 jti=secrets.token_hex(4))


def check(token: str) -> dict:
    """Signature, expiry and audience. Raises jwt.InvalidTokenError."""
    return jwt.decode(token, KEY, algorithms=["HS256"], audience=SERVICE,
                      options={"require": ["exp", "sub", "act", "scope", "jti"]})
