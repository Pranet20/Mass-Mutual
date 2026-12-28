"""Shared startup policy for the API and demo tools."""
import hashlib
import os
import secrets

_LOCAL = {"development", "dev", "local", "test", "testing"}


def local_mode():
    # A cloud setting must win over a conflicting local alias.
    return all(os.getenv(key, "development").strip().lower() in _LOCAL
               for key in ("ENV", "ENVIRONMENT"))


def signing_key():
    key = os.getenv("JWT_SECRET_KEY") or os.getenv("SECRET_KEY") or ""
    if local_mode():
        return key if key.strip() else secrets.token_hex(32)

    # Reject both previously published values even if copied into a secret store.
    value = key.strip().encode()
    if (len(value) < 32 or len(set(value)) == 1 or
            hashlib.sha256(value).hexdigest() in {
                "bebdaacd1823671dbc973ca3549fe8711b7bb49efa722a5bc394ba9f55550f59",
                "eb98bd89fe9fd725aaa4fc6d209e936a055890aa7743788eadedbfba0bc2e710",
            }):
        raise RuntimeError("Configure JWT_SECRET_KEY with at least 32 random bytes")
    return key
