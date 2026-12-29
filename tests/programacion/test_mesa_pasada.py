"""Mesa de la pasada en Programar: soltar/elegir sin ruta a mano.

El programa guarda solo dónde vive el archivo soltado (lo localiza
idéntico en todo el equipo, también fuera de la carpeta personal,
y guarda su ruta completa), enseña nombre, carpeta en llano y
estado, y si se mueve o renombra dice «No se encuentra» sin traer
otro por error. Completa o nada como siempre.
"""

from pathlib import Path

import pytest

from etlmaster.aplicacion import Servicio
from etlmaster.datos.persistencia import crear_repositorio

CSV = b"producto;importe\npan;10\nleche;5\n"
CSV_NUEVO = b"producto;importe\npan;99\nleche;5\n"


@pytest.fixture
def entorno(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Servicio con una fuente archivo y casa falsa en tmp."""
    casa = tmp_path / "casa"
    (casa / "Documents" / "Ventas").mkdir(parents=True)
    fuera = tmp_path / "fuera" / "datos"
    fuera.mkdir(parents=True)
    monkeypatch.setenv("HOME", str(casa))
    # En las pruebas la búsqueda se acota a la casa falsa y a una
    # carpeta fuera de ella: la suite no recorre el disco de
    # verdad ni encuentra archivos de otras pruebas.
    monkeypatch.setattr(
        Servicio, "_raices_mesa",
        lambda self: [casa, tmp_path / "fuera"])
    repo = crear_repositorio(f"sqlite:///{tmp_path}/etlmaster.db")
    servicio = Servicio(repo)
    proyecto = servicio.crear_proyecto("Ventas", "")
    fuente = servicio.subir_fuente(
        proyecto["id"], "ventas.csv", CSV)
    yield servicio, proyecto["id"], fuente["id"], casa
    servicio.detener_programador()
    repo.cerrar()


def _mesa(servicio, proyecto_id):
    fuentes = servicio.listar_programaciones(proyecto_id)["fuentes"]
    return fuentes[0]["mesa"]


def test_sin_elegir_la_mesa_invita_y_bloquea(entorno) -> None:
    servicio, proyecto_id, _, _ = entorno
    mesa = _mesa(servicio, proyecto_id)
    assert mesa["estado"] == "sin_elegir"
    assert "no se" in mesa["texto"] and "ejecutará" in mesa["texto"]


def test_elegir_guarda_solo_donde_vive(entorno) -> None:
    servicio, proyecto_id, fuente_id, casa = entorno
    sitio = casa / "Documents" / "Ventas" / "ventas.csv"
    sitio.write_bytes(CSV)
    resultado = servicio.elegir_archivo_pasada(
        proyecto_id, fuente_id, "ventas.csv", CSV)
    assert "queda en la mesa" in resultado["mensaje"]
    mesa = _mesa(servicio, proyecto_id)
    assert mesa["estado"] == "listo"
    assert mesa["archivo"] == "ventas.csv"
    assert mesa["carpeta"] == "Documentos › Ventas"
    assert mesa["texto"] == "✓ Se traerá de aquí en cada pasada"
    assert mesa["ruta_completa"] == str(sitio)


def test_movido_no_se_encuentra_y_no_trae_otro(entorno) -> None:
    servicio, proyecto_id, fuente_id, casa = entorno
    sitio = casa / "Documents" / "Ventas" / "ventas.csv"
    sitio.write_bytes(CSV)
    servicio.elegir_archivo_pasada(
        proyecto_id, fuente_id, "ventas.csv", CSV)
    sitio.rename(casa / "Documents" / "Ventas" / "ventas2.csv")
    mesa = _mesa(servicio, proyecto_id)
    assert mesa["estado"] == "no_se_encuentra"
    assert "No se encuentra" in mesa["texto"]
    traidas, fallos, _ = servicio._traer_fuentes_pasada(proyecto_id)
    assert traidas == []
    assert any("No se encuentra" in fallo for fallo in fallos)


def test_renovado_en_el_mismo_sitio_trae_el_de_ahora(entorno) -> None:
    servicio, proyecto_id, fuente_id, casa = entorno
    sitio = casa / "Documents" / "Ventas" / "ventas.csv"
    sitio.write_bytes(CSV)
    servicio.elegir_archivo_pasada(
        proyecto_id, fuente_id, "ventas.csv", CSV)
    sitio.write_bytes(CSV_NUEVO)
    traidas, fallos, _ = servicio._traer_fuentes_pasada(proyecto_id)
    assert fallos == []
    filas = traidas[0][2]
    assert any(str(fila.get("importe")) == "99" for fila in filas)


def test_copias_identicas_no_adivina(entorno) -> None:
    servicio, proyecto_id, fuente_id, casa = entorno
    uno = casa / "Documents" / "Ventas" / "ventas.csv"
    otro = casa / "Downloads" / "ventas.csv"
    otro.parent.mkdir(parents=True)
    uno.write_bytes(CSV)
    otro.write_bytes(CSV)
    resultado = servicio.elegir_archivo_pasada(
        proyecto_id, fuente_id, "ventas.csv", CSV)
    assert resultado["necesita_elegir"] is True
    assert {c["carpeta"] for c in resultado["candidatas"]} == {
        "Documentos › Ventas", "Descargas"}
    assert _mesa(servicio, proyecto_id)["estado"] == "sin_elegir"
    elegido = servicio.elegir_archivo_pasada(
        proyecto_id, fuente_id, "ventas.csv", CSV,
        candidata=str(otro))
    assert elegido["mesa"]["carpeta"] == "Descargas"


def test_no_encontrado_en_disco_no_guarda_nada(entorno) -> None:
    servicio, proyecto_id, fuente_id, _ = entorno
    with pytest.raises(ValueError, match="No se ha localizado"):
        servicio.elegir_archivo_pasada(
            proyecto_id, fuente_id, "ventas.csv", CSV)
    assert _mesa(servicio, proyecto_id)["estado"] == "sin_elegir"


def test_tipo_distinto_no_entra_en_la_mesa(entorno) -> None:
    servicio, proyecto_id, fuente_id, casa = entorno
    (casa / "Documents" / "Ventas" / "ventas.json").write_bytes(b"[]")
    with pytest.raises(ValueError, match="mismo"):
        servicio.elegir_archivo_pasada(
            proyecto_id, fuente_id, "ventas.json", b"[]")


def _fuera(casa: Path) -> Path:
    """Carpeta fuera de la casa falsa, como otra unidad o la raíz."""
    return casa.parent / "fuera" / "datos"


def test_elegir_fuera_de_la_carpeta_personal(entorno) -> None:
    servicio, proyecto_id, fuente_id, casa = entorno
    sitio = _fuera(casa) / "ventas.csv"
    sitio.write_bytes(CSV)
    resultado = servicio.elegir_archivo_pasada(
        proyecto_id, fuente_id, "ventas.csv", CSV)
    assert "queda en la mesa" in resultado["mensaje"]
    mesa = _mesa(servicio, proyecto_id)
    assert mesa["estado"] == "listo"
    assert mesa["ruta_completa"] == str(sitio)
    assert mesa["carpeta"] == "fuera › datos"


def test_fuera_renovado_trae_el_de_ahora(entorno) -> None:
    servicio, proyecto_id, fuente_id, casa = entorno
    sitio = _fuera(casa) / "ventas.csv"
    sitio.write_bytes(CSV)
    servicio.elegir_archivo_pasada(
        proyecto_id, fuente_id, "ventas.csv", CSV)
    sitio.write_bytes(CSV_NUEVO)
    traidas, fallos, _ = servicio._traer_fuentes_pasada(proyecto_id)
    assert fallos == []
    filas = traidas[0][2]
    assert any(str(fila.get("importe")) == "99" for fila in filas)


def test_fuera_movido_no_trae_la_copia_de_otro_sitio(entorno) -> None:
    servicio, proyecto_id, fuente_id, casa = entorno
    sitio = _fuera(casa) / "ventas.csv"
    sitio.write_bytes(CSV)
    servicio.elegir_archivo_pasada(
        proyecto_id, fuente_id, "ventas.csv", CSV)
    sitio.rename(_fuera(casa) / "ventas-enero.csv")
    # Una copia idéntica en otro sitio no se trae por error.
    (casa / "Documents" / "Ventas" / "ventas.csv").write_bytes(CSV)
    mesa = _mesa(servicio, proyecto_id)
    assert mesa["estado"] == "no_se_encuentra"
    assert "No se encuentra" in mesa["texto"]
    traidas, fallos, _ = servicio._traer_fuentes_pasada(proyecto_id)
    assert traidas == []
    assert any("No se encuentra" in fallo for fallo in fallos)


def test_copias_dentro_y_fuera_no_adivina(entorno) -> None:
    servicio, proyecto_id, fuente_id, casa = entorno
    dentro = casa / "Documents" / "Ventas" / "ventas.csv"
    fuera = _fuera(casa) / "ventas.csv"
    dentro.write_bytes(CSV)
    fuera.write_bytes(CSV)
    resultado = servicio.elegir_archivo_pasada(
        proyecto_id, fuente_id, "ventas.csv", CSV)
    assert resultado["necesita_elegir"] is True
    carpetas = [c["carpeta"] for c in resultado["candidatas"]]
    assert len(set(carpetas)) == len(carpetas) == 2
    assert _mesa(servicio, proyecto_id)["estado"] == "sin_elegir"
    elegido = servicio.elegir_archivo_pasada(
        proyecto_id, fuente_id, "ventas.csv", CSV,
        candidata=str(fuera))
    assert elegido["mesa"]["ruta_completa"] == str(fuera)


def test_candidatas_que_se_llamarian_igual_se_distinguen(
        entorno) -> None:
    servicio, proyecto_id, fuente_id, casa = entorno
    uno = casa.parent / "fuera" / "a" / "datos" / "ventas.csv"
    otro = casa / "a" / "datos" / "ventas.csv"
    uno.parent.mkdir(parents=True)
    otro.parent.mkdir(parents=True)
    uno.write_bytes(CSV)
    otro.write_bytes(CSV)
    resultado = servicio.elegir_archivo_pasada(
        proyecto_id, fuente_id, "ventas.csv", CSV)
    carpetas = [c["carpeta"] for c in resultado["candidatas"]]
    assert len(set(carpetas)) == 2
    assert any("fuera" in carpeta for carpeta in carpetas)


def test_carpeta_llana_otra_unidad_y_red(entorno) -> None:
    servicio, _, _, _ = entorno
    assert servicio._carpeta_llana(
        "D:\\Datos\\Ventas\\ventas.csv") == "D: › Datos › Ventas"
    assert servicio._carpeta_llana(
        "\\\\servidor\\ventas\\enero\\ventas.csv"
    ) == "\\\\servidor\\ventas › enero"
    assert servicio._carpeta_llana("/ventas.csv") == \
        "la raíz del equipo"


def test_busqueda_agotada_no_guarda_a_ciegas(
        entorno, monkeypatch: pytest.MonkeyPatch) -> None:
    servicio, proyecto_id, fuente_id, casa = entorno
    sitio = casa / "ventas.csv"
    sitio.write_bytes(CSV)
    monkeypatch.setattr(Servicio, "_MESA_CARPETAS_MAX", 1)
    resultado = servicio.elegir_archivo_pasada(
        proyecto_id, fuente_id, "ventas.csv", CSV)
    # Lo localizado se confirma tocando su carpeta; sin tocar,
    # nada queda guardado.
    assert resultado["necesita_elegir"] is True
    assert "no ha terminado de recorrer" in resultado["mensaje"]
    assert _mesa(servicio, proyecto_id)["estado"] == "sin_elegir"
    elegido = servicio.elegir_archivo_pasada(
        proyecto_id, fuente_id, "ventas.csv", CSV,
        candidata=resultado["candidatas"][0]["ruta"])
    assert elegido["mesa"]["estado"] == "listo"


def _enlace(enlace: Path, destino: Path) -> None:
    try:
        enlace.symlink_to(destino)
    except OSError:
        pytest.skip("este equipo no deja crear enlaces")


def test_enlace_fuera_del_perfil_no_entra_ni_apunta_a_otro(
        entorno) -> None:
    servicio, proyecto_id, fuente_id, casa = entorno
    real = _fuera(casa) / "ventas.csv"
    real.write_bytes(CSV)
    carpeta_enlace = casa.parent / "fuera" / "enlace"
    carpeta_enlace.mkdir(parents=True)
    enlace = carpeta_enlace / "ventas.csv"
    _enlace(enlace, real)
    # Entra el archivo de verdad, nunca la ruta del enlace.
    servicio.elegir_archivo_pasada(
        proyecto_id, fuente_id, "ventas.csv", CSV)
    mesa = _mesa(servicio, proyecto_id)
    assert mesa["estado"] == "listo"
    assert mesa["ruta_completa"] == str(real)
    # Reapuntar el enlace a otro archivo no cambia lo traído.
    otro = casa.parent / "fuera" / "otro.csv"
    otro.write_bytes(CSV_NUEVO)
    enlace.unlink()
    _enlace(enlace, otro)
    traidas, fallos, _ = servicio._traer_fuentes_pasada(proyecto_id)
    assert fallos == []
    filas = traidas[0][2]
    assert any(str(fila.get("importe")) == "10" for fila in filas)
    assert not any(
        str(fila.get("importe")) == "99" for fila in filas)


def test_solo_enlace_no_se_guarda_y_sustituido_no_se_trae(
        entorno) -> None:
    servicio, proyecto_id, fuente_id, casa = entorno
    oculto = casa.parent / "oculto"
    oculto.mkdir(parents=True)
    real = oculto / "ventas.csv"
    real.write_bytes(CSV)
    enlace = _fuera(casa) / "ventas.csv"
    _enlace(enlace, real)
    # Solo consta el enlace en lo recorrido: no se guarda su ruta.
    with pytest.raises(ValueError, match="No se ha localizado"):
        servicio.elegir_archivo_pasada(
            proyecto_id, fuente_id, "ventas.csv", CSV)
    assert _mesa(servicio, proyecto_id)["estado"] == "sin_elegir"
    with pytest.raises(ValueError, match="enlace"):
        servicio.elegir_archivo_pasada(
            proyecto_id, fuente_id, "ventas.csv", CSV,
            candidata=str(enlace))
    with pytest.raises(ValueError, match="enlace"):
        servicio.declarar_ruta_vigilada(
            proyecto_id, fuente_id, str(enlace))
    # Guardado el de verdad y sustituido después por un enlace
    # reapuntado a otro archivo, la pasada no trae ese otro.
    enlace.unlink()
    enlace.write_bytes(CSV)
    servicio.elegir_archivo_pasada(
        proyecto_id, fuente_id, "ventas.csv", CSV)
    otro = oculto / "otro.csv"
    otro.write_bytes(CSV_NUEVO)
    enlace.unlink()
    _enlace(enlace, otro)
    assert _mesa(servicio, proyecto_id)["estado"] == \
        "no_se_encuentra"
    traidas, fallos, _ = servicio._traer_fuentes_pasada(proyecto_id)
    assert traidas == []
    assert any("enlace" in fallo for fallo in fallos)


def test_red_sin_letra_es_raiz_de_busqueda(
        entorno, monkeypatch: pytest.MonkeyPatch) -> None:
    servicio, proyecto_id, fuente_id, _ = entorno
    from etlmaster.aplicacion.rutas import _Rutas
    assert Servicio._recurso_red_desde_clave(
        "##servidor#ventas") == "\\\\servidor\\ventas"
    assert Servicio._recurso_red_desde_clave("C") is None
    assert Servicio._recurso_red_desde_clave("##servidor") is None
    monkeypatch.setattr(
        Servicio, "_raices_red_mesa",
        lambda self: [Path("\\\\servidor\\ventas")])
    assert Path("\\\\servidor\\ventas") in \
        _Rutas._raices_mesa(servicio)
    # Si aun así no se localiza, el aviso declara lo de red sin
    # decir que el archivo no está.
    with pytest.raises(ValueError) as error:
        servicio.elegir_archivo_pasada(
            proyecto_id, fuente_id, "ventas.csv", CSV)
    assert "red sin letra de unidad" in str(error.value)
    assert "sigue ahí" not in str(error.value)


def test_etiqueta_completa_raiz_y_carpeta_personal(
        entorno) -> None:
    servicio, _, _, casa = entorno
    en_raiz = servicio._carpeta_llana(
        "/datos/ventas.csv", completa=True)
    en_personal = servicio._carpeta_llana(
        str(casa / "datos" / "ventas.csv"), completa=True)
    assert en_raiz == "la raíz del equipo › datos"
    assert en_personal == "tu carpeta personal › datos"
    assert en_raiz != en_personal
    # En corto, la mesa se sigue viendo igual.
    assert servicio._carpeta_llana("/datos/ventas.csv") == "datos"
    assert servicio._carpeta_llana(
        str(casa / "datos" / "ventas.csv")) == "datos"
