from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from core.errors import ConflictError
from domain.cuentas_domain import Cuenta
from infrastructure.mappers.cuenta_mapper import cuenta_a_modelo
from infrastructure.models import (
    CuentaModel,
    LimiteRecuperacionModel,
    RecuperacionContrasenaModel,
    RefreshSessionModel,
    UsuarioModel,
)


class UsuarioSQLRepository:
    def __init__(self, db: Session):
        self.db = db

    # Registro guarda perfil y credencial en una transacción para que se creen juntos.
    def crear_con_cuenta(self, cuenta: Cuenta, password_hash: str) -> tuple[int, int]:
        try:
            with self.db.begin():
                cuenta_modelo = cuenta_a_modelo(cuenta)
                self.db.add(cuenta_modelo)
                self.db.flush()
                usuario = UsuarioModel(
                    cuenta_id=cuenta_modelo.id,
                    password_hash=password_hash,
                    rol="cliente",
                    activo=True,
                )
                self.db.add(usuario)
                self.db.flush()
                usuario_id, cuenta_id = usuario.id, cuenta_modelo.id
        except Exception as exc:
            self.db.rollback()
            if "unique" in str(exc).lower() or "duplicate" in str(exc).lower():
                raise ConflictError("Ya existe una cuenta con ese correo") from exc
            raise
        return usuario_id, cuenta_id

    def buscar_por_correo(self, correo: str) -> tuple[UsuarioModel, CuentaModel] | None:
        stmt = (
            select(UsuarioModel, CuentaModel)
            .join(CuentaModel, UsuarioModel.cuenta_id == CuentaModel.id)
            .where(func.lower(CuentaModel.correo) == correo.strip().lower())
        )
        fila = self.db.execute(stmt).first()
        return (fila[0], fila[1]) if fila else None

    def obtener_por_id(self, usuario_id: int) -> tuple[UsuarioModel, CuentaModel] | None:
        stmt = (
            select(UsuarioModel, CuentaModel)
            .join(CuentaModel, UsuarioModel.cuenta_id == CuentaModel.id)
            .where(UsuarioModel.id == usuario_id)
        )
        fila = self.db.execute(stmt).first()
        return (fila[0], fila[1]) if fila else None

    def registrar_fallo_login(
        self, usuario: UsuarioModel, max_intentos: int, bloqueo_minutos: int, ahora: datetime
    ) -> None:
        usuario.intentos_fallidos += 1
        if usuario.intentos_fallidos >= max_intentos:
            usuario.bloqueado_hasta = ahora + timedelta(minutes=bloqueo_minutos)
            usuario.intentos_fallidos = 0
        self._guardar()

    def limpiar_fallos_login(self, usuario: UsuarioModel) -> None:
        usuario.intentos_fallidos = 0
        usuario.bloqueado_hasta = None
        self._guardar()

    def crear_sesion_refresh(
        self, usuario_id: int, token_hash: str, expira_en: datetime, familia_id: str | None = None
    ) -> str:
        ahora = datetime.now(timezone.utc)
        familia = familia_id or str(uuid4())
        sesion = RefreshSessionModel(
            id=str(uuid4()),
            familia_id=familia,
            usuario_id=usuario_id,
            token_hash=token_hash,
            creada_en=ahora,
            expira_en=expira_en,
        )
        self.db.add(sesion)
        self._guardar()
        return familia

    # Refresh revoca el registro actual y guarda el nuevo hash en la misma familia.
    def rotar_sesion_refresh(
        self, token_hash: str, nuevo_hash: str, nueva_expiracion: datetime, ahora: datetime
    ) -> tuple[str, int | None]:
        sesion = self.db.scalar(
            select(RefreshSessionModel)
            .where(RefreshSessionModel.token_hash == token_hash)
            .with_for_update()
        )
        if sesion is None:
            self.db.rollback()
            return "invalida", None

        usuario_id = sesion.usuario_id
        familia_id = sesion.familia_id
        revocada = self._normalizar_fecha(sesion.revocada_en)
        expira = self._normalizar_fecha(sesion.expira_en)
        ahora_utc = self._normalizar_fecha(ahora)

        if revocada is not None:
            self.db.execute(
                update(RefreshSessionModel)
                .where(RefreshSessionModel.familia_id == familia_id)
                .values(revocada_en=ahora)
            )
            self._guardar()
            return "reutilizada", None
        if expira is None or expira <= ahora_utc:
            sesion.revocada_en = ahora
            self._guardar()
            return "expirada", None

        sesion.revocada_en = ahora
        self.db.add(
            RefreshSessionModel(
                id=str(uuid4()),
                familia_id=familia_id,
                usuario_id=usuario_id,
                token_hash=nuevo_hash,
                creada_en=ahora,
                expira_en=nueva_expiracion,
            )
        )
        self._guardar()
        return "ok", usuario_id

    def revocar_refresh(self, token_hash: str, ahora: datetime) -> bool:
        sesion = self.db.scalar(
            select(RefreshSessionModel)
            .where(RefreshSessionModel.token_hash == token_hash)
            .with_for_update()
        )
        if sesion is None or sesion.revocada_en is not None:
            self.db.rollback()
            return False
        sesion.revocada_en = ahora
        self._guardar()
        return True

    def guardar_recuperacion(
        self, usuario_id: int, jti_hash: str, expira_en: datetime
    ) -> bool:
        ahora = datetime.now(timezone.utc)
        limite = ahora - timedelta(minutes=1)
        reciente = self.db.scalar(
            select(RecuperacionContrasenaModel.id)
            .where(
                RecuperacionContrasenaModel.usuario_id == usuario_id,
                RecuperacionContrasenaModel.solicitada_en >= limite,
            )
            .limit(1)
        )
        if reciente is not None:
            self.db.rollback()
            return False
        self.db.execute(
            update(RecuperacionContrasenaModel)
            .where(
                RecuperacionContrasenaModel.usuario_id == usuario_id,
                RecuperacionContrasenaModel.consumida_en.is_(None),
            )
            .values(consumida_en=ahora)
        )
        self.db.add(
            RecuperacionContrasenaModel(
                id=str(uuid4()),
                usuario_id=usuario_id,
                jti_hash=jti_hash,
                solicitada_en=ahora,
                expira_en=expira_en,
            )
        )
        self._guardar()
        return True

    def limitar_solicitud_recuperacion(self, correo_hash: str, ahora: datetime) -> bool:
        limite = ahora - timedelta(minutes=1)
        fila = self.db.scalar(
            select(LimiteRecuperacionModel)
            .where(LimiteRecuperacionModel.correo_hash == correo_hash)
            .with_for_update()
        )
        if fila is not None:
            solicitada = self._normalizar_fecha(fila.solicitada_en)
            if solicitada >= self._normalizar_fecha(limite):
                self.db.rollback()
                return False
            fila.solicitada_en = ahora
        else:
            self.db.add(
                LimiteRecuperacionModel(correo_hash=correo_hash, solicitada_en=ahora)
            )
        self._guardar()
        return True

    # Restablecer consume el permiso, cambia el hash e invalida sesiones en la misma operación.
    def consumir_recuperacion(
        self, usuario_id: int, jti_hash: str, nuevo_hash: str, ahora: datetime
    ) -> bool:
        permiso = self.db.scalar(
            select(RecuperacionContrasenaModel)
            .where(
                RecuperacionContrasenaModel.usuario_id == usuario_id,
                RecuperacionContrasenaModel.jti_hash == jti_hash,
                RecuperacionContrasenaModel.consumida_en.is_(None),
            )
            .with_for_update()
        )
        if permiso is None or self._normalizar_fecha(permiso.expira_en) <= self._normalizar_fecha(ahora):
            self.db.rollback()
            return False

        usuario = self.db.get(UsuarioModel, usuario_id)
        if usuario is None or not usuario.activo:
            self.db.rollback()
            return False

        permiso.consumida_en = ahora
        usuario.password_hash = nuevo_hash
        usuario.token_version += 1
        usuario.intentos_fallidos = 0
        usuario.bloqueado_hasta = None
        self.db.execute(
            update(RefreshSessionModel)
            .where(
                RefreshSessionModel.usuario_id == usuario_id,
                RefreshSessionModel.revocada_en.is_(None),
            )
            .values(revocada_en=ahora)
        )
        self.db.execute(
            update(RecuperacionContrasenaModel)
            .where(
                RecuperacionContrasenaModel.usuario_id == usuario_id,
                RecuperacionContrasenaModel.consumida_en.is_(None),
            )
            .values(consumida_en=ahora)
        )
        self._guardar()
        return True

    @staticmethod
    def _normalizar_fecha(valor: datetime | None) -> datetime | None:
        if valor is None:
            return None
        if valor.tzinfo is None:
            return valor.replace(tzinfo=timezone.utc)
        return valor.astimezone(timezone.utc)

    def _guardar(self) -> None:
        try:
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

# ----------------------------------------
# ANOTACIONES | para Cata
# ----------------------------------------
# Acá se guarda la parte de autenticación que debe persistir en la base.
# => Registro guarda cuenta y usuario juntos. Refresh registra el nuevo hash y revoca el anterior.
# => Restablecer consume el permiso, guarda la nueva contraseña como hash e invalida las credenciales previas.
