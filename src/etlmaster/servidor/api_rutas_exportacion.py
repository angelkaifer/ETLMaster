"""Exportación del Dashboard con puerta de cancelación.

Foto, preparación y nombre previsto, y exportar en PDF, PNG,
HTML y datos; la exportación se puede cancelar y lo cancelado
no deja archivo a medias.
"""

from typing import Any

from fastapi import Request

from .api_comun import (
    _a_jsonable,
    _error_cancelada,
    _error_llano,
    _exportar_con_puerta_cancelacion,
    _rechazar_guardar_llave_transporte,
    _respuesta_archivo,
)
from .api_modelos import (
    ExportarDatosEntrada,
    ExportarDocumentoEntrada,
    ExportarPdfEntrada,
    FotoExportacionEntrada,
    NombrePrevistoExportacionEntrada,
)


def _registrar_rutas_exportacion(app: Any, servicio: Any, gestor: Any) -> None:
    """Registra estas rutas en la aplicación."""
    @app.post(
        "/api/proyectos/{proyecto_id}/dashboard/paneles/{panel_id}"
        "/foto-exportacion"
    )
    def foto_exportacion_dashboard(
        proyecto_id: str, panel_id: str,
        entrada: FotoExportacionEntrada | None = None,
    ) -> Any:
        """Compone la foto de exportación; no ejecuta ni recarga."""
        entrada = entrada or FotoExportacionEntrada()
        _rechazar_guardar_llave_transporte(
            "Exportar", entrada.guardar_llave,
            cierre="No se ha exportado ni guardado nada.")
        try:
            return _a_jsonable(
                servicio.componer_foto_exportacion(
                    proyecto_id,
                    panel_id,
                    definicion=entrada.definicion,
                    confirmar_datos_viejos=(
                        entrada.confirmar_datos_viejos),
                    incluir_personales=entrada.incluir_personales,
                    foto_comparada_id=entrada.foto_comparada_id,
                    niveles_mapa=entrada.niveles_mapa,
                )
            )
        except ValueError as error:
            return _error_llano(
                error, "No se ha podido componer la foto de "
                "exportación.")

    # preparar declara qué incluye sin entregar documento;
    # exportar-pdf/png/html/datos componen la
    # foto con las confirmaciones y devuelven el archivo
    # local compartido y registran la exportación completada
    # en la actividad del proyecto, sin valores
    # personales. Sin enlaces: nadie se conecta.
    @app.post(
        "/api/proyectos/{proyecto_id}/dashboard/paneles/{panel_id}"
        "/preparar-exportacion"
    )
    def preparar_exportacion_dashboard(
        proyecto_id: str, panel_id: str,
        entrada: FotoExportacionEntrada | None = None,
    ) -> Any:
        """Declara qué incluiría la exportación; no exporta nada."""
        entrada = entrada or FotoExportacionEntrada()
        _rechazar_guardar_llave_transporte(
            "Exportar", entrada.guardar_llave,
            cierre="No se ha exportado ni guardado nada.")
        try:
            return _a_jsonable(
                servicio.preparar_exportacion_panel(
                    proyecto_id,
                    panel_id,
                    definicion=entrada.definicion,
                    foto_comparada_id=entrada.foto_comparada_id,
                    niveles_mapa=entrada.niveles_mapa,
                    incluir_personales=entrada.incluir_personales,
                )
            )
        except ValueError as error:
            return _error_llano(
                error, "No se ha podido preparar la exportación.")

    # El nombre previsto lo compone
    # el servidor con el mismo camino que el real (proyecto y
    # título tapados, prefijo siempre con marcador), para que la
    # ventana enseñe el nombre fiel antes de exportar. No
    # registra ni entrega archivo.
    @app.post(
        "/api/proyectos/{proyecto_id}/dashboard/paneles/{panel_id}"
        "/nombre-previsto-exportacion"
    )
    def nombre_previsto_exportacion_dashboard(
        proyecto_id: str, panel_id: str,
        entrada: NombrePrevistoExportacionEntrada | None = None,
    ) -> Any:
        """Nombre que llevará el archivo compartido, fiel al real."""
        entrada = entrada or NombrePrevistoExportacionEntrada()
        _rechazar_guardar_llave_transporte(
            "Exportar", entrada.guardar_llave,
            cierre="No se ha exportado ni guardado nada.")
        try:
            return _a_jsonable(
                servicio.nombre_previsto_exportacion_panel(
                    proyecto_id,
                    panel_id,
                    definicion=entrada.definicion,
                    titulo=entrada.titulo,
                    formato=entrada.formato,
                    incluir_personales=entrada.incluir_personales,
                    foto_comparada_id=entrada.foto_comparada_id,
                    niveles_mapa=entrada.niveles_mapa,
                )
            )
        except ValueError as error:
            return _error_llano(
                error, "No se ha podido componer el nombre "
                "previsto del archivo.")

    @app.post(
        "/api/proyectos/{proyecto_id}/dashboard/paneles/{panel_id}"
        "/exportar-pdf"
    )
    async def exportar_pdf_dashboard(
        proyecto_id: str, panel_id: str, peticion: Request,
        entrada: ExportarPdfEntrada | None = None,
    ) -> Any:
        """Genera el PDF resumen + anexo desde la foto.

        Cancelar durante la generación no registra la línea
        ni entrega archivo.
        """
        from etlmaster.aplicacion import ExportacionCanceladaError

        entrada = entrada or ExportarPdfEntrada()
        _rechazar_guardar_llave_transporte(
            "Exportar", entrada.guardar_llave,
            cierre="No se ha exportado ni guardado nada.")
        try:
            datos, nombre, mime = \
                await _exportar_con_puerta_cancelacion(
                    peticion,
                    lambda cancelado: servicio.exportar_panel_pdf(
                        proyecto_id,
                        panel_id,
                        definicion=entrada.definicion,
                        titulo=entrada.titulo,
                        confirmar_datos_viejos=(
                            entrada.confirmar_datos_viejos),
                        incluir_personales=(
                            entrada.incluir_personales),
                        foto_comparada_id=(
                            entrada.foto_comparada_id),
                        niveles_mapa=entrada.niveles_mapa,
                        imagenes=[imagen.model_dump()
                                  for imagen in entrada.imagenes],
                        cancelado=cancelado,
                    ))
        except ExportacionCanceladaError as error:
            return _error_cancelada(error)
        except ValueError as error:
            return _error_llano(
                error, "No se ha podido generar el PDF.")
        return _respuesta_archivo(datos, nombre, mime)

    @app.post(
        "/api/proyectos/{proyecto_id}/dashboard/paneles/{panel_id}"
        "/exportar-png"
    )
    async def exportar_png_dashboard(
        proyecto_id: str, panel_id: str, peticion: Request,
        entrada: ExportarDocumentoEntrada | None = None,
    ) -> Any:
        """Genera la imagen PNG documento en claro desde la foto.

        Cancelar durante la generación no registra la línea
        ni entrega archivo.
        """
        from etlmaster.aplicacion import ExportacionCanceladaError

        entrada = entrada or ExportarDocumentoEntrada()
        _rechazar_guardar_llave_transporte(
            "Exportar", entrada.guardar_llave,
            cierre="No se ha exportado ni guardado nada.")
        try:
            datos, nombre, mime = \
                await _exportar_con_puerta_cancelacion(
                    peticion,
                    lambda cancelado: servicio.exportar_panel_png(
                        proyecto_id,
                        panel_id,
                        definicion=entrada.definicion,
                        titulo=entrada.titulo,
                        confirmar_datos_viejos=(
                            entrada.confirmar_datos_viejos),
                        incluir_personales=(
                            entrada.incluir_personales),
                        foto_comparada_id=(
                            entrada.foto_comparada_id),
                        niveles_mapa=entrada.niveles_mapa,
                        imagenes=[imagen.model_dump()
                                  for imagen in entrada.imagenes],
                        cancelado=cancelado,
                    ))
        except ExportacionCanceladaError as error:
            return _error_cancelada(error)
        except ValueError as error:
            return _error_llano(
                error, "No se ha podido generar la imagen PNG.")
        return _respuesta_archivo(datos, nombre, mime)

    @app.post(
        "/api/proyectos/{proyecto_id}/dashboard/paneles/{panel_id}"
        "/exportar-html"
    )
    async def exportar_html_dashboard(
        proyecto_id: str, panel_id: str, peticion: Request,
        entrada: ExportarDocumentoEntrada | None = None,
    ) -> Any:
        """Genera el HTML congelado autónomo desde la foto.

        Cancelar durante la generación no registra la línea
        ni entrega archivo.
        """
        from etlmaster.aplicacion import ExportacionCanceladaError

        entrada = entrada or ExportarDocumentoEntrada()
        _rechazar_guardar_llave_transporte(
            "Exportar", entrada.guardar_llave,
            cierre="No se ha exportado ni guardado nada.")
        try:
            datos, nombre, mime = \
                await _exportar_con_puerta_cancelacion(
                    peticion,
                    lambda cancelado: servicio.exportar_panel_html(
                        proyecto_id,
                        panel_id,
                        definicion=entrada.definicion,
                        titulo=entrada.titulo,
                        confirmar_datos_viejos=(
                            entrada.confirmar_datos_viejos),
                        incluir_personales=(
                            entrada.incluir_personales),
                        foto_comparada_id=(
                            entrada.foto_comparada_id),
                        niveles_mapa=entrada.niveles_mapa,
                        imagenes=[imagen.model_dump()
                                  for imagen in entrada.imagenes],
                        cancelado=cancelado,
                    ))
        except ExportacionCanceladaError as error:
            return _error_cancelada(error)
        except ValueError as error:
            return _error_llano(
                error, "No se ha podido generar el HTML.")
        return _respuesta_archivo(datos, nombre, mime)

    @app.post(
        "/api/proyectos/{proyecto_id}/dashboard/paneles/{panel_id}"
        "/exportar-datos"
    )
    async def exportar_datos_dashboard(
        proyecto_id: str, panel_id: str, peticion: Request,
        entrada: ExportarDatosEntrada | None = None,
    ) -> Any:
        """Genera el CSV/Excel del detalle completo filtrado.

        Cancelar durante la generación no registra la línea
        ni entrega archivo.
        """
        from etlmaster.aplicacion import ExportacionCanceladaError

        entrada = entrada or ExportarDatosEntrada()
        _rechazar_guardar_llave_transporte(
            "Exportar", entrada.guardar_llave,
            cierre="No se ha exportado ni guardado nada.")
        try:
            datos, nombre, mime = \
                await _exportar_con_puerta_cancelacion(
                    peticion,
                    lambda cancelado: servicio.exportar_panel_datos(
                        proyecto_id,
                        panel_id,
                        formato_datos=entrada.formato_datos,
                        definicion=entrada.definicion,
                        titulo=entrada.titulo,
                        confirmar_datos_viejos=(
                            entrada.confirmar_datos_viejos),
                        incluir_personales=(
                            entrada.incluir_personales),
                        foto_comparada_id=(
                            entrada.foto_comparada_id),
                        niveles_mapa=entrada.niveles_mapa,
                        cancelado=cancelado,
                    ))
        except ExportacionCanceladaError as error:
            return _error_cancelada(error)
        except ValueError as error:
            return _error_llano(
                error, "No se han podido generar los datos.")
        return _respuesta_archivo(datos, nombre, mime)

    @app.post("/api/proyectos/{proyecto_id}/guardar-cierre")
    def guardar_cierre(proyecto_id: str) -> Any:
        """«Guardar y cerrar» de Informes: cierre registrado con hora."""
        return _a_jsonable(servicio.guardar_cierre(proyecto_id))
