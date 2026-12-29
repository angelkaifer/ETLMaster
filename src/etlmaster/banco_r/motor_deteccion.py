"""Detección de Rscript, entorno, ejecución del proceso y estado de R."""

import contextlib
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

from etlmaster.servidor.entorno import en_contenedor, sin_ventana_consola

from .r_enlaces import (
    _PATRON_PAQUETE_R,
    _PATRON_VERSION_R,
    _PLANTILLA_ESTADO,
    MAX_SALIDA_PROCESO_R_BYTES,
    PAQUETES_R,
    PAQUETES_R_SHA256,
    TIEMPO_LIMITE_ESTADO_SEGUNDOS,
    TIEMPO_LIMITE_INSTALACION_SEGUNDOS,
    TIEMPO_LIMITE_SEGUNDOS,
    enlace_oficial_r,
    verificacion_descarga_r,
)
from .r_plantillas import MENSAJE_R_EN_DOCKER, _limites_codigo_banco


class _DeteccionR:
    def __init__(
        self,
        rscript_path: str = "",
        datos_dir: str | Path | None = None,
        paquetes: dict[str, str] | None = None,
        huellas_paquetes: dict[str, str] | None = None,
        tiempo_limite: int = TIEMPO_LIMITE_SEGUNDOS,
        plataforma: str | None = None,
        contenedor: bool | None = None,
        modo_servidor: bool = False,
    ) -> None:
        """Guarda la configuración de detección y paquetes.

        Args:
            rscript_path: ruta a Rscript si no está en el PATH
                (``ETLMASTER_RSCRIPT``); vacío = buscar.
            datos_dir: carpeta de datos de la app; por defecto
                ``~/.etlmaster``. Ahí van el R portable y la biblioteca
                de paquetes gestionada.
            paquetes: paquetes necesarios con versión fijada; por defecto
                ``PAQUETES_R`` (hoy ninguno, R base basta).
            huellas_paquetes: SHA-256 fijado del tarball de cada paquete;
                por defecto ``PAQUETES_R_SHA256``. Sin huella no se instala.
            tiempo_limite: segundos máximos por análisis.
            plataforma: sistema donde corre la app (``win32`` habilita la
                instalación guiada); por defecto el real. Inyectable
                para probar el flujo Windows con simulación.
            contenedor: True si la app corre en Docker; por defecto se
                detecta. Inyectable para pruebas.
            modo_servidor: True en el servicio multi-cliente: sin
                instalación automática (solo administración, fuera de
                la aplicación) y ejecución con temporales, HOME y
                biblioteca de paquetes dentro de la carpeta de la
                cuenta (``datos_dir``).
        """
        self.rscript_path = rscript_path
        self.modo_servidor = modo_servidor
        self.plataforma = plataforma or sys.platform
        self._contenedor_forzado = contenedor
        self.datos_dir = Path(datos_dir).expanduser() if datos_dir else Path.home() / ".etlmaster"
        # Instalación de paquetes: un solo intento a la vez.
        self._bloqueo_instalacion = threading.Lock()
        self.paquetes = dict(PAQUETES_R if paquetes is None else paquetes)
        self.huellas_paquetes = dict(
            PAQUETES_R_SHA256 if huellas_paquetes is None else huellas_paquetes
        )
        for paquete, version in self.paquetes.items():
            if not _PATRON_PAQUETE_R.fullmatch(paquete) or not _PATRON_VERSION_R.fullmatch(version):
                raise ValueError(f"Paquete de R no válido: «{paquete}» {version}.")
        for paquete, huella in self.huellas_paquetes.items():
            if not re.fullmatch(r"[0-9a-f]{64}", huella or ""):
                raise ValueError(f"Huella SHA-256 no válida para el paquete «{paquete}».")
        if not 1 <= tiempo_limite <= TIEMPO_LIMITE_INSTALACION_SEGUNDOS:
            raise ValueError("El tiempo límite de R debe estar entre 1 y 900 segundos.")
        self.tiempo_limite = tiempo_limite

    # -- Detección --------------------------------------------------------

    @property
    def carpeta_paquetes(self) -> Path:
        """Biblioteca de paquetes de R gestionada por la app."""
        return self.datos_dir / "r-paquetes"

    @property
    def en_contenedor(self) -> bool:
        """True si la app corre en Docker (detectado o forzado en pruebas)."""
        if self._contenedor_forzado is not None:
            return self._contenedor_forzado
        return en_contenedor()

    @property
    def entorno(self) -> str:
        """``docker``, ``windows`` u ``otro``: decide qué promete la UI."""
        if self.en_contenedor:
            return "docker"
        return "windows" if self.plataforma == "win32" else "otro"

    @property
    def instalacion_guiada_posible(self) -> bool:
        """Solo en Windows sin Docker el botón puede instalar de verdad.

        En modo servidor nunca: instalar es cosa de administración.
        """
        return not self.modo_servidor and self.entorno == "windows"

    @property
    def carpeta_temporales(self) -> Path:
        """Temporales de ejecución de R de esta cuenta (modo servidor)."""
        return self.datos_dir / "tmp-r"

    def _temporal(self, prefijo: str) -> tempfile.TemporaryDirectory:
        """Carpeta temporal de una ejecución de R.

        En modo servidor vive dentro de la carpeta de la cuenta, no
        en el temporal compartido del sistema; en local, como siempre.
        """
        if self.modo_servidor:
            self.carpeta_temporales.mkdir(parents=True, exist_ok=True)
            return tempfile.TemporaryDirectory(prefix=prefijo, dir=self.carpeta_temporales)
        return tempfile.TemporaryDirectory(prefix=prefijo)

    def _sin_instalacion_en_servidor(self) -> None:
        if self.modo_servidor:
            raise ValueError(
                "En el servicio web la instalación automática de R está "
                "desactivada: solo quien administra el servidor puede "
                "instalarlo fuera de la aplicación. El resto funciona sin R."
            )

    def _rscript_portable(self) -> Path:
        """Ruta del Rscript del R portable de la instalación guiada."""
        nombre = "Rscript.exe" if self.plataforma == "win32" else "Rscript"
        return self.datos_dir / "r" / "bin" / nombre

    def _rscript_portable_x64(self) -> Path:
        """Ruta del Rscript de 64 bits del R portable (instalador Windows)."""
        nombre = "Rscript.exe" if self.plataforma == "win32" else "Rscript"
        return self.datos_dir / "r" / "bin" / "x64" / nombre

    def _rscript_registro_windows(self) -> str | None:
        """Busca R en el registro de Windows (solo se ejecuta allí).

        Defensivo: cualquier fallo del registro (clave ausente, permisos,
        valor raro) devuelve ``None`` y el estado se dice en lenguaje
        llano, nunca una excepción sin respuesta en Ajustes y ayuda. Se
        miran la máquina y el usuario, y ``bin`` y ``bin\\x64``.

        La ruta no cuelga de ``R`` directamente: el instalador escribe
        ``R\\Current Version`` y ``R\\<versión>\\InstallPath`` (y lo mismo
        bajo ``R64``). Leer ``InstallPath`` de ``R`` a secas, como se
        hacía, no encontraba nunca un R instalado a mano.
        """
        if self.plataforma != "win32":
            return None
        try:
            import winreg

            for raiz in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
                for base in (r"SOFTWARE\R-core\R", r"SOFTWARE\R-core\R64"):
                    for ruta in self._rutas_registro_windows(winreg, raiz, base):
                        for candidato in (
                            Path(ruta) / "bin" / "Rscript.exe",
                            Path(ruta) / "bin" / "x64" / "Rscript.exe",
                        ):
                            if candidato.is_file():
                                return str(candidato)
        except Exception:  # noqa: BLE001 - el registro no debe tumbar el estado
            return None
        return None

    @staticmethod
    def _rutas_registro_windows(winreg, raiz, base: str) -> list[str]:
        """InstallPath de la versión actual y de cada subclave de versión."""
        rutas: list[str] = []
        try:
            with winreg.OpenKey(raiz, base) as clave:
                try:
                    version, _tipo = winreg.QueryValueEx(clave, "Current Version")
                    subclaves = [str(version)]
                except OSError:
                    subclaves = []
                indice = 0
                while True:
                    try:
                        nombre = winreg.EnumKey(clave, indice)
                    except OSError:
                        break
                    if nombre not in subclaves:
                        subclaves.append(nombre)
                    indice += 1
        except OSError:
            return rutas
        for subclave in subclaves:
            try:
                with winreg.OpenKey(raiz, base + "\\" + subclave) as clave:
                    ruta, _tipo = winreg.QueryValueEx(clave, "InstallPath")
            except OSError:
                continue
            if ruta and str(ruta) not in rutas:
                rutas.append(str(ruta))
        return rutas

    def _rscript_carpetas_habituales_windows(self) -> str | None:
        """R instalado a mano en su sitio habitual, sin pasar por registro.

        Desde R 4.2 el instalador sin administrador deja R en
        ``%LOCALAPPDATA%\\Programs\\R\\R-<versión>`` y con administrador
        en ``Program Files\\R\\R-<versión>``. Si el usuario desmarcó
        guardar la versión en el registro, esta es la única pista; sin
        mirarla, «instálalo tú y la app lo detectará sola» era falso.
        """
        if self.plataforma != "win32":
            return None
        bases: list[Path] = []
        local = os.environ.get("LOCALAPPDATA")
        if local:
            bases.append(Path(local) / "Programs" / "R")
        for variable in ("ProgramFiles", "ProgramFiles(x86)"):
            valor = os.environ.get(variable)
            if valor:
                bases.append(Path(valor) / "R")
        for base in bases:
            try:
                versiones = sorted(
                    (carpeta for carpeta in base.iterdir() if carpeta.is_dir()),
                    key=lambda carpeta: carpeta.name,
                    reverse=True,
                )
            except OSError:
                continue
            for carpeta in versiones:
                for candidato in (
                    carpeta / "bin" / "Rscript.exe",
                    carpeta / "bin" / "x64" / "Rscript.exe",
                ):
                    if candidato.is_file():
                        return str(candidato)
        return None

    @staticmethod
    def _es_ejecutable(ruta: str | Path) -> bool:
        """True si la ruta es un archivo ejecutable de verdad."""
        camino = Path(ruta)
        return camino.is_file() and os.access(camino, os.X_OK)

    def candidatos_rscript(self) -> list[tuple[str, str]]:
        """Candidatos en orden: configuración, portable, sistema, registro.

        La ruta configurada manda y no se tapa con otro R si está mal
        (se dice en el estado). Sin configuración, el R portable de la
        app va antes que el del sistema porque es el que la instalación
        guiada dejó verificado; un candidato que existe pero no es
        ejecutable no bloquea a los siguientes.
        """
        if self.rscript_path:
            if self._es_ejecutable(self.rscript_path):
                return [("configurada", self.rscript_path)]
            return []
        candidatos: list[tuple[str, str]] = []
        for portable in (self._rscript_portable(), self._rscript_portable_x64()):
            if self._es_ejecutable(portable):
                candidatos.append(("portable de ETLMaster", str(portable)))
                break
        en_path = shutil.which("Rscript")
        if (
            en_path
            and self._es_ejecutable(en_path)
            and all(en_path != ruta for _origen, ruta in candidatos)
        ):
            candidatos.append(("del sistema", en_path))
        registro = self._rscript_registro_windows()
        if (
            registro
            and self._es_ejecutable(registro)
            and all(registro != ruta for _origen, ruta in candidatos)
        ):
            candidatos.append(("del registro de Windows", registro))
        habitual = self._rscript_carpetas_habituales_windows()
        if (
            habitual
            and self._es_ejecutable(habitual)
            and all(habitual != ruta for _origen, ruta in candidatos)
        ):
            candidatos.append(("instalado en Windows", habitual))
        return candidatos

    def buscar_rscript(self) -> str | None:
        """Primer Rscript ejecutable según ``candidatos_rscript``."""
        candidatos = self.candidatos_rscript()
        return candidatos[0][1] if candidatos else None

    def _entorno(self) -> dict[str, str]:
        """Entorno del proceso R: biblioteca de paquetes de la app primero."""
        # Entorno mínimo: R no necesita los secretos de la aplicación
        # (clave de Google, clave API, URL de base de datos) y no los hereda.
        permitidas = (
            "PATH",
            "HOME",
            "USERPROFILE",
            "TEMP",
            "TMP",
            "TMPDIR",
            "LANG",
            "LC_ALL",
            "SYSTEMROOT",
            "WINDIR",
            "COMSPEC",
            # R en Windows busca su biblioteca personal bajo LOCALAPPDATA
            # y el perfil bajo APPDATA; sin ellas puede no arrancar igual
            # que en la consola del usuario.
            "APPDATA",
            "LOCALAPPDATA",
            "USERNAME",
        )
        entorno = {clave: os.environ[clave] for clave in permitidas if clave in os.environ}
        if sys.platform != "win32":
            # Con locale POSIX/C, R leía «sí» como bytes sueltos y el
            # binomial contaba 0 éxitos en silencio. Se fuerza UTF-8
            # en el proceso R, venga lo que venga del entorno.
            entorno["LANG"] = "C.UTF-8"
            entorno["LC_ALL"] = "C.UTF-8"
        entorno["R_LIBS_USER"] = str(self.carpeta_paquetes)
        if self.modo_servidor:
            # Ni HOME ni temporales compartidos entre cuentas.
            self.carpeta_temporales.mkdir(parents=True, exist_ok=True)
            entorno["HOME"] = str(self.datos_dir)
            entorno["TMPDIR"] = str(self.carpeta_temporales)
            entorno["TMP"] = str(self.carpeta_temporales)
            entorno["TEMP"] = str(self.carpeta_temporales)
        return entorno

    def _entorno_instalador(self) -> dict[str, str]:
        """Entorno para el instalador de R y para PowerShell (firma).

        Lista blanca de variables del sistema, sin secretos de la app.
        El instalador (Inno Setup) y PowerShell necesitan las carpetas
        del usuario y del sistema (APPDATA, LOCALAPPDATA, ProgramData,
        ProgramFiles…): lanzar el instalador con el entorno mínimo de
        Rscript lo dejaba sin saber dónde están esas carpetas.
        """
        permitidas = (
            "PATH",
            "PATHEXT",
            "HOME",
            "USERPROFILE",
            "USERNAME",
            "USERDOMAIN",
            "HOMEDRIVE",
            "HOMEPATH",
            "APPDATA",
            "LOCALAPPDATA",
            "PROGRAMDATA",
            "PROGRAMFILES",
            "PROGRAMFILES(X86)",
            "COMMONPROGRAMFILES",
            "COMMONPROGRAMFILES(X86)",
            "TEMP",
            "TMP",
            "SYSTEMROOT",
            "WINDIR",
            "COMSPEC",
            "OS",
            "PROCESSOR_ARCHITECTURE",
            "PROCESSOR_IDENTIFIER",
            "NUMBER_OF_PROCESSORS",
            "LANG",
            "LC_ALL",
        )
        # En Windows las claves del entorno no distinguen mayúsculas:
        # se busca cada permitida sin importar cómo venga escrita.
        por_mayusculas = {clave.upper(): valor for clave, valor in os.environ.items()}
        return {
            clave: por_mayusculas[clave.upper()]
            for clave in permitidas
            if clave.upper() in por_mayusculas
        }

    def _comando_aislado(
        self,
        bwrap: str,
        comando: list[str],
        carpeta: str,
        carpetas_aislamiento: tuple[Path, ...],
        rscript: str,
    ) -> list[str]:
        """Comando bubblewrap con el disco casi vacío, no solo lectura.

        Antes se montaba ``/`` entero en solo lectura: el código que
        escapara de la validación podía LEER /etc/passwd y las
        carpetas de otras cuentas. Ahora dentro solo existe /usr
        (R y sus bibliotecas), lo mínimo de /etc para que R arranque
        (/etc/R, alternatives, ld.so.cache, hora local), /dev, un
        /tmp vacío y la carpeta temporal de esta ejecución. Sin red
        (``--unshare-all``) y sin /proc. La biblioteca de paquetes
        de la propia cuenta y un Rscript fuera de /usr se montan en
        solo lectura en su ruta; nada más de la cuenta entra.
        """
        argumentos = [bwrap, "--ro-bind", "/usr", "/usr"]
        for nombre in ("bin", "lib", "lib64", "sbin"):
            ruta = Path("/") / nombre
            if ruta.is_symlink():
                argumentos += ["--symlink", os.readlink(ruta), str(ruta)]
            elif ruta.is_dir():
                argumentos += ["--ro-bind", str(ruta), str(ruta)]
        argumentos += ["--dev", "/dev", "--tmpfs", "/tmp", "--tmpfs", "/etc"]
        for ruta_etc in (
            "/etc/R",
            "/etc/alternatives",
            "/etc/ld.so.cache",
            "/etc/localtime",
            "/etc/timezone",
        ):
            if Path(ruta_etc).exists():
                argumentos += ["--ro-bind", ruta_etc, ruta_etc]
        # Rscript fuera de /usr (R portable de la cuenta, /opt…): se
        # monta solo su prefijo de instalación, en solo lectura.
        ruta_rscript = Path(rscript)
        if not str(ruta_rscript).startswith("/usr/"):
            prefijo = ruta_rscript.parent.parent
            if prefijo.name == "bin":
                prefijo = prefijo.parent
            if len(prefijo.parts) >= 3 and prefijo.is_dir():
                argumentos += ["--ro-bind", str(prefijo), str(prefijo)]
        if self.carpeta_paquetes.is_dir():
            argumentos += [
                "--ro-bind",
                str(self.carpeta_paquetes),
                str(self.carpeta_paquetes),
            ]
        argumentos += ["--bind", carpeta, carpeta]
        for extra in carpetas_aislamiento:
            if str(extra) != carpeta:
                argumentos += ["--bind", str(extra), str(extra)]
        argumentos += [
            "--unshare-all",
            "--die-with-parent",
            "--chdir",
            carpeta,
            *comando,
        ]
        return argumentos

    def _ejecutar(
        self,
        rscript: str,
        script: str,
        argumentos: list[str],
        tiempo_limite: int,
        aislar: bool = False,
        carpetas_aislamiento: tuple[Path, ...] = (),
    ) -> subprocess.CompletedProcess[str]:
        """Ejecuta un guion R con Rscript, sin shell y con límite.

        La salida va a archivos temporales con tope de lectura: un R que
        escupa megabytes no llena la memoria de la app. Al pasar el
        tiempo límite se mata el árbol de procesos, no solo Rscript.

        Raises:
            ValueError: si R no arranca o se pasa del tiempo límite, en
                lenguaje llano.
        """
        with self._temporal("etlmaster-r-") as carpeta:
            ruta_script = Path(carpeta) / "analisis.R"
            ruta_script.write_text(script, encoding="utf-8")
            salida_path = Path(carpeta) / "salida.txt"
            errores_path = Path(carpeta) / "errores.txt"
            try:
                with salida_path.open("wb") as salida_f, errores_path.open("wb") as errores_f:
                    comando = [rscript, "--vanilla", str(ruta_script), *argumentos]
                    entorno = self._entorno()
                    if aislar:
                        bwrap = shutil.which("bwrap") if sys.platform != "win32" else None
                        if bwrap:
                            comando = self._comando_aislado(
                                bwrap, comando, carpeta, carpetas_aislamiento, rscript
                            )
                            # Dentro del aislamiento solo existe la
                            # carpeta temporal: HOME y temporales ahí.
                            entorno["HOME"] = carpeta
                            entorno["TMPDIR"] = carpeta
                            entorno["TMP"] = carpeta
                            entorno["TEMP"] = carpeta
                            if not self.carpeta_paquetes.is_dir():
                                entorno["R_LIBS_USER"] = str(Path(carpeta) / "r-paquetes")
                        elif self.modo_servidor:
                            # Fallar cerrado: en el servicio web el
                            # código R de una cuenta no corre sin
                            # aislamiento del sistema de archivos y la
                            # red, aunque pase la validación estática.
                            raise ValueError(
                                "En el servicio web el código R solo se ejecuta "
                                "con aislamiento (bubblewrap) y en este servidor "
                                "no está disponible, así que esta pieza no se ha "
                                "calculado. El resto del banco y el dashboard "
                                "funcionan sin R; pide a quien administra el "
                                "servidor que instale bubblewrap."
                            )
                    proceso = subprocess.Popen(
                        comando,
                        stdout=salida_f,
                        stderr=errores_f,
                        stdin=subprocess.DEVNULL,
                        cwd=carpeta,
                        env=entorno,
                        start_new_session=sys.platform != "win32",
                        **sin_ventana_consola(),
                        preexec_fn=(
                            _limites_codigo_banco(tiempo_limite)
                            if aislar and sys.platform != "win32"
                            else None
                        ),
                    )
                    try:
                        codigo = proceso.wait(timeout=tiempo_limite)
                    except subprocess.TimeoutExpired as error:
                        self._matar_arbol(proceso)
                        raise ValueError(
                            "El análisis con R ha tardado demasiado y se ha detenido. "
                            "Prueba con una salida más pequeña."
                        ) from error
            except OSError as error:
                raise ValueError(
                    "No se ha podido arrancar R en este equipo. "
                    "Revisa su estado en Ajustes y ayuda."
                ) from error
            return subprocess.CompletedProcess(
                args=[rscript],
                returncode=codigo,
                stdout=self._leer_con_tope(salida_path),
                stderr=self._leer_con_tope(errores_path),
            )

    @staticmethod
    def _leer_con_tope(ruta: Path) -> str:
        """Lee como máximo el tope de salida de un proceso R."""
        try:
            with ruta.open("rb") as archivo:
                return archivo.read(MAX_SALIDA_PROCESO_R_BYTES).decode("utf-8", errors="replace")
        except OSError:
            return ""

    @staticmethod
    def _matar_arbol(proceso: subprocess.Popen) -> None:
        """Mata Rscript y lo que haya lanzado, sin dejar huérfanos."""
        try:
            if sys.platform == "win32":
                subprocess.run(
                    ["taskkill", "/PID", str(proceso.pid), "/T", "/F"],
                    capture_output=True,
                    timeout=10,
                    check=False,
                    **sin_ventana_consola(),
                )
            else:
                os.killpg(proceso.pid, signal.SIGKILL)
        except (OSError, subprocess.TimeoutExpired):
            proceso.kill()
        with contextlib.suppress(subprocess.TimeoutExpired):
            proceso.wait(timeout=10)

    # -- Estado -----------------------------------------------------------

    def _con_entorno(self, estado: dict) -> dict:
        """Añade entorno, si el botón puede instalar y el progreso vivo."""
        return {
            **estado,
            "entorno": self.entorno,
            "modo_servidor": self.modo_servidor,
            "instalacion_automatica": False,
            "instalacion_guiada_posible": False,
            "verificacion_descarga": verificacion_descarga_r(self.plataforma),
        }

    def estado(self) -> dict:
        """Salud de R en lenguaje llano, con el arreglo si falta algo.

        Prueba los candidatos en orden: un Rscript que existe pero no
        responde no tapa a otro que sí. Los paquetes solo cuentan si
        están en la versión fijada exacta.

        Returns:
            Dict del puerto ``MotorR`` con origen de la detección y
            detalle de paquetes. Nunca lanza.
        """
        candidatos = self.candidatos_rscript()
        if not candidatos:
            mensaje = (
                "R no encontrado en este equipo. R es una dependencia "
                "externa guiada, no viene incluido en ETLMaster. El "
                "dashboard funciona perfecto sin R y tus salidas se "
                "exportan; el banco de trabajo queda en gris y no deja "
                "hacer nada dentro. Descarga la última versión de R desde el "
                "enlace oficial de CRAN de este aviso, instálala y "
                "pulsa «Comprobar R»."
            )
            pasos: list[str] = []
            if self.rscript_path:
                mensaje = (
                    "La ruta de R configurada en ETLMASTER_RSCRIPT no "
                    f"existe o no se puede ejecutar: «{self.rscript_path}». "
                    "Corrígela en el .env o quita la variable para que la "
                    "app busque R sola. El dashboard funciona perfecto sin R. "
                    "Si prefieres instalarlo, descarga la última versión de R "
                    "desde el enlace oficial de CRAN, instálala y pulsa "
                    "«Comprobar R»."
                )
            if self.en_contenedor:
                # En Docker el botón del aviso no promete lo
                # imposible: se dice en llano y se da el camino bueno.
                mensaje = MENSAJE_R_EN_DOCKER
                if self.rscript_path:
                    mensaje += (
                        f" Además, la ruta configurada en ETLMASTER_RSCRIPT "
                        f"(«{self.rscript_path}») no existe dentro del contenedor."
                    )
            return self._con_entorno(
                {
                    "disponible": False,
                    "estado": "no_encontrado",
                    "mensaje": mensaje,
                    "version": None,
                    "origen": None,
                    "paquetes_faltantes": [],
                    "paquetes_detalle": [],
                    "arreglo": "descargar_r",
                    "enlace_oficial": enlace_oficial_r(self.plataforma),
                    "pasos": pasos,
                }
            )
        ultimo_error = ""
        for origen, rscript in candidatos:
            try:
                proceso = self._ejecutar(
                    rscript,
                    _PLANTILLA_ESTADO,
                    [",".join(sorted(self.paquetes))],
                    min(self.tiempo_limite, TIEMPO_LIMITE_ESTADO_SEGUNDOS),
                )
            except ValueError as error:
                ultimo_error = str(error)
                continue
            lineas = [linea.strip() for linea in proceso.stdout.splitlines() if linea.strip()]
            version = lineas[0] if lineas and lineas[0].startswith("R version") else None
            if proceso.returncode != 0 or version is None:
                ultimo_error = "R está en este equipo pero no ha respondido al comprobarlo."
                continue
            instaladas = {}
            for linea in lineas[1:]:
                if "=" in linea:
                    nombre, instalada = linea.split("=", 1)
                    instaladas[nombre] = instalada
            detalle = [
                {
                    "paquete": paquete,
                    "version_fijada": fijada,
                    "version_instalada": (
                        None
                        if instaladas.get(paquete) in (None, "AUSENTE")
                        else instaladas[paquete]
                    ),
                }
                for paquete, fijada in sorted(self.paquetes.items())
            ]
            faltantes = [
                item["paquete"]
                for item in detalle
                if item["version_instalada"] != item["version_fijada"]
            ]
            if faltantes:
                lista = ", ".join(
                    f"«{item['paquete']}» {item['version_fijada']}"
                    + (f" (hay {item['version_instalada']})" if item["version_instalada"] else "")
                    for item in detalle
                    if item["paquete"] in faltantes
                )
                return self._con_entorno(
                    {
                        "disponible": True,
                        "estado": "faltan_paquetes",
                        "mensaje": (
                            f"Falta el paquete {lista} de R en su versión fijada. "
                            "La app lo instala en su propia carpeta, sin tocar "
                            "el resto de tu R."
                        ),
                        "version": version,
                        "origen": origen,
                        "ruta": rscript,
                        "paquetes_faltantes": faltantes,
                        "paquetes_detalle": detalle,
                        "arreglo": "instalar_paquetes",
                        "enlace_oficial": enlace_oficial_r(self.plataforma),
                    }
                )
            return self._con_entorno(
                {
                    "disponible": True,
                    "estado": "listo",
                    "mensaje": f"R listo ({origen}).",
                    "version": version,
                    "origen": origen,
                    "ruta": rscript,
                    "paquetes_faltantes": [],
                    "paquetes_detalle": detalle,
                    "arreglo": None,
                    "enlace_oficial": enlace_oficial_r(self.plataforma),
                }
            )
        # Habia candidatos pero ninguno respondio: no se afirma
        # que R no este instalado. Es un error
        # al comprobar, distinto del «no encontrado» confirmado.
        mensaje = (
            (ultimo_error + " " if ultimo_error else "")
            + "Revisa su instalación o descarga la última versión de "
            "R desde el enlace oficial de CRAN, instálala y pulsa "
            "«Comprobar R». El dashboard funciona perfecto sin R."
        )
        if self.en_contenedor:
            mensaje = MENSAJE_R_EN_DOCKER
        return self._con_entorno(
            {
                "disponible": False,
                "estado": "sin_comprobar",
                "mensaje": mensaje,
                "version": None,
                "origen": None,
                "paquetes_faltantes": [],
                "paquetes_detalle": [],
                "arreglo": "comprobar_r",
                "enlace_oficial": enlace_oficial_r(self.plataforma),
                "pasos": [],
            }
        )

    # -- Análisis -----------------------------------------------------------

