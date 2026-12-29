"""Exportar e importar un proyecto como archivo.

El archivo lleva el proyecto entero y vuelve tal cual: al
importar se revisa antes de crear nada y los nombres que
chocan se resuelven sin pisar lo que ya hay.
"""

import contextlib
import json
from copy import deepcopy
from datetime import UTC, datetime
from typing import Any
from zoneinfo import ZoneInfo

from etlmaster.dashboard.exportacion import marca_personal_valida as _marca_personal_valida
from etlmaster.dashboard.exportacion import (
    normalizar_nombre_columna,
    resolver_personales,
)
from etlmaster.dominio.tipos import Columna

from .comun import _columnas_a_dicts, _con_cerrojo, _nombre_descarga
from .resumenes import _valor_para_archivo
from .secretos import _sin_secretos


class _ProyectosExportar:
    @_con_cerrojo
    def exportar_proyecto(
        self, proyecto_id: str, con_datos: bool = False
    ) -> tuple[bytes, str, str]:
        """Exporta el proyecto como archivo .etlmaster (JSON).

        Por defecto viajan solo los pasos: fuentes registradas con sus
        columnas, lienzo, salidas e informes, sin filas. Con datos viaja
        también el historial de cargas con sus filas en bruto. Nunca
        viajan credenciales: el detalle de cada fuente va sin contraseñas
        ni claves, y tampoco viajan resultados ejecutados ni historial.

        Args:
            proyecto_id: id del proyecto a exportar.
            con_datos: si viajan también las cargas con sus filas.

        Returns:
            Tupla (bytes JSON, nombre de descarga con fecha, tipo MIME).

        Raises:
            ValueError: si el proyecto no existe o está en la papelera.
        """
        proyecto = self._proyecto_o_error(proyecto_id)
        ahora = self._ahora()
        fuentes = self.repo.listar_fuentes(proyecto_id)
        clave_fuente = {fuente.id: f"f{indice + 1}" for indice, fuente in enumerate(fuentes)}
        fuentes_archivo = []
        for fuente in fuentes:
            entrada: dict[str, Any] = {
                "clave": clave_fuente[fuente.id],
                "nombre": fuente.nombre,
                "tipo_archivo": fuente.tipo_archivo,
                "origen": fuente.origen,
                "columnas": _columnas_a_dicts(fuente.columnas),
                # La ruta vigilada es de este equipo o servidor
                # No viaja en el archivo del proyecto, que
                # en otro sitio apuntaría a un archivo ajeno. La
                # llave guardada tampoco viaja ni su metadato
                # Solo consta que la fuente necesita una,
                # para declararlo al importar.
                "detalle": {
                    clave: valor
                    for clave, valor in _sin_secretos(dict(fuente.detalle)).items()
                    if clave not in (
                        "ruta_vigilada", "llave_guardada",
                        "llave_guardada_en")
                },
                "necesita_llave": self._fuente_admite_llave(fuente),
            }
            if con_datos:
                entrada["cargas"] = [
                    {
                        "fecha": carga.fecha.isoformat(),
                        "num_filas": carga.num_filas,
                        "aviso_total": carga.aviso_total,
                        "filas": [
                            _valor_para_archivo(fila) for fila in self.repo.filas_de_carga(carga.id)
                        ],
                    }
                    for carga in self.repo.listar_cargas(fuente.id)
                ]
            fuentes_archivo.append(entrada)
        nodos, conexiones = self.repo.cargar_flujo(proyecto_id)
        clave_nodo = {nodo.id: f"n{indice + 1}" for indice, nodo in enumerate(nodos)}
        nodos_archivo = [
            {
                "clave": clave_nodo[nodo.id],
                "tipo": nodo.tipo,
                "accion": nodo.accion,
                "fuente_clave": clave_fuente.get(nodo.fuente_id) if nodo.fuente_id else None,
                "nombre": nodo.nombre,
                "nombre_propio": nodo.nombre_propio,
                "parametros": _sin_secretos(dict(nodo.parametros)),
                "x": nodo.x,
                "y": nodo.y,
                "padre_clave": clave_nodo.get(nodo.padre_id) if nodo.padre_id else None,
            }
            for nodo in nodos
        ]
        conexiones_archivo = [
            {
                "origen_clave": clave_nodo[conexion.origen_id],
                "destino_clave": clave_nodo[conexion.destino_id],
                "salida": conexion.salida,
                "puerto": conexion.puerto,
                "modo": conexion.modo,
            }
            for conexion in conexiones
            if conexion.origen_id in clave_nodo and conexion.destino_id in clave_nodo
        ]
        salidas = [
            salida
            for salida in self.repo.listar_salidas(proyecto_id)
            if salida.nodo_id in clave_nodo
        ]
        clave_salida = {salida.id: f"s{indice + 1}" for indice, salida in enumerate(salidas)}
        salidas_archivo = [
            {
                "clave": clave_salida[salida.id],
                "nodo_clave": clave_nodo[salida.nodo_id],
                "nombre": salida.nombre,
                "nombre_propio": salida.nombre_propio,
                "esquema": _columnas_a_dicts(salida.esquema),
            }
            for salida in salidas
        ]
        # Fotos congeladas: su detalle apunta a la salida por id de
        # este equipo; en el archivo viaja por clave, como el resto,
        # o al importar la foto quedaba huérfana y el histórico de la
        # salida importada salía vacío aunque la foto viajara.
        for entrada in fuentes_archivo:
            detalle = entrada.get("detalle") or {}
            if entrada.get("origen") == "foto" and detalle.get("salida_id"):
                detalle = dict(detalle)
                detalle["salida_clave"] = clave_salida.get(str(detalle.pop("salida_id")))
                entrada["detalle"] = detalle
        # Banco de construcción: viaja declarativo, sin código
        # libre y sin resultados. Las salidas referenciadas viajan por
        # clave, como los informes. Las tarjetas enviadas desde el
        # banco viajan vinculadas a su pieza por clave; una
        # tarjeta sin origen viaja con su nombre guardado y sin clave.
        piezas_banco, cables_banco = self.repo.cargar_banco(proyecto_id)
        componentes_banco = self.repo.listar_componentes_banco(proyecto_id)
        clave_pieza = {pieza.id: f"p{indice + 1}" for indice, pieza in enumerate(piezas_banco)}
        informes_proyecto = self.repo.listar_informes(proyecto_id)
        # Clave por informe exportado: las piezas del
        # panel apuntan al informe por clave, no por id de este
        # equipo, como salidas y piezas del banco.
        informes_exportados = [
            informe for informe in informes_proyecto
            if informe.tipo == "pieza"
            or informe.salida_id in clave_salida]
        clave_informe = {
            informe.id: f"i{indice + 1}"
            for indice, informe in enumerate(informes_exportados)}
        informes_archivo = [
            {
                "clave": clave_informe[informe.id],
                "salida_clave": clave_salida[informe.salida_id or ""],
                "nombre": informe.nombre,
                "agrupar": list(informe.agrupar),
                "medida": informe.medida,
                "campo_medida": informe.campo_medida,
                "tipo": informe.tipo,
                "parametros": _sin_secretos(dict(informe.parametros)),
            }
            for informe in informes_proyecto
            if informe.tipo != "pieza" and informe.salida_id in clave_salida
        ] + [
            {
                "clave": clave_informe[informe.id],
                "pieza_clave": clave_pieza.get(informe.pieza_id or ""),
                "nombre": informe.nombre,
                "agrupar": [],
                "medida": "pieza",
                "campo_medida": None,
                "tipo": "pieza",
                "parametros": _sin_secretos(dict(informe.parametros)),
            }
            for informe in informes_proyecto
            if informe.tipo == "pieza"
        ]
        hay_tarjetas_pieza = any(informe.tipo == "pieza" for informe in informes_proyecto)

        def parametros_a_archivo(tipo: str, parametros: dict, mapa_claves: dict) -> dict:
            salida = _sin_secretos(dict(parametros))
            if tipo == "elegir_tabla":
                salida_id = str(salida.pop("salida_id", "") or "")
                salida["salida_clave"] = clave_salida.get(salida_id)
            huecos = salida.get("huecos")
            if isinstance(huecos, list):
                salida["huecos"] = [
                    {
                        **hueco,
                        "origen_clave": mapa_claves.get(str(hueco.get("origen_id") or "")),
                    }
                    if isinstance(hueco, dict)
                    else hueco
                    for hueco in huecos
                ]
                for hueco in salida["huecos"]:
                    if isinstance(hueco, dict):
                        hueco.pop("origen_id", None)
            return salida

        banco_archivo = {
            "piezas": [
                {
                    "clave": clave_pieza[pieza.id],
                    "tipo": pieza.tipo,
                    "nombre": pieza.nombre,
                    "parametros": parametros_a_archivo(pieza.tipo, pieza.parametros, clave_pieza),
                    "x": pieza.x,
                    "y": pieza.y,
                }
                for pieza in piezas_banco
            ],
            "cables": [
                {
                    "origen_clave": clave_pieza[cable.origen_id],
                    "destino_clave": clave_pieza[cable.destino_id],
                    "puerto_origen": cable.puerto_origen,
                    "puerto_destino": cable.puerto_destino,
                    "salida": cable.salida,
                    "modo": cable.modo,
                }
                for cable in cables_banco
                if cable.origen_id in clave_pieza and cable.destino_id in clave_pieza
            ],
            "componentes": [
                {
                    "nombre": componente.nombre,
                    "piezas": [
                        {
                            "clave": dato.get("clave"),
                            "tipo": dato.get("tipo"),
                            "nombre": dato.get("nombre"),
                            "parametros": parametros_a_archivo(
                                str(dato.get("tipo") or ""),
                                dict(dato.get("parametros") or {}),
                                {
                                    str(item.get("clave") or ""): item.get("clave")
                                    for item in componente.definicion.get("piezas") or []
                                    if isinstance(item, dict)
                                },
                            ),
                            "x": dato.get("x"),
                            "y": dato.get("y"),
                        }
                        for dato in componente.definicion.get("piezas") or []
                        if isinstance(dato, dict)
                    ],
                    "cables": [
                        dict(dato)
                        for dato in componente.definicion.get("cables") or []
                        if isinstance(dato, dict)
                    ],
                }
                for componente in componentes_banco
            ],
        }
        hay_banco = bool(piezas_banco or componentes_banco)
        # Programaciones: viajan como horario en llano, sin historial.
        # Al importar entran pausadas: una copia no empieza a
        # ejecutarse sola en otro equipo sin que nadie lo active.
        # La carpeta destino no viaja (es una ruta de este
        # equipo o de este servidor y la decisión de personales no
        # se hereda en silencio en otro sitio); se declara en el
        # archivo para volver a declararla en el destino.
        programaciones_archivo = [
            {
                "nombre": programacion.nombre,
                "frecuencia": programacion.horario.frecuencia,
                "hora": programacion.horario.hora_texto,
                "horas": programacion.horario.horas_texto,
                "dia_semana": programacion.horario.dia_semana,
                "dia_mes": programacion.horario.dia_mes,
                **({"destino_carpeta": {
                    "viaja": False,
                    "declaracion": (
                        "La carpeta destino de esta programación no "
                        "viaja en el archivo: es una ruta de aquel "
                        "equipo o servidor. Vuelve a declararla en "
                        "«6 · Programar» si quieres que deje el "
                        "archivo fechado también aquí."),
                }} if programacion.destino is not None else {}),
            }
            for programacion in self.repo.listar_programaciones(proyecto_id)
        ]
        # Marcas de personales: viajan con el proyecto,
        # sin valores. Una marca corrupta no viaja disfrazada: se
        # declara en el archivo y en la actividad para revisarla.
        marcas_todas = self._marcas_personales(proyecto_id)
        marcas_archivo = [
            {
                "nombre": marca["nombre"],
                "estado": marca["estado"],
                "origen": marca["origen"],
                "fecha": marca["fecha"],
                "creada_en": marca["creada_en"],
            }
            for marca in marcas_todas
            if not marca.get("corrupta")
            and _marca_personal_valida(marca)]
        marcas_corruptas = len(marcas_todas) - len(marcas_archivo)
        # Paneles del Dashboard: viaja la definición
        # con referencias reasignadas a claves (informe, salida de
        # la receta y del arranque); no viajan fotos históricas,
        # versiones, actividad, registro ni resultados. Una
        # referencia rota se declara en su hueco como texto, no
        # tumba el proyecto. Sin datos pedidos, las piezas propias
        # de gráfico/tabla viajan sin sus filas/puntos y un filtro
        # sobre columna personal sin opciones ni selección.
        paneles_proyecto = self.repo.listar_paneles_dashboard(proyecto_id)
        personales_panel = {
            decision["nombre_normalizado"]
            for decision in resolver_personales(
                [columna.nombre for fuente in fuentes
                 for columna in fuente.columnas]
                + [columna.nombre for salida in salidas
                   for columna in salida.esquema],
                marcas_todas)
            if decision.get("personal")}

        def pieza_a_archivo(pieza: dict) -> dict:
            pieza = deepcopy(pieza)
            informe_id = pieza.pop("informe_id", None)
            if informe_id is not None:
                clave = clave_informe.get(str(informe_id))
                if clave is None:
                    return {
                        "id": pieza.get("id"),
                        "tipo": "texto",
                        "titulo": pieza.get("titulo"),
                        "posicion": pieza.get("posicion"),
                        "bloqueada": False,
                        "datos": {"texto": (
                            "Esta pieza apuntaba a un resultado que "
                            "no viaja en este archivo: enlázala aquí "
                            "con «Añadir una pieza». El resto del "
                            "panel sigue igual.")},
                        "opciones": {},
                    }
                pieza["informe_clave"] = clave
            opciones = pieza.get("opciones") or {}
            receta = opciones.get("arranque") if isinstance(
                opciones, dict) else None
            if isinstance(receta, dict) and receta.get("salida_id"):
                receta = dict(receta)
                clave_sal = clave_salida.get(str(receta.pop("salida_id")))
                if clave_sal is None:
                    return {
                        "id": pieza.get("id"),
                        "tipo": "texto",
                        "titulo": pieza.get("titulo"),
                        "posicion": pieza.get("posicion"),
                        "bloqueada": False,
                        "datos": {"texto": (
                            "Esta pieza calculaba desde una salida "
                            "que no viaja en este archivo: enlázala "
                            "aquí con «Añadir una pieza». El resto "
                            "del panel sigue igual.")},
                        "opciones": {},
                    }
                receta["salida_clave"] = clave_sal
                opciones = dict(opciones)
                opciones["arranque"] = receta
                pieza["opciones"] = opciones
            if not con_datos and informe_id is None:
                datos_pieza = pieza.get("datos") or {}
                if pieza.get("tipo") == "grafico" and isinstance(
                        datos_pieza, dict):
                    datos_pieza = dict(datos_pieza)
                    datos_pieza["puntos"] = []
                    datos_pieza["tabla_exacta"] = None
                    pieza["datos"] = datos_pieza
                elif pieza.get("tipo") == "tabla" and isinstance(
                        datos_pieza, dict):
                    datos_pieza = dict(datos_pieza)
                    datos_pieza["filas"] = []
                    pieza["datos"] = datos_pieza
                elif pieza.get("tipo") == "filtro" and isinstance(
                        datos_pieza, dict):
                    columna_filtro = (
                        (receta or {}).get("columna")
                        if isinstance(receta, dict) else None)
                    if columna_filtro and normalizar_nombre_columna(
                            str(columna_filtro)) in personales_panel:
                        datos_pieza = dict(datos_pieza)
                        datos_pieza["opciones"] = []
                        datos_pieza["seleccion"] = None
                        pieza["datos"] = datos_pieza
            return _sin_secretos(pieza)

        paneles_archivo = []
        for indice, panel in enumerate(paneles_proyecto):
            definicion = deepcopy(panel["definicion"])
            definicion["piezas"] = [
                pieza_a_archivo(pieza)
                for pieza in definicion.get("piezas") or []]
            definicion["filtros"] = [
                pieza_a_archivo(filtro)
                for filtro in definicion.get("filtros") or []]
            arranque = definicion.get("arranque")
            if isinstance(arranque, dict):
                arranque = dict(arranque)
                salida_arranque = arranque.pop("salida_id", None)
                arranque["salida_clave"] = (
                    clave_salida.get(str(salida_arranque))
                    if salida_arranque else None)
                interaccion = arranque.get("interaccion")
                if isinstance(interaccion, dict) and (
                        "aviso_recorte" in interaccion):
                    # Historia: el episodio del aviso no viaja.
                    interaccion = dict(interaccion)
                    interaccion.pop("aviso_recorte", None)
                    arranque["interaccion"] = interaccion or None
                definicion["arranque"] = arranque
            paneles_archivo.append({
                "clave": f"d{indice + 1}",
                "nombre": panel["nombre"],
                "orden": panel["orden"],
                "definicion": _sin_secretos(definicion),
            })
        datos = {
            "formato": "etlmaster-proyecto",
            # Versión 6 solo si viajan paneles o marcas de
            # personales; versión 5 solo si hay
            # programaciones; versión 4 solo si hay tarjetas del
            # banco en el dashboard; versión 3 solo si hay banco
            # de construcción; versión 2 solo si hay cajas; si
            # no, sigue la 1, que las versiones anteriores leen
            # tal cual. Con paneles, marcas, programaciones,
            # tarjeta, banco o caja, una versión antigua falla en
            # llano en vez de importar a medias en silencio.
            "version": 6
            if marcas_archivo or paneles_archivo
            else 5
            if programaciones_archivo
            else 4
            if hay_tarjetas_pieza
            else 3
            if hay_banco
            else 2
            if any(nodo.tipo == "repetir" for nodo in nodos)
            else 1,
            "exportado_en": ahora.isoformat(),
            "con_datos": bool(con_datos),
            "proyecto": {"nombre": proyecto.nombre, "descripcion": proyecto.descripcion},
            "fuentes": fuentes_archivo,
            "nodos": nodos_archivo,
            "conexiones": conexiones_archivo,
            "salidas": salidas_archivo,
            "informes": informes_archivo,
        }
        # Los avisos no viajan en el archivo y se declara en el
        # propio archivo: sin reglas, episodios, registro
        # ni resúmenes, y sin valores personales por esta puerta.
        datos["avisos"] = {
            "viajan": False,
            "declaracion": (
                "Los avisos no viajan en este archivo: reglas, "
                "episodios, registro y resúmenes quedan en el "
                "proyecto original; al importar, el proyecto "
                "empieza sin vigilar ninguna cifra."),
        }
        if hay_banco:
            datos["banco"] = banco_archivo
        if programaciones_archivo:
            datos["programaciones"] = programaciones_archivo
        if marcas_archivo:
            datos["marcas_personales"] = marcas_archivo
        if paneles_archivo:
            datos["paneles"] = paneles_archivo
            datos["paneles_declaracion"] = (
                "Viajan los paneles (definición) y las marcas de "
                "personales. No viajan fotos históricas, versiones "
                "del panel, actividad, registro ni resultados: "
                "son historia de ese equipo. Los datos cargados "
                + ("viajan porque se pidieron, personales "
                   "incluidos si los hay."
                   if con_datos else
                   "no viajan: las cifras se recalculan al cargar "
                   "y ejecutar en el destino."))
        else:
            # Sin paneles no hace falta la clave de informe: el
            # archivo queda como lo leían las versiones anteriores.
            for entrada in informes_archivo:
                entrada.pop("clave", None)
        if marcas_corruptas:
            datos["marcas_personales_no_viajan"] = (
                f"{marcas_corruptas} marca(s) de personales no "
                "se entendían y no viajan en este archivo: "
                "revísalas en el proyecto original.")
        contenido = json.dumps(datos, ensure_ascii=False, indent=2, allow_nan=False).encode("utf-8")
        fecha = ahora.astimezone(ZoneInfo("Europe/Madrid")).strftime("%Y-%m-%d")
        nombre = _nombre_descarga(f"{proyecto.nombre} {fecha}", "etlmaster")
        # Sin espacio para la línea, el archivo ya
        # generado se entrega y el fallo se declara al listar.
        self._actividad_segura(
            proyecto_id,
            "Proyecto exportado a un archivo .etlmaster "
            + ("con los datos cargados." if con_datos else "solo con los pasos, sin datos.")
            + (f" Viajan {len(paneles_archivo)} panel(es) del "
               "Dashboard con su definición; fotos históricas, "
               "actividad, registro y resultados no viajan."
               if paneles_archivo else "")
            + (f" Viajan {len(marcas_archivo)} marca(s) de "
               "personales confirmadas, sin valores."
               if marcas_archivo else "")
            + (f" {marcas_corruptas} marca(s) no se entendían "
               "y no viajan: revísalas."
               if marcas_corruptas else "")
            + " Los avisos no viajan en el archivo: quedan en "
            "este proyecto.",
            ahora,
        )
        # Exportar el proyecto también queda firmado,
        # declarando si viajan los datos cargados (con sus
        # personales) o solo los pasos.
        self._hecho_registro_seguro(
            "exportacion",
            "Proyecto exportado a un archivo .etlmaster "
            + ("con los datos cargados, personales incluidos."
               if con_datos else
               "solo con los pasos, sin datos ni personales."),
            proyecto_id=proyecto_id, fecha=ahora,
            detalle={"formato": "etlmaster",
                     "personales_incluidos": bool(con_datos),
                     "paneles": bool(paneles_archivo),
                     "datos": bool(con_datos)})
        return contenido, nombre, "application/json; charset=utf-8"

    @staticmethod
    def _lista_de_archivo(datos: dict, clave: str, papel: str) -> list:
        """Lista de una sección del archivo importado, validada en llano.

        Args:
            datos: contenido JSON del archivo.
            clave: sección pedida (fuentes, nodos…).
            papel: cómo llamar a la sección en el error.

        Returns:
            La lista; vacía si la sección no viene.

        Raises:
            ValueError: si la sección viene pero no es una lista.
        """
        valor = datos.get(clave, [])
        if not isinstance(valor, list):
            raise ValueError(
                f"Ese archivo trae {papel} con una forma que no encaja. No se ha importado nada."
            )
        return valor

    @staticmethod
    def _columnas_de_archivo(crudas: Any, papel: str) -> tuple[Columna, ...]:
        """Columnas de una fuente o esquema del archivo, validadas.

        Args:
            crudas: lista de {nombre, tipo} tal cual viene.
            papel: de qué son las columnas, para el error en llano.

        Returns:
            Tupla de Columna sin nombres repetidos.

        Raises:
            ValueError: si alguna columna no encaja o se repite.
        """
        if crudas is None:
            return ()
        if not isinstance(crudas, list):
            raise ValueError(
                f"Ese archivo trae las columnas de {papel} con una forma "
                "que no encaja. No se ha importado nada."
            )
        columnas: list[Columna] = []
        vistos: set[str] = set()
        for cruda in crudas:
            if not isinstance(cruda, dict):
                raise ValueError(
                    f"Ese archivo trae una columna de {papel} que no se "
                    "entiende. No se ha importado nada."
                )
            try:
                columna = Columna(cruda.get("nombre"), cruda.get("tipo"))
            except (TypeError, ValueError):
                raise ValueError(
                    f"Ese archivo trae una columna de {papel} con nombre o "
                    "tipo que no encaja. No se ha importado nada."
                ) from None
            if columna.nombre.casefold() in vistos:
                raise ValueError(
                    f"Ese archivo trae dos columnas llamadas «{columna.nombre}» "
                    f"en {papel}. No se ha importado nada."
                )
            vistos.add(columna.nombre.casefold())
            columnas.append(columna)
        return tuple(columnas)

    @staticmethod
    def _fecha_de_archivo(cruda: Any, papel: str, ahora: datetime) -> datetime:
        """Fecha de una carga del archivo, o el momento de importar.

        Args:
            cruda: fecha ISO tal cual viene, o ``None`` si no viene.
            papel: de qué es la fecha, para el error en llano.
            ahora: instante de la importación, si la fecha no viene.

        Returns:
            Datetime consciente de zona en UTC.

        Raises:
            ValueError: si la fecha viene pero no se entiende.
        """
        if cruda is None:
            return ahora
        if not isinstance(cruda, str):
            raise ValueError(
                f"Ese archivo trae {papel} con una fecha que no se "
                "entiende. No se ha importado nada."
            )
        try:
            fecha = datetime.fromisoformat(cruda.replace("Z", "+00:00"))
        except ValueError:
            raise ValueError(
                f"Ese archivo trae {papel} con una fecha que no se "
                "entiende. No se ha importado nada."
            ) from None
        if fecha.tzinfo is None:
            fecha = fecha.replace(tzinfo=UTC)
        return fecha.astimezone(UTC)

    @staticmethod
    def _entero_de_archivo(crudo: Any, papel: str) -> int:
        """Entero no negativo del archivo (avisos de una carga).

        Args:
            crudo: valor tal cual viene, o ``None`` si no viene.
            papel: qué cuenta el número, para el error en llano.

        Returns:
            El entero; 0 si no viene.

        Raises:
            ValueError: si viene pero no es un entero no negativo.
        """
        if crudo is None:
            return 0
        if isinstance(crudo, bool) or not isinstance(crudo, int) or crudo < 0:
            raise ValueError(
                f"Ese archivo trae {papel} con un número que no encaja. No se ha importado nada."
            )
        return crudo

    def _nombre_importado_libre(self, nombre: str) -> tuple[str, bool]:
        """Nombre con el que entrará un proyecto importado, sin pisar.

        Args:
            nombre: nombre que trae el archivo.

        Returns:
            Par (nombre final, si el original ya estaba): si ya hay un
            proyecto con ese nombre entra como «Nombre (importado)» y
            numerado si hace falta; nunca sobrescribe.
        """
        ocupados = {proyecto.nombre.casefold() for proyecto in self.repo.listar_proyectos()}
        if nombre.casefold() not in ocupados:
            return nombre, False
        numero = 1
        while True:
            sufijo = " (importado)" if numero == 1 else f" (importado {numero})"
            candidato = f"{nombre[: 200 - len(sufijo)]}{sufijo}"
            if candidato.casefold() not in ocupados:
                return candidato, True
            numero += 1

    def revisar_importacion(self, contenido: bytes) -> dict:
        """Revisa un archivo .etlmaster sin crear nada.

        Args:
            contenido: bytes del archivo subido.

        Returns:
            Dict {nombre, descripcion, con_datos, num_fuentes, num_pasos,
            num_salidas, num_informes, total_filas, filas_vigentes,
            filas_historicas, fuentes, avisos} para la pantalla de
            revisión previa a importar. Vigentes son las de la última
            carga de cada fuente; históricas, las de cargas anteriores.

        Raises:
            ValueError: en llano si el archivo no es un proyecto válido.
        """
        analisis = self._analizar_archivo_proyecto(contenido)
        return {
            "nombre": analisis["nombre"],
            "descripcion": analisis["descripcion"],
            "con_datos": analisis["con_datos"],
            "num_fuentes": len(analisis["fuentes"]),
            "num_pasos": sum(1 for nodo in analisis["nodos"] if nodo.tipo == "accion"),
            "num_salidas": len(analisis["salidas"]),
            "num_informes": len(analisis["informes"]),
            "num_piezas_banco": len(analisis.get("banco_piezas") or []),
            "num_programaciones": len(analisis.get("programaciones") or []),
            "num_marcas_personales": len(
                analisis.get("marcas_personales") or []),
            "num_paneles": len(
                analisis.get("paneles_dashboard") or []),
            "total_filas": analisis["total_filas"],
            "filas_vigentes": analisis["filas_vigentes"],
            "filas_historicas": analisis["filas_historicas"],
            "fuentes": [fuente.nombre for fuente, _cargas in analisis["fuentes"]],
            "avisos": analisis["avisos"],
        }

    @_con_cerrojo
    def importar_proyecto(self, contenido: bytes) -> dict:
        """Importa un archivo .etlmaster como proyecto nuevo.

        Nunca sobrescribe (nombre repetido entra como «(importado)»),
        remapea todos los ids y no ejecuta nada: sin ejecuciones y con
        las salidas «sin ejecutar». Las fuentes sin datos quedan
        registradas sin cargas, como al duplicar solo los pasos. Todo o
        nada: la validación entera va antes de guardar.

        Args:
            contenido: bytes del archivo subido.

        Returns:
            Resumen de tarjeta del proyecto importado.

        Raises:
            ValueError: en llano si el archivo no es válido; no se crea
                nada.
        """
        analisis = self._analizar_archivo_proyecto(contenido)
        proyecto = analisis["proyecto"]
        try:
            self.repo.guardar_proyecto(proyecto)
            for fuente, cargas in analisis["fuentes"]:
                self.repo.guardar_fuente(fuente)
                for carga, filas in cargas:
                    self.repo.guardar_carga(carga, filas)
            self.repo.guardar_flujo(proyecto.id, analisis["nodos"], analisis["conexiones"])
            self.repo.guardar_salidas(proyecto.id, analisis["salidas"])
            for informe in analisis["informes"]:
                self.repo.guardar_informe(informe)
            if analisis.get("banco_piezas") or analisis.get("banco_cables"):
                self.repo.guardar_banco(
                    proyecto.id,
                    analisis["banco_piezas"],
                    analisis["banco_cables"],
                )
            for componente in analisis.get("banco_componentes") or []:
                self.repo.guardar_componente_banco(componente)
            for programacion in analisis.get("programaciones") or []:
                self.repo.guardar_programacion(programacion)
            if analisis.get("marcas_personales"):
                self.repo.guardar_marcas_personales_dashboard(
                    proyecto.id, analisis["marcas_personales"])
            for panel in analisis.get("paneles_dashboard") or []:
                self.repo.guardar_panel_dashboard(panel)
        except Exception:
            # Todo o nada también si falla al guardar: fuera lo a medias.
            with contextlib.suppress(Exception):
                self.repo.borrar_proyecto(proyecto.id)
            raise
        con_datos = analisis["con_datos"] and analisis["total_filas"] > 0
        self._registrar_actividad(
            proyecto.id,
            "Proyecto importado desde un archivo .etlmaster "
            + ("con sus datos cargados." if con_datos else "solo con los pasos, sin datos.")
            + (f" Entran {len(analisis.get('paneles_dashboard') or [])} "
               "panel(es) del Dashboard con su definición; fotos "
               "históricas, actividad, registro y resultados no "
               "viajaban."
               if analisis.get("paneles_dashboard") else "")
            + (f" Entran {len(analisis.get('marcas_personales') or [])} "
               "marca(s) de personales confirmadas, sin valores."
               if analisis.get("marcas_personales") else "")
            + " No se ha ejecutado nada. Los avisos no viajan "
            "en el archivo: este proyecto empieza sin vigilar "
            "ninguna cifra.",
            self._ahora(),
        )
        self._hecho_registro_seguro(
            "importacion",
            "Proyecto importado desde un archivo .etlmaster "
            + ("con sus datos cargados, personales incluidos."
               if con_datos else "solo con los pasos, sin datos.")
            + (" Traía paneles del Dashboard."
               if analisis.get("paneles_dashboard")
               else " Sin paneles del Dashboard.")
            + " No se ha ejecutado nada.",
            proyecto_id=proyecto.id,
            detalle={"formato": "etlmaster",
                     "paneles": bool(
                         analisis.get("paneles_dashboard")),
                     "datos": bool(con_datos),
                     "personales_incluidos": bool(con_datos)})
        resumen_importado = self._resumen_proyecto(proyecto)
        resumen_importado["avisos_declaracion"] = (
            "Los avisos no viajan en el archivo .etlmaster: "
            "este proyecto empieza sin vigilar ninguna cifra.")
        return resumen_importado
