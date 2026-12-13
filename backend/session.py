"""One process, opaque tokens. A restart signs everyone out."""
import hashlib
import secrets
import time
from contextvars import ContextVar
from threading import Lock

identity = ContextVar("authenticated_account")
uid = identity.get
_tokens = {}
_lock = Lock()


def digest(token):
    return hashlib.sha256(token.encode()).digest()


def issue(account):
    token = secrets.token_urlsafe(32)
    with _lock:
        for key, (_, expiry) in list(_tokens.items()):
            if expiry <= time.monotonic():
                del _tokens[key]
        _tokens[digest(token)] = (account, time.monotonic() + 8 * 3600)
    return token


def resolve(token, revoke=False):
    with _lock:
        key = digest(token)
        account, expiry = _tokens.get(key, (None, 0))
        if revoke or expiry <= time.monotonic():
            _tokens.pop(key, None)
        return account if expiry > time.monotonic() else None
