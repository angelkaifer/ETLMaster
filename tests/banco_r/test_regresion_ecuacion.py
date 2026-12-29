"""La regresión enseña la ecuación en la previa.

Origen: con R real la regresión importe~publicidad salió con R²
0,83 y gráfico, pero la previa enseñaba los residuos y los
coeficientes no se veían. La previa lleva ahora titular y dos
líneas encima del gráfico: la ecuación y cuánto sube la variable
explicada por cada unidad de la explicativa.
"""

import csv
import io
from pathlib import Path

import pytest

from etlmaster.aplicacion import Servicio
from etlmaster.banco_r.ejecucion import ejecutar_pieza
from etlmaster.banco_r.grafo import ErrorPiezaBanco
from etlmaster.datos.persistencia import crear_repositorio
from etlmaster.dominio.piezas_banco import CableBanco, PiezaBanco
from fabricas import hacer_tabla

RAIZ = Path(__file__).resolve().parents[2]


class _MotorContraste:
    """Contraste de R ya dado: errores, t y valores p de cada término."""

    def regresion(self, tabla, respuesta, predictoras):
        contraste = {"p_modelo": 0.0001}
        for i in range(len(predictoras) + 1):
            contraste[f"coef_{i}_error"] = 0.1
            contraste[f"coef_{i}_t"] = 5.0
            contraste[f"coef_{i}_p"] = 0.001
        return contraste


def _ejecutar(tabla, parametros, motor_r=None):
    pieza = PiezaBanco(
        "p1", "proyecto", "regresion", "Explicar importe", parametros
    )
    entradas = [
        {
            "cable": CableBanco("c1", "proyecto", "elegir", "p1"),
            "resultado": {
                "tabla": {
                    "columnas": [
                        {"nombre": c.nombre, "tipo": c.tipo}
                        for c in tabla.columnas
                    ],
                    "filas": tabla.filas,
                }
            },
        }
    ]
    contexto = {"motor_r": motor_r} if motor_r is not None else {}
    return ejecutar_pieza(pieza, entradas, contexto)


def _tabla_simple():
    filas = [
        {
            "importe": 120 + 3.4 * publicidad + ((publicidad * 7) % 5 - 2) * 4,
            "publicidad": publicidad,
        }
        for publicidad in range(5, 65, 3)
    ]
    return hacer_tabla(
        [("importe", "numero"), ("publicidad", "numero")], filas
    )


PARAMS_SIMPLE = {
    "columna_respuesta": "importe",
    "columnas_predictoras": ["publicidad"],
}


def test_simple_enseña_ecuacion_y_lectura_por_unidad():
    resultado = _ejecutar(_tabla_simple(), PARAMS_SIMPLE, _MotorContraste())
    ecuacion = resultado["ecuacion"]
    assert ecuacion["titulo"] == "La ecuación en llano"
    assert len(ecuacion["lineas"]) == 2
    linea, lectura = ecuacion["lineas"]
    coeficientes = {
        fila["término"]: fila["coeficiente"]
        for fila in resultado["tabla_coeficientes"]["filas"]
    }
    assert linea.startswith("importe ≈ ")
    assert "× publicidad" in linea
    assert (
        "Por cada unidad más de «publicidad», «importe» sube unas"
        in lectura
    )
    assert "en estas filas" in lectura
    # Los números son los coeficientes calculados, con coma decimal.
    pendiente = f"{coeficientes['publicidad']:.2f}".replace(".", ",")
    assert pendiente.rstrip("0").rstrip(",") in linea
    assert pendiente.rstrip("0").rstrip(",") in lectura
    porcentaje = f"{100 * resultado['cifra']['r2']:.0f}"
    assert f"explica el {porcentaje}" in lectura or "explica el" in lectura
    # El gráfico y la tabla de residuos siguen ahí.
    assert resultado["grafico"]["tipo"] == "residuos"
    assert resultado["tabla"]["filas"]


def test_coeficiente_negativo_dice_baja_con_signo_menos():
    filas = [
        {"ventas": 500 - 2 * precio + ((precio * 3) % 4 - 1) * 3,
         "precio": precio}
        for precio in range(10, 70, 3)
    ]
    tabla = hacer_tabla([("ventas", "numero"), ("precio", "numero")], filas)
    resultado = _ejecutar(
        tabla,
        {"columna_respuesta": "ventas", "columnas_predictoras": ["precio"]},
        _MotorContraste(),
    )
    linea, lectura = resultado["ecuacion"]["lineas"]
    assert "−" in linea and "× precio" in linea
    assert "«ventas» baja unas" in lectura
    assert "sube unas −" not in lectura


def test_coeficiente_pequeño_no_se_lee_cero():
    filas = [
        {"importe": 10 + 0.004 * visitas + ((visitas // 100) % 3 - 1) * 0.01,
         "visitas": visitas}
        for visitas in range(100, 2100, 100)
    ]
    tabla = hacer_tabla(
        [("importe", "numero"), ("visitas", "numero")], filas
    )
    resultado = _ejecutar(
        tabla,
        {"columna_respuesta": "importe",
         "columnas_predictoras": ["visitas"]},
        _MotorContraste(),
    )
    linea, lectura = resultado["ecuacion"]["lineas"]
    assert "0,004" in linea
    assert "unas 0,004 unidades" in lectura
    assert "unas 0 unidades" not in lectura


def test_multiple_lleva_todos_los_terminos_con_lo_demas_quieto():
    filas = []
    for i in range(30):
        publicidad = 5 + i * 2
        precio = 20 + (i % 7) * 3
        filas.append(
            {
                "importe": 50 + 2 * publicidad - 0.8 * precio
                + ((i * 5) % 4 - 1) * 2,
                "publicidad": publicidad,
                "precio": precio,
            }
        )
    tabla = hacer_tabla(
        [("importe", "numero"), ("publicidad", "numero"),
         ("precio", "numero")],
        filas,
    )
    resultado = _ejecutar(
        tabla,
        {"columna_respuesta": "importe",
         "columnas_predictoras": ["publicidad", "precio"]},
        _MotorContraste(),
    )
    linea, lectura = resultado["ecuacion"]["lineas"]
    assert "× publicidad" in linea and "−" in linea and "× precio" in linea
    assert "por cada unidad más de «precio», baja unas" in lectura
    assert "con lo demás quieto" in lectura
    assert len(resultado["ecuacion"]["lineas"]) == 2


def test_sin_r_la_ecuacion_ya_esta_sin_contraste_inventado():
    with pytest.raises(ErrorPiezaBanco) as error:
        _ejecutar(_tabla_simple(), PARAMS_SIMPLE)
    datos = error.value.datos
    assert datos["espera_r"] is True
    assert datos["ecuacion"]["titulo"] == "La ecuación en llano"
    assert "sube unas" in datos["ecuacion"]["lineas"][1]
    for fila in datos["tabla_coeficientes"]["filas"]:
        assert fila["valor p"] is None


def test_sin_ajuste_posible_no_hay_ecuacion():
    filas = [{"importe": 100, "publicidad": p} for p in range(5, 65, 3)]
    tabla = hacer_tabla(
        [("importe", "numero"), ("publicidad", "numero")], filas
    )
    with pytest.raises(ErrorPiezaBanco) as error:
        _ejecutar(tabla, PARAMS_SIMPLE, _MotorContraste())
    assert error.value.datos["ecuacion"] is None


def _servicio_con_regresion(tmp_path, motor_r):
    repo = crear_repositorio(f"sqlite:///{tmp_path}/etlmaster.db")
    servicio = Servicio(repo, motor_r=motor_r)
    proyecto = servicio.crear_proyecto("Ventas")
    pid = proyecto["id"]
    salida_csv = io.StringIO()
    escritor = csv.writer(salida_csv)
    escritor.writerow(["importe", "publicidad"])
    for publicidad in range(5, 65, 3):
        escritor.writerow(
            [120 + 3.4 * publicidad + ((publicidad * 7) % 5 - 2) * 4,
             publicidad]
        )
    servicio.subir_fuente(pid, "ventas.csv", salida_csv.getvalue().encode())
    flujo = servicio.obtener_flujo(pid)
    fuente = next(n for n in flujo["nodos"] if n["tipo"] == "fuente")
    salida = {
        "id": "nodo-salida", "tipo": "salida", "accion": None,
        "fuente_id": None, "nombre": "Ventas", "parametros": {},
        "x": 40.0, "y": 460.0,
    }
    servicio.guardar_flujo(
        pid,
        flujo["nodos"] + [salida],
        [{"id": "c1", "origen_id": fuente["id"],
          "destino_id": "nodo-salida"}],
    )
    servicio.ejecutar_transformacion(pid)
    salida_id = servicio.listar_salidas(pid)[0]["id"]
    piezas = [
        {"id": "elegir", "tipo": "elegir_tabla", "nombre": "Ventas",
         "parametros": {"salida_id": salida_id}, "x": 0.0, "y": 0.0},
        {"id": "regresion", "tipo": "regresion", "nombre": "Explicar importe",
         "parametros": dict(PARAMS_SIMPLE), "x": 320.0, "y": 0.0},
    ]
    cables = [
        {"id": "k1", "origen_id": "elegir", "destino_id": "regresion",
         "puerto_origen": "tabla", "puerto_destino": "tabla"},
    ]
    servicio.guardar_banco(pid, piezas, cables)
    return servicio, pid


def test_previa_con_r_enseña_ecuacion_ademas_del_grafico(tmp_path):
    servicio, pid = _servicio_con_regresion(tmp_path, _MotorContraste())
    previa = servicio.previa_pieza_banco(
        pid,
        {"id": "regresion", "tipo": "regresion",
         "nombre": "Explicar importe", "parametros": dict(PARAMS_SIMPLE)},
    )
    assert previa["estado"] == "ok"
    assert previa["ecuacion"]["titulo"] == "La ecuación en llano"
    assert "sube unas" in previa["ecuacion"]["lineas"][1]
    assert previa["grafico"]["tipo"] == "residuos"
    assert previa["tabla"]["filas"]


def test_previa_sin_r_enseña_ecuacion_y_motivo(tmp_path):
    # Motor sin contraste de regresión: como un equipo sin R.
    servicio, pid = _servicio_con_regresion(tmp_path, object())
    previa = servicio.previa_pieza_banco(
        pid,
        {"id": "regresion", "tipo": "regresion",
         "nombre": "Explicar importe", "parametros": dict(PARAMS_SIMPLE)},
    )
    assert previa["estado"] == "espera_r"
    assert previa["ecuacion"]["titulo"] == "La ecuación en llano"
    assert previa["motivo"]


def test_la_previa_pinta_la_ecuacion_encima_del_grafico():
    js = (RAIZ / "frontend/comun/banco-previa.js").read_text(
        encoding="utf-8"
    )
    pintar = js[js.index("function pintarPreviaPiezaBanco"):]
    assert pintar.index("ecuacionPreviaBancoHtml(datos.ecuacion)") < (
        pintar.index("graficoBancoHtml(datos.grafico)")
    )


def test_multiple_coeficiente_cero_se_lee_no_se_mueve():
    # Precio sin efecto real: el ruido es ortogonal a las dos
    # columnas, así que su coeficiente calculado es cero (la tabla
    # lo enseña 0) y la ecuación debe decir lo mismo, no una
    # subida diminuta.
    filas = []
    for publicidad, u in ((10, 1), (20, -1), (30, -1), (40, 1)):
        for precio, v in ((5, 1), (15, -2), (25, 1)):
            filas.append(
                {
                    "importe": 50 + 2.5 * publicidad + 2 * u * v,
                    "publicidad": publicidad,
                    "precio": precio,
                }
            )
    tabla = hacer_tabla(
        [("importe", "numero"), ("publicidad", "numero"),
         ("precio", "numero")],
        filas,
    )
    resultado = _ejecutar(
        tabla,
        {"columna_respuesta": "importe",
         "columnas_predictoras": ["publicidad", "precio"]},
        _MotorContraste(),
    )
    coeficientes = {
        fila["término"]: fila["coeficiente"]
        for fila in resultado["tabla_coeficientes"]["filas"]
    }
    assert coeficientes["precio"] == 0
    linea, lectura = resultado["ecuacion"]["lineas"]
    assert "+ 0 × precio" in linea
    assert "por cada unidad más de «precio», no se mueve" in lectura
    assert "<0,000001" not in linea and "<0,000001" not in lectura


def test_r2_cercano_a_uno_no_se_lee_perfecto():
    from etlmaster.banco_r.ejecucion_relacionar_prever import (
        _ecuacion_en_llano,
    )
    from etlmaster.dominio.tipos import Columna

    respuesta = Columna("importe", "numero")
    predictoras = [Columna("publicidad", "numero")]
    # Los dos bordes: ni «R² 1» ni «100 %» sin ser perfecto,
    # y R² y porcentaje sin contradecirse en la misma frase.
    lectura = _ecuacion_en_llano(
        respuesta, predictoras, [10.0, 2.0], 0.9996
    )["lineas"][1]
    assert "R² 0,9996" in lectura and "99,96 %" in lectura
    lectura = _ecuacion_en_llano(
        respuesta, predictoras, [10.0, 2.0], 0.9999934
    )["lineas"][1]
    assert "R² 1:" not in lectura and "el 100 %" not in lectura
    assert "R² 0,99999" in lectura
    # El ajuste perfecto real sí se lee perfecto, y el caso normal
    # no cambia.
    lectura = _ecuacion_en_llano(
        respuesta, predictoras, [10.0, 2.0], 1.0
    )["lineas"][1]
    assert "R² 1:" in lectura and "el 100 %" in lectura
    lectura = _ecuacion_en_llano(
        respuesta, predictoras, [120.5, 3.42], 0.8312
    )["lineas"][1]
    assert "R² 0,83:" in lectura and "83,12 %" in lectura
    # Un coeficiente diminuto real sigue leyéndose diminuto, no cero.
    linea, lectura = _ecuacion_en_llano(
        respuesta, predictoras, [10.0, 0.0000004], 0.5
    )["lineas"]
    assert "<0,000001 × publicidad" in linea
    assert "sube unas <0,000001 unidades" in lectura


def test_sin_r_la_ecuacion_se_lee_fuera_del_gris():
    # La zona de explicación sin R vive fuera de la envoltura inerte:
    # ahí se lee la ecuación de la regresión guardada, porque el
    # editor no se puede abrir sin R.
    html = (RAIZ / "frontend/salida.html").read_text(encoding="utf-8")
    assert html.index('id="descubrimiento-r"') < html.index(
        'id="ecuaciones-sin-r"'
    ) < html.index('id="banco-gris-envoltura"')
    previa = (RAIZ / "frontend/comun/banco-previa.js").read_text(
        encoding="utf-8"
    )
    assert "async function pintarEcuacionesSinR()" in previa
    assert 'estado.bancoSinR' in previa
    assert 'pieza.tipo === "regresion"' in previa
    sugerida = (RAIZ / "frontend/comun/banco-sugerida.js").read_text(
        encoding="utf-8"
    )
    assert "pintarEcuacionesSinR()" in sugerida
    errores = (RAIZ / "frontend/comun/salida-errores.js").read_text(
        encoding="utf-8"
    )
    cargar = errores[errores.index("async function cargarBanco()"):]
    assert "pintarEcuacionesSinR()" in cargar
