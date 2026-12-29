"""La pasada programada por dentro, paso a paso.

Traer, ejecutar, entregar y avisar como una sola pasada:
completa o declarada, nunca a medias en silencio.
"""

import contextlib
import json
import threading
from copy import deepcopy
from dataclasses import replace
from datetime import datetime
from pathlib import Path

from etlmaster.datos.esquema import MENSAJE_SIN_ESPACIO, es_error_espacio
from etlmaster.dominio.dominio import Fuente
from etlmaster.dominio.programadas import EjecucionProgramada, Programacion
from etlmaster.programacion.programacion import texto_instante

from .comun import _firma_flujo, _nuevo_id, _PasadaNoImportada, _PasadaOmitidaPersona
from .resumenes import _alcance_completa


class _ProgramacionPasada:
    def _ejecutar_programacion_interna(
        self,
        programacion: Programacion,
        prevista: datetime,
        origen: str,
        *,
        vez_previa: EjecucionProgramada | None = None,
        registro_previo: dict | None = None,
        _titular: dict | None = None,
    ) -> EjecucionProgramada:
        """Trae todo, ejecuta una vez y deja el resultado en el historial.

        Primero trae en memoria todas las fuentes
        necesarias; si cualquiera falla o no se puede traer sola, no
        registra ninguna carga nueva, no ejecuta, no pisa las
        últimas cifras y la vez queda con_error en llano, con aviso
        en el proyecto y notificación del sistema best-effort. Si
        todo llega, registra las cargas reutilizando
        ``_registrar_carga_conectada`` y reutiliza
        ``ejecutar_transformacion`` tal cual: misma ejecución
        completa que la manual, sin enviar nada fuera. Si el
        proyecto ya se está ejecutando o está archivado, la vez
        queda omitida con su motivo en llano.

        Args:
            programacion: programación que toca o se prueba.
            prevista: instante en que tocaba (o ahora, en la prueba).
            origen: programada o ahora.

        Returns:
            La vez del historial ya cerrada con su resultado.
        """
        proyecto = self.repo.obtener_proyecto(programacion.proyecto_id)
        motivo_omitida = None
        if proyecto is None or proyecto.eliminado_en is not None:
            motivo_omitida = (
                "No se ejecutó: el proyecto está en la papelera. "
                "Restáuralo desde «1 · Proyectos» si quieres que vuelva "
                "a ejecutarse."
            )
        elif proyecto.archivado:
            motivo_omitida = (
                "No se ejecutó: el proyecto está archivado. "
                "Desarchívalo desde «1 · Proyectos» si quieres que "
                "vuelva a ejecutarse."
            )
        elif registro_previo is None and programacion.proyecto_id in self._ejecuciones_en_curso:
            motivo_omitida = (
                "No se ejecutó: el proyecto ya se estaba ejecutando en "
                "ese momento y manda la persona, sin pisar su "
                "ejecución ni su edición. La próxima vez por horario "
                "sigue en pie."
            )
        elif programacion.proyecto_id in self._actualizaciones_en_curso:
            motivo_omitida = (
                "No se ejecutó: se estaban actualizando las fuentes "
                "de una salida en ese momento y manda la persona, sin "
                "pisar su actualización ni su edición. La próxima vez "
                "por horario sigue en pie."
            )
        # La pasada consta en curso desde antes de traer: así
        # nadie ejecuta ni actualiza a mano con datos a medias
        # mientras llegan las fuentes, y el registro se libera al
        # cerrar la vez pase lo que pase.
        registro_propio = None
        if motivo_omitida is None and registro_previo is None:
            with self._cerrojo_ejecucion:
                if programacion.proyecto_id in self._ejecuciones_en_curso:
                    motivo_omitida = (
                        "No se ejecutó: el proyecto ya se estaba "
                        "ejecutando en ese momento. La próxima vez por "
                        "horario sigue en pie."
                    )
                else:
                    registro_propio = self._registro_en_curso(_alcance_completa())
                    if _titular is not None:
                        _titular["registro_propio"] = registro_propio
                    registro_propio["resumen"] = (
                        "Pasada programada: trayendo las fuentes "
                        "necesarias del proyecto…"
                    )
                    self._ejecuciones_en_curso[programacion.proyecto_id] = (
                        registro_propio
                    )
        if motivo_omitida is not None:
            # Si la prueba ya constaba en curso (vez_previa), se cierra
            # ESA vez como omitida, no se crea otra: crear una nueva
            # dejaba la primera en_curso para siempre. Y el registro
            # en curso que reservó ejecutar_programacion_ahora se
            # libera aquí, porque ejecutar_transformacion (que es
            # quien lo libera en el camino normal) no llega a correr;
            # sin esto el proyecto quedaba bloqueado tras desarchivar.
            if registro_previo is not None:
                with self._cerrojo_ejecucion:
                    if self._ejecuciones_en_curso.get(programacion.proyecto_id) is registro_previo:
                        self._ejecuciones_en_curso.pop(programacion.proyecto_id, None)
                self._baja_ejecucion_propia(registro_previo)
            if vez_previa is not None and _titular is not None:
                _titular["vez_id"] = vez_previa.id
            vez = EjecucionProgramada(
                id=vez_previa.id if vez_previa is not None else _nuevo_id(),
                programacion_id=programacion.id,
                proyecto_id=programacion.proyecto_id,
                origen=origen,
                prevista_para=prevista,
                estado="omitida",
                error="\n".join([
                    motivo_omitida,
                    "No se ha traído ninguna fuente ni se ha ejecutado "
                    "nada en esta vez.",
                    "Foto de cierre y avisos: no se han comprobado en "
                    "esta vez omitida, para no crear una foto con "
                    "cifras viejas ni evaluar avisos como si hubiera "
                    "dato nuevo; se comprobarán en la próxima pasada "
                    "buena o al entrar en el Dashboard.",
                    self._texto_ultima_pasada_buena(programacion.proyecto_id),
                ]),
            )
            paso_destino = self._paso_destino_no_entregado(programacion)
            if paso_destino:
                vez = replace(
                    vez, error=(vez.error or "") + "\n" + paso_destino)
            self.repo.guardar_ejecucion_programada(vez)
            self._registrar_pasada_en_registro(
                programacion, vez,
                "Pasada programada omitida: "
                "no se ha traído ni ejecutado nada; el motivo queda "
                "en el historial de «6 · Programar»."
                + (" No se ha dejado ningún archivo nuevo en la "
                   "carpeta destino en esta vez."
                   if paso_destino else ""))
            return vez
        vez = vez_previa or EjecucionProgramada(
            id=_nuevo_id(),
            programacion_id=programacion.id,
            proyecto_id=programacion.proyecto_id,
            origen=origen,
            prevista_para=prevista,
            estado="en_curso",
            iniciada_en=self._ahora(),
        )
        # Esta vez concreta la está ejecutando este proceso;
        # se da de alta por su id ANTES de guardarla «en_curso»,
        # para que un relevo en esta misma ventana no la cierre
        # como interrumpida ni en ese hueco. Una vez huérfana del
        # mismo proyecto, con otro id, sí se cierra en el relevo.
        if _titular is not None:
            _titular["vez_id"] = vez.id
        self._alta_vez_propia(vez.id)
        if vez_previa is None:
            self.repo.guardar_ejecucion_programada(vez)
        lineas_traidas: list[str] = []
        # Tope de duración declarado desde que la pasada
        # empieza a traer; firma del flujo guardado al empezar,
        # para que una edición guardada por la persona mientras
        # se trae mande y la pasada se omita sin pisarla. Los
        # cambios sin guardar de su sesión no viven en el
        # servidor: la pasada usa lo guardado y no los toca.
        plazo_pasada = (
            self._reloj_monotonico()
            + self.duracion_maxima_pasada_segundos)
        try:
            firma_flujo_inicio = _firma_flujo(
                *self.repo.cargar_flujo(programacion.proyecto_id))
        except Exception:
            firma_flujo_inicio = None
        tope_detenida = {"alcanzado": False}
        # Verdad de la pasada para historial y registro: qué
        # cargas quedaron vigentes, cuáles se retiraron y si la
        # persona mandó durante la ejecución ya empezada.
        cargas_registradas = False
        cargas_retiradas = False
        persona_durante_ejecucion = False
        # Qué falló por dentro en la pasada buena: la línea de
        # registro no afirma foto ni avisos
        # comprobados si su comprobación falló por dentro.
        foto_fallo_interno = False
        foto_sin_panel = False
        avisos_fallo_interno = False
        # Dónde quedó el archivo destino o por qué no se dejó.
        destino_archivo: str | None = None
        destino_error: str | None = None

        def _edicion_guardada() -> bool:
            if firma_flujo_inicio is None:
                return False
            try:
                return _firma_flujo(
                    *self.repo.cargar_flujo(
                        programacion.proyecto_id)) != firma_flujo_inicio
            except Exception:
                return False

        def _motivo_persona(fase: str) -> str | None:
            """Omitida si la persona mandó en esta fase, o ``None``."""
            if programacion.proyecto_id in \
                    self._actualizaciones_en_curso:
                return (
                    f"No se ejecutó: mientras {fase} empezó una "
                    "actualización de la persona y manda ella; "
                    "no se ha pisado su edición. La próxima vez "
                    "por horario sigue en pie.")
            if _edicion_guardada():
                return (
                    f"No se ejecutó: mientras {fase} guardaste un "
                    "cambio en el lienzo y manda tu edición; no "
                    "se ha pisado tu cambio. La próxima vez por "
                    "horario sigue en pie.")
            return None

        try:
            # Cuota ya llena en servidor = no traer nada para
            # tirarlo después; la vez queda con_error en llano y
            # las últimas cifras intactas, como cualquier fallo.
            if self.modo_servidor:
                self._comprobar_cuota_pasada(1, "pasada")
            # Completa o nada: traer todo en memoria primero.
            traidas, fallos, reintentos = self._traer_fuentes_pasada(
                programacion.proyecto_id, plazo=plazo_pasada)
            lineas_traidas.extend(reintentos)
            if fallos:
                # El reintento consta también en la fallida.
                raise _PasadaNoImportada(fallos, reintentos)
            motivo_persona = _motivo_persona("se traían las fuentes")
            if motivo_persona is not None:
                raise _PasadaOmitidaPersona(
                    motivo_persona.replace(
                        "no se ha pisado",
                        "no se ha registrado ninguna carga de esta "
                        "pasada ni se ha pisado", 1))
            if self._reloj_monotonico() >= plazo_pasada:
                raise ValueError(
                    "No se ha ejecutado ni se han pisado las últimas "
                    "cifras: traer las fuentes alcanzó el tope de "
                    "duración declarado de la pasada ("
                    + self._texto_segundos_pasada(
                        self.duracion_maxima_pasada_segundos)
                    + ") y se detuvo entre fuentes, antes de registrar "
                    "ninguna carga nueva. El resultado anterior se "
                    "conserva y la próxima vez por horario sigue en "
                    "pie.")
            if traidas:
                estimado = sum(
                    len(json.dumps(filas, ensure_ascii=False, default=str).encode("utf-8"))
                    for _fuente, _columnas, filas, _detalle in traidas
                )
                self._comprobar_cuota_pasada(estimado, "carga")
            # Atomicidad del registro (p4 y
            # ): si guardar una carga falla a mitad, si la
            # persona edita mientras se registra o si el tope se
            # alcanza registrando, se compensa lo ya registrado
            # —se retira su carga nueva y se restaura la fuente
            # tal cual estaba— para que ninguna renovada quede
            # vigente mezclada con viejas ni con el resultado
            # anterior. La purga por retención va diferida hasta
            # después de ejecutar, para no perder la carga
            # anterior vigente si hay que compensar.
            compensables: list[tuple[Fuente, set]] = []
            parada_registro: tuple[str, str] | None = None
            try:
                for fuente, columnas, filas, detalle_nuevo in traidas:
                    motivo_persona = _motivo_persona(
                        "se registraban las cargas")
                    if motivo_persona is not None:
                        parada_registro = ("omitida", motivo_persona)
                        break
                    if self._reloj_monotonico() >= plazo_pasada:
                        parada_registro = ("tope", "")
                        break
                    original = deepcopy(fuente)
                    ids_antes = {
                        carga.id
                        for carga in self.repo.listar_cargas(fuente.id)
                    }
                    compensables.append((original, ids_antes))
                    with self._cerrojo:
                        resultado_carga = self._registrar_carga_conectada(
                            programacion.proyecto_id, fuente, columnas, filas,
                            detalle_nuevo,
                            sin_registrar_si_identica=True,
                            diferir_purga=True,
                        )
                    if resultado_carga.get("registrada", True):
                        cargas_registradas = True
                    lineas_traidas.append(
                        self._texto_fuente_actualizada(fuente.nombre, resultado_carga)
                    )
                    motivo_persona = _motivo_persona(
                        "se registraban las cargas")
                    if motivo_persona is not None:
                        parada_registro = ("omitida", motivo_persona)
                        break
                    if self._reloj_monotonico() >= plazo_pasada:
                        parada_registro = ("tope", "")
                        break
            except Exception as fallo_registro:
                no_compensadas = self._compensar_cargas_pasada(
                    compensables)
                cargas_retiradas = not no_compensadas
                if cargas_retiradas:
                    cargas_registradas = False
                motivo_registro = (
                    MENSAJE_SIN_ESPACIO
                    if es_error_espacio(fallo_registro)
                    else str(fallo_registro)
                    if isinstance(fallo_registro, ValueError)
                    else "algo ha fallado al guardar una carga nueva"
                )
                raise ValueError(
                    "No se ha ejecutado ni se han pisado las últimas "
                    "cifras: todas las fuentes llegaron, pero "
                    + motivo_registro
                    + (
                        " No se ha podido retirar alguna carga nueva "
                        "de esta pasada: revisa el historial de "
                        "cargas antes de ejecutar a mano, porque "
                        "podría quedar una fuente renovada mezclada "
                        "con las de antes."
                        if no_compensadas
                        else " Se ha retirado cualquier carga nueva "
                        "de esta pasada y cada fuente sigue con su "
                        "carga de antes: ninguna renovada queda "
                        "vigente mezclada con las viejas."
                    )
                ) from None
            if parada_registro is None:
                # Última puerta antes de ejecutar (sin fuentes que
                # registrar también manda la persona y el tope).
                motivo_persona = _motivo_persona(
                    "se registraban las cargas")
                if motivo_persona is not None:
                    parada_registro = ("omitida", motivo_persona)
                elif self._reloj_monotonico() >= plazo_pasada:
                    parada_registro = ("tope", "")
            if parada_registro is not None:
                no_compensadas = self._compensar_cargas_pasada(
                    compensables)
                cargas_retiradas = not no_compensadas
                if cargas_retiradas:
                    cargas_registradas = False
                retirada = (
                    " No se ha podido retirar alguna carga nueva "
                    "de esta pasada: revisa el historial de cargas "
                    "antes de ejecutar a mano, porque podría quedar "
                    "una fuente renovada mezclada con las de antes."
                    if no_compensadas else
                    " Se ha retirado cualquier carga nueva de esta "
                    "pasada y cada fuente sigue con su carga de "
                    "antes: ninguna renovada queda vigente mezclada "
                    "con las viejas ni con el resultado anterior.")
                if parada_registro[0] == "omitida":
                    raise _PasadaOmitidaPersona(
                        parada_registro[1] + retirada)
                raise ValueError(
                    "No se ha ejecutado ni se han pisado las últimas "
                    "cifras: la pasada alcanzó su tope de duración "
                    "declarado ("
                    + self._texto_segundos_pasada(
                        self.duracion_maxima_pasada_segundos)
                    + ") registrando las cargas o antes de empezar "
                    "la ejecución, y se detuvo entre registros, sin "
                    "empezar la ejecución a medias." + retirada
                    + " El resultado anterior se conserva y la "
                    "próxima vez por horario sigue en pie.")
            if not traidas:
                lineas_traidas.append(
                    "Sin fuentes que traer en este proyecto: se "
                    "recalcula con los datos ya cargados."
                )
            # Tope durante la ejecución: detención entre pasos con
            # la señal de siempre; el paso en curso termina y los
            # que faltan conservan su resultado anterior.
            registro_vivo = registro_previo or registro_propio
            temporizador = None
            if registro_vivo is not None:
                def _detener_por_tope() -> None:
                    tope_detenida["alcanzado"] = True
                    registro_vivo["detener"].set()
                    registro_vivo["resumen"] = (
                        "Tope de duración de la pasada alcanzado: "
                        "deteniendo entre pasos…")

                temporizador = threading.Timer(
                    max(0.0, plazo_pasada - self._reloj_monotonico()),
                    _detener_por_tope)
                temporizador.daemon = True
                temporizador.start()
            try:
                resultado = self.ejecutar_transformacion(
                    programacion.proyecto_id,
                    _registro_previo=registro_previo or registro_propio,
                    _desde_programacion=True,
                )
            finally:
                if temporizador is not None:
                    temporizador.cancel()
            # Purga diferida: solo con la ejecución ya cerrada, la
            # retención puede borrar cargas viejas sin romper la
            # compensación de arriba.
            for fuente, _columnas, _filas, _detalle in traidas:
                with contextlib.suppress(Exception):
                    self._purgar_cargas_antiguas(fuente.id)
            # Edición guardada durante la ejecución ya empezada:
            # no se pisa y queda declarada; las cifras de esta
            # pasada son del flujo anterior y tu cambio mandará
            # en la próxima ejecución o pasada.
            persona_durante_ejecucion = (
                _edicion_guardada()
                or programacion.proyecto_id
                in self._actualizaciones_en_curso)
        except _PasadaOmitidaPersona as omitida_persona:
            cerrada = EjecucionProgramada(
                id=vez.id,
                programacion_id=vez.programacion_id,
                proyecto_id=vez.proyecto_id,
                origen=origen,
                prevista_para=prevista,
                estado="omitida",
                iniciada_en=vez.iniciada_en,
                terminada_en=self._ahora(),
                error="\n".join([
                    *lineas_traidas,
                    str(omitida_persona),
                    "Foto de cierre y avisos: no se han comprobado "
                    "en esta vez omitida, para no crear una foto con "
                    "cifras viejas ni evaluar avisos como si hubiera "
                    "dato nuevo; se comprobarán en la próxima pasada "
                    "buena o al entrar en el Dashboard.",
                    self._texto_ultima_pasada_buena(
                        programacion.proyecto_id),
                ]),
            )
        except _PasadaNoImportada as no_importada:
            cerrada = EjecucionProgramada(
                id=vez.id,
                programacion_id=vez.programacion_id,
                proyecto_id=vez.proyecto_id,
                origen=origen,
                prevista_para=prevista,
                estado="con_error",
                iniciada_en=vez.iniciada_en,
                terminada_en=self._ahora(),
                error="\n".join([
                    *no_importada.reintentos,
                    "No se ha ejecutado ni se han pisado las últimas "
                    "cifras: la pasada es completa o nada y no se ha "
                    "importado ninguna fuente. No se ha podido traer: "
                    + "; ".join(no_importada.fallos).rstrip().rstrip(".")
                    + ". No se ha registrado ninguna carga nueva de "
                    "esta pasada; las cifras siguen siendo las de la "
                    "última ejecución completa.",
                ]),
            )
        except ValueError as fallo:
            cerrada = EjecucionProgramada(
                id=vez.id,
                programacion_id=vez.programacion_id,
                proyecto_id=vez.proyecto_id,
                origen=origen,
                prevista_para=prevista,
                estado="con_error",
                iniciada_en=vez.iniciada_en,
                terminada_en=self._ahora(),
                error="\n".join([
                    *lineas_traidas,
                    str(fallo) or "No se ha podido ejecutar el proyecto.",
                    *(
                        ["Las cargas nuevas de esta pasada sí "
                         "quedaron registradas y vigentes; lo que "
                         "no terminó bien fue la ejecución, así "
                         "que esta pasada no se presenta como "
                         "buena."]
                        if cargas_registradas else []),
                ]),
            )
        except Exception as fallo:  # disco lleno y demás: en llano, nunca en silencio
            cerrada = EjecucionProgramada(
                id=vez.id,
                programacion_id=vez.programacion_id,
                proyecto_id=vez.proyecto_id,
                origen=origen,
                prevista_para=prevista,
                estado="con_error",
                iniciada_en=vez.iniciada_en,
                terminada_en=self._ahora(),
                error="\n".join([
                    *lineas_traidas,
                    MENSAJE_SIN_ESPACIO
                    if es_error_espacio(fallo)
                    else "Algo ha fallado al ejecutar y no se ha guardado "
                    "el resultado nuevo; el anterior sigue ahí.",
                    *(
                        ["Las cargas nuevas de esta pasada sí "
                         "quedaron registradas y vigentes; lo que "
                         "no terminó bien fue la ejecución, así "
                         "que esta pasada no se presenta como "
                         "buena."]
                        if cargas_registradas else []),
                ]),
            )
        else:
            estado_ejecucion = resultado.get("ejecucion", {}).get("estado", "")
            terminada_en = self._ahora()
            # historial por pasos en llano — qué se
            # trajo, la ejecución, la foto y los avisos de esta
            # misma pasada y la última hora buena.
            pasos = [*lineas_traidas]
            if resultado.get("resumen"):
                pasos.append("Ejecución: " + resultado["resumen"])
            if tope_detenida["alcanzado"] and \
                    estado_ejecucion == "detenida":
                pasos.append(
                    "Tope de duración: la pasada alcanzó su tope "
                    "declarado ("
                    + self._texto_segundos_pasada(
                        self.duracion_maxima_pasada_segundos)
                    + ") y se detuvo entre pasos; los pasos que "
                    "faltaban conservan su resultado anterior y "
                    "nada a medias se presenta como bueno. La "
                    "próxima vez por horario sigue en pie.")
            elif tope_detenida["alcanzado"]:
                # El temporizador saltó pero la ejecución ya había
                # terminado: no se afirma una detención que no
                # ocurrió ni un resultado a medias.
                pasos.append(
                    "Tope de duración: la pasada alcanzó su tope "
                    "declarado ("
                    + self._texto_segundos_pasada(
                        self.duracion_maxima_pasada_segundos)
                    + "), pero la ejecución ya había terminado y "
                    "no se detuvo ningún paso por el tope.")
            if persona_durante_ejecucion:
                pasos.append(
                    "Edición durante la ejecución: guardaste un "
                    "cambio o empezó tu actualización mientras "
                    "esta pasada ya estaba ejecutando y manda tu "
                    "edición, que no se ha pisado; las cifras de "
                    "esta pasada son del flujo anterior y no "
                    "incluyen tu cambio, que mandará en la "
                    "próxima ejecución o pasada.")
            paso_limite = self._paso_limite_pasada(
                programacion.proyecto_id)
            if paso_limite:
                pasos.append(paso_limite)
            if estado_ejecucion == "completada":
                foto_fallo_interno = bool(
                    resultado.get("fotos_cierre_declaracion"))
                foto_sin_panel = bool(
                    resultado.get("fotos_cierre_sin_panel"))
                avisos_fallo_interno = bool(
                    (resultado.get("avisos_evaluados") or {})
                    .get("fallo_interno"))
                pasos.append(self._paso_foto_pasada(resultado))
                pasos.append(self._paso_avisos_pasada(resultado))
                if programacion.destino is not None:
                    # Solo la pasada buena deja archivo; si
                    # la carpeta falla, cifras buenas conservadas
                    # y entrega no fingida, con aviso.
                    (destino_archivo, destino_error,
                     paso_destino) = self._entregar_destino_carpeta(
                        programacion, terminada_en,
                        plazo=plazo_pasada)
                    pasos.append(paso_destino)
                    if destino_error:
                        pasos.append(
                            "Aviso:" + self._notificar_destino_no_entregado(
                                proyecto.nombre if proyecto is not None
                                else "tu proyecto",
                                programacion.nombre, destino_error))
                if not destino_error:
                    # La pasada buena también notifica, con
                    # acierto corto; si algo no fue limpio del todo
                    # (foto/avisos sin comprobar, edición durante la
                    # ejecución) el aviso lleva ese detalle. Con
                    # destino no entregado ya avisó arriba: una sola
                    # notificación por pasada.
                    pasos.append(
                        "Aviso:" + self._notificar_pasada_terminada_bien(
                            proyecto.nombre if proyecto is not None
                            else "tu proyecto",
                            programacion.nombre,
                            foto_fallo_interno=foto_fallo_interno,
                            avisos_fallo_interno=avisos_fallo_interno,
                            persona_durante_ejecucion=(
                                persona_durante_ejecucion)))
                pasos.append(
                    "Última pasada buena: esta, terminó el "
                    + texto_instante(terminada_en, self._zona_programar())
                    + ".")
            else:
                pasos.append(
                    "Foto de cierre y avisos: no se han comprobado "
                    "en esta pasada porque la ejecución no terminó "
                    "bien; no se crea una foto con cifras viejas ni "
                    "se evalúan avisos como si hubiera dato nuevo. "
                    "Se comprobarán en la próxima pasada buena o al "
                    "entrar en el Dashboard.")
                pasos.append(self._texto_ultima_pasada_buena(
                    programacion.proyecto_id))
                paso_destino = self._paso_destino_no_entregado(
                    programacion)
                if paso_destino:
                    pasos.append(paso_destino)
                # Terminó con errores: avisa con detalle,
                # nunca como acierto.
                pasos.append(
                    "Aviso:" + self._notificar_pasada_con_errores(
                        proyecto.nombre if proyecto is not None
                        else "tu proyecto",
                        programacion.nombre))
            cerrada = EjecucionProgramada(
                id=vez.id,
                programacion_id=vez.programacion_id,
                proyecto_id=vez.proyecto_id,
                origen=origen,
                prevista_para=prevista,
                estado=(
                    "terminada" if estado_ejecucion == "completada" else "terminada_con_errores"
                ),
                iniciada_en=vez.iniciada_en,
                terminada_en=terminada_en,
                resumen="\n".join(pasos).strip(),
                destino_archivo=destino_archivo,
                destino_error=destino_error,
                destino_version=(
                    programacion.destino_version
                    if programacion.destino is not None else None),
            )
        if cerrada.estado in ("omitida", "con_error"):
            # la fallida/omitida no deja archivo
            # nuevo ni pisa el bueno, y consta en su historial.
            paso_destino = self._paso_destino_no_entregado(programacion)
            if paso_destino and paso_destino not in (cerrada.error or ""):
                cerrada = replace(
                    cerrada,
                    error="\n".join(
                        [cerrada.error or "", paso_destino]).strip())
        if cerrada.estado == "con_error":
            # la fallida declara por pasos qué
            # no se trajo (arriba), que no hay foto ni avisos con
            # dato viejo y cuál sigue siendo la última hora buena.
            cerrada = replace(
                cerrada,
                error="\n".join([
                    cerrada.error or "",
                    "Foto de cierre y avisos: no se han comprobado "
                    "en esta pasada fallida, para no crear una foto "
                    "con cifras viejas ni evaluar avisos como si "
                    "hubiera dato nuevo; se comprobarán en la "
                    "próxima pasada buena o al entrar en el Dashboard.",
                    self._texto_ultima_pasada_buena(
                        programacion.proyecto_id),
                ]),
            )
            # Aviso del sistema best-effort: su resultado
            # se declara en el propio historial, sin correo nunca.
            proyecto_nombre = proyecto.nombre if proyecto is not None else "tu proyecto"
            cerrada = replace(
                cerrada,
                error=(cerrada.error or "")
                + "\nAviso:"
                + self._notificar_pasada_no_ejecutada(
                    proyecto_nombre,
                    programacion.nombre,
                    "Mira qué fuente no se ha importado y por qué.",
                ),
            )
        try:
            self.repo.guardar_ejecucion_programada(cerrada)
        finally:
            # Baja por id también si guardar la vez cerrada falla
            # La pasada ya terminó y ningún id propio debe
            # seguir excluyendo en un relevo posterior.
            if registro_propio is not None:
                with self._cerrojo_ejecucion:
                    if (
                        self._ejecuciones_en_curso.get(programacion.proyecto_id)
                        is registro_propio
                    ):
                        self._ejecuciones_en_curso.pop(programacion.proyecto_id, None)
                self._baja_ejecucion_propia(registro_propio)
            self._baja_vez_propia(cerrada.id)
        # una sola línea de registro por pasada,
        # firmada por la programación automática.
        if foto_fallo_interno and avisos_fallo_interno:
            cierre_registro = (
                "fuentes traídas y ejecución completa; la foto de "
                "cierre y los avisos no se han podido comprobar en "
                "esta pasada por un fallo interno y queda declarado "
                "en el historial de «6 · Programar».")
        elif foto_fallo_interno:
            cierre_registro = (
                "fuentes traídas, ejecución completa y avisos "
                "comprobados en la misma pasada; la foto de cierre "
                "no se ha podido comprobar en esta pasada por un "
                "fallo interno y queda declarado en el historial "
                "de «6 · Programar».")
        elif foto_sin_panel and avisos_fallo_interno:
            # Sin panel no se afirma foto comprobada.
            cierre_registro = (
                "fuentes traídas y ejecución completa; no hay "
                "panel guardado, así que no había foto de cierre "
                "que comprobar, y los avisos no se han podido "
                "comprobar en esta pasada por un fallo interno y "
                "queda declarado en el historial de "
                "«6 · Programar».")
        elif foto_sin_panel:
            cierre_registro = (
                "fuentes traídas, ejecución completa y avisos "
                "comprobados en la misma pasada; no hay panel "
                "guardado, así que no había foto de cierre que "
                "comprobar.")
        elif avisos_fallo_interno:
            cierre_registro = (
                "fuentes traídas, ejecución completa y foto de "
                "cierre comprobada en la misma pasada; los avisos "
                "no se han podido comprobar en esta pasada por un "
                "fallo interno y queda declarado en el historial "
                "de «6 · Programar».")
        else:
            cierre_registro = (
                "fuentes traídas, ejecución completa y foto de "
                "cierre y avisos comprobados en la misma pasada.")
        resumen_registro = {
            "terminada": (
                "Pasada programada terminada bien: "
                f"{cierre_registro}"),
            "terminada_con_errores": (
                "Pasada programada terminada con errores de "
                "rama: foto de cierre y avisos no comprobados "
                "hasta la próxima pasada buena."),
            "omitida": (
                "Pasada programada omitida: mandó la persona y no "
                "se ha registrado ni ejecutado nada; el motivo "
                "queda en el historial de «6 · Programar»."),
            "con_error": (
                "Pasada programada no se ha podido ejecutar: no "
                "se ha importado ninguna fuente "
                "ni se han pisado las últimas cifras; foto y avisos "
                "no comprobados en esta pasada fallida."),
        }.get(cerrada.estado)
        # El registro dice la verdad de las cargas: retiradas,
        # vigentes sin ejecución buena o edición durante la
        # ejecución no se resumen como «no se ha importado nada»
        # ni como terminada bien sin más.
        if cerrada.estado == "terminada" and \
                persona_durante_ejecucion:
            resumen_registro = (
                "Pasada programada terminada con el flujo "
                "anterior: guardaste un cambio durante la "
                "ejecución, manda tu edición y no se ha pisado; "
                "las cifras de esta pasada no incluyen tu "
                "cambio y queda declarado en el historial de "
                "«6 · Programar».")
        elif cerrada.estado == "terminada_con_errores" and \
                persona_durante_ejecucion:
            resumen_registro = (
                "Pasada programada terminada con errores y con "
                "el flujo anterior: guardaste un cambio durante "
                "la ejecución, manda tu edición y no se ha "
                "pisado; foto y avisos no comprobados hasta la "
                "próxima pasada buena.")
        elif cerrada.estado == "omitida" and cargas_retiradas:
            resumen_registro = (
                "Pasada programada omitida: mandó la persona, "
                "se ha retirado cualquier carga nueva de la "
                "pasada y su edición queda intacta; el motivo "
                "queda en el historial de «6 · Programar».")
        elif cerrada.estado == "con_error" and cargas_retiradas:
            resumen_registro = (
                "Pasada programada no se ha podido ejecutar: "
                "se ha retirado cualquier carga nueva de la "
                "pasada, ninguna renovada queda vigente "
                "mezclada con las viejas y no se han pisado las "
                "últimas cifras; foto y avisos no comprobados "
                "en esta pasada fallida.")
        elif cerrada.estado == "con_error" and cargas_registradas:
            resumen_registro = (
                "Pasada programada no se ha podido ejecutar "
                "bien: las fuentes llegaron y sus cargas nuevas "
                "quedaron registradas y vigentes, pero la "
                "ejecución no terminó bien y no se presenta "
                "como buena; foto y avisos no comprobados en "
                "esta pasada fallida y el detalle queda en el "
                "historial de «6 · Programar».")
        if resumen_registro and cerrada.destino_archivo:
            resumen_registro += (
                " Resultado dejado en la carpeta destino como "
                f"«{Path(cerrada.destino_archivo).name}», archivo "
                "fechado sin pisar el anterior; la ruta completa "
                "queda en el historial de «6 · Programar».")
        elif resumen_registro and cerrada.destino_error:
            resumen_registro += (
                " El archivo de la carpeta destino NO se ha dejado: "
                + cerrada.destino_error
                + ". Las cifras nuevas sí quedan guardadas y la "
                "entrega no se finge hecha.")
        elif resumen_registro and programacion.destino is not None \
                and cerrada.estado != "terminada":
            resumen_registro += (
                " No se ha dejado ningún archivo nuevo en la "
                "carpeta destino en esta vez.")
        if resumen_registro:
            self._registrar_pasada_en_registro(
                programacion, cerrada, resumen_registro)
        # La vez ya consta cerrada y dada de baja como propia en
        # curso al guardarla (arriba); esta baja es idempotente.
        self._baja_vez_propia(cerrada.id)
        return cerrada
