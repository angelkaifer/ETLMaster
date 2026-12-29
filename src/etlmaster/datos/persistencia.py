"""Persistencia con SQLAlchemy Core: tablas normalizadas, sin JSON único.

El flujo vive en tablas de nodos y conexiones; JSON solo guarda lo que es
un valor compuesto por naturaleza: parámetros de un nodo, esquema de una
salida, columnas de una fuente y datos de una fila cargada o de una copia
congelada. Las fechas se guardan como texto ISO en UTC y vuelven como
``datetime`` conscientes de zona. SQLite es el almacén por defecto y
Postgres entra por la misma URL de SQLAlchemy, sin cambiar código.

Las claves foráneas borran en cascada: borrar un proyecto borra todo lo
suyo en una transacción, borrar una fuente borra sus cargas, sus filas y
su nodo del lienzo, y borrar una salida o un informe conserva el
registro de sus copias congeladas (fecha y destino) en el proyecto.

``guardar_flujo`` y ``guardar_salidas`` sustituyen el conjunto de forma
atómica pero actualizando en sitio las filas que siguen existiendo: así,
guardar el flujo no rompe las salidas ni guardar las salidas borra los
informes que cuelgan de una salida que continúa.
"""

from typing import Any

from sqlalchemy import (
    create_engine,
    event,
)
from sqlalchemy.pool import StaticPool

from .repositorio_actividad import _Parte as _ParteActividad
from .repositorio_banco import _Parte as _ParteBanco
from .repositorio_dashboard import _Parte as _ParteDashboard
from .repositorio_proyectos import _Parte as _ParteProyectos


class RepositorioSql(
    _ParteProyectos,
    _ParteActividad,
    _ParteBanco,
    _ParteDashboard,
):
    """Guarda y lee proyectos, flujos y resultados en la base interna."""


def crear_repositorio(url: str) -> RepositorioSql:
    """Crea el repositorio sobre la URL indicada, con las tablas listas.

    Args:
        url: URL de SQLAlchemy; SQLite por defecto
            (``sqlite:///etlmaster.db``) o Postgres con
            ``postgresql+psycopg://…``.

    Returns:
        RepositorioSql listo para usar.
    """
    try:
        return _crear_repositorio(url)
    except ValueError:
        raise
    except Exception as exc:
        # Arranque con la base corrupta, sin permiso o inalcanzable: la
        # persona que abre ETLMaster merece una explicación llana y
        # qué hacer, no una traza técnica. No se borra ni se toca nada.
        raise ValueError(
            "No se ha podido abrir la base de datos de la aplicación. "
            "Si es el archivo local (etlmaster.db), puede estar corrupto "
            "o en una carpeta sin permiso de escritura: haz una copia, "
            "renómbralo y vuelve a arrancar para empezar de cero, o "
            "revisa ETLMASTER_DATABASE_URL en el .env. "
            f"Detalle para soporte: {type(exc).__name__}."
        ) from None


def _crear_repositorio(url: str) -> RepositorioSql:
    """Crea el motor y el repositorio sin traducir errores."""
    if url.startswith("sqlite"):
        if ":memory:" in url:
            motor = create_engine(
                url,
                connect_args={"check_same_thread": False},
                poolclass=StaticPool,
            )
        else:
            # La carpeta se crea desde la ruta resuelta de la base,
            # también escrita como URI file: de SQLite: partir la
            # URL a mano creaba carpetas basura («file:/…») en el
            # directorio actual sin tocar la de la base.
            from etlmaster.programacion.cerrojo_programador import ruta_base_sqlite

            ruta_base = ruta_base_sqlite(url)
            if ruta_base is not None and "mode=ro" not in url \
                    and "immutable=1" not in url:
                ruta_base.parent.mkdir(parents=True, exist_ok=True)
            motor = create_engine(url, connect_args={"check_same_thread": False})

        @event.listens_for(motor, "connect")
        def _activar_claves_foraneas(conexion_dbapi: Any, _registro: Any) -> None:
            cursor = conexion_dbapi.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            # Bases nuevas: las páginas podadas pueden volver al disco
            # con incremental_vacuum. En una base ya creada este pragma
            # no cambia nada hasta un VACUUM completo, que no forzamos.
            cursor.execute("PRAGMA auto_vacuum=INCREMENTAL")
            # WAL + synchronous NORMAL: escribir cargas grandes deja de
            # esperar al disco en cada transacción sin perder seguridad
            # razonable para una aplicación local de un solo usuario.
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA synchronous=NORMAL")
            cursor.execute("PRAGMA cache_size=-64000")
            cursor.execute("PRAGMA temp_store=MEMORY")
            cursor.close()

    else:
        motor = create_engine(url, pool_pre_ping=True)
    return RepositorioSql(motor)
