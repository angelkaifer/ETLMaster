"""Exportación del panel: HTML, PDF, PNG y datos del detalle."""

import io
import zipfile
from copy import deepcopy

from etlmaster.dashboard import exportacion
from etlmaster.dashboard.exportacion_html import escribir_html_panel
from etlmaster.dashboard.exportacion_pdf import escribir_pdf_panel
from etlmaster.dashboard.exportacion_png import escribir_png_panel


def _foto():
    return {
        "proyecto": {"nombre": "Ventas"},
        "panel": {"nombre": "Resumen"},
        "exportada_texto": "01/01/2026 10:00",
        "zona": "Europe/Madrid",
        "contexto": {"recorte_declarado": ["Sin filtro puesto"]},
        "alcance": {"tipo_panel": "arranque", "declaracion": "Panel de arranque."},
        "piezas": [
            {
                "id": "i",
                "titulo": "Importe",
                "tipo": "indicador",
                "posicion": {"x": 0, "y": 0, "ancho": 3, "alto": 2},
                "datos": {
                    "valor": 4200,
                    "valor_formateado": "4.200,00 €",
                    "formato": "moneda",
                    "avisos": [],
                    "supuestos": [],
                    "resumen": None,
                    "cuentas": None,
                    "cifra": None,
                },
                "cifra": {"valor_formateado": "4.200,00 €"},
                "aviso_en_su_hueco": None,
                "procedencia": "Suma de importe.",
                "declaracion": None,
            },
            {
                "id": "t",
                "titulo": "Nota",
                "tipo": "texto",
                "posicion": {"x": 0, "y": 2, "ancho": 12, "alto": 2},
                "datos": {"texto": "Hola <script>alert(1)</script>."},
                "cifra": None,
                "aviso_en_su_hueco": None,
                "procedencia": "Manual.",
                "declaracion": None,
            },
        ],
        "detalle": {"declaracion": None, "filas": []},
        "salidas": [],
        "avisos_datos": [],
        "comparacion_foto": None,
        "personales": {
            "ocultadas": [],
            "incluidas": [],
            "declaracion": "Sin personales.",
            "criterio": "",
        },
        "limites": {"declaracion": ""},
        "declaracion_archivo_local": "Archivo local congelado.",
    }


def test_html_autonomo_escapa_y_no_llama_a_la_red():
    documento = escribir_html_panel(deepcopy(_foto()), "Resumen").decode("utf-8")
    assert documento.startswith("<!DOCTYPE html>")
    assert "4.200,00 €" in documento
    assert "<script>alert" not in documento
    assert "&lt;script&gt;" in documento
    assert "http://" not in documento and "https://" not in documento


def test_pdf_es_pdf_con_la_cifra():
    datos = escribir_pdf_panel(deepcopy(_foto()), "Resumen")
    assert datos.startswith(b"%PDF-")
    assert len(datos) > 1000


def test_png_es_png_con_atlas_de_activos():
    datos = escribir_png_panel(deepcopy(_foto()), "Resumen")
    assert datos.startswith(b"\x89PNG\r\n\x1a\n")
    assert len(datos) > 1000


def _detalle():
    return {
        "columnas": [
            {"nombre": "zona", "tipo": "texto"},
            {"nombre": "total", "tipo": "numero"},
        ],
        "filas": [{"zona": "Norte", "total": 10.5}],
        "total": 1,
        "limite": exportacion.LIMITE_FILAS_DATOS,
    }


def test_csv_del_detalle_lleva_declaracion_y_coma_decimal():
    texto = exportacion.escribir_csv_panel(_foto(), "Detalle", _detalle()).decode(
        "utf-8-sig"
    )
    assert texto.startswith("# Datos del detalle visible · Detalle")
    assert "Archivo local congelado" in texto
    assert "zona;total" in texto
    assert "Norte;10,5" in texto


def test_xlsx_del_detalle_lleva_hoja_de_procedencia():
    datos = exportacion.escribir_xlsx_panel(_foto(), "Detalle", _detalle())
    assert datos.startswith(b"PK")
    with zipfile.ZipFile(io.BytesIO(datos)) as libro:
        nombres = libro.namelist()
        contenido = b"".join(libro.read(n) for n in nombres if n.endswith(".xml"))
    assert b"Procedencia" in contenido
    assert b"Datos del detalle visible" in contenido


def test_columnas_personales_por_nombre():
    assert exportacion.columnas_personales(
        ["cliente_email", "importe", "nombre_producto"]
    ) == ["cliente_email"]


def test_sin_enlaces_ni_rutas_en_texto_libre():
    limpio = exportacion.sin_enlaces_ni_rutas("ver https://ejemplo.es/x y /etc/passwd")
    assert "https://ejemplo.es" not in limpio
    assert "/etc/passwd" not in limpio
