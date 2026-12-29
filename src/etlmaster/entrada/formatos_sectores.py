"""Formatos: EIAC y SEPA."""


import re
from decimal import Decimal
from typing import Any

from .formatos_comun import (
    MAX_FILAS,
    _avisos_contador,
    _claves_hijos_xml,
    _error_lectura,
    _filas_desde_objetos,
    _nombre_local,
    _poner_lista,
    _raiz_xml,
    _texto_xml,
    _valor_celda,
)
from .formatos_paquetes import _decimal_bc3


def _aplanar_xml(elemento: Any, prefijo: str, salida: dict, contador: dict) -> None:
    """Aplana un elemento XML a columnas de ruta con puntos (EIAC).

    Todo lo repetido en la misma ruta —textos, atributos y textos
    mixtos de elementos repetidos— se acumula como lista (llega como
    texto JSON en la celda), nunca sobrescribe al anterior. Las colas
    («<Num>1</Num>cola») y el texto propio del registro también entran.
    """
    for clave_cruda, valor in elemento.attrib.items():
        _poner_lista(
            salida,
            f"{prefijo}@{_nombre_local(clave_cruda)}"
            if prefijo
            else f"@{_nombre_local(clave_cruda)}",
            valor,
        )
    hijos = list(elemento)
    if not hijos:
        texto = _texto_xml(elemento).strip()
        if prefijo:
            _poner_lista(salida, prefijo, texto)
        elif texto:
            _poner_lista(salida, "#texto", texto)
        return
    # Texto mixto («URGENTE<Detalle>x</Detalle>») y texto del propio
    # registro (prefijo vacío): no perderlos.
    texto_propio = (elemento.text or "").strip()
    if texto_propio:
        _poner_lista(salida, f"{prefijo}.#texto" if prefijo else "#texto", texto_propio)
    claves_hijos = _claves_hijos_xml(elemento)
    for hijo in hijos:
        nombre_hijo = claves_hijos[hijo.tag]
        ruta_hijo = f"{prefijo}.{nombre_hijo}" if prefijo else nombre_hijo
        _aplanar_xml(hijo, ruta_hijo, salida, contador)
        if hijo.tail and hijo.tail.strip():
            _poner_lista(salida, f"{ruta_hijo}.#cola", hijo.tail.strip())


def _leer_eiac(nombre: str, contenido: bytes) -> tuple[list[str], list[dict], list[str]]:
    """Lee un fichero EIAC de seguros (XML) aplanando sus registros.

    EIAC es el estándar XML de intercambio entre aseguradoras y
    mediadores (pólizas, recibos, siniestros, liquidaciones); no es un
    formato de texto delimitado. Se cargan como filas los elementos
    repetidos más numerosos (cada recibo, póliza…) con sus datos
    aplanados a columnas de ruta («DatosRecibo.PrimaTotal»); los datos
    de cabecera que rodean a los registros se repiten como columnas
    «cabecera.…». Límite declarado: no se valida el esquema EIAC ni
    se interpretan los códigos de proceso o de ramo; los valores
    llegan tal cual y los grupos repetidos dentro de un registro como
    texto JSON, avisado.
    """
    raiz = _raiz_xml(
        nombre,
        contenido,
        "no es un EIAC válido: los ficheros EIAC son XML y este no se "
        "puede leer como XML. Revisa el archivo o pide a la compañía "
        "que lo vuelva a generar. No se ha cargado nada.",
    )
    # Registros = grupo repetido más superficial que no sea un simple
    # envoltorio. Con pocos recibos y muchas coberturas por recibo, el
    # grupo más numeroso sería «Cobertura» y cada fila perdería su
    # recibo; el registro de verdad es el repetido de arriba.
    padres: dict[int, Any] = {}
    profundidad: dict[int, int] = {id(raiz): 0}
    candidatos: list[tuple[int, int, str, list[Any]]] = []
    for padre in raiz.iter():
        grupos: dict[str, list[Any]] = {}
        for hijo in padre:
            padres[id(hijo)] = padre
            profundidad[id(hijo)] = profundidad[id(padre)] + 1
            grupos.setdefault(hijo.tag, []).append(hijo)
        for etiqueta, grupo in grupos.items():
            if len(grupo) < 2:
                continue
            # Envoltorio: sin atributos ni texto y con varios hijos de
            # la misma etiqueta repetida (p. ej. «Seccion» de recibos).
            # Con un solo hijo es un registro de un solo campo
            # («<Recibo><Num>1</Num></Recibo>»), no un envoltorio: si
            # se descartaba, todo el fichero caía a una fila con JSON.
            envoltorio = all(
                not elemento.attrib
                and not (elemento.text or "").strip()
                and len(elemento) > 1
                and len({hijo.tag for hijo in elemento}) == 1
                for elemento in grupo
            )
            if not envoltorio:
                candidatos.append((profundidad[id(grupo[0])], -len(grupo), etiqueta, grupo))
    candidatos.sort(key=lambda candidato: (candidato[0], candidato[1]))
    mejor: list[Any] = candidatos[0][3] if candidatos else []
    mejor_tag = candidatos[0][2] if candidatos else ""
    mejor_etiqueta = _nombre_local(mejor_tag) if mejor_tag else ""
    ids_registros = {id(elemento) for elemento in mejor}
    # Precalcular qué nodos contienen un registro (los registros y sus
    # ancestros): preguntarlo recorriendo cada hermano por cada fila
    # era cuadrático con miles de registros.
    ids_contienen_registro = set(ids_registros)
    for elemento in mejor:
        ancestro = padres.get(id(elemento))
        while ancestro is not None and id(ancestro) not in ids_contienen_registro:
            ids_contienen_registro.add(id(ancestro))
            ancestro = padres.get(id(ancestro))
    contador: dict = {}
    crudas: list[dict] = []
    if len(mejor) > 1:
        # La cabecera es la misma para casi todas las filas: aplanar
        # cada hermano una sola vez y reutilizarlo, y precalcular por
        # ancestro qué hermanos son cabecera (barrer los miles de
        # registros hermanos por cada fila era el otro cuadrático).
        cache_contexto: dict[int, dict] = {}
        cache_hermanos: dict[int, list[Any]] = {}
        for elemento in mejor:
            registro: dict = {}
            _aplanar_xml(elemento, "", registro, contador)
            if elemento.tail and elemento.tail.strip():
                _poner_lista(registro, "#cola", elemento.tail.strip())
            # Cabecera: lo que rodea a los registros en sus ancestros.
            cadena = {id(elemento)}
            ancestro = padres.get(id(elemento))
            while ancestro is not None:
                cadena.add(id(ancestro))
                ancestro = padres.get(id(ancestro))
            ancestro = padres.get(id(elemento))
            while ancestro is not None:
                # Atributos y texto del propio ancestro (raíz y
                # envoltorios): también son cabecera, no se pierden.
                nombre_ancestro = _nombre_local(ancestro.tag)
                for clave_cruda, valor in ancestro.attrib.items():
                    _poner_lista(
                        registro,
                        f"cabecera.{nombre_ancestro}@{_nombre_local(clave_cruda)}",
                        valor,
                    )
                if (ancestro.text or "").strip():
                    _poner_lista(
                        registro,
                        f"cabecera.{nombre_ancestro}.#texto",
                        ancestro.text.strip(),
                    )
                if ancestro.tail and ancestro.tail.strip():
                    _poner_lista(
                        registro,
                        f"cabecera.{nombre_ancestro}.#cola",
                        ancestro.tail.strip(),
                    )
                hermanos = cache_hermanos.get(id(ancestro))
                if hermanos is None:
                    # Fuera otros registros: su contenido no es cabecera.
                    # Lo que contiene un registro (envoltorios) tampoco;
                    # eso ya excluye a los ancestros de la cadena.
                    hermanos = [
                        hermano
                        for hermano in ancestro
                        if hermano.tag != mejor_tag and id(hermano) not in ids_contienen_registro
                    ]
                    cache_hermanos[id(ancestro)] = hermanos
                for hermano in hermanos:
                    if id(hermano) not in cadena:
                        contexto = cache_contexto.get(id(hermano))
                        if contexto is None:
                            contexto = {}
                            _aplanar_xml(
                                hermano,
                                f"cabecera.{_nombre_local(hermano.tag)}",
                                contexto,
                                contador,
                            )
                            if hermano.tail and hermano.tail.strip():
                                _poner_lista(
                                    contexto,
                                    f"cabecera.{_nombre_local(hermano.tag)}.#cola",
                                    hermano.tail.strip(),
                                )
                            cache_contexto[id(hermano)] = contexto
                        for clave_ctx, valor_ctx in contexto.items():
                            _poner_lista(registro, clave_ctx, valor_ctx)
                ancestro = padres.get(id(ancestro))
            crudas.append(
                {clave: _valor_celda(valor, contador) for clave, valor in registro.items()}
            )
            if len(crudas) > MAX_FILAS:
                raise _error_lectura(
                    nombre,
                    "tiene más de 2.000.000 de filas, el máximo. No se ha cargado nada.",
                )
        avisos = [
            f"EIAC cargado: {len(crudas)} elementos «{mejor_etiqueta}» como "
            "filas, con sus datos aplanados por ruta y la cabecera repetida "
            "en columnas «cabecera.…». No se ha validado el esquema EIAC "
            "ni se han interpretado los códigos de proceso o de ramo."
        ]
        if any(
            clave.startswith("cabecera.") and "total" in clave.lower()
            for registro_crudo in crudas
            for clave in registro_crudo
        ):
            avisos.append(
                "Los totales del pie del fichero llegan repetidos en "
                "columnas «cabecera.…» en cada fila: no los sumes, ya "
                "son el total del fichero."
            )
        # Otros grupos repetidos fuera de los registros (p. ej. recibos
        # y siniestros en el mismo fichero): no son filas; llegan como
        # cabecera repetida y hay que decirlo, no esconderlo.
        otros: list[str] = []
        for _prof, _neg, etiqueta, grupo in candidatos:
            if grupo is mejor:
                continue
            if any(id(elemento) in ids_contienen_registro for elemento in grupo):
                continue
            # Dentro de un registro ya viaja en su fila; fuera, no.
            dentro_de_registro = False
            for elemento in grupo:
                ancestro = padres.get(id(elemento))
                while ancestro is not None:
                    if id(ancestro) in ids_registros:
                        dentro_de_registro = True
                        break
                    ancestro = padres.get(id(ancestro))
                if dentro_de_registro:
                    break
            if not dentro_de_registro:
                otros.append(f"«{etiqueta}» ({len(grupo)})")
        if otros:
            avisos.append(
                "Ojo: el fichero trae otros grupos repetidos "
                f"({', '.join(otros)}) que no se han cargado como filas; "
                f"solo «{mejor_etiqueta}» son filas y lo demás llega en "
                "columnas «cabecera.…» repetidas en cada fila."
            )
    else:
        registro = {}
        _aplanar_xml(raiz, "", registro, contador)
        if not registro:
            raise _error_lectura(nombre, "el EIAC viene vacío: no trae ningún dato.")
        crudas = [{clave: _valor_celda(valor, contador) for clave, valor in registro.items()}]
        avisos = [
            "EIAC cargado como una sola fila aplanada por ruta: el fichero "
            "no trae registros repetidos. No se ha validado el esquema EIAC."
        ]
    columnas, filas = _filas_desde_objetos(crudas, contador)
    _avisos_contador(contador, avisos)
    return columnas, filas, avisos


# Columnas comunes de una operación SEPA, sea adeudo, transferencia o
# apunte de extracto: una fila por operación y nombres en llano para
# poder conciliar sin conocer las etiquetas ISO 20022.
_COLUMNAS_SEPA = [
    "tipo",
    "mensaje",
    "fecha_creacion",
    "lote",
    "fecha",
    "deudor",
    "iban_deudor",
    "acreedor",
    "iban_acreedor",
    "cuenta_extracto",
    "importe",
    "moneda",
    "sentido",
    "estado",
    "reversion",
    "mandato",
    "fecha_mandato",
    "tipo_adeudo",
    "identificador_acreedor",
    "referencia",
    "referencia_interna",
    "concepto",
    "referencia_estructurada",
]


def _hijos_xml(elemento: Any, nombre: str) -> list[Any]:
    """Hijos directos con ese nombre local, sin importar el espacio."""
    if elemento is None:
        return []
    return [hijo for hijo in elemento if _nombre_local(hijo.tag) == nombre]


def _hijo_xml(elemento: Any, nombre: str) -> Any | None:
    """Primer hijo directo con ese nombre local, o None."""
    hijos = _hijos_xml(elemento, nombre)
    return hijos[0] if hijos else None


def _texto_ruta_xml(elemento: Any | None, *nombres: str) -> str:
    """Texto siguiendo hijos directos por nombre local; vacío si falta."""
    actual = elemento
    for nombre in nombres:
        if actual is None:
            return ""
        actual = _hijo_xml(actual, nombre)
    return _texto_xml(actual).strip() if actual is not None else ""


def _primer_texto_xml(elemento: Any | None, rutas: tuple[tuple[str, ...], ...]) -> str:
    """Primer texto no vacío entre varias rutas posibles del estándar."""
    for ruta in rutas:
        texto = _texto_ruta_xml(elemento, *ruta)
        if texto:
            return texto
    return ""


def _importe_sepa(elemento: Any | None) -> tuple[str, str]:
    """Importe y moneda de un elemento Amt/InstdAmt tal cual vienen."""
    if elemento is None:
        return "", ""
    return _texto_xml(elemento).strip(), elemento.attrib.get("Ccy", "").strip()


def _concepto_sepa(elemento: Any | None) -> tuple[str, str]:
    """Concepto libre y referencia estructurada de RmtInf, sin perder nada.

    Puede haber varios «Strd», cada uno con su referencia y varios
    «AddtlRmtInf»: todas las referencias van a la columna estructurada
    y los textos adicionales al concepto, unidos con « | ».
    """
    if elemento is None:
        return "", ""
    libres = [_texto_xml(u).strip() for u in _hijos_xml(elemento, "Ustrd")]
    referencias: list[str] = []
    adicionales: list[str] = []
    for estructurado in _hijos_xml(elemento, "Strd"):
        for referencia in _hijos_xml(_hijo_xml(estructurado, "CdtrRefInf"), "Ref"):
            texto = _texto_xml(referencia).strip()
            if texto:
                referencias.append(texto)
        for adicional in _hijos_xml(estructurado, "AddtlRmtInf"):
            texto = _texto_xml(adicional).strip()
            if texto:
                adicionales.append(texto)
    concepto = " | ".join([t for t in libres if t] + adicionales)
    return concepto, " | ".join(referencias)


def _fila_sepa(**valores: str) -> dict:
    """Fila SEPA con todas las columnas comunes, vacías si no aplican."""
    return {columna: valores.get(columna, "") for columna in _COLUMNAS_SEPA}


def _contraste_sepa(
    avisos: list[str],
    donde: str,
    declarado_numero: str,
    declarado_total: str,
    numero: int,
    total: Decimal,
    importes_malos: int,
    monedas: set[str] | None = None,
) -> None:
    """Contrasta NbOfTxs/CtrlSum declarados con lo leído, en el aviso.

    Nunca corrige ni esconde: si no cuadra, se dice cuánto declara la
    cabecera y cuánto suman las operaciones leídas. Con varias monedas
    no se suman entre sí: el total no se contrasta y se dice por qué
    (el número de operaciones sí se sigue contrastando).
    """
    varias_monedas = bool(monedas and len(monedas) > 1)
    problemas: list[str] = []
    if declarado_numero:
        try:
            declarado_n = int(declarado_numero)
        except ValueError:
            problemas.append(f"declara un número de operaciones no válido («{declarado_numero}»)")
        else:
            if declarado_n != numero:
                problemas.append(f"declara {declarado_n} operaciones y se han leído {numero}")
    total_declarado = _decimal_bc3(declarado_total) if declarado_total else None
    if varias_monedas:
        problemas.append(
            "trae operaciones en monedas distintas "
            f"({', '.join(sorted(monedas or []))}) y no se suman entre sí, "
            "así que el total no se ha contrastado"
        )
    elif declarado_total and total_declarado is None:
        problemas.append(f"declara un total no válido («{declarado_total}»)")
    elif total_declarado is not None and not importes_malos and total_declarado != total:
        problemas.append(
            f"declara un total de {format(total_declarado, 'f')} y las "
            f"operaciones leídas suman {format(total, 'f')} "
            f"(diferencia {format(total - total_declarado, 'f')})"
        )
    if importes_malos:
        problemas.append(
            f"{importes_malos} importes no son números y no han entrado en la suma de contraste"
        )
    if problemas:
        avisos.append(f"Ojo con {donde}: " + "; ".join(problemas) + ".")
    elif declarado_numero or declarado_total:
        avisos.append(
            f"Totales de {donde} contrastados: {numero} operaciones "
            f"que suman {format(total, 'f')}, como declara el archivo."
        )


def _aviso_esenciales_sepa(avisos: list[str], filas: list[dict], campos: tuple[str, ...]) -> None:
    """Avisa de datos esenciales ausentes en las filas SEPA cargadas.

    Las filas entran igual (llegada en bruto), pero una operación sin
    importe, moneda, fecha o partes no debe pasar por buena en silencio.
    """
    faltas = []
    for campo in campos:
        cantidad = sum(1 for fila in filas if not str(fila.get(campo, "")).strip())
        if cantidad:
            faltas.append(f"{campo} en {cantidad}")
    if faltas:
        avisos.append(
            "Ojo: faltan datos esenciales en operaciones cargadas "
            f"({', '.join(faltas)} de {len(filas)} filas). Han entrado "
            "tal cual, con esos huecos vacíos; revisa el archivo o pide "
            "al banco que lo regenere antes de conciliar."
        )


def _leer_sepa_pain(
    nombre: str, cuerpo: Any, adeudo: bool, version: str
) -> tuple[list[str], list[dict], list[str]]:
    """Operaciones de un pain.008 (adeudos) o pain.001 (transferencias)."""
    cabecera = _hijo_xml(cuerpo, "GrpHdr")
    mensaje = _texto_ruta_xml(cabecera, "MsgId")
    creacion = _texto_ruta_xml(cabecera, "CreDtTm")
    tipo = "adeudo SEPA" if adeudo else "transferencia SEPA"
    filas: list[dict] = []
    avisos: list[str] = []
    total = Decimal(0)
    importes_malos = 0
    monedas: set[str] = set()
    for lote in _hijos_xml(cuerpo, "PmtInf"):
        referencia_lote = _texto_ruta_xml(lote, "PmtInfId")
        fecha = _primer_texto_xml(
            lote,
            (
                ("ReqdColltnDt",),
                ("ReqdColltnDt", "Dt"),
                ("ReqdColltnDt", "DtTm"),
                ("ReqdExctnDt",),
                ("ReqdExctnDt", "Dt"),
                ("ReqdExctnDt", "DtTm"),
            ),
        )
        # La parte que ordena el lote: acreedor en adeudos, deudor en
        # transferencias. La otra parte va en cada operación.
        if adeudo:
            nombre_lote = _texto_ruta_xml(lote, "Cdtr", "Nm")
            iban_lote = _texto_ruta_xml(lote, "CdtrAcct", "Id", "IBAN")
            identificador_acreedor = _primer_texto_xml(
                lote,
                (
                    ("CdtrSchmeId", "Id", "PrvtId", "Othr", "Id"),
                    ("CdtrSchmeId", "Id", "OrgId", "Othr", "Id"),
                ),
            )
            tipo_adeudo = _texto_ruta_xml(lote, "PmtTpInf", "SeqTp")
            operaciones = _hijos_xml(lote, "DrctDbtTxInf")
        else:
            nombre_lote = _texto_ruta_xml(lote, "Dbtr", "Nm")
            iban_lote = _texto_ruta_xml(lote, "DbtrAcct", "Id", "IBAN")
            identificador_acreedor = ""
            tipo_adeudo = ""
            operaciones = _hijos_xml(lote, "CdtTrfTxInf")
        total_lote = Decimal(0)
        malos_lote = 0
        monedas_lote: set[str] = set()
        for operacion in operaciones:
            if adeudo:
                importe, moneda = _importe_sepa(_hijo_xml(operacion, "InstdAmt"))
                deudor = _texto_ruta_xml(operacion, "Dbtr", "Nm")
                iban_deudor = _texto_ruta_xml(operacion, "DbtrAcct", "Id", "IBAN")
                acreedor, iban_acreedor = nombre_lote, iban_lote
                mandato = _texto_ruta_xml(operacion, "DrctDbtTx", "MndtRltdInf", "MndtId")
                fecha_mandato = _texto_ruta_xml(operacion, "DrctDbtTx", "MndtRltdInf", "DtOfSgntr")
                tipo_adeudo_op = _texto_ruta_xml(operacion, "PmtTpInf", "SeqTp") or tipo_adeudo
                # El identificador de acreedor de la operación manda
                # sobre el del lote cuando trae el suyo.
                identificador_op = _primer_texto_xml(
                    operacion,
                    (
                        ("DrctDbtTx", "CdtrSchmeId", "Id", "PrvtId", "Othr", "Id"),
                        ("DrctDbtTx", "CdtrSchmeId", "Id", "OrgId", "Othr", "Id"),
                        ("CdtrSchmeId", "Id", "PrvtId", "Othr", "Id"),
                        ("CdtrSchmeId", "Id", "OrgId", "Othr", "Id"),
                    ),
                )
            else:
                importe, moneda = _importe_sepa(
                    _hijo_xml(_hijo_xml(operacion, "Amt"), "InstdAmt")
                    if _hijo_xml(operacion, "Amt") is not None
                    else None
                )
                if not importe:
                    importe, moneda = _importe_sepa(
                        _hijo_xml(_hijo_xml(_hijo_xml(operacion, "Amt"), "EqvtAmt"), "Amt")
                        if _hijo_xml(operacion, "Amt") is not None
                        else None
                    )
                deudor, iban_deudor = nombre_lote, iban_lote
                acreedor = _texto_ruta_xml(operacion, "Cdtr", "Nm")
                iban_acreedor = _texto_ruta_xml(operacion, "CdtrAcct", "Id", "IBAN")
                mandato = ""
                fecha_mandato = ""
                tipo_adeudo_op = ""
                identificador_op = ""
            concepto, estructurada = _concepto_sepa(_hijo_xml(operacion, "RmtInf"))
            filas.append(
                _fila_sepa(
                    tipo=tipo,
                    mensaje=mensaje,
                    fecha_creacion=creacion,
                    lote=referencia_lote,
                    fecha=fecha,
                    deudor=deudor,
                    iban_deudor=iban_deudor,
                    acreedor=acreedor,
                    iban_acreedor=iban_acreedor,
                    importe=importe,
                    moneda=moneda,
                    mandato=mandato,
                    fecha_mandato=fecha_mandato,
                    tipo_adeudo=tipo_adeudo_op,
                    identificador_acreedor=identificador_op or identificador_acreedor,
                    referencia=_texto_ruta_xml(operacion, "PmtId", "EndToEndId"),
                    referencia_interna=_texto_ruta_xml(operacion, "PmtId", "InstrId"),
                    concepto=concepto,
                    referencia_estructurada=estructurada,
                )
            )
            if moneda:
                monedas_lote.add(moneda)
                monedas.add(moneda)
            valor = _decimal_bc3(importe) if importe else None
            if valor is None:
                malos_lote += 1
            else:
                total_lote += valor
            if len(filas) > MAX_FILAS:
                raise _error_lectura(
                    nombre,
                    "tiene más de 2.000.000 de operaciones, el máximo. No se ha cargado nada.",
                )
        _contraste_sepa(
            avisos,
            f"el lote «{referencia_lote or 'sin referencia'}»",
            _texto_ruta_xml(lote, "NbOfTxs"),
            _texto_ruta_xml(lote, "CtrlSum"),
            len(operaciones),
            total_lote,
            malos_lote,
            monedas_lote,
        )
        total += total_lote
        importes_malos += malos_lote
    if not filas:
        raise _error_lectura(
            nombre,
            f"es un archivo SEPA {version or ''} pero no trae ninguna "
            "operación que cargar. No se ha cargado nada.".replace("  ", " "),
        )
    _contraste_sepa(
        avisos,
        "la cabecera del mensaje",
        _texto_ruta_xml(cabecera, "NbOfTxs"),
        _texto_ruta_xml(cabecera, "CtrlSum"),
        len(filas),
        total,
        importes_malos,
        monedas,
    )
    _aviso_esenciales_sepa(
        avisos,
        filas,
        (
            "importe",
            "moneda",
            "fecha",
            "deudor",
            "iban_deudor",
            "acreedor",
            "iban_acreedor",
            *(("mandato", "identificador_acreedor") if adeudo else ()),
        ),
    )
    avisos.insert(
        0,
        f"SEPA {version} cargado: {len(filas)} operaciones de "
        f"{'adeudo (cobros por domiciliación)' if adeudo else 'transferencia'} "
        "como filas. Solo se ha leído el archivo: no se ha validado el "
        "esquema oficial SEPA ni se ha enviado nada al banco. Importes, "
        "fechas e IBAN llegan tal cual; comprueba los IBAN con «Comprobar "
        "calidad» si lo necesitas.",
    )
    return list(_COLUMNAS_SEPA), filas, avisos


def _saldo_camt(extracto: Any, codigo: str) -> tuple[Decimal, str] | None:
    """Saldo OPBD/CLBD con signo (DBIT negativo) y su moneda."""
    for saldo in _hijos_xml(extracto, "Bal"):
        if _texto_ruta_xml(saldo, "Tp", "CdOrPrtry", "Cd") != codigo:
            continue
        importe, moneda = _importe_sepa(_hijo_xml(saldo, "Amt"))
        valor = _decimal_bc3(importe) if importe else None
        if valor is None:
            return None
        if _texto_ruta_xml(saldo, "CdtDbtInd") == "DBIT":
            return -abs(valor), moneda
        return abs(valor), moneda
    return None


def _importe_detalle_camt(detalle: Any) -> tuple[str, str]:
    """Importe y moneda propios de un TxDtls, vacío si no trae."""
    for ruta in (("AmtDtls", "TxAmt", "Amt"), ("AmtDtls", "InstdAmt", "Amt"), ("Amt",)):
        elemento = detalle
        for paso in ruta:
            elemento = _hijo_xml(elemento, paso) if elemento is not None else None
        if elemento is not None and _texto_xml(elemento).strip():
            return _importe_sepa(elemento)
    return "", ""


def _leer_sepa_camt(
    nombre: str, cuerpo: Any, version: str
) -> tuple[list[str], list[dict], list[str]]:
    """Apuntes de un camt.053 (extracto de cuenta), una fila por apunte.

    Importe con signo desde la cuenta: abono positivo, cargo negativo,
    para conciliar igual que un extracto CSV. Si un apunte agrupa
    varios detalles, sale una fila por detalle —también el que no trae
    importe, vacío y avisado— con el signo propio de cada detalle si lo
    declara; la suma de detalles se contrasta con el apunte. Los
    totales se contrastan sobre los apuntes, nunca sumando monedas
    distintas. Estado «Sts» plano o «Sts/Cd» y reversión «RvslInd»
    visible en su columna.
    """
    cabecera = _hijo_xml(cuerpo, "GrpHdr")
    mensaje = _texto_ruta_xml(cabecera, "MsgId")
    creacion = _texto_ruta_xml(cabecera, "CreDtTm")
    filas: list[dict] = []
    avisos: list[str] = []
    reversiones = 0
    detalles_sin_importe = 0
    for extracto in _hijos_xml(cuerpo, "Stmt"):
        cuenta = _texto_ruta_xml(extracto, "Acct", "Id", "IBAN")
        titular = _texto_ruta_xml(extracto, "Acct", "Ownr", "Nm")
        apuntes = _hijos_xml(extracto, "Ntry")
        creditos = Decimal(0)
        debitos = Decimal(0)
        num_creditos = 0
        num_debitos = 0
        importes_malos = 0
        detalles_expandidos = 0
        monedas: set[str] = set()
        monedas_creditos: set[str] = set()
        monedas_debitos: set[str] = set()
        for apunte in apuntes:
            importe_txt, moneda = _importe_sepa(_hijo_xml(apunte, "Amt"))
            valor = _decimal_bc3(importe_txt) if importe_txt else None
            sentido_codigo = _texto_ruta_xml(apunte, "CdtDbtInd")
            if moneda:
                monedas.add(moneda)
                if sentido_codigo == "CRDT":
                    monedas_creditos.add(moneda)
                elif sentido_codigo == "DBIT":
                    monedas_debitos.add(moneda)
            if valor is None:
                importes_malos += 1
            elif sentido_codigo == "CRDT":
                creditos += abs(valor)
                num_creditos += 1
            elif sentido_codigo == "DBIT":
                debitos += abs(valor)
                num_debitos += 1
            fecha = _primer_texto_xml(
                apunte,
                (
                    ("BookgDt", "Dt"),
                    ("BookgDt", "DtTm"),
                    ("ValDt", "Dt"),
                    ("ValDt", "DtTm"),
                ),
            )
            estado = _primer_texto_xml(apunte, (("Sts",), ("Sts", "Cd"), ("Sts", "Prtry")))
            reversion_txt = _texto_ruta_xml(apunte, "RvslInd").lower()
            reversion = (
                "sí"
                if reversion_txt in ("true", "1")
                else "no"
                if reversion_txt in ("false", "0")
                else reversion_txt
            )
            if reversion == "sí":
                reversiones += 1
            detalles: list[Any] = []
            for grupo in _hijos_xml(apunte, "NtryDtls"):
                detalles.extend(_hijos_xml(grupo, "TxDtls"))
            # Varios detalles = una fila por detalle, traiga importe o
            # no: el que no lo trae no desaparece ni hereda el del
            # apunte (duplicaría el dinero), sale vacío y avisado.
            unidades: list[Any] = (
                detalles if len(detalles) > 1 else [detalles[0] if detalles else None]
            )
            if len(unidades) > 1:
                detalles_expandidos += len(unidades)
            # Contraste suma de detalles contra el apunte, con el signo
            # propio de cada detalle y sin mezclar monedas.
            if len(detalles) > 1 and valor is not None:
                suma_detalles = Decimal(0)
                monedas_detalle: set[str] = set()
                contrastable = True
                for detalle_suma in detalles:
                    importe_det, moneda_det = _importe_detalle_camt(detalle_suma)
                    valor_det = _decimal_bc3(importe_det) if importe_det else None
                    if valor_det is None:
                        contrastable = False
                        continue
                    if moneda_det:
                        monedas_detalle.add(moneda_det)
                    codigo_det = _texto_ruta_xml(detalle_suma, "CdtDbtInd") or sentido_codigo
                    if codigo_det == "DBIT":
                        suma_detalles -= abs(valor_det)
                    elif codigo_det == "CRDT":
                        suma_detalles += abs(valor_det)
                    else:
                        contrastable = False
                if monedas_detalle and moneda and monedas_detalle != {moneda}:
                    avisos.append(
                        "Ojo con un apunte agrupado: sus detalles vienen en "
                        f"moneda distinta ({', '.join(sorted(monedas_detalle))}) "
                        f"que el apunte ({moneda}); no se ha contrastado la "
                        "suma de detalles."
                    )
                elif contrastable:
                    apunte_con_signo = -abs(valor) if sentido_codigo == "DBIT" else abs(valor)
                    if suma_detalles != apunte_con_signo:
                        avisos.append(
                            "Ojo con un apunte agrupado: la suma de sus "
                            f"detalles es {format(suma_detalles, 'f')} y el "
                            f"apunte declara {format(apunte_con_signo, 'f')} "
                            "(descuadre de "
                            f"{format(suma_detalles - apunte_con_signo, 'f')}). "
                            "Han entrado los detalles tal cual."
                        )
            for detalle in unidades:
                # El signo propio del detalle manda sobre el del apunte.
                codigo_fila = (
                    _texto_ruta_xml(detalle, "CdtDbtInd") if detalle is not None else ""
                ) or sentido_codigo
                sentido = (
                    "abono"
                    if codigo_fila == "CRDT"
                    else "cargo"
                    if codigo_fila == "DBIT"
                    else codigo_fila
                )
                if detalle is not None and len(unidades) > 1:
                    importe_fila, moneda_fila = _importe_detalle_camt(detalle)
                    if not importe_fila:
                        detalles_sin_importe += 1
                        moneda_fila = moneda_fila or moneda
                else:
                    importe_fila, moneda_fila = importe_txt, moneda
                valor_fila = _decimal_bc3(importe_fila) if importe_fila else None
                if valor_fila is not None and codigo_fila == "DBIT":
                    importe_fila = format(-abs(valor_fila), "f")
                elif valor_fila is not None and codigo_fila == "CRDT":
                    importe_fila = format(abs(valor_fila), "f")
                concepto, estructurada = _concepto_sepa(
                    _hijo_xml(detalle, "RmtInf") if detalle is not None else None
                )
                if not concepto:
                    concepto = _texto_ruta_xml(apunte, "AddtlNtryInf")
                deudor = (
                    _texto_ruta_xml(detalle, "RltdPties", "Dbtr", "Nm")
                    if detalle is not None
                    else ""
                )
                acreedor = (
                    _texto_ruta_xml(detalle, "RltdPties", "Cdtr", "Nm")
                    if detalle is not None
                    else ""
                )
                # En un cargo el deudor es el titular y en un abono el
                # acreedor, si el detalle no lo repite.
                if codigo_fila == "DBIT" and not deudor:
                    deudor = titular
                if codigo_fila == "CRDT" and not acreedor:
                    acreedor = titular
                filas.append(
                    _fila_sepa(
                        tipo="apunte de extracto SEPA",
                        mensaje=mensaje,
                        fecha_creacion=creacion,
                        lote=_texto_ruta_xml(extracto, "Id"),
                        fecha=fecha,
                        deudor=deudor,
                        iban_deudor=(
                            _texto_ruta_xml(detalle, "RltdPties", "DbtrAcct", "Id", "IBAN")
                            if detalle is not None
                            else ""
                        )
                        or (cuenta if codigo_fila == "DBIT" else ""),
                        acreedor=acreedor,
                        iban_acreedor=(
                            _texto_ruta_xml(detalle, "RltdPties", "CdtrAcct", "Id", "IBAN")
                            if detalle is not None
                            else ""
                        )
                        or (cuenta if codigo_fila == "CRDT" else ""),
                        cuenta_extracto=cuenta,
                        importe=importe_fila,
                        moneda=moneda_fila,
                        sentido=sentido,
                        estado=estado,
                        reversion=reversion,
                        mandato=(
                            _texto_ruta_xml(detalle, "Refs", "MndtId")
                            if detalle is not None
                            else ""
                        ),
                        referencia=(
                            _primer_texto_xml(
                                detalle,
                                (("Refs", "EndToEndId"), ("Refs", "TxId")),
                            )
                            if detalle is not None
                            else ""
                        ),
                        referencia_interna=_texto_ruta_xml(apunte, "AcctSvcrRef"),
                        concepto=concepto,
                        referencia_estructurada=estructurada,
                    )
                )
                if len(filas) > MAX_FILAS:
                    raise _error_lectura(
                        nombre,
                        "tiene más de 2.000.000 de apuntes, el máximo. No se ha cargado nada.",
                    )
        resumen = _hijo_xml(extracto, "TxsSummry")
        _contraste_sepa(
            avisos,
            "el resumen del extracto",
            _texto_ruta_xml(resumen, "TotalEntries", "NbOfNtries"),
            _texto_ruta_xml(resumen, "TotalEntries", "Sum"),
            len(apuntes),
            creditos + debitos,
            importes_malos,
            monedas,
        )
        _contraste_sepa(
            avisos,
            "los abonos del resumen",
            _texto_ruta_xml(resumen, "TotalCdtNtries", "NbOfNtries"),
            _texto_ruta_xml(resumen, "TotalCdtNtries", "Sum"),
            num_creditos,
            creditos,
            0,
            monedas_creditos,
        )
        _contraste_sepa(
            avisos,
            "los cargos del resumen",
            _texto_ruta_xml(resumen, "TotalDbtNtries", "NbOfNtries"),
            _texto_ruta_xml(resumen, "TotalDbtNtries", "Sum"),
            num_debitos,
            debitos,
            0,
            monedas_debitos,
        )
        saldo_apertura = _saldo_camt(extracto, "OPBD")
        saldo_cierre = _saldo_camt(extracto, "CLBD")
        if saldo_apertura is not None and saldo_cierre is not None and not importes_malos:
            apertura, moneda_apertura = saldo_apertura
            cierre, moneda_cierre = saldo_cierre
            monedas_saldo = {m for m in (moneda_apertura, moneda_cierre) if m}
            if len(monedas) > 1 or (monedas_saldo and monedas and monedas_saldo != monedas):
                avisos.append(
                    "Ojo con los saldos: vienen en moneda distinta que los "
                    "apuntes o entre sí (saldos: "
                    f"{', '.join(sorted(monedas_saldo)) or 'sin moneda'}; "
                    f"apuntes: {', '.join(sorted(monedas)) or 'sin moneda'}) "
                    "y no se han contrastado, porque no se suman monedas "
                    "distintas."
                )
                calculado = cierre
            else:
                calculado = apertura + creditos - debitos
                if calculado == cierre:
                    avisos.append(
                        f"Saldos contrastados: apertura {format(apertura, 'f')} "
                        f"+ abonos {format(creditos, 'f')} − cargos "
                        f"{format(debitos, 'f')} = cierre {format(cierre, 'f')}."
                    )
                else:
                    avisos.append(
                        f"Ojo con los saldos: apertura {format(apertura, 'f')} "
                        f"+ abonos {format(creditos, 'f')} − cargos "
                        f"{format(debitos, 'f')} da {format(calculado, 'f')} y "
                        f"el cierre declarado es {format(cierre, 'f')} "
                        f"(diferencia {format(calculado - cierre, 'f')})."
                    )
        if detalles_expandidos:
            avisos.append(
                f"Hay apuntes agrupados que se han abierto en "
                f"{detalles_expandidos} filas de detalle; "
                "los totales se han contrastado sobre los apuntes."
            )
    if detalles_sin_importe:
        avisos.append(
            f"Ojo: {detalles_sin_importe} "
            f"{'detalle' if detalles_sin_importe == 1 else 'detalles'} de "
            "apuntes agrupados venían sin importe: han entrado como filas "
            "con el importe vacío para no desaparecer ni duplicar el del "
            "apunte."
        )
    if reversiones:
        avisos.append(
            f"Ojo: hay {reversiones} "
            f"{'apunte marcado' if reversiones == 1 else 'apuntes marcados'} "
            "como reversión (columna «reversion» = sí): anulan un apunte "
            "anterior, tenlo en cuenta al conciliar para no contar dos veces."
        )
    if not filas:
        raise _error_lectura(
            nombre,
            "es un extracto SEPA pero no trae ningún apunte que cargar. No se ha cargado nada.",
        )
    _aviso_esenciales_sepa(
        avisos, filas, ("importe", "moneda", "fecha", "sentido", "cuenta_extracto")
    )
    avisos.insert(
        0,
        f"SEPA {version} cargado: {len(filas)} apuntes de extracto como "
        "filas, importe con signo (abono positivo, cargo negativo). Solo "
        "se ha leído el archivo: no se ha validado el esquema oficial "
        "SEPA ni se ha enviado nada al banco.",
    )
    return list(_COLUMNAS_SEPA), filas, avisos


def _tipo_sepa(raiz: Any) -> tuple[str, Any, str] | None:
    """Tipo SEPA de un XML por su cuerpo ISO 20022, o None si no lo es.

    Devuelve (clase, cuerpo, versión): clase «adeudo», «transferencia»
    o «extracto». La versión sale del espacio de nombres
    (``pain.008.001.02``…); sin espacio, se reconoce por las etiquetas
    y la versión queda como el nombre genérico.
    """
    cuerpos = {
        "CstmrDrctDbtInitn": ("adeudo", "pain.008"),
        "CstmrCdtTrfInitn": ("transferencia", "pain.001"),
        "BkToCstmrStmt": ("extracto", "camt.053"),
    }
    for hijo in raiz:
        encontrado = cuerpos.get(_nombre_local(hijo.tag))
        if encontrado:
            clase, generica = encontrado
            espacio = hijo.tag[1:].split("}", 1)[0] if hijo.tag.startswith("{") else ""
            coincidencia = re.search(r"(pain|camt)\.\d{3}\.\d{3}\.\d{2}", espacio)
            return clase, hijo, coincidencia.group(0) if coincidencia else generica
    return None


def _leer_sepa(nombre: str, contenido: bytes) -> tuple[list[str], list[dict], list[str]]:
    """Lee un archivo SEPA bancario (XML ISO 20022) como operaciones.

    Adeudos pain.008, transferencias pain.001 y extractos camt.053,
    con una fila por operación: deudor y acreedor con su IBAN, importe
    y moneda, fecha de cobro/ejecución/apunte, mandato y tipo de
    adeudo, referencias y concepto. Los totales declarados en
    cabecera, lotes y resumen/saldos del extracto se contrastan con
    lo leído y cualquier descuadre se avisa, nunca se corrige en
    silencio. Límites declarados: solo lectura, no se valida el
    esquema oficial SEPA ni se envía nada al banco; valores tal cual.
    """
    raiz = _raiz_xml(
        nombre,
        contenido,
        "no es un SEPA válido: los ficheros SEPA son XML "
        "(pain.001, pain.008 o camt.053) y este no se puede leer "
        "como XML. Revisa el archivo o pide al banco que lo vuelva "
        "a generar. No se ha cargado nada.",
    )
    detectado = _tipo_sepa(raiz)
    if detectado is None:
        raise _error_lectura(
            nombre,
            "es XML pero no parece un SEPA de adeudos (pain.008), "
            "transferencias (pain.001) ni extracto (camt.053). Si es "
            "otro XML, súbelo con extensión .xml. No se ha cargado nada.",
        )
    clase, cuerpo, version = detectado
    if clase == "extracto":
        columnas, filas, avisos = _leer_sepa_camt(nombre, cuerpo, version)
    else:
        columnas, filas, avisos = _leer_sepa_pain(
            nombre, cuerpo, adeudo=clase == "adeudo", version=version
        )
    # Un segundo cuerpo ISO 20022 en el mismo Document no se carga:
    # se avisa con su nombre en vez de desaparecer en silencio.
    cuerpos = [
        _nombre_local(hijo.tag)
        for hijo in raiz
        if _nombre_local(hijo.tag) in ("CstmrDrctDbtInitn", "CstmrCdtTrfInitn", "BkToCstmrStmt")
    ]
    if len(cuerpos) > 1:
        avisos.append(
            "Ojo: el archivo trae más de un cuerpo SEPA "
            f"({', '.join(cuerpos)}); solo se ha cargado el primero "
            f"(«{cuerpos[0]}») y el resto no se ha cargado. Divide el "
            "archivo si necesitas también lo demás."
        )
    return columnas, filas, avisos


