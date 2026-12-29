"""Grafo del banco: validación, configuración y aptitud para el dashboard."""

import hashlib
import json
import math
import re
import unicodedata
from decimal import Decimal, localcontext
from typing import Any

from etlmaster.dominio.piezas_banco import CableBanco, PiezaBanco
from etlmaster.dominio.tipos import Columna, Tabla

from .catalogo_base import (
    _POR_ID,
    CATALOGO_PIEZAS,
    MAX_CODIGO_R_EDITADO,
    MEDIDAS_AGRUPAR,
    MEDIDAS_AGRUPAR_VIEJAS,
    METODOS_CONTINGENCIA,
    METODOS_CORRELACION,
    OPERADORES_FILTRO,
    SEMILLA_DEFECTO,
    TIPOS_CODIGO_R_EDITABLE,
    TIPOS_ESTADISTICOS,
    TIPOS_GRAFICO,
    TIPOS_GRAFICO_CON_GRUPO,
    TIPOS_GRAFICO_INVESTIGACION,
    TIPOS_RESUMIR_DETECTAR,
    VERSION_PLANTILLAS_R,
)


def pieza_catalogo(tipo: str) -> dict[str, Any] | None:
    """Entrada del catálogo de un tipo de pieza, o ``None``.

    Args:
        tipo: identificador del tipo de pieza.

    Returns:
        La entrada del catálogo (copia superficial) o ``None``.
    """
    entrada = _POR_ID.get(tipo)
    return dict(entrada) if entrada else None


def _palabras_busqueda(texto: str) -> list[str]:
    """Palabras de búsqueda: minúsculas, sin acentos, solo letras/números."""
    descompuesto = unicodedata.normalize("NFD", str(texto).casefold())
    sin_acentos = "".join(c for c in descompuesto if not unicodedata.combining(c))
    return re.findall(r"[a-z0-9]+", sin_acentos)


def buscar_piezas_banco(consulta: str) -> list[dict[str, Any]]:
    """Piezas del banco que casan con la consulta, por palabra completa.

    Cada palabra buscada tiene que ser una palabra entera del título,
    la descripción, la familia o las palabras clave de la pieza:
    «roc» encuentra «Curva ROC y AUC» y no «Control de proceso», y
    «area» encuentra el gráfico de área y no «pareadas». El título
    exacto va primero, como en la paleta.

    Args:
        consulta: texto buscado, con o sin acentos.

    Returns:
        Entradas del catálogo que casan, en orden de catálogo salvo
        el título exacto o que empieza por la consulta, que va antes.
    """
    buscadas = _palabras_busqueda(consulta)
    if not buscadas:
        return [dict(pieza) for pieza in CATALOGO_PIEZAS]
    casan = []
    for pieza in CATALOGO_PIEZAS:
        bolsa = set(
            _palabras_busqueda(
                " ".join(
                    str(pieza.get(clave) or "")
                    for clave in ("titulo", "descripcion", "familia", "palabras_clave")
                )
            )
        )
        if all(palabra in bolsa for palabra in buscadas):
            casan.append(pieza)

    def rango(pieza: dict) -> int:
        titulo = _palabras_busqueda(str(pieza.get("titulo") or ""))
        if titulo == buscadas:
            return 0
        if titulo[: len(buscadas)] == buscadas:
            return 1
        return 2

    return [dict(pieza) for pieza in sorted(casan, key=rango)]


def semilla_de(pieza: PiezaBanco) -> int:
    """Semilla visible de la pieza (aleatoriedad reproducible).

    Args:
        pieza: pieza del banco.

    Returns:
        Entero entre 0 y 2**31-1; la de por defecto si no hay una
        válida guardada. La configuración avisa si lo guardado no vale.
    """
    valor = pieza.parametros.get("semilla")
    if isinstance(valor, bool):
        return SEMILLA_DEFECTO
    if isinstance(valor, int) and 0 <= valor <= 2**31 - 1:
        return valor
    if isinstance(valor, str) and valor.strip().isdigit():
        numero = int(valor.strip())
        if 0 <= numero <= 2**31 - 1:
            return numero
    return SEMILLA_DEFECTO


def codigo_r_editado_de(pieza: PiezaBanco) -> str:
    """Código R tocado guardado en la pieza, o ``""`` si no hay."""
    valor = pieza.parametros.get("codigo_r_editado")
    return valor if isinstance(valor, str) else ""


def es_codigo_tocado(pieza: PiezaBanco, nombre_salida: str = "", tipos: dict | None = None) -> bool:
    """True si la persona tocó el código R de esta pieza.

    Tocado es que hay código guardado y no coincide con el generado
    ahora desde su configuración: volver al generado (o guardar el
    mismo texto) deja de estar tocado sin perder nada. El generado
    con los tipos de la tabla que llega y el generado sin tipos
    («auto») son el mismo código a estos efectos: guardar cualquiera
    de los dos no marca la pieza como tocada.
    """
    if pieza.tipo == "mi_codigo_r":
        # La pieza propia es código de la persona desde que nace,
        # aunque aún lleve la plantilla sin tocar.
        return True
    editado = codigo_r_editado_de(pieza)
    if not editado.strip():
        return False
    if pieza.tipo not in TIPOS_CODIGO_R_EDITABLE:
        return False
    from .codigo_r_generado import codigo_r_generado

    generado = codigo_r_generado(pieza, nombre_salida)
    if editado.strip() == generado.strip():
        return False
    con_tipos = codigo_r_generado(pieza, nombre_salida, tipos=tipos) if tipos else ""
    if con_tipos and editado.strip() == con_tipos.strip():
        return False
    if pieza.tipo == "agrupar_resumir":
        # Generado antiguo de agrupar, sin el sufijo que pone las
        # cabeceras de la pieza: guardado tal cual sigue sin tocar.
        marca = "# Columnas con su nombre de la pieza"
        for candidato in (generado, con_tipos):
            if candidato and marca in candidato and editado.strip() == (
                candidato.split(marca)[0].strip()
            ):
                return False
    return True


def es_vivo(pieza: PiezaBanco, tipos: dict | None = None) -> bool:
    """True si la pieza se recalcula en vivo al cambiar su configuración.

    Una pieza con código tocado nunca es viva: su código solo se
    ejecuta cuando la persona pulsa ejecutar, aunque venga de un
    componente o archivo importado.
    """
    entrada = _POR_ID.get(pieza.tipo) or {}
    return bool(entrada.get("vivo")) and not es_codigo_tocado(pieza, tipos=tipos)


def tipos_de_entradas(entradas: list[dict]) -> dict:
    """Tipos de columna de la tabla que llega a la pieza, si llega."""
    for entrada in entradas or []:
        tabla = tabla_de_entrada(entrada)
        if tabla is not None:
            return {columna.nombre: columna.tipo for columna in tabla.columnas}
    return {}


def _suma_segura(valores: list) -> int | float | None:
    try:
        decimales = [Decimal(str(v)) for v in valores]
        with localcontext() as contexto:
            contexto.prec = max(
                60,
                sum(len(d.as_tuple().digits) + abs(d.as_tuple().exponent) for d in decimales) + 20,
            )
            total = sum(decimales, Decimal(0))
        if total == total.to_integral_value() and all(
            isinstance(v, int) and not isinstance(v, bool) for v in valores
        ):
            return int(total)
        if abs(total) > Decimal("1.7976931348623157e308"):
            return None
        return _normalizar(float(total))
    except (OverflowError, ValueError):
        return None


class ErrorPiezaBanco(ValueError):
    """Fallo de una pieza, aislado a esa pieza, con texto llano.

    Puede llevar datos parciales ya comprobados (en «Comparar grupos»,
    la tabla descriptiva y los supuestos) para enseñarlos en el panel
    «Datos que pasan aquí» junto al aviso, sin presentar ninguna cifra
    inferencial que no se haya calculado.
    """

    def __init__(self, mensaje: str, datos: dict | None = None) -> None:
        """Crea el error.

        Args:
            mensaje: qué ha pasado y qué puede hacer la persona, en llano.
            datos: resultado parcial comprobado, si lo hay.
        """
        super().__init__(mensaje)
        self.datos = datos


def _entradas_de(pieza: PiezaBanco, cables: list[CableBanco]) -> list[CableBanco]:
    return [cable for cable in cables if cable.destino_id == pieza.id]


def validar_grafo(piezas: list[PiezaBanco], cables: list[CableBanco]) -> list[str]:
    """Valida el grafo del banco y devuelve el orden de ejecución.

    Comprueba ids únicos, cables entre piezas existentes, puertos que
    existen en el catálogo y tipos que encajan, una sola entrada donde
    el puerto no admite varias, y que no haya ciclos. Una pieza sin
    configurar o sin conectar no es un error del grafo: es su estado.

    Args:
        piezas: piezas del banco.
        cables: cables entre piezas.

    Returns:
        Ids de pieza en orden topológico (entradas antes que salidas).

    Raises:
        ValueError: en llano si el grafo no encaja; no se guarda nada.
    """
    ids = [pieza.id for pieza in piezas]
    if len(set(ids)) != len(ids):
        raise ValueError("Hay dos piezas con el mismo identificador. No se ha guardado nada.")
    por_id = {pieza.id: pieza for pieza in piezas}
    ids_cable = [cable.id for cable in cables]
    if len(set(ids_cable)) != len(ids_cable):
        raise ValueError("Hay dos cables con el mismo identificador. No se ha guardado nada.")
    vistos: set[tuple[str, str, str]] = set()
    for cable in cables:
        origen = por_id.get(cable.origen_id)
        destino = por_id.get(cable.destino_id)
        if origen is None or destino is None:
            raise ValueError(
                "Un cable apunta a una pieza que ya no está en el banco. No se ha guardado nada."
            )
        salida = next(
            (
                puerto
                for puerto in _POR_ID[origen.tipo]["salidas"]
                if puerto["puerto"] == cable.puerto_origen
            ),
            None,
        )
        entrada = next(
            (
                puerto
                for puerto in _POR_ID[destino.tipo]["entradas"]
                if puerto["puerto"] == cable.puerto_destino
            ),
            None,
        )
        if salida is None:
            raise ValueError(
                f"«{origen.nombre}» no produce {cable.puerto_origen}, así que "
                "ese cable no puede salir de ahí. No se ha guardado nada."
            )
        if entrada is None:
            raise ValueError(
                f"«{destino.nombre}» no recibe {cable.puerto_destino}, así que "
                "ese cable no puede llegar ahí. No se ha guardado nada."
            )
        if salida["tipo"] != entrada["tipo"]:
            raise ValueError(
                f"Ese cable lleva {salida['tipo']} y «{destino.nombre}» espera "
                f"{entrada['tipo']}: no encajan. No se ha guardado nada."
            )
        if cable.puerto_destino != "tabla" and (
            cable.salida != "correcta" or cable.modo != "copiar"
        ):
            raise ValueError(
                "La salida correcta o incorrecta y duplicar o repartir "
                "son de los cables de tabla: una cifra, un gráfico o "
                "un texto se conectan tal cual. No se ha guardado nada."
            )
        clave = (
            cable.origen_id,
            cable.destino_id,
            cable.puerto_destino,
            cable.salida,
        )
        if clave in vistos:
            raise ValueError("Ese cable ya existe entre las dos piezas. No se ha guardado nada.")
        vistos.add(clave)
    for pieza in piezas:
        for puerto in _POR_ID[pieza.tipo]["entradas"]:
            if puerto.get("max_tablas"):
                cuantos = sum(
                    1
                    for cable in cables
                    if cable.destino_id == pieza.id
                    and cable.puerto_destino == puerto["puerto"]
                )
                if cuantos > puerto["max_tablas"]:
                    raise ValueError(
                        f"«{pieza.nombre}» recibe como mucho "
                        f"{puerto['max_tablas']} tablas y tiene {cuantos} "
                        "cables de entrada. Quita los que sobren; no se "
                        "ha guardado nada."
                    )
                continue
            if puerto.get("multiple"):
                continue
            cuantos = sum(
                1
                for cable in cables
                if cable.destino_id == pieza.id and cable.puerto_destino == puerto["puerto"]
            )
            if cuantos > 1:
                raise ValueError(
                    f"«{pieza.nombre}» recibe una sola tabla y tiene {cuantos} "
                    "cables de entrada. Quita los que sobren; no se ha guardado nada."
                )
    # Orden topológico (Kahn) estable por el orden de las piezas.
    grado = {pieza.id: 0 for pieza in piezas}
    salientes: dict[str, list[str]] = {pieza.id: [] for pieza in piezas}
    for cable in cables:
        grado[cable.destino_id] += 1
        salientes[cable.origen_id].append(cable.destino_id)
    cola = [pieza.id for pieza in piezas if grado[pieza.id] == 0]
    orden: list[str] = []
    while cola:
        actual = cola.pop(0)
        orden.append(actual)
        for siguiente in salientes[actual]:
            grado[siguiente] -= 1
            if grado[siguiente] == 0:
                cola.append(siguiente)
    if len(orden) != len(piezas):
        raise ValueError(
            "Las piezas forman un círculo: una pieza no puede alimentarse de "
            "sí misma a través de otras. Quita un cable del círculo; no se "
            "ha guardado nada."
        )
    return orden


def ancestros(pieza_id: str, cables: list[CableBanco]) -> set[str]:
    """Pieza y todo lo que la alimenta, para «Ejecutar hasta aquí».

    Args:
        pieza_id: pieza destino.
        cables: cables del banco.

    Returns:
        Conjunto de ids que hay que ejecutar para llegar a la pieza.
    """
    vistos = {pieza_id}
    pendientes = [pieza_id]
    while pendientes:
        actual = pendientes.pop()
        for cable in cables:
            if cable.destino_id == actual and cable.origen_id not in vistos:
                vistos.add(cable.origen_id)
                pendientes.append(cable.origen_id)
    return vistos


def campos_agrupar(pieza: PiezaBanco) -> list[str]:
    """Columnas de agrupación de una pieza «Agrupar y resumir».

    Acepta la forma nueva (``agrupar_campos``, uno o más campos como
    en el antiguo formulario de informes) y la vieja de piezas ya
    guardadas (``agrupar``, una sola columna).
    """
    campos = pieza.parametros.get("agrupar_campos")
    if isinstance(campos, list):
        limpios = [str(campo).strip() for campo in campos if str(campo).strip()]
        if limpios:
            return limpios
    unico = pieza.parametros.get("agrupar")
    return [unico.strip()] if isinstance(unico, str) and unico.strip() else []


def _primera_medida_migrada(pieza: PiezaBanco) -> dict:
    """Primera medida de una definición migrada desde Trabajo.

    La migración de bancos entrega ``medidas`` (lista con campo,
    medida, campo_base y nombre); las piezas migradas guardadas
    antes del espejo singular no traen ``medida``/``campo_medida``,
    y su primera medida es la que el editor y el código R enseñan.
    """
    medidas = pieza.parametros.get("medidas")
    if isinstance(medidas, list) and medidas and isinstance(medidas[0], dict):
        return medidas[0]
    return {}


def medida_agrupar(pieza: PiezaBanco) -> str:
    """Medida de «Agrupar y resumir», traduciendo las viejas."""
    medida = str(
        pieza.parametros.get("medida")
        or _primera_medida_migrada(pieza).get("medida")
        or "media"
    ).strip()
    return MEDIDAS_AGRUPAR_VIEJAS.get(medida, medida)


def campo_medida_agrupar(pieza: PiezaBanco) -> str | None:
    """Columna que se mide, también en la definición migrada."""
    campo = str(
        pieza.parametros.get("campo_medida")
        or _primera_medida_migrada(pieza).get("campo")
        or ""
    ).strip()
    return campo or None


def campo_base_agrupar(pieza: PiezaBanco) -> str | None:
    """Columna de referencia o peso, también en la migrada."""
    campo = str(
        pieza.parametros.get("campo_base")
        or _primera_medida_migrada(pieza).get("campo_base")
        or ""
    ).strip()
    return campo or None


def columnas_predictoras(pieza: PiezaBanco) -> list[str]:
    """Columnas que explican en «Regresión lineal», sin repetir.

    Acepta la lista ``columnas_predictoras`` (construible por
    variables: una para regresión simple, varias para múltiple).
    """
    campos = pieza.parametros.get("columnas_predictoras")
    if not isinstance(campos, list):
        return []
    limpios: list[str] = []
    for campo in campos:
        nombre = str(campo).strip()
        if nombre and nombre not in limpios:
            limpios.append(nombre)
    return limpios


def entero_param(pieza: PiezaBanco, clave: str, defecto: int) -> int | None:
    """Entero de un parámetro, o ``None`` si lo guardado no es entero."""
    valor = pieza.parametros.get(clave)
    if valor in (None, ""):
        return defecto
    if isinstance(valor, bool):
        return None
    if isinstance(valor, int):
        return valor
    if isinstance(valor, str) and re.fullmatch(r"[+-]?\d+", valor.strip()):
        return int(valor.strip())
    return None


def configuracion_faltante(pieza: PiezaBanco, cables: list[CableBanco]) -> str | None:
    """Qué le falta a una pieza para poder calcularse, en llano.

    Args:
        pieza: pieza a revisar.
        cables: cables del banco.

    Returns:
        Motivo en llano si está sin configurar, o ``None`` si está lista.
    """
    parametros = pieza.parametros
    entradas = _entradas_de(pieza, cables)

    def texto(clave: str) -> str:
        valor = parametros.get(clave)
        return valor.strip() if isinstance(valor, str) else ""

    if pieza.tipo == "elegir_tabla":
        if not texto("salida_id"):
            return "Elige una de tus salidas para empezar."
        return None
    # Cuarentena: código importado no se ejecuta hasta aprobar su huella exacta.
    if parametros.get("codigo_importado_sin_aprobar"):
        import hashlib as _hashlib

        codigo = codigo_r_editado_de(pieza)
        huella = _hashlib.sha256(codigo.encode("utf-8")).hexdigest() if codigo else ""
        aprobadas = parametros.get("huellas_codigo_aprobadas") or []
        if huella not in aprobadas:
            return (
                "Código importado en cuarentena: revísalo y aprueba su huella "
                f"SHA-256 ({huella[:12]}…) para poder ejecutarlo. Si el código "
                "cambia, la huella cambia y vuelve a cuarentena."
            )
    if pieza.tipo in TIPOS_ESTADISTICOS or pieza.tipo in TIPOS_RESUMIR_DETECTAR:
        if not entradas:
            return "Conecta una tabla de entrada con un cable."
        entrada = _POR_ID[pieza.tipo]
        tablas_que_entran = sum(
            1 for cable in entradas if cable.puerto_destino == "tabla"
        )
        for puerto in entrada.get("entradas", []):
            # «Comparar esperado y real» trabaja con una tabla o con
            # dos (min_tablas 1); las demás de dos tablas las necesitan
            # las dos.
            minimo = puerto.get("min_tablas", puerto.get("max_tablas"))
            if minimo and tablas_que_entran < minimo:
                return (
                    "Conecta las dos tablas que necesita esta pieza: la "
                    "principal primero y la otra después, cada una con su cable."
                )
        for campo in entrada.get("campos", []):
            if not campo.get("requerido"):
                continue
            valor = parametros.get(campo["clave"], campo.get("defecto"))
            if valor in (None, "", []):
                return f"Elige «{campo['etiqueta']}» para esta pieza."
            if campo["tipo"] == "columnas" and campo.get("minimo", 1) > len(valor or []):
                return f"«{campo['etiqueta']}» necesita al menos {campo['minimo']} columnas."
        return None
    if pieza.tipo == "texto_huecos":
        if not entradas:
            return "Conecta una pieza que dé una cifra (agrupar o comparar grupos)."
        if not texto("plantilla"):
            return "Escribe el texto con huecos, por ejemplo «subió un {x} %»."
        huecos = parametros.get("huecos")
        if not isinstance(huecos, list) or not huecos:
            return "Di qué cifra va en cada hueco del texto."
        return None
    if not entradas:
        if pieza.tipo == "salida_dashboard":
            return (
                "Conecta a esta pieza lo que quieras mandar al "
                "Dashboard: un informe, un gráfico o una tabla, "
                "cada uno con su cable."
            )
        return "Conecta una tabla de entrada con un cable."
    semilla = parametros.get("semilla")
    if semilla not in (None, "") and str(semilla).strip() != str(semilla_de(pieza)):
        return (
            "La semilla debe ser un número entero entre 0 y 2147483647: "
            "es la que hace reproducible lo aleatorio."
        )
    if es_codigo_tocado(pieza):
        # El código tocado manda: recibe «datos» y produce
        # «resultado»; no necesita las columnas de la configuración.
        if len(codigo_r_editado_de(pieza)) > MAX_CODIGO_R_EDITADO:
            return (
                f"El código R tocado pasa de {MAX_CODIGO_R_EDITADO:,} "
                "caracteres. Acórtalo o vuelve al código generado."
            )
        return None
    if pieza.tipo == "filtrar":
        if not texto("columna"):
            return "Elige la columna por la que filtrar."
        operador = texto("operador") or "igual"
        if operador not in OPERADORES_FILTRO:
            return "Elige cómo comparar: igual, mayor, contiene…"
        if operador not in ("vacio", "no_vacio") and not texto("valor"):
            return "Escribe el valor con el que comparar."
    elif pieza.tipo == "agrupar_resumir":
        if not campos_agrupar(pieza):
            return "Elige al menos una columna por la que agrupar."
        if isinstance(parametros.get("medidas"), list) and parametros["medidas"]:
            # Definición migrada desde Trabajo: varias medidas de
            # cálculo con su nombre de columna, ya configurada.
            return None
        medida = medida_agrupar(pieza)
        if medida not in MEDIDAS_AGRUPAR:
            return "Elige qué calcular: contar filas, sumar, media, mínimo, máximo, mediana…"
        if medida != "contar" and not texto("campo_medida"):
            return "Elige la columna que quieres medir."
        if medida in ("porcentaje", "media_ponderada") and not texto("campo_base"):
            return "Elige la otra columna: la de referencia del porcentaje o la que hace de peso."
    elif pieza.tipo == "descriptivos":
        if not texto("columna_valor"):
            return "Elige la columna numérica que quieres describir."
    elif pieza.tipo == "frecuencias":
        if not texto("columna"):
            return "Elige la columna de la que contar valores."
    elif pieza.tipo == "comparar_grupos":
        if not texto("columna_grupo"):
            return "Elige la columna que separa los grupos."
        if not texto("columna_valor"):
            return "Elige la columna numérica que quieres comparar."
    elif pieza.tipo == "contingencia":
        if not texto("columna_filas"):
            return "Elige la columna que va en las filas del cruce."
        if not texto("columna_columnas"):
            return "Elige la columna que va en las columnas del cruce."
        if texto("columna_filas") == texto("columna_columnas"):
            return "Elige dos columnas distintas para cruzarlas."
        if (texto("metodo") or "auto") not in METODOS_CONTINGENCIA:
            return "Elige el contraste: automático, chi-cuadrado o Fisher."
    elif pieza.tipo == "correlacion":
        if not texto("columna_x"):
            return "Elige la primera columna numérica."
        if not texto("columna_y"):
            return "Elige la segunda columna numérica."
        if texto("columna_x") == texto("columna_y"):
            return "Elige dos columnas distintas: una columna consigo misma siempre da 1."
        if (texto("metodo") or "ambos") not in METODOS_CORRELACION:
            return "Elige el método: Pearson, Spearman o los dos."
    elif pieza.tipo == "regresion":
        if not texto("columna_respuesta"):
            return "Elige la columna que quieres explicar."
        predictoras = columnas_predictoras(pieza)
        if not predictoras:
            return (
                "Elige al menos una columna que explique: una es "
                "regresión simple, varias es múltiple."
            )
        if texto("columna_respuesta") in predictoras:
            return (
                "La columna a explicar no puede explicarse a sí misma: quítala de las que explican."
            )
    elif pieza.tipo == "serie_temporal":
        if not texto("columna_tiempo"):
            return "Elige la columna del tiempo (fecha o número que ordena)."
        if not texto("columna_valor"):
            return "Elige la columna numérica de la serie."
        if texto("columna_tiempo") == texto("columna_valor"):
            return "Elige dos columnas distintas: el tiempo y el valor."
        periodo = entero_param(pieza, "periodo_estacional", 12)
        if periodo is None or not 0 <= periodo <= 52:
            return (
                "El periodo estacional debe ser un entero entre 0 y 52 "
                "(12 si es mensual, 7 si es diario semanal, 0 si no hay "
                "estacionalidad)."
            )
        pasos = entero_param(pieza, "pasos_prevision", 3)
        if pasos is None or not 1 <= pasos <= 24:
            return "La previsión debe ser de 1 a 24 pasos: más lejos, menos se puede decir."
        ventana = entero_param(pieza, "ventana_media_movil", 0)
        if ventana is None or ventana == 1 or not 0 <= ventana <= 51:
            return "La ventana de la media móvil debe ser 0 (automática) o un entero entre 2 y 51."
    elif pieza.tipo == "grafico_investigacion":
        tipo_inv = texto("tipo_investigacion") or "dispersion_recta"
        if tipo_inv not in TIPOS_GRAFICO_INVESTIGACION:
            return (
                "Elige el gráfico: dispersión con recta, residuos, "
                "histograma, densidad, caja por grupo, violín por grupo "
                "o serie con previsión."
            )
        if tipo_inv in ("dispersion_recta", "residuos", "serie_prevision"):
            if not texto("columna_x"):
                return "Elige qué va en el eje horizontal."
            if not texto("columna_y"):
                return "Elige la columna numérica del eje vertical."
        elif tipo_inv in ("histograma", "densidad"):
            if not texto("columna_y"):
                return "Elige la columna numérica que quieres mirar."
            intervalos = entero_param(pieza, "intervalos", 0)
            if intervalos is None or intervalos == 1 or not 0 <= intervalos <= 50:
                return (
                    "Los intervalos del histograma deben ser 0 "
                    "(automáticos) o un entero entre 2 y 50."
                )
        elif tipo_inv in ("caja_grupo", "violin"):
            if not texto("columna_grupo"):
                return "Elige la columna que separa los grupos."
            if not texto("columna_y"):
                return "Elige la columna numérica de cada grupo."
            if tipo_inv == "violin" and (texto("ancho_violin") or "igual") not in (
                "igual",
                "proporcional_n",
            ):
                return (
                    "Elige el ancho del violín: igual para todos los "
                    "grupos o proporcional a cuántas filas tiene cada uno."
                )
    elif pieza.tipo == "grafico":
        tipo_grafico = texto("tipo_grafico") or "barras"
        if tipo_grafico not in TIPOS_GRAFICO:
            return (
                "Elige el tipo de gráfico: barras, barras horizontales, "
                "barras apiladas, barras agrupadas, línea, área, "
                "dispersión, tarta, rosquilla, pirámide, embudo, "
                "cascada o mapa de calor."
            )
        if not texto("columna_x"):
            return (
                "Elige la columna de categorías (en la pirámide, los tramos)."
                if tipo_grafico in ("tarta", "rosquilla", "piramide", "embudo", "cascada")
                else "Elige qué va en el eje horizontal."
            )
        if not texto("columna_y"):
            return "Elige la columna numérica del valor."
        if tipo_grafico in TIPOS_GRAFICO_CON_GRUPO and not texto("columna_grupo"):
            return (
                "Elige la columna que separa los grupos: la pirámide "
                "enfrenta dos grupos, y las apiladas, agrupadas y el "
                "mapa de calor cruzan categoría con grupo."
            )
        if tipo_grafico in ("tarta", "rosquilla"):
            umbral = parametros.get("umbral_otras_pct")
            if umbral not in (None, ""):
                try:
                    numero = float(str(umbral).replace(",", "."))
                except ValueError:
                    return (
                        "El corte de «Otras» debe ser un porcentaje entre "
                        "0 y 100: las porciones por debajo se juntan en «Otras»."
                    )
                if not 0 <= numero <= 100:
                    return (
                        "El corte de «Otras» debe ser un porcentaje entre "
                        "0 y 100: las porciones por debajo se juntan en «Otras»."
                    )
        if tipo_grafico == "piramide" and (texto("piramide_en") or "conteo") not in (
            "conteo",
            "porcentaje",
        ):
            return "Elige si la pirámide va en conteo o en porcentaje del total."
    elif pieza.tipo == "palabras_repetidas":
        if not texto("columna_texto"):
            return "Elige la columna de texto de la que contar palabras."
        top_n = entero_param(pieza, "top_n", 20)
        if top_n is None or not 1 <= top_n <= 500:
            return "Cuántas palabras enseñar debe ser un entero entre 1 y 500."
        minimo = entero_param(pieza, "minimo_letras", 3)
        if minimo is None or not 1 <= minimo <= 30:
            return "El mínimo de letras por palabra debe ser un entero entre 1 y 30."
        if (texto("quitar_vacias") or "si") not in ("si", "no"):
            return "Di si se quitan las palabras vacías (de, la, que…)."
    elif pieza.tipo == "curva_roc":
        if not texto("columna_realidad"):
            return "Elige la columna de la realidad: lo que de verdad pasó (sí/no)."
        if not texto("valor_si"):
            return "Escribe qué valor de esa columna cuenta como «sí», tal cual sale."
        if not texto("columna_puntuacion"):
            return "Elige la columna de puntuación: el número que ordena."
        if texto("columna_realidad") == texto("columna_puntuacion"):
            return "Elige dos columnas distintas: la realidad y la puntuación."
        if (texto("direccion") or "mayor_es_si") not in ("mayor_es_si", "menor_es_si"):
            return "Di si una puntuación mayor apunta al «sí» o al revés."
        umbral = texto("umbral")
        if umbral:
            try:
                float(umbral.replace(",", "."))
            except ValueError:
                return (
                    "El umbral debe ser un número de la puntuación, o "
                    "déjalo vacío y se sugiere el de Youden."
                )
        nivel = parametros.get("nivel_confianza")
        if nivel not in (None, ""):
            try:
                numero_nivel = float(str(nivel).replace(",", "."))
            except ValueError:
                return "El nivel de confianza debe ser un número entre 0,5 y 0,999."
            if not 0.5 <= numero_nivel <= 0.999:
                return "El nivel de confianza debe ser un número entre 0,5 y 0,999."
    return None


def aptitud_dashboard(
    pieza: PiezaBanco,
    codigo_estado: str,
    resultado: dict | None,
    motivo: str = "",
) -> dict[str, Any]:
    """Si el resultado de una pieza va al Dashboard al ejecutar, y por qué.

    Criterio, el mismo para el botón, el servidor y los tests:

    Apto: pieza al día con resultado presentable. Gráfico con al
      menos un punto; texto con huecos ya rellenos; agrupar y resumir
      con al menos un grupo; comparar grupos con contraste calculado;
      elegir tabla o filtrar con una tabla al día con filas (la tabla
      tal cual también es un resultado que la persona construyó).
    Excepción: comparar grupos en error solo por falta de R o fallo
      de R (``sin_contraste_r``) es apto con sus medias descriptivas y
      supuestos, marcado sin contraste. Un freno de supuestos (grupo
      con menos de 2 filas, grupos constantes o sin elegir) no es un
      resultado y no se envía.
    No apto: sin configurar, desactualizada sin ejecutar, en error,
      gráfico sin puntos, tabla sin filas o texto vacío. El motivo va
      en llano para enseñarlo junto al botón deshabilitado.

    Args:
        pieza: pieza cuyo resultado se valora.
        codigo_estado: estado vigente (sin_configurar, al_dia,
            desactualizada o error).
        resultado: resultado vigente de la pieza, si lo hay; en
            comparar sin R, el parcial descriptivo ya comprobado.
        motivo: motivo del estado, en llano, si lo hay.

    Returns:
        Dict ``{apto, clase, motivo, sin_contraste_r}``: clase es cómo
        se presenta la tarjeta (grafico, texto, tabla o comparacion).
    """
    clase = str(_POR_ID[pieza.tipo].get("resultado_dashboard") or "tabla")
    resultado = resultado or {}

    def no_apto(texto: str) -> dict[str, Any]:
        return {
            "apto": False,
            "clase": clase,
            "motivo": texto,
            "sin_contraste_r": False,
        }

    def apto(sin_contraste_r: bool = False) -> dict[str, Any]:
        return {
            "apto": True,
            "clase": clase,
            "motivo": "",
            "sin_contraste_r": sin_contraste_r,
        }

    if pieza.tipo == "comparar_grupos":
        cifra = resultado.get("cifra") if isinstance(resultado.get("cifra"), dict) else {}
        tabla = resultado.get("tabla") if isinstance(resultado.get("tabla"), dict) else {}
        con_resultado = cifra.get("diferencia") is not None and bool(tabla.get("filas"))
        if codigo_estado == "al_dia" and con_resultado:
            return apto()
        if codigo_estado == "error" and con_resultado and resultado.get("sin_contraste_r"):
            return apto(sin_contraste_r=True)
    if pieza.tipo in ("contingencia", "correlacion", "regresion", "serie_temporal", "curva_roc"):
        # Familia 1 y 2: sin R, lo descriptivo ya calculado (conteos,
        # coeficiente, ajuste con residuos, serie con previsión
        # puntual) sí va al dashboard, marcado sin contraste; el
        # intervalo o el valor p no se inventan. Un freno de
        # supuestos no lleva la marca y no se envía.
        tabla = resultado.get("tabla") if isinstance(resultado.get("tabla"), dict) else {}
        grafico = resultado.get("grafico") if isinstance(resultado.get("grafico"), dict) else {}
        if (
            codigo_estado == "error"
            and (tabla.get("filas") or grafico.get("puntos"))
            and resultado.get("sin_contraste_r")
        ):
            return apto(sin_contraste_r=True)
    if codigo_estado == "sin_configurar":
        return no_apto(
            "Todavía no va al Dashboard: "
            + (motivo or "termina de configurar esta pieza.")
        )
    if codigo_estado == "desactualizada":
        return no_apto(
            "Todavía no va al Dashboard: la pieza está "
            "desactualizada. Pulsa «▶ Ejecutar banco» y su tarjeta llevará "
            "el resultado nuevo, no uno viejo."
        )
    if codigo_estado == "error":
        return no_apto(
            "Todavía no va al Dashboard: la pieza tiene un "
            "error. " + (motivo or "Revisa el aviso de esta pieza.")
        )
    if pieza.tipo == "salida_dashboard":
        if codigo_estado != "al_dia":
            return no_apto(
                "Todavía no va al Dashboard: "
                + (motivo or "revisa lo conectado a esta pieza.")
            )
        if not resultado.get("secciones"):
            return no_apto(
                "Esta salida no tiene nada conectado que mandar: "
                "conecta un informe, un gráfico o una tabla."
            )
        return apto()
    # Al día: falta que el resultado sea presentable, no un vacío.
    if pieza.tipo in ("grafico", "grafico_investigacion", "serie_temporal", "curva_roc"):
        grafico = resultado.get("grafico") if isinstance(resultado.get("grafico"), dict) else {}
        if not grafico.get("puntos"):
            return no_apto(
                "Este gráfico no tiene puntos que dibujar, así que no "
                "aporta nada en el dashboard. Revisa las columnas o la "
                "tabla que le llega."
            )
        return apto()
    if pieza.tipo == "texto_huecos":
        if not str(resultado.get("texto") or "").strip():
            return no_apto(
                "Este texto está vacío: escribe el texto y sus huecos y vuelve a ejecutar."
            )
        return apto()
    tabla = resultado.get("tabla") if isinstance(resultado.get("tabla"), dict) else {}
    if not tabla.get("filas"):
        if pieza.tipo == "agrupar_resumir":
            return no_apto(
                "Este resumen no tiene ningún grupo con datos, así que "
                "no aporta nada en el Dashboard. Revisa la tabla que le llega."
            )
        return no_apto(
            "Esta tabla no tiene filas, así que no aporta nada en el "
            "Dashboard. Revisa la salida o el filtro y vuelve a ejecutar."
        )
    return apto()


def huella_pieza(
    pieza: PiezaBanco,
    huellas_entrada: list[str],
    huella_origen: str = "",
) -> str:
    """Huella de vigencia: plantilla, parámetros y entradas.

    Cambiar un parámetro, un cable de entrada o el resultado guardado
    de la salida de origen cambia la huella y marca la pieza (y lo que
    cuelga de ella) desactualizada. Moverla o renombrarla no.

    Args:
        pieza: pieza cuya huella se calcula.
        huellas_entrada: huellas de las piezas que la alimentan, en
            orden de cable.
        huella_origen: huella del resultado guardado de la salida
            elegida (solo «Elegir tabla»).

    Returns:
        Huella hexadecimal.
    """
    texto = json.dumps(
        [
            pieza.tipo,
            VERSION_PLANTILLAS_R,
            pieza.parametros,
            huellas_entrada,
            huella_origen,
        ],
        sort_keys=True,
        ensure_ascii=False,
        default=str,
    )
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def formatear_numero_es(valor: Any) -> str:
    """Número en formato español: miles con punto y decimales con coma.

    Args:
        valor: número a enseñar.

    Returns:
        Texto con como máximo dos decimales, sin ceros de relleno.
    """
    if isinstance(valor, bool) or not isinstance(valor, int | float):
        return str(valor)
    numero = float(valor)
    if not math.isfinite(numero):
        return str(valor)
    texto = f"{numero:,.2f}"
    texto = texto.replace(",", "\x00").replace(".", ",").replace("\x00", ".")
    if "," in texto:
        texto = texto.rstrip("0").rstrip(",")
    return texto


def formatear_p(valor: Any) -> str:
    """Valor p en llano, sin enseñar un cero imposible.

    Un contraste muy claro da p tan pequeño que R lo devuelve como 0
    por redondeo; «valor p = 0» sería falso (nunca es exactamente
    cero). Por debajo de 0,001 se enseña «< 0,001» y entre 0,001 y
    0,01 con tres decimales, para que no se lea 0 al redondear a dos.
    """
    if isinstance(valor, bool) or not isinstance(valor, int | float):
        return str(valor)
    numero = float(valor)
    if not math.isfinite(numero):
        return str(valor)
    if 0 <= numero < 0.001:
        return "< 0,001"
    if numero < 0.01:
        return f"{numero:.3f}".replace(".", ",")
    return formatear_numero_es(numero)


def _normalizar(numero: float) -> int | float:
    if isinstance(numero, int) and not isinstance(numero, bool):
        return numero
    redondeado = round(float(numero), 10)
    if redondeado == 0 and abs(numero) >= 1e-12:
        return float(numero)  # un diminuto real no se presenta como cero
    if redondeado == 0:
        return 0  # ruido binario de un cálculo (residuo 3e-15), no un dato
    return int(redondeado) if redondeado == int(redondeado) else redondeado


def _tabla_a_dict(tabla: Tabla) -> dict[str, Any]:
    return {
        "columnas": [
            {"nombre": columna.nombre, "tipo": columna.tipo} for columna in tabla.columnas
        ],
        "filas": tabla.filas,
    }


def tabla_de_resultado(datos: dict | None) -> Tabla | None:
    """Tabla que produce un resultado guardado o vivo, si produce tabla.

    Args:
        datos: resultado de una pieza.

    Returns:
        La tabla, o ``None`` si la pieza produce otra cosa.
    """
    if not datos or not isinstance(datos.get("tabla"), dict):
        return None
    tabla = datos["tabla"]
    columnas = tuple(
        Columna(columna["nombre"], columna["tipo"]) for columna in tabla.get("columnas", [])
    )
    return Tabla(columnas, list(tabla.get("filas", [])))


def tabla_error_de_resultado(datos: dict | None) -> Tabla | None:
    """Filas que la pieza dejó fuera, con su motivo, si las dejó.

    Es la salida incorrecta de la pieza, como en Trabajo. Una pieza
    que no deja filas fuera la lleva vacía con las columnas de la
    tabla que le entra y la de «motivo del error» (ver
    ``asegurar_salida_incorrecta``): no se inventa ninguna fila.
    """
    if not datos or not isinstance(datos.get("tabla_error"), dict):
        return None
    tabla = datos["tabla_error"]
    columnas = tuple(
        Columna(columna["nombre"], columna["tipo"]) for columna in tabla.get("columnas", [])
    )
    return Tabla(columnas, list(tabla.get("filas", [])))


def tabla_de_cable(
    datos: dict | None, cable: CableBanco, cables: list[CableBanco]
) -> Tabla | None:
    """Tabla que de verdad viaja por un cable, en un solo sitio.

    La salida manda qué filas salen de la pieza origen (correcta:
    las que pasan; incorrecta: las que dejó fuera, con su motivo) y
    el modo cómo se comparten entre destinos: copiar manda todas a
    cada destino y repartir da cada fila a un solo destino, por
    turnos entre las hermanas de la misma salida en orden de cable
    (fila 1 a uno, fila 2 al otro, fila 3 al primero…), como en
    Trabajo. Si de un reparto queda un solo destino, recibe todas.

    Args:
        datos: resultado vigente de la pieza origen.
        cable: cable por el que viaja la tabla.
        cables: cables del banco, para saber las hermanas del reparto.

    Returns:
        La tabla del cable, o ``None`` si el origen no produce tabla.
    """
    if cable.salida == "error":
        tabla = tabla_error_de_resultado(datos)
        if tabla is None:
            # Resultado antiguo sin salida incorrecta guardada y ya
            # no vigente (lo al día pasa por
            # ``asegurar_salida_incorrecta``): aquí no se conoce la
            # tabla que entraba a la pieza, solo la suya.
            correcta = tabla_de_resultado(datos)
            if correcta is None:
                return None
            tabla = Tabla(
                (*correcta.columnas, Columna("motivo del error", "texto")), []
            )
    else:
        tabla = tabla_de_resultado(datos)
        if tabla is None:
            return None
    if cable.modo == "repartir":
        hermanas = [
            hermana
            for hermana in cables
            if hermana.origen_id == cable.origen_id
            and hermana.salida == cable.salida
            and hermana.modo == "repartir"
            and hermana.puerto_destino == "tabla"
        ]
        if cable in hermanas and len(hermanas) > 1:
            turno = hermanas.index(cable)
            tabla = Tabla(tabla.columnas, list(tabla.filas[turno :: len(hermanas)]))
    return tabla


def tabla_de_entrada(entrada: dict) -> Tabla | None:
    """Tabla que llega por una entrada, con su salida y su reparto."""
    cable = entrada.get("cable")
    if cable is None:
        return tabla_de_resultado(entrada.get("resultado"))
    return tabla_de_cable(
        entrada.get("resultado"), cable, entrada.get("cables") or [cable]
    )


def asegurar_salida_incorrecta(resultado: dict, entradas: list[dict]) -> dict:
    """Deja la salida incorrecta de un resultado como se definió.

    Si la pieza dejó filas fuera (Filtrar, trasladadas), su
    ``tabla_error`` trae esas filas con su motivo y no se toca. Si
    no dejó ninguna, la incorrecta va vacía con las columnas de la
    tabla que entra a la pieza más «motivo del error» al final: no
    las del resultado, que es otra tabla (Agrupar resume
    zona/importe en zona y «total de importe», y quien se conecte a
    su incorrecta espera las columnas que entraron). Sin entrada
    conocida («Elegir tabla», cuya tabla es la que entra al
    banco) valen las columnas de su propia tabla. Nunca se inventa
    una fila.

    Args:
        resultado: resultado de la pieza, recién calculado o
            guardado vigente que se reutiliza.
        entradas: entradas de la pieza, como en ``ejecutar_pieza``.

    Returns:
        El mismo resultado, con ``tabla_error`` asegurada si la
        pieza produce tabla.
    """
    if not isinstance(resultado, dict):
        return resultado
    tabla = tabla_de_resultado(resultado)
    if tabla is None:
        return resultado
    error = tabla_error_de_resultado(resultado)
    if error is not None and error.filas:
        return resultado
    columnas = tabla.columnas
    for entrada in entradas or []:
        cable = entrada.get("cable")
        if cable is not None and cable.puerto_destino != "tabla":
            continue
        llegada = tabla_de_entrada(entrada)
        if llegada is not None:
            columnas = llegada.columnas
            break
    from etlmaster.trabajo.nodos import tabla_errores_con_motivo

    resultado["tabla_error"] = _tabla_a_dict(
        tabla_errores_con_motivo(columnas, ())
    )
    return resultado
