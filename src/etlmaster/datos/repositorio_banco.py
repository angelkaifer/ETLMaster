"""Repositorio SQL: banco de cálculo y programaciones."""


import json
import uuid
from datetime import datetime

from sqlalchemy import (
    delete,
    func,
    insert,
    select,
    update,
)

from etlmaster.dominio.dominio import (
    CableBanco,
    ComponenteBanco,
    EjecucionProgramada,
    PiezaBanco,
    Programacion,
    ResultadoPiezaBanco,
)

from .esquema import (
    _sin_espacio_en_llano,
    tabla_analisis_componentes,
    tabla_analisis_conexiones,
    tabla_analisis_piezas,
    tabla_analisis_resultados,
    tabla_ejecuciones_programadas,
    tabla_programaciones,
)
from .traductores import (
    _cable_banco_de_fila,
    _codificar_valor,
    _componente_banco_de_fila,
    _decodificar_valor,
    _ejecucion_programada_de_fila,
    _fecha_a_texto,
    _pieza_banco_de_fila,
    _programaciones_de_filas,
    _resultado_pieza_de_fila,
)


class _Parte:
    def guardar_banco(
        self, proyecto_id: str, piezas: list[PiezaBanco], cables: list[CableBanco]
    ) -> None:
        """Sustituye atómicamente el grafo del banco de un proyecto.

        Las piezas que continúan se actualizan en sitio para conservar
        su último resultado guardado (la huella decide si sigue al día
        o queda desactualizado); las que ya no están se borran con sus
        cables y resultados en cascada.

        Args:
            proyecto_id: id del proyecto.
            piezas: piezas completas del banco.
            cables: cables completos entre piezas.
        """
        with _sin_espacio_en_llano(), self.motor.begin() as conexion:
            # Los ids de pieza y cable son clave primaria global: si
            # el que llega ya vive en OTRO proyecto (la interfaz genera
            # ids únicos; es robustez de API), se remapea a uno nuevo
            # en vez de reventar con un UNIQUE y un 500 genérico.
            # Guardar funciona y quien lee el banco ve los ids reales.
            ajenas = {
                fila.id
                for fila in conexion.execute(
                    select(tabla_analisis_piezas.c.id).where(
                        tabla_analisis_piezas.c.proyecto_id != proyecto_id
                    )
                ).all()
            }
            mapa_piezas = {
                pieza.id: uuid.uuid4().hex
                for pieza in piezas
                if pieza.id in ajenas
            }
            if mapa_piezas:
                piezas = [
                    PiezaBanco(
                        id=mapa_piezas.get(pieza.id, pieza.id),
                        proyecto_id=pieza.proyecto_id,
                        tipo=pieza.tipo,
                        nombre=pieza.nombre,
                        parametros=dict(pieza.parametros),
                        x=pieza.x,
                        y=pieza.y,
                    )
                    for pieza in piezas
                ]
                cables = [
                    CableBanco(
                        id=cable.id,
                        proyecto_id=cable.proyecto_id,
                        origen_id=mapa_piezas.get(
                            cable.origen_id, cable.origen_id),
                        destino_id=mapa_piezas.get(
                            cable.destino_id, cable.destino_id),
                        puerto_origen=cable.puerto_origen,
                        puerto_destino=cable.puerto_destino,
                        salida=cable.salida,
                        modo=cable.modo,
                    )
                    for cable in cables
                ]
            cables_ajenos = {
                fila.id
                for fila in conexion.execute(
                    select(tabla_analisis_conexiones.c.id).where(
                        tabla_analisis_conexiones.c.proyecto_id != proyecto_id
                    )
                ).all()
            }
            if any(cable.id in cables_ajenos for cable in cables):
                cables = [
                    CableBanco(
                        id=uuid.uuid4().hex
                        if cable.id in cables_ajenos else cable.id,
                        proyecto_id=cable.proyecto_id,
                        origen_id=cable.origen_id,
                        destino_id=cable.destino_id,
                        puerto_origen=cable.puerto_origen,
                        puerto_destino=cable.puerto_destino,
                        salida=cable.salida,
                        modo=cable.modo,
                    )
                    for cable in cables
                ]
            ids_nuevos = [pieza.id for pieza in piezas]
            borrado = delete(tabla_analisis_piezas).where(
                tabla_analisis_piezas.c.proyecto_id == proyecto_id
            )
            if ids_nuevos:
                borrado = borrado.where(tabla_analisis_piezas.c.id.not_in(ids_nuevos))
            conexion.execute(borrado)
            existentes = {
                fila.id
                for fila in conexion.execute(
                    select(tabla_analisis_piezas.c.id).where(
                        tabla_analisis_piezas.c.proyecto_id == proyecto_id
                    )
                ).all()
            }
            for orden, pieza in enumerate(piezas):
                valores = {
                    "id": pieza.id,
                    "proyecto_id": proyecto_id,
                    "tipo": pieza.tipo,
                    "nombre": pieza.nombre,
                    "parametros_json": json.dumps(
                        pieza.parametros, ensure_ascii=False, default=str
                    ),
                    "x": pieza.x,
                    "y": pieza.y,
                    "orden": orden,
                }
                if pieza.id in existentes:
                    conexion.execute(
                        update(tabla_analisis_piezas)
                        .where(tabla_analisis_piezas.c.id == pieza.id)
                        .values(**valores)
                    )
                else:
                    conexion.execute(insert(tabla_analisis_piezas).values(**valores))
            conexion.execute(
                delete(tabla_analisis_conexiones).where(
                    tabla_analisis_conexiones.c.proyecto_id == proyecto_id
                )
            )
            for orden, cable in enumerate(cables):
                conexion.execute(
                    insert(tabla_analisis_conexiones).values(
                        id=cable.id,
                        proyecto_id=proyecto_id,
                        origen_id=cable.origen_id,
                        destino_id=cable.destino_id,
                        puerto_origen=cable.puerto_origen,
                        puerto_destino=cable.puerto_destino,
                        salida=cable.salida,
                        modo=cable.modo,
                        orden=orden,
                    )
                )

    def cargar_banco(self, proyecto_id: str) -> tuple[list[PiezaBanco], list[CableBanco]]:
        """Piezas y cables del banco de un proyecto, en su orden.

        Args:
            proyecto_id: id del proyecto.

        Returns:
            Tupla (piezas, cables); listas vacías si el banco está vacío.
        """
        with self.motor.connect() as conexion:
            piezas = conexion.execute(
                select(tabla_analisis_piezas)
                .where(tabla_analisis_piezas.c.proyecto_id == proyecto_id)
                .order_by(tabla_analisis_piezas.c.orden)
            ).all()
            cables = conexion.execute(
                select(tabla_analisis_conexiones)
                .where(tabla_analisis_conexiones.c.proyecto_id == proyecto_id)
                .order_by(tabla_analisis_conexiones.c.orden)
            ).all()
        return (
            [_pieza_banco_de_fila(fila) for fila in piezas],
            [_cable_banco_de_fila(fila) for fila in cables],
        )

    def guardar_resultados_banco(self, resultados: list[ResultadoPiezaBanco]) -> None:
        """Guarda el último resultado de cada pieza ejecutada.

        Un resultado nuevo sustituye al anterior de su pieza: lo que
        manda para la vigencia es la huella, no el historial.

        Args:
            resultados: resultados recién calculados.
        """
        if not resultados:
            return
        with _sin_espacio_en_llano(), self.motor.begin() as conexion:
            for orden, resultado in enumerate(resultados):
                conexion.execute(
                    delete(tabla_analisis_resultados).where(
                        tabla_analisis_resultados.c.pieza_id == resultado.pieza_id
                    )
                )
                conexion.execute(
                    insert(tabla_analisis_resultados).values(
                        id=resultado.id,
                        proyecto_id=resultado.proyecto_id,
                        pieza_id=resultado.pieza_id,
                        huella=resultado.huella,
                        estado=resultado.estado,
                        datos_json=json.dumps(
                            _codificar_valor(resultado.datos),
                            ensure_ascii=False,
                            default=str,
                        ),
                        creado_en=_fecha_a_texto(resultado.creado_en),
                        orden=orden,
                    )
                )

    def listar_resultados_banco(self, proyecto_id: str) -> list[ResultadoPiezaBanco]:
        """Último resultado guardado de cada pieza del banco.

        Args:
            proyecto_id: id del proyecto.

        Returns:
            Resultados guardados, uno por pieza como máximo.
        """
        with self.motor.connect() as conexion:
            filas = conexion.execute(
                select(tabla_analisis_resultados)
                .where(tabla_analisis_resultados.c.proyecto_id == proyecto_id)
                .order_by(tabla_analisis_resultados.c.orden)
            ).all()
        resultados = []
        for fila in filas:
            resultado = _resultado_pieza_de_fila(fila)
            resultado = ResultadoPiezaBanco(
                id=resultado.id,
                proyecto_id=resultado.proyecto_id,
                pieza_id=resultado.pieza_id,
                huella=resultado.huella,
                estado=resultado.estado,
                datos=_decodificar_valor(resultado.datos),
                creado_en=resultado.creado_en,
            )
            resultados.append(resultado)
        return resultados

    def guardar_componente_banco(self, componente: ComponenteBanco) -> None:
        """Guarda un componente propio del banco, creándolo o en sitio.

        Args:
            componente: componente con su definición declarativa.
        """
        with _sin_espacio_en_llano(), self.motor.begin() as conexion:
            existe = conexion.execute(
                select(tabla_analisis_componentes.c.orden).where(
                    tabla_analisis_componentes.c.id == componente.id
                )
            ).first()
            if existe:
                orden = existe.orden
            else:
                maximo = conexion.execute(
                    select(func.max(tabla_analisis_componentes.c.orden)).where(
                        tabla_analisis_componentes.c.proyecto_id == componente.proyecto_id
                    )
                ).scalar()
                orden = (maximo or 0) + 1
            valores = {
                "id": componente.id,
                "proyecto_id": componente.proyecto_id,
                "nombre": componente.nombre,
                "definicion_json": json.dumps(
                    componente.definicion, ensure_ascii=False, default=str
                ),
                "creado_en": _fecha_a_texto(componente.creado_en),
                "orden": orden,
            }
            if existe:
                conexion.execute(
                    update(tabla_analisis_componentes)
                    .where(tabla_analisis_componentes.c.id == componente.id)
                    .values(**valores)
                )
            else:
                conexion.execute(insert(tabla_analisis_componentes).values(**valores))

    def listar_componentes_banco(self, proyecto_id: str) -> list[ComponenteBanco]:
        """Componentes propios guardados en el proyecto, en orden.

        Args:
            proyecto_id: id del proyecto.

        Returns:
            Componentes reutilizables de la paleta del banco.
        """
        with self.motor.connect() as conexion:
            filas = conexion.execute(
                select(tabla_analisis_componentes)
                .where(tabla_analisis_componentes.c.proyecto_id == proyecto_id)
                .order_by(tabla_analisis_componentes.c.orden)
            ).all()
        return [_componente_banco_de_fila(fila) for fila in filas]

    def borrar_componente_banco(self, componente_id: str) -> None:
        """Borra un componente propio guardado.

        Args:
            componente_id: id del componente a borrar.
        """
        with self.motor.begin() as conexion:
            conexion.execute(
                delete(tabla_analisis_componentes).where(
                    tabla_analisis_componentes.c.id == componente_id
                )
            )

    # -- Programación automática -------------------------------

    def guardar_programacion(self, programacion: Programacion) -> None:
        """Guarda una programación, creándola o actualizándola en sitio.

        Args:
            programacion: programación con su horario y su próxima vez.
        """
        with _sin_espacio_en_llano(), self.motor.begin() as conexion:
            existe = conexion.execute(
                select(tabla_programaciones.c.orden).where(
                    tabla_programaciones.c.id == programacion.id
                )
            ).first()
            if existe:
                orden = existe.orden
            else:
                maximo = conexion.execute(
                    select(func.max(tabla_programaciones.c.orden)).where(
                        tabla_programaciones.c.proyecto_id == programacion.proyecto_id
                    )
                ).scalar()
                orden = (maximo or 0) + 1
            horario = programacion.horario
            valores = {
                "id": programacion.id,
                "proyecto_id": programacion.proyecto_id,
                "nombre": programacion.nombre,
                "frecuencia": horario.frecuencia,
                "hora": horario.hora,
                "minuto": horario.minuto,
                "dia_semana": horario.dia_semana,
                "dia_mes": horario.dia_mes,
                "horas_json": json.dumps(horario.horas_texto),
                "destino_carpeta": (
                    programacion.destino.carpeta
                    if programacion.destino else None),
                "destino_salida_id": (
                    programacion.destino.salida_id
                    if programacion.destino else None),
                "destino_formato": (
                    programacion.destino.formato
                    if programacion.destino else None),
                "destino_personales": (
                    1 if programacion.destino.incluir_personales else 0
                ) if programacion.destino else None,
                "destino_decimal_csv": (
                    programacion.destino.decimal_csv
                    if programacion.destino else None),
                "destino_version": programacion.destino_version,
                "activa": 1 if programacion.activa else 0,
                "creada_en": _fecha_a_texto(programacion.creada_en),
                "proxima_en": (
                    _fecha_a_texto(programacion.proxima_en) if programacion.proxima_en else None
                ),
                "ultima_en": (
                    _fecha_a_texto(programacion.ultima_en) if programacion.ultima_en else None
                ),
                "orden": orden,
            }
            if existe:
                conexion.execute(
                    update(tabla_programaciones)
                    .where(tabla_programaciones.c.id == programacion.id)
                    .values(**valores)
                )
            else:
                conexion.execute(insert(tabla_programaciones).values(**valores))

    def listar_programaciones(self, proyecto_id: str) -> list[Programacion]:
        """Programaciones legibles de un proyecto, en orden de creación.

        Una fila ilegible (corrupta o editada a mano) se salta sin
        tumbar el listado ni bloquear a las demás del proyecto;
        queda declarada en ``listar_programaciones_ilegibles`` para
        enseñarla y poder borrarla, y no se toca sola.

        Args:
            proyecto_id: id del proyecto.

        Returns:
            Programaciones guardadas legibles, activas y pausadas.
        """
        with self.motor.connect() as conexion:
            filas = conexion.execute(
                select(tabla_programaciones)
                .where(tabla_programaciones.c.proyecto_id == proyecto_id)
                .order_by(tabla_programaciones.c.orden)
            ).all()
        return _programaciones_de_filas(filas)[0]

    def listar_programaciones_ilegibles(
            self, proyecto_id: str) -> list[dict]:
        """Filas ilegibles de un proyecto, declaradas para borrarlas.

        Args:
            proyecto_id: id del proyecto.

        Returns:
            Dicts con ``id`` y ``nombre`` (si se lee) de cada fila
            que no se puede traducir a programación.
        """
        with self.motor.connect() as conexion:
            filas = conexion.execute(
                select(tabla_programaciones)
                .where(tabla_programaciones.c.proyecto_id == proyecto_id)
                .order_by(tabla_programaciones.c.orden)
            ).all()
        return _programaciones_de_filas(filas)[1]

    def listar_programaciones_activas(self) -> list[Programacion]:
        """Todas las programaciones activas, para revisar si toca alguna.

        Una fila ilegible (editada a mano o corrupta más allá de la
        lista de horas, que ya cae a su primera hora) se salta solo
        en esta revisión: no deja sin ejecutar a las demás en cada
        pasada; la fila no se borra ni se toca.

        Returns:
            Programaciones activas de todos los proyectos.
        """
        with self.motor.connect() as conexion:
            filas = conexion.execute(
                select(tabla_programaciones)
                .where(tabla_programaciones.c.activa == 1)
                .order_by(tabla_programaciones.c.proxima_en)
            ).all()
        return _programaciones_de_filas(filas)[0]

    def borrar_programacion(self, programacion_id: str) -> None:
        """Borra una programación y su historial en cascada.

        Args:
            programacion_id: id de la programación a borrar.
        """
        with self.motor.begin() as conexion:
            conexion.execute(
                delete(tabla_programaciones).where(tabla_programaciones.c.id == programacion_id)
            )

    def guardar_ejecucion_programada(self, ejecucion: EjecucionProgramada) -> None:
        """Guarda una vez del historial, creándola o cerrándola en sitio.

        Si la programación se borró durante la ejecución, su historial
        se borró con ella a propósito: no se resucita una vez huérfana
        ni revienta la clave foránea en el hilo programador.

        Args:
            ejecucion: la vez que tocaba o se probó, con su resultado.
        """
        with _sin_espacio_en_llano(), self.motor.begin() as conexion:
            sigue = conexion.execute(
                select(tabla_programaciones.c.id).where(
                    tabla_programaciones.c.id == ejecucion.programacion_id
                )
            ).first()
            if sigue is None:
                return
            existe = conexion.execute(
                select(tabla_ejecuciones_programadas.c.orden).where(
                    tabla_ejecuciones_programadas.c.id == ejecucion.id
                )
            ).first()
            if existe:
                orden = existe.orden
            else:
                maximo = conexion.execute(
                    select(func.max(tabla_ejecuciones_programadas.c.orden)).where(
                        tabla_ejecuciones_programadas.c.programacion_id == ejecucion.programacion_id
                    )
                ).scalar()
                orden = (maximo or 0) + 1
            valores = {
                "id": ejecucion.id,
                "programacion_id": ejecucion.programacion_id,
                "proyecto_id": ejecucion.proyecto_id,
                "origen": ejecucion.origen,
                "prevista_para": _fecha_a_texto(ejecucion.prevista_para),
                "estado": ejecucion.estado,
                "iniciada_en": (
                    _fecha_a_texto(ejecucion.iniciada_en) if ejecucion.iniciada_en else None
                ),
                "terminada_en": (
                    _fecha_a_texto(ejecucion.terminada_en) if ejecucion.terminada_en else None
                ),
                "resumen": ejecucion.resumen,
                "error": ejecucion.error,
                "destino_archivo": ejecucion.destino_archivo,
                "destino_error": ejecucion.destino_error,
                "destino_version": ejecucion.destino_version,
                "orden": orden,
            }
            if existe:
                conexion.execute(
                    update(tabla_ejecuciones_programadas)
                    .where(tabla_ejecuciones_programadas.c.id == ejecucion.id)
                    .values(**valores)
                )
            else:
                conexion.execute(insert(tabla_ejecuciones_programadas).values(**valores))

    def listar_ejecuciones_programadas(
        self, programacion_id: str, limite: int = 20
    ) -> list[EjecucionProgramada]:
        """Historial de una programación, de lo más reciente a lo antiguo.

        Args:
            programacion_id: id de la programación.
            limite: cuántas veces como máximo se devuelven.

        Returns:
            Las últimas veces que tocó o se probó, con su resultado.
        """
        with self.motor.connect() as conexion:
            filas = conexion.execute(
                select(tabla_ejecuciones_programadas)
                .where(tabla_ejecuciones_programadas.c.programacion_id == programacion_id)
                .order_by(tabla_ejecuciones_programadas.c.orden.desc())
                .limit(limite)
            ).all()
        return [_ejecucion_programada_de_fila(fila) for fila in filas]

    def cerrar_ejecuciones_programadas_interrumpidas(
        self, fecha: datetime, excluir_ids: tuple[str, ...] = ()
    ) -> None:
        """Cierra en llano las veces que quedaron «en curso» al pararse.

        Lo llama solo quien es dueño del programador: si el
        programador vive en otro proceso, su pasada en curso es suya
        y no se marca interrumpida al abrir la aplicación.

        Args:
            fecha: instante del arranque que detecta la interrupción.
            excluir_ids: veces que este mismo proceso está ejecutando
                ahora (pasada propia en curso): están vivas y no se
                cierran como interrumpidas.
        """
        sentencia = update(tabla_ejecuciones_programadas).where(
            tabla_ejecuciones_programadas.c.estado == "en_curso")
        if excluir_ids:
            sentencia = sentencia.where(
                tabla_ejecuciones_programadas.c.id.not_in(excluir_ids))
        with self.motor.begin() as conexion:
            conexion.execute(
                sentencia.values(
                    estado="con_error",
                    terminada_en=_fecha_a_texto(fecha),
                    error=(
                        "ETLMaster se paró mientras esta ejecución "
                        "programada estaba en marcha; no se sabe si llegó "
                        "a terminar. Las salidas conservan el último "
                        "resultado completo.\n"
                        "Foto de cierre y avisos: no consta que se "
                        "comprobaran en esta vez interrumpida; se "
                        "comprobarán en la próxima pasada buena o al "
                        "entrar en el Dashboard."
                    ),
                )
            )


    # -- Paneles del Dashboard ------------------------------------

