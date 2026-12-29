"""Series de la receta y salud de la salida.

Serie de la cifra y de entidades para avisos, pares de variación,
frescura y avisos de negocio y de salud en llano.
"""

from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from etlmaster.dominio.tipos import es_vacio

from .arranque_base import (
    _cache_de,
    _clave_periodo,
    _fecha,
    _hace,
    _instante,
    _miles,
    _momento_madrid,
    _nombre_llano,
    _numero,
    _periodo_anterior,
    _plural,
    _resumen_llegada,
    _siguiente_periodo,
    _texto_extremos,
    _texto_extremos_en,
)
from .arranque_perfil import _filas_periodo, _texto_temporal_rota
from .arranque_receta import (
    _agregacion_efectiva,
    _formato_efectivo,
    _pasa_filtros,
    _perfil_columna,
    _valor_receta_en_indices,
)
from .limites import FILAS_PROMETIDAS


def _cubetas_ventana(
    salida: dict, perfil: dict, filtros: list[dict] | None,
    granularidad: str, ahora: datetime,
    extender_hasta_ultima_cerrada: bool = False,
) -> tuple[list[dict[str, Any]], list[list[int]], bool]:
    """Cubetas de ventana con sus índices de fila que pasan el recorte.

    Huecos entre la primera y la última ventana con datos se
    rellenan como ventana sin filas: una racha de persistencia o de
    ausencia no salta por encima de un hueco fingiendo seguidos.
    Cerrada = su fin ya pasó en Europe/Madrid según el reloj dado.
    Con ``extender_hasta_ultima_cerrada`` la serie
    sigue con ventanas cerradas vacías hasta la última cerrada
    según el reloj: que nadie más tenga actividad tras la última
    de una entidad no esconde su ausencia. La serie
    de cifra no se extiende: su previa con datos viejos dice la
    cuenta de la última ventana con cifra, declarando la vejez.
    """
    filas = salida.get("filas") or []
    temporal = perfil.get("temporal")
    indices_recorte = [
        i for i in range(len(filas))
        if _pasa_filtros(filas[i], filtros, perfil)]
    if granularidad == "total" or not temporal:
        return ([{"clave": "total", "etiqueta": "cifra total",
                  "cerrada": True, "num_filas": len(indices_recorte)}],
                [indices_recorte], False)
    cache = _cache_de(perfil)
    tipo = _perfil_columna(perfil, temporal).get("tipo") or "fecha"
    fechas = cache.get("fechas", {}).get(temporal)
    por_clave: dict[str, dict[str, Any]] = {}
    for i in indices_recorte:
        momento = fechas[i] if fechas is not None else _fecha(
            filas[i].get(temporal), tipo)
        if momento is None:
            continue
        clave, etiqueta, inicio = _clave_periodo(momento, granularidad)
        cubeta = por_clave.setdefault(clave, {
            "clave": clave, "etiqueta": etiqueta, "inicio": inicio,
            "indices": []})
        cubeta["indices"].append(i)
    if not por_clave:
        return [], [], False
    claves = sorted(por_clave)
    inicio = por_clave[claves[0]]["inicio"]
    ultimo_inicio = por_clave[claves[-1]]["inicio"]
    ahora_madrid = ahora.astimezone(ZoneInfo("Europe/Madrid")).replace(tzinfo=None)
    if extender_hasta_ultima_cerrada:
        _clave_actual, _etiqueta_actual, inicio_actual = _clave_periodo(
            ahora_madrid, granularidad)
        ultima_cerrada = _periodo_anterior(inicio_actual, granularidad)
        if ultimo_inicio < ultima_cerrada:
            ultimo_inicio = ultima_cerrada
    ventanas: list[dict[str, Any]] = []
    indices_por_ventana: list[list[int]] = []
    acotada = False
    # Serie acotada y declarada: como mucho las últimas 1200
    # ventanas; propuesta y persistencia miran lo reciente. Se
    # empieza en la ventana reciente que toca, no en la primera:
    # recorrer desde el principio truncaba lo reciente en series
    # de más de 5000 ventanas.
    cursor = inicio
    limite_reciente = ultimo_inicio
    for _ in range(1199):
        try:
            limite_reciente = _periodo_anterior(
                limite_reciente, granularidad)
        except (ValueError, OverflowError):
            break
    if cursor < limite_reciente:
        cursor = limite_reciente
        acotada = True
    inicios: list[datetime] = []
    while cursor <= ultimo_inicio:
        inicios.append(cursor)
        cursor = _siguiente_periodo(cursor, granularidad)
    for inicio_cubeta in inicios:
        clave, etiqueta, _ = _clave_periodo(inicio_cubeta, granularidad)
        cubeta = por_clave.get(clave)
        indices = cubeta["indices"] if cubeta else []
        fin = _siguiente_periodo(inicio_cubeta, granularidad)
        ventanas.append({
            "clave": clave, "etiqueta": etiqueta,
            "cerrada": fin <= ahora_madrid,
            "num_filas": len(indices),
        })
        indices_por_ventana.append(indices)
    return ventanas, indices_por_ventana, acotada


def serie_cifra_receta(
    salida: dict, perfil: dict, receta: dict,
    filtros: list[dict] | None, granularidad: str, ahora: datetime,
) -> dict[str, Any]:
    """Serie de la cifra vigilada por ventana, con el productor del panel.

    Misma receta, mismo recorte fijo y misma cuenta que
    el indicador. Sin temporal o sin filas no se inventa serie: se
    declara el motivo.
    """
    ventanas, indices_por_ventana, acotada = _cubetas_ventana(
        salida, perfil, filtros, granularidad, ahora)
    medida = receta.get("medida") or perfil.get("medida_principal") \
        or perfil.get("medida_media")
    agregacion = _agregacion_efectiva(perfil, medida, receta)
    serie = []
    for ventana, indices in zip(ventanas, indices_por_ventana, strict=True):
        serie.append({
            **ventana,
            "valor": _valor_receta_en_indices(salida, perfil, receta, indices)
            if indices else None,
        })
    filas = salida.get("filas") or []
    indices_total = [
        i for i in range(len(filas)) if _pasa_filtros(filas[i], filtros, perfil)]
    motivo = None
    if granularidad != "total" and not perfil.get("temporal"):
        motivo = _texto_temporal_rota(perfil) or (
            "sin columna temporal: no hay ventanas que mirar")
    elif not serie:
        motivo = "sin filas con ese recorte en ninguna ventana"
    return {
        "ventanas": serie,
        "cifra_total": _valor_receta_en_indices(
            salida, perfil, receta, indices_total) if indices_total else None,
        "agregacion": agregacion,
        "formato": _formato_efectivo(perfil, medida, receta, agregacion),
        "medida": medida,
        "temporal": perfil.get("temporal"),
        "acotada": acotada,
        "motivo_sin_serie": motivo,
    }


def serie_entidades_receta(
    salida: dict, perfil: dict, receta: dict,
    filtros: list[dict] | None, granularidad: str, ahora: datetime,
    columna_entidad: str,
) -> dict[str, Any]:
    """Serie por entidad y ventana cerrada, para ausencia.

    Solo ventanas cerradas: la en curso no completa una ausencia.
    Valores alineados con ``etiquetas``; ``None`` = sin actividad.
    Entidades acotadas y declarado si se acota: como mucho
    2000 entidades, las de más actividad reciente primero al acotar
    nunca se hace en silencio.
    """
    ventanas, indices_por_ventana, acotada = _cubetas_ventana(
        salida, perfil, filtros, granularidad, ahora,
        extender_hasta_ultima_cerrada=True)
    filas = salida.get("filas") or []
    cerradas = [(v, idx) for v, idx in zip(ventanas, indices_por_ventana, strict=True)
                if v["cerrada"]]
    # Actividad en la ventana en curso (o futura) dentro del
    # recorte: sigue activa hoy y no cuenta como ausente.
    activas_en_curso = sorted({
        str(filas[i].get(columna_entidad))
        for ventana, indices in zip(
            ventanas, indices_por_ventana, strict=True)
        if not ventana["cerrada"]
        for i in indices
        if not es_vacio(filas[i].get(columna_entidad))})
    por_entidad: dict[str, dict[int, list[int]]] = {}
    for posicion, (_ventana, indices) in enumerate(cerradas):
        for i in indices:
            valor = filas[i].get(columna_entidad)
            if es_vacio(valor):
                continue
            por_entidad.setdefault(str(valor), {}).setdefault(
                posicion, []).append(i)
    acotada_entidades = False
    if len(por_entidad) > 2000:
        acotada_entidades = True
        por_entidad = dict(sorted(
            por_entidad.items(),
            key=lambda par: max(par[1]) if par[1] else -1,
            reverse=True)[:2000])
    serie: dict[str, list[float | None]] = {}
    for entidad, por_posicion in por_entidad.items():
        serie[entidad] = [
            _valor_receta_en_indices(salida, perfil, receta, por_posicion[pos])
            if pos in por_posicion else None
            for pos in range(len(cerradas))]
    return {
        "etiquetas": [v["etiqueta"] for v, _idx in cerradas],
        "claves": [v["clave"] for v, _idx in cerradas],
        "serie": serie,
        "activas_en_curso": activas_en_curso,
        "acotada": acotada or acotada_entidades,
        "motivo_sin_serie": (
            None if cerradas else
            "aún no hay ninguna ventana cerrada que mirar"),
    }


def pares_variacion_receta(
    salida: dict, perfil: dict, receta: dict,
    filtros: list[dict] | None, granularidad: str, ahora: datetime,
) -> dict[str, Any]:
    """Pares actual/anterior de la cifra vigilada.

    Misma receta, mismo recorte fijo y misma cuenta que el
    indicador. Si la última ventana va en curso, el anterior se
    recorta al tramo equivalente transcurrido en los datos (1-15
    contra 1-15) y se declara la cobertura, como la caída fuerte
    comparar medio mes contra el mes entero no es una caída.
    Si el anterior está recortado por el inicio de los datos no hay
    tramo equivalente fiable y se declara, sin inventarlo.
    """
    ventanas, indices_por_ventana, acotada = _cubetas_ventana(
        salida, perfil, filtros, granularidad, ahora)
    filas = salida.get("filas") or []
    temporal = perfil.get("temporal")
    tipo = (_perfil_columna(perfil, temporal).get("tipo") or "fecha") \
        if temporal else "fecha"
    cache = _cache_de(perfil)
    fechas = cache.get("fechas", {}).get(temporal) if temporal else None

    def momento(indice: int) -> datetime | None:
        if fechas is not None:
            return fechas[indice]
        return _fecha(filas[indice].get(temporal), tipo) if temporal else None

    valores = [
        _valor_receta_en_indices(salida, perfil, receta, indices)
        if indices else None
        for indices in indices_por_ventana
    ]
    momentos_recorte = [
        momento(i) for indices in indices_por_ventana for i in indices]
    momentos_recorte = [m for m in momentos_recorte if m is not None]
    desde_datos = min(momentos_recorte) if momentos_recorte else None
    pares: list[dict[str, Any]] = []
    for posicion in range(1, len(ventanas)):
        actual = ventanas[posicion]
        anterior = ventanas[posicion - 1]
        par: dict[str, Any] = {
            "clave": actual["clave"], "etiqueta": actual["etiqueta"],
            "cerrada": bool(actual["cerrada"]),
            "valor": valores[posicion],
            "clave_anterior": anterior["clave"],
            "etiqueta_anterior": anterior["etiqueta"],
            "valor_anterior": valores[posicion - 1],
            "cobertura": 1.0, "equivalente": False, "motivo": "",
        }
        if valores[posicion] is None or valores[posicion - 1] is None:
            sin = actual if valores[posicion] is None else anterior
            par["motivo"] = (
                f"{sin['etiqueta']} no tiene cifra con ese recorte; "
                "no hay variación que calcular y no se salta el hueco "
                "comparando con un periodo más viejo")
            pares.append(par)
            continue
        if actual["cerrada"] or posicion != len(ventanas) - 1:
            pares.append(par)
            continue
        # Última ventana en curso: tramo equivalente del anterior.
        _clave, _etiqueta, inicio = _clave_periodo(
            _fecha_desde_clave(actual["clave"], granularidad), granularidad)
        inicio_anterior = _periodo_anterior(inicio, granularidad)
        hasta = max(
            (momento(i) for i in indices_por_ventana[posicion]
             if momento(i) is not None), default=None)
        if hasta is None:
            par["motivo"] = (
                f"{actual['etiqueta']} aún no tiene filas con fecha "
                "en el recorte: sin tramo equivalente que comparar")
            par["valor_anterior"] = None
            pares.append(par)
            continue
        total_dias = max(
            1, (_siguiente_periodo(inicio, granularidad) - inicio).days)
        if granularidad == "dia" and tipo == "fecha_hora":
            par["cobertura"] = min(
                1.0, (hasta - inicio).total_seconds() / 86400)
        else:
            par["cobertura"] = min(
                1.0, ((hasta.date() - inicio.date()).days + 1) / total_dias)
        if desde_datos is not None and desde_datos > inicio_anterior \
                and posicion - 1 == 0:
            par["valor_anterior"] = None
            par["motivo"] = (
                f"el periodo anterior ({anterior['etiqueta']}) está "
                "recortado por el inicio de los datos: sin comparación "
                "equivalente fiable")
            pares.append(par)
            continue
        if hasta.time() != datetime.min.time():
            corte = inicio_anterior + (hasta - inicio)
            equivalentes = [
                i for i in indices_por_ventana[posicion - 1]
                if momento(i) is not None and momento(i) <= corte]
        else:
            dias = (hasta.date() - inicio.date()).days + 1
            corte = inicio_anterior + timedelta(days=dias)
            equivalentes = [
                i for i in indices_por_ventana[posicion - 1]
                if momento(i) is not None and momento(i) < corte]
        par["equivalente"] = True
        par["valor_anterior"] = (
            _valor_receta_en_indices(salida, perfil, receta, equivalentes)
            if equivalentes else None)
        if par["valor_anterior"] is None:
            par["motivo"] = (
                f"el tramo equivalente de {anterior['etiqueta']} no "
                "tiene cifra con ese recorte: sin comparación fiable")
        pares.append(par)
    return {"pares": pares, "acotada": acotada,
            "ventanas": ventanas}


def _fecha_desde_clave(clave: str, granularidad: str) -> datetime:
    """Inicio de ventana desde su clave ordenable de cubeta."""
    if granularidad == "mes":
        ano, mes = clave.split("-")[:2]
        return datetime(int(ano), int(mes), 1)
    if granularidad == "ano":
        return datetime(int(clave), 1, 1)
    ano, mes, dia = clave.split("-")[:3]
    return datetime(int(ano), int(mes), int(dia))


def contexto_salud_receta(
    salida: dict, perfil: dict, receta: dict,
    filtros: list[dict] | None,
) -> str | None:
    """Extremos/imposibles de la cifra vigilada dentro del recorte.

    Si la cifra incluye
    valores que la salud ya señala, el episodio lo declara en su
    detalle en vez de gritar solo el umbral. La alerta generada
    sigue en su pieza; esto no la duplica como episodio.
    """
    columna_nombre = receta.get("medida") or receta.get("columna")
    if not columna_nombre:
        return None
    columna = _perfil_columna(perfil, columna_nombre)
    extremos = columna.get("extremos") or {}
    buscados = set(extremos.get("valores") or extremos.get("ejemplos") or [])
    if not buscados:
        return None
    filas = salida.get("filas") or []
    cache = _cache_de(perfil)
    numeros = cache.get("numeros", {}).get(columna_nombre)
    presentes = []
    for indice, fila in enumerate(filas):
        if not _pasa_filtros(fila, filtros, perfil):
            continue
        valor = numeros[indice] if numeros is not None else _numero(
            fila.get(columna_nombre), columna.get("tipo") or "numero")
        if valor is not None and valor in buscados:
            presentes.append(valor)
    if not presentes:
        return None
    texto = _texto_extremos_en(columna, presentes)
    if not texto:
        return None
    return (
        "Ojo con la salud de esta cifra: " + texto
        + " La alerta de salud de la pieza lo sigue diciendo en su "
        "sitio; este aviso no la sustituye.")


def _frescura_llana(perfil: dict, ahora: datetime | None = None) -> str:
    """Llegada y ejecución, sin mezclar.

    Antes decía «actualizado hace X» desde la hora de ejecución:
    reejecutar hoy un archivo de hace un mes fingía frescura. Ahora
    manda la llegada de la alimentadora más antigua y la ejecución
    se dice como ejecución. ``ahora`` inyectable para sembrar.
    el dato nuevo, la recarga idéntica y la
    fecha futura se miran por alimentadora, no solo en la más
    antigua, y ninguna esconde a las demás en combinación.
    """
    estado = perfil.get("estado_datos") or {}
    ejecutado = estado.get("ejecutado_en")
    ahora = ahora or datetime.now(UTC)
    if ahora.tzinfo is None:
        ahora = ahora.replace(tzinfo=UTC)
    resumen = _resumen_llegada(perfil, ahora=ahora)
    fuentes = resumen["fuentes"]
    por_nombre = {str(f.get("nombre") or "Fuente"): f for f in fuentes}
    partes: list[str] = []
    if fuentes:
        llegada = _instante(resumen["llegada_en"])
        nombre = resumen["fuente_mas_antigua"]
        if resumen["sin_cargar"]:
            nombres = ", ".join(f"«{n}»" for n in resumen["sin_cargar"])
            partes.append(f"{nombres} aún sin cargar")
        elif llegada and llegada <= ahora:
            if resumen["es_foto"]:
                partes.append(
                    f"datos de foto fija de {_hace((ahora - llegada).total_seconds())}"
                    ", no se actualiza")
            else:
                texto = f"datos llegados {_hace((ahora - llegada).total_seconds())}"
                if len(fuentes) > 1 and nombre:
                    texto += f" (lo más antiguo, «{nombre}»)"
                partes.append(texto)
        # Fecha futura de cualquier alimentadora, aunque una vieja
        # mande el resumen: se declara, no se disfraza de «hace -N»
        # ni se esconde tras la más antigua.
        for nombre_futura in resumen["futuras"]:
            fuente = por_nombre.get(nombre_futura) or {}
            partes.append(
                f"la llegada de «{nombre_futura}» tiene fecha futura "
                f"({_momento_madrid(fuente.get('llegada_en'))}): "
                "revisa el reloj del equipo")
        if resumen["nuevas_sin_ejecutar"]:
            detalle = ", ".join(
                f"«{n}» llegó {_hace((ahora - _instante(por_nombre[n]['llegada_en'])).total_seconds())}"
                for n in resumen["nuevas_sin_ejecutar"])
            partes.append(
                "llegó dato nuevo y lo que se ve es de la ejecución "
                f"anterior ({detalle})")
        elif resumen["identicas_sin_ejecutar"]:
            nombres = ", ".join(
                f"«{n}»" for n in resumen["identicas_sin_ejecutar"])
            partes.append(
                f"la última recarga de {nombres} era idéntica a la "
                "anterior, así que los datos no han cambiado")
    momento_ej = _instante(ejecutado)
    if not ejecutado:
        partes.append("sin ejecutar todavía")
    elif momento_ej and momento_ej > ahora:
        partes.append(
            f"la ejecución tiene fecha futura ({_momento_madrid(ejecutado)}): "
            "revisa el reloj del equipo")
    elif momento_ej:
        partes.append(f"ejecutado {_hace((ahora - momento_ej).total_seconds())}")
    else:
        partes.append(str(estado.get("etiqueta") or "sin ejecutar"))
    texto = " · ".join(partes)
    codigo = estado.get("codigo")
    if codigo and codigo not in ("actual", "sin_ejecutar", "cambios_sin_ejecutar"):
        return f"{estado.get('etiqueta') or 'datos no al día'} · {texto}"
    if codigo == "cambios_sin_ejecutar" and (
        not fuentes
        or (resumen["identicas_sin_ejecutar"]
            and not resumen["solo_recarga_identica"]
            and not resumen["nuevas_sin_ejecutar"])
    ):
        # Cambios que el reloj no explica (un paso editado junto a
        # la recarga idéntica) se declaran; si lo único nuevo es
        # idéntico, no se promete un cambio que no existe.
        return f"{estado.get('etiqueta') or 'cambios sin ejecutar'} · {texto}"
    return texto

def _fin_periodo(inicio: datetime, granularidad: str) -> datetime:
    return _siguiente_periodo(inicio, granularidad) - timedelta(days=1)


def _aviso_periodo_parcial(perfil: dict, seleccion: Any) -> str | None:
    """El último periodo aún no ha terminado en los datos.

    Seis meses completos y un día de julio no es una caída del
    96%: es un periodo incompleto y se dice antes de comparar.
    Solo avisa del periodo que se está mirando (el último), no de
    periodos pasados ya cerrados.
    """
    rango = perfil.get("rango_tiempo") or {}
    if not rango.get("desde") or not rango.get("hasta"):
        return None
    if rango.get("foto_periodica"):
        # Foto mensual/semanal cerrada: el 15 de cada mes es el dato
        # del mes, no un periodo a medias.
        return None
    if seleccion is None:
        return None
    if perfil.get("periodos") is not None and len(perfil["periodos"]) <= 1:
        # Sin periodo anterior no hay comparación equivalente que
        # declarar: un solo día por horas
        # decía «solo un periodo» y a la vez «incompleto;
        # comparación equivalente», contradiciéndose.
        return None
    if seleccion != "ultimo":
        # Un periodo concreto que no es el último ya cerró; si es
        # el último, su clave coincide con la del dato más nuevo.
        periodos = perfil.get("periodos") or []
        if not periodos or seleccion != periodos[-1]["valor"]:
            return None
    granularidad = rango.get("granularidad_comparacion") or "mes"
    if granularidad == "hora":
        return None
    try:
        hasta = datetime.fromisoformat(str(rango["hasta"]))
    except ValueError:
        return None
    _clave, etiqueta, inicio = _clave_periodo(hasta, granularidad)
    fin = _fin_periodo(inicio, granularidad)
    if granularidad == "dia":
        # Día con horas: incompleto si aún no llega a su última
        # hora; sin hora en los datos, el día está cerrado.
        if rango.get("tipo_temporal") != "fecha_hora":
            return None
        if hasta.hour == 23:
            # La última hora del día está en los datos (00-23):
            # no se declara incompleto un día cubierto porque
            # el último dato sea de las 23:15.
            return None
        if hasta.time() >= datetime.max.time().replace(microsecond=0):
            return None
        return (
            f"El último periodo ({etiqueta}) está incompleto: los "
            f"datos llegan hasta las {hasta.strftime('%H:%M')} y el "
            "día no ha terminado. Se compara con el mismo tramo "
            "del día anterior, no con el día completo."
        )
    if hasta.date() >= fin.date():
        return None
    # Concordancia: «la semana», no «el semana»;
    # mes, año y día van con «el».
    nombres = {
        "mes": "el mes", "semana": "la semana",
        "ano": "el año", "dia": "el día",
    }
    return (
        f"El último periodo ({etiqueta}) está incompleto: los datos "
        f"llegan hasta el {hasta.strftime('%d/%m/%Y')} y "
        f"{nombres.get(granularidad, 'el periodo')} termina el "
        f"{fin.strftime('%d/%m/%Y')}. Se compara con el tramo "
        "equivalente del periodo anterior, no con el periodo "
        "completo: el recorte no es una caída ni una subida."
    )


def _aviso_periodo_parcial_corto(perfil: dict, seleccion: Any) -> str | None:
    """Versión visible en tarjeta del periodo incompleto: la frase
    entera sigue en avisos, procedencia y vista ampliada; en la
    tarjeta compacta se recortaba."""
    if not _aviso_periodo_parcial(perfil, seleccion):
        return None
    rango = perfil.get("rango_tiempo") or {}
    hasta = str(rango.get("hasta") or "")[:10]
    fecha = f"{hasta[8:]}/{hasta[5:7]}/{hasta[:4]}" if len(hasta) == 10 else hasta
    return f"Incompleto hasta {fecha}; comparación equivalente."


def _extremo_corto(texto: str | None) -> str | None:
    if not texto:
        return None
    return texto.replace(": incluido tal cual.", " incluido.")


def _avisos_negocio(
    salida: dict, perfil: dict, seleccion: Any, filtros_extra: list[dict] | None
) -> list[tuple[int, str, str, str]]:
    """Alertas de negocio coherentes con los indicadores.

    Una caída del 90% o un «% pagado» en rojo no conviven con un
    «Sin alertas» verde: la pieza de alertas y la cabecera dicen
    lo mismo que el semáforo del indicador.
    """
    avisos: list[tuple[int, str, str, str]] = []
    if not perfil.get("temporal") or seleccion == "todo":
        seleccion_efectiva = seleccion
    else:
        seleccion_efectiva = seleccion or "ultimo"
    parcial = _aviso_periodo_parcial(perfil, seleccion_efectiva)
    cobertura = 1.0
    if parcial:
        rango = perfil.get("rango_tiempo") or {}
        try:
            hasta = datetime.fromisoformat(str(rango["hasta"]))
            granularidad = rango.get("granularidad_comparacion") or "mes"
            _c, _e, inicio = _clave_periodo(hasta, granularidad)
            total_dias = (_siguiente_periodo(inicio, granularidad) - inicio).days
            cobertura = ((hasta.date() - inicio.date()).days + 1) / max(1, total_dias)
        except (ValueError, KeyError):
            cobertura = 0.0
        # Alerta solo si el periodo va muy incompleto; a mitad de
        # mes el aviso vive en el indicador sin pintar ámbar toda
        # la cabecera (la variación normal no es alarma).
        if cobertura < 0.34:
            avisos.append((1, "ambar", "Último periodo incompleto", parcial))
    filas, anteriores, sin_comparacion, indices, indices_ant = _filas_periodo(
        salida, perfil, seleccion_efectiva
    )
    todas = salida.get("filas") or []
    if filtros_extra:
        indices = [i for i in indices if _pasa_filtros(todas[i], filtros_extra, perfil)]
        indices_ant = [i for i in indices_ant if _pasa_filtros(todas[i], filtros_extra, perfil)]
        anteriores = [todas[i] for i in indices_ant]
    cache = _cache_de(perfil)
    medida = perfil.get("medida_principal") or perfil.get("medida_media")
    if medida and anteriores and not sin_comparacion:
        perfil_medida = next((c for c in perfil["columnas"] if c["nombre"] == medida), {})
        numeros = cache.get("numeros", {}).get(medida)

        def agregado(idxs: list[int]) -> float | None:
            valores = (
                [numeros[i] for i in idxs if numeros is not None and numeros[i] is not None]
                if numeros is not None
                else []
            )
            if not valores:
                return None
            if perfil_medida.get("agregacion") in ("media", "porcentaje"):
                return sum(valores) / len(valores)
            return sum(valores)

        actual, anterior = agregado(indices), agregado(indices_ant)
        if actual is not None and anterior:
            variacion = 100 * (actual - anterior) / anterior
            llano = _nombre_llano(medida)
            # La variación ya es equivalente si el periodo va
            # incompleto: una caída aquí no es el recorte. Con
            # cobertura muy baja manda el aviso de incompleto
            # (un solo día no declara caída fuerte).
            if variacion <= -50 and (not parcial or cobertura >= 0.5):
                detalle_caida = (
                    f"De {anterior:,.0f} a {actual:,.0f} en el periodo que miras. "
                    "Mira el desglose para ver qué parte tira hacia abajo."
                ).replace(",", ".")
                if parcial:
                    detalle_caida += f" Ojo: {parcial}"
                avisos.append(
                    (
                        1,
                        "rojo",
                        (f"Caída fuerte de {llano}: {variacion:.0f} % "
                        + ("frente al tramo equivalente del periodo anterior"
                           if parcial else "frente al periodo anterior")
                        ).replace("-", "−"),
                        detalle_caida,
                    )
                )
            elif parcial and variacion <= -20:
                detalle_baja = (
                    f"{llano.capitalize()} baja un {abs(variacion):.0f} % "
                    "frente al tramo equivalente del periodo anterior. "
                    + parcial
                )
                if not any(a[2] == "Último periodo incompleto" for a in avisos):
                    avisos.append((1, "ambar", "Último periodo incompleto", detalle_baja))
            elif not parcial and variacion <= -20:
                avisos.append(
                    (
                        2,
                        "ambar",
                        f"{llano.capitalize()} baja un {abs(variacion):.0f} % "
                        "frente al periodo anterior",
                        f"De {anterior:,.0f} a {actual:,.0f} en el periodo que miras.".replace(
                            ",", "."
                        ),
                    )
                )
    for columna in perfil["columnas"]:
        if columna["rol"] != "booleana" or not columna.get("utilizable", columna["sana"]):
            continue
        booleanos_cache = cache.get("booleanos", {}).get(columna["nombre"])
        if booleanos_cache is None:
            continue
        valores = [booleanos_cache[i] for i in indices if booleanos_cache[i] is not None]
        if not valores:
            continue
        pct = 100 * sum(valores) / len(valores)
        llano = _nombre_llano(columna["nombre"])
        if columna.get("direccion") == "menor_mejor":
            nivel = "rojo" if pct > 50 else "ambar" if pct > 20 else None
            umbral = "verde hasta el 20 %, ámbar hasta el 50 %"
        else:
            nivel = "rojo" if pct < 50 else "ambar" if pct < 80 else None
            umbral = "verde desde el 80 %, ámbar desde el 50 %"
        if nivel:
            avisos.append(
                (
                    1 if nivel == "rojo" else 2,
                    nivel,
                    f"% {llano} en {'ámbar' if nivel == 'ambar' else nivel}: "
                    f"{pct:.0f} % en el periodo que miras",
                    f"Semáforo declarado en su indicador: {umbral}.",
                )
            )
        break
    return avisos


def _avisos_salud(
    salida: dict, perfil: dict, seleccion: Any = "ultimo", filtros_extra: list[dict] | None = None
) -> list[tuple[str, str, str]]:
    """Avisos ordenados por lo que impide decidir, no por columna.

    La medida de dinero/volumen rota y la temporal rota encabezan
    la alerta y la cabecera: antes un
    «pagado» imposible en una columna anterior tapaba que el
    importe estaba roto y no había total en la pantalla.
    """
    # (prioridad, nivel, mensaje, detalle); menor prioridad, antes.
    avisos: list[tuple[int, str, str, str]] = []
    # Extremo y negativos se cuentan en el
    # universo que se mira (periodo + filtros). Con rango ≥200 el
    # −999 quedaba fuera y la alerta seguía «extremo incluido en
    # todas las cifras». Sin filas guardadas completas no se
    # acota: la salud es de la salida entera declarada.
    indices_mirados: list[int] | None = None
    if perfil.get("completo", True):
        _f, _a, _s, indices_mirados, _ia = _filas_periodo(
            salida, perfil, seleccion)
        todas_miradas = salida.get("filas") or []
        if filtros_extra:
            indices_mirados = [
                i for i in indices_mirados
                if _pasa_filtros(todas_miradas[i], filtros_extra, perfil)]

    memo_mirados: dict[str, list[float] | None] = {}

    def valores_mirados(columna: dict) -> list[float] | None:
        if indices_mirados is None:
            return None
        # Una sola pasada por columna y llamada
        # (negativos y extremos miraban la misma columna dos veces).
        if columna["nombre"] in memo_mirados:
            return memo_mirados[columna["nombre"]]
        cache_num = _cache_de(perfil).get("numeros", {}).get(columna["nombre"])
        if cache_num is not None:
            valores = [
                cache_num[i] for i in indices_mirados
                if cache_num[i] is not None]
        else:
            todas_miradas = salida.get("filas") or []
            valores = [
                n for n in (
                    _numero(todas_miradas[i].get(columna["nombre"]),
                            columna["tipo"])
                    for i in indices_mirados)
                if n is not None]
        memo_mirados[columna["nombre"]] = valores
        return valores

    estado = (perfil.get("estado_datos") or {}).get("codigo")
    # Si lo único posterior a la
    # ejecución es una recarga idéntica, las cifras enseñadas son
    # las de esos mismos datos; el chip no promete un cambio que
    # la procedencia niega. Otro cambio a la vez (paso editado,
    # dato nuevo, fecha futura) mantiene el aviso.
    resumen_reloj = _resumen_llegada(perfil, salida)
    solo_identica = (
        estado == "cambios_sin_ejecutar"
        and resumen_reloj["solo_recarga_identica"])
    if estado and estado != "actual" and not solo_identica:
        avisos.append(
            (
                2,
                "ambar",
                "Estos datos no están al día",
                "Es el resultado anterior: pulsa «▶ Ejecutar "
                "transformación» en este Dashboard para decidir con "
                "cifras de hoy.",
            )
        )
    # Fecha futura: el chip no dice
    # «Sin alertas» mientras la cabecera declara una llegada con
    # fecha futura; la alerta nombra esa fuente.
    for nombre_futura in resumen_reloj["futuras"]:
        avisos.append(
            (
                2,
                "ambar",
                f"La llegada de «{nombre_futura}» tiene fecha futura",
                "Revisa el reloj del equipo: esa fecha de llegada "
                "no puede ser de hoy todavía.",
            )
        )
    if perfil.get("limite_modo") == "agregar":
        # Con agregar elegido la cabecera y la
        # pieza alertas dicen agregado, no muestra declarada.
        avisos.append(
            (
                2,
                "ambar",
                "Volumen grande: agregado antes de pintar",
                f"La salida tiene {_miles(perfil['num_filas'])} "
                f"filas y se mira agregada en "
                f"{_miles(perfil['filas_guardadas'])} grupos por mes "
                "y categoría: las sumas conservan el total exacto; "
                "el conteo cuenta grupos.",
            )
        )
    elif not perfil.get("completo", True):
        if perfil.get("muestra_limite") \
                or perfil.get("limite_modo") == "muestra":
            # Muestra de espera dentro del límite: no es
            # volumen grande; se dice espera y dónde deshacerla.
            dentro = int(perfil.get("limite_total_real")
                         or perfil["num_filas"]) <= FILAS_PROMETIDAS
            avisos.append(
                (
                    2,
                    "ambar",
                    ("Muestra declarada por la espera" if dentro
                     else "Volumen grande: muestra declarada"),
                    f"La salida tiene {_miles(perfil['num_filas'])} "
                    f"filas y se miran {_miles(perfil['filas_guardadas'])} "
                    "de muestra repartida: ninguna cifra de la "
                    "muestra es el total; "
                    + ("vuelve a las cifras enteras desde el aviso "
                       "del panel cuando quieras."
                       if dentro else
                       "agregar antes de pintar da el total "
                       "conservado."),
                )
            )
        else:
            avisos.append(
                (
                    2,
                    "ambar",
                    "Volumen grande: solo se guarda una muestra",
                    f"La salida tiene {_miles(perfil['num_filas'])} filas y guardadas "
                    f"{_miles(perfil['filas_guardadas'])}: los agregados del arranque no "
                    "se presentan como totales.",
                )
            )
    descartadas = int(perfil.get("descartadas") or 0)
    if descartadas:
        entrada = int(perfil.get("filas_entrada") or perfil["num_filas"] + descartadas)
        rojo = bool(entrada and descartadas * 4 >= entrada)
        con_descartes = [
            c for c in perfil["columnas"] if c.get("descartadas")]
        detalle_descartes = (
            "Esas filas no están en ninguna cifra de esta pantalla; "
            "revisa en «3 · Trabajo» por qué quedaron fuera."
        )
        if con_descartes:
            # La alerta nombra las columnas que traen los
            # descartes en la primera frase (la visible corta);
            # no figuran sanas en el perfil.
            detalle_descartes = (
                "Columnas con filas descartadas: " + ", ".join(
                    f"«{_nombre_llano(c['nombre'])}» ({_miles(c['descartadas'])})"
                    for c in con_descartes) + ". " + detalle_descartes)
        avisos.append(
            (
                0 if rojo else 2,
                "rojo" if rojo else "ambar",
                f"{_miles(descartadas)} de {_plural(entrada, 'fila', 'filas')} descartadas al ejecutar",
                detalle_descartes,
            )
        )

    def texto_huecos(columna: dict) -> str:
        # Coherente con el desglose: los huecos
        # de la dimensión SÍ entran en el reparto como «sin X»
        # para que el total cuadre; decir que «las cifras suman
        # solo las filas con valor» lo contradecía en pantalla.
        if columna["nombre"] in (
            perfil.get("dimension_explica"),
            perfil.get("segunda_dimension"),
        ):
            return (
                f"En el reparto entran como «sin {_nombre_llano(columna['nombre'])}» "
                "para que el total cuadre; no se reparten entre las "
                "categorías con valor."
            )
        if columna["nombre"] == perfil.get("temporal"):
            return (
                "Un periodo sin valores se declara sin datos, no "
                "como cero, y la línea no puentea el hueco."
            )
        return (
            "Las cifras suman solo las filas con valor; los huecos "
            "no cuentan como cero y un periodo sin valores se "
            "declara sin datos."
        )

    def es_medida_que_manda(columna: dict) -> bool:
        return columna["rol"] == "numerica" and (
            columna.get("es_dinero") or columna.get("es_volumen")
        )

    for columna in perfil["columnas"]:
        manda = es_medida_que_manda(columna) or columna["rol"] == "temporal"
        if columna["rol"] != "texto" and columna["pct_vacios"] >= 50 and columna["vacios"]:
            # Columna rota por huecos (la mitad exacta ya no es
            # sana): se avisa aunque no alimente ninguna
            # pieza; verde con una columna al 50 % vacía sería
            # salud fingida. La frase debe ser verdad: si no
            # alimenta piezas, no se dice que entre en el reparto.
            alimenta = columna["nombre"] in (
                perfil.get("medida_principal"),
                perfil.get("dimension_explica"),
                perfil.get("temporal"),
            )
            if es_medida_que_manda(columna) and not alimenta:
                detalle = (
                    f"Es la medida que debería mandar y con más de la mitad "
                    f"de huecos no se propone el total de «{_nombre_llano(columna['nombre'])}»: "
                    "sumaría solo una parte y parecería el total. "
                    "Corrige en «3 · Trabajo»."
                )
            elif es_medida_que_manda(columna):
                detalle = texto_huecos(columna)
            elif columna["rol"] == "temporal":
                detalle = (
                    "Sin filtro de periodo ni tendencia fiables: el "
                    "desglose sustituye a la tendencia y no se inventa "
                    "comparación. Corrige en «3 · Trabajo»."
                )
            elif alimenta:
                detalle = texto_huecos(columna)
            else:
                detalle = (
                    "No se propone ninguna pieza sobre ella: con la "
                    "mitad o más de huecos no es una columna sana "
                    "para repartir ni para sumar."
                )
            avisos.append(
                (
                    0 if manda else 1 if columna["pct_vacios"] >= 75 else 2,
                    "rojo" if columna["pct_vacios"] >= 75 or manda else "ambar",
                    f"«{_nombre_llano(columna['nombre'])}» está vacía en el "
                    f"{columna['pct_vacios']:.0f} % de las filas",
                    detalle,
                )
            )
        elif columna["rol"] == "temporal" and columna["vacios"]:
            # Fecha con huecos: esas filas quedan fuera del
            # filtro de periodo y de la tendencia; callarlo haría
            # que el total del periodo pareciera el de toda la salida.
            avisos.append(
                (
                    1 if columna["pct_vacios"] >= 25 else 2,
                    "ambar",
                    f"«{_nombre_llano(columna['nombre'])}» falta en el {columna['pct_vacios']:.0f} % de las filas",
                    f"{_plural(columna['vacios'], 'fila', 'filas')} sin fecha quedan "
                    "fuera del filtro de periodo y de la tendencia: las cifras "
                    "del periodo no incluyen esas filas.",
                )
            )
        elif (
            columna["nombre"] in (perfil.get("medida_principal"), perfil.get("dimension_explica"))
            and columna["vacios"]
        ):
            avisos.append(
                (
                    2,
                    "ambar",
                    f"«{_nombre_llano(columna['nombre'])}» tiene {_plural(columna['vacios'], 'hueco', 'huecos')}",
                    texto_huecos(columna),
                )
            )
        elif (
            columna["rol"] != "texto"
            and columna["pct_vacios"] >= 20
            and columna["vacios"]
        ):
            # Huecos del 20-25 % no son columna sana aunque se
            # proponga sobre ella:
            # categoria/importe rotos figuraban sanos en silencio.
            # Una dimensión propuesta (p. ej. el mapa) con un cuarto
            # de huecos no es salud verde: su reparto las enseña
            # como «sin valor» y hay que decirlo.
            avisos.append(
                (
                    2,
                    "ambar",
                    f"«{_nombre_llano(columna['nombre'])}» está vacía en el "
                    f"{columna['pct_vacios']:.0f} % de las filas",
                    texto_huecos(columna)
                    if columna["nombre"]
                    in (perfil.get("dimension_explica"), perfil.get("segunda_dimension"))
                    else "Si se propone su reparto, los huecos entran "
                    f"como «sin {_nombre_llano(columna['nombre'])}» para que el total cuadre."
                    if columna["rol"] in ("geografica", "categorica")
                    else "Las cifras suman solo las filas con valor; "
                    "los huecos no cuentan como cero.",
                )
            )
        # Negativos en dinero/volumen: pueden ser devoluciones,
        # pero no pasan en silencio ni se excluyen. Se
        # cuentan en lo mirado: filtrados fuera no entran en las
        # cifras y no se afirma que cuentan.
        if (
            (columna.get("es_dinero") or columna.get("es_volumen"))
            and columna.get("negativos")
        ):
            mirados_neg = valores_mirados(columna)
            negativos_mirados = (
                sum(1 for v in mirados_neg if v < 0)
                if mirados_neg is not None
                else int(columna["negativos"])
            )
            if negativos_mirados:
                avisos.append(
                    (
                        3,
                        "ambar",
                        f"«{_nombre_llano(columna['nombre'])}» trae "
                        f"{_plural(negativos_mirados, 'valor negativo', 'valores negativos')}",
                        "Cuentan tal cual en las cifras que miras (pueden ser "
                        "devoluciones o ajustes); si no esperabas negativos, "
                        "revísalos en «3 · Trabajo».",
                    )
                )
        if columna["imposibles"]:
            if es_medida_que_manda(columna):
                mensaje = (
                    f"«{_nombre_llano(columna['nombre'])}» está roto: "
                    f"{_plural(columna['imposibles'], 'valor imposible', 'valores imposibles')}"
                )
                detalle = (
                    "Es la medida que debería mandar y esos valores no "
                    f"encajan: no hay total de «{_nombre_llano(columna['nombre'])}» en esta "
                    "pantalla y quedan fuera de las cifras; corrige en "
                    "«3 · Trabajo»."
                )
            elif columna["rol"] == "temporal":
                mensaje = (
                    f"«{_nombre_llano(columna['nombre'])}» está rota: "
                    f"{_plural(columna['imposibles'], 'valor imposible', 'valores imposibles')}"
                )
                detalle = (
                    "Sin filtro de periodo ni tendencia fiables: el "
                    "desglose sustituye a la tendencia y no se inventa "
                    "comparación. Corrige en «3 · Trabajo»."
                )
            else:
                mensaje = (
                    f"«{_nombre_llano(columna['nombre'])}» trae "
                    f"{_plural(columna['imposibles'], 'valor imposible', 'valores imposibles')}"
                )
                detalle = (
                    "No encajan en su tipo y quedan fuera de las cifras; "
                    "corrige en el lienzo de Trabajo."
                )
            avisos.append((0 if manda else 1, "rojo", mensaje, detalle))
    for columna in perfil["columnas"]:
        # Solo si el extremo está en lo mirado; fuera del
        # filtro no entra en ninguna cifra de la pantalla.
        # corrección: sin extremos buscados no se reparsea la
        # columna entera como número (fecha/provincia/cliente
        # costaban 300.000 parseos por recálculo con 100.000
        # filas); el aviso resultante es el mismo: ninguno.
        extremos_col = columna.get("extremos") or {}
        buscados_ext = extremos_col.get("valores") \
            or extremos_col.get("ejemplos")
        if indices_mirados is not None and not buscados_ext:
            continue
        mirados_ext = valores_mirados(columna)
        texto_ext = (
            _texto_extremos_en(columna, mirados_ext)
            if mirados_ext is not None
            else _texto_extremos(columna)
        )
        if texto_ext:
            imposible = bool((columna.get("extremos") or {}).get("imposibles"))
            avisos.append(
                (
                    0 if imposible else 1,
                    "rojo" if imposible else "ambar",
                    texto_ext.split(":")[0],
                    "Incluido tal cual en las cifras que miras para que "
                    "cuadren; corrígelo en «3 · Trabajo» si es error.",
                )
            )
    duplicadas = int(perfil.get("duplicadas") or 0)
    total_filas = int(perfil.get("num_filas") or 0)
    if duplicadas >= 3 and total_filas and duplicadas * 20 >= total_filas:
        # ≥5 % de filas repetidas exactas: por debajo puede ser
        # repetición legítima de un agregado.
        avisos.append(
            (
                3,
                "ambar",
                f"{_plural(duplicadas, 'fila repetida exacta', 'filas repetidas exactas')}",
                "Cuentan tal cual en todas las cifras; si no esperabas "
                "repetidas, quita duplicados en «3 · Trabajo».",
            )
        )
    avisos.extend(_avisos_negocio(salida, perfil, seleccion, filtros_extra))
    orden = {"rojo": 0, "ambar": 1, "verde": 2}
    avisos.sort(key=lambda aviso: (aviso[0], orden[aviso[1]]))
    return [(nivel, mensaje, detalle) for _prio, nivel, mensaje, detalle in avisos]


def _periodo_contexto(perfil: dict) -> str:
    """Periodo llano y corto para la cabecera."""
    rango = perfil.get("rango_tiempo") or {}
    periodo = _plural(int(perfil["num_filas"]), "fila", "filas")
    if rango.get("desde"):
        desde, hasta = str(rango["desde"])[:10], str(rango.get("hasta"))[:10]
        periodo += f" · {desde[8:]}/{desde[5:7]}/{desde[:4]} a {hasta[8:]}/{hasta[5:7]}/{hasta[:4]}"
    elif _texto_temporal_rota(perfil):
        periodo += f" · {_texto_temporal_rota(perfil)}: sin filtro de periodo"
    elif not perfil.get("temporal"):
        periodo += " · sin columna temporal"
    if perfil.get("descartadas"):
        entrada = int(perfil.get("filas_entrada") or perfil["num_filas"] + perfil["descartadas"])
        periodo += f" · {_miles(perfil['descartadas'])} de {_miles(entrada)} descartadas"
    return periodo


def _texto_contexto(salida: dict, perfil: dict) -> str:
    estado = (perfil.get("estado_datos") or {}).get("etiqueta") or "sin ejecutar"
    if _resumen_llegada(perfil, salida)["tarde"]:
        # Ni la pieza de contexto dice
        # «al día» con fuente tarde.
        estado = "fuente tarde según su cadencia declarada"
    return f"{perfil['nombre']} · {_periodo_contexto(perfil)} · {estado}"
