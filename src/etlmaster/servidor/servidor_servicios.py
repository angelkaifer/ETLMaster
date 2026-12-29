"""Servicio aislado por cuenta y sus programadores.

Cada cuenta tiene su servicio cacheado con su base y sus
datos, su programador vigilado y su turno de pasada; restaurar
o borrar una cuenta la pone en exclusiva sin pisar trabajo.
"""

import contextlib
import threading
from typing import Any

from etlmaster.datos.registro import actor_cuenta

from .servidor_base import MENSAJE_ACCESO, Cuenta, ErrorServidor


class _GestorServicios:
    """Servicio por cuenta, programadores y exclusivas."""

    def servicio_de(self, cuenta: Cuenta, *, permitir_inactiva: bool = False) -> Any:
        """Servicio de aplicación de la cuenta, cacheado con cerrojo.

        Cada cuenta: su SQLite, su carpeta de datos (token de Google,
        biblioteca de paquetes de R y temporales de R propios) y su
        programador. Nada se comparte con otra cuenta.
        """
        actual = self.cuenta_por_correo(cuenta.correo)
        if not permitir_inactiva and (actual is None or not actual.activa):
            raise ErrorServidor(MENSAJE_ACCESO, 401)
        # Una cuenta desactivada no tiene programador: pedir su
        # servicio para una copia no debe resucitarlo.
        cuenta_activa = bool(actual and actual.id == cuenta.id and actual.activa)
        desalojados: list[Any] = []
        with self._cerrojo:
            if not permitir_inactiva:
                actual = self.cuenta_por_correo(cuenta.correo)
                if actual is None or actual.id != cuenta.id or not actual.activa:
                    raise ErrorServidor(MENSAJE_ACCESO, 401)
                cuenta_activa = True
            servicio = self._servicios.pop(cuenta.id, None)
            if servicio is not None:
                self._servicios[cuenta.id] = servicio  # LRU: al final
                servicio.cuenta_duena = actor_cuenta(
                    cuenta.id, cuenta.correo,
                    (actual.rol if actual else cuenta.rol))
                servicio.comprobar_cuota_carga = lambda n, c=cuenta: self.comprobar_cuota(c, n)
                servicio.comprobar_cuota_pasada = (
                    lambda n, contexto, c=cuenta:
                    self.comprobar_cuota(c, n, contexto))
                servicio.turno_pasada_servidor = self.turno_pasada
                servicio.max_pasadas_simultaneas_servidor = (
                    self.max_pasadas_simultaneas)
                servicio.comprobar_cuenta_activa = lambda cuenta_id=cuenta.id: (
                    self.cuenta_activa_por_id(cuenta_id)
                )
                if cuenta_activa and self.iniciar_programadores:
                    servicio.iniciar_programador()
                return servicio
            from etlmaster.aplicacion import Servicio
            from etlmaster.datos.persistencia import crear_repositorio

            carpeta = self.carpeta_cuenta(cuenta.id)
            datos = carpeta / "datos"
            datos.mkdir(parents=True, exist_ok=True)
            self._proteger(carpeta)
            self._proteger(datos)
            try:
                repo = crear_repositorio(f"sqlite:///{carpeta / 'etlmaster.db'}")
                servicio = Servicio(
                    repo, datos_dir=datos, modo_servidor=True,
                    cuenta_id=cuenta.id)
            except Exception:
                raise ErrorServidor(
                    "La base de datos de tu cuenta está dañada y no se "
                    "puede abrir. Puedes restaurar una copia de tu "
                    "cuenta desde la pantalla de la cuenta; el resto "
                    "de cuentas sigue igual.",
                    500,
                ) from None
            self._proteger(carpeta / "etlmaster.db")
            servicio.cuenta_duena = actor_cuenta(
                cuenta.id, cuenta.correo,
                (actual.rol if actual else cuenta.rol))
            servicio.comprobar_cuota_carga = lambda n, c=cuenta: self.comprobar_cuota(c, n)
            servicio.comprobar_cuota_pasada = (
                lambda n, contexto, c=cuenta:
                self.comprobar_cuota(c, n, contexto))
            servicio.turno_pasada_servidor = self.turno_pasada
            servicio.max_pasadas_simultaneas_servidor = (
                self.max_pasadas_simultaneas)
            servicio.comprobar_cuenta_activa = lambda cuenta_id=cuenta.id: (
                self.cuenta_activa_por_id(cuenta_id)
            )
            self._servicios[cuenta.id] = servicio
            if cuenta_activa and self.iniciar_programadores:
                servicio.iniciar_programador()
            # Cota de caché: se desaloja el servicio inactivo más
            # antiguo (sin uso, copia, exclusiva ni ejecución). Su
            # programador se para; al volver a entrar se recrea. Si
            # todos están ocupados se supera la cota antes que cortar
            # trabajo en curso.
            while len(self._servicios) > self.max_servicios_cache:
                candidato = None
                for otro_id, otro in self._servicios.items():
                    if otro_id == cuenta.id:
                        continue
                    hilo = getattr(otro, "_hilo_programador", None)
                    if (
                        self._cuentas_en_uso.get(otro_id)
                        or self._copias_activas.get(otro_id)
                        or otro_id in self._cuentas_en_exclusiva
                        or getattr(otro, "_ejecuciones_en_curso", None)
                        or getattr(otro, "_programador_revisando", False)
                        # Desalojar paraba el programador de
                        # una cuenta activa y sus pasadas dejaban
                        # de correr sin ventana en silencio. La
                        # cota de caché cede ante un programador
                        # vivo: la caché puede crecer hasta las
                        # cuentas activas, declarado en config.
                        or (hilo is not None and hilo.is_alive())
                    ):
                        continue
                    candidato = otro_id
                    break
                if candidato is None:
                    break
                desalojados.append(self._servicios.pop(candidato))
        for desalojado in desalojados:
            with contextlib.suppress(Exception):
                desalojado.detener_programador()
                desalojado.repo.cerrar()
        return servicio

    def iniciar_todos_los_programadores(self) -> int:
        """Arranca el programador de cada cuenta activa, sin login.

        Una cuenta con la base dañada no bloquea a las demás: se
        salta y no cuenta como arrancada. Cuenta desactivada no
        entra (``todas_las_cuentas`` solo trae activas) y su
        programador no corre; si se desactiva después, la
        revalidación por pasada lo para antes de ejecutar.

        Además deja en marcha la vigilancia periódica del proceso
        servidor: desactivar por panel descarta
        el servicio y reactivar por CLI solo toca la base, así que
        sin vigilancia la cuenta quedaba activa sin programador
        hasta que entrara la persona o reiniciara el servidor.
        """
        cuentas = self.todas_las_cuentas()
        arrancados = 0
        for cuenta in cuentas:
            try:
                self.servicio_de(cuenta)
                arrancados += 1
            except Exception:
                continue
        self._arrancar_vigilancia_programadores()
        return arrancados

    def revisar_programadores(self) -> int:
        """Reconcilia programadores con el estado guardado de cuentas.

        Toda cuenta activa sin servicio (o con el hilo parado) en
        este proceso arranca; toda cuenta desactivada con servicio
        ocioso lo pierde, y también el servicio ocioso de una
        cuenta que ya no consta (borrada fuera de este proceso:
        sin esto su hilo y su base quedaban vivos para siempre,
). Así la vía cruzada panel→CLI y CLI→panel
        converge sola: reactivar por CLI tras desactivar por panel
        vuelve a correr sin login ni reinicio, y desactivar por
        CLI para el programador del servidor. No toca cuentas en
        exclusiva (restaurar/borrar), desactivándose, en uso, en
        copia ni ejecutando: la siguiente revisión lo recoge. Una
        base dañada se salta sin bloquear a las demás, igual que
        al arrancar todos. Sin programadores en este proceso
        (CLI local) no hace nada: la CLI no es el servidor.

        Returns:
            Cuentas activas cuyo programador se ha arrancado ahora.
        """
        if not self.iniciar_programadores:
            return 0
        with self._conectar() as conexion:
            filas = conexion.execute(
                "SELECT id, correo, rol, activa, cuota_mb "
                "FROM cuentas ORDER BY creado_en"
            ).fetchall()
        arrancados = 0
        for fila in filas:
            cuenta = Cuenta(
                id=fila["id"], correo=fila["correo"],
                rol=fila["rol"], activa=bool(fila["activa"]),
                cuota_mb=fila["cuota_mb"])
            servicio = self._servicios.get(cuenta.id)
            hilo = getattr(servicio, "_hilo_programador", None)
            if cuenta.activa:
                if hilo is not None and hilo.is_alive():
                    continue
                with self._cerrojo_cuentas:
                    if (
                        cuenta.id in self._cuentas_en_exclusiva
                        or cuenta.id in self._cuentas_desactivando
                        or cuenta.id in self._cuentas_arrancando
                    ):
                        continue
                    self._cuentas_arrancando.add(cuenta.id)
                try:
                    self.servicio_de(cuenta)
                    arrancados += 1
                except Exception:
                    continue
                finally:
                    with self._cerrojo_cuentas:
                        self._cuentas_arrancando.discard(cuenta.id)
            elif servicio is not None:
                # Releer antes de descartar: si se reactivó entre
                # la foto y aquí, manda lo guardado ahora. Si la
                # cuenta ya no consta o el correo es de otra
                # recreada, la siguiente revisión lo recoge en el
                # barrido de ausentes por id.
                actual = self.cuenta_por_correo(cuenta.correo)
                if actual is not None and actual.id == cuenta.id \
                        and actual.activa:
                    continue
                if actual is not None and actual.id == cuenta.id:
                    self._descartar_servicio_ocioso(
                        cuenta.id, servicio)
        # Servicios de cuentas que ya no constan: borrada la fila
        # fuera de este proceso (otro proceso con la misma raíz o
        # la base tocada a mano), iterar solo las cuentas que
        # constan dejaba su hilo, su base abierta y su hueco de
        # caché vivos para siempre. No ejecutaba (la revalidación
        # por id lo para), pero tampoco se reconciliaba.
        conocidos = {fila["id"] for fila in filas}
        for cuenta_id, servicio in list(self._servicios.items()):
            if cuenta_id in conocidos:
                continue
            # Releer por id antes de descartar: una cuenta
            # registrada tras la foto de arriba no consta en ella
            # y su servicio es legítimo.
            with self._conectar() as conexion:
                fila = conexion.execute(
                    "SELECT id FROM cuentas WHERE id = ?",
                    (cuenta_id,)).fetchone()
            if fila is not None:
                continue
            self._descartar_servicio_ocioso(cuenta_id, servicio)
        return arrancados

    def _descartar_servicio_ocioso(
            self, cuenta_id: str, servicio) -> None:
        """Descarta el servicio si la cuenta está ociosa de verdad.

        En uso, en copia, en exclusiva, desactivándose, arrancando
        o ejecutando no se toca: la siguiente revisión lo recoge.
        Solo se descarta el servicio comprobado; si otro lo ha
        sustituido en la caché, ese no es el que sobraba.
        """
        with self._cerrojo_cuentas:
            ocupada = (
                self._cuentas_en_uso.get(cuenta_id)
                or self._copias_activas.get(cuenta_id)
                or cuenta_id in self._cuentas_en_exclusiva
                or cuenta_id in self._cuentas_desactivando
                or cuenta_id in self._cuentas_arrancando)
        if ocupada or getattr(
                servicio, "_ejecuciones_en_curso", None) \
                or getattr(servicio, "_programador_revisando", False):
            return
        with self._cerrojo:
            if self._servicios.get(cuenta_id) is not servicio:
                return
            self._servicios.pop(cuenta_id, None)
        with contextlib.suppress(Exception):
            servicio.detener_programador()
            servicio.repo.cerrar()

    def _arrancar_vigilancia_programadores(self) -> None:
        """Hilo del servidor que revisa programadores periódicamente."""
        if not self.iniciar_programadores:
            return
        if self._hilo_vigilancia is not None \
                and self._hilo_vigilancia.is_alive():
            return
        self._detener_vigilancia.clear()

        def bucle() -> None:
            while not self._detener_vigilancia.wait(
                    self.intervalo_vigilancia_segundos):
                # Raíz desaparecida (datos borrados): no recrear
                # nada ni seguir sondeando un servidor que ya no
                # existe.
                if not self.raiz.is_dir():
                    return
                with contextlib.suppress(Exception):
                    self.revisar_programadores()

        self._hilo_vigilancia = threading.Thread(
            target=bucle, name="vigilancia-programadores-etlmaster",
            daemon=True)
        self._hilo_vigilancia.start()

    def detener_vigilancia_programadores(self) -> None:
        """Para la vigilancia periódica (cierre ordenado y tests)."""
        self._detener_vigilancia.set()
        hilo = self._hilo_vigilancia
        if hilo is not None and hilo.is_alive() \
                and hilo is not threading.current_thread():
            hilo.join(timeout=5)

    def _descartar_servicio(self, cuenta_id: str) -> None:
        """Para el programador y cierra la base de una cuenta."""
        with self._cerrojo:
            servicio = self._servicios.pop(cuenta_id, None)
        if servicio is not None:
            servicio.detener_programador()
            servicio.repo.cerrar()

    @contextlib.contextmanager
    def _cuenta_para_copia(self, cuenta: Cuenta):
        """Reserva la cuenta para copiarla (varias copias a la vez valen)."""
        if not self._esperar_arranque_programador(cuenta.id):
            raise ErrorServidor(
                "Se está arrancando el programador de tu cuenta: "
                "espera a que termine y vuelve a pedir la copia. "
                "No se ha tocado nada.",
                409,
            )
        with self._cerrojo_cuentas:
            if cuenta.id in self._cuentas_en_exclusiva or cuenta.id in self._cuentas_desactivando or cuenta.id in self._cuentas_arrancando:
                raise ErrorServidor(
                    "Se está restaurando, borrando o desactivando tu cuenta: "
                    "espera a que termine y vuelve a pedir la copia. "
                    "No se ha tocado nada.",
                    409,
                )
            self._copias_activas[cuenta.id] = self._copias_activas.get(cuenta.id, 0) + 1
        try:
            actual = self.cuenta_por_correo(cuenta.correo)
            if actual is None or actual.id != cuenta.id:
                # Copiar una cuenta ya borrada la recreaba zombi con
                # una base vacía (servicio_de crea carpeta y base).
                raise ErrorServidor(MENSAJE_ACCESO, 401)
            yield
        finally:
            with self._cerrojo_cuentas:
                quedan = self._copias_activas.get(cuenta.id, 1) - 1
                if quedan:
                    self._copias_activas[cuenta.id] = quedan
                else:
                    self._copias_activas.pop(cuenta.id, None)

    @contextlib.contextmanager
    def _cuenta_en_exclusiva(self, cuenta: Cuenta, que: str):
        """Reserva la cuenta en exclusiva para restaurar o borrarla.

        ``que`` es «restaurar» o «borrar», para el mensaje en llano si
        ya hay una copia, una restauración o un borrado en curso.
        """
        if not self._esperar_arranque_programador(cuenta.id):
            raise ErrorServidor(
                "Se está arrancando el programador de esa cuenta: "
                f"espera a que termine para {que}la. "
                "No se ha tocado nada.",
                409,
            )
        with self._cerrojo_cuentas:
            if cuenta.id in self._cuentas_arrancando:
                raise ErrorServidor(
                    "Se está arrancando el programador de esa "
                    f"cuenta: espera a que termine para {que}la. "
                    "No se ha tocado nada.",
                    409,
                )
            if cuenta.id in self._cuentas_en_exclusiva:
                raise ErrorServidor(
                    "Ya se está restaurando o borrando esa cuenta: espera a "
                    "que termine y vuelve a intentarlo. No se ha tocado nada.",
                    409,
                )
            if self._copias_activas.get(cuenta.id):
                raise ErrorServidor(
                    "Se está haciendo una copia de esa cuenta: espera a que "
                    f"termine para {que}la. No se ha tocado nada.",
                    409,
                )
            if self._cuentas_en_uso.get(cuenta.id):
                raise ErrorServidor(
                    "Tu cuenta está en uso o ejecutando algo: espera a que termine "
                    f"para {que}la. No se ha tocado nada.",
                    409,
                )
            servicio = self._servicios.get(cuenta.id)
            if servicio is not None and (
                getattr(servicio, "_ejecuciones_en_curso", None)
                or getattr(servicio, "_programador_revisando", False)
            ):
                raise ErrorServidor(
                    "Se está ejecutando una transformación: espera a que termine "
                    f"para {que} la cuenta. No se ha tocado nada.",
                    409,
                )
            if servicio is not None:
                cerrojo = getattr(servicio, "_cerrojo_estado_programador", None)
                if cerrojo is None:
                    servicio.suspendido = True
                else:
                    with cerrojo:
                        if getattr(servicio, "_programador_revisando", False):
                            raise ErrorServidor(
                                "Se está ejecutando una transformación: espera a "
                                f"que termine para {que} la cuenta. No se ha tocado nada.",
                                409,
                            )
                        servicio.suspendido = True
            self._cuentas_en_exclusiva.add(cuenta.id)
        try:
            yield
        finally:
            if servicio is not None and self._servicios.get(cuenta.id) is servicio:
                self._desuspender(servicio)
            with self._cerrojo_cuentas:
                self._cuentas_en_exclusiva.discard(cuenta.id)
