"""Ayuda buscable de Programar: el encaje lleva a «6 · Programar».

Buscar en Ajustes/Ayuda por programar, pasada, renovado o «archivo
renovado cada mañana» encuentra el apartado de la pasada y su
encaje abre la etapa, sin prometer escribir una ruta a mano: cada
archivo se suelta o se elige en su mesa de llegada.
"""

from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
AJUSTES = (RAIZ / "frontend" / "ajustes.html").read_text(encoding="utf-8")
TEMA = (RAIZ / "frontend" / "comun" / "ajustes-tema.js").read_text(
    encoding="utf-8")


def test_apartado_programar_buscable_y_con_destino() -> None:
    assert 'id="detalle-programar-pasada"' in AJUSTES
    assert "Programar la pasada: el archivo renovado cada mañana" in AJUSTES
    assert 'id="ir-programar-ayuda">Ir a 6 · Programar' in AJUSTES
    assert 'id: "detalle-programar-pasada"' in TEMA
    assert 'etapa: "programar"' in TEMA
    for clave in ("programar", "pasada", "mesa", "archivo", "renovado",
                  "cada", "manana"):
        assert clave in TEMA
    assert "suéltalo o" in AJUSTES and "mesa de llegada" in AJUSTES
    apartado = AJUSTES.split('id="detalle-programar-pasada"')[1]
    apartado = apartado.split("</details>")[0]
    assert "ruta" not in apartado
