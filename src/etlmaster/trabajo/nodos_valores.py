"""Transformar columnas y cambiar valores de las celdas."""

import math
import re
from datetime import datetime, timedelta
from decimal import Decimal, localcontext

from etlmaster.dominio.tipos import (
    Columna,
    Tabla,
    Valor,
    convertir,
    es_vacio,
    nombre_visible_tipo,
)
from etlmaster.dominio.validaciones import (
    TextoNoSanoError,
    validar_diccionario,
    validar_en_opciones,
    validar_tupla,
)
from etlmaster.entrada.formatos import ClaveJsonDuplicadaError, cargar_json_sin_duplicadas

from .nodos_ayudas import (
    _columna_existente,
    _columnas_objetivo,
    _comparable,
    _con_aviso_cuentas,
    _fecha_de_valor,
    _nombre_libre,
    _nombre_nueva_columna,
    _normalizar_numero,
    _sin_acentos,
    _transformar_columna,
    _transformar_columnas,
    particionar,
)
from .nodos_resultado import (
    LIMITE_DETALLE_DESCARTADAS,
    FilaApartada,
    FilaError,
    ResultadoAccion,
)


def _duplicar_tabla(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    return particionar(entradas[0].con_filas(list(entradas[0].filas)))


def _anadir_columna_numerada(
    parametros: dict,
    entradas: list[Tabla],
    *,
    por_defecto: str,
    primera: bool,
    papel: str,
) -> ResultadoAccion:
    tabla = entradas[0]
    nombre_crudo = parametros.get("nombre") or por_defecto
    if not isinstance(nombre_crudo, str) or not nombre_crudo.strip():
        raise ValueError(f"Pon un nombre a la columna de {papel}.")
    nombre = nombre_crudo.strip()
    if tabla.columna(nombre) is not None:
        raise ValueError(
            f"Ya hay una columna llamada «{nombre}». Elige otro nombre para la columna de {papel}."
        )
    columna_nueva = Columna(nombre, "entero")
    columnas = (columna_nueva,) + tabla.columnas if primera else tabla.columnas + (columna_nueva,)
    empezar = parametros.get("empezar_en", 1)
    try:
        inicio = convertir(empezar, "entero")
    except ValueError as exc:
        raise ValueError("«Empezar en» debe ser un número entero.") from exc
    assert isinstance(inicio, int)
    filas = []
    for indice, fila in enumerate(tabla.filas, start=inicio):
        nueva = dict(fila)
        nueva[nombre] = indice
        filas.append(nueva)
    return particionar(Tabla(columnas, filas))


def _numerar_filas(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Numerar filas»: identificador al principio o número al final.

    Sin nombre, el modo «id» usa «id» y el modo «numero» usa «nº de
    fila», como los pasos retirados que fusiona.
    """
    modo = parametros.get("modo") or "id"
    if modo not in ("id", "numero"):
        raise ValueError(
            "Elige dónde va el número: al principio como identificador "
            "o al final como número de fila."
        )
    if modo == "id":
        return _anadir_columna_numerada(
            parametros, entradas, por_defecto="id", primera=True, papel="identificador"
        )
    return _anadir_columna_numerada(
        parametros, entradas, por_defecto="nº de fila", primera=False, papel="número de fila"
    )


def _tomar_muestra(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    tabla = entradas[0]
    cantidad_cruda = parametros.get("cantidad", 100)
    if isinstance(cantidad_cruda, bool) or not isinstance(cantidad_cruda, int | float | str):
        raise ValueError("La cantidad de la muestra debe ser un número entero.")
    try:
        cantidad = convertir(cantidad_cruda, "entero")
    except ValueError as exc:
        raise ValueError("La cantidad de la muestra debe ser un número entero.") from exc
    assert isinstance(cantidad, int)
    if cantidad < 0:
        raise ValueError("La cantidad de la muestra no puede ser negativa.")
    filas = list(tabla.filas[:cantidad])
    descartadas = len(tabla.filas) - len(filas)
    detalle = tuple(
        FilaApartada(
            fila,
            f"Fuera de la muestra: solo se toman las primeras {len(filas)} filas.",
            numero,
        )
        for numero, fila in enumerate(
            tabla.filas[cantidad : cantidad + LIMITE_DETALLE_DESCARTADAS], cantidad + 1
        )
    )
    avisos: tuple[str, ...] = ()
    if descartadas:
        avisos = (
            f"Se han quedado fuera {descartadas} filas; la muestra son las primeras {len(filas)}.",
        )
    return particionar(
        tabla.con_filas(filas),
        avisos=avisos,
        descartadas=descartadas,
        detalle_descartadas=detalle,
    )


def _quitar_espacios_dobles(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    return _transformar_columna(
        parametros,
        entradas,
        lambda v: re.sub(r"\s+", " ", v) if isinstance(v, str) else v,
    )


def _quitar_acentos(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    return _transformar_columnas(
        _columnas_objetivo(entradas[0], parametros),
        entradas,
        lambda v: _sin_acentos(v) if isinstance(v, str) else v,
        tipo_resultado="texto",
    )


def _buscar_reemplazar(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    buscar = parametros.get("buscar")
    if not isinstance(buscar, str) or buscar == "":
        raise ValueError("Escribe el texto que quieres buscar.")
    reemplazo = parametros.get("reemplazo") or ""
    if not isinstance(reemplazo, str):
        raise ValueError("El texto de reemplazo debe ser texto.")
    return _transformar_columna(
        parametros,
        entradas,
        lambda v: v.replace(buscar, reemplazo) if isinstance(v, str) else v,
    )


def _coincide_referencia(
    valor_celda: Valor, columna_referencia: Columna, valor_buscado: Valor
) -> bool:
    """Dice si una celda es exactamente el valor que identifica la fila.

    Vacío buscado solo coincide con celda vacía. En texto la igualdad es
    exacta (salvo espacios de los extremos): «A-123» y «a-123» son
    códigos distintos y no deben fundirse. En los demás tipos se compara
    ya convertido, para que «45,99» y «45.99» (o «05/02/2026» y
    «2026-02-05») sean el mismo valor; una celda que no encaja con su
    tipo no coincide con un valor válido.
    """
    if es_vacio(valor_buscado):
        return es_vacio(valor_celda)
    if es_vacio(valor_celda):
        return False
    tipo = columna_referencia.tipo
    if tipo in ("texto", "email", "url"):
        return str(valor_celda).strip() == str(valor_buscado).strip()
    try:
        if tipo == "duracion":
            return convertir(valor_celda, tipo) == convertir(valor_buscado, tipo)
        return _comparable(valor_celda, tipo) == _comparable(valor_buscado, tipo)
    except ValueError:
        return False


def tabla_errores_con_motivo(
    columnas: tuple[Columna, ...], filas_error: tuple[FilaError, ...]
) -> Tabla:
    """Tabla de las filas apartadas con su motivo en una columna final.

    Es lo que recibe «Ver filas con errores» por una conexión de
    error: las filas tal cual, sin juzgarlas otra vez, y el motivo
    visible y exportable. Si la tabla ya trae una columna llamada
    «motivo del error», la nueva se numera para no pisarla.
    """
    usados = {columna.nombre for columna in columnas}
    nombre_motivo = _nombre_libre("motivo del error", usados)
    filas = []
    for error in filas_error:
        fila = {columna.nombre: error.fila.get(columna.nombre) for columna in columnas}
        # Columnas que la fila trae y la tabla no declara (p. ej. la de
        # repetición repuesta en una caja) no se pierden en silencio.
        for nombre, valor in error.fila.items():
            fila.setdefault(nombre, valor)
        fila[nombre_motivo] = error.motivo
        filas.append(fila)
    extras = [
        Columna(nombre, "texto")
        for fila in filas
        for nombre in fila
        if nombre not in usados and nombre != nombre_motivo
    ]
    columnas_finales = list(columnas)
    for extra in extras:
        if extra.nombre not in {c.nombre for c in columnas_finales}:
            columnas_finales.append(extra)
    columnas_finales.append(Columna(nombre_motivo, "texto"))
    return Tabla(tuple(columnas_finales), filas)


def _ver_filas_con_errores(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Ver filas con errores»: pasa las apartadas tal cual, sin juzgar.

    No transforma ni particiona otra vez (las filas ya vienen apartadas con su motivo
    en la última columna, puesta al dirigir la conexión de error
    aquí). Con varios pasos dirigidos aquí se juntan uno debajo de
    otro uniendo columnas; una columna que llega con tipos distintos
    pasa a texto y se dice en el aviso. Cuentas: entraron = salen.
    """
    columnas: list[Columna] = []
    tipos_en_conflicto: list[str] = []
    for entrada in entradas:
        for columna in entrada.columnas:
            previa = next((c for c in columnas if c.nombre == columna.nombre), None)
            if previa is None:
                columnas.append(columna)
            elif previa.tipo != columna.tipo and columna.nombre not in tipos_en_conflicto:
                tipos_en_conflicto.append(columna.nombre)
                columnas[columnas.index(previa)] = Columna(columna.nombre, "texto")
    filas: list[dict] = []
    for entrada in entradas:
        for fila in entrada.filas:
            filas.append({columna.nombre: fila.get(columna.nombre) for columna in columnas})
    total = len(filas)
    pasos = len(entradas)
    if total == 0:
        aviso = (
            "No ha llegado ninguna fila con errores: salen 0 filas. "
            "Si esperabas alguna, revisa que la conexión que llega "
            "aquí sea la de error del paso de origen."
        )
    else:
        aviso = (
            f"Filas con errores recogidas: entraron {total} "
            f"{'fila' if total == 1 else 'filas'} de {pasos} "
            f"{'paso' if pasos == 1 else 'pasos'} y salen {total} tal "
            "cual, con su motivo en la última columna; no se ha "
            "descartado ninguna."
        )
    avisos = [aviso]
    if tipos_en_conflicto:
        lista = ", ".join(f"«{nombre}»" for nombre in tipos_en_conflicto)
        avisos.append(
            f"La columna {lista} llega con tipos distintos según el "
            "paso de origen: sale como texto para no perder ningún valor."
        )
    return ResultadoAccion(Tabla(tuple(columnas), filas), (), tuple(avisos), 0)


def _celda_es_lo_visto(celda: Valor, columna: Columna, visto: object) -> bool:
    """Dice si la celda sigue siendo el valor que se vio al elegirla.

    El valor visto puede no encajar con el tipo (una fila apartada
    corregida desde la rama de error): entonces se compara tal cual,
    como texto exacto, nunca se inventa una conversión.
    """
    if es_vacio(visto):
        return es_vacio(celda)
    if es_vacio(celda):
        return False
    try:
        buscado = convertir(visto, columna.tipo)  # type: ignore[arg-type]
    except ValueError:
        return str(celda).strip() == str(visto).strip()
    return _coincide_referencia(celda, columna, buscado)


def _cambiar_valores(cambios: list, tabla: Tabla) -> ResultadoAccion:
    """«Cambiar valores»: varios cambios de celda, o ninguno.

    Cada cambio elige columna (de la lista real) y fila concreta
    viendo los datos, con el valor que la celda tenía al elegirla
    como guarda; los cambios guardados del antiguo paso localizan su
    fila por columna y valor de referencia y deben encontrar
    exactamente una. Primero se recolecta y se valida todo —fila que
    ya no existe, celda que ya no tiene el valor visto, valor nuevo
    que no encaja, misma celda dos veces— y solo entonces se muta:
    si algo no encaja, error en llano con las cifras y ni una celda
    cambiada.
    """
    total_cambios = len(cambios)
    recolectados: list[tuple[int, str, Valor]] = []
    celdas_vistas: set[tuple[int, str]] = set()
    for numero, cambio in enumerate(cambios, start=1):
        if not isinstance(cambio, dict):
            raise ValueError(
                f"No se ha cambiado nada: el cambio {numero} de "
                f"{total_cambios} no está completo. Elige su columna y "
                "su fila viendo la tabla."
            )
        columna = _columna_existente(tabla, cambio.get("columna"), f"columna del cambio {numero}")
        valor_nuevo_crudo = cambio.get("valor_nuevo", "")
        if valor_nuevo_crudo is not None and not isinstance(
            valor_nuevo_crudo, str | int | float | bool
        ):
            raise ValueError(
                f"No se ha cambiado nada: el valor nuevo del cambio "
                f"{numero} debe ser un valor escrito."
            )
        if es_vacio(valor_nuevo_crudo):
            valor_nuevo: Valor = None
        else:
            try:
                valor_nuevo = convertir(valor_nuevo_crudo, columna.tipo)
            except ValueError as exc:
                raise ValueError(
                    f"No se ha cambiado nada (de {total_cambios} "
                    f"{'cambio' if total_cambios == 1 else 'cambios'} en la lista): "
                    f"el valor nuevo del cambio {numero}, "
                    f"«{valor_nuevo_crudo}», no encaja con el tipo "
                    f"«{nombre_visible_tipo(columna.tipo)}» de la "
                    f"columna «{columna.nombre}»: {exc}"
                ) from exc
        fila_cruda = cambio.get("fila")
        if fila_cruda is not None and fila_cruda != "":
            if isinstance(fila_cruda, bool) or not isinstance(fila_cruda, int | float | str):
                raise ValueError(
                    f"No se ha cambiado nada: la fila del cambio {numero} no es un número de fila."
                )
            try:
                fila_numero = int(fila_cruda)  # type: ignore[arg-type]
            except (TypeError, ValueError):
                raise ValueError(
                    f"No se ha cambiado nada: la fila del cambio {numero} "
                    f"«{fila_cruda}» no es un número de fila."
                ) from None
            if isinstance(fila_cruda, float) and not fila_cruda.is_integer():
                raise ValueError(
                    f"No se ha cambiado nada: la fila del cambio {numero} "
                    "no es un número entero de fila."
                )
            if fila_numero < 1 or fila_numero > len(tabla.filas):
                raise ValueError(
                    f"No se ha cambiado nada (de {total_cambios} "
                    f"{'cambio' if total_cambios == 1 else 'cambios'} en la lista): "
                    f"el cambio {numero} apunta a la fila {fila_numero} y la tabla que llega tiene "
                    f"{len(tabla.filas)} filas. Esa fila ya no existe: "
                    "vuelve a elegir la celda viendo los datos."
                )
            indice = fila_numero - 1
            if "valor_actual" in cambio and not _celda_es_lo_visto(
                tabla.filas[indice].get(columna.nombre), columna, cambio.get("valor_actual")
            ):
                ahora = tabla.filas[indice].get(columna.nombre)
                raise ValueError(
                    f"No se ha cambiado nada (de {total_cambios} "
                    f"{'cambio' if total_cambios == 1 else 'cambios'} en la lista): "
                    f"en la fila {fila_numero}, «{columna.nombre}» ya no vale "
                    f"«{cambio.get('valor_actual')}» como cuando "
                    f"se eligió la celda; ahora vale «{ahora}». Vuelve a "
                    "elegir la celda viendo los datos."
                )
        elif cambio.get("columna_referencia") or "valor_referencia" in cambio:
            referencia_cruda = cambio.get("columna_referencia")
            referencia = (
                columna
                if not (isinstance(referencia_cruda, str) and referencia_cruda.strip())
                else _columna_existente(
                    tabla, referencia_cruda, f"columna que identifica la fila del cambio {numero}"
                )
            )
            valor_referencia = cambio.get("valor_referencia", "")
            if es_vacio(valor_referencia):
                buscado: Valor = None
                donde = f"«{referencia.nombre}» está vacía"
            else:
                try:
                    buscado = convertir(valor_referencia, referencia.tipo)
                except ValueError as exc:
                    raise ValueError(
                        f"No se ha cambiado nada (de {total_cambios} "
                        f"{'cambio' if total_cambios == 1 else 'cambios'} en la lista): "
                        f"el valor que identifica la fila del "
                        f"cambio {numero}, «{valor_referencia}», no encaja "
                        f"con el tipo «{nombre_visible_tipo(referencia.tipo)}» "
                        f"de la columna «{referencia.nombre}»: {exc}"
                    ) from exc
                donde = f"«{referencia.nombre}» es «{valor_referencia}»"
            encontradas = [
                i
                for i, fila in enumerate(tabla.filas)
                if _coincide_referencia(fila.get(referencia.nombre), referencia, buscado)
            ]
            if len(encontradas) != 1:
                raise ValueError(
                    f"No se ha cambiado nada (de {total_cambios} "
                    f"{'cambio' if total_cambios == 1 else 'cambios'} en la lista): "
                    f"el cambio {numero} ha encontrado {len(encontradas)} filas "
                    f"donde {donde} y solo puede "
                    "cambiar una celda cuando encuentra exactamente una."
                )
            indice = encontradas[0]
        else:
            raise ValueError(
                f"No se ha cambiado nada: el cambio {numero} de "
                f"{total_cambios} no dice qué fila cambiar. Pulsa la "
                "celda en la tabla o elige su fila en la lista."
            )
        celda = (indice, columna.nombre)
        if celda in celdas_vistas:
            raise ValueError(
                f"No se ha cambiado nada (de {total_cambios} "
                f"{'cambio' if total_cambios == 1 else 'cambios'} en la lista): "
                f"la celda «{columna.nombre}» de la fila {indice + 1} "
                "aparece dos veces en la lista. Deja un solo cambio "
                "para esa celda."
            )
        celdas_vistas.add(celda)
        recolectados.append((indice, columna.nombre, valor_nuevo))
    filas = list(tabla.filas)
    for indice, nombre, valor_nuevo in recolectados:
        filas[indice][nombre] = valor_nuevo
    resultado = particionar(tabla.con_filas(filas))
    buenas = len(resultado.tabla.filas)
    apartadas = len(resultado.filas_error)
    filas_tocadas = len({indice for indice, _nombre, _valor in recolectados})
    aviso = (
        f"Se han cambiado {total_cambios} "
        f"{'celda' if total_cambios == 1 else 'celdas'} en {filas_tocadas} "
        f"{'fila' if filas_tocadas == 1 else 'filas'}: entraron "
        f"{len(tabla.filas)} filas y salen {buenas + apartadas} "
        f"({buenas} en la salida correcta y {apartadas} en la de error)."
    )
    return _con_aviso_cuentas(resultado, aviso)


def _modificar_unico_valor(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Cambiar valores» (antes «Modificar un único valor»): celdas concretas, o nada.

    La fila se localiza por una columna de referencia y su valor exacto
    (sin columna de referencia, por el valor actual de la propia
    columna que se modifica). Primero se recolectan todas las filas que
    coinciden y solo se muta si hay exactamente una: con 0 o con más de
    1 se levanta el error con la cifra real de encontradas y la tabla
    queda tal cual, sin cambio parcial. El valor nuevo se convierte al
    tipo de la columna; vacío deja la celda vacía.
    """
    tabla = entradas[0]
    cambios = parametros.get("cambios")
    if isinstance(cambios, list) and cambios:
        return _cambiar_valores(cambios, tabla)
    if isinstance(cambios, list):
        # Lista vacía explícita: paso recién creado (p. ej. desde una
        # plantilla) al que aún no se le ha elegido ninguna celda. No
        # es un error ni cambia nada; se avisa en llano.
        return particionar(
            tabla,
            avisos=(
                "Todavía no has elegido ningún valor concreto que "
                "cambiar: abre el paso y elige las celdas viendo la "
                "tabla. De momento no se ha cambiado nada.",
            ),
        )
    if cambios is not None and not isinstance(cambios, list):
        raise ValueError("Los cambios deben ser una lista de celdas elegidas en la tabla.")
    columna = _columna_existente(tabla, parametros.get("columna"), "columna que quieres modificar")
    referencia_cruda = parametros.get("columna_referencia")
    if referencia_cruda is None or (
        isinstance(referencia_cruda, str) and not referencia_cruda.strip()
    ):
        referencia = columna
    else:
        referencia = _columna_existente(tabla, referencia_cruda, "columna que identifica la fila")
    valor_referencia = parametros.get("valor_referencia", "")
    if valor_referencia is not None and not isinstance(valor_referencia, str | int | float | bool):
        raise ValueError("El valor que identifica la fila debe ser un valor escrito.")
    valor_nuevo_crudo = parametros.get("valor_nuevo", "")
    if valor_nuevo_crudo is not None and not isinstance(
        valor_nuevo_crudo, str | int | float | bool
    ):
        raise ValueError("El valor nuevo debe ser un valor escrito.")
    # Validar los dos valores antes de buscar: un valor que no encaja es
    # error de parámetro, nunca un «0 filas encontradas» disfrazado.
    if es_vacio(valor_referencia):
        buscado: Valor = None
        donde = f"«{referencia.nombre}» está vacía"
    else:
        try:
            buscado = convertir(valor_referencia, referencia.tipo)
        except ValueError as exc:
            raise ValueError(
                f"El valor que identifica la fila, «{valor_referencia}», no encaja "
                f"con el tipo «{nombre_visible_tipo(referencia.tipo)}» de la "
                f"columna «{referencia.nombre}»: {exc}"
            ) from exc
        donde = f"«{referencia.nombre}» es «{valor_referencia}»"
    if es_vacio(valor_nuevo_crudo):
        valor_nuevo: Valor = None
    else:
        try:
            valor_nuevo = convertir(valor_nuevo_crudo, columna.tipo)
        except ValueError as exc:
            raise ValueError(
                f"El valor nuevo, «{valor_nuevo_crudo}», no encaja con el tipo "
                f"«{nombre_visible_tipo(columna.tipo)}» de la columna "
                f"«{columna.nombre}»: {exc}"
            ) from exc
    # Recolectar primero, mutar después: la garantía atómica del nodo.
    encontradas = [
        indice
        for indice, fila in enumerate(tabla.filas)
        if _coincide_referencia(fila.get(referencia.nombre), referencia, buscado)
    ]
    if len(encontradas) != 1:
        raise ValueError(
            f"No se ha cambiado nada: se han encontrado {len(encontradas)} "
            f"filas donde {donde}. Este paso solo cambia una celda cuando "
            "encuentra exactamente una fila; revisa el valor que "
            "identifica la fila o elige otra columna que la identifique."
        )
    filas = list(tabla.filas)
    filas[encontradas[0]][columna.nombre] = valor_nuevo
    avisos = (f"Se ha modificado una sola celda: «{columna.nombre}» de la fila donde {donde}.",)
    return particionar(tabla.con_filas(filas), avisos=avisos)


# Operaciones de «Modificar valor»: id -> etiqueta llana para avisos y
# errores. La compatibilidad se juzga por el tipo de la columna de cada
# valor elegido, no por la pinta de la celda: un «10,00» en una columna
# de número es un número, y un «10» en una de texto es un texto.
_OPERACIONES_MODIFICAR_VALOR: dict[str, str] = {
    "sumar": "sumar",
    "restar": "restar, en orden",
    "multiplicar": "multiplicar",
    "dividir": "dividir, en orden",
    "porcentaje_cambio": "porcentaje de cambio del primero al segundo",
    "media": "media",
    "minimo": "mínimo",
    "maximo": "máximo",
    "dias_entre": "días entre dos fechas (segunda menos primera)",
    "sumar_dias": "sumar días a una fecha",
    "unir": "unir textos",
    "y": "y (sí solo si todas son sí)",
    "o": "o (sí si alguna es sí)",
}
_OPERACIONES_NUMERICAS_MODIFICAR = frozenset(
    {"sumar", "restar", "multiplicar", "dividir", "porcentaje_cambio", "media", "minimo", "maximo"}
)
_TIPOS_NUMERICOS_MODIFICAR = frozenset({"entero", "numero", "porcentaje"})


def _fallo_modificar_valor(mensaje: str) -> ValueError:
    """Error llano de «Modificar valor»: siempre sin cambiar nada."""
    return ValueError(f"No se ha cambiado nada: {mensaje}")


def _json_o_valor_modificar(crudo: object, papel: str, ejemplo: str) -> object:
    """Parámetro estructurado o su texto JSON del formulario genérico.

    La interfaz específica enviará la lista/el diccionario tal cual; el
    formulario genérico, que solo sabe de texto, envía el mismo
    contenido como texto JSON. Las dos formas ejecutan igual.
    """
    if not isinstance(crudo, str):
        return crudo
    if not crudo.strip():
        return None
    try:
        # Sin claves repetidas: dos «columna» en un operando se
        # quedaban con la última y el cálculo usaba otra columna.
        return cargar_json_sin_duplicadas(crudo)
    except ClaveJsonDuplicadaError as exc:
        raise _fallo_modificar_valor(
            f"«{papel}» trae la clave «{exc.clave}» repetida y un valor "
            f"taparía al otro. Ejemplo: {ejemplo}."
        ) from exc
    except TextoNoSanoError as exc:
        raise _fallo_modificar_valor(
            f"«{papel}» trae en «{exc.ruta}» un texto con caracteres "
            "que no se pueden guardar (un carácter suelto o de "
            f"control). Corrígelo y vuelve a intentarlo. Ejemplo: {ejemplo}."
        ) from exc
    except (ValueError, RecursionError) as exc:
        raise _fallo_modificar_valor(
            f"«{papel}» no se entiende como texto JSON. Ejemplo: {ejemplo}."
        ) from exc


def _columna_modificar_valor(tabla: Tabla, nombre: object, papel: str) -> Columna:
    """Columna pedida, con el error llano y la garantía atómica."""
    try:
        return _columna_existente(tabla, nombre, papel)
    except ValueError as exc:
        raise _fallo_modificar_valor(str(exc)) from exc


def _clave_buscada_modificar_valor(crudo: object, papel: str, columna_clave: Columna) -> Valor:
    """Valor de clave validado y convertido al tipo de la columna clave.

    Una clave vacía no identifica ninguna fila de forma estable, y una
    que no encaja con el tipo de la columna clave es un error de
    parámetro, nunca un «0 filas encontradas» disfrazado.
    """
    if not isinstance(crudo, str | int | float | bool) or es_vacio(crudo):
        raise _fallo_modificar_valor(
            f"{papel} debe ser un valor de la columna clave "
            f"«{columna_clave.nombre}», escrito y no vacío; una clave "
            "vacía no identifica la fila el mes siguiente."
        )
    if isinstance(crudo, float) and not math.isfinite(crudo):
        raise _fallo_modificar_valor(f"{papel}, «{crudo}», no es una clave usable.")
    try:
        return convertir(crudo, columna_clave.tipo)
    except ValueError as exc:
        raise _fallo_modificar_valor(
            f"{papel}, «{crudo}», no encaja con el tipo "
            f"«{nombre_visible_tipo(columna_clave.tipo)}» de la columna "
            f"clave «{columna_clave.nombre}»: {exc}"
        ) from exc


def _fila_por_clave_modificar_valor(
    filas: list[dict],
    columna_clave: Columna,
    buscado: Valor,
    papel: str,
    valor_crudo: object,
) -> int:
    """Índice de la única fila con esa clave, o error atómico con la cifra.

    La fila se localiza por la clave estable, nunca por su posición:
    si el mes siguiente las filas vienen reordenadas, se encuentra la
    misma fila; si la clave falta o está repetida, no se toca nada.
    """
    encontradas = [
        indice
        for indice, fila in enumerate(filas)
        if _coincide_referencia(fila.get(columna_clave.nombre), columna_clave, buscado)
    ]
    if len(encontradas) != 1:
        raise _fallo_modificar_valor(
            f"{papel} ha encontrado {len(encontradas)} filas donde "
            f"«{columna_clave.nombre}» es «{valor_crudo}» y solo puede "
            "usar una celda cuando encuentra exactamente una fila. "
            "Revisa que esa clave exista una sola vez en la tabla que llega."
        )
    return encontradas[0]


def _texto_valor_modificar_valor(valor: Valor) -> str:
    """Valor para el aviso, en llano: sí/no y decimal con coma."""
    if valor is None:
        return "(vacío)"
    if isinstance(valor, bool):
        return "sí" if valor else "no"
    if isinstance(valor, float):
        if valor.is_integer() and abs(valor) < 1e16:
            return str(int(valor))
        return str(valor).replace(".", ",")
    if isinstance(valor, int) and abs(valor) >= 10**16:
        # Un entero de 300 cifras en el aviso no se lee: notación
        # científica, como el número guardado del que viene.
        return f"{float(valor):.6g}".replace(".", ",")
    return str(valor)


def _numero_desde_decimal_modificar_valor(cantidad: Decimal) -> int | float:
    """Decimal calculado a valor de celda, sin ruido binario."""
    if cantidad == cantidad.to_integral_value():
        return int(cantidad)
    return _normalizar_numero(float(cantidad))


def _calcular_modificar_valor(
    operacion: str, operandos: list[dict], separador: str, _preciso: bool = False
) -> tuple[Valor, str]:
    """Resultado y tipo del resultado, validando tipos y operación.

    Raises:
        ValueError: en llano y sin cambiar nada si la operación no
            encaja con los tipos de las columnas elegidas, si el
            número de valores no es el que la operación necesita o si
            se divide entre cero.
    """
    etiqueta = _OPERACIONES_MODIFICAR_VALOR[operacion]
    if operacion in ("porcentaje_cambio", "dias_entre", "sumar_dias") and len(operandos) != 2:
        raise _fallo_modificar_valor(
            f"«{etiqueta}» necesita exactamente dos valores y has "
            f"elegido {len(operandos)}. Deja dos valores elegidos."
        )
    if operacion in _OPERACIONES_NUMERICAS_MODIFICAR:
        for operando in operandos:
            if operando["columna"].tipo not in _TIPOS_NUMERICOS_MODIFICAR:
                raise _fallo_modificar_valor(
                    f"«{etiqueta}» es para números y el valor elegido "
                    f"{operando['numero']} («{operando['valor_clave']}»·"
                    f"«{operando['columna'].nombre}») es de tipo "
                    f"«{nombre_visible_tipo(operando['columna'].tipo)}». "
                    "Elige valores de columnas de número o cambia la operación."
                )
        tipos_elegidos = {operando["columna"].tipo for operando in operandos}
        if (
            operacion in ("sumar", "restar", "media", "minimo", "maximo", "porcentaje_cambio")
            and "porcentaje" in tipos_elegidos
            and tipos_elegidos != {"porcentaje"}
        ):
            raise _fallo_modificar_valor(
                f"«{etiqueta}» mezclando un porcentaje con un número "
                "es ambiguo: no se sabe si el porcentaje vale sus "
                "puntos o su fracción. Elige valores todos en "
                "porcentaje o todos en número; para aplicar un "
                "porcentaje a una cantidad usa «multiplicar»."
            )
        cantidades = [Decimal(str(operando["convertido"])) for operando in operandos]
        if not _preciso:
            # Enteros de más de 28 dígitos: la precisión por defecto
            # de Decimal los redondeaba en silencio al operar.
            digitos = sum(len(c.as_tuple().digits) + abs(c.as_tuple().exponent) for c in cantidades)
            if digitos > 100_000:
                raise _fallo_modificar_valor(
                    f"«{etiqueta}» da un resultado demasiado grande para "
                    "guardarlo como número. Revisa los valores elegidos."
                )
            with localcontext() as contexto:
                contexto.prec = max(50, digitos * 2 + 20)
                return _calcular_modificar_valor(operacion, operandos, separador, True)
        # Un porcentaje guarda puntos (28,5 = 28,5 %): al sumar o
        # promediar manda el punto, pero al multiplicar o dividir es
        # una fracción (10 % de 200 son 20, no 2.000).
        resultado_porcentaje = False
        if operacion in ("multiplicar", "dividir"):
            tipos_operandos = [operando["columna"].tipo for operando in operandos]
            # 10 % × 20 % = 2 % y 10 % ÷ 2 = 5 % salen en porcentaje;
            # 10 % × 200 = 20 y 20 % ÷ 10 % = 2 salen en número.
            resultado_porcentaje = (
                all(tipo == "porcentaje" for tipo in tipos_operandos)
                if operacion == "multiplicar"
                else tipos_operandos[0] == "porcentaje"
                and all(tipo != "porcentaje" for tipo in tipos_operandos[1:])
            )
            cantidades = [
                cantidad / 100 if operando["columna"].tipo == "porcentaje" else cantidad
                for cantidad, operando in zip(cantidades, operandos, strict=True)
            ]
        if operacion == "sumar":
            cantidad = sum(cantidades, Decimal(0))
        elif operacion == "restar":
            cantidad = cantidades[0] - sum(cantidades[1:], Decimal(0))
        elif operacion == "multiplicar":
            cantidad = Decimal(1)
            for otra in cantidades:
                cantidad *= otra
        elif operacion == "dividir":
            for operando, divisor in zip(operandos[1:], cantidades[1:], strict=True):
                if divisor == 0:
                    raise _fallo_modificar_valor(
                        "no se puede dividir entre cero: el valor "
                        f"elegido {operando['numero']} "
                        f"(«{operando['valor_clave']}»·"
                        f"«{operando['columna'].nombre}») vale 0."
                    )
            cantidad = cantidades[0]
            for divisor in cantidades[1:]:
                cantidad /= divisor
        elif operacion == "porcentaje_cambio":
            if cantidades[0] == 0:
                raise _fallo_modificar_valor(
                    "no se puede calcular el porcentaje de cambio "
                    "desde cero: el primer valor elegido "
                    f"(«{operandos[0]['valor_clave']}»·"
                    f"«{operandos[0]['columna'].nombre}») vale 0 y "
                    "sería dividir entre cero."
                )
            cantidad = (cantidades[1] - cantidades[0]) / cantidades[0] * 100
        elif operacion == "media":
            cantidad = sum(cantidades, Decimal(0)) / len(cantidades)
        elif operacion == "minimo":
            cantidad = min(cantidades)
        else:  # maximo
            cantidad = max(cantidades)
        tipos = {operando["columna"].tipo for operando in operandos}
        # Un resultado que no cabe en un número finito (1e308 x 1e308)
        # no se guarda como entero de 616 cifras en una columna de
        # número: error llano y atómico, como dividir entre cero. En
        # porcentaje el resultado vuelve a puntos (x100), así que el
        # tope se mira sobre el valor ya en puntos.
        valor_final = (
            cantidad * 100
            if operacion in ("multiplicar", "dividir") and resultado_porcentaje
            else cantidad
        )
        if tipos != {"entero"} and abs(valor_final) > Decimal("1.7976931348623157e308"):
            raise _fallo_modificar_valor(
                f"«{etiqueta}» da un resultado demasiado grande para "
                "guardarlo como número. Revisa los valores elegidos; "
                "para cantidades así trabaja en otra unidad (miles, "
                "millones) antes de operar."
            )
        if operacion in ("multiplicar", "dividir") and resultado_porcentaje:
            # 10 % × 20 % = 2 % y 10 % ÷ 2 = 5 %: vuelve a puntos.
            return _numero_desde_decimal_modificar_valor(cantidad * 100), "porcentaje"
        if operacion == "porcentaje_cambio" or (
            tipos == {"porcentaje"}
            and operacion in ("sumar", "restar", "media", "minimo", "maximo")
        ):
            tipo_resultado = "porcentaje"
        elif tipos == {"entero"} and operacion in (
            "sumar",
            "restar",
            "multiplicar",
            "minimo",
            "maximo",
        ):
            tipo_resultado = "entero"
        else:
            tipo_resultado = "numero"
        return _numero_desde_decimal_modificar_valor(cantidad), tipo_resultado
    if operacion == "dias_entre":
        for operando in operandos:
            if operando["columna"].tipo not in ("fecha", "fecha_hora"):
                raise _fallo_modificar_valor(
                    f"«{etiqueta}» es para fechas y el valor elegido "
                    f"{operando['numero']} («{operando['valor_clave']}»·"
                    f"«{operando['columna'].nombre}») es de tipo "
                    f"«{nombre_visible_tipo(operando['columna'].tipo)}». "
                    "Elige dos valores de columnas de fecha."
                )
        primera = _fecha_de_valor(operandos[0]["convertido"])
        segunda = _fecha_de_valor(operandos[1]["convertido"])
        return (segunda - primera).days, "entero"
    if operacion == "sumar_dias":
        fecha_elegida, dias_elegidos = operandos
        if fecha_elegida["columna"].tipo not in ("fecha", "fecha_hora"):
            raise _fallo_modificar_valor(
                "«sumar días a una fecha» necesita que el primer "
                f"valor sea una fecha y el elegido 1 "
                f"(«{fecha_elegida['valor_clave']}»·"
                f"«{fecha_elegida['columna'].nombre}») es de tipo "
                f"«{nombre_visible_tipo(fecha_elegida['columna'].tipo)}». "
                "Elige primero la fecha y después los días."
            )
        if dias_elegidos["columna"].tipo not in ("entero", "numero"):
            raise _fallo_modificar_valor(
                "«sumar días a una fecha» necesita que el segundo "
                f"valor sea el número de días y el elegido 2 "
                f"(«{dias_elegidos['valor_clave']}»·"
                f"«{dias_elegidos['columna'].nombre}») es de tipo "
                f"«{nombre_visible_tipo(dias_elegidos['columna'].tipo)}». "
                "Elige primero la fecha y después los días."
            )
        dias = dias_elegidos["convertido"]
        if isinstance(dias, float) and not dias.is_integer():
            raise _fallo_modificar_valor(
                f"los días a sumar deben ser un número entero y el "
                f"segundo valor elegido vale "
                f"«{_texto_valor_modificar_valor(dias)}»."
            )
        try:
            if fecha_elegida["columna"].tipo == "fecha":
                resultado_fecha = _fecha_de_valor(fecha_elegida["convertido"]) + timedelta(
                    days=int(dias)
                )
                return resultado_fecha.isoformat(), "fecha"
            momento = datetime.fromisoformat(str(fecha_elegida["convertido"]))
            return (momento + timedelta(days=int(dias))).isoformat(), "fecha_hora"
        except OverflowError as exc:
            raise _fallo_modificar_valor(
                "la fecha resultante queda fuera del calendario al "
                f"sumar {_texto_valor_modificar_valor(dias)} días."
            ) from exc
    if operacion == "unir":
        for operando in operandos:
            if operando["columna"].tipo not in ("texto", "email", "url"):
                raise _fallo_modificar_valor(
                    f"«{etiqueta}» es para textos y el valor elegido "
                    f"{operando['numero']} («{operando['valor_clave']}»·"
                    f"«{operando['columna'].nombre}») es de tipo "
                    f"«{nombre_visible_tipo(operando['columna'].tipo)}». "
                    "Elige valores de columnas de texto o cambia la operación."
                )
        return separador.join(str(operando["convertido"]) for operando in operandos), "texto"
    # y / o: solo sí/no.
    for operando in operandos:
        if operando["columna"].tipo != "si_no":
            raise _fallo_modificar_valor(
                f"«{etiqueta}» es para valores de sí o no y el valor "
                f"elegido {operando['numero']} "
                f"(«{operando['valor_clave']}»·"
                f"«{operando['columna'].nombre}») es de tipo "
                f"«{nombre_visible_tipo(operando['columna'].tipo)}». "
                "Elige valores de columnas de sí o no o cambia la operación."
            )
    valores = [bool(operando["convertido"]) for operando in operandos]
    return (all(valores) if operacion == "y" else any(valores)), "si_no"


def _cabe_en_destino_modificar_valor(tipo_resultado: str, tipo_destino: str) -> bool:
    """Dice si el resultado puede rellenar una celda de ese tipo.

    Sin conversiones silenciosas entre familias: un número no se
    vuelve texto ni una fecha con hora pierde su hora por el camino.
    Dentro de los números manda además la conversión: un resultado
    con decimales no cabe en una columna sin decimales.
    """
    if tipo_resultado in _TIPOS_NUMERICOS_MODIFICAR:
        return tipo_destino in _TIPOS_NUMERICOS_MODIFICAR
    if tipo_resultado == "fecha":
        return tipo_destino in ("fecha", "fecha_hora")
    if tipo_resultado == "fecha_hora":
        return tipo_destino == "fecha_hora"
    if tipo_resultado == "texto":
        return tipo_destino in ("texto", "email", "url")
    return tipo_resultado == tipo_destino


def _modificar_valor(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Modificar valor»: operar con celdas elegidas por clave, o nada.

    Parámetros exactos (la interfaz específica los envía estructurados;
    el formulario genérico envía ``operandos`` y ``destino`` como texto
    JSON con el mismo contenido, porque sus tipos de parámetro son
    texto/seleccion/columna):

    - ``columna_clave``: columna estable que identifica cada fila.
    - ``operandos``: lista de dos o más
      ``{"valor_clave": ..., "columna": ...}``, en orden. Cada uno es
      la celda de esa columna en la única fila cuya columna clave vale
      ``valor_clave``; nunca se usa el número de fila.
    - ``operacion``: ``sumar``, ``restar``, ``multiplicar``,
      ``dividir``, ``porcentaje_cambio``, ``media``, ``minimo`` o
      ``maximo`` (números); ``dias_entre`` o ``sumar_dias`` (fechas,
      exactamente dos valores); ``unir`` (textos); ``y`` u ``o``
      (sí/no). Restar y dividir van en orden, valor a valor.
    - ``separador``: solo para ``unir``; por defecto un espacio y
      puede ser vacío.
    - ``destino``: ``{"valor_clave": ..., "columna": ...}`` para
      rellenar esa celda existente, o ``{"valor_clave": ...}`` junto
      con ``columna_destino`` para rellenar solo esa fila en la
      columna nueva.
    - ``columna_destino``: nombre de una columna nueva. Sin
      ``destino``, todas las filas llevan el mismo resultado en ella;
      con ``destino`` sin columna, solo la fila destino y las demás
      quedan vacías. No vale a la vez que una columna destino
      existente, ni si el nombre ya existe.

    Primero se recolecta y se valida todo —cada clave exactamente una
    fila, celdas no vacías que encajan con su tipo, operación según
    los tipos conectados, división entre cero, destino único y no
    circular (el destino no puede ser una de las celdas elegidas ni
    la propia columna clave de su fila)— y solo entonces se muta una
    copia: cualquier fallo es un error en llano y la tabla queda tal
    cual. El aviso enseña los operandos elegidos con su valor, el
    resultado, el destino y las cuentas de filas reconciliadas.
    """
    tabla = entradas[0]
    filas_entrada = list(tabla.filas)
    columna_clave = _columna_modificar_valor(
        tabla,
        parametros.get("columna_clave"),
        "columna clave que identifica cada fila",
    )
    operacion_cruda = parametros.get("operacion")
    if operacion_cruda is None or operacion_cruda == "":
        operacion_cruda = "sumar"
    try:
        operacion = validar_en_opciones(
            operacion_cruda, "operación", tuple(_OPERACIONES_MODIFICAR_VALOR)
        )
    except (TypeError, ValueError) as exc:
        lista = ", ".join(f"«{etiqueta}»" for etiqueta in _OPERACIONES_MODIFICAR_VALOR.values())
        raise _fallo_modificar_valor(f"elige una operación de estas: {lista}.") from exc
    separador = parametros.get("separador", " ")
    if separador is None:
        separador = " "
    if not isinstance(separador, str):
        raise _fallo_modificar_valor("el separador al unir textos debe ser texto.")
    operandos_crudos = _json_o_valor_modificar(
        parametros.get("operandos"),
        "operandos",
        '[{"valor_clave": "A-123", "columna": "importe"}, '
        '{"valor_clave": "B-200", "columna": "importe"}]',
    )
    try:
        operandos_lista = validar_tupla(operandos_crudos, "operandos", minimo=2)
    except (TypeError, ValueError) as exc:
        raise _fallo_modificar_valor(
            "elige al menos dos valores, cada uno con el valor de la "
            f"columna clave «{columna_clave.nombre}» de su fila y su "
            "columna, por ejemplo "
            '[{"valor_clave": "A-123", "columna": "importe"}, '
            '{"valor_clave": "B-200", "columna": "importe"}].'
        ) from exc
    # Recolectar primero, mutar después: la garantía atómica del nodo.
    operandos: list[dict] = []
    for numero, crudo in enumerate(operandos_lista, start=1):
        try:
            operando_crudo = validar_diccionario(crudo, f"valor elegido {numero}")
        except TypeError as exc:
            raise _fallo_modificar_valor(
                f"el valor elegido {numero} no está completo: debe "
                "decir el valor de la clave de su fila y su columna."
            ) from exc
        if "valor_clave" not in operando_crudo or "columna" not in operando_crudo:
            raise _fallo_modificar_valor(
                f"el valor elegido {numero} no está completo: debe "
                "decir el valor de la clave de su fila («valor_clave») "
                "y su columna («columna»)."
            )
        columna = _columna_modificar_valor(
            tabla, operando_crudo.get("columna"), f"columna del valor elegido {numero}"
        )
        valor_clave = operando_crudo.get("valor_clave")
        buscado = _clave_buscada_modificar_valor(
            valor_clave, f"la clave del valor elegido {numero}", columna_clave
        )
        indice = _fila_por_clave_modificar_valor(
            filas_entrada,
            columna_clave,
            buscado,
            f"el valor elegido {numero}",
            valor_clave,
        )
        celda = filas_entrada[indice].get(columna.nombre)
        if es_vacio(celda):
            raise _fallo_modificar_valor(
                f"el valor elegido {numero} («{valor_clave}»·"
                f"«{columna.nombre}») está vacío y no se puede operar "
                "con un hueco. Elige otra celda o rellena ese valor antes."
            )
        try:
            convertido = convertir(celda, columna.tipo)
        except ValueError as exc:
            raise _fallo_modificar_valor(
                f"el valor elegido {numero} («{valor_clave}»·"
                f"«{columna.nombre}») vale «{celda}» y no encaja con "
                f"el tipo «{nombre_visible_tipo(columna.tipo)}» de su "
                f"columna: {exc}"
            ) from exc
        operandos.append(
            {
                "numero": numero,
                "valor_clave": valor_clave,
                "columna": columna,
                "indice": indice,
                "convertido": convertido,
            }
        )
    destino_crudo = _json_o_valor_modificar(
        parametros.get("destino"),
        "destino",
        '{"valor_clave": "TOTAL", "columna": "importe"}',
    )
    columna_destino_cruda = parametros.get("columna_destino")
    if columna_destino_cruda is not None and not isinstance(columna_destino_cruda, str):
        raise _fallo_modificar_valor("el nombre de la columna nueva de destino debe ser texto.")
    columna_destino_nombre = (
        columna_destino_cruda.strip() if isinstance(columna_destino_cruda, str) else ""
    )
    destino: dict | None = None
    destino_columna: Columna | None = None
    if destino_crudo is not None:
        try:
            destino_dict = validar_diccionario(destino_crudo, "destino")
        except TypeError as exc:
            raise _fallo_modificar_valor(
                "la celda destino debe decir el valor de la clave de "
                'su fila y su columna, por ejemplo {"valor_clave": '
                '"TOTAL", "columna": "importe"}.'
            ) from exc
        if "valor_clave" not in destino_dict:
            raise _fallo_modificar_valor(
                "la celda destino no dice qué fila rellenar: debe "
                "llevar el valor de la clave de su fila («valor_clave»)."
            )
        valor_clave_destino = destino_dict.get("valor_clave")
        buscado_destino = _clave_buscada_modificar_valor(
            valor_clave_destino, "la clave de la celda destino", columna_clave
        )
        indice_destino = _fila_por_clave_modificar_valor(
            filas_entrada,
            columna_clave,
            buscado_destino,
            "la celda destino",
            valor_clave_destino,
        )
        columna_destino_existente = destino_dict.get("columna")
        if columna_destino_existente is not None and columna_destino_existente != "":
            destino_columna = _columna_modificar_valor(
                tabla, columna_destino_existente, "columna de la celda destino"
            )
        destino = {"valor_clave": valor_clave_destino, "indice": indice_destino}
    if destino_columna is not None and columna_destino_nombre:
        raise _fallo_modificar_valor(
            f"has elegido dos destinos a la vez: la celda existente "
            f"«{destino_columna.nombre}» y la columna nueva "
            f"«{columna_destino_nombre}». Deja solo uno de los dos."
        )
    if destino is None and not columna_destino_nombre:
        raise _fallo_modificar_valor(
            "elige dónde va el resultado: una celda destino por su "
            "clave y su columna, o el nombre de una columna nueva."
        )
    if destino is not None and destino_columna is None and not columna_destino_nombre:
        raise _fallo_modificar_valor(
            "la celda destino dice qué fila rellenar pero no qué "
            "columna: añade su columna existente o el nombre de una "
            "columna nueva."
        )
    nombre_columna_nueva: str | None = None
    if columna_destino_nombre:
        try:
            nombre_columna_nueva = _nombre_nueva_columna(
                tabla, columna_destino_nombre, "columna nueva de destino"
            )
        except ValueError as exc:
            raise _fallo_modificar_valor(str(exc)) from exc
    if destino_columna is not None and destino is not None:
        if destino_columna.nombre == columna_clave.nombre:
            raise _fallo_modificar_valor(
                f"la celda destino no puede ser la propia columna "
                f"clave «{columna_clave.nombre}»: esa fila dejaría de "
                "identificarse por «"
                f"{destino['valor_clave']}» y el mes siguiente ya no "
                "se encontraría. Elige otra columna destino."
            )
        for operando in operandos:
            if (
                operando["indice"] == destino["indice"]
                and operando["columna"].nombre == destino_columna.nombre
            ):
                raise _fallo_modificar_valor(
                    f"la celda destino («{destino['valor_clave']}»·"
                    f"«{destino_columna.nombre}») es la misma celda "
                    f"que el valor elegido {operando['numero']}: el "
                    "resultado se pisaría a sí mismo. Elige otra "
                    "celda destino o una columna nueva."
                )
    resultado, tipo_resultado = _calcular_modificar_valor(operacion, operandos, separador)
    valor_destino: Valor = resultado
    if destino_columna is not None:
        if not _cabe_en_destino_modificar_valor(tipo_resultado, destino_columna.tipo):
            raise _fallo_modificar_valor(
                f"el resultado es de tipo "
                f"«{nombre_visible_tipo(tipo_resultado)}» y no cabe en "
                f"la columna destino «{destino_columna.nombre}», de "
                f"tipo «{nombre_visible_tipo(destino_columna.tipo)}». "
                "Elige otra celda destino o una columna nueva."
            )
        try:
            valor_destino = convertir(resultado, destino_columna.tipo)
        except ValueError as exc:
            raise _fallo_modificar_valor(
                f"el resultado, «{_texto_valor_modificar_valor(resultado)}», "
                f"no cabe en la columna destino "
                f"«{destino_columna.nombre}», de tipo "
                f"«{nombre_visible_tipo(destino_columna.tipo)}»: {exc} "
                "Elige otra celda destino o una columna nueva."
            ) from exc
    # Todo validado: ahora sí, mutar una copia.
    filas = [dict(fila) for fila in filas_entrada]
    if destino_columna is not None and destino is not None:
        filas[destino["indice"]][destino_columna.nombre] = valor_destino
        tabla_salida = tabla.con_filas(filas)
        destino_texto = f"en «{destino['valor_clave']}»·«{destino_columna.nombre}»"
        cambio_texto = "se ha cambiado 1 celda y las demás quedan igual"
    elif nombre_columna_nueva is not None and destino is not None:
        for indice, fila in enumerate(filas):
            fila[nombre_columna_nueva] = resultado if indice == destino["indice"] else None
        tabla_salida = Tabla(
            tabla.columnas + (Columna(nombre_columna_nueva, tipo_resultado),), filas
        )
        demas = len(filas) - 1
        destino_texto = (
            f"en la columna nueva «{nombre_columna_nueva}» de la fila "
            f"«{destino['valor_clave']}», vacía en "
            + ("la otra fila" if demas == 1 else f"las demás {demas} filas")
        )
        cambio_texto = (
            "se ha añadido 1 columna y se ha rellenado 1 celda; ninguna celda existente ha cambiado"
        )
    else:
        assert nombre_columna_nueva is not None
        for fila in filas:
            fila[nombre_columna_nueva] = resultado
        tabla_salida = Tabla(
            tabla.columnas + (Columna(nombre_columna_nueva, tipo_resultado),), filas
        )
        destino_texto = f"en la columna nueva «{nombre_columna_nueva}» en " + (
            "la única fila" if len(filas) == 1 else f"las {len(filas)} filas"
        )
        cambio_texto = (
            "se ha añadido 1 columna con el mismo resultado en todas "
            "las filas; ninguna celda existente ha cambiado"
        )
    resultado_accion = particionar(tabla_salida)
    buenas = len(resultado_accion.tabla.filas)
    apartadas = len(resultado_accion.filas_error)
    partes = [
        f"«{operando['valor_clave']}»·«{operando['columna'].nombre}» = "
        f"{_texto_valor_modificar_valor(operando['convertido'])}"
        for operando in operandos
    ]
    conector = {
        "sumar": " + ",
        "restar": " − ",
        "multiplicar": " × ",
        "dividir": " ÷ ",
        "sumar_dias": " + ",
        "y": " y ",
        "o": " o ",
    }.get(operacion, "; ")
    if operacion == "unir":
        conector = f" «{separador}» " if separador else " + "
    aviso = (
        f"«Modificar valor» ({_OPERACIONES_MODIFICAR_VALOR[operacion]}): "
        f"{conector.join(partes)} → "
        f"{_texto_valor_modificar_valor(valor_destino)} {destino_texto}. "
        f"Entraron {len(filas_entrada)} "
        f"{'fila' if len(filas_entrada) == 1 else 'filas'} y salen "
        f"{buenas + apartadas} ({buenas} en la salida correcta y "
        f"{apartadas} en la de error); {cambio_texto}."
    )
    return _con_aviso_cuentas(resultado_accion, aviso)


