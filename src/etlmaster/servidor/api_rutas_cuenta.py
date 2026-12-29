"""Errores, interfaz, activos, cuenta, administración y registro.

Traduce los errores del servicio a respuestas llanas, sirve la
página principal, las páginas de ``frontend/`` y los activos, y
atiende la cuenta, la copia, la administración, el registro, la
configuración y el acceso desde la red local.
"""

import contextlib
import logging
import os
from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import File, Form, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from etlmaster import __version__
from etlmaster.datos.esquema import MENSAJE_SIN_ESPACIO, ErrorEspacioDisco, es_error_espacio
from etlmaster.datos.registro import declaracion_retencion_registro
from etlmaster.dominio.validaciones import texto_sano
from etlmaster.entrada.formatos import EleccionNecesariaError
from etlmaster.programacion.llaves import ErrorPurgaLlaves

from .api_comun import (
    _ACTIVOS_VENDOR,
    _ICONOS_FORMATOS,
    _RUTA_ACTIVOS,
    _RUTA_FRONTEND,
    _RUTA_INTER,
    _RUTA_INTERFAZ,
    _casilla_suelta_marcada,
    _cuenta_contexto,
    _leer_subida,
    _rechazar_guardar_llave_transporte,
    _respuesta_archivo,
    _tope_subida_mb,
)
from .api_guardia import _codigo_red_local, _es_https, _ip_cliente, _red_local_activada
from .api_modelos import (
    AdminAccionEntrada,
    AdminCuentaEntrada,
    AdminRestablecerEntrada,
    CambioContrasenaEntrada,
    CuentaEntrada,
)
from .servidor import ErrorServidor, token_csrf


def _registrar_rutas_cuenta(app: Any, servicio: Any, gestor: Any) -> None:
    """Registra estas rutas en la aplicación."""
    @app.exception_handler(EleccionNecesariaError)
    async def _error_eleccion(_peticion: Request, error: EleccionNecesariaError) -> JSONResponse:
        # No es un fallo: hay que elegir tabla/archivo/columnas y re-subir
        # el mismo archivo con el campo «opciones».
        return JSONResponse(
            status_code=409,
            content={"detail": str(error), "eleccion": error.eleccion},
        )

    @app.exception_handler(ErrorPurgaLlaves)
    async def _error_purga_llaves(_peticion: Request, error: ErrorPurgaLlaves) -> JSONResponse:
        # No es un fallo genérico: la purga se detuvo para no
        # dejar llaves huérfanas; la interfaz puede ofrecer
        # reintentarlo tras desbloquear o forzarlo declarado.
        return JSONResponse(
            status_code=409,
            content={"detail": str(error),
                     "llaves_no_borradas": error.llaves_no_borradas},
        )

    @app.exception_handler(ErrorEspacioDisco)
    async def _error_espacio(_peticion: Request, _error: ErrorEspacioDisco) -> JSONResponse:
        # Disco lleno al cargar, ejecutar o descargar: 507 en llano,
        # nunca un 500 con traza.
        return JSONResponse(status_code=507, content={"detail": MENSAJE_SIN_ESPACIO})

    @app.exception_handler(ErrorServidor)
    async def _error_servidor(_peticion: Request, error: ErrorServidor) -> JSONResponse:
        return JSONResponse(status_code=error.codigo, content={"detail": str(error)})

    @app.exception_handler(UnicodeEncodeError)
    async def _error_texto_no_guardable(
        _peticion: Request, _error: UnicodeEncodeError
    ) -> JSONResponse:
        # Red de seguridad: lo que entra se valida antes (cuerpo
        # JSON, opciones, importación), pero si algún texto con un
        # surrogate suelto llegara hasta guardar, el error crudo
        # del códec nunca sale a la pantalla.
        return JSONResponse(
            status_code=400,
            content={
                "detail": "Algún texto trae caracteres que no se pueden "
                "guardar (un carácter suelto o de control). Revisa lo "
                "escrito, corrígelo y vuelve a intentarlo."
            },
        )

    @app.exception_handler(ValueError)
    async def _error_negocio(_peticion: Request, error: ValueError) -> JSONResponse:
        texto = str(error) or "No se ha podido completar la operación."
        if not texto_sano(texto):
            # Un aviso que nombra un valor corrupto guardado puede
            # llevar el carácter malo dentro: se enseña con «�» en
            # su sitio, porque la respuesta ni se podría codificar.
            texto = "".join(
                caracter if texto_sano(caracter) or caracter in "\t\n\r"
                else "�"
                for caracter in texto)
        codigo = (
            404 if "no existe" in texto.lower() or "está en la papelera" in texto.lower() else 400
        )
        return JSONResponse(status_code=codigo, content={"detail": texto})

    @app.exception_handler(TypeError)
    async def _error_tipo(_peticion: Request, error: TypeError) -> JSONResponse:
        # Un dato con la forma equivocada es error de quien lo envía (422),
        # no un fallo del servidor; el detalle técnico va al registro.
        logging.getLogger(__name__).warning("Dato con forma equivocada: %s", error)
        return JSONResponse(
            status_code=422,
            content={
                "detail": "Algún dato no tiene la forma esperada. "
                "Revisa lo enviado y vuelve a intentarlo."
            },
        )

    @app.exception_handler(KeyError)
    async def _error_no_existe(_peticion: Request, _error: KeyError) -> JSONResponse:
        return JSONResponse(
            status_code=404,
            content={"detail": "Eso que buscas ya no está. Vuelve a la lista y elige otra cosa."},
        )

    @app.exception_handler(RequestValidationError)
    async def _error_forma(_peticion: Request, error: RequestValidationError) -> JSONResponse:
        # Sin códigos ni nombres internos: qué falta, en lenguaje llano.
        campos = {
            "nombre": "el nombre",
            "nodos": "el lienzo",
            "conexiones": "las conexiones del lienzo",
            "salida_id": "la salida",
            "agrupar": "las columnas de agrupación",
            "medida": "la medida del informe",
            "tipo": "el tipo de base de datos",
            "archivo": "el archivo",
            "limite": "el número de filas a ver",
            "desde": "la primera fila a ver",
            "buscar": "el texto a buscar",
            "solo_errores": "el filtro de solo errores",
            "ordenar": "la columna de orden",
            "direccion": "el orden",
            "columna_total": "la columna de totales",
            "tamano_muestra": "el tamaño de muestra",
            "guardar_llave": "la casilla de guardar la llave",
            "hasta_nodo_id": "el paso hasta el que ejecutar",
            "desde_nodo_id": "el paso desde el que ejecutar",
            "solo_nodo_id": "el paso que ejecutar solo",
        }
        detalle = "Falta algún dato o no vale. Revisa lo que has escrito y vuelve a intentarlo."
        for fallo in error.errors():
            partes = [str(parte) for parte in fallo.get("loc", ()) if parte != "body"]
            # El campo puede venir con índice detrás (lista de
            # formulario repetida): se nombra el campo conocido.
            campo = next(
                (parte for parte in reversed(partes)
                 if parte in campos), None)
            if campo is not None:
                detalle = (
                    f"Revisa {campos[campo]}: falta o no vale. "
                    "Corrígelo y vuelve a intentarlo."
                )
                break
        return JSONResponse(status_code=422, content={"detail": detalle})

    @app.exception_handler(StarletteHTTPException)
    async def _error_http(_peticion: Request, error: StarletteHTTPException) -> JSONResponse:
        if error.status_code == 404:
            detalle = "Eso que buscas ya no está. Vuelve a la lista y elige otra cosa."
        elif error.status_code == 405:
            detalle = "Esa acción no se puede hacer así. Vuelve a intentarlo desde la pantalla."
        else:
            detalle = "No se ha podido completar la operación. Inténtalo de nuevo."
        return JSONResponse(status_code=error.status_code, content={"detail": detalle})

    @app.exception_handler(Exception)
    async def _error_inesperado(_peticion: Request, error: Exception) -> JSONResponse:
        if es_error_espacio(error):
            return JSONResponse(status_code=507, content={"detail": MENSAJE_SIN_ESPACIO})
        # El detalle técnico va al registro del servidor, nunca a la pantalla.
        logging.getLogger(__name__).exception("Error inesperado: %s", error)
        return JSONResponse(
            status_code=500,
            content={"detail": "Algo ha fallado y no se ha guardado nada. Inténtalo de nuevo."},
        )

    interfaz_html = _RUTA_INTERFAZ.read_text(encoding="utf-8")

    @app.get("/", response_class=HTMLResponse)
    def interfaz() -> HTMLResponse:
        return HTMLResponse(interfaz_html)

    @app.get("/frontend/{ruta:path}")
    def pagina_frontend(ruta: str) -> FileResponse:
        """Sirve las páginas y recursos de ``frontend/`` sin salir de ahí.

        La página principal se sirve en ``/``; el resto de
        páginas y sus recursos viven bajo ``/frontend/``. Solo
        archivos de página y recurso, nunca otra cosa de la
        carpeta ni rutas que salgan de ella.
        """
        destino = (_RUTA_FRONTEND / ruta).resolve()
        if (
            _RUTA_FRONTEND.resolve() not in destino.parents
            or destino.suffix.lower()
            not in (".html", ".css", ".js", ".svg", ".png", ".ico", ".woff2")
            or not destino.is_file()
        ):
            raise StarletteHTTPException(status_code=404)
        return FileResponse(destino)

    @app.get("/activos/inter-variable.woff2")
    def fuente_inter() -> FileResponse:
        """Sirve Inter desde la propia aplicación, sin CDN ni internet."""
        return FileResponse(
            _RUTA_INTER,
            media_type="font/woff2",
            headers={"Cache-Control": "public, max-age=86400"},
        )

    @app.get("/activos/{nombre}")
    def activo_vendor(nombre: str) -> FileResponse:
        """Sirve ECharts/GridStack vendorizados, sin CDN ni internet."""
        mime = _ACTIVOS_VENDOR.get(nombre)
        if mime is None:
            raise StarletteHTTPException(status_code=404)
        return FileResponse(
            _RUTA_ACTIVOS / nombre,
            media_type=mime,
            headers={"Cache-Control": "public, max-age=86400"},
        )

    @app.get("/activos/iconos-formatos/{nombre}")
    def icono_formato(nombre: str) -> FileResponse:
        """Iconos reales de formatos vendorizados, sin CDN ni internet.

        Conjunto vscode-icons (CC BY-SA 4.0), huellas y huecos en
        activos/MANIFIESTO-ICONOS-FORMATOS.json. Lista cerrada: lo
        que no está en el manifiesto no se sirve.
        """
        if nombre not in _ICONOS_FORMATOS:
            raise StarletteHTTPException(status_code=404)
        return FileResponse(
            _RUTA_ACTIVOS / "iconos-formatos" / nombre,
            media_type="image/svg+xml",
            headers={"Cache-Control": "public, max-age=86400"},
        )

    @app.get("/activos/geo-espana/{ruta:path}")
    def activo_geo_espana(ruta: str) -> FileResponse:
        """Límites de España versionados (IGN, CC BY 4.0), sin CDN."""
        partes = ruta.split("/")
        valida = (
            ruta in ("indice.json", "espana.geojson", "provincias.geojson",
                     "manifiesto.json")
            or (
                len(partes) == 2
                and partes[0] == "municipios"
                and partes[1].endswith(".geojson")
                and partes[1][:-8].isdigit()
            )
        )
        if not valida:
            raise StarletteHTTPException(status_code=404)
        destino = _RUTA_ACTIVOS / "geo-espana" / ruta
        if not destino.is_file():
            raise StarletteHTTPException(status_code=404)
        return FileResponse(
            destino,
            media_type="application/geo+json"
            if ruta.endswith(".geojson")
            else "application/json",
            headers={"Cache-Control": "public, max-age=86400"},
        )

    @app.get("/api/salud")
    def salud() -> dict[str, str]:
        return {"estado": "ok", "version": __version__}

    def _sin_modo_servidor() -> JSONResponse:
        return JSONResponse(
            status_code=404,
            content={
                "detail": "Esta copia de ETLMaster funciona en local, sin "
                "cuentas. El modo servidor se activa con "
                "ETLMASTER_MODO_SERVIDOR=1."
            },
        )

    def _respuesta_sesion(peticion: Request, cuenta: Any, token: str, codigo: int) -> JSONResponse:
        respuesta = JSONResponse(
            status_code=codigo,
            content={
                "correo": cuenta.correo,
                "rol": cuenta.rol,
                "es_admin": cuenta.es_admin,
                "csrf": token_csrf(token),
                "sesion": gestor.info_sesion(token) if gestor else None,
            },
        )
        respuesta.set_cookie(
            "etlmaster_sesion",
            token,
            max_age=(gestor.sesion_horas if gestor else 24) * 3600,
            httponly=True,
            samesite="lax",
            secure=_es_https(peticion),
            path="/",
        )
        return respuesta

    @app.get("/api/servidor/estado")
    def estado_servidor(peticion: Request) -> Any:
        """Modo de uso, registro y sesión, para declarar en llano.

        La propia app dice en qué modo estás y qué no protege.
        Sin cuentas no se finge cuenta; en servidor sin HTTPS
        delante se declara que fuera de casa no vale.
        """
        https = _es_https(peticion)
        if gestor is None:
            red_local = _red_local_activada()
            return {
                "comprobado_en": datetime.now(UTC).isoformat(),
                "modo_servidor": False,
                "modo": "red_local" if red_local else "este_equipo",
                "autenticado": False,
                "correo": None,
                "https": https,
                "declaracion": (
                    "Red local con código: solo tu wifi de casa, "
                    "nunca internet ni una wifi pública. Viaja sin "
                    "cifrar por tu wifi; quien tenga el código y "
                    "esté en tu wifi puede usar la app."
                    if red_local else
                    "Solo este equipo, sin cuentas ni contraseña: "
                    "quien pueda abrir esta página en este equipo "
                    "puede trabajar. No está abierto a tu red ni a "
                    "internet."),
            }
        token = peticion.cookies.get("etlmaster_sesion", "")
        cuenta = gestor.cuenta_de_sesion(token) if token else None
        estado = {
            "modo_servidor": True,
            "modo": "servidor",
            "autenticado": cuenta is not None,
            "correo": cuenta.correo if cuenta else None,
            "rol": cuenta.rol if cuenta else None,
            "es_admin": bool(cuenta and cuenta.es_admin),
            "csrf": token_csrf(token) if cuenta else None,
            "https": https,
            "sesion": gestor.info_sesion(token) if cuenta else None,
            "declaracion": (
                "Servidor con cuenta: cada cuenta ve solo lo suyo. "
                + (
                    "Esta conexión llega cifrada."
                    if https else
                    "Esta conexión no llega cifrada: sin conexión "
                    "cifrada delante no salgas de casa, porque la "
                    "contraseña "
                    "y los datos viajarían a la vista por la red.")
                + " Faltan el cifrado con dominio propio y el correo "
                "de recuperación para abrirlo a internet como "
                "servicio público; si olvidas tu contraseña, pide "
                "a quien administra que te la restablezca."),
        }
        estado["comprobado_en"] = datetime.now(UTC).isoformat()
        estado["intentos"] = (
            gestor.estado_intentos_cuenta(cuenta.correo)
            if cuenta else None)
        estado.update(gestor.estado_registro())
        return estado

    @app.post("/api/cuenta/sesion/actividad")
    def actividad_sesion_cuenta(peticion: Request) -> Any:
        """Uso real de la interfaz: renueva el plazo sin uso.

        Solo lo llama la interfaz ante uso de la persona (tocar,
        teclear, «seguir dentro»); las peticiones de fondo no
        renuevan. Si ya caducó, 401 en llano y no resucita.
        """
        if gestor is None:
            return _sin_modo_servidor()
        token = peticion.cookies.get("etlmaster_sesion", "")
        info = gestor.renovar_sesion(token)
        if info is None:
            return JSONResponse(
                status_code=401,
                content={
                    "detail": "Tu sesión se ha cerrado por seguridad. "
                    "Inicia sesión para seguir: volverás al proyecto "
                    "y al panel donde estabas. Lo guardado sigue "
                    "guardado; lo que no hubieras guardado no se ha "
                    "guardado."})
        return {"sesion": info}

    @app.post("/api/cuenta/registro", status_code=201)
    def registrar_cuenta(entrada: CuentaEntrada, peticion: Request) -> Any:
        """Crea la cuenta con su espacio aislado y abre sesión."""
        if gestor is None:
            return _sin_modo_servidor()
        ip = _ip_cliente(peticion)
        cuenta, token = gestor.registrar(entrada.correo, entrada.contrasena, ip)
        return _respuesta_sesion(peticion, cuenta, token, 201)

    @app.post("/api/cuenta/login")
    def iniciar_sesion_cuenta(entrada: CuentaEntrada, peticion: Request) -> Any:
        """Abre sesión; el fallo no dice si la cuenta existe."""
        if gestor is None:
            return _sin_modo_servidor()
        ip = _ip_cliente(peticion)
        cuenta, token = gestor.iniciar_sesion(entrada.correo, entrada.contrasena, ip)
        return _respuesta_sesion(peticion, cuenta, token, 200)

    @app.post("/api/cuenta/logout")
    def cerrar_sesion_cuenta(peticion: Request) -> Any:
        """Cierra la sesión en el servidor y borra la cookie."""
        if gestor is None:
            return _sin_modo_servidor()
        gestor.cerrar_sesion(peticion.cookies.get("etlmaster_sesion", ""))
        respuesta = JSONResponse(content={"cerrada": True})
        respuesta.delete_cookie(
            "etlmaster_sesion",
            path="/",
            httponly=True,
            samesite="lax",
            secure=_es_https(peticion),
        )
        return respuesta

    @app.post("/api/cuenta/contrasena")
    def cambiar_contrasena_cuenta(entrada: CambioContrasenaEntrada, peticion: Request) -> Any:
        """Cambia la contraseña propia; cierra las demás sesiones."""
        if gestor is None:
            return _sin_modo_servidor()
        token = peticion.cookies.get("etlmaster_sesion", "")
        cuenta = gestor.cuenta_de_sesion(token)
        gestor.cambiar_contrasena(cuenta, entrada.actual, entrada.nueva, token)
        return {
            "cambiada": True,
            "mensaje": "Contraseña cambiada. Las demás sesiones se han cerrado.",
        }

    @app.get("/api/cuenta/copia")
    def copia_cuenta(peticion: Request) -> Any:
        """Copia de seguridad ZIP de la propia cuenta."""
        if gestor is None:
            return _sin_modo_servidor()
        cuenta = gestor.cuenta_de_sesion(peticion.cookies.get("etlmaster_sesion", ""))
        datos = gestor.copia_cuenta(cuenta)
        fecha = datetime.now().strftime("%Y-%m-%d")
        return _respuesta_archivo(datos, f"copia-etlmaster-{fecha}.zip", "application/zip")

    @app.post("/api/cuenta/restaurar")
    async def restaurar_cuenta(
            peticion: Request, archivo: Annotated[UploadFile, File()],
            guardar_llave: Annotated[list[str], Form(default_factory=list)]) -> Any:
        """Restaura una copia validada de la propia cuenta."""
        _rechazar_guardar_llave_transporte(
            "Restaurar la copia de tu cuenta",
            _casilla_suelta_marcada(guardar_llave))
        if gestor is None:
            return _sin_modo_servidor()
        cuenta = gestor.cuenta_de_sesion(peticion.cookies.get("etlmaster_sesion", ""))
        contenido = await _leer_subida(archivo)
        gestor.comprobar_cuota(cuenta, len(contenido))
        return gestor.restaurar_cuenta(cuenta, contenido, max_bytes=_tope_subida_mb() * 1024 * 1024)

    @app.get("/api/cuenta/copia/estado")
    def estado_copia_cuenta(peticion: Request) -> Any:
        """Estado verdadero de la copia de la cuenta.

        Al abrir la app la interfaz lo pide sin bloquear el
        trabajo: si la última automática supera 24 h se hace en
        ese momento; con la aplicación cerrada no
        se promete nada.
        """
        if gestor is None:
            return _sin_modo_servidor()
        cuenta = gestor.cuenta_de_sesion(peticion.cookies.get("etlmaster_sesion", ""))
        return gestor.estado_copia_cuenta(cuenta)

    @app.post("/api/cuenta/copia/probar")
    async def probar_copia_cuenta(
            peticion: Request, archivo: Annotated[UploadFile, File()],
            guardar_llave: Annotated[list[str], Form(default_factory=list)]) -> Any:
        """Prueba la copia sin tocar lo vivo; queda registrada."""
        _rechazar_guardar_llave_transporte(
            "Probar la copia de tu cuenta",
            _casilla_suelta_marcada(guardar_llave))
        if gestor is None:
            return _sin_modo_servidor()
        cuenta = gestor.cuenta_de_sesion(peticion.cookies.get("etlmaster_sesion", ""))
        contenido = await _leer_subida(archivo)
        return gestor.probar_restauracion_cuenta(
            cuenta, contenido, max_bytes=_tope_subida_mb() * 1024 * 1024)

    @app.get("/api/copia")
    def copia_local() -> Any:
        """Copia descargable en local sin cuentas; queda registrada.

        En servidor no hay copia «local»: la de cada cuenta vive
        en /api/cuenta/copia y esta ruta lo dice en llano.
        """
        if gestor is not None:
            return JSONResponse(
                status_code=404,
                content={
                    "detail": "En modo servidor la copia es la de "
                    "tu cuenta, desde «Tu cuenta y tu copia»."})
        datos = servicio.copia_local()
        fecha = datetime.now().strftime("%Y-%m-%d")
        return _respuesta_archivo(
            datos, f"copia-etlmaster-{fecha}.zip", "application/zip")

    @app.get("/api/copia/estado")
    def estado_copia_local() -> Any:
        """Estado verdadero de la copia local."""
        if gestor is not None:
            return JSONResponse(
                status_code=404,
                content={
                    "detail": "En modo servidor el estado de la "
                    "copia es el de tu cuenta."})
        return servicio.estado_copia_local()

    @app.post("/api/copia/restaurar")
    async def restaurar_copia_local(
            archivo: Annotated[UploadFile, File()],
            guardar_llave: Annotated[list[str], Form(default_factory=list)]) -> Any:
        """Restaura una copia local validada entera.

        La confirmación que enseña qué se sustituye la pide la
        interfaz antes de subir el archivo; aquí se valida
        entero antes de tocar lo vivo.
        """
        _rechazar_guardar_llave_transporte(
            "Restaurar una copia",
            _casilla_suelta_marcada(guardar_llave))
        if gestor is not None:
            return JSONResponse(
                status_code=404,
                content={
                    "detail": "En modo servidor se restaura la "
                    "copia de tu cuenta."})
        contenido = await _leer_subida(archivo)
        return servicio.restaurar_copia_local(
            contenido, max_bytes=_tope_subida_mb() * 1024 * 1024)

    @app.post("/api/copia/probar")
    async def probar_copia_local(
            archivo: Annotated[UploadFile, File()],
            guardar_llave: Annotated[list[str], Form(default_factory=list)]) -> Any:
        """Prueba una copia local sin tocar lo vivo; se registra."""
        _rechazar_guardar_llave_transporte(
            "Probar una copia",
            _casilla_suelta_marcada(guardar_llave))
        if gestor is not None:
            return JSONResponse(
                status_code=404,
                content={
                    "detail": "En modo servidor la prueba es la "
                    "de la copia de tu cuenta."})
        contenido = await _leer_subida(archivo)
        return servicio.probar_restauracion_local(
            contenido, max_bytes=_tope_subida_mb() * 1024 * 1024)

    def _actor_admin() -> Any:
        if gestor is None:
            return None
        return _cuenta_contexto.get()

    @app.get("/api/admin/cuentas")
    def listar_cuentas_admin() -> Any:
        """Panel: cuentas, roles, estado, cuota y uso (solo admin)."""
        if gestor is None:
            return _sin_modo_servidor()
        return {"cuentas": gestor.listar_cuentas_admin(_actor_admin())}

    @app.post("/api/admin/cuentas", status_code=201)
    def crear_cuenta_admin(entrada: AdminCuentaEntrada) -> Any:
        """Panel: crear cuenta aunque el registro público esté cerrado."""
        if gestor is None:
            return _sin_modo_servidor()
        cuenta = gestor.crear_cuenta_admin(
            _actor_admin(), entrada.correo, entrada.contrasena, entrada.rol
        )
        return {"correo": cuenta.correo, "rol": cuenta.rol, "creada": True}

    @app.post("/api/admin/cuentas/accion")
    def accion_cuenta_admin(entrada: AdminAccionEntrada) -> Any:
        """Panel: rol, activar/desactivar, cuota o borrar (confirmado en UI)."""
        if gestor is None:
            return _sin_modo_servidor()
        # Atómica: si una parte no vale, ninguna se aplica a medias.
        return gestor.accion_admin(
            _actor_admin(), entrada.correo, entrada.rol, entrada.activa, entrada.cuota_mb
        )

    @app.post("/api/admin/cuentas/restablecer-contrasena")
    def restablecer_contrasena_admin(entrada: AdminRestablecerEntrada) -> Any:
        """Panel: restablecer contraseña, firmado en registro."""
        if gestor is None:
            return _sin_modo_servidor()
        return gestor.restablecer_contrasena_admin(
            _actor_admin(), entrada.correo, entrada.contrasena)

    @app.get("/api/registro")
    def registro_cuenta(
        limite: int = 200, desplazamiento: int = 0,
    ) -> Any:
        """Registro con «quién»: el tuyo y el de tus proyectos.

        En local firma «este equipo»; en servidor se juntan los
        hechos de proyecto (base de tu cuenta) y los de cuenta
        (acceso, contraseña, copia, administración que te
        nombra), sin hechos de otras cuentas y sin fallos de
        acceso, que son del registro de administración.
        """
        if not 1 <= limite <= 1000 or desplazamiento < 0:
            raise ValueError(
                "El registro se lee de 1 a 1000 hechos por "
                "página y sin desplazamiento negativo.")
        propio = servicio.listar_registro(
            limite=limite + desplazamiento, desplazamiento=0)
        if gestor is None:
            propio["hechos"] = propio["hechos"][
                desplazamiento:desplazamiento + limite]
            propio["ensenados"] = len(propio["hechos"])
            propio["limite"] = limite
            propio["desplazamiento"] = desplazamiento
            propio["hay_mas"] = (
                desplazamiento + propio["ensenados"]
                < propio["total"])
            return propio
        cuenta = _cuenta_contexto.get()
        central = gestor.listar_registro_cuenta(
            cuenta, limite=limite + desplazamiento,
            desplazamiento=0)
        vistos = set()
        hechos = []
        for hecho in propio["hechos"] + central["hechos"]:
            # El mismo hecho escrito en central y en la
            # base restaurada lleva la misma clave y cuenta una
            # sola vez; sin clave, la pareja tipo/fecha/texto.
            hecho_id = (hecho.get("detalle") or {}).get("hecho_id")
            clave = (
                ("hecho", hecho_id) if hecho_id else
                (hecho.get("tipo"), hecho.get("fecha_utc"),
                 hecho.get("texto")))
            if clave in vistos:
                continue
            vistos.add(clave)
            hechos.append(hecho)
        hechos.sort(
            key=lambda hecho: hecho.get("fecha_utc") or "",
            reverse=True)
        total = propio["total"] + central["total"] - (
            len(propio["hechos"]) + len(central["hechos"])
            - len(hechos))
        pagina = hechos[desplazamiento:desplazamiento + limite]
        desde = min(
            [fecha for fecha in (propio.get("desde"),
                                 central.get("desde")) if fecha],
            default=None)
        purgados = propio["purgados"] + central["purgados"]
        # La frase es la de la vista fusionada, fiel a
        # sus campos: desde real (el más antiguo de propio y
        # central) y podados totales de esta mirada, no la
        # declaración del registro propio a secas.
        try:
            desde_fecha = (
                datetime.fromisoformat(desde) if desde else None)
        except ValueError:
            desde_fecha = None
        return {
            "hechos": pagina,
            "total": total,
            "ensenados": len(pagina),
            "limite": limite,
            "desplazamiento": desplazamiento,
            "hay_mas": desplazamiento + len(pagina) < total,
            "desde": desde,
            "retencion_meses": 12,
            "purgados": purgados,
            "declaracion": declaracion_retencion_registro(
                desde_fecha, purgados),
            "fallo_registro": (
                propio.get("fallo_registro")
                or central.get("fallo_registro")),
            "orden_declarado": propio["orden_declarado"],
        }

    @app.get("/api/admin/registro")
    def registro_admin(
        limite: int = 200, desplazamiento: int = 0,
    ) -> Any:
        """Accesos y administración de todas, solo admin."""
        if gestor is None:
            return _sin_modo_servidor()
        if not 1 <= limite <= 1000 or desplazamiento < 0:
            raise ValueError(
                "El registro se lee de 1 a 1000 hechos por "
                "página y sin desplazamiento negativo.")
        return gestor.listar_registro_admin(
            _actor_admin(), limite=limite,
            desplazamiento=desplazamiento)

    @app.get("/api/configuracion")
    def configuracion() -> dict[str, Any]:
        """Ajustes vigentes que la interfaz enseña en Ajustes y ayuda."""
        retencion = 0
        try:
            from etlmaster.servidor.config import obtener_config

            retencion = int(getattr(obtener_config(), "retencion_cargas", 0) or 0)
        except Exception:
            try:
                retencion = int(os.environ.get("ETLMASTER_RETENCION_CARGAS", "0"))
            except ValueError:
                retencion = 0
        return {
            "version": __version__,
            "retencion_cargas": retencion,
            "modo_servidor": gestor is not None,
        }

    @app.get("/api/visita-guiada")
    def estado_visita_guiada() -> dict[str, Any]:
        """Si esta instalación ya vio la visita guiada.

        La marca vive en la carpeta de datos de la instalación
        (la de la cuenta en modo servidor), no en el navegador:
        datos nuevos enseñan la bienvenida aunque el navegador
        conserve su clave antigua. Solo viaja el sí o el no.
        """
        return servicio.estado_visita_guiada()

    @app.post("/api/visita-guiada/vista")
    def marcar_visita_guiada_vista() -> dict[str, Any]:
        """Marca la visita como vista en los datos de la instalación."""
        return servicio.marcar_visita_guiada_vista()

    @app.get("/api/red-local")
    def estado_red_local() -> dict[str, Any]:
        """Estado del acceso por red local para Ajustes (solo local)."""
        if gestor is not None:
            # En servidor manda la cuenta, no el código de red local.
            return {"activada": False, "codigo": "", "urls": [], "modo_servidor": True}
        from etlmaster.servidor.cli import _direcciones_red_local
        from etlmaster.servidor.config import obtener_config

        activada = _red_local_activada()
        puerto = 8103
        with contextlib.suppress(Exception):
            puerto = int(obtener_config().puerto or 8103)
        codigo = _codigo_red_local() if activada else ""
        return {
            "activada": activada,
            "codigo": codigo,
            "urls": [
                f"http://{direccion}:{puerto}/?codigo={codigo}"
                for direccion in _direcciones_red_local()
            ]
            if activada and codigo
            else [],
        }
