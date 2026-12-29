"""Proyectos, plantillas, fuentes y Google Sheets.

Crear, importar, duplicar y archivar proyectos; el catálogo del
buscador y la intención en llano; cargar fuentes de archivo, base
de datos, API, dirección web y hojas de Google, con su cuota.
"""

import contextlib
from typing import Annotated, Any

from fastapi import File, Form, Query, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from starlette.concurrency import run_in_threadpool

from etlmaster.entrada.formatos import bytes_para_cuota

from .api_comun import (
    _a_jsonable,
    _casilla_suelta_marcada,
    _cuenta_contexto,
    _leer_subida,
    _opciones_lectura,
    _pagina_google,
    _rechazar_guardar_llave_transporte,
    _respuesta_archivo,
)
from .api_modelos import (
    ApiWebEntrada,
    ArchivarProyectoEntrada,
    BaseDatosEntrada,
    DuplicarProyectoEntrada,
    LlaveFuenteEntrada,
    PlantillaEntrada,
    ProyectoEntrada,
    SheetsEntrada,
    UrlEntrada,
)
from .servidor import ErrorServidor


def _registrar_rutas_proyectos(app: Any, servicio: Any, gestor: Any) -> None:
    """Registra estas rutas en la aplicación."""
    def _comprobar_cuota(bytes_extra: int) -> None:
        cuenta = _cuenta_contexto.get()
        if gestor is not None and cuenta is not None:
            gestor.comprobar_cuota(cuenta, bytes_extra)

    def _con_cuota(operacion, deshacer):
        """Traer datos no puede dejar la cuenta sobre su cuota.

        El tamaño no se sabe antes de traerlos (BD, API, URL, Sheets):
        si al guardar se supera, se deshace lo creado y se rechaza.
        """
        _comprobar_cuota(1)
        resultado = operacion()
        devolver = getattr(getattr(servicio, "repo", None), "_devolver_paginas", None)
        if devolver:
            devolver()
        cuenta = _cuenta_contexto.get()
        if gestor is not None and cuenta is not None and gestor.cuota_superada(cuenta):
            with contextlib.suppress(Exception):
                deshacer(resultado)
            # Borrar no encoge SQLite solo: sin devolver páginas, la
            # cuenta seguiría sobre cuota aunque ya no tenga los datos.
            devolver = getattr(getattr(servicio, "repo", None), "compactar", None)
            if devolver:
                for _ in range(2):
                    devolver()
                    if not gestor.cuota_superada(cuenta):
                        break
            # Rechazo en llano: volver a comprobar la cuota aquí ya
            # pasaría (deshacer liberó el espacio) y la subida se
            # daría por buena sin haber guardado nada.
            actual = gestor.cuenta_por_correo(cuenta.correo) or cuenta
            raise ErrorServidor(
                f"Tu cuenta ha llegado a su cuota de {actual.cuota_mb} MB. "
                "Borra proyectos o pide a quien administra el servidor "
                "que la amplíe; no se ha subido nada.",
                413,
            )
        return resultado

    def _deshacer_fuente(proyecto_id):
        return lambda r: servicio.borrar_fuente(proyecto_id, r["id"])

    def _deshacer_recarga(fuente_id):
        """Foto de la fuente y su historial antes de recargar.

        Solo si la cuenta tiene cuota: sin cuota no hay nada que
        deshacer y cargar todas las filas del historial en cada
        recarga sería pagar el precio sin necesidad.
        """
        cuenta = _cuenta_contexto.get()
        repo = getattr(servicio, "repo", None)
        if gestor is None or cuenta is None or not cuenta.cuota_mb or repo is None:
            return lambda _r: None
        fuente_original = repo.obtener_fuente(fuente_id)
        if fuente_original is None:
            return lambda _r: None
        cargas_originales = [
            (carga, repo.filas_de_carga(carga.id)) for carga in repo.listar_cargas(fuente_id)
        ]
        ids_originales = {carga.id for carga, _filas in cargas_originales}

        def deshacer(_resultado):
            for carga in repo.listar_cargas(fuente_id):
                if carga.id not in ids_originales:
                    repo.borrar_carga(carga.id)
            for carga, filas in cargas_originales:
                repo.guardar_carga(carga, filas)
            repo.guardar_fuente(fuente_original)

        return deshacer

    def _deshacer_proyecto(resultado):
        servicio.borrar_proyecto(resultado["id"])
        servicio.purgar_proyecto(resultado["id"])

    @app.get("/api/proyectos")
    def listar_proyectos() -> Any:
        return _a_jsonable(servicio.listar_proyectos())

    @app.post("/api/proyectos", status_code=201)
    def crear_proyecto(entrada: ProyectoEntrada) -> Any:
        return _a_jsonable(servicio.crear_proyecto(entrada.nombre, entrada.descripcion))

    @app.post("/api/proyectos/ejemplo", status_code=201)
    def crear_proyecto_ejemplo() -> Any:
        return _a_jsonable(_con_cuota(servicio.crear_proyecto_ejemplo, _deshacer_proyecto))

    @app.post("/api/proyectos/importar/revisar")
    async def revisar_importacion(
            archivo: Annotated[UploadFile, File()],
            guardar_llave: Annotated[list[str], Form(default_factory=list)]) -> Any:
        """Revisa un .etlmaster sin crear nada; inválido es 400 en llano."""
        _rechazar_guardar_llave_transporte(
            "Revisar un proyecto importado",
            _casilla_suelta_marcada(guardar_llave))
        try:
            contenido = await _leer_subida(archivo)
            return _a_jsonable(servicio.revisar_importacion(contenido))
        except ValueError as error:
            return JSONResponse(
                status_code=400,
                content={"detail": str(error) or "Ese archivo no se ha podido revisar."},
            )

    @app.post("/api/proyectos/importar", status_code=201)
    async def importar_proyecto(
            archivo: Annotated[UploadFile, File()],
            guardar_llave: Annotated[list[str], Form(default_factory=list)]) -> Any:
        """Importa un .etlmaster sin sobrescribir ni ejecutar nada."""
        _rechazar_guardar_llave_transporte(
            "Importar un proyecto",
            _casilla_suelta_marcada(guardar_llave))
        try:
            contenido = await _leer_subida(archivo)
            _comprobar_cuota(len(contenido))
            return _a_jsonable(
                _con_cuota(lambda: servicio.importar_proyecto(contenido), _deshacer_proyecto)
            )
        except ValueError as error:
            return JSONResponse(
                status_code=400,
                content={"detail": str(error) or "Ese archivo no se ha podido importar."},
            )

    @app.get("/api/plantillas")
    def listar_plantillas() -> Any:
        return _a_jsonable(servicio.listar_plantillas())

    @app.get("/api/catalogo-buscador")
    def catalogo_buscador() -> Any:
        return _a_jsonable(servicio.catalogo_buscador())

    @app.get("/api/intencion")
    def resolver_intencion(texto: str = "") -> Any:
        return _a_jsonable(servicio.resolver_intencion(texto))

    @app.get("/api/plantillas/buscar")
    def buscar_plantillas(texto: str = "", sector: str = "") -> Any:
        return _a_jsonable(servicio.buscar_plantillas(texto, sector))

    @app.post("/api/proyectos/desde-plantilla", status_code=201)
    def crear_desde_plantilla(entrada: PlantillaEntrada) -> Any:
        return _a_jsonable(
            _con_cuota(
                lambda: servicio.crear_proyecto_desde_plantilla(
                    entrada.plantilla_id,
                    entrada.variante_id,
                    entrada.ajuste_columnas,
                    entrada.con_ejemplo,
                    entrada.respuestas,
                ),
                _deshacer_proyecto,
            )
        )

    @app.get("/api/proyectos/{proyecto_id}/historial")
    def historial_proyecto(proyecto_id: str) -> Any:
        return _a_jsonable(servicio.historial_proyecto(proyecto_id))

    @app.get("/api/proyectos/{proyecto_id}/registro")
    def registro_proyecto(
        proyecto_id: str, limite: int = 200,
        desplazamiento: int = 0,
    ) -> Any:
        """Registro firmado del proyecto, acotado y declarado."""
        if not 1 <= limite <= 1000 or desplazamiento < 0:
            raise ValueError(
                "El registro se lee de 1 a 1000 hechos por "
                "página y sin desplazamiento negativo.")
        return _a_jsonable(servicio.listar_registro(
            proyecto_id, limite=limite,
            desplazamiento=desplazamiento))

    @app.get("/api/proyectos/{proyecto_id}/exportar")
    def exportar_proyecto(proyecto_id: str, con_datos: bool = False) -> Response:
        datos, nombre, mime = servicio.exportar_proyecto(proyecto_id, con_datos)
        return _respuesta_archivo(datos, nombre, mime)

    @app.put("/api/proyectos/{proyecto_id}")
    def renombrar_proyecto(proyecto_id: str, entrada: ProyectoEntrada) -> Any:
        return _a_jsonable(
            servicio.renombrar_proyecto(proyecto_id, entrada.nombre, entrada.descripcion)
        )

    @app.post("/api/proyectos/{proyecto_id}/duplicar", status_code=201)
    def duplicar_proyecto(proyecto_id: str, entrada: DuplicarProyectoEntrada) -> Any:
        return _a_jsonable(
            _con_cuota(
                lambda: servicio.duplicar_proyecto(proyecto_id, entrada.con_datos),
                _deshacer_proyecto,
            )
        )

    @app.post("/api/proyectos/{proyecto_id}/archivar")
    def archivar_proyecto(proyecto_id: str, entrada: ArchivarProyectoEntrada) -> Any:
        return _a_jsonable(servicio.archivar_proyecto(proyecto_id, entrada.archivado))

    @app.post("/api/proyectos/{proyecto_id}/restaurar")
    def restaurar_proyecto(proyecto_id: str) -> Any:
        return _a_jsonable(servicio.restaurar_proyecto(proyecto_id))

    @app.post("/api/proyectos/{proyecto_id}/purgar")
    def purgar_proyecto(proyecto_id: str, forzar: bool = False) -> Response:
        resultado = servicio.purgar_proyecto(proyecto_id, forzar=forzar)
        if resultado.get("aviso"):
            return JSONResponse(status_code=200, content=resultado)
        return Response(status_code=204)

    @app.delete("/api/proyectos/{proyecto_id}")
    def borrar_proyecto(proyecto_id: str) -> Any:
        """Mueve el proyecto a la papelera (recuperable 30 días)."""
        return _a_jsonable(servicio.borrar_proyecto(proyecto_id))

    @app.get("/api/proyectos/{proyecto_id}")
    def detalle_proyecto(proyecto_id: str) -> Any:
        return _a_jsonable(servicio.detalle_proyecto(proyecto_id))

    @app.post("/api/proyectos/{proyecto_id}/fuentes", status_code=201)
    async def subir_fuente(
        proyecto_id: str,
        archivo: Annotated[UploadFile, File()],
        guardar_llave: Annotated[
            list[str], Form(default_factory=list)],
        opciones: Annotated[str | None, Form()] = None,
    ) -> Any:
        # Campo suelto declarado: marcada, el servicio la
        # rechaza en llano como la de «opciones», nunca silencio.
        contenido = await _leer_subida(archivo)
        # Leer y guardar el archivo es trabajo pesado síncrono: fuera
        # del hilo principal, para que el servidor siga atendiendo
        # (por ejemplo /api/salud) mientras dura la subida.
        def _subir() -> Any:
            _comprobar_cuota(
                bytes_para_cuota(archivo.filename or "archivo", contenido))
            # La comprobación previa estima por el archivo; lo guardado
            # (filas en bruto + índices) puede pesar más y dejar la cuenta
            # sobre cuota: se vuelve a comprobar después, como en el
            # resto de llegadas, y se deshace si se pasa.
            return _con_cuota(
                lambda: servicio.subir_fuente(
                    proyecto_id,
                    archivo.filename or "archivo",
                    contenido,
                    _opciones_lectura(opciones),
                    guardar_llave=_casilla_suelta_marcada(
                        guardar_llave),
                ),
                _deshacer_fuente(proyecto_id),
            )

        return _a_jsonable(await run_in_threadpool(_subir))

    @app.get("/api/bases-datos/tipos")
    def tipos_base_datos() -> Any:
        return _a_jsonable(servicio.tipos_base_datos())

    @app.get("/api/llaves-fuentes")
    def estado_llaves_fuentes() -> Any:
        return _a_jsonable(servicio.estado_llaves_fuentes())

    @app.post("/api/llaves-fuentes/{proyecto_id}/{fuente_id}")
    def guardar_llave_fuente(
        proyecto_id: str, fuente_id: str, entrada: LlaveFuenteEntrada
    ) -> Any:
        # Guardar/cambiar; la respuesta nunca lleva el valor.
        return _a_jsonable(servicio.guardar_llave_fuente(
            proyecto_id, fuente_id, entrada.llave))

    @app.delete("/api/llaves-fuentes/{proyecto_id}/{fuente_id}")
    def borrar_llave_fuente(proyecto_id: str, fuente_id: str) -> Any:
        return _a_jsonable(servicio.borrar_llave_fuente(
            proyecto_id, fuente_id))

    @app.post("/api/proyectos/{proyecto_id}/fuentes/base-datos/probar")
    def probar_base_datos(proyecto_id: str, entrada: BaseDatosEntrada) -> Any:
        servicio.detalle_proyecto(proyecto_id)
        return _a_jsonable(servicio.probar_base_datos(entrada.model_dump()))

    @app.post("/api/proyectos/{proyecto_id}/fuentes/base-datos", status_code=201)
    def cargar_base_datos(proyecto_id: str, entrada: BaseDatosEntrada) -> Any:
        return _a_jsonable(
            _con_cuota(
                lambda: servicio.cargar_base_datos(proyecto_id, entrada.model_dump()),
                _deshacer_fuente(proyecto_id),
            )
        )

    @app.post("/api/proyectos/{proyecto_id}/fuentes/api/vista-previa")
    def vista_previa_api(proyecto_id: str, entrada: ApiWebEntrada) -> Any:
        servicio.detalle_proyecto(proyecto_id)
        return _a_jsonable(servicio.vista_previa_api(
            entrada.direccion, entrada.pide_clave, entrada.clave,
            entrada.guardar_llave))

    @app.post("/api/proyectos/{proyecto_id}/fuentes/api", status_code=201)
    def cargar_api(proyecto_id: str, entrada: ApiWebEntrada) -> Any:
        return _a_jsonable(
            _con_cuota(
                lambda: servicio.cargar_api(
                    proyecto_id, entrada.direccion, entrada.pide_clave,
                    entrada.clave, entrada.guardar_llave),
                _deshacer_fuente(proyecto_id),
            )
        )

    @app.post("/api/proyectos/{proyecto_id}/fuentes/url", status_code=201)
    def cargar_url(proyecto_id: str, entrada: UrlEntrada) -> Any:
        return _a_jsonable(
            _con_cuota(
                lambda: servicio.cargar_url(
                    proyecto_id, entrada.direccion,
                    entrada.guardar_llave),
                _deshacer_fuente(proyecto_id),
            )
        )

    @app.get("/auth/google/estado")
    def google_estado() -> Any:
        return _a_jsonable(servicio.google_estado())

    @app.get("/auth/google/login")
    def google_login() -> Any:
        return RedirectResponse(servicio.google_url_login())

    @app.get("/auth/google/callback", response_class=HTMLResponse)
    def google_callback(code: str = "", state: str = "", error: str = "") -> Any:
        if error:
            texto = "Google no ha conectado la cuenta: " + (
                "has cancelado la autorización o tu cuenta no está en la "
                "lista de usuarios de prueba de la aplicación."
                if error == "access_denied"
                else "inténtalo de nuevo; si sigue fallando, revisa tu cuenta de Google."
            )
            return HTMLResponse(_pagina_google(texto, False), status_code=400)
        try:
            resultado = servicio.google_callback(code, state)
        except ValueError as fallo:
            return HTMLResponse(_pagina_google(str(fallo), False), status_code=400)
        return HTMLResponse(
            _pagina_google(
                f"Cuenta conectada: {resultado.get('correo') or ''}. "
                "Ya puedes volver a ETLMaster y cargar tus hojas.",
                True,
            )
        )

    @app.post("/auth/google/desconectar")
    def google_desconectar() -> Any:
        return _a_jsonable(servicio.google_desconectar())

    @app.post("/api/google/selector")
    def google_selector() -> Any:
        # POST para que la guardia de origen lo cubra: la respuesta
        # lleva el token de acceso de la cuenta para abrir el selector
        # oficial en su navegador, y va sin caché como el resto de /api/.
        return _a_jsonable(servicio.google_selector())

    @app.get("/api/google/hojas/{hoja_id}/pestanas")
    def google_pestanas(hoja_id: str) -> Any:
        return _a_jsonable(servicio.google_pestanas(hoja_id))

    @app.post("/api/proyectos/{proyecto_id}/fuentes/sheets", status_code=201)
    def cargar_sheets(proyecto_id: str, entrada: SheetsEntrada) -> Any:
        return _a_jsonable(
            _con_cuota(
                lambda: servicio.cargar_sheets(
                    proyecto_id, entrada.hoja_id, entrada.direccion,
                    entrada.pestana, entrada.guardar_llave
                ),
                _deshacer_fuente(proyecto_id),
            )
        )

    @app.post("/api/proyectos/{proyecto_id}/fuentes/{fuente_id}/recargar")
    async def recargar_fuente(
        proyecto_id: str,
        fuente_id: str,
        archivo: Annotated[UploadFile, File()],
        guardar_llave: Annotated[
            list[str], Form(default_factory=list)],
        opciones: Annotated[str | None, Form()] = None,
    ) -> Any:
        # Campo suelto declarado, como en subir.
        contenido = await _leer_subida(archivo)

        # Trabajo pesado síncrono fuera del hilo principal, como en
        # subir: el servidor sigue atendiendo durante la recarga.
        def _recargar() -> Any:
            _comprobar_cuota(
                bytes_para_cuota(archivo.filename or "archivo", contenido))
            return _con_cuota(
                lambda: servicio.recargar_fuente(
                    proyecto_id,
                    fuente_id,
                    archivo.filename or "archivo",
                    contenido,
                    _opciones_lectura(opciones),
                    guardar_llave=_casilla_suelta_marcada(
                        guardar_llave),
                ),
                _deshacer_recarga(fuente_id),
            )

        return _a_jsonable(await run_in_threadpool(_recargar))

    @app.delete("/api/proyectos/{proyecto_id}/fuentes/{fuente_id}")
    def borrar_fuente(proyecto_id: str, fuente_id: str) -> Response:
        resultado = servicio.borrar_fuente(proyecto_id, fuente_id)
        if resultado.get("aviso"):
            return JSONResponse(status_code=200, content=resultado)
        return Response(status_code=204)

    @app.get("/api/proyectos/{proyecto_id}/fuentes/{fuente_id}/filas")
    def filas_fuente(
        proyecto_id: str,
        fuente_id: str,
        limite: Annotated[int, Query(ge=1, le=10_000)] = 100,
        desde: Annotated[int, Query(ge=0)] = 0,
        buscar: str = "",
        solo_errores: bool = False,
        ordenar: str = "",
        direccion: str = "asc",
        columna_total: str = "",
    ) -> Any:
        return _a_jsonable(
            servicio.filas_fuente(
                proyecto_id,
                fuente_id,
                limite,
                desde,
                buscar,
                solo_errores,
                ordenar,
                direccion,
                columna_total,
            )
        )
