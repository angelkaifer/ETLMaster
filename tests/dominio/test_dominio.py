"""Pruebas del dominio: tipos y entidades."""

import pytest

from etlmaster.dominio.dominio import Informe, Nodo, Proyecto
from etlmaster.dominio.tipos import (
    Columna,
    Tabla,
    aviso_tipos,
    clasificar_valor,
    convertir,
    detectar_tipos,
    encaja,
    es_vacio,
)
from fabricas import (
    AHORA,
    hacer_tabla,
    leer_ejemplo_csv,
    leer_ejemplo_json,
)

# --- Clasificación, encaje y conversión ---


@pytest.mark.parametrize(
    ("valor", "tipo"),
    [
        (True, "si_no"),
        ("sí", "si_no"),
        ("No", "si_no"),
        ("true", "si_no"),
        (1, "entero"),  # 1 y 0 nunca son si_no
        (0, "entero"),
        ("-42", "entero"),
        (85, "entero"),
        (45.99, "numero"),
        ("45,99", "numero"),
        ("1.250,50", "numero"),
        ("120.50", "numero"),
        ("2026-01-05", "fecha"),
        ("05/02/2026", "fecha"),
        ("32/13/2026", "texto"),  # fecha imposible
        ("2026-02-30", "texto"),
        ("2026-01-05T10:30:00", "fecha_hora"),
        ("2026-01-05 10:30", "fecha_hora"),
        ("10:30", "hora"),
        ("10:30:15", "hora"),
        ("25:00", "duracion"),
        ("lucia@example.com", "email"),
        ("JUAN@EJEMPLO.COM", "email"),
        ("juan@email", "texto"),  # sin dominio completo no es correo
        ("no-es-un-email", "texto"),
        ("https://example.com/datos", "url"),
        ("http://localhost:8103/", "url"),
        ("654 987 321", "texto"),  # teléfono con espacios
        ("NO ES UN NÚMERO", "texto"),
        ("web", "texto"),
    ],
)
def test_clasificar_valor(valor, tipo):
    assert clasificar_valor(valor) == tipo


def test_encaja_vacio_y_texto_siempre():
    assert encaja(None, "numero")
    assert encaja("", "fecha")
    assert encaja("  ", "email")
    assert encaja("lo que sea", "texto")
    assert encaja(85, "texto")


def test_encaja_entero_en_numero_pero_no_al_reves():
    assert encaja("85", "numero")
    assert encaja(85, "numero")
    assert not encaja("45,99", "entero")
    assert not encaja(45.99, "entero")
    assert not encaja("juan@email", "email")


def test_es_vacio():
    assert es_vacio(None)
    assert es_vacio("")
    assert es_vacio("   ")
    assert not es_vacio(0)
    assert not es_vacio(False)
    assert not es_vacio("0")


@pytest.mark.parametrize(
    ("valor", "tipo", "esperado"),
    [
        ("45,99", "numero", 45.99),
        ("1.250,50", "numero", 1250.50),
        ("85", "numero", 85),
        ("85", "entero", 85),
        (85.0, "entero", 85),
        ("05/02/2026", "fecha", "2026-02-05"),
        ("2026-01-05", "fecha", "2026-01-05"),
        ("2026-01-05T10:30:00", "fecha", "2026-01-05"),
        ("sí", "si_no", True),
        ("no", "si_no", False),
        (1, "si_no", True),
        ("  lucia@example.com ", "email", "lucia@example.com"),
        (" Lucía ", "texto", " Lucía "),  # a texto, tal cual sin recortar
        (85, "texto", "85"),
        (True, "texto", "sí"),
        (None, "numero", None),
        ("", "fecha", None),
    ],
)
def test_convertir(valor, tipo, esperado):
    assert convertir(valor, tipo) == esperado


@pytest.mark.parametrize(
    ("valor", "tipo"),
    [
        ("NO ES UN NÚMERO", "numero"),
        ("45,99", "entero"),
        ("32/13/2026", "fecha"),
        ("juan@email", "email"),
        ("quizás", "si_no"),
        (True, "numero"),
    ],
)
def test_convertir_imposible_explica(valor, tipo):
    with pytest.raises(ValueError, match="no"):
        convertir(valor, tipo)


# --- Detección y aviso con los ejemplos reales ---


def test_ventas_sucias_aviso_total_3():
    """El aviso cuenta solo los valores claramente malos.

    Cuentan: «no-es-un-email» (email), «32/13/2026» (fecha_compra) y
    «NO ES UN NÚMERO» (importe). No cuentan: «45,99» es numero válido,
    «05/02/2026» es fecha válida, «JUAN@EJEMPLO.COM» es email válido y la
    columna telefono se detecta como texto (mayoría de teléfonos de 9
    cifras), así que «654 987 321» y «abc» no cuentan como errores de un
    entero: un teléfono no es una cantidad.
    """
    columnas, filas = leer_ejemplo_csv("ventas_sucias.csv")
    tipos = {c.nombre: c.tipo for c in detectar_tipos(columnas, filas)}
    assert tipos == {
        "cliente": "texto",
        "email": "email",
        "telefono": "texto",
        "fecha_compra": "fecha",
        "importe": "numero",
        "canal": "texto",
        "notas": "texto",
    }
    aviso = aviso_tipos(columnas, filas)
    assert aviso["total"] == 3
    assert aviso["detalle"] == [
        {"columna": "email", "valor": "no-es-un-email"},
        {"columna": "fecha_compra", "valor": "32/13/2026"},
        {"columna": "importe", "valor": "NO ES UN NÚMERO"},
    ]


def test_clientes_aviso_solo_email_roto():
    columnas, filas = leer_ejemplo_csv("clientes.csv")
    tipos = {c.nombre: c.tipo for c in detectar_tipos(columnas, filas)}
    assert tipos["email"] == "email"
    assert tipos["telefono"] == "texto"
    assert tipos["fecha_alta"] == "fecha"
    assert tipos["dni"] == "texto"
    assert aviso_tipos(columnas, filas)["total"] == 1


def test_ventas_grandes_sin_aviso():
    columnas, filas = leer_ejemplo_csv("ventas_grandes.csv")
    tipos = {c.nombre: c.tipo for c in detectar_tipos(columnas, filas)}
    assert tipos["unidades"] == "entero"
    assert tipos["importe"] == "numero"
    assert tipos["fecha"] == "fecha"
    assert aviso_tipos(columnas, filas)["total"] == 0


def test_pedidos_json_importe_numero_mezclando_texto_y_entero():
    columnas, filas = leer_ejemplo_json("pedidos.json")
    tipos = {c.nombre: c.tipo for c in detectar_tipos(columnas, filas)}
    assert tipos["cliente_email"] == "email"
    assert tipos["importe"] == "numero"  # «120.50» y 85 se funden en numero
    assert aviso_tipos(columnas, filas)["total"] == 0


def test_detectar_sin_mayoria_clara_es_texto():
    columnas = ["mezcla"]
    filas = [{"mezcla": "2026-01-05"}, {"mezcla": "web"}, {"mezcla": "tienda"}]
    assert detectar_tipos(columnas, filas) == [Columna("mezcla", "texto")]


def test_detectar_codigos_con_ceros_es_texto():
    columnas = ["codigo"]
    filas = [{"codigo": "001"}, {"codigo": "002"}, {"codigo": "010"}]
    assert detectar_tipos(columnas, filas)[0].tipo == "texto"


# --- Tabla y entidades ---


def test_tabla_rellena_faltantes_y_no_expone_mutables():
    tabla = hacer_tabla([("nombre", "texto"), ("edad", "entero")], [{"nombre": "Lucía"}])
    assert tabla.filas == ({"nombre": "Lucía", "edad": None},)
    tabla.filas[0]["nombre"] = "Otra"
    assert tabla.filas[0]["nombre"] == "Lucía"
    assert tabla.nombres() == ["nombre", "edad"]
    assert tabla.columna("edad") == Columna("edad", "entero")
    assert tabla.columna("no") is None


def test_tabla_columnas_repetidas():
    with pytest.raises(ValueError, match="repetido"):
        Tabla((Columna("a", "texto"), Columna("a", "entero")), ())


def test_columna_tipo_cerrado():
    with pytest.raises(ValueError, match="tipo de columna"):
        Columna("importe", "dinero")


def test_entidades_validan():
    with pytest.raises(ValueError, match="nombre del proyecto"):
        Proyecto("p1", "  ", AHORA)
    with pytest.raises(ValueError, match="zona horaria"):
        Proyecto("p1", "Ventas", AHORA.replace(tzinfo=None))
    with pytest.raises(ValueError, match="tipo de nodo"):
        Nodo("n1", "p1", "magia", None, None, "Nodo", {}, 0, 0)
    with pytest.raises(ValueError, match="campo que quieres medir"):
        Informe("i1", "p1", "s1", "Informe", ("canal",), "sumar", None, AHORA)


def test_nodo_parametros_copia():
    nodo = Nodo("n1", "p1", "accion", "ordenar", None, "Ordenar", {"a": 1}, 0, 0)
    nodo.parametros["a"] = 2
    assert nodo.parametros == {"a": 1}


# --- Catálogo ---


