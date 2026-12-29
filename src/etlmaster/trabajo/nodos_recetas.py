"""Recetas, necesidades de fabricación y jerarquías de categorías."""

import re
import unicodedata
from decimal import Decimal

from etlmaster.dominio.jerarquias import (
    Articulo,
    ErrorJerarquia,
    MotorCoste,
    Relacion,
    camino_en_llano,
    detectar_ciclos,
    explotar,
    hijos_por_padre,
    nodos_en_ciclo,
)
from etlmaster.dominio.tipos import (
    Columna,
    Tabla,
    Valor,
    convertir,
    es_vacio,
)

from .nodos_ayudas import (
    _columna_existente,
    _decimal_llano,
    _nombre_libre,
    _normalizar_numero,
    _numero_parametro,
    _numero_sin_ceros,
    particionar,
)
from .nodos_catalogo_base import _UNIDADES
from .nodos_resultado import (
    FilaError,
    ResultadoAccion,
)
from .nodos_unidades_calendario import (
    _clave_unidad,
    _texto_parametro,
)


def _columna_opcional(tabla: Tabla, parametros: dict, clave: str, papel: str) -> Columna | None:
    """Columna opcional elegida, o None si no se eligió ninguna."""
    crudo = parametros.get(clave)
    if crudo is None or (isinstance(crudo, str) and not crudo.strip()):
        return None
    return _columna_existente(tabla, crudo, papel)


def _nombre_celda(valor: Valor) -> str | None:
    """Nombre de una celda como texto limpio; vacío es None."""
    if es_vacio(valor):
        return None
    if isinstance(valor, bool):
        return "sí" if valor else "no"
    if isinstance(valor, int | float):
        return _numero_sin_ceros(Decimal(str(valor)))
    texto = str(valor).strip()
    return texto or None


def _decimal_celda(valor: Valor) -> Decimal | None:
    """Número de una celda como Decimal; vacío es None, malo lanza."""
    if es_vacio(valor):
        return None
    if isinstance(valor, str) and valor.strip().endswith("%"):
        convertido = convertir(valor, "porcentaje")
    else:
        convertido = convertir(valor, "numero")  # type: ignore[arg-type]
    assert isinstance(convertido, int | float)
    return Decimal(str(convertido))


def _profundidad_parametro(parametros: dict) -> int:
    """Tope de niveles declarado, entre 1 y 100."""
    profundidad = _numero_parametro(parametros, "profundidad_maxima", 20)
    if not 1 <= profundidad <= 100:
        raise ValueError(
            "La profundidad máxima va de 1 a 100 niveles: 20 basta "
            "para una receta o un organigrama normal."
        )
    return profundidad


def _unidad_normalizada(texto: str | None) -> str | None:
    """Unidad comparable: clave conocida o texto propio limpio."""
    if not texto:
        return None
    conocida = _clave_unidad(texto)
    if conocida:
        return conocida
    limpio = unicodedata.normalize("NFKD", texto.strip().lower())
    limpio = "".join(c for c in limpio if not unicodedata.combining(c))
    return re.sub(r"[\s._/()-]+", "", limpio) or None


def _convertir_cantidad_unidades(
    cantidad: Decimal, desde: str | None, hasta: str | None, contexto: str
) -> Decimal:
    """Cantidad pasada a la unidad del artículo, o error en llano.

    Sin unidad en los dos lados no hay nada que convertir. Con unidad
    en un solo lado no se supone: mezclar sin declarar es el error
    clásico de gramos contra kilos.
    """
    origen = _unidad_normalizada(desde)
    destino = _unidad_normalizada(hasta)
    if origen is None and destino is None:
        return cantidad
    if origen is None or destino is None:
        declarada = desde or hasta
        raise ValueError(
            f"En {contexto} la unidad «{declarada}» está declarada en "
            "un solo lado: declara la unidad en la relación y en el "
            "artículo, o en ninguno, para no mezclar gramos con kilos."
        )
    if origen == destino:
        return cantidad
    if origen in _UNIDADES and destino in _UNIDADES:
        familia_origen = _UNIDADES[origen][1]
        familia_destino = _UNIDADES[destino][1]
        if familia_origen == familia_destino:
            return cantidad * _UNIDADES[origen][2] / _UNIDADES[destino][2]
        raise ValueError(
            f"En {contexto} se mezclan {_UNIDADES[origen][0]} "
            f"({familia_origen}) con {_UNIDADES[destino][0]} "
            f"({familia_destino}): son familias distintas y no se "
            "convierte entre ellas."
        )
    raise ValueError(
        f"En {contexto} la unidad «{desde}» no encaja con «{hasta}»: "
        "si es una equivalencia tuya (cajas, docenas…), declara la "
        "misma unidad en los dos lados o convierte antes con "
        "«Convertir unidades» y tu factor."
    )


def _parse_relaciones(
    tabla: Tabla, parametros: dict
) -> tuple[list[Relacion], list[FilaError], int]:
    """Relaciones padre→hijo validadas; lo malo, a error con motivo.

    Cantidad cero o negativa, merma fuera de 0–100 y padre o hijo
    vacío van a la salida de error. La misma relación repetida se
    suma (son dos usos) y se cuenta para el aviso.
    """
    padre = _columna_existente(tabla, parametros.get("columna_padre"), "columna del producto")
    hijo = _columna_existente(
        tabla, parametros.get("columna_hijo"), "columna del ingrediente o componente"
    )
    if padre.nombre == hijo.nombre:
        raise ValueError(
            f"«{padre.nombre}» no puede ser a la vez el producto y su "
            "componente: elige la columna de cada uno."
        )
    cantidad_col = _columna_opcional(
        tabla, parametros, "columna_cantidad", "columna de la cantidad"
    )
    unidad_col = _columna_opcional(tabla, parametros, "columna_unidad", "columna de la unidad")
    merma_col = _columna_opcional(tabla, parametros, "columna_merma", "columna de la merma")
    errores: list[FilaError] = []
    por_clave: dict[tuple, Relacion] = {}
    orden: list[tuple] = []
    repetidas = 0
    for numero, fila in enumerate(tabla.filas, start=1):
        nombre_padre = _nombre_celda(fila.get(padre.nombre))
        nombre_hijo = _nombre_celda(fila.get(hijo.nombre))
        malas: list[str] = []
        motivos: list[str] = []
        if nombre_padre is None:
            malas.append(padre.nombre)
            motivos.append(f"«{padre.nombre}» está vacío")
        if nombre_hijo is None:
            malas.append(hijo.nombre)
            motivos.append(f"«{hijo.nombre}» está vacío")
        cantidad = Decimal(1)
        if cantidad_col is not None:
            try:
                leida = _decimal_celda(fila.get(cantidad_col.nombre))
            except ValueError:
                leida = None
                malas.append(cantidad_col.nombre)
                motivos.append(
                    f"«{fila.get(cantidad_col.nombre)}» en «{cantidad_col.nombre}» no es un número"
                )
            if leida is None and cantidad_col.nombre not in malas:
                malas.append(cantidad_col.nombre)
                motivos.append(f"«{cantidad_col.nombre}» está vacío")
            elif leida is not None:
                cantidad = leida
                if cantidad <= 0:
                    malas.append(cantidad_col.nombre)
                    motivos.append(
                        f"la cantidad es {_numero_sin_ceros(cantidad)} y "
                        "tiene que ser mayor que cero"
                    )
        merma = Decimal(0)
        if merma_col is not None and not es_vacio(fila.get(merma_col.nombre)):
            try:
                leida_merma = _decimal_celda(fila.get(merma_col.nombre))
            except ValueError:
                leida_merma = None
                malas.append(merma_col.nombre)
                motivos.append(
                    f"«{fila.get(merma_col.nombre)}» en «{merma_col.nombre}» no es un porcentaje"
                )
            if leida_merma is not None:
                merma = leida_merma
                if not 0 <= merma < 100:
                    malas.append(merma_col.nombre)
                    motivos.append(
                        f"la merma es {_numero_sin_ceros(merma)} % y va de 0 a menos de 100"
                    )
        if malas or nombre_padre is None or nombre_hijo is None:
            errores.append(
                FilaError(
                    dict(fila),
                    tuple(malas),
                    "Esta relación no entra: " + " y ".join(motivos) + ".",
                )
            )
            continue
        unidad = _nombre_celda(fila.get(unidad_col.nombre)) if unidad_col is not None else None
        clave = (nombre_padre, nombre_hijo, _unidad_normalizada(unidad), merma)
        if clave in por_clave:
            repetidas += 1
            anterior = por_clave[clave]
            por_clave[clave] = Relacion(
                anterior.padre,
                anterior.hijo,
                anterior.cantidad + cantidad,
                anterior.unidad,
                anterior.merma,
                anterior.indice,
            )
        else:
            por_clave[clave] = Relacion(nombre_padre, nombre_hijo, cantidad, unidad, merma, numero)
            orden.append(clave)
    return [por_clave[clave] for clave in orden], errores, repetidas


def _parse_articulos(tabla: Tabla, parametros: dict) -> tuple[dict[str, Articulo], list[FilaError]]:
    """Artículos por nombre; duplicado en conflicto, a error.

    Precio, almacén o coste propio negativos van a error. El mismo
    artículo repetido con los mismos datos se queda una vez; con
    datos distintos no se elige en silencio.
    """
    nombre_col = _columna_existente(
        tabla, parametros.get("columna_articulo_secundaria"), "columna del artículo"
    )
    precio_col = _columna_opcional(
        tabla, parametros, "columna_precio_secundaria", "columna del precio"
    )
    unidad_col = _columna_opcional(
        tabla, parametros, "columna_unidad_secundaria", "columna de la unidad del artículo"
    )
    coste_col = _columna_opcional(
        tabla, parametros, "columna_coste_propio_secundaria", "columna del coste propio"
    )
    almacen_col = _columna_opcional(
        tabla, parametros, "columna_almacen_secundaria", "columna de existencias"
    )
    articulos: dict[str, Articulo] = {}
    errores: list[FilaError] = []
    for numero, fila in enumerate(tabla.filas, start=1):
        nombre = _nombre_celda(fila.get(nombre_col.nombre))
        malas: list[str] = []
        motivos: list[str] = []
        if nombre is None:
            malas.append(nombre_col.nombre)
            motivos.append(f"«{nombre_col.nombre}» está vacío")
        valores: dict[str, Decimal | None] = {}
        for clave, columna, papel in (
            ("precio", precio_col, "el precio"),
            ("coste_propio", coste_col, "el coste propio"),
            ("almacen", almacen_col, "las existencias"),
        ):
            if columna is None:
                valores[clave] = None
                continue
            try:
                valor = _decimal_celda(fila.get(columna.nombre))
            except ValueError:
                valor = None
                malas.append(columna.nombre)
                motivos.append(
                    f"«{fila.get(columna.nombre)}» en «{columna.nombre}» no es un número"
                )
            if valor is not None and valor < 0:
                malas.append(columna.nombre)
                motivos.append(f"{papel} es negativo ({_numero_sin_ceros(valor)})")
            valores[clave] = valor
        if malas or nombre is None:
            errores.append(
                FilaError(
                    dict(fila),
                    tuple(malas),
                    "Este artículo no entra: " + " y ".join(motivos) + ".",
                )
            )
            continue
        articulo = Articulo(
            nombre,
            precio=valores["precio"],
            unidad=_nombre_celda(fila.get(unidad_col.nombre)) if unidad_col else None,
            coste_propio=valores["coste_propio"] or Decimal(0),
            almacen=valores["almacen"],
            indice=numero,
        )
        anterior = articulos.get(nombre)
        if anterior is not None:
            mismo = (
                anterior.precio == articulo.precio
                and _unidad_normalizada(anterior.unidad) == _unidad_normalizada(articulo.unidad)
                and anterior.coste_propio == articulo.coste_propio
                and anterior.almacen == articulo.almacen
            )
            if not mismo:
                errores.append(
                    FilaError(
                        dict(fila),
                        (nombre_col.nombre,),
                        f"«{nombre}» ya estaba en la tabla de artículos "
                        "con otros datos: no se elige en silencio cuál "
                        "manda. Deja una sola fila por artículo.",
                    )
                )
            continue
        articulos[nombre] = articulo
    return articulos, errores


def _errores_de_ciclo(
    tabla: Tabla, relaciones: list[Relacion], ciclos: list[list[str]], columna_padre: str
) -> list[FilaError]:
    """Filas de relación que forman un ciclo, con el camino en llano."""
    en_ciclo = nodos_en_ciclo(ciclos)
    camino_por_nodo = {nodo: ciclo for ciclo in ciclos for nodo in ciclo}
    errores = []
    for relacion in relaciones:
        if relacion.padre in en_ciclo and relacion.hijo in en_ciclo:
            ciclo = camino_por_nodo[relacion.padre]
            errores.append(
                FilaError(
                    dict(tabla.filas[relacion.indice - 1]),
                    (columna_padre,),
                    f"«{ciclo[0]}» se contiene a sí mismo: "
                    f"{camino_en_llano(ciclo)}. Esa rama se para aquí; "
                    "corrige la relación que cierra el ciclo.",
                )
            )
    return errores


def _alcanzan_ciclo(relaciones: list[Relacion], en_ciclo: set[str]) -> set[str]:
    """Nodos desde los que se llega a un ciclo (su coste no existe)."""
    padres_de: dict[str, set[str]] = {}
    for relacion in relaciones:
        padres_de.setdefault(relacion.hijo, set()).add(relacion.padre)
    alcanzan = set(en_ciclo)
    cola = list(en_ciclo)
    while cola:
        nodo = cola.pop()
        for padre in padres_de.get(nodo, set()):
            if padre not in alcanzan:
                alcanzan.add(padre)
                cola.append(padre)
    return alcanzan


def _numero_decimal(valor: Decimal | None) -> int | float | None:
    """Decimal como número de salida sin ruido binario."""
    if valor is None:
        return None
    return _normalizar_numero(float(valor))


def _coste_receta_producto(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Coste de una receta o producto»: escandallo multinivel.

    Rombo contado por uso, merma y coste propio declarados, precio
    comprado frente a calculado sin doble conteo, unidades
    convertidas dentro de su familia y ciclo a error con su camino.
    Sin precio, el coste sale parcial y declarado.
    """
    relaciones_tabla, articulos_tabla = entradas
    manda = parametros.get("que_manda") or "calculado"
    if manda not in ("calculado", "comprado"):
        raise ValueError(
            "Elige qué manda si algo tiene precio y también receta: "
            "la receta o el precio de compra."
        )
    alcance = parametros.get("alcance") or "productos"
    if alcance not in ("productos", "todos"):
        raise ValueError("Elige si calcular los productos finales o todo.")
    profundidad = _profundidad_parametro(parametros)
    relaciones, errores, repetidas = _parse_relaciones(relaciones_tabla, parametros)
    articulos, errores_articulos = _parse_articulos(articulos_tabla, parametros)
    errores += errores_articulos
    ciclos = detectar_ciclos(relaciones)
    en_ciclo = nodos_en_ciclo(ciclos)
    if ciclos:
        errores += _errores_de_ciclo(
            relaciones_tabla, relaciones, ciclos, str(parametros.get("columna_padre"))
        )
    alcanzan = _alcanzan_ciclo(relaciones, en_ciclo)
    motor = MotorCoste(
        [r for r in relaciones if r.padre not in alcanzan],
        articulos,
        manda=manda,
        convertir=_convertir_cantidad_unidades,
        profundidad_maxima_=profundidad,
    )
    padres = list(dict.fromkeys(r.padre for r in relaciones))
    hijos = {r.hijo for r in relaciones}
    if alcance == "todos":
        productos = list(dict.fromkeys(padres + [r.hijo for r in relaciones] + list(articulos)))
    else:
        productos = [padre for padre in padres if padre not in hijos]
        productos += [
            nombre for nombre in articulos if nombre not in hijos and nombre not in padres
        ]
        if not productos:
            productos = padres
    filas: list[dict] = []
    parciales = sin_coste = 0
    for producto in productos:
        if producto in alcanzan:
            ciclo = next(
                (c for c in ciclos if producto in c),
                ciclos[0] if ciclos else [producto, producto],
            )
            filas.append(
                {
                    "producto": producto,
                    "coste total": None,
                    "coste de ingredientes": None,
                    "coste de semielaborados": None,
                    "coste propio": None,
                    "nº de ingredientes": None,
                    "ingredientes sin precio": "",
                    "estado del coste": "ciclo en la receta",
                    "qué falta": (
                        f"«{ciclo[0]}» se contiene a sí mismo: {camino_en_llano(ciclo)}."
                    ),
                }
            )
            sin_coste += 1
            continue
        try:
            resultado = motor.coste(producto)
        except ErrorJerarquia as error:
            raise ValueError(str(error)) from error
        if resultado.estado == "parcial":
            parciales += 1
        if resultado.coste_total is None:
            sin_coste += 1
        filas.append(
            {
                "producto": producto,
                "coste total": _numero_decimal(resultado.coste_total),
                "coste de ingredientes": _numero_decimal(resultado.coste_ingredientes),
                "coste de semielaborados": _numero_decimal(resultado.coste_semielaborados),
                "coste propio": _numero_decimal(resultado.coste_propio),
                "nº de ingredientes": len(resultado.ingredientes),
                "ingredientes sin precio": ", ".join(sorted(resultado.sin_precio)),
                "estado del coste": resultado.estado,
                "qué falta": resultado.motivo,
            }
        )
    for indice, motivo in sorted(motor.errores_relacion.items()):
        errores.append(
            FilaError(
                dict(relaciones_tabla.filas[indice - 1]),
                (str(parametros.get("columna_unidad")),),
                motivo + " Esa cantidad no ha entrado en el coste.",
            )
        )
    columnas = (
        Columna("producto", "texto"),
        Columna("coste total", "numero"),
        Columna("coste de ingredientes", "numero"),
        Columna("coste de semielaborados", "numero"),
        Columna("coste propio", "numero"),
        Columna("nº de ingredientes", "entero"),
        Columna("ingredientes sin precio", "texto"),
        Columna("estado del coste", "texto"),
        Columna("qué falta", "texto"),
    )
    avisos = [
        f"Coste calculado de {len(filas)} "
        f"{'producto' if len(filas) == 1 else 'productos'}: el "
        "componente compartido se cuenta en cada uso y la merma "
        "declarada ya va en la cantidad a tener."
    ]
    if parciales:
        avisos.append(
            f"{parciales} con coste parcial: faltan precios y el total "
            "es solo lo conocido, declarado en «estado del coste», "
            "nunca un total bueno."
        )
    if sin_coste:
        avisos.append(
            f"{sin_coste} sin coste: sin escandallo ni precio, o con "
            "un ciclo en su receta. No se ha inventado un cero."
        )
    if motor.con_precio_y_receta:
        manda_texto = "la receta" if manda == "calculado" else "el precio de compra"
        avisos.append(
            "Con precio y receta a la vez: "
            + ", ".join(sorted(motor.con_precio_y_receta))
            + f". Manda {manda_texto}, como elegiste; sumar los dos "
            "sería contar dos veces lo mismo."
        )
    if motor.comprados_sin_precio:
        avisos.append(
            "Elegiste que manda el precio de compra, pero no tienen "
            "precio y se han valorado por su receta: "
            + ", ".join(sorted(motor.comprados_sin_precio))
            + "."
        )
    huerfanos = sorted(
        {r.hijo for r in relaciones if r.hijo not in articulos and r.hijo not in padres}
    )
    if huerfanos:
        avisos.append(
            "Ingredientes sin ficha en la tabla de precios "
            "(huérfanos): " + ", ".join(huerfanos) + "."
        )
    if repetidas:
        avisos.append(
            f"{repetidas} relación repetida se ha sumado a la suya: "
            "son dos usos del mismo componente."
        )
    if errores:
        avisos.append(
            f"{len(errores)} {'fila' if len(errores) == 1 else 'filas'} "
            "en la salida de error con su motivo."
        )
    return particionar(Tabla(columnas, filas), errores_previos=tuple(errores), avisos=tuple(avisos))


def _necesidades_fabricar_comprar(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Calcular necesidades de fabricación y compra»: explosión con neto.

    Demanda agregada nivel a nivel: el rombo suma por uso y el
    almacén de cada nivel descuenta antes de fabricar más. Frontera
    honesta: explosión sí, MRP completo no.
    """
    relaciones_tabla, articulos_tabla = entradas
    producto = _texto_parametro(parametros, "producto")
    if not producto:
        raise ValueError(
            "Escribe el producto del pedido, tal como viene en la "
            "tabla de materiales, por ejemplo «Bicicleta»."
        )
    cantidad_pedida = _decimal_llano(
        parametros.get("cantidad_pedida", 1), "la cantidad pedida, por ejemplo 50"
    )
    if cantidad_pedida <= 0:
        raise ValueError("La cantidad pedida tiene que ser mayor que cero.")
    descontar = (parametros.get("descontar_almacen") or "si") == "si"
    alcance = parametros.get("alcance") or "compradas"
    if alcance not in ("compradas", "todo"):
        raise ValueError("Elige si enseñar solo las piezas a comprar o todo.")
    profundidad = _profundidad_parametro(parametros)
    relaciones, errores, repetidas = _parse_relaciones(relaciones_tabla, parametros)
    articulos, errores_articulos = _parse_articulos(articulos_tabla, parametros)
    errores += errores_articulos
    conocidos = {r.padre for r in relaciones} | {r.hijo for r in relaciones} | set(articulos)
    if producto not in conocidos:
        raise ValueError(
            f"«{producto}» no está ni en la tabla de materiales ni en "
            "la de artículos: revisa el nombre del producto del pedido."
        )
    columnas = (
        Columna("pieza", "texto"),
        Columna("necesidad bruta", "numero"),
        Columna("en almacén", "numero"),
        Columna("a comprar" if alcance == "compradas" else "a fabricar o comprar", "numero"),
        Columna("unidad", "texto"),
        Columna("viene de", "texto"),
        Columna("estado", "texto"),
        Columna("coste de lo que falta", "numero"),
    )
    ciclos = detectar_ciclos(relaciones)
    alcanzables = {producto}
    hijos = hijos_por_padre(relaciones)
    cola = [producto]
    while cola:
        nodo = cola.pop()
        for relacion in hijos.get(nodo, []):
            if relacion.hijo not in alcanzables:
                alcanzables.add(relacion.hijo)
                cola.append(relacion.hijo)
    ciclos_alcanzables = [c for c in ciclos if any(n in alcanzables for n in c)]
    if ciclos_alcanzables:
        errores += _errores_de_ciclo(
            relaciones_tabla,
            relaciones,
            ciclos_alcanzables,
            str(parametros.get("columna_padre")),
        )
        ciclo = ciclos_alcanzables[0]
        return particionar(
            Tabla(columnas, []),
            errores_previos=tuple(errores),
            avisos=(
                f"No se ha explotado el pedido: «{ciclo[0]}» se "
                f"contiene a sí mismo ({camino_en_llano(ciclo)}). "
                "Corrige la relación que cierra el ciclo y vuelve a "
                "ejecutar; las filas del ciclo están en la salida de "
                "error con su camino.",
            ),
        )
    try:
        resultados, errores_unidad = explotar(
            relaciones,
            articulos,
            producto=producto,
            cantidad_pedida=cantidad_pedida,
            unidad_pedida=_texto_parametro(parametros, "unidad_pedida") or None,
            descontar_almacen=descontar,
            convertir=_convertir_cantidad_unidades,
            profundidad_maxima_=profundidad,
        )
    except (ErrorJerarquia, ValueError) as error:
        raise ValueError(str(error)) from error
    for indice, motivo in sorted(errores_unidad.items()):
        errores.append(
            FilaError(
                dict(relaciones_tabla.filas[indice - 1]),
                (str(parametros.get("columna_unidad")),),
                motivo + " Esa cantidad no ha entrado en la explosión.",
            )
        )
    nombre_neto = "a comprar" if alcance == "compradas" else "a fabricar o comprar"
    filas: list[dict] = []
    huerfanas: list[str] = []
    coste_falta = Decimal(0)
    con_coste = False
    for resultado in resultados:
        if resultado.huerfana:
            huerfanas.append(resultado.pieza)
        if alcance == "compradas" and resultado.se_fabrica:
            continue
        if resultado.se_fabrica:
            estado = "se fabrica" if resultado.a_comprar_o_fabricar else "cubierto por almacén"
        elif resultado.huerfana:
            estado = "sin ficha en artículos (huérfana)"
        elif resultado.a_comprar_o_fabricar:
            estado = "a comprar"
        else:
            estado = "cubierto por almacén"
        coste = None
        if resultado.precio is not None and not resultado.se_fabrica:
            coste = resultado.precio * resultado.a_comprar_o_fabricar
            coste_falta += coste
            con_coste = True
        filas.append(
            {
                "pieza": resultado.pieza,
                "necesidad bruta": _numero_decimal(resultado.necesidad_bruta),
                "en almacén": _numero_decimal(resultado.en_almacen),
                nombre_neto: _numero_decimal(resultado.a_comprar_o_fabricar),
                "unidad": resultado.unidad or "",
                "viene de": ", ".join(resultado.viene_de),
                "estado": estado,
                "coste de lo que falta": _numero_decimal(coste),
            }
        )
    avisos = [
        f"Pedido de {_numero_sin_ceros(cantidad_pedida)} × «{producto}» "
        "explotado hasta pieza comprada: lo compartido se suma por "
        "cada uso"
        + (
            " y el almacén descuenta en cada nivel, así lo que ya hay "
            "hecho no pide sus piezas otra vez."
            if descontar
            else " y sin descontar el almacén de los semielaborados."
        )
        + " Es explosión de necesidades, no planificación: sin plazos "
        "de entrega, capacidad ni lote mínimo."
    ]
    if con_coste:
        avisos.append(
            f"Lo que falta comprar suma {_numero_sin_ceros(coste_falta)} a los precios declarados."
        )
    if huerfanas:
        avisos.append(
            "Piezas sin ficha en la tabla de artículos (huérfanas), "
            "con el almacén sin comprobar: " + ", ".join(sorted(huerfanas)) + "."
        )
    if repetidas:
        avisos.append(
            f"{repetidas} relación repetida se ha sumado a la suya: "
            "son dos usos del mismo componente."
        )
    if errores:
        avisos.append(
            f"{len(errores)} {'fila' if len(errores) == 1 else 'filas'} "
            "en la salida de error con su motivo."
        )
    return particionar(Tabla(columnas, filas), errores_previos=tuple(errores), avisos=tuple(avisos))


def _organigrama_categorias(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Organigrama y categorías»: ruta, nivel, conteos y suma.

    Huérfano marcado sin inventar raíz; duplicado con dos jefes y
    ciclo, a error con su camino. La suma de lo que cuelga incluye
    o no a la propia persona, declarado en el parámetro.
    """
    tabla = entradas[0]
    nombre_col = _columna_existente(
        tabla, parametros.get("columna_nombre"), "columna de la persona o categoría"
    )
    padre_col = _columna_existente(
        tabla, parametros.get("columna_padre"), "columna de quién depende"
    )
    if nombre_col.nombre == padre_col.nombre:
        raise ValueError(
            f"«{nombre_col.nombre}» no puede ser a la vez la persona "
            "y su jefe: elige la columna de cada uno."
        )
    valor_col = _columna_opcional(
        tabla, parametros, "columna_valor", "columna a sumar de lo que cuelga"
    )
    incluye_propio = (parametros.get("suma_incluye_propio") or "si") == "si"
    profundidad = _profundidad_parametro(parametros)
    errores: list[FilaError] = []
    personas: dict[str, dict] = {}
    orden: list[str] = []
    for numero, fila in enumerate(tabla.filas, start=1):
        nombre = _nombre_celda(fila.get(nombre_col.nombre))
        padre = _nombre_celda(fila.get(padre_col.nombre))
        malas: list[str] = []
        motivos: list[str] = []
        if nombre is None:
            malas.append(nombre_col.nombre)
            motivos.append(f"«{nombre_col.nombre}» está vacío")
        if nombre is not None and padre == nombre:
            malas.append(padre_col.nombre)
            motivos.append(f"«{nombre}» depende de sí mismo: {nombre} › {nombre}")
        valor: Decimal | None = None
        if valor_col is not None and not es_vacio(fila.get(valor_col.nombre)):
            try:
                valor = _decimal_celda(fila.get(valor_col.nombre))
            except ValueError:
                malas.append(valor_col.nombre)
                motivos.append(
                    f"«{fila.get(valor_col.nombre)}» en «{valor_col.nombre}» "
                    "no es un número y no puede sumarse"
                )
        if nombre is not None and nombre in personas and not malas:
            malas.append(nombre_col.nombre)
            motivos.append(
                f"«{nombre}» ya estaba en la tabla"
                + (
                    f" dependiendo de «{personas[nombre]['padre']}»"
                    if personas[nombre]["padre"]
                    else " sin depender de nadie"
                )
                + ": no se elige un jefe en silencio. Deja una sola "
                "fila por persona o categoría."
            )
        if malas or nombre is None:
            errores.append(
                FilaError(
                    dict(fila),
                    tuple(malas),
                    "Esta fila no entra en el organigrama: " + " y ".join(motivos) + ".",
                )
            )
            continue
        personas[nombre] = {
            "fila": dict(fila),
            "padre": padre,
            "valor": valor,
            "numero": numero,
        }
        orden.append(nombre)
    relaciones = [
        Relacion(datos["padre"], nombre, Decimal(1), indice=datos["numero"])
        for nombre, datos in personas.items()
        if datos["padre"] in personas
    ]
    ciclos = detectar_ciclos(relaciones)
    en_ciclo = nodos_en_ciclo(ciclos)
    # Quien cuelga de un ciclo tampoco tiene ruta: a error declarado.
    hijos_de: dict[str, list[str]] = {}
    for nombre, datos in personas.items():
        if datos["padre"] in personas:
            hijos_de.setdefault(datos["padre"], []).append(nombre)
    afectados = set(en_ciclo)
    cola = list(en_ciclo)
    while cola:
        nodo = cola.pop()
        for hijo in hijos_de.get(nodo, []):
            if hijo not in afectados:
                afectados.add(hijo)
                cola.append(hijo)
    for nombre in orden:
        if nombre in afectados:
            ciclo = next(c for c in ciclos if nombre in c) if nombre in en_ciclo else ciclos[0]
            errores.append(
                FilaError(
                    dict(personas[nombre]["fila"]),
                    (padre_col.nombre,),
                    f"Hay un ciclo de dependencia: {camino_en_llano(ciclo)}. "
                    f"«{nombre}» no tiene ruta hasta que se corrija "
                    "la dependencia que cierra el ciclo.",
                )
            )
    validas = [nombre for nombre in orden if nombre not in afectados]
    huerfanos = [
        nombre
        for nombre in validas
        if personas[nombre]["padre"] is not None and personas[nombre]["padre"] not in personas
    ]

    def ruta_y_nivel(nombre: str) -> tuple[list[str], int]:
        ruta = [nombre]
        actual = nombre
        while personas[actual]["padre"] in personas:
            actual = personas[actual]["padre"]
            ruta.append(actual)
            if len(ruta) > profundidad:
                raise ValueError(
                    f"«{nombre}» cuelga más de {profundidad} niveles: "
                    "revisa si hay un ciclo o sube la profundidad "
                    "máxima del paso."
                )
        ruta.reverse()
        return ruta, len(ruta)

    memoria: dict[str, tuple[int, Decimal, int]] = {}

    def totales(nombre: str) -> tuple[int, Decimal, int]:
        """(subordinados totales, suma con propio, valores que faltan)."""
        if nombre in memoria:
            return memoria[nombre]
        subordinados = 0
        suma = personas[nombre]["valor"] or Decimal(0)
        faltan = 1 if valor_col is not None and personas[nombre]["valor"] is None else 0
        for hijo in hijos_de.get(nombre, []):
            if hijo in afectados:
                continue
            sub_hijo, suma_hijo, faltan_hijo = totales(hijo)
            subordinados += 1 + sub_hijo
            suma += suma_hijo
            faltan += faltan_hijo
        memoria[nombre] = (subordinados, suma, faltan)
        return memoria[nombre]

    usados = set(tabla.nombres())
    nombre_ruta = _nombre_libre("ruta", usados)
    usados.add(nombre_ruta)
    nombre_nivel = _nombre_libre("nivel", usados)
    usados.add(nombre_nivel)
    nombre_directos = _nombre_libre("dependen directamente", usados)
    usados.add(nombre_directos)
    nombre_totales = _nombre_libre("dependen en total", usados)
    usados.add(nombre_totales)
    etiqueta_suma = (
        "suma del equipo (con la persona)" if incluye_propio else "suma de lo que cuelga"
    )
    nombre_suma = _nombre_libre(etiqueta_suma, usados)
    usados.add(nombre_suma)
    nombre_estado = _nombre_libre("estado en la jerarquía", usados)
    columnas = tabla.columnas + (
        Columna(nombre_ruta, "texto"),
        Columna(nombre_nivel, "entero"),
        Columna(nombre_directos, "entero"),
        Columna(nombre_totales, "entero"),
        Columna(nombre_suma, "numero"),
        Columna(nombre_estado, "texto"),
    )
    # Profundidad de todos antes de sumar: una cadena larguísima se
    # para en llano aquí, sin agotar la pila sumando desde la raíz.
    rutas = {nombre: ruta_y_nivel(nombre) for nombre in validas}
    filas: list[dict] = []
    sin_valor = 0
    for nombre in validas:
        ruta, nivel = rutas[nombre]
        subordinados, suma_con_propio, faltan = totales(nombre)
        if valor_col is None:
            suma = None
        elif incluye_propio:
            suma = suma_con_propio
        else:
            suma = suma_con_propio - (personas[nombre]["valor"] or Decimal(0))
        if faltan:
            sin_valor += 1
        if nombre in huerfanos:
            estado = f"huérfano: «{personas[nombre]['padre']}» no está en la tabla"
        elif personas[nombre]["padre"] is None:
            estado = "raíz"
        else:
            estado = "correcto"
        if valor_col is not None and faltan:
            estado += f"; suma parcial: faltan {faltan} valores"
        nueva = dict(personas[nombre]["fila"])
        nueva[nombre_ruta] = " › ".join(ruta)
        nueva[nombre_nivel] = nivel
        nueva[nombre_directos] = len([h for h in hijos_de.get(nombre, []) if h not in afectados])
        nueva[nombre_totales] = subordinados
        nueva[nombre_suma] = _numero_decimal(suma)
        nueva[nombre_estado] = estado
        filas.append(nueva)
    raices = [n for n in validas if personas[n]["padre"] is None]
    avisos = [
        f"Jerarquía de {len(filas)} "
        f"{'persona o categoría' if len(filas) == 1 else 'personas o categorías'} "
        f"con {len(raices)} "
        f"{'raíz' if len(raices) == 1 else 'raíces'}"
        + (
            "; la suma incluye a la persona y a todo lo que cuelga."
            if incluye_propio and valor_col is not None
            else "; la suma es solo de lo que cuelga, sin la persona."
            if valor_col is not None
            else "."
        )
    ]
    if huerfanos:
        avisos.append(
            f"{len(huerfanos)} huérfano(s) con un jefe o categoría "
            "madre que no está en la tabla: "
            + ", ".join(f"«{n}» depende de «{personas[n]['padre']}»" for n in huerfanos)
            + ". Quedan como raíz marcada, sin inventar a su jefe."
        )
    if sin_valor:
        avisos.append(
            f"{sin_valor} suma(s) parciales por valores vacíos en "
            f"«{valor_col.nombre if valor_col else ''}»: lo vacío no "
            "cuenta como cero en silencio, queda declarado en el estado."
        )
    if errores:
        avisos.append(
            f"{len(errores)} {'fila' if len(errores) == 1 else 'filas'} "
            "en la salida de error con su motivo."
        )
    return particionar(Tabla(columnas, filas), errores_previos=tuple(errores), avisos=tuple(avisos))


