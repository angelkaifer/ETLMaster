"""Repositorio SQL: actividad, registro y ejecuciones."""


import json
from datetime import datetime
from typing import Any

from sqlalchemy import (
    delete,
    func,
    insert,
    select,
    update,
)

from etlmaster.dominio.dominio import (
    Ejecucion,
    ResultadoPaso,
)

from .esquema import (
    _sin_espacio_en_llano,
    tabla_actividad,
    tabla_ejecuciones,
    tabla_filas_resultado,
    tabla_registro,
    tabla_resultados_paso,
)
from .traductores import (
    _codificar_valor,
    _columnas_a_json,
    _columnas_de_json,
    _ejecucion_de_fila,
    _fecha_a_texto,
    _fecha_de_texto,
    _fila_a_json,
    _fila_de_json,
    _hecho_registro_de_fila,
    _resultado_paso_de_fila,
)


class _Parte:
    def registrar_actividad(
        self, proyecto_id: str, texto: str, fecha: datetime,
        actor: Any = None,
    ) -> None:
        """Apunta un hecho reciente del proyecto, firmado.

        Args:
            proyecto_id: id del proyecto.
            texto: descripción breve en lenguaje llano.
            fecha: momento del hecho, consciente de zona.
            actor: quién lo hizo (``ActorRegistro``); sin actor la
                línea queda «sin registrar quién», como las de
                de antes, sin inventar firma.
        """
        with _sin_espacio_en_llano(), self.motor.begin() as conexion:
            conexion.execute(
                insert(tabla_actividad).values(
                    proyecto_id=proyecto_id,
                    fecha=_fecha_a_texto(fecha), texto=texto,
                    actor_tipo=getattr(actor, "tipo", None),
                    actor_cuenta_id=getattr(actor, "cuenta_id", None),
                    actor_correo=getattr(actor, "correo", None),
                    actor_rol=getattr(actor, "rol", None),
                )
            )

    def listar_actividad(self, proyecto_id: str, limite: int = 10) -> list[dict]:
        """Lista la actividad reciente de un proyecto, la última primero.

        Args:
            proyecto_id: id del proyecto.
            limite: máximo de hechos a devolver.

        Returns:
            Lista de {"fecha": datetime, "texto": str}.
        """
        with self.motor.connect() as conexion:
            filas = conexion.execute(
                select(tabla_actividad)
                .where(tabla_actividad.c.proyecto_id == proyecto_id)
                .order_by(tabla_actividad.c.id.desc())
                .limit(limite)
            ).all()
        return [
            {"fecha": _fecha_de_texto(fila.fecha), "texto": fila.texto,
             "actor_tipo": fila.actor_tipo,
             "actor_cuenta_id": fila.actor_cuenta_id,
             "actor_correo": fila.actor_correo,
             "actor_rol": fila.actor_rol}
            for fila in filas]

    def listar_actividad_con_id(self, proyecto_id: str) -> list[dict]:
        """Actividad del proyecto con su id, en orden de hecho.

        La purga de retención de avisos necesita el id para
        borrar solo las líneas de aviso caducadas sin tocar la
        actividad ajena ni la de lo abierto.
        """
        with self.motor.connect() as conexion:
            filas = conexion.execute(
                select(tabla_actividad)
                .where(tabla_actividad.c.proyecto_id == proyecto_id)
                .order_by(tabla_actividad.c.id)
            ).all()
        return [
            {"id": fila.id, "fecha": _fecha_de_texto(fila.fecha),
             "texto": fila.texto,
             "actor_tipo": fila.actor_tipo,
             "actor_cuenta_id": fila.actor_cuenta_id,
             "actor_correo": fila.actor_correo,
             "actor_rol": fila.actor_rol}
            for fila in filas]

    # -- Registro con «quién» ----------------------------------

    def guardar_hecho_registro(self, hecho: dict) -> dict:
        """Apunta un hecho estructurado y devuelve el guardado.

        El texto y el detalle llegan ya sin valores personales ni
        secretos (el servicio los limpia con la pieza pura de
        ``registro.py``); aquí se guarda tal cual se declara. Si
        guardar falla, la excepción sube y quien llama decide:
        no fingir el hecho o declarar el fallo de registro sin
        perder lo ya hecho.
        """
        actor = hecho.get("actor")
        valores = {
            "fecha": _fecha_a_texto(hecho["fecha"]),
            "actor_tipo": getattr(actor, "tipo", None)
            or hecho.get("actor_tipo") or "sin_registrar",
            "actor_cuenta_id": getattr(actor, "cuenta_id", None)
            or hecho.get("actor_cuenta_id"),
            "actor_correo": getattr(actor, "correo", None)
            or hecho.get("actor_correo"),
            "actor_rol": getattr(actor, "rol", None)
            or hecho.get("actor_rol"),
            "tipo": hecho["tipo"],
            "texto": hecho["texto"],
            "proyecto_id": hecho.get("proyecto_id"),
            "panel_id": hecho.get("panel_id"),
            "objetivo_correo": hecho.get("objetivo_correo"),
            "resultado": hecho.get("resultado") or "hecho",
            "detalle_json": json.dumps(
                hecho.get("detalle") or {}, ensure_ascii=False),
        }
        with _sin_espacio_en_llano(), self.motor.begin() as conexion:
            resultado = conexion.execute(
                insert(tabla_registro).values(**valores))
            fila = conexion.execute(
                select(tabla_registro).where(
                    tabla_registro.c.id
                    == resultado.inserted_primary_key[0])
            ).first()
        return _hecho_registro_de_fila(fila)

    def listar_registro(
        self, proyecto_id: str | None = None,
        limite: int | None = None, desplazamiento: int = 0,
    ) -> list[dict]:
        """Hechos del registro, el último primero (orden real: id).

        Con ``proyecto_id`` solo los de ese proyecto; sin él, todo
        el registro de esta base (la cuenta o el equipo local).
        Dos hechos en el mismo minuto conservan su orden real
        porque manda el id autoincremental.
        """
        consulta = select(tabla_registro)
        if proyecto_id is not None:
            consulta = consulta.where(
                tabla_registro.c.proyecto_id == proyecto_id)
        consulta = consulta.order_by(tabla_registro.c.id.desc())
        if limite is not None:
            consulta = consulta.limit(limite).offset(
                max(0, desplazamiento))
        with self.motor.connect() as conexion:
            filas = conexion.execute(consulta).all()
        return [_hecho_registro_de_fila(fila) for fila in filas]

    def contar_registro(
        self, proyecto_id: str | None = None,
    ) -> int:
        """Cuántos hechos hay, para declarar el acotado."""
        consulta = select(func.count()).select_from(tabla_registro)
        if proyecto_id is not None:
            consulta = consulta.where(
                tabla_registro.c.proyecto_id == proyecto_id)
        with self.motor.connect() as conexion:
            return int(conexion.execute(consulta).scalar() or 0)

    def fecha_mas_antigua_registro(
        self, proyecto_id: str | None = None,
    ) -> datetime | None:
        """Fecha del hecho entendido más antiguo, o ``None``.

        Para decir desde cuándo hay registro sin cargar
        la lista entera: se mira la fecha mínima guardada y, si
        no se entiende, se busca la primera que sí.
        """
        consulta = select(tabla_registro.c.fecha)
        if proyecto_id is not None:
            consulta = consulta.where(
                tabla_registro.c.proyecto_id == proyecto_id)
        with self.motor.connect() as conexion:
            fechas = [fila[0] for fila in conexion.execute(
                consulta.order_by(tabla_registro.c.fecha)).all()]
        for texto in fechas:
            try:
                return _fecha_de_texto(texto)
            except (ValueError, TypeError, AttributeError):
                continue
        return None

    def purgar_registro(self, corte: datetime) -> int:
        """Poda hechos anteriores al corte.

        Solo hechos con fecha entendida y anterior al corte: un
        hecho corrupto sin fecha legible no se borra a ciegas y
        la actividad del proyecto no se toca. Devuelve cuántos
        se podaron, para declararlo en la vista.
        """
        corte_texto = _fecha_a_texto(corte)
        with _sin_espacio_en_llano(), self.motor.begin() as conexion:
            filas = conexion.execute(
                select(tabla_registro.c.id, tabla_registro.c.fecha)
                .where(tabla_registro.c.fecha < corte_texto)).all()
            ids = []
            for fila in filas:
                try:
                    fecha = _fecha_de_texto(fila.fecha)
                except (ValueError, TypeError, AttributeError):
                    continue
                if fecha < corte:
                    ids.append(fila.id)
            if not ids:
                return 0
            resultado = conexion.execute(
                delete(tabla_registro).where(
                    tabla_registro.c.id.in_(ids)))
            return int(resultado.rowcount or 0)

    def borrar_hecho_registro(self, hecho_id: int) -> None:
        """Retira un hecho recién guardado.

        Solo para deshacer un hecho cuyo acto gemelo no se pudo
        completar, como en el registro de avisos: sin las dos
        huellas, ninguna.
        """
        with _sin_espacio_en_llano(), self.motor.begin() as conexion:
            conexion.execute(
                delete(tabla_registro).where(
                    tabla_registro.c.id == hecho_id))

    # -- Ejecuciones y resultados ----------------------------------------

    def guardar_ejecucion(self, ejecucion: Ejecucion, resultados: list[ResultadoPaso]) -> None:
        """Guarda una ejecución con sus resultados en una transacción.

        Retención: se conservan las filas de las últimas 2 huellas
        completadas por paso (la vigente y la anterior, para enseñar el
        resultado antiguo marcado como tal); el registro de ejecuciones
        se conserva mientras viva el proyecto. Un intento fallido no
        pisa el último resultado bueno.

        Args:
            ejecucion: ejecución terminada (o detenida) con su registro.
            resultados: resultado por paso de esta ejecución.
        """
        with _sin_espacio_en_llano(), self.motor.begin() as conexion:
            existe = conexion.execute(
                select(tabla_ejecuciones.c.orden).where(tabla_ejecuciones.c.id == ejecucion.id)
            ).first()
            if existe:
                orden_ejecucion = existe.orden
            else:
                maximo = conexion.execute(
                    select(func.max(tabla_ejecuciones.c.orden)).where(
                        tabla_ejecuciones.c.proyecto_id == ejecucion.proyecto_id
                    )
                ).scalar()
                orden_ejecucion = (maximo or 0) + 1
            valores = {
                "id": ejecucion.id,
                "proyecto_id": ejecucion.proyecto_id,
                "estado": ejecucion.estado,
                "iniciada_en": _fecha_a_texto(ejecucion.iniciada_en),
                "terminada_en": (
                    _fecha_a_texto(ejecucion.terminada_en) if ejecucion.terminada_en else None
                ),
                "duracion_ms": ejecucion.duracion_ms,
                "resumen_json": json.dumps(_codificar_valor(ejecucion.resumen), ensure_ascii=False),
                "registro_json": json.dumps(
                    _codificar_valor(list(ejecucion.registro)), ensure_ascii=False
                ),
                "orden": orden_ejecucion,
            }
            if existe:
                conexion.execute(
                    update(tabla_ejecuciones)
                    .where(tabla_ejecuciones.c.id == ejecucion.id)
                    .values(**valores)
                )
                conexion.execute(
                    delete(tabla_resultados_paso).where(
                        tabla_resultados_paso.c.ejecucion_id == ejecucion.id
                    )
                )
            else:
                conexion.execute(insert(tabla_ejecuciones).values(**valores))
            maximo = conexion.execute(
                select(func.max(tabla_resultados_paso.c.orden)).where(
                    tabla_resultados_paso.c.proyecto_id == ejecucion.proyecto_id
                )
            ).scalar()
            orden = (maximo or 0) + 1
            for resultado in resultados:
                if resultado.reutilizado and resultado.estado in (
                    "completado",
                    "parcial",
                ):
                    # Ya estaba guardado y al día: no se duplica su
                    # almacén; el registro de la ejecución lo cuenta.
                    continue
                conexion.execute(
                    insert(tabla_resultados_paso).values(
                        id=resultado.id,
                        proyecto_id=resultado.proyecto_id,
                        ejecucion_id=resultado.ejecucion_id,
                        nodo_id=resultado.nodo_id,
                        salida_id=resultado.salida_id,
                        huella=resultado.huella,
                        componentes_json=json.dumps(
                            _codificar_valor(resultado.componentes), ensure_ascii=False
                        ),
                        estado=resultado.estado,
                        columnas_json=_columnas_a_json(tuple(resultado.columnas)),
                        filas_entrada=resultado.filas_entrada,
                        filas_salida=resultado.filas_salida,
                        total_filas_error=resultado.total_filas_error,
                        errores_previos=resultado.errores_previos,
                        descartadas=resultado.descartadas,
                        avisos_json=json.dumps(list(resultado.avisos), ensure_ascii=False),
                        completo=1 if resultado.completo else 0,
                        bytes_guardados=resultado.bytes_guardados,
                        duracion_ms=resultado.duracion_ms,
                        reutilizado=1 if resultado.reutilizado else 0,
                        creado_en=_fecha_a_texto(resultado.creado_en),
                        orden=orden,
                    )
                )
                orden += 1
                nombres = [columna.nombre for columna in resultado.columnas]
                filas_guardadas = [
                    {
                        "resultado_id": resultado.id,
                        "clase": "correcta",
                        "orden": indice,
                        "datos_json": _fila_a_json(fila, nombres),
                    }
                    for indice, fila in enumerate(resultado.filas)
                ] + [
                    {
                        "resultado_id": resultado.id,
                        "clase": "error",
                        "orden": indice,
                        "datos_json": _fila_a_json(fila),
                    }
                    for indice, fila in enumerate(resultado.filas_error)
                ] + [
                    # Apartadas a propósito con su motivo concreto:
                    # misma tabla, clase propia, sin migración.
                    {
                        "resultado_id": resultado.id,
                        "clase": "descartada",
                        "orden": indice,
                        "datos_json": _fila_a_json(fila),
                    }
                    for indice, fila in enumerate(resultado.detalle_descartadas)
                ]
                # En trozos: una salida de un millón de filas no debe
                # construir una sola sentencia gigante.
                for inicio in range(0, len(filas_guardadas), 5000):
                    conexion.execute(
                        insert(tabla_filas_resultado),
                        filas_guardadas[inicio : inicio + 5000],
                    )
            self._podar_resultados(conexion, ejecucion.proyecto_id)
        # Fuera de la transacción: las páginas podadas vuelven al disco
        # en bases nuevas, para que el archivo no crezca sin límite.
        self._devolver_paginas()

    @staticmethod
    def _podar_resultados(conexion: Any, proyecto_id: str) -> None:
        """Conserva las últimas 2 huellas completadas por paso.

        Los intentos en error u omitidos se conservan solo el último por
        paso: sirven para decir «falló con esta configuración» sin
        acumular historial de fallos.
        """
        filas = conexion.execute(
            select(
                tabla_resultados_paso.c.id,
                tabla_resultados_paso.c.nodo_id,
                tabla_resultados_paso.c.huella,
                tabla_resultados_paso.c.estado,
            )
            .where(tabla_resultados_paso.c.proyecto_id == proyecto_id)
            .order_by(tabla_resultados_paso.c.orden.desc())
        ).all()
        huellas_vistas: dict[str, list[str]] = {}
        intento_visto: set[str] = set()
        sobran: list[str] = []
        for fila in filas:
            if fila.estado in ("completado", "parcial"):
                vistas = huellas_vistas.setdefault(fila.nodo_id, [])
                if fila.huella in vistas or len(vistas) >= 2:
                    sobran.append(fila.id)
                else:
                    vistas.append(fila.huella)
            elif fila.nodo_id in intento_visto:
                sobran.append(fila.id)
            else:
                intento_visto.add(fila.nodo_id)
        if sobran:
            conexion.execute(
                delete(tabla_resultados_paso).where(tabla_resultados_paso.c.id.in_(sobran))
            )

    def listar_ejecuciones(self, proyecto_id: str, limite: int = 20) -> list[Ejecucion]:
        """Ejecuciones del proyecto, de la más reciente a la más antigua.

        Args:
            proyecto_id: id del proyecto.
            limite: cuántas como máximo.

        Returns:
            Ejecuciones con resumen y registro por pasos.
        """
        with self.motor.connect() as conexion:
            filas = conexion.execute(
                select(tabla_ejecuciones)
                .where(tabla_ejecuciones.c.proyecto_id == proyecto_id)
                .order_by(tabla_ejecuciones.c.orden.desc())
                .limit(limite)
            ).all()
        return [_ejecucion_de_fila(fila) for fila in filas]

    def ultima_ejecucion(self, proyecto_id: str) -> Ejecucion | None:
        """Última ejecución del proyecto, o ``None`` si nunca se ejecutó.

        Args:
            proyecto_id: id del proyecto.

        Returns:
            La ejecución más reciente.
        """
        ejecuciones = self.listar_ejecuciones(proyecto_id, limite=1)
        return ejecuciones[0] if ejecuciones else None

    def listar_resultados_paso(
        self, proyecto_id: str, *, incluir_filas: bool = False
    ) -> list[ResultadoPaso]:
        """Resultados guardados del proyecto, del más reciente al antiguo.

        Args:
            proyecto_id: id del proyecto.
            incluir_filas: si se cargan también las filas guardadas; sin
                ellas, solo metadatos y conteos exactos.

        Returns:
            Resultados por paso (últimas 2 huellas completadas y último
            intento por paso).
        """
        with self.motor.connect() as conexion:
            filas = conexion.execute(
                select(tabla_resultados_paso)
                .where(tabla_resultados_paso.c.proyecto_id == proyecto_id)
                .order_by(tabla_resultados_paso.c.orden.desc())
            ).all()
            if not incluir_filas:
                return [_resultado_paso_de_fila(fila, (), ()) for fila in filas]
            return [
                _resultado_paso_de_fila(fila, *self._filas_de_resultado(conexion, fila))
                for fila in filas
            ]

    @staticmethod
    def _filas_de_resultado(conexion: Any, fila: Any) -> tuple[tuple, tuple, tuple]:
        """Filas buenas, de error y apartadas guardadas de un resultado."""
        nombres = [columna.nombre for columna in _columnas_de_json(fila.columnas_json)]
        guardadas = conexion.execute(
            select(tabla_filas_resultado.c.clase, tabla_filas_resultado.c.datos_json)
            .where(tabla_filas_resultado.c.resultado_id == fila.id)
            .order_by(tabla_filas_resultado.c.clase, tabla_filas_resultado.c.orden)
        ).all()
        buenas = tuple(
            _fila_de_json(guardada.datos_json, nombres)
            for guardada in guardadas
            if guardada.clase == "correcta"
        )
        errores = tuple(
            _fila_de_json(guardada.datos_json)
            for guardada in guardadas
            if guardada.clase == "error"
        )
        detalle = tuple(
            _fila_de_json(guardada.datos_json)
            for guardada in guardadas
            if guardada.clase == "descartada"
        )
        return buenas, errores, detalle

    def filas_de_resultado_pagina(
        self, resultado_id: str, limite: int
    ) -> list[dict]:
        """Primeras filas buenas guardadas de un resultado, acotadas.

        Muestra para mirar forma de valores sin cargar el resultado
        entero.
        """
        with self.motor.connect() as conexion:
            fila = conexion.execute(
                select(tabla_resultados_paso.c.columnas_json).where(
                    tabla_resultados_paso.c.id == resultado_id)
            ).first()
            if fila is None:
                return []
            nombres = [columna.nombre for columna in
                       _columnas_de_json(fila.columnas_json)]
            guardadas = conexion.execute(
                select(tabla_filas_resultado.c.datos_json)
                .where(tabla_filas_resultado.c.resultado_id
                       == resultado_id)
                .where(tabla_filas_resultado.c.clase == "correcta")
                .order_by(tabla_filas_resultado.c.orden)
                .limit(max(0, limite))
            ).all()
        return [_fila_de_json(g.datos_json, nombres)
                for g in guardadas]

    def filas_de_resultado_muestra(
            self, resultado_id: str, indices: list[int]) -> list[dict]:
        """Filas buenas guardadas en esos índices, sin cargar el resto.

        Muestra guardada declarada de una salida que supera el tope
        seguro: viajan solo las filas pedidas.
        """
        if not indices:
            return []
        with self.motor.connect() as conexion:
            fila = conexion.execute(
                select(tabla_resultados_paso.c.columnas_json).where(
                    tabla_resultados_paso.c.id == resultado_id)
            ).first()
            if fila is None:
                return []
            nombres = [columna.nombre for columna in
                       _columnas_de_json(fila.columnas_json)]
            guardadas = conexion.execute(
                select(tabla_filas_resultado.c.orden,
                       tabla_filas_resultado.c.datos_json)
                .where(tabla_filas_resultado.c.resultado_id
                       == resultado_id)
                .where(tabla_filas_resultado.c.clase == "correcta")
                .where(tabla_filas_resultado.c.orden.in_(indices))
                .order_by(tabla_filas_resultado.c.orden)
            ).all()
        return [_fila_de_json(g.datos_json, nombres) for g in guardadas]

    def iterar_filas_de_resultado(self, resultado_id: str):
        """Filas buenas guardadas en flujo, una a una.

        Una salida de un millón se agrega en una pasada sin cargar
        un millón de dicts en memoria a la vez.
        """
        with self.motor.connect() as conexion:
            fila = conexion.execute(
                select(tabla_resultados_paso.c.columnas_json).where(
                    tabla_resultados_paso.c.id == resultado_id)
            ).first()
            if fila is None:
                return
            nombres = [columna.nombre for columna in
                       _columnas_de_json(fila.columnas_json)]
            # En flujo de verdad: yield_per
            # no trae el millón entero a memoria de golpe y la
            # pasada única del agregado no paga el dict de columnas
            # que no mira nadie fila a fila más allá de _fila_de_json.
            resultado = conexion.execute(
                select(tabla_filas_resultado.c.datos_json)
                .where(tabla_filas_resultado.c.resultado_id
                       == resultado_id)
                .where(tabla_filas_resultado.c.clase == "correcta")
                .order_by(tabla_filas_resultado.c.orden)
            ).yield_per(5000)
            for guardada in resultado:
                yield _fila_de_json(guardada[0], nombres)

    def resultado_por_huella(
        self, proyecto_id: str, nodo_id: str, huella: str, *, incluir_filas: bool = True
    ) -> ResultadoPaso | None:
        """Resultado guardado con esa huella exacta.

        Args:
            proyecto_id: id del proyecto.
            nodo_id: id del nodo.
            huella: huella de vigencia buscada.
            incluir_filas: si es ``False``, solo metadatos y conteos
                exactos, sin cargar las filas (planificar una
                ejecución no debe leer 100.000 filas por paso si nadie
                las va a usar).

        Returns:
            El resultado guardado, o ``None``.
        """
        with self.motor.connect() as conexion:
            fila = conexion.execute(
                select(tabla_resultados_paso)
                .where(
                    tabla_resultados_paso.c.proyecto_id == proyecto_id,
                    tabla_resultados_paso.c.nodo_id == nodo_id,
                    tabla_resultados_paso.c.huella == huella,
                    tabla_resultados_paso.c.estado.in_(("completado", "parcial")),
                )
                .order_by(tabla_resultados_paso.c.orden.desc())
                .limit(1)
            ).first()
            if fila is None:
                return None
            if not incluir_filas:
                return _resultado_paso_de_fila(fila, (), ())
            return _resultado_paso_de_fila(fila, *self._filas_de_resultado(conexion, fila))

    def cerrar_ejecuciones_interrumpidas(
        self, fecha: datetime, excluir_ids: tuple[str, ...] = ()
    ) -> None:
        """Marca como detenidas las ejecuciones que quedaron «ejecutando».

        Si la aplicación se cerró a mitad, al volver no debe fingir que
        sigue ejecutando: queda detenida y los resultados anteriores
        intactos y etiquetados.

        Args:
            fecha: momento del cierre (UTC consciente de zona).
            excluir_ids: ejecuciones concretas (por su id) que este
                mismo proceso está ejecutando ahora:
                están vivas en esta ventana y no se marcan
                detenidas. La exclusión es por ejecución, nunca por
                proyecto: una huérfana «ejecutando» del mismo
                proyecto que una propia en curso sí se cierra.
        """
        sentencia = update(tabla_ejecuciones).where(
            tabla_ejecuciones.c.estado == "ejecutando")
        if excluir_ids:
            sentencia = sentencia.where(
                tabla_ejecuciones.c.id.not_in(excluir_ids))
        with self.motor.begin() as conexion:
            conexion.execute(
                sentencia.values(
                    estado="detenida", terminada_en=_fecha_a_texto(fecha))
            )

    def liberar_resultados(self, proyecto_id: str) -> int:
        """Borra los resultados guardados del proyecto, no el registro.

        Args:
            proyecto_id: id del proyecto.

        Returns:
            Bytes que ocupaban las filas guardadas liberadas.
        """
        with _sin_espacio_en_llano(), self.motor.begin() as conexion:
            total = conexion.execute(
                select(func.sum(tabla_resultados_paso.c.bytes_guardados)).where(
                    tabla_resultados_paso.c.proyecto_id == proyecto_id
                )
            ).scalar()
            conexion.execute(
                delete(tabla_resultados_paso).where(
                    tabla_resultados_paso.c.proyecto_id == proyecto_id
                )
            )
        self._devolver_paginas()
        return int(total or 0)

    # -- Banco de construcción de resultados -------------------

