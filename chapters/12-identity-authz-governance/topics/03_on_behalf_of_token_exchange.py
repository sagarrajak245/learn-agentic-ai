"""
FUNDAMENTALS - Acting on behalf of a user: token exchange

The user is logged in, and the agent has its own identity. Now the agent must call the order service. Do not pass on the
token of the user: it can do everything the user can do, in every service. EXCHANGE it for a small new one (RFC 8693):

  subject_token  who is it for?     the token of the user
  actor_token    who is acting?     the token of the agent
  audience       where will it work?   only in this one service
  scope          what may it do?       only what this task needs

The new token contains   sub = priya   and   act = {sub: refund-agent}.   Both names, like in topic 01.

The rights are the CROSS SECTION: what the user may do AND what the agent may do AND what was asked for. So an agent never
gives a user more rights, and a user never gives an agent more rights.

The service checks: signature, expiry, AUDIENCE, scope. If it forgets the audience, a token for the weather service opens
the bank. MCP demands this check too: a server must only accept tokens that were issued for it.

Read first:
  - Token exchange: https://www.rfc-editor.org/rfc/rfc8693
  - MCP authorization: https://modelcontextprotocol.io/specification/latest/basic/authorization

Run:  python topics/03_on_behalf_of_token_exchange.py
"""
import secrets
import time

import jwt  # PyJWT

import _common  # noqa: F401

# One shared key is fine for a lesson. Real systems sign with a private key, and services know only the public one.
KEY = secrets.token_hex(32)
USER_RIGHTS = {"priya": {"orders:read", "orders:refund"}, "tom": {"orders:read"}}
AGENT_RIGHTS = {"refund-agent": {"orders:read", "orders:refund"}, "faq-agent": {"docs:read"}}


def sign(minutes: float = 5, **claims) -> str:
    return jwt.encode({**claims, "exp": time.time() + minutes * 60}, KEY, algorithm="HS256")


def read(token: str, audience: str) -> dict:
    # algorithms is a fixed list: never trust the algorithm that is written in the token
    return jwt.decode(token, KEY, algorithms=["HS256"], audience=audience)


def exchange(subject_token: str, actor_token: str, audience: str, scope: set[str]) -> str:
    user = read(subject_token, "login")["sub"]
    agent = read(actor_token, "login")["sub"]
    granted = scope & USER_RIGHTS[user] & AGENT_RIGHTS[agent]
    if not granted:
        raise PermissionError("nothing left after the cross section")
    return sign(sub=user, act={"sub": agent}, aud=audience, scope=" ".join(sorted(granted)))


def order_service(token: str, needed: str) -> str:
    try:
        claims = read(token, audience="orders")
    except jwt.InvalidTokenError as e:
        return f"refused: {type(e).__name__}"
    if needed not in claims["scope"].split():
        return f"refused: no right for {needed}"
    return f"ok, {claims['act']['sub']} on behalf of {claims['sub']}"


if __name__ == "__main__":
    login = {user: sign(sub=user, aud="login") for user in USER_RIGHTS}
    agents = {agent: sign(sub=agent, aud="login") for agent in AGENT_RIGHTS}
    both = {"orders:read", "orders:refund"}

    token = exchange(login["priya"], agents["refund-agent"], "orders", both)
    print("Priya, refund         :", order_service(token, "orders:refund"))
    token = exchange(login["tom"], agents["refund-agent"], "orders", both)
    print("Tom, refund           :", order_service(token, "orders:refund"))
    print("Tom, read             :", order_service(token, "orders:read"))
    try:
        exchange(login["priya"], agents["faq-agent"], "orders", both)
    except PermissionError as e:
        print("faq-agent             :", e)
    print("raw login token       :", order_service(login["priya"], "orders:refund"))
    other = exchange(login["priya"], agents["refund-agent"], "weather", both)
    print("token for the weather :", order_service(other, "orders:refund"))

# BREAK IT: in exchange, remove `& USER_RIGHTS[user]`. Tom may now pay refunds, only because he asks an agent that can.
# This is the confused deputy from chapter 11.
