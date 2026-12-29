"""Programación: destino carpeta y entrega de la pasada.

Dónde deja la pasada su resultado, con qué nombre y qué pasa
si la carpeta no admite la entrega: se declara, no se pierde
en silencio.
"""

import contextlib
import errno
import os
import re
import stat
from datetime import datetime
from pathlib import Path

from etlmaster.dashboard.exportacion import (
    ocultar_valores_personales,
    tapar_valores_personales_en_texto,
)
from etlmaster.datos.esquema import MENSAJE_SIN_ESPACIO, es_error_espacio
from etlmaster.dominio.programadas import DestinoCarpeta, EjecucionProgramada, Programacion
from etlmaster.dominio.tipos import Tabla
from etlmaster.programacion import notificaciones
from etlmaster.programacion.programacion import texto_instante, zona_sistema
from etlmaster.dominio.constantes import DECIMALES_CSV
from etlmaster.salida.escritores_hojas import escribir_html
from etlmaster.salida.escritores_texto import escribir_csv

from .comun import _ESCRITORES, _nombre_archivo_destino, _nuevo_id, _plural


class _RutasDestino:
    def _zona_programar(self):
        """Zona de Programar: la inyectada o la del sistema, al momento."""
        return self._zona_programar_inyectada or zona_sistema()

    def _programacion_o_error(self, proyecto_id: str, programacion_id: str) -> Programacion:
        """Obtiene una programación del proyecto o falla en llano.

        Args:
            proyecto_id: id del proyecto dueño.
            programacion_id: id de la programación.

        Returns:
            La programación.

        Raises:
            ValueError: si no existe en ese proyecto.
        """
        for programacion in self.repo.listar_programaciones(proyecto_id):
            if programacion.id == programacion_id:
                return programacion
        raise ValueError("Esa programación no existe en este proyecto.")

    @staticmethod
    def _etiqueta_ejecucion_programada(estado: str) -> str:
        """Estado del historial en palabras, nunca solo color o icono."""
        return {
            "en_curso": "En curso",
            "terminada": "✓ Terminada",
            "terminada_con_errores": "⚠ Terminada con errores",
            "con_error": "✕ No se pudo ejecutar",
            "omitida": "○ No se ejecutó",
        }.get(estado, estado)

    def _ejecucion_programada_dict(self, ejecucion: EjecucionProgramada, zona=None) -> dict:
        """Una vez del historial lista para la interfaz, en llano."""
        return {
            "id": ejecucion.id,
            "programacion_id": ejecucion.programacion_id,
            "origen": ejecucion.origen,
            "origen_texto": (
                "Prueba con «Ejecutar ahora»" if ejecucion.origen == "ahora" else "Por horario"
            ),
            "prevista_para": ejecucion.prevista_para.isoformat(),
            "prevista_texto": texto_instante(
                ejecucion.prevista_para, zona or self._zona_programar()
            ),
            "estado": ejecucion.estado,
            "etiqueta": self._etiqueta_ejecucion_programada(ejecucion.estado),
            "iniciada_en": ejecucion.iniciada_en.isoformat() if ejecucion.iniciada_en else None,
            "terminada_en": (
                ejecucion.terminada_en.isoformat() if ejecucion.terminada_en else None
            ),
            "resumen": ejecucion.resumen,
            "error": ejecucion.error,
            "destino_archivo": ejecucion.destino_archivo,
            "destino_error": ejecucion.destino_error,
            # El historial se lee por pasos en llano (qué se
            # trajo, qué no, qué falló, ejecución, foto y avisos);
            # viajan como líneas del resumen/error ya guardado.
            "pasos": [
                linea for linea in (
                    ejecucion.resumen or ejecucion.error or ""
                ).split("\n") if linea.strip()
            ],
            "terminada_texto": (
                texto_instante(
                    ejecucion.terminada_en, zona or self._zona_programar())
                if ejecucion.terminada_en else None
            ),
        }

    def _programacion_dict(self, programacion: Programacion) -> dict:
        """Una programación lista para la interfaz, con su historial."""
        zona = self._zona_programar()
        horario = programacion.horario
        historial = self.repo.listar_ejecuciones_programadas(programacion.id, limite=20)
        return {
            "id": programacion.id,
            "proyecto_id": programacion.proyecto_id,
            "nombre": programacion.nombre,
            "frecuencia": horario.frecuencia,
            "hora": horario.hora_texto,
            "horas": horario.horas_texto,
            "dia_semana": horario.dia_semana,
            "dia_mes": horario.dia_mes,
            "descripcion": horario.descripcion(zona),
            "activa": programacion.activa,
            "estado_texto": "Activa" if programacion.activa else "Pausada",
            "proxima_en": programacion.proxima_en.isoformat() if programacion.proxima_en else None,
            "proxima_texto": (
                texto_instante(programacion.proxima_en, zona)
                if programacion.activa and programacion.proxima_en
                else "Pausada: no se ejecutará hasta que la actives"
            ),
            "ultima_texto": (
                texto_instante(programacion.ultima_en, zona) if programacion.ultima_en else None
            ),
            "en_curso": any(
                vez.estado == "en_curso" for vez in historial),
            "destino": self._destino_dict(programacion),
            "destino_texto": self._texto_destino(programacion),
            "historial": [self._ejecucion_programada_dict(e, zona) for e in historial],
        }

    _FORMATOS_DESTINO_TEXTO = {
        "csv": "CSV", "xlsx": "Excel", "html": "HTML congelado"}

    def _texto_destino(self, programacion: Programacion) -> str:
        """Destino declarado en llano, o que no hay destino."""
        destino = programacion.destino
        if destino is None:
            return "Sin carpeta destino: no se deja archivo fuera."
        salida = self.repo.obtener_salida(destino.salida_id)
        nombre_salida = (
            self._nombre_visible_salida(
                programacion.proyecto_id, salida)
            if salida is not None
            and salida.proyecto_id == programacion.proyecto_id
            else "una salida que ya no existe en este proyecto")
        personales = (
            "con los datos personales"
            if destino.incluir_personales else
            "sin datos personales")
        decimal = (
            f", decimales con {destino.decimal_csv}"
            if destino.formato == "csv" else "")
        return (
            f"Tras la pasada buena dejará «{nombre_salida}» en "
            f"{self._FORMATOS_DESTINO_TEXTO[destino.formato]} en "
            f"{destino.carpeta}, {personales}{decimal}.")

    def _destino_dict(self, programacion: Programacion) -> dict | None:
        """Destino listo para la interfaz, con su texto en llano."""
        destino = programacion.destino
        if destino is None:
            return None
        salida = self.repo.obtener_salida(destino.salida_id)
        return {
            "carpeta": destino.carpeta,
            "salida_id": destino.salida_id,
            "salida_nombre": (
                self._nombre_visible_salida(
                    programacion.proyecto_id, salida)
                if salida is not None
                and salida.proyecto_id == programacion.proyecto_id
                else None),
            "formato": destino.formato,
            "formato_texto": self._FORMATOS_DESTINO_TEXTO[destino.formato],
            "incluir_personales": destino.incluir_personales,
            "decimal_csv": destino.decimal_csv,
            "texto": self._texto_destino(programacion),
        }

    # Carpetas/archivos internos de la cuenta en servidor que una
    # ruta vigilada o una carpeta destino nunca pueden tocar aunque
    # vivan dentro de datos/: el token de Google es una credencial
    # (leerlo como fuente lo filtraría a las cifras) y R/Parquet/
    # copias son maquinaria de la cuenta, no datos de la persona.
    _RESERVADOS_CUENTA_SERVIDOR = frozenset({
        "google_token.json", "llaves_cifradas.json", "r",
        "r-paquetes", "tmp-r", "parquet", "copias"})

    def _dentro_cuenta_servidor(self, camino: Path) -> bool:
        """Ruta contenida en datos/ de la cuenta y fuera de reservados.

        Cerrado sin carpeta de cuenta. La comparación va sobre la
        ruta resuelta: un enlace simbólico dentro de la cuenta que
        apunta fuera (a otra cuenta o a cuentas.db) no entra, y
        tampoco uno que apunta al token o a la maquinaria interna.
        Un enlace duro no se ve al resolver (mismo archivo, otro
        nombre inocente): si el archivo tiene más de un nombre,
        todos sus nombres tienen que constar dentro de datos/ y
        fuera de los reservados, contados por inode; si falta
        alguno, hay un nombre fuera (el token, la base de la
        cuenta, cuentas.db, otra cuenta o un archivo externo del
        servidor) y no entra. Un
        enlace duro entre datos de la propia cuenta sí entra:
        todos sus nombres están dentro y se puede comprobar.
        """
        if self.datos_dir is None:
            return False
        try:
            base = self.datos_dir.resolve()
            resuelta = camino.resolve()
            relativa = resuelta.relative_to(base)
        except (OSError, RuntimeError, ValueError):
            return False
        partes = relativa.parts
        if partes and partes[0].casefold() in \
                self._RESERVADOS_CUENTA_SERVIDOR:
            return False
        # También el cerrojo y los temporales del almacén de
        # llaves («llaves_cifradas.json.lock», «….tmp»).
        if any(parte.casefold() == "google_token.json"
               or parte.casefold().startswith("llaves_cifradas.json")
               for parte in partes):
            return False
        return not self._enlace_duro_con_nombre_fuera(base, resuelta)

    def _enlace_duro_con_nombre_fuera(
            self, base: Path, resuelta: Path) -> bool:
        """¿El archivo tiene algún nombre fuera de los datos?

        Solo un archivo regular con más de un enlace puede
        tenerlo; sin enlaces duros no se recorre nada. En vez de
        enumerar lo prohibido (reservados de esta cuenta y de
        las hermanas, la base de la cuenta, cuentas.db y
        cualquier archivo externo, que no es enumerable), se
        cuentan por inode los nombres del archivo dentro de
        datos/ y fuera de los reservados: si son tantos como
        enlaces tiene, todos sus nombres son datos de la cuenta
        y entra; si falta alguno, ese nombre vive fuera —sea
        cual sea— y no entra. Los enlaces simbólicos no
        cuentan como nombre ni se siguen, y lo que no se puede
        recorrer no cuenta: cerrado ante la duda. Si el camino
        aún no existe no hay inode que comparar: quien llama ya
        lo dice en llano.
        """
        try:
            propio = resuelta.stat()
        except FileNotFoundError:
            return False
        except OSError:
            return True
        if not stat.S_ISREG(propio.st_mode) \
                or propio.st_nlink < 2 or not propio.st_ino:
            return False
        identidad = (propio.st_dev, propio.st_ino)
        nombres_dentro = 0
        for carpeta, subcarpetas, archivos in os.walk(base):
            if Path(carpeta) == base:
                # La maquinaria interna no es datos: un nombre
                # dentro de copias/, r/ o parquet no cuenta, así
                # que un enlace a un archivo suyo queda fuera.
                subcarpetas[:] = [
                    nombre for nombre in subcarpetas
                    if nombre.casefold()
                    not in self._RESERVADOS_CUENTA_SERVIDOR]
            # Un enlace simbólico a una carpeta no se sigue: sus
            # archivos no son nombres dentro de datos/.
            subcarpetas[:] = [
                nombre for nombre in subcarpetas
                if not os.path.islink(os.path.join(carpeta, nombre))]
            for archivo in archivos:
                if archivo.casefold() == "google_token.json" or \
                        archivo.casefold().startswith(
                            "llaves_cifradas.json"):
                    continue
                with contextlib.suppress(OSError):
                    estado = os.lstat(os.path.join(carpeta, archivo))
                    if stat.S_ISREG(estado.st_mode) \
                            and (estado.st_dev, estado.st_ino) \
                            == identidad:
                        nombres_dentro += 1
                        if nombres_dentro >= propio.st_nlink:
                            return False
        return True

    def _comprobar_carpeta_destino(
            self, carpeta: str, *, al_entregar: bool = False) -> Path:
        """Carpeta destino válida ahora, o error en llano.

        Ruta completa siempre; en servidor, carpeta del servidor
        contenida en la de la cuenta (sin carpeta de cuenta no se
        acepta ninguna, cerrado como la ruta vigilada). Al declarar
        tiene que existir y admitir escritura (se prueba con un
        temporal que se retira); al entregar se vuelve a comprobar
        todo, porque la carpeta pudo desaparecer o cambiar.
        """
        donde = "del servidor" if self.modo_servidor else "de este equipo"
        limpia = str(carpeta or "").strip()
        if len(limpia) > 1000 or "\x00" in limpia or "\n" in limpia \
                or "\r" in limpia:
            raise ValueError(
                "Esa carpeta no tiene forma de ruta. Escribe la ruta "
                f"completa de la carpeta destino {donde}.")
        es_windows = bool(re.match(r"^[A-Za-z]:[\\/]", limpia)) \
            or limpia.startswith("\\\\")
        if not es_windows and not Path(limpia).is_absolute():
            raise ValueError(
                "La carpeta destino tiene que ser la ruta completa "
                f"{donde}, desde la raíz o la unidad, no una ruta a "
                "medias: la pasada programada no puede adivinar la "
                "carpeta.")
        camino = Path(limpia)
        if self.modo_servidor:
            if self.datos_dir is None:
                raise ValueError(
                    "En el servidor no consta la carpeta de datos de "
                    "tu cuenta, así que no se puede declarar una "
                    "carpeta destino con seguridad: no es una carpeta "
                    "del disco de tu equipo. Pide a quien administra "
                    "que revise tu cuenta.")
            # Contenida y fuera de la maquinaria interna de
            # la cuenta (token, R, copias), enlaces incluidos.
            if not self._dentro_cuenta_servidor(camino):
                raise ValueError(
                    "En el servidor, la carpeta destino tiene que "
                    "estar dentro de la carpeta de datos de tu cuenta "
                    "en el servidor, fuera de sus carpetas internas: "
                    "no es una carpeta del disco de tu equipo ni de "
                    "otra cuenta. Pide a quien administra dónde dejar "
                    "el resultado en el servidor.")
        if not camino.exists():
            raise ValueError(
                f"La carpeta destino ya no existe {donde}: {limpia}. "
                "Vuelve a crearla o declara otra carpeta en "
                "«6 · Programar»."
                if al_entregar else
                f"No existe esa carpeta {donde}: {limpia}. Créala "
                "antes o declara otra carpeta que ya exista.")
        if not camino.is_dir():
            raise ValueError(
                f"Esa ruta {donde} no es una carpeta: {limpia}. "
                "Declara la carpeta donde dejar el archivo fechado.")
        if not al_entregar:
            # Permiso de escritura comprobado al declarar, con un
            # temporal que se retira en el acto: declarar una
            # carpeta donde luego no se puede escribir sería
            # prometer una entrega que fallará cada vez.
            prueba = camino / f".etlmaster-prueba-{_nuevo_id()}.tmp"
            try:
                descriptor = os.open(
                    prueba, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            except PermissionError:
                raise ValueError(
                    f"No hay permiso para escribir en esa carpeta "
                    f"{donde}: {limpia}. Declara una carpeta donde "
                    "ETLMaster pueda dejar el archivo.") from None
            except OSError as fallo:
                if es_error_espacio(fallo):
                    raise ValueError(MENSAJE_SIN_ESPACIO) from None
                raise ValueError(
                    f"No se ha podido comprobar la carpeta destino "
                    f"{donde}: {limpia}. Comprueba que existe y que "
                    "se puede escribir en ella.") from None
            try:
                os.close(descriptor)
            finally:
                with contextlib.suppress(OSError):
                    prueba.unlink()
        return camino

    def _destino_desde_datos(
            self, proyecto_id: str, datos: dict,
            actual: DestinoCarpeta | None = None,
    ) -> DestinoCarpeta | None:
        """Destino desde lo que manda la interfaz, validado en llano.

        Sin clave ``destino`` vale el actual (un cliente anterior
        que edita el horario no borra el destino sin decirlo);
        ``destino`` nulo lo quita, declarado; un dict lo declara
        entero y se valida antes de guardar nada: carpeta completa
        existente y escribible (en servidor, del servidor y
        contenida en la cuenta), salida del proyecto, formato de
         y personales solo con sí expreso.

        Si el dict es el destino ya
        declarado, tal cual, se conserva sin revalidarlo: editar
        el nombre o el horario no queda bloqueado porque la
        carpeta haya desaparecido o la salida se haya borrado (la
        entrega seguirá fallando en llano hasta arreglarlo, sin
        fingirse). Lo mismo si solo falta la salida porque el
        select quedó vacío al borrarse y el resto es el declarado.
        Cambiar cualquier parte sí se valida entero, como antes.
        """
        if "destino" not in datos:
            return actual
        if actual is not None and isinstance(datos.get("destino"), dict):
            crudo_previo = datos["destino"]
            formato_previo = str(
                crudo_previo.get("formato") or "csv").strip().lower()
            if formato_previo == "excel":
                formato_previo = "xlsx"
            salida_previa = str(
                crudo_previo.get("salida_id") or "").strip()
            decimal_previo = str(
                crudo_previo.get("decimal_csv")
                or actual.decimal_csv).strip().lower()
            if str(crudo_previo.get("carpeta") or "").strip() \
                    == actual.carpeta \
                    and formato_previo == actual.formato \
                    and decimal_previo == actual.decimal_csv \
                    and crudo_previo.get(
                        "incluir_personales", False) \
                    is actual.incluir_personales \
                    and salida_previa in ("", actual.salida_id):
                return actual
        crudo = datos.get("destino")
        if crudo is None:
            return None
        if not isinstance(crudo, dict):
            raise ValueError(
                "El destino en carpeta no ha llegado como se "
                "esperaba: declara carpeta, salida y formato, o "
                "quita el destino. No se ha guardado nada.")
        carpeta = str(crudo.get("carpeta") or "").strip()
        if not carpeta:
            raise ValueError(
                "Escribe la carpeta destino o quita el destino en "
                "carpeta. No se ha guardado nada.")
        formato = str(crudo.get("formato") or "csv").strip().lower()
        if formato == "excel":
            formato = "xlsx"
        if formato not in self._FORMATOS_DESTINO_TEXTO:
            raise ValueError(
                "El formato del archivo destino tiene que ser CSV, "
                "Excel o HTML congelado. No se ha guardado nada.")
        salida_id = str(crudo.get("salida_id") or "").strip()
        salida = self.repo.obtener_salida(salida_id) if salida_id else None
        if salida is None or salida.proyecto_id != proyecto_id:
            raise ValueError(
                "Elige una salida de este proyecto para dejar en la "
                "carpeta destino. No se ha guardado nada.")
        decimal_csv = str(
            crudo.get("decimal_csv")
            or (actual.decimal_csv if actual is not None else "coma")
        ).strip().lower()
        if decimal_csv not in DECIMALES_CSV:
            raise ValueError(
                "Los decimales del CSV tienen que ir con coma o "
                "con punto: elige una de las dos. No se ha "
                "guardado nada.")
        incluir = crudo.get("incluir_personales", False)
        if not isinstance(incluir, bool):
            raise ValueError(
                "Incluir los datos personales en el archivo destino "
                "tiene que ser un sí o un no expreso. No se ha "
                "guardado nada.")
        self._comprobar_carpeta_destino(carpeta)
        return DestinoCarpeta(
            carpeta=carpeta, salida_id=salida_id, formato=formato,
            incluir_personales=incluir, decimal_csv=decimal_csv)

    @staticmethod
    def _version_destino(
            actual: DestinoCarpeta | None, version_actual: int,
            nuevo: DestinoCarpeta | None) -> int:
        """Versión de la declaración de destino tras editar.

        Sube al declarar, quitar o cambiar la carpeta o la salida:
        el aviso de una entrega fallida es de aquella declaración
        y redeclarar un destino no lo resucita. Editar nombre u
        horario, o solo el formato o los personales con la misma
        carpeta y salida, no lo limpia: la carpeta que falló
        sigue siendo la declarada.
        """
        if (actual is None) != (nuevo is None):
            return version_actual + 1
        if actual is not None and nuevo is not None and (
                actual.carpeta, actual.salida_id) != (
                nuevo.carpeta, nuevo.salida_id):
            return version_actual + 1
        return version_actual

    def _tabla_destino_sin_personales(
            self, proyecto_id: str, tabla: Tabla,
    ) -> tuple[Tabla, list[str]]:
        """Tabla del archivo destino con personales ocultos.

        Misma red que exportar/compartir: columna personal (marca
        confirmada si la hay, si no detección) fuera entera, sus
        valores tapados también donde aparezcan en otras celdas y
        teléfono/correo en texto libre tapados por forma; lo
        declarado enseñable queda exento de la red libre.
        """
        nombres = [columna.nombre for columna in tabla.columnas]
        decisiones = self._decisiones_personales(proyecto_id, nombres)
        ocultadas = [
            variante
            for decision in decisiones if decision["personal"]
            for variante in decision.get("variantes")
            or [decision["columna"]]]
        ensenadas = [
            variante
            for decision in decisiones
            if not decision["personal"]
            and decision.get("mando") == "marca"
            for variante in decision.get("variantes")
            or [decision["columna"]]]
        filas = [dict(fila) for fila in tabla.filas]
        valores = {
            str(fila.get(columna)).strip()
            for fila in filas for columna in ocultadas
            if fila.get(columna) is not None
            and str(fila.get(columna)).strip()} if ocultadas else set()
        valores_ensenables = {
            str(fila.get(columna)).strip()
            for fila in filas for columna in ensenadas
            if fila.get(columna) is not None
            and str(fila.get(columna)).strip()} if ensenadas else set()
        filas = ocultar_valores_personales(
            filas, ocultadas, valores, red_libre=True,
            valores_ensenables=valores_ensenables)
        columnas = tuple(
            columna for columna in tabla.columnas
            if columna.nombre not in ocultadas)
        return Tabla(columnas=columnas, filas=tuple(filas)), ocultadas

    def _entregar_destino_carpeta(
            self, programacion: Programacion, terminada_en: datetime,
            plazo: float | None = None,
    ) -> tuple[str | None, str | None, str]:
        """Deja el archivo fechado tras la pasada buena.

        Solo se llama con la ejecución completada. Nunca pisa: el
        nombre lleva fecha y hora y, si ya hubiera uno igual, un
        sufijo; la escritura va a un temporal de la misma carpeta y
        el archivo aparece entero al enlazarlo/renombrarlo, nunca
        a medias como si fuera el bueno. Cualquier fallo (carpeta
        desaparecida, sin permiso, disco lleno, salida que ya no
        está) vuelve como error en llano sin fingir la entrega y
        sin tocar las cifras buenas ya guardadas.

        Returns:
            (ruta del archivo o ``None``, error en llano o ``None``,
            paso para el historial en llano).
        """
        destino = programacion.destino
        assert destino is not None
        formato_texto = self._FORMATOS_DESTINO_TEXTO[destino.formato]
        try:
            if plazo is not None \
                    and self._reloj_monotonico() >= plazo:
                raise ValueError(
                    "la pasada alcanzó su tope de duración declarado "
                    "(" + self._texto_segundos_pasada(
                        self.duracion_maxima_pasada_segundos)
                    + ") antes de dejar el archivo; no se entrega "
                    "fuera de tope ni a medias")
            carpeta = self._comprobar_carpeta_destino(
                destino.carpeta, al_entregar=True)
            salida = self.repo.obtener_salida(destino.salida_id)
            if salida is None \
                    or salida.proyecto_id != programacion.proyecto_id:
                raise ValueError(
                    "la salida declarada ya no existe en este "
                    "proyecto; declara otra salida en «6 · Programar»")
            guardado, _vigencia = self._guardado_y_vigencia(
                programacion.proyecto_id, salida.nodo_id)
            if guardado is None:
                raise ValueError(
                    "la salida declarada no tiene resultado guardado "
                    "que dejar en la carpeta")
            tabla_cruda = self._resultado_nodo_desde_guardado(guardado).tabla
            tabla = tabla_cruda
            nombre_visible = self._nombre_visible_salida(
                programacion.proyecto_id, salida)
            ocultadas: list[str] = []
            tapar = lambda texto: texto  # noqa: E731
            if not destino.incluir_personales:
                tabla, ocultadas = self._tabla_destino_sin_personales(
                    programacion.proyecto_id, tabla)
                # El nombre del archivo tampoco desnuda personales,
                # ni el título y la procedencia del HTML.
                nombres = [
                    columna.nombre for columna in tabla_cruda.columnas]
                decisiones = self._decisiones_personales(
                    programacion.proyecto_id, nombres)
                todas_ocultas = [
                    variante
                    for decision in decisiones if decision["personal"]
                    for variante in decision.get("variantes")
                    or [decision["columna"]]]
                valores = tuple(
                    fila.get(columna)
                    for fila in tabla_cruda.filas
                    for columna in todas_ocultas)
                tapar = lambda texto: (  # noqa: E731
                    tapar_valores_personales_en_texto(
                        texto, todas_ocultas, valores, red_libre=True))
                nombre_visible = tapar(nombre_visible)
            zona = self._zona_programar()
            if destino.formato == "html":
                # El HTML congelado
                # dice dentro qué salida es, cuándo se dejó y de
                # qué fuentes viene, como la foto del panel; no es la
                # tabla genérica «Datos» de una descarga. Sin
                # rutas del equipo: las fuentes por su nombre.
                proyecto = self.repo.obtener_proyecto(
                    programacion.proyecto_id)
                nodos, conexiones = self.repo.cargar_flujo(
                    programacion.proyecto_id)
                fuentes = {
                    fuente.id: fuente
                    for fuente in self.repo.listar_fuentes(
                        programacion.proyecto_id)}
                origenes = [
                    tapar(origen) for origen in self._origenes_de_nodo(
                        salida.nodo_id, nodos, conexiones, fuentes)]
                procedencia = [
                    f"Salida «{nombre_visible}»"
                    + (f" del proyecto «{tapar(proyecto.nombre)}»"
                       if proyecto is not None else "")
                    + f", dejada tras la pasada programada buena "
                    f"«{tapar(programacion.nombre)}» el "
                    f"{texto_instante(terminada_en, zona)}.",
                    ("Fuentes de esta salida: "
                     + ", ".join(f"«{origen}»" for origen in origenes)
                     + "." if origenes else
                     "Fuentes de esta salida: no consta ninguna "
                     "fuente conectada en el lienzo."),
                    f"{len(tabla.filas)} "
                    f"{_plural(len(tabla.filas), 'fila', 'filas')} "
                    "del resultado final de la salida.",
                    ("Datos personales incluidos, como declaraste "
                     "expresamente en esta programación: quien abra "
                     "este archivo los verá."
                     if destino.incluir_personales else
                     "Datos personales ocultos como en «Exportar» "
                     "del Dashboard"
                     + (f" (columnas ocultadas: "
                        f"{', '.join(ocultadas)})" if ocultadas else "")
                     + "."),
                    "Archivo HTML congelado: foto fija de ese "
                    "momento, sin JavaScript ni red; no se "
                    "actualiza solo y las cifras nuevas de la "
                    "próxima pasada irán en un archivo fechado "
                    "nuevo, sin pisar este.",
                ]
                contenido = escribir_html(
                    tabla, titulo=nombre_visible,
                    procedencia=procedencia)
            elif destino.formato == "csv":
                contenido = escribir_csv(tabla, destino.decimal_csv)
            else:
                contenido = _ESCRITORES[destino.formato](tabla)
            # El archivo destino también cuenta para la
            # cuota de la cuenta en servidor; si no cabe, no se
            # deja y la entrega fallida se declara como siempre,
            # sin fingirla ni pisar el archivo bueno anterior.
            if self.modo_servidor:
                self._comprobar_cuota_pasada(len(contenido), "destino")
            sello = terminada_en.astimezone(zona).strftime(
                "%Y-%m-%d %H-%M-%S")
            base = _nombre_archivo_destino(
                nombre_visible, sello, destino.formato)
            tallo, _, extension = base.rpartition(".")
            temporal = carpeta / f".etlmaster-temporal-{_nuevo_id()}.tmp"
            try:
                descriptor = os.open(
                    temporal, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                # Legible en la carpeta destino local (puede ser
                # la compartida de la empresa): como una descarga
                # normal. En servidor la carpeta es de la cuenta y
                # el archivo queda solo para su dueña (0600): otra
                # cuenta o usuario del servidor no lo lee por los
                # permisos aunque comparta máquina.
                if not self.modo_servidor:
                    with contextlib.suppress(OSError, AttributeError):
                        os.fchmod(descriptor, 0o644)
                try:
                    with os.fdopen(descriptor, "wb") as archivo:
                        archivo.write(contenido)
                        archivo.flush()
                        os.fsync(archivo.fileno())
                except BaseException:
                    with contextlib.suppress(OSError):
                        temporal.unlink()
                    raise
                # Aparece entero y nunca pisa: enlace duro atómico
                # que falla si el nombre ya existe (sufijo y otra
                # vez); donde el sistema de archivos no admite
                # enlaces, renombrado tras comprobar que no existe.
                numero = 1
                while True:
                    nombre = (
                        base if numero == 1
                        else f"{tallo} ({numero}).{extension}")
                    final = carpeta / nombre
                    try:
                        os.link(temporal, final)
                        break
                    except FileExistsError:
                        numero += 1
                        continue
                    except OSError as fallo_enlace:
                        if fallo_enlace.errno not in (
                                errno.EPERM, errno.EXDEV, errno.ENOTSUP,
                                getattr(errno, "EOPNOTSUPP", -1)):
                            raise
                        if final.exists():
                            numero += 1
                            continue
                        os.rename(temporal, final)
                        temporal = final
                        break
                if temporal != final:
                    with contextlib.suppress(OSError):
                        temporal.unlink()
            except BaseException:
                with contextlib.suppress(OSError):
                    temporal.unlink()
                raise
        except PermissionError:
            error = (
                f"no hay permiso para escribir en la carpeta "
                f"destino {destino.carpeta}; comprueba los permisos "
                "o declara otra carpeta en «6 · Programar»")
        except FileNotFoundError:
            error = (
                f"la carpeta destino ya no existe: "
                f"{destino.carpeta}; vuelve a crearla o declara "
                "otra carpeta en «6 · Programar»")
        except OSError as fallo:
            if fallo.errno == errno.ENAMETOOLONG:
                error = (
                    "el nombre del archivo es demasiado largo para "
                    "dejarlo en la carpeta destino; acorta el "
                    "nombre de la salida en «6 · Programar» o en "
                    "Trabajo y la próxima pasada buena lo dejará")
            elif es_error_espacio(fallo):
                error = (
                    "no hay espacio suficiente en el disco de la "
                    "carpeta destino; libera espacio y la próxima "
                    "pasada buena lo dejará")
            else:
                error = (
                    f"no se ha podido escribir en la carpeta destino "
                    f"{destino.carpeta}; comprueba que la carpeta "
                    "sigue ahí y se puede escribir en ella")
        except ValueError as fallo:
            error = str(fallo)
        except Exception:
            error = (
                f"algo ha fallado al preparar el archivo "
                f"{formato_texto} para la carpeta destino "
                f"{destino.carpeta}")
        else:
            personales = (
                "con los datos personales incluidos, como declaraste "
                "expresamente en esta programación"
                if destino.incluir_personales else
                "con los datos personales ocultos como en "
                "«Exportar» del Dashboard"
                + (f" (columnas ocultadas: {', '.join(ocultadas)})"
                   if ocultadas else ""))
            paso = (
                f"Destino en carpeta: resultado dejado en "
                f"{final} ({formato_texto}"
                + (f" con decimales con {destino.decimal_csv}"
                   if destino.formato == "csv" else "")
                + f", {len(tabla.filas)} "
                f"{_plural(len(tabla.filas), 'fila', 'filas')}, "
                f"{personales}). Archivo fechado nuevo: no se ha "
                "pisado ningún archivo anterior de la carpeta.")
            return str(final), None, paso
        paso = (
            f"Destino en carpeta: NO se ha dejado el archivo "
            f"{formato_texto} en {destino.carpeta}: {error}. Las "
            "cifras nuevas de esta pasada buena sí quedan guardadas "
            "en ETLMaster, pero la entrega en la carpeta no se "
            "finge hecha y ningún archivo anterior se ha pisado.")
        return None, error, paso

    def _paso_destino_no_entregado(
            self, programacion: Programacion) -> str | None:
        """Paso de destino cuando la pasada no fue buena, o ``None``."""
        if programacion.destino is None:
            return None
        return (
            "Destino en carpeta: no se ha dejado ningún archivo "
            f"nuevo en {programacion.destino.carpeta} en esta vez, "
            "para no entregar cifras viejas como nuevas; el "
            "archivo bueno anterior, si lo hay, queda intacto.")

    def _avisar_sistema(self, titulo: str, mensaje: str) -> str:
        """Notificación del sistema best-effort y su declaración llana.

        Nunca correo y nunca rompe la pasada: si no se puede
        avisar, el historial declara por qué y mandan el historial y
        el aviso en el proyecto. En modo servidor no se intenta y se
        declara no disponible.
        """
        try:
            if self._notificador is not None:
                resultado = self._notificador(titulo, mensaje)
            else:
                resultado = notificaciones.notificar_sistema(
                    titulo, mensaje, modo_servidor=self.modo_servidor)
        except Exception:
            resultado = {
                "intentada": True, "entregada": False,
                "motivo": "la notificación del sistema ha fallado"}
        if isinstance(resultado, dict) and resultado.get("entregada"):
            return " Se ha avisado con una notificación del sistema."
        motivo_no = (
            str(resultado.get("motivo") or "").strip()
            if isinstance(resultado, dict) else "")
        return (
            " No se ha podido avisar con una notificación del sistema"
            + (f" ({motivo_no})" if motivo_no else "")
            + "; el aviso queda en el proyecto. Nunca se avisa por correo.")

    def _notificar_destino_no_entregado(
            self, proyecto_nombre: str, programacion_nombre: str,
            motivo: str) -> str:
        """Notificación best-effort de entrega en carpeta fallida.

        La pasada de datos fue buena y sus cifras quedan; lo que
        falló es dejar el archivo. Es la única notificación de esa
        pasada: no se suma un acierto encima del aviso.
        """
        titulo = "ETLMaster: resultado no dejado en la carpeta"
        mensaje = (
            f"«{programacion_nombre}» de «{proyecto_nombre}» se ha "
            "ejecutado bien y las cifras nuevas quedan guardadas, "
            f"pero el archivo no se ha podido dejar en la carpeta "
            f"destino: {motivo} Mira el aviso en «6 · Programar».")
        return self._avisar_sistema(titulo, mensaje)

    def _notificar_pasada_terminada_bien(
            self, proyecto_nombre: str, programacion_nombre: str,
            *, foto_fallo_interno: bool = False,
            avisos_fallo_interno: bool = False,
            persona_durante_ejecucion: bool = False) -> str:
        """Notificación de la pasada buena: acierto corto o aviso.

        Acierto corto solo si terminó bien del todo. Si la foto de
        cierre o los avisos no se pudieron comprobar por un fallo
        interno, o la persona editó durante la ejecución y las
        cifras son del flujo anterior, el aviso lleva ese detalle:
        no se vende como acierto limpio lo que no lo fue del todo.
        """
        if foto_fallo_interno or avisos_fallo_interno:
            # Concordancia con el sujeto: la foto sola va en
            # singular; los avisos, o foto y avisos, en plural.
            que, verbo = (
                ("la foto de cierre y los avisos",
                 "no se han podido comprobar")
                if foto_fallo_interno and avisos_fallo_interno else
                ("la foto de cierre", "no se ha podido comprobar")
                if foto_fallo_interno else
                ("los avisos", "no se han podido comprobar"))
            titulo = "ETLMaster: pasada terminada con un aviso"
            if persona_durante_ejecucion:
                # Ambos detalles materiales en el mismo aviso: lo
                # no comprobado y que las cifras son del flujo
                # anterior, sin el cambio guardado durante.
                mensaje = (
                    f"«{programacion_nombre}» de «{proyecto_nombre}» "
                    "se ha ejecutado bien con el flujo anterior y "
                    "las cifras nuevas quedan guardadas, pero "
                    f"{que} {verbo} en esta pasada; tu cambio "
                    "guardado durante la ejecución no está en estas "
                    "cifras y mandará en la próxima pasada. Mira el "
                    "detalle en «6 · Programar».")
            else:
                mensaje = (
                    f"«{programacion_nombre}» de «{proyecto_nombre}» "
                    "se ha ejecutado bien y las cifras nuevas quedan "
                    f"guardadas, pero {que} {verbo} "
                    "en esta pasada. Mira el detalle en "
                    "«6 · Programar».")
        elif persona_durante_ejecucion:
            titulo = "ETLMaster: pasada terminada con un aviso"
            mensaje = (
                f"«{programacion_nombre}» de «{proyecto_nombre}» se "
                "ha ejecutado bien con el flujo anterior: tu cambio "
                "guardado durante la ejecución no está en estas "
                "cifras y mandará en la próxima pasada. Mira el "
                "detalle en «6 · Programar».")
        else:
            titulo = "ETLMaster: pasada terminada bien"
            mensaje = (
                f"«{programacion_nombre}» de «{proyecto_nombre}»: "
                "✓ Operación correcta. Las cifras nuevas quedan "
                "guardadas.")
        return self._avisar_sistema(titulo, mensaje)

    def _notificar_pasada_con_errores(
            self, proyecto_nombre: str, programacion_nombre: str) -> str:
        """Notificación con detalle de la pasada terminada con errores.

        Terminó, pero no bien: avisa con detalle y nunca se
        presenta como acierto.
        """
        titulo = "ETLMaster: pasada terminada con errores"
        mensaje = (
            f"«{programacion_nombre}» de «{proyecto_nombre}» ha "
            "terminado con errores y no se presenta como buena. "
            "Mira el detalle en «6 · Programar».")
        return self._avisar_sistema(titulo, mensaje)
