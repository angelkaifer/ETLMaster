"""Modelos y validación del contrato productor-lienzo.

Formas cerradas de cada pieza, validación estricta en el borde y
sustitución de la pieza mal formada por un aviso en su mismo hueco.
"""

import json
import math
import re
from typing import Annotated, Any, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    TypeAdapter,
    ValidationError,
    model_validator,
)

from etlmaster.dominio.tipos import TIPOS as _TIPOS_COLUMNA_CASA
from etlmaster.dominio.tipos import encaja as _celda_encaja_en_tipo
from etlmaster.dominio.tipos import nombre_visible_tipo as _nombre_visible_tipo

VERSION_CONTRATO = 1
TIPOS_PIEZA = ("indicador", "grafico", "tabla", "flujo", "texto", "alerta", "filtro")
# Tipos cerrados de columna de la casa (tipos.TIPOS), en el contrato.
TIPOS_COLUMNA = _TIPOS_COLUMNA_CASA
# Catálogo cerrado de subtipos de gráfico.
TIPOS_GRAFICO = (
    "linea",
    "barras",
    "barras_apiladas",
    "anillo",
    "dispersion",
    "mapa",
    "mapa_calor",
)


# ---------------------------------------------------------------------------
# Tipos base estrictos
# ---------------------------------------------------------------------------


def _numero_finito(valor: Any) -> int | float:
    if isinstance(valor, bool) or not isinstance(valor, int | float):
        raise ValueError("debe ser un número (no texto ni booleano)")
    if isinstance(valor, float) and not math.isfinite(valor):
        raise ValueError("debe ser un número finito (ni infinito ni NaN)")
    return valor


Numero = Annotated[int | float, BeforeValidator(_numero_finito)]


def _texto_no_vacio(valor: str) -> str:
    if not valor.strip():
        raise ValueError("no puede estar vacío")
    return valor


Texto = Annotated[str, Field(max_length=300), AfterValidator(_texto_no_vacio)]
TextoLargo = Annotated[str, Field(max_length=20_000), AfterValidator(_texto_no_vacio)]


def _id_valido(valor: str) -> str:
    if not valor.strip() or valor != valor.strip() or any(c in valor for c in "\n\r\t"):
        raise ValueError("debe ser un identificador sin espacios en los extremos")
    return valor


Identificador = Annotated[str, Field(max_length=200), AfterValidator(_id_valido)]


def _validar_json(valor: Any, profundidad: int = 0) -> Any:
    """Comprueba que un valor es JSON de verdad: sin tuplas, conjuntos,
    objetos ni números no finitos, y con claves de texto no vacías."""
    if profundidad > 20:
        raise ValueError("demasiado anidado para ser JSON del contrato")
    if valor is None or isinstance(valor, bool | str):
        return valor
    if isinstance(valor, int):
        return valor
    if isinstance(valor, float):
        if not math.isfinite(valor):
            raise ValueError("los números JSON deben ser finitos (ni infinito ni NaN)")
        return valor
    if isinstance(valor, list):
        for elemento in valor:
            _validar_json(elemento, profundidad + 1)
        return valor
    if isinstance(valor, dict):
        for clave, elemento in valor.items():
            if not isinstance(clave, str) or not clave:
                raise ValueError("las claves JSON deben ser texto no vacío")
            _validar_json(elemento, profundidad + 1)
        return valor
    raise ValueError(f"no es un valor JSON: {type(valor).__name__}")


JsonObjeto = Annotated[dict[str, Any], AfterValidator(_validar_json)]


class _Modelo(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


class Posicion(_Modelo):
    """Hueco en la rejilla del lienzo (celdas, desde 0)."""

    x: int = Field(ge=0, le=10_000)
    y: int = Field(ge=0, le=10_000)
    ancho: int = Field(ge=1, le=1_000)
    alto: int = Field(ge=1, le=1_000)


_POSICION_DEFECTO = {
    "indicador": {"x": 0, "y": 0, "ancho": 3, "alto": 2},
    "grafico": {"x": 0, "y": 0, "ancho": 6, "alto": 4},
    "tabla": {"x": 0, "y": 0, "ancho": 6, "alto": 4},
    "flujo": {"x": 0, "y": 0, "ancho": 6, "alto": 4},
    "texto": {"x": 0, "y": 0, "ancho": 6, "alto": 2},
    "alerta": {"x": 0, "y": 0, "ancho": 6, "alto": 2},
    "filtro": {"x": 0, "y": 0, "ancho": 6, "alto": 2},
}


class Cuentas(_Modelo):
    """Filas que entraron, se usaron, quedaron fuera y salieron.

    ``None`` donde el productor no lo sabe (p. ej. qué filas usó por
    dentro «Mi código R»): no se inventa la cuenta.
    """

    filas_entrada: int | None = Field(ge=0)
    filas_salida: int | None = Field(ge=0)
    filas_usadas: int | None = Field(ge=0)
    ausentes: int | None = Field(ge=0)


def _cifra_valida(valor: Any) -> Any:
    if valor is None:
        return None
    if not isinstance(valor, dict):
        raise ValueError("la cifra debe ser un objeto de valores sueltos o null")
    for clave, elemento in valor.items():
        if not isinstance(clave, str) or not clave:
            raise ValueError("las claves de la cifra deben ser texto no vacío")
        if elemento is None or isinstance(elemento, bool | str):
            continue
        _numero_finito(elemento)
    return valor


Cifra = Annotated[dict[str, Any] | None, AfterValidator(_cifra_valida)]


class _DatosBase(_Modelo):
    avisos: list[TextoLargo]


class _DatosBanco(_DatosBase):
    """Procedencia común de lo que viene del banco de construcción."""

    supuestos: list[TextoLargo]
    resumen: TextoLargo | None
    cuentas: Cuentas | None
    cifra: Cifra


# ---------------------------------------------------------------------------
# Indicador
# ---------------------------------------------------------------------------

FormatoIndicador = Literal["moneda", "numero", "porcentaje"]
_SIMBOLOS_MONEDA = {"EUR": "€", "USD": "$", "GBP": "£", "JPY": "¥"}


def formatear_valor_indicador(
    valor: int | float,
    formato: str = "numero",
    moneda: str | None = None,
    decimales: int = 2,
    *,
    con_signo: bool = False,
) -> str:
    """Valor en llano español: miles con punto, decimales con coma.

    Args:
        valor: número finito; en ``porcentaje`` va en puntos
            porcentuales (12,3 se lee «12,3 %»).
        formato: ``moneda``, ``numero`` o ``porcentaje``.
        moneda: código de 3 letras si el formato es moneda.
        decimales: decimales a enseñar (0 a 6).
        con_signo: antepone «+» a los positivos (comparaciones).

    Returns:
        El texto formateado, p. ej. «1.234,56 €».

    Raises:
        TypeError: si el valor no es un número.
        ValueError: si el formato, la moneda o los decimales no valen.
    """
    if isinstance(valor, bool) or not isinstance(valor, int | float):
        raise TypeError(f"«valor» debe ser un número; se ha recibido {type(valor).__name__}.")
    if isinstance(valor, float) and not math.isfinite(valor):
        raise ValueError("«valor» debe ser finito (ni infinito ni NaN).")
    if formato not in ("moneda", "numero", "porcentaje"):
        raise ValueError(f"«formato» debe ser moneda, numero o porcentaje; no «{formato}».")
    if formato == "moneda" and not (isinstance(moneda, str) and re.fullmatch(r"[A-Z]{3}", moneda)):
        raise ValueError("con formato moneda hace falta el código de 3 letras, p. ej. «EUR».")
    if formato != "moneda" and moneda is not None:
        raise ValueError("«moneda» solo vale con formato moneda.")
    if isinstance(decimales, bool) or not isinstance(decimales, int) or not 0 <= decimales <= 6:
        raise ValueError("«decimales» debe ser un entero entre 0 y 6.")
    limpio = 0.0 if valor == 0 else float(valor)  # -0,0 no es un dato
    texto = f"{limpio:,.{decimales}f}".replace(",", "\0").replace(".", ",").replace("\0", ".")
    if con_signo and limpio > 0:
        texto = "+" + texto
    if formato == "moneda":
        texto += " " + _SIMBOLOS_MONEDA.get(moneda or "", moneda or "")
    elif formato == "porcentaje":
        texto += " %"
    return texto


def formatear_variacion_indicador(
    variacion: int | float,
    formato: str = "numero",
    moneda: str | None = None,
    decimales: int = 2,
) -> str:
    """Variación absoluta con signo, en su unidad de verdad.

    La diferencia entre dos porcentajes son puntos porcentuales,
    no un porcentaje («+1,8 % (2,3 %)» decía
    dos veces% y la primera cifra eran pp). El% relativo va
    aparte en ``variacion_porcentual``.
    """
    if formato == "porcentaje":
        texto = formatear_valor_indicador(
            variacion, "numero", None, decimales, con_signo=True)
        return texto + " pp"
    return formatear_valor_indicador(
        variacion, formato, moneda, decimales, con_signo=True)


class ComparacionIndicador(_Modelo):
    # None cuando no hay anterior con el que comparar: no se inventa
    # un anterior igual al valor ni un cero; la etiqueta lo declara.
    valor_anterior: Numero | None
    etiqueta: Texto | None
    variacion_absoluta: Numero | None
    # 100 * variación / valor anterior, solo con anterior positivo:
    # desde cero o desde un negativo el % engaña (de −1.250 a 250
    # no es «+120 %»); va a null y la variación absoluta lo dice.
    variacion_porcentual: Numero | None
    variacion_formateada: Texto | None


class SemaforoIndicador(_Modelo):
    nivel: Literal["verde", "ambar", "rojo"]
    umbral_ambar: Numero
    umbral_rojo: Numero
    direccion: Literal["mayor_mejor", "menor_mejor"]


def _nivel_semaforo(
    valor: int | float, umbral_ambar: int | float, umbral_rojo: int | float, direccion: str
) -> str:
    """Nivel que sale de los umbrales; valida su orden según dirección."""
    if direccion == "mayor_mejor":
        if not umbral_rojo < umbral_ambar:
            raise ValueError(
                "con «mayor_mejor» el umbral rojo debe ser menor que el ámbar "
                f"({umbral_rojo} no es menor que {umbral_ambar})."
            )
        if valor >= umbral_ambar:
            return "verde"
        return "ambar" if valor >= umbral_rojo else "rojo"
    if direccion == "menor_mejor":
        if not umbral_ambar < umbral_rojo:
            raise ValueError(
                "con «menor_mejor» el umbral ámbar debe ser menor que el rojo "
                f"({umbral_ambar} no es menor que {umbral_rojo})."
            )
        if valor <= umbral_ambar:
            return "verde"
        return "ambar" if valor <= umbral_rojo else "rojo"
    raise ValueError(f"«direccion» debe ser mayor_mejor o menor_mejor; no «{direccion}».")


def _cerca(a: int | float, b: int | float) -> bool:
    return math.isclose(float(a), float(b), rel_tol=1e-9, abs_tol=1e-9)


class DatosIndicador(_DatosBanco):
    valor: Numero
    valor_formateado: Texto
    etiqueta: Texto | None
    formato: FormatoIndicador
    moneda: str | None
    decimales: int = Field(ge=0, le=6)
    # La comparación va siempre (bloques 2 y 4); ocultarla es una
    # opción de presentación (opciones.ocultar_comparacion), no
    # quitarla de los datos.
    comparacion: ComparacionIndicador
    semaforo: SemaforoIndicador | None

    @model_validator(mode="after")
    def _coherente(self) -> "DatosIndicador":
        esperado = formatear_valor_indicador(self.valor, self.formato, self.moneda, self.decimales)
        if self.valor_formateado != esperado:
            raise ValueError(f"«valor_formateado» debe ser «{esperado}» para este valor y formato.")
        if self.semaforo is not None:
            nivel = _nivel_semaforo(
                self.valor,
                self.semaforo.umbral_ambar,
                self.semaforo.umbral_rojo,
                self.semaforo.direccion,
            )
            if nivel != self.semaforo.nivel:
                raise ValueError(
                    f"el semáforo debe ser «{nivel}» para este valor y umbrales, "
                    f"no «{self.semaforo.nivel}»."
                )
        comp = self.comparacion
        if comp.valor_anterior is None:
            if (
                comp.variacion_absoluta is not None
                or comp.variacion_porcentual is not None
                or comp.variacion_formateada is not None
            ):
                raise ValueError(
                    "sin valor anterior no hay variación que enseñar: "
                    "las variaciones deben ir a null."
                )
            if not comp.etiqueta:
                raise ValueError(
                    "sin valor anterior la comparación debe declarar por qué "
                    "en su etiqueta (p. ej. «sin periodo anterior»)."
                )
            return self
        if comp.variacion_absoluta is None or comp.variacion_formateada is None:
            raise ValueError("con valor anterior la variación absoluta va siempre.")
        variacion = float(self.valor) - float(comp.valor_anterior)
        if not _cerca(comp.variacion_absoluta, variacion):
            raise ValueError(
                f"«variacion_absoluta» no cuadra: valor menos valor anterior es {variacion}."
            )
        if comp.valor_anterior <= 0:
            if comp.variacion_porcentual is not None:
                raise ValueError(
                    "con valor anterior cero o negativo la variación "
                    "porcentual debe ser null: el % engañaría."
                )
        else:
            porcentual = 100.0 * variacion / float(comp.valor_anterior)
            if comp.variacion_porcentual is None or not _cerca(
                comp.variacion_porcentual, porcentual
            ):
                raise ValueError(f"«variacion_porcentual» no cuadra: debe ser {porcentual}.")
        formateada = formatear_variacion_indicador(
            comp.variacion_absoluta,
            self.formato,
            self.moneda,
            self.decimales,
        )
        if comp.variacion_formateada != formateada:
            raise ValueError(f"«variacion_formateada» debe ser «{formateada}».")
        return self


# ---------------------------------------------------------------------------
# Tabla y gráfico
# ---------------------------------------------------------------------------


# Tipo cerrado de columna: el mismo catálogo que el resto de la
# casa (tipos.TIPOS); un test lo cruza para que no se desvíen.
TipoColumna = Literal[
    "texto",
    "entero",
    "numero",
    "porcentaje",
    "fecha",
    "fecha_hora",
    "hora",
    "duracion",
    "si_no",
    "email",
    "url",
]


class ColumnaTabla(_Modelo):
    nombre: Texto
    tipo: TipoColumna


def _celda_valida(valor: Any) -> Any:
    if valor is None or isinstance(valor, bool | str):
        return valor
    return _numero_finito(valor)


Celda = Annotated[Any, BeforeValidator(_celda_valida)]


def _celda_contra_tipo(valor: Any, columna: ColumnaTabla, indice: int) -> None:
    """Contrasta una celda contra el tipo declarado de su columna.

    El contraste es el de la casa (``tipos.encaja``): el valor en
    bruto que encaja en su tipo vale tal cual («1.250,50» en una
    columna de número, «12/11/2026» en una de fecha, «sí» en una de
    sí o no), el vacío encaja siempre y una columna de texto exige
    texto (un 42 en una columna de texto no es texto). Lo que no
    encaja hace la pieza mal formada: no se pinta como si encajara.
    """
    _celda_valida(valor)
    if valor is None:
        return
    if columna.tipo == "texto":
        encaja = isinstance(valor, str)
    else:
        encaja = _celda_encaja_en_tipo(valor, columna.tipo)
    if not encaja:
        raise ValueError(
            f"la celda de la fila {indice} en «{columna.nombre}» no encaja "
            f"en el tipo declarado de su columna "
            f"({_nombre_visible_tipo(columna.tipo)}): {valor!r}."
        )


def _validar_columnas_filas(columnas: list[ColumnaTabla], filas: list[dict[str, Any]]) -> None:
    if not columnas:
        raise ValueError("la tabla debe llevar al menos una columna.")
    nombres = [columna.nombre for columna in columnas]
    if len(set(nombres)) != len(nombres):
        raise ValueError(f"columnas repetidas en la tabla: {nombres}.")
    esperadas = set(nombres)
    for indice, fila in enumerate(filas):
        if set(fila) != esperadas:
            raise ValueError(
                f"la fila {indice} no trae exactamente las columnas de la tabla "
                f"(esperadas {sorted(esperadas)}, recibidas {sorted(fila)})."
            )
        for columna in columnas:
            _celda_contra_tipo(fila[columna.nombre], columna, indice)


class TablaExacta(_Modelo):
    """Tabla exacta detrás de un gráfico: las cifras dibujadas."""

    columnas: list[ColumnaTabla]
    filas: list[dict[str, Any]]

    @model_validator(mode="after")
    def _coherente(self) -> "TablaExacta":
        _validar_columnas_filas(self.columnas, self.filas)
        return self


class DatosTabla(_DatosBanco):
    columnas: list[ColumnaTabla]
    filas: list[dict[str, Any]]

    @model_validator(mode="after")
    def _coherente(self) -> "DatosTabla":
        _validar_columnas_filas(self.columnas, self.filas)
        return self


class PuntoGrafico(_Modelo):
    x: Numero | Texto
    # y puede ser texto (mapa de calor: la categoría del grupo) o
    # null (hueco en la serie); los demás datos del punto (desde,
    # hasta, porcentaje, grupo…) van en «extras», no sueltos.
    y: Numero | Texto | None
    serie: Texto | None
    extras: JsonObjeto


# Subtipo cerrado de gráfico: este catálogo y no otro
# (fuera tarta con muchas porciones, 3D y doble eje, porque engañan
# más que informan). Un test lo cruza con TIPOS_GRAFICO.
TipoGrafico = Literal[
    "linea",
    "barras",
    "barras_apiladas",
    "anillo",
    "dispersion",
    "mapa",
    "mapa_calor",
]


class DatosGrafico(_DatosBanco):
    tipo_grafico: TipoGrafico
    columna_x: Texto | None
    columna_y: Texto | None
    columna_grupo: Texto | None
    puntos: list[PuntoGrafico] = Field(min_length=1)
    # Lo propio de cada tipo de gráfico del banco (banda, recta,
    # cajas, porciones, celdas…), tal cual y validado como JSON.
    extras: JsonObjeto
    tabla_exacta: TablaExacta | None

    @model_validator(mode="after")
    def _anillo_de_dos_a_seis(self) -> "DatosGrafico":
        if self.tipo_grafico != "anillo":
            return self
        categorias = {(type(punto.x).__name__, punto.x) for punto in self.puntos}
        if not 2 <= len(categorias) <= 6:
            raise ValueError(
                "un anillo solo vale con dos a seis categorías "
                f"(esta pieza trae {len(categorias)}); con más, barras."
            )
        total = 0.0
        for punto in self.puntos:
            if isinstance(punto.y, bool) or not isinstance(punto.y, int | float):
                raise ValueError("cada porción del anillo lleva un número en «y».")
            if punto.y < 0:
                raise ValueError("una porción del anillo no puede ser negativa.")
            total += float(punto.y)
        if total <= 0:
            raise ValueError("las porciones del anillo deben sumar más que cero.")
        return self


# ---------------------------------------------------------------------------
# Mapa de flujo: nodos y bandas con cifra exacta
# ---------------------------------------------------------------------------


class NodoFlujo(_Modelo):
    id: Texto
    etiqueta: Texto
    lado: Literal["origen", "destino"]
    valor: Numero
    valor_formateado: Texto


class BandaFlujo(_Modelo):
    origen: Texto
    destino: Texto
    valor: Numero
    valor_formateado: Texto


class DatosFlujo(_DatosBanco):
    """Mapa de flujo: de una dimensión a otra con medida sumable.

    La cifra va en palabra en cada nodo y cada banda (nunca solo
    color o ancho) y las cuentas cuadran: lo que sale de cada nodo
    origen y lo que entra en cada nodo destino es su valor. Una
    banda que no cuadra, un valor negativo o una referencia rota
    hacen la pieza mal formada: aviso en su hueco, nunca cifra
    inventada.
    """

    columna_origen: Texto
    columna_destino: Texto
    columna_valor: Texto
    formato: FormatoIndicador
    moneda: str | None
    decimales: int = Field(ge=0, le=6)
    nodos: list[NodoFlujo] = Field(min_length=2)
    bandas: list[BandaFlujo] = Field(min_length=1)

    @model_validator(mode="after")
    def _coherente(self) -> "DatosFlujo":
        if self.formato == "porcentaje":
            raise ValueError(
                "un mapa de flujo suma una medida: un porcentaje no se suma "
                "entre bandas.")
        ids = [nodo.id for nodo in self.nodos]
        if len(set(ids)) != len(ids):
            raise ValueError(f"nodos repetidos en el mapa de flujo: {ids}.")
        por_id = {nodo.id: nodo for nodo in self.nodos}
        if not any(nodo.lado == "origen" for nodo in self.nodos) or not any(
            nodo.lado == "destino" for nodo in self.nodos
        ):
            raise ValueError("el mapa de flujo lleva nodos de origen y de destino.")
        for nodo in self.nodos:
            if nodo.valor < 0:
                raise ValueError(
                    f"el nodo «{nodo.etiqueta}» lleva un valor negativo "
                    f"({nodo.valor}): una banda no puede llevar menos que nada.")
            esperado = formatear_valor_indicador(
                nodo.valor, self.formato, self.moneda, self.decimales)
            if nodo.valor_formateado != esperado:
                raise ValueError(
                    f"«valor_formateado» del nodo «{nodo.etiqueta}» debe ser "
                    f"«{esperado}» para este valor y formato.")
        salidas: dict[str, float] = {}
        entradas: dict[str, float] = {}
        parejas = set()
        for banda in self.bandas:
            if banda.valor < 0:
                raise ValueError(
                    "una banda del mapa de flujo no puede llevar un valor "
                    f"negativo ({banda.valor}).")
            origen = por_id.get(banda.origen)
            destino = por_id.get(banda.destino)
            if origen is None or origen.lado != "origen":
                raise ValueError(
                    f"la banda sale de «{banda.origen}», que no es un nodo "
                    "de origen del mapa.")
            if destino is None or destino.lado != "destino":
                raise ValueError(
                    f"la banda llega a «{banda.destino}», que no es un nodo "
                    "de destino del mapa.")
            pareja = (banda.origen, banda.destino)
            if pareja in parejas:
                raise ValueError(
                    f"banda repetida entre «{origen.etiqueta}» y "
                    f"«{destino.etiqueta}»: se suma en una sola banda.")
            parejas.add(pareja)
            esperado = formatear_valor_indicador(
                banda.valor, self.formato, self.moneda, self.decimales)
            if banda.valor_formateado != esperado:
                raise ValueError(
                    f"«valor_formateado» de la banda «{origen.etiqueta}» a "
                    f"«{destino.etiqueta}» debe ser «{esperado}».")
            salidas[banda.origen] = salidas.get(banda.origen, 0.0) + float(banda.valor)
            entradas[banda.destino] = entradas.get(banda.destino, 0.0) + float(banda.valor)
        for nodo in self.nodos:
            suma = salidas.get(nodo.id, 0.0) if nodo.lado == "origen" else entradas.get(nodo.id, 0.0)
            if not _cerca(nodo.valor, suma):
                raise ValueError(
                    f"las bandas del nodo «{nodo.etiqueta}» suman {suma} y el "
                    f"nodo dice {nodo.valor}: no cuadra, no se pinta.")
        return self


# ---------------------------------------------------------------------------
# Texto (y pieza aviso), alerta y filtro
# ---------------------------------------------------------------------------


class DatosTexto(_DatosBanco):
    texto: TextoLargo
    aviso: bool
    # Clave del motivo cuando es aviso: espera_r, error, no_encaja,
    # pieza_mal_formada, sin_datos, id_duplicado…
    motivo: str | None = Field(pattern=r"^[a-z][a-z0-9_]*$", max_length=60)
    nivel: Literal["ambar", "rojo"] | None

    @model_validator(mode="after")
    def _coherente(self) -> "DatosTexto":
        if self.aviso and (self.motivo is None or self.nivel is None):
            raise ValueError("una pieza aviso lleva «motivo» y «nivel».")
        if not self.aviso and (self.motivo is not None or self.nivel is not None):
            raise ValueError("«motivo» y «nivel» solo valen en una pieza aviso.")
        return self


class UmbralAlerta(_Modelo):
    valor: Numero
    comparador: Literal["mayor", "mayor_igual", "menor", "menor_igual", "igual", "distinto"]
    descripcion: Texto | None


def _umbral_cruzado(valor: int | float, umbral: UmbralAlerta) -> bool:
    comparaciones = {
        "mayor": valor > umbral.valor,
        "mayor_igual": valor >= umbral.valor,
        "menor": valor < umbral.valor,
        "menor_igual": valor <= umbral.valor,
        "igual": valor == umbral.valor,
        "distinto": valor != umbral.valor,
    }
    return comparaciones[umbral.comparador]


class DatosAlerta(_DatosBase):
    nivel: Literal["verde", "ambar", "rojo"]
    mensaje: TextoLargo
    detalle: TextoLargo | None
    valor: Numero | None
    umbral: UmbralAlerta | None

    @model_validator(mode="after")
    def _coherente(self) -> "DatosAlerta":
        if self.valor is not None and self.umbral is not None:
            cruzado = _umbral_cruzado(self.valor, self.umbral)
            if cruzado and self.nivel == "verde":
                raise ValueError("el valor cruza el umbral: el nivel no puede ser verde.")
            if not cruzado and self.nivel != "verde":
                raise ValueError("el valor no cruza el umbral: el nivel debe ser verde.")
        return self


class OpcionFiltro(_Modelo):
    valor: str | int
    etiqueta: Texto

    @model_validator(mode="after")
    def _valor_no_vacio(self) -> "OpcionFiltro":
        if isinstance(self.valor, str):
            _texto_no_vacio(self.valor)
        return self


class LimitesFiltro(_Modelo):
    minimo: Numero
    maximo: Numero
    paso: Numero | None

    @model_validator(mode="after")
    def _coherente(self) -> "LimitesFiltro":
        # Mínimo = máximo es la medida constante, declarada en el
        # filtro («constante»): presente y explicada, no desaparece.
        if self.minimo > self.maximo:
            raise ValueError("en un rango el mínimo no puede pasar del máximo.")
        if self.paso is not None and not self.paso > 0:
            raise ValueError("el paso de un rango debe ser mayor que cero.")
        return self


class SeleccionRango(_Modelo):
    # Un solo lado vale («desde 100» sin tope, o «hasta 200»):
    # obligar a teclear los dos perdía el valor ya puesto
    # Al menos un lado, y desde <= hasta.
    desde: Numero | None = None
    hasta: Numero | None = None

    @model_validator(mode="after")
    def _coherente(self) -> "SeleccionRango":
        if self.desde is None and self.hasta is None:
            raise ValueError("en la selección de rango pon «desde», «hasta» o los dos.")
        if self.desde is not None and self.hasta is not None and self.desde > self.hasta:
            raise ValueError("en la selección de rango «desde» no puede pasar de «hasta».")
        return self


class DatosFiltro(_DatosBase):
    tipo_filtro: Literal["periodo", "categoria", "rango"]
    opciones: list[OpcionFiltro] = Field(max_length=1_000)
    # periodo: un valor de las opciones o null (sin filtrar);
    # categoria: lista de valores de las opciones o null (todas);
    # rango: {desde, hasta} (un lado puede faltar) o null.
    seleccion: str | int | list[str | int] | SeleccionRango | None
    limites: LimitesFiltro | None
    # Rango de una medida constante (mínimo = máximo): se enseña
    # explicado en vez de desaparecer sin decir por qué.
    constante: bool = False
    # Periodo con el que nació el panel («ultimo» o «todo» en
    # pocas): para anunciar solo lo cambiado por la persona.
    seleccion_inicial: str | None = None
    afectadas: list[Identificador] = Field(max_length=1_000)

    @model_validator(mode="after")
    def _coherente(self) -> "DatosFiltro":
        if len(set(self.afectadas)) != len(self.afectadas):
            raise ValueError("«afectadas» lleva identificadores repetidos.")
        valores = [opcion.valor for opcion in self.opciones]
        claves = [(type(v).__name__, v) for v in valores]
        if len(set(claves)) != len(claves):
            raise ValueError("las opciones del filtro llevan valores repetidos.")
        if self.tipo_filtro == "rango":
            if self.limites is None:
                raise ValueError("un filtro de rango lleva «limites» (mínimo y máximo).")
            if (self.limites.minimo == self.limites.maximo) != self.constante:
                raise ValueError(
                    "«constante» declara un rango con mínimo igual al máximo, y solo eso."
                )
            if self.opciones:
                raise ValueError("un filtro de rango no lleva opciones: lleva límites.")
            # Los límites son el mínimo/máximo de los datos de hoy,
            # informativos: teclear 0..1.000 sobre datos de 50..450
            # es legítimo y no se rechaza perdiendo el valor.
            if self.seleccion is not None and not isinstance(
                self.seleccion, SeleccionRango
            ):
                raise ValueError("la selección de un rango es {desde, hasta} o null.")
            return self
        if self.limites is not None:
            raise ValueError("«limites» solo vale en un filtro de rango.")
        if not self.opciones:
            raise ValueError(f"un filtro de {self.tipo_filtro} lleva opciones.")
        if self.seleccion_inicial is not None and (
            self.tipo_filtro != "periodo"
            or self.seleccion_inicial not in valores
        ):
            raise ValueError(
                "«seleccion_inicial» solo vale en un filtro de periodo "
                "y debe ser una de sus opciones."
            )
        if self.tipo_filtro == "periodo":
            if any(not isinstance(v, str) for v in valores):
                raise ValueError("las opciones de un periodo son texto (p. ej. «2026-01»).")
            if self.seleccion is not None and (
                not isinstance(self.seleccion, str) or self.seleccion not in valores
            ):
                raise ValueError("la selección de periodo debe ser una de las opciones o null.")
        else:  # categoria
            if self.seleccion is not None:
                if not isinstance(self.seleccion, list) or not self.seleccion:
                    raise ValueError(
                        "la selección de categoría es una lista de opciones, "
                        "o null para todas (la lista vacía no vale)."
                    )
                claves_seleccion = [(type(v).__name__, v) for v in self.seleccion]
                if len(set(claves_seleccion)) != len(claves_seleccion):
                    raise ValueError("la selección de categoría lleva valores repetidos.")
                if any(clave not in claves for clave in claves_seleccion):
                    raise ValueError("la selección de categoría sale de las opciones.")
        return self


# ---------------------------------------------------------------------------
# Pieza completa
# ---------------------------------------------------------------------------


def _version_valida(valor: Any) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise ValueError("debe ser el entero 1 (la versión del contrato)")
    return valor


class _PiezaBase(_Modelo):
    version: Annotated[Literal[1], BeforeValidator(_version_valida)]
    id: Identificador
    titulo: Texto
    posicion: Posicion
    opciones: JsonObjeto


class PiezaIndicador(_PiezaBase):
    tipo: Literal["indicador"]
    datos: DatosIndicador

    @model_validator(mode="after")
    def _ocultar_comparacion_es_booleano(self) -> "PiezaIndicador":
        # La comparación va siempre en los datos; ocultarla al pintar
        # es esta opción, y solo vale verdadero o falso.
        if "ocultar_comparacion" in self.opciones and not isinstance(
            self.opciones["ocultar_comparacion"], bool
        ):
            raise ValueError("«opciones.ocultar_comparacion» debe ser verdadero o falso.")
        return self


class PiezaGrafico(_PiezaBase):
    tipo: Literal["grafico"]
    datos: DatosGrafico


class PiezaTabla(_PiezaBase):
    tipo: Literal["tabla"]
    datos: DatosTabla


class PiezaFlujo(_PiezaBase):
    tipo: Literal["flujo"]
    datos: DatosFlujo


class PiezaTexto(_PiezaBase):
    tipo: Literal["texto"]
    datos: DatosTexto


class PiezaAlerta(_PiezaBase):
    tipo: Literal["alerta"]
    datos: DatosAlerta


class PiezaFiltro(_PiezaBase):
    tipo: Literal["filtro"]
    datos: DatosFiltro

    @model_validator(mode="after")
    def _no_se_afecta_a_si_mismo(self) -> "PiezaFiltro":
        if self.id in self.datos.afectadas:
            raise ValueError("un filtro no puede estar entre sus propias afectadas.")
        return self


PiezaContrato = Annotated[
    PiezaIndicador | PiezaGrafico | PiezaTabla | PiezaFlujo | PiezaTexto | PiezaAlerta | PiezaFiltro,
    Field(discriminator="tipo"),
]
_ADAPTADOR_PIEZA = TypeAdapter(PiezaContrato)


_TRADUCCIONES_ERROR = (
    ("Field required", "falta este campo"),
    ("Extra inputs are not permitted", "esta clave no va en el contrato"),
    ("Input should be 1", "debe ser 1 (la versión del contrato)"),
    ("Input should be a valid integer", "debe ser un entero"),
    ("Input should be a valid string", "debe ser texto"),
    ("Input should be a valid boolean", "debe ser verdadero o falso"),
    ("Input should be a valid list", "debe ser una lista"),
    ("Input should be a valid dictionary", "debe ser un objeto"),
    ("Input should be a valid number", "debe ser un número"),
    ("String should have at most", "el texto es demasiado largo (máximo"),
    ("String should have at least", "el texto es demasiado corto (mínimo"),
    ("List should have at least", "la lista es demasiado corta (mínimo"),
    ("List should have at most", "la lista es demasiado larga (máximo"),
    ("Input should be greater than or equal to", "debe ser mayor o igual que"),
    ("Input should be greater than", "debe ser mayor que"),
    ("Input should be less than or equal to", "debe ser menor o igual que"),
    ("Input should be less than", "debe ser menor que"),
    ("Value error, ", ""),
)


def _mensaje_error(error: ValidationError) -> str:
    partes = []
    for detalle in error.errors()[:8]:
        loc = detalle["loc"]
        if loc and loc[0] in TIPOS_PIEZA:
            loc = loc[1:]
        ruta = ".".join(str(trozo) for trozo in loc) or "pieza"
        mensaje = detalle["msg"]
        if "discriminator 'tipo'" in mensaje or "expected tags" in mensaje:
            mensaje = "«tipo» debe ser indicador, grafico, tabla, flujo, texto, alerta o filtro"
        else:
            for ingles, espanol in _TRADUCCIONES_ERROR:
                mensaje = mensaje.replace(ingles, espanol)
            mensaje = mensaje.replace("characters", "caracteres").replace("items", "elementos")
        partes.append(f"{ruta}: {mensaje}")
    return "; ".join(partes)


def validar_pieza(pieza: Any) -> dict[str, Any]:
    """Valida una pieza del contrato y la devuelve como dict JSON.

    Args:
        pieza: dict con la forma del contrato (version, id, tipo,
            titulo, posicion, datos, opciones).

    Returns:
        La pieza validada, con los valores por defecto ya puestos.

    Raises:
        ValueError: en llano, con la ruta de cada campo mal formado.
    """
    if not isinstance(pieza, dict):
        raise ValueError(
            f"una pieza del dashboard es un objeto JSON; se ha recibido {type(pieza).__name__}."
        )
    try:
        validada = _ADAPTADOR_PIEZA.validate_python(pieza)
    except ValidationError as error:
        raise ValueError(f"Pieza de dashboard mal formada: {_mensaje_error(error)}.") from None
    volcada = validada.model_dump(mode="json")
    orden = ("version", "id", "tipo", "titulo", "posicion", "datos", "opciones")
    return {clave: volcada[clave] for clave in orden}


def validar_pieza_json(texto: str) -> dict[str, Any]:
    """Valida una pieza que llega como texto JSON.

    Raises:
        TypeError: si no llega texto.
        ValueError: si el JSON no se entiende o la pieza está mal formada.
    """
    if not isinstance(texto, str):
        raise TypeError(f"«texto» debe ser texto JSON; se ha recibido {type(texto).__name__}.")
    try:
        pieza = json.loads(texto)
    except json.JSONDecodeError as error:
        raise ValueError(f"El JSON de la pieza no se entiende: {error.msg}.") from None
    return validar_pieza(pieza)


def esquema_json_contrato() -> dict[str, Any]:
    """Esquema JSON del contrato v1, para quien pinte el lienzo."""
    return _ADAPTADOR_PIEZA.json_schema()


def _posicion_de(pieza: Any, indice: int) -> dict[str, Any]:
    if isinstance(pieza, dict):
        try:
            return Posicion.model_validate(pieza.get("posicion")).model_dump(mode="json")
        except ValidationError:
            pass
    return {"x": 0, "y": indice * 2, "ancho": 6, "alto": 2}


def pieza_aviso(
    id: str,
    titulo: str,
    texto: str,
    *,
    motivo: str = "sin_datos",
    nivel: str = "ambar",
    posicion: dict[str, Any] | None = None,
    opciones: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Pieza aviso para un hueco: dice en llano por qué no hay datos.

    Es una pieza ``texto`` con ``datos.aviso`` a ``True``; el lienzo
    la pinta en su hueco sin tumbar el resto.
    """
    return validar_pieza(
        {
            "version": VERSION_CONTRATO,
            "id": id,
            "tipo": "texto",
            "titulo": titulo,
            "posicion": posicion or dict(_POSICION_DEFECTO["texto"]),
            "datos": {
                "avisos": [],
                "supuestos": [],
                "resumen": None,
                "cuentas": None,
                "cifra": None,
                "texto": texto,
                "aviso": True,
                "motivo": motivo,
                "nivel": nivel,
            },
            "opciones": opciones or {},
        }
    )


def validar_lote(piezas: Any) -> list[dict[str, Any]]:
    """Valida un lote entero: lo mal formado sale como aviso en su hueco.

    Cada pieza se valida por separado; la que no encaja se sustituye
    por una pieza aviso conservando id, título y posición cuando se
    pueden leer (si no, id ``pieza-N`` y un hueco por orden). Un id
    repetido deja la primera y convierte las siguientes en aviso con
    id propio. Nada de lo que traiga una pieza tumba el lote.

    Args:
        piezas: lista de dicts con la forma del contrato.

    Returns:
        Lista de piezas validadas, en el mismo orden y número.

    Raises:
        TypeError: si el lote no es una lista.
    """
    if not isinstance(piezas, list):
        raise TypeError(f"«piezas» debe ser una lista; se ha recibido {type(piezas).__name__}.")
    salida: list[dict[str, Any]] = []
    vistos: set[str] = set()
    for indice, pieza in enumerate(piezas):
        try:
            validada = validar_pieza(pieza)
        except Exception as error:  # una pieza corrupta no tumba el lote
            id_crudo = pieza.get("id") if isinstance(pieza, dict) else None
            titulo_crudo = pieza.get("titulo") if isinstance(pieza, dict) else None
            id_aviso = id_crudo if isinstance(id_crudo, str) and id_crudo.strip() else None
            try:
                _id_valido(id_aviso or "")
            except ValueError:
                id_aviso = None
            if id_aviso is None or id_aviso in vistos:
                id_aviso = f"pieza-{indice + 1}"
                while id_aviso in vistos:
                    id_aviso += "-aviso"
            titulo = (
                titulo_crudo
                if isinstance(titulo_crudo, str) and titulo_crudo.strip()
                else "Pieza sin título"
            )
            version = pieza.get("version") if isinstance(pieza, dict) else None
            motivo = (
                "version_no_soportada"
                if isinstance(version, int)
                and not isinstance(version, bool)
                and version != VERSION_CONTRATO
                else "pieza_mal_formada"
            )
            texto = (
                "Esta pieza no se puede enseñar tal cual viene: "
                f"{str(error)[:600]} El resto del dashboard sigue igual."
            )
            validada = pieza_aviso(
                id_aviso,
                titulo[:300],
                texto,
                motivo=motivo,
                nivel="rojo",
                posicion=_posicion_de(pieza, indice),
            )
        if validada["id"] in vistos:
            validada = pieza_aviso(
                f"{validada['id']}:duplicada-{indice + 1}",
                validada["titulo"],
                "Hay otra pieza con el mismo identificador en el dashboard, "
                "así que esta no se enseña dos veces. Revisa de dónde viene; "
                "el resto sigue igual.",
                motivo="id_duplicado",
                nivel="rojo",
                posicion=validada["posicion"],
            )
        vistos.add(validada["id"])
        salida.append(validada)
    # Un filtro que promete recalcular piezas que no están en el lote
    # no se pinta como si funcionara: aviso en su hueco, resto igual.
    ids_lote = {pieza["id"] for pieza in salida}
    for indice, pieza in enumerate(salida):
        if pieza["tipo"] != "filtro":
            continue
        faltan = [afectada for afectada in pieza["datos"]["afectadas"] if afectada not in ids_lote]
        if faltan:
            salida[indice] = pieza_aviso(
                pieza["id"],
                pieza["titulo"],
                "Este filtro dice recalcular piezas que no están en el "
                f"dashboard ({', '.join(faltan)}), así que no se enseña "
                "como si funcionara. Revisa a qué piezas afecta; el "
                "resto sigue igual.",
                motivo="afectada_inexistente",
                nivel="rojo",
                posicion=pieza["posicion"],
                opciones=pieza["opciones"],
            )
    return salida


def lote_a_json(piezas: list[dict[str, Any]]) -> str:
    """Lote validado como texto JSON (sin NaN ni infinitos)."""
    return json.dumps(validar_lote(piezas), ensure_ascii=False, allow_nan=False)
