"""Convertir unidades, vencimientos, consumo y calendario laboral."""

import re
import unicodedata
from datetime import date, datetime, timedelta
from decimal import Decimal

from etlmaster.dominio.calendarios import (
    DIAS_SEMANA,
    FRANJA_POR_HORA,
    PERIODO_FESTIVO,
    PERIODO_TARIFARIO,
    TEMPORADA_POR_MES,
    TRIMESTRE_ESCOLAR_POR_MES,
    estructura_por_clave,
)
from etlmaster.dominio.tipos import (
    Columna,
    Tabla,
    es_vacio,
)

from .nodos_ayudas import (
    _columna_existente,
    _decimal_llano,
    _decimal_serie,
    _fecha_de_valor,
    _hoy,
    _lista_columnas,
    _momento_de_valor,
    _nombre_libre,
    _normalizar_numero,
    _numero_o_none,
    _numero_parametro,
    _numero_sin_ceros,
    _salida_serie,
    particionar,
)
from .nodos_catalogo_base import (
    _ALIAS_UNIDAD,
    _UNIDADES,
)
from .nodos_resultado import (
    FilaError,
    ResultadoAccion,
)
from .nodos_series import _momento_solape


def _clave_unidad(texto: object) -> str | None:
    """Unidad escrita en una celda («Kilos», «m³», «litros») como clave.

    Sin acentos, sin espacios ni puntos y con los superíndices en
    cifra, para que «m ³», «m3» y «metros cúbicos» sean lo mismo.
    Lo que no se reconoce devuelve None: nunca se adivina.
    """
    if not isinstance(texto, str):
        return None
    limpio = unicodedata.normalize("NFKD", texto.strip().lower())
    limpio = "".join(c for c in limpio if not unicodedata.combining(c))
    limpio = limpio.replace("³", "3").replace("²", "2").replace("µ", "m")
    limpio = re.sub(r"[\s._/()-]+", "", limpio)
    if limpio in _UNIDADES:
        return limpio
    return _ALIAS_UNIDAD.get(limpio)


def _convertir_unidades(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Convertir unidades»: misma familia, factor exacto en Decimal.

    La unidad de origen es fija para todas las filas o viene en una
    columna, fila a fila. Solo se convierte dentro de la misma
    familia (masa, volumen, longitud, superficie, energía, tiempo);
    para lo demás la persona declara su factor («otra unidad» en el
    origen o en el destino) y la cantidad se multiplica por él, sin
    inventar nada si falta. La convertida sale en columna nueva
    «cantidad (destino)»; la original se conserva salvo que se pida
    lo contrario. Cantidad vacía o no numérica, unidad vacía,
    desconocida o de otra familia van a error con su motivo.
    """
    tabla = entradas[0]
    columna = _columna_existente(tabla, parametros.get("columna"), "columna con la cantidad")
    modo = parametros.get("modo_origen") or "fija"
    if modo not in ("fija", "columna"):
        raise ValueError(
            "Elige si la unidad de origen es la misma en todas las "
            "filas o viene en una columna, fila a fila."
        )
    destino = parametros.get("unidad_destino") or "kg"
    if destino != "propia" and destino not in _UNIDADES:
        raise ValueError(f"«{destino}» no es una unidad de la lista: elige una del desplegable.")
    origen_fijo = parametros.get("unidad_origen") or "g"
    if modo == "fija" and origen_fijo != "propia" and origen_fijo not in _UNIDADES:
        raise ValueError(
            f"«{origen_fijo}» no es una unidad de la lista: elige una del desplegable."
        )
    columna_unidad: Columna | None = None
    if modo == "columna":
        columna_unidad = _columna_existente(
            tabla, parametros.get("columna_unidad"), "columna con la unidad de cada fila"
        )
        if columna_unidad.nombre == columna.nombre:
            raise ValueError(
                f"«{columna.nombre}» no puede ser a la vez la cantidad "
                "y la unidad: elige la columna donde viene escrita la "
                "unidad de cada fila."
            )
    con_factor = destino == "propia" or (modo == "fija" and origen_fijo == "propia")
    factor: Decimal | None = None
    if con_factor:
        factor = _decimal_llano(
            parametros.get("factor_propio"), "tu factor de conversión, por ejemplo 12"
        )
        if factor <= 0:
            raise ValueError(
                "Tu factor tiene que ser mayor que cero: es por cuánto "
                "se multiplica la cantidad, por ejemplo 12 para pasar "
                "cajas de 12 a unidades."
            )
    elif modo == "fija":
        familia_origen = _UNIDADES[origen_fijo][1]
        familia_destino = _UNIDADES[destino][1]
        if familia_origen != familia_destino:
            raise ValueError(
                f"No se puede convertir de {_UNIDADES[origen_fijo][0]} "
                f"({familia_origen}) a {_UNIDADES[destino][0]} "
                f"({familia_destino}): son familias distintas. Si es "
                "una equivalencia tuya, elige «otra unidad» y declara "
                "tu factor."
            )
    conservar = parametros.get("conservar_original", True)
    if not isinstance(conservar, bool):
        conservar = bool(conservar)
    if destino == "propia":
        etiqueta_destino = str(parametros.get("nombre_unidad_propia") or "").strip() or "convertida"
    else:
        etiqueta_destino = _UNIDADES[destino][0]
    usados = set(tabla.nombres())
    nombre_nueva = _nombre_libre(f"{columna.nombre} ({etiqueta_destino})", usados)
    columnas = tuple(c for c in tabla.columnas if conservar or c.nombre != columna.nombre) + (
        Columna(nombre_nueva, "numero"),
    )

    filas: list[dict] = []
    errores: list[tuple[int, FilaError]] = []
    convertidas = 0
    for numero, fila in enumerate(tabla.filas, start=1):
        crudo = fila.get(columna.nombre)
        malas: list[str] = []
        motivos: list[str] = []
        cantidad: Decimal | None = None
        if es_vacio(crudo):
            malas.append(columna.nombre)
            motivos.append(f"«{columna.nombre}» está vacío")
        else:
            try:
                cantidad = _numero_o_none(crudo, columna.nombre)
            except ValueError:
                malas.append(columna.nombre)
                motivos.append(f"«{crudo}» en «{columna.nombre}» no es un número")
        clave_origen: str | None = None
        if factor is None:
            if modo == "fija":
                clave_origen = origen_fijo
            else:
                assert columna_unidad is not None
                texto_unidad = fila.get(columna_unidad.nombre)
                if es_vacio(texto_unidad):
                    malas.append(columna_unidad.nombre)
                    motivos.append(
                        f"«{columna_unidad.nombre}» está vacío y sin unidad "
                        "no se sabe de qué convertir"
                    )
                else:
                    clave_origen = _clave_unidad(texto_unidad)
                    if clave_origen is None:
                        malas.append(columna_unidad.nombre)
                        motivos.append(
                            f"«{texto_unidad}» en «{columna_unidad.nombre}» no es "
                            "una unidad conocida (g, kg, t, ml, l, m³, m, km, "
                            "m², ha, Wh, kWh, min, h…); si es una equivalencia "
                            "tuya, usa «otra unidad» con tu factor"
                        )
                    elif _UNIDADES[clave_origen][1] != _UNIDADES[destino][1]:
                        malas.append(columna_unidad.nombre)
                        motivos.append(
                            f"«{texto_unidad}» es de {_UNIDADES[clave_origen][1]} "
                            f"y el destino {_UNIDADES[destino][0]} es de "
                            f"{_UNIDADES[destino][1]}: no se convierte entre "
                            "familias distintas"
                        )
                        clave_origen = None
        if malas or cantidad is None:
            errores.append(
                (
                    numero,
                    FilaError(
                        dict(fila),
                        tuple(malas),
                        "No se puede convertir: " + " y ".join(motivos) + ".",
                    ),
                )
            )
            continue
        if factor is not None:
            convertido = cantidad * factor
        else:
            assert clave_origen is not None
            convertido = cantidad * _UNIDADES[clave_origen][2] / _UNIDADES[destino][2]
        nueva = dict(fila)
        if not conservar:
            nueva.pop(columna.nombre, None)
        nueva[nombre_nueva] = _normalizar_numero(float(convertido))
        filas.append(nueva)
        convertidas += 1

    if factor is not None:
        detalle = f"multiplicando por tu factor {_numero_sin_ceros(factor)}"
    elif modo == "fija":
        detalle = f"de {_UNIDADES[origen_fijo][0]} a {_UNIDADES[destino][0]}"
    else:
        assert columna_unidad is not None
        detalle = (
            f"desde la unidad de cada fila en «{columna_unidad.nombre}» a {_UNIDADES[destino][0]}"
        )
    avisos = [
        f"Convertidas {convertidas} de {len(tabla.filas)} "
        f"{'fila' if len(tabla.filas) == 1 else 'filas'} de "
        f"«{columna.nombre}» {detalle}, en la columna nueva "
        f"«{nombre_nueva}»"
        + ("." if conservar else f"; la columna original «{columna.nombre}» no se conserva.")
    ]
    if errores:
        avisos.append(
            f"{len(errores)} {'fila' if len(errores) == 1 else 'filas'} "
            "en la salida de error con su motivo: no se han convertido."
        )
    return particionar(
        Tabla(columnas, filas),
        errores_previos=tuple(error for _numero, error in sorted(errores)),
        avisos=tuple(avisos),
    )


def _vencimientos_caducidades(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Calcular días hasta el vencimiento»: días que quedan y estado por fila.

    Referencia hoy en Europe/Madrid o la fecha escrita; umbrales
    «muy pronto» (7) y «próximo» (30) declarados en días. Orden por
    urgencia por defecto: lo más vencido primero, sin fecha al final,
    estable a igual días. Sin fecha queda marcada; fecha que no vale
    va a error con motivo. No envía alertas: es una lista.
    """
    tabla = entradas[0]
    columna = _columna_existente(
        tabla, parametros.get("columna"), "columna con la fecha de vencimiento"
    )
    cruda_referencia = parametros.get("fecha_referencia")
    if cruda_referencia is None or (
        isinstance(cruda_referencia, str) and cruda_referencia.strip().casefold() in ("", "hoy")
    ):
        referencia = _hoy()
    else:
        try:
            referencia = _fecha_de_valor(cruda_referencia)  # type: ignore[arg-type]
        except ValueError as exc:
            raise ValueError(
                f"La fecha de referencia «{cruda_referencia}» no es una "
                "fecha válida: escríbela como 31/12/2026 o déjala "
                "vacía para usar hoy."
            ) from exc
    urgente = _numero_parametro(parametros, "umbral_urgente", 7)
    proximo = _numero_parametro(parametros, "umbral_proximo", 30)
    if urgente < 0 or proximo < 0:
        raise ValueError(
            "Los umbrales de días no pueden ser negativos: «vence muy "
            "pronto» y «próximo» cuentan días desde la fecha de "
            "referencia."
        )
    if urgente > proximo:
        raise ValueError(
            f"«Vence muy pronto» ({urgente} días) no puede llegar más "
            f"lejos que «próximo» ({proximo} días): deja muy pronto "
            "en 7 y próximo en 30, por ejemplo."
        )
    ordenar = parametros.get("ordenar_urgencia", True)
    if not isinstance(ordenar, bool):
        ordenar = bool(ordenar)
    usados = set(tabla.nombres())
    nombre_dias = _nombre_libre("días restantes", usados)
    usados.add(nombre_dias)
    nombre_estado = _nombre_libre("estado del vencimiento", usados)
    columnas = tabla.columnas + (
        Columna(nombre_dias, "entero"),
        Columna(nombre_estado, "texto"),
    )

    filas: list[dict] = []
    errores: list[tuple[int, FilaError]] = []
    conteos = {
        "vencido": 0,
        "vence hoy": 0,
        "vence muy pronto": 0,
        "próximo": 0,
        "vigente": 0,
        "sin fecha": 0,
    }
    for numero, fila in enumerate(tabla.filas, start=1):
        crudo = fila.get(columna.nombre)
        nueva = dict(fila)
        if es_vacio(crudo):
            nueva[nombre_dias] = None
            nueva[nombre_estado] = "sin fecha"
            conteos["sin fecha"] += 1
            filas.append(nueva)
            continue
        try:
            vencimiento = _fecha_de_valor(crudo)
        except ValueError:
            errores.append(
                (
                    numero,
                    FilaError(
                        dict(fila),
                        (columna.nombre,),
                        f"«{crudo}» en «{columna.nombre}» no es una "
                        "fecha válida y no se sabe si está vencido: "
                        "corrige la fecha o déjala vacía si no tiene.",
                    ),
                )
            )
            continue
        dias = (vencimiento - referencia).days
        if dias < 0:
            estado = "vencido"
        elif dias == 0:
            estado = "vence hoy"
        elif dias <= urgente:
            estado = "vence muy pronto"
        elif dias <= proximo:
            estado = "próximo"
        else:
            estado = "vigente"
        nueva[nombre_dias] = dias
        nueva[nombre_estado] = estado
        conteos[estado] += 1
        filas.append(nueva)

    if ordenar:
        # Urgencia: días restantes de menor a mayor; sin fecha, al
        # final. Estable: a igual días manda el orden de llegada.
        filas.sort(
            key=lambda f: (
                f[nombre_dias] is None,
                f[nombre_dias] if f[nombre_dias] is not None else 0,
            )
        )
    detalle = ", ".join(f"{conteos[estado]} {estado}" for estado in conteos if conteos[estado])
    avisos = [
        f"Vencimientos a {referencia.strftime('%d/%m/%Y')}: "
        + (detalle or "sin filas")
        + f", de {len(tabla.filas)} "
        f"{'fila' if len(tabla.filas) == 1 else 'filas'}"
        + ("; lista ordenada por urgencia." if ordenar else ".")
        + " Es una lista para mirar o exportar: no se ha enviado "
        "ninguna alerta."
    ]
    if conteos["sin fecha"]:
        avisos.append(
            f"{conteos['sin fecha']} sin fecha de vencimiento: quedan "
            "marcadas «sin fecha», no se les ha inventado ninguna."
        )
    if errores:
        avisos.append(
            f"{len(errores)} {'fila' if len(errores) == 1 else 'filas'} "
            "en la salida de error con su motivo: su fecha no vale."
        )
    return particionar(
        Tabla(columnas, filas),
        errores_previos=tuple(error for _numero, error in sorted(errores)),
        avisos=tuple(avisos),
    )


def _consumo_entre_lecturas(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Consumo entre lecturas»: diferencia de lecturas acumuladas.

    Cada contador se ordena por fecha (estable a igual fecha) y cada
    fila lleva consumo del periodo, días, consumo por día y estado.
    La primera lectura no tiene consumo. Lectura que baja: a error
    con motivo por defecto y no entra (la siguiente resta de la
    última buena); reinicio declarado consume la lectura nueva
    entera; vuelta de dígitos suma hasta el tope más la nueva.
    Huecos: periodo largo queda con sus días, sin inventar filas.
    """
    tabla = entradas[0]
    grupos = _lista_columnas(tabla, parametros.get("columnas_grupo"), "columnas de contador")
    fecha_nombre = _columna_existente(
        tabla, parametros.get("columna_fecha"), "columna con la fecha de la lectura"
    ).nombre
    columna_lectura = _columna_existente(
        tabla, parametros.get("columna_lectura"), "columna con la lectura acumulada"
    )
    lectura_nombre = columna_lectura.nombre
    if fecha_nombre == lectura_nombre or fecha_nombre in grupos or lectura_nombre in grupos:
        raise ValueError(
            "El contador, la fecha y la lectura deben ser columnas "
            "distintas: el contador dice de quién, la fecha cuándo y "
            "la lectura cuánto marca."
        )
    si_baja = parametros.get("si_baja") or "error"
    if si_baja not in ("error", "reinicio", "vuelta"):
        raise ValueError(
            "Di qué pasa si una lectura baja: es un error, se cambió "
            "el contador (reinicio) o dio la vuelta a sus dígitos."
        )
    tope = None
    if si_baja == "vuelta":
        crudo_tope = parametros.get("tope_contador", 99999)
        try:
            tope = _decimal_serie(crudo_tope, "numero")
        except ValueError as exc:
            raise ValueError(
                "Escribe el tope del contador, por ejemplo 99999 si tiene 5 dígitos."
            ) from exc
        if tope <= 0:
            raise ValueError(
                "El tope del contador debe ser mayor que cero, por "
                "ejemplo 99999 en un contador de 5 dígitos."
            )

    errores: list[tuple[int, FilaError]] = []
    por_grupo: dict[tuple, list[tuple[int, dict, datetime, Decimal]]] = {}
    orden_grupos: list[tuple] = []
    for numero, fila in enumerate(tabla.filas, start=1):
        if grupos and any(es_vacio(fila.get(nombre)) for nombre in grupos):
            errores.append(
                (
                    numero,
                    FilaError(
                        dict(fila),
                        tuple(n for n in grupos if es_vacio(fila.get(n))),
                        "El contador está vacío: sin saber de qué contador es "
                        "esta lectura no se sabe de cuál restarla.",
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
                        f"La fecha está vacía en «{fecha_nombre}»: sin fecha no "
                        "se sabe dónde va esta lectura en la serie.",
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
                        f"«{fecha_nombre}»: esa lectura no puede entrar.",
                    ),
                )
            )
            continue
        cruda_lectura = fila.get(lectura_nombre)
        if es_vacio(cruda_lectura):
            errores.append(
                (
                    numero,
                    FilaError(
                        dict(fila),
                        (lectura_nombre,),
                        f"La lectura está vacía en «{lectura_nombre}»: no se "
                        "inventa un cero, así que esa fila no entra.",
                    ),
                )
            )
            continue
        try:
            lectura = _decimal_serie(cruda_lectura, columna_lectura.tipo)
        except ValueError:
            errores.append(
                (
                    numero,
                    FilaError(
                        dict(fila),
                        (lectura_nombre,),
                        f"«{cruda_lectura}» en «{lectura_nombre}» no es un "
                        "número y no se puede restar de la lectura anterior.",
                    ),
                )
            )
            continue
        if lectura < 0:
            errores.append(
                (
                    numero,
                    FilaError(
                        dict(fila),
                        (lectura_nombre,),
                        f"La lectura «{cruda_lectura}» en «{lectura_nombre}» es "
                        "negativa: un contador acumulado no marca negativo, "
                        "revisa si es un consumo ya calculado.",
                    ),
                )
            )
            continue
        clave = tuple(fila.get(nombre) for nombre in grupos)
        if clave not in por_grupo:
            por_grupo[clave] = []
            orden_grupos.append(clave)
        por_grupo[clave].append((numero, fila, momento, lectura))

    usados = set(tabla.nombres())
    nombre_consumo = _nombre_libre("consumo del periodo", usados)
    usados.add(nombre_consumo)
    nombre_dias = _nombre_libre("días del periodo", usados)
    usados.add(nombre_dias)
    nombre_por_dia = _nombre_libre("consumo por día", usados)
    usados.add(nombre_por_dia)
    nombre_estado = _nombre_libre("estado de la lectura", usados)
    columnas = tabla.columnas + (
        Columna(nombre_consumo, "numero"),
        Columna(nombre_dias, "numero"),
        Columna(nombre_por_dia, "numero"),
        Columna(nombre_estado, "texto"),
    )
    filas: list[dict] = []
    periodos = reinicios = vueltas = huecos = mismo_dia = 0
    total_consumo = Decimal(0)
    for clave in orden_grupos:
        serie = sorted(por_grupo[clave], key=lambda item: (item[2], item[0]))
        anterior: tuple[datetime, Decimal] | None = None
        for numero, fila, momento, lectura in serie:
            nueva = dict(fila)
            if anterior is None:
                nueva[nombre_consumo] = None
                nueva[nombre_dias] = None
                nueva[nombre_por_dia] = None
                nueva[nombre_estado] = "primera lectura"
                filas.append(nueva)
                anterior = (momento, lectura)
                continue
            momento_ant, lectura_ant = anterior
            dias = Decimal(str((momento - momento_ant).total_seconds())) / Decimal(86400)
            if lectura < lectura_ant and si_baja == "error":
                errores.append(
                    (
                        numero,
                        FilaError(
                            dict(fila),
                            (lectura_nombre,),
                            f"La lectura baja de {_numero_sin_ceros(lectura_ant)} a "
                            f"{_numero_sin_ceros(lectura)} en «{lectura_nombre}»: un "
                            "contador no baja solo. Si se cambió el contador o dio "
                            "la vuelta a sus dígitos, dilo en la opción del paso; "
                            "si no, corrige la lectura.",
                        ),
                    )
                )
                continue
            if lectura < lectura_ant and si_baja == "reinicio":
                consumo = lectura
                estado = "reinicio de contador"
                reinicios += 1
            elif lectura < lectura_ant and si_baja == "vuelta":
                assert tope is not None
                if lectura_ant > tope or lectura > tope:
                    errores.append(
                        (
                            numero,
                            FilaError(
                                dict(fila),
                                (lectura_nombre,),
                                f"La lectura supera el tope declarado "
                                f"({_numero_sin_ceros(tope)}): revisa el tope del "
                                "contador, porque así la vuelta no cuadra.",
                            ),
                        )
                    )
                    continue
                # Paso por el cero: un dígito más que el tope (99999 -> 100000).
                paso = Decimal(1)
                while paso <= tope:
                    paso *= 10
                consumo = (paso - lectura_ant) + lectura
                estado = "vuelta de contador"
                vueltas += 1
            else:
                consumo = lectura - lectura_ant
                estado = "normal"
            periodos += 1
            total_consumo += consumo
            if dias > 45:
                huecos += 1
            if dias == 0:
                mismo_dia += 1
            nueva[nombre_consumo] = _salida_serie(consumo)
            nueva[nombre_dias] = _salida_serie(dias)
            nueva[nombre_por_dia] = (
                _salida_serie(consumo / dias, redondear=True) if dias > 0 else None
            )
            nueva[nombre_estado] = estado
            filas.append(nueva)
            anterior = (momento, lectura)

    avisos = [
        f"Consumo entre lecturas: {periodos} "
        f"{'periodo' if periodos == 1 else 'periodos'} en "
        f"{len(orden_grupos)} {'contador' if len(orden_grupos) == 1 else 'contadores'}, "
        f"consumo total {_numero_sin_ceros(total_consumo)} según "
        f"«{lectura_nombre}»; la primera lectura de cada contador no "
        "tiene consumo, no se ha inventado desde cero."
    ]
    if reinicios:
        avisos.append(
            f"{reinicios} reinicio(s) de contador declarados: "
            "el consumo de ese periodo es la lectura nueva entera."
        )
    if vueltas:
        avisos.append(
            f"{vueltas} vuelta(s) de contador declaradas con tope "
            f"{_numero_sin_ceros(tope)}: consumo calculado pasando por cero."
        )
    if huecos:
        avisos.append(
            f"{huecos} periodo(s) de más de 45 días: posible hueco "
            "de lecturas; quedan con sus días reales, sin inventar filas."
        )
    if mismo_dia:
        avisos.append(
            f"{mismo_dia} periodo(s) de 0 días (dos lecturas el mismo "
            "momento): consumo por día vacío, no se divide entre cero."
        )
    if errores:
        avisos.append(
            f"{len(errores)} {'fila' if len(errores) == 1 else 'filas'} "
            "en la salida de error con su motivo: no han entrado "
            "en la serie."
        )
    return particionar(
        Tabla(columnas, filas),
        errores_previos=tuple(error for _numero, error in sorted(errores)),
        avisos=tuple(avisos),
    )


_FECHA_EN_TEXTO = re.compile(r"^(\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4})")


def _fecha_parametro(parametros: dict, clave: str, papel: str) -> date:
    """Fecha escrita en un parámetro, o error llano si falta o no vale."""
    crudo = parametros.get(clave)
    if crudo is None or (isinstance(crudo, str) and not crudo.strip()):
        raise ValueError(f"Escribe la fecha {papel} del calendario, por ejemplo 01/01/2027.")
    try:
        return _fecha_de_valor(crudo)  # type: ignore[arg-type]
    except ValueError as exc:
        raise ValueError(
            f"La fecha {papel} «{crudo}» no es una fecha válida: escríbela como 01/01/2027."
        ) from exc


def _texto_parametro(parametros: dict, clave: str, por_defecto: str = "") -> str:
    crudo = parametros.get(clave)
    if crudo is None:
        return por_defecto
    if not isinstance(crudo, str):
        raise ValueError(f"«{clave}» debe ser texto.")
    return crudo.strip()


def _festivos_declarados(texto: str) -> dict[date, list[tuple[str, str]]]:
    """Festivos y tramos escritos por la persona, día a día.

    Formato: entradas separadas por «;» o salto de línea, cada una
    «fecha nombre» o «fecha..fecha nombre» para un tramo de cierre.
    """
    por_dia: dict[date, list[tuple[str, str]]] = {}
    for entrada in re.split(r"[;\n]+", texto):
        entrada = entrada.strip()
        if not entrada:
            continue
        coincidencia = _FECHA_EN_TEXTO.match(entrada)
        if coincidencia is None:
            raise ValueError(
                f"«{entrada}» no empieza por una fecha: escribe cada "
                "festivo como «01/01/2027 Año Nuevo» y cada tramo "
                "como «01/08/2027..15/08/2027 Cierre», separados por «;»."
            )
        try:
            inicio = _fecha_de_valor(coincidencia.group(1))
        except ValueError as exc:
            raise ValueError(
                f"«{coincidencia.group(1)}» en los festivos no es una fecha válida."
            ) from exc
        resto = entrada[coincidencia.end() :].strip()
        fin = inicio
        tipo = "festivo"
        if resto.startswith(".."):
            resto = resto[2:].strip()
            coincidencia_fin = _FECHA_EN_TEXTO.match(resto)
            if coincidencia_fin is None:
                raise ValueError(
                    f"El tramo «{entrada}» no dice hasta qué fecha llega: "
                    "escríbelo como «01/08/2027..15/08/2027 Cierre»."
                )
            try:
                fin = _fecha_de_valor(coincidencia_fin.group(1))
            except ValueError as exc:
                raise ValueError(
                    f"«{coincidencia_fin.group(1)}» en el tramo no es una fecha válida."
                ) from exc
            resto = resto[coincidencia_fin.end() :].strip()
            tipo = "cierre"
            if fin < inicio:
                raise ValueError(
                    f"El tramo «{entrada}» termina antes de empezar: revisa las dos fechas."
                )
            if (fin - inicio).days > 366:
                raise ValueError(
                    f"El tramo «{entrada}» pasa de un año: divídelo o revisa las fechas."
                )
        nombre = resto or ("Cierre" if tipo == "cierre" else "Festivo")
        dia = inicio
        while dia <= fin:
            por_dia.setdefault(dia, []).append((tipo, nombre))
            dia += timedelta(days=1)
    return por_dia


def _crear_calendario(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Crear un calendario»: tabla visible con procedencia por fila.

    Mecanismo genérico del híbrido: estructura de dominio como dato
    (laboral, turnos, tarifario ilustrativo, escolar, ejercicio),
    festivos y tramos de la persona, sin contenido oficial precargado.
    """
    estructura = estructura_por_clave(
        _texto_parametro(parametros, "tipo_calendario", "laboral") or "laboral"
    )
    nombre = _texto_parametro(parametros, "nombre", "Mi calendario") or "Mi calendario"
    ambito = _texto_parametro(parametros, "ambito")
    desde = _fecha_parametro(parametros, "desde", "de inicio")
    hasta = _fecha_parametro(parametros, "hasta", "de fin")
    if hasta < desde:
        raise ValueError(
            f"El calendario termina el {hasta.strftime('%d/%m/%Y')} antes de "
            f"empezar el {desde.strftime('%d/%m/%Y')}: revisa las fechas."
        )
    dias = (hasta - desde).days + 1
    if estructura.clave == "tarifario" and dias > 366:
        raise ValueError(
            f"Un calendario tarifario de {dias} días serían {dias * 24} "
            "filas por horas: crea un año cada vez (366 días como mucho)."
        )
    if dias > 1827:
        raise ValueError(
            f"Un calendario de {dias} días pasa de cinco años: crea uno "
            "por año o por vigencia, como se revisan los festivos."
        )
    regla = _texto_parametro(parametros, "dias_laborables", "lunes_viernes")
    laborables_semana: set[int] | None = {
        "lunes_viernes": {0, 1, 2, 3, 4},
        "lunes_sabado": {0, 1, 2, 3, 4, 5},
        "todos": set(range(7)),
        "sin_declarar": None,
    }.get(regla, {0, 1, 2, 3, 4})
    festivos = _festivos_declarados(_texto_parametro(parametros, "festivos"))
    fuera = sum(1 for dia in festivos if dia < desde or dia > hasta)
    patron = [
        parte.strip()
        for parte in _texto_parametro(
            parametros,
            "patron_turnos",
            "mañana, mañana, tarde, tarde, noche, noche, descanso, descanso",
        ).split(",")
        if parte.strip()
    ]
    if estructura.clave == "turnos" and not patron:
        raise ValueError(
            "Escribe el patrón de turnos que se repite, por ejemplo "
            "«mañana, mañana, tarde, tarde, noche, noche, descanso, descanso»."
        )
    minutos_turno = _numero_parametro(parametros, "minutos_turno", 480)
    minutos_descanso = _numero_parametro(parametros, "minutos_descanso", 30)
    if minutos_turno < 0 or minutos_descanso < 0 or minutos_descanso > minutos_turno:
        raise ValueError(
            "Los minutos de turno y descanso no encajan: el descanso no "
            "puede pasar del turno ni ser negativo."
        )
    inicio_ejercicio = (7, 1)
    if estructura.clave == "ejercicio":
        crudo_inicio = _texto_parametro(parametros, "inicio_ejercicio", "01/07")
        partes = crudo_inicio.split("/")
        try:
            dia_inicio, mes_inicio = int(partes[0]), int(partes[1])
            date(2024, mes_inicio, dia_inicio)
        except (ValueError, IndexError) as exc:
            raise ValueError(
                f"«{crudo_inicio}» no dice cuándo empieza el ejercicio: "
                "escríbelo como día/mes, por ejemplo 01/07."
            ) from exc
        inicio_ejercicio = (mes_inicio, dia_inicio)
    fuente = _texto_parametro(parametros, "fuente") or "sin fuente declarada"
    version = _texto_parametro(parametros, "version", "1") or "1"
    vigencia = f"{desde.strftime('%d/%m/%Y')} a {hasta.strftime('%d/%m/%Y')}"

    columnas = (
        Columna("fecha", "fecha"),
        Columna("hora", "entero"),
        Columna("día de la semana", "texto"),
        Columna("nombre", "texto"),
        Columna("tipo", "texto"),
        Columna("ámbito", "texto"),
        Columna("es laborable", "si_no"),
        Columna("periodo", "texto"),
        Columna("turno", "texto"),
        Columna("minutos planificados", "entero"),
        Columna("calendario", "texto"),
        Columna("vigencia", "texto"),
        Columna("fuente", "texto"),
        Columna("versión", "texto"),
        Columna("notas", "texto"),
    )
    filas: list[dict] = []
    solapes = 0
    dias_festivos = 0
    for desplazamiento in range(dias):
        dia = desde + timedelta(days=desplazamiento)
        declarados = festivos.get(dia, [])
        if len(declarados) > 1:
            solapes += 1
        if declarados:
            dias_festivos += 1
        turno = ""
        minutos: int | None = None
        periodo = ""
        notas = ""
        if estructura.clave == "turnos":
            turno = patron[desplazamiento % len(patron)]
            es_laborable: bool | None = turno.casefold() != "descanso"
            minutos = minutos_turno - minutos_descanso if es_laborable else 0
            tipo_dia = "descanso" if not es_laborable else "turno"
        elif laborables_semana is None:
            es_laborable = None
            tipo_dia = "sin comprobar"
        else:
            es_laborable = dia.weekday() in laborables_semana
            tipo_dia = "laborable" if es_laborable else "no laborable"
        if estructura.clave == "escolar":
            periodo = TRIMESTRE_ESCOLAR_POR_MES[dia.month]
            notas = "Estructura escolar ilustrativa: ajusta los no lectivos a tu centro."
        if estructura.clave == "ejercicio":
            mes_inicio, dia_inicio = inicio_ejercicio
            anno = dia.year if (dia.month, dia.day) >= (mes_inicio, dia_inicio) else dia.year - 1
            meses = (dia.year - anno) * 12 + dia.month - mes_inicio
            if dia.day < dia_inicio:
                meses -= 1
            periodo = f"ejercicio {anno}-{anno + 1} · trimestre {meses // 3 + 1}"
        if declarados:
            # Festivo o cierre manda sobre la regla semanal y el turno
            # queda escrito: no se esconde ninguna de las dos cosas.
            es_laborable = False
            tipo_dia = declarados[0][0]
            if estructura.clave == "turnos":
                minutos = 0
            if len(declarados) > 1:
                notas = (
                    "Solape en este día: "
                    + " y ".join(f"{tipo} «{nombre_dia}»" for tipo, nombre_dia in declarados)
                    + "."
                )
        base = {
            "fecha": dia.isoformat(),
            "día de la semana": DIAS_SEMANA[dia.weekday()],
            "nombre": " + ".join(nombre_dia for _tipo, nombre_dia in declarados),
            "tipo": tipo_dia,
            "ámbito": ambito,
            "es laborable": es_laborable,
            "periodo": periodo,
            "turno": turno,
            "minutos planificados": minutos,
            "calendario": nombre,
            "vigencia": vigencia,
            "fuente": fuente,
            "versión": version,
            "notas": notas,
        }
        if estructura.clave == "tarifario":
            temporada = TEMPORADA_POR_MES[dia.month]
            for hora in range(24):
                fila = dict(base)
                fila["hora"] = hora
                fila["periodo"] = (
                    PERIODO_FESTIVO
                    if es_laborable is False
                    else PERIODO_TARIFARIO[(temporada, FRANJA_POR_HORA[hora])]
                )
                fila["notas"] = (
                    "Periodo ilustrativo, no normativo: sustituye esta "
                    "estructura por la tabla de tu tarifa y zona."
                )
                filas.append(fila)
        else:
            fila = dict(base)
            fila["hora"] = None
            filas.append(fila)
    avisos = [
        f"Calendario «{nombre}» creado: {len(filas)} "
        f"{'fila' if len(filas) == 1 else 'filas'} con vigencia {vigencia}"
        + (f", ámbito {ambito}" if ambito else "")
        + f", fuente: {fuente}, versión {version}. "
        f"{dias_festivos} días con festivo o cierre declarado."
    ]
    if estructura.ilustrativa:
        avisos.append(
            f"«{estructura.nombre}» es una estructura ilustrativa, no "
            "normativa: ajusta festivos, tramos y reglas a tu sitio "
            "antes de usarla para decidir o facturar."
        )
    if fuente == "sin fuente declarada":
        avisos.append(
            "Sin fuente declarada: el calendario lo dice en cada fila. "
            "Escribe de dónde salieron las fechas para poder defenderlo."
        )
    if solapes:
        avisos.append(
            f"{solapes} {'día con solape' if solapes == 1 else 'días con solape'} "
            "de festivos o tramos: la fila lleva todos los nombres y la nota lo dice."
        )
    if fuera:
        avisos.append(
            f"{fuera} {'festivo o tramo' if fuera == 1 else 'festivos o tramos'} "
            "fuera de la vigencia no han entrado en el calendario."
        )
    if laborables_semana is None and estructura.clave != "turnos":
        avisos.append(
            "Sin regla de días laborables declarada: cada día queda sin "
            "comprobar salvo festivo o cierre; no se ha supuesto lunes a viernes."
        )
    return particionar(Tabla(columnas, filas), avisos=tuple(avisos))


def _normalizar_nombre(texto: str) -> str:
    return "".join(
        caracter
        for caracter in unicodedata.normalize("NFKD", texto.strip().casefold())
        if not unicodedata.combining(caracter)
    )


def _columna_calendario(tabla: Tabla, *nombres: str) -> str | None:
    buscados = {_normalizar_nombre(nombre) for nombre in nombres}
    for columna in tabla.columnas:
        if _normalizar_nombre(columna.nombre) in buscados:
            return columna.nombre
    return None


def _laborable_de_calendario(fila: dict, columna: str | None, tipo: str) -> bool | None:
    if columna is not None and not es_vacio(fila.get(columna)):
        valor = fila[columna]
        if isinstance(valor, bool):
            return valor
        texto = _normalizar_nombre(str(valor))
        if texto in ("si", "true", "1", "laborable", "lectivo"):
            return True
        if texto in ("no", "false", "0", "no laborable", "festivo", "cierre"):
            return False
        return None
    texto_tipo = _normalizar_nombre(tipo)
    if texto_tipo in ("festivo", "cierre", "no laborable", "descanso", "no lectivo"):
        return False
    if texto_tipo in ("laborable", "lectivo", "turno"):
        return True
    return None


def _aplicar_calendario(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Aplicar un calendario»: marcar, excluir, desplazar o contar.

    El calendario puede ser el de «Crear un calendario» o uno
    importado por la persona. Fecha fuera de cobertura = sin
    comprobar; contradicción entre filas o capas = conflicto visible;
    nunca se elige en silencio ni se supone laborable.
    """
    datos, calendario = entradas
    columna = _columna_existente(
        datos, parametros.get("columna"), "columna con la fecha en tus datos"
    )
    cruda_fecha_cal = parametros.get("fecha_secundaria")
    if cruda_fecha_cal:
        columna_fecha_cal = _columna_existente(
            calendario, cruda_fecha_cal, "columna de fecha en el calendario"
        ).nombre
    else:
        encontrada = _columna_calendario(calendario, "fecha", "día", "dia")
        if encontrada is None:
            raise ValueError(
                "El calendario no tiene una columna «fecha»: elige cuál "
                "de sus columnas es la fecha de cada día."
            )
        columna_fecha_cal = encontrada
    col_nombre = _columna_calendario(calendario, "nombre")
    col_tipo = _columna_calendario(calendario, "tipo")
    col_laborable = _columna_calendario(calendario, "es laborable", "laborable")
    col_periodo = _columna_calendario(calendario, "periodo", "período")
    col_ambito = _columna_calendario(calendario, "ámbito", "ambito")
    col_hora = _columna_calendario(calendario, "hora")
    col_fuente = _columna_calendario(calendario, "fuente")
    col_version = _columna_calendario(calendario, "versión", "version")
    ambito = _texto_parametro(parametros, "ambito")
    if ambito and col_ambito is None:
        raise ValueError(
            f"Has pedido el ámbito «{ambito}» pero el calendario no "
            "tiene columna «ámbito» para distinguirlo."
        )
    modo = _texto_parametro(parametros, "modo", "marcar") or "marcar"
    if modo not in ("marcar", "excluir"):
        raise ValueError("Elige marcar los no laborables o excluirlos.")
    desplazar = _texto_parametro(parametros, "desplazar", "no") or "no"
    if desplazar not in ("no", "siguiente", "anterior"):
        raise ValueError("Elige sin desplazar, al siguiente laborable o al anterior.")
    cruda_hasta = parametros.get("columna_hasta")
    columna_hasta = (
        _columna_existente(datos, cruda_hasta, "columna de fecha final").nombre
        if cruda_hasta
        else None
    )

    # Índice del calendario: (fecha, hora o None) → entradas del día.
    indice: dict[tuple[date, int | None], list[dict]] = {}
    fechas_cal: list[date] = []
    filas_cal_invalidas = 0
    for fila in calendario.filas:
        if ambito and _normalizar_nombre(str(fila.get(col_ambito) or "")) != _normalizar_nombre(
            ambito
        ):
            continue
        cruda = fila.get(columna_fecha_cal)
        if es_vacio(cruda):
            filas_cal_invalidas += 1
            continue
        try:
            dia = _fecha_de_valor(cruda)
        except ValueError:
            filas_cal_invalidas += 1
            continue
        hora: int | None = None
        if col_hora is not None and not es_vacio(fila.get(col_hora)):
            try:
                hora = int(float(str(fila[col_hora]).replace(",", ".")))
            except ValueError:
                filas_cal_invalidas += 1
                continue
        tipo = str(fila.get(col_tipo) or "") if col_tipo else ""
        entrada = {
            "laborable": _laborable_de_calendario(fila, col_laborable, tipo),
            "nombre": str(fila.get(col_nombre) or "") if col_nombre else "",
            "tipo": tipo,
            "periodo": str(fila.get(col_periodo) or "") if col_periodo else "",
            "fuente": str(fila.get(col_fuente) or "") if col_fuente else "",
            "version": str(fila.get(col_version) or "") if col_version else "",
        }
        indice.setdefault((dia, hora), []).append(entrada)
        fechas_cal.append(dia)

    def estado_dia(dia: date, hora: int | None) -> tuple[str, dict | None]:
        """laborable / no laborable / sin comprobar / conflicto + entrada."""
        entradas_dia = indice.get((dia, hora))
        if entradas_dia is None and hora is not None:
            entradas_dia = indice.get((dia, None))
        if not entradas_dia:
            return "sin comprobar", None
        firmas = {
            (entrada["laborable"], entrada["tipo"], entrada["periodo"]) for entrada in entradas_dia
        }
        if len(firmas) > 1:
            return "conflicto en el calendario", entradas_dia[0]
        laborable = entradas_dia[0]["laborable"]
        if laborable is True:
            return "sí", entradas_dia[0]
        if laborable is False:
            return "no", entradas_dia[0]
        return "sin comprobar", entradas_dia[0]

    def laborable_en(dia: date) -> bool | None:
        estados = {
            estado_dia(dia, hora)[0] for (fecha_indice, hora) in indice if fecha_indice == dia
        }
        if estados == {"sí"}:
            return True
        if estados and estados <= {"no"}:
            return False
        return None

    usados = set(datos.nombres())
    nombre_laborable = _nombre_libre("es laborable", usados)
    usados.add(nombre_laborable)
    nombre_dia = _nombre_libre("nombre del día", usados)
    usados.add(nombre_dia)
    nombre_tipo = _nombre_libre("tipo de día", usados)
    usados.add(nombre_tipo)
    nombre_periodo = _nombre_libre("periodo", usados)
    usados.add(nombre_periodo)
    columnas = datos.columnas + (
        Columna(nombre_laborable, "texto"),
        Columna(nombre_dia, "texto"),
        Columna(nombre_tipo, "texto"),
        Columna(nombre_periodo, "texto"),
    )
    nombre_ajustada = ""
    if desplazar != "no":
        nombre_ajustada = _nombre_libre("fecha ajustada", usados)
        usados.add(nombre_ajustada)
        columnas += (Columna(nombre_ajustada, "fecha"),)
    nombre_conteo = nombre_sin = ""
    if columna_hasta:
        nombre_conteo = _nombre_libre("días laborables", usados)
        usados.add(nombre_conteo)
        nombre_sin = _nombre_libre("días sin comprobar", usados)
        columnas += (Columna(nombre_conteo, "entero"), Columna(nombre_sin, "entero"))

    filas: list[dict] = []
    errores: list[tuple[int, FilaError]] = []
    conteos = {
        "sí": 0,
        "no": 0,
        "sin comprobar": 0,
        "conflicto en el calendario": 0,
        "sin fecha": 0,
    }
    excluidas = 0
    sin_ajuste = 0
    for numero, fila in enumerate(datos.filas, start=1):
        crudo = fila.get(columna.nombre)
        nueva = dict(fila)
        if es_vacio(crudo):
            conteos["sin fecha"] += 1
            nueva[nombre_laborable] = "sin fecha"
            nueva[nombre_dia] = nueva[nombre_tipo] = nueva[nombre_periodo] = ""
            if nombre_ajustada:
                nueva[nombre_ajustada] = None
            if columna_hasta:
                nueva[nombre_conteo] = nueva[nombre_sin] = None
            filas.append(nueva)
            continue
        try:
            momento, con_hora = _momento_de_valor(crudo)
        except ValueError:
            errores.append(
                (
                    numero,
                    FilaError(
                        dict(fila),
                        (columna.nombre,),
                        f"«{crudo}» en «{columna.nombre}» no es una fecha "
                        "válida y no se puede comprobar contra el calendario.",
                    ),
                )
            )
            continue
        dia = momento.date() if isinstance(momento, datetime) else momento
        hora = momento.hour if con_hora and isinstance(momento, datetime) else None
        estado, entrada = estado_dia(dia, hora)
        conteos[estado] += 1
        if modo == "excluir" and estado == "no":
            excluidas += 1
            continue
        nueva[nombre_laborable] = estado
        nueva[nombre_dia] = entrada["nombre"] if entrada else ""
        nueva[nombre_tipo] = entrada["tipo"] if entrada else ""
        nueva[nombre_periodo] = entrada["periodo"] if entrada else ""
        if nombre_ajustada:
            ajustada: date | None = dia if estado == "sí" else None
            if estado == "no" and fechas_cal:
                paso = timedelta(days=1 if desplazar == "siguiente" else -1)
                candidato = dia + paso
                limite = max(fechas_cal) if desplazar == "siguiente" else min(fechas_cal)
                while (candidato - limite).days * paso.days <= 0:
                    if laborable_en(candidato) is True:
                        ajustada = candidato
                        break
                    candidato += paso
            if ajustada is None and estado in ("no", "sin comprobar", "conflicto en el calendario"):
                sin_ajuste += 1
            nueva[nombre_ajustada] = ajustada.isoformat() if ajustada else None
        if columna_hasta:
            crudo_hasta = fila.get(columna_hasta)
            if es_vacio(crudo_hasta):
                nueva[nombre_conteo] = nueva[nombre_sin] = None
            else:
                try:
                    hasta = _fecha_de_valor(crudo_hasta)
                except ValueError:
                    errores.append(
                        (
                            numero,
                            FilaError(
                                dict(fila),
                                (columna_hasta,),
                                f"«{crudo_hasta}» en «{columna_hasta}» no es "
                                "una fecha válida para contar días laborables.",
                            ),
                        )
                    )
                    continue
                if hasta < dia:
                    errores.append(
                        (
                            numero,
                            FilaError(
                                dict(fila),
                                (columna_hasta,),
                                "La fecha final va antes que la inicial: no "
                                "se cuentan días laborables hacia atrás.",
                            ),
                        )
                    )
                    continue
                if (hasta - dia).days > 3660:
                    errores.append(
                        (
                            numero,
                            FilaError(
                                dict(fila),
                                (columna_hasta,),
                                "El rango pasa de diez años: divídelo para "
                                "contar los días laborables.",
                            ),
                        )
                    )
                    continue
                laborables = sin_comprobar = 0
                cursor = dia
                while cursor <= hasta:
                    es = laborable_en(cursor)
                    if es is True:
                        laborables += 1
                    elif es is None:
                        sin_comprobar += 1
                    cursor += timedelta(days=1)
                nueva[nombre_conteo] = laborables
                nueva[nombre_sin] = sin_comprobar
        filas.append(nueva)

    cobertura = (
        f"del {min(fechas_cal).strftime('%d/%m/%Y')} al {max(fechas_cal).strftime('%d/%m/%Y')}"
        if fechas_cal
        else "sin fechas válidas"
    )
    fuentes = sorted(
        {
            entrada["fuente"]
            for entradas_dia in indice.values()
            for entrada in entradas_dia
            if entrada["fuente"]
        }
    )
    versiones = sorted(
        {
            entrada["version"]
            for entradas_dia in indice.values()
            for entrada in entradas_dia
            if entrada["version"]
        }
    )
    detalle = ", ".join(
        f"{conteos[estado]} {etiqueta}"
        for estado, etiqueta in (
            ("sí", "laborables"),
            ("no", "no laborables"),
            ("sin comprobar", "sin comprobar"),
            ("conflicto en el calendario", "en conflicto"),
            ("sin fecha", "sin fecha"),
        )
        if conteos[estado]
    )
    avisos = [
        f"Calendario aplicado (cobertura {cobertura}"
        + (f", ámbito {ambito}" if ambito else "")
        + (f", fuente: {', '.join(fuentes)}" if fuentes else "")
        + (f", versión {', '.join(versiones)}" if versiones else "")
        + f"): {detalle or 'sin filas'}, de {len(datos.filas)} filas."
    ]
    if conteos["sin comprobar"]:
        avisos.append(
            f"{conteos['sin comprobar']} fechas quedan sin comprobar: el "
            "calendario no las cubre o no dice si son laborables, y no se "
            "han supuesto laborables."
        )
    if conteos["conflicto en el calendario"]:
        avisos.append(
            f"{conteos['conflicto en el calendario']} fechas con conflicto "
            "en el calendario: dos filas o capas se contradicen ese día y "
            "no se ha elegido ninguna en silencio."
        )
    if excluidas:
        avisos.append(
            f"{excluidas} {'fila excluida' if excluidas == 1 else 'filas excluidas'} "
            "por caer en día no laborable; lo sin comprobar se ha conservado."
        )
    if sin_ajuste:
        avisos.append(
            f"{sin_ajuste} fechas sin fecha ajustada: el calendario no "
            "llega a un día laborable en esa dirección o el día no se "
            "pudo comprobar."
        )
    if filas_cal_invalidas:
        avisos.append(
            f"{filas_cal_invalidas} filas del calendario con fecha u hora "
            "no válida no se han aplicado."
        )
    return particionar(
        Tabla(columnas, filas),
        errores_previos=tuple(error for _numero, error in sorted(errores)),
        avisos=tuple(avisos),
        descartadas=excluidas,
    )


