"""Pruebas de la asistencia del lienzo, el panel de datos y el código Python."""

import pytest

from etlmaster.trabajo.asistencia import (
    aplicar_deduccion,
    deducir_desde_ejemplos,
    sugerir_siguiente,
)
from etlmaster.trabajo.codigo_python import validar_codigo_python
from etlmaster.trabajo.panel_datos import consultar_panel, preparar_fuente
from fabricas import hacer_tabla, tabla_ventas


def test_deducir_columna_desde_ejemplos():
    tabla = hacer_tabla(
        [("nombre", "texto"), ("apellido", "texto")],
        [
            {"nombre": "Lucía", "apellido": "Fernández"},
            {"nombre": "Marcos", "apellido": "Ruiz"},
        ],
    )
    deduccion = deducir_desde_ejemplos(
        tabla.nombres(),
        list(tabla.filas),
        [
            {"fila": 0, "valor": "Lucía Fernández"},
            {"fila": 1, "valor": "Marcos Ruiz"},
        ],
    )
    assert deduccion["accion"] == "concatenar"
    assert aplicar_deduccion(deduccion, {"nombre": "Ana", "apellido": "Gil"}) == "Ana Gil"


def test_sugerir_siguiente_sobre_ventas_sucias():
    sugerencias = sugerir_siguiente(tabla_ventas())
    assert sugerencias
    assert sugerencias[0]["accion"] == "rellenar_vacios"
    assert "cliente" in sugerencias[0]["motivo"]


def test_panel_busca_sin_acentos_y_cuenta_errores():
    tabla = tabla_ventas()
    datos = preparar_fuente(tabla.columnas, list(tabla.filas))
    pagina = consultar_panel(datos, limite=2)
    assert pagina["total"] == 5
    assert pagina["total_general"] == 5
    assert pagina["total_filas_error"] == 1
    assert len(pagina["filas"]) == 2
    buscado = consultar_panel(datos, limite=10, buscar="lucia")
    assert buscado["total"] == 1
    assert buscado["filas"][0]["cliente"] == " Lucía "


def test_codigo_python_valida_sin_ejecutar():
    validar_codigo_python("resultado = datos")
    with pytest.raises(ValueError, match="no se ha ejecutado"):
        validar_codigo_python("import os\nresultado = datos")
