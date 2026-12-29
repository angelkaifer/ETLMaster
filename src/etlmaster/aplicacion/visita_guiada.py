"""Estado «visita guiada vista» de esta instalación.

La marca vive en la carpeta de datos de la instalación
(``Documentos/ETLMaster`` en el equipo del cliente; la de la
cuenta en modo servidor), no en el navegador: reinstalar con
datos nuevos enseña la bienvenida aunque el navegador conserve
su clave antigua, y borrar los datos del navegador no la repite
en una instalación que ya la vio. Solo se guarda que se vio,
sin ningún dato de la persona.
"""

import contextlib
import os
import tempfile
from pathlib import Path

NOMBRE_MARCA_VISITA = "visita-guiada-vista"


class _VisitaGuiada:
    def _ruta_marca_visita(self) -> Path:
        """Marca junto a los datos; sin carpeta declarada, junto a la base."""
        datos = self._datos_dir_local()
        base = datos if datos is not None else self._ruta_base_local().parent
        return base / NOMBRE_MARCA_VISITA

    def estado_visita_guiada(self) -> dict[str, bool]:
        """Si esta instalación ya vio la visita guiada."""
        try:
            return {"vista": self._ruta_marca_visita().is_file()}
        except ValueError:
            # Sin carpeta de datos ni base en archivo no hay dónde
            # guardar la marca: se declara no vista y la visita
            # saldrá; marcarlo dirá el motivo en llano.
            return {"vista": False}

    def marcar_visita_guiada_vista(self) -> dict[str, bool]:
        """Deja la marca de visita vista en los datos, entera o nada."""
        ruta = self._ruta_marca_visita()
        ruta.parent.mkdir(parents=True, exist_ok=True)
        descriptor, temporal = tempfile.mkstemp(
            dir=ruta.parent, prefix=".visita-guiada-", suffix=".tmp")
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as archivo:
                archivo.write("vista\n")
            os.replace(temporal, ruta)
        except BaseException:
            with contextlib.suppress(OSError):
                os.unlink(temporal)
            raise
        return {"vista": True}
