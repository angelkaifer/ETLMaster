"""Pruebas de la compatibilidad de definiciones guardadas entre bancos."""

from etlmaster.aplicacion.compatibilidad import (
    migrar_definicion,
    origen_de,
    revertir_definicion,
)


def test_pieza_de_calculo_migra_al_banco_r_y_revierte():
    migradas = migrar_definicion("trabajo", "buscar_parecidos", {"columna": "nombre"})
    assert len(migradas) == 1
    assert migradas[0]["banco"] == "r"
    assert migradas[0]["migrada"] is True
    assert origen_de(migradas[0]["parametros"]) == {
        "banco": "trabajo",
        "id": "buscar_parecidos",
        "parametros": {"columna": "nombre"},
    }
    assert revertir_definicion(migradas[0]) == {
        "banco": "trabajo",
        "id": "buscar_parecidos",
        "parametros": {"columna": "nombre"},
    }


def test_calculadora_se_queda_en_trabajo_intacta():
    migradas = migrar_definicion("trabajo", "calculadora", {"expresion": "1"})
    assert migradas == [
        {
            "banco": "trabajo",
            "id": "calculadora",
            "parametros": {"expresion": "1"},
            "migrada": False,
            "aviso": None,
        }
    ]
