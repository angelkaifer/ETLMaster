"""Repositorio SQL: proyectos, fuentes, cargas, flujo, salidas e informes."""


import json
import uuid
from typing import Any

from sqlalchemy import (
    delete,
    func,
    insert,
    select,
    update,
)
from sqlalchemy.engine import Engine

from etlmaster.dominio.dominio import (
    Carga,
    Conexion,
    CopiaInforme,
    Fuente,
    Informe,
    Nodo,
    Proyecto,
    Salida,
)

from .esquema import (
    _sin_espacio_en_llano,
    tabla_cargas,
    tabla_conexiones,
    tabla_copias_informe,
    tabla_filas_cargadas,
    tabla_fuentes,
    tabla_informes,
    tabla_nodos,
    tabla_proyectos,
    tabla_salidas,
)
from .migracion import aplicar_migraciones
from .traductores import (
    _carga_de_fila,
    _columnas_a_json,
    _columnas_de_json,
    _conexion_de_fila,
    _copia_de_fila,
    _fecha_a_texto,
    _fila_a_json,
    _fila_de_json,
    _fuente_de_fila,
    _informe_de_fila,
    _nodo_de_fila,
    _proyecto_de_fila,
    _salida_de_fila,
)


class _Parte:
    """Repositorio de ETLMaster sobre SQLAlchemy Core (SQLite o Postgres).

    Implementa el puerto ``Repositorio``: cada método abre su transacción y
    los guardados de una entidad existente la actualizan en sitio.
    """

    def __init__(self, motor: Engine) -> None:
        """Guarda el motor y deja el esquema migrado a la última versión.

        Args:
            motor: motor de SQLAlchemy ya configurado.
        """
        self.motor = motor
        aplicar_migraciones(motor)

    def cerrar(self) -> None:
        """Cierra el motor y libera sus conexiones."""
        self.motor.dispose()

    # -- Proyectos -------------------------------------------------------

    def guardar_proyecto(self, proyecto: Proyecto) -> None:
        """Guarda un proyecto, creándolo o actualizándolo.

        Args:
            proyecto: proyecto a guardar.
        """
        valores = {
            "id": proyecto.id,
            "nombre": proyecto.nombre,
            "creado_en": _fecha_a_texto(proyecto.creado_en),
            "descripcion": proyecto.descripcion,
            "archivado": 1 if proyecto.archivado else 0,
            "eliminado_en": (
                _fecha_a_texto(proyecto.eliminado_en) if proyecto.eliminado_en else None
            ),
        }
        with self.motor.begin() as conexion:
            existe = conexion.execute(
                select(tabla_proyectos.c.id).where(tabla_proyectos.c.id == proyecto.id)
            ).first()
            if existe:
                conexion.execute(
                    update(tabla_proyectos)
                    .where(tabla_proyectos.c.id == proyecto.id)
                    .values(**valores)
                )
            else:
                conexion.execute(insert(tabla_proyectos).values(**valores))

    def listar_proyectos(self) -> list[Proyecto]:
        """Lista los proyectos por orden de creación.

        Returns:
            Proyectos guardados, del más antiguo al más reciente.
        """
        with self.motor.connect() as conexion:
            filas = conexion.execute(
                select(tabla_proyectos).order_by(
                    tabla_proyectos.c.creado_en, tabla_proyectos.c.nombre
                )
            ).all()
        return [_proyecto_de_fila(fila) for fila in filas]

    def obtener_proyecto(self, proyecto_id: str) -> Proyecto | None:
        """Busca un proyecto por su id.

        Args:
            proyecto_id: id del proyecto.

        Returns:
            El proyecto, o None si no existe.
        """
        with self.motor.connect() as conexion:
            fila = conexion.execute(
                select(tabla_proyectos).where(tabla_proyectos.c.id == proyecto_id)
            ).first()
        return _proyecto_de_fila(fila) if fila else None

    def borrar_proyecto(self, proyecto_id: str) -> None:
        """Borra un proyecto y todo lo suyo en una transacción.

        Args:
            proyecto_id: id del proyecto a borrar.
        """
        with self.motor.begin() as conexion:
            conexion.execute(delete(tabla_proyectos).where(tabla_proyectos.c.id == proyecto_id))

    # -- Fuentes ---------------------------------------------------------

    def guardar_fuente(self, fuente: Fuente) -> None:
        """Guarda una fuente, creándola o actualizándola en sitio.

        Args:
            fuente: fuente a guardar (al recargar se actualizan huella,
                tipo de archivo y columnas sin perder su historial).
        """
        valores = {
            "id": fuente.id,
            "proyecto_id": fuente.proyecto_id,
            "nombre": fuente.nombre,
            "tipo_archivo": fuente.tipo_archivo,
            "huella_sha256": fuente.huella_sha256,
            "columnas_json": _columnas_a_json(tuple(fuente.columnas)),
            "creado_en": _fecha_a_texto(fuente.creado_en),
            "origen": fuente.origen,
            "identidad": fuente.identidad,
            "detalle_json": json.dumps(fuente.detalle, ensure_ascii=False),
        }
        with self.motor.begin() as conexion:
            existe = conexion.execute(
                select(tabla_fuentes.c.id).where(tabla_fuentes.c.id == fuente.id)
            ).first()
            if existe:
                conexion.execute(
                    update(tabla_fuentes).where(tabla_fuentes.c.id == fuente.id).values(**valores)
                )
            else:
                conexion.execute(insert(tabla_fuentes).values(**valores))

    def listar_fuentes(self, proyecto_id: str) -> list[Fuente]:
        """Lista las fuentes de un proyecto por orden de llegada.

        Args:
            proyecto_id: id del proyecto.

        Returns:
            Fuentes del proyecto.
        """
        with self.motor.connect() as conexion:
            filas = conexion.execute(
                select(tabla_fuentes)
                .where(tabla_fuentes.c.proyecto_id == proyecto_id)
                .order_by(tabla_fuentes.c.creado_en, tabla_fuentes.c.nombre)
            ).all()
        return [_fuente_de_fila(fila) for fila in filas]

    def obtener_fuente(self, fuente_id: str) -> Fuente | None:
        """Busca una fuente por su id.

        Args:
            fuente_id: id de la fuente.

        Returns:
            La fuente, o None si no existe.
        """
        with self.motor.connect() as conexion:
            fila = conexion.execute(
                select(tabla_fuentes).where(tabla_fuentes.c.id == fuente_id)
            ).first()
        return _fuente_de_fila(fila) if fila else None

    def borrar_fuente(self, fuente_id: str) -> None:
        """Borra una fuente con sus cargas, filas y nodo del lienzo.

        Args:
            fuente_id: id de la fuente a borrar.
        """
        with self.motor.begin() as conexion:
            conexion.execute(delete(tabla_fuentes).where(tabla_fuentes.c.id == fuente_id))

    # -- Cargas ----------------------------------------------------------

    def guardar_carga(self, carga: Carga, filas: list[dict]) -> None:
        """Añade una carga al historial de su fuente, con sus filas en bruto.

        Args:
            carga: carga a guardar; si ya existía, se actualiza y sus filas
                se sustituyen.
            filas: filas tal cual llegaron, en orden.
        """
        # Columnas de esta carga, en el orden en que llegaron: se
        # guardan una vez con la carga y cada fila va como lista de
        # valores (sin repetir nombres), sin reinterpretar el
        # historial con el esquema nuevo al recargar reordenado.
        columnas: list[str] = []
        for fila in filas:
            for nombre in fila:
                if nombre not in columnas:
                    columnas.append(nombre)
        columnas_json = json.dumps(columnas, ensure_ascii=False)
        with _sin_espacio_en_llano(), self.motor.begin() as conexion:
            existe = conexion.execute(
                select(tabla_cargas.c.orden).where(tabla_cargas.c.id == carga.id)
            ).first()
            if existe:
                orden = existe.orden
                conexion.execute(
                    update(tabla_cargas)
                    .where(tabla_cargas.c.id == carga.id)
                    .values(
                        fuente_id=carga.fuente_id,
                        fecha=_fecha_a_texto(carga.fecha),
                        num_filas=carga.num_filas,
                        aviso_total=carga.aviso_total,
                        columnas_json=columnas_json,
                    )
                )
                conexion.execute(
                    delete(tabla_filas_cargadas).where(tabla_filas_cargadas.c.carga_id == carga.id)
                )
            else:
                maximo = conexion.execute(
                    select(func.max(tabla_cargas.c.orden)).where(
                        tabla_cargas.c.fuente_id == carga.fuente_id
                    )
                ).scalar()
                orden = (maximo or 0) + 1
                conexion.execute(
                    insert(tabla_cargas).values(
                        id=carga.id,
                        fuente_id=carga.fuente_id,
                        fecha=_fecha_a_texto(carga.fecha),
                        num_filas=carga.num_filas,
                        aviso_total=carga.aviso_total,
                        orden=orden,
                        columnas_json=columnas_json,
                    )
                )
            # En trozos y sin repetir nombres de columna por fila.
            for inicio in range(0, len(filas), 5000):
                conexion.execute(
                    insert(tabla_filas_cargadas),
                    [
                        {
                            "carga_id": carga.id,
                            "orden": inicio + indice,
                            "datos_json": _fila_a_json(fila, columnas),
                        }
                        for indice, fila in enumerate(filas[inicio : inicio + 5000])
                    ],
                )

    def listar_cargas(self, fuente_id: str) -> list[Carga]:
        """Lista el historial de cargas de una fuente, en orden de llegada.

        Args:
            fuente_id: id de la fuente.

        Returns:
            Cargas de la más antigua a la más reciente.
        """
        with self.motor.connect() as conexion:
            filas = conexion.execute(
                select(tabla_cargas)
                .where(tabla_cargas.c.fuente_id == fuente_id)
                .order_by(tabla_cargas.c.orden)
            ).all()
        return [_carga_de_fila(fila) for fila in filas]

    def filas_de_carga(self, carga_id: str) -> list[dict]:
        """Devuelve las filas en bruto de una carga, en su orden original.

        Args:
            carga_id: id de la carga.

        Returns:
            Filas como dicts columna → valor tal cual llegó.
        """
        with self.motor.connect() as conexion:
            columnas = self._columnas_de_carga(conexion, carga_id)
            filas = conexion.execute(
                select(tabla_filas_cargadas.c.datos_json)
                .where(tabla_filas_cargadas.c.carga_id == carga_id)
                .order_by(tabla_filas_cargadas.c.orden)
            ).all()
        return [_fila_de_json(fila.datos_json, columnas) for fila in filas]

    @staticmethod
    def _columnas_de_carga(conexion: Any, carga_id: str) -> list[str] | None:
        """Nombres de columna de una carga: los suyos, o los de la fuente.

        Las cargas desde guardan sus columnas; las anteriores
        (NULL) se leen con las columnas actuales de la fuente, como
        hasta ahora.
        """
        propias = conexion.execute(
            select(tabla_cargas.c.columnas_json).where(tabla_cargas.c.id == carga_id)
        ).scalar()
        if propias:
            try:
                columnas = json.loads(propias)
            except ValueError:
                columnas = None
            if isinstance(columnas, list) and all(isinstance(nombre, str) for nombre in columnas):
                return columnas
        columnas_json = conexion.execute(
            select(tabla_fuentes.c.columnas_json)
            .join(tabla_cargas, tabla_cargas.c.fuente_id == tabla_fuentes.c.id)
            .where(tabla_cargas.c.id == carga_id)
        ).scalar()
        if not columnas_json:
            return None
        return [columna.nombre for columna in _columnas_de_json(columnas_json)]

    def filas_de_carga_pagina(self, carga_id: str, limite: int, desde: int) -> list[dict]:
        """Devuelve solo una página de filas de una carga, en su orden.

        Args:
            carga_id: id de la carga.
            limite: máximo de filas a devolver.
            desde: primera fila a devolver, desde 0.

        Returns:
            Filas de la página como dicts columna → valor tal cual llegó.
        """
        with self.motor.connect() as conexion:
            columnas = self._columnas_de_carga(conexion, carga_id)
            filas = conexion.execute(
                select(tabla_filas_cargadas.c.datos_json)
                .where(tabla_filas_cargadas.c.carga_id == carga_id)
                .order_by(tabla_filas_cargadas.c.orden)
                .limit(limite)
                .offset(desde)
            ).all()
        return [_fila_de_json(fila.datos_json, columnas) for fila in filas]

    def ultima_carga(self, fuente_id: str) -> Carga | None:
        """Devuelve la carga más reciente de una fuente.

        Args:
            fuente_id: id de la fuente.

        Returns:
            La última carga del historial, o None si aún no hay ninguna.
        """
        with self.motor.connect() as conexion:
            fila = conexion.execute(
                select(tabla_cargas)
                .where(tabla_cargas.c.fuente_id == fuente_id)
                .order_by(tabla_cargas.c.orden.desc())
                .limit(1)
            ).first()
        return _carga_de_fila(fila) if fila else None

    def borrar_carga(self, carga_id: str) -> None:
        """Borra una carga del historial con sus filas en bruto.

        Es la pieza de la retención configurable: por defecto se conservan
        todas las cargas y solo se purga si el ajuste lo pide.

        Args:
            carga_id: id de la carga a borrar.
        """
        with self.motor.begin() as conexion:
            conexion.execute(delete(tabla_cargas).where(tabla_cargas.c.id == carga_id))

    # -- Flujo -----------------------------------------------------------

    def guardar_flujo(
        self, proyecto_id: str, nodos: list[Nodo], conexiones: list[Conexion]
    ) -> None:
        """Sustituye atómicamente los nodos y conexiones de un proyecto.

        Los nodos que continúan se actualizan en sitio y los que ya no están
        se borran con sus conexiones.

        Args:
            proyecto_id: id del proyecto dueño del flujo.
            nodos: nodos completos del lienzo.
            conexiones: conexiones completas del lienzo.
        """
        with self.motor.begin() as conexion:
            # Los ids de nodo y conexión son clave primaria global:
            # si el que llega ya vive en OTRO proyecto (la interfaz
            # genera ids únicos; es robustez de API, igual que en el
            # banco), se remapea a uno nuevo en vez de reventar con
            # un UNIQUE. El mapa sigue en la caja que contiene cada
            # paso y en los extremos de cada conexión, y los objetos
            # recibidos quedan con los ids reales para que quien
            # llama (salidas, muestra, flujo devuelto) los use sin
            # re-leer. El proyecto dueño de los ids no se toca.
            ajenos = {
                fila.id
                for fila in conexion.execute(
                    select(tabla_nodos.c.id).where(
                        tabla_nodos.c.proyecto_id != proyecto_id
                    )
                ).all()
            }
            mapa_nodos = {
                nodo.id: uuid.uuid4().hex
                for nodo in nodos
                if nodo.id in ajenos
            }
            if mapa_nodos:
                for nodo in nodos:
                    if nodo.padre_id in mapa_nodos:
                        nodo.padre_id = mapa_nodos[nodo.padre_id]
                    if nodo.id in mapa_nodos:
                        nodo.id = mapa_nodos[nodo.id]
                for enlace in conexiones:
                    if enlace.origen_id in mapa_nodos:
                        enlace.origen_id = mapa_nodos[enlace.origen_id]
                    if enlace.destino_id in mapa_nodos:
                        enlace.destino_id = mapa_nodos[enlace.destino_id]
            conexiones_ajenas = {
                fila.id
                for fila in conexion.execute(
                    select(tabla_conexiones.c.id).where(
                        tabla_conexiones.c.proyecto_id != proyecto_id
                    )
                ).all()
            }
            for enlace in conexiones:
                if enlace.id in conexiones_ajenas:
                    enlace.id = uuid.uuid4().hex
            conexion.execute(
                delete(tabla_conexiones).where(tabla_conexiones.c.proyecto_id == proyecto_id)
            )
            ids_nuevos = [nodo.id for nodo in nodos]
            existentes = {
                fila.id
                for fila in conexion.execute(
                    select(tabla_nodos.c.id).where(tabla_nodos.c.proyecto_id == proyecto_id)
                ).all()
            }
            # Padres antes que hijos al guardar (FK padre_id) y sobrantes
            # hijos antes que sus cajas al borrar.
            ordenados = sorted(enumerate(nodos), key=lambda par: par[1].padre_id is not None)
            for orden, nodo in ordenados:
                valores = {
                    "id": nodo.id,
                    "proyecto_id": proyecto_id,
                    "tipo": nodo.tipo,
                    "accion": nodo.accion,
                    "fuente_id": nodo.fuente_id,
                    "nombre": nodo.nombre,
                    "nombre_propio": int(nodo.nombre_propio),
                    "parametros_json": json.dumps(dict(nodo.parametros), ensure_ascii=False),
                    "x": float(nodo.x),
                    "y": float(nodo.y),
                    "orden": orden,
                    "padre_id": nodo.padre_id,
                }
                if nodo.id in existentes:
                    conexion.execute(
                        update(tabla_nodos).where(tabla_nodos.c.id == nodo.id).values(**valores)
                    )
                else:
                    conexion.execute(insert(tabla_nodos).values(**valores))
            for solo_hijos in (True, False):
                borrado = delete(tabla_nodos).where(tabla_nodos.c.proyecto_id == proyecto_id)
                if ids_nuevos:
                    borrado = borrado.where(tabla_nodos.c.id.not_in(ids_nuevos))
                borrado = borrado.where(
                    tabla_nodos.c.padre_id.is_not(None)
                    if solo_hijos
                    else tabla_nodos.c.padre_id.is_(None)
                )
                conexion.execute(borrado)
            if conexiones:
                conexion.execute(
                    insert(tabla_conexiones),
                    [
                        {
                            "id": enlace.id,
                            "proyecto_id": proyecto_id,
                            "origen_id": enlace.origen_id,
                            "destino_id": enlace.destino_id,
                            "salida": enlace.salida,
                            "puerto": enlace.puerto,
                            "modo": enlace.modo,
                            "orden": orden,
                        }
                        for orden, enlace in enumerate(conexiones)
                    ],
                )

    def cargar_flujo(self, proyecto_id: str) -> tuple[list[Nodo], list[Conexion]]:
        """Carga los nodos y conexiones guardados de un proyecto.

        Args:
            proyecto_id: id del proyecto.

        Returns:
            Par (nodos, conexiones) en el orden en que se guardaron.
        """
        with self.motor.connect() as conexion:
            filas_nodos = conexion.execute(
                select(tabla_nodos)
                .where(tabla_nodos.c.proyecto_id == proyecto_id)
                .order_by(tabla_nodos.c.orden)
            ).all()
            filas_conexiones = conexion.execute(
                select(tabla_conexiones)
                .where(tabla_conexiones.c.proyecto_id == proyecto_id)
                .order_by(tabla_conexiones.c.orden)
            ).all()
        return (
            [_nodo_de_fila(fila) for fila in filas_nodos],
            [_conexion_de_fila(fila) for fila in filas_conexiones],
        )

    # -- Salidas ---------------------------------------------------------

    def guardar_salidas(self, proyecto_id: str, salidas: list[Salida]) -> None:
        """Sustituye atómicamente las salidas de un proyecto.

        Las salidas que continúan se actualizan en sitio (nombre y esquema
        guardado) sin borrar los informes que cuelgan de ellas; las que ya
        no están se borran con sus informes y copias.

        Args:
            proyecto_id: id del proyecto.
            salidas: salidas completas, con su esquema resultante.
        """
        with self.motor.begin() as conexion:
            ids_nuevos = [salida.id for salida in salidas]
            borrado = delete(tabla_salidas).where(tabla_salidas.c.proyecto_id == proyecto_id)
            if ids_nuevos:
                borrado = borrado.where(tabla_salidas.c.id.not_in(ids_nuevos))
            conexion.execute(borrado)
            existentes = {
                fila.id
                for fila in conexion.execute(
                    select(tabla_salidas.c.id).where(tabla_salidas.c.proyecto_id == proyecto_id)
                ).all()
            }
            for orden, salida in enumerate(salidas):
                valores = {
                    "id": salida.id,
                    "proyecto_id": proyecto_id,
                    "nodo_id": salida.nodo_id,
                    "nombre": salida.nombre,
                    "nombre_propio": int(salida.nombre_propio),
                    "esquema_json": _columnas_a_json(tuple(salida.esquema)),
                    "orden": orden,
                }
                if salida.id in existentes:
                    # El decimal recordado del CSV no se pisa al
                    # regenerar la salida: solo lo cambia una
                    # descarga CSV con elección expresa.
                    conexion.execute(
                        update(tabla_salidas)
                        .where(tabla_salidas.c.id == salida.id)
                        .values(**valores)
                    )
                else:
                    conexion.execute(insert(tabla_salidas).values(
                        **valores, decimal_csv=salida.decimal_csv))

    def guardar_decimal_csv_salida(
            self, salida_id: str, decimal_csv: str) -> None:
        """Recuerda el decimal del CSV de una salida, sin tocar lo demás."""
        with self.motor.begin() as conexion:
            conexion.execute(
                update(tabla_salidas)
                .where(tabla_salidas.c.id == salida_id)
                .values(decimal_csv=decimal_csv)
            )

    def listar_salidas(self, proyecto_id: str) -> list[Salida]:
        """Lista las salidas de un proyecto en orden del lienzo.

        Args:
            proyecto_id: id del proyecto.

        Returns:
            Salidas con su esquema guardado.
        """
        with self.motor.connect() as conexion:
            filas = conexion.execute(
                select(tabla_salidas)
                .where(tabla_salidas.c.proyecto_id == proyecto_id)
                .order_by(tabla_salidas.c.orden)
            ).all()
        return [_salida_de_fila(fila) for fila in filas]

    def obtener_salida(self, salida_id: str) -> Salida | None:
        """Busca una salida por su id.

        Args:
            salida_id: id de la salida.

        Returns:
            La salida con su esquema guardado, o None si no existe.
        """
        with self.motor.connect() as conexion:
            fila = conexion.execute(
                select(tabla_salidas).where(tabla_salidas.c.id == salida_id)
            ).first()
        return _salida_de_fila(fila) if fila else None

    # -- Informes --------------------------------------------------------

    def guardar_informe(self, informe: Informe) -> None:
        """Guarda un informe, creándolo o actualizándolo en sitio.

        Args:
            informe: informe a guardar.
        """
        with self.motor.begin() as conexion:
            existe = conexion.execute(
                select(tabla_informes.c.orden).where(tabla_informes.c.id == informe.id)
            ).first()
            if existe:
                orden = existe.orden
            else:
                maximo = conexion.execute(
                    select(func.max(tabla_informes.c.orden)).where(
                        tabla_informes.c.proyecto_id == informe.proyecto_id
                    )
                ).scalar()
                orden = (maximo or 0) + 1
            valores = {
                "id": informe.id,
                "proyecto_id": informe.proyecto_id,
                "salida_id": informe.salida_id,
                "pieza_id": informe.pieza_id,
                "nombre": informe.nombre,
                "agrupar_json": json.dumps(list(informe.agrupar), ensure_ascii=False),
                "medida": informe.medida,
                "campo_medida": informe.campo_medida,
                "creado_en": _fecha_a_texto(informe.creado_en),
                "orden": orden,
                "tipo": informe.tipo,
                "parametros_json": json.dumps(informe.parametros, ensure_ascii=False),
            }
            if existe:
                conexion.execute(
                    update(tabla_informes)
                    .where(tabla_informes.c.id == informe.id)
                    .values(**valores)
                )
            else:
                conexion.execute(insert(tabla_informes).values(**valores))

    def listar_informes(self, proyecto_id: str) -> list[Informe]:
        """Lista los informes de un proyecto en orden de creación.

        Args:
            proyecto_id: id del proyecto.

        Returns:
            Informes del proyecto.
        """
        with self.motor.connect() as conexion:
            filas = conexion.execute(
                select(tabla_informes)
                .where(tabla_informes.c.proyecto_id == proyecto_id)
                .order_by(tabla_informes.c.orden)
            ).all()
        return [_informe_de_fila(fila) for fila in filas]

    def borrar_informe(self, informe_id: str) -> None:
        """Borra un informe conservando el registro de sus copias.

        Args:
            informe_id: id del informe a borrar.
        """
        with self.motor.begin() as conexion:
            conexion.execute(delete(tabla_informes).where(tabla_informes.c.id == informe_id))

    def guardar_copia(self, copia: CopiaInforme, datos: list[dict]) -> None:
        """Congela una copia de informe con su fecha, destino y datos.

        Args:
            copia: copia a guardar; si ya existía, se actualiza.
            datos: filas de la tabla del informe en el momento de exportar.
        """
        with self.motor.begin() as conexion:
            existe = conexion.execute(
                select(tabla_copias_informe.c.orden).where(tabla_copias_informe.c.id == copia.id)
            ).first()
            if existe:
                orden = existe.orden
            else:
                maximo = conexion.execute(
                    select(func.max(tabla_copias_informe.c.orden)).where(
                        tabla_copias_informe.c.informe_id == copia.informe_id
                    )
                ).scalar()
                orden = (maximo or 0) + 1
            valores = {
                "id": copia.id,
                "informe_id": copia.informe_id,
                "proyecto_id": copia.proyecto_id,
                "informe_nombre": copia.informe_nombre,
                "fecha": _fecha_a_texto(copia.fecha),
                "destino": copia.destino,
                "formato": copia.formato,
                "datos_json": json.dumps(datos, ensure_ascii=False),
                "orden": orden,
            }
            if existe:
                conexion.execute(
                    update(tabla_copias_informe)
                    .where(tabla_copias_informe.c.id == copia.id)
                    .values(**valores)
                )
            else:
                conexion.execute(insert(tabla_copias_informe).values(**valores))

    def listar_copias(self, informe_id: str) -> list[CopiaInforme]:
        """Lista las copias congeladas de un informe, en orden de exportación.

        Args:
            informe_id: id del informe.

        Returns:
            Copias con fecha, destino y formato.
        """
        with self.motor.connect() as conexion:
            filas = conexion.execute(
                select(
                    tabla_copias_informe.c.id,
                    tabla_copias_informe.c.informe_id,
                    tabla_copias_informe.c.proyecto_id,
                    tabla_copias_informe.c.informe_nombre,
                    tabla_copias_informe.c.fecha,
                    tabla_copias_informe.c.destino,
                    tabla_copias_informe.c.formato,
                )
                .where(tabla_copias_informe.c.informe_id == informe_id)
                .order_by(tabla_copias_informe.c.orden)
            ).all()
        return [_copia_de_fila(fila) for fila in filas]

    def listar_copias_con_datos(self, informe_id: str) -> list[tuple[CopiaInforme, list[dict]]]:
        """Lista las copias de un informe con sus filas congeladas.

        Es la fuente real para comparar con el mes anterior en la
        tarjeta: solo se compara contra una copia fija ya
        guardada, nunca contra una cifra inventada.

        Args:
            informe_id: id del informe.

        Returns:
            Lista de (copia, filas congeladas) en orden de exportación.
        """
        with self.motor.connect() as conexion:
            filas = conexion.execute(
                select(
                    tabla_copias_informe.c.id,
                    tabla_copias_informe.c.informe_id,
                    tabla_copias_informe.c.proyecto_id,
                    tabla_copias_informe.c.informe_nombre,
                    tabla_copias_informe.c.fecha,
                    tabla_copias_informe.c.destino,
                    tabla_copias_informe.c.formato,
                    tabla_copias_informe.c.datos_json,
                )
                .where(tabla_copias_informe.c.informe_id == informe_id)
                .order_by(tabla_copias_informe.c.orden)
            ).all()
        resultado: list[tuple[CopiaInforme, list[dict]]] = []
        for fila in filas:
            try:
                datos = json.loads(fila.datos_json or "[]")
            except (TypeError, ValueError):
                datos = []
            if not isinstance(datos, list):
                datos = []
            resultado.append((_copia_de_fila(fila), [d for d in datos if isinstance(d, dict)]))
        return resultado

    def listar_copias_conservadas(self, proyecto_id: str) -> list[CopiaInforme]:
        """Lista copias cuyo informe ya se eliminó, en orden de exportación.

        Args:
            proyecto_id: id del proyecto.

        Returns:
            Copias conservadas como registro, con fecha y destino.
        """
        with self.motor.connect() as conexion:
            filas = conexion.execute(
                select(
                    tabla_copias_informe.c.id,
                    tabla_copias_informe.c.informe_id,
                    tabla_copias_informe.c.proyecto_id,
                    tabla_copias_informe.c.informe_nombre,
                    tabla_copias_informe.c.fecha,
                    tabla_copias_informe.c.destino,
                    tabla_copias_informe.c.formato,
                )
                .where(
                    tabla_copias_informe.c.proyecto_id == proyecto_id,
                    tabla_copias_informe.c.informe_id.is_(None),
                )
                .order_by(tabla_copias_informe.c.fecha, tabla_copias_informe.c.orden)
            ).all()
        return [_copia_de_fila(fila) for fila in filas]

    # -- Actividad -------------------------------------------------------

