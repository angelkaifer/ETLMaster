"""Fotos de salida y exportación a base de datos.

Congelar el resultado con fecha, compararlo con la foto
anterior y escribirlo en la base que la persona elija.
"""

import hashlib
import json
from datetime import date, datetime
from zoneinfo import ZoneInfo

from etlmaster.dominio.dominio import Carga, Fuente, Salida
from etlmaster.dominio.tipos import Columna, Tabla, convertir
from etlmaster.entrada import bases_datos

from .archivos import _Archivos
from .comun import _columnas_a_dicts, _con_cerrojo, _diferencia_esquema, _nuevo_id, _plural


class _SalidasFotos:
    @_con_cerrojo
    def guardar_foto_salida(
        self,
        proyecto_id: str,
        salida_id: str,
        nombre: str = "",
        fecha_foto: str = "",
        *,
        confirmar_antiguo: bool = False,
    ) -> dict:
        """Guarda una foto congelada del resultado de una salida.

        La foto queda como fuente inmutable del proyecto, con su nodo en
        el lienzo, para apilarla con fotos de otros cierres, cruzarla o
        meterla en «Histórico de cambios». Cada fila lleva además la
        columna «fecha de la foto». Reejecutar el origen después no la
        toca y no se puede volver a cargar encima.

        Args:
            proyecto_id: id del proyecto.
            salida_id: id de la salida cuyo resultado se congela.
            nombre: nombre visible; vacío, «salida · foto fecha».
            fecha_foto: fecha del cierre en ISO (aaaa-mm-dd) o
                dd/mm/aaaa; vacía, hoy en Europe/Madrid.
            confirmar_antiguo: ``True`` solo si se acepta congelar el
                resultado anterior habiendo cambios sin ejecutar.

        Returns:
            Detalle de la fuente foto creada, con ``mensaje`` y, si ya
            había otra foto de esta salida, ``comparacion`` con filas,
            columnas y totales numéricos frente a la anterior.

        Raises:
            ValueError: si la salida no existe, no se ha ejecutado, hay
                cambios sin ejecutar sin confirmar, la fecha no vale o
                ya hay una foto igual o con ese nombre, en llano.
        """
        self._proyecto_o_error(proyecto_id)
        self._comprobar_no_ejecutando(proyecto_id)
        salida = self._salida_o_error(proyecto_id, salida_id)
        nombre_visible = self._nombre_visible_salida(proyecto_id, salida)
        guardado, vigencia = self._guardado_y_vigencia(proyecto_id, salida.nodo_id)
        if guardado is None:
            raise ValueError(
                f"La salida «{nombre_visible}» todavía no tiene resultado: "
                "pulsa «▶ Ejecutar» en «3 · Trabajo» y "
                "después guarda la foto. No se ha guardado nada."
            )
        if vigencia["codigo"] != "actual" and not confirmar_antiguo:
            fecha = guardado.creado_en.astimezone(ZoneInfo("Europe/Madrid"))
            raise ValueError(
                f"La salida «{nombre_visible}» tiene cambios sin ejecutar: "
                f"lo guardado es del {fecha.strftime('%d/%m/%Y a las %H:%M')}. "
                "Ejecuta la transformación para congelar lo nuevo, o "
                "confirma que quieres la foto del resultado anterior."
            )
        ahora = self._ahora()
        fecha = self._fecha_foto(fecha_foto, ahora)
        nombre_limpio = " ".join((nombre or "").split()) or (
            f"{nombre_visible} · foto {fecha.strftime('%d/%m/%Y')}"
        )
        existentes = self.repo.listar_fuentes(proyecto_id)
        for fuente in existentes:
            if fuente.nombre.casefold() == nombre_limpio.casefold():
                raise ValueError(
                    f"Ya hay una fuente con ese nombre en este proyecto: "
                    f"«{fuente.nombre}». Ponle otro nombre a la foto; "
                    "no se ha guardado nada."
                )
        guardado_entero = (
            self.repo.resultado_por_huella(proyecto_id, salida.nodo_id, guardado.huella) or guardado
        )
        # Solo las filas que lleva la salida: las que no pasaron no se
        # mencionan ni entran en la foto.
        tabla = self._resultado_nodo_desde_guardado(guardado_entero).tabla
        nombres = [columna.nombre for columna in tabla.columnas]
        columna_fecha = "fecha de la foto"
        sufijo = 2
        while columna_fecha in nombres:
            columna_fecha = f"fecha de la foto ({sufijo})"
            sufijo += 1
        columnas = (*tabla.columnas, Columna(nombre=columna_fecha, tipo="fecha"))
        filas = [{**fila, columna_fecha: fecha.isoformat()} for fila in tabla.filas]
        huella = hashlib.sha256(
            json.dumps(
                {
                    "columnas": [(c.nombre, c.tipo) for c in columnas],
                    "filas": filas,
                },
                ensure_ascii=False,
                sort_keys=True,
                default=str,
            ).encode("utf-8")
        ).hexdigest()
        for fuente in existentes:
            detalle = fuente.detalle
            if (
                fuente.origen == "foto"
                and detalle.get("salida_id") == salida.id
                and detalle.get("fecha_foto") == fecha.isoformat()
                and fuente.huella_sha256 == huella
            ):
                raise ValueError(
                    f"Ya hay una foto igual de «{nombre_visible}» con fecha "
                    f"{fecha.strftime('%d/%m/%Y')}: «{fuente.nombre}». "
                    "No hace falta guardarla otra vez."
                )
        anterior = self._foto_anterior(existentes, salida.id)
        fuente = Fuente(
            id=_nuevo_id(),
            proyecto_id=proyecto_id,
            nombre=nombre_limpio,
            tipo_archivo="foto",
            huella_sha256=huella,
            columnas=columnas,
            creado_en=ahora,
            origen="foto",
            identidad=f"foto|{salida.id}|{fecha.isoformat()}|{huella}",
            detalle={
                "foto": True,
                "salida_id": salida.id,
                "salida_nombre": nombre_visible,
                "fecha_foto": fecha.isoformat(),
                "guardada_en": ahora.isoformat(),
                "ejecutado_en": guardado.creado_en.isoformat(),
                "num_filas": len(filas),
                "columna_fecha": columna_fecha,
                # Totales numéricos de la foto, para que el histórico
                # no recargue todas las filas en cada visita a Salida.
                "totales_foto": {
                    columna.nombre: self._suma_columna(filas, columna.nombre, columna.tipo)
                    for columna in columnas
                    if columna.nombre != columna_fecha
                    and columna.tipo in ("entero", "numero", "porcentaje", "duracion")
                },
            },
        )
        carga = Carga(
            id=_nuevo_id(),
            fuente_id=fuente.id,
            fecha=ahora,
            num_filas=len(filas),
            aviso_total=0,
        )
        self._guardar_fuente_nueva(
            fuente,
            carga,
            filas,
            f"Copia fija de hoy «{nombre_limpio}» guardada desde la salida "
            f"«{nombre_visible}» con {len(filas)} "
            f"{_plural(len(filas), 'fila', 'filas')}.",
        )
        detalle = self._detalle_fuente(fuente)
        detalle["mensaje"] = (
            f"Copia fija de hoy «{nombre_limpio}» guardada."
        )
        if anterior is not None:
            detalle["comparacion"] = self._comparar_fotos(anterior, fuente, filas)
            detalle["mensaje"] += " " + detalle["comparacion"]["resumen"]
        return detalle

    @staticmethod
    def _fecha_foto(texto: str, ahora: datetime) -> date:
        """Fecha del cierre escrita por la persona, o hoy en España.

        Args:
            texto: fecha ISO o dd/mm/aaaa; vacía vale hoy.
            ahora: instante actual UTC.

        Returns:
            Fecha de la foto.

        Raises:
            ValueError: si el texto no es una fecha válida, en llano.
        """
        limpio = (texto or "").strip()
        if not limpio:
            return ahora.astimezone(ZoneInfo("Europe/Madrid")).date()
        for formato in ("%Y-%m-%d", "%d/%m/%Y"):
            try:
                return datetime.strptime(limpio, formato).date()
            except ValueError:
                continue
        raise ValueError(
            f"La fecha de la foto «{limpio}» no vale: escríbela como "
            "aaaa-mm-dd o dd/mm/aaaa, por ejemplo 2026-12-31."
        )

    def _foto_anterior(self, fuentes: list[Fuente], salida_id: str) -> Fuente | None:
        """Foto más reciente ya guardada de una salida, si la hay.

        Args:
            fuentes: fuentes del proyecto.
            salida_id: salida de la que se busca foto anterior.

        Returns:
            La foto anterior o ``None``.
        """
        fotos = [
            fuente
            for fuente in fuentes
            if fuente.origen == "foto" and fuente.detalle.get("salida_id") == salida_id
        ]
        return max(fotos, key=lambda fuente: fuente.creado_en) if fotos else None

    def _comparar_fotos(self, anterior: Fuente, nueva: Fuente, filas_nuevas: list[dict]) -> dict:
        """Compara la foto nueva con la anterior de la misma salida.

        Args:
            anterior: foto ya guardada.
            nueva: foto recién guardada.
            filas_nuevas: filas de la foto nueva, con fecha incluida.

        Returns:
            Dict con filas, columnas que aparecen/desaparecen, totales
            de las columnas numéricas comunes y resumen en llano.
        """
        carga = self.repo.ultima_carga(anterior.id)
        filas_antes = self.repo.filas_de_carga(carga.id) if carga else []
        columna_fecha_antes = anterior.detalle.get("columna_fecha")
        columna_fecha_nueva = nueva.detalle.get("columna_fecha")
        nombres_antes = [c.nombre for c in anterior.columnas if c.nombre != columna_fecha_antes]
        nombres_nuevos = [c.nombre for c in nueva.columnas if c.nombre != columna_fecha_nueva]
        tipos_antes = {c.nombre: c.tipo for c in anterior.columnas}
        totales = []
        for columna in nueva.columnas:
            if columna.nombre == columna_fecha_nueva:
                continue
            if columna.tipo not in ("entero", "numero", "porcentaje", "duracion"):
                continue
            if tipos_antes.get(columna.nombre) != columna.tipo:
                continue
            antes = self._suma_columna(filas_antes, columna.nombre, columna.tipo)
            ahora_total = self._suma_columna(filas_nuevas, columna.nombre, columna.tipo)
            if antes is None or ahora_total is None:
                continue
            totales.append(
                {
                    "columna": columna.nombre,
                    "antes": antes,
                    "ahora": ahora_total,
                    "diferencia": round(ahora_total - antes, 10),
                }
            )
        diferencia_filas = len(filas_nuevas) - len(filas_antes)
        partes = [
            f"Frente a la foto anterior «{anterior.nombre}»: "
            f"{len(filas_antes)} → {len(filas_nuevas)} filas"
            + (f" ({diferencia_filas:+d})." if diferencia_filas else " (las mismas).")
        ]
        for total in totales:
            partes.append(
                f"«{total['columna']}» suma {self._numero_foto(total['antes'])} → "
                f"{self._numero_foto(total['ahora'])} "
                f"({self._numero_foto(total['diferencia'], signo=True)})."
            )
        return {
            "foto_anterior": anterior.nombre,
            "fecha_anterior": anterior.detalle.get("fecha_foto"),
            "filas_antes": len(filas_antes),
            "filas_ahora": len(filas_nuevas),
            "diferencia_filas": diferencia_filas,
            "columnas_nuevas": [n for n in nombres_nuevos if n not in nombres_antes],
            "columnas_que_ya_no_estan": [n for n in nombres_antes if n not in nombres_nuevos],
            "totales": totales,
            "resumen": " ".join(partes),
        }

    @staticmethod
    def _numero_foto(valor: float, *, signo: bool = False) -> str:
        """Número en español para el resumen de comparación de fotos.

        Args:
            valor: cantidad a enseñar.
            signo: si se enseña el ``+`` en los positivos.

        Returns:
            Texto con coma decimal y sin ceros de relleno.
        """
        texto = f"{valor:+,.4f}" if signo else f"{valor:,.4f}"
        texto = texto.replace(",", " ").replace(".", ",").replace(" ", ".")
        texto = texto.rstrip("0").rstrip(",")
        return texto if texto not in ("", "-0", "+0") else "0"

    @staticmethod
    def _suma_columna(filas: list[dict], columna: str, tipo: str) -> float | None:
        """Suma una columna numérica; ``None`` si algún valor no encaja.

        Args:
            filas: filas de la foto.
            columna: columna a sumar.
            tipo: tipo de la columna.

        Returns:
            Suma redondeada a 10 decimales, o ``None`` si hay un valor
            que no encaja (no se presenta un total que no es el total).
        """
        total = 0.0
        for fila in filas:
            valor = fila.get(columna)
            if valor is None or valor == "":
                continue
            try:
                convertido = convertir(valor, tipo)
            except (TypeError, ValueError):
                return None
            if not isinstance(convertido, (int, float)) or isinstance(convertido, bool):
                return None
            total += float(convertido)
        return round(total, 10)

    @staticmethod
    def _rechazar_guardar_llave_escritura(datos: dict) -> None:
        """Casilla marcada en escritura BD: rechazo llano, nunca silencio.

        Probar destino, previa, exportar y copia comparten verdad
escribir es otra acción, separada de traer datos;
        su contraseña no se guarda ni reutiliza la llave de leer.
        Solo se guarda al cargar marcando la casilla del formulario
        o en Ajustes, «Llaves de fuentes».
        """
        if _Archivos._guardar_llave_marcada(datos.get("guardar_llave")):
            raise ValueError(
                "Escribir en una base de datos no guarda ninguna "
                "llave: es otra acción, separada de traer datos, "
                "su contraseña se pide otra vez y no se guarda ni "
                "se reutiliza la llave guardada para leer. Solo "
                "se guarda al cargar marcando «Guardar la "
                "contraseña como llave de esta fuente» o en "
                "Ajustes, «Llaves de fuentes». No se ha escrito "
                "ni guardado nada.")

    @staticmethod
    def _conexion_exportacion(datos: dict, direccion_fijada: str | None = None) -> dict:
        """Extrae los campos de conexión de un cuerpo de exportación.

        Args:
            datos: cuerpo con conexión y, al exportar, tabla_destino,
                modo y clave.

        Returns:
            Dict solo con tipo, servidor, puerto, base_datos, usuario y
            contrasena (la contraseña solo viaja para conectar).
        """
        conexion = {
            campo: datos.get(campo)
            for campo in ("tipo", "servidor", "puerto", "base_datos", "usuario", "contrasena")
        }
        if direccion_fijada:
            # IP validada en servidor: conectar a ella sin re-resolver.
            conexion["direccion_fijada"] = direccion_fijada
        return conexion

    def probar_exportacion_bd(self, proyecto_id: str, salida_id: str, datos: dict) -> dict:
        """Prueba la conexión de destino de una salida, sin escribir nada.

        La contraseña solo se usa para conectar: no se guarda ni se
        devuelve, tampoco dentro de un mensaje de error.

        Args:
            proyecto_id: id del proyecto.
            salida_id: id de la salida que se quiere exportar.
            datos: {tipo, servidor, puerto, base_datos, usuario,
                contrasena}; ``guardar_llave`` marcado se rechaza
                en llano: probar el destino no guarda ninguna llave.

        Returns:
            Dict {ok, mensaje, tablas} con las tablas que ya hay en
            destino, para elegir una existente o poner una nueva.

        Raises:
            ValueError: si la salida no existe o no se puede conectar,
                con el motivo en lenguaje llano.
        """
        self._rechazar_guardar_llave_escritura(datos)
        self._salida_o_error(proyecto_id, salida_id)
        try:
            return self.probar_base_datos(
                self._conexion_exportacion(datos), solo_lectura=False)
        except ValueError as exc:
            raise ValueError(
                bases_datos.quitar_contrasena(str(exc), datos.get("contrasena"))
            ) from exc

    def _preparar_exportacion_bd(
        self, proyecto_id: str, salida_id: str, datos: dict
    ) -> tuple[Salida, str, str, list[str], tuple, Tabla]:
        """Valida lo común de previa y exportación a base de datos.

        Args:
            proyecto_id: id del proyecto.
            salida_id: id de la salida.
            datos: conexión más {tabla_destino, modo, clave}.

        Returns:
            Tupla (salida, modo, tabla_destino, clave, esquema, tabla)
            con la salida exigida al día.

        Raises:
            ValueError: en llano si algo no vale o la salida no está
                al día: en base de datos solo entra lo nuevo.
        """
        salida = self._salida_o_error(proyecto_id, salida_id)
        nombre_visible = self._nombre_visible_salida(proyecto_id, salida)
        modo = datos.get("modo") or ""
        if modo not in ("insertar", "actualizar"):
            raise ValueError("Elige si quieres insertar las filas o actualizar por clave.")
        tabla_destino = str(datos.get("tabla_destino") or "").strip()
        if not tabla_destino:
            raise ValueError("Pon el nombre de la tabla de destino: una de la lista o una nueva.")
        clave_cruda = datos.get("clave") or []
        if not isinstance(clave_cruda, list) or not all(
            isinstance(columna, str) for columna in clave_cruda
        ):
            raise ValueError("La clave debe ser una lista de columnas de la salida.")
        clave = [columna for columna in clave_cruda if columna]
        guardado = self._exigir_salida_al_dia(proyecto_id, salida)
        esquema = tuple(salida.esquema) or tuple(guardado.columnas)
        guardado_entero = (
            self.repo.resultado_por_huella(proyecto_id, salida.nodo_id, guardado.huella) or guardado
        )
        # Solo filas buenas: a la base de datos nunca llega un valor que
        # no encaja en el tipo de su columna.
        tabla = self._resultado_nodo_desde_guardado(guardado_entero).tabla
        if not esquema:
            esquema = tuple(tabla.columnas)
        if modo == "actualizar":
            if not clave:
                raise ValueError(
                    "Para actualizar, elige al menos una columna como clave: "
                    "es la que dice qué fila de destino corresponde a cada "
                    "fila de la salida."
                )
            nombres_esquema = [columna.nombre for columna in esquema]
            for columna_clave in clave:
                if columna_clave not in nombres_esquema:
                    raise ValueError(
                        f"La clave «{columna_clave}» no está en la salida "
                        f"«{nombre_visible}». Elige columnas de la salida."
                    )
        return salida, modo, tabla_destino, clave, esquema, tabla

    def previsualizar_exportacion_bd(self, proyecto_id: str, salida_id: str, datos: dict) -> dict:
        """Vista previa por números de exportar a BD, sin escribir nada.

        Enseña cuántas filas se insertarían, cuántas se actualizarían
        y cuántas se rechazarían por clave vacía o repetida, que no se
        borra ninguna fila en destino y que el lote es todo-o-nada.
        Reexportar actualizando por clave no duplica: las claves que
        ya están se actualizan. La contraseña solo se usa para mirar.

        Args:
            proyecto_id: id del proyecto.
            salida_id: id de la salida.
            datos: conexión más {tabla_destino, modo, clave}.

        Returns:
            Dict con el conteo, la tabla, el aviso de esquema si lo
            hay y el mensaje en llano.

        Raises:
            ValueError: en llano si algo no vale, la salida no está al
                día o no se puede conectar, sin la contraseña.
        """
        self._rechazar_guardar_llave_escritura(datos)
        direccion_fijada = self._validar_bd_en_servidor(datos)
        salida, modo, tabla_destino, clave, esquema, tabla = self._preparar_exportacion_bd(
            proyecto_id, salida_id, datos
        )
        try:
            previa = bases_datos.previsualizar_tabla_bd(
                self._conexion_exportacion(datos, direccion_fijada),
                tabla_destino,
                _columnas_a_dicts(esquema),
                [dict(fila) for fila in tabla.filas],
                modo,
                clave,
            )
        except ValueError as exc:
            raise ValueError(
                bases_datos.quitar_contrasena(str(exc), datos.get("contrasena"))
            ) from exc
        guardado, _vigencia = self._guardado_y_vigencia(proyecto_id, salida.nodo_id)
        diferencia = (
            _diferencia_esquema(tuple(salida.esquema), tuple(guardado.columnas))
            if guardado is not None
            else None
        )
        insertarian = previa["insertarian"]
        actualizarian = previa["actualizarian"]
        rechazadas = previa["rechazadas"]
        mensaje = (
            f"Se insertarían {insertarian} {_plural(insertarian, 'fila', 'filas')} "
            f"y se actualizarían {actualizarian} en «{tabla_destino}»"
            + (
                f"; se rechazarían {rechazadas} por {previa['motivo_rechazo']} "
                "y no se escribiría nada hasta corregirlas en el lienzo"
                if rechazadas
                else ""
            )
            + ". No se borra ninguna fila en destino y el lote es "
            "todo-o-nada: si algo falla, no queda media escritura."
            + (
                " La tabla destino todavía no existe: se creará con el "
                "esquema guardado de la salida al exportar."
                if not previa["tabla_existe"]
                else ""
            )
            + (f" {diferencia}" if diferencia else "")
        )
        return {
            **previa,
            "aviso_esquema": diferencia,
            "mensaje": mensaje,
        }

    def exportar_salida_bd(self, proyecto_id: str, salida_id: str, datos: dict) -> dict:
        """Exporta el resultado de una salida a una tabla de base de datos.

        Si la tabla destino no existe, se crea con el esquema guardado
        de la salida; si existe, sus columnas se validan. Insertar añade
        filas; actualizar actualiza por la clave elegida e inserta las
        claves nuevas. La contraseña solo se usa para conectar.

        Args:
            proyecto_id: id del proyecto.
            salida_id: id de la salida a exportar.
            datos: conexión {tipo, servidor, puerto, base_datos,
                usuario, contrasena} más {tabla_destino, modo, clave},
                con modo insertar o actualizar y clave como lista de
                columnas del esquema (obligatoria al actualizar).

        Returns:
            Dict {insertadas, actualizadas, tabla, mensaje} con el
            conteo exacto y el resumen en lenguaje llano.

        Raises:
            ValueError: si la salida no existe, el modo o la clave no
                valen, falta la tabla destino o la escritura falla, con
                el motivo en lenguaje llano y sin la contraseña.
        """
        self._rechazar_guardar_llave_escritura(datos)
        if datos.get("confirmado") is not True:
            raise ValueError(
                "Escribir en una base de datos es una acción separada "
                "de traer datos: falta tu confirmación expresa de qué "
                "tabla se crea o se actualiza y con cuántas filas. "
                "No se ha escrito nada.")
        direccion_fijada = self._validar_bd_en_servidor(datos)
        salida, modo, tabla_destino, clave, esquema, tabla = self._preparar_exportacion_bd(
            proyecto_id, salida_id, datos
        )
        nombre_visible = self._nombre_visible_salida(proyecto_id, salida)
        resultado = bases_datos.escribir_tabla_bd(
            self._conexion_exportacion(datos, direccion_fijada),
            tabla_destino,
            _columnas_a_dicts(esquema),
            [dict(fila) for fila in tabla.filas],
            modo,
            clave,
        )
        insertadas = resultado["insertadas"]
        actualizadas = resultado["actualizadas"]
        detalle_cuentas = (
            f"{'Insertada' if insertadas == 1 else 'Insertadas'} {insertadas} "
            f"{_plural(insertadas, 'fila', 'filas')}, "
            f"{'actualizada' if actualizadas == 1 else 'actualizadas'} {actualizadas} "
            f"en «{tabla_destino}»."
        )
        mensaje = f"Exportado a la tabla «{tabla_destino}»." 
        tipo = bases_datos.tipo_bd(datos.get("tipo") or "")
        self._registrar_actividad(
            proyecto_id,
            f"Salida «{nombre_visible}» exportada a la tabla «{tabla_destino}» "
            f"de {tipo['nombre']}: {detalle_cuentas}",
            self._ahora(),
        )
        return {
            "insertadas": insertadas,
            "actualizadas": actualizadas,
            "rechazadas": 0,
            "tabla": tabla_destino,
            "mensaje": mensaje,
        }
