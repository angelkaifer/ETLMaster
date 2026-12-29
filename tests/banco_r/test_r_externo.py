"""Motor R externo: estado, control del código tocado y enlaces."""

import shutil

import pytest

from etlmaster.banco_r.r_externo import (
    MotorRscript,
    en_contenedor,
    enlace_oficial_r,
    validar_codigo_r_editado,
)
from etlmaster.servidor.entorno import en_contenedor as en_contenedor_servidor


def test_en_contenedor_es_el_del_servidor():
    assert en_contenedor is en_contenedor_servidor
    assert isinstance(en_contenedor(), bool)


def test_enlace_oficial_r_por_plataforma():
    assert enlace_oficial_r("windows").startswith("https://")
    assert "cran" in enlace_oficial_r("windows").casefold()


def test_codigo_tocado_valido_pasa():
    validar_codigo_r_editado("resultado <- list(tabla = datos)")


def test_codigo_tocado_con_sistema_se_rechaza_en_llano():
    with pytest.raises(ValueError, match="system"):
        validar_codigo_r_editado("system('ls')")


@pytest.mark.skipif(shutil.which("Rscript") is None, reason="sin Rscript en el equipo")
def test_estado_con_r_real():
    estado = MotorRscript().estado()
    assert estado["disponible"] is True
    assert "R version" in estado["version"]
