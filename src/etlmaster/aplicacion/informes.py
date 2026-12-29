"""Informes sobre el resultado guardado de una salida.

El informe se calcula sobre lo guardado, nunca re-ejecutando
en silencio, y su definición se valida antes de guardarla.
"""

from typing import Any
from zoneinfo import ZoneInfo

from etlmaster.banco_r import banco as banco_mod
from etlmaster.dashboard.informes import (
    MEDIDAS_INFORME,
    MEDIDAS_NUMERICAS,
    NOMBRES_MEDIDA,
    calcular_informe,
)
from etlmaster.dashboard.paneles_enviados import cifra_kpi_enviada
from etlmaster.dominio.constantes import TIPOS_INFORME
from etlmaster.dominio.dominio import Salida
from etlmaster.dominio.informes import Informe
from etlmaster.dominio.tipos import Columna, Tabla, ValorQueNoEncajaError, nombre_visible_tipo

from .comun import (
    NOMBRES_MEDIDA_EXTRA,
    NOMBRES_TIPO_INFORME,
    InformeRotoError,
    _columnas_a_dicts,
    _plural,
)
from .resumenes import (
    _estado_datos,
    _nombre_comprensible,
    _pares_resumen_grafico_banco,
    _resumen_textual_pares,
)


class _Informes:
    def _calculo_informe(
        self, proyecto_id: str, informe: Informe, resultados: dict | None = None
    ) -> dict:
        """Calcula ahora la tabla dinámica de un informe y sus avisos.

        Args:
            proyecto_id: id del proyecto.
            informe: informe a calcular.

        Returns:
            Dict con tabla, avisos, total (solo contar/sumar) y filas
            que entraron.

        Raises:
            ValueError: si la salida del informe no existe o el flujo no se
                puede ejecutar.
        """
        salida = self._salida_o_error(proyecto_id, informe.salida_id or "")
        nombre_visible = self._nombre_visible_salida(proyecto_id, salida)
        guardado, vigencia = self._guardado_y_vigencia(proyecto_id, salida.nodo_id)
        if guardado is None:
            raise ValueError(
                f"La salida «{nombre_visible}» todavía no tiene resultado: "
                "pulsa «▶ Ejecutar» en «3 · Trabajo» y el "
                "informe se calculará sobre ese resultado."
            )
        resultado = self._resultado_nodo_desde_guardado(guardado)
        # Informe roto: la columna que agrupa o mide ya no está en el
        # resultado de la salida, o cambió a un tipo que la medida no
        # admite. Estado propio, distinto del ámbar de cambios sin
        # ejecutar (con cambios sin ejecutar se sigue calculando sobre
        # el resultado anterior, que sí trae la columna).
        tipos_resultado = {columna.nombre: columna.tipo for columna in resultado.tabla.columnas}
        campo_base = informe.parametros.get("campo_base") or None
        campos_necesarios = list(informe.agrupar)
        if informe.campo_medida:
            campos_necesarios.append(informe.campo_medida)
        if informe.medida in ("porcentaje", "media_ponderada") and campo_base:
            campos_necesarios.append(campo_base)
        faltantes = [campo for campo in campos_necesarios if campo not in tipos_resultado]
        if faltantes:
            raise InformeRotoError(
                "Este informe está roto: "
                + ", ".join(f"«{campo}»" for campo in faltantes)
                + f" ya no está en la salida «{nombre_visible}». Edita el "
                "informe para elegir otra columna, o corrige el flujo en "
                "«3 · Trabajo» y vuelve a ejecutar."
            )
        medida_numerica = informe.tipo in ("estadistica", "r") or (
            informe.tipo == "informe" and informe.medida in MEDIDAS_NUMERICAS
        )
        if (
            medida_numerica
            and informe.campo_medida
            and tipos_resultado.get(informe.campo_medida)
            not in ("entero", "numero", "porcentaje", "duracion")
        ):
            raise InformeRotoError(
                f"Este informe está roto: «{informe.campo_medida}» ahora es "
                f"de tipo {nombre_visible_tipo(tipos_resultado[informe.campo_medida])} "
                f"en la salida «{nombre_visible}» y ya no se puede medir "
                "como número. Edita el informe para elegir otra columna, "
                "o cambia el tipo en «3 · Trabajo» y vuelve a ejecutar."
            )
        if (
            informe.medida in ("porcentaje", "media_ponderada")
            and campo_base
            and tipos_resultado.get(campo_base)
            not in ("entero", "numero", "porcentaje", "duracion")
        ):
            raise InformeRotoError(
                f"Este informe está roto: «{campo_base}», la columna "
                f"respecto a la que se calcula el porcentaje, ahora es de "
                f"tipo {nombre_visible_tipo(tipos_resultado[campo_base])} "
                f"en la salida «{nombre_visible}» y ya no se puede usar "
                "como denominador. Edita el informe para elegir otra "
                "columna, o cambia el tipo en «3 · Trabajo» y vuelve a "
                "ejecutar."
            )
        # La tabla que resume el informe es el resultado guardado de la
        # salida, solo filas buenas. Si aun así trae un valor que no
        # encaja (p. ej. una salida que recoge la salida de error), el
        # cálculo se bloquea sin cifra en vez de obviarlo.
        guardado_entero = (
            self.repo.resultado_por_huella(proyecto_id, salida.nodo_id, guardado.huella) or guardado
        )
        resultado_tabla = self._resultado_nodo_desde_guardado(guardado_entero).tabla
        if informe.tipo == "estadistica":
            # Todo cálculo en R: el resumen estadístico se calcula
            # con R de verdad, igual que el análisis de abajo. Si R
            # falta o falla, el ValueError en lenguaje llano lo
            # recoge el detalle: solo falla este elemento y no se
            # inventa ninguna cifra.
            tabla, avisos_calculo = self.motor_r.resumen_columna(
                resultado_tabla, informe.campo_medida or ""
            )
            total = None
        elif informe.tipo == "r":
            # Si R falta o falla, el ValueError en lenguaje llano lo
            # recoge el detalle: solo falla este elemento del dashboard.
            tabla, avisos_calculo = self.motor_r.analizar(
                resultado_tabla, informe.agrupar[0], informe.campo_medida or ""
            )
            total = None
        else:
            tabla, avisos_calculo, total = calcular_informe(
                resultado_tabla,
                informe.agrupar,
                informe.medida,
                informe.campo_medida,
                campo_base,
                orden=(informe.parametros or {}).get("orden", "grupo"),
            )
        avisos = list(avisos_calculo)
        if vigencia["codigo"] == "cambios_sin_ejecutar":
            fecha = guardado.creado_en.astimezone(ZoneInfo("Europe/Madrid"))
            avisos.insert(
                0,
                f"⚠ Cambios sin ejecutar: este informe se calcula sobre "
                f"el resultado del {fecha.strftime('%d/%m/%Y a las %H:%M')}. "
                "Ejecuta la transformación para actualizarlo.",
            )
        elif vigencia["codigo"] == "error":
            avisos.insert(
                0,
                "✕ La última ejecución falló en el camino de esta salida: "
                "este informe se calcula sobre el resultado anterior.",
            )
        _nodos, conexiones = self.repo.cargar_flujo(proyecto_id)
        conexion = next(
            (item for item in conexiones if item.destino_id == salida.nodo_id),
            None,
        )
        # Sin rastro: el informe no menciona filas que no
        # pasaron a la salida. Solo si la salida recoge a propósito
        # la salida de error se dice qué resume, porque esas filas
        # son la propia salida elegida por el usuario.
        if conexion is not None and conexion.salida == "error":
            avisos.append(
                f"Esta salida recoge {len(resultado.tabla.filas)} "
                f"{_plural(len(resultado.tabla.filas), 'fila', 'filas')} que "
                "no pasaron en la salida de error; el informe resume esas filas."
            )
        return {
            "tabla": tabla,
            "avisos": avisos,
            "total": total,
            "filas_entrada": len(resultado_tabla.filas),
            "filas_buenas": len(resultado_tabla.filas),
            "filas_error": 0,
            "estado_datos": {
                clave: vigencia[clave]
                for clave in (
                    "codigo",
                    "etiqueta",
                    "ejecutado_en",
                    "cambios_sin_ejecutar",
                    "motivo",
                )
            },
            "salida_nombre": nombre_visible,
        }

    def resumen_informes(self, proyecto_id: str) -> list[dict]:
        """Resumen de los informes del proyecto para la etapa Salida.

        No calcula el dashboard ni toca R: solo lista cada informe con
        la salida de la que viene (con su nombre visible) y cuándo se
        actualizaron por última vez los datos de esa salida, si ya se
        ejecutó. La pestaña Informes sigue siendo el dashboard entero;
        esto es el resumen y acceso desde Salida.

        Args:
            proyecto_id: id del proyecto.

        Returns:
            Lista de dicts {id, nombre, tipo, tipo_nombre, salida_id,
            salida_nombre, creado_en, actualizado_en}.

        Raises:
            ValueError: si el proyecto no existe.
        """
        self._proyecto_o_error(proyecto_id)
        salidas = self.repo.listar_salidas(proyecto_id)
        nodos, conexiones = self.repo.cargar_flujo(proyecto_id)
        visibles = self._nombres_visibles_salidas(proyecto_id, salidas, nodos, conexiones)
        resultados = self.repo.listar_resultados_paso(proyecto_id)
        vigencia = self._vigencia_nodos(proyecto_id, nodos, conexiones, resultados)
        salida_por_id = {salida.id: salida for salida in salidas}
        resumen = []
        for informe in self.repo.listar_informes(proyecto_id):
            salida = salida_por_id.get(informe.salida_id or "")
            estado = vigencia.get(salida.nodo_id, {}) if salida is not None else {}
            resumen.append(
                {
                    "id": informe.id,
                    "nombre": informe.nombre,
                    "tipo": informe.tipo,
                    "tipo_nombre": NOMBRES_TIPO_INFORME[informe.tipo],
                    "salida_id": informe.salida_id,
                    "salida_nombre": visibles.get(informe.salida_id or "", ""),
                    # Tarjeta del banco: su procedencia es la pieza.
                    "pieza_id": informe.pieza_id,
                    "pieza_nombre": (
                        str(informe.parametros.get("pieza_nombre") or "")
                        if informe.tipo == "pieza"
                        else ""
                    ),
                    "creado_en": informe.creado_en.isoformat(),
                    "actualizado_en": estado.get("ejecutado_en"),
                }
            )
        return resumen

    # Filas que enseña una tarjeta de tabla en el dashboard; la copia
    # congelada lleva siempre la tabla entera.
    _FILAS_TARJETA_DASHBOARD = 200

    def _origen_de_salidas(self, proyecto_id: str,
                           salida_ids: list[str]) -> list[dict]:
        """Archivo y cuándo se trajo, para la línea «Origen».

        Cada fuente que alimenta esas salidas, con su nombre y su
        última llegada; sin carga consta sin fecha. Nada se inventa:
        sin fuentes, lista vacía y la pieza dice lo que consta.
        """
        salidas = {s.id: s for s in self.repo.listar_salidas(proyecto_id)}
        origen: list[dict] = []
        vistos: set[str] = set()
        for salida_id in salida_ids:
            salida = salidas.get(salida_id)
            if salida is None:
                continue
            for fuente in self._fuentes_alimentadoras_de_salida(
                    proyecto_id, salida):
                if fuente.id in vistos:
                    continue
                vistos.add(fuente.id)
                carga = self.repo.ultima_carga(fuente.id)
                llego = carga.fecha if carga is not None else None
                origen.append({
                    "nombre": fuente.nombre,
                    "llegada_en": llego.isoformat() if llego else None,
                })
        return origen

    @staticmethod
    def _salidas_ancestras_pieza(evaluacion: dict, pieza_id: str | None) -> list[str]:
        """Tablas cargadas que alimentan a una pieza, por sus cables."""
        if not pieza_id:
            return []
        ancestros = banco_mod.ancestros(pieza_id, evaluacion["cables"])
        return [
            str(item.parametros.get("salida_id") or "")
            for item in evaluacion["piezas"]
            if item.tipo == "elegir_tabla" and item.id in ancestros
        ]

    def _procedencia_detalle_pieza(
        self, proyecto_id: str, informe: Informe, evaluacion: dict
    ) -> list[str]:
        """Procedencia entera de una tarjeta, en llano, línea a línea.

        La línea corta vive en la tarjeta (archivo y cuándo se
        trajo); este detalle se abre desde ahí: qué pieza lo produce,
        de qué tabla cargada sale, qué archivo llegó y cuándo, quién
        lo trajo si consta y cuándo se ejecutó. Lo que no consta se
        dice, no se inventa.
        """
        pieza = next(
            (item for item in evaluacion["piezas"] if item.id == informe.pieza_id),
            None,
        )
        lineas: list[str] = []
        if pieza is not None:
            catalogo = banco_mod.pieza_catalogo(pieza.tipo) or {}
            lineas.append(
                f"Lo produce la pieza «{pieza.nombre}» "
                f"({catalogo.get('titulo', pieza.tipo)}) del banco "
                "de R en Salida, conectada a la pieza Salida a "
                "Dashboard."
            )
            estado = evaluacion["estados"][pieza.id]
            fecha = estado.get("fecha_datos")
            if fecha:
                from datetime import datetime

                momento = datetime.fromisoformat(str(fecha)).astimezone(
                    ZoneInfo("Europe/Madrid")
                )
                lineas.append(
                    "Se ejecutó el "
                    + momento.strftime("%d/%m/%Y a las %H:%M")
                    + "."
                )
        salidas = {s.id: s for s in self.repo.listar_salidas(proyecto_id)}
        listadas = {s["id"]: s for s in self.listar_salidas(proyecto_id)}
        for salida_id in self._salidas_ancestras_pieza(
            evaluacion, informe.pieza_id
        ):
            salida = salidas.get(salida_id)
            if salida is None:
                continue
            listada = listadas.get(salida_id) or {}
            lineas.append(
                f"Sale de la tabla cargada «{listada.get('nombre') or salida.nombre}»."
            )
            fuentes = self._fuentes_alimentadoras_de_salida(proyecto_id, salida)
            if not fuentes:
                lineas.append(
                    "Archivo de origen: no consta ninguna fuente "
                    "conectada a esa tabla en Trabajo."
                )
            for fuente in fuentes:
                carga = self.repo.ultima_carga(fuente.id)
                llego = carga.fecha if carga is not None else None
                quien = str((fuente.detalle or {}).get("traido_por") or "")
                if llego is not None:
                    momento = llego.astimezone(ZoneInfo("Europe/Madrid"))
                    cuando = momento.strftime("%d/%m/%Y a las %H:%M")
                    lineas.append(
                        f"Archivo de origen: «{fuente.nombre}», tal "
                        f"cual llegó, sin tocar. Llegó el {cuando}"
                        + (f", traído por {quien}." if quien else
                           ". Quién lo trajo no consta en este equipo.")
                    )
                else:
                    lineas.append(
                        f"Archivo de origen: «{fuente.nombre}», tal "
                        "cual llegó, sin tocar. Todavía no consta "
                        "ninguna carga suya."
                    )
        if not lineas:
            lineas.append(
                "No consta de dónde sale: la pieza que lo producía "
                "ya no está en el banco."
            )
        return lineas

    def _calculo_tarjeta_pieza(
        self,
        proyecto_id: str,
        informe: Informe,
        evaluacion: dict | None = None,
    ) -> dict:
        """Resultado vigente de una tarjeta enviada desde el banco.

        La tarjeta sabe de qué pieza viene y enseña su resultado tal
        cual se construyó, con procedencia y fecha. Al reejecutar con
        datos nuevos se actualiza sola (las piezas vivas recalculan y
        la cara manda su resultado guardado nuevo); si la pieza queda
        desactualizada se enseña lo último guardado etiquetado como
        antiguo con su fecha, nunca como actual, y si queda en error
        o sin configurar la tarjeta lo dice sin cifras. Comparar grupos
        o contingencia sin R enseña sus descriptivos y supuestos con el
        aviso de que no hay contraste. Sin R, el resto de tarjetas
        funciona perfecto.

        Args:
            proyecto_id: id del proyecto.
            informe: tarjeta de tipo ``pieza``.
            evaluacion: evaluación del banco ya calculada, si la hay
                (el dashboard evalúa una sola vez para todas).

        Returns:
            Dict con tabla entera, avisos, estado de datos con fecha,
            gráfico/texto/cifra/supuestos según la pieza, procedencia
            y si lo enseñado es antiguo o va sin contraste de R.
        """
        evaluacion = evaluacion or self._evaluar_banco(proyecto_id)
        pieza = next(
            (item for item in evaluacion["piezas"] if item.id == informe.pieza_id),
            None,
        )
        nombre_guardado = str(informe.parametros.get("pieza_nombre") or informe.nombre)
        tipo_guardado = str(informe.parametros.get("pieza_tipo") or "")
        catalogo = banco_mod.pieza_catalogo(pieza.tipo if pieza else tipo_guardado) or {}
        procedencia = {
            "pieza_id": informe.pieza_id,
            "pieza_nombre": pieza.nombre if pieza else nombre_guardado,
            "pieza_tipo": pieza.tipo if pieza else tipo_guardado,
            "pieza_titulo": catalogo.get("titulo", "Pieza del banco"),
            "sin_origen": pieza is None,
        }
        base: dict[str, Any] = {
            "tabla": Tabla((), []),
            "avisos": [],
            "total": None,
            "filas_entrada": 0,
            "grafico_banco": None,
            "tabla_coeficientes": None,
            "texto": None,
            "cifra": None,
            "supuestos": [],
            "procedencia": procedencia,
            "origen": self._origen_de_salidas(
                proyecto_id,
                self._salidas_ancestras_pieza(evaluacion, informe.pieza_id),
            ),
            # Solo el cable de cifra a la Salida: tarjeta KPI con
            # su cifra y su etiqueta, no la tabla de la pieza.
            "clase": (
                "cifra"
                if list((informe.parametros or {}).get(
                    "puertos_salida") or []) == ["cifra"]
                else str(catalogo.get("resultado_dashboard")
                         or "tabla")),
            "antiguo": False,
            "sin_contraste_r": False,
            "resumen": "",
        }
        if pieza is None:
            aviso = (
                f"La pieza «{nombre_guardado}» ya no está en el banco de "
                "construcción, así que esta tarjeta queda sin origen y "
                "sin cifras. Quítala del dashboard si ya no la quieres; "
                "sus copias fijas de hoy se conservan con su fecha."
            )
            return {
                **base,
                "avisos": [aviso],
                "estado_datos": _estado_datos("sin_origen", motivo=aviso),
            }
        estado = evaluacion["estados"][pieza.id]
        aptitud = banco_mod.aptitud_dashboard(
            pieza, estado["codigo"], estado["resultado"], estado["motivo"]
        )
        fecha = estado.get("fecha_datos")
        resultado: dict | None = None
        avisos: list[str] = []
        if estado["codigo"] == "al_dia":
            resultado = estado["resultado"]
            estado_datos = _estado_datos("actual", ejecutado_en=fecha)
        elif aptitud["apto"] and aptitud["sin_contraste_r"]:
            # Sin R: descriptivos y supuestos actuales, sin
            # ninguna cifra inferencial inventada.
            resultado = estado["resultado"]
            avisos.append(estado["motivo"])
            estado_datos = _estado_datos(
                "error",
                ejecutado_en=fecha,
                motivo=estado["motivo"],
                etiqueta="⚠ Sin contraste: falta R",
            )
        elif estado["codigo"] == "desactualizada":
            guardado = estado["guardado"]
            if guardado is not None:
                resultado = guardado.datos
                base["antiguo"] = True
                fecha_texto = guardado.creado_en.astimezone(ZoneInfo("Europe/Madrid")).strftime(
                    "%d/%m/%Y a las %H:%M"
                )
                avisos.append(
                    "La pieza está desactualizada: esto es su último "
                    f"resultado guardado, del {fecha_texto}, y ya no es "
                    "el actual. Vuelve al banco en Salida, ejecútala y "
                    "la tarjeta se actualizará con la fecha nueva."
                )
            else:
                avisos.append(
                    "La pieza está desactualizada y todavía no tiene "
                    "resultado guardado que enseñar: " + estado["motivo"]
                )
            estado_datos = _estado_datos(
                "desactualizada", ejecutado_en=fecha, motivo=estado["motivo"]
            )
        elif estado["codigo"] == "sin_configurar":
            avisos.append(
                "La pieza está sin configurar, así que la tarjeta no "
                "enseña cifras: " + estado["motivo"]
            )
            estado_datos = _estado_datos(
                "sin_configurar", ejecutado_en=fecha, motivo=estado["motivo"]
            )
        else:  # error sin resultado enviable
            avisos.append(
                "La pieza tiene un error, así que la tarjeta no "
                "enseña cifras viejas como actuales: " + estado["motivo"]
            )
            estado_datos = _estado_datos("error", ejecutado_en=fecha, motivo=estado["motivo"])
        if resultado is None:
            return {**base, "avisos": avisos, "estado_datos": estado_datos}
        avisos.extend(resultado.get("avisos") or [])
        tabla = banco_mod.tabla_de_resultado(resultado)
        if base["clase"] == "texto":
            texto = str(resultado.get("texto") or "")
            # La copia congelada de un texto es su texto, en una tabla
            # de una columna; en el dashboard se enseña como texto.
            tabla = Tabla((Columna("texto", "texto"),), [{"texto": texto}] if texto else [])
        return {
            **base,
            "tabla": tabla or Tabla((), []),
            "avisos": avisos,
            "filas_entrada": int(resultado.get("filas_entrada") or 0),
            "grafico_banco": resultado.get("grafico"),
            "tabla_coeficientes": resultado.get("tabla_coeficientes"),
            "texto": resultado.get("texto"),
            "cifra": resultado.get("cifra"),
            "supuestos": list(resultado.get("supuestos") or []),
            "sin_contraste_r": bool(aptitud["sin_contraste_r"]),
            "resumen": str(resultado.get("resumen") or ""),
            "estado_datos": estado_datos,
        }

    def _detalle_tarjeta_pieza(
        self,
        proyecto_id: str,
        informe: Informe,
        evaluacion: dict | None = None,
    ) -> dict:
        """Detalle visible de una tarjeta del banco en el dashboard.

        Misma forma que el detalle de un informe, más la procedencia
        (pieza y construcción de la que viene), el gráfico/texto/cifra
        de la pieza y si lo enseñado es antiguo o va sin contraste.
        La tabla se enseña recortada con el conteo reconciliado; la
        copia congelada lleva la tabla entera.
        """
        calculo = self._calculo_tarjeta_pieza(proyecto_id, informe, evaluacion)
        tabla = calculo["tabla"]
        procedencia = calculo["procedencia"]
        avisos = list(calculo["avisos"])
        total_filas = len(tabla.filas)
        filas_visibles = list(tabla.filas[: self._FILAS_TARJETA_DASHBOARD])
        if total_filas > len(filas_visibles):
            avisos.append(
                f"Se enseñan las primeras {len(filas_visibles)} de "
                f"{total_filas} filas; la copia fija de hoy lleva la "
                "tabla entera."
            )
        estado_datos = calculo["estado_datos"]
        # Escaparate: procedencia en llano con proyecto,
        # resumen textual del gráfico con las cifras de la tabla
        # exacta y comparación con el mes anterior solo si hay copia
        # fija real de ese mes.
        proyecto = self.repo.obtener_proyecto(proyecto_id)
        nombre_proyecto = proyecto.nombre if proyecto else ""
        grafico_banco = calculo["grafico_banco"] or {}
        pares = _pares_resumen_grafico_banco(grafico_banco)
        resumen_texto = _resumen_textual_pares(pares) if pares else ""
        comparacion = None
        # Comparación con el mes anterior solo donde la tabla exacta
        # es categoría/valor comparable fila a fila: barras (también
        # horizontales), línea y área. En tarta/embudo/cascada o con
        # grupo, las filas no son la misma cifra y no se compara.
        if pares and grafico_banco.get("tipo") in (
            "barras",
            "barras_horizontales",
            "linea",
            "area",
        ):
            comparacion = self._comparacion_mes_anterior(
                informe.id,
                pares_actuales=pares,
                columnas_etiqueta=[str(grafico_banco.get("columna_x") or "")],
                columna_valor=str(grafico_banco.get("columna_y") or "") or None,
                cifra=f"«{_nombre_comprensible(str(grafico_banco.get('columna_y') or ''))}»",
            )
        return {
            "estado_datos": estado_datos,
            "resumen_texto": resumen_texto,
            "resumen_grafico_lector": (
                _resumen_textual_pares(pares, entero=True)
                if grafico_banco and pares
                else ""
            ),
            "comparacion_mes_anterior": comparacion,
            "roto": estado_datos["codigo"] in ("sin_origen", "sin_configurar")
            or (estado_datos["codigo"] == "error" and not calculo["sin_contraste_r"]),
            "ejecutado_en": estado_datos.get("ejecutado_en"),
            "id": informe.id,
            "nombre": informe.nombre,
            "tipo": informe.tipo,
            "tipo_nombre": NOMBRES_TIPO_INFORME[informe.tipo],
            "salida_id": None,
            "salida_nombre": "",
            "pieza_id": informe.pieza_id,
            "pieza_nombre": procedencia["pieza_nombre"],
            "pieza_tipo": procedencia["pieza_tipo"],
            "pieza_titulo": procedencia["pieza_titulo"],
            "procedencia": procedencia,
            "origen": calculo.get("origen") or [],
            "procedencia_detalle": self._procedencia_detalle_pieza(
                proyecto_id, informe, evaluacion or self._evaluar_banco(proyecto_id)
            ),
            "procedencia_texto": (
                f"Viene de la pieza «{_nombre_comprensible(procedencia['pieza_nombre'])}» "
                f"({procedencia['pieza_titulo']}) del banco de "
                f"construcción en Salida, en tu proyecto «{nombre_proyecto}»."
            ),
            "clase_dashboard": calculo["clase"],
            "cifra_kpi": (
                cifra_kpi_enviada({
                    "cifra": calculo["cifra"],
                    "tabla": {
                        "columnas": _columnas_a_dicts(tabla.columnas),
                        "filas": list(tabla.filas),
                    },
                })
                if calculo["clase"] == "cifra" else None),
            "antiguo": calculo["antiguo"],
            "sin_contraste_r": calculo["sin_contraste_r"],
            "resumen": calculo["resumen"],
            "texto": calculo["texto"],
            "cifra": calculo["cifra"],
            "supuestos": calculo["supuestos"],
            "grafico_banco": calculo["grafico_banco"],
            "tabla_coeficientes": calculo["tabla_coeficientes"],
            "agrupar": [],
            "medida": informe.medida,
            "medida_nombre": NOMBRES_MEDIDA_EXTRA[informe.medida],
            "campo_medida": None,
            "campo_base": None,
            "tabla": {
                "columnas": _columnas_a_dicts(tabla.columnas),
                "filas": filas_visibles,
            },
            "total_filas_tabla": total_filas,
            "grafico": None,
            "total": None,
            "filas_entrada": calculo["filas_entrada"],
            "filas_error": 0,
            "avisos": avisos,
            "aviso": " ".join(avisos) if avisos else None,
            "copias": [
                {
                    "id": copia.id,
                    "fecha": copia.fecha.isoformat(),
                    "destino": copia.destino,
                    "formato": copia.formato,
                }
                for copia in self.repo.listar_copias(informe.id)
            ],
        }

    def _detalle_informe(
        self, proyecto_id: str, informe: Informe, resultados: dict | None = None
    ) -> dict:
        """Construye el detalle visible de un informe con su tabla dinámica.

        Args:
            proyecto_id: id del proyecto.
            informe: informe a detallar.

        Returns:
            Dict con la tabla calculada ahora, gráfico de barras si la
            medida es numérica, total si contar/sumar, avisos y copias
            congeladas con fecha y destino.
        """
        if informe.tipo == "pieza":
            evaluacion = resultados.get("evaluacion_banco") if resultados else None
            return self._detalle_tarjeta_pieza(proyecto_id, informe, evaluacion)
        salida = self.repo.obtener_salida(informe.salida_id)
        try:
            calculo = self._calculo_informe(proyecto_id, informe, resultados)
            tabla = calculo["tabla"]
            tabla_dict = {
                "columnas": _columnas_a_dicts(tabla.columnas),
                "filas": list(tabla.filas),
            }
            avisos = calculo["avisos"]
            total = calculo["total"]
            filas_entrada = calculo["filas_entrada"]
            filas_error = calculo["filas_error"]
            grafico = self._grafico_informe(informe, tabla)
            estado_datos = calculo.get("estado_datos") or _estado_datos("sin_ejecutar")
        except InformeRotoError as error:
            # Estado propio: no es «sin ejecutar» ni el ámbar de cambios
            # sin ejecutar, y no bloquea el resto del dashboard.
            tabla_dict = {"columnas": [], "filas": []}
            avisos = [str(error)]
            total = None
            filas_entrada = 0
            filas_error = 0
            grafico = None
            estado_datos = _estado_datos("informe_roto", motivo=str(error))
        except ValorQueNoEncajaError as error:
            # Cálculo bloqueado por valores que no encajan: el elemento
            # se ve con su error en llano y sin ninguna cifra; el resto
            # del dashboard sigue igual.
            tabla_dict = {"columnas": [], "filas": []}
            avisos = [str(error)]
            total = None
            filas_entrada = 0
            filas_error = 0
            grafico = None
            estado_datos = _estado_datos("error_calculo", motivo=str(error))
        except ValueError as error:
            tabla_dict = {"columnas": [], "filas": []}
            avisos = [str(error)]
            total = None
            filas_entrada = 0
            filas_error = 0
            grafico = None
            estado_datos = _estado_datos("sin_ejecutar", motivo=str(error))
        except Exception:
            # Un valor que desborda el cálculo (p. ej. un entero de 400
            # cifras) avisa en este informe, no bloquea el dashboard.
            tabla_dict = {"columnas": [], "filas": []}
            avisos = [
                "Este informe no se ha podido calcular con los datos "
                "actuales: algún valor es demasiado grande o no encaja. "
                "Revisa la salida o cambia la medida."
            ]
            total = None
            filas_entrada = 0
            filas_error = 0
            grafico = None
            estado_datos = _estado_datos("error")
        # Escaparate: resumen textual con las cifras exactas
        # del gráfico (o de la tabla si no hay gráfico), procedencia
        # en llano con proyecto y comparación con el mes anterior
        # solo contra la copia fija real de ese mes.
        proyecto = self.repo.obtener_proyecto(proyecto_id)
        nombre_proyecto = proyecto.nombre if proyecto else ""
        nombre_salida = self._nombre_visible_salida(proyecto_id, salida) if salida else ""
        pares: list[tuple[str, Any]] = []
        if grafico:
            pares = [
                (str(dato.get("etiqueta")), dato.get("valor"))
                for dato in grafico.get("datos") or []
            ]
        elif tabla_dict["columnas"] and len(tabla_dict["columnas"]) >= 2:
            columna_etiqueta = tabla_dict["columnas"][0]["nombre"]
            columna_valor_tabla = tabla_dict["columnas"][1]["nombre"]
            pares = [
                (str(fila.get(columna_etiqueta)), fila.get(columna_valor_tabla))
                for fila in tabla_dict["filas"]
                if isinstance(fila.get(columna_valor_tabla), int | float)
                and not isinstance(fila.get(columna_valor_tabla), bool)
            ]
        resumen_texto = _resumen_textual_pares(pares)
        medida_nombre = NOMBRES_MEDIDA.get(
            informe.medida, NOMBRES_MEDIDA_EXTRA.get(informe.medida, informe.medida)
        )
        if informe.tipo == "estadistica":
            cifra = f"el resumen de «{informe.campo_medida}»"
        elif informe.tipo == "r":
            cifra = f"la mediana de «{informe.campo_medida}»"
        elif total is not None and informe.medida in ("contar", "sumar"):
            cifra = (
                "las filas contadas"
                if informe.medida == "contar"
                else f"el total de «{informe.campo_medida}»"
            )
        else:
            cifra = f"{medida_nombre.lower()} de «{informe.campo_medida}»"
        comparacion = None
        if pares or total is not None:
            columna_valor = (
                grafico.get("columna")
                if grafico
                else (tabla_dict["columnas"][-1]["nombre"] if tabla_dict["columnas"] else None)
            )
            # El total solo es la suma de los grupos al contar o sumar;
            # en media, mediana o porcentaje el total general se
            # recalcula sobre todas las filas y sumando los grupos de
            # la copia daría otra cifra: ahí se compara grupo a grupo.
            comparacion = self._comparacion_mes_anterior(
                informe.id,
                pares_actuales=pares,
                columnas_etiqueta=(
                    [tabla_dict["columnas"][0]["nombre"]]
                    if informe.tipo == "estadistica" and tabla_dict["columnas"]
                    else list(informe.agrupar)
                ),
                columna_valor=columna_valor,
                cifra=cifra,
                total_actual=(
                    float(total)
                    if total is not None and informe.medida in ("contar", "sumar")
                    else None
                ),
            )
        return {
            "estado_datos": estado_datos,
            "resumen_texto": resumen_texto,
            "resumen_grafico_lector": (
                _resumen_textual_pares(pares, entero=True)
                if grafico and pares
                else ""
            ),
            "comparacion_mes_anterior": comparacion,
            "origen": self._origen_de_salidas(
                proyecto_id, [informe.salida_id] if informe.salida_id else []),
            "procedencia_texto": (
                f"Viene de tu salida «{_nombre_comprensible(nombre_salida)}» "
                f"del proyecto «{nombre_proyecto}»."
                if nombre_salida
                else f"Del proyecto «{nombre_proyecto}»."
            ),
            "roto": estado_datos["codigo"] == "informe_roto",
            "ejecutado_en": estado_datos.get("ejecutado_en"),
            "id": informe.id,
            "nombre": informe.nombre,
            "tipo": informe.tipo,
            "tipo_nombre": NOMBRES_TIPO_INFORME[informe.tipo],
            "salida_id": informe.salida_id,
            "salida_nombre": (self._nombre_visible_salida(proyecto_id, salida) if salida else ""),
            "agrupar": list(informe.agrupar),
            "medida": informe.medida,
            "medida_nombre": NOMBRES_MEDIDA.get(
                informe.medida, NOMBRES_MEDIDA_EXTRA.get(informe.medida, informe.medida)
            ),
            "campo_medida": informe.campo_medida,
            "campo_base": informe.parametros.get("campo_base") or None,
            "tabla": tabla_dict,
            "grafico": grafico,
            "total": total,
            "filas_entrada": filas_entrada,
            "filas_error": filas_error,
            "avisos": avisos,
            "aviso": " ".join(avisos) if avisos else None,
            "copias": [
                {
                    "id": copia.id,
                    "fecha": copia.fecha.isoformat(),
                    "destino": copia.destino,
                    "formato": copia.formato,
                }
                for copia in self.repo.listar_copias(informe.id)
            ],
        }

    @staticmethod
    def _grafico_informe(informe: Informe, tabla: Tabla) -> dict | None:
        """Datos del gráfico de barras que acompaña a la tabla del informe.

        Args:
            informe: informe calculado.
            tabla: tabla agrupada resultante.

        Returns:
            Dict {tipo, columna, datos} si la medida es numérica y hay
            grupos; ``None`` si el gráfico no aportaría (primer/último
            valor de texto, fechas o informe vacío). La tabla sigue siendo
            la fuente exacta de los números.
        """
        if not tabla.filas or not tabla.columnas:
            return None
        if informe.tipo == "estadistica":
            # Conceptos distintos en una misma columna: un gráfico de
            # barras mezclaría peras con manzanas; la tabla manda.
            return None
        # En el análisis con R se grafica la mediana por grupo (segunda
        # columna), no los atípicos de la última.
        columna_medida = tabla.columnas[1] if informe.tipo == "r" else tabla.columnas[-1]
        if columna_medida.tipo not in ("entero", "numero", "porcentaje", "duracion"):
            return None
        datos = []
        for fila in tabla.filas:
            valor = fila.get(columna_medida.nombre)
            if valor is not None and (
                isinstance(valor, bool) or not isinstance(valor, int | float)
            ):
                return None
            etiqueta = " · ".join(
                "sin valor"
                if fila.get(campo) is None or str(fila.get(campo)).strip() == ""
                else str(fila.get(campo))
                for campo in informe.agrupar
            )
            datos.append({"etiqueta": etiqueta, "valor": valor})
        return {
            "tipo": "barras",
            "columna": columna_medida.nombre,
            "tipo_columna": columna_medida.tipo,
            "datos": datos,
        }

    def _validar_definicion_informe(
        self,
        proyecto_id: str,
        nombre: str,
        salida_id: str,
        agrupar: list[str],
        medida: str,
        campo_medida: str | None = None,
        tipo: str = "informe",
        campo_base: str | None = None,
    ) -> tuple[Salida, str, tuple[str, ...], str | None, str, str | None]:
        """Valida nombre, salida, agrupación y medida de un elemento.

        Args:
            proyecto_id: id del proyecto.
            nombre: nombre visible del elemento.
            salida_id: salida de la que salen los datos.
            agrupar: campos de agrupación según el tipo (uno o más en
                informe, el campo de grupo en R, ninguno en estadística).
            medida: una de las medidas en informe; en estadística y
                R la fija el tipo y se ignora la recibida.
            campo_medida: campo medido; vacío solo al contar filas.
            tipo: ``informe``, ``estadistica`` o ``r``.
            campo_base: columna denominador, solo en «porcentaje».

        Returns:
            Tupla (salida, nombre limpio, campos de agrupación, campo de
            medida ya normalizado, medida final, campo base).

        Raises:
            ValueError: si algo no encaja, con el motivo en lenguaje llano.
        """
        salida = self._salida_o_error(proyecto_id, salida_id)
        nombre_visible = self._nombre_visible_salida(proyecto_id, salida)
        nombre_limpio = (nombre or "").strip()
        if not nombre_limpio:
            raise ValueError("Pon un nombre al informe para poder añadirlo.")
        if tipo == "pieza":
            raise ValueError(
                "Una tarjeta del banco no se crea desde aquí: construye "
                "la pieza en Salida y pulsa «Enviar a dashboard»."
            )
        if tipo not in TIPOS_INFORME:
            raise ValueError("El tipo de elemento debe ser «informe», «estadistica» o «r».")
        esquema = {columna.nombre: columna.tipo for columna in salida.esquema}
        if not esquema:
            # Sin ejecutar aún, el esquema sale de la muestra de
            # preparación: crear el informe no ejecuta la transformación.
            muestra = self._ejecutar_muestra(proyecto_id, hasta_nodo_id=salida.nodo_id).get(
                salida.nodo_id
            )
            esquema = {
                columna.nombre: columna.tipo
                for columna in (muestra.tabla.columnas if muestra else ())
            }
        if tipo in ("estadistica", "r"):
            salida_v, nombre_v, campos_v, campo_v, medida_v = (
                self._validar_definicion_estadistica_r(
                    salida,
                    nombre_limpio,
                    agrupar,
                    campo_medida,
                    tipo,
                    esquema,
                    nombre_visible,
                )
            )
            return salida_v, nombre_v, campos_v, campo_v, medida_v, None
        campos = tuple(campo for campo in (agrupar or []) if campo)
        if not campos:
            raise ValueError(
                "Elige al menos un campo para agrupar el informe; "
                "puedes elegir dos o más, sin máximo."
            )
        if len(set(campos)) != len(campos):
            raise ValueError("Los campos de agrupación no se pueden repetir.")
        for campo in campos:
            if campo not in esquema:
                raise ValueError(
                    f"El campo «{campo}» no está en la salida «{nombre_visible}». "
                    "Elige una columna de la salida."
                )
        if medida not in MEDIDAS_INFORME:
            lista = ", ".join(NOMBRES_MEDIDA[item].lower() for item in MEDIDAS_INFORME)
            raise ValueError(f"La medida del informe debe ser una de estas: {lista}.")
        if medida == "contar":
            return salida, nombre_limpio, campos, None, medida, None
        if not campo_medida:
            raise ValueError("Elige el campo que quieres medir en el informe.")
        if campo_medida not in esquema:
            raise ValueError(
                f"El campo «{campo_medida}» no está en la salida «{nombre_visible}». "
                "Elige una columna de la salida."
            )
        if medida in MEDIDAS_NUMERICAS and esquema[campo_medida] not in (
            "entero",
            "numero",
            "porcentaje",
            "duracion",
        ):
            verbo = {
                "sumar": "sumar",
                "media": "sacar la media de",
                "mediana": "sacar la mediana de",
                "percentil_25": "sacar el percentil 25 de",
                "percentil_75": "sacar el percentil 75 de",
                "percentil_90": "sacar el percentil 90 de",
                "media_ponderada": "sacar la media ponderada de",
                "porcentaje": "calcular el porcentaje de",
                "porcentaje_total": "calcular el porcentaje de",
            }[medida]
            raise ValueError(
                f"«{campo_medida}» es de tipo {nombre_visible_tipo(esquema[campo_medida])} "
                f"y no se puede {verbo}. Elige una columna de números "
                "o cambia su tipo en el lienzo."
            )
        base_final: str | None = None
        if medida in ("porcentaje", "media_ponderada"):
            if not campo_base:
                raise ValueError(
                    "Elige la columna respecto a la que quieres el "
                    "porcentaje: por ejemplo, coste como % de ventas."
                    if medida == "porcentaje"
                    else "Elige la columna que hace de peso en la media "
                    "ponderada: por ejemplo, precio medio según las "
                    "unidades vendidas."
                )
            if campo_base not in esquema:
                raise ValueError(
                    f"El campo «{campo_base}» no está en la salida "
                    f"«{nombre_visible}». Elige una columna de la salida."
                )
            if esquema[campo_base] not in ("entero", "numero", "porcentaje", "duracion"):
                raise ValueError(
                    f"«{campo_base}» es de tipo "
                    f"{nombre_visible_tipo(esquema[campo_base])} y no puede "
                    + (
                        "ser el denominador del porcentaje"
                        if medida == "porcentaje"
                        else "hacer de peso en la media ponderada"
                    )
                    + ". Elige una columna de números o cambia su tipo "
                    "en el lienzo."
                )
            base_final = campo_base
        return salida, nombre_limpio, campos, campo_medida, medida, base_final

    @staticmethod
    def _validar_definicion_estadistica_r(
        salida: Salida,
        nombre_limpio: str,
        agrupar: list[str],
        campo_medida: str | None,
        tipo: str,
        esquema: dict[str, str],
        nombre_visible: str,
    ) -> tuple[Salida, str, tuple[str, ...], str | None, str]:
        """Valida un resumen estadístico o un análisis con R.

        Args:
            salida: salida de la que salen los datos.
            nombre_limpio: nombre visible ya limpio.
            agrupar: en R, el campo de grupo; en estadística se ignora.
            campo_medida: columna numérica a resumir.
            tipo: ``estadistica`` o ``r``.
            esquema: columnas de la salida con su tipo.
            nombre_visible: nombre con el que se presenta la salida.

        Returns:
            Tupla (salida, nombre, campos, campo, medida final).

        Raises:
            ValueError: si falta el grupo, el campo no está o no es
                numérico, con el motivo en lenguaje llano.
        """
        campos: tuple[str, ...] = ()
        if tipo == "r":
            elegidos = tuple(campo for campo in (agrupar or []) if campo)
            if len(elegidos) != 1:
                raise ValueError(
                    "Elige el campo por el que quieres agrupar el análisis "
                    "con R: uno solo, por ejemplo el canal."
                )
            if elegidos[0] not in esquema:
                raise ValueError(
                    f"El campo «{elegidos[0]}» no está en la salida "
                    f"«{nombre_visible}». Elige una columna de la salida."
                )
            campos = elegidos
        if not campo_medida:
            raise ValueError("Elige la columna numérica que quieres resumir.")
        if campo_medida not in esquema:
            raise ValueError(
                f"El campo «{campo_medida}» no está en la salida «{nombre_visible}». "
                "Elige una columna de la salida."
            )
        if esquema[campo_medida] not in ("entero", "numero", "porcentaje", "duracion"):
            accion = "resumir estadísticamente" if tipo == "estadistica" else "analizar con R"
            raise ValueError(
                f"«{campo_medida}» es de tipo {nombre_visible_tipo(esquema[campo_medida])} "
                f"y no se puede {accion}. Elige una columna de números "
                "o cambia su tipo en el lienzo."
            )
        medida = "resumen" if tipo == "estadistica" else "analisis_r"
        return salida, nombre_limpio, campos, campo_medida, medida
