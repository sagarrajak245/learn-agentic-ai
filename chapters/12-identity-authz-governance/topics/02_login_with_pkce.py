"""
FUNDAMENTALS - Login with OAuth and PKCE

The agent must never see the password of the user. OAuth solves this in four steps:
  1. your app sends the user to the login server
  2. the user logs in THERE and agrees: "this app may read my orders"
  3. the login server sends a short CODE back to your app, through the browser
  4. your app exchanges the code for an ACCESS TOKEN

The code travels through the browser, and there it can be stolen. PKCE (say "pixy") makes a stolen code worthless:
  * before step 1, the app invents a random secret, the VERIFIER, and sends only its hash, the CHALLENGE
  * in step 4, the app must show the verifier. A thief has the code, but not the verifier

Other checks here: the code works only once, and only for a short time. In a real system, use a library and a login
service. This script is a tiny model to understand the idea.

OAuth 2.1 collects these rules in one document. In December 2026 it is still a draft, but the rules are already usual.

Read first:
  - PKCE: https://www.rfc-editor.org/rfc/rfc7636
  - OAuth 2.1 draft: https://datatracker.ietf.org/doc/draft-ietf-oauth-v2-1/

Run:  python topics/02_login_with_pkce.py
"""
import base64
import hashlib
import hmac
import secrets

import _common  # noqa: F401


def challenge_of(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode()


class LoginServer:
    def __init__(self) -> None:
        self.codes: dict[str, tuple[str, str]] = {}  # code -> (user, challenge)

    def login(self, user: str, challenge: str) -> str:
        """Steps 2 and 3. The user has logged in and agreed. Returns the code."""
        code = secrets.token_urlsafe(16)
        self.codes[code] = (user, challenge)
        return code

    def token(self, code: str, verifier: str) -> str:
        """Step 4."""
        user, challenge = self.codes.pop(code, (None, ""))  # pop: a code works only once
        if user is None:
            return "refused: unknown or used code"
        if not hmac.compare_digest(challenge_of(verifier), challenge):
            return "refused: wrong verifier"
        return f"access token for {user}"


if __name__ == "__main__":
    server = LoginServer()
    verifier = secrets.token_urlsafe(32)  # stays inside the app
    code = server.login("priya", challenge_of(verifier))
    print("our app            :", server.token(code, verifier))
    print("same code again    :", server.token(code, verifier))

    code = server.login("priya", challenge_of(verifier))
    print("thief with the code:", server.token(code, secrets.token_urlsafe(32)))
    print("our app, afterwards:", server.token(code, verifier))  # the code is burnt, Priya must log in again

# BREAK IT: remove the check with compare_digest. The thief gets the token of Priya, and only the code was needed.
