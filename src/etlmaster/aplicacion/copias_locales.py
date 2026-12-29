"""Copia de seguridad de este equipo y su restauración.

La copia local se hace, se prueba y se restaura sin tocar lo
vivo si algo no cuadra; la automática perezosa avisa de su
estado en Ajustes.
"""

import contextlib
import json
from datetime import UTC, datetime
from pathlib import Path

from etlmaster.datos.registro import limpiar_texto_registro
from etlmaster.servidor import copias as copias_mod

from .comun import _con_cerrojo


class _CopiasLocales:
    def _ruta_base_local(self) -> Path:
        """Archivo SQLite local o error llano si no hay copia fiel."""
        motor = getattr(self.repo, "motor", None)
        url = getattr(motor, "url", None)
        ruta_base = getattr(url, "database", None)
        if (url is None or not str(url).startswith("sqlite")
                or not ruta_base or ruta_base == ":memory:"):
            raise ValueError(
                "La copia local necesita la base de datos en un "
                "archivo de este equipo; así no se puede hacer "
                "una copia fiel y no se ha hecho ninguna.")
        return Path(ruta_base)

    def _datos_dir_local(self) -> Path | None:
        """Carpeta de datos declarada, sin inventar la del home en tests."""
        if self.datos_dir is not None:
            return self.datos_dir
        from etlmaster.servidor.config import obtener_config

        configurado = obtener_config().datos_dir
        return Path(configurado).expanduser() if configurado else None

    def _carpeta_copias_local(self) -> Path:
        """Dónde viven automáticas y estado en local.

        En la carpeta de datos de la app (``copias/``, excluida
        de la propia copia); sin carpeta de datos declarada,
        junto a la base, para que el destino limpio y el
        equipo de la persona se comporten igual sin tocar el home.
        """
        datos = self._datos_dir_local()
        base = datos if datos is not None else self._ruta_base_local().parent
        return copias_mod.asegurar_carpeta_copias(base / "copias")

    def _proteger_local(self) -> None:
        """Permisos mínimos en base y carpeta de datos (best-effort)."""
        with contextlib.suppress(Exception):
            copias_mod.proteger(self._ruta_base_local())
        datos = self._datos_dir_local()
        if datos is not None and datos.is_dir():
            copias_mod.proteger(datos)

    def copia_local(self) -> bytes:
        """Copia descargable en local sin cuentas, firmada.

        Mismo ZIP que la de cuenta (manifiesto «este equipo» con
        contenido y huellas, base por API de copia SQLite
        consistente, datos sin token de Google, R, Parquet,
        instaladores ni copias automáticas). Sin cifrar, con el
        aviso llano en la tarjeta y en el manifiesto.
        """
        if self.modo_servidor:
            raise ValueError(
                "En modo servidor la copia es la de tu cuenta, "
                "desde «Tu cuenta y tu copia».")
        try:
            datos = self._copia_local_zip()
        except Exception as error:
            self._hecho_registro_seguro(
                "copia_descargada",
                "La copia de seguridad no se pudo hacer: "
                + copias_mod.motivo_llano(error),
                resultado="fallo",
                detalle={"motivo": limpiar_texto_registro(
                    str(error), 300)})
            raise
        self._hecho_registro_seguro(
            "copia_descargada",
            "Copia de seguridad hecha y descargada (este equipo).")
        with contextlib.suppress(Exception):
            copias_mod.guardar_estado(
                self._carpeta_copias_local(),
                {"ultima_manual": self._ahora().isoformat()})
        return datos

    def _copia_local_zip(self) -> bytes:
        from etlmaster import __version__
        from etlmaster.servidor.servidor import _excluido_de_copia

        self._proteger_local()
        manifiesto = {
            "formato": "etlmaster-copia-cuenta",
            "version_formato": 1,
            "version_app": __version__,
            "cuenta_id": None,
            "correo": "este equipo",
            "creada_en": self._ahora().astimezone(UTC).isoformat(),
            "registro": {
                "viaja": True,
                "declaracion": (
                    "El registro de tus proyectos viaja en esta "
                    "copia y vuelve tal cual al restaurarla."),
            },
            "avisos": {
                "viajan": True,
                "declaracion": (
                    "Los avisos de tus proyectos viajan en esta "
                    "copia de este equipo."),
            },
        }
        return copias_mod.construir_zip_copia(
            self._ruta_base_local(), self._datos_dir_local(),
            manifiesto, _excluido_de_copia)

    def estado_copia_local(
        self, *, automatica_si_toca: bool = True,
    ) -> dict:
        """Estado verdadero de la copia local para Ajustes.

        Al abrir la app la interfaz pide este estado sin bloquear
        el trabajo; si la última automática supera 24 h se hace
        en ese momento. Con la aplicación cerrada
        no se promete nada y la tarjeta lo declara.
        """
        if self.modo_servidor:
            raise ValueError(
                "En modo servidor el estado de la copia es el "
                "de tu cuenta.")
        if automatica_si_toca:
            self.copia_automatica_local_si_toca()
        datos = self._datos_dir_local()
        donde = (
            "en la carpeta de copias de la carpeta de datos de "
            "ETLMaster, en este equipo" if datos is not None else
            "en la carpeta «copias» junto a tus datos, en este equipo")
        return copias_mod.payload_estado(
            self._carpeta_copias_local(), donde=donde)

    def copia_automatica_local_si_toca(self) -> dict:
        """Automática perezosa local, firmada «este equipo»."""
        if self.modo_servidor:
            raise ValueError(
                "En modo servidor la copia automática es la de "
                "tu cuenta.")
        carpeta = self._carpeta_copias_local()
        ahora = self._ahora()
        if not copias_mod.toca_automatica(
                copias_mod.leer_estado(carpeta), ahora):
            return {"hecha": False, "tocaba": False}
        if self._ejecuciones_en_curso or self._actualizaciones_en_curso:
            # Consistente igualmente por API SQLite, pero no se
            # mezcla con trabajo en curso: se declara y la
            # próxima apertura lo reintenta.
            return {"hecha": False, "tocaba": True,
                    "fallo": "hay trabajo en curso; se hará al "
                             "volver a abrir ETLMaster."}

        def registrar(bien: bool, motivo: str) -> None:
            if bien:
                self._hecho_registro_seguro(
                    "copia_hecha",
                    "Copia de seguridad automática hecha al abrir "
                    "ETLMaster (la anterior tenía más de 24 horas).",
                    detalle={"automatica": True})
            else:
                self._hecho_registro_seguro(
                    "copia_hecha",
                    "La copia automática no se pudo hacer: " + motivo,
                    resultado="fallo",
                    detalle={"automatica": True, "motivo": motivo})

        return copias_mod.hacer_automatica_si_toca(
            carpeta, self._copia_local_zip, ahora,
            registrar=registrar)

    def probar_restauracion_local(
        self, contenido: bytes, *, max_bytes: int,
    ) -> dict:
        """Prueba una copia local sin tocar lo vivo.

        Misma validación que restaurar, temporal limpio borrado
        siempre, cuentas declaradas contrastadas y fecha de la
        prueba guardada para la tarjeta. Éxito o fallo firmados
        «este equipo»; si está dañada, lo vivo queda intacto.
        """
        if self.modo_servidor:
            raise ValueError(
                "En modo servidor la prueba es la de la copia "
                "de tu cuenta.")
        from etlmaster.servidor.servidor import probar_copia_contenido

        try:
            resultado = probar_copia_contenido(
                contenido, max_bytes=max_bytes,
                correo_esperado=None)
        except Exception as error:
            self._hecho_registro_seguro(
                "copia_probada",
                "La prueba de restauración no ha pasado: "
                + copias_mod.motivo_llano(error),
                resultado="fallo",
                detalle={"motivo": limpiar_texto_registro(
                    str(error), 300)})
            raise
        self._hecho_registro_seguro(
            "copia_probada",
            "Restauración probada sin tocar lo vivo: la copia"
            + (f" del {resultado['creada_en']}"
               if resultado.get("creada_en") else "")
            + f" se abre con {resultado['proyectos']} "
            f"proyecto(s) y {resultado['paneles']} panel(es).")
        with contextlib.suppress(Exception):
            copias_mod.guardar_estado(
                self._carpeta_copias_local(),
                {"ultima_prueba": self._ahora().isoformat()})
        return resultado

    @_con_cerrojo
    def restaurar_copia_local(
        self, contenido: bytes, *, max_bytes: int,
    ) -> dict:
        """Restaura una copia local sobre lo vivo, validada entera antes.

        Misma validación que en servidor (manifiesto, «este
        equipo», rutas, tamaño, huellas y base abierta de verdad
        en staging) sin tocar nada si algo falla. Al sustituir:
        programador parado, base y datos apartados como red de
        seguridad, lo que no viaja (token de Google, R, Parquet,
        copias automáticas y estado) preservado, y si el servicio
        no arranca sobre lo restaurado se vuelve a lo anterior
        entero. La confirmación que enseña qué se sustituye la
        pide la interfaz antes de llamar.
        """
        if self.modo_servidor:
            raise ValueError(
                "En modo servidor se restaura la copia de tu "
                "cuenta, desde «Tu cuenta y tu copia».")
        if self._ejecuciones_en_curso or self._actualizaciones_en_curso:
            raise ValueError(
                "Se está ejecutando o actualizando algo: espera a "
                "que termine para restaurar la copia. No se ha "
                "tocado nada.")
        try:
            resultado = self._restaurar_copia_local_validada(
                contenido, max_bytes=max_bytes)
        except Exception as error:
            self._hecho_registro_seguro(
                "copia_restaurada",
                "La restauración no se ha hecho: "
                + copias_mod.motivo_llano(error),
                resultado="fallo",
                detalle={"motivo": limpiar_texto_registro(
                    str(error), 300)})
            raise
        texto = (
            "Copia de seguridad restaurada"
            + (f" (copia del {resultado.get('creada_en')})"
               if resultado.get("creada_en") else "")
            + f": {resultado.get('proyectos', 0)} proyecto(s).")
        self._hecho_registro_seguro("copia_restaurada", texto)
        with contextlib.suppress(Exception):
            copias_mod.guardar_estado(
                self._carpeta_copias_local(),
                {"ultima_restauracion": self._ahora().isoformat()})
        resultado["reconectar"] = copias_mod.DECLARACION_RECONECTAR
        resultado["mensaje"] = (
            "Copia restaurada. " + copias_mod.DECLARACION_RECONECTAR)
        return resultado

    def _restaurar_copia_local_validada(
        self, contenido: bytes, *, max_bytes: int,
    ) -> dict:
        import os
        import shutil

        from etlmaster.datos.persistencia import crear_repositorio
        from etlmaster.servidor.servidor import (
            _PRESERVADOS_RESTAURAR,
            GestorServidor,
            _archivos_datos_admitidos,
            _excluido_de_copia,
        )

        ruta_base = self._ruta_base_local()
        datos_dir = self._datos_dir_local()
        archivo, nombres, manifiesto, _recreada = (
            GestorServidor._abrir_copia_validada(
                contenido, max_bytes=max_bytes,
                correo_esperado=None))
        carpeta_estado = self._carpeta_copias_local()
        staging = carpeta_estado / ".restaurando"
        if staging.exists():
            shutil.rmtree(staging)
        try:
            staging.mkdir(parents=True)
        except OSError:
            raise ValueError(
                "No se puede restaurar ahora: la carpeta de copias "
                "no se puede usar como carpeta; revisa que en su "
                "sitio no haya otra cosa. No se ha tocado nada."
            ) from None
        copias_mod.proteger(staging)
        programador_vivo = bool(
            self._hilo_programador is not None
            and self._hilo_programador.is_alive())
        try:
            (staging / "etlmaster.db").write_bytes(
                archivo.read("etlmaster.db"))
            GestorServidor._validar_base_copia(staging / "etlmaster.db")
            # Contenido declarado: restaurar valida igual
            # que probar, entero y antes de tocar nada vivo.
            motivo = copias_mod.verificar_contenido_declarado(
                manifiesto, staging / "etlmaster.db",
                _archivos_datos_admitidos(nombres))
            if motivo:
                raise ValueError(motivo)
            datos_nuevos = staging / "datos"
            datos_nuevos.mkdir()
            if datos_dir is not None:
                raiz_datos = datos_nuevos.resolve()
                for nombre in nombres:
                    if not nombre.startswith("datos/") or nombre.endswith("/"):
                        continue
                    relativa = Path(
                        *nombre.removeprefix("datos/").split("/"))
                    if _excluido_de_copia(relativa):
                        continue
                    destino = datos_nuevos / relativa
                    if raiz_datos not in destino.resolve().parents:
                        raise ValueError(
                            "La copia contiene rutas no admitidas.")
                    destino.parent.mkdir(parents=True, exist_ok=True)
                    with destino.open("xb") as salida:
                        salida.write(archivo.read(nombre))
            # El registro no retrocede (como el central en
            # servidor): los hechos posteriores a la copia que
            # ya ocurrieron en lo vivo se conservan y se
            # reinsertan tras restaurar, sin duplicar.
            hechos_posteriores = []
            creada_en = manifiesto.get("creada_en") or ""
            with contextlib.suppress(Exception):
                import sqlite3 as _sqlite3

                conexion_viva = _sqlite3.connect(
                    f"file:{ruta_base}?mode=ro", uri=True)
                conexion_viva.row_factory = _sqlite3.Row
                try:
                    hechos_posteriores = [
                        dict(fila) for fila in conexion_viva.execute(
                            "SELECT fecha, actor_tipo, "
                            "actor_cuenta_id, actor_correo, "
                            "actor_rol, tipo, texto, proyecto_id, "
                            "panel_id, resultado, detalle_json "
                            "FROM registro WHERE fecha >= ? "
                            "ORDER BY id", (creada_en,))]
                finally:
                    conexion_viva.close()
            # Sustitución con red de seguridad, como en servidor.
            anterior = staging / "base-anterior.db"
            datos_anteriores = staging / "datos-anteriores"
            preservados = staging / "preservados"
            preservados.mkdir()
            self.detener_programador()
            self.suspendido = True
            repo_anterior = self.repo
            base_reemplazada = False
            datos_apartados = False
            datos_nuevos_puestos = False
            try:
                repo_anterior.cerrar()
                if ruta_base.exists():
                    shutil.copy2(ruta_base, anterior)
                if (datos_dir is not None and datos_dir.exists()
                        and not datos_dir.is_symlink()):
                    for nombre_preservado in (
                            "google_token.json", *_PRESERVADOS_RESTAURAR):
                        if (nombre_preservado == "copias"
                                and carpeta_estado.parent == datos_dir):
                            # Se queda donde está: el staging de
                            # esta restauración vive dentro.
                            continue
                        origen = datos_dir / nombre_preservado
                        if origen.exists() or origen.is_symlink():
                            shutil.move(
                                str(origen),
                                str(preservados / nombre_preservado))
                    # La carpeta de copias puede vivir dentro de
                    # datos: si staging está dentro, no se aparta
                    # la carpeta entera (se llevaría el staging).
                    if carpeta_estado.parent == datos_dir:
                        for hijo in list(datos_dir.iterdir()):
                            if hijo.name in ("copias",):
                                continue
                            destino_hijo = datos_anteriores / hijo.name
                            datos_anteriores.mkdir(exist_ok=True)
                            shutil.move(str(hijo), str(destino_hijo))
                        datos_apartados = True
                    else:
                        shutil.move(str(datos_dir), str(datos_anteriores))
                        datos_apartados = True
                os.replace(staging / "etlmaster.db", ruta_base)
                base_reemplazada = True
                for sufijo in ("-wal", "-shm"):
                    Path(f"{ruta_base}{sufijo}").unlink(missing_ok=True)
                copias_mod.proteger(ruta_base)
                if datos_dir is not None:
                    if carpeta_estado.parent == datos_dir:
                        for hijo in list(datos_nuevos.iterdir()):
                            shutil.move(
                                str(hijo), str(datos_dir / hijo.name))
                    else:
                        shutil.move(str(datos_nuevos), str(datos_dir))
                    datos_nuevos_puestos = True
                    for preservado in list(preservados.iterdir()):
                        destino = datos_dir / preservado.name
                        if destino.exists() or destino.is_symlink():
                            if destino.is_dir() and not destino.is_symlink():
                                shutil.rmtree(destino)
                            else:
                                destino.unlink()
                        shutil.move(str(preservado), str(destino))
                    if (datos_dir / "google_token.json").is_file():
                        copias_mod.proteger(
                            datos_dir / "google_token.json")
                    copias_mod.proteger(datos_dir)
                self.repo = crear_repositorio(f"sqlite:///{ruta_base}")
                proyectos = len(self.repo.listar_proyectos())
                if hechos_posteriores:
                    existentes = {
                        (h["fecha"].isoformat()
                         if hasattr(h.get("fecha"), "isoformat")
                         else h.get("fecha"),
                         h.get("tipo"), h.get("texto"))
                        for h in self.repo.listar_registro(
                            limite=100000)}
                    for hecho in hechos_posteriores:
                        clave_hecho = (
                            hecho.get("fecha"), hecho.get("tipo"),
                            hecho.get("texto"))
                        if clave_hecho in existentes:
                            continue
                        with contextlib.suppress(Exception):
                            detalle_hecho = json.loads(
                                hecho.pop("detalle_json", "{}")
                                or "{}")
                            hecho["detalle"] = (
                                detalle_hecho if isinstance(
                                    detalle_hecho, dict) else {})
                            hecho["fecha"] = datetime.fromisoformat(
                                hecho["fecha"])
                            self.repo.guardar_hecho_registro(hecho)
                self._cache_cargas.clear()
                self._cache_panel.clear()
                self._ultima_actualizacion.clear()
            except Exception:
                # Detalle técnico al registro del proceso, nunca
                # a la pantalla: la persona ve el llano de abajo.
                import logging
                import traceback

                logging.getLogger(__name__).warning(
                    "Restaurar copia local falló a mitad:\n%s",
                    traceback.format_exc())
                # Volver a lo anterior entero: base, datos y repo.
                with contextlib.suppress(Exception):
                    self.repo.cerrar()
                try:
                    if datos_dir is not None and datos_nuevos_puestos:
                        if carpeta_estado.parent == datos_dir:
                            for hijo in list(datos_dir.iterdir()):
                                if hijo.name == "copias":
                                    continue
                                if hijo.is_dir() and not hijo.is_symlink():
                                    shutil.rmtree(hijo)
                                else:
                                    hijo.unlink()
                        elif datos_dir.exists():
                            shutil.rmtree(datos_dir)
                    if datos_dir is not None and datos_apartados \
                            and datos_anteriores.exists():
                        if carpeta_estado.parent == datos_dir:
                            datos_dir.mkdir(parents=True, exist_ok=True)
                            for hijo in list(datos_anteriores.iterdir()):
                                shutil.move(
                                    str(hijo), str(datos_dir / hijo.name))
                        else:
                            shutil.move(
                                str(datos_anteriores), str(datos_dir))
                    if datos_dir is not None and datos_dir.exists():
                        for preservado in list(preservados.iterdir()):
                            destino = datos_dir / preservado.name
                            if destino.exists() or destino.is_symlink():
                                if destino.is_dir() \
                                        and not destino.is_symlink():
                                    shutil.rmtree(destino)
                                else:
                                    destino.unlink()
                            shutil.move(str(preservado), str(destino))
                    if base_reemplazada and anterior.exists():
                        shutil.copy2(anterior, ruta_base)
                        for sufijo in ("-wal", "-shm"):
                            Path(f"{ruta_base}{sufijo}").unlink(
                                missing_ok=True)
                except OSError:
                    pass
                self.repo = crear_repositorio(f"sqlite:///{ruta_base}")
                raise ValueError(
                    "No se ha podido restaurar la copia y se ha "
                    "conservado lo que había. Inténtalo de nuevo."
                ) from None
            finally:
                self.suspendido = False
                if programador_vivo:
                    self.iniciar_programador()
            return {
                "restaurada": True,
                "proyectos": proyectos,
                "creada_en": manifiesto.get("creada_en") or "",
            }
        finally:
            if staging.exists():
                shutil.rmtree(staging, ignore_errors=True)

    def _comprobar_no_ejecutando(self, proyecto_id: str) -> None:
        """Bloquea cambios ejecutables mientras se ejecuta.

        Args:
            proyecto_id: id del proyecto.

        Raises:
            ValueError: si hay una ejecución en curso.
        """
        if proyecto_id in self._actualizaciones_en_curso:
            raise ValueError(
                "Se están actualizando las fuentes de esta salida: "
                "espera a que termine o detén la actualización para "
                "cambiar el flujo o las fuentes."
            )
        if proyecto_id in self._ejecuciones_en_curso:
            raise ValueError(
                "Se está ejecutando la transformación: espera a que termine "
                "o detén la ejecución para cambiar el flujo o las fuentes."
            )
