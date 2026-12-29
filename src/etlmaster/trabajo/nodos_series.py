"""Solapes, reparto de totales, series y comparación de cantidades."""

from datetime import date, datetime, time, timedelta
from decimal import ROUND_HALF_UP, Decimal, localcontext

from etlmaster.dominio.tipos import (
    Columna,
    Tabla,
    Valor,
    convertir,
    es_vacio,
)

from .nodos_ayudas import (
    _clave_historico,
    _clave_orden,
    _clave_union,
    _columna_existente,
    _decimal_llano,
    _decimal_serie,
    _dinero_texto,
    _fecha_de_valor,
    _lista_columnas,
    _nombre_libre,
    _normalizar_numero,
    _numero_o_none,
    _numero_sin_ceros,
    _peso_decimal,
    _salida_serie,
    particionar,
)
from .nodos_resultado import (
    FilaError,
    ResultadoAccion,
)

# Tope de parejas solapadas: más allá, la salida sería inmanejable y
# casi seguro el grupo está mal elegido; se para en llano antes de
# materializar millones de filas.
_MAX_PAREJAS_SOLAPE = 2_000_000


def _momento_solape(valor: Valor) -> tuple[datetime, str]:
    """Momento comparable de inicio/fin y su clase: fecha, fecha_hora u hora.

    Todo se lleva a ``datetime``: una fecha es su medianoche y una hora
    del día, esa hora de un día de referencia. Así se comparan igual
    reservas por días y turnos por horas.

    Raises:
        ValueError: si el valor no es fecha, fecha con hora ni hora.
    """
    texto = str(valor).strip()
    if "T" in texto or (" " in texto and ":" in texto):
        convertido = convertir(valor, "fecha_hora")
        return datetime.fromisoformat(str(convertido)), "fecha_hora"
    try:
        return datetime.combine(_fecha_de_valor(valor), datetime.min.time()), "fecha"
    except ValueError:
        pass
    convertido = convertir(valor, "hora")  # ValueError si tampoco es hora
    hora = time.fromisoformat(str(convertido))
    return datetime.combine(date(2000, 1, 1), hora), "hora"


def _texto_momento_solape(momento: datetime, clase: str) -> str:
    """Momento en el formato de su clase: fecha, fecha con hora u hora."""
    if clase == "fecha":
        return momento.date().isoformat()
    if clase == "hora":
        if momento.microsecond:
            return momento.time().isoformat(timespec="microseconds")
        return momento.time().isoformat(timespec="seconds" if momento.second else "minutes")
    return momento.isoformat()


def _detectar_solapes(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Detectar solapes»: filas que se pisan en el tiempo por grupo.

    Intervalos semiabiertos [inicio, fin): tocarse en un extremo no es
    solape. Con «fin incluido» una fecha de fin suma un día. El fin
    puede venir de una columna o de inicio más duración; con horas del
    día, un fin anterior al inicio es del día siguiente (turno de
    noche). Filas inutilizables (inicio/fin vacío o inválido, fin
    antes que inicio, grupo vacío) van a error con su motivo. Barrido
    ordenado por inicio dentro de cada grupo, con tope de parejas.
    """
    tabla = entradas[0]
    grupos = _lista_columnas(tabla, parametros.get("columnas_grupo"), "columnas de grupo")
    inicio_nombre = _columna_existente(
        tabla, parametros.get("columna_inicio"), "columna de inicio"
    ).nombre
    crudo_fin = parametros.get("columna_fin")
    fin_nombre = (
        _columna_existente(tabla, crudo_fin, "columna de fin").nombre
        if isinstance(crudo_fin, str) and crudo_fin.strip()
        else None
    )
    cruda_duracion = parametros.get("columna_duracion")
    duracion_nombre = (
        _columna_existente(tabla, cruda_duracion, "columna de duración").nombre
        if isinstance(cruda_duracion, str) and cruda_duracion.strip()
        else None
    )
    if fin_nombre is not None and duracion_nombre is not None:
        raise ValueError(
            "Elige cómo termina cada fila: la columna de fin o la duración, no las dos a la vez."
        )
    if fin_nombre is None and duracion_nombre is None:
        raise ValueError(
            "Elige la columna de fin o la de duración: sin saber "
            "cuándo termina cada fila no se pueden buscar solapes."
        )
    for nombre in (fin_nombre, duracion_nombre):
        if nombre is not None and nombre == inicio_nombre:
            raise ValueError(
                f"«{nombre}» no puede ser a la vez el inicio y el "
                "fin o la duración: elige columnas distintas."
            )
    if inicio_nombre in grupos or fin_nombre in grupos or duracion_nombre in grupos:
        raise ValueError(
            "El inicio, el fin y la duración no pueden ser también "
            "grupo: el grupo es quién o qué se compara (la persona, "
            "la sala), no cuándo."
        )
    como_termina = parametros.get("como_termina") or "termina_en_fin"
    if como_termina not in ("termina_en_fin", "fin_incluido"):
        raise ValueError(
            "Elige cómo leer la fecha de fin: termina en el fin o el fin es el último día incluido."
        )
    modo = parametros.get("modo") or "todas"
    if modo not in ("todas", "solo_conflictos"):
        raise ValueError(
            "Elige qué sacar: todas las filas marcadas o solo las parejas que se pisan."
        )
    identificar = _lista_columnas(
        tabla, parametros.get("columnas_identificar"), "columnas que identifican"
    )

    errores: list[FilaError] = []
    # Intervalos utilizables: (nº de fila 1-based, fila, inicio, fin).
    por_grupo: dict[tuple, list[tuple[int, dict, datetime, datetime]]] = {}
    clase_salida = "fecha"
    for numero, fila in enumerate(tabla.filas, start=1):
        if grupos and any(es_vacio(fila.get(nombre)) for nombre in grupos):
            errores.append(
                FilaError(
                    dict(fila),
                    tuple(n for n in grupos if es_vacio(fila.get(n))),
                    "El grupo está vacío: sin saber de quién o de qué "
                    "es esta fila no se puede comparar con las demás.",
                )
            )
            continue
        crudo_inicio = fila.get(inicio_nombre)
        if es_vacio(crudo_inicio):
            errores.append(
                FilaError(
                    dict(fila),
                    (inicio_nombre,),
                    "El inicio está vacío: sin saber cuándo empieza "
                    "esta fila no se puede buscar si se pisa con otra.",
                )
            )
            continue
        try:
            inicio, clase_inicio = _momento_solape(crudo_inicio)  # type: ignore[arg-type]
        except ValueError:
            errores.append(
                FilaError(
                    dict(fila),
                    (inicio_nombre,),
                    f"«{crudo_inicio}» no es una fecha ni una hora "
                    f"válida en «{inicio_nombre}»: esa fila no puede "
                    "entrar en la comparación.",
                )
            )
            continue
        if duracion_nombre is not None:
            cruda = fila.get(duracion_nombre)
            if es_vacio(cruda):
                errores.append(
                    FilaError(
                        dict(fila),
                        (duracion_nombre,),
                        "La duración está vacía: sin saber cuánto dura "
                        "esta fila no se sabe cuándo termina.",
                    )
                )
                continue
            try:
                minutos = convertir(cruda, "duracion")
            except ValueError:
                errores.append(
                    FilaError(
                        dict(fila),
                        (duracion_nombre,),
                        f"«{cruda}» no es una duración válida en "
                        f"«{duracion_nombre}» (por ejemplo, 7:30 o 450 "
                        "minutos): esa fila no puede entrar en la "
                        "comparación.",
                    )
                )
                continue
            if not isinstance(minutos, int | float) or minutos < 0:
                errores.append(
                    FilaError(
                        dict(fila),
                        (duracion_nombre,),
                        "La duración es negativa: una fila no puede terminar antes de empezar.",
                    )
                )
                continue
            fin = inicio + timedelta(minutes=float(minutos))
            clase_fin = clase_inicio
        else:
            assert fin_nombre is not None
            crudo_fin_valor = fila.get(fin_nombre)
            if es_vacio(crudo_fin_valor):
                errores.append(
                    FilaError(
                        dict(fila),
                        (fin_nombre,),
                        "El fin está vacío: sin saber cuándo termina "
                        "esta fila no se puede buscar si se pisa con "
                        "otra. Si sigue abierta, ponle una fecha de "
                        "fin o usa una duración.",
                    )
                )
                continue
            try:
                fin, clase_fin = _momento_solape(crudo_fin_valor)  # type: ignore[arg-type]
            except ValueError:
                errores.append(
                    FilaError(
                        dict(fila),
                        (fin_nombre,),
                        f"«{crudo_fin_valor}» no es una fecha ni una "
                        f"hora válida en «{fin_nombre}»: esa fila no "
                        "puede entrar en la comparación.",
                    )
                )
                continue
            if clase_inicio == "hora" and clase_fin == "hora" and fin < inicio:
                fin += timedelta(days=1)  # Turno de noche.
            if como_termina == "fin_incluido" and clase_fin == "fecha":
                fin += timedelta(days=1)
        if fin < inicio:
            errores.append(
                FilaError(
                    dict(fila),
                    (fin_nombre or duracion_nombre or inicio_nombre,),
                    "Termina antes de empezar: revisa el inicio y el "
                    "fin de esta fila, porque así no puede entrar en "
                    "la comparación.",
                )
            )
            continue
        if "fecha_hora" in (clase_inicio, clase_fin):
            clase_salida = "fecha_hora"
        elif clase_salida == "fecha" and "hora" in (clase_inicio, clase_fin):
            clase_salida = "hora"
        clave = tuple(_clave_union(fila.get(nombre)) for nombre in grupos)
        por_grupo.setdefault(clave, []).append((numero, dict(fila), inicio, fin))

    # Barrido por grupo: ordenadas por inicio, solo pueden pisarse con
    # las que aún no han terminado cuando empieza la siguiente.
    parejas: list[tuple[tuple, tuple, datetime, datetime]] = []
    solapes_por_fila: dict[int, list[tuple[int, float]]] = {}
    for intervalos in por_grupo.values():
        intervalos.sort(key=lambda item: (item[2], item[3], item[0]))
        activos: list[tuple[int, dict, datetime, datetime]] = []
        for actual in intervalos:
            activos = [a for a in activos if a[3] > actual[2]]
            for otro in activos:
                desde = max(otro[2], actual[2])
                hasta = min(otro[3], actual[3])
                if hasta <= desde:
                    continue  # Se tocan en un extremo: no se pisan.
                if len(parejas) >= _MAX_PAREJAS_SOLAPE:
                    raise ValueError(
                        f"Hay demasiadas parejas solapadas (más de {_MAX_PAREJAS_SOLAPE:,}".replace(
                            ",", "."
                        )
                        + "): casi seguro el grupo está mal elegido o "
                        "falta agrupar por persona, sala o cliente. "
                        "Agrupa más fino o filtra antes de repetir."
                    )
                minutos = (hasta - desde).total_seconds() / 60
                parejas.append((otro, actual, desde, hasta))
                solapes_por_fila.setdefault(otro[0], []).append((actual[0], minutos))
                solapes_por_fila.setdefault(actual[0], []).append((otro[0], minutos))
            activos.append(actual)
    parejas.sort(key=lambda pareja: (pareja[2], pareja[0][0], pareja[1][0]))
    filas_con_solape = len(solapes_por_fila)
    utilizables = sum(len(intervalos) for intervalos in por_grupo.values())
    sin_solape = utilizables - filas_con_solape

    def _minutos_texto(minutos: float) -> int | float:
        return int(minutos) if float(minutos).is_integer() else round(minutos, 2)

    avisos = [
        f"Solapes: {len(parejas)} "
        f"{'pareja que se pisa' if len(parejas) == 1 else 'parejas que se pisan'} "
        f"entre {filas_con_solape} de {utilizables} filas comparadas; "
        f"{sin_solape} sin solape. Tocarse en un extremo no cuenta "
        "como solape."
    ]
    if errores:
        avisos.append(
            f"{len(errores)} {'fila' if len(errores) == 1 else 'filas'} "
            "en la salida de error con su motivo: no han entrado en "
            "la comparación."
        )

    if modo == "todas":
        usados = set(tabla.nombres())
        nombre_n = _nombre_libre("nº de solapes", usados)
        usados.add(nombre_n)
        nombre_con = _nombre_libre("solapa con", usados)
        usados.add(nombre_con)
        nombre_total = _nombre_libre("solape total", usados)
        usados.add(nombre_total)
        nombre_dias = _nombre_libre("solape total (días)", usados)
        columnas = tabla.columnas + (
            Columna(nombre_n, "entero"),
            Columna(nombre_con, "texto"),
            Columna(nombre_total, "duracion"),
            Columna(nombre_dias, "numero"),
        )
        utilizables_numeros = {item[0] for intervalos in por_grupo.values() for item in intervalos}
        filas = []
        for numero, fila in enumerate(tabla.filas, start=1):
            # Las filas en error ya van apartadas; aquí solo las buenas.
            if numero not in utilizables_numeros:
                continue
            nueva = dict(fila)
            propios = sorted(solapes_por_fila.get(numero, []))
            nueva[nombre_n] = len(propios)
            nueva[nombre_con] = (
                ", ".join(f"fila {otro}" for otro, _ in propios) if propios else None
            )
            total_minutos = sum(minutos for _, minutos in propios)
            nueva[nombre_total] = _minutos_texto(total_minutos)
            nueva[nombre_dias] = round(total_minutos / 1440, 4)
            filas.append(nueva)
        return particionar(
            Tabla(columnas, filas),
            errores_previos=tuple(errores),
            avisos=tuple(avisos),
        )

    # Solo conflictos: una fila por pareja, con las dos identificadas.
    tipo_momento = {"fecha": "fecha", "fecha_hora": "fecha_hora", "hora": "hora"}[clase_salida]
    columnas_lista: list[Columna] = []
    for nombre in grupos:
        columna = tabla.columna(nombre)
        assert columna is not None
        columnas_lista.append(columna)
    columnas_lista += [Columna("fila", "entero"), Columna("otra fila", "entero")]
    for nombre in identificar:
        if nombre in grupos:
            continue
        columna = tabla.columna(nombre)
        assert columna is not None
        columnas_lista.append(
            Columna(_nombre_libre(nombre, {c.nombre for c in columnas_lista}), columna.tipo)
        )
        columnas_lista.append(
            Columna(
                _nombre_libre(f"otra fila: {nombre}", {c.nombre for c in columnas_lista}),
                columna.tipo,
            )
        )
    columnas_lista += [
        Columna("solape desde", tipo_momento),
        Columna("solape hasta", tipo_momento),
        Columna("solape (minutos)", "numero"),
        Columna("solape (días)", "numero"),
        Columna("solape", "duracion"),
    ]
    filas_parejas = []
    for otro, actual, desde, hasta in parejas:
        minutos = (hasta - desde).total_seconds() / 60
        nueva: dict = {nombre: otro[1].get(nombre) for nombre in grupos}
        nueva["fila"] = otro[0]
        nueva["otra fila"] = actual[0]
        for nombre in identificar:
            if nombre in grupos:
                continue
            nueva[nombre] = otro[1].get(nombre)
            nueva[f"otra fila: {nombre}"] = actual[1].get(nombre)
        nueva["solape desde"] = _texto_momento_solape(desde, clase_salida)
        nueva["solape hasta"] = _texto_momento_solape(hasta, clase_salida)
        nueva["solape (minutos)"] = _minutos_texto(minutos)
        nueva["solape (días)"] = round(minutos / 1440, 4)
        nueva["solape"] = _minutos_texto(minutos)
        filas_parejas.append(nueva)
    return particionar(
        Tabla(tuple(columnas_lista), filas_parejas),
        errores_previos=tuple(errores),
        avisos=tuple(avisos),
        descartadas=sin_solape,
    )


def _repartir_total(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Repartir un total»: prorrateo proporcional exacto al céntimo.

    Cada grupo (o toda la tabla) reparte su total según el peso de
    cada fila. Método del mayor resto, determinista: cada parte se
    trunca al céntimo y los céntimos que faltan van, de uno en uno, a
    las filas con mayor resto; en empate, a la de mayor peso y, si
    sigue el empate, a la primera en el orden de llegada. Así las
    partes suman exactamente el total, también con total negativo
    (se reparte el valor absoluto y se aplica el signo). Peso cero
    recibe cero; peso vacío, negativo o no numérico, grupo vacío y
    total vacío o en conflicto dentro del grupo van a error con su
    motivo y no entran en el reparto. Si los pesos suman cero y el
    total no es cero, el grupo entero va a error: no se inventa un
    reparto a partes iguales.
    """
    tabla = entradas[0]
    grupos = _lista_columnas(tabla, parametros.get("columnas_grupo"), "columnas de grupo")
    columna_peso = _columna_existente(tabla, parametros.get("columna_peso"), "columna de peso")
    peso_nombre = columna_peso.nombre
    origen = parametros.get("origen_total") or "fijo"
    if origen not in ("fijo", "columna"):
        raise ValueError(
            "Elige de dónde sale el total: un importe fijo o una "
            "columna con el total de cada grupo."
        )
    total_fijo: Decimal | None = None
    total_nombre: str | None = None
    if origen == "fijo":
        total_fijo = _decimal_llano(parametros.get("total_fijo"), "el importe total a repartir")
    else:
        total_nombre = _columna_existente(
            tabla, parametros.get("columna_total"), "columna con el total de cada grupo"
        ).nombre
        if total_nombre == peso_nombre:
            raise ValueError(
                f"«{total_nombre}» no puede ser a la vez el peso y el "
                "total: el peso dice cuánto le toca a cada fila y el "
                "total es lo que se reparte entre todas."
            )
    if peso_nombre in grupos or (total_nombre is not None and total_nombre in grupos):
        raise ValueError(
            "El peso y el total no pueden ser también grupo: el grupo "
            "es entre quiénes se reparte (el centro, el mes), no cuánto."
        )
    nombre_pedido = parametros.get("nombre_parte")
    if nombre_pedido is not None and not isinstance(nombre_pedido, str):
        raise ValueError("El nombre de la columna con la parte debe ser un texto.")
    usados = set(tabla.nombres())
    nombre_parte = _nombre_libre((nombre_pedido or "").strip() or "parte del total", usados)
    usados.add(nombre_parte)
    nombre_pct = _nombre_libre(f"{nombre_parte} (%)", usados)
    usados.add(nombre_pct)
    nombre_explicacion = _nombre_libre("cómo se ha repartido", usados)

    # Primera pasada: filas utilizables agrupadas, resto a error.
    errores: list[tuple[int, FilaError]] = []
    # grupo -> [(nº fila, fila, peso, total de su fila o None)]
    por_grupo: dict[tuple, list[tuple[int, dict, Decimal, Decimal | None]]] = {}
    for numero, fila in enumerate(tabla.filas, start=1):
        if grupos and any(es_vacio(fila.get(nombre)) for nombre in grupos):
            errores.append(
                (
                    numero,
                    FilaError(
                        dict(fila),
                        tuple(n for n in grupos if es_vacio(fila.get(n))),
                        "El grupo está vacío: sin saber a qué grupo "
                        "pertenece esta fila no se sabe qué total le toca repartir.",
                    ),
                )
            )
            continue
        crudo_peso = fila.get(peso_nombre)
        if es_vacio(crudo_peso):
            errores.append(
                (
                    numero,
                    FilaError(
                        dict(fila),
                        (peso_nombre,),
                        f"El peso está vacío en «{peso_nombre}»: sin "
                        "peso no se sabe qué parte le toca a esta fila.",
                    ),
                )
            )
            continue
        try:
            peso = _peso_decimal(crudo_peso, columna_peso.tipo)
        except ValueError:
            errores.append(
                (
                    numero,
                    FilaError(
                        dict(fila),
                        (peso_nombre,),
                        f"«{crudo_peso}» no es un peso válido en "
                        f"«{peso_nombre}»: el peso debe ser un número "
                        "(metros, horas, importe…); esa fila no entra en el reparto.",
                    ),
                )
            )
            continue
        if peso < 0:
            errores.append(
                (
                    numero,
                    FilaError(
                        dict(fila),
                        (peso_nombre,),
                        f"El peso es negativo ({_numero_sin_ceros(peso)}) "
                        f"en «{peso_nombre}»: un peso negativo no tiene "
                        "sentido al repartir; revisa si ese valor debería "
                        "ser positivo o ir en otro grupo.",
                    ),
                )
            )
            continue
        total_fila: Decimal | None = None
        if total_nombre is not None:
            crudo_total = fila.get(total_nombre)
            if es_vacio(crudo_total):
                errores.append(
                    (
                        numero,
                        FilaError(
                            dict(fila),
                            (total_nombre,),
                            f"El total está vacío en «{total_nombre}»: "
                            "sin el total de su grupo no se sabe qué "
                            "repartir a esta fila.",
                        ),
                    )
                )
                continue
            try:
                total_fila = _peso_decimal(crudo_total, "numero")
            except ValueError:
                errores.append(
                    (
                        numero,
                        FilaError(
                            dict(fila),
                            (total_nombre,),
                            f"«{crudo_total}» no es un total válido en "
                            f"«{total_nombre}»: el total debe ser un importe.",
                        ),
                    )
                )
                continue
        clave = tuple(_clave_union(fila.get(nombre)) for nombre in grupos)
        por_grupo.setdefault(clave, []).append((numero, dict(fila), peso, total_fila))

    avisos: list[str] = []
    partes: dict[int, tuple[Decimal, Decimal, str]] = {}
    filas_repartidas = 0
    ajustes = 0
    con_peso_cero = 0
    totales_repartidos: list[Decimal] = []
    for miembros in por_grupo.values():
        if total_nombre is not None:
            distintos = sorted({miembro[3] for miembro in miembros if miembro[3] is not None})
            if len(distintos) > 1:
                lista = ", ".join(_dinero_texto(total) for total in distintos)
                for numero, fila, _peso, _total in miembros:
                    errores.append(
                        (
                            numero,
                            FilaError(
                                fila,
                                (total_nombre,),
                                f"En este grupo hay totales distintos en "
                                f"«{total_nombre}» ({lista}): todas las "
                                "filas del grupo deben traer el mismo "
                                "total para poder repartirlo; revisa cuál es el bueno.",
                            ),
                        )
                    )
                continue
            total = distintos[0] if distintos else Decimal(0)
        else:
            assert total_fijo is not None
            total = total_fijo
        if total and total.adjusted() > 17:
            raise ValueError(
                "El total a repartir es demasiado grande para repartirlo "
                "al céntimo sin perder exactitud: no cabe como importe. "
                "Trabaja en otra unidad (miles o millones) antes de repartir."
            )
        with localcontext() as contexto:
            contexto.prec = 60
            total_centimos = int((abs(total) * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))
        total_redondeado = Decimal(total_centimos) / 100
        if total < 0:
            total_redondeado = -total_redondeado
        if total_redondeado != total:
            avisos.append(
                f"El total {_numero_sin_ceros(total)} se ha redondeado "
                f"al céntimo ({_dinero_texto(total_redondeado)}) para "
                "poder repartirlo exacto; las partes suman el total redondeado."
            )
        suma_pesos = sum((miembro[2] for miembro in miembros), Decimal(0))
        if suma_pesos == 0 and total_centimos != 0:
            for numero, fila, _peso, _total in miembros:
                errores.append(
                    (
                        numero,
                        FilaError(
                            fila,
                            (peso_nombre,),
                            f"Los pesos de este grupo suman cero y hay "
                            f"{_dinero_texto(total_redondeado)} que "
                            "repartir: sin peso en ninguna fila no hay "
                            "forma de saber qué parte le toca a cada "
                            "una. Revisa la columna de peso; no se ha "
                            "repartido a partes iguales por nuestra cuenta.",
                        ),
                    )
                )
            continue
        signo = -1 if total < 0 else 1
        # Mayor resto determinista sobre el valor absoluto en céntimos.
        calculo: list[tuple[int, dict, Decimal, int, Decimal]] = []
        for numero, fila, peso, _total in miembros:
            exacta = Decimal(total_centimos) * peso / suma_pesos if suma_pesos else Decimal(0)
            base = int(exacta)  # exacta >= 0: truncar es redondear hacia abajo.
            calculo.append((numero, fila, peso, base, exacta - base))
        faltan = total_centimos - sum(item[3] for item in calculo)
        orden_ajuste = sorted(
            (item for item in calculo if item[2] > 0),
            key=lambda item: (-item[4], -item[2], item[0]),
        )
        con_ajuste = {item[0] for item in orden_ajuste[:faltan]}
        ajustes += len(con_ajuste)
        totales_repartidos.append(total_redondeado)
        for numero, _fila, peso, base, _resto in calculo:
            centimos = signo * (base + (1 if numero in con_ajuste else 0))
            parte = Decimal(centimos) / 100
            porcentaje = peso / suma_pesos * 100 if suma_pesos else Decimal(0)
            explicacion = (
                f"peso {_numero_sin_ceros(peso)} de {_numero_sin_ceros(suma_pesos)} "
                f"({f'{porcentaje:.2f}'.replace('.', ',')} %): le tocan "
                f"{_dinero_texto(parte)} de {_dinero_texto(total_redondeado)}"
            )
            if numero in con_ajuste:
                explicacion += ", con el ajuste de un céntimo para que la suma cuadre al céntimo"
            if peso == 0:
                con_peso_cero += 1
                explicacion += "; peso cero, parte cero"
            partes[numero] = (parte, porcentaje, explicacion + ".")
            filas_repartidas += 1

    if grupos:
        avisos.insert(
            0,
            f"Reparto por grupo: {len(totales_repartidos)} "
            f"{'grupo' if len(totales_repartidos) == 1 else 'grupos'}, "
            f"{filas_repartidas} filas según «{peso_nombre}»; en cada "
            "grupo las partes suman exactamente su total, al céntimo.",
        )
    elif totales_repartidos:
        avisos.insert(
            0,
            f"Reparto: {_dinero_texto(totales_repartidos[0])} entre "
            f"{filas_repartidas} filas según «{peso_nombre}»; las "
            "partes suman exactamente el total, al céntimo.",
        )
    if ajustes:
        avisos.append(
            f"Ajuste de un céntimo en {ajustes} "
            f"{'fila' if ajustes == 1 else 'filas'} (la de mayor resto "
            "al redondear) para que la suma cuadre al céntimo; viene "
            "dicho en la explicación de cada una."
        )
    if con_peso_cero:
        avisos.append(
            f"{con_peso_cero} {'fila' if con_peso_cero == 1 else 'filas'} "
            "con peso cero recibe cero, como toca."
            if con_peso_cero == 1
            else f"{con_peso_cero} filas con peso cero reciben cero, como toca."
        )
    if errores:
        avisos.append(
            f"{len(errores)} {'fila' if len(errores) == 1 else 'filas'} "
            "en la salida de error con su motivo: no han entrado en el "
            "reparto, que se ha hecho entre las demás."
        )

    columnas = tabla.columnas + (
        Columna(nombre_parte, "numero"),
        Columna(nombre_pct, "porcentaje"),
        Columna(nombre_explicacion, "texto"),
    )
    filas = []
    for numero, fila in enumerate(tabla.filas, start=1):
        if numero not in partes:
            continue
        parte, porcentaje, explicacion = partes[numero]
        nueva = dict(fila)
        nueva[nombre_parte] = float(parte)
        nueva[nombre_pct] = float(porcentaje.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))
        nueva[nombre_explicacion] = explicacion
        filas.append(nueva)
    return particionar(
        Tabla(columnas, filas),
        errores_previos=tuple(error for _numero, error in sorted(errores)),
        avisos=tuple(avisos),
    )


def _acumulado_media_movil(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Acumulado y media móvil»: serie ordenada por grupo y fecha.

    Cada grupo se ordena por fecha con orden estable (misma fecha,
    orden de llegada) y cada fila lleva el acumulado hasta ella, la
    suma y la media de su ventana reciente y la variación desde la
    fila anterior del grupo. La ventana puede ser de filas (la actual
    y las N-1 anteriores presentes), de días calendario (hoy y los
    N-1 días anteriores) o de meses calendario (este mes y los N-1
    anteriores). Los huecos no se inventan: un periodo sin fila no
    aparece a cero y la ventana cuenta solo filas presentes; el
    aviso declara cuántos periodos faltan entre la primera y la
    última fecha cuando la ventana es de días o de meses. Fila sin
    grupo, sin fecha válida o sin valor válido va a error con su
    motivo y no entra en ningún cálculo.
    """
    tabla = entradas[0]
    grupos = _lista_columnas(tabla, parametros.get("columnas_grupo"), "columnas de grupo")
    fecha_nombre = _columna_existente(
        tabla, parametros.get("columna_fecha"), "columna con la fecha"
    ).nombre
    columna_valor = _columna_existente(tabla, parametros.get("columna_valor"), "columna del valor")
    valor_nombre = columna_valor.nombre
    if fecha_nombre == valor_nombre:
        raise ValueError(
            f"«{fecha_nombre}» no puede ser a la vez la fecha y el "
            "valor: la fecha ordena la serie y el valor es lo que se acumula."
        )
    if fecha_nombre in grupos or valor_nombre in grupos:
        raise ValueError(
            "La fecha y el valor no pueden ser también grupo: el "
            "grupo es de quién es la serie (la tienda, el cliente), "
            "no cuándo ni cuánto."
        )
    ventana_tipo = parametros.get("ventana_tipo") or "filas"
    if ventana_tipo not in ("filas", "dias", "meses"):
        raise ValueError(
            "Elige la ventana reciente: las últimas filas, los últimos días o los últimos meses."
        )
    crudo_n = parametros.get("ventana_n")
    if crudo_n is None or (isinstance(crudo_n, str) and not crudo_n.strip()):
        crudo_n = 3
    try:
        n_decimal = _decimal_serie(crudo_n, "numero")
    except ValueError as exc:
        raise ValueError(
            "Escribe cuántas filas, días o meses lleva la ventana, por ejemplo 3."
        ) from exc
    if n_decimal != n_decimal.to_integral_value() or not 1 <= n_decimal <= 10_000:
        raise ValueError(
            "La ventana debe ser un número entero entre 1 y 10.000 "
            "filas, días o meses; por ejemplo, 3 para los últimos 3 meses."
        )
    ventana_n = int(n_decimal)

    errores: list[tuple[int, FilaError]] = []
    # grupo -> [(nº llegada, fila, momento, valor)] en orden de llegada.
    por_grupo: dict[tuple, list[tuple[int, dict, datetime, Decimal]]] = {}
    for numero, fila in enumerate(tabla.filas, start=1):
        if grupos and any(es_vacio(fila.get(nombre)) for nombre in grupos):
            errores.append(
                (
                    numero,
                    FilaError(
                        dict(fila),
                        tuple(n for n in grupos if es_vacio(fila.get(n))),
                        "El grupo está vacío: sin saber de quién es "
                        "esta fila no se sabe en qué serie va su acumulado.",
                    ),
                )
            )
            continue
        cruda_fecha = fila.get(fecha_nombre)
        if es_vacio(cruda_fecha):
            errores.append(
                (
                    numero,
                    FilaError(
                        dict(fila),
                        (fecha_nombre,),
                        f"La fecha está vacía en «{fecha_nombre}»: sin "
                        "fecha no se sabe dónde va esta fila en la serie.",
                    ),
                )
            )
            continue
        try:
            momento, clase = _momento_solape(cruda_fecha)  # type: ignore[arg-type]
            if clase == "hora":
                raise ValueError("solo hora")
        except ValueError:
            errores.append(
                (
                    numero,
                    FilaError(
                        dict(fila),
                        (fecha_nombre,),
                        f"«{cruda_fecha}» no es una fecha válida en "
                        f"«{fecha_nombre}»: esa fila no puede entrar en la serie.",
                    ),
                )
            )
            continue
        crudo_valor = fila.get(valor_nombre)
        if es_vacio(crudo_valor):
            errores.append(
                (
                    numero,
                    FilaError(
                        dict(fila),
                        (valor_nombre,),
                        f"El valor está vacío en «{valor_nombre}»: no "
                        "se inventa un cero, así que esa fila no entra "
                        "en el acumulado ni en la ventana.",
                    ),
                )
            )
            continue
        try:
            valor = _decimal_serie(crudo_valor, columna_valor.tipo)
        except ValueError:
            errores.append(
                (
                    numero,
                    FilaError(
                        dict(fila),
                        (valor_nombre,),
                        f"«{crudo_valor}» no es un valor válido en "
                        f"«{valor_nombre}»: el valor debe ser un número "
                        "para poder acumularlo.",
                    ),
                )
            )
            continue
        clave = tuple(_clave_union(fila.get(nombre)) for nombre in grupos)
        por_grupo.setdefault(clave, []).append((numero, dict(fila), momento, valor))

    unidad = {"filas": "filas", "dias": "días", "meses": "meses"}[ventana_tipo]
    etiqueta_ventana = (
        "última fila"
        if ventana_n == 1 and ventana_tipo == "filas"
        else "último día"
        if ventana_n == 1 and ventana_tipo == "dias"
        else "último mes"
        if ventana_n == 1
        else f"últimas {ventana_n} filas"
        if ventana_tipo == "filas"
        else f"últimos {ventana_n} {unidad}"
    )
    usados = set(tabla.nombres())
    nombre_acumulado = _nombre_libre(f"acumulado de {valor_nombre}", usados)
    usados.add(nombre_acumulado)
    nombre_suma = _nombre_libre(f"suma {etiqueta_ventana}", usados)
    usados.add(nombre_suma)
    nombre_media = _nombre_libre(f"media {etiqueta_ventana}", usados)
    usados.add(nombre_media)
    nombre_variacion = _nombre_libre("variación desde la fila anterior", usados)
    usados.add(nombre_variacion)
    nombre_variacion_pct = _nombre_libre("variación desde la fila anterior (%)", usados)
    usados.add(nombre_variacion_pct)
    nombre_en_ventana = _nombre_libre("filas en la ventana", usados)

    tipo_valor = columna_valor.tipo
    tipo_media = "numero" if tipo_valor == "entero" else tipo_valor
    columnas = tabla.columnas + (
        Columna(nombre_acumulado, tipo_valor),
        Columna(nombre_suma, tipo_valor),
        Columna(nombre_media, tipo_media),
        Columna(nombre_variacion, tipo_media),
        Columna(nombre_variacion_pct, "porcentaje"),
        Columna(nombre_en_ventana, "entero"),
    )

    def inicio_ventana(momento: datetime) -> datetime:
        """Primer instante incluido en la ventana de días o meses."""
        if ventana_tipo == "dias":
            return datetime.combine(
                momento.date() - timedelta(days=ventana_n - 1), datetime.min.time()
            )
        anno = momento.year
        mes = momento.month - (ventana_n - 1)
        while mes < 1:
            mes += 12
            anno -= 1
        return datetime(anno, mes, 1)

    filas: list[dict] = []
    huecos = 0
    fechas_repetidas = 0
    sin_porcentaje = 0
    for miembros in por_grupo.values():
        # Orden estable: fecha y, a igual fecha, orden de llegada.
        ordenados = sorted(miembros, key=lambda item: (item[2], item[0]))
        if ventana_tipo == "meses" and ordenados:
            presentes = {(item[2].year, item[2].month) for item in ordenados}
            primero = min(presentes)
            ultimo = max(presentes)
            total_meses = (ultimo[0] - primero[0]) * 12 + ultimo[1] - primero[1] + 1
            huecos += total_meses - len(presentes)
        elif ventana_tipo == "dias" and ordenados:
            presentes_dias = {item[2].date() for item in ordenados}
            huecos += (max(presentes_dias) - min(presentes_dias)).days + 1 - len(presentes_dias)
        fechas_repetidas += len(ordenados) - len({item[2] for item in ordenados})
        acumulado = Decimal(0)
        anterior: Decimal | None = None
        for posicion, (_numero, fila, momento, valor) in enumerate(ordenados):
            with localcontext() as contexto:
                contexto.prec = max(
                    60,
                    len(acumulado.as_tuple().digits)
                    + len(valor.as_tuple().digits)
                    + abs(acumulado.as_tuple().exponent)
                    + abs(valor.as_tuple().exponent)
                    + 20,
                )
                acumulado += valor
            if ventana_tipo == "filas":
                ventana = ordenados[max(0, posicion - ventana_n + 1) : posicion + 1]
            else:
                desde = inicio_ventana(momento)
                ventana = [item for item in ordenados[: posicion + 1] if item[2] >= desde]
            with localcontext() as contexto:
                contexto.prec = max(
                    60,
                    sum(
                        len(item[3].as_tuple().digits) + abs(item[3].as_tuple().exponent)
                        for item in ventana
                    )
                    + 20,
                )
                suma_ventana = sum((item[3] for item in ventana), Decimal(0))
                media_ventana = suma_ventana / len(ventana)
            nueva = dict(fila)
            nueva[nombre_acumulado] = _salida_serie(acumulado)
            nueva[nombre_suma] = _salida_serie(suma_ventana)
            nueva[nombre_media] = _salida_serie(media_ventana, redondear=True)
            if anterior is None:
                nueva[nombre_variacion] = None
                nueva[nombre_variacion_pct] = None
            else:
                with localcontext() as contexto:
                    contexto.prec = max(
                        60,
                        len(valor.as_tuple().digits)
                        + len(anterior.as_tuple().digits)
                        + abs(valor.as_tuple().exponent)
                        + abs(anterior.as_tuple().exponent)
                        + 20,
                    )
                    variacion = valor - anterior
                    variacion_pct = variacion / abs(anterior) * 100 if anterior else None
                nueva[nombre_variacion] = _salida_serie(variacion)
                if anterior == 0:
                    nueva[nombre_variacion_pct] = None
                    sin_porcentaje += 1
                else:
                    nueva[nombre_variacion_pct] = _salida_serie(variacion_pct, redondear=True)
            nueva[nombre_en_ventana] = len(ventana)
            filas.append(nueva)
            anterior = valor

    avisos = [
        f"Serie ordenada por {'grupo y ' if grupos else ''}fecha: "
        f"{len(filas)} filas en {len(por_grupo)} "
        f"{'grupo' if len(por_grupo) == 1 else 'grupos'}, acumulado "
        f"de «{valor_nombre}» y suma y media de {etiqueta_ventana} "
        "incluida la fila actual."
    ]
    if huecos:
        periodo = (
            "mes"
            if huecos == 1 and ventana_tipo == "meses"
            else "día"
            if huecos == 1
            else "meses"
            if ventana_tipo == "meses"
            else "días"
        )
        avisos.append(
            f"Hay huecos: {'falta' if huecos == 1 else 'faltan'} "
            f"{huecos} {periodo} entre la primera "
            "y la última fecha de su grupo. No se han inventado filas "
            "a cero: la ventana y la variación cuentan solo las filas presentes."
        )
    elif ventana_tipo == "filas":
        avisos.append(
            "La ventana cuenta filas presentes: si falta un periodo "
            "en tus datos no se inventa una fila a cero."
        )
    if fechas_repetidas:
        avisos.append(
            f"{fechas_repetidas} "
            f"{'fila comparte' if fechas_repetidas == 1 else 'filas comparten'} "
            "fecha con otra de su grupo: conservan el orden en que "
            "llegaron y cada una acumula sobre la anterior."
        )
    if sin_porcentaje:
        avisos.append(
            f"En {sin_porcentaje} "
            f"{'fila' if sin_porcentaje == 1 else 'filas'} la variación "
            "en porcentaje queda vacía porque la fila anterior valía "
            "cero: dividir entre cero no da un porcentaje honesto."
        )
    if errores:
        avisos.append(
            f"{len(errores)} {'fila' if len(errores) == 1 else 'filas'} "
            "en la salida de error con su motivo: no han entrado en la serie."
        )
    return particionar(
        Tabla(columnas, filas),
        errores_previos=tuple(error for _numero, error in sorted(errores)),
        avisos=tuple(avisos),
    )


def _ultima_fila_grupo(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Quedarse con la última fila de cada grupo»: una por grupo.

    Dentro de cada grupo gana el valor más alto de la columna de
    orden (modo «ultima») o el más bajo (modo «primera»): fecha,
    fecha con hora, hora, número, porcentaje o duración. Si varias
    filas empatan en el valor ganador, el parámetro ``empates``
    decide a la vista: «conservar» (por defecto) se queda con todas
    las empatadas, «primera_llegada» o «ultima_llegada» se queda con
    una según el orden en que llegaron; en los tres casos el aviso
    cuenta los grupos con empate. Nunca se elige una empatada en
    silencio. Fila sin grupo (con grupo elegido) o sin valor válido
    en la columna de orden va a error con su motivo y no compite.
    Las filas válidas que no ganan se cuentan en ``descartadas`` y
    la salida conserva el orden de llegada de las que se quedan.
    """
    tabla = entradas[0]
    grupos = _lista_columnas(tabla, parametros.get("columnas_grupo"), "columnas de grupo")
    columna_orden = _columna_existente(
        tabla, parametros.get("columna_orden"), "columna que dice cuál es la última"
    )
    orden_nombre = columna_orden.nombre
    if orden_nombre in grupos:
        raise ValueError(
            f"«{orden_nombre}» no puede ser a la vez grupo y orden: "
            "el grupo dice de quién es la fila (el cliente) y el "
            "orden dice cuál manda (la fecha o el número)."
        )
    modo = parametros.get("modo") or "ultima"
    if modo not in ("ultima", "primera"):
        raise ValueError(
            "Elige qué fila se queda: la última (fecha o número más "
            "alto) o la primera (fecha o número más bajo)."
        )
    empates = parametros.get("empates") or "conservar"
    if empates not in ("conservar", "primera_llegada", "ultima_llegada"):
        raise ValueError(
            "Elige qué hacer si varias filas empatan: conservar "
            "todas las empatadas, quedarse con la primera que llegó "
            "o con la última que llegó."
        )

    errores: list[tuple[int, FilaError]] = []
    # grupo -> [(nº llegada, fila, clave de orden)] en orden de llegada.
    por_grupo: dict[tuple, list[tuple[int, dict, tuple]]] = {}
    validas = 0
    for numero, fila in enumerate(tabla.filas, start=1):
        if grupos and any(es_vacio(fila.get(nombre)) for nombre in grupos):
            errores.append(
                (
                    numero,
                    FilaError(
                        dict(fila),
                        tuple(n for n in grupos if es_vacio(fila.get(n))),
                        "El grupo está vacío: sin saber de quién es "
                        "esta fila no se sabe contra cuáles compite "
                        "por ser la última de su grupo.",
                    ),
                )
            )
            continue
        crudo = fila.get(orden_nombre)
        if es_vacio(crudo):
            errores.append(
                (
                    numero,
                    FilaError(
                        dict(fila),
                        (orden_nombre,),
                        f"«{orden_nombre}» está vacío: sin fecha ni "
                        "número no se sabe si esta fila es la última "
                        "de su grupo, así que no compite.",
                    ),
                )
            )
            continue
        try:
            convertir(crudo, columna_orden.tipo)  # type: ignore[arg-type]
        except ValueError:
            errores.append(
                (
                    numero,
                    FilaError(
                        dict(fila),
                        (orden_nombre,),
                        f"«{crudo}» no es un valor válido en "
                        f"«{orden_nombre}»: para decidir cuál es la "
                        "última de su grupo hace falta una fecha o "
                        "un número que se pueda comparar.",
                    ),
                )
            )
            continue
        validas += 1
        clave = tuple(
            _clave_historico(
                fila.get(nombre), tabla.columna(nombre).tipo if tabla.columna(nombre) else "texto"
            )
            for nombre in grupos
        )
        por_grupo.setdefault(clave, []).append(
            (numero, dict(fila), _clave_orden(crudo, columna_orden.tipo))
        )

    quedan: list[tuple[int, dict]] = []
    grupos_con_empate = 0
    filas_empatadas = 0
    for miembros in por_grupo.values():
        claves = [miembro[2] for miembro in miembros]
        ganadora = max(claves) if modo == "ultima" else min(claves)
        empatadas = [miembro for miembro in miembros if miembro[2] == ganadora]
        if len(empatadas) > 1:
            grupos_con_empate += 1
            filas_empatadas += len(empatadas)
        if empates == "conservar" or len(empatadas) == 1:
            elegidas = empatadas
        elif empates == "primera_llegada":
            elegidas = [empatadas[0]]
        else:
            elegidas = [empatadas[-1]]
        quedan.extend((numero, fila) for numero, fila, _clave in elegidas)

    quedan.sort(key=lambda item: item[0])
    filas = [fila for _numero, fila in quedan]
    descartadas = validas - len(filas)
    cual = "última" if modo == "ultima" else "primera"
    avisos = [
        f"Se ha quedado la {cual} fila de cada grupo según "
        f"«{orden_nombre}»: {len(filas)} "
        f"{'fila' if len(filas) == 1 else 'filas'} en "
        f"{len(por_grupo)} {'grupo' if len(por_grupo) == 1 else 'grupos'}"
        + (
            f" y {descartadas} "
            f"{'descartada' if descartadas == 1 else 'descartadas'} "
            "por no ser la elegida de su grupo."
            if descartadas
            else ", sin descartar ninguna."
        )
    ]
    if grupos_con_empate:
        if empates == "conservar":
            avisos.append(
                f"Empate en {grupos_con_empate} "
                f"{'grupo' if grupos_con_empate == 1 else 'grupos'}: "
                f"{filas_empatadas} filas comparten el valor "
                f"{'más alto' if modo == 'ultima' else 'más bajo'} "
                f"de «{orden_nombre}» y se han conservado todas, "
                "porque nada dice cuál manda. Si solo debe quedar "
                "una, elige en «Si varias filas empatan» quedarse "
                "con la primera o la última que llegó."
            )
        else:
            llegada = "primera" if empates == "primera_llegada" else "última"
            avisos.append(
                f"Empate en {grupos_con_empate} "
                f"{'grupo' if grupos_con_empate == 1 else 'grupos'}: "
                f"{filas_empatadas} filas compartían el valor "
                f"{'más alto' if modo == 'ultima' else 'más bajo'} "
                f"de «{orden_nombre}» y, como elegiste, se ha "
                f"quedado la {llegada} que llegó de cada grupo."
            )
    if errores:
        avisos.append(
            f"{len(errores)} {'fila' if len(errores) == 1 else 'filas'} "
            "en la salida de error con su motivo: no han competido "
            "por ser la elegida de su grupo."
        )
    return particionar(
        tabla.con_filas(filas),
        errores_previos=tuple(error for _numero, error in sorted(errores)),
        avisos=tuple(avisos),
        descartadas=descartadas,
    )


def _comparar_cantidades(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Comparar esperado y real»: esperado contra real.

    La diferencia es real menos esperada y siempre queda escrita.
    Cero exacto es «cuadra»; diferencia distinta de cero dentro de
    la tolerancia declarada (céntimos o porcentaje de lo esperado,
    basta una) es «cuadra con diferencia de redondeo»; el resto es
    «no cuadra». Nunca se oculta una diferencia real ni se redondea
    a cero: el aviso cuenta cada estado y suma las diferencias
    aceptadas como redondeo, con signo y en valor absoluto. La
    tolerancia en porcentaje no perdona nada si lo esperado es cero.
    Cantidad vacía o no numérica va a error con su motivo.
    """
    tabla = entradas[0]
    esperada = _columna_existente(
        tabla, parametros.get("columna_esperada"), "columna de cantidad esperada"
    )
    real = _columna_existente(tabla, parametros.get("columna_real"), "columna de cantidad real")
    if esperada.nombre == real.nombre:
        raise ValueError(
            "La cantidad esperada y la real no pueden ser la misma "
            "columna: elige dos columnas distintas, por ejemplo la "
            "caja que debería haber y la contada."
        )
    centimos = _decimal_llano(
        parametros.get("tolerancia_centimos", 1), "la tolerancia de redondeo en céntimos"
    )
    porcentaje = _decimal_llano(
        parametros.get("tolerancia_porcentaje", 0), "la tolerancia en porcentaje"
    )
    if centimos < 0 or porcentaje < 0:
        raise ValueError(
            "La tolerancia no puede ser negativa: escribe 0 si solo quieres que cuadre lo exacto."
        )
    tolerancia = centimos / Decimal(100)

    usados = set(tabla.nombres())
    nombre_diferencia = _nombre_libre("diferencia", usados)
    usados.add(nombre_diferencia)
    nombre_porcentaje = _nombre_libre("diferencia %", usados)
    usados.add(nombre_porcentaje)
    nombre_estado = _nombre_libre("estado del arqueo", usados)
    tipo_diferencia = "porcentaje" if esperada.tipo == real.tipo == "porcentaje" else "numero"
    columnas = (
        *tabla.columnas,
        Columna(nombre_diferencia, tipo_diferencia),
        Columna(nombre_porcentaje, "porcentaje"),
        Columna(nombre_estado, "texto"),
    )

    filas: list[dict] = []
    errores: list[tuple[int, FilaError]] = []
    exactas = aceptadas = no_cuadran = 0
    suma_aceptadas = Decimal(0)
    suma_abs_aceptadas = Decimal(0)
    suma_no_cuadran = Decimal(0)
    for numero, fila in enumerate(tabla.filas, start=1):
        valores: dict[str, Decimal] = {}
        malas: list[str] = []
        motivos: list[str] = []
        for columna in (esperada, real):
            crudo = fila.get(columna.nombre)
            if es_vacio(crudo):
                malas.append(columna.nombre)
                motivos.append(f"«{columna.nombre}» está vacío")
                continue
            try:
                valor = _numero_o_none(crudo, columna.nombre)
            except ValueError:
                malas.append(columna.nombre)
                motivos.append(f"«{crudo}» en «{columna.nombre}» no es un número")
                continue
            assert valor is not None
            valores[columna.nombre] = valor
        if malas:
            errores.append(
                (
                    numero,
                    FilaError(
                        dict(fila),
                        tuple(malas),
                        "No se puede hacer el arqueo: "
                        + " y ".join(motivos)
                        + ". Sin las dos cantidades no se sabe si cuadra.",
                    ),
                )
            )
            continue
        esperado = valores[esperada.nombre]
        diferencia = valores[real.nombre] - esperado
        if diferencia == 0:
            estado = "cuadra"
            exactas += 1
        elif abs(diferencia) <= tolerancia or (
            porcentaje > 0
            and esperado != 0
            and abs(diferencia) <= abs(esperado) * porcentaje / Decimal(100)
        ):
            estado = "cuadra con diferencia de redondeo"
            aceptadas += 1
            suma_aceptadas += diferencia
            suma_abs_aceptadas += abs(diferencia)
        else:
            estado = "no cuadra"
            no_cuadran += 1
            suma_no_cuadran += diferencia
        nueva = dict(fila)
        nueva[nombre_diferencia] = _normalizar_numero(float(diferencia))
        nueva[nombre_porcentaje] = (
            _normalizar_numero(float(diferencia / abs(esperado) * 100)) if esperado != 0 else None
        )
        nueva[nombre_estado] = estado
        filas.append(nueva)

    avisos = [
        f"Arqueo de «{esperada.nombre}» contra «{real.nombre}»: "
        f"{exactas} {'cuadra' if exactas == 1 else 'cuadran'} exacto, "
        f"{aceptadas} con diferencia de redondeo dentro de la "
        f"tolerancia declarada y {no_cuadran} no "
        f"{'cuadra' if no_cuadran == 1 else 'cuadran'}, de "
        f"{len(filas)} {'fila comparada' if len(filas) == 1 else 'filas comparadas'}."
    ]
    if aceptadas:
        avisos.append(
            "Las diferencias aceptadas como redondeo suman "
            f"{_dinero_texto(suma_aceptadas)} con signo "
            f"({_dinero_texto(suma_abs_aceptadas)} en valor absoluto) "
            "y quedan escritas en la columna de diferencia: darlas "
            "por buenas no las borra."
        )
    if no_cuadran:
        avisos.append(
            "Las que no cuadran suman "
            f"{_dinero_texto(suma_no_cuadran)} de diferencia con "
            "signo (real menos esperada): revísalas antes de dar "
            "el arqueo por bueno."
        )
    if errores:
        avisos.append(
            f"{len(errores)} {'fila' if len(errores) == 1 else 'filas'} "
            "en la salida de error con su motivo: no han entrado "
            "en el arqueo."
        )
    return particionar(
        Tabla(columnas, filas),
        errores_previos=tuple(error for _numero, error in sorted(errores)),
        avisos=tuple(avisos),
    )


