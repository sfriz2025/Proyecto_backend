from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from infrastructure.database import Base


# Guarda el hash del refresh y agrupa sus rotaciones bajo el mismo familia_id.
class RefreshSessionModel(Base):
    __tablename__ = "sesiones_refresh"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    familia_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"), index=True, nullable=False
    )
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    creada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expira_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revocada_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


# Registra el identificador del JWT de recuperación como hash y permite marcarlo como usado.
class RecuperacionContrasenaModel(Base):
    __tablename__ = "recuperaciones_contrasena"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"), index=True, nullable=False
    )
    jti_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    solicitada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expira_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    consumida_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


# Guarda la última solicitud de recuperación por hash del correo, incluso si no hay usuario.
class LimiteRecuperacionModel(Base):
    __tablename__ = "limites_recuperacion"

    correo_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    solicitada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


# ----------------------------------------
# ANOTACIONES | para Cata
# ----------------------------------------
# Estas tres tablas ayudan a llevar el control de renovación y recuperación.
# => sesiones_refresh guarda hashes y familias de renovación.
# => recuperaciones_contrasena registra si el enlace ya se usó. limites_recuperacion guarda cuándo
# se pidió por última vez.
