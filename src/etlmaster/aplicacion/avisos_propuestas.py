"""Propuestas de aviso y comprobación de una regla.

Umbral propuesto desde el histórico con cuentas comprobables
y vista previa de si la regla saltaría hoy, sin crear episodio.
"""

import contextlib
import hashlib
import threading
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from etlmaster.dashboard.arranque_series import serie_cifra_receta, serie_entidades_receta
from etlmaster.dashboard.avisos_evaluacion import (
    propuesta_desde_serie,
    propuesta_importancia_desde_serie,
    vista_previa_ausencia,
    vista_previa_desde_serie,
)
from etlmaster.dashboard.avisos_reglas import (
    MIN_VENTANAS_PROPUESTA,
    VALOR_PERSONAL_OCULTO,
    filtros_efectivos_recorte,
    formato_cifra,
    nucleo_regla,
    texto_recorte,
)
from etlmaster.dashboard.exportacion import tapar_valores_personales_en_texto

from .comun import _ErrorRegistroAviso


class _AvisosPropuestas:
    def contexto_editor_aviso(self, proyecto_id: str, datos: dict) -> dict:
        """Lo que el editor A necesita sin calcular en el cliente.

        Columnas de entidad candidatas (con su marca personal, sin
        valores), fuentes alimentadoras con su cadencia declarada y
        las reglas ya creadas sobre esta misma cifra y recorte fijo
para listarlas y avisar de duplicada
         sin mezclar otras cifras ni proyectos. Pedirlo no
        crea ni modifica reglas ni episodios.
        """
        self._proyecto_o_error(proyecto_id)
        if not isinstance(datos, dict):
            raise ValueError(
                "El editor tiene que decir qué cifra se quiere vigilar.")
        if datos.get("regla_id"):
            # Ajustar desde el centro: emparejar con el recorte
            # real guardado, no con el tapado que viaja;
            # lo devuelto sigue tapado.
            fila = self._regla_aviso_o_error(
                proyecto_id, str(datos["regla_id"]))
            anterior = self._regla_guardada_validada(
                fila,
                "Esa regla de aviso guardada no se entiende: no se "
                "puede abrir su editor.")
            datos = {**datos,
                     "salida_id": anterior["salida_id"],
                     "receta": anterior.get("receta"),
                     "recorte": deepcopy(anterior.get("recorte")
                                         or {"filtros": []})}
        salida, _perfil, personales = self._salida_para_aviso(
            proyecto_id, datos.get("salida_id"))
        columnas = [
            {"nombre": str(c["nombre"]), "tipo": str(c["tipo"]),
             "personal": str(c["nombre"]) in personales}
            for c in salida.get("columnas") or []
            if str(c["tipo"]) in (
                "texto", "email", "telefono", "si_no", "entero", "url")]
        fuentes = [
            {"nombre": str(f.get("nombre") or "Fuente"),
             "cadencia_dias": f.get("cadencia_dias")}
            for f in salida.get("fuentes_alimentadoras") or []]
        # Reglas de esta cifra: misma salida y, si hay receta, mismo
        # núcleo de cifra+recorte que la regla de trabajo (la
        # condición y la ventana pueden variar: son los avisos de
        # esta cifra, no solo el idéntico). Sin receta (fuente) se
        # listan los avisos de fuente de esta salida.
        trabajo = None
        if datos.get("receta"):
            trabajo = {
                "salida_id": datos.get("salida_id"),
                "panel_id": datos.get("panel_id"),
                "pieza_id": datos.get("pieza_id"),
                "titulo_cifra": datos.get("titulo_cifra"),
                "receta": datos.get("receta"),
                "recorte": datos.get("recorte") or {"filtros": []},
                "ventana": {"granularidad": "dia"},
                "condicion": {"tipo": "umbral", "comparador": "menor",
                              "umbral": 1, "persistencia": 1},
            }
            regla_trabajo, _s, _p, _pers = self._preparar_regla_aviso(
                proyecto_id, trabajo, mirar=True)
            nucleo_trabajo = nucleo_regla(regla_trabajo)
        # Emparejar con la regla guardada entera, no con el payload
        # enmascarado: con recorte personal el payload dice «(dato
        # personal oculto)» y nunca cuadraría con el recorte real de
        # trabajo, así que la lista salía vacía aunque la regla
        # existiera y pasara. Lo que se devuelve sigue
        # siendo el payload tapado de siempre.
        reales = {}
        for fila in self.repo.listar_reglas_aviso_dashboard(
                proyecto_id):
            try:
                reales[fila["id"]] = self._regla_guardada_validada(
                    fila, "corrupta")
            except ValueError:
                continue
        reglas = []
        for payload in self.listar_reglas_aviso(proyecto_id):
            if payload.get("corrupta"):
                continue
            regla = reales.get(payload["id"])
            if regla is None:
                continue
            if regla["salida_id"] != datos.get("salida_id"):
                continue
            if trabajo is None:
                if regla["condicion"]["tipo"] != "fuente":
                    continue
            elif regla["condicion"]["tipo"] == "fuente":
                continue
            else:
                nucleo = nucleo_regla(regla)
                # Misma cifra = mismo rol y misma medida/columna; el
                # formato o la agregación por defecto no crean otra
                # cifra distinta a ojos de quien mira el indicador.
                clave = lambda r: (r.get("rol"), r.get("medida"),
                                   r.get("columna"))
                if (clave(nucleo["receta"]) != clave(nucleo_trabajo["receta"])
                        or nucleo["recorte"] != nucleo_trabajo["recorte"]):
                    continue
            reglas.append(payload)
        return {
            "salida_id": datos.get("salida_id"),
            "salida_nombre": salida["nombre"],
            **self._silencio_proyecto_payload(proyecto_id),
            "columnas_entidad": columnas,
            "columnas_personales": sorted(personales),
            "fuentes": fuentes,
            "reglas_de_esta_cifra": reglas,
            "declaracion": (
                "Avisos ya creados sobre esta cifra con este recorte "
                "fijo; los de otras cifras o proyectos no se mezclan."),
        }

    @staticmethod
    def _texto_sin_cadencia(nombres: list[str]) -> str:
        """Lo que no se puede saber sin cadencia, en llano.

        Sin cadencia declarada no se inventa «tarde», pero tampoco
        se dice «datos al día»: se declara que no se puede saber
        si la fuente va tarde ni si los datos van viejos por ella.
        """
        if not nombres:
            return ""
        fuentes = ", ".join(f"«{n}»" for n in nombres)
        if len(nombres) == 1:
            return (
                f" Sin cadencia declarada para la fuente {fuentes} "
                "no se puede saber si va tarde ni si los datos van "
                "viejos por ella; no se inventa «tarde».")
        return (
            f" Sin cadencia declarada para las fuentes {fuentes} "
            "no se puede saber si van tarde ni si los datos van "
            "viejos por ellas; no se inventa «tarde».")

    def _frescura_para_aviso(self, salida: dict) -> dict:
        """Frescura declarada de la cifra: estado y fuente tarde."""
        estado = salida.get("estado_datos") or {}
        ahora = self._ahora()
        tardes = []
        sin_cadencia = [
            str(fuente.get("nombre") or "Fuente")
            for fuente in salida.get("fuentes_alimentadoras") or []
            if not fuente.get("cadencia_dias")]
        for fuente in salida.get("fuentes_alimentadoras") or []:
            cadencia = fuente.get("cadencia_dias")
            llegada = fuente.get("llegada_en")
            if not cadencia or not llegada:
                continue
            try:
                momento = datetime.fromisoformat(
                    str(llegada).replace("Z", "+00:00"))
            except ValueError:
                continue
            if momento.tzinfo is None:
                momento = momento.replace(tzinfo=UTC)
            if ahora > momento + timedelta(days=int(cadencia)):
                tardes.append(str(fuente.get("nombre")))
        codigo = estado.get("codigo") or "sin_ejecutar"
        viejos = codigo != "actual" or bool(tardes)
        if tardes and codigo == "actual":
            # Ejecutada y al día no es lo mismo que datos al día:
            # con la fuente tarde el estado no puede decir «actual»
            # a la vez que datos_viejos.
            codigo = "datos_viejos"
        if codigo == "sin_ejecutar":
            declaracion = (
                "La salida aún no se ha ejecutado: no hay cifra de hoy "
                "que mirar.")
        elif codigo == "cambios_sin_ejecutar":
            declaracion = (
                "Hay cambios sin ejecutar: la cifra es de la última "
                "ejecución guardada, no de los datos de hoy.")
        elif tardes:
            declaracion = (
                "Datos viejos: la fuente "
                + ", ".join(f"«{n}»" for n in tardes)
                + " va tarde según su cadencia declarada; no se avisa "
                "de cifras calculadas con datos viejos.")
        elif sin_cadencia:
            # Ejecutada no es «al día» si no se puede saber si la
            # fuente va tarde: se declara, sin inventarlo.
            declaracion = (
                "Datos según la última ejecución guardada.")
        else:
            declaracion = "Datos al día según la última ejecución guardada."
        declaracion += self._texto_sin_cadencia(sin_cadencia)
        return {
            "estado_datos": codigo,
            "datos_viejos": viejos,
            "fuentes_tarde": tardes,
            "fuentes_sin_cadencia": sin_cadencia,
            "declaracion": declaracion,
        }

    @staticmethod
    def _declarar_vejez_en_previa(previa: dict, frescura: dict) -> dict:
        """La previa no dice «saltaría» a secas con datos viejos.

        La cuenta sigue cuadrando con los datos guardados, pero la
        declaración principal menciona la vejez antes del veredicto
        y que no se avisaría de cifras con datos viejos.
        """
        texto_sin_cadencia = _AvisosPropuestas._texto_sin_cadencia(
            frescura.get("fuentes_sin_cadencia") or [])
        if not frescura.get("datos_viejos"):
            if not texto_sin_cadencia:
                return previa
            # Sin cadencia no es «al día»: la declaración
            # principal también dice que no se puede saber.
            return {**previa, "declaracion": (
                str(previa.get("declaracion") or "")
                + texto_sin_cadencia)}
        declaracion = str(previa.get("declaracion") or "")
        declaracion = declaracion.replace(
            "Con los datos de hoy:",
            "Con los datos de hoy, que van viejos:", 1).replace(
            "Con los datos de hoy no se puede decir",
            "Con los datos de hoy, que van viejos, no se puede decir", 1)
        if "viejos" not in declaracion:
            declaracion = (
                "Ojo, los datos van viejos. " + declaracion)
        declaracion += (
            " No se avisaría de cifras calculadas con datos viejos "
            "hasta que lleguen datos al día.")
        declaracion += texto_sin_cadencia
        return {**previa, "declaracion": declaracion}

    def _propuesta_sin_temporal(
        self, proyecto_id: str, datos: dict, granularidad: Any,
    ) -> dict | None:
        """Sin columna de fecha no hay histórico que proponer.

        La respuesta es la de propuesta sin histórico
        (``hay_propuesta: false`` con motivo), no un error genérico:
        no se inventa un periodo ni un umbral.
        """
        if granularidad in (None, "total"):
            return None
        try:
            salida, perfil, _personales = self._salida_para_aviso(
                proyecto_id, datos.get("salida_id"))
        except ValueError:
            return None  # que el error llano lo dé la preparación
        columnas = {str(c["nombre"]): str(c["tipo"])
                    for c in salida.get("columnas") or []}
        hay_temporal = bool(
            perfil.get("temporal") or perfil.get("temporal_rota")
            or any(tipo in ("fecha", "fecha_hora")
                   for tipo in columnas.values()))
        if hay_temporal:
            return None
        return {
            "hay_propuesta": False,
            "ventanas_cerradas": 0,
            "minimo_ventanas": MIN_VENTANAS_PROPUESTA,
            "cifras_entidad_ventana": 0,
            "minimo": MIN_VENTANAS_PROPUESTA,
            "motivo": (
                "No hay histórico para proponer: esta salida no tiene "
                "columna de fecha, así que no hay periodos ya cerrados "
                "que mirar ni se inventa un periodo. Solo se puede "
                "vigilar la cifra total; pon tú la cifra a partir de "
                "la que quieres que avise."),
            "frescura": self._frescura_para_aviso(salida),
            "declaracion": (
                "Propuesta calculada, no guardada: solo guardar "
                "explícito crea el aviso, con la cifra que dejes puesta."),
        }

    def propuesta_umbral_aviso(self, proyecto_id: str, datos: dict) -> dict:
        """Propuesta desde el histórico con cuentas; no guarda nada."""
        self._proyecto_o_error(proyecto_id)
        if not isinstance(datos, dict):
            raise ValueError("La propuesta tiene que decir qué cifra mirar.")
        # Ajustar desde el centro: el recorte personal viaja
        # tapado y se restaura desde la regla guardada, sin que el
        # valor salga en ningún payload.
        anterior = None
        if datos.get("regla_id"):
            fila = self._regla_aviso_o_error(
                proyecto_id, str(datos["regla_id"]))
            anterior = self._regla_guardada_validada(
                fila,
                "Esa regla de aviso guardada no se entiende: no se "
                "puede proponer sobre ella.")
        condicion = datos.get("condicion") or {}
        if isinstance(condicion, dict) and condicion.get("tipo") == "ausencia":
            sin_temporal = self._propuesta_sin_temporal(
                proyecto_id, datos,
                (datos.get("ventana") or {}).get("granularidad", "mes"))
            if sin_temporal is not None:
                return sin_temporal
            regla, salida, perfil, _personales = self._preparar_regla_aviso(
                proyecto_id, datos, anterior=anterior, mirar=True)
            serie = serie_entidades_receta(
                salida, perfil, regla["receta"],
                filtros_efectivos_recorte(regla),
                regla["ventana"]["granularidad"], self._ahora(),
                regla["condicion"]["columna_entidad"])
            propuesta = propuesta_importancia_desde_serie(
                serie["serie"],
                int(regla["condicion"]["periodos_ausencia"]),
                formato_cifra(regla))
            propuesta["frescura"] = self._frescura_para_aviso(salida)
            propuesta["declaracion"] = (
                "Propuesta calculada, no guardada: solo guardar "
                "explícito crea el aviso, con la cifra que dejes puesta.")
            return propuesta
        direccion = datos.get("direccion")
        if direccion not in ("baja", "sube"):
            raise ValueError(
                "La propuesta tiene que decir si avisa de bajada o de subida.")
        sin_temporal = self._propuesta_sin_temporal(
            proyecto_id, datos,
            (datos.get("ventana") or {}).get("granularidad", "mes"))
        if sin_temporal is not None:
            return sin_temporal
        # Regla de trabajo solo para validar receta/recorte/ventana:
        # umbral provisional que no se guarda ni se enseña como tuyo.
        trabajo = {
            "salida_id": datos.get("salida_id"),
            "panel_id": datos.get("panel_id"),
            "pieza_id": datos.get("pieza_id"),
            "titulo_cifra": datos.get("titulo_cifra"),
            "receta": datos.get("receta"),
            "recorte": datos.get("recorte") or {"filtros": []},
            "ventana": datos.get("ventana") or {"granularidad": "mes"},
            "condicion": {
                "tipo": "umbral",
                "comparador": "menor" if direccion == "baja" else "mayor",
                "umbral": 1,
                "persistencia": datos.get("persistencia") or 1,
            },
        }
        regla, salida, perfil, _personales = self._preparar_regla_aviso(
            proyecto_id, trabajo, anterior=anterior, mirar=True)
        if regla["ventana"]["granularidad"] == "total":
            return {
                "hay_propuesta": False,
                "ventanas_cerradas": 0,
                "minimo_ventanas": MIN_VENTANAS_PROPUESTA,
                "motivo": (
                    "Mirando la cifra total no hay histórico por "
                    "periodos que mirar: elige cada día, semana, mes "
                    "o año para que te proponga una cifra, o pon tú "
                    "la cifra."),
                "frescura": self._frescura_para_aviso(salida),
            }
        serie = serie_cifra_receta(
            salida, perfil, regla["receta"], filtros_efectivos_recorte(regla),
            regla["ventana"]["granularidad"], self._ahora())
        valores = [
            v["valor"] for v in serie["ventanas"]
            if v["cerrada"] and v["valor"] is not None]
        propuesta = propuesta_desde_serie(
            valores, direccion, formato_cifra(regla),
            int(regla["condicion"]["persistencia"]),
            regla["ventana"]["granularidad"])
        if serie.get("motivo_sin_serie") and not propuesta["hay_propuesta"]:
            propuesta["motivo"] = (
                f"No hay histórico para proponer: {serie['motivo_sin_serie']}.")
        propuesta["frescura"] = self._frescura_para_aviso(salida)
        propuesta["declaracion"] = (
            "Propuesta calculada, no guardada: solo guardar explícito "
            "crea el aviso, con la cifra que dejes puesta.")
        return propuesta

    def vista_previa_regla_aviso(
        self, proyecto_id: str, datos: dict | None = None,
        regla_id: str | None = None,
    ) -> dict:
        """«Con los datos de hoy: saltaría / no saltaría», sin episodio."""
        self._proyecto_o_error(proyecto_id)
        anterior = None
        if regla_id:
            fila = self._regla_aviso_o_error(proyecto_id, regla_id)
            anterior = self._regla_guardada_validada(
                fila,
                "Esa regla de aviso guardada no se entiende: no "
                "hay vista previa que enseñar.")
            datos = datos or anterior
        if not isinstance(datos, dict):
            raise ValueError(
                "La vista previa necesita la regla o su identificador.")
        regla, salida, perfil, personales = self._preparar_regla_aviso(
            proyecto_id, datos, anterior=anterior, mirar=True)
        frescura = self._frescura_para_aviso(salida)
        condicion = regla["condicion"]
        base = {
            "frase": self._frase_regla_segura(
                regla, personales, salida["nombre"]),
            "frescura": frescura,
            "declaracion_sin_episodio": (
                "Vista previa solamente: no se ha creado ningún aviso "
                "ni se ha marcado nada como visto."),
        }
        if not salida.get("filas"):
            return {**base, "saltaria": None, "cifra_actual": None,
                    "periodo": None,
                    "declaracion": (
                        "Con los datos de hoy no se puede decir: la "
                        "salida no tiene filas guardadas. Ejecuta la "
                        "transformación para mirar la cifra."
                        + self._texto_sin_cadencia(
                            frescura["fuentes_sin_cadencia"]))}
        if not salida.get("completo", True):
            return {**base, "saltaria": None, "cifra_actual": None,
                    "periodo": None,
                    "declaracion": (
                        "Con los datos de hoy no se puede decir con "
                        "fiabilidad: solo se guarda una muestra de las "
                        "filas y un agregado de la muestra no es el total."
                        + self._texto_sin_cadencia(
                            frescura["fuentes_sin_cadencia"]))}
        if condicion["tipo"] == "fuente":
            tardes = [
                nombre for nombre in frescura["fuentes_tarde"]
                if nombre in (condicion.get("fuentes") or [])]
            saltaria = bool(tardes)
            sin_cadencia_pedidas = [
                nombre for nombre in frescura["fuentes_sin_cadencia"]
                if nombre in (condicion.get("fuentes") or [])]
            return {**base, "saltaria": saltaria, "cifra_actual": None,
                    "periodo": None, "fuentes_tarde": tardes,
                    "declaracion": (
                        "Con los datos de hoy: saltaría (la fuente "
                        + ", ".join(f"«{n}»" for n in tardes)
                        + " va tarde según su cadencia declarada)."
                        if saltaria else
                        "Con los datos de hoy: no saltaría (ninguna "
                        "fuente vigilada va tarde según su cadencia).")
                    + self._texto_sin_cadencia(sin_cadencia_pedidas)}
        if condicion["tipo"] == "ausencia":
            serie_e = serie_entidades_receta(
                salida, perfil, regla["receta"],
                filtros_efectivos_recorte(regla),
                regla["ventana"]["granularidad"], self._ahora(),
                condicion["columna_entidad"])
            previa = vista_previa_ausencia(
                regla, serie_e["serie"], serie_e["etiquetas"],
                condicion["columna_entidad"] in personales,
                set(serie_e.get("activas_en_curso") or []))
            if serie_e.get("motivo_sin_serie") \
                    and previa["saltaria"] is not True \
                    and not previa.get("activa_en_curso"):
                previa = {**previa, "saltaria": None,
                          "declaracion": (
                              "Con los datos de hoy no se puede decir: "
                              f"{serie_e['motivo_sin_serie']}.")}
            return {**base,
                    **self._declarar_vejez_en_previa(previa, frescura)}
        serie = serie_cifra_receta(
            salida, perfil, regla["receta"], filtros_efectivos_recorte(regla),
            regla["ventana"]["granularidad"], self._ahora())
        previa = vista_previa_desde_serie(
            regla, serie["ventanas"], serie["cifra_total"])
        if serie.get("motivo_sin_serie") and previa["saltaria"] is None:
            previa["declaracion"] = (
                "Con los datos de hoy no se puede decir: "
                f"{serie['motivo_sin_serie']}.")
        if serie.get("acotada"):
            previa["declaracion"] += (
                " Lo mirado está acotado a los periodos recientes "
                "declarados.")
        return {**base, **self._declarar_vejez_en_previa(previa, frescura)}

    def _cerrojo_avisos(self, proyecto_id: str) -> threading.RLock:
        with self._cerrojo_cerrojos_avisos:
            return self._cerrojos_avisos.setdefault(
                proyecto_id, threading.RLock())

    def _frescura_detallada_aviso(self, salida: dict) -> dict:
        """Frescura de la salida para evaluar, fuente a fuente."""
        ahora = self._ahora()
        estado = salida.get("estado_datos") or {}
        codigo = estado.get("codigo") or "sin_ejecutar"
        solo_identica = bool(estado.get("solo_recarga_identica"))
        fuentes = []
        for fuente in salida.get("fuentes_alimentadoras") or []:
            cadencia = fuente.get("cadencia_dias")
            llegada_cruda = fuente.get("llegada_en")
            llegada = None
            if llegada_cruda:
                try:
                    llegada = datetime.fromisoformat(
                        str(llegada_cruda).replace("Z", "+00:00"))
                except ValueError:
                    llegada = None
                if llegada is not None and llegada.tzinfo is None:
                    llegada = llegada.replace(tzinfo=UTC)
            tarde = bool(
                cadencia and llegada
                and ahora > llegada + timedelta(days=int(cadencia)))
            fuentes.append({
                "nombre": str(fuente.get("nombre") or "Fuente"),
                "cadencia_dias": int(cadencia) if cadencia else None,
                "llegada_en": llegada.isoformat() if llegada else None,
                "llegada_texto": (
                    self._momento_madrid_texto(llegada) if llegada else None),
                "sin_cargar": llegada is None,
                "tarde": tarde,
                "llegada_futura": bool(llegada and llegada > ahora),
                "dias_sin_actualizar": (
                    max(0, int((ahora - llegada).total_seconds() // 86400))
                    if llegada else None),
            })
        tardes = [f for f in fuentes if f["tarde"]]
        futuras = [f for f in fuentes if f["llegada_futura"]]
        sin_cadencia = [f["nombre"] for f in fuentes
                        if not f["cadencia_dias"]]
        completo = bool(salida.get("completo", True))
        con_filas = bool(salida.get("filas"))
        viejos = bool(tardes) or bool(futuras) or not completo or (
            codigo != "actual" and not solo_identica)
        if futuras:
            motivo = (
                "La llegada de la fuente "
                + ", ".join(f"«{f['nombre']}»" for f in futuras)
                + " tiene fecha futura: revisa el reloj del equipo; "
                "no se avisa de cifras con una llegada que aún no "
                "puede ser de hoy.")
        elif tardes:
            motivo = (
                "Datos viejos: la fuente "
                + ", ".join(f"«{f['nombre']}»" for f in tardes)
                + " va tarde según su cadencia declarada; no se avisa "
                "de cifras calculadas con datos viejos, se avisa de "
                "la fuente.")
        elif not completo:
            motivo = (
                "Solo se guarda una muestra de las filas: un agregado "
                "de la muestra no es el total y no se avisa de él.")
        elif codigo == "sin_ejecutar":
            motivo = (
                "La salida aún no se ha ejecutado: no hay cifra de hoy "
                "que vigilar.")
        elif codigo == "cambios_sin_ejecutar" and not solo_identica:
            motivo = (
                "Hay cambios sin ejecutar: la cifra guardada es de la "
                "ejecución anterior, no de los datos de hoy; no se "
                "avisa de cifras calculadas con datos viejos.")
        elif codigo != "actual" and not solo_identica:
            motivo = (
                f"La salida no está al día ({estado.get('etiqueta') or codigo}): "
                "no se avisa de cifras calculadas con datos viejos.")
        elif solo_identica and codigo != "actual":
            motivo = (
                "La última recarga era idéntica a la anterior: los "
                "datos ejecutados son los mismos y se comprueban tal "
                "cual, sin fingir un cambio.")
        elif sin_cadencia:
            # Sin cadencia no se dice «al día»: no se
            # puede saber si la fuente va tarde.
            motivo = "Datos según la última ejecución guardada."
        else:
            motivo = "Datos al día según la última ejecución guardada."
        motivo += self._texto_sin_cadencia(sin_cadencia)
        return {
            "estado_datos": codigo,
            "solo_recarga_identica": solo_identica,
            "completo": completo,
            "con_filas": con_filas,
            "datos_viejos": viejos,
            "fuentes": fuentes,
            "fuentes_tarde": [f["nombre"] for f in tardes],
            "fuentes_futuras": [f["nombre"] for f in futuras],
            "fuentes_sin_cadencia": sin_cadencia,
            "declaracion": motivo,
        }

    @staticmethod
    def _clave_entidad_aviso(entidad: str, personal: bool) -> str:
        """Clave de episodio de ausencia sin guardar personales."""
        if personal:
            huella = hashlib.sha256(entidad.encode("utf-8")).hexdigest()
            return f"ausencia:{huella}"
        return f"ausencia:{entidad}"

    def _payload_episodio_aviso(
        self, episodio: dict, regla_pausada: bool = False,
    ) -> dict:
        """Episodio listo para enseñar: qué, cuánto, desde cuándo."""
        detalle = episodio.get("detalle") or {}
        declaracion = str(detalle.get("declaracion") or "")
        if episodio["estado"] == "abierto" and regla_pausada:
            declaracion = (
                declaracion
                + " La regla está pausada: el aviso queda declarado "
                "pausado, sin resolverse en silencio, y no se "
                "comprobará hasta reactivarla.").strip()
        return {
            "id": episodio["id"],
            "proyecto_id": episodio["proyecto_id"],
            "regla_id": episodio["regla_id"],
            "tipo": episodio["tipo"],
            "estado": episodio["estado"],
            "nivel": episodio["nivel"],
            "urgencia": episodio["urgencia"],
            "frase": detalle.get("frase"),
            "cifra": episodio.get("cifra"),
            "cifra_texto": detalle.get("cifra_texto"),
            "umbral": episodio.get("umbral"),
            "umbral_texto": detalle.get("umbral_texto"),
            "periodo": episodio.get("periodo_etiqueta"),
            "periodo_clave": episodio.get("periodo_clave"),
            "desde_cuando": episodio.get("desde_etiqueta"),
            "desde_clave": episodio.get("desde_clave"),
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
            "anterior_episodio_id": episodio.get("anterior_id"),
            "empeorado_para_reavisar": bool(
                detalle.get("empeorado_para_reavisar")),
            "motivo_reaviso": detalle.get("motivo_reaviso"),
            # Estado del aviso, no de la regla: visto y
            # pospuesto viven en el episodio y no cierran nada.
            "visto_en": detalle.get("visto_en"),
            "visto_texto": self._momento_madrid_desde_iso(
                detalle.get("visto_en")),
            "pospuesto_hasta": detalle.get("pospuesto_hasta"),
            "pospuesto_texto": self._momento_madrid_desde_iso(
                detalle.get("pospuesto_hasta")),
            "pospuesto_en": detalle.get("pospuesto_en"),
            "frescura": detalle.get("frescura"),
            "recorte_texto": detalle.get("recorte"),
            "regla_pausada": regla_pausada,
            "declaracion": declaracion,
            "detalle": detalle,
        }

    def listar_episodios_aviso(
        self, proyecto_id: str, incluir_resueltos: bool = True,
        regla_id: str | None = None,
    ) -> list[dict]:
        """Episodios del proyecto; los de otro proyecto no aparecen."""
        self._proyecto_o_error(proyecto_id)
        episodios = self.repo.listar_episodios_aviso_dashboard(
            proyecto_id, regla_id)
        pausadas = {
            fila["id"] for fila in
            self.repo.listar_reglas_aviso_dashboard(proyecto_id)
            if fila.get("estado") == "pausada"}
        return [
            self._payload_episodio_aviso(
                episodio, episodio["regla_id"] in pausadas)
            for episodio in episodios
            if incluir_resueltos or episodio["estado"] == "abierto"
        ]

    def _episodio_aviso_o_error(
        self, proyecto_id: str, episodio_id: str,
    ) -> dict:
        self._proyecto_o_error(proyecto_id)
        for episodio in self.repo.listar_episodios_aviso_dashboard(
                proyecto_id):
            if episodio["id"] == episodio_id:
                return episodio
        raise ValueError("Ese aviso no existe en este proyecto.")

    def _guardar_presentacion_episodio(
        self, proyecto_id: str, episodio: dict, detalle: dict,
        declaracion: str, tipo_evento: str, texto_evento: str,
        detalle_evento: dict | None = None,
    ) -> dict:
        """Guarda visto/posponer y lo registra.

        Sin tocar apertura ni «desde cuándo». Si guardar el
        registro falla, la presentación vuelve a como estaba y
        se dice en llano: no se presenta como hecha.
        """
        actualizado = {**episodio, "detalle": detalle}
        self.repo.guardar_episodio_aviso_dashboard(actualizado)
        try:
            self._registrar_evento_aviso(
                proyecto_id, tipo_evento, texto_evento,
                regla_id=episodio["regla_id"],
                episodio_id=episodio["id"],
                detalle=detalle_evento or {})
        except _ErrorRegistroAviso:
            with contextlib.suppress(Exception):
                self.repo.guardar_episodio_aviso_dashboard(episodio)
            raise
        centro = self.centro_avisos(proyecto_id)
        tarjeta = next(
            (t for t in centro["tarjetas"] if t["id"] == episodio["id"]),
            None)
        return {
            "episodio": tarjeta,
            "chip": centro["chip"],
            "declaracion": declaracion,
        }

    def marcar_visto_aviso(
        self, proyecto_id: str, episodio_id: str,
    ) -> dict:
        """«Visto» quita del chip sin cerrar el episodio."""
        with self._cerrojo_avisos(proyecto_id):
            episodio = self._episodio_aviso_o_error(
                proyecto_id, episodio_id)
            if episodio["estado"] != "abierto":
                raise ValueError(
                    "Ese aviso ya está resuelto: no hay nada que "
                    "marcar visto.")
            ahora = self._ahora()
            detalle = dict(episodio.get("detalle") or {})
            detalle["visto_en"] = ahora.isoformat()
            detalle["pospuesto_hasta"] = None
            detalle["pospuesto_en"] = None
            detalle["cifra_vista"] = episodio.get("cifra")
            ausencia = detalle.get("ausencia") or {}
            detalle["periodos_vistos"] = ausencia.get(
                "periodos_sin_actividad")
            fuente = detalle.get("fuente") or {}
            detalle["dias_vistos"] = fuente.get("dias_sin_actualizar")
            detalle["empeorado_para_reavisar"] = False
            detalle.pop("empeorado_desde", None)
            detalle.pop("motivo_reaviso", None)
            frase = (episodio.get("detalle") or {}).get(
                "frase_apertura") or (episodio.get("detalle")
                or {}).get("frase") or "un aviso vigilado"
            return self._guardar_presentacion_episodio(
                proyecto_id, episodio, detalle,
                "Marcado visto: sale del aviso de la barra y queda "
                "en el centro como «visto, sigue pasando». No se "
                "cierra y no volverá por comprobar lo mismo; solo "
                "si empeora de forma declarada o es un aviso nuevo. "
                "Puedes deshacerlo ahora mismo.",
                "episodio_visto",
                f"Aviso visto: «{frase}» Sigue pasando y queda "
                "en el centro; no se cierra.",
                {"frase": frase,
                 "visto_en": detalle.get("visto_en")})

    def posponer_aviso(
        self, proyecto_id: str, episodio_id: str, hasta: str,
    ) -> dict:
        """Posponer con fecha escrita: mañana 08:00 o una semana."""
        if hasta not in ("manana", "semana"):
            raise ValueError(
                "Posponer tiene que ser «hasta mañana» (08:00, "
                "hora de Madrid) o «una semana»: elige una de las "
                "dos fechas.")
        with self._cerrojo_avisos(proyecto_id):
            episodio = self._episodio_aviso_o_error(
                proyecto_id, episodio_id)
            if episodio["estado"] != "abierto":
                raise ValueError(
                    "Ese aviso ya está resuelto: no hay nada que "
                    "posponer.")
            ahora = self._ahora()
            madrid = ZoneInfo("Europe/Madrid")
            hoy_madrid = ahora.astimezone(madrid)
            if hasta == "manana":
                destino = (hoy_madrid + timedelta(days=1)).replace(
                    hour=8, minute=0, second=0, microsecond=0)
            else:
                destino = (hoy_madrid + timedelta(days=7)).replace(
                    hour=8, minute=0, second=0, microsecond=0)
            detalle = dict(episodio.get("detalle") or {})
            detalle["pospuesto_hasta"] = destino.astimezone(
                UTC).isoformat()
            # Cuándo se pospuso, aparte de hasta cuándo: es la
            # referencia para que empeorar lo devuelva antes de
            # vencer.
            detalle["pospuesto_en"] = ahora.isoformat()
            detalle["visto_en"] = None
            detalle["cifra_vista"] = episodio.get("cifra")
            ausencia = detalle.get("ausencia") or {}
            detalle["periodos_vistos"] = ausencia.get(
                "periodos_sin_actividad")
            fuente = detalle.get("fuente") or {}
            detalle["dias_vistos"] = fuente.get("dias_sin_actualizar")
            detalle["empeorado_para_reavisar"] = False
            detalle.pop("empeorado_desde", None)
            detalle.pop("motivo_reaviso", None)
            frase = (episodio.get("detalle") or {}).get(
                "frase_apertura") or (episodio.get("detalle")
                or {}).get("frase") or "un aviso vigilado"
            return self._guardar_presentacion_episodio(
                proyecto_id, episodio, detalle,
                "Pospuesto hasta el "
                + self._momento_madrid_texto(destino)
                + ": no cuenta en el aviso de la barra, sigue "
                "visible en el centro y reaparecerá al vencer si "
                "sigue pasando, o antes si empeora de forma "
                "declarada. Puedes deshacerlo ahora mismo.",
                "episodio_pospuesto",
                f"Aviso pospuesto hasta el "
                f"{self._momento_madrid_texto(destino)}: "
                f"«{frase}» Sigue visible en el centro y "
                "reaparecerá al vencer si sigue pasando.",
                {"frase": frase,
                 "pospuesto_hasta": detalle.get("pospuesto_hasta"),
                 "pospuesto_en": detalle.get("pospuesto_en")})

    def deshacer_presentacion_aviso(
        self, proyecto_id: str, episodio_id: str,
    ) -> dict:
        """Deshacer visto/posponer: chip, centro y episodio como antes."""
        with self._cerrojo_avisos(proyecto_id):
            episodio = self._episodio_aviso_o_error(
                proyecto_id, episodio_id)
            if episodio["estado"] != "abierto":
                raise ValueError(
                    "Ese aviso ya está resuelto: no hay presentación "
                    "que deshacer.")
            detalle = dict(episodio.get("detalle") or {})
            if not detalle.get("visto_en") \
                    and not detalle.get("pospuesto_hasta"):
                raise ValueError(
                    "Ese aviso no está visto ni pospuesto: no hay "
                    "nada que deshacer.")
            detalle["visto_en"] = None
            detalle["pospuesto_hasta"] = None
            detalle["pospuesto_en"] = None
            detalle["cifra_vista"] = None
            detalle["periodos_vistos"] = None
            detalle["dias_vistos"] = None
            frase = (episodio.get("detalle") or {}).get(
                "frase_apertura") or (episodio.get("detalle")
                or {}).get("frase") or "un aviso vigilado"
            return self._guardar_presentacion_episodio(
                proyecto_id, episodio, detalle,
                "Deshecho: el aviso vuelve a contar en la barra "
                "como estaba, sin cerrarse ni duplicarse.",
                "presentacion_deshacha",
                f"Visto o posponer deshecho: «{frase}» vuelve a "
                "contar en la barra como estaba, sin cerrarse ni "
                "duplicarse; el visto o posponer anterior queda "
                "en el histórico.",
                {"frase": frase})

    def _filtros_personales_aviso(
        self, proyecto_id: str, episodio_id: str | None,
    ) -> list[dict]:
        """Recorte personal del aviso, resuelto solo por dentro.

        La definición del panel lleva la referencia al episodio
        (``interaccion.aviso_recorte``), nunca el valor personal
aquí se lee la regla guardada de este proyecto y
        se devuelven solo sus filtros personales (y el cruce
        personal con su pieza de origen) para que la cifra vista
        cuadre con la tarjeta sin que el valor viaje al cliente
        ni se guarde en el panel. Referencia ajena o rota se
        rechaza en llano: no se finge un recorte.
        """
        if not episodio_id:
            return []
        episodio = self._episodio_aviso_o_error(
            proyecto_id, episodio_id)
        fila = self._regla_aviso_o_error(
            proyecto_id, episodio["regla_id"])
        regla = self._regla_guardada_validada(
            fila,
            "Esa regla de aviso guardada no se entiende: no se "
            "puede reaplicar su recorte personal en el panel.")
        _salida, _perfil, personales = self._salida_para_aviso(
            proyecto_id, regla["salida_id"])
        filtros = []
        for filtro in (regla.get("recorte") or {}).get(
                "filtros") or []:
            if filtro["columna"] in personales \
                    and filtro.get("valores") is not None:
                filtros.append({
                    "columna": filtro["columna"],
                    "valores": deepcopy(filtro["valores"]),
                    "origen": "aviso_personal",
                    **({"excluir": True}
                       if filtro.get("excluir") else {}),
                })
        cruce = (regla.get("recorte") or {}).get("cruce") or {}
        if cruce.get("columna") in personales \
                and cruce.get("valores"):
            filtros.append({
                "columna": cruce["columna"],
                "valores": deepcopy(cruce["valores"]),
                "origen": "cruce",
                "pieza_origen": cruce.get("pieza_id"),
                **({"excluir": True} if cruce.get("excluir") else {}),
            })
        return filtros

    def _interaccion_con_recorte_personal(
        self, proyecto_id: str, interaccion: dict,
    ) -> dict:
        """Interacción con el recorte personal ya resuelto dentro."""
        personales = self._filtros_personales_aviso(
            proyecto_id,
            interaccion.get("aviso_recorte_episodio_id"))
        if personales:
            interaccion = {
                **interaccion,
                "filtros_extra": [
                    *(interaccion.get("filtros_extra") or []),
                    *personales],
            }
        return interaccion

    def ver_en_panel_aviso(
        self, proyecto_id: str, episodio_id: str,
    ) -> dict:
        """Recorte a reaplicar en el panel, sin personales.

        El valor personal exacto no viaja tampoco en esta
        respuesta: el recorte va enmascarado como en el centro y
        la interfaz pone solo la referencia al episodio; el
        servidor resuelve el recorte personal por dentro al
        recalcular, para que la cifra vista cuadre con la
        tarjeta sin enseñar ni guardar el valor.
        """
        episodio = self._episodio_aviso_o_error(proyecto_id, episodio_id)
        fila = self._regla_aviso_o_error(proyecto_id, episodio["regla_id"])
        regla = self._regla_guardada_validada(
            fila,
            "Esa regla de aviso guardada no se entiende: no se "
            "puede reaplicar su recorte en el panel.")
        if regla["condicion"]["tipo"] == "fuente" \
                or episodio["tipo"] == "fuente":
            raise ValueError(
                "El aviso de fuente no se ve en el panel filtrado: "
                "se ve en el detalle de fuentes, con su última "
                "llegada y su cadencia declarada.")
        salida, perfil, personales = self._salida_para_aviso(
            proyecto_id, regla["salida_id"])
        # Periodo exacto [desde, hasta) para que la cifra vista
        # cuadre con la tarjeta aunque el panel mire por semanas.
        periodo_exacto = None
        clave = episodio.get("periodo_clave")
        granularidad = regla["ventana"]["granularidad"]
        temporal = perfil.get("temporal")
        if clave and temporal and granularidad != "total":
            try:
                if granularidad == "mes":
                    inicio = datetime.strptime(
                        str(clave), "%Y-%m").date()
                    fin = (inicio.replace(day=28)
                           + timedelta(days=4)).replace(day=1)
                elif granularidad == "ano":
                    inicio = datetime.strptime(
                        str(clave), "%Y").date()
                    fin = inicio.replace(year=inicio.year + 1)
                else:
                    inicio = datetime.strptime(
                        str(clave), "%Y-%m-%d").date()
                    fin = inicio + timedelta(
                        days=7 if granularidad == "semana" else 1)
                periodo_exacto = {
                    "columna": temporal,
                    "desde": inicio.isoformat(),
                    "hasta": fin.isoformat(),
                    "etiqueta": episodio.get("periodo_etiqueta"),
                }
            except ValueError:
                periodo_exacto = None
        # Enmascarado como en el centro: ningún valor
        # personal exacto en esta respuesta, ni en el filtro, ni
        # en el cruce, ni en el título si nombraba a la persona.
        recorte = deepcopy(regla.get("recorte") or {"filtros": []})
        valores_personales: list = []
        recortes = list(recorte.get("filtros") or [])
        if recorte.get("cruce"):
            recortes.append(recorte["cruce"])
        for filtro in recortes:
            if filtro.get("columna") in personales \
                    and filtro.get("valores") is not None:
                valores_personales.extend(filtro["valores"])
                filtro["valores"] = [VALOR_PERSONAL_OCULTO]
                filtro["personal_oculto"] = True
        titulo_cifra = regla.get("titulo_cifra")
        if titulo_cifra and valores_personales:
            titulo_cifra = tapar_valores_personales_en_texto(
                str(titulo_cifra), sorted(personales),
                valores_personales)
        return {
            "periodo_exacto": periodo_exacto,
            "episodio_id": episodio["id"],
            "regla_id": regla and fila["id"],
            "panel_id": regla.get("panel_id"),
            "pieza_id": regla.get("pieza_id"),
            "salida_id": regla["salida_id"],
            "salida_nombre": salida["nombre"],
            "titulo_cifra": titulo_cifra,
            "receta": regla.get("receta"),
            "recorte": recorte,
            "recorte_texto": texto_recorte(regla, personales)
            or "sin recorte",
            "granularidad": regla["ventana"]["granularidad"],
            "periodo_clave": episodio.get("periodo_clave"),
            "periodo": episodio.get("periodo_etiqueta"),
            "cifra_texto": (episodio.get("detalle") or {}).get(
                "cifra_texto"),
            "declaracion": (
                "Se reaplica en el panel el recorte fijo de la "
                "regla (" + (texto_recorte(regla, personales)
                             or "sin recorte")
                + ") y el periodo del aviso ("
                + str(episodio.get("periodo_etiqueta") or "total")
                + "), declarado en llano."
                + (" El recorte personal se aplica por dentro, "
                   "sin enseñar ni guardar el valor exacto."
                   if valores_personales else "")
                + " No se guarda como si lo hubieras puesto tú: "
                "deshacer devuelve tu vista anterior."),
        }

    @staticmethod
    def _payload_comprobacion_aviso(comprobacion: dict) -> dict:
        return {
            "regla_id": comprobacion["regla_id"],
            "comprobada_en": comprobacion["comprobada_en"].isoformat(),
            "resultado": comprobacion["resultado"],
            "motivo": comprobacion.get("motivo") or "",
            "detalle": comprobacion.get("detalle") or {},
        }

    def _guardar_comprobacion_aviso(
        self, proyecto_id: str, regla_id: str, ahora: datetime,
        resultado: str, motivo: str, detalle: dict,
    ) -> dict:
        detalle = dict(detalle or {})
        if resultado == "no_evaluable":
            # Nacimiento del no evaluable: se conserva
            # mientras siga sin poder comprobarse, para que
            # re-comprobar hoy no lo meta en el resumen de hoy ni
            # lo saque del tramo de ayer donde nació.
            anterior = next((
                c for c in
                self.repo.listar_comprobaciones_aviso_dashboard(
                    proyecto_id)
                if c["regla_id"] == regla_id), None)
            desde = None
            if anterior and anterior.get(
                    "resultado") == "no_evaluable":
                desde = (anterior.get("detalle") or {}).get(
                    "no_evaluable_desde")
            detalle["no_evaluable_desde"] = (
                desde or ahora.isoformat())
        comprobacion = {
            "regla_id": regla_id, "proyecto_id": proyecto_id,
            "comprobada_en": ahora, "resultado": resultado,
            "motivo": motivo, "detalle": detalle,
        }
        self.repo.guardar_comprobacion_aviso_dashboard(comprobacion)
        return self._payload_comprobacion_aviso(comprobacion)

    def _registrar_nacimiento_huerfanas(
        self, proyecto_id: str, ahora: datetime, momento: str,
        candidatas: list[tuple[str, str]],
    ) -> int:
        """Nacimiento de la huérfana también sin ejecutar.

        Borrar la salida en el lienzo sin ejecutar ya dejaba la
        regla activa corrupta y chip/centro la declaraban «sin
        poder comprobar» ese día, pero sin comprobación
        ``no_evaluable`` no tenía nacimiento guardado y no entraba
        en ningún tramo del resumen: el lector anunciaba 0
        habiendo una nacida en el tramo. Se guarda la
        comprobación en el momento en que nace o se declara por
        primera vez, sin ejecutar nada. Si ya consta
        ``no_evaluable`` no se escribe: arrastrar nodos guarda el
        lienzo y no debe re-fechar el nacimiento, y ejecutar o
        re-comprobar después lo conserva.
        """
        if not candidatas:
            return 0
        registradas = 0
        with self._cerrojo_avisos(proyecto_id):
            anteriores = {
                c["regla_id"]: c for c in
                self.repo.listar_comprobaciones_aviso_dashboard(
                    proyecto_id)}
            for regla_id, motivo in candidatas:
                anterior = anteriores.get(regla_id)
                if anterior and anterior.get(
                        "resultado") == "no_evaluable":
                    continue
                self._guardar_comprobacion_aviso(
                    proyecto_id, regla_id, ahora, "no_evaluable",
                    motivo, {"momento_evaluacion": momento})
                registradas += 1
        return registradas
