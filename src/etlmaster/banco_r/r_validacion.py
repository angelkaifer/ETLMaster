"""Control del código R tocado y errores de R en lenguaje llano."""

import re

# podría buscar un camino no previsto en su propio equipo (es el R de la
# persona, como en RStudio). Por eso el código tocado va marcado, solo
# corre con su clic y nunca viene ejecutado de un archivo o componente.

MAX_CODIGO_R_EDITADO = 20_000
MAX_FILAS_RESULTADO_R = 100_000
MAX_COLUMNAS_RESULTADO_R = 200

_FUNCIONES_R_PROHIBIDAS = frozenset(
    {
        "system",
        "system2",
        "shell",
        "shell.exec",
        "pipe",
        "fifo",
        "file",
        "url",
        "gzfile",
        "bzfile",
        "xzfile",
        "unz",
        "socketConnection",
        "download.file",
        "read.csv",
        "read.csv2",
        "read.table",
        "read.delim",
        "read.delim2",
        "read.fwf",
        "readRDS",
        "readLines",
        "readBin",
        "readChar",
        "scan",
        "write.csv",
        "write.csv2",
        "write.table",
        "saveRDS",
        "save",
        "save.image",
        "load",
        "source",
        "sys.source",
        "library",
        "require",
        "requireNamespace",
        "loadNamespace",
        "install.packages",
        "remove.packages",
        "update.packages",
        "setwd",
        "getwd",
        "list.files",
        "list.dirs",
        "dir",
        "file.exists",
        "file.remove",
        "file.create",
        "file.rename",
        "file.copy",
        "file.append",
        "file.symlink",
        "file.link",
        "dir.create",
        "unlink",
        "tempfile",
        "tempdir",
        "path.expand",
        "normalizePath",
        "eval",
        "evalq",
        "parse",
        "get",
        "get0",
        "mget",
        "assign",
        "do.call",
        "match.fun",
        "environment",
        "parent.frame",
        "parent.env",
        "globalenv",
        "baseenv",
        "emptyenv",
        "new.env",
        "attach",
        "detach",
        "options",
        "sink",
        "quit",
        "q",
        "dyn.load",
        "dyn.unload",
        ".Internal",
        ".Call",
        ".External",
        ".Fortran",
        ".Primitive",
        "serialize",
        "unserialize",
        "pdf",
        "png",
        "jpeg",
        "tiff",
        "bmp",
        "svg",
        "postscript",
        "dev.off",
        "dev.new",
        "x11",
        "windows",
        "quartz",
        "data",
        "help",
        "example",
        "demo",
        "vignette",
        "browseURL",
        "edit",
        "fix",
        "browser",
        "debug",
        "trace",
        "setTimeLimit",
        "Sys.setenv",
        "Sys.getenv",
        "Sys.unsetenv",
        "Sys.chmod",
        "Sys.umask",
        "Sys.sleep",
        "system.file",
        "R.home",
        "connections",
        "showConnections",
        "closeAllConnections",
        "writeLines",
        "writeBin",
        "writeChar",
        "cat",
        "print",
        "message",
        "warning",
        "stop",
        "readline",
        "menu",
        "choose.files",
        "choose.dir",
        "file.choose",
        "getExportedValue",
        # Quitar la tapa del entorno o llegar a otro entorno desharía
        # la frontera: también prohibido.
        "rm",
        "remove",
        "getNamespace",
        ".getNamespace",
        "asNamespace",
        "as.environment",
        "pos.to.env",
        "topenv",
        "sys.frame",
        "sys.call",
        "sys.function",
        "sys.parent",
        "eval.parent",
        "unlockBinding",
        "lockBinding",
        "makeActiveBinding",
        "activeBindingFunction",
        "textConnection",
        "rawConnection",
        "gzcon",
        "socketAccept",
        "serverSocket",
        "getLoadedDLLs",
        "getDLLRegisteredRoutines",
        "dynGet",
        "getFromNamespace",
        "getNativeSymbolInfo",
        "loadedNamespaces",
        "search",
        "searchpaths",
        "find.package",
        "packageVersion",
        "sessionInfo",
        "capabilities",
        "extSoftVersion",
        "commandArgs",
        "Sys.info",
        "Sys.getpid",
        "Sys.time",
        "Sys.Date",
        "Sys.which",
        "stdin",
        "stdout",
        "stderr",
        "getConnection",
        "open",
        "close",
        "readRenviron",
        "R.Version",
        ".libPaths",
        "installed.packages",
        "available.packages",
        "getOption",
        "formals",
        "body",
        "sys.parents",
        "sys.nframe",
        "match.call",
        "deparse",
        "dump",
        "savehistory",
        "loadhistory",
        "timestamp",
        "alarm",
        "setSessionTimeLimit",
        "proc.time",
        "system.time",
        "gc",
        "memory.size",
        "memory.limit",
        "object.size",
        "tracemem",
        "retracemem",
        "untracemem",
        "refcnt",
        "inspect",
    }
)
# Escapes que la denylist anterior no veía:
# getAnywhere localizaba «system» en cualquier namespace, cat/dput/
# write.dcf escribían archivos, read.dcf leía /etc/passwd, Sys.glob y
# file.info exploraban el disco, str2lang construía llamadas y
# sys.status llegaba a los marcos del envoltorio. Se prohíben por
# nombre y, en validar_codigo_r_editado, por prefijo entero
# (Sys.*, file.*, read.*, write.*, sys.*, dev.*).
_FUNCIONES_R_PROHIBIDAS = _FUNCIONES_R_PROHIBIDAS | frozenset(
    {
        "getAnywhere",
        "read.dcf",
        "write.dcf",
        "dput",
        "Sys.glob",
        "file.info",
        "str2lang",
        "str2expression",
        "sys.status",
        "sys.calls",
        "sys.frames",
        "apropos",
        "find",
        "objects",
        "ls",
        "ls.str",
        "exists",
        "quote",
        "call",
        "as.call",
        "as.name",
        "as.symbol",
        "substitute",
        "expression",
        "namespaceExport",
        "namespaceImport",
        "namespaceImportFrom",
        "namespaceImportClasses",
        "namespaceImportMethods",
        "list2env",
        "getExportedValue",
        "library.dynam",
        ".dynLibs",
        ".External2",
        ".Call.graphics",
        ".External.graphics",
        ".Traceback",
        ".Last",
        ".First",
        "file.edit",
        "file.show",
        "file.access",
        "file_test",
        "Sys.readlink",
        "Sys.setFileTime",
        "Sys.getlocale",
        "Sys.setlocale",
        "Sys.timezone",
        "download",
        "contrib.url",
        "setRepositories",
        "chooseCRANmirror",
        "old.packages",
        "new.packages",
        "flush.connection",
        "seek",
        "truncate",
        "pushBack",
        "clipboard",
        "recover",
        "dump.frames",
        "traceback",
        "untrace",
        "data.entry",
        "xedit",
        "citation",
        "help.search",
        "RShowDoc",
        "news",
        # Dispositivos gráficos y archivos comprimidos: escriben en
        # disco igual que pdf/png (ya prohibidos) y tar/zip empaquetan.
        "capture.output",
        "bitmap",
        "dev2bitmap",
        "cairo_pdf",
        "cairo_ps",
        "savePlot",
        "recordPlot",
        "replayPlot",
        "X11",
        "win.metafile",
        "pictex",
        "setEPS",
        "tar",
        "untar",
        "zip",
        "unzip",
        "zstdfile",
        # Red, disco, namespace y ejecución diferida que la lista no
        # veía: curlGetHeaders y make.socket abren
        # red, dir.exists explora el disco, assignInNamespace toca
        # otro namespace, Rprof escribe un archivo de perfil, el
        # portapapeles y los diálogos salen del proceso, y
        # reg.finalizer/setHook/addTaskCallback dejan código para
        # después.
        "curlGetHeaders",
        "make.socket",
        "close.socket",
        "socketSelect",
        "dir.exists",
        "assignInNamespace",
        "assignInMyNamespace",
        "attachNamespace",
        "reg.finalizer",
        "setHook",
        "getHook",
        "addTaskCallback",
        "removeTaskCallback",
        "getTaskCallbackNames",
        "Rprof",
        "Rprofmem",
        "memory.profile",
        "readClipboard",
        "writeClipboard",
        "getClipboardFormats",
        "winDialog",
        "winMenuAdd",
        "msgWindow",
        "bringToTop",
        "history",
        "fixInNamespace",
        "debugonce",
        "undebug",
        "isdebugged",
        "debuggingState",
        "registerS3method",
        "getS3method",
        "flush.console",
    }
)
# stop/message/cat/print no se prohíben al escribir: son inofensivos
# sin archivo (cat con file= sí se rechaza en la validación) y el
# error en llano sale por la pieza. Se retiran de la lista estática
# para no castigar código normal.
_FUNCIONES_R_PROHIBIDAS = _FUNCIONES_R_PROHIBIDAS - {"cat", "print", "message", "warning", "stop"}
_PREFIJOS_R_PROHIBIDOS = ("Sys.", "file.", "read.", "write.", "sys.", "dev.")


def _codigo_r_sin_textos(codigo: str) -> str:
    """Código R sin comentarios ni cadenas, para buscar lo prohibido.

    Una cadena que dice «system» es inofensiva sin eval/get (también
    prohibidos); buscar dentro de cadenas solo daría falsos avisos.
    """
    salida: list[str] = []
    i = 0
    while i < len(codigo):
        caracter = codigo[i]
        # Cadenas crudas de R: r"(...)", r'---[...]---'. Sin tratarlas,
        # una comilla dentro cambiaba la paridad del escáner y lo que
        # venía después (un system(...)) quedaba «dentro de una cadena».
        if (
            caracter in ("r", "R")
            and i + 1 < len(codigo)
            and codigo[i + 1] in ('"', "'")
            and (i == 0 or not (codigo[i - 1].isalnum() or codigo[i - 1] in "._"))
        ):
            comilla = codigo[i + 1]
            j = i + 2
            while j < len(codigo) and codigo[j] == "-":
                j += 1
            apertura = codigo[j] if j < len(codigo) else ""
            cierre = {"(": ")", "[": "]", "{": "}"}.get(apertura)
            if cierre is not None:
                terminador = cierre + codigo[i + 2 : j] + comilla
                fin = codigo.find(terminador, j + 1)
                i = len(codigo) if fin == -1 else fin + len(terminador)
                salida.append('""')
                continue
        if caracter == "#":
            while i < len(codigo) and codigo[i] != "\n":
                i += 1
            continue
        if caracter in ('"', "'"):
            comilla = caracter
            i += 1
            while i < len(codigo):
                if codigo[i] == "\\":
                    i += 2
                    continue
                if codigo[i] == comilla:
                    i += 1
                    break
                i += 1
            salida.append('""')
            continue
        salida.append(caracter)
        i += 1
    return "".join(salida)


PAQUETES_R_GENERADO_PERMITIDOS = frozenset(
    {"stats", "graphics", "survival", "cluster", "rpart", "boot", "MASS", "nnet", "nlme"}
)


def validar_codigo_r_editado(codigo: str, paquetes_permitidos=()) -> None:
    """Control estricto previo del código R tocado, en llano.

    Args:
        codigo: código R escrito por la persona en una pieza.

    Raises:
        ValueError: si pasa el tope o usa archivos, red, sistema,
            paquetes o trucos de evaluación; nombra lo prohibido y el
            camino bueno (datos -> resultado).
    """
    if len(codigo) > MAX_CODIGO_R_EDITADO:
        raise ValueError(
            f"Tu código R pasa de {MAX_CODIGO_R_EDITADO:,} caracteres y no "
            "se ha ejecutado. Acórtalo o vuelve al código generado; el "
            "resto del banco sigue igual."
        )
    limpio = _codigo_r_sin_textos(codigo)
    if "`" in limpio:
        raise ValueError(
            "Tu código R usa comillas invertidas (`...`) y no se ha "
            "ejecutado: con ellas se pueden esconder funciones de sistema. "
            "Escribe el nombre de la función tal cual; entra «datos» y "
            "sale «resultado»."
        )
    if "<<-" in limpio or "->>" in limpio:
        raise ValueError(
            "Tu código R usa asignación hacia fuera (<<- o ->>) y no se ha "
            "ejecutado: la pieza solo recibe «datos» y devuelve "
            "«resultado», sin tocar nada fuera."
        )
    if ":::" in limpio:
        raise ValueError(
            "Tu código R usa «:::» para llegar a lo interno de un paquete "
            "y no se ha ejecutado: solo se permite stats:: y graphics:: "
            "de R base, sin paquetes nuevos ni funciones de sistema "
            "escondidas."
        )
    permitidos = {"stats", "graphics", *paquetes_permitidos}
    sin_permitidos = limpio
    for paquete in permitidos:
        sin_permitidos = sin_permitidos.replace(f"{paquete}::", "")
    if "::" in sin_permitidos:
        raise ValueError(
            "Tu código R usa «::» para llegar a un paquete y no se ha "
            "ejecutado: solo se permite stats:: y graphics:: de R base "
            "(y, en código generado por la app, los paquetes declarados "
            "del catálogo cerrado), sin paquetes nuevos ni funciones de "
            "sistema escondidas."
        )
    # Llamadas y referencias: «f <- scan; f(...)» o «(system)(...)»
    # llegaban a la función sin llamarla por su nombre. Se prohíbe el
    # identificador suelto, salvo nombre de argumento («data = marco»,
    # «q = 1»: prohibirlos rompía el código que la propia app genera
    # para lm/glm/arima) y campo tras «$» o «@» («datos$file» es una
    # columna, no la función file()).
    # cat(..., file = "...") escribe en un archivo: se rechaza solo
    # esa forma; cat a secas sigue valiendo para depurar. Se mira el
    # paréntesis entero, con anidados, no hasta el primer «)».
    cat_con_archivo = False
    for coincidencia in re.finditer(r"\bcat\s*\(", limpio):
        profundidad = 0
        for indice in range(coincidencia.end() - 1, len(limpio)):
            if limpio[indice] == "(":
                profundidad += 1
            elif limpio[indice] == ")":
                profundidad -= 1
                if profundidad == 0:
                    if re.search(r"\bfile\s*=", limpio[coincidencia.end() : indice]):
                        cat_con_archivo = True
                    break
    if cat_con_archivo:
        raise ValueError(
            "Tu código R usa «cat» con «file =» para escribir en un "
            "archivo y no se ha ejecutado: en el banco solo entra una "
            "tabla («datos») y sale una tabla o resultado "
            "(«resultado»), sin archivos, red ni sistema."
        )
    referencias = set()
    for coincidencia in re.finditer(r"[A-Za-z.][A-Za-z0-9._]*", limpio):
        nombre = coincidencia.group(0)
        if nombre not in _FUNCIONES_R_PROHIBIDAS and not nombre.startswith(_PREFIJOS_R_PROHIBIDOS):
            continue
        antes = limpio[: coincidencia.start()].rstrip()
        despues = limpio[coincidencia.end() :].lstrip()
        if antes.endswith(("$", "@")):
            continue
        if despues.startswith("=") and not despues.startswith("=="):
            continue  # nombre de argumento o de elemento de lista
        referencias.add(nombre)
    prohibidas = sorted(referencias)
    if prohibidas:
        lista = ", ".join(f"«{nombre}»" for nombre in prohibidas[:5])
        raise ValueError(
            f"Tu código R usa {lista} y no se ha ejecutado: en el banco "
            "solo entra una tabla («datos») y sale una tabla o resultado "
            "(«resultado»), sin archivos, red ni sistema. Quita eso o "
            "vuelve al código generado; el resto del banco sigue igual."
        )


def _error_r_en_llano(mensaje: str, total_lineas: int | None = None) -> str:
    """Traduce el error crudo de R a llano, conservando su línea.

    El envoltorio antepone «línea N: » al error de ejecución y el
    error de sintaxis de R trae «<text>:N:columna: unexpected …».
    Aquí se dice qué ha pasado en español llano y qué revisar; el
    mensaje crudo en inglés no llega a la persona. Los mensajes que
    ya nacen en llano en el envoltorio (lo tapado, «resultado»…)
    pasan tal cual. Lo no catalogado se dice en genérico llano, sin
    inventar el detalle que no se sabe traducir.
    """
    texto = " ".join(str(mensaje or "").split())
    linea = None
    sintaxis = re.search(r"<text>:(\d+):\d+:\s*(unexpected\b.*)$", texto)
    if sintaxis:
        linea = int(sintaxis.group(1))
        detalle = sintaxis.group(2)
        if "end of input" in detalle:
            cuerpo = (
                "el código se queda sin cerrar: revisa paréntesis, "
                "llaves, corchetes y comillas hasta el final"
            )
        else:
            cuerpo = (
                "hay algo que R no entiende ahí: revisa paréntesis, "
                "comas, comillas y operadores en esa línea y en la anterior"
            )
        if total_lineas:
            linea = max(1, min(linea, total_lineas))
        return f"línea {linea}: {cuerpo}."
    con_linea = re.match(r"línea (\d+):\s*(.*)$", texto)
    if con_linea:
        linea = int(con_linea.group(1))
        texto = con_linea.group(2)
    # «Error in f(x) : detalle» y el punto final no aportan en llano.
    texto = re.sub(r"^Error in .+?\s:\s*", "", texto).rstrip(".")
    if total_lineas and linea is not None:
        linea = max(1, min(linea, total_lineas))
    prefijo = f"línea {linea}: " if linea is not None else ""

    def llano(cuerpo: str) -> str:
        return prefijo + cuerpo.rstrip(".") + "."

    coincidencia = re.fullmatch(
        r"replacement has (\d+) rows?, data has (\d+)(?: rows?)?", texto
    )
    if coincidencia:
        asignadas, filas = (int(coincidencia.group(i)) for i in (1, 2))
        if asignadas == 0:
            return llano(
                f"lo que intentas guardar viene vacío (0 filas) y tu "
                f"tabla tiene {filas} filas; suele pasar al leer una "
                "columna que no existe, porque devuelve vacío: revisa "
                "el nombre de la columna que lees"
            )
        return llano(
            f"lo que intentas guardar trae {asignadas} filas y tu "
            f"tabla tiene {filas}: deben coincidir, o ser un solo "
            "valor que se repite en todas las filas"
        )
    coincidencia = re.fullmatch(r"object '([^']+)' not found", texto)
    if coincidencia:
        return llano(
            f"«{coincidencia.group(1)}» no existe: revisa el nombre "
            "(las columnas se leen con datos$nombre o "
            "resultado$nombre) o créalo antes en otra línea"
        )
    coincidencia = re.fullmatch(r'could not find function "([^"]+)"', texto)
    if coincidencia:
        return llano(
            f"la función «{coincidencia.group(1)}» no existe o no "
            "está disponible en el banco: revisa el nombre"
        )
    coincidencia = re.fullmatch(r"there is no package called '([^']+)'", texto)
    if coincidencia:
        return llano(
            f"el paquete «{coincidencia.group(1)}» no está "
            "disponible en el banco"
        )
    coincidencia = re.fullmatch(
        r'argument "([^"]+)" is missing, with no default', texto
    )
    if coincidencia:
        return llano(
            f"falta el argumento «{coincidencia.group(1)}» en la llamada"
        )
    coincidencia = re.fullmatch(r"unused argument(?:s)? \((.+)\)", texto)
    if coincidencia:
        return llano(
            f"sobra {coincidencia.group(1)} en la llamada: esa "
            "función no lo acepta"
        )
    patrones = (
        (
            r"non-numeric argument to binary operator",
            "intentaste operar con algo que no es un número (texto "
            "o una columna de texto): revisa qué columna usas",
        ),
        (
            r"argument is not numeric or logical.*|"
            r"'x' must be numeric.*|non-numeric argument.*",
            "ahí hace falta un número y lo que llega no lo es: "
            "revisa qué columna usas",
        ),
        (
            r"undefined columns selected",
            "pediste una columna que no existe en la tabla: revisa "
            "el nombre",
        ),
        (
            r"subscript out of bounds",
            "pediste una fila o una columna fuera de la tabla: "
            "revisa el número o el nombre que pides",
        ),
        (
            r"argument \d+ is not a vector|argument is not a vector",
            "lo que pasas no es una columna ni una lista de "
            "valores; suele pasar si el nombre de la columna no "
            "existe: revisa el nombre",
        ),
        (
            r"non-conformable (?:arguments|arrays)",
            "las tablas o listas que combinas no tienen tamaños "
            "que encajen entre sí",
        ),
        (
            r"number of items to replace is not a multiple of "
            r"replacement length|replacement length.*|"
            r"length of '[^']+' \[[0-9]+\] not in.*",
            "los tamaños no encajan: lo que asignas no cabe en las "
            "filas que hay",
        ),
        (
            r"missing value where TRUE/FALSE needed",
            "la condición ha dado vacío: revisa qué comparas, "
            "porque ahí hace falta un sí o un no",
        ),
        (
            r"incorrect number of dimensions",
            "pediste filas o columnas de algo que no es una tabla "
            "con esas dimensiones",
        ),
        (
            r"attempt to apply non-function",
            "intentaste usar como función algo que no lo es: "
            "revisa los paréntesis y los nombres",
        ),
        (
            r"invalid argument type|invalid 'type' \(.+\) of argument|"
            r"cannot coerce type '[^']+' to vector of type '[^']+'|"
            r"invalid subscript type '[^']+'",
            "el tipo de dato no encaja ahí (número, texto o tabla "
            "donde va otra cosa): revisa qué pasas",
        ),
        (
            r"'[^']+' must be a data frame.*|"
            r"argument must be a data frame.*",
            "ahí hace falta una tabla y lo que llega no lo es",
        ),
        (
            r"formal argument \"[^\"]+\" matched by multiple actual arguments",
            "el mismo argumento va dos veces en la llamada: deja "
            "solo uno",
        ),
        (
            r"data are essentially constant.*",
            "todos los valores son iguales, así que ahí no hay "
            "variación que calcular",
        ),
        (
            r"not enough .*observations.*|sample size .*too small.*|"
            r"'x' must have at least \d+ .*",
            "hay menos de 2 filas útiles para ese cálculo",
        ),
        (
            r".*must have the same length.*|"
            r"arguments imply differing number of rows: .*",
            "las listas que combinas no tienen el mismo tamaño: "
            "deben traer las mismas filas",
        ),
    )
    for patron, cuerpo in patrones:
        if re.fullmatch(patron, texto):
            return llano(cuerpo)
    # Lo que ya nace en llano pasa tal cual: el envoltorio, el
    # código generado de las piezas (sus «stop» en español) y el
    # «stop» propio de la persona. Se reconoce por el español; el
    # inglés no catalogado cae al genérico de abajo.
    if re.search(
        r"[áéíóúñ¡¿«»]|\b(?:los|las|una|uno|que|con|para|filas|"
        r"valores|columna|tabla|grupo|menos|todos|puede|revisa)\b",
        texto,
        re.IGNORECASE,
    ) and not re.search(
        r"not found|replacement|unexpected|argument|invalid|missing",
        texto,
        re.IGNORECASE,
    ):
        return llano(texto)
    return llano(
        "R ha detenido el cálculo en esa línea: revisa los nombres "
        "de las columnas, que los tipos encajen (número o texto) y "
        "que los tamaños coincidan"
        if linea is not None
        else "R ha detenido el cálculo: revisa los nombres de las "
        "columnas, que los tipos encajen (número o texto) y que "
        "los tamaños coincidan"
    )

