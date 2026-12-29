"""Pruebas de configuración y copias de seguridad."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

from etlmaster.servidor.config import obtener_config
from etlmaster.servidor.copias import guardar_estado, leer_estado, toca_automatica


def test_config_por_defecto() -> None:
    """La configuración por defecto escucha en local."""
    config = obtener_config()
    assert config.host in {"127.0.0.1", "localhost", "0.0.0.0"}


def test_estado_copia_ida_y_vuelta(tmp_path: Path) -> None:
    """El estado de la copia se guarda y se lee igual."""
    guardar_estado(tmp_path, {"ultima_manual": "2026-12-26T09:00:00+00:00"})
    estado = leer_estado(tmp_path)
    assert estado["ultima_manual"] == "2026-12-26T09:00:00+00:00"


def test_toca_automatica() -> None:
    """Sin automática previa toca; con una reciente, no."""
    ahora = datetime(2026, 12, 26, 9, 0, tzinfo=UTC)
    assert toca_automatica({}, ahora)
    reciente = {"ultima_automatica": (ahora - timedelta(hours=2)).isoformat()}
    assert not toca_automatica(reciente, ahora)
