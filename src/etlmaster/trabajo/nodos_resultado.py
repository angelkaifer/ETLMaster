"""Resultado de una acción del lienzo: filas buenas, errores y avisos."""

from zoneinfo import ZoneInfo

from etlmaster.dominio.tipos import (
    Columna,
    Tabla,
)

GRUPOS = ("Limpiar", "Unir tablas", "Operaciones")

# Fecha de negocio de «hoy»: la de España, no la del servidor (UTC), para
# que una factura no pase a vencida a la una de la madrugada.
ZONA_NEGOCIO = ZoneInfo("Europe/Madrid")


class FilaError:
    """Fila apartada que viaja por la salida incorrecta, con su motivo.

    La de verdad en error trae un valor que no encaja; la descartada a
    propósito (la que el filtro dejó fuera) viaja por la misma salida
    para no perderse, pero no es un error y nunca se cuenta ni se
    nombra como tal: va marcada ``descartada``.
    """

    def __init__(
        self,
        fila: dict,
        columnas_malas: tuple[str, ...],
        motivo: str,
        descartada: bool = False,
    ) -> None:
        """Crea la fila apartada.

        Args:
            fila: la fila tal cual, nombre→valor (se guarda una copia).
            columnas_malas: columnas con el valor que no encaja (en la
                descartada, las de la condición que no cumplió).
            motivo: explicación en lenguaje llano.
            descartada: apartada a propósito, no por error.

        Raises:
            TypeError: si la fila no es un diccionario.
            ValueError: si el motivo está vacío.
        """
        if not isinstance(fila, dict):
            raise TypeError("La fila de error debe ser un diccionario nombre→valor.")
        if not isinstance(motivo, str) or not motivo.strip():
            raise ValueError("La fila de error necesita un motivo.")
        self._fila = dict(fila)
        self._columnas_malas = tuple(columnas_malas)
        self._motivo = motivo
        self._descartada = bool(descartada)

    @property
    def fila(self) -> dict:
        """La fila (copia: mutarla no afecta a la fila de error)."""
        return dict(self._fila)

    @property
    def columnas_malas(self) -> tuple[str, ...]:
        """Columnas con el valor que no encaja."""
        return self._columnas_malas

    @property
    def motivo(self) -> str:
        """Explicación en lenguaje llano."""
        return self._motivo

    @property
    def descartada(self) -> bool:
        """Apartada a propósito (filtrada), no por un valor que no encaja."""
        return self._descartada

    def __eq__(self, otro: object) -> bool:
        return (
            isinstance(otro, FilaError)
            and self._fila == otro._fila
            and self._columnas_malas == otro._columnas_malas
            and self._motivo == otro._motivo
            and self._descartada == otro._descartada
        )

    def __repr__(self) -> str:
        return f"FilaError(fila={self._fila!r}, columnas_malas={self._columnas_malas!r})"


# Detalle fila a fila de las apartadas a propósito: se guardan las
# primeras 1.000 con su motivo concreto (el conteo total va aparte y
# es exacto); más detalle no se finge, se dice cuántas se enseñan.
LIMITE_DETALLE_DESCARTADAS = 1000


class FilaApartada:
    """Fila apartada a propósito por un paso, con su motivo concreto.

    No es una fila de error: no va a la salida de error ni se rescata;
    es la duplicada que se quitó, la que el filtro dejó fuera… Se
    guarda para poder enseñarla al tocar las apartadas, con el
    original intacto en su fuente.
    """

    def __init__(self, fila: dict, motivo: str, numero: int | None = None) -> None:
        """Crea la fila apartada.

        Args:
            fila: la fila tal cual llegó al paso (se guarda una copia).
            motivo: explicación concreta en lenguaje llano.
            numero: posición de la fila en la entrada del paso, desde 1.

        Raises:
            TypeError: si la fila no es un diccionario.
            ValueError: si el motivo está vacío o el número no vale.
        """
        if not isinstance(fila, dict):
            raise TypeError("La fila apartada debe ser un diccionario nombre→valor.")
        if not isinstance(motivo, str) or not motivo.strip():
            raise ValueError("La fila apartada necesita un motivo concreto.")
        if numero is not None and (
            isinstance(numero, bool) or not isinstance(numero, int) or numero < 1
        ):
            raise ValueError("El número de fila apartada debe ser un entero desde 1.")
        self._fila = dict(fila)
        self._motivo = motivo
        self._numero = numero

    @property
    def fila(self) -> dict:
        """La fila (copia: mutarla no afecta a la apartada)."""
        return dict(self._fila)

    @property
    def motivo(self) -> str:
        """Motivo concreto en lenguaje llano."""
        return self._motivo

    @property
    def numero(self) -> int | None:
        """Posición en la entrada del paso, desde 1, si se conoce."""
        return self._numero

    def __eq__(self, otro: object) -> bool:
        return (
            isinstance(otro, FilaApartada)
            and self._fila == otro._fila
            and self._motivo == otro._motivo
            and self._numero == otro._numero
        )

    def __repr__(self) -> str:
        return f"FilaApartada(numero={self._numero!r}, motivo={self._motivo!r})"


class ResultadoAccion:
    """Resultado de ejecutar una acción o un nodo."""

    def __init__(
        self,
        tabla: Tabla,
        filas_error: tuple[FilaError, ...] = (),
        avisos: tuple[str, ...] = (),
        descartadas: int = 0,
        detalle_descartadas: tuple[FilaApartada, ...] = (),
    ) -> None:
        """Crea el resultado.

        Args:
            tabla: tabla de la salida correcta (filas buenas).
            filas_error: filas de la salida de error.
            avisos: avisos en lenguaje llano.
            descartadas: filas descartadas a propósito (duplicadas, vacías…).
            detalle_descartadas: primeras apartadas con su motivo
                concreto, como mucho ``LIMITE_DETALLE_DESCARTADAS``;
                el conteo exacto es ``descartadas``.

        Raises:
            TypeError: si la tabla no es una ``Tabla``.
            ValueError: si las descartadas son negativas.
        """
        if not isinstance(tabla, Tabla):
            raise TypeError("El resultado necesita una Tabla.")
        if isinstance(descartadas, bool) or not isinstance(descartadas, int):
            raise TypeError("«descartadas» debe ser un número entero.")
        if descartadas < 0:
            raise ValueError("«descartadas» no puede ser negativo.")
        self._tabla = tabla
        self._filas_error = tuple(filas_error)
        self._avisos = tuple(avisos)
        self._descartadas = descartadas
        self._detalle_descartadas = tuple(detalle_descartadas)[
            :LIMITE_DETALLE_DESCARTADAS
        ]

    @property
    def detalle_descartadas(self) -> tuple[FilaApartada, ...]:
        """Primeras apartadas a propósito con su motivo concreto."""
        return self._detalle_descartadas

    @property
    def tabla(self) -> Tabla:
        """Tabla de la salida correcta."""
        return self._tabla

    @property
    def filas_error(self) -> tuple[FilaError, ...]:
        """Filas de la salida de error."""
        return self._filas_error

    @property
    def avisos(self) -> tuple[str, ...]:
        """Avisos en lenguaje llano."""
        return self._avisos

    @property
    def descartadas(self) -> int:
        """Filas descartadas a propósito."""
        return self._descartadas

    @property
    def num_errores_reales(self) -> int:
        """Filas en error de verdad, sin las descartadas a propósito.

        Lo filtrado viaja en ``filas_error`` por la salida incorrecta,
        pero contarlas como error era decir «1 en error» de la factura
        pagada que el filtro dejó fuera a propósito.
        """
        return sum(1 for error in self._filas_error if not error.descartada)

    @property
    def columnas(self) -> tuple[Columna, ...]:
        """Columnas de la tabla resultante."""
        return self._tabla.columnas

    def __repr__(self) -> str:
        return (
            f"ResultadoAccion(filas={len(self._tabla.filas)}, "
            f"filas_error={len(self._filas_error)}, descartadas={self._descartadas})"
        )


