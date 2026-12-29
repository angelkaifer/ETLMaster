"""Lienzo de trabajo, ejecución, programaciones y salidas.

El menú de acciones, el flujo guardado, ejecutar y detener,
las programaciones y mesas de la pasada, la vista previa de nodos
y las salidas con su descarga y exportación a base de datos.
"""

from typing import Annotated, Any

from fastapi import File, Form, Query, UploadFile
from fastapi.responses import JSONResponse, Response

from .api_comun import (
    _a_jsonable,
    _error_llano,
    _flujo_a_dict,
    _leer_subida,
    _guardar_llave_marcada_transporte,
    _rechazar_guardar_llave_transporte,
    _respuesta_archivo,
    _vista_previa_a_dict,
)
from .api_modelos import (
    ActivarProgramacionEntrada,
    BaseDatosEntrada,
    DeducirEjemplosEntrada,
    EjecutarEntrada,
    ExportarBdEntrada,
    FlujoEntrada,
    FotoEntrada,
    PreviaImpactoEntrada,
    ProgramacionEntrada,
)


def _registrar_rutas_trabajo(app: Any, servicio: Any, gestor: Any) -> None:
    """Registra estas rutas en la aplicación."""
    @app.get("/api/menu")
    def menu() -> Any:
        metodo = getattr(servicio, "menu", None)
        if callable(metodo):
            grupos = metodo()
        else:
            from etlmaster.trabajo.nodos import catalogo_menu

            grupos = catalogo_menu()
        if isinstance(grupos, dict):
            return _a_jsonable(grupos)
        return {"grupos": _a_jsonable(grupos)}

    @app.get("/api/proyectos/{proyecto_id}/flujo")
    def obtener_flujo(proyecto_id: str) -> Any:
        return _flujo_a_dict(servicio.obtener_flujo(proyecto_id))

    @app.put("/api/proyectos/{proyecto_id}/flujo")
    def guardar_flujo(proyecto_id: str, entrada: FlujoEntrada) -> Any:
        try:
            resultado = servicio.guardar_flujo(proyecto_id, entrada.nodos, entrada.conexiones)
        except ValueError as error:
            texto = str(error) or "El flujo no es válido."
            codigo = 404 if "no existe" in texto.lower() else 422
            return JSONResponse(status_code=codigo, content={"detail": texto})
        # Guardar no ejecuta: devuelve la vigencia para pintar los
        # estados «cambios sin ejecutar» sin otra petición, y los
        # nodos tal cual quedaron guardados para que la vista local
        # se ponga al día con lo que el servidor resolvió al guardar
        # (por ejemplo, la cuarentena levantada al aprobar la huella).
        return {
            "ok": True,
            "ejecucion": _a_jsonable(resultado.get("ejecucion")),
            "nodos": _a_jsonable(resultado.get("nodos") or []),
        }

    @app.post("/api/proyectos/{proyecto_id}/ejecutar", status_code=202)
    def ejecutar(proyecto_id: str, entrada: EjecutarEntrada | None = None) -> Any:
        """Inicia la ejecución en segundo plano: completa o parcial.

        Sin cuerpo o con ``{}`` es la completa de siempre; con
        ``hasta_nodo_id``, ``desde_nodo_id`` o ``solo_nodo_id``, la
        parcial de ese alcance. Un alcance que no vale se rechaza en
        llano antes de lanzar nada.
        """
        try:
            return _a_jsonable(
                servicio.iniciar_ejecucion(
                    proyecto_id,
                    hasta_nodo_id=entrada.hasta_nodo_id if entrada else None,
                    desde_nodo_id=entrada.desde_nodo_id if entrada else None,
                    solo_nodo_id=entrada.solo_nodo_id if entrada else None,
                )
            )
        except ValueError as error:
            # «Ya se está ejecutando» conserva su código de siempre (400
            # del manejador general); el alcance que no vale es 422/404.
            if str(error).startswith("Ya se está ejecutando"):
                raise
            return _error_llano(error, "No se ha podido iniciar la ejecución.")

    @app.get("/api/proyectos/{proyecto_id}/ejecucion")
    def estado_ejecucion(proyecto_id: str) -> Any:
        """Progreso, resumen, registro y vigencia por nodo."""
        return _a_jsonable(servicio.estado_ejecucion(proyecto_id))

    @app.post("/api/proyectos/{proyecto_id}/ejecucion/detener")
    def detener_ejecucion(proyecto_id: str) -> Any:
        """Pide detener la ejecución entre pasos."""
        return _a_jsonable(servicio.detener_ejecucion(proyecto_id))

    @app.get("/api/proyectos/{proyecto_id}/programaciones")
    def listar_programaciones(proyecto_id: str) -> Any:
        """Programaciones del proyecto, su historial y el límite llano."""
        return _a_jsonable(servicio.listar_programaciones(proyecto_id))

    @app.post("/api/proyectos/{proyecto_id}/fuentes/{fuente_id}/mesa-pasada")
    async def elegir_archivo_pasada(
        proyecto_id: str, fuente_id: str,
        archivo: Annotated[UploadFile, File()],
        candidata: Annotated[str | None, Form()] = None,
    ) -> Any:
        """Mesa de la pasada: lo soltado o elegido, sin ruta a mano.

        El programa localiza dónde vive el archivo idéntico y lo
        guarda solo; con copias idénticas devuelve las carpetas
        para tocar la suya, sin guardar nada todavía.
        """
        try:
            contenido = await _leer_subida(archivo)
            return _a_jsonable(servicio.elegir_archivo_pasada(
                proyecto_id, fuente_id, archivo.filename or "",
                contenido, candidata or None))
        except ValueError as error:
            return _error_llano(
                error, "No se ha podido dejar el archivo en la mesa.")

    @app.post("/api/proyectos/{proyecto_id}/programaciones", status_code=201)
    def crear_programacion(proyecto_id: str, entrada: ProgramacionEntrada) -> Any:
        """Crea una programación activa con su próxima vez calculada."""
        try:
            datos = entrada.model_dump()
            if "destino" not in entrada.model_fields_set:
                datos.pop("destino", None)
            return _a_jsonable(servicio.crear_programacion(proyecto_id, datos))
        except ValueError as error:
            return _error_llano(error, "No se ha podido crear la programación.")

    @app.put("/api/proyectos/{proyecto_id}/programaciones/{programacion_id}")
    def editar_programacion(
        proyecto_id: str, programacion_id: str, entrada: ProgramacionEntrada
    ) -> Any:
        """Edita nombre u horario y recalcula la próxima vez."""
        try:
            datos = entrada.model_dump()
            if "destino" not in entrada.model_fields_set:
                datos.pop("destino", None)
            return _a_jsonable(
                servicio.editar_programacion(
                    proyecto_id, programacion_id, datos)
            )
        except ValueError as error:
            return _error_llano(error, "No se ha podido editar la programación.")

    @app.post("/api/proyectos/{proyecto_id}/programaciones/{programacion_id}/activar")
    def activar_programacion(
        proyecto_id: str, programacion_id: str, entrada: ActivarProgramacionEntrada
    ) -> Any:
        """Activa o pausa una programación."""
        try:
            return _a_jsonable(
                servicio.activar_programacion(proyecto_id, programacion_id, entrada.activa)
            )
        except ValueError as error:
            return _error_llano(error, "No se ha podido cambiar la programación.")

    @app.post("/api/proyectos/{proyecto_id}/programaciones/{programacion_id}/ejecutar-ahora")
    def ejecutar_programacion_ahora(proyecto_id: str, programacion_id: str) -> Any:
        """Prueba la programación ya, sin mover su próxima por horario."""
        try:
            return _a_jsonable(servicio.ejecutar_programacion_ahora(proyecto_id, programacion_id))
        except ValueError as error:
            return _error_llano(error, "No se ha podido probar la programación.")

    @app.post("/api/proyectos/{proyecto_id}/programaciones/{programacion_id}/duplicar", status_code=201)
    def duplicar_programacion(proyecto_id: str, programacion_id: str) -> Any:
        """Duplica la programación en el mismo proyecto."""
        try:
            return _a_jsonable(servicio.duplicar_programacion(proyecto_id, programacion_id))
        except ValueError as error:
            return _error_llano(error, "No se ha podido duplicar la programación.")

    @app.post("/api/proyectos/{proyecto_id}/programaciones/{programacion_id}/restaurar")
    def restaurar_programacion(proyecto_id: str, programacion_id: str) -> Any:
        """Deshace el borrado con su historial, si la foto vive."""
        try:
            return _a_jsonable(servicio.restaurar_programacion(proyecto_id, programacion_id))
        except ValueError as error:
            return _error_llano(error, "No se ha podido deshacer el borrado.")

    @app.delete("/api/proyectos/{proyecto_id}/programaciones/{programacion_id}")
    def borrar_programacion(proyecto_id: str, programacion_id: str) -> Any:
        """Borra una programación y su historial; el proyecto no se toca."""
        try:
            return _a_jsonable(servicio.borrar_programacion(proyecto_id, programacion_id))
        except ValueError as error:
            return _error_llano(error, "No se ha podido eliminar la programación.")

    @app.post("/api/proyectos/{proyecto_id}/resultados/liberar")
    def liberar_resultados(proyecto_id: str) -> Any:
        """Borra los resultados guardados conservando el registro."""
        return _a_jsonable(servicio.liberar_espacio_resultados(proyecto_id))

    @app.get("/api/proyectos/{proyecto_id}/nodos/{nodo_id}/vista-previa")
    def vista_previa(
        proyecto_id: str,
        nodo_id: str,
        limite: Annotated[int, Query(ge=1, le=10_000)] = 15,
        desde: Annotated[int, Query(ge=0)] = 0,
        buscar: str = "",
        solo_errores: bool = False,
        ordenar: str = "",
        direccion: str = "asc",
        columna_total: str = "",
        modo: str = "resultado",
        tamano_muestra: int = 1000,
    ) -> Any:
        """Panel del nodo: resultado guardado o muestra del tamaño pedido."""
        try:
            return _vista_previa_a_dict(
                servicio.vista_previa(
                    proyecto_id,
                    nodo_id,
                    limite,
                    desde,
                    buscar,
                    solo_errores,
                    ordenar,
                    direccion,
                    columna_total,
                    modo,
                    tamano_muestra=tamano_muestra,
                )
            )
        except ValueError as error:
            # El tamaño de muestra que no vale es 422; el resto de
            # errores del panel conserva su código de siempre (400, o
            # 404 si el nodo no existe) del manejador general.
            if "tamaño de muestra" in str(error):
                return _error_llano(error, "No se ha podido enseñar este paso.")
            raise

    @app.post("/api/proyectos/{proyecto_id}/nodos/previa-impacto")
    def previa_impacto(proyecto_id: str, entrada: PreviaImpactoEntrada) -> Any:
        """Previa etiquetada del impacto de un paso antes de guardarlo."""
        _rechazar_guardar_llave_transporte(
            "La vista previa de un paso",
            entrada.guardar_llave
            or _guardar_llave_marcada_transporte(
                entrada.parametros.get("guardar_llave")))
        try:
            return _a_jsonable(
                servicio.previa_impacto(
                    proyecto_id,
                    entrada.accion,
                    entrada.parametros,
                    entrada.entradas,
                    tamano_muestra=entrada.tamano_muestra,
                    nodo_id=entrada.nodo_id,
                )
            )
        except ValueError as error:
            return _error_llano(error, "No se ha podido calcular la previa.")

    @app.post("/api/proyectos/{proyecto_id}/deducir-ejemplos")
    def deducir_ejemplos(proyecto_id: str, entrada: DeducirEjemplosEntrada) -> Any:
        return _a_jsonable(
            servicio.deducir_ejemplos(
                proyecto_id, entrada.entrada_nodo_id, entrada.ejemplos, entrada.nueva_columna
            )
        )

    @app.get("/api/proyectos/{proyecto_id}/salidas")
    def listar_salidas(proyecto_id: str) -> Any:
        return _a_jsonable(servicio.listar_salidas(proyecto_id))

    @app.get("/api/proyectos/{proyecto_id}/salidas/{salida_id}/informe-no-encajan")
    def informe_no_encajan_salida(proyecto_id: str, salida_id: str) -> Any:
        """Informe de valores que no encajan camino de la salida."""
        try:
            return _a_jsonable(servicio.informe_no_encajan_salida(proyecto_id, salida_id))
        except ValueError as error:
            return _error_llano(error, "No se ha podido revisar la salida.")

    @app.get("/api/proyectos/{proyecto_id}/salidas/{salida_id}")
    def resultado_salida(
        proyecto_id: str,
        salida_id: str,
        limite: Annotated[int, Query(ge=1, le=10_000)] = 100,
        desde: Annotated[int, Query(ge=0)] = 0,
        buscar: str = "",
        solo_errores: bool = False,
        ordenar: str = "",
        direccion: str = "asc",
        columna_total: str = "",
    ) -> Any:
        return _a_jsonable(
            servicio.resultado_salida(
                proyecto_id,
                salida_id,
                limite,
                desde,
                buscar,
                solo_errores,
                ordenar,
                direccion,
                columna_total,
            )
        )

    @app.get("/api/proyectos/{proyecto_id}/salidas/{salida_id}/descargar")
    def descargar_salida(
        proyecto_id: str,
        salida_id: str,
        formato: Annotated[
            str,
            Query(
                pattern="^(csv|xlsx|ods|json|xml|tsv|jsonl|yaml|html|sqlite|avro|parquet|feather|orc)$"
            ),
        ] = "csv",
        confirmar_antiguo: bool = False,
        decimal: str | None = None,
    ) -> Response:
        datos, nombre, mime = servicio.descargar_salida(
            proyecto_id, salida_id, formato,
            confirmar_antiguo=confirmar_antiguo, decimal_csv=decimal,
        )
        return _respuesta_archivo(datos, nombre, mime)

    @app.post("/api/proyectos/{proyecto_id}/salidas/{salida_id}/foto", status_code=201)
    def guardar_foto_salida(proyecto_id: str, salida_id: str, entrada: FotoEntrada) -> Any:
        """Guarda la foto congelada del resultado de una salida."""
        _rechazar_guardar_llave_transporte(
            "Guardar la foto de una salida", entrada.guardar_llave)
        try:
            return _a_jsonable(
                servicio.guardar_foto_salida(
                    proyecto_id,
                    salida_id,
                    entrada.nombre,
                    entrada.fecha_foto,
                    confirmar_antiguo=entrada.confirmar_antiguo,
                )
            )
        except ValueError as error:
            return _error_llano(error, "No se ha podido guardar la foto.")

    @app.post("/api/proyectos/{proyecto_id}/salidas/{salida_id}/exportar-bd/probar")
    def probar_exportacion_bd(proyecto_id: str, salida_id: str, entrada: BaseDatosEntrada) -> Any:
        return _a_jsonable(
            servicio.probar_exportacion_bd(proyecto_id, salida_id, entrada.model_dump())
        )

    @app.post("/api/proyectos/{proyecto_id}/salidas/{salida_id}/exportar-bd/previa")
    def previsualizar_exportacion_bd(
        proyecto_id: str, salida_id: str, entrada: ExportarBdEntrada
    ) -> Any:
        return _a_jsonable(
            servicio.previsualizar_exportacion_bd(proyecto_id, salida_id, entrada.model_dump())
        )

    @app.post("/api/proyectos/{proyecto_id}/salidas/{salida_id}/exportar-bd")
    def exportar_salida_bd(proyecto_id: str, salida_id: str, entrada: ExportarBdEntrada) -> Any:
        return _a_jsonable(
            servicio.exportar_salida_bd(proyecto_id, salida_id, entrada.model_dump())
        )
