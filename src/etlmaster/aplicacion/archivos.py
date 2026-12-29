"""Llegada en bruto: archivos, bases de datos y API web.

Subir una fuente guarda el archivo tal cual, todas las filas
como vienen; la detección de tipos solo avisa, no limpia nada.
"""

import contextlib
import hashlib
import json
from pathlib import Path
from typing import Any

from etlmaster.datos.esquema import MENSAJE_SIN_ESPACIO, ErrorEspacioDisco, es_error_espacio
from etlmaster.dominio.dominio import Carga, Fuente, Nodo
from etlmaster.dominio.tipos import aviso_tipos, detectar_tipos
from etlmaster.entrada import bases_datos, fuentes_web
from etlmaster.entrada.bases_lectura import REFUERZO_SOLO_LECTURA, TIPOS_BD_PROBADOS
from etlmaster.entrada.formatos import leer_archivo_con_avisos

from .comun import (
    _columnas_a_dicts,
    _con_cerrojo,
    _eleccion_multiple,
    _eleccion_multiple_guardada,
    _miles,
    _nombre_desde_direccion,
    _nombre_fuente_elegida,
    _nuevo_id,
    _plural,
    _tipo_archivo,
)
from .secretos import _limpiar_direccion


class _Archivos:
    @_con_cerrojo
    def _guardar_fuente_nueva(
        self, fuente: Fuente, carga: Carga, filas: list, texto_actividad: str
    ) -> None:
        """Guarda fuente, carga y nodo sin dejar nada a medias.

        Si guardar falla a mitad, la fuente recién
        creada se retira: no queda una tarjeta huérfana sin datos ni un
        nodo apuntando a nada. Lo que ya había no se toca.
        """
        proyecto_id = fuente.proyecto_id
        try:
            self.repo.guardar_fuente(fuente)
            self.repo.guardar_carga(carga, filas)
            self._purgar_cargas_antiguas(fuente.id)
            nodos, conexiones = self.repo.cargar_flujo(proyecto_id)
            # Primer hueco de la rejilla que no pise ningún nodo: una
            # foto guardada desde Salida no debe caer encima de la salida.
            hueco = 0
            while any(
                abs(nodo.x - (40 + (hueco % 4) * 260)) < 230
                and abs(nodo.y - (40 + (hueco // 4) * 170)) < 150
                for nodo in nodos
            ):
                hueco += 1
            nodo = Nodo(
                id=_nuevo_id(),
                proyecto_id=proyecto_id,
                tipo="fuente",
                accion=None,
                fuente_id=fuente.id,
                nombre=fuente.nombre,
                parametros={},
                x=float(40 + (hueco % 4) * 260),
                y=float(40 + (hueco // 4) * 170),
            )
            self.repo.guardar_flujo(proyecto_id, [*nodos, nodo], conexiones)
        except Exception as error:
            with contextlib.suppress(Exception):
                self.repo.borrar_fuente(fuente.id)
            if es_error_espacio(error):
                raise ErrorEspacioDisco(MENSAJE_SIN_ESPACIO) from None
            raise
        self._actividad_segura(proyecto_id, texto_actividad, fuente.creado_en)

    @_con_cerrojo
    def subir_fuente(
        self,
        proyecto_id: str,
        nombre_archivo: str,
        contenido: bytes,
        opciones: dict | None = None,
        guardar_llave: bool = False,
    ) -> dict:
        """Sube un archivo como fuente nueva, tal cual viene.

        Guarda fuente, carga y filas en bruto, detecta tipos solo para
        avisar y crea el nodo fuente en el lienzo en una posición libre en
        cascada.

        Args:
            proyecto_id: id del proyecto.
            nombre_archivo: nombre del archivo subido.
            contenido: bytes del archivo tal cual.
            opciones: elección ya hecha si el archivo trae varias tablas
                posibles (archivo_zip, tabla_sqlite, clave_json,
                separador_csv o columnas_ancho_fijo); ver
                formatos.leer_archivo_con_avisos.
            guardar_llave: casilla suelta del formulario; marcada se
                rechaza en llano como la de ``opciones``: un
                archivo no trae llave que guardar.

        Returns:
            Detalle de la fuente creada.

        Raises:
            ValueError: si el proyecto no existe, ya hay una fuente con ese
                nombre o con el mismo contenido, o el archivo está corrupto.
            EleccionNecesariaError: si hay que elegir tabla/archivo/columnas.
        """
        self._rechazar_guardar_llave_sin_casilla(
            self._guardar_llave_marcada(guardar_llave)
            or self._guardar_llave_marcada_en_opciones(opciones),
            accion="Subir un archivo",
            salida="Un archivo no trae contraseña que guardar; "
                   "la llave de una fuente BD o API solo se guarda "
                   "marcando su casilla al cargarla o en Ajustes, "
                   "«Llaves de fuentes».")
        self._proyecto_o_error(proyecto_id)
        # Como recargar y registrar: ni durante una ejecución (el
        # lienzo cambiaría bajo el cálculo) ni en paralelo con otra
        # subida (el control de duplicados se leía sin cerrojo).
        self._comprobar_no_ejecutando(proyecto_id)
        nombre = Path(nombre_archivo or "archivo").name.strip() or "archivo"
        huella = hashlib.sha256(contenido).hexdigest()
        existentes = self.repo.listar_fuentes(proyecto_id)
        # Duplicado avisar y preguntar; si la persona elige
        # mantener los dos, la eleccion explicita salta solo el
        # rechazo por contenido identico (el nombre sigue sin poder
        # repetirse: entra como «nombre (2)»).
        mantener_duplicado = bool(
            isinstance(opciones, dict)
            and opciones.get("mantener_duplicado") is True)
        # Leer antes de juzgar duplicados: si el archivo trae varias
        # tablas, hojas, archivos o listas, la ventana de elección se
        # abre aunque ese archivo ya entrara por otra de ellas, y el
        # duplicado se juzga sobre lo elegido, no sobre el archivo.
        columnas_nombres, filas, avisos_archivo = leer_archivo_con_avisos(
            nombre, contenido, opciones
        )
        eleccion = _eleccion_multiple(
            self._detalle_con_opciones_lectura({}, opciones).get(
                "opciones_lectura"))
        # Lo elegido de dentro se nombra por lo que es y de qué
        # archivo salió («clientes (volcado.sql)»); sin elección, el
        # nombre del archivo como siempre.
        nombre_fuente = (
            _nombre_fuente_elegida(nombre, eleccion) if eleccion else nombre)
        for fuente in existentes:
            if fuente.nombre.casefold() == nombre_fuente.casefold():
                if eleccion:
                    raise ValueError(
                        f"«{fuente.nombre}» ya está en este proyecto. "
                        "Elige otra tabla, hoja, archivo o lista de "
                        "«" + nombre + "», o usa «Volver a cargar» en su "
                        "tarjeta si quieres actualizarla. "
                        "No se ha subido nada."
                    )
                raise ValueError(
                    f"Ya hay una fuente con ese nombre en este proyecto: «{fuente.nombre}». "
                    "Si quieres actualizarla con este archivo, usa «Volver a cargar» "
                    "en su tarjeta; si es un archivo distinto, cámbiale el nombre y "
                    "vuelve a intentarlo. No se ha subido nada."
                )
        for fuente in existentes:
            if (mantener_duplicado
                    or fuente.origen != "archivo"
                    or fuente.huella_sha256 != huella):
                continue
            eleccion_guardada = _eleccion_multiple_guardada(fuente)
            if eleccion and eleccion_guardada and eleccion != eleccion_guardada:
                # Otra tabla, hoja, archivo o lista del mismo archivo:
                # es otra fuente, aunque el archivo sea el mismo.
                continue
            if eleccion and eleccion_guardada:
                raise ValueError(
                    f"Lo elegido ya está en este proyecto como "
                    f"«{fuente.nombre}»: es la misma tabla, hoja, archivo "
                    "o lista del mismo archivo y no se permite dos veces. "
                    "Elige otra, o usa «Volver a cargar» en su tarjeta si "
                    "quieres actualizarla. No se ha subido nada."
                )
            raise ValueError(
                "Ese archivo tiene el mismo contenido que la fuente "
                f"«{fuente.nombre}» de este proyecto, aunque se llame "
                f"«{nombre}»: renombrarlo no lo convierte en una fuente nueva "
                "y no se permite la misma fuente dos veces. Si quieres "
                "actualizarla, usa «Volver a cargar» en la tarjeta de "
                f"«{fuente.nombre}»; si la quieres como fuente aparte, "
                "elimina primero la que ya está. No se ha subido nada."
            )
        columnas = tuple(detectar_tipos(columnas_nombres, filas))
        aviso = aviso_tipos(columnas_nombres, filas)
        ahora = self._ahora()
        fuente = Fuente(
            id=_nuevo_id(),
            proyecto_id=proyecto_id,
            nombre=nombre_fuente,
            tipo_archivo=_tipo_archivo(nombre),
            huella_sha256=huella,
            columnas=columnas,
            creado_en=ahora,
            # La elección hecha al cargar (hoja, separador…)
            # queda guardada para releer el renovado igual en la
            # pasada; sin elección, detalle vacío como siempre.
            detalle=self._detalle_con_opciones_lectura({}, opciones),
        )
        carga = Carga(
            id=_nuevo_id(),
            fuente_id=fuente.id,
            fecha=ahora,
            num_filas=len(filas),
            aviso_total=int(aviso["total"]),
        )
        self._guardar_fuente_nueva(
            fuente,
            carga,
            filas,
            f"Fuente «{nombre_fuente}» subida con {_miles(len(filas))} "
            f"{_plural(len(filas), 'fila', 'filas')} tal cual.",
        )
        detalle = self._detalle_fuente(fuente)
        if avisos_archivo:
            detalle["avisos_archivo"] = avisos_archivo
        return detalle

    @_con_cerrojo
    def _registrar_fuente(
        self,
        proyecto_id: str,
        nombre: str,
        tipo_archivo: str,
        origen: str,
        identidad: str,
        detalle: dict,
        columnas_nombres: list,
        filas: list,
        mensaje_duplicado: str,
    ) -> dict:
        """Registra una fuente externa cargada en bruto, con su historial.

        Args:
            proyecto_id: id del proyecto.
            nombre: nombre visible de la fuente.
            tipo_archivo: marca del origen (base_datos, api, url, sheets).
            origen: origen de los datos.
            identidad: clave de duplicados del origen, sin secretos.
            detalle: datos no secretos de la conexión.
            columnas_nombres: nombres de columna tal cual llegaron.
            filas: filas en bruto, tal cual llegaron.
            mensaje_duplicado: texto llano si la identidad ya existe.

        Returns:
            Detalle de la fuente creada.

        Raises:
            ValueError: si ya hay una fuente con esa identidad.
        """
        self._proyecto_o_error(proyecto_id)
        self._comprobar_no_ejecutando(proyecto_id)
        if self.comprobar_cuota_carga is not None:
            # Tamaño real que ocupará la carga, antes de guardarla:
            # comprobar 1 byte dejaba traer datos sin límite de cuota.
            estimado = len(json.dumps(filas, ensure_ascii=False, default=str).encode("utf-8"))
            self.comprobar_cuota_carga(estimado)
        for fuente in self.repo.listar_fuentes(proyecto_id):
            if identidad and fuente.identidad.casefold() == identidad.casefold():
                raise ValueError(mensaje_duplicado)
        columnas = tuple(detectar_tipos(columnas_nombres, filas))
        aviso = aviso_tipos(columnas_nombres, filas)
        ahora = self._ahora()
        huella = hashlib.sha256(
            repr((columnas_nombres, filas)).encode("utf-8", "replace")
        ).hexdigest()
        fuente = Fuente(
            id=_nuevo_id(),
            proyecto_id=proyecto_id,
            nombre=nombre,
            tipo_archivo=tipo_archivo,
            huella_sha256=huella,
            columnas=columnas,
            creado_en=ahora,
            origen=origen,
            identidad=identidad,
            detalle=detalle,
        )
        carga = Carga(
            id=_nuevo_id(),
            fuente_id=fuente.id,
            fecha=ahora,
            num_filas=len(filas),
            aviso_total=int(aviso["total"]),
        )
        self._guardar_fuente_nueva(
            fuente,
            carga,
            filas,
            f"Fuente «{nombre}» cargada con {_miles(len(filas))} "
            f"{_plural(len(filas), 'fila', 'filas')} tal cual.",
        )
        return self._detalle_fuente(fuente)

    def tipos_base_datos(self) -> dict:
        """Tipos de base de datos que se ofrecen en los desplegables.

        Solo los probados contra servidor real, en el orden del
        catálogo; el resto conserva su soporte interno y las fuentes
        guardadas de esos tipos siguen funcionando, pero no se
        ofrecen hasta estar probados.

        Returns:
            Dict {"tipos": [...]} con id, nombre, puerto, servidor, archivo.
        """
        return {
            "tipos": [
                {
                    **dict(tipo),
                    "guia_solo_lectura": bases_datos.guia_usuario_solo_lectura(
                        tipo["id"]),
                }
                for tipo in bases_datos.TIPOS_BD
                if tipo["id"] in TIPOS_BD_PROBADOS
            ]
        }

    def _validar_bd_en_servidor(self, datos: dict) -> str | None:
        """En servidor, una cuenta no toca archivos ni BD internas.

        Sin esto, una cuenta usuaria podía cargar/exportar sobre
        ``cuentas.db`` del servidor (huellas y roles) o sobre la
        base de otra cuenta: apropiación total de administración.
        Los archivos SQLite/Access se suben por Llegada; las bases
        de servidor solo a destinos públicos, como las fuentes web.

        Returns:
            La IP pública validada a la que hay que conectar tal cual
            (sin volver a resolver el nombre: DNS rebinding con TTL 0
            daría una IP interna en la segunda resolución), o None
            fuera del modo servidor / sin servidor que validar.
        """
        if not self.modo_servidor:
            return None
        tipo = bases_datos.tipo_bd(datos.get("tipo") or "")
        if tipo.get("archivo"):
            raise ValueError(
                "En el servicio web no se conecta a archivos de base "
                "de datos del servidor. Sube el archivo por Llegada "
                "como fuente; no se ha tocado nada."
            )
        servidor = str(datos.get("servidor") or "").strip()
        if not servidor:
            return None
        puerto = datos.get("puerto") or tipo.get("puerto")
        if isinstance(puerto, bool) or not isinstance(puerto, int) or not 1 <= puerto <= 65535:
            # El puerto lo rechaza en llano construir_url_bd antes de
            # conectar; aquí no hay nada que fijar todavía.
            return None
        from etlmaster.entrada.fuentes_web import ips_publicas_fijadas

        return ips_publicas_fijadas(servidor, puerto)[0]

    def _donde_llave_guardada(self) -> str:
        """Dónde vive una llave guardada, en llano."""
        return ("cifrada en tu cuenta del servidor"
                if self.modo_servidor
                else "en el llavero de este equipo")

    def _frase_llave_bd(
        self, tipo_id: str, *, actualizada: bool = False,
        probando: bool = False, llave: str = "no_pedida",
    ) -> str:
        """La verdad de la llave según el motor, para mensajes/registro.

        SQLite no pide contraseña y decir que se pidió es falso
Access puede llevarla en el archivo; el
        resto la pide en el momento. ``llave`` dice qué pasó con
        guardarla al cargar: ``guardada`` (casilla marcada y
        guardada fuera del proyecto), ``fallo`` (casilla marcada y
        no se pudo), ``sin_valor`` (casilla marcada sin contraseña
        que guardar) o ``no_pedida`` (sin casilla, al actualizar o
        al probar: la tecleada no se guarda). Una sola verdad por
        frase: nunca «no se ha guardado» junto a llave guardada.
        """
        donde = self._donde_llave_guardada()
        if tipo_id == "sqlite":
            frase = ("El archivo se abrió en solo lectura, sin "
                     "contraseña y sin tocarlo.")
            if llave in ("fallo", "sin_valor"):
                frase += (" Se marcó guardar su llave, pero no se "
                          "ha guardado ninguna: SQLite no pide "
                          "contraseña que guardar.")
            return frase
        sujeto = ("La contraseña del archivo Access"
                  if tipo_id == "access" else "La contraseña")
        if llave == "guardada":
            return (f"{sujeto} se pidió en el momento y quedó "
                    f"guardada como llave de esta fuente {donde}, "
                    "nunca en el proyecto: la pasada automática "
                    "podrá traerla sola.")
        if llave == "fallo":
            return (f"{sujeto} se pidió en el momento; se marcó "
                    "guardarla como llave de esta fuente, pero no "
                    "se ha guardado.")
        if llave == "sin_valor":
            return ("Se marcó guardar la llave de esta fuente, "
                    "pero no se escribió contraseña que guardar, "
                    "así que no se ha guardado ninguna llave.")
        if probando:
            return (f"{sujeto} se pidió en el momento y al probar "
                    "no se ha guardado; solo se guardará si al "
                    "cargar marcas «Guardar la contraseña como "
                    "llave de esta fuente» o la guardas en Ajustes, "
                    f"«Llaves de fuentes», {donde}, nunca en el "
                    "proyecto.")
        if actualizada:
            return (f"{sujeto} tecleada se pidió en el momento, "
                    "se usó y se olvidó: esa tecleada no se ha "
                    "guardado.")
        if tipo_id == "access":
            return ("Si el archivo lleva contraseña, se pidió en "
                    "el momento; la tecleada no se ha guardado.")
        return ("La contraseña se pidió en el momento y la "
                "tecleada no se ha guardado.")

    @staticmethod
    def _guardar_llave_marcada(valor: Any) -> bool:
        """Interpreta la casilla igual en todo transporte.

        Marcada: verdadero, 1 o «true»/«yes»/«on»/«t»/«y» (como
        el cuerpo JSON); sin marcar: falso, 0, nulo o
        «false»/«no»/«off»/«f»/«n». Otro tipo o texto («si»,
        una lista) no se adivina ni se ignora: error de forma en
        llano, como el 422 del cuerpo JSON. Antes, dentro de
        ``opciones`` un «false» en texto contaba como marcada
        por ser texto no vacío y se rechazaba al revés.
        """
        if valor is None or isinstance(valor, bool):
            return bool(valor)
        if isinstance(valor, (int, float)) and valor in (0, 1):
            return bool(valor)
        if isinstance(valor, str):
            texto = valor.strip().lower()
            if texto in ("true", "1", "yes", "on", "t", "y"):
                return True
            if texto in ("false", "0", "no", "off", "f", "n"):
                return False
        raise ValueError(
            "La casilla de guardar la llave no tiene la forma "
            "esperada: tiene que venir marcada o sin marcar. "
            "No se ha guardado nada; déjala marcada solo al "
            "cargar una fuente BD o API, o guarda la llave en "
            "Ajustes, «Llaves de fuentes».")

    @staticmethod
    def _guardar_llave_marcada_en_opciones(opciones: Any) -> bool:
        """Casilla dentro de ``opciones`` a cualquier nivel.

        Arriba o anidada en diccionarios libres
        (``{"a": {"guardar_llave": true}}``): marcada manda y
        un tipo raro es error de forma en llano, con la misma
        vara de siempre; ninguna aparición se ignora en
        silencio al subir o recargar un archivo.
        """
        marcada = False
        pila = [opciones]
        while pila:
            valor = pila.pop()
            if isinstance(valor, dict):
                for clave, item in valor.items():
                    if clave == "guardar_llave":
                        marcada = (
                            _Archivos._guardar_llave_marcada(item)
                            or marcada)
                    pila.append(item)
            elif isinstance(valor, list | tuple):
                pila.extend(valor)
        return marcada

    @staticmethod
    def _rechazar_guardar_llave_sin_casilla(
        marcada: Any, *, accion: str, salida: str,
    ) -> None:
        """Casilla marcada donde no se guarda: rechazo llano.

        Ningún camino que reciba ``guardar_llave`` lo ignora en
        silencio, viaje como campo suelto de formulario, dentro
        de ``opciones`` a cualquier nivel o en el cuerpo JSON
        (extra de un camino sin campo o anidada en diccionarios
        libres, que rechaza la guardia central de la API): o lo
        honra guardando al cargar, o lo declara en la nota
        (vista previa API), o rechaza diciendo dónde sí. La
        casilla en la dirección (query) la rechaza la guardia
        de la API igual. Solo es dato, no casilla, la columna
        llamada así dentro de un archivo que se carga y la
        clave directa de cada fila de ``ejemplos`` al deducir.
        """
        if _Archivos._guardar_llave_marcada(marcada):
            raise ValueError(
                f"{accion} no guarda ninguna llave. {salida} "
                "No se ha guardado nada.")

    def _intentar_guardar_llave_al_cargar(
        self, proyecto_id: str, fuente_id: str, valor: Any,
        *, marcada: bool, que: str,
    ) -> tuple[str, str | None]:
        """Casilla de guardar llave al cargar: un solo desenlace.

        Returns:
            ``(llave, aviso)`` con ``llave`` en ``guardada``,
            ``fallo``, ``sin_valor`` o ``no_pedida`` y el aviso
            llano para la persona si no quedó guardada habiéndolo
            marcado. Sin marcar no se toca el almacén. El hecho de
            registro lo deja quien carga, con esta verdad entera,
            sin un segundo hecho que la contradiga.
        """
        if not marcada:
            return "no_pedida", None
        if not isinstance(valor, str) or not valor.strip():
            return "sin_valor", (
                f"La fuente se ha cargado, pero no se ha guardado "
                f"ninguna llave: marcaste guardarla y no se "
                f"escribió {que} que guardar. Puedes guardarla en "
                "Ajustes, «Llaves de fuentes».")
        try:
            self.guardar_llave_fuente(
                proyecto_id, fuente_id, valor, registrar=False)
        except ValueError as error:
            return "fallo", (
                "La fuente se ha cargado, pero su llave no se ha "
                f"guardado: {error}")
        return "guardada", None

    def probar_base_datos(self, datos: dict, solo_lectura: bool = True) -> dict:
        """Prueba una conexión y lista sus tablas, sin guardar nada.

        La contraseña solo se usa para conectar: no se guarda ni se
        devuelve.

        Args:
            datos: {tipo, servidor, puerto, base_datos, usuario,
                contrasena}.

        Returns:
            Dict {ok, mensaje, tablas}.

        Raises:
            ValueError: con el motivo llano si no se puede conectar.
        """
        if self._guardar_llave_marcada(datos.get("guardar_llave")):
            raise ValueError(
                "Probar la conexión no guarda ninguna llave: "
                + ("solo se guarda al cargar marcando «Guardar la "
                   "contraseña como llave de esta fuente» o en "
                   "Ajustes, «Llaves de fuentes»."
                   if solo_lectura else
                   "escribir es otra acción, separada de traer "
                   "datos, y su contraseña no se guarda ni se "
                   "reutiliza la llave guardada para leer.")
                + " No se ha guardado nada.")
        direccion_fijada = self._validar_bd_en_servidor(datos)
        tablas = bases_datos.probar_conexion(
            datos.get("tipo") or "",
            datos.get("servidor"),
            datos.get("puerto"),
            datos.get("base_datos"),
            datos.get("usuario"),
            datos.get("contrasena"),
            direccion_fijada=direccion_fijada,
            solo_lectura=solo_lectura,
        )
        tipo = bases_datos.tipo_bd(datos.get("tipo") or "")
        refuerzo = REFUERZO_SOLO_LECTURA[tipo["id"]]
        return {
            "ok": True,
            "mensaje": "Conexión correcta.",
            "tablas": tablas,
            "solo_lectura": bool(solo_lectura),
            "refuerzo_solo_lectura": refuerzo if solo_lectura else "",
        }

    def cargar_base_datos(self, proyecto_id: str, datos: dict) -> dict:
        """Carga una tabla de base de datos en bruto como fuente nueva.

        Args:
            proyecto_id: id del proyecto.
            datos: {tipo, servidor, puerto, base_datos, usuario,
                contrasena, tabla, guardar_llave}. La contraseña
                tecleada no se guarda salvo que ``guardar_llave``
                venga marcado: entonces queda como llave de la
                fuente en el llavero (local) o cifrada por cuenta
                (servidor), nunca en el proyecto.

        Returns:
            Detalle de la fuente creada.

        Raises:
            ValueError: si falta la tabla, la conexión falla o esa misma
                conexión y tabla ya están en el proyecto.
        """
        direccion_fijada = self._validar_bd_en_servidor(datos)
        tabla = (datos.get("tabla") or "").strip()
        if not tabla:
            raise ValueError("Elige primero una tabla de la lista para cargarla.")
        tipo = bases_datos.tipo_bd(datos.get("tipo") or "")
        servidor = (datos.get("servidor") or "").strip()
        puerto = datos.get("puerto") or tipo["puerto"]
        base = (datos.get("base_datos") or "").strip()
        identidad = f"bd|{tipo['id']}|{servidor}|{puerto or ''}|{base}|{tabla}"
        columnas_nombres, filas = bases_datos.leer_tabla_bd(
            tipo["id"],
            servidor or None,
            datos.get("puerto"),
            base or None,
            datos.get("usuario"),
            datos.get("contrasena"),
            tabla,
            direccion_fijada=direccion_fijada,
        )
        detalle = {
            "tipo": tipo["id"],
            "tipo_nombre": tipo["nombre"],
            "servidor": servidor,
            "puerto": puerto,
            "base_datos": base,
            "usuario": datos.get("usuario") or "",
            "tabla": tabla,
        }
        detalle_fuente = self._registrar_fuente(
            proyecto_id,
            tabla,
            "base_datos",
            "base_datos",
            identidad,
            detalle,
            columnas_nombres,
            filas,
            f"Esa tabla ya está en este proyecto: «{tabla}» de {tipo['nombre']}. "
            "No hace falta traerla otra vez: usa la que ya está. No se ha traído nada.",
        )
        llave, aviso_llave = self._intentar_guardar_llave_al_cargar(
            proyecto_id, detalle_fuente["id"], datos.get("contrasena"),
            marcada=self._guardar_llave_marcada(
                datos.get("guardar_llave")),
            que="contraseña")
        self._hecho_registro_seguro(
            "fuente_conectada",
            f"Fuente conectada en solo lectura: la tabla «{tabla}» "
            f"de {tipo['nombre']}. "
            + self._frase_llave_bd(tipo["id"], llave=llave),
            proyecto_id=proyecto_id,
            detalle={"origen": "base_datos", "fuente": tabla},
        )
        if aviso_llave:
            detalle_fuente = dict(detalle_fuente)
            detalle_fuente["aviso_llave"] = aviso_llave
        return detalle_fuente

    def _clave_api(self, pide_clave: bool, direccion: str = "") -> str | None:
        """Devuelve la clave de API del entorno si el servicio la pide.

        La clave es global del servidor, así que solo viaja a destinos
        autorizados por administración
        (``ETLMASTER_FUENTE_API_DESTINOS``). En modo servidor esa lista
        es obligatoria: sin ella, ninguna cuenta puede hacer que la
        clave viaje a la dirección que escriba. En local de una sola
        persona, sin lista, manda quien escribió la dirección en su
        propio equipo (diseño declarado); con lista, se respeta igual.

        Args:
            pide_clave: si el usuario marcó que el servicio pide clave.
            direccion: destino al que viajaría la clave.

        Returns:
            La clave de ``ETLMASTER_FUENTE_API_CLAVE`` o None.

        Raises:
            ValueError: si pide clave y no está puesta en el .env, o
                el destino no está autorizado para recibirla.
        """
        if not pide_clave:
            return None
        from etlmaster.servidor.config import obtener_config

        config = obtener_config()
        clave = config.fuente_api_clave
        if not clave:
            raise ValueError(
                "Este servicio pide clave y esta fuente no tiene "
                "llave guardada ni hay clave de configuración de "
                "respaldo. Escribe su token en el formulario de la "
                "API marcando «Guardar el token como llave de esta "
                "fuente», o guárdalo en Ajustes, «Llaves de "
                "fuentes», para que la pasada automática la traiga "
                "sola."
            )
        destinos = getattr(config, "fuente_api_destinos", "") or ""
        if self.modo_servidor and not destinos.strip():
            raise ValueError(
                "En el servicio web la clave de API solo se envía a "
                "destinos autorizados por quien administra el servidor "
                "(variable ETLMASTER_FUENTE_API_DESTINOS en el .env) y "
                "todavía no hay ninguno. No se ha enviado la clave a "
                "ningún sitio."
            )
        if destinos.strip() and not fuentes_web.destino_autorizado(direccion, destinos):
            raise ValueError(
                "Ese destino no está autorizado para recibir la clave de "
                "API de ETLMaster, así que no se ha enviado. Si es un "
                "servicio legítimo, pide a quien administra el servidor "
                "que lo añada a ETLMASTER_FUENTE_API_DESTINOS."
            )
        return clave

    def _nota_clave_vista_previa(
        self, *, clave_tecleada: bool, pide_clave: bool,
        guardar_llave: bool,
    ) -> str:
        """Verdad de la casilla en la vista previa API, sin silencio."""
        donde = self._donde_llave_guardada()
        if clave_tecleada and guardar_llave:
            return (
                "La clave tecleada solo se usa para esta vista "
                "previa y todavía no se ha guardado: tienes "
                "marcada «Guardar el token como llave de esta "
                "fuente», así que se guardará al cargar, "
                f"{donde}, nunca en el proyecto, para la pasada "
                "automática.")
        if clave_tecleada:
            return (
                "La clave tecleada solo se usa para esta vista "
                "previa y no se guarda; al cargar puedes marcar "
                "«Guardar el token como llave de esta fuente» "
                f"para guardarla {donde}, nunca en el proyecto, "
                "o guardarla después en Ajustes, «Llaves de "
                "fuentes».")
        if guardar_llave:
            return (
                "Tienes marcada «Guardar el token como llave de "
                "esta fuente», pero en esta vista previa no se "
                "ha escrito token que guardar y no se ha "
                "guardado ninguna llave: escribe el token y, al "
                f"cargar, quedará guardado {donde}, nunca en el "
                "proyecto. La clave de configuración de respaldo, "
                "si se usa, no se guarda como llave de esta "
                "fuente.")
        if pide_clave:
            return (
                "La clave se lee de la configuración de ETLMaster "
                "como respaldo; nunca se guarda en la base de datos "
                "ni como llave de esta fuente.")
        return ""

    def vista_previa_api(
        self, direccion: str, pide_clave: bool = False,
        clave: str | None = None, guardar_llave: bool = False,
    ) -> dict:
        """Vista previa de lo que devuelve una API web, sin guardar nada.

        La casilla ``guardar_llave`` que la interfaz ya envía
        marcada no se ignora ni se finge guardada: la nota declara
        que todavía no se ha guardado y que surtirá al cargar
sin marcar, declara que no se guarda y dónde sí.

        Args:
            direccion: dirección del servicio.
            pide_clave: si el servicio pide contraseña o clave.
            clave: token tecleado, solo para esta vista previa.
            guardar_llave: casilla ya marcada en el formulario.

        Returns:
            Dict {columnas, filas, total, nota_clave}.

        Raises:
            ValueError: con el motivo llano si no se puede leer.
        """
        direccion = fuentes_web.validar_direccion(direccion)
        clave_tecleada = clave.strip() if isinstance(clave, str) else ""
        columnas_nombres, filas = fuentes_web.leer_api(
            direccion,
            clave_tecleada or self._clave_api(pide_clave, direccion),
            bloquear_internas=self.modo_servidor,
        )
        columnas = detectar_tipos(columnas_nombres, filas)
        return {
            "columnas": _columnas_a_dicts(columnas),
            "filas": filas[:15],
            "total": len(filas),
            "nota_clave": self._nota_clave_vista_previa(
                clave_tecleada=bool(clave_tecleada),
                pide_clave=bool(pide_clave),
                guardar_llave=self._guardar_llave_marcada(guardar_llave)),
        }

    def cargar_api(
        self, proyecto_id: str, direccion: str, pide_clave: bool = False,
        clave: str | None = None, guardar_llave: bool = False,
    ) -> dict:
        """Carga una API web en bruto como fuente nueva.

        Args:
            proyecto_id: id del proyecto.
            direccion: dirección del servicio.
            pide_clave: si el servicio pide contraseña o clave.
            clave: token tecleado; no se guarda salvo que
                ``guardar_llave`` venga marcado, y entonces queda
                como llave de la fuente en el llavero (local) o
                cifrado por cuenta (servidor), nunca en el
                proyecto.
            guardar_llave: casilla de guardar el token al cargar.

        Returns:
            Detalle de la fuente creada.

        Raises:
            ValueError: si la dirección ya está en el proyecto o no se
                puede leer.
        """
        direccion = fuentes_web.validar_direccion(direccion)
        clave_tecleada = clave.strip() if isinstance(clave, str) else ""
        pide_clave = bool(pide_clave or clave_tecleada)
        columnas_nombres, filas = fuentes_web.leer_api(
            direccion,
            clave_tecleada or self._clave_api(pide_clave, direccion),
            bloquear_internas=self.modo_servidor,
        )
        nombre = _nombre_desde_direccion(direccion, "API web")
        # La dirección guardada va limpia de credenciales y de
        # parámetros sensibles; el token tecleado solo se
        # guarda si se marca, fuera de la base, nunca aquí.
        direccion_guardada = _limpiar_direccion(direccion)
        detalle_fuente = self._registrar_fuente(
            proyecto_id,
            nombre,
            "api",
            "api",
            f"api|{direccion_guardada.rstrip('/')}",
            {"direccion": direccion_guardada, "pide_clave": bool(pide_clave)},
            columnas_nombres,
            filas,
            "Esa dirección ya está en este proyecto. No hace falta traerla otra vez: "
            "usa la fuente que ya está. No se ha traído nada.",
        )
        llave, aviso_llave = self._intentar_guardar_llave_al_cargar(
            proyecto_id, detalle_fuente["id"], clave_tecleada,
            marcada=self._guardar_llave_marcada(guardar_llave),
            que="token")
        if llave == "guardada":
            verdad = (
                " El token tecleado quedó guardado como llave de "
                f"esta fuente {self._donde_llave_guardada()}, "
                "nunca en el proyecto: la pasada automática podrá "
                "traerla sola.")
        elif llave == "fallo":
            verdad = (" Se marcó guardar el token como llave de "
                      "esta fuente, pero no se ha guardado.")
        elif llave == "sin_valor":
            verdad = (" Se marcó guardar la llave de esta fuente, "
                      "pero no se escribió token que guardar, así "
                      "que no se ha guardado ninguna llave.")
        elif clave_tecleada:
            verdad = " El token tecleado no se ha guardado."
        elif pide_clave:
            verdad = (" Con su clave de configuración de respaldo, "
                      "sin guardarla como llave de esta fuente ni "
                      "en el proyecto.")
        else:
            verdad = ""
        self._hecho_registro_seguro(
            "fuente_conectada",
            f"Fuente conectada: la API «{nombre}»." + verdad,
            proyecto_id=proyecto_id,
            detalle={"origen": "api", "fuente": nombre},
        )
        if aviso_llave:
            detalle_fuente = dict(detalle_fuente)
            detalle_fuente["aviso_llave"] = aviso_llave
        return detalle_fuente

    def cargar_url(
        self, proyecto_id: str, direccion: str,
        guardar_llave: bool = False,
    ) -> dict:
        """Carga el archivo de una dirección web en bruto como fuente nueva.

        Args:
            proyecto_id: id del proyecto.
            direccion: enlace directo a un archivo de texto publicado
                (CSV, TSV, texto, JSON, JSONL, XML, YAML, HTML o .gz).

        Returns:
            Detalle de la fuente creada.

        Raises:
            ValueError: si la dirección ya está en el proyecto o el archivo
                no se puede leer.
        """
        self._rechazar_guardar_llave_sin_casilla(
            guardar_llave,
            accion="Cargar un archivo por dirección web",
            salida="Ese camino no pide contraseña ni token que "
                   "guardar; la llave de una fuente BD o API solo "
                   "se guarda marcando su casilla al cargarla o en "
                   "Ajustes, «Llaves de fuentes».")
        direccion = fuentes_web.validar_direccion(direccion)
        columnas_nombres, filas, formato = fuentes_web.leer_archivo_url(
            direccion, bloquear_internas=self.modo_servidor
        )
        nombre = _nombre_desde_direccion(direccion, "Archivo web")
        direccion_guardada = _limpiar_direccion(direccion)
        detalle_fuente = self._registrar_fuente(
            proyecto_id,
            nombre,
            "url",
            "url",
            f"url|{direccion_guardada.rstrip('/')}",
            {"direccion": direccion_guardada, "formato": formato},
            columnas_nombres,
            filas,
            "Esa dirección web ya está en este proyecto. No hace falta traerla otra vez: "
            "usa la fuente que ya está. No se ha traído nada.",
        )
        self._hecho_registro_seguro(
            "fuente_conectada",
            f"Fuente conectada: el archivo web «{nombre}» "
            f"({formato}), sin credenciales guardadas.",
            proyecto_id=proyecto_id,
            detalle={"origen": "url", "fuente": nombre},
        )
        return detalle_fuente
