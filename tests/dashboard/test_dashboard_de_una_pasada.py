"""Dashboard de una pasada: gráfico entero, tarta, KPI y corte."""

from copy import deepcopy
from pathlib import Path

import pytest

from etlmaster.dashboard import paneles
from etlmaster.dashboard.exportacion_html import escribir_html_panel
from etlmaster.dashboard.exportacion_pdf import escribir_pdf_panel
from etlmaster.dashboard.exportacion_png import escribir_png_panel


def _detalle(filas, columnas=None, **extra):
    detalle = {
        "nombre": "Ventas",
        "tabla": {
            "columnas": columnas or [
                {"nombre": "grupo", "tipo": "texto"},
                {"nombre": "importe", "tipo": "numero"},
            ],
            "filas": filas,
        },
    }
    detalle.update(extra)
    return detalle


def _receta(**extra):
    receta = {
        "rol": "reparto",
        "columna_etiqueta": "grupo",
        "columna_valor": "importe",
        "formato": "moneda",
    }
    receta.update(extra)
    return receta


@pytest.mark.parametrize("cuantos", [3, 5, 6, 12, 50])
def test_grafico_entero_sin_recorte_a_cinco(cuantos):
    filas = [{"grupo": f"G{indice}", "importe": indice + 1}
             for indice in range(cuantos)]
    vista = paneles.vista_enviado(_detalle(filas), _receta())
    assert len(vista["pares"]) == cuantos
    assert len(vista["puntos"]) == cuantos
    assert vista["pares"][-1]["etiqueta"] == f"G{cuantos - 1}"


def test_banda_entera_y_grupo_elegido_como_cifra_sola():
    filas = [{"grupo": f"G{indice}", "importe": indice * 10}
             for indice in range(12)]
    banda = paneles.vista_enviado(_detalle(filas), _receta(rol="cifra"))
    assert len(banda["pares"]) == 12
    sola = paneles.vista_enviado(
        _detalle(filas), _receta(rol="cifra", corte_elegido="G7"))
    assert sola["valor"] == 70
    assert sola["etiqueta"] == "G7"
    assert sola["corte"]["elegido"] == "G7"


def test_tarta_reconocida_con_porcentajes_y_porcion_pequena():
    detalle = _detalle(
        [{"grupo": "Tienda", "importe": 990},
         {"grupo": "Online", "importe": 9},
         {"grupo": "Telefono", "importe": 1}],
        grafico_banco={"tipo": "tarta", "columna_x": "grupo",
                       "columna_y": "importe"})
    naturaleza = paneles.naturaleza_enviado(detalle)
    assert naturaleza["forma"] == "tarta"
    vista = paneles.vista_enviado(detalle, _receta(forma="tarta"))
    assert vista["tipo_grafico"] == "tarta"
    porcentajes = [par["porcentaje"] for par in vista["pares"]]
    assert porcentajes == pytest.approx([99.0, 0.9, 0.1])
    assert vista["puntos"][2]["extras"]["porcentaje"] == pytest.approx(0.1)


def test_tarta_una_porcion_y_rosquilla():
    detalle = _detalle([{"grupo": "Unico", "importe": 42}])
    vista = paneles.vista_enviado(detalle, _receta(forma="rosquilla"))
    assert vista["tipo_grafico"] == "rosquilla"
    assert vista["pares"][0]["porcentaje"] == pytest.approx(100.0)


def test_kpi_orden_de_cifra_etiqueta_llana_y_formato():
    detalle = _detalle([], cifra={"total_general": 110013.34,
                                  "suma_resultados": 1, "grupos": 4})
    kpi = paneles.cifra_kpi_enviada(detalle)
    assert kpi["valor"] == 110013.34
    assert kpi["etiqueta"] == "Total general de importe"
    assert kpi["formato"] == "moneda"
    vista = paneles.vista_enviado(
        detalle, _receta(rol="cifra", naturaleza="cifra_kpi"))
    assert vista["valor_formateado"] == "110.013,34 €"
    assert "total_general" not in vista["etiqueta"]


@pytest.mark.parametrize("cifra,esperado", [
    ({"unidades": 8084}, 8084),
    ({"pedidos": 400}, 400),
    ({"resultado": -1234567.89}, -1234567.89),
])
def test_kpi_cuadro_de_mando_y_negativo_largo(cifra, esperado):
    kpi = paneles.cifra_kpi_enviada(_detalle([], cifra=cifra))
    assert kpi["valor"] == esperado


def test_kpi_ambiguo_no_elige_a_ciegas():
    detalle = _detalle([], cifra={"unidades": 10, "pedidos": 2})
    assert paneles.cifra_kpi_enviada(detalle) is None
    vista = paneles.vista_enviado(
        detalle, _receta(rol="cifra", naturaleza="cifra_kpi"))
    assert vista["aviso"] is True
    assert "ninguna manda" in vista["texto"]


def _detalle_region_mes():
    columnas = [
        {"nombre": "region", "tipo": "texto"},
        {"nombre": "mes", "tipo": "texto"},
        {"nombre": "importe", "tipo": "numero"},
    ]
    filas = [
        {"region": "Andalucia", "mes": "01", "importe": 100},
        {"region": "Andalucia", "mes": "02", "importe": 35331.81 - 100},
        {"region": "Galicia", "mes": "01", "importe": 50},
        {"region": "Galicia", "mes": "02", "importe": 60},
    ]
    return _detalle(filas, columnas)


def test_corte_ya_calculado_sin_recalcular():
    detalle = _detalle_region_mes()
    naturaleza = paneles.naturaleza_enviado(detalle)
    assert naturaleza["columna_corte"] == "region"
    assert naturaleza["columna_etiqueta"] == "mes"
    receta = _receta(columna_etiqueta="mes", columna_corte="region",
                     corte_elegido="Andalucia")
    vista = paneles.vista_enviado(detalle, receta)
    assert [par["valor"] for par in vista["pares"]] == [100, 35231.81]
    assert vista["corte"]["valores"] == ["Andalucia", "Galicia"]
    assert "ya calculado en el banco" in vista["corte"]["declaracion"]


def test_corte_caducado_vuelve_a_todo_y_se_dice():
    receta = _receta(columna_etiqueta="mes", columna_corte="region",
                     corte_elegido="Murcia")
    vista = paneles.vista_enviado(_detalle_region_mes(), receta)
    assert len(vista["pares"]) == 4
    assert vista["corte"]["caducado"] is True
    assert vista["corte"]["elegido"] is None


def test_corte_muchos_valores():
    columnas = [
        {"nombre": "tienda", "tipo": "texto"},
        {"nombre": "mes", "tipo": "texto"},
        {"nombre": "importe", "tipo": "numero"},
    ]
    filas = [{"tienda": f"T{indice}", "mes": "01", "importe": indice}
             for indice in range(50)]
    vista = paneles.vista_enviado(
        _detalle(filas, columnas),
        _receta(columna_etiqueta="mes", columna_corte="tienda",
                corte_elegido="T49"))
    assert len(vista["corte"]["valores"]) == 50
    assert [par["valor"] for par in vista["pares"]] == [49]


def test_tabla_con_corte_ensena_solo_sus_filas():
    vista = paneles.vista_enviado(
        _detalle_region_mes(),
        _receta(rol="tabla", columna_etiqueta="mes",
                columna_corte="region", corte_elegido="Galicia"))
    assert [fila["region"] for fila in vista["filas"]] == [
        "Galicia", "Galicia"]


def test_arranque_kpi_y_alto_que_crece_con_grupos():
    kpi = _detalle([], id="k1", pieza_id="p1", clase_dashboard="cifra",
                   cifra={"total_general": 110013.34})
    meses = _detalle(
        [{"grupo": f"{indice:02d}", "importe": indice}
         for indice in range(1, 13)],
        id="g1", pieza_id="p2", clase_dashboard="grafico",
        grafico_banco={"tipo": "barras", "columna_x": "grupo",
                       "columna_y": "importe"})
    definicion = paneles.definicion_arranque_enviados([kpi, meses])
    piezas = definicion["piezas"]
    assert len(piezas) == 2
    assert piezas[0]["tipo"] == "indicador"
    assert piezas[0]["opciones"]["enviado"]["naturaleza"] == "cifra_kpi"
    assert piezas[1]["posicion"]["alto"] >= 14
    cincuenta = _detalle(
        [{"grupo": f"G{indice}", "importe": indice}
         for indice in range(50)],
        id="g2", pieza_id="p3", clase_dashboard="grafico",
        grafico_banco={"tipo": "barras", "columna_x": "grupo",
                       "columna_y": "importe"})
    alto50 = paneles.definicion_arranque_enviados(
        [cincuenta])["piezas"][0]["posicion"]["alto"]
    assert alto50 == 24


def _foto_g13():
    detalle = _detalle(
        [{"grupo": "Tienda", "importe": 75274.96},
         {"grupo": "Online", "importe": 34738.38}],
        grafico_banco={"tipo": "tarta", "columna_x": "grupo",
                       "columna_y": "importe"})
    datos = paneles.vista_enviado(detalle, _receta(forma="tarta"))
    return {
        "proyecto": {"nombre": "Ventas"},
        "panel": {"nombre": "Cuadro de mando"},
        "exportada_texto": "27/12/2026 23:00",
        "zona": "Europe/Madrid",
        "contexto": {"recorte_declarado": ["Sin filtro puesto"]},
        "alcance": {"tipo_panel": "enviado",
                    "declaracion": "Lo conectado a Salida."},
        "piezas": [{
            "id": "tarta", "titulo": "Ventas por canal",
            "tipo": "grafico",
            "posicion": {"x": 0, "y": 0, "ancho": 12, "alto": 9},
            "receta": _receta(forma="tarta"),
            "datos": datos,
            "cifra": None, "aviso_en_su_hueco": None,
            "procedencia": "Agrupado por canal en el banco.",
            "declaracion": None,
        }],
        "detalle": {"declaracion": None, "filas": []},
        "salidas": [], "avisos_datos": [], "comparacion_foto": None,
        "personales": {"ocultadas": [], "incluidas": [],
                       "declaracion": "Sin personales.", "criterio": ""},
        "limites": {"declaracion": ""},
        "declaracion_archivo_local": "Archivo local congelado.",
    }


def test_export_html_tarta_entera_con_porcentaje_sin_recorte():
    documento = escribir_html_panel(deepcopy(_foto_g13()), "Mando")
    texto = documento.decode("utf-8")
    assert "Primeros 5" not in texto
    assert "2 de 2 porciones con etiqueta" in texto
    assert "68,4" in texto
    assert "75.274,96" in texto


def test_export_pdf_y_png_salen():
    assert escribir_pdf_panel(
        deepcopy(_foto_g13()), "Mando").startswith(b"%PDF-")
    assert escribir_png_panel(
        deepcopy(_foto_g13()), "Mando").startswith(b"\x89PNG")


def _grafico_banco(tipo, columnas, filas, **parametros):
    from etlmaster.banco_r.banco import ejecutar_pieza
    from etlmaster.dominio.piezas_banco import CableBanco, PiezaBanco

    entradas = [{
        "cable": CableBanco("c1", "proyecto", "elegir", "p1"),
        "resultado": {"tabla": {"columnas": columnas, "filas": filas}},
    }]
    pieza = PiezaBanco("p1", "proyecto", "grafico", "Gráfico",
                       {"tipo_grafico": tipo, **parametros})
    return ejecutar_pieza(pieza, entradas, {})


def test_banda_nace_como_vista_y_filtro_da_la_cifra_del_grupo():
    # Punto 6/20/25: de un resultado ya enviado (ventas por
    # región) la banda nace por el catálogo y elegir Andalucía
    # enseña su cifra sola, sin recablear el banco.
    detalle = _detalle(
        [{"grupo": "Andalucia", "importe": 35331.81},
         {"grupo": "Galicia", "importe": 21000.0},
         {"grupo": "Madrid", "importe": 30000.0},
         {"grupo": "Cataluna", "importe": 23681.53},
         {"grupo": "Valencia", "importe": 9000.0},
         {"grupo": "Murcia", "importe": 1000.0}])
    compat = paneles.compatibilidad_vista(detalle)
    assert compat["banda"]["compatible"] is True
    receta = compat["banda"]["receta"]
    vista = paneles.vista_elegida(detalle, receta)
    assert len(vista["pares"]) == 6
    assert vista["pares"][0]["valor"] == 35331.81
    sola = paneles.vista_elegida(
        detalle, {**receta, "corte_elegido": "Andalucia"})
    assert sola["valor"] == 35331.81
    assert sola["etiqueta"] == "Andalucia"
    definicion = paneles.validar_definicion({
        "version": paneles.VERSION_PANEL, "modo_vista": "panel",
        "piezas": [{
            "id": "banda-1", "tipo": "indicador",
            "titulo": "Ventas por grupo",
            "posicion": {"x": 0, "y": 0, "ancho": 12, "alto": 4},
            "informe_id": "informe-1",
            "opciones": {"vista": {**receta,
                                   "corte_elegido": "Andalucia"}},
        }]})
    guardada = definicion["piezas"][0]["opciones"]["vista"]
    assert guardada["vista"] == "banda"
    assert guardada["corte_elegido"] == "Andalucia"


def test_tarta_negativa_o_cero_lista_con_cifras_sin_error():
    # Punto 11: ni tarta falsa ni tarjeta tabla muda; el banco
    # entrega las cifras y el aviso en llano.
    columnas = [{"nombre": "canal", "tipo": "texto"},
                {"nombre": "importe", "tipo": "numero"}]
    for filas, aviso in (
            ([{"canal": "Tienda", "importe": 100},
              {"canal": "Online", "importe": -20}],
             "no admite valores negativos"),
            ([{"canal": "Tienda", "importe": 0},
              {"canal": "Online", "importe": 0}],
             "suma cero")):
        resultado = _grafico_banco(
            "tarta", columnas, filas,
            columna_x="canal", columna_y="importe")
        assert resultado.get("estado") != "error"
        assert [f["importe"] for f in resultado["tabla"]["filas"]] == \
            [f["importe"] for f in filas]
        assert any(aviso in texto for texto in resultado["avisos"])
        detalle = _detalle(
            [{"grupo": f["canal"], "importe": f["importe"]}
             for f in filas],
            grafico_banco={"tipo": "tarta", "columna_x": "grupo",
                           "columna_y": "importe"})
        vista = paneles.vista_enviado(detalle, _receta(forma="tarta"))
        assert [par["valor"] for par in vista["pares"]] == \
            [f["importe"] for f in filas]
        assert all("porcentaje" not in par for par in vista["pares"])
        assert "tarta" in vista["resumen"].lower()


def test_reparto_es_tarta_completa_en_la_foto():
    # Punto 13: «reparto» de Editar pieza es la tarta completa
    # del punto 8, no un anillo.
    detalle = _detalle([{"grupo": "A", "importe": 3},
                        {"grupo": "B", "importe": 1}])
    vista = paneles.vista_enviado(detalle, _receta(forma="reparto"))
    assert vista["tipo_grafico"] == "tarta"
    assert vista["extras"]["forma"] == "reparto"


def test_barras_simples_conservan_la_region_para_el_filtro():
    # Punto 18: barras simples sobre región×mes no tiran la
    # región en silencio ni prometen una tabla de al lado.
    columnas = [{"nombre": "region", "tipo": "texto"},
                {"nombre": "mes", "tipo": "texto"},
                {"nombre": "importe", "tipo": "numero"}]
    filas = [{"region": region, "mes": f"2026-{mes:02d}",
              "importe": mes * 10}
             for region in ("Andalucia", "Galicia")
             for mes in range(1, 13)]
    resultado = _grafico_banco(
        "barras", columnas, filas,
        columna_x="mes", columna_y="importe")
    nombres = [c["nombre"] for c in resultado["tabla"]["columnas"]]
    assert "region" in nombres
    assert resultado["grafico"]["columna_grupo"] == "region"
    assert not any("tabla exacta de al lado" in texto
                   for texto in resultado["avisos"])
    detalle = {
        "nombre": "Ventas por mes", "clase_dashboard": "grafico",
        "tabla": resultado["tabla"],
        "grafico_banco": resultado["grafico"],
    }
    naturaleza = paneles.naturaleza_enviado(detalle)
    assert naturaleza["columna_corte"] == "region"
    receta = _receta(columna_etiqueta="mes", columna_corte="region",
                     corte_elegido="Andalucia")
    vista = paneles.vista_enviado(detalle, receta)
    assert len(vista["pares"]) == 12


def test_export_pdf_png_llevan_la_cuenta_entera():
    # Punto 24: PDF y PNG dicen «N de N» como el HTML.
    foto = _foto_g13()
    pdf = escribir_pdf_panel(deepcopy(foto), "Mando")
    assert b"2 de 2 porciones con etiqueta" in pdf
    png = escribir_png_panel(deepcopy(foto), "Mando")
    assert png.startswith(b"\x89PNG")
    # La cuenta del PNG se comprueba en su texto dibujado vía
    # la misma leyenda que usa el PDF: sin cuenta no hay foto.
    from etlmaster.dashboard.exportacion_png import _leyenda_grafico
    leyenda = _leyenda_grafico(foto["piezas"][0])
    assert any("2 de 2" in linea for linea in leyenda)


def test_alto_de_nacimiento_sin_hueco_de_mas():
    # Punto 26: gráfico de 3 grupos y tarta de 3 no nacen con
    # ~180 px vacíos; el KPI no nace a ancho completo vacío.
    tres = _detalle(
        [{"grupo": f"G{indice}", "importe": indice}
         for indice in range(3)],
        id="g3", pieza_id="p3", clase_dashboard="grafico",
        grafico_banco={"tipo": "barras", "columna_x": "grupo",
                       "columna_y": "importe"})
    pieza = paneles.definicion_arranque_enviados(
        [tres])["piezas"][0]
    assert pieza["posicion"]["alto"] <= 6
    tarta = _detalle(
        [{"grupo": f"G{indice}", "importe": indice + 1}
         for indice in range(3)],
        id="t3", pieza_id="p4", clase_dashboard="grafico",
        grafico_banco={"tipo": "tarta", "columna_x": "grupo",
                       "columna_y": "importe"})
    pieza_tarta = paneles.definicion_arranque_enviados(
        [tarta])["piezas"][0]
    assert pieza_tarta["posicion"]["alto"] <= 8


def test_aviso_categorias_segun_visibles_tras_corte():
    # Barras simples región×mes (4×12=48)
    # con el corte en Andalucía enseña 12, pero seguía el aviso
    # «Hay 48 categorías…». El aviso nace en el banco con el
    # total; la tarjeta lo ajusta a lo visible tras el corte
    # (30 o menos desaparece), también en panel guardado.
    columnas = [{"nombre": "region", "tipo": "texto"},
                {"nombre": "mes", "tipo": "texto"},
                {"nombre": "importe", "tipo": "numero"}]
    filas = [{"region": region, "mes": f"2026-{mes:02d}",
              "importe": mes * 10}
             for region in ("Andalucia", "Galicia", "Madrid",
                            "Cataluna")
             for mes in range(1, 13)]
    resultado = _grafico_banco(
        "barras", columnas, filas,
        columna_x="mes", columna_y="importe")
    assert any(aviso.startswith("Hay 48 categorías:")
               for aviso in resultado["avisos"])
    detalle = {
        "nombre": "Ventas por mes", "clase_dashboard": "grafico",
        "tabla": resultado["tabla"],
        "grafico_banco": resultado["grafico"],
        "avisos": resultado["avisos"],
    }
    vista = paneles.vista_enviado(
        detalle,
        _receta(columna_etiqueta="mes", columna_corte="region",
                corte_elegido="Andalucia"))
    assert len(vista["pares"]) == 12
    tabla_js = (Path(__file__).resolve().parents[2]
                / "frontend/comun/dashboard-tabla.js").read_text(
                    encoding="utf-8")
    assert "function avisosEnviadoHtml" in tabla_js
    assert "if (visiblesAvisos <= 30) return \"\";" in tabla_js
    assert '"Hay " + visiblesAvisos' in tabla_js


def test_kpi_alto_ajustado_en_lectura_sin_tocar_lo_guardado():
    # KPI guardado con alto 3 se pintaba
    # a 624 px con la cifra centrada y ~250 px vacíos. El
    # ajuste de alto medía la caja estirada de la cifra y
    # sumaba una fila en cada pasada. En lectura la cifra
    # sola se ajusta a su contenido y el fondo se mide por
    # etiqueta y cifra, no por la caja que se estira; la
    # posición guardada del lienzo libre no se reescribe.
    lienzo = (Path(__file__).resolve().parents[2]
              / "frontend/comun/dashboard-lienzo.js").read_text(
                  encoding="utf-8")
    assert "function esCifraSolaPieza(pieza)" in lienzo
    assert "if (esCifraSolaPieza(pieza)) alto = Math.min(alto, 4);" \
        in lienzo
    assert "const esGraficoOTabla = piezaPrevia && !esCifraSola &&" \
        in lienzo
    assert '"enviado-cifra-unica", "banda-cifra-sola",' in lienzo


def test_alto_ajustado_al_cambiar_corte_en_vivo():
    # Al elegir el corte en la tarjeta
    # en vivo, las barras conservaban el alto de «Todo lo
    # enviado» (3.056 px con 12 grupos, 6.000 px con 2) y el
    # hueco solo desaparecía al guardar y reabrir. Al cambiar
    # el corte en lectura se reaplican las posiciones de vista
    # de una pasada —el mismo cálculo que al reabrir, con el
    # alto según los grupos visibles tras el corte— sobre la
    # rejilla viva, en PC y en móvil, sin reescribir la
    # posición guardada del lienzo libre: editando no se toca
    # la rejilla y ninguna pieza cambia su posición guardada.
    raiz = Path(__file__).resolve().parents[2]
    lienzo = (raiz / "frontend/comun/dashboard-lienzo.js").read_text(
        encoding="utf-8")
    pantalla = (raiz / "frontend/comun/dashboard-pantalla.js").read_text(
        encoding="utf-8")
    assert "function ajustarAltoCorteEnVivo(pieza)" in lienzo
    assert "ajustarAltoCorteEnVivo(pieza);" in pantalla
    ajuste = lienzo.split("function ajustarAltoCorteEnVivo(pieza)")[1]
    ajuste = ajuste.split("\nfunction ")[0]
    # Solo lectura con vista de una pasada (o móvil): el
    # lienzo libre en edición conserva lo guardado.
    assert "PD.editando" in ajuste
    assert "reflujoBandasPieza" in ajuste
    assert "reflujoMovilBanda" in ajuste
    # La posición guardada no se reescribe: solo la rejilla.
    assert "pieza.posicion =" not in ajuste
    assert ".posicion.alto =" not in ajuste
    assert "PD.rejilla.update" in ajuste
