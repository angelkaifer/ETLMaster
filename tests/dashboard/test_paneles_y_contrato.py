"""Paneles guardados y contrato productor-lienzo del Dashboard."""

import pytest

from etlmaster.dashboard import contrato, paneles


def test_plantilla_y_defecto_validan_sin_solapes():
    definicion = paneles.definicion_desde_plantilla("resumen")
    assert definicion["modo_vista"] == "panel"
    assert definicion["piezas"]
    assert paneles.validar_definicion(definicion)["piezas"]
    assert paneles.definicion_por_defecto([])["piezas"] == []


def test_definicion_rechaza_clave_rara_en_llano():
    with pytest.raises(ValueError):
        paneles.validar_definicion(
            {"version": 1, "modo_vista": "panel", "piezas": [], "rara": 1}
        )


def test_resolver_solapes_deja_rejilla_sin_solape():
    piezas = [
        {"id": "a", "posicion": {"x": 0, "y": 0, "ancho": 6, "alto": 4}},
        {"id": "b", "posicion": {"x": 0, "y": 0, "ancho": 6, "alto": 4}},
    ]
    resueltas = paneles.resolver_solapes(piezas)
    posiciones = {(p["posicion"]["x"], p["posicion"]["y"]) for p in resueltas}
    assert len(posiciones) == 2


def test_naturaleza_y_vistas_de_un_enviado():
    detalle = {
        "nombre": "Ventas por zona",
        "tabla": {
            "columnas": [
                {"nombre": "zona", "tipo": "texto"},
                {"nombre": "total", "tipo": "numero"},
            ],
            "filas": [
                {"zona": "Norte", "total": 10},
                {"zona": "Sur", "total": 5},
            ],
        },
    }
    naturaleza = paneles.naturaleza_enviado(detalle)
    assert naturaleza["naturaleza"] == "reparto"
    compatibilidad = paneles.compatibilidad_vista(detalle)
    assert compatibilidad["tabla"]["compatible"]
    assert compatibilidad["grafico"]["compatible"]
    assert not compatibilidad["flujo"]["compatible"]
    vista = paneles.vista_enviado(
        detalle,
        {"rol": "reparto", "columna_etiqueta": "zona", "columna_valor": "total"},
    )
    assert [par["valor"] for par in vista["pares"]] == [10, 5]


def test_receta_de_vista_se_valida_en_el_borde():
    receta = paneles.validar_receta_vista(
        {"vista": "grafico", "columna_etiqueta": "zona",
         "columna_valor": "total", "formato": "numero"},
        "grafico",
        "informe-1",
    )
    assert receta["vista"] == "grafico"
    with pytest.raises(ValueError):
        paneles.validar_receta_vista({"vista": "inventada"}, "grafico", "informe-1")


def test_indicador_con_comparacion_que_cuadra():
    pieza = contrato.producir_indicador(
        "i1", "Ventas", 1234.5, formato="moneda", valor_anterior=1000
    )
    assert pieza["datos"]["valor_formateado"] == "1.234,50 €"
    assert pieza["datos"]["comparacion"]["variacion_absoluta"] == 234.5
    assert contrato.validar_pieza(pieza)["id"] == "i1"


def test_lote_sustituye_la_pieza_rota_por_aviso_en_su_hueco():
    buena = contrato.producir_indicador(
        "i1", "Ventas", 10, formato="numero", valor_anterior=None,
        etiqueta_comparacion="sin periodo anterior"
    )
    lote = contrato.validar_lote([buena, {"id": "x", "tipo": "raro", "titulo": "Rota"}])
    assert lote[0]["tipo"] == "indicador"
    assert lote[1]["tipo"] == "texto"
    assert lote[1]["datos"]["aviso"] is True
    assert lote[1]["id"] == "x"


def test_adaptador_del_banco_tabla_directa_y_desconocida():
    piezas = contrato.adaptar_resultado_banco(
        "agrupar_resumir",
        {
            "tabla": {
                "columnas": [
                    {"nombre": "zona", "tipo": "texto"},
                    {"nombre": "total", "tipo": "numero"},
                ],
                "filas": [{"zona": "Norte", "total": 10}],
            },
            "cuentas": {"filas": 1},
        },
        id="b1",
    )
    assert piezas[0]["tipo"] == "tabla"
    assert piezas[0]["datos"]["filas"] == [{"zona": "Norte", "total": 10}]
    with pytest.raises(ValueError):
        contrato.adaptar_resultado_banco("inventada", {}, id="b2")


def test_mapeo_del_catalogo_cuadra():
    cuentas = contrato.cuentas_mapeo_banco()
    assert cuentas["total"] == len(contrato.MAPEO_CATALOGO_BANCO) == 49
    assert cuentas["directo"] + cuentas["adaptador"] + cuentas["no_encaja"] == 49
