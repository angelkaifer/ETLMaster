"""Arranque del Dashboard: piezas desde el resultado vigente.

Las cifras de arranque salen del resultado guardado de cada
salida, con su perfil y su límite declarados.
"""

import json
import threading
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from typing import Any

from etlmaster.dashboard.arranque_base import cache_de_perfil, reutilizar_perfil
from etlmaster.dashboard.arranque_componer import componer_arranque
from etlmaster.dashboard.arranque_interaccion import filtros_para_pieza, interaccion_de_definicion
from etlmaster.dashboard.arranque_perfil import perfilar_salida, refrescar_filtro_periodo
from etlmaster.dashboard.arranque_pieza import calcular_pieza_arranque
from etlmaster.dashboard.limites import (
    FILAS_MUESTRA_PANEL,
    FILAS_SEGUIR_SEGURO,
    aplicar_salida_limite,
    claves_y_medidas_agregar,
    indices_muestra_repartida,
    modo_efectivo_limite,
    supera_limite_filas,
    texto_aviso_limite,
)

from .comun import _columnas_a_dicts
from .resumenes import _cadencia_dias_fuente, _cadencia_propuesta, _estado_datos
from .secretos import _de_donde_fuente


class _Arranque:
    # Tope de la caché por huella: ver __init__. Es el límite de
    # Llegada (500.000): dentro del límite la salida se carga una
    # vez y la comparten todas las piezas y peticiones.
    _MAX_FILAS_CACHE_DASHBOARD = 500_000

    _MAX_SALIDAS_CACHE_DASHBOARD = 4

    def _cache_dashboard_obtener(
            self, proyecto_id: str, salida_id: str,
            huella: str | None) -> dict | None:
        if not huella:
            return None
        clave = (proyecto_id, salida_id, huella)
        with self._cerrojo_cache_dashboard:
            entrada = self._cache_salidas_dashboard.pop(clave, None)
            if entrada is not None:
                # LRU: la recién usada es la última en salir.
                self._cache_salidas_dashboard[clave] = entrada
            return entrada

    def _cache_dashboard_guardar(
            self, proyecto_id: str, salida_id: str,
            huella: str | None, filas: list) -> dict | None:
        if not huella or len(filas) > self._MAX_FILAS_CACHE_DASHBOARD:
            return None
        clave = (proyecto_id, salida_id, huella)
        with self._cerrojo_cache_dashboard:
            entrada = self._cache_salidas_dashboard.pop(clave, None)
            if entrada is None:
                entrada = {"filas": filas, "perfil": None,
                           "cache_parseo": None,
                           "cerrojo_perfil": threading.Lock()}
            self._cache_salidas_dashboard[clave] = entrada
            while (
                len(self._cache_salidas_dashboard)
                > self._MAX_SALIDAS_CACHE_DASHBOARD
                or sum(len(e["filas"]) for e in
                       self._cache_salidas_dashboard.values())
                > self._MAX_FILAS_CACHE_DASHBOARD
            ):
                # Sale la menos reciente; nunca la que se acaba de
                # guardar (es la última y cabe por sí sola).
                self._cache_salidas_dashboard.pop(
                    next(iter(self._cache_salidas_dashboard)))
            return entrada

    def _perfil_de_salida(self, salida: dict) -> dict:
        """Perfil de la salida, reutilizado si la huella no cambió.

        La salida de ``_salidas_finales_para_arranque`` lleva la
        huella interna del resultado guardado; sin huella (salidas
        compuestas en pruebas u otros caminos) se perfila como
        siempre. Al reutilizar se refresca lo volátil (nombre,
        estado, fuentes, retención) para no congelar la frescura.
        """
        entrada = salida.get("_cache_dashboard")
        if entrada is None:
            return perfilar_salida(salida)
        # Vuelo único también al perfilar: las piezas llegan en
        # paralelo y perfilar 500.000 filas nueve veces a la vez
        # era la otra mitad del atasco; la primera perfila y las
        # demás reutilizan el mismo perfil.
        with entrada.setdefault("cerrojo_perfil", threading.Lock()):
            if (
                entrada.get("perfil") is not None
                # Columnas o descartes por columna distintos
                # reperfilan: el perfil declara sanas/rotas
                # desde ahí.
                and entrada.get("columnas") == salida.get("columnas")
                and entrada.get("columnas_con_descartes")
                == salida.get("columnas_con_descartes")
            ):
                return reutilizar_perfil(
                    entrada["perfil"], salida,
                    entrada.get("cache_parseo"))
            perfil = perfilar_salida(salida)
            entrada["perfil"] = perfil
            entrada["cache_parseo"] = cache_de_perfil(perfil)
            entrada["columnas"] = deepcopy(salida.get("columnas"))
            entrada["columnas_con_descartes"] = dict(
                salida.get("columnas_con_descartes") or {})
            return perfil

    def _filas_salida_dashboard(self, proyecto_id: str, salida,
                                guardado):
        """Filas de una salida final, cargadas una sola vez.

        Devuelve (filas, entrada_cache, muestra_cargada, guardado).
        Por encima del tope seguro viaja solo la muestra guardada
        declarada; dentro, la carga entera es vuelo único por
        huella: las peticiones de piezas en paralelo esperan a la
        primera y aciertan en caché, en vez de cargar cada una
        las 500.000 filas JSON de la base a la vez.
        """
        muestra_cargada = bool(
            guardado is not None and guardado.completo
            and guardado.filas_salida > FILAS_SEGUIR_SEGURO)
        if muestra_cargada:
            if guardado.filas:
                filas_muestra = [
                    dict(guardado.filas[i]) for i in
                    indices_muestra_repartida(
                        len(guardado.filas), FILAS_MUESTRA_PANEL)]
            else:
                filas_muestra = self.repo.filas_de_resultado_muestra(
                    guardado.id,
                    indices_muestra_repartida(
                        guardado.filas_salida, FILAS_MUESTRA_PANEL))
            return filas_muestra, None, True, guardado
        if guardado is None:
            return [], None, False, guardado
        clave = (proyecto_id, salida.id, guardado.huella)
        with self._cerrojo_cache_dashboard:
            cerrojo = self._cargas_dashboard.setdefault(
                clave, threading.Lock())
        with cerrojo:
            entrada_cache = self._cache_dashboard_obtener(
                proyecto_id, salida.id, guardado.huella)
            if entrada_cache is not None:
                return (entrada_cache["filas"], entrada_cache,
                        False, guardado)
            if not guardado.filas:
                con_filas = self.repo.resultado_por_huella(
                    proyecto_id, salida.nodo_id, guardado.huella)
                if con_filas is not None:
                    guardado = con_filas
            filas_salida = [dict(fila) for fila in guardado.filas]
            entrada_cache = self._cache_dashboard_guardar(
                proyecto_id, salida.id, guardado.huella, filas_salida)
            return filas_salida, entrada_cache, False, guardado

    def _con_salida_limite(self, salida: dict, perfil: dict,
                           modo: str | None,
                           origen: str | None = None):
        """Salida efectiva con su perfil y declaración.

        Sin elección por encima manda la muestra guardada declarada
«seguir» solo hasta el tope seguro y por
        encima cae a muestra diciendo por qué, nunca calcula
        entero en silencio. Agregar una salida que no se cargó
        entera (> tope seguro) recorre la BD en flujo UNA vez por
        resultado guardado: el agregado se cachea y lo comparten
        piezas y recargas. Al volver dentro del
        límite la elección de la banda caduca y restaura enteras
la muestra de espera sigue con su origen.
        """
        total = int(salida.get("num_filas") or len(salida.get("filas") or []))
        aviso = (texto_aviso_limite(total, modo)
                 if supera_limite_filas(total) else None)
        efectivo = modo_efectivo_limite(total, modo, origen)
        if efectivo == "agregar" and salida.get("_resultado_id"):
            claves, medidas = claves_y_medidas_agregar(perfil)
            clave_cache = (
                salida["_resultado_id"], total, perfil.get("temporal"),
                tuple(claves), tuple(medidas),
                tuple(c["nombre"]
                      for c in salida.get("columnas") or []))
            # El cerrojo cubre la pasada: dos peticiones a la vez
            # no recorren el millón dos veces; la segunda entra ya
            # con el agregado cacheado.
            with self._cerrojo_agregado_limite:
                guardado = self._cache_agregado_limite.pop(
                    clave_cache, None)
                if guardado is not None:
                    self._cache_agregado_limite[clave_cache] = guardado
                    filas_agregadas, declaracion = guardado
                    salida2 = {
                        **salida,
                        "filas": filas_agregadas,
                        "num_filas": len(filas_agregadas),
                        "completo": True,
                        "_limite_modo": "agregar",
                        "_total_real": total,
                        "_muestra_cargada": False,
                    }
                else:
                    filas_iter = None
                    if salida.get("_muestra_cargada"):
                        filas_iter = \
                            self.repo.iterar_filas_de_resultado(
                                salida["_resultado_id"])
                    salida2, declaracion, _aviso = \
                        aplicar_salida_limite(
                            salida, perfil, modo,
                            filas_iter=filas_iter, origen=origen)
                    self._cache_agregado_limite[clave_cache] = (
                        salida2["filas"], declaracion)
                    while len(self._cache_agregado_limite) > 4:
                        self._cache_agregado_limite.pop(
                            next(iter(self._cache_agregado_limite)))
        else:
            salida2, declaracion, _aviso = aplicar_salida_limite(
                salida, perfil, modo, origen=origen)
        if declaracion is None:
            return salida, perfil, None, aviso
        perfil2 = perfilar_salida(salida2)
        for clave in ("nombre", "salida_id", "estado_datos",
                      "fuentes_alimentadoras", "retencion_cargas"):
            if clave in perfil:
                perfil2[clave] = perfil[clave]
        perfil2["limite_modo"] = efectivo
        perfil2["limite_total_real"] = total
        if efectivo == "agregar":
            # La banda y la procedencia hablan del total real, no
            # del número de grupos; el conteo de la pieza sí cuenta
            # grupos porque calcula sobre las filas agregadas.
            perfil2["num_filas"] = total
        return salida2, perfil2, declaracion, aviso

    @staticmethod
    def _declarar_limite_en_datos(datos: dict, declaracion: str | None,
                                  aviso: str | None, modo: str | None):
        """La declaración de límite acompaña a la cifra."""
        if declaracion:
            datos["avisos"] = [*(datos.get("avisos") or []), declaracion]
            datos.setdefault("extras", {})["limite"] = {
                "salida": modo, "declaracion": declaracion}
        elif aviso:
            datos.setdefault("extras", {})["limite"] = {
                "salida": modo, "aviso": aviso}
        return datos

    def _calcular_pieza_compartido(
            self, cache_local: dict, pieza: dict, salida: dict,
            perfil: dict, seleccion: Any,
            filtros_extra: list[dict] | None = None,
            comparacion: dict | None = None) -> dict:
        """Cálculo de pieza sin repetir lo idéntico.

        Piezas con la misma salida,
        opciones/receta, periodo, filtros y comparación dan los
        mismos datos; se calcula una vez y cada pieza recibe su
        copia (mutar una no toca otra).: con
        resultado guardado también se comparte entre peticiones
        (las tandas de un panel de 60 no recalculan el mismo
        indicador seis veces); la clave lleva el id del resultado,
        así que datos nuevos son resultado nuevo y ninguna cifra
        vieja sobrevive.
        """
        # La procedencia/frescura de la
        # pieza es volátil (llegada, cadencia vencida, estado) y
        # la clave no la llevaba: al vencer la cadencia, la
        # cabecera decía fuente tarde y la tabla exacta seguía
        # enseñando la procedencia cacheada («llegó hoy», «al
        # día»). Lo volátil entra en la clave; sin cambios de
        # frescura la caché acierta igual que antes.
        estado_datos = perfil.get("estado_datos") or {}
        fuentes_clave = perfil.get("fuentes_alimentadoras")
        if not isinstance(fuentes_clave, list):
            fuentes_clave = salida.get("fuentes_alimentadoras") or []
        ahora_clave = datetime.now(UTC)

        def _tarde_clave(fuente: dict) -> bool:
            cadencia = fuente.get("cadencia_dias")
            llegada_txt = fuente.get("llegada_en")
            if (not isinstance(cadencia, int)
                    or isinstance(cadencia, bool)
                    or not 1 <= cadencia <= 365
                    or fuente.get("origen") == "foto"
                    or not llegada_txt):
                return False
            try:
                llegada = datetime.fromisoformat(
                    str(llegada_txt).replace("Z", "+00:00"))
            except ValueError:
                return False
            if llegada.tzinfo is None:
                llegada = llegada.replace(tzinfo=UTC)
            # Tarde como en _resumen_llegada: pasó la cadencia
            # sin carga nueva (en el límite exacto aún no).
            return ahora_clave > llegada + timedelta(days=cadencia)

        frescura_clave = (
            estado_datos.get("codigo"),
            estado_datos.get("etiqueta"),
            estado_datos.get("ejecutado_en"),
            estado_datos.get("solo_recarga_identica"),
            tuple(
                (f.get("nombre"), f.get("origen"),
                 f.get("llegada_en"), f.get("cadencia_dias"),
                 bool(f.get("recarga_identica")),
                 _tarde_clave(f))
                for f in fuentes_clave if isinstance(f, dict)),
        )
        clave = (
            salida.get("id"),
            salida.get("_limite_modo"),
            salida.get("num_filas"),
            frescura_clave,
            json.dumps(pieza.get("opciones") or {}, sort_keys=True,
                       default=str),
            pieza.get("tipo"),
            json.dumps(seleccion, sort_keys=True, default=str),
            json.dumps(filtros_extra or [], sort_keys=True,
                       default=str),
            json.dumps(comparacion, sort_keys=True, default=str),
        )
        datos = cache_local.get(clave)
        clave_global = None
        if datos is None and salida.get("_resultado_id"):
            clave_global = (salida.get("_resultado_id"), *clave)
            # Vuelo único: si otra tanda ya calcula esta misma
            # pieza, se espera su resultado en vez de recalcular
            # sobre las mismas 100.000 filas en paralelo.
            while datos is None:
                with self._cerrojo_cache_dashboard:
                    datos = self._cache_piezas_dashboard.get(
                        clave_global)
                    if datos is not None:
                        break
                    espera = self._piezas_en_calculo.get(clave_global)
                    if espera is None:
                        espera = threading.Event()
                        self._piezas_en_calculo[clave_global] = espera
                        break
                espera.wait()
            if datos is None:
                try:
                    datos = calcular_pieza_arranque(
                        pieza, salida, perfil, seleccion,
                        filtros_extra=filtros_extra,
                        comparacion=comparacion)
                except BaseException:
                    with self._cerrojo_cache_dashboard:
                        self._piezas_en_calculo.pop(clave_global, None)
                    espera.set()
                    raise
                with self._cerrojo_cache_dashboard:
                    if len(self._cache_piezas_dashboard) >= 256:
                        self._cache_piezas_dashboard.clear()
                    self._cache_piezas_dashboard[clave_global] = datos
                    self._piezas_en_calculo.pop(clave_global, None)
                espera.set()
        if datos is None:
            datos = calcular_pieza_arranque(
                pieza, salida, perfil, seleccion,
                filtros_extra=filtros_extra, comparacion=comparacion)
        cache_local[clave] = datos
        # Siempre copia: quien rellena puede añadir avisos a los
        # datos de una pieza sin contaminar a sus duplicadas.
        return deepcopy(datos)

    def _salidas_finales_para_arranque(self, proyecto_id: str) -> list[dict]:
        """Salidas finales con sus filas guardadas, sin ejecutar nada.

        Lee el resultado guardado al ejecutar (como el resto del
        Dashboard): abrir la pantalla nunca ejecuta en silencio.
        """
        salidas = self.repo.listar_salidas(proyecto_id)
        nodos, conexiones = self.repo.cargar_flujo(proyecto_id)
        resultados = self.repo.listar_resultados_paso(proyecto_id)
        vigencia = self._vigencia_nodos(proyecto_id, nodos, conexiones, resultados)
        huellas = self._huellas_actuales(proyecto_id, nodos, conexiones)
        completados, _intentos = self._completados_vigentes(
            proyecto_id, nodos, conexiones, resultados, huellas
        )
        visibles = self._nombres_visibles_salidas(proyecto_id, salidas, nodos, conexiones)
        # Fuentes alimentadoras de cada salida (recorrido
        # inverso desde su nodo; una fuente no conectada no cuenta)
        # con la llegada de su última carga ya guardada en cargas.
        fuentes_por_id = {f.id: f for f in self.repo.listar_fuentes(proyecto_id)}
        ultima_por_fuente = {
            fid: self.repo.ultima_carga(fid) for fid in fuentes_por_id
        }
        # Historial de cargas por alimentadora (orden de
        # llegada), acotado a las 20 más recientes con total
        # declarado; caché por fuente porque varias salidas pueden
        # compartirla. Solo lectura: abrir el panel no pide nada.
        historial_por_fuente: dict[
            str, tuple[list[dict], int, tuple[int, int] | None]] = {}

        def _historial(
            fuente_id: str,
        ) -> tuple[list[dict], int, tuple[int, int] | None]:
            if fuente_id not in historial_por_fuente:
                cargas = self.repo.listar_cargas(fuente_id)
                recientes = list(reversed(cargas[-20:]))
                historial_por_fuente[fuente_id] = (
                    [
                        {
                            "fecha": carga.fecha.isoformat(),
                            "num_filas": carga.num_filas,
                            "aviso_total": carga.aviso_total,
                            "es_ultima": indice == 0,
                        }
                        for indice, carga in enumerate(recientes)
                    ],
                    len(cargas),
                    # Propuesta de cadencia sobre TODAS las
                    # cargas, no solo las 20 enseñadas.
                    _cadencia_propuesta(cargas),
                )
            return historial_por_fuente[fuente_id]
        entrantes: dict[str, list[str]] = {}
        for conexion in conexiones:
            entrantes.setdefault(conexion.destino_id, []).append(conexion.origen_id)
        hijos: dict[str, list[str]] = {}
        for nodo in nodos:
            if nodo.padre_id:
                hijos.setdefault(nodo.padre_id, []).append(nodo.id)
        nodo_por_id = {nodo.id: nodo for nodo in nodos}

        def _alimentadoras(nodo_salida_id: str) -> list[dict]:
            vistos: set[str] = set()
            fuentes_vistas: set[str] = set()
            pila = [nodo_salida_id]
            encontradas: list[dict] = []
            while pila:
                actual = pila.pop()
                if actual in vistos:
                    continue
                vistos.add(actual)
                nodo = nodo_por_id.get(actual)
                if nodo is not None and nodo.tipo == "fuente" and nodo.fuente_id:
                    fuente = fuentes_por_id.get(nodo.fuente_id)
                    if fuente is not None and fuente.id not in fuentes_vistas:
                        fuentes_vistas.add(fuente.id)
                        carga = ultima_por_fuente.get(fuente.id)
                        llegada = carga.fecha.isoformat() if carga else None
                        historial, historial_total, propuesta = _historial(
                            fuente.id)
                        cadencia = _cadencia_dias_fuente(fuente)
                        # Sin "id": el id técnico de la fuente no
                        # viaja en el payload; el
                        # panel no lo usa ni lo enseña.
                        encontradas.append({
                            "nombre": fuente.nombre,
                            "origen": fuente.origen,
                            # Origen concreto en llano (lista
                            # blanca, sin secretos) e historial.
                            "de_donde": _de_donde_fuente(fuente),
                            "historial": historial,
                            "historial_total": historial_total,
                            # Cadencia declarada y,
                            # solo sin declarar y sin ser foto,
                            # propuesta desde el historial con su
                            # base; no se aplica sin confirmación.
                            "cadencia_dias": cadencia,
                            "cadencia_propuesta_dias": (
                                propuesta[0]
                                if propuesta and cadencia is None
                                and fuente.origen != "foto" else None),
                            "cadencia_propuesta_cargas": (
                                propuesta[1]
                                if propuesta and cadencia is None
                                and fuente.origen != "foto" else None),
                            "llegada_en": llegada,
                            # Quién trajo el archivo, si
                            # consta (con cuenta); en local va
                            # vacío y la nota dice «no consta en
                            # este equipo», sin inventar.
                            "traido_por": str(
                                (fuente.detalle or {}).get(
                                    "traido_por") or "") or None,
                            "num_filas": carga.num_filas if carga else None,
                            "aviso_total": carga.aviso_total if carga else None,
                            "sin_cargar": carga is None,
                            # Qué puede hacer
                            # «Actualizar ahora» con esta fuente,
                            # declarado sin id técnico ni secretos:
                            # directa / contrasena / archivo / foto /
                            # no_en_servidor / sin_conexion.
                            "reconsulta": self._clase_reconsulta(fuente),
                            "tabla_bd": (
                                str((fuente.detalle or {}).get("tabla") or "")
                                if fuente.origen == "base_datos" else ""
                            ),
                            # Access puede llevar contraseña o no:
                            # vacía vale y se intenta leer igual.
                            "contrasena_opcional": bool(
                                fuente.origen == "base_datos"
                                and str((fuente.detalle or {}).get(
                                    "tipo") or "") == "access"),
                            # Con llave guardada no se pide
                            # contraseña al actualizar; sin valor.
                            "llave_guardada": (
                                self._llave_marcada_guardada(fuente)),
                            "recarga_identica": bool(
                                llegada
                                and (fuente.detalle or {}).get(
                                    "recarga_identica_en") == llegada
                            ),
                        })
                pila.extend(entrantes.get(actual) or [])
                pila.extend(hijos.get(actual) or [])
                if nodo is not None and nodo.padre_id:
                    pila.append(nodo.padre_id)
            return encontradas
        def _ancestros(nodo_salida_id: str) -> set[str]:
            vistos: set[str] = set()
            pila = [nodo_salida_id]
            while pila:
                actual = pila.pop()
                if actual in vistos:
                    continue
                vistos.add(actual)
                pila.extend(entrantes.get(actual) or [])
                pila.extend(hijos.get(actual) or [])
                nodo = nodo_por_id.get(actual)
                if nodo is not None and nodo.padre_id:
                    pila.append(nodo.padre_id)
            return vistos

        def _componentes_sin_carga(valor: Any) -> Any:
            # La huella encadenada incluye el id de la carga: una
            # recarga idéntica la cambia aunque los datos sean los
            # mismos. Para certificar «solo idéntica» se comparan
            # los componentes de cada ancestro sin ese id y sin la
            # huella de entrada (que lo arrastra); contenido,
            # columnas, acción, parámetros y fecha de negocio sí
            # cuentan, así un paso editado a la vez no se esconde.
            if isinstance(valor, dict):
                return {
                    clave: _componentes_sin_carga(item)
                    for clave, item in valor.items()
                    if clave not in ("carga_id", "huella")
                }
            if isinstance(valor, list):
                return [_componentes_sin_carga(item) for item in valor]
            return valor

        def _solo_recarga_identica(
            nodo_salida_id: str, alimentadoras: list[dict], estado: dict
        ) -> bool:
            """Lo único posterior a ejecutar es recarga idéntica.

            La cabecera y el chip no
            prometen un cambio que no existe, pero solo cuando de
            verdad no hay otro cambio sin ejecutar.
            """
            if estado.get("codigo") != "cambios_sin_ejecutar":
                return False
            ejecutado = estado.get("ejecutado_en")
            if not ejecutado:
                return False
            try:
                momento_ej = datetime.fromisoformat(
                    str(ejecutado).replace("Z", "+00:00"))
            except ValueError:
                return False
            if momento_ej.tzinfo is None:
                momento_ej = momento_ej.replace(tzinfo=UTC)
            ahora = self._ahora()
            identicas = 0
            for fuente in alimentadoras:
                llegada = fuente.get("llegada_en")
                if not llegada:
                    continue
                try:
                    momento = datetime.fromisoformat(
                        str(llegada).replace("Z", "+00:00"))
                except ValueError:
                    return False
                if momento.tzinfo is None:
                    momento = momento.replace(tzinfo=UTC)
                if momento > ahora:
                    return False
                if momento > momento_ej:
                    if not fuente.get("recarga_identica"):
                        return False
                    identicas += 1
            if not identicas:
                return False
            for nodo_id in _ancestros(nodo_salida_id):
                nodo = nodo_por_id.get(nodo_id)
                if nodo is not None and nodo.padre_id:
                    continue  # dentro de caja: manda su caja
                guardado = completados.get(nodo_id)
                actual = huellas.get(nodo_id)
                if guardado is None or actual is None:
                    return False
                if _componentes_sin_carga(guardado.componentes) != \
                        _componentes_sin_carga(actual[0]):
                    return False
            return True

        # Descartes atribuidos por columna
        # desde las filas de error guardadas de los pasos vigentes
        # (columnas_malas). Sin esto el perfil declaraba sanas
        # fecha/importe con 26/80 filas descartadas por ellas.
        # Solo se cargan los pasos con errores propios.
        columnas_con_descartes: dict[str, int] = {}
        # La salida hereda las filas de error de su paso anterior:
        # contarlas en los dos duplicaba la atribución (26 por
        # columna en vez de 13). Manda el paso que las apartó.
        tipos_nodo = {nodo.id: nodo.tipo for nodo in nodos}
        pasos_con_errores = [
            paso for paso in completados.values()
            if tipos_nodo.get(paso.nodo_id) != "salida"
        ] or list(completados.values())
        for paso in pasos_con_errores:
            if not paso.total_filas_error:
                continue
            con_errores = paso
            if not paso.filas_error:
                con_errores = self.repo.resultado_por_huella(
                    proyecto_id, paso.nodo_id, paso.huella) or paso
            for error in con_errores.filas_error:
                if error.get("descartada"):
                    continue
                for columna_mala in error.get("columnas_malas") or ():
                    columnas_con_descartes[str(columna_mala)] = (
                        columnas_con_descartes.get(str(columna_mala), 0) + 1)
        finales = []
        for salida in salidas:
            guardado = completados.get(salida.nodo_id)
            # Filas cargadas una sola vez por huella y compartidas
            # entre peticiones en paralelo (vuelo único): nadie
            # muta estas filas (el productor solo lee) y lo volátil
            # se compone de nuevo abajo. Por encima del tope seguro
            # viaja solo la muestra guardada declarada.
            (filas_salida, entrada_cache, muestra_cargada,
             guardado) = self._filas_salida_dashboard(
                proyecto_id, salida, guardado)
            estado = vigencia.get(salida.nodo_id, _estado_datos("sin_ejecutar"))
            alimentadoras = _alimentadoras(salida.nodo_id)
            cuentas_camino = (
                self._cuentas_salida(
                    salida.nodo_id, nodos, conexiones, completados, guardado
                )
                if guardado
                else None
            )
            columnas = tuple(guardado.columnas) if guardado else tuple(salida.esquema)
            finales.append(
                {
                    "id": salida.id,
                    "nombre": visibles[salida.id],
                    "columnas": _columnas_a_dicts(columnas),
                    "filas": filas_salida,
                    # Interno: entrada de caché por huella para
                    # reutilizar el perfil; no viaja en el payload
                    # (las finales solo viven dentro del servicio).
                    "_cache_dashboard": entrada_cache,
                    "num_filas": guardado.filas_salida if guardado else 0,
                    # Entrada y descartadas del camino entero que
                    # alimenta la salida (las mismas cuentas que
                    # enseña la etapa Salida): cada paso cuenta las
                    # suyas una vez. Desde el guardado de la propia
                    # salida salía «1 de 6» cuando se descartaron 2
                    # de 7, porque la salida solo heredaba las del
                    # último paso.
                    "filas_entrada": (
                        cuentas_camino["usadas"] + cuentas_camino["apartadas"]
                        if cuentas_camino
                        else 0
                    ),
                    "descartadas": (
                        cuentas_camino["apartadas"] if cuentas_camino else 0
                    ),
                    "columnas_con_descartes": dict(columnas_con_descartes),
                    "completo": (bool(guardado.completo)
                                 and not muestra_cargada) if guardado
                    else False,
                    "_muestra_cargada": muestra_cargada,
                    "_resultado_id": guardado.id if guardado else None,
                    "estado_datos": {
                        **{
                            clave: estado[clave]
                            for clave in ("codigo", "etiqueta", "ejecutado_en")
                        },
                        "solo_recarga_identica": _solo_recarga_identica(
                            salida.nodo_id, alimentadoras, estado),
                    },
                    "fuentes_alimentadoras": alimentadoras,
                    # Retención vigente para declararla en el
                    # panel (0 = se conservan todas las cargas).
                    "retencion_cargas": int(self.retencion_cargas or 0),
                }
            )
        return finales

    def _arranque_dashboard(self, proyecto_id: str, salida_id: str | None = None,
                            sin_cifras: bool = False) -> dict:
        """Arranque dinámico desde una salida final elegida.

        Sin elección, la principal es la primera salida con filas
        guardadas; con ``salida_id`` se compone desde esa (con
        varias salidas, todas se mencionan y se puede elegir). Sin
        ninguna con filas, el arranque dice el primer paso y no
        finge cifras.
        """
        finales = self._salidas_finales_para_arranque(proyecto_id)
        if salida_id:
            principal = next((s for s in finales if s["id"] == salida_id), None)
            if principal is None:
                raise ValueError("Esa salida ya no está en el proyecto.")
        else:
            principal = next((s for s in finales if s["filas"]), None)
        if principal is None:
            principal = finales[0] if finales else {
                "id": None, "nombre": "Sin salidas", "columnas": [],
                "filas": [], "num_filas": 0, "completo": False,
                "estado_datos": {"codigo": "sin_ejecutar",
                                 "etiqueta": "Sin ejecutar",
                                 "ejecutado_en": None},
            }
        arranque = componer_arranque(
            principal, self._perfil_de_salida(principal))
        # Las propuestas viajan ya calculadas con TODO el periodo y
        # su motivo lo declara; al aceptarlas se guarda solo su
        # receta y la pieza seguirá el filtro de periodo del panel.
        cache_piezas: dict = {}
        for propuesta in arranque["propuestas"]:
            if sin_cifras:
                # Armazón de primera pintura:
                # la propuesta se anuncia sin su cifra; llega con
                # el panel completo, no se finge calculada.
                propuesta["pieza"]["datos"] = {"calculando": True}
                continue
            try:
                # Sin elección por encima manda la muestra:
                # la propuesta no enseña el total exacto en silencio.
                sal_c, per_c, dec_c, av_c = self._con_salida_limite(
                    principal, arranque["perfil"], None)
                propuesta["pieza"]["datos"] = \
                    self._declarar_limite_en_datos(
                        self._calcular_pieza_compartido(
                            cache_piezas, propuesta["pieza"], sal_c,
                            per_c, "todo"), dec_c, av_c, None)
            except (ValueError, TypeError, KeyError):
                propuesta["pieza"]["datos"] = {}
        arranque["salidas"] = [
            {
                "id": s["id"],
                "nombre": s["nombre"],
                "num_filas": s["num_filas"],
                "con_filas": bool(s["filas"]),
                "principal": s["id"] == principal["id"],
            }
            for s in finales
        ]
        # Contexto, perfil y propuestas de CADA salida con filas: un
        # panel compuesto desde «clientes» habla de clientes en su
        # cabecera, su guía y sus propuestas, no de la principal.
        por_salida = {}
        for otra in finales:
            # También sin filas: un
            # panel de una salida sin ejecutar habla de su reloj,
            # no del de la principal.
            if otra["id"] == principal["id"]:
                compuesto = arranque
            else:
                compuesto = componer_arranque(
                    otra, self._perfil_de_salida(otra))
                for propuesta in compuesto["propuestas"]:
                    if sin_cifras:
                        propuesta["pieza"]["datos"] = {
                            "calculando": True}
                        continue
                    try:
                        sal_c, per_c, dec_c, av_c = \
                            self._con_salida_limite(
                                otra, compuesto["perfil"], None)
                        propuesta["pieza"]["datos"] = \
                            self._declarar_limite_en_datos(
                                self._calcular_pieza_compartido(
                                    cache_piezas, propuesta["pieza"],
                                    sal_c, per_c, "todo"),
                                dec_c, av_c, None)
                    except (ValueError, TypeError, KeyError):
                        propuesta["pieza"]["datos"] = {}
            por_salida[otra["id"]] = {
                "hay_datos": compuesto["hay_datos"],
                "motivo": compuesto["motivo"],
                "contexto": compuesto["contexto"],
                "perfil": compuesto["perfil"],
                "propuestas": compuesto["propuestas"],
            }
        arranque["por_salida"] = por_salida
        # Para rellenar las piezas sin recargar filas de la BD ni
        # reperfilar la principal; dashboard lo retira antes
        # de devolver el payload.
        arranque["_finales"] = {s["id"]: s for s in finales}
        return arranque

    def _rellenar_piezas_arranque(self, paneles: list[dict],
                                  proyecto_id: str,
                                  finales: dict | None = None,
                                  perfiles: dict | None = None) -> list[dict]:
        """Recalcula al cargar las cifras de las piezas del arranque.

        La definición guardada solo lleva la receta; si la salida ya
        no está, la pieza lo dice en su hueco sin tumbar la pantalla.
        """
        perfiles = dict(perfiles or {})
        cache_piezas: dict = {}
        for panel in paneles:
            definicion = panel["definicion"]
            interaccion = interaccion_de_definicion(definicion)
            error_recorte_personal = None
            try:
                # Vista del aviso guardada: la referencia personal
                # se resuelve por dentro igual que en pantalla
                # Si el aviso ya no existe, se declara en
                # la pieza y el panel no se tumba.
                interaccion = self._interaccion_con_recorte_personal(
                    proyecto_id, interaccion)
            except ValueError as error:
                error_recorte_personal = (
                    "El recorte personal del aviso que dejaste "
                    "puesto ya no se puede reaplicar (" + str(error)
                    + ") Las cifras se enseñan sin ese recorte; "
                    "quita la vista del aviso o crea el aviso de "
                    "nuevo.")
            seleccion = interaccion["seleccion_periodo"]
            for filtro in definicion.get("filtros") or []:
                receta_f = (filtro.get("opciones") or {}).get("arranque") or {}
                if receta_f.get("rol") == "filtro_periodo":
                    # El select marca su caducado contra los datos de
                    # hoy: opciones vivas y «(caducado)» si el periodo
                    # guardado ya no existe, sin perder la selección.
                    if finales is None:
                        finales = {
                            s["id"]: s
                            for s in self._salidas_finales_para_arranque(
                                proyecto_id
                            )
                        }
                    salida_f = finales.get(receta_f.get("salida_id"))
                    if salida_f is not None and salida_f["filas"]:
                        if salida_f["id"] not in perfiles:
                            perfiles[salida_f["id"]] = self._perfil_de_salida(salida_f)
                        refrescar_filtro_periodo(
                            filtro, perfiles[salida_f["id"]]
                        )
            for pieza in definicion.get("piezas") or []:
                receta = (pieza.get("opciones") or {}).get("arranque") or {}
                if not receta.get("rol"):
                    continue
                if finales is None:
                    finales = {
                        s["id"]: s
                        for s in self._salidas_finales_para_arranque(proyecto_id)
                    }
                salida = finales.get(receta.get("salida_id"))
                if salida is None or not salida["filas"]:
                    pieza["datos"] = {
                        "avisos": [], "supuestos": [], "resumen": None,
                        "cuentas": None, "cifra": None,
                        "texto": "La salida de la que salía esta pieza ya "
                                 "no tiene filas guardadas. Pulsa "
                                 "«▶ Ejecutar transformación» en este "
                                 "Dashboard o quita la pieza; el resto "
                                 "sigue igual.",
                        "aviso": True, "motivo": "sin_salida", "nivel": "ambar",
                    }
                    continue
                if salida["id"] not in perfiles:
                    perfiles[salida["id"]] = self._perfil_de_salida(salida)
                # La salida guardada manda también al
                # cargar el panel y en la foto de exportación.
                salida_calc, perfil_calc, declaracion_lim, aviso_lim = \
                    self._con_salida_limite(
                        salida, perfiles[salida["id"]],
                        interaccion.get("salida_limite"),
                        interaccion.get("salida_limite_origen"))
                try:
                    pieza["datos"] = self._declarar_limite_en_datos(
                        self._calcular_pieza_compartido(
                            cache_piezas, pieza, salida_calc,
                            perfil_calc, seleccion,
                            filtros_extra=filtros_para_pieza(
                                interaccion, pieza),
                            comparacion=interaccion["comparacion"],
                        ),
                        declaracion_lim, aviso_lim,
                        interaccion.get("salida_limite"))
                    # Título automático al día en el payload:
                    # si la receta cambió, el título guardado viejo no
                    # promete otra cifra; el manual se respeta.
                    automatico = (pieza["datos"].get("extras") or {}).get(
                        "titulo_automatico")
                    if automatico and not receta.get("titulo_manual"):
                        pieza["titulo"] = automatico
                    if error_recorte_personal:
                        pieza["datos"]["avisos"] = [
                            *(pieza["datos"].get("avisos") or []),
                            error_recorte_personal]
                except (ValueError, TypeError, KeyError):
                    pieza["datos"] = {
                        "avisos": [], "supuestos": [], "resumen": None,
                        "cuentas": None, "cifra": None,
                        "texto": "Esta pieza no se ha podido recalcular "
                                 "con las columnas actuales de su salida. "
                                 "Quítala o compone de nuevo desde "
                                 "«Calcular»; el resto sigue igual.",
                        "aviso": True, "motivo": "sin_salida", "nivel": "ambar",
                    }
        return paneles
