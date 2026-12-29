"""La fecha que vuelve de R llega como fecha.

Origen: generando ventas con «Mi código R» y fecha mensual
2023-2024 con R real, la fecha llegó como texto y las piezas de
fechas, filtros y gráficos no la trataban como fecha sin
reconversión manual. La clase de R (Date, POSIXct/POSIXlt) viaja
con la tabla y el texto solo se reconoce si es fecha clara y
completa en todos los valores; lo que parezca fecha pero no lo
sea queda texto tal cual.
"""

import shutil

import pytest

from etlmaster.banco_r.ejecucion import ejecutar_pieza
from etlmaster.banco_r.motor_codigo import _tipo_y_valores_vuelta
from etlmaster.banco_r.r_externo import MotorRscript
from etlmaster.dominio.piezas_banco import CableBanco, PiezaBanco
from fabricas import hacer_tabla

SIN_R = shutil.which("Rscript") is None


def _volver(codigo):
    tabla = hacer_tabla([("x", "numero")], [{"x": 1}])
    return MotorRscript().ejecutar_codigo_banco(tabla, codigo, 1)


def _columna(salida, nombre):
    return next(
        columna
        for columna in salida["tabla"]["columnas"]
        if columna["nombre"] == nombre
    )


@pytest.mark.skipif(SIN_R, reason="sin Rscript en el equipo")
def test_origen_ventas_mensuales_llega_como_fecha():
    salida = _volver(
        'fecha <- seq.Date(as.Date("2023-01-01"), '
        'as.Date("2024-12-01"), by = "month")\n'
        "resultado <- data.frame(fecha = fecha, "
        "ventas = seq_along(fecha) * 100)"
    )
    assert _columna(salida, "fecha")["tipo"] == "fecha"
    assert _columna(salida, "ventas")["tipo"] == "numero"
    filas = salida["tabla"]["filas"]
    assert len(filas) == 24
    assert filas[0] == {"fecha": "2023-01-01", "ventas": 100}
    assert filas[-1] == {"fecha": "2024-12-01", "ventas": 2400}


@pytest.mark.skipif(SIN_R, reason="sin Rscript en el equipo")
@pytest.mark.parametrize(
    "codigo",
    [
        'resultado <- data.frame(fecha = c("2023-01-01", "2024-12-01"))',
        'resultado <- data.frame(fecha = c("01/01/2023", "01/12/2024"))',
        'resultado <- data.frame(fecha = c("1 de enero de 2023", '
        '"1 de diciembre de 2024"))',
        'resultado <- data.frame(fecha = factor(c("2023-01-01", "2024-12-01")))',
    ],
)
def test_texto_fecha_clara_llega_como_fecha(codigo):
    salida = _volver(codigo)
    assert _columna(salida, "fecha")["tipo"] == "fecha"
    assert [fila["fecha"] for fila in salida["tabla"]["filas"]] == [
        "2023-01-01",
        "2024-12-01",
    ]


@pytest.mark.skipif(SIN_R, reason="sin Rscript en el equipo")
def test_fecha_con_hora_de_r_con_su_zona():
    salida = _volver(
        "resultado <- data.frame(momento = as.POSIXct("
        'c("2023-01-01 09:30:00", "2023-06-01 09:30:00"), '
        'tz = "Europe/Madrid"))'
    )
    assert _columna(salida, "momento")["tipo"] == "fecha_hora"
    assert [fila["momento"] for fila in salida["tabla"]["filas"]] == [
        "2023-01-01T09:30:00+01:00",
        "2023-06-01T09:30:00+02:00",
    ]


@pytest.mark.skipif(SIN_R, reason="sin Rscript en el equipo")
def test_posixlt_y_date_toda_vacia():
    salida = _volver(
        "d <- data.frame(x = 1:2)\n"
        'd$momento <- as.POSIXlt(c("2023-01-01 09:30:00", NA), tz = "UTC")\n'
        "d$fecha <- as.Date(c(NA, NA))\n"
        "resultado <- d"
    )
    assert _columna(salida, "momento")["tipo"] == "fecha_hora"
    assert _columna(salida, "fecha")["tipo"] == "fecha"
    assert salida["tabla"]["filas"][1]["momento"] is None
    assert salida["tabla"]["filas"][0]["fecha"] is None


@pytest.mark.skipif(SIN_R, reason="sin Rscript en el equipo")
def test_cifra_y_texto_llegan_como_antes():
    salida = _volver(
        "resultado <- list("
        'tabla = data.frame(fecha = as.Date("2023-01-01"), ventas = 10), '
        'cifra = c(total = 10), texto = "hecho")'
    )
    assert _columna(salida, "fecha")["tipo"] == "fecha"
    assert salida["cifra"] == {"total": 10.0}
    assert salida["texto"] == "hecho"


@pytest.mark.parametrize(
    "valores",
    [
        ["2023-01-01", "2023-02-30"],
        ["31/02/2026", "01/03/2026"],
        ["12/11", "05/02"],
        ["12/11/26", "05/02/26"],
        ["2023-01", "2023-02"],
        ["2023-01-01", "sin fecha"],
        ["2023-01-01", "2023-06-01 09:30:00"],
        ["2023-13-01", "2023-12-01"],
    ],
)
def test_lo_que_parece_fecha_y_no_lo_es_queda_texto(valores):
    tipo, vuelta = _tipo_y_valores_vuelta(valores, "otro")
    assert tipo == "texto"
    assert vuelta == valores


def test_fecha_clara_con_huecos_y_numero_con_pinta_de_fecha():
    tipo, vuelta = _tipo_y_valores_vuelta(
        ["2023-01-01", "NA", "", "05/02/2026"], "otro"
    )
    assert tipo == "fecha"
    assert vuelta == ["2023-01-01", None, None, "2026-02-05"]
    tipo, vuelta = _tipo_y_valores_vuelta(["20230101", "20230201"], "otro")
    assert tipo == "numero"
    assert vuelta == [20230101, 20230201]
    tipo, vuelta = _tipo_y_valores_vuelta(
        ["2023-01-01 09:30:00", "2023-06-01T10:00:00+02:00"], "otro"
    )
    assert tipo == "fecha_hora"
    assert vuelta == ["2023-01-01T09:30:00", "2023-06-01T10:00:00+02:00"]


def test_fecha_de_r_fuera_de_lo_guardable_queda_texto():
    tipo, vuelta = _tipo_y_valores_vuelta(["10000-01-01"], "fecha")
    assert tipo == "texto"
    assert vuelta == ["10000-01-01"]
    tipo, vuelta = _tipo_y_valores_vuelta(["999-01-02"], "fecha")
    assert tipo == "fecha"
    assert vuelta == ["0999-01-02"]


@pytest.mark.skipif(SIN_R, reason="sin Rscript en el equipo")
def test_aguas_abajo_filtro_y_grafico_la_tratan_como_fecha():
    salida = _volver(
        'fecha <- seq.Date(as.Date("2023-01-01"), '
        'as.Date("2024-12-01"), by = "month")\n'
        "resultado <- data.frame(fecha = fecha, "
        "ventas = seq_along(fecha) * 100)"
    )
    entradas = [
        {
            "cable": CableBanco("c1", "proyecto", "codigo", "siguiente"),
            "resultado": {"tabla": salida["tabla"]},
        }
    ]
    filtro = PiezaBanco(
        "siguiente",
        "proyecto",
        "filtrar",
        "Desde 2024",
        {"columna": "fecha", "operador": "mayor_igual", "valor": "01/01/2024"},
    )
    filtrado = ejecutar_pieza(filtro, entradas, {})
    fechas = [fila["fecha"] for fila in filtrado["tabla"]["filas"]]
    assert fechas[0] == "2024-01-01"
    assert len(fechas) == 12

    grafico = PiezaBanco(
        "siguiente",
        "proyecto",
        "grafico",
        "Ventas por mes",
        {
            "tipo_grafico": "linea",
            "columna_x": "fecha",
            "columna_y": "ventas",
        },
    )
    dibujo = ejecutar_pieza(grafico, entradas, {})
    assert dibujo["grafico"]["puntos"][0]["x"] == "2023-01-01"
    assert len(dibujo["grafico"]["puntos"]) == 24
