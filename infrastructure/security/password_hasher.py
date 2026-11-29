from pwdlib import PasswordHash
import secrets

_hasher = PasswordHash.recommended()
HASH_FICTICIO_LOGIN = _hasher.hash(secrets.token_urlsafe(24))


def hashear_contrasena(contrasena: str) -> str:
    return _hasher.hash(contrasena)


def verificar_contrasena(contrasena: str, hash_guardado: str) -> bool:
    return _hasher.verify(contrasena, hash_guardado)
