"""Guardia local y de sesión: quién puede hablar con la aplicación.

En local exige anfitrión de la propia máquina y origen propio en
las mutaciones; en modo servidor exige sesión y confirmación de
seguridad por petición, y fija el servicio y el actor de la
cuenta. También pone tope al cuerpo y rechaza JSON con claves
repetidas o textos que no se pueden guardar.
"""

import os
import secrets
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse

from etlmaster.datos.registro import actor_cuenta, fijar_actor_registro, retirar_actor_registro
from etlmaster.dominio.validaciones import TextoNoSanoError
from etlmaster.entrada.formatos import ClaveJsonDuplicadaError, cargar_json_sin_duplicadas

from .api_comun import (
    _cuenta_contexto,
    _guardar_llave_marcada_transporte,
    _revisar_guardar_llave_cuerpo_json,
    _servicio_contexto,
    _tope_subida_mb,
)
from .servidor import token_csrf


def _hosts_permitidos() -> set[str]:
    """Hosts desde los que se acepta hablar con la aplicación local.

    Returns:
        Nombres permitidos: la propia máquina y los que añada
        ``ETLMASTER_HOSTS_PERMITIDOS`` (separados por comas) para quien
        la sirva con otro nombre en su red.
    """

    # «testserver» es el host del cliente de pruebas, no un host de
    # producción: se admite solo si quien llama es ese cliente.
    permitidos = {"127.0.0.1", "localhost", "::1"}
    from etlmaster.servidor.config import obtener_config

    extra = obtener_config().hosts_permitidos
    permitidos.update(nombre.strip().lower() for nombre in extra.split(",") if nombre.strip())
    return permitidos


def _red_local_activada() -> bool:
    """True si el acceso desde la red local está activado a propósito.

    Apagado por defecto: solo con ``ETLMASTER_RED_LOCAL=1`` (o la
    configuración equivalente) la guardia acepta peticiones desde la
    red de casa, y siempre con el código de sesión.
    """
    declarado = os.environ.get("ETLMASTER_RED_LOCAL", "").strip().lower()
    if declarado in ("1", "true", "si", "sí"):
        return True
    if declarado in ("0", "false", "no"):
        return False
    try:
        from etlmaster.servidor.config import obtener_config

        return bool(obtener_config().red_local)
    except Exception:
        return False


def _codigo_red_local() -> str:
    """Código de sesión de la red local (vacío = nadie entra por ahí)."""
    codigo = os.environ.get("ETLMASTER_CODIGO_RED_LOCAL", "").strip()
    if codigo:
        return codigo
    try:
        from etlmaster.servidor.config import obtener_config

        return (obtener_config().codigo_red_local or "").strip()
    except Exception:
        return ""


def _es_ip_privada(direccion: str) -> bool:
    """True si es una IP de red local (RFC 1918) o loopback."""
    import ipaddress

    try:
        ip = ipaddress.ip_address(direccion)
    except ValueError:
        return False
    return ip.is_private or ip.is_loopback


def _es_loopback(direccion: str) -> bool:
    import ipaddress

    if direccion in ("localhost", "testclient"):
        return True
    try:
        return ipaddress.ip_address(direccion).is_loopback
    except ValueError:
        return False


def _proxy_de_confianza(cliente: str) -> bool:
    """True si el cliente inmediato es un proxy en el que confiar.

    Loopback siempre (el proxy de la misma máquina) y, además, las
    IP/redes de ``ETLMASTER_PROXIES_CONFIABLES`` para quien sirve
    tras un proxy en otra máquina o contenedor. Sin declararlas,
    un cliente cualquiera no puede fingir ser el proxy.
    """
    if _es_loopback(cliente):
        return True
    import ipaddress

    try:
        direccion = ipaddress.ip_address(cliente)
    except ValueError:
        return False
    try:
        from etlmaster.servidor.config import obtener_config

        declarados = obtener_config().proxies_confiables
    except Exception:
        return False
    for trozo in declarados.split(","):
        trozo = trozo.strip()
        if not trozo:
            continue
        try:
            if "/" in trozo:
                if direccion in ipaddress.ip_network(trozo, strict=False):
                    return True
            elif direccion == ipaddress.ip_address(trozo):
                return True
        except ValueError:
            continue
    return False


def _ip_cliente(peticion: Request) -> str:
    """IP real del cliente para los límites de intentos.

    Tras un proxy de confianza se recorre ``X-Forwarded-For`` desde
    el último salto hacia atrás saltando los proxies de confianza:
    manda el primer salto que no es de confianza. El primero de la
    cadena lo pudo inventar quien hizo la petición (fingir otra IP
    para saltarse el límite); el último salto real lo escribió el
    proxy de confianza. Sin proxy de confianza, la IP inmediata.
    """
    cliente = peticion.client.host if peticion.client else ""
    if cliente and _proxy_de_confianza(cliente):
        import ipaddress

        cadena = [
            trozo.strip()
            for trozo in (peticion.headers.get("x-forwarded-for") or "").split(",")
            if trozo.strip()
        ]
        for salto in reversed(cadena):
            try:
                direccion = str(ipaddress.ip_address(salto))
            except ValueError:
                continue  # salto basura: no tapa al anterior real
            if not _proxy_de_confianza(direccion):
                return direccion
        # Toda la cadena es de confianza: el origen es el primero.
        for salto in cadena:
            try:
                return str(ipaddress.ip_address(salto))
            except ValueError:
                continue
        return cliente
    return cliente


def _es_https(peticion: Request) -> bool:
    """True si llegó por HTTPS directo o tras proxy de confianza.

    X-Forwarded-Proto solo se cree si el cliente inmediato es el
    proxy de la misma máquina o uno declarado en
    ``ETLMASTER_PROXIES_CONFIABLES``: un cliente remoto fingiendo
    el proxy no puede forzar HSTS ni cookie Secure.
    """
    if peticion.url.scheme == "https":
        return True
    cliente = peticion.client.host if peticion.client else ""
    if not _proxy_de_confianza(cliente):
        return False
    reenviado = (peticion.headers.get("x-forwarded-proto") or "").split(",")[0].strip().lower()
    return reenviado == "https"


def _tipo_contenido(peticion: Request) -> str:
    """Content-Type normalizado: minúsculas y sin parámetros."""
    return (peticion.headers.get("content-type") or "").split(";")[0].strip().lower()


def _es_json(peticion: Request) -> bool:
    tipo = _tipo_contenido(peticion)
    return tipo == "application/json" or tipo.endswith("+json")


def _host_y_puerto(cabecera: str, esquema: str = "http") -> tuple[str, int]:
    """Host y puerto efectivo de una cabecera Host u Origin.

    Sin puerto escrito, el puerto efectivo es el del esquema
    (80/443): antes, un Host sin puerto aceptaba cualquier puerto
    de Origin y otra página local en otro puerto podía operar la
    aplicación (CSRF local). IPv6 va entre corchetes
    (``[::1]:8103``) y se devuelve sin ellos.
    """
    texto = (cabecera or "").strip().lower()
    defecto = 443 if esquema == "https" else 80
    # Puerto basura («localhost:basura», «:99999», «[::1]sobra») es
    # cabecera inválida (puerto -1), no el puerto por defecto: antes
    # se aceptaba como si no llevara puerto y el Origin casaba.
    if texto.startswith("["):
        cierre = texto.find("]")
        if cierre == -1:
            return texto.strip("[]"), -1
        host = texto[1:cierre]
        resto = texto[cierre + 1 :]
        if not resto:
            return host, defecto
        if resto.startswith(":") and resto[1:].isdigit() and 1 <= int(resto[1:]) <= 65535:
            return host, int(resto[1:])
        return host, -1
    if texto.count(":") == 1:
        host, puerto = texto.rsplit(":", 1)
        if puerto.isdigit() and 1 <= int(puerto) <= 65535:
            return host, int(puerto)
        return host, -1
    if ":" in texto:
        return texto, -1
    return texto, defecto


def _instalar_guardia_local(app: FastAPI, gestor: Any = None) -> None:
    """Protege la aplicación local de webs ajenas y añade cabeceras.

    La app no tiene cuentas porque es local de un solo usuario, pero sin
    esta guardia una web cualquiera visitada en el navegador podría
    crear proyectos, subir archivos o pedir la instalación de R con
    peticiones simples (CSRF), y con DNS rebinding hasta leer
    respuestas. Se exige Host de la propia máquina y, en peticiones que
    cambian algo, Origin propio o ausente. De paso: cabeceras contra
    clickjacking y sniffing.

    Args:
        app: aplicación FastAPI recién creada.
        gestor: gestor de cuentas si el modo servidor está activado;
            con él, además de la guardia local se exige sesión en la
            API y token CSRF en cada mutación, y el servicio de la
            cuenta queda fijado para la petición.
    """

    # Lo único ajeno que se abre es el selector oficial de hojas de
    # Google: su script vive en apis.google.com y su ventana es un marco
    # de docs.google.com. Nada más se relaja.
    csp = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline' https://apis.google.com; "
        "style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
        "font-src 'self'; "
        "connect-src 'self' https://apis.google.com; "
        "frame-src https://docs.google.com; object-src 'none'; "
        "base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
    )

    def _con_cabeceras(respuesta: Any, ruta: str, peticion: Any = None) -> Any:
        respuesta.headers.setdefault("X-Content-Type-Options", "nosniff")
        respuesta.headers.setdefault("X-Frame-Options", "DENY")
        respuesta.headers.setdefault("Content-Security-Policy", csp)
        respuesta.headers.setdefault("Referrer-Policy", "no-referrer")
        respuesta.headers.setdefault("Cross-Origin-Resource-Policy", "same-origin")
        respuesta.headers.setdefault(
            "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
        )
        if ruta.startswith(("/api/", "/auth/")):
            respuesta.headers.setdefault("Cache-Control", "no-store")
        if peticion is not None and _es_https(peticion):
            respuesta.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )
        return respuesta

    @app.middleware("http")
    async def _guardia(peticion: Request, siguiente: Any) -> Any:
        from urllib.parse import urlparse

        cabecera_host = (peticion.headers.get("host") or "").lower()
        # Tras un proxy HTTPS el esquema que ve la persona es https
        # aunque dentro sea http: el puerto efectivo sale de ese.
        esquema = "https" if _es_https(peticion) else peticion.url.scheme
        host, puerto_host = _host_y_puerto(cabecera_host, esquema)
        cliente = peticion.client.host if peticion.client else ""
        es_local = puerto_host != -1 and (
            host in _hosts_permitidos() or (host == "testserver" and cliente == "testclient")
        )
        cuenta = None
        # Red local (probar en el móvil): solo si se activó a
        # propósito, solo desde IP privada de casa y solo con el
        # código de sesión (cookie tras abrir la URL con ?codigo=).
        # Nunca internet: una IP pública se rechaza siempre.
        if not es_local:
            codigo = _codigo_red_local()
            en_red_local = (
                gestor is None
                and _red_local_activada()
                and bool(codigo)
                and _es_ip_privada(host)
                and _es_ip_privada(cliente)
            )
            if not en_red_local:
                return _con_cabeceras(
                    JSONResponse(
                        status_code=403,
                        content={
                            "detail": (
                                "Este servidor no responde con ese nombre. "
                                "Quien lo administra debe añadir el dominio a "
                                "ETLMASTER_HOSTS_PERMITIDOS."
                                if gestor is not None
                                else "Esta aplicación solo responde en tu propio "
                                "equipo. Ábrela desde http://127.0.0.1:8103/. Para "
                                "probarla en el móvil, activa el acceso desde la "
                                "red local en Ajustes y ayuda."
                            )
                        },
                    ),
                    peticion.url.path,
                )
            import secrets as _secrets

            dado = peticion.query_params.get("codigo") or peticion.cookies.get(
                "etlmaster_red_local", ""
            )
            if not _secrets.compare_digest(dado, codigo):
                return _con_cabeceras(
                    JSONResponse(
                        status_code=403,
                        content={
                            "detail": "Falta el código de sesión de la red "
                            "local o no es correcto. Abre en el móvil la "
                            "dirección completa que enseña ETLMaster en "
                            "Ajustes y ayuda, con su código."
                        },
                    ),
                    peticion.url.path,
                )
            if peticion.query_params.get("codigo"):
                # Código correcto en la URL: cookie de sesión y URL
                # limpia, para que el código no quede en el historial.
                respuesta = RedirectResponse(url="/", status_code=303)
                respuesta.set_cookie(
                    "etlmaster_red_local",
                    codigo,
                    httponly=True,
                    samesite="strict",
                    path="/",
                )
                return _con_cabeceras(respuesta, peticion.url.path)
            # Lo sensible (instalar R/Parquet, Google) solo desde el
            # propio equipo, aunque el móvil tenga el código.
            if peticion.url.path.startswith(
                ("/auth/", "/api/r/", "/api/parquet/", "/api/google/", "/api/red-local")
            ):
                return _con_cabeceras(
                    JSONResponse(
                        status_code=403,
                        content={
                            "detail": "Esto solo se puede hacer desde el "
                            "propio equipo, no desde la red local."
                        },
                    ),
                    peticion.url.path,
                )
        # La casilla de guardar la llave en la dirección (?guardar_
        # llave=true) no la lee ningún endpoint: ignorarla sería
        # silencio contra la verdad en todo camino (cargar,
        # probar, previa, actualizar, exportar). Marcada se
        # rechaza en llano diciendo dónde sí viaja; sin marcar
        # («false»/«0»/«no»/«off») pasa como siempre; un texto
        # raro («si») es error de forma, como en el cuerpo JSON.
        if peticion.url.path.startswith(("/api/", "/auth/")):
            valores_casilla = peticion.query_params.getlist(
                "guardar_llave")
            if valores_casilla:
                try:
                    marcada_en_direccion = any(
                        _guardar_llave_marcada_transporte(valor)
                        for valor in valores_casilla)
                except ValueError as error:
                    return _con_cabeceras(
                        JSONResponse(
                            status_code=422,
                            content={"detail": str(error)}),
                        peticion.url.path,
                    )
                if marcada_en_direccion:
                    return _con_cabeceras(
                        JSONResponse(
                            status_code=400,
                            content={
                                "detail": (
                                    "La casilla de guardar la llave "
                                    "no viaja en la dirección de la "
                                    "petición y así no se guardaría "
                                    "ninguna llave. Márcala en el "
                                    "formulario de carga de la "
                                    "fuente BD o API, o guarda la "
                                    "llave en Ajustes, «Llaves de "
                                    "fuentes». No se ha guardado "
                                    "nada.")}),
                        peticion.url.path,
                    )
        if gestor is not None:
            ruta = peticion.url.path
            publicas = {
                "/",
                "/activos/inter-variable.woff2",
                "/activos/echarts.min.js",
                "/activos/gridstack-all.js",
                "/activos/gridstack.min.css",
                "/activos/etlmaster-icono.svg",
                "/activos/etlmaster-lockup-claro.svg",
                "/activos/etlmaster-lockup-oscuro.svg",
                "/activos/etlmaster-simbolo-claro.svg",
                "/activos/etlmaster-simbolo-oscuro.svg",
                "/activos/etlmaster-favicon-claro.svg",
                "/activos/etlmaster-favicon-oscuro.svg",
                "/activos/etlmaster-favicon-claro-48.png",
                "/activos/etlmaster-favicon-claro-32.png",
                "/activos/etlmaster-favicon-claro-16.png",
                "/activos/etlmaster-favicon-oscuro-48.png",
                "/activos/etlmaster-favicon-oscuro-32.png",
                "/activos/etlmaster-favicon-oscuro-16.png",
                "/api/salud",
                "/api/servidor/estado",
                "/api/cuenta/registro",
                "/api/cuenta/login",
            }
            token = peticion.cookies.get("etlmaster_sesion", "")
            cuenta = gestor.cuenta_de_sesion(token) if token else None
            if ruta not in publicas and ruta.startswith(("/api/", "/auth/")):
                if cuenta is None:
                    return _con_cabeceras(
                        JSONResponse(
                            status_code=401,
                            content={
                                "detail": "Tu sesión se ha cerrado por seguridad o aún no "
                                "has entrado. Inicia sesión para seguir: "
                                "volverás al proyecto y al panel donde "
                                "estabas. Lo guardado sigue guardado; lo "
                                "que no hubieras guardado no se ha "
                                "guardado."
                            },
                        ),
                        ruta,
                        peticion,
                    )
                if peticion.method not in ("GET", "HEAD", "OPTIONS"):
                    dado = peticion.headers.get("x-csrf-token", "")
                    if not secrets.compare_digest(dado, token_csrf(token)):
                        return _con_cabeceras(
                            JSONResponse(
                                status_code=403,
                                content={
                                    "detail": "Esta acción no lleva la "
                                    "confirmación de seguridad de tu sesión "
                                    "y se ha rechazado sin aplicar nada. "
                                    "Recarga la página e inténtalo de nuevo."
                                },
                            ),
                            ruta,
                            peticion,
                        )
        if len(peticion.headers.getlist("content-type")) > 1:
            # Dos Content-Type: un intermediario puede quedarse con
            # uno y nosotros con otro (text/plain delante tapaba el
            # JSON y sus claves repetidas). Ambiguo se rechaza.
            return _con_cabeceras(
                JSONResponse(
                    status_code=400,
                    content={
                        "detail": "La petición trae la cabecera Content-Type "
                        "repetida y no se puede saber qué trae el cuerpo. "
                        "No se ha guardado nada: déjala una sola vez y "
                        "reinténtalo."
                    },
                ),
                peticion.url.path,
            )
        # Tope de cuerpo antes de parsear: JSON holgado para un lienzo
        # grande; multipart según el tope de subida configurado.
        longitud = peticion.headers.get("content-length")
        if longitud and longitud.isdigit():
            tipo = _tipo_contenido(peticion)
            if tipo.startswith("multipart/"):
                tope_mb = _tope_subida_mb()
                tope = (tope_mb + 1) * 1024 * 1024
            else:
                tope = 16 * 1024 * 1024
            if int(longitud) > tope:
                return _con_cabeceras(
                    JSONResponse(
                        status_code=413,
                        content={
                            "detail": "Lo enviado es demasiado grande y no se "
                            "ha guardado nada. Reduce el archivo o el lienzo "
                            "y vuelve a intentarlo."
                        },
                    ),
                    peticion.url.path,
                )
        if not longitud and (
                peticion.method not in ("GET", "HEAD", "OPTIONS")
                or (_es_json(peticion) and peticion.url.path.startswith(
                    ("/api/", "/auth/")))):
            # También un GET/HEAD/OPTIONS con cuerpo JSON en la
            # API: su cuerpo se lee con tope para revisarlo abajo
            # igual que el de una mutación, nunca a ciegas.
            tipo = _tipo_contenido(peticion)
            tope = ((_tope_subida_mb() + 1) if tipo.startswith("multipart/") else 16) * 1024 * 1024
            trozos = []
            total = 0
            async for trozo in peticion.stream():
                total += len(trozo)
                if total > tope:
                    return _con_cabeceras(
                        JSONResponse(
                            status_code=413,
                            content={
                                "detail": (
                                    "Lo enviado es demasiado grande y no se ha "
                                    "guardado nada. Reduce el archivo o el lienzo "
                                    "y vuelve a intentarlo."
                                )
                            },
                        ),
                        peticion.url.path,
                    )
                trozos.append(trozo)
            peticion._body = b"".join(trozos)
        # Cuerpo JSON sin claves repetidas: FastAPI/pydantic se queda
        # con la última y la otra se pierde sin aviso (mismo patrón
        # cerrado en la llegada y en importar). Se comprueba aquí, en
        # el transporte, antes de que ninguna ruta cree nada. En la
        # API y en /auth/ también en GET/HEAD/OPTIONS con cuerpo, y
        # de paso ningún «guardar_llave» del cuerpo se ignora en
        # silencio: extra o anidado marcado o raro se rechaza aquí
        # en llano, sin aplicar nada, y el campo declarado de cada
        # camino pasa a su lógica.
        if _es_json(peticion) and (
                peticion.method not in ("GET", "HEAD", "OPTIONS")
                or peticion.url.path.startswith(("/api/", "/auth/"))):
            cuerpo = await peticion.body()
            if cuerpo.strip():
                try:
                    # Starlette acepta BOM y UTF-16/32 al parsear el
                    # JSON: comprobar solo UTF-8 dejaba pasar las
                    # claves repetidas escritas en esas codificaciones.
                    if cuerpo[:4] in (b"\xff\xfe\x00\x00", b"\x00\x00\xfe\xff"):
                        texto_cuerpo = cuerpo.decode("utf-32")
                    elif cuerpo[:2] in (b"\xff\xfe", b"\xfe\xff"):
                        texto_cuerpo = cuerpo.decode("utf-16")
                    else:
                        texto_cuerpo = cuerpo.decode("utf-8-sig")
                    datos_cuerpo = cargar_json_sin_duplicadas(
                        texto_cuerpo)
                    if peticion.url.path.startswith(
                            ("/api/", "/auth/")):
                        rechazo_casilla = (
                            _revisar_guardar_llave_cuerpo_json(
                                peticion.method,
                                peticion.url.path, datos_cuerpo))
                        if rechazo_casilla is not None:
                            codigo_casilla, detalle_casilla = (
                                rechazo_casilla)
                            return _con_cabeceras(
                                JSONResponse(
                                    status_code=codigo_casilla,
                                    content={
                                        "detail": detalle_casilla}),
                                peticion.url.path,
                            )
                except ClaveJsonDuplicadaError as fallo:
                    return _con_cabeceras(
                        JSONResponse(
                            status_code=422,
                            content={
                                "detail": (
                                    f"La petición trae la clave «{fallo.clave}» "
                                    "repetida y una taparía a la otra. No se ha "
                                    "guardado nada: deja una sola y reinténtalo."
                                )
                            },
                        ),
                        peticion.url.path,
                    )
                except TextoNoSanoError as fallo:
                    # Surrogate suelto, nulo o control en cualquier
                    # texto del cuerpo (un nombre, el detalle de una
                    # fuente, un parámetro): no se puede guardar tal
                    # cual y no se sanea en silencio. Se rechaza
                    # aquí, antes de que ninguna ruta cree o toque
                    # nada, en vez de caer al persistir con el error
                    # crudo del códec.
                    return _con_cabeceras(
                        JSONResponse(
                            status_code=422,
                            content={
                                "detail": (
                                    f"La petición trae en «{fallo.ruta}» un "
                                    "texto con caracteres que no se pueden "
                                    "guardar (un carácter suelto o de "
                                    "control), así que no vale tal cual. "
                                    "No se ha guardado nada: corrige ese "
                                    "campo y vuelve a intentarlo."
                                )
                            },
                        ),
                        peticion.url.path,
                    )
                except RecursionError:
                    return _con_cabeceras(
                        JSONResponse(
                            status_code=422,
                            content={
                                "detail": (
                                    "La petición trae un JSON anidado "
                                    "demasiado profundo para leerlo. No se "
                                    "ha guardado nada: simplifícalo y "
                                    "reinténtalo."
                                )
                            },
                        ),
                        peticion.url.path,
                    )
                except (ValueError, UnicodeDecodeError):
                    pass  # JSON inválido: lo rechaza FastAPI como siempre.
        ruta_sensible = peticion.url.path.startswith(
            ("/auth/google/login", "/api/r/", "/api/parquet/", "/api/google/")
        )
        if peticion.method not in ("GET", "HEAD", "OPTIONS") or ruta_sensible:
            # Otra página servida desde localhost en otro puerto no es
            # esta aplicación: el Origin debe coincidir con el Host
            # exacto (nombre y puerto) de la petición.
            if peticion.headers.get("sec-fetch-site") == "cross-site":
                return _con_cabeceras(
                    JSONResponse(
                        status_code=403,
                        content={
                            "detail": "La petición viene de otra página y se "
                            "ha rechazado por seguridad."
                        },
                    ),
                    peticion.url.path,
                )
            origen = peticion.headers.get("origin")
            if origen:
                partes = urlparse(origen)
                host_origen = (partes.hostname or "").lower()
                try:
                    puerto_origen = partes.port or (443 if partes.scheme == "https" else 80)
                except ValueError:
                    puerto_origen = -1
                # Mismo origen de verdad: mismo nombre y mismo puerto
                # efectivo. «localhost» y «127.0.0.1» no se mezclan, y
                # un Host sin puerto es 80/443, no «cualquier puerto».
                mismo_origen = host_origen == host and puerto_host == puerto_origen
                if not mismo_origen:
                    return _con_cabeceras(
                        JSONResponse(
                            status_code=403,
                            content={
                                "detail": "La petición viene de otra página y se "
                                "ha rechazado por seguridad."
                            },
                        ),
                        peticion.url.path,
                    )
        marca = None
        marca_cuenta = None
        marca_actor = None
        uso = None
        if gestor is not None and cuenta is not None:
            # Rutas de la propia cuenta que no necesitan el servicio:
            # con la base de la cuenta dañada tienen que seguir
            # funcionando para poder restaurar una copia. Pedir el
            # servicio antes de llegar a ellas lo impedía.
            sin_servicio = peticion.url.path in (
                "/api/servidor/estado",
                "/api/cuenta/login",
                "/api/cuenta/registro",
                "/api/cuenta/logout",
                "/api/cuenta/sesion/actividad",
                "/api/cuenta/contrasena",
                "/api/cuenta/copia",
                "/api/cuenta/restaurar",
            )
            if peticion.url.path not in ("/api/cuenta/restaurar", "/api/cuenta/copia"):
                uso = gestor.cuenta_en_uso(cuenta)
                try:
                    uso.__enter__()
                except Exception as error:
                    from etlmaster.servidor.servidor import ErrorServidor as _ES

                    if isinstance(error, _ES):
                        return _con_cabeceras(
                            JSONResponse(status_code=error.codigo, content={"detail": str(error)}),
                            peticion.url.path,
                            peticion,
                        )
                    raise
            if not sin_servicio:
                try:
                    marca = _servicio_contexto.set(gestor.servicio_de(cuenta))
                except Exception as error:
                    from etlmaster.servidor.servidor import ErrorServidor as _ES

                    if uso is not None:
                        uso.__exit__(None, None, None)
                    if isinstance(error, _ES):
                        return _con_cabeceras(
                            JSONResponse(status_code=error.codigo, content={"detail": str(error)}),
                            peticion.url.path,
                            peticion,
                        )
                    raise
            marca_cuenta = _cuenta_contexto.set(cuenta)
            # El actor del registro es la cuenta de esta
            # sesión, por petición; dos sesiones a la vez firman
            # cada una lo suyo sin compartir contexto.
            marca_actor = fijar_actor_registro(actor_cuenta(
                cuenta.id, cuenta.correo, cuenta.rol))
        try:
            respuesta = await siguiente(peticion)
        finally:
            if uso is not None:
                uso.__exit__(None, None, None)
            if marca is not None:
                _servicio_contexto.reset(marca)
            if marca_cuenta is not None:
                _cuenta_contexto.reset(marca_cuenta)
            if marca_actor is not None:
                retirar_actor_registro(marca_actor)
        return _con_cabeceras(respuesta, peticion.url.path, peticion)
