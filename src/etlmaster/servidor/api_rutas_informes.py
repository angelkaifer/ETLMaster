"""Informes, R y Parquet.

Crear y editar informes, exportar su copia a archivo o base
de datos, y el estado e instalación guiada de R y de Parquet.
"""

from typing import Any

from fastapi.responses import Response

from .api_comun import _a_jsonable, _rechazar_guardar_llave_transporte, _respuesta_archivo
from .api_modelos import (
    BaseDatosEntrada,
    CopiaEntrada,
    ExportarBdEntrada,
    InformeEntrada,
    InstalarREntrada,
)


def _registrar_rutas_informes(app: Any, servicio: Any, gestor: Any) -> None:
    """Registra estas rutas en la aplicación."""
    @app.post("/api/proyectos/{proyecto_id}/informes", status_code=201)
    def crear_informe(proyecto_id: str, entrada: InformeEntrada) -> Any:
        """Los informes nuevos solo llegan desde la pieza Salida.

        Crear un informe nuevo desde una salida de Trabajo se saltaba
        la única salida; editar informes guardados de antes sigue en
        el PUT de abajo, tal cual.
        """
        raise ValueError(
            "Los resultados nuevos llegan al Dashboard desde la "
            "pieza «Salida a Dashboard», en «4 · Salida»: construye "
            "el resultado en el banco, conéctalo con un cable a esa "
            "pieza y pulsa «▶ Ejecutar». No se ha creado "
            "ningún informe. Editar un informe guardado de antes "
            "sigue como siempre."
        )

    @app.put("/api/proyectos/{proyecto_id}/informes/{informe_id}")
    def editar_informe(proyecto_id: str, informe_id: str, entrada: InformeEntrada) -> Any:
        return _a_jsonable(
            servicio.editar_informe(
                proyecto_id,
                informe_id,
                entrada.nombre,
                entrada.salida_id or "",
                entrada.agrupar,
                entrada.medida,
                entrada.campo_medida,
                entrada.tipo,
                entrada.campo_base,
            )
        )

    @app.delete("/api/proyectos/{proyecto_id}/informes/{informe_id}", status_code=204)
    def borrar_informe(proyecto_id: str, informe_id: str) -> Response:
        servicio.borrar_informe(proyecto_id, informe_id)
        return Response(status_code=204)

    @app.post("/api/proyectos/{proyecto_id}/informes/{informe_id}/exportar-copia")
    def exportar_copia(proyecto_id: str, informe_id: str, entrada: CopiaEntrada) -> Response:
        _rechazar_guardar_llave_transporte(
            "Exportar una copia", entrada.guardar_llave,
            cierre="No se ha exportado ni guardado nada.")
        datos, nombre, mime = servicio.exportar_copia_informe(
            proyecto_id,
            informe_id,
            entrada.formato,
            confirmar_antiguo=entrada.confirmar_antiguo,
        )
        return _respuesta_archivo(datos, nombre, mime)

    @app.post("/api/proyectos/{proyecto_id}/informes/{informe_id}/exportar-copia-bd/probar")
    def probar_copia_informe_bd(
        proyecto_id: str, informe_id: str, entrada: BaseDatosEntrada
    ) -> Any:
        return _a_jsonable(
            servicio.probar_copia_informe_bd(proyecto_id, informe_id, entrada.model_dump())
        )

    @app.post("/api/proyectos/{proyecto_id}/informes/{informe_id}/exportar-copia-bd")
    def exportar_copia_informe_bd(
        proyecto_id: str, informe_id: str, entrada: ExportarBdEntrada
    ) -> Any:
        return _a_jsonable(
            servicio.exportar_copia_informe_bd(proyecto_id, informe_id, entrada.model_dump())
        )

    @app.get("/api/r/estado")
    def estado_r() -> Any:
        return _a_jsonable(servicio.estado_r())

    @app.post("/api/r/paquetes")
    def instalar_paquetes_r(entrada: InstalarREntrada) -> Any:
        return _a_jsonable(servicio.instalar_paquetes_r(entrada.consentimiento))

    @app.get("/api/parquet/estado")
    def estado_parquet() -> Any:
        return _a_jsonable(servicio.estado_parquet())

    @app.post("/api/parquet/instalar")
    def instalar_parquet(entrada: InstalarREntrada) -> Any:
        # Como R: arranca en segundo plano y responde al instante con
        # el progreso; la descarga tarda y la interfaz la va contando.
        return _a_jsonable(servicio.iniciar_instalacion_parquet(entrada.consentimiento))

    @app.get("/api/parquet/instalacion")
    def progreso_instalacion_parquet() -> Any:
        return _a_jsonable(servicio.progreso_instalacion_parquet())
