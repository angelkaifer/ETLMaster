"""Columnas personales y asistente de protección.

Lo personal se propone, la persona confirma, y lo confirmado
se tapa al compartir sin borrar el dato del proyecto.
"""

import contextlib
import re
from datetime import UTC, datetime
from typing import Any
from zoneinfo import ZoneInfo

from etlmaster.dashboard.exportacion import (
    ESTADOS_MARCA_PERSONAL,
    LIMITE_MARCAS_PERSONALES_PROYECTO,
    ORIGENES_MARCA_PERSONAL,
    marcas_sin_columna,
    normalizar_nombre_columna,
    resolver_personales,
)
from etlmaster.dashboard.exportacion import marca_personal_valida as _marca_personal_valida
from etlmaster.dashboard.limites import PUNTOS_MUESTRA_GRAFICO

from .comun import _MAX_ELEMENTOS_AGREGADO_FOTO, _con_cerrojo, _nuevo_id


class _Proteccion:
    @staticmethod
    def _acotar_listas_exportacion(
            valor: Any, clave: str = "",
            padre: str = "") -> tuple[Any, bool]:
        """Listas de la foto acotadas, declarado si se acota.

        Puntos y filas de la tabla exacta
        de un gráfico llegan hasta la muestra declarada del
        productor (1.000); acotarlos a 500 partía la dispersión
        y el HTML concluía «500 puntos» contra el resumen de
        1.000 de la app. El resto de listas sigue a 500.
        """
        if isinstance(valor, dict):
            acotado = False
            salida = {}
            for clave_hija, item in valor.items():
                nuevo, recortado = _Proteccion._acotar_listas_exportacion(
                    item, clave_hija, clave)
                salida[clave_hija] = nuevo
                acotado = acotado or recortado
            return salida, acotado
        if isinstance(valor, list):
            limite = (
                PUNTOS_MUESTRA_GRAFICO
                if clave == "puntos"
                or (clave == "filas" and padre == "tabla_exacta")
                else _MAX_ELEMENTOS_AGREGADO_FOTO)
            acotado = len(valor) > limite
            salida = []
            for item in valor[:limite]:
                nuevo, recortado = _Proteccion._acotar_listas_exportacion(
                    item, "", clave)
                salida.append(nuevo)
                acotado = acotado or recortado
            return salida, acotado
        return valor, False

    def _marcas_personales(self, proyecto_id: str) -> list[dict]:
        """Marcas guardadas con la fecha ya juzgada.

        Fecha que no se entiende no tumba el listado: la marca se
        declara corrupta y quien resuelve la trata como personal.
        """
        marcas = []
        for cruda in self.repo.listar_marcas_personales_dashboard(
                proyecto_id):
            marca = dict(cruda)
            corrupta = False
            for clave in ("fecha", "creada_en"):
                valor = marca.get(clave)
                try:
                    fecha = datetime.fromisoformat(
                        str(valor).replace("Z", "+00:00"))
                    if fecha.tzinfo is None:
                        fecha = fecha.replace(tzinfo=UTC)
                    marca[clave] = fecha.astimezone(UTC).isoformat()
                except (TypeError, ValueError):
                    marca[clave] = None
                    corrupta = True
            marca["corrupta"] = corrupta
            marcas.append(marca)
        return marcas

    def _marcas_efectivas(self, proyecto_id: str) -> list[dict]:
        """Marcas reales más las que siguen a un renombre.

        Renombrar en el lienzo («Seleccionar y renombrar
        columnas») no destapa en silencio: si «contacto_principal»
        marcada pasa a «contacto», la marca sigue a la columna
        renombrada al exportar/compartir/avisar y la foto lo
        declara; la marca original además queda declarada sin
        columna en el panel. Si el destino ya tiene marca propia,
        manda la suya. La marca guardada no se reescribe sola.
        """
        marcas = self._marcas_personales(proyecto_id)
        por_norm = {
            marca["nombre_normalizado"]: marca for marca in marcas
            if isinstance(marca.get("nombre_normalizado"), str)}
        try:
            nodos, _conexiones = self.repo.cargar_flujo(proyecto_id)
        except Exception:
            return marcas
        renombres = []
        for nodo in nodos:
            if getattr(nodo, "accion", None) \
                    != "seleccionar_renombrar":
                continue
            for pedida in (nodo.parametros or {}).get(
                    "columnas") or []:
                if isinstance(pedida, dict) \
                        and isinstance(pedida.get("origen"), str) \
                        and isinstance(pedida.get("destino"), str):
                    renombres.append(
                        (pedida["origen"], pedida["destino"]))
        # Cadena de renombres A->B->C: repetir hasta que no nazca
        # ninguna marca seguida nueva.
        for _ in range(len(renombres) + 1):
            nacio = False
            for origen, destino in renombres:
                norm_origen = normalizar_nombre_columna(origen)
                norm_destino = normalizar_nombre_columna(destino)
                if not norm_destino or norm_destino in por_norm:
                    continue
                marca_origen = por_norm.get(norm_origen)
                if marca_origen is None:
                    continue
                seguida = {
                    **marca_origen,
                    "nombre": destino.strip(),
                    "nombre_normalizado": norm_destino,
                    "renombrada_desde": marca_origen.get(
                        "renombrada_desde")
                    or marca_origen.get("nombre"),
                }
                por_norm[norm_destino] = seguida
                marcas.append(seguida)
                nacio = True
            if not nacio:
                break
        return marcas

    def _decisiones_personales(
        self, proyecto_id: str, nombres: Any,
    ) -> list[dict]:
        """Marca o detección por columna, con quién manda."""
        return resolver_personales(
            nombres, self._marcas_efectivas(proyecto_id))

    def _columnas_personales_efectivas(
        self, proyecto_id: str, nombres: Any,
    ) -> set[str]:
        """Columnas que hoy se ocultan: marca si la hay, si no red."""
        return {
            variante
            for decision in self._decisiones_personales(
                proyecto_id, nombres)
            if decision["personal"]
            for variante in decision.get("variantes")
            or [decision["columna"]]}

    def _nombres_columnas_conocidas_proyecto(
        self, proyecto_id: str,
    ) -> list[str]:
        """Columnas que el proyecto conoce, sin ejecutar nada.

        Fuentes registradas, esquemas de salida, salidas finales,
        definiciones de panel y banco: marcar una columna que no
        está en ninguna se rechaza en llano en vez de
        quedar una marca fantasma que tape otra por error.
        """
        nombres: dict[str, None] = {}

        def anadir(nombre: Any) -> None:
            if isinstance(nombre, str) and nombre.strip():
                nombres.setdefault(nombre)

        for fuente in self.repo.listar_fuentes(proyecto_id):
            for columna in fuente.columnas or []:
                anadir(columna.nombre)
        for salida in self.repo.listar_salidas(proyecto_id):
            for columna in salida.esquema or []:
                anadir(columna.nombre)
        # Las columnas de la salida final salen de los
        # metadatos del último resultado completado, sin cargar
        # sus filas: _salidas_finales_para_arranque traía las
        # 100.000 filas solo para leer los nombres y /proteccion
        # competía en fondo con la primera pintura.
        nodos_salida = {
            salida.nodo_id
            for salida in self.repo.listar_salidas(proyecto_id)}
        vistos: set[str] = set()
        for resultado in self.repo.listar_resultados_paso(
                proyecto_id):
            if resultado.nodo_id not in nodos_salida \
                    or resultado.nodo_id in vistos \
                    or resultado.estado != "completado":
                continue
            vistos.add(resultado.nodo_id)
            for columna in resultado.columnas or []:
                anadir(columna.nombre)
        filas: list[dict] = []
        for panel in self.repo.listar_paneles_dashboard(proyecto_id):
            self._nombres_y_filas_conocidos(
                panel.get("definicion"), nombres, filas)
        piezas_banco, _cables = self.repo.cargar_banco(proyecto_id)
        for pieza in piezas_banco:
            self._nombres_y_filas_conocidos(
                pieza.parametros or {}, nombres, filas)
        return list(nombres)

    @staticmethod
    def _payload_marca_personal(marca: dict) -> dict:
        """Marca para enseñar: columna y estado, nunca un valor."""
        return {
            "columna": marca.get("nombre"),
            "nombre_normalizado": marca.get("nombre_normalizado"),
            "estado": marca.get("estado"),
            "origen": marca.get("origen"),
            "fecha": marca.get("fecha"),
            "creada_en": marca.get("creada_en"),
            "corrupta": bool(marca.get("corrupta"))
            or not _marca_personal_valida(marca),
            "aviso": (
                "Esta marca guardada no se entiende: la columna "
                "se trata como personal y se oculta al exportar "
                "y compartir hasta que la revises."
                if marca.get("corrupta")
                or not _marca_personal_valida(marca) else None),
        }

    def listar_marcas_personales(self, proyecto_id: str) -> dict:
        """Marcas confirmadas y propuesta por columna conocida.

        ETLMaster propone (detección por nombre conocido) y la
        persona confirma: cada columna dice su estado actual,
        quién manda hoy y qué se propone, sin valores.
        """
        self._proyecto_o_error(proyecto_id)
        marcas = self._marcas_personales(proyecto_id)
        nombres = self._nombres_columnas_conocidas_proyecto(proyecto_id)
        marcas_efectivas = self._marcas_efectivas(proyecto_id)
        decisiones = resolver_personales(nombres, marcas_efectivas)
        propuestas = []
        for decision in decisiones:
            # Una propuesta por variante visible: la segunda
            # variante no queda tapada sin nombrar en el listado.
            for variante in decision.get("variantes") \
                    or [decision["columna"]]:
                decision = {**decision, "columna": variante}
                propuestas.append({
                    **decision,
                    "propuesta": (
                        "personal"
                        if decision["detectada"]
                        and decision["mando"] == "deteccion" else None),
                    "declaracion": (
                        f"«{decision['columna']}» se oculta al "
                        "exportar y compartir porque lo confirmaste."
                        if decision["personal"]
                        and decision["mando"] == "marca"
                        else f"«{decision['columna']}» se oculta al "
                        "exportar y compartir por detección de nombre "
                        "conocido, sin confirmar todavía."
                        if decision["personal"]
                        and decision["mando"] == "deteccion"
                        else decision["aviso"]
                        if decision["mando"] == "marca_corrupta"
                        else f"«{decision['columna']}» se puede "
                        "enseñar al exportar y compartir porque lo "
                        "confirmaste."
                        if decision["mando"] == "marca"
                        else f"«{decision['columna']}» se puede "
                        "enseñar: su nombre no es de los personales "
                        "conocidos y no tiene marca."),
                })
        return {
            "marcas": [self._payload_marca_personal(marca)
                       for marca in marcas],
            "propuestas": propuestas,
            # Misma verdad que la foto: marcas efectivas,
            # con las seguidas por renombre declaradas como tales.
            "marcas_sin_columna": marcas_sin_columna(
                nombres, marcas_efectivas),
            "limite": LIMITE_MARCAS_PERSONALES_PROYECTO,
            "declaracion": (
                "ETLMaster propone por nombre conocido y tú "
                "confirmas: la marca confirmada manda sobre la "
                "detección en los dos sentidos y vale en todo el "
                "proyecto. Sin marca, un nombre raro puede no "
                "caer en la detección."),
        }

    @_con_cerrojo
    def confirmar_marcas_personales(
        self, proyecto_id: str, datos: Any,
    ) -> dict:
        """Confirma o cambia marcas en lote, todo o nada.

        Destapar lo que hoy se oculta (falso positivo detectado o
        marca personal) exige confirmación expresa que nombra qué
        se va a enseñar; sin ella no se guarda nada. Al
        llegar al límite se rechaza en llano. La actividad
        registra columna y estado, nunca un valor; si no
        se puede registrar, la marca no se da por confirmada.
        """
        self._proyecto_o_error(proyecto_id)
        if not isinstance(datos, dict):
            raise ValueError(
                "Las marcas tienen que venir como una lista de "
                "columnas con su estado. No se ha guardado nada.")
        crudas = datos.get("marcas")
        confirmar_ensenar = datos.get("confirmar_ensenar", False)
        if not isinstance(confirmar_ensenar, bool):
            raise ValueError(
                "Confirmar que se puede enseñar tiene que venir "
                "como sí o no. No se ha guardado nada.")
        if not isinstance(crudas, list) or not crudas:
            raise ValueError(
                "No hay ninguna marca que confirmar: elige al "
                "menos una columna. No se ha guardado nada.")
        conocidas = {
            normalizar_nombre_columna(nombre): nombre
            for nombre in self._nombres_columnas_conocidas_proyecto(
                proyecto_id)}
        existentes = {
            marca["nombre_normalizado"]: marca
            for marca in self._marcas_personales(proyecto_id)
            if isinstance(marca.get("nombre_normalizado"), str)}
        pedidas: dict[str, dict] = {}
        for cruda in crudas:
            if not isinstance(cruda, dict):
                raise ValueError(
                    "Cada marca tiene que decir la columna y si "
                    "es personal o se puede enseñar. No se ha "
                    "guardado nada.")
            nombre = cruda.get("columna", cruda.get("nombre"))
            if not isinstance(nombre, str) or not nombre.strip() \
                    or len(nombre.strip()) > 200:
                raise ValueError(
                    "Cada marca tiene que nombrar su columna. "
                    "No se ha guardado nada.")
            nombre = nombre.strip()
            normalizado = normalizar_nombre_columna(nombre)
            if not normalizado:
                raise ValueError(
                    f"«{nombre}» no encaja como nombre de "
                    "columna. No se ha guardado nada.")
            estado = cruda.get("estado")
            if estado not in ESTADOS_MARCA_PERSONAL:
                raise ValueError(
                    f"La marca de «{nombre}» tiene que decir si "
                    "es personal o se puede enseñar. No se ha "
                    "guardado nada.")
            origen = cruda.get("origen", "puesta_a_mano")
            if origen not in ORIGENES_MARCA_PERSONAL:
                raise ValueError(
                    f"La marca de «{nombre}» no dice bien de "
                    "dónde sale la confirmación. No se ha "
                    "guardado nada.")
            if normalizado not in conocidas \
                    and normalizado not in existentes:
                raise ValueError(
                    f"«{nombre}» no es una columna de este "
                    "proyecto: revisa el nombre tal como sale en "
                    "tus datos. No se ha guardado ninguna marca.")
            anterior = pedidas.get(normalizado)
            if anterior is not None \
                    and anterior["estado"] != estado:
                raise ValueError(
                    f"«{nombre}» viene dos veces con estados "
                    "distintos en la misma confirmación. No se "
                    "ha guardado nada.")
            pedidas[normalizado] = {
                # Lo que la persona confirmó, tal cual: no la
                # variante que el dict de conocidas deje última.
                "nombre": nombre,
                "nombre_normalizado": normalizado,
                "estado": estado,
                "origen": origen,
            }
        nuevas = [norm for norm in pedidas if norm not in existentes]
        if len(existentes) + len(nuevas) \
                > LIMITE_MARCAS_PERSONALES_PROYECTO:
            raise ValueError(
                "Este proyecto ya tiene "
                f"{len(existentes)} marcas de personales y el "
                f"límite es {LIMITE_MARCAS_PERSONALES_PROYECTO} "
                "por proyecto: cambia una marca que ya tienes "
                "en vez de crear otra. No se ha guardado nada.")
        decisiones_hoy = {
            decision["nombre_normalizado"]: decision
            for decision in resolver_personales(
                [pedida["nombre"] for pedida in pedidas.values()],
                list(existentes.values()))}
        destapan = [
            pedida["nombre"] for norm, pedida in pedidas.items()
            if pedida["estado"] == "se_puede_ensenar"
            and decisiones_hoy.get(norm, {}).get("personal")]
        if destapan and not confirmar_ensenar:
            lista = ", ".join(f"«{nombre}»" for nombre in destapan)
            raise ValueError(
                f"Antes de guardar: {lista} se va a poder "
                "enseñar al exportar y compartir, con sus "
                "valores. Si de verdad no identifica a "
                "personas, confírmalo expresamente. No se ha "
                "guardado nada.")
        ahora = self._ahora()
        lote = []
        for norm, pedida in pedidas.items():
            anterior = existentes.get(norm)
            lote.append({
                "id": (anterior or {}).get("id") or _nuevo_id(),
                **pedida,
                "fecha": ahora,
                "creada_en": (
                    datetime.fromisoformat(anterior["creada_en"])
                    if anterior and anterior.get("creada_en")
                    else ahora),
            })
        guardadas = self.repo.guardar_marcas_personales_dashboard(
            proyecto_id, lote)
        lineas = []
        for pedida in pedidas.values():
            if pedida["estado"] == "personal":
                lineas.append(
                    f"«{pedida['nombre']}» es personal y se "
                    "oculta al exportar y compartir")
            else:
                lineas.append(
                    f"«{pedida['nombre']}» se puede enseñar al "
                    "exportar y compartir, con sus valores")
        hecho_marca = None
        try:
            texto_marca = (
                "Marca de personales confirmada: "
                + "; ".join(lineas) + ".")
            # Confirmación firmada en el registro, sin
            # valores, antes que la línea de actividad. Si no se
            # puede registrar, la marca no se da por confirmada
            # (misma compensación de abajo, sin huellas falsas).
            hecho_marca = self.registrar_hecho_registro(
                "marca_personal", texto_marca,
                proyecto_id=proyecto_id, fecha=ahora,
                detalle={
                    "columnas": [
                        pedida["nombre"]
                        for pedida in pedidas.values()],
                    "estado_marca": ", ".join(
                        f"{pedida['nombre']}: {pedida['estado']}"
                        for pedida in pedidas.values()),
                })
            self._registrar_actividad(
                proyecto_id, texto_marca, ahora)
        except Exception:
            if hecho_marca is not None:
                with contextlib.suppress(Exception):
                    self.repo.borrar_hecho_registro(
                        hecho_marca["id"])
            # Sin registro no se da por hecho:
            # se restaura lo anterior y se retiran las nuevas.
            with contextlib.suppress(Exception):
                restaurar = []
                for norm in pedidas:
                    anterior = existentes.get(norm)
                    if anterior is not None \
                            and anterior.get("fecha"):
                        restaurar.append({
                            "id": anterior["id"],
                            "nombre": anterior["nombre"],
                            "nombre_normalizado": norm,
                            "estado": anterior["estado"],
                            "origen": anterior["origen"],
                            "fecha": datetime.fromisoformat(
                                anterior["fecha"]),
                            "creada_en": datetime.fromisoformat(
                                anterior["creada_en"])
                            if anterior.get("creada_en") else ahora,
                        })
                if restaurar:
                    self.repo.guardar_marcas_personales_dashboard(
                        proyecto_id, restaurar)
                if nuevas:
                    self.repo.retirar_marcas_personales_dashboard(
                        proyecto_id, nuevas)
            raise ValueError(
                "No se ha podido registrar la confirmación, así "
                "que la marca no se ha dado por guardada. "
                "Vuelve a intentarlo.") from None
        por_norm = {marca["nombre_normalizado"]: marca
                    for marca in guardadas}
        return {
            "marcas": [
                self._payload_marca_personal(
                    {**por_norm[norm],
                     "corrupta": False})
                for norm in pedidas if norm in por_norm],
            "declaracion": (
                "Marca guardada para todo el proyecto: manda "
                "sobre la detección al exportar, compartir y "
                "avisar."),
        }

    def cambiar_marca_personal(
        self, proyecto_id: str, datos: Any,
    ) -> dict:
        """Cambia una sola marca; mismo camino que el lote."""
        if not isinstance(datos, dict):
            raise ValueError(
                "La marca tiene que decir la columna y si es "
                "personal o se puede enseñar. No se ha guardado "
                "nada.")
        return self.confirmar_marcas_personales(proyecto_id, {
            "marcas": [{
                "columna": datos.get("columna", datos.get("nombre")),
                "estado": datos.get("estado"),
                "origen": datos.get("origen", "puesta_a_mano"),
            }],
            "confirmar_ensenar": datos.get(
                "confirmar_ensenar", False),
        })

    PASOS_ASISTENTE_PROTECCION = ("acceso", "personales", "copia")

    # Candidatas a personal más allá del
    # nombre conocido. Nombre sospechoso (contacto, documento…) o
    # forma de los valores (teléfono, correo, documento de
    # identidad, cuenta bancaria) mirados en servidor: el motivo
    # viaja genérico y ningún valor sale en el payload. Proponer no
    # oculta: hasta que la persona confirma, la candidata se puede
    # enseñar y así se declara; la detección no cambia.
    _PARTES_CANDIDATA_PERSONAL = frozenset({
        "contacto", "documento", "identidad", "titular",
    })

    _PATRONES_FORMA_PERSONAL = (
        ("correo", re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")),
        ("telefono", re.compile(
            r"(?<!\d)(?:\+34[ .-]?)?[6789]\d{2}[ .-]?\d{3}"
            r"[ .-]?\d{3}(?!\d)")),
        ("documento", re.compile(
            r"(?i)(?<![0-9A-Za-z])(?:\d{8}[A-Za-z]|"
            r"[XYZ]\d{7}[A-Za-z])(?![0-9A-Za-z])")),
        ("cuenta", re.compile(
            r"(?i)(?<![0-9A-Za-z])ES\d{2}(?:[ .-]?\d{4}){5}"
            r"(?![0-9A-Za-z])")),
    )

    _MOTIVO_FORMA_PERSONAL = {
        "correo": "los valores tienen forma de correo",
        "telefono": "los valores tienen forma de teléfono",
        "documento": (
            "los valores tienen forma de documento de identidad"),
        "cuenta": "los valores tienen forma de cuenta bancaria",
    }

    def _candidatas_personales_proyecto(
        self, proyecto_id: str,
    ) -> dict[str, str]:
        """Motivo de candidata por nombre normalizado, sin valores.

        Mira una muestra acotada de las filas ya guardadas (salidas
        finales y última carga de cada fuente), sin ejecutar nada.
        Solo devuelve el motivo genérico; el valor que casó nunca
        sale de aquí.
        """
        valores: dict[str, list[str]] = {}
        normas: dict[str, str] = {}

        def anadir_filas(filas: Any) -> None:
            for fila in filas or []:
                if not isinstance(fila, dict):
                    continue
                for nombre, valor in fila.items():
                    if not isinstance(nombre, str) or not nombre:
                        continue
                    norm = normas.get(nombre)
                    if norm is None:
                        norm = normalizar_nombre_columna(nombre)
                        normas[nombre] = norm
                    if not norm:
                        continue
                    muestra = valores.setdefault(norm, [])
                    if len(muestra) < 200 and valor is not None \
                            and str(valor).strip():
                        muestra.append(str(valor).strip())

        # La muestra se lee
        # como muestra. Antes se cargaban TODAS las filas de las
        # salidas finales y de la última carga (100.000) para
        # quedarse con 200 valores por columna, compitiendo en CPU
        # con la primera pintura del dashboard. Ahora: metadatos
        # para localizar el último resultado completado de cada
        # salida y página acotada de filas buenas; última carga en
        # página acotada. El motivo sigue genérico y ningún valor
        # sale de aquí; proponer no oculta.
        limite_muestra = 2_000
        nodos_salida = {
            salida.nodo_id
            for salida in self.repo.listar_salidas(proyecto_id)}
        vistos: set[str] = set()
        for resultado in self.repo.listar_resultados_paso(
                proyecto_id):
            if resultado.nodo_id not in nodos_salida \
                    or resultado.nodo_id in vistos \
                    or resultado.estado != "completado":
                continue
            vistos.add(resultado.nodo_id)
            anadir_filas(self.repo.filas_de_resultado_pagina(
                resultado.id, limite_muestra))
        for fuente in self.repo.listar_fuentes(proyecto_id):
            ultima = self.repo.ultima_carga(fuente.id)
            if ultima is not None:
                anadir_filas(self.repo.filas_de_carga_pagina(
                    ultima.id, limite_muestra, 0))
        motivos: dict[str, str] = {}
        for norm, muestra in valores.items():
            if not muestra:
                continue
            for forma, patron in self._PATRONES_FORMA_PERSONAL:
                casan = [v for v in muestra if patron.search(v)]
                # Forma clara: casa en la mayoría de los valores,
                # o algún texto libre lo lleva dentro.
                if casan and (len(casan) * 2 >= len(muestra)
                              or any(len(v) > 30 for v in casan)):
                    motivos[norm] = self._MOTIVO_FORMA_PERSONAL[
                        forma]
                    break
        return motivos

    def estado_proteccion_proyecto(self, proyecto_id: str) -> dict:
        """Estado real para el asistente y la tarjeta Protección.

        Personales: candidatas detectadas y marcas ya confirmadas
        con su estado propuesto/confirmado, sin ningún valor (el
        ejemplo viaja tapado genérico, nunca un dato sembrado).
        Llaves: solo las fuentes con llave de este proyecto.
        Pasos aplicables: acceso y copia siempre; personales solo
        si hay candidatas o marcas, y si no, el asistente se
        acorta y lo declara en llano.
        """
        proyecto = self._proyecto_o_error(proyecto_id)
        guardado = self.repo.obtener_proteccion_proyecto_dashboard(
            proyecto_id)
        listado = self.listar_marcas_personales(proyecto_id)
        # Candidatas por forma de valores o nombre sospechoso
        # (contacto_principal con teléfonos, documento) y falsos
        # positivos con «nombre» de negocio (nombre_producto, a
        # desmarcar/confirmar que se puede enseñar) también se
        # proponen; sin ellas la tarjeta decía «ninguna sin
        # confirmar» con los teléfonos sin marcar y sin camino.
        motivos_forma = self._candidatas_personales_proyecto(
            proyecto_id)
        columnas = []
        sin_confirmar = 0
        candidatas_sin_confirmar = 0
        confirmadas = 0
        for propuesta in listado["propuestas"]:
            mando = propuesta.get("mando")
            norm = propuesta.get("nombre_normalizado") or \
                normalizar_nombre_columna(propuesta["columna"])
            partes = set(norm.split("_"))
            motivo_forma = motivos_forma.get(norm)
            # «cliente» a secas puede traer particulares o
            # empresas: candidata para marcar, sin
            # ocultarla por defecto; cliente_id no identifica.
            es_cliente = norm in ("cliente", "clientes")
            candidata = bool(
                motivo_forma or es_cliente
                or partes & self._PARTES_CANDIDATA_PERSONAL)
            nombre_negocio = bool(
                partes & {"nombre", "nombres", "apellidos",
                          "apellido"}
                and not propuesta.get("detectada"))
            if not (propuesta.get("detectada") or candidata
                    or nombre_negocio
                    or mando in ("marca", "marca_corrupta")):
                continue
            confirmado = mando == "marca"
            estado_actual = (
                "personal" if propuesta.get("personal")
                else "se_puede_ensenar")
            if confirmado:
                confirmadas += 1
                estado_propuesto = estado_actual
                declaracion = propuesta.get("declaracion")
            elif propuesta.get("detectada") or candidata:
                sin_confirmar += 1
                if candidata and not propuesta.get("detectada"):
                    candidatas_sin_confirmar += 1
                    motivo = motivo_forma or (
                        "puede traer particulares con nombre y "
                        "apellidos, o empresas"
                        if es_cliente else
                        "su nombre puede ser de una persona")
                    declaracion = (
                        f"«{propuesta['columna']}» es candidata a "
                        f"personal: {motivo}. Todavía se puede "
                        "enseñar al exportar y compartir porque "
                        "nadie lo ha confirmado; si lo confirmas "
                        "como personal, se ocultará.")
                else:
                    declaracion = propuesta.get("declaracion")
                estado_propuesto = "personal"
            else:
                # Falso positivo posible: se propone enseñar y
                # la persona lo confirma o lo marca personal.
                estado_propuesto = "se_puede_ensenar"
                declaracion = (
                    f"«{propuesta['columna']}» lleva «nombre» "
                    "pero parece de negocio, no de una persona: "
                    "se propone que se pueda enseñar. Si en "
                    "realidad identifica a personas, márcala "
                    "como personal.")
            columnas.append({
                "columna": propuesta["columna"],
                "estado_actual": estado_actual,
                "estado_propuesto": estado_propuesto,
                "confirmado": confirmado,
                "candidata": bool(
                    candidata and not confirmado
                    and not propuesta.get("detectada")),
                "propuesta": estado_propuesto,
                "declaracion": declaracion,
                "ejemplo_tapado": "••••••••",
            })
        llaves = [
            fuente for fuente in
            self.estado_llaves_fuentes()["fuentes"]
            if fuente.get("proyecto") == proyecto.nombre]
        hay_personales = bool(columnas)
        pasos = ["acceso"]
        if hay_personales:
            pasos.append("personales")
        pasos.append("copia")
        corto = not hay_personales and not llaves
        pasos_saltados = [
            paso for paso in (guardado or {}).get(
                "pasos_saltados") or []
            if paso in self.PASOS_ASISTENTE_PROTECCION]
        # Personales ya confirmadas sin candidatas
        # pendientes no quedan «sin revisar» aunque una pasada
        # anterior las saltara; el estado real manda.
        if not sin_confirmar and "personales" in pasos_saltados:
            pasos_saltados.remove("personales")
        asistente = {
            "visto": guardado is not None,
            "resultado": (guardado or {}).get("resultado"),
            "pasos_saltados": pasos_saltados,
            "fecha": (guardado or {}).get("fecha"),
        }
        try:
            fecha_madrid = datetime.fromisoformat(
                str(asistente["fecha"])).astimezone(
                    ZoneInfo("Europe/Madrid")).strftime("%d/%m/%Y")
        except (TypeError, ValueError):
            fecha_madrid = str(asistente["fecha"])[:10]
        asistente["declaracion"] = (
            "Todavía no has revisado la protección de este "
            "proyecto: el asistente salta la primera vez que "
            "abres su Dashboard y puedes saltarlo sin castigo."
            if not asistente["visto"] else
            "Asistente terminado el "
            f"{fecha_madrid}"
            + (", con estos pasos saltados en aquella pasada: "
               + ", ".join(
                   {"acceso": "Acceso",
                    "personales": "Datos personales",
                    "copia": "Copia de seguridad"}.get(paso, paso)
                   for paso in asistente["pasos_saltados"]) + "."
               if asistente["pasos_saltados"] else ".")
            if asistente["resultado"] == "completado" else
            "Saltaste el asistente el "
            f"{fecha_madrid}: saltarlo no confirmó nada nuevo"
            + (f" (ya hay {confirmadas} columna(s) personal(es) "
               "confirmada(s) de antes)"
               if confirmadas else "")
            + (" y quedaron sin revisar en aquella pasada: "
               + ", ".join(
                   {"acceso": "Acceso",
                    "personales": "Datos personales",
                    "copia": "Copia de seguridad"}.get(paso, paso)
                   for paso in asistente["pasos_saltados"]) + "."
               if asistente["pasos_saltados"] else "."))
        return {
            "proyecto_id": proyecto_id,
            "proyecto": proyecto.nombre,
            "asistente": asistente,
            "pasos_aplicables": pasos,
            "asistente_corto": corto,
            "declaracion_corto": (
                "Este proyecto no tiene columnas personales "
                "detectadas ni fuentes con llave, así que el "
                "asistente es corto: solo acceso y copia, sin "
                "preguntas sin objeto."
                if corto else
                "Este proyecto no tiene columnas personales "
                "detectadas, así que ese paso no aparece: el "
                "asistente va a lo que aplica."
                if not hay_personales else None),
            "personales": {
                "columnas": columnas,
                "sin_confirmar": sin_confirmar,
                "candidatas_sin_confirmar":
                    candidatas_sin_confirmar,
                "confirmadas": confirmadas,
                "declaracion": listado["declaracion"],
                "pendiente": (
                    f"{sin_confirmar} columna(s) personal(es) "
                    "sin confirmar"
                    + (f", {candidatas_sin_confirmar} de ellas "
                       "candidatas que todavía se pueden enseñar "
                       "al compartir hasta que las confirmes"
                       if candidatas_sin_confirmar else
                       ": se ocultan al compartir por detección, "
                       "pero nadie lo ha confirmado todavía")
                    + ". Siguiente paso: «Revisar la protección» "
                    "y confirmarlas."
                    if sin_confirmar else None),
            },
            "llaves": {
                "fuentes": llaves,
                "hay_llaves": bool(llaves),
            },
        }

    @_con_cerrojo
    def guardar_asistente_proteccion(
        self, proyecto_id: str, datos: Any,
    ) -> dict:
        """Guarda terminado/saltado del asistente.

        Solo resultado cerrado y pasos saltados cerrados; si el
        registro no se puede apuntar, no se da por guardado y el
        asistente seguirá pendiente en vez de fingir revisión.
        Repetirlo actualiza la misma fila sin duplicar marcas ni
        copias.
        """
        self._proyecto_o_error(proyecto_id)
        if not isinstance(datos, dict):
            raise ValueError(
                "El asistente tiene que decir si se terminó o se "
                "saltó. No se ha guardado nada.")
        resultado = datos.get("resultado")
        if resultado not in ("completado", "saltado"):
            raise ValueError(
                "El asistente solo puede quedar terminado o "
                "saltado. No se ha guardado nada.")
        crudos = datos.get("pasos_saltados") or []
        if not isinstance(crudos, list) or any(
                paso not in self.PASOS_ASISTENTE_PROTECCION
                for paso in crudos):
            raise ValueError(
                "Los pasos saltados solo pueden ser acceso, "
                "personales o copia. No se ha guardado nada.")
        pasos = [paso for paso in self.PASOS_ASISTENTE_PROTECCION
                 if paso in crudos]
        revisados_crudos = datos.get("pasos_revisados") or []
        if not isinstance(revisados_crudos, list) or any(
                paso not in self.PASOS_ASISTENTE_PROTECCION
                for paso in revisados_crudos):
            raise ValueError(
                "Los pasos revisados solo pueden ser acceso, "
                "personales o copia. No se ha guardado nada.")
        revisados = [
            paso for paso in self.PASOS_ASISTENTE_PROTECCION
            if paso in revisados_crudos]
        resultado_pasada = resultado
        ahora = self._ahora()
        anterior = self.repo.obtener_proteccion_proyecto_dashboard(
            proyecto_id)
        if anterior is None and resultado == "saltado" \
                and not pasos:
            pasos = list(self.PASOS_ASISTENTE_PROTECCION)
        if anterior is not None:
            # Repetir y saltar no
            # degrada lo ya revisado. Un «saltado» posterior no
            # borra un completado ni resucita pasos ya revisados;
            # lo revisado en esta pasada sale de saltados y lo
            # saltado nuevo solo se añade si no estaba revisado.
            pasos_anteriores = [
                paso for paso in anterior.get("pasos_saltados")
                or [] if paso in self.PASOS_ASISTENTE_PROTECCION]
            if resultado == "saltado":
                resultado = anterior["resultado"]
                pasos = [
                    paso for paso in self.PASOS_ASISTENTE_PROTECCION
                    if (paso in pasos_anteriores
                        or paso in pasos)
                    and paso not in revisados
                    and not (
                        anterior["resultado"] == "completado"
                        and paso not in pasos_anteriores)]
            else:
                pasos = [
                    paso for paso in pasos
                    if paso not in revisados]
        # Personales ya confirmadas sin candidatas pendientes no
        # quedan «sin revisar» por saltar el paso.
        if "personales" in pasos:
            estado = self.estado_proteccion_proyecto(proyecto_id)
            if not estado["personales"]["sin_confirmar"]:
                pasos.remove("personales")
        guardado = self.repo.guardar_proteccion_proyecto_dashboard(
            proyecto_id, resultado, pasos, ahora)
        texto = (
            "Asistente de protección terminado"
            if resultado_pasada == "completado" else
            "Asistente de protección saltado sin castigo, sin "
            "borrar lo ya revisado antes")
        texto += (
            ", con pasos sin revisar: " + ", ".join(
                {"acceso": "Acceso",
                 "personales": "Datos personales",
                 "copia": "Copia de seguridad"}.get(paso, paso)
                for paso in pasos) + "."
            if pasos else ", sin pasos saltados.")
        try:
            self.registrar_hecho_registro(
                "proteccion_revisada", texto,
                proyecto_id=proyecto_id, fecha=ahora,
                detalle={
                    "resultado_asistente": resultado,
                    "pasos_saltados": ", ".join(pasos),
                })
        except Exception:
            # Sin registro no se da por revisado: se restaura lo
            # anterior o se retira la fila nueva.
            with contextlib.suppress(Exception):
                if anterior is not None:
                    self.repo.guardar_proteccion_proyecto_dashboard(
                        proyecto_id, anterior["resultado"],
                        anterior.get("pasos_saltados") or [],
                        datetime.fromisoformat(anterior["fecha"]))
                else:
                    with self.repo.motor.begin() as conexion:
                        from sqlalchemy import delete as _delete

                        from etlmaster.datos.esquema import (
                            tabla_dashboard_proteccion_proyecto,
                        )
                        conexion.execute(_delete(
                            tabla_dashboard_proteccion_proyecto
                        ).where(
                            tabla_dashboard_proteccion_proyecto.c
                            .proyecto_id == proyecto_id))
            raise ValueError(
                "No se ha podido registrar la revisión, así que "
                "el asistente no se ha dado por terminado ni "
                "saltado. Vuelve a intentarlo.") from None
        return {
            "asistente": {
                "visto": True,
                "resultado": guardado["resultado"],
                "pasos_saltados": guardado["pasos_saltados"],
                "fecha": guardado["fecha"],
            },
            "declaracion": texto,
        }
