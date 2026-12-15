from datetime import datetime, timedelta, timezone
from uuid import UUID

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Depends
from fastapi.security import HTTPBearer

from app.config import signing_key
from app.core.exceptions import Rejected

hasher = PasswordHasher()
bearer = HTTPBearer(auto_error=False)


def matches(encoded, password):
    try:
        return hasher.verify(encoded, password)
    except (VerificationError, InvalidHashError):
        return False


def token(employee):
    return jwt.encode(
        {
            "sub": str(employee),
            "exp": datetime.now(timezone.utc) + timedelta(minutes=30),
        },
        signing_key(),
        algorithm="HS256",
    )


def identity(credentials=Depends(bearer)):
    if credentials:
        try:
            claims = jwt.decode(
                credentials.credentials,
                signing_key(),
                algorithms=["HS256"],
                options={"require": ["sub", "exp"]},
            )
            return UUID(claims["sub"])
        except (jwt.InvalidTokenError, ValueError):
            pass
    raise Rejected("authentication_required", 401)
