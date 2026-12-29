"""Salidas del flujo: resultado, descarga y filas que no encajan.

La salida lleva solo filas buenas; las que no encajan se
descargan aparte con su motivo o se corrigen en Trabajo.
"""

from zoneinfo import ZoneInfo

from etlmaster.dashboard.ejecucion import FILAS_MUESTRA_ALMACEN
from etlmaster.dominio.dominio import DECIMALES_CSV, Salida
from etlmaster.salida.escritores_texto import escribir_csv
from etlmaster.dominio.tipos import Tabla
from etlmaster.trabajo.flujo_validacion import ResultadoNodo
from etlmaster.trabajo.panel_datos import consultar_panel, preparar_resultado

from .comun import (
    _ESCRITORES,
    _FORMATOS_SALIDA,
    _MIMES,
    _columnas_a_dicts,
    _diferencia_esquema,
    _nombre_descarga,
    _plural,
)
from .resumenes import _estado_datos


class _FlujoSalidas:
    @staticmethod
    def _nodos_apartadas(
        nodo_salida_id: str, nodos: list, conexiones: list, completados: dict
    ) -> list[tuple]:
        """Pasos del camino cuyas filas apartadas no llegaron a la salida.

        Una fila apartada vive en el resultado guardado del paso que la
        apartó. Se recogen los pasos que alimentan la salida por su
        salida correcta (si la salida recoge la de error, esas filas
        son la propia salida, no apartadas). Cada paso cuenta una sola
        vez aunque alimente dos ramas que luego se unen. Las apartadas
        que un «Cambiar el tipo» posterior ha recibido para rescatarlas
        no cuentan en su paso de origen: las que sigan sin encajar ya
        viven en la salida de error del propio «Cambiar el tipo», y
        contar las dos sería contar doble las rescatadas.
        Igual con «Apilar»: lleva las apartadas de cada entrada a su
        propia salida de error, así que las entradas no cuentan en su
        origen; si un «Cambiar el tipo» tras la junta las rescata, no
        falta ninguna y no hay aviso (el aviso decía «1 fila
        no ha pasado» con la rescatada ya en la salida).

        Args:
            nodo_salida_id: nodo salida del que se parte.
            nodos: nodos del lienzo.
            conexiones: conexiones del lienzo.
            completados: último resultado completado por nodo.

        Returns:
            Lista de (nodo, resultado guardado) con apartadas, en orden
            de cercanía a la salida.
        """
        nodo_por_id = {nodo.id: nodo for nodo in nodos}
        entradas: dict[str, list] = {}
        for conexion in conexiones:
            entradas.setdefault(conexion.destino_id, []).append(conexion)
        recogidos: list[tuple] = []
        ids_recogidos: set[str] = set()
        visitados = {nodo_salida_id}
        pendientes = [nodo_salida_id]
        while pendientes:
            actual = pendientes.pop(0)
            destino = nodo_por_id.get(actual)
            for conexion in entradas.get(actual, []):
                origen_id = conexion.origen_id
                # «Cambiar el tipo» sobre la rama buena recibe las
                # apartadas de su predecesor: ya no cuentan en origen.
                # «Apilar» las lleva a su propia salida de error: tampoco
                # cuentan en la entrada, cuentan en la junta (o se
                # rescatan después y no falta ninguna).
                rescata = (
                    destino is not None
                    and destino.accion in ("cambiar_tipo", "apilar")
                    and conexion.salida == "correcta"
                )
                if conexion.salida == "correcta" and not rescata and origen_id not in ids_recogidos:
                    guardado = completados.get(origen_id)
                    nodo = nodo_por_id.get(origen_id)
                    if guardado is not None and nodo is not None and guardado.total_filas_error:
                        recogidos.append((nodo, guardado))
                        ids_recogidos.add(origen_id)
                if origen_id not in visitados:
                    visitados.add(origen_id)
                    pendientes.append(origen_id)
        return recogidos

    @classmethod
    def _conteo_apartadas(
        cls, nodo_salida_id: str, nodos: list, conexiones: list, completados: dict
    ) -> tuple[int, int]:
        """Apartadas exactas del camino y cuántas se pueden descargar.

        Los pasos intermedios muy grandes guardan solo una muestra de
        sus filas (conteos exactos, filas recortadas con aviso): la
        descarga aparte lleva las guardadas y se dice cuántas son.

        Args:
            nodo_salida_id: nodo salida del que se parte.
            nodos: nodos del lienzo.
            conexiones: conexiones del lienzo.
            completados: último resultado completado por nodo.

        Returns:
            Par (apartadas exactas, apartadas guardadas descargables).
        """
        total = 0
        descargables = 0
        for _nodo, guardado in cls._nodos_apartadas(nodo_salida_id, nodos, conexiones, completados):
            total += guardado.total_filas_error
            descargables += (
                guardado.total_filas_error
                if guardado.completo
                else min(guardado.total_filas_error, FILAS_MUESTRA_ALMACEN)
            )
        return total, descargables

    def _filas_apartadas_guardadas(
        self,
        proyecto_id: str,
        nodo_salida_id: str,
        nodos: list,
        conexiones: list,
        completados: dict,
    ) -> list[dict]:
        """Filas que no encajan guardadas en el camino, con su motivo.

        Args:
            proyecto_id: id del proyecto.
            nodo_salida_id: nodo salida del que se parte.
            nodos: nodos del lienzo.
            conexiones: conexiones del lienzo.
            completados: último resultado completado por nodo.

        Returns:
            Lista de dicts {fila, columnas_malas, motivo, paso, tipos}
            en orden de cercanía a la salida. En pasos muy grandes puede
            ser solo la muestra guardada; el conteo exacto va aparte.
        """
        filas: list[dict] = []
        for nodo, paso in self._nodos_apartadas(nodo_salida_id, nodos, conexiones, completados):
            con_filas = self.repo.resultado_por_huella(proyecto_id, nodo.id, paso.huella) or paso
            tipos = {columna.nombre: columna.tipo for columna in paso.columnas}
            for error in con_filas.filas_error:
                filas.append(
                    {
                        "fila": dict(error.get("fila") or {}),
                        "columnas_malas": tuple(error.get("columnas_malas") or ()),
                        "motivo": str(error.get("motivo") or ""),
                        "paso": nodo.nombre,
                        "accion": nodo.accion,
                        "tipos": tipos,
                    }
                )
        return filas

    @staticmethod
    def _informe_no_encajan(apartadas: list[dict], exactas: int, origen: str) -> dict | None:
        """Informe llano de valores que no encajan, por columna.

        Args:
            apartadas: filas guardadas con columnas_malas y tipos.
            exactas: filas exactas que no encajan (puede superar a las
                guardadas si un paso muy grande guarda muestra).
            origen: ``muestra`` al conectar o ``ejecucion`` tras ejecutar.

        Returns:
            Dict {filas, filas_guardadas, origen, columnas} o ``None``
            si no hay ninguna. Cada columna trae su tipo, cuántas
            filas guardadas la traen mal y hasta tres ejemplos.
        """
        if not exactas:
            return None
        por_columna: dict[str, dict] = {}
        for apartada in apartadas:
            malas = list(apartada["columnas_malas"])
            if not malas:
                continue
            # Cada fila cuenta una vez, en su primera columna mala: el
            # detalle suma el titular. Si además trae otra columna mala
            # (solapada), se dice en llano sin contar doble (
            # «presupuesto: 2 filas» sumaba 11 sobre un titular de 9).
            columna = malas[0]
            # Tipado y motivo propio del paso son cosas distintas: un
            # NIE que incumple la regla NIF no es «un valor que no es
            # texto» y un conflicto del histórico tampoco
            # Solo es tipado el
            # motivo de partición por tipo (o sin motivo); el resto se
            # explica con su motivo real, en llano y por separado.
            motivo = str(apartada.get("motivo") or "")
            if apartada.get("accion") == "comprobar_calidad":
                clase = "calidad"
            elif not motivo or motivo.startswith("Hay valores que no encajan"):
                clase = "tipado"
            else:
                clase = "motivo"
            entrada = por_columna.setdefault(
                (columna, clase),
                {
                    "columna": columna,
                    "tipo": apartada.get("tipos", {}).get(columna, "texto"),
                    "clase": clase,
                    "motivo": motivo[:160] if clase != "tipado" else "",
                    "filas": 0,
                    "solapadas": 0,
                    "ejemplos": [],
                },
            )
            entrada["filas"] += 1
            if len(malas) > 1:
                entrada["solapadas"] += 1
            ejemplo = apartada["fila"].get(columna)
            texto = "" if ejemplo is None else str(ejemplo)[:60]
            if texto and texto not in entrada["ejemplos"] and len(entrada["ejemplos"]) < 3:
                entrada["ejemplos"].append(texto)
        return {
            "filas": exactas,
            "filas_guardadas": len(apartadas),
            "origen": origen,
            "columnas": list(por_columna.values()),
        }

    def _contexto_salida(self, proyecto_id: str) -> tuple[list, list, dict]:
        """Nodos, conexiones y completados vigentes para una salida.

        Args:
            proyecto_id: id del proyecto.

        Returns:
            Tupla (nodos, conexiones, completados vigentes).
        """
        nodos, conexiones = self.repo.cargar_flujo(proyecto_id)
        completados, _intentos = self._completados_vigentes(
            proyecto_id, nodos, conexiones, self.repo.listar_resultados_paso(proyecto_id)
        )
        return nodos, conexiones, completados

    def informe_no_encajan_salida(self, proyecto_id: str, salida_id: str) -> dict:
        """Informe de valores que no encajan camino de una salida.

        Al conectar aún no hay resultado oficial: se mira la muestra de
        preparación y se dice que es muestra. Si la salida ya se
        ejecutó y está al día, mandan los números reales guardados.

        Args:
            proyecto_id: id del proyecto.
            salida_id: id de la salida.

        Returns:
            Dict {salida_id, nombre, informe} con el informe o ``None``
            si todo encaja. Sin claves de decisión: las filas que no
            encajan no pasan a la salida, sin elección que registrar.

        Raises:
            ValueError: si la salida no existe.
        """
        salida = self._salida_o_error(proyecto_id, salida_id)
        nodos, conexiones, completados = self._contexto_salida(proyecto_id)
        guardado, vigencia = self._guardado_y_vigencia(proyecto_id, salida.nodo_id)
        if guardado is not None and vigencia["codigo"] in ("actual", "parcial"):
            exactas, _guardadas = self._conteo_apartadas(
                salida.nodo_id, nodos, conexiones, completados
            )
            apartadas = self._filas_apartadas_guardadas(
                proyecto_id, salida.nodo_id, nodos, conexiones, completados
            )
            informe = self._informe_no_encajan(apartadas, exactas, "ejecucion")
        else:
            informe = self._informe_no_encajan_muestra(proyecto_id, salida, nodos, conexiones)
        return {
            "salida_id": salida.id,
            "nombre": self._nombre_visible_salida(proyecto_id, salida, nodos, conexiones),
            "informe": informe,
        }

    def _informe_no_encajan_muestra(
        self, proyecto_id: str, salida: Salida, nodos: list, conexiones: list
    ) -> dict | None:
        """Informe sobre la muestra de preparación, etiquetado como tal.

        Args:
            proyecto_id: id del proyecto.
            salida: salida destino.
            nodos: nodos del lienzo.
            conexiones: conexiones del lienzo.

        Returns:
            Informe con origen ``muestra`` o ``None`` si en la muestra
            todo encaja o la muestra no se puede calcular.
        """
        try:
            resultados = self._ejecutar_muestra(proyecto_id, hasta_nodo_id=salida.nodo_id)
        except Exception:
            return None
        nodo_por_id = {nodo.id: nodo for nodo in nodos}
        entradas: dict[str, list] = {}
        for conexion in conexiones:
            entradas.setdefault(conexion.destino_id, []).append(conexion)
        apartadas: list[dict] = []
        visitados = {salida.nodo_id}
        pendientes = [salida.nodo_id]
        recogidos: set[str] = set()
        while pendientes:
            actual = pendientes.pop(0)
            destino = nodo_por_id.get(actual)
            for conexion in entradas.get(actual, []):
                origen_id = conexion.origen_id
                # Como en ejecución: las apartadas que un «Cambiar el
                # tipo» recibe para rescatar, o que «Apilar» lleva a su
                # salida de error, no cuentan en su origen.
                rescata = (
                    destino is not None
                    and destino.accion in ("cambiar_tipo", "apilar")
                    and conexion.salida == "correcta"
                )
                if conexion.salida == "correcta" and not rescata and origen_id not in recogidos:
                    resultado = resultados.get(origen_id)
                    nodo = nodo_por_id.get(origen_id)
                    if resultado is not None and nodo is not None and resultado.filas_error:
                        tipos = {
                            columna.nombre: columna.tipo for columna in resultado.tabla.columnas
                        }
                        for error in resultado.filas_error:
                            apartadas.append(
                                {
                                    "fila": error.fila,
                                    "columnas_malas": error.columnas_malas,
                                    "motivo": error.motivo,
                                    "paso": nodo.nombre,
                                    "accion": nodo.accion,
                                    "tipos": tipos,
                                }
                            )
                        recogidos.add(origen_id)
                if origen_id not in visitados:
                    visitados.add(origen_id)
                    pendientes.append(origen_id)
        return self._informe_no_encajan(apartadas, len(apartadas), "muestra")

    def listar_salidas(self, proyecto_id: str, resultados: dict | None = None) -> list[dict]:
        """Lista las salidas con su resultado guardado y su vigencia.

        Nunca ejecuta: sin ejecutar todavía, la salida enseña 0 filas y
        su estado; con cambios sin ejecutar enseña el resultado anterior
        etiquetado como antiguo.

        Args:
            proyecto_id: id del proyecto.
            resultados: compatibilidad interna; ya no se usa porque el
                resultado sale del almacén, no de re-ejecutar.

        Returns:
            Lista de dicts {id, nodo_id, nombre, nombre_guardado,
            nombre_propio, esquema, num_filas, avisos, estado_datos}:
            ``nombre`` es el visible (el propio si renombró; si no, el
            de su origen sin extensión). Sin mención a filas que no han
            pasado: tras el aviso de 10 s no queda rastro.

        Raises:
            ValueError: si el proyecto no existe.
        """
        self._proyecto_o_error(proyecto_id)
        salidas = self.repo.listar_salidas(proyecto_id)
        nodos, conexiones = self.repo.cargar_flujo(proyecto_id)
        resultados_guardados = self.repo.listar_resultados_paso(proyecto_id)
        vigencia = self._vigencia_nodos(proyecto_id, nodos, conexiones, resultados_guardados)
        completados, _intentos = self._completados_vigentes(
            proyecto_id, nodos, conexiones, resultados_guardados
        )
        visibles = self._nombres_visibles_salidas(proyecto_id, salidas, nodos, conexiones)
        listado = []
        for salida in salidas:
            guardado = completados.get(salida.nodo_id)
            # Sin cargar las filas: el
            # listado solo usa metadatos (columnas, avisos, conteos);
            # cargar 100.000 filas JSON aquí y otra vez en el
            # arranque duplicaba la espera de la primera pantalla.
            estado = vigencia.get(salida.nodo_id, _estado_datos("sin_ejecutar"))
            esquema = tuple(salida.esquema)
            if not esquema and guardado is not None:
                esquema = tuple(guardado.columnas)
            # Sin rastro en la tarjeta: los avisos del paso que
            # apartó filas («han ido a la salida de error») no se
            # enseñan en Salida; el aviso de 10 s es la única mención.
            # El de recuperadas vive en el paso de Trabajo.
            avisos = [
                aviso
                for aviso in (guardado.avisos if guardado else [])
                if "salida de error" not in aviso and "Ha recuperado" not in aviso
            ]
            if estado["codigo"] == "sin_ejecutar":
                avisos.append(
                    "Todavía sin ejecutar. Cuando quieras el resultado, "
                    "pulsa «▶ Ejecutar» en «3 · Trabajo»."
                )
            elif estado["codigo"] in ("cambios_sin_ejecutar", "error"):
                avisos.append(
                    "Esto es el resultado anterior: "
                    + (estado.get("motivo") or "hay cambios sin ejecutar.")
                )
            diferencia = (
                _diferencia_esquema(tuple(salida.esquema), tuple(guardado.columnas))
                if guardado is not None
                else None
            )
            if diferencia:
                avisos.append(
                    diferencia + " Puedes descargar el resultado guardado tal cual; "
                    "ejecuta la transformación cuando quieras las "
                    "columnas nuevas."
                )
            listado.append(
                {
                    "id": salida.id,
                    "nodo_id": salida.nodo_id,
                    "nombre": visibles[salida.id],
                    "nombre_guardado": salida.nombre,
                    "nombre_propio": salida.nombre_propio,
                    "decimal_csv": salida.decimal_csv,
                    "esquema": _columnas_a_dicts(esquema),
                    "esquema_guardado": _columnas_a_dicts(
                        tuple(guardado.columnas) if guardado is not None else ()
                    ),
                    "num_filas": guardado.filas_salida if guardado else 0,
                    "filas_buenas": guardado.filas_salida if guardado else 0,
                    # Cuentas reconciliadas del detalle de la
                    # pestaña activa, desde metadatos guardados y sin
                    # cargar filas; None sin ejecutar (sin cuenta
                    # inventada).
                    "cuentas": self._cuentas_salida(
                        salida.nodo_id, nodos, conexiones, completados, guardado
                    )
                    if guardado is not None and estado["codigo"] != "sin_ejecutar"
                    else None,
                    "esquema_cambiado": bool(diferencia),
                    "aviso_esquema": diferencia,
                    "historico_fotos": self._historico_fotos(proyecto_id, salida.id),
                    "avisos": avisos,
                    "estado_datos": {
                        clave: estado[clave]
                        for clave in (
                            "codigo",
                            "etiqueta",
                            "ejecutado_en",
                            "cambios_sin_ejecutar",
                            "motivo",
                        )
                    },
                }
            )
        return listado

    @classmethod
    def _cuentas_salida(
        cls, nodo_salida_id: str, nodos: list, conexiones: list, completados: dict, guardado
    ) -> dict:
        """Cuentas reconciliadas de una salida desde metadatos guardados.

        Grupos o filas que
        salieron, usadas o agrupadas y apartadas con motivo, sin
        total añadido. ``usadas`` sale del paso que alimenta la
        salida; si ese paso agrupa, son agrupadas
        y lo que sale son grupos. ``apartadas`` suma las del camino
        entero que alimenta la salida por su salida correcta
        (errores y descartadas a propósito, con la misma regla de
        rescate de ``_nodos_apartadas`` para no contar doble lo
        rescatado). Las descartadas guardadas en la propia salida
        son heredadas de su paso anterior y ya cuentan en él, así que no se suman otra
        vez. Nunca se cargan filas: solo conteos exactos guardados.

        Args:
            nodo_salida_id: nodo salida del que se parte.
            nodos: nodos del lienzo.
            conexiones: conexiones del lienzo.
            completados: último resultado completado por nodo.
            guardado: resultado guardado de la propia salida.

        Returns:
            Dict {agrupa, usadas, apartadas, salieron} con cifras
            reales del resultado guardado (el anterior si hay
            cambios sin ejecutar; el estado lo dice al lado).
        """
        nodo_por_id = {nodo.id: nodo for nodo in nodos}
        entradas = [
            conexion
            for conexion in conexiones
            if conexion.destino_id == nodo_salida_id and conexion.salida == "correcta"
        ]
        entradas.sort(key=lambda conexion: conexion.puerto)
        nodo_previo = nodo_por_id.get(entradas[0].origen_id) if entradas else None
        previo = completados.get(entradas[0].origen_id) if entradas else None
        agrupa = bool(nodo_previo is not None and nodo_previo.accion == "agrupar_resumir")
        if previo is not None:
            usadas = max(
                0,
                previo.filas_entrada - previo.total_filas_error - previo.descartadas,
            )
        else:
            usadas = guardado.filas_salida
        # Apartadas del camino: mismo recorrido que
        # _nodos_apartadas, contando también las descartadas a
        # propósito (duplicadas, filtradas), que allí no cuentan
        # porque esa cuenta es solo de filas que no encajan.
        entradas_por_destino: dict[str, list] = {}
        for conexion in conexiones:
            entradas_por_destino.setdefault(conexion.destino_id, []).append(conexion)
        apartadas = 0
        recogidos: set[str] = set()
        visitados = {nodo_salida_id}
        pendientes = [nodo_salida_id]
        while pendientes:
            actual = pendientes.pop(0)
            destino = nodo_por_id.get(actual)
            for conexion in entradas_por_destino.get(actual, []):
                origen_id = conexion.origen_id
                rescata = (
                    destino is not None
                    and destino.accion in ("cambiar_tipo", "apilar")
                    and conexion.salida == "correcta"
                )
                if conexion.salida == "correcta" and not rescata and origen_id not in recogidos:
                    paso = completados.get(origen_id)
                    if paso is not None and (paso.total_filas_error or paso.descartadas):
                        apartadas += paso.total_filas_error + paso.descartadas
                        recogidos.add(origen_id)
                if origen_id not in visitados:
                    visitados.add(origen_id)
                    pendientes.append(origen_id)
        return {
            "agrupa": agrupa,
            "usadas": usadas,
            "apartadas": apartadas,
            "salieron": guardado.filas_salida,
        }

    def _historico_fotos(self, proyecto_id: str, salida_id: str) -> list[dict]:
        """Foto congelada por mes de una salida, con su comparación.

        Todas las fotos guardadas de la salida, de la más antigua a la
        más reciente, sin perder ninguna: fecha, filas y totales de las
        columnas numéricas, cada una con la diferencia frente a la foto
        anterior, su variación en % y el acumulado de los cierres
        guardados. Las cuentas salen de los totales guardados con cada
        foto al congelarla (con 100.000 filas, recargarlas para sumar
        costaba más de un segundo por foto en cada visita a Salida);
        las fotos antiguas sin totales guardados se suman desde sus
        filas congeladas, como antes. Si un total no se puede sumar,
        no se presenta. El % no se
        presenta sin foto anterior o si la anterior sumaba cero: no hay
        base honesta para calcularlo. Dos fotos con la misma fecha son
        una corrección de ese cierre, no dos meses: se marcan con
        ``misma_fecha_que_anterior`` para que la comparación no se lea
        como evolución mensual (certificación corregida en obra, factura
        de energía refacturada, prima regularizada).

        Returns:
            Lista de {nombre, fecha, filas, diferencia_filas,
            misma_fecha_que_anterior, totales} donde totales es
            [{columna, total, diferencia, diferencia_pct, acumulado}].
        """
        fotos = [
            fuente
            for fuente in self.repo.listar_fuentes(proyecto_id)
            if fuente.origen == "foto" and fuente.detalle.get("salida_id") == salida_id
        ]
        fotos.sort(key=lambda f: (str(f.detalle.get("fecha_foto") or ""), f.creado_en))
        historico = []
        totales_antes: dict[str, float] = {}
        acumulados: dict[str, float] = {}
        filas_antes = None
        fecha_antes = None
        for foto in fotos:
            columna_fecha = foto.detalle.get("columna_fecha")
            guardados = foto.detalle.get("totales_foto")
            if isinstance(guardados, dict):
                # Camino rápido: totales y filas guardados al congelar.
                totales_por_columna = guardados
                num_filas = int(foto.detalle.get("num_filas") or 0)
            else:
                carga = self.repo.ultima_carga(foto.id)
                filas = self.repo.filas_de_carga(carga.id) if carga else []
                totales_por_columna = {
                    columna.nombre: self._suma_columna(filas, columna.nombre, columna.tipo)
                    for columna in foto.columnas
                    if columna.nombre != columna_fecha
                    and columna.tipo in ("entero", "numero", "porcentaje", "duracion")
                }
                num_filas = len(filas)
            totales = []
            for columna in foto.columnas:
                if columna.nombre == columna_fecha:
                    continue
                if columna.tipo not in ("entero", "numero", "porcentaje", "duracion"):
                    continue
                total = totales_por_columna.get(columna.nombre)
                if total is None:
                    continue
                total = float(total)
                antes = totales_antes.get(columna.nombre)
                acumulados[columna.nombre] = round(acumulados.get(columna.nombre, 0) + total, 10)
                totales.append(
                    {
                        "columna": columna.nombre,
                        "total": total,
                        "diferencia": (round(total - antes, 10) if antes is not None else None),
                        "diferencia_pct": (
                            round((total - antes) / abs(antes) * 100, 2) if antes else None
                        ),
                        "acumulado": acumulados[columna.nombre],
                    }
                )
                totales_antes[columna.nombre] = total
            fecha_foto = foto.detalle.get("fecha_foto")
            historico.append(
                {
                    "nombre": foto.nombre,
                    "fecha": fecha_foto,
                    "misma_fecha_que_anterior": bool(fecha_foto and fecha_foto == fecha_antes),
                    "filas": num_filas,
                    "diferencia_filas": (
                        num_filas - filas_antes if filas_antes is not None else None
                    ),
                    "totales": totales,
                }
            )
            filas_antes = num_filas
            fecha_antes = fecha_foto
        return historico

    def _resultado_salida(self, proyecto_id: str, salida: Salida) -> ResultadoNodo:
        """Resultado guardado de una salida, sin re-ejecutar en silencio.

        Args:
            proyecto_id: id del proyecto.
            salida: salida cuyo resultado se pide.

        Returns:
            Resultado guardado entero (las salidas siempre van enteras).

        Raises:
            ValueError: si la salida nunca se ejecutó, en llano.
        """
        guardado, vigencia = self._guardado_y_vigencia(proyecto_id, salida.nodo_id)
        if guardado is None:
            raise ValueError(
                f"La salida «{self._nombre_visible_salida(proyecto_id, salida)}» "
                "todavía no tiene resultado: "
                "pulsa «▶ Ejecutar» en «3 · Trabajo»."
            )
        return self._resultado_nodo_desde_guardado(guardado)

    def _tabla_salida(self, proyecto_id: str, salida: Salida) -> Tabla:
        """Tabla del resultado guardado de una salida.

        Args:
            proyecto_id: id del proyecto.
            salida: salida cuyo resultado se pide.

        Returns:
            Tabla guardada al ejecutar.

        Raises:
            ValueError: si la salida nunca se ejecutó.
        """
        return self._resultado_salida(proyecto_id, salida).tabla

    def resultado_salida(
        self,
        proyecto_id: str,
        salida_id: str,
        limite: int = 100,
        desde: int = 0,
        buscar: str = "",
        solo_errores: bool = False,
        ordenar: str = "",
        direccion: str = "asc",
        columna_total: str = "",
    ) -> dict:
        """Panel de datos de una salida: solo las filas que lleva.

        Sin mención a las que no pasaron: el conteo es el de
        la salida y esas filas se corrigen en «3 · Trabajo».

        Args:
            proyecto_id: id del proyecto.
            salida_id: id de la salida.
            limite: máximo de filas de la página.
            desde: primera fila de la página, desde 0.
            buscar: texto a buscar en cualquier columna, sin acentos.
            solo_errores: si solo se enseñan las filas de error.
            ordenar: columna por la que ordenar; vacío, orden de número.
            direccion: ``asc`` o ``desc``.
            columna_total: columna de los totales; vacío, sin totales.

        Returns:
            Dict del panel con nombre, origen, estado_datos, la consulta
            resuelta y avisos.

        Raises:
            ValueError: si la salida no existe o algún parámetro no vale,
                en lenguaje llano.
        """
        salida = self._salida_o_error(proyecto_id, salida_id)
        self._validar_paginacion(limite, desde)
        guardado, vigencia = self._guardado_y_vigencia(proyecto_id, salida.nodo_id)
        if guardado is None:
            # Nunca ejecutada: estado vacío útil, sin inventar filas ni
            # alimentar la salida con la muestra de preparación.
            datos = preparar_resultado(tuple(salida.esquema), [], [])
            panel = consultar_panel(
                datos,
                limite=limite,
                desde=desde,
                buscar=buscar,
                solo_errores=solo_errores,
                ordenar=ordenar,
                direccion=direccion,
                columna_total=columna_total,
            )
            nodos, conexiones = self.repo.cargar_flujo(proyecto_id)
            nodo_salida = next((n for n in nodos if n.id == salida.nodo_id), None)
            origen = (
                self._origen_nodo(nodo_salida, nodos, conexiones)[1]
                if nodo_salida is not None
                else "Resultado de la salida"
            )
            return {
                "nombre": self._nombre_visible_salida(proyecto_id, salida, nodos, conexiones),
                "origen": origen,
                "estado_datos": _estado_datos(
                    "sin_ejecutar",
                    motivo=(
                        vigencia.get("motivo")
                        or "Pulsa «▶ Ejecutar» en «3 · Trabajo»."
                    ),
                ),
                **panel,
                "avisos": [
                    "Esta salida todavía no tiene resultado. Ve a "
                    "«3 · Trabajo» y pulsa «▶ Ejecutar»."
                ],
            }
        resultado = self._resultado_nodo_desde_guardado(guardado)
        # El panel de la salida enseña solo las filas que lleva la
        # salida: si entraron 7 y pasaron 5, dice 5 y no menciona las
        # que no pasaron. Esas viven en «3 · Trabajo».
        datos = preparar_resultado(
            tuple(resultado.tabla.columnas),
            list(resultado.tabla.filas),
            [],
        )
        panel = consultar_panel(
            datos,
            limite=limite,
            desde=desde,
            buscar=buscar,
            solo_errores=solo_errores,
            ordenar=ordenar,
            direccion=direccion,
            columna_total=columna_total,
        )
        nodos, conexiones = self.repo.cargar_flujo(proyecto_id)
        nodo_salida = next((n for n in nodos if n.id == salida.nodo_id), None)
        if nodo_salida is not None:
            _nombre, origen = self._origen_nodo(nodo_salida, nodos, conexiones)
        else:
            origen = "Resultado de la salida"
        return {
            "nombre": self._nombre_visible_salida(proyecto_id, salida, nodos, conexiones),
            "origen": origen,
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
            **panel,
            "avisos": [
                aviso
                for aviso in resultado.avisos
                if "salida de error" not in aviso and "Ha recuperado" not in aviso
            ],
        }

    def descargar_salida(
        self,
        proyecto_id: str,
        salida_id: str,
        formato: str,
        *,
        confirmar_antiguo: bool = False,
        decimal_csv: str | None = None,
    ) -> tuple[bytes, str, str]:
        """Descarga el resultado guardado de una salida como archivo.

        Al día descarga sin más. Con cambios sin ejecutar solo descarga
        el resultado anterior si se confirma expresamente, y el nombre
        del archivo lleva su fecha para que no se confunda con lo nuevo.
        Nunca ejecutada no descarga nada. El nombre lleva siempre la
        fecha de la ejecución (Europe/Madrid): la descarga de cada mes
        no sobrescribe la del mes anterior en descargas.

        Args:
            proyecto_id: id del proyecto.
            salida_id: id de la salida.
            formato: csv, xlsx, ods, json, xml, tsv, jsonl, yaml, html,
                sqlite, avro, parquet, feather u orc.
            confirmar_antiguo: ``True`` solo si el usuario aceptó
                descargar el resultado anterior sabiendo su fecha.
            decimal_csv: solo para CSV, «coma» o «punto»; sin
                elección manda la recordada en esta salida, y la
                elección expresa queda recordada para la próxima.

        Returns:
            Tupla (bytes, nombre de archivo, tipo MIME).

        Raises:
            ValueError: si la salida no existe, el formato no se admite
                o falta ejecutar/confirmar, en llano.
        """
        salida = self._salida_o_error(proyecto_id, salida_id)
        nombre_visible = self._nombre_visible_salida(proyecto_id, salida)
        formato = (formato or "").lower()
        if formato not in _ESCRITORES:
            raise ValueError(f"Solo puedes descargar la salida como {_FORMATOS_SALIDA}.")
        decimal_elegido = salida.decimal_csv
        if formato == "csv" and decimal_csv is not None:
            decimal_elegido = str(decimal_csv).strip().lower()
            if decimal_elegido not in DECIMALES_CSV:
                raise ValueError(
                    "Los decimales del CSV tienen que ir con coma o "
                    "con punto: elige una de las dos. No se ha "
                    "descargado nada.")
        guardado, vigencia = self._guardado_y_vigencia(proyecto_id, salida.nodo_id)
        if guardado is None:
            raise ValueError(
                f"La salida «{nombre_visible}» todavía no tiene resultado "
                "que descargar: pulsa «▶ Ejecutar» en "
                "«3 · Trabajo»."
            )
        fecha_ejecucion = guardado.creado_en.astimezone(ZoneInfo("Europe/Madrid")).strftime(
            "%Y-%m-%d"
        )
        nombre = f"{nombre_visible} {fecha_ejecucion}"
        constancia_antiguo = ""
        diferencia = _diferencia_esquema(tuple(salida.esquema), tuple(guardado.columnas))
        if vigencia["codigo"] != "actual":
            fecha = guardado.creado_en.astimezone(ZoneInfo("Europe/Madrid"))
            if not confirmar_antiguo:
                raise ValueError(
                    f"La salida «{nombre_visible}» tiene cambios sin "
                    f"ejecutar: lo guardado es del {fecha.strftime('%d/%m/%Y a las %H:%M')}. "
                    + (f"{diferencia} " if diferencia else "")
                    + "Ejecuta la transformación para descargar lo nuevo, o "
                    "confirma que quieres el resultado anterior con su fecha."
                )
            nombre = f"{nombre_visible} (resultado del {fecha.strftime('%Y-%m-%d %H-%M')})"
            constancia_antiguo = (
                f" Era el resultado anterior, del {fecha.strftime('%d/%m/%Y a las %H:%M')}, "
                "descargado tras confirmarlo expresamente."
                + (f" {diferencia}" if diferencia else "")
            )
        # La descarga lleva el resultado guardado entero: si el guardado
        # de la salida viniera recortado, se recarga por huella.
        guardado_entero = (
            self.repo.resultado_por_huella(proyecto_id, salida.nodo_id, guardado.huella) or guardado
        )
        # La salida es siempre el resultado guardado limpio: solo filas
        # buenas, sin excepción.
        resultado_entero = self._resultado_nodo_desde_guardado(guardado_entero)
        tabla = resultado_entero.tabla
        contenido = (
            escribir_csv(tabla, decimal_elegido)
            if formato == "csv" else _ESCRITORES[formato](tabla))
        if formato == "csv" and decimal_elegido != salida.decimal_csv:
            # La elección queda recordada por esta salida, como
            # el resto de sus ajustes; solo tras escribir bien.
            self.repo.guardar_decimal_csv_salida(
                salida.id, decimal_elegido)
        num_filas = len(tabla.filas)
        apartadas = resultado_entero.errores_previos
        constancia_apartadas = (
            f" No incluye {apartadas} "
            f"{_plural(apartadas, 'fila apartada', 'filas apartadas')} "
            "en pasos anteriores, que quedaron fuera de esta salida."
            if apartadas
            else ""
        )
        self._actividad_segura(
            proyecto_id,
            f"Salida «{nombre_visible}» descargada en {formato.upper()} con "
            f"{num_filas} {_plural(num_filas, 'fila', 'filas')}"
            + (f", decimales con {decimal_elegido}."
               if formato == "csv" else ".")
            + constancia_apartadas
            + constancia_antiguo,
            self._ahora(),
        )
        return (
            contenido,
            _nombre_descarga(nombre, formato),
            _MIMES[formato],
        )
