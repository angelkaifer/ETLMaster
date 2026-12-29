"""Registro de actividad con «quién» lo hizo.

Cada hecho queda apuntado con su actor (este equipo, cuenta o
programación) y se lee en llano, sin secretos y con retención
declarada.
"""

import contextlib
from datetime import UTC, datetime
from typing import Any

from etlmaster.datos.esquema import es_error_espacio
from etlmaster.datos.registro import (
    ACTOR_CUENTA,
    ACTOR_ESTE_EQUIPO_OBJ,
    LIMITE_LECTURA_REGISTRO,
    MAX_LIMITE_LECTURA_REGISTRO,
    RESULTADOS_HECHO_REGISTRO,
    TIPOS_HECHO_REGISTRO,
    ActorRegistro,
    actor_registro_actual,
    corte_retencion_registro,
    declaracion_retencion_registro,
    limpiar_detalle_registro,
    limpiar_texto_pasada_registro,
    limpiar_texto_registro,
    payload_hecho_registro,
)


class _Registro:
    def _actor_registro(self) -> ActorRegistro:
        """Actor de los hechos de ahora: sesión, dueña o este equipo."""
        actor = actor_registro_actual()
        if actor is not None:
            return actor
        if self.cuenta_duena is not None:
            return self.cuenta_duena
        if self.modo_servidor:
            return ActorRegistro(tipo=ACTOR_CUENTA)
        return ACTOR_ESTE_EQUIPO_OBJ

    def _registrar_actividad(
        self, proyecto_id: str, texto: str, fecha: datetime,
    ) -> None:
        """Línea de actividad firmada por el actor de ahora."""
        self.repo.registrar_actividad(
            proyecto_id, texto, fecha, actor=self._actor_registro())

    def _actividad_segura(self, proyecto_id: str, texto: str, fecha: datetime) -> None:
        """Registra actividad sin tumbar lo ya hecho si el disco se llenó.

        La actividad es un registro, no el dato: si guardar la línea
        falla por espacio, la descarga o ejecución ya completada vale
        igual y no se finge que falló. El fallo se declara al
        listar el registro, no se traga en silencio.
        """
        try:
            self._registrar_actividad(proyecto_id, texto, fecha)
        except Exception as error:
            if not es_error_espacio(error):
                raise
            self._fallo_registro_declaracion = (
                "Una línea de actividad no se pudo guardar por "
                "falta de espacio en disco; lo ya hecho no se ha "
                "deshecho. Libera espacio para que el registro "
                "vuelva a guardar.")

    def registrar_hecho_registro(
        self, tipo: str, texto: str, *,
        proyecto_id: str | None = None,
        panel_id: str | None = None,
        resultado: str = "hecho",
        detalle: dict | None = None,
        fecha: datetime | None = None,
        objetivo_correo: str | None = None,
    ) -> dict:
        """Apunta un hecho en el registro con quién/cuándo/qué.

        Tipo cerrado y texto llano limpio de enlaces y rutas; el
        detalle solo admite claves sin valores ni credenciales.
        La poda de 12 meses corre también al registrar. Si
        guardar falla, la excepción sube: quien llama decide si
        el acto se deshace (marca, aviso) o se declara el fallo
        sin perder lo hecho. usará
        este mismo camino para copia probada.
        """
        if tipo not in TIPOS_HECHO_REGISTRO:
            raise ValueError(
                "Ese tipo de hecho no es del registro: no se ha "
                "apuntado nada.")
        if resultado not in RESULTADOS_HECHO_REGISTRO:
            raise ValueError(
                "El resultado del hecho tiene que ser hecho o "
                "fallo: no se ha apuntado nada.")
        ahora = fecha or self._ahora()
        if ahora.tzinfo is None:
            ahora = ahora.replace(tzinfo=UTC)
        hecho = self.repo.guardar_hecho_registro({
            "fecha": ahora.astimezone(UTC),
            "actor": self._actor_registro(),
            "tipo": tipo,
            "texto": (
                limpiar_texto_pasada_registro(texto)
                if tipo == "pasada_programada"
                else limpiar_texto_registro(texto)),
            "proyecto_id": proyecto_id,
            "panel_id": panel_id,
            "objetivo_correo": (
                limpiar_texto_registro(objetivo_correo, 320)
                if objetivo_correo else None),
            "resultado": resultado,
            "detalle": limpiar_detalle_registro(detalle),
        })
        with contextlib.suppress(Exception):
            self.repo.purgar_registro(
                corte_retencion_registro(self._ahora()))
        return hecho

    def _hecho_registro_seguro(self, *args: Any, **kwargs: Any) -> None:
        """Hecho sin tumbar lo ya hecho; el fallo se declara."""
        try:
            self.registrar_hecho_registro(*args, **kwargs)
        except Exception:
            self._fallo_registro_declaracion = (
                "Un hecho no se pudo guardar en el registro; lo "
                "ya hecho (la exportación o la copia) no se ha "
                "perdido por eso. Revisa el espacio en disco: el "
                "registro volverá a guardar cuando pueda.")

    def _hechos_aviso_adoptados(
        self, proyecto_id: str, ya_en_registro: set,
    ) -> list[dict]:
        """Visto/pospuesto anteriores, adoptados sin duplicar.

        El registro de avisos ya guardaba qué aviso, cuándo y
        quién provisional; lo adopta tal cual en la lectura,
        sin reescribir ni duplicar la historia. Lo que ya
        tiene hecho propio en el registro no se repite.
        """
        adoptados = []
        for evento in self.repo.listar_registro_aviso_dashboard(
                proyecto_id):
            tipo = {
                "episodio_visto": "aviso_visto",
                "resumen_visto": "aviso_visto",
                "episodio_pospuesto": "aviso_pospuesto",
            }.get(evento.get("tipo"))
            if tipo is None:
                continue
            clave = (
                tipo, evento.get("episodio_id"),
                (evento.get("detalle") or {}).get("resumen_id"),
                evento["fecha"].isoformat()
                if isinstance(evento.get("fecha"), datetime)
                else None)
            if clave in ya_en_registro:
                continue
            quien = evento.get("quien") or ""
            adoptados.append({
                "id": f"aviso-{evento['id']}",
                "fecha": evento["fecha"],
                "actor_tipo": (
                    "este_equipo" if quien == "en este equipo"
                    else "cuenta"),
                "actor_cuenta_id": None,
                "actor_correo": None,
                "actor_rol": None,
                "quien_original": (
                    "este equipo" if quien == "en este equipo"
                    else quien),
                "tipo": tipo,
                "texto": evento["texto"],
                "proyecto_id": proyecto_id,
                "panel_id": None,
                "objetivo_correo": None,
                "resultado": "hecho",
                "detalle": {
                    "episodio_id": evento.get("episodio_id"),
                    "regla_id": evento.get("regla_id"),
                    "resumen_id": (
                        evento.get("detalle") or {}).get(
                            "resumen_id"),
                    "adoptado_de_avisos": True,
                },
                "_orden": (evento["fecha"], 0, evento["id"]),
            })
        return adoptados

    def listar_registro(
        self, proyecto_id: str | None = None,
        limite: int = LIMITE_LECTURA_REGISTRO,
        desplazamiento: int = 0,
    ) -> dict:
        """Registro legible: último primero, acotado y declarado.

        Con proyecto, solo sus hechos (el de otro proyecto ajeno
        no existe en esta base y el error no confirma nada); sin
        proyecto, todo el registro de la cuenta o del equipo
        local. Poda de 12 meses al mirar, declarada con su
        cuenta; total y enseñados siempre dichos.
        """
        if proyecto_id is not None:
            self._proyecto_o_error(proyecto_id)
        if (not isinstance(limite, int) or isinstance(limite, bool)
                or not 1 <= limite <= 100_000):
            raise ValueError(
                "El registro se lee de "
                f"1 a {MAX_LIMITE_LECTURA_REGISTRO} hechos por "
                "página cada "
                "vez: pide una cantidad en ese rango.")
        if (not isinstance(desplazamiento, int)
                or isinstance(desplazamiento, bool)
                or desplazamiento < 0):
            raise ValueError(
                "El desplazamiento del registro no puede ser "
                "negativo.")
        purgados = 0
        try:
            purgados = self.repo.purgar_registro(
                corte_retencion_registro(self._ahora()))
        except Exception:
            self._fallo_registro_declaracion = (
                "La poda del registro no se pudo hacer al mirar; "
                "el registro se enseña tal cual está. Revisa el "
                "espacio en disco.")
        hechos = self.repo.listar_registro(proyecto_id)
        for hecho in hechos:
            fecha = hecho.get("fecha")
            hecho["_orden"] = (
                fecha if isinstance(fecha, datetime)
                else datetime.min.replace(tzinfo=UTC),
                1, hecho.get("id") or 0)
        ya = {
            (hecho["tipo"],
             (hecho.get("detalle") or {}).get("episodio_id"),
             (hecho.get("detalle") or {}).get("resumen_id"),
             hecho["fecha"].isoformat()
             if isinstance(hecho.get("fecha"), datetime) else None)
            for hecho in hechos
            if hecho.get("tipo") in ("aviso_visto", "aviso_pospuesto")}
        corte = corte_retencion_registro(self._ahora())
        proyectos = (
            [proyecto_id] if proyecto_id is not None else
            [proyecto.id for proyecto in self.repo.listar_proyectos()])
        for pid in proyectos:
            for adoptado in self._hechos_aviso_adoptados(pid, ya):
                # Adoptado más viejo de 12 meses: fuera del
                # registro; el histórico lo conserva con
                # su retención de 13 meses, sin mezclarlas.
                if adoptado["fecha"] >= corte:
                    hechos.append(adoptado)
        hechos.sort(key=lambda hecho: hecho["_orden"], reverse=True)
        total = len(hechos)
        pagina = hechos[desplazamiento:desplazamiento + limite]
        desde = None
        for hecho in reversed(hechos):
            if isinstance(hecho.get("fecha"), datetime):
                desde = hecho["fecha"]
                break
        return {
            "hechos": [
                payload_hecho_registro(hecho) for hecho in pagina],
            "total": total,
            "ensenados": len(pagina),
            "limite": limite,
            "desplazamiento": desplazamiento,
            "hay_mas": desplazamiento + len(pagina) < total,
            "desde": desde.isoformat() if desde else None,
            "retencion_meses": 12,
            "purgados": purgados,
            "declaracion": declaracion_retencion_registro(
                desde, purgados),
            "fallo_registro": self._fallo_registro_declaracion,
            "orden_declarado": (
                "Lo último primero, con su orden real aunque dos "
                "hechos caigan en el mismo minuto; la hora que "
                "ves es la de España peninsular. Sin valores "
                "personales, sin contraseñas y sin direcciones "
                "de red."),
        }
