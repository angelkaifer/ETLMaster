"""Modo de conexión: copiar o repartir.

Al conectar un nodo a dos destinos se elige duplicar (copiar,
por defecto: todas las filas a cada destino) o repartir (cada
fila a un solo destino, por turnos). Las conexiones que ya
existían copian, como hasta ahora.

Revision ID: 0028
Revises: 0027
"""

import sqlalchemy as sa
from alembic import op

revision = "0028"
down_revision = "0027"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Añade conexiones.modo si aún no está."""
    conexion = op.get_bind()
    inspector = sa.inspect(conexion)
    if "conexiones" not in inspector.get_table_names():
        return
    existentes = {c["name"] for c in inspector.get_columns("conexiones")}
    if "modo" not in existentes:
        op.add_column(
            "conexiones",
            sa.Column("modo", sa.String(), nullable=False,
                      server_default="copiar"))


def downgrade() -> None:
    """Quita conexiones.modo; todo vuelve a copiar."""
    conexion = op.get_bind()
    inspector = sa.inspect(conexion)
    if "conexiones" not in inspector.get_table_names():
        return
    existentes = {c["name"] for c in inspector.get_columns("conexiones")}
    if "modo" in existentes:
        with op.batch_alter_table("conexiones") as lote:
            lote.drop_column("modo")
