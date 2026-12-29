"""Columnas nuevas, fechas, giros de tabla e histórico de cambios."""

import bisect
import calendar
from datetime import date, datetime, timedelta

from etlmaster.dominio.tipos import (
    Columna,
    Tabla,
    Valor,
    convertir,
    error_valores_que_no_encajan,
    es_vacio,
    nombre_visible_tipo,
)

from .nodos_ayudas import (
    _clave_historico,
    _clave_union,
    _clave_valor,
    _columna_existente,
    _es_si,
    _fecha_de_valor,
    _hoy,
    _lista_columnas,
    _momento_de_valor,
    _nombre_derivado,
    _nombre_libre,
    _nombre_nueva_columna,
    _normalizar_numero,
    _numero_parametro,
    _texto_resultado,
    _transformar_columnas,
    particionar,
)
from .nodos_filas_columnas import (
    _cumple_condicion,
    _ErrorCondicion,
    _validar_condicion,
)
from .nodos_resultado import (
    FilaError,
    ResultadoAccion,
)


def _columna_segun_condicion(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Columna según condición»: primera regla que cumple manda.

    Si ninguna se cumple va el valor por defecto (vacío si se deja
    vacío). Una fila cuyo valor no encaja con el tipo de la columna de
    la regla va a la salida de error con el motivo.
    """
    tabla = entradas[0]
    nombre_nueva = _nombre_nueva_columna(tabla, parametros.get("nueva_columna"), "columna nueva")
    crudas = parametros.get("reglas")
    if not isinstance(crudas, list | tuple) or not crudas:
        raise ValueError("Escribe al menos una regla: si se cumple, qué resultado va.")
    reglas: list[tuple[dict, object, str | None]] = []
    for cruda in crudas:
        condicion = _validar_condicion(tabla, cruda, papel="regla")
        resultado_columna = None
        if isinstance(cruda, dict) and cruda.get("resultado_columna"):
            resultado_columna = _columna_existente(
                tabla, cruda.get("resultado_columna"), "columna del resultado"
            ).nombre
        resultado = cruda.get("resultado") if isinstance(cruda, dict) else None
        reglas.append((condicion, resultado, resultado_columna))
    por_defecto = parametros.get("valor_defecto", "")
    columnas = tabla.columnas + (Columna(nombre_nueva, "texto"),)
    filas: list[dict] = []
    errores: list[FilaError] = []
    for fila in tabla.filas:
        nueva = dict(fila)
        try:
            resultado: object = por_defecto
            for condicion, valor_regla, resultado_columna in reglas:
                if _cumple_condicion(condicion, fila):
                    resultado = (
                        fila.get(resultado_columna)
                        if resultado_columna is not None
                        else valor_regla
                    )
                    break
        except _ErrorCondicion as exc:
            nueva[nombre_nueva] = None
            errores.append(FilaError(nueva, (exc.columna,), exc.motivo))
            continue
        nueva[nombre_nueva] = _texto_resultado(resultado)
        filas.append(nueva)
    return particionar(Tabla(columnas, filas), errores_previos=tuple(errores))


def _columna_valor_fijo(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Añadir columna con valor fijo», convertido al tipo elegido."""
    tabla = entradas[0]
    nombre_nueva = _nombre_nueva_columna(tabla, parametros.get("nueva_columna"), "columna nueva")
    tipo = parametros.get("tipo") or "texto"
    if tipo not in ("texto", "numero", "fecha", "si_no"):
        raise ValueError("Elige el tipo del valor: texto, número, fecha o sí o no.")
    crudo = parametros.get("valor", "")
    if tipo == "fecha" and isinstance(crudo, str) and crudo.strip().casefold() == "hoy":
        valor: Valor = _hoy().isoformat()
    elif es_vacio(crudo):
        valor = None
    else:
        try:
            valor = convertir(crudo, tipo)
        except ValueError as exc:
            raise ValueError(
                f"El valor fijo «{crudo}» no encaja como {nombre_visible_tipo(tipo)}: {exc}"
            ) from exc
    columnas = tabla.columnas + (Columna(nombre_nueva, tipo),)
    filas = []
    for fila in tabla.filas:
        nueva = dict(fila)
        nueva[nombre_nueva] = valor
        filas.append(nueva)
    return particionar(Tabla(columnas, filas))


def _parte_texto(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Quedarse con una parte del texto» en una columna nueva.

    Si el separador no aparece la celda queda vacía y se avisa de
    cuántas; no es un error y la fila no se aparta.
    """
    tabla = entradas[0]
    columna = _columna_existente(tabla, parametros.get("columna"))
    modo = parametros.get("modo") or "antes_de"
    if modo not in ("antes_de", "despues_de", "primeros", "ultimos", "entre"):
        raise ValueError(
            "Elige qué parte: lo de antes o después de un separador, las "
            "primeras o últimas letras, o lo que hay entre dos separadores."
        )
    separador = parametros.get("separador") or ""
    separador2 = parametros.get("separador2") or ""
    if not isinstance(separador, str) or not isinstance(separador2, str):
        raise ValueError("Los separadores deben ser texto.")
    if modo in ("antes_de", "despues_de", "entre") and separador == "":
        raise ValueError("Escribe el separador por el que cortar el texto.")
    if modo == "entre" and separador2 == "":
        raise ValueError("Escribe el segundo separador, el que cierra la parte.")
    cantidad = _numero_parametro(parametros, "cantidad", 1)
    if modo in ("primeros", "ultimos") and cantidad < 1:
        raise ValueError("La cantidad de letras debe ser al menos 1.")
    nombre_nueva = _nombre_nueva_columna(
        tabla,
        _nombre_derivado(parametros, "nueva_columna", f"parte de {columna.nombre}"),
        "columna nueva",
    )
    columnas = tabla.columnas + (Columna(nombre_nueva, "texto"),)
    filas = []
    sin_separador = 0
    parte_vacia = 0
    for fila in tabla.filas:
        nueva = dict(fila)
        valor = fila.get(columna.nombre)
        if es_vacio(valor):
            nueva[nombre_nueva] = None
            filas.append(nueva)
            continue
        texto = str(convertir(valor, "texto"))
        parte: str | None
        if modo == "primeros":
            parte = texto[:cantidad]
        elif modo == "ultimos":
            parte = texto[-cantidad:]
        elif modo == "antes_de":
            parte = texto.split(separador, 1)[0] if separador in texto else None
        elif modo == "despues_de":
            parte = texto.split(separador, 1)[1] if separador in texto else None
        else:  # entre
            if separador in texto and separador2 in texto.split(separador, 1)[1]:
                parte = texto.split(separador, 1)[1].split(separador2, 1)[0]
            else:
                parte = None
        if parte is None:
            sin_separador += 1
        elif parte == "":
            # El separador está al principio o al final: la parte existe
            # pero está vacía, y también se cuenta en el aviso.
            parte_vacia += 1
        nueva[nombre_nueva] = parte if parte else None
        filas.append(nueva)
    lista_avisos: list[str] = []
    if sin_separador:
        lista_avisos.append(
            f"En {sin_separador} fila no aparece el separador y la parte queda vacía."
            if sin_separador == 1
            else f"En {sin_separador} filas no aparece el separador y la parte queda vacía."
        )
    if parte_vacia:
        lista_avisos.append(
            f"En {parte_vacia} fila la parte pedida está vacía "
            "(el separador está al principio o al final) y queda vacía."
            if parte_vacia == 1
            else f"En {parte_vacia} filas la parte pedida está vacía "
            "(el separador está al principio o al final) y queda vacía."
        )
    return particionar(Tabla(columnas, filas), avisos=tuple(lista_avisos))


_PARTES_FECHA = {
    "anno": ("año", "entero"),
    "mes": ("mes", "entero"),
    "dia": ("día", "entero"),
    "trimestre": ("trimestre", "entero"),
    "mes_anno": ("mes y año", "texto"),
    "trimestre_anno": ("trimestre y año", "texto"),
}


def _valor_parte_fecha(fecha: date, parte: str) -> Valor:
    """Parte pedida de una fecha; mes/trimestre y año, ordenables como texto."""
    trimestre = (fecha.month - 1) // 3 + 1
    return {
        "anno": fecha.year,
        "mes": fecha.month,
        "dia": fecha.day,
        "trimestre": trimestre,
        "mes_anno": f"{fecha.year:04d}-{fecha.month:02d}",
        "trimestre_anno": f"{fecha.year:04d}-T{trimestre}",
    }[parte]


def _sacar_parte_fecha(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Sacar parte de la fecha» en una columna nueva, sin destruirla.

    ``sustituir_original`` solo lo pone la migración de los pasos
    retirados «Quedarse con el año/mes/día», para que un flujo guardado
    dé exactamente el mismo resultado que antes.
    """
    tabla = entradas[0]
    columna = _columna_existente(tabla, parametros.get("columna"), "columna de fecha")
    parte = parametros.get("parte") or "anno"
    if parte not in _PARTES_FECHA:
        raise ValueError(
            "Elige qué parte sacar: el año, el mes, el día, el trimestre, "
            "el mes y el año o el trimestre y el año."
        )
    etiqueta, tipo_nueva = _PARTES_FECHA[parte]
    if _es_si(parametros.get("sustituir_original"), "sustituir la columna original"):
        return _transformar_columnas(
            [columna.nombre],
            entradas,
            lambda valor: _valor_parte_fecha(_fecha_de_valor(valor), parte),
            tipo_resultado=tipo_nueva,
        )
    nombre_nueva = _nombre_nueva_columna(
        tabla,
        _nombre_derivado(parametros, "nueva_columna", f"{etiqueta} de {columna.nombre}"),
        "columna nueva",
    )
    columnas = tabla.columnas + (Columna(nombre_nueva, tipo_nueva),)
    filas: list[dict] = []
    errores: list[FilaError] = []
    for fila in tabla.filas:
        nueva = dict(fila)
        valor = fila.get(columna.nombre)
        if es_vacio(valor):
            nueva[nombre_nueva] = None
            filas.append(nueva)
            continue
        try:
            nueva[nombre_nueva] = _valor_parte_fecha(_fecha_de_valor(valor), parte)
        except ValueError:
            nueva[nombre_nueva] = None
            errores.append(
                FilaError(
                    nueva,
                    (columna.nombre,),
                    f"«{columna.nombre}» vale «{valor}» y no es una fecha válida.",
                )
            )
            continue
        filas.append(nueva)
    return particionar(Tabla(columnas, filas), errores_previos=tuple(errores))


def _calcular_fechas(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Calcular con fechas» en una columna nueva.

    Sumar/restar días y fin de mes dan una fecha; días entre y días
    hasta hoy dan un número. Fecha inválida a error con motivo; vacía
    queda vacía.
    """
    tabla = entradas[0]
    columna = _columna_existente(tabla, parametros.get("columna"), "columna de fecha")
    operacion = parametros.get("operacion") or "sumar_dias"
    if operacion not in (
        "sumar_dias",
        "restar_dias",
        "dias_entre",
        "dias_hasta_hoy",
        "fin_de_mes",
    ):
        raise ValueError(
            "Elige qué calcular: sumar o restar días, días entre dos "
            "fechas, días hasta hoy o el último día del mes."
        )
    cantidad = _numero_parametro(parametros, "cantidad", 30)
    if operacion in ("sumar_dias", "restar_dias") and cantidad < 0:
        raise ValueError("La cantidad de días no puede ser negativa.")
    columna_hasta = None
    if operacion == "dias_entre":
        columna_hasta = _columna_existente(
            tabla, parametros.get("columna_hasta"), "columna de fecha hasta"
        )
    derivados = {
        "sumar_dias": f"{columna.nombre} más {cantidad} días",
        "restar_dias": f"{columna.nombre} menos {cantidad} días",
        "dias_entre": (
            f"días entre {columna.nombre} y {columna_hasta.nombre if columna_hasta else ''}"
        ),
        "dias_hasta_hoy": f"días desde {columna.nombre} hasta hoy",
        "fin_de_mes": f"fin de mes de {columna.nombre}",
    }
    nombre_nueva = _nombre_nueva_columna(
        tabla,
        _nombre_derivado(parametros, "nueva_columna", derivados[operacion]),
        "columna nueva",
    )
    tipo_nueva = "entero" if operacion in ("dias_entre", "dias_hasta_hoy") else "fecha"
    columnas = tabla.columnas + (Columna(nombre_nueva, tipo_nueva),)
    filas: list[dict] = []
    errores: list[FilaError] = []
    for fila in tabla.filas:
        nueva = dict(fila)
        valor = fila.get(columna.nombre)
        hasta_valor = fila.get(columna_hasta.nombre) if columna_hasta else None
        if es_vacio(valor) or (operacion == "dias_entre" and es_vacio(hasta_valor)):
            nueva[nombre_nueva] = None
            filas.append(nueva)
            continue
        try:
            fecha = _fecha_de_valor(valor)
            if operacion == "sumar_dias":
                resultado: Valor = (fecha + timedelta(days=cantidad)).isoformat()
            elif operacion == "restar_dias":
                resultado = (fecha - timedelta(days=cantidad)).isoformat()
            elif operacion == "dias_entre":
                assert columna_hasta is not None
                resultado = (_fecha_de_valor(hasta_valor) - fecha).days
            elif operacion == "dias_hasta_hoy":
                resultado = (_hoy() - fecha).days
            else:
                ultimo = calendar.monthrange(fecha.year, fecha.month)[1]
                resultado = date(fecha.year, fecha.month, ultimo).isoformat()
        except OverflowError:
            # 9999-12-31 más un día (o una cantidad enorme) se sale del
            # calendario: la fila va a error en llano, no revienta el paso.
            nueva[nombre_nueva] = None
            errores.append(
                FilaError(
                    nueva,
                    (columna.nombre,),
                    f"«{columna.nombre}» vale «{valor}» y al "
                    f"{'sumarle' if operacion == 'sumar_dias' else 'restarle'} "
                    f"{cantidad} días se sale del calendario "
                    "(del año 1 al 9999). Revisa la fecha o la cantidad.",
                )
            )
            continue
        except ValueError:
            mala = columna.nombre
            valor_malo = valor
            # Si la fecha de partida vale, la mala es la de llegada.
            try:
                _fecha_de_valor(valor)
            except ValueError:
                pass
            else:
                if columna_hasta is not None:
                    mala, valor_malo = columna_hasta.nombre, hasta_valor
            nueva[nombre_nueva] = None
            errores.append(
                FilaError(
                    nueva,
                    (mala,),
                    f"«{mala}» vale «{valor_malo}» y no es una fecha válida.",
                )
            )
            continue
        nueva[nombre_nueva] = resultado
        filas.append(nueva)
    return particionar(Tabla(columnas, filas), errores_previos=tuple(errores))


def _columnas_a_filas(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Columnas a filas» (despivotar).

    Las columnas no marcadas se quedan como datos fijos de cada fila
    resultante; no se pierden. Las celdas vacías no crean fila. El tipo
    del valor es el común de las columnas convertidas; si se mezclan
    tipos, texto y se avisa.
    """
    tabla = entradas[0]
    elegidas = _lista_columnas(tabla, parametros.get("columnas"), "columnas que pasan a filas")
    if not elegidas:
        raise ValueError("Marca al menos una columna que pase a filas, por ejemplo los meses.")
    identificadoras = [c for c in tabla.columnas if c.nombre not in elegidas]
    nombre_concepto = parametros.get("nombre_concepto") or "concepto"
    nombre_valor = parametros.get("nombre_valor") or "valor"
    for nombre, papel in (
        (nombre_concepto, "columna del concepto"),
        (nombre_valor, "columna del valor"),
    ):
        if not isinstance(nombre, str) or not nombre.strip():
            raise ValueError(f"Pon un nombre a la {papel}.")
    nombre_concepto = nombre_concepto.strip()  # type: ignore[union-attr]
    nombre_valor = nombre_valor.strip()  # type: ignore[union-attr]
    if nombre_concepto == nombre_valor:
        raise ValueError("La columna del concepto y la del valor deben llamarse distinto.")
    for nombre in (nombre_concepto, nombre_valor):
        if nombre in {c.nombre for c in identificadoras}:
            raise ValueError(
                f"Ya hay una columna llamada «{nombre}» entre las que se "
                "quedan fijas. Elige otro nombre."
            )
    tipos = {tabla.columna(nombre).tipo for nombre in elegidas}  # type: ignore[union-attr]
    avisos: list[str] = []
    if len(tipos) == 1:
        tipo_valor = tipos.pop()
    elif tipos <= {"entero", "numero", "porcentaje"}:
        tipo_valor = "numero"
    else:
        tipo_valor = "texto"
        avisos.append(
            "Las columnas convertidas mezclan tipos, así que la columna "
            f"«{nombre_valor}» queda como texto."
        )
    columnas = tuple(identificadoras) + (
        Columna(nombre_concepto, "texto"),
        Columna(nombre_valor, tipo_valor),
    )
    filas: list[dict] = []
    vacias = 0
    for fila in tabla.filas:
        for nombre in elegidas:
            valor = fila.get(nombre)
            if es_vacio(valor):
                vacias += 1
                continue
            nueva = {c.nombre: fila.get(c.nombre) for c in identificadoras}
            nueva[nombre_concepto] = nombre
            nueva[nombre_valor] = convertir(valor, "texto") if tipo_valor == "texto" else valor
            filas.append(nueva)
    if vacias:
        avisos.append(
            f"{vacias} celda vacía no ha creado fila."
            if vacias == 1
            else f"{vacias} celdas vacías no han creado fila."
        )
    return particionar(Tabla(columnas, filas), avisos=tuple(avisos))


_LIMITE_COLUMNAS_PIVOTE = 200


def _filas_a_columnas(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Filas a columnas» (pivotar, como una tabla dinámica).

    Los valores de la columna clave se vuelven columnas; si se repiten
    en un grupo se suman, se cuentan o se queda el primero según la
    medida. Una clave vacía no puede ser una columna: esa fila va a la
    salida de error. Como mucho salen 200 columnas nuevas.
    """
    tabla = entradas[0]
    agrupar = _lista_columnas(tabla, parametros.get("agrupar"), "columnas de agrupación")
    clave = _columna_existente(tabla, parametros.get("columna_clave"), "columna clave")
    valor_col = _columna_existente(tabla, parametros.get("columna_valor"), "columna de valores")
    medida = parametros.get("medida") or "primero"
    if medida not in ("sumar", "contar", "primero"):
        raise ValueError(
            "Elige qué hacer si un valor se repite: sumarlo, contar las "
            "filas o quedarse con el primero."
        )
    if clave.nombre in agrupar or valor_col.nombre in agrupar:
        raise ValueError(
            "La columna clave y la de valores no pueden estar también en «agrupar por»."
        )
    if medida == "sumar":
        # Sumar obviando un valor que no es número daría un total que no
        # es el total: se bloquea con error en llano, sin cifra, igual
        # que agrupar y resumir.
        malos = []
        for fila in tabla.filas:
            valor = fila.get(valor_col.nombre)
            if es_vacio(valor):
                continue
            try:
                convertir(valor, "numero")
            except ValueError:
                malos.append(valor)
        if malos:
            raise error_valores_que_no_encajan(valor_col.nombre, malos, "numero")
    errores: list[FilaError] = []
    nombres_nuevos: list[str] = []
    grupos: dict[tuple, dict] = {}
    orden: list[tuple] = []
    for indice, fila in enumerate(tabla.filas):
        valor_clave = fila.get(clave.nombre)
        if es_vacio(valor_clave):
            errores.append(
                FilaError(
                    fila,
                    (clave.nombre,),
                    f"«{clave.nombre}» está vacío y un vacío no puede ser una columna nueva.",
                )
            )
            continue
        nombre_nuevo = _texto_resultado(valor_clave) or ""
        if nombre_nuevo in agrupar:
            raise ValueError(
                f"El valor «{nombre_nuevo}» de «{clave.nombre}» chocaría con "
                "una columna de agrupación. Renombra esa columna antes."
            )
        if nombre_nuevo not in nombres_nuevos:
            nombres_nuevos.append(nombre_nuevo)
            if len(nombres_nuevos) > _LIMITE_COLUMNAS_PIVOTE:
                raise ValueError(
                    f"«{clave.nombre}» tiene más de {_LIMITE_COLUMNAS_PIVOTE} "
                    "valores distintos y saldrían demasiadas columnas. "
                    "Filtra antes o elige otra columna clave."
                )
        if agrupar and any(es_vacio(fila.get(nombre)) for nombre in agrupar):
            clave_grupo: tuple = (("sin_clave", indice),)
        else:
            clave_grupo = tuple(_clave_valor(fila.get(nombre)) for nombre in agrupar)
        if clave_grupo not in grupos:
            grupos[clave_grupo] = {"fila": fila, "celdas": {}}
            orden.append(clave_grupo)
        celda = grupos[clave_grupo]["celdas"].setdefault(nombre_nuevo, [])
        celda.append(fila)
    if not agrupar and not orden:
        orden = [()]
        grupos[()] = {"fila": {}, "celdas": {}}
    tipo_nuevas = {"sumar": "numero", "contar": "entero"}.get(medida, valor_col.tipo)
    columnas = tuple(
        tabla.columna(nombre) or Columna(nombre, "texto") for nombre in agrupar
    ) + tuple(Columna(nombre, tipo_nuevas) for nombre in nombres_nuevos)
    filas: list[dict] = []
    repetidas_primero = 0
    for clave_grupo in orden:
        grupo = grupos[clave_grupo]
        nueva = {nombre: grupo["fila"].get(nombre) for nombre in agrupar}
        for nombre_nuevo in nombres_nuevos:
            celdas = grupo["celdas"].get(nombre_nuevo, [])
            valores = [
                f.get(valor_col.nombre) for f in celdas if not es_vacio(f.get(valor_col.nombre))
            ]
            if medida == "contar":
                nueva[nombre_nuevo] = len(celdas) if celdas else None
            elif medida == "sumar":
                # Ya validado arriba: todo valor no vacío es número.
                numeros: list[int | float] = []
                for f in celdas:
                    if es_vacio(f.get(valor_col.nombre)):
                        continue
                    convertido = convertir(f.get(valor_col.nombre), "numero")
                    assert isinstance(convertido, int | float)
                    numeros.append(convertido)
                # Sin valores la celda queda vacía: vacío no es 0.
                nueva[nombre_nuevo] = _normalizar_numero(sum(numeros)) if numeros else None
            else:  # primero
                if len(valores) > 1:
                    repetidas_primero += 1
                nueva[nombre_nuevo] = valores[0] if valores else None
        filas.append(nueva)
    avisos: tuple[str, ...] = ()
    if repetidas_primero:
        avisos = (
            f"En {repetidas_primero} casilla había más de un valor y se ha quedado el primero."
            if repetidas_primero == 1
            else f"En {repetidas_primero} casillas había más de un valor y se "
            "ha quedado el primero.",
        )
    return particionar(Tabla(columnas, filas), errores_previos=tuple(errores), avisos=avisos)


def _texto_historico(valor: Valor) -> str:
    """Valor en llano para la columna «cambios»."""
    if es_vacio(valor):
        return "vacío"
    if isinstance(valor, bool):
        return "sí" if valor else "no"
    return str(valor).strip()


def _historico_cambios(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Histórico de cambios»: una fila por versión, con vigencia.

    Las fotos repetidas (meses apilados) se ordenan por clave y fecha.
    Sin cambio en lo vigilado no hay versión nueva; dos valores
    distintos para la misma clave el mismo día van a error con su
    motivo, nunca se elige uno en silencio. «Válido hasta» es el día
    anterior al cambio (o al cierre por baja) y queda vacío en la
    versión vigente.
    """
    tabla = entradas[0]
    claves = _lista_columnas(tabla, parametros.get("columnas_clave"), "columnas clave")
    if not claves:
        raise ValueError(
            "Elige al menos una columna clave: la que identifica a cada "
            "uno en todas las fotos, por ejemplo el código de cliente."
        )
    columna_fecha = _columna_existente(
        tabla, parametros.get("columna_fecha"), "columna de fecha"
    ).nombre
    if columna_fecha in claves:
        raise ValueError("La columna de fecha no puede ser también clave del histórico.")
    vigilar = _lista_columnas(tabla, parametros.get("columnas_vigilar"), "columnas a vigilar")
    if not vigilar:
        vigilar = [n for n in tabla.nombres() if n not in claves and n != columna_fecha]
    if not vigilar:
        raise ValueError(
            "No queda ninguna columna que vigilar: elige al menos una "
            "además de la clave y la fecha."
        )
    for nombre in vigilar:
        if nombre in claves or nombre == columna_fecha:
            raise ValueError(
                f"«{nombre}» no puede ser también columna vigilada: ya es "
                "clave o fecha del histórico."
            )
    si_desaparece = parametros.get("si_desaparece") or "mantener"
    if si_desaparece not in ("mantener", "cerrar"):
        raise ValueError(
            "Elige qué hacer si una clave desaparece de una foto: dejar "
            "su versión vigente o cerrarla como baja en esa fecha."
        )

    errores: list[FilaError] = []
    # Observaciones válidas por clave, en orden de primera aparición.
    por_clave: dict[tuple, list[tuple[date | datetime, dict]]] = {}
    orden_claves: list[tuple] = []
    fechas_foto: set[date | datetime] = set()
    con_hora = False
    for fila in tabla.filas:
        if any(es_vacio(fila.get(nombre)) for nombre in claves):
            errores.append(
                FilaError(
                    dict(fila),
                    tuple(n for n in claves if es_vacio(fila.get(n))),
                    "La clave está vacía: sin identificar a quién pertenece "
                    "la foto no puede entrar en el histórico.",
                )
            )
            continue
        cruda = fila.get(columna_fecha)
        if es_vacio(cruda):
            errores.append(
                FilaError(
                    dict(fila),
                    (columna_fecha,),
                    "La fecha está vacía: sin saber de cuándo es la foto "
                    "no puede entrar en el histórico.",
                )
            )
            continue
        try:
            momento, trae_hora = _momento_de_valor(cruda)  # type: ignore[arg-type]
            con_hora = con_hora or trae_hora
        except ValueError:
            errores.append(
                FilaError(
                    dict(fila),
                    (columna_fecha,),
                    f"«{cruda}» no es una fecha válida en «{columna_fecha}»: "
                    "esa foto no puede entrar en el histórico.",
                )
            )
            continue
        clave = tuple(
            _clave_historico(
                fila.get(nombre), tabla.columna(nombre).tipo if tabla.columna(nombre) else "texto"
            )
            for nombre in claves
        )
        if clave not in por_clave:
            por_clave[clave] = []
            orden_claves.append(clave)
        por_clave[clave].append((momento, dict(fila)))
        fechas_foto.add(momento)
    if con_hora:
        # Mezcla de fechas y fechas con hora: todo a fecha con hora.
        fechas_foto = {
            f if isinstance(f, datetime) else datetime(f.year, f.month, f.day) for f in fechas_foto
        }
        por_clave = {
            clave: [
                (
                    m if isinstance(m, datetime) else datetime(m.year, m.month, m.day),
                    fila,
                )
                for m, fila in observaciones
            ]
            for clave, observaciones in por_clave.items()
        }
    paso = timedelta(seconds=1) if con_hora else timedelta(days=1)
    fotos_ordenadas = sorted(fechas_foto)

    versiones: list[dict] = []
    conflictos = 0
    bajas = 0
    cambios_detectados = 0
    observaciones_validas = 0
    for clave in orden_claves:
        observaciones = sorted(por_clave[clave], key=lambda par: par[0])
        # Mismo día: repetida igual se absorbe; distinta es conflicto.
        limpias: list[tuple[date | datetime, dict]] = []
        indice = 0
        while indice < len(observaciones):
            momento = observaciones[indice][0]
            grupo = []
            while indice < len(observaciones) and observaciones[indice][0] == momento:
                grupo.append(observaciones[indice][1])
                indice += 1
            huellas = {
                tuple(
                    _clave_historico(
                        fila.get(nombre),
                        tabla.columna(nombre).tipo if tabla.columna(nombre) else "texto",
                    )
                    for nombre in vigilar
                )
                for fila in grupo
            }
            if len(huellas) > 1:
                conflictos += 1
                for fila in grupo:
                    errores.append(
                        FilaError(
                            fila,
                            tuple(vigilar),
                            "Conflicto: la misma clave tiene dos valores "
                            "distintos el mismo día en lo vigilado. No se "
                            "ha elegido ninguno; corrige la foto y repite.",
                        )
                    )
                continue
            observaciones_validas += len(grupo)
            limpias.append((momento, grupo[0]))
        if not limpias:
            continue
        presentes = {momento for momento, _ in limpias}
        # Eventos: observaciones y, si se cierra, la primera foto en
        # la que la clave ya no está tras haber estado.
        eventos: list[tuple[date | datetime, dict | None]] = list(limpias)
        if si_desaparece == "cerrar":
            primera = limpias[0][0]
            for foto in fotos_ordenadas:
                if foto > primera and foto not in presentes:
                    eventos.append((foto, None))
            eventos.sort(key=lambda par: par[0])
        actual: dict | None = None
        huella_actual: tuple | None = None
        for momento, fila in eventos:
            if fila is None:
                if actual is not None:
                    actual["_hasta"] = momento - paso
                    actual["_vigente"] = False
                    versiones.append(actual)
                    actual = None
                    huella_actual = None
                    bajas += 1
                continue
            huella = tuple(
                _clave_historico(
                    fila.get(nombre),
                    tabla.columna(nombre).tipo if tabla.columna(nombre) else "texto",
                )
                for nombre in vigilar
            )
            if actual is not None and huella == huella_actual:
                continue  # Sin cambios: no duplica.
            if actual is not None:
                actual["_hasta"] = momento - paso
                actual["_vigente"] = False
                versiones.append(actual)
                cambios_detectados += 1
                anterior = actual["_fila"]
                detalle = "; ".join(
                    f"{nombre}: {_texto_historico(anterior.get(nombre))} → "
                    f"{_texto_historico(fila.get(nombre))}"
                    for nombre in vigilar
                    if _clave_historico(
                        anterior.get(nombre),
                        tabla.columna(nombre).tipo if tabla.columna(nombre) else "texto",
                    )
                    != _clave_historico(
                        fila.get(nombre),
                        tabla.columna(nombre).tipo if tabla.columna(nombre) else "texto",
                    )
                )
            elif versiones and versiones[-1]["_clave"] == clave:
                detalle = "vuelve a aparecer"
            else:
                detalle = "alta"
            actual = {
                "_clave": clave,
                "_fila": fila,
                "_desde": momento,
                "_hasta": None,
                "_vigente": True,
                "_cambios": detalle,
            }
            huella_actual = huella
        if actual is not None:
            versiones.append(actual)

    usados = set(tabla.nombres()) - {columna_fecha}
    nombre_desde = _nombre_libre("válido desde", usados)
    usados.add(nombre_desde)
    nombre_hasta = _nombre_libre("válido hasta", usados)
    usados.add(nombre_hasta)
    nombre_vigente = _nombre_libre("vigente", usados)
    usados.add(nombre_vigente)
    nombre_cambios = _nombre_libre("cambios", usados)
    tipo_fecha = "fecha_hora" if con_hora else "fecha"
    columnas = tuple(c for c in tabla.columnas if c.nombre != columna_fecha) + (
        Columna(nombre_desde, tipo_fecha),
        Columna(nombre_hasta, tipo_fecha),
        Columna(nombre_vigente, "si_no"),
        Columna(nombre_cambios, "texto"),
    )
    filas = []
    for version in versiones:
        nueva = {
            c.nombre: version["_fila"].get(c.nombre)
            for c in tabla.columnas
            if c.nombre != columna_fecha
        }
        nueva[nombre_desde] = version["_desde"].isoformat()
        nueva[nombre_hasta] = version["_hasta"].isoformat() if version["_hasta"] else None
        nueva[nombre_vigente] = version["_vigente"]
        nueva[nombre_cambios] = version["_cambios"]
        filas.append(nueva)
    vigentes = sum(1 for v in versiones if v["_vigente"])
    avisos = [
        f"Histórico: {len(versiones)} "
        f"{'versión' if len(versiones) == 1 else 'versiones'} de "
        f"{len(orden_claves)} {'clave' if len(orden_claves) == 1 else 'claves'} "
        f"({vigentes} vigentes, {len(versiones) - vigentes} cerradas); "
        f"{cambios_detectados} "
        f"{'cambio detectado' if cambios_detectados == 1 else 'cambios detectados'}. "
        "Las fotos sin cambios no crean versión nueva."
    ]
    if conflictos:
        avisos.append(
            f"{conflictos} {'conflicto' if conflictos == 1 else 'conflictos'} "
            "del mismo día en la salida de error: no se ha elegido "
            "ningún valor en silencio."
        )
    if bajas:
        avisos.append(
            f"{bajas} {'baja' if bajas == 1 else 'bajas'} por desaparecer "
            "de una foto; si vuelve a aparecer abre versión nueva."
        )
    return particionar(
        Tabla(columnas, filas),
        errores_previos=tuple(errores),
        avisos=tuple(avisos),
        descartadas=max(0, observaciones_validas - len(versiones)),
    )


def _antiguedad_maxima(valor: object) -> int | None:
    """Antigüedad máxima en días: vacío sin límite, entero no negativo."""
    if valor is None or (isinstance(valor, str) and not valor.strip()):
        return None
    if isinstance(valor, bool):
        raise ValueError(
            "La antigüedad máxima debe ser un número de días, por "
            "ejemplo 90, o quedar vacía para no poner límite."
        )
    try:
        numero = float(str(valor).strip().replace(",", "."))
    except ValueError:
        raise ValueError(
            "La antigüedad máxima debe ser un número de días, por "
            "ejemplo 90, o quedar vacía para no poner límite."
        ) from None
    if numero < 0 or numero != int(numero):
        raise ValueError(
            "La antigüedad máxima debe ser un número entero de días "
            "no negativo, por ejemplo 90, o quedar vacía."
        )
    return int(numero)


def _valor_vigente_fecha(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Traer el valor vigente en la fecha»: el valor que valía ese día.

    Sin fecha de fin vale el último cambio anterior o del mismo día;
    con fecha de fin, el intervalo que contiene la fecha (así encaja
    la salida de «Histórico de cambios»). Sin valor vigente, conflicto
    de dos valores a la vez o valor demasiado antiguo: las columnas
    traídas quedan vacías, el «estado vigencia» lo dice por fila y el
    aviso lo cuenta. Nunca se elige un valor en silencio.
    """
    principal, secundaria = entradas[0], entradas[1]
    claves_principal = _lista_columnas(
        principal, parametros.get("claves_principal"), "clave principal"
    )
    claves_secundaria = _lista_columnas(
        secundaria, parametros.get("claves_secundaria"), "clave de la tabla de vigencias"
    )
    if not claves_principal or not claves_secundaria:
        raise ValueError(
            "Marca la clave en las dos tablas: lo que identifica a "
            "cada uno, por ejemplo el código de producto."
        )
    if len(claves_principal) != len(claves_secundaria):
        raise ValueError(
            "Marca el mismo número de columnas clave en las dos "
            "tablas, en el mismo orden: cada columna de la principal "
            "se empareja con la de su posición en la de vigencias."
        )
    fecha_principal = _columna_existente(
        principal, parametros.get("fecha_principal"), "fecha de cada fila"
    ).nombre
    if fecha_principal in claves_principal:
        raise ValueError("La fecha de cada fila no puede ser también clave.")
    desde = _columna_existente(
        secundaria, parametros.get("vigencia_desde_secundaria"), "desde cuándo vale"
    ).nombre
    crudo_hasta = parametros.get("vigencia_hasta_secundaria")
    hasta = (
        _columna_existente(secundaria, crudo_hasta, "hasta cuándo vale").nombre
        if isinstance(crudo_hasta, str) and crudo_hasta.strip()
        else None
    )
    if hasta is not None and hasta == desde:
        raise ValueError(
            "«Desde cuándo vale» y «hasta cuándo vale» no pueden ser "
            "la misma columna: elige dos columnas distintas o deja "
            "el hasta vacío."
        )
    for nombre in (desde, hasta):
        if nombre is not None and nombre in claves_secundaria:
            raise ValueError(
                f"«{nombre}» no puede ser también clave: ya es la "
                "fecha de vigencia en la otra tabla."
            )
    a_traer = _lista_columnas(secundaria, parametros.get("columnas_a_traer"), "columnas a traer")
    if not a_traer:
        raise ValueError(
            "Elige al menos una columna a traer del valor vigente, "
            "por ejemplo el precio o la tarifa."
        )
    antiguedad = _antiguedad_maxima(parametros.get("antiguedad_maxima_dias"))

    # Vigencias utilizables por clave, ordenadas por desde. Las que no
    # se pueden usar (clave o desde vacío o inválido, hasta inválido o
    # anterior al desde) se cuentan y se avisan, no se usan en silencio.
    con_hora = False
    indice: dict[tuple, list[tuple[date | datetime, date | datetime | None, dict]]] = {}
    vigencias_ignoradas = 0
    for fila in secundaria.filas:
        clave = tuple(_clave_union(fila.get(nombre)) for nombre in claves_secundaria)
        crudo_desde = fila.get(desde)
        if any(parte is None for parte in clave) or es_vacio(crudo_desde):
            vigencias_ignoradas += 1
            continue
        try:
            momento_desde, trae_hora = _momento_de_valor(crudo_desde)  # type: ignore[arg-type]
            momento_hasta: date | datetime | None = None
            if hasta is not None and not es_vacio(fila.get(hasta)):
                momento_hasta, trae_hora_hasta = _momento_de_valor(fila.get(hasta))  # type: ignore[arg-type]
                trae_hora = trae_hora or trae_hora_hasta
        except ValueError:
            vigencias_ignoradas += 1
            continue
        con_hora = con_hora or trae_hora
        indice.setdefault(clave, []).append((momento_desde, momento_hasta, dict(fila)))
    # Fechas de la principal, parseadas una vez.
    momentos: list[date | datetime | None] = []
    for fila in principal.filas:
        cruda = fila.get(fecha_principal)
        if es_vacio(cruda):
            momentos.append(None)
            continue
        try:
            momento, trae_hora = _momento_de_valor(cruda)  # type: ignore[arg-type]
        except ValueError:
            momentos.append(None)
            continue
        con_hora = con_hora or trae_hora
        momentos.append(momento)
    if con_hora:
        # Mezcla de fechas y fechas con hora: todo a fecha con hora.
        def _con_hora(momento: date | datetime) -> datetime:
            return (
                momento
                if isinstance(momento, datetime)
                else datetime(momento.year, momento.month, momento.day)
            )

        indice = {
            clave: [
                (_con_hora(d), _con_hora(h) if h is not None else None, fila)
                for d, h, fila in vigencias
            ]
            for clave, vigencias in indice.items()
        }
        momentos = [_con_hora(m) if m is not None else None for m in momentos]
    for vigencias in indice.values():
        vigencias.sort(key=lambda vigencia: vigencia[0])
    # Hasta anterior al desde: intervalo imposible, no se usa.
    for clave, vigencias in indice.items():
        buenas = [v for v in vigencias if v[1] is None or v[1] >= v[0]]
        vigencias_ignoradas += len(vigencias) - len(buenas)
        indice[clave] = buenas

    usados = set(principal.nombres())
    traidas: list[tuple[Columna, str]] = []
    for nombre in a_traer:
        columna = secundaria.columna(nombre)
        assert columna is not None  # ya validada en _lista_columnas
        nombre_salida = _nombre_libre(nombre, usados)
        usados.add(nombre_salida)
        traidas.append((columna, nombre_salida))
    nombre_desde = _nombre_libre("valor vigente desde", usados)
    usados.add(nombre_desde)
    nombre_estado = _nombre_libre("estado vigencia", usados)
    columnas = (
        principal.columnas
        + tuple(Columna(nombre_salida, columna.tipo) for columna, nombre_salida in traidas)
        + (
            Columna(nombre_desde, "fecha_hora" if con_hora else "fecha"),
            Columna(nombre_estado, "texto"),
        )
    )

    filas: list[dict] = []
    conteos = {"vigente": 0, "sin": 0, "conflicto": 0, "antiguo": 0, "sin_clave_fecha": 0}
    for fila, momento in zip(principal.filas, momentos, strict=True):
        nueva = dict(fila)
        for _, nombre_salida in traidas:
            nueva[nombre_salida] = None
        nueva[nombre_desde] = None
        clave = tuple(_clave_union(fila.get(nombre)) for nombre in claves_principal)
        if momento is None or any(parte is None for parte in clave):
            nueva[nombre_estado] = "sin clave o sin fecha: no se puede buscar"
            conteos["sin_clave_fecha"] += 1
            filas.append(nueva)
            continue
        vigencias = indice.get(clave, [])
        # Solo pueden valer las que ya habían empezado en esa fecha.
        empezadas = vigencias[: bisect.bisect_right([v[0] for v in vigencias], momento)]
        if hasta is not None:
            candidatas = [v for v in empezadas if v[1] is None or momento <= v[1]]
        elif empezadas:
            ultimo_desde = empezadas[-1][0]
            candidatas = [v for v in empezadas if v[0] == ultimo_desde]
        else:
            candidatas = []
        if not candidatas:
            nueva[nombre_estado] = "sin valor vigente en esa fecha"
            conteos["sin"] += 1
            filas.append(nueva)
            continue
        # Duplicadas que traen lo mismo no son conflicto; dos valores
        # distintos a la vez sí, y no se elige ninguno.
        huellas = {
            tuple(
                _clave_historico(v[2].get(columna.nombre), columna.tipo) for columna, _ in traidas
            )
            for v in candidatas
        }
        if len(huellas) > 1:
            nueva[nombre_estado] = "conflicto: dos valores vigentes a la vez"
            conteos["conflicto"] += 1
            filas.append(nueva)
            continue
        elegida = candidatas[-1]
        if antiguedad is not None:
            dias = (momento - elegida[0]).total_seconds() / 86400  # type: ignore[operator]
            if dias > antiguedad:
                nueva[nombre_estado] = "valor demasiado antiguo"
                nueva[nombre_desde] = elegida[0].isoformat()
                conteos["antiguo"] += 1
                filas.append(nueva)
                continue
        for columna, nombre_salida in traidas:
            nueva[nombre_salida] = elegida[2].get(columna.nombre)
        nueva[nombre_desde] = elegida[0].isoformat()
        nueva[nombre_estado] = "vigente"
        conteos["vigente"] += 1
        filas.append(nueva)

    total = len(principal.filas)
    avisos = [
        f"Valor vigente: {conteos['vigente']} de {total} "
        f"{'fila con' if total == 1 else 'filas con'} el valor que "
        "valía en su fecha."
    ]
    if conteos["sin"]:
        avisos.append(
            f"{conteos['sin']} sin valor vigente en su fecha: las columnas traídas quedan vacías."
        )
    if conteos["conflicto"]:
        avisos.append(
            f"{conteos['conflicto']} en conflicto: dos valores "
            "distintos valían a la vez y no se ha elegido ninguno; "
            "corrige las vigencias y repite."
        )
    if conteos["antiguo"]:
        avisos.append(
            f"{conteos['antiguo']} con el valor demasiado antiguo "
            f"(empezó a valer más de {antiguedad} días antes): no se "
            "ha traído."
        )
    if conteos["sin_clave_fecha"]:
        avisos.append(
            f"{conteos['sin_clave_fecha']} sin clave o sin fecha: no "
            "se ha podido buscar su valor vigente."
        )
    if vigencias_ignoradas:
        avisos.append(
            f"{vigencias_ignoradas} "
            f"{'vigencia ignorada' if vigencias_ignoradas == 1 else 'vigencias ignoradas'} "
            "en la otra tabla por clave o fecha de vigencia vacía o "
            "inválida, o por terminar antes de empezar."
        )
    return particionar(Tabla(columnas, filas), avisos=tuple(avisos))


