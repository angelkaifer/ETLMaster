"""Actualización de fuentes conectadas y su cadencia.

Reconsultar el origen cuando toca, registrar la carga nueva y
declarar en llano si no se pudo traer.
"""

import contextlib
import hashlib
import json
import re
import threading
from datetime import UTC, datetime
from typing import Any
from zoneinfo import ZoneInfo

from etlmaster.datos.esquema import MENSAJE_SIN_ESPACIO, es_error_espacio
from etlmaster.dominio.dominio import Carga, Fuente, Salida
from etlmaster.dominio.tipos import aviso_tipos, detectar_tipos
from etlmaster.entrada import bases_datos, fuentes_web

from .comun import _miles, _nuevo_id, _plural
from .resumenes import (
    CADENCIA_DIAS_MAX,
    CADENCIA_DIAS_MIN,
    _alcance_completa,
    _cadencia_dias_valida,
    _cadencia_propuesta,
)
from .secretos import _de_donde_fuente, _limpiar_direccion


class _Actualizacion:
    def _fuentes_alimentadoras_de_salida(
        self, proyecto_id: str, salida: Salida
    ) -> list[Fuente]:
        """Fuentes que alimentan una salida."""
        nodos, conexiones = self.repo.cargar_flujo(proyecto_id)
        fuentes_por_id = {f.id: f for f in self.repo.listar_fuentes(proyecto_id)}
        entrantes: dict[str, list[str]] = {}
        for conexion in conexiones:
            entrantes.setdefault(conexion.destino_id, []).append(conexion.origen_id)
        hijos: dict[str, list[str]] = {}
        for nodo in nodos:
            if nodo.padre_id:
                hijos.setdefault(nodo.padre_id, []).append(nodo.id)
        nodo_por_id = {nodo.id: nodo for nodo in nodos}
        vistos: set[str] = set()
        fuentes_vistas: set[str] = set()
        encontradas: list[Fuente] = []
        pila = [salida.nodo_id]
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
                    encontradas.append(fuente)
            pila.extend(entrantes.get(actual) or [])
            pila.extend(hijos.get(actual) or [])
            if nodo is not None and nodo.padre_id:
                pila.append(nodo.padre_id)
        return encontradas

    def guardar_cadencia_fuente(
        self,
        proyecto_id: str,
        salida_id: str,
        nombre_fuente: str,
        cadencia_dias: int | None,
    ) -> dict:
        """Declara o quita la cadencia esperada de una alimentadora.

        «espero datos nuevos cada N días», editable en
        el detalle. Se resuelve por salida y nombre visible para
        no hacer viajar el id técnico de la fuente.
        Guardar no recarga ni ejecuta nada.

        Args:
            proyecto_id: id del proyecto.
            salida_id: salida que la fuente alimenta.
            nombre_fuente: nombre visible de la fuente.
            cadencia_dias: días entre datos nuevos esperados
                (1-365), o ``None`` para quitar la cadencia.

        Returns:
            Dict {nombre, cadencia_dias} ya guardado.

        Raises:
            ValueError: en llano si la salida/fuente no existe en ese
                proyecto, el nombre es ambiguo, la fuente es una
                foto fija o la cadencia sale de rango; nada guardado.
        """
        self._proyecto_o_error(proyecto_id)
        if cadencia_dias is not None and (
            _cadencia_dias_valida(cadencia_dias) is None
        ):
            raise ValueError(
                "La cadencia tiene que ser un número entero de días "
                f"entre {CADENCIA_DIAS_MIN} y {CADENCIA_DIAS_MAX} "
                "(cada día, cada semana, cada mes o cada N días). "
                "No se ha guardado nada."
            )
        salida = self._salida_o_error(proyecto_id, salida_id)
        nombre = " ".join(str(nombre_fuente or "").split())
        candidatas = [
            f for f in self._fuentes_alimentadoras_de_salida(proyecto_id, salida)
            if f.nombre == nombre
        ]
        if not candidatas:
            raise ValueError(
                f"«{nombre}» no alimenta esa salida en este proyecto, "
                "así que no se le puede declarar cadencia desde aquí. "
                "No se ha guardado nada."
            )
        if len(candidatas) > 1:
            raise ValueError(
                f"Hay {len(candidatas)} fuentes llamadas «{nombre}» "
                "alimentando esa salida y no se puede saber a cuál te "
                "refieres: renombra una en Llegada y vuelve a "
                "intentarlo. No se ha guardado nada."
            )
        fuente = candidatas[0]
        if fuente.origen == "foto":
            raise ValueError(
                f"«{nombre}» es una foto fija: no se actualiza, así "
                "que no tiene cadencia que esperar. No se ha "
                "guardado nada."
            )
        detalle = dict(fuente.detalle)
        if cadencia_dias is None:
            detalle.pop("cadencia_dias", None)
        else:
            detalle["cadencia_dias"] = cadencia_dias
        fuente.detalle = detalle
        self.repo.guardar_fuente(fuente)
        propuesta = (
            _cadencia_propuesta(self.repo.listar_cargas(fuente.id))
            if cadencia_dias is None else None
        )
        return {
            "nombre": fuente.nombre,
            "cadencia_dias": cadencia_dias,
            "cadencia_propuesta_dias": propuesta[0] if propuesta else None,
            "cadencia_propuesta_cargas": propuesta[1] if propuesta else None,
        }

    def _clase_reconsulta(self, fuente: Fuente) -> str:
        """Qué puede hacer «Actualizar ahora» con una fuente.

        Returns:
            ``directa`` (URL/API/Sheets/BD de archivo en local, desde
            lo guardado), ``ruta_vigilada``, ``contrasena`` (BD que pide contraseña: con
            llave guardada se usa esa; sin ella se pide en el
            momento y la tecleada no se guarda), ``archivo`` o
            ``foto`` (se
            declaran, no se traen), ``no_en_servidor`` (BD de archivo
            en modo servidor: no se intenta) o ``sin_conexion`` (le
            falta lo guardado para reconsultar: fallo declarado).
        """
        detalle = fuente.detalle or {}
        if fuente.origen == "foto":
            return "foto"
        if fuente.origen == "archivo":
            return "ruta_vigilada" if self._ruta_vigilada(fuente) else "archivo"
        if fuente.origen in ("url", "api"):
            return "directa" if str(detalle.get("direccion") or "").strip() \
                else "sin_conexion"
        if fuente.origen == "sheets":
            return "directa" if str(detalle.get("hoja_id") or "").strip() \
                and str(detalle.get("pestana") or "").strip() \
                else "sin_conexion"
        if fuente.origen == "base_datos":
            try:
                tipo = bases_datos.tipo_bd(str(detalle.get("tipo") or ""))
            except ValueError:
                return "sin_conexion"
            if not str(detalle.get("tabla") or "").strip():
                return "sin_conexion"
            if tipo.get("archivo"):
                if self.modo_servidor:
                    return "no_en_servidor"
                if not str(detalle.get("base_datos") or "").strip():
                    return "sin_conexion"
                # Access puede llevar contraseña de archivo: se
                # pide en el momento (vacía vale si no lleva);
                # SQLite no pide ninguna y va directa.
                return ("contrasena"
                        if str(detalle.get("tipo") or "") == "access"
                        else "directa")
            return "contrasena"
        return "sin_conexion"

    @staticmethod
    def _momento_madrid_texto(fecha: datetime) -> str:
        """Instante absoluto declarado: Europe/Madrid."""
        if fecha.tzinfo is None:
            fecha = fecha.replace(tzinfo=UTC)
        return fecha.astimezone(ZoneInfo("Europe/Madrid")).strftime(
            "%d/%m/%Y a las %H:%M (hora de Madrid)")

    @staticmethod
    def _momento_madrid_desde_iso(valor: Any) -> str | None:
        """ISO guardado a texto declarado en Madrid, o ``None``.

        Los avisos de la foto nunca llevan el ISO UTC crudo
o va la fecha en
        Europe/Madrid declarada, o no va fecha.
        """
        if not isinstance(valor, str) or not valor.strip():
            return None
        try:
            fecha = datetime.fromisoformat(valor.strip())
        except ValueError:
            return None
        return _Actualizacion._momento_madrid_texto(fecha)

    def _error_llano_actualizacion(
        self, fuente: Fuente, error: Exception, contrasena: Any = None,
        *, llave_guardada: bool = False,
    ) -> str:
        """Motivo de fallo en llano, sin secretos ni ids técnicos.

        Los lectores ya lanzan ``ValueError`` en llano; aquí se quita
        cualquier resto: la contraseña pedida en el momento, la clave
        de API si apareciera, credenciales incrustadas en una
        dirección y la dirección guardada tal cual.
        """
        if es_error_espacio(error):
            return MENSAJE_SIN_ESPACIO
        if not isinstance(error, ValueError):
            if isinstance(error, (ConnectionError, TimeoutError)):
                return (
                    "No se ha podido traer: ha fallado la conexión "
                    "con su origen. Comprueba que sigue disponible "
                    "y vuelve a intentarlo; no se ha cambiado nada "
                    "de esta fuente."
                )
            # Sin causa comprobada no se afirma que fue conexión.
            return (
                "No se ha podido traer: algo ha fallado al traerla "
                "y no consta la causa. Vuelve a intentarlo; no se "
                "ha cambiado nada de esta fuente."
            )
        texto = bases_datos.quitar_contrasena(str(error), contrasena)
        detalle = fuente.detalle or {}
        direccion = str(detalle.get("direccion") or "")
        if direccion and direccion in texto:
            texto = texto.replace(direccion, _limpiar_direccion(direccion))
        texto = re.sub(
            r"(https?://)[^/\s@]+@", r"\1***@", texto, flags=re.IGNORECASE)
        from etlmaster.servidor.config import obtener_config

        clave = obtener_config().fuente_api_clave
        if clave:
            texto = texto.replace(clave, "***")
        if llave_guardada and (
            "no acepta ese usuario o esa contraseña" in texto
            or "no acepta la clave" in texto
        ):
            # Credencial rechazada no es corte de conexión:
            # no se reintenta y la salida es revisar la
            # llave guardada, que puede haber cambiado en destino.
            texto += (
                " La llave guardada de esta fuente puede haber "
                "cambiado o ya no valer: revísala y vuelve a "
                "guardarla en Ajustes, «Llaves de fuentes». No se "
                "ha reintentado, porque una llave rechazada no es "
                "un corte de conexión."
            )
        if fuente.origen == "sheets" and (
            "Google" in texto or "sesión" in texto
        ) and "Llegada" not in texto:
            texto += (
                " Vuelve a conectar tu cuenta de Google en "
                "«2 · Llegada de datos» y reinténtalo; nunca te "
                "pediremos tu contraseña de Google."
            )
        return texto.strip() or (
            "No se ha podido traer y no se ha cambiado nada de esta "
            "fuente. Vuelve a intentarlo."
        )

    def _leer_origen_conectado(
        self, fuente: Fuente, contrasena: str | None
    ) -> tuple[list, list, dict]:
        """Relee una fuente conectada desde lo guardado, sin reteclear.

        Reutiliza los lectores y defensas de la carga inicial: clave
        API solo del entorno a destinos autorizados, destinos
        internos bloqueados en servidor, IP pública fijada en BD de
        servidor y BD de archivo prohibida en servidor.

        Returns:
            Terna (columnas, filas, detalle_a_actualizar): el detalle
            solo trae lo que puede cambiar al reconsultar (formato de
            la URL); identidad, dirección, tabla, hoja y cadencia
            declarada se conservan tal cual.

        Raises:
            ValueError: en llano, del lector de cada origen.
        """
        detalle = fuente.detalle or {}
        if fuente.origen == "archivo" and self._ruta_vigilada(fuente):
            # El archivo renovado de su ruta vigilada, en bruto.
            return self._leer_ruta_vigilada(fuente)
        if fuente.origen == "url":
            direccion = fuentes_web.validar_direccion(
                str(detalle.get("direccion") or ""))
            columnas, filas, formato = fuentes_web.leer_archivo_url(
                direccion, bloquear_internas=self.modo_servidor)
            return columnas, filas, {"formato": formato}
        if fuente.origen == "api":
            direccion = fuentes_web.validar_direccion(
                str(detalle.get("direccion") or ""))
            if contrasena:
                # Token propio guardado de esta fuente; no
                # es la clave global de configuración, así que no
                # le manda la lista de destinos de administración.
                clave = contrasena
            elif self._llave_marcada_guardada(fuente):
                clave = self._leer_llave_guardada(fuente)
            else:
                clave = self._clave_api(
                    bool(detalle.get("pide_clave")), direccion)
            if clave and not fuentes_web.token_api_enviable(clave):
                # Llave guardada antes de esta comprobación (o
                # tecleada): se nombra la fuente y la salida, sin
                # filtrar el valor ni caer en error genérico.
                raise ValueError(
                    f"La llave de «{fuente.nombre}» lleva "
                    "caracteres que no se pueden enviar como token "
                    "de API (acentos, eñes, espacios o caracteres "
                    "de control): los tokens de API solo admiten "
                    "letras, números y signos habituales sin "
                    "espacios. Revisa el token en el servicio y "
                    "vuelve a guardar la llave en Ajustes, "
                    "«Llaves de fuentes». No se ha enviado nada ni "
                    "se han cambiado las cifras.")
            columnas, filas = fuentes_web.leer_api(
                direccion,
                clave,
                bloquear_internas=self.modo_servidor,
            )
            return columnas, filas, {}
        if fuente.origen == "sheets":
            columnas, filas = self._google().leer_hoja(
                str(detalle.get("hoja_id") or ""),
                str(detalle.get("pestana") or ""))
            return columnas, filas, {}
        if fuente.origen == "base_datos":
            datos = {
                "tipo": detalle.get("tipo") or "",
                "servidor": detalle.get("servidor") or "",
                "puerto": detalle.get("puerto"),
                "base_datos": detalle.get("base_datos") or "",
                "usuario": detalle.get("usuario") or "",
                "tabla": detalle.get("tabla") or "",
            }
            direccion_fijada = self._validar_bd_en_servidor(datos)
            tipo = bases_datos.tipo_bd(str(datos["tipo"]))
            columnas, filas = bases_datos.leer_tabla_bd(
                tipo["id"],
                str(datos["servidor"]).strip() or None,
                datos["puerto"],
                str(datos["base_datos"]).strip() or None,
                datos["usuario"] or None,
                contrasena,
                str(datos["tabla"]).strip(),
                direccion_fijada=direccion_fijada,
            )
            return columnas, filas, {}
        raise ValueError(
            f"«{fuente.nombre}» no se puede traer desde aquí: vuelve a "
            "cargarla en «2 · Llegada de datos». No se ha cambiado nada."
        )

    def _registrar_carga_conectada(
        self,
        proyecto_id: str,
        fuente: Fuente,
        columnas_nombres: list,
        filas: list,
        detalle_nuevo: dict | None = None,
        *,
        sin_registrar_si_identica: bool = False,
        diferir_purga: bool = False,
    ) -> dict:
        """Carga nueva en una fuente existente, hermana de recargar.

        Conserva id, identidad, nombre, detalle y nodo: no crea fuente duplicada.
        Misma verdad que «Volver a cargar» en Llegada: cuota antes de
        guardar, tipos y avisos, idéntica declarada sin cambios,
        excepciones de mes nuevo, aviso de esquema, carga atómica
        carga→fuente con retirada si falla, retención y actividad
        sin secretos.

        En la pasada programada
        (``sin_registrar_si_identica``) lo idéntico no registra
        carga nueva: la llegada sigue siendo la de antes y la
        frescura no rejuvenece con el mismo dato. p4:
        con ``diferir_purga`` la retención no borra cargas viejas
        hasta que la pasada entera ha registrado, para poder
        compensar sin perder la carga anterior vigente.

        Returns:
            Dict {num_filas, aviso_total, sin_cambios, registrada,
            carga_id, aviso_esquema, excepciones_mes_nuevo,
            llegada_en} de la carga registrada o, si idéntica sin
            registrar, de la llegada anterior que sigue vigente.
        """
        if self.comprobar_cuota_carga is not None:
            estimado = len(json.dumps(
                filas, ensure_ascii=False, default=str).encode("utf-8"))
            self.comprobar_cuota_carga(estimado)
        columnas = tuple(detectar_tipos(columnas_nombres, filas))
        aviso = aviso_tipos(columnas_nombres, filas)
        ahora = self._ahora()
        huella = hashlib.sha256(
            repr((columnas_nombres, filas)).encode("utf-8", "replace")
        ).hexdigest()
        ultima = self.repo.ultima_carga(fuente.id)
        identico = bool(ultima) and huella == fuente.huella_sha256
        if ultima is not None and not identico:
            # La huella guardada puede venir de un archivo subido a
            # mano sobre esta misma fuente: manda el contenido de la
            # última carga, no la forma en que llegó.
            filas_antes = self.repo.filas_de_carga(ultima.id)
            identico = (
                [columna.nombre for columna in fuente.columnas]
                == list(columnas_nombres)
                and json.dumps(filas_antes, ensure_ascii=False,
                               sort_keys=True, default=str)
                == json.dumps(filas, ensure_ascii=False,
                              sort_keys=True, default=str)
            )
        excepciones = self._excepciones_mes_nuevo(
            fuente, columnas_nombres, filas, int(aviso["total"]))
        aviso_esquema = self._aviso_esquema_recarga(
            [columna.nombre for columna in fuente.columnas],
            columnas_nombres)
        detalle = {**dict(fuente.detalle), **(detalle_nuevo or {})}
        if identico and sin_registrar_si_identica and ultima is not None:
            # Sin cambio no hay llegada nueva: se deja constancia
            # en la actividad y la marca apunta a la llegada que
            # sigue vigente, no a ahora.
            detalle["recarga_identica_en"] = ultima.fecha.isoformat()
            actualizada = Fuente(
                id=fuente.id,
                proyecto_id=proyecto_id,
                nombre=fuente.nombre,
                tipo_archivo=fuente.tipo_archivo,
                huella_sha256=fuente.huella_sha256,
                columnas=fuente.columnas,
                creado_en=fuente.creado_en,
                origen=fuente.origen,
                identidad=fuente.identidad,
                detalle=detalle,
            )
            self.repo.guardar_fuente(actualizada)
            self._actividad_segura(
                proyecto_id,
                f"Fuente «{fuente.nombre}» comprobada en la pasada "
                "programada: sin cambios respecto a la carga "
                "anterior; no se registra carga nueva y la llegada "
                "sigue siendo la de antes.",
                ahora,
            )
            return {
                "num_filas": len(filas),
                "aviso_total": int(aviso["total"]),
                "sin_cambios": True,
                "registrada": False,
                "carga_id": None,
                "aviso_esquema": aviso_esquema,
                "excepciones_mes_nuevo": excepciones,
                "llegada_en": ultima.fecha.isoformat(),
            }
        if identico:
            detalle["recarga_identica_en"] = ahora.isoformat()
        else:
            detalle.pop("recarga_identica_en", None)
        actualizada = Fuente(
            id=fuente.id,
            proyecto_id=proyecto_id,
            nombre=fuente.nombre,
            tipo_archivo=fuente.tipo_archivo,
            huella_sha256=huella,
            columnas=columnas,
            creado_en=fuente.creado_en,
            origen=fuente.origen,
            identidad=fuente.identidad,
            detalle=detalle,
        )
        carga = Carga(
            id=_nuevo_id(),
            fuente_id=fuente.id,
            fecha=ahora,
            num_filas=len(filas),
            aviso_total=int(aviso["total"]),
        )
        # Atómica: primero la carga y después la fuente; si algo
        # falla, ni la fuente queda actualizada sin su carga ni la
        # carga queda en el historial sin la fuente que la describe.
        self.repo.guardar_carga(carga, filas)
        try:
            self.repo.guardar_fuente(actualizada)
        except Exception:
            with contextlib.suppress(Exception):
                self.repo.borrar_carga(carga.id)
            raise
        if not diferir_purga:
            self._purgar_cargas_antiguas(fuente.id)
        self._actividad_segura(
            proyecto_id,
            f"Fuente «{fuente.nombre}» actualizada desde su origen con "
            f"{len(filas)} {_plural(len(filas), 'fila', 'filas')}"
            + ("; sin cambios respecto a la carga anterior."
               if identico else "; el historial se conserva."),
            ahora,
        )
        return {
            "num_filas": len(filas),
            "aviso_total": int(aviso["total"]),
            "sin_cambios": identico,
            "registrada": True,
            "carga_id": carga.id,
            "aviso_esquema": aviso_esquema,
            "excepciones_mes_nuevo": excepciones,
            "llegada_en": ahora.isoformat(),
        }

    @staticmethod
    def _texto_fuente_actualizada(nombre: str, resultado: dict) -> str:
        """Línea llana por fuente que llegó, con avisos si los hay."""
        filas = resultado["num_filas"]
        if resultado["sin_cambios"] and not resultado.get("registrada", True):
            texto = (
                f"«{nombre}»: sin cambios, el origen devuelve lo "
                f"mismo ({_miles(filas)} "
                f"{_plural(filas, 'fila', 'filas')}); no se registra "
                "carga nueva y la llegada sigue siendo la de antes, "
                "sin rejuvenecerla."
            )
        elif resultado["sin_cambios"]:
            texto = (
                f"«{nombre}»: sin cambios, el origen devuelve lo "
                f"mismo ({_miles(filas)} "
                f"{_plural(filas, 'fila', 'filas')}); la carga queda "
                "registrada en el historial."
            )
        else:
            texto = (
                f"«{nombre}»: datos nuevos traídos, {_miles(filas)} "
                f"{_plural(filas, 'fila', 'filas')}."
            )
        if resultado["aviso_total"]:
            avisos = resultado["aviso_total"]
            texto += (
                f" Con {_miles(avisos)} "
                f"{_plural(avisos, 'aviso', 'avisos')} de tipos "
                "(valores que no encajan con el tipo detectado de su "
                "columna)."
            )
        if resultado.get("aviso_esquema"):
            texto += " " + resultado["aviso_esquema"]
        excepciones = resultado.get("excepciones_mes_nuevo") or {}
        if excepciones.get("resumen"):
            texto += " " + str(excepciones["resumen"])
        return texto

    def iniciar_actualizacion(
        self,
        proyecto_id: str,
        salida_id: str,
        contrasenas: list | None = None,
        solo_recalcular: bool = False,
        guardar_llave: bool = False,
    ) -> dict:
        """Inicia «Actualizar ahora» en segundo plano.

        Actúa solo sobre las alimentadoras de esa salida. Las
        contraseñas de BD de servidor viajan asociadas por nombre
        visible y tabla (el id técnico no viaja), se usan solo para
        esa conexión y las tecleadas no se guardan, no quedan en el
        estado ni en registros; sin teclear, se usa la llave ya
        guardada de la fuente si la tiene. Sin contraseña ni llave
        guardada para una BD de servidor, esa
        fuente queda sin tocar y declarada; el resto sigue.

        Args:
            proyecto_id: id del proyecto.
            salida_id: salida que se mira en el Dashboard.
            contrasenas: lista de {nombre, tabla, contrasena};
                ``guardar_llave`` marcado (aquí o en una entrada)
                se rechaza en llano: al actualizar, la tecleada
                no se guarda.
            solo_recalcular: no traer nada y solo recalcular con lo
                cargado, declarado como tal (salida sin ninguna
                reconsultable, a elección de la persona).

        Returns:
            Estado de la actualización con el plan por fuente.

        Raises:
            ValueError: en llano si la salida no existe en ese
                proyecto, no tiene alimentadoras, ninguna se puede
                traer y no se pidió solo recalcular, o ya hay una
                ejecución/actualización en curso (doble clic).
        """
        self._rechazar_guardar_llave_sin_casilla(
            self._guardar_llave_marcada(guardar_llave) or any(
                isinstance(entrada, dict)
                and self._guardar_llave_marcada(
                    entrada.get("guardar_llave"))
                for entrada in (contrasenas or [])),
            accion="Actualizar ahora",
            salida="La contraseña tecleada al actualizar se usa "
                   "en el momento y no se guarda ni pisa la llave "
                   "ya guardada; solo se guarda marcando la "
                   "casilla al cargar la fuente o en Ajustes, "
                   "«Llaves de fuentes».")
        self._proyecto_o_error(proyecto_id)
        salida = self._salida_o_error(proyecto_id, salida_id)
        alimentadoras = self._fuentes_alimentadoras_de_salida(
            proyecto_id, salida)
        if not alimentadoras:
            raise ValueError(
                "Esta salida no tiene fuentes alimentadoras conectadas "
                "en el lienzo, así que no hay nada que traer desde "
                "aquí. Conecta una fuente en «3 · Trabajo» y vuelve a "
                "intentarlo; no se ha cambiado nada."
            )
        clases = {f.id: self._clase_reconsulta(f) for f in alimentadoras}
        reconsultables = [
            f for f in alimentadoras
            if clases[f.id] in (
                "directa", "ruta_vigilada", "contrasena", "sin_conexion")
        ]
        if not reconsultables and not solo_recalcular:
            # Solo se nombran las clases presentes, con las mismas
            # palabras que la ayuda y el diálogo UI: atribuir a
            # archivo/foto una BD de archivo en servidor (o al revés)
            # es decir una verdad que no es la de esta salida
            
            def nombres_de(clase: str) -> str:
                return ", ".join(
                    f"«{f.nombre}»" for f in alimentadoras
                    if clases[f.id] == clase)

            declaraciones = []
            if nombres_de("archivo"):
                declaraciones.append(
                    "Los archivos sin mesa en «6 · Programar» ("
                    + nombres_de("archivo") + ") se vuelven a cargar "
                    "en «2 · Llegada de datos»")
            fotos = [f for f in alimentadoras
                     if clases[f.id] == "foto"]
            if len(fotos) == 1:
                declaraciones.append(
                    "La foto fija (" + nombres_de("foto") + ") no se "
                    "actualiza")
            elif fotos:
                declaraciones.append(
                    "Las fotos fijas (" + nombres_de("foto") + ") no "
                    "se actualizan")
            bds_archivo = [f for f in alimentadoras
                           if clases[f.id] == "no_en_servidor"]
            if len(bds_archivo) == 1:
                declaraciones.append(
                    "La base de datos de archivo ("
                    + nombres_de("no_en_servidor") + ") en el servicio "
                    "web no se conecta a archivos del servidor: queda "
                    "como está; sube el archivo nuevo por "
                    "«2 · Llegada de datos»")
            elif bds_archivo:
                declaraciones.append(
                    "Las bases de datos de archivo ("
                    + nombres_de("no_en_servidor") + ") en el servicio "
                    "web no se conectan a archivos del servidor: "
                    "quedan como están; sube el archivo nuevo por "
                    "«2 · Llegada de datos»")
            raise ValueError(
                "Ninguna fuente de esta salida se puede traer desde "
                "aquí: " + ". ".join(declaraciones) + ". No se ha "
                "traído ni recalculado nada."
            )
        # Contraseñas por nombre+tabla, consumidas en orden: dos BD
        # con el mismo nombre y tabla reciben cada una la suya en el
        # orden en que la cabecera las pidió. Solo viven en este
        # hilo y se borran al usarlas.
        pendientes = list(contrasenas or [])
        contrasena_por_fuente: dict[str, str | None] = {}
        for fuente in alimentadoras:
            if clases[fuente.id] != "contrasena":
                continue
            tabla = str((fuente.detalle or {}).get("tabla") or "")
            for indice, entrada in enumerate(pendientes):
                if not isinstance(entrada, dict):
                    continue
                if str(entrada.get("nombre") or "") == fuente.nombre \
                        and str(entrada.get("tabla") or "") == tabla:
                    valor = entrada.get("contrasena")
                    contrasena_por_fuente[fuente.id] = (
                        valor if isinstance(valor, str) else None)
                    pendientes.pop(indice)
                    break
        pendientes.clear()
        # El id de esta ejecución propia se da de alta al
        # crear su registro; si construir el plan o insertarlo
        # falla (ya hay otra en curso incluida), se da de baja y
        # no queda excluyendo en un relevo posterior.
        registro_ejecucion = self._registro_en_curso(_alcance_completa())
        try:
            registro_ejecucion["resumen"] = (
                "Actualizando las fuentes de esta salida…")
            registro = {
                "actualizando": True,
                "fase": "trayendo",
                "salida": self._nombres_visibles_salidas(
                    proyecto_id, [salida],
                    *self.repo.cargar_flujo(proyecto_id)).get(
                        salida.id, salida.nombre),
                "resumen": "Trayendo datos nuevos de las fuentes "
                           "conectadas de esta salida…",
                "fuentes": [
                    {
                        "nombre": fuente.nombre,
                        "origen": fuente.origen,
                        "estado": "pendiente",
                        "texto": "",
                    }
                    for fuente in alimentadoras
                ],
                "ejecutado": False,
                "ejecucion_resumen": None,
                "detenida": False,
                "solo_recalcular": bool(solo_recalcular),
                "hay_archivos": any(
                    clases[f.id] == "archivo" for f in alimentadoras),
                "iniciada_en": self._ahora().isoformat(),
                "terminada_en": None,
                "detener": registro_ejecucion["detener"],
            }
            with self._cerrojo_ejecucion:
                if proyecto_id in self._actualizaciones_en_curso:
                    raise ValueError(
                        "Ya se están actualizando las fuentes de esta "
                        "salida: espera a que termine o detén la "
                        "actualización."
                    )
                if proyecto_id in self._ejecuciones_en_curso:
                    raise ValueError(
                        "Ya se está ejecutando la transformación de este "
                        "proyecto: espera a que termine o detén la "
                        "ejecución antes de actualizar."
                    )
                self._actualizaciones_en_curso[proyecto_id] = registro
                self._ejecuciones_en_curso[proyecto_id] = registro_ejecucion
                self._ultima_actualizacion[proyecto_id] = registro
                self._errores_ejecucion.pop(proyecto_id, None)
        except Exception:
            self._baja_ejecucion_propia(registro_ejecucion)
            raise

        def trabajar() -> None:
            try:
                self._actualizar_en_hilo(
                    proyecto_id, alimentadoras, clases,
                    contrasena_por_fuente, registro, registro_ejecucion,
                    solo_recalcular=bool(solo_recalcular))
                # Al terminar «Actualizar ahora» también se
                # comprueba la foto de cierre (idempotente; si la
                # reejecución ya la creó, no se duplica) y se declara
                # en el resumen, sin tocar Programar.
                try:
                    creadas = self.comprobar_fotos_cierre(proyecto_id)
                except Exception:
                    creadas = []
                if creadas:
                    registro["resumen"] = (
                        str(registro.get("resumen") or "") + " "
                        + " ".join(foto["anuncio"] for foto in creadas)
                    ).strip()
                # Al volver los datos se evalúa de
                # verdad en la misma pasada: el episodio de fuente
                # se resuelve y el de cifra se abre si toca.
                try:
                    evaluacion = self.evaluar_avisos_dashboard(
                        proyecto_id, "tras «Actualizar ahora»")
                except Exception:
                    evaluacion = {"comprobaciones": [],
                                  "episodios_abiertos": []}
                if evaluacion["comprobaciones"]:
                    abiertos = len(evaluacion["episodios_abiertos"])
                    registro["resumen"] = (
                        str(registro.get("resumen") or "")
                        + f" Avisos comprobados tras actualizar: "
                        f"{abiertos} "
                        f"{'abierto' if abiertos == 1 else 'abiertos'}."
                    ).strip()
            except Exception:
                # Red de seguridad: el resumen nunca finge éxito.
                registro["resumen"] = (
                    "Algo ha fallado al actualizar y no se ha "
                    "presentado ningún resultado a medias como bueno. "
                    "Las cifras siguen siendo las de la última "
                    "ejecución; vuelve a intentarlo."
                )
            finally:
                contrasena_por_fuente.clear()
                registro["actualizando"] = False
                registro["fase"] = "terminada"
                registro["terminada_en"] = self._ahora().isoformat()
                with self._cerrojo_ejecucion:
                    if self._actualizaciones_en_curso.get(
                            proyecto_id) is registro:
                        self._actualizaciones_en_curso.pop(
                            proyecto_id, None)
                    if self._ejecuciones_en_curso.get(
                            proyecto_id) is registro_ejecucion:
                        self._ejecuciones_en_curso.pop(proyecto_id, None)
                # Baja por id también si no llegó a reejecutar o
                # algo falló; idempotente si la reejecución
                # ya la dio de baja en ejecutar_transformacion.
                self._baja_ejecucion_propia(registro_ejecucion)

        hilo = threading.Thread(
            target=trabajar, name=f"actualizacion-{proyecto_id}",
            daemon=True)
        try:
            hilo.start()
        except Exception:
            # Sin hilo no hay actualización propia en curso: se
            # retiran los registros y se da de baja su id.
            with self._cerrojo_ejecucion:
                if self._actualizaciones_en_curso.get(
                        proyecto_id) is registro:
                    self._actualizaciones_en_curso.pop(proyecto_id, None)
                if self._ejecuciones_en_curso.get(
                        proyecto_id) is registro_ejecucion:
                    self._ejecuciones_en_curso.pop(proyecto_id, None)
            self._baja_ejecucion_propia(registro_ejecucion)
            raise ValueError(
                "No se ha podido arrancar la actualización; el "
                "proyecto no queda bloqueado. Inténtalo de nuevo."
            ) from None
        return self.estado_actualizacion(proyecto_id)

    def _actualizar_en_hilo(
        self,
        proyecto_id: str,
        alimentadoras: list,
        clases: dict,
        contrasena_por_fuente: dict,
        registro: dict,
        registro_ejecucion: dict,
        *,
        solo_recalcular: bool,
    ) -> None:
        """Trae en serie, declara lo no traído y reejecuta si procede.

        Orden y atomicidad de la pasada: primero todas las
        reconsultables (cada una deja su carga solo si llegó entera)
        y solo si ninguna falló se reejecuta; si alguna falló, las
        cifras siguen las de la última ejecución completa y el
        resumen nombra la caída con su última hora buena.
        """
        detener = registro["detener"]
        fallos = 0
        traidas = 0
        nuevas = 0
        sin_cambios = 0
        sin_tocar = 0
        for fuente, linea in zip(
                alimentadoras, registro["fuentes"], strict=True):
            clase = clases[fuente.id]
            if solo_recalcular:
                linea["estado"] = "declarada"
                linea["texto"] = self._texto_no_traida(
                    fuente, clase, solo_recalcular=True)
                continue
            if clase == "archivo":
                linea["estado"] = "archivo"
                linea["texto"] = (
                    f"«{fuente.nombre}» es un archivo sin mesa en "
                    "«6 · Programar»: no se trae desde aquí; "
                    "vuelve a cargarlo en «2 · Llegada de datos» si "
                    "hay uno nuevo, o déjalo en su mesa de "
                    "«6 · Programar» para que se traiga solo.")
                continue
            if clase == "foto":
                linea["estado"] = "foto"
                linea["texto"] = (
                    f"«{fuente.nombre}» es una foto fija "
                    f"({_de_donde_fuente(fuente)}): no se actualiza.")
                continue
            if clase == "no_en_servidor":
                linea["estado"] = "declarada"
                linea["texto"] = (
                    f"«{fuente.nombre}» es una base de datos de "
                    "archivo y en el servicio web no se conecta a "
                    "archivos del servidor: queda como está; sube el "
                    "archivo nuevo por «2 · Llegada de datos».")
                continue
            if clase == "contrasena" \
                    and contrasena_por_fuente.get(fuente.id) is None \
                    and not self._llave_marcada_guardada(fuente):
                sin_tocar += 1
                linea["estado"] = "sin_tocar"
                tabla = str((fuente.detalle or {}).get("tabla") or "")
                linea["texto"] = (
                    f"«{fuente.nombre}» (tabla «{tabla}») queda sin "
                    "tocar: no se ha dado su contraseña, así que no "
                    "se ha traído nada de ella y su última carga "
                    "sigue siendo la de antes.")
                continue
            if detener.is_set():
                linea["estado"] = "detenida"
                linea["texto"] = (
                    f"«{fuente.nombre}» no se ha traído porque se "
                    "detuvo la actualización antes de llegar a ella.")
                continue
            if clase == "sin_conexion":
                fallos += 1
                linea["estado"] = "fallo"
                linea["texto"] = (
                    f"«{fuente.nombre}» no se ha podido traer: no "
                    "consta guardado desde dónde reconsultarla. "
                    "Vuelve a cargarla en «2 · Llegada de datos»."
                    + self._texto_ultima_hora_buena(fuente))
                continue
            linea["estado"] = "trayendo"
            registro["resumen"] = f"Trayendo «{fuente.nombre}»…"
            contrasena = contrasena_por_fuente.pop(fuente.id, None)
            llave_usada = False
            try:
                if contrasena is None and clase == "contrasena" \
                        and self._llave_marcada_guardada(fuente):
                    # Sin contraseña tecleada manda la llave
                    # guardada; si se tecleó una, manda la tecleada
                    # (carga manual asistida como siempre).
                    contrasena = self._leer_llave_guardada(fuente)
                    llave_usada = True
                elif fuente.origen == "api" \
                        and self._llave_marcada_guardada(fuente):
                    llave_usada = True
                if clase == "ruta_vigilada":
                    columnas, filas, detalle_nuevo = \
                        self._leer_ruta_vigilada(fuente)
                else:
                    columnas, filas, detalle_nuevo = \
                        self._leer_origen_conectado(fuente, contrasena)
                # La ruta vigilada solo se trae si encaja (misma
                # vara que la pasada: columnas, tipos y vaciado);
                # las directas de siguen como estaban.
                if clase == "ruta_vigilada":
                    incompatibilidad = self._incompatibilidad_traida(
                        fuente, columnas, filas)
                    if incompatibilidad:
                        raise ValueError(incompatibilidad)
                with self._cerrojo:
                    resultado = self._registrar_carga_conectada(
                        proyecto_id, fuente, columnas, filas,
                        detalle_nuevo)
            except Exception as error:
                fallos += 1
                linea["estado"] = "fallo"
                motivo = self._error_llano_actualizacion(
                    fuente, error, contrasena,
                    llave_guardada=llave_usada)
                linea["texto"] = (
                    f"«{fuente.nombre}» no se ha podido traer: "
                    + motivo
                    + self._texto_ultima_hora_buena(fuente))
                # El intento fallido también es un hecho (192
                # ): quién/cuándo/qué fuente, motivo en llano ya
                # sin llave y sin error crudo con credenciales.
                self._hecho_registro_seguro(
                    "fuente_actualizada",
                    f"Fuente no actualizada: «{fuente.nombre}» no se "
                    "ha podido traer en solo lectura. " + motivo,
                    proyecto_id=proyecto_id,
                    resultado="fallo",
                    detalle={"origen": fuente.origen,
                             "fuente": fuente.nombre,
                             "motivo": motivo},
                )
            else:
                traidas += 1
                if resultado["sin_cambios"]:
                    sin_cambios += 1
                else:
                    nuevas += 1
                linea["estado"] = (
                    "sin_cambios" if resultado["sin_cambios"] else "llego")
                linea["num_filas"] = resultado["num_filas"]
                linea["sin_cambios"] = resultado["sin_cambios"]
                linea["texto"] = self._texto_fuente_actualizada(
                    fuente.nombre, resultado)
                if fuente.origen == "base_datos":
                    self._hecho_registro_seguro(
                        "fuente_actualizada",
                        f"Fuente actualizada en solo lectura: "
                        f"«{fuente.nombre}». "
                        + (
                            "Se usó su llave guardada "
                            + ("cifrada en tu cuenta del servidor."
                               if self.modo_servidor
                               else "en el llavero de este equipo.")
                            if llave_usada else
                            self._frase_llave_bd(
                                str((fuente.detalle or {}).get(
                                    "tipo") or ""),
                                actualizada=True)),
                        proyecto_id=proyecto_id,
                        detalle={"origen": "base_datos",
                                 "fuente": fuente.nombre},
                    )
            finally:
                contrasena = None
        detenida = bool(detener.is_set()) and not solo_recalcular
        registro["detenida"] = detenida
        if fallos or detenida:
            # No se reejecuta: las cifras enseñadas siguen siendo las
            # de la última ejecución completa, y lo ya llegado queda
            # en el historial declarado como dato nuevo sin ejecutar.
            partes = []
            if detenida:
                partes.append(
                    "Actualización detenida: no se ha recalculado y "
                    "ningún resultado a medias se presenta como bueno.")
            if fallos:
                partes.append(
                    "No se ha recalculado porque "
                    + ("una fuente no ha llegado"
                       if fallos == 1 else
                       f"{fallos} fuentes no han llegado")
                    + ": las cifras siguen siendo las de la última "
                    "ejecución completa.")
            if traidas:
                # La coletilla dice lo que pasó de verdad: detenida
                # no es caída y no se habla de una fuente caída que
                # no cayó.
                if fallos and detenida:
                    cuando = (
                        "cuando la fuente caída vuelva, pulsa "
                        "«Actualizar ahora» otra vez para traer lo "
                        "que falta, o")
                elif fallos:
                    cuando = (
                        "cuando la fuente caída vuelva, pulsa "
                        "«Actualizar ahora» otra vez o")
                else:
                    cuando = (
                        "cuando quieras, pulsa «Actualizar ahora» "
                        "otra vez para traer lo que falta, o")
                partes.append(
                    "Lo que sí ha llegado queda en el historial como "
                    "dato nuevo sin ejecutar; " + cuando + " "
                    "«▶ Ejecutar transformación» para recalcular con "
                    "lo cargado.")
            registro["resumen"] = " ".join(partes)
            return
        registro["fase"] = "ejecutando"
        registro["resumen"] = (
            "Recalculando con lo cargado…" if solo_recalcular else
            "Datos traídos: recalculando la transformación…")
        try:
            resultado = self.ejecutar_transformacion(
                proyecto_id,
                _registro_previo=registro_ejecucion,
                _desde_actualizacion=True,
            )
        except ValueError as error:
            registro["ejecucion_resumen"] = str(error)
            registro["resumen"] = (
                ("Se ha traído lo que se podía traer, pero no se ha "
                 "podido recalcular: " if not solo_recalcular else
                 "No se ha podido recalcular con lo cargado: ")
                + str(error)
                + " Las cifras siguen siendo las de la última "
                "ejecución completa.")
            return
        except Exception as error:
            registro["ejecucion_resumen"] = (
                MENSAJE_SIN_ESPACIO if es_error_espacio(error) else
                "Algo ha fallado al recalcular y no se ha guardado "
                "el resultado nuevo; el anterior sigue ahí.")
            registro["resumen"] = (
                registro["ejecucion_resumen"]
                + " Las cifras siguen siendo las de la última "
                "ejecución completa.")
            return
        ejecucion = resultado.get("ejecucion") or {}
        registro["ejecutado"] = True
        registro["ejecucion_resumen"] = ejecucion.get("resumen") or ""
        # Detener corta entre pasos: si se pidió cuando ya no
        # quedaban pasos por cortar, el recálculo completa y se
        # declara, no se calla ni se finge detenido.
        nota_detener_tarde = (
            " Se pidió detener, pero el recálculo ya estaba "
            "terminando y ha completado entre pasos sin nada a "
            "medias."
            if detener.is_set()
            and ejecucion.get("estado") != "detenida" else "")
        if ejecucion.get("estado") == "detenida":
            registro["detenida"] = True
            registro["resumen"] = (
                "Recálculo detenido entre pasos: el resultado "
                "anterior se conserva marcado como antiguo y ningún "
                "resultado a medias se presenta como bueno. "
                + str(registro["ejecucion_resumen"]))
        elif ejecucion.get("estado") == "completada_con_errores":
            registro["resumen"] = (
                "Actualizado con errores en alguna rama: la que "
                "falló conserva su resultado anterior y lo declara. "
                + str(registro["ejecucion_resumen"]))
        elif solo_recalcular:
            registro["resumen"] = (
                "Solo recalculado con lo ya cargado: no se ha traído "
                "ningún dato nuevo, así que la llegada de cada "
                "fuente sigue siendo la de antes.")
        elif nuevas:
            registro["resumen"] = (
                "Actualizado: datos traídos de las fuentes conectadas "
                "de esta salida y cifras recalculadas. "
                + str(registro["ejecucion_resumen"]))
        elif sin_cambios:
            registro["resumen"] = (
                "Actualizado sin cambios: el origen devuelve lo "
                "mismo, la carga queda registrada y las cifras se "
                "han recalculado con lo cargado. "
                + str(registro["ejecucion_resumen"]))
        else:
            # Solo declaradas/sin tocar (p. ej. BD sin contraseña):
            # no se finge traído lo que no llegó.
            registro["resumen"] = (
                "No se ha traído ningún dato nuevo: lo declarado "
                "abajo queda como estaba y se ha recalculado con lo "
                "ya cargado; la llegada de cada fuente sigue siendo "
                "la de antes. "
                + str(registro["ejecucion_resumen"]))
        registro["resumen"] += nota_detener_tarde

    def _texto_no_traida(
        self, fuente: Fuente, clase: str, *, solo_recalcular: bool
    ) -> str:
        """Declaración llana de una fuente no traída al recalcular."""
        if clase == "archivo":
            return (
                f"«{fuente.nombre}» es un archivo sin mesa en "
                "«6 · Programar»: sigue con su última carga; "
                "vuelve a cargarlo en «2 · Llegada de datos» si "
                "hay uno nuevo.")
        if clase == "ruta_vigilada":
            return (
                f"«{fuente.nombre}» está en su mesa de "
                "«6 · Programar», pero en este recálculo no se "
                "ha releído: sigue "
                "con su última carga.")
        if clase == "foto":
            return (
                f"«{fuente.nombre}» es una foto fija "
                f"({_de_donde_fuente(fuente)}): no se actualiza.")
        if clase == "no_en_servidor":
            # Específica, como en la actualización normal: la
            # genérica callaba por qué no se trae.
            return (
                f"«{fuente.nombre}» es una base de datos de archivo "
                "y en el servicio web no se conecta a archivos del "
                "servidor: queda como está; sube el archivo nuevo "
                "por «2 · Llegada de datos».")
        return (
            f"«{fuente.nombre}» no se ha traído en este recálculo: "
            "sigue con su última carga.")

    def _texto_ultima_hora_buena(self, fuente: Fuente) -> str:
        """Última hora buena de una caída, para enlazar con."""
        ultima = self.repo.ultima_carga(fuente.id)
        if ultima is None:
            return (" Aún no tiene ninguna carga buena: no hay hora "
                    "buena anterior que enseñar.")
        return (
            " Su última hora buena es el "
            + self._momento_madrid_texto(ultima.fecha)
            + "; las cifras siguen siendo de esa llegada.")

    def estado_actualizacion(self, proyecto_id: str) -> dict:
        """Estado de «Actualizar ahora»: en curso o último resumen.

        Sin contraseñas ni ids técnicos: nombre visible, estado y
        texto llano por fuente, fase y resumen.
        """
        self._proyecto_o_error(proyecto_id)
        registro = self._actualizaciones_en_curso.get(proyecto_id) \
            or self._ultima_actualizacion.get(proyecto_id)
        if registro is None:
            return {
                "actualizando": False,
                "fase": "sin_actualizar",
                "salida": "",
                "resumen": "",
                "fuentes": [],
                "ejecutado": False,
                "ejecucion_resumen": None,
                "detenida": False,
                "solo_recalcular": False,
                "hay_archivos": False,
                "iniciada_en": None,
                "terminada_en": None,
            }
        return {
            clave: (
                [dict(linea) for linea in registro["fuentes"]]
                if clave == "fuentes" else registro.get(clave))
            for clave in (
                "actualizando", "fase", "salida", "resumen", "fuentes",
                "ejecutado", "ejecucion_resumen", "detenida",
                "solo_recalcular", "hay_archivos", "iniciada_en",
                "terminada_en")
        }

    def detener_actualizacion(self, proyecto_id: str) -> dict:
        """Pide detener la actualización en curso, con honestidad.

        Entre fuentes impide las siguientes y la reejecución; una
        petición de red/BD ya en curso no se corta a mitad (termina
        o vence su espera: 15 s web, 10 s conexión BD) y lo que
        llegue queda en el historial declarado. Ya recalculando, es
        el Detener de siempre entre pasos (mismo registro).
        """
        self._proyecto_o_error(proyecto_id)
        registro = self._actualizaciones_en_curso.get(proyecto_id)
        if registro is not None:
            registro["detener"].set()
            # El texto dice la fase real: ya
            # recalculando no hay ninguna fuente llegando; se corta
            # entre pasos y, si ya está terminando, puede completar
            # y el resumen final lo declarará.
            if registro.get("fase") == "ejecutando":
                registro["resumen"] = (
                    "Deteniendo el recálculo: se cortará entre "
                    "pasos, como el Detener de siempre, y el "
                    "resultado anterior se conservará marcado; si "
                    "ya está terminando puede completar y el "
                    "resumen lo declarará. Ningún resultado a "
                    "medias se presentará como bueno.")
            else:
                registro["resumen"] = (
                    "Deteniendo: la fuente que esté llegando "
                    "termina su espera (hasta 15 s en web, 10 s en "
                    "base de datos) y lo ya llegado quedará "
                    "declarado; no se traerá ninguna más ni se "
                    "recalculará a medias.")
        return self.estado_actualizacion(proyecto_id)
