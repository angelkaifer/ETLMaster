"""Ejecución del flujo de Trabajo y resultados guardados.

Ejecutar completo o por alcance (hasta/desde un paso), parar a
tiempo y reutilizar lo guardado al día sin re-ejecutar en
silencio lo que nadie pidió.
"""

import threading
import time
from datetime import datetime
from typing import Any

from etlmaster.dashboard.ejecucion import (
    FILAS_MUESTRA_ALMACEN,
    MAX_BYTES_PASO_COMPLETO,
    MAX_BYTES_PROYECTO,
    MAX_FILAS_PASO_COMPLETO,
    tamano_serializado,
)
from etlmaster.datos.esquema import MENSAJE_SIN_ESPACIO, es_error_espacio
from etlmaster.dominio.dominio import Nodo, Salida
from etlmaster.dominio.informes import Ejecucion, ResultadoPaso
from etlmaster.dominio.tipos import Tabla
from etlmaster.trabajo.flujo_ejecucion import ejecutar_flujo
from etlmaster.trabajo.flujo_validacion import ResultadoNodo, ancestros, descendientes
from etlmaster.trabajo.nodos import FilaApartada, FilaError

from .comun import _miles, _nuevo_id, _plural
from .resumenes import _alcance_completa, _estado_datos


class _FlujoEjecucion:
    @staticmethod
    def _alcance_ejecucion(
        nodos: list,
        conexiones: list,
        hasta_nodo_id: str | None,
        desde_nodo_id: str | None,
        solo_nodo_id: str | None = None,
    ) -> tuple[dict, set[str] | None]:
        """Alcance del contrato y sus ids, validado sin tocar resultados.

        Args:
            nodos: nodos del lienzo.
            conexiones: conexiones del lienzo.
            hasta_nodo_id: objetivo de la parcial «hasta», si la hay.
            desde_nodo_id: objetivo de la parcial «desde», si la hay.
            solo_nodo_id: objetivo de «solo este paso», si lo hay.

        Returns:
            Par (alcance {tipo, nodo_id, nodo_nombre, etiqueta}, ids del
            alcance o ``None`` en la completa: todos).

        Raises:
            ValueError: en llano si se piden los dos alcances o el nodo
                objetivo no existe.
        """
        if sum(
            valor is not None
            for valor in (hasta_nodo_id, desde_nodo_id, solo_nodo_id)
        ) > 1:
            raise ValueError(
                "Elige un solo alcance: ejecutar este paso, hasta un paso "
                "o desde un paso, no varios a la vez."
            )
        objetivo_id = (
            solo_nodo_id
            if solo_nodo_id is not None
            else hasta_nodo_id
            if hasta_nodo_id is not None
            else desde_nodo_id
        )
        if objetivo_id is None:
            return _alcance_completa(), None
        objetivo = next((nodo for nodo in nodos if nodo.id == objetivo_id), None)
        if objetivo is None:
            raise ValueError("Ese nodo no existe en el lienzo de este proyecto.")
        if objetivo.padre_id is not None and solo_nodo_id is not None:
            # «Este paso» dentro de una caja no existe de verdad: la
            # caja se ejecuta entera por valor. Fingirlo ejecutando la
            # caja mentiría, así que se rechaza en llano.
            raise ValueError(
                "Ese paso vive dentro de una caja y no se ejecuta solo: "
                "la caja se ejecuta entera. Ejecuta hasta la caja o la "
                "transformación completa."
            )
        if objetivo.padre_id is not None:
            # Dentro de una caja no hay ejecución parcial en esta
            # versión: el alcance es la caja entera.
            objetivo = next(nodo for nodo in nodos if nodo.id == objetivo.padre_id)
        tipo = (
            "solo"
            if solo_nodo_id is not None
            else "hasta"
            if hasta_nodo_id is not None
            else "desde"
        )
        alcance = {
            "tipo": tipo,
            "nodo_id": objetivo.id,
            "nodo_nombre": objetivo.nombre,
            "etiqueta": (
                f"Solo el paso «{objetivo.nombre}»"
                if tipo == "solo"
                else f"Ejecución parcial {tipo} «{objetivo.nombre}»"
            ),
        }
        solo_nodos = (
            {objetivo.id}
            if tipo == "solo"
            else ancestros(objetivo.id, conexiones)
            if tipo == "hasta"
            else descendientes(objetivo.id, conexiones)
        )
        return alcance, solo_nodos

    def _plan_ejecucion(
        self,
        proyecto_id: str,
        hasta_nodo_id: str | None,
        desde_nodo_id: str | None,
        solo_nodo_id: str | None = None,
    ) -> dict:
        """Alcance de una ejecución y resultados reutilizables, validado.

        Sin alcance es la transformación completa. «Hasta» un nodo es él
        y sus ancestros con datos completos. «Desde» un nodo es él y sus
        descendientes, alimentados por los resultados guardados vigentes
        y completos de las entradas directas que quedan fuera del
        alcance; si alguna de esas entradas no está ejecutada y al día
        (o su resultado guardado es solo un resumen), se rechaza en
        llano antes de ejecutar nada. Un nodo fuente como objetivo
        «desde» es válido (su rama entera) y un paso de acción sin
        entradas conectadas también: queda ``sin_conectar`` como en la
        completa, porque no hay entrada externa que exigir.

        Args:
            proyecto_id: id del proyecto.
            hasta_nodo_id: objetivo de la parcial «hasta», si la hay.
            desde_nodo_id: objetivo de la parcial «desde», si la hay.

        Returns:
            Dict con nodos, conexiones, huellas, alcance del contrato,
            ids del alcance (``None`` en la completa: todos) y
            reutilizables (vigentes completos del alcance más las
            entradas externas exigidas en «desde»).

        Raises:
            ValueError: en llano si se piden los dos alcances, el nodo
                objetivo no existe o una entrada externa de «desde» no
                está ejecutada y al día con resultado completo.
        """
        nodos, conexiones = self.repo.cargar_flujo(proyecto_id)
        alcance, solo_nodos = self._alcance_ejecucion(
            nodos, conexiones, hasta_nodo_id, desde_nodo_id, solo_nodo_id
        )
        huellas = self._huellas_actuales(proyecto_id, nodos, conexiones)
        en_alcance = (
            solo_nodos
            if solo_nodos is not None
            else {nodo.id for nodo in nodos if nodo.padre_id is None}
        )
        # Reutilizar pasos vigentes con resultado completo guardado.
        # Primero solo metadatos: las filas de un reutilizable
        # solo se leen si un paso que sí se va a ejecutar las necesita
        # como entrada; re-ejecutar sin cambios no lee 100.000 filas
        # por paso para tirarlas.
        guardados: dict[str, Any] = {}
        for nodo in nodos:
            if nodo.id not in en_alcance:
                continue
            guardado = self.repo.resultado_por_huella(
                proyecto_id, nodo.id, huellas[nodo.id][1], incluir_filas=False
            )
            if guardado is not None and guardado.completo:
                guardados[nodo.id] = guardado
        ejecutaran = en_alcance - set(guardados)
        necesitan_filas: set[str] = set()
        for conexion in conexiones:
            if conexion.salida.startswith("entrada_") or conexion.salida == "salida_caja":
                continue
            if conexion.destino_id in ejecutaran and conexion.origen_id in guardados:
                necesitan_filas.add(conexion.origen_id)
        reutilizables: dict[str, ResultadoNodo] = {}
        for nodo_id, guardado in guardados.items():
            if nodo_id in necesitan_filas:
                entero = self.repo.resultado_por_huella(proyecto_id, nodo_id, guardado.huella)
                reutilizables[nodo_id] = self._resultado_nodo_desde_guardado(entero or guardado)
            else:
                reutilizables[nodo_id] = self._resultado_nodo_desde_guardado(
                    guardado, con_filas=False
                )
        if alcance["tipo"] in ("desde", "solo"):
            # Entradas directas desde fuera del alcance: sin su resultado
            # guardado vigente y entero no hay datos honestos que usar.
            for conexion in conexiones:
                if conexion.salida.startswith("entrada_") or conexion.salida == "salida_caja":
                    continue
                if conexion.destino_id not in en_alcance or conexion.origen_id in en_alcance:
                    continue
                if conexion.origen_id in reutilizables:
                    continue
                guardado = self.repo.resultado_por_huella(
                    proyecto_id, conexion.origen_id, huellas[conexion.origen_id][1]
                )
                if guardado is None or not guardado.completo:
                    raise ValueError(
                        (
                            f"Para ejecutar solo «{alcance['nodo_nombre']}» "
                            if alcance["tipo"] == "solo"
                            else f"Para ejecutar desde «{alcance['nodo_nombre']}» "
                        )
                        + "hace falta que los pasos anteriores estén "
                        "ejecutados y al día. Ejecuta hasta aquí primero o "
                        "la transformación completa."
                    )
                reutilizables[conexion.origen_id] = self._resultado_nodo_desde_guardado(guardado)
        # Aviso de espacio: si el disco local va justo para
        # guardar resultados como los de la vez anterior, se avisa en
        # llano sin bloquear: la estimación puede fallar y ejecutar
        # sigue siendo decisión de la persona.
        aviso_espacio = None
        libre = (
            self.repo.espacio_libre_bytes() if hasattr(self.repo, "espacio_libre_bytes") else None
        )
        if libre is not None:
            estimado = sum(
                resultado.bytes_guardados
                for resultado in self.repo.listar_resultados_paso(proyecto_id)
                if resultado.estado in ("completado", "parcial")
            )
            if libre < max(16 * 1024 * 1024, estimado):
                aviso_espacio = (
                    "Queda poco espacio libre en el disco "
                    f"({max(0, libre) // (1024 * 1024)} MB): si la ejecución "
                    "no cabe al guardar, se dirá en llano y el resultado "
                    "anterior quedará intacto. Liberar espacio antes ayuda."
                )
        return {
            "nodos": nodos,
            "conexiones": conexiones,
            "huellas": huellas,
            "alcance": alcance,
            "solo_nodos": solo_nodos,
            "reutilizables": reutilizables,
            "aviso_espacio": aviso_espacio,
        }

    @staticmethod
    def _resumen_registro_en_curso(alcance: dict) -> str:
        """Resumen inicial en llano de una ejecución que arranca."""
        if alcance["tipo"] == "completa":
            return "Ejecutando la transformación…"
        if alcance["tipo"] == "solo":
            return f"Ejecutando solo «{alcance['nodo_nombre']}»…"
        return f"Ejecutando {alcance['tipo']} «{alcance['nodo_nombre']}»…"

    def _registro_en_curso(self, alcance: dict) -> dict[str, Any]:
        """Registro vivo de progreso de una ejecución que arranca.

        Único nacimiento del registro de una ejecución propia
        (manual, «Actualizar ahora», pasada programada o prueba):
        aquí se le asigna ya el id que tendrá su fila de ejecución
        al guardarse y se da de alta como propia en curso. Quien retira el registro al terminar —en
        su ``finally``, también con excepción— da ese id de baja
        con ``_baja_ejecucion_propia``.

        Args:
            alcance: alcance ya validado o el de la completa.

        Returns:
            Dict mutable que el hilo actualiza paso a paso.
        """
        registro = {
            "ejecucion_id": _nuevo_id(),
            "iniciada_en": self._ahora().isoformat(),
            "paso_actual": 0,
            "pasos_total": 0,
            "paso_nombre": "",
            "resumen": self._resumen_registro_en_curso(alcance),
            "registro": [],
            "alcance": alcance,
            "detener": threading.Event(),
        }
        self._alta_ejecucion_propia(registro)
        return registro

    def ejecutar_transformacion(
        self,
        proyecto_id: str,
        *,
        hasta_nodo_id: str | None = None,
        desde_nodo_id: str | None = None,
        solo_nodo_id: str | None = None,
        _registro_previo: dict | None = None,
        _desde_actualizacion: bool = False,
        _desde_programacion: bool = False,
    ) -> dict:
        """Ejecuta la transformación (completa o parcial) y guarda resultados.

        Operación de aplicación invocable sin interfaz (la programación
        automática futura la llamará igual): ejecuta cada paso del
        alcance con los datos completos, guarda el resultado por paso
        con su huella y deja registro en llano con el alcance. Reutiliza
        los pasos cuyo resultado guardado ya está al día. Una rama que
        falla no pisa su resultado anterior ni bloquea las demás, y las
        ramas fuera del alcance conservan su estado.

        Args:
            proyecto_id: id del proyecto.
            hasta_nodo_id: parcial «hasta» ese nodo y sus ancestros.
            desde_nodo_id: parcial «desde» ese nodo y sus descendientes,
                reutilizando lo guardado al día de fuera del alcance.
            solo_nodo_id: solo ese nodo, sobre el resultado guardado y
                al día de sus entradas; ni ancestros ni descendientes.

        Returns:
            Dict con la ejecución (estado, resumen, registro, alcance) y
            la vigencia por nodo tras ejecutar.

        Raises:
            ValueError: si el proyecto no existe, ya se está ejecutando,
                el flujo no es válido, se piden los dos alcances, el
                nodo objetivo no existe o una entrada externa de
                «desde» no está ejecutada y al día.
        """
        # Con registro previo (hilo de iniciar_ejecucion) la ejecución
        # ya consta en curso desde antes de lanzar el hilo: se adopta
        # ese registro y se retira al terminar, falle donde falle.
        registro_en_curso = _registro_previo
        try:
            self._proyecto_o_error(proyecto_id)
            # Mientras «Actualizar ahora» trae fuentes, ninguna
            # otra ejecución (Trabajo o Programar, sin tocarla) calcula
            # con datos a medias; la propia actualización sí encadena
            # su reejecución al final, declarada como tal.
            if not _desde_actualizacion and (
                proyecto_id in self._actualizaciones_en_curso
            ):
                raise ValueError(
                    "Se están actualizando las fuentes de esta salida: "
                    "espera a que termine o detén la actualización "
                    "antes de ejecutar."
                )
            # El alcance (sin tocar resultados) se valida antes de abrir
            # la ejecución: un rechazo en llano no deja registro. Después
            # se registra la ejecución en curso y solo entonces se cargan
            # los reutilizables, para que el lienzo no cambie bajo el plan.
            nodos, conexiones = self.repo.cargar_flujo(proyecto_id)
            alcance, _solo_nodos = self._alcance_ejecucion(
                nodos, conexiones, hasta_nodo_id, desde_nodo_id, solo_nodo_id
            )
            with self._cerrojo_ejecucion:
                if registro_en_curso is None:
                    if proyecto_id in self._ejecuciones_en_curso:
                        raise ValueError(
                            "Ya se está ejecutando la transformación de este proyecto."
                        )
                    registro_en_curso = self._registro_en_curso(alcance)
                    self._ejecuciones_en_curso[proyecto_id] = registro_en_curso
                else:
                    registro_en_curso["alcance"] = alcance
                    registro_en_curso["resumen"] = (
                        self._resumen_registro_en_curso(alcance))
            plan = self._plan_ejecucion(
                proyecto_id, hasta_nodo_id, desde_nodo_id, solo_nodo_id
            )
            resultado = self._ejecutar_transformacion_interna(
                proyecto_id, registro_en_curso, plan)
            # Tras ejecutar completo y bien se
            # comprueba la foto de cierre (perezosa, idempotente,
            # fecha real declarada, retención 13 meses), también
            # en la pasada programada buena y en esa misma pasada:
            # retirar la exclusión de Programar no duplica foto ni
            # fecha atrás, porque la comprobación ya es idempotente
            # por panel y periodo. Si la ejecución no termina bien
            # no hay foto ni avisos con cifras viejas fingiendo
            # cierre nuevo.
            ejecucion = resultado.get("ejecucion") or {}
            if alcance.get("tipo") == "completa" \
                    and ejecucion.get("estado") == "completada":
                # Sin panel guardado no hay foto que comprobar
                # Consta en el
                # resultado para que el historial y la línea de
                # registro digan eso, y no «periodo sigue abierto
                # o ya estaba guardada» ni «foto comprobada».
                try:
                    resultado["fotos_cierre_sin_panel"] = not any(
                        panel.get("guardado", True)
                        and panel.get("id") != "por-defecto"
                        for panel in (
                            self._panel_dashboard_dict(panel)
                            for panel in
                            self.repo.listar_paneles_dashboard(
                                proyecto_id)))
                except Exception:
                    resultado["fotos_cierre_sin_panel"] = False
                try:
                    creadas = self.comprobar_fotos_cierre(proyecto_id)
                except Exception:
                    creadas = []
                    resultado["fotos_cierre_declaracion"] = (
                        "No se ha podido comprobar la foto de cierre "
                        "en esta pasada; se comprobará al entrar en "
                        "el Dashboard, con su fecha real de toma.")
                if creadas:
                    resultado["fotos_historicas_creadas"] = creadas
                # Tras ejecutar completo se
                # comprueban los avisos con los datos ya guardados,
                # en la misma pasada declarada, también la
                # programada: episodios sin duplicar y fecha real
                # de comprobación, sin fechar atrás.
                try:
                    resultado["avisos_evaluados"] = \
                        self.evaluar_avisos_dashboard(
                            proyecto_id,
                            "tras la pasada programada"
                            if _desde_programacion else
                            "tras «Actualizar ahora»"
                            if _desde_actualizacion else
                            "tras ejecutar la transformación")
                except Exception:
                    resultado["avisos_evaluados"] = {
                        "comprobaciones": [], "episodios_abiertos": [],
                        "cambios": [], "fallo_interno": True,
                        "declaracion": (
                            "No se han podido comprobar los avisos en "
                            "esta pasada; se comprobarán al entrar en "
                            "el Dashboard, con su fecha real de "
                            "comprobación.")}
            return resultado
        finally:
            # Baja por id también con excepción: la ejecución
            # propia ya no está en curso y un relevo posterior no
            # debe excluir su id ni dejar el proyecto bloqueado.
            if registro_en_curso is not None:
                with self._cerrojo_ejecucion:
                    if self._ejecuciones_en_curso.get(proyecto_id) is registro_en_curso:
                        self._ejecuciones_en_curso.pop(proyecto_id, None)
                self._baja_ejecucion_propia(registro_en_curso)

    def iniciar_ejecucion(
        self,
        proyecto_id: str,
        *,
        hasta_nodo_id: str | None = None,
        desde_nodo_id: str | None = None,
        solo_nodo_id: str | None = None,
    ) -> dict:
        """Inicia la ejecución en segundo plano y devuelve su estado.

        Args:
            proyecto_id: id del proyecto.
            hasta_nodo_id: parcial «hasta» ese nodo y sus ancestros.
            desde_nodo_id: parcial «desde» ese nodo y sus descendientes.
            solo_nodo_id: solo ese nodo, con sus entradas al día.

        Returns:
            Estado de ejecución con progreso inicial y alcance.

        Raises:
            ValueError: si ya se está ejecutando, se piden los dos
                alcances, el nodo objetivo no existe o una entrada
                externa de «desde» no está ejecutada y al día. El
                alcance parcial se valida antes de lanzar el hilo para
                que el rechazo llegue en llano a quien lo pidió, no se
                pierda en segundo plano.
        """
        self._proyecto_o_error(proyecto_id)
        if proyecto_id in self._actualizaciones_en_curso:
            raise ValueError(
                "Se están actualizando las fuentes de esta salida: "
                "espera a que termine o detén la actualización "
                "antes de ejecutar."
            )
        alcance = _alcance_completa()
        if (
            hasta_nodo_id is not None
            or desde_nodo_id is not None
            or solo_nodo_id is not None
        ):
            alcance = self._plan_ejecucion(
                proyecto_id, hasta_nodo_id, desde_nodo_id, solo_nodo_id
            )["alcance"]
        # La ejecución consta en curso ANTES de lanzar el hilo, en el
        # mismo cerrojo que comprueba el duplicado. Antes se esperaba
        # hasta 1 s a que el hilo se registrara y bajo carga ese plazo
        # vencía: se devolvía el estado anterior con «ejecutando»
        # falso y quien consultaba creía que ya había terminado
        
        with self._cerrojo_ejecucion:
            if proyecto_id in self._ejecuciones_en_curso:
                raise ValueError("Ya se está ejecutando la transformación de este proyecto.")
            registro_en_curso = self._registro_en_curso(alcance)
            self._ejecuciones_en_curso[proyecto_id] = registro_en_curso
            self._errores_ejecucion.pop(proyecto_id, None)

        def trabajar() -> None:
            try:
                self.ejecutar_transformacion(
                    proyecto_id,
                    hasta_nodo_id=hasta_nodo_id,
                    desde_nodo_id=desde_nodo_id,
                    solo_nodo_id=solo_nodo_id,
                    _registro_previo=registro_en_curso,
                )
            except ValueError as fallo:
                self._errores_ejecucion[proyecto_id] = str(fallo)
            except Exception as fallo:  # disco lleno y demás: en llano, nunca en silencio
                self._errores_ejecucion[proyecto_id] = (
                    MENSAJE_SIN_ESPACIO
                    if es_error_espacio(fallo)
                    else "Algo ha fallado al ejecutar y no se ha guardado "
                    "el resultado nuevo; el anterior sigue ahí. Inténtalo de nuevo."
                )

        hilo = threading.Thread(target=trabajar, name=f"ejecucion-{proyecto_id}", daemon=True)
        try:
            hilo.start()
        except Exception:
            # Sin hilo no hay ejecución propia en curso: se retira
            # el registro y se da de baja su id, para no
            # dejar el proyecto bloqueado como «en curso».
            with self._cerrojo_ejecucion:
                if self._ejecuciones_en_curso.get(proyecto_id) is registro_en_curso:
                    self._ejecuciones_en_curso.pop(proyecto_id, None)
            self._baja_ejecucion_propia(registro_en_curso)
            raise ValueError(
                "No se ha podido arrancar la ejecución; el proyecto "
                "no queda bloqueado. Inténtalo de nuevo."
            ) from None
        return self.estado_ejecucion(proyecto_id)

    def detener_ejecucion(self, proyecto_id: str) -> dict:
        """Pide detener la ejecución en curso entre pasos.

        El paso que esté trabajando termina; los que faltan quedan
        omitidos y sus salidas conservan el resultado anterior marcado
        como antiguo. Nunca se presenta un resultado a medias como bueno.

        Args:
            proyecto_id: id del proyecto.

        Returns:
            Estado de ejecución tras pedir la detención.
        """
        self._proyecto_o_error(proyecto_id)
        en_curso = self._ejecuciones_en_curso.get(proyecto_id)
        if en_curso:
            en_curso["detener"].set()
            en_curso["resumen"] = "Deteniendo tras el paso en curso…"
        return self.estado_ejecucion(proyecto_id)

    def _ejecutar_transformacion_interna(
        self, proyecto_id: str, en_curso: dict, plan: dict
    ) -> dict:
        """Ejecuta el alcance, guarda con presupuesto y registra en llano.

        Solo se guardan resultados de los nodos del alcance: en una
        parcial, las demás ramas conservan su resultado y su estado
        (cambios sin ejecutar si lo estaban, nunca al día por arrastre).
        El resumen cuenta las salidas realmente al día tras ejecutar,
        incluidas las que ya lo estaban fuera del alcance.

        Args:
            proyecto_id: id del proyecto.
            en_curso: registro vivo de progreso y señal de detención.
            plan: alcance validado de ``_plan_ejecucion``.

        Returns:
            Dict con la ejecución guardada (con su alcance) y la vigencia
            por nodo.
        """
        nodos = plan["nodos"]
        conexiones = plan["conexiones"]
        huellas = plan["huellas"]
        alcance = plan["alcance"]
        solo_nodos = plan["solo_nodos"]
        reutilizables = plan["reutilizables"]
        nodos_alcance = [
            nodo
            for nodo in nodos
            if nodo.padre_id is None and (solo_nodos is None or nodo.id in solo_nodos)
        ]
        hay_fuera = len(nodos_alcance) < len([nodo for nodo in nodos if nodo.padre_id is None])
        salidas = self.repo.listar_salidas(proyecto_id)
        salida_por_nodo = {salida.nodo_id: salida for salida in salidas}
        # Vigencia y conteos guardados de antes, para contar con honestidad
        # las salidas al día fuera del alcance tras la parcial.
        resultados_previos = self.repo.listar_resultados_paso(proyecto_id)
        vigencia_previa = self._vigencia_nodos(proyecto_id, nodos, conexiones, resultados_previos)
        completados_previos, _intentos = self._ultimo_por_nodo(resultados_previos)
        registro: list[dict] = en_curso["registro"]
        if plan.get("aviso_espacio"):
            registro.append(
                {
                    "nodo_id": "",
                    "nombre": "Espacio en disco",
                    "estado": "aviso",
                    "texto": f"⚠ {plan['aviso_espacio']}",
                }
            )

        def al_empezar(nodo: Nodo, paso: int, total: int) -> None:
            en_curso["paso_actual"] = paso
            en_curso["pasos_total"] = total
            en_curso["paso_nombre"] = nodo.nombre
            en_curso["resumen"] = f"Ejecutando paso {paso} de {total}: «{nodo.nombre}»…"
            registro.append(
                {
                    "nodo_id": nodo.id,
                    "nombre": nodo.nombre,
                    "estado": "ejecutando",
                    "texto": f"Ejecutando «{nodo.nombre}»…",
                }
            )

        def al_terminar(nodo: Nodo, resultado: ResultadoNodo, paso: int, total: int) -> None:
            texto = self._texto_paso(nodo, resultado)
            for entrada in registro:
                if entrada["nodo_id"] == nodo.id and entrada["estado"] == "ejecutando":
                    entrada["estado"] = resultado.estado
                    entrada["texto"] = texto
                    entrada["filas_entrada"] = resultado.filas_entrada
                    entrada["filas_salida"] = resultado.num_filas_salida
                    entrada["filas_error"] = resultado.num_filas_error
                    entrada["duracion_ms"] = resultado.duracion_ms
                    break

        iniciada = self._ahora()
        inicio_mono = time.perf_counter()
        # Solo se leen las fuentes cuyo nodo se va a ejecutar de verdad:
        # una fuente reutilizada ya trae su resultado guardado.
        fuentes_necesarias = {
            nodo.fuente_id
            for nodo in nodos_alcance
            if nodo.tipo == "fuente" and nodo.id not in reutilizables and nodo.fuente_id
        }
        resultados = ejecutar_flujo(
            nodos,
            conexiones,
            self._tablas_fuente(proyecto_id, solo_fuentes=fuentes_necesarias),
            solo_nodos=solo_nodos,
            reutilizables=reutilizables,
            al_empezar_paso=al_empezar,
            al_terminar_paso=al_terminar,
            debe_detener=en_curso["detener"].is_set,
        )
        duracion_ms = int((time.perf_counter() - inicio_mono) * 1000)
        terminada = self._ahora()
        detenido = en_curso["detener"].is_set() and any(
            resultado.estado == "omitido" and "detenida" in resultado.motivo
            for resultado in resultados.values()
        )
        fallos = [n for n in nodos_alcance if resultados[n.id].estado == "error"]
        parciales = [n for n in nodos_alcance if resultados[n.id].estado == "parcial"]
        omitidos = [n for n in nodos_alcance if resultados[n.id].estado == "omitido"]
        sin_conectar = [n for n in nodos_alcance if resultados[n.id].estado == "sin_conectar"]
        # Salidas completadas en esta pasada y salidas realmente al día
        # tras ella: una salida fuera del alcance que ya estaba al día
        # sigue al día, y una del alcance que no se completó solo sigue
        # al día si su resultado guardado ya era el vigente.
        salidas_completadas = [
            salida
            for salida in salidas
            if resultados.get(salida.nodo_id) is not None
            and resultados[salida.nodo_id].estado in ("completado", "parcial")
        ]
        salidas_ok = [
            salida
            for salida in salidas
            if salida in salidas_completadas
            or vigencia_previa.get(salida.nodo_id, {}).get("codigo") in ("actual", "parcial")
        ]

        def filas_de(salida: Salida) -> tuple[int, int]:
            """Filas buenas y en error de una salida al día, tras ejecutar."""
            resultado = resultados.get(salida.nodo_id)
            if resultado is not None and resultado.estado in ("completado", "parcial"):
                return resultado.num_filas_salida, resultado.num_filas_error
            guardado = completados_previos.get(salida.nodo_id)
            if guardado is not None:
                return guardado.filas_salida, guardado.total_filas_error
            return 0, 0

        filas_salida = sum(filas_de(salida)[0] for salida in salidas_ok)
        filas_error = sum(filas_de(salida)[1] for salida in salidas_ok)
        parcial = alcance["tipo"] != "completa"
        if parcial:
            # El resumen parcial cuenta lo que esta pasada produjo,
            # nunca las filas de una salida al día de otra rama que
            # no se ha ejecutado: «solo/hasta» dice las que salieron
            # del paso objetivo y «desde» las de las salidas que
            # entraron en el alcance (o las del objetivo si ninguna
            # salida entró). Las salidas al día se dicen aparte.
            objetivo = resultados.get(alcance.get("nodo_id") or "")
            salidas_alcance = [
                salida
                for salida in salidas_completadas
                if salida.nodo_id in (solo_nodos or set())
            ]
            if alcance["tipo"] == "desde" and salidas_alcance:
                filas_salida = sum(
                    resultados[salida.nodo_id].num_filas_salida
                    for salida in salidas_alcance
                )
                filas_error = sum(
                    resultados[salida.nodo_id].num_filas_error
                    for salida in salidas_alcance
                )
            elif objetivo is not None:
                filas_salida = objetivo.num_filas_salida
                filas_error = objetivo.num_filas_error
        coletilla = (
            " Solo ese paso: los demás no se han ejecutado."
            if alcance["tipo"] == "solo" and hay_fuera
            else " Las demás ramas no se han ejecutado."
            if parcial and hay_fuera
            else ""
        )
        if detenido:
            estado_ejecucion = "detenida"
            if parcial:
                texto_resumen = (
                    (
                        f"Solo el paso «{alcance['nodo_nombre']}», detenido: "
                        if alcance["tipo"] == "solo"
                        else f"Ejecución parcial {alcance['tipo']} "
                        f"«{alcance['nodo_nombre']}» detenida: "
                    ) + "los pasos terminados quedaron guardados y el "
                    "resto del alcance conserva su resultado anterior." + coletilla
                )
            else:
                texto_resumen = (
                    "Ejecución detenida: los pasos terminados quedaron guardados "
                    "y el resto conserva su resultado anterior."
                )
        elif not parcial and not salidas:
            estado_ejecucion = "completada_con_errores"
            texto_resumen = (
                "Ejecución terminada con avisos: no hay ninguna "
                "salida conectada, así que no ha salido ninguna "
                "fila. Añade una pieza Salida y conéctala a tu "
                "flujo en Trabajo."
            )
        elif fallos or omitidos or sin_conectar or parciales:
            estado_ejecucion = "completada_con_errores"
            partes = []
            if fallos:
                partes.append(
                    f"{len(fallos)} {_plural(len(fallos), 'paso con error', 'pasos con error')}"
                )
            if omitidos:
                partes.append(
                    f"{len(omitidos)} {_plural(len(omitidos), 'paso omitido', 'pasos omitidos')}"
                )
            if sin_conectar:
                partes.append(
                    f"{len(sin_conectar)} "
                    f"{_plural(len(sin_conectar), 'paso sin conectar', 'pasos sin conectar')}"
                )
            if parciales:
                partes.append(
                    f"{len(parciales)} "
                    f"{_plural(len(parciales), 'repetición parcial', 'repeticiones parciales')}"
                )
            cabecera = (
                f"Solo el paso «{alcance['nodo_nombre']}», terminado con avisos: "
                if alcance["tipo"] == "solo"
                else f"Ejecución parcial {alcance['tipo']} "
                f"«{alcance['nodo_nombre']}» terminada con avisos: "
                if parcial
                else "Ejecución terminada con avisos: "
            )
            texto_resumen = (
                cabecera
                + ", ".join(partes)
                + f". Salidas al día: {len(salidas_ok)} de {len(salidas)}."
                + coletilla
            )
        else:
            estado_ejecucion = "completada"
            if parcial:
                cabecera_parcial = (
                    f"✓ Ejecutado solo «{alcance['nodo_nombre']}»: "
                    if alcance["tipo"] == "solo"
                    else f"✓ Ejecutado {alcance['tipo']} "
                    f"«{alcance['nodo_nombre']}»: "
                )
                if alcance["tipo"] == "desde" and salidas_alcance:
                    producido = (
                        f"{_miles(filas_salida)} "
                        f"{_plural(filas_salida, 'fila', 'filas')} en "
                        f"{len(salidas_alcance)} "
                        f"{_plural(len(salidas_alcance), 'salida', 'salidas')} "
                        "de esta pasada"
                    )
                else:
                    producido = (
                        f"salieron {_miles(filas_salida)} "
                        f"{_plural(filas_salida, 'fila', 'filas')} de ese paso"
                    )
                texto_resumen = (
                    cabecera_parcial
                    + producido
                    + f"; {len(salidas_ok)} "
                    f"{_plural(len(salidas_ok), 'salida al día', 'salidas al día')} "
                    f"de {len(salidas)}."
                    + coletilla
                )
            else:
                texto_resumen = (
                    f"✓ Ejecutado: {_miles(filas_salida)} "
                    f"{_plural(filas_salida, 'fila', 'filas')} en "
                    f"{len(salidas_ok)} {_plural(len(salidas_ok), 'salida', 'salidas')}" + "."
                )
        # El id es el dado de alta como propia al arrancar:
        # la fila que se guarda es esa ejecución concreta, la misma
        # que un relevo en curso excluiría por id.
        ejecucion_id = en_curso.get("ejecucion_id") or _nuevo_id()
        guardados = self._preparar_resultados_guardados(
            proyecto_id,
            ejecucion_id,
            nodos_alcance,
            resultados,
            huellas,
            salida_por_nodo,
            terminada,
        )
        ejecucion = Ejecucion(
            id=ejecucion_id,
            proyecto_id=proyecto_id,
            estado=estado_ejecucion,
            iniciada_en=iniciada,
            terminada_en=terminada,
            duracion_ms=duracion_ms,
            resumen={
                "texto": texto_resumen,
                "filas_salida": filas_salida,
                "filas_error": filas_error,
                "salidas_al_dia": len(salidas_ok),
                "salidas_total": len(salidas),
                "pasos_error": len(fallos),
                "pasos_omitidos": len(omitidos),
                "pasos_sin_conectar": len(sin_conectar),
                "pasos_parciales": len(parciales),
                "alcance": alcance,
            },
            registro=tuple(registro),
        )
        self.repo.guardar_ejecucion(ejecucion, guardados)
        # Esquema guardado de cada salida completada en esta pasada,
        # desde su resultado; las demás conservan el suyo.
        if salidas_completadas:
            self.repo.guardar_salidas(
                proyecto_id,
                [
                    Salida(
                        id=salida.id,
                        proyecto_id=salida.proyecto_id,
                        nodo_id=salida.nodo_id,
                        nombre=salida.nombre,
                        nombre_propio=salida.nombre_propio,
                        esquema=(
                            tuple(resultados[salida.nodo_id].tabla.columnas)
                            if salida in salidas_completadas
                            else tuple(salida.esquema)
                        ),
                    )
                    for salida in salidas
                ],
            )
        self._actividad_segura(proyecto_id, texto_resumen, terminada)
        return {
            "ejecucion": {
                "fecha": terminada.isoformat(),
                "estado": estado_ejecucion,
                "etiqueta": {
                    "completada": "✓ Ejecutado",
                    "completada_con_errores": "⚠ Ejecutado con errores",
                    "detenida": "■ Ejecución detenida",
                }.get(estado_ejecucion, estado_ejecucion),
                "duracion_ms": duracion_ms,
                "filas_salida": filas_salida,
                "filas_error": filas_error,
                "resumen": texto_resumen,
                "alcance": alcance,
            },
            "resumen": texto_resumen,
            "registro": list(registro),
            "alcance": alcance,
            "nodos": self._vigencia_nodos(proyecto_id, nodos, conexiones),
        }

    @staticmethod
    def _texto_paso(nodo: Nodo, resultado: ResultadoNodo) -> str:
        """Línea en llano de un paso para el registro de ejecución.

        Args:
            nodo: nodo ejecutado.
            resultado: su resultado con estado y conteos.

        Returns:
            Texto como «✓ «Limpiar» — entraron 100, salieron 98, 2 en error».
        """
        if resultado.estado == "error":
            return f"✕ {resultado.motivo or f'«{nodo.nombre}» falló.'}"
        if resultado.estado == "sin_conectar":
            return f"○ «{nodo.nombre}» sin conectar: no se ejecutó."
        if resultado.estado == "omitido":
            return f"○ {resultado.motivo or f'«{nodo.nombre}» no se ejecutó.'}"
        if resultado.estado == "parcial":
            return (
                f"◐ «{nodo.nombre}» parcial — salieron "
                f"{resultado.num_filas_salida}. {resultado.motivo}"
            )
        salieron = resultado.num_filas_salida
        texto = f"✓ «{nodo.nombre}» — entraron {resultado.filas_entrada}, salieron {salieron}"
        # La salida no aparta nada: las apartadas son del paso que las
        # apartó y ya van en su línea; repetirlas aquí descuadraba la
        # cuenta de la salida. Lo filtrado a propósito se nombra
        # «descartadas», nunca «en error»: en error solo va el valor
        # que no encaja.
        if nodo.tipo != "salida":
            errores = resultado.num_filas_error
            if errores:
                texto += f", {errores} en error"
            if resultado.descartadas:
                texto += (
                    f", {resultado.descartadas} "
                    f"{'descartada' if resultado.descartadas == 1 else 'descartadas'}"
                )
        if resultado.reutilizado:
            texto += " (ya estaba al día, sin recalcular)"
        return texto + "."

    def _preparar_resultados_guardados(
        self,
        proyecto_id: str,
        ejecucion_id: str,
        nodos: list,
        resultados: dict,
        huellas: dict[str, tuple[dict, str]],
        salida_por_nodo: dict,
        fecha: datetime,
    ) -> list[ResultadoPaso]:
        """Aplica el presupuesto del almacén a los resultados de ejecutar.

        Salidas siempre enteras; pasos intermedios enteros hasta 200.000
        filas y 32 MiB, y el proyecto hasta 512 MiB con prioridad a las
        salidas. Por encima: conteos exactos y muestra de 1.000 filas
        etiquetada como resumen, nunca un recorte en silencio.

        Args:
            proyecto_id: id del proyecto.
            ejecucion_id: id de la ejecución.
            nodos: nodos en orden del lienzo.
            resultados: resultado por nodo.
            huellas: componentes y huella por nodo.
            salida_por_nodo: salida por id de nodo salida.
            fecha: cuándo terminó la ejecución.

        Returns:
            Resultados listos para guardar.
        """
        preparados: dict[str, dict] = {}
        for nodo in nodos:
            resultado = resultados[nodo.id]
            if resultado.reutilizado and resultado.estado in ("completado", "parcial"):
                # Ya está guardado y al día: ni copiar ni serializar sus
                # filas otra vez; guardar_ejecucion lo salta.
                preparados[nodo.id] = {
                    "nodo": nodo,
                    "resultado": resultado,
                    "filas": [],
                    "filas_error": [],
                    "detalle_descartadas": [],
                    "bytes": 0,
                    "completo": True,
                }
                continue
            filas = [dict(fila) for fila in resultado.tabla.filas]
            filas_error = [
                {
                    "fila": dict(error.fila),
                    "columnas_malas": list(error.columnas_malas),
                    "motivo": error.motivo,
                    # Lo descartado a propósito viaja por la salida
                    # incorrecta marcado: al volver del almacén sigue
                    # sin contar ni nombrarse «en error».
                    **({"descartada": True} if error.descartada else {}),
                }
                for error in resultado.filas_error
            ]
            # Apartadas a propósito con motivo concreto: se guardan
            # las primeras (tope de muestra del almacén) para
            # enseñarlas al tocar; el conteo exacto va en
            # ``descartadas`` y no se finge detalle que no quedó.
            detalle_descartadas = [
                {
                    "fila": dict(apartada.fila),
                    "motivo": apartada.motivo,
                    "numero": apartada.numero,
                }
                for apartada in resultado.detalle_descartadas[
                    :FILAS_MUESTRA_ALMACEN
                ]
            ]
            preparados[nodo.id] = {
                "nodo": nodo,
                "resultado": resultado,
                "filas": filas,
                "filas_error": filas_error,
                "detalle_descartadas": detalle_descartadas,
                "bytes": tamano_serializado(filas, filas_error, detalle_descartadas),
                "completo": True,
            }
        # Presupuesto por paso (las salidas van enteras siempre).
        for nodo in nodos:
            datos = preparados[nodo.id]
            if nodo.tipo == "salida" or datos["resultado"].estado not in (
                "completado",
                "parcial",
            ):
                continue
            total_filas = len(datos["filas"]) + len(datos["filas_error"])
            if total_filas > MAX_FILAS_PASO_COMPLETO or datos["bytes"] > MAX_BYTES_PASO_COMPLETO:
                datos["completo"] = False
        # Presupuesto del proyecto: salidas primero, luego el resto.
        orden_presupuesto = [n for n in nodos if n.tipo == "salida"] + [
            n for n in nodos if n.tipo != "salida"
        ]
        gastado = 0
        for nodo in orden_presupuesto:
            datos = preparados[nodo.id]
            if datos["resultado"].estado not in ("completado", "parcial"):
                continue
            if nodo.tipo != "salida" and gastado + datos["bytes"] > MAX_BYTES_PROYECTO:
                datos["completo"] = False
            if datos["completo"]:
                gastado += datos["bytes"]
        guardados: list[ResultadoPaso] = []
        for nodo in nodos:
            datos = preparados[nodo.id]
            resultado = datos["resultado"]
            completo = datos["completo"] and resultado.estado in (
                "completado",
                "parcial",
            )
            filas_guardadas = datos["filas"] if completo else datos["filas"][:FILAS_MUESTRA_ALMACEN]
            errores_guardados = (
                datos["filas_error"] if completo else datos["filas_error"][:FILAS_MUESTRA_ALMACEN]
            )
            detalle_guardado = datos["detalle_descartadas"][:FILAS_MUESTRA_ALMACEN]
            avisos = list(resultado.avisos)
            if resultado.estado in ("completado", "parcial") and not completo:
                avisos.append(
                    "Este paso es muy grande: se guardan los conteos exactos "
                    f"y una muestra de {FILAS_MUESTRA_ALMACEN} filas. La "
                    "salida sí se guarda entera."
                )
            componentes, huella = huellas[nodo.id]
            if resultado.cuentas_dentro:
                # Las cuentas de los pasos de dentro viajan con el
                # resultado guardado de su caja (no guardan resultado
                # propio): sin esto, tras ejecutar su panel no puede
                # enseñar su cuenta. No forman parte de la huella, ya
                # calculada, y el motivo de cambio no las mira.
                componentes = {
                    **componentes,
                    "cuentas_dentro": resultado.cuentas_dentro,
                }
            salida = salida_por_nodo.get(nodo.id)
            guardados.append(
                ResultadoPaso(
                    id=_nuevo_id(),
                    proyecto_id=proyecto_id,
                    ejecucion_id=ejecucion_id,
                    nodo_id=nodo.id,
                    salida_id=salida.id if salida else None,
                    huella=huella,
                    componentes=componentes,
                    estado=resultado.estado,
                    columnas=tuple(resultado.tabla.columnas),
                    creado_en=fecha,
                    filas=tuple(filas_guardadas),
                    filas_error=tuple(errores_guardados),
                    filas_entrada=resultado.filas_entrada,
                    filas_salida=resultado.num_filas_salida,
                    total_filas_error=resultado.num_filas_error,
                    errores_previos=resultado.errores_previos,
                    descartadas=resultado.descartadas,
                    detalle_descartadas=tuple(detalle_guardado),
                    avisos=tuple(avisos),
                    completo=completo,
                    # Completo: el tamaño ya se calculó para el
                    # presupuesto; no serializar 100.000 filas otra vez.
                    bytes_guardados=(
                        datos["bytes"]
                        if completo
                        else tamano_serializado(
                            filas_guardadas, errores_guardados, detalle_guardado
                        )
                    ),
                    duracion_ms=resultado.duracion_ms,
                    reutilizado=resultado.reutilizado,
                )
            )
        return guardados

    @staticmethod
    def _resultado_nodo_desde_guardado(
        guardado: ResultadoPaso, *, con_filas: bool = True
    ) -> ResultadoNodo:
        """Reconstruye el resultado de un nodo desde el almacén.

        Args:
            guardado: resultado guardado, con filas o solo metadatos.
            con_filas: si es ``False``, el resultado lleva los conteos
                exactos guardados sin cargar las filas (nadie aguas
                abajo las necesita en esta pasada).

        Returns:
            ResultadoNodo equivalente al de ejecutar, sin recalcular.
        """
        tabla = Tabla(
            columnas=tuple(guardado.columnas),
            filas=tuple(dict(fila) for fila in guardado.filas) if con_filas else (),
        )
        filas_error = (
            tuple(
                FilaError(
                    fila=dict(error["fila"]),
                    columnas_malas=tuple(error.get("columnas_malas") or ()),
                    motivo=str(error.get("motivo") or ""),
                    descartada=bool(error.get("descartada")),
                )
                for error in guardado.filas_error
            )
            if con_filas
            else ()
        )
        detalle_descartadas = (
            tuple(
                FilaApartada(
                    fila=dict(apartada.get("fila") or {}),
                    motivo=str(apartada.get("motivo") or "Apartada a propósito."),
                    numero=apartada.get("numero")
                    if isinstance(apartada.get("numero"), int)
                    and not isinstance(apartada.get("numero"), bool)
                    and apartada.get("numero") >= 1
                    else None,
                )
                for apartada in guardado.detalle_descartadas
            )
            if con_filas
            else ()
        )
        return ResultadoNodo(
            tabla,
            filas_error,
            tuple(guardado.avisos),
            guardado.descartadas,
            guardado.nodo_id,
            guardado.errores_previos,
            detalle_descartadas=detalle_descartadas,
            estado=guardado.estado
            if guardado.estado in ("completado", "parcial")
            else "completado",
            motivo=next(
                (aviso for aviso in guardado.avisos if aviso.startswith("Completado para")),
                "",
            ),
            filas_entrada=guardado.filas_entrada,
            duracion_ms=guardado.duracion_ms,
            reutilizado=True,
            cuentas_dentro=guardado.componentes.get("cuentas_dentro") or None,
            filas_salida_guardadas=None if con_filas else guardado.filas_salida,
            filas_error_guardadas=None if con_filas else guardado.total_filas_error,
        )

    def _guardado_y_vigencia(
        self, proyecto_id: str, nodo_id: str, *, con_filas: bool = True
    ) -> tuple[ResultadoPaso | None, dict]:
        """Último resultado completado guardado de un nodo y su vigencia.

        Args:
            proyecto_id: id del proyecto.
            nodo_id: id del nodo.
            con_filas: si se cargan las filas guardadas.

        Returns:
            Par (resultado guardado o ``None``, vigencia del nodo).
        """
        nodos, conexiones = self.repo.cargar_flujo(proyecto_id)
        resultados = self.repo.listar_resultados_paso(proyecto_id)
        vigencia = self._vigencia_nodos(proyecto_id, nodos, conexiones, resultados)
        completados, _intentos = self._completados_vigentes(
            proyecto_id, nodos, conexiones, resultados
        )
        guardado = completados.get(nodo_id)
        if guardado is not None and con_filas:
            guardado = (
                self.repo.resultado_por_huella(proyecto_id, nodo_id, guardado.huella) or guardado
            )
        return guardado, vigencia.get(nodo_id, _estado_datos("sin_ejecutar"))

    def _exigir_salida_al_dia(self, proyecto_id: str, salida: Salida) -> ResultadoPaso:
        """Exige resultado guardado al día para guardar en base de datos.

        Args:
            proyecto_id: id del proyecto.
            salida: salida que se quiere guardar fuera.

        Returns:
            El resultado guardado vigente, entero.

        Raises:
            ValueError: en llano, si nunca se ejecutó, hay cambios sin
                ejecutar o la última ejecución falló: no se guarda en
                una base de datos creyendo que es lo nuevo.
        """
        guardado, vigencia = self._guardado_y_vigencia(proyecto_id, salida.nodo_id)
        nombre_visible = self._nombre_visible_salida(proyecto_id, salida)
        if vigencia["codigo"] == "actual" and guardado is not None:
            return guardado
        if vigencia["codigo"] == "parcial":
            raise ValueError(
                f"La salida «{nombre_visible}» está parcial "
                f"({vigencia.get('motivo') or 'no se completó para todos los valores'}): "
                "no se guarda en la base de datos un resultado a medias. "
                "Corrige el valor que falla en «3 · Trabajo» y vuelve a ejecutar."
            )
        if vigencia["codigo"] == "sin_ejecutar":
            raise ValueError(
                f"La salida «{nombre_visible}» todavía no tiene resultado: "
                "pulsa «▶ Ejecutar» en «3 · Trabajo» y "
                "después guarda en la base de datos."
            )
        if vigencia["codigo"] == "error":
            raise ValueError(
                f"La salida «{nombre_visible}» no se puede guardar en la "
                "base de datos: la última ejecución falló en su camino. "
                "Corrige el paso en «3 · Trabajo», vuelve a ejecutar y "
                "después guarda."
            )
        raise ValueError(
            f"La salida «{nombre_visible}» tiene cambios sin ejecutar "
            f"({vigencia.get('motivo') or 'cambió el flujo'}): pulsa "
            "«▶ Ejecutar» en «3 · Trabajo» para guardar "
            "en la base de datos el resultado nuevo, no el anterior."
        )

    def liberar_espacio_resultados(self, proyecto_id: str) -> dict:
        """Borra los resultados guardados del proyecto, no el registro.

        Args:
            proyecto_id: id del proyecto.

        Returns:
            Dict con los bytes liberados y el texto en llano.
        """
        self._proyecto_o_error(proyecto_id)
        self._comprobar_no_ejecutando(proyecto_id)
        liberados = self.repo.liberar_resultados(proyecto_id)
        return {
            "bytes_liberados": liberados,
            "mensaje": "Resultados guardados borrados.",
        }
