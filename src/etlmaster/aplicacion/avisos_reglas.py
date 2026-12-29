"""Reglas de aviso del Dashboard: crear y mantener.

La regla guarda su recorte congelado y su frase en lenguaje
de negocio; editarla no cambia en silencio lo vigilado.
"""

import contextlib
import uuid
from copy import deepcopy
from typing import Any

from etlmaster.dashboard.arranque_receta import agregacion_efectiva_receta, formato_efectivo_receta
from etlmaster.dashboard.avisos_reglas import (
    MAX_REGLAS_ACTIVAS_PROYECTO,
    RETENCION_HISTORICO_MESES,
    VALOR_PERSONAL_OCULTO,
    VERSION_REGLA,
    filtros_efectivos_recorte,
    frase_regla,
    nucleo_regla,
    texto_silencio,
    validar_regla,
)
from etlmaster.dashboard.exportacion import tapar_valores_personales_en_texto
from etlmaster.dashboard.paneles_definicion import validar_definicion

from .comun import _ErrorRegistroAviso


class _AvisosReglas:
    def _salida_para_aviso(
        self, proyecto_id: str, salida_id: str
    ) -> tuple[dict, dict, set[str]]:
        """(salida con filas guardadas, perfil, columnas personales)."""
        finales = self._salidas_finales_para_arranque(proyecto_id)
        salida = next((s for s in finales if s["id"] == salida_id), None)
        if salida is None:
            raise ValueError("Esa salida no existe en este proyecto.")
        perfil = self._perfil_de_salida(salida)
        # La marca confirmada manda tambien en la frase del aviso
        # Nombre raro marcado tapa, falso positivo
        # desmarcado con confirmación se puede nombrar.
        personales = self._columnas_personales_efectivas(
            proyecto_id,
            [str(c["nombre"]) for c in salida.get("columnas") or []])
        return salida, perfil, personales

    @staticmethod
    def _restaurar_personales_enmascarados(
        datos: dict, anterior: dict | None
    ) -> dict:
        """Editar desde el payload enmascarado no pierde el recorte.

        El payload nunca lleva el valor personal; si al editar
        vuelve el marcador, se conserva el valor guardado de ese
        filtro o entidad en vez de guardar el marcador como dato.
        """
        if not anterior or not isinstance(datos, dict):
            return datos
        datos = deepcopy(datos)
        filtros_ant = {
            f.get("columna"): f
            for f in (anterior.get("recorte") or {}).get("filtros") or []
            if isinstance(f, dict)}
        for filtro in (datos.get("recorte") or {}).get("filtros") or []:
            if isinstance(filtro, dict) and filtro.get("valores") == [
                    VALOR_PERSONAL_OCULTO]:
                guardado = filtros_ant.get(filtro.get("columna"))
                if guardado and guardado.get("valores") is not None:
                    filtro["valores"] = deepcopy(guardado["valores"])
        cruce = (datos.get("recorte") or {}).get("cruce")
        cruce_ant = (anterior.get("recorte") or {}).get("cruce") or {}
        if isinstance(cruce, dict) and cruce_ant.get("valores") is not None \
                and cruce.get("columna") == cruce_ant.get("columna") \
                and (cruce.get("valores") == [VALOR_PERSONAL_OCULTO]
                     or cruce.get("valor") == VALOR_PERSONAL_OCULTO):
            cruce["valores"] = deepcopy(cruce_ant["valores"])
            cruce.pop("valor", None)
        condicion = datos.get("condicion") or {}
        condicion_ant = anterior.get("condicion") or {}
        if isinstance(condicion, dict) and condicion.get(
                "entidad_valor") == VALOR_PERSONAL_OCULTO and condicion_ant.get(
                "entidad_valor") is not None:
            condicion["entidad_valor"] = condicion_ant["entidad_valor"]
        return datos

    def _preparar_regla_aviso(
        self, proyecto_id: str, datos: Any,
        anterior: dict | None = None, mirar: bool = False,
        origen_anterior: dict | None = None,
    ) -> tuple[dict, dict, dict, set[str]]:
        """Valida la regla contra la salida real y congela su recorte.

        El origen (panel/pieza) es procedencia, no la vigilancia
mirar la previa o la propuesta no exige que siga vivo,
        y guardar una regla huérfana que ya traía ese origen lo
        normaliza a sin panel/sin pieza en vez de bloquearla
. Un origen inventado nuevo al crear o al
        editar sí se rechaza en llano.
        """
        if isinstance(datos, dict):
            datos = self._restaurar_personales_enmascarados(datos, anterior)
        regla = validar_regla(datos)
        origen_anterior = origen_anterior or {}
        if regla["panel_id"] == "por-defecto" or str(
                regla["panel_id"] or "").startswith(
                "blanco-sin-guardar-"):
            # Panel de arranque o en blanco aún sin guardar: es
            # origen conocido de esta casa, no inventado.
            # El editor guarda antes el panel y manda su id real;
            # si llega el virtual, la regla nace sin panel en vez de
            # fallar el primer aviso de quien acaba de entrar.
            regla["panel_id"] = None
            regla["pieza_id"] = None
        if regla["panel_id"]:
            panel = self.repo.obtener_panel_dashboard(regla["panel_id"])
            if panel is None or panel["proyecto_id"] != proyecto_id:
                if mirar or origen_anterior.get("panel_id") == regla["panel_id"]:
                    regla["panel_id"] = None
                    regla["pieza_id"] = None
                else:
                    raise ValueError(
                        "Ese panel no existe en este proyecto.")
            elif regla["pieza_id"]:
                definicion = validar_definicion(panel["definicion"])
                ids = {p["id"] for p in definicion["piezas"]}
                ids |= {f["id"] for f in definicion.get("filtros") or []}
                if regla["pieza_id"] not in ids:
                    if mirar or origen_anterior.get(
                            "pieza_id") == regla["pieza_id"]:
                        regla["pieza_id"] = None
                    else:
                        raise ValueError(
                            "Esa pieza ya no está en el panel de origen: "
                            "elige la cifra desde una pieza que exista o "
                            "crea el aviso sin pieza de origen.")
        if not regla["panel_id"]:
            # Sin panel no hay pieza de origen que declarar.
            regla["pieza_id"] = None
        salida, perfil, personales = self._salida_para_aviso(
            proyecto_id, regla["salida_id"])
        if regla.get("titulo_cifra") and personales:
            # El título es texto libre: si nombra a una persona de
            # la salida, se tapa antes de guardar o enseñar la
            # frase, también en la vista previa.
            valores = {
                str(fila[columna])
                for fila in salida.get("filas") or []
                for columna in personales
                if fila.get(columna) is not None}
            regla["titulo_cifra"] = tapar_valores_personales_en_texto(
                str(regla["titulo_cifra"]), sorted(personales), valores)
        columnas = {str(c["nombre"]): str(c["tipo"])
                    for c in salida.get("columnas") or []}
        receta = regla.get("receta") or {}
        medida = receta.get("medida")
        if medida and medida not in columnas:
            raise ValueError(
                f"La medida «{medida}» no está en la salida "
                f"«{salida['nombre']}»: elige una cifra que exista.")
        if receta.get("columna") and receta["columna"] not in columnas:
            raise ValueError(
                f"La columna «{receta['columna']}» no está en la "
                f"salida «{salida['nombre']}»: elige una que exista.")
        if medida and columnas.get(medida) not in (
                "numero", "entero", "porcentaje", "duracion",
                "horas_decimales", "minutos"):
            raise ValueError(
                f"«{medida}» no es una cifra que se pueda sumar o "
                "promediar en esta salida: elige una medida numérica "
                "para el aviso.")
        for filtro in filtros_efectivos_recorte(regla):
            if filtro["columna"] not in columnas:
                raise ValueError(
                    f"El recorte filtra por «{filtro['columna']}», que "
                    f"no está en la salida «{salida['nombre']}».")
            if filtro.get("desde") is not None or filtro.get("hasta") is not None:
                if columnas[filtro["columna"]] not in (
                        "numero", "entero", "porcentaje", "duracion",
                        "horas_decimales", "minutos"):
                    raise ValueError(
                        f"El recorte por rango necesita una columna "
                        f"numérica y «{filtro['columna']}» no lo es.")
        granularidad = regla["ventana"]["granularidad"]
        hay_temporal = bool(
            perfil.get("temporal") or perfil.get("temporal_rota")
            or any(tipo in ("fecha", "fecha_hora")
                   for tipo in columnas.values()))
        if granularidad != "total" and not hay_temporal:
            raise ValueError(
                "Esta salida no tiene columna de fecha: solo se puede "
                "vigilar la cifra total, sin periodos ni seguidos. Se "
                "declara así y no se inventa un periodo.")
        condicion = regla["condicion"]
        if condicion["tipo"] == "ausencia" and condicion[
                "columna_entidad"] not in columnas:
            raise ValueError(
                f"La columna de entidad «{condicion['columna_entidad']}» "
                f"no está en la salida «{salida['nombre']}».")
        if condicion["tipo"] == "fuente":
            con_cadencia = [
                f for f in salida.get("fuentes_alimentadoras") or []
                if f.get("cadencia_dias")]
            if not con_cadencia:
                raise ValueError(
                    "Ninguna fuente de esta salida tiene cadencia "
                    "declarada: sin cadencia no se inventa que va "
                    "tarde. Declara primero cada cuánto esperas datos "
                    "nuevos en el detalle de fuentes.")
            pedidas = condicion.get("fuentes") or []
            nombres = [str(f["nombre"]) for f in con_cadencia]
            if pedidas and not set(pedidas) <= set(nombres):
                raise ValueError(
                    "Alguna fuente pedida no alimenta esta salida con "
                    "cadencia declarada: elige entre las que sí.")
            condicion["fuentes"] = pedidas or nombres
        if receta:
            # Agregación y formato efectivos congelados: la frase dice
            # la cifra tal como el panel la calcula y la enseña.
            medida_efectiva = medida or perfil.get("medida_principal") \
                or perfil.get("medida_media")
            if receta["rol"] in (
                    "indicador_medida", "indicador_media",
                    "indicador_maximo") and not medida and medida_efectiva:
                receta["medida"] = medida_efectiva
                medida = medida_efectiva
            agregacion = agregacion_efectiva_receta(perfil, medida, receta)
            if receta["rol"] == "indicador_registros":
                agregacion = "conteo"
            receta["agregacion"] = agregacion
            receta["formato"] = formato_efectivo_receta(
                perfil, medida, receta, agregacion)
            regla = validar_regla(regla)
        return regla, salida, perfil, personales

    @staticmethod
    def _frase_regla_segura(
        regla: dict, personales: set[str] | None = None,
        nombre_salida: str | None = None,
    ) -> str:
        """Frase llana sin filtrar valores personales.

        Única vía para enseñar la frase fuera del payload: error de
        duplicada, vista previa y frase anterior al editar dicen lo
        mismo que la lista, con el recorte personal oculto y el
        título tapado si nombraba a la persona del recorte.
        """
        personales = personales or set()
        valores: list = []
        recortes = list((regla.get("recorte") or {}).get("filtros") or [])
        if (regla.get("recorte") or {}).get("cruce"):
            recortes.append(regla["recorte"]["cruce"])
        for filtro in recortes:
            if filtro.get("columna") in personales and filtro.get("valores"):
                valores.extend(filtro["valores"])
        condicion = regla.get("condicion") or {}
        if condicion.get("tipo") == "ausencia" and condicion.get(
                "entidad_valor") is not None and condicion.get(
                "columna_entidad") in personales:
            valores.append(condicion["entidad_valor"])
        frase = frase_regla(regla, personales, nombre_salida)
        if valores:
            frase = tapar_valores_personales_en_texto(
                frase, sorted(personales), valores)
        return frase

    @staticmethod
    def _regla_guardada_validada(fila: dict, mensaje: str) -> dict:
        """Regla guardada entera: documento y columnas mandan juntos.

        Estado, urgencia, panel y versión viven en columna; si una
        columna dice algo que no se entiende («rota»), la regla es
        corrupta en todas las vías —previa, editar, pausar,
        duplicada—, no solo en el listado: no se mira ni se revive
        como si estuviera bien.
        """
        if fila.get("corrupta") or not isinstance(fila.get("regla"), dict) \
                or fila.get("version_esquema") not in (None, VERSION_REGLA):
            raise ValueError(mensaje)
        regla = deepcopy(fila["regla"])
        regla["panel_id"] = fila.get("panel_id")
        regla["estado"] = fila.get("estado") or regla.get("estado")
        regla["urgencia"] = fila.get("urgencia") or regla.get("urgencia")
        try:
            return validar_regla(regla)
        except ValueError:
            raise ValueError(mensaje) from None

    def _payload_regla_aviso(
        self, fila: dict, personales: set[str] | None = None,
        nombre_salida: str | None = None,
        motivo_no_vigilable: str | None = None,
    ) -> dict:
        """Regla lista para enseñar: frase llana y personales fuera."""
        if fila.get("corrupta") or not isinstance(fila.get("regla"), dict) \
                or fila.get("version_esquema") not in (None, VERSION_REGLA):
            return {
                "id": fila["id"],
                "proyecto_id": fila["proyecto_id"],
                "corrupta": True,
                "estado": fila.get("estado"),
                # La urgencia de columna se conserva aunque la
                # regla ya no se pueda vigilar: una urgente
                # huérfana impide decir «nada urgente».
                "urgencia": (fila.get("urgencia")
                             if fila.get("urgencia") in (
                                 "urgente", "menor") else None),
                "aviso": (
                    "Esta regla de aviso guardada no se entiende (puede "
                    "venir de una versión que esta copia no sabe "
                    "vigilar): no se vigila como si estuviera bien y "
                    "el resto de reglas y el panel siguen vivos. "
                    "Puedes borrarla."),
                "creada_en": fila["creada_en"].isoformat(),
                "actualizada_en": fila["actualizada_en"].isoformat(),
            }
        regla = deepcopy(fila["regla"])
        # La columna manda en panel/estado/urgencia: borrar el panel
        # deja panel_id a nulo y la regla se declara sin origen.
        regla["panel_id"] = fila.get("panel_id")
        regla["estado"] = fila.get("estado") or regla.get("estado")
        regla["urgencia"] = fila.get("urgencia") or regla.get("urgencia")
        try:
            regla = validar_regla(regla)
        except ValueError as error:
            return {
                "id": fila["id"],
                "proyecto_id": fila["proyecto_id"],
                "corrupta": True,
                "estado": fila.get("estado"),
                # La urgencia de columna se conserva aunque la
                # regla ya no se pueda vigilar: una urgente
                # huérfana impide decir «nada urgente».
                "urgencia": (fila.get("urgencia")
                             if fila.get("urgencia") in (
                                 "urgente", "menor") else None),
                "aviso": (
                    "Esta regla de aviso guardada no se entiende: "
                    f"{error} No se vigila como si estuviera bien y el "
                    "resto sigue vivo. Puedes borrarla."),
                "creada_en": fila["creada_en"].isoformat(),
                "actualizada_en": fila["actualizada_en"].isoformat(),
            }
        if motivo_no_vigilable:
            # Salida o medida que ya no existe: se lista como aviso
            # en su hueco con el motivo, no como regla sana con su
            # frase.
            return {
                "id": fila["id"],
                "proyecto_id": fila["proyecto_id"],
                "corrupta": True,
                "estado": fila.get("estado"),
                # La urgencia de columna se conserva aunque la
                # regla ya no se pueda vigilar: una urgente
                # huérfana impide decir «nada urgente».
                "urgencia": (fila.get("urgencia")
                             if fila.get("urgencia") in (
                                 "urgente", "menor") else None),
                "aviso": (
                    motivo_no_vigilable
                    + " No se vigila como si estuviera bien y el "
                    "resto de reglas y el panel siguen vivos. "
                    "Puedes borrarla."),
                "creada_en": fila["creada_en"].isoformat(),
                "actualizada_en": fila["actualizada_en"].isoformat(),
            }
        # Origen declarado con el panel real: pieza borrada (o
        # panel que ya no está) se declara sin pieza/sin panel y
        # la regla sigue vigilando su recorte fijo; la
        # pieza muerta no se enseña como si siguiera ahí.
        if regla["panel_id"]:
            panel = self.repo.obtener_panel_dashboard(regla["panel_id"])
            if panel is None or panel["proyecto_id"] != fila["proyecto_id"]:
                regla["panel_id"] = None
                regla["pieza_id"] = None
            else:
                try:
                    definicion = validar_definicion(panel["definicion"])
                except ValueError:
                    definicion = {"piezas": [], "filtros": []}
                ids = {pieza["id"] for pieza in definicion["piezas"]}
                ids |= {f["id"] for f in definicion.get("filtros") or []}
                if regla["pieza_id"] and regla["pieza_id"] not in ids:
                    regla["pieza_id"] = None
                cruce = regla["recorte"].get("cruce") or {}
                if cruce.get("pieza_id") and cruce["pieza_id"] not in ids:
                    cruce.pop("pieza_id", None)
        else:
            regla["pieza_id"] = None
        if personales is None:
            personales = set()
        valores_personales: list[Any] = []
        recortes = list(regla["recorte"]["filtros"])
        if regla["recorte"].get("cruce"):
            recortes.append(regla["recorte"]["cruce"])
        for filtro in recortes:
            if filtro["columna"] in personales and filtro.get("valores"):
                valores_personales.extend(filtro["valores"])
                filtro["valores"] = [VALOR_PERSONAL_OCULTO]
        condicion = regla["condicion"]
        if condicion["tipo"] == "ausencia" and condicion.get(
                "entidad_valor") is not None and condicion[
                "columna_entidad"] in personales:
            valores_personales.append(condicion["entidad_valor"])
            condicion["entidad_valor"] = VALOR_PERSONAL_OCULTO
        frase = frase_regla(regla, personales, nombre_salida)
        if valores_personales:
            frase = tapar_valores_personales_en_texto(
                frase, sorted(personales), valores_personales)
            if regla.get("titulo_cifra"):
                regla["titulo_cifra"] = tapar_valores_personales_en_texto(
                    str(regla["titulo_cifra"]), sorted(personales),
                    valores_personales)
        sin_panel = not regla["panel_id"]
        sin_pieza = not regla["pieza_id"]
        return {
            "id": fila["id"],
            "proyecto_id": fila["proyecto_id"],
            "corrupta": False,
            "regla": regla,
            "frase": frase,
            "estado": regla["estado"],
            "urgencia": regla["urgencia"],
            "silencio": regla.get("silencio"),
            # El silencio que ordena el chip es del proyecto
            # y es la misma verdad en editor y centro, también en
            # la fila de la regla: declarar aquí el guardado en la
            # regla al crearla dejaba dos verdades en la misma
            # pantalla tras cambiar el del proyecto.
            # El guardado en la regla sigue en "silencio".
            "silencio_declarado": texto_silencio(
                self._silencio_proyecto(fila["proyecto_id"])["silencio"]),
            **self._silencio_proyecto_payload(fila["proyecto_id"]),
            "urgencia_declarada": (
                "Urgente: subirá al aviso aunque sea hora de silencio."
                if regla["urgencia"] == "urgente" else
                "Menor: irá al resumen de lo menor."
                + ("" if regla.get("urgencia_elegida") else
                   " Es la propuesta por defecto; puedes marcarla urgente.")),
            "origen": {
                "panel_id": regla["panel_id"],
                "pieza_id": regla["pieza_id"],
                "sin_panel_de_origen": sin_panel,
                "sin_pieza_de_origen": sin_pieza,
                "declaracion": (
                    "Sin panel de origen: sigue vigilando su cifra con "
                    "el recorte fijo que se declaró al crearla."
                    if sin_panel else
                    "Sin pieza de origen: sigue vigilando su cifra con "
                    "el recorte fijo que se declaró al crearla."
                    if sin_pieza else
                    "Nació de una pieza de un panel; su recorte quedó "
                    "fijo al crearla y mirar el panel de otra forma no "
                    "lo cambia."),
            },
            "creada_en": fila["creada_en"].isoformat(),
            "actualizada_en": fila["actualizada_en"].isoformat(),
        }

    @staticmethod
    def _motivo_no_vigilable(fila: dict, salidas: dict) -> str | None:
        """Por qué una regla guardada ya no se puede vigilar.

        La salida que vigilaba ya no existe en el proyecto, o la
        medida/columna de su cifra, de su recorte o de su entidad
        ya no está en esa salida: listarla sana con su frase sería
        fingir una vigilancia que no puede ocurrir.
        """
        documento = fila.get("regla")
        if not isinstance(documento, dict):
            return None  # corrupta por documento: ya se lista así
        salida = salidas.get(fila.get("salida_id"))
        if salida is None:
            return (
                "Esta regla de aviso vigilaba una salida que ya no "
                "existe en este proyecto: no se puede vigilar su "
                "cifra.")
        if documento.get("salida_id") != fila.get("salida_id"):
            return (
                "Esta regla de aviso guardada no se entiende: la "
                "salida que dice vigilar no es la que tiene guardada.")
        columnas = {c.nombre for c in salida.esquema}
        receta = documento.get("receta")
        if isinstance(receta, dict):
            for clave, que in (("medida", "La medida"),
                               ("columna", "La columna de la cifra")):
                nombre = receta.get(clave)
                if isinstance(nombre, str) and nombre not in columnas:
                    return (
                        f"{que} «{nombre}» que vigilaba este aviso ya "
                        f"no está en la salida «{salida.nombre}»: no "
                        "se puede vigilar su cifra.")
        recorte = documento.get("recorte")
        if isinstance(recorte, dict):
            filtros = list(recorte.get("filtros") or [])
            if isinstance(recorte.get("cruce"), dict):
                filtros.append(recorte["cruce"])
            for filtro in filtros:
                if isinstance(filtro, dict) and isinstance(
                        filtro.get("columna"), str) and filtro[
                        "columna"] not in columnas:
                    return (
                        "El recorte de este aviso filtra por "
                        f"«{filtro['columna']}», que ya no está en la "
                        f"salida «{salida.nombre}»: no se puede "
                        "vigilar su cifra.")
        condicion = documento.get("condicion")
        if isinstance(condicion, dict) and isinstance(
                condicion.get("columna_entidad"), str) and condicion[
                "columna_entidad"] not in columnas:
            return (
                "La columna de entidad "
                f"«{condicion['columna_entidad']}» de este aviso ya "
                f"no está en la salida «{salida.nombre}»: no se "
                "puede vigilar su cifra.")
        return None

    def _comprobar_regla_vigilable(
        self, proyecto_id: str, fila: dict,
    ) -> None:
        """Editar o pausar/reactivar no revive una no vigilable."""
        salidas = {
            s.id: s for s in self.repo.listar_salidas(proyecto_id)}
        motivo = self._motivo_no_vigilable(fila, salidas)
        if motivo:
            raise ValueError(motivo + " Bórrala y crea una nueva.")

    def _contexto_personales_reglas(
        self, proyecto_id: str, filas: list[dict]
    ) -> dict[str, tuple[set[str], str | None, str | None]]:
        """Personales y motivo de no vigilable por regla guardada."""
        contexto: dict[str, tuple[set[str], str | None, str | None]] = {}
        salidas = {
            s.id: s for s in self.repo.listar_salidas(proyecto_id)}
        for fila in filas:
            salida = salidas.get(fila.get("salida_id"))
            if salida is None:
                personales: set[str] = set()
            else:
                nombres = [c.nombre for c in salida.esquema]
                personales = self._columnas_personales_efectivas(
                    proyecto_id, nombres)
            contexto[fila["id"]] = (
                personales, None,
                self._motivo_no_vigilable(fila, salidas))
        return contexto

    def listar_reglas_aviso(self, proyecto_id: str) -> list[dict]:
        """Reglas de aviso del proyecto con su frase; corrupta en su hueco."""
        self._proyecto_o_error(proyecto_id)
        filas = self.repo.listar_reglas_aviso_dashboard(proyecto_id)
        contexto = self._contexto_personales_reglas(proyecto_id, filas)
        comprobaciones = {
            c["regla_id"]: self._payload_comprobacion_aviso(c)
            for c in self.repo.listar_comprobaciones_aviso_dashboard(
                proyecto_id)}
        abiertos = {
            e["regla_id"]
            for e in self.repo.listar_episodios_aviso_dashboard(proyecto_id)
            if e["estado"] == "abierto"}
        payloads = []
        for fila in filas:
            payload = self._payload_regla_aviso(
                fila, *contexto.get(fila["id"], (set(), None, None)))
            payload["ultima_comprobacion"] = comprobaciones.get(fila["id"])
            # «Pasando ahora» es el episodio abierto, no una
            # cuenta nueva del editor.
            payload["pasando_ahora"] = fila["id"] in abiertos
            payloads.append(payload)
        return payloads

    def _regla_aviso_o_error(self, proyecto_id: str, regla_id: str) -> dict:
        self._proyecto_o_error(proyecto_id)
        fila = self.repo.obtener_regla_aviso_dashboard(regla_id)
        if fila is None or fila["proyecto_id"] != proyecto_id:
            raise ValueError("Esa regla de aviso no existe en este proyecto.")
        return fila

    def obtener_regla_aviso(self, proyecto_id: str, regla_id: str) -> dict:
        """Una regla de aviso con su frase, sin valores personales."""
        fila = self._regla_aviso_o_error(proyecto_id, regla_id)
        contexto = self._contexto_personales_reglas(proyecto_id, [fila])
        payload = self._payload_regla_aviso(
            fila, *contexto.get(fila["id"], (set(), None, None)))
        comprobaciones = {
            c["regla_id"]: self._payload_comprobacion_aviso(c)
            for c in self.repo.listar_comprobaciones_aviso_dashboard(
                proyecto_id)}
        payload["ultima_comprobacion"] = comprobaciones.get(regla_id)
        payload["pasando_ahora"] = any(
            e["estado"] == "abierto"
            for e in self.repo.listar_episodios_aviso_dashboard(
                proyecto_id, regla_id))
        return payload

    def _comprobar_duplicada_y_limite(
        self, proyecto_id: str, regla: dict,
        confirmar_duplicada: bool, excluir_id: str | None = None,
        personales: set[str] | None = None,
    ) -> None:
        filas = self.repo.listar_reglas_aviso_dashboard(proyecto_id)
        nucleo = nucleo_regla(regla)
        for fila in filas:
            if fila["id"] == excluir_id:
                continue
            try:
                existente = self._regla_guardada_validada(
                    fila, "corrupta")
            except ValueError:
                continue
            if nucleo_regla(existente) == nucleo and not confirmar_duplicada:
                raise ValueError(
                    "Ya existe un aviso igual: «"
                    + self._frase_regla_segura(existente, personales)
                    + "» No se ha creado una gemela. Cambia la cifra o "
                    "abre el aviso que ya existe para ajustarlo.")
        if regla["estado"] == "activa":
            activas = sum(
                1 for fila in filas
                if fila.get("estado") == "activa"
                and fila["id"] != excluir_id)
            if activas >= MAX_REGLAS_ACTIVAS_PROYECTO:
                raise ValueError(
                    f"Este proyecto ya tiene {MAX_REGLAS_ACTIVAS_PROYECTO} "
                    "avisos activos, el máximo declarado: pausa o borra "
                    "alguno antes de activar otro. No se ha guardado nada.")

    def crear_regla_aviso(
        self, proyecto_id: str, datos: dict,
        confirmar_duplicada: bool = False,
    ) -> dict:
        """Crea la regla con su recorte fijo y la comprueba al crear.

        Momento perezoso: si con los datos de hoy ya está
        pasando, el episodio se abre ahora con su fecha real; si
        no, la comprobación queda fechada como «mirado, no pasa».
        """
        self._proyecto_o_error(proyecto_id)
        regla, salida, _perfil, personales = self._preparar_regla_aviso(
            proyecto_id, datos)
        self._comprobar_duplicada_y_limite(
            proyecto_id, regla, confirmar_duplicada, personales=personales)
        ahora = self._ahora()
        fila = {
            "id": uuid.uuid4().hex,
            "proyecto_id": proyecto_id,
            "panel_id": regla["panel_id"],
            "salida_id": regla["salida_id"],
            "estado": regla["estado"],
            "urgencia": regla["urgencia"],
            "regla": regla,
            "version_esquema": VERSION_REGLA,
            "creada_en": ahora,
            "actualizada_en": ahora,
            "orden": 0,
        }
        self.repo.guardar_regla_aviso_dashboard(fila)
        try:
            self._registrar_evento_aviso(
                proyecto_id, "regla_creada",
                "Aviso creado: «"
                + self._frase_regla_segura(
                    regla, personales, salida["nombre"])
                + "» Se comprobará cuando lleguen datos nuevos "
                "o al entrar; con ETLMaster cerrado no avisa.",
                fecha=ahora, regla_id=fila["id"],
                detalle={
                    "frase": self._frase_regla_segura(
                        regla, personales, salida["nombre"]),
                    "urgencia": regla["urgencia"],
                    "estado": regla["estado"],
                })
        except _ErrorRegistroAviso:
            # Sin registro no se finge creada: se retira
            # la regla recién guardada y se dice en llano.
            with contextlib.suppress(Exception):
                self.repo.borrar_regla_aviso_dashboard(fila["id"])
            raise
        if isinstance(datos, dict) and "silencio" in datos:
            # El editor recoge el silencio del proyecto:
            # guardarlo con la regla lo deja como verdad única
            # para editor y centro. Sin decirlo, no se toca.
            self.repo.guardar_preferencia_aviso_dashboard(
                proyecto_id, regla.get("silencio"), ahora)
        guardada = self.repo.obtener_regla_aviso_dashboard(fila["id"])
        payload = self._payload_regla_aviso(
            guardada, personales, salida["nombre"])
        evaluacion = self.evaluar_avisos_dashboard(
            proyecto_id, "al crear el aviso", regla_id=fila["id"])
        payload["evaluacion"] = evaluacion
        comprobacion = (evaluacion["comprobaciones"] or [{}])[0]
        resultado = comprobacion.get("resultado")
        if resultado == "pasa":
            veredicto = "creado: con los datos de hoy ya está pasando"
        elif resultado == "no_pasa":
            veredicto = "creado: hoy no pasa"
        elif resultado == "pausada":
            veredicto = "creado pausado: no se comprueba hasta reactivarlo"
        else:
            veredicto = (
                "creado, pero hoy no se ha podido comprobar: "
                + str(comprobacion.get("motivo") or ""))
        payload["declaracion"] = (
            f"Aviso {veredicto}. Recorte fijo declarado en su frase. "
            "Se comprobará cuando lleguen datos nuevos o al entrar; "
            "con ETLMaster cerrado no avisa.")
        payload["ultima_comprobacion"] = comprobacion or None
        payload["pasando_ahora"] = resultado == "pasa"
        return payload

    def editar_regla_aviso(
        self, proyecto_id: str, regla_id: str, datos: dict,
        confirmar_duplicada: bool = False,
    ) -> dict:
        """Edita conservando el identificador y declarando el cambio."""
        fila = self._regla_aviso_o_error(proyecto_id, regla_id)
        anterior = self._regla_guardada_validada(
            fila,
            "Esa regla de aviso guardada no se entiende y no se "
            "puede editar: bórrala y crea una nueva.")
        self._comprobar_regla_vigilable(proyecto_id, fila)
        documento = fila["regla"] if isinstance(fila.get("regla"), dict) else {}
        regla, salida, _perfil, personales = self._preparar_regla_aviso(
            proyecto_id, datos, anterior=anterior,
            origen_anterior={
                "panel_id": documento.get("panel_id"),
                "pieza_id": documento.get("pieza_id")})
        if not (isinstance(datos, dict) and datos.get("estado") is not None):
            # Editar sin decir estado conserva el que la regla ya
            # tenía: ajustar una pausada no la reactiva en silencio
            # El estado dicho expresamente se respeta
            # y se declara abajo.
            regla["estado"] = anterior["estado"]
        self._comprobar_duplicada_y_limite(
            proyecto_id, regla, confirmar_duplicada, excluir_id=regla_id,
            personales=personales)
        frase_anterior = self._frase_regla_segura(
            anterior, personales, salida["nombre"])
        fila_actualizada = {
            **fila,
            "panel_id": regla["panel_id"],
            "salida_id": regla["salida_id"],
            "estado": regla["estado"],
            "urgencia": regla["urgencia"],
            "regla": regla,
            "actualizada_en": self._ahora(),
        }
        self.repo.guardar_regla_aviso_dashboard(fila_actualizada)
        try:
            self._registrar_evento_aviso(
                proyecto_id, "regla_ajustada",
                "Aviso ajustado: antes «" + frase_anterior
                + "» ahora «"
                + self._frase_regla_segura(
                    regla, personales, salida["nombre"])
                + "» La frase de los episodios pasados no se "
                "reescribe.",
                regla_id=regla_id,
                detalle={
                    "frase_antes": frase_anterior,
                    "frase_despues": self._frase_regla_segura(
                        regla, personales, salida["nombre"]),
                    "umbral_antes": (
                        anterior["condicion"].get("umbral")
                        if isinstance(anterior.get("condicion"), dict)
                        else None),
                    "umbral_despues": regla["condicion"].get("umbral"),
                    "estado_antes": anterior["estado"],
                    "estado_despues": regla["estado"],
                })
        except _ErrorRegistroAviso:
            with contextlib.suppress(Exception):
                self.repo.guardar_regla_aviso_dashboard(fila)
            raise
        if isinstance(datos, dict) and "silencio" in datos:
            self.repo.guardar_preferencia_aviso_dashboard(
                proyecto_id, regla.get("silencio"), self._ahora())
        guardada = self.repo.obtener_regla_aviso_dashboard(regla_id)
        payload = self._payload_regla_aviso(
            guardada, personales, salida["nombre"])
        payload["frase_anterior"] = frase_anterior
        cambio = (
            "Sin cambio en la frase del aviso."
            if frase_anterior == payload["frase"] else
            f"Antes: «{frase_anterior}» Ahora: «{payload['frase']}»")
        if anterior["estado"] == "pausada" and regla["estado"] == "activa":
            cambio += (
                " Estaba pausada y queda reactivada: se comprobará "
                "cuando lleguen datos nuevos o al entrar.")
        elif anterior["estado"] == "activa" and regla["estado"] == "pausada":
            cambio += (
                " Queda pausada: no se comprobará hasta reactivarla.")
        elif regla["estado"] == "pausada":
            cambio += (
                " Sigue pausada: editarla no la reactiva y no se "
                "comprobará hasta reactivarla.")
        evaluacion = self.evaluar_avisos_dashboard(
            proyecto_id, "al ajustar el aviso", regla_id=regla_id,
            sin_histeresis=nucleo_regla(anterior) != nucleo_regla(regla))
        payload["evaluacion"] = evaluacion
        comprobacion = (evaluacion["comprobaciones"] or [{}])[0]
        payload["ultima_comprobacion"] = comprobacion or None
        if regla["estado"] == "activa":
            cambio += " Comprobado al ajustar: " + str(
                comprobacion.get("motivo") or "")
        payload["cambio_declarado"] = cambio
        payload["pasando_ahora"] = any(
            e["estado"] == "abierto"
            for e in self.repo.listar_episodios_aviso_dashboard(
                proyecto_id, regla_id))
        return payload

    def cambiar_estado_regla_aviso(
        self, proyecto_id: str, regla_id: str, estado: str
    ) -> dict:
        """Pausa o reactiva; reactivar comprueba al momento."""
        if estado not in ("activa", "pausada"):
            raise ValueError("El estado del aviso tiene que ser activa o pausada.")
        fila = self._regla_aviso_o_error(proyecto_id, regla_id)
        regla = self._regla_guardada_validada(
            fila,
            "Esa regla de aviso guardada no se entiende: bórrala "
            "y crea una nueva.")
        self._comprobar_regla_vigilable(proyecto_id, fila)
        if not regla["panel_id"]:
            regla["pieza_id"] = None
        regla["estado"] = estado
        if estado == "activa":
            self._comprobar_duplicada_y_limite(
                proyecto_id, regla, True, excluir_id=regla_id)
        estado_anterior = fila.get("estado") or regla["estado"]
        fila_anterior = deepcopy(fila)
        fila = {**fila, "estado": estado, "regla": regla,
                "actualizada_en": self._ahora()}
        self.repo.guardar_regla_aviso_dashboard(fila)
        if estado != estado_anterior:
            personales_estado = self._contexto_personales_reglas(
                proyecto_id, [fila]).get(
                    regla_id, (set(), None, None))[0]
            frase_estado = self._frase_regla_segura(
                regla, personales_estado)
            try:
                self._registrar_evento_aviso(
                    proyecto_id,
                    "regla_pausada" if estado == "pausada"
                    else "regla_reactivada",
                    ("Aviso pausado: «" if estado == "pausada"
                     else "Aviso reactivado: «")
                    + frase_estado
                    + ("» No se comprobará hasta reactivarlo."
                       if estado == "pausada" else
                       "» Se comprueba al momento."),
                    regla_id=regla_id,
                    detalle={"estado_antes": estado_anterior,
                             "estado_despues": estado,
                             "frase": frase_estado})
            except _ErrorRegistroAviso:
                with contextlib.suppress(Exception):
                    self.repo.guardar_regla_aviso_dashboard(
                        fila_anterior)
                raise
        if estado == "pausada":
            abiertos = [
                e for e in self.repo.listar_episodios_aviso_dashboard(
                    proyecto_id, regla_id)
                if e["estado"] == "abierto"]
            payload = self.obtener_regla_aviso(proyecto_id, regla_id)
            payload["declaracion"] = (
                "Aviso pausado: no se comprobará hasta reactivarlo."
                + (" El aviso abierto queda declarado pausado, sin "
                   "resolverse en silencio."
                   if abiertos else ""))
            return payload
        evaluacion = self.evaluar_avisos_dashboard(
            proyecto_id, "al reactivar el aviso", regla_id=regla_id)
        payload = self.obtener_regla_aviso(proyecto_id, regla_id)
        payload["evaluacion"] = evaluacion
        comprobacion = (evaluacion["comprobaciones"] or [{}])[0]
        payload["declaracion"] = (
            "Aviso reactivado y comprobado al momento: "
            + str(comprobacion.get("motivo") or "")
            + " Se seguirá comprobando cuando lleguen datos nuevos "
            "o al entrar; con ETLMaster cerrado no avisa.")
        return payload

    def borrar_regla_aviso(
        self, proyecto_id: str, regla_id: str, confirmar: bool = False
    ) -> dict:
        """Borra solo con confirmación; no borra reglas vecinas."""
        fila = self._regla_aviso_o_error(proyecto_id, regla_id)
        if not confirmar:
            raise ValueError(
                "Borrar un aviso pide confirmación expresa: confirma "
                "para borrar solo esta regla; las demás no se tocan.")
        payload = self.obtener_regla_aviso(proyecto_id, regla_id)
        episodios = self.repo.listar_episodios_aviso_dashboard(
            proyecto_id, regla_id)
        comprobaciones = [
            c for c in self.repo.listar_comprobaciones_aviso_dashboard(
                proyecto_id) if c["regla_id"] == regla_id]
        # Deshacer inmediato: la regla entera
        # con sus episodios y su última comprobación queda en
        # memoria del servicio, sin viajar al cliente (su recorte
        # puede ser personal), para que deshacer deje chip,
        # centro y episodio como estaban: mismo episodio visto o
        # pospuesto y mismo «desde cuándo», no uno nuevo sin ver.
        # Solo se guarda el último borrado de cada proyecto.
        token = uuid.uuid4().hex
        self._avisos_borrados_deshacer = {
            clave: valor
            for clave, valor in self._avisos_borrados_deshacer.items()
            if valor["proyecto_id"] != proyecto_id}
        self._avisos_borrados_deshacer[token] = {
            "proyecto_id": proyecto_id,
            "fila": deepcopy(fila),
            "episodios": deepcopy(episodios),
            "comprobaciones": deepcopy(comprobaciones),
            "frase": payload.get("frase"),
        }
        self.repo.borrar_regla_aviso_dashboard(regla_id)
        # La historia queda declarada como de regla borrada
        # Los episodios se van con la regla, pero sus
        # eventos con la frase y la cifra de entonces quedan en
        # el histórico hasta la purga de retención. Si el registro
        # falla, el borrado no se da por hecho: la regla
        # vuelve entera desde la foto de deshacer.
        try:
            self._registrar_evento_aviso(
                proyecto_id, "regla_borrada",
                "Aviso borrado: «"
                + str(payload.get("frase") or "un aviso vigilado")
                + f"» Se borró con sus {len(episodios)} episodios; "
                "su historia queda en el histórico declarada como "
                "de regla borrada hasta la purga de "
                f"{RETENCION_HISTORICO_MESES} meses. Las demás "
                "reglas no se han tocado.",
                regla_id=regla_id,
                detalle={"frase": payload.get("frase"),
                         "episodios_borrados": len(episodios)})
        except _ErrorRegistroAviso:
            self._avisos_borrados_deshacer.pop(token, None)
            with contextlib.suppress(Exception):
                self.repo.guardar_regla_aviso_dashboard(
                    deepcopy(fila))
                for episodio in episodios:
                    self.repo.guardar_episodio_aviso_dashboard(
                        deepcopy(episodio))
                for comprobacion in comprobaciones:
                    self.repo.guardar_comprobacion_aviso_dashboard(
                        deepcopy(comprobacion))
            raise
        return {
            "borrada": True,
            "id": regla_id,
            "frase": payload.get("frase"),
            "deshacer_token": token,
            "declaracion": (
                "Aviso borrado"
                + (f" con sus {len(episodios)} episodios"
                   if episodios else "")
                + ". Las demás reglas del proyecto no se han tocado. "
                "Puedes deshacerlo ahora mismo y volverá tal cual "
                "estaba, con sus episodios (visto o pospuesto y "
                "«desde cuándo» incluidos); si no lo deshaces, "
                "los episodios se borran con el aviso y su "
                "historia queda en el histórico declarada como "
                "de regla borrada."),
        }

    def deshacer_borrado_regla_aviso(
        self, proyecto_id: str, token: str
    ) -> dict:
        """Restaura el aviso recién borrado tal cual estaba.

        Misma regla, mismos episodios (visto/pospuesto y «desde
        cuándo» incluidos) y misma última comprobación: deshacer
        deja chip, centro y episodio como estaban, sin recrear un
        episodio nuevo sin ver ni reevaluar en silencio. Se
        comprobará en el próximo momento declarado (al entrar,
        con datos nuevos o al abrir el centro).
        """
        self._proyecto_o_error(proyecto_id)
        # El deshacer es de su proyecto: pedirlo desde
        # otro no lo ofrece ni lo consume; queda para volver al
        # proyecto donde se borró.
        guardado = self._avisos_borrados_deshacer.get(token)
        if guardado is None or guardado["proyecto_id"] != proyecto_id \
                or not isinstance(guardado.get("fila"), dict):
            raise ValueError(
                "Ya no se puede deshacer ese borrado: vuelve a crear "
                "el aviso desde su indicador.")
        self._avisos_borrados_deshacer.pop(token, None)
        fila = guardado["fila"]
        if self.repo.obtener_regla_aviso_dashboard(fila["id"]) is not None:
            raise ValueError(
                "Ese aviso ya existe otra vez: no se ha restaurado "
                "nada encima de él.")
        self.repo.guardar_regla_aviso_dashboard(deepcopy(fila))
        for episodio in guardado.get("episodios") or []:
            self.repo.guardar_episodio_aviso_dashboard(
                deepcopy(episodio))
        for comprobacion in guardado.get("comprobaciones") or []:
            self.repo.guardar_comprobacion_aviso_dashboard(
                deepcopy(comprobacion))
        try:
            self._registrar_evento_aviso(
                proyecto_id, "borrado_deshacho",
                "Borrado de aviso deshecho: «"
                + str(guardado.get("frase") or "un aviso vigilado")
                + "» vuelve tal cual estaba, con sus episodios; el "
                "borrado y su deshacer quedan en el histórico sin "
                "reescribir el pasado.",
                regla_id=fila["id"],
                detalle={"frase": guardado.get("frase")})
        except _ErrorRegistroAviso:
            # Sin registro no se finge deshecho: la regla
            # restaurada se vuelve a borrar y el token vuelve a
            # su sitio para reintentar el deshacer.
            with contextlib.suppress(Exception):
                self.repo.borrar_regla_aviso_dashboard(fila["id"])
            self._avisos_borrados_deshacer[token] = guardado
            raise
        vuelta = self.obtener_regla_aviso(proyecto_id, fila["id"])
        vuelta["declaracion"] = (
            "Borrado deshecho: el aviso vuelve tal cual estaba, con "
            "sus episodios y su «desde cuándo»; si estaba visto o "
            "pospuesto, sigue visto o pospuesto y la cuenta de la "
            "barra queda como estaba. Se comprobará al entrar, con "
            "datos nuevos o al abrir el centro de avisos.")
        return vuelta
