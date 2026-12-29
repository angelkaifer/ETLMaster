"""Repositorio SQL: paneles, avisos y marcas del Dashboard."""


import contextlib
import json
import shutil
from datetime import datetime
from pathlib import Path

from sqlalchemy import (
    delete,
    func,
    insert,
    select,
    update,
)

from .esquema import (
    _sin_espacio_en_llano,
    tabla_actividad,
    tabla_dashboard_comprobaciones_aviso,
    tabla_dashboard_episodios_aviso,
    tabla_dashboard_fotos_panel,
    tabla_dashboard_marcas_personales,
    tabla_dashboard_paneles,
    tabla_dashboard_preferencias_aviso,
    tabla_dashboard_proteccion_proyecto,
    tabla_dashboard_registro_aviso,
    tabla_dashboard_reglas_aviso,
    tabla_dashboard_resumenes_aviso,
    tabla_dashboard_versiones,
)
from .traductores import (
    _comprobacion_aviso_de_fila,
    _episodio_aviso_de_fila,
    _fecha_a_texto,
    _fecha_de_texto,
    _foto_panel_de_fila,
    _marca_personal_de_fila,
    _panel_dashboard_de_fila,
    _preferencia_aviso_de_fila,
    _registro_aviso_de_fila,
    _regla_aviso_de_fila,
    _resumen_aviso_de_fila,
)


class _Parte:
    def guardar_panel_dashboard(self, panel: dict) -> None:
        """Guarda un panel del Dashboard, creándolo o actualizándolo."""
        valores = {
            "id": panel["id"],
            "proyecto_id": panel["proyecto_id"],
            "nombre": panel["nombre"],
            "definicion_json": json.dumps(panel["definicion"], ensure_ascii=False),
            "orden": panel["orden"],
            "creado_en": _fecha_a_texto(panel["creado_en"]),
            "actualizado_en": _fecha_a_texto(panel["actualizado_en"]),
        }
        with _sin_espacio_en_llano(), self.motor.begin() as conexion:
            existe = conexion.execute(
                select(tabla_dashboard_paneles.c.id).where(
                    tabla_dashboard_paneles.c.id == panel["id"]
                )
            ).first()
            if existe:
                conexion.execute(
                    update(tabla_dashboard_paneles)
                    .where(tabla_dashboard_paneles.c.id == panel["id"])
                    .values(**valores)
                )
            else:
                conexion.execute(insert(tabla_dashboard_paneles).values(**valores))

    def listar_paneles_dashboard(self, proyecto_id: str) -> list[dict]:
        """Paneles de un proyecto en orden de pestaña."""
        with self.motor.connect() as conexion:
            filas = conexion.execute(
                select(tabla_dashboard_paneles)
                .where(tabla_dashboard_paneles.c.proyecto_id == proyecto_id)
                .order_by(tabla_dashboard_paneles.c.orden)
            ).all()
        return [_panel_dashboard_de_fila(fila) for fila in filas]

    def obtener_panel_dashboard(self, panel_id: str) -> dict | None:
        """Un panel por id, o None si no existe."""
        with self.motor.connect() as conexion:
            fila = conexion.execute(
                select(tabla_dashboard_paneles).where(tabla_dashboard_paneles.c.id == panel_id)
            ).first()
        return _panel_dashboard_de_fila(fila) if fila else None

    def borrar_panel_dashboard(self, panel_id: str) -> None:
        """Borra un panel y su historial de versiones en cascada."""
        with self.motor.begin() as conexion:
            conexion.execute(
                delete(tabla_dashboard_paneles).where(tabla_dashboard_paneles.c.id == panel_id)
            )

    def guardar_version_panel_dashboard(self, version: dict, maximo: int) -> None:
        """Foto de la composición anterior, podando a las últimas."""
        with _sin_espacio_en_llano(), self.motor.begin() as conexion:
            orden = conexion.execute(
                select(func.coalesce(func.max(tabla_dashboard_versiones.c.orden), 0)).where(
                    tabla_dashboard_versiones.c.panel_id == version["panel_id"]
                )
            ).scalar_one()
            conexion.execute(
                insert(tabla_dashboard_versiones).values(
                    id=version["id"],
                    panel_id=version["panel_id"],
                    definicion_json=json.dumps(version["definicion"], ensure_ascii=False),
                    motivo=version.get("motivo", ""),
                    creada_en=_fecha_a_texto(version["creada_en"]),
                    orden=int(orden) + 1,
                )
            )
            ids = [
                fila.id
                for fila in conexion.execute(
                    select(tabla_dashboard_versiones.c.id)
                    .where(tabla_dashboard_versiones.c.panel_id == version["panel_id"])
                    .order_by(tabla_dashboard_versiones.c.orden.desc())
                ).all()
            ]
            for id_vieja in ids[maximo:]:
                conexion.execute(
                    delete(tabla_dashboard_versiones).where(
                        tabla_dashboard_versiones.c.id == id_vieja
                    )
                )

    def listar_versiones_panel_dashboard(self, panel_id: str) -> list[dict]:
        """Historial de versiones, la más reciente primero."""
        with self.motor.connect() as conexion:
            filas = conexion.execute(
                select(tabla_dashboard_versiones)
                .where(tabla_dashboard_versiones.c.panel_id == panel_id)
                .order_by(tabla_dashboard_versiones.c.orden.desc())
            ).all()
        return [
            {
                "id": fila.id,
                "panel_id": fila.panel_id,
                "definicion": json.loads(fila.definicion_json),
                "motivo": fila.motivo,
                "creada_en": _fecha_de_texto(fila.creada_en),
            }
            for fila in filas
        ]

    # -- Fotos históricas del panel -----------------------

    def guardar_foto_panel_dashboard(self, foto: dict) -> bool:
        """Guarda una foto histórica inmutable; True si quedó guardada.

        La automática de un cierre ya fotografiado no se duplica: si
        ya existe foto de cierre de ese panel, periodo y
        granularidad, devuelve False sin tocar la existente (el
        índice único parcial lo garantiza también entre procesos).
        Nunca actualiza una foto: no hay camino de edición.
        """
        from sqlalchemy.exc import IntegrityError

        with _sin_espacio_en_llano(), self.motor.begin() as conexion:
            if foto.get("disparador") == "cierre":
                existe = conexion.execute(
                    select(tabla_dashboard_fotos_panel.c.id).where(
                        tabla_dashboard_fotos_panel.c.panel_id == foto["panel_id"],
                        tabla_dashboard_fotos_panel.c.disparador == "cierre",
                        tabla_dashboard_fotos_panel.c.clave_periodo
                        == foto.get("clave_periodo"),
                        tabla_dashboard_fotos_panel.c.granularidad
                        == foto.get("granularidad"),
                    )
                ).first()
                if existe:
                    return False
            orden = conexion.execute(
                select(
                    func.coalesce(func.max(tabla_dashboard_fotos_panel.c.orden), 0)
                ).where(tabla_dashboard_fotos_panel.c.panel_id == foto["panel_id"])
            ).scalar_one()
            try:
                with conexion.begin_nested():
                    conexion.execute(
                        insert(tabla_dashboard_fotos_panel).values(
                            id=foto["id"],
                            panel_id=foto["panel_id"],
                            proyecto_id=foto["proyecto_id"],
                            disparador=foto["disparador"],
                            clave_periodo=foto.get("clave_periodo"),
                            granularidad=foto.get("granularidad"),
                            periodo_etiqueta=foto["periodo_etiqueta"],
                            tomada_en=_fecha_a_texto(foto["tomada_en"]),
                            definicion_json=json.dumps(
                                foto["definicion"], ensure_ascii=False),
                            agregados_json=json.dumps(
                                foto["agregados"], ensure_ascii=False),
                            procedencia_json=json.dumps(
                                foto["procedencia"], ensure_ascii=False),
                            version_esquema=int(foto.get("version_esquema") or 1),
                            tamano_bytes=int(foto.get("tamano_bytes") or 0),
                            orden=int(orden) + 1,
                        )
                    )
            except IntegrityError:
                if foto.get("disparador") == "cierre":
                    return False
                raise
        return True

    def listar_fotos_panel_dashboard(self, panel_id: str) -> list[dict]:
        """Fotos históricas del panel, la tomada más tarde primero.

        Manda ``tomada_en`` (fecha real de toma), no el orden de
        inserción: una foto insertada después con toma anterior
        (reloj corregido, restauración) no se pone por delante de
        una tomada después. ``orden`` solo desempata a igual toma,
        la insertada después primero. El texto ISO en UTC ordena
        igual que el instante, como ya supone la purga por límite.
        """
        with self.motor.connect() as conexion:
            filas = conexion.execute(
                select(tabla_dashboard_fotos_panel)
                .where(tabla_dashboard_fotos_panel.c.panel_id == panel_id)
                .order_by(
                    tabla_dashboard_fotos_panel.c.tomada_en.desc(),
                    tabla_dashboard_fotos_panel.c.orden.desc())
            ).all()
        return [_foto_panel_de_fila(fila) for fila in filas]

    def obtener_foto_panel_dashboard(self, foto_id: str) -> dict | None:
        """Una foto histórica por id, o None si no existe."""
        with self.motor.connect() as conexion:
            fila = conexion.execute(
                select(tabla_dashboard_fotos_panel).where(
                    tabla_dashboard_fotos_panel.c.id == foto_id)
            ).first()
        return _foto_panel_de_fila(fila) if fila else None

    def purgar_fotos_panel_dashboard(
        self, panel_id: str, limite: datetime
    ) -> int:
        """Purga las fotos tomadas antes del límite de retención.

        La foto que cumple exactamente el límite se conserva: solo
        se purga la que lo supera.

        Returns:
            Cuántas fotos se purgaron.
        """
        with self.motor.begin() as conexion:
            resultado = conexion.execute(
                delete(tabla_dashboard_fotos_panel).where(
                    tabla_dashboard_fotos_panel.c.panel_id == panel_id,
                    tabla_dashboard_fotos_panel.c.tomada_en
                    < _fecha_a_texto(limite),
                )
            )
        return int(resultado.rowcount or 0)

    # -- Reglas de aviso del Dashboard ------------------------

    def guardar_regla_aviso_dashboard(self, regla: dict) -> None:
        """Guarda una regla de aviso, creándola o actualizándola."""
        valores = {
            "id": regla["id"],
            "proyecto_id": regla["proyecto_id"],
            "panel_id": regla.get("panel_id"),
            "salida_id": regla["salida_id"],
            "estado": regla.get("estado") or "activa",
            "urgencia": regla.get("urgencia") or "menor",
            "regla_json": json.dumps(regla["regla"], ensure_ascii=False),
            "version_esquema": int(regla.get("version_esquema") or 1),
            "creada_en": _fecha_a_texto(regla["creada_en"]),
            "actualizada_en": _fecha_a_texto(regla["actualizada_en"]),
            "orden": int(regla.get("orden") or 0),
        }
        with _sin_espacio_en_llano(), self.motor.begin() as conexion:
            existe = conexion.execute(
                select(tabla_dashboard_reglas_aviso.c.id).where(
                    tabla_dashboard_reglas_aviso.c.id == regla["id"])
            ).first()
            if existe:
                conexion.execute(
                    update(tabla_dashboard_reglas_aviso)
                    .where(tabla_dashboard_reglas_aviso.c.id == regla["id"])
                    .values(**valores))
            else:
                if not valores["orden"]:
                    orden = conexion.execute(
                        select(func.coalesce(
                            func.max(tabla_dashboard_reglas_aviso.c.orden), 0)
                        ).where(
                            tabla_dashboard_reglas_aviso.c.proyecto_id
                            == regla["proyecto_id"])
                    ).scalar_one()
                    valores["orden"] = int(orden) + 1
                conexion.execute(
                    insert(tabla_dashboard_reglas_aviso).values(**valores))

    def listar_reglas_aviso_dashboard(self, proyecto_id: str) -> list[dict]:
        """Reglas de aviso del proyecto, en orden de creación."""
        with self.motor.connect() as conexion:
            filas = conexion.execute(
                select(tabla_dashboard_reglas_aviso)
                .where(tabla_dashboard_reglas_aviso.c.proyecto_id == proyecto_id)
                .order_by(tabla_dashboard_reglas_aviso.c.orden,
                          tabla_dashboard_reglas_aviso.c.creada_en)
            ).all()
        return [_regla_aviso_de_fila(fila) for fila in filas]

    def obtener_regla_aviso_dashboard(self, regla_id: str) -> dict | None:
        """Una regla de aviso por id, o None si no existe."""
        with self.motor.connect() as conexion:
            fila = conexion.execute(
                select(tabla_dashboard_reglas_aviso).where(
                    tabla_dashboard_reglas_aviso.c.id == regla_id)
            ).first()
        return _regla_aviso_de_fila(fila) if fila else None

    def borrar_regla_aviso_dashboard(self, regla_id: str) -> None:
        """Borra una regla de aviso; las vecinas no se tocan."""
        with self.motor.begin() as conexion:
            conexion.execute(
                delete(tabla_dashboard_reglas_aviso).where(
                    tabla_dashboard_reglas_aviso.c.id == regla_id))


    # -- Episodios y comprobaciones de aviso ------------------

    def guardar_episodio_aviso_dashboard(self, episodio: dict) -> None:
        """Guarda un episodio, creándolo o actualizándolo en sitio.

        La unicidad de abierto por regla y clave la impone el índice
        parcial de la base: un gemelo abierto no entra aunque dos
        pasadas se solapen fuera del cerrojo del servicio.
        """
        valores = {
            "id": episodio["id"],
            "proyecto_id": episodio["proyecto_id"],
            "regla_id": episodio["regla_id"],
            "clave": episodio["clave"],
            "tipo": episodio["tipo"],
            "estado": episodio.get("estado") or "abierto",
            "nivel": episodio.get("nivel") or "ambar",
            "urgencia": episodio.get("urgencia") or "menor",
            "cifra": episodio.get("cifra"),
            "umbral": episodio.get("umbral"),
            "desde_clave": episodio.get("desde_clave"),
            "desde_etiqueta": episodio.get("desde_etiqueta"),
            "periodo_clave": episodio.get("periodo_clave"),
            "periodo_etiqueta": episodio.get("periodo_etiqueta"),
            "abierta_en": _fecha_a_texto(episodio["abierta_en"]),
            "ultima_comprobacion_en": _fecha_a_texto(
                episodio["ultima_comprobacion_en"]),
            "resuelta_en": (
                _fecha_a_texto(episodio["resuelta_en"])
                if episodio.get("resuelta_en") else None),
            "cifra_resolucion": episodio.get("cifra_resolucion"),
            "anterior_id": episodio.get("anterior_id"),
            "detalle_json": json.dumps(
                episodio.get("detalle") or {}, ensure_ascii=False),
            "version_esquema": int(episodio.get("version_esquema") or 1),
            "orden": int(episodio.get("orden") or 0),
        }
        with _sin_espacio_en_llano(), self.motor.begin() as conexion:
            existe = conexion.execute(
                select(tabla_dashboard_episodios_aviso.c.id).where(
                    tabla_dashboard_episodios_aviso.c.id == episodio["id"])
            ).first()
            if existe:
                conexion.execute(
                    update(tabla_dashboard_episodios_aviso)
                    .where(
                        tabla_dashboard_episodios_aviso.c.id
                        == episodio["id"])
                    .values(**valores))
            else:
                if not valores["orden"]:
                    orden = conexion.execute(
                        select(func.coalesce(
                            func.max(
                                tabla_dashboard_episodios_aviso.c.orden), 0))
                        .where(
                            tabla_dashboard_episodios_aviso.c.proyecto_id
                            == episodio["proyecto_id"])
                    ).scalar_one()
                    valores["orden"] = int(orden) + 1
                conexion.execute(
                    insert(tabla_dashboard_episodios_aviso).values(**valores))

    def listar_episodios_aviso_dashboard(
        self, proyecto_id: str, regla_id: str | None = None,
    ) -> list[dict]:
        """Episodios del proyecto en orden de apertura."""
        consulta = select(tabla_dashboard_episodios_aviso).where(
            tabla_dashboard_episodios_aviso.c.proyecto_id == proyecto_id)
        if regla_id:
            consulta = consulta.where(
                tabla_dashboard_episodios_aviso.c.regla_id == regla_id)
        consulta = consulta.order_by(
            tabla_dashboard_episodios_aviso.c.orden,
            tabla_dashboard_episodios_aviso.c.abierta_en)
        with self.motor.connect() as conexion:
            filas = conexion.execute(consulta).all()
        return [_episodio_aviso_de_fila(fila) for fila in filas]

    def guardar_comprobacion_aviso_dashboard(
        self, comprobacion: dict,
    ) -> None:
        """Fecha la última comprobación de una regla (una por regla)."""
        valores = {
            "regla_id": comprobacion["regla_id"],
            "proyecto_id": comprobacion["proyecto_id"],
            "comprobada_en": _fecha_a_texto(comprobacion["comprobada_en"]),
            "resultado": comprobacion["resultado"],
            "motivo": comprobacion.get("motivo") or "",
            "detalle_json": json.dumps(
                comprobacion.get("detalle") or {}, ensure_ascii=False),
        }
        with _sin_espacio_en_llano(), self.motor.begin() as conexion:
            existe = conexion.execute(
                select(tabla_dashboard_comprobaciones_aviso.c.regla_id)
                .where(
                    tabla_dashboard_comprobaciones_aviso.c.regla_id
                    == comprobacion["regla_id"])
            ).first()
            if existe:
                conexion.execute(
                    update(tabla_dashboard_comprobaciones_aviso)
                    .where(
                        tabla_dashboard_comprobaciones_aviso.c.regla_id
                        == comprobacion["regla_id"])
                    .values(**valores))
            else:
                conexion.execute(
                    insert(tabla_dashboard_comprobaciones_aviso)
                    .values(**valores))

    def listar_comprobaciones_aviso_dashboard(
        self, proyecto_id: str,
    ) -> list[dict]:
        """Última comprobación fechada de cada regla del proyecto."""
        with self.motor.connect() as conexion:
            filas = conexion.execute(
                select(tabla_dashboard_comprobaciones_aviso).where(
                    tabla_dashboard_comprobaciones_aviso.c.proyecto_id
                    == proyecto_id)
            ).all()
        return [_comprobacion_aviso_de_fila(fila) for fila in filas]

    # -- Silencio y resumen diario de avisos ------------------

    def obtener_preferencia_aviso_dashboard(
        self, proyecto_id: str,
    ) -> dict | None:
        """Preferencia de silencio del proyecto, o None si no eligió."""
        with self.motor.connect() as conexion:
            fila = conexion.execute(
                select(tabla_dashboard_preferencias_aviso).where(
                    tabla_dashboard_preferencias_aviso.c.proyecto_id
                    == proyecto_id)
            ).first()
        return _preferencia_aviso_de_fila(fila) if fila else None

    def guardar_preferencia_aviso_dashboard(
        self, proyecto_id: str, silencio: dict | None,
        actualizada_en: datetime,
    ) -> None:
        """Guarda el silencio elegido; nulo es «sin silencio» expreso."""
        valores = {
            "proyecto_id": proyecto_id,
            "silencio_json": (
                json.dumps(silencio, ensure_ascii=False)
                if silencio else None),
            "actualizada_en": _fecha_a_texto(actualizada_en),
        }
        with _sin_espacio_en_llano(), self.motor.begin() as conexion:
            existe = conexion.execute(
                select(
                    tabla_dashboard_preferencias_aviso.c.proyecto_id)
                .where(
                    tabla_dashboard_preferencias_aviso.c.proyecto_id
                    == proyecto_id)
            ).first()
            if existe:
                conexion.execute(
                    update(tabla_dashboard_preferencias_aviso)
                    .where(
                        tabla_dashboard_preferencias_aviso.c.proyecto_id
                        == proyecto_id)
                    .values(**valores))
            else:
                conexion.execute(
                    insert(tabla_dashboard_preferencias_aviso)
                    .values(**valores))

    def guardar_resumen_aviso_dashboard(self, resumen: dict) -> dict:
        """Guarda el resumen del día; si ya existe, devuelve el suyo.

        La unicidad proyecto+día vive en la base: dos primeros
        accesos a la vez no crean gemelos, y el contenido cerrado
        al componer no se reescribe al releer. Marcarlo
        visto es el único cambio posterior y va por su método.
        """
        valores = {
            "id": resumen["id"],
            "proyecto_id": resumen["proyecto_id"],
            "dia": resumen["dia"],
            "tramo_desde": (
                _fecha_a_texto(resumen["tramo_desde"])
                if resumen.get("tramo_desde") else None),
            "tramo_hasta": _fecha_a_texto(resumen["tramo_hasta"]),
            "compuesto_en": _fecha_a_texto(resumen["compuesto_en"]),
            "visto_en": (
                _fecha_a_texto(resumen["visto_en"])
                if resumen.get("visto_en") else None),
            "contenido_json": json.dumps(
                resumen.get("contenido") or {}, ensure_ascii=False),
            "version_esquema": int(resumen.get("version_esquema") or 1),
        }
        with _sin_espacio_en_llano(), self.motor.begin() as conexion:
            fila = conexion.execute(
                select(tabla_dashboard_resumenes_aviso).where(
                    tabla_dashboard_resumenes_aviso.c.proyecto_id
                    == resumen["proyecto_id"],
                    tabla_dashboard_resumenes_aviso.c.dia
                    == resumen["dia"])
            ).first()
            if fila is None:
                conexion.execute(
                    insert(tabla_dashboard_resumenes_aviso)
                    .values(**valores))
                fila = conexion.execute(
                    select(tabla_dashboard_resumenes_aviso).where(
                        tabla_dashboard_resumenes_aviso.c.id
                        == resumen["id"])
                ).first()
        return _resumen_aviso_de_fila(fila)

    def listar_resumenes_aviso_dashboard(
        self, proyecto_id: str,
    ) -> list[dict]:
        """Resúmenes del proyecto por día de composición."""
        with self.motor.connect() as conexion:
            filas = conexion.execute(
                select(tabla_dashboard_resumenes_aviso)
                .where(
                    tabla_dashboard_resumenes_aviso.c.proyecto_id
                    == proyecto_id)
                .order_by(tabla_dashboard_resumenes_aviso.c.dia)
            ).all()
        return [_resumen_aviso_de_fila(fila) for fila in filas]

    def marcar_visto_resumen_aviso_dashboard(
        self, proyecto_id: str, resumen_id: str, visto_en: datetime,
    ) -> dict | None:
        """Marca visto el resumen de su proyecto; ajeno no se toca."""
        with _sin_espacio_en_llano(), self.motor.begin() as conexion:
            conexion.execute(
                update(tabla_dashboard_resumenes_aviso)
                .where(
                    tabla_dashboard_resumenes_aviso.c.id == resumen_id,
                    tabla_dashboard_resumenes_aviso.c.proyecto_id
                    == proyecto_id,
                    tabla_dashboard_resumenes_aviso.c.visto_en.is_(None))
                .values(visto_en=_fecha_a_texto(visto_en)))
            fila = conexion.execute(
                select(tabla_dashboard_resumenes_aviso).where(
                    tabla_dashboard_resumenes_aviso.c.id == resumen_id,
                    tabla_dashboard_resumenes_aviso.c.proyecto_id
                    == proyecto_id)
            ).first()
        return _resumen_aviso_de_fila(fila) if fila else None

    def desmarcar_visto_resumen_aviso_dashboard(
        self, proyecto_id: str, resumen_id: str,
    ) -> None:
        """Desmarca el visto de un resumen de su proyecto.

        Solo para deshacer un visto cuyo registro no se pudo
        guardar: la acción no se da por hecha y al reintentar se
        marca y se registra una sola vez.
        """
        with _sin_espacio_en_llano(), self.motor.begin() as conexion:
            conexion.execute(
                update(tabla_dashboard_resumenes_aviso)
                .where(
                    tabla_dashboard_resumenes_aviso.c.id == resumen_id,
                    tabla_dashboard_resumenes_aviso.c.proyecto_id
                    == proyecto_id)
                .values(visto_en=None))

# -- Registro e historico de avisos -----------------------

    def guardar_registro_aviso_dashboard(self, evento: dict) -> dict:
        """Apunta un hecho de aviso y devuelve el evento guardado.

        El texto y el detalle llegan ya sin valores personales
aqui no se tapa nada, se guarda tal cual se declara.
        Si guardar falla, la excepcion sube: quien llama no
        presenta la accion como hecha en silencio.
        """
        valores = {
            "proyecto_id": evento["proyecto_id"],
            "regla_id": evento.get("regla_id"),
            "episodio_id": evento.get("episodio_id"),
            "tipo": evento["tipo"],
            "fecha": _fecha_a_texto(evento["fecha"]),
            "quien": evento["quien"],
            "texto": evento["texto"],
            "detalle_json": json.dumps(
                evento.get("detalle") or {}, ensure_ascii=False),
        }
        with _sin_espacio_en_llano(), self.motor.begin() as conexion:
            resultado = conexion.execute(
                insert(tabla_dashboard_registro_aviso).values(**valores))
            fila = conexion.execute(
                select(tabla_dashboard_registro_aviso).where(
                    tabla_dashboard_registro_aviso.c.id
                    == resultado.inserted_primary_key[0])
            ).first()
        return _registro_aviso_de_fila(fila)

    def listar_registro_aviso_dashboard(
        self, proyecto_id: str,
    ) -> list[dict]:
        """Registro del proyecto en orden de hecho (id creciente)."""
        with self.motor.connect() as conexion:
            filas = conexion.execute(
                select(tabla_dashboard_registro_aviso)
                .where(
                    tabla_dashboard_registro_aviso.c.proyecto_id
                    == proyecto_id)
                .order_by(tabla_dashboard_registro_aviso.c.id)
            ).all()
        return [_registro_aviso_de_fila(fila) for fila in filas]

    def borrar_registro_aviso_dashboard(
        self, proyecto_id: str, evento_id: int,
    ) -> None:
        """Retira un evento recién guardado de su proyecto.

        Compensación cuando la línea de actividad del mismo hecho
        no se pudo guardar: sin las dos huellas, ninguna, para que
        el histórico no afirme un hecho que no ocurrió.
        """
        with _sin_espacio_en_llano(), self.motor.begin() as conexion:
            conexion.execute(
                delete(tabla_dashboard_registro_aviso).where(
                    tabla_dashboard_registro_aviso.c.proyecto_id
                    == proyecto_id,
                    tabla_dashboard_registro_aviso.c.id == evento_id))

    def purgar_historico_aviso_dashboard(
        self, proyecto_id: str, episodio_ids: list[str],
        registro_ids: list[int], resumen_ids: list[str],
        actividad_ids: list[int] | None = None,
    ) -> dict:
        """Borra solo lo caducado que el servicio declara.

        La politica (13 meses, lo abierto nunca) vive en el
        servicio; aqui se borra por ids de este proyecto en una
        transaccion y se devuelven las cuentas reales borradas.
        """
        cuentas = {"episodios": 0, "eventos": 0, "resumenes": 0,
                   "actividad": 0}
        with _sin_espacio_en_llano(), self.motor.begin() as conexion:
            if episodio_ids:
                resultado = conexion.execute(
                    delete(tabla_dashboard_episodios_aviso).where(
                        tabla_dashboard_episodios_aviso.c.proyecto_id
                        == proyecto_id,
                        tabla_dashboard_episodios_aviso.c.id.in_(
                            episodio_ids),
                        tabla_dashboard_episodios_aviso.c.estado
                        == "resuelto"))
                cuentas["episodios"] = int(resultado.rowcount or 0)
            if registro_ids:
                resultado = conexion.execute(
                    delete(tabla_dashboard_registro_aviso).where(
                        tabla_dashboard_registro_aviso.c.proyecto_id
                        == proyecto_id,
                        tabla_dashboard_registro_aviso.c.id.in_(
                            registro_ids)))
                cuentas["eventos"] = int(resultado.rowcount or 0)
            if resumen_ids:
                resultado = conexion.execute(
                    delete(tabla_dashboard_resumenes_aviso).where(
                        tabla_dashboard_resumenes_aviso.c.proyecto_id
                        == proyecto_id,
                        tabla_dashboard_resumenes_aviso.c.id.in_(
                            resumen_ids)))
                cuentas["resumenes"] = int(resultado.rowcount or 0)
            if actividad_ids:
                resultado = conexion.execute(
                    delete(tabla_actividad).where(
                        tabla_actividad.c.proyecto_id == proyecto_id,
                        tabla_actividad.c.id.in_(actividad_ids)))
                cuentas["actividad"] = int(resultado.rowcount or 0)
        return cuentas

    # -- Marcas persistentes de personales -------------------

    def listar_marcas_personales_dashboard(
        self, proyecto_id: str,
    ) -> list[dict]:
        """Marcas del proyecto, solo las suyas, por nombre."""
        with self.motor.connect() as conexion:
            filas = conexion.execute(
                select(tabla_dashboard_marcas_personales)
                .where(
                    tabla_dashboard_marcas_personales.c.proyecto_id
                    == proyecto_id)
                .order_by(
                    tabla_dashboard_marcas_personales.c
                    .nombre_normalizado)
            ).all()
        return [_marca_personal_de_fila(fila) for fila in filas]

    def guardar_marcas_personales_dashboard(
        self, proyecto_id: str, marcas: list[dict],
    ) -> list[dict]:
        """Guarda el lote entero en una transaccion (todo o nada).

        Cada marca actualiza la suya por (proyecto, nombre
        normalizado) conservando id y creada_en, o nace nueva.
        El limite y la validacion viven en el servicio; aqui se
        escribe lo declarado sin guardar nada a medias si algo
        falla a mitad de lote.
        """
        with _sin_espacio_en_llano(), self.motor.begin() as conexion:
            for marca in marcas:
                existente = conexion.execute(
                    select(tabla_dashboard_marcas_personales.c.id)
                    .where(
                        tabla_dashboard_marcas_personales.c
                        .proyecto_id == proyecto_id,
                        tabla_dashboard_marcas_personales.c
                        .nombre_normalizado
                        == marca["nombre_normalizado"])
                ).first()
                valores = {
                    "nombre": marca["nombre"],
                    "estado": marca["estado"],
                    "origen": marca["origen"],
                    "fecha": _fecha_a_texto(marca["fecha"]),
                    "version_esquema": 1,
                }
                if existente is not None:
                    conexion.execute(
                        update(tabla_dashboard_marcas_personales)
                        .where(
                            tabla_dashboard_marcas_personales.c.id
                            == existente[0])
                        .values(**valores))
                else:
                    conexion.execute(
                        insert(tabla_dashboard_marcas_personales)
                        .values(
                            id=marca["id"],
                            proyecto_id=proyecto_id,
                            nombre_normalizado=(
                                marca["nombre_normalizado"]),
                            creada_en=_fecha_a_texto(
                                marca.get("creada_en")
                                or marca["fecha"]),
                            **valores))
            filas = conexion.execute(
                select(tabla_dashboard_marcas_personales)
                .where(
                    tabla_dashboard_marcas_personales.c.proyecto_id
                    == proyecto_id)
                .order_by(
                    tabla_dashboard_marcas_personales.c
                    .nombre_normalizado)
            ).all()
        return [_marca_personal_de_fila(fila) for fila in filas]

    def retirar_marcas_personales_dashboard(
        self, proyecto_id: str, nombres_normalizados: list[str],
    ) -> None:
        """Retira marcas recien creadas de su proyecto.

        Compensacion cuando la actividad del mismo hecho no se
        pudo guardar: sin las dos huellas, ninguna, para no dar
        por confirmada una marca que no consta.
        """
        if not nombres_normalizados:
            return
        with _sin_espacio_en_llano(), self.motor.begin() as conexion:
            conexion.execute(
                delete(tabla_dashboard_marcas_personales).where(
                    tabla_dashboard_marcas_personales.c.proyecto_id
                    == proyecto_id,
                    tabla_dashboard_marcas_personales.c
                    .nombre_normalizado.in_(nombres_normalizados)))

    # -- Asistente de proteccion por proyecto ---------

    def obtener_proteccion_proyecto_dashboard(
        self, proyecto_id: str,
    ) -> dict | None:
        """Fila del asistente de ese proyecto, o None si aun no salto."""
        with self.motor.connect() as conexion:
            fila = conexion.execute(
                select(tabla_dashboard_proteccion_proyecto).where(
                    tabla_dashboard_proteccion_proyecto.c.proyecto_id
                    == proyecto_id)).first()
        if fila is None:
            return None
        try:
            pasos = json.loads(fila.pasos_saltados_json or "[]")
        except ValueError:
            pasos = []
        return {
            "proyecto_id": fila.proyecto_id,
            "resultado": fila.resultado,
            "pasos_saltados": pasos if isinstance(pasos, list) else [],
            "fecha": fila.fecha,
            "version_esquema": fila.version_esquema,
        }

    def guardar_proteccion_proyecto_dashboard(
        self, proyecto_id: str, resultado: str,
        pasos_saltados: list[str], fecha: datetime,
    ) -> dict:
        """Guarda terminado/saltado del asistente, una fila por proyecto.

        Repetirlo desde Ajustes actualiza la misma fila con el
        estado de esa revision; nunca duplica ni marca confirmado
        lo que solo se salto (eso lo declara pasos_saltados).
        """
        valores = {
            "resultado": resultado,
            "pasos_saltados_json": json.dumps(
                list(pasos_saltados), ensure_ascii=False),
            "fecha": _fecha_a_texto(fecha),
            "version_esquema": 1,
        }
        with _sin_espacio_en_llano(), self.motor.begin() as conexion:
            existente = conexion.execute(
                select(
                    tabla_dashboard_proteccion_proyecto.c.proyecto_id)
                .where(
                    tabla_dashboard_proteccion_proyecto.c.proyecto_id
                    == proyecto_id)).first()
            if existente is not None:
                conexion.execute(
                    update(tabla_dashboard_proteccion_proyecto)
                    .where(
                        tabla_dashboard_proteccion_proyecto.c
                        .proyecto_id == proyecto_id)
                    .values(**valores))
            else:
                conexion.execute(
                    insert(tabla_dashboard_proteccion_proyecto).values(
                        proyecto_id=proyecto_id, **valores))
        guardada = self.obtener_proteccion_proyecto_dashboard(
            proyecto_id)
        assert guardada is not None
        return guardada

    def espacio_libre_bytes(self) -> int | None:
        """Bytes libres en el disco del archivo SQLite, o ``None``.

        En Postgres o memoria no se conoce desde aquí: ``None`` y quien
        pregunta no avisa en falso.
        """
        url = str(self.motor.url)
        if not url.startswith("sqlite") or ":memory:" in url:
            return None
        ruta = Path(url.split("///", 1)[-1].split("?", 1)[0]).expanduser()
        carpeta = ruta.parent if str(ruta.parent) not in ("", ".") else Path.cwd()
        try:
            return shutil.disk_usage(carpeta).free
        except OSError:
            return None

    def compactar(self) -> None:
        """VACUUM completo tras deshacer una carga por cuota."""
        if not str(self.motor.url).startswith("sqlite"):
            return
        with contextlib.suppress(Exception), self.motor.connect() as conexion:
            conexion.exec_driver_sql("VACUUM")
            conexion.exec_driver_sql("PRAGMA wal_checkpoint(TRUNCATE)")
            conexion.commit()

    def _devolver_paginas(self) -> None:
        """Devuelve al disco las páginas libres de SQLite, si se puede.

        Solo actúa en bases con ``auto_vacuum=INCREMENTAL``; en las anteriores es un no-op
        seguro y nunca
        bloquea ni borra nada por su cuenta.
        """
        if not str(self.motor.url).startswith("sqlite"):
            return
        try:
            with self.motor.connect() as conexion:
                conexion.exec_driver_sql("PRAGMA incremental_vacuum(2000)")
                # El WAL puede retener cientos de MB ya volcados a la
                # base: truncarlo devuelve ese disco de verdad.
                conexion.exec_driver_sql("PRAGMA wal_checkpoint(TRUNCATE)")
                conexion.commit()
        except Exception:
            pass


