"""Plantillas y catálogo del buscador de intención.

La persona cuenta su tarea, el catálogo propone tarjetas por
probabilidad y el proyecto nace desde la plantilla elegida.
"""

import contextlib
import hashlib
from copy import deepcopy

from etlmaster.buscador.bases import PLANTILLAS_GENERALES
from etlmaster.buscador.busqueda import buscar_catalogo
from etlmaster.buscador.cuarentena import plan_medicion_sesion_r
from etlmaster.buscador.metadatos import filtros_catalogo, metadatos_plantilla
from etlmaster.buscador.preguntas_guiadas import PAQUETES_R_CERRADO, PREGUNTAS_GUIADAS, PROBLEMAS
from etlmaster.buscador.resolucion import resolver_intencion
from etlmaster.dominio.dominio import Carga, Conexion, Fuente, Nodo, Proyecto, Salida
from etlmaster.dominio.informes import Informe
from etlmaster.dominio.tipos import Columna
from etlmaster.trabajo.flujo_validacion import validar_flujo
from etlmaster.trabajo.plantillas import (
    catalogo_contextualizadas,
    catalogo_plantillas,
    categorias_plantilla,
    plantilla_por_id,
)

from .comun import _con_cerrojo, _nuevo_id
from .plantillas_contexto import (
    _aplicar_respuestas_contextualizada,
    _crear_banco_plantilla,
    _filas_ejemplo_plantilla,
    _validar_respuestas_contextualizada,
)
from .plantillas_variantes import _aplicar_variante_plantilla


class _Plantillas:
    def listar_plantillas(self) -> list[dict]:
        """Catálogo de plantillas por tipo de negocio, como datos.

        Returns:
            Lista con metadatos del asistente «¿Qué quieres resolver?»
            (sector, tipos de negocio, ritmo, para quién, qué necesita,
            qué obtiene, palabras clave), nombres visibles de pasos y
            huecos de fuente que espera cada plantilla. El catálogo vive
            en ``plantillas.py`` y crece añadiendo datos, sin tocar UI.

            Son las 64 de siempre (43 General + 21 sectoriales) y las
            304 sectoriales contextualizadas del registro de tareas,
            con sus preguntas simples y su mapeo de columnas. La
            interfaz oculta las contextualizadas en «Todos» sin
            búsqueda (Todos sigue en 64 tarjetas) y las enseña en su
            sector y al buscar con texto. Cada entrada lleva sus
            ``categorias`` de filtro ya fusionadas: la sectorial de
            sector compuesto aparece en las dos que nombra.
        """
        salida = []
        orden_general = {p["id"]: i for i, p in enumerate(PLANTILLAS_GENERALES)}
        catalogo = catalogo_plantillas() + catalogo_contextualizadas()
        for orden, plantilla in enumerate(catalogo):
            try:
                meta = metadatos_plantilla(plantilla["id"])
            except KeyError:
                meta = {}
            # La vista por defecto abre con las operaciones generales en
            # llano, no con las secundarias antiguas
            # «Preparar…»: nombre y textos salen de la base general.
            es_base_general = plantilla["id"] in orden_general
            salida.append(
                {
                    "id": plantilla["id"],
                    "nombre": meta.get("nombre", plantilla["nombre"])
                    if es_base_general
                    else plantilla["nombre"],
                    "sector": plantilla["sector"],
                    "categorias": categorias_plantilla(plantilla),
                    "contextualizada": bool(plantilla.get("contextualizada")),
                    "preguntas": plantilla.get("preguntas") or [],
                    "mapeo_columnas": plantilla.get("mapeo_columnas") or {},
                    "tipos_negocio": plantilla["tipos_negocio"],
                    "entornos": plantilla["entornos"],
                    "ritmo": plantilla["ritmo"],
                    "para_quien": meta.get("descripcion", plantilla["para_quien"])
                    if es_base_general
                    else plantilla["para_quien"],
                    "necesitas": meta.get("necesitas", plantilla["necesitas"])
                    if es_base_general
                    else plantilla["necesitas"],
                    "obtienes": meta.get("obtienes", plantilla["obtienes"])
                    if es_base_general
                    else plantilla["obtienes"],
                    "descripcion": meta.get("descripcion", plantilla["descripcion"])
                    if es_base_general
                    else plantilla["descripcion"],
                    "que_no_hace": plantilla["que_no_hace"],
                    "palabras_clave": plantilla["palabras_clave"],
                    "tarea_llano": plantilla.get("tarea_llano") or "",
                    "ejemplo_guiado": plantilla.get("ejemplo_guiado"),
                    "pasos": [paso["nombre"] for paso in plantilla["pasos"]],
                    "fuentes": [
                        {"nombre": fuente["nombre"], "hueco": fuente["hueco"]}
                        for fuente in plantilla["fuentes"]
                    ],
                    "salida": plantilla["salida"]["nombre"],
                    "tipo_catalogo": meta.get("tipo", "sector"),
                    "base_id": meta.get("base_id", plantilla["id"]),
                    "base_nombre": meta.get("base_nombre", plantilla["nombre"]),
                    "declaracion_base": (
                        f"Es {meta.get('base_nombre', '').lower()}, con los nombres de tu sector."
                        if meta.get("tipo") in ("sector", "sector_contextualizada")
                        else ""
                    ),
                    "variantes": meta.get("variantes", []),
                    "variante_preseleccionada": meta.get("variante_preseleccionada", ""),
                    "ajustes": meta.get("ajustes", []),
                    "ajuste_columnas": meta.get("ajuste_columnas"),
                    "selector_variantes": "visible",
                    "_orden": (
                        (0, orden_general[plantilla["id"]])
                        if es_base_general
                        else (1, orden)
                        if plantilla["sector"] == "General"
                        else (2, orden)
                        if not plantilla.get("contextualizada")
                        else (3, orden)
                    ),
                }
            )
        # General primero en Todos: operaciones en llano por inventario,
        # después el resto de General, las sectoriales y al final las
        # contextualizadas (ocultas en Todos sin búsqueda).
        salida.sort(key=lambda x: x.pop("_orden"))
        return salida

    def catalogo_buscador(self) -> dict:
        """54 problemas, 50 preguntas, filtros y paquetes R cerrados."""
        # Categorías ya fusionadas (sin «Academia y clínica» junto a
        # Academia/Clínica): Todos, General segunda y los sectores.
        sectores = sorted(
            {
                categoria
                for p in catalogo_plantillas() + catalogo_contextualizadas()
                for categoria in categorias_plantilla(p)
                if categoria != "General"
            }
        )
        return {
            "problemas": [dict(x) for x in PROBLEMAS],
            "preguntas_guiadas": [dict(x) for x in PREGUNTAS_GUIADAS],
            "filtros": filtros_catalogo(sectores),
            "paquetes_r": [dict(x) for x in PAQUETES_R_CERRADO],
            "plan_medicion_sesion_r": plan_medicion_sesion_r(),
        }

    def buscar_plantillas(self, texto: str = "", sector: str = "") -> list[dict]:
        """Busca por operación/variante; General antes que sector en Todos."""
        return buscar_catalogo(texto, sector)

    def resolver_intencion(self, texto: str = "") -> list[dict]:
        """Destino pieza+banco de una tarea contada en llano."""
        return resolver_intencion(texto)

    @_con_cerrojo
    def crear_proyecto_desde_plantilla(
        self,
        plantilla_id: str,
        variante_id: str = "",
        ajuste_columnas=None,
        con_ejemplo: bool = False,
        respuestas=None,
    ) -> dict:
        """Crea un proyecto desde una plantilla, sin datos y sin ejecutar.

        Las fuentes quedan registradas como huecos con las columnas
        esperadas declaradas y sin cargas; los pasos vienen hechos y
        conectados según el grafo de la plantilla hasta la salida, con
        su informe preparado. Nada precargado con filas: cargar los
        archivos y ejecutar sigue siendo decisión de la persona.

        Args:
            plantilla_id: id de la plantilla elegida.
            respuestas: respuestas a las preguntas simples de una
                contextualizada (dict pregunta_id -> respuesta), o
                ``None``/vacío si se saltan: el proyecto se crea
                igual, sin castigo. Cada respuesta se aplica de
                verdad (archivo anotado en su hueco, columnas
                renombradas en huecos y pasos, número en su paso,
                periodo anotado, apartar errores cambia la variante
                entre apartar y marcar donde el flujo lo permite).

        Returns:
            Resumen de tarjeta del proyecto creado, con la guía de tres
            pasos y los huecos que esperan archivo.

        Raises:
            ValueError: si la plantilla no existe.
        """
        plantilla_original = plantilla_por_id(plantilla_id)
        if plantilla_original is None:
            raise ValueError("Esa plantilla no existe. Elige una de la lista de plantillas.")
        plantilla = deepcopy(plantilla_original)
        meta = metadatos_plantilla(plantilla_id)
        respuestas_limpias = _validar_respuestas_contextualizada(plantilla, respuestas)
        variante_elegida = variante_id or meta["variante_preseleccionada"]
        # Apartar errores (solo excepciones/reglas lo preguntan)
        # decide la variante de verdad: apartar o dejar dentro
        # marcadas. Manda sobre la preseleccionada, no sobre una
        # variante elegida a mano en el detalle.
        if "apartar-errores" in respuestas_limpias and not variante_id:
            variante_elegida = (
                "apartar-excepciones"
                if respuestas_limpias["apartar-errores"].startswith("sí")
                else "marcar-excepciones"
            )
        if variante_elegida not in {v["id"] for v in meta["variantes"]}:
            raise ValueError("Esa variante no existe para esta plantilla. Elige una de la lista.")
        # La sectorial antigua ya viene con su variante
        # preseleccionada en su flujo: no se reaplica. La
        # contextualizada hereda el flujo de su base general, así
        # que su variante preseleccionada se aplica siempre al
        # crear (también si es la elegida), igual que en la base
        # general o al elegir otra variante.
        nota_variante = ""
        if (
            plantilla.get("contextualizada")
            or plantilla_id == meta["base_id"]
            or variante_elegida != meta["variante_preseleccionada"]
        ):
            nota_variante = _aplicar_variante_plantilla(
                plantilla, meta["base_id"], variante_elegida, ajuste_columnas
            )
        elif ajuste_columnas:
            nota_variante = _aplicar_variante_plantilla(
                plantilla, meta["base_id"], "__solo_ajuste__", ajuste_columnas
            )
        notas_respuestas = (
            _aplicar_respuestas_contextualizada(plantilla, respuestas_limpias)
            if respuestas_limpias
            else []
        )
        ahora = self._ahora()
        proyecto = Proyecto(
            id=_nuevo_id(),
            nombre=(f"Ejemplo: {plantilla['nombre']}" if con_ejemplo else plantilla["nombre"]),
            creado_en=ahora,
            descripcion=(
                "Datos ficticios de ejemplo sobre la plantilla; "
                "puedes borrarlo cuando quieras. " + plantilla["descripcion"]
                if con_ejemplo
                else plantilla["descripcion"]
            ),
        )
        fuentes = []
        nodos = []
        nodo_por_clave: dict[str, Nodo] = {}
        for indice, definicion in enumerate(plantilla["fuentes"]):
            columnas = tuple(Columna(nombre, tipo) for nombre, tipo in definicion["columnas"])
            huella = hashlib.sha256(
                repr((definicion["nombre"], [c.nombre for c in columnas])).encode("utf-8")
            ).hexdigest()
            fuente = Fuente(
                id=_nuevo_id(),
                proyecto_id=proyecto.id,
                nombre=definicion["nombre"],
                tipo_archivo="csv",
                huella_sha256=huella,
                columnas=columnas,
                creado_en=ahora,
                origen="archivo",
                detalle={"plantilla": plantilla["id"], "hueco": definicion["hueco"]},
            )
            fuentes.append(fuente)
            nodo = Nodo(
                id=_nuevo_id(),
                proyecto_id=proyecto.id,
                tipo="fuente",
                accion=None,
                fuente_id=fuente.id,
                nombre=definicion["hueco"],
                parametros={},
                x=40.0,
                # La ficha de fuente mide unos 356 px de alto con el
                # texto del hueco: a 220 la siguiente la tapaba.
                y=float(40 + indice * 380),
            )
            nodos.append(nodo)
            nodo_por_clave[definicion["clave"]] = nodo
        conexiones = []
        for indice, paso in enumerate(plantilla["pasos"]):
            nodo = Nodo(
                id=_nuevo_id(),
                proyecto_id=proyecto.id,
                tipo="accion",
                accion=paso["accion"],
                fuente_id=None,
                nombre=paso["nombre"],
                parametros=paso["parametros"],
                x=float(420 + indice * 300),
                y=140.0,
            )
            nodos.append(nodo)
            nodo_por_clave[paso["clave"]] = nodo
            for puerto, entrada in enumerate(paso["entradas"]):
                conexiones.append(
                    Conexion(
                        id=_nuevo_id(),
                        proyecto_id=proyecto.id,
                        origen_id=nodo_por_clave[entrada].id,
                        destino_id=nodo.id,
                        salida="correcta",
                        puerto=puerto,
                    )
                )
        nodo_salida = Nodo(
            id=_nuevo_id(),
            proyecto_id=proyecto.id,
            tipo="salida",
            accion=None,
            fuente_id=None,
            nombre=plantilla["salida"]["nombre"],
            parametros={},
            nombre_propio=True,
            x=float(420 + len(plantilla["pasos"]) * 300),
            y=140.0,
        )
        nodos.append(nodo_salida)
        conexiones.append(
            Conexion(
                id=_nuevo_id(),
                proyecto_id=proyecto.id,
                origen_id=nodo_por_clave[plantilla["salida"]["entrada"]].id,
                destino_id=nodo_salida.id,
                salida="correcta",
                puerto=0,
            )
        )
        validar_flujo(nodos, conexiones)
        salida = Salida(
            id=_nuevo_id(),
            proyecto_id=proyecto.id,
            nodo_id=nodo_salida.id,
            nombre=plantilla["salida"]["nombre"],
            nombre_propio=True,
            esquema=(),
        )
        # Atómico: si guardar falla a mitad (disco lleno), el proyecto
        # recién creado se retira entero; no queda una tarjeta a
        # medias sin flujo ni salida en la lista.
        try:
            self.repo.guardar_proyecto(proyecto)
            for fuente in fuentes:
                self.repo.guardar_fuente(fuente)
                if con_ejemplo:
                    filas_ejemplo = _filas_ejemplo_plantilla(fuente.columnas)
                    self.repo.guardar_carga(
                        Carga(
                            id=_nuevo_id(),
                            fuente_id=fuente.id,
                            fecha=ahora,
                            num_filas=len(filas_ejemplo),
                            aviso_total=0,
                        ),
                        filas_ejemplo,
                    )
            self.repo.guardar_flujo(proyecto.id, nodos, conexiones)
            self.repo.guardar_salidas(proyecto.id, [salida])
            if plantilla.get("informe"):
                definicion_informe = plantilla["informe"]
                self.repo.guardar_informe(
                    Informe(
                        id=_nuevo_id(),
                        proyecto_id=proyecto.id,
                        salida_id=salida.id,
                        nombre=definicion_informe["nombre"],
                        agrupar=tuple(definicion_informe["agrupar"]),
                        medida=definicion_informe["medida"],
                        campo_medida=definicion_informe["campo_medida"],
                        creado_en=ahora,
                        parametros=(
                            {"orden": definicion_informe["orden"]}
                            if definicion_informe.get("orden")
                            else None
                        ),
                    )
                )
            _crear_banco_plantilla(self, proyecto.id, salida, plantilla, variante_elegida)
        except Exception:
            with contextlib.suppress(Exception):
                self.repo.borrar_proyecto(proyecto.id)
            raise
        huecos = [fuente.detalle["hueco"] for fuente in fuentes]
        # La actividad la lee la persona: la variante va con su
        # nombre en llano, nunca con su clave interna.
        variante_llano = next(
            (
                str(v.get("etiqueta") or v.get("nombre") or "")
                for v in meta.get("variantes") or []
                if v.get("id") == variante_elegida
            ),
            "",
        )
        self._actividad_segura(
            proyecto.id,
            f"Proyecto creado desde la plantilla «{plantilla['nombre']}» "
            f"(base «{meta['base_nombre']}»"
            + (f", variante «{variante_llano}»" if variante_llano else "")
            + "). "
            + (nota_variante + " " if nota_variante else "")
            + (
                "Respuestas aplicadas: " + "; ".join(notas_respuestas) + ". "
                if notas_respuestas
                else ""
            )
            + "Guía: 1) proyecto creado; 2) suelta tus archivos en los huecos "
            f"({'; '.join(huecos)}); 3) ejecuta y mira tu informe. "
            "Sin datos precargados.",
            ahora,
        )
        resumen = self._resumen_proyecto(proyecto)
        resumen["base_id"] = meta["base_id"]
        resumen["variante_id"] = variante_elegida
        resumen["guia_plantilla"] = [
            "Proyecto creado con el flujo ya montado.",
            (
                "Lleva datos ficticios de ejemplo: ejecútalo y mira el "
                "resultado; luego suelta tus archivos en los huecos de "
                "Llegada: " + "; ".join(huecos)
                if con_ejemplo
                else "Suelta tus archivos en los huecos de Llegada: " + "; ".join(huecos)
            ),
            "Ejecuta la transformación y mira tu informe en Informes.",
        ]
        resumen["con_ejemplo"] = con_ejemplo
        resumen["respuestas_aplicadas"] = notas_respuestas
        return resumen
