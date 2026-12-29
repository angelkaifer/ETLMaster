"""Proyectos: crear, abrir y guardar.

El guardado es automático y avisa con un mensaje corto de acierto;
nunca guarda en silencio.
"""

import json
import re
from datetime import timedelta
from pathlib import Path

from etlmaster.banco_r import banco as banco_mod
from etlmaster.datos.registro import actor_de_campos
from etlmaster.dominio.dominio import Carga, Conexion, Fuente, Nodo, Proyecto, Salida
from etlmaster.dominio.informes import Ejecucion, Informe, ResultadoPaso
from etlmaster.dominio.piezas_banco import (
    CableBanco,
    ComponenteBanco,
    PiezaBanco,
    ResultadoPiezaBanco,
)
from etlmaster.programacion.llaves import ErrorPurgaLlaves

from .comun import _con_cerrojo, _etiqueta_ejecucion, _nuevo_id
from .resumenes import _alcance_de_resumen


class _Proyectos:
    @staticmethod
    def _validar_paginacion(limite: int, desde: int) -> None:
        """Comprueba que la paginación pedida tiene sentido.

        Args:
            limite: máximo de filas a devolver.
            desde: primera fila a devolver, desde 0.

        Raises:
            ValueError: si el límite es menor que 1 o el desde es negativo.
        """
        if limite < 1:
            raise ValueError("El número de filas a ver debe ser al menos 1.")
        if desde < 0:
            raise ValueError("La primera fila a ver no puede ser negativa.")

    @_con_cerrojo
    def _nombre_proyecto_limpio(self, nombre: str) -> str:
        """Valida y limpia el nombre de un proyecto.

        Args:
            nombre: nombre escrito por el usuario.

        Returns:
            Nombre con los espacios normalizados.

        Raises:
            ValueError: si viene vacío o es demasiado largo.
        """
        limpio = " ".join((nombre or "").split())
        if not limpio:
            raise ValueError("Pon un nombre al proyecto para poder crearlo.")
        if len(limpio) > 200:
            raise ValueError("El nombre del proyecto es demasiado largo: máximo 200 caracteres.")
        return limpio

    def _resumen_proyecto(self, proyecto: Proyecto) -> dict:
        """Resumen de tarjeta de un proyecto para «1 · Proyectos».

        Args:
            proyecto: proyecto a resumir.

        Returns:
            Dict con conteos, fuentes, salida principal, avisos, última
            actividad y la última ejecución con su resultado (``None``
            si nunca se ejecutó: no se inventan valores).
        """
        fuentes = self.repo.listar_fuentes(proyecto.id)
        nodos, conexiones = self.repo.cargar_flujo(proyecto.id)
        salidas = self.repo.listar_salidas(proyecto.id)
        visibles = self._nombres_visibles_salidas(proyecto.id, salidas, nodos, conexiones)
        informes = self.repo.listar_informes(proyecto.id)
        avisos = 0
        sin_cargar: list[str] = []
        ids_sin_cargar: set[str] = set()
        carga_mas_reciente = None
        for fuente in fuentes:
            ultima = self.repo.ultima_carga(fuente.id)
            if ultima is not None:
                avisos += ultima.aviso_total
                if carga_mas_reciente is None or ultima.fecha > carga_mas_reciente:
                    carga_mas_reciente = ultima.fecha
            else:
                # Hueco de plantilla o fuente registrada sin archivo:
                # es lo que falta para repetir, con su nombre real.
                sin_cargar.append(fuente.nombre)
                ids_sin_cargar.add(fuente.id)
        actividad = self.repo.listar_actividad(proyecto.id, limite=1)
        ultima_actividad = actividad[0]["fecha"] if actividad else proyecto.creado_en
        return {
            "id": proyecto.id,
            "nombre": proyecto.nombre,
            "descripcion": proyecto.descripcion,
            "creado_en": proyecto.creado_en.isoformat(),
            "archivado": proyecto.archivado,
            "eliminado_en": (proyecto.eliminado_en.isoformat() if proyecto.eliminado_en else None),
            "num_fuentes": len(fuentes),
            "num_pasos": sum(1 for nodo in nodos if nodo.tipo == "accion"),
            "num_nodos": len(nodos),
            "num_salidas": len(salidas),
            "num_informes": len(informes),
            "fuentes": [
                {
                    "nombre": f.nombre,
                    "origen": f.origen,
                    "tipo_archivo": f.tipo_archivo,
                    "sin_cargar": f.id in ids_sin_cargar,
                }
                for f in fuentes
            ],
            # Progreso real hacia repetir: archivos que aún no han
            # llegado a sus huecos. Vacío = nada pendiente de cargar.
            "archivos_que_faltan": sin_cargar,
            # El ejemplo se etiqueta como ejemplo (datos ficticios):
            # nace con ese nombre y descripción; si la persona lo
            # renombra y cambia la descripción, deja de etiquetarse.
            "es_ejemplo": proyecto.nombre.startswith("Ejemplo:")
            or proyecto.descripcion.startswith("Datos ficticios"),
            "salidas_nombres": [visibles[salida.id] for salida in salidas],
            "salida_principal": visibles[salidas[0].id] if len(salidas) == 1 else None,
            "avisos_total": avisos,
            # Al entrar en la cuenta, la tarjeta del
            # proyecto ya dice si su última pasada falló u omitió,
            # sin tener que abrirlo ni ir a «6 · Programar».
            "aviso_ultima_pasada": self._aviso_ultima_pasada(proyecto.id),
            # alt1: calidad/frescura del resultado en la
            # tarjeta y el resumen de Proyectos, sin filas.
            "calidad_resultado": self._calidad_resultado(
                proyecto.id, avisos, sin_cargar, carga_mas_reciente,
                len(salidas)),
            "ultima_actividad": ultima_actividad.isoformat(),
            "ultima_ejecucion": self._ultima_ejecucion_dict(proyecto.id),
        }

    def _calidad_resultado(self, proyecto_id: str, avisos: int,
                           sin_cargar: list[str],
                           carga_mas_reciente,
                           num_salidas: int) -> dict:
        """Calidad/frescura veraz del resultado para la tarjeta.

        Solo de datos reales: última ejecución, fecha de la carga
        más reciente, avisos de la última carga de cada fuente y
        salidas que el proyecto tiene hoy. Sin filas: un proyecto
        puede tener varias salidas.

        Args:
            proyecto_id: id del proyecto.
            avisos: avisos de la última carga de cada fuente.
            sin_cargar: fuentes que aún esperan archivo.
            carga_mas_reciente: fecha de la carga más reciente.
            num_salidas: salidas del proyecto; sin salidas no hay
                resultado que cuadrar, aunque se haya ejecutado.

        Returns:
            Dict {codigo, texto} con codigo en cuadra, avisos,
            archivo_nuevo, sin_resultado, espera o error.
        """
        def estado(codigo: str, texto: str) -> dict:
            return {"codigo": codigo, "texto": texto}

        def sin_resultado() -> dict:
            if sin_cargar:
                return estado(
                    "sin_resultado",
                    "◷ Sin resultado todavía · falta cargar "
                    + ", ".join(sin_cargar))
            return estado("sin_resultado", "◷ Sin resultado todavía")

        if self._ejecuciones_en_curso.get(proyecto_id):
            return estado("espera", "◐ Ejecutando… el resultado está en curso")
        ejecucion = self.repo.ultima_ejecucion(proyecto_id)
        if ejecucion is None:
            return sin_resultado()
        if ejecucion.estado == "error":
            return estado("error", "✕ La última ejecución falló")
        if ejecucion.estado in ("detenida", "completada_con_errores"):
            return estado(
                "avisos", "⚠ La última ejecución no terminó bien")
        if not num_salidas:
            # Ejecutado sin salidas (p. ej. proyecto vacío): no hay
            # resultado, así que ni cuadra ni avisos «en el
            # resultado» ni archivo más nuevo que el resultado.
            return sin_resultado()
        filas_error = ejecucion.resumen.get("filas_error") or 0
        terminada = ejecucion.terminada_en or ejecucion.iniciada_en
        archivo_nuevo = bool(
            carga_mas_reciente is not None and terminada is not None
            and carga_mas_reciente > terminada)
        aviso_pasada = self._aviso_ultima_pasada(proyecto_id)
        if aviso_pasada:
            return estado(
                "avisos",
                "⚠ La última pasada programada no salió bien")
        if avisos or filas_error:
            total = avisos + filas_error
            texto = (f"⚠ {total} "
                     + ("aviso" if total == 1 else "avisos")
                     + " en el resultado")
            if archivo_nuevo:
                texto += " · el archivo es más nuevo"
            return estado("avisos", texto)
        if archivo_nuevo:
            return estado(
                "archivo_nuevo",
                "⚠ Cuadra, pero el archivo es más nuevo")
        if sin_cargar:
            return estado(
                "espera",
                "◷ Falta cargar " + ", ".join(sin_cargar))
        alcance = _alcance_de_resumen(ejecucion.resumen)
        if alcance.get("tipo") not in (None, "completa"):
            return estado(
                "espera", "◷ Resultado parcial · falta ejecutar todo")
        return estado("cuadra", "✓ Cuadra · resultado al día")

    def _borrar_llaves_de_proyecto(
        self, proyecto_id: str
    ) -> tuple[list[str], list[str]]:
        """Borra las llaves guardadas de todas las fuentes.

        Returns:
            (nombres borradas, nombres que no se pudieron borrar).
            Solo nombres visibles, nunca valores.
        """
        borradas: list[str] = []
        fallidas: list[str] = []
        for fuente in self.repo.listar_fuentes(proyecto_id):
            if (fuente.detalle or {}).get("llave_guardada"):
                if self._borrar_llave_backend(fuente.id):
                    borradas.append(fuente.nombre)
                else:
                    fallidas.append(fuente.nombre)
        return borradas, fallidas

    def _purgar_papelera_caducada(self) -> None:
        """Borra del todo lo que lleva más de 30 días en la papelera.

        Si alguna llave guardada no se puede borrar del almacén
        (llavero bloqueado, almacén ocupado), ese proyecto se
        queda en la papelera y se reintenta en la siguiente
        pasada de limpieza: nunca se purga dejando la llave
        huérfana en silencio.
        """
        limite = self._ahora() - timedelta(days=30)
        for proyecto in self.repo.listar_proyectos():
            if proyecto.eliminado_en is not None and proyecto.eliminado_en < limite:
                _borradas, fallidas = self._borrar_llaves_de_proyecto(
                    proyecto.id)
                if fallidas:
                    continue
                self.repo.borrar_proyecto(proyecto.id)

    def crear_proyecto(self, nombre: str, descripcion: str = "") -> dict:
        """Crea un proyecto vacío.

        Args:
            nombre: nombre visible del proyecto.
            descripcion: descripción breve opcional de una línea.

        Returns:
            Resumen del proyecto con sus conteos a cero.

        Raises:
            ValueError: si el nombre viene vacío.
        """
        proyecto = Proyecto(
            id=_nuevo_id(),
            nombre=self._nombre_proyecto_limpio(nombre),
            creado_en=self._ahora(),
            descripcion=descripcion or "",
        )
        self.repo.guardar_proyecto(proyecto)
        self._registrar_actividad(
            proyecto.id, f"Proyecto «{proyecto.nombre}» creado.", self._ahora()
        )
        return self._resumen_proyecto(proyecto)

    def crear_proyecto_ejemplo(self) -> dict:
        """Crea el proyecto de ejemplo guiado, solo bajo demanda.

        Nada se precarga al abrir la app: el ejemplo nace cuando el
        usuario pulsa «Probar con un ejemplo» y lleva datos ficticios con
        pasos hechos (quitar repetidos y una salida) para aprender el
        recorrido sin tocar datos reales. Nace ejecutado entero: el
        flujo deja su salida con filas y el banco, con piezas vivas
        que no esperan a R, deja en el Dashboard su tabla por canal
        (con su filtro), la cifra del importe y su gráfico, para que
        cada etapa del recorrido enseñe resultados de verdad.

        Returns:
            Resumen del proyecto de ejemplo creado.
        """
        resumen = self.crear_proyecto(
            "Ejemplo: ventas del mes",
            "Datos ficticios para aprender el recorrido; puedes borrarlo cuando quieras.",
        )
        proyecto_id = resumen["id"]
        ruta = next(
            (padre / "ejemplos" / "ventas_sucias.csv"
             for padre in Path(__file__).resolve().parents
             if (padre / "ejemplos" / "ventas_sucias.csv").is_file()),
            Path(__file__).parent / "ejemplos" / "ventas_sucias.csv")
        fuente = self.subir_fuente(proyecto_id, "ventas_sucias.csv", ruta.read_bytes())
        nodos, conexiones = self.repo.cargar_flujo(proyecto_id)
        nodo_fuente = next(n for n in nodos if n.tipo == "fuente")
        nodo_paso = Nodo(
            id=_nuevo_id(),
            proyecto_id=proyecto_id,
            tipo="accion",
            accion="quitar_duplicados",
            fuente_id=None,
            nombre="Quitar repetidos",
            parametros={},
            x=340.0,
            y=40.0,
        )
        nodo_salida = Nodo(
            id=_nuevo_id(),
            proyecto_id=proyecto_id,
            tipo="salida",
            accion=None,
            fuente_id=None,
            nombre="Ventas limpias",
            parametros={},
            x=640.0,
            y=40.0,
        )
        conexiones = [
            Conexion(
                id=_nuevo_id(),
                proyecto_id=proyecto_id,
                origen_id=nodo_fuente.id,
                destino_id=nodo_paso.id,
                salida="correcta",
                puerto=0,
            ),
            Conexion(
                id=_nuevo_id(),
                proyecto_id=proyecto_id,
                origen_id=nodo_paso.id,
                destino_id=nodo_salida.id,
                salida="correcta",
                puerto=0,
            ),
        ]
        self.guardar_flujo(
            proyecto_id,
            [
                {
                    "id": n.id,
                    "tipo": n.tipo,
                    "accion": n.accion,
                    "fuente_id": n.fuente_id,
                    "nombre": n.nombre,
                    "parametros": dict(n.parametros),
                    "x": n.x,
                    "y": n.y,
                }
                for n in [*nodos, nodo_paso, nodo_salida]
            ],
            [
                {
                    "id": c.id,
                    "origen_id": c.origen_id,
                    "destino_id": c.destino_id,
                    "salida": c.salida,
                    "puerto": c.puerto,
                    "modo": c.modo,
                }
                for c in conexiones
            ],
        )
        # Ejecutado de verdad, no solo montado: sin esto, Salida y
        # el Dashboard del ejemplo nacían vacíos y el recorrido no
        # enseñaba ningún resultado. Las piezas del banco son de
        # las vivas (agrupar y dibujar): calculan sin esperar
        # a R, así el cuadro existe también sin R instalado.
        self.ejecutar_transformacion(proyecto_id)
        salida_id = self.listar_salidas(proyecto_id)[0]["id"]
        elegir, resumen_canal, cifra, grafico, salida_panel = (
            _nuevo_id() for _ in range(5))
        self.guardar_banco(
            proyecto_id,
            [
                {"id": elegir, "tipo": "elegir_tabla",
                 "nombre": "Ventas limpias",
                 "parametros": {"salida_id": salida_id},
                 "x": 40.0, "y": 40.0},
                {"id": resumen_canal, "tipo": "agrupar_resumir",
                 "nombre": "Ventas por canal",
                 "parametros": {"agrupar_campos": ["canal"],
                                "medida": "contar"},
                 "x": 340.0, "y": 40.0},
                {"id": cifra, "tipo": "agrupar_resumir",
                 "nombre": "Importe total por canal",
                 "parametros": {"agrupar_campos": ["canal"],
                                "medida": "sumar",
                                "campo_medida": "importe"},
                 "x": 340.0, "y": 280.0},
                {"id": grafico, "tipo": "grafico",
                 "nombre": "Ventas por canal en gráfico",
                 "parametros": {"columna_x": "canal",
                                "columna_y": "filas",
                                "tipo_grafico": "barras"},
                 "x": 640.0, "y": 40.0},
                {"id": salida_panel, "tipo": "salida_dashboard",
                 "nombre": "Salida a Dashboard", "parametros": {},
                 "x": 940.0, "y": 160.0},
            ],
            [
                {"id": _nuevo_id(), "origen_id": elegir,
                 "destino_id": resumen_canal,
                 "puerto_origen": "tabla", "puerto_destino": "tabla"},
                {"id": _nuevo_id(), "origen_id": elegir,
                 "destino_id": cifra,
                 "puerto_origen": "tabla", "puerto_destino": "tabla"},
                {"id": _nuevo_id(), "origen_id": resumen_canal,
                 "destino_id": grafico,
                 "puerto_origen": "tabla", "puerto_destino": "tabla"},
                {"id": _nuevo_id(), "origen_id": resumen_canal,
                 "destino_id": salida_panel,
                 "puerto_origen": "tabla", "puerto_destino": "tabla"},
                {"id": _nuevo_id(), "origen_id": cifra,
                 "destino_id": salida_panel,
                 "puerto_origen": "cifra", "puerto_destino": "cifra"},
                {"id": _nuevo_id(), "origen_id": grafico,
                 "destino_id": salida_panel,
                 "puerto_origen": "grafico",
                 "puerto_destino": "grafico"},
            ],
        )
        self.ejecutar_banco(proyecto_id)
        self._registrar_actividad(
            proyecto_id,
            f"Ejemplo creado con la fuente «{fuente['nombre']}», "
            "ejecutado y con su cuadro de mando listo.",
            self._ahora(),
        )
        proyecto = self.repo.obtener_proyecto(proyecto_id)
        assert proyecto is not None
        return self._resumen_proyecto(proyecto)

    def listar_proyectos(self) -> list[dict]:
        """Lista los proyectos con su resumen de tarjeta.

        Incluye archivados y papelera con sus marcas; la interfaz los
        separa en secciones. Antes de listar se purga la papelera
        caducada (más de 30 días).

        Returns:
            Resúmenes ordenados por actividad reciente.
        """
        self._purgar_papelera_caducada()
        resumenes = [self._resumen_proyecto(p) for p in self.repo.listar_proyectos()]
        resumenes.sort(key=lambda r: r["ultima_actividad"], reverse=True)
        return resumenes

    @_con_cerrojo
    def renombrar_proyecto(self, proyecto_id: str, nombre: str, descripcion: str = "") -> dict:
        """Renombra un proyecto y actualiza su descripción.

        Args:
            proyecto_id: id del proyecto.
            nombre: nombre nuevo.
            descripcion: descripción breve nueva.

        Returns:
            Resumen actualizado.

        Raises:
            ValueError: si el proyecto no existe o el nombre viene vacío.
        """
        proyecto = self._proyecto_o_error(proyecto_id)
        proyecto.nombre = self._nombre_proyecto_limpio(nombre)
        proyecto.descripcion = descripcion or ""
        self.repo.guardar_proyecto(proyecto)
        self._registrar_actividad(
            proyecto.id, f"Proyecto renombrado a «{proyecto.nombre}».", self._ahora()
        )
        return self._resumen_proyecto(proyecto)

    @_con_cerrojo
    def duplicar_proyecto(self, proyecto_id: str, con_datos: bool = True) -> dict:
        """Duplica un proyecto como «Nombre (copia)».

        Nunca se copian las llaves guardadas de las fuentes:
        la copia nace sin llave y hay que guardarla de nuevo si se
        quiere pasada automática. Sin datos, las fuentes quedan sin
        cargas: el lienzo conserva su forma y cada fuente se recarga
        cuando toque.

        Args:
            proyecto_id: id del proyecto a duplicar.
            con_datos: si se copian también las cargas con sus filas.

        Returns:
            Resumen del proyecto copia.

        Raises:
            ValueError: si el proyecto no existe.
        """
        original = self._proyecto_o_error(proyecto_id)
        copia = Proyecto(
            id=_nuevo_id(),
            nombre=f"{original.nombre} (copia)"[:200],
            creado_en=self._ahora(),
            descripcion=original.descripcion,
        )
        self.repo.guardar_proyecto(copia)
        mapa_fuentes: dict[str, str] = {}
        for fuente in self.repo.listar_fuentes(proyecto_id):
            nueva = Fuente(
                id=_nuevo_id(),
                proyecto_id=copia.id,
                nombre=fuente.nombre,
                tipo_archivo=fuente.tipo_archivo,
                huella_sha256=fuente.huella_sha256,
                columnas=fuente.columnas,
                creado_en=fuente.creado_en,
                origen=fuente.origen,
                identidad=fuente.identidad,
                detalle={
                    clave: valor
                    for clave, valor in dict(fuente.detalle).items()
                    if clave not in ("llave_guardada", "llave_guardada_en")
                },
            )
            mapa_fuentes[fuente.id] = nueva.id
            self.repo.guardar_fuente(nueva)
            if con_datos:
                for carga in self.repo.listar_cargas(fuente.id):
                    self.repo.guardar_carga(
                        Carga(
                            id=_nuevo_id(),
                            fuente_id=nueva.id,
                            fecha=carga.fecha,
                            num_filas=carga.num_filas,
                            aviso_total=carga.aviso_total,
                        ),
                        self.repo.filas_de_carga(carga.id),
                    )
        nodos, conexiones = self.repo.cargar_flujo(proyecto_id)
        mapa_nodos = {nodo.id: _nuevo_id() for nodo in nodos}
        nodos_copia = []
        for nodo in nodos:
            nodos_copia.append(
                Nodo(
                    id=mapa_nodos[nodo.id],
                    proyecto_id=copia.id,
                    tipo=nodo.tipo,
                    accion=nodo.accion,
                    fuente_id=mapa_fuentes.get(nodo.fuente_id) if nodo.fuente_id else None,
                    nombre=nodo.nombre,
                    parametros=dict(nodo.parametros),
                    x=nodo.x,
                    y=nodo.y,
                    padre_id=mapa_nodos.get(nodo.padre_id) if nodo.padre_id else None,
                    nombre_propio=nodo.nombre_propio,
                )
            )
        conexiones_copia = [
            Conexion(
                id=_nuevo_id(),
                proyecto_id=copia.id,
                origen_id=mapa_nodos[conexion.origen_id],
                destino_id=mapa_nodos[conexion.destino_id],
                salida=conexion.salida,
                puerto=conexion.puerto,
            )
            for conexion in conexiones
        ]
        self.repo.guardar_flujo(copia.id, nodos_copia, conexiones_copia)
        mapa_salidas: dict[str, str] = {}
        salidas_copia = []
        for salida in self.repo.listar_salidas(proyecto_id):
            nuevo_id = _nuevo_id()
            mapa_salidas[salida.id] = nuevo_id
            salidas_copia.append(
                Salida(
                    id=nuevo_id,
                    proyecto_id=copia.id,
                    nodo_id=mapa_nodos.get(salida.nodo_id, salida.nodo_id),
                    nombre=salida.nombre,
                    nombre_propio=salida.nombre_propio,
                    esquema=salida.esquema,
                )
            )
        self.repo.guardar_salidas(copia.id, salidas_copia)
        for informe in self.repo.listar_informes(proyecto_id):
            if informe.tipo == "pieza":
                continue  # se duplica tras el banco, con su pieza remapeada
            if informe.salida_id not in mapa_salidas:
                continue
            self.repo.guardar_informe(
                Informe(
                    id=_nuevo_id(),
                    proyecto_id=copia.id,
                    salida_id=mapa_salidas[informe.salida_id],
                    nombre=informe.nombre,
                    agrupar=informe.agrupar,
                    medida=informe.medida,
                    campo_medida=informe.campo_medida,
                    creado_en=informe.creado_en,
                    tipo=informe.tipo,
                    parametros=dict(informe.parametros),
                )
            )
        # Banco de construcción: piezas, cables y componentes propios se
        # duplican con ids nuevos y las salidas remapeadas.
        piezas_banco, cables_banco = self.repo.cargar_banco(proyecto_id)
        mapa_piezas = {pieza.id: _nuevo_id() for pieza in piezas_banco}
        piezas_copia = []
        for pieza in piezas_banco:
            parametros = dict(pieza.parametros)
            if pieza.tipo == "elegir_tabla":
                parametros["salida_id"] = mapa_salidas.get(
                    str(parametros.get("salida_id") or ""), ""
                )
            huecos = parametros.get("huecos")
            if isinstance(huecos, list):
                parametros["huecos"] = [
                    {
                        **hueco,
                        "origen_id": mapa_piezas.get(str(hueco.get("origen_id") or ""), ""),
                    }
                    if isinstance(hueco, dict)
                    else hueco
                    for hueco in huecos
                ]
            piezas_copia.append(
                PiezaBanco(
                    id=mapa_piezas[pieza.id],
                    proyecto_id=copia.id,
                    tipo=pieza.tipo,
                    nombre=pieza.nombre,
                    parametros=parametros,
                    x=pieza.x,
                    y=pieza.y,
                )
            )
        cables_copia = [
            CableBanco(
                id=_nuevo_id(),
                proyecto_id=copia.id,
                origen_id=mapa_piezas[cable.origen_id],
                destino_id=mapa_piezas[cable.destino_id],
                puerto_origen=cable.puerto_origen,
                puerto_destino=cable.puerto_destino,
                salida=cable.salida,
                modo=cable.modo,
            )
            for cable in cables_banco
            if cable.origen_id in mapa_piezas and cable.destino_id in mapa_piezas
        ]
        if piezas_copia or cables_copia:
            self.repo.guardar_banco(copia.id, piezas_copia, cables_copia)
        for componente in self.repo.listar_componentes_banco(proyecto_id):
            definicion = json.loads(json.dumps(componente.definicion))
            for dato in definicion.get("piezas") or []:
                if isinstance(dato, dict) and dato.get("tipo") == "elegir_tabla":
                    parametros = dato.setdefault("parametros", {})
                    parametros["salida_id"] = mapa_salidas.get(
                        str(parametros.get("salida_id") or ""), ""
                    )
            self.repo.guardar_componente_banco(
                ComponenteBanco(
                    id=_nuevo_id(),
                    proyecto_id=copia.id,
                    nombre=componente.nombre,
                    definicion=definicion,
                    creado_en=componente.creado_en,
                )
            )
        # Tarjetas del banco: vinculadas a la pieza copiada; si la
        # pieza ya no estaba, la tarjeta sigue marcada sin origen.
        for informe in self.repo.listar_informes(proyecto_id):
            if informe.tipo != "pieza":
                continue
            self.repo.guardar_informe(
                Informe(
                    id=_nuevo_id(),
                    proyecto_id=copia.id,
                    salida_id=None,
                    nombre=informe.nombre,
                    agrupar=(),
                    medida="pieza",
                    campo_medida=None,
                    creado_en=informe.creado_en,
                    tipo="pieza",
                    parametros=dict(informe.parametros),
                    pieza_id=mapa_piezas.get(informe.pieza_id or "", informe.pieza_id),
                )
            )
        if con_datos:
            # Con datos, la copia es la foto que su nombre promete:
            # también los resultados guardados de Trabajo y del
            # banco, remapeados, para que salidas y piezas nazcan
            # al día sin re-ejecutar nada.
            self._copiar_resultados_duplicado(
                proyecto_id, copia.id, nodos, conexiones,
                nodos_copia, conexiones_copia, salidas_copia,
                piezas_copia, cables_copia, mapa_nodos, mapa_salidas,
                mapa_piezas, mapa_fuentes,
            )
        # Los avisos no viajan a la copia y se declara:
        # reglas, episodios, registro y resúmenes quedan en el
        # proyecto original; la copia empieza sin vigilar nada y
        # ningún valor personal viaja por esta puerta.
        hay_avisos = bool(
            self.repo.listar_reglas_aviso_dashboard(proyecto_id)
            or self.repo.listar_registro_aviso_dashboard(proyecto_id))
        declaracion_avisos = (
            "Los avisos no viajan a la copia: reglas, episodios, "
            "registro y resúmenes quedan en el proyecto original "
            "y la copia empieza sin vigilar ninguna cifra."
            if hay_avisos else
            "Sin avisos que copiar: la copia empieza sin vigilar "
            "ninguna cifra.")
        self._registrar_actividad(
            copia.id,
            f"Proyecto duplicado desde «{original.nombre}»"
            + (" con sus datos cargados y sus resultados tal cual estaban."
               if con_datos else " solo con los pasos, sin datos.")
            + " " + declaracion_avisos,
            self._ahora(),
        )
        resumen_copia = self._resumen_proyecto(copia)
        resumen_copia["avisos_declaracion"] = declaracion_avisos
        return resumen_copia

    def _copiar_resultados_duplicado(
        self, proyecto_id, copia_id, nodos, conexiones, nodos_copia,
        conexiones_copia, salidas_copia, piezas_copia, cables_copia,
        mapa_nodos, mapa_salidas, mapa_piezas, mapa_fuentes,
    ) -> None:
        """Copia ejecuciones y resultados guardados a la copia.

        La huella de vigencia lleva dentro ids de fuente y carga (y en
        el banco, la salida elegida y su huella): un resultado que
        estaba al día en el original se guarda con la huella
        recalculada de la copia y sigue al día; uno que ya estaba
        antiguo conserva su huella y sigue antiguo, sin fingir.
        """
        huellas_orig = self._huellas_actuales(proyecto_id, nodos, conexiones)
        huellas_copia = self._huellas_actuales(
            copia_id, nodos_copia, conexiones_copia)
        resultados = self.repo.listar_resultados_paso(
            proyecto_id, incluir_filas=True)
        por_ejecucion: dict[str, list] = {}
        for resultado in resultados:
            por_ejecucion.setdefault(resultado.ejecucion_id, []).append(
                resultado)
        ejecuciones = self.repo.listar_ejecuciones(proyecto_id, limite=10000)
        ids_ejecucion = {e.id for e in ejecuciones}
        # Resultados cuya ejecución ya no consta en el registro: se
        # copian igual, bajo una ejecución de la copia con su fecha.
        for ejecucion_id, suyos in por_ejecucion.items():
            if ejecucion_id not in ids_ejecucion and suyos:
                fecha = max(r.creado_en for r in suyos)
                ejecuciones.append(Ejecucion(
                    id=ejecucion_id, proyecto_id=proyecto_id,
                    estado="completada", iniciada_en=fecha,
                    terminada_en=fecha,
                ))
        for ejecucion in reversed(ejecuciones):
            nuevo_id_ejecucion = _nuevo_id()
            registro = []
            for entrada in ejecucion.registro:
                entrada = dict(entrada)
                if entrada.get("nodo_id") in mapa_nodos:
                    entrada["nodo_id"] = mapa_nodos[entrada["nodo_id"]]
                registro.append(entrada)
            copia_ejecucion = Ejecucion(
                id=nuevo_id_ejecucion,
                proyecto_id=copia_id,
                estado=ejecucion.estado,
                iniciada_en=ejecucion.iniciada_en,
                terminada_en=ejecucion.terminada_en,
                duracion_ms=ejecucion.duracion_ms,
                resumen=dict(ejecucion.resumen),
                registro=tuple(registro),
            )
            suyos_copia = []
            for resultado in reversed(
                    por_ejecucion.get(ejecucion.id, [])):
                nodo_copia = mapa_nodos.get(resultado.nodo_id)
                if nodo_copia is None:
                    continue
                vigente = (
                    resultado.estado in ("completado", "parcial")
                    and resultado.nodo_id in huellas_orig
                    and resultado.huella == huellas_orig[resultado.nodo_id][1]
                    and nodo_copia in huellas_copia
                )
                if vigente:
                    componentes, huella = huellas_copia[nodo_copia]
                    componentes = dict(componentes)
                    cuentas = resultado.componentes.get("cuentas_dentro")
                    if isinstance(cuentas, dict):
                        componentes["cuentas_dentro"] = {
                            mapa_nodos.get(clave, clave): valor
                            for clave, valor in cuentas.items()
                        }
                else:
                    componentes, huella = (
                        dict(resultado.componentes), resultado.huella)
                suyos_copia.append(ResultadoPaso(
                    id=_nuevo_id(),
                    proyecto_id=copia_id,
                    ejecucion_id=nuevo_id_ejecucion,
                    nodo_id=nodo_copia,
                    salida_id=mapa_salidas.get(resultado.salida_id or ""),
                    huella=huella,
                    componentes=componentes,
                    estado=resultado.estado,
                    columnas=tuple(resultado.columnas),
                    creado_en=resultado.creado_en,
                    filas=tuple(dict(f) for f in resultado.filas),
                    filas_error=tuple(
                        dict(f) for f in resultado.filas_error),
                    filas_entrada=resultado.filas_entrada,
                    filas_salida=resultado.filas_salida,
                    total_filas_error=resultado.total_filas_error,
                    errores_previos=resultado.errores_previos,
                    descartadas=resultado.descartadas,
                    detalle_descartadas=tuple(
                        dict(f) for f in resultado.detalle_descartadas),
                    avisos=tuple(resultado.avisos),
                    completo=resultado.completo,
                    bytes_guardados=resultado.bytes_guardados,
                    duracion_ms=resultado.duracion_ms,
                    reutilizado=False,
                ))
            self.repo.guardar_ejecucion(copia_ejecucion, suyos_copia)
        # Resultados del banco: misma regla de huella.
        guardados_banco = self.repo.listar_resultados_banco(proyecto_id)
        if not guardados_banco or not piezas_copia:
            return
        estados_orig = self._evaluar_banco(proyecto_id)["estados"]
        por_id_copia = {pieza.id: pieza for pieza in piezas_copia}
        orden = banco_mod.validar_grafo(piezas_copia, cables_copia)
        huellas_pieza: dict[str, str] = {}
        for pieza_id in orden:
            pieza = por_id_copia[pieza_id]
            huellas_entrada = []
            for cable in cables_copia:
                if cable.destino_id != pieza_id:
                    continue
                hermanas = [
                    hermana for hermana in cables_copia
                    if hermana.origen_id == cable.origen_id
                    and hermana.salida == cable.salida
                    and hermana.modo == "repartir"
                    and hermana.puerto_destino == "tabla"
                ]
                turno = (
                    f"{hermanas.index(cable)}/{len(hermanas)}"
                    if cable.modo == "repartir" and cable in hermanas
                    else "-"
                )
                huellas_entrada.append(
                    f"{huellas_pieza[cable.origen_id]}|{cable.salida}"
                    f"|{cable.modo}|{turno}"
                )
            huella_origen = ""
            if pieza.tipo == "elegir_tabla":
                _contexto, huella_origen = self._contexto_elegir_banco(
                    copia_id, pieza, salidas_copia)
            huellas_pieza[pieza_id] = banco_mod.huella_pieza(
                pieza, huellas_entrada, huella_origen)
        mapa_ids = {**mapa_fuentes, **mapa_salidas, **mapa_piezas,
                    **mapa_nodos}

        def remapear(valor):
            if isinstance(valor, str):
                return mapa_ids.get(valor, valor)
            if isinstance(valor, dict):
                return {clave: remapear(v) for clave, v in valor.items()}
            if isinstance(valor, list):
                return [remapear(v) for v in valor]
            return valor

        a_guardar = []
        for guardado in guardados_banco:
            pieza_copia = mapa_piezas.get(guardado.pieza_id)
            if pieza_copia is None:
                continue
            estado_orig = estados_orig.get(guardado.pieza_id) or {}
            vigente = guardado.huella == estado_orig.get("huella")
            a_guardar.append(ResultadoPiezaBanco(
                id=_nuevo_id(),
                proyecto_id=copia_id,
                pieza_id=pieza_copia,
                huella=huellas_pieza[pieza_copia] if vigente
                else guardado.huella,
                estado=guardado.estado,
                datos=remapear(json.loads(json.dumps(
                    guardado.datos, ensure_ascii=False, default=str))),
                creado_en=guardado.creado_en,
            ))
        if a_guardar:
            self.repo.guardar_resultados_banco(a_guardar)

    @_con_cerrojo
    def archivar_proyecto(self, proyecto_id: str, archivado: bool) -> dict:
        """Archiva o desarchiva un proyecto (reversible, sin borrar nada).

        Args:
            proyecto_id: id del proyecto.
            archivado: ``True`` para archivar, ``False`` para desarchivar.

        Returns:
            Resumen actualizado.

        Raises:
            ValueError: si el proyecto no existe.
        """
        proyecto = self._proyecto_o_error(proyecto_id)
        proyecto.archivado = bool(archivado)
        self.repo.guardar_proyecto(proyecto)
        self._registrar_actividad(
            proyecto.id,
            "Proyecto archivado." if archivado else "Proyecto desarchivado.",
            self._ahora(),
        )
        return self._resumen_proyecto(proyecto)

    @_con_cerrojo
    def borrar_proyecto(self, proyecto_id: str) -> dict:
        """Mueve un proyecto a la papelera (recuperable 30 días).

        Args:
            proyecto_id: id del proyecto.

        Returns:
            Resumen con la fecha de papelera.

        Raises:
            ValueError: si el proyecto no existe.
        """
        proyecto = self._proyecto_o_error(proyecto_id)
        proyecto.eliminado_en = self._ahora()
        self.repo.guardar_proyecto(proyecto)
        return self._resumen_proyecto(proyecto)

    @_con_cerrojo
    def restaurar_proyecto(self, proyecto_id: str) -> dict:
        """Saca un proyecto de la papelera.

        Args:
            proyecto_id: id del proyecto.

        Returns:
            Resumen actualizado.

        Raises:
            ValueError: si el proyecto no existe o no está en la papelera.
        """
        proyecto = self.repo.obtener_proyecto(proyecto_id)
        if proyecto is None:
            raise ValueError("Ese proyecto no existe. Vuelve a la lista de proyectos.")
        if proyecto.eliminado_en is None:
            raise ValueError("Ese proyecto no está en la papelera.")
        proyecto.eliminado_en = None
        self.repo.guardar_proyecto(proyecto)
        self._registrar_actividad(
            proyecto.id, "Proyecto restaurado desde la papelera.", self._ahora()
        )
        return self._resumen_proyecto(proyecto)

    @_con_cerrojo
    def purgar_proyecto(
        self, proyecto_id: str, forzar: bool = False
    ) -> dict:
        """Borra del todo un proyecto que está en la papelera.

        Antes se borran las llaves guardadas de todas sus fuentes
        del almacén (llavero o cifrado de la cuenta). Si alguna
        no se puede borrar, la purga se detiene y el proyecto se
        queda en la papelera para reintentarlo tras desbloquear
        el almacén: nunca queda una llave huérfana en silencio.
        Solo con ``forzar`` (confirmación expresa de la persona)
        se purga dejando esas llaves en el almacén, declarado en
        la respuesta y en el registro.

        Args:
            proyecto_id: id del proyecto.
            forzar: purgar aunque alguna llave no se pueda borrar.

        Returns:
            Dict {purgado, llaves_no_borradas, aviso}: aviso en
            llano solo si alguna llave quedó en el almacén.

        Raises:
            ErrorPurgaLlaves: si alguna llave no se pudo borrar
                y no se fuerza; el proyecto no se ha borrado.
            ValueError: si el proyecto no existe o no está en la papelera.
        """
        proyecto = self.repo.obtener_proyecto(proyecto_id)
        if proyecto is None:
            raise ValueError("Ese proyecto no existe. Vuelve a la lista de proyectos.")
        if proyecto.eliminado_en is None:
            raise ValueError(
                "Solo se borra del todo desde la papelera. "
                "Primero elimina el proyecto y luego bórralo de la papelera."
            )
        borradas, fallidas = self._borrar_llaves_de_proyecto(proyecto_id)
        if fallidas and not forzar:
            nombres = ", ".join(f"«{nombre}»" for nombre in fallidas)
            donde = (
                "del almacén cifrado de tu cuenta"
                if self.modo_servidor
                else "del llavero de este equipo")
            mensaje = (
                "No se ha borrado el proyecto: la llave guardada "
                f"de {nombres} no se ha podido borrar {donde} "
                "(puede estar bloqueado o no responder), y borrar "
                "el proyecto la dejaría huérfana en el almacén. "
                "El proyecto se queda en la papelera: desbloquea "
                "tu sesión o el llavero y vuelve a intentarlo.")
            if borradas:
                mensaje += (
                    " Las llaves de "
                    + ", ".join(f"«{nombre}»" for nombre in borradas)
                    + " sí se han borrado; si restauras el "
                    "proyecto, vuelve a guardarlas en Ajustes, "
                    "«Llaves de fuentes».")
            raise ErrorPurgaLlaves(mensaje, fallidas)
        self.repo.borrar_proyecto(proyecto_id)
        aviso = ""
        if fallidas:
            aviso = (
                "Proyecto borrado del todo, pero ojo: la llave "
                "guardada de "
                + ", ".join(f"«{nombre}»" for nombre in fallidas)
                + " no se ha podido borrar y queda en el almacén "
                "de llaves. Bórrala allí si ya no la necesitas.")
        # Borrar el proyecto borra su registro con él
        # (cascada); el borrado mismo queda firmado en el
        # registro de la cuenta o del equipo, sin nombre del
        # proyecto (podría llevar un dato personal). Las
        # llaves que queden en el almacén se declaran por nombre
        # de fuente, sin ningún valor.
        self._hecho_registro_seguro(
            "proyecto_borrado",
            "Proyecto borrado del todo desde la papelera; su "
            "registro se ha borrado con él."
            + (f" {aviso}" if aviso else ""),
            detalle={"proyecto_id": proyecto_id,
                     "llaves_no_borradas": fallidas})
        return {"purgado": True, "llaves_no_borradas": fallidas,
                "aviso": aviso}

    def detalle_proyecto(self, proyecto_id: str) -> dict:
        """Devuelve el proyecto con sus fuentes y el total de avisos.

        Args:
            proyecto_id: id del proyecto.

        Returns:
            Dict {id, nombre, descripcion, creado_en, avisos_total,
            aviso_ultima_pasada, estado_etapas, fuentes}, donde
            avisos_total suma los avisos de la última carga de cada
            fuente y estado_etapas dice el estado de cada etapa
            para la banda de navegación.

        Raises:
            ValueError: si el proyecto no existe.
        """
        proyecto = self._proyecto_o_error(proyecto_id)
        fuentes = self.repo.listar_fuentes(proyecto_id)
        avisos_total = 0
        sin_cargar = 0
        for fuente in fuentes:
            ultima = self.repo.ultima_carga(fuente.id)
            if ultima is not None:
                avisos_total += ultima.aviso_total
            else:
                sin_cargar += 1
        aviso_pasada = self._aviso_ultima_pasada(proyecto_id)
        return {
            "id": proyecto.id,
            "nombre": proyecto.nombre,
            "descripcion": proyecto.descripcion,
            "creado_en": proyecto.creado_en.isoformat(),
            "avisos_total": avisos_total,
            # Al entrar en el proyecto se
            # ve la pasada fallida, no solo en «6 · Programar».
            "aviso_ultima_pasada": aviso_pasada,
            # Estado de cada etapa para la banda de
            # navegación, de datos ya guardados y sin entrar en
            # cada etapa. Solo presentación: no cambia reglas.
            "estado_etapas": self._estado_etapas(
                proyecto_id, len(fuentes), sin_cargar, avisos_total,
                aviso_pasada),
            "fuentes": [self._detalle_fuente(fuente) for fuente in fuentes],
        }

    def _estado_etapas(self, proyecto_id: str, num_fuentes: int,
                       sin_cargar: int, avisos_total: int,
                       aviso_pasada: dict | None) -> dict:
        """Estado visible de las seis etapas para la banda.

        Args:
            proyecto_id: id del proyecto activo.
            num_fuentes: fuentes registradas del proyecto.
            sin_cargar: fuentes aún sin ninguna carga.
            avisos_total: avisos de la última carga de cada fuente.
            aviso_pasada: aviso de la última pasada programada.

        Returns:
            Dict etapa -> {codigo, detalle}, con codigo en
            listo/aviso/error/espera/pendiente y detalle en llano
            para lector y título. Nada se inventa: sin datos, la
            etapa queda pendiente.
        """
        def estado(codigo: str, detalle: str) -> dict:
            return {"codigo": codigo, "detalle": detalle}

        if num_fuentes == 0:
            llegada = estado("pendiente", "todavía sin fuentes")
        elif sin_cargar:
            detalle = (f"falta cargar {sin_cargar} "
                       + ("fuente" if sin_cargar == 1 else "fuentes"))
            if avisos_total:
                detalle += (f" y hay {avisos_total} "
                            + ("aviso" if avisos_total == 1 else "avisos"))
            llegada = estado("espera", detalle)
        elif avisos_total:
            llegada = estado(
                "aviso",
                f"{avisos_total} "
                + ("aviso" if avisos_total == 1 else "avisos")
                + " en la última carga")
        else:
            llegada = estado("listo", "fuentes cargadas sin avisos")

        nodos, _conexiones = self.repo.cargar_flujo(proyecto_id)
        pasos = sum(1 for nodo in nodos if nodo.tipo == "accion")
        salidas = self.repo.listar_salidas(proyecto_id)
        informes = self.repo.listar_informes(proyecto_id)
        ejecutando = bool(self._ejecuciones_en_curso.get(proyecto_id))
        ultima = self.repo.ultima_ejecucion(proyecto_id)
        estado_ejecucion = ultima.estado if ultima is not None else None

        if ejecutando:
            trabajo = estado("espera", "ejecutando la transformación")
        elif estado_ejecucion == "error":
            trabajo = estado("error", "la última ejecución falló")
        elif estado_ejecucion == "completada_con_errores":
            trabajo = estado(
                "aviso", "la última ejecución terminó con errores")
        elif estado_ejecucion == "detenida":
            trabajo = estado("aviso", "la última ejecución se detuvo")
        elif estado_ejecucion == "completada":
            # Transformó bien aunque el flujo sea fuente -> salida
            # sin pasos: verde y tic como las demás etapas.
            trabajo = estado("listo", "ejecutado sin errores")
        elif pasos:
            trabajo = estado("pendiente", "pasos sin ejecutar todavía")
        else:
            trabajo = estado("pendiente", "todavía sin pasos")

        if not salidas:
            salida = estado("pendiente", "todavía sin salidas")
        elif estado_ejecucion == "error":
            salida = estado("error", "la última ejecución falló")
        elif estado_ejecucion in ("completada_con_errores", "detenida"):
            salida = estado(
                "aviso", "la última ejecución no fue buena del todo")
        elif estado_ejecucion == "completada":
            salida = estado("listo", "salidas con resultado")
        else:
            salida = estado(
                "pendiente", "salidas sin ejecutar todavía")

        if not informes and not salidas:
            dashboard = estado(
                "pendiente", "todavía sin salida para el Dashboard")
        elif estado_ejecucion in ("error", "completada_con_errores",
                                  "detenida"):
            # Habiendo salidas (aunque aún no
            # haya informes) la salida sí se ejecutó; decir
            # «sin ejecutar todavía» era falso. Aviso, como
            # manda el mapa, con el detalle veraz de cada caso;
            # ese detalle es el que llega a aria-label y title.
            detalle_dashboard = {
                "completada_con_errores":
                    "la última ejecución terminó con errores: "
                    "cifras por actualizar",
                "error":
                    "la última ejecución falló: cifras por "
                    "actualizar",
                "detenida":
                    "la última ejecución se detuvo: cifras por "
                    "actualizar",
            }[estado_ejecucion]
            dashboard = estado("aviso", detalle_dashboard)
        elif not informes and estado_ejecucion != "completada":
            # El Dashboard es dinámico desde la salida trabajada:
            # pendiente solo si de verdad no se ha ejecutado.
            dashboard = estado(
                "pendiente", "salida sin ejecutar todavía")
        else:
            dashboard = estado(
                "listo", "paneles con los datos trabajados")

        programar = estado("pendiente", "sin programaciones activas")
        try:
            programaciones = self.repo.listar_programaciones(
                proyecto_id)
            ilegibles = (
                self.repo.listar_programaciones_ilegibles(proyecto_id)
                if hasattr(self.repo,
                           "listar_programaciones_ilegibles")
                else [])
        except Exception:
            # Esquema anterior a Programar: la etapa queda
            # pendiente y entrar en el proyecto no se rompe.
            programaciones, ilegibles = [], []
        activas = sum(1 for p in programaciones if p.activa)
        if activas:
            programar = estado(
                "espera",
                f"{activas} "
                + ("programación activa esperando su hora"
                   if activas == 1
                   else "programaciones activas esperando su hora"))
        if aviso_pasada:
            if aviso_pasada.get("tipo") == "destino_no_dejado":
                programar = estado(
                    "aviso",
                    "el resultado no se dejó en la carpeta destino")
            elif aviso_pasada.get("estado") == "omitida":
                programar = estado(
                    "aviso", "la última pasada programada se omitió")
            else:
                # Fallo de pasada en ámbar (aviso), rojo solo
                # en borrar; las cifras anteriores siguen intactas.
                programar = estado(
                    "aviso",
                    "la última pasada programada no se ejecutó")
        if ilegibles:
            programar = estado(
                "aviso", "hay una programación que no se puede leer")

        return {
            "proyectos": estado("listo", "hay un proyecto activo"),
            "llegada": llegada,
            "trabajo": trabajo,
            "salida": salida,
            "informes": dashboard,
            "programar": programar,
        }

    def historial_proyecto(self, proyecto_id: str) -> dict:
        """Historial del proyecto en llano: ejecuciones, cargas y actividad.

        Solo hechos guardados: un proyecto antiguo sin registros devuelve
        las listas con lo que haya, aunque vayan vacías; nada se inventa.

        Args:
            proyecto_id: id del proyecto.

        Returns:
            Dict {ejecuciones, cargas, actividad}, cada lista de lo más
            reciente a lo más antiguo y con 100 entradas como máximo.

        Raises:
            ValueError: si el proyecto no existe o está en la papelera.
        """
        self._proyecto_o_error(proyecto_id)
        ejecuciones = [
            {
                "fecha": (ejecucion.terminada_en or ejecucion.iniciada_en).isoformat(),
                "estado": ejecucion.estado,
                "etiqueta": _etiqueta_ejecucion(ejecucion.estado),
                "alcance": _alcance_de_resumen(ejecucion.resumen),
                "resumen": ejecucion.resumen.get("texto", ""),
                "filas_salida": ejecucion.resumen.get("filas_salida"),
                "filas_error": ejecucion.resumen.get("filas_error"),
                "duracion_ms": ejecucion.duracion_ms,
            }
            for ejecucion in self.repo.listar_ejecuciones(proyecto_id, limite=100)
        ]
        cargas = []
        secuencia = 0
        for fuente in self.repo.listar_fuentes(proyecto_id):
            for carga in self.repo.listar_cargas(fuente.id):
                secuencia += 1
                cargas.append(
                    {
                        "fecha": carga.fecha.isoformat(),
                        "fuente": fuente.nombre,
                        "num_filas": carga.num_filas,
                        "aviso_total": carga.aviso_total,
                        # Desempate por llegada: dos cargas en el mismo
                        # segundo salen la última primero, no al revés.
                        "_orden": (carga.fecha, secuencia),
                    }
                )
        cargas.sort(key=lambda carga: carga["_orden"], reverse=True)
        for carga in cargas:
            del carga["_orden"]
            # Sin actividad gemela que la firme, la carga antigua
            # se enseña «sin registrar quién», sin inventar firma.
            carga["quien"] = "sin registrar quién"
        for ejecucion in ejecuciones:
            # Igual la ejecución sin gemela que la firme.
            ejecucion["quien"] = "sin registrar quién"
        hechos_actividad = self.repo.listar_actividad(
            proyecto_id, limite=100)
        consumidas: set[int] = set()
        # La ejecución ya va como entrada propia con su
        # detalle: su actividad gemela (misma fecha y mismo texto)
        # se retira una a una y su «quién» firma la entrada de
        # ejecución, que queda una sola vez y firmada; sin firma
        # en la gemela, «sin registrar quién», sin inventarla.
        for ejecucion in ejecuciones:
            if not ejecucion["resumen"]:
                continue
            for indice, hecho in enumerate(hechos_actividad):
                if indice in consumidas:
                    continue
                if (hecho["fecha"].isoformat() == ejecucion["fecha"]
                        and hecho["texto"] == ejecucion["resumen"]):
                    consumidas.add(indice)
                    ejecucion["quien"] = actor_de_campos(
                        hecho.get("actor_tipo"),
                        hecho.get("actor_cuenta_id"),
                        hecho.get("actor_correo"),
                        hecho.get("actor_rol")).quien
                    break
        # La carga tampoco se enseña dos veces. Su actividad
        # gemela (misma fecha y texto de subida/recarga/actualizada
        # de esa fuente) se retira y su «quién» firma la entrada de
        # carga, que queda una sola vez y firmada.
        for carga in cargas:
            patron = re.compile(
                r"^Fuente «" + re.escape(carga["fuente"])
                + r"» (?:subida|cargada|vuelta a cargar|"
                r"actualizada desde su origen) con [\d.]+ filas?\b")
            for indice, hecho in enumerate(hechos_actividad):
                if indice in consumidas:
                    continue
                if (hecho["fecha"].isoformat() == carga["fecha"]
                        and patron.match(hecho["texto"] or "")):
                    consumidas.add(indice)
                    carga["quien"] = actor_de_campos(
                        hecho.get("actor_tipo"),
                        hecho.get("actor_cuenta_id"),
                        hecho.get("actor_correo"),
                        hecho.get("actor_rol")).quien
                    break
        actividad = [
            {"fecha": hecho["fecha"].isoformat(),
             "texto": hecho["texto"],
             # Firmada desde; lo anterior, «sin registrar
             # quién», sin inventar firma.
             "quien": actor_de_campos(
                 hecho.get("actor_tipo"),
                 hecho.get("actor_cuenta_id"),
                 hecho.get("actor_correo"),
                 hecho.get("actor_rol")).quien}
            for indice, hecho in enumerate(hechos_actividad)
            if indice not in consumidas
        ]
        return {
            "ejecuciones": ejecuciones,
            "cargas": cargas[:100],
            "actividad": actividad,
        }
