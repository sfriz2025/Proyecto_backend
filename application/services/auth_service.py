import logging
import secrets
from datetime import datetime, timedelta, timezone

import jwt

from core.errors import UnauthorizedError
from domain.cuentas_domain import Cuenta
from infrastructure.security.config import (
    ACCESS_TOKEN_MINUTOS,
    LOGIN_BLOQUEO_MINUTOS,
    LOGIN_MAX_INTENTOS,
    RECUPERACION_TOKEN_MINUTOS,
    REFRESH_TOKEN_DIAS,
)
from infrastructure.security.jwt_service import (
    crear_access_token,
    crear_token_recuperacion,
    leer_token_recuperacion,
)
from infrastructure.security.token_hash import hash_identifier, hash_token

_logger = logging.getLogger(__name__)
_MENSAJE_CREDENCIALES = "Correo o contraseña incorrectos"


# Coordina registro, login, renovación y recuperación usando el repositorio y las funciones de
# seguridad.
class AuthService:
    def __init__(
        self,
        usuarios,
        hashear_contrasena,
        verificar_contrasena,
        enviar_correo,
        hash_ficticio: str,
    ):
        self.usuarios = usuarios
        self.hashear_contrasena = hashear_contrasena
        self.verificar_contrasena = verificar_contrasena
        self.enviar_correo = enviar_correo
        self._hash_ficticio = hash_ficticio

    def registrar(
        self,
        nombre_titular: str,
        correo: str,
        presupuesto_mensual: float,
        contrasena: str,
    ) -> dict:
        cuenta = Cuenta(
            id=0,
            nombre_titular=nombre_titular,
            correo=correo.strip().lower(),
            presupuesto_mensual=presupuesto_mensual,
            fecha_creacion=datetime.now(),
        )
        usuario_id, cuenta_id = self.usuarios.crear_con_cuenta(
            cuenta, self.hashear_contrasena(contrasena)
        )
        return {"usuario_id": usuario_id, "cuenta_id": cuenta_id, "correo": cuenta.correo}

    def iniciar_sesion(self, correo: str, contrasena: str) -> dict:
        ahora = datetime.now(timezone.utc)
        resultado = self.usuarios.buscar_por_correo(correo)
        if resultado is None:
            # Verificar un hash ficticio mantiene un coste parecido para correos inexistentes.
            self.verificar_contrasena(contrasena, self._hash_ficticio)
            raise UnauthorizedError(_MENSAJE_CREDENCIALES)

        usuario, cuenta = resultado
        bloqueado_hasta = usuario.bloqueado_hasta
        if bloqueado_hasta is not None:
            if bloqueado_hasta.tzinfo is None:
                bloqueado_hasta = bloqueado_hasta.replace(tzinfo=timezone.utc)
            if bloqueado_hasta > ahora:
                raise UnauthorizedError(_MENSAJE_CREDENCIALES)

        if not usuario.activo:
            raise UnauthorizedError(_MENSAJE_CREDENCIALES)
        if not self.verificar_contrasena(contrasena, usuario.password_hash):
            self.usuarios.registrar_fallo_login(
                usuario, LOGIN_MAX_INTENTOS, LOGIN_BLOQUEO_MINUTOS, ahora
            )
            raise UnauthorizedError(_MENSAJE_CREDENCIALES)

        self.usuarios.limpiar_fallos_login(usuario)
        # El login devuelve un JWT de acceso y genera un valor aleatorio para renovar la sesión.
        refresh, expira = self._nuevo_refresh()
        self.usuarios.crear_sesion_refresh(usuario.id, hash_token(refresh), expira)
        return {
            "access_token": crear_access_token(usuario.id, usuario.token_version),
            "expires_in": ACCESS_TOKEN_MINUTOS * 60,
            "usuario": self._a_respuesta_usuario(usuario, cuenta),
            "refresh_token": refresh,
            "refresh_max_age": REFRESH_TOKEN_DIAS * 24 * 60 * 60,
        }

    def renovar(self, refresh_token: str) -> dict:
        # Acá llega el refresh de la cookie. Buscamos su hash y cambiamos el valor anterior por uno
        # nuevo.
        # => Si la sesión sigue vigente y el usuario está activo, se firma otro access JWT.
        nuevo_refresh, expira = self._nuevo_refresh()
        estado, usuario_id = self.usuarios.rotar_sesion_refresh(
            hash_token(refresh_token), hash_token(nuevo_refresh), expira, datetime.now(timezone.utc)
        )
        if estado != "ok" or usuario_id is None:
            raise UnauthorizedError("La sesión no es válida. Inicia sesión nuevamente.")

        resultado = self.usuarios.obtener_por_id(usuario_id)
        if resultado is None or not resultado[0].activo:
            self.usuarios.revocar_refresh(hash_token(nuevo_refresh), datetime.now(timezone.utc))
            raise UnauthorizedError("La sesión no es válida. Inicia sesión nuevamente.")
        usuario, cuenta = resultado
        return {
            "access_token": crear_access_token(usuario.id, usuario.token_version),
            "expires_in": ACCESS_TOKEN_MINUTOS * 60,
            "usuario": self._a_respuesta_usuario(usuario, cuenta),
            "refresh_token": nuevo_refresh,
            "refresh_max_age": REFRESH_TOKEN_DIAS * 24 * 60 * 60,
        }

    def cerrar_sesion(self, refresh_token: str | None) -> None:
        if refresh_token:
            self.usuarios.revocar_refresh(hash_token(refresh_token), datetime.now(timezone.utc))

    def solicitar_recuperacion(self, correo: str) -> None:
        # Antes de enviar un correo, revisamos el límite de solicitudes y guardamos el permiso de
        # recuperación.
        # => El router devuelve el mismo mensaje aunque no haya una cuenta activa para ese correo.
        ahora = datetime.now(timezone.utc)
        correo_normalizado = correo.strip().lower()
        if not self.usuarios.limitar_solicitud_recuperacion(
            hash_identifier(correo_normalizado), ahora
        ):
            return
        resultado = self.usuarios.buscar_por_correo(correo_normalizado)
        if resultado is None or not resultado[0].activo:
            return

        usuario, cuenta = resultado
        token, jti, expira = crear_token_recuperacion(usuario.id, RECUPERACION_TOKEN_MINUTOS)
        if not self.usuarios.guardar_recuperacion(usuario.id, hash_token(jti), expira):
            return
        try:
            self.enviar_correo(cuenta.correo, token)
        except Exception:
            # No se registra el token ni se revela si el correo existe.
            _logger.exception("No fue posible entregar un correo de recuperación")

    def restablecer_contrasena(self, token: str, nueva_contrasena: str) -> None:
        # Acá verificamos el JWT del enlace y usamos su jti para buscar el permiso en la base.
        # => El repositorio consume el permiso al guardar el nuevo hash de contraseña.
        try:
            datos = leer_token_recuperacion(token)
            usuario_id = int(datos["sub"])
        except (jwt.InvalidTokenError, ValueError, TypeError) as exc:
            raise UnauthorizedError("El enlace de recuperación no es válido o venció") from exc

        guardado = self.usuarios.consumir_recuperacion(
            usuario_id,
            hash_token(datos["jti"]),
            self.hashear_contrasena(nueva_contrasena),
            datetime.now(timezone.utc),
        )
        if not guardado:
            raise UnauthorizedError("El enlace de recuperación no es válido o ya fue usado")

    @staticmethod
    def _nuevo_refresh() -> tuple[str, datetime]:
        return (
            secrets.token_urlsafe(48),
            datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_DIAS),
        )

    @staticmethod
    def _a_respuesta_usuario(usuario, cuenta) -> dict:
        return {
            "usuario_id": usuario.id,
            "cuenta_id": cuenta.id,
            "correo": cuenta.correo,
            "nombre_titular": cuenta.nombre_titular,
            "rol": usuario.rol,
        }


# ----------------------------------------
# ANOTACIONES | para Cata
# ----------------------------------------
# Acá se decide qué pasa en cada flujo de /auth.
# => Registro crea la cuenta y su acceso. Login revisa la contraseña y entrega un access JWT y un
# refresh.
# => Refresh cambia el token de renovación. Recuperación valida el enlace, cambia la contraseña e
# invalida sesiones anteriores.
