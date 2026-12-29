"""Apilar tablas, buscar en otra y buscar parecidos."""

import re

from etlmaster.dominio.tipos import (
    Columna,
    Tabla,
    convertir,
    es_vacio,
    nombre_visible_tipo,
)

from .nodos_ayudas import (
    _clave_union_tipo,
    _clave_valor,
    _columna_existente,
    _es_si,
    _indice_secundaria,
    _lista_columnas,
    _nombre_libre,
    _sin_acentos,
    _tipo_efectivo_union,
    particionar,
)
from .nodos_resultado import (
    FilaError,
    ResultadoAccion,
)


def _tipo_apilado(tipo_a: str, tipo_b: str) -> str:
    """Tipo resultante al apilar dos columnas con el mismo nombre."""
    if tipo_a == tipo_b:
        return tipo_a
    if {tipo_a, tipo_b} == {"entero", "numero"}:
        return "numero"
    if "porcentaje" in (tipo_a, tipo_b) and {tipo_a, tipo_b} <= {
        "entero",
        "numero",
        "porcentaje",
    }:
        return "porcentaje"
    if tipo_a == "texto":
        return tipo_b
    if tipo_b == "texto":
        return tipo_a
    return "texto"


def _apilar(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """Apila dos o más tablas uniendo las columnas de todas.

    Con ``columna_origen`` añade una columna que dice de qué tabla viene
    cada fila, con los nombres de ``origenes`` si llegan (uno por tabla)
    o «tabla 1», «tabla 2»…
    """
    if len(entradas) < 2:
        raise ValueError("«Apilar tablas» necesita al menos dos tablas de entrada.")
    columnas: list[Columna] = []
    tipos_por_columna: dict[str, list[str]] = {}
    for tabla in entradas:
        for columna in tabla.columnas:
            tipos = tipos_por_columna.setdefault(columna.nombre, [])
            if columna.tipo not in tipos:
                tipos.append(columna.tipo)
            existente = next((c for c in columnas if c.nombre == columna.nombre), None)
            if existente is None:
                columnas.append(columna)
            else:
                fusionada = Columna(columna.nombre, _tipo_apilado(existente.tipo, columna.tipo))
                columnas[columnas.index(existente)] = fusionada
    avisos: list[str] = []
    for columna in columnas:
        tipos = tipos_por_columna[columna.nombre]
        if len(tipos) < 2 or set(tipos) <= {"entero", "numero", "porcentaje"}:
            continue
        nombres = " y ".join(nombre_visible_tipo(tipo) for tipo in tipos)
        if columna.tipo == "texto":
            avisos.append(
                f"«{columna.nombre}» viene como {nombres} según la tabla: "
                "al apilar queda como texto, sin perder ningún valor."
            )
        else:
            avisos.append(
                f"«{columna.nombre}» viene como {nombres} según la tabla: "
                f"al apilar queda como {nombre_visible_tipo(columna.tipo)} y "
                "los valores que no encajan van a la salida de error de "
                "este paso. Pon «Cambiar el tipo» justo después y cámbiala "
                "a Texto para recuperarlos todos."
            )
    con_origen = _es_si(parametros.get("columna_origen"), "columna de origen")
    nombre_origen = None
    origenes: list[str] = []
    if con_origen:
        crudo = parametros.get("nombre_columna_origen") or "origen"
        if not isinstance(crudo, str) or not crudo.strip():
            raise ValueError("Pon un nombre a la columna de origen.")
        nombre_origen = crudo.strip()
        if any(c.nombre == nombre_origen for c in columnas):
            raise ValueError(
                f"Ya hay una columna llamada «{nombre_origen}». Elige otro "
                "nombre para la columna de origen."
            )
        crudos = parametros.get("origenes")
        if crudos is not None:
            if not isinstance(crudos, list | tuple):
                raise ValueError("Escribe un nombre de origen por tabla.")
            for origen in crudos:
                if not isinstance(origen, str) or not origen.strip():
                    raise ValueError("Cada nombre de origen debe ser un texto no vacío.")
                origenes.append(origen.strip())
            # Añadir o quitar una tabla no debe romper el paso: los
            # nombres que faltan se completan y los que sobran se dejan
            # fuera (el editor del lienzo mantiene la lista al día).
            origenes = origenes[: len(entradas)] + [
                f"tabla {i}" for i in range(len(origenes) + 1, len(entradas) + 1)
            ]
        else:
            origenes = [f"tabla {i}" for i in range(1, len(entradas) + 1)]
        columnas.append(Columna(nombre_origen, "texto"))
    filas: list[dict] = []
    for indice, tabla in enumerate(entradas):
        for fila in tabla.filas:
            nueva = dict(fila)
            if nombre_origen is not None:
                nueva[nombre_origen] = origenes[indice]
            filas.append(nueva)
    return particionar(Tabla(tuple(columnas), filas), avisos=tuple(avisos))


def apilar_con_apartadas(
    parametros: dict,
    entradas: list[Tabla],
    apartadas_por_entrada: list[tuple[FilaError, ...]],
) -> ResultadoAccion:
    """Apila llevando también las apartadas de cada tabla de entrada.

    Las filas que cada fuente o paso anterior apartó en su salida de
    error atraviesan el apilado en la salida de error de este paso, ya
    con las columnas de la tabla junta y su origen: así un «Cambiar el
    tipo» justo después rescata las de todas las tablas de una vez, en
    vez de perderlas al apilar primero y limpiar después.

    Args:
        parametros: parámetros de «Apilar tablas».
        entradas: tablas buenas de entrada, en orden de puerto.
        apartadas_por_entrada: filas de error de cada entrada, en el
            mismo orden (vacío si esa entrada viene de la salida de
            error, que ya viaja como tabla buena).

    Returns:
        Resultado del apilado con las apartadas en ``filas_error``.
    """
    resultado = _apilar(parametros, entradas)
    apartadas: list[FilaError] = []
    con_origen = _es_si(parametros.get("columna_origen"), "columna de origen")
    nombre_origen = None
    origenes: list[str] = []
    if con_origen:
        nombre_origen = str(parametros.get("nombre_columna_origen") or "origen").strip()
        crudos = parametros.get("origenes")
        if isinstance(crudos, list | tuple):
            origenes = [str(origen).strip() for origen in crudos]
        origenes = origenes[: len(entradas)] + [
            f"tabla {i}" for i in range(len(origenes) + 1, len(entradas) + 1)
        ]
    for indice, errores in enumerate(apartadas_por_entrada):
        for error in errores:
            fila = dict(error.fila)
            if nombre_origen is not None:
                fila[nombre_origen] = origenes[indice]
            apartadas.append(FilaError(fila, error.columnas_malas, error.motivo, error.descartada))
    if not apartadas:
        return resultado
    avisos = list(resultado.avisos)
    avisos.append(
        f"{len(apartadas)} fila viene apartada de las tablas de entrada "
        "y sigue apartada en este paso, con su motivo."
        if len(apartadas) == 1
        else f"{len(apartadas)} filas vienen apartadas de las tablas de "
        "entrada y siguen apartadas en este paso, con su motivo."
    )
    return ResultadoAccion(
        resultado.tabla,
        tuple(resultado.filas_error) + tuple(apartadas),
        tuple(avisos),
        resultado.descartadas,
    )


def _buscar_en_otra(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    principal, secundaria = entradas[0], entradas[1]
    columna_principal = _columna_existente(
        principal, parametros.get("clave_principal"), "clave principal"
    )
    columna_secundaria = _columna_existente(
        secundaria, parametros.get("clave_secundaria"), "clave de la otra tabla"
    )
    clave_principal = columna_principal.nombre
    clave_secundaria = columna_secundaria.nombre
    tipo_clave = _tipo_efectivo_union(columna_principal.tipo, columna_secundaria.tipo)
    a_traer = _lista_columnas(secundaria, parametros.get("columnas_a_traer"), "columnas a traer")
    if not a_traer:
        raise ValueError("Elige al menos una columna a traer de la otra tabla.")
    si_no_encuentra = parametros.get("si_no_encuentra") or "vacio"
    if si_no_encuentra not in ("vacio", "cero", "error"):
        raise ValueError(
            "Elige qué hacer si no encuentra: dejar vacío, poner 0 en las "
            "columnas de número o mandar la fila a la salida de error."
        )
    usados = set(principal.nombres())
    traidas: list[tuple[Columna, str]] = []
    for nombre in a_traer:
        columna = secundaria.columna(nombre)
        assert columna is not None  # ya validada en _lista_columnas
        nombre_salida = _nombre_libre(nombre, usados)
        usados.add(nombre_salida)
        traidas.append((columna, nombre_salida))
    columnas = principal.columnas + tuple(
        Columna(nombre_salida, columna.tipo) for columna, nombre_salida in traidas
    )
    indice = _indice_secundaria(secundaria, clave_secundaria, tipo_clave)
    buscadas: set[tuple[str, object]] = set()
    filas: list[dict] = []
    errores: list[FilaError] = []
    sin_coincidencia = 0
    for fila in principal.filas:
        clave_union = _clave_union_tipo(fila.get(clave_principal), tipo_clave)
        if clave_union:
            buscadas.add(clave_union)
        encontradas = indice.get(clave_union, []) if clave_union else []
        nueva = dict(fila)
        if encontradas:
            otra = encontradas[0]  # buscar trae la primera que coincida
            for columna, nombre_salida in traidas:
                nueva[nombre_salida] = otra.get(columna.nombre)
            filas.append(nueva)
        else:
            sin_coincidencia += 1
            if si_no_encuentra == "error":
                for _, nombre_salida in traidas:
                    nueva[nombre_salida] = None
                errores.append(
                    FilaError(
                        nueva,
                        (clave_principal,),
                        f"«{clave_principal}» vale «{fila.get(clave_principal)}» y no "
                        "está en la otra tabla.",
                    )
                )
                continue
            for columna, nombre_salida in traidas:
                # El 0 solo tiene sentido en columnas de número; en las
                # demás, vacío sigue siendo vacío.
                nueva[nombre_salida] = (
                    0
                    if si_no_encuentra == "cero"
                    and columna.tipo in ("entero", "numero", "porcentaje")
                    else None
                )
            filas.append(nueva)
    lista_avisos: list[str] = []
    # Cuentas de la otra tabla que cuadran con su total: usadas (la
    # primera de cada clave buscada), repetidas no traídas y sin
    # pareja (incluida la clave vacía). Antes las sin pareja
    # desaparecían en silencio y el aviso de repetidas contaba
    # también claves que nadie había buscado.
    usadas = sum(1 for clave in buscadas if clave in indice)
    repetidas_no_traidas = sum(len(indice[clave]) - 1 for clave in buscadas if clave in indice)
    sin_pareja_secundaria = len(secundaria.filas) - usadas - repetidas_no_traidas
    vacias_secundaria = sum(1 for fila in secundaria.filas if es_vacio(fila.get(clave_secundaria)))
    if repetidas_no_traidas or sin_pareja_secundaria:
        partes = [f"{usadas} se ha usado" if usadas == 1 else f"{usadas} se han usado"]
        if repetidas_no_traidas:
            partes.append(
                f"{repetidas_no_traidas} no se ha traído por clave repetida "
                f"en «{clave_secundaria}» (se trae la primera)"
                if repetidas_no_traidas == 1
                else f"{repetidas_no_traidas} no se han traído por clave "
                f"repetida en «{clave_secundaria}» (se trae la primera)"
            )
        if sin_pareja_secundaria:
            detalle_vacias = (
                f" ({vacias_secundaria} con la clave vacía)" if vacias_secundaria else ""
            )
            partes.append(
                f"{sin_pareja_secundaria} no tiene pareja en la principal{detalle_vacias}"
                if sin_pareja_secundaria == 1
                else f"{sin_pareja_secundaria} no tienen pareja en la principal{detalle_vacias}"
            )
        total_secundaria = len(secundaria.filas)
        lista_avisos.append(
            f"De {'la fila' if total_secundaria == 1 else f'las {total_secundaria} filas'} "
            f"de la otra tabla: {', '.join(partes)}."
        )
    if sin_coincidencia and si_no_encuentra != "error":
        que = (
            "las columnas traídas de número quedan a 0 y las demás vacías"
            if si_no_encuentra == "cero"
            else "las columnas traídas quedan vacías"
        )
        lista_avisos.append(
            f"{sin_coincidencia} fila no ha encontrado coincidencia en la otra tabla; {que}."
            if sin_coincidencia == 1
            else f"{sin_coincidencia} filas no han encontrado coincidencia en la otra tabla; {que}."
        )
    return particionar(
        Tabla(columnas, filas), errores_previos=tuple(errores), avisos=tuple(lista_avisos)
    )


# Abreviaturas comunes que no deben bajar el parecido: se expanden a la
# misma palabra en los dos lados. Las formas jurídicas se quitan: «Talleres
# Pérez S.L.» y «Talleres Pérez» son el mismo nombre a estos efectos.
_ABREVIATURAS_PARECIDO = {
    "cia": "compania",
    "hnos": "hermanos",
    "hno": "hermano",
    "fco": "francisco",
    "fca": "francisca",
    "ma": "maria",
    "compañia": "compania",
    "sta": "santa",
    "sto": "santo",
    "sra": "senora",
    "sr": "senor",
    "dra": "doctora",
    "dr": "doctor",
    "avda": "avenida",
    "av": "avenida",
    "pza": "plaza",
    "ntra": "nuestra",
    "nta": "nuestra",
    "gral": "general",
    "adm": "administracion",
    "dist": "distribuciones",
    "serv": "servicios",
    "com": "comercial",
    "ind": "industrial",
}
_FORMAS_JURIDICAS = {"sa", "sl", "slu", "sc", "scoop", "cb", "sau", "sll"}
_PALABRAS_VACIAS_PARECIDO = {"de", "la", "el", "los", "las", "y", "e", "en", "del", "al"}
# Comparaciones texto a texto que se hacen como máximo en un paso: por
# encima, se para en llano en vez de colgar la aplicación.
_MAX_COMPARACIONES_PARECIDOS = 2_000_000
# Por debajo de este producto se compara todo con todo (exacto); por
# encima se bloquea por palabras compartidas o que empiezan igual.
_UMBRAL_BLOQUEO_PARECIDOS = 200_000


def _tokens_parecido(valor: object) -> tuple[str, ...]:
    """Texto normalizado en palabras para comparar parecidos.

    Sin acentos (la ñ se conserva), en minúsculas, sin puntuación,
    abreviaturas expandidas y sin formas jurídicas ni palabras vacías.
    «J. GARCÍA LÓPEZ» → («j», «garcia», «lopez»).
    """
    if es_vacio(valor):
        return ()
    texto = _sin_acentos(str(valor).casefold()).replace("mª", "maria")
    # Formas jurídicas con puntos («s.l.», «s. a.») antes de quitarlos.
    texto = re.sub(r"\bs\.?\s?[al]\.?\s?u?\.?\b", " ", texto)
    texto = re.sub(r"[^a-zñ0-9]+", " ", texto)
    tokens: list[str] = []
    for token in texto.split():
        if token in _FORMAS_JURIDICAS or token in _PALABRAS_VACIAS_PARECIDO:
            continue
        tokens.append(_ABREVIATURAS_PARECIDO.get(token, token))
    return tuple(tokens)


def _distancia_edicion(a: str, b: str) -> int:
    """Distancia de Levenshtein entre dos textos cortos."""
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    anterior = list(range(len(b) + 1))
    for i, letra_a in enumerate(a, start=1):
        actual = [i]
        for j, letra_b in enumerate(b, start=1):
            actual.append(
                min(
                    anterior[j] + 1,
                    actual[j - 1] + 1,
                    anterior[j - 1] + (0 if letra_a == letra_b else 1),
                )
            )
        anterior = actual
    return anterior[-1]


def _parecido_palabra(a: str, b: str) -> float:
    """Parecido 0–1 entre dos palabras: igual, inicial o letras cambiadas."""
    if a == b:
        return 1.0
    # Una inicial vale por la palabra que empieza por esa letra
    # («j» por «juan»), pero no del todo: también podría ser «jose».
    if len(a) == 1 and b.startswith(a):
        return 0.9
    if len(b) == 1 and a.startswith(b):
        return 0.9
    return 1.0 - _distancia_edicion(a, b) / max(len(a), len(b))


def _parecido_textos(tokens_a: tuple[str, ...], tokens_b: tuple[str, ...]) -> float:
    """Parecido 0–1 explicable entre dos textos ya normalizados.

    Combina el parecido palabra a palabra (cada palabra busca su mejor
    pareja en el otro lado, así el orden no importa: «García López,
    Juan» casa con «Juan García López») con el parecido de letras del
    texto entero, y se queda con el mayor de los dos.
    """
    if not tokens_a or not tokens_b:
        return 0.0
    if tokens_a == tokens_b:
        return 1.0
    # Emparejado voraz por mejor parecido de palabra.
    pares = sorted(
        (
            (_parecido_palabra(a, b), i, j)
            for i, a in enumerate(tokens_a)
            for j, b in enumerate(tokens_b)
        ),
        reverse=True,
    )
    usados_a: set[int] = set()
    usados_b: set[int] = set()
    suma = 0.0
    for parecido, i, j in pares:
        if i in usados_a or j in usados_b:
            continue
        usados_a.add(i)
        usados_b.add(j)
        suma += parecido
    por_palabras = 2.0 * suma / (len(tokens_a) + len(tokens_b))
    texto_a = " ".join(tokens_a)
    texto_b = " ".join(tokens_b)
    por_letras = 1.0 - _distancia_edicion(texto_a, texto_b) / max(len(texto_a), len(texto_b))
    return max(por_palabras, por_letras)


def _buscar_parecidos(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Buscar parecidos en otra tabla»: propone, nunca asigna en silencio.

    Cada fila de la principal sale con el candidato más parecido de la
    otra tabla, su parecido en %, el estado («seguro», «revisar» o
    «sin pareja») y el segundo candidato cuando queda cerca del mejor.
    Las columnas a traer solo se rellenan en «seguro» (90 % o más, o el
    umbral si es mayor, y ningún otro candidato cerca: a menos
    de 5 puntos, o por encima del 90 % a 10 puntos o menos);
    un candidato repetido en la otra tabla con datos distintos a traer
    también baja a «revisar», porque no se sabe cuál de los dos es.
    """
    principal, secundaria = entradas[0], entradas[1]
    columna_principal = _columna_existente(
        principal, parametros.get("columna_principal"), "columna de la principal"
    ).nombre
    columna_secundaria = _columna_existente(
        secundaria, parametros.get("columna_secundaria"), "columna de la otra tabla"
    ).nombre
    a_traer = _lista_columnas(secundaria, parametros.get("columnas_a_traer"), "columnas a traer")
    umbral_crudo = parametros.get("umbral", 85)
    if isinstance(umbral_crudo, bool) or not isinstance(umbral_crudo, int | float | str):
        raise ValueError("El parecido mínimo debe ser un número entre 50 y 100.")
    try:
        umbral = float(convertir(umbral_crudo, "numero"))  # type: ignore[arg-type]
    except ValueError as exc:
        raise ValueError("El parecido mínimo debe ser un número entre 50 y 100.") from exc
    if not 50 <= umbral <= 100:
        raise ValueError(
            f"El parecido mínimo debe estar entre 50 y 100; has puesto {umbral:g}. "
            "85 es un buen punto de partida."
        )
    # Candidatos distintos por texto normalizado: el mismo nombre
    # repetido es un solo candidato, pero si las columnas a traer
    # difieren entre las repeticiones no se puede asignar sin mirar.
    candidatos: list[dict] = []
    por_tokens: dict[tuple[str, ...], dict] = {}
    for fila in secundaria.filas:
        tokens = _tokens_parecido(fila.get(columna_secundaria))
        if not tokens:
            continue
        candidato = por_tokens.get(tokens)
        if candidato is None:
            candidato = {
                "texto": fila.get(columna_secundaria),
                "tokens": tokens,
                "fila": fila,
                "repetido_distinto": False,
            }
            por_tokens[tokens] = candidato
            candidatos.append(candidato)
        elif a_traer and any(
            _clave_valor(fila.get(nombre)) != _clave_valor(candidato["fila"].get(nombre))
            for nombre in a_traer
        ):
            candidato["repetido_distinto"] = True
    # Bloqueo por palabra o comienzo de palabra cuando comparar todo
    # con todo sería demasiado; en tablas pequeñas, todo con todo.
    bloquear = len(principal.filas) * len(candidatos) > _UMBRAL_BLOQUEO_PARECIDOS
    indice_bloqueo: dict[str, list[int]] = {}
    if bloquear:
        for indice, candidato in enumerate(candidatos):
            claves = set()
            for token in candidato["tokens"]:
                claves.add(token)
                claves.add(token[:3])
                claves.add(token[:1])
            for clave in claves:
                indice_bloqueo.setdefault(clave, []).append(indice)
    usados = set(principal.nombres())
    nombre_candidato = _nombre_libre("candidato propuesto", usados)
    usados.add(nombre_candidato)
    nombre_parecido = _nombre_libre("parecido", usados)
    usados.add(nombre_parecido)
    nombre_estado = _nombre_libre("estado del parecido", usados)
    usados.add(nombre_estado)
    nombre_otro = _nombre_libre("otro candidato", usados)
    usados.add(nombre_otro)
    nombre_parecido_otro = _nombre_libre("parecido del otro", usados)
    usados.add(nombre_parecido_otro)
    traidas: list[tuple[Columna, str]] = []
    for nombre in a_traer:
        columna = secundaria.columna(nombre)
        assert columna is not None  # ya validada en _lista_columnas
        nombre_salida = _nombre_libre(nombre, usados)
        usados.add(nombre_salida)
        traidas.append((columna, nombre_salida))
    columnas = (
        principal.columnas
        + (
            Columna(nombre_candidato, "texto"),
            Columna(nombre_parecido, "porcentaje"),
            Columna(nombre_estado, "texto"),
            Columna(nombre_otro, "texto"),
            Columna(nombre_parecido_otro, "porcentaje"),
        )
        + tuple(Columna(nombre_salida, columna.tipo) for columna, nombre_salida in traidas)
    )
    # Primera pasada barata: qué candidatos toca comparar por fila. Si
    # son demasiados se para aquí, antes de puntuar ni uno.
    planes: list[tuple[tuple[str, ...], list[int]]] = []
    comparaciones = 0
    for fila in principal.filas:
        tokens = _tokens_parecido(fila.get(columna_principal))
        if not tokens or not candidatos:
            planes.append((tokens, []))
            continue
        if bloquear:
            indices: set[int] = set()
            for token in tokens:
                for clave in (token, token[:3], token[:1]):
                    indices.update(indice_bloqueo.get(clave, ()))
            a_comparar = sorted(indices)
        else:
            a_comparar = list(range(len(candidatos)))
        comparaciones += len(a_comparar)
        if comparaciones > _MAX_COMPARACIONES_PARECIDOS:
            raise ValueError(
                "Hay demasiados nombres que comparar entre las dos tablas y "
                "el paso se ha parado antes de colgar la aplicación. Filtra "
                "antes una de las tablas (por ejemplo, por ciudad o por "
                "letra inicial) o divide el trabajo en tandas."
            )
        planes.append((tokens, a_comparar))
    filas: list[dict] = []
    conteos = {"seguro": 0, "revisar": 0, "sin pareja": 0}
    vacios = 0
    for fila, (tokens, a_comparar) in zip(principal.filas, planes, strict=True):
        nueva = dict(fila)
        if not tokens:
            vacios += 1
            nueva[nombre_candidato] = None
            nueva[nombre_parecido] = None
            nueva[nombre_estado] = "sin pareja"
            nueva[nombre_otro] = None
            nueva[nombre_parecido_otro] = None
            for _, nombre_salida in traidas:
                nueva[nombre_salida] = None
            conteos["sin pareja"] += 1
            filas.append(nueva)
            continue
        puntuados = sorted(
            ((_parecido_textos(tokens, candidatos[i]["tokens"]) * 100.0, i) for i in a_comparar),
            key=lambda par: (-par[0], par[1]),
        )
        mejor = puntuados[0] if puntuados else None
        segundo = puntuados[1] if len(puntuados) > 1 else None
        # Duda real: otro candidato que también propone y queda cerca
        # del mejor, o muy parecido (90 % o más) aunque el mejor sea
        # exacto: «Ana López» frente a «Ana Lopes» pueden ser dos
        # personas distintas.
        dudoso = (
            mejor is not None
            and segundo is not None
            and segundo[0] >= umbral
            and (
                mejor[0] - segundo[0] < 5.0
                or (segundo[0] >= 90.0 and mejor[0] - segundo[0] <= 10.0)
            )
        )
        if mejor is None or mejor[0] < umbral:
            estado = "sin pareja"
        elif (
            mejor[0] >= max(umbral, 90.0)
            and not dudoso
            and not candidatos[mejor[1]]["repetido_distinto"]
        ):
            estado = "seguro"
        else:
            estado = "revisar"
        conteos[estado] += 1
        nueva[nombre_candidato] = candidatos[mejor[1]]["texto"] if mejor else None
        nueva[nombre_parecido] = round(mejor[0], 1) if mejor else None
        nueva[nombre_estado] = estado
        # El segundo candidato solo se enseña cuando crea duda.
        if dudoso and segundo is not None:
            nueva[nombre_otro] = candidatos[segundo[1]]["texto"]
            nueva[nombre_parecido_otro] = round(segundo[0], 1)
        else:
            nueva[nombre_otro] = None
            nueva[nombre_parecido_otro] = None
        for columna, nombre_salida in traidas:
            nueva[nombre_salida] = (
                candidatos[mejor[1]]["fila"].get(columna.nombre)
                if estado == "seguro" and mejor is not None
                else None
            )
        filas.append(nueva)
    total = len(principal.filas)
    avisos = [
        f"Parecidos: {conteos['seguro']} seguro, {conteos['revisar']} a revisar "
        f"y {conteos['sin pareja']} sin pareja, de {total} filas. "
        "Solo «seguro» trae columnas de la otra tabla; «revisar» es una "
        "propuesta para que decidas tú, no una asignación."
    ]
    if vacios:
        avisos.append(
            f"{vacios} fila tiene «{columna_principal}» vacío y no puede tener pareja."
            if vacios == 1
            else f"{vacios} filas tienen «{columna_principal}» vacío y no pueden tener pareja."
        )
    return particionar(Tabla(columnas, filas), avisos=tuple(avisos))


