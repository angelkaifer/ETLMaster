"""Código del banco en R e instalación guiada de paquetes."""

import contextlib
import csv
import hashlib
import math
import os
import re
import tempfile
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path

from etlmaster.dominio.tipos import (
    Tabla,
    convertir,
    es_vacio,
    interpretar_fecha,
    interpretar_momento,
)

from .r_enlaces import MAX_FILAS_ANALISIS_R, TIEMPO_LIMITE_INSTALACION_SEGUNDOS
from .r_plantillas import _PLANTILLA_CODIGO_BANCO, url_paquete_cran
from .r_validacion import (
    MAX_COLUMNAS_RESULTADO_R,
    MAX_FILAS_RESULTADO_R,
    PAQUETES_R_GENERADO_PERMITIDOS,
    _error_r_en_llano,
    validar_codigo_r_editado,
)

# Fecha clara y completa: día, mes y año de cuatro cifras que
# existe en el calendario. Sin año («12/11») o con año de dos
# cifras («12/11/26») no es clara: habría que adivinar el año o el
# siglo, y eso no se interpreta en silencio. Año-mes sin día
# («2023-01») tampoco: no se inventa el día 1.
_FECHA_CLARA_RE = (
    re.compile(r"^\d{4}([-/.])\d{1,2}\1\d{1,2}$"),
    re.compile(r"^\d{1,2}([-/.])\d{1,2}\1\d{4}$"),
    re.compile(
        r"^(?:(?:lunes|martes|miércoles|miercoles|jueves|viernes|"
        r"sábado|sabado|domingo|lun|mar|mié|mie|jue|vie|sáb|sab|dom)"
        r"\.?,?\s+)?"
        r"(?:\d{1,2}(?: de)? [a-záéíóúñ]+\.?(?: de)? \d{4}|"
        r"[a-záéíóúñ]+\.? \d{1,2},? \d{4})$",
        re.IGNORECASE,
    ),
)
# Fecha clara seguida de hora: «2023-01-01 09:30:00», con zona si
# viene. La parte de fecha se comprueba aparte con la misma regla.
_MOMENTO_CLARO_RE = re.compile(
    r"^(.+?)[T ](\d{1,2}):(\d{2})(?::(\d{2})(?:\.(\d{1,6}))?)?"
    r"\s*(a\.?\s?m\.?|p\.?\s?m\.?|am|pm)?"
    r"\s*(Z|[+-]\d{2}:?\d{2})?$",
    re.IGNORECASE,
)
# Lo que R escribe de una Date y de una POSIXct: año con las
# cifras que hagan falta («999-01-02») y hora de pared con su
# desplazamiento pegado si llevaba zona («2023-01-01 09:30:00+0100»).
_FECHA_R_RE = re.compile(r"^(\d{1,4})-(\d{2})-(\d{2})$")
_MOMENTO_R_RE = re.compile(
    r"^(\d{1,4})-(\d{2})-(\d{2}) (\d{2}):(\d{2}):(\d{2})"
    r"(?:\.(\d{1,6}))?([+-]\d{4})?$"
)


@lru_cache(maxsize=65536)
def _fecha_clara(texto: str) -> str | None:
    """Fecha clara y completa en ISO, o ``None`` si no lo es."""
    limpio = texto.strip()
    if not any(patron.match(limpio) for patron in _FECHA_CLARA_RE):
        return None
    fecha = interpretar_fecha(limpio)
    return fecha.isoformat() if fecha is not None else None


@lru_cache(maxsize=65536)
def _momento_claro(texto: str) -> str | None:
    """Fecha con hora clara y completa en ISO, o ``None``."""
    limpio = texto.strip()
    coincidencia = _MOMENTO_CLARO_RE.match(limpio)
    if coincidencia is None or _fecha_clara(coincidencia.group(1)) is None:
        return None
    momento = interpretar_momento(limpio)
    return momento.isoformat() if momento is not None else None


def _fecha_de_r(texto: str) -> str | None:
    """Date de R en ISO, o ``None`` si el programa no la guarda.

    Un año anterior a 0001 o posterior a 9999 no cabe en una fecha
    del programa: se devuelve ``None`` y la columna queda texto
    tal cual, sin perder el valor ni inventar otro.
    """
    coincidencia = _FECHA_R_RE.match(texto)
    if coincidencia is None:
        return None
    try:
        return date(*(int(parte) for parte in coincidencia.groups())).isoformat()
    except ValueError:
        return None


def _momento_de_r(texto: str) -> str | None:
    """POSIXct/POSIXlt de R en ISO, o ``None`` si no cabe."""
    coincidencia = _MOMENTO_R_RE.match(texto)
    if coincidencia is None:
        return None
    anio, mes, dia, hora, minuto, segundo, fraccion, zona = coincidencia.groups()
    desplazamiento = None
    if zona:
        horas, minutos = int(zona[1:3]), int(zona[3:5])
        if minutos > 59 or horas > 14 or (horas == 14 and minutos):
            return None
        desplazamiento = timezone(
            timedelta(hours=horas, minutes=minutos) * (1 if zona[0] == "+" else -1)
        )
    try:
        momento = datetime(
            int(anio),
            int(mes),
            int(dia),
            int(hora),
            int(minuto),
            int(segundo),
            int((fraccion or "0").ljust(6, "0")),
            tzinfo=desplazamiento,
        )
    except ValueError:
        return None
    return momento.isoformat()


def _tipo_y_valores_vuelta(
    valores: list, declarado: str
) -> tuple[str, list]:
    """Tipo y valores de una columna que vuelve de R.

    La clase que R declaró manda: ``Date`` llega fecha y
    ``POSIXct``/``POSIXlt`` fecha y hora, también si todo viene
    vacío. Sin clase fecha, solo se reconoce lo claro: todos los
    valores no vacíos fecha clara y completa (o fecha con hora
    clara y completa) y la columna llega como fecha, normalizada
    a ISO. Lo que parezca fecha pero no lo sea —imposible, sin
    año, año-mes sin día, mezcla con texto— no se convierte a la
    fuerza: la columna queda texto tal cual, entera. El resto,
    numero/texto como siempre.

    Args:
        valores: valores del CSV de resultado, tal cual.
        declarado: «fecha», «fecha_hora» u «otro», según la clase
            que la columna tenía en R.

    Returns:
        Par ``(tipo, valores)`` con los huecos como ``None``.
    """
    huecos = (None, "", "NA")
    if declarado in ("fecha", "fecha_hora"):
        convertir_valor = _fecha_de_r if declarado == "fecha" else _momento_de_r
        convertidos = [
            None if valor in huecos else convertir_valor(valor) for valor in valores
        ]
        if all(
            convertido is not None or valor in huecos
            for convertido, valor in zip(convertidos, valores, strict=True)
        ):
            return declarado, convertidos
        # Fuera de lo que el programa guarda: texto tal cual.
        return "texto", [None if valor in huecos else valor for valor in valores]
    no_vacios = [valor for valor in valores if valor not in huecos]
    for tipo, reconocer in (("fecha", _fecha_clara), ("fecha_hora", _momento_claro)):
        if no_vacios and all(reconocer(valor) is not None for valor in no_vacios):
            return tipo, [
                None if valor in huecos else reconocer(valor) for valor in valores
            ]
    numerica = True
    for valor in no_vacios:
        try:
            float(valor)
        except (TypeError, ValueError):
            numerica = False
            break
    if numerica:
        return "numero", [
            None
            if valor in huecos
            else int(float(valor))
            if float(valor) == int(float(valor))
            else float(valor)
            for valor in valores
        ]
    return "texto", [None if valor in huecos else valor for valor in valores]


class _CodigoR:
    def ejecutar_codigo_generado_banco(
        self, tabla: Tabla, codigo: str, semilla: int, paquetes_permitidos=()
    ) -> dict:
        """Ejecuta código generado por la app con paquetes declarados.

        Solo namespaces del catálogo cerrado/recomendados que viajan
        con R; el resto de la frontera (sin archivos/red/sistema) es
        la misma que para código tocado. Código de la persona nunca
        entra por aquí.
        """
        permitidos = tuple(p for p in paquetes_permitidos if p in PAQUETES_R_GENERADO_PERMITIDOS)
        return self.ejecutar_codigo_banco(tabla, codigo, semilla, paquetes_permitidos=permitidos)

    def ejecutar_codigo_banco(
        self, tabla: Tabla, codigo: str, semilla: int, paquetes_permitidos=()
    ) -> dict:
        """Ejecuta el código R tocado de una pieza del banco.

        Frontera (ver el bloque de ``validar_codigo_r_editado``):
        validación estática sin archivos/red/sistema, entorno R propio
        con lo peligroso tapado, entra «datos» y sale «resultado»
        comprobado, proceso sin shell con tiempo límite y entorno
        mínimo, y en Linux bubblewrap en solo lectura si funciona.
        No es un aislamiento absoluto y así se declara en la interfaz.

        Args:
            tabla: tabla que llega a la pieza (única entrada).
            codigo: código R tocado por la persona.
            semilla: semilla visible para lo aleatorio.

        Returns:
            Dict ``{tabla: {columnas, filas}, cifra: dict o None,
            texto: str o None}``.

        Raises:
            ValueError: en llano si el código usa lo prohibido, falta
                R o el código falla; aislado a esta pieza.
        """
        validar_codigo_r_editado(codigo, paquetes_permitidos)
        if len(tabla.filas) > MAX_FILAS_ANALISIS_R:
            raise ValueError(
                f"El código R de esta pieza admite hasta {MAX_FILAS_ANALISIS_R:,} "
                "filas y la tabla que llega tiene más. Filtra o agrupa antes."
            )
        candidatos = self.candidatos_rscript()
        if not candidatos:
            raise ValueError(
                "R no encontrado en este equipo, así que el código tocado "
                "de esta pieza no se puede ejecutar. El resto del banco y "
                "el dashboard funcionan perfectos sin R. Descarga la última "
                "versión de R desde el enlace oficial de CRAN de este "
                "aviso, instálala y pulsa «Comprobar R», o vuelve al código "
                "generado."
            )
        nombres = [columna.nombre for columna in tabla.columnas]
        with self._temporal("etlmaster-r-codigo-") as carpeta:
            base = Path(carpeta)
            entrada = base / "datos.csv"
            salida_tabla = base / "resultado.csv"
            salida_cifra = base / "cifra.txt"
            salida_texto = base / "texto.txt"
            salida_tipos = base / "tipos.txt"
            salida_error = base / "error.txt"
            ruta_codigo = base / "codigo_pieza.R"
            ruta_codigo.write_text(codigo, encoding="utf-8")
            with entrada.open("w", newline="", encoding="utf-8") as archivo:
                escritor = csv.DictWriter(archivo, fieldnames=nombres)
                escritor.writeheader()
                tipos = {columna.nombre: columna.tipo for columna in tabla.columnas}
                for fila in tabla.filas:
                    registro = {}
                    for nombre in nombres:
                        valor = fila.get(nombre)
                        if es_vacio(valor):
                            registro[nombre] = ""
                        elif tipos.get(nombre) in ("porcentaje", "duracion"):
                            # Según su tipo: puntos porcentuales y
                            # minutos, como los lee la pieza en Python.
                            # El .numero de R es estricto como «numero»
                            # («28,5 %» no es un número a secas).
                            try:
                                registro[nombre] = repr(
                                    float(convertir(valor, tipos[nombre]))  # type: ignore[arg-type]
                                )
                            except ValueError:
                                registro[nombre] = valor
                        else:
                            registro[nombre] = valor
                    escritor.writerow(registro)
            argumentos = [
                str(entrada),
                str(salida_tabla),
                str(salida_cifra),
                str(salida_error),
                str(ruta_codigo),
                str(semilla),
                str(salida_texto),
                str(salida_tipos),
            ]
            proceso = None
            for _origen, rscript in candidatos:
                for ruta in (
                    salida_tabla,
                    salida_cifra,
                    salida_error,
                    salida_texto,
                    salida_tipos,
                ):
                    ruta.unlink(missing_ok=True)
                try:
                    proceso = self._ejecutar(
                        rscript,
                        _PLANTILLA_CODIGO_BANCO,
                        argumentos,
                        self.tiempo_limite,
                        aislar=True,
                        carpetas_aislamiento=(base,),
                    )
                except ValueError:
                    if _origen == candidatos[-1][0]:
                        raise
                    continue
                if salida_tabla.is_file() or salida_error.is_file():
                    break
                if proceso.stderr.strip().startswith("bwrap:"):
                    if self.modo_servidor:
                        # Fallar cerrado: en el servicio web no se
                        # repite sin aislamiento.
                        raise ValueError(
                            "En el servicio web el código R solo se ejecuta "
                            "con aislamiento (bubblewrap) y en este servidor "
                            "no ha podido arrancar, así que esta pieza no se "
                            "ha calculado. El resto del banco y el dashboard "
                            "funcionan sin R; pide a quien administra el "
                            "servidor que revise bubblewrap."
                        )
                    # En local, bubblewrap no puede en este equipo: se
                    # repite sin esa capa, con el resto de la frontera
                    # intacta y declarada (es el R de la propia persona).
                    for ruta in (
                        salida_tabla,
                        salida_cifra,
                        salida_error,
                        salida_texto,
                        salida_tipos,
                    ):
                        ruta.unlink(missing_ok=True)
                    proceso = self._ejecutar(
                        rscript,
                        _PLANTILLA_CODIGO_BANCO,
                        argumentos,
                        self.tiempo_limite,
                    )
                    break
            if salida_error.is_file():
                mensaje = salida_error.read_text(encoding="utf-8", errors="replace").strip()
                mensaje = mensaje.replace(carpeta, "la carpeta temporal")
                en_llano = _error_r_en_llano(
                    mensaje[:500], total_lineas=len(codigo.splitlines()) or 1
                )
                arranque = (
                    "Tu código R no se entiende en esta pieza: "
                    if mensaje.startswith("Tu código R no se entiende:")
                    else "Tu código R ha fallado en esta pieza: "
                )
                raise ValueError(
                    arranque
                    + en_llano
                    + " Revisa el código, deshaz el cambio o vuelve al "
                    "código generado; el resto del banco sigue igual."
                )
            if proceso is None or proceso.returncode != 0 or not salida_tabla.is_file():
                raise ValueError(
                    "El código R de esta pieza no ha devuelto un resultado "
                    "que se entienda y la pieza no se ha calculado. Revisa "
                    "el estado de R en Ajustes y ayuda; el resto sigue igual."
                )
            with salida_tabla.open(newline="", encoding="utf-8") as archivo:
                lector = csv.DictReader(archivo)
                columnas_salida = list(lector.fieldnames or [])
                filas_crudas = list(lector)
            if (
                len(filas_crudas) > MAX_FILAS_RESULTADO_R
                or len(columnas_salida) > MAX_COLUMNAS_RESULTADO_R
            ):
                raise ValueError(
                    "«resultado» es demasiado grande para la pieza. Agrupa o filtra antes."
                )
            cifra: dict[str, float] | None = None
            if salida_cifra.is_file():
                cifra = {}
                for linea in salida_cifra.read_text(
                    encoding="utf-8", errors="replace"
                ).splitlines():
                    clave, separador, valor = linea.partition("=")
                    if not separador:
                        continue
                    try:
                        numero = float(valor.strip())
                    except ValueError:
                        continue
                    if numero == numero:
                        cifra[clave.strip()] = numero
                if not cifra:
                    cifra = None
            texto = None
            if salida_texto.is_file():
                texto = salida_texto.read_text(
                    encoding="utf-8", errors="replace"
                ).rstrip("\n")[:20_000] or None
            # La clase fecha que cada columna tenía en R, una línea
            # por columna en orden. Si no llega o no cuadra con las
            # columnas, no se adivina: queda el reconocimiento de
            # fecha clara sobre el texto.
            tipos_declarados: list[str] = []
            if salida_tipos.is_file():
                tipos_declarados = [
                    linea.strip()
                    for linea in salida_tipos.read_text(
                        encoding="utf-8", errors="replace"
                    ).splitlines()
                ]
            if len(tipos_declarados) != len(columnas_salida) or any(
                declarado not in ("fecha", "fecha_hora", "otro")
                for declarado in tipos_declarados
            ):
                tipos_declarados = ["otro"] * len(columnas_salida)
        tipos_salida: list[str] = []
        valores_salida: list[list] = []
        for posicion, nombre in enumerate(columnas_salida):
            tipo, valores = _tipo_y_valores_vuelta(
                [fila.get(nombre) for fila in filas_crudas],
                tipos_declarados[posicion],
            )
            tipos_salida.append(tipo)
            valores_salida.append(valores)
        filas = [
            {
                nombre: valores_salida[posicion][indice]
                for posicion, nombre in enumerate(columnas_salida)
            }
            for indice in range(len(filas_crudas))
        ]
        return {
            "tabla": {
                "columnas": [
                    {"nombre": nombre, "tipo": tipos_salida[posicion]}
                    for posicion, nombre in enumerate(columnas_salida)
                ],
                "filas": filas,
            },
            "cifra": cifra,
            "texto": texto,
        }

    # -- Instalación guiada -------------------------------------------------

    def instalar_paquetes(self) -> dict:
        """Instala los paquetes de R que falten, con versiones fijadas.

        Los paquetes van a la biblioteca propia de la app
        (``r-paquetes`` en la carpeta de datos), nunca a la del sistema.
        Hoy el análisis usa solo R base y no falta ninguno.

        Returns:
            Dict con el estado tras instalar.

        Raises:
            ValueError: si R no está disponible o un paquete no se puede
                instalar, en lenguaje llano.
        """
        self._sin_instalacion_en_servidor()
        estado = self.estado()
        if not estado["disponible"]:
            if estado.get("estado") == "sin_comprobar":
                raise ValueError(
                    "No se ha podido comprobar si R está en este "
                    "equipo: no se afirma que falte. Pulsa "
                    "«Comprobar R» otra vez antes de instalar paquetes."
                )
            raise ValueError(
                "R no encontrado en este equipo: primero descarga la última "
                "versión de R desde el enlace oficial de CRAN, instálala "
                "y pulsa «Comprobar R»."
            )
        faltantes = estado["paquetes_faltantes"]
        if not faltantes:
            return estado
        # Fallar cerrado antes de tocar la red: sin huella SHA-256
        # fijada en código no se descarga código de CRAN para
        # ejecutarlo en la instalación.
        sin_huella = [p for p in faltantes if p not in self.huellas_paquetes]
        if sin_huella:
            lista = ", ".join(f"«{paquete}»" for paquete in sin_huella)
            raise ValueError(
                f"El paquete {lista} de R no tiene huella SHA-256 fijada "
                "en esta versión y no se ha descargado ni instalado nada: "
                "sin huella verificada no se ejecuta código de red. "
                "El resto del banco funciona con R base."
            )
        self.carpeta_paquetes.mkdir(parents=True, exist_ok=True)
        for paquete in faltantes:
            version = self.paquetes[paquete]
            with tempfile.TemporaryDirectory(prefix="etlmaster-r-paquete-") as carpeta:
                tarball = Path(carpeta) / f"{paquete}_{version}.tar.gz"
                try:
                    self._descargar_paquete(url_paquete_cran(paquete, version), tarball)
                except ValueError:
                    raise
                except Exception:
                    raise ValueError(
                        f"No se ha podido descargar el paquete «{paquete}» de R "
                        "desde CRAN. Comprueba tu conexión y pulsa «Instalación "
                        "automática de R» en este aviso para intentarlo de nuevo."
                    ) from None
                huellas = self._huellas_archivo(tarball)
                if huellas is None or huellas[1] != self.huellas_paquetes[paquete]:
                    raise ValueError(
                        f"La huella SHA-256 del paquete «{paquete}» de R no "
                        "coincide con la fijada en esta versión y no se ha "
                        "instalado nada. Comprueba tu conexión y pulsa "
                        "«Instalar los paquetes que faltan» en este aviso para "
                        "intentarlo de nuevo."
                    )
                script = (
                    "install.packages(commandArgs(trailingOnly = TRUE)[1], "
                    'repos = NULL, type = "source", '
                    "lib = commandArgs(trailingOnly = TRUE)[2])\n"
                )
                proceso = self._ejecutar(
                    estado.get("ruta") or self.buscar_rscript() or "",
                    script,
                    [str(tarball), str(self.carpeta_paquetes)],
                    TIEMPO_LIMITE_INSTALACION_SEGUNDOS,
                )
            if proceso.returncode != 0:
                raise ValueError(
                    f"No se ha podido instalar el paquete «{paquete}» de R. "
                    "Comprueba tu conexión y pulsa «Instalar los paquetes "
                    "que faltan» en este aviso para intentarlo "
                    "de nuevo."
                )
        estado_final = self.estado()
        if estado_final["paquetes_faltantes"]:
            lista = ", ".join(f"«{paquete}»" for paquete in estado_final["paquetes_faltantes"])
            raise ValueError(
                f"El paquete {lista} de R no ha quedado en su versión "
                "fijada tras instalarlo. Comprueba tu conexión y pulsa "
                "«Comprobar R» en este aviso para intentarlo de nuevo."
            )
        return estado_final

    @staticmethod
    def _huellas_archivo(ruta: Path) -> tuple[str, str] | None:
        """(MD5, SHA-256) de un archivo, o None si no se puede leer."""
        md5 = hashlib.md5(usedforsecurity=False)
        sha256 = hashlib.sha256()
        try:
            with ruta.open("rb") as archivo:
                for trozo in iter(lambda: archivo.read(1024 * 1024), b""):
                    md5.update(trozo)
                    sha256.update(trozo)
        except OSError:
            return None
        return md5.hexdigest(), sha256.hexdigest()

    @staticmethod
    @contextlib.contextmanager
    def _flujo_https_cran(url: str, que: str):
        """GET a CRAN siguiendo redirecciones a mano, validadas antes.

        Con ``follow_redirects=True`` el GET al destino desviado ya se
        había hecho cuando se comprobaba el camino: un espejo
        comprometido podía hacer golpear un servicio interno. Aquí
        cada ``Location`` se valida (HTTPS y host de CRAN) antes de
        pedirla; si se desvía, no se hace esa petición.
        """
        import httpx

        def valida(destino: str) -> None:
            url_destino = httpx.URL(destino)
            if url_destino.scheme != "https" or not (
                url_destino.host == "cran.r-project.org"
                or url_destino.host.endswith(".r-project.org")
            ):
                raise ValueError(
                    f"La descarga de {que} se ha desviado fuera de CRAN "
                    f"(«{url_destino.host}»), así que se ha detenido por "
                    "seguridad y no se ha ejecutado ni instalado nada. "
                    "Vuelve a intentarlo o descárgalo tú desde el enlace "
                    "oficial."
                )

        actual = url
        for _ in range(6):
            valida(actual)
            with httpx.stream(
                "GET",
                actual,
                follow_redirects=False,
                timeout=httpx.Timeout(connect=30, read=120, write=30, pool=30),
                headers={"User-Agent": "ETLMaster"},
            ) as respuesta:
                if respuesta.status_code in (301, 302, 303, 307, 308):
                    destino = respuesta.headers.get("location", "")
                    if not destino:
                        respuesta.raise_for_status()
                    actual = str(httpx.URL(actual).join(destino))
                    continue
                respuesta.raise_for_status()
                yield respuesta
                return
        raise ValueError(
            f"La descarga de {que} ha redirigido demasiadas veces y se "
            "ha detenido por seguridad; no se ha ejecutado nada."
        )

    @staticmethod
    def _descargar_paquete(url: str, destino: Path) -> None:
        """Descarga el tarball de CRAN a un archivo temporal, con control.

        Mismo control que el instalador: solo HTTPS de CRAN en todo el
        camino de redirecciones, tope de tamaño y escritura exclusiva.
        Antes iba con urllib sin mirar a dónde redirigía ni cuánto
        bajaba. La huella SHA-256 la verifica quien llama, antes de
        instalar; si la descarga se desvía, no queda archivo.

        Raises:
            ValueError: si se desvía fuera de CRAN o es demasiado grande.
        """
        try:
            with _CodigoR._flujo_https_cran(url, "el paquete de R") as respuesta:
                destino.unlink(missing_ok=True)
                descriptor = os.open(destino, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                total = 0
                try:
                    for trozo in respuesta.iter_bytes(chunk_size=256 * 1024):
                        total += len(trozo)
                        if total > 500 * 1024 * 1024:
                            raise ValueError(
                                "La descarga del paquete de R es demasiado "
                                "grande para ser el paquete fijado de CRAN, "
                                "así que se ha detenido y no se ha "
                                "instalado nada."
                            )
                        os.write(descriptor, trozo)
                finally:
                    os.close(descriptor)
        except BaseException:
            destino.unlink(missing_ok=True)
            raise


def _es_finito(numero: float) -> bool:
    """True si el número cabe en un float usable (ni NaN ni infinito)."""
    return math.isfinite(numero)


def _formatear_atipico(texto: str) -> str:
    """Un atípico tal cual se nombra en el aviso, con coma decimal."""
    try:
        numero = float(texto)
    except ValueError:
        return texto.strip()
    if numero == int(numero) and abs(numero) < 1e16:
        return str(int(numero))
    return f"{numero:.12g}".replace(".", ",")

def _numero(texto: str) -> int | float:
    """Convierte un número escrito por R a int o float sin ruido binario.

    Raises:
        ValueError: en lenguaje llano si R devuelve NA/Inf (no se pudo
            calcular), nunca el error técnico de conversión.
    """
    try:
        valor = round(float(texto), 10)
    except (TypeError, ValueError):
        raise ValueError(
            "R no ha podido calcular ese resultado con estos datos. "
            "Revisa que la columna sea numérica y tenga valores."
        ) from None
    if valor != valor or valor in (float("inf"), float("-inf")):
        raise ValueError(
            "R no ha podido calcular ese resultado con estos datos. "
            "Revisa que la columna sea numérica y tenga valores."
        )
    return int(valor) if valor.is_integer() else valor
