"""Bases de datos: conexión y lectura, solo lectura."""


import logging
import re
import sys
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from typing import Any
from urllib.parse import parse_qs, quote, quote_plus, unquote, urlencode, urlparse
from uuid import UUID

from sqlalchemy import Column, MetaData, Table, create_engine, event, inspect, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.sql.elements import quoted_name
from sqlalchemy.types import NullType

TIPOS_BD: list[dict] = [
    {"id": "postgres", "nombre": "PostgreSQL", "puerto": 5432, "servidor": True, "archivo": False},
    {"id": "mysql", "nombre": "MySQL", "puerto": 3306, "servidor": True, "archivo": False},
    {"id": "mariadb", "nombre": "MariaDB", "puerto": 3306, "servidor": True, "archivo": False},
    {"id": "sqlite", "nombre": "SQLite", "puerto": None, "servidor": False, "archivo": True},
    {
        "id": "sqlserver",
        "nombre": "Microsoft SQL Server",
        "puerto": 1433,
        "servidor": True,
        "archivo": False,
    },
    {"id": "oracle", "nombre": "Oracle", "puerto": 1521, "servidor": True, "archivo": False},
    {"id": "db2", "nombre": "IBM Db2", "puerto": 50000, "servidor": True, "archivo": False},
    {"id": "firebird", "nombre": "Firebird", "puerto": 3050, "servidor": True, "archivo": False},
    {
        "id": "access",
        "nombre": "Microsoft Access",
        "puerto": None,
        "servidor": False,
        "archivo": True,
    },
    {"id": "sybase", "nombre": "SAP ASE", "puerto": 5000, "servidor": True, "archivo": False},
]

# Tipos probados contra servidor real: son los que se ofrecen en los
# desplegables. Db2, Access y SAP ASE tienen soporte interno completo
# (catálogo, conexión, lectura y escritura) y las fuentes guardadas de
# esos tipos siguen funcionando, pero no se ofrecen hasta estar
# probados; al probarse, su id entra aquí y vuelven a salir.
TIPOS_BD_PROBADOS: tuple[str, ...] = (
    "postgres",
    "mysql",
    "mariadb",
    "sqlite",
    "sqlserver",
    "oracle",
    "firebird",
)

_TIPOS_POR_ID = {tipo["id"]: tipo for tipo in TIPOS_BD}

# Esquema de SQLAlchemy (dialecto+controlador) de cada tipo.
_ESQUEMAS = {
    "postgres": "postgresql+psycopg",
    "mysql": "mysql+pymysql",
    "mariadb": "mariadb+pymysql",
    "sqlite": "sqlite",
    "sqlserver": "mssql+pyodbc",
    "oracle": "oracle+oracledb",
    "db2": "db2+ibm_db",
    "firebird": "firebird+firebird",
    "access": "access+pyodbc",
    "sybase": "sybase+pyodbc",
}

# Módulo que falta -> paquete que hay que instalar para tenerlo.
_PAQUETES_CONTROLADOR = {
    "psycopg": "psycopg[binary]",
    "pymysql": "pymysql",
    "oracledb": "oracledb",
    "pyodbc": "pyodbc",
    "ibm_db": "ibm-db-sa",
    "ibm_db_dbi": "ibm-db-sa",
    "firebird": "firebird-driver",
    "sqlalchemy_access": "sqlalchemy-access",
}




def tipo_bd(tipo_id: str) -> dict:
    """Ficha de un tipo de base de datos del catálogo.

    Args:
        tipo_id: identificador del tipo (``postgres``, ``sqlite``…).

    Returns:
        Copia de la ficha: id, nombre, puerto habitual (None si es de
        archivo), si es de servidor y si es de archivo.

    Raises:
        ValueError: en lenguaje llano si el tipo no existe.
    """
    tipo = _TIPOS_POR_ID.get(tipo_id)
    if tipo is None:
        conocidos = ", ".join(t["id"] for t in TIPOS_BD)
        raise ValueError(
            f"Tipo de base de datos no reconocido: «{tipo_id}». Elige uno de: {conocidos}."
        )
    return dict(tipo)


# Refuerzo de solo lectura al leer: qué garantiza la
# propia conexión en cada motor y qué se declara donde no puede.
# Donde no hay refuerzo de conexión manda el (la app solo
# hace SELECT y reflexión al leer) más la guía del usuario que
# solo mira; la tarjeta no promete más de lo que aquí dice.
REFUERZO_SOLO_LECTURA = {
    "postgres": "conexión en solo lectura (transacción de solo lectura)",
    "mysql": "conexión en solo lectura (sesión de solo lectura)",
    "mariadb": "conexión en solo lectura (sesión de solo lectura)",
    "sqlite": "archivo abierto en solo lectura, sin crearlo si falta",
    "access": "archivo abierto en modo lectura",
    "sqlserver": (
        "sin refuerzo de conexión en este motor: ETLMaster solo "
        "lee (nunca escribe al traer datos) y manda el usuario de "
        "solo lectura de la guía"),
    "oracle": "conexión en solo lectura (transacción de solo lectura)",
    "firebird": "conexión en solo lectura (transacción de solo lectura)",
    "db2": (
        "sin refuerzo de conexión ni guía verificada en este "
        "motor: ETLMaster solo lee (nunca escribe al traer datos); "
        "pide a quien administra la base un usuario que solo "
        "pueda leer"),
    "sybase": (
        "sin refuerzo de conexión ni guía verificada en este "
        "motor: ETLMaster solo lee (nunca escribe al traer datos); "
        "pide a quien administra la base un usuario que solo "
        "pueda leer"),
}

# Guía llana del usuario que solo mira, solo motores con
# guía verificada (probados contra servidor real o documentación
# del fabricante: PostgreSQL, MySQL/MariaDB, SQL Server, Oracle y
# Firebird). Db2, Access y SAP ASE no tienen guía verificada y se
# declara, no se inventa. El texto lleva huecos <...>: nunca una
# contraseña de verdad.
_GUIAS_SOLO_LECTURA = {
    "postgres": (
        "CREATE ROLE etlmaster_lectura LOGIN PASSWORD '<pon aquí una contraseña>';\n"
        "GRANT CONNECT ON DATABASE <tu_base> TO etlmaster_lectura;\n"
        "GRANT USAGE ON SCHEMA public TO etlmaster_lectura;\n"
        "GRANT SELECT ON ALL TABLES IN SCHEMA public TO etlmaster_lectura;\n"
        "ALTER DEFAULT PRIVILEGES IN SCHEMA public "
        "GRANT SELECT ON TABLES TO etlmaster_lectura;"),
    "mysql": (
        "CREATE USER 'etlmaster_lectura'@'%' IDENTIFIED BY '<pon aquí una contraseña>';\n"
        "GRANT SELECT ON <tu_base>.* TO 'etlmaster_lectura'@'%';"),
    "mariadb": (
        "CREATE USER 'etlmaster_lectura'@'%' IDENTIFIED BY '<pon aquí una contraseña>';\n"
        "GRANT SELECT ON <tu_base>.* TO 'etlmaster_lectura'@'%';"),
    "sqlserver": (
        "CREATE LOGIN etlmaster_lectura WITH PASSWORD = '<pon aquí una contraseña>';\n"
        "USE <tu_base>;\n"
        "CREATE USER etlmaster_lectura FOR LOGIN etlmaster_lectura;\n"
        "ALTER ROLE db_datareader ADD MEMBER etlmaster_lectura;"),
    "oracle": (
        "CREATE USER etlmaster_lectura IDENTIFIED BY \"<pon aquí una contraseña>\";\n"
        "GRANT CREATE SESSION TO etlmaster_lectura;\n"
        "GRANT SELECT ON <esquema>.<tabla> TO etlmaster_lectura;"),
    "firebird": (
        "CREATE USER etlmaster_lectura PASSWORD '<pon aquí una contraseña>';\n"
        "GRANT SELECT ON <tabla> TO etlmaster_lectura;"),
    "sqlite": "",
}


def guia_usuario_solo_lectura(tipo_id: str) -> dict:
    """Guía llana para crear el usuario que solo mira.

    Returns:
        Dict {disponible, texto, sql, refuerzo}: texto en llano
        para la persona, SQL listo para quien administra la base
        (con huecos, sin contraseña de verdad) y qué refuerzo de
        solo lectura aplica la propia conexión. Sin guía
        verificada para el motor, ``disponible`` es False y el
        texto lo declara en vez de inventarla.
    """
    tipo = tipo_bd(tipo_id)
    refuerzo = REFUERZO_SOLO_LECTURA[tipo_id]
    if tipo_id == "sqlite":
        return {
            "disponible": True,
            "texto": (
                "SQLite no tiene usuarios: ETLMaster abre el archivo "
                "en solo lectura al traer datos, sin crearlo si falta "
                "y sin poder escribir en él. Si quieres, además, deja "
                "el archivo con permiso de solo lectura en tu equipo."),
            "sql": "",
            "refuerzo": refuerzo,
        }
    sql = _GUIAS_SOLO_LECTURA.get(tipo_id)
    if not sql:
        return {
            "disponible": False,
            "texto": (
                f"Para {tipo['nombre']} todavía no hay guía verificada "
                "de usuario de solo lectura en ETLMaster, así que no "
                "te inventamos una: pide a quien administra esa base "
                "un usuario que solo pueda leer (sin permiso de "
                "escribir, crear ni borrar) y usa ese usuario aquí. "
                "ETLMaster, al traer datos, solo lee."),
            "sql": "",
            "refuerzo": refuerzo,
        }
    return {
        "disponible": True,
        "texto": (
            "Lo más seguro es conectar con un usuario que solo pueda "
            "mirar, sin permiso de escribir, crear ni borrar: así es "
            "imposible que ETLMaster modifique tus datos al traerlos. "
            "Pásale este texto a quien administra la base de datos "
            "(cambia los huecos <...> y pon una contraseña de verdad "
            "solo allí): la contraseña de ese usuario se te pedirá "
            "en el momento al cargar y no se guardará salvo que "
            "marques guardarla como llave de esta fuente para la "
            "pasada automática, en el llavero de este equipo o "
            "cifrada en tu cuenta del servidor, nunca en el "
            "proyecto."),
        "sql": sql,
        "refuerzo": refuerzo,
    }


def construir_url_bd(
    tipo_id: str,
    servidor: str | None = None,
    puerto: int | None = None,
    base_datos: str | None = None,
    usuario: str | None = None,
    contrasena: str | None = None,
    solo_lectura: bool = False,
) -> str:
    """URL de SQLAlchemy para conectar con una base de datos externa.

    La contraseña solo vive en la URL devuelta, construida en el momento
    de conectar; quien llama no debe guardar esa URL ni mostrarla (la
    llave guardada, si la hay, vive fuera del proyecto: llavero en
    local o cifrada por cuenta en servidor).

    Args:
        tipo_id: identificador del tipo (ver ``TIPOS_BD``).
        servidor: nombre o dirección del servidor (tipos de servidor).
        puerto: puerto; si falta, el habitual del tipo.
        base_datos: nombre de la base, o ruta del archivo en SQLite y
            Access (en Firebird puede ser la ruta del archivo en el
            servidor o su alias).
        usuario: usuario de conexión, si la base lo pide.
        contrasena: contraseña de ese usuario, si la hay.
        solo_lectura: abrir sin poder escribir donde el motor lo
            permite en la propia conexión (SQLite ``mode=ro``,
            Access ``Mode=Read``); el resto se refuerza en ``_motor``.

    Returns:
        URL de conexión lista para ``create_engine`` (SAP ASE la usa
        solo como transporte de los datos: se conecta por pyodbc).

    Raises:
        ValueError: en lenguaje llano si el tipo no existe, falta un
            dato obligatorio o el puerto no es válido.
    """
    tipo = tipo_bd(tipo_id)
    if tipo["archivo"]:
        if not base_datos or not str(base_datos).strip():
            if tipo_id == "sqlite":
                raise ValueError("SQLite: falta la ruta del archivo de base de datos.")
            raise ValueError("Access: falta la ruta del archivo .accdb o .mdb.")
        ruta = str(base_datos).strip()
        if tipo_id == "sqlite":
            if ruta == ":memory:":
                return "sqlite://"
            if solo_lectura:
                # mode=ro: ni crea el archivo si falta ni puede
                # escribir en él; leer no toca el origen.
                return "sqlite:///file:" + quote(ruta, safe="/:") + "?mode=ro&uri=true"
            # Ruta absoluta -> sqlite:////ruta; relativa -> sqlite:///ruta.
            return "sqlite:///" + quote(ruta, safe="/:")
        cadena = f"DRIVER={{Microsoft Access Driver (*.mdb, *.accdb)}};DBQ={_valor_odbc(ruta)}"
        if solo_lectura:
            cadena += ";Mode=Read"
        if usuario:
            cadena += f";UID={_valor_odbc(str(usuario))}"
        if contrasena:
            cadena += f";PWD={_valor_odbc(str(contrasena))}"
        return "access+pyodbc:///?" + urlencode({"odbc_connect": cadena}, quote_via=quote_plus)
    if not servidor or not str(servidor).strip():
        raise ValueError(f"{tipo['nombre']}: falta el servidor.")
    # El servidor va tal cual a la URL de conexión: un «@» o un «/» dentro
    # desviaría las credenciales a otro anfitrión. Solo nombre o IP.
    if not re.fullmatch(r"[A-Za-z0-9._\-\[\]:]+", str(servidor).strip()):
        raise ValueError(
            f"{tipo['nombre']}: el servidor debe ser un nombre o una IP, "
            "sin usuario, contraseña ni ruta dentro."
        )
    if not base_datos or not str(base_datos).strip():
        raise ValueError(f"{tipo['nombre']}: falta el nombre de la base de datos.")
    puerto_final = tipo["puerto"] if puerto is None else puerto
    if isinstance(puerto_final, bool) or not isinstance(puerto_final, int):
        raise ValueError(f"{tipo['nombre']}: el puerto debe ser un número entero.")
    if not 1 <= puerto_final <= 65535:
        raise ValueError(f"{tipo['nombre']}: el puerto debe estar entre 1 y 65535.")
    credenciales = ""
    if usuario:
        credenciales = quote(str(usuario), safe="")
        if contrasena:
            credenciales += f":{quote(str(contrasena), safe='')}"
        credenciales += "@"
    anfitrion = str(servidor).strip()
    base = quote(str(base_datos).strip(), safe="/")
    if tipo_id == "oracle":
        # El nombre que escribe la persona es el nombre de servicio
        # (FREEPDB1, XEPDB1, el de la nube…), no el SID: como SID, el
        # listener lo rechaza («SID not registered», probado contra
        # Oracle Free real).
        servicio = quote(str(base_datos).strip(), safe="")
        return (
            f"oracle+oracledb://{credenciales}{anfitrion}:{puerto_final}/?service_name={servicio}"
        )
    if tipo_id == "sqlserver":
        return (
            f"mssql+pyodbc://{credenciales}{anfitrion}:{puerto_final}/{base}"
            "?driver=ODBC+Driver+18+for+SQL+Server&TrustServerCertificate=yes"
        )
    if tipo_id == "sybase":
        # El controlador ODBC de SAP ASE solo existe para Windows; en
        # Linux se usa FreeTDS, que habla el mismo protocolo TDS 5.0.
        if sys.platform == "win32":
            controlador = "Adaptive+Server+Enterprise"
            return (
                f"sybase+pyodbc://{credenciales}{anfitrion}:{puerto_final}/{base}"
                f"?driver={controlador}"
            )
        return (
            f"sybase+pyodbc://{credenciales}{anfitrion}:{puerto_final}/{base}"
            "?driver=FreeTDS&TDS_Version=5.0"
        )
    return f"{_ESQUEMAS[tipo_id]}://{credenciales}{anfitrion}:{puerto_final}/{base}"


def _limpiar_texto_error(texto: str) -> str:
    """Quita los prefijos técnicos repetidos de un error de controlador.

    Args:
        texto: mensaje tal cual lo lanzó SQLAlchemy o el controlador.

    Returns:
        El mensaje sin el prefijo «(controlador.Error)» ni el SQL que
        SQLAlchemy añade al final; si ya venía en lenguaje llano, tal cual.
    """
    limpio = texto.strip()
    # SQLAlchemy antepone «(psycopg.OperationalError)» y añade «[SQL: …]».
    limpio = re.sub(r"^\([\w.]+\)\s*", "", limpio)
    limpio = re.split(r"\s*\[SQL:", limpio, maxsplit=1)[0].strip()
    limpio = re.split(r"\s*\[parameters:", limpio, maxsplit=1)[0].strip()
    return limpio


# Tramos de clave que en un log son credencial: «token»,
# «clave_api» o «client_secret» tapan su valor; «clave_principal»
# (unir tablas) o «pide_clave» no son credenciales y no se tapan.
_TRAMOS_CLAVE_SECRETA_LOG = frozenset({
    "pwd", "password", "passwd", "contrasena", "contraseña", "token",
    "secret", "secreto", "auth", "bearer", "authorization",
    "autorizacion", "credencial", "credenciales", "apikey", "key",
    "sig", "signature", "firma", "session", "sesion",
})
_PARES_CLAVE_SECRETA_LOG = frozenset({
    ("clave", "api"), ("api", "clave"), ("clave", "privada"),
    ("api", "key"),
})


def _es_clave_secreta_log(clave: str) -> bool:
    """Dice si una clave de un texto de log guarda una credencial."""
    limpia = clave.strip().strip("\"'")
    if limpia.casefold() in ("clave", "clave_api", "api_key", "apikey"):
        return True
    separada = re.sub(r"(?<=[a-záéíóúñ0-9])(?=[A-ZÁÉÍÓÚÑ])", "_", limpia)
    separada = re.sub(
        r"(?<=[A-ZÁÉÍÓÚÑ])(?=[A-ZÁÉÍÓÚÑ][a-záéíóúñ])", "_", separada)
    tramos = [t for t in re.split(r"[^0-9a-záéíóúñ]+", separada.casefold()) if t]
    if any(tramo in _TRAMOS_CLAVE_SECRETA_LOG for tramo in tramos):
        return True
    return any(
        par in _PARES_CLAVE_SECRETA_LOG
        for par in zip(tramos, tramos[1:], strict=False))


def _fin_valor_log(texto: str, inicio: int) -> int:
    """Dónde termina el valor que empieza en ``inicio`` en un log.

    Entre llaves ODBC el valor puede llevar ``;``, espacios y ``}``
    (duplicada ``}}`` o incluso suelta, como en ``PWD={a}b}``): manda
    la primera ``}`` seguida de separador o de fin. Entre comillas,
    la comilla duplicada es escape y no cierra. Sin comillas, el
    valor termina en separador.
    """
    if inicio >= len(texto):
        return inicio
    apertura = texto[inicio]
    if apertura == "{":
        for indice in range(inicio + 1, len(texto)):
            if texto[indice] != "}":
                continue
            resto = texto[indice + 1:]
            if not resto or resto[0] in ";,)]":
                return indice + 1
            if re.match(r"\s+[\wáéíóúñ-]+\s*[:=]", resto):
                return indice + 1
        return len(texto)
    if apertura in "\"'":
        indice = inicio + 1
        while indice < len(texto):
            if texto[indice] == apertura:
                if texto[indice + 1:indice + 2] == apertura:
                    indice += 2
                    continue
                return indice + 1
            indice += 1
        return len(texto)
    indice = inicio
    while indice < len(texto) and texto[indice] not in "; \t\r\n,&)]}\"'":
        indice += 1
    return indice


def _redactar_secretos(texto: str) -> str:
    """Tapa contraseñas y claves en un texto destinado al registro.

    Un error de controlador puede traer la cadena ODBC entera
    («PWD=…»), la URL con credenciales, una cabecera
    ``Authorization: Bearer …`` o pares ``token=…``/``clave_api=…``;
    nada de eso debe quedar en el log. Sobre-redactar en
    el log es preferible a filtrar una llave.
    """
    # Cabecera de autorización: se tapa el valor, no el esquema
    # («Bearer» a secas no es el secreto; el token que sigue, sí).
    limpio = re.sub(
        r"(?i)\b(authorization|autorizacion)(\s*[:=]\s*)"
        r"(bearer|basic|digest|token)?[ \t]*[^\s;,]+",
        lambda m: m.group(1) + m.group(2)
        + ((m.group(3) + " ") if m.group(3) else "") + "•••",
        texto,
    )
    limpio = re.sub(
        r"(?i)\b(bearer|basic)[ \t]+[A-Za-z0-9._~+/=-]+",
        r"\1 •••", limpio)
    limpio = re.sub(r"(://[^:/@\s]+):[^@\s]+@", r"\1:•••@", limpio)
    # Pares clave=valor / clave: valor, también con la clave entre
    # comillas (JSON). Se recorre a mano para que el valor entre
    # llaves o comillas se consuma entero y no se reescanee dentro.
    patron_clave = re.compile(
        r"(?<![\wáéíóúñ-])([\"']?)([A-Za-záéíóúñ][\wáéíóúñ-]*)([\"']?)"
        r"(\s*[:=]\s*)")
    partes: list[str] = []
    posicion = 0
    while True:
        coincidencia = patron_clave.search(limpio, posicion)
        if coincidencia is None:
            partes.append(limpio[posicion:])
            break
        fin_valor = _fin_valor_log(limpio, coincidencia.end())
        if fin_valor == coincidencia.end():
            partes.append(limpio[posicion:coincidencia.end()])
            posicion = coincidencia.end()
            continue
        partes.append(limpio[posicion:coincidencia.end()])
        if _es_clave_secreta_log(coincidencia.group(2)):
            partes.append("•••")
        else:
            partes.append(limpio[coincidencia.end():fin_valor])
        posicion = fin_valor
    return "".join(partes)


def explicar_error_bd(
    exc: Exception,
    tipo_id: str,
    servidor: str | None = None,
    puerto: int | None = None,
) -> str:
    """Explica un fallo de conexión en lenguaje llano, sin tecnicismos.

    Args:
        exc: excepción que lanzó el controlador o SQLAlchemy.
        tipo_id: identificador del tipo de base de datos.
        servidor: servidor al que se intentaba llegar, si se conoce.
        puerto: puerto usado, si se conoce (si falta, el habitual).

    Returns:
        Frase lista para mostrar: qué falta o qué hay que comprobar.
        Nunca lleva prefijos duplicados ni la contraseña.

    Raises:
        ValueError: si el tipo de base de datos no existe.
    """
    tipo = tipo_bd(tipo_id)
    texto = str(exc)
    bajo = texto.lower()

    # Access: el controlador ODBC de Microsoft solo existe en Windows.
    if tipo_id == "access" and sys.platform != "win32":
        return (
            "Microsoft Access solo funciona en Windows: su controlador ODBC "
            "solo existe allí. En este equipo no se puede abrir un archivo "
            "Access; usa la aplicación en Windows con el Access Database "
            "Engine instalado."
        )
    if tipo_id == "access" and any(
        marca in texto for marca in ("IM002", "Data source name not found", "Can't open lib")
    ):
        return (
            "Falta el controlador ODBC de Microsoft Access (Access "
            "Database Engine) en este Windows. Instálalo desde Microsoft "
            "(gratuito, misma arquitectura 64 bits que tu Python) y vuelve "
            "a intentarlo; el resto de ETLMaster funciona sin él."
        )

    # Controlador de Python ausente: se dice qué paquete falta.
    modulo = None
    coincidencia = re.search(r"No module named '([\w.]+)'", texto)
    if coincidencia:
        modulo = coincidencia.group(1).split(".")[0]
    elif isinstance(exc, ImportError):
        modulo = getattr(exc, "name", None)
        modulo = modulo.split(".")[0] if modulo else None
    if modulo is None and ("Can't load plugin" in texto or "NoSuchModule" in type(exc).__name__):
        esquema = _ESQUEMAS[tipo_id]
        modulo = esquema.split("+", 1)[-1] if "+" in esquema else None
        if tipo_id == "access":
            modulo = "sqlalchemy_access"
    if modulo is not None:
        paquete = _PAQUETES_CONTROLADOR.get(modulo, modulo)
        nota = ""
        if modulo == "pyodbc":
            nota = " Además hay que instalar en el sistema el controlador ODBC del fabricante."
        if paquete == "sqlalchemy-access":
            return (
                "Falta «sqlalchemy-access», que viene incluido con "
                "ETLMaster: reinstala ETLMaster con su instalador y "
                "reinténtalo."
            )
        return (
            f"Este equipo no tiene lo necesario para abrir {tipo['nombre']} "
            f"(falta «{paquete}»). Pide ayuda para instalarlo y vuelve a "
            f"intentarlo.{nota}"
        )

    # pyodbc está, pero falta el controlador ODBC del fabricante.
    if any(marca in texto for marca in ("IM002", "Can't open lib", "Data source name not found")):
        if tipo_id == "sqlserver":
            detalle = "el «ODBC Driver 18 for SQL Server» de Microsoft"
        elif tipo_id == "sybase":
            detalle = "el controlador ODBC de SAP ASE (en Linux, FreeTDS)"
        else:
            detalle = "el controlador ODBC del fabricante"
        return f"Falta {detalle} en este equipo. Instálalo y vuelve a intentarlo."

    # Credenciales rechazadas (antes que red: algún mensaje mezcla ambas).
    if "DPY-4001" in texto or "no credentials specified" in bajo:
        return "Oracle necesita usuario y contraseña: rellena los dos campos."
    if any(
        marca in bajo
        for marca in (
            "access denied for user",
            "password authentication failed",
            "login failed for user",
            "invalid username/password",
            "ora-01017",
            "sql30082n",
            "authentication failed",
            "invalid password",
            "contraseña incorrecta",
        )
    ) or re.search(r"\b1045\b", texto):
        return (
            "La base de datos no acepta ese usuario o esa contraseña. "
            "Revisa el usuario y la contraseña."
        )

    # Usuario sin permiso de lectura o tabla no visible.
    if any(
        marca in bajo
        for marca in (
            "permission denied",
            "insufficient privilege",
            "ora-01031",
            "ora-00942",
            "select command denied",
            "sql0551n",
            "no tiene permiso",
            "sin permiso de lectura",
        )
    ) or re.search(r"\b(1142|1227)\b", texto):
        return (
            "Ese usuario no puede leer esa base o esa tabla. Revisa "
            "que sea el usuario de solo lectura correcto y que quien "
            "administra la base le haya dado permiso de lectura "
            "sobre la tabla que quieres traer; la guía del usuario "
            "que solo mira está junto al formulario de conexión."
        )

    # La base pedida no existe en ese servidor.
    if any(
        marca in bajo
        for marca in (
            "unknown database",
            "does not exist",
            "cannot open database",
            "ora-12514",
            "sql1013n",
            "sql1001n",
            "database file not found",
            "no such database",
        )
    ) or re.search(r"\b1049\b", texto):
        return "Esa base de datos no existe en ese servidor. Revisa el nombre."
    if tipo_id == "sqlite" and "unable to open database file" in bajo:
        return (
            "No se ha podido abrir el archivo SQLite: comprueba que la ruta "
            "existe y que la aplicación puede leerla."
        )
    if tipo_id == "access" and any(
        marca in bajo for marca in ("not a valid path", "could not find file", "no se encuentra")
    ):
        return "No se encuentra el archivo Access en esa ruta. Revisa la ruta."

    # Red inalcanzable o servidor que no responde.
    if any(
        marca in bajo
        for marca in (
            "connection refused",
            "can't connect",
            "could not connect",
            "connection timed out",
            "timed out",
            "timeout expired",
            "name or service not known",
            "nodename nor servname",
            "getaddrinfo",
            "network is unreachable",
            "no route to host",
            "connection reset",
            "unable to complete network request",  # Firebird
            "failed to establish a connection",  # Firebird
            "sql30081n",  # Db2: error de comunicación
            "communication error",  # Db2
            "login timeout expired",  # SQL Server (ODBC 18)
            "tcp provider",  # SQL Server (ODBC 18)
            "dpy-6005",  # Oracle: no se puede conectar
            "ora-12541",  # Oracle: sin listener
            "ora-12170",  # Oracle: tiempo agotado
            "adaptive server is unavailable",  # SAP ASE (FreeTDS)
            "unable to connect",  # SAP ASE (FreeTDS)
            "[errno 111]",
            "[errno -2]",
            "[errno 110]",
        )
    ):
        destino = f"{servidor}:{puerto or tipo['puerto']}" if servidor else "ese servidor"
        return (
            f"No se puede llegar a {destino}. Comprueba que la base de datos "
            "está en marcha y que el servidor y el puerto son correctos."
        )

    # Detalle técnico al registro del servidor; en pantalla, lenguaje llano.
    logging.getLogger(__name__).warning(
        "Error de base de datos (%s): %s",
        tipo["nombre"],
        _redactar_secretos(_limpiar_texto_error(texto)),
    )
    return (
        f"No se ha podido conectar con {tipo['nombre']}. Comprueba el "
        "servidor, el puerto, la base de datos, el usuario y la contraseña, "
        "y vuelve a intentarlo."
    )


def _exigir_access_en_windows(tipo_id: str) -> None:
    """Falla antes de intentar nada si es Access fuera de Windows.

    Args:
        tipo_id: identificador del tipo de base de datos.

    Raises:
        ValueError: en lenguaje llano si es Access y no es Windows.
    """
    if tipo_id == "access" and sys.platform != "win32":
        raise ValueError(
            "Los archivos de Microsoft Access solo se pueden abrir en "
            "Windows. En este equipo no se puede abrir ese archivo."
        )


def _motor(
    url: str, tipo_id: str, direccion_fijada: str | None = None, solo_lectura: bool = False
) -> Engine:
    """Motor SQLAlchemy para una URL, con espera acotada donde se puede.

    Args:
        url: URL construida por ``construir_url_bd``.
        tipo_id: identificador del tipo, para la espera de conexión.
        direccion_fijada: IP ya validada a la que conectar sin volver
            a resolver el nombre (modo servidor, contra DNS
            rebinding). En PostgreSQL viaja como ``hostaddr`` y el
            nombre sigue en la URL para el certificado TLS; en el
            resto la URL ya lleva la IP (ver ``_url_bd``).

    Returns:
        Motor listo para conectar (quien llama lo cierra con dispose).
    """
    argumentos: dict[str, Any] = {}
    if tipo_id == "postgres" or tipo_id in ("mysql", "mariadb"):
        argumentos = {"connect_timeout": 10}
    if tipo_id == "postgres" and direccion_fijada:
        argumentos["hostaddr"] = direccion_fijada
    if solo_lectura and tipo_id == "postgres":
        # Toda transacción de esta conexión nace de solo lectura:
        # escribir por el camino de lectura es imposible.
        argumentos["options"] = "-c default_transaction_read_only=on"
    if solo_lectura and tipo_id in ("mysql", "mariadb"):
        argumentos["init_command"] = "SET SESSION TRANSACTION READ ONLY"
    motor = create_engine(url, connect_args=argumentos)
    if solo_lectura and tipo_id == "oracle":
        # Oracle: SET TRANSACTION READ ONLY debe ser la primera
        # sentencia de cada transacción; el evento begin lo pone
        # también tras commit/rollback en una conexión reutilizada
        # del pool, así escribir por el camino de lectura es
        # imposible, no solo no ofrecido.
        @event.listens_for(motor, "begin")
        def _transaccion_solo_lectura_oracle(conexion: Any) -> None:
            conexion.exec_driver_sql("SET TRANSACTION READ ONLY")

    if solo_lectura and tipo_id == "firebird":
        # Firebird: la transacción nace de solo lectura si su TPB
        # lleva acceso READ; se fija al conectar en la conexión del
        # controlador y en su transacción principal, que es la que
        # abre SQLAlchemy. El set_readonly del dialecto solo pone
        # un atributo sin efecto en el controlador: no se usa.
        @event.listens_for(motor, "connect")
        def _transaccion_solo_lectura_firebird(
            conexion_dbapi: Any, _registro: Any
        ) -> None:
            _aplicar_tpb_solo_lectura_firebird(conexion_dbapi)

    return motor


def _aplicar_tpb_solo_lectura_firebird(conexion_dbapi: Any) -> None:
    """Deja una conexión Firebird con transacciones de solo lectura.

    Args:
        conexion_dbapi: conexión del controlador firebird-driver
            recién abierta (evento ``connect`` de SQLAlchemy).
    """
    from firebird.driver import Isolation, TraAccessMode, tpb

    bloque = tpb(Isolation.SNAPSHOT, access_mode=TraAccessMode.READ)
    conexion_dbapi.default_tpb = bloque
    conexion_dbapi.main_transaction.default_tpb = bloque


def _url_bd(
    tipo_id: str,
    servidor: str | None,
    puerto: int | None,
    base_datos: str | None,
    usuario: str | None,
    contrasena: str | None,
    direccion_fijada: str | None = None,
    solo_lectura: bool = False,
) -> str:
    """URL de conexión, con la IP validada fijada si la hay.

    Sin fijar, el controlador vuelve a resolver el nombre al
    conectar y un DNS con TTL 0 puede dar una IP interna en esa
    segunda resolución (rebinding) aunque la validación viera una
    pública. Con la IP fijada se conecta a esa IP y a ninguna otra.
    PostgreSQL conserva el nombre en la URL (``hostaddr`` en
    ``_motor``) y SQL Server conserva el nombre para el certificado.
    """
    if not direccion_fijada or tipo_id == "postgres":
        return construir_url_bd(
            tipo_id, servidor, puerto, base_datos, usuario, contrasena,
            solo_lectura=solo_lectura)
    fijada = direccion_fijada.strip()
    servidor_conexion = f"[{fijada}]" if ":" in fijada and not fijada.startswith("[") else fijada
    url = construir_url_bd(
        tipo_id, servidor_conexion, puerto, base_datos, usuario, contrasena,
        solo_lectura=solo_lectura)
    if tipo_id == "sqlserver" and servidor and ":" not in servidor:
        url += f"&HostNameInCertificate={quote(servidor.strip(), safe='')}"
    return url


def _tablas_con_motor(motor: Engine, tipo_id: str) -> list[str]:
    """Nombres de tabla de una base ya conectada, ordenados.

    Args:
        motor: motor SQLAlchemy de la base externa.
        tipo_id: identificador del tipo (Postgres mira también esquemas).

    Returns:
        Nombres ordenados; en PostgreSQL, las tablas fuera del esquema
        ``public`` llevan su esquema delante (``esquema.tabla``).
    """
    inspector = inspect(motor)
    if tipo_id == "postgres":
        nombres = list(inspector.get_table_names(schema="public"))
        for esquema in inspector.get_schema_names():
            if esquema in ("public", "pg_catalog", "information_schema"):
                continue
            nombres.extend(
                f"{esquema}.{nombre}" for nombre in inspector.get_table_names(schema=esquema)
            )
        return sorted(nombres)
    return sorted(inspector.get_table_names())


def _nombre_reflexion(tipo_id: str, nombre: str) -> Any:
    """Nombre de tabla para pedir sus columnas al inspector.

    En Firebird el dialecto pasa el nombre a mayúsculas al buscarlo, y
    una tabla guardada en minúsculas (citada al crearla) no se encuentra:
    hay que pasarlo como nombre citado para que respete la caja exacta

    Args:
        tipo_id: identificador del tipo de base de datos.
        nombre: nombre exacto de la tabla, tal como se listó.

    Returns:
        El nombre, citado en Firebird y tal cual en el resto.
    """
    if tipo_id == "firebird":
        return quoted_name(nombre, True)
    return nombre


# Motores que pliegan a mayúsculas los identificadores sin citar y cuyo
# dialecto de SQLAlchemy devuelve los nombres en minúsculas al listar
# tablas: una tabla creada sin citar se guarda CLIENTES, se lista
# «clientes» y citar ese nombre tal cual («clientes») no la encuentra,
# porque un identificador citado es sensible a mayúsculas. La salida es
# resolver el nombre real desde el catálogo del motor y citar ese
# (probado contra Firebird 3.0 real: fallaban la lectura
# y la escritura sobre tablas existentes creadas sin citar).
_MOTORES_PLEGADO_MAYUSCULAS = {"firebird", "oracle", "db2"}

# Motores donde pedir la tabla destino en otra caja es la misma tabla
# existente, no una nueva: los que pliegan a mayúsculas y SQL Server
# (su colación habitual no distingue mayúsculas).
_MOTORES_NOMBRE_INSENSIBLE = _MOTORES_PLEGADO_MAYUSCULAS | {"sqlserver"}

# Consultas de catálogo (tablas, columnas) de esos motores. Solo
# identificadores del propio catálogo; el nombre buscado va siempre
# parametrizado, nunca interpolado.
_CONSULTAS_CATALOGO = {
    "firebird": (
        "SELECT TRIM(RDB$RELATION_NAME) FROM RDB$RELATIONS "
        "WHERE RDB$SYSTEM_FLAG = 0 AND RDB$VIEW_BLR IS NULL",
        "SELECT TRIM(RDB$FIELD_NAME) FROM RDB$RELATION_FIELDS "
        "WHERE RDB$RELATION_NAME = :tabla ORDER BY RDB$FIELD_POSITION",
    ),
    "oracle": (
        "SELECT TABLE_NAME FROM USER_TABLES",
        "SELECT COLUMN_NAME FROM USER_TAB_COLUMNS WHERE TABLE_NAME = :tabla ORDER BY COLUMN_ID",
    ),
    "db2": (
        "SELECT TABNAME FROM SYSCAT.TABLES WHERE TABSCHEMA = CURRENT SCHEMA AND TYPE = 'T'",
        "SELECT COLNAME FROM SYSCAT.COLUMNS "
        "WHERE TABSCHEMA = CURRENT SCHEMA AND TABNAME = :tabla ORDER BY COLNO",
    ),
}


def _nombre_visible(nombre_real: str) -> str:
    """Nombre a mostrar de un identificador real de catálogo.

    Args:
        nombre_real: nombre tal cual está guardado en el motor.

    Returns:
        En minúsculas si el nombre real es todo mayúsculas (así lo
        lista el inspector y así lo espera la persona usuaria); tal
        cual si lleva minúsculas (se creó citado y su caja importa).
    """
    if nombre_real == nombre_real.upper() and any(c.isalpha() for c in nombre_real):
        return nombre_real.lower()
    return nombre_real


def _resolver_tabla_real(motor: Engine, tipo_id: str, nombre: str) -> tuple[str, list[str]] | None:
    """Nombre real y columnas reales de una tabla, desde el catálogo.

    Solo para los motores que pliegan a mayúsculas (Firebird, Oracle,
    Db2): el nombre pedido puede venir en minúsculas (como lo lista el
    inspector) y la tabla real estar en mayúsculas (creada sin citar)
    o en minúsculas (creada citada); se casa primero exacto y después
    sin importar la caja.

    Args:
        motor: motor SQLAlchemy ya conectado a la base externa.
        tipo_id: identificador del tipo (firebird, oracle o db2).
        nombre: nombre pedido, tal como se listó o se escribió.

    Returns:
        Par (nombre real, columnas reales en orden) o None si no hay
        ninguna tabla con ese nombre en el catálogo.
    """
    consulta_tablas, consulta_columnas = _CONSULTAS_CATALOGO[tipo_id]
    with motor.connect() as conexion:
        reales = [str(fila[0]).strip() for fila in conexion.execute(text(consulta_tablas))]
        real = nombre if nombre in reales else None
        if real is None:
            por_minusculas = {candidata.casefold(): candidata for candidata in reales}
            real = por_minusculas.get(nombre.casefold())
        if real is None:
            return None
        columnas = [
            str(fila[0]).strip()
            for fila in conexion.execute(text(consulta_columnas), {"tabla": real})
        ]
    return real, columnas


def _parametros_sybase(url: str) -> dict:
    """Datos de conexión guardados en una URL sybase+pyodbc.

    Args:
        url: URL construida por ``construir_url_bd`` para SAP ASE.

    Returns:
        Dict con servidor, puerto, base, usuario, contraseña, controlador
        ODBC y versión TDS.
    """
    partes = urlparse(url)
    consulta = {clave: valores[0] for clave, valores in parse_qs(partes.query).items()}
    return {
        "servidor": partes.hostname or "",
        "puerto": partes.port or 5000,
        "base_datos": unquote(partes.path.lstrip("/")),
        "usuario": unquote(partes.username or ""),
        "contrasena": unquote(partes.password or ""),
        "controlador": consulta.get("driver", "FreeTDS"),
        "tds_version": consulta.get("TDS_Version", ""),
    }


def _conectar_sybase(url: str) -> Any:
    """Conexión pyodbc a SAP ASE (el controlador se importa al conectar).

    Args:
        url: URL construida por ``construir_url_bd`` para SAP ASE.

    Returns:
        Conexión pyodbc abierta; quien llama la cierra.
    """
    import pyodbc

    datos = _parametros_sybase(url)
    partes = [
        f"DRIVER={{{datos['controlador']}}}",
        f"SERVER={_valor_odbc(datos['servidor'])}",
        f"PORT={datos['puerto']}",
        f"DATABASE={_valor_odbc(datos['base_datos'])}",
    ]
    if datos["usuario"]:
        partes.append(f"UID={_valor_odbc(datos['usuario'])}")
    if datos["contrasena"]:
        partes.append(f"PWD={_valor_odbc(datos['contrasena'])}")
    if datos["tds_version"]:
        partes.append(f"TDS_Version={_valor_odbc(datos['tds_version'])}")
    return pyodbc.connect(";".join(partes), timeout=10)


def _tablas_sybase(url: str) -> list[str]:
    """Nombres de las tablas de usuario de una base SAP ASE, ordenados.

    Args:
        url: URL construida por ``construir_url_bd`` para SAP ASE.

    Returns:
        Nombres de tabla ordenados.
    """
    conexion = _conectar_sybase(url)
    try:
        cursor = conexion.cursor()
        return sorted(fila.table_name for fila in cursor.tables(tableType="TABLE"))
    finally:
        conexion.close()


def probar_conexion(
    tipo_id: str,
    servidor: str | None = None,
    puerto: int | None = None,
    base_datos: str | None = None,
    usuario: str | None = None,
    contrasena: str | None = None,
    direccion_fijada: str | None = None,
    solo_lectura: bool = True,
) -> list[str]:
    """Prueba la conexión y devuelve las tablas que se pueden leer.

    Por defecto prueba en solo lectura; el destino de escritura de Salida prueba con
    ``solo_lectura=False`` porque es la otra acción, separada.

    Args:
        tipo_id: identificador del tipo (ver ``TIPOS_BD``).
        servidor: servidor (tipos de servidor); en archivo, None.
        puerto: puerto; si falta, el habitual del tipo.
        base_datos: nombre de la base o ruta del archivo.
        usuario: usuario de conexión, si la base lo pide.
        contrasena: contraseña de ese usuario, si la hay. Solo se usa
            para conectar en el momento; esta función no la guarda
            (guardarla como llave, si se marca al cargar, es de
            quien llama y fuera del proyecto).

    Returns:
        Nombres de las tablas, ordenados.

    Raises:
        ValueError: en lenguaje llano si falta un dato, Access no está
            en Windows, falta el controlador, no se llega al servidor,
            las credenciales no valen o la base no existe.
    """
    tipo_bd(tipo_id)
    _exigir_access_en_windows(tipo_id)
    if tipo_id == "sqlite" and not solo_lectura:
        # Probar el destino no toca el destino (
        # 192): conectar crearía el archivo vacío antes de la
        # confirmación expresa. Si aún no existe no hay tablas que
        # listar; se creará solo al confirmar la escritura, y si la
        # carpeta no existe escribir tampoco podría: se dice ahora.
        ruta = str(base_datos or "").strip()
        if ruta and ruta != ":memory:":
            from pathlib import Path

            destino = Path(ruta)
            if not destino.exists():
                if not destino.parent.exists():
                    raise ValueError(
                        "No se ha podido abrir el archivo SQLite: "
                        "comprueba que la ruta existe y que la "
                        "aplicación puede escribir en esa carpeta. "
                        "No se ha creado nada.")
                return []
    url = _url_bd(
        tipo_id, servidor, puerto, base_datos, usuario, contrasena,
        direccion_fijada, solo_lectura=solo_lectura)
    try:
        if tipo_id == "sybase":
            return _tablas_sybase(url)
        motor = _motor(url, tipo_id, direccion_fijada, solo_lectura=solo_lectura)
        try:
            return _tablas_con_motor(motor, tipo_id)
        finally:
            motor.dispose()
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(explicar_error_bd(exc, tipo_id, servidor, puerto)) from exc


def _valor_en_bruto(valor: Any) -> Any:
    """Deja un valor de la base como valor de celda en bruto para JSON.

    Args:
        valor: valor tal cual lo devolvió el controlador.

    Returns:
        El valor tal cual si ya es texto, número, booleano o None (sin
        limpiar espacios ni corregir textos); fechas y horas como texto
        ISO, decimales como número, bytes de texto como texto y el resto
        de bytes como hexadecimal «0x…» para no perderlos.
    """
    if valor is None or isinstance(valor, (str, int, float, bool)):
        return valor
    if isinstance(valor, (datetime, date, time)):
        return valor.isoformat()
    if isinstance(valor, Decimal):
        return float(valor)
    if isinstance(valor, (bytes, bytearray, memoryview)):
        crudos = bytes(valor)
        try:
            return crudos.decode("utf-8")
        except UnicodeDecodeError:
            return "0x" + crudos.hex()
    if isinstance(valor, (UUID, timedelta)):
        return str(valor)
    return str(valor)


def _leer_tabla_sybase(url: str, tabla: str) -> tuple[list[str], list[dict]]:
    """Lee una tabla SAP ASE ya validada contra las tablas existentes.

    Args:
        url: URL construida por ``construir_url_bd`` para SAP ASE.
        tabla: nombre de tabla existente (validado por quien llama).

    Returns:
        Par (columnas, filas) con los valores en bruto.
    """
    conexion = _conectar_sybase(url)
    try:
        cursor = conexion.cursor()
        cursor.execute("SET QUOTED_IDENTIFIER ON")
        citado = '"' + tabla.replace('"', '""') + '"'
        cursor.execute(f"SELECT * FROM {citado}")
        columnas = [descripcion[0] for descripcion in cursor.description]
        filas = [
            {columna: _valor_en_bruto(valor) for columna, valor in zip(columnas, fila, strict=True)}
            for fila in cursor.fetchall()
        ]
        return columnas, filas
    finally:
        conexion.close()


def leer_tabla_bd(
    tipo_id: str,
    servidor: str | None = None,
    puerto: int | None = None,
    base_datos: str | None = None,
    usuario: str | None = None,
    contrasena: str | None = None,
    tabla: str | None = None,
    direccion_fijada: str | None = None,
) -> tuple[list[str], list[dict]]:
    """Lee una tabla entera en bruto, sin limpiar ni convertir textos.

    La tabla se valida contra las tablas que existen en esa base: no se
    acepta SQL libre, solo un nombre de tabla real, y la lectura es un
    ``select`` sobre las columnas reflejadas sin tipo declarado
    (identificador citado por el dialecto; en SAP ASE, citado a mano tras la misma validación).

    Args:
        tipo_id: identificador del tipo (ver ``TIPOS_BD``).
        servidor: servidor (tipos de servidor); en archivo, None.
        puerto: puerto; si falta, el habitual del tipo.
        base_datos: nombre de la base o ruta del archivo.
        usuario: usuario de conexión, si la base lo pide.
        contrasena: contraseña de ese usuario, si la hay. Solo se usa
            para conectar en el momento; esta función no la guarda
            (guardarla como llave, si se marca al cargar, es de
            quien llama y fuera del proyecto).
        tabla: nombre de la tabla a leer (en PostgreSQL puede llevar
            esquema: ``esquema.tabla``).

    Returns:
        Par (columnas, filas): nombres de columna en orden y filas como
        dicts con todas las columnas y los valores tal cual están en la
        base (fechas como texto ISO y decimales como número, para JSON).

    Raises:
        ValueError: en lenguaje llano si falta un dato, la tabla no
            existe en esa base, Access no está en Windows o la conexión
            falla (controlador, red, credenciales o base inexistente).
    """
    tipo_bd(tipo_id)
    _exigir_access_en_windows(tipo_id)
    if not tabla or not str(tabla).strip():
        raise ValueError("Falta elegir la tabla que quieres traer.")
    nombre_tabla = str(tabla).strip()
    # Leer siempre en solo lectura reforzado donde el motor lo
    # permite; no hay parámetro para leer escribiendo.
    url = _url_bd(
        tipo_id, servidor, puerto, base_datos, usuario, contrasena,
        direccion_fijada, solo_lectura=True)
    try:
        if tipo_id == "sybase":
            existentes = _tablas_sybase(url)
            if nombre_tabla not in existentes:
                raise ValueError(
                    f"La tabla «{nombre_tabla}» no existe en esa base de datos. "
                    "Elige una de las tablas de la lista."
                )
            return _leer_tabla_sybase(url, nombre_tabla)
        motor = _motor(url, tipo_id, direccion_fijada, solo_lectura=True)
        try:
            existentes = _tablas_con_motor(motor, tipo_id)
            if tipo_id in _MOTORES_PLEGADO_MAYUSCULAS:
                # El nombre listado puede venir en minúsculas y la tabla
                # real estar en mayúsculas (creada sin citar) o en
                # minúsculas (creada citada): se resuelve el nombre
                # real desde el catálogo y se cita ese. Citar el nombre
                # listado tal cual no encuentra la tabla creada sin
                # citar (probado contra Firebird 3.0 real).
                resuelta = _resolver_tabla_real(motor, tipo_id, nombre_tabla)
                if resuelta is None:
                    raise ValueError(
                        f"La tabla «{nombre_tabla}» no existe en esa base de datos. "
                        "Elige una de las tablas de la lista."
                    )
                nombre_real, columnas_reales = resuelta
                columnas = [_nombre_visible(columna) for columna in columnas_reales]
                tabla_sql = Table(
                    quoted_name(nombre_real, True),
                    MetaData(),
                    *[Column(quoted_name(columna, True), NullType) for columna in columnas_reales],
                )
                with motor.connect() as conexion:
                    filas = [
                        {
                            visible: _valor_en_bruto(fila._mapping[real])
                            for visible, real in zip(columnas, columnas_reales, strict=True)
                        }
                        for fila in conexion.execute(select(tabla_sql))
                    ]
                return columnas, filas
            if nombre_tabla not in existentes:
                if tipo_id in _MOTORES_NOMBRE_INSENSIBLE:
                    por_minusculas = {nombre.casefold(): nombre for nombre in existentes}
                    listada = por_minusculas.get(nombre_tabla.casefold())
                    if listada is not None:
                        nombre_tabla = listada
                if nombre_tabla not in existentes:
                    raise ValueError(
                        f"La tabla «{nombre_tabla}» no existe en esa base de datos. "
                        "Elige una de las tablas de la lista."
                    )
            # Se reflejan solo los nombres de columna y se lee con tipos
            # nulos (NullType): si se reflejaran los tipos, SQLAlchemy
            # intentaría convertir cada valor al tipo declarado y un
            # «NO ES UN NÚMERO» en una columna numérica (SQLite lo permite)
            # o una fecha imposible reventarían la llegada en bruto.
            inspector = inspect(motor)
            if tipo_id == "postgres" and "." in nombre_tabla:
                esquema, nombre = nombre_tabla.split(".", 1)
            else:
                esquema, nombre = None, nombre_tabla
            columnas = [
                columna["name"]
                for columna in inspector.get_columns(
                    _nombre_reflexion(tipo_id, nombre), schema=esquema
                )
            ]
            tabla_sql = Table(
                nombre,
                MetaData(),
                *[Column(columna, NullType, quote=True) for columna in columnas],
                schema=esquema,
                quote=True,
            )
            with motor.connect() as conexion:
                filas = [
                    {columna: _valor_en_bruto(fila._mapping[columna]) for columna in columnas}
                    for fila in conexion.execute(select(tabla_sql))
                ]
            return columnas, filas
        finally:
            motor.dispose()
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(explicar_error_bd(exc, tipo_id, servidor, puerto)) from exc


# -- Escritura: exportar una salida a una base de datos -------------------
#
# La tabla destino se crea si no existe, con tipos según el esquema
# guardado de la salida; si existe, sus columnas se validan contra las de
# la salida. Los identificadores siempre van citados por dialecto y los
# valores siempre parametrizados: nunca se interpola un valor en el SQL.
# Todo el lote va en una transacción: si una fila falla, no queda media
# escritura (en MySQL/MariaDB y Oracle el CREATE TABLE confirma solo, y
# en Firebird se confirma antes a propósito porque no ve la tabla nueva
# dentro de la misma transacción; en esos casos podría quedar la tabla
# nueva vacía, pero nunca filas a medias).

# Tipo SQL de cada tipo de columna del esquema, por tipo de base. Donde
# un motor no tiene el tipo natural se usa el equivalente seguro: Oracle
# no tiene hora suelta ni booleano en tablas clásicas (texto y NUMBER(1)),
# Db2 y Access guardan el sí/no como número, SQL Server y SAP ASE como
# BIT, y en SAP ASE fecha_hora es DATETIME (TIMESTAMP allí es un sello
# binario de fila, no una fecha) y booleano es BIT.
_TIPOS_SQL_BASE = {
    "texto": "TEXT",
    "email": "TEXT",
    "url": "TEXT",
    "entero": "INTEGER",
    "numero": "NUMERIC",
    "fecha": "DATE",
    "fecha_hora": "TIMESTAMP",
    "hora": "TIME",
    "si_no": "BOOLEAN",
    "booleano": "BOOLEAN",
}

_TIPOS_SQL_POR_BD = {
    "postgres": {},
    # En MySQL NUMERIC sin escala redondea a entero: escala explícita.
    "mysql": {"numero": "DECIMAL(38, 10)", "fecha_hora": "DATETIME", "entero": "BIGINT"},
    "mariadb": {"numero": "DECIMAL(38, 10)", "fecha_hora": "DATETIME", "entero": "BIGINT"},
    "sqlite": {},
    "sqlserver": {
        "texto": "NVARCHAR(MAX)",
        "email": "NVARCHAR(MAX)",
        "url": "NVARCHAR(MAX)",
        "entero": "BIGINT",
        "numero": "DECIMAL(38, 10)",
        "fecha_hora": "DATETIME2",
        "si_no": "BIT",
        "booleano": "BIT",
    },
    "oracle": {
        "texto": "VARCHAR2(4000)",
        "email": "VARCHAR2(4000)",
        "url": "VARCHAR2(4000)",
        "entero": "NUMBER(19)",
        "numero": "NUMBER",
        "hora": "VARCHAR2(8)",
        "si_no": "NUMBER(1)",
        "booleano": "NUMBER(1)",
    },
    "db2": {
        "texto": "VARCHAR(4000)",
        "email": "VARCHAR(4000)",
        "url": "VARCHAR(4000)",
        "entero": "BIGINT",
        "numero": "DECIMAL(38, 10)",
        "si_no": "SMALLINT",
        "booleano": "SMALLINT",
    },
    "firebird": {
        "texto": "VARCHAR(4000)",
        "email": "VARCHAR(4000)",
        "url": "VARCHAR(4000)",
        "entero": "BIGINT",
        "numero": "DOUBLE PRECISION",
    },
    "access": {
        "texto": "LONGTEXT",
        "email": "LONGTEXT",
        "url": "LONGTEXT",
        "entero": "LONG",
        "numero": "DOUBLE",
        "fecha": "DATETIME",
        "fecha_hora": "DATETIME",
        "hora": "DATETIME",
        "si_no": "YESNO",
        "booleano": "YESNO",
    },
    "sybase": {
        "texto": "VARCHAR(4000)",
        "email": "VARCHAR(4000)",
        "url": "VARCHAR(4000)",
        "entero": "BIGINT",
        "numero": "DECIMAL(38, 10)",
        "fecha_hora": "DATETIME",
        "si_no": "BIT",
        "booleano": "BIT",
    },
}

# Nombre seguro para una tabla nueva: letra o guión bajo y después
# letras, números o guiones bajos (con acentos vale; va citado igual).
_PATRON_TABLA_NUEVA = re.compile(r"^[^\W\d]\w*$", re.UNICODE)

# Motores donde el sí/no se escribe como 1/0 y no como booleano.
_SI_NO_COMO_NUMERO = {
    "mysql",
    "mariadb",
    "sqlite",
    "sqlserver",
    "oracle",
    "db2",
    "access",
    "sybase",
}


def _valor_odbc(valor: str) -> str:
    """Escapa un valor para una cadena de conexión ODBC con llaves.

    Args:
        valor: ruta, usuario o contraseña tal cual.

    Returns:
        El valor entre llaves con las llaves internas duplicadas, para
        que un «;» dentro no inyecte otro parámetro de conexión.
    """
    return "{" + valor.replace("}", "}}") + "}"
