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

#importaciones de seguridad para la autenticacion de usuarios y verificacion de roles.

_bearer = HTTPBearer(
    auto_error=False,
    bearerFormat="JWT",
    description="JWT de acceso emitido por /auth/login",
)
#este fragmento de código define clases de datos y
#funciones para la autenticación, 
#ademas de la autorización de usuarios en una aplicación FastAPI.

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
#estos @dataclass(frozen=True) definen clases inmutables
# que representan la información del usuario y los datos de acceso validados.

# HTTPBearer toma el token de Authorization y habilita Authorize en OpenAPI para rutas protegidas.
#todo esto es posible porque se esta usando la libreria fastapi.security
# que permite la autenticacion de usuarios y verificacion de roles.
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
#antes del try  en este fr
"""
    credenciales: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> AccessValidado:
    if credenciales is None or credenciales.scheme.lower() != "bearer":
        raise UnauthorizedError("Se requiere un token Bearer válido")
"""
#antes del try en este fragmento verde
#este fragmento de código define la función validar_access_jwt que valida un token JWT de acceso.
#para luego ejecutar el try donde se leen los claims del token y se verifica su validez.

#------------------------------------------------

# Después de verificar el JWT, consulta si el usuario sigue activo y si la versión coincide.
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

#En este otro fragmento de código, 
# la función get_usuario_actual obtiene la información del usuario actual
# a partir del token de acceso validado.
#de no ser asi, se lanza un error de autorización.
#que da el mensaje "El token de acceso no es válido o venció" o "El token de acceso fue revocado"
# según corresponda.
#para retornar un objeto UsuarioActual con la información del usuario y su cuenta.
#-------------------------------------------------

# Acá la API comprueba el rol real del usuario en cada ruta que exige permisos.
# => Si Carlos envía una escritura con su token de cliente, recibe 403 antes de guardar datos.
def requiere_rol(*roles: str) -> Callable:
    def validar_rol(usuario: UsuarioActual = Depends(get_usuario_actual)) -> UsuarioActual:
        if usuario.rol not in roles:
            raise ForbiddenError("No tienes permiso para realizar esta operación")
        return usuario

    return validar_rol

#Y finalmente en este fragmento de código,
# la función requiere_rol devuelve una dependencia de FastAPI que verifica
# si el usuario actual tiene uno de los roles requeridos para acceder a un endpoint específico.
# Si el usuario no tiene el rol adecuado, 
# se lanza un error de tipo ForbiddenError con un mensaje 
# indicando que no tiene permiso para realizar la operación.
#lo que retorna a un codigo de estado HTTP 403 (Forbidden) al cliente.
#-----------------------------

#---------------------
# ANOTACIONES | para cata
#---------------------  
#Bueno lo que hace el contenido de este archivo en general
#es proporcionar mecanismos de autenticación y autorización en una aplicación FastAPI.
#donde valida los tokens JTW de acceso, 
# obtiene la información del usuario actual 
# y verifica los roles requeridos para acceder a ciertos endpoints.

#esto sigue un flujo asi:

#=>ingresa usuario y contraseña en /auth/login
#=>se genera un token JWT de acceso
#=>el token se envía en el encabezado Authorization de las solicitudes a los endpoints protegidos

#si esto no se cumple o un campo esta mal
#El flujo es el siguiente:
#1. El usuario envía una solicitud a un endpoint protegido con un token JWT en el encabezado Authorization.
#2. La función validar_access_jwt extrae y valida el token JWT
#3. Si el token es válido, se obtiene la información del usuario actual mediante get_usuario_actual.
#4. Si el usuario tiene el rol requerido, se permite el acceso al endpoint;
#   de lo contrario, se lanza un error ForbiddenError.

#aunque se vera mejor en una archivo UML que pondremos en el ppt cata xd.
#Bueno si es que les esto xd.

