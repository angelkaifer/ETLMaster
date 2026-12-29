"""Exportación de tablas a archivo, desde la pestaña Salida."""

from .escritores_binarios import (
    escribir_avro,
    escribir_feather,
    escribir_orc,
    escribir_parquet,
    escribir_sqlite,
)
from .escritores_entrega import escribir_html_entrega, escribir_pdf, escribir_pdf_entrega
from .escritores_hojas import (
    escribir_html,
    escribir_jsonl,
    escribir_ods,
    escribir_tsv,
    escribir_xlsx,
    escribir_xml,
    escribir_yaml,
)
from .escritores_texto import escribir_csv, escribir_json

__all__ = [
    "escribir_avro",
    "escribir_csv",
    "escribir_feather",
    "escribir_html",
    "escribir_html_entrega",
    "escribir_json",
    "escribir_jsonl",
    "escribir_ods",
    "escribir_orc",
    "escribir_parquet",
    "escribir_pdf",
    "escribir_pdf_entrega",
    "escribir_sqlite",
    "escribir_tsv",
    "escribir_xlsx",
    "escribir_xml",
    "escribir_yaml",
]
