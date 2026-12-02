import hashlib
import hmac

from infrastructure.security.config import JWT_SECRET


# Los repositorios reciben huellas del refresh y del identificador de recuperación.
def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def hash_identifier(value: str) -> str:
    return hmac.new(
        JWT_SECRET.encode("utf-8"), value.strip().lower().encode("utf-8"), hashlib.sha256
    ).hexdigest()


# ----------------------------------------
# ANOTACIONES | para Cata
# ----------------------------------------
# Estas funciones preparan los valores que se guardan para comprobar una renovación o una
# recuperación.
# => El repositorio compara el hash del refresh o del identificador de recuperación con el que tiene
# guardado.
