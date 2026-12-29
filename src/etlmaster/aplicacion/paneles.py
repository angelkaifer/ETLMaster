"""Paneles del Dashboard y sus fotos históricas.

La composición guardada del lienzo, sus versiones y las fotos
con fecha que permiten comparar cómo estaba el panel.
"""

import json
import uuid
from copy import deepcopy
from datetime import UTC, datetime
from typing import Any
from zoneinfo import ZoneInfo

from etlmaster.dashboard.arranque_base import etiqueta_periodo_llana, periodo_cerrado_para_foto
from etlmaster.dashboard.arranque_interaccion import interaccion_de_definicion
from etlmaster.dashboard.limites import declaracion_limites
from etlmaster.dashboard.paneles_definicion import (
    MAX_PANELES_PROYECTO,
    MAX_VERSIONES_PANEL,
    PLANTILLAS_PANEL,
    definicion_desde_plantilla,
    validar_definicion,
)
from etlmaster.dashboard.paneles_enviados import (
    definicion_para_otro_proyecto,
    duplicar_pieza,
    es_pieza_salud_arranque,
)

from .comun import (
    _MAX_ELEMENTOS_AGREGADO_FOTO,
    MAX_BYTES_FOTO_PANEL,
    MAX_FOTOS_PANEL,
    RETENCION_MESES_FOTO_PANEL,
    _acotar_agregado_foto,
    _jsonable_foto,
    _limite_retencion_foto,
    _numero_llano_foto,
    _sumar_meses,
)


class _Paneles:
    def _panel_dashboard_dict(self, panel: dict) -> dict:
        return {
            "id": panel["id"],
            "proyecto_id": panel["proyecto_id"],
            "nombre": panel["nombre"],
            "definicion": validar_definicion(panel["definicion"]),
            "orden": panel["orden"],
            "creado_en": panel["creado_en"].isoformat(),
            "actualizado_en": panel["actualizado_en"].isoformat(),
            "guardado": True,
        }

    def listar_paneles_dashboard(self, proyecto_id: str) -> list[dict]:
        """Paneles guardados del proyecto, en orden de pestaña."""
        self._proyecto_o_error(proyecto_id)
        return [
            self._panel_dashboard_dict(panel)
            for panel in self.repo.listar_paneles_dashboard(proyecto_id)
        ]

    def esqueleto_dashboard(self, proyecto_id: str) -> dict:
        """Forma del panel para la espera honesta.

        Solo lo ya guardado: paneles con sus piezas (id, título,
        tipo y posición) y las filas de cada salida desde metadatos.
        No calcula ninguna cifra, no perfila el arranque y no
        ejecuta nada: es la pieza barata que pinta el esqueleto en
        su hueco mientras el dashboard de verdad se calcula. Sin
        panel guardado todavía, ``paneles`` va vacío y el cliente
        pinta formas genéricas declaradas como componiendo, sin
        inventar piezas ni cifras.
        """
        self._proyecto_o_error(proyecto_id)
        paneles = []
        for panel in self.listar_paneles_dashboard(proyecto_id):
            definicion = panel.get("definicion") or {}
            piezas = []
            for pieza in definicion.get("piezas") or []:
                if not isinstance(pieza, dict):
                    continue
                # La pieza de salud del arranque antiguo no
                # se pinta ni en el esqueleto; su definición
                # guardada no se borra aquí.
                if es_pieza_salud_arranque(pieza):
                    continue
                receta = (pieza.get("opciones") or {}).get(
                    "arranque") or {}
                piezas.append({
                    "id": pieza.get("id"),
                    "titulo": pieza.get("titulo"),
                    "tipo": pieza.get("tipo"),
                    # Forma de verdad: el mapa se
                    # dibuja como mapa y la línea como línea, no como
                    # barras genéricas.
                    "subtipo": receta.get("subtipo"),
                    "rol": receta.get("rol"),
                    "posicion": pieza.get("posicion"),
                })
            paneles.append({
                "id": panel.get("id"),
                "nombre": panel.get("nombre"),
                "piezas": piezas,
                "salida_limite": (
                    (definicion.get("arranque") or {})
                    .get("interaccion") or {}).get("salida_limite"),
                "salida_limite_origen": (
                    (definicion.get("arranque") or {})
                    .get("interaccion") or {}).get(
                        "salida_limite_origen"),
            })
        if not paneles:
            # Sin panel guardado, el esqueleto nace solo de
            # lo enviado desde Salida (id y nombre, sin calcular
            # cifras) o del vacío. Nunca enseña piezas de salidas
            # no enviadas: solo llega lo que se manda desde Salida.
            try:
                enviados = self.repo.listar_informes(proyecto_id)
                piezas = [
                    {
                        "id": f"enviado-{indice + 1}",
                        "titulo": informe.nombre,
                        "tipo": "tabla",
                        "subtipo": None,
                        "rol": "enviado",
                        "posicion": {
                            "x": 0, "y": indice * 3,
                            "ancho": 12, "alto": 3,
                        },
                    }
                    for indice, informe in enumerate(enviados)
                ]
                if piezas:
                    paneles = [{
                        "id": "por-defecto",
                        "nombre": "Resumen",
                        "piezas": piezas,
                    }]
            except Exception:
                paneles = []
        salidas = [
            {"nombre": salida["nombre"],
             "num_filas": salida.get("num_filas") or 0}
            for salida in self.listar_salidas(proyecto_id)
        ]
        return {"paneles": paneles, "salidas": salidas,
                "limites": declaracion_limites()}

    def crear_panel_dashboard(
        self,
        proyecto_id: str,
        nombre: str | None = None,
        plantilla: str | None = None,
        definicion: dict | None = None,
    ) -> dict:
        """Crea un panel desde plantilla o con la composición dada."""
        self._proyecto_o_error(proyecto_id)
        existentes = self.repo.listar_paneles_dashboard(proyecto_id)
        if len(existentes) >= MAX_PANELES_PROYECTO:
            raise ValueError(
                f"Este proyecto ya tiene {MAX_PANELES_PROYECTO} paneles, "
                "el máximo por proyecto: borra uno antes de crear, "
                "duplicar o copiar otro. No se ha creado nada. "
                "El porqué está en «Qué promete ETLMaster», en "
                "Ajustes y ayuda."
            )
        if plantilla:
            definicion = definicion_desde_plantilla(plantilla)
            nombre = nombre or PLANTILLAS_PANEL[plantilla]["nombre"]
        definicion = validar_definicion(definicion or {})
        nombre = (nombre or "Panel nuevo").strip()
        if not nombre or len(nombre) > 120:
            raise ValueError("Pon un nombre al panel, de hasta 120 caracteres.")
        ahora = datetime.now(UTC)
        panel = {
            "id": uuid.uuid4().hex,
            "proyecto_id": proyecto_id,
            "nombre": nombre,
            "definicion": definicion,
            "orden": max((p["orden"] for p in existentes), default=0) + 1,
            "creado_en": ahora,
            "actualizado_en": ahora,
        }
        self.repo.guardar_panel_dashboard(panel)
        return self._rellenar_piezas_arranque(
            [self._panel_dashboard_dict(panel)], proyecto_id
        )[0]

    def _panel_o_error(self, proyecto_id: str, panel_id: str) -> dict:
        panel = self.repo.obtener_panel_dashboard(panel_id)
        if panel is None or panel["proyecto_id"] != proyecto_id:
            raise ValueError("Ese panel no existe en este proyecto.")
        return panel

    def guardar_panel_dashboard(
        self,
        proyecto_id: str,
        panel_id: str,
        nombre: str | None = None,
        definicion: dict | None = None,
        motivo: str = "Guardado",
        permitir_mover_bloqueadas: bool = False,
    ) -> dict:
        """Autosave: guarda composición y foto anterior en el historial."""
        self._proyecto_o_error(proyecto_id)
        panel = self._panel_o_error(proyecto_id, panel_id)
        nueva = validar_definicion(definicion if definicion is not None else panel["definicion"])
        # Bloqueada manda también en servidor: un guardado (PUT o
        # inspector) no la mueve ni la redimensiona; hay que
        # desbloquearla primero, en un guardado aparte o en el mismo.
        anteriores = {
            pieza["id"]: pieza
            for pieza in validar_definicion(panel["definicion"])["piezas"]
        }
        ids_nuevos = {pieza["id"] for pieza in nueva["piezas"]}
        for antes in anteriores.values():
            if (
                not permitir_mover_bloqueadas
                and antes["bloqueada"]
                and antes["id"] not in ids_nuevos
            ):
                raise ValueError(
                    f"La pieza «{antes['titulo']}» está bloqueada: el servidor "
                    "no la borra. Desbloquéala primero."
                )
        for pieza in nueva["piezas"]:
            antes = anteriores.get(pieza["id"])
            if (
                not permitir_mover_bloqueadas
                and antes is not None
                and antes["bloqueada"]
                and pieza["bloqueada"]
                and pieza["posicion"] != antes["posicion"]
            ):
                raise ValueError(
                    f"La pieza «{antes['titulo']}» está bloqueada: el servidor "
                    "no la mueve ni la redimensiona. Desbloquéala primero."
                )
        # Renombrar en la propia tarjeta manda: si el título de la
        # vista principal de una tarjeta del banco cambia al guardar
        # el panel, el informe vinculado lleva ese título y ejecutar
        # el banco ya no lo pisa con el nombre de la pieza.
        tarjetas = self._tarjetas_pieza(proyecto_id)
        por_informe = {t.id: t for t in tarjetas.values()}
        for pieza in nueva["piezas"]:
            antes = anteriores.get(pieza["id"])
            informe = por_informe.get(str(pieza.get("informe_id") or ""))
            if (
                antes is not None
                and informe is not None
                and antes["titulo"] == informe.nombre
                and pieza["titulo"] != informe.nombre
            ):
                informe.nombre = pieza["titulo"]
                informe.parametros = {
                    **(informe.parametros or {}),
                    "titulo_propio": True,
                }
                self.repo.guardar_informe(informe)
        if nombre is not None:
            nombre = nombre.strip()
            if not nombre or len(nombre) > 120:
                raise ValueError("Pon un nombre al panel, de hasta 120 caracteres.")
            panel["nombre"] = nombre
        anterior = validar_definicion(panel["definicion"])
        # Cambiar solo filtros/periodo/objetivo es memoria de la
        # persona, no una versión del panel: antes cada cambio
        # dejaba una versión «Recordar periodo, filtros y
        # objetivo» idéntica en piezas.
        def _sin_estado_filtros(definicion: dict) -> dict:
            copia = deepcopy(definicion)
            for filtro in copia.get("filtros") or []:
                if isinstance(filtro.get("datos"), dict):
                    filtro["datos"].pop("seleccion", None)
            if isinstance(copia.get("arranque"), dict):
                copia["arranque"].pop("interaccion", None)
                # Los valores por defecto que añade la validación al
                # guardar la interacción no son un cambio de panel.
                if copia["arranque"] == {
                    "salida_id": None,
                    "primera_visita_hecha": False,
                    "descartadas": [],
                }:
                    copia.pop("arranque")
            return copia
        solo_filtros = (
            nueva != anterior
            and (motivo or "").startswith("Recordar periodo")
            and _sin_estado_filtros(nueva) == _sin_estado_filtros(anterior)
        )
        if nueva != anterior and not solo_filtros:
            versiones = self.repo.listar_versiones_panel_dashboard(panel_id)
            # Nunca dos versiones seguidas idénticas con motivos
            # distintos: si la última ya guarda esta composición,
            # no se duplica en el historial.
            if not versiones or validar_definicion(
                versiones[0]["definicion"]
            ) != anterior:
                self.repo.guardar_version_panel_dashboard(
                    {
                        "id": uuid.uuid4().hex,
                        "panel_id": panel_id,
                        "definicion": anterior,
                        "motivo": (motivo or "Guardado")[:200],
                        "creada_en": datetime.now(UTC),
                    },
                    MAX_VERSIONES_PANEL,
                )
        panel["definicion"] = nueva
        panel["actualizado_en"] = datetime.now(UTC)
        self.repo.guardar_panel_dashboard(panel)
        # La respuesta lleva las cifras del arranque recalculadas:
        # adoptar la definición guardada (solo receta) dejaría la
        # pantalla con «undefined» hasta recargar.
        return self._rellenar_piezas_arranque(
            [self._panel_dashboard_dict(panel)], proyecto_id
        )[0]

    def duplicar_panel_dashboard(self, proyecto_id: str, panel_id: str) -> dict:
        """Copia el panel entero dentro del mismo proyecto."""
        panel = self._panel_o_error(proyecto_id, panel_id)
        return self.crear_panel_dashboard(
            proyecto_id,
            nombre=f"{panel['nombre']} (copia)"[:120],
            definicion=validar_definicion(panel["definicion"]),
        )

    def duplicar_pieza_dashboard(
        self, proyecto_id: str, panel_id: str, pieza_id: str
    ) -> dict:
        """Duplica una pieza del panel, debajo de la original."""
        panel = self._panel_o_error(proyecto_id, panel_id)
        return self.guardar_panel_dashboard(
            proyecto_id,
            panel_id,
            definicion=duplicar_pieza(validar_definicion(panel["definicion"]), pieza_id),
            motivo="Duplicar pieza",
        )

    def copiar_panel_a_proyecto(
        self, proyecto_id: str, panel_id: str, proyecto_destino_id: str
    ) -> dict:
        """Copia la composición a otro proyecto, sin cifras ajenas."""
        panel = self._panel_o_error(proyecto_id, panel_id)
        if proyecto_destino_id == proyecto_id:
            raise ValueError(
                "Elige otro proyecto: copiar al mismo degradaría sus piezas."
            )
        self._proyecto_o_error(proyecto_destino_id)
        return self.crear_panel_dashboard(
            proyecto_destino_id,
            # Nombre genérico: el del origen puede llevar cifras o
            # clientes dentro y no viaja a otro proyecto.
            nombre="Panel copiado",
            definicion=definicion_para_otro_proyecto(validar_definicion(panel["definicion"])),
        )

    def borrar_panel_dashboard(self, proyecto_id: str, panel_id: str) -> None:
        """Borra un panel; el último no se borra, se vacía editando."""
        self._panel_o_error(proyecto_id, panel_id)
        if len(self.repo.listar_paneles_dashboard(proyecto_id)) <= 1:
            raise ValueError(
                "Es el único panel del proyecto: crea otro antes de borrar este, "
                "o déjalo en blanco desde «Editar panel»."
            )
        self.repo.borrar_panel_dashboard(panel_id)

    def versiones_panel_dashboard(self, proyecto_id: str, panel_id: str) -> list[dict]:
        """Historial de versiones del panel, reciente primero."""
        self._panel_o_error(proyecto_id, panel_id)
        return [
            {
                "id": version["id"],
                "motivo": version["motivo"],
                "creada_en": version["creada_en"].isoformat(),
                "num_piezas": len(version["definicion"].get("piezas") or []),
            }
            for version in self.repo.listar_versiones_panel_dashboard(panel_id)
        ]

    def restaurar_version_panel_dashboard(
        self, proyecto_id: str, panel_id: str, version_id: str
    ) -> dict:
        """Vuelve a una versión anterior, guardando la actual antes."""
        self._panel_o_error(proyecto_id, panel_id)
        version = next(
            (
                v
                for v in self.repo.listar_versiones_panel_dashboard(panel_id)
                if v["id"] == version_id
            ),
            None,
        )
        if version is None:
            raise ValueError("Esa versión del panel no existe.")
        return self.guardar_panel_dashboard(
            proyecto_id,
            panel_id,
            definicion=version["definicion"],
            motivo="Antes de restaurar una versión",
            # Volver a una versión es la decisión explícita de la
            # persona: restaura también dónde estaba la bloqueada.
            permitir_mover_bloqueadas=True,
        )

    @staticmethod
    def _salida_principal_panel(definicion: dict) -> str | None:
        """Salida de la que habla el panel, o None si es manual/banco."""
        memoria = definicion.get("arranque") or {}
        if memoria.get("salida_id") and definicion.get("piezas"):
            return memoria["salida_id"]
        for pieza in definicion.get("piezas") or []:
            receta = (pieza.get("opciones") or {}).get("arranque") or {}
            if receta.get("salida_id"):
                return receta["salida_id"]
        for filtro in definicion.get("filtros") or []:
            receta = (filtro.get("opciones") or {}).get("arranque") or {}
            if receta.get("salida_id"):
                return receta["salida_id"]
        return None

    @staticmethod
    def _perfil_contexto_salida(arranque: dict, salida_id: str | None):
        """(perfil, contexto) de una salida en el arranque compuesto."""
        if not salida_id:
            return None, None
        propio = (arranque.get("por_salida") or {}).get(salida_id)
        if propio:
            return propio.get("perfil"), propio.get("contexto")
        perfil = arranque.get("perfil") or {}
        if perfil.get("salida_id") == salida_id:
            return perfil, arranque.get("contexto")
        return None, None

    def _periodo_etiqueta_seleccion(
        self, seleccion: Any, perfil: dict | None
    ) -> str:
        """Periodo que mira la selección, nombrado en llano."""
        rango = (perfil or {}).get("rango_tiempo") or {}
        granularidad = rango.get("granularidad_comparacion")
        periodos = (perfil or {}).get("periodos") or []
        if seleccion in (None, ""):
            return "sin filtro de periodo"
        if seleccion == "todo":
            if rango.get("desde") and rango.get("hasta"):
                desde = str(rango["desde"])[:10]
                hasta = str(rango["hasta"])[:10]
                return (
                    "todo el periodo ("
                    f"{desde[8:]}/{desde[5:7]}/{desde[:4]} a "
                    f"{hasta[8:]}/{hasta[5:7]}/{hasta[:4]})"
                )
            return "todo el periodo"
        if seleccion == "ultimo":
            if periodos and granularidad:
                return etiqueta_periodo_llana(
                    str(periodos[-1]["valor"]), granularidad)
            return "último periodo"
        if granularidad:
            return etiqueta_periodo_llana(str(seleccion), granularidad)
        return str(seleccion)

    @staticmethod
    def _filtros_declarados_foto(definicion: dict, interaccion: dict,
                                periodo_etiqueta: str) -> list[str]:
        """Recorte puesto al guardar la foto, declarado en llano."""
        declarados = [f"Periodo: {periodo_etiqueta}"]
        for filtro in definicion.get("filtros") or []:
            receta = (filtro.get("opciones") or {}).get("arranque") or {}
            seleccion = (filtro.get("datos") or {}).get("seleccion")
            if receta.get("rol") == "filtro_categoria" and seleccion:
                declarados.append(
                    f"{filtro.get('titulo') or receta.get('columna')}: "
                    + ", ".join(str(valor) for valor in seleccion))
            elif receta.get("rol") == "filtro_rango" and isinstance(
                    seleccion, dict) and (
                    seleccion.get("desde") is not None
                    or seleccion.get("hasta") is not None):
                declarados.append(
                    f"{filtro.get('titulo') or receta.get('columna')}: "
                    f"de {seleccion.get('desde')} a {seleccion.get('hasta')}")
        cruce = interaccion.get("cruce")
        if cruce:
            valores = cruce.get("valores") or [cruce.get("valor")]
            declarados.append(
                f"Cruce puesto: {cruce.get('columna')} = "
                + ", ".join(str(valor) for valor in valores)
                + (" (el resto)" if cruce.get("excluir") else ""))
        comparacion = interaccion.get("comparacion")
        if comparacion:
            declarados.append(
                f"Comparación puesta: modo {comparacion.get('modo')}")
        if len(declarados) == 1:
            declarados.append("Sin filtro de categoría, rango ni cruce puestos")
        return declarados

    @staticmethod
    def _cifra_pieza_foto(pieza: dict) -> dict | None:
        """Cifra única de una pieza para comparar, o None si no la hay."""
        datos = pieza.get("datos") or {}
        valor = datos.get("valor")
        if isinstance(valor, int | float) and not isinstance(valor, bool):
            return {
                "valor": float(valor),
                "valor_formateado": datos.get("valor_formateado"),
                "etiqueta": datos.get("etiqueta"),
                "formato": datos.get("formato"),
                "moneda": datos.get("moneda"),
                "decimales": datos.get("decimales") or 0,
                "comparacion": _jsonable_foto(datos.get("comparacion")),
            }
        totales = (datos.get("extras") or {}).get("totales_filtrado") or {}
        if isinstance(totales.get("filas"), int | float):
            return {
                "valor": float(totales["filas"]),
                "valor_formateado": _numero_llano_foto(totales["filas"]),
                "etiqueta": "filas del detalle",
                "formato": "numero",
                "moneda": None,
                "decimales": 0,
                "comparacion": None,
            }
        return None

    def _componer_foto_panel(
        self,
        proyecto_id: str,
        panel: dict,
        disparador: str,
        arranque: dict | None = None,
        periodo_cierre: dict | None = None,
    ) -> dict:
        """Compone la foto (definición + agregados + procedencia).

        Los agregados son los mismos que se pintan: se recalculan con
        ``_rellenar_piezas_arranque`` respetando filtros/cruce/
        comparación puestos. En la automática la selección de periodo
        se fija al periodo cerrado que la foto nombra, y queda
        declarado en la procedencia. Sin secretos de ``detalle`` ni
        ids técnicos: la procedencia sale del contexto ya
        filtrado por lista blanca.
        """
        if arranque is None:
            arranque = self._arranque_dashboard(proyecto_id)
        definicion = validar_definicion(deepcopy(panel["definicion"]))
        if disparador == "cierre" and periodo_cierre:
            for filtro in definicion.get("filtros") or []:
                receta = (filtro.get("opciones") or {}).get("arranque") or {}
                if receta.get("rol") == "filtro_periodo":
                    filtro.setdefault("datos", {})["seleccion"] = (
                        periodo_cierre["clave"])
        salida_principal = self._salida_principal_panel(definicion)
        perfil_principal, _contexto_principal = self._perfil_contexto_salida(
            arranque, salida_principal)
        interaccion = interaccion_de_definicion(definicion)
        if disparador == "cierre" and periodo_cierre:
            periodo_etiqueta = periodo_cierre["etiqueta"]
        else:
            periodo_etiqueta = self._periodo_etiqueta_seleccion(
                interaccion["seleccion_periodo"], perfil_principal)
        panel_foto = {"definicion": deepcopy(definicion)}
        perfiles = {}
        for salida_id, propio in (arranque.get("por_salida") or {}).items():
            if propio.get("perfil"):
                perfiles[salida_id] = propio["perfil"]
        if (arranque.get("perfil") or {}).get("salida_id"):
            perfiles[arranque["perfil"]["salida_id"]] = arranque["perfil"]
        self._rellenar_piezas_arranque(
            [panel_foto], proyecto_id,
            finales=arranque.get("_finales"), perfiles=perfiles)
        agregados = []
        for pieza in panel_foto["definicion"].get("piezas") or []:
            receta = (pieza.get("opciones") or {}).get("arranque") or {}
            datos, acotado = _acotar_agregado_foto(
                _jsonable_foto(pieza.get("datos") or {}))
            es_detalle = receta.get("rol") == "detalle" or (
                pieza.get("tipo") == "tabla" and acotado)
            declaracion = None
            if es_detalle:
                declaracion = (
                    "Pieza de detalle: la foto guarda su resumen/"
                    "agregado; las filas fila a fila no se conservan.")
            elif acotado:
                declaracion = (
                    "Serie/desglose acotado en la foto a "
                    f"{_MAX_ELEMENTOS_AGREGADO_FOTO} elementos; el "
                    "resto no se conserva.")
            elif not receta.get("rol"):
                declaracion = (
                    "Pieza manual o de banco: se guarda el agregado "
                    "que enseñaba, tal como lo calculó su productor.")
            agregados.append({
                "id": pieza["id"],
                "titulo": pieza.get("titulo"),
                "tipo": pieza.get("tipo"),
                "rol": receta.get("rol"),
                "receta": {
                    "rol": receta.get("rol"),
                    "medida": receta.get("medida"),
                    "columna": receta.get("columna"),
                    "agregacion": receta.get("agregacion"),
                },
                "datos": datos,
                "cifra": self._cifra_pieza_foto(pieza),
                "resumen": (pieza.get("datos") or {}).get("resumen")
                or (pieza.get("datos") or {}).get("mensaje")
                or (pieza.get("datos") or {}).get("texto"),
                "sin_filas": bool(es_detalle),
                "declaracion": declaracion,
            })
        # Definición guardada: receta y estado de la persona; la cifra
        # de las piezas de arranque vive en agregados, no pintada en
        # la definición. Las manuales conservan lo suyo.
        definicion_guardada = deepcopy(panel_foto["definicion"])
        for pieza in definicion_guardada.get("piezas") or []:
            receta = (pieza.get("opciones") or {}).get("arranque") or {}
            if receta.get("rol"):
                pieza["datos"] = {}
        tomada_en = self._ahora()
        salidas_procedencia = []
        salida_ids = []
        for pieza in definicion.get("piezas") or []:
            receta = (pieza.get("opciones") or {}).get("arranque") or {}
            if receta.get("salida_id") and receta["salida_id"] not in salida_ids:
                salida_ids.append(receta["salida_id"])
        if salida_principal and salida_principal not in salida_ids:
            salida_ids.insert(0, salida_principal)
        for salida_id in salida_ids:
            _perfil, contexto = self._perfil_contexto_salida(arranque, salida_id)
            if not contexto:
                continue
            reloj = contexto.get("reloj") or {}
            salidas_procedencia.append({
                "salida": contexto.get("que_se_mira"),
                "periodo": contexto.get("periodo"),
                "frescura": contexto.get("frescura"),
                "ejecutado_en": contexto.get("ejecutado_en"),
                "llegada_en": contexto.get("llegada_en"),
                "procedencia": contexto.get("procedencia"),
                "fuentes": [
                    {
                        "nombre": fuente.get("nombre"),
                        "origen": fuente.get("origen"),
                        "de_donde": fuente.get("de_donde"),
                        "llegada_en": fuente.get("llegada_en"),
                        "traido_por": fuente.get("traido_por"),
                        "num_filas": fuente.get("num_filas"),
                        "sin_cargar": bool(fuente.get("sin_cargar")),
                    }
                    for fuente in (reloj.get("fuentes")
                                   or contexto.get("fuentes") or [])
                ],
            })
        procedencia = {
            "panel_nombre": panel["nombre"],
            "disparador": disparador,
            "periodo_etiqueta": periodo_etiqueta,
            "clave_periodo": (periodo_cierre or {}).get("clave")
            if disparador == "cierre" else None,
            "granularidad": (periodo_cierre or {}).get("granularidad")
            if disparador == "cierre" else None,
            "tomada_en": tomada_en.isoformat(),
            "zona": "Europe/Madrid",
            "filtros_declarados": self._filtros_declarados_foto(
                definicion, interaccion, periodo_etiqueta),
            "interaccion": _jsonable_foto({
                "seleccion_periodo": interaccion["seleccion_periodo"],
                "filtros_extra": interaccion["filtros_extra"],
                "cruce": interaccion["cruce"],
                "comparacion": interaccion["comparacion"],
            }),
            "salidas": salidas_procedencia,
            "limites": declaracion_limites(),
            "nota": (
                "Foto automática del cierre: se comprobó al abrir el "
                "Dashboard, al ejecutar, al actualizar o en la pasada "
                "programada buena, y se tomó el "
                + self._momento_madrid_texto(tomada_en)
                + f" para el periodo {periodo_etiqueta}. Si la "
                "aplicación estaba cerrada en el cierre, la foto "
                "refleja los datos tal como estaban al tomarse y su "
                "procedencia lo deja ver; nunca se fecha atrás."
                if disparador == "cierre" else
                "Foto manual guardada por ti el "
                + self._momento_madrid_texto(tomada_en) + "."),
        }
        if not salidas_procedencia:
            procedencia["nota"] += (
                " Panel sin salida de arranque: las piezas manuales o "
                "de banco guardan el agregado que enseñaban.")
        foto = {
            "id": uuid.uuid4().hex,
            "panel_id": panel["id"],
            "proyecto_id": proyecto_id,
            "disparador": disparador,
            "clave_periodo": procedencia["clave_periodo"],
            "granularidad": procedencia["granularidad"],
            "periodo_etiqueta": periodo_etiqueta,
            "tomada_en": tomada_en,
            "definicion": _jsonable_foto(definicion_guardada),
            "agregados": agregados,
            "procedencia": procedencia,
            "version_esquema": 1,
        }
        foto["tamano_bytes"] = len(json.dumps(
            {"definicion": foto["definicion"], "agregados": agregados,
             "procedencia": procedencia},
            ensure_ascii=False).encode("utf-8"))
        return foto

    @staticmethod
    def _anuncio_retirada_fotos(panel_nombre: str, retiradas: int) -> str:
        """Retirada concreta de fotos caducadas, en llano."""
        cuantas = (
            f"{retiradas} fotos históricas" if retiradas != 1
            else "1 foto histórica")
        ya_no = "ya no están" if retiradas != 1 else "ya no está"
        verbo = "Se han retirado" if retiradas != 1 else "Se ha retirado"
        return (
            f"{verbo} {cuantas} del panel «{panel_nombre}» "
            f"por cumplir más de {RETENCION_MESES_FOTO_PANEL} meses "
            f"desde su fecha de toma: {ya_no} para comparar, por la "
            f"retención del histórico (se conservan "
            f"{RETENCION_MESES_FOTO_PANEL} meses). El porqué está en "
            "«Qué promete ETLMaster», en Ajustes y ayuda.")

    def _purgar_fotos_caducadas(
        self, panel_id: str, proyecto_id: str | None = None,
        panel_nombre: str | None = None,
    ) -> int:
        """Purga las fotos de más de 13 meses del panel.

        Purgar nunca es en silencio. Si se
        retira alguna, queda línea de actividad del proyecto con el
        anuncio concreto, para decirlo al abrir y repetirlo en el
        histórico aunque la purga hubiera ocurrido antes de listar.
        """
        limite = _limite_retencion_foto(self._ahora())
        retiradas = self.repo.purgar_fotos_panel_dashboard(
            panel_id, limite)
        if retiradas and proyecto_id and panel_nombre:
            self._actividad_segura(
                proyecto_id,
                "Foto histórica retirada: "
                + self._anuncio_retirada_fotos(panel_nombre, retiradas),
                self._ahora())
        return retiradas

    def _guardar_foto_compuesta(
        self, foto: dict, panel_nombre: str | None = None) -> bool:
        """Guarda la foto componiendo cuota/tamaño declarados.

        Raises:
            ValueError: en llano si se alcanza el límite de fotos por
                panel o el tamaño máximo de una foto.
        """
        if foto["tamano_bytes"] > MAX_BYTES_FOTO_PANEL:
            raise ValueError(
                "Esta foto supera el límite por foto (guardaría "
                "demasiado de una vez) y no se "
                "ha guardado. Quita piezas del panel o acota sus "
                "series y vuelve a intentarlo; las fotos ya "
                "guardadas no se tocan. El porqué está en «Qué "
                "promete ETLMaster», en Ajustes y ayuda.")
        self._purgar_fotos_caducadas(
            foto["panel_id"], foto.get("proyecto_id"), panel_nombre)
        existentes = self.repo.listar_fotos_panel_dashboard(foto["panel_id"])
        if foto["disparador"] == "cierre" and any(
                otra["disparador"] == "cierre"
                and otra["clave_periodo"] == foto["clave_periodo"]
                and otra["granularidad"] == foto["granularidad"]
                for otra in existentes):
            return False
        if len(existentes) >= MAX_FOTOS_PANEL:
            raise ValueError(
                f"Este panel ya tiene {MAX_FOTOS_PANEL} fotos históricas "
                "guardadas, que es el límite por panel: no se ha "
                "guardado otra. Las fotos se purgan solas al pasar de "
                f"{RETENCION_MESES_FOTO_PANEL} meses; hasta entonces el "
                "histórico sigue disponible para comparar.")
        return self.repo.guardar_foto_panel_dashboard(foto)

    def guardar_foto_panel(self, proyecto_id: str, panel_id: str) -> dict:
        """«Guardar foto de hoy»: foto manual del panel que se mira."""
        self._proyecto_o_error(proyecto_id)
        panel = self._panel_o_error(proyecto_id, panel_id)
        if not validar_definicion(panel["definicion"]).get("piezas"):
            raise ValueError(
                "Este panel no tiene piezas: añade alguna antes de "
                "guardar su foto de hoy. No se ha guardado nada.")
        foto = self._componer_foto_panel(proyecto_id, panel, "manual")
        if not self._guardar_foto_compuesta(foto, panel["nombre"]):
            raise ValueError(
                "No se ha podido guardar la foto de hoy; vuelve a "
                "intentarlo. Las fotos ya guardadas no se tocan.")
        resumen = self._resumen_foto_panel(foto)
        resumen["anuncio"] = (
            f"Foto de hoy guardada del panel «{panel['nombre']}» el "
            + self._momento_madrid_texto(foto["tomada_en"])
            + f" ({foto['periodo_etiqueta']}). Queda en el histórico "
            "del panel y no cambiará aunque el origen se corrija.")
        return resumen

    def _resumen_foto_panel(self, foto: dict) -> dict:
        """Foto en llano para listar/comparar, sin ids técnicos ajenos."""
        procedencia = foto.get("procedencia") or {}
        tomada = (
            foto["tomada_en"]
            if isinstance(foto["tomada_en"], datetime)
            else datetime.fromisoformat(str(foto["tomada_en"])))
        if tomada.tzinfo is None:
            tomada = tomada.replace(tzinfo=UTC)
        # «De hoy» solo si es verdad: la
        # etiqueta manual se juzga por fecha de negocio
        # Europe/Madrid, como la retención; una foto manual
        # antigua se nombra «manual» y manda su fecha de toma,
        # que la pantalla añade a continuación.
        es_de_hoy = (
            tomada.astimezone(ZoneInfo("Europe/Madrid")).date()
            == self._fecha_negocio())
        return {
            "id": foto["id"],
            "disparador": foto["disparador"],
            "disparador_texto": (
                "automática al cerrar el periodo"
                if foto["disparador"] == "cierre"
                else "manual, de hoy" if es_de_hoy else "manual"),
            "clave_periodo": foto.get("clave_periodo"),
            "granularidad": foto.get("granularidad"),
            "periodo_etiqueta": foto["periodo_etiqueta"],
            "tomada_en": foto["tomada_en"].isoformat()
            if isinstance(foto["tomada_en"], datetime) else foto["tomada_en"],
            "tomada_texto": self._momento_madrid_texto(tomada),
            "tamano_bytes": int(foto.get("tamano_bytes") or 0),
            "num_piezas": len(foto.get("agregados") or []),
            "filtros_declarados": procedencia.get("filtros_declarados") or [],
            "procedencia": {
                "salidas": procedencia.get("salidas") or [],
                "nota": procedencia.get("nota") or "",
                "zona": procedencia.get("zona") or "Europe/Madrid",
                "limites": procedencia.get("limites")
                or declaracion_limites(),
            },
            "piezas": [
                {
                    "id": agregado.get("id"),
                    "titulo": agregado.get("titulo"),
                    "cifra": agregado.get("cifra"),
                    "resumen": agregado.get("resumen"),
                    "sin_filas": bool(agregado.get("sin_filas")),
                    "declaracion": agregado.get("declaracion"),
                }
                for agregado in foto.get("agregados") or []
            ],
        }

    def _estado_foto_automatica(
        self, panel: dict, arranque: dict, fotos: list[dict]
    ) -> dict:
        """Qué pasa con la foto automática de este panel, en llano."""
        definicion = validar_definicion(panel["definicion"])
        salida_id = self._salida_principal_panel(definicion)
        if not salida_id:
            return {"puede": False, "texto": (
                "Este panel no sale de una salida con periodo de "
                "comparación (piezas manuales o de banco), así que no "
                "hay foto automática al cerrar el periodo. La foto "
                "manual de hoy sigue disponible si hay piezas.")}
        perfil, _contexto = self._perfil_contexto_salida(arranque, salida_id)
        if perfil is None:
            return {"puede": False, "texto": (
                "La salida de este panel ya no está en el proyecto, "
                "así que no hay foto automática al cerrar el periodo. "
                "La foto manual de hoy sigue disponible si hay piezas.")}
        ahora_madrid = self._ahora().astimezone(ZoneInfo("Europe/Madrid"))
        periodo = periodo_cerrado_para_foto(perfil, ahora_madrid)
        if periodo.get("motivo"):
            return {"puede": False, "texto": periodo["motivo"]}
        guardada = next((
            foto for foto in fotos
            if foto["disparador"] == "cierre"
            and foto["clave_periodo"] == periodo["clave"]
            and foto["granularidad"] == periodo["granularidad"]), None)
        if guardada is not None:
            return {
                "puede": True,
                "periodo_etiqueta": periodo["etiqueta"],
                "texto": (
                    f"Foto automática de {periodo['etiqueta']} guardada "
                    "el " + self._momento_madrid_texto(guardada["tomada_en"])
                    + " (fecha real de toma; el periodo que cubre es "
                    f"{periodo['etiqueta']}). La siguiente se guardará "
                    "cuando cierre el próximo periodo y se abra el "
                    "Dashboard, se ejecute o se actualice."),
            }
        return {
            "puede": True,
            "periodo_etiqueta": periodo["etiqueta"],
            "texto": (
                f"El periodo {periodo['etiqueta']} ya cerró y aún no "
                "tiene foto automática: se guardará al abrir el "
                "Dashboard, al ejecutar o al actualizar, con su fecha "
                "real de toma declarada. Sin la aplicación en marcha "
                "en el cierre no se puede tomar en ese instante, y "
                "nunca se fecha atrás."),
        }

    def comprobar_fotos_cierre(
        self,
        proyecto_id: str,
        paneles: list[dict] | None = None,
        arranque: dict | None = None,
    ) -> list[dict]:
        """Comprobación perezosa de la foto de cierre.

        Se llama al abrir el Dashboard, tras ejecutar, tras
        «Actualizar ahora» y en la pasada programada buena.
        No ejecuta ni recarga nada por sí misma:
        lee el resultado guardado, como el resto del Dashboard. Una
        por panel y periodo cerrado (idempotente). Devuelve las
        fotos creadas en esta comprobación, resumidas.
        """
        if paneles is None:
            paneles = [
                self._panel_dashboard_dict(panel)
                for panel in self.repo.listar_paneles_dashboard(proyecto_id)
            ]
        guardados = [p for p in paneles if p.get("guardado", True)
                     and p.get("id") != "por-defecto"]
        if not guardados:
            return []
        if arranque is None:
            arranque = self._arranque_dashboard(proyecto_id)
        ahora_madrid = self._ahora().astimezone(ZoneInfo("Europe/Madrid"))
        creadas = []
        for panel in guardados:
            try:
                retiradas = self._purgar_fotos_caducadas(
                    panel["id"], proyecto_id, panel["nombre"])
                if retiradas:
                    # La retirada viaja con su anuncio: al
                    # abrir se pinta en mensaje-informes y lector, al
                    # ejecutar/actualizar entra en su resumen.
                    creadas.append({
                        "panel_nombre": panel["nombre"],
                        "retiradas": retiradas,
                        "tipo": "retirada",
                        "anuncio": self._anuncio_retirada_fotos(
                            panel["nombre"], retiradas),
                    })
                definicion = validar_definicion(panel["definicion"])
                if not definicion.get("piezas"):
                    continue
                salida_id = self._salida_principal_panel(definicion)
                perfil, _contexto = self._perfil_contexto_salida(
                    arranque, salida_id)
                if perfil is None:
                    continue
                periodo = periodo_cerrado_para_foto(perfil, ahora_madrid)
                if periodo.get("motivo"):
                    continue
                existentes = self.repo.listar_fotos_panel_dashboard(panel["id"])
                if any(foto["disparador"] == "cierre"
                       and foto["clave_periodo"] == periodo["clave"]
                       and foto["granularidad"] == periodo["granularidad"]
                       for foto in existentes):
                    continue
                foto = self._componer_foto_panel(
                    proyecto_id,
                    {"id": panel["id"], "nombre": panel["nombre"],
                     "definicion": definicion},
                    "cierre", arranque=arranque, periodo_cierre=periodo)
                if self._guardar_foto_compuesta(foto, panel["nombre"]):
                    resumen = self._resumen_foto_panel(foto)
                    resumen["panel_nombre"] = panel["nombre"]
                    resumen["anuncio"] = (
                        f"Foto automática de {periodo['etiqueta']} "
                        f"guardada del panel «{panel['nombre']}» el "
                        + self._momento_madrid_texto(foto["tomada_en"])
                        + " (fecha real de toma). Queda en el histórico "
                        "del panel.")
                    creadas.append(resumen)
            except ValueError:
                # Cuota/tamaño alcanzados: la foto no se guarda y el
                # histórico lo declara al listar; abrir el Dashboard
                # no se rompe por ello.
                continue
        return creadas

    def listar_fotos_panel(self, proyecto_id: str, panel_id: str) -> dict:
        """Histórico del panel: fotos, retención y estado automático."""
        self._proyecto_o_error(proyecto_id)
        panel = self._panel_o_error(proyecto_id, panel_id)
        self._purgar_fotos_caducadas(
            panel_id, proyecto_id, panel["nombre"])
        # Última retirada concreta de este panel (
        # ): se dice en el histórico aunque la purga ocurriera
        # antes, al abrir el Dashboard, y no solo la regla general.
        ultima_retirada = next((
            linea for linea in self.repo.listar_actividad(
                proyecto_id, limite=100)
            if linea["texto"].startswith("Foto histórica retirada: ")
            and f"panel «{panel['nombre']}»" in linea["texto"]), None)
        fotos = self.repo.listar_fotos_panel_dashboard(panel_id)
        arranque = self._arranque_dashboard(proyecto_id)
        mas_antigua_hasta = None
        if fotos:
            # Desde la toma más antigua real, no desde la posición
            # en la lista: si el orden de inserción no coincide con
            # el de toma, «se conserva hasta» mentiría.
            mas_antigua_hasta = _sumar_meses(
                min(foto["tomada_en"] for foto in fotos),
                RETENCION_MESES_FOTO_PANEL)
        definicion = validar_definicion(panel["definicion"])
        return {
            "panel": {
                "id": panel["id"],
                "nombre": panel["nombre"],
                "num_piezas": len(definicion.get("piezas") or []),
            },
            "fotos": [self._resumen_foto_panel(foto) for foto in fotos],
            "retencion": {
                "meses": RETENCION_MESES_FOTO_PANEL,
                "texto": (
                    f"Se conservan las fotos de los últimos "
                    f"{RETENCION_MESES_FOTO_PANEL} meses desde su fecha "
                    "de toma (automáticas y manuales por igual); la "
                    "que cumple más de "
                    f"{RETENCION_MESES_FOTO_PANEL} meses se retira al "
                    "guardar o listar fotos."
                    + (f" Última retirada, el "
                       + self._momento_madrid_texto(
                           ultima_retirada["fecha"]) + ": "
                       + ultima_retirada["texto"].removeprefix(
                           "Foto histórica retirada: ")
                       if ultima_retirada else "")
                    + (
                        " La más antigua se conserva hasta el "
                        + self._momento_madrid_texto(mas_antigua_hasta)
                        + "." if mas_antigua_hasta else
                        " Todavía no hay ninguna foto guardada: el "
                        "histórico nace vacío.")),
                "mas_antigua_hasta": (
                    mas_antigua_hasta.isoformat() if mas_antigua_hasta else None),
            },
            "automatica": self._estado_foto_automatica(panel, arranque, fotos),
            "limite_automatica": (
                "La foto automática se comprueba al abrir el Dashboard, "
                "al ejecutar, al «Actualizar ahora» y en la pasada "
                "programada buena, en esa misma pasada: si la aplicación "
                "estaba cerrada en el cierre, se toma entonces con los "
                "datos tal como estén y declara su fecha real de toma "
                "y el periodo que cubre. Nunca se fecha atrás."),
            "limites": {
                "max_fotos": MAX_FOTOS_PANEL,
                "max_bytes_foto": MAX_BYTES_FOTO_PANEL,
                "cuantas": len(fotos),
                "texto": (
                    f"Hasta {MAX_FOTOS_PANEL} fotos por panel, "
                    f"conservadas {RETENCION_MESES_FOTO_PANEL} meses; "
                    "si se alcanza, se declara y no se guarda otra "
                    "hasta que la retención retire las caducadas. "
                    "El porqué está en «Qué promete ETLMaster», en "
                    "Ajustes y ayuda."),
            },
        }

    @staticmethod
    def _recorte_foto(interaccion: dict) -> str:
        """Firma del recorte (sin periodo): filtros, cruce, comparación."""
        return json.dumps({
            "filtros_extra": interaccion.get("filtros_extra") or [],
            "comparacion": interaccion.get("comparacion"),
        }, ensure_ascii=False, sort_keys=True, default=str)

    def comparar_foto_panel(
        self, proyecto_id: str, panel_id: str, foto_id: str
    ) -> dict:
        """Lo vivo de hoy contra una foto, pieza a pieza, a mano.

        Empareja por id de pieza; sin pareja o con receta distinta se
        declara, sin cifra inventada. Si el recorte de filtros/cruce
        de la foto no es el de hoy, no se resta como si lo fuera. La
        foto nunca sustituye a la cifra viva ni a la comparación con
        el periodo anterior vivo: son dos verdades fechadas.
        """
        self._proyecto_o_error(proyecto_id)
        panel = self._panel_o_error(proyecto_id, panel_id)
        foto = self.repo.obtener_foto_panel_dashboard(foto_id)
        if foto is not None and (foto["panel_id"] != panel_id
                                 or foto["proyecto_id"] != proyecto_id):
            raise ValueError("Esa foto histórica no existe en este panel.")
        if foto is None:
            raise ValueError(
                "Esa foto histórica ya no está en este panel: si "
                f"cumplió más de {RETENCION_MESES_FOTO_PANEL} meses "
                "se retiró por la retención del histórico (se "
                f"conservan {RETENCION_MESES_FOTO_PANEL} meses "
                "desde su fecha de toma), y por eso no se puede "
                "comparar contra ella. El porqué está en «Qué "
                "promete ETLMaster», en Ajustes y ayuda.")
        if foto["tomada_en"] < _limite_retencion_foto(self._ahora()):
            self._purgar_fotos_caducadas(
                panel_id, proyecto_id, panel["nombre"])
            raise ValueError(
                "Esa foto histórica ya no está: cumplió más de "
                f"{RETENCION_MESES_FOTO_PANEL} meses desde su fecha "
                "de toma y se ha retirado por la retención del "
                "histórico, así que no se puede comparar contra "
                "ella. El porqué está en «Qué promete ETLMaster», "
                "en Ajustes y ayuda.")
        arranque = self._arranque_dashboard(proyecto_id)
        definicion_viva = validar_definicion(deepcopy(panel["definicion"]))
        panel_vivo = {"definicion": deepcopy(definicion_viva)}
        perfiles = {}
        for salida_id, propio in (arranque.get("por_salida") or {}).items():
            if propio.get("perfil"):
                perfiles[salida_id] = propio["perfil"]
        if (arranque.get("perfil") or {}).get("salida_id"):
            perfiles[arranque["perfil"]["salida_id"]] = arranque["perfil"]
        self._rellenar_piezas_arranque(
            [panel_vivo], proyecto_id,
            finales=arranque.get("_finales"), perfiles=perfiles)
        salida_principal = self._salida_principal_panel(definicion_viva)
        perfil_principal, _ctx = self._perfil_contexto_salida(
            arranque, salida_principal)
        interaccion_viva = interaccion_de_definicion(definicion_viva)
        periodo_vivo = self._periodo_etiqueta_seleccion(
            interaccion_viva["seleccion_periodo"], perfil_principal)
        interaccion_foto = (foto.get("procedencia") or {}).get(
            "interaccion") or {}
        recorte_distinto = self._recorte_foto(
            interaccion_foto) != self._recorte_foto(interaccion_viva)
        agregados_foto = {a["id"]: a for a in foto.get("agregados") or []}
        filas = []
        vistos = set()
        for pieza in panel_vivo["definicion"].get("piezas") or []:
            vistos.add(pieza["id"])
            receta = (pieza.get("opciones") or {}).get("arranque") or {}
            cifra_hoy = self._cifra_pieza_foto(pieza)
            agregado = agregados_foto.get(pieza["id"])
            base = {
                "pieza_id": pieza["id"],
                "titulo": pieza.get("titulo"),
                "hoy": {
                    "cifra": cifra_hoy,
                    "resumen": (pieza.get("datos") or {}).get("resumen")
                    or (pieza.get("datos") or {}).get("mensaje")
                    or (pieza.get("datos") or {}).get("texto"),
                    "periodo": periodo_vivo,
                },
                "foto": None,
                "diferencia": None,
                "declaracion": None,
            }
            if agregado is None:
                base["estado"] = "sin_pareja_en_foto"
                base["declaracion"] = (
                    "Pieza añadida después de la foto: no tiene pareja "
                    "en la foto y no se inventa su cifra de entonces.")
                filas.append(base)
                continue
            base["foto"] = {
                "cifra": agregado.get("cifra"),
                "resumen": agregado.get("resumen"),
                "periodo": foto["periodo_etiqueta"],
                "tomada_texto": self._momento_madrid_texto(foto["tomada_en"]),
            }
            receta_foto = agregado.get("receta") or {}
            receta_viva = {
                "rol": receta.get("rol"),
                "medida": receta.get("medida"),
                "columna": receta.get("columna"),
                "agregacion": receta.get("agregacion"),
            }
            if receta_foto != receta_viva:
                base["estado"] = "receta_distinta"
                base["declaracion"] = (
                    "La receta de esta pieza cambió desde la foto: se "
                    "enseñan las dos cifras fechadas, pero no se restan "
                    "como si fueran la misma cifra.")
                filas.append(base)
                continue
            base["estado"] = "pareja"
            cifra_foto = agregado.get("cifra")
            if recorte_distinto:
                base["declaracion"] = (
                    "Las cifras no son del mismo recorte (filtros o "
                    "cruce distintos entre la foto y hoy): se enseñan "
                    "fechadas y no se restan como si lo fueran. Pon "
                    "el mismo recorte que declara la foto para ver la "
                    "diferencia.")
            elif cifra_hoy and cifra_foto:
                diferencia = cifra_hoy["valor"] - cifra_foto["valor"]
                decimales = int(cifra_hoy.get("decimales") or 0)
                signo = "+" if diferencia > 0 else ""
                texto = signo + _numero_llano_foto(diferencia, decimales)
                if cifra_hoy.get("moneda") == "EUR":
                    texto += " €"
                elif cifra_hoy.get("formato") == "porcentaje":
                    texto += " %"
                base["diferencia"] = {"valor": diferencia, "texto": texto}
            else:
                base["declaracion"] = (
                    "Esta pieza no tiene una cifra única comparable "
                    "(serie, desglose o aviso): su agregado guardado "
                    "queda en la foto y hoy se enseña el vivo, sin "
                    "restar lo que no es una sola cifra.")
            filas.append(base)
        for agregado in foto.get("agregados") or []:
            if agregado["id"] in vistos:
                continue
            filas.append({
                "pieza_id": agregado["id"],
                "titulo": agregado.get("titulo"),
                "estado": "sin_pareja_hoy",
                "hoy": None,
                "foto": {
                    "cifra": agregado.get("cifra"),
                    "resumen": agregado.get("resumen"),
                    "periodo": foto["periodo_etiqueta"],
                    "tomada_texto": self._momento_madrid_texto(
                        foto["tomada_en"]),
                },
                "diferencia": None,
                "declaracion": (
                    "Pieza quitada desde la foto: se declara con su "
                    "cifra de entonces, sin inventar la de hoy."),
            })
        return {
            "panel": {"id": panel["id"], "nombre": panel["nombre"]},
            "foto": self._resumen_foto_panel(foto),
            "periodo_vivo": periodo_vivo,
            "recorte_distinto": recorte_distinto,
            "declaracion": (
                "Comparación contra la foto de "
                + self._momento_madrid_texto(foto["tomada_en"])
                + f" ({foto['periodo_etiqueta']}). La cabecera y el "
                "reloj siguen diciendo la frescura viva de hoy; la "
                "foto se nombra siempre con su fecha y no sustituye "
                "a la cifra viva ni a la comparación con el periodo "
                "anterior vivo."),
            "filas": filas,
        }
