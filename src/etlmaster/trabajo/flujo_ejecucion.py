"""Ejecución del flujo del lienzo, caja a caja y paso a paso."""

import time
from collections.abc import Callable

from etlmaster.dominio.dominio import Conexion, Nodo
from etlmaster.dominio.tipos import Columna, Tabla

from .flujo_validacion import (
    ResultadoNodo,
    _clonar_nodo,
    _entradas_minimas,
    _es_puerto_caja,
    _orden_topologico,
    _tabla_de_salida,
    ancestros,
    validar_flujo,
)
from .nodos import (
    LIMITE_DETALLE_DESCARTADAS,
    FilaApartada,
    FilaError,
    apilar_con_apartadas,
    cambiar_tipo_con_rescate,
    clave_grupo_repetir,
    ejecutar_accion,
    particionar,
)


def _ejecutar_caja(
    caja: Nodo,
    entradas: list[Tabla],
    puertos_entrada: list[int],
    nodos: list[Nodo],
    conexiones: list[Conexion],
    *,
    errores_previos: int,
    debe_detener: Callable[[], bool] | None,
) -> ResultadoNodo:
    """Ejecuta los pasos de dentro una vez por cada valor y junta.

    Args:
        caja: nodo ``repetir`` con ``columna`` y declaración de entradas
            en sus parámetros.
        entradas: tablas que llegan a la caja, en orden de puerto.
        puertos_entrada: puerto externo de cada tabla de ``entradas``.
        nodos: todos los nodos del flujo (para localizar los de dentro).
        conexiones: todas las conexiones (puertos e internas).
        errores_previos: apartadas anteriores a la caja.
        debe_detener: se consulta entre valores, nunca a mitad de uno.

    Returns:
        Tabla juntada en orden estable (valores por primera aparición,
        filas en su orden dentro de cada valor), apartadas de dentro
        con su procedencia (valor y paso) y estado ``completado``,
        ``parcial`` si algún valor no pudo completarse y los demás sí,
        o ``error`` si no se completó ninguno o la caja no está
        configurada. Nunca un parcial disfrazado de bueno.
    """
    parametros = caja.parametros
    columna = str(parametros.get("columna") or "").strip()
    filas_entrada = sum(len(entrada.filas) for entrada in entradas)
    # Descartadas de dentro acumuladas: también cuentan si la caja
    # luego falla (columnas que no juntan, ningún valor completa).
    descartadas_acumuladas = [0]
    detalle_acumulado: list[FilaApartada] = []
    # Cuentas de cada paso de dentro, sumadas valor a valor: el paso
    # no guarda resultado propio y sin esto, tras ejecutar, su panel
    # no puede enseñar su cuenta como los pasos de fuera.
    cuentas_dentro: dict[str, dict[str, int]] = {}

    def fallo(motivo: str) -> ResultadoNodo:
        return ResultadoNodo(
            Tabla(),
            (),
            (motivo,),
            descartadas_acumuladas[0],
            caja.id,
            errores_previos,
            estado="error",
            motivo=motivo,
            filas_entrada=filas_entrada,
            detalle_descartadas=tuple(detalle_acumulado),
        )

    if not columna:
        return fallo(
            f"«{caja.nombre}» todavía no puede trabajar: elige la columna "
            "por la que repetir (cliente, portal, obra…)."
        )
    hijos = [nodo for nodo in nodos if nodo.padre_id == caja.id]
    if not hijos:
        return fallo(
            f"«{caja.nombre}» todavía no puede trabajar: abre la caja y "
            "pon dentro los pasos que se repiten."
        )
    salida_desde = next(
        (
            conexion.origen_id
            for conexion in conexiones
            if conexion.destino_id == caja.id and conexion.salida == "salida_caja"
        ),
        None,
    )
    if salida_desde is None:
        return fallo(
            f"«{caja.nombre}» todavía no puede trabajar: elige de qué paso "
            "de dentro sale el resultado de la caja."
        )
    puertos_internos: dict[int, list[Conexion]] = {}
    for conexion in conexiones:
        if conexion.origen_id == caja.id and conexion.salida.startswith("entrada_"):
            puertos_internos.setdefault(int(conexion.salida.split("_")[1]), []).append(conexion)
    declaradas = parametros.get("entradas")
    if not isinstance(declaradas, list):
        declaradas = []

    def declaracion(puerto: int) -> dict:
        if puerto < len(declaradas) and isinstance(declaradas[puerto], dict):
            return declaradas[puerto]
        return {}

    # Reparto: una sola regla de clave, la de conciliar por grupo. Las
    # filas sin valor forman su grupo visible, nunca desaparecen.
    orden_valores: list[tuple[str, object]] = []
    etiquetas: dict[tuple[str, object], str] = {}
    crudos: dict[tuple[str, object], object] = {}
    repartos: dict[int, dict[tuple[str, object], list[dict]]] = {}
    hay_repartida = False
    for tabla, puerto in zip(entradas, puertos_entrada, strict=True):
        decl = declaracion(puerto)
        if decl.get("modo") == "compartida":
            continue
        hay_repartida = True
        columna_tabla = str(decl.get("columna") or columna)
        if columna_tabla not in {c.nombre for c in tabla.columnas}:
            return fallo(
                f"«{caja.nombre}» todavía no puede trabajar: la tabla que "
                f"entra por la entrada {puerto + 1} no tiene la columna "
                f"«{columna_tabla}» por la que repartir."
            )
        reparto: dict[tuple[str, object], list[dict]] = {}
        for fila in tabla.filas:
            clave = clave_grupo_repetir(fila.get(columna_tabla))
            if clave not in etiquetas:
                orden_valores.append(clave)
                crudo = fila.get(columna_tabla)
                crudos[clave] = crudo
                etiquetas[clave] = f"(sin {columna})" if clave[0] == "sin_valor" else str(crudo)
            reparto.setdefault(clave, []).append(fila)
        repartos[puerto] = reparto
    if not hay_repartida:
        return fallo(
            f"«{caja.nombre}» todavía no puede trabajar: al menos una "
            "tabla tiene que entrar repartida por la columna; si todas "
            "son compartidas no hay valores por los que repetir."
        )
    for puerto in puertos_entrada:
        if puerto not in puertos_internos:
            return fallo(
                f"«{caja.nombre}» todavía no puede trabajar: la tabla de "
                f"la entrada {puerto + 1} no llega a ningún paso de dentro. "
                "Abre la caja y di a qué paso llega."
            )
    for puerto in puertos_internos:
        if puerto not in puertos_entrada:
            return fallo(
                f"«{caja.nombre}» todavía no puede trabajar: dentro se "
                f"espera una tabla por la entrada {puerto + 1} y fuera no "
                "hay ninguna conectada a la caja por ahí."
            )

    internas = [
        conexion
        for conexion in conexiones
        if conexion.origen_id in {hijo.id for hijo in hijos}
        and conexion.destino_id in {hijo.id for hijo in hijos}
    ]
    # Apartadas terminales: las que otro paso de dentro no consume ya
    # (rescate de «Cambiar el tipo», apilar o rama de error), para no
    # contar dos veces ni contar las rescatadas.
    por_id_hijo = {hijo.id: hijo for hijo in hijos}
    consumen_error: set[str] = set()
    for conexion in internas:
        destino = por_id_hijo[conexion.destino_id]
        if conexion.salida == "error" or destino.accion in ("cambiar_tipo", "apilar"):
            consumen_error.add(conexion.origen_id)

    tipo_columna = next(
        (
            c.tipo
            for tabla, puerto in zip(entradas, puertos_entrada, strict=True)
            if declaracion(puerto).get("modo") != "compartida"
            for c in tabla.columnas
            if c.nombre == str(declaracion(puerto).get("columna") or columna)
        ),
        "texto",
    )

    valores = orden_valores or [("sin_valores", None)]
    juntadas: list[dict] = []
    columnas_junta: tuple[Columna, ...] | None = None
    apartadas: list[FilaError] = []
    apartadas_por_valor: dict[str, int] = {}
    avisos: list[str] = []
    fallidos: list[tuple[str, str]] = []
    completados = 0
    detenido = False
    for clave in valores:
        etiqueta = etiquetas.get(clave, "(sin valores)")
        if debe_detener is not None and debe_detener():
            detenido = True
            fallidos.append((etiqueta, "ejecución detenida"))
            continue
        nodos_dentro: list[Nodo] = [_clonar_nodo(hijo, None) for hijo in hijos]
        conexiones_dentro: list[Conexion] = list(internas)
        directas: dict[str, Tabla] = {}
        for tabla, puerto in zip(entradas, puertos_entrada, strict=True):
            decl = declaracion(puerto)
            if decl.get("modo") == "compartida":
                subtabla = tabla
            else:
                subtabla = Tabla(tabla.columnas, repartos.get(puerto, {}).get(clave, []))
            for conexion in puertos_internos.get(puerto, []):
                id_entrada = f"__entrada_{caja.id}_{puerto}_{conexion.destino_id}_{conexion.puerto}"
                nodos_dentro.append(
                    Nodo(
                        id_entrada,
                        caja.proyecto_id,
                        "fuente",
                        None,
                        id_entrada,
                        f"Entrada {puerto + 1} de la caja",
                        {},
                        0,
                        0,
                    )
                )
                conexiones_dentro.append(
                    Conexion(
                        f"__conexion_{id_entrada}",
                        caja.proyecto_id,
                        id_entrada,
                        conexion.destino_id,
                        "correcta",
                        conexion.puerto,
                    )
                )
                directas[id_entrada] = subtabla
        resultados = ejecutar_flujo(
            nodos_dentro,
            conexiones_dentro,
            {},
            _directas=directas,
        )
        # Descartadas de TODOS los pasos de dentro, no solo del que
        # da la salida: un «quitar duplicados» intermedio descarta
        # filas de verdad y la cuenta de la caja debe decirlo,
        # también si este valor luego no completa.
        for hijo in hijos:
            resultado_hijo = resultados.get(hijo.id)
            if resultado_hijo is not None:
                cuenta = cuentas_dentro.setdefault(
                    hijo.id,
                    {
                        "filas_entrada": 0,
                        "filas_salida": 0,
                        "filas_error": 0,
                        "descartadas": 0,
                    },
                )
                cuenta["filas_entrada"] += resultado_hijo.filas_entrada
                cuenta["filas_salida"] += resultado_hijo.num_filas_salida
                cuenta["filas_error"] += resultado_hijo.num_filas_error
                cuenta["descartadas"] += resultado_hijo.descartadas
                descartadas_acumuladas[0] += resultado_hijo.descartadas
                for apartada in resultado_hijo.detalle_descartadas:
                    if len(detalle_acumulado) >= LIMITE_DETALLE_DESCARTADAS:
                        break
                    detalle_acumulado.append(
                        FilaApartada(
                            apartada.fila,
                            f"{etiqueta} · paso «{hijo.nombre}»: {apartada.motivo}",
                            apartada.numero,
                        )
                    )
        # Apartadas de dentro con procedencia, también si el valor falla.
        for hijo in hijos:
            resultado_hijo = resultados.get(hijo.id)
            if (
                resultado_hijo is None
                or hijo.id in consumen_error
                or not resultado_hijo.filas_error
            ):
                continue
            for error in resultado_hijo.filas_error:
                fila = dict(error.fila)
                if columna not in fila:
                    fila[columna] = crudos.get(clave)
                apartadas.append(
                    FilaError(
                        fila,
                        error.columnas_malas,
                        f"{etiqueta} · paso «{hijo.nombre}»: {error.motivo}",
                        error.descartada,
                    )
                )
                apartadas_por_valor[etiqueta] = apartadas_por_valor.get(etiqueta, 0) + 1
        resultado_salida = resultados.get(salida_desde)
        if resultado_salida is None or resultado_salida.estado not in (
            "completado",
            "parcial",
        ):
            motivo = (
                resultado_salida.motivo
                if resultado_salida is not None and resultado_salida.motivo
                else "no se completó"
            )
            fallidos.append((etiqueta, motivo))
            continue
        tabla_valor = resultado_salida.tabla
        columnas_valor = list(tabla_valor.columnas)
        filas_valor = [dict(fila) for fila in tabla_valor.filas]
        if columna not in {c.nombre for c in columnas_valor}:
            # La rama quitó la columna de repetición: se repone, es la
            # identidad de cada fila juntada.
            columnas_valor.insert(0, Columna(columna, tipo_columna))
            for fila in filas_valor:
                fila[columna] = crudos.get(clave)
        elif crudos.get(clave) is not None:
            # La rama la dejó vacía en alguna fila (p. ej. solo-banco al
            # conciliar): la identidad del valor manda.
            for fila in filas_valor:
                if fila.get(columna) is None or fila.get(columna) == "":
                    fila[columna] = crudos.get(clave)
        if columnas_junta is None:
            columnas_junta = tuple(columnas_valor)
        elif [(c.nombre, c.tipo) for c in columnas_valor] != [
            (c.nombre, c.tipo) for c in columnas_junta
        ]:
            return fallo(
                f"«{caja.nombre}» no puede juntar los resultados: para "
                f"«{etiqueta}» salen las columnas "
                f"{', '.join(c.nombre for c in columnas_valor)} y para los "
                f"anteriores {', '.join(c.nombre for c in columnas_junta)}. "
                "Todos los valores tienen que producir las mismas columnas "
                "y tipos; no se junta a medias."
            )
        juntadas.extend(filas_valor)
        completados += 1

    total_valores = len(orden_valores)
    if len(orden_valores) > 500:
        avisos.append(
            f"«{columna}» tiene {len(orden_valores)} valores distintos: "
            "los pasos de dentro se han hecho una vez por cada uno. Si "
            "querías repetir por algo con menos valores (cliente, "
            "portal, obra), revisa la columna elegida."
        )
    if apartadas:
        detalle = ", ".join(
            f"{etiqueta} ({numero})" for etiqueta, numero in list(apartadas_por_valor.items())[:6]
        )
        if len(apartadas_por_valor) > 6:
            detalle += f" y {len(apartadas_por_valor) - 6} valores más"
        avisos.append(f"{len(apartadas)} fila(s) apartadas dentro de la caja: {detalle}.")
    if not orden_valores:
        avisos.append(
            f"Sin filas que repartir por «{columna}»: la caja sale vacía "
            "con las columnas que producirían sus pasos."
        )
    if completados == 0:
        motivos = "; ".join(f"«{etiqueta}»: {motivo}" for etiqueta, motivo in fallidos[:4])
        return fallo(
            f"«{caja.nombre}» no se ha completado para ningún valor de «{columna}». {motivos}"
        )
    if fallidos:
        detalle_fallos = "; ".join(f"«{etiqueta}»: {motivo}" for etiqueta, motivo in fallidos[:4])
        if len(fallidos) > 4:
            detalle_fallos += f"; y {len(fallidos) - 4} valores más"
        motivo_parcial = (
            f"Completado para {completados} de {total_valores} valores de "
            f"«{columna}»: la tabla juntada lleva solo los completados. "
            f"No se completó para {detalle_fallos}."
        )
        avisos.append(motivo_parcial)
        estado = "parcial"
    else:
        motivo_parcial = ""
        estado = "completado"
        if total_valores:
            avisos.append(
                f"Repetido por cada valor de «{columna}»: {total_valores} "
                f"valores, {len(juntadas)} filas juntadas."
            )
    if detenido:
        avisos.append("Ejecución detenida entre valores de la caja.")
    return ResultadoNodo(
        Tabla(columnas_junta or (), juntadas),
        tuple(apartadas),
        tuple(avisos),
        descartadas_acumuladas[0],
        caja.id,
        errores_previos,
        estado=estado,
        motivo=motivo_parcial,
        filas_entrada=filas_entrada,
        detalle_descartadas=tuple(detalle_acumulado),
        cuentas_dentro=cuentas_dentro or None,
    )


_PREFIJO_RECONCILIADO = "Cuentas reconciliadas:"


def _aviso_reconciliado_comprobacion(
    llegaron: int,
    apartadas: int,
    columnas_malas: list[str],
) -> str:
    """Resumen reconciliado de una comprobación con apartadas previas.

    Las cuentas de «Comprobar datos»/«Comprobar calidad» hablan de
    las filas que les llegaron; sin este resumen, las apartadas en la
    llegada quedaban invisibles al exportar la salida principal.
    """
    total = llegaron + apartadas
    por = (
        " por " + ", ".join(f"«{columna}»" for columna in columnas_malas)
        if columnas_malas
        else ""
    )
    return (
        f"{_PREFIJO_RECONCILIADO} entraron {total} "
        f"{'fila' if total == 1 else 'filas'} en total hasta aquí; "
        f"{llegaron} "
        f"{'llegó' if llegaron == 1 else 'llegaron'} a esta "
        f"comprobación y {apartadas} "
        f"{'quedó apartada' if apartadas == 1 else 'quedaron apartadas'} "
        f"en pasos anteriores{por} y no "
        f"{'está' if apartadas == 1 else 'están'} en este resultado ni "
        "en lo que exportes desde aquí. Recógelas conectando el paso "
        "donde se apartaron a «Ver filas con errores» si las necesitas."
    )


def _reconciliar_errores_previos(
    resultados: dict[str, ResultadoNodo],
    orden: list[Nodo],
    entradas_de: dict[str, dict[int, Conexion]],
    por_id: dict[str, Nodo],
) -> None:
    """Recuenta las apartadas previas por procedencia, sin duplicar.

    En un diamante (una fuente alimenta dos ramas que luego se unen)
    la fila apartada en la fuente llegaba a la unión por las dos
    ramas y se contaba dos veces: el aviso decía 2 filas que no
    pasaron cuando solo era 1. Cada apartada tiene identidad (nodo
    que la apartó y su posición) y las previas de un nodo son la
    unión de las de sus entradas, no la suma.
    """
    previos_de: dict[str, set[tuple[str, int]]] = {}
    propios_de: dict[str, set[tuple[str, int]]] = {}

    def cuenta_errores(resultado: ResultadoNodo) -> int:
        # Solo errores de verdad: lo descartado a propósito (filtrado)
        # no es una apartada previa «en error» del paso siguiente.
        return resultado.num_filas_error

    def indices_errores(resultado: ResultadoNodo) -> list[int]:
        if resultado._filas_error_guardadas is not None:
            return list(range(resultado._filas_error_guardadas))
        return [
            indice
            for indice, error in enumerate(resultado.filas_error)
            if not error.descartada
        ]

    def calcular(nodo_id: str, en_curso: frozenset[str] = frozenset()) -> None:
        if nodo_id in previos_de or nodo_id in en_curso:
            return
        nodo = por_id.get(nodo_id)
        resultado = resultados.get(nodo_id)
        if nodo is None or resultado is None:
            previos_de[nodo_id] = set()
            propios_de[nodo_id] = set()
            return
        conexiones_entrada = entradas_de.get(nodo_id, {})
        for conexion in conexiones_entrada.values():
            if conexion.origen_id in resultados:
                calcular(conexion.origen_id, en_curso | {nodo_id})
        propios = {(nodo_id, indice) for indice in indices_errores(resultado)}
        if nodo.tipo == "fuente" or resultado.estado in ("omitido", "sin_conectar"):
            previos_de[nodo_id] = set()
            propios_de[nodo_id] = propios
            resultado._errores_previos = 0
            return
        if nodo.tipo == "salida" and conexiones_entrada:
            conexion = conexiones_entrada[sorted(conexiones_entrada)[0]]
            previos_de[nodo_id] = set(previos_de.get(conexion.origen_id, set()))
            propios_de[nodo_id] = (
                set(propios_de.get(conexion.origen_id, set()))
                if conexion.salida == "correcta"
                else set()
            )
            resultado._errores_previos = len(previos_de[nodo_id])
            # La salida hereda el resumen reconciliado de la
            # comprobación aguas arriba: exportarla no deja filas
            # invisibles sin aviso. Sin comprobación, la salida sigue
            # sin mencionar las que no pasaron.
            if conexion.salida == "correcta":
                origen = resultados.get(conexion.origen_id)
                reconciliado = next(
                    (
                        aviso
                        for aviso in (origen.avisos if origen else ())
                        if aviso.startswith(_PREFIJO_RECONCILIADO)
                    ),
                    None,
                )
                if reconciliado and reconciliado not in resultado.avisos:
                    resultado._avisos = tuple(resultado.avisos) + (reconciliado,)
            return
        conexion_unica = conexiones_entrada.get(0)
        rescata = (
            nodo.accion == "cambiar_tipo"
            and conexion_unica is not None
            and conexion_unica.salida == "correcta"
        )
        apila = nodo.accion == "apilar"
        previos: set[tuple[str, int]] = set()
        apartadas_entradas: set[tuple[str, int]] = set()
        for conexion in conexiones_entrada.values():
            previos |= previos_de.get(conexion.origen_id, set())
            if conexion.salida == "correcta":
                apartadas_entradas |= propios_de.get(conexion.origen_id, set())
                if not rescata and not apila:
                    previos |= propios_de.get(conexion.origen_id, set())
        if not conexiones_entrada and resultado.errores_previos:
            # Reutilizado sin sus entradas en esta pasada: no se sabe
            # de qué nodos venían; se conservan como propias de él.
            previos = {(nodo_id, -1 - indice) for indice in range(resultado.errores_previos)}
        previos_de[nodo_id] = previos
        if rescata and conexion_unica is not None:
            # Las que siguen apartadas tras el rescate son las mismas
            # filas: conservan su identidad para no contarlas dos
            # veces si otra rama también las trae como previas.
            heredadas = sorted(propios_de.get(conexion_unica.origen_id, set()))
            reutilizadas = set(heredadas[: cuenta_errores(resultado)])
            nuevas = {
                (nodo_id, indice) for indice in range(cuenta_errores(resultado) - len(reutilizadas))
            }
            propios_de[nodo_id] = reutilizadas | nuevas
        elif apila:
            nuevas_cuenta = max(0, cuenta_errores(resultado) - len(apartadas_entradas))
            propios_de[nodo_id] = apartadas_entradas | {
                (nodo_id, indice) for indice in range(nuevas_cuenta)
            }
        else:
            propios_de[nodo_id] = propios
        resultado._errores_previos = len(previos)
        if nodo.accion in ("comprobar_datos", "comprobar_calidad") and previos:
            columnas_malas: list[str] = []
            for origen_id, indice in sorted(previos):
                origen = resultados.get(origen_id)
                if origen is None or not 0 <= indice < len(origen.filas_error):
                    continue
                for columna in origen.filas_error[indice].columnas_malas:
                    if columna not in columnas_malas:
                        columnas_malas.append(columna)
            reconciliado = _aviso_reconciliado_comprobacion(
                resultado.filas_entrada, len(previos), columnas_malas
            )
            resultado._avisos = tuple(
                aviso
                for aviso in resultado.avisos
                if not aviso.startswith(_PREFIJO_RECONCILIADO)
            ) + (reconciliado,)

    for nodo in orden:
        calcular(nodo.id)


def ejecutar_flujo(
    nodos: list[Nodo],
    conexiones: list[Conexion],
    tablas_fuente: dict[str, Tabla],
    hasta_nodo_id: str | None = None,
    *,
    solo_nodos: set[str] | None = None,
    reutilizables: dict[str, ResultadoNodo] | None = None,
    al_empezar_paso: Callable[[Nodo, int, int], None] | None = None,
    al_terminar_paso: Callable[[Nodo, ResultadoNodo, int, int], None] | None = None,
    debe_detener: Callable[[], bool] | None = None,
    _directas: dict[str, Tabla] | None = None,
) -> dict[str, ResultadoNodo]:
    """Ejecuta el flujo en orden topológico, con memo por nodo.

    Args:
        nodos: nodos del lienzo.
        conexiones: conexiones entre nodos.
        tablas_fuente: tabla en bruto de cada fuente, por id de fuente.
        hasta_nodo_id: si se da, solo se ejecuta ese nodo y los que lo
            alimentan (para la muestra de preparación).
        solo_nodos: alcance cerrado de una ejecución parcial (p. ej. el
            nodo objetivo y sus descendientes, para ejecutar «desde»
            él). Solo se ejecutan esos nodos y el progreso total es el
            tamaño del alcance. Las entradas que llegan desde fuera del
            alcance se toman de ``reutilizables``; si alguna no está
            ahí, el paso que la necesita queda ``omitido`` con el
            motivo, nunca con datos inventados. No se puede combinar
            con ``hasta_nodo_id``.
        reutilizables: resultados vigentes ya guardados por id de nodo;
            se usan tal cual sin recalcular el paso. También alimentan
            las entradas externas al alcance de ``solo_nodos``.
        al_empezar_paso: aviso de progreso (nodo, paso, total) antes de
            cada paso.
        al_terminar_paso: aviso de progreso (nodo, resultado, paso,
            total) tras cada paso.
        debe_detener: si devuelve ``True`` entre pasos, la ejecución se
            detiene y los pasos que faltan quedan ``omitido`` con el
            motivo «Ejecución detenida», nunca como resultado bueno.

    Returns:
        Resultado por id de nodo del alcance ejecutado, con estado por
        paso. Un nodo sin entrada conectada queda ``sin_conectar``; un
        nodo que falla queda ``error`` con el motivo en llano y sus
        dependientes ``omitido``; las demás ramas siguen. La entrada de
        un nodo es la salida correcta o de error de su predecesor según
        la conexión. El nodo salida pasa su entrada tal cual.

    Raises:
        ValueError: si el flujo no es válido (ver ``validar_flujo``), si
            el nodo pedido no existe o si se piden dos alcances a la vez.
    """
    validar_flujo(nodos, conexiones)
    por_id = {nodo.id: nodo for nodo in nodos}
    # La caja se ejecuta entera: pedir un paso de dentro equivale a
    # pedir su caja; no se ejecuta un paso suelto de dentro.
    if hasta_nodo_id is not None and hasta_nodo_id in por_id:
        hasta_nodo_id = por_id[hasta_nodo_id].padre_id or hasta_nodo_id
    if solo_nodos is not None:
        solo_nodos = {
            (por_id[nodo_id].padre_id or nodo_id) if nodo_id in por_id else nodo_id
            for nodo_id in solo_nodos
        }
    principales = [nodo for nodo in nodos if nodo.padre_id is None]
    ids_principales = {nodo.id for nodo in principales}
    conexiones_principales = [
        conexion
        for conexion in conexiones
        if conexion.origen_id in ids_principales
        and conexion.destino_id in ids_principales
        and not _es_puerto_caja(conexion)
    ]
    if hasta_nodo_id is not None and solo_nodos is not None:
        raise ValueError(
            "Elige un solo alcance: ejecutar hasta un paso o un conjunto "
            "de pasos, no los dos a la vez."
        )
    if hasta_nodo_id is not None:
        if hasta_nodo_id not in por_id:
            raise ValueError("Ese nodo ya no existe en el lienzo.")
        necesarios = ancestros(hasta_nodo_id, conexiones_principales)
    elif solo_nodos is not None:
        if not solo_nodos <= {nodo.id for nodo in principales}:
            raise ValueError("Ese nodo ya no existe en el lienzo.")
        necesarios = set(solo_nodos)
    else:
        necesarios = {nodo.id for nodo in principales}
    entradas_de: dict[str, dict[int, Conexion]] = {}
    for conexion in conexiones_principales:
        entradas_de.setdefault(conexion.destino_id, {})[conexion.puerto] = conexion
    reutilizables = reutilizables or {}
    orden = [
        nodo
        for nodo in _orden_topologico(principales, conexiones_principales)
        if nodo.id in necesarios
    ]
    total = len(orden)
    # Las entradas desde fuera del alcance (ejecución «desde») se toman
    # del resultado guardado vigente que trae reutilizables; esos nodos
    # no se ejecutan ni salen en el resultado devuelto.
    resultados: dict[str, ResultadoNodo] = {
        nodo_id: resultado
        for nodo_id, resultado in reutilizables.items()
        if nodo_id not in necesarios and nodo_id in por_id
    }
    detenido = False
    for indice, nodo in enumerate(orden, start=1):
        if al_empezar_paso is not None:
            al_empezar_paso(nodo, indice, total)
        inicio = time.perf_counter()
        if not detenido and debe_detener is not None and debe_detener():
            detenido = True
        if detenido:
            resultado = ResultadoNodo(
                Tabla(),
                (),
                ("Ejecución detenida antes de este paso.",),
                0,
                nodo.id,
                estado="omitido",
                motivo="Ejecución detenida antes de este paso.",
            )
            resultados[nodo.id] = resultado
            if al_terminar_paso is not None:
                al_terminar_paso(nodo, resultado, indice, total)
            continue
        if nodo.id in reutilizables:
            guardado = reutilizables[nodo.id]
            resultado = ResultadoNodo(
                guardado.tabla,
                guardado.filas_error,
                guardado.avisos,
                guardado.descartadas,
                nodo.id,
                guardado.errores_previos,
                estado=guardado.estado
                if guardado.estado in ("completado", "parcial")
                else "completado",
                motivo=guardado.motivo,
                filas_entrada=guardado.filas_entrada,
                duracion_ms=0,
                reutilizado=True,
                filas_salida_guardadas=guardado._filas_salida_guardadas,
                filas_error_guardadas=guardado._filas_error_guardadas,
                detalle_descartadas=guardado.detalle_descartadas,
            )
            resultados[nodo.id] = resultado
            if al_terminar_paso is not None:
                al_terminar_paso(nodo, resultado, indice, total)
            continue
        if nodo.tipo == "fuente":
            if _directas is not None and nodo.id in _directas:
                # Entrada interna de caja: la tabla ya viene juzgada por
                # el nivel principal; dentro se trabaja tal cual llega.
                tabla_directa = _directas[nodo.id]
                resultado = ResultadoNodo(
                    tabla_directa,
                    (),
                    (),
                    0,
                    nodo.id,
                    filas_entrada=len(tabla_directa.filas),
                    duracion_ms=int((time.perf_counter() - inicio) * 1000),
                )
                resultados[nodo.id] = resultado
                if al_terminar_paso is not None:
                    al_terminar_paso(nodo, resultado, indice, total)
                continue
            tabla = tablas_fuente.get(nodo.fuente_id or "")
            if tabla is None:
                resultado = ResultadoNodo(
                    Tabla(),
                    (),
                    ("Esta fuente todavía no tiene datos cargados.",),
                    0,
                    nodo.id,
                    estado="error",
                    motivo="Esta fuente todavía no tiene datos cargados.",
                )
            else:
                # La fuente también particiona: buenas a correcta, malas a error.
                resultado = ResultadoNodo.desde_resultado(
                    particionar(tabla),
                    nodo.id,
                    filas_entrada=len(tabla.filas),
                    duracion_ms=int((time.perf_counter() - inicio) * 1000),
                )
            resultados[nodo.id] = resultado
            if al_terminar_paso is not None:
                al_terminar_paso(nodo, resultado, indice, total)
            continue

        minimas = _entradas_minimas(nodo)
        conexiones_entrada = entradas_de.get(nodo.id, {})
        puertos = sorted(conexiones_entrada)
        if len(puertos) < minimas or any(
            puerto not in conexiones_entrada for puerto in range(minimas)
        ):
            if minimas == 2 and conexiones_entrada:
                aviso = (
                    "Conecta este nodo: le falta una de las dos tablas de "
                    "entrada para poder trabajar."
                )
            else:
                aviso = "Conecta este nodo a una tabla para ver el resultado."
            resultado = ResultadoNodo(
                Tabla(), (), (aviso,), 0, nodo.id, estado="sin_conectar", motivo=aviso
            )
            resultados[nodo.id] = resultado
            if al_terminar_paso is not None:
                al_terminar_paso(nodo, resultado, indice, total)
            continue

        # Una rama que falló no alimenta a sus dependientes: quedan
        # omitidos con el motivo, y las demás ramas siguen su camino.
        # Una entrada desde fuera del alcance sin resultado guardado
        # vigente tampoco alimenta: omitido, nunca datos inventados.
        sin_resultado = [
            por_id[conexiones_entrada[puerto].origen_id]
            for puerto in puertos
            if conexiones_entrada[puerto].origen_id not in resultados
        ]
        fallidos = [
            por_id[conexiones_entrada[puerto].origen_id]
            for puerto in puertos
            if conexiones_entrada[puerto].origen_id in resultados
            and resultados[conexiones_entrada[puerto].origen_id].estado
            not in ("completado", "parcial")
        ]
        if sin_resultado or fallidos:
            if sin_resultado:
                nombres = ", ".join(f"«{previo.nombre}»" for previo in sin_resultado)
                motivo = (
                    f"No se ejecutó porque {nombres} no está en este alcance "
                    "y no hay un resultado guardado al día que reutilizar."
                )
            else:
                nombres = ", ".join(f"«{fallido.nombre}»" for fallido in fallidos)
                motivo = f"No se ejecutó porque {nombres} no se completó."
            resultado = ResultadoNodo(
                Tabla(), (), (motivo,), 0, nodo.id, estado="omitido", motivo=motivo
            )
            resultados[nodo.id] = resultado
            if al_terminar_paso is not None:
                al_terminar_paso(nodo, resultado, indice, total)
            continue

        entradas: list[Tabla] = []
        for puerto in puertos:
            conexion = conexiones_entrada[puerto]
            tabla_entrada = _tabla_de_salida(
                resultados[conexion.origen_id],
                conexion.salida,
                con_motivo=(
                    nodo.accion == "ver_filas_con_errores" and conexion.salida == "error"
                ),
            )
            if conexion.modo == "repartir":
                # Repartir por turnos entre los destinos de esta
                # misma salida: fila 1 al primero, fila 2 al
                # segundo, fila 3 al primero…
                hermanas = [
                    c for c in conexiones
                    if c.origen_id == conexion.origen_id
                    and c.salida == conexion.salida
                    and c.modo == "repartir"
                ]
                turno = hermanas.index(conexion)
                tabla_entrada = tabla_entrada.con_filas(
                    list(tabla_entrada.filas[turno::len(hermanas)]))
            entradas.append(tabla_entrada)
        filas_entrada = sum(len(entrada.filas) for entrada in entradas)

        if nodo.tipo == "salida":
            conexion = conexiones_entrada[0]
            previo = resultados[conexion.origen_id]
            if conexion.salida == "correcta":
                # Pasa tal cual la tabla buena y las apartadas del
                # predecesor viajan con ella, pero la salida no aparta
                # nada: las descartadas son del paso que las descartó
                # y heredadas aquí descuadraban su cuenta («entraron
                # 5, salieron 5, 1 descartadas»).
                resultado = ResultadoNodo(
                    entradas[0],
                    previo.filas_error,
                    previo.avisos,
                    0,
                    nodo.id,
                    previo.errores_previos,
                    estado=previo.estado
                    if previo.estado in ("completado", "parcial")
                    else "completado",
                    motivo=previo.motivo,
                    filas_entrada=filas_entrada,
                    duracion_ms=int((time.perf_counter() - inicio) * 1000),
                )
            else:
                resultado = ResultadoNodo(
                    entradas[0],
                    (),
                    previo.avisos,
                    0,
                    nodo.id,
                    previo.errores_previos,
                    filas_entrada=filas_entrada,
                    duracion_ms=int((time.perf_counter() - inicio) * 1000),
                )
            resultados[nodo.id] = resultado
            if al_terminar_paso is not None:
                al_terminar_paso(nodo, resultado, indice, total)
            continue

        if nodo.tipo == "repetir":
            errores_previos_caja = 0
            for puerto in puertos:
                conexion = conexiones_entrada[puerto]
                previo = resultados[conexion.origen_id]
                errores_previos_caja += previo.errores_previos
                if conexion.salida == "correcta":
                    errores_previos_caja += previo.num_filas_error
            resultado = _ejecutar_caja(
                nodo,
                entradas,
                puertos,
                nodos,
                conexiones,
                errores_previos=errores_previos_caja,
                debe_detener=debe_detener,
            )
            resultado._duracion_ms = int((time.perf_counter() - inicio) * 1000)
            resultados[nodo.id] = resultado
            if al_terminar_paso is not None:
                al_terminar_paso(nodo, resultado, indice, total)
            continue

        # Las filas apartadas en error en nodos anteriores no llegan aquí:
        # se cuentan para avisar en el panel, no se pierden en silencio.
        # Excepción: «Cambiar el tipo» sobre la rama buena recibe también
        # las apartadas del paso anterior y rescata las que con el tipo
        # nuevo ya encajan (seguir el consejo de la app no pierde filas);
        # las que no, quedan en su propia salida de error, así que ya no
        # cuentan como previas.
        conexion_unica = conexiones_entrada.get(0)
        rescata = (
            nodo.accion == "cambiar_tipo"
            and conexion_unica is not None
            and conexion_unica.salida == "correcta"
        )
        # Apilar lleva las apartadas de cada entrada a su propia salida
        # de error: limpiar una sola vez sobre la junta las rescata.
        apila = nodo.accion == "apilar"
        errores_previos = 0
        for puerto in puertos:
            conexion = conexiones_entrada[puerto]
            previo = resultados[conexion.origen_id]
            errores_previos += previo.errores_previos
            if conexion.salida == "correcta" and not rescata and not apila:
                errores_previos += previo.num_filas_error
        if rescata and conexion_unica is not None:
            filas_entrada += len(resultados[conexion_unica.origen_id].filas_error)
        if apila:
            filas_entrada += sum(
                len(resultados[conexiones_entrada[puerto].origen_id].filas_error)
                for puerto in puertos
                if conexiones_entrada[puerto].salida == "correcta"
            )
        try:
            if rescata and conexion_unica is not None:
                resultado_accion = cambiar_tipo_con_rescate(
                    nodo.parametros,
                    entradas[0],
                    resultados[conexion_unica.origen_id].filas_error,
                )
            elif apila:
                resultado_accion = apilar_con_apartadas(
                    nodo.parametros,
                    entradas,
                    [
                        resultados[conexiones_entrada[puerto].origen_id].filas_error
                        if conexiones_entrada[puerto].salida == "correcta"
                        else ()
                        for puerto in puertos
                    ],
                )
            else:
                resultado_accion = ejecutar_accion(nodo.accion or "", nodo.parametros, entradas)
        except ValueError as error:
            # Un nodo sin configurar o con parámetros que no encajan queda
            # en error con el motivo en llano; no contamina las demás
            # ramas ni se presenta como resultado vacío bueno.
            motivo = f"El nodo «{nodo.nombre}» todavía no puede trabajar: {error}"
            resultado = ResultadoNodo(
                Tabla(),
                (),
                (motivo,),
                0,
                nodo.id,
                errores_previos,
                estado="error",
                motivo=motivo,
                filas_entrada=filas_entrada,
                duracion_ms=int((time.perf_counter() - inicio) * 1000),
            )
            resultados[nodo.id] = resultado
            if al_terminar_paso is not None:
                al_terminar_paso(nodo, resultado, indice, total)
            continue
        except Exception:
            motivo = (
                f"El nodo «{nodo.nombre}» no ha podido trabajar con estos "
                "datos: algún valor es demasiado grande o no encaja. "
                "Revisa su configuración y las filas de entrada."
            )
            resultado = ResultadoNodo(
                Tabla(),
                (),
                (motivo,),
                0,
                nodo.id,
                errores_previos,
                estado="error",
                motivo=motivo,
                filas_entrada=filas_entrada,
                duracion_ms=int((time.perf_counter() - inicio) * 1000),
            )
            resultados[nodo.id] = resultado
            if al_terminar_paso is not None:
                al_terminar_paso(nodo, resultado, indice, total)
            continue
        resultado = ResultadoNodo.desde_resultado(
            resultado_accion,
            nodo.id,
            errores_previos,
            filas_entrada=filas_entrada,
            duracion_ms=int((time.perf_counter() - inicio) * 1000),
        )
        parciales_previos = [
            resultados[conexiones_entrada[puerto].origen_id]
            for puerto in puertos
            if resultados[conexiones_entrada[puerto].origen_id].estado == "parcial"
        ]
        if parciales_previos:
            # Aguas abajo de una caja parcial el resultado también es
            # parcial: nunca se disfraza de completo.
            resultado._estado = "parcial"
            resultado._motivo = parciales_previos[0].motivo
            resultado._avisos = tuple(resultado.avisos) + (
                "Resultado parcial: viene de una repetición que no se "
                "completó para todos los valores.",
            )
        resultados[nodo.id] = resultado
        if al_terminar_paso is not None:
            al_terminar_paso(nodo, resultado, indice, total)
    _reconciliar_errores_previos(resultados, orden, entradas_de, por_id)
    # Solo el alcance ejecutado: lo reutilizado de fuera no se presenta
    # como ejecutado en esta pasada.
    return {nodo_id: resultados[nodo_id] for nodo_id in necesarios if nodo_id in resultados}
