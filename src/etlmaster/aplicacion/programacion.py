"""Programaciones: crear, editar y dejar la pasada lista.

Horario, cadencia y avisos de la última pasada, con la frase
que la persona lee en Programar antes de guardar nada.
"""

from dataclasses import replace
from datetime import datetime
from pathlib import Path
from typing import Any

from etlmaster.dashboard.ejecucion import numero_es
from etlmaster.dashboard.limites import FILAS_MUESTRA_PANEL, FILAS_PROMETIDAS, supera_limite_filas
from etlmaster.datos.registro import (
    ACTOR_PROGRAMACION_OBJ,
    TEXTO_PROGRAMACION_REGISTRO,
    con_actor_registro,
)
from etlmaster.dominio.programadas import EjecucionProgramada, Programacion
from etlmaster.programacion.programacion import (
    Horario,
    etiqueta_hora_sistema,
    nombre_zona,
    proxima_ejecucion,
    texto_instante,
)

from .comun import _nuevo_id
from .resumenes import _cadencia_dias_fuente


class _Programacion:
    @staticmethod
    def _paso_foto_pasada(resultado: dict) -> str:
        """Paso de foto de cierre de la pasada buena, en llano."""
        if resultado.get("fotos_cierre_declaracion"):
            return "Foto de cierre: " + resultado["fotos_cierre_declaracion"]
        creadas = resultado.get("fotos_historicas_creadas") or []
        anuncios = [
            str(foto.get("anuncio")) for foto in creadas
            if isinstance(foto, dict) and foto.get("anuncio")
        ]
        if anuncios:
            return "Foto de cierre: " + " ".join(anuncios)
        if resultado.get("fotos_cierre_sin_panel"):
            return (
                "Foto de cierre: no hay panel guardado en el "
                "Dashboard, así que no había foto de cierre que "
                "comprobar ni guardar en esta pasada; cuando "
                "guardes un panel, su foto de cierre se "
                "comprobará en la pasada buena y se conservará "
                "13 meses desde su fecha real de toma."
            )
        return (
            "Foto de cierre comprobada en esta misma pasada: "
            "ninguna foto nueva tocaba (el periodo sigue abierto o "
            "ya estaba guardada); las fotos se conservan 13 meses "
            "desde su fecha real de toma."
        )

    @staticmethod
    def _paso_avisos_pasada(resultado: dict) -> str:
        """Paso de avisos de la pasada buena, en llano."""
        avisos = resultado.get("avisos_evaluados") or {}
        # Si la evaluación falló por
        # dentro, el paso declara ese fallo; nunca «sin reglas»
        # habiendo reglas (la declaración ya venía generada).
        if avisos.get("fallo_interno"):
            return "Avisos: " + (
                avisos.get("declaracion")
                or "No se han podido comprobar los avisos en esta "
                   "pasada; se comprobarán al entrar en el Dashboard.")
        comprobaciones = avisos.get("comprobaciones") or []
        abiertos = avisos.get("episodios_abiertos") or []
        # Re-comprobar un episodio que sigue abierto lo actualiza,
        # pero no es un cambio de episodio: solo abrir o resolver
        # cuenta como cambio en el historial.
        cambios = [
            cambio for cambio in (avisos.get("cambios") or [])
            if isinstance(cambio, dict)
            and cambio.get("accion") in ("abierto", "resuelto")]
        cuando = avisos.get("comprobada_texto") or ""
        if not comprobaciones:
            return (
                "Avisos comprobados en esta misma pasada"
                + (f" el {cuando}" if cuando else "")
                + ": sin reglas de aviso que comprobar en este proyecto."
            )
        if cambios:
            texto_cambios = (
                f" y {len(cambios)} "
                + ("cambio" if len(cambios) == 1 else "cambios")
                + " de episodio en esta pasada")
        else:
            texto_cambios = (
                " y ningún episodio nuevo ni resuelto en esta "
                "pasada (solo re-comprobación)")
        return (
            f"Avisos comprobados en esta misma pasada"
            + (f" el {cuando} (fecha real de comprobación)" if cuando else "")
            + f": {len(comprobaciones)} "
            + ("regla comprobada" if len(comprobaciones) == 1
               else "reglas comprobadas")
            + f", {len(abiertos)} "
            + ("episodio abierto" if len(abiertos) == 1
               else "episodios abiertos")
            + texto_cambios
            + ", sin duplicar episodios."
        )

    def _paso_limite_pasada(self, proyecto_id: str) -> str | None:
        """Límite desatendido declarado, o ``None`` si no toca.

         Sin persona delante no se espera ninguna
        elección. Si una salida supera las filas probadas, la
        pasada ejecuta y guarda entero igual, y al abrir el
        Dashboard manda la muestra guardada declarada de siempre
        (ninguna cifra de la muestra es el total, sin comparación
        contra la muestra); nunca totales fingidos.
        """
        try:
            resultados = self.repo.listar_resultados_paso(proyecto_id)
        except Exception:
            return None
        vistos: set[str] = set()
        mayor = 0
        for resultado in resultados:
            if not resultado.salida_id or resultado.nodo_id in vistos:
                continue
            vistos.add(resultado.nodo_id)
            mayor = max(mayor, int(resultado.filas_salida or 0))
        if not supera_limite_filas(mayor):
            return None
        return (
            "Límite del Dashboard sin persona delante: una salida "
            f"tiene {numero_es(mayor)} filas, por encima de las "
            f"{numero_es(FILAS_PROMETIDAS)} probadas. La pasada no "
            "ha esperado ninguna elección: ha ejecutado y guardado "
            "el resultado entero, y al abrir el Dashboard se "
            "trabajará con la muestra guardada declarada de "
            f"{numero_es(FILAS_MUESTRA_PANEL)} filas repartidas "
            "hasta que elijas otra salida allí; ninguna cifra de "
            "la muestra es el total y no se compara contra la "
            "muestra.")

    def _registrar_pasada_en_registro(
        self, programacion: Programacion, vez: EjecucionProgramada,
        resumen_corto: str,
    ) -> None:
        """Una línea de registro por pasada, firmada programación.

         Firma distinguible «la programación
        automática», una sola línea resumen por pasada y sin
        secretos, rutas ni direcciones de red. La línea y el
        detalle no repiten el nombre libre de la programación
genérico más su id, y el nombre
        con su historial por pasos queda en «6 · Programar»,
        que es donde se sigue qué programación fue. Si guardar
        falla, se declara al listar el registro sin deshacer la
        pasada ya hecha.
        """
        try:
            with con_actor_registro(ACTOR_PROGRAMACION_OBJ):
                self.registrar_hecho_registro(
                    "pasada_programada",
                    resumen_corto,
                    proyecto_id=programacion.proyecto_id,
                    resultado=(
                        "hecho" if vez.estado == "terminada" else "fallo"),
                    detalle={
                        "programacion": TEXTO_PROGRAMACION_REGISTRO,
                        "programacion_id": programacion.id,
                        "estado_pasada": vez.estado,
                        "origen": vez.origen,
                        # Nombre del archivo dejado (sin ruta,
                        # como el resto del registro) o que la
                        # entrega falló; la ruta completa y el
                        # motivo quedan en el historial.
                        **({"destino_archivo": Path(
                            vez.destino_archivo).name}
                           if vez.destino_archivo else {}),
                        **({"destino_entregado": False}
                           if vez.destino_error else {}),
                    },
                    fecha=vez.terminada_en or self._ahora(),
                )
        except Exception:
            self._fallo_registro_declaracion = (
                "La línea de una pasada programada no se pudo guardar "
                "en el registro; la pasada no se ha deshecho por eso. "
                "Revisa el espacio en disco: el registro volverá a "
                "guardar cuando pueda.")

    def _aviso_ultima_pasada(self, proyecto_id: str) -> dict | None:
        """Aviso persistente de pasada fallida u omitida, o ``None``.

         El aviso se ve al entrar en el
        proyecto, en el resumen de Proyectos y en Programar, y solo lo limpia
        una pasada buena de verdad (``terminada``): una terminada
        con errores de rama, una omitida posterior o ejecutar a
        mano no lo borran, porque la fuente puede seguir rota y
        las cifras seguir siendo las viejas. Si hay un fallo sin
        limpiar manda su texto (qué no se importó y por qué); si
        solo hay omitidas tras la última buena, manda la omitida
        más reciente con su motivo: una pasada buena cuyo
        archivo no se pudo dejar en la carpeta destino también
        avisa (las cifras sí son nuevas; la entrega no se finge) y
        solo lo limpia una entrega buena posterior de esa misma
        programación o quitar su destino. el aviso es de la declaración de destino
        que falló; quitarla y redeclarar un destino (o cambiar la
        carpeta o la salida) no resucita el aviso viejo, y editar
        nombre u horario con el mismo destino no lo limpia. El
        historial anterior a la 0027 (sin versión) es la
        declaración legada, versión cero: avisa hasta la primera
        redeclaración, que ya sube la versión.
        """
        zona = self._zona_programar()
        # (marca, posición en su historial): a igual instante manda
        # el orden real de cierre, no la marca sola; una buena y
        # una fallida en el mismo segundo no esconden el aviso.
        ultimo_error = None
        ultima_omitida = None
        ultima_buena = None
        ultimo_destino_fallido = None
        entregas_buenas: list[tuple] = []
        try:
            programaciones = self.repo.listar_programaciones(proyecto_id)
        except Exception:
            # Esquema anterior a Programar (migración a medias):
            # no hay aviso que enseñar y entrar en el proyecto o
            # en el Dashboard no se rompe por buscarlo.
            return None
        for programacion in programaciones:
            for posicion, vez in enumerate(
                self.repo.listar_ejecuciones_programadas(
                    programacion.id, limite=500)
            ):
                marca = vez.terminada_en or vez.iniciada_en or vez.prevista_para
                candidato = (marca, posicion, programacion, vez)
                if vez.estado == "con_error":
                    if ultimo_error is None or (marca, -posicion) > (
                            ultimo_error[0], -ultimo_error[1]):
                        ultimo_error = candidato
                elif vez.estado == "omitida":
                    if ultima_omitida is None or (marca, -posicion) > (
                            ultima_omitida[0], -ultima_omitida[1]):
                        ultima_omitida = candidato
                elif vez.estado == "terminada":
                    if ultima_buena is None or (marca, -posicion) > (
                            ultima_buena[0], -ultima_buena[1]):
                        ultima_buena = candidato
                    if vez.destino_archivo:
                        entregas_buenas.append(candidato)
                    if vez.destino_error \
                            and programacion.destino is not None \
                            and (vez.destino_version or 0) \
                            == programacion.destino_version and (
                            ultimo_destino_fallido is None or (
                                marca, -posicion) > (
                                ultimo_destino_fallido[0],
                                -ultimo_destino_fallido[1])):
                        ultimo_destino_fallido = candidato
                # terminada_con_errores y en_curso ni crean ni
                # limpian el aviso: solo la pasada buena limpia.
        elegido = None
        for candidato in (ultimo_error, ultima_omitida):
            if candidato is None:
                continue
            if ultima_buena is not None and (
                ultima_buena[0] > candidato[0]
                or (ultima_buena[0] == candidato[0]
                    and ultima_buena[2].id == candidato[2].id
                    and ultima_buena[1] < candidato[1])
            ):
                continue
            elegido = candidato
            break
        destino_elegido = None
        if ultimo_destino_fallido is not None:
            marca_fallo, posicion_fallo, prog_fallo, _vez_fallo = (
                ultimo_destino_fallido)
            limpio = any(
                entrega[2].id == prog_fallo.id and (
                    entrega[0] > marca_fallo
                    or (entrega[0] == marca_fallo
                        and entrega[1] < posicion_fallo))
                for entrega in entregas_buenas)
            if not limpio:
                destino_elegido = ultimo_destino_fallido
        if destino_elegido is not None and (
                elegido is None
                or (destino_elegido[0], -destino_elegido[1])
                >= (elegido[0], -elegido[1])):
            _marca, _posicion, programacion, vez = destino_elegido
            lineas = [
                linea for linea in (vez.resumen or "").split("\n")
                if linea.startswith("Destino en carpeta:")
                or linea.startswith("Aviso:")]
            return {
                "programacion_id": programacion.id,
                "programacion_nombre": programacion.nombre,
                "programacion_activa": programacion.activa,
                "estado": vez.estado,
                # El tipo manda en tarjeta
                # y franja; esta pasada sí se ejecutó.
                "tipo": "destino_no_dejado",
                "titulo": (
                    "La última pasada fue buena, pero el resultado "
                    "no se dejó en la carpeta destino"),
                "etiqueta": "⚠ Resultado no dejado en la carpeta",
                "prevista_texto": texto_instante(
                    vez.prevista_para, zona),
                "texto": "\n".join(lineas) or (
                    "Destino en carpeta: NO se ha dejado el "
                    f"archivo: {vez.destino_error}. Las cifras "
                    "nuevas sí quedan guardadas en ETLMaster."),
                "ultima_buena_texto": (
                    texto_instante(ultima_buena[0], zona)
                    if ultima_buena else None),
                "aviso_al_entrar_texto": self._texto_aviso_al_entrar(),
            }
        if elegido is None:
            return None
        _marca, _posicion, programacion, vez = elegido
        return {
            "programacion_id": programacion.id,
            "programacion_nombre": programacion.nombre,
            "programacion_activa": programacion.activa,
            "estado": vez.estado,
            "tipo": "no_ejecutada",
            "titulo": "La última pasada programada no se ejecutó",
            "etiqueta": self._etiqueta_ejecucion_programada(vez.estado),
            "prevista_texto": texto_instante(vez.prevista_para, zona),
            "texto": vez.error or "La última pasada no se pudo ejecutar.",
            "ultima_buena_texto": (
                texto_instante(ultima_buena[0], zona)
                if ultima_buena else None),
            "aviso_al_entrar_texto": self._texto_aviso_al_entrar(),
        }

    def _texto_aviso_al_entrar(self) -> str:
        """Dónde espera el aviso de la pasada fallida.

        En servidor no hay notificación del sistema para quien
        entra desde su equipo ni correo: el aviso persistente en
        el proyecto (tarjeta al entrar en la cuenta, franja,
        resumen de Proyectos y Programar) es el aviso, declarado como tal.
        """
        if self.modo_servidor:
            return (
                "El aviso te espera en el proyecto hasta la "
                "próxima pasada buena; nunca por correo.")
        return (
            "El aviso queda en el proyecto hasta la próxima "
            "pasada buena; nunca por correo.")

    def listar_programaciones(self, proyecto_id: str) -> dict:
        """Programaciones, fuentes de la pasada y límite declarado.

        Args:
            proyecto_id: id del proyecto activo.

        Returns:
            Dict con las programaciones e historial, las fuentes
            necesarias con su clase en llano y su mesa, el
            aviso de la última pasada fallida si lo hay, la zona del
            sistema detectada y los textos de límite que la pestaña
            enseña tal cual (traer+ejecutar, completa o nada, con la
            app abierta, el segundo plano local o el servidor en
            marcha, sin correo).
        """
        self._proyecto_o_error(proyecto_id)
        zona = self._zona_programar()
        if self.modo_servidor:
            maximo = max(1, int(getattr(
                self, "max_pasadas_simultaneas_servidor", 2) or 2))
            limite = (
                "En el servidor se ejecuta sola a su hora, aunque "
                "tu equipo esté apagado. Si el servidor se para, "
                "la vez queda apuntada como omitida.")
        else:
            limite = (
                "Con la aplicación abierta o el programador en "
                "segundo plano («etlmaster programador»). Con el "
                "equipo apagado no corre: la vez queda apuntada "
                "como no ejecutada."
                + (" El segundo plano ya está en marcha."
                   if getattr(self, "programador_externo", False)
                   else ""))
        return {
            "zona_horaria": nombre_zona(zona),
            "etiqueta_hora": etiqueta_hora_sistema(zona),
            "modo_servidor": self.modo_servidor,
            # Servidor declarado en datos, no solo en el
            # texto largo: turno, cuota y aviso tal como son.
            "servidor": (
                {
                    "corre_sin_ventana": True,
                    "max_pasadas_simultaneas": max(1, int(getattr(
                        self, "max_pasadas_simultaneas_servidor",
                        2) or 2)),
                    "una_pasada_por_cuenta": True,
                    "espera_turno_no_omite": True,
                    "cuota_manda_en_pasada_y_destino": True,
                    "notificacion_sistema_disponible": False,
                    "correo": False,
                    "texto": (
                        "Corre en el servidor sin ventana. Si "
                        "falla, el aviso te espera en el proyecto; "
                        "nunca por correo."),
                } if self.modo_servidor else None),
            # Segundo plano local declarado en datos, como el
            # corre sin ventana con el equipo
            # encendido, un solo programador por base, arranque a
            # mano hoy e instalador para el arranque con la sesión.
            "segundo_plano": (
                None if self.modo_servidor else {
                    "corre_sin_ventana": True,
                    "comando": "etlmaster programador",
                    "un_solo_programador_por_base": True,
                    "programador_externo_en_marcha": bool(getattr(
                        self, "programador_externo", False)),
                    "arranque_automatico_sesion": False,
                    "correo": False,
                    "texto": (
                        "Con la aplicación abierta o el programador "
                        "en segundo plano («etlmaster programador»). "
                        "Con el equipo apagado no corre."),
                }),
            "programaciones": [
                self._programacion_dict(p) for p in self.repo.listar_programaciones(proyecto_id)
            ],
            # Una fila ilegible se salta sin bloquear a las demás,
            # pero se declara aquí con su nombre para poder verla
            # y eliminarla desde la pestaña.
            "programaciones_ilegibles": [
                {
                    "id": ilegible["id"],
                    "nombre": ilegible["nombre"],
                    "texto": (
                        "Esta programación guardada no se puede leer "
                        "(puede estar dañada o editada a mano): no se "
                        "ejecutará y no bloquea a las demás. Puedes "
                        "eliminarla."),
                }
                for ilegible in (
                    self.repo.listar_programaciones_ilegibles(proyecto_id)
                    if hasattr(
                        self.repo, "listar_programaciones_ilegibles")
                    else [])
            ],
            "fuentes": [
                {
                    "id": fuente.id,
                    "nombre": fuente.nombre,
                    "origen": fuente.origen,
                    "clase_pasada": self._clase_pasada(fuente),
                    "texto_pasada": self._texto_clase_pasada(fuente),
                    "cadencia_dias": _cadencia_dias_fuente(fuente),
                    "texto_cadencia": self._texto_cadencia_pasada(fuente),
                    "mesa": self._mesa_fuente(fuente),
                    "llave_guardada": self._llave_marcada_guardada(fuente),
                }
                for fuente in self._fuentes_necesarias_pasada(proyecto_id)
            ],
            "aviso_ultima_pasada": self._aviso_ultima_pasada(proyecto_id),
            "reintento": {
                "veces": 1,
                "espera_segundos": self.espera_reintento_pasada_segundos,
                "texto": (
                    "Si al traer falla la conexión o el archivo está "
                    "bloqueado o a medio guardar, se reintenta una "
                    "sola vez en toda la pasada tras esperar "
                    + self._texto_segundos_pasada(
                        self.espera_reintento_pasada_segundos)
                    + " y consta en el historial; nunca se reintenta "
                    "una escritura ni una ejecución ya empezada."),
            },
            "duracion_maxima": {
                "segundos": self.duracion_maxima_pasada_segundos,
                "texto": (
                    "Tope de duración de cada pasada: "
                    + self._texto_segundos_pasada(
                        self.duracion_maxima_pasada_segundos)
                    + "; al alcanzarlo se detiene entre fuentes, "
                    "entre registros de carga y entre pasos, "
                    "retirando cualquier carga nueva si lo "
                    "alcanza registrando, y el resultado anterior "
                    "se conserva."),
            },
            "limite": limite,
            "que_hace": (
                "Trae las fuentes del proyecto y lo ejecuta "
                "entero. Si una no llega, no se importa ninguna "
                "y las cifras quedan como estaban."),
            "salidas_destino": [
                {
                    "id": salida.id,
                    "nombre": self._nombre_visible_salida(
                        proyecto_id, salida),
                }
                for salida in self.repo.listar_salidas(proyecto_id)
            ],
        }

    @staticmethod
    def _hora_desde_texto(texto: object) -> tuple[int, int]:
        """Una hora «HH:MM» de pared, con error en llano si no encaja."""
        partes = str(texto or "").strip().split(":")
        try:
            hora, minuto = int(partes[0]), int(partes[1])
            if len(partes) != 2:
                raise ValueError
        except (ValueError, IndexError):
            raise ValueError(
                "Elige la hora como HH:MM, por ejemplo 07:30, en hora del sistema de este equipo."
            ) from None
        return hora, minuto

    @classmethod
    def _horario_desde_datos(cls, datos: dict) -> Horario:
        """Horario desde lo que manda la interfaz, con errores en llano.

        Args:
            datos: frecuencia (diaria, laborables, semanal o
                mensual), hora «HH:MM», horas (si viene manda
                sobre hora), dia_semana y dia_mes. Sin horas vale
                la única hora de siempre, como en lo guardado y en
                los archivos de proyecto anteriores.

        Returns:
            El horario validado, horas ordenadas y sin repetir.

        Raises:
            ValueError: si una hora no es «HH:MM» o falta el día que
                pide la frecuencia.
        """
        crudas = datos.get("horas")
        if crudas:
            if isinstance(crudas, (str, bytes)) or not hasattr(crudas, "__iter__"):
                raise ValueError(
                    "Las horas deben venir como lista de horas HH:MM, "
                    "por ejemplo 07:30 y 14:00."
                )
            horas = tuple(cls._hora_desde_texto(texto) for texto in crudas)
            hora, minuto = horas[0]
        else:
            hora, minuto = cls._hora_desde_texto(datos.get("hora"))
            horas = ((hora, minuto),)
        return Horario(
            frecuencia=str(datos.get("frecuencia") or ""),
            hora=hora,
            minuto=minuto,
            dia_semana=datos.get("dia_semana"),
            dia_mes=datos.get("dia_mes"),
            horas=horas,
        )

    def crear_programacion(self, proyecto_id: str, datos: dict) -> dict:
        """Crea una programación activa con su próxima vez calculada.

        Args:
            proyecto_id: id del proyecto activo.
            datos: nombre, frecuencia, hora, dia_semana y dia_mes.

        Returns:
            La programación creada, lista para la interfaz.
        """
        self._proyecto_o_error(proyecto_id)
        ahora = self._ahora()
        horario = self._horario_desde_datos(datos)
        destino = self._destino_desde_datos(proyecto_id, datos)
        programacion = Programacion(
            id=_nuevo_id(),
            proyecto_id=proyecto_id,
            nombre=str(datos.get("nombre") or ""),
            horario=horario,
            activa=True,
            creada_en=ahora,
            proxima_en=proxima_ejecucion(horario, ahora, self._zona_programar()),
            destino=destino,
            destino_version=1 if destino is not None else 0,
        )
        self.repo.guardar_programacion(programacion)
        self._actividad_segura(
            proyecto_id,
            f"Programación creada: «{programacion.nombre}», "
            f"{horario.descripcion(self._zona_programar())}.",
            ahora,
        )
        return self._programacion_dict(programacion)

    def editar_programacion(self, proyecto_id: str, programacion_id: str, datos: dict) -> dict:
        """Edita nombre u horario; la próxima vez se recalcula desde ahora.

        Args:
            proyecto_id: id del proyecto activo.
            programacion_id: id de la programación.
            datos: nombre, frecuencia, hora, dia_semana y dia_mes.

        Returns:
            La programación editada, lista para la interfaz.
        """
        self._proyecto_o_error(proyecto_id)
        actual = self._programacion_o_error(proyecto_id, programacion_id)
        ahora = self._ahora()
        horario = self._horario_desde_datos(datos)
        destino = self._destino_desde_datos(
            proyecto_id, datos, actual=actual.destino)
        editada = Programacion(
            id=actual.id,
            proyecto_id=proyecto_id,
            nombre=str(datos.get("nombre") or actual.nombre),
            horario=horario,
            activa=actual.activa,
            creada_en=actual.creada_en,
            proxima_en=(
                proxima_ejecucion(horario, ahora, self._zona_programar()) if actual.activa else None
            ),
            ultima_en=actual.ultima_en,
            destino=destino,
            destino_version=self._version_destino(
                actual.destino, actual.destino_version, destino),
        )
        self.repo.guardar_programacion(editada)
        return self._programacion_dict(editada)

    def activar_programacion(self, proyecto_id: str, programacion_id: str, activa: bool) -> dict:
        """Activa o pausa una programación.

        Al activar, la próxima vez se calcula desde ahora: lo que
        tocaba mientras estaba pausada no se ejecuta de golpe ni
        queda como omitido, porque pausar fue decisión de la persona.

        Args:
            proyecto_id: id del proyecto activo.
            programacion_id: id de la programación.
            activa: True para activar, False para pausar.

        Returns:
            La programación actualizada, lista para la interfaz.
        """
        self._proyecto_o_error(proyecto_id)
        actual = self._programacion_o_error(proyecto_id, programacion_id)
        ahora = self._ahora()
        actualizada = Programacion(
            id=actual.id,
            proyecto_id=proyecto_id,
            nombre=actual.nombre,
            horario=actual.horario,
            activa=bool(activa),
            creada_en=actual.creada_en,
            proxima_en=(
                proxima_ejecucion(actual.horario, ahora, self._zona_programar()) if activa else None
            ),
            ultima_en=actual.ultima_en,
            destino=actual.destino,
            destino_version=actual.destino_version,
        )
        self.repo.guardar_programacion(actualizada)
        return self._programacion_dict(actualizada)

    def duplicar_programacion(
            self, proyecto_id: str, programacion_id: str) -> dict:
        """Duplica una programación en el mismo proyecto.

        Acotado a propósito: mismo proyecto, así el destino sigue
        declarando una salida de este proyecto y las fuentes y la
        mesas son las mismas; duplicar en otro proyecto
        crearía una programación rota y no se ofrece. La copia
        nace con el mismo horario, destino y estado activa/pausada,
        nombre «(copia)», próxima recalculada desde ahora si está
        activa y sin historial: no ha tocado ninguna vez.

        Returns:
            La copia, lista para la interfaz.
        """
        self._proyecto_o_error(proyecto_id)
        actual = self._programacion_o_error(proyecto_id, programacion_id)
        ahora = self._ahora()
        sufijo = " (copia)"
        nombre = actual.nombre[:200 - len(sufijo)].rstrip() + sufijo
        copia = Programacion(
            id=_nuevo_id(),
            proyecto_id=proyecto_id,
            nombre=nombre,
            horario=actual.horario,
            activa=actual.activa,
            creada_en=ahora,
            proxima_en=(
                proxima_ejecucion(
                    actual.horario, ahora, self._zona_programar())
                if actual.activa else None),
            destino=actual.destino,
            destino_version=1 if actual.destino is not None else 0,
        )
        self.repo.guardar_programacion(copia)
        self._actividad_segura(
            proyecto_id,
            f"Programación duplicada en este proyecto: «{nombre}», "
            f"{actual.horario.descripcion(self._zona_programar())}.",
            ahora,
        )
        return self._programacion_dict(copia)

    def borrar_programacion(self, proyecto_id: str, programacion_id: str) -> dict:
        """Borra una programación y su historial; el proyecto no se toca.

        Antes de borrar guarda en memoria de esta sesión la
        foto entera (programación e historial completo) para poder
        deshacer con ``restaurar_programacion`` sin migración; una
        por proyecto, la última borrada. La ilegible no tiene foto
        legible que restaurar: se borra sin deshacer y se dice.

        Returns:
            Confirmación en llano y si se puede deshacer.
        """
        self._proyecto_o_error(proyecto_id)
        try:
            actual = self._programacion_o_error(proyecto_id, programacion_id)
        except ValueError:
            # La corrupta/ilegible de este proyecto también se puede
            # borrar: es la salida del bloqueo, no hace falta tocar
            # la base de datos a mano. Una id de otro proyecto o
            # inventada sigue fallando en llano.
            ilegibles = (
                self.repo.listar_programaciones_ilegibles(proyecto_id)
                if hasattr(self.repo, "listar_programaciones_ilegibles")
                else [])
            ilegible = next(
                (i for i in ilegibles if i["id"] == programacion_id), None)
            if ilegible is None:
                raise
            self.repo.borrar_programacion(programacion_id)
            return {
                "ok": True,
                "puede_deshacer": False,
                "mensaje": (
                    f"Programación ilegible «{ilegible['nombre']}» "
                    "eliminada."),
            }
        historial = self.repo.listar_ejecuciones_programadas(
            programacion_id, limite=100000)
        self.repo.borrar_programacion(programacion_id)
        self._programaciones_borradas_deshacer[proyecto_id] = {
            "programacion": actual,
            "historial": list(reversed(historial)),
        }
        return {
            "ok": True,
            "puede_deshacer": True,
            "programacion_id": programacion_id,
            "mensaje": f"Programación «{actual.nombre}» eliminada.",
        }

    def restaurar_programacion(
            self, proyecto_id: str, programacion_id: str) -> dict:
        """Deshace el último borrado de este proyecto.

        Restaura la programación con su historial entero. Si estaba
        activa, la próxima se recalcula desde ahora: no resucita una
        hora en el pasado ni se ejecuta de golpe por lo que tocaba
        mientras no existía. Una vez que constaba en curso al
        borrarla se cierra como interrumpida, no queda en curso
        para siempre.

        Raises:
            ValueError: si no hay foto de ese borrado en esta sesión
                o la programación ya existe otra vez.
        """
        self._proyecto_o_error(proyecto_id)
        foto = self._programaciones_borradas_deshacer.get(proyecto_id)
        if foto is None or foto["programacion"].id != programacion_id:
            raise ValueError(
                "Ya no se puede deshacer ese borrado: la foto solo "
                "vive mientras ETLMaster sigue abierto tras borrar "
                "y solo se guarda la última programación borrada "
                "de este proyecto.")
        if any(p.id == programacion_id
               for p in self.repo.listar_programaciones(proyecto_id)):
            raise ValueError(
                "Esa programación ya existe otra vez en este "
                "proyecto: no se restaura encima.")
        actual = foto["programacion"]
        ahora = self._ahora()
        restaurada = Programacion(
            id=actual.id,
            proyecto_id=proyecto_id,
            nombre=actual.nombre,
            horario=actual.horario,
            activa=actual.activa,
            creada_en=actual.creada_en,
            proxima_en=(
                proxima_ejecucion(
                    actual.horario, ahora, self._zona_programar())
                if actual.activa else None),
            ultima_en=actual.ultima_en,
            destino=actual.destino,
            destino_version=actual.destino_version,
        )
        self.repo.guardar_programacion(restaurada)
        for vez in foto["historial"]:
            if vez.estado == "en_curso":
                vez = replace(
                    vez, estado="con_error", terminada_en=ahora,
                    error=(vez.error + "\n" if vez.error else "") +
                    "Esta vez constaba en curso cuando se borró la "
                    "programación; al deshacer el borrado se cierra "
                    "como interrumpida y no se sabe si llegó a "
                    "terminar. Las salidas conservan el último "
                    "resultado completo.")
            self.repo.guardar_ejecucion_programada(vez)
        del self._programaciones_borradas_deshacer[proyecto_id]
        return self._programacion_dict(restaurada)

    def _guardar_programacion_tras_tocar(
        self, programacion: Programacion, prevista: datetime, ahora: datetime
    ) -> None:
        """Avanza la próxima vez tras tocar, sin perder el ritmo.

        La próxima se calcula desde la hora prevista (no desde que
        terminó), así una ejecución larga no desplaza el horario; si
        aun así quedara en el pasado (app cerrada varios días), se
        salta a la primera futura y las veces intermedias no se
        ejecutan de golpe: la omitida ya consta en el historial.

        Si durante la ejecución la persona pausó, editó o borró la
        programación, manda lo que hizo ella: guardar con los datos
        de antes la resucitaba activa, pisaba la edición o recreaba
        la borrada. Solo se anota la última vez sobre lo que haya.
        """
        actual = next(
            (
                guardada
                for guardada in self.repo.listar_programaciones(programacion.proyecto_id)
                if guardada.id == programacion.id
            ),
            None,
        )
        if actual is None:
            return
        if (actual.nombre, actual.horario, actual.activa,
                actual.proxima_en, actual.destino,
                actual.destino_version) != (
            programacion.nombre,
            programacion.horario,
            programacion.activa,
            programacion.proxima_en,
            programacion.destino,
            programacion.destino_version,
        ):
            self.repo.guardar_programacion(
                Programacion(
                    id=actual.id,
                    proyecto_id=actual.proyecto_id,
                    nombre=actual.nombre,
                    horario=actual.horario,
                    activa=actual.activa,
                    creada_en=actual.creada_en,
                    proxima_en=actual.proxima_en,
                    ultima_en=prevista,
                    destino=actual.destino,
                    destino_version=actual.destino_version,
                )
            )
            return
        proxima = proxima_ejecucion(programacion.horario, prevista, self._zona_programar())
        if proxima <= ahora:
            proxima = proxima_ejecucion(programacion.horario, ahora, self._zona_programar())
        self.repo.guardar_programacion(
            Programacion(
                id=programacion.id,
                proyecto_id=programacion.proyecto_id,
                nombre=programacion.nombre,
                horario=programacion.horario,
                activa=programacion.activa,
                creada_en=programacion.creada_en,
                proxima_en=proxima if programacion.activa else None,
                ultima_en=prevista,
                destino=programacion.destino,
                destino_version=programacion.destino_version,
            )
        )

    def _otra_pasada_misma_prevista(
            self, programacion: Programacion,
            prevista: datetime) -> bool:
        """Si otra programación del proyecto ya consta a esta hora.

        Dos programaciones con la misma hora prevista no traen
        dos veces aunque se revisen por separado: la segunda
        revisión encuentra la vez de la primera en el historial.
        """
        for otra in self.repo.listar_programaciones(
                programacion.proyecto_id):
            if otra.id == programacion.id:
                continue
            for vez in self.repo.listar_ejecuciones_programadas(
                    otra.id, limite=500):
                if vez.origen == "programada" and \
                        vez.prevista_para == prevista:
                    return True
        return False

    def _ejecutar_programacion(
        self,
        programacion: Programacion,
        prevista: datetime,
        origen: str,
        *,
        vez_previa: EjecucionProgramada | None = None,
        registro_previo: dict | None = None,
    ) -> EjecucionProgramada:
        """Pasada firmada por la programación, no por la persona.

         Todo lo que la pasada deja en actividad y
        registro (cargas, foto, avisos y su línea resumen) firma
        «la programación automática», distinguible de quien creó
        la programación o pulsó «Ejecutar ahora» para probarla.
        """
        # En servidor la pasada espera su turno (una por
        # cuenta y el máximo simultáneo del servidor) y al llegar
        # revalida la cuenta activa antes de traer nada.
        # El titular recoge la vez y el registro propios que
        # la pasada dé de alta, para darlos de baja al terminar
        # también si algo falla con excepción por el camino (al
        # guardar la vez cerrada, al registrarla…): ningún id
        # propio queda dado de alta para siempre excluyendo en un
        # relevo posterior una fila que ya nadie ejecuta.
        titular: dict[str, Any] = {}
        try:
            with self._turno_pasada(), con_actor_registro(
                    ACTOR_PROGRAMACION_OBJ):
                return self._ejecutar_programacion_interna(
                    programacion, prevista, origen,
                    vez_previa=vez_previa,
                    registro_previo=registro_previo,
                    _titular=titular)
        finally:
            self._baja_vez_propia(titular.get("vez_id"))
            registro_propio = titular.get("registro_propio")
            if registro_propio is not None:
                with self._cerrojo_ejecucion:
                    if self._ejecuciones_en_curso.get(
                            programacion.proyecto_id) is registro_propio:
                        self._ejecuciones_en_curso.pop(
                            programacion.proyecto_id, None)
                self._baja_ejecucion_propia(registro_propio)
