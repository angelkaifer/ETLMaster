"""Registro e histórico de avisos con retención declarada.

Qué saltó, cuándo y quién lo vio, con el histórico acotado y
su purga declarada en llano.
"""

import contextlib
from datetime import UTC, datetime
from typing import Any

from etlmaster.dashboard.avisos_reglas import (
    MAX_HISTORICO_MOSTRADO,
    MAX_REGLAS_ACTIVAS_PROYECTO,
    RETENCION_HISTORICO_MESES,
    nombre_cifra,
)
from etlmaster.dashboard.exportacion import sin_enlaces_ni_rutas
from etlmaster.datos.registro import ACTOR_CUENTA

from .comun import _ARRANQUES_ACTIVIDAD_AVISO, _ErrorRegistroAviso, _sumar_meses


class _AvisosRegistro:
    def _quien_registro_aviso(self) -> str:
        """Quién, sin inventar personas.

        En local no hay cuentas: «en este equipo». En servidor cada
        cuenta tiene su base aislada: «la cuenta dueña de este
        proyecto». Ningún nombre de persona se inventa y otra
        cuenta no lee este registro porque vive en su base.
        """
        actor = self._actor_registro()
        if actor.tipo == ACTOR_CUENTA and actor.correo:
            return actor.correo
        return ("la cuenta dueña de este proyecto"
                if self.modo_servidor else "en este equipo")

    def _registrar_evento_aviso(
        self, proyecto_id: str, tipo: str, texto: str,
        fecha: datetime | None = None, regla_id: str | None = None,
        episodio_id: str | None = None, detalle: dict | None = None,
        actividad: bool = True,
    ) -> dict:
        """Apunta un hecho en el registro y en la actividad.

        Una línea por hecho, sin valores personales, sin rutas
        ni enlaces. Si guardar el registro falla, se levanta un
        error llano y la acción no se presenta como hecha en
        silencio: quien llama deshace lo suyo si puede y
        al reintentar el estado queda coherente. Evento y línea de
        actividad son las dos huellas del mismo hecho: si la línea
        falla tras guardar el evento, el evento recién guardado se
        retira antes de avisar, para que el histórico no afirme un
        hecho que no ocurrió ni se duplique al reintentar.
        """
        fecha = fecha or self._ahora()
        texto = str(sin_enlaces_ni_rutas(texto))
        evento = None
        hecho_registro = None
        try:
            evento = self.repo.guardar_registro_aviso_dashboard({
                "proyecto_id": proyecto_id,
                "regla_id": regla_id,
                "episodio_id": episodio_id,
                "tipo": tipo,
                "fecha": fecha,
                "quien": self._quien_registro_aviso(),
                "texto": texto,
                "detalle": detalle or {},
            })
            # Visto/pospuesto también en el registro
            # general, firmado por la sesión que lo hizo.
            # Antes que la línea de actividad y dentro del mismo
            # try: si algo no se guarda, evento y hecho se
            # retiran y la acción no se da por hecha, sin
            # dejar ninguna huella afirmando lo que no ocurrió.
            tipo_registro = {
                "episodio_visto": "aviso_visto",
                "resumen_visto": "aviso_visto",
                "episodio_pospuesto": "aviso_pospuesto",
            }.get(tipo)
            if tipo_registro is not None:
                hecho_registro = self.registrar_hecho_registro(
                    tipo_registro, texto, proyecto_id=proyecto_id,
                    fecha=fecha,
                    detalle={
                        "episodio_id": episodio_id,
                        "regla_id": regla_id,
                        "resumen_id": (detalle or {}).get(
                            "resumen_id"),
                    })
            if actividad:
                self._registrar_actividad(
                    proyecto_id, texto, fecha)
        except Exception as error:
            if hecho_registro is not None:
                with contextlib.suppress(Exception):
                    self.repo.borrar_hecho_registro(
                        hecho_registro["id"])
            if evento is not None:
                with contextlib.suppress(Exception):
                    self.repo.borrar_registro_aviso_dashboard(
                        proyecto_id, evento["id"])
            raise _ErrorRegistroAviso(
                "No se ha podido guardar el registro de este "
                "aviso, así que la acción no se da por hecha en "
                "silencio: revisa el espacio en disco y vuelve a "
                "intentarlo; el centro y el histórico enseñan el "
                "estado real al reintentar. "
                f"Detalle para soporte: {type(error).__name__}."
            ) from None
        return evento

    @staticmethod
    def _conserva_hasta(fecha: datetime) -> datetime:
        """Hasta cuándo se conserva lo resuelto o el evento."""
        return _sumar_meses(fecha, RETENCION_HISTORICO_MESES)

    def _purgar_historico_avisos(
        self, proyecto_id: str, ahora: datetime | None = None,
    ) -> dict:
        """Purga solo lo caducado de 13 meses.

        Resueltos, eventos y resúmenes pasados de 13 meses se
        borran al listar el histórico y al evaluar; lo abierto,
        pospuesto o no evaluable no se purga nunca aunque sea
        viejo, y los eventos de un episodio abierto se quedan con
        él. Las líneas de aviso de la actividad del proyecto se
        purgan con la misma regla: una línea caducada solo
        se conserva si casa cuenta a cuenta con un evento vivo que
        dejó línea (lo abierto, o lo resuelto hace poco aunque se
        abriera hace mucho); la actividad que no es de avisos no
        se toca. La purga se declara con sus cuentas, nunca en
        silencio, y no toca fotos ni datos.
        """
        ahora = ahora or self._ahora()
        episodios = self.repo.listar_episodios_aviso_dashboard(
            proyecto_id)
        por_id = {e["id"]: e for e in episodios}
        episodio_ids = [
            e["id"] for e in episodios
            if e["estado"] == "resuelto" and e.get("resuelta_en")
            and self._conserva_hasta(e["resuelta_en"]) <= ahora]
        caducados = set(episodio_ids)
        registro_ids = []
        eventos = self.repo.listar_registro_aviso_dashboard(
            proyecto_id)
        for evento in eventos:
            episodio = por_id.get(evento.get("episodio_id") or "")
            if episodio is not None and episodio["estado"] == "abierto":
                continue  # lo abierto nunca se purga
            if episodio is not None and episodio["id"] in caducados:
                registro_ids.append(evento["id"])
            elif episodio is not None and episodio.get("resuelta_en"):
                if self._conserva_hasta(
                        episodio["resuelta_en"]) <= ahora:
                    registro_ids.append(evento["id"])
            elif self._conserva_hasta(evento["fecha"]) <= ahora:
                registro_ids.append(evento["id"])
        resumen_ids = [
            r["id"] for r in
            self.repo.listar_resumenes_aviso_dashboard(proyecto_id)
            if self._conserva_hasta(r["compuesto_en"]) <= ahora]
        # Líneas de actividad de aviso caducadas: también
        # las huérfanas cuyo evento ya se purgó en una pasada
        # anterior. Un evento vivo que dejó línea protege una
        # línea de su misma fecha y texto; el reconstruido no
        # dejó línea y no protege ninguna.
        purgados = set(registro_ids)
        protegidas: dict[tuple, int] = {}
        for evento in eventos:
            if evento["id"] in purgados:
                continue
            if (evento.get("detalle") or {}).get("reconstruido"):
                continue
            clave = (evento["fecha"], evento["texto"])
            protegidas[clave] = protegidas.get(clave, 0) + 1
        actividad_ids = []
        for linea in self.repo.listar_actividad_con_id(proyecto_id):
            if self._conserva_hasta(linea["fecha"]) > ahora:
                continue
            if not linea["texto"].startswith(
                    _ARRANQUES_ACTIVIDAD_AVISO):
                continue  # actividad ajena a los avisos: no se toca
            clave = (linea["fecha"], linea["texto"])
            if protegidas.get(clave):
                protegidas[clave] -= 1
                continue  # su evento sigue vivo: la línea también
            actividad_ids.append(linea["id"])
        cuentas = {"episodios": 0, "eventos": 0, "resumenes": 0,
                   "actividad": 0}
        if episodio_ids or registro_ids or resumen_ids \
                or actividad_ids:
            cuentas = self.repo.purgar_historico_aviso_dashboard(
                proyecto_id, episodio_ids, registro_ids, resumen_ids,
                actividad_ids)
        total = sum(cuentas.values())
        return {
            **cuentas,
            "declaracion": (
                f"Purga de retención al mirar: {cuentas['episodios']} "
                f"episodios resueltos, {cuentas['eventos']} eventos, "
                f"{cuentas['resumenes']} resúmenes y "
                f"{cuentas['actividad']} líneas de aviso de la "
                "actividad del proyecto de más de "
                f"{RETENCION_HISTORICO_MESES} meses borrados; lo "
                "abierto no se ha tocado."
                if total else
                "Sin purga: nada del histórico ha pasado de "
                f"{RETENCION_HISTORICO_MESES} meses."),
        }

    def _completar_registro_avisos(
        self, proyecto_id: str,
    ) -> None:
        """Episodios y resúmenes sin evento lo ganan fechado.

        Lo anterior a y lo que quedó sin registrar por un fallo
        al guardar no se inventa: el evento se fecha en la apertura,
        resolución o composición reales guardadas, se marca
        reconstruido y no deja línea nueva en la actividad. Al
        reintentar tras un fallo, centro, chip elegida histórico quedan
        coherentes sin duplicar el hecho.
        """
        eventos = self.repo.listar_registro_aviso_dashboard(
            proyecto_id)
        con_evento = {
            (e["tipo"], e.get("episodio_id")) for e in eventos}
        resumenes_con_evento = {
            (e.get("detalle") or {}).get("resumen_id")
            for e in eventos if e["tipo"] == "resumen_compuesto"}
        for episodio in self.repo.listar_episodios_aviso_dashboard(
                proyecto_id):
            detalle = episodio.get("detalle") or {}
            frase = (detalle.get("frase_apertura")
                     or detalle.get("frase") or "un aviso vigilado")
            if ("episodio_abierto", episodio["id"]) not in con_evento:
                self._registrar_evento_aviso(
                    proyecto_id, "episodio_abierto",
                    f"Aviso abierto: «{frase}»"
                    + (f" Valía {detalle['cifra_texto']}."
                       if detalle.get("cifra_texto") else ""),
                    fecha=episodio["abierta_en"],
                    regla_id=episodio["regla_id"],
                    episodio_id=episodio["id"],
                    detalle=self._detalle_snapshot_episodio(episodio),
                    actividad=False)
            if episodio["estado"] == "resuelto" and (
                    "episodio_resuelto", episodio["id"]
            ) not in con_evento:
                self._registrar_evento_aviso(
                    proyecto_id, "episodio_resuelto",
                    f"Aviso resuelto: «{frase}»",
                    fecha=episodio.get("resuelta_en")
                    or episodio["ultima_comprobacion_en"],
                    regla_id=episodio["regla_id"],
                    episodio_id=episodio["id"],
                    detalle=self._detalle_snapshot_episodio(episodio),
                    actividad=False)
        for resumen in self.repo.listar_resumenes_aviso_dashboard(
                proyecto_id):
            if resumen["id"] not in resumenes_con_evento:
                payload = self._payload_resumen(
                    resumen, resumen["compuesto_en"])
                self._registrar_evento_aviso(
                    proyecto_id, "resumen_compuesto",
                    f"{payload['titulo']} compuesto el "
                    f"{payload['compuesto_texto']}: "
                    f"{payload['declaracion']}",
                    fecha=resumen["compuesto_en"],
                    detalle={"resumen_id": resumen["id"],
                             "dia": resumen["dia"],
                             "cuentas": payload["cuentas"],
                             "reconstruido": True},
                    actividad=False)

    @staticmethod
    def _detalle_snapshot_episodio(episodio: dict) -> dict:
        """Lo que avisó entonces, sin personales."""
        detalle = episodio.get("detalle") or {}
        return {
            "reconstruido": True,
            "tipo_episodio": episodio.get("tipo"),
            "estado": episodio.get("estado"),
            "nivel": episodio.get("nivel"),
            "urgencia": episodio.get("urgencia"),
            "frase": detalle.get("frase_apertura")
            or detalle.get("frase"),
            "cifra": episodio.get("cifra"),
            "cifra_texto": detalle.get("cifra_texto_apertura")
            or detalle.get("cifra_texto"),
            "umbral": episodio.get("umbral"),
            "umbral_texto": detalle.get("umbral_texto_apertura")
            or detalle.get("umbral_texto"),
            "recorte": detalle.get("recorte_apertura")
            or detalle.get("recorte"),
            "desde_cuando": episodio.get("desde_etiqueta"),
            "periodo": episodio.get("periodo_etiqueta"),
            "abierta_en": episodio["abierta_en"].isoformat(),
            "resuelta_en": (
                episodio["resuelta_en"].isoformat()
                if episodio.get("resuelta_en") else None),
            "cifra_resolucion": episodio.get("cifra_resolucion"),
        }

    def _payload_historico_episodio(
        self, episodio: dict, reglas_vivas: set[str],
        ahora: datetime,
    ) -> dict:
        """Episodio del histórico con su verdad fechada."""
        detalle = episodio.get("detalle") or {}
        regla_borrada = episodio["regla_id"] not in reglas_vivas
        abierto = episodio["estado"] == "abierto"
        antiguedad_dias = max(
            0, (ahora - episodio["abierta_en"]).days) if abierto else None
        conserva_hasta = (
            self._conserva_hasta(episodio["resuelta_en"])
            if episodio.get("resuelta_en") else None)
        presentacion = self._presentacion_episodio(episodio, ahora)
        frase = detalle.get("frase_apertura") or detalle.get("frase")
        estado_texto = (
            "Abierto" if abierto else "Resuelto")
        if episodio["tipo"] == "fuente":
            estado_texto += " · de fuente"
        if regla_borrada:
            estado_texto += " · de regla borrada"
        lectura = (
            f"{estado_texto}. {frase or 'Aviso vigilado'}. "
            f"Abierto el "
            f"{self._momento_madrid_texto(episodio['abierta_en'])}"
            + (f", desde {episodio['desde_etiqueta']}"
               if episodio.get("desde_etiqueta") else "")
            + (f". Resuelto el "
               f"{self._momento_madrid_texto(episodio['resuelta_en'])}"
               if episodio.get("resuelta_en") else
               f". Sigue abierto; última comprobación el "
               f"{self._momento_madrid_texto(episodio['ultima_comprobacion_en'])}")
            + ".")
        return {
            "id": episodio["id"],
            "regla_id": episodio["regla_id"],
            "regla_borrada": regla_borrada,
            "tipo": episodio["tipo"],
            "estado": episodio["estado"],
            "estado_texto": estado_texto,
            "nivel": episodio["nivel"],
            "urgencia": episodio["urgencia"],
            "frase_entonces": frase,
            "cifra": episodio.get("cifra"),
            "cifra_texto": detalle.get("cifra_texto_apertura")
            or detalle.get("cifra_texto"),
            "cifra_actual_texto": detalle.get("cifra_texto"),
            "umbral": episodio.get("umbral"),
            "umbral_texto": detalle.get("umbral_texto_apertura")
            or detalle.get("umbral_texto"),
            "recorte_texto": detalle.get("recorte_apertura")
            or detalle.get("recorte"),
            "desde_cuando": episodio.get("desde_etiqueta"),
            "periodo": episodio.get("periodo_etiqueta"),
            "abierta_en": episodio["abierta_en"].isoformat(),
            "abierta_texto": self._momento_madrid_texto(
                episodio["abierta_en"]),
            "ultima_comprobacion_en": episodio[
                "ultima_comprobacion_en"].isoformat(),
            "ultima_comprobacion_texto": self._momento_madrid_texto(
                episodio["ultima_comprobacion_en"]),
            "resuelta_en": (
                episodio["resuelta_en"].isoformat()
                if episodio.get("resuelta_en") else None),
            "resuelta_texto": (
                self._momento_madrid_texto(episodio["resuelta_en"])
                if episodio.get("resuelta_en") else None),
            "cifra_resolucion": episodio.get("cifra_resolucion"),
            "visto_texto": presentacion["visto_texto"],
            "pospuesto_texto": presentacion["pospuesto_texto"],
            "estado_presentacion": presentacion[
                "estado_presentacion"],
            "antiguedad_dias": antiguedad_dias,
            "antiguedad_texto": (
                f"Abierto desde hace {antiguedad_dias} "
                f"{'día' if antiguedad_dias == 1 else 'días'}: lo "
                "abierto no se purga por retención, se declara."
                if abierto and antiguedad_dias is not None
                and antiguedad_dias >= 30 else None),
            "conserva_hasta": (
                conserva_hasta.isoformat() if conserva_hasta else None),
            "conserva_hasta_texto": (
                "Se conserva hasta el "
                + self._momento_madrid_texto(conserva_hasta)
                + f" ({RETENCION_HISTORICO_MESES} meses desde su "
                "resolución) y luego se purga al listar o evaluar."
                if conserva_hasta else
                "Abierto: no se purga por retención."),
            "declaracion": detalle.get("declaracion"),
            "lectura_lector": lectura,
        }

    def historico_avisos(
        self, proyecto_id: str, filtro: str = "todos",
    ) -> dict:
        """Histórico consultable desde el centro.

        Abiertos, resueltos y de fuente con filtros llanos y orden
        declarado (apertura más reciente primero); eventos del
        registro por fecha real con desempate de hecho y resúmenes
        releídos tal como se compusieron. Al listar se purga lo
        caducado de 13 meses y se declara; lo abierto va siempre
        entero y resueltos, eventos y resúmenes se acotan a los
        más recientes declarando la cuenta total, sin corte en
        silencio. Sin histórico de otro proyecto ni de otra
        cuenta: vive en la base de este proyecto.
        """
        self._proyecto_o_error(proyecto_id)
        if filtro not in ("todos", "abiertos", "resueltos", "fuente"):
            raise ValueError(
                "El filtro del histórico tiene que ser «todos», "
                "«abiertos», «resueltos» o «de fuente».")
        ahora = self._ahora()
        with self._cerrojo_avisos(proyecto_id):
            purga = self._purgar_historico_avisos(proyecto_id, ahora)
            self._completar_registro_avisos(proyecto_id)
            reglas = self.repo.listar_reglas_aviso_dashboard(
                proyecto_id)
            reglas_vivas = {r["id"] for r in reglas}
            episodios = self.repo.listar_episodios_aviso_dashboard(
                proyecto_id)
            eventos = self.repo.listar_registro_aviso_dashboard(
                proyecto_id)
            resumenes = self.repo.listar_resumenes_aviso_dashboard(
                proyecto_id)
        payloads = [
            self._payload_historico_episodio(e, reglas_vivas, ahora)
            for e in episodios]
        # Episodios de reglas ya borradas: el episodio se fue con
        # la regla, pero su evento de apertura guarda lo que avisó
        # entonces y el histórico lo enseña declarado como de
        # regla borrada, nunca huérfano sin explicación.
        vivos = {e["id"] for e in episodios}
        resueltos_evento = {
            e.get("episodio_id") for e in eventos
            if e["tipo"] == "episodio_resuelto"}
        for evento in eventos:
            if evento["tipo"] != "episodio_abierto" \
                    or not evento.get("episodio_id") \
                    or evento["episodio_id"] in vivos:
                continue
            detalle = evento.get("detalle") or {}
            resuelta = self._instante_detalle(
                detalle.get("resuelta_en"))
            estado = (
                "resuelto" if evento["episodio_id"]
                in resueltos_evento or resuelta else "abierto_al_borrar")
            conserva_hasta = (
                self._conserva_hasta(resuelta) if resuelta else None)
            payloads.append({
                "id": evento["episodio_id"],
                "regla_id": evento.get("regla_id"),
                "regla_borrada": True,
                "tipo": detalle.get("tipo_episodio") or "umbral",
                "estado": estado,
                "estado_texto": (
                    "Resuelto · de regla borrada"
                    if estado == "resuelto" else
                    "Estaba abierto al borrar la regla · de regla "
                    "borrada"),
                "nivel": detalle.get("nivel") or "ambar",
                "urgencia": detalle.get("urgencia") or "menor",
                "frase_entonces": detalle.get("frase"),
                "cifra": detalle.get("cifra"),
                "cifra_texto": detalle.get("cifra_texto"),
                "cifra_actual_texto": None,
                "umbral": detalle.get("umbral"),
                "umbral_texto": detalle.get("umbral_texto"),
                "recorte_texto": detalle.get("recorte"),
                "desde_cuando": detalle.get("desde_cuando"),
                "periodo": detalle.get("periodo"),
                "abierta_en": evento["fecha"].isoformat(),
                "abierta_texto": self._momento_madrid_texto(
                    evento["fecha"]),
                "ultima_comprobacion_en": None,
                "ultima_comprobacion_texto": None,
                "resuelta_en": (
                    resuelta.isoformat() if resuelta else None),
                "resuelta_texto": (
                    self._momento_madrid_texto(resuelta)
                    if resuelta else None),
                "cifra_resolucion": detalle.get("cifra_resolucion"),
                "visto_texto": None,
                "pospuesto_texto": None,
                "estado_presentacion": "regla_borrada",
                "antiguedad_dias": None,
                "antiguedad_texto": None,
                "conserva_hasta": (
                    conserva_hasta.isoformat()
                    if conserva_hasta else None),
                "conserva_hasta_texto": (
                    "Su historia se conserva hasta el "
                    + self._momento_madrid_texto(conserva_hasta)
                    + f" ({RETENCION_HISTORICO_MESES} meses) y luego "
                    "se purga al listar o evaluar."
                    if conserva_hasta else
                    "Su historia queda en el registro hasta la "
                    f"purga de {RETENCION_HISTORICO_MESES} meses."),
                "declaracion": (
                    "La regla de este aviso se borró: el episodio "
                    "se borró con ella y aquí queda su historia "
                    "declarada, con la frase y la cifra de "
                    "entonces."),
                "lectura_lector": (
                    "Episodio de regla borrada. "
                    + str(detalle.get("frase") or "Aviso vigilado")
                    + ". Abierto el "
                    + self._momento_madrid_texto(evento["fecha"])
                    + "."),
            })
        payloads.sort(
            key=lambda p: (p["abierta_en"], p["id"]), reverse=True)
        cuentas = {
            "abiertos": sum(
                1 for p in payloads if p["estado"] == "abierto"),
            "resueltos": sum(
                1 for p in payloads if p["estado"] == "resuelto"),
            "fuente": sum(
                1 for p in payloads if p["tipo"] == "fuente"),
            "de_regla_borrada": sum(
                1 for p in payloads if p["regla_borrada"]),
            "eventos": len(eventos),
            "resumenes": len(resumenes),
            "reglas_activas": sum(
                1 for r in reglas if r.get("estado") == "activa"),
        }
        if filtro == "abiertos":
            elegidos = [
                p for p in payloads if p["estado"] == "abierto"]
        elif filtro == "resueltos":
            elegidos = [
                p for p in payloads if p["estado"] == "resuelto"]
        elif filtro == "fuente":
            elegidos = [p for p in payloads if p["tipo"] == "fuente"]
        else:
            elegidos = payloads
        # Límite declarado: lo abierto siempre entero; el
        # resto se acota a los más recientes diciendo cuántos hay.
        abiertos_elegidos = [
            p for p in elegidos if p["estado"] == "abierto"]
        resto = [p for p in elegidos if p["estado"] != "abierto"]
        resto_mostrado = resto[:MAX_HISTORICO_MOSTRADO]
        mostrados = sorted(
            abiertos_elegidos + resto_mostrado,
            key=lambda p: (p["abierta_en"], p["id"]), reverse=True)
        eventos_ordenados = sorted(
            eventos, key=lambda e: (e["fecha"], e["id"]),
            reverse=True)
        eventos_mostrados = eventos_ordenados[:MAX_HISTORICO_MOSTRADO]
        resumenes_ordenados = sorted(
            resumenes, key=lambda r: r["dia"], reverse=True)
        resumenes_mostrados = resumenes_ordenados[
            :MAX_HISTORICO_MOSTRADO]
        limite_alcanzado = bool(
            len(resto) > MAX_HISTORICO_MOSTRADO
            or len(eventos) > MAX_HISTORICO_MOSTRADO
            or len(resumenes) > MAX_HISTORICO_MOSTRADO)
        es_vacio = not payloads and not eventos and not resumenes
        return {
            "proyecto_id": proyecto_id,
            "filtro": filtro,
            "filtros": [
                {"clave": "todos", "texto": "Todos"},
                {"clave": "abiertos", "texto": "Abiertos"},
                {"clave": "resueltos", "texto": "Resueltos"},
                {"clave": "fuente", "texto": "De fuente"},
            ],
            "orden_declarado": (
                "Episodios por apertura más reciente primero; "
                "eventos por fecha real más reciente primero y, en "
                "el mismo instante, el último hecho primero; "
                "resúmenes por día más reciente primero. Las "
                "fechas visibles van en hora de Madrid y lo "
                "guardado en UTC."),
            "quien": self._quien_registro_aviso(),
            "cuentas": cuentas,
            "episodios": mostrados,
            "episodios_total_filtro": len(elegidos),
            "eventos": [
                {
                    "id": e["id"],
                    "tipo": e["tipo"],
                    "fecha": e["fecha"].isoformat(),
                    "fecha_texto": self._momento_madrid_texto(
                        e["fecha"]),
                    "quien": e["quien"],
                    "texto": e["texto"],
                    "regla_id": e.get("regla_id"),
                    "episodio_id": e.get("episodio_id"),
                    "regla_borrada": bool(
                        e.get("regla_id")
                        and e["regla_id"] not in reglas_vivas),
                    "detalle": e.get("detalle") or {},
                    "lectura_lector": (
                        self._momento_madrid_texto(e["fecha"])
                        + f", {e['quien']}: {e['texto']}"),
                }
                for e in eventos_mostrados],
            "resumenes": [
                self._payload_resumen(r, ahora)
                for r in resumenes_mostrados],
            "retencion": {
                "meses": RETENCION_HISTORICO_MESES,
                "declaracion": (
                    "Los episodios resueltos, los eventos del "
                    "registro, los resúmenes y las líneas de aviso "
                    "de la actividad del proyecto se conservan "
                    f"{RETENCION_HISTORICO_MESES} meses desde su "
                    "resolución o su fecha y se purgan al listar "
                    "el histórico o al evaluar; cada resuelto "
                    "declara «se conserva hasta el…». Lo abierto, "
                    "pospuesto o sin poder comprobar no se purga "
                    "nunca: su antigüedad se declara."),
                "purga": purga,
            },
            "limite": {
                "maximo_mostrado": MAX_HISTORICO_MOSTRADO,
                "alcanzado": limite_alcanzado,
                "declaracion": (
                    f"El histórico enseña lo abierto entero y "
                    f"como mucho los {MAX_HISTORICO_MOSTRADO} "
                    "resueltos, eventos y resúmenes más recientes "
                    f"de cada lista (hay {len(resto)} resueltos o "
                    f"de regla borrada en este filtro, "
                    f"{len(eventos)} eventos y {len(resumenes)} "
                    "resúmenes): nada se corta en silencio y la "
                    f"purga de {RETENCION_HISTORICO_MESES} meses "
                    "libera lo caducado. Exportar el panel no es "
                    "salida del histórico: no lo incluye."
                    if limite_alcanzado else
                    f"Sin límite alcanzado: se enseña todo (lo "
                    f"abierto entero y hasta "
                    f"{MAX_HISTORICO_MOSTRADO} resueltos, eventos "
                    "y resúmenes más recientes por lista)."),
                "reglas_activas": cuentas["reglas_activas"],
                "reglas_activas_maximo": MAX_REGLAS_ACTIVAS_PROYECTO,
                "reglas_declaracion": (
                    f"Este proyecto tiene "
                    f"{cuentas['reglas_activas']} avisos activos "
                    f"de {MAX_REGLAS_ACTIVAS_PROYECTO} como máximo "
                    "declarado: al llegar al límite se dice en "
                    "llano y la salida es pausar o borrar alguno "
                    "antes de activar otro."),
            },
            "vacio": {
                "es_vacio": es_vacio,
                "declaracion": (
                    "El histórico está vacío: todavía no ha "
                    "pasado ningún aviso ni se ha hecho nada con "
                    "uno en este proyecto. Cuando crees el primer "
                    "aviso, aquí quedará qué avisó, cuándo y qué "
                    "se hizo con él."
                    if es_vacio else
                    "Sin episodios en este filtro."
                    if not elegidos else ""),
            },
            "declaracion": (
                "Registro de qué avisó, cuándo, con qué cifra y "
                "umbral, cuándo se vio, se pospuso, se ajustó y "
                "cuándo se resolvió, "
                + ("por la cuenta dueña de este proyecto"
                   if self.modo_servidor else "en este equipo")
                + ", sin valores personales. Exportar el panel "
                "no exporta este histórico."),
        }

    def _resumen_historico_centro(self, proyecto_id: str) -> dict:
        """Cuentas del histórico para el centro, sin purgar."""
        episodios = self.repo.listar_episodios_aviso_dashboard(
            proyecto_id)
        eventos = self.repo.listar_registro_aviso_dashboard(
            proyecto_id)
        resumenes = self.repo.listar_resumenes_aviso_dashboard(
            proyecto_id)
        return {
            "cuentas": {
                "abiertos": sum(
                    1 for e in episodios
                    if e["estado"] == "abierto"),
                "resueltos": sum(
                    1 for e in episodios
                    if e["estado"] == "resuelto"),
                "fuente": sum(
                    1 for e in episodios if e["tipo"] == "fuente"),
                "eventos": len(eventos),
                "resumenes": len(resumenes),
            },
            "retencion_declaracion": (
                "Lo resuelto, los eventos, los resúmenes y las "
                "líneas de aviso de la actividad del proyecto se "
                f"conservan {RETENCION_HISTORICO_MESES} meses y "
                "se purgan al listar el histórico o al evaluar; "
                "lo abierto no se purga nunca."),
        }

    @staticmethod
    def _instante_detalle(valor: Any) -> datetime | None:
        if not isinstance(valor, str) or not valor.strip():
            return None
        try:
            fecha = datetime.fromisoformat(
                valor.strip().replace("Z", "+00:00"))
        except ValueError:
            return None
        if fecha.tzinfo is None:
            fecha = fecha.replace(tzinfo=UTC)
        return fecha.astimezone(UTC)

    def _presentacion_episodio(
        self, episodio: dict, ahora: datetime,
        regla_estado: str | None = None,
    ) -> dict:
        """Cómo se presenta un episodio abierto en chip y centro.

        En el chip cuentan los abiertos sin ver ni pospuestos
        vigentes; visto/pospuesto sigue en el centro marcado, y
        vuelve al chip al vencer el posponer o si empeoró de forma
        declarada después de verlo/posponerlo.
        """
        detalle = episodio.get("detalle") or {}
        visto_en = self._instante_detalle(detalle.get("visto_en"))
        pospuesto_hasta = self._instante_detalle(
            detalle.get("pospuesto_hasta"))
        pospuesto_en = self._instante_detalle(
            detalle.get("pospuesto_en"))
        empeorado_desde = self._instante_detalle(
            detalle.get("empeorado_desde"))
        marca = bool(detalle.get("empeorado_para_reavisar"))
        # La referencia es cuándo se vio o se pospuso, nunca hasta
        # cuándo dura el posponer: esa fecha es futura y el
        # empeoramiento de hoy jamás sería «después» de ella, así
        # que el pospuesto que empeora no reaparecía.
        # Episodio pospuesto antes de guardar pospuesto_en: la
        # marca solo nace tras posponer (posponer la limpia), así
        # que si está, el empeoramiento es posterior al posponer.
        referencia = max(
            [f for f in (visto_en, pospuesto_en) if f is not None],
            default=None)
        empeorado_tras_ver = bool(
            marca and (referencia is None or empeorado_desde is None
                       or empeorado_desde >= referencia))
        pospuesto_vigente = bool(
            pospuesto_hasta and pospuesto_hasta > ahora
            and not empeorado_tras_ver)
        visto_vigente = bool(visto_en and not empeorado_tras_ver
                             and not pospuesto_vigente)
        en_chip = bool(
            episodio["estado"] == "abierto"
            and not pospuesto_vigente and not visto_vigente)
        if pospuesto_vigente:
            estado = "pospuesto"
            texto = (
                "Pospuesto hasta el "
                + self._momento_madrid_texto(pospuesto_hasta)
                + ": no cuenta en el aviso de la barra y sigue "
                "visible aquí; reaparecerá al vencer si sigue "
                "pasando, o antes si empeora de forma declarada.")
        elif visto_vigente:
            estado = "visto"
            texto = (
                "Visto el " + self._momento_madrid_texto(visto_en)
                + ", sigue pasando: no vuelve al aviso de la barra "
                "por comprobar lo mismo; solo si empeora de forma "
                "declarada o es un aviso nuevo.")
        elif empeorado_tras_ver and referencia is not None:
            estado = "empeorado"
            texto = (
                "Ha empeorado de forma declarada desde que lo viste "
                "o pospusiste: vuelve al aviso de la barra antes de "
                "tiempo. "
                + str(detalle.get("motivo_reaviso") or ""))
        elif pospuesto_hasta and pospuesto_hasta <= ahora:
            estado = "sin_ver"
            texto = (
                "Pospuesto hasta el "
                + self._momento_madrid_texto(pospuesto_hasta)
                + " y sigue pasando: vuelve al aviso de la barra.")
        else:
            estado = "sin_ver"
            texto = "Sin ver: cuenta en el aviso de la barra."
        if regla_estado == "pausada":
            texto += (
                " La regla está pausada: el aviso queda declarado "
                "pausado, sin resolverse en silencio.")
        return {
            "estado_presentacion": estado,
            "en_chip": en_chip,
            "presentacion_texto": texto.strip(),
            "visto_en": visto_en.isoformat() if visto_en else None,
            "visto_texto": (
                self._momento_madrid_texto(visto_en) if visto_en else None),
            "pospuesto_hasta": (
                pospuesto_hasta.isoformat() if pospuesto_hasta else None),
            "pospuesto_texto": (
                self._momento_madrid_texto(pospuesto_hasta)
                if pospuesto_hasta else None),
            "pospuesto_en": (
                pospuesto_en.isoformat() if pospuesto_en else None),
        }

    @staticmethod
    def _titulo_corto_aviso(
        episodio: dict, payload_regla: dict | None,
    ) -> str:
        """De qué es el aviso, en corto y sin personales."""
        detalle = episodio.get("detalle") or {}
        if episodio["tipo"] == "fuente":
            fuente = (detalle.get("fuente") or {}).get("nombre")
            return (f"fuente «{fuente}» sin actualizar" if fuente
                    else "fuente sin actualizar")
        if episodio["tipo"] == "ausencia":
            entidad = (detalle.get("ausencia") or {}).get("entidad")
            return (f"{entidad} sin actividad" if entidad
                    else "entidad sin actividad")
        regla = (payload_regla or {}).get("regla") or {}
        if regla.get("titulo_cifra"):
            return str(regla["titulo_cifra"])
        if regla:
            return nombre_cifra(regla)
        return "una cifra vigilada"

    def _ver_en_panel_declarado(
        self, episodio: dict, payload_regla: dict | None,
    ) -> dict | None:
        """Recorte a reaplicar, declarado y sin personales.

        El payload del centro nunca lleva el valor personal, y
        el de «Ver en el panel» tampoco: el recorte
        personal se resuelve por dentro contra la regla guardada
        y en el panel solo queda la referencia al episodio, sin
        guardarlo como si lo hubiera puesto ella.
        """
        if episodio["tipo"] == "fuente" or not payload_regla \
                or payload_regla.get("corrupta"):
            return None
        regla = payload_regla["regla"]
        detalle = episodio.get("detalle") or {}
        return {
            "panel_id": regla.get("panel_id"),
            "pieza_id": regla.get("pieza_id"),
            "salida_id": regla.get("salida_id"),
            "recorte_texto": detalle.get("recorte") or "sin recorte",
            "periodo": episodio.get("periodo_etiqueta"),
            "declaracion": (
                "Ver en el panel reaplica el recorte fijo de la "
                "regla (" + str(detalle.get("recorte") or "sin recorte")
                + ") y el periodo del aviso, declarado en llano, "
                "con deshacer para volver a como estabas mirando. "
                "No se guarda como si lo hubieras puesto tú."),
        }
