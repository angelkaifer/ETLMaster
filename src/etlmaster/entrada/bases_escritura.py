"""Bases de datos: escritura de tablas resultado."""


import contextlib
import re
from datetime import date, datetime, time
from decimal import Decimal
from typing import Any
from urllib.parse import parse_qs, quote, quote_plus, urlparse

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

from .bases_lectura import (
    _MOTORES_NOMBRE_INSENSIBLE,
    _MOTORES_PLEGADO_MAYUSCULAS,
    _PATRON_TABLA_NUEVA,
    _SI_NO_COMO_NUMERO,
    _TIPOS_SQL_BASE,
    _TIPOS_SQL_POR_BD,
    _conectar_sybase,
    _exigir_access_en_windows,
    _motor,
    _nombre_reflexion,
    _resolver_tabla_real,
    _tablas_con_motor,
    _url_bd,
    explicar_error_bd,
    tipo_bd,
)


def _tipo_sql(tipo_id: str, tipo_columna: str) -> str:
    """Tipo SQL de una columna del esquema en un tipo de base de datos.

    Args:
        tipo_id: identificador del tipo de base de datos.
        tipo_columna: tipo del esquema guardado (texto, entero, numero,
            fecha, fecha_hora, hora, si_no, email, url).

    Returns:
        Tipo SQL razonable de ese motor; texto si el tipo no se conoce.
    """
    ajustes = _TIPOS_SQL_POR_BD.get(tipo_id, {})
    # Porcentaje se guarda como número en puntos porcentuales (28,5),
    # con el mismo tipo SQL que «numero» en cada motor.
    if tipo_columna in ("porcentaje", "duracion"):
        # Porcentaje en puntos y duración en minutos: números.
        tipo_columna = "numero"
    return ajustes.get(tipo_columna, _TIPOS_SQL_BASE.get(tipo_columna, "TEXT"))


def _clave_canonica_bd(valor: Any, tipo_columna: str) -> tuple | None:
    """Clave de igualdad de un valor de clave, venga de destino o del lote.

    La misma clave escrita de otra manera es la misma fila: destino
    guarda 1 y el lote trae 1.0, el correo cambia de capitalización,
    la fecha vuelve como objeto fecha y el lote la trae en texto ISO,
    el sí/no vuelve como 1. Comparar con ``str()`` no lo veía y la
    actualización insertaba un duplicado en vez de actualizar.
    """
    from etlmaster.dominio.tipos import clave_canonica

    if valor is None or valor == "":
        return None
    if isinstance(valor, datetime):
        valor = (
            valor.date().isoformat()
            if tipo_columna == "fecha" and valor.time() == time(0, 0)
            else valor.isoformat(sep=" ")
        )
    elif isinstance(valor, date | time):
        valor = valor.isoformat()
    elif isinstance(valor, Decimal):
        valor = str(valor)
    elif isinstance(valor, bool) and tipo_columna in (
        "entero",
        "numero",
        "porcentaje",
        "duracion",
    ):
        valor = int(valor)
    elif tipo_columna == "texto" and not isinstance(valor, str):
        valor = str(valor)
    return clave_canonica(valor, tipo_columna)


def _clave_fila_bd(fila: dict, clave: list[str], tipos: dict[str, str]) -> tuple:
    return tuple(
        _clave_canonica_bd(fila.get(nombre), tipos.get(nombre, "texto")) for nombre in clave
    )


# Identificador simple: letra o guión bajo y después letras, números o
# guiones bajos, sin acentos. En los motores que pliegan a mayúsculas
# se escribe sin citar al crear (el motor lo guarda en mayúsculas, como
# cualquier otra herramienta) y citado con su nombre real al escribir
# en una tabla existente.
_PATRON_IDENTIFICADOR_SIMPLE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _citar(tipo_id: str, nombre: str, exacto: bool = False) -> str:
    """Cita un identificador con el carácter de cita de cada motor.

    Args:
        tipo_id: identificador del tipo de base de datos.
        nombre: tabla o columna ya validada.
        exacto: True si ``nombre`` es el nombre real del catálogo de
            una tabla existente en un motor que pliega a mayúsculas:
            va citado tal cual. Sin exacto (tabla o columna nueva) y
            con nombre simple, en esos motores va sin citar para que
            el motor lo guarde en mayúsculas como todo lo demás.

    Returns:
        Identificador listo para el SQL, con la cita interior escapada.
    """
    if tipo_id in ("mysql", "mariadb"):
        return "`" + nombre.replace("`", "``") + "`"
    if tipo_id in ("sqlserver", "access"):
        return "[" + nombre.replace("]", "]]") + "]"
    if (
        tipo_id in _MOTORES_PLEGADO_MAYUSCULAS
        and not exacto
        and _PATRON_IDENTIFICADOR_SIMPLE.match(nombre)
    ):
        return nombre
    return '"' + nombre.replace('"', '""') + '"'


def _citar_tabla(tipo_id: str, tabla: str, exacto: bool = False) -> str:
    """Cita el nombre de tabla destino, con esquema si lo lleva.

    Args:
        tipo_id: identificador del tipo de base de datos.
        tabla: nombre validado; en PostgreSQL puede ser esquema.tabla.
        exacto: ver ``_citar``.

    Returns:
        Nombre citado listo para el SQL.
    """
    if tipo_id == "postgres" and "." in tabla:
        esquema, nombre = tabla.split(".", 1)
        return f"{_citar(tipo_id, esquema)}.{_citar(tipo_id, nombre)}"
    return _citar(tipo_id, tabla, exacto=exacto)


def quitar_contrasena(texto: str, contrasena: Any) -> str:
    """Quita la contraseña de un texto antes de mostrarlo.

    Args:
        texto: mensaje que se va a devolver a la persona usuaria.
        contrasena: contraseña usada para conectar, si la hay.

    Returns:
        El texto sin ninguna aparición de la contraseña.
    """
    if contrasena:
        texto = texto.replace(str(contrasena), "***")
        # Los errores de controlador pueden traer la URL con la
        # contraseña codificada: se quita también esa forma.
        texto = texto.replace(quote(str(contrasena), safe=""), "***")
        texto = texto.replace(quote_plus(str(contrasena)), "***")
        texto = texto.replace(quote(str(contrasena), safe="/"), "***")
    return texto


def _valor_para_escribir(valor: Any, tipo_columna: str, tipo_id: str, columna: str) -> Any:
    """Valor listo para escribir según el tipo del esquema guardado.

    El texto va tal cual («20.00» sigue texto si la columna es texto);
    si el esquema dice numero o entero, se escribe como número; fechas
    y horas van como objetos fecha/hora del controlador (en Oracle la
    hora va como texto «HH:MM:SS» y en Access fecha y hora como
    DATETIME); el sí/no va como booleano o como 1/0 según el motor;
    None y el vacío en columnas no de texto van como NULL.

    Args:
        valor: valor de la fila tal cual salió del flujo.
        tipo_columna: tipo del esquema guardado para esa columna.
        tipo_id: identificador del tipo de base de datos destino.
        columna: nombre de la columna, para el mensaje de error.

    Returns:
        Valor parametrizable para el controlador.

    Raises:
        ValueError: en lenguaje llano si el valor no encaja con el tipo
            de su columna; no se ha escrito nada todavía.
    """
    from etlmaster.dominio.tipos import convertir

    if valor is None:
        return None
    try:
        if tipo_columna in ("texto", "email", "url"):
            if isinstance(valor, str):
                return valor
            return convertir(valor, "texto")
        if tipo_columna in ("entero", "numero", "porcentaje", "duracion"):
            numero = convertir(valor, tipo_columna)
            if isinstance(numero, int) and not -(2**63) <= numero < 2**63:
                raise ValueError(
                    "es un entero demasiado grande para una columna de "
                    "base de datos (máximo 19 cifras). Cambia el tipo de "
                    "la columna a texto si es un código, no una cantidad."
                )
            return numero
        if tipo_columna in ("si_no", "booleano"):
            si_no = convertir(valor, "si_no")
            if si_no is None:
                return None
            return int(si_no) if tipo_id in _SI_NO_COMO_NUMERO else bool(si_no)
        if tipo_columna == "fecha":
            texto = convertir(valor, "fecha")
            if texto is None:
                return None
            dia = date.fromisoformat(texto)
            if tipo_id == "access":
                return datetime(dia.year, dia.month, dia.day)
            # SQLite no tiene tipo fecha: se guarda el texto ISO.
            return texto if tipo_id == "sqlite" else dia
        if tipo_columna == "fecha_hora":
            texto = convertir(valor, "fecha_hora")
            if texto is None:
                return None
            # La hora de pared tal cual: sin zona, que varios motores
            # rechazan datetimes con zona en columnas sin zona.
            momento = datetime.fromisoformat(texto).replace(tzinfo=None)
            return momento.isoformat(sep=" ") if tipo_id == "sqlite" else momento
        if tipo_columna == "hora":
            texto = convertir(valor, "hora")
            if texto is None:
                return None
            hora = time.fromisoformat(texto)
            if tipo_id in ("oracle", "sqlite"):
                return hora.isoformat(timespec="seconds")
            if tipo_id == "access":
                return datetime(1899, 12, 30, hora.hour, hora.minute, hora.second)
            return hora
    except ValueError as exc:
        raise ValueError(
            f"El valor «{valor}» de la columna «{columna}» no encaja con su tipo "
            f"({tipo_columna}): {exc} Corrige la fila en el lienzo o cambia el tipo "
            "de la columna; no se ha escrito nada."
        ) from exc
    return valor if isinstance(valor, str) else convertir(valor, "texto")


def _validar_columnas_y_clave(columnas: list[dict], modo: str, clave: list[str]) -> list[str]:
    """Valida modo, esquema y clave antes de tocar la base de datos.

    Args:
        columnas: esquema guardado, lista de {"nombre", "tipo"}.
        modo: insertar o actualizar.
        clave: columnas clave elegidas para actualizar.

    Returns:
        Nombres de columna del esquema, en orden.

    Raises:
        ValueError: en lenguaje llano si el modo no vale, el esquema
            viene vacío o repetido, o la clave falta o no está en él.
    """
    if modo not in ("insertar", "actualizar"):
        raise ValueError("Elige si quieres insertar las filas o actualizar por clave.")
    nombres = [str(columna.get("nombre") or "") for columna in columnas or []]
    if not nombres or any(not nombre.strip() for nombre in nombres):
        raise ValueError("La salida no tiene columnas que exportar. Revisa el flujo.")
    if len(set(nombres)) != len(nombres):
        repetida = next(nombre for nombre in nombres if nombres.count(nombre) > 1)
        raise ValueError(f"La salida tiene la columna «{repetida}» repetida. Revisa el flujo.")
    if modo == "actualizar":
        if not clave:
            raise ValueError(
                "Para actualizar, elige al menos una columna como clave: "
                "es la que dice qué fila de destino corresponde a cada fila de la salida."
            )
        if len(set(clave)) != len(clave):
            raise ValueError("La clave tiene una columna repetida. Déjala una sola vez.")
        for columna_clave in clave:
            if columna_clave not in nombres:
                raise ValueError(
                    f"La clave «{columna_clave}» no está en la salida. "
                    "Elige columnas de su esquema."
                )
    return nombres


def _validar_nombre_tabla_nueva(tipo_id: str, tabla: str) -> None:
    """Exige un nombre seguro cuando la tabla destino aún no existe.

    Args:
        tipo_id: identificador del tipo de base de datos.
        tabla: nombre pedido para la tabla nueva (en PostgreSQL puede
            llevar esquema: esquema.tabla, cada parte segura).

    Raises:
        ValueError: en lenguaje llano si el nombre no es seguro.
    """
    partes = tabla.split(".") if tipo_id == "postgres" else [tabla]
    if len(partes) > 2 or any(
        not _PATRON_TABLA_NUEVA.match(parte) or len(parte) > 128 for parte in partes
    ):
        raise ValueError(
            f"El nombre de tabla «{tabla}» no vale para una tabla nueva: usa letras, "
            "números y guiones bajos, empezando por una letra o un guión bajo "
            "(por ejemplo «clientes_limpios»). Si la tabla ya existe en esa base "
            "de datos, escribe su nombre exacto tal como aparece en la lista."
        )


def _explicar_error_escritura(
    exc: Exception,
    tipo_id: str,
    servidor: str | None,
    puerto: int | None,
    fase: str,
    contrasena: Any,
) -> str:
    """Explica un fallo al exportar en lenguaje llano, sin la contraseña.

    Reutiliza ``explicar_error_bd`` para controlador, red y credenciales;
    los rechazos propios de la escritura (repetidos, obligatorios,
    textos largos) se dicen en llano, y el genérico de conexión pasa a
    decir «escribir» cuando ya se estaba escribiendo.

    Args:
        exc: excepción del controlador o de SQLAlchemy.
        tipo_id: identificador del tipo de base de datos.
        servidor: servidor al que se intentaba llegar, si se conoce.
        puerto: puerto usado, si se conoce.
        fase: conectar o escribir, según dónde falló.
        contrasena: contraseña usada, para quitarla del mensaje.

    Returns:
        Frase lista para mostrar, sin prefijos duplicados.
    """
    bajo = str(exc).lower()
    if any(
        marca in bajo
        for marca in (
            "unique constraint",
            "duplicate entry",
            "violates unique",
            "cannot insert duplicate",
            "duplicate key",
            "violation of unique",
            "primary key constraint",
            "ora-00001",
            "sql0803n",
        )
    ):
        mensaje = (
            "La base de datos ha rechazado alguna fila porque ya existe otra con el "
            "mismo valor en una columna que no admite repetidos. No se han guardado "
            "las filas; revisa los repetidos o exporta actualizando por esa clave."
        )
    elif any(
        marca in bajo
        for marca in (
            "not null constraint",
            "cannot insert the value null",
            "does not allow nulls",
            "column cannot be null",
            "ora-01400",
            "sql0407n",
        )
    ):
        mensaje = (
            "La tabla de destino tiene una columna obligatoria y alguna fila de la "
            "salida la lleva vacía. No se han guardado las filas; completa esos "
            "valores en el lienzo o elige otra tabla."
        )
    elif any(marca in bajo for marca in ("foreign key constraint", "ora-02291", "sql0530n")):
        mensaje = (
            "La base de datos ha rechazado alguna fila porque apunta a un dato que "
            "no existe en otra tabla (clave ajena). No se han guardado las filas."
        )
    elif any(
        marca in bajo
        for marca in (
            "data too long",
            "string or binary data would be truncated",
            "value too long",
            "ora-12899",
            "sql0433n",
        )
    ):
        mensaje = (
            "Algún texto es demasiado largo para su columna en la tabla de destino. "
            "No se han guardado las filas; acorta esos textos en el lienzo o usa "
            "una tabla con columnas más anchas."
        )
    else:
        mensaje = explicar_error_bd(exc, tipo_id, servidor, puerto)
        if fase == "escribir":
            mensaje = mensaje.replace("No se ha podido conectar con", "No se ha podido escribir en")
            mensaje = mensaje.replace(
                "que la aplicación puede leerla", "que se puede escribir en ella"
            )
    return quitar_contrasena(mensaje, contrasena)


def _sql_crear_tabla(tipo_id: str, tabla: str, columnas: list[dict]) -> str:
    """CREATE TABLE de la tabla destino con los tipos del esquema.

    Args:
        tipo_id: identificador del tipo de base de datos.
        tabla: nombre seguro de la tabla nueva.
        columnas: esquema guardado de la salida, {nombre, tipo}.

    Returns:
        SQL de creación con identificadores citados.
    """
    definiciones = ", ".join(
        f"{_citar(tipo_id, columna['nombre'])} {_tipo_sql(tipo_id, columna['tipo'])}"
        for columna in columnas
    )
    return f"CREATE TABLE {_citar_tabla(tipo_id, tabla)} ({definiciones})"


def _escribir_con(
    ejecutar: Any,
    marcador: Any,
    tipo_id: str,
    tabla: str,
    columnas: list[dict],
    filas: list[dict],
    modo: str,
    clave: list[str],
    columnas_destino: list[str] | None,
    fase: list[str],
    tabla_real: str | None = None,
    ejecutar_filas: Any = None,
) -> dict:
    """Crea la tabla si falta y escribe el lote con un ejecutor dado.

    Args:
        ejecutar: función (sql, valores) -> escalar o None, ya dentro de
            la transacción del lote; los valores van parametrizados.
        marcador: función índice -> marca de parámetro de ese camino
            (``:p0`` en SQLAlchemy, ``?`` en pyodbc).
        tipo_id: identificador del tipo de base de datos.
        tabla: tabla destino (existente validada o nueva segura).
        columnas: esquema guardado, lista de {"nombre", "tipo"}.
        filas: filas ya convertidas según el esquema.
        modo: insertar o actualizar.
        clave: columnas clave para actualizar.
        columnas_destino: columnas reales si la tabla existe; None si
            hay que crearla.
        fase: lista de un elemento con la fase, para el mensaje de error.
        tabla_real: nombre real de la tabla existente en el catálogo
            (motores que pliegan a mayúsculas); None si es nueva o el
            nombre pedido ya es el real.

    Returns:
        Dict {"insertadas", "actualizadas"} con el conteo exacto.

    Raises:
        ValueError: en lenguaje llano si a la tabla existente le falta
            alguna columna de la salida.
    """
    nombres = [columna["nombre"] for columna in columnas]
    if columnas_destino is None:
        fase[0] = "escribir"
        ejecutar(_sql_crear_tabla(tipo_id, tabla, columnas), [])
        destino = {nombre: nombre for nombre in nombres}
    else:
        # La columna debe existir en destino; se acepta el mismo nombre
        # con otras mayúsculas (Oracle las guarda en mayúsculas) y se
        # escribe con el nombre real de destino.
        por_minusculas = {nombre.casefold(): nombre for nombre in columnas_destino}
        destino = {}
        for nombre in nombres:
            real = nombre if nombre in columnas_destino else por_minusculas.get(nombre.casefold())
            if real is None:
                raise ValueError(
                    f"La tabla «{tabla}» ya existe en esa base de datos, pero no tiene "
                    f"la columna «{nombre}» de la salida. Añade esa columna a la tabla "
                    "o elige otra tabla de destino."
                )
            destino[nombre] = real
    fase[0] = "escribir"
    # En una tabla existente de un motor que pliega a mayúsculas, los
    # identificadores van citados con su nombre real de catálogo; en
    # una nueva, sin citar si son simples (el motor los guarda en
    # mayúsculas). Citar el nombre listado en minúsculas no encuentra
    # la tabla creada sin citar.
    exacto = columnas_destino is not None
    citados = {nombre: _citar(tipo_id, destino[nombre], exacto=exacto) for nombre in nombres}
    tabla_sql = _citar_tabla(tipo_id, tabla_real or tabla, exacto=exacto)
    insertadas = 0
    actualizadas = 0
    if modo == "insertar" and tipo_id not in ("oracle", "firebird"):
        # Inserción por lotes con VALUES múltiples: una sentencia por
        # cada ~500 filas en vez de una por fila. Oracle y Firebird no
        # admiten esta forma y siguen fila a fila.
        nombres_sql = ", ".join(citados[nombre] for nombre in nombres)
        por_lote = max(1, min(500, 1900 // max(1, len(nombres))))
        for inicio in range(0, len(filas), por_lote):
            lote = filas[inicio : inicio + por_lote]
            valores: list = []
            grupos = []
            for fila in lote:
                marcas = []
                for nombre in nombres:
                    marcas.append(marcador(len(valores)))
                    valores.append(fila.get(nombre))
                grupos.append(f"({', '.join(marcas)})")
            ejecutar(
                f"INSERT INTO {tabla_sql} ({nombres_sql}) VALUES {', '.join(grupos)}",
                valores,
            )
            insertadas += len(lote)
        return {"insertadas": insertadas, "actualizadas": 0}
    if modo == "actualizar" and ejecutar_filas is not None and columnas_destino is not None:
        # Actualizar fila a fila con SELECT+UPDATE es cuadrático si la
        # tabla destino no tiene índice en la clave (100.000 filas no
        # terminaron en 180 s contra SQLite). Se leen las claves que ya
        # están una sola vez, las nuevas se insertan por lotes y las
        # existentes se actualizan con UPDATE ... CASE por lotes.
        claves_sql = ", ".join(citados[nombre] for nombre in clave)
        tipos_clave = {columna["nombre"]: columna["tipo"] for columna in columnas}
        # Clave canónica → filas de destino con esa clave (crudas, para
        # que el WHERE case con lo que hay guardado tal cual). Si en
        # destino la clave está duplicada, el UPDATE toca todas esas
        # filas: se cuentan todas y se avisa, no se cuenta una.
        existentes: dict[tuple, list[tuple]] = {}
        for fila_clave in ejecutar_filas(f"SELECT {claves_sql} FROM {tabla_sql}", []):
            clave_destino = tuple(
                _clave_canonica_bd(valor, tipos_clave.get(nombre, "texto"))
                for nombre, valor in zip(clave, fila_clave, strict=True)
            )
            existentes.setdefault(clave_destino, []).append(tuple(fila_clave))
        resto = [nombre for nombre in nombres if nombre not in clave]
        a_actualizar: list[tuple[dict, list[tuple]]] = []
        a_insertar = []
        for fila in filas:
            destinos = existentes.get(_clave_fila_bd(fila, clave, tipos_clave))
            if destinos:
                a_actualizar.append((fila, destinos))
            else:
                a_insertar.append(fila)
        if resto:
            # Un par (fila, clave cruda de destino) por fila destino:
            # duplicada en destino = varios pares con el mismo valor.
            pares_destino = [
                (fila, destino) for fila, destinos in a_actualizar for destino in destinos
            ]
            por_lote = max(10, 1900 // max(1, len(clave) * 2 + len(resto)))
            for inicio in range(0, len(pares_destino), por_lote):
                lote = pares_destino[inicio : inicio + por_lote]
                valores: list = []

                def marca(valor: Any, _valores: list = valores) -> str:
                    _valores.append(valor)
                    return marcador(len(_valores) - 1)

                tipos = {columna["nombre"]: columna["tipo"] for columna in columnas}
                cambios = []
                for nombre in resto:
                    # Oracle no mezcla NUMBER y CHAR en un CASE: si la
                    # tabla existente guarda el importe como texto
                    # (VARCHAR), THEN número / ELSE texto da ORA-00932
                    # Con TO_CHAR en
                    # ambas ramas el CASE es texto y Oracle convierte
                    # al asignar, sirva la columna destino numérica o
                    # de texto.
                    texto_oracle = tipo_id == "oracle" and tipos.get(nombre) in (
                        "entero",
                        "numero",
                        "porcentaje",
                        "duracion",
                    )
                    casos = []
                    for fila, destino in lote:
                        condicion = " AND ".join(
                            f"{citados[c]} = {marca(valor_destino)}"
                            if valor_destino is not None
                            else f"{citados[c]} IS NULL"
                            for c, valor_destino in zip(clave, destino, strict=True)
                        )
                        valor = marca(fila.get(nombre))
                        if texto_oracle:
                            valor = f"TO_CHAR({valor})"
                        casos.append(f"WHEN {condicion} THEN {valor}")
                    else_sql = citados[nombre]
                    if texto_oracle:
                        else_sql = f"TO_CHAR({else_sql})"
                    cambios.append(
                        f"{citados[nombre]} = CASE {' '.join(casos)} ELSE {else_sql} END"
                    )
                donde = " OR ".join(
                    "("
                    + " AND ".join(
                        f"{citados[c]} = {marca(valor_destino)}"
                        if valor_destino is not None
                        else f"{citados[c]} IS NULL"
                        for c, valor_destino in zip(clave, destino, strict=True)
                    )
                    + ")"
                    for _fila, destino in lote
                )
                ejecutar(f"UPDATE {tabla_sql} SET {', '.join(cambios)} WHERE {donde}", valores)
        actualizadas = sum(len(destinos) for _fila, destinos in a_actualizar)
        if a_insertar:
            if tipo_id in ("oracle", "firebird"):
                for fila in a_insertar:
                    nombres_sql = ", ".join(citados[nombre] for nombre in nombres)
                    marcas = ", ".join(marcador(indice) for indice in range(len(nombres)))
                    ejecutar(
                        f"INSERT INTO {tabla_sql} ({nombres_sql}) VALUES ({marcas})",
                        [fila.get(nombre) for nombre in nombres],
                    )
            else:
                nombres_sql = ", ".join(citados[nombre] for nombre in nombres)
                por_lote = max(1, min(500, 1900 // max(1, len(nombres))))
                for inicio in range(0, len(a_insertar), por_lote):
                    lote = a_insertar[inicio : inicio + por_lote]
                    valores = []
                    grupos = []
                    for fila in lote:
                        marcas = []
                        for nombre in nombres:
                            marcas.append(marcador(len(valores)))
                            valores.append(fila.get(nombre))
                        grupos.append(f"({', '.join(marcas)})")
                    ejecutar(
                        f"INSERT INTO {tabla_sql} ({nombres_sql}) VALUES {', '.join(grupos)}",
                        valores,
                    )
            insertadas = len(a_insertar)
        resultado_lote: dict = {"insertadas": insertadas, "actualizadas": actualizadas}
        duplicadas = sum(1 for _fila, destinos in a_actualizar if len(destinos) > 1)
        if duplicadas:
            resultado_lote["avisos"] = [
                f"En destino hay {duplicadas} "
                f"{'clave duplicada' if duplicadas == 1 else 'claves duplicadas'}: "
                f"se han actualizado {actualizadas} filas de destino en "
                "total, todas las que comparten esas claves. Revisa la "
                "tabla destino si no esperabas duplicadas."
            ]
        return resultado_lote
    for fila in filas:
        if modo == "actualizar":
            condiciones = []
            valores_clave = []
            for nombre in clave:
                if fila.get(nombre) is None:
                    condiciones.append(f"{citados[nombre]} IS NULL")
                else:
                    condiciones.append(f"{citados[nombre]} = {marcador(len(valores_clave))}")
                    valores_clave.append(fila.get(nombre))
            condicion = " AND ".join(condiciones)
            guardadas = ejecutar(
                f"SELECT COUNT(*) FROM {tabla_sql} WHERE {condicion}", valores_clave
            )
            if guardadas:
                resto = [nombre for nombre in nombres if nombre not in clave]
                if resto:
                    cambios = ", ".join(
                        f"{citados[nombre]} = {marcador(indice)}"
                        for indice, nombre in enumerate(resto)
                    )
                    # Las marcas de la clave van tras las del SET: en
                    # pyodbc el orden es el de aparición en el SQL.
                    condiciones = []
                    desplazamiento = len(resto)
                    for nombre in clave:
                        if fila.get(nombre) is None:
                            condiciones.append(f"{citados[nombre]} IS NULL")
                        else:
                            condiciones.append(f"{citados[nombre]} = {marcador(desplazamiento)}")
                            desplazamiento += 1
                    ejecutar(
                        f"UPDATE {tabla_sql} SET {cambios} WHERE {' AND '.join(condiciones)}",
                        [fila.get(nombre) for nombre in resto] + valores_clave,
                    )
                actualizadas += int(guardadas)
                continue
        nombres_sql = ", ".join(citados[nombre] for nombre in nombres)
        marcas = ", ".join(marcador(indice) for indice in range(len(nombres)))
        ejecutar(
            f"INSERT INTO {tabla_sql} ({nombres_sql}) VALUES ({marcas})",
            [fila.get(nombre) for nombre in nombres],
        )
        insertadas += 1
    return {"insertadas": insertadas, "actualizadas": actualizadas}


def _columnas_destino_motor(motor: Engine, tipo_id: str, tabla: str) -> tuple[str, list[str]]:
    """Nombre real y columnas reales de una tabla existente.

    Args:
        motor: motor SQLAlchemy de la base externa.
        tipo_id: identificador del tipo (Postgres puede llevar esquema).
        tabla: nombre de tabla existente ya validado.

    Returns:
        Par (nombre real de la tabla, nombres de columna en orden).
        En los motores que pliegan a mayúsculas salen del catálogo,
        con su caja exacta; en el resto, del inspector.
    """
    if tipo_id in _MOTORES_PLEGADO_MAYUSCULAS:
        resuelta = _resolver_tabla_real(motor, tipo_id, tabla)
        if resuelta is not None:
            return resuelta
    inspector = inspect(motor)
    if tipo_id == "postgres" and "." in tabla:
        esquema, nombre = tabla.split(".", 1)
    else:
        esquema, nombre = None, tabla
    columnas = [
        columna["name"]
        for columna in inspector.get_columns(_nombre_reflexion(tipo_id, nombre), schema=esquema)
    ]
    return tabla, columnas


def _conectar_access(url: str) -> Any:
    """Conexión pyodbc a Access desde la URL de ``construir_url_bd``.

    Access no tiene dialecto en el núcleo de SQLAlchemy y el paquete
    externo no siempre está: como SAP ASE, va por pyodbc directo con la
    cadena ODBC que ya construye ``construir_url_bd``.

    Args:
        url: URL access+pyodbc con odbc_connect en la consulta.

    Returns:
        Conexión pyodbc abierta; quien llama la cierra.
    """
    import pyodbc

    consulta = {clave: valores[0] for clave, valores in parse_qs(urlparse(url).query).items()}
    return pyodbc.connect(consulta["odbc_connect"], timeout=10)


def _escribir_pyodbc(
    tipo_id: str,
    url: str,
    tabla: str,
    columnas: list[dict],
    filas: list[dict],
    modo: str,
    clave: list[str],
    fase: list[str],
) -> dict:
    """Escribe el lote por pyodbc directo (SAP ASE y Access).

    Args:
        tipo_id: sybase o access.
        url: URL construida por ``construir_url_bd``.
        tabla: tabla destino pedida.
        columnas: esquema guardado, lista de {"nombre", "tipo"}.
        filas: filas ya convertidas según el esquema.
        modo: insertar o actualizar.
        clave: columnas clave para actualizar.
        fase: lista de un elemento con la fase, para el mensaje de error.

    Returns:
        Dict {"insertadas", "actualizadas"}; confirma al final y, si
        algo falla, deshace la transacción entera.
    """
    conexion = _conectar_sybase(url) if tipo_id == "sybase" else _conectar_access(url)
    try:
        cursor = conexion.cursor()
        if tipo_id == "sybase":
            cursor.execute("SET QUOTED_IDENTIFIER ON")
        existentes = sorted(
            fila.table_name
            for fila in cursor.tables(tableType="TABLE")
            if not fila.table_name.startswith("MSys")
        )
        if tabla in existentes:
            columnas_destino: list[str] | None = [
                fila.column_name for fila in cursor.columns(table=tabla)
            ]
        else:
            _validar_nombre_tabla_nueva(tipo_id, tabla)
            columnas_destino = None

        def ejecutar(sql: str, valores: list) -> Any:
            cursor.execute(sql, valores)
            if sql.startswith("SELECT"):
                fila = cursor.fetchone()
                return fila[0] if fila else 0
            return None

        def ejecutar_filas(sql: str, valores: list) -> list[tuple]:
            cursor.execute(sql, valores)
            return [tuple(fila) for fila in cursor.fetchall()]

        resultado = _escribir_con(
            ejecutar,
            lambda _indice: "?",
            tipo_id,
            tabla,
            columnas,
            filas,
            modo,
            clave,
            columnas_destino,
            fase,
            ejecutar_filas=ejecutar_filas,
        )
        conexion.commit()
        return resultado
    except Exception:
        # La conexión ya puede estar rota; manda el error original.
        with contextlib.suppress(Exception):
            conexion.rollback()
        raise
    finally:
        conexion.close()


def escribir_tabla_bd(
    datos_conexion: dict,
    tabla_destino: str,
    columnas: list[dict],
    filas: list[dict],
    modo: str,
    clave: list[str],
) -> dict:
    """Escribe las filas de una salida en una base de datos externa.

    Si la tabla destino no existe, se crea con los tipos del esquema
    guardado de la salida (mapeo por motor: ver ``_TIPOS_SQL_POR_BD``;
    en SAP ASE fecha_hora es DATETIME y el sí/no es BIT). Si existe, las
    columnas de la salida deben estar en ella. Con modo insertar se
    añaden todas las filas; con actualizar, cada fila actualiza la de
    destino con la misma clave (una o varias columnas) y, si esa clave
    no está en destino, se inserta. Todo el lote va en una transacción:
    si algo falla a mitad, no queda media escritura. Los valores son
    fieles al esquema: el texto tal cual, el número como número, el
    sí/no según el motor y None como NULL. La contraseña solo se usa
    para conectar en el momento: no se guarda ni sale en mensajes.

    Args:
        datos_conexion: {tipo, servidor, puerto, base_datos, usuario,
            contrasena} de la base de destino.
        tabla_destino: tabla existente (nombre exacto, en PostgreSQL
            puede llevar esquema) o nombre seguro para una tabla nueva.
        columnas: esquema guardado de la salida, lista de
            {"nombre", "tipo"}.
        filas: filas de la salida como dicts por nombre de columna.
        modo: insertar o actualizar.
        clave: columnas clave para actualizar; vacía al insertar.

    Returns:
        Dict {"insertadas": int, "actualizadas": int} con el conteo
        exacto (al insertar, actualizadas es 0).

    Raises:
        ValueError: en lenguaje llano si el modo o la clave no valen, un
            valor no encaja con su tipo, el nombre de tabla nueva no es
            seguro, a la tabla existente le falta una columna, Access no
            está en Windows, falta el controlador, no se llega al
            servidor, las credenciales no valen o la base rechaza filas.
    """
    tipo_id = datos_conexion.get("tipo") or ""
    tipo_bd(tipo_id)
    _exigir_access_en_windows(tipo_id)
    tabla = str(tabla_destino or "").strip()
    if not tabla:
        raise ValueError("Pon el nombre de la tabla de destino: una existente o una nueva.")
    clave = list(clave or [])
    nombres = _validar_columnas_y_clave(columnas, modo, clave)
    tipos_columna = {columna["nombre"]: columna.get("tipo") or "texto" for columna in columnas}
    # Convertir todo el lote antes de conectar: un valor que no encaja
    # con su tipo falla sin haber tocado la base de destino.
    filas_preparadas = [
        {
            nombre: _valor_para_escribir(fila.get(nombre), tipos_columna[nombre], tipo_id, nombre)
            for nombre in nombres
        }
        for fila in filas
    ]
    if modo == "actualizar":
        # Con la clave repetida, la última fila pisaría a las anteriores en
        # destino y el conteo mentiría; con la clave vacía no hay fila de
        # destino que corresponda. Se avisa antes de escribir nada.
        vistas: set[tuple] = set()
        for fila in filas_preparadas:
            valores_clave = tuple(fila[columna] for columna in clave)
            if any(valor is None or valor == "" for valor in valores_clave):
                raise ValueError(
                    "Hay filas con la clave vacía y no se puede saber qué "
                    "fila de destino actualizar. Completa la clave en el "
                    "lienzo o quita esas filas; no se ha escrito nada."
                )
            clave_canonica_lote = _clave_fila_bd(fila, clave, tipos_columna)
            if clave_canonica_lote in vistas:
                raise ValueError(
                    "La clave se repite en las filas a exportar: al "
                    "actualizar, una fila pisaría a la otra en destino. "
                    "Quita los repetidos en el lienzo (por ejemplo con "
                    "«Quitar repetidos») o elige otra clave; no se ha "
                    "escrito nada."
                )
            vistas.add(clave_canonica_lote)
    servidor = datos_conexion.get("servidor")
    puerto = datos_conexion.get("puerto")
    contrasena = datos_conexion.get("contrasena")
    direccion_fijada = datos_conexion.get("direccion_fijada")
    url = _url_bd(
        tipo_id,
        servidor,
        puerto,
        datos_conexion.get("base_datos"),
        datos_conexion.get("usuario"),
        contrasena,
        direccion_fijada,
    )
    fase = ["conectar"]
    try:
        if tipo_id in ("sybase", "access"):
            return _escribir_pyodbc(
                tipo_id, url, tabla, columnas, filas_preparadas, modo, clave, fase
            )
        motor = _motor(url, tipo_id, direccion_fijada)
        try:
            existentes = _tablas_con_motor(motor, tipo_id)
            # En los motores que pliegan a mayúsculas, el destino puede
            # venir en cualquier caja («clientes_destino» listado o
            # «CLIENTES_DESTINO» escrito): es la misma tabla existente,
            # no una nueva.
            existente = tabla if tabla in existentes else None
            if existente is None and tipo_id in _MOTORES_NOMBRE_INSENSIBLE:
                por_minusculas = {nombre.casefold(): nombre for nombre in existentes}
                existente = por_minusculas.get(tabla.casefold())
            tabla_real: str | None = None
            if existente is not None:
                tabla_real, columnas_destino = _columnas_destino_motor(motor, tipo_id, existente)
            else:
                _validar_nombre_tabla_nueva(tipo_id, tabla)
                columnas_destino = None
            if tipo_id == "firebird" and columnas_destino is None:
                # Firebird no ve una tabla creada en la misma transacción
                # («Table unknown» al insertar, probado contra Firebird
                # 3.0 real): la tabla se crea y confirma
                # primero, y el lote va después en su transacción. Si el
                # lote falla, puede quedar la tabla nueva vacía, nunca
                # filas a medias.
                fase[0] = "escribir"
                with motor.begin() as conexion:
                    conexion.execute(text(_sql_crear_tabla(tipo_id, tabla, columnas)))
                tabla_real, columnas_destino = _columnas_destino_motor(motor, tipo_id, tabla)
            with motor.begin() as conexion:

                def ejecutar(sql: str, valores: list) -> Any:
                    parametros = {f"p{indice}": valor for indice, valor in enumerate(valores)}
                    resultado = conexion.execute(text(sql), parametros)
                    return resultado.scalar() if sql.startswith("SELECT") else None

                def ejecutar_filas(sql: str, valores: list) -> list[tuple]:
                    parametros = {f"p{indice}": valor for indice, valor in enumerate(valores)}
                    return [tuple(fila) for fila in conexion.execute(text(sql), parametros)]

                return _escribir_con(
                    ejecutar,
                    lambda indice: f":p{indice}",
                    tipo_id,
                    tabla,
                    columnas,
                    filas_preparadas,
                    modo,
                    clave,
                    columnas_destino,
                    fase,
                    tabla_real=tabla_real,
                    ejecutar_filas=ejecutar_filas,
                )
        finally:
            motor.dispose()
    except ValueError as exc:
        raise ValueError(quitar_contrasena(str(exc), contrasena)) from exc
    except Exception as exc:
        raise ValueError(
            _explicar_error_escritura(exc, tipo_id, servidor, puerto, fase[0], contrasena)
        ) from exc


def _clasificar_lote_previa(
    filas_preparadas: list[dict],
    modo: str,
    clave: list[str],
    tipos: dict[str, str] | None = None,
) -> tuple[list[dict], int, str]:
    """Separa las filas que se rechazarían al actualizar por clave.

    Al actualizar, una fila con la clave vacía no tiene fila de destino
    que corresponda y una clave repetida pisaría a la anterior: esas
    son las rechazadas de la vista previa. Al insertar no se rechaza
    ninguna por la clave (no hay clave).

    Args:
        filas_preparadas: filas ya convertidas según el esquema.
        modo: insertar o actualizar.
        clave: columnas clave elegidas.

    Returns:
        Tupla (filas válidas, rechazadas, motivo en llano o vacío).
    """
    if modo != "actualizar":
        return list(filas_preparadas), 0, ""
    validas: list[dict] = []
    vistas: set[tuple] = set()
    rechazadas = 0
    motivos: list[str] = []
    for fila in filas_preparadas:
        valores_clave = tuple(fila[columna] for columna in clave)
        if any(valor is None or valor == "" for valor in valores_clave):
            rechazadas += 1
            if "clave vacía" not in motivos:
                motivos.append("clave vacía")
            continue
        clave_canonica_lote = _clave_fila_bd(fila, clave, tipos or {})
        if clave_canonica_lote in vistas:
            rechazadas += 1
            if "clave repetida" not in motivos:
                motivos.append("clave repetida")
            continue
        vistas.add(clave_canonica_lote)
        validas.append(fila)
    return validas, rechazadas, " y ".join(motivos)


def _conteo_previa(
    validas: list[dict],
    rechazadas: int,
    motivo_rechazo: str,
    modo: str,
    clave: list[str],
    claves_existentes: dict[tuple, int] | None,
    tabla_existe: bool,
    tipos: dict[str, str] | None = None,
) -> dict:
    """Conteo de la vista previa a partir de las claves ya en destino.

    Args:
        validas: filas que sí entrarían.
        rechazadas: filas rechazadas por clave vacía o repetida.
        motivo_rechazo: motivo llano de las rechazadas.
        modo: insertar o actualizar.
        clave: columnas clave.
        claves_existentes: claves ya en destino (None si no hay tabla
            o el modo es insertar).
        tabla_existe: si la tabla destino ya existe.

    Returns:
        Dict {insertarian, actualizarian, rechazadas, motivo_rechazo,
        tabla_existe}.
    """
    avisos: list[str] = []
    if modo == "actualizar" and claves_existentes is not None:
        # Cuenta real de filas de destino: una clave duplicada en
        # destino actualiza todas sus filas, y se avisa.
        tipos = tipos or {}
        multiplicidades = [
            claves_existentes.get(_clave_fila_bd(fila, clave, tipos), 0) for fila in validas
        ]
        actualizarian = sum(multiplicidades)
        insertarian = sum(1 for cuantas in multiplicidades if not cuantas)
        duplicadas = sum(1 for cuantas in multiplicidades if cuantas > 1)
        if duplicadas:
            avisos.append(
                f"En destino hay {duplicadas} "
                f"{'clave duplicada' if duplicadas == 1 else 'claves duplicadas'}: "
                f"se actualizarían {actualizarian} filas de destino en "
                "total, todas las que comparten esas claves."
            )
    else:
        insertarian = len(validas)
        actualizarian = 0
    conteo = {
        "insertarian": insertarian,
        "actualizarian": actualizarian,
        "rechazadas": rechazadas,
        "motivo_rechazo": motivo_rechazo,
        "tabla_existe": tabla_existe,
    }
    if avisos:
        conteo["avisos"] = avisos
    return conteo


def _validar_columnas_en_destino(
    columnas: list[dict], columnas_destino: list[str], tabla: str
) -> dict[str, str]:
    """Comprueba que la tabla destino tiene las columnas de la salida.

    Args:
        columnas: esquema guardado de la salida.
        columnas_destino: columnas reales de la tabla existente.
        tabla: nombre de la tabla destino, para el mensaje.

    Returns:
        Dict nombre de la salida → nombre real en destino (acepta el
        mismo nombre con otras mayúsculas).

    Raises:
        ValueError: en llano si falta alguna columna.
    """
    por_minusculas = {nombre.casefold(): nombre for nombre in columnas_destino}
    destino: dict[str, str] = {}
    for columna in columnas:
        nombre = columna["nombre"]
        real = nombre if nombre in columnas_destino else por_minusculas.get(nombre.casefold())
        if real is None:
            raise ValueError(
                f"La tabla «{tabla}» ya existe en esa base de datos, pero no tiene "
                f"la columna «{nombre}» de la salida. Añade esa columna a la tabla "
                "o elige otra tabla de destino."
            )
        destino[nombre] = real
    return destino


def previsualizar_tabla_bd(
    datos_conexion: dict,
    tabla_destino: str,
    columnas: list[dict],
    filas: list[dict],
    modo: str,
    clave: list[str],
) -> dict:
    """Vista previa por números de exportar, sin escribir nada.

    Conecta solo para mirar: si la tabla destino no existe, todas las
    filas válidas se insertarían (y la tabla se crearía al exportar,
    como hasta ahora); si existe y el modo es actualizar, se leen las
    claves que ya están y se cuenta cuántas filas actualizarían y
    cuántas se insertarían. Las de clave vacía o repetida cuentan
    como rechazadas con su motivo: al exportar no se escribe nada
    hasta corregirlas, porque el lote es todo-o-nada. La contraseña
    solo se usa para conectar.

    Args:
        datos_conexion: {tipo, servidor, puerto, base_datos, usuario,
            contrasena} de la base de destino.
        tabla_destino: tabla existente o nombre para una nueva.
        columnas: esquema guardado de la salida, {nombre, tipo}.
        filas: filas de la salida como dicts por nombre de columna.
        modo: insertar o actualizar.
        clave: columnas clave para actualizar; vacía al insertar.

    Returns:
        Dict {insertarian, actualizarian, rechazadas, motivo_rechazo,
        tabla_existe, tabla}.

    Raises:
        ValueError: en llano si el modo o la clave no valen, un valor
            no encaja con su tipo, a la tabla existente le falta una
            columna o no se puede conectar, sin la contraseña.
    """
    tipo_id = datos_conexion.get("tipo") or ""
    tipo_bd(tipo_id)
    _exigir_access_en_windows(tipo_id)
    tabla = str(tabla_destino or "").strip()
    if not tabla:
        raise ValueError("Pon el nombre de la tabla de destino: una existente o una nueva.")
    clave = list(clave or [])
    nombres = _validar_columnas_y_clave(columnas, modo, clave)
    tipos_columna = {columna["nombre"]: columna.get("tipo") or "texto" for columna in columnas}
    # La salida lleva solo filas buenas, así que aquí ya no llegan
    # valores que no encajan; si alguno apareciera (p. ej. una salida
    # que recoge la salida de error), en la previa cuenta como
    # rechazado con su motivo, no como un fallo al escribir. El lote
    # sigue todo-o-nada.
    filas_preparadas = []
    rechazadas_valor = 0
    for fila in filas:
        try:
            filas_preparadas.append(
                {
                    nombre: _valor_para_escribir(
                        fila.get(nombre), tipos_columna[nombre], tipo_id, nombre
                    )
                    for nombre in nombres
                }
            )
        except ValueError:
            rechazadas_valor += 1
    validas, rechazadas, motivo_rechazo = _clasificar_lote_previa(
        filas_preparadas, modo, clave, tipos_columna
    )
    if rechazadas_valor:
        rechazadas += rechazadas_valor
        motivo_valor = "valores que no encajan en el tipo de su columna"
        motivo_rechazo = f"{motivo_rechazo} y {motivo_valor}" if motivo_rechazo else motivo_valor
    servidor = datos_conexion.get("servidor")
    puerto = datos_conexion.get("puerto")
    contrasena = datos_conexion.get("contrasena")
    direccion_fijada = datos_conexion.get("direccion_fijada")
    # La previa solo mira: conexión de solo lectura. En
    # SQLite, si el archivo destino aún no existe, la tabla no
    # existe y se cuenta como nueva sin crear el archivo.
    url = _url_bd(
        tipo_id,
        servidor,
        puerto,
        datos_conexion.get("base_datos"),
        datos_conexion.get("usuario"),
        contrasena,
        direccion_fijada,
        solo_lectura=True,
    )
    try:
        if tipo_id in ("sybase", "access"):
            conexion = _conectar_sybase(url) if tipo_id == "sybase" else _conectar_access(url)
            try:
                cursor = conexion.cursor()
                if tipo_id == "sybase":
                    cursor.execute("SET QUOTED_IDENTIFIER ON")
                existentes = sorted(
                    fila.table_name
                    for fila in cursor.tables(tableType="TABLE")
                    if not fila.table_name.startswith("MSys")
                )
                if tabla not in existentes:
                    _validar_nombre_tabla_nueva(tipo_id, tabla)
                    conteo = _conteo_previa(
                        validas, rechazadas, motivo_rechazo, modo, clave, None, False
                    )
                else:
                    columnas_destino = [fila.column_name for fila in cursor.columns(table=tabla)]
                    destino = _validar_columnas_en_destino(columnas, columnas_destino, tabla)
                    claves_existentes = None
                    if modo == "actualizar":
                        claves_sql = ", ".join(
                            _citar(tipo_id, destino[nombre], exacto=True) for nombre in clave
                        )
                        cursor.execute(
                            f"SELECT {claves_sql} FROM {_citar_tabla(tipo_id, tabla, exacto=True)}"
                        )
                        claves_existentes = {}
                        for fila_clave in cursor.fetchall():
                            clave_destino = tuple(
                                _clave_canonica_bd(valor, tipos_columna.get(nombre, "texto"))
                                for nombre, valor in zip(clave, fila_clave, strict=True)
                            )
                            claves_existentes[clave_destino] = (
                                claves_existentes.get(clave_destino, 0) + 1
                            )
                    conteo = _conteo_previa(
                        validas,
                        rechazadas,
                        motivo_rechazo,
                        modo,
                        clave,
                        claves_existentes,
                        True,
                        tipos_columna,
                    )
            finally:
                conexion.close()
            return {**conteo, "tabla": tabla}
        motor = _motor(url, tipo_id, direccion_fijada, solo_lectura=True)
        try:
            existentes = _tablas_con_motor(motor, tipo_id)
            existente = tabla if tabla in existentes else None
            if existente is None and tipo_id in _MOTORES_NOMBRE_INSENSIBLE:
                por_minusculas = {nombre.casefold(): nombre for nombre in existentes}
                existente = por_minusculas.get(tabla.casefold())
            if existente is None:
                _validar_nombre_tabla_nueva(tipo_id, tabla)
                conteo = _conteo_previa(
                    validas, rechazadas, motivo_rechazo, modo, clave, None, False
                )
            else:
                tabla_real, columnas_destino = _columnas_destino_motor(motor, tipo_id, existente)
                destino = _validar_columnas_en_destino(columnas, columnas_destino, tabla)
                claves_existentes = None
                if modo == "actualizar":
                    claves_sql = ", ".join(
                        _citar(tipo_id, destino[nombre], exacto=True) for nombre in clave
                    )
                    tabla_sql = _citar_tabla(tipo_id, tabla_real or tabla, exacto=True)
                    with motor.connect() as conexion:
                        claves_existentes = {}
                        for fila_clave in conexion.execute(
                            text(f"SELECT {claves_sql} FROM {tabla_sql}")
                        ):
                            clave_destino = tuple(
                                _clave_canonica_bd(valor, tipos_columna.get(nombre, "texto"))
                                for nombre, valor in zip(clave, fila_clave, strict=True)
                            )
                            claves_existentes[clave_destino] = (
                                claves_existentes.get(clave_destino, 0) + 1
                            )
                conteo = _conteo_previa(
                    validas,
                    rechazadas,
                    motivo_rechazo,
                    modo,
                    clave,
                    claves_existentes,
                    True,
                    tipos_columna,
                )
            return {**conteo, "tabla": tabla}
        finally:
            motor.dispose()
    except ValueError as exc:
        raise ValueError(quitar_contrasena(str(exc), contrasena)) from exc
    except Exception as exc:
        if tipo_id == "sqlite" and "unable to open database file" in str(exc).lower():
            _validar_nombre_tabla_nueva(tipo_id, tabla)
            conteo = _conteo_previa(
                validas, rechazadas, motivo_rechazo, modo, clave, None, False
            )
            return {**conteo, "tabla": tabla}
        raise ValueError(
            _explicar_error_escritura(exc, tipo_id, servidor, puerto, "conectar", contrasena)
        ) from exc
