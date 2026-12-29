"""Documentos del panel compartido: datos, PDF, PNG y HTML.

Cada documento sale de la misma foto congelada y lleva su
procedencia dentro, sin rutas del equipo.
"""

import base64
import binascii
from collections.abc import Callable
from copy import deepcopy
from typing import Any
from zoneinfo import ZoneInfo

from etlmaster.dashboard.exportacion import (
    LIMITE_FILAS_DATOS,
    TEXTO_PERSONAL_OCULTO,
    columnas_ocultas_en_pieza,
    escribir_csv_panel,
    escribir_xlsx_panel,
    ocultar_valores_personales,
)
from etlmaster.dashboard.exportacion_html import escribir_html_panel
from etlmaster.dashboard.exportacion_pdf import escribir_pdf_panel
from etlmaster.dashboard.exportacion_png import escribir_png_panel

from .comun import _miles, _plural


class _ExportacionDocumentos:
    def exportar_panel_datos(
        self,
        proyecto_id: str,
        panel_id: str,
        formato_datos: str = "csv",
        definicion: Any = None,
        titulo: str = "",
        confirmar_datos_viejos: bool = False,
        incluir_personales: bool = False,
        foto_comparada_id: str | None = None,
        niveles_mapa: Any = None,
        cancelado: Callable[[], bool] | None = None,
    ) -> tuple[bytes, str, str]:
        """Datos CSV/Excel del detalle visible.

        Todas las filas del recorte hasta el límite declarado de
        100.000, leídas por el mismo camino que bajar al detalle
        en pantalla y contrastadas contra la foto (total y
        suma) antes de generar: si no cuadran, no hay archivo.
        Personales ocultos por defecto también en filas (columnas
        fuera y valores tapados en las demás celdas); incluirlos
        exige pedirlo expresamente. Al completar, registra la
        exportación en la actividad del proyecto sin
        valores personales; si el registro falla por falta
        de espacio, el archivo se entrega igual y el fallo se
        declara al listar el registro.
        """
        if formato_datos not in ("csv", "xlsx"):
            raise ValueError(
                "El formato de datos tiene que ser CSV o Excel: "
                "no se ha generado nada.")
        nombre_formato = (
            "el CSV" if formato_datos == "csv" else "el Excel")
        if not isinstance(titulo, str) or not titulo.strip():
            raise ValueError(
                "Pon un título al documento antes de exportar "
                f"{nombre_formato}: no se ha generado nada.")
        if len(titulo.strip()) > 160:
            raise ValueError(
                "El título del documento es demasiado largo "
                "(máximo 160 caracteres): acórtalo y vuelve a "
                "intentarlo. No se ha generado nada.")
        foto = self.componer_foto_exportacion(
            proyecto_id, panel_id, definicion=definicion,
            confirmar_datos_viejos=confirmar_datos_viejos,
            incluir_personales=incluir_personales,
            foto_comparada_id=foto_comparada_id,
            niveles_mapa=niveles_mapa)
        detalle_foto = foto.get("detalle") or {}
        if detalle_foto.get("total_filas") is None \
                or not detalle_foto.get("pieza_id"):
            raise ValueError(
                "Este panel no tiene un detalle único que "
                f"exportar en datos: no se ha generado "
                f"{nombre_formato}. "
                + (detalle_foto.get("declaracion") or "")
                + " Exporta el PDF, la imagen PNG o el HTML, que "
                "sí llevan el panel tal como se ve.")
        if definicion is None:
            definicion_viva = deepcopy(
                self._panel_o_error(proyecto_id, panel_id)[
                    "definicion"])
        else:
            definicion_viva = deepcopy(definicion)
        try:
            if detalle_foto.get("tabla_exacta"):
                completo_detalle = {
                    "filas": detalle_foto.get("filas_datos") or [],
                    "columnas": detalle_foto.get("columnas") or [],
                    "total_filas": detalle_foto.get("total_filas"),
                    "medida": detalle_foto.get("medida"),
                    "medida_llana": detalle_foto.get("medida_llana"),
                    "suma_medida": detalle_foto.get("suma_medida"),
                    "formato": detalle_foto.get("formato"),
                }
            else:
                completo_detalle = self.detalle_interaccion_dashboard(
                    proyecto_id,
                    self._definicion_para_exportar(definicion_viva),
                    detalle_foto["pieza_id"], limite=LIMITE_FILAS_DATOS)
        except ValueError as error:
            raise ValueError(
                f"No se ha generado {nombre_formato}: {error} "
                "Exporta el PDF, la imagen PNG o el HTML, que sí "
                "llevan el panel tal como se ve.") from error
        # Contraste contra la foto: misma verdad o no hay archivo.
        suma_foto = detalle_foto.get("suma_medida")
        suma_detalle = completo_detalle.get("suma_medida")
        suma_cuadra = (
            suma_foto is None and suma_detalle is None) or (
            isinstance(suma_foto, int | float)
            and isinstance(suma_detalle, int | float)
            and abs(float(suma_foto) - float(suma_detalle))
            <= max(1e-9, abs(float(suma_foto)) * 1e-12))
        if completo_detalle.get("total_filas") \
                != detalle_foto.get("total_filas") or not suma_cuadra:
            raise ValueError(
                "Los datos han cambiado mientras se preparaba la "
                f"exportación y el detalle ya no cuadra con la "
                f"vista: no se ha generado {nombre_formato}. "
                "Vuelve a intentarlo desde la ventana de exportar.")
        ocultadas = list((foto.get("personales") or {}).get(
            "ocultadas") or [])
        filas = completo_detalle.get("filas") or []
        medida = completo_detalle.get("medida")
        suma_exportada = None
        if medida:
            valores_medida = [
                fila.get(medida) for fila in filas
                if isinstance(fila.get(medida), int | float)
                and not isinstance(fila.get(medida), bool)]
            if valores_medida:
                suma_exportada = sum(valores_medida)
        titulo_documento = self._titulo_documento_tapado(
            proyecto_id, definicion_viva, titulo, ocultadas,
            incluir_personales, filas_extra=filas,
            ensenadas=(foto.get("personales") or {}).get(
                "ensenadas_por_marca") or [])
        if not incluir_personales:
            # Con lista vacía el conjunto es
            # vacío sin recorrer las filas exportadas.
            valores_personales = {
                str(fila.get(columna)).strip()
                for fila in filas for columna in ocultadas
                if fila.get(columna) is not None
                and str(fila.get(columna)).strip()} \
                if ocultadas else set()
            ensenadas = list((foto.get("personales") or {}).get(
                "ensenadas_por_marca") or [])
            valores_ensenables = {
                str(fila.get(columna)).strip()
                for fila in filas for columna in ensenadas
                if fila.get(columna) is not None
                and str(fila.get(columna)).strip()} \
                if ensenadas else set()
            # Red de texto libre en las filas: el teléfono
            # en observaciones no sale en CSV/Excel aunque su
            # columna no esté marcada ni haya ocultadas.
            filas = ocultar_valores_personales(
                [dict(fila) for fila in filas],
                ocultadas, valores_personales, red_libre=True,
                valores_ensenables=valores_ensenables)
            columnas = [
                columna
                for columna in completo_detalle.get("columnas") or []
                if columna.get("nombre") not in ocultadas]
        else:
            columnas = completo_detalle.get("columnas") or []
        detalle = {
            "columnas": columnas,
            "filas": filas,
            "total_filas": completo_detalle.get("total_filas"),
            "exportadas": len(filas),
            "limite": LIMITE_FILAS_DATOS,
            "completo": detalle_foto.get("completo"),
            "total_salida": detalle_foto.get("total_salida"),
            "filas_guardadas": detalle_foto.get("filas_guardadas"),
            "filas_fuera_del_recorte": detalle_foto.get(
                "filas_fuera_del_recorte"),
            "medida": medida,
            "medida_llana": completo_detalle.get("medida_llana"),
            "suma_medida": suma_detalle,
            "suma_exportada": suma_exportada,
            "formato": completo_detalle.get("formato"),
            "tabla_exacta": bool(
                detalle_foto.get("tabla_exacta")),
        }
        self._puerta_cancelacion_exportar(cancelado)
        if formato_datos == "csv":
            contenido = escribir_csv_panel(
                foto, titulo_documento, detalle)
            mime = "text/csv; charset=utf-8"
        else:
            contenido = escribir_xlsx_panel(
                foto, titulo_documento, detalle)
            mime = ("application/vnd.openxmlformats-officedocument"
                    ".spreadsheetml.sheet")
        textos = self._textos_seguros_compartir(
            proyecto_id, definicion_viva, foto, titulo_documento,
            filas_extra=completo_detalle.get("filas") or [])
        nombre = self._nombre_archivo_compartido(
            foto, titulo_documento, formato_datos,
            textos["proyecto"])
        # Puerta: cancelado generando = sin línea.
        self._puerta_cancelacion_exportar(cancelado)
        self._registrar_exportacion_compartida(
            proyecto_id, foto, formato_datos, textos)
        return contenido, nombre, mime

    def exportar_panel_pdf(
        self,
        proyecto_id: str,
        panel_id: str,
        definicion: Any = None,
        titulo: str = "",
        confirmar_datos_viejos: bool = False,
        incluir_personales: bool = False,
        foto_comparada_id: str | None = None,
        niveles_mapa: Any = None,
        imagenes: Any = None,
        cancelado: Callable[[], bool] | None = None,
    ) -> tuple[bytes, str, str]:
        """PDF A4 apaisado + anexo desde la foto."""
        return self._exportar_panel_documento(
            proyecto_id, panel_id, "pdf", definicion=definicion,
            titulo=titulo,
            confirmar_datos_viejos=confirmar_datos_viejos,
            incluir_personales=incluir_personales,
            foto_comparada_id=foto_comparada_id,
            niveles_mapa=niveles_mapa, imagenes=imagenes,
            cancelado=cancelado)

    def exportar_panel_png(
        self,
        proyecto_id: str,
        panel_id: str,
        definicion: Any = None,
        titulo: str = "",
        confirmar_datos_viejos: bool = False,
        incluir_personales: bool = False,
        foto_comparada_id: str | None = None,
        niveles_mapa: Any = None,
        imagenes: Any = None,
        cancelado: Callable[[], bool] | None = None,
    ) -> tuple[bytes, str, str]:
        """Imagen PNG documento en claro desde la foto.

        Panel entero recomponido en claro con pie de procedencia
no captura de la ventana: las imágenes de gráfico
        llegan capturadas en claro por el cliente aunque la app
        esté en oscuro. Mismas confirmaciones y misma red de
        personales que el PDF, con registro en la
        actividad del proyecto al completar.
        """
        return self._exportar_panel_documento(
            proyecto_id, panel_id, "png", definicion=definicion,
            titulo=titulo,
            confirmar_datos_viejos=confirmar_datos_viejos,
            incluir_personales=incluir_personales,
            foto_comparada_id=foto_comparada_id,
            niveles_mapa=niveles_mapa, imagenes=imagenes,
            cancelado=cancelado)

    def exportar_panel_html(
        self,
        proyecto_id: str,
        panel_id: str,
        definicion: Any = None,
        titulo: str = "",
        confirmar_datos_viejos: bool = False,
        incluir_personales: bool = False,
        foto_comparada_id: str | None = None,
        niveles_mapa: Any = None,
        imagenes: Any = None,
        cancelado: Callable[[], bool] | None = None,
    ) -> tuple[bytes, str, str]:
        """HTML congelado autónomo desde la foto.

        Un solo archivo estático, sin JavaScript y sin red
se abre en cualquier navegador sin ETLMaster,
        con el detalle como tabla de la muestra declarada y los
        gráficos incrustados en claro. Mismas confirmaciones y
        misma red de personales que PDF y PNG, con registro
         en la actividad del proyecto al completar.
        """
        return self._exportar_panel_documento(
            proyecto_id, panel_id, "html", definicion=definicion,
            titulo=titulo,
            confirmar_datos_viejos=confirmar_datos_viejos,
            incluir_personales=incluir_personales,
            foto_comparada_id=foto_comparada_id,
            niveles_mapa=niveles_mapa, imagenes=imagenes,
            cancelado=cancelado)

    def _exportar_panel_documento(
        self,
        proyecto_id: str,
        panel_id: str,
        formato: str,
        definicion: Any = None,
        titulo: str = "",
        confirmar_datos_viejos: bool = False,
        incluir_personales: bool = False,
        foto_comparada_id: str | None = None,
        niveles_mapa: Any = None,
        imagenes: Any = None,
        cancelado: Callable[[], bool] | None = None,
    ) -> tuple[bytes, str, str]:
        """Documento desde la foto.

        Textos, cifras y pie salen de la foto compuesta en
        servidor; las imágenes son las de los gráficos ECharts
        del cliente y solo se incrustan. Una imagen de una
        pieza que no es gráfico, desmesurada o de un gráfico que
        agrupa una columna personal oculta se descarta y se
        declara en su hueco: los píxeles no tapan personales que
        la foto sí tapa en texto. Al completar, registra la
        exportación en la actividad del proyecto sin
        valores personales; si el registro falla por falta
        de espacio, el archivo se entrega igual y el fallo se
        declara al listar el registro.
        """
        nombre_formato = {"pdf": "el PDF", "png": "la imagen PNG",
                          "html": "el HTML"}[formato]
        if not isinstance(titulo, str) or not titulo.strip():
            raise ValueError(
                "Pon un título al documento antes de exportar "
                f"{nombre_formato}: no se ha generado nada.")
        if len(titulo.strip()) > 160:
            raise ValueError(
                "El título del documento es demasiado largo "
                "(máximo 160 caracteres): acórtalo y vuelve a "
                "intentarlo. No se ha generado nada.")
        foto = self.componer_foto_exportacion(
            proyecto_id, panel_id, definicion=definicion,
            confirmar_datos_viejos=confirmar_datos_viejos,
            incluir_personales=incluir_personales,
            foto_comparada_id=foto_comparada_id,
            niveles_mapa=niveles_mapa)
        piezas_por_id = {pieza["id"]: pieza
                         for pieza in foto.get("piezas") or []}
        ocultadas = set((foto.get("personales") or {}).get(
            "ocultadas") or [])
        imagenes_png: dict[str, bytes] = {}
        descartadas: set[str] = set()
        total_bytes = 0
        for entrada in imagenes or []:
            if not isinstance(entrada, dict):
                raise ValueError(
                    "Las imágenes de los gráficos no han llegado "
                    f"como se esperaba: no se ha generado "
                    f"{nombre_formato}. Vuelve a intentarlo desde "
                    "la ventana de exportar.")
            pieza_id = entrada.get("pieza_id")
            pieza = piezas_por_id.get(pieza_id)
            if pieza is None or pieza.get("tipo") != "grafico":
                # Imagen ajena a las piezas del panel: no cuela.
                continue
            receta = pieza.get("receta") or {}
            datos = pieza.get("datos") or {}
            # Manual/banco: si
            # la pieza ya tapada en la foto lleva el marcador,
            # los píxeles del cliente pueden enseñar el valor
            # conocido del proyecto: imagen fuera y declarada.
            con_marcador_manual = (
                (foto.get("alcance") or {}).get("tipo_panel")
                == "manual_banco"
                and TEXTO_PERSONAL_OCULTO in str(pieza))
            if not incluir_personales and (
                    datos.get("personal_oculto")
                    or columnas_ocultas_en_pieza(pieza, ocultadas)
                    or con_marcador_manual):
                descartadas.add(pieza_id)
                continue
            # Cruce: en pantalla la pieza origen enseña
            # el reparto completo; sus píxeles filtrarían los
            # demás valores aunque las cifras ya van filtradas.
            # Imagen fuera y declarada; geo/mapa y origen que
            # cambió de columna ya van filtrados en pantalla.
            cruce_img = ((foto.get("contexto") or {}).get(
                "interaccion") or {}).get("cruce") or {}
            if (cruce_img.get("pieza_id") == pieza_id
                    and receta.get("rol") != "geo"
                    and receta.get("subtipo") != "mapa"
                    and (not receta.get("columna")
                         or receta.get("columna")
                         == cruce_img.get("columna"))):
                descartadas.add(pieza_id)
                continue
            crudo = entrada.get("png_base64") or ""
            if not isinstance(crudo, str) \
                    or len(crudo) > 3_400_000:
                descartadas.add(pieza_id)
                continue
            if crudo.startswith("data:"):
                crudo = crudo.split(",", 1)[-1]
            try:
                png = base64.b64decode(crudo, validate=True)
            except (binascii.Error, ValueError):
                descartadas.add(pieza_id)
                continue
            total_bytes += len(png)
            if len(png) > 2_500_000 or total_bytes > 8_000_000:
                descartadas.add(pieza_id)
                continue
            imagenes_png[pieza_id] = png
        # El título tampoco desnuda personales en PDF/PNG/HTML
        # (antes solo
        # tapó datos CSV/Excel): el tapado es el único que llega
        # al documento —cabecera, <title>/<h1>, píxeles— y al
        # nombre de archivo. Con inclusión confirmada no se tapa
        # y cada formato declara la inclusión.
        definicion_viva = deepcopy(
            definicion if definicion is not None else
            self._panel_o_error(proyecto_id, panel_id)["definicion"])
        titulo_documento = self._titulo_documento_tapado(
            proyecto_id, definicion_viva, titulo,
            sorted(ocultadas), incluir_personales,
            ensenadas=(foto.get("personales") or {}).get(
                "ensenadas_por_marca") or [])
        self._puerta_cancelacion_exportar(cancelado)
        if formato == "pdf":
            contenido = escribir_pdf_panel(
                foto, titulo_documento, imagenes_png, descartadas)
            mime = "application/pdf"
        elif formato == "png":
            contenido = escribir_png_panel(
                foto, titulo_documento, imagenes_png, descartadas)
            mime = "image/png"
        else:
            contenido = escribir_html_panel(
                foto, titulo_documento, imagenes_png, descartadas)
            mime = "text/html; charset=utf-8"
        textos = self._textos_seguros_compartir(
            proyecto_id, definicion_viva, foto, titulo_documento)
        nombre = self._nombre_archivo_compartido(
            foto, titulo_documento, formato, textos["proyecto"])
        # Puerta: cancelado generando = sin línea.
        self._puerta_cancelacion_exportar(cancelado)
        self._registrar_exportacion_compartida(
            proyecto_id, foto, formato, textos)
        return contenido, nombre, mime

    def _detalles_informes_dashboard(self, proyecto_id: str) -> list[dict]:
        """Detalle calculado de cada informe enviado al dashboard."""
        informes = self.repo.listar_informes(proyecto_id)
        # Una sola evaluación del banco para todas las tarjetas de
        # pieza; sin tarjetas, el dashboard ni toca el banco.
        evaluacion_banco = (
            self._evaluar_banco(proyecto_id)
            if any(informe.tipo == "pieza" for informe in informes)
            else None
        )
        return [
            self._detalle_informe(
                proyecto_id,
                informe,
                {"evaluacion_banco": evaluacion_banco},
            )
            for informe in informes
        ]

    def calidad_proyecto_dashboard(self, proyecto_id: str) -> dict:
        """Propiedades del proyecto: dashboard de calidad en Proyectos.

        Payload propio y ligero: no lleva paneles ni informes con sus
        tablas, y el payload del Dashboard tampoco lleva la calidad.
        Cada pantalla descarga solo lo que pinta.

        Args:
            proyecto_id: id del proyecto.

        Returns:
            Dict {proyecto, calidad_proyecto{elementos, cierre}}.

        Raises:
            ValueError: si el proyecto no existe.
        """
        proyecto = self._proyecto_o_error(proyecto_id)
        detalle = self.detalle_proyecto(proyecto_id)
        salidas = self.listar_salidas(proyecto_id)
        total_filas_salidas = sum(salida["num_filas"] for salida in salidas)
        total_filas_fuentes = sum(fuente["num_filas"] for fuente in detalle["fuentes"])
        # Hueco de plantilla esperando archivo no es fuente cargada:
        # el valor cuenta solo las que ya tienen carga real.
        fuentes_cargadas = sum(
            1 for fuente in detalle["fuentes"] if not fuente.get("sin_cargar")
        )
        huecos_esperando = len(detalle["fuentes"]) - fuentes_cargadas
        actividad_reciente = self.repo.listar_actividad(proyecto_id, limite=5)
        if actividad_reciente:
            # El valor de la tarjeta es corto (la fecha); el detalle lleva
            # cada hecho con su fecha de negocio en Europe/Madrid.
            ultima = actividad_reciente[0]["fecha"].astimezone(ZoneInfo("Europe/Madrid"))
            valor_actividad = ultima.strftime("%d/%m/%Y")
            detalle_actividad = "\n".join(
                f"{hecho['fecha'].astimezone(ZoneInfo('Europe/Madrid')).strftime('%d/%m %H:%M')}"
                f" · {hecho['texto']}"
                for hecho in actividad_reciente
            )
        else:
            valor_actividad = "Sin actividad todavía"
            detalle_actividad = f"Proyecto «{proyecto.nombre}» recién creado."
        elementos = [
            {
                "id": "filas_salidas",
                "por_defecto": True,
                "titulo": "Filas en las salidas",
                "valor": total_filas_salidas,
                "detalle": (
                    f"En {len(salidas)} {_plural(len(salidas), 'salida', 'salidas')} del lienzo."
                    if salidas
                    else "Termina un flujo en una Salida para ver filas aquí."
                ),
            },
            {
                "id": "fuentes",
                "por_defecto": True,
                "titulo": "Fuentes cargadas",
                "valor": fuentes_cargadas,
                "detalle": (
                    f"{_miles(total_filas_fuentes)} "
                    f"{_plural(total_filas_fuentes, 'fila cargada', 'filas cargadas')} "
                    "tal cual, en bruto."
                    + (
                        f" Y {huecos_esperando} "
                        f"{_plural(huecos_esperando, 'hueco espera', 'huecos esperan')} "
                        "su archivo en Llegada, aún sin cargar."
                        if huecos_esperando
                        else ""
                    )
                ),
            },
            {
                "id": "salidas",
                "por_defecto": True,
                "titulo": "Salidas",
                "valor": len(salidas),
                "detalle": (
                    ", ".join(salida["nombre"] for salida in salidas)
                    if salidas
                    else "Aún no hay ninguna salida en el lienzo."
                ),
            },
            {
                "id": "avisos",
                "por_defecto": True,
                "titulo": "Avisos por revisar",
                "valor": detalle["avisos_total"],
                "detalle": (
                    "Valores que no encajan con el tipo detectado de su columna; "
                    "se corrigen en el lienzo."
                    if detalle["avisos_total"]
                    else "Todo encaja con los tipos detectados."
                ),
            },
            {
                "id": "actividad",
                "por_defecto": True,
                "titulo": "Actividad reciente",
                "valor": valor_actividad,
                "detalle": detalle_actividad,
            },
        ]
        detalles = self._detalles_informes_dashboard(proyecto_id)
        # Cierre con logro, cifras reales del proyecto: filas
        # de las salidas al día (las de un resultado anterior con
        # cambios sin ejecutar no cuentan como de hoy), informes
        # listos para enseñar (al día, o comparar sin R con sus
        # descriptivas) y si una pieza o informe espera a R. Sin
        # confeti ni aviso mensual prometido: no hay mecanismo de
        # aviso y el cierre lo declara en la interfaz.
        filas_preparadas = sum(
            salida["num_filas"]
            for salida in salidas
            if salida["estado_datos"]["codigo"] == "actual"
        )
        informes_listos = sum(
            1
            for detalle_informe in detalles
            if detalle_informe["estado_datos"]["codigo"] == "actual"
            or detalle_informe.get("sin_contraste_r")
        )
        pieza_r_en_espera = any(
            detalle_informe.get("sin_contraste_r")
            or (
                detalle_informe["tipo"] == "r"
                and detalle_informe["estado_datos"]["codigo"]
                in ("sin_ejecutar", "error", "error_calculo")
                and any("R" in aviso for aviso in detalle_informe.get("avisos") or [])
            )
            for detalle_informe in detalles
        )
        return {
            "proyecto": {"id": proyecto.id, "nombre": proyecto.nombre},
            "calidad_proyecto": {
                "elementos": elementos,
                "cierre": {
                    "filas_preparadas": filas_preparadas,
                    "informes_listos": informes_listos,
                    "informes_total": len(detalles),
                    "pieza_r_en_espera": pieza_r_en_espera,
                    "mes_siguiente": self._mes_siguiente_texto(),
                    "aviso_mensual_disponible": False,
                },
            },
        }
