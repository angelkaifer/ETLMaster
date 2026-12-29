"""Rutas vigiladas: traer las fuentes de la pasada.

La ruta que la persona declara se relee en cada pasada; si el
archivo cambió de forma o no se puede traer, la pasada lo dice
en llano y conserva lo anterior.
"""

import hashlib
import os
import re
import string
import time
from datetime import datetime
from pathlib import Path

from etlmaster.datos.esquema import es_error_espacio
from etlmaster.dominio.constantes import TIPOS_ARCHIVO
from etlmaster.dominio.dominio import Fuente
from etlmaster.dominio.tipos import encaja, es_vacio, nombre_visible_tipo
from etlmaster.entrada.formatos import leer_archivo_con_avisos
from etlmaster.entrada.formatos_comun import (
    EleccionGuardadaAusenteError,
    EleccionInvalidaError,
    EleccionNecesariaError,
    validar_opciones_lectura,
)
from etlmaster.programacion.llaves import ErrorLlave
from etlmaster.programacion.programacion import texto_instante

from .comun import _FalloTraidaReintentable, _miles, _plural, _tipo_archivo
from .resumenes import _cadencia_dias_fuente


class _Rutas:
    @staticmethod
    def _ruta_vigilada(fuente: Fuente) -> str | None:
        """Ruta vigilada declarada de una fuente archivo, o ``None``."""
        if fuente.origen != "archivo":
            return None
        ruta = str((fuente.detalle or {}).get("ruta_vigilada") or "").strip()
        return ruta or None

    @staticmethod
    def _opciones_lectura_guardadas(fuente: Fuente) -> dict:
        """Elección de lectura guardada al cargar la fuente.

        Hoja, separador, lista, archivo del ZIP, tabla SQLite o
        columnas de ancho fijo tal cual los eligió la persona al
        subir o volver a cargar; negocio como datos en ``detalle``
        (sin migración). Una fuente vieja sin elección guardada
        devuelve ``{}``: no se inventa ninguna, y si el archivo
        renovado trae varias tablas posibles la pasada desatendida
        no adivina, avisa pidiendo recargar eligiendo. Un valor
        corrupto o importado que no vale como elección (separador
        inventado, ancho fijo solapado…) no se descarta en silencio
        para adivinar otra cosa: sale ``EleccionInvalidaError`` y
        la pasada avisa de qué elección guardada no vale y de la
        salida, sin reintento de archivo a medio guardar.
        """
        return validar_opciones_lectura(
            (fuente.detalle or {}).get("opciones_lectura"))

    @staticmethod
    def _detalle_con_opciones_lectura(
        detalle: dict, opciones: dict | None
    ) -> dict:
        """Detalle con la elección de esta carga, o sin ella si no hubo.

        La última carga manual manda entera: si la persona vuelve a
        cargar sin tener que elegir (libro de una hoja, separador
        claro), la elección anterior se retira, porque si no la
        pasada seguiría exigiendo la hoja vieja aunque la persona ya
        aceptó el archivo nuevo tal cual y no tendría forma de
        cambiarla desde la pantalla de elección.
        """
        resultado = dict(detalle or {})
        # La carga ya validó la elección en el lector; validar otra
        # vez al guardar garantiza que nunca queda guardada una
        # elección que la pasada no pueda honrar.
        limpias = validar_opciones_lectura(opciones)
        if limpias:
            resultado["opciones_lectura"] = limpias
        else:
            resultado.pop("opciones_lectura", None)
        return resultado

    def _carpeta_llana(self, ruta: str, completa: bool = False) -> str:
        """Carpeta de un archivo en llano: «Documentos › Ventas».

        Relativa a la carpeta personal (o a la de la cuenta en
        servidor), con los nombres conocidos en español. Fuera de
        ella se distingue el sitio: en otra unidad, «D: › Datos»;
        en red, «\\\\servidor\\recurso › Datos»; en el resto
        del disco, las dos últimas carpetas. Con ``completa`` se
        enseñan todas las carpetas desde su sitio —la carpeta
        personal o la raíz del equipo—, para desempatar
        candidatas que en corto se llamarían igual: «datos» en la
        raíz no es «datos» en la carpeta personal.
        """
        conocidas = {
            "documents": "Documentos", "documentos": "Documentos",
            "desktop": "Escritorio", "escritorio": "Escritorio",
            "downloads": "Descargas", "descargas": "Descargas",
            "pictures": "Imágenes", "imágenes": "Imágenes",
            "music": "Música", "videos": "Vídeos",
            "onedrive": "OneDrive",
        }

        def en_llano(partes: list[str]) -> list[str]:
            return [conocidas.get(parte.lower(), parte)
                    for parte in partes]

        texto = str(ruta).replace("\\", "/")
        # Red (UNC): el recurso manda, se enseña entero. En
        # servidor no se enseña la estructura del servidor.
        if texto.startswith("//") and not self.modo_servidor:
            partes = [parte for parte in texto.split("/") if parte]
            if len(partes) >= 2:
                recurso = "\\\\" + partes[0] + "\\" + partes[1]
                carpetas = en_llano(partes[2:-1])
                return " › ".join([recurso, *carpetas])
            return "su carpeta de red"
        camino = Path(texto)
        carpeta = camino.parent
        base = self.datos_dir if self.modo_servidor else Path.home()
        if base is not None:
            try:
                relativa = carpeta.resolve().relative_to(
                    Path(base).resolve())
            except (ValueError, OSError):
                relativa = None
            if relativa is not None:
                partes = en_llano(list(relativa.parts))
                sitio = ("tu carpeta del servidor"
                         if self.modo_servidor
                         else "tu carpeta personal")
                if not partes:
                    return sitio
                if completa:
                    return " › ".join([sitio, *partes])
                return " › ".join(partes)
        # Fuera de la carpeta personal, en otra unidad de Windows
        # la letra distingue el sitio: «D: › Datos», entera. En
        # servidor, solo las dos últimas carpetas de abajo.
        unidad = re.match(r"^([A-Za-z]:)(?:/|$)", texto)
        if unidad and not self.modo_servidor:
            partes = [parte for parte in texto[2:].split("/")
                      if parte]
            carpetas = en_llano(partes[:-1])
            return " › ".join([unidad.group(1), *carpetas])
        partes = en_llano(
            [parte for parte in carpeta.parts if parte != "/"])
        if not partes:
            return "la raíz del equipo"
        if completa:
            return " › ".join(["la raíz del equipo", *partes])
        return " › ".join(partes[-2:])

    def _mesa_fuente(self, fuente: Fuente) -> dict | None:
        """Estado de la mesa de una fuente archivo para Programar.

        Sin archivo elegido, listo (está donde se guardó) o no se
        encuentra (se movió o renombró: la pasada no trae otro).
        La ruta completa viaja plegada: solo se ve si se pide.
        """
        if fuente.origen != "archivo":
            return None
        ruta = self._ruta_vigilada(fuente)
        if not ruta:
            return {
                "estado": "sin_elegir", "archivo": None,
                "carpeta": None, "ruta_completa": None,
                "texto": ("El programa guarda solo dónde vive "
                          "y lo traerá de ahí en cada pasada. Sin "
                          "archivo en la mesa, la pasada no se "
                          "ejecutará."),
            }
        archivo = Path(ruta.replace("\\", "/")).name
        carpeta = self._carpeta_llana(ruta)
        # Un enlace no es donde vive el archivo: si en su sitio
        # ahora hay un enlace, no consta el archivo de verdad y
        # no se da por listo, porque mañana podría apuntar a otro.
        if Path(ruta).is_file() and not Path(ruta).is_symlink():
            return {
                "estado": "listo", "archivo": archivo,
                "carpeta": carpeta, "ruta_completa": ruta,
                "texto": "✓ Se traerá de aquí en cada pasada",
            }
        return {
            "estado": "no_se_encuentra", "archivo": archivo,
            "carpeta": carpeta, "ruta_completa": ruta,
            "texto": ("No se encuentra: puede que se haya movido "
                      "o renombrado. La pasada no se ejecutará a "
                      "medias ni traerá otro archivo por error."),
        }

    def _texto_ruta_vigilada(self, fuente: Fuente) -> str:
        """Declaración llana de dónde traerá la pasada el archivo."""
        if fuente.origen != "archivo":
            return ""
        mesa = self._mesa_fuente(fuente)
        if mesa["estado"] == "listo":
            return (
                f"✓ Se traerá de aquí en cada pasada: "
                f"«{mesa['archivo']}» en {mesa['carpeta']}. Si lo "
                "renuevas en el mismo sitio con el mismo nombre, "
                "cada pasada trae el de ahora."
            )
        if mesa["estado"] == "no_se_encuentra":
            return (
                f"No se encuentra «{mesa['archivo']}» en "
                f"{mesa['carpeta']}: puede que se haya movido o "
                "renombrado. La pasada no se ejecutará a medias; "
                "vuelve a elegirlo en su mesa de «6 · Programar»."
            )
        return (
            "Todavía sin archivo en su mesa: suéltalo o elígelo "
            "en «6 · Programar» y el programa guardará solo "
            "dónde vive. Sin eso, la pasada no puede traer este "
            "archivo sola y no se ejecutará."
        )

    def declarar_ruta_vigilada(
        self, proyecto_id: str, fuente_id: str, ruta: str | None
    ) -> dict:
        """Declara o quita la ruta vigilada de una fuente archivo.

        La ruta es donde el archivo se renueva (misma carpeta, mismo
        nombre: el caso del Excel de cada mes). Declararla no trae
        ni ejecuta nada: solo deja dicho de dónde releerá la pasada
        programada. Ruta vacía o nula la quita, declarado.

        En local la ruta es de este equipo; en servidor, una ruta
        del servidor (nunca del disco de quien entra desde su
        equipo) y, si la cuenta tiene carpeta de datos propia,
        tiene que vivir dentro de ella: una programación no es la
        vía para leer archivos de otras cuentas del servidor.

        Args:
            proyecto_id: id del proyecto activo.
            fuente_id: id de la fuente archivo.
            ruta: ruta absoluta del archivo, o vacía para quitarla.

        Returns:
            Detalle de la fuente con su ruta y el mensaje en llano.

        Raises:
            ValueError: en llano si la fuente no es un archivo, la
                ruta no es absoluta, no existe, es una carpeta, su
                tipo no encaja con la fuente o en servidor sale de
                la carpeta de la cuenta. Nada guardado.
        """
        self._proyecto_o_error(proyecto_id)
        self._comprobar_no_ejecutando(proyecto_id)
        fuente = self._fuente_o_error(proyecto_id, fuente_id)
        if fuente.origen == "foto":
            raise ValueError(
                f"«{fuente.nombre}» es una foto fija: no se actualiza, "
                "así que no tiene ruta que vigilar. No se ha guardado nada."
            )
        if fuente.origen != "archivo":
            raise ValueError(
                f"«{fuente.nombre}» no es un archivo: su origen ya se "
                "trae solo desde lo guardado y no necesita ruta "
                "vigilada. No se ha guardado nada."
            )
        limpia = str(ruta or "").strip()
        detalle = dict(fuente.detalle or {})
        if not limpia:
            detalle.pop("ruta_vigilada", None)
            fuente.detalle = detalle
            self.repo.guardar_fuente(fuente)
            resultado = self._detalle_fuente(fuente)
            resultado["mensaje"] = (
                f"Ruta vigilada de «{fuente.nombre}» quitada: la "
                "pasada programada no podrá traer este archivo sola "
                "y no se ejecutará hasta que declares una ruta."
            )
            return resultado
        donde = "del servidor" if self.modo_servidor else "de este equipo"
        if len(limpia) > 1000 or "\x00" in limpia or "\n" in limpia or "\r" in limpia:
            raise ValueError(
                "Esa ruta no tiene forma de ruta de archivo. Escribe la "
                f"ruta completa {donde}, por ejemplo la carpeta y el "
                "nombre del Excel renovado. No se ha guardado nada."
            )
        es_windows = bool(re.match(r"^[A-Za-z]:[\\/]", limpia)) or limpia.startswith("\\\\")
        if not es_windows and not Path(limpia).is_absolute():
            raise ValueError(
                "La ruta vigilada tiene que ser la ruta completa "
                f"{donde}, desde la raíz o la unidad, no una ruta a "
                "medias: la pasada programada no puede adivinar la "
                "carpeta. No se ha guardado nada."
            )
        camino = Path(limpia)
        if self.modo_servidor:
            # Guard cerrado: sin carpeta de la
            # cuenta no hay dónde comprobar que la ruta es de esta
            # cuenta, así que no se acepta ninguna, nunca se abre.
            if self.datos_dir is None:
                raise ValueError(
                    "En el servidor no consta la carpeta de datos de "
                    "tu cuenta, así que no se puede declarar una "
                    "ruta vigilada con seguridad: no es una ruta del "
                    "disco de tu equipo. Pide a quien administra que "
                    "revise tu cuenta. No se ha guardado nada."
                )
            # Contenida y fuera de la maquinaria interna de
            # la cuenta (el token de Google nunca es una fuente).
            if not self._dentro_cuenta_servidor(camino):
                raise ValueError(
                    "En el servidor, la ruta vigilada tiene que estar "
                    "dentro de la carpeta de datos de tu cuenta en el "
                    "servidor, fuera de sus archivos internos: no es "
                    "una ruta del disco de tu equipo ni de otra "
                    "cuenta. Pide a quien administra dónde dejar el "
                    "archivo renovado en el servidor. No se ha "
                    "guardado nada."
                )
        if Path(limpia).is_dir():
            raise ValueError(
                "Esa ruta es una carpeta, no el archivo: declara la "
                "ruta completa hasta el archivo renovado, con su "
                "nombre. No se ha guardado nada."
            )
        tipo_ruta = _tipo_archivo(Path(limpia.replace("\\", "/")).name)
        if tipo_ruta not in TIPOS_ARCHIVO and not tipo_ruta.endswith(".gz"):
            raise ValueError(
                f"«{Path(limpia).name}» no es un tipo de archivo que "
                "ETLMaster sepa leer. Declara la ruta del archivo de "
                f"datos de «{fuente.nombre}». No se ha guardado nada."
            )
        if fuente.tipo_archivo and tipo_ruta != fuente.tipo_archivo:
            raise ValueError(
                f"La ruta apunta a un archivo .{tipo_ruta} y "
                f"«{fuente.nombre}» es .{fuente.tipo_archivo}: la ruta "
                "vigilada tiene que ser el mismo archivo renovado, con "
                "el mismo nombre y tipo. No se ha guardado nada."
            )
        camino = Path(limpia)
        if camino.is_symlink():
            raise ValueError(
                "Esa ruta es un enlace a otro archivo, no donde "
                "vive el archivo: mañana el enlace podría apuntar "
                "a otro y la pasada traería ese otro por error. "
                "Declara la ruta del archivo de verdad, en la "
                "carpeta donde se renueva. No se ha guardado nada."
            )
        if not camino.is_file():
            raise ValueError(
                f"No existe ningún archivo en esa ruta {donde}. "
                "Comprueba la carpeta y el nombre tal cual, con el "
                "archivo ya dejado ahí, y vuelve a declararla. No se "
                "ha guardado nada."
            )
        detalle["ruta_vigilada"] = limpia
        fuente.detalle = detalle
        self.repo.guardar_fuente(fuente)
        self._actividad_segura(
            proyecto_id,
            f"Ruta vigilada declarada para «{fuente.nombre}» "
            f"({'servidor' if self.modo_servidor else 'este equipo'}): "
            "la pasada programada releerá ese archivo.",
            self._ahora(),
        )
        resultado = self._detalle_fuente(fuente)
        resultado["mensaje"] = (
            f"Ruta vigilada de «{fuente.nombre}» guardada."
        )
        return resultado

    # Carpetas que la búsqueda de la mesa no recorre nunca:
    # maquinaria interna, no sitios donde la persona deja su
    # archivo renovado.
    _CARPETAS_FUERA_MESA = frozenset({
        "appdata", "node_modules", ".git", "__pycache__", ".venv",
        "venv", ".cache", ".local", ".mozilla", ".npm",
        ".pub-cache", ".gradle", ".m2", ".nuget", ".cargo",
        ".rustup", "$recycle.bin",
        "system volume information",
    })
    # Maquinaria del sistema junto a la raíz de cada unidad: una
    # carpeta con ese nombre dentro de los datos de la persona
    # sí se recorre, porque ahí manda ella.
    _SISTEMA_EN_RAIZ_MESA = frozenset({
        "windows", "program files", "program files (x86)",
        "programdata", "recovery", "config.msi", "msocache",
        "proc", "sys", "dev", "run", "boot", "efi", "snap",
        "usr", "lib", "lib64", "bin", "sbin", "etc",
    })
    # Topes de la búsqueda: recorrer todo el equipo sin colgar la
    # pantalla. Si se agotan sin terminar, no se guarda a ciegas.
    _MESA_TIEMPO_MAX = 110
    _MESA_CARPETAS_MAX = 1_500_000
    _MESA_PROFUNDIDAD_MAX = 16

    @staticmethod
    def _recurso_red_desde_clave(clave: str) -> str | None:
        """Recurso de red de una clave del Explorador, o ``None``.

        Windows anota cada recurso de red abierto en el
        Explorador como «##servidor#recurso», también cuando no
        tiene letra de unidad; de ahí sale «\\\\servidor\\recurso»,
        que es donde la búsqueda puede entrar a localizar.
        """
        if not clave.startswith("##"):
            return None
        partes = [parte for parte in clave[2:].split("#") if parte]
        if len(partes) < 2:
            return None
        return "\\\\" + partes[0] + "\\" + partes[1]

    def _raices_red_mesa(self) -> list[Path]:
        """Recursos de red sin letra de unidad donde localizar.

        El navegador no entrega la ruta de lo soltado, así que
        un archivo en «\\\\servidor\\recurso» sin letra solo se
        puede localizar entrando en ese recurso: se toman los
        que la persona ya ha abierto en el Explorador, que es
        de donde acaba de elegir o soltar el archivo. Sin
        constancia de ninguno, no se adivina ningún servidor.
        """
        if self.modo_servidor or os.name != "nt":
            return []
        try:
            import winreg
        except ImportError:
            return []
        raices: list[Path] = []
        try:
            with winreg.OpenKey(
                    winreg.HKEY_CURRENT_USER,
                    "Software\\Microsoft\\Windows\\CurrentVersion"
                    "\\Explorer\\MountPoints2") as clave:
                indice = 0
                while True:
                    try:
                        nombre = winreg.EnumKey(clave, indice)
                    except OSError:
                        break
                    indice += 1
                    recurso = self._recurso_red_desde_clave(nombre)
                    if recurso and Path(recurso) not in raices:
                        raices.append(Path(recurso))
        except OSError:
            return []
        return raices

    def _raices_mesa(self) -> list[Path]:
        """Raíces donde localizar el archivo soltado o elegido.

        En local, todo el equipo: primero la carpeta personal,
        que es lo habitual, después cada unidad (en Windows,
        cada letra que exista) o la raíz del disco, y los
        recursos de red sin letra de unidad ya abiertos en el
        Explorador. En servidor, solo la carpeta de datos de
        la cuenta.
        """
        if self.modo_servidor:
            if self.datos_dir is None:
                raise ValueError(
                    "En el servidor no consta la carpeta de datos "
                    "de tu cuenta, así que no se puede guardar "
                    "dónde vive el archivo con seguridad. Pide a "
                    "quien administra que revise tu cuenta. No se "
                    "ha guardado nada."
                )
            return [Path(self.datos_dir)]
        raices = [Path.home()]
        if os.name == "nt":
            for letra in string.ascii_uppercase:
                unidad = Path(f"{letra}:\\")
                if unidad.is_dir():
                    raices.append(unidad)
        else:
            raices.append(Path("/"))
        raices.extend(self._raices_red_mesa())
        return raices

    def _buscar_archivo_mesa(
            self, nombre: str,
            contenido: bytes) -> tuple[list[Path], bool]:
        """Sitios del equipo con ese mismo archivo, idéntico entero.

        El navegador no entrega la ruta de lo soltado o elegido,
        solo el nombre y el contenido; en local el programa vive
        en el mismo equipo y localiza dónde vive buscando en todo
        el equipo —la carpeta personal, otra unidad, una carpeta
        fuera del perfil, un recurso de red sin letra— un archivo
        con el mismo nombre y tamaño
        y la misma huella. En servidor, solo dentro de la carpeta
        de datos de la cuenta. No se recorren la maquinaria del
        sistema ni los enlaces: un enlace no es donde vive el
        archivo y mañana podría apuntar a otro. Acotado en
        profundidad, carpetas y tiempo.

        Returns:
            Los sitios encontrados, sin repetir, y si la
            búsqueda recorrió todo lo que tenía que recorrer.
            Sin terminar no se guarda a ciegas: podría haber otra
            copia idéntica en lo no recorrido.
        """
        huella = hashlib.sha256(contenido).hexdigest()
        buscado = nombre.lower()
        encontrados: list[Path] = []
        vistos: set[str] = set()
        recorridas: set[str] = set()
        limite = time.monotonic() + self._MESA_TIEMPO_MAX
        carpetas = 0
        for raiz in self._raices_mesa():
            if not raiz.is_dir():
                continue
            clave_raiz = os.path.normcase(str(raiz))
            if clave_raiz in recorridas:
                continue
            recorridas.add(clave_raiz)
            pila: list[tuple[Path, int]] = [(raiz, 0)]
            while pila:
                carpeta, profundidad = pila.pop()
                carpetas += 1
                if carpetas > self._MESA_CARPETAS_MAX or (
                        carpetas % 512 == 0
                        and time.monotonic() > limite):
                    return encontrados, False
                try:
                    with os.scandir(carpeta) as entradas:
                        lista = list(entradas)
                except OSError:
                    continue
                for entrada in lista:
                    try:
                        if entrada.is_dir(follow_symlinks=False):
                            if profundidad >= \
                                    self._MESA_PROFUNDIDAD_MAX:
                                continue
                            nombre_carpeta = entrada.name.lower()
                            if nombre_carpeta in \
                                    self._CARPETAS_FUERA_MESA:
                                continue
                            if profundidad == 0 and nombre_carpeta \
                                    in self._SISTEMA_EN_RAIZ_MESA:
                                continue
                            if os.path.normcase(entrada.path) \
                                    in recorridas:
                                continue
                            pila.append(
                                (Path(entrada.path),
                                 profundidad + 1))
                        elif entrada.name.lower() == buscado and \
                                not entrada.is_symlink() and \
                                entrada.is_file(
                                    follow_symlinks=False):
                            camino = Path(entrada.path)
                            if entrada.stat().st_size != \
                                    len(contenido):
                                continue
                            if hashlib.sha256(
                                    camino.read_bytes()
                                    ).hexdigest() != huella:
                                continue
                            if self.modo_servidor and not \
                                    self._dentro_cuenta_servidor(
                                        camino):
                                continue
                            clave = os.path.normcase(
                                str(camino.resolve()))
                            if clave in vistos:
                                continue
                            vistos.add(clave)
                            encontrados.append(camino)
                    except OSError:
                        continue
        return encontrados, True

    def elegir_archivo_pasada(
            self, proyecto_id: str, fuente_id: str, nombre: str,
            contenido: bytes, candidata: str | None = None) -> dict:
        """Deja en la mesa el archivo soltado o elegido en Programar.

        El programa guarda solo dónde vive: localiza en todo el
        equipo el archivo idéntico a lo soltado, esté en la
        carpeta personal, en otra unidad o fuera del perfil, y
        guarda su ruta completa. Un solo sitio, queda guardado;
        varios sitios idénticos, no adivina y devuelve las
        carpetas para que la persona toque la suya (la segunda
        llamada trae esa candidata y se comprueba que sigue
        siendo el mismo archivo); ningún sitio, lo dice en llano
        y no guarda nada. Nunca otro por error.

        Returns:
            Dict con ``mensaje`` y la mesa ya lista, o con
            ``necesita_elegir`` y ``candidatas`` sin guardar nada.

        Raises:
            ValueError: en llano si la fuente no es un archivo,
                el tipo no encaja con la fuente o no se localiza
                dónde vive el archivo en el equipo.
        """
        self._proyecto_o_error(proyecto_id)
        self._comprobar_no_ejecutando(proyecto_id)
        fuente = self._fuente_o_error(proyecto_id, fuente_id)
        if fuente.origen != "archivo":
            raise ValueError(
                f"«{fuente.nombre}» no es un archivo: se trae "
                "solo desde su origen guardado y no tiene mesa. "
                "No se ha guardado nada."
            )
        limpio = Path(str(nombre or "").replace("\\", "/")).name
        tipo = _tipo_archivo(limpio)
        if tipo not in TIPOS_ARCHIVO and not tipo.endswith(".gz"):
            raise ValueError(
                f"«{limpio}» no es un tipo de archivo que "
                "ETLMaster sepa leer. Suelta el archivo de datos "
                f"de «{fuente.nombre}». No se ha guardado nada."
            )
        if fuente.tipo_archivo and tipo != fuente.tipo_archivo:
            raise ValueError(
                f"«{limpio}» es .{tipo} y «{fuente.nombre}» es "
                f".{fuente.tipo_archivo}: en la mesa va el mismo "
                "archivo renovado, con el mismo tipo. No se ha "
                "guardado nada."
            )
        if candidata:
            camino = Path(str(candidata))
            if camino.is_symlink():
                raise ValueError(
                    "Esa carpeta guarda un enlace a otro archivo, "
                    "no el archivo de verdad: mañana el enlace "
                    "podría apuntar a otro y la pasada traería ese "
                    "otro por error. Vuelve a soltarlo o elegirlo "
                    "en la mesa desde donde vive el archivo. No se "
                    "ha guardado nada."
                )
            huella = hashlib.sha256(contenido).hexdigest()
            try:
                mismo = (
                    not camino.is_symlink()
                    and camino.is_file()
                    and camino.name.lower() == limpio.lower()
                    and camino.stat().st_size == len(contenido)
                    and hashlib.sha256(
                        camino.read_bytes()).hexdigest() == huella)
            except OSError:
                mismo = False
            if not mismo:
                raise ValueError(
                    "Ese sitio ya no tiene el archivo tal cual lo "
                    "soltaste: puede que se haya movido o "
                    "renovado entre medias. Vuelve a soltarlo o "
                    "elegirlo en la mesa. No se ha guardado nada."
                )
            sitios = [camino]
            busqueda_completa = True
        else:
            sitios, busqueda_completa = self._buscar_archivo_mesa(
                limpio, contenido)
        if not sitios:
            if self.modo_servidor:
                raise ValueError(
                    f"No se ha encontrado «{limpio}» en tu "
                    "carpeta del servidor: el programa solo "
                    "guarda dónde vive si el archivo está "
                    "guardado ahí tal cual lo has soltado. "
                    "Déjalo en tu carpeta del servidor, sin "
                    "renombrarlo después, y vuelve a soltarlo o "
                    "elegirlo en la mesa. No se ha guardado nada "
                    "y la pasada no traerá otro archivo por "
                    "error."
                )
            if not busqueda_completa:
                raise ValueError(
                    f"No se ha localizado dónde vive «{limpio}» "
                    "en este equipo: la búsqueda no ha terminado "
                    "de recorrerlo entero, así que no consta si "
                    "sigue guardado tal cual lo has soltado. "
                    "Vuelve a soltarlo o elegirlo en la mesa. "
                    "No se ha guardado nada y la pasada no "
                    "traerá otro archivo por error."
                )
            raise ValueError(
                f"No se ha localizado dónde vive «{limpio}» en "
                "este equipo: el programa solo guarda dónde "
                "vive si el archivo sigue guardado tal cual lo "
                "has soltado, esté en la carpeta que esté, "
                "también en red sin letra de unidad. Si vive en "
                "red, abre primero su carpeta en el Explorador "
                "y vuelve a soltarlo o elegirlo en la mesa, sin "
                "renombrarlo después. No se ha guardado nada y "
                "la pasada no traerá otro archivo por error."
            )
        if len(sitios) > 1 or not busqueda_completa:
            # Varias copias idénticas, o una sola localizada sin
            # terminar de recorrer el equipo: no se adivina ni se
            # guarda a ciegas, toca la persona su carpeta. Si en
            # corto dos carpetas se llamarían igual, se enseña la
            # carpeta entera para distinguirlas.
            sitios = sorted(sitios, key=lambda sitio: str(sitio))
            cortas = [self._carpeta_llana(str(sitio))
                      for sitio in sitios]
            candidatas = [
                {"ruta": str(sitio),
                 "carpeta": (
                     self._carpeta_llana(str(sitio), completa=True)
                     if cortas.count(corta) > 1 else corta)}
                for sitio, corta in zip(sitios, cortas)
            ]
            if len(sitios) > 1:
                mensaje = (
                    f"Hay {len(sitios)} copias idénticas de "
                    f"«{limpio}» y el programa no adivina cuál se "
                    "renueva: toca la carpeta de la tuya y solo "
                    "esa quedará guardada."
                )
            else:
                mensaje = (
                    f"La búsqueda no ha terminado de recorrer "
                    f"todo el equipo y solo consta una copia de "
                    f"«{limpio}»: si es la tuya, toca su carpeta "
                    "y solo esa quedará guardada."
                )
            return {
                "necesita_elegir": True,
                "archivo": limpio,
                "candidatas": candidatas,
                "mensaje": mensaje,
            }
        resultado = self.declarar_ruta_vigilada(
            proyecto_id, fuente_id, str(sitios[0]))
        mesa = self._mesa_fuente(
            self._fuente_o_error(proyecto_id, fuente_id))
        resultado["mesa"] = mesa
        resultado["mensaje"] = (
            f"«{mesa['archivo']}» queda en la mesa en "
            f"{mesa['carpeta']}: se traerá de aquí en cada pasada."
        )
        return resultado

    def _fuentes_necesarias_pasada(self, proyecto_id: str) -> list[Fuente]:
        """Fuentes que la pasada tiene que traer, sin duplicar.

        El conjunto es el de las fuentes conectadas en el lienzo que
        alimentan alguna salida; si no hay salidas, las conectadas a
        algún paso; si no hay flujo, todas las del proyecto. Una
        fuente huérfana sin conectar no bloquea la pasada ni cambia
        cifras sola.
        """
        fuentes = self.repo.listar_fuentes(proyecto_id)
        if not fuentes:
            return []
        nodos, conexiones = self.repo.cargar_flujo(proyecto_id)
        if not conexiones:
            return list(fuentes)
        por_id = {fuente.id: fuente for fuente in fuentes}
        entrantes: dict[str, list[str]] = {}
        salientes: dict[str, list[str]] = {}
        for conexion in conexiones:
            entrantes.setdefault(conexion.destino_id, []).append(conexion.origen_id)
            salientes.setdefault(conexion.origen_id, []).append(conexion.destino_id)
        hijos: dict[str, list[str]] = {}
        for nodo in nodos:
            if nodo.padre_id:
                hijos.setdefault(nodo.padre_id, []).append(nodo.id)
        nodo_por_id = {nodo.id: nodo for nodo in nodos}
        salidas = [nodo for nodo in nodos if nodo.tipo == "salida"]
        necesarias_ids: set[str] = set()
        if salidas:
            vistos: set[str] = set()
            pila = [nodo.id for nodo in salidas]
            while pila:
                actual = pila.pop()
                if actual in vistos:
                    continue
                vistos.add(actual)
                nodo = nodo_por_id.get(actual)
                if (
                    nodo is not None
                    and nodo.tipo == "fuente"
                    and nodo.fuente_id in por_id
                ):
                    necesarias_ids.add(nodo.fuente_id)
                pila.extend(entrantes.get(actual) or [])
                pila.extend(hijos.get(actual) or [])
                if nodo is not None and nodo.padre_id:
                    pila.append(nodo.padre_id)
        if not necesarias_ids:
            for nodo in nodos:
                if (
                    nodo.tipo == "fuente"
                    and nodo.fuente_id in por_id
                    and salientes.get(nodo.id)
                ):
                    necesarias_ids.add(nodo.fuente_id)
        if not necesarias_ids:
            return list(fuentes)
        return [fuente for fuente in fuentes if fuente.id in necesarias_ids]

    def _clase_pasada(self, fuente: Fuente) -> str:
        """Clase de una fuente en la pasada: traíble o bloqueo declarado.

        Una BD que pedía contraseña en el momento pasa a
        ``llave_guardada`` si declara llave guardada; la pasada la
        lee del llavero o del cifrado de la cuenta al traer, y si
        falta o está bloqueado avisa completa o nada. La clase se
        decide por el metadato, sin tocar el llavero al listar.
        """
        if fuente.origen == "archivo" and self._ruta_vigilada(fuente):
            return "ruta_vigilada"
        clase = self._clase_reconsulta(fuente)
        if clase == "contrasena" and self._llave_marcada_guardada(fuente):
            return "llave_guardada"
        return clase

    def _texto_clase_pasada(self, fuente: Fuente) -> str:
        """Qué hará la pasada con esta fuente, en llano y antes de activar."""
        clase = self._clase_pasada(fuente)
        if clase == "ruta_vigilada":
            return self._texto_ruta_vigilada(fuente)
        if clase == "directa":
            return (
                "Se traerá sola desde su origen guardado en cada "
                "pasada programada."
            )
        if clase == "archivo":
            return self._texto_ruta_vigilada(fuente)
        if clase == "foto":
            return (
                "Es una foto fija: no se puede traer sola y bloquea "
                "la pasada completa mientras alimente el proyecto."
            )
        if clase == "llave_guardada":
            return (
                "Tiene su llave guardada: se traerá sola en "
                "cada pasada."
            )
        if clase == "contrasena":
            return (
                "Necesita su contraseña y no tiene llave "
                "guardada: no se puede traer sola y bloquea la "
                "pasada completa. Guarda su llave en Ajustes, "
                "«Llaves de fuentes», y se traerá sola."
            )
        if clase == "no_en_servidor":
            return (
                "Base de datos de archivo: en el servidor no se "
                "conecta a archivos y bloquea la pasada completa."
            )
        return (
            "No consta guardado desde dónde traerla sola: bloquea la "
            "pasada completa hasta volver a cargarla en "
            "«2 · Llegada de datos»."
        )

    @staticmethod
    def _texto_cadencia_pasada(fuente: Fuente) -> str:
        """Cadencia declarada junto al horario, sin mezclarlas.

        La cadencia es la expectativa declarada de cuándo se
        espera dato nuevo; el horario programado es cuándo corre
        la pasada. Programar no cambia la cadencia sola: solo la
        cambia la persona en el detalle de la fuente.
        """
        dias = _cadencia_dias_fuente(fuente)
        if dias is None:
            return "Cadencia de frescura: sin declarar."
        cuando = (
            "cada día" if dias == 1 else
            "cada semana" if dias == 7 else
            "cada mes" if dias == 30 else
            f"cada {dias} días")
        return (
            f"Cadencia de frescura: esperas dato nuevo {cuando}."
        )

    @staticmethod
    def _error_eleccion_guardada_invalida(
        fuente: Fuente, nombre: str, error: EleccionInvalidaError
    ) -> ValueError:
        """Aviso llano de elección guardada que no vale, sin reintento.

        Nombra la fuente, qué elección guardada no vale y por qué, y
        la salida: volver a cargar eligiendo de nuevo. Declara que
        no es el archivo corrupto ni a medio guardar, para no
        atribuir el fallo a quien no es ni reintentar en vano.
        """
        motivo = str(error).strip()
        prefijo = f"No se ha podido leer el archivo «{nombre}»: "
        if motivo.startswith(prefijo):
            motivo = motivo[len(prefijo):]
        motivo = motivo.removesuffix(
            " Elige de nuevo y vuelve a subirlo. No se ha cargado nada.")
        motivo = motivo.removesuffix(" No se ha cargado nada.")
        if not motivo.endswith("."):
            motivo += "."
        return ValueError(
            f"no se ha importado nada de «{fuente.nombre}» porque la "
            "elección de lectura guardada al cargarlo no vale: "
            f"{motivo} No es un fallo del archivo renovado: lo que "
            "no vale es la elección guardada, así "
            "que no se ha importado otra cosa en su lugar en "
            f"silencio. Vuelve a cargar «{nombre}» en «2 · Llegada "
            "de datos» eligiendo de nuevo (o definiendo de nuevo "
            "las columnas, si es ancho fijo) y la elección quedará "
            "guardada para las próximas pasadas"
        )

    def _leer_ruta_vigilada(self, fuente: Fuente) -> tuple[list, list, dict]:
        """Relee el archivo de la ruta vigilada, en memoria y en bruto.

        Raises:
            ValueError: en llano si el archivo ya no está, es una
                carpeta, está corrupto o trae varias tablas entre
                las que habría que elegir con una persona delante.
        """
        ruta = self._ruta_vigilada(fuente) or ""
        camino = Path(ruta)
        nombre = camino.name or fuente.nombre
        donde = "en el servidor" if self.modo_servidor else "en este equipo"
        if self.modo_servidor:
            # La misma puerta al leer que al declarar: una ruta
            # guardada antes o traída de otro sitio no se lee si no
            # consta la carpeta de la cuenta o sale de ella.
            if not self._dentro_cuenta_servidor(camino):
                raise ValueError(
                    f"el archivo de «{fuente.nombre}» no está dentro "
                    "de la carpeta de datos de tu cuenta en el "
                    "servidor, así que no se lee: vuelve a "
                    "elegirlo en su mesa de «6 · Programar» con "
                    "el archivo dejado en tu carpeta del servidor"
                )
        # Se relee con la misma elección que hizo la persona al
        # cargar (hoja, separador, lista, archivo del ZIP, tabla o
        # ancho fijo guardados en la fuente). Sin elección guardada
        # (fuente vieja) no se inventa ninguna. La elección guardada
        # se valida antes de tocar el archivo: si no vale (detalle
        # importado o corrupto) manda ese aviso, no un «a medio
        # guardar» con reintento, esté como esté el archivo.
        try:
            opciones = self._opciones_lectura_guardadas(fuente)
        except EleccionInvalidaError as error:
            raise self._error_eleccion_guardada_invalida(
                fuente, nombre, error) from None
        if camino.is_symlink():
            raise ValueError(
                f"donde vivía «{nombre}» ahora hay un enlace a "
                f"otro archivo {donde}, no el archivo de verdad: "
                "no se lee, porque el enlace podría apuntar a "
                "otro y se traería ese otro por error. Vuelve a "
                "elegirlo en su mesa de «6 · Programar»"
            )
        if camino.is_dir():
            raise ValueError(
                f"donde vivía «{nombre}» ahora hay una carpeta "
                f"{donde}, no el archivo: vuelve a elegirlo en "
                "su mesa de «6 · Programar»"
            )
        if not camino.is_file():
            raise ValueError(
                f"No se encuentra «{nombre}» donde quedó en su "
                f"mesa {donde}: puede que se haya movido o "
                "renombrado. Vuelve a elegirlo en su mesa de "
                "«6 · Programar»; no se ha traído otro archivo "
                "por error"
            )
        try:
            contenido = camino.read_bytes()
        except OSError:
            # Bloqueado por quien lo está guardando (Excel abierto
            # o a medio guardar): transitorio, reintentable una
            # vez en la pasada.
            raise _FalloTraidaReintentable(
                f"no se ha podido leer el archivo «{nombre}» de su "
                f"mesa {donde}: puede estar bloqueado o a "
                "medio guardar; comprueba que sigue ahí y que se "
                "puede abrir"
            ) from None
        try:
            columnas, filas, _avisos = leer_archivo_con_avisos(
                nombre, contenido, opciones or None)
        except EleccionGuardadaAusenteError as error:
            # Lo elegido ya no está (hoja eliminada o renombrada,
            # tabla/lista/archivo que falta): completa o nada, sin
            # importar otra cosa en su lugar y sin reintento de
            # archivo a medio guardar, porque no consta eso.
            motivo = str(error).strip()
            prefijo = f"No se ha podido leer el archivo «{nombre}»: "
            if motivo.startswith(prefijo):
                motivo = motivo[len(prefijo):]
            motivo = motivo.removesuffix(" No se ha cargado nada.")
            raise ValueError(
                f"no se ha importado nada de «{nombre}» porque lo "
                "que elegiste al cargarlo ya no está en el archivo "
                f"renovado: {motivo} No se ha importado otra hoja, "
                "tabla o lista en su lugar en silencio. Si se ha "
                "renombrado o quieres elegir otra, vuelve a cargar "
                f"«{nombre}» en «2 · Llegada de datos» eligiendo de "
                "nuevo y la elección quedará guardada para las "
                "próximas pasadas"
            ) from None
        except EleccionInvalidaError as error:
            # Defensa: la elección ya se validó antes de leer, pero
            # si el lector la rechaza igual manda el mismo aviso sin
            # reintento, nunca el de archivo a medio guardar.
            raise self._error_eleccion_guardada_invalida(
                fuente, nombre, error) from None
        except EleccionNecesariaError as error:
            # Varias tablas posibles y ninguna elección guardada que
            # valga para esto (fuente vieja o el renovado trae una
            # elección nueva): la pasada desatendida no adivina.
            eleccion = error.eleccion or {}
            posibles = [
                str(opcion) for opcion in eleccion.get("opciones") or []]
            que = {
                "hoja": "varias hojas",
                "zip": "varios archivos de datos dentro",
                "sqlite": "varias tablas",
                "volcado_sql": "varias tablas",
                "clave_json": "varias listas de filas",
                "separador_csv": "un separador de columnas dudoso",
                "ancho_fijo": "columnas de ancho fijo por definir",
            }.get(str(eleccion.get("tipo") or ""), "varias tablas posibles")
            detalle_posibles = (
                " (" + ", ".join(
                    "«lista sin nombre»"
                    if not opcion
                    and eleccion.get("tipo") == "clave_json"
                    else f"«{opcion}»"
                    for opcion in posibles) + ")"
                if posibles else "")
            raise ValueError(
                f"el archivo «{nombre}» de su mesa trae "
                f"{que}{detalle_posibles} y no consta guardada la "
                "elección de cuál cargar, así que la pasada no "
                "adivina y no se ha importado nada de esta fuente. "
                f"Vuelve a cargar «{nombre}» una vez en «2 · Llegada "
                "de datos» eligiendo cuál y la elección quedará "
                "guardada para las próximas pasadas"
            ) from None
        except ValueError as error:
            # A medio guardar se lee truncado y parece corrupto:
            # mismo reintento corto; si sigue igual, falla igual
            # de declarado que antes.
            raise _FalloTraidaReintentable(
                f"{str(error).rstrip()} Puede estar a medio guardar "
                "o estar corrupto; no consta cuál de las dos."
            ) from None
        return columnas, filas, {}

    def _incompatibilidad_traida(
        self, fuente: Fuente, columnas: list, filas: list
    ) -> str | None:
        """Por qué lo traído no encaja con la fuente, o ``None``.

        No solo faltan columnas; también
        bloquea la pasada completa o nada que una columna cambie de
        tipo de forma incompatible (antes número y ahora la mayoría
        de valores son texto que no encaja, p. ej. «diez») y que la
        fuente llegue vacía (0 filas) cuando su última carga traía
        filas. Unos pocos valores que no encajan siguen siendo el
        aviso de tipos legítimo de siempre: bloquea solo cuando la
        mayoría de los valores no vacíos de una columna ya no
        encaja con su tipo anterior, que es cuando la columna ha
        dejado de ser lo que era. Columna extra y reorden encajan.
        """
        antes = [columna.nombre for columna in fuente.columnas]
        ausentes = [nombre for nombre in antes if nombre not in columnas]
        if antes and ausentes:
            return (
                f"«{fuente.nombre}» trae columnas incompatibles: "
                f"faltan {', '.join('«' + n + '»' for n in ausentes)} "
                f"(antes: {', '.join(antes)}; ahora: "
                f"{', '.join(columnas) or 'ninguna'}), y los pasos "
                "buscan el nombre exacto"
            )
        ultima = self.repo.ultima_carga(fuente.id)
        if ultima is not None and ultima.num_filas > 0 and not filas:
            return (
                f"«{fuente.nombre}» llega vacía (0 filas) y su "
                f"última carga traía {_miles(ultima.num_filas)} "
                f"{_plural(ultima.num_filas, 'fila', 'filas')}: un "
                "vaciado así no se importa solo, porque dejaría "
                "las cifras a cero sin que nadie lo haya decidido; "
                "si de verdad ya no hay filas, vuelve a cargarla "
                "en «2 · Llegada de datos» con una persona delante"
            )
        for columna in fuente.columnas:
            if columna.tipo == "texto" or columna.nombre not in columnas:
                continue
            valores = [
                fila.get(columna.nombre) for fila in filas
                if not es_vacio(fila.get(columna.nombre))
            ]
            if not valores:
                continue
            no_encajan = sum(
                1 for valor in valores if not encaja(valor, columna.tipo))
            if no_encajan * 2 > len(valores):
                return (
                    f"«{fuente.nombre}» trae la columna "
                    f"«{columna.nombre}» incompatible: antes era "
                    f"{nombre_visible_tipo(columna.tipo)} y ahora "
                    f"{_miles(no_encajan)} de {_miles(len(valores))} "
                    "valores no encajan con ese tipo, así que la "
                    "columna ha cambiado de tipo y los pasos que la "
                    "usan dejarían de dar la cifra de siempre; "
                    "corrige el origen o vuelve a cargarla en "
                    "«2 · Llegada de datos» con una persona delante"
                )
        return None

    @staticmethod
    def _texto_segundos_pasada(segundos: float) -> str:
        """Segundos en llano: «30 segundos» o «60 minutos»."""
        if segundos >= 60 and float(segundos).is_integer() \
                and int(segundos) % 60 == 0:
            minutos = int(segundos) // 60
            return f"{minutos} {_plural(minutos, 'minuto', 'minutos')}"
        valor = int(segundos) if float(segundos).is_integer() else segundos
        return f"{valor} {_plural(int(segundos), 'segundo', 'segundos')}"

    @staticmethod
    def _fallo_traida_reintentable(error: Exception) -> bool:
        """Si el fallo al traer es transitorio y admite 1 reintento.

         -2: solo conexión al traer y archivo
        bloqueado/a medio guardar. Nunca escritura ni ejecución
        empezada (esto solo corre trayendo, en memoria), nunca
        credenciales, permisos, no encontrado ni elección que
        necesita persona: esos fallan igual al reintentar.
        """
        if isinstance(error, _FalloTraidaReintentable):
            return True
        if es_error_espacio(error):
            return False
        # Solo conexión real sin traducir: un KeyError o cualquier
        # otro fallo interno no es conexión y no se reintenta ni
        # se presenta como tal.
        if isinstance(error, (ConnectionError, TimeoutError)):
            return True
        if type(error).__name__ == "gaierror" and \
                type(error).__module__ == "socket":
            return True
        if not isinstance(error, ValueError):
            return False
        texto = str(error).strip()
        # Red de BD inalcanzable, en llano de bases_datos.
        if texto.startswith("No se puede llegar a ") and \
                "base de datos está en marcha" in texto:
            return True
        if texto.startswith("No se ha podido conectar con "):
            # El genérico de BD pide revisar también usuario y
            # contraseña: la causa no consta como conexión.
            return (
                "Comprueba el servidor, el puerto, la base de "
                "datos, el usuario y la contraseña" not in texto)
        # HTTP >=400 genérico («el servidor ha fallado») no consta
        # como fallo de conexión: no se reintenta.
        return False

    def _compensar_cargas_pasada(
            self, compensables: list[tuple[Fuente, set]]) -> int:
        """Retira cargas nuevas de la pasada y restaura fuentes.

        Returns:
            Cuántas fuentes no se pudieron compensar.
        """
        no_compensadas = 0
        for original, ids_antes in reversed(compensables):
            try:
                for carga in self.repo.listar_cargas(original.id):
                    if carga.id not in ids_antes:
                        self.repo.borrar_carga(carga.id)
                self.repo.guardar_fuente(original)
            except Exception:
                no_compensadas += 1
        return no_compensadas

    def _traer_fuentes_pasada(
        self, proyecto_id: str, plazo: float | None = None
    ) -> tuple[list[tuple], list[str], list[str]]:
        """Trae en memoria todas las fuentes necesarias, sin registrar.

        Atomicidad: primero se trae todo y solo si todo llegó se
        registra alguna carga. Se intentan todas aunque una falle,
        para que el aviso nombre cada fuente no importada y su
        motivo, sin secretos: un fallo de conexión real o de
        archivo bloqueado/a medio guardar se reintenta una sola
        vez en toda la pasada (no una por fuente) tras la espera
        declarada, sin pasarse del tope de duración; el reintento
        consta para el historial sin afirmar una causa no
        comprobada. Al alcanzar el tope se detiene entre fuentes:
        la siguiente ya no se trae.

        Returns:
            Terna (traídas, fallos, reintentos): traídas listas
            para ``_registrar_carga_conectada``; fallos y
            reintentos como líneas llanas para el historial.
        """
        traidas: list[tuple] = []
        fallos: list[str] = []
        reintentos: list[str] = []
        reintento_usado = False
        for fuente in self._fuentes_necesarias_pasada(proyecto_id):
            if plazo is not None and self._reloj_monotonico() >= plazo:
                fallos.append(
                    "la pasada alcanzó su tope de duración "
                    "declarado ("
                    + self._texto_segundos_pasada(
                        self.duracion_maxima_pasada_segundos)
                    + f") antes de traer «{fuente.nombre}», así que "
                    "esa fuente y las que quedaban no se han traído "
                    "en esta pasada")
                break
            clase = self._clase_pasada(fuente)
            if clase == "foto":
                fallos.append(
                    f"«{fuente.nombre}» es una foto fija y no se puede "
                    "traer sola"
                )
                continue
            if clase == "archivo":
                fallos.append(
                    f"«{fuente.nombre}» todavía no tiene archivo en su "
                    "mesa de «6 · Programar», así que no se puede "
                    "traer solo"
                )
                continue
            if clase == "contrasena":
                tabla = str((fuente.detalle or {}).get("tabla") or "")
                fallos.append(
                    f"«{fuente.nombre}»"
                    + (f" (tabla «{tabla}»)" if tabla else "")
                    + " necesita su contraseña y no tiene llave "
                    "guardada, así que sin una persona delante no "
                    "se puede traer sola: guarda su llave en "
                    "Ajustes, «Llaves de fuentes», y la próxima "
                    "pasada la traerá sola"
                )
                continue
            # Llave guardada (BD o API) se lee al traer, sin
            # persona delante. Si falta, el llavero está bloqueado
            # o el servidor no puede abrirla: fallo declarado sin
            # reintento, completa o nada.
            secreto_guardado = None
            if clase == "llave_guardada" or (
                    fuente.origen == "api"
                    and self._llave_marcada_guardada(fuente)):
                try:
                    secreto_guardado = self._leer_llave_guardada(fuente)
                except ErrorLlave as error:
                    fallos.append(f"«{fuente.nombre}»: {error}")
                    continue
            if clase == "no_en_servidor":
                fallos.append(
                    f"«{fuente.nombre}» es una base de datos de archivo "
                    "y en el servidor no se conecta a archivos del "
                    "servidor"
                )
                continue
            if clase == "sin_conexion":
                fallos.append(
                    f"«{fuente.nombre}» no se puede traer sola: no "
                    "consta guardado desde dónde reconsultarla; vuelve "
                    "a cargarla en «2 · Llegada de datos»"
                )
                continue
            columnas = filas = detalle_nuevo = None
            for intento in (1, 2):
                try:
                    if clase == "ruta_vigilada":
                        columnas, filas, detalle_nuevo = \
                            self._leer_ruta_vigilada(fuente)
                    else:
                        columnas, filas, detalle_nuevo = \
                            self._leer_origen_conectado(
                                fuente, secreto_guardado)
                    break
                except Exception as error:
                    if intento == 1 and \
                            self._fallo_traida_reintentable(error):
                        motivo = self._error_llano_actualizacion(
                            fuente, error, secreto_guardado,
                            llave_guardada=secreto_guardado is not None)
                        if reintento_usado:
                            fallos.append(
                                f"«{fuente.nombre}»: {motivo} No se "
                                "ha reintentado esta fuente porque "
                                "el único reintento de la pasada ya "
                                "se usó en otra fuente.")
                            columnas = None
                            break
                        espera = self.espera_reintento_pasada_segundos
                        if plazo is not None and \
                                self._reloj_monotonico() + espera > plazo:
                            fallos.append(
                                f"«{fuente.nombre}»: {motivo} No se ha "
                                "reintentado porque la espera del "
                                "reintento pasaría el tope de duración "
                                "declarado de la pasada ("
                                + self._texto_segundos_pasada(
                                    self.duracion_maxima_pasada_segundos)
                                + ").")
                            columnas = None
                            break
                        reintento_usado = True
                        if isinstance(
                                error, _FalloTraidaReintentable):
                            causa = (
                                "por si el archivo estaba bloqueado "
                                "o a medio guardar; no consta que "
                                "esa fuera la causa")
                        else:
                            causa = (
                                "por un fallo de conexión al "
                                "traerla")
                        reintentos.append(
                            f"Reintento: «{fuente.nombre}» falló al "
                            "traerla y se reintentó una sola vez en "
                            "toda la pasada tras esperar "
                            + self._texto_segundos_pasada(espera)
                            + f", {causa}. No se registró ni se "
                            "ejecutó nada entre medias.")
                        self._dormir_pasada(espera)
                        continue
                    motivo = self._error_llano_actualizacion(
                        fuente, error, secreto_guardado,
                        llave_guardada=secreto_guardado is not None)
                    if intento == 2:
                        motivo += (
                            " Se reintentó una vez tras esperar "
                            + self._texto_segundos_pasada(
                                self.espera_reintento_pasada_segundos)
                            + " y siguió fallando: no hay más "
                            "reintentos en esta pasada.")
                    fallos.append(f"«{fuente.nombre}»: {motivo}")
                    columnas = None
                    break
            if columnas is None:
                continue
            incompatibilidad = self._incompatibilidad_traida(
                fuente, columnas, filas)
            if incompatibilidad:
                fallos.append(incompatibilidad)
                continue
            traidas.append((fuente, columnas, filas, detalle_nuevo))
        return traidas, fallos, reintentos

    def _notificar_pasada_no_ejecutada(
        self, proyecto_nombre: str, programacion_nombre: str, motivo: str
    ) -> str:
        """Notificación con detalle de la pasada que no se ejecutó."""
        titulo = "ETLMaster: pasada no ejecutada"
        mensaje = (
            f"«{programacion_nombre}» de «{proyecto_nombre}» no se ha "
            "ejecutado y no se han pisado las últimas cifras. "
            f"{motivo} Mira el aviso en «6 · Programar»."
        )
        return self._avisar_sistema(titulo, mensaje)

    def _ultima_hora_buena_pasada(
        self, proyecto_id: str, excluir_vez_id: str | None = None,
    ) -> datetime | None:
        """Última pasada que terminó bien del todo, o ``None``.

        Solo ``terminada`` cuenta como buena: una con errores de
        rama o fallida no rejuvenece la última hora buena.
        """
        ultima: datetime | None = None
        try:
            programaciones = self.repo.listar_programaciones(proyecto_id)
        except Exception:
            return None
        for programacion in programaciones:
            for vez in self.repo.listar_ejecuciones_programadas(
                programacion.id, limite=500
            ):
                if vez.estado != "terminada" or vez.id == excluir_vez_id:
                    continue
                marca = vez.terminada_en or vez.iniciada_en
                if marca is not None and (ultima is None or marca > ultima):
                    ultima = marca
        return ultima

    def _texto_ultima_pasada_buena(self, proyecto_id: str) -> str:
        """«Última hora buena» en llano, sin inventarla si no hay."""
        ultima = self._ultima_hora_buena_pasada(proyecto_id)
        if ultima is None:
            return (
                "Última pasada buena: todavía ninguna; las cifras "
                "son las de la última ejecución completa que hubiera."
            )
        return (
            "Última pasada buena: terminó el "
            + texto_instante(ultima, self._zona_programar()) + "."
        )
