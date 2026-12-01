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

_bearer = HTTPBearer(
    auto_error=False,
    bearerFormat="JWT",
    description="JWT de acceso emitido por /auth/login",
)


@dataclass(frozen=True)
class AccessValidado:
    usuario_id: int
    token_version: int


@dataclass(frozen=True)
class UsuarioActual:
    usuario_id: int
    cuenta_id: int
    correo: str
    nombre_titular: str
    rol: str


def validar_access_jwt(
    credenciales: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> AccessValidado:
    if credenciales is None or credenciales.scheme.lower() != "bearer":
        raise UnauthorizedError("Se requiere un token Bearer válido")
    try:
        claims = leer_access_token(credenciales.credentials)
        sujeto = claims["sub"]
        usuario_id = int(sujeto)
        version = claims["ver"]
        if sujeto != str(usuario_id) or usuario_id <= 0 or type(version) is not int:
            raise jwt.InvalidTokenError("Claims de acceso inválidos")
    except (jwt.InvalidTokenError, TypeError, ValueError, OverflowError) as exc:
        raise UnauthorizedError("El token de acceso no es válido o venció") from exc
    return AccessValidado(usuario_id, version)


def get_usuario_actual(
    acceso: AccessValidado = Depends(validar_access_jwt),
    db: Session = Depends(get_db),
) -> UsuarioActual:
    resultado = UsuarioSQLRepository(db).obtener_por_id(acceso.usuario_id)
    if resultado is None:
        raise UnauthorizedError("El token de acceso no es válido o venció")
    usuario, cuenta = resultado
    if not usuario.activo or acceso.token_version != usuario.token_version:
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
