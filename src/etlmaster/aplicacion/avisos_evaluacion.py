"""Evaluación de avisos sin ruido: episodios.

La regla se evalúa sobre el resultado vigente; el episodio se
abre, se resuelve o se reavisa según lo declarado, sin ruido.
"""

import uuid

from etlmaster.dashboard.arranque_series import (
    contexto_salud_receta,
    pares_variacion_receta,
    serie_cifra_receta,
    serie_entidades_receta,
)
from etlmaster.dashboard.avisos_evaluacion import (
    entidades_ausentes,
    evaluar_umbral_serie,
    evaluar_variacion_serie,
)
from etlmaster.dashboard.avisos_reglas import (
    VALOR_PERSONAL_OCULTO,
    filtros_efectivos_recorte,
    formatear_cifra,
    formato_cifra,
    nombre_cifra,
    texto_recorte,
)

from .comun import _ErrorRegistroAviso


class _AvisosEvaluacion:
    def _abrir_o_actualizar_episodio(
        self, contexto: dict, fila_regla: dict, regla: dict,
        clave: str, tipo: str, datos: dict,
    ) -> dict:
        """Abre el episodio una vez o actualiza el abierto."""
        ahora = contexto["ahora"]
        abiertos = contexto["abiertos"]
        existente = abiertos.get((fila_regla["id"], clave))
        detalle = dict(datos.get("detalle") or {})
        if existente is not None:
            anterior_detalle = existente.get("detalle") or {}
            # Visto/posponer y su referencia no se pierden al
            # actualizar la cifra mientras el problema sigue.
            for campo in ("visto_en", "pospuesto_hasta", "pospuesto_en",
                          "cifra_vista",
                          "periodos_vistos", "dias_vistos",
                          "empeorado_desde", "empeorado_ya_presentado",
                          # La verdad de entonces no se reescribe
                          # al actualizar ni al ajustar.
                          "frase_apertura", "cifra_texto_apertura",
                          "umbral_texto_apertura",
                          "recorte_apertura"):
                if anterior_detalle.get(campo) is not None \
                        and detalle.get(campo) is None:
                    detalle[campo] = anterior_detalle[campo]
            if detalle.get("empeorado_para_reavisar") \
                    and not detalle.get("empeorado_desde"):
                detalle["empeorado_desde"] = ahora.isoformat()
            if not detalle.get("empeorado_para_reavisar"):
                detalle.pop("empeorado_desde", None)
            episodio = {
                **existente,
                "nivel": datos.get("nivel") or existente["nivel"],
                "urgencia": regla["urgencia"],
                "cifra": datos.get("cifra"),
                "umbral": datos.get("umbral"),
                # El «desde cuándo» original no se reinicia.
                "periodo_clave": datos.get("periodo_clave"),
                "periodo_etiqueta": datos.get("periodo_etiqueta"),
                "ultima_comprobacion_en": ahora,
                "detalle": detalle,
            }
            self.repo.guardar_episodio_aviso_dashboard(episodio)
            abiertos[(fila_regla["id"], clave)] = episodio
            contexto["cambios"].append({
                "accion": "actualizado", "episodio_id": episodio["id"],
                "regla_id": fila_regla["id"], "tipo": tipo})
            return episodio
        resueltos = [
            e for e in contexto["episodios"]
            if e["regla_id"] == fila_regla["id"] and e["clave"] == clave
            and e["estado"] == "resuelto"]
        anterior_id = resueltos[-1]["id"] if resueltos else None
        # Nacer ya lejos es el primer aviso, no un reaviso:
        # nadie lo ha visto ni pospuesto todavía, así que ningún
        # episodio nace marcado para reavisar, sea del tipo que sea.
        detalle["empeorado_para_reavisar"] = False
        detalle.pop("motivo_reaviso", None)
        detalle.pop("empeorado_desde", None)
        # Snapshot de apertura: frase, cifra, umbral y
        # recorte de entonces, que ajustar hoy no reescribe.
        detalle.setdefault("frase_apertura", detalle.get("frase"))
        detalle.setdefault(
            "cifra_texto_apertura", detalle.get("cifra_texto"))
        detalle.setdefault(
            "umbral_texto_apertura", detalle.get("umbral_texto"))
        detalle.setdefault("recorte_apertura", detalle.get("recorte"))
        episodio = {
            "id": uuid.uuid4().hex,
            "proyecto_id": fila_regla["proyecto_id"],
            "regla_id": fila_regla["id"],
            "clave": clave, "tipo": tipo, "estado": "abierto",
            "nivel": datos.get("nivel") or (
                "rojo" if regla["urgencia"] == "urgente" else "ambar"),
            "urgencia": regla["urgencia"],
            "cifra": datos.get("cifra"), "umbral": datos.get("umbral"),
            "desde_clave": datos.get("desde_clave"),
            "desde_etiqueta": datos.get("desde_etiqueta"),
            "periodo_clave": datos.get("periodo_clave"),
            "periodo_etiqueta": datos.get("periodo_etiqueta"),
            "abierta_en": ahora, "ultima_comprobacion_en": ahora,
            "resuelta_en": None, "cifra_resolucion": None,
            "anterior_id": anterior_id, "detalle": detalle,
            "version_esquema": 1, "orden": 0,
        }
        try:
            self.repo.guardar_episodio_aviso_dashboard(episodio)
        except Exception:
            # Índice único de abierto: otra pasada ganó la carrera;
            # se actualiza el suyo en vez de duplicar.
            frescos = self.repo.listar_episodios_aviso_dashboard(
                fila_regla["proyecto_id"], fila_regla["id"])
            gemelo = next(
                (e for e in frescos if e["clave"] == clave
                 and e["estado"] == "abierto"), None)
            if gemelo is None:
                raise
            contexto["episodios"] = frescos + [
                e for e in contexto["episodios"]
                if e["regla_id"] != fila_regla["id"]]
            contexto["abiertos"][(fila_regla["id"], clave)] = gemelo
            return self._abrir_o_actualizar_episodio(
                contexto, fila_regla, regla, clave, tipo, datos)
        contexto["episodios"].append(episodio)
        abiertos[(fila_regla["id"], clave)] = episodio
        contexto["cambios"].append({
            "accion": "abierto", "episodio_id": episodio["id"],
            "regla_id": fila_regla["id"], "tipo": tipo})
        frase = detalle.get("frase_apertura") or "un aviso vigilado"
        self._registrar_evento_aviso(
            fila_regla["proyecto_id"], "episodio_abierto",
            f"Aviso abierto: «{frase}»"
            + (f" Valía {detalle['cifra_texto_apertura']}"
               + (f" en {episodio['periodo_etiqueta']}"
                  if episodio.get("periodo_etiqueta") else "")
               + "."
               if detalle.get("cifra_texto_apertura") else "")
            + (f" Desde {episodio['desde_etiqueta']}."
               if episodio.get("desde_etiqueta") else ""),
            fecha=ahora, regla_id=fila_regla["id"],
            episodio_id=episodio["id"],
            detalle={**self._detalle_snapshot_episodio(episodio),
                     "reconstruido": False})
        return episodio

    def _resolver_episodio(
        self, contexto: dict, episodio: dict,
        cifra_resolucion: float | None, motivo: str,
    ) -> dict:
        """Resuelve con fecha y cifra reales, sin resucitarlo."""
        ahora = contexto["ahora"]
        detalle = dict(episodio.get("detalle") or {})
        detalle["empeorado_para_reavisar"] = False
        detalle.pop("motivo_reaviso", None)
        detalle.pop("empeorado_desde", None)
        detalle["resolucion"] = {
            "motivo": motivo,
            "resuelta_en": ahora.isoformat(),
            "cifra_resolucion": cifra_resolucion,
        }
        detalle["declaracion"] = (
            f"Resuelto el {self._momento_madrid_texto(ahora)}: {motivo}")
        resuelto = {
            **episodio, "estado": "resuelto", "resuelta_en": ahora,
            "cifra_resolucion": cifra_resolucion,
            "ultima_comprobacion_en": ahora, "detalle": detalle,
        }
        self.repo.guardar_episodio_aviso_dashboard(resuelto)
        contexto["abiertos"].pop(
            (episodio["regla_id"], episodio["clave"]), None)
        contexto["episodios"] = [
            resuelto if e["id"] == episodio["id"] else e
            for e in contexto["episodios"]]
        contexto["cambios"].append({
            "accion": "resuelto", "episodio_id": episodio["id"],
            "regla_id": episodio["regla_id"], "tipo": episodio["tipo"]})
        frase = (detalle.get("frase_apertura")
                 or detalle.get("frase") or "un aviso vigilado")
        self._registrar_evento_aviso(
            episodio["proyecto_id"], "episodio_resuelto",
            f"Aviso resuelto: «{frase}» {motivo}",
            fecha=ahora, regla_id=episodio["regla_id"],
            episodio_id=episodio["id"],
            detalle={**self._detalle_snapshot_episodio(resuelto),
                     "reconstruido": False, "motivo": motivo})
        return resuelto

    def _episodios_de_fuente(
        self, contexto: dict, fila_regla: dict, regla: dict,
        salida: dict, frescura: dict, frase: str,
        solo_pedidas: list[str] | None = None,
    ) -> tuple[list[dict], list[str]]:
        """Episodio ámbar por fuente tarde; resuelve al volver.

        Sin cadencia declarada no se inventa «tarde»: esa fuente se
        devuelve como no comprobable y su episodio abierto, si lo
        había de cuando sí tenía cadencia, no se resuelve en
        silencio. Devuelve (episodios de fuente abiertos, motivos
        de no comprobable).
        """
        abiertos_fuente: list[dict] = []
        no_comprobables: list[str] = []
        por_nombre = {f["nombre"]: f for f in frescura["fuentes"]}
        nombres = solo_pedidas if solo_pedidas is not None else [
            f["nombre"] for f in frescura["fuentes"] if f["cadencia_dias"]]
        for nombre in nombres:
            fuente = por_nombre.get(nombre)
            clave = f"fuente:{nombre}"
            existente = contexto["abiertos"].get((fila_regla["id"], clave))
            if fuente is None:
                no_comprobables.append(
                    f"la fuente «{nombre}» ya no alimenta la salida "
                    f"«{salida['nombre']}»: no se puede saber si va tarde")
                if existente is not None:
                    abiertos_fuente.append(existente)
                continue
            if not fuente["cadencia_dias"]:
                no_comprobables.append(
                    f"la fuente «{nombre}» no tiene cadencia declarada: "
                    "sin cadencia no se inventa que va tarde y no se "
                    "puede saber si los datos van viejos por ella")
                if existente is not None:
                    abiertos_fuente.append(existente)
                continue
            if fuente["sin_cargar"]:
                cadencia_texto = (
                    "cada día" if fuente["cadencia_dias"] == 1 else
                    f"cada {fuente['cadencia_dias']} días")
                declaracion = (
                    f"La fuente «{nombre}» aún no ha cargado datos; "
                    f"cadencia esperada: {cadencia_texto}. No se avisa "
                    "de cifras sin datos: se avisa de la fuente.")
                episodio = self._abrir_o_actualizar_episodio(
                    contexto, fila_regla, regla, clave, "fuente", {
                        "nivel": "ambar", "cifra": None, "umbral": None,
                        "desde_clave": None,
                        "desde_etiqueta": "sin cargar todavía",
                        "periodo_clave": None, "periodo_etiqueta": None,
                        "detalle": {
                            "frase": frase, "declaracion": declaracion,
                            "fuente": fuente,
                            "salida": salida["nombre"],
                            "momento_evaluacion": contexto["momento"],
                        }})
                abiertos_fuente.append(episodio)
                continue
            if fuente["tarde"]:
                dias = fuente["dias_sin_actualizar"]
                cadencia_texto = (
                    "cada día" if fuente["cadencia_dias"] == 1 else
                    f"cada {fuente['cadencia_dias']} días")
                declaracion = (
                    f"La fuente «{nombre}» va tarde: sin actualizar "
                    f"desde hace {dias} "
                    f"{'día' if dias == 1 else 'días'} "
                    f"(última llegada el {fuente['llegada_texto']}; "
                    f"cadencia esperada: {cadencia_texto}). No se "
                    "avisa de cifras calculadas con datos viejos: se "
                    "avisa de la fuente.")
                # Visto/pospuesto vuelve si suma otro día sin
                # actualizar que al verlo; nacer tarde es
                # el primer aviso, no un reaviso.
                detalle_previo = (existente or {}).get("detalle") or {}
                marca_fuente = bool(
                    existente is not None
                    and (detalle_previo.get("visto_en")
                         or detalle_previo.get("pospuesto_hasta"))
                    and detalle_previo.get("dias_vistos") is not None
                    and dias > detalle_previo["dias_vistos"])
                if detalle_previo.get("empeorado_para_reavisar"):
                    marca_fuente = True
                episodio = self._abrir_o_actualizar_episodio(
                    contexto, fila_regla, regla, clave, "fuente", {
                        "nivel": "ambar", "cifra": None, "umbral": None,
                        "desde_clave": fuente["llegada_en"],
                        "desde_etiqueta": (
                            f"última llegada el {fuente['llegada_texto']}"),
                        "periodo_clave": None, "periodo_etiqueta": None,
                        "detalle": {
                            "frase": frase, "declaracion": declaracion,
                            "fuente": fuente,
                            "salida": salida["nombre"],
                            "momento_evaluacion": contexto["momento"],
                            "empeorado_para_reavisar": marca_fuente,
                            "motivo_reaviso": (
                                "La fuente suma otro día sin "
                                "actualizar desde que lo viste o "
                                "pospusiste: vuelve a avisar antes "
                                "de tiempo." if marca_fuente else None),
                        }})
                abiertos_fuente.append(episodio)
            elif existente is not None:
                self._resolver_episodio(
                    contexto, existente, None,
                    f"la fuente «{nombre}» volvió a actualizar "
                    f"(última llegada el {fuente['llegada_texto']}, "
                    "dentro de su cadencia declarada).")
        if solo_pedidas is not None:
            # Ajustar las fuentes vigiladas: la que ya no se vigila
            # se resuelve declarándolo, no queda abierta huérfana.
            for (regla_id, clave), episodio in list(
                    contexto["abiertos"].items()):
                if regla_id == fila_regla["id"] \
                        and episodio["tipo"] == "fuente" \
                        and clave.removeprefix("fuente:") not in nombres:
                    self._resolver_episodio(
                        contexto, episodio, None,
                        "esa fuente ya no está entre las vigiladas "
                        "por esta regla.")
        return abiertos_fuente, no_comprobables

    def _detalle_base_episodio(
        self, contexto: dict, regla: dict, salida: dict,
        personales: set[str], frase: str, frescura: dict,
    ) -> dict:
        return {
            "frase": frase,
            "salida": salida["nombre"],
            "recorte": texto_recorte(regla, personales) or "sin recorte",
            "granularidad": regla["ventana"]["granularidad"],
            "frescura": frescura["declaracion"],
            "momento_evaluacion": contexto["momento"],
            "visto_en": None, "pospuesto_hasta": None,
            "pospuesto_en": None, "cifra_vista": None,
        }

    def _evaluar_regla_aviso(
        self, contexto: dict, fila_regla: dict,
    ) -> dict:
        """Una regla en la pasada: veredicto y episodios, sin tumbar."""
        proyecto_id = contexto["proyecto_id"]
        ahora = contexto["ahora"]
        regla_id = fila_regla["id"]
        try:
            regla = self._regla_guardada_validada(
                fila_regla,
                "Esta regla de aviso guardada no se entiende: no se "
                "evalúa como si estuviera bien y el resto sigue vivo.")
        except ValueError as error:
            return self._guardar_comprobacion_aviso(
                proyecto_id, regla_id, ahora, "no_evaluable",
                str(error), {"momento_evaluacion": contexto["momento"]})
        if regla["estado"] == "pausada":
            return self._guardar_comprobacion_aviso(
                proyecto_id, regla_id, ahora, "pausada",
                "Regla pausada: no se comprueba y ningún episodio "
                "nuevo nace; el abierto, si lo hay, queda declarado "
                "pausado sin resolverse en silencio.",
                {"momento_evaluacion": contexto["momento"],
                 "episodios_abiertos": [
                     e["id"] for (rid, _c), e in contexto["abiertos"].items()
                     if rid == regla_id]})
        motivo_no_vigilable = self._motivo_no_vigilable(
            fila_regla, contexto["salidas_repo"])
        salida = contexto["finales"].get(regla["salida_id"])
        if motivo_no_vigilable or salida is None:
            return self._guardar_comprobacion_aviso(
                proyecto_id, regla_id, ahora, "no_evaluable",
                (motivo_no_vigilable or
                 "La salida que vigilaba ya no existe en este "
                 "proyecto: no se puede vigilar su cifra.")
                + " Ningún episodio se abre ni se resuelve por esta "
                "regla; las demás se evalúan.",
                {"momento_evaluacion": contexto["momento"]})
        cache_salida = contexto.setdefault("cache_salidas", {})
        if salida["id"] not in cache_salida:
            cache_salida[salida["id"]] = (
                self._perfil_de_salida(salida),
                self._columnas_personales_efectivas(
                    proyecto_id,
                    [str(c["nombre"])
                     for c in salida.get("columnas") or []]),
                self._frescura_detallada_aviso(salida))
        perfil, personales, frescura = cache_salida[salida["id"]]
        frase = self._frase_regla_segura(regla, personales, salida["nombre"])
        condicion = regla["condicion"]
        # Tipos de episodio que ya no corresponden a la regla tras
        # ajustarla se resuelven declarándolo, no quedan huérfanos.
        tipos_esperados = (
            {"fuente"} if condicion["tipo"] == "fuente"
            else {"cifra", "fuente"} if condicion["tipo"] in (
                "umbral", "variacion")
            else {"ausencia", "fuente"})
        for (rid, _clave), episodio in list(contexto["abiertos"].items()):
            if rid == regla_id and episodio["tipo"] not in tipos_esperados:
                self._resolver_episodio(
                    contexto, episodio, None,
                    "la regla se ajustó a otro tipo de aviso y este "
                    "episodio ya no es el que vigila.")
        if condicion["tipo"] == "fuente":
            abiertos, no_comprobables = self._episodios_de_fuente(
                contexto, fila_regla, regla, salida, frescura, frase,
                solo_pedidas=list(condicion.get("fuentes") or []))
            if abiertos and any(
                    (e.get("detalle") or {}).get("fuente", {}).get("tarde")
                    or (e.get("detalle") or {}).get("fuente", {}).get(
                        "sin_cargar")
                    for e in abiertos):
                resultado, motivo = "pasa", (
                    "La fuente vigilada va tarde según su cadencia "
                    "declarada: episodio de fuente abierto.")
            elif no_comprobables:
                resultado, motivo = "no_evaluable", (
                    "No se puede saber: " + "; ".join(no_comprobables) + ".")
            else:
                resultado, motivo = "no_pasa", (
                    "Mirado, no pasa: ninguna fuente vigilada va tarde "
                    "según su cadencia declarada.")
            return self._guardar_comprobacion_aviso(
                proyecto_id, regla_id, ahora, resultado, motivo, {
                    "frase": frase,
                    "momento_evaluacion": contexto["momento"],
                    "fuentes_tarde": frescura["fuentes_tarde"],
                    "episodios_abiertos": [e["id"] for e in abiertos],
                })
        # Cifra y ausencia: la fuente tarde avisa de la fuente y
        # bloquea el episodio de cifra en la misma pasada.
        abiertos_fuente, _nc = self._episodios_de_fuente(
            contexto, fila_regla, regla, salida, frescura, frase)
        if frescura["datos_viejos"] or not frescura["con_filas"]:
            motivo = frescura["declaracion"]
            if not frescura["con_filas"] and not frescura["datos_viejos"]:
                motivo = (
                    "La salida no tiene filas guardadas: no hay cifra "
                    "que vigilar todavía.")
            return self._guardar_comprobacion_aviso(
                proyecto_id, regla_id, ahora, "no_evaluable",
                motivo + " Ningún episodio de cifra nuevo nace con "
                "datos viejos y el abierto, si lo hay, no se resuelve "
                "con ellos.", {
                    "frase": frase,
                    "momento_evaluacion": contexto["momento"],
                    "frescura": frescura["declaracion"],
                    "fuentes_tarde": frescura["fuentes_tarde"],
                    "fuentes_sin_cadencia": frescura[
                        "fuentes_sin_cadencia"],
                    "episodios_fuente_abiertos": [
                        e["id"] for e in abiertos_fuente],
                })
        if condicion["tipo"] in ("umbral", "variacion"):
            return self._evaluar_cifra_aviso(
                contexto, fila_regla, regla, salida, perfil,
                personales, frase, frescura)
        return self._evaluar_ausencia_aviso(
            contexto, fila_regla, regla, salida, perfil,
            personales, frase, frescura)

    @staticmethod
    def _marca_reaviso(
        lejos: bool, existente: dict | None,
        cifra_actual: float | None = None,
        umbral: float | None = None,
        es_ausencia: bool = False,
    ) -> tuple[bool, bool]:
        """Marca de reaviso solo al empeorar ya abierto.

        Devuelve (empeorado_para_reavisar, empeorado_ya_presentado).
        Nacer ya lejos es el primer aviso y no marca; seguir lejos
        tras nacer lejos tampoco, porque nadie lo ha visto ni
        pospuesto entre medias. Mejorar fuera de la zona lejos
        limpia lo presentado y volver a entrar sí marca, igual que
        empeorar tras abrir cerca. Tras visto/posponer la
        referencia es lo visto: vuelve si entra en la zona lejos
        (10% o más de alejamiento) o si el alejamiento crece otro
        10% del umbral desde la cifra vista; en ausencia, si suma
        un periodo cerrado más sin actividad que al verlo.
        """
        if existente is None:
            return False, bool(lejos)
        anterior = existente.get("detalle") or {}
        if not lejos:
            return False, False
        if anterior.get("empeorado_para_reavisar"):
            return True, bool(anterior.get("empeorado_ya_presentado"))
        visto = bool(anterior.get("visto_en")
                     or anterior.get("pospuesto_hasta"))
        if visto and cifra_actual is not None:
            if es_ausencia:
                referencia = anterior.get("periodos_vistos")
                if referencia is not None:
                    return cifra_actual > referencia, True
            elif umbral and anterior.get("cifra_vista") is not None:
                dist_vista = abs(
                    float(anterior["cifra_vista"]) - umbral) / abs(umbral)
                dist_actual = abs(cifra_actual - umbral) / abs(umbral)
                if dist_vista < 0.10 or dist_actual >= dist_vista + 0.10:
                    return True, True
                return False, True
        if anterior.get("empeorado_ya_presentado"):
            return False, True
        return True, False

    def _evaluar_cifra_aviso(
        self, contexto: dict, fila_regla: dict, regla: dict,
        salida: dict, perfil: dict, personales: set[str],
        frase: str, frescura: dict,
    ) -> dict:
        proyecto_id, ahora = contexto["proyecto_id"], contexto["ahora"]
        condicion = regla["condicion"]
        formato = formato_cifra(regla)
        filtros = filtros_efectivos_recorte(regla)
        if condicion["tipo"] == "umbral":
            serie = serie_cifra_receta(
                salida, perfil, regla["receta"], filtros,
                regla["ventana"]["granularidad"], ahora)
            veredicto = evaluar_umbral_serie(
                regla, serie["ventanas"], serie["cifra_total"])
            if serie.get("motivo_sin_serie") \
                    and veredicto["resultado"] == "no_evaluable":
                veredicto["motivo"] = serie["motivo_sin_serie"]
            acotada = bool(serie.get("acotada"))
        else:
            pares = pares_variacion_receta(
                salida, perfil, regla["receta"], filtros,
                regla["ventana"]["granularidad"], ahora)
            veredicto = evaluar_variacion_serie(regla, pares["pares"])
            acotada = bool(pares.get("acotada"))
        detalle_comp = {
            "frase": frase,
            "momento_evaluacion": contexto["momento"],
            "frescura": frescura["declaracion"],
            "fuentes_sin_cadencia": frescura["fuentes_sin_cadencia"],
            "cifra": veredicto.get("cifra"),
            "periodo": veredicto.get("periodo"),
            "desde_cuando": veredicto.get("desde"),
            "racha": veredicto.get("racha"),
            "cobertura": veredicto.get("cobertura"),
            "serie_acotada": acotada,
        }
        existente = contexto["abiertos"].get((fila_regla["id"], "cifra"))
        texto_sin_cadencia = self._texto_sin_cadencia(
            frescura["fuentes_sin_cadencia"])
        if veredicto["resultado"] == "no_evaluable":
            return self._guardar_comprobacion_aviso(
                proyecto_id, fila_regla["id"], ahora, "no_evaluable",
                "No se puede decir con los datos de hoy: "
                + str(veredicto.get("motivo") or "sin cifra comparable")
                + ". Ningún episodio se abre ni se resuelve por esta "
                "comprobación." + texto_sin_cadencia, detalle_comp)
        cifra = veredicto.get("cifra")
        cifra_texto = (
            formatear_cifra(cifra, formato) if cifra is not None else None)
        if condicion["tipo"] == "umbral":
            umbral_texto = formatear_cifra(condicion["umbral"], formato)
        else:
            umbral_texto = formatear_cifra(
                condicion["umbral"],
                "porcentaje" if condicion["unidad"] == "porcentaje"
                else formato)
        if veredicto["resultado"] == "pasa" or (
                existente is not None and not veredicto["resuelve"]
                and not contexto.get("sin_histeresis")):
            salud = contexto_salud_receta(
                salida, perfil, regla["receta"], filtros)
            en_histeresis = veredicto["resultado"] != "pasa"
            # El «desde cuándo» visible es el del episodio abierto
            # En histéresis el veredicto no pasa y su
            # «desde» es nulo, y caer al periodo de la cifra nueva
            # reiniciaría el texto aunque el campo se conserve.
            desde_visible = (
                existente.get("desde_etiqueta")
                if existente is not None
                and existente.get("desde_etiqueta")
                else veredicto.get("desde") or veredicto["periodo"])
            desde_clave_visible = (
                existente.get("desde_clave")
                if existente is not None
                and existente.get("desde_etiqueta")
                else veredicto.get("desde_clave"))
            detalle_comp["desde_cuando"] = desde_visible
            marca_reaviso, ya_presentado = self._marca_reaviso(
                bool(veredicto.get("empeorado")), existente,
                cifra_actual=cifra, umbral=condicion["umbral"])
            if condicion["tipo"] == "variacion":
                variacion = veredicto.get("variacion")
                var_texto = (
                    formatear_cifra(abs(variacion), "porcentaje")
                    if condicion["unidad"] == "porcentaje"
                    else formatear_cifra(abs(variacion), formato))
                direccion = "menos" if variacion < 0 else "más"
                declaracion = (
                    f"{nombre_cifra(regla).capitalize()} vale "
                    f"{cifra_texto} en {veredicto['periodo']}, "
                    f"{var_texto} {direccion} que "
                    f"{veredicto.get('periodo_anterior')}"
                    + (" (tramo equivalente, cobertura "
                       f"{formatear_cifra(veredicto['cobertura'] * 100, 'porcentaje')})"
                       if veredicto.get("equivalente") else "")
                    + f", desde {desde_visible}. "
                    + veredicto["histeresis_texto"])
            else:
                declaracion = (
                    f"{nombre_cifra(regla).capitalize()} vale "
                    f"{cifra_texto} en {veredicto['periodo']} "
                    f"(avisa al pasar de {umbral_texto}), desde "
                    f"{desde_visible}"
                    + (f", racha de {veredicto['racha']}"
                       if veredicto.get("racha", 0) > 1 else "")
                    + ". " + veredicto["histeresis_texto"])
            if en_histeresis:
                declaracion += (
                    " Ya no cumple lo pedido, pero sigue abierto por "
                    "la histéresis declarada: oscilar por céntimos no "
                    "abre y cierra avisos en cadena.")
            if veredicto.get("ventana_en_curso"):
                declaracion += (
                    f" El periodo {veredicto['periodo']} aún va en "
                    "curso y la cifra puede cambiar al cerrarse.")
            if salud:
                declaracion += " " + salud
            if veredicto.get("empeorado") and ya_presentado \
                    and not marca_reaviso:
                declaracion += (
                    " Ya nace lejos de la cifra pedida (un 10 % o "
                    "más): es "
                    "el primer aviso, no un reaviso.")
            declaracion += texto_sin_cadencia
            detalle = {
                **self._detalle_base_episodio(
                    contexto, regla, salida, personales, frase, frescura),
                "declaracion": declaracion,
                "cifra_texto": cifra_texto, "umbral_texto": umbral_texto,
                "histeresis_texto": veredicto["histeresis_texto"],
                "salud_texto": salud,
                "racha": veredicto.get("racha"),
                "persistencia": veredicto.get("persistencia"),
                "cobertura": veredicto.get("cobertura"),
                "equivalente": veredicto.get("equivalente"),
                "cifra_anterior": veredicto.get("cifra_anterior"),
                "periodo_anterior": veredicto.get("periodo_anterior"),
                "variacion": veredicto.get("variacion"),
                "serie_acotada": acotada,
                "empeorado_para_reavisar": marca_reaviso,
                "empeorado_ya_presentado": ya_presentado,
                "motivo_reaviso": (
                    "La cifra se ha alejado un 10 % o más de la cifra "
                    "pedida: "
                    "si lo viste o pospusiste, vuelve a avisar antes "
                    "de tiempo." if marca_reaviso else None),
            }
            episodio = self._abrir_o_actualizar_episodio(
                contexto, fila_regla, regla, "cifra", "cifra", {
                    "cifra": cifra, "umbral": condicion["umbral"],
                    "desde_clave": desde_clave_visible,
                    "desde_etiqueta": desde_visible,
                    "periodo_clave": veredicto.get("periodo_clave"),
                    "periodo_etiqueta": veredicto.get("periodo"),
                    "detalle": detalle})
            detalle_comp["episodios_abiertos"] = [episodio["id"]]
            return self._guardar_comprobacion_aviso(
                proyecto_id, fila_regla["id"], ahora, "pasa",
                "Está pasando: " + declaracion, detalle_comp)
        if existente is not None and (
                veredicto["resuelve"]
                or contexto.get("sin_histeresis")):
            self._resolver_episodio(
                contexto, existente, cifra,
                f"{nombre_cifra(regla)} vale {cifra_texto} en "
                f"{veredicto['periodo']} y ya salió de la zona por "
                f"el margen declarado. {veredicto['histeresis_texto']}"
                + texto_sin_cadencia)
            return self._guardar_comprobacion_aviso(
                proyecto_id, fila_regla["id"], ahora, "no_pasa",
                "Mirado, ya no pasa: el episodio se ha resuelto con "
                f"la cifra {cifra_texto} de {veredicto['periodo']}."
                + texto_sin_cadencia,
                detalle_comp)
        return self._guardar_comprobacion_aviso(
            proyecto_id, fila_regla["id"], ahora, "no_pasa",
            f"Mirado, no pasa: {nombre_cifra(regla)} vale "
            f"{cifra_texto} en {veredicto['periodo']}"
            + (f" y la racha va {veredicto['racha']} de "
               f"{veredicto.get('persistencia')}"
               if condicion.get("persistencia", 1) > 1 else "")
            + "." + texto_sin_cadencia, detalle_comp)

    def _evaluar_ausencia_aviso(
        self, contexto: dict, fila_regla: dict, regla: dict,
        salida: dict, perfil: dict, personales: set[str],
        frase: str, frescura: dict,
    ) -> dict:
        proyecto_id, ahora = contexto["proyecto_id"], contexto["ahora"]
        condicion = regla["condicion"]
        formato = formato_cifra(regla)
        columna = condicion["columna_entidad"]
        personal = columna in personales
        serie_e = serie_entidades_receta(
            salida, perfil, regla["receta"],
            filtros_efectivos_recorte(regla),
            regla["ventana"]["granularidad"], ahora, columna)
        etiquetas = serie_e["etiquetas"]
        claves = serie_e["claves"]
        serie = serie_e["serie"]
        activas_en_curso = set(serie_e.get("activas_en_curso") or [])
        periodos = int(condicion["periodos_ausencia"])
        concreta = condicion.get("entidad_valor")
        detalle_comp = {
            "frase": frase,
            "momento_evaluacion": contexto["momento"],
            "frescura": frescura["declaracion"],
            "fuentes_sin_cadencia": frescura["fuentes_sin_cadencia"],
            "periodo": etiquetas[-1] if etiquetas else None,
            "serie_acotada": bool(serie_e.get("acotada")),
        }
        texto_sin_cadencia = self._texto_sin_cadencia(
            frescura["fuentes_sin_cadencia"])
        if concreta is not None:
            clave_concreta = str(concreta)
            if clave_concreta not in serie \
                    and clave_concreta not in activas_en_curso:
                return self._guardar_comprobacion_aviso(
                    proyecto_id, fila_regla["id"], ahora, "no_evaluable",
                    "No se puede decir: esa entidad no consta con "
                    "actividad en los periodos mirados; no es un «no "
                    "pasa» y ningún episodio se abre ni se resuelve."
                    + texto_sin_cadencia,
                    detalle_comp)
            serie_mirada = (
                {clave_concreta: serie[clave_concreta]}
                if clave_concreta in serie else {})
        else:
            serie_mirada = serie
        if serie_e.get("motivo_sin_serie") and not serie_mirada:
            return self._guardar_comprobacion_aviso(
                proyecto_id, fila_regla["id"], ahora, "no_evaluable",
                "No se puede decir: "
                + str(serie_e["motivo_sin_serie"]) + "."
                + texto_sin_cadencia,
                detalle_comp)
        ausentes = entidades_ausentes(
            serie_mirada, periodos, condicion.get("umbral_importancia"),
            activas_en_curso)
        deseadas: dict[str, dict] = {}
        for ausente in ausentes:
            entidad = str(ausente["entidad"])
            valores = serie_mirada[entidad]
            racha = 0
            for valor in reversed(valores):
                if valor is None:
                    racha += 1
                else:
                    break
            posicion_ultima = len(valores) - racha - 1
            clave_ep = self._clave_entidad_aviso(entidad, personal)
            nombre_visible = (
                f"un cliente {VALOR_PERSONAL_OCULTO}" if personal
                else entidad)
            importancia = condicion.get("umbral_importancia")
            existente_ep = contexto["abiertos"].get(
                (fila_regla["id"], clave_ep))
            marca_reaviso, ya_presentado = self._marca_reaviso(
                racha > periodos, existente_ep,
                cifra_actual=racha, es_ausencia=True)
            declaracion = (
                f"{nombre_visible.capitalize()} lleva {racha} "
                f"{'periodo cerrado' if racha == 1 else 'periodos cerrados'} "
                f"sin actividad (última actividad en "
                f"{etiquetas[posicion_ultima]} con "
                f"{formatear_cifra(ausente['ultima_actividad_valor'], formato)}"
                + (f", importante desde "
                   f"{formatear_cifra(importancia, formato)}"
                   if importancia is not None else "")
                + "). El periodo en curso no completa una ausencia; "
                "si vuelve la actividad, el aviso se resuelve.")
            if racha > periodos and ya_presentado \
                    and not marca_reaviso:
                declaracion += (
                    " Ya nace con más periodos sin actividad de "
                    "los pedidos: es el primer aviso, no un reaviso.")
            declaracion += texto_sin_cadencia
            detalle = {
                **self._detalle_base_episodio(
                    contexto, regla, salida, personales, frase, frescura),
                "declaracion": declaracion,
                "cifra_texto": formatear_cifra(
                    ausente["ultima_actividad_valor"], formato),
                "umbral_texto": (
                    formatear_cifra(importancia, formato)
                    if importancia is not None else None),
                "ausencia": {
                    "columna_entidad": columna,
                    "entidad": nombre_visible,
                    "personal": personal,
                    "ultima_actividad_etiqueta": etiquetas[posicion_ultima],
                    "ultima_actividad_clave": claves[posicion_ultima],
                    "ultima_actividad_valor": ausente[
                        "ultima_actividad_valor"],
                    "umbral_importancia": importancia,
                    "periodos_sin_actividad": racha,
                    "periodos_pedidos": periodos,
                },
                "empeorado_para_reavisar": marca_reaviso,
                "empeorado_ya_presentado": ya_presentado,
                "motivo_reaviso": (
                    "Sigue ausente más periodos de los pedidos al "
                    "abrir el aviso." if marca_reaviso else None),
            }
            deseadas[clave_ep] = {
                "cifra": ausente["ultima_actividad_valor"],
                "umbral": importancia,
                "desde_clave": claves[len(valores) - racha],
                "desde_etiqueta": etiquetas[len(valores) - racha],
                "periodo_clave": claves[-1] if claves else None,
                "periodo_etiqueta": etiquetas[-1] if etiquetas else None,
                "detalle": detalle,
            }
        abiertos_ids = []
        for clave_ep, datos in deseadas.items():
            episodio = self._abrir_o_actualizar_episodio(
                contexto, fila_regla, regla, clave_ep, "ausencia", datos)
            abiertos_ids.append(episodio["id"])
        # Resolver las que volvieron o ya no cumplen, declarándolo;
        # la que ya no consta en los datos no se resuelve en silencio.
        for (rid, clave_ep), episodio in list(contexto["abiertos"].items()):
            if rid != fila_regla["id"] or episodio["tipo"] != "ausencia" \
                    or clave_ep in deseadas:
                continue
            detalle_ep = episodio.get("detalle") or {}
            ausencia_ep = detalle_ep.get("ausencia") or {}
            entidad_visible = ausencia_ep.get("entidad")
            # Recuperar la entidad real solo si no es personal: con
            # personal la clave es huella y se busca por huella.
            entidad_real = None
            for candidata in list(serie) + sorted(activas_en_curso):
                if self._clave_entidad_aviso(candidata, personal) == clave_ep:
                    entidad_real = candidata
                    break
            if entidad_real is None:
                if serie_e.get("acotada"):
                    continue
                continue
            if entidad_real in activas_en_curso or (
                    serie.get(entidad_real)
                    and serie[entidad_real][-1] is not None):
                self._resolver_episodio(
                    contexto, episodio, None,
                    f"{entidad_visible or 'la entidad vigilada'} volvió "
                    "a tener actividad"
                    + (" en el periodo en curso."
                       if entidad_real in activas_en_curso
                       else f" en {etiquetas[-1]}.")
                    + texto_sin_cadencia)
            else:
                self._resolver_episodio(
                    contexto, episodio, None,
                    "con los datos de hoy ya no cumple la ausencia "
                    "pedida (importancia en su última actividad o "
                    "periodos seguidos), tras ajustar la regla o "
                    "corregir los datos." + texto_sin_cadencia)
        detalle_comp["entidades_ausentes"] = len(deseadas)
        detalle_comp["episodios_abiertos"] = abiertos_ids
        if deseadas:
            return self._guardar_comprobacion_aviso(
                proyecto_id, fila_regla["id"], ahora, "pasa",
                f"Está pasando: {len(deseadas)} "
                f"{'entidad lleva' if len(deseadas) == 1 else 'entidades llevan'} "
                "los periodos cerrados pedidos sin actividad, con la "
                "importancia juzgada en su última actividad."
                + texto_sin_cadencia,
                detalle_comp)
        return self._guardar_comprobacion_aviso(
            proyecto_id, fila_regla["id"], ahora, "no_pasa",
            "Mirado, no pasa: ninguna entidad importante completa "
            "los periodos cerrados sin actividad; el periodo en "
            "curso no completa una ausencia." + texto_sin_cadencia,
            detalle_comp)

    def evaluar_avisos_dashboard(
        self, proyecto_id: str, momento: str = "al abrir el Dashboard",
        regla_id: str | None = None, sin_histeresis: bool = False,
        _finales: list[dict] | None = None,
    ) -> dict:
        """Pasada perezosa de evaluación de avisos.

        Se llama al abrir el Dashboard, tras ejecutar completo, tras
        «Actualizar ahora», en la pasada programada buena y
        al crear, ajustar o reactivar una regla;
        al abrir el centro llamará a esta misma pasada. No
        ejecuta ni recarga nada: lee el resultado guardado. Una
        regla rota se declara no evaluable y las demás se evalúan.
        Idempotente y serializada por proyecto: reevaluar lo mismo
        no duplica episodios ni reinicia su apertura.
        """
        self._proyecto_o_error(proyecto_id)
        with self._cerrojo_avisos(proyecto_id):
            ahora = self._ahora()
            # Retención al evaluar: purga solo lo
            # caducado y completa el registro fechado de lo que
            # quedó sin evento, sin duplicar por reevaluar.
            purga = self._purgar_historico_avisos(proyecto_id, ahora)
            self._completar_registro_avisos(proyecto_id)
            filas = self.repo.listar_reglas_aviso_dashboard(proyecto_id)
            if regla_id:
                filas = [f for f in filas if f["id"] == regla_id]
            if not filas:
                return {
                    "proyecto_id": proyecto_id,
                    "momento_evaluacion": momento,
                    "comprobada_en": ahora.isoformat(),
                    "comprobada_texto": self._momento_madrid_texto(ahora),
                    "declaracion": (
                        "Sin reglas de aviso que comprobar en este "
                        "proyecto."),
                    "comprobaciones": [], "episodios_abiertos": [],
                    "cambios": [], "purga_historico": purga,
                }
            episodios = self.repo.listar_episodios_aviso_dashboard(
                proyecto_id)
            contexto = {
                "proyecto_id": proyecto_id, "ahora": ahora,
                "momento": momento,
                # Ajustar la regla a mano resuelve si ya no cumple,
                # sin esperar a la histéresis: esta es para la
                # oscilación de los datos, no para la decisión de
                # la persona (siembra S8).
                "sin_histeresis": sin_histeresis,
                "finales": {
                    s["id"]: s for s in (
                        _finales if _finales is not None else
                        self._salidas_finales_para_arranque(proyecto_id))},
                "salidas_repo": {
                    s.id: s for s in self.repo.listar_salidas(proyecto_id)},
                "episodios": episodios,
                "abiertos": {
                    (e["regla_id"], e["clave"]): e for e in episodios
                    if e["estado"] == "abierto"},
                "cambios": [],
            }
            comprobaciones = []
            for fila_regla in filas:
                try:
                    comprobaciones.append(
                        self._evaluar_regla_aviso(contexto, fila_regla))
                except _ErrorRegistroAviso:
                    # Sin registro no se finge: sube en
                    # llano, no se disfraza de no evaluable.
                    raise
                except Exception:
                    # Una pasada que falla en una regla deja el panel
                    # vivo y el motivo declarado, sin tragarlo en
                    # silencio ni tumbar las demás.
                    comprobaciones.append(
                        self._guardar_comprobacion_aviso(
                            proyecto_id, fila_regla["id"], ahora,
                            "no_evaluable",
                            "No se ha podido comprobar esta regla en "
                            "esta pasada; el resto de reglas y el "
                            "panel siguen vivos y ningún episodio se "
                            "ha abierto ni resuelto por ella.",
                            {"momento_evaluacion": momento}))
            pausadas = {
                f["id"] for f in
                self.repo.listar_reglas_aviso_dashboard(proyecto_id)
                if f.get("estado") == "pausada"}
            abiertos = [
                self._payload_episodio_aviso(e, e["regla_id"] in pausadas)
                for e in contexto["abiertos"].values()
                if not regla_id or e["regla_id"] == regla_id]
            return {
                "proyecto_id": proyecto_id,
                "momento_evaluacion": momento,
                "comprobada_en": ahora.isoformat(),
                "comprobada_texto": self._momento_madrid_texto(ahora),
                "declaracion": (
                    "Se comprueba cuando llegan datos nuevos o al "
                    "entrar; con ETLMaster cerrado no avisa, y al "
                    "volver se enseña con su fecha real de "
                    "comprobación, sin fechar atrás."),
                "comprobaciones": comprobaciones,
                "episodios_abiertos": abiertos,
                "cambios": contexto["cambios"],
                "purga_historico": purga,
            }
