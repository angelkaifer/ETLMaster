"""Interacción del Dashboard: filtros, detalle y la vista.

Recalcular con el filtro puesto y abrir el detalle de una
pieza sin cambiar lo guardado.
"""

from typing import Any

from etlmaster.dashboard.arranque_interaccion import (
    detalle_registros,
    filtros_para_pieza,
    interaccion_de_definicion,
)
from etlmaster.dashboard.arranque_perfil import refrescar_filtro_periodo
from etlmaster.dashboard.limites import declaracion_limites, modo_efectivo_limite
from etlmaster.dashboard.paneles_definicion import PLANTILLAS_PANEL, validar_definicion
from etlmaster.dashboard.paneles_enviados import (
    definicion_arranque_enviados,
    es_pieza_salud_arranque,
    filtros_arriba_enviados,
)


class _ArranqueInteraccion:
    def recalcular_interaccion_dashboard(
        self, proyecto_id: str, definicion: Any, afectadas: Any = None
    ) -> dict:
        """Recalcula SOLO las piezas afectadas por una interacción.

        El lienzo manda la definición tal como se está viendo y la
        lista de afectadas que el filtro declara; el productor
        recalcula esas y devuelve solo sus datos nuevos. El resto de
        la pantalla no se toca ni parpadea (Bloque 5). Una pieza que
        no sale de una salida (manual o enviada del banco) se declara
        no recalculable en vez de fingir una cifra nueva.
        """
        self._proyecto_o_error(proyecto_id)
        definicion = validar_definicion(definicion)
        interaccion = self._interaccion_con_recorte_personal(
            proyecto_id, interaccion_de_definicion(definicion))
        piezas = definicion.get("piezas") or []
        if afectadas is None:
            ids = [p["id"] for p in piezas]
        elif isinstance(afectadas, list) and all(
            isinstance(i, str) for i in afectadas
        ):
            ids = list(dict.fromkeys(afectadas))
        else:
            raise ValueError("Las piezas afectadas tienen que venir en una lista.")
        por_id = {p["id"]: p for p in piezas}
        desconocidas = [i for i in ids if i not in por_id]
        if desconocidas:
            raise ValueError(
                "Esas piezas ya no están en el panel: " + ", ".join(desconocidas)
            )
        finales: dict | None = None
        perfiles: dict = {}
        cache_piezas: dict = {}
        recalculadas = []
        no_recalculables = []
        limite_respuesta = None
        for pieza_id in ids:
            pieza = por_id[pieza_id]
            receta = (pieza.get("opciones") or {}).get("arranque") or {}
            if not receta.get("rol") or pieza.get("informe_id"):
                no_recalculables.append({
                    "id": pieza_id,
                    "motivo": (
                        "Su cifra la calcula su productor (banco o "
                        "edición manual): el filtro no la recorta."
                    ),
                })
                continue
            if finales is None:
                finales = {
                    s_["id"]: s_
                    for s_ in self._salidas_finales_para_arranque(proyecto_id)
                }
            salida = finales.get(receta.get("salida_id"))
            if salida is None or not salida["filas"]:
                recalculadas.append({
                    "id": pieza_id,
                    "datos": {
                        "avisos": [], "supuestos": [], "resumen": None,
                        "cuentas": None, "cifra": None,
                        "texto": "La salida de la que salía esta pieza ya "
                                 "no tiene filas guardadas; el resto "
                                 "sigue igual.",
                        "aviso": True, "motivo": "sin_salida",
                        "nivel": "ambar",
                    },
                })
                continue
            if salida["id"] not in perfiles:
                perfiles[salida["id"]] = self._perfil_de_salida(salida)
            # Salida elegida aplicada antes de pintar;
            # sin elección la cifra es el total exacto y el aviso
            # de límite viaja en la respuesta y en extras.
            salida_calc, perfil_calc, declaracion_lim, aviso_lim = \
                self._con_salida_limite(
                    salida, perfiles[salida["id"]],
                    interaccion.get("salida_limite"),
                    interaccion.get("salida_limite_origen"))
            if aviso_lim and limite_respuesta is None:
                limite_respuesta = {
                    "num_filas": int(salida.get("num_filas")
                                     or len(salida["filas"])),
                    "salida": interaccion.get("salida_limite"),
                    "salida_efectiva": modo_efectivo_limite(
                        int(salida.get("num_filas")
                            or len(salida["filas"])),
                        interaccion.get("salida_limite"),
                        interaccion.get("salida_limite_origen")),
                    "aviso": aviso_lim,
                    "declaracion": declaracion_lim,
                    **declaracion_limites(),
                }
            try:
                datos = self._calcular_pieza_compartido(
                    cache_piezas, pieza, salida_calc, perfil_calc,
                    interaccion["seleccion_periodo"],
                    filtros_extra=filtros_para_pieza(interaccion, pieza),
                    comparacion=interaccion["comparacion"],
                )
                datos = self._declarar_limite_en_datos(
                    datos, declaracion_lim, aviso_lim,
                    interaccion.get("salida_limite"))
            except (ValueError, TypeError, KeyError):
                datos = {
                    "avisos": [], "supuestos": [], "resumen": None,
                    "cuentas": None, "cifra": None,
                    "texto": "Esta pieza no se ha podido recalcular con "
                             "los filtros puestos; el resto sigue igual.",
                    "aviso": True, "motivo": "sin_salida", "nivel": "ambar",
                }
            recalculada = {"id": pieza_id, "datos": datos}
            automatico = (datos.get("extras") or {}).get("titulo_automatico")
            if automatico and not receta.get("titulo_manual"):
                recalculada["titulo"] = automatico
            recalculadas.append(recalculada)
        return {
            "piezas": recalculadas,
            "no_recalculables": no_recalculables,
            "afectadas": ids,
            "cruce": interaccion["cruce"],
            "comparacion": interaccion["comparacion"],
            "limite": limite_respuesta,
        }

    def detalle_interaccion_dashboard(
        self,
        proyecto_id: str,
        definicion: Any,
        pieza_id: str,
        buscar: str | None = None,
        orden_columna: str | None = None,
        orden_direccion: str | None = None,
        contexto: Any = None,
        limite: int = 100,
    ) -> dict:
        """Registros detrás de una cifra.

        Mismo periodo y filtros que la cifra: la suma devuelta cuadra
        con el indicador pulsado. Con contexto se recorta además a esa cifra
        concreta: el total cuadra con la barra/punto, no con la
        pieza entera. Contexto inválido se rechaza, no se ignora.
        """
        self._proyecto_o_error(proyecto_id)
        definicion = validar_definicion(definicion)
        pieza = next(
            (p for p in definicion.get("piezas") or [] if p["id"] == pieza_id),
            None,
        )
        if pieza is None:
            raise ValueError("Esa pieza ya no está en el panel.")
        receta = (pieza.get("opciones") or {}).get("arranque") or {}
        if not receta.get("rol"):
            raise ValueError(
                "Esta pieza no sale de una salida final: sus registros "
                "están en su tabla de detalle o en su productor."
            )
        interaccion = self._interaccion_con_recorte_personal(
            proyecto_id, interaccion_de_definicion(definicion))
        finales = {
            s_["id"]: s_ for s_ in self._salidas_finales_para_arranque(proyecto_id)
        }
        salida = finales.get(receta.get("salida_id"))
        if salida is None or not salida["filas"]:
            raise ValueError(
                "La salida de esta pieza ya no tiene filas guardadas."
            )
        perfil = self._perfil_de_salida(salida)
        seleccion_periodo = interaccion["seleccion_periodo"]
        filtros_extra = filtros_para_pieza(interaccion, pieza)
        if contexto is not None:
            if not isinstance(contexto, dict):
                raise ValueError("El contexto del detalle tiene que ser un objeto.")
            columna_ctx = contexto.get("columna")
            valores_ctx = contexto.get("valores")
            periodo_ctx = contexto.get("periodo")
            if columna_ctx is not None:
                columnas_perfil = {c["nombre"] for c in perfil["columnas"]}
                if columna_ctx not in columnas_perfil:
                    raise ValueError(
                        f"No hay una columna «{columna_ctx}» en esta salida."
                    )
                if (
                    not isinstance(valores_ctx, list)
                    or not valores_ctx
                    or len(valores_ctx) > 100
                    or not all(
                        isinstance(v, str | int | float | bool)
                        for v in valores_ctx
                    )
                ):
                    raise ValueError(
                        "El contexto del detalle necesita los valores "
                        "de la cifra pulsada."
                    )
                # «Otros» del top 10: las filas detrás son las del
                # resto agrupado, excluyendo las nombradas (
                # ); excluir no booleano se
                # rechaza, no se ignora.
                excluir_ctx = contexto.get("excluir")
                if excluir_ctx is not None and not isinstance(
                    excluir_ctx, bool
                ):
                    raise ValueError(
                        "El contexto del detalle no se entiende."
                    )
                filtros_extra = [
                    *filtros_extra,
                    {"columna": columna_ctx, "valores": list(valores_ctx),
                     "origen": "detalle",
                     **({"excluir": True} if excluir_ctx else {})},
                ]
            elif periodo_ctx is not None:
                if not isinstance(periodo_ctx, str) or not periodo_ctx:
                    raise ValueError("El periodo del detalle no vale.")
                seleccion_periodo = periodo_ctx
            else:
                raise ValueError(
                    "El contexto del detalle necesita columna y valores, "
                    "o un periodo."
                )
        # Sin contexto de cifra concreta, el detalle de un
        # indicador o de la pieza detalle mira el mismo universo
        # que la cifra: con «otra categoría» puesta, el resto o
        # la elegida, no el total.
        rol_detalle = receta.get("rol")
        comparacion_detalle = (
            interaccion.get("comparacion")
            if not (isinstance(contexto, dict) and contexto.get("columna"))
            and rol_detalle
            and (rol_detalle.startswith("indicador")
                 or rol_detalle == "detalle")
            else None
        )
        # El detalle mira el mismo universo que la cifra
        # con la salida puesta (muestra/agregado declarados).
        salida, perfil, declaracion_lim, aviso_lim = \
            self._con_salida_limite(
                salida, perfil, interaccion.get("salida_limite"),
                interaccion.get("salida_limite_origen"))
        detalle = detalle_registros(
            pieza,
            salida,
            perfil,
            seleccion_periodo,
            filtros_extra=filtros_extra,
            limite=limite,
            buscar=buscar,
            orden_columna=orden_columna,
            orden_direccion=orden_direccion,
            comparacion=comparacion_detalle,
        )
        detalle["filas_guardadas"] = len(salida.get("filas") or [])
        detalle["total_salida"] = int(
            salida.get("_total_real") or salida.get("num_filas")
            or len(salida.get("filas") or []))
        if declaracion_lim or aviso_lim:
            detalle["limite"] = {
                "salida": interaccion.get("salida_limite"),
                "salida_efectiva": modo_efectivo_limite(
                    detalle["total_salida"],
                    interaccion.get("salida_limite"),
                    interaccion.get("salida_limite_origen")),
                "declaracion": declaracion_lim,
                "aviso": aviso_lim,
            }
            if declaracion_lim:
                detalle["declaracion_limite"] = declaracion_lim
        return detalle

    def crear_panel_arranque(
        self, proyecto_id: str, salida_id: str | None = None
    ) -> dict:
        """Panel nuevo compuesto desde una salida final."""
        self._proyecto_o_error(proyecto_id)
        arranque = self._arranque_dashboard(proyecto_id, salida_id)
        if not arranque["hay_datos"]:
            raise ValueError(arranque["motivo"])
        panel = self.crear_panel_dashboard(
            proyecto_id,
            nombre=f"Resumen de {arranque['perfil']['nombre']}"[:120],
            definicion=arranque["definicion"],
        )
        return self._rellenar_piezas_arranque(
            [panel],
            proyecto_id,
            finales=arranque.get("_finales"),
            perfiles={arranque["perfil"]["salida_id"]: arranque["perfil"]},
        )[0]

    @staticmethod
    def _sanar_filtros_arranque(paneles: list[dict],
                                arranque: dict) -> None:
        """Filtros del arranque utilizables en la vista.

        Al retirar la pieza de salud de la vista, las «afectadas»
        de Canal/Importe/Periodo seguían nombrándola: guardar la
        composición degradaba esos filtros a aviso y la siguiente
        vuelta los dejaba como un «Sin filtrar» sin opciones,
        aunque la salida trae Online/Tienda y los límites. Aquí
        se podan las afectadas que ya no están en la vista y un
        filtro ya degradado se reconstruye desde su receta y las
        filas guardadas de su salida (opciones/límites de hoy,
        selección conservada si sigue valiendo), para que se
        pinte y filtre de verdad. Solo toca la vista devuelta;
        guardar la composición persiste ya el filtro sano.
        """
        finales = arranque.get("_finales") or {}
        perfiles: dict = {}
        perfil_principal = arranque.get("perfil") or {}
        if perfil_principal.get("salida_id"):
            perfiles[perfil_principal["salida_id"]] = perfil_principal
        for salida_id, propio in (arranque.get("por_salida")
                                  or {}).items():
            if propio and propio.get("perfil"):
                perfiles[salida_id] = propio["perfil"]
        # Filtro degradado dos vueltas: hasta la receta se perdió
        # al guardar. El arranque compuesto de hoy trae su filtro
        # por id (arranque-categoria/rango/periodo); solo se usa
        # si el panel habla de esa misma salida.
        compuestos = {
            filtro["id"]: filtro
            for filtro in (arranque.get("definicion") or {}).get(
                "filtros") or []
            if isinstance(filtro, dict) and filtro.get("id")
        }
        for panel in paneles:
            definicion = panel.get("definicion") or {}
            ids_vista = [
                pieza["id"] for pieza in definicion.get("piezas") or []
                if isinstance(pieza, dict) and pieza.get("id")
            ]
            salidas_panel = {
                ((pieza.get("opciones") or {}).get("arranque")
                 or {}).get("salida_id")
                for pieza in definicion.get("piezas") or []
                if isinstance(pieza, dict)
            }
            for filtro in definicion.get("filtros") or []:
                if not isinstance(filtro, dict):
                    continue
                receta = (filtro.get("opciones") or {}).get(
                    "arranque") or {}
                rol = receta.get("rol")
                if rol not in ("filtro_categoria", "filtro_rango",
                               "filtro_periodo"):
                    compuesto = compuestos.get(filtro.get("id")) or {}
                    receta_compuesta = (
                        compuesto.get("opciones") or {}).get(
                            "arranque") or {}
                    if (
                        receta_compuesta.get("rol") in (
                            "filtro_categoria", "filtro_rango",
                            "filtro_periodo")
                        and receta_compuesta.get("salida_id")
                        in salidas_panel
                    ):
                        receta = dict(receta_compuesta)
                        rol = receta.get("rol")
                        filtro["opciones"] = {
                            **(filtro.get("opciones") or {}),
                            "arranque": receta,
                        }
                    else:
                        continue
                datos = filtro.get("datos")
                if not isinstance(datos, dict):
                    datos = {}
                    filtro["datos"] = datos
                degradado = (
                    filtro.get("tipo") != "filtro"
                    or datos.get("tipo_filtro") not in (
                        "categoria", "rango", "periodo")
                )
                if not degradado:
                    afectadas = datos.get("afectadas")
                    if isinstance(afectadas, list):
                        podadas = [a for a in afectadas
                                   if a in ids_vista]
                        if podadas != afectadas:
                            datos["afectadas"] = podadas
                    continue
                salida = finales.get(receta.get("salida_id")) or {}
                filas = salida.get("filas") or []
                columna = receta.get("columna")
                seleccion = datos.get("seleccion")
                base = {
                    "avisos": [],
                    "seleccion": None,
                    "limites": None,
                    "constante": False,
                    "seleccion_inicial": None,
                    "afectadas": list(ids_vista),
                }
                if rol == "filtro_categoria" and columna and filas:
                    valores = sorted({
                        f"sin {columna}"
                        if fila.get(columna) is None
                        or fila.get(columna) == ""
                        else str(fila.get(columna))
                        for fila in filas
                    })
                    if not valores:
                        continue
                    elegidas = [
                        str(valor) for valor in seleccion
                    ] if isinstance(seleccion, list) else []
                    opciones = [{"valor": valor, "etiqueta": valor}
                                for valor in valores]
                    for valor in elegidas:
                        if valor not in valores:
                            opciones.append({
                                "valor": valor,
                                "etiqueta": f"{valor} (caducado)"})
                    filtro["tipo"] = "filtro"
                    filtro["datos"] = {
                        **base,
                        "tipo_filtro": "categoria",
                        "opciones": opciones,
                        "seleccion": elegidas or None,
                    }
                elif rol == "filtro_rango" and columna and filas:
                    numeros = []
                    for fila in filas:
                        valor = fila.get(columna)
                        if isinstance(valor, bool):
                            continue
                        try:
                            numeros.append(float(
                                str(valor).replace(",", ".")
                                if isinstance(valor, str) else valor))
                        except (TypeError, ValueError):
                            continue
                    if not numeros:
                        continue
                    minimo, maximo = min(numeros), max(numeros)
                    filtro["tipo"] = "filtro"
                    filtro["datos"] = {
                        **base,
                        "tipo_filtro": "rango",
                        "opciones": [],
                        "seleccion": (
                            seleccion
                            if isinstance(seleccion, dict) else None),
                        "limites": {"minimo": minimo,
                                    "maximo": maximo, "paso": None},
                        "constante": minimo == maximo,
                    }
                elif rol == "filtro_periodo":
                    perfil = perfiles.get(receta.get("salida_id"))
                    if not perfil or not perfil.get("temporal"):
                        continue
                    filtro["tipo"] = "filtro"
                    filtro["datos"] = {
                        **base,
                        "tipo_filtro": "periodo",
                        "opciones": [],
                        "seleccion": (
                            seleccion
                            if isinstance(seleccion, str) else None),
                    }
                    refrescar_filtro_periodo(filtro, perfil)

    @staticmethod
    def _arranque_ligero(salidas: list[dict]) -> dict:
        """Arranque de primera entrada sin tocar las filas.

        Solo metadatos ya listados (nombre y filas guardadas de
        cada salida): dice si hay datos que componer y desde qué
        salidas, sin cargar ni perfilar la salida entera para un
        panel que nace vacío. ``pendiente`` declara que perfil,
        contexto y propuestas se calculan al componer (gesto
        expreso), no al abrir.
        """
        principal = next(
            (s for s in salidas if (s.get("num_filas") or 0) > 0),
            salidas[0] if salidas else None)
        hay_datos = bool(principal
                         and (principal.get("num_filas") or 0) > 0)
        motivo = None
        if not hay_datos:
            estado = ((principal or {}).get("estado_datos")
                      or {}).get("codigo")
            if principal and estado in (
                    "actual", "cambios_sin_ejecutar", "parcial"):
                motivo = (
                    f"«{principal['nombre']}» ya está ejecutada y "
                    "ha salido con 0 filas: no falta ejecutar, es "
                    "que ninguna fila ha llegado a la salida. "
                    "Revisa en «3 · Trabajo» la fuente y los "
                    "filtros o pasos que apartan filas; en cuanto "
                    "salgan filas y vuelvas a ejecutar, podrás "
                    "componer tu panel desde esa salida.")
            else:
                motivo = (
                    "Todavía no hay una salida final con filas "
                    "que mirar. Primer paso: termina un flujo en "
                    "una Salida, ejecútalo y compone tu panel "
                    "desde esa salida en Editar → Calcular.")
        return {
            "hay_datos": hay_datos,
            "motivo": motivo,
            "contexto": {},
            "perfil": {
                "salida_id": principal["id"] if principal else None,
                "nombre": principal["nombre"] if principal else "",
                "num_filas": (principal.get("num_filas") or 0)
                if principal else 0,
                "columnas": [],
                "temporal": None,
            },
            "propuestas": [],
            "salidas": [
                {
                    "id": salida["id"],
                    "nombre": salida["nombre"],
                    "num_filas": salida.get("num_filas") or 0,
                    "con_filas": (salida.get("num_filas") or 0) > 0,
                    "principal": bool(principal
                                      and salida["id"]
                                      == principal["id"]),
                }
                for salida in salidas
            ],
            "por_salida": {},
            "pendiente": True,
        }

    def dashboard(self, proyecto_id: str,
                  sin_cifras: bool = False) -> dict:
        """Devuelve el dashboard: paneles e informes dinámicos.

        Sin propiedades del proyecto: la calidad vive en Proyectos y
        viaja en su propio payload (``calidad_proyecto_dashboard``),
        nunca duplicada aquí.

        Args:
            proyecto_id: id del proyecto.

        Returns:
            Dict {proyecto, paneles, plantillas_panel, informes,
            ejecucion, salidas, copias_conservadas}.

        Raises:
            ValueError: si el proyecto no existe.
        """
        proyecto = self._proyecto_o_error(proyecto_id)
        # Salidas e informes leen el resultado guardado al ejecutar:
        # abrir el Dashboard nunca ejecuta la transformación en silencio.
        salidas = self.listar_salidas(proyecto_id)
        detalles = self._detalles_informes_dashboard(proyecto_id)
        paneles = self.listar_paneles_dashboard(proyecto_id)
        # Primera entrada sin piezas que pintar: el panel nace
        # vacío por diseño y componer es gesto expreso, así que
        # no se cargan ni perfilan las filas de la salida para
        # un arranque que nadie va a ver (con 500.000 filas eran
        # ~10 s de «Componiendo tu panel…» para terminar en el
        # vacío). Arranque ligero desde metadatos, declarado
        # pendiente; al componer se calcula entero. Con piezas
        # en algún panel o resultados enviados, camino de hoy.
        sin_piezas = not detalles and all(
            not ((panel.get("definicion") or {}).get("piezas"))
            for panel in paneles)
        if sin_cifras and sin_piezas:
            arranque = self._arranque_ligero(salidas)
        else:
            # Arranque dinámico: sigue calculado para las puertas
            # de edición, pero
            # ya no es el nacimiento de la pantalla.
            arranque = self._arranque_dashboard(
                proyecto_id, sin_cifras=sin_cifras)
        # La pieza de salud/frescura del arranque
        # antiguo deja de pintarse en paneles guardados, sin borrar
        # su definición guardada ni las demás piezas; si la persona
        # guarda la composición, ya no vuelve. Frescura y calidad
        # viven en el resumen de Proyectos, no son piezas aquí.
        for panel in paneles:
            definicion_panel = panel.get("definicion") or {}
            piezas_panel = definicion_panel.get("piezas") or []
            if any(es_pieza_salud_arranque(pieza)
                   for pieza in piezas_panel if isinstance(pieza, dict)):
                panel["definicion"] = {
                    **definicion_panel,
                    "piezas": [
                        pieza for pieza in piezas_panel
                        if not (isinstance(pieza, dict)
                                and es_pieza_salud_arranque(pieza))
                    ],
                }
        # Sin la pieza de salud en la vista, los filtros no
        # pueden seguir declarándola afectada (guardar degradaba
        # Canal/Importe a «Sin filtrar» sin opciones); un filtro
        # ya degradado en un panel guardado se sana aquí.
        self._sanar_filtros_arranque(paneles, arranque)
        # Panel guardado antes de que el de enviados naciera con
        # filtro de arriba: se le añade el que le falta en la
        # vista, sin tocar lo guardado hasta que se guarde. El
        # filtro que la persona quitó queda en descartadas y no
        # resucita al abrir.
        for panel in paneles:
            definicion_panel = panel.get("definicion") or {}
            piezas_panel = [
                pieza for pieza in definicion_panel.get("piezas") or []
                if isinstance(pieza, dict) and pieza.get("informe_id")]
            if not piezas_panel:
                continue
            descartadas = set(
                (definicion_panel.get("arranque") or {}).get(
                    "descartadas") or [])
            columnas_puestas = {
                ((filtro.get("opciones") or {}).get("arranque")
                 or {}).get("columna")
                for filtro in definicion_panel.get("filtros") or []
                if isinstance(filtro, dict)}
            nuevos = [
                filtro for filtro in filtros_arriba_enviados(
                    detalles, piezas_panel)
                if filtro["opciones"]["arranque"]["columna"]
                    not in columnas_puestas
                and "filtro-enviado:" + filtro["opciones"][
                    "arranque"]["columna"] not in descartadas]
            if nuevos:
                definicion_panel["filtros"] = [
                    *(definicion_panel.get("filtros") or []), *nuevos]
                panel["definicion"] = definicion_panel
        if not paneles:
            # Sin panel guardado, el Dashboard nace solo de
            # lo enviado desde el nodo Salida, compuesto
            # según la naturaleza de cada resultado; sin enviados
            # nace vacío diciendo qué falta, sin piezas de salidas
            # no enviadas ni propuestas como puerta de entrada.
            definicion_defecto = definicion_arranque_enviados(detalles)
            paneles = [
                {
                    "id": "por-defecto",
                    "proyecto_id": proyecto_id,
                    "nombre": "Resumen",
                    "definicion": definicion_defecto,
                    "orden": 1,
                    "creado_en": None,
                    "actualizado_en": None,
                    "guardado": False,
                }
            ]
        # Al abrir el Dashboard se comprueba la foto de
        # cierre de cada panel guardado (perezosa e idempotente, con
        # fecha real de toma declarada). No ejecuta ni recarga nada:
        # lee el resultado guardado, como el resto de esta pantalla.
        try:
            fotos_creadas = self.comprobar_fotos_cierre(
                proyecto_id, paneles=paneles, arranque=arranque)
        except Exception:
            fotos_creadas = []
        # Al abrir el Dashboard se comprueban los
        # avisos con el resultado guardado; una regla rota no rompe
        # la pantalla y su motivo queda declarado en su comprobación.
        try:
            avisos_evaluados = self.evaluar_avisos_dashboard(
                proyecto_id, "al abrir el Dashboard",
                _finales=list((arranque.get("_finales") or {}).values())
                or None)
        except Exception:
            avisos_evaluados = {
                "comprobaciones": [], "episodios_abiertos": [],
                "cambios": [],
                "declaracion": (
                    "No se han podido comprobar los avisos al abrir; "
                    "el panel sigue vivo y se comprobarán en la "
                    "siguiente pasada.")}

        if sin_cifras:
            # Primera pintura por pieza:
            # armazón completo con cada pieza calculando en su
            # hueco; las cifras llegan una a una por el recálculo
            # existente y el resto del panel ya está vivo. Los
            # filtros de periodo sí se refrescan (perfil cacheado)
            # para poder filtrar durante la espera.
            for panel in paneles:
                definicion = panel["definicion"]
                for filtro in definicion.get("filtros") or []:
                    receta_f = (filtro.get("opciones") or {}).get(
                        "arranque") or {}
                    if receta_f.get("rol") == "filtro_periodo" and \
                            arranque["perfil"].get("salida_id") == \
                            receta_f.get("salida_id"):
                        refrescar_filtro_periodo(
                            filtro, arranque["perfil"])
                for pieza in definicion.get("piezas") or []:
                    receta = (pieza.get("opciones") or {}).get(
                        "arranque") or {}
                    if receta.get("rol") and not pieza.get(
                            "informe_id"):
                        pieza["datos"] = {"calculando": True}
        else:
            paneles = self._rellenar_piezas_arranque(
                paneles,
                proyecto_id,
                finales=arranque.get("_finales"),
                perfiles={arranque["perfil"]["salida_id"]:
                          arranque["perfil"]}
                if arranque["perfil"].get("salida_id")
                else None,
            )
        return {
            "fotos_historicas_creadas": fotos_creadas,
            "avisos_evaluados": avisos_evaluados,
            # La pasada fallida también se
            # ve al entrar en el Dashboard, con qué no se importó.
            "aviso_ultima_pasada": self._aviso_ultima_pasada(proyecto_id),
            "arranque": {
                "hay_datos": arranque["hay_datos"],
                "motivo": arranque["motivo"],
                "contexto": arranque["contexto"],
                "perfil": arranque["perfil"],
                "propuestas": arranque["propuestas"],
                "salidas": arranque["salidas"],
                "por_salida": arranque.get("por_salida") or {},
                # Arranque ligero de primera entrada: perfil y
                # propuestas se calculan al componer, no al abrir
                # un panel vacío.
                "pendiente": bool(arranque.get("pendiente")),
                # Casa de los límites en datos para el aviso
                # en contexto (mismos números que Ayuda/archivo).
                "limites": declaracion_limites(),
            },
            "proyecto": {"id": proyecto.id, "nombre": proyecto.nombre},
            "paneles": paneles,
            "plantillas_panel": [
                {
                    "clave": clave,
                    "nombre": plantilla["nombre"],
                    "descripcion": plantilla["descripcion"],
                    "modo_vista": plantilla["modo_vista"],
                }
                for clave, plantilla in PLANTILLAS_PANEL.items()
            ],
            "informes": detalles,
            "ejecucion": self.estado_ejecucion(proyecto_id),
            "salidas": [
                {"id": salida["id"], "nombre": salida["nombre"], "esquema": salida["esquema"]}
                for salida in salidas
            ],
            "copias_conservadas": [
                {
                    "id": copia.id,
                    "informe_nombre": copia.informe_nombre or "Informe eliminado",
                    "fecha": copia.fecha.isoformat(),
                    "destino": copia.destino,
                    "formato": copia.formato,
                }
                for copia in self.repo.listar_copias_conservadas(proyecto_id)
            ],
        }
