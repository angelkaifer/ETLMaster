"""Validación del flujo del lienzo y alcance de cada nodo."""


from etlmaster.dominio.dominio import Conexion, Nodo
from etlmaster.dominio.tipos import Columna, Tabla

from .nodos import (
    FilaApartada,
    FilaError,
    ResultadoAccion,
    accion_por_id,
    existe_accion,
    tabla_errores_con_motivo,
)


class ResultadoNodo(ResultadoAccion):
    """Resultado de un nodo: el de la acción más sus columnas y su id."""

    def __init__(
        self,
        tabla: Tabla,
        filas_error: tuple[FilaError, ...] = (),
        avisos: tuple[str, ...] = (),
        descartadas: int = 0,
        nodo_id: str | None = None,
        errores_previos: int = 0,
        estado: str = "completado",
        motivo: str = "",
        filas_entrada: int = 0,
        duracion_ms: int = 0,
        reutilizado: bool = False,
        filas_salida_guardadas: int | None = None,
        filas_error_guardadas: int | None = None,
        detalle_descartadas: tuple[FilaApartada, ...] = (),
        cuentas_dentro: dict[str, dict[str, int]] | None = None,
    ) -> None:
        """Crea el resultado del nodo.

        Args:
            tabla: tabla de la salida correcta.
            filas_error: filas de la salida de error.
            avisos: avisos en lenguaje llano.
            descartadas: filas descartadas a propósito.
            nodo_id: nodo que produjo el resultado.
            errores_previos: filas apartadas en la salida de error de
                nodos anteriores que no han llegado hasta aquí.
            estado: completado, error, omitido o sin_conectar.
            motivo: explicación llana si no se completó.
            filas_entrada: filas que entraron en el nodo.
            duracion_ms: tiempo del nodo en milisegundos.
            reutilizado: si viene de un resultado vigente ya guardado.
            filas_salida_guardadas: conteo exacto de filas buenas cuando
                el resultado reutilizado se cargó sin sus filas (nadie aguas abajo
                las necesita y leer 100.000 por paso
                era el cuello al re-ejecutar sin cambios).
            filas_error_guardadas: conteo exacto de filas de error en
                ese mismo caso.
            detalle_descartadas: primeras apartadas a propósito con
                su motivo concreto (conteo exacto en ``descartadas``).
            cuentas_dentro: solo en una caja: cuentas de cada paso de
                dentro sumadas valor a valor (entraron, salieron, con
                error y descartadas), para que cada paso enseñe su
                cuenta tras ejecutar como los de fuera.
        """
        super().__init__(tabla, filas_error, avisos, descartadas, detalle_descartadas)
        self._cuentas_dentro = (
            {clave: dict(cuenta) for clave, cuenta in cuentas_dentro.items()}
            if cuentas_dentro
            else None
        )
        self._filas_salida_guardadas = filas_salida_guardadas
        self._filas_error_guardadas = filas_error_guardadas
        self._nodo_id = nodo_id
        self._errores_previos = errores_previos
        self._estado = estado
        self._motivo = motivo
        self._filas_entrada = filas_entrada
        self._duracion_ms = duracion_ms
        self._reutilizado = reutilizado

    @property
    def errores_previos(self) -> int:
        """Filas apartadas en error antes de llegar a este nodo."""
        return self._errores_previos

    @property
    def nodo_id(self) -> str | None:
        """Nodo que produjo el resultado."""
        return self._nodo_id

    @property
    def estado(self) -> str:
        """Estado del nodo: completado, error, omitido o sin_conectar."""
        return self._estado

    @property
    def motivo(self) -> str:
        """Motivo llano si el nodo no se completó."""
        return self._motivo

    @property
    def filas_entrada(self) -> int:
        """Filas que entraron en el nodo."""
        return self._filas_entrada

    @property
    def duracion_ms(self) -> int:
        """Tiempo del nodo en milisegundos."""
        return self._duracion_ms

    @property
    def reutilizado(self) -> bool:
        """Si el resultado viene de uno vigente ya guardado."""
        return self._reutilizado

    @property
    def num_filas_salida(self) -> int:
        """Filas buenas exactas, cargadas o solo contadas."""
        if self._filas_salida_guardadas is not None:
            return self._filas_salida_guardadas
        return len(self._tabla.filas)

    @property
    def num_filas_error(self) -> int:
        """Filas en error de verdad, cargadas o solo contadas.

        Las descartadas a propósito que viajan por la salida
        incorrecta (lo filtrado) no cuentan aquí: van en
        ``descartadas``, con ese único nombre en todas partes.
        """
        if self._filas_error_guardadas is not None:
            return self._filas_error_guardadas
        return self.num_errores_reales

    @property
    def cuentas_dentro(self) -> dict[str, dict[str, int]] | None:
        """Cuentas por paso de dentro si es una caja; copia, no el original."""
        if self._cuentas_dentro is None:
            return None
        return {clave: dict(cuenta) for clave, cuenta in self._cuentas_dentro.items()}

    @property
    def columnas(self) -> tuple[Columna, ...]:
        """Columnas de la tabla resultante."""
        return self._tabla.columnas

    @classmethod
    def desde_resultado(
        cls,
        resultado: ResultadoAccion,
        nodo_id: str,
        errores_previos: int = 0,
        filas_entrada: int = 0,
        duracion_ms: int = 0,
    ) -> "ResultadoNodo":
        """Envuelve el resultado de una acción como resultado de nodo.

        Args:
            resultado: resultado de la acción.
            nodo_id: nodo que lo produjo.

        Returns:
            El resultado de nodo equivalente.
        """
        return cls(
            resultado.tabla,
            resultado.filas_error,
            resultado.avisos,
            resultado.descartadas,
            nodo_id,
            errores_previos,
            filas_entrada=filas_entrada,
            duracion_ms=duracion_ms,
            detalle_descartadas=resultado.detalle_descartadas,
        )


def _entradas_admitidas(nodo: Nodo) -> int:
    """Cuántas entradas admite un nodo según su tipo y acción."""
    if nodo.tipo == "fuente":
        return 0
    if nodo.tipo == "salida":
        return 1
    accion = accion_por_id(nodo.accion or "")
    # Apilar varias tablas de una vez (12 meses no son 11 nodos):
    # el catálogo dice el máximo, con 2 como mínimo para trabajar.
    return int(accion.get("max_entradas") or accion["num_entradas"])


def _entradas_minimas(nodo: Nodo) -> int:
    """Entradas imprescindibles para que el nodo pueda trabajar."""
    if nodo.tipo == "repetir":
        return 1
    if nodo.tipo in ("fuente", "salida"):
        return _entradas_admitidas(nodo)
    return int(accion_por_id(nodo.accion or "")["num_entradas"])


def _es_puerto_caja(conexion: Conexion) -> bool:
    """Conexión de puerto declarado de una caja (entrada_N/salida_caja)."""
    return conexion.salida.startswith("entrada_") or conexion.salida == "salida_caja"


def validar_flujo(nodos: list[Nodo], conexiones: list[Conexion]) -> None:
    """Comprueba que el flujo del lienzo es coherente, nivel a nivel.

    El lienzo principal y el interior de cada caja «Repetir por cada…»
    se validan por separado: ninguna conexión cruza la pared de una
    caja salvo sus puertos declarados (``entrada_N`` hacia un paso de
    dentro y una única ``salida_caja`` desde un paso de dentro). En
    esta versión no se puede repetir dentro de otra repetición.

    Args:
        nodos: nodos del lienzo (principales y de dentro de cajas).
        conexiones: conexiones entre nodos.

    Raises:
        ValueError: en lenguaje llano si hay ids repetidos, una acción
            desconocida, una conexión a un nodo que no existe, una
            autoconexión, un ciclo, más entradas de las que admite la
            acción, dos conexiones al mismo puerto, una salida con más
            de una entrada o con el nombre vacío o repetido entre
            salidas, un nodo fuente sin fuente, una caja dentro de otra
            o una conexión que cruza la pared de una caja.
    """
    por_id: dict[str, Nodo] = {}
    for nodo in nodos:
        if nodo.id in por_id:
            raise ValueError(f"Hay dos nodos con el mismo identificador: «{nodo.id}».")
        por_id[nodo.id] = nodo
    ids_conexion: set[str] = set()
    for conexion in conexiones:
        if conexion.id in ids_conexion:
            raise ValueError(f"Hay dos conexiones con el mismo identificador: «{conexion.id}».")
        ids_conexion.add(conexion.id)

    nombres_salida: dict[str, str] = {}
    for nodo in nodos:
        if nodo.padre_id is not None:
            padre = por_id.get(nodo.padre_id)
            if padre is None or padre.tipo != "repetir":
                raise ValueError(
                    f"El paso «{nodo.nombre}» dice estar dentro de una caja "
                    "que ya no existe. Sácalo de la caja o vuelve a crearla."
                )
            if nodo.tipo == "repetir":
                raise ValueError(
                    "De momento no se puede repetir dentro de otra "
                    "repetición: saca la caja interior al lienzo principal."
                )
            if nodo.tipo != "accion":
                raise ValueError(
                    f"Dentro de «{padre.nombre}» solo puede haber pasos: "
                    f"«{nodo.nombre}» es una fuente o una salida y va fuera, "
                    "en el lienzo principal."
                )
        if nodo.tipo in ("accion", "repetir"):
            if not nodo.accion or not existe_accion(nodo.accion):
                raise ValueError(
                    f"El nodo «{nodo.nombre}» tiene una acción que no existe "
                    f"en el menú: «{nodo.accion}»."
                )
            if nodo.tipo == "repetir" and nodo.accion != "repetir_por_cada":
                raise ValueError(f"La caja «{nodo.nombre}» no es una repetición válida.")
            if nodo.tipo == "accion" and nodo.accion == "repetir_por_cada":
                raise ValueError(f"«{nodo.nombre}» es una caja de repetición, no un paso suelto.")
            if nodo.fuente_id is not None:
                raise ValueError(
                    f"El nodo de acción «{nodo.nombre}» no puede ser también una fuente."
                )
        elif nodo.tipo == "fuente":
            if not nodo.fuente_id:
                raise ValueError(f"El nodo fuente «{nodo.nombre}» no tiene fuente asignada.")
            if nodo.accion is not None:
                raise ValueError(f"El nodo fuente «{nodo.nombre}» no puede tener acción.")
        else:  # salida
            if nodo.accion is not None or nodo.fuente_id is not None:
                raise ValueError(f"El nodo salida «{nodo.nombre}» no puede tener acción ni fuente.")
            if not nodo.nombre.strip():
                raise ValueError("Pon un nombre a la salida.")
            clave = nodo.nombre.strip().casefold()
            if clave in nombres_salida:
                raise ValueError(
                    f"Ya hay una salida llamada «{nodo.nombre}». Pon un nombre "
                    "distinto a cada salida."
                )
            nombres_salida[clave] = nodo.id

    puertos_ocupados: set[tuple[str, int, bool]] = set()
    entradas_por_nodo: dict[str, int] = {}
    salidas_caja: dict[str, int] = {}
    for conexion in conexiones:
        if conexion.origen_id not in por_id:
            raise ValueError("Una conexión sale de un nodo que ya no existe.")
        if conexion.destino_id not in por_id:
            raise ValueError("Una conexión llega a un nodo que ya no existe.")
        if conexion.origen_id == conexion.destino_id:
            destino = por_id[conexion.destino_id]
            raise ValueError(f"El nodo «{destino.nombre}» no se puede conectar consigo mismo.")
        origen = por_id[conexion.origen_id]
        destino = por_id[conexion.destino_id]
        if conexion.salida.startswith("entrada_"):
            if origen.tipo != "repetir" or destino.padre_id != origen.id:
                raise ValueError(
                    "Esa conexión de entrada de caja no llega a un paso "
                    f"de dentro de «{origen.nombre}»."
                )
        elif conexion.salida == "salida_caja":
            if destino.tipo != "repetir" or origen.padre_id != destino.id:
                raise ValueError(
                    "La salida de una caja tiene que salir de un paso de "
                    f"dentro de «{destino.nombre}»."
                )
            if conexion.puerto != 0:
                raise ValueError("La salida de la caja usa siempre su puerto único.")
            salidas_caja[destino.id] = salidas_caja.get(destino.id, 0) + 1
            if salidas_caja[destino.id] > 1:
                raise ValueError(
                    f"«{destino.nombre}» ya tiene un paso de dentro como "
                    "salida de la caja: elige uno solo."
                )
            continue
        elif origen.padre_id != destino.padre_id:
            raise ValueError(
                f"La conexión de «{origen.nombre}» a «{destino.nombre}» "
                "cruza la pared de una caja: dentro y fuera solo se "
                "comunican por las entradas y la salida declaradas de la caja."
            )
        puerto = (conexion.destino_id, conexion.puerto, False)
        if puerto in puertos_ocupados:
            raise ValueError(
                f"El nodo «{destino.nombre}» ya tiene una conexión en esa "
                "entrada. Quita la anterior antes de conectar otra."
            )
        puertos_ocupados.add(puerto)
        entradas_por_nodo[conexion.destino_id] = entradas_por_nodo.get(conexion.destino_id, 0) + 1

    for nodo in nodos:
        admitidas = _entradas_admitidas(nodo)
        recibidas = entradas_por_nodo.get(nodo.id, 0)
        if nodo.tipo == "salida" and recibidas > 1:
            raise ValueError(f"La salida «{nodo.nombre}» solo puede recibir una tabla.")
        if recibidas > admitidas:
            raise ValueError(
                f"El nodo «{nodo.nombre}» admite {admitidas} entrada(s) y "
                f"tiene {recibidas} conexiones de entrada."
            )
        for conexion in conexiones:
            if (
                conexion.destino_id == nodo.id
                and conexion.salida != "salida_caja"
                and conexion.puerto >= max(admitidas, 1)
            ):
                if admitidas == 0:
                    raise ValueError(f"El nodo fuente «{nodo.nombre}» no recibe entradas.")
                raise ValueError(
                    f"El nodo «{nodo.nombre}» no tiene esa entrada: solo admite {admitidas}."
                )

    # Ciclos por nivel: los puertos de caja no son aristas del grafo.
    _comprobar_sin_ciclos(nodos, [c for c in conexiones if not _es_puerto_caja(c)], por_id)


def _comprobar_sin_ciclos(
    nodos: list[Nodo], conexiones: list[Conexion], por_id: dict[str, Nodo]
) -> None:
    """Orden topológico de Kahn; si sobran nodos, hay un ciclo."""
    grado = {nodo.id: 0 for nodo in nodos}
    salientes: dict[str, list[str]] = {nodo.id: [] for nodo in nodos}
    for conexion in conexiones:
        grado[conexion.destino_id] += 1
        salientes[conexion.origen_id].append(conexion.destino_id)
    cola = [nodo.id for nodo in nodos if grado[nodo.id] == 0]
    visitados = 0
    while cola:
        actual = cola.pop(0)
        visitados += 1
        for destino in salientes[actual]:
            grado[destino] -= 1
            if grado[destino] == 0:
                cola.append(destino)
    if visitados < len(nodos):
        en_ciclo = [por_id[nodo_id].nombre for nodo_id, g in grado.items() if g > 0]
        lista = ", ".join(f"«{nombre}»" for nombre in en_ciclo)
        raise ValueError(
            f"Hay un ciclo en el flujo ({lista}): los datos no pueden volver "
            "a un nodo anterior. Quita una de esas conexiones."
        )


def _orden_topologico(nodos: list[Nodo], conexiones: list[Conexion]) -> list[Nodo]:
    """Nodos en orden de ejecución, respetando el orden de llegada."""
    por_id = {nodo.id: nodo for nodo in nodos}
    grado = {nodo.id: 0 for nodo in nodos}
    salientes: dict[str, list[str]] = {nodo.id: [] for nodo in nodos}
    for conexion in conexiones:
        grado[conexion.destino_id] += 1
        salientes[conexion.origen_id].append(conexion.destino_id)
    cola = [nodo.id for nodo in nodos if grado[nodo.id] == 0]
    orden: list[Nodo] = []
    while cola:
        actual = cola.pop(0)
        orden.append(por_id[actual])
        for destino in salientes[actual]:
            grado[destino] -= 1
            if grado[destino] == 0:
                cola.append(destino)
    return orden


def ancestros(nodo_id: str, conexiones: list[Conexion]) -> set[str]:
    """Nodo pedido y todos los que lo alimentan, directa o indirectamente.

    Es el alcance de una ejecución parcial «hasta» ese nodo.

    Args:
        nodo_id: nodo objetivo.
        conexiones: conexiones del lienzo.

    Returns:
        Ids del nodo y de sus ancestros.
    """
    necesarios = {nodo_id}
    pendientes = [nodo_id]
    while pendientes:
        actual = pendientes.pop()
        for conexion in conexiones:
            if _es_puerto_caja(conexion):
                continue
            if conexion.destino_id == actual and conexion.origen_id not in necesarios:
                necesarios.add(conexion.origen_id)
                pendientes.append(conexion.origen_id)
    return necesarios


def descendientes(nodo_id: str, conexiones: list[Conexion]) -> set[str]:
    """Nodo pedido y todos los que se alimentan de él, directa o no.

    Es el alcance de una ejecución parcial «desde» ese nodo.

    Args:
        nodo_id: nodo objetivo.
        conexiones: conexiones del lienzo.

    Returns:
        Ids del nodo y de sus descendientes.
    """
    necesarios = {nodo_id}
    pendientes = [nodo_id]
    while pendientes:
        actual = pendientes.pop()
        for conexion in conexiones:
            if _es_puerto_caja(conexion):
                continue
            if conexion.origen_id == actual and conexion.destino_id not in necesarios:
                necesarios.add(conexion.destino_id)
                pendientes.append(conexion.destino_id)
    return necesarios


def _tabla_de_salida(resultado: ResultadoNodo, salida: str, *, con_motivo: bool = False) -> Tabla:
    """Tabla que sale de un nodo por su salida correcta o de error.

    Con ``con_motivo`` (la conexión de error llega a «Ver filas con
    errores», elección explícita en el lienzo) las filas apartadas
    llevan su motivo en una columna final visible y exportable; sin
    él, la salida de error sigue siendo la tabla tal cual, como
    siempre.
    """
    if salida == "correcta":
        return resultado.tabla
    if con_motivo:
        return tabla_errores_con_motivo(resultado.tabla.columnas, resultado.filas_error)
    return Tabla(
        resultado.tabla.columnas,
        [error.fila for error in resultado.filas_error],
    )


def _clonar_nodo(nodo: Nodo, padre_id: str | None) -> Nodo:
    """Copia de un nodo para ejecutar el interior de una caja."""
    return Nodo(
        nodo.id,
        nodo.proyecto_id,
        nodo.tipo,
        nodo.accion,
        nodo.fuente_id,
        nodo.nombre,
        dict(nodo.parametros),
        nodo.x,
        nodo.y,
        padre_id=padre_id,
    )


