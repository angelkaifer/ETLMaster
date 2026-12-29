"""Al terminar la visita no queda ningún ejemplo creado por ella."""

from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
VISITA = (RAIZ / "frontend" / "comun" / "visita-guiada.js") \
    .read_text(encoding="utf-8")


def test_solo_se_borra_el_ejemplo_creado_por_esta_visita() -> None:
    """Se guarda su id al crearlo y se borra ese id al cerrar."""
    assert "ejemploCreadoId = ejemplo.id;" in VISITA
    assert 'borrarEjemploDelTodo(ejemploCreadoId)' in VISITA
    assert 'encodeURIComponent(id)' in VISITA
    assert '{ method: "DELETE" }' in VISITA
    # Con proyecto activo no se crea ejemplo: nada que borrar.
    assert "if (typeof estado === \"undefined\" || " \
        "estado.proyectoId) return;" in VISITA


def test_al_cerrar_queda_proyectos_sin_proyecto_activo() -> None:
    """Se suelta el activo y se recarga la lista de Proyectos."""
    cierre = VISITA[VISITA.index("async function cerrarVisita"):]
    assert "soltarProyectoActivo();" in cierre
    assert "await cargarProyectos();" in cierre
    assert 'estado.etapa !== "proyectos"' in cierre
    assert "ejemploCreadoId = null;" in cierre
