"""Formatos: GZ, ZIP, SQLite y BC3."""


import gzip
import io
import math
import sqlite3
import zipfile
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from .formatos_comun import (
    _EXTENSIONES_TEXTO_GZ,
    _FORMATOS_ADMITIDOS,
    EXTENSIONES_DATOS,
    MAX_BYTES_DESCOMPRIMIDOS,
    MAX_COLUMNAS,
    MAX_ENTRADAS_ZIP,
    MAX_FILAS,
    EleccionNecesariaError,
    Valor,
    _avisos_contador,
    _comprobar_paquete_zip,
    _contar,
    _decodificar_texto_heredado,
    _error_eleccion_ausente,
    _error_lectura,
    _leer_entrada_zip,
    _nombres_unicos,
    _valor_celda,
)
from .formatos_delimitado import _delimitador_claro, _leer_delimitado, _leer_jsonl


def bytes_para_cuota(nombre: str, contenido: bytes) -> int:
    """Bytes que una subida ocupará de verdad, para la cuota de cuenta.

    Un ``.csv.gz`` de pocos KB puede guardar megas de filas: contar
    solo el comprimido dejaba burlar la cuota. Se cuenta el tamaño
    descomprimido en flujo, sin guardarlo, hasta el tope de lectura;
    si el .gz no vale, manda su tamaño tal cual y la lectura dará su
    error llano después (nada se guarda de un archivo inválido).

    Args:
        nombre: nombre del archivo subido.
        contenido: bytes tal cual llegaron.

    Returns:
        Tamaño descomprimido si es .gz válido; si no, ``len(contenido)``.
    """
    if nombre.lower().endswith((".zip", ".xlsx", ".xlsm", ".ods")):
        try:
            with zipfile.ZipFile(io.BytesIO(contenido)) as z:
                return min(
                    sum(max(0, i.file_size) for i in z.infolist()),
                    MAX_BYTES_DESCOMPRIMIDOS + 1,
                )
        except Exception:
            return len(contenido)
    if not nombre.lower().endswith(".gz"):
        return len(contenido)
    total = 0
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(contenido)) as flujo:
            while True:
                trozo = flujo.read(1024 * 1024)
                if not trozo:
                    break
                total += len(trozo)
                if total > MAX_BYTES_DESCOMPRIMIDOS:
                    return total
    except Exception:
        return len(contenido)
    return total


def _descomprimir_gz(nombre: str, contenido: bytes) -> bytes:
    """Descomprime un .gz en memoria con tope de bytes descomprimidos."""
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(contenido)) as flujo:
            datos = flujo.read(MAX_BYTES_DESCOMPRIMIDOS + 1)
    except Exception:
        raise _error_lectura(
            nombre,
            "no es un .gz válido o está truncado. Vuelve a comprimirlo y "
            "súbelo de nuevo. No se ha cargado nada.",
        ) from None
    if len(datos) > MAX_BYTES_DESCOMPRIMIDOS:
        raise _error_lectura(
            nombre,
            "al descomprimirlo pasa de 200 MB, el máximo. "
            "Divídelo en partes y vuelve a subirlo. No se ha cargado nada.",
        )
    return datos


def _leer_gz(
    nombre: str, contenido: bytes, opciones: dict | None
) -> tuple[list[str], list[dict], list[str]]:
    """Lee un .gz sobre un formato de texto admitido, en bruto.

    Con extensión compuesta (``ventas.csv.gz``) manda la interior. Un
    ``.gz`` a secas se detecta por contenido solo si es inequívoco:
    JSONL (cada línea un objeto) o texto delimitado con separador claro
    en la cabecera; si no, error llano pidiendo el nombre compuesto.
    """
    datos = _descomprimir_gz(nombre, contenido)
    interior = Path(nombre[:-3]).name if nombre.lower().endswith(".gz") else nombre
    extension_interior = Path(interior).suffix.lower()
    if extension_interior in _EXTENSIONES_TEXTO_GZ:
        from .formatos import leer_archivo_con_avisos

        columnas, filas, avisos = leer_archivo_con_avisos(interior, datos, opciones)
        return (
            columnas,
            filas,
            [
                f"Venía comprimido en .gz y se ha leído como «{interior}».",
                *avisos,
            ],
        )
    if extension_interior:
        raise _error_lectura(
            nombre,
            f"el .gz solo se admite sobre formatos de texto (CSV, TSV, "
            f"texto, JSON, JSONL, XML, YAML o HTML), no sobre "
            f"«{extension_interior}». Descomprímelo y sube el archivo de "
            "dentro. No se ha cargado nada.",
        )
    texto, _aviso = _decodificar_texto_heredado(nombre, datos, "texto")
    primera = next((linea for linea in texto.splitlines() if linea.strip()), "")
    if primera.lstrip().startswith("{"):
        columnas, filas, avisos = _leer_jsonl(nombre, datos)
        return (
            columnas,
            filas,
            [
                "Venía comprimido en .gz sin decir el formato y se ha detectado "
                "como JSONL (un objeto por línea).",
                *avisos,
            ],
        )
    if _delimitador_claro(texto):
        columnas, filas, avisos = _leer_delimitado(nombre, datos, que="texto", opciones=opciones)
        return (
            columnas,
            filas,
            [
                "Venía comprimido en .gz sin decir el formato y se ha detectado "
                "como texto delimitado.",
                *avisos,
            ],
        )
    raise _error_lectura(
        nombre,
        "venía comprimido en .gz sin decir qué formato lleva dentro y no "
        "se ha podido detectar con seguridad. Renómbralo con la extensión "
        "compuesta (por ejemplo «ventas.csv.gz») y vuelve a subirlo. "
        "No se ha cargado nada.",
    )


def _leer_zip(
    nombre: str, contenido: bytes, opciones: dict | None
) -> tuple[list[str], list[dict], list[str]]:
    """Lee un ZIP con archivos de datos, en memoria y nunca a disco.

    Solo cuentan como datos las entradas con extensión admitida (un ZIP
    dentro de otro no cuenta). Con un archivo de datos se carga; con
    varios se pide elegir (``EleccionNecesariaError`` tipo ``zip``; la
    respuesta llega en ``opciones["archivo_zip"]``). Rutas que salen del
    ZIP (``../`` o absolutas) se ignoran con aviso. Topes de entradas,
    tamaño descomprimido y ratio anti bomba antes de leer nada.
    """
    try:
        paquete = zipfile.ZipFile(io.BytesIO(contenido))
    except zipfile.BadZipFile:
        raise _error_lectura(
            nombre, "no es un ZIP válido o está dañado. No se ha cargado nada."
        ) from None
    with paquete:
        entradas = _comprobar_paquete_zip(nombre, paquete, MAX_ENTRADAS_ZIP)
        datos_entradas: list[zipfile.ZipInfo] = []
        ignoradas_ruta = 0
        ignoradas_otras = 0
        for entrada in entradas:
            ruta = entrada.filename.replace("\\", "/")
            if entrada.is_dir() or ruta.startswith("__MACOSX/"):
                continue
            if ruta.startswith("/") or ".." in ruta.split("/"):
                ignoradas_ruta += 1
                continue
            if Path(ruta).suffix.lower() in EXTENSIONES_DATOS:
                datos_entradas.append(entrada)
            else:
                ignoradas_otras += 1
        if not datos_entradas:
            raise _error_lectura(
                nombre,
                "el ZIP no trae ningún archivo de datos admitido "
                f"({_FORMATOS_ADMITIDOS}). No se ha cargado nada.",
            )
        rutas_vistas: dict[str, int] = {}
        for entrada in datos_entradas:
            ruta = entrada.filename.replace("\\", "/")
            rutas_vistas[ruta] = rutas_vistas.get(ruta, 0) + 1
        repetidas = sorted(ruta for ruta, cuenta in rutas_vistas.items() if cuenta > 1)
        if repetidas:
            # Dos entradas con el mismo nombre: elegir entre ellas
            # era indistinguible y siempre salía la primera, con la
            # otra perdida en silencio. Se rechaza en llano.
            raise _error_lectura(
                nombre,
                "el ZIP trae archivos de datos repetidos con el mismo "
                f"nombre ({', '.join('«' + r + '»' for r in repetidas)}) y no "
                "se puede saber cuál vale. Deja uno solo de cada nombre, "
                "vuelve a comprimirlo y súbelo de nuevo. No se ha cargado nada.",
            )
        elegida_ruta = (opciones or {}).get("archivo_zip")
        if elegida_ruta is not None:
            elegida = next(
                (e for e in datos_entradas if e.filename.replace("\\", "/") == elegida_ruta),
                None,
            )
            if elegida is None:
                raise _error_eleccion_ausente(
                    nombre,
                    f"el ZIP no trae un archivo de datos llamado "
                    f"«{elegida_ruta}». No se ha cargado nada.",
                )
        elif len(datos_entradas) > 1:
            rutas = [e.filename.replace("\\", "/") for e in datos_entradas]
            raise EleccionNecesariaError(
                f"No se ha podido leer el archivo «{nombre}»: el ZIP trae "
                f"{len(rutas)} archivos de datos y hay que elegir cuáles "
                "cargar. No se ha cargado nada.",
                {
                    "tipo": "zip",
                    "titulo": "El ZIP trae varios archivos: elige cuáles cargar",
                    "opciones": rutas,
                },
            )
        else:
            elegida = datos_entradas[0]
        ruta_elegida = elegida.filename.replace("\\", "/")
        datos = _leer_entrada_zip(nombre, paquete, elegida)
    from .formatos import leer_archivo_con_avisos

    columnas, filas, avisos = leer_archivo_con_avisos(Path(ruta_elegida).name, datos, opciones)
    avisos_zip = [f"Se ha cargado «{ruta_elegida}» de dentro del ZIP."]
    if ignoradas_ruta:
        avisos_zip.append(
            f"Se han ignorado {ignoradas_ruta} rutas del ZIP que apuntaban "
            "fuera de él, por seguridad."
        )
    if ignoradas_otras:
        avisos_zip.append(
            f"El ZIP traía {ignoradas_otras} archivos que no son datos "
            "admitidos y no se han cargado."
        )
    return columnas, filas, [*avisos_zip, *avisos]


def _leer_sqlite(
    nombre: str, contenido: bytes, opciones: dict | None
) -> tuple[list[str], list[dict], list[str]]:
    """Lee una tabla de un archivo SQLite arrastrado, en solo lectura.

    Se deserializa en memoria (``sqlite3`` de la stdlib): no se toca el
    archivo del usuario ni se ejecuta SQL que venga dentro (solo se
    listan tablas y se lee la elegida con consultas propias). Con varias
    tablas se pide elegir (tipo ``sqlite``; respuesta en
    ``opciones["tabla_sqlite"]``); las vistas no se cargan y se avisa.
    Un BLOB llega como texto si es UTF-8 y si no en hexadecimal «0x…»,
    avisado.
    """
    if not contenido.startswith(b"SQLite format 3\x00"):
        raise _error_lectura(
            nombre,
            "no es un archivo SQLite válido. Comprueba que es un .sqlite, "
            ".db o .sqlite3 y vuelve a subirlo.",
        )
    conexion = sqlite3.connect(":memory:")
    try:
        conexion.deserialize(contenido)
        conexion.execute("PRAGMA query_only = ON")
        # Una columna generada con zeroblob() no debe expandir una
        # celda sin tope: límite de longitud y de columnas de SQLite.
        if hasattr(conexion, "setlimit"):
            conexion.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 10_000_000)
            conexion.setlimit(sqlite3.SQLITE_LIMIT_COLUMN, MAX_COLUMNAS)
        conexion.text_factory = bytes
        tablas = [
            fila[0].decode("utf-8", errors="replace")
            for fila in conexion.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' "
                "AND name NOT LIKE 'sqlite_%' ORDER BY name"
            )
        ]
        vistas = conexion.execute(
            "SELECT COUNT(*) FROM sqlite_master WHERE type = 'view'"
        ).fetchone()[0]
        if not tablas:
            raise _error_lectura(nombre, "la base de datos SQLite no trae ninguna tabla.")
        elegida = (opciones or {}).get("tabla_sqlite")
        if elegida is not None and elegida not in tablas:
            raise _error_eleccion_ausente(
                nombre,
                f"la base de datos no trae una tabla llamada «{elegida}»; "
                f"las que trae son: {', '.join('«' + t + '»' for t in tablas)}. "
                "No se ha cargado nada.",
            )
        if elegida is None and len(tablas) > 1:
            raise EleccionNecesariaError(
                f"No se ha podido leer el archivo «{nombre}»: la base de "
                f"datos trae {len(tablas)} tablas y hay que elegir cuáles "
                "cargar. No se ha cargado nada.",
                {
                    "tipo": "sqlite",
                    "titulo": "La base de datos trae varias tablas: elige cuáles cargar",
                    "opciones": tablas,
                },
            )
        tabla = elegida or tablas[0]
        citada = '"' + tabla.replace('"', '""') + '"'
        total = conexion.execute(f"SELECT COUNT(*) FROM {citada}").fetchone()[0]
        if total > MAX_FILAS:
            raise _error_lectura(
                nombre,
                f"la tabla «{tabla}» tiene más de 2.000.000 de filas, el "
                "máximo. No se ha cargado nada.",
            )
        # typeof() por columna: con text_factory=bytes el texto y el
        # BLOB llegan los dos como bytes y todo el texto se contaba
        # como «valor binario que era texto» (aviso falso). Solo el
        # BLOB de verdad se cuenta como binario.
        nombres_crudos = [
            fila_pragma[1]
            for fila_pragma in conexion.execute(f"PRAGMA table_xinfo({citada})")
            if len(fila_pragma) < 7 or fila_pragma[6] != 1
        ]
        nombres: list[str] = []
        nombres_validos = bool(nombres_crudos)
        for nombre_crudo in nombres_crudos:
            if isinstance(nombre_crudo, bytes):
                try:
                    nombres.append(nombre_crudo.decode("utf-8"))
                except UnicodeDecodeError:
                    nombres_validos = False
                    nombres.append(nombre_crudo.decode("utf-8", errors="replace"))
            else:
                nombres.append(str(nombre_crudo))
        contador: dict = {}
        crudas: list[dict] = []
        if nombres_validos:
            seleccion = ", ".join(
                f'"{nombre.replace(chr(34), chr(34) * 2)}", '
                f'typeof("{nombre.replace(chr(34), chr(34) * 2)}")'
                for nombre in nombres
            )
            cursor = conexion.execute(f"SELECT {seleccion} FROM {citada}")
            for fila in cursor:
                registro: dict[str, Valor] = {}
                for indice, clave in enumerate(nombres):
                    valor = fila[indice * 2]
                    tipo_valor = fila[indice * 2 + 1]
                    if isinstance(tipo_valor, bytes):
                        tipo_valor = tipo_valor.decode("ascii", errors="replace")
                    if isinstance(valor, bytes) and tipo_valor == "text":
                        try:
                            registro[clave] = valor.decode("utf-8")
                        except UnicodeDecodeError:
                            _contar(contador, "texto_no_utf8")
                            registro[clave] = "0x" + valor.hex()
                    elif isinstance(valor, bytes):
                        registro[clave] = _valor_celda(valor, contador)
                    elif isinstance(valor, float) and not math.isfinite(valor):
                        # Infinito REAL: como texto «inf» y avisado,
                        # igual que en el resto de llegadas; como
                        # float se fundía con un número calculable.
                        _contar(contador, "no_finito")
                        registro[clave] = str(valor)
                    else:
                        registro[clave] = valor
                crudas.append(registro)
        else:
            cursor = conexion.execute(f"SELECT * FROM {citada}")
            for fila in cursor:
                registro = {}
                for clave, valor in zip(nombres, fila, strict=True):
                    if isinstance(valor, bytes):
                        registro[clave] = _valor_celda(valor, contador)
                    elif isinstance(valor, float) and not math.isfinite(valor):
                        _contar(contador, "no_finito")
                        registro[clave] = str(valor)
                    else:
                        registro[clave] = valor
                crudas.append(registro)
    except EleccionNecesariaError:
        raise
    except ValueError:
        raise
    except sqlite3.Error:
        raise _error_lectura(
            nombre,
            "la base de datos SQLite está dañada o no se ha podido leer. No se ha cargado nada.",
        ) from None
    finally:
        conexion.close()
    avisos = [f"Se ha cargado la tabla «{tabla}» de la base de datos SQLite."]
    if vistas:
        avisos.append(
            f"La base de datos trae {vistas} "
            + ("vista que no se ha cargado" if vistas == 1 else "vistas que no se han cargado")
            + ": solo se cargan tablas."
        )
    _avisos_contador(contador, avisos)
    columnas = _nombres_unicos(nombres, avisos)
    renombre = dict(zip(nombres, columnas, strict=True))
    filas = [{renombre[clave]: fila[clave] for clave in nombres} for fila in crudas]
    return columnas, filas, avisos


def _decimal_bc3(texto: str) -> Decimal | None:
    """Decimal de un campo BC3 (punto decimal) o None si no es número."""
    texto = texto.strip()
    if not texto:
        return None
    if len(texto) > 40:
        return None
    try:
        valor = Decimal(texto)
    except Exception:
        return None
    if not valor.is_finite() or abs(valor.adjusted()) > 18:
        return None
    return valor


def _texto_decimal(valor: Decimal) -> str:
    """Decimal sin ceros de relleno, con punto, tal como viaja en BC3."""
    texto = format(valor.normalize(), "f")
    return "0" if texto in ("-0", "") else texto


def _leer_bc3(nombre: str, contenido: bytes) -> tuple[list[str], list[dict], list[str]]:
    """Lee un BC3 (FIEBDC-3) de presupuestos y bases de precios.

    Una fila por aparición de cada concepto en una descomposición
    (``~D``/``~Y``) y una por concepto que no cuelga de ninguno: obra
    (código ``##``), capítulos (``#``), partidas y componentes, con
    código, padre, nivel, tipo, unidad, resumen, descripción larga
    (``~T``), cantidad (factor × rendimiento), precio (``~C``),
    importe (cantidad × precio, exacto con Decimal), medición total
    (``~M``/``~N``) y fecha del precio tal cual (DDMMAA).

    Límites declarados en los avisos: los coeficientes ``~K`` (costes
    indirectos, gastos generales, beneficio, IVA) no se aplican, así
    que el importe es cantidad × precio sin recargos; de varios
    precios alternativos se carga el primero; pliegos, gráficos,
    paramétricos y demás registros no se cargan y se cuentan. No se
    suman niveles: filtrar por «nivel» antes de totalizar.
    """
    # Codificación: UTF-8 si lo es; si no, la declarada en ~V (ANSI =
    # Windows cp1252, 850/437 = MS-DOS), con cp1252 por defecto.
    try:
        texto = contenido.decode("utf-8-sig")
    except UnicodeDecodeError:
        cabecera = contenido[:4000].decode("latin-1", "ignore").upper()
        codificacion = (
            "cp850" if "|850" in cabecera else "cp437" if "|437" in cabecera else "cp1252"
        )
        texto = contenido.decode(codificacion, "replace")
    if "~C" not in texto:
        raise _error_lectura(
            nombre,
            "no parece un BC3 de construcción válido: no trae conceptos "
            "(registros ~C). Revisa el archivo o expórtalo otra vez desde "
            "tu programa de presupuestos. No se ha cargado nada.",
        )
    conceptos: dict[str, dict] = {}
    alias: dict[str, str] = {}
    hijos: dict[str, list[tuple[str, str, str]]] = {}
    mediciones: dict[tuple[str, str], str] = {}
    ignorados: dict[str, int] = {}
    avisos: list[str] = []
    precios_alternativos = 0
    hay_coeficientes = False
    # Registros repetidos: nada se pisa en silencio. Las
    # descomposiciones ~D del mismo padre se acumulan (antes la
    # segunda borraba las partidas de la primera); en conceptos,
    # textos y mediciones repetidos manda el último valor y se avisa.
    conceptos_vistos: set[str] = set()
    repetidos: dict[str, int] = {}
    codigos_repetidos: list[str] = []
    incompletos: list[str] = []
    no_numericos: list[str] = []
    codigos_con_texto: list[str] = []

    def _repetido(que: str, codigo: str) -> None:
        repetidos[que] = repetidos.get(que, 0) + 1
        if codigo and codigo not in codigos_repetidos:
            codigos_repetidos.append(codigo)

    def clave(codigo: str) -> str:
        return codigo.strip().rstrip("#")

    for registro in texto.split("~")[1:]:
        registro = registro.strip("\r\n\x1a")
        if not registro:
            continue
        campos = registro.split("|")
        tipo_registro = campos[0].strip()[:1].upper()
        campos = [campo.strip() for campo in campos[1:]]
        while campos and campos[-1] == "":
            campos.pop()
        if tipo_registro == "V":
            version = campos[1].split("\\")[0] if len(campos) > 1 else ""
            programa = campos[2] if len(campos) > 2 else ""
            detalle = " · ".join(parte for parte in (version, programa) if parte)
            if detalle:
                avisos.append(f"Archivo BC3: {detalle}.")
        elif tipo_registro == "K":
            hay_coeficientes = True
        elif tipo_registro == "C" and campos:
            codigos = [c.strip() for c in campos[0].split("\\") if c.strip()]
            if not codigos:
                continue
            codigo = codigos[0]
            if clave(codigo) in conceptos_vistos:
                _repetido("conceptos", codigo)
            conceptos_vistos.add(clave(codigo))
            concepto = conceptos.setdefault(clave(codigo), {"codigo": codigo})
            concepto["codigo"] = codigo
            for sinonimo in codigos:
                if alias.get(clave(sinonimo), clave(codigo)) != clave(codigo):
                    _repetido("alias", sinonimo)
                alias[clave(sinonimo)] = clave(codigo)
            if len(campos) > 1 and campos[1]:
                concepto["unidad"] = campos[1]
            if len(campos) > 2 and campos[2]:
                concepto["resumen"] = campos[2]
            if len(campos) < 4:
                incompletos.append(f"~C {codigo}")
            if len(campos) > 3 and campos[3]:
                precios = [p.strip() for p in campos[3].split("\\") if p.strip()]
                if precios:
                    concepto["precio"] = precios[0]
                    if _decimal_bc3(precios[0]) is None:
                        no_numericos.append(f"precio de {codigo} («{precios[0]}»)")
                    precios_alternativos += max(0, len(precios) - 1)
            if len(campos) > 4 and campos[4]:
                concepto["fecha_precio"] = campos[4].split("\\")[0].strip()
            if len(campos) > 5 and campos[5]:
                concepto["tipo_codigo"] = campos[5].split("\\")[0].strip()
        elif tipo_registro == "T":
            if len(campos) <= 1 or not "|".join(campos[1:]).strip():
                incompletos.append(f"~T {campos[0] if campos else ''}".strip())
                continue
            codigos_con_texto.append(campos[0])
            destino = conceptos.setdefault(clave(campos[0]), {"codigo": campos[0]})
            descripcion = "|".join(campos[1:]).strip()
            if destino.get("descripcion") and destino["descripcion"] != descripcion:
                _repetido("textos", campos[0])
            destino["descripcion"] = descripcion
        elif tipo_registro in ("D", "Y"):
            if len(campos) <= 1 or not campos[1]:
                incompletos.append(f"~{tipo_registro} {campos[0] if campos else ''}".strip())
                continue
            padre = clave(campos[0])
            partes = [parte.strip() for parte in campos[1].split("\\")]
            while partes and partes[-1] == "":
                partes.pop()
            lineas = []
            for i in range(0, len(partes), 3):
                trozo = partes[i : i + 3]
                if not trozo or not trozo[0]:
                    continue
                if len(trozo) < 3 or not trozo[2]:
                    incompletos.append(f"~{tipo_registro} {campos[0]}→{trozo[0]}")
                    trozo = [*trozo, "", ""][:3]
                lineas.append((trozo[0], trozo[1], trozo[2]))
            if tipo_registro == "D" and padre in hijos:
                _repetido("descomposiciones", campos[0])
            hijos.setdefault(padre, []).extend(lineas)
        elif tipo_registro in ("M", "N"):
            if len(campos) <= 2 or not campos[2]:
                incompletos.append(f"~{tipo_registro} {campos[0] if campos else ''}".strip())
                continue
            if _decimal_bc3(campos[2]) is None:
                no_numericos.append(f"medición de {campos[0]} («{campos[2]}»)")
            codigos = [c.strip() for c in campos[0].split("\\") if c.strip()]
            if len(codigos) >= 2:
                clave_medicion = (clave(codigos[0]), clave(codigos[1]))
            elif codigos:
                clave_medicion = ("", clave(codigos[0]))
            else:
                clave_medicion = None
            if clave_medicion is not None:
                if clave_medicion in mediciones and mediciones[clave_medicion] != campos[2]:
                    _repetido("mediciones", codigos[-1])
                mediciones[clave_medicion] = campos[2]
        elif tipo_registro in ("C", "V", "K"):
            incompletos.append(f"~{tipo_registro}")
        elif tipo_registro:
            ignorados[tipo_registro] = ignorados.get(tipo_registro, 0) + 1
    if not conceptos:
        raise _error_lectura(
            nombre, "el BC3 viene sin conceptos que cargar. No se ha cargado nada."
        )
    tipos = {"1": "mano de obra", "2": "maquinaria y medios auxiliares", "3": "material"}

    def fila(clave_concepto: str, padre: str, factor: str, rendimiento: str) -> dict:
        concepto = conceptos.get(clave_concepto, {"codigo": clave_concepto})
        codigo = concepto.get("codigo", clave_concepto)
        if codigo.endswith("##"):
            nivel = "obra"
        elif codigo.endswith("#"):
            nivel = "capítulo"
        elif concepto.get("tipo_codigo") in tipos:
            nivel = "componente"
        elif padre and conceptos.get(padre, {}).get("codigo", "").endswith("#"):
            nivel = "partida"
        elif padre:
            nivel = "componente"
        else:
            nivel = "concepto"
        cantidad = None
        if rendimiento:
            factor_decimal = _decimal_bc3(factor) if factor else Decimal(1)
            rendimiento_decimal = _decimal_bc3(rendimiento)
            if factor and factor_decimal is None:
                factores_invalidos.append(factor)
            elif rendimiento_decimal is None:
                no_numericos.append(f"rendimiento de {codigo} («{rendimiento}»)")
            else:
                cantidad = factor_decimal * rendimiento_decimal
        precio = _decimal_bc3(concepto.get("precio", ""))
        importe = ""
        if cantidad is not None and precio is not None and "%" not in codigo and "&" not in codigo:
            try:
                importe = format(
                    (cantidad * precio).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
                    "f",
                )
            except Exception:
                no_numericos.append(f"importe de {codigo} (demasiado grande)")
        return {
            "codigo": codigo,
            "codigo_padre": conceptos.get(padre, {}).get("codigo", padre),
            "padre": conceptos.get(padre, {}).get("resumen", ""),
            "nivel": nivel,
            "tipo": tipos.get(concepto.get("tipo_codigo", ""), "sin clasificar"),
            "unidad": concepto.get("unidad", ""),
            "resumen": concepto.get("resumen", ""),
            "descripcion": concepto.get("descripcion", ""),
            "cantidad": _texto_decimal(cantidad) if cantidad is not None else "",
            "precio": concepto.get("precio", ""),
            "importe": importe,
            "medicion_total": mediciones.get((padre, clave_concepto), ""),
            "fecha_precio": concepto.get("fecha_precio", ""),
        }

    # Alias también en padre y medición: referenciar por el sinónimo
    # dejaba la medición sin casa y el padre como fantasma.
    mediciones = {
        (alias.get(padre_m, padre_m), alias.get(hijo_m, hijo_m)): valor_m
        for (padre_m, hijo_m), valor_m in mediciones.items()
    }
    filas: list[dict] = []
    factores_invalidos: list[str] = []
    con_padre: set[str] = set()
    casas_medicion: set[tuple[str, str]] = set()
    fantasmas: list[str] = []

    def _fantasma(codigo: str) -> None:
        if codigo and codigo not in fantasmas:
            fantasmas.append(codigo)

    for padre_crudo, lineas in hijos.items():
        padre = alias.get(padre_crudo, padre_crudo)
        if padre not in conceptos_vistos:
            _fantasma(conceptos.get(padre, {}).get("codigo", padre_crudo))
        for codigo_hijo, factor, rendimiento in lineas:
            clave_hijo = alias.get(clave(codigo_hijo), clave(codigo_hijo))
            if clave_hijo not in conceptos_vistos:
                _fantasma(codigo_hijo)
            con_padre.add(clave_hijo)
            casas_medicion.add((padre, clave_hijo))
            filas.append(fila(clave_hijo, padre, factor, rendimiento))
    for clave_concepto in conceptos:
        if clave_concepto not in con_padre:
            casas_medicion.add(("", clave_concepto))
            filas.append(fila(clave_concepto, "", "", ""))
    for codigo_texto in codigos_con_texto:
        if alias.get(clave(codigo_texto), clave(codigo_texto)) not in conceptos_vistos:
            _fantasma(codigo_texto)
    mediciones_sin_casa = [clave_m for clave_m in mediciones if clave_m not in casas_medicion]
    # Ciclos en la descomposición (A contiene a B y B contiene a A, o
    # un concepto que se contiene a sí mismo): las filas llegan, pero
    # el presupuesto no tiene fondo y cualquier total por niveles se
    # muerde la cola; se declara con sus códigos, no se calla.
    grafo_bc3: dict[str, list[str]] = {}
    for padre_crudo, lineas in hijos.items():
        padre_grafo = alias.get(padre_crudo, padre_crudo)
        for codigo_hijo, _factor, _rendimiento in lineas:
            grafo_bc3.setdefault(padre_grafo, []).append(
                alias.get(clave(codigo_hijo), clave(codigo_hijo))
            )
    ciclos_bc3: list[list[str]] = []
    estado_bc3: dict[str, int] = {}
    pila_bc3: list[str] = []

    def _visitar_bc3(nodo: str) -> None:
        estado_bc3[nodo] = 1
        pila_bc3.append(nodo)
        for siguiente in grafo_bc3.get(nodo, []):
            if estado_bc3.get(siguiente, 0) == 1:
                ciclo = pila_bc3[pila_bc3.index(siguiente) :]
                if ciclo not in ciclos_bc3:
                    ciclos_bc3.append(ciclo)
            elif estado_bc3.get(siguiente, 0) == 0:
                _visitar_bc3(siguiente)
        pila_bc3.pop()
        estado_bc3[nodo] = 2

    for nodo_bc3 in list(grafo_bc3):
        if estado_bc3.get(nodo_bc3, 0) == 0:
            _visitar_bc3(nodo_bc3)
    if len(filas) > MAX_FILAS:
        raise _error_lectura(
            nombre, "tiene más de 2.000.000 de filas, el máximo. No se ha cargado nada."
        )
    avisos.append(
        "BC3 cargado por niveles (obra, capítulo, partida, componente): "
        "no sumes el importe de todos los niveles a la vez, porque los "
        "capítulos ya incluyen sus partidas; filtra por «nivel»."
    )
    if hay_coeficientes:
        avisos.append(
            "El importe es cantidad × precio, sin aplicar los coeficientes "
            "del archivo (costes indirectos, gastos generales, beneficio "
            "ni IVA)."
        )
    if incompletos:
        avisos.append(
            f"Hay {len(incompletos)} registros BC3 incompletos "
            f"({', '.join(incompletos[:10])}): les faltan campos y lo que "
            "falta queda en blanco, sin inventarlo. Revisa el archivo en "
            "tu programa de presupuestos."
        )
    if no_numericos:
        avisos.append(
            f"Hay {len(no_numericos)} valores BC3 que no son un número "
            f"({'; '.join(no_numericos[:10])}): su cantidad, medición o "
            "importe queda en blanco o tal cual venía, sin convertirlo a cero."
        )
    if factores_invalidos:
        avisos.append(
            f"Hay {len(factores_invalidos)} factores de descomposición BC3 "
            "que no son un número: su cantidad e importe quedan en blanco, "
            "no se ha inventado un factor 1."
        )
    if precios_alternativos:
        avisos.append(
            f"Hay {precios_alternativos} precios alternativos (otras épocas "
            "o ámbitos) que no se han cargado: se ha cargado el primer "
            "precio de cada concepto."
        )
    if repetidos:
        detalle_repetidos = ", ".join(
            f"{que} ({cuenta})" for que, cuenta in sorted(repetidos.items())
        )
        codigos_texto = (
            f" Códigos afectados: {', '.join(codigos_repetidos[:10])}." if codigos_repetidos else ""
        )
        avisos.append(
            f"Hay registros BC3 repetidos ({detalle_repetidos}): las "
            "descomposiciones repetidas del mismo padre se han acumulado "
            "sin perder partidas, y en conceptos, textos, alias y "
            "mediciones repetidos se ha cargado el último valor de cada "
            f"campo.{codigos_texto} Revisa el archivo si no esperabas "
            "repetidos."
        )
    if fantasmas:
        avisos.append(
            f"Hay {len(fantasmas)} referencias BC3 a conceptos que el "
            f"archivo no define con ~C ({', '.join(fantasmas[:10])}): "
            "llegan como filas con lo que se sabe de ellas (código y "
            "cantidad o descripción) y el resto en blanco, sin "
            "inventar precio ni resumen. Revisa el archivo en tu "
            "programa de presupuestos."
        )
    if mediciones_sin_casa:
        detalle_mediciones = ", ".join(
            "\\".join(parte for parte in clave_m if parte) or "sin código"
            for clave_m in mediciones_sin_casa[:10]
        )
        avisos.append(
            f"Hay {len(mediciones_sin_casa)} mediciones BC3 que no "
            f"encajan en ninguna fila cargada ({detalle_mediciones}): "
            "no se han cargado, porque su concepto no cuelga de ese "
            "padre en la descomposición. Revisa el archivo en tu "
            "programa de presupuestos."
        )
    if ciclos_bc3:
        detalle_ciclos = "; ".join(
            " → ".join(
                conceptos.get(clave_ciclo, {}).get("codigo", clave_ciclo)
                for clave_ciclo in [*ciclo, ciclo[0]]
            )
            for ciclo in ciclos_bc3[:5]
        )
        avisos.append(
            "Hay un ciclo en las descomposiciones BC3 "
            f"({detalle_ciclos}): un concepto se contiene a sí mismo "
            "directa o indirectamente, así que el presupuesto no "
            "tiene fondo y un total por niveles se mordería la cola. "
            "Las filas han llegado tal cual; revisa el archivo en tu "
            "programa de presupuestos."
        )
    if ignorados:
        detalle = ", ".join(f"~{letra} ({cuenta})" for letra, cuenta in sorted(ignorados.items()))
        avisos.append(
            f"Registros BC3 no cargados (pliegos, gráficos, paramétricos u otros): {detalle}."
        )
    columnas = list(filas[0])
    return columnas, filas, avisos


