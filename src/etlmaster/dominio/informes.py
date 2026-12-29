"""Entidades del dominio: informe, copia y ejecución.

Dominio puro: sin FastAPI, SQLAlchemy ni formatos de archivo. Las
propiedades validan con ``validaciones.py`` y el constructor asigna
``self.x = x``.
"""

from dataclasses import dataclass, field
from datetime import datetime

from .constantes import (
    ESTADOS_EJECUCION,
    ESTADOS_RESULTADO_PASO,
    FORMATOS_COPIA,
    MEDIDAS_INFORME,
    TIPOS_INFORME,
)
from .tipos import Columna
from .validaciones import (
    validar_booleano,
    validar_diccionario,
    validar_en_opciones,
    validar_entero,
    validar_fecha_hora,
    validar_texto,
    validar_texto_opcional,
    validar_tupla,
)


class Informe:
    """Elemento del dashboard: sobre una salida o sobre una pieza del banco.

    Cuatro tipos conviven en el dashboard y todos son dinámicos en la
    aplicación y se congelan al exportar una copia:

    ``informe``: agrupa por uno o más campos de una salida y calcula
      una medida (contar, sumar, media, porcentaje de otra columna o
      del total…).
    ``estadistica``: resumen estadístico en Python de una columna
      numérica de una salida (media, mediana, desviación, cuartiles,
      atípicos).
    ``r``: análisis con R en tiempo de ejecución sobre una salida
      (mediana por grupo y atípicos). Es un elemento añadido, nunca
      imprescindible: el dashboard funciona perfecto sin R.
    ``pieza``: tarjeta enviada desde el banco de
      construcción, vinculada a su pieza de análisis. Solo llega al
      dashboard lo que la persona envía, una tarjeta por pieza.

    Exactamente una fuente: ``salida_id`` en los tres primeros tipos y
    ``pieza_id`` en ``pieza``, nunca ambas ni ninguna. Si la pieza se
    borra del banco, la tarjeta conserva su ``pieza_id`` y queda
    marcada sin origen con el nombre guardado en parámetros: nada
    desaparece en silencio.
    """

    def __init__(
        self,
        id: str,
        proyecto_id: str,
        salida_id: str | None,
        nombre: str,
        agrupar: tuple[str, ...],
        medida: str,
        campo_medida: str | None,
        creado_en: datetime,
        tipo: str = "informe",
        parametros: dict | None = None,
        pieza_id: str | None = None,
    ) -> None:
        """Crea el elemento del dashboard.

        Args:
            id: identificador único.
            proyecto_id: proyecto al que pertenece.
            salida_id: salida que resume; ``None`` en una tarjeta de
                pieza del banco.
            pieza_id: pieza del banco que alimenta la tarjeta; solo en
                el tipo ``pieza``.
            nombre: nombre visible, no vacío.
            agrupar: campos de agrupación; uno o más en ``informe``, el
                campo de grupo en ``r`` y ninguno en ``estadistica``.
            medida: una de las medidas en ``informe``; ``resumen``
                en ``estadistica`` y ``analisis_r`` en ``r``.
            campo_medida: campo medido; obligatorio salvo al contar filas,
                donde debe venir vacío.
            creado_en: marca de tiempo UTC con zona horaria.
            tipo: ``informe``, ``estadistica``, ``r`` o ``pieza``.
            parametros: parámetros extra del elemento (se guarda una
                copia); en «porcentaje» lleva ``campo_base``, la
                columna denominador.

        Raises:
            TypeError: si algún valor no es del tipo esperado.
            ValueError: si el tipo no existe, la agrupación no encaja con
                el tipo, la medida no existe o el campo de medida no
                encaja con la medida.
        """
        self.id = id
        self.proyecto_id = proyecto_id
        self.salida_id = salida_id
        self.pieza_id = pieza_id
        self.nombre = nombre
        self.tipo = tipo
        self.agrupar = agrupar
        self.medida = medida
        self.campo_medida = campo_medida
        self.creado_en = creado_en
        self.parametros = parametros if parametros is not None else {}
        # Exactamente una fuente: salida o pieza, según el tipo.
        if bool(self._salida_id) == bool(self._pieza_id):
            raise ValueError(
                "Un elemento del dashboard tiene exactamente una fuente: "
                "una salida o una pieza del banco de construcción."
            )
        if self._tipo == "pieza" and not self._pieza_id:
            raise ValueError("Una tarjeta del banco necesita la pieza de la que viene.")
        if self._tipo != "pieza" and self._pieza_id:
            raise ValueError(
                "Solo una tarjeta del banco viene de una pieza; el resto viene de una salida."
            )
        if self._tipo == "informe":
            if self._medida != "contar" and self._campo_medida is None:
                raise ValueError("Elige el campo que quieres medir en el informe.")
            if self._medida == "contar" and self._campo_medida is not None:
                raise ValueError("Si la medida es «contar», no hace falta campo de medida.")
        elif self._tipo == "pieza":
            if self._campo_medida is not None:
                raise ValueError(
                    "Una tarjeta del banco no mide un campo: enseña el "
                    "resultado de su pieza tal cual se construyó."
                )
        elif self._campo_medida is None:
            raise ValueError("Elige la columna numérica que quieres resumir.")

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
    def salida_id(self) -> str | None:
        """Salida que resume; ``None`` en una tarjeta de pieza."""
        return self._salida_id

    @salida_id.setter
    def salida_id(self, valor: str | None) -> None:
        self._salida_id = validar_texto_opcional(valor, "salida_id")

    @property
    def pieza_id(self) -> str | None:
        """Pieza del banco que alimenta la tarjeta, si es de pieza."""
        return self._pieza_id

    @pieza_id.setter
    def pieza_id(self, valor: str | None) -> None:
        self._pieza_id = validar_texto_opcional(valor, "pieza_id")

    @property
    def nombre(self) -> str:
        """Nombre visible."""
        return self._nombre

    @nombre.setter
    def nombre(self, valor: str) -> None:
        self._nombre = validar_texto(valor, "nombre del informe")

    @property
    def tipo(self) -> str:
        """Tipo de elemento: informe, estadistica, r o pieza."""
        return self._tipo

    @tipo.setter
    def tipo(self, valor: str) -> None:
        self._tipo = validar_en_opciones(valor, "tipo de informe", TIPOS_INFORME)

    @property
    def agrupar(self) -> tuple[str, ...]:
        """Campos por los que agrupa, según el tipo de elemento."""
        return self._agrupar

    @agrupar.setter
    def agrupar(self, valor: tuple[str, ...]) -> None:
        minimo = 0 if self._tipo in ("estadistica", "pieza") else 1
        campos = validar_tupla(valor, "agrupar", tipo_elemento=str, minimo=minimo)
        limpios = tuple(validar_texto(campo, "campo de agrupación") for campo in campos)
        if len(set(limpios)) != len(limpios):
            raise ValueError("Los campos de agrupación no se pueden repetir.")
        if self._tipo == "estadistica" and limpios:
            raise ValueError("El resumen estadístico no agrupa: resume la columna entera.")
        if self._tipo == "pieza" and limpios:
            raise ValueError(
                "Una tarjeta del banco no agrupa: la agrupación, si la hay, ya la hizo su pieza."
            )
        if self._tipo == "r" and len(limpios) != 1:
            raise ValueError("El análisis con R agrupa por un solo campo.")
        self._agrupar = limpios

    @property
    def medida(self) -> str:
        """Medida del informe, o «resumen»/«analisis_r»/«pieza» según el tipo."""
        return self._medida

    @medida.setter
    def medida(self, valor: str) -> None:
        esperada = {"estadistica": "resumen", "r": "analisis_r", "pieza": "pieza"}.get(self._tipo)
        if esperada is not None:
            if valor != esperada:
                raise ValueError(f"La medida de un elemento «{self._tipo}» debe ser «{esperada}».")
            self._medida = valor
        else:
            self._medida = validar_en_opciones(valor, "medida", MEDIDAS_INFORME)

    @property
    def campo_medida(self) -> str | None:
        """Campo medido, salvo al contar filas."""
        return self._campo_medida

    @campo_medida.setter
    def campo_medida(self, valor: str | None) -> None:
        self._campo_medida = validar_texto_opcional(valor, "campo_medida")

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

    @property
    def parametros(self) -> dict:
        """Parámetros extra del elemento (copia: mutarla no afecta)."""
        return dict(self._parametros)

    @parametros.setter
    def parametros(self, valor: dict) -> None:
        self._parametros = validar_diccionario(valor, "parametros del informe")

    def __eq__(self, otro: object) -> bool:
        return isinstance(otro, Informe) and self._id == otro._id

    def __hash__(self) -> int:
        return hash(self._id)

    def __repr__(self) -> str:
        return f"Informe(id={self._id!r}, nombre={self._nombre!r})"


class CopiaInforme:
    """Copia congelada de un informe al exportarla, con fecha y destino."""

    def __init__(
        self,
        id: str,
        informe_id: str | None,
        fecha: datetime,
        destino: str,
        formato: str,
        proyecto_id: str | None = None,
        informe_nombre: str | None = None,
    ) -> None:
        """Crea la copia.

        Args:
            id: identificador único.
            informe_id: informe copiado; ``None`` si el informe ya se
                eliminó y la copia queda conservada como registro.
            fecha: cuándo se exportó (UTC).
            destino: dónde fue, en lenguaje llano («archivo CSV» o
                «base de datos SQLite · tabla «ventas»»).
            formato: uno de los seis formatos de archivo o
                ``base_datos``.
            proyecto_id: proyecto al que pertenece el registro, para
                conservarlo aunque el informe se elimine.
            informe_nombre: nombre del informe al exportar, para seguir
                sabiendo de qué era la copia tras eliminarlo.

        Raises:
            TypeError: si algún valor no es del tipo esperado.
            ValueError: si el formato no se admite o falta un texto.
        """
        self.id = id
        self.informe_id = informe_id
        self.fecha = fecha
        self.destino = destino
        self.formato = formato
        self.proyecto_id = proyecto_id
        self.informe_nombre = informe_nombre

    @property
    def id(self) -> str:
        """Identificador único."""
        return self._id

    @id.setter
    def id(self, valor: str) -> None:
        self._id = validar_texto(valor, "id")

    @property
    def informe_id(self) -> str | None:
        """Informe copiado, o None si ya se eliminó."""
        return self._informe_id

    @informe_id.setter
    def informe_id(self, valor: str | None) -> None:
        self._informe_id = validar_texto_opcional(valor, "informe_id")

    @property
    def proyecto_id(self) -> str | None:
        """Proyecto del registro conservado."""
        return self._proyecto_id

    @proyecto_id.setter
    def proyecto_id(self, valor: str | None) -> None:
        self._proyecto_id = validar_texto_opcional(valor, "proyecto_id")

    @property
    def informe_nombre(self) -> str | None:
        """Nombre del informe al exportar la copia."""
        return self._informe_nombre

    @informe_nombre.setter
    def informe_nombre(self, valor: str | None) -> None:
        self._informe_nombre = validar_texto_opcional(valor, "informe_nombre")

    @property
    def fecha(self) -> datetime:
        """Cuándo se exportó (UTC)."""
        return self._fecha

    @fecha.setter
    def fecha(self, valor: datetime) -> None:
        self._fecha = validar_fecha_hora(valor, "fecha")

    @property
    def destino(self) -> str:
        """Dónde fue la copia."""
        return self._destino

    @destino.setter
    def destino(self, valor: str) -> None:
        self._destino = validar_texto(valor, "destino")

    @property
    def formato(self) -> str:
        """Formato de archivo o ``base_datos``."""
        return self._formato

    @formato.setter
    def formato(self, valor: str) -> None:
        self._formato = validar_en_opciones(valor, "formato", FORMATOS_COPIA)

    def __eq__(self, otro: object) -> bool:
        return isinstance(otro, CopiaInforme) and self._id == otro._id

    def __hash__(self) -> int:
        return hash(self._id)

    def __repr__(self) -> str:
        return f"CopiaInforme(id={self._id!r}, informe_id={self._informe_id!r})"


@dataclass(frozen=True)
class Ejecucion:
    """Una ejecución completa pedida expresamente sobre un proyecto.

    Args:
        id: identificador único.
        proyecto_id: proyecto ejecutado.
        estado: ejecutando, completada, completada_con_errores, detenida
            o error.
        iniciada_en: cuándo empezó (UTC consciente de zona).
        terminada_en: cuándo terminó; ``None`` mientras ejecuta.
        duracion_ms: duración total en milisegundos.
        resumen: conteos y texto llano del resultado.
        registro: una entrada por paso con entraron, salieron, errores,
            estado y tiempo, en orden de ejecución.
    """

    id: str
    proyecto_id: str
    estado: str
    iniciada_en: datetime
    terminada_en: datetime | None = None
    duracion_ms: int = 0
    resumen: dict = field(default_factory=dict)
    registro: tuple[dict, ...] = ()

    def __post_init__(self) -> None:
        """Valida la ejecución y copia sus valores compuestos.

        Raises:
            TypeError: si algún valor no es del tipo esperado.
            ValueError: si el estado no existe o un conteo es negativo.
        """
        object.__setattr__(self, "id", validar_texto(self.id, "id"))
        object.__setattr__(self, "proyecto_id", validar_texto(self.proyecto_id, "proyecto_id"))
        object.__setattr__(
            self,
            "estado",
            validar_en_opciones(self.estado, "estado de ejecución", ESTADOS_EJECUCION),
        )
        object.__setattr__(self, "iniciada_en", validar_fecha_hora(self.iniciada_en, "iniciada_en"))
        if self.terminada_en is not None:
            object.__setattr__(
                self, "terminada_en", validar_fecha_hora(self.terminada_en, "terminada_en")
            )
        object.__setattr__(
            self, "duracion_ms", validar_entero(self.duracion_ms, "duracion_ms", minimo=0)
        )
        object.__setattr__(self, "resumen", validar_diccionario(self.resumen, "resumen"))
        registro = validar_tupla(self.registro, "registro", tipo_elemento=dict)
        object.__setattr__(self, "registro", tuple(dict(entrada) for entrada in registro))


@dataclass(frozen=True)
class ResultadoPaso:
    """Resultado guardado de un paso tras una ejecución completa.

    La huella identifica exactamente qué se ejecutó: acción y versión,
    parámetros, huellas de las entradas y carga vigente de cada origen.
    Si la huella actual coincide, el resultado está vigente; si no, es el
    último resultado y debe enseñarse como antiguo, nunca como actual.

    Args:
        id: identificador único.
        proyecto_id: proyecto dueño.
        ejecucion_id: ejecución que lo produjo.
        nodo_id: nodo del lienzo.
        salida_id: salida guardada si el nodo es una salida.
        huella: huella encadenada de vigencia.
        componentes: piezas de la huella para explicar el motivo de un
            cambio en lenguaje llano.
        estado: completado, error, omitido o sin_conectar.
        columnas: esquema resultante.
        filas: filas buenas guardadas (todas si ``completo``; muestra si no).
        filas_error: filas apartadas guardadas, cada una con ``fila``,
            ``columnas_malas`` y ``motivo``.
        filas_entrada: filas que entraron en el paso.
        filas_salida: filas buenas exactas, aunque solo se guarde muestra.
        total_filas_error: filas de error exactas del propio paso.
        errores_previos: filas apartadas antes que no llegaron al paso.
        descartadas: filas descartadas a propósito.
        detalle_descartadas: primeras apartadas a propósito guardadas,
            cada una con ``fila``, ``motivo`` concreto y ``numero`` en
            la entrada del paso; el conteo exacto es ``descartadas``.
        avisos: avisos en lenguaje llano.
        completo: si las filas guardadas son el resultado entero.
        bytes_guardados: tamaño serializado de las filas guardadas.
        duracion_ms: tiempo del paso en milisegundos.
        creado_en: cuándo se produjo (UTC consciente de zona).
        reutilizado: si se reutilizó un resultado vigente ya guardado.
    """

    id: str
    proyecto_id: str
    ejecucion_id: str
    nodo_id: str
    huella: str
    componentes: dict
    estado: str
    columnas: tuple[Columna, ...]
    creado_en: datetime
    salida_id: str | None = None
    filas: tuple[dict, ...] = ()
    filas_error: tuple[dict, ...] = ()
    filas_entrada: int = 0
    filas_salida: int = 0
    total_filas_error: int = 0
    errores_previos: int = 0
    descartadas: int = 0
    detalle_descartadas: tuple[dict, ...] = ()
    avisos: tuple[str, ...] = ()
    completo: bool = True
    bytes_guardados: int = 0
    duracion_ms: int = 0
    reutilizado: bool = False

    def __post_init__(self) -> None:
        """Valida el resultado y copia sus valores compuestos.

        Raises:
            TypeError: si algún valor no es del tipo esperado.
            ValueError: si el estado no existe o un conteo es negativo.
        """
        for campo in ("id", "proyecto_id", "ejecucion_id", "nodo_id", "huella"):
            object.__setattr__(self, campo, validar_texto(getattr(self, campo), campo))
        object.__setattr__(self, "salida_id", validar_texto_opcional(self.salida_id, "salida_id"))
        object.__setattr__(
            self, "componentes", validar_diccionario(self.componentes, "componentes de la huella")
        )
        object.__setattr__(
            self,
            "estado",
            validar_en_opciones(self.estado, "estado del resultado", ESTADOS_RESULTADO_PASO),
        )
        object.__setattr__(
            self, "columnas", validar_tupla(self.columnas, "columnas", tipo_elemento=Columna)
        )
        object.__setattr__(self, "creado_en", validar_fecha_hora(self.creado_en, "creado_en"))
        filas = validar_tupla(self.filas, "filas", tipo_elemento=dict)
        object.__setattr__(self, "filas", tuple(dict(fila) for fila in filas))
        errores = validar_tupla(self.filas_error, "filas_error", tipo_elemento=dict)
        object.__setattr__(self, "filas_error", tuple(dict(fila) for fila in errores))
        detalle = validar_tupla(
            self.detalle_descartadas, "detalle_descartadas", tipo_elemento=dict
        )
        object.__setattr__(
            self, "detalle_descartadas", tuple(dict(fila) for fila in detalle)
        )
        for campo in (
            "filas_entrada",
            "filas_salida",
            "total_filas_error",
            "errores_previos",
            "descartadas",
            "bytes_guardados",
            "duracion_ms",
        ):
            object.__setattr__(self, campo, validar_entero(getattr(self, campo), campo, minimo=0))
        avisos = validar_tupla(self.avisos, "avisos", tipo_elemento=str)
        object.__setattr__(self, "avisos", avisos)
        object.__setattr__(self, "completo", validar_booleano(self.completo, "completo"))
        object.__setattr__(self, "reutilizado", validar_booleano(self.reutilizado, "reutilizado"))


