"""Compartir un panel: preparar, declarar y registrar.

Antes de exportar se declara el recorte, la frescura y las
columnas personales que se ocultarán; compartir registra la
exportación completada.
"""

from collections.abc import Callable
from copy import deepcopy
from datetime import UTC, datetime
from typing import Any

from etlmaster.dashboard.exportacion import (
    LIMITE_FILAS_DATOS,
    TEXTO_PERSONAL_OCULTO,
    normalizar_nombre_columna,
    sin_enlaces_ni_rutas,
    tapar_valores_personales_en_texto,
)

from .comun import ExportacionCanceladaError, _miles, _nombre_ascii_seguro, _nombre_copia_congelada


class _ExportacionPanel:
    def preparar_exportacion_panel(
        self,
        proyecto_id: str,
        panel_id: str,
        definicion: Any = None,
        foto_comparada_id: str | None = None,
        niveles_mapa: Any = None,
        incluir_personales: bool = False,
    ) -> dict:
        """Qué incluiría la exportación, declarado para la ventana.

        La ventana de compartir debe decir antes de exportar el
        recorte puesto, la fuente y su frescura, los avisos de
        datos viejos y qué columnas personales se ocultarán.
        Preparar no exporta ni entrega documento ni cifras
        de piezas: compone la foto solo para declarar, y la
        exportación sigue exigiendo las confirmaciones en la
        ventana y en servidor. Preparar no registra nada: el
        registro solo apunta la exportación completada.
        Si la persona ya pidió incluir personales, lo preparado
        declara las incluidas como la foto que se descargará;
        el resto sale de la foto sin incluir, tapada:
        preparar declara, no entrega valores.
        """
        if not isinstance(incluir_personales, bool):
            raise ValueError(
                "Incluir personales tiene que venir como sí o no.")
        foto = self.componer_foto_exportacion(
            proyecto_id, panel_id, definicion=definicion,
            confirmar_datos_viejos=True, incluir_personales=False,
            foto_comparada_id=foto_comparada_id,
            niveles_mapa=niveles_mapa)
        personales = foto.get("personales")
        if incluir_personales:
            personales = self.componer_foto_exportacion(
                proyecto_id, panel_id, definicion=definicion,
                confirmar_datos_viejos=True,
                incluir_personales=True,
                foto_comparada_id=foto_comparada_id,
            niveles_mapa=niveles_mapa).get(
                    "personales")
        contexto = foto.get("contexto") or {}
        periodo = contexto.get("periodo")
        panel_nombre = (foto.get("panel") or {}).get("nombre") or "Panel"
        titulo = panel_nombre + (f" · {periodo}" if periodo else "")
        detalle = foto.get("detalle") or {}
        # Cruce: el gráfico origen va sin imagen porque
        # en pantalla enseña el reparto completo; se avisa antes.
        cruce_prep = (contexto.get("interaccion") or {}).get(
            "cruce") or {}
        pieza_origen = next(
            (p for p in foto.get("piezas") or []
             if p.get("id") == cruce_prep.get("pieza_id")), None)
        receta_origen = (pieza_origen or {}).get("receta") or {}
        grafico_cruce = (
            "El gráfico «"
            + str((pieza_origen or {}).get("titulo") or "del cruce")
            + "» irá sin imagen en PDF, PNG y HTML: en pantalla "
            "enseña el reparto completo sin el cruce puesto, y la "
            "imagen enseñaría los demás valores. En el archivo "
            "van sus cifras exactas ya filtradas al cruce, en la "
            "leyenda."
            if pieza_origen is not None
            and pieza_origen.get("tipo") == "grafico"
            and receta_origen.get("rol") != "geo"
            and receta_origen.get("subtipo") != "mapa"
            and (not receta_origen.get("columna")
                 or receta_origen.get("columna")
                 == cruce_prep.get("columna"))
            else None)
        return {
            "proyecto": foto.get("proyecto"),
            "panel": foto.get("panel"),
            "titulo_sugerido": titulo,
            "periodo": periodo,
            "recorte_declarado": contexto.get("recorte_declarado") or [],
            "alcance": foto.get("alcance"),
            "num_piezas": len(foto.get("piezas") or []),
            "salidas": [
                {
                    "salida": salida.get("salida"),
                    "periodo": salida.get("periodo"),
                    "frescura": salida.get("frescura"),
                    "ejecutado_texto": salida.get("ejecutado_texto"),
                    "llegada_texto": salida.get("llegada_texto"),
                    "estado_codigo": salida.get("estado_codigo"),
                    "estado_etiqueta": salida.get("estado_etiqueta"),
                    "fuentes": [
                        {
                            "nombre": fuente.get("nombre"),
                            "llegada_texto": fuente.get("llegada_texto"),
                            "sin_cargar": fuente.get("sin_cargar"),
                            "tarde": fuente.get("tarde"),
                        }
                        for fuente in salida.get("fuentes") or []
                    ],
                    "avisos": salida.get("avisos") or [],
                }
                for salida in foto.get("salidas") or []
            ],
            "avisos_datos": foto.get("avisos_datos") or [],
            "personales": personales,
            "detalle": {
                "total_filas": detalle.get("total_filas"),
                "mostradas": detalle.get("mostradas"),
                "declaracion": detalle.get("declaracion"),
            },
            "detalle_datos": self._detalle_datos_declarado(detalle),
            "comparacion_foto": (
                {"declaracion": foto["comparacion_foto"].get(
                    "declaracion")}
                if foto.get("comparacion_foto") else None),
            # compartir: qué verá la otra persona y qué queda
            # registrado, declarado desde servidor para que la
            # ventana no invente su propio texto de verdad.
            "compartir": {
                "que_vera": (
                    "Quien reciba el archivo verá exactamente "
                    "esta vista congelada, con el periodo, los "
                    "filtros, la procedencia y la frescura y la "
                    "fecha de exportación escritos dentro; no "
                    "cambia aunque los datos cambien después."),
                "archivo_local": (
                    "Es un archivo local para enviar a otra "
                    "persona: nadie se conecta a tu programa, "
                    "no hay enlace, ni servidor, ni cuenta."),
                "nombre": (
                    "El nombre del archivo llevará el proyecto, "
                    "el título que pongas y la fecha de "
                    "exportación, para que se entienda en una "
                    "carpeta de descargas ajena. Saldrá sin "
                    "acentos ni símbolos especiales, para que "
                    "la descarga conserve el nombre y la "
                    "extensión en cualquier navegador, y el "
                    "nombre previsto que ves en la ventana es "
                    "exactamente el nombre real del archivo."),
                "registro": (
                    "Al exportar quedará registrado en la "
                    "actividad del proyecto (formato, panel, "
                    "recorte y personales incluidos sí o no, "
                    "sin valores personales)."),
                "grafico_cruce": grafico_cruce,
            },
        }

    @staticmethod
    def _detalle_datos_declarado(detalle: dict) -> dict:
        """Qué saldría en Datos CSV/Excel, declarado para la ventana.

        Disponible solo si la
        foto trae detalle de una salida; filas que saldrían con el
        límite de 100.000, total del recorte, total real de la
        salida y si la salida es completa o solo muestra guardada.
        """
        total = detalle.get("total_filas")
        if total is None or not detalle.get("pieza_id"):
            return {
                "disponible": False,
                "motivo": (
                    detalle.get("declaracion")
                    or "Este panel no tiene un detalle único que "
                    "exportar en datos."),
                "limite": LIMITE_FILAS_DATOS,
                "declaracion": (
                    "Sin detalle único que exportar en CSV/Excel: "
                    + (detalle.get("declaracion") or "")
                    + " Exporta el PDF, la imagen PNG o el HTML, "
                    "que sí llevan el panel tal como se ve."),
            }
        salen = min(int(total), LIMITE_FILAS_DATOS)
        completo = detalle.get("completo")
        if salen < total:
            declaracion = (
                f"Detalle completo filtrado acotado al límite "
                f"declarado: saldrán {_miles(salen)} de "
                f"{_miles(total)} filas del recorte; quedan fuera "
                f"{_miles(total - salen)} por el límite de "
                f"{_miles(LIMITE_FILAS_DATOS)} filas, declarado "
                "también en el archivo. No se finge totalidad.")
        elif completo is False:
            declaracion = (
                f"Detalle filtrado sobre lo guardado: saldrán "
                f"las {_miles(salen)} filas filtradas guardadas "
                f"de {_miles(total)} del recorte calculado sobre "
                "la muestra guardada"
                + (f" (la salida real tiene "
                   f"{_miles(detalle['total_salida'])} filas)"
                   if detalle.get("total_salida") is not None
                   else "")
                + "; el total real del recorte no se finge y el "
                "archivo lo declara.")
        else:
            declaracion = (
                f"Detalle completo filtrado: saldrán las "
                f"{_miles(salen)} filas del recorte (todas, "
                f"dentro del límite declarado de "
                f"{_miles(LIMITE_FILAS_DATOS)} filas)"
                + (f"; la salida entera tiene "
                   f"{_miles(detalle['total_salida'])} filas"
                   if detalle.get("total_salida") is not None
                   else "")
                + ".")
        return {
            "disponible": True,
            "filas_que_saldran": salen,
            "total_filas": int(total),
            "total_salida": detalle.get("total_salida"),
            "completo": completo,
            "limite": LIMITE_FILAS_DATOS,
            "acotado_por_limite": salen < total,
            "declaracion": declaracion,
        }

    @staticmethod
    def _es_panel_manual_banco(definicion_viva: dict) -> bool:
        """¿Ninguna pieza sigue receta de arranque? (alcance foto).

        Es el mismo criterio con el que la foto declara
        ``manual_banco``: sin pieza de arranque no hay salida del
        panel de la que detectar personales, y un valor personal
        conocido del proyecto sembrado en proyecto/panel/título
        salía crudo.
        """
        piezas = definicion_viva.get("piezas") or []
        return bool(piezas) and not any(
            isinstance(pieza, dict)
            and ((pieza.get("opciones") or {}).get(
                "arranque") or {}).get("rol")
            for pieza in piezas)

    @staticmethod
    def _nombres_y_filas_conocidos(
            valor: Any, nombres: dict, filas: list) -> None:
        """Nombres de columna y filas de una estructura guardada.

        Recorre definiciones de panel, parámetros y resultados
        del banco e informes/flujo: claves que nombran columna
        (``columna``, ``medida``, ``columna_x/y``…), descriptores
        de ``columnas`` y filas de ``filas`` con sus claves. Solo
        recoge referencias; detectar y tapar es de quien llama.
        """
        if isinstance(valor, dict):
            for clave, dato in valor.items():
                if clave in (
                        "columna", "medida", "columna_x",
                        "columna_y", "columna_grupo",
                        "campo_medida", "campo_base") \
                        and isinstance(dato, str) and dato:
                    nombres.setdefault(dato)
                elif clave in ("agrupar", "columnas_grupo") \
                        and isinstance(dato, list | tuple):
                    for nombre in dato:
                        if isinstance(nombre, str) and nombre:
                            nombres.setdefault(nombre)
                elif clave == "columnas" \
                        and isinstance(dato, list | tuple):
                    for columna in dato:
                        if isinstance(columna, dict) \
                                and isinstance(
                                    columna.get("nombre"), str) \
                                and columna["nombre"]:
                            nombres.setdefault(columna["nombre"])
                        elif isinstance(columna, str) and columna:
                            nombres.setdefault(columna)
                elif clave == "filas" \
                        and isinstance(dato, list | tuple):
                    for fila in dato:
                        if isinstance(fila, dict):
                            filas.append(fila)
                            for nombre in fila:
                                if isinstance(nombre, str) \
                                        and nombre:
                                    nombres.setdefault(nombre)
                _ExportacionPanel._nombres_y_filas_conocidos(
                    dato, nombres, filas)
        elif isinstance(valor, list | tuple):
            for item in valor:
                _ExportacionPanel._nombres_y_filas_conocidos(
                    item, nombres, filas)

    def _personales_conocidos_proyecto(
        self,
        proyecto_id: str,
        definicion_viva: dict | None = None,
        finales: Any = None,
    ) -> tuple[list[str], dict[str, set[str]]]:
        """Columnas personales conocidas del proyecto y valores.

        En un panel manual/banco
        sin columnas personales en la foto, un valor personal
        conocido del proyecto sembrado en el título, el panel o
        el proyecto entero salía en nombre previsto/real, archivo
        y registro. La siembra es todo lo guardado del proyecto
        sin ejecutar nada: salidas finales enteras, fuentes con
        su última carga, definiciones de todos los paneles más
        la viva, resultados y piezas/componentes del banco,
        informes y parámetros del flujo como nombres. Misma red
        declarada de nombres conocidos; los valores solo tapan,
        nunca salen hacia foto, archivo ni registro.
        """
        nombres: dict[str, None] = {}
        filas: list[dict] = []

        def anadir_filas(candidatas: Any) -> None:
            for fila in candidatas or []:
                if isinstance(fila, dict):
                    filas.append(fila)
                    for nombre in fila:
                        if isinstance(nombre, str) and nombre:
                            nombres.setdefault(nombre)

        if finales is None:
            salidas = self._salidas_finales_para_arranque(
                proyecto_id)
        elif isinstance(finales, dict):
            salidas = list(finales.values())
        else:
            salidas = list(finales)
        for salida in salidas:
            if not isinstance(salida, dict):
                continue
            for columna in salida.get("columnas") or []:
                if isinstance(columna, dict) \
                        and isinstance(columna.get("nombre"), str) \
                        and columna["nombre"]:
                    nombres.setdefault(columna["nombre"])
                elif isinstance(columna, str) and columna:
                    nombres.setdefault(columna)
            anadir_filas(salida.get("filas"))
        for fuente in self.repo.listar_fuentes(proyecto_id):
            for columna in fuente.columnas or []:
                if columna.nombre:
                    nombres.setdefault(columna.nombre)
            ultima = self.repo.ultima_carga(fuente.id)
            if ultima is not None:
                anadir_filas(self.repo.filas_de_carga(ultima.id))
        definiciones = [
            panel.get("definicion")
            for panel in self.repo.listar_paneles_dashboard(
                proyecto_id)]
        if definicion_viva is not None:
            definiciones.append(definicion_viva)
        for definicion in definiciones:
            self._nombres_y_filas_conocidos(
                definicion, nombres, filas)
        piezas_banco, _cables = self.repo.cargar_banco(proyecto_id)
        for pieza in piezas_banco:
            self._nombres_y_filas_conocidos(
                pieza.parametros or {}, nombres, filas)
        for componente in self.repo.listar_componentes_banco(
                proyecto_id):
            self._nombres_y_filas_conocidos(
                componente.definicion, nombres, filas)
        for resultado in self.repo.listar_resultados_banco(
                proyecto_id):
            self._nombres_y_filas_conocidos(
                resultado.datos, nombres, filas)
        for informe in self.repo.listar_informes(proyecto_id):
            for nombre in informe.agrupar or ():
                if nombre:
                    nombres.setdefault(nombre)
            if informe.campo_medida:
                nombres.setdefault(informe.campo_medida)
            self._nombres_y_filas_conocidos(
                informe.parametros or {}, nombres, filas)
        nodos, _conexiones = self.repo.cargar_flujo(proyecto_id)
        for nodo in nodos:
            self._nombres_y_filas_conocidos(
                nodo.parametros or {}, nombres, filas)
        # Marca confirmada manda sobre la detección también en la
        # siembra del proyecto entero; valores casados por
        # nombre normalizado, como la marca.
        efectivas = self._columnas_personales_efectivas(
            proyecto_id, list(nombres))
        columnas = [nombre for nombre in nombres
                    if nombre in efectivas]
        por_normalizado = {
            normalizar_nombre_columna(columna): columna
            for columna in columnas}
        valores: dict[str, set[str]] = {
            columna: set() for columna in columnas}
        # Norma cacheada por clave distinta;
        # sin columnas personales conocidas no se recorre nada.
        columnas_clave: dict[Any, str | None] = {}
        for fila in filas if columnas else []:
            for clave, valor in fila.items():
                if clave not in columnas_clave:
                    columnas_clave[clave] = por_normalizado.get(
                        normalizar_nombre_columna(clave))
                columna = columnas_clave[clave]
                if columna is not None and valor is not None \
                        and str(valor).strip():
                    valores[columna].add(str(valor).strip())
        return columnas, valores

    def _valores_personales_panel(
        self,
        proyecto_id: str,
        definicion_viva: dict,
        columnas: list[str],
        filas_extra: Any = (),
    ):
        """Valores de las columnas personales del panel, en crudo.

        Las salidas del panel enteras —no solo el recorte—, las
        piezas manuales y, en datos, las filas exportadas: la
        misma siembra que recoge la foto para tapar. En
        manual/banco, además los valores personales conocidos
        del proyecto entero:
        sin ellos, título, nombre y registro salían crudos
        aunque la foto ya listara las columnas del proyecto.
        Solo se usa para tapar textos (título, nombre,
        registro); los valores nunca salen de aquí hacia un
        documento o una línea de actividad.
        """
        if not columnas:
            return
        salida_ids = []
        for elemento in (definicion_viva.get("piezas") or []) \
                + (definicion_viva.get("filtros") or []):
            if not isinstance(elemento, dict):
                continue
            receta = (elemento.get("opciones") or {}).get(
                "arranque") or {}
            if receta.get("salida_id") \
                    and receta["salida_id"] not in salida_ids:
                salida_ids.append(receta["salida_id"])
        finales = (
            self._salidas_finales_para_arranque(proyecto_id)
            if salida_ids else [])
        # Casado por nombre normalizado, como la marca:
        # «Telefono contacto» confirmado tapa los valores de
        # telefono_contacto en titulo, nombre y registro.
        normas = {normalizar_nombre_columna(columna)
                  for columna in columnas}

        # Norma cacheada por clave distinta.
        normas_clave: dict[Any, str] = {}

        def _valores_fila(fila: Any):
            if isinstance(fila, dict):
                for clave, valor in fila.items():
                    norma = normas_clave.get(clave)
                    if norma is None:
                        norma = normalizar_nombre_columna(clave)
                        normas_clave[clave] = norma
                    if norma in normas:
                        yield valor

        for fila in filas_extra or []:
            yield from _valores_fila(fila)
        for salida in finales:
            if salida.get("id") not in salida_ids:
                continue
            for fila in salida.get("filas") or []:
                yield from _valores_fila(fila)
        for pieza in definicion_viva.get("piezas") or []:
            if not isinstance(pieza, dict):
                continue
            for fila in (pieza.get("datos") or {}).get(
                    "filas") or []:
                yield from _valores_fila(fila)
        if self._es_panel_manual_banco(definicion_viva):
            # Manual/banco: la foto lista las columnas conocidas
            # del proyecto; sus valores tapan título, nombre
            # previsto/real y registro por este mismo camino.
            _columnas, valores_proyecto = \
                self._personales_conocidos_proyecto(
                    proyecto_id, definicion_viva)
            for columna, valores in valores_proyecto.items():
                if normalizar_nombre_columna(columna) in normas:
                    yield from valores

    def _titulo_documento_tapado(
        self,
        proyecto_id: str,
        definicion_viva: dict,
        titulo: str,
        ocultadas: list[str],
        incluir_personales: bool,
        filas_extra: Any = (),
        ensenadas: Any = (),
    ) -> str:
        """Título del documento sin desnudar personales.

        El título lo escribe la persona en la ventana y no pasa
        por la foto: sin esto, un valor personal tecleado en él
        viajaba crudo en el documento y en el nombre de archivo
. Se tapa con la misma red y
        los mismos valores sembrados que recoge la foto. Con
        inclusión confirmada no se tapa: la foto y cada formato
        declaran que los personales van incluidos porque se
        pidió expresamente. El título tapado es el único que
        llega a los escritores y al nombre de archivo.
        """
        titulo_documento = titulo.strip()
        if incluir_personales:
            return titulo_documento
        # Red de texto libre también sin columnas personales
        # Un teléfono tecleado en el título se tapa por
        # forma, salvo valor declarado enseñable.
        return tapar_valores_personales_en_texto(
            titulo_documento, ocultadas,
            self._valores_personales_panel(
                proyecto_id, definicion_viva, ocultadas,
                filas_extra=filas_extra),
            red_libre=True,
            valores_ensenables={
                str(valor).strip()
                for valor in self._valores_personales_panel(
                    proyecto_id, definicion_viva, list(ensenadas),
                    filas_extra=filas_extra)
                if valor is not None and str(valor).strip()})

    def _textos_seguros_compartir(
        self,
        proyecto_id: str,
        definicion_viva: dict,
        foto: dict,
        titulo_documento: str,
        filas_extra: Any = (),
    ) -> dict:
        """Proyecto/panel/recorte/título sin secretos.

        Para el prefijo del nombre de archivo y para la línea
        de actividad: se tapan siempre, también con
        inclusión confirmada (el archivo lleva los personales
        porque se pidió y lo declara; el nombre con proyecto y
        el registro no llevan valores, solo sí/no y columnas).
        Misma red y sin enlaces ni rutas.
        """
        personales = foto.get("personales") or {}
        ocultadas = list(personales.get("ocultadas") or [])
        incluidas = list(personales.get("incluidas") or [])
        columnas = ocultadas or incluidas
        valores = {
            str(valor).strip()
            for valor in self._valores_personales_panel(
                proyecto_id, definicion_viva, columnas,
                filas_extra=filas_extra)
            if valor is not None and str(valor).strip()
        } if columnas else set()
        ensenadas = list(personales.get("ensenadas_por_marca")
                         or [])
        valores_ensenables = {
            str(valor).strip()
            for valor in self._valores_personales_panel(
                proyecto_id, definicion_viva, ensenadas,
                filas_extra=filas_extra)
            if valor is not None and str(valor).strip()
        } if ensenadas else set()

        def seguro(texto: Any) -> str:
            limpio = str(texto or "")
            # Nombre y registro nunca llevan valores: red
            # de texto libre aunque no haya columnas personales.
            limpio = tapar_valores_personales_en_texto(
                limpio, columnas, valores, red_libre=True,
                valores_ensenables=valores_ensenables)
            return str(sin_enlaces_ni_rutas(limpio))

        contexto = foto.get("contexto") or {}
        return {
            "proyecto": seguro(
                (foto.get("proyecto") or {}).get("nombre")),
            "panel": seguro(
                (foto.get("panel") or {}).get("nombre")),
            "recorte": [
                seguro(linea)
                for linea in contexto.get(
                    "recorte_declarado") or []],
            "alcance": seguro(
                (foto.get("alcance") or {}).get("declaracion")),
            "tipo_panel": (foto.get("alcance") or {}).get(
                "tipo_panel"),
            "comparacion_foto": seguro(
                (foto.get("comparacion_foto") or {}).get(
                    "declaracion")),
            "titulo": seguro(titulo_documento),
            "ocultadas": ocultadas,
            "incluidas": incluidas,
        }

    @staticmethod
    def _puerta_cancelacion_exportar(
        cancelado: Callable[[], bool] | None,
    ) -> None:
        """Si quien exportaba canceló, ni registro ni archivo.

        Cancelar durante la
        generación abortaba el cliente pero el servidor terminaba
        y apuntaba su línea sin que nadie recibiera el
        archivo. La puerta se mira antes de escribir el
        contenido y, la que manda, justo antes de registrar.
        """
        if cancelado is not None and cancelado():
            raise ExportacionCanceladaError(
                "Exportación cancelada: no se ha descargado "
                "nada y no queda registrada en la actividad "
                "del proyecto.")

    def nombre_previsto_exportacion_panel(
        self,
        proyecto_id: str,
        panel_id: str,
        definicion: Any = None,
        titulo: str = "",
        formato: str = "pdf",
        incluir_personales: bool = False,
        foto_comparada_id: str | None = None,
        niveles_mapa: Any = None,
    ) -> dict:
        """Nombre previsto fiel, compuesto en servidor.

        El previsto lo replicaba
        el cliente con el título crudo y divergía del real con
        proyecto y título personales sin incluir. Ahora lo
        compone el mismo camino que el nombre real —foto,
        título tapado, proyecto seguro y
        ``_nombre_archivo_compartido``— así que previsto y real
        coinciden, con el prefijo de proyecto siempre que haya
        marcador personal. No registra ni entrega archivo ni
        valores personales: solo el nombre ya tapado. La fecha
        es la de este momento en Europe/Madrid, la misma regla
        que la foto de la exportación.
        """
        if formato not in ("pdf", "png", "html", "csv", "xlsx"):
            raise ValueError(
                "El formato tiene que ser PDF, imagen PNG, "
                "HTML, CSV o Excel: no se ha generado nada.")
        if not isinstance(titulo, str) or not titulo.strip():
            return {
                "nombre_previsto": "",
                "motivo": (
                    "Pon un título que se entienda en una "
                    "carpeta de descargas ajena: el nombre del "
                    "archivo llevará el proyecto, ese título y "
                    "la fecha de exportación."),
            }
        if len(titulo.strip()) > 160:
            return {
                "nombre_previsto": "",
                "motivo": (
                    "El título del documento es demasiado "
                    "largo (máximo 160 caracteres): acórtalo "
                    "para ver el nombre del archivo."),
            }
        foto = self.componer_foto_exportacion(
            proyecto_id, panel_id, definicion=definicion,
            confirmar_datos_viejos=True,
            incluir_personales=incluir_personales,
            foto_comparada_id=foto_comparada_id,
            niveles_mapa=niveles_mapa)
        definicion_viva = deepcopy(
            definicion if definicion is not None else
            self._panel_o_error(proyecto_id, panel_id)["definicion"])
        ocultadas = list((foto.get("personales") or {}).get(
            "ocultadas") or [])
        titulo_documento = self._titulo_documento_tapado(
            proyecto_id, definicion_viva, titulo, ocultadas,
            incluir_personales,
            ensenadas=(foto.get("personales") or {}).get(
                "ensenadas_por_marca") or [])
        textos = self._textos_seguros_compartir(
            proyecto_id, definicion_viva, foto, titulo_documento)
        # Título recordable para proponerlo la próxima
        # vez en este equipo y navegador, siempre tapado aunque
        # esta exportación incluya personales expresamente:
        # recordar nunca guarda valores personales en claro.
        titulo_recordable = self._titulo_documento_tapado(
            proyecto_id, definicion_viva, titulo,
            ocultadas or list(
                (foto.get("personales") or {}).get(
                    "incluidas") or []),
            False,
            ensenadas=(foto.get("personales") or {}).get(
                "ensenadas_por_marca") or [])
        return {
            "nombre_previsto": self._nombre_archivo_compartido(
                foto, titulo_documento, formato,
                textos["proyecto"]),
            "titulo_recordable": titulo_recordable,
            "motivo": "",
        }

    def _nombre_archivo_compartido(
        self,
        foto: dict,
        titulo_documento: str,
        formato: str,
        proyecto_seguro: str,
    ) -> str:
        """Nombre que se entiende en descargas ajenas.

        Proyecto (sin duplicarlo si el título ya lo lleva y
        acotado a 40 caracteres para que no tape el título) +
        título entero + fecha de exportación de la foto
        Europe/Madrid + extensión, saneado de rutas. La fecha
        es la del momento de la foto, la misma que dice el
        documento y la del registro: un solo reloj. Con
        marcador de personal oculto en proyecto o título el
        prefijo va siempre: el
        marcador del título tapado no es «el proyecto ya va en
        el título», y sin prefijo el archivo perdía el
        proyecto en descargas ajenas. El nombre sale ASCII
        seguro: sin acentos ni símbolos, para que la
        descarga conserve nombre y extensión en cualquier
        navegador; el documento por dentro no cambia.
        """
        proyecto = (proyecto_seguro or "").strip()
        # El nombre no lleva enlaces ni rutas aunque el título
        # del documento los enseñe como texto inerte: el
        # previsto y el real salen de este mismo camino.
        base = str(sin_enlaces_ni_rutas(
            titulo_documento.strip())).strip()
        con_marcador = (
            TEXTO_PERSONAL_OCULTO in proyecto
            or TEXTO_PERSONAL_OCULTO in base)
        if proyecto and (con_marcador
                         or proyecto.casefold()
                         not in base.casefold()):
            base = f"{proyecto[:40].rstrip()} · {base}"
        try:
            momento = datetime.fromisoformat(
                str(foto.get("exportada_en")))
        except (TypeError, ValueError):
            momento = self._ahora()
        if momento.tzinfo is None:
            momento = momento.replace(tzinfo=UTC)
        # P-B: ASCII seguro en este único camino, así previsto,
        # real descargado y registro coinciden letra a letra.
        return _nombre_copia_congelada(
            _nombre_ascii_seguro(base), formato, momento)

    def _registrar_exportacion_compartida(
        self,
        proyecto_id: str,
        foto: dict,
        formato: str,
        textos: dict,
    ) -> str:
        """Registro en la actividad del proyecto.

        Una línea por exportación completada: formato, nombre
        de archivo (con el título tapado siempre, aunque el
        archivo lo lleve entero por inclusión confirmada),
        panel, recorte declarado entero, alcance/comparación
        si los hay, personales incluidos sí o no con las
        columnas y datos viejos confirmados si los había. Sin
        valores personales, sin enlaces ni rutas. Si guardar
        la línea falla por falta de espacio, el archivo ya
        generado se entrega igual y el fallo de registro se
        declara al listar; otro error sigue subiendo.
        """
        etiqueta = {
            "pdf": "PDF", "png": "imagen PNG", "html": "HTML",
            "csv": "CSV", "xlsx": "Excel",
        }[formato]
        nombre_registro = self._nombre_archivo_compartido(
            foto, textos["titulo"], formato, textos["proyecto"])
        recorte = "; ".join(textos["recorte"])
        partes = [
            f"Vista compartida como archivo local {etiqueta}: "
            f"«{nombre_registro}» del panel "
            f"«{textos['panel']}».",
            f"Recorte: {recorte}." if recorte else
            "Recorte: sin recorte único declarado.",
        ]
        if textos.get("tipo_panel") not in (None, "arranque") \
                and textos.get("alcance"):
            partes.append(textos["alcance"])
        if textos.get("comparacion_foto"):
            partes.append(textos["comparacion_foto"])
        if textos["incluidas"]:
            partes.append(
                "Personales incluidos: sí ("
                + ", ".join(textos["incluidas"])
                + "), porque se pidió expresamente.")
        elif textos["ocultadas"]:
            partes.append(
                "Personales incluidos: no (ocultadas: "
                + ", ".join(textos["ocultadas"]) + ").")
        else:
            partes.append(
                "Personales incluidos: no (ninguna columna "
                "personal detectada).")
        if foto.get("avisos_datos"):
            partes.append(
                "Datos viejos confirmados expresamente: sí; "
                "el aviso va escrito en el archivo.")
        partes.append(
            "Sin enlace: nadie se conecta a tu programa "
            "para verlo.")
        texto = str(sin_enlaces_ni_rutas(" ".join(partes)))
        try:
            momento = datetime.fromisoformat(
                str(foto.get("exportada_en")))
        except (TypeError, ValueError):
            momento = self._ahora()
        if momento.tzinfo is None:
            momento = momento.replace(tzinfo=UTC)
        # Con actividad y registro llenos la exportación
        # no se pierde; el fallo se declara al listar.
        self._actividad_segura(proyecto_id, texto, momento)
        # La misma exportación, firmada en el registro
        # (formato, panel, archivo y personales sí/no, sin
        # valores). La línea ya quedó guardada: si el hecho
        # del registro falla, el archivo no se pierde y el fallo
        # se declara al listar el registro. Cancelada no
        # llega aquí: no registra hecho completado.
        self._hecho_registro_seguro(
            "exportacion", texto, proyecto_id=proyecto_id,
            panel_id=(foto.get("panel") or {}).get("id"),
            fecha=momento,
            detalle={
                "formato": formato,
                "panel": textos["panel"],
                "archivo": nombre_registro,
                "personales_incluidos": bool(textos["incluidas"]),
                "columnas_personales": (
                    textos["incluidas"] or textos["ocultadas"]),
            })
        return texto
