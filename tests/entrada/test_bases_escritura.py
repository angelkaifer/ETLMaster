"""Pruebas de escritura en base de datos sobre SQLite temporal."""

from etlmaster.entrada.bases_datos import escribir_tabla_bd, leer_tabla_bd

COLUMNAS = [
    {"nombre": "nombre", "tipo": "texto"},
    {"nombre": "email", "tipo": "email"},
    {"nombre": "importe", "tipo": "numero"},
]


def test_escribir_y_leer_tabla_sqlite(tmp_path) -> None:
    """Escribir crea la tabla, inserta y actualiza por clave."""
    destino = {"tipo": "sqlite", "base_datos": str(tmp_path / "destino.db")}
    filas = [
        {"nombre": "Ana Ruiz", "email": "ana@example.com", "importe": "120.50"},
        {"nombre": "Bruno Gil", "email": "bruno@example.com", "importe": "60.00"},
    ]
    resultado = escribir_tabla_bd(destino, "clientes", COLUMNAS, filas, "insertar", [])
    assert resultado == {"insertadas": 2, "actualizadas": 0}

    cambios = [
        {"nombre": "Ana Ruiz", "email": "ana@example.com", "importe": "99.50"},
        {"nombre": "Lucía Paz", "email": "lucia@example.com", "importe": "75.00"},
    ]
    resultado = escribir_tabla_bd(
        destino, "clientes", COLUMNAS, cambios, "actualizar", ["email"]
    )
    assert resultado == {"insertadas": 1, "actualizadas": 1}

    columnas, leidas = leer_tabla_bd(
        "sqlite", None, None, str(tmp_path / "destino.db"), None, None, "clientes"
    )
    assert columnas == ["nombre", "email", "importe"]
    assert len(leidas) == 3
