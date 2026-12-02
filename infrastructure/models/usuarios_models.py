from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from infrastructure.database import Base


# Guarda el acceso de una cuenta: credencial con hash, rol y estado de autenticación.
class UsuarioModel(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    cuenta_id: Mapped[int] = mapped_column(
        ForeignKey("cuentas.id"),
        unique=True,
        nullable=False,
    )
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    rol: Mapped[str] = mapped_column(String(20), nullable=False, default="cliente")
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    intentos_fallidos: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    bloqueado_hasta: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # El valor cambia al restablecer la contraseña para invalidar los access JWT previos.
    token_version: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


# ----------------------------------------
# ANOTACIONES | para Cata
# ----------------------------------------
# El usuario tiene una cuenta asociada en la que vive el perfil.
# => usuarios guarda el hash de contraseña, el rol, el bloqueo y token_version.
# => Al usar /auth/me, la API consulta el perfil y el rol actual. Al restablecer la contraseña
# aumenta la versión.
