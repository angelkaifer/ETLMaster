"""Ningún proceso hijo abre ventana de consola en Windows.

Todo proceso que lanza el programa lleva ``CREATE_NO_WINDOW``
en Windows, y ningún argumento nuevo fuera de Windows. El
barrido es por AST sobre el código fuente: cada llamada a
``subprocess.run``/``Popen`` (y a los ejecutores inyectables que
los sustituyen) desempaqueta el ayudante sin ventana.
"""

import ast
import subprocess
import sys
from pathlib import Path

import pytest

from etlmaster.servidor.entorno import sin_ventana_consola

RAIZ = Path(__file__).resolve().parents[2]
ARCHIVOS_PROGRAMA = [
    "src/etlmaster/banco_r/motor_deteccion.py",
    "src/etlmaster/trabajo/codigo_python.py",
    "src/etlmaster/programacion/notificaciones.py",
    "src/etlmaster/entrada/parquet_opcional.py",
]
# Ejecutores inyectables que por defecto son subprocess.run.
INYECTABLES = {"ejecutar", "self._lanzador"}


def _llamadas_sin_ayudante(
        ruta: Path, inyectables: bool = True) -> list[int]:
    """Líneas de lanzamientos que no desempaquetan el ayudante."""
    arbol = ast.parse(ruta.read_text(encoding="utf-8"))
    malas = []
    for nodo in ast.walk(arbol):
        if not isinstance(nodo, ast.Call):
            continue
        func = nodo.func
        es_subprocess = (
            isinstance(func, ast.Attribute)
            and isinstance(func.value, ast.Name)
            and func.value.id == "subprocess"
            and func.attr in ("run", "Popen", "call", "check_output")
        )
        nombre = ast.unparse(func)
        if not (es_subprocess
                or (inyectables and nombre in INYECTABLES)):
            continue
        ayudantes = {
            ast.unparse(palabra.value)
            for palabra in nodo.keywords if palabra.arg is None
        }
        if not any("sin_ventana_consola()" in a for a in ayudantes):
            malas.append(nodo.lineno)
    return malas


def test_programa_todo_hijo_sin_ventana() -> None:
    """R, taskkill, código Python, aviso y Parquet."""
    for relativo in ARCHIVOS_PROGRAMA:
        malas = _llamadas_sin_ayudante(RAIZ / relativo)
        assert malas == [], f"{relativo}: líneas {malas}"


def test_ningun_otro_lanzamiento_en_el_programa() -> None:
    """Barrido entero: no queda otro subprocess en src/."""
    for ruta in sorted((RAIZ / "src").rglob("*.py")):
        # Los inyectables solo se vigilan en sus dos archivos:
        # «ejecutar» es también nombre local en otros módulos.
        malas = _llamadas_sin_ayudante(ruta, inyectables=False)
        assert malas == [], f"{ruta.relative_to(RAIZ)}: {malas}"


def test_ayudante_solo_en_windows(
        monkeypatch: pytest.MonkeyPatch) -> None:
    """En Windows, CREATE_NO_WINDOW; fuera, ningún argumento."""
    monkeypatch.setattr(sys, "platform", "win32")
    esperado = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    assert sin_ventana_consola() == {"creationflags": esperado}
    monkeypatch.setattr(sys, "platform", "linux")
    assert sin_ventana_consola() == {}
