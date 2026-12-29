"""Cuentas y sesiones del modo servidor.

Registro, acceso con límite de intentos, sesiones con caducidad
y cierre por inactividad, contraseñas y activar o desactivar
cuentas sin dejar trabajo a medias.
"""

import contextlib
import hashlib
import re
import secrets
import sqlite3
import time
import unicodedata
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

from etlmaster.datos.registro import (
    ACTOR_ADMINISTRACION_LOCAL_OBJ,
    ACTOR_SIN_REGISTRAR_OBJ,
    ActorRegistro,
    actor_cuenta,
)

from .servidor_base import (
    _HUELLA_RELLENO,
    _PATRON_CORREO,
    MENSAJE_ACCESO,
    Cuenta,
    ErrorServidor,
    _contrasena_valida,
    _huella_contrasena,
)


class _GestorCuentas:
    """Registro, sesiones y contraseñas de las cuentas."""

    def carpeta_cuenta(self, cuenta_id: str) -> Path:
        """Carpeta privada de una cuenta (id validado, sin rutas)."""
        if not re.fullmatch(r"[0-9a-f]{32}", cuenta_id or ""):
            raise ErrorServidor("Cuenta no válida.", 400)
        return self.raiz / "cuentas" / cuenta_id

    # -- Cuentas y sesiones --------------------------------------------------

    @staticmethod
    def _limpiar_correo(correo: str) -> str:
        # NFC: «niño@…» compuesto y descompuesto son el mismo correo;
        # sin normalizar eran dos cuentas y el acceso fallaba según
        # cómo tecleara el acento el teclado.
        return unicodedata.normalize("NFC", correo or "").strip().lower()

    @classmethod
    def _normalizar_correo(cls, correo: str) -> str:
        limpio = cls._limpiar_correo(correo)
        if len(limpio) > 320 or not _PATRON_CORREO.match(limpio):
            raise ErrorServidor("Escribe un correo válido, por ejemplo nombre@empresa.es.", 422)
        return limpio

    @staticmethod
    def _validar_contrasena(contrasena: str) -> None:
        if not isinstance(contrasena, str) or len(contrasena) < 10:
            raise ErrorServidor(
                "La contraseña necesita al menos 10 caracteres. "
                "Una frase corta que recuerdes vale más que símbolos raros.",
                422,
            )
        if len(contrasena) > 256:
            raise ErrorServidor("La contraseña es demasiado larga.", 422)
        if contrasena != contrasena.strip():
            # Diez espacios pasaban como contraseña, y un espacio al
            # principio o al final se teclea sin querer y luego no
            # hay manera de reproducirlo al entrar. Dentro sí valen
            # (frases). No se recorta en silencio: se dice.
            raise ErrorServidor(
                "La contraseña no puede empezar ni terminar con "
                "espacios: se teclean sin querer y luego no se puede "
                "entrar. Quítalos de los extremos; dentro sí valen.",
                422,
            )

    def estado_registro(self) -> dict:
        """Registro público tal como está ahora, en llano.

        Sin apertura expresa solo cabe la primera cuenta; creada,
        el registro se cierra y las demás las crea administración.
        """
        with self._conectar() as conexion:
            total = conexion.execute(
                "SELECT COUNT(*) FROM cuentas").fetchone()[0]
        primera_pendiente = total == 0
        abierto = self.registro_abierto is True or (
            self.registro_abierto is None and primera_pendiente)
        return {
            "registro_abierto": abierto,
            "primera_cuenta_pendiente": primera_pendiente,
            "registro_expreso": self.registro_abierto is True,
            "registro_cerrado_expreso": self.registro_abierto is False,
        }

    def registrar(self, correo: str, contrasena: str, ip: str = "") -> tuple[Cuenta, str]:
        """Crea una cuenta y su primera sesión.

        Raises:
            ErrorServidor: registro cerrado, correo no válido,
                contraseña corta o cuenta no creada (sin decir si el
                correo ya existía).
        """
        if self.registro_abierto is False:
            raise ErrorServidor(
                "El registro de cuentas nuevas está cerrado. "
                "Pide a quien administra el servidor que te cree una cuenta.",
                403,
            )
        # El límite se reserva de forma atómica antes de validar: los
        # intentos fallidos (correo malo, contraseña corta, cuenta ya
        # existente) también cuentan, o el límite no limita nada, y
        # una ráfaga en paralelo no puede colarse entre comprobar y
        # contar.
        self._reservar_intentos([(f"registro:{ip}", 20, 3600)])
        correo = self._normalizar_correo(correo)
        self._validar_contrasena(contrasena)
        with self._cerrojo:
            try:
                with self._conectar() as conexion:
                    conexion.execute("BEGIN IMMEDIATE")
                    total = conexion.execute("SELECT COUNT(*) FROM cuentas").fetchone()[0]
                    #  dentro de la transacción: dos registros a
                    # la vez con cero cuentas no crean dos primeras;
                    # sin apertura expresa, tras la primera el
                    # registro público queda cerrado.
                    if self.registro_abierto is None and total > 0:
                        conexion.rollback()
                        raise ErrorServidor(
                            "El registro de cuentas nuevas está "
                            "cerrado: ya existe la primera cuenta. "
                            "Pide a quien administra que te cree una "
                            "cuenta.",
                            403,
                        )
                    rol = "admin" if total == 0 else "usuario"
                    cuenta = Cuenta(id=uuid.uuid4().hex, correo=correo, rol=rol)
                    conexion.execute(
                        "INSERT INTO cuentas (id, correo, huella, creado_en, rol) "
                        "VALUES (?, ?, ?, ?, ?)",
                        (
                            cuenta.id,
                            cuenta.correo,
                            _huella_contrasena(contrasena),
                            datetime.now(UTC).isoformat(),
                            rol,
                        ),
                    )
                    conexion.commit()
            except sqlite3.IntegrityError:
                raise ErrorServidor(
                    "No se ha podido crear la cuenta. Prueba a iniciar sesión o usa otro correo.",
                    409,
                ) from None
            carpeta = self.carpeta_cuenta(cuenta.id)
            (carpeta / "datos").mkdir(parents=True, exist_ok=True)
            self._proteger(carpeta)
            self._proteger(carpeta / "datos")
        # Crear el servicio ya deja la base de la cuenta migrada y su
        # programador en marcha, sin esperar al primer proyecto.
        self.servicio_de(cuenta)
        token = self._crear_sesion(cuenta.id)
        self._hecho_registro_seguro(
            "cuenta_creada",
            "Cuenta creada y primera sesión abierta.",
            actor_cuenta(cuenta.id, cuenta.correo, cuenta.rol),
            objetivo=cuenta)
        return cuenta, token

    def iniciar_sesion(self, correo: str, contrasena: str, ip: str = "") -> tuple[Cuenta, str]:
        """Comprueba credenciales y crea sesión, sin filtrar existencia."""
        correo_limpio = self._limpiar_correo(correo)
        huella_correo = hashlib.sha256(correo_limpio.encode()).hexdigest()[:16]
        clave = f"acceso:{ip}:{huella_correo}"
        # También por cuenta a secas: adivinar desde muchas IP a la
        # vez no debe saltarse el límite (con margen más amplio).
        clave_cuenta = f"acceso-cuenta:{huella_correo}"
        # Reserva atómica ANTES de scrypt: contar después de comprobar
        # la contraseña dejaba pasar una ráfaga en paralelo entera
        # (24 intentos a la vez sin ningún 429). La reserva se borra
        # si el acceso sale bien; si falla, queda como intento fallido.
        # La clave lleva cuenta+IP y además cuenta a secas: tras un
        # proxy que comparte IP entre clientes, el límite por cuenta
        # sigue protegiendo cada cuenta sin bloquear a las demás por
        # la IP común (ver docs/modo-servidor.md).
        reservas = self._reservar_intentos(
            [
                (clave, self.max_intentos, self.ventana_intentos_segundos),
                (clave_cuenta, self.max_intentos * 3, self.ventana_intentos_segundos),
                # Y por IP a secas: probar contraseñas contra muchas
                # cuentas distintas desde la misma IP no debe salir
                # gratis por cambiar de cuenta en cada intento.
                (f"acceso-ip:{ip}", self.max_intentos * 3, self.ventana_intentos_segundos),
            ]
        )
        with self._conectar() as conexion:
            fila = conexion.execute(
                "SELECT id, correo, huella, activa, rol, cuota_mb FROM cuentas WHERE correo = ?",
                (correo_limpio,),
            ).fetchone()
        huella = fila["huella"] if fila else _HUELLA_RELLENO
        if (
            not isinstance(contrasena, str)
            or not _contrasena_valida(contrasena, huella)
            or fila is None
            or not fila["activa"]
        ):
            # Fallo contado con fecha y cuenta intentada
            # en el registro de administración, sin decir en
            # pantalla si la cuenta existe, sin guardar la
            # contraseña probada ni su huella y sin IP.
            self._hecho_registro_seguro(
                "acceso_fallo",
                "Intento de acceso fallido para la cuenta "
                f"«{correo_limpio[:320]}».",
                ACTOR_SIN_REGISTRAR_OBJ,
                objetivo=(
                    Cuenta(id=fila["id"], correo=fila["correo"])
                    if fila else None),
                objetivo_correo=correo_limpio[:320],
                resultado="fallo")
            raise ErrorServidor(MENSAJE_ACCESO, 401)
        self._liberar_reservas(reservas)
        cuenta = Cuenta(
            id=fila["id"], correo=fila["correo"], rol=fila["rol"], cuota_mb=fila["cuota_mb"]
        )
        with self.cuenta_en_uso(cuenta):
            # Credenciales buenas pero la base de la cuenta no
            # arranca (dañada): la sesión se crea igual para que la
            # interfaz pueda enseñar el estado y restaurar una
            # copia. Sin esto ni entrar se podía.
            with contextlib.suppress(Exception):
                self.servicio_de(cuenta)
            token = self._crear_sesion(cuenta.id)
            self._hecho_registro_seguro(
                "acceso_entrada", "Sesión abierta.",
                actor_cuenta(cuenta.id, cuenta.correo, cuenta.rol),
                objetivo=cuenta)
            return cuenta, token

    def _crear_sesion(self, cuenta_id: str) -> str:
        token = secrets.token_urlsafe(32)
        ahora = datetime.now(UTC)
        with self._cerrojo, self._conectar() as conexion:
            # Transacción inmediata: la cota se aplica entera aunque
            # dos accesos a la vez vengan de procesos distintos.
            conexion.execute("BEGIN IMMEDIATE")
            conexion.execute("DELETE FROM sesiones WHERE expira_en <= ?", (ahora.isoformat(),))
            corte_sin_uso = (
                ahora - timedelta(
                    minutes=self.sesion_inactividad_minutos)).isoformat()
            conexion.execute(
                "DELETE FROM sesiones WHERE "
                "COALESCE(ultima_actividad_en, creada_en) <= ?",
                (corte_sin_uso,))
            conexion.execute(
                "INSERT INTO sesiones (huella_token, cuenta_id, "
                "creada_en, expira_en, ultima_actividad_en) "
                "VALUES (?, ?, ?, ?, ?)",
                (
                    hashlib.sha256(token.encode()).hexdigest(),
                    cuenta_id,
                    ahora.isoformat(),
                    (ahora + timedelta(hours=self.sesion_horas)).isoformat(),
                    ahora.isoformat(),
                ),
            )
            # Cota por cuenta: se quedan las más recientes y se
            # cierran las antiguas (entrar en un equipo nuevo no
            # rechaza el acceso, cierra la sesión más vieja). El
            # rowid desempata sesiones creadas en el mismo instante.
            conexion.execute(
                "DELETE FROM sesiones WHERE cuenta_id = ? AND huella_token NOT IN ("
                "SELECT huella_token FROM sesiones WHERE cuenta_id = ? "
                "ORDER BY creada_en DESC, rowid DESC LIMIT ?)",
                (cuenta_id, cuenta_id, self.max_sesiones_por_cuenta),
            )
        return token

    def cuenta_activa_por_id(self, cuenta_id: str) -> bool:
        """Si esa cuenta (por id, no por correo) sigue activa en la BD.

        Lo consulta el programador de la cuenta antes de ejecutar:
        desactivarla desde la CLI (otro proceso) no puede parar el
        hilo del servidor, pero sí deja ``activa = 0`` aquí. Por id y
        no por correo: si la cuenta se borró y se recreó con el mismo
        correo, el servicio viejo no debe ejecutar para la nueva.
        """
        with self._conectar() as conexion:
            fila = conexion.execute(
                "SELECT activa FROM cuentas WHERE id = ?", (cuenta_id,)
            ).fetchone()
        return bool(fila and fila["activa"])

    def _fila_sesion_vigente(self, token: str):
        """Fila de sesión viva o None, cerrándola si caducó.

        Caducan dos plazos, el que llegue antes: la expiración
        absoluta y el cierre sin uso. Comprobar la
        sesión NO renueva el plazo sin uso: las peticiones de
        fondo de una pestaña abierta no son uso de la persona.
        Solo ``renovar_sesion`` (uso real de la interfaz o «seguir
        dentro») mueve la última actividad.
        """
        if not token or not isinstance(token, str):
            return None
        huella = hashlib.sha256(token.encode()).hexdigest()
        ahora = datetime.now(UTC)
        with self._cerrojo, self._conectar() as conexion:
            fila = conexion.execute(
                "SELECT c.id, c.correo, c.rol, c.activa, c.cuota_mb, "
                "s.creada_en, s.expira_en, s.ultima_actividad_en "
                "FROM sesiones s JOIN cuentas c ON c.id = s.cuenta_id "
                "WHERE s.huella_token = ? AND c.activa = 1",
                (huella,),
            ).fetchone()
            if fila is None:
                conexion.execute(
                    "DELETE FROM sesiones WHERE huella_token = ?",
                    (huella,))
                return None
            try:
                expira = datetime.fromisoformat(fila["expira_en"])
                actividad = datetime.fromisoformat(
                    fila["ultima_actividad_en"] or fila["creada_en"])
            except (TypeError, ValueError):
                expira = actividad = ahora
            if expira.tzinfo is None:
                expira = expira.replace(tzinfo=UTC)
            if actividad.tzinfo is None:
                actividad = actividad.replace(tzinfo=UTC)
            cierre_sin_uso = actividad + timedelta(
                minutes=self.sesion_inactividad_minutos)
            if ahora >= expira or ahora >= cierre_sin_uso:
                conexion.execute(
                    "DELETE FROM sesiones WHERE huella_token = ?",
                    (huella,))
                return None
            return fila

    def cuenta_de_sesion(self, token: str) -> Cuenta | None:
        """Cuenta de una sesión vigente, o None si no vale o caducó.

        No renueva el plazo sin uso (ver ``_fila_sesion_vigente``).
        """
        fila = self._fila_sesion_vigente(token)
        if fila is None:
            return None
        return Cuenta(
            id=fila["id"],
            correo=fila["correo"],
            rol=fila["rol"],
            activa=bool(fila["activa"]),
            cuota_mb=fila["cuota_mb"],
        )

    def info_sesion(self, token: str) -> dict | None:
        """Plazos de la sesión para avisar antes de cerrar."""
        fila = self._fila_sesion_vigente(token)
        if fila is None:
            return None
        actividad = datetime.fromisoformat(
            fila["ultima_actividad_en"] or fila["creada_en"])
        if actividad.tzinfo is None:
            actividad = actividad.replace(tzinfo=UTC)
        expira = datetime.fromisoformat(fila["expira_en"])
        if expira.tzinfo is None:
            expira = expira.replace(tzinfo=UTC)
        cierre_sin_uso = actividad + timedelta(
            minutes=self.sesion_inactividad_minutos)
        cierre = min(cierre_sin_uso, expira)
        # Aviso 2 minutos antes; con un plazo acortado de siembra
        # menor, a mitad de camino, para que siga habiendo aviso.
        aviso_antes = min(
            120.0, self.sesion_inactividad_minutos * 60 / 2)
        return {
            "inactividad_minutos": self.sesion_inactividad_minutos,
            "ultima_actividad_en": actividad.isoformat(),
            "cierra_sin_uso_en": cierre_sin_uso.isoformat(),
            "expira_en": expira.isoformat(),
            "cierra_en": cierre.isoformat(),
            "aviso_en": (
                cierre - timedelta(seconds=aviso_antes)).isoformat(),
            "aviso_segundos_antes": aviso_antes,
            "ahora_servidor": datetime.now(UTC).isoformat(),
        }

    def renovar_sesion(self, token: str) -> dict | None:
        """Uso real: mueve la última actividad y devuelve plazos.

        Si ya caducó (sin uso o absoluta) no resucita: devuelve
        None y la sesión queda cerrada en el servidor.
        """
        fila = self._fila_sesion_vigente(token)
        if fila is None:
            return None
        huella = hashlib.sha256(token.encode()).hexdigest()
        with self._cerrojo, self._conectar() as conexion:
            conexion.execute(
                "UPDATE sesiones SET ultima_actividad_en = ? "
                "WHERE huella_token = ?",
                (datetime.now(UTC).isoformat(), huella))
        return self.info_sesion(token)

    def cerrar_sesion(self, token: str) -> None:
        """Invalida la sesión en el servidor, no solo la cookie."""
        if not token or not isinstance(token, str):
            return
        cuenta = self.cuenta_de_sesion(token)
        with self._cerrojo, self._conectar() as conexion:
            conexion.execute(
                "DELETE FROM sesiones WHERE huella_token = ?",
                (hashlib.sha256(token.encode()).hexdigest(),),
            )
        if cuenta is not None:
            self._hecho_registro_seguro(
                "acceso_salida", "Sesión cerrada.",
                actor_cuenta(cuenta.id, cuenta.correo, cuenta.rol),
                objetivo=cuenta)

    def cuenta_por_correo(self, correo: str) -> Cuenta | None:
        """Cuenta por correo para la CLI de administración local."""
        with self._conectar() as conexion:
            fila = conexion.execute(
                "SELECT id, correo, rol, activa, cuota_mb FROM cuentas WHERE correo = ?",
                (self._limpiar_correo(correo),),
            ).fetchone()
        return (
            Cuenta(
                id=fila["id"],
                correo=fila["correo"],
                rol=fila["rol"],
                activa=bool(fila["activa"]),
                cuota_mb=fila["cuota_mb"],
            )
            if fila
            else None
        )

    def todas_las_cuentas(self) -> list[Cuenta]:
        """Cuentas activas, para arrancar sus programadores."""
        with self._conectar() as conexion:
            filas = conexion.execute(
                "SELECT id, correo, rol, activa, cuota_mb FROM cuentas "
                "WHERE activa = 1 ORDER BY creado_en"
            ).fetchall()
        return [
            Cuenta(
                id=fila["id"],
                correo=fila["correo"],
                rol=fila["rol"],
                activa=bool(fila["activa"]),
                cuota_mb=fila["cuota_mb"],
            )
            for fila in filas
        ]

    def cambiar_contrasena(
        self, cuenta: Cuenta, actual: str, nueva: str, token_sesion: str = ""
    ) -> None:
        """Cambia la contraseña de la propia cuenta y cierra el resto.

        Exige la contraseña actual (una sesión robada sin la
        contraseña no puede cambiarla), valida la nueva como en el
        registro, limita los intentos y deja viva solo la sesión que
        hace el cambio; las demás se cierran en el servidor.
        """
        self._validar_contrasena(nueva)
        reservas = self._reservar_intentos(
            [(f"cambio-contrasena:{cuenta.id}", self.max_intentos, self.ventana_intentos_segundos)]
        )
        with self._conectar() as conexion:
            fila = conexion.execute(
                "SELECT huella, activa FROM cuentas WHERE id = ?", (cuenta.id,)
            ).fetchone()
        if (
            fila is None
            or not fila["activa"]
            or not isinstance(actual, str)
            or not _contrasena_valida(actual, fila["huella"])
        ):
            raise ErrorServidor(
                "La contraseña actual no es correcta y no se ha cambiado nada.", 401
            )
        huella_sesion = hashlib.sha256(token_sesion.encode()).hexdigest() if token_sesion else ""
        with self._cerrojo, self._conectar() as conexion:
            conexion.execute("BEGIN IMMEDIATE")
            # Atómico: solo se cambia si la huella sigue siendo la
            # comprobada. Dos cambios a la vez con la misma actual (o
            # un reseteo en medio) ya no se pisan: gana el primero y
            # el segundo se entera de que su actual ya no vale. El
            # cierre de las demás sesiones va en la misma transacción.
            cursor = conexion.execute(
                "UPDATE cuentas SET huella = ? WHERE id = ? AND huella = ? AND activa = 1",
                (_huella_contrasena(nueva), cuenta.id, fila["huella"]),
            )
            if cursor.rowcount != 1:
                conexion.rollback()
                raise ErrorServidor(
                    "La contraseña actual no es correcta y no se ha cambiado nada.", 401
                )
            conexion.execute(
                "DELETE FROM sesiones WHERE cuenta_id = ? AND huella_token != ?",
                (cuenta.id, huella_sesion),
            )
            conexion.commit()
        self._liberar_reservas(reservas)
        self._hecho_registro_seguro(
            "contrasena_cambiada",
            "Contraseña cambiada; las demás sesiones se han "
            "cerrado.",
            actor_cuenta(cuenta.id, cuenta.correo, cuenta.rol),
            objetivo=cuenta)

    def restablecer_contrasena_admin(
        self, actor: Cuenta, correo: str, nueva: str,
    ) -> dict:
        """Administración restablece la contraseña de una cuenta.

        Solo
        admin activo (reverificado en la transacción), sesiones de
        la cuenta cerradas y hecho firmado en la misma transacción.
        La pantalla que lo explica y el botón del panel son.
        """
        self._exigir_admin(actor)
        return self._restablecer_contrasena(
            correo, nueva,
            actor_cuenta(actor.id, actor.correo, actor.rol),
            actor_admin=actor)

    def restablecer_contrasena_local(
        self, correo: str, nueva: str,
    ) -> dict:
        """Restablecer desde la CLI local, vía de rescate.

        Quien tiene acceso al equipo del servidor ya manda sobre la
        carpeta de cuentas; firma «administración local».
        """
        return self._restablecer_contrasena(
            correo, nueva, ACTOR_ADMINISTRACION_LOCAL_OBJ)

    def _restablecer_contrasena(
        self, correo: str, nueva: str, firmante: ActorRegistro,
        actor_admin: Cuenta | None = None,
    ) -> dict:
        self._validar_contrasena(nueva)
        objetivo = self.cuenta_por_correo(correo)
        if objetivo is None:
            raise ErrorServidor(
                "No hay ninguna cuenta con ese correo.", 404)
        with self._cerrojo, self._conectar() as conexion:
            if actor_admin is not None:
                self._reverificar_admin_en(conexion, actor_admin)
            fila = conexion.execute(
                "SELECT id FROM cuentas WHERE id = ?",
                (objetivo.id,)).fetchone()
            if fila is None:
                raise ErrorServidor(
                    "No hay ninguna cuenta con ese correo.", 404)
            conexion.execute(
                "UPDATE cuentas SET huella = ? WHERE id = ?",
                (_huella_contrasena(nueva), objetivo.id))
            conexion.execute(
                "DELETE FROM sesiones WHERE cuenta_id = ?",
                (objetivo.id,))
            # Sin rastro no se aplica; ni la contraseña ni
            # su huella entran en el registro.
            self._insertar_hecho_registro(
                conexion, "contrasena_restablecida",
                "Contraseña restablecida por administración: "
                f"«{objetivo.correo}». Sus sesiones se han cerrado.",
                firmante, objetivo=objetivo)
        return {
            "restablecida": True, "correo": objetivo.correo,
            "mensaje": (
                "Contraseña restablecida. Las sesiones de esa "
                "cuenta se han cerrado; dile la nueva por un "
                "camino seguro."),
        }

    def _exigir_sin_ejecucion(self, cuenta_id: str) -> None:
        """Desactivar a mitad de ejecución deja el trabajo huérfano."""
        servicio = self._servicios.get(cuenta_id)
        if servicio is not None and (
            getattr(servicio, "_ejecuciones_en_curso", None)
            or getattr(servicio, "_programador_revisando", False)
        ):
            raise ErrorServidor(
                "Se está ejecutando una transformación en esa cuenta: "
                "espera a que termine para desactivarla. No se ha tocado nada.",
                409,
            )

    def _suspender_para_desactivar(self, cuenta_id: str):
        """Suspende el programador atómicamente o rechaza con 409.

        Sin esto había hueco: se comprobaba «sin ejecución», el
        programador arrancaba una y la desactivación seguía.
        """
        servicio = self._servicios.get(cuenta_id)
        if servicio is None:
            return None
        cerrojo = getattr(servicio, "_cerrojo_estado_programador", None)
        if cerrojo is None:
            self._exigir_sin_ejecucion(cuenta_id)
            servicio.suspendido = True
            return servicio
        with cerrojo:
            if getattr(servicio, "_ejecuciones_en_curso", None):
                raise ErrorServidor(
                    "Se está ejecutando una transformación en esa cuenta: "
                    "espera a que termine para desactivarla. No se ha tocado nada.",
                    409,
                )
            # Revisando sin ejecución no es ejecutar: se suspende y
            # se espera a que la revisión acabe (comprueba
            # «suspendido» entre programaciones y no arranca nada
            # nuevo). Antes esto era un 409 que dependía de si el
            # hilo del programador pasaba justo en ese instante.
            servicio.suspendido = True
            revisando = getattr(servicio, "_programador_revisando", False)
        if revisando:
            evento = getattr(servicio, "_revision_terminada", None)
            if evento is not None:
                evento.wait(timeout=30)
            if getattr(servicio, "_ejecuciones_en_curso", None) or getattr(
                servicio, "_programador_revisando", False
            ):
                # Arrancó una ejecución de verdad (o la revisión no
                # termina): manda el 409 de siempre, sin suspender.
                with cerrojo:
                    servicio.suspendido = False
                raise ErrorServidor(
                    "Se está ejecutando una transformación en esa cuenta: "
                    "espera a que termine para desactivarla. No se ha tocado nada.",
                    409,
                )
        return servicio

    @staticmethod
    def _desuspender(servicio) -> None:
        if servicio is not None:
            cerrojo = getattr(servicio, "_cerrojo_estado_programador", None)
            if cerrojo is None:
                servicio.suspendido = False
            else:
                with cerrojo:
                    servicio.suspendido = False

    def _esperar_arranque_programador(
            self, cuenta_id: str, timeout: float = 30.0) -> bool:
        """Espera a que la vigilancia termine de arrancar la cuenta.

        Restaurar, borrar, desactivar o copiar mientras la
        vigilancia crea el servicio se pisaban con el arranque;
        esperar a que acabe (crear el servicio es breve) deja la
        operación sobre un estado quieto. Devuelve False si sigue
        arrancando tras el tope, para rechazar en llano.
        """
        limite = time.monotonic() + timeout
        while True:
            with self._cerrojo_cuentas:
                if cuenta_id not in self._cuentas_arrancando:
                    return True
            if time.monotonic() >= limite:
                return False
            time.sleep(0.02)

    def _reservar_desactivacion(self, cuenta_id: str) -> None:
        """Reserva desactivar o 409 si la cuenta está en uso/copia.

        La misma reserva para la CLI y para la acción combinada del
        panel: desactivar a mitad dejaba la operación trabajando
        sobre una cuenta ya desactivada (y la copia resucitaba su
        programador).
        """
        if not self._esperar_arranque_programador(cuenta_id):
            raise ErrorServidor(
                "Se está arrancando el programador de esa cuenta: "
                "espera a que termine para desactivarla. "
                "No se ha tocado nada.",
                409,
            )
        with self._cerrojo_cuentas:
            if (
                self._cuentas_en_uso.get(cuenta_id)
                or self._copias_activas.get(cuenta_id)
                or cuenta_id in self._cuentas_en_exclusiva
                or cuenta_id in self._cuentas_desactivando
                or cuenta_id in self._cuentas_arrancando
            ):
                raise ErrorServidor(
                    "Esa cuenta está en uso o se está haciendo una copia "
                    "de ella: espera a que termine para desactivarla. "
                    "No se ha tocado nada.",
                    409,
                )
            self._cuentas_desactivando.add(cuenta_id)

    def _liberar_desactivacion(self, cuenta_id: str) -> None:
        with self._cerrojo_cuentas:
            self._cuentas_desactivando.discard(cuenta_id)

    def fijar_cuenta_activa(
        self, cuenta: Cuenta, activa: bool,
        actor: ActorRegistro | None = None,
    ) -> None:
        """Desactiva o reactiva una cuenta (administración por CLI).

        Desactivar cierra sus sesiones, para su programador y deja
        sus datos intactos; reactivar la devuelve tal cual y
        arranca su programador en el acto, sin esperar a que entre
        ni a reiniciar el servidor. Lo usa la
        CLI local y el panel de administración (rol admin).
        """
        if not activa:
            self._reservar_desactivacion(cuenta.id)
        servicio_suspendido = None
        try:
            servicio_suspendido = self._suspender_para_desactivar(cuenta.id) if not activa else None
            self._fijar_cuenta_activa_reservada(cuenta, activa, actor)
        except Exception:
            self._desuspender(servicio_suspendido)
            raise
        finally:
            if not activa:
                self._liberar_desactivacion(cuenta.id)

    def _fijar_cuenta_activa_reservada(
        self, cuenta: Cuenta, activa: bool,
        actor: ActorRegistro | None = None,
    ) -> None:
        with self._cerrojo, self._conectar() as conexion:
            if not activa:
                fila = conexion.execute(
                    "SELECT rol, activa FROM cuentas WHERE id = ?", (cuenta.id,)
                ).fetchone()
                if (
                    fila
                    and fila["rol"] == "admin"
                    and fila["activa"]
                    and self._admins_activos(conexion) <= 1
                ):
                    raise ErrorServidor(
                        "Es la única cuenta administradora activa y no "
                        "se puede desactivar. Nombra otra antes.",
                        409,
                    )
            conexion.execute(
                "UPDATE cuentas SET activa = ? WHERE id = ?",
                (1 if activa else 0, cuenta.id),
            )
            if not activa:
                conexion.execute("DELETE FROM sesiones WHERE cuenta_id = ?", (cuenta.id,))
            # Administración firmada en la misma
            # transacción; sin rastro no se aplica el cambio.
            self._insertar_hecho_registro(
                conexion, "administracion_cuenta",
                ("Cuenta reactivada: " if activa else
                 "Cuenta desactivada y sesiones cerradas: ")
                + f"«{cuenta.correo}».",
                actor or ACTOR_ADMINISTRACION_LOCAL_OBJ,
                objetivo=cuenta, detalle={"activa": activa})
        if not activa:
            self._descartar_servicio(cuenta.id)
        else:
            self._arrancar_programador_tras_reactivar(cuenta)

    def _arrancar_programador_tras_reactivar(self, cuenta: Cuenta) -> None:
        """Reactivada = programador corriendo, sin login.

        Desactivar descartó el servicio; si al reactivar nadie lo
        recrea, las veces que toquen hasta que la persona entre o
        el servidor reinicie no corren ni constan omitidas. Crear
        el servicio ya arranca su programador (``servicio_de``).
        Sin programadores en este proceso (CLI local) no se crea
        nada: la CLI no es el servidor que debe correr las
        pasadas. Una base dañada no deshace la reactivación ya
        guardada ni bloquea a las demás cuentas, igual que al
        arrancar todos: se salta y al entrar se dirá en llano.
        En exclusiva (restaurar/borrar), desactivándose o ya
        arrancando por la vigilancia no se crea nada, igual que
        la vigilancia: crear el servicio
        abriría la base que la exclusiva está cambiando. La
        reactivación ya quedó guardada y la vigilancia arranca
        el programador al terminar la exclusiva. Reclamar
        ``_cuentas_arrancando`` antes de crear hace que una
        exclusiva que llegue en medio espere al arranque en vez
        de pisarse con él.
        """
        if not self.iniciar_programadores:
            return
        actual = self.cuenta_por_correo(cuenta.correo)
        if actual is None or actual.id != cuenta.id or not actual.activa:
            return
        with self._cerrojo_cuentas:
            if (
                actual.id in self._cuentas_en_exclusiva
                or actual.id in self._cuentas_desactivando
                or actual.id in self._cuentas_arrancando
            ):
                return
            self._cuentas_arrancando.add(actual.id)
        try:
            with contextlib.suppress(Exception):
                self.servicio_de(actual)
        finally:
            with self._cerrojo_cuentas:
                self._cuentas_arrancando.discard(actual.id)
