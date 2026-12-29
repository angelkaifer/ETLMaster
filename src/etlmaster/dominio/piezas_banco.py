"""Entidades del dominio: pieza y cable del banco de cálculo.

Dominio puro: sin FastAPI, SQLAlchemy ni formatos de archivo. Las
propiedades validan con ``validaciones.py`` y el constructor asigna
``self.x = x``.
"""

from dataclasses import dataclass
from datetime import datetime

from .constantes import (
    MODOS_CONEXION,
    SALIDAS_CABLE_BANCO,
    TIPOS_PIEZA_BANCO,
    TIPOS_PUERTO_BANCO,
)
from .validaciones import (
    validar_decimal,
    validar_diccionario,
    validar_en_opciones,
    validar_fecha_hora,
    validar_texto,
)


class PiezaBanco:
    """Pieza del banco de construcción de resultados.

    Grafo de análisis propio: una pieza no es un nodo ETL y puede
    producir una tabla, una cifra, un gráfico o un texto según su tipo.
    Los parámetros son datos validados por el catálogo de ``banco.py``;
    aquí solo se guarda una copia, nunca el diccionario recibido.
    """

    def __init__(
        self,
        id: str,
        proyecto_id: str,
        tipo: str,
        nombre: str,
        parametros: dict | None = None,
        x: float = 40.0,
        y: float = 40.0,
    ) -> None:
        """Crea la pieza.

        Args:
            id: identificador único dentro del proyecto.
            proyecto_id: proyecto dueño.
            tipo: tipo cerrado del catálogo de piezas.
            nombre: nombre visible en llano.
            parametros: configuración de la pieza (se guarda una copia).
            x: posición horizontal en el lienzo del banco.
            y: posición vertical en el lienzo del banco.

        Raises:
            TypeError: si algún valor no es del tipo esperado.
            ValueError: si el tipo no existe o falta un texto.
        """
        self.id = id
        self.proyecto_id = proyecto_id
        self.tipo = tipo
        self.nombre = nombre
        self.parametros = parametros if parametros is not None else {}
        self.x = x
        self.y = y

    @property
    def id(self) -> str:
        """Identificador único."""
        return self._id

    @id.setter
    def id(self, valor: str) -> None:
        self._id = validar_texto(valor, "id")

    @property
    def proyecto_id(self) -> str:
        """Proyecto dueño."""
        return self._proyecto_id

    @proyecto_id.setter
    def proyecto_id(self, valor: str) -> None:
        self._proyecto_id = validar_texto(valor, "proyecto_id")

    @property
    def tipo(self) -> str:
        """Tipo cerrado de pieza."""
        return self._tipo

    @tipo.setter
    def tipo(self, valor: str) -> None:
        self._tipo = validar_en_opciones(valor, "tipo de pieza", TIPOS_PIEZA_BANCO)

    @property
    def nombre(self) -> str:
        """Nombre visible."""
        return self._nombre

    @nombre.setter
    def nombre(self, valor: str) -> None:
        self._nombre = validar_texto(valor, "nombre de la pieza", maximo=200)

    @property
    def parametros(self) -> dict:
        """Parámetros de la pieza (copia: mutarla no afecta)."""
        return dict(self._parametros)

    @parametros.setter
    def parametros(self, valor: dict) -> None:
        self._parametros = validar_diccionario(valor, "parametros de la pieza")

    @property
    def x(self) -> float:
        """Posición horizontal."""
        return self._x

    @x.setter
    def x(self, valor: float) -> None:
        self._x = validar_decimal(valor, "x")

    @property
    def y(self) -> float:
        """Posición vertical."""
        return self._y

    @y.setter
    def y(self, valor: float) -> None:
        self._y = validar_decimal(valor, "y")

    def __eq__(self, otro: object) -> bool:
        return isinstance(otro, PiezaBanco) and self._id == otro._id

    def __hash__(self) -> int:
        return hash(self._id)

    def __repr__(self) -> str:
        return f"PiezaBanco(id={self._id!r}, tipo={self._tipo!r}, nombre={self._nombre!r})"


class CableBanco:
    """Cable entre dos piezas del banco, con puertos tipados.

    El puerto de origen y el de destino dicen qué viaja por el cable
    (tabla, cifra, gráfico o texto); conectar tipos que no encajan se
    rechaza al guardar el grafo, en llano. Un cable de tabla lleva
    además qué salida de la pieza origen conecta (correcta o
    incorrecta) y si a dos destinos duplica o reparte, como en
    Trabajo; los cables guardados de antes son correcta y copiar.
    """

    def __init__(
        self,
        id: str,
        proyecto_id: str,
        origen_id: str,
        destino_id: str,
        puerto_origen: str = "tabla",
        puerto_destino: str = "tabla",
        salida: str = "correcta",
        modo: str = "copiar",
    ) -> None:
        """Crea el cable.

        Args:
            id: identificador único.
            proyecto_id: proyecto dueño.
            origen_id: pieza de la que sale el cable.
            destino_id: pieza a la que llega.
            puerto_origen: tipo de dato que sale (tabla/cifra/gráfico/texto).
            puerto_destino: tipo de dato que la pieza destino espera.
            salida: ``correcta`` (las filas que pasan) o ``error``
                (las que la pieza dejó fuera, con su motivo); solo
                tiene sentido en cables de tabla.
            modo: ``copiar`` manda todas las filas a cada destino;
                ``repartir`` da cada fila a un solo destino, por turnos.

        Raises:
            TypeError: si algún valor no es del tipo esperado.
            ValueError: si un puerto, la salida o el modo no existen,
                o el cable se conecta consigo.
        """
        self.id = id
        self.proyecto_id = proyecto_id
        self.origen_id = origen_id
        self.destino_id = destino_id
        self.puerto_origen = puerto_origen
        self.puerto_destino = puerto_destino
        self.salida = salida
        self.modo = modo
        if self._origen_id == self._destino_id:
            raise ValueError("Una pieza no se puede conectar consigo misma.")

    @property
    def id(self) -> str:
        """Identificador único."""
        return self._id

    @id.setter
    def id(self, valor: str) -> None:
        self._id = validar_texto(valor, "id")

    @property
    def proyecto_id(self) -> str:
        """Proyecto dueño."""
        return self._proyecto_id

    @proyecto_id.setter
    def proyecto_id(self, valor: str) -> None:
        self._proyecto_id = validar_texto(valor, "proyecto_id")

    @property
    def origen_id(self) -> str:
        """Pieza de origen."""
        return self._origen_id

    @origen_id.setter
    def origen_id(self, valor: str) -> None:
        self._origen_id = validar_texto(valor, "origen_id")

    @property
    def destino_id(self) -> str:
        """Pieza de destino."""
        return self._destino_id

    @destino_id.setter
    def destino_id(self, valor: str) -> None:
        self._destino_id = validar_texto(valor, "destino_id")

    @property
    def puerto_origen(self) -> str:
        """Tipo de dato que sale de la pieza origen."""
        return self._puerto_origen

    @puerto_origen.setter
    def puerto_origen(self, valor: str) -> None:
        self._puerto_origen = validar_en_opciones(valor, "puerto de origen", TIPOS_PUERTO_BANCO)

    @property
    def puerto_destino(self) -> str:
        """Tipo de dato que espera la pieza destino."""
        return self._puerto_destino

    @puerto_destino.setter
    def puerto_destino(self, valor: str) -> None:
        self._puerto_destino = validar_en_opciones(valor, "puerto de destino", TIPOS_PUERTO_BANCO)

    @property
    def salida(self) -> str:
        """Salida conectada: correcta o incorrecta (error)."""
        return self._salida

    @salida.setter
    def salida(self, valor: str) -> None:
        self._salida = validar_en_opciones(valor, "salida del cable", SALIDAS_CABLE_BANCO)

    @property
    def modo(self) -> str:
        """Copiar a cada destino o repartir por turnos."""
        return self._modo

    @modo.setter
    def modo(self, valor: str) -> None:
        self._modo = validar_en_opciones(valor, "modo del cable", MODOS_CONEXION)

    def __eq__(self, otro: object) -> bool:
        return isinstance(otro, CableBanco) and self._id == otro._id

    def __hash__(self) -> int:
        return hash(self._id)

    def __repr__(self) -> str:
        return (
            f"CableBanco(id={self._id!r}, origen_id={self._origen_id!r}, "
            f"destino_id={self._destino_id!r})"
        )


@dataclass(frozen=True)
class ResultadoPiezaBanco:
    """Último resultado guardado de una pieza del banco.

    La huella encadena tipo y versión de plantilla, parámetros y
    huellas de entrada (incluida la del resultado guardado de la salida
    de origen): si la huella actual coincide, el resultado está al día;
    si no, la pieza está desactualizada y lo guardado nunca se presenta
    como actual.

    Args:
        id: identificador único.
        proyecto_id: proyecto dueño.
        pieza_id: pieza que lo produjo.
        huella: huella encadenada de vigencia.
        estado: ``al_dia`` o ``error`` al guardar.
        datos: resultado serializable (tabla, cifra, gráfico o texto,
            avisos y conteos reconciliados).
        creado_en: cuándo se calculó (UTC consciente de zona).
    """

    id: str
    proyecto_id: str
    pieza_id: str
    huella: str
    estado: str
    datos: dict
    creado_en: datetime

    def __post_init__(self) -> None:
        """Valida el resultado y copia sus datos.

        Raises:
            TypeError: si algún valor no es del tipo esperado.
            ValueError: si el estado no es al_dia/error o falta un texto.
        """
        for campo in ("id", "proyecto_id", "pieza_id", "huella"):
            object.__setattr__(self, campo, validar_texto(getattr(self, campo), campo))
        object.__setattr__(
            self,
            "estado",
            validar_en_opciones(self.estado, "estado del resultado", ("al_dia", "error")),
        )
        object.__setattr__(self, "datos", validar_diccionario(self.datos, "datos del resultado"))
        object.__setattr__(self, "creado_en", validar_fecha_hora(self.creado_en, "creado_en"))


@dataclass(frozen=True)
class ComponenteBanco:
    """Trozo del banco guardado con nombre para reutilizarlo.

    Guarda piezas y cables como datos; si una pieza lleva código R
    tocado por la persona, viaja marcado como tal y solo se ejecuta
    cuando ella pulsa ejecutar, nunca al abrir o insertar:
    al insertarlo en la paleta se copian con ids nuevos y las salidas
    referenciadas se remapean si siguen existiendo en el proyecto.

    Args:
        id: identificador único.
        proyecto_id: proyecto dueño.
        nombre: nombre visible («mi análisis mensual»).
        definicion: dict con ``piezas`` y ``cables`` declarativos.
        creado_en: cuándo se guardó (UTC consciente de zona).
    """

    id: str
    proyecto_id: str
    nombre: str
    definicion: dict
    creado_en: datetime

    def __post_init__(self) -> None:
        """Valida el componente y copia su definición.

        Raises:
            TypeError: si algún valor no es del tipo esperado.
            ValueError: si falta un texto obligatorio.
        """
        for campo in ("id", "proyecto_id"):
            object.__setattr__(self, campo, validar_texto(getattr(self, campo), campo))
        object.__setattr__(
            self, "nombre", validar_texto(self.nombre, "nombre del componente", maximo=200)
        )
        object.__setattr__(
            self, "definicion", validar_diccionario(self.definicion, "definición del componente")
        )
        object.__setattr__(self, "creado_en", validar_fecha_hora(self.creado_en, "creado_en"))


