"""Base del modo servidor: cuentas, contraseñas y copias probadas.

Constantes y piezas compartidas por el gestor: qué entra en una
copia y qué se preserva al restaurar, la huella de contraseña con
scrypt, la confirmación de seguridad de sesión y la prueba de una
copia sin tocar lo vivo. El gestor arranca aquí: crea su esquema
y lleva el registro de hechos de cuenta y administración.
"""

import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import threading
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from etlmaster.datos.registro import (
    LIMITE_LECTURA_REGISTRO,
    MAX_LIMITE_LECTURA_REGISTRO,
    TIPOS_HECHO_VISIBLES_ADMINISTRACION_AJENA,
    ActorRegistro,
    corte_retencion_registro,
    declaracion_retencion_registro,
    detalle_registro_de_json,
    limpiar_detalle_registro,
    limpiar_texto_registro,
    payload_hecho_registro,
)
from etlmaster.servidor import copias as copias_mod

# scrypt: coste pensado para un servidor modesto (50-100 ms por
# comprobación) sin dejar la contraseña barata de adivinar fuera de
# línea. Los parámetros viajan en la propia huella para poder subirlos.
_SCRYPT_N = 2**14
_SCRYPT_R = 8
_SCRYPT_P = 1
_PATRON_CORREO = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,255}\.[^@\s]{2,}$")
MENSAJE_ACCESO = "Correo o contraseña incorrectos. Revisa los datos e inténtalo de nuevo."
# Lo que nunca viaja en la copia de una cuenta: el token de Google es
# una credencial (se vuelve a conectar), el R portable y los paquetes
# se reinstalan, y los temporales son de una ejecución concreta.
# «copias» es la carpeta de copias automáticas y su estado:
# nunca viaja dentro de una copia ni se borra al restaurar.
_EXCLUIDOS_COPIA = (
    "google_token.json", "llaves_cifradas.json", "r", "r-paquetes",
    "tmp-r", "parquet", "copias")
# Carpetas de primer nivel que restaurar conserva tal cual están en la
# cuenta (no viajan en la copia, pero tampoco se borran al restaurar).
_PRESERVADOS_RESTAURAR = ("r", "r-paquetes", "tmp-r", "parquet", "copias")
_EXTENSIONES_INSTALADOR = (".exe", ".msi", ".dmg", ".pkg", ".deb", ".rpm", ".appimage")


def _es_instalador(nombre: str) -> bool:
    """True si un nombre de archivo parece un instalador descargado."""
    bajo = nombre.lower()
    return bajo.endswith(_EXTENSIONES_INSTALADOR) or (
        bajo.startswith(("instalador", "installer", "setup")) and "." in bajo
    )


def _excluido_de_copia(relativa: Path) -> bool:
    """True si una ruta de ``datos/`` no debe viajar ni restaurarse.

    El token de Google y los instaladores se excluyen a cualquier
    nivel (un token anidado en una subcarpeta sigue siendo una
    credencial); las carpetas reservadas de R/Parquet/temporales se
    excluyen en el primer nivel, que es donde la app las crea. Sin
    distinguir mayúsculas: en Windows y macOS «R», «Parquet» o
    «TMP-R» son la misma carpeta que la reservada, y al restaurar
    chocaban con la preservada (se anidaba dentro o la tapaba).
    """
    partes = relativa.parts
    if not partes:
        return True
    if partes[0].casefold() in {nombre.casefold() for nombre in _EXCLUIDOS_COPIA}:
        return True
    # El archivo de llaves y su cerrojo/temporales
    # («llaves_cifradas.json.lock», «….tmp») nunca viajan.
    if any(parte.casefold() == "google_token.json"
           or parte.casefold().startswith("llaves_cifradas.json")
           for parte in partes):
        return True
    return _es_instalador(partes[-1])


def _archivos_datos_admitidos(nombres: list[str]) -> int:
    """Archivos ``datos/`` que de verdad viajarían al restaurar.

    Es la cuenta que el manifiesto declara en
    ``contenido.archivos_datos`` al construir el ZIP; probar y
    restaurar la contrastan igual.
    """
    return sum(
        1 for nombre in nombres
        if nombre.startswith("datos/") and not nombre.endswith("/")
        and not _excluido_de_copia(
            Path(*nombre.removeprefix("datos/").split("/"))))


# Nombres que Windows reserva en cualquier carpeta (con o sin
# extensión): restaurar «datos/CON.txt» allí falla o apunta al
# dispositivo, no a un archivo.
_RESERVADOS_WINDOWS = frozenset(
    {"con", "prn", "aux", "nul", "conin$", "conout$"}
    | {f"com{numero}" for numero in range(1, 10)}
    | {f"lpt{numero}" for numero in range(1, 10)}
)


def _componente_no_restaurable(parte: str) -> bool:
    """True si un componente de ruta no se puede restaurar tal cual.

    Reservado de Windows (CON, NUL, COM1…), caracteres que Windows
    no admite en nombres (<>:"|?* y controles) o punto/espacio al
    final, que Windows recorta en silencio y haría chocar dos
    archivos distintos en uno.
    """
    if parte != parte.rstrip(". "):
        return True
    if any(caracter in '<>:"|?*' or ord(caracter) < 0x20 for caracter in parte):
        return True
    return parte.split(".", 1)[0].casefold() in _RESERVADOS_WINDOWS


def _version_tupla(texto: object) -> tuple[int, ...] | None:
    """Versión «x.y.z» como tupla comparable, o None si no lo es."""
    if not isinstance(texto, str) or not re.fullmatch(r"\d+(?:\.\d+){1,3}", texto.strip()):
        return None
    return tuple(int(parte) for parte in texto.strip().split("."))


class ErrorServidor(ValueError):
    """Error en llano del modo servidor con su código HTTP."""

    def __init__(self, mensaje: str, codigo: int = 400) -> None:
        super().__init__(mensaje)
        self.codigo = codigo


ROLES = ("usuario", "admin")


@dataclass(frozen=True)
class Cuenta:
    """Cuenta local del modo servidor (sin la contraseña)."""

    id: str
    correo: str
    rol: str = "usuario"
    activa: bool = True
    cuota_mb: int = 0

    @property
    def es_admin(self) -> bool:
        return self.rol == "admin"


def _huella_contrasena(contrasena: str) -> str:
    """Huella scrypt salada de una contraseña, con sus parámetros."""
    sal = secrets.token_bytes(16)
    derivada = hashlib.scrypt(
        contrasena.encode("utf-8"),
        salt=sal,
        n=_SCRYPT_N,
        r=_SCRYPT_R,
        p=_SCRYPT_P,
        dklen=32,
    )
    return "scrypt${}${}${}${}${}".format(
        _SCRYPT_N,
        _SCRYPT_R,
        _SCRYPT_P,
        base64.b64encode(sal).decode("ascii"),
        base64.b64encode(derivada).decode("ascii"),
    )


def _contrasena_valida(contrasena: str, huella: str) -> bool:
    """Comprueba una contraseña contra su huella scrypt en tiempo fijo."""
    try:
        algoritmo, n, r, p, sal_b64, esperada_b64 = huella.split("$")
        if algoritmo != "scrypt":
            return False
        n_i, r_i, p_i = int(n), int(r), int(p)
        # Parámetros acotados: una huella manipulada no debe poder
        # pedir una derivación desbocada.
        if not (2**10 <= n_i <= 2**20 and 1 <= r_i <= 32 and 1 <= p_i <= 16):
            return False
        sal = base64.b64decode(sal_b64, validate=True)
        esperada = base64.b64decode(esperada_b64, validate=True)
        derivada = hashlib.scrypt(
            contrasena.encode("utf-8"), salt=sal, n=n_i, r=r_i, p=p_i, dklen=len(esperada)
        )
    except (ValueError, MemoryError):
        return False
    return hmac.compare_digest(derivada, esperada)


# Huella de relleno: comprobar una cuenta que no existe cuesta lo
# mismo que una que sí, para no filtrar existencia por el tiempo.
_HUELLA_RELLENO = _huella_contrasena(secrets.token_urlsafe(24))


def token_csrf(token_sesion: str) -> str:
    """Token CSRF derivado de la sesión (la cookie es HttpOnly).

    La interfaz lo recibe en ``/api/servidor/estado`` y lo devuelve en
    la cabecera ``X-CSRF-Token`` de cada mutación; otra página no puede
    leerlo ni adivinarlo sin conocer el token de sesión.
    """
    return hashlib.sha256(f"etlmaster-csrf:{token_sesion}".encode()).hexdigest()


def probar_copia_contenido(
    contenido: bytes, *, max_bytes: int,
    correo_esperado: str | None, cuenta_id: str | None = None,
) -> dict:
    """Prueba una copia en temporal limpio, sin tocar lo vivo.

    La misma validación que restaurar (manifiesto, dueña, rutas,
    tamaño) y la base abierta de verdad con el repositorio en un
    temporal que se borra siempre; cuenta proyectos y paneles
    declarados. Si la copia está dañada, error en llano y lo vivo
    intacto. Camino mínimo del productor: la fecha de
    última prueba para la tarjeta la guarda.
    """
    import tempfile

    from .servidor import GestorServidor

    archivo, nombres, manifiesto, cuenta_recreada = (
        GestorServidor._abrir_copia_validada(
            contenido, max_bytes=max_bytes,
            correo_esperado=correo_esperado, cuenta_id=cuenta_id))
    with tempfile.TemporaryDirectory(
            prefix="etlmaster-probar-copia-") as temporal:
        ruta = Path(temporal) / "etlmaster.db"
        ruta.write_bytes(archivo.read("etlmaster.db"))
        GestorServidor._validar_base_copia(ruta)
        # Cuentas declaradas: la misma pieza que al
        # restaurar; una copia que declara 99 proyectos y abre
        # con 1 está dañada, se pruebe o se restaure.
        motivo = copias_mod.verificar_contenido_declarado(
            manifiesto, ruta, _archivos_datos_admitidos(nombres))
        if motivo:
            raise ErrorServidor(motivo, 422)
        conexion = sqlite3.connect(f"file:{ruta}?mode=ro", uri=True)
        try:
            proyectos = conexion.execute(
                "SELECT COUNT(*) FROM proyectos").fetchone()[0]
            tablas = {
                fila[0] for fila in conexion.execute(
                    "SELECT name FROM sqlite_master "
                    "WHERE type = 'table'")}
            paneles = (
                conexion.execute(
                    "SELECT COUNT(*) FROM dashboard_paneles"
                ).fetchone()[0]
                if "dashboard_paneles" in tablas else 0)
        finally:
            conexion.close()
    datos = _archivos_datos_admitidos(nombres)
    return {
        "probada": True,
        "proyectos": int(proyectos),
        "paneles": int(paneles),
        "archivos_datos": datos,
        "creada_en": manifiesto.get("creada_en") or "",
        "contenido": manifiesto.get("contenido") or {},
        "reconectar": copias_mod.DECLARACION_RECONECTAR,
        "cuenta_recreada": cuenta_recreada,
        "mensaje": "La copia se puede restaurar.",
    }


class _suprimir_oserror:
    """Contexto que traga OSError (permisos best-effort en Windows)."""

    def __enter__(self) -> None:
        return None

    def __exit__(self, *args: object) -> bool:
        return True


class _GestorBase:
    """Arranque del gestor, esquema de cuentas y su registro."""

    def __init__(
        self,
        raiz: str | Path,
        *,
        registro_abierto: bool | None = None,
        sesion_horas: int = 24,
        sesion_inactividad_minutos: float = 30,
        iniciar_programadores: bool = True,
        max_intentos: int = 10,
        ventana_intentos_segundos: int = 15 * 60,
        max_servicios_cache: int = 64,
        max_sesiones_por_cuenta: int = 10,
        max_pasadas_simultaneas: int = 2,
        intervalo_vigilancia_segundos: float = 1.0,
    ) -> None:
        self.raiz = Path(raiz).expanduser()
        self.registro_abierto = registro_abierto
        self.sesion_horas = sesion_horas
        if not (sesion_inactividad_minutos and sesion_inactividad_minutos > 0):
            raise ValueError(
                "El cierre de sesión sin uso necesita un tiempo "
                "mayor que cero.")
        self.sesion_inactividad_minutos = float(sesion_inactividad_minutos)
        self.iniciar_programadores = iniciar_programadores
        self.max_intentos = max_intentos
        self.ventana_intentos_segundos = ventana_intentos_segundos
        # Cota de la caché de servicios: sin ella, cada cuenta que
        # entra deja su servicio (base abierta e hilo programador)
        # para siempre y un servidor con muchas cuentas crece sin fin.
        self.max_servicios_cache = max(1, max_servicios_cache)
        # Cota de sesiones por cuenta: sin ella, cada acceso dejaba
        # una sesión viva hasta su expiración y entrar en bucle
        # hacía crecer la tabla (y los tokens válidos) sin fin.
        self.max_sesiones_por_cuenta = max(1, max_sesiones_por_cuenta)
        # Turno global de pasadas. Muchas cuentas a la misma
        # hora no pican a la vez: como mucho este máximo corre y
        # las demás esperan en su hilo programador. Acotado a un
        # rango sano aunque la configuración diga otra cosa.
        if isinstance(max_pasadas_simultaneas, bool) or not isinstance(
                max_pasadas_simultaneas, int) or not (
                1 <= max_pasadas_simultaneas <= 16):
            raise ValueError(
                "El máximo de pasadas simultáneas del servidor "
                "tiene que ser un entero entre 1 y 16.")
        self.max_pasadas_simultaneas = max_pasadas_simultaneas
        self._semaforo_pasadas = threading.BoundedSemaphore(
            max_pasadas_simultaneas)
        self._cerrojo = threading.RLock()
        self._servicios: dict[str, Any] = {}
        # Copia/restauración/borrado por cuenta: las copias pueden ir
        # en paralelo entre sí, pero restaurar o borrar es exclusivo.
        # Sin esto, una copia hecha mientras se restauraba podía
        # mezclar la base nueva con los datos viejos (o al revés), y
        # borrar a mitad dejaba una cuenta zombi recreada por la copia.
        self._cerrojo_cuentas = threading.Lock()
        self._copias_activas: dict[str, int] = {}
        self._cuentas_en_exclusiva: set[str] = set()
        self._cuentas_en_uso: dict[str, int] = {}
        self._cuentas_desactivando: set[str] = set()
        # Vigilancia de programadores: el hilo
        # solo nace en ``iniciar_todos_los_programadores`` (proceso
        # servidor), nunca en la CLI local. ``_cuentas_arrancando``
        # reclama la cuenta mientras la vigilancia crea su servicio
        # para que restaurar/borrar/desactivar/copiar esperen a que
        # termine en vez de pisarse con el arranque.
        if not (intervalo_vigilancia_segundos
                and intervalo_vigilancia_segundos > 0):
            raise ValueError(
                "La vigilancia de programadores necesita un "
                "intervalo mayor que cero.")
        self.intervalo_vigilancia_segundos = float(
            intervalo_vigilancia_segundos)
        self._cuentas_arrancando: set[str] = set()
        self._hilo_vigilancia: threading.Thread | None = None
        self._detener_vigilancia = threading.Event()
        # Fallo de registro declarado sin perder lo ya hecho
        # Se enseña al listar el registro.
        self._fallo_registro_declaracion: str | None = None
        self.raiz.mkdir(parents=True, exist_ok=True)
        self._proteger(self.raiz)
        self._crear_esquema()

    # -- Infraestructura ---------------------------------------------------

    @staticmethod
    def _proteger(ruta: Path) -> None:
        """Permisos solo para el dueño donde el sistema los respeta."""
        if os.name != "nt":
            with _suprimir_oserror():
                ruta.chmod(0o700 if ruta.is_dir() else 0o600)

    def _conectar(self) -> sqlite3.Connection:
        conexion = sqlite3.connect(self.raiz / "cuentas.db", timeout=30)
        conexion.row_factory = sqlite3.Row
        conexion.execute("PRAGMA journal_mode=WAL")
        conexion.execute("PRAGMA foreign_keys=ON")
        return conexion

    def _crear_esquema(self) -> None:
        with self._cerrojo, self._conectar() as conexion:
            conexion.executescript(
                """
                CREATE TABLE IF NOT EXISTS cuentas (
                    id TEXT PRIMARY KEY,
                    correo TEXT NOT NULL UNIQUE,
                    huella TEXT NOT NULL,
                    creado_en TEXT NOT NULL,
                    activa INTEGER NOT NULL DEFAULT 1,
                    rol TEXT NOT NULL DEFAULT 'usuario',
                    cuota_mb INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS sesiones (
                    huella_token TEXT PRIMARY KEY,
                    cuenta_id TEXT NOT NULL REFERENCES cuentas(id),
                    creada_en TEXT NOT NULL,
                    expira_en TEXT NOT NULL,
                    ultima_actividad_en TEXT
                );
                CREATE TABLE IF NOT EXISTS intentos (
                    clave TEXT NOT NULL,
                    instante REAL NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_intentos_clave
                    ON intentos(clave, instante);
                CREATE TABLE IF NOT EXISTS registro (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fecha TEXT NOT NULL,
                    actor_tipo TEXT NOT NULL,
                    actor_cuenta_id TEXT,
                    actor_correo TEXT,
                    actor_rol TEXT,
                    tipo TEXT NOT NULL,
                    texto TEXT NOT NULL,
                    objetivo_cuenta_id TEXT,
                    objetivo_correo TEXT,
                    resultado TEXT NOT NULL DEFAULT 'hecho',
                    detalle_json TEXT NOT NULL DEFAULT '{}'
                );
                CREATE INDEX IF NOT EXISTS idx_registro_actor
                    ON registro(actor_cuenta_id);
                CREATE INDEX IF NOT EXISTS idx_registro_objetivo
                    ON registro(objetivo_cuenta_id);
                """
            )
            # Cuentas creadas antes de existir «activa».
            columnas = {fila[1] for fila in conexion.execute("PRAGMA table_info(cuentas)")}
            if "activa" not in columnas:
                conexion.execute("ALTER TABLE cuentas ADD COLUMN activa INTEGER NOT NULL DEFAULT 1")
            rol_nuevo = "rol" not in columnas
            if rol_nuevo:
                conexion.execute(
                    "ALTER TABLE cuentas ADD COLUMN rol TEXT NOT NULL DEFAULT 'usuario'"
                )
            columnas_sesiones = {
                fila[1] for fila in conexion.execute(
                    "PRAGMA table_info(sesiones)")}
            if "ultima_actividad_en" not in columnas_sesiones:
                conexion.execute(
                    "ALTER TABLE sesiones ADD COLUMN "
                    "ultima_actividad_en TEXT")
                # Sesiones vivas al actualizar: su plazo sin uso
                # empieza ahora, no se echa a nadie en silencio por
                # estrenar el cierre; la expiración absoluta manda
                # igual que antes.
                conexion.execute(
                    "UPDATE sesiones SET ultima_actividad_en = ? "
                    "WHERE ultima_actividad_en IS NULL",
                    (datetime.now(UTC).isoformat(),))
            if "cuota_mb" not in columnas:
                conexion.execute(
                    "ALTER TABLE cuentas ADD COLUMN cuota_mb INTEGER NOT NULL DEFAULT 0"
                )
            # Instalaciones anteriores a los roles: la cuenta activa
            # más antigua pasa a administrar, o nadie podría entrar
            # al panel. En instalaciones nuevas lo es la primera que
            # se registra (ver registrar).
            # Solo en la migración que crea la columna: promover en
            # cada arranque convertía en admin al usuario más antiguo
            # si el único admin se desactivaba.
            if rol_nuevo:
                conexion.execute(
                    "UPDATE cuentas SET rol = 'admin' WHERE id = ("
                    "SELECT id FROM cuentas WHERE activa = 1 "
                    "ORDER BY creado_en LIMIT 1)"
                )
        self._proteger(self.raiz / "cuentas.db")

    # -- Registro con «quién» ---------------------------
    # Hechos de cuenta y administración en la base del gestor:
    # entrar, salir, fallo de acceso, contraseña, copia,
    # restauración y administración, firmados por la cuenta de
    # la sesión o por «administración local» (CLI). Sin IP (solo
    # vive en el freno de intentos y se purga con él), sin
    # contraseñas ni huellas. Sin clave foránea a cuentas a
    # propósito: borrar una cuenta borra su registro salvo los
    # hechos de administración que la nombran. Los hechos
    # de proyecto viven en la base de cada cuenta y viajan en su
    # copia; estos no retroceden al restaurar una copia, porque
    # un acceso o una administración ya ocurridos no se borran
    # restaurando datos.

    def _insertar_hecho_registro(
        self, conexion, tipo: str, texto: str,
        actor: ActorRegistro, *, objetivo: Cuenta | None = None,
        objetivo_correo: str | None = None,
        resultado: str = "hecho", detalle: dict | None = None,
        fecha: datetime | None = None,
    ) -> None:
        """Inserta un hecho en la conexión dada (puede ser atómico)."""
        momento = fecha or datetime.now(UTC)
        if momento.tzinfo is None:
            momento = momento.replace(tzinfo=UTC)
        conexion.execute(
            "INSERT INTO registro (fecha, actor_tipo, "
            "actor_cuenta_id, actor_correo, actor_rol, tipo, "
            "texto, objetivo_cuenta_id, objetivo_correo, "
            "resultado, detalle_json) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                momento.astimezone(UTC).isoformat(),
                actor.tipo, actor.cuenta_id, actor.correo,
                actor.rol, tipo, limpiar_texto_registro(texto),
                objetivo.id if objetivo else None,
                limpiar_texto_registro(
                    objetivo.correo if objetivo
                    else objetivo_correo or "", 320) or None,
                resultado,
                json.dumps(
                    limpiar_detalle_registro(detalle),
                    ensure_ascii=False),
            ),
        )
        # Poda también al registrar: 12 meses, declarada al
        # listar. Las fechas guardadas son ISO UTC comparables.
        conexion.execute(
            "DELETE FROM registro WHERE fecha < ?",
            (corte_retencion_registro(
                datetime.now(UTC)).isoformat(),),
        )

    def _registrar_hecho(
        self, tipo: str, texto: str, actor: ActorRegistro,
        **kwargs: Any,
    ) -> None:
        """Apunta un hecho en su propia transacción."""
        with self._cerrojo, self._conectar() as conexion:
            self._insertar_hecho_registro(
                conexion, tipo, texto, actor, **kwargs)

    def _hecho_registro_seguro(
        self, tipo: str, texto: str, actor: ActorRegistro,
        **kwargs: Any,
    ) -> None:
        """Hecho sin tumbar lo ya hecho; el fallo se declara."""
        try:
            self._registrar_hecho(tipo, texto, actor, **kwargs)
        except Exception:
            self._fallo_registro_declaracion = (
                "Un hecho no se pudo guardar en el registro; lo "
                "ya hecho no se ha perdido por eso. Revisa el "
                "espacio en disco: el registro volverá a guardar "
                "cuando pueda.")

    @staticmethod
    def _hecho_registro_de_fila(fila) -> dict:
        """Fila del registro central a dict del payload común.

        Detalle que no es JSON objeto se marca corrupto:
        el payload lo enseña como aviso en su hueco, sin texto
        crudo, y el resto de la lista se lee entero.
        """
        detalle, detalle_corrupto = detalle_registro_de_json(
            fila["detalle_json"])
        try:
            fecha = datetime.fromisoformat(fila["fecha"])
            if fecha.tzinfo is None:
                fecha = fecha.replace(tzinfo=UTC)
            fecha = fecha.astimezone(UTC)
        except (ValueError, TypeError):
            fecha = None
        return {
            "id": f"cuenta-{fila['id']}",
            "fecha": fecha,
            "actor_tipo": fila["actor_tipo"],
            "actor_cuenta_id": fila["actor_cuenta_id"],
            "actor_correo": fila["actor_correo"],
            "actor_rol": fila["actor_rol"],
            "tipo": fila["tipo"],
            "texto": fila["texto"],
            "proyecto_id": None,
            "panel_id": None,
            "objetivo_correo": fila["objetivo_correo"],
            "resultado": fila["resultado"],
            "detalle": detalle,
            "detalle_corrupto": detalle_corrupto,
        }

    def _listar_registro_central(
        self, donde: str, parametros: tuple,
        limite: int, desplazamiento: int,
    ) -> dict:
        """Lista acotada del registro central, último primero."""
        if (not isinstance(limite, int) or isinstance(limite, bool)
                or not 1 <= limite <= 100_000):
            raise ErrorServidor(
                "El registro se lee de "
                f"1 a {MAX_LIMITE_LECTURA_REGISTRO} hechos por "
                "página cada "
                "vez: pide una cantidad en ese rango.", 422)
        if (not isinstance(desplazamiento, int)
                or isinstance(desplazamiento, bool)
                or desplazamiento < 0):
            raise ErrorServidor(
                "El desplazamiento del registro no puede ser "
                "negativo.", 422)
        purgados = 0
        with self._cerrojo, self._conectar() as conexion:
            cursor = conexion.execute(
                "DELETE FROM registro WHERE fecha < ?",
                (corte_retencion_registro(
                    datetime.now(UTC)).isoformat(),))
            purgados = int(cursor.rowcount or 0)
            total = conexion.execute(
                f"SELECT COUNT(*) FROM registro WHERE {donde}",
                parametros).fetchone()[0]
            filas = conexion.execute(
                f"SELECT * FROM registro WHERE {donde} "
                "ORDER BY id DESC LIMIT ? OFFSET ?",
                (*parametros, limite, desplazamiento)).fetchall()
            antigua = conexion.execute(
                f"SELECT MIN(fecha) FROM registro WHERE {donde}",
                parametros).fetchone()[0]
        desde = None
        if antigua:
            try:
                desde = datetime.fromisoformat(antigua)
            except ValueError:
                desde = None
        hechos = [
            payload_hecho_registro(
                self._hecho_registro_de_fila(fila))
            for fila in filas]
        return {
            "hechos": hechos,
            "total": int(total),
            "ensenados": len(hechos),
            "limite": limite,
            "desplazamiento": desplazamiento,
            "hay_mas": desplazamiento + len(hechos) < int(total),
            "desde": desde.isoformat() if desde else None,
            "retencion_meses": 12,
            "purgados": purgados,
            "declaracion": declaracion_retencion_registro(
                desde, purgados),
            "fallo_registro": self._fallo_registro_declaracion,
        }

    def listar_registro_admin(
        self, actor: Cuenta,
        limite: int = LIMITE_LECTURA_REGISTRO,
        desplazamiento: int = 0,
    ) -> dict:
        """Lo suyo y, de las demás, accesos y administración.

         A: administración no sigue cuándo otra cuenta
        hace copias, las prueba, restaura o cambia su contraseña;
        eso queda solo en el registro de su dueña. El filtro va
        en el WHERE para que total, desde y paginación también
        sean los de lo visible, no los del registro entero.
        """
        self._exigir_admin(actor)
        tipos = sorted(TIPOS_HECHO_VISIBLES_ADMINISTRACION_AJENA)
        marcas = ", ".join("?" for _ in tipos)
        return self._listar_registro_central(
            f"actor_cuenta_id = ? OR tipo IN ({marcas})",
            (actor.id, *tipos), limite, desplazamiento)

    def listar_registro_cuenta(
        self, cuenta: Cuenta,
        limite: int = LIMITE_LECTURA_REGISTRO,
        desplazamiento: int = 0,
    ) -> dict:
        """Hechos propios de cuenta: los suyos y los que la nombran.

        Los fallos de acceso no van aquí: quedan en el registro
        de administración. Hechos de otras cuentas, nunca.
        """
        return self._listar_registro_central(
            "(actor_cuenta_id = ? OR objetivo_cuenta_id = ?) "
            "AND tipo != 'acceso_fallo'",
            (cuenta.id, cuenta.id), limite, desplazamiento)
