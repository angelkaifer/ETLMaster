"""Foto de exportación del panel: una verdad, cuatro documentos.

La foto se compone desde el estado vivo con el mismo productor
que pinta la pantalla; los formatos visten esta foto.
"""

import re
from copy import deepcopy
from typing import Any

from etlmaster.dashboard.arranque_interaccion import interaccion_de_definicion
from etlmaster.dashboard.exportacion import (
    LIMITE_FILAS_DATOS,
    foto_sin_enlaces_ni_rutas,
    foto_sin_valores_personales_ocultos,
    marcas_sin_columna,
    normalizar_nombre_columna,
    ocultar_valores_personales,
    resolver_personales,
)
from etlmaster.dashboard.limites import PUNTOS_MUESTRA_GRAFICO, declaracion_limites
from etlmaster.dashboard.paneles_definicion import validar_definicion
from etlmaster.dashboard.paneles_enviados import vista_elegida, vista_enviado

from .comun import (
    _MAX_ELEMENTOS_AGREGADO_FOTO,
    RETENCION_MESES_FOTO_PANEL,
    _jsonable_foto,
    _miles,
    _numero_llano_foto,
)


class _ExportacionFoto:
    @staticmethod
    def _nivel_visto_mapa(niveles_mapa: Any, pieza_id: str,
                          datos: dict) -> dict | None:
        """Nivel del mapa mirado, validado contra la pieza.

        El cliente manda nivel y
        códigos; aquí se comprueba contra los territorios
        reales (nivel no más hondo que el de los datos, como en
        el lienzo, y códigos existentes y coherentes) y los
        nombres se derivan del servidor, nunca del cliente.
        Entrada inválida se ignora (queda el nivel de siempre)
        en vez de romper la exportación.
        """
        geo = ((datos.get("extras") or {}).get("geo") or {})
        territorios = geo.get("territorios") or []
        if datos.get("tipo_grafico") != "mapa" or not territorios:
            return None
        if not isinstance(niveles_mapa, list):
            return None
        entrada = next(
            (e for e in niveles_mapa[:60]
             if isinstance(e, dict)
             and str(e.get("pieza_id") or "") == str(pieza_id)),
            None)
        if entrada is None:
            return None
        orden = {"comunidad": 1, "provincia": 2, "municipio": 3}
        nivel = str(entrada.get("nivel") or "")
        if nivel not in orden:
            return None
        nivel_datos = str(geo.get("nivel_datos") or "provincia")
        if nivel_datos in orden and orden[nivel] > orden[nivel_datos]:
            nivel = nivel_datos
        if nivel == "comunidad":
            return {"nivel": nivel, "comunidad_codigo": None,
                    "comunidad_nombre": None,
                    "provincia_codigo": None,
                    "provincia_nombre": None}
        if nivel == "provincia":
            codigo = str(entrada.get("comunidad_codigo") or "")
            territorio = next(
                (t for t in territorios
                 if str(t.get("comunidad_codigo") or "") == codigo
                 and codigo), None)
            if territorio is None:
                return None
            return {"nivel": nivel, "comunidad_codigo": codigo,
                    "comunidad_nombre":
                        territorio.get("comunidad_nombre"),
                    "provincia_codigo": None,
                    "provincia_nombre": None}
        codigo = str(entrada.get("provincia_codigo") or "")
        territorio = next(
            (t for t in territorios
             if str(t.get("provincia_codigo") or "") == codigo
             and codigo), None)
        if territorio is None:
            return None
        comunidad = str(entrada.get("comunidad_codigo") or "")
        if comunidad and comunidad != str(
                territorio.get("comunidad_codigo") or ""):
            return None
        return {"nivel": nivel,
                "comunidad_codigo":
                    territorio.get("comunidad_codigo"),
                "comunidad_nombre":
                    territorio.get("comunidad_nombre"),
                "provincia_codigo": codigo,
                "provincia_nombre":
                    territorio.get("provincia_nombre")}

    @staticmethod
    def _definicion_para_exportar(definicion: dict) -> dict:
        """Definición de la foto: el cruce filtra también a su origen.

        En pantalla la pieza de la que nace el cruce enseña su
        reparto completo a propósito; en el archivo que se
        comparte eso filtraba los importes de los demás valores
. Sin ``pieza_id`` en el cruce,
        ``filtros_para_pieza`` ya no excluye a nadie y la foto, el
        detalle y los datos salen filtrados al cruce en todos los
        formatos. La pantalla no se toca.
        """
        copia = deepcopy(definicion)
        interaccion = (copia.get("arranque") or {}).get("interaccion")
        if isinstance(interaccion, dict) and isinstance(
                interaccion.get("cruce"), dict):
            interaccion["cruce"] = {
                clave: valor
                for clave, valor in interaccion["cruce"].items()
                if clave != "pieza_id"}
        return copia

    def componer_foto_exportacion(
        self,
        proyecto_id: str,
        panel_id: str,
        definicion: Any = None,
        confirmar_datos_viejos: bool = False,
        incluir_personales: bool = False,
        foto_comparada_id: str | None = None,
        niveles_mapa: Any = None,
    ) -> dict:
        """Foto de exportación del panel tal como se está viendo.

        Args:
            proyecto_id: id del proyecto.
            panel_id: id del panel visible.
            definicion: definición viva tal como se ve (periodo,
                filtros, cruce y comparación puestos, sin guardar);
                sin ella se usa la guardada.
            confirmar_datos_viejos: ``True`` solo si quien exporta
                aceptó exportar con fuente tarde, cambios sin
                ejecutar o sin ejecutar; sin confirmar se
                rechaza en llano y no hay foto.
            incluir_personales: ``True`` solo si se pidió
                expresamente incluir columnas personales; por
                defecto van ocultas y listadas.
            foto_comparada_id: foto histórica contra la que se
                está comparando, si la hay; se congela entera.
            niveles_mapa: nivel del mapa mirado por pieza (nivel
                y códigos), para que la foto y el HTML conserven
                provincias/municipios mirados y no solo
                comunidades; se valida contra los territorios.

        Returns:
            Dict foto: proyecto/panel, fecha de exportación,
            contexto y recorte declarado, piezas en su orden con
            sus datos ya calculados, detalle con total y muestra,
            procedencia/frescura por salida, avisos de datos,
            personales ocultados o incluidos y límites declarados.
            Sin enlaces, sin secretos y sin ids técnicos de salida
            o fuente: insumo de archivo local.

        Raises:
            ValueError: en llano si el panel no existe, no tiene
                piezas, los datos van viejos sin confirmar o la
                foto comparada no es de este panel.
        """
        if not isinstance(confirmar_datos_viejos, bool) \
                or not isinstance(incluir_personales, bool):
            raise ValueError(
                "Confirmar los datos viejos e incluir personales "
                "tienen que venir como sí o no.")
        proyecto = self._proyecto_o_error(proyecto_id)
        if panel_id == "por-defecto" and definicion is not None:
            # El panel de arranque «Resumen»
            # es virtual (sin guardar) y Exportar fallaba siempre
            # con «Ese panel no existe en este proyecto» a quien no
            # había hecho nada mal. La foto se compone desde la
            # definición viva que ya viaja, sin persistir el panel
            # en silencio ni fingir un guardado.
            panel = {"id": "por-defecto", "nombre": "Resumen",
                     "definicion": definicion, "guardado": False}
        else:
            panel = self._panel_o_error(proyecto_id, panel_id)
        definicion_viva = validar_definicion(deepcopy(
            definicion if definicion is not None else panel["definicion"]))
        if not definicion_viva.get("piezas"):
            raise ValueError(
                "Este panel no tiene piezas: añade alguna antes de "
                "exportar su foto. No se ha compuesto nada.")
        foto_comparada = None
        if foto_comparada_id:
            foto_comparada = self.repo.obtener_foto_panel_dashboard(
                foto_comparada_id)
            if foto_comparada is not None and (
                    foto_comparada["panel_id"] != panel_id
                    or foto_comparada["proyecto_id"] != proyecto_id):
                raise ValueError(
                    "Esa foto histórica no existe en este panel: no "
                    "se ha compuesto la foto de exportación.")
            if foto_comparada is None:
                raise ValueError(
                    "Esa foto histórica ya no está en este panel: "
                    f"si cumplió más de {RETENCION_MESES_FOTO_PANEL} "
                    "meses se retiró por la retención del "
                    "histórico. No se ha compuesto la foto de "
                    "exportación.")
        arranque = self._arranque_dashboard(proyecto_id)
        finales = arranque.get("_finales") or {}
        perfiles: dict = {}
        for salida_id, propio in (arranque.get("por_salida") or {}).items():
            if propio.get("perfil"):
                perfiles[salida_id] = propio["perfil"]
        if (arranque.get("perfil") or {}).get("salida_id"):
            perfiles[arranque["perfil"]["salida_id"]] = arranque["perfil"]
        interaccion = interaccion_de_definicion(definicion_viva)
        salida_principal = self._salida_principal_panel(definicion_viva)
        perfil_principal, contexto_principal = self._perfil_contexto_salida(
            arranque, salida_principal)
        # Periodo no ofrecido: rechazo en llano antes de componer
        # Una clave de otra
        # granularidad o inventada no debe explotar en inglés ni
        # componer fingiendo un recorte que la pantalla no ofrece.
        seleccion_periodo = interaccion["seleccion_periodo"]
        if perfil_principal is not None and seleccion_periodo \
                not in (None, "", "todo", "ultimo"):
            ofrecidos = (perfil_principal.get("periodos") or [])
            if seleccion_periodo not in [
                    periodo.get("valor") for periodo in ofrecidos]:
                etiquetas = ", ".join(
                    str(periodo.get("etiqueta") or periodo.get("valor"))
                    for periodo in ofrecidos)
                raise ValueError(
                    "Ese periodo no está entre los periodos que "
                    "ofrecen los datos de este panel"
                    + (f" ({etiquetas})" if etiquetas else "")
                    + ": elige uno de los periodos ofrecidos o todo "
                    "el periodo. No se ha compuesto ninguna foto.")
        periodo_etiqueta = self._periodo_etiqueta_seleccion(
            interaccion["seleccion_periodo"], perfil_principal)
        # Salidas que alimentan el panel (piezas y filtros), en orden.
        salida_ids: list[str] = []
        for elemento in (definicion_viva.get("piezas") or []) \
                + (definicion_viva.get("filtros") or []):
            receta = (elemento.get("opciones") or {}).get("arranque") or {}
            if receta.get("salida_id") \
                    and receta["salida_id"] not in salida_ids:
                salida_ids.append(receta["salida_id"])
        if salida_principal and salida_principal not in salida_ids:
            salida_ids.insert(0, salida_principal)
        # Procedencia y frescura por salida, leídas del contexto
        # ya calculado (nunca recalculadas por otro camino), y
        # avisos de datos viejos antes de componer nada.
        salidas_procedencia = []
        avisos_datos: list[str] = []
        for salida_id in salida_ids:
            perfil, contexto = self._perfil_contexto_salida(
                arranque, salida_id)
            if not contexto:
                avisos_datos.append(
                    "Una salida de la que salía una pieza ya no está "
                    "en el proyecto: esa pieza entra como aviso en "
                    "su hueco, sin cifra inventada.")
                continue
            reloj = contexto.get("reloj") or {}
            estado_codigo = reloj.get("estado_codigo") or (
                (perfil or {}).get("estado_datos") or {}).get("codigo")
            nombre_salida = contexto.get("que_se_mira") or "salida"
            avisos_salida: list[str] = []
            for fuente in reloj.get("fuentes") \
                    or contexto.get("fuentes") or []:
                nombre_fuente = fuente.get("nombre") or "Fuente"
                if fuente.get("sin_cargar") or not fuente.get("llegada_en"):
                    avisos_salida.append(
                        f"La fuente «{nombre_fuente}» aún sin cargar: "
                        f"la salida «{nombre_salida}» no cuenta con "
                        "sus datos todavía.")
                elif fuente.get("tarde"):
                    llegada_texto = self._momento_madrid_desde_iso(
                        fuente.get("llegada_en"))
                    avisos_salida.append(
                        f"La fuente «{nombre_fuente}» llega tarde: "
                        "esperabas datos nuevos y la última llegada "
                        + (f"fue el {llegada_texto}."
                           if llegada_texto else
                           "no es de hoy."))
            if estado_codigo == "sin_ejecutar":
                avisos_salida.append(
                    f"La salida «{nombre_salida}» está sin ejecutar: "
                    "no hay cifras de hoy que congelar de ella.")
            elif estado_codigo == "cambios_sin_ejecutar" \
                    and not reloj.get("solo_recarga_identica"):
                ejecutado_texto = self._momento_madrid_desde_iso(
                    contexto.get("ejecutado_en"))
                avisos_salida.append(
                    f"Hay cambios sin ejecutar en la salida "
                    f"«{nombre_salida}»: lo que se ve es de la "
                    "ejecución anterior"
                    + (f" ({ejecutado_texto})"
                       if ejecutado_texto else "") + ".")
            elif estado_codigo not in (None, "actual"):
                avisos_salida.append(
                    f"La salida «{nombre_salida}» no está al día: "
                    f"{reloj.get('estado_etiqueta') or estado_codigo}.")
            avisos_datos.extend(avisos_salida)
            salidas_procedencia.append({
                "salida": nombre_salida,
                "periodo": contexto.get("periodo"),
                "frescura": contexto.get("frescura"),
                "ejecutado_en": contexto.get("ejecutado_en"),
                "ejecutado_texto": self._momento_madrid_desde_iso(
                    contexto.get("ejecutado_en")),
                "llegada_en": contexto.get("llegada_en"),
                "llegada_texto": self._momento_madrid_desde_iso(
                    contexto.get("llegada_en")),
                "estado_codigo": estado_codigo,
                "estado_etiqueta": reloj.get("estado_etiqueta"),
                "procedencia": contexto.get("procedencia"),
                "fuentes": [
                    {
                        "nombre": fuente.get("nombre"),
                        "origen": fuente.get("origen"),
                        # Sin direcciones: la foto es archivo
                        # local y no lleva enlaces.
                        "de_donde": (
                            fuente.get("de_donde")
                            if fuente.get("origen") not in ("api", "url")
                            else "una dirección web (sin enlace en "
                                 "la foto: es un archivo local)"),
                        "llegada_en": fuente.get("llegada_en"),
                        "llegada_texto": self._momento_madrid_desde_iso(
                            fuente.get("llegada_en")),
                        # Procedencia completa en la nota
                        # al pie (quién lo trajo o no consta).
                        "traido_por": fuente.get("traido_por"),
                        "num_filas": fuente.get("num_filas"),
                        "sin_cargar": bool(fuente.get("sin_cargar")),
                        "tarde": bool(fuente.get("tarde")),
                        "cadencia_dias": fuente.get("cadencia_dias"),
                    }
                    for fuente in (reloj.get("fuentes")
                                   or contexto.get("fuentes") or [])
                ],
                "avisos": avisos_salida,
            })
        # Sin salida de arranque no hay frescura que fingir: panel
        # manual/banco declara procedencia por pieza.
        if avisos_datos and not confirmar_datos_viejos:
            raise ValueError(
                "Antes de exportar, ten en cuenta: "
                + " ".join(avisos_datos)
                + " Si quieres exportar así, confirma que aceptas "
                "exportar con estos datos; el aviso irá impreso en "
                "el documento. No se ha compuesto ninguna foto "
                "todavía.")
        # su cifra vive en el resultado
        # vigente, no en pieza.datos (nace {} al enviar). La foto
        # las resuelve desde ese resultado, como la pantalla;
        # sin esto Compartir · Exportar salía vacío con 0 filas
        # Se cargan antes de personales
        # para que sus columnas y valores entren en la red.
        detalles_enviados: dict = {}
        if any((pieza.get("opciones") or {}).get("vista")
               or (pieza.get("opciones") or {}).get("enviado")
               for pieza in definicion_viva.get("piezas") or []):
            detalles_enviados = {
                detalle["id"]: detalle
                for detalle in
                self._detalles_informes_dashboard(proyecto_id)}
        # Personales: detección por nombres conocidos declarados
        # sobre las columnas de las salidas del panel, las recetas
        # y las tablas manuales; valores recogidos para taparlos
        # también en etiquetas, títulos y recorte.
        nombres_columnas: list[str] = []
        for detalle_enviado in detalles_enviados.values():
            for columna in (detalle_enviado.get("tabla") or {}).get(
                    "columnas") or []:
                if isinstance(columna, dict) and columna.get("nombre"):
                    nombres_columnas.append(columna["nombre"])
        for salida_id in salida_ids:
            for columna in (perfiles.get(salida_id) or {}).get(
                    "columnas") or []:
                nombres_columnas.append(columna["nombre"])
        for elemento in (definicion_viva.get("piezas") or []) \
                + (definicion_viva.get("filtros") or []):
            receta = (elemento.get("opciones") or {}).get("arranque") or {}
            for clave in ("columna", "medida"):
                if receta.get(clave):
                    nombres_columnas.append(receta[clave])
            datos_elemento = elemento.get("datos") or {}
            for columna in datos_elemento.get("columnas") or []:
                if isinstance(columna, dict) and columna.get("nombre"):
                    nombres_columnas.append(columna["nombre"])
        for clave in ("cruce", "comparacion"):
            columna = (interaccion.get(clave) or {}).get("columna")
            if columna:
                nombres_columnas.append(columna)
        # La marca confirmada manda sobre la deteccion en
        # los dos sentidos y la foto declara por columna que
        # mando; sin marca sigue la red. Marca corrupta tapa.
        marcas_proyecto = self._marcas_efectivas(proyecto_id)
        decisiones_personales = resolver_personales(
            nombres_columnas, marcas_proyecto)
        # Cada variante visible se nombra: dos columnas que
        # solo difieren en acentos/caja/separadores salen o no
        # salen las dos, y las dos van declaradas.
        personales_detectadas = [
            variante
            for decision in decisiones_personales
            if decision["personal"]
            for variante in decision.get("variantes")
            or [decision["columna"]]]
        normas_personales = {
            decision["nombre_normalizado"]
            for decision in decisiones_personales
            if decision["personal"]}
        valores_personales: set[str] = set()
        # Valores declarados enseñables: exentos de la red
        # genérica de texto libre, el teléfono de la tienda
        # confirmado no se tapa ni incrustado en una nota.
        normas_ensenables = {
            decision["nombre_normalizado"]
            for decision in decisiones_personales
            if not decision["personal"]
            and decision["mando"] == "marca"}
        valores_ensenables: set[str] = set()
        # Sin columnas personales ni
        # enseñables no hay nada que sembrar y recorrer las
        # 100.000 filas normalizando cada clave era el cuello
        # de la foto; con normas, la norma se cachea por clave
        # distinta. Misma siembra cuando sí hay qué sembrar.
        if not incluir_personales and (
                normas_personales or normas_ensenables):
            normas_clave: dict[Any, str] = {}

            def _sembrar_valores(filas: Any) -> None:
                for fila in filas or []:
                    if not isinstance(fila, dict):
                        continue
                    for clave, valor in fila.items():
                        norma = normas_clave.get(clave)
                        if norma is None:
                            norma = normalizar_nombre_columna(clave)
                            normas_clave[clave] = norma
                        if norma not in normas_personales \
                                and norma not in normas_ensenables:
                            continue
                        if valor is None or not str(valor).strip():
                            continue
                        if norma in normas_personales:
                            valores_personales.add(
                                str(valor).strip())
                        elif norma in normas_ensenables:
                            valores_ensenables.add(
                                str(valor).strip())
            for salida_id in salida_ids:
                _sembrar_valores(
                    (finales.get(salida_id) or {}).get("filas"))
            for pieza in definicion_viva.get("piezas") or []:
                _sembrar_valores(
                    (pieza.get("datos") or {}).get("filas"))
            for detalle_enviado in detalles_enviados.values():
                _sembrar_valores(
                    (detalle_enviado.get("tabla") or {}).get("filas"))
        # Manual/banco sin columnas personales en la foto
        # Los valores
        # personales conocidos del proyecto entero también se
        # tapan en proyecto, panel, piezas y título, y sus
        # columnas se declaran ocultadas o incluidas como las
        # del panel. Arranque y mixto no cambian.
        es_manual_banco = self._es_panel_manual_banco(
            definicion_viva)
        if es_manual_banco:
            columnas_proyecto, valores_proyecto = \
                self._personales_conocidos_proyecto(
                    proyecto_id, definicion_viva, finales=finales)
            for columna in columnas_proyecto:
                if columna not in personales_detectadas:
                    personales_detectadas.append(columna)
                    normas_personales.add(
                        normalizar_nombre_columna(columna))
            for decision in resolver_personales(
                    columnas_proyecto, marcas_proyecto):
                previa = next(
                    (d for d in decisiones_personales
                     if d["nombre_normalizado"]
                     == decision["nombre_normalizado"]), None)
                if previa is None:
                    decisiones_personales.append(decision)
                else:
                    # Variantes conocidas del proyecto que el
                    # panel no enseñaba: también se nombran.
                    for variante in decision.get("variantes") or []:
                        if variante not in previa["variantes"]:
                            previa["variantes"].append(variante)
            if not incluir_personales:
                for valores in valores_proyecto.values():
                    valores_personales.update(valores)
        # Las cifras: mismo productor y mismo recorte que pantalla,
        # con el cruce aplicado también a su pieza origen.
        panel_foto = {"definicion": self._definicion_para_exportar(
            definicion_viva)}
        self._rellenar_piezas_arranque(
            [panel_foto], proyecto_id, finales=finales, perfiles=perfiles)
        contextos_por_salida = {}
        for salida_id in salida_ids:
            _perfil, contexto = self._perfil_contexto_salida(
                arranque, salida_id)
            if contexto:
                contextos_por_salida[salida_id] = contexto
        # Las piezas enviadas (cifra, reparto, serie y
        # tabla exacta del enviado; tipo elegido de la vista) se congelan
        # desde el resultado vigente con la misma cuenta que la
        # pantalla; el indicador en caliente va congelado y
        # declarado, y una vista que ya no encaja entra como
        # aviso en su hueco.
        piezas_foto = []
        num_arranque = 0
        for pieza in panel_foto["definicion"].get("piezas") or []:
            receta = (pieza.get("opciones") or {}).get("arranque") or {}
            receta_vista = (pieza.get("opciones") or {}).get("vista") or {}
            receta_enviado = (pieza.get("opciones") or {}).get("enviado") or {}
            datos_crudos = pieza.get("datos") or {}
            if receta_enviado and not receta_vista:
                detalle_enviado = detalles_enviados.get(
                    pieza.get("informe_id"))
                if detalle_enviado is None:
                    datos_crudos = {
                        "aviso": True,
                        "texto": "Esta pieza apuntaba a un resultado "
                                 "que ya no está en el proyecto: no "
                                 "hay cifra que congelar."}
                else:
                    datos_crudos = vista_enviado(
                        detalle_enviado, receta_enviado,
                        panel_foto["definicion"].get("filtros"))
            if receta_vista:
                detalle_vista = detalles_enviados.get(
                    pieza.get("informe_id"))
                if detalle_vista is None:
                    datos_crudos = {
                        "aviso": True,
                        "texto": "Esta pieza apuntaba a un resultado "
                                 "que ya no está en el proyecto: no "
                                 "hay cifra que congelar."}
                else:
                    try:
                        datos_crudos = vista_elegida(
                            detalle_vista, receta_vista,
                            panel_foto["definicion"].get("filtros"))
                    except ValueError as error:
                        datos_crudos = {"aviso": True, "texto": str(error)}
                    else:
                        if receta_vista.get("vista") == "grafico":
                            datos_crudos = {
                                **datos_crudos,
                                # La forma elegida en Editar pieza
                                # viaja: línea concluye como línea
                                # y reparto/tarta como tarta
                                # completa, no barras ni anillo.
                                "tipo_grafico": {
                                    "barras": "barras",
                                    "columnas": "barras",
                                    "linea": "linea",
                                    "reparto": "tarta",
                                    "tarta": "tarta",
                                    "rosquilla": "rosquilla",
                                }.get(receta_vista.get("forma"),
                                      "barras"),
                                "puntos": [
                                    {"x": par["etiqueta"],
                                     "y": par["valor"],
                                     "serie": None,
                                     "extras": (
                                         {"porcentaje":
                                          par["porcentaje"]}
                                         if "porcentaje" in par
                                         else {})}
                                    for par in datos_crudos.get("pares") or []],
                                "extras": {
                                    "formato_y": datos_crudos.get("formato")},
                            }
                        if receta_vista.get("vista") == "indicador":
                            datos_crudos = {
                                **datos_crudos,
                                "etiqueta": (
                                    str(datos_crudos.get("columna_valor") or "")
                                    + " · indicador en caliente congelado "
                                      "al exportar: es la cifra de este "
                                      "archivo y no se refresca."),
                                "congelado": True,
                            }
            datos, acotado = self._acotar_listas_exportacion(
                _jsonable_foto(datos_crudos))
            nivel_visto = self._nivel_visto_mapa(
                niveles_mapa, pieza["id"], datos)
            if nivel_visto is not None:
                datos.setdefault("extras", {}).setdefault(
                    "geo", {})["nivel_visto"] = nivel_visto
            if receta.get("rol"):
                num_arranque += 1
                contexto_pieza = contextos_por_salida.get(
                    receta.get("salida_id"))
                procedencia_pieza = (
                    contexto_pieza.get("procedencia")
                    if contexto_pieza else
                    "La salida de la que salía esta pieza ya no "
                    "está en el proyecto.")
                origen_pieza = (
                    contexto_pieza.get("que_se_mira")
                    if contexto_pieza else None)
            else:
                # Pieza enviada desde el banco: su procedencia
                # real (pieza y fuentes con su llegada, como la
                # línea «Origen» de pantalla) va impresa en el
                # archivo, no solo la frase genérica. Pasa por
                # el mismo tapado de personales que el resto de
                # la foto, al final.
                detalle_pieza = detalles_enviados.get(
                    pieza.get("informe_id")) or {}
                partes_procedencia = []
                if detalle_pieza.get("procedencia_texto"):
                    partes_procedencia.append(
                        str(detalle_pieza["procedencia_texto"]))
                fuentes_pieza = [
                    fuente for fuente in
                    detalle_pieza.get("origen") or []
                    if isinstance(fuente, dict)
                    and fuente.get("nombre")]
                if fuentes_pieza:
                    descripciones = []
                    for fuente in fuentes_pieza:
                        llegada = self._momento_madrid_desde_iso(
                            fuente.get("llegada_en"))
                        descripciones.append(
                            f"«{fuente['nombre']}»"
                            + (f" (traído el {llegada})"
                               if llegada else " (aún sin cargar)"))
                    partes_procedencia.append(
                        "Fuentes de esta pieza: "
                        + ", ".join(descripciones) + ".")
                partes_procedencia.append(
                    (pieza.get("opciones") or {}).get("procedencia")
                    or "Se congela el agregado que enseñaba, tal "
                       "como lo calculó su productor; el recorte "
                       "del panel no la recorta.")
                procedencia_pieza = " ".join(partes_procedencia)
                origen_pieza = None
            aviso_pieza = None
            if datos.get("aviso") or datos.get("sin_datos"):
                aviso_pieza = (
                    datos.get("texto") or datos.get("resumen")
                    or "Esta pieza no tiene cifra que congelar.")
            piezas_foto.append({
                "id": pieza["id"],
                "titulo": pieza.get("titulo"),
                "tipo": pieza.get("tipo"),
                "posicion": _jsonable_foto(pieza.get("posicion")),
                "rol": receta.get("rol"),
                "receta": {
                    "rol": receta.get("rol"),
                    "medida": receta.get("medida"),
                    "columna": receta.get("columna"),
                    "agregacion": receta.get("agregacion"),
                    "subtipo": receta.get("subtipo"),
                },
                "salida": origen_pieza,
                "procedencia": procedencia_pieza,
                "datos": datos,
                # La cifra sale de los datos ya resueltos (enviadas
                # nacen con datos {} en la definición).
                "cifra": self._cifra_pieza_foto(
                    {**pieza, "datos": datos}),
                "aviso_en_su_hueco": aviso_pieza,
                "declaracion": (
                    "Serie o detalle acotados en la foto "
                    f"({_MAX_ELEMENTOS_AGREGADO_FOTO} elementos por "
                    "lista, y los puntos de gráfico hasta la "
                    f"muestra declarada de {PUNTOS_MUESTRA_GRAFICO}); "
                    "el resto no viaja y se declara aquí."
                    if acotado else None),
            })
        # Nombres ausentes de la dimensión restringida:
        # el resumen de pantalla nombra las categorías sin datos
        # con el filtro puesto; en el archivo eso enseñaría la
        # lista de los demás clientes aunque sin importes. Se
        # cuentan, no se nombran, en resumen y extras.
        columnas_restringidas = {
            filtro.get("columna")
            for filtro in interaccion.get("filtros_extra") or []
            if filtro.get("origen") in ("cruce", "categoria")
            and filtro.get("columna")}
        if columnas_restringidas:
            for pieza_foto in piezas_foto:
                if (pieza_foto.get("receta") or {}).get(
                        "columna") not in columnas_restringidas:
                    continue
                datos_foto = pieza_foto.get("datos") or {}
                extras_foto = datos_foto.get("extras") or {}
                ausentes = extras_foto.get("categorias_sin_datos")
                if not ausentes:
                    continue
                cuenta = (
                    f"{len(ausentes)} categorías más sin datos "
                    "con el filtro puesto."
                    if len(ausentes) != 1 else
                    "1 categoría más sin datos con el filtro puesto.")

                def _sin_nombres(
                        texto: Any, ausentes: Any = ausentes,
                        cuenta: str = cuenta) -> Any:
                    if not isinstance(texto, str):
                        return texto
                    for nombre_ausente in ausentes:
                        texto = texto.replace(
                            str(nombre_ausente), "•••")
                    # La frase entera se sustituye por la cuenta:
                    # ni nombres ni marcadores en el archivo.
                    texto = re.sub(
                        r"[^.]*•••[^.]*sin datos con el filtro "
                        r"puesto\.", cuenta, texto)
                    return texto.replace("•••", "otras categorías")

                datos_foto["resumen"] = _sin_nombres(
                    datos_foto.get("resumen"))
                if extras_foto.get("resumen_corto"):
                    extras_foto["resumen_corto"] = _sin_nombres(
                        extras_foto["resumen_corto"])
                datos_foto["avisos"] = [
                    _sin_nombres(aviso)
                    for aviso in datos_foto.get("avisos") or []]
                extras_foto.pop("categorias_sin_datos", None)
        # Detalle con total y muestra declarados, por el
        # mismo camino que bajar al detalle en pantalla.
        detalle_foto: dict = {
            "total_filas": None, "mostradas": 0, "filas": [],
            "columnas": [], "acotado": False, "total_salida": None,
            "filas_fuera_del_recorte": None,
            "declaracion": (
                "Panel manual o de banco: no hay recorte único ni "
                "detalle único que congelar; cada pieza lleva su "
                "procedencia y su agregado tal como se veía."),
        }
        pieza_detalle = next(
            (p for p in definicion_viva.get("piezas") or []
             if ((p.get("opciones") or {}).get("arranque") or {}).get(
                 "rol") == "detalle"), None) or next(
            (p for p in definicion_viva.get("piezas") or []
             if str(((p.get("opciones") or {}).get("arranque")
                     or {}).get("rol") or "").startswith("indicador")),
            None)
        piezas_vivas = definicion_viva.get("piezas") or []
        pieza_enviada_unica = (
            piezas_vivas[0] if len(piezas_vivas) == 1 and (
                (piezas_vivas[0].get("opciones") or {}).get("vista")
                or (piezas_vivas[0].get("opciones") or {}).get("enviado"))
            and piezas_vivas[0].get("informe_id") else None)
        if pieza_detalle is None and pieza_enviada_unica is not None:
            # compartir/exportar cada resultado: acotado a una
            # pieza enviada, la tabla de datos es la tabla exacta
            # de ese resultado tal cual salió de Salida, sin fila
            # añadida ni total automático.
            detalle_enviado = detalles_enviados.get(
                pieza_enviada_unica.get("informe_id")) or {}
            tabla_enviada = detalle_enviado.get("tabla") or {}
            filas_enviadas = [
                dict(fila) for fila in tabla_enviada.get("filas") or []
                if isinstance(fila, dict)]
            columnas_enviadas = [
                dict(columna) if isinstance(columna, dict)
                else {"nombre": columna}
                for columna in tabla_enviada.get("columnas") or []]
            receta_enviada = (
                (pieza_enviada_unica.get("opciones") or {}).get("vista")
                or (pieza_enviada_unica.get("opciones") or {}).get("enviado")
                or {})
            medida_enviada = receta_enviada.get("columna_valor")
            suma_enviada = None
            if medida_enviada:
                valores = [
                    fila.get(medida_enviada) for fila in filas_enviadas
                    if isinstance(fila.get(medida_enviada), int | float)
                    and not isinstance(fila.get(medida_enviada), bool)]
                if valores:
                    suma_enviada = sum(valores)
            detalle_foto = {
                "pieza_id": pieza_enviada_unica["id"],
                "titulo": pieza_enviada_unica.get("titulo"),
                "columnas": columnas_enviadas,
                "filas": _jsonable_foto(filas_enviadas[:100]),
                "filas_datos": _jsonable_foto(
                    filas_enviadas[:LIMITE_FILAS_DATOS]),
                "tabla_exacta": True,
                "total_filas": len(filas_enviadas),
                "mostradas": min(len(filas_enviadas), 100),
                "limite_muestra": 100,
                "acotado": len(filas_enviadas) > 100,
                "total_salida": len(filas_enviadas),
                "filas_guardadas": len(filas_enviadas),
                "filas_fuera_del_recorte": 0,
                "medida": medida_enviada,
                "medida_llana": medida_enviada,
                "suma_medida": suma_enviada,
                "agregacion": "suma",
                "formato": receta_enviada.get("formato"),
                "completo": True,
                "declaracion": (
                    "Tabla exacta de este resultado tal cual salió "
                    "de Salida, sin fila añadida ni total "
                    "automático: "
                    f"{_miles(len(filas_enviadas))} filas."),
            }
        if pieza_detalle is not None:
            try:
                detalle = self.detalle_interaccion_dashboard(
                    proyecto_id,
                    self._definicion_para_exportar(definicion_viva),
                    pieza_detalle["id"])
            except ValueError as error:
                detalle_foto = {
                    "total_filas": None, "mostradas": 0, "filas": [],
                    "columnas": [], "acotado": False,
                    "total_salida": None,
                    "filas_fuera_del_recorte": None,
                    "declaracion": (
                        "Sin detalle que congelar: "
                        + str(error)),
                }
            else:
                total = detalle["total_filas"]
                mostradas = detalle["mostradas"]
                completo = bool(detalle.get("completo"))
                # Total real de la salida, no solo el del recorte
                # Con 60.000 filas y
                # 10.000 en el periodo, declarar «100 de 10000» sin
                # el acotado ni el total real contradecía la
                # salida declarada en la procedencia.
                receta_detalle = (
                    (pieza_detalle.get("opciones") or {}).get(
                        "arranque") or {})
                salida_detalle = finales.get(
                    receta_detalle.get("salida_id")) or {}
                total_salida = int(
                    detalle.get("total_salida")
                    or salida_detalle.get("num_filas")
                    or len(salida_detalle.get("filas") or [])
                    or total)
                filas_guardadas = int(
                    detalle.get("filas_guardadas")
                    if detalle.get("filas_guardadas") is not None
                    else len(salida_detalle.get("filas") or []))
                acotado = mostradas < total or not completo
                fuera = (
                    max(total_salida - total, 0) if completo else None)
                if not completo:
                    declaracion_detalle = (
                        f"El detalle lleva {_miles(mostradas)} de "
                        f"{_miles(total)} filas del recorte calculado "
                        "sobre lo guardado (muestra declarada: no es "
                        "el todo; acotada al límite de 100 filas de "
                        "la foto). De la salida solo se guarda una "
                        f"muestra de {_miles(filas_guardadas)} filas "
                        f"de {_miles(total_salida)} filas reales: el "
                        "total real del recorte no se finge. La suma "
                        "de la medida es la de la muestra filtrada "
                        f"guardada ({_miles(total)} filas de la "
                        "muestra), no la suma del recorte entero.")
                elif mostradas < total:
                    declaracion_detalle = (
                        f"El detalle lleva {_miles(mostradas)} de "
                        f"{_miles(total)} filas del recorte (muestra "
                        "declarada: no es el todo; acotada al límite "
                        "de 100 filas de la foto). La salida entera "
                        f"tiene {_miles(total_salida)} filas"
                        + (f"; el recorte puesto deja fuera "
                           f"{_miles(fuera)}." if fuera else ".")
                        + " La suma de la medida se calcula sobre "
                        f"todas las {_miles(total)} filas filtradas, "
                        "no solo sobre la muestra, y cuadra con el "
                        "indicador.")
                else:
                    declaracion_detalle = (
                        f"El detalle lleva {_miles(mostradas)} de "
                        f"{_miles(total)} filas del recorte (todas "
                        "las del recorte). La salida entera tiene "
                        f"{_miles(total_salida)} filas"
                        + (f"; el recorte puesto deja fuera "
                           f"{_miles(fuera)}." if fuera else ".")
                        + " La suma de la medida se calcula sobre "
                        f"todas las {_miles(total)} filas filtradas "
                        "y cuadra con el indicador.")
                detalle_foto = {
                    "pieza_id": detalle.get("pieza_id"),
                    "titulo": detalle.get("titulo"),
                    "columnas": detalle.get("columnas") or [],
                    "filas": _jsonable_foto(detalle.get("filas") or []),
                    "total_filas": total,
                    "mostradas": mostradas,
                    "limite_muestra": 100,
                    "acotado": acotado,
                    "total_salida": total_salida,
                    "filas_guardadas": filas_guardadas,
                    "filas_fuera_del_recorte": fuera,
                    "medida": detalle.get("medida"),
                    "medida_llana": detalle.get("medida_llana"),
                    "suma_medida": detalle.get("suma_medida"),
                    "agregacion": detalle.get("agregacion"),
                    "formato": detalle.get("formato"),
                    "completo": detalle.get("completo"),
                    "declaracion": declaracion_detalle,
                }
        # Recorte declarado entero y en llano, con la
        # comparación detallada y no solo su modo.
        recorte = self._filtros_declarados_foto(
            definicion_viva, interaccion, periodo_etiqueta)
        comparacion = interaccion.get("comparacion")
        if comparacion:
            recorte = [
                linea for linea in recorte
                if not linea.startswith("Comparación puesta: modo")]
            if comparacion.get("modo") == "objetivo":
                recorte.append(
                    "Comparación puesta: contra el objetivo "
                    f"{comparacion.get('objetivo')}")
            elif comparacion.get("modo") == "categoria":
                recorte.append(
                    "Comparación puesta: contra otra categoría, "
                    f"{comparacion.get('columna')} = "
                    f"{comparacion.get('valor')}"
                    + (" (la cifra es la elegida)"
                       if comparacion.get("elegida") else
                       " (la cifra es el resto)"))
        # Cruce en el archivo: también su pieza origen
        # sale filtrada, sin los demás valores; en pantalla esa
        # pieza enseña el reparto completo y eso no viaja. Las
        # piezas manuales/de banco no se recalculan: se declara.
        cruce_foto = interaccion.get("cruce")
        if cruce_foto:
            columna_cruce = str(
                cruce_foto.get("columna") or "").replace("_", " ")
            valor_cruce = cruce_foto.get("etiqueta") or (
                ", ".join(str(v) for v in
                          cruce_foto.get("valores") or [])
                or cruce_foto.get("valor"))
            recorte.append(
                "En este archivo el cruce "
                f"«{columna_cruce} = {valor_cruce}»"
                + (" (el resto)" if cruce_foto.get("excluir") else "")
                + " filtra también la pieza de la que nace: sale "
                "solo con ese valor, sin los demás.")
            if any(
                    not ((pieza.get("opciones") or {}).get(
                        "arranque") or {}).get("rol")
                    for pieza in definicion_viva.get("piezas") or []):
                recorte.append(
                    "Ojo: las piezas manuales o de banco no se "
                    "recortan con el cruce: salen tal como se ven, "
                    "con todos sus valores.")
        
        # ambas cifras, fecha de la foto y los dos recortes, sin
        # restar recortes distintos como si fueran el mismo.
        comparacion_foto = None
        if foto_comparada is not None:
            procedencia_foto = foto_comparada.get("procedencia") or {}
            interaccion_foto = procedencia_foto.get("interaccion") or {}
            recorte_distinto = self._recorte_foto(
                interaccion_foto) != self._recorte_foto(interaccion)
            agregados_foto = {
                a["id"]: a for a in foto_comparada.get("agregados") or []}
            filas_comparacion = []
            for pieza in panel_foto["definicion"].get("piezas") or []:
                receta = (pieza.get("opciones") or {}).get(
                    "arranque") or {}
                agregado = agregados_foto.get(pieza["id"])
                cifra_hoy = self._cifra_pieza_foto(pieza)
                fila = {
                    "pieza_id": pieza["id"],
                    "titulo": pieza.get("titulo"),
                    "hoy": {"cifra": cifra_hoy,
                            "periodo": periodo_etiqueta},
                    "foto": None,
                    "diferencia": None,
                    "declaracion": None,
                }
                if agregado is None:
                    fila["declaracion"] = (
                        "Pieza añadida después de la foto: no tiene "
                        "pareja en la foto y no se inventa su cifra "
                        "de entonces.")
                    filas_comparacion.append(fila)
                    continue
                fila["foto"] = {
                    "cifra": agregado.get("cifra"),
                    "periodo": foto_comparada["periodo_etiqueta"],
                    "tomada_texto": self._momento_madrid_texto(
                        foto_comparada["tomada_en"]),
                }
                receta_foto = agregado.get("receta") or {}
                receta_viva = {
                    "rol": receta.get("rol"),
                    "medida": receta.get("medida"),
                    "columna": receta.get("columna"),
                    "agregacion": receta.get("agregacion"),
                }
                if receta_foto != receta_viva:
                    fila["declaracion"] = (
                        "La receta de esta pieza cambió desde la "
                        "foto: se enseñan las dos cifras fechadas, "
                        "pero no se restan como si fueran la misma.")
                elif recorte_distinto:
                    fila["declaracion"] = (
                        "Las cifras no son del mismo recorte "
                        "(filtros o cruce distintos entre la foto y "
                        "hoy): se enseñan fechadas y no se restan "
                        "como si lo fueran.")
                elif cifra_hoy and agregado.get("cifra"):
                    diferencia = cifra_hoy["valor"] \
                        - agregado["cifra"]["valor"]
                    decimales = int(cifra_hoy.get("decimales") or 0)
                    texto = ("+" if diferencia > 0 else "") \
                        + _numero_llano_foto(diferencia, decimales)
                    if cifra_hoy.get("moneda") == "EUR":
                        texto += " €"
                    elif cifra_hoy.get("formato") == "porcentaje":
                        texto += " %"
                    fila["diferencia"] = {
                        "valor": diferencia, "texto": texto}
                else:
                    fila["declaracion"] = (
                        "Esta pieza no tiene una cifra única "
                        "comparable: se enseñan las dos verdades "
                        "fechadas sin restar lo que no es una sola "
                        "cifra.")
                filas_comparacion.append(fila)
            recorte.append(
                "Comparación puesta: contra la foto histórica de "
                + self._momento_madrid_texto(
                    foto_comparada["tomada_en"])
                + f" ({foto_comparada['periodo_etiqueta']})")
            comparacion_foto = {
                "foto_tomada_en": foto_comparada["tomada_en"].isoformat(),
                "foto_tomada_texto": self._momento_madrid_texto(
                    foto_comparada["tomada_en"]),
                "foto_periodo": foto_comparada["periodo_etiqueta"],
                "recorte_foto": procedencia_foto.get(
                    "filtros_declarados") or [],
                "recorte_vivo": list(recorte),
                "recorte_distinto": recorte_distinto,
                "declaracion": (
                    "Comparación contra la foto de "
                    + self._momento_madrid_texto(
                        foto_comparada["tomada_en"])
                    + f" ({foto_comparada['periodo_etiqueta']}): "
                    "ambas cifras y los dos recortes van declarados; "
                    "recortes distintos no se restan como si fueran "
                    "el mismo."),
                "filas": filas_comparacion,
            }
        total_piezas = len(piezas_foto)
        if num_arranque == total_piezas:
            tipo_panel = "arranque"
            declaracion_alcance = (
                "Panel de arranque: un solo recorte declarado para "
                "todo el panel.")
        elif num_arranque == 0:
            tipo_panel = "manual_banco"
            declaracion_alcance = (
                "Panel manual o de banco: no hay recorte único; "
                "cada pieza declara su procedencia y se congela "
                "tal como se veía.")
        else:
            tipo_panel = "mixto"
            declaracion_alcance = (
                "Panel mixto: las piezas de arranque siguen el "
                "recorte declarado; las manuales o de banco "
                "declaran su procedencia y no las recorta.")
        exportada_en = self._ahora()
        # Declaración manual/banco: las columnas listadas son
        # las conocidas del proyecto entero y lo que se tapa o
        # se deja salir con inclusión confirmada incluye los
        # nombres y el título, no solo las piezas.
        sufijo_manual = (
            " En este panel manual o de banco también cuentan "
            "los valores personales conocidos del proyecto "
            "entero (salidas, fuentes, paneles y banco) en el "
            "nombre del proyecto, el del panel, las piezas y "
            "el título, aunque la pieza no enseñe esas "
            "columnas."
            if es_manual_banco and personales_detectadas else "")
        # Declaracion por columna de que mando: marca
        # confirmada, deteccion sin confirmar o marca corrupta;
        # y marcas sin columna en este panel.
        detalle_personales = []
        for decision in decisiones_personales:
            if not decision["personal"] \
                    and decision["mando"] == "deteccion":
                continue
            # Una entrada por variante visible y declaración
            # fiel a la detección: «parecía personal» solo si
            # la detección lo habría tapado.
            for variante in decision.get("variantes") \
                    or [decision["columna"]]:
                aviso_variante = decision["aviso"]
                if aviso_variante and variante != decision["columna"]:
                    aviso_variante = aviso_variante.replace(
                        f"«{decision['columna']}»", f"«{variante}»", 1)
                detalle_personales.append({
                    "columna": variante,
                    "personal": decision["personal"],
                    "mando": decision["mando"],
                    "estado_marca": decision["estado_marca"],
                    "origen": decision["origen"],
                    "fecha": decision["fecha"],
                    "detectada": decision["detectada"],
                    "renombrada_desde": decision.get(
                        "renombrada_desde"),
                    "declaracion": (
                        aviso_variante
                        if decision["mando"] == "marca_corrupta"
                        else f"«{variante}» "
                        + ("se oculta porque lo confirmaste "
                           "(marca personal)."
                           if decision["personal"]
                           and decision["mando"] == "marca"
                           else "se oculta por detección de nombre "
                           "conocido, sin confirmar todavía."
                           if decision["personal"]
                           else "se puede enseñar porque lo "
                           "confirmaste, aunque su nombre parecía "
                           "personal."
                           if decision["detectada"]
                           else "se puede enseñar porque lo "
                           "confirmaste; su nombre no es de los "
                           "personales conocidos.")
                        + (f" La marca sigue al renombre desde "
                           f"«{decision['renombrada_desde']}»."
                           if decision.get("renombrada_desde")
                           else "")),
                })
        ensenadas_por_marca = [
            variante
            for decision in decisiones_personales
            if not decision["personal"]
            and decision["mando"] == "marca"
            for variante in decision.get("variantes")
            or [decision["columna"]]]
        # «cliente» puede traer
        # particulares o empresas; no se oculta por defecto, pero
        # se declara candidata para marcar antes de entregar.
        candidatas_personales = [
            {
                "columna": variante,
                "declaracion": (
                    f"«{variante}» es candidata a personal: puede "
                    "traer particulares con nombre y apellidos, o "
                    "empresas. Todavía sale tal cual porque nadie "
                    "lo ha confirmado; si trae particulares, "
                    "márcala como personal en Protección y se "
                    "ocultará al exportar y compartir."),
            }
            for decision in decisiones_personales
            if decision["nombre_normalizado"] in ("cliente", "clientes")
            and not decision["personal"]
            and decision["mando"] == "deteccion"
            for variante in decision.get("variantes")
            or [decision["columna"]]]
        # Marcas efectivas, como el listado: la seguida por
        # renombre presente no deja a la original como «sin
        # columna» con un aviso contradictorio.
        marcas_sueltas = marcas_sin_columna(
            nombres_columnas
            + [variante for d in decisiones_personales
               for variante in d.get("variantes")
               or [d["columna"]]],
            marcas_proyecto)
        avisos_marcas = [
            decision["aviso"] for decision in decisiones_personales
            if decision["aviso"]] + [
            suelta["aviso"] for suelta in marcas_sueltas]
        foto = {
            "tipo": "foto_exportacion_panel",
            "version_esquema": 1,
            "proyecto": {"nombre": proyecto.nombre},
            "panel": {"nombre": panel["nombre"]},
            "exportada_en": exportada_en.isoformat(),
            "exportada_texto": self._momento_madrid_texto(exportada_en),
            "zona": "Europe/Madrid",
            "alcance": {
                "tipo_panel": tipo_panel,
                "declaracion": declaracion_alcance,
            },
            "contexto": {
                "que_se_mira": (
                    contexto_principal.get("que_se_mira")
                    if contexto_principal else panel["nombre"]),
                "periodo": periodo_etiqueta,
                "recorte_declarado": recorte,
                "interaccion": _jsonable_foto({
                    "seleccion_periodo": interaccion["seleccion_periodo"],
                    "filtros_extra": interaccion["filtros_extra"],
                    "cruce": interaccion["cruce"],
                    "comparacion": interaccion["comparacion"],
                }),
            },
            "piezas": piezas_foto,
            "detalle": detalle_foto,
            "salidas": salidas_procedencia,
            "avisos_datos": avisos_datos,
            "datos_viejos_confirmados": bool(
                avisos_datos and confirmar_datos_viejos),
            "comparacion_foto": comparacion_foto,
            "personales": {
                "ocultadas": ([] if incluir_personales
                              else personales_detectadas),
                "incluidas": (personales_detectadas
                              if incluir_personales else []),
                "detalle_por_columna": detalle_personales,
                "ensenadas_por_marca": ensenadas_por_marca,
                "candidatas": candidatas_personales,
                "marcas_sin_columna": marcas_sueltas,
                "avisos_marcas": avisos_marcas,
                "criterio": (
                    "La marca de personales confirmada por la "
                    "persona, por proyecto y nombre de columna, "
                    "manda sobre la detección en los dos "
                    "sentidos. Sin marca, detección por nombres "
                    "conocidos declarados "
                    "(dni/nie/pasaporte, correo/email, "
                    "teléfono/móvil, iban/tarjeta, "
                    "nombre/apellidos de persona, dirección, "
                    "nacimiento y equivalentes en llano), ocultos "
                    "por defecto; incluirlos exige pedirlo "
                    "expresamente. Un teléfono o un correo escrito "
                    "dentro de un texto libre se tapa siempre, "
                    "aunque esa columna no esté marcada, salvo los "
                    "valores declarados enseñables. Un nombre raro "
                    "sin marca puede "
                    "no caer en la detección: confírmalo como "
                    "personal o revísalo antes de entregar el "
                    "documento."
                    + sufijo_manual),
                "declaracion": (
                    "Columnas personales incluidas porque se pidió "
                    "expresamente: "
                    + ", ".join(personales_detectadas) + "."
                    + sufijo_manual
                    if incluir_personales and personales_detectadas
                    else "Columnas personales ocultadas: "
                    + (", ".join(personales_detectadas)
                       if personales_detectadas else "ninguna")
                    + ". Sus valores no viajan en la foto."
                    + (" Se pueden enseñar por marca confirmada: "
                       + ", ".join(ensenadas_por_marca) + "."
                       if ensenadas_por_marca else "")
                    + (" Candidatas a personal sin confirmar, que "
                       "salen tal cual: "
                       + ", ".join(c["columna"] for c in
                                   candidatas_personales)
                       + " (pueden traer particulares; márcalas "
                       "en Protección si es así)."
                       if candidatas_personales else "")
                    + sufijo_manual),
            },
            "limites": {
                # Misma declaración de límites que Ayuda y
                # el aviso en contexto (una sola fuente de verdad).
                **declaracion_limites(),
                "salida_limite": interaccion.get("salida_limite"),
                "detalle_muestra_maxima": 100,
                "elementos_maximos_por_lista":
                    _MAX_ELEMENTOS_AGREGADO_FOTO,
                "declaracion": (
                    "El detalle va acotado a 100 filas y declara "
                    "su total del recorte, el total real de la "
                    "salida y las filas que el recorte deja fuera; "
                    "las series o listas largas se acotan a "
                    f"{_MAX_ELEMENTOS_AGREGADO_FOTO} elementos por "
                    "lista y la pieza lo declara en su hueco. "
                    "Nunca se finge que la muestra es el todo. "
                    + declaracion_limites()["texto"]),
            },
            "declaracion_archivo_local": (
                "Foto para archivo local: no contiene enlaces del "
                "programa ni exige conectarse a ETLMaster para "
                "entenderse; nadie se conecta a tu programa."),
        }
        # Sin valores de personales ocultas en ninguna pieza:
        # los pares numéricos de la que agrupa o muestra una no
        # son clave ni texto y la red siguiente no los tapaba;
        # entra la declaración sin valores en su hueco.
        foto = foto_sin_valores_personales_ocultos(foto)
        if not incluir_personales:
            # También sin columnas personales: la red de texto
            # libre tapa el teléfono/correo incrustado en
            # una nota aunque nada más se oculte.
            foto = ocultar_valores_personales(
                foto, personales_detectadas, valores_personales,
                red_libre=True,
                valores_ensenables=valores_ensenables)
            # La lista de ocultadas nombra las columnas (eso sí se
            # declara); la ocultación no debe comérsela, ni el
            # detalle de qué mandó por columna.
            foto["personales"]["ocultadas"] = personales_detectadas
            foto["personales"]["detalle_por_columna"] = \
                detalle_personales
            foto["personales"]["ensenadas_por_marca"] = \
                ensenadas_por_marca
            foto["personales"]["candidatas"] = candidatas_personales
            foto["personales"]["marcas_sin_columna"] = marcas_sueltas
            foto["personales"]["avisos_marcas"] = avisos_marcas
        # Contenido con forma de URL = dato inerte que viaja como
        # texto; procedencia, nombres y declaraciones
        # siguen sin URLs ni rutas, y las rutas se omiten en todo.
        return foto_sin_enlaces_ni_rutas(foto)
