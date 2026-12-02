from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt

from .config import ACCESS_TOKEN_MINUTOS, JWT_SECRET

ALGORITMO = "HS256"


# Firma el ID y la versión del usuario con HS256. FastAPI lee este JWT desde Authorization.
def crear_access_token(usuario_id: int, token_version: int = 0) -> str:
    vencimiento = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_MINUTOS)
    datos = {
        "sub": str(usuario_id),
        "exp": vencimiento,
        "type": "access",
        "ver": token_version,
    }
    return jwt.encode(datos, JWT_SECRET, algorithm=ALGORITMO)


# PyJWT comprueba la firma y el vencimiento antes de aceptar los datos del token.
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


# Este bloque crea el JWT que va en el enlace enviado al correo.
# => jti identifica el permiso de recuperación y exp marca hasta cuándo sirve.
def crear_token_recuperacion(usuario_id: int, minutos: int) -> tuple[str, str, datetime]:
    ahora = datetime.now(timezone.utc)
    vencimiento = ahora + timedelta(minutes=minutos)
    jti = str(uuid4())
    token = jwt.encode(
        {
            "sub": str(usuario_id),
            "exp": vencimiento,
            "iat": ahora,
            "jti": jti,
            "type": "password_reset",
        },
        JWT_SECRET,
        algorithm=ALGORITMO,
    )
    return token, jti, vencimiento


def leer_token_recuperacion(token: str) -> dict:
    # Acá revisamos que el token tenga firma válida, siga vigente y sea de recuperación.
    datos = jwt.decode(
        token,
        JWT_SECRET,
        algorithms=[ALGORITMO],
        options={"require": ["sub", "exp", "iat", "jti", "type"]},
    )
    if datos["type"] != "password_reset":
        raise jwt.InvalidTokenError("El token no es de recuperación de contraseña.")
    return datos


# ----------------------------------------
# ANOTACIONES | para Cata
# ----------------------------------------
# Acá se crean y verifican los JWT que utiliza la API.
# => El access lleva el ID, el vencimiento y la versión del usuario. Se manda como Bearer para
# acceder a rutas protegidas.
# => El JWT de recuperación lleva un jti para identificar el permiso guardado y controlar que se use
# una sola vez.
