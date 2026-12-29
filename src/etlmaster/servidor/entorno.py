"""Entorno donde corre el programa: contenedor o equipo del usuario."""

import os
from pathlib import Path


def en_contenedor() -> bool:
    """True si la app corre dentro de un contenedor (Docker o similar).

    Dentro de un contenedor la app no puede instalar nada en el sistema
    del usuario que abre el navegador: el aviso permanente de que
    falta R lleva el enlace oficial de CRAN y «Comprobar R», y en
    Docker se explica el camino bueno (abrir ETLMaster en tu equipo) en vez de
    prometer lo imposible o devolver pasos de apt que el usuario sin
    privilegios del contenedor ni siquiera puede seguir.
    La imagen Docker lo declara con ``ETLMASTER_EN_CONTENEDOR=1``; sin
    esa variable se miran las marcas habituales del entorno.
    """
    declarado = os.environ.get("ETLMASTER_EN_CONTENEDOR", "").strip().lower()
    if declarado in ("1", "true", "si", "sí"):
        return True
    if declarado in ("0", "false", "no"):
        return False
    if Path("/.dockerenv").exists() or Path("/run/.containerenv").exists():
        return True
    try:
        cgroup = Path("/proc/1/cgroup").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    return any(marca in cgroup for marca in ("docker", "containerd", "kubepods", "lxc"))


def sin_ventana_consola() -> dict[str, int]:
    """Argumentos para lanzar un proceso hijo sin ventana de consola.

    En Windows el programa instalado es un ejecutable gráfico
    (sin consola propia): cada hijo de consola que lance
    —Rscript al detectar o calcular, ``taskkill``, PowerShell
    del aviso, el pip del extra Parquet— abriría su ventana
    cmd un instante si no lleva ``CREATE_NO_WINDOW``. Fuera de
    Windows no hace falta nada y se devuelve vacío, para poder
    desempaquetarlo en cualquier ``subprocess.run``/``Popen``.
    """
    import subprocess
    import sys

    if sys.platform == "win32":
        return {"creationflags": getattr(
            subprocess, "CREATE_NO_WINDOW", 0x08000000)}
    return {}
