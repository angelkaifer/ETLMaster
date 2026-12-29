"""Escritores: SQLite, Avro, Parquet, Feather y ORC."""


import io
import json
import math
import re
import sqlite3
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from etlmaster.dominio.tipos import Tabla


from etlmaster.entrada.formatos_columnares import _NOMBRE_FORMATO_PYARROW, _pyarrow
from etlmaster.entrada.formatos_comun import Valor

from .escritores_texto import (
    _exigir_entero_cabe_en_doble,
    _exigir_sin_controles,
    _nombres_tabla,
    _numero_limpio,
    _valor_texto,
)


def _columna_encaja(tipo: str, valores: list[Valor]) -> bool:
    """True si todos los valores no vacíos encajan en el tipo de columna.

    Decide el tipo físico al escribir formatos con esquema (SQLite,
    Avro, Parquet): si algún valor no encaja («NO ES NUMERO» en una
    columna número, un texto «20.00» donde se espera número), la columna
    sale como texto con los valores tal cual, sin convertir en silencio.
    """
    for valor in valores:
        if valor is None:
            continue
        if tipo == "entero":
            if isinstance(valor, bool) or not isinstance(valor, int):
                return False
            if not -(2**63) <= valor < 2**63:  # long de Avro / int64 de Arrow
                return False
        elif tipo in ("numero", "porcentaje", "duracion"):
            if isinstance(valor, bool) or not isinstance(valor, (int, float)):
                return False
            if isinstance(valor, int) and abs(valor) > 2**63:
                return False
            if isinstance(valor, float) and not math.isfinite(valor):
                return False
        elif tipo == "si_no":
            if not isinstance(valor, bool):
                return False
        elif not isinstance(valor, str):
            return False
    return True


def _tipos_salida(tabla: "Tabla") -> list[tuple[str, str, bool]]:
    """Por columna: (nombre, tipo del esquema, encaja todo en ese tipo)."""
    return [
        (
            columna.nombre,
            columna.tipo,
            _columna_encaja(columna.tipo, [fila.get(columna.nombre) for fila in tabla.filas]),
        )
        for columna in tabla.columnas
    ]


def escribir_sqlite(tabla: "Tabla") -> bytes:
    """Escribe una tabla como archivo SQLite con una tabla «Datos».

    Tipos según el esquema de la salida: entero → INTEGER, número →
    REAL, sí/no → INTEGER (1/0), el resto (texto, fecha, correo…) →
    TEXT. Coherente con exportar a base de datos y aprovechando
    que en un archivo SQLite propio cabe texto en una columna tipada: un
    valor que no encaja en el tipo de su columna («NO ES NUMERO» en una
    columna número) se guarda como su texto original en esa misma
    columna, sin convertirlo ni perderlo, y los que encajan salen con
    su tipo. None sale NULL. Ojo: por la afinidad de tipos de SQLite,
    un texto que parece número («20.00») guardado en columna REAL se
    lee de vuelta como el número 20.0 (mismo valor, sin los ceros).
    Los nombres de columna van entrecomillados tal cual.
    """
    _exigir_sin_controles(tabla, "SQLite", "surrogado")
    vistas_ascii: dict[str, str] = {}
    for columna in _nombres_tabla(tabla):
        # SQLite no distingue mayúsculas ASCII en nombres de columna:
        # «A» y «a» chocan al crear la tabla (error técnico crudo).
        clave_ascii = "".join(
            chr(ord(letra) + 32) if "A" <= letra <= "Z" else letra for letra in columna
        )
        if clave_ascii in vistas_ascii:
            raise ValueError(
                f"Las columnas «{vistas_ascii[clave_ascii]}» y «{columna}» se "
                "distinguen solo por mayúsculas y SQLite las considera la "
                "misma columna: no puede guardar las dos. Renombra una en "
                "el lienzo o descarga la salida en CSV o JSON, donde sí "
                "caben. No se ha descargado nada a medias."
            )
        vistas_ascii[clave_ascii] = columna
    for columna in _nombres_tabla(tabla):
        if "\x00" in columna:
            raise ValueError(
                f"La columna «{columna}» trae un carácter de control "
                "(U+0000) en su nombre y SQLite no puede guardar un "
                "nombre así. Renombra esa columna en el lienzo o "
                "descarga la salida en JSON, donde llega escapado y "
                "entero. No se ha descargado nada a medias."
            )
    conexion = sqlite3.connect(":memory:")
    try:
        tipos = {columna.nombre: columna.tipo for columna in tabla.columnas}
        definiciones = []
        for nombre, tipo in tipos.items():
            if tipo == "entero" and any(
                isinstance(fila.get(nombre), int)
                and not isinstance(fila.get(nombre), bool)
                and not -(2**63) <= fila.get(nombre) < 2**63  # type: ignore[operator]
                for fila in tabla.filas
            ):
                # Un entero que no cabe en INTEGER: la columna sale
                # TEXT o la afinidad lo convertiría en REAL aproximado.
                definiciones.append(f'"{nombre.replace(chr(34), chr(34) * 2)}" TEXT')
                continue
            valores_columna = [fila.get(nombre) for fila in tabla.filas]
            if tipo in ("entero", "numero", "porcentaje", "duracion") and any(
                isinstance(v, str)
                or (
                    tipo != "entero"
                    and isinstance(v, int)
                    and not isinstance(v, bool)
                    and abs(v) > 2**53
                )
                for v in valores_columna
            ):
                # Sin tipo declarado (afinidad BLOB): cada valor conserva
                # su clase de almacenamiento, número o texto fiel.
                definiciones.append(f'"{nombre.replace(chr(34), chr(34) * 2)}"')
                continue
            fisico = {
                "entero": "INTEGER",
                "numero": "REAL",
                "porcentaje": "REAL",
                "duracion": "REAL",
                "si_no": "INTEGER",
            }.get(tipo, "TEXT")
            definiciones.append(f'"{nombre.replace(chr(34), chr(34) * 2)}" {fisico}')
        conexion.execute(f'CREATE TABLE "Datos" ({", ".join(definiciones)})')
        columnas = _nombres_tabla(tabla)
        for fila in tabla.filas:
            valores: list[Any] = []
            for columna in columnas:
                valor = fila.get(columna)
                tipo = tipos[columna]
                if valor is None:
                    valores.append(None)
                elif tipo == "si_no" and isinstance(valor, bool):
                    valores.append(1 if valor else 0)
                elif isinstance(valor, bool):
                    valores.append("sí" if valor else "no")
                elif isinstance(valor, int) and not -(2**63) <= valor < 2**63:
                    # Fuera del INTEGER de SQLite: texto fiel en la
                    # misma columna, sin OverflowError ni perderlo.
                    valores.append(str(valor))
                elif isinstance(valor, float) and not math.isfinite(valor):
                    # SQLite guarda NaN como NULL: el valor se fundía
                    # con el vacío en silencio. Como texto fiel
                    # («nan»/«inf»), igual que en JSON o XLSX.
                    valores.append(str(valor))
                else:
                    # Encaje o no: tal cual (float sin ruido binario).
                    # SQLite guarda el texto que no encaja en la columna
                    # tipada sin convertirlo.
                    valores.append(_numero_limpio(valor) if isinstance(valor, float) else valor)
            marcas = ", ".join("?" for _ in columnas)
            conexion.execute(f'INSERT INTO "Datos" VALUES ({marcas})', valores)
        conexion.commit()
        return conexion.serialize()
    finally:
        conexion.close()


def _nombre_campo_avro(nombre: str, usados: set[str]) -> str:
    """Nombre de campo Avro válido desde un nombre de columna cualquiera."""
    limpio = re.sub(r"[^A-Za-z0-9_]", "_", nombre)
    if not limpio or limpio[0].isdigit():
        limpio = "c_" + limpio
    base, sufijo = limpio, 2
    while limpio in usados:
        limpio = f"{base}_{sufijo}"
        sufijo += 1
    usados.add(limpio)
    return limpio


def escribir_avro(tabla: "Tabla") -> bytes:
    """Escribe una tabla como Avro con fastavro y esquema desde la salida.

    Mapeo: entero → ``long``, número → ``double``, sí/no → ``boolean``
    y el resto → ``string``; todo admite nulos (None). Si algún valor no
    encaja en el tipo de su columna, esa columna entera sale como
    ``string`` con los valores tal cual (sin convertir en silencio).
    Avro no admite espacios ni acentos en nombres de campo: se
    sustituyen por «_» y el nombre original queda en la documentación
    del campo, desde donde ETLMaster lo restaura al releer.
    """
    import fastavro

    _exigir_sin_controles(tabla, "Avro", "surrogado")
    _exigir_entero_cabe_en_doble(tabla, "Avro")
    usados: set[str] = set()
    campos = []
    plan: list[tuple[str, str, str, bool]] = []
    for nombre, tipo, encaja in _tipos_salida(tabla):
        campo = _nombre_campo_avro(nombre, usados)
        tipo_avro = (
            {
                "entero": "long",
                "numero": "double",
                "porcentaje": "double",
                "duracion": "double",
                "si_no": "boolean",
            }.get(tipo, "string")
            if encaja
            else "string"
        )
        campos.append(
            {
                "name": campo,
                "type": ["null", tipo_avro],
                "default": None,
                "doc": "etlmaster:nombre-original:" + json.dumps(nombre, ensure_ascii=False),
            }
        )
        plan.append((nombre, campo, tipo_avro, encaja))
    for nombre, _campo, _tipo_avro, _encaja in plan:
        # Aunque la columna saldría como texto por no encajar, un
        # entero declarado que no cabe en el long de Avro se rechaza
        # en llano: cambiarle el tipo en silencio es perder el dato.
        if (tabla.columna(nombre) and tabla.columna(nombre).tipo == "entero") and any(
            isinstance(fila.get(nombre), int)
            and not isinstance(fila.get(nombre), bool)
            and not (-(2**63) <= fila.get(nombre) <= 2**63 - 1)  # type: ignore[operator]
            for fila in tabla.filas
        ):
            raise ValueError(
                f"La columna «{nombre}» trae un entero demasiado grande "
                "para Avro (su entero llega hasta 9.223.372.036.854.775.807) "
                "y no se puede guardar sin cambiarlo. Descarga la salida "
                "en CSV o JSON, donde sale entero, o pasa la columna a "
                "texto si es un código; no se ha descargado nada a medias."
            )
    esquema = {"type": "record", "name": "Datos", "fields": campos}
    registros = []
    for fila in tabla.filas:
        registro: dict[str, Any] = {}
        for nombre, campo, tipo_avro, _encaja in plan:
            valor = fila.get(nombre)
            if valor is None:
                registro[campo] = None
            elif tipo_avro == "string":
                registro[campo] = _valor_texto(valor)
            elif tipo_avro == "double":
                registro[campo] = float(_numero_limpio(float(valor)))  # type: ignore[arg-type]
            else:
                registro[campo] = valor
        registros.append(registro)
    destino = io.BytesIO()
    fastavro.writer(destino, esquema, registros)
    return destino.getvalue()


def _tabla_pyarrow(tabla: "Tabla", formato: str) -> Any:
    """Tabla Arrow desde la salida, o error llano si falta el extra.

    Mapeo: entero → int64, número → float64, sí/no → bool y el resto
    (texto, fecha, correo…) → string con el valor tal cual; None es
    nulo. Si algún valor no encaja en el tipo de su columna, esa columna
    entera sale como string con los valores tal cual.
    """
    pa = _pyarrow(
        f"salida.{formato}", exportando=True,
        formato=_NOMBRE_FORMATO_PYARROW.get(formato, formato.upper()),
    )
    _exigir_sin_controles(tabla, formato.upper(), "surrogado")
    datos: dict[str, list[Any]] = {}
    tipos_arrow: dict[str, Any] = {}
    for nombre, tipo, encaja in _tipos_salida(tabla):
        valores = [fila.get(nombre) for fila in tabla.filas]
        if tipo == "entero":
            if any(
                isinstance(v, int) and not isinstance(v, bool) and not (-(2**63) <= v <= 2**63 - 1)
                for v in valores
            ):
                raise ValueError(
                    f"La columna «{nombre}» trae un entero demasiado grande "
                    f"para {formato.upper()} (su entero llega hasta "
                    "9.223.372.036.854.775.807) y no se puede guardar sin "
                    "cambiarlo. Descarga la salida en CSV o JSON, donde "
                    "sale entero, o pasa la columna a texto si es un "
                    "código; no se ha descargado nada a medias."
                )
            if encaja:
                datos[nombre] = valores
                tipos_arrow[nombre] = pa.int64()
            else:
                datos[nombre] = [None if v is None else _valor_texto(v) for v in valores]
                tipos_arrow[nombre] = pa.string()
        elif encaja and tipo in ("numero", "porcentaje", "duracion"):
            datos[nombre] = [
                None if v is None else float(_numero_limpio(float(v))) for v in valores
            ]  # type: ignore[arg-type]
            tipos_arrow[nombre] = pa.float64()
        elif encaja and tipo == "si_no":
            datos[nombre] = valores
            tipos_arrow[nombre] = pa.bool_()
        else:
            datos[nombre] = [None if v is None else _valor_texto(v) for v in valores]
            tipos_arrow[nombre] = pa.string()
    esquema = pa.schema([(nombre, tipos_arrow[nombre]) for nombre in datos])
    return pa.table(datos, schema=esquema)


def escribir_parquet(tabla: "Tabla") -> bytes:
    """Escribe Parquet con pyarrow (extra «parquet»); ver ``_tabla_pyarrow``."""
    _pyarrow("salida.parquet", exportando=True, formato="Parquet")
    import pyarrow.parquet as pq

    destino = io.BytesIO()
    pq.write_table(_tabla_pyarrow(tabla, "parquet"), destino)
    return destino.getvalue()


def escribir_feather(tabla: "Tabla") -> bytes:
    """Escribe Feather/Arrow IPC con pyarrow (extra «parquet»)."""
    _pyarrow("salida.feather", exportando=True, formato="Feather")
    import pyarrow.feather as feather

    destino = io.BytesIO()
    feather.write_feather(_tabla_pyarrow(tabla, "feather"), destino)
    return destino.getvalue()


def escribir_orc(tabla: "Tabla") -> bytes:
    """Escribe ORC con pyarrow (extra «parquet»); ver ``_tabla_pyarrow``."""
    _pyarrow("salida.orc", exportando=True, formato="ORC")
    import pyarrow.orc as orc

    destino = io.BytesIO()
    orc.write_table(_tabla_pyarrow(tabla, "orc"), destino)
    return destino.getvalue()


# ---------------------------------------------------------------------------
# Copia congelada en PDF: escritor propio, sin dependencias.
# PDF 1.4 mínimo y correcto: fuentes base Helvetica (WinAnsi), tabla paginada
# con cabecera repetida y pie con número de página. El texto se codifica en
# cp1252, que cubre el español completo; lo que no quepa sale como «?».
# ---------------------------------------------------------------------------


