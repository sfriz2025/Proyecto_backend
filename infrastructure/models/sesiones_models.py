from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from infrastructure.database import Base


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


class LimiteRecuperacionModel(Base):
    __tablename__ = "limites_recuperacion"

    correo_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    solicitada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
