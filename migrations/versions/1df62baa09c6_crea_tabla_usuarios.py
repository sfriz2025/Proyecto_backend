"""crea tabla usuarios

Revision ID: 1df62baa09c6
Revises: 2c2305ac5b33
Create Date: 2026-11-25 10:24:10.650132

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '1df62baa09c6'
down_revision: Union[str, Sequence[str], None] = '2c2305ac5b33'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# Vincula la credencial de autenticación con el perfil en cuentas.
def upgrade() -> None:
    op.create_table(
        "usuarios",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("cuenta_id", sa.Integer(), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.ForeignKeyConstraint(["cuenta_id"], ["cuentas.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("cuenta_id", name="uq_usuarios_cuenta_id"),
    )


def downgrade() -> None:
    op.drop_table("usuarios")

# ----------------------------------------
# ANOTACIONES | para Cata
# ----------------------------------------
# Esta migración crea usuarios y los vincula con cuentas.
# => Así /auth puede manejar la credencial y el rol de un perfil existente.
