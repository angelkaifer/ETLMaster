"""Arranque del Dashboard, avisos, límites, geo y huella de resultados."""

import pytest

from etlmaster.dashboard import arranque, avisos, ejecucion, geo, limites


def _salida():
    return {
        "id": "s1",
        "nombre": "Ventas",
        "columnas": [
            {"nombre": "fecha", "tipo": "fecha"},
            {"nombre": "zona", "tipo": "texto"},
            {"nombre": "importe", "tipo": "numero"},
        ],
        "filas": [
            {"fecha": f"2026-0{mes}-15", "zona": zona, "importe": 100 * mes}
            for mes in range(1, 7)
            for zona in ("Norte", "Sur")
        ],
        "num_filas": 12,
        "completo": True,
        "estado_datos": {"codigo": "actual", "etiqueta": "Al día", "ejecutado_en": None},
    }


def test_perfil_y_composicion_del_arranque():
    salida = _salida()
    perfil = arranque.perfilar_salida(salida)
    assert perfil["medida_principal"] == "importe"
    roles = {c["nombre"]: c["rol"] for c in perfil["columnas"]}
    assert roles == {"fecha": "temporal", "zona": "categorica", "importe": "numerica"}
    compuesto = arranque.componer_arranque(salida, perfil)
    assert compuesto["hay_datos"]
    roles_pieza = [
        p["opciones"]["arranque"]["rol"] for p in compuesto["definicion"]["piezas"]
    ]
    assert "indicador_medida" in roles_pieza
    assert "tendencia" in roles_pieza
    assert "detalle" in roles_pieza


def test_cada_pieza_del_arranque_calcula_desde_su_receta():
    salida = _salida()
    perfil = arranque.perfilar_salida(salida)
    compuesto = arranque.componer_arranque(salida, perfil)
    for pieza in compuesto["definicion"]["piezas"]:
        datos = arranque.calcular_pieza_arranque(pieza, salida, perfil)
        assert isinstance(datos, dict)
        assert datos.get("motivo") != "sin_salida"


def test_sin_datos_no_se_finge():
    salida = _salida()
    salida["filas"] = []
    salida["num_filas"] = 0
    compuesto = arranque.componer_arranque(salida)
    assert not compuesto["hay_datos"]


def test_geo_empareja_y_declara_lo_no_reconocido():
    resultado = geo.emparejar_geo(
        "provincia", [("Sevilla", 10, 2), ("Madrid", 5, 1), ("Narnia", 1, 1)]
    )
    codigos = {t["codigo"] for t in resultado["territorios"]}
    assert codigos == {"41", "28"}
    assert resultado["no_reconocidos"][0]["nombre"] == "Narnia"
    assert "CC-BY 4.0" in resultado["fuente"]
    assert len(geo.indice_geo()["provincias"]) == 52
    assert len(geo.indice_geo()["municipios"]) == 8132


def test_limites_declarados_salen_de_las_constantes():
    declaracion = limites.declaracion_limites()
    assert declaracion["filas_prometidas"] == 200_000
    assert declaracion["filas_exportables"] == 100_000
    assert limites.modo_efectivo_limite(300_000, None, None) == "muestra"
    assert limites.supera_limite_filas(200_001)
    assert not limites.supera_limite_filas(200_000)
    indices = limites.indices_muestra_repartida(10_000, 100)
    assert len(indices) == 100 and len(set(indices)) == 100


def test_propuesta_de_umbral_con_cuentas():
    propuesta = avisos.propuesta_desde_serie(
        [10, 11, 12, 13, 14, 15, 16, 17, 18, 19], "baja", "numero"
    )
    assert propuesta["hay_propuesta"]
    assert propuesta["comparador"] == "menor"
    corta = avisos.propuesta_desde_serie([10, 11], "baja", "numero")
    assert not corta["hay_propuesta"]


def test_regla_de_aviso_se_valida_y_se_dice_en_llano():
    regla = avisos.validar_regla(
        {
            "version": 1,
            "panel_id": "p1",
            "pieza_id": "i1",
            "salida_id": "s1",
            "titulo_cifra": "Ticket medio",
            "receta": {"rol": "indicador_media", "medida": "importe"},
            "recorte": {},
            "ventana": {"granularidad": "dia"},
            "condicion": {"tipo": "umbral", "comparador": "menor",
                          "umbral": 30, "persistencia": 3},
            "urgencia": "menor",
            "estado": "activa",
        }
    )
    frase = avisos.frase_regla(regla)
    assert "30" in frase


def test_huella_y_muestra_de_preparar():
    assert ejecucion.numero_es(10_000) == "10.000"
    assert ejecucion.validar_tamano_muestra_preparar(1000) == 1000
    with pytest.raises(ValueError):
        ejecucion.validar_tamano_muestra_preparar(7)
    assert "1.000" in ejecucion.etiqueta_muestra_preparar(1000)
