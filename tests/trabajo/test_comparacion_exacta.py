"""Comparación exacta de textos en Filtrar y Comprobar calidad.

Sin marcar «Comparar tal cual» todo se compara como siempre (sin
distinguir mayúsculas ni espacios extremos en texto); marcada, las
mayúsculas y los espacios extremos cuentan. Los acentos cuentan en
los dos modos y un flujo guardado sin la clave se lee como antes.
"""

from pathlib import Path

import pytest

from etlmaster.trabajo.nodos import ejecutar_accion
from fabricas import hacer_tabla

RAIZ = Path(__file__).resolve().parents[2]


def _tabla_ciudades():
    return hacer_tabla(
        [("ciudad", "texto")],
        [
            {"ciudad": valor}
            for valor in (
                "Sevilla",
                "sevilla",
                "SEVILLA",
                " Sevilla",
                "Sevilla ",
                "Cádiz",
                "Cadiz",
                "CÁDIZ",
                "",
                "   ",
                None,
            )
        ],
    )


def _filtrar(tabla, condicion, conjuncion="todas"):
    if isinstance(condicion, dict):
        condicion = [condicion]
    resultado = ejecutar_accion(
        "filtrar",
        {"condiciones": condicion, "conjuncion": conjuncion},
        [tabla],
    )
    return [fila["ciudad"] for fila in resultado.tabla.filas]


def _condicion(operador="igual", valor="Sevilla", tal_cual=None, **extra):
    condicion = {"columna": "ciudad", "operador": operador, "valor": valor}
    condicion.update(extra)
    if tal_cual is not None:
        condicion["comparar_tal_cual"] = tal_cual
    return condicion


def test_filtrar_igual_sin_marcar_como_siempre():
    assert _filtrar(_tabla_ciudades(), _condicion()) == [
        "Sevilla",
        "sevilla",
        "SEVILLA",
        " Sevilla",
        "Sevilla ",
    ]


def test_filtrar_igual_tal_cual():
    assert _filtrar(_tabla_ciudades(), _condicion(tal_cual=True)) == ["Sevilla"]


def test_filtrar_distinto_tal_cual_excluye_vacios():
    pasan = _filtrar(_tabla_ciudades(), _condicion("distinto", tal_cual=True))
    assert "Sevilla" not in pasan
    assert "sevilla" in pasan and "Sevilla " in pasan
    assert "" not in pasan and "   " not in pasan and None not in pasan


def test_filtrar_contiene_empieza_termina_tal_cual():
    tabla = _tabla_ciudades()
    assert _filtrar(tabla, _condicion("contiene", "VILLA", tal_cual=True)) == ["SEVILLA"]
    assert _filtrar(tabla, _condicion("contiene", "villa", tal_cual=True)) == [
        "Sevilla",
        "sevilla",
        " Sevilla",
        "Sevilla ",
    ]
    assert _filtrar(tabla, _condicion("empieza", " Sev", tal_cual=True)) == [" Sevilla"]
    assert _filtrar(tabla, _condicion("termina", "lla ", tal_cual=True)) == ["Sevilla "]
    # Sin marcar, como siempre.
    assert len(_filtrar(tabla, _condicion("contiene", " VILLA "))) == 5


def test_filtrar_acentos_cuentan_siempre():
    tabla = _tabla_ciudades()
    assert _filtrar(tabla, _condicion(valor="Cádiz")) == ["Cádiz", "CÁDIZ"]
    assert _filtrar(tabla, _condicion(valor="Cádiz", tal_cual=True)) == ["Cádiz"]
    assert _filtrar(tabla, _condicion(valor="Cadiz", tal_cual=True)) == ["Cadiz"]


def test_filtrar_vacio_igual_en_los_dos_modos():
    tabla = _tabla_ciudades()
    for tal_cual in (None, True):
        assert _filtrar(tabla, _condicion("vacio", "", tal_cual=tal_cual)) == [
            "",
            "   ",
            None,
        ]
    with pytest.raises(ValueError, match="Escribe el valor"):
        _filtrar(tabla, _condicion(valor="   ", tal_cual=True))


def test_filtrar_contra_otra_columna_tal_cual():
    tabla = hacer_tabla(
        [("ciudad", "texto"), ("esperada", "texto")],
        [
            {"ciudad": "Sevilla", "esperada": "Sevilla"},
            {"ciudad": "sevilla", "esperada": "Sevilla"},
            {"ciudad": "Sevilla ", "esperada": "Sevilla"},
        ],
    )
    condicion = {
        "columna": "ciudad",
        "operador": "igual",
        "comparar_con": "columna",
        "columna_comparar": "esperada",
    }
    assert len(_filtrar(tabla, condicion)) == 3
    condicion["comparar_tal_cual"] = True
    assert _filtrar(tabla, condicion) == ["Sevilla"]


def test_filtrar_mayor_texto_tal_cual():
    tabla = hacer_tabla(
        [("ciudad", "texto")],
        [{"ciudad": v} for v in ("Sevilla", "sevilla", " Sevilla", "Ávila")],
    )
    # Tal cual, «sevilla» (minúscula) va después de «Sevilla».
    assert _filtrar(tabla, _condicion("mayor", tal_cual=True)) == ["sevilla", "Ávila"]
    assert _filtrar(tabla, _condicion("mayor")) == ["Ávila"]


def test_filtrar_cifras_como_texto_y_numero_por_valor():
    texto = hacer_tabla(
        [("ciudad", "texto")],
        [{"ciudad": v} for v in ("01", "1", " 01")],
    )
    assert _filtrar(texto, _condicion(valor="01")) == ["01", " 01"]
    assert _filtrar(texto, _condicion(valor="01", tal_cual=True)) == ["01"]
    numero = hacer_tabla(
        [("ciudad", "numero")],
        [{"ciudad": v} for v in ("01", "1", "2")],
    )
    # En número manda el valor aunque se marque la casilla.
    assert _filtrar(numero, _condicion(valor="1", tal_cual=True)) == ["01", "1"]


def test_filtrar_casilla_por_condicion():
    tabla = hacer_tabla(
        [("ciudad", "texto"), ("grupo", "texto")],
        [
            {"ciudad": "Sevilla", "grupo": "a"},
            {"ciudad": "sevilla", "grupo": "A"},
            {"ciudad": "Sevilla", "grupo": "B"},
        ],
    )
    condiciones = [
        _condicion(tal_cual=True),
        {"columna": "grupo", "operador": "igual", "valor": "A"},
    ]
    resultado = ejecutar_accion(
        "filtrar", {"condiciones": condiciones, "conjuncion": "todas"}, [tabla]
    )
    assert [fila["grupo"] for fila in resultado.tabla.filas] == ["a"]


def test_filtrar_forma_antigua_sin_clave_como_siempre():
    resultado = ejecutar_accion(
        "filtrar",
        {"columna": "ciudad", "operador": "igual", "valor": "Sevilla"},
        [_tabla_ciudades()],
    )
    assert len(resultado.tabla.filas) == 5
    resultado = ejecutar_accion(
        "filtrar",
        {
            "columna": "ciudad",
            "operador": "igual",
            "valor": "Sevilla",
            "comparar_tal_cual": True,
        },
        [_tabla_ciudades()],
    )
    assert [fila["ciudad"] for fila in resultado.tabla.filas] == ["Sevilla"]


def test_clave_invalida_error_en_llano():
    with pytest.raises(ValueError, match="«comparar tal cual» debe ser sí o no"):
        _filtrar(_tabla_ciudades(), _condicion(tal_cual="quizá"))


def _calidad(tabla, regla, modo="error"):
    return ejecutar_accion(
        "comprobar_calidad",
        {"reglas_calidad": [regla], "modo": modo},
        [tabla],
    )


def test_lista_sin_marcar_como_siempre_y_tal_cual():
    tabla = _tabla_ciudades()
    regla = {"columna": "ciudad", "regla": "lista", "valor": "Sevilla;Cádiz"}
    resultado = _calidad(tabla, regla)
    assert [f["ciudad"] for f in resultado.tabla.filas] == [
        "Sevilla",
        "sevilla",
        "SEVILLA",
        " Sevilla",
        "Sevilla ",
        "Cádiz",
        "CÁDIZ",
        "",
        "   ",
        None,
    ]
    regla["comparar_tal_cual"] = True
    resultado = _calidad(tabla, regla)
    assert [f["ciudad"] for f in resultado.tabla.filas] == [
        "Sevilla",
        "Cádiz",
        "",
        "   ",
        None,
    ]
    motivos = " ".join(error.motivo for error in resultado.filas_error)
    assert "debe ser uno de estos valores: «Sevilla», «Cádiz»" in motivos


def test_lista_tal_cual_espacio_tras_punto_y_coma_es_separador():
    tabla = hacer_tabla(
        [("ciudad", "texto")],
        [{"ciudad": v} for v in ("A", "B", "B ", "b")],
    )
    regla = {
        "columna": "ciudad",
        "regla": "lista",
        "valor": "A; B",
        "comparar_tal_cual": True,
    }
    resultado = _calidad(tabla, regla)
    assert [f["ciudad"] for f in resultado.tabla.filas] == ["A", "B"]


def test_obligatoria_segun_otra_tal_cual():
    tabla = hacer_tabla(
        [("pago", "texto"), ("estado", "texto")],
        [
            {"pago": "", "estado": "Pagada"},
            {"pago": "", "estado": "pagada"},
            {"pago": "", "estado": "pagada "},
            {"pago": "hoy", "estado": "Pagada"},
        ],
    )
    regla = {
        "columna": "pago",
        "regla": "obligatorio_si",
        "valor": "estado",
        "valor2": "Pagada",
    }
    assert len(_calidad(tabla, regla).filas_error) == 3
    regla["comparar_tal_cual"] = True
    resultado = _calidad(tabla, regla)
    assert len(resultado.filas_error) == 1
    assert resultado.filas_error[0].fila["estado"] == "Pagada"


def test_no_se_repite_tal_cual():
    tabla = hacer_tabla(
        [("ciudad", "texto")],
        [{"ciudad": v} for v in ("Sevilla", "sevilla", "Sevilla ", "Sevilla", "")],
    )
    regla = {"columna": "ciudad", "regla": "unico"}
    assert len(_calidad(tabla, regla).filas_error) == 4
    regla["comparar_tal_cual"] = True
    resultado = _calidad(tabla, regla)
    assert [e.fila["ciudad"] for e in resultado.filas_error] == ["Sevilla", "Sevilla"]


def test_comparada_con_otra_columna_ya_tal_cual_intacta():
    tabla = hacer_tabla(
        [("ciudad", "texto"), ("esperada", "texto")],
        [
            {"ciudad": "Sevilla", "esperada": "Sevilla"},
            {"ciudad": "sevilla", "esperada": "Sevilla"},
            {"ciudad": "Sevilla ", "esperada": "Sevilla"},
        ],
    )
    regla = {
        "columna": "ciudad",
        "regla": "comparar_columna",
        "valor": "esperada",
        "valor2": "igual",
    }
    resultado = _calidad(tabla, regla)
    assert [f["ciudad"] for f in resultado.tabla.filas] == ["Sevilla"]


def test_vecino_columna_segun_condicion_intacto():
    tabla = _tabla_ciudades()
    parametros = {
        "nueva_columna": "marca",
        "reglas": [
            {
                "columna": "ciudad",
                "operador": "igual",
                "valor": "Sevilla",
                "comparar_tal_cual": True,
                "resultado": "sí",
            }
        ],
        "valor_defecto": "no",
    }
    resultado = ejecutar_accion("columna_segun_condicion", parametros, [tabla])
    marcas = [fila["marca"] for fila in resultado.tabla.filas]
    assert marcas.count("sí") == 5


def test_vecino_quitar_repetidos_intacto():
    tabla = hacer_tabla(
        [("ciudad", "texto")],
        [{"ciudad": v} for v in ("Sevilla", "sevilla", "Sevilla ")],
    )
    resultado = ejecutar_accion("quitar_duplicados", {"columnas": ["ciudad"]}, [tabla])
    # Como siempre: junta «Sevilla» con «Sevilla », no con «sevilla».
    assert [f["ciudad"] for f in resultado.tabla.filas] == ["Sevilla", "sevilla"]


def _tabla_telenova():
    """Proveedores TeleNova 3A/3B con las cuentas del informe.

    211 «A» + 256 «B» exactos, 21 «a»/«b», 7 «A »/«B », 4 «AB»,
    15 vacíos y 486 de otros grupos: 1.000 filas.
    """
    valores = (
        ["A"] * 211
        + ["B"] * 256
        + ["a"] * 11
        + ["b"] * 10
        + ["A "] * 4
        + ["B "] * 3
        + ["AB"] * 4
        + [""] * 15
        + ["C"] * 486
    )
    assert len(valores) == 1000
    return hacer_tabla([("grupo", "texto")], [{"grupo": v} for v in valores])


def test_telenova_3a_filtrar_exacto_467():
    tabla = _tabla_telenova()
    for tal_cual, pasan in ((None, 495), (True, 467)):
        condiciones = [
            {"columna": "grupo", "operador": "igual", "valor": letra} for letra in ("A", "B")
        ]
        if tal_cual is not None:
            for condicion in condiciones:
                condicion["comparar_tal_cual"] = tal_cual
        resultado = ejecutar_accion(
            "filtrar",
            {"condiciones": condiciones, "conjuncion": "alguna"},
            [tabla],
        )
        assert len(resultado.tabla.filas) == pasan


def test_telenova_3b_lista_exacta_467():
    tabla = _tabla_telenova()
    regla = {"columna": "grupo", "regla": "lista", "valor": "A;B"}
    # La lista no juzga vacíos: 495 que pasan + 15 vacíos que se quedan.
    resultado = _calidad(tabla, regla)
    assert len(resultado.tabla.filas) == 510
    regla["comparar_tal_cual"] = True
    resultado = _calidad(tabla, regla)
    assert len(resultado.tabla.filas) == 467 + 15
    grupos = [f["grupo"] for f in resultado.tabla.filas]
    assert grupos.count("A") == 211 and grupos.count("B") == 256
    assert len(resultado.filas_error) == 533 - 15


def test_editor_casilla_y_aviso_en_llano():
    avisos = (RAIZ / "frontend/comun/trabajo-avisos-no-encajan.js").read_text(encoding="utf-8")
    calidad = (RAIZ / "frontend/comun/editor-calidad.js").read_text(encoding="utf-8")
    assert "Comparar tal cual" in avisos
    assert "Comparación sin distinguir mayúsculas ni espacios." in avisos
    assert "Comparación tal cual." in avisos
    assert 'estado.accionEditando.id === "filtrar"' in avisos
    assert '["lista", "obligatorio_si", "unico"]' in calidad
    assert "comparar_tal_cual" in calidad


# La muestra del editor juzga por el tipo de la columna, con la misma
# vara que la ejecución: en lo que no es texto manda el valor (01 y 1
# son el mismo número) marcada y sin marcar; en texto, correo y
# dirección web manda la escritura según la casilla. Cada escenario se
# contrasta contra la ejecución real, no contra una cifra escrita a
# mano en el editor.
_ESCENARIOS_MUESTRA = [
    # Importe 01/1/2 con lista «1» incumplen 1, no 2.
    (
        [("importe", "numero")],
        [{"importe": v} for v in ("01", "1", "2", "1,0", " 1 ", "")],
        {"columna": "importe", "regla": "lista", "valor": "1"},
    ),
    (
        [("importe", "numero")],
        [{"importe": v} for v in ("01", "1", "2", "2,0", "")],
        {"columna": "importe", "regla": "unico"},
    ),
    (
        [("importe", "numero")],
        [{"importe": v} for v in ("1234.56", "1.234,56 €", "(1.234,56)", "1 234,56")],
        {"columna": "importe", "regla": "lista", "valor": "1.234,56"},
    ),
    (
        [("importe", "numero")],
        [{"importe": v} for v in ("9007199254740993", "9007199254740992")],
        {"columna": "importe", "regla": "unico"},
    ),
    (
        [("cantidad", "entero")],
        [{"cantidad": v} for v in ("01", "1,0", "1,5", "2")],
        {"columna": "cantidad", "regla": "lista", "valor": "1"},
    ),
    (
        [("cantidad", "entero")],
        [{"cantidad": v} for v in ("01", "1", "1,5", " 1,5 ")],
        {"columna": "cantidad", "regla": "unico"},
    ),
    (
        [("parte", "porcentaje")],
        [{"parte": v} for v in ("28,5 %", "28.5", 28.5, "29")],
        {"columna": "parte", "regla": "lista", "valor": "28,5"},
    ),
    (
        [("parte", "porcentaje")],
        [{"parte": v} for v in ("28,5 %", "28.5", "10")],
        {"columna": "parte", "regla": "unico"},
    ),
    (
        [("dia", "fecha")],
        [
            {"dia": v}
            for v in (
                "05/02/2026",
                "2026-02-05",
                "5 de febrero de 2026",
                "06/02/2026",
                "31/02/2026",
            )
        ],
        {"columna": "dia", "regla": "lista", "valor": "2026-02-05"},
    ),
    (
        [("dia", "fecha")],
        [{"dia": v} for v in ("05/02/2026", "2026-02-05", "06/02/2026")],
        {"columna": "dia", "regla": "unico"},
    ),
    (
        [("momento", "fecha_hora")],
        [{"momento": v} for v in ("05/02/2026 09:30", "2026-02-05T09:30", "2026-02-05 10:30")],
        {"columna": "momento", "regla": "lista", "valor": "2026-02-05T09:30:00"},
    ),
    (
        [("momento", "fecha_hora")],
        [{"momento": v} for v in ("05/02/2026 09:30", "2026-02-05T09:30:00", "2026-02-05 10:30")],
        {"columna": "momento", "regla": "unico"},
    ),
    (
        [("hora", "hora")],
        [{"hora": v} for v in ("9:30", "09:30:00", "09:30:01")],
        {"columna": "hora", "regla": "lista", "valor": "09:30"},
    ),
    (
        [("hora", "hora")],
        [{"hora": v} for v in ("9:30", "09:30:00", "10:00")],
        {"columna": "hora", "regla": "unico"},
    ),
    (
        [("tiempo", "duracion")],
        [{"tiempo": v} for v in ("7:30", "7h 30min", 450, "7:31")],
        {"columna": "tiempo", "regla": "lista", "valor": "7:30"},
    ),
    (
        [("tiempo", "duracion")],
        [{"tiempo": v} for v in ("7:30", 450, "8:00")],
        {"columna": "tiempo", "regla": "unico"},
    ),
    (
        [("activo", "si_no")],
        [{"activo": v} for v in ("sí", "SI", "true", True, "no", "s")],
        {"columna": "activo", "regla": "lista", "valor": "sí"},
    ),
    (
        [("activo", "si_no")],
        [{"activo": v} for v in ("sí", "true", True, "no")],
        {"columna": "activo", "regla": "unico"},
    ),
    # Vecinos de texto: la muestra sigue como estaba.
    (
        [("ciudad", "texto")],
        [{"ciudad": v} for v in ("Sevilla", "sevilla", "Sevilla ", "Cádiz")],
        {"columna": "ciudad", "regla": "lista", "valor": "Sevilla;Cádiz"},
    ),
    (
        [("ciudad", "texto")],
        [{"ciudad": v} for v in ("Sevilla", "sevilla", "Sevilla ", "")],
        {"columna": "ciudad", "regla": "unico"},
    ),
    (
        [("correo", "email")],
        [{"correo": v} for v in ("ana@ejemplo.es", "Ana@ejemplo.es", " ana@ejemplo.es ")],
        {"columna": "correo", "regla": "lista", "valor": "ana@ejemplo.es"},
    ),
    (
        [("web", "url")],
        [{"web": v} for v in ("https://ejemplo.es", "https://EJEMPLO.es", " https://ejemplo.es ")],
        {"columna": "web", "regla": "lista", "valor": "https://ejemplo.es"},
    ),
    # Obligatoria según otra: dispara por el valor de la otra columna.
    (
        [("pago", "texto"), ("importe", "numero")],
        [
            {"pago": "", "importe": "01"},
            {"pago": "", "importe": "1"},
            {"pago": "", "importe": "2"},
            {"pago": "hoy", "importe": "1"},
        ],
        {"columna": "pago", "regla": "obligatorio_si", "valor": "importe", "valor2": "1"},
    ),
    (
        [("pago", "texto"), ("dia", "fecha")],
        [{"pago": "", "dia": "05/02/2026"}, {"pago": "", "dia": "2026-02-06"}],
        {"columna": "pago", "regla": "obligatorio_si", "valor": "dia", "valor2": "2026-02-05"},
    ),
    (
        [("pago", "texto"), ("estado", "texto")],
        [
            {"pago": "", "estado": "Pagada"},
            {"pago": "", "estado": "pagada"},
            {"pago": "", "estado": "Pagada "},
        ],
        {"columna": "pago", "regla": "obligatorio_si", "valor": "estado", "valor2": "Pagada"},
    ),
]


def _incumplen_en_muestra(escenarios):
    """Cuentas de la muestra del editor, ejecutando su JavaScript real."""
    import json
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        pytest.skip("sin node no se puede ejecutar la muestra del editor")
    # En el orden en que los carga la página: primero la clave de la
    # muestra y después el editor que la usa.
    editor = (RAIZ / "frontend/comun/editor-calidad-clave.js").read_text(
        encoding="utf-8"
    ) + (RAIZ / "frontend/comun/editor-calidad.js").read_text(encoding="utf-8")
    guion = (
        "const estado = { columnasEntrada: [[]], filasEntrada: [[]],"
        " totalesEntrada: [] };\n"
        "const esTalCualGuardado = (valor) => valor === true ||"
        " valor === 1 || valor === 'sí' || valor === 'si' ||"
        " valor === 'true';\n"
        "const DOCUMENTOS_CALIDAD = [];\n"
        "const FORMATOS_CALIDAD = {};\n"
        + editor
        + "\nconst escenarios = JSON.parse(process.argv[1]);\n"
        "const cuentas = escenarios.map((escenario) => {\n"
        "  estado.columnasEntrada = [escenario.columnas.map("
        "    ([nombre, tipo]) => ({ nombre, tipo }))];\n"
        "  estado.filasEntrada = [escenario.filas];\n"
        "  estado.totalesEntrada = [escenario.filas.length];\n"
        "  const texto = resultadoRealCalidad(escenario.regla);\n"
        "  const coincidencia = /incumplen (\\d+)/.exec(texto);\n"
        "  return coincidencia ? Number(coincidencia[1]) : texto;\n"
        "});\n"
        "process.stdout.write(JSON.stringify(cuentas));\n"
    )
    salida = subprocess.run(
        [node, "-e", guion, json.dumps(escenarios, ensure_ascii=False)],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert salida.returncode == 0, salida.stderr
    return json.loads(salida.stdout)


def test_muestra_calidad_misma_vara_que_ejecucion_por_tipo():
    escenarios = []
    esperadas = []
    for columnas, filas, regla in _ESCENARIOS_MUESTRA:
        for tal_cual in (False, True):
            regla_marcada = dict(regla, comparar_tal_cual=tal_cual)
            resultado = _calidad(hacer_tabla(columnas, filas), regla_marcada)
            esperadas.append(len(resultado.filas_error))
            escenarios.append(
                {
                    "columnas": columnas,
                    "filas": filas,
                    "regla": regla_marcada,
                }
            )
    assert _incumplen_en_muestra(escenarios) == esperadas
