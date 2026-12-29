"""Árbol con reglas en cascada y probabilidad, y DBSCAN.

La previa y el Dashboard
enseñan las reglas en cascada (no la tabla de poda) y la tabla lleva
predicción y probabilidad por fila. DBSCAN agrupa por densidad con
el ruido marcado. Todo en R base sin paquetes.
"""

import shutil

import pytest

from etlmaster.banco_r.banco import CATALOGO_PIEZAS, buscar_piezas_banco, pieza_catalogo
from etlmaster.banco_r.piezas import codigo_r_estadistico, ejecutar_estadistica
from etlmaster.banco_r.r_externo import MotorRscript
from etlmaster.buscador import resolver_intencion
from etlmaster.dashboard.contrato_banco import adaptar_resultado_banco
from fabricas import hacer_tabla

SIN_R = shutil.which("Rscript") is None


def _tabla_compra():
    filas = []
    for i in range(60):
        importe = 20 + i * 3
        ingresos = 800 + (i % 10) * 250
        filas.append(
            {
                "compra": "sí" if importe + ingresos / 20 > 170 else "no",
                "importe": importe,
                "ingresos": ingresos,
            }
        )
    return hacer_tabla(
        [("compra", "texto"), ("importe", "numero"), ("ingresos", "numero")], filas
    )


def _tabla_densidad():
    filas = [
        {"compras": x, "gasto": y}
        for x, y in [
            (1, 10),
            (1.2, 12),
            (0.8, 9),
            (1.1, 11),
            (9, 110),
            (9.4, 118),
            (8.6, 105),
            (9.2, 112),
            (5, 200),
        ]
    ]
    return hacer_tabla([("compras", "numero"), ("gasto", "numero")], filas)


PARAMS_ARBOL = {
    "columna_respuesta": "compra",
    "columnas_predictoras": ["importe", "ingresos"],
    "tarea": "clasificacion",
    "proporcion_prueba": 0.3,
    "valor_probabilidad": "",
}
PARAMS_DBSCAN = {
    "columnas": ["compras", "gasto"],
    "distancia_maxima": 0.65,
    "minimo_vecinos": 3,
    "igualar_escalas": "si",
}


def test_catalogo_trae_dbscan_en_segmentar_y_arbol_sin_paquete():
    pieza = pieza_catalogo("agrupar_densidad")
    assert pieza["titulo"] == "Agrupar por densidad (DBSCAN)"
    assert pieza["familia"] == "Segmentar"
    assert pieza["paquete"] == "stats"
    etiquetas = [campo["etiqueta"] for campo in pieza["campos"]]
    assert "Distancia máxima entre vecinos" in etiquetas
    assert "Mínimo de vecinos para formar grupo" in etiquetas
    arbol = pieza_catalogo("arbol_decision")
    assert arbol["paquete"] == "stats"
    assert arbol["origen_paquete"] == "base"
    assert [p["id"] for p in buscar_piezas_banco("dbscan")] == ["agrupar_densidad"]
    assert len(CATALOGO_PIEZAS) == 69


def test_codigo_generado_sin_paquetes():
    for tipo, params in (
        ("arbol_decision", PARAMS_ARBOL),
        ("agrupar_densidad", PARAMS_DBSCAN),
    ):
        codigo = codigo_r_estadistico(tipo, params)
        assert "::" not in codigo
        assert "rpart" not in codigo


def test_buscador_lleva_a_dbscan_sin_robar_vecinos():
    for frase in (
        "agrupar clientes por densidad dejando el ruido fuera",
        "quiero DBSCAN sobre compras y gasto",
        "grupos de clientes cercanos en cadena y los que no encajan como ruido",
        "filas que no encajan en ningún grupo",
        "filas que no encajan en ningun grupo",
        "clientes raros que no encajan en ningún grupo",
    ):
        destinos = resolver_intencion(frase)
        assert destinos[0]["pieza_id"] == "agrupar_densidad", frase
        assert destinos[0]["banco"] == "r"
    assert resolver_intencion("agrupa clientes parecidos en segmentos")[0][
        "pieza_id"
    ] == "clustering"
    assert resolver_intencion(
        "predice con reglas sí o no quién comprará y su acierto"
    )[0]["pieza_id"] == "arbol_decision"
    # «No encajan» sin grupo no es ruido: tipo mal y atípicos siguen
    # en su pieza, sin que DBSCAN se los robe.
    assert resolver_intencion(
        "descarta las filas cuyos valores no encajan con el tipo"
    )[0]["pieza_id"] == "quitar_filas_con_errores"
    assert resolver_intencion(
        "hay importes disparatados que no encajan con el resto"
    )[0]["pieza_id"] == "descriptivos"


@pytest.mark.skipif(SIN_R, reason="sin Rscript en el equipo")
def test_arbol_compra_reglas_cascada_y_probabilidad():
    resultado = ejecutar_estadistica(
        _tabla_compra(), "arbol_decision", PARAMS_ARBOL, MotorRscript()
    )
    assert resultado["estado"] == "al_dia"
    texto = resultado["texto"]
    assert "Árbol de decisión · ¿compra? (reglas)" in texto
    assert "acierto en filas guardadas" in texto
    assert "¿importe <" in texto
    assert "\n  NO\n" in texto and "\n  SÍ\n" in texto
    assert "cp" not in [c["nombre"] for c in resultado["tabla"]["columnas"]]
    nombres = [c["nombre"] for c in resultado["tabla"]["columnas"]]
    assert nombres == ["fila", "prediccion_arbol", "probabilidad_si"]
    filas = resultado["tabla"]["filas"]
    assert len(filas) == 60
    for fila in filas:
        assert 0 <= fila["probabilidad_si"] <= 1
        # La predicción manda la probabilidad del mismo valor siempre:
        # sí si la probabilidad de sí llega a la mitad.
        assert (fila["prediccion_arbol"] == "sí") == (fila["probabilidad_si"] >= 0.5)
    assert 0 <= resultado["cifra"]["acierto_fuera_muestra"] <= 1
    assert resultado["cifra"]["hojas"] >= 2


@pytest.mark.skipif(SIN_R, reason="sin Rscript en el equipo")
def test_arbol_dashboard_reglas_y_tabla():
    resultado = ejecutar_estadistica(
        _tabla_compra(), "arbol_decision", PARAMS_ARBOL, MotorRscript()
    )
    piezas = adaptar_resultado_banco("arbol_decision", resultado, id="arbol1")
    assert [pieza["tipo"] for pieza in piezas] == ["texto", "tabla"]
    assert "¿importe <" in piezas[0]["datos"]["texto"]
    nombres = [c["nombre"] for c in piezas[1]["datos"]["columnas"]]
    assert "probabilidad_si" in nombres


@pytest.mark.skipif(SIN_R, reason="sin Rscript en el equipo")
def test_arbol_regresion_sin_probabilidad_inventada():
    filas = [
        {"precio": 10 + i * 2 + (i % 3), "tamano": i} for i in range(40)
    ]
    tabla = hacer_tabla([("precio", "numero"), ("tamano", "numero")], filas)
    resultado = ejecutar_estadistica(
        tabla,
        "arbol_decision",
        {
            "columna_respuesta": "precio",
            "columnas_predictoras": ["tamano"],
            "tarea": "regresion",
            "proporcion_prueba": 0.3,
            "valor_probabilidad": "",
        },
        MotorRscript(),
    )
    assert "media " in resultado["texto"]
    nombres = [c["nombre"] for c in resultado["tabla"]["columnas"]]
    assert nombres == ["fila", "prediccion_arbol"]


@pytest.mark.skipif(SIN_R, reason="sin Rscript en el equipo")
def test_dbscan_grupos_y_ruido_marcado():
    resultado = ejecutar_estadistica(
        _tabla_densidad(), "agrupar_densidad", PARAMS_DBSCAN, MotorRscript()
    )
    assert resultado["estado"] == "al_dia"
    grupos = [fila["grupo_dbscan"] for fila in resultado["tabla"]["filas"]]
    assert grupos == ["Grupo 1"] * 4 + ["Grupo 2"] * 4 + ["Ruido"]
    assert resultado["cifra"]["grupos"] == 2
    assert resultado["cifra"]["ruido"] == 1
    assert "Grupo 1: 4 filas" in resultado["texto"]
    assert "Ruido: 1 fila" in resultado["texto"]


@pytest.mark.skipif(SIN_R, reason="sin Rscript en el equipo")
def test_dbscan_sin_grupos_y_un_solo_grupo_avisan():
    sin_grupos = ejecutar_estadistica(
        _tabla_densidad(),
        "agrupar_densidad",
        {**PARAMS_DBSCAN, "distancia_maxima": 0.01},
        MotorRscript(),
    )
    assert sin_grupos["cifra"]["grupos"] == 0
    assert all(
        fila["grupo_dbscan"] == "Ruido" for fila in sin_grupos["tabla"]["filas"]
    )
    assert any("Ningún grupo" in aviso for aviso in sin_grupos["avisos"])
    uno = ejecutar_estadistica(
        _tabla_densidad(),
        "agrupar_densidad",
        {**PARAMS_DBSCAN, "distancia_maxima": 5},
        MotorRscript(),
    )
    assert uno["cifra"]["grupos"] == 1
    assert any("Un solo grupo" in aviso for aviso in uno["avisos"])


@pytest.mark.skipif(SIN_R, reason="sin Rscript en el equipo")
def test_dbscan_igualar_escalas_manda():
    sin_igualar = ejecutar_estadistica(
        _tabla_densidad(),
        "agrupar_densidad",
        {**PARAMS_DBSCAN, "igualar_escalas": "no"},
        MotorRscript(),
    )
    # Sin igualar, el gasto en euros aplasta a compras y no hay grupos
    # con la misma distancia: la elección se nota y se declara.
    assert sin_igualar["cifra"]["grupos"] == 0
    assert "escalas igualadas" not in sin_igualar["texto"]


def test_topes_declarados_sin_colgar():
    filas = [{"x": i % 50, "y": i % 30} for i in range(3001)]
    tabla = hacer_tabla([("x", "numero"), ("y", "numero")], filas)
    with pytest.raises(ValueError, match="3.000 filas"):
        ejecutar_estadistica(
            tabla,
            "agrupar_densidad",
            {
                "columnas": ["x", "y"],
                "distancia_maxima": 0.65,
                "minimo_vecinos": 4,
                "igualar_escalas": "si",
            },
            MotorRscript(),
        )
    filas = [
        {"compra": "sí" if i % 2 else "no", "importe": i, "ingresos": i % 7}
        for i in range(20001)
    ]
    tabla = hacer_tabla(
        [("compra", "texto"), ("importe", "numero"), ("ingresos", "numero")], filas
    )
    with pytest.raises(ValueError, match="20.000 filas"):
        ejecutar_estadistica(tabla, "arbol_decision", PARAMS_ARBOL, MotorRscript())


def test_sin_r_espera_sin_inventar():
    resultado = ejecutar_estadistica(
        _tabla_densidad(), "agrupar_densidad", PARAMS_DBSCAN, None
    )
    assert resultado["estado"] == "espera_r"
    assert resultado["tabla"] is None


def _tabla_canal(con_importe=False):
    """60 filas: canal separa perfecto (web = sí) e importe no separa."""
    filas = []
    for i in range(60):
        canal = ("web", "tienda", "telefono")[i % 3]
        fila = {"compra": "sí" if canal == "web" else "no", "canal": canal}
        if con_importe:
            fila["importe"] = 10 + i * 2
        filas.append(fila)
    columnas = [("compra", "texto"), ("canal", "texto")]
    if con_importe:
        columnas.append(("importe", "numero"))
    return hacer_tabla(columnas, filas)


@pytest.mark.skipif(SIN_R, reason="sin Rscript en el equipo")
def test_arbol_categorico_si_no_en_su_sitio():
    resultado = ejecutar_estadistica(
        _tabla_canal(),
        "arbol_decision",
        {**PARAMS_ARBOL, "columnas_predictoras": ["canal"]},
        MotorRscript(),
    )
    texto = resultado["texto"]
    assert "¿canal es «web»?" in texto
    # SÍ es la rama que cumple la pregunta y NO la contraria, con el
    # camino escrito igual que el rótulo que lo encabeza.
    assert "  SÍ\n    sí · 100 % — canal = «web» · 20 filas" in texto
    assert "  NO\n    no · 100 % — canal ≠ «web» · 40 filas" in texto
    assert resultado["cifra"]["acierto_fuera_muestra"] == 1


@pytest.mark.skipif(SIN_R, reason="sin Rscript en el equipo")
def test_arbol_impureza_numerica_no_pela_hojas():
    # Con importe que no separa nada, la raíz sigue siendo el corte
    # perfecto de canal; la impureza numérica rota pelaba hojas del
    # mínimo en cadena y todas las hojas predecían «no» al 67 %.
    resultado = ejecutar_estadistica(
        _tabla_canal(con_importe=True),
        "arbol_decision",
        {**PARAMS_ARBOL, "columnas_predictoras": ["canal", "importe"]},
        MotorRscript(),
    )
    lineas = resultado["texto"].splitlines()
    preguntas = [linea for linea in lineas if linea.startswith("¿")]
    assert preguntas == ["¿canal es «web»?"]
    assert resultado["cifra"]["acierto_fuera_muestra"] == 1
    assert resultado["cifra"]["hojas"] == 2
    predicciones = [f["prediccion_arbol"] for f in resultado["tabla"]["filas"]]
    assert predicciones.count("sí") == 20
    assert predicciones.count("no") == 40


@pytest.mark.skipif(SIN_R, reason="sin Rscript en el equipo")
def test_arbol_numerico_si_es_menor_que_el_corte():
    resultado = ejecutar_estadistica(
        _tabla_compra(), "arbol_decision", PARAMS_ARBOL, MotorRscript()
    )
    texto = resultado["texto"]
    rama_si = texto.split("\n  SÍ\n", 1)[1].split("\n  NO\n", 1)[0]
    rama_no = texto.split("\n  NO\n", 1)[1]
    assert "importe <" in rama_si
    assert "importe ≥" in rama_no


@pytest.mark.skipif(SIN_R, reason="sin Rscript en el equipo")
def test_arbol_importancia_de_variables():
    filas = []
    for i in range(120):
        dias = i % 60
        filas.append(
            {
                "abandono": "sí" if dias >= 30 else "no",
                "dias_sin_conexion": dias,
                "ruido": (i * 7) % 13,
            }
        )
    tabla = hacer_tabla(
        [("abandono", "texto"), ("dias_sin_conexion", "numero"), ("ruido", "numero")],
        filas,
    )
    resultado = ejecutar_estadistica(
        tabla,
        "arbol_decision",
        {
            "columna_respuesta": "abandono",
            "columnas_predictoras": ["dias_sin_conexion", "ruido"],
            "tarea": "clasificacion",
            "proporcion_prueba": 0.3,
            "valor_probabilidad": "",
        },
        MotorRscript(),
    )
    texto = resultado["texto"]
    assert "Importancia de cada variable" in texto
    importancias = {}
    for linea in texto.splitlines():
        if linea.startswith("  dias_sin_conexion: ") or linea.startswith("  ruido: "):
            nombre, pct = linea.strip().rsplit(": ", 1)
            importancias[nombre] = float(pct.removesuffix(" %").replace(",", "."))
    assert importancias["dias_sin_conexion"] > importancias["ruido"]
    assert abs(sum(importancias.values()) - 100) < 1


@pytest.mark.skipif(SIN_R, reason="sin Rscript en el equipo")
def test_arbol_alumno_nuevo_sin_respuesta_se_predice_con_su_id():
    filas = []
    for i in range(60):
        dias = i % 60
        filas.append(
            {
                "id_alumno": 1000 + i,
                "abandono": "sí" if dias >= 30 else "no",
                "dias_sin_conexion": dias,
                "horas_conectado": 10 + (i % 5),
            }
        )
    # Alumno nuevo: abandono vacío, predictoras completas.
    filas.append(
        {
            "id_alumno": 9999,
            "abandono": "",
            "dias_sin_conexion": 45,
            "horas_conectado": 12,
        }
    )
    tabla = hacer_tabla(
        [
            ("id_alumno", "entero"),
            ("abandono", "texto"),
            ("dias_sin_conexion", "numero"),
            ("horas_conectado", "numero"),
        ],
        filas,
    )
    resultado = ejecutar_estadistica(
        tabla,
        "arbol_decision",
        {
            "columna_respuesta": "abandono",
            "columnas_predictoras": ["dias_sin_conexion", "horas_conectado"],
            "tarea": "clasificacion",
            "proporcion_prueba": 0.3,
            "valor_probabilidad": "",
        },
        MotorRscript(),
    )
    nombres = [c["nombre"] for c in resultado["tabla"]["columnas"]]
    assert nombres == ["fila", "id_alumno", "prediccion_arbol", "probabilidad_si"]
    salida = resultado["tabla"]["filas"]
    assert len(salida) == 61
    nuevo = salida[-1]
    assert nuevo["fila"] == 61
    assert nuevo["id_alumno"] == 9999
    assert nuevo["prediccion_arbol"] == "sí"
    assert nuevo["probabilidad_si"] == 1
    assert resultado["cifra"]["filas_usadas"] == 60
    assert resultado["cifra"]["filas_sin_respuesta"] == 1
    assert "1 fila sin respuesta, predicha" in resultado["texto"]
    assert any("casos nuevos" in aviso for aviso in resultado["avisos"])
    assert not any("quedaron fuera" in aviso for aviso in resultado["avisos"])


@pytest.mark.skipif(SIN_R, reason="sin Rscript en el equipo")
def test_dbscan_grupo_primero_e_id_conservado():
    filas = [
        {"id_alumno": 2000 + i, "compras": f["compras"], "gasto": f["gasto"]}
        for i, f in enumerate(_tabla_densidad().filas)
    ]
    tabla = hacer_tabla(
        [("id_alumno", "entero"), ("compras", "numero"), ("gasto", "numero")], filas
    )
    resultado = ejecutar_estadistica(
        tabla, "agrupar_densidad", PARAMS_DBSCAN, MotorRscript()
    )
    nombres = [c["nombre"] for c in resultado["tabla"]["columnas"]]
    # El grupo, que es el resultado, antes que las columnas de
    # entrada: se ve sin desplazar la tabla de lado.
    assert nombres == ["fila", "id_alumno", "grupo_dbscan", "compras", "gasto"]
    assert resultado["tabla"]["filas"][0]["id_alumno"] == 2000


def test_texto_resultado_conserva_sangria_al_partir():
    from pathlib import Path

    raiz = Path(__file__).resolve().parents[2]
    inspeccion = (raiz / "frontend/comun/banco-inspeccion.js").read_text(
        encoding="utf-8"
    )
    assert "function textoResultadoHtml" in inspeccion
    assert "padding-left:" in inspeccion
    for nombre in ("banco-previa.js", "dashboard-tabla.js"):
        fuente = (raiz / "frontend/comun" / nombre).read_text(encoding="utf-8")
        assert "textoResultadoHtml(" in fuente, nombre
    estilos = (raiz / "frontend/comun/estilos-base.css").read_text(encoding="utf-8")
    assert ".banco-texto-linea{display:block}" in estilos
