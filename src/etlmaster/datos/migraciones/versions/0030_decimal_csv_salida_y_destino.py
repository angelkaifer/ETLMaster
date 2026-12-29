"""Decimal del CSV recordado por salida y por destino en carpeta.

Al exportar una tabla a CSV se elige decimales con coma (columnas
con punto y coma, como Excel en español) o con punto (columnas
con coma, para programas que esperan punto). La elección se
recuerda en la salida y en el destino programado; lo guardado
antes se lee con coma, como hasta ahora.

Revision ID: 0030
Revises: 0029
"""

import sqlalchemy as sa
from alembic import op

revision = "0030"
down_revision = "0029"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Añade decimal_csv y destino_decimal_csv si aún no están."""
    conexion = op.get_bind()
    inspector = sa.inspect(conexion)
    tablas = inspector.get_table_names()
    if "salidas" in tablas:
        existentes = {c["name"] for c in inspector.get_columns("salidas")}
        if "decimal_csv" not in existentes:
            op.add_column(
                "salidas",
                sa.Column("decimal_csv", sa.String(), nullable=False,
                          server_default="coma"))
    if "programaciones" in tablas:
        existentes = {
            c["name"] for c in inspector.get_columns("programaciones")}
        if "destino_decimal_csv" not in existentes:
            op.add_column(
                "programaciones",
                sa.Column("destino_decimal_csv", sa.String(),
                          nullable=True))


def downgrade() -> None:
    """Quita las dos columnas; todo vuelve a decimales con coma."""
    conexion = op.get_bind()
    inspector = sa.inspect(conexion)
    tablas = inspector.get_table_names()
    for tabla, columna in (
            ("programaciones", "destino_decimal_csv"),
            ("salidas", "decimal_csv")):
        if tabla not in tablas:
            continue
        existentes = {c["name"] for c in inspector.get_columns(tabla)}
        if columna in existentes:
            with op.batch_alter_table(tabla) as lote:
                lote.drop_column(columna)
