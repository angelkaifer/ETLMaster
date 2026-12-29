"""Análisis del archivo de proyecto antes de importarlo.

Se lee entero y se valida pieza a pieza; si algo no encaja se
dice en llano y no se crea ningún proyecto a medias.
"""

import hashlib
from copy import deepcopy
from typing import Any

from etlmaster.banco_r import banco as banco_mod
from etlmaster.dashboard.exportacion import (
    ESTADOS_MARCA_PERSONAL,
    LIMITE_MARCAS_PERSONALES_PROYECTO,
    ORIGENES_MARCA_PERSONAL,
    normalizar_nombre_columna,
)
from etlmaster.dashboard.paneles_definicion import MAX_PANELES_PROYECTO, validar_definicion
from etlmaster.dominio.dominio import Carga, Conexion, Fuente, Nodo, Proyecto, Salida
from etlmaster.dominio.informes import Informe
from etlmaster.dominio.piezas_banco import CableBanco, ComponenteBanco, PiezaBanco
from etlmaster.dominio.programadas import Programacion
from etlmaster.dominio.validaciones import TextoNoSanoError
from etlmaster.entrada.formatos_delimitado import (
    ClaveJsonDuplicadaError,
    cargar_json_sin_duplicadas,
)
from etlmaster.trabajo.flujo_validacion import validar_flujo
from etlmaster.trabajo.nodos import existe_accion

from .comun import _coordenada, _nuevo_id, _plural
from .plantillas_contexto import _marcar_cuarentena
from .resumenes import _valor_de_archivo
from .secretos import _sin_secretos


class _ProyectosImportar:
    def _analizar_archivo_proyecto(self, contenido: bytes) -> dict:
        """Lee y valida entero un archivo .etlmaster, sin guardar nada.

        Todo o nada: se construyen en memoria el proyecto y todas sus
        piezas con ids nuevos ya remapeados; si algo no encaja (forma,
        referencias, un paso que esta versión no conoce) se falla en
        llano antes de tocar el repositorio. Los pasos retirados
        conocidos entran tal cual o convertidos por la migración, con
        aviso. Las credenciales que un archivo pudiera traer se quitan
        al entrar, igual que no salen al exportar.

        Args:
            contenido: bytes del archivo subido.

        Returns:
            Dict con las piezas listas para guardar y los avisos en
            llano de la revisión.

        Raises:
            ValueError: en lenguaje llano si el archivo no es un proyecto
                exportado válido; no se ha creado nada.
        """
        try:
            texto = contenido.decode("utf-8-sig")
            # Sin claves repetidas: con json.loads a secas, un archivo
            # artesanal con «nombre» dos veces se quedaba con el último
            # y el otro valor se perdía sin aviso (mismo control que la
            # llegada de datos).
            datos = cargar_json_sin_duplicadas(texto)
        except ClaveJsonDuplicadaError as fallo:
            raise ValueError(
                f"Ese archivo trae la clave «{fallo.clave}» repetida y un "
                "valor taparía al otro. Deja una sola en el archivo y "
                "vuelve a subirlo. No se ha importado nada."
            ) from None
        except TextoNoSanoError as fallo:
            # Surrogate suelto, nulo o control en cualquier texto del
            # archivo (la elección guardada, un nombre, un dato): no
            # se puede guardar tal cual y no se sanea en silencio
            # cambiando la elección o el nombre. Rechazo entero
            # antes de construir ni guardar nada, en llano y con la
            # salida, en vez del error crudo del códec al persistir.
            que = ("el nombre del campo" if fallo.es_clave
                   else "el texto")
            raise ValueError(
                f"Ese archivo trae en «{fallo.ruta}» {que} con "
                "caracteres que no se pueden guardar (un carácter "
                "suelto o de control), así que no vale tal cual. "
                "Vuelve a exportar el proyecto desde el equipo de "
                "origen o corrige ese campo en el archivo y vuelve "
                "a subirlo. No se ha importado nada."
            ) from None
        except RecursionError:
            raise ValueError(
                "Ese archivo está anidado demasiado profundo para leerlo. No se ha importado nada."
            ) from None
        except (UnicodeDecodeError, ValueError, AttributeError):
            raise ValueError(
                "Ese archivo no es un proyecto de ETLMaster (.etlmaster): "
                "exporta un proyecto y sube ese archivo. No se ha importado nada."
            ) from None
        if not isinstance(datos, dict) or datos.get("formato") != "etlmaster-proyecto":
            raise ValueError(
                "Ese archivo no es un proyecto de ETLMaster (.etlmaster): "
                "exporta un proyecto y sube ese archivo. No se ha importado nada."
            )
        version = datos.get("version")
        if version not in (1, 2, 3, 4, 5, 6):
            raise ValueError(
                "Ese archivo es de otra versión del formato de proyecto y "
                "esta versión de ETLMaster no sabe leerlo. No se ha importado nada."
            )
        con_datos = datos.get("con_datos", False)
        if not isinstance(con_datos, bool):
            raise ValueError(
                "Ese archivo no dice bien si lleva datos o solo los pasos. No se ha importado nada."
            )
        datos_proyecto = datos.get("proyecto")
        if not isinstance(datos_proyecto, dict):
            raise ValueError("Ese archivo no trae el nombre del proyecto. No se ha importado nada.")
        nombre = self._nombre_proyecto_limpio(str(datos_proyecto.get("nombre") or ""))
        descripcion = datos_proyecto.get("descripcion") or ""
        if not isinstance(descripcion, str):
            raise ValueError(
                "Ese archivo trae la descripción del proyecto con una forma "
                "que no encaja. No se ha importado nada."
            )
        ahora = self._ahora()
        nombre_final, nombre_repetido = self._nombre_importado_libre(nombre)
        proyecto = Proyecto(
            id=_nuevo_id(), nombre=nombre_final, creado_en=ahora, descripcion=descripcion
        )

        fuentes: list[tuple[Fuente, list[tuple[Carga, list[dict]]]]] = []
        por_clave_fuente: dict[str, Fuente] = {}
        nombres_fuente: set[str] = set()
        total_filas = 0
        for cruda in self._lista_de_archivo(datos, "fuentes", "las fuentes"):
            if not isinstance(cruda, dict):
                raise ValueError(
                    "Ese archivo trae una fuente que no se entiende. No se ha importado nada."
                )
            clave = cruda.get("clave")
            nombre_fuente = cruda.get("nombre")
            if not isinstance(clave, str) or not clave or clave in por_clave_fuente:
                raise ValueError(
                    "Ese archivo trae fuentes con claves repetidas o vacías. "
                    "No se ha importado nada."
                )
            if not isinstance(nombre_fuente, str) or not nombre_fuente.strip():
                raise ValueError("Ese archivo trae una fuente sin nombre. No se ha importado nada.")
            if nombre_fuente.casefold() in nombres_fuente:
                raise ValueError(
                    f"Ese archivo trae dos fuentes llamadas «{nombre_fuente}». "
                    "No se ha importado nada."
                )
            nombres_fuente.add(nombre_fuente.casefold())
            columnas = self._columnas_de_archivo(
                cruda.get("columnas"), f"la fuente «{nombre_fuente}»"
            )
            detalle_crudo = cruda.get("detalle") or {}
            if not isinstance(detalle_crudo, dict):
                raise ValueError(
                    f"Ese archivo trae el detalle de la fuente «{nombre_fuente}» "
                    "con una forma que no encaja. No se ha importado nada."
                )
            detalle = _sin_secretos(detalle_crudo)
            # Una ruta vigilada importada apuntaría a un archivo de
            # otro equipo o servidor: se declara aquí, no
            # viaja dentro del archivo del proyecto. La llave
            # guardada tampoco viaja: un archivo que trajera
            # el metadato no finge una llave puesta aquí.
            detalle.pop("ruta_vigilada", None)
            detalle.pop("llave_guardada", None)
            detalle.pop("llave_guardada_en", None)
            origen = cruda.get("origen") or "archivo"
            fuente_id = _nuevo_id()
            cargas: list[tuple[Carga, list[dict]]] = []
            if con_datos:
                for carga_cruda in self._lista_de_archivo(cruda, "cargas", "las cargas"):
                    if not isinstance(carga_cruda, dict):
                        raise ValueError(
                            f"Ese archivo trae una carga de «{nombre_fuente}» que "
                            "no se entiende. No se ha importado nada."
                        )
                    filas_crudas = carga_cruda.get("filas") or []
                    if not isinstance(filas_crudas, list) or not all(
                        isinstance(fila, dict) for fila in filas_crudas
                    ):
                        raise ValueError(
                            f"Ese archivo trae filas de «{nombre_fuente}» con una "
                            "forma que no encaja. No se ha importado nada."
                        )
                    filas = [_valor_de_archivo(fila) for fila in filas_crudas]
                    total_filas += len(filas)
                    cargas.append(
                        (
                            Carga(
                                id=_nuevo_id(),
                                fuente_id=fuente_id,
                                fecha=self._fecha_de_archivo(
                                    carga_cruda.get("fecha"),
                                    f"una carga de «{nombre_fuente}»",
                                    ahora,
                                ),
                                num_filas=len(filas),
                                aviso_total=self._entero_de_archivo(
                                    carga_cruda.get("aviso_total"),
                                    f"los avisos de una carga de «{nombre_fuente}»",
                                ),
                            ),
                            filas,
                        )
                    )
            identidad = ""
            if origen in ("api", "url") and detalle.get("direccion"):
                identidad = f"{origen}|{str(detalle['direccion']).rstrip('/')}"
            elif origen == "sheets" and detalle.get("hoja_id"):
                identidad = f"sheets|{detalle['hoja_id']}|{detalle.get('pestana', '')}"
            elif origen == "base_datos" and detalle.get("tabla"):
                identidad = (
                    f"bd|{detalle.get('tipo', '')}|{detalle.get('servidor', '')}|"
                    f"{detalle.get('puerto') or ''}|{detalle.get('base_datos', '')}|"
                    f"{detalle['tabla']}"
                )
            filas_ultima = cargas[-1][1] if cargas else []
            huella = hashlib.sha256(
                repr((nombre_fuente, [c.nombre for c in columnas], filas_ultima)).encode(
                    "utf-8", "replace"
                )
            ).hexdigest()
            try:
                fuente = Fuente(
                    id=fuente_id,
                    proyecto_id=proyecto.id,
                    nombre=nombre_fuente,
                    tipo_archivo=str(cruda.get("tipo_archivo") or "csv"),
                    huella_sha256=huella,
                    columnas=columnas,
                    creado_en=ahora,
                    origen=str(origen),
                    identidad=identidad,
                    detalle=detalle,
                )
            except (TypeError, ValueError):
                raise ValueError(
                    f"Ese archivo trae la fuente «{nombre_fuente}» con un origen "
                    "o tipo que no encaja. No se ha importado nada."
                ) from None
            por_clave_fuente[clave] = fuente
            fuentes.append((fuente, cargas))

        nodos: list[Nodo] = []
        por_clave_nodo: dict[str, Nodo] = {}
        for crudo in self._lista_de_archivo(datos, "nodos", "los pasos del lienzo"):
            if not isinstance(crudo, dict):
                raise ValueError(
                    "Ese archivo trae un paso del lienzo que no se entiende. "
                    "No se ha importado nada."
                )
            clave = crudo.get("clave")
            if not isinstance(clave, str) or not clave or clave in por_clave_nodo:
                raise ValueError(
                    "Ese archivo trae pasos con claves repetidas o vacías. No se ha importado nada."
                )
            tipo = crudo.get("tipo")
            accion = crudo.get("accion")
            if tipo in ("accion", "repetir"):
                if not existe_accion(accion):
                    raise ValueError(
                        f"Ese archivo trae un paso que esta versión no conoce: "
                        f"«{accion}». Actualiza ETLMaster o quita ese paso del "
                        "proyecto de origen y vuelve a exportarlo. "
                        "No se ha importado nada."
                    )
            elif accion is not None:
                raise ValueError(
                    "Ese archivo trae un paso de fuente o salida con acción, "
                    "y eso no encaja. No se ha importado nada."
                )
            fuente_clave = crudo.get("fuente_clave")
            fuente_id = None
            if fuente_clave is not None:
                fuente_nodo = por_clave_fuente.get(str(fuente_clave))
                if fuente_nodo is None:
                    raise ValueError(
                        "Ese archivo trae un paso de fuente que apunta a una "
                        "fuente que no viene en el archivo. No se ha importado nada."
                    )
                fuente_id = fuente_nodo.id
            parametros = crudo.get("parametros") or {}
            if not isinstance(parametros, dict):
                raise ValueError(
                    "Ese archivo trae un paso con parámetros que no encajan. "
                    "No se ha importado nada."
                )
            try:
                nodo = Nodo(
                    id=_nuevo_id(),
                    proyecto_id=proyecto.id,
                    tipo=str(tipo or ""),
                    accion=accion,
                    fuente_id=fuente_id,
                    nombre=str(crudo.get("nombre") or ""),
                    parametros=_sin_secretos(parametros),
                    x=_coordenada(crudo.get("x")),
                    y=_coordenada(crudo.get("y")),
                    nombre_propio=(
                        bool(crudo["nombre_propio"])
                        if isinstance(crudo.get("nombre_propio"), bool)
                        else None
                    ),
                )
            except (TypeError, ValueError) as error:
                raise ValueError(
                    f"Ese archivo trae un paso que no encaja: {error} No se ha importado nada."
                ) from None
            por_clave_nodo[clave] = nodo
            nodos.append(nodo)
        # Padre de cada paso de dentro, resuelto con todas las claves.
        for crudo, nodo in zip(
            self._lista_de_archivo(datos, "nodos", "los pasos del lienzo"),
            nodos,
            strict=False,
        ):
            padre_clave = crudo.get("padre_clave") if isinstance(crudo, dict) else None
            if padre_clave is not None:
                padre = por_clave_nodo.get(str(padre_clave))
                if padre is None:
                    raise ValueError(
                        "Ese archivo trae un paso dentro de una caja que no "
                        "viene en el archivo. No se ha importado nada."
                    )
                nodo.padre_id = padre.id
        nodos, avisos_migracion = self._migrar_nodos(nodos)
        for nodo in nodos:
            if nodo.accion == "mi_codigo_python":
                codigo_imp = (nodo.parametros or {}).get("codigo")
                if isinstance(codigo_imp, str) and codigo_imp.strip():
                    nodo.parametros = _marcar_cuarentena(dict(nodo.parametros), codigo_imp)

        conexiones: list[Conexion] = []
        for cruda in self._lista_de_archivo(datos, "conexiones", "las conexiones"):
            if not isinstance(cruda, dict):
                raise ValueError(
                    "Ese archivo trae una conexión que no se entiende. No se ha importado nada."
                )
            origen_nodo = por_clave_nodo.get(str(cruda.get("origen_clave")))
            destino_nodo = por_clave_nodo.get(str(cruda.get("destino_clave")))
            if origen_nodo is None or destino_nodo is None:
                raise ValueError(
                    "Ese archivo trae una conexión que apunta a un paso que "
                    "no viene en el archivo. No se ha importado nada."
                )
            puerto = cruda.get("puerto") or 0
            if isinstance(puerto, bool) or not isinstance(puerto, int):
                raise ValueError(
                    "Ese archivo trae una conexión con un puerto que no "
                    "encaja. No se ha importado nada."
                )
            try:
                conexiones.append(
                    Conexion(
                        id=_nuevo_id(),
                        proyecto_id=proyecto.id,
                        origen_id=origen_nodo.id,
                        destino_id=destino_nodo.id,
                        salida=str(cruda.get("salida") or "correcta"),
                        puerto=puerto,
                        modo=str(cruda.get("modo") or "copiar"),
                    )
                )
            except (TypeError, ValueError) as error:
                raise ValueError(
                    f"Ese archivo trae una conexión que no encaja: {error} No se ha importado nada."
                ) from None
        try:
            validar_flujo(nodos, conexiones)
        except ValueError as error:
            raise ValueError(
                f"Ese archivo trae un flujo que no encaja: {error} No se ha importado nada."
            ) from None

        salidas: list[Salida] = []
        por_clave_salida: dict[str, Salida] = {}
        for cruda in self._lista_de_archivo(datos, "salidas", "las salidas"):
            if not isinstance(cruda, dict):
                raise ValueError(
                    "Ese archivo trae una salida que no se entiende. No se ha importado nada."
                )
            clave = cruda.get("clave")
            nodo_salida = por_clave_nodo.get(str(cruda.get("nodo_clave")))
            if not isinstance(clave, str) or not clave or clave in por_clave_salida:
                raise ValueError(
                    "Ese archivo trae salidas con claves repetidas o vacías. "
                    "No se ha importado nada."
                )
            if nodo_salida is None or nodo_salida.tipo != "salida":
                raise ValueError(
                    "Ese archivo trae una salida que no apunta a un paso de "
                    "salida del lienzo. No se ha importado nada."
                )
            try:
                salida = Salida(
                    id=_nuevo_id(),
                    proyecto_id=proyecto.id,
                    nodo_id=nodo_salida.id,
                    nombre=str(cruda.get("nombre") or nodo_salida.nombre),
                    nombre_propio=(
                        bool(cruda["nombre_propio"])
                        if isinstance(cruda.get("nombre_propio"), bool)
                        else nodo_salida.nombre_propio
                    ),
                    esquema=self._columnas_de_archivo(
                        cruda.get("esquema"), f"la salida «{nodo_salida.nombre}»"
                    ),
                    # Archivos antiguos pueden traer
                    # «decision_apartadas» (incluso «incluir»): se ignora
                    # a propósito. La salida importada nace en rechazo
                    # automático, como todas; no se pierden las filas
                    # buenas ni el registro de las que no pasaron, que
                    # se descargan aparte con su motivo tras ejecutar.
                )
            except (TypeError, ValueError) as error:
                raise ValueError(
                    f"Ese archivo trae una salida que no encaja: {error} No se ha importado nada."
                ) from None
            por_clave_salida[clave] = salida
            salidas.append(salida)

        # Fotos congeladas: se reenganchan a la salida importada. Por
        # clave en archivos nuevos; en archivos antiguos, que traían
        # el id del equipo de origen, por el nombre de la salida que
        # la propia foto guarda.
        for fuente, _cargas in fuentes:
            if fuente.origen != "foto":
                continue
            detalle = dict(fuente.detalle)
            salida_clave = detalle.pop("salida_clave", None)
            destino = por_clave_salida.get(str(salida_clave)) if salida_clave else None
            if destino is None and detalle.get("salida_id"):
                nombre_salida = str(detalle.get("salida_nombre") or "")
                destino = next((s for s in salidas if s.nombre == nombre_salida), None)
            if destino is not None:
                detalle["salida_id"] = destino.id
                fuente.detalle = detalle

        informes: list[Informe] = []
        por_clave_informe: dict[str, Informe] = {}
        # Tarjetas del banco (versión 4): se resuelven tras leer el
        # banco, porque su fuente es una pieza, no una salida.
        tarjetas_crudas: list[dict] = []
        for crudo in self._lista_de_archivo(datos, "informes", "los informes"):
            if not isinstance(crudo, dict):
                raise ValueError(
                    "Ese archivo trae un informe que no se entiende. No se ha importado nada."
                )
            if str(crudo.get("tipo") or "informe") == "pieza":
                if version < 4:
                    raise ValueError(
                        "Ese archivo trae una tarjeta del banco pero dice "
                        "ser de una versión anterior del formato: no "
                        "encaja y no se ha importado nada."
                    )
                if crudo.get("salida_clave") is not None:
                    raise ValueError(
                        "Ese archivo trae una tarjeta del banco que "
                        "también apunta a una salida: cada tarjeta tiene "
                        "exactamente una fuente. No se ha importado nada."
                    )
                tarjetas_crudas.append(crudo)
                continue
            if crudo.get("pieza_clave") is not None:
                raise ValueError(
                    "Ese archivo trae un informe que también apunta a "
                    "una pieza del banco: cada tarjeta tiene exactamente "
                    "una fuente. No se ha importado nada."
                )
            salida_informe = por_clave_salida.get(str(crudo.get("salida_clave")))
            if salida_informe is None:
                raise ValueError(
                    "Ese archivo trae un informe que apunta a una salida que "
                    "no viene en el archivo. No se ha importado nada."
                )
            agrupar = crudo.get("agrupar") or []
            if not isinstance(agrupar, list) or not all(
                isinstance(campo, str) for campo in agrupar
            ):
                raise ValueError(
                    "Ese archivo trae un informe con la agrupación que no "
                    "encaja. No se ha importado nada."
                )
            parametros = crudo.get("parametros") or {}
            if not isinstance(parametros, dict):
                raise ValueError(
                    "Ese archivo trae un informe con parámetros que no "
                    "encajan. No se ha importado nada."
                )
            campo_medida = crudo.get("campo_medida")
            try:
                informe_nuevo = Informe(
                        id=_nuevo_id(),
                        proyecto_id=proyecto.id,
                        salida_id=salida_informe.id,
                        nombre=str(crudo.get("nombre") or ""),
                        agrupar=tuple(agrupar),
                        medida=str(crudo.get("medida") or "contar"),
                        campo_medida=str(campo_medida) if campo_medida else None,
                        creado_en=ahora,
                        tipo=str(crudo.get("tipo") or "informe"),
                        parametros=_sin_secretos(parametros),
                )
                informes.append(informe_nuevo)
                clave_informe_cruda = crudo.get("clave")
                if clave_informe_cruda is not None:
                    if (not isinstance(clave_informe_cruda, str)
                            or not clave_informe_cruda
                            or clave_informe_cruda in por_clave_informe):
                        raise ValueError(
                            "Ese archivo trae informes con claves "
                            "repetidas o vacías. No se ha importado nada.")
                    por_clave_informe[clave_informe_cruda] = informe_nuevo
            except (TypeError, ValueError) as error:
                if "claves" in str(error):
                    raise
                raise ValueError(
                    f"Ese archivo trae un informe que no encaja: {error} No se ha importado nada."
                ) from None

        # Banco de construcción (versión 3): declarativo, sin código
        # libre. Todo o nada igual que el resto: si una pieza, un cable
        # o una referencia no encaja, no se importa nada.
        banco_piezas: list[PiezaBanco] = []
        banco_cables: list[CableBanco] = []
        banco_componentes: list[ComponenteBanco] = []
        por_clave_pieza: dict[str, PiezaBanco] = {}
        banco_crudo = datos.get("banco")
        if banco_crudo is not None and version < 3:
            raise ValueError(
                "Ese archivo trae un banco de construcción pero dice ser de "
                "una versión anterior del formato: no encaja y no se ha "
                "importado nada."
            )
        if banco_crudo is not None:
            if not isinstance(banco_crudo, dict):
                raise ValueError(
                    "Ese archivo trae el banco de construcción con una forma "
                    "que no encaja. No se ha importado nada."
                )

            def parametros_de_archivo(
                tipo: str, crudos: Any, mapa_claves: dict, papel: str
            ) -> dict:
                if crudos is None:
                    crudos = {}
                if not isinstance(crudos, dict):
                    raise ValueError(
                        f"Ese archivo trae {papel} con parámetros que no "
                        "encajan. No se ha importado nada."
                    )
                parametros = _sin_secretos(dict(crudos))
                if tipo == "elegir_tabla":
                    salida_clave = parametros.pop("salida_clave", None)
                    if salida_clave is None:
                        parametros["salida_id"] = ""
                    else:
                        salida_destino = por_clave_salida.get(str(salida_clave))
                        if salida_destino is None:
                            raise ValueError(
                                f"Ese archivo trae {papel} que elige una salida "
                                "que no viene en el archivo. No se ha importado nada."
                            )
                        parametros["salida_id"] = salida_destino.id
                huecos = parametros.get("huecos")
                if isinstance(huecos, list):
                    nuevos_huecos = []
                    for hueco in huecos:
                        if not isinstance(hueco, dict):
                            nuevos_huecos.append(hueco)
                            continue
                        hueco = dict(hueco)
                        origen_clave = hueco.pop("origen_clave", None)
                        hueco["origen_id"] = (
                            mapa_claves.get(str(origen_clave), "")
                            if origen_clave is not None
                            else str(hueco.get("origen_id") or "")
                        )
                        nuevos_huecos.append(hueco)
                    parametros["huecos"] = nuevos_huecos
                return parametros

            piezas_crudas = self._lista_de_archivo(banco_crudo, "piezas", "las piezas del banco")
            por_clave_pieza: dict[str, PiezaBanco] = {}
            for cruda in piezas_crudas:
                if not isinstance(cruda, dict):
                    raise ValueError(
                        "Ese archivo trae una pieza del banco que no se "
                        "entiende. No se ha importado nada."
                    )
                clave = cruda.get("clave")
                if not isinstance(clave, str) or not clave or clave in por_clave_pieza:
                    raise ValueError(
                        "Ese archivo trae piezas del banco con claves repetidas "
                        "o vacías. No se ha importado nada."
                    )
                por_clave_pieza[clave] = PiezaBanco(
                    id=_nuevo_id(),
                    proyecto_id=proyecto.id,
                    tipo=str(cruda.get("tipo") or ""),
                    nombre=str(cruda.get("nombre") or ""),
                    parametros={},
                    x=_coordenada(cruda.get("x")),
                    y=_coordenada(cruda.get("y")),
                )
            mapa_claves_pieza = {clave: pieza.id for clave, pieza in por_clave_pieza.items()}
            for cruda in piezas_crudas:
                pieza = por_clave_pieza[str(cruda.get("clave"))]
                try:
                    pieza.parametros = parametros_de_archivo(
                        pieza.tipo,
                        cruda.get("parametros"),
                        mapa_claves_pieza,
                        f"la pieza «{pieza.nombre}»",
                    )
                except (TypeError, ValueError) as error:
                    if "No se ha importado" in str(error):
                        raise
                    raise ValueError(
                        f"Ese archivo trae una pieza del banco que no encaja: "
                        f"{error} No se ha importado nada."
                    ) from None
                codigo_imp = pieza.parametros.get("codigo_r_editado")
                if isinstance(codigo_imp, str) and codigo_imp.strip():
                    pieza.parametros = _marcar_cuarentena(pieza.parametros, codigo_imp)
                banco_piezas.append(pieza)
            for cruda in self._lista_de_archivo(banco_crudo, "cables", "los cables del banco"):
                if not isinstance(cruda, dict):
                    raise ValueError(
                        "Ese archivo trae un cable del banco que no se "
                        "entiende. No se ha importado nada."
                    )
                origen = por_clave_pieza.get(str(cruda.get("origen_clave")))
                destino = por_clave_pieza.get(str(cruda.get("destino_clave")))
                if origen is None or destino is None:
                    raise ValueError(
                        "Ese archivo trae un cable del banco que apunta a una "
                        "pieza que no viene en el archivo. No se ha importado nada."
                    )
                try:
                    banco_cables.append(
                        CableBanco(
                            id=_nuevo_id(),
                            proyecto_id=proyecto.id,
                            origen_id=origen.id,
                            destino_id=destino.id,
                            puerto_origen=str(cruda.get("puerto_origen") or "tabla"),
                            puerto_destino=str(cruda.get("puerto_destino") or "tabla"),
                            salida=str(cruda.get("salida") or "correcta"),
                            modo=str(cruda.get("modo") or "copiar"),
                        )
                    )
                except (TypeError, ValueError) as error:
                    raise ValueError(
                        f"Ese archivo trae un cable del banco que no encaja: "
                        f"{error} No se ha importado nada."
                    ) from None
            try:
                banco_mod.validar_grafo(banco_piezas, banco_cables)
            except ValueError as error:
                raise ValueError(
                    f"Ese archivo trae un banco de construcción que no encaja: "
                    f"{error} No se ha importado nada."
                ) from None
            for crudo in self._lista_de_archivo(
                banco_crudo, "componentes", "los componentes del banco"
            ):
                if not isinstance(crudo, dict):
                    raise ValueError(
                        "Ese archivo trae un componente del banco que no se "
                        "entiende. No se ha importado nada."
                    )
                piezas_componente = []
                claves_componente = {
                    str(dato.get("clave") or ""): str(dato.get("clave") or "")
                    for dato in crudo.get("piezas") or []
                    if isinstance(dato, dict)
                }
                for dato in crudo.get("piezas") or []:
                    if not isinstance(dato, dict):
                        raise ValueError(
                            "Ese archivo trae un componente del banco con una "
                            "pieza que no se entiende. No se ha importado nada."
                        )
                    piezas_componente.append(
                        {
                            "clave": dato.get("clave"),
                            "tipo": dato.get("tipo"),
                            "nombre": dato.get("nombre"),
                            "parametros": parametros_de_archivo(
                                str(dato.get("tipo") or ""),
                                dato.get("parametros"),
                                claves_componente,
                                "un componente del banco",
                            ),
                            "x": dato.get("x"),
                            "y": dato.get("y"),
                        }
                    )
                # Validar tipos de pieza del componente sin guardarlo.
                for dato in piezas_componente:
                    PiezaBanco(
                        id="componente",
                        proyecto_id=proyecto.id,
                        tipo=str(dato.get("tipo") or ""),
                        nombre=str(dato.get("nombre") or ""),
                        parametros=dict(dato.get("parametros") or {}),
                        x=_coordenada(dato.get("x")),
                        y=_coordenada(dato.get("y")),
                    )
                banco_componentes.append(
                    ComponenteBanco(
                        id=_nuevo_id(),
                        proyecto_id=proyecto.id,
                        nombre=str(crudo.get("nombre") or ""),
                        definicion={
                            "piezas": piezas_componente,
                            "cables": [
                                dict(dato)
                                for dato in crudo.get("cables") or []
                                if isinstance(dato, dict)
                            ],
                        },
                        creado_en=ahora,
                    )
                )

        # Tarjetas del banco ya con el banco leído: vinculadas a su
        # pieza importada, o marcadas sin origen si viajaban sin ella.
        piezas_con_tarjeta: set[str] = set()
        for crudo in tarjetas_crudas:
            parametros = crudo.get("parametros") or {}
            if not isinstance(parametros, dict):
                raise ValueError(
                    "Ese archivo trae una tarjeta del banco con "
                    "parámetros que no encajan. No se ha importado nada."
                )
            pieza_clave = crudo.get("pieza_clave")
            if pieza_clave is None:
                pieza_id = _nuevo_id()  # sin origen, con su nombre guardado
            else:
                pieza_destino = por_clave_pieza.get(str(pieza_clave))
                if pieza_destino is None:
                    raise ValueError(
                        "Ese archivo trae una tarjeta del banco que "
                        "apunta a una pieza que no viene en el archivo. "
                        "No se ha importado nada."
                    )
                pieza_id = pieza_destino.id
                if pieza_id in piezas_con_tarjeta:
                    raise ValueError(
                        "Ese archivo trae dos tarjetas para la misma "
                        "pieza del banco: cada pieza tiene una tarjeta. "
                        "No se ha importado nada."
                    )
                piezas_con_tarjeta.add(pieza_id)
            try:
                informe_tarjeta = Informe(
                        id=_nuevo_id(),
                        proyecto_id=proyecto.id,
                        salida_id=None,
                        nombre=str(crudo.get("nombre") or ""),
                        agrupar=(),
                        medida="pieza",
                        campo_medida=None,
                        creado_en=ahora,
                        tipo="pieza",
                        parametros=_sin_secretos(parametros),
                        pieza_id=pieza_id,
                )
                informes.append(informe_tarjeta)
                clave_tarjeta = crudo.get("clave")
                if clave_tarjeta is not None:
                    if (not isinstance(clave_tarjeta, str)
                            or not clave_tarjeta
                            or clave_tarjeta in por_clave_informe):
                        raise ValueError(
                            "Ese archivo trae informes con claves "
                            "repetidas o vacías. No se ha importado nada.")
                    por_clave_informe[clave_tarjeta] = informe_tarjeta
            except (TypeError, ValueError) as error:
                if "claves" in str(error):
                    raise
                raise ValueError(
                    f"Ese archivo trae una tarjeta del banco que no "
                    f"encaja: {error} No se ha importado nada."
                ) from None

        programaciones: list[Programacion] = []
        destinos_no_viajan = 0
        for cruda in self._lista_de_archivo(datos, "programaciones", "las programaciones"):
            if not isinstance(cruda, dict):
                raise ValueError(
                    "Ese archivo trae una programación que no se entiende. No se ha importado nada."
                )
            if isinstance(cruda.get("destino_carpeta"), dict) \
                    or isinstance(cruda.get("destino"), dict):
                # La carpeta destino no viaja ni se hereda:
                # entra sin destino y se avisa para redeclararla.
                destinos_no_viajan += 1
            try:
                horario = self._horario_desde_datos(cruda)
                programaciones.append(
                    Programacion(
                        id=_nuevo_id(),
                        proyecto_id=proyecto.id,
                        nombre=str(cruda.get("nombre") or ""),
                        horario=horario,
                        activa=False,
                        creada_en=ahora,
                        proxima_en=None,
                    )
                )
            except (TypeError, ValueError) as error:
                raise ValueError(
                    f"Ese archivo trae una programación que no encaja: {error} "
                    "No se ha importado nada."
                ) from None
        # Marcas de personales: viajan en la versión 6 y
        # entran con el proyecto nuevo, sin mezclar con las de
        # ningún proyecto que ya tengas. Todo validado antes de
        # guardar nada, como el resto del archivo.
        marcas_personales: list[dict] = []
        if "marcas_personales" in datos and version < 6:
            raise ValueError(
                "Ese archivo dice ser de una versión anterior "
                "pero trae marcas de personales: no encaja y no "
                "se ha importado nada.")
        normas_marca: set[str] = set()
        for cruda in self._lista_de_archivo(
                datos, "marcas_personales", "las marcas de personales"):
            if not isinstance(cruda, dict):
                raise ValueError(
                    "Ese archivo trae una marca de personales que "
                    "no se entiende. No se ha importado nada.")
            nombre_marca = cruda.get("nombre")
            estado_marca = cruda.get("estado")
            origen_marca = cruda.get("origen")
            if not isinstance(nombre_marca, str) \
                    or not nombre_marca.strip() \
                    or len(nombre_marca.strip()) > 200 \
                    or estado_marca not in ESTADOS_MARCA_PERSONAL \
                    or origen_marca not in ORIGENES_MARCA_PERSONAL:
                raise ValueError(
                    "Ese archivo trae una marca de personales con "
                    "columna, estado u origen que no encaja. No "
                    "se ha importado nada.")
            normalizada = normalizar_nombre_columna(nombre_marca)
            if not normalizada or normalizada in normas_marca:
                raise ValueError(
                    "Ese archivo trae dos marcas para la misma "
                    "columna. No se ha importado nada.")
            normas_marca.add(normalizada)
            fecha_marca = self._fecha_de_archivo(
                cruda.get("fecha"),
                "una marca de personales", ahora)
            creada_marca = self._fecha_de_archivo(
                cruda.get("creada_en"),
                "una marca de personales", fecha_marca)
            marcas_personales.append({
                "id": _nuevo_id(),
                "nombre": nombre_marca.strip(),
                "nombre_normalizado": normalizada,
                "estado": estado_marca,
                "origen": origen_marca,
                "fecha": fecha_marca,
                "creada_en": creada_marca,
            })
        if len(marcas_personales) \
                > LIMITE_MARCAS_PERSONALES_PROYECTO:
            raise ValueError(
                "Ese archivo trae más marcas de personales que "
                f"el límite de {LIMITE_MARCAS_PERSONALES_PROYECTO} "
                "por proyecto. No se ha importado nada.")
        # Paneles del Dashboard: definición con
        # referencias por clave, validada entera con
        # validar_definicion antes de guardar nada. Referencia
        # rota a informe/salida que no viene: la pieza entra
        # como texto que lo dice en su hueco, no tumba el
        # proyecto. Fotos, versiones, actividad,
        # registro y resultados no viajan: si el archivo los
        # trajera disfrazados, la definición los rechaza.
        paneles_dashboard: list[dict] = []
        if "paneles" in datos and version < 6:
            raise ValueError(
                "Ese archivo dice ser de una versión anterior "
                "pero trae paneles del Dashboard: no encaja y "
                "no se ha importado nada.")
        claves_panel: set[str] = set()

        def pieza_de_archivo(cruda: Any) -> dict:
            if not isinstance(cruda, dict):
                raise ValueError(
                    "Ese archivo trae una pieza de panel que no "
                    "se entiende. No se ha importado nada.")
            pieza = _sin_secretos(deepcopy(cruda))
            informe_clave = pieza.pop("informe_clave", None)
            if pieza.get("informe_id") is not None:
                # Id del equipo de origen disfrazado: no se
                # reengancha a nada de este equipo.
                pieza["informe_id"] = None
                informe_clave = informe_clave or "__sin_clave__"
            if informe_clave is not None:
                destino = por_clave_informe.get(str(informe_clave))
                if destino is None:
                    return {
                        "id": pieza.get("id"),
                        "tipo": "texto",
                        "titulo": pieza.get("titulo"),
                        "posicion": pieza.get("posicion"),
                        "bloqueada": False,
                        "datos": {"texto": (
                            "Esta pieza apuntaba a un resultado "
                            "que no viene en este archivo: "
                            "enlázala aquí con «Añadir una pieza». "
                            "El resto del panel sigue igual.")},
                        "opciones": {},
                    }
                pieza["informe_id"] = destino.id
                pieza["datos"] = {}
            opciones = pieza.get("opciones") or {}
            receta = opciones.get("arranque") if isinstance(
                opciones, dict) else None
            if isinstance(receta, dict) and (
                    "salida_clave" in receta or "salida_id" in receta):
                receta = dict(receta)
                salida_clave = receta.pop("salida_clave", None)
                receta.pop("salida_id", None)
                destino_salida = por_clave_salida.get(
                    str(salida_clave)) if salida_clave else None
                if destino_salida is None:
                    return {
                        "id": pieza.get("id"),
                        "tipo": "texto",
                        "titulo": pieza.get("titulo"),
                        "posicion": pieza.get("posicion"),
                        "bloqueada": False,
                        "datos": {"texto": (
                            "Esta pieza calculaba desde una salida "
                            "que no viene en este archivo: "
                            "enlázala aquí con «Añadir una pieza». "
                            "El resto del panel sigue igual.")},
                        "opciones": {},
                    }
                receta["salida_id"] = destino_salida.id
                opciones = dict(opciones)
                opciones["arranque"] = receta
                pieza["opciones"] = opciones
            return pieza

        for crudo in self._lista_de_archivo(
                datos, "paneles", "los paneles del Dashboard"):
            if not isinstance(crudo, dict):
                raise ValueError(
                    "Ese archivo trae un panel que no se "
                    "entiende. No se ha importado nada.")
            clave_panel = crudo.get("clave")
            nombre_panel = crudo.get("nombre")
            if (not isinstance(clave_panel, str) or not clave_panel
                    or clave_panel in claves_panel
                    or not isinstance(nombre_panel, str)
                    or not nombre_panel.strip()
                    or len(nombre_panel.strip()) > 200):
                raise ValueError(
                    "Ese archivo trae paneles con claves "
                    "repetidas o sin nombre. No se ha importado nada.")
            claves_panel.add(clave_panel)
            definicion_cruda = crudo.get("definicion")
            if not isinstance(definicion_cruda, dict):
                raise ValueError(
                    f"Ese archivo trae el panel «{nombre_panel}» "
                    "sin definición que se entienda. No se ha "
                    "importado nada.")
            definicion = deepcopy(definicion_cruda)
            definicion["piezas"] = [
                pieza_de_archivo(pieza)
                for pieza in self._lista_de_archivo(
                    definicion, "piezas", "las piezas del panel")]
            definicion["filtros"] = [
                pieza_de_archivo(filtro)
                for filtro in self._lista_de_archivo(
                    definicion, "filtros", "los filtros del panel")]
            arranque = definicion.get("arranque")
            if isinstance(arranque, dict):
                arranque = dict(arranque)
                salida_clave_arr = arranque.pop("salida_clave", None)
                arranque.pop("salida_id", None)
                destino_arr = por_clave_salida.get(
                    str(salida_clave_arr)) if salida_clave_arr else None
                arranque["salida_id"] = (
                    destino_arr.id if destino_arr else None)
                interaccion = arranque.get("interaccion")
                if isinstance(interaccion, dict):
                    interaccion = dict(interaccion)
                    interaccion.pop("aviso_recorte", None)
                    arranque["interaccion"] = interaccion or None
                definicion["arranque"] = arranque
            try:
                definicion_valida = validar_definicion(definicion)
            except ValueError as error:
                raise ValueError(
                    f"Ese archivo trae el panel «{nombre_panel}» "
                    f"que no encaja: {error} No se ha importado "
                    "nada.") from None
            orden_panel = crudo.get("orden")
            paneles_dashboard.append({
                "id": _nuevo_id(),
                "proyecto_id": proyecto.id,
                "nombre": nombre_panel.strip(),
                "definicion": definicion_valida,
                "orden": orden_panel if isinstance(
                    orden_panel, int) and not isinstance(
                    orden_panel, bool) else len(paneles_dashboard),
                "creado_en": ahora,
                "actualizado_en": ahora,
            })
        if len(paneles_dashboard) > MAX_PANELES_PROYECTO:
            raise ValueError(
                "Ese archivo trae más paneles que el máximo de "
                f"{MAX_PANELES_PROYECTO} por proyecto. No se ha "
                "importado nada.")
        fuentes_sin_datos = [fuente.nombre for fuente, cargas in fuentes if not cargas]
        # Vigente es la última carga de cada fuente, como en el resto
        # del programa; las anteriores viajan como historial y no se
        # suman a la cuenta de lo que se va a trabajar.
        filas_vigentes = sum(
            len(cargas[-1][1]) for _fuente, cargas in fuentes if cargas
        )
        filas_historicas = total_filas - filas_vigentes
        avisos: list[str] = []
        if con_datos and total_filas:
            aviso_datos = (
                f"El archivo lleva datos: {filas_vigentes} "
                f"{_plural(filas_vigentes, 'fila vigente', 'filas vigentes')}"
            )
            if filas_historicas:
                aviso_datos += (
                    f" y {filas_historicas} "
                    f"{_plural(filas_historicas, 'fila', 'filas')} de cargas "
                    "anteriores en el historial"
                )
            avisos.append(aviso_datos + ". Se importarán tal cual llegaron.")
        elif con_datos:
            avisos.append("El archivo dice llevar datos, pero no lleva ninguna fila.")
        pasos_cuarentena = sum(
            1
            for nodo in nodos
            if nodo.accion == "mi_codigo_python"
            and (nodo.parametros or {}).get("codigo_importado_sin_aprobar")
        )
        if pasos_cuarentena == 1:
            avisos.append(
                "Trae 1 paso con código Python importado en cuarentena: "
                "no se ejecutará hasta que lo revises en Trabajo y "
                "apruebes su huella."
            )
        elif pasos_cuarentena:
            avisos.append(
                f"Trae {pasos_cuarentena} pasos con código Python "
                "importado en cuarentena: no se ejecutarán hasta que "
                "los revises en Trabajo y apruebes su huella."
            )
        # El código R importado entra en la misma cuarentena (pieza del
        # banco marcada al analizar; conjunto de pasos guardado, marcado
        # al insertarlo): la revisión lo declara igual que el Python.
        pasos_cuarentena_r = sum(
            1
            for pieza in banco_piezas
            if (pieza.parametros or {}).get("codigo_importado_sin_aprobar")
        ) + sum(
            1
            for componente in banco_componentes
            for dato in (componente.definicion.get("piezas") or [])
            if isinstance(dato, dict)
            and isinstance(
                (dato.get("parametros") or {}).get("codigo_r_editado"), str
            )
            and (dato.get("parametros") or {})["codigo_r_editado"].strip()
        )
        if pasos_cuarentena_r == 1:
            avisos.append(
                "Trae 1 paso con código R importado en cuarentena: "
                "no se ejecutará hasta que lo revises en Salida y "
                "apruebes su huella."
            )
        elif pasos_cuarentena_r:
            avisos.append(
                f"Trae {pasos_cuarentena_r} pasos con código R "
                "importado en cuarentena: no se ejecutarán hasta que "
                "los revises en Salida y apruebes su huella."
            )
        if fuentes_sin_datos:
            lista = ", ".join(f"«{nombre}»" for nombre in fuentes_sin_datos)
            avisos.append(
                f"Habrá que volver a cargar los datos de: {lista}. "
                "Quedan registradas con sus columnas, sin filas."
            )
        if any(fuente.origen in ("base_datos", "api") for fuente, _c in fuentes):
            avisos.append(
                "No viajan llaves guardadas: si una fuente de base "
                "de datos o de API necesita llave, aquí le falta "
                "su llave; guárdala de nuevo en Ajustes, «Llaves "
                "de fuentes» (o al volver a cargarla, marcando su "
                "casilla de guardar llave), para que la pasada "
                "automática la traiga sola, o teclea su contraseña "
                "en el momento al actualizar, sin que esa tecleada "
                "se guarde."
            )
        if nombre_repetido:
            avisos.append(
                f"Ya hay un proyecto llamado «{nombre}»: se importará como "
                f"«{nombre_final}», sin tocar el que ya tienes."
            )
        if programaciones:
            avisos.append(
                f"Trae {len(programaciones)} "
                f"{_plural(len(programaciones), 'programación', 'programaciones')}: "
                "entrará pausada y no se ejecutará hasta que la actives "
                "en «6 · Programar»."
                if len(programaciones) == 1
                else f"Trae {len(programaciones)} programaciones: entrarán "
                "pausadas y no se ejecutarán hasta que las actives en "
                "«6 · Programar»."
            )
        if destinos_no_viajan:
            avisos.append(
                "La carpeta destino de "
                + (f"{destinos_no_viajan} programación" if destinos_no_viajan == 1
                   else f"{destinos_no_viajan} programaciones")
                + " no viaja en el archivo (era una ruta de aquel "
                "equipo o servidor): entrará sin destino y tendrás "
                "que volver a declararla en «6 · Programar» si "
                "quieres el archivo fechado también aquí.")
        if paneles_dashboard:
            avisos.append(
                f"Trae {len(paneles_dashboard)} "
                f"{_plural(len(paneles_dashboard), 'panel', 'paneles')} "
                "del Dashboard con su definición: entrarán con el "
                "proyecto nuevo. Fotos históricas, actividad, "
                "registro y resultados no viajan en el archivo.")
        if marcas_personales:
            avisos.append(
                f"Trae {len(marcas_personales)} "
                f"{_plural(len(marcas_personales), 'marca', 'marcas')} "
                "de personales confirmadas: entrarán con el "
                "proyecto nuevo, sin tocar las marcas de tus "
                "otros proyectos y sin valores.")
        avisos.extend(avisos_migracion)
        avisos.append(
            "Al importarlo no se ejecutará nada: las salidas quedarán sin "
            "ejecutar hasta que pulses «▶ Ejecutar»."
        )
        return {
            "nombre": nombre,
            "descripcion": descripcion,
            "nombre_final": nombre_final,
            "con_datos": con_datos,
            "proyecto": proyecto,
            "fuentes": fuentes,
            "nodos": nodos,
            "conexiones": conexiones,
            "salidas": salidas,
            "informes": informes,
            "banco_piezas": banco_piezas,
            "banco_cables": banco_cables,
            "banco_componentes": banco_componentes,
            "programaciones": programaciones,
            "marcas_personales": marcas_personales,
            "paneles_dashboard": paneles_dashboard,
            "total_filas": total_filas,
            "filas_vigentes": filas_vigentes,
            "filas_historicas": filas_historicas,
            "avisos": avisos,
        }
