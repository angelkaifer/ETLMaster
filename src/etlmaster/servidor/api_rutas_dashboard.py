"""Dashboard: paneles, avisos, marcas y protección.

El panel y su esqueleto, arranque y recálculo, paneles y
fotos, reglas y episodios de aviso, marcas personales,
protección del proyecto y guía.
"""

from typing import Any

from fastapi.responses import Response

from .api_comun import _a_jsonable
from .api_modelos import (
    ActualizarAhoraEntrada,
    ArranqueDashboardEntrada,
    AsistenteProteccionEntrada,
    CadenciaFuenteEntrada,
    CopiarPanelEntrada,
    InteraccionDashboardEntrada,
    MarcaPersonalEntrada,
    MarcasPersonalesEntrada,
    PanelDashboardEntrada,
    PropuestaAvisoEntrada,
    ReglaAvisoEntrada,
    VistaPreviaAvisoEntrada,
)


def _registrar_rutas_dashboard(app: Any, servicio: Any, gestor: Any) -> None:
    """Registra estas rutas en la aplicación."""
    @app.get("/api/proyectos/{proyecto_id}/dashboard")
    def dashboard(proyecto_id: str,
                  sin_cifras: int = 0) -> Any:
        return _a_jsonable(servicio.dashboard(
            proyecto_id, sin_cifras=bool(sin_cifras)))

    @app.get("/api/proyectos/{proyecto_id}/dashboard/esqueleto")
    def esqueleto_dashboard(proyecto_id: str) -> Any:
        """Forma del panel guardado y filas, sin calcular."""
        return _a_jsonable(servicio.esqueleto_dashboard(proyecto_id))

    @app.get("/api/proyectos/{proyecto_id}/dashboard/calidad")
    def calidad_proyecto_dashboard(proyecto_id: str) -> Any:
        """Propiedades del proyecto para Proyectos, sin paneles ni informes."""
        return _a_jsonable(servicio.calidad_proyecto_dashboard(proyecto_id))

    @app.post(
        "/api/proyectos/{proyecto_id}/dashboard/arranque", status_code=201
    )
    def crear_panel_arranque(
        proyecto_id: str, entrada: ArranqueDashboardEntrada | None = None
    ) -> Any:
        """Panel compuesto desde una salida final."""
        return _a_jsonable(
            servicio.crear_panel_arranque(
                proyecto_id, entrada.salida_id if entrada else None
            )
        )

    @app.post("/api/proyectos/{proyecto_id}/dashboard/recalcular")
    def recalcular_dashboard(
        proyecto_id: str, entrada: InteraccionDashboardEntrada
    ) -> Any:
        """Recalcula solo las piezas afectadas por la interacción."""
        return _a_jsonable(
            servicio.recalcular_interaccion_dashboard(
                proyecto_id, entrada.definicion, entrada.afectadas
            )
        )

    @app.post("/api/proyectos/{proyecto_id}/dashboard/detalle")
    def detalle_dashboard(
        proyecto_id: str, entrada: InteraccionDashboardEntrada
    ) -> Any:
        """Registros detrás de una cifra, con sus mismos filtros."""
        if not entrada.pieza_id:
            raise ValueError("Falta la pieza de la que bajar al detalle.")
        return _a_jsonable(
            servicio.detalle_interaccion_dashboard(
                proyecto_id,
                entrada.definicion,
                entrada.pieza_id,
                buscar=entrada.buscar,
                orden_columna=entrada.orden_columna,
                orden_direccion=entrada.orden_direccion,
                contexto=entrada.contexto,
            )
        )

    @app.put("/api/proyectos/{proyecto_id}/dashboard/cadencia-fuente")
    def guardar_cadencia_fuente(
        proyecto_id: str, entrada: CadenciaFuenteEntrada
    ) -> Any:
        """Declara/quita «espero datos nuevos cada N días».

        Solo guarda la cadencia: no recarga fuentes ni ejecuta la
        transformación.
        """
        return _a_jsonable(
            servicio.guardar_cadencia_fuente(
                proyecto_id,
                entrada.salida_id,
                entrada.nombre_fuente,
                entrada.cadencia_dias,
            )
        )

    @app.post(
        "/api/proyectos/{proyecto_id}/dashboard/actualizar-ahora",
        status_code=202,
    )
    def actualizar_ahora(
        proyecto_id: str, entrada: ActualizarAhoraEntrada
    ) -> Any:
        """Trae datos nuevos de las conectadas y reejecuta.

        En segundo plano, con estado consultable por fuente y
        Detener honesto. Las contraseñas de BD tecleadas solo
        viven en esta petición y en el hilo que conecta: no se
        guardan ni se devuelven; sin teclear se usa la llave ya
        guardada de la fuente si la tiene.
        """
        return _a_jsonable(
            servicio.iniciar_actualizacion(
                proyecto_id,
                entrada.salida_id,
                contrasenas=[
                    entrada_bd.model_dump()
                    for entrada_bd in entrada.contrasenas
                ],
                solo_recalcular=entrada.solo_recalcular,
                guardar_llave=entrada.guardar_llave,
            )
        )

    @app.get("/api/proyectos/{proyecto_id}/dashboard/actualizar-ahora")
    def estado_actualizar_ahora(proyecto_id: str) -> Any:
        """Estado por fuente de la actualización en curso o última."""
        return _a_jsonable(servicio.estado_actualizacion(proyecto_id))

    @app.post(
        "/api/proyectos/{proyecto_id}/dashboard/actualizar-ahora/detener"
    )
    def detener_actualizar_ahora(proyecto_id: str) -> Any:
        """Detiene entre fuentes o entre pasos, sin fingir éxito."""
        return _a_jsonable(servicio.detener_actualizacion(proyecto_id))

    @app.get("/api/proyectos/{proyecto_id}/dashboard/paneles")
    def listar_paneles_dashboard(proyecto_id: str) -> Any:
        return _a_jsonable(servicio.listar_paneles_dashboard(proyecto_id))

    @app.post("/api/proyectos/{proyecto_id}/dashboard/paneles", status_code=201)
    def crear_panel_dashboard(proyecto_id: str, entrada: PanelDashboardEntrada) -> Any:
        return _a_jsonable(
            servicio.crear_panel_dashboard(
                proyecto_id, entrada.nombre, entrada.plantilla, entrada.definicion
            )
        )

    @app.put("/api/proyectos/{proyecto_id}/dashboard/paneles/{panel_id}")
    def guardar_panel_dashboard(
        proyecto_id: str, panel_id: str, entrada: PanelDashboardEntrada
    ) -> Any:
        """Guardado de la composición del panel."""
        return _a_jsonable(
            servicio.guardar_panel_dashboard(
                proyecto_id, panel_id, entrada.nombre, entrada.definicion, entrada.motivo
            )
        )

    @app.delete(
        "/api/proyectos/{proyecto_id}/dashboard/paneles/{panel_id}", status_code=204
    )
    def borrar_panel_dashboard(proyecto_id: str, panel_id: str) -> Response:
        servicio.borrar_panel_dashboard(proyecto_id, panel_id)
        return Response(status_code=204)

    @app.post("/api/proyectos/{proyecto_id}/dashboard/paneles/{panel_id}/duplicar")
    def duplicar_panel_dashboard(proyecto_id: str, panel_id: str) -> Any:
        return _a_jsonable(servicio.duplicar_panel_dashboard(proyecto_id, panel_id))

    @app.post(
        "/api/proyectos/{proyecto_id}/dashboard/paneles/{panel_id}"
        "/piezas/{pieza_id}/duplicar"
    )
    def duplicar_pieza_dashboard(proyecto_id: str, panel_id: str, pieza_id: str) -> Any:
        return _a_jsonable(
            servicio.duplicar_pieza_dashboard(proyecto_id, panel_id, pieza_id)
        )

    @app.post("/api/proyectos/{proyecto_id}/dashboard/paneles/{panel_id}/copiar")
    def copiar_panel_dashboard(
        proyecto_id: str, panel_id: str, entrada: CopiarPanelEntrada
    ) -> Any:
        return _a_jsonable(
            servicio.copiar_panel_a_proyecto(
                proyecto_id, panel_id, entrada.proyecto_destino_id
            )
        )

    @app.get("/api/proyectos/{proyecto_id}/dashboard/paneles/{panel_id}/versiones")
    def versiones_panel_dashboard(proyecto_id: str, panel_id: str) -> Any:
        return _a_jsonable(servicio.versiones_panel_dashboard(proyecto_id, panel_id))

    @app.post(
        "/api/proyectos/{proyecto_id}/dashboard/paneles/{panel_id}"
        "/versiones/{version_id}/restaurar"
    )
    def restaurar_version_panel_dashboard(
        proyecto_id: str, panel_id: str, version_id: str
    ) -> Any:
        return _a_jsonable(
            servicio.restaurar_version_panel_dashboard(proyecto_id, panel_id, version_id)
        )

    # Fotos históricas del panel. Listar/comparar solo
    # lee; guardar es la foto manual de hoy. La automática de cierre
    # se comprueba al abrir el Dashboard, al ejecutar y al
    # actualizar, sin ruta propia ni Programar. Sin ruta de edición
    # ni de restauración: la foto es inmutable.
    @app.get("/api/proyectos/{proyecto_id}/dashboard/paneles/{panel_id}/fotos")
    def listar_fotos_panel_dashboard(proyecto_id: str, panel_id: str) -> Any:
        return _a_jsonable(servicio.listar_fotos_panel(proyecto_id, panel_id))

    @app.post(
        "/api/proyectos/{proyecto_id}/dashboard/paneles/{panel_id}/fotos",
        status_code=201,
    )
    def guardar_foto_panel_dashboard(proyecto_id: str, panel_id: str) -> Any:
        return _a_jsonable(servicio.guardar_foto_panel(proyecto_id, panel_id))

    @app.get(
        "/api/proyectos/{proyecto_id}/dashboard/paneles/{panel_id}"
        "/fotos/{foto_id}/comparar"
    )
    def comparar_foto_panel_dashboard(
        proyecto_id: str, panel_id: str, foto_id: str
    ) -> Any:
        return _a_jsonable(
            servicio.comparar_foto_panel(proyecto_id, panel_id, foto_id)
        )

    # reglas de aviso guardadas con su frase llana, propuesta,
    # vista previa, evaluación sin ruido con episodios en
    # momentos perezosos y el contexto que lee el editor
    # flotante «Avisarme cuando…» y el centro B con su chip.
    # Sin correo y sin tocar Programar.
    @app.get("/api/proyectos/{proyecto_id}/dashboard/avisos/reglas")
    def listar_reglas_aviso(proyecto_id: str) -> Any:
        return _a_jsonable(servicio.listar_reglas_aviso(proyecto_id))

    @app.post(
        "/api/proyectos/{proyecto_id}/dashboard/avisos/reglas",
        status_code=201,
    )
    def crear_regla_aviso(
        proyecto_id: str, entrada: ReglaAvisoEntrada
    ) -> Any:
        return _a_jsonable(
            servicio.crear_regla_aviso(
                proyecto_id, entrada.regla, entrada.confirmar_duplicada))

    @app.get(
        "/api/proyectos/{proyecto_id}/dashboard/avisos/reglas/{regla_id}")
    def obtener_regla_aviso(proyecto_id: str, regla_id: str) -> Any:
        return _a_jsonable(
            servicio.obtener_regla_aviso(proyecto_id, regla_id))

    @app.put(
        "/api/proyectos/{proyecto_id}/dashboard/avisos/reglas/{regla_id}")
    def editar_regla_aviso(
        proyecto_id: str, regla_id: str, entrada: ReglaAvisoEntrada
    ) -> Any:
        return _a_jsonable(
            servicio.editar_regla_aviso(
                proyecto_id, regla_id, entrada.regla,
                entrada.confirmar_duplicada))

    @app.delete(
        "/api/proyectos/{proyecto_id}/dashboard/avisos/reglas/{regla_id}")
    def borrar_regla_aviso(
        proyecto_id: str, regla_id: str, confirmar: bool = False
    ) -> Any:
        return _a_jsonable(
            servicio.borrar_regla_aviso(proyecto_id, regla_id, confirmar))

    @app.post(
        "/api/proyectos/{proyecto_id}/dashboard/avisos/reglas/{regla_id}"
        "/pausar")
    def pausar_regla_aviso(proyecto_id: str, regla_id: str) -> Any:
        return _a_jsonable(
            servicio.cambiar_estado_regla_aviso(
                proyecto_id, regla_id, "pausada"))

    @app.post(
        "/api/proyectos/{proyecto_id}/dashboard/avisos/reglas/{regla_id}"
        "/reactivar")
    def reactivar_regla_aviso(proyecto_id: str, regla_id: str) -> Any:
        return _a_jsonable(
            servicio.cambiar_estado_regla_aviso(
                proyecto_id, regla_id, "activa"))

    @app.get("/api/proyectos/{proyecto_id}/dashboard/avisos/episodios")
    def listar_episodios_aviso(
        proyecto_id: str, incluir_resueltos: bool = True,
        regla_id: str | None = None,
    ) -> Any:
        """Episodios guardados: la verdad que presentará el centro."""
        return _a_jsonable(servicio.listar_episodios_aviso(
            proyecto_id, incluir_resueltos, regla_id))

    # Centro de avisos con
    # tarjetas semáforo, visto/posponer/deshacer sobre el episodio,
    # ver-en-panel con el recorte fijo reaplicado y declarado,
    # resumen diario de lo menor y silencio del proyecto. Sin
    # histórico, sin correo y.
    @app.get("/api/proyectos/{proyecto_id}/dashboard/avisos/centro")
    def centro_avisos(proyecto_id: str) -> Any:
        """Chip y centro desde los episodios guardados; solo lee."""
        return _a_jsonable(servicio.centro_avisos(proyecto_id))

    @app.get("/api/proyectos/{proyecto_id}/dashboard/avisos/historico")
    def historico_avisos(
        proyecto_id: str, filtro: str = "todos",
    ) -> Any:
        """Histórico y registro de avisos con retención.

        Al listar purga lo caducado de 13 meses y lo declara;
        lo abierto nunca se purga. Sin personales ni histórico
        de otro proyecto.
        """
        return _a_jsonable(
            servicio.historico_avisos(proyecto_id, filtro))

    @app.put("/api/proyectos/{proyecto_id}/dashboard/avisos/silencio")
    def guardar_silencio_aviso(
        proyecto_id: str, entrada: PropuestaAvisoEntrada,
    ) -> Any:
        """Silencio del proyecto: ordena el chip, no esconde."""
        return _a_jsonable(servicio.guardar_silencio_aviso(
            proyecto_id, entrada.datos.get("silencio")))

    @app.post(
        "/api/proyectos/{proyecto_id}/dashboard/avisos/resumen"
        "/{resumen_id}/visto")
    def marcar_visto_resumen_aviso(
        proyecto_id: str, resumen_id: str,
    ) -> Any:
        """Resumen leído: sale del chip y no reavisa."""
        return _a_jsonable(servicio.marcar_visto_resumen_aviso(
            proyecto_id, resumen_id))

    @app.post(
        "/api/proyectos/{proyecto_id}/dashboard/avisos/episodios"
        "/{episodio_id}/visto")
    def marcar_visto_aviso(proyecto_id: str, episodio_id: str) -> Any:
        return _a_jsonable(
            servicio.marcar_visto_aviso(proyecto_id, episodio_id))

    @app.post(
        "/api/proyectos/{proyecto_id}/dashboard/avisos/episodios"
        "/{episodio_id}/posponer")
    def posponer_aviso(
        proyecto_id: str, episodio_id: str,
        entrada: PropuestaAvisoEntrada,
    ) -> Any:
        return _a_jsonable(servicio.posponer_aviso(
            proyecto_id, episodio_id,
            str(entrada.datos.get("hasta") or "")))

    @app.post(
        "/api/proyectos/{proyecto_id}/dashboard/avisos/episodios"
        "/{episodio_id}/deshacer-presentacion")
    def deshacer_presentacion_aviso(
        proyecto_id: str, episodio_id: str,
    ) -> Any:
        return _a_jsonable(servicio.deshacer_presentacion_aviso(
            proyecto_id, episodio_id))

    @app.post(
        "/api/proyectos/{proyecto_id}/dashboard/avisos/episodios"
        "/{episodio_id}/ver-en-panel")
    def ver_en_panel_aviso(proyecto_id: str, episodio_id: str) -> Any:
        return _a_jsonable(
            servicio.ver_en_panel_aviso(proyecto_id, episodio_id))

    @app.post("/api/proyectos/{proyecto_id}/dashboard/avisos/evaluar")
    def evaluar_avisos(proyecto_id: str) -> Any:
        """Pasada perezosa declarada.

        No ejecuta ni recarga nada: lee el resultado guardado y
        fecha cada comprobación con su hora real.
        """
        return _a_jsonable(servicio.evaluar_avisos_dashboard(
            proyecto_id, "al abrir el centro de avisos"))

    @app.post(
        "/api/proyectos/{proyecto_id}/dashboard/avisos/contexto-editor")
    def contexto_editor_aviso(
        proyecto_id: str, entrada: PropuestaAvisoEntrada
    ) -> Any:
        """Columnas, fuentes y reglas de esta cifra para el editor A.

        Solo lee: no crea reglas ni episodios.
        """
        return _a_jsonable(
            servicio.contexto_editor_aviso(proyecto_id, entrada.datos))

    @app.post(
        "/api/proyectos/{proyecto_id}/dashboard/avisos"
        "/deshacer-borrado")
    def deshacer_borrado_aviso(
        proyecto_id: str, entrada: PropuestaAvisoEntrada
    ) -> Any:
        """Deshace el último borrado de aviso y lo reevalúa."""
        return _a_jsonable(servicio.deshacer_borrado_regla_aviso(
            proyecto_id, str(entrada.datos.get("token") or "")))

    @app.post("/api/proyectos/{proyecto_id}/dashboard/avisos/propuesta")
    def propuesta_aviso(
        proyecto_id: str, entrada: PropuestaAvisoEntrada
    ) -> Any:
        """Propuesta con cuentas; pedirla no crea ni modifica reglas."""
        return _a_jsonable(
            servicio.propuesta_umbral_aviso(proyecto_id, entrada.datos))

    @app.post("/api/proyectos/{proyecto_id}/dashboard/avisos/vista-previa")
    def vista_previa_aviso(
        proyecto_id: str, entrada: VistaPreviaAvisoEntrada
    ) -> Any:
        """Saltaría o no con los datos de hoy; no crea episodio."""
        return _a_jsonable(
            servicio.vista_previa_regla_aviso(
                proyecto_id, entrada.regla, entrada.regla_id))

    # Marca persistente de personales por proyecto
    # y nombre de columna normalizado. Sin pantalla nueva (el
    # se juzga por API, foto y artefactos. La
    # marca manda sobre la deteccion en los dos sentidos; en
    # servidor cada cuenta tiene su base, asi que marca ajena no
    # se lista ni se lee.
    @app.get(
        "/api/proyectos/{proyecto_id}/dashboard/personales/marcas")
    def listar_marcas_personales(proyecto_id: str) -> Any:
        """Marcas confirmadas y propuesta por columna, sin valores."""
        return _a_jsonable(
            servicio.listar_marcas_personales(proyecto_id))

    @app.post(
        "/api/proyectos/{proyecto_id}/dashboard/personales/marcas"
        "/confirmar")
    def confirmar_marcas_personales(
        proyecto_id: str, entrada: MarcasPersonalesEntrada,
    ) -> Any:
        """Confirma el lote entero o no guarda nada."""
        return _a_jsonable(
            servicio.confirmar_marcas_personales(
                proyecto_id, entrada.model_dump()))

    @app.put(
        "/api/proyectos/{proyecto_id}/dashboard/personales/marcas")
    def cambiar_marca_personal(
        proyecto_id: str, entrada: MarcaPersonalEntrada,
    ) -> Any:
        """Cambia una marca; destapar exige confirmacion expresa."""
        return _a_jsonable(
            servicio.cambiar_marca_personal(
                proyecto_id, entrada.model_dump()))

    # Asistente de proteccion la
    # primera vez que se abre el Dashboard del proyecto,
    # saltable y repetible desde Ajustes, y estado real para
    # las tarjetas. Sin valores personales en el payload.
    @app.get("/api/proyectos/{proyecto_id}/proteccion")
    def estado_proteccion_proyecto(proyecto_id: str) -> Any:
        """Asistente, personales y llaves del proyecto, sin valores."""
        return _a_jsonable(
            servicio.estado_proteccion_proyecto(proyecto_id))

    @app.post("/api/proyectos/{proyecto_id}/proteccion/asistente")
    def guardar_asistente_proteccion(
        proyecto_id: str, entrada: AsistenteProteccionEntrada,
    ) -> Any:
        """Terminado o saltado, con pasos saltados declarados."""
        return _a_jsonable(
            servicio.guardar_asistente_proteccion(
                proyecto_id, entrada.model_dump()))

    # Foto de exportación, la
    # verdad congelada del panel tal como se ve. Solo compone y
    # devuelve el payload: sin archivo todavía,
    # sin registrar (solo la exportación completada registra,
    # /) y sin enlaces (archivo local).
