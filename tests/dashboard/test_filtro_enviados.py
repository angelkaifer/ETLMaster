"""Filtro de arriba también en el panel de enviados."""

from etlmaster.dashboard import paneles


def _detalle(filas, columnas=None, **extra):
    detalle = {
        "nombre": "Ventas",
        "tabla": {
            "columnas": columnas or [
                {"nombre": "region", "tipo": "texto"},
                {"nombre": "importe", "tipo": "numero"},
            ],
            "filas": filas,
        },
    }
    detalle.update(extra)
    return detalle


def _filtro(columna="region", seleccion=None, valores=None):
    return {
        "id": f"filtro-enviado-{columna}",
        "tipo": "filtro",
        "titulo": columna.capitalize(),
        "posicion": {"x": 0, "y": 0, "ancho": 3, "alto": 2},
        "bloqueada": False,
        "informe_id": None,
        "datos": {
            "avisos": [],
            "tipo_filtro": "categoria",
            "seleccion": seleccion,
            "limites": None,
            "opciones": [
                {"valor": valor, "etiqueta": valor}
                for valor in (valores or ["Andalucia", "Galicia"])],
            "afectadas": [],
        },
        "opciones": {"arranque": {
            "rol": "filtro_categoria", "columna": columna}},
    }


FILAS = [
    {"region": "Andalucia", "importe": 100},
    {"region": "Galicia", "importe": 50},
    {"region": "Andalucia", "importe": 20},
]


def test_panel_enviados_nace_con_filtro_de_arriba():
    detalle = _detalle(FILAS, id="v1", pieza_id="p1",
                       clase_dashboard="grafico",
                       grafico_banco={"tipo": "barras",
                                      "columna_x": "region",
                                      "columna_y": "importe"})
    definicion = paneles.definicion_arranque_enviados([detalle])
    filtros = definicion["filtros"]
    assert len(filtros) == 1
    assert filtros[0]["titulo"] == "Region"
    assert [o["valor"] for o in filtros[0]["datos"]["opciones"]] == [
        "Andalucia", "Galicia"]
    assert filtros[0]["datos"]["afectadas"] == [
        definicion["piezas"][0]["id"]]


def test_sin_dimension_no_nace_filtro_inventado():
    detalle = _detalle([], id="k1", pieza_id="p1",
                       clase_dashboard="cifra",
                       cifra={"total_general": 10})
    definicion = paneles.definicion_arranque_enviados([detalle])
    assert definicion["filtros"] == []


def test_filtro_arriba_filtra_grafico_y_tabla_sin_recalcular():
    receta = {"rol": "reparto", "columna_etiqueta": "region",
              "columna_valor": "importe", "formato": "moneda"}
    vista = paneles.vista_enviado(
        _detalle(FILAS), receta,
        [_filtro(seleccion=["Andalucia"])])
    assert [(p["etiqueta"], p["valor"]) for p in vista["pares"]] == [
        ("Andalucia", 100), ("Andalucia", 20)]
    tabla = paneles.vista_enviado(
        _detalle(FILAS), {**receta, "rol": "tabla"},
        [_filtro(seleccion=["Galicia"])])
    assert [f["region"] for f in tabla["filas"]] == ["Galicia"]


def test_pieza_sin_la_columna_se_queda_igual():
    columnas = [{"nombre": "canal", "tipo": "texto"},
                {"nombre": "importe", "tipo": "numero"}]
    filas = [{"canal": "Tienda", "importe": 7},
             {"canal": "Online", "importe": 3}]
    receta = {"rol": "reparto", "columna_etiqueta": "canal",
              "columna_valor": "importe", "formato": "moneda"}
    vista = paneles.vista_enviado(
        _detalle(filas, columnas), receta,
        [_filtro(seleccion=["Andalucia"])])
    assert [p["valor"] for p in vista["pares"]] == [7, 3]


def test_valor_que_ya_no_viene_ensena_todo_lo_suyo():
    receta = {"rol": "reparto", "columna_etiqueta": "region",
              "columna_valor": "importe", "formato": "moneda"}
    vista = paneles.vista_enviado(
        _detalle(FILAS), receta, [_filtro(seleccion=["Murcia"])])
    assert len(vista["pares"]) == 3


def test_filtro_arriba_y_corte_de_tarjeta_se_componen():
    columnas = [{"nombre": "region", "tipo": "texto"},
                {"nombre": "mes", "tipo": "texto"},
                {"nombre": "importe", "tipo": "numero"}]
    filas = [
        {"region": "Andalucia", "mes": "01", "importe": 100},
        {"region": "Andalucia", "mes": "02", "importe": 200},
        {"region": "Galicia", "mes": "01", "importe": 50},
        {"region": "Galicia", "mes": "02", "importe": 60},
    ]
    receta = {"rol": "reparto", "columna_etiqueta": "mes",
              "columna_valor": "importe", "formato": "moneda",
              "columna_corte": "region", "corte_elegido": "Galicia"}
    vista = paneles.vista_enviado(
        _detalle(filas, columnas), receta,
        [_filtro(columna="mes", seleccion=["02"],
                 valores=["01", "02"])])
    assert [p["valor"] for p in vista["pares"]] == [60]


def test_vista_elegida_sigue_el_filtro_de_arriba():
    receta = {"vista": "grafico", "columna_etiqueta": "region",
              "columna_valor": "importe", "formato": "moneda",
              "forma": "barras", "corte_elegido": None}
    vista = paneles.vista_elegida(
        _detalle(FILAS), receta, [_filtro(seleccion=["Andalucia"])])
    assert vista["pares"] == [{"etiqueta": "Andalucia", "valor": 120}]


def test_dos_resultados_misma_columna_un_solo_filtro():
    uno = _detalle(FILAS, id="v1", pieza_id="p1",
                   clase_dashboard="grafico",
                   grafico_banco={"tipo": "barras",
                                  "columna_x": "region",
                                  "columna_y": "importe"})
    dos = _detalle([{"region": "Murcia", "importe": 9}],
                   id="v2", pieza_id="p2", clase_dashboard="tabla")
    definicion = paneles.definicion_arranque_enviados([uno, dos])
    filtros = [f for f in definicion["filtros"]
               if f["opciones"]["arranque"]["columna"] == "region"]
    assert len(filtros) == 1
    assert [o["valor"] for o in filtros[0]["datos"]["opciones"]] == [
        "Andalucia", "Galicia", "Murcia"]
    assert len(filtros[0]["datos"]["afectadas"]) == 2


def test_interseccion_vacia_foto_como_pantalla():
    columnas = [{"nombre": "region", "tipo": "texto"},
                {"nombre": "mes", "tipo": "texto"},
                {"nombre": "importe", "tipo": "numero"}]
    filas = [
        {"region": "Murcia", "mes": "02", "importe": 30},
        {"region": "Andalucia", "mes": "01", "importe": 100},
        {"region": "Galicia", "mes": "01", "importe": 50},
    ]
    receta = {"rol": "reparto", "columna_etiqueta": "mes",
              "columna_valor": "importe", "formato": "moneda",
              "columna_corte": "region", "corte_elegido": "Murcia"}
    vista = paneles.vista_enviado(
        _detalle(filas, columnas), receta,
        [_filtro(columna="mes", seleccion=["01"],
                 valores=["01", "02"])])
    assert vista["aviso"] is True
    assert "Sin filas" in vista["texto"]
