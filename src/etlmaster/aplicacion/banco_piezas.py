"""Piezas del banco R: previa, código y envío al Dashboard.

La previa de una pieza, su código R visible y el envío de su
resultado al Dashboard como pieza enviada.
"""

from copy import deepcopy
from typing import Any

from etlmaster.banco_r import banco as banco_mod
from etlmaster.buscador.cuarentena import huella_codigo
from etlmaster.dominio.informes import Informe
from etlmaster.dominio.piezas_banco import CableBanco, ComponenteBanco, PiezaBanco
from etlmaster.dominio.tipos import es_vacio

from .comun import _columnas_a_dicts, _con_cerrojo, _coordenada, _nuevo_id
from .plantillas_contexto import _marcar_cuarentena
from .secretos import _sin_secretos


class _BancoPiezas:
    def previa_pieza_banco(
        self, proyecto_id: str, borrador: dict, probar_codigo: bool = False
    ) -> dict:
        """Previa del borrador de una pieza del banco, sin guardar nada.

        La previa del pie del editor evalúa una copia de la
        pieza con los parámetros del borrador contra la tabla que de
        verdad le entra por sus cables (guardados, o los propuestos
        en el borrador de una pieza nueva aún sin guardar). No guarda
        la pieza, no toca aguas abajo y no guarda resultado: aplicar
        sigue siendo el único gesto que guarda en el proyecto. El
        código propio o tocado solo se ejecuta si ``probar_codigo``
        viene pedido expresamente («Probar…»); el código importado
        en cuarentena no se ejecuta en previa ni probándolo, hasta
        aplicar la aprobación de su huella. La previa enseña el
        resultado real tal cual quedará en la inspección, columna a
        columna (en «Agrupar y resumir» solo agrupación y medida,
        canal e importe al sumar, sin columna «filas» ni cuentas de
        la agrupación; al contar, el conteo sí es el resultado): sin
        frase redactada y sin total automático añadido.

        Args:
            proyecto_id: id del proyecto.
            borrador: {id, tipo, nombre, parametros} de la pieza; una
                pieza nueva sin guardar trae además ``cables``
                propuestos [{origen_id, puerto_origen,
                puerto_destino}] hacia piezas guardadas.
            probar_codigo: ejecutar código propio/tocado solo si se
                pide expresamente.

        Returns:
            Dict con estado (ok/falta/critico/sin_probar/error/
            espera_r), motivo en llano, tabla/cifra/gráfico/texto del
            resultado, aviso de filas sin valor al agrupar, columnas
            que entran, procedencia y código R del borrador.

        Raises:
            ValueError: si el proyecto no existe, el tipo del
                borrador no está en el catálogo, o el borrador cambia
                el tipo de la pieza guardada.
        """
        self._proyecto_o_error(proyecto_id)
        if not isinstance(borrador, dict):
            raise ValueError("El borrador de la pieza no se entiende.")
        pieza_id = str(borrador.get("id") or "")
        evaluacion = self._evaluar_banco(proyecto_id)
        guardada = next(
            (pieza for pieza in evaluacion["piezas"] if pieza.id == pieza_id), None
        )
        tipo_borrador = str(borrador.get("tipo") or "")
        if guardada is None:
            # Pieza nueva en la mesa, aún sin guardar: solo se guarda
            # al aplicar el paso completo, así que su previa evalúa
            # el borrador con los cables propuestos, sin persistirla.
            if not pieza_id or banco_mod.pieza_catalogo(tipo_borrador) is None:
                raise ValueError("Esa pieza no existe en el banco de este proyecto.")
        elif tipo_borrador and tipo_borrador != guardada.tipo:
            raise ValueError("El borrador no puede cambiar el tipo de la pieza.")
        parametros = borrador.get("parametros") or {}
        if not isinstance(parametros, dict):
            raise ValueError("Los parámetros del borrador no encajan.")
        parametros = deepcopy(parametros)
        codigo_editado = parametros.get("codigo_r_editado")
        if isinstance(codigo_editado, str) and len(codigo_editado) > (
            banco_mod.MAX_CODIGO_R_EDITADO
        ):
            raise ValueError(
                "El código R pasa de "
                f"{banco_mod.MAX_CODIGO_R_EDITADO:,} caracteres. Acórtalo; "
                "no se ha aplicado nada."
            )
        # Aprobar la huella en el editor vale para la previa igual que
        # al guardar: solo esa huella exacta deja de estar en cuarentena.
        if isinstance(codigo_editado, str) and codigo_editado:
            aprobar = parametros.pop("aprobar_codigo_huella", None)
            if aprobar == huella_codigo(codigo_editado):
                aprobadas = list(parametros.get("huellas_codigo_aprobadas") or [])
                if aprobar not in aprobadas:
                    aprobadas.append(aprobar)
                parametros["huellas_codigo_aprobadas"] = aprobadas
                parametros["codigo_importado_sin_aprobar"] = False
        nombre_borrador = str(borrador.get("nombre") or "")
        tipo_pieza = guardada.tipo if guardada else tipo_borrador
        catalogo_pieza = banco_mod.pieza_catalogo(tipo_pieza) or {}
        pieza = PiezaBanco(
            id=pieza_id,
            proyecto_id=proyecto_id,
            tipo=tipo_pieza,
            nombre=(
                nombre_borrador.strip()[:200]
                or (
                    (guardada.nombre if guardada else "Elegir tabla")
                    if tipo_pieza == "elegir_tabla"
                    else str(catalogo_pieza.get("titulo") or tipo_pieza)
                )
            ),
            parametros=_sin_secretos(parametros),
            x=guardada.x if guardada else float(borrador.get("x") or 0),
            y=guardada.y if guardada else float(borrador.get("y") or 0),
        )
        cables = list(evaluacion["cables"])
        por_id_guardadas = {item.id for item in evaluacion["piezas"]}
        for propuesto in borrador.get("cables") or []:
            if not isinstance(propuesto, dict):
                continue
            origen_id = str(propuesto.get("origen_id") or "")
            if origen_id not in por_id_guardadas or origen_id == pieza_id:
                continue
            cable_propuesto = CableBanco(
                id=str(propuesto.get("id") or f"borrador-{origen_id}"),
                proyecto_id=proyecto_id,
                origen_id=origen_id,
                destino_id=pieza_id,
                puerto_origen=str(propuesto.get("puerto_origen") or "tabla"),
                puerto_destino=str(propuesto.get("puerto_destino") or "tabla"),
                salida=str(propuesto.get("salida") or "correcta"),
                modo=str(propuesto.get("modo") or "copiar"),
            )
            if not any(
                cable.origen_id == origen_id
                and cable.destino_id == pieza_id
                and cable.puerto_destino == cable_propuesto.puerto_destino
                for cable in cables
            ):
                cables.append(cable_propuesto)
        entradas_cables = [cable for cable in cables if cable.destino_id == pieza_id]
        por_id = {item.id: item for item in evaluacion["piezas"]}
        procedencia = [
            por_id[cable.origen_id].nombre
            for cable in entradas_cables
            if cable.origen_id in por_id
        ]
        tabla_entrada = None
        for cable in entradas_cables:
            if cable.puerto_destino != "tabla":
                continue
            origen = evaluacion["estados"].get(cable.origen_id) or {}
            tabla_entrada = banco_mod.tabla_de_cable(
                origen.get("resultado"), cable, cables
            )
            if tabla_entrada is not None:
                break
        # Columnas de todas las tablas que entran, en unión para lo
        # que ya la usa, y cada entrada por separado con su tabla
        # nombrada: las piezas de dos tablas (parecidos, coste,
        # necesidades, comparar) eligen en su editor de la principal
        # o de la segunda según el campo, nunca de la mezcla. Una
        # entrada conectada sin resultado va con su nombre y sin
        # columnas, para no correr la segunda a principal.
        columnas_entrada = []
        entradas_tabla = []
        vistas = set()
        for cable in entradas_cables:
            if cable.puerto_destino != "tabla":
                continue
            origen = evaluacion["estados"].get(cable.origen_id) or {}
            tabla_cable = banco_mod.tabla_de_cable(
                origen.get("resultado"), cable, cables
            )
            entradas_tabla.append(
                {
                    "nombre": (
                        por_id[cable.origen_id].nombre
                        if cable.origen_id in por_id
                        else ""
                    ),
                    "columnas": (
                        _columnas_a_dicts(tabla_cable.columnas)
                        if tabla_cable is not None
                        else []
                    ),
                }
            )
            if tabla_cable is None:
                continue
            for columna in _columnas_a_dicts(tabla_cable.columnas):
                if columna["nombre"] not in vistas:
                    vistas.add(columna["nombre"])
                    columnas_entrada.append(columna)
        tipos_entrada = {c["nombre"]: c["tipo"] for c in columnas_entrada}
        nombre_salida = ""
        contexto: dict[str, Any] = {"motor_r": self.motor_r}
        if pieza.tipo == "elegir_tabla":
            contexto, _huella = self._contexto_elegir_banco(
                proyecto_id, pieza, evaluacion["salidas"]
            )
            nombre_salida = str(contexto.get("nombre_salida") or "")
            tabla_entrada = contexto.get("tabla_salida")
            if tabla_entrada is not None:
                columnas_entrada = _columnas_a_dicts(tabla_entrada.columnas)
                entradas_tabla = [
                    {"nombre": nombre_salida, "columnas": columnas_entrada}
                ]
                tipos_entrada = {c["nombre"]: c["tipo"] for c in columnas_entrada}
            if nombre_salida:
                procedencia = [nombre_salida]
        tocado = banco_mod.es_codigo_tocado(
            pieza, nombre_salida, tipos=tipos_entrada
        )
        propio = pieza.tipo == "mi_codigo_r"
        codigo = {
            "codigo": banco_mod.codigo_r_pieza(
                pieza, nombre_salida, tipos=tipos_entrada
            ),
            "codigo_generado": banco_mod.codigo_r_generado(
                pieza, nombre_salida, tipos=tipos_entrada
            ),
            "tocado": tocado,
            "propio": propio,
            "editable": pieza.tipo in banco_mod.TIPOS_CODIGO_R_EDITABLE,
            "del_borrador": True,
            "cuarentena": bool(
                parametros.get("codigo_importado_sin_aprobar")
                or (guardada and guardada.parametros.get(
                    "codigo_importado_sin_aprobar"))
            ),
        }
        campos_cifra = []
        for cable in entradas_cables:
            if cable.puerto_destino != "cifra":
                continue
            resultado_origen = (
                evaluacion["estados"].get(cable.origen_id) or {}
            ).get("resultado") or {}
            if isinstance(resultado_origen.get("cifra"), dict):
                campos_cifra.append({
                    "origen_id": cable.origen_id,
                    "nombre": por_id[cable.origen_id].nombre,
                    "campos": [
                        campo
                        for campo, valor in resultado_origen["cifra"].items()
                        if valor is not None
                    ],
                })
        base: dict[str, Any] = {
            "pieza_id": pieza_id,
            "tipo": pieza.tipo,
            "estado": "falta",
            "motivo": "",
            "critico": False,
            "columna_que_falta": "",
            "tabla": None,
            "total_filas_tabla": 0,
            "cifra": None,
            "grafico": None,
            "texto": None,
            "ecuacion": None,
            "aviso_faltantes": "",
            "columnas_entrada": columnas_entrada,
            "entradas_tabla": entradas_tabla,
            "campos_cifra": campos_cifra,
            "procedencia": procedencia,
            "codigo_r": codigo,
            "codigo_tocado": tocado,
            "codigo_propio": propio,
        }
        # Cuarentena: el código importado sin aprobar en lo guardado
        # no se ejecuta en previa, ni siquiera al probarlo ni tras
        # aprobar su huella en el borrador: primero se aplica la
        # aprobación y después se ejecuta la pieza ya guardada.
        codigo_borrador = str(parametros.get("codigo_r_editado") or "")
        aprobadas_guardadas = (
            list(guardada.parametros.get("huellas_codigo_aprobadas") or [])
            if guardada else []
        )
        en_cuarentena = bool(codigo_borrador) and (
            bool(parametros.get("codigo_importado_sin_aprobar"))
            and huella_codigo(codigo_borrador) not in aprobadas_guardadas
            or bool(guardada and guardada.parametros.get(
                "codigo_importado_sin_aprobar"))
            and huella_codigo(codigo_borrador) not in aprobadas_guardadas
        )
        if en_cuarentena:
            base.update(
                estado="cuarentena",
                motivo=(
                    "Código importado en cuarentena: revísalo y aprueba "
                    "su huella antes de aplicar; no se ejecuta en "
                    "previa, ni siquiera al probarlo."
                ),
            )
            return base
        # Columna configurada que ya no llega a la entrada de su
        # campo: rompe la lógica de la pieza (error crítico), no es
        # una simple falta por elegir. Cada campo se valida contra
        # su tabla, la misma lista que el editor enseña: en una
        # pieza de dos tablas una columna de la segunda elegida para
        # un campo de la primera se dice en llano, sin fingir que
        # desapareció.
        if columnas_entrada and not tocado:
            for clave_campo, nombre_columna in (
                self._columnas_configuradas_banco(pieza)
            ):
                motivo = self._motivo_columna_fuera_de_su_entrada(
                    clave_campo, nombre_columna, entradas_tabla, pieza
                )
                if motivo:
                    base.update(
                        estado="critico",
                        critico=True,
                        columna_que_falta=nombre_columna,
                        motivo=motivo,
                    )
                    return base
        faltante = banco_mod.configuracion_faltante(pieza, cables)
        if pieza.tipo == "elegir_tabla" and contexto.get("salida_inexistente"):
            faltante = (
                "La tabla que entra ya no está en el proyecto. "
                "Abre la pieza «Elegir tabla» y elige otra salida de Trabajo."
            )
        if faltante:
            # La cuarentena se dice como falta y no se ejecuta en previa.
            if "cuarentena" in faltante.lower():
                base["estado"] = "cuarentena"
            base["motivo"] = faltante
            return base
        # Sin entrada al día no se inventa resultado con lo guardado.
        for cable in entradas_cables:
            estado_origen = evaluacion["estados"][cable.origen_id]
            if estado_origen["codigo"] == "al_dia":
                continue
            resultado_origen = estado_origen["resultado"] or {}
            if (
                cable.puerto_destino == "tabla"
                and resultado_origen.get("espera_r")
                and banco_mod.tabla_de_cable(resultado_origen, cable, cables)
                is not None
            ):
                continue
            origen = por_id[cable.origen_id]
            base["motivo"] = (
                f"Espera a «{origen.nombre}», que está "
                f"{self._ETIQUETAS_ESTADO_BANCO[estado_origen['codigo']].lower()}: "
                + (estado_origen["motivo"] or "revisa esa pieza en la mesa.")
            )
            return base
        if pieza.tipo == "elegir_tabla" and tabla_entrada is None:
            base["motivo"] = (
                "La tabla que entra todavía no tiene resultado guardado: "
                "ejecuta en Trabajo y vuelve aquí. No se inventa ninguna cifra."
            )
            return base
        if (propio or tocado) and not probar_codigo:
            base.update(
                estado="sin_probar",
                motivo=(
                    "Tu código R no se ejecuta al teclear: pulsa "
                    + ("«Probar mi código»" if propio
                       else "«Probar código tocado»")
                    + " para ver la previa. Todavía no "
                    "se ha aplicado nada."
                ),
            )
            return base
        entradas = [
            {
                "cable": cable,
                "cables": cables,
                "origen_id": cable.origen_id,
                "resultado": evaluacion["estados"][cable.origen_id]["resultado"],
            }
            for cable in entradas_cables
        ]
        # Aviso solo si toca al agrupar: filas sin columna de
        # agrupación o sin campo que se mide, contadas de la tabla
        # real que entra. Si todas tienen, silencio.
        if pieza.tipo == "agrupar_resumir" and tabla_entrada is not None:
            campos = banco_mod.campos_agrupar(pieza)
            medida = banco_mod.medida_agrupar(pieza)
            campo_medida = str(pieza.parametros.get("campo_medida") or "").strip()
            sin_agrupar = sum(
                1
                for fila in tabla_entrada.filas
                if any(es_vacio(fila.get(campo)) for campo in campos)
            )
            sin_medida = (
                sum(
                    1
                    for fila in tabla_entrada.filas
                    if es_vacio(fila.get(campo_medida))
                )
                if medida != "contar" and campo_medida
                else 0
            )
            frases = []
            if sin_agrupar:
                # Sin valor de agrupación no se tira la fila: forma su
                # propio grupo con el hueco vacío («—» en la tabla) y
                # entra en el cálculo, igual que dice la inspección.
                frases.append(
                    f"Hay {sin_agrupar} "
                    f"{'fila' if sin_agrupar == 1 else 'filas'} sin "
                    + " o ".join(f"«{campo}»" for campo in campos)
                    + ": "
                    + ("forma" if sin_agrupar == 1 else "forman")
                    + " su propio grupo con ese hueco vacío (se ve como "
                    "«—») y "
                    + ("entra" if sin_agrupar == 1 else "entran")
                    + " en el cálculo, no se "
                    + ("ha tirado" if sin_agrupar == 1 else "han tirado")
                    + "."
                )
            if sin_medida:
                frases.append(
                    f"Hay {sin_medida} "
                    f"{'fila' if sin_medida == 1 else 'filas'} sin "
                    f"«{campo_medida}»: no "
                    + ("entra" if sin_medida == 1 else "entran")
                    + " en el cálculo de la medida."
                )
            if frases:
                base["aviso_faltantes"] = (
                    " ".join(frases)
                    + " Revísalas antes de aplicar; el resto se agrupa igual."
                )
        try:
            resultado = banco_mod.ejecutar_pieza(pieza, entradas, contexto)
        except banco_mod.ErrorPiezaBanco as error:
            datos = error.datos or {}
            # La ecuación en llano no necesita R: si el ajuste ya
            # estaba calculado, la previa la enseña también en la
            # espera, encima del motivo.
            base["ecuacion"] = datos.get("ecuacion")
            if datos.get("espera_r"):
                base.update(estado="espera_r", motivo=self._FRASE_ESPERA_R)
            else:
                base.update(estado="error", motivo=str(error))
            return base
        except ValueError as error:
            base.update(estado="error", motivo=str(error))
            return base
        # Tal cual la inspección tras aplicar: ninguna columna se
        # recorta ni se añade aquí; agrupar ya sale solo con
        # agrupación y medida (al contar, el conteo es el resultado).
        tabla = resultado.get("tabla") if isinstance(resultado.get("tabla"), dict) else None
        filas_tabla = list(tabla.get("filas") or []) if tabla else []
        base.update(
            estado="ok",
            motivo="",
            tabla=(
                {"columnas": tabla.get("columnas") or [], "filas": filas_tabla[:50]}
                if tabla
                else None
            ),
            total_filas_tabla=len(filas_tabla),
            cifra=resultado.get("cifra"),
            grafico=resultado.get("grafico"),
            texto=resultado.get("texto"),
            ecuacion=resultado.get("ecuacion"),
        )
        return base

    @staticmethod
    def _columnas_configuradas_banco(
        pieza: PiezaBanco,
    ) -> list[tuple[str, str]]:
        """Columnas que la configuración espera, con su campo.

        El campo dice de qué entrada elige cada columna, así que la
        previa valida cada una contra su tabla y no contra la mezcla
        de las dos.

        Args:
            pieza: pieza del borrador.

        Returns:
            Lista de (clave del campo, nombre de columna) sin repetir.
        """
        parametros = pieza.parametros
        claves = (
            "columna", "campo_medida", "campo_base", "columna_grupo",
            "columna_valor", "columna_filas", "columna_columnas",
            "columna_x", "columna_y", "columna_respuesta",
            "columna_tiempo", "columna_texto", "columna_realidad",
            "columna_puntuacion", "columna_prevision",
            "columna_intervalo_min", "columna_intervalo_max",
        )
        columnas: list[tuple[str, str]] = []
        medida = banco_mod.medida_agrupar(pieza)
        for clave in claves:
            if pieza.tipo == "agrupar_resumir" and clave == "campo_medida" and medida == "contar":
                continue
            if pieza.tipo == "agrupar_resumir" and clave == "campo_base" and medida not in (
                "porcentaje", "media_ponderada"
            ):
                continue
            valor = parametros.get(clave)
            if isinstance(valor, str) and valor.strip():
                columnas.append((clave, valor.strip()))
        columnas.extend(
            ("agrupar_campos", nombre)
            for nombre in banco_mod.campos_agrupar(pieza)
        )
        columnas.extend(
            ("columnas_predictoras", nombre)
            for nombre in banco_mod.columnas_predictoras(pieza)
        )
        catalogo = banco_mod.pieza_catalogo(pieza.tipo) or {}
        for campo in catalogo.get("campos") or []:
            valor = parametros.get(campo.get("clave"))
            if campo.get("tipo") == "columna" and isinstance(valor, str) and valor.strip():
                columnas.append((campo["clave"], valor.strip()))
            elif campo.get("tipo") == "columnas" and isinstance(valor, list):
                columnas.extend(
                    (campo["clave"], str(item).strip())
                    for item in valor
                    if str(item).strip()
                )
        return list(dict.fromkeys(columnas))

    def _motivo_columna_fuera_de_su_entrada(
        self,
        clave_campo: str,
        nombre: str,
        entradas_tabla: list[dict],
        pieza: PiezaBanco | None = None,
    ) -> str:
        """Aviso en llano si la columna no está en la tabla de su campo.

        Con una sola entrada es la frase de siempre, salvo en
        «Comparar esperado y real» cuando lo guardado pide las dos
        tablas (columnas que emparejan, o la cantidad real que ya no
        está en la primera): ahí se dice que falta conectar la
        segunda, sin fingir que la columna desapareció. Con dos, si
        la columna está en la otra tabla se dice dónde está y de cuál
        elige este campo; el campo que empareja las dos exige la
        columna en ambas. Una entrada sin conectar o sin resultado
        todavía no da este aviso: eso lo dice la falta de conexión o
        la espera de la pieza anterior. El mismo aviso manda en la
        previa, en el estado de la pieza guardada en la mesa y en su
        inspección.

        Args:
            clave_campo: clave del campo que eligió la columna.
            nombre: columna elegida.
            entradas_tabla: entradas separadas, en orden de cable.
            pieza: pieza dueña del campo, para saber si lo guardado
                pide una segunda tabla que no está conectada.

        Returns:
            El aviso, o cadena vacía si la columna está donde toca.
        """
        nombres = [
            {columna["nombre"] for columna in entrada["columnas"]}
            for entrada in entradas_tabla
        ]
        if len(entradas_tabla) < 2:
            # Campo de la segunda tabla sin segunda conectada: lo
            # dice la falta de conexión, no un falso «ya no está».
            if self._entrada_de_campo_banco(
                clave_campo, len(entradas_tabla)
            ) == 1:
                return ""
            if not nombres or not nombres[0]:
                return ""
            nombre_primera = str(entradas_tabla[0].get("nombre") or "")
            en_primera = (
                f" («{nombre_primera}»)" if nombre_primera else ""
            )
            emparejan = []
            if pieza is not None and pieza.tipo == "comparar_cantidades":
                guardadas = pieza.parametros.get("columnas_clave")
                if isinstance(guardadas, list):
                    emparejan = [
                        str(item).strip()
                        for item in guardadas
                        if str(item).strip()
                    ]
            if emparejan and clave_campo == "columnas_clave":
                lista = ", ".join(f"«{item}»" for item in emparejan)
                return (
                    "Falta conectar la segunda tabla: las columnas "
                    f"que emparejan ({lista}) necesitan las dos "
                    "tablas y solo entra la primera"
                    f"{en_primera}. Conecta la segunda tabla con su "
                    "cable en la mesa; no se ha aplicado nada."
                )
            if nombre in nombres[0]:
                return ""
            if emparejan and clave_campo == "columna_real":
                return (
                    "Falta conectar la segunda tabla: la columna "
                    f"«{nombre}» no está en la primera tabla que "
                    f"entra{en_primera} y las columnas que "
                    "emparejan necesitan las dos tablas. Conecta la "
                    "segunda tabla con su cable en la mesa; no se ha "
                    "aplicado nada."
                )
            if (
                pieza is not None
                and pieza.tipo == "comparar_cantidades"
                and clave_campo == "columna_real"
            ):
                # Sin columnas que emparejan no se sabe si la real
                # vivía en una segunda tabla desconectada o ya no
                # está en la única: se dicen las dos salidas.
                return (
                    f"La columna «{nombre}» ya no está en la tabla "
                    f"que entra{en_primera}. Si estaba en la segunda "
                    "tabla, falta conectar la segunda tabla con su "
                    "cable en la mesa; si no, elige otra columna en "
                    "este campo. No se ha aplicado nada."
                )
            return (
                f"La columna «{nombre}» ya no está en "
                "la tabla que entra. Eso rompe la lógica de "
                "esta pieza. No se ha aplicado nada."
            )
        ordinales = ("primera", "segunda")
        entrada = self._entrada_de_campo_banco(
            clave_campo, len(entradas_tabla)
        )
        if entrada == "ambas":
            if not nombres[0] or not nombres[1]:
                return ""
            for indice in (0, 1):
                if nombre in nombres[indice] and nombre not in nombres[1 - indice]:
                    return (
                        f"La columna «{nombre}» está en la "
                        f"{ordinales[indice]} tabla que entra "
                        f"(«{entradas_tabla[indice]['nombre']}»), pero no "
                        f"en la {ordinales[1 - indice]} "
                        f"(«{entradas_tabla[1 - indice]['nombre']}»), y las "
                        "columnas que emparejan tienen que estar en las "
                        "dos. Elige una columna que esté en las dos "
                        "tablas; no se ha aplicado nada."
                    )
            if nombre not in nombres[0] and nombre not in nombres[1]:
                return (
                    f"La columna «{nombre}» ya no está en ninguna de "
                    f"las dos tablas que entran "
                    f"(«{entradas_tabla[0]['nombre']}» y "
                    f"«{entradas_tabla[1]['nombre']}»). Eso rompe la "
                    "lógica de esta pieza. No se ha aplicado nada."
                )
            return ""
        indice = int(entrada)
        if indice >= len(entradas_tabla) or not nombres[indice]:
            return ""
        if nombre in nombres[indice]:
            return ""
        otra = 1 - indice
        if nombre in nombres[otra]:
            return (
                f"La columna «{nombre}» está en la {ordinales[otra]} "
                f"tabla que entra («{entradas_tabla[otra]['nombre']}»), "
                f"no en la {ordinales[indice]} "
                f"(«{entradas_tabla[indice]['nombre']}»), y este campo "
                f"elige de la {ordinales[indice]}. Elige una columna "
                f"de la {ordinales[indice]} tabla en este campo; no "
                "se ha aplicado nada."
            )
        return (
            f"La columna «{nombre}» ya no está en la "
            f"{ordinales[indice]} tabla que entra "
            f"(«{entradas_tabla[indice]['nombre']}»). Eso rompe la "
            "lógica de esta pieza. No se ha aplicado nada."
        )

    def codigo_r_banco(self, proyecto_id: str, pieza_id: str) -> dict:
        """Código R de una pieza: vigente, generado y si está tocado.

        R es el lenguaje del banco: donde aplica, la persona experta
        ve y toca el código; deshacer y «volver al código generado»
        siempre están disponibles en la interfaz.

        Args:
            proyecto_id: id del proyecto.
            pieza_id: pieza cuyo código se enseña.

        Returns:
            Dict {pieza_id, nombre, codigo, codigo_generado, tocado,
            editable, semilla, limites, plantilla_version}.

        Raises:
            ValueError: si el proyecto o la pieza no existen.
        """
        self._proyecto_o_error(proyecto_id)
        piezas, _cables = self.repo.cargar_banco(proyecto_id)
        pieza = next((item for item in piezas if item.id == pieza_id), None)
        if pieza is None:
            raise ValueError("Esa pieza no existe en el banco de este proyecto.")
        nombre_salida = ""
        if pieza.tipo == "elegir_tabla":
            salida_id = str(pieza.parametros.get("salida_id") or "")
            salida = self.repo.obtener_salida(salida_id)
            if salida is not None and salida.proyecto_id == proyecto_id:
                nombre_salida = self._nombre_visible_salida(proyecto_id, salida)
        editable = pieza.tipo in banco_mod.TIPOS_CODIGO_R_EDITABLE
        # Tipos de la tabla que llega, para que el código generado
        # agrupe y compare según el tipo como la pieza. Si el banco
        # no se puede evaluar, el código se enseña igual en «auto».
        try:
            tipos = self._tipos_entrada_banco(self._evaluar_banco(proyecto_id), pieza_id)
        except Exception:
            tipos = {}
        return {
            "pieza_id": pieza.id,
            "nombre": pieza.nombre,
            "codigo": banco_mod.codigo_r_pieza(pieza, nombre_salida, tipos=tipos),
            "codigo_generado": banco_mod.codigo_r_generado(pieza, nombre_salida, tipos=tipos),
            "tocado": banco_mod.es_codigo_tocado(pieza, nombre_salida, tipos=tipos),
            "propio": pieza.tipo == "mi_codigo_r",
            "editable": editable,
            "semilla": banco_mod.semilla_de(pieza),
            "limites": (
                ("Paso avanzado · Mi código R. " if pieza.tipo == "mi_codigo_r" else "")
                + "Entra una tabla en «datos» y sale «resultado» (tabla, "
                "vector numérico con nombres o list(tabla = ..., "
                "cifra = ...)), sin archivos, red ni sistema. Solo se "
                "ejecuta cuando pulsas ejecutar. Frontera honesta: R no "
                "es una caja de arena absoluta; es tu R en tu equipo, "
                "con validación previa, entorno propio, límites de "
                "tiempo y memoria y, en Linux si bubblewrap puede, sin "
                "red y solo lectura. En Windows no hay bubblewrap: el "
                "aislamiento de red/archivos lo da la validación, no el "
                "sistema operativo. Revisa código que venga de otra "
                "persona antes de ejecutarlo."
                if editable
                else "Esta pieza enseña su código R, pero no se edita "
                "aquí: su salida no es una tabla o cifra del banco."
            ),
            "plantilla_version": banco_mod.VERSION_PLANTILLAS_R,
        }

    @_con_cerrojo
    def guardar_componente_banco(
        self, proyecto_id: str, nombre: str, hasta_pieza_id: str | None = None
    ) -> dict:
        """Guarda el trozo como componente propio con nombre.

        Sin pieza destino se guarda el banco entero; con ella, la pieza
        y todo lo que la alimenta. Queda en la paleta del proyecto para
        reutilizarlo («mi análisis mensual»).

        Args:
            proyecto_id: id del proyecto.
            nombre: nombre visible del componente.
            hasta_pieza_id: pieza final del trozo, o ``None``.

        Returns:
            El banco evaluado, con el componente ya en la paleta.

        Raises:
            ValueError: si el nombre está vacío, el banco está vacío o
                la pieza no existe.
        """
        self._proyecto_o_error(proyecto_id)
        nombre_limpio = " ".join(str(nombre or "").split())
        if not nombre_limpio:
            raise ValueError(
                "Ponle un nombre a tu conjunto de pasos, por ejemplo «mi análisis mensual»."
            )
        piezas, cables = self.repo.cargar_banco(proyecto_id)
        if not piezas:
            raise ValueError(
                "El banco está vacío: construye primero unas piezas y luego "
                "guarda el trozo como tu conjunto de pasos."
            )
        if hasta_pieza_id:
            if hasta_pieza_id not in {pieza.id for pieza in piezas}:
                raise ValueError("Esa pieza no existe en el banco de este proyecto.")
            alcance = banco_mod.ancestros(hasta_pieza_id, cables)
        else:
            alcance = {pieza.id for pieza in piezas}
        definicion = {
            "piezas": [
                {
                    "clave": pieza.id,
                    "tipo": pieza.tipo,
                    "nombre": pieza.nombre,
                    "parametros": _sin_secretos(pieza.parametros),
                    "x": pieza.x,
                    "y": pieza.y,
                }
                for pieza in piezas
                if pieza.id in alcance
            ],
            "cables": [
                {
                    "origen_clave": cable.origen_id,
                    "destino_clave": cable.destino_id,
                    "puerto_origen": cable.puerto_origen,
                    "puerto_destino": cable.puerto_destino,
                    "salida": cable.salida,
                    "modo": cable.modo,
                }
                for cable in cables
                if cable.origen_id in alcance and cable.destino_id in alcance
            ],
        }
        self.repo.guardar_componente_banco(
            ComponenteBanco(
                id=_nuevo_id(),
                proyecto_id=proyecto_id,
                nombre=nombre_limpio[:200],
                definicion=definicion,
                creado_en=self._ahora(),
            )
        )
        self._registrar_actividad(
            proyecto_id,
            f"Componente del banco guardado: «{nombre_limpio[:200]}».",
            self._ahora(),
        )
        return self.obtener_banco(proyecto_id)

    @_con_cerrojo
    def insertar_componente_banco(self, proyecto_id: str, componente_id: str) -> dict:
        """Inserta una copia de un componente guardado en el lienzo.

        Las piezas entran con ids nuevos, desplazadas para no tapar lo
        que ya hay; una salida referenciada se conserva si sigue en el
        proyecto y, si no, la pieza queda sin configurar en llano.

        Args:
            proyecto_id: id del proyecto.
            componente_id: componente de la paleta a insertar.

        Returns:
            El banco evaluado con el trozo ya insertado.

        Raises:
            ValueError: si el proyecto o el componente no existen.
        """
        self._proyecto_o_error(proyecto_id)
        componente = next(
            (
                item
                for item in self.repo.listar_componentes_banco(proyecto_id)
                if item.id == componente_id
            ),
            None,
        )
        if componente is None:
            raise ValueError("Ese conjunto de pasos no existe en la paleta de este proyecto.")
        piezas, cables = self.repo.cargar_banco(proyecto_id)
        desplazamiento_x = max((pieza.x for pieza in piezas), default=0.0) + 260.0
        salidas_ids = {salida.id for salida in self.repo.listar_salidas(proyecto_id)}
        datos_piezas = [
            dato for dato in componente.definicion.get("piezas") or [] if isinstance(dato, dict)
        ]
        mapa = {str(dato.get("clave") or ""): _nuevo_id() for dato in datos_piezas}
        nuevas: list[PiezaBanco] = []
        for dato in datos_piezas:
            nuevo_id = mapa[str(dato.get("clave") or "")]
            parametros = dict(dato.get("parametros") or {})
            codigo_imp = parametros.get("codigo_r_editado")
            if isinstance(codigo_imp, str) and codigo_imp.strip():
                parametros = _marcar_cuarentena(parametros, codigo_imp)
            salida_valida = parametros.get("salida_id") in salidas_ids
            if dato.get("tipo") == "elegir_tabla" and not salida_valida:
                parametros["salida_id"] = ""
            huecos = parametros.get("huecos")
            if isinstance(huecos, list):
                parametros["huecos"] = [
                    {
                        **hueco,
                        "origen_id": mapa.get(str(hueco.get("origen_id") or ""), ""),
                    }
                    if isinstance(hueco, dict)
                    else hueco
                    for hueco in huecos
                ]
            nuevas.append(
                PiezaBanco(
                    id=nuevo_id,
                    proyecto_id=proyecto_id,
                    tipo=str(dato.get("tipo") or ""),
                    nombre=str(dato.get("nombre") or ""),
                    parametros=_sin_secretos(parametros),
                    x=_coordenada(dato.get("x")) + desplazamiento_x,
                    y=_coordenada(dato.get("y")),
                )
            )
        nuevos_cables = [
            CableBanco(
                id=_nuevo_id(),
                proyecto_id=proyecto_id,
                origen_id=mapa[str(dato.get("origen_clave") or "")],
                destino_id=mapa[str(dato.get("destino_clave") or "")],
                puerto_origen=str(dato.get("puerto_origen") or "tabla"),
                puerto_destino=str(dato.get("puerto_destino") or "tabla"),
                salida=str(dato.get("salida") or "correcta"),
                modo=str(dato.get("modo") or "copiar"),
            )
            for dato in componente.definicion.get("cables") or []
            if isinstance(dato, dict)
            and str(dato.get("origen_clave") or "") in mapa
            and str(dato.get("destino_clave") or "") in mapa
        ]
        todas_piezas = piezas + nuevas
        todos_cables = cables + nuevos_cables
        banco_mod.validar_grafo(todas_piezas, todos_cables)
        self.repo.guardar_banco(proyecto_id, todas_piezas, todos_cables)
        return self.obtener_banco(proyecto_id)

    @_con_cerrojo
    def borrar_componente_banco(self, proyecto_id: str, componente_id: str) -> dict:
        """Quita un componente de la paleta del proyecto.

        Args:
            proyecto_id: id del proyecto.
            componente_id: componente a borrar.

        Returns:
            El banco evaluado sin ese componente.

        Raises:
            ValueError: si el proyecto o el componente no existen.
        """
        self._proyecto_o_error(proyecto_id)
        if componente_id not in {
            item.id for item in self.repo.listar_componentes_banco(proyecto_id)
        }:
            raise ValueError("Ese conjunto de pasos no existe en la paleta de este proyecto.")
        self.repo.borrar_componente_banco(componente_id)
        return self.obtener_banco(proyecto_id)

    @staticmethod
    def _conectados_salida(evaluacion: dict) -> dict[str, Any]:
        """Piezas conectadas por cable a una «Salida a Dashboard».

        Returns:
            Dict origen_id -> pieza Salida a la que está conectada.
            Solo lo conectado a la pieza puede mandarse al Dashboard
            : es la única salida del banco.
        """
        salidas = {
            pieza.id: pieza
            for pieza in evaluacion["piezas"]
            if pieza.tipo == "salida_dashboard"
        }
        return {
            cable.origen_id: salidas[cable.destino_id]
            for cable in evaluacion["cables"]
            if cable.destino_id in salidas
        }

    @staticmethod
    def _puertos_salida(evaluacion: dict) -> dict[str, list[str]]:
        """Puertos por los que cada pieza entra en la Salida.

        Solo el cable de cifra hace tarjeta KPI; si además entra
        por tabla, gráfico o texto, manda eso como siempre y no
        se duplica tarjeta.
        """
        salidas = {
            pieza.id for pieza in evaluacion["piezas"]
            if pieza.tipo == "salida_dashboard"
        }
        puertos: dict[str, list[str]] = {}
        for cable in evaluacion["cables"]:
            if cable.destino_id in salidas:
                lista = puertos.setdefault(cable.origen_id, [])
                if cable.puerto_destino not in lista:
                    lista.append(cable.puerto_destino)
        return puertos

    @_con_cerrojo
    def enviar_pieza_dashboard(
        self, proyecto_id: str, pieza_id: str, nombre: str | None = None,
        *, exigir_salida_o_vinculada: bool = False,
    ) -> dict:
        """Actualiza la tarjeta de una pieza en el Dashboard.

        El gesto de cada día es conectar a la pieza Salida y ejecutar
        el banco, que sincroniza todas las tarjetas. Esta vía queda
        para «Actualizar desde el banco» en la propia tarjeta. Una
        tarjeta por pieza: actualizar no crea otra. Sin redirección
        automática.

        Args:
            proyecto_id: id del proyecto.
            pieza_id: pieza cuyo resultado se envía.
            nombre: título de la tarjeta; vacío conserva el de la
                tarjeta si ya existe o usa el nombre de la pieza.
            exigir_salida_o_vinculada: ``True`` en la vía directa del
                servidor: solo crea tarjeta lo conectado por cable a
                la pieza «Salida a Dashboard» (la única salida); sin
                conectar solo actualiza una tarjeta ya vinculada.

        Returns:
            Dict {mensaje, creada, informe_id, pieza_id, tarjeta} con
            el detalle ya calculado de la tarjeta vinculada.

        Raises:
            ValueError: si el proyecto o la pieza no existen, o el
                resultado no es apto para el dashboard, con el motivo
                en llano (sin configurar, desactualizada, error, vacío).
        """
        self._proyecto_o_error(proyecto_id)
        evaluacion = self._evaluar_banco(proyecto_id)
        pieza = next((item for item in evaluacion["piezas"] if item.id == pieza_id), None)
        if pieza is None:
            raise ValueError("Esa pieza no existe en el banco de este proyecto.")
        if pieza.tipo == "salida_dashboard":
            # La pieza Salida sincroniza el Dashboard con lo
            # conectado, igual que ejecutar el banco entero.
            sincronia = self._sincronizar_salida_dashboard(
                proyecto_id, evaluacion
            )
            return {
                "mensaje": sincronia["mensaje"],
                "creada": any(r["creada"] for r in sincronia["resultados"]),
                "informe_id": (
                    sincronia["resultados"][0]["informe_id"]
                    if sincronia["resultados"] else None
                ),
                "pieza_id": pieza.id,
                "tarjeta": None,
                "enviados": sincronia["resultados"],
                "avisos": sincronia["avisos"],
            }
        estado = evaluacion["estados"][pieza.id]
        aptitud = banco_mod.aptitud_dashboard(
            pieza, estado["codigo"], estado["resultado"], estado["motivo"]
        )
        if not aptitud["apto"]:
            raise ValueError(aptitud["motivo"])
        if (
            exigir_salida_o_vinculada
            and pieza.id not in self._conectados_salida(evaluacion)
            and pieza.id not in self._tarjetas_pieza(proyecto_id)
        ):
            raise ValueError(
                f"«{pieza.nombre}» no está conectado a la pieza "
                "«Salida a Dashboard», que es la única salida, así que "
                "no se ha creado ninguna tarjeta. Conéctalo con un "
                "cable a esa pieza y pulsa «▶ Ejecutar banco», "
                "o actualiza desde el Dashboard una tarjeta ya "
                "vinculada."
            )
        nombre_limpio = " ".join(str(nombre or "").split())[:200]
        existente = self._tarjetas_pieza(proyecto_id).get(pieza.id)
        parametros = {
            "pieza_nombre": pieza.nombre,
            "pieza_tipo": pieza.tipo,
            "puertos_salida": self._puertos_salida(
                evaluacion).get(pieza.id, []),
            "titulo_propio": bool(
                (nombre_limpio and nombre_limpio != pieza.nombre)
                or (existente is not None
                    and (existente.parametros or {}).get("titulo_propio"))
            ),
        }
        if existente is not None:
            tarjeta = Informe(
                id=existente.id,
                proyecto_id=proyecto_id,
                salida_id=None,
                nombre=nombre_limpio or existente.nombre,
                agrupar=(),
                medida="pieza",
                campo_medida=None,
                creado_en=existente.creado_en,
                tipo="pieza",
                parametros=parametros,
                pieza_id=pieza.id,
            )
            creada = False
            mensaje = (
                f"Tarjeta actualizada en el dashboard: «{tarjeta.nombre}» "
                f"sigue vinculada a la pieza «{pieza.nombre}»."
            )
        else:
            tarjeta = Informe(
                id=_nuevo_id(),
                proyecto_id=proyecto_id,
                salida_id=None,
                nombre=nombre_limpio or pieza.nombre,
                agrupar=(),
                medida="pieza",
                campo_medida=None,
                creado_en=self._ahora(),
                tipo="pieza",
                parametros=parametros,
                pieza_id=pieza.id,
            )
            creada = True
            mensaje = (
                f"«{tarjeta.nombre}» ya está en el Dashboard, "
                f"vinculado a la pieza «{pieza.nombre}»."
            )
        self.repo.guardar_informe(tarjeta)
        self._registrar_actividad(proyecto_id, mensaje, self._ahora())
        return {
            "mensaje": mensaje,
            "creada": creada,
            "informe_id": tarjeta.id,
            "pieza_id": pieza.id,
            "tarjeta": self._detalle_tarjeta_pieza(proyecto_id, tarjeta, evaluacion),
        }
