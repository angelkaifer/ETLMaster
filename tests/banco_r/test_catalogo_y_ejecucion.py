"""Catálogo del banco R, código R generado y ejecución de piezas."""

import shutil

import pytest

from etlmaster.banco_r.banco import (
    CATALOGO_PIEZAS,
    buscar_piezas_banco,
    codigo_r_generado,
    ejecutar_pieza,
    pieza_catalogo,
)
from etlmaster.banco_r.piezas import (
    CATALOGO_ESTADISTICO,
    COMODINES_ESTADISTICOS,
    VARIANTES_ESTADISTICAS,
    codigo_r_estadistico,
    ejecutar_estadistica,
)
from etlmaster.banco_r.r_externo import MotorRscript
from etlmaster.buscador.fichas import destino_de_base
from etlmaster.dominio.piezas_banco import CableBanco, PiezaBanco
from fabricas import hacer_tabla

FILAS = [
    {"grupo": grupo, "importe": str(valor)}
    for grupo, valores in [("A", [10, 12, 11, 13]), ("B", [20, 22, 21, 19])]
    for valor in valores
]


def _tabla():
    return hacer_tabla([("grupo", "texto"), ("importe", "numero")], FILAS)


def test_catalogo_sesenta_y_nueve_piezas_por_familias():
    assert len(CATALOGO_PIEZAS) == 69
    familias = [pieza["familia"] for pieza in CATALOGO_PIEZAS]
    assert familias[0] == "Entrada de la mesa"
    assert familias[-1] == "Avanzado"
    for familia in (
        "Resumir",
        "Detectar",
        "Relacionar",
        "Prever",
        "Comparar",
        "Segmentar",
        "Texto y fechas",
        "Gráficos y texto",
        "Salida",
    ):
        assert familia in familias
    ids = [pieza["id"] for pieza in CATALOGO_PIEZAS]
    assert len(set(ids)) == 69
    assert "filtrar" not in ids


def test_piezas_estadisticas_variantes_y_comodines():
    assert len(CATALOGO_ESTADISTICO) == 13
    assert len(VARIANTES_ESTADISTICAS) == 18
    assert len(COMODINES_ESTADISTICOS) == 3
    assert pieza_catalogo("variante_anova")["familia"] == "Comparar"
    assert pieza_catalogo("no-existe") is None


def test_buscar_piezas_por_palabra_tecnica():
    assert [p["id"] for p in buscar_piezas_banco("cuartiles")] == ["descriptivos"]


def test_destino_de_plantilla_base():
    destinos = destino_de_base("gen-juntar-dos-archivos")
    assert destinos[0]["pieza_id"] == "unir_tablas"
    assert destinos[0]["banco"] == "trabajo"
    assert destino_de_base("no-existe") == []


def test_ejecutar_descriptivos_y_su_codigo_r():
    resultado_previo = {
        "tabla": {
            "columnas": [
                {"nombre": "grupo", "tipo": "texto"},
                {"nombre": "importe", "tipo": "numero"},
            ],
            "filas": FILAS,
        }
    }
    entradas = [
        {
            "cable": CableBanco("c1", "proyecto", "elegir", "p1"),
            "resultado": resultado_previo,
        }
    ]
    pieza = PiezaBanco(
        "p1", "proyecto", "descriptivos", "Resumir", {"columna_valor": "importe"}
    )
    resultado = ejecutar_pieza(pieza, entradas, {})
    assert resultado["resumen"] == "resumen de importe · 8 filas usadas"
    codigo = codigo_r_generado(pieza)
    assert codigo.startswith("# ETLMaster · banco de construcción · código generado v3")
    assert "importe" in codigo


def test_codigo_r_estadistico_sin_parametros_es_plantilla():
    codigo = codigo_r_estadistico("pca")
    assert "Resumir muchas columnas" in codigo
    assert codigo_r_estadistico("anova") == codigo_r_estadistico("variante_anova")


@pytest.mark.skipif(shutil.which("Rscript") is None, reason="sin Rscript en el equipo")
def test_ejecutar_anova_con_r_real():
    resultado = ejecutar_estadistica(
        _tabla(),
        "variante_anova",
        {"columna_valor": "importe", "columna_grupo": "grupo"},
        MotorRscript(),
    )
    assert resultado["estado"] == "al_dia"
    assert "8 filas usadas" in resultado["resumen"]
