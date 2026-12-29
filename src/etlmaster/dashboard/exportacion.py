"""Foto de exportación del Dashboard y datos del detalle.

La foto es la verdad congelada que visten el HTML, el PDF y el PNG:
una sola foto compuesta en servidor desde el estado que se está
viendo, sin recalcular cifras por otro camino. Aquí vive también la
pieza pura de datos personales: qué nombres de columna se tratan
como personales por defecto y cómo se ocultan sus valores. La marca
persistente confirmada por la persona manda sobre esta detección en
los dos sentidos; sin marca sigue mandando la red por nombre,
declarada en la propia foto, y un nombre raro sin marcar es un
riesgo residual declarado, no escondido.

Compartir es archivo local congelado: nadie se conecta al programa
ni a un enlace servidor. El detalle visible también sale en CSV y
Excel con su declaración dentro del propio archivo (recorte,
procedencia, fecha, personales y total frente a límite), usando los
escritores de tablas de la pestaña Salida.
"""

import re
import unicodedata
from copy import deepcopy
from typing import Any

from etlmaster.dominio.tipos import TIPOS, Columna, Tabla, convertir, encaja
from etlmaster.salida.exportacion_tablas import escribir_csv, escribir_xlsx

# Nombres conocidos declarados: se casa por partes del nombre
# normalizado (sin acentos ni mayúsculas), así ``cliente_email`` y
# ``email_cliente`` caen igual. Es dato declarado, no constante
# escondida: la foto lista las columnas ocultadas y este criterio.
NOMBRES_PERSONALES_CONOCIDOS = (
    "dni", "nie", "pasaporte", "documento_identidad",
    "correo", "email", "e_mail", "mail",
    "telefono", "movil", "celular", "whatsapp",
    "iban", "tarjeta", "cuenta_bancaria",
    "nombre", "apellidos", "apellido",
    "direccion", "domicilio", "calle",
    "nacimiento", "fecha_nacimiento",
    "seguridad_social", "nuss",
)

# Partes que por sí solas no hacen personal a una columna cuando van
# acompañadas de otra cosa de negocio: «nombre_producto» es el
# producto, no una persona. «nombre»/«apellidos» cuentan a secas,
# con dueño persona (cliente_nombre, nombre_cliente…) o con solo
# conectores y calificadores de persona: la cabecera natural
# «Nombre y Apellidos» o «nombre completo» es exactamente el caso
#  y no debe escaparse, mientras que
# «nombre_completo_producto» o «nombre de la empresa» no caen
# porque alguna parte es de negocio.
_DUENOS_PERSONA = (
    "cliente", "persona", "empleado", "trabajador", "usuario",
    "contacto", "titular", "paciente", "alumno", "socio",
    "proveedor_contacto", "responsable",
)
_NOMBRES_DE_PERSONA = ("nombre", "nombres", "apellidos", "apellido")
_ACOMPANANTES_NOMBRE_PERSONA = frozenset({
    "y", "e", "de", "del", "la", "el", "los", "las",
    "completo", "completa", "completos", "completas",
    "entero", "entera", "primer", "primero", "primera",
    "segundo", "segunda", "propio", "propia", "pila",
})

TEXTO_PERSONAL_OCULTO = "••• (dato personal oculto)"

_PATRON_URL = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
# Rutas del equipo en textos libres (procedencia manual, títulos):
# la foto es documento para entregar, no lleva dónde vive el dato.
_PATRON_RUTA = re.compile(
    r"(?:[A-Za-z]:\\[^\s\"']+|/(?:home|Users|tmp|var|etc|opt)/[^\s\"']+)")


def _normalizar(nombre: Any) -> str:
    texto = unicodedata.normalize("NFKD", str(nombre or ""))
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "_", texto.casefold()).strip("_")


def es_columna_personal(nombre: Any) -> bool:
    """¿El nombre casa con los personales conocidos declarados?

    Casa por partes: ``cliente_email``, ``email_cliente`` y
    ``telefono_movil`` caen; ``nombre_producto`` no (es negocio) y
    ``cliente_nombre`` sí. La cabecera natural «Nombre y
    Apellidos» y «nombre completo» también caen.
    ``importe`` o ``canal`` nunca.
    """
    normalizado = _normalizar(nombre)
    if not normalizado:
        return False
    partes = normalizado.split("_")
    for conocido in NOMBRES_PERSONALES_CONOCIDOS:
        if conocido in _NOMBRES_DE_PERSONA:
            continue
        if "_" in conocido:
            if conocido in normalizado:
                return True
        elif conocido in partes:
            return True
    if any(parte in _NOMBRES_DE_PERSONA for parte in partes):
        if len(partes) == 1:
            return True
        if all(parte in _NOMBRES_DE_PERSONA
               or parte in _ACOMPANANTES_NOMBRE_PERSONA
               for parte in partes):
            return True
        if any(dueno in normalizado for dueno in _DUENOS_PERSONA):
            return True
    return False


def columnas_personales(nombres: Any) -> list[str]:
    """Columnas personales de una lista de nombres, en su orden."""
    vistas: list[str] = []
    for nombre in nombres or []:
        if isinstance(nombre, str) and es_columna_personal(nombre) \
                and nombre not in vistas:
            vistas.append(nombre)
    return vistas


# Marca persistente de personales: estado y origen
# cerrados, límite declarado por proyecto. La marca es del proyecto
# y del nombre de columna normalizado con la MISMA función que la
# detección (_normalizar): acentos, mayúsculas y separadores casan
# igual en los dos caminos, nunca dos normalizaciones distintas.
ESTADOS_MARCA_PERSONAL = ("personal", "se_puede_ensenar")
ORIGENES_MARCA_PERSONAL = ("propuesta_confirmada", "puesta_a_mano")
LIMITE_MARCAS_PERSONALES_PROYECTO = 200
VERSION_ESQUEMA_MARCA_PERSONAL = 1


def normalizar_nombre_columna(nombre: Any) -> str:
    """Nombre de columna normalizado: sin acentos ni caja, ``_``.

    Es la clave de la marca persistente y la misma que usa
    la detección por nombres conocidos: «Teléfono contacto»,
    ``telefono_contacto`` y ``TELEFONO-CONTACTO`` son la misma
    columna a efectos de marca y de detección.
    """
    return _normalizar(nombre)


def _marca_es_valida(marca: Any) -> bool:
    """¿La marca guardada se entiende entera ?

    Estado u origen fuera de los cerrados, versión de esquema no
    entendida, nombre vacío o normalizado que no casa con el
    nombre visible: corrupta. Quien resuelve la trata como
    personal (fallo hacia ocultar) y la declara, nunca la ignora
    destapando en silencio.
    """
    if not isinstance(marca, dict) or marca.get("corrupta"):
        return False
    nombre = marca.get("nombre")
    if not isinstance(nombre, str) or not nombre.strip():
        return False
    normalizado = marca.get("nombre_normalizado")
    if normalizado != _normalizar(nombre) or not normalizado:
        return False
    if marca.get("estado") not in ESTADOS_MARCA_PERSONAL:
        return False
    if marca.get("origen") not in ORIGENES_MARCA_PERSONAL:
        return False
    version = marca.get("version_esquema", VERSION_ESQUEMA_MARCA_PERSONAL)
    if version != VERSION_ESQUEMA_MARCA_PERSONAL:
        return False
    # El servicio entrega la fecha ya en texto ISO o None si la
    # guardada no se entendía; otra forma no se entiende.
    fecha = marca.get("fecha")
    return fecha is None or isinstance(fecha, str)


marca_personal_valida = _marca_es_valida


def resolver_personales(
    nombres: Any, marcas: Any,
) -> list[dict]:
    """Quién manda por columna: marca confirmada o detección.

    Una decisión por nombre normalizado distinto, en el orden en
    que las columnas llegan, con el primer nombre visible visto y
    todas sus variantes visibles en ``variantes`` (cada
    variante se nombra en la declaración). Sin marca manda la
    detección; con marca válida manda la
    marca en los dos sentidos (personal tapa el nombre raro,
    se-puede-enseñar destapa el falso positivo); marca corrupta
    o gemelas contradictorias tapan y se declaran.
    """
    por_normalizado: dict[str, list[dict]] = {}
    for marca in marcas or []:
        if not isinstance(marca, dict):
            continue
        clave = marca.get("nombre_normalizado")
        if not isinstance(clave, str) or not clave:
            clave = _normalizar(marca.get("nombre"))
        if clave:
            por_normalizado.setdefault(clave, []).append(marca)
    decisiones: list[dict] = []
    por_normalizado_decision: dict[str, dict] = {}
    for nombre in nombres or []:
        if not isinstance(nombre, str) or not nombre.strip():
            continue
        normalizado = _normalizar(nombre)
        if not normalizado:
            continue
        anterior = por_normalizado_decision.get(normalizado)
        if anterior is not None:
            # Variante del mismo nombre normalizado (
            # ): se tapa o se enseña igual que la
            # primera, pero se nombra también en la declaración;
            # una columna tapada sin nombrar no es declaración fiel.
            if nombre not in anterior["variantes"]:
                anterior["variantes"].append(nombre)
            continue
        detectada = es_columna_personal(nombre)
        candidatas = por_normalizado.get(normalizado) or []
        decision = {
            "columna": nombre,
            "variantes": [nombre],
            "nombre_normalizado": normalizado,
            "detectada": detectada,
            "personal": detectada,
            "mando": "deteccion",
            "estado_marca": None,
            "origen": None,
            "fecha": None,
            "aviso": None,
            "renombrada_desde": None,
        }
        if len(candidatas) == 1 and _marca_es_valida(candidatas[0]):
            marca = candidatas[0]
            decision.update({
                "personal": marca["estado"] == "personal",
                "mando": "marca",
                "estado_marca": marca["estado"],
                "origen": marca["origen"],
                "fecha": marca.get("fecha"),
                "renombrada_desde": marca.get("renombrada_desde"),
            })
        elif candidatas:
            decision.update({
                "personal": True,
                "mando": "marca_corrupta",
                "renombrada_desde": candidatas[0].get(
                    "renombrada_desde"),
                "aviso": (
                    f"La marca guardada de «{nombre}» no se "
                    "entiende: la columna se trata como personal "
                    "y se oculta al exportar y compartir hasta "
                    "que la revises."),
            })
        decisiones.append(decision)
        por_normalizado_decision[normalizado] = decision
    return decisiones


def marcas_sin_columna(nombres: Any, marcas: Any) -> list[dict]:
    """Marcas cuya columna no está entre ``nombres``.

    Renombrar en el lienzo o marcar algo que ya no está no
    destapa en silencio: la marca queda declarada sin columna y
    sin efecto sobre ninguna otra; la detección sigue tapando
    los nombres conocidos que sí están.
    si la marca sigue al renombre (hay una seguida con
    ``renombrada_desde``), la original no es «sin columna» — está
    mandando por la seguida y el detalle lo declara — y no se
    lista con un «no tapa ni destapa» contradictorio; si el
    destino del renombre tampoco está aquí, se declara la
    seguida con su aviso fiel. Foto y listado pasan las marcas
    efectivas (reales + seguidas) y dicen la misma verdad.
    """
    presentes = {
        _normalizar(nombre) for nombre in nombres or []
        if isinstance(nombre, str) and _normalizar(nombre)}
    lista = [marca for marca in marcas or []
             if isinstance(marca, dict)]
    seguidas_desde = {
        _normalizar(marca.get("renombrada_desde"))
        for marca in lista if marca.get("renombrada_desde")}
    sueltas: list[dict] = []
    vistas: set[str] = set()
    for marca in lista:
        clave = marca.get("nombre_normalizado")
        if not isinstance(clave, str) or not clave:
            clave = _normalizar(marca.get("nombre"))
        if not clave or clave in presentes or clave in vistas:
            continue
        if clave in seguidas_desde:
            # La seguida manda en su destino (presente: lo declara
            # el detalle; ausente: se declara ella misma abajo).
            continue
        vistas.add(clave)
        renombrada_desde = marca.get("renombrada_desde")
        if renombrada_desde:
            aviso = (
                "Hay una marca de personal que sigue al renombre "
                f"desde «{renombrada_desde}» hasta "
                f"«{marca.get('nombre')}», pero ese destino no "
                "está entre las columnas de aquí: no tapa ni "
                "destapa ninguna otra columna; si la columna "
                "vuelve con ese nombre, la marca volverá a "
                "mandar.")
        else:
            aviso = (
                "Hay una marca de personal sin columna en "
                f"este panel («{marca.get('nombre')}»): no "
                "tapa ni destapa ninguna otra columna; si la "
                "columna se renombró, confirma la marca con "
                "el nombre nuevo.")
        sueltas.append({
            "columna": marca.get("nombre"),
            "nombre_normalizado": clave,
            "estado_marca": marca.get("estado"),
            "origen": marca.get("origen"),
            "fecha": marca.get("fecha"),
            "corrupta": not _marca_es_valida(marca),
            "renombrada_desde": renombrada_desde,
            "aviso": aviso,
        })
    return sueltas

def sin_enlaces_ni_rutas(valor: Any) -> Any:
    """Quita URLs y rutas del equipo de cualquier texto de la foto.

    La foto no contiene enlaces del programa ni referencias que
    exijan conectarse ni rutas del equipo
si un texto libre los trae, se sustituyen por su
    declaración en llano, nunca viajan tal cual.
    """
    if isinstance(valor, dict):
        return {clave: sin_enlaces_ni_rutas(item)
                for clave, item in valor.items()}
    if isinstance(valor, list | tuple):
        return [sin_enlaces_ni_rutas(item) for item in valor]
    if isinstance(valor, str):
        texto = _PATRON_URL.sub(
            "[enlace omitido: la foto es un archivo local]", valor)
        return _PATRON_RUTA.sub("[ruta del equipo omitida]", texto)
    return valor


def sin_rutas(valor: Any) -> Any:
    """Quita solo las rutas del equipo; la URL queda como texto.

    Para el contenido que la persona veía: un valor de los datos con forma de
    URL es dato inerte y viaja como texto escapado en cada
    formato, nunca como enlace; perderlo sustituyéndolo por
    «[enlace omitido…]» rompía la vista exacta. Dónde vive el
    dato en el equipo sí se sigue omitiendo, también aquí.
    """
    if isinstance(valor, dict):
        return {clave: sin_rutas(item)
                for clave, item in valor.items()}
    if isinstance(valor, list | tuple):
        return [sin_rutas(item) for item in valor]
    if isinstance(valor, str):
        return _PATRON_RUTA.sub("[ruta del equipo omitida]", valor)
    return valor


# Contenido de la foto que la persona veía: ahí una URL es dato
# inerte. Todo lo demás —proyecto, panel, alcance,
# salidas/procedencia/fuentes, avisos, personales, límites y la
# procedencia/declaración de cada pieza— sigue sin URLs ni rutas,
# como el registro y la declaración de datos.
_CONTENIDO_FOTO = frozenset({
    ("piezas", "titulo"), ("piezas", "datos"),
    ("piezas", "cifra"), ("piezas", "aviso_en_su_hueco"),
    ("detalle", "titulo"), ("detalle", "columnas"),
    ("detalle", "filas"),
    ("contexto", "que_se_mira"), ("contexto", "periodo"),
    ("contexto", "recorte_declarado"),
    ("contexto", "interaccion"),
    ("comparacion_foto", "recorte_foto"),
    ("comparacion_foto", "recorte_vivo"),
    ("comparacion_foto", "filas"),
})


def foto_sin_enlaces_ni_rutas(foto: dict) -> dict:
    """Foto cerrada: contenido inerte, resto sin enlaces ni rutas.

    Se aplica después de ocultar personales: un valor personal
    dentro de una URL del contenido ya va tapado con la marca
    antes de conservar el resto como texto. Las claves de dict
    del contenido (nombres de columna en filas) también son
    dato y solo pierden rutas; fuera del contenido, claves y
    valores pierden URLs y rutas como hasta ahora.
    """
    def _cerrar(item: Any, ruta: tuple = ()) -> Any:
        # Ruta sin índices: («piezas», 0, «datos») casa con
        # («piezas», «datos») y todo lo que cuelga de ahí es
        # contenido.
        sin_indices = tuple(
            parte for parte in ruta if not isinstance(parte, int))
        if any(sin_indices[:2] == contenido
               for contenido in _CONTENIDO_FOTO):
            return sin_rutas(item)
        if isinstance(item, dict):
            return {
                (sin_enlaces_ni_rutas(clave)
                 if isinstance(clave, str) else clave):
                _cerrar(dato, ruta + (clave,))
                for clave, dato in item.items()
            }
        if isinstance(item, list | tuple):
            return [_cerrar(dato, ruta + (indice,))
                    for indice, dato in enumerate(item)]
        return sin_enlaces_ni_rutas(item)

    return _cerrar(foto)


def columnas_ocultas_en_pieza(pieza: dict, ocultadas: Any) -> list[str]:
    """Personales ocultas que una pieza agrupa o muestra.

    La referencia puede venir en la receta de arranque
    (``columna``/``medida``) o en los datos de la pieza enviada o
    calculada (``columna_valor``, ``columna_etiqueta``,
    ``columna_destino``, ``columna_x``/``columna_y``…), en las
    columnas de su tabla exacta o como clave de fila. Casa por
    nombre normalizado, como la detección y la marca. Devuelve los
    nombres tal como van declarados en ``ocultadas``.
    """
    normas = {_normalizar(nombre): nombre
              for nombre in ocultadas or []
              if isinstance(nombre, str) and nombre.strip()}
    if not normas or not isinstance(pieza, dict):
        return []
    encontradas: list[str] = []

    def _anota(nombre: Any) -> None:
        if isinstance(nombre, str):
            declarada = normas.get(_normalizar(nombre))
            if declarada and declarada not in encontradas:
                encontradas.append(declarada)

    def _recorre(item: Any) -> None:
        if isinstance(item, dict):
            for clave, dato in item.items():
                if isinstance(clave, str):
                    # Clave de fila que es la columna oculta.
                    _anota(clave)
                    if (clave in ("columna", "medida", "medida_llana")
                            or clave.startswith(("columna_", "campo_"))) \
                            and isinstance(dato, str):
                        _anota(dato)
                    if clave in ("columnas", "columnas_vacias") \
                            and isinstance(dato, list):
                        for columna in dato:
                            _anota(columna.get("nombre")
                                   if isinstance(columna, dict)
                                   else columna)
                _recorre(dato)
        elif isinstance(item, list | tuple):
            for dato in item:
                _recorre(dato)

    datos = pieza.get("datos") or {}
    if isinstance(datos, dict) and datos.get("personal_oculto"):
        for nombre in datos.get("columnas_personales_ocultas") or []:
            _anota(nombre)
    _recorre(pieza.get("receta") or {})
    _recorre(datos)
    return encontradas


def _declaracion_sin_valores(columnas: list[str]) -> str:
    nombres = ", ".join(f"«{columna}»" for columna in columnas)
    if len(columnas) == 1:
        return (
            f"Esta pieza agrupa o muestra la columna personal "
            f"oculta {nombres}, así que en este documento va sin "
            "imagen ni cifras: sus valores no viajan. Si quieres "
            "que salga, incluye los personales expresamente al "
            "exportar.")
    return (
        f"Esta pieza agrupa o muestra las columnas personales "
        f"ocultas {nombres}, así que en este documento va sin "
        "imagen ni cifras: sus valores no viajan. Si quieres "
        "que salga, incluye los personales expresamente al "
        "exportar.")


def _sin_columna_oculta(tabla: dict, normas: set[str]) -> None:
    """Quita la columna oculta de una tabla (descriptor y filas)."""
    for clave in ("columnas", "columnas_vacias"):
        columnas = tabla.get(clave)
        if isinstance(columnas, list):
            tabla[clave] = [
                columna for columna in columnas
                if _normalizar(columna.get("nombre")
                               if isinstance(columna, dict)
                               else columna) not in normas]
    for clave in ("filas", "filas_datos"):
        filas = tabla.get(clave)
        if isinstance(filas, list):
            tabla[clave] = [
                {nombre: valor for nombre, valor in fila.items()
                 if _normalizar(nombre) not in normas}
                if isinstance(fila, dict) else fila
                for fila in filas]


def foto_sin_valores_personales_ocultos(foto: dict) -> dict:
    """Foto sin valores de personales ocultas en ninguna pieza.

    La red de textos tapa claves y valores sembrados, pero los
    pares numéricos de una pieza que agrupa o muestra la columna
    oculta (gráfico, indicador, banda por grupos, flujo, serie)
    no son clave ni texto: sin esto viajaban en la imagen, la
    leyenda exacta y el anexo pese a declararse que no viajan.
    Esa pieza entra con la declaración veraz sin valores en su
    hueco. La tabla conserva el resto de columnas y pierde solo
    la personal; la suma del detalle no viaja si su medida es la
    oculta; la comparación histórica no enseña la cifra de una
    pieza así. Con inclusión expresa no hay ocultadas y la foto
    sale tal cual. Idempotente y sin mutar la foto recibida.
    """
    ocultadas = [nombre for nombre in
                 (foto.get("personales") or {}).get("ocultadas") or []
                 if isinstance(nombre, str) and nombre.strip()]
    if not ocultadas:
        return foto
    normas = {_normalizar(nombre) for nombre in ocultadas}
    copia = deepcopy(foto)
    suprimidas: dict[str, str] = {}
    for pieza in copia.get("piezas") or []:
        if not isinstance(pieza, dict):
            continue
        columnas = columnas_ocultas_en_pieza(pieza, ocultadas)
        if not columnas:
            continue
        datos = pieza.get("datos") or {}
        es_tabla = pieza.get("tipo") == "tabla" or (
            isinstance(datos, dict)
            and datos.get("filas") is not None
            and datos.get("columnas")
            and not datos.get("puntos") and not datos.get("pares")
            and not datos.get("bandas")
            and datos.get("valor") is None)
        if es_tabla:
            if isinstance(datos, dict):
                _sin_columna_oculta(datos, normas)
                tabla_exacta = datos.get("tabla_exacta")
                if isinstance(tabla_exacta, dict):
                    _sin_columna_oculta(tabla_exacta, normas)
                # El resumen puede llevar la cifra de la oculta
                # ya formateada, que la red de textos no casa.
                datos.pop("resumen", None)
            continue
        declaracion = _declaracion_sin_valores(columnas)
        pieza["datos"] = {
            "aviso": True,
            "personal_oculto": True,
            "columnas_personales_ocultas": columnas,
            "texto": declaracion,
        }
        pieza["cifra"] = None
        pieza["aviso_en_su_hueco"] = declaracion
        pieza["declaracion"] = None
        if pieza.get("id"):
            suprimidas[pieza["id"]] = declaracion
    detalle = copia.get("detalle")
    if isinstance(detalle, dict):
        _sin_columna_oculta(detalle, normas)
        if _normalizar(detalle.get("medida")) in normas \
                or _normalizar(detalle.get("medida_llana")) in normas:
            detalle["suma_medida"] = None
    comparacion = copia.get("comparacion_foto")
    if isinstance(comparacion, dict):
        for fila in comparacion.get("filas") or []:
            if not isinstance(fila, dict) \
                    or fila.get("pieza_id") not in suprimidas:
                continue
            for lado in ("hoy", "foto"):
                if isinstance(fila.get(lado), dict):
                    fila[lado]["cifra"] = None
            fila["diferencia"] = None
            fila["declaracion"] = suprimidas[fila["pieza_id"]]
    return copia


def _banda_lectura(pieza: dict) -> int:
    """Banda de lectura: alertas, cifras, gráficos, resto.

    Misma clasificación que la pantalla (bandaPieza): el tipo
    manda y el rol de la receta cubre la pieza enviada cuyo tipo
    no dice su oficio.
    """
    rol = pieza.get("rol") or (pieza.get("receta") or {}).get("rol")
    tipo = pieza.get("tipo")
    if tipo == "alerta":
        return 0
    if tipo == "indicador" or rol == "cifra":
        return 1
    if tipo in ("grafico", "flujo") or rol in ("reparto", "serie"):
        return 2
    datos = pieza.get("datos") or {}
    if tipo not in ("tabla", "texto") and datos.get("puntos") is not None:
        return 2
    return 3


def banda_cifras_grupo(pieza: dict) -> tuple[str, list] | None:
    """Banda de cifras por grupos de una pieza cifra enviada.

    La pieza cifra por grupos no trae valor único: trae pares
    (etiqueta, valor) tal cual salieron del resultado enviado.
    En pantalla es una banda de tarjetas con la etiqueta arriba
    y la cifra grande debajo (bandaCifras); lo exportado lleva
    esa misma banda, sin inventar cifra única ni total. Devuelve
    (contexto, [(etiqueta, valor, formato), ...]) o ``None`` si
    la pieza no es una cifra por grupos.
    """
    datos = pieza.get("datos") or {}
    if datos.get("valor") is not None:
        return None
    pares = []
    for par in datos.get("pares") or []:
        if isinstance(par, dict) and par.get("valor") is not None:
            pares.append((str(par.get("etiqueta") or "Sin valor"),
                          par["valor"]))
    if not pares:
        for punto in datos.get("puntos") or []:
            if isinstance(punto, dict) and punto.get("y") is not None:
                pares.append((str(punto.get("x") or "Sin valor"),
                              punto["y"]))
    if not pares:
        return None
    formato = datos.get("formato") or (
        datos.get("extras") or {}).get("formato_y") or "numero"
    medida = str(datos.get("columna_valor") or "").replace(
        "_", " ").strip()
    grupo = str(datos.get("columna_etiqueta") or "").replace(
        "_", " ").strip()
    contexto = ""
    if medida:
        contexto = medida[0].upper() + medida[1:]
        if grupo:
            contexto += " por " + grupo
        contexto += "."
    return contexto, [
        (etiqueta, valor, formato) for etiqueta, valor in pares]


def piezas_una_pasada(piezas: list) -> list:
    """Piezas «De una pasada», como en pantalla.

    Banda de cifras primero, gráficos enteros debajo en rejilla
    ordenada (uno solo a todo ancho; varios, dos por fila y el
    último impar a todo ancho) y el resto después, conservando
    dentro de cada banda el orden de lectura guardado (y, x).
    Solo recoloca la vista del archivo: devuelve copias con la
    posición de lectura y no toca lo guardado ni recalcula nada.
    Sin cifras o sin gráficos no hay banda que ordenar y se
    respeta lo guardado tal cual, igual que en pantalla.
    """
    lista = [pieza for pieza in piezas or []
             if isinstance(pieza, dict)]
    bandas = [_banda_lectura(pieza) for pieza in lista]
    if 1 not in bandas or 2 not in bandas:
        return lista
    cifras = bandas.count(1)
    graficos = bandas.count(2)

    def lectura(par):
        indice, pieza = par
        posicion = pieza.get("posicion") or {}
        try:
            y = int(posicion.get("y") or 0)
            x = int(posicion.get("x") or 0)
        except (TypeError, ValueError):
            y = x = 0
        return (bandas[indice], y, x, indice)

    ordenadas = sorted(enumerate(lista), key=lectura)
    vista = []
    x = y = alto_fila = indice_grafico = 0
    banda_anterior = None
    for indice, pieza in ordenadas:
        banda = bandas[indice]
        # Cada banda abre fila nueva: ningún gráfico comparte
        # fila con las cifras ni el resto con los gráficos,
        # aunque la última cifra deje media fila libre.
        if banda != banda_anterior and x:
            y += alto_fila
            x = alto_fila = 0
        banda_anterior = banda
        posicion = pieza.get("posicion") or {}
        try:
            ancho_guardado = int(posicion.get("ancho") or 4)
            alto = int(posicion.get("alto") or 4)
        except (TypeError, ValueError):
            ancho_guardado, alto = 4, 4
        ancho_guardado = min(max(ancho_guardado, 2), 12)
        alto = min(max(alto, 1), 24)
        if banda == 0:
            ancho = 12
        elif banda == 1:
            # La cifra por grupos es una banda interna de
            # tarjetas a todo ancho, como nace en pantalla:
            # estrecharla a media fila degradaba la banda y
            # dejaba al primer gráfico compartir su fila.
            ancho = 12 if cifras == 1 or banda_cifras_grupo(pieza) \
                else min(ancho_guardado, 6)
        elif banda == 2:
            indice_grafico += 1
            ancho = 12 if graficos == 1 or (
                indice_grafico == graficos and graficos % 2 == 1
            ) else 6
        elif pieza.get("tipo") in ("tabla", "texto"):
            ancho = 12
            alto = max(alto, 4)
        else:
            ancho = ancho_guardado
        if x + ancho > 12:
            y += alto_fila
            x = alto_fila = 0
        vista.append({**pieza, "posicion": {
            "x": x, "y": y, "ancho": ancho, "alto": alto}})
        x += ancho
        alto_fila = max(alto_fila, alto)
        if x >= 12:
            y += alto_fila
            x = alto_fila = 0
    return vista


def _normalizar_con_mapa(texto: str) -> tuple[str, list[int]]:
    """Texto sin caja ni acentos y mapa a posiciones del original.

    Cada carácter normalizado recuerda de qué posición del texto
    original salió, para tapar el tramo original exacto aunque la
    variante cambie caja o acentos («MARIA GARCIA» y «maria garcía» son el mismo valor personal
    que «María García» y no deben escaparse en título o texto).
    """
    caracteres: list[str] = []
    mapa: list[int] = []
    for indice, caracter in enumerate(texto):
        for pieza in unicodedata.normalize(
                "NFKD", caracter.casefold()):
            if unicodedata.combining(pieza):
                continue
            caracteres.append(pieza)
            mapa.append(indice)
    return "".join(caracteres), mapa


def _tapar_variantes(
    texto: str, agujas_norm: list[str],
    patrones: tuple[re.Pattern, ...] = (),
    patrones_libres: tuple[re.Pattern, ...] = (),
    exentos: frozenset[str] = frozenset(),
    libre_entero: bool = False,
) -> str:
    """Sustituye por la marca todo tramo que case sin caja/acentos.

    Una sola pasada sobre el original: los tramos de todas las
    agujas se recogen, se quedan los más largos sin solapar y se
    sustituyen; la marca puesta nunca se vuelve a buscar. Los
    patrones de identificador (teléfono/DNI con separadores)
    aportan sus tramos a la misma pasada. Los patrones libres

    Tapan lo incrustado en texto libre; una celda cuyo valor
    entero es el teléfono no se tapa por forma — es el dato de
    su propia columna — salvo en texto suelto (``libre_entero``:
    título, nombre de archivo, registro), y un valor declarado
    enseñable (``exentos``, compacto sin separadores) no se tapa
    por forma ni incrustado.
    """
    # Sin agujas ni patrones sembrados, la
    # red libre solo puede casar teléfono (dígitos) o correo
    # («@»); un texto sin ninguno sale tal cual sin normalizar,
    # y la normalización con mapa solo hace falta para agujas.
    if not agujas_norm and not patrones and patrones_libres \
            and "@" not in texto \
            and not any(caracter.isdigit() for caracter in texto):
        return texto
    tramos: list[tuple[int, int]] = []
    if patrones and len(texto) >= 8 \
            and any(caracter.isdigit() for caracter in texto):
        for patron in patrones:
            for coincidencia in patron.finditer(texto):
                tramos.append(coincidencia.span())
    if patrones_libres and len(texto) >= 8:
        recortado = texto.strip()
        for patron in patrones_libres:
            for coincidencia in patron.finditer(texto):
                hallado = coincidencia.group(0)
                if not libre_entero and hallado == recortado:
                    continue
                compacto = re.sub(
                    r"[^0-9a-z@.]", "",
                    _normalizar_con_mapa(hallado)[0])
                nacional = compacto
                if re.fullmatch(r"(?:0034|34)[6789]\d{8}",
                                compacto):
                    nacional = compacto[-9:]
                if compacto in exentos or nacional in exentos:
                    continue
                tramos.append(coincidencia.span())
    if agujas_norm:
        normalizado, mapa = _normalizar_con_mapa(texto)
    for aguja in agujas_norm:
        inicio = normalizado.find(aguja)
        while inicio != -1:
            fin_norm = inicio + len(aguja)
            fin = mapa[fin_norm - 1] + 1
            # Acentos combinantes tras el último carácter también
            # son parte del tramo tapado, no quedan sueltos.
            while fin < len(texto) \
                    and unicodedata.combining(texto[fin]):
                fin += 1
            tramos.append((mapa[inicio], fin))
            inicio = normalizado.find(aguja, fin_norm)
    if not tramos:
        return texto
    tramos.sort(key=lambda tramo: (tramo[0], -(tramo[1] - tramo[0])))
    elegidos: list[tuple[int, int]] = []
    for tramo in tramos:
        if elegidos and tramo[0] < elegidos[-1][1]:
            continue
        elegidos.append(tramo)
    partes: list[str] = []
    cursor = 0
    for inicio, fin in elegidos:
        partes.append(texto[cursor:inicio])
        partes.append(TEXTO_PERSONAL_OCULTO)
        cursor = fin
    partes.append(texto[cursor:])
    return "".join(partes)


# Separadores con los que un identificador se escribe en texto
# libre: «612 345 678», «612-345-678», «612.345.678»,
# «12.345.678-Z». Es el mismo valor personal que el compacto
# sembrado y no debe escaparse.
_SEPARADORES_IDENTIFICADOR = r"[\s.\-/()]*"
_TELEFONO_ES = re.compile(r"[6789]\d{8}")

# Red genérica de texto libre (matriz,
# ): un teléfono español o un correo incrustado en
# una nota se tapa siempre al exportar/compartir sin inclusión,
# aunque la columna del texto no esté marcada ni el valor salga
# de una columna personal sembrada. Solo forma inequívoca:
# teléfono compacto o 3-3-3 con separador, prefijo +34/0034
# opcional, bordes no alfanuméricos para no tapar parte de un
# código más largo; correo con arroba y dominio con punto.
_PATRONES_TEXTO_LIBRE = (
    re.compile(
        r"(?<![0-9A-Za-z])(?:(?:\+34|0034)[\s.\-]?)?"
        r"[6789](?:\d{8}|\d{2}[\s.\-]\d{3}[\s.\-]\d{3})"
        r"(?![0-9A-Za-z])"),
    re.compile(
        r"(?<![\w.+\-])[\w.+\-]+@[\w\-]+(?:\.[\w\-]+)+"
        r"(?![\w\-])"),
)


def _patrones_identificador(
    valores: set[str],
) -> tuple[tuple[re.Pattern, ...], set[str]]:
    """Patrones con separadores para valores tipo identificador.

    Solo valores con forma de identificador (teléfono, DNI/NIE,
    IBAN, tarjeta, pasaporte: compacto alfanumérico de 8 o más
    con dígitos de sobra) se buscan con separadores opcionales
    entre caracteres, y también al revés si el sembrado ya los
    trae. El teléfono español de 9 cifras admite prefijo
    +34/0034/34 delante. Los bordes exigen que no sea parte de
    una cifra o código más largo: un número distinto o el mismo
    dentro de otro más largo no se tapa. Devuelve los patrones
    y qué valores quedan cubiertos por ellos (esos no se buscan
    además como subtexto exacto, que taparía media cifra ajena).
    Nombres y correos no entran aquí: se buscan como siempre.
    """
    patrones: list[re.Pattern] = []
    cubiertos: set[str] = set()
    nucleos: set[str] = set()
    for valor in valores:
        nucleo = re.sub(
            r"[\s.\-/()+]", "", _normalizar_con_mapa(valor)[0])
        if len(nucleo) < 8 or not nucleo.isalnum() \
                or sum(c.isdigit() for c in nucleo) < 6:
            continue
        cubiertos.add(valor)
        # Sembrado con prefijo de país: el nacional también tapa.
        nacional = nucleo
        if re.fullmatch(r"(?:0034|34)[6789]\d{8}", nucleo):
            nacional = nucleo[-9:]
        nucleos.add(nacional)
    for nucleo in sorted(nucleos, key=len, reverse=True):
        cuerpo = _SEPARADORES_IDENTIFICADOR.join(
            re.escape(caracter) for caracter in nucleo)
        if _TELEFONO_ES.fullmatch(nucleo):
            cuerpo = (r"(?:(?:\+|00)?34"
                      + _SEPARADORES_IDENTIFICADOR + r")?" + cuerpo)
        patrones.append(re.compile(
            r"(?<![0-9A-Za-z])" + cuerpo + r"(?![0-9A-Za-z])",
            re.IGNORECASE))
    return tuple(patrones), cubiertos


def _es_nombre_estructural(ruta: tuple) -> bool:
    """¿La clave «nombre» en esta ruta es esquema de la foto?

    ``proyecto.nombre`` y ``panel.nombre`` en raíz, el ``nombre``
    de cada descriptor de ``columnas``/``columnas_vacias`` y el de
    cada alimentadora de ``fuentes`` son estructura del documento,
    no dato de una fila: una columna personal llamada exactamente
    «Nombre» no debe desnudar la foto perdiéndolos. Su valor sí se tapa si coincide con un valor
    personal sembrado, como cualquier texto de la foto.
    """
    if ruta in (("proyecto",), ("panel",)):
        return True
    return len(ruta) >= 2 and isinstance(ruta[-1], int) \
        and ruta[-2] in ("columnas", "columnas_vacias", "fuentes")


def ocultar_valores_personales(
    valor: Any, columnas: list[str], valores: set[str],
    red_libre: bool = False,
    valores_ensenables: Any = (),
    libre_entero: bool = False,
) -> Any:
    """Oculta personales en la foto entera, no solo en el detalle.

    Una clave de dato que es columna personal desaparece (su
      nombre se declara en la lista de ocultadas, sus valores no
      viajan); casa sin caja ni acentos, como los valores. La
      clave «nombre» estructural del esquema (proyecto, panel,
      descriptores de columnas, fuentes) no es dato y se queda,
      aunque una columna personal se llame «Nombre».
    Un texto que contiene un valor personal sembrado (etiqueta de
      gráfico, recorte declarado, título) lo sustituye por la marca
      de oculto: la cifra agregada queda, la persona no. La
      búsqueda es insensible a caja y acentos: la variante de un
      título tecleado a mano no se escapa. Un
      identificador (teléfono, DNI…) escrito con separadores
      («612 345 678», «12.345.678-Z») es el mismo valor y se tapa
      igual.
    Valores de menos de 3 caracteres no se buscan como subtexto
    (taparían media foto); su columna igualmente desaparece.
    Con ``red_libre`` además se tapa por forma el
    teléfono/correo incrustado en texto libre aunque no haya
    columnas personales ni valor sembrado; los valores de
    columnas marcadas enseñables (``valores_ensenables``) quedan
    exentos de esa red, y si un valor es a la vez personal
    sembrado manda lo personal.
    """
    if not columnas and not red_libre:
        return valor
    columnas_norm = {_normalizar(columna) for columna in columnas}
    patrones, cubiertos = _patrones_identificador(valores)
    agujas_norm = sorted(
        {normalizada for v in valores - cubiertos if len(v) >= 3
         for normalizada in (_normalizar_con_mapa(v)[0],)
         if len(normalizada) >= 3},
        key=len, reverse=True)
    patrones_libres = _PATRONES_TEXTO_LIBRE if red_libre else ()
    exentos: set[str] = set()
    if red_libre:
        personales_compactos = {
            re.sub(r"[^0-9a-z@.]", "",
                   _normalizar_con_mapa(str(v))[0])
            for v in valores}
        for valor_ensenado in valores_ensenables or ():
            if valor_ensenado is None:
                continue
            compacto = re.sub(
                r"[^0-9a-z@.]", "",
                _normalizar_con_mapa(str(valor_ensenado).strip())[0])
            if not compacto or compacto in personales_compactos:
                continue
            exentos.add(compacto)
            if re.fullmatch(r"(?:0034|34)[6789]\d{8}", compacto):
                exentos.add(compacto[-9:])

    # Con 100.000 filas las claves y los
    # textos se repiten miles de veces; norma de clave y tapado
    # se memoizan por valor distinto dentro de esta llamada.
    # Misma salida: la función de tapar es pura para estas
    # agujas/patrones/exentos fijos.
    exentos_fijos = frozenset(exentos)
    normas_clave: dict[str, str] = {}
    tapados: dict[str, str] = {}

    def _tapar(texto: str) -> str:
        resultado = tapados.get(texto)
        if resultado is None:
            resultado = _tapar_variantes(
                texto, agujas_norm, patrones, patrones_libres,
                exentos_fijos, libre_entero)
            tapados[texto] = resultado
        return resultado

    def _norma(clave: Any) -> str:
        if not isinstance(clave, str):
            return _normalizar(clave)
        norma = normas_clave.get(clave)
        if norma is None:
            norma = _normalizar(clave)
            normas_clave[clave] = norma
        return norma

    def _ocultar(item: Any, ruta: tuple = ()) -> Any:
        if isinstance(item, dict):
            salida = {}
            for clave, dato in item.items():
                if isinstance(clave, str) \
                        and _norma(clave) in columnas_norm \
                        and not (_norma(clave) == "nombre"
                                 and _es_nombre_estructural(ruta)):
                    continue
                if clave in ("columnas", "columnas_vacias") \
                        and isinstance(dato, list):
                    # La lista de columnas del detalle/tabla tampoco
                    # enseña la personal: se declara en ocultadas.
                    # Vale para descriptores y para nombres sueltos.
                    dato = [
                        columna for columna in dato
                        if not (isinstance(columna, dict)
                                and _norma(columna.get("nombre"))
                                in columnas_norm)
                        and not (isinstance(columna, str)
                                 and _norma(columna)
                                 in columnas_norm)
                    ]
                clave_salida = (
                    _tapar(clave)
                    if isinstance(clave, str)
                    and (agujas_norm or patrones
                         or patrones_libres) else clave)
                salida[clave_salida] = _ocultar(dato, ruta + (clave,))
            return salida
        if isinstance(item, list | tuple):
            return [_ocultar(dato, ruta + (indice,))
                    for indice, dato in enumerate(item)]
        if isinstance(item, str) and (agujas_norm or patrones
                                      or patrones_libres):
            return _tapar(item)
        return item

    return _ocultar(valor)


def tapar_valores_personales_en_texto(
    texto: str, columnas: list[str], valores: Any,
    red_libre: bool = False,
    valores_ensenables: Any = (),
) -> str:
    """Tapa en un texto suelto los valores personales sembrados.

    Para el título que escribe la persona al exportar: el título no pasa por la foto, así que
    sin esto
    un valor personal tecleado en él viajaba en la declaración y en
    el nombre de archivo. Primero se filtran los valores que de
    verdad pueden estar en el texto —subtexto sin caja ni acentos, o
    núcleo identificador sin separadores dentro del texto compacto,
    con la variante nacional del teléfono con prefijo— y solo con
    esos candidatos se aplica la misma red de
    ``ocultar_valores_personales``: tapar un título corto no compila
    un patrón por cada personal distinto de la salida entera.
    ``valores`` puede ser cualquier (se recorre una vez).
    Con ``red_libre`` el teléfono/correo por forma se
    tapa también sin columnas personales y aunque sea el texto
    entero: un título o un nombre de archivo no llevan valores,
    salvo los declarados enseñables.
    """
    if not texto or (not columnas and not red_libre):
        return texto
    texto_norm = _normalizar_con_mapa(texto)[0]
    texto_compacto = re.sub(r"[^0-9a-z]", "", texto_norm)
    candidatos: set[str] = set()
    for valor in valores or []:
        if valor is None:
            continue
        limpio = str(valor).strip()
        if len(limpio) < 3:
            continue
        normalizado = _normalizar_con_mapa(limpio)[0]
        if len(normalizado) >= 3 and normalizado in texto_norm:
            candidatos.add(limpio)
            continue
        nucleo = re.sub(r"[^0-9a-z]", "", normalizado)
        if len(nucleo) < 8:
            continue
        if nucleo in texto_compacto:
            candidatos.add(limpio)
        elif re.fullmatch(r"(?:0034|34)[6789]\d{8}", nucleo) \
                and nucleo[-9:] in texto_compacto:
            # Sembrado con prefijo y tecleado nacional, o al revés
            # lo cubre el núcleo dentro del compacto de arriba.
            candidatos.add(limpio)
    if not candidatos and not red_libre:
        return texto
    return ocultar_valores_personales(
        texto, columnas, candidatos, red_libre=red_libre,
        valores_ensenables=valores_ensenables, libre_entero=True)


# Datos del detalle visible en CSV y Excel.
#
# Escritores puros: visten la foto de exportación y las filas del
# detalle completo ya leídas por el mismo camino que bajar al
# detalle en pantalla, sin recalcular ninguna cifra ni
# redeclarar recorte o frescura por otro camino. Salen todas las
# filas del recorte hasta el límite declarado de 100.000: al
# superarlo, el archivo declara cuántas salen, cuántas tiene el
# recorte, cuántas quedan fuera y la suma del recorte entero
# frente a la de lo exportado. Nunca se finge totalidad.
#
# La declaración (recorte, procedencia y frescura, fecha,
# personales, total, límite y suma) viaja dentro del propio
# archivo: en Excel, hoja «Procedencia» junto a «Datos»; en CSV,
# líneas que empiezan por «#» antes de la cabecera. Cada valor se
# normaliza contra el tipo de su columna como en pantalla: lo que
# no encaja sale vacío y la duración escrita sale en minutos,
# celda real operable en Excel. Una ruta del equipo en una celda
# sale omitida como en la foto.
# Límite A declarado en ventana y archivo: todas las filas del
# recorte hasta aquí; más allá se declara el corte, nunca se
# corta en silencio.
LIMITE_FILAS_DATOS = 100_000


def _miles(cantidad: Any) -> str:
    """Entero con separador de miles español: 100.000."""
    try:
        return f"{int(cantidad):,}".replace(",", ".")
    except (TypeError, ValueError):
        return str(cantidad if cantidad is not None else "")


def _suma_texto(detalle: dict, clave: str) -> str | None:
    from .exportacion_pdf import _numero

    valor = detalle.get(clave)
    if isinstance(valor, bool) or not isinstance(valor, int | float):
        return None
    texto = _numero(
        valor, 0 if float(valor).is_integer() else 2)
    if detalle.get("formato") == "moneda":
        texto += " €"
    elif detalle.get("formato") == "porcentaje":
        texto += " %"
    return texto


def lineas_declaracion_datos(
    foto: dict, titulo: str, detalle: dict
) -> list[str]:
    """Declaración entera del archivo, en llano y sin enlaces.

    La misma para CSV (líneas ``#``) y Excel (hoja
    «Procedencia»): una sola declaración, dos vestidos, como la
    la declaración no lleva URLs ni rutas del equipo.
    """
    proyecto = (foto.get("proyecto") or {}).get("nombre") or ""
    panel = (foto.get("panel") or {}).get("nombre") or ""
    contexto = foto.get("contexto") or {}
    lineas = [f"Datos del detalle visible · {titulo}"]
    meta = " · ".join(parte for parte in (
        f"Proyecto «{proyecto}»" if proyecto else "",
        f"Panel «{panel}»" if panel else "",
        f"Exportado el {foto.get('exportada_texto')} "
        f"({foto.get('zona') or 'Europe/Madrid'})",
    ) if parte)
    if meta:
        lineas.append(meta)
    lineas.append(
        "Archivo local congelado: las filas son las del recorte "
        "puesto al exportar; no cambia aunque los datos cambien "
        "después y nadie se conecta a tu programa.")
    recorte = contexto.get("recorte_declarado") or []
    if recorte:
        lineas.append("Recorte puesto:")
        lineas.extend(f"- {linea}" for linea in recorte)
    alcance = foto.get("alcance") or {}
    if alcance.get("tipo_panel") == "mixto":
        lineas.append(
            "Panel mixto: estas filas son el detalle de la salida "
            "con el recorte declarado; las piezas manuales o de "
            "banco no van en los datos.")
    elif alcance.get("tipo_panel") not in (None, "arranque") \
            and alcance.get("declaracion"):
        lineas.append(str(alcance["declaracion"]))
    # Total, límite y suma: la verdad del detalle completo.
    total = detalle.get("total_filas")
    exportadas = detalle.get("exportadas")
    if exportadas is None:
        exportadas = len(detalle.get("filas") or [])
    limite = detalle.get("limite") or LIMITE_FILAS_DATOS
    if total is not None and exportadas < total:
        lineas.append(
            f"Filas: salen {_miles(exportadas)} de {_miles(total)} "
            f"filas del recorte, acotadas al límite declarado de "
            f"{_miles(limite)} filas; quedan fuera "
            f"{_miles(total - exportadas)} filas por ese límite. "
            "No es el recorte entero: no se finge totalidad. El "
            "porqué del límite está en «Qué promete ETLMaster», "
            "en Ajustes y ayuda.")
    elif total is not None:
        lineas.append(
            f"Filas: salen {_miles(exportadas)} de {_miles(total)} "
            "filas del recorte (todas las del recorte, dentro del "
            f"límite declarado de {_miles(limite)} filas).")
    if detalle.get("completo") is False:
        guardadas = detalle.get("filas_guardadas")
        total_salida = detalle.get("total_salida")
        lineas.append(
            "De la salida solo se guarda una muestra"
            + (f" de {_miles(guardadas)} filas" if guardadas is not None
               else "")
            + (f" de {_miles(total_salida)} filas reales"
               if total_salida is not None else "")
            + ": estas filas son todas las filtradas guardadas y "
            "el total real del recorte no se finge.")
    elif detalle.get("total_salida") is not None:
        fuera = detalle.get("filas_fuera_del_recorte")
        lineas.append(
            f"La salida entera tiene "
            f"{_miles(detalle['total_salida'])} filas"
            + (f"; el recorte puesto deja fuera {_miles(fuera)}."
               if fuera else "."))
    medida = detalle.get("medida_llana") or detalle.get("medida") \
        or "la medida"
    # Tabla exacta de un resultado: sin suma ni total
    # añadido en la declaración, como en pantalla.
    suma_total = (None if detalle.get("tabla_exacta")
                  else _suma_texto(detalle, "suma_medida"))
    if suma_total is not None and detalle.get("completo") is False:
        # Muestra: la suma es de la muestra filtrada,
        # nunca se presenta como suma del recorte entero.
        lineas.append(
            f"Suma de {medida} sobre la muestra filtrada guardada: "
            f"{suma_total}. No es la suma del recorte entero.")
    elif suma_total is not None:
        lineas.append(
            f"Suma de {medida} sobre todas las filas filtradas "
            f"del recorte: {suma_total}.")
    suma_exportada = (None if detalle.get("tabla_exacta")
                      else _suma_texto(detalle, "suma_exportada"))
    if suma_exportada is not None and total is not None \
            and exportadas < total:
        lineas.append(
            f"Suma de {medida} sobre las {_miles(exportadas)} "
            f"filas exportadas: {suma_exportada} (la de arriba es "
            + ("la de la muestra filtrada guardada)."
               if detalle.get("completo") is False
               else "la del recorte entero)."))
    comparacion = foto.get("comparacion_foto")
    if comparacion:
        lineas.append(
            "Comparación puesta contra la foto histórica de "
            f"{comparacion.get('foto_tomada_texto')} "
            f"({comparacion.get('foto_periodo')}): estas filas "
            "son las de hoy con el recorte de hoy; la foto "
            "histórica no trae filas que exportar.")
        if comparacion.get("declaracion"):
            lineas.append(str(comparacion["declaracion"]))
    if foto.get("avisos_datos"):
        lineas.append("Antes de usar estos datos, ten en cuenta:")
        lineas.extend(f"- {aviso}" for aviso in foto["avisos_datos"])
        lineas.append(
            "Se exportó confirmando estos avisos; el archivo los "
            "lleva escritos.")
    personales = foto.get("personales") or {}
    if personales.get("incluidas"):
        lineas.append(
            "Datos personales incluidos porque se pidió "
            "expresamente: "
            + ", ".join(personales["incluidas"])
            + ". Quien reciba este archivo los verá.")
    elif personales.get("declaracion"):
        # La declaración de la foto dice «en la foto»; en el
        # archivo de datos se dice como lo lee quien lo recibe.
        lineas.append(str(personales["declaracion"]).replace(
            "no viajan en la foto", "no viajan en este archivo"))
    if personales.get("criterio"):
        lineas.append(str(personales["criterio"]))
    # Procedencia y frescura enteras por salida y fuente.
    salidas = foto.get("salidas") or []
    if salidas:
        lineas.append("Procedencia y frescura:")
    for salida in salidas:
        lineas.append(f"Salida «{salida.get('salida')}»")
        if salida.get("periodo"):
            lineas.append(
                f"- Periodo de los datos: {salida['periodo']}.")
        if salida.get("frescura"):
            lineas.append(f"- Frescura: {salida['frescura']}")
        if salida.get("ejecutado_texto"):
            lineas.append(
                f"- Ejecutado el {salida['ejecutado_texto']}.")
        elif salida.get("estado_codigo") == "sin_ejecutar":
            lineas.append(
                "- Sin ejecutar: no hay cifras de hoy de esta "
                "salida.")
        for fuente in salida.get("fuentes") or []:
            texto = f"- Fuente «{fuente.get('nombre')}»"
            if fuente.get("de_donde"):
                texto += f" ({fuente['de_donde']})"
            if fuente.get("sin_cargar"):
                texto += ": aún sin cargar."
            elif fuente.get("llegada_texto"):
                texto += f": llegó el {fuente['llegada_texto']}."
            if fuente.get("tarde"):
                texto += " Llega tarde."
            if fuente.get("num_filas") is not None:
                texto += f" {_miles(fuente['num_filas'])} filas."
            lineas.append(texto)
        for aviso in salida.get("avisos") or []:
            lineas.append(f"- Aviso: {aviso}")
        if salida.get("procedencia"):
            lineas.append(f"- {salida['procedencia']}")
    lineas.append(
        "Columnas tipadas como en el detalle de pantalla: un "
        "valor que no encaja con el tipo de su columna sale "
        "vacío, como en pantalla, nunca cambiado en silencio. "
        "Un texto que parece fórmula sale como texto inerte. "
        "Una ruta del equipo escrita en una celda sale omitida "
        "como «[ruta del equipo omitida]», igual que en la "
        "foto, el PDF, el PNG y el HTML: el archivo no lleva "
        "dónde vive el dato en tu equipo.")
    if foto.get("declaracion_archivo_local"):
        lineas.append(str(foto["declaracion_archivo_local"]))
    limpias = []
    for linea in lineas:
        texto = str(sin_enlaces_ni_rutas(linea))
        # Una línea de declaración es una línea: saltos y controles
        # de un título o texto libre no rompen el archivo ni lo
        # hacen ilegible para Excel/CSV.
        texto = "".join(
            " " if caracter in "\r\n\t" else caracter
            for caracter in texto
            if caracter in "\r\n\t" or ord(caracter) >= 0x20)
        limpias.append(texto)
    return limpias


def _valor_detalle(valor: Any, tipo: str) -> Any:
    """Valor listo para el archivo según el tipo de su columna.

    Como en el detalle de pantalla y como promete la declaración
un valor que no encaja con el
    tipo sale vacío, nunca tal cual ni cambiado en silencio; la
    duración escrita («1 h 30 min», «7:30») y el entero/número/
    porcentaje escrito como texto salen como número (minutos en la
    duración), para que Excel los escriba celda operable —duración
    real ``[h]:mm``— y el CSV la duración como «1h 30min». Fecha,
    hora, sí/no, correo y dirección que encajan salen como hasta
    ahora; el texto, tal cual.
    """
    if valor is None or tipo == "texto":
        return valor
    if isinstance(valor, str) and not valor.strip():
        return None
    if not encaja(valor, tipo):
        return None
    if tipo in ("entero", "numero", "porcentaje", "duracion") \
            and isinstance(valor, str):
        try:
            return convertir(valor, tipo)
        except ValueError:
            return None
    if tipo == "entero" and isinstance(valor, float) \
            and valor.is_integer():
        return int(valor)
    return valor


def _tabla_detalle(detalle: dict) -> Tabla:
    """Tabla tipada del detalle: columnas en su orden, valores al tipo.

Las filas del detalle
    completo no pasan por la foto, así que una ruta del equipo
    en texto libre salía entera en CSV/Excel aunque foto, PDF,
    PNG y HTML la omitían. Aquí cada valor de texto —y el
    nombre de columna— pasa por ``sin_rutas``, el mismo camino
    del contenido de la foto: la ruta sale omitida y la URL de
    la celda sigue como dato inerte. También con personales
    incluidos: incluir personas no incluye dónde vive el dato.
    Si dos nombres quedan iguales tras omitir, se numeran para
    no perder ninguna columna ni romper la exportación.
    """
    columnas = []
    originales = []
    usados: set[str] = set()
    for columna in detalle.get("columnas") or []:
        nombre = str(columna.get("nombre") or "")
        tipo = str(columna.get("tipo") or "texto")
        if tipo not in TIPOS:
            # Tipo no cerrado del perfil: sale como texto, que es
            # lo fiel; nunca explota ni se inventa conversión.
            tipo = "texto"
        nombre_salida = str(sin_rutas(nombre))
        if nombre_salida in usados:
            numero = 2
            while f"{nombre_salida} ({numero})" in usados:
                numero += 1
            nombre_salida = f"{nombre_salida} ({numero})"
        usados.add(nombre_salida)
        originales.append(nombre)
        columnas.append(Columna(nombre_salida, tipo))
    # Con 100.000 filas los valores se
    # repiten; valor tipado y sin_rutas se memoizan por valor
    # distinto y tipo dentro de esta llamada. Misma tabla.
    cache: dict[tuple, Any] = {}
    filas = []
    for fila in detalle.get("filas") or []:
        salida = {}
        for columna, original in zip(
                columnas, originales, strict=True):
            crudo = fila.get(original)
            clave_cache = None
            if isinstance(crudo, str | int | float | bool) \
                    or crudo is None:
                clave_cache = (
                    columna.tipo, type(crudo).__name__, crudo)
                if clave_cache in cache:
                    salida[columna.nombre] = cache[clave_cache]
                    continue
            valor = _valor_detalle(crudo, columna.tipo)
            if isinstance(valor, str):
                valor = str(sin_rutas(valor))
            if clave_cache is not None:
                cache[clave_cache] = valor
            salida[columna.nombre] = valor
        filas.append(salida)
    return Tabla(columnas, filas)


def escribir_csv_panel(foto: dict, titulo: str, detalle: dict) -> bytes:
    """CSV español del detalle completo, con declaración ``#``.

    Las líneas de declaración van crudas, empezando por ``#``,
    antes de la cabecera (con ``;`` o
    comillas dentro, el escritor CSV las entrecomillaba y ya no
    empezaban por ``#``, que es lo que la ventana promete y lo que
    una herramienta que descarta comentarios reconoce). Tras ellas,
    la cabecera y las filas del escritor vivo de salidas: punto y
    coma, coma decimal, UTF-8 con BOM y fórmula inerte.
    """
    tabla = _tabla_detalle(detalle)
    cuerpo = escribir_csv(tabla).decode("utf-8-sig")
    declaracion = "".join(
        f"# {linea}\r\n"
        for linea in lineas_declaracion_datos(foto, titulo, detalle))
    return (declaracion + cuerpo).encode("utf-8-sig")


def escribir_xlsx_panel(foto: dict, titulo: str, detalle: dict) -> bytes:
    """Excel del detalle completo: «Datos» + «Procedencia».

    La hoja «Datos» va primera con la cabecera en la fila 1,
    lista para trabajar (celdas tipadas del escritor vivo); la
    declaración entera va en la hoja «Procedencia».
    """
    tabla = _tabla_detalle(detalle)
    return escribir_xlsx(
        tabla,
        lineas_procedencia=lineas_declaracion_datos(
            foto, titulo, detalle))


__all__ = [
    "ESTADOS_MARCA_PERSONAL",
    "LIMITE_FILAS_DATOS",
    "LIMITE_MARCAS_PERSONALES_PROYECTO",
    "NOMBRES_PERSONALES_CONOCIDOS",
    "ORIGENES_MARCA_PERSONAL",
    "TEXTO_PERSONAL_OCULTO",
    "VERSION_ESQUEMA_MARCA_PERSONAL",
    "banda_cifras_grupo",
    "columnas_ocultas_en_pieza",
    "columnas_personales",
    "es_columna_personal",
    "escribir_csv_panel",
    "escribir_xlsx_panel",
    "foto_sin_enlaces_ni_rutas",
    "foto_sin_valores_personales_ocultos",
    "lineas_declaracion_datos",
    "marca_personal_valida",
    "marcas_sin_columna",
    "normalizar_nombre_columna",
    "ocultar_valores_personales",
    "piezas_una_pasada",
    "resolver_personales",
    "sin_enlaces_ni_rutas",
    "sin_rutas",
    "tapar_valores_personales_en_texto",
]
