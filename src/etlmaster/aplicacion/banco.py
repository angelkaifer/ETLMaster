"""Banco R: piezas, grafo y ejecución del cálculo.

Todo el cálculo vive en el banco R; aquí se guarda su grafo,
se evalúa cada pieza y se enseña su estado en llano.
"""

from typing import Any

from etlmaster.banco_r import banco as banco_mod
from etlmaster.banco_r.piezas_generadores_r import codigo_r_estadistico
from etlmaster.buscador.cuarentena import estado_cuarentena, huella_codigo
from etlmaster.buscador.preguntas_guiadas import PREGUNTAS_GUIADAS
from etlmaster.dominio.dominio import Salida
from etlmaster.dominio.informes import Informe
from etlmaster.dominio.piezas_banco import CableBanco, PiezaBanco, ResultadoPiezaBanco
from etlmaster.dominio.tipos import etiqueta_grupo

from .comun import _columnas_a_dicts, _con_cerrojo, _coordenada, _nuevo_id
from .secretos import _sin_secretos


class _Banco:
    _ETIQUETAS_ESTADO_BANCO = {
        "sin_configurar": "Sin configurar",
        "al_dia": "Al día",
        "desactualizada": "Desactualizada",
        "error": "Error",
    }

    # R ausente no es un error que impida seguir: la pieza
    # comparar queda «en espera» en ámbar, con una frase y dos salidas;
    # el código interno sigue siendo error para aptitud y bloqueos, y
    # el resultado descriptivo sigue enviable sin contraste ni p.
    _FRASE_ESPERA_R = (
        "En espera: falta R (R no encontrado en este equipo); el "
        "banco queda en gris y no deja hacer nada dentro, sin "
        "inventar ningún valor, y el resto funciona perfecto sin R; "
        "el botón «Instalar R» lleva a Ayuda, con el enlace oficial "
        "de CRAN y «Comprobar R»."
    )

    @classmethod
    def _estado_banco_dict(cls, pieza: PiezaBanco, estado: dict) -> dict:
        """Estado presentado de una pieza, con la espera de R en ámbar.

        Args:
            pieza: pieza del banco.
            estado: estado evaluado (código, motivo y resultado).

        Returns:
            Dict {codigo, etiqueta, motivo, espera_r}: si comparar
            grupos solo falla por falta de R, etiqueta «En espera:
            falta R», motivo de una frase y ``espera_r`` verdadero.
        """
        resultado = estado.get("resultado") or {}
        espera_r = bool(estado["codigo"] == "error" and resultado.get("espera_r"))
        estado_resultado = str(resultado.get("estado") or "")
        etiqueta = cls._ETIQUETAS_ESTADO_BANCO[estado["codigo"]]
        if espera_r:
            etiqueta = "En espera: falta R"
        elif estado_resultado == "no_disponible_hasta_fijar":
            etiqueta = "No disponible hasta fijar el paquete"
        elif estado_resultado == "comodin_declarado":
            etiqueta = "Comodín declarado: Mi código R"
        elif "cuarentena" in str(estado["motivo"]).lower():
            etiqueta = "Código importado en cuarentena"
        return {
            "codigo": estado["codigo"],
            "etiqueta": etiqueta,
            "motivo": cls._FRASE_ESPERA_R if espera_r else estado["motivo"],
            "espera_r": espera_r,
            "estado_resultado": estado_resultado,
        }

    def _contexto_elegir_banco(
        self, proyecto_id: str, pieza: PiezaBanco, salidas: list[Salida]
    ) -> tuple[dict, str]:
        """Contexto y huella de origen de una pieza «Elegir tabla».

        La huella de origen es la del resultado guardado de la salida:
        si la salida se vuelve a ejecutar con datos nuevos, la huella
        cambia y lo que cuelga de la pieza queda desactualizado (la
        pieza cara) o se recalcula en vivo (las baratas).
        """
        salida_id = str(pieza.parametros.get("salida_id") or "")
        salida = next((item for item in salidas if item.id == salida_id), None)
        if salida is None:
            return {"salida_inexistente": True}, f"sin-salida:{salida_id}"
        nombre_visible = self._nombre_visible_salida(proyecto_id, salida)
        guardado, vigencia = self._guardado_y_vigencia(proyecto_id, salida.nodo_id)
        tabla = None
        huella_origen = f"sin-ejecutar:{salida.id}"
        if guardado is not None:
            guardado_entero = (
                self.repo.resultado_por_huella(proyecto_id, salida.nodo_id, guardado.huella)
                or guardado
            )
            tabla = self._resultado_nodo_desde_guardado(guardado_entero).tabla
            huella_origen = guardado.huella
        contexto = {
            "tabla_salida": tabla,
            "nombre_salida": nombre_visible,
            "salida_desactualizada": vigencia["codigo"] in ("cambios_sin_ejecutar", "error"),
            # Fecha de la ejecución que produjo la tabla: la tarjeta
            # del dashboard la enseña y se actualiza al reejecutar.
            "fecha_salida": guardado.creado_en if guardado is not None else None,
        }
        return contexto, huella_origen

    def _evaluar_banco(self, proyecto_id: str, ejecutar_ids: set[str] | None = None) -> dict:
        """Evalúa el banco entero: estados, huellas y resultados vigentes.

        Las piezas baratas se calculan en vivo en orden topológico; la
        cara (comparar grupos) solo se calcula si está en
        ``ejecutar_ids`` y, si no, manda su resultado guardado cuando la
        huella coincide o queda desactualizada. Un error queda aislado
        a su pieza: las demás ramas siguen al día.
        """
        piezas, cables = self.repo.cargar_banco(proyecto_id)
        orden = banco_mod.validar_grafo(piezas, cables)
        por_id = {pieza.id: pieza for pieza in piezas}
        salidas = self.repo.listar_salidas(proyecto_id)
        guardados = {
            resultado.pieza_id: resultado
            for resultado in self.repo.listar_resultados_banco(proyecto_id)
        }
        estados: dict[str, dict] = {}
        a_guardar: list[ResultadoPiezaBanco] = []
        for pieza_id in orden:
            pieza = por_id[pieza_id]
            entradas_cables = [cable for cable in cables if cable.destino_id == pieza_id]
            huellas_entrada = []
            for cable in entradas_cables:
                hermanas = [
                    hermana
                    for hermana in cables
                    if hermana.origen_id == cable.origen_id
                    and hermana.salida == cable.salida
                    and hermana.modo == "repartir"
                    and hermana.puerto_destino == "tabla"
                ]
                turno = (
                    f"{hermanas.index(cable)}/{len(hermanas)}"
                    if cable.modo == "repartir" and cable in hermanas
                    else "-"
                )
                huellas_entrada.append(
                    f"{estados[cable.origen_id]['huella']}|{cable.salida}"
                    f"|{cable.modo}|{turno}"
                )
            contexto: dict[str, Any] = {"motor_r": self.motor_r}
            huella_origen = ""
            if pieza.tipo == "elegir_tabla":
                contexto, huella_origen = self._contexto_elegir_banco(proyecto_id, pieza, salidas)
            huella = banco_mod.huella_pieza(pieza, huellas_entrada, huella_origen)
            guardado = guardados.get(pieza_id)
            faltante = banco_mod.configuracion_faltante(pieza, cables)
            if pieza.tipo == "elegir_tabla" and contexto.get("salida_inexistente"):
                faltante = (
                    "La salida que elegiste ya no está en el proyecto. Elige otra de tus salidas."
                )
            # Fecha de los datos que enseña la pieza: la ejecución de
            # la salida de origen, heredada por las piezas vivas; la
            # cara manda la de su propia ejecución guardada.
            fechas_entrada = [
                estados[cable.origen_id].get("fecha_datos")
                for cable in entradas_cables
                if estados[cable.origen_id].get("fecha_datos") is not None
            ]
            estado: dict[str, Any] = {
                "pieza": pieza,
                "huella": huella,
                "guardado": guardado,
                "resultado": None,
                "codigo": "sin_configurar",
                "motivo": faltante or "",
                "fecha_datos": contexto.get("fecha_salida")
                or (max(fechas_entrada) if fechas_entrada else None),
            }
            if faltante:
                estados[pieza_id] = estado
                continue
            # Una pieza en espera de R ya calculó su tabla descriptiva
            # (conteos, residuos, serie): la pieza siguiente que recibe
            # tabla puede construir sobre ella sin R, con aviso. Lo que
            # no se puede es inventar su contraste.
            avisos_origen_espera: list[str] = []
            bloqueante = None
            for cable in entradas_cables:
                estado_origen = estados[cable.origen_id]
                if estado_origen["codigo"] == "al_dia":
                    continue
                resultado_origen = estado_origen["resultado"] or {}
                if (
                    cable.puerto_destino == "tabla"
                    and resultado_origen.get("espera_r")
                    and banco_mod.tabla_de_cable(resultado_origen, cable, cables)
                    is not None
                ):
                    avisos_origen_espera.append(
                        f"Viene de «{por_id[cable.origen_id].nombre}», en "
                        "espera de R: se usa su tabla ya calculada, sin "
                        "contraste inventado."
                    )
                    continue
                bloqueante = cable
                break
            if bloqueante is not None:
                origen = por_id[bloqueante.origen_id]
                codigo_origen = estados[bloqueante.origen_id]["codigo"]
                estado["codigo"] = (
                    "sin_configurar" if codigo_origen == "sin_configurar" else "desactualizada"
                )
                origen_dict = self._estado_banco_dict(origen, estados[bloqueante.origen_id])
                estado["motivo"] = (
                    f"Espera a «{origen.nombre}», en espera de R: sin "
                    "contraste hasta que R esté o sigas sin esa pieza."
                    if origen_dict["espera_r"]
                    else f"Espera a «{origen.nombre}», que está "
                    f"{self._ETIQUETAS_ESTADO_BANCO[codigo_origen].lower()}: "
                    + (estados[bloqueante.origen_id]["motivo"] or "revisa esa pieza.")
                )
                estados[pieza_id] = estado
                continue
            # Pieza de dos tablas con una columna guardada fuera de
            # la tabla de su campo (en la otra, en ninguna, o con la
            # segunda sin conectar pidiéndola lo guardado): el estado
            # en la mesa y la inspección dicen lo mismo que la previa
            # y el editor, sin el falso «ya no está / no existe» del
            # ejecutor, que solo ve la tabla de ese campo.
            catalogo_pieza = banco_mod.pieza_catalogo(pieza.tipo) or {}
            if any(
                entrada.get("max_tablas", 0) >= 2
                for entrada in catalogo_pieza.get("entradas", [])
            ):
                entradas_tabla = []
                tipos_entrada: dict[str, str] = {}
                for cable in entradas_cables:
                    if cable.puerto_destino != "tabla":
                        continue
                    tabla_cable = banco_mod.tabla_de_cable(
                        estados[cable.origen_id]["resultado"],
                        cable,
                        cables,
                    )
                    entradas_tabla.append(
                        {
                            "nombre": por_id[cable.origen_id].nombre,
                            "columnas": (
                                _columnas_a_dicts(tabla_cable.columnas)
                                if tabla_cable is not None
                                else []
                            ),
                        }
                    )
                    if tabla_cable is not None:
                        for columna in tabla_cable.columnas:
                            tipos_entrada.setdefault(
                                columna.nombre, columna.tipo
                            )
                if entradas_tabla and not banco_mod.es_codigo_tocado(
                    pieza, tipos=tipos_entrada
                ):
                    motivo_columna = ""
                    for clave_campo, nombre_columna in (
                        self._columnas_configuradas_banco(pieza)
                    ):
                        motivo_columna = (
                            self._motivo_columna_fuera_de_su_entrada(
                                clave_campo,
                                nombre_columna,
                                entradas_tabla,
                                pieza,
                            )
                        )
                        if motivo_columna:
                            break
                    if motivo_columna:
                        estado["codigo"] = "error"
                        estado["motivo"] = motivo_columna
                        estados[pieza_id] = estado
                        continue
            entradas = [
                {
                    "cable": cable,
                    "cables": cables,
                    "origen_id": cable.origen_id,
                    "resultado": estados[cable.origen_id]["resultado"],
                }
                for cable in entradas_cables
            ]
            if pieza.tipo == "elegir_tabla" and contexto.get("tabla_salida") is None:
                estado["codigo"] = "desactualizada"
                estado["motivo"] = (
                    f"La salida «{contexto.get('nombre_salida') or pieza.nombre}» "
                    "todavía no tiene resultado guardado: pulsa «▶ Ejecutar "
                    "transformación» en «3 · Trabajo» y vuelve aquí. El banco "
                    "trabaja sobre salidas ya ejecutadas, nunca sobre una muestra."
                )
                estados[pieza_id] = estado
                continue
            vivo = banco_mod.es_vivo(pieza, tipos=banco_mod.tipos_de_entradas(entradas))
            if vivo or (ejecutar_ids is not None and pieza_id in ejecutar_ids):
                try:
                    resultado = banco_mod.ejecutar_pieza(pieza, entradas, contexto)
                except banco_mod.ErrorPiezaBanco as error:
                    estado["codigo"] = "error"
                    estado["motivo"] = str(error)
                    if error.datos is not None:
                        datos = dict(error.datos)
                        datos["error"] = str(error)
                        estado["resultado"] = datos
                    if not vivo:
                        estado["fecha_datos"] = self._ahora()
                        a_guardar.append(
                            ResultadoPiezaBanco(
                                id=_nuevo_id(),
                                proyecto_id=proyecto_id,
                                pieza_id=pieza_id,
                                huella=huella,
                                estado="error",
                                datos=estado["resultado"]
                                or {"error": str(error), "avisos": [], "supuestos": []},
                                creado_en=estado["fecha_datos"],
                            )
                        )
                except ValueError as error:
                    estado["codigo"] = "error"
                    estado["motivo"] = str(error)
                else:
                    if avisos_origen_espera:
                        resultado["avisos"] = [
                            *avisos_origen_espera,
                            *(resultado.get("avisos") or []),
                        ]
                    estado["codigo"] = "al_dia"
                    estado["motivo"] = ""
                    estado["resultado"] = resultado
                    if not vivo:
                        estado["fecha_datos"] = self._ahora()
                        a_guardar.append(
                            ResultadoPiezaBanco(
                                id=_nuevo_id(),
                                proyecto_id=proyecto_id,
                                pieza_id=pieza_id,
                                huella=huella,
                                estado="al_dia",
                                datos=resultado,
                                creado_en=estado["fecha_datos"],
                            )
                        )
            elif guardado is not None and guardado.huella == huella:
                estado["codigo"] = guardado.estado
                # La incorrecta vacía de un guardado de antes puede
                # llevar las columnas del resultado: al reutilizarlo
                # se deja con las de la tabla que entra, sobre copia
                # para no tocar lo guardado.
                estado["resultado"] = banco_mod.asegurar_salida_incorrecta(
                    dict(guardado.datos), entradas
                )
                estado["motivo"] = str(guardado.datos.get("error") or "")
                estado["fecha_datos"] = guardado.creado_en
            else:
                estado["codigo"] = "desactualizada"
                if guardado is not None:
                    # Fecha del resultado anterior guardado: se enseña
                    # etiquetado como antiguo, nunca como actual.
                    estado["fecha_datos"] = guardado.creado_en
                estado["motivo"] = (
                    "Cambió su entrada o su configuración desde la última "
                    "ejecución. Pulsa «Ejecutar hasta aquí» para recalcularla; "
                    "lo guardado anterior no se presenta como actual."
                    if guardado is not None
                    else "Todavía no se ha ejecutado. Pulsa «Ejecutar hasta "
                    "aquí» en esta pieza o «Ejecutar todo» en el banco."
                )
            estados[pieza_id] = estado
        if a_guardar:
            self.repo.guardar_resultados_banco(a_guardar)
            for resultado in a_guardar:
                estados[resultado.pieza_id]["guardado"] = resultado
        return {
            "piezas": piezas,
            "cables": cables,
            "orden": orden,
            "estados": estados,
            "salidas": salidas,
        }

    def _tarjetas_pieza(self, proyecto_id: str) -> dict[str, Informe]:
        """Tarjetas del dashboard vinculadas a piezas, por pieza.

        Una tarjeta por pieza: reenviar actualiza la suya, nunca crea
        otra. Las tarjetas cuya pieza ya no está siguen existiendo
        marcadas sin origen; aquí solo interesan las vinculadas a
        piezas presentes cuando se cruza con el banco.
        """
        return {
            informe.pieza_id: informe
            for informe in self.repo.listar_informes(proyecto_id)
            if informe.tipo == "pieza" and informe.pieza_id
        }

    @staticmethod
    def _dashboard_pieza_dict(
        evaluacion: dict, pieza: PiezaBanco, tarjetas: dict[str, Informe]
    ) -> dict:
        """Aptitud para el dashboard y tarjeta vinculada de una pieza.

        El criterio es ``banco_mod.aptitud_dashboard``: el botón de la
        interfaz, el servidor al enviar y los tests usan el mismo.
        """
        estado = evaluacion["estados"][pieza.id]
        aptitud = banco_mod.aptitud_dashboard(
            pieza, estado["codigo"], estado["resultado"], estado["motivo"]
        )
        tarjeta = tarjetas.get(pieza.id)
        return {
            **aptitud,
            "en_dashboard": (
                {"informe_id": tarjeta.id, "nombre": tarjeta.nombre}
                if tarjeta is not None
                else None
            ),
        }

    def _tipos_entrada_banco(self, evaluacion: dict, pieza_id: str) -> dict:
        """Tipos de columna de la tabla que llega a una pieza, si llega.

        El código R generado los lleva escritos para agrupar y
        comparar según el tipo, como la pieza; sin tabla conectada
        va «auto» y R solo funde lo que la forma declara.
        """
        for cable in evaluacion["cables"]:
            if cable.destino_id != pieza_id or cable.puerto_destino != "tabla":
                continue
            origen = evaluacion["estados"].get(cable.origen_id) or {}
            tabla = banco_mod.tabla_de_cable(
                origen.get("resultado"), cable, evaluacion["cables"]
            )
            if tabla is not None:
                return {columna.nombre: columna.tipo for columna in tabla.columnas}
        return {}

    @staticmethod
    def _entrada_de_campo_banco(clave: str, num_entradas: int) -> int | str:
        """De qué entrada elige un campo de columna de una pieza.

        La primera tabla que se conecta es la principal y la segunda
        es la otra, en el mismo orden en que la ejecución las recibe.
        Los campos de la otra tabla llevan «secundaria» en su clave
        (y «columnas a traer» en Buscar parecidos); en Comparar
        esperado y real la cantidad real viene de la segunda si hay
        dos tablas y de la primera si hay una, y las columnas que
        emparejan tienen que estar en las dos («ambas»). El resto
        elige de la primera.

        Args:
            clave: clave del campo de columna.
            num_entradas: tablas conectadas a la pieza.

        Returns:
            0 para la primera entrada, 1 para la segunda o «ambas»
            para el campo que empareja las dos tablas.
        """
        if clave == "columnas_clave" and num_entradas >= 2:
            return "ambas"
        if "secundaria" in clave or clave == "columnas_a_traer":
            return 1
        if clave == "columna_real" and num_entradas >= 2:
            return 1
        return 0

    def _pieza_banco_a_dict(
        self,
        evaluacion: dict,
        pieza: PiezaBanco,
        tarjetas: dict[str, Informe] | None = None,
    ) -> dict:
        """Pieza del banco tal cual la pinta la interfaz, con su estado."""
        estado = evaluacion["estados"][pieza.id]
        resultado = estado["resultado"] or {}
        cables = evaluacion["cables"]
        columnas_entrada: list[dict] = []
        # Cada entrada con sus columnas separadas y su tabla
        # nombrada, en orden de cable: la primera es la principal y
        # la segunda la otra, como las recibe la ejecución. Una
        # entrada conectada sin resultado todavía va con su nombre y
        # sin columnas, para no correr la segunda a principal.
        entradas_tabla: list[dict] = []
        valores_grupo: list[str] = []
        campos_cifra: list[dict] = []
        nombres_piezas = {item.id: item.nombre for item in evaluacion["piezas"]}
        for cable in cables:
            if cable.destino_id != pieza.id:
                continue
            origen_estado = evaluacion["estados"][cable.origen_id]
            origen_resultado = origen_estado["resultado"] or {}
            tabla = banco_mod.tabla_de_cable(origen_resultado, cable, cables)
            if cable.puerto_destino == "tabla":
                entradas_tabla.append(
                    {
                        "nombre": nombres_piezas.get(cable.origen_id, ""),
                        "columnas": (
                            _columnas_a_dicts(tabla.columnas)
                            if tabla is not None
                            else []
                        ),
                    }
                )
            if cable.puerto_destino == "tabla" and tabla is not None:
                # Unión de columnas de las tablas que entran, para lo
                # que ya la usa (tipos del código generado y
                # criterio): el editor elige de cada entrada por
                # separado, en «entradas_tabla».
                vistas = {c["nombre"] for c in columnas_entrada}
                for columna in _columnas_a_dicts(tabla.columnas):
                    if columna["nombre"] not in vistas:
                        vistas.add(columna["nombre"])
                        columnas_entrada.append(columna)
                columna_grupo = str(pieza.parametros.get("columna_grupo") or "")
                if pieza.tipo in ("comparar_grupos", "descriptivos") and columna_grupo:
                    vistos: list[str] = []
                    for fila in tabla.filas:
                        etiqueta = etiqueta_grupo(fila.get(columna_grupo))
                        if etiqueta not in vistos and etiqueta != "sin valor":
                            vistos.append(etiqueta)
                        if len(vistos) >= 100:
                            break
                    valores_grupo = vistos
            if cable.puerto_destino == "cifra" and isinstance(origen_resultado.get("cifra"), dict):
                origen = next(item for item in evaluacion["piezas"] if item.id == cable.origen_id)
                campos_cifra.append(
                    {
                        "origen_id": cable.origen_id,
                        "nombre": origen.nombre,
                        "campos": [
                            campo
                            for campo, valor in origen_resultado["cifra"].items()
                            if valor is not None
                        ],
                    }
                )
        catalogo = banco_mod.pieza_catalogo(pieza.tipo) or {}
        return {
            "id": pieza.id,
            "tipo": pieza.tipo,
            "titulo": catalogo.get("titulo", pieza.tipo),
            "nombre": pieza.nombre,
            "parametros": pieza.parametros,
            "x": pieza.x,
            "y": pieza.y,
            "vivo": banco_mod.es_vivo(
                pieza,
                tipos={c["nombre"]: c["tipo"] for c in columnas_entrada},
            ),
            "codigo_tocado": banco_mod.es_codigo_tocado(
                pieza,
                tipos={c["nombre"]: c["tipo"] for c in columnas_entrada},
            ),
            "codigo_propio": pieza.tipo == "mi_codigo_r",
            "cuarentena": estado_cuarentena(
                banco_mod.codigo_r_editado_de(pieza),
                pieza.parametros.get("huellas_codigo_aprobadas") or [],
            )
            if pieza.parametros.get("codigo_importado_sin_aprobar")
            else None,
            "campos": catalogo.get("campos", []),
            # Puertos de la pieza aunque no esté en el catálogo
            # visible (Filtrar guardada, trasladadas): en la mesa
            # conecta como las demás.
            "entradas": catalogo.get("entradas", []),
            "salidas_puertos": catalogo.get("salidas", []),
            "paquete": catalogo.get("paquete", ""),
            "estado_cobertura": catalogo.get("estado_cobertura", ""),
            "avisos_interpretacion": catalogo.get("avisos_interpretacion", []),
            "avanzado": bool(catalogo.get("avanzado")),
            "codigo_r_editable": bool(catalogo.get("codigo_r_editable")),
            "familia": catalogo.get("familia", ""),
            "semilla": banco_mod.semilla_de(pieza),
            "estado": self._estado_banco_dict(pieza, estado),
            "resumen": resultado.get("resumen") or self._estado_banco_dict(pieza, estado)["motivo"],
            "filas_entrada": resultado.get("filas_entrada"),
            "filas_salida": resultado.get("filas_salida"),
            "filas_usadas": resultado.get("filas_usadas"),
            "ausentes": resultado.get("ausentes"),
            "avisos": resultado.get("avisos") or [],
            "columnas_entrada": columnas_entrada,
            "entradas_tabla": entradas_tabla,
            "valores_grupo": valores_grupo,
            "campos_cifra": campos_cifra,
            "dashboard": self._dashboard_pieza_dict(evaluacion, pieza, tarjetas or {}),
        }

    def obtener_banco(self, proyecto_id: str) -> dict:
        """Banco de construcción del proyecto, con estados al momento.

        Entrada: las salidas del proyecto ya ejecutadas. Sin salidas,
        el banco dice en llano que primero hacen falta salidas; no se
        precarga ninguna pieza ni ningún dato.

        Args:
            proyecto_id: id del proyecto.

        Returns:
            Dict {catalogo, salidas, piezas, cables, componentes,
            sin_salidas, mensaje_vacio}.

        Raises:
            ValueError: si el proyecto no existe.
        """
        self._proyecto_o_error(proyecto_id)
        evaluacion = self._evaluar_banco(proyecto_id)
        salidas = self.listar_salidas(proyecto_id)
        componentes = self.repo.listar_componentes_banco(proyecto_id)
        tarjetas = self._tarjetas_pieza(proyecto_id)
        return {
            "catalogo": [dict(pieza) for pieza in banco_mod.CATALOGO_PIEZAS],
            "salidas": [
                {
                    "id": salida["id"],
                    "nombre": salida["nombre"],
                    "esquema": salida["esquema"],
                    "num_filas": salida["num_filas"],
                    "estado_datos": salida["estado_datos"],
                }
                for salida in salidas
            ],
            "piezas": [
                self._pieza_banco_a_dict(evaluacion, pieza, tarjetas)
                for pieza in evaluacion["piezas"]
            ],
            "cables": [
                {
                    "id": cable.id,
                    "origen_id": cable.origen_id,
                    "destino_id": cable.destino_id,
                    "puerto_origen": cable.puerto_origen,
                    "puerto_destino": cable.puerto_destino,
                    "salida": cable.salida,
                    "modo": cable.modo,
                }
                for cable in evaluacion["cables"]
            ],
            "componentes": [
                {
                    "id": componente.id,
                    "nombre": componente.nombre,
                    "num_piezas": len(componente.definicion.get("piezas") or []),
                    "creado_en": componente.creado_en.isoformat(),
                }
                for componente in componentes
            ],
            "sin_salidas": not salidas,
            "mensaje_vacio": (
                "Primero hacen falta salidas: termina un flujo en un nodo "
                "Salida en «3 · Trabajo», ejecútalo y aquí construirás tu "
                "resultado paso a paso desde esas tablas limpias."
                if not salidas
                else ""
            ),
        }

    @_con_cerrojo
    def guardar_banco(self, proyecto_id: str, piezas: list, cables: list) -> dict:
        """Guarda el grafo del banco entero, validado en llano.

        Args:
            proyecto_id: id del proyecto.
            piezas: piezas tal cual llegan del transporte.
            cables: cables tal cual llegan del transporte.

        Returns:
            El banco ya evaluado, como ``obtener_banco``.

        Raises:
            ValueError: si el proyecto no existe o el grafo no encaja
                (puertos, ciclos, ids); no se guarda nada.
        """
        self._proyecto_o_error(proyecto_id)
        if not isinstance(piezas, list) or not isinstance(cables, list):
            raise ValueError("El banco ha llegado con una forma que no encaja.")
        piezas_dominio: list[PiezaBanco] = []
        for dato in piezas:
            if not isinstance(dato, dict):
                raise ValueError("Una pieza del banco no se entiende. No se ha guardado nada.")
            parametros = dato.get("parametros") or {}
            if (
                isinstance(parametros, dict)
                and isinstance(parametros.get("codigo_r_editado"), str)
                and len(parametros["codigo_r_editado"]) > banco_mod.MAX_CODIGO_R_EDITADO
            ):
                raise ValueError(
                    "El código R tocado de una pieza pasa de "
                    f"{banco_mod.MAX_CODIGO_R_EDITADO:,} caracteres. "
                    "Acórtalo o vuelve al código generado; no se ha guardado nada."
                )
            if not isinstance(parametros, dict):
                raise ValueError(
                    "Una pieza trae parámetros que no encajan. No se ha guardado nada."
                )
            parametros = dict(parametros)
            codigo = parametros.get("codigo_r_editado")
            if isinstance(codigo, str) and codigo:
                huella = huella_codigo(codigo)
                aprobar = parametros.pop("aprobar_codigo_huella", None)
                if aprobar == huella:
                    aprobadas = list(parametros.get("huellas_codigo_aprobadas") or [])
                    if huella not in aprobadas:
                        aprobadas.append(huella)
                    parametros["huellas_codigo_aprobadas"] = aprobadas
                    parametros["codigo_importado_sin_aprobar"] = False
                elif parametros.get("codigo_importado_sin_aprobar"):
                    # Si cambia el código importado, nueva huella en cuarentena.
                    parametros["huella_codigo_importado"] = huella
            tipo_pieza = str(dato.get("tipo") or "")
            nombre_pieza = str(dato.get("nombre") or "").strip()[:200]
            if not nombre_pieza:
                catalogo_pieza = banco_mod.pieza_catalogo(tipo_pieza) or {}
                nombre_pieza = (
                    "Elegir tabla"
                    if tipo_pieza == "elegir_tabla"
                    else str(catalogo_pieza.get("titulo") or tipo_pieza)
                )
            try:
                piezas_dominio.append(
                    PiezaBanco(
                        id=str(dato.get("id") or ""),
                        proyecto_id=proyecto_id,
                        tipo=tipo_pieza,
                        nombre=nombre_pieza,
                        parametros=_sin_secretos(parametros),
                        x=_coordenada(dato.get("x")),
                        y=_coordenada(dato.get("y")),
                    )
                )
            except (TypeError, ValueError) as error:
                raise ValueError(
                    f"Una pieza del banco no encaja: {error} No se ha guardado nada."
                ) from None
        cables_dominio: list[CableBanco] = []
        for dato in cables:
            if not isinstance(dato, dict):
                raise ValueError("Un cable del banco no se entiende. No se ha guardado nada.")
            try:
                cables_dominio.append(
                    CableBanco(
                        id=str(dato.get("id") or ""),
                        proyecto_id=proyecto_id,
                        origen_id=str(dato.get("origen_id") or ""),
                        destino_id=str(dato.get("destino_id") or ""),
                        puerto_origen=str(dato.get("puerto_origen") or "tabla"),
                        puerto_destino=str(dato.get("puerto_destino") or "tabla"),
                        salida=str(dato.get("salida") or "correcta"),
                        modo=str(dato.get("modo") or "copiar"),
                    )
                )
            except (TypeError, ValueError) as error:
                raise ValueError(
                    f"Un cable del banco no encaja: {error} No se ha guardado nada."
                ) from None
        banco_mod.validar_grafo(piezas_dominio, cables_dominio)
        salidas_propias = {salida.id for salida in self.repo.listar_salidas(proyecto_id)}
        for pieza in piezas_dominio:
            if pieza.tipo == "elegir_tabla":
                salida_id = str(pieza.parametros.get("salida_id") or "")
                if salida_id and salida_id not in salidas_propias:
                    raise ValueError(
                        "Esa pieza apunta a una salida que no es de este "
                        "proyecto. Elige una salida de este proyecto; no "
                        "se ha guardado nada."
                    )
        # Borrar una pieza con tarjeta en el Dashboard no es
        # silencioso: se avisa en llano y la tarjeta se retira en la
        # siguiente ejecución, como lo desconectado.
        piezas_antes, _cables_antes = self.repo.cargar_banco(proyecto_id)
        ids_nuevos = {pieza.id for pieza in piezas_dominio}
        tarjetas = self._tarjetas_pieza(proyecto_id)
        avisos = [
            f"Has quitado la pieza «{pieza.nombre}»: su tarjeta "
            f"«{tarjetas[pieza.id].nombre}» se retirará del "
            "Dashboard en la siguiente ejecución del banco; sus "
            "copias fijas de hoy se conservan."
            for pieza in piezas_antes
            if pieza.id not in ids_nuevos and pieza.id in tarjetas
        ]
        self.repo.guardar_banco(proyecto_id, piezas_dominio, cables_dominio)
        for aviso in avisos:
            self._registrar_actividad(proyecto_id, aviso, self._ahora())
        banco = self.obtener_banco(proyecto_id)
        banco["avisos"] = avisos
        return banco

    @_con_cerrojo
    def crear_pieza_desde_pregunta(
        self, proyecto_id: str, pregunta_id: str, salida_id: str = ""
    ) -> dict:
        """Crea piezas reales desde una pregunta guiada (forma híbrida).

        La pregunta en llano construye la pieza de verdad en el grafo;
        lista y lienzo enseñan el mismo grafo. Preguntas de plantilla
        devuelven la plantilla base sin crear pieza falsa. Comodines
        abren «Mi código R» con ejemplo comentado declarado.
        """
        self._proyecto_o_error(proyecto_id)
        pregunta = next((q for q in PREGUNTAS_GUIADAS if q["id"] == pregunta_id), None)
        if pregunta is None:
            raise ValueError("Esa pregunta guiada no existe. Elige una de la lista.")
        if pregunta["destino_tipo"] == "plantilla":
            banco = self.obtener_banco(proyecto_id)
            banco["pregunta"] = dict(pregunta)
            banco["plantilla_base_id"] = pregunta["plantilla_base_id"]
            return banco
        # Enlace pregunta -> pieza declarado en el catálogo:
        # en el banco se crea el destino R; la 3 declara Trabajo para
        # el total y R para el cálculo, y aquí manda el de R. La 42
        # crea la pieza «Salida a Dashboard» de la mesa; los
        # comodines abren «Mi código R».
        destino_r = next(
            (d for d in pregunta.get("destinos") or [] if d["banco"] == "r"),
            None,
        )
        tipo = destino_r["pieza_id"] if destino_r else "agrupar_resumir"
        if tipo.startswith("comodin_"):
            tipo = "mi_codigo_r"
        parametros: dict = {}
        if pregunta["numero"] == 4:
            parametros = {"medida": "porcentaje"}
        elif pregunta["numero"] == 7:
            parametros = {"tipo_investigacion": "histograma"}
        elif pregunta["numero"] == 39:
            parametros = {"codigo_r_editado": codigo_r_estadistico("comodin_bayes", {})}
        elif pregunta["numero"] == 43:
            parametros = {"codigo_r_editado": codigo_r_estadistico("comodin_mapa", {})}
        piezas, cables = self.repo.cargar_banco(proyecto_id)
        desplazamiento = max((pieza.x for pieza in piezas), default=0.0) + 280.0
        salidas = self.repo.listar_salidas(proyecto_id)
        salida = next((x for x in salidas if x.id == salida_id), salidas[0] if salidas else None)
        nuevas: list[PiezaBanco] = []
        nuevos_cables: list[CableBanco] = []
        origen_id = ""
        if salida is not None and tipo not in ("texto_huecos", "salida_dashboard"):
            elegir = PiezaBanco(
                id=_nuevo_id(),
                proyecto_id=proyecto_id,
                tipo="elegir_tabla",
                nombre=salida.nombre,
                parametros={"salida_id": salida.id},
                x=desplazamiento,
                y=40.0,
            )
            nuevas.append(elegir)
            origen_id = elegir.id
        pieza = PiezaBanco(
            id=_nuevo_id(),
            proyecto_id=proyecto_id,
            tipo=tipo,
            nombre=pregunta["pregunta"][:200],
            parametros=parametros,
            x=desplazamiento + (300.0 if origen_id else 0.0),
            y=40.0,
        )
        nuevas.append(pieza)
        if origen_id:
            nuevos_cables.append(
                CableBanco(
                    id=_nuevo_id(),
                    proyecto_id=proyecto_id,
                    origen_id=origen_id,
                    destino_id=pieza.id,
                    puerto_origen="tabla",
                    puerto_destino="tabla",
                )
            )
        banco_mod.validar_grafo(piezas + nuevas, cables + nuevos_cables)
        self.repo.guardar_banco(proyecto_id, piezas + nuevas, cables + nuevos_cables)
        banco = self.obtener_banco(proyecto_id)
        banco["pregunta"] = dict(pregunta)
        banco["pieza_creada_id"] = pieza.id
        return banco

    @_con_cerrojo
    def ejecutar_banco(self, proyecto_id: str, hasta_pieza_id: str | None = None) -> dict:
        """Ejecuta el banco entero o hasta una pieza, con sus ancestros.

        Las piezas baratas ya van en vivo; ejecutar es lo que calcula la
        pieza cara (comparar grupos con R) y guarda su resultado con su
        huella. Un fallo queda aislado a su pieza. Ejecutar el banco
        entero —o hasta la propia pieza Salida— deja además el
        Dashboard exactamente con lo conectado a la pieza Salida, una
        tarjeta por pieza; ejecutar hasta otra pieza es parcial y no
        toca el Dashboard.

        Args:
            proyecto_id: id del proyecto.
            hasta_pieza_id: pieza destino de «Ejecutar hasta aquí», o
                ``None`` para ejecutar todo el banco.

        Returns:
            El banco evaluado más ``ejecucion`` con piezas ejecutadas,
            errores en llano y mensaje.

        Raises:
            ValueError: si el proyecto o la pieza no existen.
        """
        self._proyecto_o_error(proyecto_id)
        piezas, cables = self.repo.cargar_banco(proyecto_id)
        if hasta_pieza_id:
            if hasta_pieza_id not in {pieza.id for pieza in piezas}:
                raise ValueError("Esa pieza no existe en el banco de este proyecto.")
            alcance = banco_mod.ancestros(hasta_pieza_id, cables)
        else:
            alcance = {pieza.id for pieza in piezas}
        evaluacion = self._evaluar_banco(proyecto_id, ejecutar_ids=alcance)
        errores = [
            {
                "pieza_id": pieza.id,
                "nombre": pieza.nombre,
                "mensaje": self._estado_banco_dict(pieza, evaluacion["estados"][pieza.id])[
                    "motivo"
                ],
                "espera_r": self._estado_banco_dict(pieza, evaluacion["estados"][pieza.id])[
                    "espera_r"
                ],
            }
            for pieza in piezas
            if pieza.id in alcance and evaluacion["estados"][pieza.id]["codigo"] == "error"
        ]
        solo_espera_r = bool(errores) and all(e["espera_r"] for e in errores)
        hasta_salida = bool(hasta_pieza_id) and any(
            pieza.id == hasta_pieza_id and pieza.tipo == "salida_dashboard"
            for pieza in piezas
        )
        dashboard = (
            self._sincronizar_salida_dashboard(proyecto_id, evaluacion)
            if not hasta_pieza_id or hasta_salida
            else None
        )
        banco = self.obtener_banco(proyecto_id)
        banco["ejecucion"] = {
            "hasta_pieza_id": hasta_pieza_id,
            "ejecutadas": [
                pieza_id
                for pieza_id in evaluacion["orden"]
                if pieza_id in alcance and evaluacion["estados"][pieza_id]["codigo"] == "al_dia"
            ],
            "errores": errores,
            "dashboard": dashboard,
            "mensaje": (
                dashboard["mensaje"]
                if dashboard is not None
                else "Banco ejecutado hasta aquí."
                if hasta_pieza_id and not errores
                else "Banco ejecutado."
                if not errores
                else "Se ha ejecutado lo que se ha podido; una pieza "
                "espera a R y el resto sigue igual."
                if solo_espera_r
                else "Se ha ejecutado lo que se ha podido; revisa la pieza "
                "con error, el resto sigue igual."
            ),
        }
        return banco

    def inspeccionar_banco(
        self,
        proyecto_id: str,
        pieza_id: str | None = None,
        cable_id: str | None = None,
        limite: int = 50,
        desde: int = 0,
    ) -> dict:
        """«Datos que pasan aquí»: lo intermedio de una pieza o un cable.

        La cifra de filas es la de la salida real de esa pieza: titular,
        avisos y tabla paginada salen del mismo resultado. Si la pieza
        está desactualizada se enseña lo guardado anterior etiquetado
        como antiguo, nunca como actual.

        Args:
            proyecto_id: id del proyecto.
            pieza_id: pieza a inspeccionar.
            cable_id: cable a inspeccionar (manda sobre la pieza).
            limite: filas de la página.
            desde: primera fila de la página, desde 0.

        Returns:
            Dict con pieza, estado, tabla paginada o cifra/gráfico/texto
            según el puerto, avisos, supuestos y conteos reconciliados.

        Raises:
            ValueError: si el proyecto, la pieza o el cable no existen,
                o la paginación no vale.
        """
        self._proyecto_o_error(proyecto_id)
        self._validar_paginacion(limite, desde)
        evaluacion = self._evaluar_banco(proyecto_id)
        piezas = {pieza.id: pieza for pieza in evaluacion["piezas"]}
        puerto = None
        titulo = ""
        cable_inspeccionado = None
        if cable_id:
            cable = next((item for item in evaluacion["cables"] if item.id == cable_id), None)
            if cable is None:
                raise ValueError("Ese cable no existe en el banco de este proyecto.")
            cable_inspeccionado = cable
            pieza_id = cable.origen_id
            puerto = cable.puerto_origen
            detalle_cable = puerto
            if puerto == "tabla":
                detalle_cable = (
                    "salida incorrecta, las filas que dejó fuera"
                    if cable.salida == "error"
                    else "salida correcta, las filas que pasan"
                )
                if cable.modo == "repartir":
                    detalle_cable += ", repartiendo por turnos"
            titulo = (
                f"Datos que pasan de «{piezas[cable.origen_id].nombre}» a "
                f"«{piezas[cable.destino_id].nombre}» ({detalle_cable})"
            )
        if not pieza_id or pieza_id not in piezas:
            raise ValueError("Esa pieza no existe en el banco de este proyecto.")
        pieza = piezas[pieza_id]
        estado = evaluacion["estados"][pieza_id]
        resultado = estado["resultado"]
        antiguo = False
        if resultado is None and estado["guardado"] is not None:
            resultado = estado["guardado"].datos
            antiguo = True
        resultado = resultado or {}
        tabla = resultado.get("tabla") if isinstance(resultado.get("tabla"), dict) else None
        if cable_inspeccionado is not None and puerto == "tabla":
            # Por este cable, con su salida y su reparto: ni una fila
            # de más ni una de menos respecto a lo que recibe destino.
            tabla_cable = banco_mod.tabla_de_cable(
                resultado, cable_inspeccionado, evaluacion["cables"]
            )
            tabla = (
                {
                    "columnas": [
                        {"nombre": columna.nombre, "tipo": columna.tipo}
                        for columna in tabla_cable.columnas
                    ],
                    "filas": tabla_cable.filas,
                }
                if tabla_cable is not None
                else None
            )
        filas = list(tabla.get("filas") or []) if tabla else []
        pagina = filas[desde : desde + limite]
        avisos = list(resultado.get("avisos") or [])
        if antiguo:
            avisos.insert(
                0,
                "Esto es el resultado anterior guardado: la pieza está "
                "desactualizada y estas cifras ya no son las actuales.",
            )
        if (
            cable_inspeccionado is not None
            and cable_inspeccionado.salida == "error"
            and not filas
            and estado["codigo"] == "al_dia"
        ):
            avisos.insert(
                0,
                f"«{pieza.nombre}» no dejó ninguna fila fuera: por la "
                "salida incorrecta no pasa nada.",
            )
        estado_dict = self._estado_banco_dict(pieza, estado)
        # «Sin configurar» es un estado neutro, no un aviso (
        # ): su motivo ya va en el resumen y en la etiqueta,
        # sin caja ámbar de aviso al nacer la pieza.
        if estado["codigo"] not in ("al_dia", "sin_configurar") and estado_dict["motivo"]:
            avisos.insert(0, estado_dict["motivo"])
        return {
            "titulo": titulo or f"Datos que pasan aquí · {pieza.nombre}",
            "pieza_id": pieza.id,
            "nombre": pieza.nombre,
            "tipo": pieza.tipo,
            "puerto": puerto,
            "estado": estado_dict,
            "antiguo": antiguo,
            "resumen": resultado.get("resumen") or estado_dict["motivo"],
            "tabla": (
                {"columnas": tabla.get("columnas") or [], "filas": pagina}
                if tabla and puerto in (None, "tabla", "grafico")
                else None
            ),
            "total_filas_tabla": len(filas) if puerto in (None, "tabla", "grafico") else 0,
            "limite": limite,
            "desde": desde,
            "cifra": resultado.get("cifra") if puerto in (None, "cifra") else None,
            "tabla_coeficientes": (
                resultado.get("tabla_coeficientes") if puerto in (None, "tabla") else None
            ),
            "grafico": resultado.get("grafico") if puerto in (None, "grafico") else None,
            "texto": resultado.get("texto") if puerto in (None, "texto") else None,
            "avisos": avisos,
            "supuestos": resultado.get("supuestos") or [],
            "filas_entrada": resultado.get("filas_entrada"),
            "filas_salida": resultado.get("filas_salida"),
            "filas_usadas": resultado.get("filas_usadas"),
            "ausentes": resultado.get("ausentes"),
            "dashboard": self._dashboard_pieza_dict(
                evaluacion, pieza, self._tarjetas_pieza(proyecto_id)
            ),
            "codigo_tocado": banco_mod.es_codigo_tocado(
                pieza, tipos=self._tipos_entrada_banco(evaluacion, pieza_id)
            ),
            "codigo_propio": pieza.tipo == "mi_codigo_r",
            "codigo_r_editable": pieza.tipo in banco_mod.TIPOS_CODIGO_R_EDITABLE,
            "semilla": (
                resultado.get("semilla")
                if resultado.get("semilla") is not None
                else banco_mod.semilla_de(pieza)
            ),
        }
