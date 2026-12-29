"""Centro de avisos: resumen del día y silencio.

Lo que hay que mirar hoy, en orden, y el silencio que la
persona declara sin apagar las reglas.
"""

import contextlib
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from etlmaster.dashboard.avisos_reglas import (
    SILENCIO_DEFECTO,
    en_silencio,
    texto_silencio,
    validar_silencio,
)

from .comun import _ErrorRegistroAviso


class _AvisosCentro:
    def _silencio_proyecto(
        self, proyecto_id: str, ahora: datetime | None = None,
    ) -> dict:
        """Silencio efectivo del proyecto y si ahora rige.

        Sin preferencia guardada manda la propuesta de la muestra
        elegida (22:00-08:00); «sin silencio» elegido se guarda como tal
        y se respeta. Una preferencia que no se entiende se declara
        y no se aplica a ciegas: el centro sigue enseñando todo.
        """
        ahora = ahora or self._ahora()
        preferencia = self.repo.obtener_preferencia_aviso_dashboard(
            proyecto_id)
        origen = "propuesta"
        silencio: dict | None = dict(SILENCIO_DEFECTO)
        aviso = None
        if preferencia is not None:
            origen = "elegido"
            if preferencia.get("corrupta"):
                silencio = None
                aviso = (
                    "El silencio guardado de este proyecto no se "
                    "entiende: no se aplica ninguno hasta que lo "
                    "vuelvas a elegir en el centro de avisos. Lo "
                    "urgente y lo menor se ven al entrar.")
            else:
                try:
                    silencio = validar_silencio(
                        preferencia.get("silencio"))
                except ValueError:
                    silencio = None
                    aviso = (
                        "El silencio guardado de este proyecto no "
                        "se entiende: no se aplica ninguno hasta "
                        "que lo vuelvas a elegir en el centro de "
                        "avisos. Lo urgente y lo menor se ven al "
                        "entrar.")
        madrid = ahora.astimezone(ZoneInfo("Europe/Madrid"))
        vigente = en_silencio(silencio, madrid.strftime("%H:%M"))
        fin_texto = None
        if vigente and silencio:
            fin_texto = silencio["hasta"]
        declaracion = texto_silencio(silencio)
        if origen == "propuesta" and silencio:
            declaracion += (
                " Es la propuesta de partida: puedes cambiar las "
                "horas o quitar el silencio en el centro de avisos "
                "o al crear un aviso.")
        if vigente and silencio:
            declaracion += (
                f" Ahora mismo es hora de silencio (hasta las "
                f"{silencio['hasta']}, hora de Madrid): lo menor no "
                "sube al aviso de la barra ni se anuncia; lo "
                "urgente sí, y este centro enseña todo.")
        return {
            "silencio": silencio,
            "silencio_origen": origen,
            "silencio_vigente": vigente,
            "silencio_fin": fin_texto,
            "silencio_declarado": declaracion,
            "silencio_aviso": aviso,
        }

    def _silencio_proyecto_payload(self, proyecto_id: str) -> dict:
        """Silencio del proyecto para editor y filas de regla."""
        info = self._silencio_proyecto(proyecto_id)
        return {
            "silencio_proyecto": info["silencio"],
            "silencio_proyecto_declarado": info["silencio_declarado"],
            "silencio_vigente": info["silencio_vigente"],
        }

    def guardar_silencio_aviso(
        self, proyecto_id: str, silencio: Any,
    ) -> dict:
        """Guarda el silencio del proyecto y declara su efecto.

        Cambiarlo a mitad de día no reavisa lo ya resumido ni
        esconde un urgente abierto: solo ordena qué menor sube al
        chip desde ahora, y se dice así al guardar.
        """
        self._proyecto_o_error(proyecto_id)
        limpio = validar_silencio(silencio)
        ahora = self._ahora()
        anterior = self.repo.obtener_preferencia_aviso_dashboard(
            proyecto_id)
        self.repo.guardar_preferencia_aviso_dashboard(
            proyecto_id, limpio, ahora)
        try:
            self._registrar_evento_aviso(
                proyecto_id, "silencio_guardado",
                "Silencio de avisos guardado: "
                + texto_silencio(limpio)
                + " Lo urgente se verá siempre y el centro "
                "enseñará todo al abrirlo.",
                fecha=ahora,
                detalle={"silencio": limpio})
        except _ErrorRegistroAviso:
            with contextlib.suppress(Exception):
                if anterior is None:
                    # Sin preferencia previa no hay fila que
                    # restaurar: se deja «sin silencio» expreso
                    # declarado, no el silencio que no se pudo
                    # registrar.
                    self.repo.guardar_preferencia_aviso_dashboard(
                        proyecto_id, None, ahora)
                else:
                    self.repo.guardar_preferencia_aviso_dashboard(
                        proyecto_id, anterior.get("silencio"), ahora)
            raise
        centro = self.centro_avisos(proyecto_id)
        if limpio:
            declaracion = (
                f"Guardado: desde hoy, silencio de {limpio['desde']} "
                f"a {limpio['hasta']} (hora de Madrid) en este "
                "proyecto. En esas horas lo menor no subirá al aviso "
                "de la barra ni se anunciará al entrar, salvo lo "
                "urgente, que se verá siempre; el centro seguirá "
                "enseñando todo al abrirlo. Lo ya resumido no se "
                "reavisa y ningún urgente abierto se esconde.")
        else:
            declaracion = (
                "Guardado: desde hoy, sin silencio en este proyecto. "
                "Lo menor agrupado y lo urgente se verán al entrar a "
                "cualquier hora. Lo ya resumido no se reavisa.")
        return {
            "proyecto_id": proyecto_id,
            "silencio": limpio,
            "silencio_declarado": texto_silencio(limpio),
            "declaracion": declaracion,
            "chip": centro["chip"],
            "centro": centro,
        }

    def marcar_visto_resumen_aviso(
        self, proyecto_id: str, resumen_id: str,
    ) -> dict:
        """Resumen leído: sale del chip y no reavisa."""
        self._proyecto_o_error(proyecto_id)
        ya_visto = any(
            r["id"] == resumen_id and r.get("visto_en")
            for r in self.repo.listar_resumenes_aviso_dashboard(
                proyecto_id))
        resumen = self.repo.marcar_visto_resumen_aviso_dashboard(
            proyecto_id, resumen_id, self._ahora())
        if resumen is None:
            raise ValueError(
                "Ese resumen no existe en este proyecto.")
        if not ya_visto:
            payload = self._payload_resumen(resumen, self._ahora())
            try:
                self._registrar_evento_aviso(
                    proyecto_id, "resumen_visto",
                    f"{payload['titulo']} marcado como visto: sale "
                    "del aviso de la barra y no reavisa por comprobar "
                    "lo mismo; los avisos siguen en el centro.",
                    detalle={"resumen_id": resumen_id,
                             "dia": resumen["dia"]})
            except _ErrorRegistroAviso:
                # Sin registro no se finge visto: se
                # desmarca y al reintentar se marca y se registra
                # una sola vez.
                with contextlib.suppress(Exception):
                    self.repo.desmarcar_visto_resumen_aviso_dashboard(
                        proyecto_id, resumen_id)
                raise
        centro = self.centro_avisos(proyecto_id)
        return {
            "proyecto_id": proyecto_id,
            "resumen_id": resumen_id,
            "visto": True,
            "declaracion": (
                "Resumen marcado como visto: sale del aviso de la "
                "barra y no volverá por comprobar lo mismo. Los "
                "avisos siguen en el centro hasta que se resuelvan, "
                "y un urgente nuevo sí subirá aunque el resumen "
                "esté visto."),
            "chip": centro["chip"],
            "centro": centro,
        }

    @staticmethod
    def _inicio_dia_madrid(ahora: datetime) -> datetime:
        """Medianoche de hoy en Madrid, como instante UTC.

        En el cambio de hora el día dura 23 o 25 horas: la
        medianoche local sigue siendo una sola y el resumen ni se
        duplica ni se come un día.
        """
        madrid = ahora.astimezone(ZoneInfo("Europe/Madrid"))
        inicio = madrid.replace(hour=0, minute=0, second=0,
                                microsecond=0)
        return inicio.astimezone(UTC)

    def _item_resumen(
        self, episodio: dict, por_regla: dict,
    ) -> dict:
        """Una línea del resumen, sin personales."""
        return {
            "episodio_id": episodio["id"],
            "regla_id": episodio["regla_id"],
            "tipo": episodio["tipo"],
            "titulo_corto": self._titulo_corto_aviso(
                episodio, por_regla.get(episodio["regla_id"])),
            "desde_cuando": episodio.get("desde_etiqueta"),
            "abierta_texto": self._momento_madrid_texto(
                episodio["abierta_en"]),
            "resuelta_texto": (
                self._momento_madrid_texto(episodio["resuelta_en"])
                if episodio.get("resuelta_en") else None),
        }

    def _resumen_del_dia(
        self, proyecto_id: str, ahora: datetime, reglas: list[dict],
        episodios: list[dict], por_regla: dict,
        no_evaluables: list[dict],
    ) -> dict | None:
        """Resumen de hoy compuesto al primer acceso, o None.

        Habla de los días completos desde el resumen anterior
        hasta ayer (primer resumen: lo acumulado hasta ayer) y
        queda cerrado al componer: lo menor nuevo de hoy irá al
        resumen de mañana, agrupado en el chip mientras tanto.
        Sin reglas activas que vigilen no hay resumen fingido.
        """
        # Activa corrupta (salida borrada) también es una regla
        # que se quiso vigilar: sin resumen se presentaría como
        # si no hubiera nada que vigilar. Sin reglas
        # activas sigue sin haber resumen fingido.
        activas = [r for r in reglas if r.get("estado") == "activa"]
        if not activas:
            return None
        madrid = ahora.astimezone(ZoneInfo("Europe/Madrid"))
        dia = madrid.strftime("%Y-%m-%d")
        guardados = self.repo.listar_resumenes_aviso_dashboard(
            proyecto_id)
        de_hoy = next((r for r in guardados if r["dia"] == dia), None)
        if de_hoy is not None:
            return self._payload_resumen(de_hoy, ahora)
        anteriores = [r for r in guardados if r["dia"] < dia]
        tramo_hasta = self._inicio_dia_madrid(ahora)
        tramo_desde = (
            max(r["tramo_hasta"] for r in anteriores)
            if anteriores else None)
        if tramo_desde is not None and tramo_desde >= tramo_hasta:
            tramo_desde = tramo_hasta - timedelta(days=1)

        def en_tramo(instante: datetime | None) -> bool:
            return bool(
                instante is not None and instante < tramo_hasta
                and (tramo_desde is None or instante >= tramo_desde))

        def presentacion(episodio: dict) -> dict:
            return self._presentacion_episodio(episodio, tramo_hasta)

        menores: list[dict] = []
        fuente: list[dict] = []
        urgentes: list[dict] = []
        resueltos: list[dict] = []
        for episodio in episodios:
            detalle = episodio.get("detalle") or {}
            visto_en = self._instante_detalle(detalle.get("visto_en"))
            pospuesto_hasta = self._instante_detalle(
                detalle.get("pospuesto_hasta"))
            empeorado_desde = self._instante_detalle(
                detalle.get("empeorado_desde"))
            if episodio["estado"] == "resuelto" and en_tramo(
                    episodio.get("resuelta_en")):
                resueltos.append(
                    self._item_resumen(episodio, por_regla))
            # Novedad del tramo, abierto o ya resuelto: visto o
            # pospuesto vigente al cerrar el tramo no entra como
            # novedad; si el posponer venció dentro del
            # tramo o empeoró tras verlo, entra por esa puerta
            # declarada, una sola vez. Un menor que abre y se
            # resuelve dentro del tramo cuenta como nuevo y como
            # resuelto, no solo como resuelto; si se
            # resolvió ya hoy, cuenta como nuevo de ayer y su
            # resolución irá al resumen de mañana.
            visto_antes = bool(
                visto_en and visto_en < tramo_hasta
                and not (empeorado_desde
                         and en_tramo(empeorado_desde)
                         and empeorado_desde >= visto_en))
            pospuesto_vigente = bool(
                pospuesto_hasta and pospuesto_hasta >= tramo_hasta
                and not (empeorado_desde
                         and en_tramo(empeorado_desde)))
            vencio_en_tramo = bool(
                pospuesto_hasta and en_tramo(pospuesto_hasta)
                and not visto_antes)
            novedad = bool(
                en_tramo(episodio["abierta_en"]) or vencio_en_tramo
                or (empeorado_desde and en_tramo(empeorado_desde)
                    and (visto_en or pospuesto_hasta)))
            if visto_antes or pospuesto_vigente:
                novedad = False
            es_urgente = (
                episodio["urgencia"] == "urgente"
                or episodio["nivel"] == "rojo")
            if not novedad:
                continue
            if episodio["tipo"] == "fuente":
                # Fuente tarde del tramo: va en el resumen como
                # menor sin convertirse en urgente por la puerta
                # de atrás. La que nace hoy no entra en el
                # resumen que habla de ayer y la ya resumida y
                # vista no se repite cada día; si el
                # resumen que la trajo quedó sin ver, sigue abajo
                # como pendiente etiquetada.
                item = self._item_resumen(episodio, por_regla)
                item["fuente"] = (
                    (detalle.get("fuente") or {}).get("nombre"))
                item["declaracion"] = detalle.get("declaracion")
                fuente.append(item)
            elif es_urgente:
                urgentes.append(
                    self._item_resumen(episodio, por_regla))
            else:
                menores.append(self._item_resumen(episodio, por_regla))
        # Menores de resúmenes anteriores sin ver: no se pierden ni
        # se cuentan otra vez como nuevos; quedan pendientes del
        # resumen de hoy hasta verlo. Si el resumen que
        # los trajo ya se vio, no vuelven.
        ids_nuevos = {i["episodio_id"] for i in menores + fuente}
        pendientes: list[dict] = []
        if anteriores:
            ultimo = max(anteriores, key=lambda r: r["dia"])
            if not ultimo.get("visto_en"):
                contenido = ultimo.get("contenido") or {}
                ids_pendientes = {
                    i.get("episodio_id")
                    for clave in ("menores", "fuente_tarde",
                                  "menores_pendientes")
                    for i in contenido.get(clave) or []}
                por_id = {e["id"]: e for e in episodios}
                for episodio_id in sorted(ids_pendientes):
                    episodio = por_id.get(episodio_id)
                    if (episodio is None
                            or episodio["estado"] != "abierto"
                            or episodio_id in ids_nuevos):
                        continue
                    estado = presentacion(episodio)[
                        "estado_presentacion"]
                    if estado in ("visto", "pospuesto"):
                        continue
                    pendientes.append(
                        self._item_resumen(episodio, por_regla))
        # No evaluables del tramo, con su bloqueo declarado: si
        # una fuente tarde bloquea reglas urgentes se dice sin
        # convertir la fuente en urgente. Solo entra el
        # que empezó a no poder comprobarse dentro del tramo que
        # el resumen declara: el de hoy irá al de mañana y el ya
        # resumido y visto no se repite cada día. El
        # nacimiento se guarda en la comprobación
        # (``no_evaluable_desde``) para que re-comprobar hoy no lo
        # mueva; sin ese dato manda la fecha de comprobación.
        # Aparte se cuentan las urgentes sin comprobar ahora
        # mismo, nazcan cuando nazcan: con alguna no se puede
        # decir «nada urgente».
        no_eval_items = []
        no_eval_todas = []
        urgentes_sin_comprobar = 0
        reglas_no_eval_vistas: set[str] = set()
        for fila in no_evaluables:
            if fila["regla_id"] in reglas_no_eval_vistas:
                continue
            reglas_no_eval_vistas.add(fila["regla_id"])
            regla = por_regla.get(fila["regla_id"]) or {}
            if regla.get("urgencia") == "urgente":
                urgentes_sin_comprobar += 1
            # Huérfana corrupta sin frase: manda su aviso, sin
            # reconstruir la frase (la salida ya no está y no se
            # podrían tapar personales con seguridad).
            fila = {**fila, "frase": (
                fila.get("frase") if not regla.get("corrupta")
                else None) or regla.get("frase") or (
                "un aviso urgente que ya no se puede vigilar"
                if regla.get("urgencia") == "urgente" else
                "un aviso que ya no se puede vigilar"),
                "urgencia": regla.get("urgencia")}
            no_eval_todas.append(fila)
            nacimiento = (
                self._instante_detalle(fila.get("no_evaluable_desde"))
                or self._instante_detalle(
                    fila.get("ultima_comprobacion_en")))
            if not en_tramo(nacimiento):
                continue
            no_eval_items.append({
                "regla_id": fila["regla_id"],
                "frase": fila.get("frase"),
                "motivo": fila.get("motivo"),
                "urgencia": regla.get("urgencia"),
                "ultima_comprobacion_texto": fila.get(
                    "ultima_comprobacion_texto"),
            })
        for item in fuente:
            bloqueadas = []
            # El bloqueo se declara también si la urgente sin evaluar
            # nació antes del tramo y la fuente entra ahora en
            # el resumen: mirar solo las del tramo
            # dejaba el bloqueo sin decir.
            for fila in no_eval_todas:
                if fila["urgencia"] != "urgente":
                    continue
                comprobacion = (por_regla.get(fila["regla_id"]) or {}
                                ).get("ultima_comprobacion") or {}
                abiertas = (comprobacion.get("detalle") or {}).get(
                    "episodios_fuente_abiertos") or []
                if (item["episodio_id"] in abiertas
                        or (item.get("fuente")
                            and item["fuente"] in str(
                                fila.get("motivo") or ""))):
                    bloqueadas.append(fila["frase"])
            item["bloquea_reglas_urgentes"] = bloqueadas
            item["bloqueo_texto"] = (
                "Además bloquea avisos urgentes que no se han "
                "podido comprobar con datos viejos: "
                + "; ".join(f"«{f}»" for f in bloqueadas)
                + ". La fuente sigue siendo un aviso menor en el "
                "resumen, no un urgente encubierto."
                if bloqueadas else None)
        hay_urgente_abierto = any(
            e["estado"] == "abierto"
            and (e["urgencia"] == "urgente" or e["nivel"] == "rojo")
            and e["tipo"] != "fuente"
            for e in episodios)
        contenido = {
            "menores": menores,
            "menores_pendientes": pendientes,
            "fuente_tarde": fuente,
            "resueltos": resueltos,
            "urgentes": urgentes,
            "no_evaluables": no_eval_items,
            "hay_urgente_abierto": hay_urgente_abierto,
            "urgentes_sin_comprobar": urgentes_sin_comprobar,
            "cuentas": {
                "menores_nuevos": len(menores),
                "menores_pendientes": len(pendientes),
                "fuente_tarde": len(fuente),
                "resueltos": len(resueltos),
                "urgentes_nuevos": len(urgentes),
                "no_evaluables": len(no_eval_items),
            },
        }
        resumen = self.repo.guardar_resumen_aviso_dashboard({
            "id": uuid.uuid4().hex,
            "proyecto_id": proyecto_id,
            "dia": dia,
            "tramo_desde": tramo_desde,
            "tramo_hasta": tramo_hasta,
            "compuesto_en": ahora,
            "visto_en": None,
            "contenido": contenido,
            "version_esquema": 1,
        })
        payload = self._payload_resumen(resumen, ahora)
        # Fechado una vez y releíble tal cual: el evento
        # guarda el día y las cuentas compuestas; si el registro
        # falla, el histórico lo completa fechado al componer.
        self._registrar_evento_aviso(
            proyecto_id, "resumen_compuesto",
            f"{payload['titulo']} compuesto el "
            f"{payload['compuesto_texto']}: "
            f"{payload['declaracion']}",
            fecha=ahora,
            detalle={"resumen_id": resumen["id"], "dia": dia,
                     "cuentas": payload["cuentas"]})
        return payload

    def _payload_resumen(self, resumen: dict, ahora: datetime) -> dict:
        """Resumen listo para la tarjeta, con fechas reales."""
        contenido = resumen.get("contenido") or {}
        cuentas = contenido.get("cuentas") or {}
        tramo_desde = resumen.get("tramo_desde")
        tramo_hasta = resumen["tramo_hasta"]
        madrid = ZoneInfo("Europe/Madrid")
        dia_hasta = (tramo_hasta - timedelta(seconds=1)).astimezone(
            madrid).date()
        if tramo_desde is None:
            titulo = "Resumen acumulado hasta ayer"
            tramo_texto = (
                "lo acumulado hasta ayer, "
                + dia_hasta.strftime("%d/%m/%Y")
                + " (primer resumen de este proyecto)")
        else:
            dia_desde = tramo_desde.astimezone(madrid).date()
            if dia_desde == dia_hasta:
                ayer = (ahora.astimezone(madrid).date()
                        - timedelta(days=1))
                titulo = ("Resumen de ayer" if dia_hasta == ayer
                          else "Resumen del "
                          + dia_hasta.strftime("%d/%m/%Y"))
                tramo_texto = "ayer, " + dia_hasta.strftime("%d/%m/%Y") \
                    if dia_hasta == ayer else \
                    "el " + dia_hasta.strftime("%d/%m/%Y")
            else:
                titulo = "Resumen de los últimos días"
                tramo_texto = (
                    "del " + dia_desde.strftime("%d/%m/%Y")
                    + " al " + dia_hasta.strftime("%d/%m/%Y"))
        compuesto = resumen["compuesto_en"]
        partes = []
        if cuentas.get("menores_nuevos"):
            n = cuentas["menores_nuevos"]
            partes.append(
                f"{n} aviso{'s' if n != 1 else ''} "
                f"menor{'es' if n != 1 else ''} "
                f"nuevo{'s' if n != 1 else ''}")
        if cuentas.get("menores_pendientes"):
            n = cuentas["menores_pendientes"]
            partes.append(
                f"{n} menor{'es' if n != 1 else ''} pendiente"
                f"{'s' if n != 1 else ''} del resumen anterior sin ver")
        if cuentas.get("fuente_tarde"):
            n = cuentas["fuente_tarde"]
            partes.append(
                f"{n} fuente{'s' if n != 1 else ''} tarde conocida"
                f"{'s' if n != 1 else ''}")
        if cuentas.get("resueltos"):
            n = cuentas["resueltos"]
            partes.append(
                f"{n} resuelto{'s' if n != 1 else ''}")
        if cuentas.get("no_evaluables"):
            n = cuentas["no_evaluables"]
            partes.append(
                f"{n} aviso{'s' if n != 1 else ''} que no se "
                f"{'han' if n != 1 else 'ha'} podido comprobar")
        if cuentas.get("urgentes_nuevos"):
            n = cuentas["urgentes_nuevos"]
            partes.append(
                f"{n} urgente{'s' if n != 1 else ''} declarado"
                f"{'s' if n != 1 else ''} aparte")
        # «Nada urgente» solo si es verdad para lo vigilado
        # Ni urgente abierto ni urgente que no se ha
        # podido comprobar, porque de esa regla no se sabe
        
        urgentes_sin_comprobar = int(
            contenido.get("urgentes_sin_comprobar") or 0)
        hay_urgente_abierto = bool(
            contenido.get("hay_urgente_abierto"))
        nada_urgente = (
            not hay_urgente_abierto and not urgentes_sin_comprobar)
        if hay_urgente_abierto and urgentes_sin_comprobar:
            urgencia_texto = (
                "Hay avisos urgentes abiertos, declarados aparte "
                "y visibles en su tarjeta, y además "
                + (f"{urgentes_sin_comprobar} aviso urgente que no "
                   "se ha podido comprobar"
                   if urgentes_sin_comprobar == 1 else
                   f"{urgentes_sin_comprobar} avisos urgentes que "
                   "no se han podido comprobar")
                + ": de ese no se sabe si está pasando. ")
        elif hay_urgente_abierto:
            urgencia_texto = (
                "Hay avisos urgentes abiertos, declarados aparte "
                "y visibles en su tarjeta. ")
        elif urgentes_sin_comprobar:
            urgencia_texto = (
                "No se puede decir que no haya nada urgente: "
                + (f"{urgentes_sin_comprobar} aviso urgente no se "
                   "ha podido comprobar"
                   if urgentes_sin_comprobar == 1 else
                   f"{urgentes_sin_comprobar} avisos urgentes no "
                   "se han podido comprobar")
                + " y de ese no se sabe si está pasando; el centro "
                "lo declara en su sitio sin convertirlo en urgente "
                "abierto. ")
        else:
            urgencia_texto = "Nada urgente en lo que vigilas. "
        if partes:
            cuerpo = "; ".join(partes) + "."
        else:
            cuerpo = ("Sin avisos menores nuevos, sin resueltos y "
                      "sin fuentes tarde en el tramo resumido, para "
                      "las cifras que vigilas.")
        declaracion = (
            f"{titulo}: habla de {tramo_texto}. Compuesto el "
            + self._momento_madrid_texto(compuesto)
            + ", al primer acceso del día; con ETLMaster cerrado "
            "no se envió nada, se compuso al volver con su fecha "
            "real. "
            + urgencia_texto
            + cuerpo
            + " Lo menor nuevo de hoy irá al resumen de mañana, "
            "agrupado en el aviso de la barra mientras tanto; "
            "ningún aviso se pierde del centro.")
        # La tarjeta del resumen es verde o ámbar (muestra elegida): lo
        # urgente ya grita en el chip y en su propia tarjeta roja;
        # aquí se declara aparte sin teñir todo el resumen.
        nivel = "ambar" if partes or not nada_urgente else "verde"
        # El lector oye todas las cuentas del resumen, también
        # pendientes y no evaluables con su cero: «Menores
        # nuevos: 0» no debe esconder un pendiente.
        if nada_urgente:
            urgencia_lector = "Nada urgente."
        elif hay_urgente_abierto and urgentes_sin_comprobar:
            urgencia_lector = (
                "Hay algo urgente abierto y "
                + (f"{urgentes_sin_comprobar} aviso urgente sin "
                   "comprobar."
                   if urgentes_sin_comprobar == 1 else
                   f"{urgentes_sin_comprobar} avisos urgentes sin "
                   "comprobar."))
        elif hay_urgente_abierto:
            urgencia_lector = "Hay algo urgente abierto."
        else:
            urgencia_lector = (
                "No se sabe si hay algo urgente: "
                + (f"{urgentes_sin_comprobar} aviso urgente no se "
                   "ha podido comprobar."
                   if urgentes_sin_comprobar == 1 else
                   f"{urgentes_sin_comprobar} avisos urgentes no "
                   "se han podido comprobar."))
        lectura = (
            f"{titulo}, compuesto el "
            + self._momento_madrid_texto(compuesto)
            + f". Menores nuevos: {cuentas.get('menores_nuevos', 0)}. "
            f"Menores pendientes del resumen anterior sin ver: "
            f"{cuentas.get('menores_pendientes', 0)}. "
            f"Resueltos: {cuentas.get('resueltos', 0)}. "
            f"Fuentes tarde: {cuentas.get('fuente_tarde', 0)}. "
            f"Avisos que no se han podido comprobar: "
            f"{cuentas.get('no_evaluables', 0)}. "
            + urgencia_lector)
        return {
            "id": resumen["id"],
            "proyecto_id": resumen["proyecto_id"],
            "dia": resumen["dia"],
            "titulo": titulo,
            "nivel": nivel,
            "tramo_desde": (
                tramo_desde.isoformat() if tramo_desde else None),
            "tramo_hasta": tramo_hasta.isoformat(),
            "tramo_texto": tramo_texto,
            "compuesto_en": compuesto.isoformat(),
            "compuesto_texto": self._momento_madrid_texto(compuesto),
            "visto": resumen.get("visto_en") is not None,
            "visto_en": (
                resumen["visto_en"].isoformat()
                if resumen.get("visto_en") else None),
            "visto_texto": (
                self._momento_madrid_texto(resumen["visto_en"])
                if resumen.get("visto_en") else None),
            "nada_urgente": nada_urgente,
            "hay_urgente_abierto": hay_urgente_abierto,
            "urgentes_sin_comprobar": urgentes_sin_comprobar,
            "cuentas": cuentas,
            "menores": contenido.get("menores") or [],
            "menores_pendientes": (
                contenido.get("menores_pendientes") or []),
            "fuente_tarde": contenido.get("fuente_tarde") or [],
            "resueltos": contenido.get("resueltos") or [],
            "urgentes": contenido.get("urgentes") or [],
            "no_evaluables": contenido.get("no_evaluables") or [],
            "declaracion": declaracion,
            "lectura_lector": lectura,
        }

    def centro_avisos(self, proyecto_id: str) -> dict:
        """Centro B + chip: una sola verdad para cuenta y tarjetas.

        Lee episodios, reglas y comprobaciones guardadas; la
        evaluación perezosa ya ocurrió al abrir el Dashboard y
        al abrir el centro la interfaz pide la pasada declarada.
        Al primer acceso del día compone y guarda el resumen de
        lo menor, uno por día, sin crear episodios ni cambiar
        su estado por resumirlos. Los resueltos no se listan como
        tarjetas, pero su existencia se declara y
        los del tramo resumido van en el resumen.
        """
        self._proyecto_o_error(proyecto_id)
        ahora = self._ahora()
        reglas = self.listar_reglas_aviso(proyecto_id)
        # Huérfana declarada sin nacimiento guardado:
        # activa corrupta cuya última comprobación no es
        # ``no_evaluable`` (salida borrada sin ejecutar antes de
        # esta corrección, documento no entendido) entraba en el
        # resumen sin fecha y no contaba en ningún tramo. Al
        # declararla chip/centro por primera vez se guarda su
        # nacimiento, antes de componer el resumen del día, y se
        # releen las reglas para que tarjeta, «Avisos que
        # vigilas» y resumen digan lo mismo en esta respuesta.
        candidatas = [
            (regla["id"], str(
                regla.get("aviso")
                or "Esta regla ya no se puede vigilar."))
            for regla in reglas
            if regla.get("estado") == "activa"
            and regla.get("corrupta")
            and (regla.get("ultima_comprobacion") or {}).get(
                "resultado") != "no_evaluable"]
        if self._registrar_nacimiento_huerfanas(
                proyecto_id, ahora,
                "al declararla el centro sin poder comprobar",
                candidatas):
            reglas = self.listar_reglas_aviso(proyecto_id)
        por_regla = {r["id"]: r for r in reglas}
        episodios = self.repo.listar_episodios_aviso_dashboard(
            proyecto_id)
        abiertos = [e for e in episodios if e["estado"] == "abierto"]
        hay_resueltos = any(
            e["estado"] == "resuelto" for e in episodios)
        tarjetas = []
        for episodio in abiertos:
            payload_regla = por_regla.get(episodio["regla_id"]) or {}
            detalle = episodio.get("detalle") or {}
            comprobacion = payload_regla.get(
                "ultima_comprobacion") or {}
            pausada = payload_regla.get("estado") == "pausada"
            tarjeta = self._payload_episodio_aviso(
                episodio, pausada)
            tarjeta.update(self._presentacion_episodio(
                episodio, ahora, payload_regla.get("estado")))
            tarjeta["titulo_corto"] = self._titulo_corto_aviso(
                episodio, payload_regla)
            tarjeta["nivel_texto"] = {
                "rojo": "Urgente",
                "ambar": "Aviso",
                "verde": "Sin problema",
            }.get(episodio["nivel"], "Aviso")
            tarjeta["ver_en_panel"] = self._ver_en_panel_declarado(
                episodio, payload_regla)
            # No evaluable se dice y no cuenta: si la
            # última comprobación no pudo decir —datos viejos con
            # la fuente tarde, salida desaparecida, error— la
            # tarjeta de cifra anterior no sigue contando en el
            # chip como aviso de hoy ni negando la cadencia ya
            # declarada con su frescura vieja guardada. La única
            # que cuenta con datos viejos es la tarjeta de la
            # fuente abierta en esa misma pasada: se avisa de la
            # fuente, no de cifras calculadas con datos viejos.
            # Pausada sigue contando declarada pausada.
            fuente = detalle.get("fuente") or {}
            fuente_viva = bool(
                episodio["tipo"] == "fuente"
                and (fuente.get("tarde") or fuente.get("sin_cargar"))
                and episodio["id"] in (
                    (comprobacion.get("detalle") or {}).get(
                        "episodios_fuente_abiertos") or []))
            motivo_no_evaluable = None
            if not pausada and payload_regla.get("corrupta"):
                motivo_no_evaluable = str(
                    payload_regla.get("aviso")
                    or "Esta regla ya no se puede vigilar.")
            elif not pausada \
                    and comprobacion.get("resultado") == "no_evaluable" \
                    and not fuente_viva:
                motivo_no_evaluable = str(
                    comprobacion.get("motivo") or
                    "No se ha podido comprobar.")
            tarjeta["regla_corrupta"] = bool(
                payload_regla.get("corrupta"))
            tarjeta["no_evaluable"] = motivo_no_evaluable is not None
            tarjeta["motivo_no_evaluable"] = motivo_no_evaluable
            if motivo_no_evaluable is not None:
                tarjeta["en_chip"] = False
                tarjeta["estado_presentacion"] = "no_evaluable"
                tarjeta["nivel_texto"] = "No se ha podido comprobar"
                tarjeta["ver_en_panel"] = None
                tarjeta["presentacion_texto"] = (
                    "No se ha podido comprobar ahora: "
                    + motivo_no_evaluable
                    + " Este aviso anterior no cuenta en la barra "
                    "como aviso de hoy ni es un «no pasa nada»: "
                    "queda declarado hasta que se pueda comprobar "
                    "con datos de hoy. El resto del centro sigue "
                    "vivo.")
                tarjeta["no_evaluable_desde"] = (
                    comprobacion.get("detalle") or {}).get(
                        "no_evaluable_desde")
                if comprobacion.get("comprobada_en"):
                    tarjeta["ultima_comprobacion_en"] = comprobacion[
                        "comprobada_en"]
                    tarjeta["ultima_comprobacion_texto"] = \
                        self._momento_madrid_desde_iso(
                            comprobacion["comprobada_en"])
                tarjeta["frescura_texto"] = (
                    (comprobacion.get("detalle") or {}).get("frescura")
                    or motivo_no_evaluable)
                # La declaración guardada era de cuando sí se pudo
                # comprobar y puede negar una cadencia ya declarada
                # después: no se repite como verdad de
                # hoy ni en la tarjeta ni en su detalle.
                if tarjeta.get("cifra_texto"):
                    tarjeta["declaracion"] = (
                        "Último aviso conocido de esta cifra: valía "
                        + str(tarjeta["cifra_texto"])
                        + (f" en {tarjeta['periodo']}"
                           if tarjeta.get("periodo") else "")
                        + (f", desde {tarjeta['desde_cuando']}"
                           if tarjeta.get("desde_cuando") else "")
                        + ". No es una cifra de hoy: hoy no se ha "
                        "podido comprobar.")
                else:
                    tarjeta["declaracion"] = (
                        "Último aviso conocido de esta regla, de "
                        "cuando sí se pudo comprobar. Hoy no se ha "
                        "podido comprobar.")
                tarjeta["detalle"] = {
                    **detalle,
                    "frescura": tarjeta["frescura_texto"],
                    "declaracion": tarjeta["declaracion"],
                }
                tarjeta["frescura"] = tarjeta["frescura_texto"]
            elif episodio["tipo"] == "fuente":
                # Frescura de la fuente con su verdad:
                # última llegada, cadencia declarada y días, no un
                # genérico «no declarada».
                cadencia = fuente.get("cadencia_dias")
                cadencia_texto = (
                    "cada día" if cadencia == 1 else
                    f"cada {cadencia} días" if cadencia else
                    "sin cadencia declarada")
                if fuente.get("sin_cargar"):
                    tarjeta["frescura_texto"] = (
                        "La fuente aún no ha cargado datos; "
                        f"cadencia esperada: {cadencia_texto}.")
                elif fuente.get("llegada_texto"):
                    dias = fuente.get("dias_sin_actualizar")
                    tarjeta["frescura_texto"] = (
                        "Última llegada el "
                        + str(fuente["llegada_texto"])
                        + (f", hace {dias} "
                           f"{'día' if dias == 1 else 'días'}"
                           if dias is not None else "")
                        + f"; cadencia esperada: {cadencia_texto}.")
                else:
                    tarjeta["frescura_texto"] = (
                        detalle.get("frescura")
                        or "Frescura no declarada en esta comprobación.")
            else:
                # La tarjeta dice de cuándo son los datos y cuándo
                # se comprobó, sin presentarse como aviso de hoy
                # si van viejos.
                tarjeta["frescura_texto"] = (
                    detalle.get("frescura")
                    or "Frescura no declarada en esta comprobación.")
            tarjetas.append(tarjeta)
        # Urgente primero y luego desde cuándo pasa (el más
        # antiguo primero), como la muestra elegida: manda el
        # «desde cuándo» del episodio, no cuándo se creó la regla
        # o se detectó (abierta_en solo de respaldo).
        tarjetas.sort(key=lambda t: (
            0 if (t["urgencia"] == "urgente" or t["nivel"] == "rojo")
            else 1,
            t.get("desde_clave") or t["abierta_en"], t["id"]))
        # No evaluable se dice, no se esconde: regla activa
        # cuya última comprobación no pudo decir, sin episodio
        # abierto que ya lo declare en su tarjeta.
        con_abierto = {e["regla_id"] for e in abiertos}
        no_evaluables = []
        vigilas = []
        for regla in reglas:
            comprobacion = regla.get("ultima_comprobacion") or {}
            resultado = comprobacion.get("resultado")
            if regla.get("corrupta"):
                estado_texto = (
                    "No se puede vigilar: "
                    + str(regla.get("aviso") or "regla no entendida."))
            elif regla.get("estado") == "pausada":
                estado_texto = (
                    "Pausada: no se comprueba hasta reactivarla"
                    + ("; su aviso abierto sigue declarado pausado."
                       if regla["id"] in con_abierto else "."))
            elif resultado == "no_evaluable":
                # Manda sobre «pasando ahora»: con datos
                # viejos o salida desaparecida no se dice que pasa
                # hoy; el episodio anterior queda declarado no
                # evaluable en su tarjeta y no cuenta en el chip.
                estado_texto = (
                    "Activa, pero no se ha podido comprobar: "
                    + str(comprobacion.get("motivo") or ""))
            elif regla["id"] in con_abierto or resultado == "pasa":
                estado_texto = "Activa y pasando ahora."
            elif resultado == "no_pasa":
                estado_texto = "Activa; en la última comprobación no pasaba."
            else:
                estado_texto = (
                    "Activa; aún sin comprobar. Se comprueba al "
                    "entrar o cuando llegan datos nuevos.")
            vigilas.append({
                **regla, "estado_texto": estado_texto,
                "ultima_comprobacion_texto":
                    self._momento_madrid_desde_iso(
                        comprobacion.get("comprobada_en")),
            })
            if (not regla.get("corrupta")
                    and regla.get("estado") == "activa"
                    and resultado == "no_evaluable"
                    and regla["id"] not in con_abierto):
                no_evaluables.append({
                    "regla_id": regla["id"],
                    "frase": regla.get("frase"),
                    "motivo": comprobacion.get("motivo") or "",
                    "ultima_comprobacion_en": comprobacion.get(
                        "comprobada_en"),
                    "no_evaluable_desde": (
                        comprobacion.get("detalle") or {}).get(
                            "no_evaluable_desde"),
                    "ultima_comprobacion_texto":
                        self._momento_madrid_desde_iso(
                            comprobacion.get("comprobada_en")),
                    "declaracion": (
                        "No se ha podido comprobar: no es un «no "
                        "pasa nada». El resto del centro sigue vivo."),
                })
        # Resumen y silencio: lo menor se agrupa y no gotea
        # al chip uno a uno; lo urgente y lo empeorado de forma
        # declarada suben al momento, también en silencio. El
        # centro enseña todo siempre: silenciar ordena el chip,
        # nunca esconde tarjetas a quien viene a mirar.
        silencio_info = self._silencio_proyecto(proyecto_id, ahora)
        # Para el resumen cuentan todas las reglas activas que no
        # se han podido comprobar, también la urgente cuyo único
        # episodio abierto es el de su fuente tarde: su tarjeta
        # declara la fuente, pero de la cifra urgente no se sabe
        # y «nada urgente» sería falso.
        # También la huérfana corrupta activa (salida borrada),
        # tenga o no episodio abierto: excluirla dejaba el
        # resumen verde diciendo «nada urgente» de una urgente
        # sin comprobar. Su nacimiento
        # ya consta guardado (al guardar el lienzo sin ejecutar o
        # al declararla aquí por primera vez,
        # 3), así que entra en el tramo en que nació.
        no_eval_resumen = []
        for regla in reglas:
            comprobacion = regla.get("ultima_comprobacion") or {}
            no_evaluable = (
                comprobacion.get("resultado") == "no_evaluable")
            if (regla.get("estado") == "activa"
                    and (no_evaluable or regla.get("corrupta"))):
                no_eval_resumen.append({
                    "regla_id": regla["id"],
                    "frase": regla.get("frase") or regla.get("aviso"),
                    "motivo": (
                        comprobacion.get("motivo") if no_evaluable
                        else regla.get("aviso")) or "",
                    "ultima_comprobacion_en": (
                        comprobacion.get("comprobada_en")
                        if no_evaluable else None),
                    "no_evaluable_desde": (
                        (comprobacion.get("detalle") or {}).get(
                            "no_evaluable_desde")
                        if no_evaluable else None),
                    "ultima_comprobacion_texto":
                        self._momento_madrid_desde_iso(
                            comprobacion.get("comprobada_en"))
                        if no_evaluable else None,
                })
        no_eval_resumen += [
            {"regla_id": t["regla_id"], "frase": t.get("frase"),
             "motivo": t.get("motivo_no_evaluable"),
             "ultima_comprobacion_en": t.get(
                 "ultima_comprobacion_en"),
             "no_evaluable_desde": t.get("no_evaluable_desde"),
             "ultima_comprobacion_texto": t.get(
                 "ultima_comprobacion_texto")}
            for t in tarjetas if t.get("no_evaluable")]
        resumen = self._resumen_del_dia(
            proyecto_id, ahora, reglas, episodios, por_regla,
            no_eval_resumen)
        ids_en_resumen = set()
        if resumen:
            ids_en_resumen = {
                i["episodio_id"]
                for clave in ("menores", "menores_pendientes",
                              "fuente_tarde")
                for i in resumen[clave]}
        # Menores ya resumidos y vistos en días anteriores no
        # vuelven al chip por seguir abiertos; solo
        # vuelven si empeoran o vence un posponer posterior.
        ids_ya_resumidos_vistos: dict[str, datetime] = {}
        for guardado in self.repo.listar_resumenes_aviso_dashboard(
                proyecto_id):
            if not guardado.get("visto_en"):
                continue
            contenido = guardado.get("contenido") or {}
            for clave in ("menores", "menores_pendientes",
                          "fuente_tarde"):
                for item in contenido.get(clave) or []:
                    episodio_id = item.get("episodio_id")
                    if episodio_id:
                        ids_ya_resumidos_vistos[episodio_id] = max(
                            ids_ya_resumidos_vistos.get(
                                episodio_id, guardado["visto_en"]),
                            guardado["visto_en"])
        resumen_pendiente = bool(
            resumen and not resumen["visto"] and (
                resumen["cuentas"].get("menores_nuevos")
                or resumen["cuentas"].get("menores_pendientes")
                or resumen["cuentas"].get("fuente_tarde")
                or resumen["cuentas"].get("resueltos")
                or resumen["cuentas"].get("no_evaluables")
                or resumen.get("urgentes_sin_comprobar")))
        urgentes_chip: list[dict] = []
        empeorados_chip: list[dict] = []
        menores_resumen_chip: list[dict] = []
        menores_hoy_chip: list[dict] = []
        menores_silenciados: list[dict] = []
        for tarjeta in tarjetas:
            base = bool(tarjeta["en_chip"])
            es_urgente = (
                tarjeta["tipo"] != "fuente"
                and (tarjeta["urgencia"] == "urgente"
                     or tarjeta["nivel"] == "rojo"))
            empeorado = (
                tarjeta["estado_presentacion"] == "empeorado")
            if not base:
                tarjeta["anuncio_chip"] = "no"
            elif es_urgente:
                tarjeta["anuncio_chip"] = "urgente"
                urgentes_chip.append(tarjeta)
            elif empeorado:
                # Empeorar de forma declarada se anuncia al
                # instante aunque sea menor.
                tarjeta["anuncio_chip"] = "empeorado"
                empeorados_chip.append(tarjeta)
            elif silencio_info["silencio_vigente"]:
                tarjeta["anuncio_chip"] = "silencio"
                tarjeta["en_chip"] = False
                menores_silenciados.append(tarjeta)
                tarjeta["presentacion_texto"] += (
                    " Ahora es hora de silencio (hasta las "
                    + str(silencio_info["silencio_fin"])
                    + ", hora de Madrid): este aviso menor no sube "
                    "al aviso de la barra ni se anuncia al entrar; "
                    "irá agrupado en el resumen. Aquí en el centro "
                    "se enseña igual: silenciar no es esconder.")
            elif tarjeta["id"] in ids_en_resumen and resumen["visto"]:
                tarjeta["anuncio_chip"] = "resumen_visto"
                tarjeta["en_chip"] = False
                tarjeta["presentacion_texto"] += (
                    " Ya salió en el resumen de hoy y lo marcaste "
                    "visto: no vuelve al aviso de la barra por "
                    "comprobar lo mismo; sigue aquí hasta que se "
                    "resuelva o empeore de forma declarada.")
            elif tarjeta["id"] in ids_en_resumen:
                tarjeta["anuncio_chip"] = "resumen"
                menores_resumen_chip.append(tarjeta)
                tarjeta["presentacion_texto"] += (
                    " Aviso menor: va agrupado en el resumen de "
                    "hoy, sin gotear al aviso de la barra uno a "
                    "uno; su tarjeta sigue aquí entera.")
            elif tarjeta["id"] in ids_ya_resumidos_vistos and not (
                    self._instante_detalle(
                        tarjeta.get("pospuesto_hasta"))
                    and self._instante_detalle(
                        tarjeta.get("pospuesto_hasta"))
                    > ids_ya_resumidos_vistos[tarjeta["id"]]):
                tarjeta["anuncio_chip"] = "resumen_visto"
                tarjeta["en_chip"] = False
                tarjeta["presentacion_texto"] += (
                    " Ya salió en un resumen anterior y lo marcaste "
                    "visto: no vuelve al aviso de la barra por seguir "
                    "abierto; sigue aquí hasta que se resuelva o "
                    "empeore de forma declarada.")
            else:
                tarjeta["anuncio_chip"] = "menor_agrupado"
                menores_hoy_chip.append(tarjeta)
                tarjeta["presentacion_texto"] += (
                    " Aviso menor nuevo de hoy: no gotea al aviso "
                    "de la barra uno a uno; queda agrupado y saldrá "
                    "en el resumen de mañana. Su tarjeta sigue aquí "
                    "entera.")
            tarjeta["en_chip_agrupado"] = tarjeta["anuncio_chip"] in (
                "resumen", "menor_agrupado")
        en_chip = [t for t in tarjetas if t["en_chip"]]
        cuenta = len(en_chip)
        partes_chip: list[str] = []
        if urgentes_chip:
            if len(urgentes_chip) == 1:
                partes_chip.append(
                    "1 aviso urgente: "
                    + urgentes_chip[0]["titulo_corto"])
            else:
                partes_chip.append(
                    f"{len(urgentes_chip)} avisos urgentes")
        if empeorados_chip:
            if len(empeorados_chip) == 1:
                partes_chip.append(
                    "1 aviso menor que ha empeorado: "
                    + empeorados_chip[0]["titulo_corto"])
            else:
                partes_chip.append(
                    f"{len(empeorados_chip)} avisos menores que "
                    "han empeorado")
        if menores_resumen_chip:
            n = len(menores_resumen_chip)
            partes_chip.append(
                f"resumen con {n} aviso{'s' if n != 1 else ''} "
                f"menor{'es' if n != 1 else ''}"
                + (f" ({menores_resumen_chip[0]['titulo_corto']})"
                   if n == 1 else ""))
        if menores_hoy_chip:
            n = len(menores_hoy_chip)
            partes_chip.append(
                f"{n} aviso{'s' if n != 1 else ''} "
                f"menor{'es' if n != 1 else ''} agrupado"
                f"{'s' if n != 1 else ''} para el resumen de mañana"
                + (f" ({menores_hoy_chip[0]['titulo_corto']})"
                   if n == 1 else ""))
        if (resumen_pendiente and not menores_resumen_chip
                and not silencio_info["silencio_vigente"]):
            partes_chip.append("resumen de hoy sin ver")
        # Sin poder comprobar no es «ninguno sin ver» tranquilo
        # La urgente sin comprobar se declara en el
        # chip también en silencio, sin contar como urgente
        # abierto; la menor, fuera del silencio como lo menor.
        ids_sin_comprobar = {
            f["regla_id"] for f in no_eval_resumen}
        urgentes_sin_comprobar_chip = sum(
            1 for rid in ids_sin_comprobar
            if (por_regla.get(rid) or {}).get("urgencia")
            == "urgente")
        menores_sin_comprobar_chip = (
            len(ids_sin_comprobar) - urgentes_sin_comprobar_chip)
        if urgentes_sin_comprobar_chip:
            n = urgentes_sin_comprobar_chip
            partes_chip.append(
                f"{n} aviso{'s' if n != 1 else ''} "
                f"urgente{'s' if n != 1 else ''} sin poder "
                "comprobar (no se sabe si hay algo urgente)")
        elif (menores_sin_comprobar_chip
                and not silencio_info["silencio_vigente"]):
            n = menores_sin_comprobar_chip
            partes_chip.append(
                f"{n} aviso{'s' if n != 1 else ''} sin poder "
                "comprobar")
        if partes_chip:
            chip_texto = "; ".join(partes_chip)
            chip_texto = chip_texto[0].upper() + chip_texto[1:]
        elif silencio_info["silencio_vigente"]:
            chip_texto = (
                "Avisos: ninguno urgente sin ver (silencio hasta "
                "las " + str(silencio_info["silencio_fin"]) + ")")
        else:
            chip_texto = "Avisos: ninguno sin ver"
        if urgentes_chip:
            chip_nivel = "rojo"
        elif (empeorados_chip or menores_resumen_chip
                or menores_hoy_chip or menores_silenciados
                or resumen_pendiente or partes_chip):
            chip_nivel = "ambar"
        else:
            chip_nivel = "verde"
        # Lo anunciable al entrar o al fin del silencio: urgente,
        # empeorado y el resumen agrupado una sola vez; lo menor
        # suelto de hoy no se anuncia uno a uno.
        cuenta_anunciable = (
            len(urgentes_chip) + len(empeorados_chip)
            + (1 if resumen_pendiente
               and not silencio_info["silencio_vigente"] else 0))
        anuncio_texto = None
        if urgentes_chip or empeorados_chip:
            anuncio_texto = chip_texto
        elif resumen_pendiente and not silencio_info[
                "silencio_vigente"]:
            anuncio_texto = (
                "Resumen de avisos listo: "
                + (resumen["lectura_lector"] if resumen else ""))
        es_vacio = not tarjetas and not reglas
        if not tarjetas and ids_sin_comprobar:
            # Todas huérfanas/no evaluables: el vacío no declara
            # que lo vigilado no está pasando, porque no se sabe
            
            n = len(ids_sin_comprobar)
            vacio_texto = (
                "Ahora no hay avisos abiertos que se puedan "
                f"comprobar: {n} aviso{'s' if n != 1 else ''} "
                f"activo{'s' if n != 1 else ''} no se "
                f"{'han' if n != 1 else 'ha'} podido comprobar"
                + (" y de lo urgente no se sabe si está pasando"
                   if urgentes_sin_comprobar_chip else "")
                + ". No es un «no pasa nada»: abajo, en «Avisos "
                "que vigilas», cada regla declara su motivo y "
                "puedes borrar la que ya no se pueda vigilar."
                + (" Sí ha pasado antes: hay avisos ya resueltos "
                   "guardados." if hay_resueltos else ""))
        elif es_vacio:
            vacio_texto = (
                "Todavía no vigilas ninguna cifra. Un aviso te dice, "
                "dentro de ETLMaster al entrar, si una cifra baja o "
                "sube de lo que tú pongas, si varía frente al "
                "periodo anterior, si la fuente deja de actualizar "
                "o si una entidad importante deja de tener "
                "actividad: un aviso por problema, no por cada "
                "comprobación. Crea el primero desde un indicador "
                "del panel con «Avisarme cuando…». Con ETLMaster "
                "cerrado no avisa y no hay correo ni mensaje.")
        elif not tarjetas and hay_resueltos:
            vacio_texto = (
                "Ahora no hay avisos abiertos. Sí ha pasado antes: "
                "hay avisos ya resueltos guardados en el "
                "histórico de abajo, con su fecha y su cifra de "
                "entonces.")
        elif not tarjetas:
            vacio_texto = (
                "Ahora no hay avisos abiertos: lo que vigilas no "
                "está pasando en la última comprobación declarada.")
        else:
            vacio_texto = ""
        return {
            "proyecto_id": proyecto_id,
            "comprobada_en": ahora.isoformat(),
            "comprobada_texto": self._momento_madrid_texto(ahora),
            "chip": {
                "cuenta": cuenta,
                "texto": chip_texto,
                "nivel": chip_nivel,
                "episodios_en_chip": [t["id"] for t in en_chip],
                "cuenta_urgentes": len(urgentes_chip),
                "cuenta_empeorados": len(empeorados_chip),
                "cuenta_menores_agrupados": (
                    len(menores_resumen_chip)
                    + len(menores_hoy_chip)),
                "cuenta_menores_silenciados": len(menores_silenciados),
                "resumen_pendiente": resumen_pendiente,
                "cuenta_anunciable": cuenta_anunciable,
                "anuncio_texto": anuncio_texto,
                "silencio_vigente": silencio_info["silencio_vigente"],
                "declaracion": (
                    "La cuenta es de avisos abiertos que suben a la "
                    "barra: urgentes y empeorados al momento, "
                    "menores agrupados en el resumen sin contarlos "
                    "como urgentes y sin gotear uno a uno. En hora "
                    "de silencio lo menor no sube ni se anuncia; lo "
                    "urgente sí. La alerta generada de salud del "
                    "panel y el aviso de fuente tarde de la cabecera "
                    "no se cuentan dos veces aquí."),
            },
            "resumen": resumen,
            "silencio": silencio_info["silencio"],
            "silencio_origen": silencio_info["silencio_origen"],
            "silencio_vigente": silencio_info["silencio_vigente"],
            "silencio_fin": silencio_info["silencio_fin"],
            "silencio_declarado": silencio_info["silencio_declarado"],
            "silencio_aviso": silencio_info["silencio_aviso"],
            "tarjetas": tarjetas,
            "no_evaluables": no_evaluables,
            "avisos_que_vigilas": vigilas,
            "hay_resueltos": hay_resueltos,
            "historico": self._resumen_historico_centro(proyecto_id),
            "vacio": {"es_vacio": es_vacio, "declaracion": vacio_texto},
            "declaracion": (
                "Se comprueba cuando llegan datos nuevos o al "
                "entrar; con ETLMaster cerrado no avisa, y al "
                "volver se enseña con su fecha real. Sin correo, "
                "sin mensaje y sin enlace para compartir el aviso: "
                "avisa dentro de ETLMaster a quien abre este "
                "proyecto."),
        }
