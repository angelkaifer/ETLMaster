"""Flujo de Trabajo: lienzo, previa y corrección guiada.

Guardar el lienzo, ver la previa de un paso con su muestra
etiquetada y deducir la corrección desde ejemplos.
"""

from typing import Any

from etlmaster.buscador.cuarentena import huella_codigo
from etlmaster.dashboard.ejecucion import (
    FILAS_MUESTRA_ALMACEN,
    FILAS_MUESTRA_PREPARAR,
    etiqueta_muestra_preparar,
    numero_es,
    validar_tamano_muestra_preparar,
)
from etlmaster.dominio.dominio import Conexion, Nodo, Salida
from etlmaster.dominio.tipos import Tabla, es_vacio, formatear_duracion
from etlmaster.trabajo.asistencia import (
    correcciones_error,
    deducir_desde_ejemplos,
    sugerir_siguiente,
)
from etlmaster.trabajo.flujo_ejecucion import ejecutar_flujo
from etlmaster.trabajo.flujo_validacion import validar_flujo
from etlmaster.trabajo.nodos import accion_por_id, existe_accion
from etlmaster.trabajo.panel_datos import consultar_panel, preparar_resultado

from .comun import _con_cerrojo, _coordenada, _firma_flujo, _nuevo_id
from .resumenes import _aviso_errores_previos, _estado_datos


class _Flujo:
    @staticmethod
    def _nodo_desde_dato(proyecto_id: str, dato: Any) -> Nodo:
        """Convierte un nodo del transporte (dict) o del dominio a Nodo.

        Args:
            proyecto_id: id del proyecto dueño del flujo.
            dato: Nodo o dict {id, tipo, accion, fuente_id, nombre,
                parametros, x, y}.

        Returns:
            Nodo del dominio con el proyecto correcto.

        Raises:
            ValueError: si el dato no tiene la forma esperada.
        """
        if isinstance(dato, Nodo):
            if dato.proyecto_id == proyecto_id:
                return dato
            dato = {
                "id": dato.id,
                "tipo": dato.tipo,
                "accion": dato.accion,
                "fuente_id": dato.fuente_id,
                "nombre": dato.nombre,
                "parametros": dict(dato.parametros),
                "x": dato.x,
                "y": dato.y,
                "padre_id": dato.padre_id,
                "nombre_propio": dato.nombre_propio,
            }
        if not isinstance(dato, dict):
            raise ValueError("Cada nodo del lienzo debe venir como un objeto con su tipo.")
        parametros = dato.get("parametros") or {}
        if not isinstance(parametros, dict):
            raise ValueError("Los parámetros de un nodo deben venir como un objeto.")
        return Nodo(
            id=str(dato.get("id") or _nuevo_id()),
            proyecto_id=proyecto_id,
            tipo=dato.get("tipo"),
            accion=dato.get("accion"),
            fuente_id=dato.get("fuente_id"),
            nombre=dato.get("nombre") or "",
            parametros=dict(parametros),
            x=_coordenada(dato.get("x")),
            y=_coordenada(dato.get("y")),
            padre_id=dato.get("padre_id"),
            nombre_propio=(
                bool(dato["nombre_propio"]) if isinstance(dato.get("nombre_propio"), bool) else None
            ),
        )

    @staticmethod
    def _conexion_desde_dato(proyecto_id: str, dato: Any) -> Conexion:
        """Convierte una conexión del transporte (dict) o del dominio.

        Args:
            proyecto_id: id del proyecto dueño del flujo.
            dato: Conexion o dict {id, origen_id, destino_id, salida, puerto}.

        Returns:
            Conexion del dominio con el proyecto correcto.

        Raises:
            ValueError: si el dato no tiene la forma esperada.
        """
        if isinstance(dato, Conexion):
            if dato.proyecto_id == proyecto_id:
                return dato
            dato = {
                "id": dato.id,
                "origen_id": dato.origen_id,
                "destino_id": dato.destino_id,
                "salida": dato.salida,
                "puerto": dato.puerto,
                "modo": dato.modo,
            }
        if not isinstance(dato, dict):
            raise ValueError("Cada conexión del lienzo debe venir como un objeto.")
        puerto = dato.get("puerto") or 0
        if isinstance(puerto, bool) or not isinstance(puerto, int):
            raise ValueError("El puerto de una conexión debe ser un número entero.")
        return Conexion(
            id=str(dato.get("id") or _nuevo_id()),
            proyecto_id=proyecto_id,
            origen_id=dato.get("origen_id"),
            destino_id=dato.get("destino_id"),
            salida=dato.get("salida") or "correcta",
            puerto=puerto,
            modo=dato.get("modo") or "copiar",
        )

    @staticmethod
    def _migrar_nodos(nodos: list) -> tuple[list, list[str]]:
        """Convierte pasos antiguos a su equivalente del menú actual.

        Equivalencia o visibilidad, nunca cambio silencioso: las fusiones
        se convierten con aviso y los pasos retirados quedan marcados
        pero ejecutables. No escribe nada; guardar el lienzo persiste la
        conversión.

        Args:
            nodos: nodos del lienzo tal cual están guardados o llegan.

        Returns:
            Par (nodos convertidos, avisos en lenguaje llano).
        """
        from etlmaster.trabajo import nodos as catalogo

        migrar = getattr(catalogo, "migrar_accion", None)
        if migrar is None:
            return nodos, []
        convertidos: list = []
        avisos: list[str] = []
        for nodo in nodos:
            if nodo.tipo != "accion" or not nodo.accion:
                convertidos.append(nodo)
                continue
            accion, parametros, aviso = migrar(nodo.accion, dict(nodo.parametros))
            if aviso:
                avisos.append(f"«{nodo.nombre}»: {aviso}")
            if accion != nodo.accion or parametros != dict(nodo.parametros):
                nodo = Nodo(
                    id=nodo.id,
                    proyecto_id=nodo.proyecto_id,
                    tipo=nodo.tipo,
                    accion=accion,
                    fuente_id=nodo.fuente_id,
                    nombre=nodo.nombre,
                    parametros=parametros,
                    x=nodo.x,
                    y=nodo.y,
                    padre_id=nodo.padre_id,
                    nombre_propio=nodo.nombre_propio,
                )
            convertidos.append(nodo)
        return convertidos, avisos

    @staticmethod
    def _es_retirada(accion: str | None) -> bool:
        """Dice si una acción es un paso retirado del menú.

        Args:
            accion: id de la acción o ``None``.

        Returns:
            ``True`` si sigue ejecutable pero ya no está en el menú.
        """
        if not accion or not existe_accion(accion):
            return False
        return bool(accion_por_id(accion).get("retirada"))

    def obtener_flujo(self, proyecto_id: str) -> dict:
        """Devuelve el lienzo guardado del proyecto.

        Args:
            proyecto_id: id del proyecto.

        Returns:
            Dict {nodos, conexiones} listo para el transporte.

        Raises:
            ValueError: si el proyecto no existe.
        """
        self._proyecto_o_error(proyecto_id)
        nodos, conexiones = self.repo.cargar_flujo(proyecto_id)
        nodos, avisos_migracion = self._migrar_nodos(nodos)
        for nodo in nodos:
            if nodo.accion == "mi_codigo_python":
                # Leer el flujo no cuarentena nada: la cuarentena nace
                # al importar y se levanta al aprobar la huella. Aquí
                # solo se refresca la huella de lo que sigue en
                # cuarentena, para que el editor enseñe la de ahora;
                # lo aprobado y el código propio quedan como están.
                parametros = dict(nodo.parametros or {})
                codigo_imp = parametros.get("codigo")
                if (
                    parametros.get("codigo_importado_sin_aprobar")
                    and isinstance(codigo_imp, str)
                    and codigo_imp.strip()
                ):
                    huella = huella_codigo(codigo_imp)
                    if huella in (parametros.get("huellas_codigo_aprobadas") or []):
                        parametros["codigo_importado_sin_aprobar"] = False
                    parametros["huella_codigo_importado"] = huella
                    nodo.parametros = parametros
        fuentes = {f.id: f for f in self.repo.listar_fuentes(proyecto_id)}
        # Qué fuentes ya tienen archivo cargado: la ficha de un hueco
        # de plantilla dice «Aún sin cargar» en su nombre y deja de
        # decirlo en cuanto su archivo llega.
        fuentes_cargadas = {
            fuente_id
            for fuente_id in fuentes
            if self.repo.ultima_carga(fuente_id) is not None
        }
        return {
            "ejecucion": self.estado_ejecucion(proyecto_id),
            "sugerencia_repetir": self._sugerencia_repetir(nodos, list(fuentes.values())),
            "avisos_migracion": avisos_migracion,
            "nodos": [
                {
                    "id": nodo.id,
                    "tipo": nodo.tipo,
                    "accion": nodo.accion,
                    "fuente_id": nodo.fuente_id,
                    "nombre": nodo.nombre,
                    "nombre_propio": nodo.nombre_propio,
                    "nombre_visible": (
                        self._nombre_visible_nodo(nodo, nodos, conexiones, fuentes)
                        if nodo.tipo == "salida"
                        else nodo.nombre
                    ),
                    "parametros": dict(nodo.parametros),
                    "x": nodo.x,
                    "y": nodo.y,
                    "padre_id": nodo.padre_id,
                    "fuente_cargada": nodo.fuente_id in fuentes_cargadas,
                    "retirada": self._es_retirada(nodo.accion),
                }
                for nodo in nodos
            ],
            "conexiones": [
                {
                    "id": conexion.id,
                    "origen_id": conexion.origen_id,
                    "destino_id": conexion.destino_id,
                    "salida": conexion.salida,
                    "puerto": conexion.puerto,
                    "modo": conexion.modo,
                }
                for conexion in conexiones
            ],
        }

    def _sugerencia_repetir(self, nodos: list, fuentes: list) -> dict | None:
        """Propuesta descubrible de «Repetir pasos por cada…» por sede/grupo.

        Si una fuente trae columna sede, grupo, centro, delegación o
        sucursal y todavía no hay caja que repita por ella, se propone
        en el lienzo (sin crear nada): los pasos de dentro se harían
        igual por cada valor y la salida juntada llevaría la columna
        como procedencia de cada fila. Con carga, se cuentan los
        valores distintos reales; sin carga, no se inventa ninguno.

        Returns:
            Dict {columna, fuente, valores, ejemplos} o ``None``.
        """
        candidatas = {"sede", "grupo", "centro", "delegacion", "sucursal"}
        ya_repite = {
            str(nodo.parametros.get("columna") or "").strip().lower()
            for nodo in nodos
            if nodo.tipo == "repetir"
        }
        for fuente in fuentes:
            for columna in fuente.columnas:
                clave = (
                    columna.nombre.strip()
                    .lower()
                    .replace("ó", "o")
                    .replace("á", "a")
                    .replace("é", "e")
                    .replace("í", "i")
                    .replace("ú", "u")
                )
                if clave not in candidatas or clave in ya_repite:
                    continue
                valores = None
                ejemplos: list[str] = []
                ultima = self.repo.ultima_carga(fuente.id)
                if ultima is not None:
                    clave_cache = (ultima.id, columna.nombre)
                    guardada = self._cache_sugerencia_repetir.get(
                        clave_cache)
                    if guardada is None:
                        vistos: dict[str, str] = {}
                        for fila in self.repo.filas_de_carga(ultima.id):
                            valor = fila.get(columna.nombre)
                            if valor is None or str(valor).strip() == "":
                                continue
                            vistos.setdefault(
                                str(valor).strip().lower(),
                                str(valor).strip())
                        guardada = (len(vistos),
                                    list(vistos.values())[:4])
                        if len(self._cache_sugerencia_repetir) >= 64:
                            self._cache_sugerencia_repetir.clear()
                        self._cache_sugerencia_repetir[clave_cache] = \
                            guardada
                    valores, ejemplos = guardada[0], list(guardada[1])
                    if valores < 2:
                        continue
                return {
                    "columna": columna.nombre,
                    "fuente": fuente.nombre,
                    "valores": valores,
                    "ejemplos": ejemplos,
                }
        return None

    @_con_cerrojo
    def guardar_flujo(self, proyecto_id: str, nodos: list, conexiones: list) -> dict:
        """Valida y guarda el lienzo sin ejecutar la transformación.

        Guardar no ejecuta: el esquema de cada salida se deduce de la
        muestra de preparación (o se conserva el anterior si el paso aún
        no puede trabajar) y la vigencia se deriva de la huella. Mover o
        renombrar no marca cambios sin ejecutar.

        Args:
            proyecto_id: id del proyecto.
            nodos: nodos del lienzo, como dicts del transporte u objetos.
            conexiones: conexiones del lienzo, como dicts u objetos.

        Returns:
            Dict {"ok": True} con el flujo guardado.

        Raises:
            ValueError: si el proyecto no existe o el flujo no es válido.
        """
        self._proyecto_o_error(proyecto_id)
        nodos_dominio = [self._nodo_desde_dato(proyecto_id, dato) for dato in nodos]
        # Aislamiento por proyecto: un nodo no puede apuntar a la
        # fuente de otro proyecto (quedaría roto y, en un servicio
        # multi-cliente, sería la puerta a datos ajenos).
        fuentes_propias = {fuente.id for fuente in self.repo.listar_fuentes(proyecto_id)}
        for nodo in nodos_dominio:
            if nodo.fuente_id and nodo.fuente_id not in fuentes_propias:
                raise ValueError(
                    "Ese nodo apunta a una fuente que no es de este "
                    "proyecto. Vuelve a cargar el lienzo y repite el "
                    "cambio; no se ha guardado nada."
                )
        nodos_dominio, _avisos = self._migrar_nodos(nodos_dominio)
        for nodo in nodos_dominio:
            if nodo.accion == "mi_codigo_python":
                parametros = dict(nodo.parametros or {})
                codigo = parametros.get("codigo")
                if isinstance(codigo, str) and codigo:
                    huella = huella_codigo(codigo)
                    aprobar = parametros.pop("aprobar_codigo_huella", None)
                    if aprobar == huella:
                        aprobadas = list(
                            parametros.get("huellas_codigo_aprobadas") or [])
                        if huella not in aprobadas:
                            aprobadas.append(huella)
                        parametros["huellas_codigo_aprobadas"] = aprobadas
                        parametros["codigo_importado_sin_aprobar"] = False
                    elif parametros.get("codigo_importado_sin_aprobar"):
                        parametros["huella_codigo_importado"] = huella
                    nodo.parametros = parametros
        conexiones_dominio = [self._conexion_desde_dato(proyecto_id, dato) for dato in conexiones]
        validar_flujo(nodos_dominio, conexiones_dominio)
        # Si solo han cambiado posiciones o nombres (arrastrar un nodo
        # guarda el lienzo), el resultado es el mismo: no se re-ejecuta el
        # flujo entero y cada salida conserva su esquema guardado.
        nodos_antes, conexiones_antes = self.repo.cargar_flujo(proyecto_id)
        # Compatibilidad: un cliente que no manda la marca de nombre
        # propio no la pierde ni la inventa. Si el nombre cambió respecto
        # a lo guardado, la persona renombró (propio, aunque escriba otro
        # «Salida N»); si no cambió, se conserva la marca anterior.
        sin_marca = {
            str(dato.get("id"))
            for dato in nodos
            if isinstance(dato, dict) and not isinstance(dato.get("nombre_propio"), bool)
        }
        antes_por_id = {nodo.id: nodo for nodo in nodos_antes}
        for nodo in nodos_dominio:
            anterior_nodo = antes_por_id.get(nodo.id)
            if nodo.id in sin_marca and anterior_nodo is not None:
                nodo.nombre_propio = (
                    True if nodo.nombre != anterior_nodo.nombre else anterior_nodo.nombre_propio
                )
        sin_cambios = _firma_flujo(nodos_antes, conexiones_antes) == _firma_flujo(
            nodos_dominio, conexiones_dominio
        )
        if not sin_cambios:
            self._comprobar_no_ejecutando(proyecto_id)
        try:
            self.repo.guardar_flujo(proyecto_id, nodos_dominio, conexiones_dominio)
        except Exception as error:
            if type(error).__name__ == "IntegrityError":
                raise ValueError(
                    "Algún nodo o conexión choca con otro ya guardado. "
                    "Vuelve a cargar el lienzo y repite el cambio."
                ) from None
            raise
        salidas_anteriores = {
            salida.nodo_id: salida for salida in self.repo.listar_salidas(proyecto_id)
        }
        if sin_cambios and salidas_anteriores:
            resultados = {}
        else:
            try:
                # Solo muestra para deducir el esquema: guardar el lienzo
                # nunca produce el resultado oficial ni lo marca al día.
                resultados = ejecutar_flujo(
                    nodos_dominio,
                    conexiones_dominio,
                    self._tablas_fuente(proyecto_id, limite_muestra=FILAS_MUESTRA_PREPARAR),
                )
            except Exception:  # una salida que no se puede ejecutar conserva su esquema
                resultados = {}
        salidas = []
        for nodo in nodos_dominio:
            if nodo.tipo != "salida":
                continue
            anterior = salidas_anteriores.get(nodo.id)
            resultado = resultados.get(nodo.id)
            if resultado is not None and resultado.estado in ("completado", "parcial"):
                esquema = tuple(resultado.tabla.columnas)
            elif anterior is not None:
                esquema = tuple(anterior.esquema)
            else:
                esquema = ()
            salidas.append(
                Salida(
                    id=anterior.id if anterior else _nuevo_id(),
                    proyecto_id=proyecto_id,
                    nodo_id=nodo.id,
                    nombre=nodo.nombre,
                    nombre_propio=nodo.nombre_propio,
                    esquema=esquema,
                )
            )
        self.repo.guardar_salidas(proyecto_id, salidas)
        # Huérfana al guardar el lienzo sin ejecutar:
        # si este guardado borra la salida que vigilaba una regla
        # activa (o la medida/columna de su cifra ya no está), su
        # nacimiento como no evaluable se guarda ahora, en el
        # instante en que dejó de poder vigilarse y sin ejecutar
        # nada; si no, chip y centro la declararían ese día pero
        # no entraría en ningún tramo del resumen. Pausada no
        # registra: no se comprueba hasta reactivarla.
        activas = [
            fila for fila in
            self.repo.listar_reglas_aviso_dashboard(proyecto_id)
            if fila.get("estado") == "activa"]
        if activas:
            salidas_repo = {
                s.id: s
                for s in self.repo.listar_salidas(proyecto_id)}
            candidatas = []
            for fila in activas:
                motivo = self._motivo_no_vigilable(
                    fila, salidas_repo)
                if motivo:
                    candidatas.append((
                        fila["id"],
                        motivo + " Ningún episodio se abre ni se "
                        "resuelve por esta regla; las demás se "
                        "evalúan."))
            self._registrar_nacimiento_huerfanas(
                proyecto_id, self._ahora(),
                "al guardar el lienzo sin ejecutar", candidatas)
        return {"ok": True, **self.obtener_flujo(proyecto_id)}

    @staticmethod
    def _origen_nodo(nodo: Nodo, nodos: list, conexiones: list) -> tuple[str, str]:
        """Nombre y origen llanos de un nodo para la cabecera del panel.

        Args:
            nodo: nodo cuyo panel se enseña.
            nodos: nodos del lienzo.
            conexiones: conexiones del lienzo.

        Returns:
            Par (nombre, origen): en una acción, después de qué entradas
            viene y qué acción es; en una fuente, sus datos en bruto; en
            una salida, el resultado y de qué nodo viene.
        """
        por_id = {n.id: n for n in nodos}
        predecesores = [
            por_id[conexion.origen_id].nombre
            for conexion in sorted(conexiones, key=lambda c: c.puerto)
            if conexion.destino_id == nodo.id
            and conexion.origen_id in por_id
            and not conexion.salida.startswith("entrada_")
            and conexion.salida != "salida_caja"
        ]
        if len(predecesores) > 1:
            lista = ", ".join(f"«{nombre}»" for nombre in predecesores[:-1])
            lista += f" y «{predecesores[-1]}»"
        elif predecesores:
            lista = f"«{predecesores[0]}»"
        else:
            lista = ""
        if nodo.tipo == "fuente":
            return nodo.nombre, f"Datos en bruto de la fuente «{nodo.nombre}»"
        if nodo.tipo == "salida":
            origen = "Resultado de la salida"
            if lista:
                origen += f" · viene de {lista}"
            return nodo.nombre, origen
        if nodo.tipo == "repetir":
            columna = str(nodo.parametros.get("columna") or "").strip()
            origen = "Pasos repetidos por cada valor"
            if columna:
                origen += f" de «{columna}»"
            if lista:
                origen += f" · viene de {lista}"
            return nodo.nombre, origen
        accion = (
            accion_por_id(nodo.accion)["nombre"]
            if nodo.accion and existe_accion(nodo.accion)
            else (nodo.accion or "Acción")
        )
        nombre = nodo.nombre or accion
        if lista:
            return nombre, f"Después de {lista} · {accion}"
        return nombre, accion

    def vista_previa(
        self,
        proyecto_id: str,
        nodo_id: str,
        limite: int = 15,
        desde: int = 0,
        buscar: str = "",
        solo_errores: bool = False,
        ordenar: str = "",
        direccion: str = "asc",
        columna_total: str = "",
        modo: str = "resultado",
        tamano_muestra: int = FILAS_MUESTRA_PREPARAR,
    ) -> dict:
        """Panel de datos de un nodo: resultado guardado o muestra.

        Con resultado guardado se enseña ese, entero, etiquetado al día
        o con cambios sin ejecutar; ``modo="muestra"`` enseña la muestra
        de preparación de la configuración actual, etiquetada con su
        tamaño. Sin ejecutar nunca, se enseña la muestra. La muestra
        nunca se guarda ni marca nada como ejecutado, sea cual sea su
        tamaño.

        El conjunto son las filas buenas y las de error propias del nodo
        juntas (buenas 1.N y errores a continuación). Las apartadas en
        nodos anteriores no se ven aquí: se cuentan solo en el aviso, y
        ``total_filas_error`` es únicamente de los errores propios visibles
        tras buscar, como ya era antes del panel.

        Args:
            proyecto_id: id del proyecto.
            nodo_id: id del nodo a previsualizar.
            limite: máximo de filas de la página.
            desde: primera fila de la página, desde 0.
            buscar: texto a buscar en cualquier columna, sin acentos.
            solo_errores: si solo se enseñan las filas de error.
            ordenar: columna por la que ordenar; vacío, orden de número.
            direccion: ``asc`` o ``desc``.
            columna_total: columna de los totales; vacío, sin totales.
            modo: ``resultado`` o ``muestra``.
            tamano_muestra: primeras filas de cada fuente en la muestra
. Se
                valida siempre, también en modo resultado.

        Returns:
            Dict del panel con nombre, origen, estado_datos y la consulta
            resuelta, más los campos de siempre: filas_error (como mucho
            50, tras buscar), avisos, descartadas, sugerencias y
. Si es muestra, ``muestra`` trae {tamano,
            etiqueta} y estado_datos su tamaño; si no, ``muestra`` es
            ``None``.

        Raises:
            ValueError: si el proyecto o el nodo no existen, el nodo no se
                puede ejecutar con sus parámetros, el tamaño de muestra
                no es válido o algún parámetro del panel no vale, en
                lenguaje llano.
        """
        self._proyecto_o_error(proyecto_id)
        tamano = validar_tamano_muestra_preparar(tamano_muestra)
        self._validar_paginacion(limite, desde)
        nodos, conexiones = self.repo.cargar_flujo(proyecto_id)
        nodo = next((n for n in nodos if n.id == nodo_id), None)
        if nodo is None:
            raise ValueError("Ese nodo no existe en el lienzo de este proyecto.")
        # Un paso de dentro de una caja no guarda resultado propio: el
        # panel enseña el resultado juntado de su caja, dicho en llano.
        id_efectivo = nodo.padre_id or nodo_id
        guardado, vigencia = self._guardado_y_vigencia(proyecto_id, id_efectivo)
        es_muestra = modo == "muestra" or guardado is None
        avisos_extra: list[str] = []
        if nodo.padre_id is not None:
            caja = next((n for n in nodos if n.id == nodo.padre_id), None)
            avisos_extra.append(
                f"«{nodo.nombre}» vive dentro de «{caja.nombre if caja else 'la caja'}»: "
                "se enseña el resultado juntado de la caja, valor a valor."
            )
        if es_muestra:
            resultado = self._ejecutar_muestra(
                proyecto_id, hasta_nodo_id=id_efectivo, tamano_muestra=tamano
            )[id_efectivo]
            etiqueta = etiqueta_muestra_preparar(tamano)
            estado = {**_estado_datos("muestra", etiqueta=etiqueta), "tamano_muestra": tamano}
            avisos_extra.append(
                f"Muestra para preparar: primeras {numero_es(tamano)} "
                "filas de cada fuente. El resultado completo existe solo "
                "tras «▶ Ejecutar»."
            )
            if vigencia["codigo"] == "cambios_sin_ejecutar":
                avisos_extra.append(
                    "Hay cambios sin ejecutar: esta muestra ya los incluye, "
                    "pero el resultado guardado sigue siendo el anterior."
                )
        else:
            resultado = self._resultado_nodo_desde_guardado(guardado)
            estado = {
                **{
                    clave: vigencia[clave]
                    for clave in (
                        "codigo",
                        "etiqueta",
                        "ejecutado_en",
                        "cambios_sin_ejecutar",
                        "motivo",
                    )
                },
                "tamano_muestra": None,
            }
            if not guardado.completo:
                avisos_extra.append(
                    "Este paso es muy grande: se guardaron los conteos "
                    f"exactos y una muestra de {FILAS_MUESTRA_ALMACEN} "
                    "filas. La salida sí está entera."
                )
        datos = preparar_resultado(
            tuple(resultado.tabla.columnas),
            list(resultado.tabla.filas),
            [
                (error.fila, error.columnas_malas, error.motivo)
                for error in resultado.filas_error
                if not error.descartada
            ],
        )
        panel = consultar_panel(
            datos,
            limite=limite,
            desde=desde,
            buscar=buscar,
            solo_errores=solo_errores,
            ordenar=ordenar,
            direccion=direccion,
            columna_total=columna_total,
        )
        nombre, origen = self._origen_nodo(nodo, nodos, conexiones)
        # Con resumen reconciliado de comprobación, el genérico de
        # previas repetiría la misma cifra con menos detalle.
        aviso_previos = (
            None
            if any(
                aviso.startswith("Cuentas reconciliadas:")
                for aviso in resultado.avisos
            )
            else _aviso_errores_previos(resultado.errores_previos)
        )
        return {
            "nombre": nombre,
            "origen": origen,
            "estado_datos": estado,
            "muestra": (
                {"tamano": tamano, "etiqueta": etiqueta_muestra_preparar(tamano)}
                if es_muestra
                else None
            ),
            **panel,
            "avisos": avisos_extra
            + list(resultado.avisos)
            + ([aviso_previos] if aviso_previos else []),
            "descartadas": resultado.descartadas,
            # Detalle al tocar las apartadas: fila, motivo concreto
            # y posición en la entrada; primeras 100, con el total
            # exacto en ``descartadas`` para decir cuántas se enseñan.
            "apartadas_descartadas": [
                {
                    "numero": apartada.numero,
                    "fila": dict(apartada.fila),
                    "motivo": apartada.motivo,
                }
                for apartada in resultado.detalle_descartadas[:100]
            ],
            "sugerencias": (
                []
                if not es_muestra and vigencia["codigo"] != "actual"
                else sugerir_siguiente(
                    resultado.tabla,
                    tuple(e for e in resultado.filas_error if not e.descartada),
                    accion=nodo.accion,
                    tipo_nodo=nodo.tipo,
                    es_hoja=not any(
                        c.origen_id == id_efectivo
                        and not c.salida.startswith("entrada_")
                        and c.salida != "salida_caja"
                        for c in conexiones
                    ),
                )
            ),
            "correcciones": (
                []
                if not es_muestra and vigencia["codigo"] != "actual"
                else correcciones_error(
                    resultado.tabla,
                    tuple(e for e in resultado.filas_error if not e.descartada),
                )
            ),
        }

    def _previa_paso_en_lienzo(
        self,
        proyecto_id: str,
        accion: str,
        parametros: dict,
        entradas: list,
        nodos: list,
        conexiones: list,
        tamano: int,
    ) -> tuple[list, Any, int]:
        """Tablas que llegan, resultado y filas antes de un paso suelto.

        Es el camino de siempre: ejecutar el flujo guardado sobre la
        muestra, tomar la tabla de cada entrada y aplicar la acción del
        diálogo sobre ella.
        """
        from etlmaster.trabajo.nodos import ejecutar_accion, tabla_errores_con_motivo

        resultados = ejecutar_flujo(
            nodos,
            conexiones,
            self._tablas_fuente(proyecto_id, limite_muestra=tamano),
        )
        por_id = {nodo.id: nodo for nodo in nodos}
        tablas: list = []
        for entrada_id in entradas or []:
            nodo = por_id.get(str(entrada_id))
            resultado = resultados.get(str(entrada_id))
            if (
                nodo is None
                or resultado is None
                or resultado.estado not in ("completado", "parcial")
            ):
                raise ValueError(
                    "Conecta este paso a una tabla que ya funcione para ver la previa."
                )
            # «Ver filas con errores» recibe la salida de error con
            # su motivo, no las filas buenas: la previa enseña eso.
            if accion == "ver_filas_con_errores":
                tablas.append(
                    tabla_errores_con_motivo(resultado.tabla.columnas, resultado.filas_error)
                )
            else:
                tablas.append(resultado.tabla)
        accion_info = accion_por_id(accion)
        if len(tablas) < int(accion_info["num_entradas"]):
            raise ValueError("Conecta este paso para ver la previa del impacto.")
        resultado = ejecutar_accion(accion, dict(parametros), tablas)
        return tablas, resultado, sum(len(tabla.filas) for tabla in tablas)

    def _previa_paso_dentro_de_caja(
        self,
        proyecto_id: str,
        editando: Nodo,
        accion: str,
        parametros: dict,
        nodos: list,
        conexiones: list,
        tamano: int,
    ) -> tuple[list, Any, int]:
        """Previa de un paso de dentro de una caja «Repetir por cada…».

        Se ejecuta el interior de la caja valor a valor hasta el paso
        que se edita, con los parámetros del diálogo en ese paso, y el
        resultado es su salida juntada. Así la previa calcula aunque el
        paso guardado aún no pueda trabajar, y nunca aplica la acción
        sobre la salida ya calculada de la caja. Las tablas de antes son
        las que llegan al paso: la que entra en la caja por su puerto o
        la salida juntada del paso anterior de dentro.
        """
        from etlmaster.trabajo.nodos import clave_grupo_repetir, tabla_errores_con_motivo

        por_id = {nodo.id: nodo for nodo in nodos}
        caja = por_id.get(editando.padre_id or "")
        if caja is None:
            raise ValueError(
                "Conecta este paso a una tabla que ya funcione para ver la previa."
            )
        hijos = {nodo.id for nodo in nodos if nodo.padre_id == caja.id}

        def necesarios_hasta(objetivo_id: str) -> set[str]:
            necesarios = {objetivo_id}
            pendientes = [objetivo_id]
            while pendientes:
                actual = pendientes.pop()
                for conexion in conexiones:
                    if (
                        conexion.destino_id == actual
                        and conexion.origen_id in hijos
                        and conexion.origen_id not in necesarios
                    ):
                        necesarios.add(conexion.origen_id)
                        pendientes.append(conexion.origen_id)
            return necesarios

        def ejecutar_hasta(objetivo_id: str, parametros_objetivo: dict | None) -> dict:
            necesarios = necesarios_hasta(objetivo_id)
            nodos_previa: list = []
            for nodo in nodos:
                if nodo.padre_id == caja.id and nodo.id not in necesarios:
                    continue
                if nodo.id == objetivo_id and parametros_objetivo is not None:
                    nodo = Nodo(
                        nodo.id,
                        nodo.proyecto_id,
                        nodo.tipo,
                        accion,
                        nodo.fuente_id,
                        nodo.nombre,
                        dict(parametros_objetivo),
                        nodo.x,
                        nodo.y,
                        padre_id=nodo.padre_id,
                    )
                nodos_previa.append(nodo)
            ids_previa = {nodo.id for nodo in nodos_previa}
            conexiones_previa = [
                conexion
                for conexion in conexiones
                if conexion.origen_id in ids_previa
                and conexion.destino_id in ids_previa
                and not (
                    conexion.destino_id == caja.id and conexion.salida == "salida_caja"
                )
            ]
            conexiones_previa.append(
                Conexion(
                    "__previa_salida_caja",
                    caja.proyecto_id,
                    objetivo_id,
                    caja.id,
                    "salida_caja",
                    0,
                )
            )
            return ejecutar_flujo(
                nodos_previa,
                conexiones_previa,
                self._tablas_fuente(proyecto_id, limite_muestra=tamano),
            )

        def resultado_caja_o_error(resultados: dict) -> Any:
            resultado = resultados.get(caja.id)
            if resultado is not None and resultado.estado in ("completado", "parcial"):
                return resultado
            if resultado is not None and resultado.estado == "sin_conectar":
                raise ValueError(
                    f"Conecta «{caja.nombre}» a una tabla que ya funcione "
                    "para ver la previa."
                )
            motivo = ""
            if resultado is not None:
                motivo = resultado.motivo or (resultado.avisos[0] if resultado.avisos else "")
            raise ValueError(
                motivo
                or "Conecta este paso a una tabla que ya funcione para ver la previa."
            )

        def tabla_de(resultado: Any, salida: str) -> Tabla:
            if salida == "error":
                if accion == "ver_filas_con_errores":
                    return tabla_errores_con_motivo(
                        resultado.tabla.columnas, resultado.filas_error
                    )
                return Tabla(
                    resultado.tabla.columnas,
                    [error.fila for error in resultado.filas_error],
                )
            return resultado.tabla

        resultados = ejecutar_hasta(editando.id, parametros)
        resultado = resultado_caja_o_error(resultados)

        # Cuántos valores se repiten: para contar las filas que llegan
        # por una entrada compartida, que cada valor ve entera.
        declaradas = caja.parametros.get("entradas")
        if not isinstance(declaradas, list):
            declaradas = []
        columna = str(caja.parametros.get("columna") or "").strip()
        valores: set = set()
        externas: dict[int, Any] = {}
        for conexion in conexiones:
            if conexion.destino_id != caja.id or conexion.salida == "salida_caja":
                continue
            externas[conexion.puerto] = conexion
            declaracion = (
                declaradas[conexion.puerto]
                if conexion.puerto < len(declaradas)
                and isinstance(declaradas[conexion.puerto], dict)
                else {}
            )
            if declaracion.get("modo") == "compartida":
                continue
            previo = resultados.get(conexion.origen_id)
            if previo is None or previo.estado not in ("completado", "parcial"):
                continue
            tabla_previa = tabla_de(previo, conexion.salida)
            columna_tabla = str(declaracion.get("columna") or columna)
            for fila in tabla_previa.filas:
                valores.add(clave_grupo_repetir(fila.get(columna_tabla)))
        num_valores = len(valores) or 1

        tablas: list = []
        filas_antes = 0
        entradas_paso = sorted(
            (
                conexion
                for conexion in conexiones
                if conexion.destino_id == editando.id and conexion.salida != "salida_caja"
            ),
            key=lambda conexion: conexion.puerto,
        )
        for conexion in entradas_paso:
            origen = por_id.get(conexion.origen_id)
            multiplicador = 1
            if (
                origen is not None
                and origen.id == caja.id
                and conexion.salida.startswith("entrada_")
            ):
                puerto_caja = int(conexion.salida.split("_")[1])
                externa = externas.get(puerto_caja)
                previo = resultados.get(externa.origen_id) if externa else None
                if externa is None or previo is None or previo.estado not in (
                    "completado",
                    "parcial",
                ):
                    raise ValueError(
                        f"Conecta «{caja.nombre}» a una tabla que ya funcione "
                        "para ver la previa."
                    )
                tabla = tabla_de(previo, externa.salida)
                declaracion = (
                    declaradas[puerto_caja]
                    if puerto_caja < len(declaradas)
                    and isinstance(declaradas[puerto_caja], dict)
                    else {}
                )
                if declaracion.get("modo") == "compartida":
                    multiplicador = num_valores
            elif origen is not None and origen.padre_id == caja.id:
                resultado_previo = resultado_caja_o_error(
                    ejecutar_hasta(origen.id, None)
                )
                tabla = tabla_de(resultado_previo, conexion.salida)
            else:
                raise ValueError(
                    "Conecta este paso a una tabla que ya funcione para ver la previa."
                )
            tablas.append(tabla)
            filas_antes += len(tabla.filas) * multiplicador
        return tablas, resultado, filas_antes

    def previa_impacto(
        self,
        proyecto_id: str,
        accion: str,
        parametros: dict,
        entradas: list,
        tamano_muestra: int = FILAS_MUESTRA_PREPARAR,
        nodo_id: str | None = None,
    ) -> dict:
        """Previa del impacto de un paso antes de guardarlo.

        Se calcula sobre la muestra de preparación (primeras filas de
        cada fuente, del tamaño elegido) y se etiqueta como muestra:
        nunca guarda el nodo, nunca ejecuta la transformación ni marca
        nada como ejecutado. Si el paso vive dentro de una caja
        «Repetir por cada…», la previa ejecuta el interior de la caja
        valor a valor hasta ese paso, con los parámetros del diálogo, y
        enseña su resultado juntado.

        Args:
            proyecto_id: id del proyecto.
            accion: id de la acción que se está configurando.
            parametros: parámetros tal cual están en el diálogo.
            entradas: ids de los nodos origen, en orden de puerto.
            tamano_muestra: primeras filas de cada fuente.
            nodo_id: id del paso que se está editando, si ya existe en
                el lienzo; dentro de una caja manda sobre ``entradas``.

        Returns:
            Dict con filas antes/después, errores, descartadas, avisos,
            columnas resultantes, si es muestra, su tamaño y hasta 5
            filas de ejemplo antes/después.

        Raises:
            ValueError: si el proyecto o la acción no existen, el tamaño
                de muestra no es válido o los parámetros no encajan, en
                lenguaje llano.
        """
        self._proyecto_o_error(proyecto_id)
        tamano = validar_tamano_muestra_preparar(tamano_muestra)
        if not existe_accion(accion):
            raise ValueError(f"La acción «{accion}» no existe en el menú.")
        if not isinstance(parametros, dict):
            raise ValueError("Los parámetros del paso deben venir como un objeto.")
        nodos, conexiones = self.repo.cargar_flujo(proyecto_id)
        nodos, _avisos = self._migrar_nodos(nodos)
        por_id = {nodo.id: nodo for nodo in nodos}
        editando = por_id.get(str(nodo_id)) if nodo_id else None
        if editando is not None and editando.padre_id is not None:
            # Dentro de una caja la entrada no es la salida ya juntada
            # de la caja ni el paso anterior suelto: se ejecuta el
            # interior hasta este paso con el borrador del diálogo.
            tablas, resultado, filas_antes = self._previa_paso_dentro_de_caja(
                proyecto_id, editando, accion, parametros, nodos, conexiones, tamano
            )
            accion_info = accion_por_id(accion)
            if len(tablas) < int(accion_info["num_entradas"]):
                raise ValueError("Conecta este paso para ver la previa del impacto.")
        else:
            if editando is not None:
                # Las entradas mandan por su puerto real, no por el
                # orden en que vengan en la lista: si falta la
                # principal y solo está la segunda, la previa no la
                # trata como principal; dice que conecte el paso,
                # como la ejecución.
                conexiones_entrada = sorted(
                    (
                        conexion
                        for conexion in conexiones
                        if conexion.destino_id == editando.id
                        and conexion.salida != "salida_caja"
                    ),
                    key=lambda conexion: conexion.puerto,
                )
                if conexiones_entrada:
                    puertos = {conexion.puerto for conexion in conexiones_entrada}
                    necesarias = int(accion_por_id(accion)["num_entradas"])
                    if any(puerto not in puertos for puerto in range(necesarias)):
                        raise ValueError(
                            "Conecta este paso para ver la previa del impacto."
                        )
                    entradas = [
                        conexion.origen_id for conexion in conexiones_entrada
                    ]
            tablas, resultado, filas_antes = self._previa_paso_en_lienzo(
                proyecto_id, accion, parametros, entradas, nodos, conexiones, tamano
            )
        ejemplo = []
        if tablas:
            # La previa se lee en llano: una duración sale «7:30», no
            # sus minutos guardados (450), igual que en el panel.
            def _legible(fila: dict, columnas: Any) -> dict:
                tipos = {columna.nombre: columna.tipo for columna in columnas}
                return {
                    nombre: (
                        formatear_duracion(valor)
                        if tipos.get(nombre) == "duracion"
                        and isinstance(valor, int | float)
                        and not isinstance(valor, bool)
                        else valor
                    )
                    for nombre, valor in fila.items()
                }

            for antes, despues in zip(tablas[0].filas[:5], resultado.tabla.filas[:5], strict=False):
                ejemplo.append(
                    {
                        "antes": _legible(dict(antes), tablas[0].columnas),
                        "despues": _legible(dict(despues), resultado.tabla.columnas),
                    }
                )
        # La previa enseña la tabla resultante tal cual quedará
        # (columnas con su tipo y primeras filas), sin fila de total
        # añadida por nosotros: sería modificar la tabla del cliente.
        tabla_resultante = {
            "columnas": [
                {"nombre": columna.nombre, "tipo": columna.tipo}
                for columna in resultado.tabla.columnas
            ],
            "filas": [
                _legible(dict(fila), resultado.tabla.columnas)
                for fila in resultado.tabla.filas[:8]
            ]
            if tablas
            else [dict(fila) for fila in resultado.tabla.filas[:8]],
            "total_filas": len(resultado.tabla.filas),
        }
        # Al agrupar están todas las filas, agrupadas; el aviso solo
        # toca si alguna fila no tiene la columna de agrupación o el
        # campo que se suma. Se cuentan de la tabla real que llega.
        filas_sin_valor: list[dict] = []
        if accion == "agrupar_resumir" and tablas:
            columnas_agrupar = parametros.get("agrupar") or []
            if isinstance(columnas_agrupar, str):
                columnas_agrupar = [columnas_agrupar]
            for nombre in columnas_agrupar:
                sin = sum(1 for fila in tablas[0].filas if es_vacio(fila.get(nombre)))
                if sin:
                    filas_sin_valor.append(
                        {"columna": nombre, "filas": sin, "papel": "agrupar"}
                    )
            for medida in parametros.get("medidas") or []:
                if not isinstance(medida, dict):
                    continue
                campo = medida.get("campo")
                if medida.get("medida") != "sumar" or not campo:
                    continue
                if any(
                    entrada["columna"] == campo and entrada["papel"] == "sumar"
                    for entrada in filas_sin_valor
                ):
                    continue
                sin = sum(1 for fila in tablas[0].filas if es_vacio(fila.get(campo)))
                if sin:
                    filas_sin_valor.append(
                        {"columna": campo, "filas": sin, "papel": "sumar"}
                    )
        return {
            "filas_antes": filas_antes,
            "filas_despues": len(resultado.tabla.filas),
            "filas_error": resultado.num_errores_reales,
            "descartadas": resultado.descartadas,
            "avisos": list(resultado.avisos),
            "columnas_despues": [columna.nombre for columna in resultado.tabla.columnas],
            "muestra": True,
            "tamano_muestra": tamano,
            "total_muestra": filas_antes,
            "ejemplo": ejemplo,
            "tabla_resultante": tabla_resultante,
            "filas_sin_valor": filas_sin_valor,
        }

    def deducir_ejemplos(
        self, proyecto_id: str, entrada_nodo_id: str, ejemplos: list, nueva_columna: str
    ) -> dict:
        """Deduce una columna desde ejemplos sin guardar ningún nodo.

        Args:
            proyecto_id: id del proyecto.
            entrada_nodo_id: nodo cuyas filas buenas alimentan los ejemplos.
            ejemplos: lista de {"fila": índice desde 0, "valor": texto}.
            nueva_columna: nombre pensado para la columna nueva.

        Returns:
            Dict {"deduccion": dict o None, "descripcion": texto o None,
            "motivo": texto si no se pudo deducir}.

        Raises:
            ValueError: si el proyecto o el nodo no existen, el nombre
                viene vacío o la columna ya existe.
        """
        self._proyecto_o_error(proyecto_id)
        nombre = (nueva_columna or "").strip()
        if not nombre:
            raise ValueError("Pon un nombre a la columna nueva antes de deducir.")
        nodos, _conexiones = self.repo.cargar_flujo(proyecto_id)
        if entrada_nodo_id not in {nodo.id for nodo in nodos}:
            raise ValueError("Ese nodo no existe en el lienzo de este proyecto.")
        resultado = self._ejecutar_muestra(proyecto_id, hasta_nodo_id=entrada_nodo_id)[
            entrada_nodo_id
        ]
        if resultado.tabla.columna(nombre) is not None:
            raise ValueError(f"Ya hay una columna llamada «{nombre}». Elige otro nombre.")
        deduccion = deducir_desde_ejemplos(
            resultado.tabla.nombres(), list(resultado.tabla.filas), list(ejemplos or [])
        )
        if deduccion is None:
            return {
                "deduccion": None,
                "descripcion": None,
                "motivo": "Con esos ejemplos no he podido deducir la transformación: "
                "prueba con otros ejemplos, por ejemplo escribiendo el valor "
                "completo de otra columna.",
            }
        return {
            "deduccion": deduccion,
            "descripcion": deduccion["descripcion"],
            "motivo": None,
        }
