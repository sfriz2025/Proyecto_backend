"""Agrega permisos, sesiones refresh y recuperación de contraseña."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "74bd9c01a5ef"
down_revision: Union[str, Sequence[str], None] = "1df62baa09c6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# Crea las tablas de renovación, recuperación y límites, y amplía el estado de los usuarios.
def upgrade() -> None:
    op.add_column(
        "usuarios",
        sa.Column("rol", sa.String(length=20), nullable=False, server_default="cliente"),
    )
    op.add_column(
        "usuarios",
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.add_column(
        "usuarios",
        sa.Column("intentos_fallidos", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column(
        "usuarios",
        sa.Column("bloqueado_hasta", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "usuarios",
        sa.Column("token_version", sa.Integer(), nullable=False, server_default="0"),
    )
    op.create_table(
        "sesiones_refresh",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("familia_id", sa.String(length=36), nullable=False),
        sa.Column("usuario_id", sa.Integer(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("creada_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expira_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revocada_en", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["usuario_id"], ["usuarios.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("token_hash"),
    )
    op.create_index("ix_sesiones_refresh_familia_id", "sesiones_refresh", ["familia_id"])
    op.create_index("ix_sesiones_refresh_usuario_id", "sesiones_refresh", ["usuario_id"])
    op.create_table(
        "recuperaciones_contrasena",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("usuario_id", sa.Integer(), nullable=False),
        sa.Column("jti_hash", sa.String(length=64), nullable=False),
        sa.Column("solicitada_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expira_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consumida_en", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["usuario_id"], ["usuarios.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("jti_hash"),
    )
    op.create_index(
        "ix_recuperaciones_contrasena_usuario_id",
        "recuperaciones_contrasena",
        ["usuario_id"],
    )
    op.create_table(
        "limites_recuperacion",
        sa.Column("correo_hash", sa.String(length=64), nullable=False),
        sa.Column("solicitada_en", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("correo_hash"),
    )


def downgrade() -> None:
    op.drop_table("limites_recuperacion")
    op.drop_index(
        "ix_recuperaciones_contrasena_usuario_id", table_name="recuperaciones_contrasena"
    )
    op.drop_table("recuperaciones_contrasena")
    op.drop_index("ix_sesiones_refresh_usuario_id", table_name="sesiones_refresh")
    op.drop_index("ix_sesiones_refresh_familia_id", table_name="sesiones_refresh")
    op.drop_table("sesiones_refresh")
    op.drop_column("usuarios", "token_version")
    op.drop_column("usuarios", "bloqueado_hasta")
    op.drop_column("usuarios", "intentos_fallidos")
    op.drop_column("usuarios", "activo")
    op.drop_column("usuarios", "rol")

# ----------------------------------------
# ANOTACIONES | para Cata
# ----------------------------------------
# Esta migración amplía los datos de autenticación.
# => Agrega el estado de bloqueo y la versión del token, junto con tablas de refresh, recuperación y límites.
