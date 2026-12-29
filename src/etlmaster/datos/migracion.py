"""Migración de la base interna hasta la última versión, conservando datos."""

from pathlib import Path
from typing import Any

from sqlalchemy.engine import Engine


def _configuracion_alembic() -> Any:
    """Configuración de Alembic apuntando a las migraciones del paquete.

    Returns:
        Config de Alembic lista para upgrade/stamp programáticos.
    """
    from alembic.config import Config

    configuracion = Config()
    configuracion.set_main_option("script_location", str(Path(__file__).parent / "migraciones"))
    return configuracion


def aplicar_migraciones(motor: Engine) -> None:
    """Deja el esquema en la última versión con Alembic, conservando datos.

    Sustituye a la antigua migración suave manual. Casos:

    - Base nueva: se crean las tablas migrando hasta la última versión.
    - Base de una versión anterior sin ``alembic_version``: se reconoce
      su nivel por las columnas presentes (sin ``fuentes.origen`` es la
      0.1; con ella, la 0.2–0.6), se marca esa revisión y se migra.
    - Base ya versionada: se migra hasta la última versión.

    Args:
        motor: motor de SQLAlchemy ya configurado.
    """
    from alembic import command
    from sqlalchemy import inspect as inspeccionar

    inspector = inspeccionar(motor)
    tablas = set(inspector.get_table_names())
    configuracion = _configuracion_alembic()
    with motor.begin() as conexion:
        configuracion.attributes["connection"] = conexion
        if "alembic_version" not in tablas and "proyectos" in tablas:
            columnas_fuentes = {columna["name"] for columna in inspector.get_columns("fuentes")}
            nivel = "0002" if "origen" in columnas_fuentes else "0001"
            command.stamp(configuracion, nivel)
        command.upgrade(configuracion, "head")
