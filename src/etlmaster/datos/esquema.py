"""Esquema de la base interna: tablas normalizadas, sin JSON único.

JSON solo guarda lo que es un valor compuesto por naturaleza:
parámetros de un nodo, esquema de una salida, columnas de una fuente
y datos de una fila cargada o de una copia congelada. Las claves
foráneas borran en cascada.
"""

import contextlib
import errno
from collections.abc import Iterator

from sqlalchemy import (
    Column,
    Float,
    ForeignKey,
    Index,
    Integer,
    MetaData,
    String,
    Text,
    text,
)
from sqlalchemy import Table as TablaSql

MENSAJE_SIN_ESPACIO = (
    "No hay espacio suficiente en el disco para guardar esto. "
    "Libera espacio en el disco y vuelve a intentarlo; "
    "lo que ya tenías guardado no se ha tocado."
)



class ErrorEspacioDisco(ValueError):
    """El disco o la base de datos se quedó sin espacio al guardar.

    Es un ``ValueError`` para que cualquier capa que ya traduce errores
    de negocio a texto llano lo enseñe tal cual, sin traza técnica.
    """


def es_error_espacio(error: BaseException) -> bool:
    """Dice si un fallo es por falta de espacio en disco o en la BD.

    Cubre SQLite («database or disk is full»), Postgres («No space
    left on device», SQLSTATE 53100) y el ``OSError`` ENOSPC del
    sistema, también envueltos por SQLAlchemy en ``orig``/``__cause__``.

    Args:
        error: excepción tal cual llegó.

    Returns:
        ``True`` si la causa es falta de espacio.
    """
    vistos: set[int] = set()
    actual: BaseException | None = error
    while actual is not None and id(actual) not in vistos:
        vistos.add(id(actual))
        if isinstance(actual, OSError) and actual.errno == errno.ENOSPC:
            return True
        if getattr(actual, "sqlstate", None) == "53100" or (
            getattr(actual, "pgcode", None) == "53100"
        ):
            return True
        texto = str(actual).lower()
        if (
            "database or disk is full" in texto
            or "no space left on device" in texto
            or "disk full" in texto
            or "could not extend file" in texto
        ):
            return True
        siguiente = getattr(actual, "orig", None) or actual.__cause__ or actual.__context__
        actual = siguiente if isinstance(siguiente, BaseException) else None
    return False


@contextlib.contextmanager
def _sin_espacio_en_llano() -> Iterator[None]:
    """Traduce un fallo por disco lleno a ``ErrorEspacioDisco`` llano.

    La transacción que envuelve ya hizo rollback al salir la excepción:
    lo guardado antes queda intacto y el proyecto se puede abrir.
    """
    try:
        yield
    except ErrorEspacioDisco:
        raise
    except Exception as error:
        if es_error_espacio(error):
            raise ErrorEspacioDisco(MENSAJE_SIN_ESPACIO) from None
        raise


metadatos = MetaData()

tabla_proyectos = TablaSql(
    "proyectos",
    metadatos,
    Column("id", String, primary_key=True),
    Column("nombre", String, nullable=False),
    Column("creado_en", String, nullable=False),
    Column("descripcion", Text, nullable=False, server_default=""),
    Column("archivado", Integer, nullable=False, server_default="0"),
    Column("eliminado_en", String, nullable=True),
)

tabla_fuentes = TablaSql(
    "fuentes",
    metadatos,
    Column("id", String, primary_key=True),
    Column(
        "proyecto_id",
        String,
        ForeignKey("proyectos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("nombre", String, nullable=False),
    Column("tipo_archivo", String, nullable=False),
    Column("huella_sha256", String, nullable=False),
    Column("columnas_json", Text, nullable=False),
    Column("creado_en", String, nullable=False),
    Column("origen", String, nullable=False, server_default="archivo"),
    Column("identidad", String, nullable=False, server_default=""),
    Column("detalle_json", Text, nullable=False, server_default="{}"),
)

tabla_cargas = TablaSql(
    "cargas",
    metadatos,
    Column("id", String, primary_key=True),
    Column(
        "fuente_id",
        String,
        ForeignKey("fuentes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("fecha", String, nullable=False),
    Column("num_filas", Integer, nullable=False),
    Column("aviso_total", Integer, nullable=False),
    # Orden de llegada: el historial se conserva y la última carga es la de
    # mayor orden, aunque dos cargas compartan fecha.
    Column("orden", Integer, nullable=False),
    # Nombres de columna con los que llegó esta carga: el
    # historial se lee con su propio orden aunque la fuente se recargue
    # reordenada, y las filas se guardan como lista sin repetir nombres.
    # NULL en cargas anteriores a la migración 0014.
    Column("columnas_json", String, nullable=True),
)

tabla_filas_cargadas = TablaSql(
    "filas_cargadas",
    metadatos,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column(
        "carga_id",
        String,
        ForeignKey("cargas.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("orden", Integer, nullable=False),
    Column("datos_json", Text, nullable=False),
)

tabla_nodos = TablaSql(
    "nodos",
    metadatos,
    Column("id", String, primary_key=True),
    Column(
        "proyecto_id",
        String,
        ForeignKey("proyectos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("tipo", String, nullable=False),
    Column("accion", String, nullable=True),
    Column(
        "fuente_id",
        String,
        ForeignKey("fuentes.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    ),
    Column("nombre", String, nullable=False),
    # Si la persona puso el nombre o es el «Salida N» por
    # defecto (entonces la salida se presenta con su origen).
    Column("nombre_propio", Integer, nullable=False, server_default="0"),
    Column("parametros_json", Text, nullable=False),
    Column("x", Float, nullable=False),
    Column("y", Float, nullable=False),
    Column("orden", Integer, nullable=False),
    Column(
        "padre_id",
        String,
        ForeignKey("nodos.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    ),
)

tabla_conexiones = TablaSql(
    "conexiones",
    metadatos,
    Column("id", String, primary_key=True),
    Column(
        "proyecto_id",
        String,
        ForeignKey("proyectos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column(
        "origen_id",
        String,
        ForeignKey("nodos.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column(
        "destino_id",
        String,
        ForeignKey("nodos.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("salida", String, nullable=False),
    Column("puerto", Integer, nullable=False),
    Column("modo", String, nullable=False, server_default="copiar"),
    Column("orden", Integer, nullable=False),
)

tabla_salidas = TablaSql(
    "salidas",
    metadatos,
    Column("id", String, primary_key=True),
    Column(
        "proyecto_id",
        String,
        ForeignKey("proyectos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    # Sin clave foránea a nodos a propósito: guardar el flujo sustituye los
    # nodos y la salida (con su esquema guardado) debe sobrevivir a eso.
    Column("nodo_id", String, nullable=False, index=True),
    Column("nombre", String, nullable=False),
    Column("nombre_propio", Integer, nullable=False, server_default="0"),
    # Decimal recordado para exportar esta salida a CSV.
    Column("decimal_csv", String, nullable=False, server_default="coma"),
    Column("esquema_json", Text, nullable=False),
    Column("orden", Integer, nullable=False),
)

tabla_informes = TablaSql(
    "informes",
    metadatos,
    Column("id", String, primary_key=True),
    Column(
        "proyecto_id",
        String,
        ForeignKey("proyectos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    # Exactamente una fuente: salida_id en informe,
    # estadistica y r; pieza_id en la tarjeta enviada desde el banco.
    # pieza_id sin clave foránea a propósito, como salidas.nodo_id:
    # borrar la pieza del banco no borra su tarjeta en silencio, la
    # deja marcada sin origen con su nombre guardado en parámetros.
    Column(
        "salida_id",
        String,
        ForeignKey("salidas.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    ),
    Column("pieza_id", String, nullable=True, index=True),
    Column("nombre", String, nullable=False),
    Column("agrupar_json", Text, nullable=False),
    Column("medida", String, nullable=False),
    Column("campo_medida", String, nullable=True),
    Column("creado_en", String, nullable=False),
    Column("orden", Integer, nullable=False),
    Column("tipo", String, nullable=False, server_default="informe"),
    Column("parametros_json", Text, nullable=False, server_default="{}"),
)

tabla_copias_informe = TablaSql(
    "copias_informe",
    metadatos,
    Column("id", String, primary_key=True),
    Column(
        "informe_id",
        String,
        ForeignKey("informes.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    ),
    Column(
        "proyecto_id",
        String,
        ForeignKey("proyectos.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    ),
    Column("informe_nombre", String, nullable=True),
    Column("fecha", String, nullable=False),
    Column("destino", String, nullable=False),
    Column("formato", String, nullable=False),
    Column("datos_json", Text, nullable=False),
    Column("orden", Integer, nullable=False),
)

tabla_actividad = TablaSql(
    "actividad",
    metadatos,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column(
        "proyecto_id",
        String,
        ForeignKey("proyectos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("fecha", String, nullable=False),
    Column("texto", Text, nullable=False),
    # Firma de la línea (cuenta o «este equipo»). Las
    # líneas anteriores a quedan sin actor y se enseñan
    # «sin registrar quién», sin inventarles firma.
    Column("actor_tipo", String, nullable=True),
    Column("actor_cuenta_id", String, nullable=True),
    Column("actor_correo", String, nullable=True),
    Column("actor_rol", String, nullable=True),
)

# Registro estructurado con «quien».
# Un hecho por fila: tipo cerrado, fecha UTC, actor, texto llano,
# proyecto/panel si aplica y resultado. Sin valores personales,
# sin secretos y sin IP. Borrar el proyecto se lleva sus hechos
# en cascada; los hechos de cuenta viven en la base del gestor
# (servidor.py) y los de proyecto en la base de cada cuenta o en
# la local, asi la copia de cuenta lleva su registro y
# otra cuenta no lista ni lee hechos ajenos. No evoluciona
# «actividad»: la actividad conserva su historial y la retencion
# de 13 meses de los avisos, y la poda de 12 meses del
# registro no la toca.
tabla_registro = TablaSql(
    "registro",
    metadatos,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("fecha", String, nullable=False),
    Column("actor_tipo", String, nullable=False),
    Column("actor_cuenta_id", String, nullable=True),
    Column("actor_correo", String, nullable=True),
    Column("actor_rol", String, nullable=True),
    Column("tipo", String, nullable=False),
    Column("texto", Text, nullable=False),
    Column(
        "proyecto_id",
        String,
        ForeignKey("proyectos.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    ),
    Column("panel_id", String, nullable=True),
    Column("objetivo_correo", String, nullable=True),
    Column(
        "resultado", String, nullable=False, server_default="hecho"),
    Column(
        "detalle_json", Text, nullable=False, server_default="{}"),
)

tabla_ejecuciones = TablaSql(
    "ejecuciones",
    metadatos,
    Column("id", String, primary_key=True),
    Column(
        "proyecto_id",
        String,
        ForeignKey("proyectos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("estado", String, nullable=False),
    Column("iniciada_en", String, nullable=False),
    Column("terminada_en", String, nullable=True),
    Column("duracion_ms", Integer, nullable=False, server_default="0"),
    Column("resumen_json", Text, nullable=False, server_default="{}"),
    Column("registro_json", Text, nullable=False, server_default="[]"),
    Column("orden", Integer, nullable=False),
)

tabla_resultados_paso = TablaSql(
    "resultados_paso",
    metadatos,
    Column("id", String, primary_key=True),
    Column(
        "proyecto_id",
        String,
        ForeignKey("proyectos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column(
        "ejecucion_id",
        String,
        ForeignKey("ejecuciones.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    # Sin clave foránea a nodos: el resultado debe sobrevivir a guardar el
    # lienzo (deshacer hasta el estado ejecutado devuelve el verde).
    Column("nodo_id", String, nullable=False, index=True),
    Column("salida_id", String, nullable=True, index=True),
    Column("huella", String, nullable=False, index=True),
    Column("componentes_json", Text, nullable=False),
    Column("estado", String, nullable=False),
    Column("columnas_json", Text, nullable=False),
    Column("filas_entrada", Integer, nullable=False, server_default="0"),
    Column("filas_salida", Integer, nullable=False, server_default="0"),
    Column("total_filas_error", Integer, nullable=False, server_default="0"),
    Column("errores_previos", Integer, nullable=False, server_default="0"),
    Column("descartadas", Integer, nullable=False, server_default="0"),
    Column("avisos_json", Text, nullable=False, server_default="[]"),
    Column("completo", Integer, nullable=False, server_default="1"),
    Column("bytes_guardados", Integer, nullable=False, server_default="0"),
    Column("duracion_ms", Integer, nullable=False, server_default="0"),
    Column("reutilizado", Integer, nullable=False, server_default="0"),
    Column("creado_en", String, nullable=False),
    Column("orden", Integer, nullable=False),
)

tabla_filas_resultado = TablaSql(
    "filas_resultado",
    metadatos,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column(
        "resultado_id",
        String,
        ForeignKey("resultados_paso.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("clase", String, nullable=False),
    Column("orden", Integer, nullable=False),
    Column("datos_json", Text, nullable=False),
)

# Banco de construcción de resultados: grafo de análisis
# propio, con tablas nuevas. No reutiliza nodos/conexiones ETL: una
# pieza puede producir tabla, cifra, gráfico o texto por puertos
# tipados. JSON solo guarda lo compuesto por naturaleza: parámetros de
# una pieza, su último resultado y la definición declarativa de un
# componente guardado.
tabla_analisis_piezas = TablaSql(
    "analisis_piezas",
    metadatos,
    Column("id", String, primary_key=True),
    Column(
        "proyecto_id",
        String,
        ForeignKey("proyectos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("tipo", String, nullable=False),
    Column("nombre", String, nullable=False),
    Column("parametros_json", Text, nullable=False, server_default="{}"),
    Column("x", Float, nullable=False, server_default="40"),
    Column("y", Float, nullable=False, server_default="40"),
    Column("orden", Integer, nullable=False),
)

tabla_analisis_conexiones = TablaSql(
    "analisis_conexiones",
    metadatos,
    Column("id", String, primary_key=True),
    Column(
        "proyecto_id",
        String,
        ForeignKey("proyectos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column(
        "origen_id",
        String,
        ForeignKey("analisis_piezas.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column(
        "destino_id",
        String,
        ForeignKey("analisis_piezas.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("puerto_origen", String, nullable=False, server_default="tabla"),
    Column("puerto_destino", String, nullable=False, server_default="tabla"),
    # Como en Trabajo: salida correcta o incorrecta y duplicar
    # (copiar, por defecto) o repartir por turnos.
    Column("salida", String, nullable=False, server_default="correcta"),
    Column("modo", String, nullable=False, server_default="copiar"),
    Column("orden", Integer, nullable=False),
)

tabla_analisis_resultados = TablaSql(
    "analisis_resultados",
    metadatos,
    Column("id", String, primary_key=True),
    Column(
        "proyecto_id",
        String,
        ForeignKey("proyectos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column(
        "pieza_id",
        String,
        ForeignKey("analisis_piezas.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("huella", String, nullable=False, index=True),
    Column("estado", String, nullable=False),
    Column("datos_json", Text, nullable=False),
    Column("creado_en", String, nullable=False),
    Column("orden", Integer, nullable=False),
)

tabla_analisis_componentes = TablaSql(
    "analisis_componentes",
    metadatos,
    Column("id", String, primary_key=True),
    Column(
        "proyecto_id",
        String,
        ForeignKey("proyectos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("nombre", String, nullable=False),
    Column("definicion_json", Text, nullable=False),
    Column("creado_en", String, nullable=False),
    Column("orden", Integer, nullable=False),
)


# Programación automática: horario en hora del sistema
# (antes se interpretaba en Europe/Madrid) guardado
# por piezas (frecuencia, hora, minuto, día) para poder enseñarlo en
# llano sin interpretar un cron; la próxima vez y el historial van en
# UTC como el resto de fechas. Borrar el proyecto borra lo suyo.
# Varias horas el mismo día en «horas_json» (lista «HH:MM»);
# hora/minuto siguen siendo la primera, y una fila antigua sin
# horas_json vale por esa única hora, como antes.
tabla_programaciones = TablaSql(
    "programaciones",
    metadatos,
    Column("id", String, primary_key=True),
    Column(
        "proyecto_id",
        String,
        ForeignKey("proyectos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("nombre", String, nullable=False),
    Column("frecuencia", String, nullable=False),
    Column("hora", Integer, nullable=False),
    Column("minuto", Integer, nullable=False),
    Column("dia_semana", Integer, nullable=True),
    Column("dia_mes", Integer, nullable=True),
    Column("horas_json", Text, nullable=True),
    # Destino carpeta declarado (nulos = sin destino, como
    # antes); personales solo si se declaró expresamente.
    Column("destino_carpeta", Text, nullable=True),
    Column("destino_salida_id", String, nullable=True),
    Column("destino_formato", String, nullable=True),
    Column("destino_personales", Integer, nullable=True),
    # Decimal del CSV destino (nulo en destinos anteriores: coma).
    Column("destino_decimal_csv", String, nullable=True),
    # Declaración de destino vigente, para
    # atar el aviso de entrega fallida a la que falló.
    Column("destino_version", Integer, nullable=True),
    Column("activa", Integer, nullable=False, server_default="1"),
    Column("creada_en", String, nullable=False),
    Column("proxima_en", String, nullable=True),
    Column("ultima_en", String, nullable=True),
    Column("orden", Integer, nullable=False),
)

tabla_ejecuciones_programadas = TablaSql(
    "ejecuciones_programadas",
    metadatos,
    Column("id", String, primary_key=True),
    Column(
        "programacion_id",
        String,
        ForeignKey("programaciones.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column(
        "proyecto_id",
        String,
        ForeignKey("proyectos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("origen", String, nullable=False),
    Column("prevista_para", String, nullable=False),
    Column("estado", String, nullable=False),
    Column("iniciada_en", String, nullable=True),
    Column("terminada_en", String, nullable=True),
    Column("resumen", Text, nullable=False, server_default=""),
    Column("error", Text, nullable=False, server_default=""),
    # Dónde quedó el archivo fechado o por qué no se dejó.
    Column("destino_archivo", Text, nullable=True),
    Column("destino_error", Text, nullable=True),
    Column("destino_version", Integer, nullable=True),
    Column("orden", Integer, nullable=False),
)

tabla_dashboard_paneles = TablaSql(
    "dashboard_paneles",
    metadatos,
    Column("id", String, primary_key=True),
    Column(
        "proyecto_id",
        String,
        ForeignKey("proyectos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("nombre", String, nullable=False),
    # Composición del lienzo: valor compuesto validado en el borde
    # (dashboard_paneles.validar_definicion), como parámetros de nodo.
    Column("definicion_json", Text, nullable=False),
    Column("orden", Integer, nullable=False),
    Column("creado_en", String, nullable=False),
    Column("actualizado_en", String, nullable=False),
)

tabla_dashboard_versiones = TablaSql(
    "dashboard_versiones",
    metadatos,
    Column("id", String, primary_key=True),
    Column(
        "panel_id",
        String,
        ForeignKey("dashboard_paneles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("definicion_json", Text, nullable=False),
    Column("motivo", String, nullable=False, server_default=""),
    Column("creada_en", String, nullable=False),
    Column("orden", Integer, nullable=False),
)

# Foto histórica del panel. No es una versión (solo
# composición, restaurable y podada a 30) ni una copia de informe
# (filas congeladas): guarda definición + agregados ya calculados +
# procedencia/frescura de ese momento, inmutable, con retención de
# 13 meses. La automática es una por panel y periodo cerrado: el
# índice único parcial hace la idempotencia en la propia base, no
# solo en código. Las manuales no llevan clave de periodo y pueden
# repetirse.
tabla_dashboard_fotos_panel = TablaSql(
    "dashboard_fotos_panel",
    metadatos,
    Column("id", String, primary_key=True),
    Column(
        "panel_id",
        String,
        ForeignKey("dashboard_paneles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column(
        "proyecto_id",
        String,
        ForeignKey("proyectos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("disparador", String, nullable=False),
    Column("clave_periodo", String, nullable=True),
    Column("granularidad", String, nullable=True),
    Column("periodo_etiqueta", String, nullable=False),
    Column("tomada_en", String, nullable=False),
    Column("definicion_json", Text, nullable=False),
    Column("agregados_json", Text, nullable=False),
    Column("procedencia_json", Text, nullable=False),
    Column("version_esquema", Integer, nullable=False, server_default="1"),
    Column("tamano_bytes", Integer, nullable=False, server_default="0"),
    Column("orden", Integer, nullable=False),
    Index(
        "uq_dashboard_fotos_cierre",
        "panel_id",
        "clave_periodo",
        "granularidad",
        unique=True,
        sqlite_where=text("disparador = 'cierre'"),
        postgresql_where=text("disparador = 'cierre'"),
    ),
)


# Regla de aviso guardada.
# No vive en la definición del panel (el autosave la pisaría): tabla
# propia con el documento de la regla validado en el borde, como la
# definición del panel. Borrar el panel deja la regla declarada sin
# panel de origen (SET NULL, sigue vigilando su cifra fija); borrar
# el proyecto se la lleva en cascada. La salida no es FK: si
# desaparece, la regla queda declarada no evaluable, no borrada en
# silencio. Estado y urgencia en columna para contar activas sin
# abrir documentos; el documento manda en el resto.
tabla_dashboard_reglas_aviso = TablaSql(
    "dashboard_reglas_aviso",
    metadatos,
    Column("id", String, primary_key=True),
    Column(
        "proyecto_id",
        String,
        ForeignKey("proyectos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column(
        "panel_id",
        String,
        ForeignKey("dashboard_paneles.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    ),
    Column("salida_id", String, nullable=False),
    Column("estado", String, nullable=False, server_default="activa"),
    Column("urgencia", String, nullable=False, server_default="menor"),
    Column("regla_json", Text, nullable=False),
    Column("version_esquema", Integer, nullable=False, server_default="1"),
    Column("creada_en", String, nullable=False),
    Column("actualizada_en", String, nullable=False),
    Column("orden", Integer, nullable=False),
)


# Episodio de aviso, un aviso por problema. Tabla
# propia enlazada a la regla: borrar la regla o el proyecto se lleva
# sus episodios en cascada. La unicidad de episodio abierto por
# regla y clave vive en la propia base (índice parcial, patrón foto
# de cierre): reevaluar lo mismo no crea gemelos ni bajo concurrencia.
# La clave de ausencia de una entidad personal es su huella, nunca
# el valor: ningún episodio guarda personales exactos. La
# comprobación por regla fecha el «mirado, no pasa» y el motivo de
# no evaluación, sin crear episodio por mirar.
tabla_dashboard_episodios_aviso = TablaSql(
    "dashboard_episodios_aviso",
    metadatos,
    Column("id", String, primary_key=True),
    Column(
        "proyecto_id",
        String,
        ForeignKey("proyectos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column(
        "regla_id",
        String,
        ForeignKey("dashboard_reglas_aviso.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("clave", String, nullable=False),
    Column("tipo", String, nullable=False),
    Column("estado", String, nullable=False, server_default="abierto"),
    Column("nivel", String, nullable=False, server_default="ambar"),
    Column("urgencia", String, nullable=False, server_default="menor"),
    Column("cifra", Float, nullable=True),
    Column("umbral", Float, nullable=True),
    Column("desde_clave", String, nullable=True),
    Column("desde_etiqueta", String, nullable=True),
    Column("periodo_clave", String, nullable=True),
    Column("periodo_etiqueta", String, nullable=True),
    Column("abierta_en", String, nullable=False),
    Column("ultima_comprobacion_en", String, nullable=False),
    Column("resuelta_en", String, nullable=True),
    Column("cifra_resolucion", Float, nullable=True),
    Column(
        "anterior_id",
        String,
        ForeignKey("dashboard_episodios_aviso.id", ondelete="SET NULL"),
        nullable=True,
    ),
    Column("detalle_json", Text, nullable=False, server_default="{}"),
    Column("version_esquema", Integer, nullable=False, server_default="1"),
    Column("orden", Integer, nullable=False),
    Index(
        "uq_dashboard_episodio_abierto",
        "regla_id",
        "clave",
        unique=True,
        sqlite_where=text("estado = 'abierto'"),
        postgresql_where=text("estado = 'abierto'"),
    ),
)

tabla_dashboard_comprobaciones_aviso = TablaSql(
    "dashboard_comprobaciones_aviso",
    metadatos,
    Column(
        "regla_id",
        String,
        ForeignKey("dashboard_reglas_aviso.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "proyecto_id",
        String,
        ForeignKey("proyectos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("comprobada_en", String, nullable=False),
    Column("resultado", String, nullable=False),
    Column("motivo", Text, nullable=False, server_default=""),
    Column("detalle_json", Text, nullable=False, server_default="{}"),
)


# Silencio del proyecto y resumen diario de lo menor.
# La preferencia vive por proyecto (editor y centro leen la misma
# verdad): fila presente con silencio nulo es «sin silencio»
# elegido; sin fila manda el valor por defecto. El resumen
# es uno por proyecto y día de composición (Europe/Madrid), con
# unicidad en la propia base como la foto de cierre: entrar diez
# veces no crea diez resúmenes y el guardado se relee tal
# cual en el histórico. Su contenido no lleva personales: solo
# títulos cortos ya tapados y cuentas.
tabla_dashboard_preferencias_aviso = TablaSql(
    "dashboard_preferencias_aviso",
    metadatos,
    Column(
        "proyecto_id",
        String,
        ForeignKey("proyectos.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column("silencio_json", Text, nullable=True),
    Column("actualizada_en", String, nullable=False),
)

tabla_dashboard_resumenes_aviso = TablaSql(
    "dashboard_resumenes_aviso",
    metadatos,
    Column("id", String, primary_key=True),
    Column(
        "proyecto_id",
        String,
        ForeignKey("proyectos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("dia", String, nullable=False),
    Column("tramo_desde", String, nullable=True),
    Column("tramo_hasta", String, nullable=False),
    Column("compuesto_en", String, nullable=False),
    Column("visto_en", String, nullable=True),
    Column("contenido_json", Text, nullable=False, server_default="{}"),
    Column("version_esquema", Integer, nullable=False, server_default="1"),
    Index(
        "uq_dashboard_resumen_aviso_dia",
        "proyecto_id",
        "dia",
        unique=True,
    ),
)

# Registro de avisos. Un evento
# por hecho (crear/ajustar/pausar/reactivar/borrar regla, episodio
# abierto/resuelto/visto/pospuesto, deshacer, resumen y silencio),
# con su fecha real UTC, quien sin inventar personas («en este
# equipo» en local, la cuenta duena en servidor) y texto llano sin
# valores personales. regla_id y episodio_id NO son FK a proposito:
# borrar la regla se lleva sus episodios en cascada, pero su
# historia queda declarada como de regla borrada, nunca
# huerfana sin explicacion; borrar el proyecto si se lleva el
# registro entero en cascada. El id autoincremental ordena dos
# hechos en el mismo instante sin pisarse.
tabla_dashboard_registro_aviso = TablaSql(
    "dashboard_registro_aviso",
    metadatos,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column(
        "proyecto_id",
        String,
        ForeignKey("proyectos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("regla_id", String, nullable=True, index=True),
    Column("episodio_id", String, nullable=True, index=True),
    Column("tipo", String, nullable=False),
    Column("fecha", String, nullable=False),
    Column("quien", String, nullable=False),
    Column("texto", Text, nullable=False),
    Column("detalle_json", Text, nullable=False, server_default="{}"),
)


# Marca persistente de personales por
# proyecto y nombre de columna normalizado, unico por proyecto
# (sin gemelas contradictorias). Estado personal/se_puede_ensenar,
# origen propuesta_confirmada/puesta_a_mano y fecha del ultimo
# cambio; creada_en conserva el nacimiento al cambiar de opinion.
# Borrar el proyecto se las lleva en cascada; la papelera no las
# toca y restaurar las devuelve tal cual. Sin valores: solo el
# nombre de la columna y lo confirmado sobre ella.
tabla_dashboard_marcas_personales = TablaSql(
    "dashboard_marcas_personales",
    metadatos,
    Column("id", String, primary_key=True),
    Column(
        "proyecto_id",
        String,
        ForeignKey("proyectos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("nombre", String, nullable=False),
    Column("nombre_normalizado", String, nullable=False),
    Column("estado", String, nullable=False),
    Column("origen", String, nullable=False),
    Column("fecha", String, nullable=False),
    Column("creada_en", String, nullable=False),
    Column(
        "version_esquema", Integer, nullable=False,
        server_default="1"),
    Index(
        "uq_dashboard_marca_personal_proyecto_columna",
        "proyecto_id",
        "nombre_normalizado",
        unique=True,
    ),
)


# Asistente de proteccion
# «Proteger tu panel, paso a paso» la primera vez que se abre el
# Dashboard de un proyecto, una sola vez por proyecto. La fila
# existe solo cuando la persona lo termino o lo salto (cerrarlo
# tambien cuenta como saltado, declarado): sin fila, aun no ha
# saltado o sigue pendiente. Pasos saltados en JSON cerrado
# (acceso/personales/copia) para que la tarjeta de Ajustes declare
# que quedo sin revisar sin inventar confirmaciones. Borrar el
# proyecto se la lleva en cascada; en servidor cada cuenta tiene
# su base, asi que la primera vez es por proyecto y cuenta.
tabla_dashboard_proteccion_proyecto = TablaSql(
    "dashboard_proteccion_proyecto",
    metadatos,
    Column(
        "proyecto_id",
        String,
        ForeignKey("proyectos.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column("resultado", String, nullable=False),
    Column(
        "pasos_saltados_json", Text, nullable=False,
        server_default="[]"),
    Column("fecha", String, nullable=False),
    Column(
        "version_esquema", Integer, nullable=False,
        server_default="1"),
)
