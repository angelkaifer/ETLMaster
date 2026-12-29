"""Revisión de programaciones que tocan y su programador.

Qué toca ahora, qué se omite y por qué, con cuota y turno
compartidos cuando hay cuentas.
"""

import contextlib
import threading
from dataclasses import replace
from datetime import UTC, datetime, timedelta

from etlmaster.dominio.programadas import EjecucionProgramada, Programacion
from etlmaster.programacion.programacion import proxima_ejecucion, texto_instante

from .comun import _nuevo_id, _PasadaCuentaDesactivada
from .resumenes import _alcance_completa


class _ProgramacionRevision:
    def ejecutar_programacion_ahora(self, proyecto_id: str, programacion_id: str) -> dict:
        """Prueba una programación ya, sin mover su próxima por horario.

        Corre en segundo plano como la ejecución manual y queda en el
        historial como prueba, para que la persona compruebe que
        funciona antes de fiarse del horario.

        Args:
            proyecto_id: id del proyecto activo.
            programacion_id: id de la programación.

        Returns:
            La programación con la prueba en curso en su historial.

        Raises:
            ValueError: si el proyecto ya se está ejecutando.
        """
        self._proyecto_o_error(proyecto_id)
        programacion = self._programacion_o_error(proyecto_id, programacion_id)
        if self.modo_servidor and not self._cuenta_activa_para_programador():
            raise ValueError(
                "Tu cuenta está desactivada en el servidor: la "
                "prueba no se ha ejecutado ni ha tocado nada. "
                "Pide a quien administra que la reactive.")
        ahora = self._ahora()
        # La prueba consta en curso ANTES de lanzar el hilo, como la
        # ejecución manual: si no, la respuesta volvía con el
        # historial vacío y una revisión por horario en ese hueco
        # chocaba con la prueba y quedaba «con error» en vez de
        # omitida con su motivo.
        with self._cerrojo_ejecucion:
            if proyecto_id in self._ejecuciones_en_curso:
                raise ValueError(
                    "Ya se está ejecutando la transformación de este "
                    "proyecto: espera a que termine para probar la "
                    "programación."
                )
            registro_en_curso = self._registro_en_curso(_alcance_completa())
            self._ejecuciones_en_curso[proyecto_id] = registro_en_curso
        try:
            vez = EjecucionProgramada(
                id=_nuevo_id(),
                programacion_id=programacion.id,
                proyecto_id=proyecto_id,
                origen="ahora",
                prevista_para=ahora,
                estado="en_curso",
                iniciada_en=ahora,
            )
        except Exception:
            # Sin vez no hay prueba: se retira el registro y se da
            # de baja su id, sin bloquear el proyecto.
            with self._cerrojo_ejecucion:
                if self._ejecuciones_en_curso.get(proyecto_id) is registro_en_curso:
                    self._ejecuciones_en_curso.pop(proyecto_id, None)
            self._baja_ejecucion_propia(registro_en_curso)
            raise
        # Prueba propia en curso en esta ventana, dada de
        # alta por su id antes de guardarla; un relevo no la
        # cierra como interrumpida, y una huérfana del mismo
        # proyecto con otro id sí se cierra.
        self._alta_vez_propia(vez.id)

        def trabajar() -> None:
            try:
                self._ejecutar_programacion(
                    programacion,
                    ahora,
                    "ahora",
                    vez_previa=vez,
                    registro_previo=registro_en_curso,
                )
            except _PasadaCuentaDesactivada:
                # Desactivada esperando turno: la prueba
                # consta omitida con su motivo, no en curso para
                # siempre ni ejecutada a ciegas.
                cerrada = replace(
                    vez, estado="omitida", terminada_en=self._ahora(),
                    error="\n".join([
                        "No se ejecutó: la cuenta se desactivó en "
                        "el servidor mientras la prueba esperaba "
                        "su turno y una cuenta desactivada no "
                        "ejecuta pasadas.",
                        "No se ha traído ninguna fuente ni se ha "
                        "ejecutado nada en esta vez.",
                        self._texto_ultima_pasada_buena(proyecto_id),
                    ]))
                with contextlib.suppress(Exception):
                    self.repo.guardar_ejecucion_programada(cerrada)
                    self._registrar_pasada_en_registro(
                        programacion, cerrada,
                        "Prueba de programación omitida: la cuenta "
                        "se desactivó en el servidor esperando "
                        "turno.")
            finally:
                # Red de seguridad: pase lo que pase en el hilo, el
                # proyecto no queda bloqueado como «en curso» y los
                # ids propios se dan de baja.
                self._baja_vez_propia(vez.id)
                with self._cerrojo_ejecucion:
                    if self._ejecuciones_en_curso.get(proyecto_id) is registro_en_curso:
                        self._ejecuciones_en_curso.pop(proyecto_id, None)
                self._baja_ejecucion_propia(registro_en_curso)

        hilo = threading.Thread(
            target=trabajar, name=f"programacion-{programacion_id}", daemon=True
        )
        try:
            self.repo.guardar_ejecucion_programada(vez)
            hilo.start()
        except Exception:
            # Si guardar la vez o arrancar el hilo falla, el proyecto
            # no queda bloqueado como «en curso» para siempre ni la
            # vez abierta: se libera y se cierra con error.
            self._baja_vez_propia(vez.id)
            with self._cerrojo_ejecucion:
                if self._ejecuciones_en_curso.get(proyecto_id) is registro_en_curso:
                    self._ejecuciones_en_curso.pop(proyecto_id, None)
            self._baja_ejecucion_propia(registro_en_curso)
            vez_cerrada = replace(
                vez,
                estado="con_error",
                terminada_en=self._ahora(),
                error="\n".join([
                    "No se ha podido arrancar la prueba de la programación.",
                    "No se ha traído ninguna fuente ni se ha ejecutado "
                    "nada en esta vez.",
                    "Foto de cierre y avisos: no se han comprobado en "
                    "esta pasada fallida, para no crear una foto con "
                    "cifras viejas ni evaluar avisos como si hubiera "
                    "dato nuevo.",
                    self._texto_ultima_pasada_buena(proyecto_id),
                ]),
            )
            with contextlib.suppress(Exception):
                self.repo.guardar_ejecucion_programada(vez_cerrada)
                self._registrar_pasada_en_registro(
                    programacion, vez_cerrada,
                    "Pasada programada no se ha podido arrancar "
                    "en la prueba; no se ha traído "
                    "ni ejecutado nada.")
            raise ValueError(
                "No se ha podido arrancar la prueba de la programación; "
                "el proyecto no queda bloqueado. Inténtalo de nuevo."
            ) from None
        return self._programacion_dict(programacion)

    def _veces_que_tocaba(
        self, programacion: Programacion, prevista: datetime, ahora: datetime
    ) -> int:
        """Cuántas veces tocaba entre la prevista y ahora, con tope."""
        veces = 1
        siguiente = prevista
        while veces < 10_000:
            siguiente = proxima_ejecucion(programacion.horario, siguiente, self._zona_programar())
            if siguiente > ahora:
                break
            veces += 1
        return veces

    def _comprobar_cuota_pasada(self, bytes_extra: int, contexto: str) -> None:
        """Cuota de la cuenta antes de gastar, con su mensaje.

        En servidor la pasada comprueba la cuota antes de traer
        (si ya está llena no se trae nada para tirarlo después),
        antes de registrar las cargas traídas y antes de dejar el
        archivo destino: ningún archivo fechado nuevo crece la
        cuenta por encima de su cuota en silencio. Sin gestor
        (local o tests antiguos) vale la comprobación de carga de
        siempre. ``contexto`` es «pasada», «carga» o «destino» y
        solo cambia el texto en llano de lo que no se ha hecho.
        """
        comprobar = getattr(self, "comprobar_cuota_pasada", None)
        if comprobar is not None:
            comprobar(max(0, int(bytes_extra)), contexto)
        elif self.comprobar_cuota_carga is not None:
            self.comprobar_cuota_carga(max(0, int(bytes_extra)))

    @contextlib.contextmanager
    def _turno_pasada(self):
        """Turno de pasada en servidor: cuenta y servidor.

        Una pasada a la vez por cuenta y, entre todas las cuentas,
        como mucho las simultáneas declaradas por quien administra
muchas cuentas a la misma hora esperan
        turno en vez de picar a la vez; esperar turno no omite la
        pasada, solo puede empezarla más tarde, y así se declara
        en «6 · Programar». En local no hay turno que esperar.
        Al llegar el turno se revalida que la cuenta sigue activa:
        desactivarla mientras esperaba para la pasada antes de
        traer nada.
        """
        if not self.modo_servidor:
            yield
            return
        with self._cerrojo_pasada_cuenta:
            turno = getattr(self, "turno_pasada_servidor", None)
            if turno is None:
                if not self._cuenta_activa_para_programador():
                    raise _PasadaCuentaDesactivada()
                yield
                return
            with turno():
                if not self._cuenta_activa_para_programador():
                    raise _PasadaCuentaDesactivada()
                yield

    def _cuenta_activa_para_programador(self) -> bool:
        """Si la cuenta sigue activa en la base de cuentas (servidor).

        En local no hay cuenta y siempre vale. Si la comprobación
        falla (base de cuentas ilegible), no se ejecuta nada en esta
        revisión y la siguiente lo reintenta: ejecutar a ciegas una
        cuenta quizá desactivada es peor que esperar unos segundos.
        """
        comprobar = getattr(self, "comprobar_cuenta_activa", None)
        if comprobar is None:
            return True
        try:
            return bool(comprobar())
        except Exception:
            return False

    def revisar_programaciones(
        self, ahora: datetime | None = None, *, al_arrancar: bool = False
    ) -> list[dict]:
        # Exclusión con restaurar/desactivar: marcar «revisando» y
        # mirar «suspendido» es atómico; quien restaura/desactiva
        # comprueba «revisando» y suspende con el mismo cerrojo, así
        # no hay hueco entre comprobar y arrancar una ejecución.
        with self._cerrojo_estado_programador:
            if getattr(self, "suspendido", False) or self._programador_revisando:
                return []
            self._programador_revisando = True
            self._revision_terminada.clear()
        try:
            return self._revisar_programaciones(ahora, al_arrancar=al_arrancar)
        finally:
            with self._cerrojo_estado_programador:
                self._programador_revisando = False
            self._revision_terminada.set()

    def _revisar_programaciones(
        self, ahora: datetime | None = None, *, al_arrancar: bool = False
    ) -> list[dict]:
        """Ejecuta lo que toca ahora; al arrancar, apunta lo omitido.

        Con el programador en marcha (aplicación abierta o segundo
        plano local; en servidor, el de la cuenta) se llama aquí cada
        pocos segundos y lo vencido se ejecuta. En la primera
        revisión tras arrancar, lo que venció hace más de dos minutos
        (nadie corría) no se ejecuta de golpe: queda
        omitido en el historial con su motivo y la próxima vez se
        recalcula. Dos minutos de margen cubren un reinicio rápido.

        Args:
            ahora: instante de la revisión; por defecto, el reloj.
            al_arrancar: True solo en la primera revisión del proceso.

        Returns:
            Las veces cerradas en esta revisión, en llano.
        """
        if getattr(self, "suspendido", False):
            return []
        if not self._cuenta_activa_para_programador():
            return []
        ahora = ahora or self._ahora()
        if ahora.tzinfo is None:
            ahora = ahora.replace(tzinfo=UTC)
        cerradas: list[dict] = []
        # dos programaciones del mismo proyecto que
        # tocan en la misma revisión no traen dos veces.
        proyectos_ya_pasados: set[str] = set()
        if not hasattr(self.repo, "listar_programaciones_activas"):
            return cerradas
        try:
            activas = self.repo.listar_programaciones_activas()
        except Exception:
            # Revisión robusta: si el listado de activas falla (una
            # fila corrupta en otra implementación del repo, la BD
            # ocupada…), esta pasada no tumba nada y la siguiente lo
            # reintenta; ninguna próxima vez se mueve por esto.
            return cerradas
        for programacion in activas:
            if getattr(self, "suspendido", False):
                break
            # La lista es una foto del principio de la revisión: si
            # mientras se ejecutaba otra la persona pausó, borró o
            # editó esta, manda lo que hizo ella y no se ejecuta la
            # versión de la foto. Si releerla falla, se salta esta y
            # las demás siguen su revisión.
            try:
                vigente = next(
                    (
                        guardada
                        for guardada in self.repo.listar_programaciones(
                            programacion.proyecto_id)
                        if guardada.id == programacion.id
                    ),
                    None,
                )
            except Exception:
                continue
            if vigente is None or not vigente.activa:
                continue
            if (vigente.nombre, vigente.horario, vigente.proxima_en,
                    vigente.destino, vigente.destino_version) != (
                programacion.nombre,
                programacion.horario,
                programacion.proxima_en,
                programacion.destino,
                programacion.destino_version,
            ):
                continue
            # Revalidar también entre programaciones: desactivar la
            # cuenta (panel o CLI en otro proceso) mientras se
            # ejecutaba la anterior para las siguientes, sin tocar su
            # próxima vez ni inventar historial. Al reactivarla, la
            # revisión siguiente vuelve a ejecutar lo que toque.
            if not self._cuenta_activa_para_programador():
                break
            programacion = vigente
            prevista = programacion.proxima_en
            vez_cerrada = False
            try:
                if prevista is None:
                    # Activa sin próxima (dato antiguo o editado a mano):
                    # se le calcula la primera futura, sin ejecutar nada.
                    self.repo.guardar_programacion(
                        Programacion(
                            id=programacion.id,
                            proyecto_id=programacion.proyecto_id,
                            nombre=programacion.nombre,
                            horario=programacion.horario,
                            activa=True,
                            creada_en=programacion.creada_en,
                            proxima_en=proxima_ejecucion(
                                programacion.horario, ahora, self._zona_programar()
                            ),
                            ultima_en=programacion.ultima_en,
                            destino=programacion.destino,
                            destino_version=programacion.destino_version,
                        )
                    )
                    continue
                if prevista > ahora:
                    continue
                veces = self._veces_que_tocaba(programacion, prevista, ahora)
                if al_arrancar and prevista < ahora - timedelta(minutes=2):
                    nota_veces = (
                        f" Tocaba {veces} veces en ese tiempo y ninguna se ha ejecutado de golpe."
                        if veces > 1
                        else ""
                    )
                    vez = EjecucionProgramada(
                        id=_nuevo_id(),
                        programacion_id=programacion.id,
                        proyecto_id=programacion.proyecto_id,
                        origen="programada",
                        prevista_para=prevista,
                        estado="omitida",
                        error="\n".join([
                            "No se ejecutó: tocaba el "
                            f"{texto_instante(prevista, self._zona_programar())} y ETLMaster "
                            "no estaba en marcha. "
                            + (
                                "En el servidor solo se ejecuta con "
                                "el servidor en marcha y la cuenta "
                                "activa: si el servidor o su equipo "
                                "estaban parados, la vez queda "
                                "omitida declarada y no se ejecuta "
                                "de golpe al volver."
                                if self.modo_servidor else
                                "Solo se ejecuta con la aplicación "
                                "abierta o con el programador en "
                                "segundo plano en marcha en este "
                                "equipo, y no estaba en marcha "
                                "ninguno de los dos.")
                            + nota_veces,
                            "No se ha traído ninguna fuente ni se ha "
                            "ejecutado nada en esta vez.",
                            "Foto de cierre y avisos: no se han "
                            "comprobado en esta vez omitida, para no "
                            "crear una foto con cifras viejas ni "
                            "evaluar avisos como si hubiera dato "
                            "nuevo; se comprobarán en la próxima "
                            "pasada buena o al entrar en el Dashboard.",
                            self._texto_ultima_pasada_buena(
                                programacion.proyecto_id),
                        ]),
                    )
                    paso_destino = self._paso_destino_no_entregado(
                        programacion)
                    if paso_destino:
                        vez = replace(
                            vez,
                            error=(vez.error or "") + "\n" + paso_destino)
                    self.repo.guardar_ejecucion_programada(vez)
                    self._registrar_pasada_en_registro(
                        programacion, vez,
                        "Pasada programada omitida: ETLMaster no "
                        "estaba en marcha a su "
                        "hora y no se ha ejecutado de golpe al volver.")
                    vez_cerrada = True
                    cerradas.append(self._ejecucion_programada_dict(vez))
                elif programacion.proyecto_id in proyectos_ya_pasados or \
                        self._otra_pasada_misma_prevista(
                            programacion, prevista):
                    vez = EjecucionProgramada(
                        id=_nuevo_id(),
                        programacion_id=programacion.id,
                        proyecto_id=programacion.proyecto_id,
                        origen="programada",
                        prevista_para=prevista,
                        estado="omitida",
                        error="\n".join([
                            "No se ejecutó: otra programación del "
                            "mismo proyecto ya consta para esta "
                            "misma hora prevista y no se trae dos "
                            "veces lo mismo, aunque se revisen por "
                            "separado. La próxima vez por horario "
                            "sigue en pie.",
                            "No se ha traído ninguna fuente ni se ha "
                            "ejecutado nada en esta vez.",
                            "Foto de cierre y avisos: no se han "
                            "comprobado en esta vez omitida; ya los "
                            "comprobó la pasada de la otra "
                            "programación si terminó bien.",
                            self._texto_ultima_pasada_buena(
                                programacion.proyecto_id),
                        ]),
                    )
                    paso_destino = self._paso_destino_no_entregado(
                        programacion)
                    if paso_destino:
                        vez = replace(
                            vez,
                            error=(vez.error or "") + "\n" + paso_destino)
                    self.repo.guardar_ejecucion_programada(vez)
                    self._registrar_pasada_en_registro(
                        programacion, vez,
                        "Pasada programada omitida: otra "
                        "programación del mismo proyecto ya consta "
                        "para esta misma hora prevista y no se "
                        "trae dos veces.")
                    vez_cerrada = True
                    cerradas.append(self._ejecucion_programada_dict(vez))
                else:
                    vez = self._ejecutar_programacion(programacion, prevista, "programada")
                    proyectos_ya_pasados.add(programacion.proyecto_id)
                    if veces > 1 and vez.estado in ("terminada", "terminada_con_errores"):
                        # Se ejecuta una vez, no N de golpe: las demás
                        # veces constan como omitidas en el resumen.
                        vez = EjecucionProgramada(
                            id=vez.id,
                            programacion_id=vez.programacion_id,
                            proyecto_id=vez.proyecto_id,
                            origen=vez.origen,
                            prevista_para=vez.prevista_para,
                            estado=vez.estado,
                            iniciada_en=vez.iniciada_en,
                            terminada_en=vez.terminada_en,
                            resumen=(
                                f"{vez.resumen} Tocaba {veces} veces desde la "
                                "última revisión: se ha ejecutado una y las "
                                "demás han quedado omitidas."
                            ).strip(),
                            error=vez.error,
                            destino_archivo=vez.destino_archivo,
                            destino_error=vez.destino_error,
                        )
                        self.repo.guardar_ejecucion_programada(vez)
                    vez_cerrada = True
                    cerradas.append(self._ejecucion_programada_dict(vez))
                self._guardar_programacion_tras_tocar(programacion, prevista, ahora)
            except _PasadaCuentaDesactivada:
                # Desactivada esperando turno. No se avanza
                # la próxima vez ni se inventa historial: al
                # reactivarla, la revisión siguiente ejecuta si
                # toca o declara la omitida con la verdad de
                # entonces. Las demás de esta cuenta tampoco corren.
                break
            except Exception:
                # Un fallo inesperado en una programación no puede
                # tumbar la revisión ni dejar sin ejecutar a las demás
                # en cada pasada: consta con error, avanza su próxima
                # vez y se sigue con la siguiente.
                # Si la vez ya se cerró y guardó, un fallo después
                # (p. ej. al avanzar la próxima) no inventa otra vez
                # «con_error» falsa para la misma prevista.
                if prevista is not None and prevista <= ahora and not vez_cerrada:
                    with contextlib.suppress(Exception):
                        vez = EjecucionProgramada(
                            id=_nuevo_id(),
                            programacion_id=programacion.id,
                            proyecto_id=programacion.proyecto_id,
                            origen="programada",
                            prevista_para=prevista,
                            estado="con_error",
                            terminada_en=ahora,
                            error="\n".join([
                                "Algo ha fallado al revisar esta "
                                "programación y esta vez no se ha "
                                "ejecutado. La próxima vez por horario "
                                "sigue en pie.",
                                "Foto de cierre y avisos: no se han "
                                "comprobado en esta pasada fallida, "
                                "para no crear una foto con cifras "
                                "viejas ni evaluar avisos como si "
                                "hubiera dato nuevo.",
                                self._texto_ultima_pasada_buena(
                                    programacion.proyecto_id),
                                *([self._paso_destino_no_entregado(
                                    programacion)]
                                  if self._paso_destino_no_entregado(
                                      programacion) else []),
                            ]),
                        )
                        self.repo.guardar_ejecucion_programada(vez)
                        self._registrar_pasada_en_registro(
                            programacion, vez,
                            "Pasada programada no se ha podido "
                            "ejecutar al revisarla; la "
                            "próxima vez por horario sigue en pie.")
                        cerradas.append(self._ejecucion_programada_dict(vez))
                    with contextlib.suppress(Exception):
                        self._guardar_programacion_tras_tocar(programacion, prevista, ahora)
        return cerradas

    def iniciar_programador(self, intervalo_segundos: float = 20.0) -> None:
        """Arranca el hilo que revisa si toca alguna programación.

        Lo llama el arranque de la aplicación (CLI), no los tests:
        mientras el proceso vive, cada pocos segundos se ejecuta lo
        que toque. Al parar el proceso, deja de ejecutarse, y eso es
        exactamente el límite que declara la pestaña.

        Args:
            intervalo_segundos: cada cuánto se revisa.
        """
        with self._cerrojo_programador:
            if self._hilo_programador is not None and self._hilo_programador.is_alive():
                return
            self._detener_programador.clear()

            def bucle() -> None:
                primera = True
                while not self._detener_programador.is_set():
                    # Una revisión que falla no tumba la aplicación:
                    # la siguiente lo reintenta y cada vez que toca
                    # queda en su historial.
                    with contextlib.suppress(Exception):
                        self.revisar_programaciones(al_arrancar=primera)
                    primera = False
                    self._detener_programador.wait(intervalo_segundos)

            self._hilo_programador = threading.Thread(
                target=bucle, name="programador-etlmaster", daemon=True
            )
            self._hilo_programador.start()

    def detener_programador(self, timeout: float | None = 5) -> None:
        """Para el hilo programador (cierre ordenado y tests).

        Args:
            timeout: segundos de espera al hilo; el cierre ordenado
                del proceso en segundo plano pasa None para esperar a
                que la pasada en curso termine entera antes de salir
sin cortarla a mitad. La pasada tiene su tope
                de duración declarado, así que la espera está acotada
                en la práctica.
        """
        self._detener_programador.set()
        hilo = self._hilo_programador
        if hilo is not None and hilo.is_alive() and hilo is not threading.current_thread():
            hilo.join(timeout=timeout)
