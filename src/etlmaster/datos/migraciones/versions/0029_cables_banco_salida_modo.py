"""Cables del banco R como en Trabajo: salida y modo.

Al conectar una pieza a otra se elige salida correcta (las filas
que pasan) o incorrecta (las que la pieza dejó fuera, con su
motivo), y a dos destinos se elige duplicar (copiar, por defecto:
todas las filas a cada destino) o repartir (cada fila a un solo
destino, por turnos). Los cables que ya existían son correcta y
copiar, como hasta ahora.

Revision ID: 0029
Revises: 0028
"""

import sqlalchemy as sa
from alembic import op

revision = "0029"
down_revision = "0028"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Añade analisis_conexiones.salida y .modo si aún no están."""
    conexion = op.get_bind()
    inspector = sa.inspect(conexion)
    if "analisis_conexiones" not in inspector.get_table_names():
        return
    existentes = {c["name"] for c in inspector.get_columns("analisis_conexiones")}
    if "salida" not in existentes:
        op.add_column(
            "analisis_conexiones",
            sa.Column("salida", sa.String(), nullable=False,
                      server_default="correcta"))
    if "modo" not in existentes:
        op.add_column(
            "analisis_conexiones",
            sa.Column("modo", sa.String(), nullable=False,
                      server_default="copiar"))


def downgrade() -> None:
    """Quita salida y modo; todo vuelve a correcta y copiar."""
    conexion = op.get_bind()
    inspector = sa.inspect(conexion)
    if "analisis_conexiones" not in inspector.get_table_names():
        return
    existentes = {c["name"] for c in inspector.get_columns("analisis_conexiones")}
    for columna in ("modo", "salida"):
        if columna in existentes:
            with op.batch_alter_table("analisis_conexiones") as lote:
                lote.drop_column(columna)
