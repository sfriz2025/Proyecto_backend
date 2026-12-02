from fastapi import APIRouter, Cookie, Depends, Response, status
from sqlalchemy.orm import Session

from application.services.auth_service import AuthService
from core.errors import ErrorResponse, UnauthorizedError
from infrastructure.database import get_db
from infrastructure.repositories.usuarios_repository import UsuarioSQLRepository
from infrastructure.security.config import REFRESH_COOKIE_SECURE
from infrastructure.security.email_sender import enviar_enlace_recuperacion
from infrastructure.security.password_hasher import (
    HASH_FICTICIO_LOGIN,
    hashear_contrasena,
    verificar_contrasena,
)
from presentation.dependencies import UsuarioActual, get_usuario_actual
from presentation.schemas.auth_schemas import (
    LoginCreate,
    MensajeResponse,
    RecuperacionConfirmacion,
    RecuperacionSolicitud,
    RegistroCreate,
    RegistroResponse,
    TokenResponse,
    UsuarioAutenticadoResponse,
)

# -------------------------------------


router = APIRouter(prefix="/auth", tags=["Autenticación"])
_COOKIE = "foodcart_refresh"
_RESPUESTAS_ERROR = {
    401: {"model": ErrorResponse, "description": "Credencial o token inválido"},
    403: {"model": ErrorResponse, "description": "Permiso insuficiente"},
    409: {"model": ErrorResponse, "description": "Correo ya registrado"},
    422: {"model": ErrorResponse, "description": "Datos inválidos"},
}
# esta parte establece un enrutador de FastAPI para manejar las rutas relacionadas con la
# autenticación,
# incluyendo el prefijo "/auth" y las etiquetas correspondientes para la documentación de la API.
# -------------------------------------


def get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    return AuthService(
        UsuarioSQLRepository(db),
        hashear_contrasena,
        verificar_contrasena,
        enviar_enlace_recuperacion,
        HASH_FICTICIO_LOGIN,
    )


# aca se define una función de dependencia que crea una instancia del servicio de autenticación
# (AuthService)
# utilizando un repositorio de usuarios basado en SQL y las funciones de hash y verificación de
# contraseñas,
#  así como la función para enviar correos de recuperación de contraseña.
# -------------------------------------


# El navegador recibe el refresh por Set-Cookie. El access_token se devuelve en el JSON.
def _poner_refresh(response: Response, token: str, max_age: int) -> None:
    response.set_cookie(
        key=_COOKIE,
        value=token,
        max_age=max_age,
        httponly=True,
        secure=REFRESH_COOKIE_SECURE,
        samesite="strict",
        path="/auth",
    )


def _respuesta_token(datos: dict) -> dict:
    return {
        "access_token": datos["access_token"],
        "token_type": "bearer",
        "expires_in": datos["expires_in"],
        "usuario": datos["usuario"],
    }


@router.post(
    "/registro",
    response_model=RegistroResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar una cuenta con acceso",
    description="Crea el perfil y usuario con rol cliente. La contraseña se almacena como hash.",
    responses=_RESPUESTAS_ERROR,
)
def registrar(datos: RegistroCreate, servicio: AuthService = Depends(get_auth_service)):
    return servicio.registrar(
        nombre_titular=datos.nombre_titular,
        correo=datos.correo,
        presupuesto_mensual=datos.presupuesto_mensual,
        contrasena=datos.contrasena.get_secret_value(),
    )


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Iniciar sesión",
    description="Entrega un access JWT y coloca el refresh opaco en una cookie HttpOnly.",
    responses={401: _RESPUESTAS_ERROR[401], 422: _RESPUESTAS_ERROR[422]},
)
def iniciar_sesion(
    datos: LoginCreate,
    response: Response,
    servicio: AuthService = Depends(get_auth_service),
):
    resultado = servicio.iniciar_sesion(datos.correo, datos.contrasena.get_secret_value())
    _poner_refresh(response, resultado["refresh_token"], resultado["refresh_max_age"])
    return _respuesta_token(resultado)


@router.get(
    "/me",
    response_model=UsuarioAutenticadoResponse,
    summary="Consultar el usuario autenticado",
    responses={401: _RESPUESTAS_ERROR[401]},
)
def usuario_actual(usuario: UsuarioActual = Depends(get_usuario_actual)):
    return {
        "usuario_id": usuario.usuario_id,
        "cuenta_id": usuario.cuenta_id,
        "correo": usuario.correo,
        "nombre_titular": usuario.nombre_titular,
        "rol": usuario.rol,
    }


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Renovar access JWT",
    description="Rota el refresh de cookie. Si se reutiliza uno anterior, revoca su familia.",
    responses={401: _RESPUESTAS_ERROR[401]},
)
def renovar_sesion(
    response: Response,
    refresh_token: str | None = Cookie(None, alias=_COOKIE),
    servicio: AuthService = Depends(get_auth_service),
):
    if not refresh_token:
        raise UnauthorizedError("No hay una sesión renovable")
    resultado = servicio.renovar(refresh_token)
    _poner_refresh(response, resultado["refresh_token"], resultado["refresh_max_age"])
    return _respuesta_token(resultado)


@router.post(
    "/logout",
    response_model=MensajeResponse,
    summary="Cerrar sesión",
    description=(
        "Revoca el refresh persistido y elimina la cookie; el access vence en hasta 15 minutos."
    ),
)
def cerrar_sesion(
    response: Response,
    refresh_token: str | None = Cookie(None, alias=_COOKIE),
    servicio: AuthService = Depends(get_auth_service),
):
    servicio.cerrar_sesion(refresh_token)
    response.delete_cookie(
        key=_COOKIE,
        path="/auth",
        httponly=True,
        secure=REFRESH_COOKIE_SECURE,
        samesite="strict",
    )
    return {"mensaje": "Sesión cerrada"}


@router.post(
    "/recuperar",
    response_model=MensajeResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Solicitar recuperación de contraseña",
    description=(
        "Envía un enlace de uso único por correo. "
        "La respuesta no revela si el correo está registrado."
    ),
)
def solicitar_recuperacion(
    datos: RecuperacionSolicitud,
    servicio: AuthService = Depends(get_auth_service),
):
    servicio.solicitar_recuperacion(datos.correo)
    return {
        "mensaje": ("Si la cuenta existe, enviaremos instrucciones para restablecer la contraseña")
    }


@router.post(
    "/restablecer",
    response_model=MensajeResponse,
    summary="Restablecer contraseña",
    description="Consume una sola vez el JWT de recuperación y revoca sesiones anteriores.",
    responses={401: _RESPUESTAS_ERROR[401], 422: _RESPUESTAS_ERROR[422]},
)
def restablecer_contrasena(
    datos: RecuperacionConfirmacion,
    servicio: AuthService = Depends(get_auth_service),
):
    servicio.restablecer_contrasena(
        datos.token.get_secret_value(), datos.nueva_contrasena.get_secret_value()
    )
    return {"mensaje": "Contraseña actualizada. Inicia sesión nuevamente."}


# ----------------------------------------
# ANOTACIONES | para Cata
# ----------------------------------------
# Acá se conectan las rutas de Swagger con AuthService.
# => Login y refresh devuelven el access_token en el JSON y envían foodcart_refresh por Set-Cookie.
# => /auth/me usa el Bearer para mostrar el perfil. Logout elimina la cookie y revoca su refresh.
