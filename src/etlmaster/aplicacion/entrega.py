"""Salida a Dashboard al ejecutar el banco.

Conectar a la pieza Salida y ejecutar es todo el gesto: al terminar,
el Dashboard lleva exactamente lo conectado, una tarjeta por pieza.
Sin hoja, sin casillas y sin botón de enviar.
"""

from typing import Any
from zoneinfo import ZoneInfo

from etlmaster.banco_r import banco as banco_mod
from etlmaster.dashboard.paneles_definicion import (
    MAX_PIEZAS_PANEL,
    validar_definicion,
)
from etlmaster.dashboard.paneles_enviados import (
    definicion_arranque_enviados,
    rol_propio_pieza_enviada,
)
from etlmaster.dominio.informes import Informe

from .comun import _nuevo_id, _plural
from .resumenes import _MESES_ES, _variacion_texto


class _Entrega:
    def _sincronizar_salida_dashboard(
        self, proyecto_id: str, evaluacion: dict
    ) -> dict:
        """Deja el Dashboard exactamente con lo conectado a la Salida.

        Cada pieza conectada por cable a una pieza «Salida a
        Dashboard» tiene su tarjeta vinculada: se crea con el nombre
        de la pieza o se actualiza la suya, también si la pieza ha
        fallado (su tarjeta dice el fallo y las demás se actualizan
        igual). La tarjeta de lo que ya no está conectado se retira,
        con aviso, y sale también de los paneles guardados; sus
        copias fijas se conservan. Los informes que no son del banco
        no se tocan.

        Args:
            proyecto_id: id del proyecto.
            evaluacion: evaluación del banco ya ejecutada.

        Returns:
            Dict {mensaje, resultados, retiradas, avisos} con las
            cuentas que cuadran: el mensaje cuenta los resultados
            que llegaron y, si alguna pieza falló, también cuántas
            han fallado, sin darlas por resultados.
        """
        conectados = self._conectados_salida(evaluacion)
        puertos_salida = self._puertos_salida(evaluacion)
        piezas = {pieza.id: pieza for pieza in evaluacion["piezas"]}
        tarjetas = self._tarjetas_pieza(proyecto_id)
        resultados: list[dict] = []
        for pieza_id in evaluacion["orden"]:
            if pieza_id not in conectados:
                continue
            pieza = piezas[pieza_id]
            estado = evaluacion["estados"][pieza_id]
            aptitud = banco_mod.aptitud_dashboard(
                pieza, estado["codigo"], estado["resultado"], estado["motivo"]
            )
            existente = tarjetas.get(pieza_id)
            if existente is None:
                nombre = pieza.nombre
                titulo_propio = False
                creada = True
            else:
                # El título cambiado en la propia tarjeta manda; si
                # nunca se cambió ahí, la tarjeta sigue el nombre de
                # la pieza.
                titulo_propio = bool(
                    (existente.parametros or {}).get("titulo_propio")
                ) or existente.nombre != str(
                    (existente.parametros or {}).get("pieza_nombre") or ""
                )
                nombre = existente.nombre if titulo_propio else pieza.nombre
                creada = False
            tarjeta = Informe(
                id=existente.id if existente else _nuevo_id(),
                proyecto_id=proyecto_id,
                salida_id=None,
                nombre=nombre,
                agrupar=(),
                medida="pieza",
                campo_medida=None,
                creado_en=existente.creado_en if existente else self._ahora(),
                tipo="pieza",
                parametros={
                    "pieza_nombre": pieza.nombre,
                    "pieza_tipo": pieza.tipo,
                    "titulo_propio": titulo_propio,
                    "puertos_salida": puertos_salida.get(
                        pieza.id, []),
                },
                pieza_id=pieza.id,
            )
            self.repo.guardar_informe(tarjeta)
            resultados.append({
                "pieza_id": pieza.id,
                "informe_id": tarjeta.id,
                "nombre": tarjeta.nombre,
                "creada": creada,
                "fallo": not aptitud["apto"],
                "motivo": "" if aptitud["apto"] else aptitud["motivo"],
                "_tarjeta": tarjeta,
            })
        retiradas: list[dict] = []
        for pieza_id, tarjeta in tarjetas.items():
            if pieza_id in conectados:
                continue
            self.repo.borrar_informe(tarjeta.id)
            retiradas.append({
                "pieza_id": pieza_id,
                "informe_id": tarjeta.id,
                "nombre": tarjeta.nombre,
            })
        avisos = self._sincronizar_paneles_salida(
            proyecto_id, evaluacion, resultados, retiradas
        )
        for retirada in retiradas:
            avisos.append(
                f"«{retirada['nombre']}» ya no está conectado a la "
                "pieza Salida: su tarjeta se ha retirado del "
                "Dashboard. Sus copias fijas se conservan."
            )
        fallos = [r for r in resultados if r["fallo"]]
        if fallos:
            avisos.append(
                f"{len(fallos)} "
                f"{_plural(len(fallos), 'pieza ha fallado', 'piezas han fallado')}: "
                + ", ".join(f"«{r['nombre']}»" for r in fallos)
                + ". Su tarjeta lo dice en el Dashboard y las demás "
                "se han actualizado igual."
            )
        # El titular distingue lo que llegó de lo que falló: con
        # fallos no hay «✓» ni se cuentan como resultados las
        # tarjetas que dicen el fallo.
        buenos = len(resultados) - len(fallos)
        if not fallos:
            mensaje = (
                f"✓ {len(resultados)} "
                f"{_plural(len(resultados), 'resultado', 'resultados')} "
                "en el Dashboard"
            )
        elif buenos == 0:
            mensaje = (
                "0 resultados en el Dashboard; "
                f"{len(fallos)} "
                f"{_plural(len(fallos), 'pieza ha fallado', 'piezas han fallado')}"
            )
        else:
            mensaje = (
                f"{buenos} "
                f"{_plural(buenos, 'resultado', 'resultados')} "
                "en el Dashboard y "
                f"{len(fallos)} "
                f"{_plural(len(fallos), 'pieza ha fallado', 'piezas han fallado')}"
            )
        self._registrar_actividad(
            proyecto_id,
            mensaje + ". " + " ".join(avisos) if avisos else mensaje + ".",
            self._ahora(),
        )
        for resultado in resultados:
            resultado.pop("_tarjeta", None)
        return {
            "mensaje": mensaje,
            "resultados": resultados,
            "retiradas": retiradas,
            "avisos": avisos,
        }

    def _sincronizar_paneles_salida(
        self,
        proyecto_id: str,
        evaluacion: dict,
        resultados: list[dict],
        retiradas: list[dict],
    ) -> list[str]:
        """Mete y saca tarjetas de los paneles guardados, sin mover lo demás.

        Sin panel guardado no hace falta: el Dashboard compone su
        panel desde las tarjetas. Con panel guardado, la tarjeta que
        no está en ningún panel entra en el primero, debajo de lo que
        ya hay y solo con su pieza; la retirada sale de todos los
        paneles, y las piezas que acompañaban a una conectada sin
        ser ella —las cifras y la tabla de sus pasos previos— se
        retiran con aviso. Lo compuesto a mano no se toca.

        Returns:
            Avisos en llano (panel lleno, acompañantes retirados).
        """
        paneles = self.repo.listar_paneles_dashboard(proyecto_id)
        if not paneles:
            return []
        avisos: list[str] = []
        ids_retirados = {r["informe_id"] for r in retiradas}
        rol_propio: dict[str, str | None] = {}
        for resultado in resultados:
            detalle = self._detalle_tarjeta_pieza(
                proyecto_id, resultado["_tarjeta"], evaluacion
            )
            rol_propio[resultado["informe_id"]] = \
                rol_propio_pieza_enviada(detalle)
        nombres = {r["informe_id"]: r["nombre"] for r in resultados}
        avisadas: set[str] = set()
        en_panel: set[str] = set()
        for panel in paneles:
            definicion = validar_definicion(panel["definicion"])
            piezas = definicion.get("piezas") or []

            def sobra(pieza: dict) -> bool:
                if not isinstance(pieza, dict):
                    return False
                informe_id = pieza.get("informe_id")
                if informe_id in ids_retirados:
                    return True
                propio = rol_propio.get(str(informe_id))
                if propio is None:
                    return False
                rol = (
                    (pieza.get("opciones") or {}).get("enviado") or {}
                ).get("rol")
                return bool(rol) and rol != propio

            quedan = [pieza for pieza in piezas if not sobra(pieza)]
            for pieza in piezas:
                if sobra(pieza) and \
                        pieza.get("informe_id") in nombres and \
                        pieza["informe_id"] not in avisadas:
                    avisadas.add(pieza["informe_id"])
                    avisos.append(
                        f"«{nombres[pieza['informe_id']]}» se queda "
                        "solo con la pieza conectada a la Salida: "
                        "lo que la acompañaba en el panel, de sus "
                        "pasos previos, se ha retirado."
                    )
            en_panel.update(
                str(pieza.get("informe_id"))
                for pieza in quedan
                if isinstance(pieza, dict) and pieza.get("informe_id")
            )
            if len(quedan) != len(piezas):
                self.guardar_panel_dashboard(
                    proyecto_id,
                    panel["id"],
                    definicion={**definicion, "piezas": quedan},
                    motivo="Salida a Dashboard",
                    permitir_mover_bloqueadas=True,
                )
        nuevas = [r for r in resultados if r["informe_id"] not in en_panel]
        if not nuevas:
            return avisos
        primero = self.repo.obtener_panel_dashboard(paneles[0]["id"])
        definicion = validar_definicion(primero["definicion"])
        piezas = list(definicion.get("piezas") or [])
        fondo = max(
            (p["posicion"]["y"] + p["posicion"]["alto"] for p in piezas),
            default=0,
        )
        ids_usados = {str(p.get("id")) for p in piezas}
        for resultado in nuevas:
            detalle = self._detalle_tarjeta_pieza(
                proyecto_id, resultado["_tarjeta"], evaluacion
            )
            composicion = definicion_arranque_enviados([detalle])
            entrantes = composicion.get("piezas") or []
            if len(piezas) + len(entrantes) > MAX_PIEZAS_PANEL:
                avisos.append(
                    f"«{resultado['nombre']}» está en el Dashboard, "
                    "pero el panel ya tiene el máximo de piezas: "
                    "añádela desde «+ Añade una pieza» cuando quites "
                    "alguna."
                )
                continue
            for entrante in entrantes:
                entrante = dict(entrante)
                entrante["posicion"] = {
                    **entrante["posicion"],
                    "y": entrante["posicion"]["y"] + fondo,
                }
                base = str(entrante["id"])
                candidato = base
                sufijo = 2
                while candidato in ids_usados:
                    candidato = f"{base[:72]}-{sufijo}"
                    sufijo += 1
                entrante["id"] = candidato
                ids_usados.add(candidato)
                piezas.append(entrante)
            fondo = max(
                (p["posicion"]["y"] + p["posicion"]["alto"] for p in piezas),
                default=0,
            )
        if len(piezas) != len(definicion.get("piezas") or []):
            self.guardar_panel_dashboard(
                proyecto_id,
                primero["id"],
                definicion={**definicion, "piezas": piezas},
                motivo="Salida a Dashboard",
                permitir_mover_bloqueadas=True,
            )
        return avisos

    def _comparacion_mes_anterior(
        self,
        informe_id: str,
        *,
        pares_actuales: list[tuple[str, Any]],
        columnas_etiqueta: list[str],
        columna_valor: str | None,
        cifra: str,
        total_actual: float | None = None,
    ) -> dict | None:
        """Comparación con el mes anterior solo con dato real comparable.

        La única fuente es la copia fija de hoy que la persona ya
        guardó de este mismo informe en el mes natural anterior
        (Europe/Madrid). Sin esa copia no hay comparación ni
        porcentaje: no se inventa un «+6 %». Si la copia existe pero
        sus columnas ya no coinciden, se dice que no es comparable en
        vez de comparar otra cosa. La frase concreta de qué cifra es
        la variación.

        Args:
            informe_id: id del informe o tarjeta.
            pares_actuales: (etiqueta, valor) de ahora, como el gráfico.
            columnas_etiqueta: columnas de la copia que forman la
                etiqueta de cada grupo.
            columna_valor: columna de la cifra en la copia.
            cifra: qué cifra se compara, en llano («la media de
                «importe»», «el total de «importe»»).
            total_actual: total de ahora si la medida lo tiene; se
                compara el total, no grupo a grupo.

        Returns:
            Dict {comparable, texto, fecha_copia, mes_texto} o ``None``
            si no hay copia fija del mes anterior.
        """
        ahora = self._ahora().astimezone(ZoneInfo("Europe/Madrid"))
        anio_ant = ahora.year - 1 if ahora.month == 1 else ahora.year
        mes_ant = 12 if ahora.month == 1 else ahora.month - 1
        candidatas = [
            (copia, datos)
            for copia, datos in self.repo.listar_copias_con_datos(informe_id)
            if copia.fecha.astimezone(ZoneInfo("Europe/Madrid")).year == anio_ant
            and copia.fecha.astimezone(ZoneInfo("Europe/Madrid")).month == mes_ant
        ]
        if not candidatas:
            return None
        copia, datos = candidatas[-1]
        fecha_copia = copia.fecha.astimezone(ZoneInfo("Europe/Madrid"))
        mes_texto = f"{_MESES_ES[mes_ant - 1]} de {anio_ant}"
        base = {
            "fecha_copia": copia.fecha.isoformat(),
            "mes_texto": mes_texto,
        }
        no_comparable = {
            **base,
            "comparable": False,
            "texto": (
                f"Hay una copia fija de {mes_texto} "
                f"({fecha_copia.strftime('%d/%m/%Y')}), pero no se puede "
                "comparar con lo de ahora porque cambiaron las columnas "
                "del informe. No se inventa ninguna variación."
            ),
        }
        if not datos or not columna_valor:
            return no_comparable
        if total_actual is not None:
            valores = [fila.get(columna_valor) for fila in datos]
            if not valores or any(
                isinstance(v, bool) or not isinstance(v, int | float) for v in valores
            ):
                return no_comparable
            anterior = float(sum(valores))
            actual = float(total_actual)
            return {
                **base,
                "comparable": True,
                "actual": actual,
                "anterior": anterior,
                "variacion": _variacion_texto(actual, anterior),
                "texto": (
                    f"Frente a {mes_texto} (copia fija del "
                    f"{fecha_copia.strftime('%d/%m/%Y')}): {cifra} pasa de "
                    f"{banco_mod.formatear_numero_es(anterior)} a "
                    f"{banco_mod.formatear_numero_es(actual)} "
                    f"({_variacion_texto(actual, anterior)})."
                ),
            }
        anteriores: dict[str, float] = {}
        for fila in datos:
            if any(columna not in fila for columna in columnas_etiqueta):
                return no_comparable
            valor = fila.get(columna_valor)
            if isinstance(valor, bool) or not isinstance(valor, int | float):
                continue
            etiqueta = " · ".join(
                "sin valor"
                if fila.get(columna) is None or str(fila.get(columna)).strip() == ""
                else str(fila.get(columna))
                for columna in columnas_etiqueta
            )
            anteriores[etiqueta] = float(valor)
        frases = []
        for etiqueta, valor in pares_actuales:
            if (
                etiqueta in anteriores
                and isinstance(valor, int | float)
                and not isinstance(valor, bool)
            ):
                anterior = anteriores[etiqueta]
                frases.append(
                    f"{cifra} de {etiqueta} pasa de "
                    f"{banco_mod.formatear_numero_es(anterior)} a "
                    f"{banco_mod.formatear_numero_es(float(valor))} "
                    f"({_variacion_texto(float(valor), anterior)})"
                )
        if not frases:
            return no_comparable
        return {
            **base,
            "comparable": True,
            "texto": (
                f"Frente a {mes_texto} (copia fija del "
                f"{fecha_copia.strftime('%d/%m/%Y')}): " + "; ".join(frases) + "."
            ),
        }

    def _mes_siguiente_texto(self) -> str:
        """Nombre del mes siguiente en Europe/Madrid, para el cierre.

        Returns:
            Mes en llano («enero») del mes que viene.
        """
        ahora = self._ahora().astimezone(ZoneInfo("Europe/Madrid"))
        return _MESES_ES[ahora.month % 12]

    def guardar_cierre(self, proyecto_id: str) -> dict:
        """Guarda el cierre de Informes con registro real.

        «Guardar y cerrar» no promete un aviso mensual (no hay
        mecanismo de aviso): deja el cierre registrado en la actividad
        del proyecto con su hora, y el proyecto ya está guardado en
        este equipo como siempre. Cerrar la aplicación después es
        cosa de la persona; nada se mueve de pestaña.

        Args:
            proyecto_id: id del proyecto.

        Returns:
            Dict {guardado_en, hora_texto, mes_siguiente, mensaje}.

        Raises:
            ValueError: si el proyecto no existe.
        """
        self._proyecto_o_error(proyecto_id)
        ahora = self._ahora()
        mes_siguiente = self._mes_siguiente_texto()
        self._registrar_actividad(
            proyecto_id,
            "Cierre guardado desde Informes: el trabajo queda listo "
            f"para repetir con el archivo de {mes_siguiente}.",
            ahora,
        )
        hora = ahora.astimezone(ZoneInfo("Europe/Madrid")).strftime("%H:%M")
        return {
            "guardado_en": ahora.isoformat(),
            "hora_texto": hora,
            "mes_siguiente": mes_siguiente,
            # Sin inventar dónde: en servidor vive en la cuenta,
            # no en tu equipo.
            "mensaje": f"Guardado a las {hora}.",
        }
