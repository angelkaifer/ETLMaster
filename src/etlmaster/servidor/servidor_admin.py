"""Administración, cuota e intentos del modo servidor.

Quién administra y con qué reverificación, listar y crear
cuentas, roles, cuota de espacio, borrar cuentas y el freno de
intentos de acceso.
"""

import contextlib
import hashlib
import shutil
import sqlite3
import time
import uuid
from datetime import UTC, datetime

from etlmaster.datos.registro import (
    ACTOR_ADMINISTRACION_LOCAL_OBJ,
    TIPOS_HECHO_ADMINISTRACION_CUENTA,
    actor_cuenta,
)

from .servidor_base import ROLES, Cuenta, ErrorServidor, _huella_contrasena


class _GestorAdmin:
    """Administración de cuentas, cuota e intentos de acceso."""

    # -- Administración (roles) ----------------------------------------------

    def _exigir_admin(self, actor: Cuenta) -> None:
        """Solo una cuenta admin activa administra; el resto, 403 llano."""
        actual = self.cuenta_por_correo(actor.correo) if actor else None
        if actual is None or not actual.es_admin or not actual.activa:
            raise ErrorServidor("Esta parte es solo para quien administra el servidor.", 403)

    def _reverificar_admin_en(self, conexion, actor: Cuenta) -> None:
        """Reverifica al actor dentro de la transacción que aplica.

        TOCTOU: otro admin puede degradar/desactivar al actor entre
        la comprobación inicial y aplicar el cambio; sin reverificar
        dentro del cerrojo, un ex-admin seguía administrando.
        """
        fila = conexion.execute(
            "SELECT rol, activa FROM cuentas WHERE id = ?", (actor.id,)
        ).fetchone()
        if fila is None or fila["rol"] != "admin" or not fila["activa"]:
            raise ErrorServidor("Esta parte es solo para quien administra el servidor.", 403)

    def _uso_bytes(self, cuenta_id: str) -> int:
        carpeta = self.carpeta_cuenta(cuenta_id)
        total = 0
        # Un enlace duro propio tiene dos
        # nombres y un solo inode; contar por nombre duplicaba su
        # tamaño y la cuota bloqueaba antes de lo que la cuenta
        # ocupa de verdad. Se cuenta cada inode una vez.
        vistos: set[tuple[int, int]] = set()
        if carpeta.is_dir() and not carpeta.is_symlink():
            for ruta in carpeta.rglob("*"):
                if ruta.is_file() and not ruta.is_symlink():
                    with contextlib.suppress(OSError):
                        info = ruta.stat()
                        clave = (info.st_dev, info.st_ino)
                        if clave not in vistos:
                            vistos.add(clave)
                            total += info.st_size
        return total

    def listar_cuentas_admin(self, actor: Cuenta) -> list[dict]:
        """Cuentas con rol, estado, cuota y uso, solo para admin."""
        self._exigir_admin(actor)
        return self._listar_cuentas(actor.correo)

    def listar_cuentas_local(self) -> list[dict]:
        """Cuentas para la CLI local (rescate: también sin admin activo)."""
        return self._listar_cuentas("")

    def _listar_cuentas(self, correo_actor: str) -> list[dict]:
        with self._conectar() as conexion:
            filas = conexion.execute(
                "SELECT id, correo, rol, activa, cuota_mb, creado_en "
                "FROM cuentas ORDER BY creado_en"
            ).fetchall()
        return [
            {
                "correo": fila["correo"],
                "rol": fila["rol"],
                "activa": bool(fila["activa"]),
                "cuota_mb": fila["cuota_mb"],
                "creado_en": fila["creado_en"],
                "uso_mb": round(self._uso_bytes(fila["id"]) / (1024 * 1024), 2),
                "es_tu_cuenta": fila["correo"] == correo_actor,
            }
            for fila in filas
        ]

    def crear_cuenta_admin(
        self, actor: Cuenta, correo: str, contrasena: str, rol: str = "usuario"
    ) -> Cuenta:
        """Crea una cuenta desde el panel, aunque el registro esté cerrado."""
        self._exigir_admin(actor)
        if rol not in ROLES:
            raise ErrorServidor("El rol debe ser «usuario» o «admin».", 422)
        correo = self._normalizar_correo(correo)
        self._validar_contrasena(contrasena)
        cuenta = Cuenta(id=uuid.uuid4().hex, correo=correo, rol=rol)
        with self._cerrojo:
            try:
                with self._conectar() as conexion:
                    self._reverificar_admin_en(conexion, actor)
                    conexion.execute(
                        "INSERT INTO cuentas (id, correo, huella, creado_en, rol) "
                        "VALUES (?, ?, ?, ?, ?)",
                        (
                            cuenta.id,
                            correo,
                            _huella_contrasena(contrasena),
                            datetime.now(UTC).isoformat(),
                            rol,
                        ),
                    )
                    self._insertar_hecho_registro(
                        conexion, "administracion_cuenta",
                        f"Cuenta creada por administración: "
                        f"«{correo}» con rol «{rol}».",
                        actor_cuenta(
                            actor.id, actor.correo, actor.rol),
                        objetivo=cuenta, detalle={"rol": rol})
            except sqlite3.IntegrityError:
                raise ErrorServidor(
                    "Ya hay una cuenta con ese correo en este servidor.", 409
                ) from None
            carpeta = self.carpeta_cuenta(cuenta.id)
            (carpeta / "datos").mkdir(parents=True, exist_ok=True)
            self._proteger(carpeta)
            self._proteger(carpeta / "datos")
        self.servicio_de(cuenta)
        return cuenta

    def _admins_activos(self, conexion) -> int:
        return conexion.execute(
            "SELECT COUNT(*) FROM cuentas WHERE rol = 'admin' AND activa = 1"
        ).fetchone()[0]

    def fijar_rol_admin(self, actor: Cuenta, correo: str, rol: str) -> None:
        """Cambia el rol protegiendo al último admin activo."""
        self._exigir_admin(actor)
        if rol not in ROLES:
            raise ErrorServidor("El rol debe ser «usuario» o «admin».", 422)
        objetivo = self.cuenta_por_correo(correo)
        if objetivo is None:
            raise ErrorServidor("No hay ninguna cuenta con ese correo.", 404)
        with self._cerrojo, self._conectar() as conexion:
            self._reverificar_admin_en(conexion, actor)
            fila = conexion.execute(
                "SELECT rol, activa FROM cuentas WHERE id = ?", (objetivo.id,)
            ).fetchone()
            if fila is None:
                raise ErrorServidor("No hay ninguna cuenta con ese correo.", 404)
            if (
                fila["rol"] == "admin"
                and fila["activa"]
                and rol != "admin"
                and self._admins_activos(conexion) <= 1
            ):
                raise ErrorServidor(
                    "Es la única cuenta administradora activa: nombra otra "
                    "antes de quitarle el rol.",
                    409,
                )
            conexion.execute("UPDATE cuentas SET rol = ? WHERE id = ?", (rol, objetivo.id))
            self._insertar_hecho_registro(
                conexion, "administracion_cuenta",
                f"Rol cambiado a «{rol}»: «{objetivo.correo}».",
                actor_cuenta(actor.id, actor.correo, actor.rol),
                objetivo=objetivo, detalle={"rol": rol})

    def fijar_activa_admin(self, actor: Cuenta, correo: str, activa: bool) -> None:
        """Desactiva/reactiva desde el panel, sin dejar el servidor sin admin."""
        self._exigir_admin(actor)
        objetivo = self.cuenta_por_correo(correo)
        if objetivo is None:
            raise ErrorServidor("No hay ninguna cuenta con ese correo.", 404)
        if not activa and objetivo.correo == actor.correo:
            raise ErrorServidor("No puedes desactivar tu propia cuenta.", 409)
        with self._cerrojo, self._conectar() as conexion:
            self._reverificar_admin_en(conexion, actor)
            fila = conexion.execute(
                "SELECT rol, activa FROM cuentas WHERE id = ?", (objetivo.id,)
            ).fetchone()
            if fila is None:
                raise ErrorServidor("No hay ninguna cuenta con ese correo.", 404)
            if (
                not activa
                and fila["rol"] == "admin"
                and fila["activa"]
                and self._admins_activos(conexion) <= 1
            ):
                raise ErrorServidor(
                    "Es la única cuenta administradora activa y no se puede desactivar.", 409
                )
        self.fijar_cuenta_activa(
            objetivo, activa,
            actor_cuenta(actor.id, actor.correo, actor.rol))

    def fijar_cuota_admin(self, actor: Cuenta, correo: str, cuota_mb: int) -> None:
        """Cuota de espacio en MB (0 = sin límite) para subidas/restaurar."""
        self._exigir_admin(actor)
        if (
            not isinstance(cuota_mb, int)
            or isinstance(cuota_mb, bool)
            or not 0 <= cuota_mb <= 1_000_000
        ):
            raise ErrorServidor("La cuota debe ser un número de MB entre 0 y 1000000.", 422)
        objetivo = self.cuenta_por_correo(correo)
        if objetivo is None:
            raise ErrorServidor("No hay ninguna cuenta con ese correo.", 404)
        with self._cerrojo, self._conectar() as conexion:
            self._reverificar_admin_en(conexion, actor)
            conexion.execute(
                "UPDATE cuentas SET cuota_mb = ? WHERE id = ?", (cuota_mb, objetivo.id)
            )
            self._insertar_hecho_registro(
                conexion, "administracion_cuenta",
                "Cuota cambiada a "
                + (f"{cuota_mb} MB" if cuota_mb else "sin límite")
                + f": «{objetivo.correo}».",
                actor_cuenta(actor.id, actor.correo, actor.rol),
                objetivo=objetivo, detalle={"cuota_mb": cuota_mb})

    def borrar_cuenta_admin(self, actor: Cuenta, correo: str) -> None:
        """Borra una cuenta y su carpeta; nunca la propia ni el último admin."""
        self._exigir_admin(actor)
        objetivo = self.cuenta_por_correo(correo)
        if objetivo is None:
            raise ErrorServidor("No hay ninguna cuenta con ese correo.", 404)
        if objetivo.correo == actor.correo:
            raise ErrorServidor("No puedes borrar tu propia cuenta.", 409)
        # Exclusiva frente a copia/restauración de esa cuenta: borrar
        # a mitad de una copia dejaba la carpeta recreada zombi.
        with self._cuenta_en_exclusiva(objetivo, "borrar"):
            objetivo = self.cuenta_por_correo(correo)
            if objetivo is None:
                raise ErrorServidor("No hay ninguna cuenta con ese correo.", 404)
            with self._cerrojo:
                with self._conectar() as conexion:
                    self._reverificar_admin_en(conexion, actor)
                    if (
                        objetivo.es_admin
                        and objetivo.activa
                        and self._admins_activos(conexion) <= 1
                    ):
                        raise ErrorServidor(
                            "Es la única cuenta administradora activa y no se puede borrar.",
                            409,
                        )
                    conexion.execute("DELETE FROM sesiones WHERE cuenta_id = ?", (objetivo.id,))
                    # Borrar la cuenta borra su registro
                    # salvo los hechos de administración que la
                    # nombran (administracion_cuenta y también
                    # contrasena_restablecida), firmados por
                    # quien administró y sin más datos que el
                    # correo que ya constaba. La lista de tipos es
                    # el conjunto cerrado de registro.py: un tipo
                    # de administración nuevo se declara allí.
                    tipos_admin = sorted(
                        TIPOS_HECHO_ADMINISTRACION_CUENTA)
                    conexion.execute(
                        "DELETE FROM registro WHERE "
                        "(actor_cuenta_id = ? OR "
                        "objetivo_cuenta_id = ?) AND "
                        "tipo NOT IN ("
                        + ", ".join("?" * len(tipos_admin)) + ")",
                        (objetivo.id, objetivo.id, *tipos_admin))
                    conexion.execute("DELETE FROM cuentas WHERE id = ?", (objetivo.id,))
                    self._insertar_hecho_registro(
                        conexion, "administracion_cuenta",
                        f"Cuenta borrada: «{objetivo.correo}». Su "
                        "registro se ha borrado con ella; quedan "
                        "los hechos de administración que la "
                        "nombran.",
                        actor_cuenta(
                            actor.id, actor.correo, actor.rol),
                        objetivo=objetivo)
                self._descartar_servicio(objetivo.id)
                carpeta = self.carpeta_cuenta(objetivo.id)
                if carpeta.is_dir() and not carpeta.is_symlink():
                    shutil.rmtree(carpeta)

    def accion_admin(
        self,
        actor: Cuenta,
        correo: str,
        rol: str = "",
        activa: bool | None = None,
        cuota_mb: int | None = None,
    ) -> dict:
        """Acción combinada del panel, validada entera antes de tocar nada.

        Rol, activa y cuota se comprueban todos primero y se aplican
        en una sola transacción: si una parte no vale (p. ej.
        desactivarse a uno mismo), ninguna se aplica a medias.
        «borrar» es excluyente: combinado con otra cosa se rechaza.
        """
        self._exigir_admin(actor)
        if not rol and activa is None and cuota_mb is None:
            raise ErrorServidor("Elige qué quieres cambiar de esa cuenta.", 422)
        if rol == "borrar":
            if activa is not None or cuota_mb is not None:
                raise ErrorServidor(
                    "Borrar una cuenta no se combina con cambiar su rol, "
                    "estado o cuota: hazlo en dos pasos o deja solo borrar.",
                    422,
                )
            self.borrar_cuenta_admin(actor, correo)
            return {"borrada": True, "correo": correo}
        if rol and rol not in ROLES:
            raise ErrorServidor("El rol debe ser «usuario» o «admin».", 422)
        if cuota_mb is not None and (
            not isinstance(cuota_mb, int)
            or isinstance(cuota_mb, bool)
            or not 0 <= cuota_mb <= 1_000_000
        ):
            raise ErrorServidor("La cuota debe ser un número de MB entre 0 y 1000000.", 422)
        objetivo = self.cuenta_por_correo(correo)
        if objetivo is None:
            raise ErrorServidor("No hay ninguna cuenta con ese correo.", 404)
        if activa is False and objetivo.correo == actor.correo:
            raise ErrorServidor("No puedes desactivar tu propia cuenta.", 409)
        # Desactivar respeta en uso/copia igual que la CLI, y antes
        # de tocar rol/cuota: si es 409, nada se aplica a medias.
        if activa is False:
            self._reservar_desactivacion(objetivo.id)
        servicio_suspendido = None
        try:
            if activa is False:
                servicio_suspendido = self._suspender_para_desactivar(objetivo.id)
        except Exception:
            if activa is False:
                self._liberar_desactivacion(objetivo.id)
            raise
        # Estado resultante: el servidor nunca queda sin admin activo,
        # mirando rol y activa ya combinados (demotarse y desactivarse
        # a la vez cuenta como las dos cosas).
        try:
            with self._cerrojo, self._conectar() as conexion:
                self._reverificar_admin_en(conexion, actor)
                fila = conexion.execute(
                    "SELECT rol, activa, cuota_mb FROM cuentas WHERE id = ?",
                    (objetivo.id,),
                ).fetchone()
                if fila is None:
                    raise ErrorServidor("No hay ninguna cuenta con ese correo.", 404)
                rol_final = rol or fila["rol"]
                activa_final = bool(fila["activa"]) if activa is None else activa
                if (
                    fila["rol"] == "admin"
                    and fila["activa"]
                    and not (rol_final == "admin" and activa_final)
                    and self._admins_activos(conexion) <= 1
                ):
                    raise ErrorServidor(
                        "Es la única cuenta administradora activa: nombra otra "
                        "antes de quitarle el rol o desactivarla.",
                        409,
                    )
                conexion.execute(
                    "UPDATE cuentas SET rol = ?, activa = ?, cuota_mb = ? WHERE id = ?",
                    (
                        rol_final,
                        1 if activa_final else 0,
                        fila["cuota_mb"] if cuota_mb is None else cuota_mb,
                        objetivo.id,
                    ),
                )
                if activa is False:
                    conexion.execute("DELETE FROM sesiones WHERE cuenta_id = ?", (objetivo.id,))
                cambios = []
                if rol:
                    cambios.append(f"rol «{rol}»")
                if activa is not None:
                    cambios.append(
                        "reactivada" if activa else
                        "desactivada y sesiones cerradas")
                if cuota_mb is not None:
                    cambios.append(
                        f"cuota {cuota_mb} MB" if cuota_mb
                        else "cuota sin límite")
                self._insertar_hecho_registro(
                    conexion, "administracion_cuenta",
                    "Administración de cuenta ("
                    + ", ".join(cambios)
                    + f"): «{objetivo.correo}».",
                    actor_cuenta(actor.id, actor.correo, actor.rol),
                    objetivo=objetivo,
                    detalle={
                        "rol": rol or None,
                        "activa": activa,
                        "cuota_mb": cuota_mb,
                    })
        except Exception:
            self._desuspender(servicio_suspendido)
            raise
        finally:
            if activa is False:
                self._liberar_desactivacion(objetivo.id)
        if activa is False:
            self._descartar_servicio(objetivo.id)
        elif activa is True:
            # Misma puerta que fijar_cuenta_activa: reactivar desde
            # el panel arranca el programador sin esperar login.
            self._arrancar_programador_tras_reactivar(objetivo)
        return {"hecho": True, "correo": correo}

    def fijar_rol_local(self, correo: str, rol: str) -> None:
        """Rol desde la CLI local: vía de rescate, también sin admin.

        Quien tiene acceso al equipo del servidor ya manda sobre la
        carpeta de cuentas; la CLI debe poder nombrar un admin aunque
        no quede ninguno activo, o el panel queda inaccesible para
        siempre. Quitar el rol al último admin activo sigue prohibido.
        """
        if rol not in ROLES:
            raise ErrorServidor("El rol debe ser «usuario» o «admin».", 422)
        objetivo = self.cuenta_por_correo(correo)
        if objetivo is None:
            raise ErrorServidor("No hay ninguna cuenta con ese correo.", 404)
        with self._cerrojo, self._conectar() as conexion:
            if (
                objetivo.es_admin
                and objetivo.activa
                and rol != "admin"
                and self._admins_activos(conexion) <= 1
            ):
                raise ErrorServidor(
                    "Es la única cuenta administradora activa: nombra otra "
                    "antes de quitarle el rol.",
                    409,
                )
            conexion.execute("UPDATE cuentas SET rol = ? WHERE id = ?", (rol, objetivo.id))
            self._insertar_hecho_registro(
                conexion, "administracion_cuenta",
                f"Rol cambiado a «{rol}» desde la administración "
                f"local: «{objetivo.correo}».",
                ACTOR_ADMINISTRACION_LOCAL_OBJ,
                objetivo=objetivo, detalle={"rol": rol})

    def comprobar_cuota(
            self, cuenta: Cuenta, bytes_extra: int,
            contexto: str = "subida") -> None:
        """Rechaza en llano si algo supera la cuota de la cuenta.

        ``contexto`` dice qué no se ha hecho: «subida» como
        siempre, «pasada» antes de traer, «carga» antes de
        registrar lo traído y «destino» antes de dejar el archivo
        fechado. La cuota se relee de la base en cada comprobación:
        bajarla o subirla desde administración manda en la
        siguiente pasada sin reiniciar el servidor.
        """
        actual = self._cuenta_para_cuota(cuenta)
        if (
            actual.cuota_mb
            and self._uso_bytes(actual.id) + max(0, bytes_extra) > actual.cuota_mb * 1024 * 1024
        ):
            que_no = {
                "pasada": (
                    "La pasada programada no se ha ejecutado y no "
                    "se ha traído ni pisado nada"),
                "carga": (
                    "La pasada programada no ha registrado las "
                    "cargas traídas ni ha pisado las últimas "
                    "cifras"),
                "destino": (
                    "El archivo de la carpeta destino no se ha "
                    "dejado; las cifras nuevas sí quedan "
                    "guardadas"),
            }.get(contexto, "No se ha subido nada")
            raise ErrorServidor(
                f"Tu cuenta ha llegado a su cuota de {actual.cuota_mb} MB. "
                "Borra proyectos o pide a quien administra el servidor "
                f"que la amplíe. {que_no}.",
                413,
            )

    @contextlib.contextmanager
    def turno_pasada(self):
        """Turno global de pasada programada en el servidor."""
        with self._semaforo_pasadas:
            yield

    def _cuenta_para_cuota(self, cuenta: Cuenta) -> Cuenta:
        """Cuenta cuya cuota y uso mandan, releyendo la guardada.

        La cuenta de la sesión puede ser una recreada con el
        mismo correo: su cuota es la de su id, no la de otra
        (``cuota_superada`` heredaba la cuota
        de quien hoy tuviera el correo; la misma guarda para
        las dos comprobaciones de cuota).
        """
        actual = self.cuenta_por_correo(cuenta.correo) or cuenta
        if actual.id != cuenta.id:
            actual = cuenta
        return actual

    def cuota_superada(self, cuenta: Cuenta) -> bool:
        actual = self._cuenta_para_cuota(cuenta)
        return bool(actual.cuota_mb and self._uso_bytes(actual.id) > actual.cuota_mb * 1024 * 1024)

    @contextlib.contextmanager
    def cuenta_en_uso(self, cuenta: Cuenta):
        """Uso normal de la cuenta; incompatible con restaurar/borrar."""
        with self._cerrojo_cuentas:
            if cuenta.id in self._cuentas_en_exclusiva or cuenta.id in self._cuentas_desactivando:
                raise ErrorServidor(
                    "Se está restaurando, borrando o desactivando tu cuenta: "
                    "espera a que termine. No se ha tocado nada.",
                    409,
                )
            self._cuentas_en_uso[cuenta.id] = self._cuentas_en_uso.get(cuenta.id, 0) + 1
        try:
            yield
        finally:
            with self._cerrojo_cuentas:
                quedan = self._cuentas_en_uso.get(cuenta.id, 1) - 1
                if quedan:
                    self._cuentas_en_uso[cuenta.id] = quedan
                else:
                    self._cuentas_en_uso.pop(cuenta.id, None)

    # -- Límite de intentos ----------------------------------------------------

    def _reservar_intentos(self, limites: list[tuple[str, int, int]]) -> list[int]:
        """Reserva intentos de forma atómica y devuelve sus rowid.

        Comprobar el límite y contar el intento van en la misma
        transacción inmediata y bajo el cerrojo del gestor: una
        ráfaga en paralelo se cuenta entera antes de que ninguna
        petición llegue a scrypt, y a partir del máximo responde 429
        sin gastar derivación. Si la operación sale bien, quien
        llama libera la reserva con ``_liberar_reservas``; si falla,
        la reserva queda como intento fallido en la ventana.
        """
        ahora = time.time()
        with self._cerrojo:
            conexion = self._conectar()
            try:
                conexion.execute("BEGIN IMMEDIATE")
                conexion.execute("DELETE FROM intentos WHERE instante < ?", (ahora - 86400,))
                for clave, maximo, ventana in limites:
                    total = conexion.execute(
                        "SELECT COUNT(*) FROM intentos WHERE clave = ? AND instante >= ?",
                        (clave, ahora - ventana),
                    ).fetchone()[0]
                    if total >= maximo:
                        antiguo = conexion.execute(
                            "SELECT MIN(instante) FROM intentos "
                            "WHERE clave = ? AND instante >= ?",
                            (clave, ahora - ventana),
                        ).fetchone()[0]
                        conexion.rollback()
                        espera = max(
                            1, int((antiguo or ahora) + ventana - ahora) + 1)
                        if espera >= 120:
                            cuando = (
                                f"unos {round(espera / 60)} minutos")
                        elif espera >= 60:
                            cuando = "un minuto"
                        else:
                            cuando = f"{espera} segundos"
                        raise ErrorServidor(
                            "Demasiados intentos seguidos. Espera "
                            f"{cuando} e inténtalo de nuevo. No se "
                            "dice si la cuenta existe, por seguridad.",
                            429,
                        )
                reservas = []
                for clave, _maximo, _ventana in limites:
                    cursor = conexion.execute(
                        "INSERT INTO intentos (clave, instante) VALUES (?, ?)",
                        (clave, ahora),
                    )
                    reservas.append(int(cursor.lastrowid))
                conexion.commit()
                return reservas
            finally:
                conexion.close()

    def estado_intentos_cuenta(self, correo: str) -> dict:
        """Intentos fallidos recientes de la propia cuenta.

        Solo cuenta y fecha del último fallo en la ventana del
        freno, para la tarjeta Acceso de quien ya entró: sin
        direcciones de red, sin contraseñas probadas y sin decir
        nada de otras cuentas.
        """
        correo_limpio = self._limpiar_correo(correo)
        huella = hashlib.sha256(
            correo_limpio.encode()).hexdigest()[:16]
        clave = f"acceso-cuenta:{huella}"
        ahora = time.time()
        with self._conectar() as conexion:
            fila = conexion.execute(
                "SELECT COUNT(*), MAX(instante) FROM intentos "
                "WHERE clave = ? AND instante >= ?",
                (clave, ahora - self.ventana_intentos_segundos),
            ).fetchone()
        ultimo = fila[1] if fila else None
        return {
            "fallos_recientes": int(fila[0]) if fila else 0,
            "ultimo_fallo_en": (
                datetime.fromtimestamp(
                    ultimo, tz=UTC).isoformat()
                if ultimo else None),
            "ventana_minutos": max(
                1, round(self.ventana_intentos_segundos / 60)),
            "comprobado_en": datetime.now(UTC).isoformat(),
        }

    def _liberar_reservas(self, reservas: list[int]) -> None:
        """Borra las reservas de una operación que salió bien."""
        if not reservas:
            return
        with self._cerrojo, self._conectar() as conexion:
            conexion.executemany(
                "DELETE FROM intentos WHERE rowid = ?", [(rowid,) for rowid in reservas]
            )

    # -- Servicio aislado por cuenta ------------------------------------------
