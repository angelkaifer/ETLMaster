"""Secretos que nunca salen: claves, direcciones y fuentes.

Una dirección con credenciales o un detalle con una llave no
viajan a la pantalla, al registro ni a un archivo compartido:
aquí se reconoce qué es sensible y se tapa antes de salir.
"""

import math
import re
from datetime import datetime
from typing import Any

from etlmaster.dominio.dominio import Fuente

# Claves que nunca viajan en un archivo .etlmaster: la conexión de una
# fuente de base de datos o API se exporta sin secreto y al importarla
# se vuelve a pedir. La comparación es por clave exacta o por tramo
# inequívoco («client_secret», «mi_token»): «clave_principal» de unir
# tablas y «pide_clave» de una API no son secretos y se conservan.
_CLAVES_SENSIBLES = {
    "clave",
    "clave_api",
    "clave_privada",
    "api_key",
    "apikey",
    "contrasena",
    "contraseña",
    "password",
    "passwd",
    "token",
    "access_token",
    "refresh_token",
    "secret",
    "secreto",
    "authorization",
    "autorizacion",
    "auth",
    "bearer",
    "credencial",
    "credenciales",
    "private_key",
}

_TRAMOS_SENSIBLES = {
    "contrasena",
    "contraseña",
    "password",
    "passwd",
    "pwd",
    "token",
    "secret",
    "secreto",
    "credencial",
    "credenciales",
    "key",
    "sig",
    "signature",
    "firma",
    "session",
    "sesion",
    "auth",
    "bearer",
    "authorization",
    "autorizacion",
}

# Pares de tramos que juntos son credencial aunque sueltos no lo sean:
# «claveApi» es la clave de la API, pero «clave_principal» no.
_PARES_SENSIBLES = {("clave", "api"), ("api", "clave"), ("clave", "privada")}


def _es_clave_sensible(clave: Any) -> bool:
    """Dice si una clave de detalle o parámetros guarda un secreto.

    Args:
        clave: clave tal cual viene en el diccionario.

    Returns:
        ``True`` si la clave es una credencial conocida o lleva un tramo
        inequívoco de credencial (token, secret, contraseña…).
    """
    if not isinstance(clave, str):
        return False
    limpia = clave.strip()
    normalizada = limpia.casefold()
    if normalizada in _CLAVES_SENSIBLES or normalizada == "pwd":
        return True
    # camelCase y siglas: «accessToken» → access+token, «claveAPI» →
    # clave+API, «APIKey» → API+Key. Sin separar, esas claves viajaban
    # en el archivo exportado con su secreto dentro.
    separada = re.sub(r"(?<=[a-záéíóúñ0-9])(?=[A-ZÁÉÍÓÚÑ])", "_", limpia)
    separada = re.sub(r"(?<=[A-ZÁÉÍÓÚÑ])(?=[A-ZÁÉÍÓÚÑ][a-záéíóúñ])", "_", separada)
    tramos = [t for t in re.split(r"[^0-9a-záéíóúñ]+", separada.casefold()) if t]
    if any(tramo in _TRAMOS_SENSIBLES for tramo in tramos):
        return True
    return any(par in _PARES_SENSIBLES for par in zip(tramos, tramos[1:], strict=False))


def _limpiar_direccion(texto: str) -> str:
    """Quita credenciales incrustadas en una dirección web.

    Args:
        texto: dirección tal cual está guardada en el detalle.

    Returns:
        La dirección sin usuario/contraseña incrustados y sin parámetros
        de consulta sensibles (``?api_key=…``); si no es una dirección
        http(s) con credenciales, vuelve tal cual.
    """
    from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

    if not texto.lower().startswith(("http://", "https://")):
        # Cadena de conexión («Server=x;accessToken=…;Database=y»): se
        # retiran los pares sensibles y se conserva el resto tal cual.
        if "=" in texto and ";" in texto:
            pares = texto.split(";")
            limpios = [
                par
                for par in pares
                if not ("=" in par and _es_clave_sensible(par.split("=", 1)[0].strip()))
            ]
            if len(limpios) != len(pares):
                return ";".join(limpios)
        return texto
    partes = urlparse(texto)
    servidor = partes.hostname or ""
    if partes.port:
        servidor = f"{servidor}:{partes.port}"
    consulta = [
        (clave, valor)
        for clave, valor in parse_qsl(partes.query, keep_blank_values=True)
        if not _es_clave_sensible(clave)
    ]
    return urlunparse(
        (partes.scheme, servidor, partes.path, partes.params, urlencode(consulta), "")
    )


def _sin_secretos(valor: Any) -> Any:
    """Copia un detalle o parámetros sin credenciales, lista para archivo.

    Args:
        valor: detalle de fuente o parámetros de paso/informe.

    Returns:
        Copia sin claves sensibles, con direcciones web limpias y los
        flotantes no finitos marcados para caber en JSON estricto.
    """
    if isinstance(valor, dict):
        return {
            clave: _sin_secretos(dato)
            for clave, dato in valor.items()
            if not _es_clave_sensible(clave)
        }
    if isinstance(valor, list | tuple):
        return [_sin_secretos(dato) for dato in valor]
    if isinstance(valor, str):
        return _limpiar_direccion(valor)
    if isinstance(valor, float) and not math.isfinite(valor):
        return {"__numero_no_finito__": str(valor)}
    return valor


def _de_donde_fuente(fuente: Fuente) -> str:
    """Origen concreto de una fuente en llano, lista blanca.

    Solo viaja este texto al panel de fuentes: nunca el ``detalle``
    crudo, así un campo futuro (usuario, servidor, ids, claves) no se
    filtra solo. La dirección web sale limpia de credenciales y de
    parámetros de consulta sensibles.
    """
    detalle = fuente.detalle or {}

    def _texto(clave: str) -> str:
        valor = detalle.get(clave)
        return str(valor).strip() if isinstance(valor, str | int) else ""

    if fuente.origen == "base_datos":
        tabla = _texto("tabla") or fuente.nombre
        base = _texto("base_datos")
        tipo = _texto("tipo_nombre")
        donde = f"la tabla «{tabla}»"
        if base:
            donde += f" de la base de datos «{base}»"
        if tipo:
            donde += f" ({tipo})"
        return donde
    if fuente.origen in ("api", "url"):
        direccion = _limpiar_direccion(_texto("direccion"))
        if direccion:
            return f"la dirección {direccion}"
        return "una API" if fuente.origen == "api" else "una dirección web"
    if fuente.origen == "sheets":
        titulo = _texto("titulo") or fuente.nombre
        pestana = _texto("pestana")
        donde = f"la hoja «{titulo}» de Sheets"
        if pestana:
            donde += f", pestaña «{pestana}»"
        return donde
    if fuente.origen == "foto":
        salida = _texto("salida_nombre")
        fecha = _texto("fecha_foto")
        try:
            fecha = datetime.fromisoformat(fecha).strftime("%d/%m/%Y")
        except ValueError:
            fecha = ""
        donde = "una foto fija"
        if salida:
            donde += f" de la salida «{salida}»"
        if fecha:
            donde += f" con fecha {fecha}"
        return donde
    hueco = _texto("hueco")
    if hueco:
        return f"el hueco «{hueco}» de la plantilla, aún por cargar"
    return f"el archivo «{fuente.nombre}»"
