"""Copias congeladas de informe: exportar y entregar.

Exportar congela una copia con fecha y destino; la copia no
cambia aunque el proyecto siga trabajando.
"""

from datetime import datetime
from zoneinfo import ZoneInfo

from etlmaster.dominio.informes import CopiaInforme, Informe
from etlmaster.entrada import bases_datos
from etlmaster.salida.escritores_entrega import escribir_pdf

from .comun import (
    _ESCRITORES,
    _FORMATOS_SALIDA,
    _MIMES,
    NOMBRES_TIPO_INFORME,
    _columnas_a_dicts,
    _con_cerrojo,
    _diferencia_esquema,
    _nombre_copia_congelada,
    _nuevo_id,
    _plural,
)
from .resumenes import _nombre_comprensible


class _InformesCopias:
    @_con_cerrojo
    def crear_informe(
        self,
        proyecto_id: str,
        nombre: str,
        salida_id: str,
        agrupar: list[str],
        medida: str,
        campo_medida: str | None = None,
        tipo: str = "informe",
        campo_base: str | None = None,
    ) -> dict:
        """Añade un elemento al dashboard sobre una salida.

        Args:
            proyecto_id: id del proyecto.
            nombre: nombre visible del elemento.
            salida_id: salida de la que salen los datos.
            agrupar: campos de agrupación según el tipo.
            medida: una de las medidas en informe; en estadística y
                R la fija el tipo.
            campo_medida: campo medido; vacío solo al contar filas.
            tipo: ``informe``, ``estadistica`` (resumen con R)
                o ``r`` (análisis con R en tiempo de ejecución).

        Returns:
            Detalle del elemento con su tabla ya calculada. Si es de R y
            R falta, el detalle lleva el aviso y el resto sigue igual.

        Raises:
            ValueError: si la salida no existe, el nombre viene vacío, los
                campos no están en el esquema o la medida no vale.
        """
        self._proyecto_o_error(proyecto_id)
        (
            _salida,
            nombre_limpio,
            campos,
            campo,
            medida_final,
            base_final,
        ) = self._validar_definicion_informe(
            proyecto_id, nombre, salida_id, agrupar, medida, campo_medida, tipo, campo_base
        )
        informe = Informe(
            id=_nuevo_id(),
            proyecto_id=proyecto_id,
            salida_id=salida_id,
            nombre=nombre_limpio,
            agrupar=campos,
            medida=medida_final,
            campo_medida=campo,
            creado_en=self._ahora(),
            tipo=tipo,
            parametros={"campo_base": base_final} if base_final else {},
        )
        self.repo.guardar_informe(informe)
        self._registrar_actividad(
            proyecto_id,
            f"{NOMBRES_TIPO_INFORME[tipo]} «{nombre_limpio}» añadido al dashboard.",
            self._ahora(),
        )
        return self._detalle_informe(proyecto_id, informe)

    @_con_cerrojo
    def editar_informe(
        self,
        proyecto_id: str,
        informe_id: str,
        nombre: str,
        salida_id: str,
        agrupar: list[str],
        medida: str,
        campo_medida: str | None = None,
        tipo: str = "informe",
        campo_base: str | None = None,
    ) -> dict:
        """Edita un elemento del dashboard conservando id y copias.

        Args:
            proyecto_id: id del proyecto.
            informe_id: id del elemento a editar.
            nombre: nombre visible nuevo.
            salida_id: salida de la que saldrán los datos.
            agrupar: campos de agrupación según el tipo.
            medida: una de las medidas en informe; en estadística y
                R la fija el tipo.
            campo_medida: campo medido; vacío solo al contar filas.
            tipo: ``informe``, ``estadistica`` o ``r``.

        Returns:
            Detalle del elemento ya recalculado.

        Raises:
            ValueError: si el elemento o la salida no existen o la nueva
                definición no encaja con el esquema.
        """
        anterior = self._informe_o_error(proyecto_id, informe_id)
        if anterior.tipo == "pieza":
            # La tarjeta del banco solo cambia de título desde aquí;
            # su contenido manda la pieza, que se edita en Salida.
            nombre_limpio = " ".join(str(nombre or "").split())[:200]
            if not nombre_limpio:
                raise ValueError("Pon un título a la tarjeta para poder guardarla.")
            tarjeta = Informe(
                id=anterior.id,
                proyecto_id=proyecto_id,
                salida_id=None,
                nombre=nombre_limpio,
                agrupar=(),
                medida="pieza",
                campo_medida=None,
                creado_en=anterior.creado_en,
                tipo="pieza",
                parametros=dict(anterior.parametros),
                pieza_id=anterior.pieza_id,
            )
            self.repo.guardar_informe(tarjeta)
            self._registrar_actividad(
                proyecto_id,
                f"Tarjeta del banco renombrada a «{nombre_limpio}».",
                self._ahora(),
            )
            return self._detalle_tarjeta_pieza(proyecto_id, tarjeta)
        (
            _salida,
            nombre_limpio,
            campos,
            campo,
            medida_final,
            base_final,
        ) = self._validar_definicion_informe(
            proyecto_id, nombre, salida_id, agrupar, medida, campo_medida, tipo, campo_base
        )
        parametros = dict(anterior.parametros)
        if base_final:
            parametros["campo_base"] = base_final
        else:
            parametros.pop("campo_base", None)
        informe = Informe(
            id=anterior.id,
            proyecto_id=proyecto_id,
            salida_id=salida_id,
            nombre=nombre_limpio,
            agrupar=campos,
            medida=medida_final,
            campo_medida=campo,
            creado_en=anterior.creado_en,
            tipo=tipo,
            parametros=parametros,
        )
        self.repo.guardar_informe(informe)
        self._registrar_actividad(
            proyecto_id,
            f"{NOMBRES_TIPO_INFORME[tipo]} «{nombre_limpio}» editado.",
            self._ahora(),
        )
        return self._detalle_informe(proyecto_id, informe)

    @_con_cerrojo
    def borrar_informe(self, proyecto_id: str, informe_id: str) -> None:
        """Quita un informe del dashboard conservando el registro de copias.

        Args:
            proyecto_id: id del proyecto.
            informe_id: id del informe.

        Raises:
            ValueError: si el informe no existe en ese proyecto.
        """
        informe = self._informe_o_error(proyecto_id, informe_id)
        self.repo.borrar_informe(informe_id)
        # Quitar la tarjeta no borra la pieza: sigue en el banco y se
        # puede volver a enviar cuando se quiera.
        texto = (
            f"Tarjeta «{informe.nombre}» quitada del dashboard; la "
            "pieza sigue en el banco de construcción."
            if informe.tipo == "pieza"
            else f"Informe «{informe.nombre}» eliminado."
        )
        self._registrar_actividad(proyecto_id, texto, self._ahora())

    def _exportar_copia_tarjeta_pieza(
        self,
        proyecto_id: str,
        informe: Informe,
        formato: str,
        confirmar_antiguo: bool,
    ) -> tuple[bytes, str, str]:
        """Copia congelada de una tarjeta del banco, con procedencia.

        Congela la tabla entera de la pieza tal cual está ahora (en un
        gráfico, su tabla exacta; en un texto, su texto), con la
        pieza de la que viene y la fecha de los datos en el PDF. Si la
        pieza está desactualizada solo se congela lo antiguo
        confirmándolo sabiendo su fecha; sin origen, sin configurar o
        en error no hay copia que congelar. Comparar sin R congela sus
        descriptivos con el aviso de que no hay contraste.
        """
        calculo = self._calculo_tarjeta_pieza(proyecto_id, informe)
        codigo = calculo["estado_datos"]["codigo"]
        if codigo == "desactualizada" and not confirmar_antiguo:
            raise ValueError(
                "La tarjeta se calcula sobre un resultado anterior con "
                "cambios sin ejecutar: vuelve al banco en Salida, "
                "ejecuta la pieza para congelar lo nuevo, o confirma "
                "que quieres congelar el resultado anterior con su fecha."
            )
        if codigo not in ("actual", "desactualizada") and not calculo["sin_contraste_r"]:
            raise ValueError(
                calculo["avisos"][0]
                if calculo["avisos"]
                else "Esta tarjeta no tiene cifras que congelar ahora mismo."
            )
        tabla = calculo["tabla"]
        ahora = self._ahora()
        procedencia = calculo["procedencia"]
        copia = CopiaInforme(
            id=_nuevo_id(),
            informe_id=informe.id,
            fecha=ahora,
            destino=f"archivo {formato.upper()}",
            formato=formato,
            proyecto_id=proyecto_id,
            informe_nombre=informe.nombre,
        )
        try:
            if formato == "pdf":
                ejecutado_en = calculo["estado_datos"].get("ejecutado_en")
                fecha_datos = (
                    datetime.fromisoformat(ejecutado_en)
                    .astimezone(ZoneInfo("Europe/Madrid"))
                    .strftime("%d/%m/%Y a las %H:%M")
                    if ejecutado_en
                    else "sin fecha de ejecución"
                )
                proyecto_pdf = self.repo.obtener_proyecto(proyecto_id)
                origen = [
                    "Origen de estas cifras: pieza "
                    f"«{_nombre_comprensible(procedencia['pieza_nombre'])}» "
                    f"({procedencia['pieza_titulo']}) del banco de "
                    "construcción en Salida, en tu proyecto "
                    f"«{proyecto_pdf.nombre if proyecto_pdf else ''}», "
                    f"datos del {fecha_datos}.",
                    "Fecha de esta copia fija de hoy: "
                    + ahora.astimezone(ZoneInfo("Europe/Madrid")).strftime("%d/%m/%Y a las %H:%M")
                    + ". La tarjeta en la aplicación sigue siendo dinámica.",
                ]
                if calculo["antiguo"]:
                    origen.append(
                        "Aviso: al congelar, la pieza estaba "
                        "desactualizada; estas cifras son de su último "
                        "resultado guardado, con su fecha arriba."
                    )
                if calculo["sin_contraste_r"]:
                    origen.append(
                        "Aviso: sin R no hay contraste; se congelan "
                        "los descriptivos y los supuestos comprobados, "
                        "sin intervalo ni valores p. R es un programa "
                        "aparte y no viene dentro de ETLMaster: en "
                        "la aplicación, cada aviso de que falta R "
                        "lleva el enlace oficial de CRAN para descargar "
                        "la última versión de R y el botón «Comprobar R»."
                    )
                origen.extend(calculo["supuestos"])
                origen.extend(f"Aviso: {aviso}" for aviso in calculo.get("avisos", []))
                contenido = escribir_pdf(
                    tabla, titulo=informe.nombre, origen=tuple(origen), total=None
                )
            else:
                contenido = _ESCRITORES[formato](tabla)
        except ValueError:
            raise
        except Exception:
            raise ValueError(
                "No se ha podido generar el archivo de la copia: algún "
                "valor de la tarjeta es demasiado grande para ese formato. "
                "Prueba con CSV o revisa los datos."
            ) from None
        self.repo.guardar_copia(copia, [dict(fila) for fila in tabla.filas])
        self._registrar_actividad(
            proyecto_id,
            f"Copia de la tarjeta «{informe.nombre}» exportada como {copia.destino}.",
            ahora,
        )
        return (contenido, _nombre_copia_congelada(informe.nombre, formato, ahora), _MIMES[formato])

    def _tarjeta_dashboard_o_error(
        self, proyecto_id: str, informe_id: str
    ) -> Informe:
        """Tarjeta del Dashboard ya existente en ese proyecto.

        Exportar copia solo baja tarjetas que ya viven en el
        Dashboard (enviadas desde la pieza Salida o informes
        guardados de antes): ningún id ajeno crea ni baja nada.
        """
        for informe in self.repo.listar_informes(proyecto_id):
            if informe.id == informe_id:
                return informe
        raise ValueError(
            "Esa tarjeta no existe en el Dashboard de este proyecto: "
            "exportar copia solo baja tarjetas del Dashboard ya "
            "existentes. Conecta el resultado a la pieza «Salida a "
            "Dashboard», pulsa «▶ Ejecutar» en el banco y luego "
            "exporta su tarjeta."
        )

    def exportar_copia_informe(
        self,
        proyecto_id: str,
        informe_id: str,
        formato: str,
        *,
        confirmar_antiguo: bool = False,
    ) -> tuple[bytes, str, str]:
        """Exporta una copia congelada del informe a archivo.

        La tabla se calcula en este momento y queda guardada tal cual, con
        fecha y destino, aunque después cambien los datos o se edite el
        informe. El dashboard sigue dinámico.

        Args:
            proyecto_id: id del proyecto.
            informe_id: id del informe.
            formato: pdf o cualquiera de los de datos (csv, xlsx, ods,
                json, xml, tsv, jsonl, yaml, html, sqlite, avro,
                parquet, feather, orc). El PDF es la
                copia para entregar, con el origen de las cifras.
            confirmar_antiguo: ``True`` solo si se aceptó congelar el
                resultado anterior sabiendo su fecha.

        Returns:
            Tupla (bytes, nombre de archivo, tipo MIME).

        Raises:
            ValueError: si el informe no existe, está roto o el formato
                no se admite.
        """
        informe = self._tarjeta_dashboard_o_error(proyecto_id, informe_id)
        formato = (formato or "").lower()
        if formato not in _ESCRITORES and formato != "pdf":
            raise ValueError(
                f"La copia del informe se puede exportar como PDF o como {_FORMATOS_SALIDA}."
            )
        if informe.tipo == "pieza":
            return self._exportar_copia_tarjeta_pieza(
                proyecto_id, informe, formato, confirmar_antiguo
            )
        calculo = self._calculo_informe(proyecto_id, informe)
        if calculo["estado_datos"]["codigo"] != "actual" and not confirmar_antiguo:
            raise ValueError(
                "El informe se calcula sobre un resultado anterior con "
                "cambios sin ejecutar: ejecuta la transformación para "
                "congelar lo nuevo, o confirma que quieres congelar el "
                "resultado anterior con su fecha."
            )
        tabla = calculo["tabla"]
        ahora = self._ahora()
        salida = self._salida_o_error(proyecto_id, informe.salida_id or "")
        nombre_visible = self._nombre_visible_salida(proyecto_id, salida)
        guardado, _vigencia = self._guardado_y_vigencia(proyecto_id, salida.nodo_id)
        diferencia = (
            _diferencia_esquema(tuple(salida.esquema), tuple(guardado.columnas))
            if guardado is not None
            else None
        )
        copia = CopiaInforme(
            id=_nuevo_id(),
            informe_id=informe.id,
            fecha=ahora,
            destino=f"archivo {formato.upper()}",
            formato=formato,
            proyecto_id=proyecto_id,
            informe_nombre=informe.nombre,
        )
        # Primero los bytes: si el escritor falla, no queda copia
        # registrada de una exportación que no ocurrió.
        try:
            if formato == "pdf":
                ejecutado_en = calculo["estado_datos"].get("ejecutado_en")
                fecha_datos = (
                    datetime.fromisoformat(ejecutado_en)
                    .astimezone(ZoneInfo("Europe/Madrid"))
                    .strftime("%d/%m/%Y a las %H:%M")
                    if ejecutado_en
                    else "sin fecha de ejecución"
                )
                proyecto_pdf = self.repo.obtener_proyecto(proyecto_id)
                origen = [
                    "Origen de estas cifras: tu salida "
                    f"«{_nombre_comprensible(nombre_visible)}» del proyecto "
                    f"«{proyecto_pdf.nombre if proyecto_pdf else ''}», "
                    f"ejecución del {fecha_datos}.",
                    "Fecha de esta copia fija de hoy: "
                    + ahora.astimezone(ZoneInfo("Europe/Madrid")).strftime("%d/%m/%Y a las %H:%M")
                    + ". El informe en la aplicación sigue siendo dinámico.",
                    f"Resume {calculo['filas_entrada']} "
                    f"{_plural(calculo['filas_entrada'], 'fila', 'filas')} "
                    "de la salida.",
                ]
                if calculo["estado_datos"]["codigo"] != "actual":
                    origen.append(
                        "Aviso: al congelar había cambios sin ejecutar; "
                        "estas cifras son del resultado anterior, con su "
                        "fecha arriba."
                    )
                if diferencia:
                    origen.append(diferencia)
                # Los avisos del cálculo viajan en la copia: quien la
                # recibe ve también lo que la app avisó (grupo sin
                # denominador, ausentes…), no solo las cifras.
                origen.extend(f"Aviso: {aviso}" for aviso in calculo.get("avisos", []))
                contenido = escribir_pdf(
                    tabla, titulo=informe.nombre, origen=tuple(origen), total=calculo["total"]
                )
            else:
                contenido = _ESCRITORES[formato](tabla)
        except ValueError:
            raise  # error llano del escritor (p. ej. falta el extra parquet)
        except Exception:
            raise ValueError(
                "No se ha podido generar el archivo de la copia: algún "
                "valor del informe es demasiado grande para ese formato. "
                "Prueba con CSV o revisa los datos."
            ) from None
        self.repo.guardar_copia(copia, [dict(fila) for fila in tabla.filas])
        self._registrar_actividad(
            proyecto_id,
            f"Copia del informe «{informe.nombre}» exportada como {copia.destino}."
            + (f" {diferencia}" if diferencia else ""),
            ahora,
        )
        return (contenido, _nombre_copia_congelada(informe.nombre, formato, ahora), _MIMES[formato])

    def probar_copia_informe_bd(self, proyecto_id: str, informe_id: str, datos: dict) -> dict:
        """Prueba la conexión destino de una copia, sin escribir nada.

        Args:
            proyecto_id: id del proyecto.
            informe_id: id del informe.
            datos: {tipo, servidor, puerto, base_datos, usuario,
                contrasena}; la contraseña solo se usa para conectar
                y ``guardar_llave`` marcado se rechaza en llano:
                probar el destino no guarda ninguna llave.

        Returns:
            Dict {ok, mensaje, tablas} con las tablas destino existentes.

        Raises:
            ValueError: si el informe no existe o no se puede conectar,
                con el motivo en lenguaje llano y sin la contraseña.
        """
        self._rechazar_guardar_llave_escritura(datos)
        self._tarjeta_dashboard_o_error(proyecto_id, informe_id)
        try:
            return self.probar_base_datos(
                self._conexion_exportacion(datos), solo_lectura=False)
        except ValueError as exc:
            raise ValueError(
                bases_datos.quitar_contrasena(str(exc), datos.get("contrasena"))
            ) from exc

    def exportar_copia_informe_bd(self, proyecto_id: str, informe_id: str, datos: dict) -> dict:
        """Congela una copia del informe escribiéndola en una base de datos.

        Reutiliza la exportación a BD de la salida: si la tabla destino no
        existe se crea con las columnas del informe; si existe, se insertan
        las filas o se actualizan por la clave elegida. Solo si la
        escritura termina bien se registra la copia congelada, con fecha y
        destino. La contraseña nunca se guarda ni se devuelve.

        Args:
            proyecto_id: id del proyecto.
            informe_id: id del informe.
            datos: conexión {tipo, servidor, puerto, base_datos, usuario,
                contrasena} más {tabla_destino, modo, clave}.

        Returns:
            Dict {insertadas, actualizadas, tabla, mensaje, copia} con el
            conteo exacto y la copia registrada.

        Raises:
            ValueError: si el informe no existe, el modo o la clave no
                valen, falta la tabla destino o la escritura falla, con el
                motivo en lenguaje llano y sin la contraseña.
        """
        self._rechazar_guardar_llave_escritura(datos)
        if datos.get("confirmado") is not True:
            raise ValueError(
                "Escribir la copia en una base de datos es una acción "
                "separada: falta tu confirmación expresa de la tabla "
                "destino y las filas. No se ha escrito nada.")
        direccion_fijada = self._validar_bd_en_servidor(datos)
        informe = self._tarjeta_dashboard_o_error(proyecto_id, informe_id)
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
            raise ValueError("La clave debe ser una lista de columnas del informe.")
        clave = [columna for columna in clave_cruda if columna]
        # En base de datos solo entra lo al día, igual que en Salida.
        if informe.tipo == "pieza":
            calculo_pieza = self._calculo_tarjeta_pieza(proyecto_id, informe)
            if (
                calculo_pieza["estado_datos"]["codigo"] != "actual"
                and not (calculo_pieza["sin_contraste_r"])
            ):
                raise ValueError(
                    calculo_pieza["avisos"][0]
                    if calculo_pieza["avisos"]
                    else "Esta tarjeta no está al día: vuelve al banco en "
                    "Salida y ejecuta la pieza antes de congelarla en "
                    "una base de datos."
                )
            tabla = calculo_pieza["tabla"]
        else:
            salida_informe = self._salida_o_error(proyecto_id, informe.salida_id or "")
            self._exigir_salida_al_dia(proyecto_id, salida_informe)
            tabla = self._calculo_informe(proyecto_id, informe)["tabla"]
        nombres = tabla.nombres()
        if modo == "actualizar":
            if not clave:
                raise ValueError(
                    "Para actualizar, elige al menos una columna como clave: "
                    "es la que dice qué fila de destino corresponde a cada "
                    "fila del informe."
                )
            for columna_clave in clave:
                if columna_clave not in nombres:
                    raise ValueError(
                        f"La clave «{columna_clave}» no está en el informe "
                        f"«{informe.nombre}». Elige columnas de su tabla."
                    )
        try:
            resultado = bases_datos.escribir_tabla_bd(
                self._conexion_exportacion(datos, direccion_fijada),
                tabla_destino,
                _columnas_a_dicts(tabla.columnas),
                [dict(fila) for fila in tabla.filas],
                modo,
                clave,
            )
        except ValueError as exc:
            raise ValueError(
                bases_datos.quitar_contrasena(str(exc), datos.get("contrasena"))
            ) from exc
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
        ahora = self._ahora()
        copia = CopiaInforme(
            id=_nuevo_id(),
            informe_id=informe.id,
            fecha=ahora,
            destino=f"base de datos {tipo['nombre']} · tabla «{tabla_destino}»",
            formato="base_datos",
            proyecto_id=proyecto_id,
            informe_nombre=informe.nombre,
        )
        self.repo.guardar_copia(copia, [dict(fila) for fila in tabla.filas])
        self._registrar_actividad(
            proyecto_id,
            f"Copia fija de hoy del informe «{informe.nombre}» "
            f"guardada en {copia.destino}: {detalle_cuentas}",
            ahora,
        )
        return {
            "insertadas": insertadas,
            "actualizadas": actualizadas,
            "tabla": tabla_destino,
            "mensaje": mensaje,
            "copia": {
                "id": copia.id,
                "fecha": copia.fecha.isoformat(),
                "destino": copia.destino,
                "formato": copia.formato,
            },
        }
