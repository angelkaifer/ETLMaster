"""Modo servidor multi-cliente de ETLMaster, opt-in.

Sin ``ETLMASTER_MODO_SERVIDOR=1`` este módulo no se usa: el modo local
de un solo usuario, sin cuentas, sigue intacto. Con el modo servidor,
cada cuenta tiene su propia base SQLite y su propia carpeta de datos
(proyectos, token de Google, paquetes de R y programaciones no se
comparten entre cuentas), y el servicio de aplicación de cada cuenta
se cachea con su propio programador.

Seguridad con solo la biblioteca estándar: contraseñas con scrypt
salado, sesiones con token aleatorio guardado solo como huella
SHA-256, expiración absoluta y cierre tras 30 minutos sin uso, registro público solo hasta la
primera cuenta salvo
apertura expresa, recuperación restableciendo administración desde
el panel o la CLI local, límite de intentos de
acceso y mensajes que no dicen si una cuenta existe. No finge
HTTPS: fuera de casa hace falta un proxy HTTPS delante. No es
todavía un servicio público de producción: faltan TLS con dominio
propio, correo de recuperación y, si el volumen lo pide, Postgres
multi-tenant en vez de un SQLite por cuenta.

El gestor vive por oficio: arranque y registro en
``servidor_base``, cuentas y sesiones en ``servidor_cuentas``,
administración y cuota en ``servidor_admin``, servicio por
cuenta en ``servidor_servicios`` y copia por cuenta en
``servidor_copias_cuenta``.
"""

import os
from pathlib import Path

from .servidor_admin import (  # noqa: F401
    _GestorAdmin,
)
from .servidor_base import (  # noqa: F401
    _EXCLUIDOS_COPIA,
    _EXTENSIONES_INSTALADOR,
    _HUELLA_RELLENO,
    _PATRON_CORREO,
    _PRESERVADOS_RESTAURAR,
    _RESERVADOS_WINDOWS,
    _SCRYPT_N,
    _SCRYPT_P,
    _SCRYPT_R,
    MENSAJE_ACCESO,
    ROLES,
    Cuenta,
    ErrorServidor,
    _archivos_datos_admitidos,
    _componente_no_restaurable,
    _contrasena_valida,
    _es_instalador,
    _excluido_de_copia,
    _GestorBase,
    _huella_contrasena,
    _suprimir_oserror,
    _version_tupla,
    probar_copia_contenido,
    token_csrf,
)
from .servidor_copias_cuenta import (  # noqa: F401
    _GestorCopiasCuenta,
)
from .servidor_cuentas import (  # noqa: F401
    _GestorCuentas,
)
from .servidor_servicios import (  # noqa: F401
    _GestorServicios,
)


class GestorServidor(
    _GestorBase,
    _GestorCuentas,
    _GestorAdmin,
    _GestorServicios,
    _GestorCopiasCuenta,
):
    """Cuentas, sesiones y servicio aislado por cuenta.

    Args:
        raiz: carpeta raíz del modo servidor; dentro viven
            ``cuentas.db`` (cuentas y sesiones) y ``cuentas/<id>/``
            con la base y los datos de cada cuenta.
        registro_abierto: None = solo la primera cuenta,
            que administra; True = apertura expresa a cualquiera;
            False = cerrado siempre, ni la primera.
        sesion_horas: duración máxima de una sesión, aunque haya uso.
        sesion_inactividad_minutos: cierre sin uso;
            solo el uso real de la interfaz lo renueva, nunca las
            peticiones de fondo.
        iniciar_programadores: arrancar el programador de cada cuenta
            al crear su servicio (en copia/restauración por CLI, no).
        max_intentos: fallos de acceso por ventana antes del 429.
        ventana_intentos_segundos: ventana del límite de intentos.
        max_sesiones_por_cuenta: sesiones vivas a la vez por cuenta;
            al entrar de nuevo se cierran las más antiguas.
        max_pasadas_simultaneas: pasadas programadas a la vez en
            todo el servidor; las demás
            cuentas esperan turno, sin omitirse por esperar.
        intervalo_vigilancia_segundos: cada cuánto el proceso
            servidor revisa que toda cuenta activa tenga su
            programador en marcha (reactivar
            por CLI tras desactivar por panel dejaba la cuenta
            activa sin servicio en el servidor).
    """


def gestor_desde_config() -> GestorServidor:
    """Gestor según la configuración del entorno (modo servidor)."""
    from etlmaster.servidor.config import obtener_config

    config = obtener_config()
    raiz = config.servidor_dir or str(Path.home() / ".etlmaster-servidor")
    return GestorServidor(
        raiz,
        registro_abierto=config.registro_abierto,
        sesion_horas=config.sesion_horas,
        sesion_inactividad_minutos=config.sesion_inactividad_minutos,
        max_servicios_cache=config.servidor_max_servicios,
        max_sesiones_por_cuenta=config.servidor_max_sesiones,
        max_pasadas_simultaneas=config.servidor_max_pasadas,
    )


def modo_servidor_activado() -> bool:
    """True si el entorno pide el modo servidor multi-cliente."""
    declarado = os.environ.get("ETLMASTER_MODO_SERVIDOR", "").strip().lower()
    if declarado in ("1", "true", "si", "sí"):
        return True
    if declarado in ("0", "false", "no"):
        return False
    try:
        from etlmaster.servidor.config import obtener_config

        return bool(obtener_config().modo_servidor)
    except Exception:
        return False


__all__ = [
    "Cuenta",
    "ErrorServidor",
    "GestorServidor",
    "MENSAJE_ACCESO",
    "ROLES",
    "gestor_desde_config",
    "modo_servidor_activado",
    "probar_copia_contenido",
    "token_csrf",
]
