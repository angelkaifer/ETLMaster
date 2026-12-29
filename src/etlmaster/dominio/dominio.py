"""Entidades del dominio: proyecto, fuente, carga, nodo, conexión y salida.

Dominio puro: sin FastAPI, SQLAlchemy ni formatos de archivo. Las
propiedades validan con ``validaciones.py`` y el constructor asigna
``self.x = x``.
"""

from datetime import datetime

from .constantes import (
    DECIMALES_CSV,
    FORMATOS_DESTINO_CARPETA,
    MODOS_CONEXION,
    SALIDAS_CONEXION,
    TIPOS_ARCHIVO,
    TIPOS_FUENTE,
    TIPOS_NODO,
    es_nombre_salida_por_defecto,
)
from .informes import CopiaInforme, Ejecucion, Informe, ResultadoPaso
from .piezas_banco import CableBanco, ComponenteBanco, PiezaBanco, ResultadoPiezaBanco
from .programadas import DestinoCarpeta, EjecucionProgramada, Programacion
from .tipos import TIPOS, Columna, Tabla
from .validaciones import (
    validar_booleano,
    validar_decimal,
    validar_diccionario,
    validar_en_opciones,
    validar_entero,
    validar_fecha_hora,
    validar_texto,
    validar_texto_opcional,
    validar_tupla,
)

__all__ = [
    "TIPOS",
    "Carga",
    "Columna",
    "Conexion",
    "CopiaInforme",
    "Ejecucion",
    "Fuente",
    "Informe",
    "Programacion",
    "DestinoCarpeta",
    "DECIMALES_CSV",
    "FORMATOS_DESTINO_CARPETA",
    "EjecucionProgramada",
    "CableBanco",
    "ComponenteBanco",
    "Nodo",
    "PiezaBanco",
    "Proyecto",
    "ResultadoPiezaBanco",
    "ResultadoPaso",
    "Salida",
    "Tabla",
]


class Proyecto:
    """Proyecto de trabajo con sus fuentes, lienzo, salidas e informes."""

    def __init__(
        self,
        id: str,
        nombre: str,
        creado_en: datetime,
        descripcion: str = "",
        archivado: bool = False,
        eliminado_en: datetime | None = None,
    ) -> None:
        """Crea el proyecto.

        Args:
            id: identificador único.
            nombre: nombre visible, no vacío.
            creado_en: marca de tiempo UTC con zona horaria.
            descripcion: descripción breve opcional de una línea.
            archivado: si está archivado (fuera de la lista principal).
            eliminado_en: cuándo pasó a la papelera; ``None`` si está vivo.

        Raises:
            TypeError: si algún valor no es del tipo esperado.
            ValueError: si el nombre está vacío o la fecha no lleva zona.
        """
        self.id = id
        self.nombre = nombre
        self.creado_en = creado_en
        self.descripcion = descripcion
        self.archivado = archivado
        self.eliminado_en = eliminado_en

    @property
    def id(self) -> str:
        """Identificador único."""
        return self._id

    @id.setter
    def id(self, valor: str) -> None:
        self._id = validar_texto(valor, "id")

    @property
    def nombre(self) -> str:
        """Nombre visible."""
        return self._nombre

    @nombre.setter
    def nombre(self, valor: str) -> None:
        self._nombre = validar_texto(valor, "nombre del proyecto")

    @property
    def creado_en(self) -> datetime:
        """Cuándo se creó (UTC)."""
        return self._creado_en

    @creado_en.setter
    def creado_en(self, valor: datetime) -> None:
        self._creado_en = validar_fecha_hora(valor, "creado_en")

    @property
    def descripcion(self) -> str:
        """Descripción breve opcional."""
        return self._descripcion

    @descripcion.setter
    def descripcion(self, valor: str) -> None:
        if not isinstance(valor, str):
            raise TypeError("descripcion debe ser texto")
        self._descripcion = " ".join(valor.split())[:300]

    @property
    def archivado(self) -> bool:
        """Si el proyecto está archivado."""
        return self._archivado

    @archivado.setter
    def archivado(self, valor: bool) -> None:
        self._archivado = validar_booleano(valor, "archivado")

    @property
    def eliminado_en(self) -> datetime | None:
        """Cuándo pasó a la papelera, o ``None`` si está vivo."""
        return self._eliminado_en

    @eliminado_en.setter
    def eliminado_en(self, valor: datetime | None) -> None:
        self._eliminado_en = None if valor is None else validar_fecha_hora(valor, "eliminado_en")

    def __eq__(self, otro: object) -> bool:
        return isinstance(otro, Proyecto) and self._id == otro._id

    def __hash__(self) -> int:
        return hash(self._id)

    def __repr__(self) -> str:
        return f"Proyecto(id={self._id!r}, nombre={self._nombre!r})"


class Fuente:
    """Datos traídos tal cual: origen, identidad, huella y columnas.

    El origen puede ser un archivo subido, una tabla de base de datos, una
    API web, la dirección web de un archivo, una hoja de Google Sheets
    o una foto congelada de una salida (inmutable).
    La identidad es la clave de duplicados de ese origen (misma conexión y
    tabla, misma dirección, misma hoja y pestaña) y el detalle guarda solo
    datos no secretos de la conexión: nunca contraseñas ni claves.
    """

    def __init__(
        self,
        id: str,
        proyecto_id: str,
        nombre: str,
        tipo_archivo: str,
        huella_sha256: str,
        columnas: tuple[Columna, ...],
        creado_en: datetime,
        origen: str = "archivo",
        identidad: str = "",
        detalle: dict | None = None,
    ) -> None:
        """Crea la fuente.

        Args:
            id: identificador único.
            proyecto_id: proyecto al que pertenece.
            nombre: nombre del archivo.
            tipo_archivo: extensión del archivo subido (ver ``TIPOS_ARCHIVO``).
            huella_sha256: huella del contenido, para detectar duplicados.
            columnas: columnas con su tipo detectado (solo avisa).
            creado_en: marca de tiempo UTC con zona horaria.
            origen: ``archivo``, ``base_datos``, ``api``, ``url``,
                ``sheets`` o ``foto``.
            identidad: clave de duplicados del origen; vacía en archivos,
                que se comparan por nombre y huella.
            detalle: datos no secretos de la conexión (tipo de base de
                datos, servidor, tabla, dirección, hoja y pestaña).

        Raises:
            TypeError: si algún valor no es del tipo esperado.
            ValueError: si el tipo de archivo no se admite o falta un texto.
        """
        self.id = id
        self.proyecto_id = proyecto_id
        self.nombre = nombre
        self.tipo_archivo = tipo_archivo
        self.huella_sha256 = huella_sha256
        self.columnas = columnas
        self.creado_en = creado_en
        self.origen = origen
        self.identidad = identidad
        self.detalle = detalle if detalle is not None else {}

    @property
    def id(self) -> str:
        """Identificador único."""
        return self._id

    @id.setter
    def id(self, valor: str) -> None:
        self._id = validar_texto(valor, "id")

    @property
    def proyecto_id(self) -> str:
        """Proyecto al que pertenece."""
        return self._proyecto_id

    @proyecto_id.setter
    def proyecto_id(self, valor: str) -> None:
        self._proyecto_id = validar_texto(valor, "proyecto_id")

    @property
    def nombre(self) -> str:
        """Nombre del archivo."""
        return self._nombre

    @nombre.setter
    def nombre(self, valor: str) -> None:
        self._nombre = validar_texto(valor, "nombre de la fuente")

    @property
    def tipo_archivo(self) -> str:
        """Tipo de archivo: extensión admitida (ver ``TIPOS_ARCHIVO``)."""
        return self._tipo_archivo

    @tipo_archivo.setter
    def tipo_archivo(self, valor: str) -> None:
        self._tipo_archivo = validar_en_opciones(
            valor, "tipo de archivo", (*TIPOS_ARCHIVO, *TIPOS_FUENTE[1:])
        )

    @property
    def huella_sha256(self) -> str:
        """Huella del contenido."""
        return self._huella_sha256

    @huella_sha256.setter
    def huella_sha256(self, valor: str) -> None:
        self._huella_sha256 = validar_texto(valor, "huella_sha256")

    @property
    def columnas(self) -> tuple[Columna, ...]:
        """Columnas con su tipo detectado."""
        return self._columnas

    @columnas.setter
    def columnas(self, valor: tuple[Columna, ...]) -> None:
        self._columnas = validar_tupla(valor, "columnas", tipo_elemento=Columna)

    @property
    def creado_en(self) -> datetime:
        """Cuándo se trajo (UTC)."""
        return self._creado_en

    @creado_en.setter
    def creado_en(self, valor: datetime) -> None:
        self._creado_en = validar_fecha_hora(valor, "creado_en")

    @property
    def descripcion(self) -> str:
        """Descripción breve opcional."""
        return self._descripcion

    @descripcion.setter
    def descripcion(self, valor: str) -> None:
        if not isinstance(valor, str):
            raise TypeError("descripcion debe ser texto")
        self._descripcion = " ".join(valor.split())[:300]

    @property
    def archivado(self) -> bool:
        """Si el proyecto está archivado."""
        return self._archivado

    @archivado.setter
    def archivado(self, valor: bool) -> None:
        self._archivado = validar_booleano(valor, "archivado")

    @property
    def eliminado_en(self) -> datetime | None:
        """Cuándo pasó a la papelera, o ``None`` si está vivo."""
        return self._eliminado_en

    @eliminado_en.setter
    def eliminado_en(self, valor: datetime | None) -> None:
        self._eliminado_en = None if valor is None else validar_fecha_hora(valor, "eliminado_en")

    @property
    def origen(self) -> str:
        """Origen: archivo, base_datos, api, url, sheets o foto."""
        return self._origen

    @origen.setter
    def origen(self, valor: str) -> None:
        self._origen = validar_en_opciones(valor, "origen de la fuente", TIPOS_FUENTE)

    @property
    def identidad(self) -> str:
        """Clave de duplicados del origen (sin secretos)."""
        return self._identidad

    @identidad.setter
    def identidad(self, valor: str) -> None:
        if not isinstance(valor, str):
            raise TypeError(f"identidad: se esperaba un texto, recibido {type(valor).__name__}")
        self._identidad = valor

    @property
    def detalle(self) -> dict:
        """Datos no secretos de la conexión, como copia."""
        return dict(self._detalle)

    @detalle.setter
    def detalle(self, valor: dict) -> None:
        self._detalle = dict(validar_diccionario(valor, "detalle de la fuente"))

    def __eq__(self, otro: object) -> bool:
        return isinstance(otro, Fuente) and self._id == otro._id

    def __hash__(self) -> int:
        return hash(self._id)

    def __repr__(self) -> str:
        return f"Fuente(id={self._id!r}, nombre={self._nombre!r})"


class Carga:
    """Una carga de una fuente: el archivo original, con su historial."""

    def __init__(
        self,
        id: str,
        fuente_id: str,
        fecha: datetime,
        num_filas: int,
        aviso_total: int,
    ) -> None:
        """Crea la carga.

        Args:
            id: identificador único.
            fuente_id: fuente cargada.
            fecha: cuándo se cargó (UTC).
            num_filas: filas cargadas tal cual.
            aviso_total: valores que no encajan con el tipo detectado.

        Raises:
            TypeError: si algún valor no es del tipo esperado.
            ValueError: si un conteo es negativo o la fecha no lleva zona.
        """
        self.id = id
        self.fuente_id = fuente_id
        self.fecha = fecha
        self.num_filas = num_filas
        self.aviso_total = aviso_total

    @property
    def id(self) -> str:
        """Identificador único."""
        return self._id

    @id.setter
    def id(self, valor: str) -> None:
        self._id = validar_texto(valor, "id")

    @property
    def fuente_id(self) -> str:
        """Fuente cargada."""
        return self._fuente_id

    @fuente_id.setter
    def fuente_id(self, valor: str) -> None:
        self._fuente_id = validar_texto(valor, "fuente_id")

    @property
    def fecha(self) -> datetime:
        """Cuándo se cargó (UTC)."""
        return self._fecha

    @fecha.setter
    def fecha(self, valor: datetime) -> None:
        self._fecha = validar_fecha_hora(valor, "fecha")

    @property
    def num_filas(self) -> int:
        """Filas cargadas tal cual."""
        return self._num_filas

    @num_filas.setter
    def num_filas(self, valor: int) -> None:
        self._num_filas = validar_entero(valor, "num_filas", minimo=0)

    @property
    def aviso_total(self) -> int:
        """Valores que no encajan con el tipo detectado."""
        return self._aviso_total

    @aviso_total.setter
    def aviso_total(self, valor: int) -> None:
        self._aviso_total = validar_entero(valor, "aviso_total", minimo=0)

    def __eq__(self, otro: object) -> bool:
        return isinstance(otro, Carga) and self._id == otro._id

    def __hash__(self) -> int:
        return hash(self._id)

    def __repr__(self) -> str:
        return f"Carga(id={self._id!r}, fuente_id={self._fuente_id!r})"


class Nodo:
    """Nodo del lienzo: fuente, acción o salida, con su posición."""

    def __init__(
        self,
        id: str,
        proyecto_id: str,
        tipo: str,
        accion: str | None,
        fuente_id: str | None,
        nombre: str,
        parametros: dict,
        x: float,
        y: float,
        padre_id: str | None = None,
        nombre_propio: bool | None = None,
    ) -> None:
        """Crea el nodo.

        Args:
            id: identificador único.
            proyecto_id: proyecto al que pertenece.
            tipo: ``fuente``, ``accion``, ``salida`` o ``repetir``.
            padre_id: caja «Repetir por cada…» que lo contiene, si vive
                dentro de una; None en el lienzo principal.
            accion: id de la acción del catálogo si es de acción; si no, None.
            fuente_id: fuente que representa si es de fuente; si no, None.
            nombre: nombre visible, no vacío.
            parametros: parámetros de la acción (se guarda una copia).
            x: posición horizontal en el lienzo.
            y: posición vertical en el lienzo.
            nombre_propio: ``True`` si la persona puso el nombre (en una
                salida se respeta tal cual); ``False`` si es el «Salida N»
                por defecto y la salida se presenta con el nombre de su
                origen. ``None`` (datos antiguos) se deduce del nombre:
                «Salida N» es por defecto y cualquier otro, propio.

        Raises:
            TypeError: si algún valor no es del tipo esperado.
            ValueError: si el tipo no existe o falta un texto obligatorio.
        """
        self.id = id
        self.proyecto_id = proyecto_id
        self.tipo = tipo
        self.accion = accion
        self.fuente_id = fuente_id
        self.nombre = nombre
        self.parametros = parametros
        self.x = x
        self.y = y
        self.padre_id = padre_id
        self.nombre_propio = (
            not es_nombre_salida_por_defecto(nombre) if nombre_propio is None else nombre_propio
        )

    @property
    def id(self) -> str:
        """Identificador único."""
        return self._id

    @id.setter
    def id(self, valor: str) -> None:
        self._id = validar_texto(valor, "id")

    @property
    def proyecto_id(self) -> str:
        """Proyecto al que pertenece."""
        return self._proyecto_id

    @proyecto_id.setter
    def proyecto_id(self, valor: str) -> None:
        self._proyecto_id = validar_texto(valor, "proyecto_id")

    @property
    def tipo(self) -> str:
        """Tipo de nodo: fuente, accion o salida."""
        return self._tipo

    @tipo.setter
    def tipo(self, valor: str) -> None:
        self._tipo = validar_en_opciones(valor, "tipo de nodo", TIPOS_NODO)

    @property
    def accion(self) -> str | None:
        """Acción del catálogo, si es nodo de acción."""
        return self._accion

    @accion.setter
    def accion(self, valor: str | None) -> None:
        self._accion = validar_texto_opcional(valor, "accion")

    @property
    def fuente_id(self) -> str | None:
        """Fuente que representa, si es nodo de fuente."""
        return self._fuente_id

    @fuente_id.setter
    def fuente_id(self, valor: str | None) -> None:
        self._fuente_id = validar_texto_opcional(valor, "fuente_id")

    @property
    def nombre(self) -> str:
        """Nombre visible."""
        return self._nombre

    @nombre.setter
    def nombre(self, valor: str) -> None:
        self._nombre = validar_texto(valor, "nombre del nodo")

    @property
    def parametros(self) -> dict:
        """Parámetros de la acción (copia: mutarla no afecta al nodo)."""
        return dict(self._parametros)

    @parametros.setter
    def parametros(self, valor: dict) -> None:
        self._parametros = validar_diccionario(valor, "parametros")

    @property
    def x(self) -> float:
        """Posición horizontal en el lienzo."""
        return self._x

    @x.setter
    def x(self, valor: float) -> None:
        self._x = validar_decimal(valor, "x")

    @property
    def y(self) -> float:
        """Posición vertical en el lienzo."""
        return self._y

    @y.setter
    def y(self, valor: float) -> None:
        self._y = validar_decimal(valor, "y")

    @property
    def padre_id(self) -> str | None:
        """Caja que lo contiene, si vive dentro de una repetición."""
        return self._padre_id

    @padre_id.setter
    def padre_id(self, valor: str | None) -> None:
        self._padre_id = validar_texto_opcional(valor, "padre_id")

    @property
    def nombre_propio(self) -> bool:
        """Si la persona puso el nombre o es el de por defecto."""
        return self._nombre_propio

    @nombre_propio.setter
    def nombre_propio(self, valor: bool) -> None:
        self._nombre_propio = validar_booleano(valor, "nombre_propio")

    def __eq__(self, otro: object) -> bool:
        return isinstance(otro, Nodo) and self._id == otro._id

    def __hash__(self) -> int:
        return hash(self._id)

    def __repr__(self) -> str:
        return f"Nodo(id={self._id!r}, tipo={self._tipo!r}, nombre={self._nombre!r})"


class Conexion:
    """Conexión entre nodos: qué salida del origen entra por qué puerto."""

    def __init__(
        self,
        id: str,
        proyecto_id: str,
        origen_id: str,
        destino_id: str,
        salida: str,
        puerto: int,
        modo: str = "copiar",
    ) -> None:
        """Crea la conexión.

        Args:
            id: identificador único.
            proyecto_id: proyecto al que pertenece.
            origen_id: nodo del que sale.
            destino_id: nodo al que llega.
            salida: ``correcta`` (filas buenas) o ``error`` (filas con errores).
            puerto: entrada del destino: 0 principal, 1 secundaria y siguientes
                al apilar varias tablas (hasta 11).
            modo: ``copiar`` manda todas las filas a cada destino;
                ``repartir`` da cada fila a un solo destino, por turnos.

        Raises:
            TypeError: si algún valor no es del tipo esperado.
            ValueError: si la salida no existe o el puerto sale de 0 a 11.
        """
        self.id = id
        self.proyecto_id = proyecto_id
        self.origen_id = origen_id
        self.destino_id = destino_id
        self.salida = salida
        self.puerto = puerto
        self.modo = modo

    @property
    def id(self) -> str:
        """Identificador único."""
        return self._id

    @id.setter
    def id(self, valor: str) -> None:
        self._id = validar_texto(valor, "id")

    @property
    def proyecto_id(self) -> str:
        """Proyecto al que pertenece."""
        return self._proyecto_id

    @proyecto_id.setter
    def proyecto_id(self, valor: str) -> None:
        self._proyecto_id = validar_texto(valor, "proyecto_id")

    @property
    def origen_id(self) -> str:
        """Nodo del que sale."""
        return self._origen_id

    @origen_id.setter
    def origen_id(self, valor: str) -> None:
        self._origen_id = validar_texto(valor, "origen_id")

    @property
    def destino_id(self) -> str:
        """Nodo al que llega."""
        return self._destino_id

    @destino_id.setter
    def destino_id(self, valor: str) -> None:
        self._destino_id = validar_texto(valor, "destino_id")

    @property
    def salida(self) -> str:
        """Salida conectada: correcta o error."""
        return self._salida

    @salida.setter
    def salida(self, valor: str) -> None:
        self._salida = validar_en_opciones(valor, "salida de la conexión", SALIDAS_CONEXION)

    @property
    def modo(self) -> str:
        """Copiar a cada destino o repartir por turnos."""
        return self._modo

    @modo.setter
    def modo(self, valor: str) -> None:
        self._modo = validar_en_opciones(
            valor, "modo de la conexión", MODOS_CONEXION)

    @property
    def puerto(self) -> int:
        """Entrada del destino: 0 principal, 1 secundaria, hasta 11 apilando."""
        return self._puerto

    @puerto.setter
    def puerto(self, valor: int) -> None:
        self._puerto = validar_entero(valor, "puerto", minimo=0, maximo=11)

    def __eq__(self, otro: object) -> bool:
        return isinstance(otro, Conexion) and self._id == otro._id

    def __hash__(self) -> int:
        return hash(self._id)

    def __repr__(self) -> str:
        return (
            f"Conexion(id={self._id!r}, origen_id={self._origen_id!r}, "
            f"destino_id={self._destino_id!r}, salida={self._salida!r})"
        )


class Salida:
    """Salida guardada: nombre y esquema resultante de un nodo salida.

    La salida lleva solo filas buenas: las que traen algún valor que no
    encaja en el tipo de su columna no pasan, sin opción de incluirlas.
    """

    def __init__(
        self,
        id: str,
        proyecto_id: str,
        nodo_id: str,
        nombre: str,
        esquema: tuple[Columna, ...],
        nombre_propio: bool | None = None,
        decimal_csv: str = "coma",
    ) -> None:
        """Crea la salida.

        Args:
            id: identificador único.
            proyecto_id: proyecto al que pertenece.
            nodo_id: nodo salida del que nace.
            nombre: nombre guardado del nodo salida, no vacío.
            esquema: columnas resultantes (puede estar vacío hasta ejecutar).
            nombre_propio: ``True`` si la persona renombró la salida y ese
                nombre manda en todas partes; ``False`` si sigue el
                «Salida N» por defecto y se presenta con el nombre de su
                origen. ``None`` (datos antiguos) se deduce del nombre.
            decimal_csv: decimal recordado para exportar esta salida
                a CSV, «coma» (como siempre) o «punto».

        Raises:
            TypeError: si algún valor no es del tipo esperado.
            ValueError: si falta un texto obligatorio.
        """
        self.id = id
        self.proyecto_id = proyecto_id
        self.nodo_id = nodo_id
        self.nombre = nombre
        self.esquema = esquema
        self.nombre_propio = (
            not es_nombre_salida_por_defecto(nombre) if nombre_propio is None else nombre_propio
        )
        self.decimal_csv = decimal_csv

    @property
    def id(self) -> str:
        """Identificador único."""
        return self._id

    @id.setter
    def id(self, valor: str) -> None:
        self._id = validar_texto(valor, "id")

    @property
    def proyecto_id(self) -> str:
        """Proyecto al que pertenece."""
        return self._proyecto_id

    @proyecto_id.setter
    def proyecto_id(self, valor: str) -> None:
        self._proyecto_id = validar_texto(valor, "proyecto_id")

    @property
    def nodo_id(self) -> str:
        """Nodo salida del que nace."""
        return self._nodo_id

    @nodo_id.setter
    def nodo_id(self, valor: str) -> None:
        self._nodo_id = validar_texto(valor, "nodo_id")

    @property
    def nombre(self) -> str:
        """Nombre visible."""
        return self._nombre

    @nombre.setter
    def nombre(self, valor: str) -> None:
        self._nombre = validar_texto(valor, "nombre de la salida")

    @property
    def esquema(self) -> tuple[Columna, ...]:
        """Columnas resultantes."""
        return self._esquema

    @esquema.setter
    def esquema(self, valor: tuple[Columna, ...]) -> None:
        self._esquema = validar_tupla(valor, "esquema", tipo_elemento=Columna)

    @property
    def nombre_propio(self) -> bool:
        """Si la persona puso el nombre o es el de por defecto."""
        return self._nombre_propio

    @nombre_propio.setter
    def nombre_propio(self, valor: bool) -> None:
        self._nombre_propio = validar_booleano(valor, "nombre_propio")

    @property
    def decimal_csv(self) -> str:
        """Decimal recordado del CSV de esta salida: coma o punto."""
        return self._decimal_csv

    @decimal_csv.setter
    def decimal_csv(self, valor: str) -> None:
        self._decimal_csv = validar_en_opciones(
            valor, "decimal del CSV", DECIMALES_CSV)

    def __eq__(self, otro: object) -> bool:
        return isinstance(otro, Salida) and self._id == otro._id

    def __hash__(self) -> int:
        return hash(self._id)

    def __repr__(self) -> str:
        return f"Salida(id={self._id!r}, nombre={self._nombre!r})"



