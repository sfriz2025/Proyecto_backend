import secrets

from pwdlib import PasswordHash

_hasher = PasswordHash.recommended()
HASH_FICTICIO_LOGIN = _hasher.hash(secrets.token_urlsafe(24))


# Registro y restablecimiento convierten la contraseña en un hash antes de guardarla.
def hashear_contrasena(contrasena: str) -> str:
    return _hasher.hash(contrasena)


def verificar_contrasena(contrasena: str, hash_guardado: str) -> bool:
    return _hasher.verify(contrasena, hash_guardado)


# ----------------------------------------
# ANOTACIONES | para Cata
# ----------------------------------------
# Este archivo conecta el servicio de autenticación con pwdlib.
# => Registro y recuperación generan un hash para guardar la contraseña.
# => Login verifica si la contraseña recibida corresponde al hash que ya está en la base.
