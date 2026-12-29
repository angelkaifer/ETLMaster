"""Pruebas de horarios de programación y avisos del sistema."""

from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from etlmaster.programacion.llaves import referencia_fuente
from etlmaster.programacion.notificaciones import comando_notificacion
from etlmaster.programacion.programacion import Horario, proxima_ejecucion

MADRID = ZoneInfo("Europe/Madrid")


def test_proxima_ejecucion_diaria() -> None:
    """Cada día a las 07:30: antes de la hora toca hoy, después mañana."""
    horario = Horario(frecuencia="diaria", hora=7, minuto=30)
    antes = datetime(2026, 12, 26, 5, 0, tzinfo=UTC)
    despues = datetime(2026, 12, 26, 8, 0, tzinfo=UTC)
    assert proxima_ejecucion(horario, antes, MADRID).astimezone(MADRID).day == 26
    assert proxima_ejecucion(horario, despues, MADRID).astimezone(MADRID).day == 27


def test_referencia_fuente() -> None:
    """La referencia de una fuente es estable y lleva su id."""
    assert "fuente-1" in referencia_fuente("fuente-1")


def test_comando_notificacion_linux() -> None:
    """En Linux el aviso va por notify-send con título y mensaje."""
    comando = comando_notificacion("ETLMaster", "Pasada terminada", sistema="Linux")
    assert comando is not None
    assert "ETLMaster" in " ".join(comando)
