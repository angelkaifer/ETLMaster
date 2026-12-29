"""Entidades del dominio: programación y destino en carpeta.

Dominio puro: sin FastAPI, SQLAlchemy ni formatos de archivo. Las
propiedades validan con ``validaciones.py`` y el constructor asigna
``self.x = x``.
"""

from dataclasses import dataclass
from datetime import datetime

from etlmaster.programacion.programacion import Horario

from .constantes import (
    DECIMALES_CSV,
    ESTADOS_EJECUCION_PROGRAMADA,
    FORMATOS_DESTINO_CARPETA,
    ORIGENES_EJECUCION_PROGRAMADA,
)
from .validaciones import (
    validar_booleano,
    validar_en_opciones,
    validar_entero,
    validar_fecha_hora,
    validar_texto,
)


@dataclass(frozen=True)
class DestinoCarpeta:
    """Dónde dejar el resultado tras la pasada buena.

    Args:
        carpeta: ruta completa de la carpeta destino, tal cual la
            declaró la persona (en servidor, carpeta del servidor
            contenida en la de su cuenta; la aplicación lo comprueba
            al declarar y otra vez al entregar).
        salida_id: salida del proyecto cuyo resultado se deja.
        formato: csv, xlsx (Excel) o html congelado.
        decimal_csv: decimal del CSV si el formato es CSV, «coma»
            (como siempre) o «punto»; en Excel/HTML no manda nada.
        incluir_personales: declaración expresa de incluir
            los datos personales; por defecto van ocultos como en
porque el archivo puede acabar en una carpeta
            compartida sin que nadie lo mire antes.
    """

    carpeta: str
    salida_id: str
    formato: str = "csv"
    incluir_personales: bool = False
    decimal_csv: str = "coma"

    def __post_init__(self) -> None:
        """Valida el destino con mensajes en llano.

        Raises:
            TypeError: si algún valor no es del tipo esperado.
            ValueError: si falta la carpeta o la salida, la ruta no
                tiene forma de ruta o el formato no vale.
        """
        carpeta = validar_texto(
            self.carpeta, "carpeta destino", maximo=1000)
        if "\x00" in carpeta or "\n" in carpeta or "\r" in carpeta:
            raise ValueError(
                "Esa carpeta no tiene forma de ruta. Escribe la ruta "
                "completa de la carpeta destino.")
        object.__setattr__(self, "carpeta", carpeta.strip())
        object.__setattr__(
            self, "salida_id",
            validar_texto(self.salida_id, "salida destino", maximo=200))
        object.__setattr__(
            self, "formato",
            validar_en_opciones(
                self.formato, "formato destino",
                FORMATOS_DESTINO_CARPETA))
        object.__setattr__(
            self, "decimal_csv",
            validar_en_opciones(
                self.decimal_csv, "decimal del CSV", DECIMALES_CSV))
        object.__setattr__(
            self, "incluir_personales",
            validar_booleano(
                self.incluir_personales, "incluir personales"))


@dataclass(frozen=True)
class Programacion:
    """Una ejecución automática repetida de un proyecto.

    Args:
        id: identificador único.
        proyecto_id: proyecto que se ejecuta entero, como al pulsar
            «Ejecutar transformación» en Trabajo.
        nombre: nombre en llano que pone la persona.
        horario: frecuencia y hora del sistema (ver ``programacion``).
        activa: si está activa; pausada no se ejecuta ni se omite,
            simplemente espera a que la persona la active.
        creada_en: cuándo se creó (UTC consciente de zona).
        proxima_en: próximo instante en que toca, en UTC; ``None``
            solo mientras está pausada.
        ultima_en: última vez que tocó o se probó, en UTC.
        destino: carpeta donde dejar el resultado tras la pasada
            buena; ``None`` si no se declaró, como antes.
        destino_version: qué declaración de destino manda: sube al declarar, quitar o cambiar la
            carpeta o la salida, para que el aviso de una entrega
            fallida quede atado a la declaración que falló y no
            resucite al redeclarar un destino nuevo.
    """

    id: str
    proyecto_id: str
    nombre: str
    horario: Horario
    creada_en: datetime
    activa: bool = True
    proxima_en: datetime | None = None
    ultima_en: datetime | None = None
    destino: DestinoCarpeta | None = None
    destino_version: int = 0

    def __post_init__(self) -> None:
        """Valida la programación.

        Raises:
            TypeError: si algún valor no es del tipo esperado.
            ValueError: si falta un texto o una fecha no vale.
        """
        for campo in ("id", "proyecto_id"):
            object.__setattr__(self, campo, validar_texto(getattr(self, campo), campo))
        object.__setattr__(
            self, "nombre", validar_texto(self.nombre, "nombre de la programación", maximo=200)
        )
        if not isinstance(self.horario, Horario):
            raise TypeError(
                f"«horario» debe ser un Horario; se ha recibido {type(self.horario).__name__}."
            )
        object.__setattr__(self, "activa", validar_booleano(self.activa, "activa"))
        object.__setattr__(self, "creada_en", validar_fecha_hora(self.creada_en, "creada_en"))
        for campo in ("proxima_en", "ultima_en"):
            valor = getattr(self, campo)
            if valor is not None:
                object.__setattr__(self, campo, validar_fecha_hora(valor, campo))
        if self.destino is not None and not isinstance(
                self.destino, DestinoCarpeta):
            raise TypeError(
                "«destino» debe ser un DestinoCarpeta o nada; se ha "
                f"recibido {type(self.destino).__name__}.")
        object.__setattr__(
            self, "destino_version",
            validar_entero(self.destino_version, "destino_version",
                           minimo=0))


@dataclass(frozen=True)
class EjecucionProgramada:
    """Lo que pasó una vez que tocaba ejecutar (o se probó a mano).

    Args:
        id: identificador único.
        programacion_id: programación a la que pertenece.
        proyecto_id: proyecto ejecutado.
        origen: programada (tocaba por horario) o ahora («Ejecutar
            ahora» para probar, sin mover la próxima por horario).
        prevista_para: instante en que tocaba, en UTC.
        estado: en_curso, terminada, terminada_con_errores, con_error
            u omitida.
        iniciada_en: cuándo empezó de verdad; ``None`` si se omitió.
        terminada_en: cuándo terminó; ``None`` en curso u omitida.
        resumen: resultado en llano, como el de la ejecución manual.
        error: motivo en llano si falló o se omitió; vacío si fue bien.
        destino_archivo: ruta completa del archivo fechado dejado en
            la carpeta destino tras la pasada buena; ``None``
            si no había destino, no se entregó o no tocaba entregar.
        destino_error: motivo en llano si la pasada de datos fue
            buena pero el archivo no se pudo dejar en la carpeta;
            las cifras nuevas quedan, la entrega no se finge.
        destino_version: declaración de destino con la que se
            intentó la entrega; ``None``
            en el historial anterior, que se lee como hasta ahora.
    """

    id: str
    programacion_id: str
    proyecto_id: str
    origen: str
    prevista_para: datetime
    estado: str
    iniciada_en: datetime | None = None
    terminada_en: datetime | None = None
    resumen: str = ""
    error: str = ""
    destino_archivo: str | None = None
    destino_error: str | None = None
    destino_version: int | None = None

    def __post_init__(self) -> None:
        """Valida la ejecución programada.

        Raises:
            TypeError: si algún valor no es del tipo esperado.
            ValueError: si el estado u origen no existe.
        """
        for campo in ("id", "programacion_id", "proyecto_id"):
            object.__setattr__(self, campo, validar_texto(getattr(self, campo), campo))
        object.__setattr__(
            self,
            "origen",
            validar_en_opciones(self.origen, "origen", ORIGENES_EJECUCION_PROGRAMADA),
        )
        object.__setattr__(
            self,
            "estado",
            validar_en_opciones(
                self.estado, "estado de la ejecución programada", ESTADOS_EJECUCION_PROGRAMADA
            ),
        )
        object.__setattr__(
            self, "prevista_para", validar_fecha_hora(self.prevista_para, "prevista_para")
        )
        for campo in ("iniciada_en", "terminada_en"):
            valor = getattr(self, campo)
            if valor is not None:
                object.__setattr__(self, campo, validar_fecha_hora(valor, campo))
        object.__setattr__(
            self, "resumen", validar_texto(self.resumen, "resumen", permitir_vacio=True)
        )
        object.__setattr__(self, "error", validar_texto(self.error, "error", permitir_vacio=True))
        for campo in ("destino_archivo", "destino_error"):
            valor = getattr(self, campo)
            if valor is not None:
                object.__setattr__(
                    self, campo,
                    validar_texto(valor, campo, maximo=2000))
        if self.destino_version is not None:
            object.__setattr__(
                self, "destino_version",
                validar_entero(self.destino_version, "destino_version",
                               minimo=0))
