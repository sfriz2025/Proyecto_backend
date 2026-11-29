from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt

from .config import ACCESS_TOKEN_MINUTOS, JWT_SECRET

ALGORITMO = "HS256"


def crear_access_token(usuario_id: int, token_version: int = 0) -> str:
    vencimiento = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_MINUTOS
    )
    datos = {
        "sub": str(usuario_id),
        "exp": vencimiento,
        "type": "access",
        "ver": token_version,
    }
    return jwt.encode(datos, JWT_SECRET, algorithm=ALGORITMO)


def leer_access_token(token: str) -> dict:
    datos = jwt.decode(
        token,
        JWT_SECRET,
        algorithms=[ALGORITMO],
        options={"require": ["sub", "exp", "type", "ver"]},
    )
    if datos["type"] != "access":
        raise jwt.InvalidTokenError("El token debe ser de acceso.")
    return datos


def crear_token_recuperacion(usuario_id: int, minutos: int) -> tuple[str, str, datetime]:
    ahora = datetime.now(timezone.utc)
    vencimiento = ahora + timedelta(minutes=minutos)
    jti = str(uuid4())
    token = jwt.encode(
        {"sub": str(usuario_id), "exp": vencimiento, "iat": ahora, "jti": jti, "type": "password_reset"},
        JWT_SECRET,
        algorithm=ALGORITMO,
    )
    return token, jti, vencimiento


def leer_token_recuperacion(token: str) -> dict:
    datos = jwt.decode(
        token,
        JWT_SECRET,
        algorithms=[ALGORITMO],
        options={"require": ["sub", "exp", "iat", "jti", "type"]},
    )
    if datos["type"] != "password_reset":
        raise jwt.InvalidTokenError("El token no es de recuperación de contraseña.")
    return datos
