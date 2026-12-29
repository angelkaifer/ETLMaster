"""Copia de seguridad de cada cuenta y su restauración.

La copia automática y la manual, probar una copia sin tocar
lo vivo y restaurar validando entero antes de sustituir, con
vuelta a lo anterior si lo restaurado no arranca.
"""

import contextlib
import io
import os
import shutil
import sqlite3
import stat
import unicodedata
import uuid
import zipfile
from datetime import UTC, datetime
from pathlib import Path

from etlmaster import __version__
from etlmaster.datos.registro import (
    ActorRegistro,
    actor_cuenta,
    con_actor_registro,
    limpiar_texto_registro,
)
from etlmaster.dominio.validaciones import TextoNoSanoError
from etlmaster.entrada.formatos import ClaveJsonDuplicadaError, cargar_json_sin_duplicadas
from etlmaster.servidor import copias as copias_mod

from .servidor_base import (
    _PRESERVADOS_RESTAURAR,
    MENSAJE_ACCESO,
    Cuenta,
    ErrorServidor,
    _archivos_datos_admitidos,
    _componente_no_restaurable,
    _excluido_de_copia,
    _version_tupla,
    probar_copia_contenido,
)


class _GestorCopiasCuenta:
    """Copia, prueba y restauración por cuenta."""

    # -- Copia de seguridad por cuenta -----------------------------------------

    def _carpeta_copias_cuenta(self, cuenta: Cuenta) -> Path:
        """Carpeta de automáticas/estado de la cuenta, fuera de la copia."""
        carpeta = self.carpeta_cuenta(cuenta.id) / "copias"
        copias_mod.asegurar_carpeta_copias(carpeta)
        return carpeta

    def estado_copia_cuenta(
        self, cuenta: Cuenta, *, automatica_si_toca: bool = True,
    ) -> dict:
        """Estado verdadero de la copia para Ajustes.

        Al abrir la app la interfaz pide este estado y, si la
        última automática supera 24 h, se hace aquí sin bloquear
        el trabajo (la interfaz no espera a esta respuesta para
        seguir); con la aplicación cerrada no se promete nada.
        """
        if automatica_si_toca:
            self.copia_automatica_cuenta_si_toca(cuenta)
        return copias_mod.payload_estado(
            self._carpeta_copias_cuenta(cuenta),
            donde="en la carpeta de copias de tu cuenta, en el servidor")

    def copia_automatica_cuenta_si_toca(
        self, cuenta: Cuenta, ahora: datetime | None = None,
    ) -> dict:
        """Automática perezosa de la cuenta, firmada en el registro."""
        momento = ahora or datetime.now(UTC)
        carpeta = self._carpeta_copias_cuenta(cuenta)
        if not copias_mod.toca_automatica(
                copias_mod.leer_estado(carpeta), momento):
            return {"hecha": False, "tocaba": False}

        def construir() -> bytes:
            with self._cuenta_para_copia(cuenta):
                return self._copia_cuenta_reservada(cuenta)

        def registrar(bien: bool, motivo: str) -> None:
            firmante = actor_cuenta(cuenta.id, cuenta.correo, cuenta.rol)
            if bien:
                self._hecho_registro_seguro(
                    "copia_hecha",
                    "Copia de seguridad automática hecha al abrir "
                    "ETLMaster (la anterior tenía más de 24 horas).",
                    firmante, objetivo=cuenta,
                    detalle={"automatica": True})
            else:
                self._hecho_registro_seguro(
                    "copia_hecha",
                    "La copia automática no se pudo hacer: " + motivo,
                    firmante, objetivo=cuenta, resultado="fallo",
                    detalle={"automatica": True, "motivo": motivo})

        return copias_mod.hacer_automatica_si_toca(
            carpeta, construir, momento, registrar=registrar)

    def copia_cuenta(
        self, cuenta: Cuenta,
        actor: ActorRegistro | None = None,
        descargada: bool = True,
    ) -> bytes:
        """Copia de la cuenta, sin mezclarse con restaurar/borrarla.

        Hecha/descargada queda firmada en el registro;
        si la copia falla, queda el fallo y no un éxito fingido;
        si el registro falla tras hacerla, la copia no se pierde
        y el fallo se declara al listar el registro.
        """
        firmante = actor or actor_cuenta(
            cuenta.id, cuenta.correo, cuenta.rol)
        try:
            with self._cuenta_para_copia(cuenta):
                datos = self._copia_cuenta_reservada(cuenta)
        except Exception as error:
            self._hecho_registro_seguro(
                "copia_descargada" if descargada else "copia_hecha",
                "La copia de seguridad no se pudo hacer: "
                + copias_mod.motivo_llano(error),
                firmante, objetivo=cuenta, resultado="fallo",
                detalle={"motivo": limpiar_texto_registro(
                    str(error), 300)})
            raise
        self._hecho_registro_seguro(
            "copia_descargada" if descargada else "copia_hecha",
            "Copia de seguridad hecha y descargada."
            if descargada else "Copia de seguridad hecha.",
            firmante, objetivo=cuenta)
        # Fecha verdadera para la tarjeta, fuera de la
        # copia: restaurar una antigua no la hace retroceder.
        with contextlib.suppress(Exception):
            copias_mod.guardar_estado(
                self._carpeta_copias_cuenta(cuenta),
                {"ultima_manual": datetime.now(UTC).isoformat()})
        return datos

    def _copia_cuenta_reservada(self, cuenta: Cuenta) -> bytes:
        """ZIP consistente de la cuenta: base SQLite y datos propios.

        La base se copia con la API de copia de SQLite (consistente
        aunque haya escrituras en curso), no copiando el archivo a
        pelo. No viajan el token de Google ni R/paquetes (ver
        ``_EXCLUIDOS_COPIA``).
        """
        self.servicio_de(cuenta, permitir_inactiva=True)  # base creada y migrada
        carpeta = self.carpeta_cuenta(cuenta.id)
        manifiesto = {
            "formato": "etlmaster-copia-cuenta",
            "version_formato": 1,
            "version_app": __version__,
            "cuenta_id": cuenta.id,
            "correo": cuenta.correo,
            "creada_en": datetime.now(UTC).isoformat(),
            # La copia es de la propia cuenta y lleva su
            # base entera, avisos incluidos (reglas, episodios,
            # registro y resúmenes de sus proyectos); restaurar
            # solo puede hacerlo la misma cuenta.
            # La copia lleva la base entera, registro de
            # proyectos incluido; accesos y administración viven
            # en el gestor y no retroceden al restaurar.
            "registro": {
                "viaja": True,
                "declaracion": (
                    "El registro de tus proyectos viaja en esta "
                    "copia y vuelve tal cual al restaurarla; los "
                    "accesos y la administración no retroceden."),
            },
            "avisos": {
                "viajan": True,
                "declaracion": (
                    "Los avisos de tus proyectos viajan en esta "
                    "copia de tu cuenta (reglas, episodios, "
                    "registro y resúmenes) y solo tu cuenta "
                    "puede restaurarla."),
            },
        }
        # Un solo camino con la copia local (copias.py): base
        # consistente, manifiesto con contenido y huellas, y
        # exclusión de llaves/R/paquetes/copias automáticas.
        return copias_mod.construir_zip_copia(
            carpeta / "etlmaster.db", carpeta / "datos",
            manifiesto, _excluido_de_copia)

    def restaurar_cuenta(
        self, cuenta: Cuenta, contenido: bytes, *, max_bytes: int,
        actor: ActorRegistro | None = None,
    ) -> dict:
        """Restaura una copia de la cuenta, una cada vez por cuenta.

        Dos restauraciones a la vez sobre la misma cuenta compartían
        la carpeta de staging (``.restaurando``) y la base anterior:
        una borraba el staging de la otra y el resultado podía ser
        una mezcla o un error. La segunda se rechaza en llano sin
        tocar nada; otra cuenta restaura en paralelo sin esperar.
        """
        firmante = actor or actor_cuenta(
            cuenta.id, cuenta.correo, cuenta.rol)
        try:
            with self._cuenta_en_exclusiva(cuenta, "restaurar"):
                actual = self.cuenta_por_correo(cuenta.correo)
                if actual is None or actual.id != cuenta.id:
                    # Restaurar sobre una cuenta borrada la recreaba zombi.
                    raise ErrorServidor(MENSAJE_ACCESO, 401)
                resultado = self._restaurar_cuenta_validada(
                    cuenta, contenido, max_bytes=max_bytes)
        except Exception as error:
            # Restauración rechazada o fallida queda
            # como fallo con su porqué en llano, nunca como éxito.
            self._hecho_registro_seguro(
                "copia_restaurada",
                "La restauración no se ha hecho: "
                + copias_mod.motivo_llano(error),
                firmante, objetivo=cuenta, resultado="fallo",
                detalle={"motivo": limpiar_texto_registro(
                    str(error), 300)})
            raise
        # El hecho de la propia restauración queda al
        # terminar, en el registro central y dentro de la base
        # restaurada, sin inventar hechos posteriores a la copia.
        # Un solo instante y una clave de hecho compartida en las
        # dos escrituras: la vista de la cuenta lo cuenta una
        # sola vez, también en destino limpio; otra restauración
        # lleva otra clave y cuenta como otro hecho.
        texto = (
            "Copia de seguridad restaurada"
            + (f" (copia del {resultado.get('creada_en')})"
               if resultado.get("creada_en") else "")
            + f": {resultado.get('proyectos', 0)} proyecto(s).")
        momento = datetime.now(UTC)
        detalle = {"hecho_id": uuid.uuid4().hex}
        self._hecho_registro_seguro(
            "copia_restaurada", texto, firmante, objetivo=cuenta,
            fecha=momento, detalle=detalle)
        with contextlib.suppress(Exception):
            servicio = self.servicio_de(cuenta)
            with con_actor_registro(firmante):
                servicio._hecho_registro_seguro(
                    "copia_restaurada", texto, fecha=momento,
                    detalle=detalle)
        with contextlib.suppress(Exception):
            copias_mod.guardar_estado(
                self._carpeta_copias_cuenta(cuenta),
                {"ultima_restauracion": momento.isoformat()})
        resultado["reconectar"] = copias_mod.DECLARACION_RECONECTAR
        resultado["mensaje"] = (
            "Copia restaurada. " + copias_mod.DECLARACION_RECONECTAR)
        return resultado

    def probar_restauracion_cuenta(
        self, cuenta: Cuenta, contenido: bytes, *, max_bytes: int,
        actor: ActorRegistro | None = None,
    ) -> dict:
        """Prueba una copia sin tocar lo vivo y lo registra.

        La misma validación que
        restaurar, base abierta de verdad en temporal limpio con
        proyectos y paneles contados, temporal borrado. Éxito o
        fallo quedan firmados; la fecha para la tarjeta es.
        """
        firmante = actor or actor_cuenta(
            cuenta.id, cuenta.correo, cuenta.rol)
        try:
            resultado = probar_copia_contenido(
                contenido, max_bytes=max_bytes,
                correo_esperado=cuenta.correo, cuenta_id=cuenta.id)
        except Exception as error:
            self._hecho_registro_seguro(
                "copia_probada",
                "La prueba de restauración no ha pasado: "
                + copias_mod.motivo_llano(error),
                firmante, objetivo=cuenta, resultado="fallo",
                detalle={"motivo": limpiar_texto_registro(
                    str(error), 300)})
            raise
        self._hecho_registro_seguro(
            "copia_probada",
            "Restauración probada sin tocar lo vivo: la copia"
            + (f" del {resultado['creada_en']}"
               if resultado.get("creada_en") else "")
            + f" se abre con {resultado['proyectos']} "
            f"proyecto(s) y {resultado['paneles']} panel(es).",
            firmante, objetivo=cuenta)
        with contextlib.suppress(Exception):
            copias_mod.guardar_estado(
                self._carpeta_copias_cuenta(cuenta),
                {"ultima_prueba": datetime.now(UTC).isoformat()})
        return resultado

    @staticmethod
    def _abrir_copia_validada(
        contenido: bytes, *, max_bytes: int,
        correo_esperado: str | None, cuenta_id: str | None = None,
    ):
        """Abre y valida manifiesto y entradas, sin tocar nada vivo.

        La misma validación para restaurar y para probar la
        restauración: tamaño, ZIP, rutas admitidas,
        manifiesto sin claves repetidas, formato y versión, y
        dueña de la copia (la cuenta, o «este equipo» en local).
        Devuelve (archivo, nombres, manifiesto, cuenta_recreada).
        """
        if len(contenido) > max_bytes:
            raise ErrorServidor("La copia supera el tamaño máximo admitido.", 413)
        try:
            archivo = zipfile.ZipFile(io.BytesIO(contenido))
            nombres = archivo.namelist()
        except zipfile.BadZipFile:
            raise ErrorServidor(
                "Ese archivo no es una copia de cuenta de ETLMaster válida.", 422
            ) from None
        if len(nombres) > 10_000:
            raise ErrorServidor("La copia contiene demasiados archivos.", 422)
        claves_normalizadas = [
            unicodedata.normalize("NFD", nombre).casefold() for nombre in nombres
        ]
        if len(set(claves_normalizadas)) != len(claves_normalizadas):
            # Entradas repetidas, también las que solo se distinguen
            # por mayúsculas o por acentos compuestos/descompuestos:
            # en Windows y macOS son el mismo archivo y una taparía
            # a la otra al restaurar. Qué copia vale sería ambiguo.
            raise ErrorServidor("Ese archivo no es una copia de cuenta de ETLMaster válida.", 422)
        total_descomprimido = 0
        for info in archivo.infolist():
            nombre = info.filename
            # Solo tres clases de entrada: manifiesto, base y datos/…
            # con componentes limpios. «datos//ruta/absoluta» pasaba el
            # control de «..» y Path la convertía en ruta absoluta al
            # unirla: se rechaza cualquier componente vacío, «.»,
            # «..», barra invertida, «:» (unidad/ADS de Windows) o NUL,
            # y cualquier entrada que no sea archivo o carpeta normal
            # (enlaces simbólicos y especiales incluidos).
            es_carpeta = nombre.endswith("/")
            limpio = nombre[:-1] if es_carpeta else nombre
            partes = limpio.split("/")
            modo = (info.external_attr >> 16) & 0xFFFF
            tipo = stat.S_IFMT(modo) if modo else 0
            if (
                not limpio
                or "\\" in nombre
                or "\x00" in nombre
                or any(
                    parte in ("", ".", "..") or ":" in parte or _componente_no_restaurable(parte)
                    for parte in partes
                )
                or limpio.startswith("/")
                or (tipo and tipo not in (stat.S_IFREG, stat.S_IFDIR))
                or (es_carpeta and limpio not in ("datos",) and not limpio.startswith("datos/"))
                or (
                    not es_carpeta
                    and limpio not in ("manifiesto.json", "etlmaster.db")
                    and not limpio.startswith("datos/")
                )
            ):
                raise ErrorServidor("La copia contiene rutas no admitidas.", 422)
            total_descomprimido += info.file_size
            if total_descomprimido > max_bytes * 4:
                raise ErrorServidor("La copia descomprimida es demasiado grande.", 422)
        if "manifiesto.json" not in nombres or "etlmaster.db" not in nombres:
            raise ErrorServidor("Ese archivo no es una copia de cuenta de ETLMaster válida.", 422)
        try:
            # Sin claves repetidas: un manifiesto artesanal con
            # «correo» o «cuenta_id» dos veces se quedaba con el último
            # valor sin aviso, y es justo lo que decide de quién es la
            # copia.
            manifiesto = cargar_json_sin_duplicadas(archivo.read("manifiesto.json").decode("utf-8"))
        except ClaveJsonDuplicadaError as fallo:
            raise ErrorServidor(
                f"El manifiesto de la copia trae la clave «{fallo.clave}» "
                "repetida y un valor taparía al otro, así que no se puede "
                "restaurar; no se ha tocado nada.",
                422,
            ) from None
        except TextoNoSanoError as fallo:
            raise ErrorServidor(
                f"El manifiesto de la copia trae en «{fallo.ruta}» un "
                "texto con caracteres que no se pueden guardar (un "
                "carácter suelto o de control), así que no se puede "
                "restaurar; vuelve a hacer la copia desde el origen. "
                "No se ha tocado nada.",
                422,
            ) from None
        except (ValueError, UnicodeDecodeError, KeyError, RecursionError):
            raise ErrorServidor("El manifiesto de la copia no se puede leer.", 422) from None
        if not isinstance(manifiesto, dict):
            raise ErrorServidor("Ese archivo no es una copia de cuenta de ETLMaster válida.", 422)
        if manifiesto.get("formato") != "etlmaster-copia-cuenta":
            raise ErrorServidor("Ese archivo no es una copia de cuenta de ETLMaster válida.", 422)
        if manifiesto.get("version_formato") != 1 or isinstance(
            manifiesto.get("version_formato"), bool
        ):
            raise ErrorServidor(
                "Esa copia es de un formato que esta versión no sabe restaurar.", 422
            )
        version_copia = _version_tupla(manifiesto.get("version_app"))
        version_actual = _version_tupla(__version__) or (0,)
        if version_copia is None or version_copia > version_actual:
            raise ErrorServidor(
                "Esa copia viene de una versión más nueva de ETLMaster y "
                "no se puede restaurar aquí sin perder datos. Actualiza "
                "ETLMaster y vuelve a intentarlo; no se ha tocado nada.",
                422,
            )
        creada_en = manifiesto.get("creada_en")
        try:
            datetime.fromisoformat(str(creada_en))
        except ValueError:
            raise ErrorServidor("El manifiesto de la copia no se puede leer.", 422) from None
        if correo_esperado is None:
            # Copia local: el manifiesto declara «este equipo» y
            # ninguna cuenta; una copia de cuenta no se prueba ni
            # se restaura como local.
            if (manifiesto.get("correo") != "este equipo"
                    or manifiesto.get("cuenta_id") is not None):
                raise ErrorServidor(
                    "Esta copia no es de este equipo (sin cuentas), "
                    "así que no se puede usar aquí.",
                    403,
                )
        elif manifiesto.get("correo") != correo_esperado:
            raise ErrorServidor(
                "Esta copia no pertenece a tu cuenta, así que no se puede restaurar aquí.",
                403,
            )
        # Mismo correo con otro id: la cuenta se borró y se recreó.
        # El correo es único, así que es la misma persona recuperando
        # su copia; exigir el id viejo hacía la copia inservible justo
        # en el caso para el que existe.
        cuenta_recreada = (
            cuenta_id is not None
            and manifiesto.get("cuenta_id") != cuenta_id)
        # Huellas del manifiesto: si viajan, cada archivo
        # debe cuadrar antes de tocar nada vivo.
        motivo_huellas = copias_mod.verificar_huellas(archivo, manifiesto)
        if motivo_huellas:
            raise ErrorServidor(motivo_huellas, 422)
        return archivo, nombres, manifiesto, cuenta_recreada

    def _restaurar_cuenta_validada(
        self, cuenta: Cuenta, contenido: bytes, *, max_bytes: int
    ) -> dict:
        """Restaura una copia validada, solo de la propia cuenta.

        Valida manifiesto, cuenta dueña, entradas del ZIP (sin rutas
        que escapen ni bombas) y la base SQLite (integridad y tablas
        de ETLMaster) antes de tocar nada. Si algo falla a mitad, se
        vuelve a la base anterior.
        """
        archivo, nombres, manifiesto, cuenta_recreada = (
            self._abrir_copia_validada(
                contenido, max_bytes=max_bytes,
                correo_esperado=cuenta.correo, cuenta_id=cuenta.id))
        carpeta = self.carpeta_cuenta(cuenta.id)
        carpeta.mkdir(parents=True, exist_ok=True)
        # La cuota es de espacio, no del ZIP comprimido: una copia de
        # ceros comprime a casi nada y al restaurar ocuparía megas.
        # Cuenta lo que de verdad se restaura (base y datos admitidos,
        # sin lo excluido) más lo que se conserva de la cuenta (R,
        # token y demás no incluido en la copia).
        actual = self.cuenta_por_correo(cuenta.correo) or cuenta
        if actual.cuota_mb:
            admitido = sum(
                info.file_size
                for info in archivo.infolist()
                if info.filename == "etlmaster.db"
                or (
                    info.filename.startswith("datos/")
                    and not info.filename.endswith("/")
                    and not _excluido_de_copia(
                        Path(*info.filename.removeprefix("datos/").split("/"))
                    )
                )
            )
            conservado = 0
            if carpeta.is_dir() and not carpeta.is_symlink():
                for ruta in carpeta.rglob("*"):
                    if not ruta.is_file() or ruta.is_symlink():
                        continue
                    relativa = ruta.relative_to(carpeta)
                    if relativa.name.startswith("etlmaster.db"):
                        continue
                    if relativa.parts[0] == "datos" and not _excluido_de_copia(
                        Path(*relativa.parts[1:])
                    ):
                        continue
                    if relativa.parts[0] == ".restaurando":
                        continue
                    with contextlib.suppress(OSError):
                        conservado += ruta.stat().st_size
            if admitido + conservado > actual.cuota_mb * 1024 * 1024:
                raise ErrorServidor(
                    f"Restaurar esta copia dejaría tu cuenta por encima "
                    f"de su cuota de {actual.cuota_mb} MB (la copia "
                    "descomprimida ocupa más que el archivo comprimido). "
                    "Pide a quien administra el servidor que amplíe la "
                    "cuota; no se ha tocado nada.",
                    413,
                )
        staging = carpeta / ".restaurando"
        if staging.exists():
            shutil.rmtree(staging)
        staging.mkdir(parents=True)
        self._proteger(staging)
        try:
            (staging / "etlmaster.db").write_bytes(archivo.read("etlmaster.db"))
            self._validar_base_copia(staging / "etlmaster.db")
            # Contenido declarado: restaurar valida igual
            # que probar, entero y antes de tocar nada vivo.
            motivo = copias_mod.verificar_contenido_declarado(
                manifiesto, staging / "etlmaster.db",
                _archivos_datos_admitidos(nombres))
            if motivo:
                raise ErrorServidor(motivo, 422)
            datos_nuevos = staging / "datos"
            datos_nuevos.mkdir()
            raiz_datos = datos_nuevos.resolve()
            for nombre in nombres:
                if not nombre.startswith("datos/") or nombre.endswith("/"):
                    continue
                relativa = Path(*nombre.removeprefix("datos/").split("/"))
                if _excluido_de_copia(relativa):
                    continue
                destino = datos_nuevos / relativa
                # Contención comprobada sobre la ruta resuelta, no
                # solo sobre el texto: nada puede salir de staging.
                if raiz_datos not in destino.resolve().parents:
                    raise ErrorServidor("La copia contiene rutas no admitidas.", 422)
                destino.parent.mkdir(parents=True, exist_ok=True)
                with destino.open("xb") as salida:
                    salida.write(archivo.read(nombre))
            datos = carpeta / "datos"
            anterior = carpeta / "etlmaster.db.antes-de-restaurar"
            datos_anteriores = staging / "datos-anteriores"
            with self._cerrojo:
                self._descartar_servicio(cuenta.id)
                tenia_base = (carpeta / "etlmaster.db").exists()
                # Banderas de qué se ha tocado de verdad: el rollback
                # solo deshace eso. Antes borraba «datos» entero
                # (con el token y los paquetes ya devueltos dentro)
                # y luego intentaba devolverlos de un «preservados»
                # ya vacío: restaurar fallando perdía el token.
                copia_anterior_completa = False
                datos_apartados = False
                datos_nuevos_puestos = False
                base_reemplazada = False
                preservados = staging / "preservados"
                preservados.mkdir()
                try:
                    if tenia_base:
                        shutil.copy2(carpeta / "etlmaster.db", anterior)
                        copia_anterior_completa = True
                    # Lo que no viaja en la copia se aparta y se devuelve:
                    # token de Google, R, paquetes, temporales y Parquet
                    # de la cuenta no se borran al restaurar.
                    if datos.exists() and not datos.is_symlink():
                        for nombre_preservado in (
                            "google_token.json",
                            *_PRESERVADOS_RESTAURAR,
                        ):
                            origen = datos / nombre_preservado
                            if origen.exists() or origen.is_symlink():
                                shutil.move(str(origen), str(preservados / nombre_preservado))
                        shutil.move(str(datos), str(datos_anteriores))
                        datos_apartados = True
                    os.replace(staging / "etlmaster.db", carpeta / "etlmaster.db")
                    base_reemplazada = True
                    for sufijo in ("-wal", "-shm"):
                        Path(f"{carpeta / 'etlmaster.db'}{sufijo}").unlink(missing_ok=True)
                    shutil.move(str(datos_nuevos), str(datos))
                    datos_nuevos_puestos = True
                    for preservado in list(preservados.iterdir()):
                        shutil.move(str(preservado), str(datos / preservado.name))
                    if (datos / "google_token.json").is_file():
                        self._proteger(datos / "google_token.json")
                    self._proteger(carpeta / "etlmaster.db")
                    # Servicio nuevo sobre la base restaurada: si no
                    # arranca o no lista, se vuelve a lo anterior entero
                    # (base y datos), no se deja la cuenta inutilizable.
                    servicio = self.servicio_de(cuenta)
                    proyectos = len(servicio.listar_proyectos())
                except Exception:
                    self._descartar_servicio(cuenta.id)
                    try:
                        # Rescatar primero lo preservado que ya esté
                        # dentro del «datos» nuevo, antes de borrarlo.
                        if datos_nuevos_puestos and datos.exists():
                            for nombre_preservado in (
                                "google_token.json",
                                *_PRESERVADOS_RESTAURAR,
                            ):
                                origen = datos / nombre_preservado
                                destino = preservados / nombre_preservado
                                if (origen.exists() or origen.is_symlink()) and not (
                                    destino.exists() or destino.is_symlink()
                                ):
                                    shutil.move(str(origen), str(destino))
                        if datos_nuevos_puestos and datos.exists():
                            shutil.rmtree(datos)
                        if datos_apartados and datos_anteriores.exists():
                            shutil.move(str(datos_anteriores), str(datos))
                        if datos.exists() and not datos.is_symlink():
                            for preservado in list(preservados.iterdir()):
                                destino = datos / preservado.name
                                if destino.exists() or destino.is_symlink():
                                    if destino.is_dir() and not destino.is_symlink():
                                        shutil.rmtree(destino)
                                    else:
                                        destino.unlink()
                                shutil.move(str(preservado), str(destino))
                        if base_reemplazada and copia_anterior_completa and anterior.exists():
                            shutil.copy2(anterior, carpeta / "etlmaster.db")
                            for sufijo in ("-wal", "-shm"):
                                Path(f"{carpeta / 'etlmaster.db'}{sufijo}").unlink(missing_ok=True)
                        elif base_reemplazada and not tenia_base:
                            (carpeta / "etlmaster.db").unlink(missing_ok=True)
                            for sufijo in ("-wal", "-shm"):
                                Path(f"{carpeta / 'etlmaster.db'}{sufijo}").unlink(missing_ok=True)
                    except OSError:
                        pass
                    raise ErrorServidor(
                        "No se ha podido restaurar la copia y se ha conservado "
                        "lo que había. Inténtalo de nuevo.",
                        500,
                    ) from None
            # La base anterior solo era red de seguridad durante la
            # restauración: con el servicio ya en marcha sobre la
            # nueva, no se queda una copia vieja en la carpeta.
            anterior.unlink(missing_ok=True)
            return {
                "restaurada": True,
                "proyectos": proyectos,
                "creada_en": manifiesto.get("creada_en") or "",
                "cuenta_recreada": cuenta_recreada,
            }
        finally:
            if staging.exists():
                shutil.rmtree(staging, ignore_errors=True)

    @staticmethod
    def _validar_base_copia(ruta: Path) -> None:
        """Valida la base de la copia en staging, sin tocar la cuenta.

        No basta con que existan tres tablas con el nombre esperado:
        una base artesanal con ``proyectos/fuentes/nodos`` y una
        columna ``x`` pasaba y dejaba la cuenta inutilizable. Se
        exige integridad, claves foráneas sanas, ninguna vista ni
        disparador (código que se ejecutaría al escribir), el esquema
        inicial completo y, sobre todo, abrirla de verdad con el
        repositorio (migraciones incluidas) y listar proyectos en
        staging. Solo si todo eso funciona se sustituye la de verdad.
        """
        mensaje = (
            "La base de datos de la copia no es de ETLMaster o está dañada; "
            "no se ha restaurado nada."
        )
        # Esquema inicial (migración 0001): lo mínimo que cualquier
        # copia legítima, también de una versión anterior, trae.
        nucleo = {
            "proyectos": {"id", "nombre", "creado_en"},
            "fuentes": {"id", "proyecto_id", "nombre", "columnas_json"},
            "cargas": {"id", "fuente_id", "fecha", "num_filas"},
            "filas_cargadas": {"id", "carga_id", "datos_json"},
            "nodos": {"id", "proyecto_id", "tipo", "nombre", "parametros_json"},
            "conexiones": {"id", "proyecto_id", "origen_id", "destino_id"},
            "salidas": {"id", "proyecto_id", "nodo_id", "nombre"},
            "informes": {"id", "proyecto_id", "salida_id", "nombre"},
            "copias_informe": {"id", "informe_id", "fecha"},
            "actividad": {"id", "proyecto_id", "texto", "fecha"},
        }
        try:
            conexion = sqlite3.connect(f"file:{ruta}?mode=ro", uri=True)
            try:
                integridad = conexion.execute("PRAGMA integrity_check").fetchone()[0]
                foraneas = conexion.execute("PRAGMA foreign_key_check").fetchall()
                objetos = conexion.execute(
                    "SELECT type, name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'"
                ).fetchall()
                tablas = {nombre for tipo, nombre in objetos if tipo == "table"}
                columnas = {
                    tabla: {fila[1] for fila in conexion.execute(f"PRAGMA table_info({tabla})")}
                    for tabla in nucleo
                    if tabla in tablas
                }
            finally:
                conexion.close()
        except sqlite3.DatabaseError:
            raise ErrorServidor(mensaje, 422) from None
        if (
            integridad != "ok"
            or foraneas
            or any(tipo in ("view", "trigger") for tipo, _nombre in objetos)
            or not set(nucleo) <= tablas
            or any(
                not columnas_minimas <= columnas.get(tabla, set())
                for tabla, columnas_minimas in nucleo.items()
            )
        ):
            raise ErrorServidor(mensaje, 422)
        # Apertura real en staging: migraciones + esquema completo
        # actual + lectura de proyectos. Si algo de esto falla, la
        # cuenta de verdad ni se ha tocado.
        from etlmaster.datos.esquema import metadatos
        from etlmaster.datos.persistencia import crear_repositorio

        repo = None
        try:
            repo = crear_repositorio(f"sqlite:///{ruta}")
            # Validación profunda: listar proyectos no ve un JSON
            # roto en nodos/fuentes/informes, y restaurar eso dejaba
            # el proyecto inutilizable al abrirlo. Todo JSON guardado
            # debe ser JSON válido y todo se lee de verdad por el
            # repositorio (fuentes, flujo, salidas, informes y copias,
            # ejecuciones, banco, componentes y programaciones).
            conexion_json = sqlite3.connect(f"file:{ruta}?mode=ro", uri=True)
            try:
                for (tabla,) in conexion_json.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table'"
                ).fetchall():
                    for fila_columna in conexion_json.execute(
                        f'PRAGMA table_info("{tabla}")'
                    ).fetchall():
                        columna = fila_columna[1]
                        # el detalle roto de un
                        # hecho del registro no rechaza la copia.
                        # Ese hecho ya se lee tolerante y se enseña
                        # como aviso en su hueco; rechazar
                        # por él dejaba la copia entera inservible
                        # y el proyecto sin volver. Todo otro JSON
                        # roto sigue rechazando, como hasta ahora.
                        if (tabla, columna) == (
                                "registro", "detalle_json"):
                            continue
                        if columna.endswith("_json"):
                            rotos = conexion_json.execute(
                                f'SELECT COUNT(*) FROM "{tabla}" '
                                f'WHERE "{columna}" IS NOT NULL '
                                f'AND NOT json_valid("{columna}")'
                            ).fetchone()[0]
                            if rotos:
                                raise ErrorServidor(mensaje, 422)
            finally:
                conexion_json.close()
            for proyecto in repo.listar_proyectos():
                for fuente in repo.listar_fuentes(proyecto.id):
                    for carga in repo.listar_cargas(fuente.id):
                        repo.filas_de_carga(carga.id)
                repo.cargar_flujo(proyecto.id)
                repo.listar_salidas(proyecto.id)
                for informe in repo.listar_informes(proyecto.id):
                    repo.listar_copias_con_datos(informe.id)
                repo.listar_copias_conservadas(proyecto.id)
                repo.listar_ejecuciones(proyecto.id, limite=100000)
                repo.listar_resultados_paso(proyecto.id, incluir_filas=True)
                repo.cargar_banco(proyecto.id)
                repo.listar_resultados_banco(proyecto.id)
                repo.listar_componentes_banco(proyecto.id)
                for programacion in repo.listar_programaciones(proyecto.id):
                    repo.listar_ejecuciones_programadas(programacion.id, limite=100000)
                repo.listar_actividad(proyecto.id, limite=100000)
            conexion = sqlite3.connect(f"file:{ruta}?mode=ro", uri=True)
            try:
                tablas_despues = {
                    fila[0]
                    for fila in conexion.execute(
                        "SELECT name FROM sqlite_master WHERE type = 'table'"
                    )
                }
                for tabla in metadatos.tables.values():
                    presentes = {
                        fila[1] for fila in conexion.execute(f"PRAGMA table_info({tabla.name})")
                    }
                    if not {columna.name for columna in tabla.columns} <= presentes:
                        raise ErrorServidor(mensaje, 422)
            finally:
                conexion.close()
            if not set(metadatos.tables) <= tablas_despues:
                raise ErrorServidor(mensaje, 422)
        except ErrorServidor:
            raise
        except Exception:
            raise ErrorServidor(mensaje, 422) from None
        finally:
            if repo is not None:
                repo.cerrar()
            for sufijo in ("-wal", "-shm"):
                Path(f"{ruta}{sufijo}").unlink(missing_ok=True)
