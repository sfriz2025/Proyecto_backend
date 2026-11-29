from dataclasses import dataclass
from typing import Callable

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from core.errors import ForbiddenError, UnauthorizedError
from infrastructure.database import get_db
from infrastructure.repositories.usuarios_repository import UsuarioSQLRepository
from infrastructure.security.jwt_service import leer_access_token

_bearer = HTTPBearer(auto_error=False, description="JWT de acceso emitido por /auth/login")


@dataclass(frozen=True)
class UsuarioActual:
    usuario_id: int
    cuenta_id: int
    correo: str
    nombre_titular: str
    rol: str


def get_usuario_actual(
    credenciales: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> UsuarioActual:
    if credenciales is None or credenciales.scheme.lower() != "bearer":
        raise UnauthorizedError("Se requiere un token Bearer válido")
    try:
        claims = leer_access_token(credenciales.credentials)
        usuario_id = int(claims["sub"])
    except (jwt.InvalidTokenError, KeyError, TypeError, ValueError) as exc:
        raise UnauthorizedError("El token de acceso no es válido o venció") from exc

    resultado = UsuarioSQLRepository(db).obtener_por_id(usuario_id)
    if resultado is None:
        raise UnauthorizedError("El token de acceso no es válido o venció")
    usuario, cuenta = resultado
    if not usuario.activo or claims.get("ver") != usuario.token_version:
        raise UnauthorizedError("El token de acceso fue revocado")
    return UsuarioActual(
        usuario_id=usuario.id,
        cuenta_id=cuenta.id,
        correo=cuenta.correo,
        nombre_titular=cuenta.nombre_titular,
        rol=usuario.rol,
    )


def requiere_rol(*roles: str) -> Callable:
    def validar_rol(usuario: UsuarioActual = Depends(get_usuario_actual)) -> UsuarioActual:
        if usuario.rol not in roles:
            raise ForbiddenError("No tienes permiso para realizar esta operación")
        return usuario

    return validar_rol
