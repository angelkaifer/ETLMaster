"""Variantes de plantilla aplicadas al crear un proyecto.

Cada variante deja el lienzo de Trabajo montado con sus nodos
y conexiones; las respuestas de la persona ajustan columnas y
valores sin tocar la plantilla guardada.
"""

from .comun import _paso_accion

# Variantes cuyo flujo es idéntico al de otra por construcción, con su
# motivo declarado: el barrido de variantes exige que ninguna quede
# idéntica sin estar aquí, y la nota viaja a la actividad del proyecto.
VARIANTES_IDENTICAS_DECLARADAS = {
    ("gen-volcar-otra-tabla", "mismo-nombre"): (
        "Con los huecos de esta plantilla las columnas ya se llaman "
        "igual en origen y destino, así que «mismo nombre» y "
        "«emparejar a mano» montan el mismo flujo; si tus columnas se "
        "llaman distinto, edita el mapeo en Trabajo."
    ),
}


def _aplicar_variante_plantilla(plantilla: dict, base_id: str, variante_id: str, ajuste) -> str:
    """Aplica la variante elegida a los pasos reales de la plantilla.

    La variante no es una etiqueta: cambia parámetros, acción o pasos
    del flujo, usando las columnas y medidas propias de la plantilla
    (también en las sectoriales: nada de columnas genéricas
    «importe»/«entidad» que el hueco sectorial no declara). El ajuste
    de columnas finales es aparte y añade «Seleccionar y renombrar
    columnas» al final si se nombran columnas, validando que existan
    en el flujo. Devuelve nota llana para actividad/guía.
    """

    def params(accion: str) -> dict | None:
        paso = _paso_accion(plantilla, accion)
        return paso["parametros"] if paso else None

    def paso_de(accion: str) -> dict | None:
        return _paso_accion(plantilla, accion)

    def quitar(accion: str) -> None:
        quitados = {
            p["clave"]: (p["entradas"][0] if p["entradas"] else None)
            for p in plantilla["pasos"]
            if p["accion"] == accion
        }
        plantilla["pasos"] = [p for p in plantilla["pasos"] if p["accion"] != accion]
        for paso in plantilla["pasos"]:
            paso["entradas"] = [quitados.get(e, e) for e in paso["entradas"]]
        if plantilla["salida"]["entrada"] in quitados:
            plantilla["salida"]["entrada"] = quitados[plantilla["salida"]["entrada"]]

    # Columnas que declaran los huecos, en orden: la variante sectorial
    # se construye con estas, no con nombres genéricos.
    columnas_huecos: list[tuple[str, str]] = []
    for fuente in plantilla["fuentes"]:
        for nombre, tipo in fuente["columnas"]:
            if nombre not in {c for c, _t in columnas_huecos}:
                columnas_huecos.append((nombre, tipo))

    def columna_de(tipos: tuple[str, ...], defecto: str = "") -> str:
        for nombre, tipo in columnas_huecos:
            if tipo in tipos:
                return nombre
        return defecto or (columnas_huecos[0][0] if columnas_huecos else "")

    def anadir_paso(accion: str, nombre: str, parametros: dict) -> None:
        clave = f"variante_{variante_id.replace('-', '_')}"
        existentes = {p["clave"] for p in plantilla["pasos"]}
        sufijo = 2
        while clave in existentes:
            clave = f"variante_{variante_id.replace('-', '_')}_{sufijo}"
            sufijo += 1
        plantilla["pasos"].append(
            {
                "clave": clave,
                "accion": accion,
                "nombre": nombre,
                "parametros": parametros,
                "entradas": [plantilla["salida"]["entrada"]],
            }
        )
        plantilla["salida"]["entrada"] = clave

    def reemplazar(paso: dict, accion: str, nombre: str, parametros: dict) -> None:
        paso["accion"] = accion
        paso["nombre"] = nombre
        paso["parametros"] = parametros

    v = variante_id
    nota_declarada = VARIANTES_IDENTICAS_DECLARADAS.get((base_id, v), "")
    if v == "__solo_ajuste__":
        pass  # sectorial ya contextualizada: solo ajuste de columnas
    elif base_id == "gen-juntar-dos-archivos":
        p = params("unir_tablas")
        if p is not None:
            p["modo"] = {
                "solo-coincidencias": "solo_coinciden",
                "todo-primer-archivo": "conservar_todas_principal",
                "lo-que-no-tiene-pareja": "solo_sin_coincidencia_principal",
            }[v]
            if p.get("conciliar") and v != "solo-coincidencias":
                # Conciliar ya trae todas con su estado: las otras
                # variantes filtran por ese estado tras conciliar.
                anadir_paso(
                    "filtrar",
                    "Solo las que no tienen pareja"
                    if v == "lo-que-no-tiene-pareja"
                    else "Todo lo del primer archivo",
                    {
                        "columna": p.get("columna_esta_en") or "está en",
                        "operador": "distinto" if v == "todo-primer-archivo" else "igual",
                        "valor": (
                            p.get("etiqueta_secundaria") or "secundaria"
                            if v == "todo-primer-archivo"
                            else p.get("etiqueta_principal") or "principal"
                        ),
                    },
                )
    elif base_id in {"gen-traer-datos-otra-lista", "sec-relacionar-externa"}:
        p = params("buscar_en_otra")
        if base_id == "sec-relacionar-externa" and v in {"cruzar-por-fecha", "cruzar-por-clave"}:
            if p is not None:
                if v == "cruzar-por-clave":
                    clave_texto = columna_de(("texto",), p.get("clave_principal", "fecha"))
                    # La serie externa declara fecha y valor: cruzar
                    # por clave usa la primera columna común que no
                    # sea la fecha si existe; si no, la fecha como
                    # clave declarada y se anota en el paso.
                    p["clave_principal"] = clave_texto
                    p["clave_secundaria"] = clave_texto
                    paso = paso_de("buscar_en_otra")
                    if paso is not None:
                        paso["nombre"] = "Cruzar por clave"
                else:
                    fecha = columna_de(("fecha", "fecha_hora"), "fecha")
                    p["clave_principal"] = fecha
                    p["clave_secundaria"] = fecha
        elif p is not None and v in {"dejar-hueco", "poner-cero", "apartar-sin-pareja"}:
            p["si_no_encuentra"] = {
                "dejar-hueco": "vacio",
                "poner-cero": "cero",
                "apartar-sin-pareja": "error",
            }[v]
    elif base_id == "gen-buscar-parecidos":
        p = params("buscar_parecidos")
        if p is not None:
            p["umbral"] = {
                "proponer-parecido": 85,
                "solo-parecidos-claros": 95,
                "revisar-dudosos": 70,
            }[v]
    elif base_id == "sec-sin-pareja":
        p = params("filas_sin_pareja")
        if p is not None:
            p["lado"] = "principal" if v == "principal-sin-pareja" else "secundaria"
    elif base_id == "sec-apilar-archivos":
        p = params("apilar")
        if p is not None:
            p["columna_origen"] = v == "apilar-con-origen"
        elif v == "apilar-sin-origen":
            # Sectorial sin paso de apilar (consolidar sedes agrupa
            # por sede): sin origen = el resumen junto, sin separar
            # por la primera columna de agrupación.
            agrupar = params("agrupar_resumir")
            if agrupar is not None and len(agrupar.get("agrupar") or []) > 1:
                agrupar["agrupar"] = list(agrupar["agrupar"])[1:]
        elif v == "apilar-con-origen":
            agrupar = params("agrupar_resumir")
            if agrupar is not None and agrupar.get("agrupar"):
                # Con origen: la primera columna de agrupación se
                # anota como origen y se ordena por ella.
                anadir_paso(
                    "ordenar",
                    "Ordenar por origen",
                    {"columna": agrupar["agrupar"][0], "direccion": "ascendente"},
                )
    elif base_id == "gen-volcar-otra-tabla":
        p = params("mapear")
        if p is not None and len(plantilla["fuentes"]) >= 2:
            origen = [nombre for nombre, _t in plantilla["fuentes"][0]["columnas"]]
            destino = [nombre for nombre, _t in plantilla["fuentes"][1]["columnas"]]
            if v == "mismo-nombre":
                p["asignaciones"] = [
                    {"campo_receptor": nombre, "origen": "campo", "valor": nombre}
                    for nombre in destino
                    if nombre in origen
                ]
            else:
                p["asignaciones"] = [
                    {
                        "campo_receptor": nombre,
                        "origen": "campo" if nombre in origen else "fijo",
                        "valor": nombre if nombre in origen else "",
                    }
                    for nombre in destino
                ]
    elif base_id == "gen-combinaciones-esperadas":
        if v == "todas-las-combinaciones":
            # Todas, marcando cuáles están: la generada lleva la
            # marca de presente; las que faltan se quedan sin marca.
            anadir_paso(
                "columna_valor_fijo",
                "Marcar combinación esperada",
                {"nueva_columna": "combinacion_esperada", "valor": "sí"},
            )
        elif v == "las-que-faltan":
            anadir_paso(
                "columna_valor_fijo",
                "Marcar que falta",
                {"nueva_columna": "falta", "valor": "sí"},
            )
    elif base_id == "gen-valor-vigente-fecha":
        p = params("valor_vigente_fecha")
        if p is not None:
            if v == "vigente-con-tope":
                p["antiguedad_maxima_dias"] = 365
            else:
                p.pop("antiguedad_maxima_dias", None)
    elif base_id == "gen-calendario":
        p = params("aplicar_calendario")
        if p is not None:
            if v == "excluir-no-laborables":
                p["modo"] = "excluir"
                p.pop("desplazar", None)
            elif v == "mover-al-laborable":
                p["modo"] = "marcar"
                p["desplazar"] = "siguiente"
            else:
                p["modo"] = "marcar"
                p.pop("desplazar", None)
    elif base_id == "sec-duplicados-calidad":
        if v == "solo-repetidos":
            quitar("quitar_filas_con_celdas_vacias")
            if paso_de("quitar_duplicados") is None:
                clave = columna_de(("email", "texto"))
                anadir_paso(
                    "quitar_duplicados",
                    "Quitar repetidos",
                    {"columnas": [clave]},
                )
        elif v == "solo-imposibles":
            quitar("quitar_duplicados")
            if paso_de("quitar_filas_con_celdas_vacias") is None:
                clave = columna_de(("email", "texto"))
                anadir_paso(
                    "quitar_filas_con_celdas_vacias",
                    "Apartar filas imposibles",
                    {"columnas": [clave]},
                )
        elif v == "repetidos-e-imposibles" and paso_de("quitar_filas_con_celdas_vacias") is None:
            clave = columna_de(("email", "texto"))
            # Antes de quitar repetidos: se inserta al principio
            # de la cadena si el primer paso es el de repetidos.
            primero = plantilla["pasos"][0] if plantilla["pasos"] else None
            if primero is not None and primero["accion"] == "quitar_duplicados":
                plantilla["pasos"].insert(
                    0,
                    {
                        "clave": "variante_imposibles",
                        "accion": "quitar_filas_con_celdas_vacias",
                        "nombre": "Apartar filas imposibles",
                        "parametros": {"columnas": [clave]},
                        "entradas": list(primero["entradas"]),
                    },
                )
                primero["entradas"] = ["variante_imposibles"]
            else:
                anadir_paso(
                    "quitar_filas_con_celdas_vacias",
                    "Apartar filas imposibles",
                    {"columnas": [clave]},
                )
    elif base_id == "sec-variantes-limpieza":
        texto = columna_de(("texto", "email"))
        if v == "cambiar-valores-concretos":
            anadir_paso(
                "modificar_unico_valor",
                "Cambiar valores concretos",
                {
                    "columna": texto,
                    "columna_referencia": texto,
                    "valor_referencia": "",
                    "valor_nuevo": "",
                    "cambios": [],
                },
            )
        elif v == "buscar-y-reemplazar":
            anadir_paso(
                "buscar_reemplazar",
                "Buscar y reemplazar texto",
                {"columna": texto, "buscar": "  ", "reemplazo": " "},
            )
        elif v == "unificar-escritura" and paso_de("quitar_acentos") is None:
            anadir_paso(
                "quitar_acentos",
                "Unificar acentos",
                {"columna": texto},
            )
    elif base_id == "sec-texto-a-numeros":
        p = params("cambiar_tipo")
        if p is not None:
            p["tipo_nuevo"] = {"a-numero": "numero", "a-fecha": "fecha", "a-si-no": "si_no"}[v]
    elif base_id == "gen-rellenar-huecos":
        p = params("rellenar_vacios")
        if p is not None:
            p["modo"] = {
                "valor-anterior": "anterior",
                "valor-fijo": "valor_fijo",
                "valor-siguiente": "siguiente",
            }[v]
            if v == "valor-fijo":
                p["valor"] = "sin dato"
    elif base_id == "gen-filtrar-filas":
        p = params("filtrar")
        if p is not None:
            p["conjuncion"] = "todas" if v == "cumplen-todas" else "alguna"
            if v == "cumplen-alguna" and not p.get("condiciones"):
                # Con una sola condición, «alguna» y «todas» serían lo
                # mismo: se añade la segunda condición con la primera
                # columna de texto del hueco para que la variante
                # signifique algo desde el principio.
                texto = columna_de(("texto", "email"))
                p["condiciones"] = [
                    {
                        "columna": p.get("columna") or columna_de(("numero", "entero")),
                        "operador": p.get("operador") or "mayor",
                        "valor": p.get("valor") or "0",
                    },
                    {"columna": texto, "operador": "no_vacio", "valor": ""},
                ]
    elif base_id == "sec-excepciones-reglas":
        if v == "marcar-excepciones":
            # Marcar y conservar: fuera el filtro que apartaba, entra
            # la columna que marca con el motivo.
            filtrar = paso_de("filtrar")
            columna = (filtrar or {}).get("parametros", {}).get("columna") or columna_de(("texto",))
            valor = (filtrar or {}).get("parametros", {}).get("valor") or ""
            quitar("filtrar")
            anadir_paso(
                "columna_segun_condicion",
                "Marcar excepciones",
                {
                    "nueva_columna": "excepcion",
                    "reglas": [
                        {
                            "columna": columna,
                            "operador": "distinto",
                            "valor": valor,
                            "resultado": "excepción: revisar",
                        }
                    ],
                    "valor_defecto": "correcta",
                },
            )
        elif v == "apartar-excepciones" and paso_de("filtrar") is None:
            anadir_paso(
                "filtrar",
                "Apartar excepciones",
                {
                    "columna": columna_de(("texto",)),
                    "operador": "distinto",
                    "valor": "",
                },
            )
    elif base_id == "sec-agrupar-total":
        p = params("agrupar_resumir")
        if p is not None:
            medida = {
                "total-por-grupo": "sumar",
                "media-por-grupo": "media",
                "contar-por-grupo": "contar",
                "porcentaje-del-total": "porcentaje_total",
            }[v]
            # Las medidas propias de la plantilla se conservan (campo
            # y nombre): solo cambia qué se calcula con cada una. Las
            # de conteo sin campo se quedan contando.
            for medida_actual in p.get("medidas") or []:
                if medida_actual.get("campo") and medida_actual.get("medida") != "contar":
                    medida_actual["medida"] = medida
            if not p.get("medidas"):
                p["medidas"] = [
                    {
                        "campo": columna_de(("numero", "entero")),
                        "medida": medida,
                        "nombre": "resultado",
                    }
                ]
            if v == "total-por-grupo" and paso_de("ordenar") is None and p.get("medidas"):
                # Sectoriales cuyo flujo ya suma (la variante
                # preseleccionada era otra): el total se ordena de
                # mayor a menor por su primera medida propia.
                anadir_paso(
                    "ordenar",
                    "Ordenar por el total",
                    {"columna": p["medidas"][0]["nombre"], "direccion": "descendente"},
                )
    elif base_id == "sec-repetir-por-grupo":
        p = params("agrupar_resumir")
        if p is not None and p.get("agrupar"):
            if v == "resultado-por-grupo":
                # Un resultado por grupo: una fila por grupo.
                p["agrupar"] = [p["agrupar"][0]]
            # resultado-junto: grupo y detalle en una tabla, tal cual.
            orden = params("ordenar")
            if orden is not None:
                orden["columna"] = p["agrupar"][0]
    elif base_id == "sec-serie-temporal":
        parte = params("sacar_parte_fecha")
        agrupar = params("agrupar_resumir")
        if v == "evolucion-por-trimestre":
            if parte is not None:
                parte["parte"] = "trimestre_anno"
                parte["nueva_columna"] = "trimestre"
            if agrupar is not None and agrupar.get("agrupar"):
                agrupar["agrupar"] = [
                    "trimestre" if c in ("mes", "trimestre") else c for c in agrupar["agrupar"]
                ]
        elif v in {"evolucion-mes-a-mes", "comparar-mes-anterior"}:
            if parte is not None:
                parte["parte"] = "mes_anno"
                parte["nueva_columna"] = "mes"
            if agrupar is not None and agrupar.get("agrupar"):
                agrupar["agrupar"] = [
                    "mes" if c in ("mes", "trimestre") else c for c in agrupar["agrupar"]
                ]
            if v == "comparar-mes-anterior" and agrupar is not None:
                # Variación contra el mes anterior sobre la primera
                # medida propia de la plantilla.
                medidas = agrupar.get("medidas") or []
                campo = medidas[0]["nombre"] if medidas else columna_de(("numero", "entero"))
                grupo = [c for c in (agrupar.get("agrupar") or []) if c != "mes"]
                anadir_paso(
                    "acumulado_media_movil",
                    "Comparar con el mes anterior",
                    {
                        "columnas_grupo": grupo,
                        "columna_fecha": "mes",
                        "columna_valor": campo,
                        "ventana_tipo": "filas",
                        "ventana_n": 2,
                    },
                )
    elif base_id == "gen-comparar-dos-archivos":
        p = params("historico_cambios")
        if p is not None:
            if v == "altas-y-bajas":
                p["si_desaparece"] = "cerrar"
            elif v == "solo-cambios-de-valor":
                p["si_desaparece"] = "mantener"
                anadir_paso(
                    "filtrar",
                    "Solo cambios de valor",
                    {
                        "condiciones": [
                            {"columna": "cambios", "operador": "distinto", "valor": "alta"},
                            {
                                "columna": "cambios",
                                "operador": "distinto",
                                "valor": "vuelve a aparecer",
                            },
                        ],
                        "conjuncion": "todas",
                    },
                )
            else:
                p["si_desaparece"] = "mantener"
    elif base_id == "gen-acumulado-media-movil":
        p = params("acumulado_media_movil")
        if p is not None:
            # La acción calcula acumulado y media; la variante decide
            # qué columnas se quedan al final.
            if v == "acumulado":
                p["ventana_n"] = 1
            elif v == "media-movil":
                p["ventana_n"] = 3
                anadir_paso(
                    "eliminar_columna",
                    "Quedarse con la media móvil",
                    {"columnas": [f"acumulado de {p.get('columna_valor') or 'importe'}"]},
                )
            elif v == "acumulado-y-media":
                p["ventana_n"] = 3
    elif base_id == "gen-ultima-fila-grupo":
        p = params("ultima_fila_grupo")
        if p is not None:
            p["modo"] = "ultima" if v == "ultima-de-cada-grupo" else "primera"
    elif base_id == "gen-ranking-n-primeros":
        p = params("ordenar")
        if v == "primeros-tal-cual":
            quitar("ordenar")
        elif p is not None:
            p["direccion"] = "descendente" if v == "mayores-primero" else "ascendente"
    elif base_id == "gen-columna-calculada":
        paso = paso_de("calculadora")
        numero = columna_de(("numero", "entero"))
        if paso is not None:
            if v == "segun-condicion":
                reemplazar(
                    paso,
                    "columna_segun_condicion",
                    "Columna según condición",
                    {
                        "nueva_columna": "segun_condicion",
                        "reglas": [
                            {
                                "columna": numero,
                                "operador": "mayor",
                                "valor": "0",
                                "resultado": "positivo",
                            }
                        ],
                        "valor_defecto": "cero o negativo",
                    },
                )
            elif v == "redondear-o-unidades":
                reemplazar(
                    paso,
                    "redondear",
                    "Redondear",
                    {"columnas": [numero], "decimales": 2},
                )
            else:
                paso["parametros"] = {
                    "nombre_nueva": f"{numero}_con_iva",
                    "expresion": f"[{numero}] * 1.21",
                }
    elif base_id == "sec-ratio-rendimiento":
        paso = paso_de("calculadora")
        numeros = [nombre for nombre, tipo in columnas_huecos if tipo in ("numero", "entero")]
        if paso is not None and len(numeros) >= 2:
            numerador, denominador = numeros[0], numeros[1]
            expresion = {
                "coste-por-unidad": f"[{numerador}] / [{denominador}]",
                "margen-por-unidad": f"([{numerador}] - [{denominador}]) / [{denominador}]",
                "rendimiento-porcentual": f"[{numerador}] / [{denominador}] * 100",
            }[v]
            paso["parametros"] = {"nombre_nueva": "ratio", "expresion": expresion}
    elif base_id == "sec-prorrateo-reparto":
        p = params("repartir_total")
        if p is not None:
            if v == "partes-iguales":
                # Peso 1 para todas: reparto a partes iguales de verdad.
                paso_reparto = paso_de("repartir_total")
                if paso_reparto is not None and paso_reparto["entradas"]:
                    plantilla["pasos"].insert(
                        plantilla["pasos"].index(paso_reparto),
                        {
                            "clave": "variante_peso_igual",
                            "accion": "columna_valor_fijo",
                            "nombre": "Peso igual para todas",
                            "parametros": {
                                "nueva_columna": "peso_igual",
                                "valor": "1",
                                "tipo": "numero",
                            },
                            "entradas": list(paso_reparto["entradas"]),
                        },
                    )
                    paso_reparto["entradas"] = ["variante_peso_igual"]
                p["columna_peso"] = "peso_igual"
            else:
                p["columna_peso"] = columna_de(("numero", "entero"), "peso")
    elif base_id == "sec-arqueo-parcial":
        if v == "solo-los-que-no-cuadran":
            anadir_paso(
                "filtrar",
                "Solo los que no cuadran",
                {
                    "columna": "estado del arqueo",
                    "operador": "distinto",
                    "valor": "cuadra",
                },
            )
        elif v == "diferencia-esperado-real":
            numeros = [nombre for nombre, tipo in columnas_huecos if tipo in ("numero", "entero")]
            if len(numeros) >= 2:
                anadir_paso(
                    "calculadora",
                    "Diferencia esperado–real",
                    {
                        "nombre_nueva": "diferencia esperado-real",
                        "expresion": f"[{numeros[1]}] - [{numeros[0]}]",
                    },
                )
        elif v == "cuanto-falta":
            numeros = [nombre for nombre, tipo in columnas_huecos if tipo in ("numero", "entero")]
            if len(numeros) >= 2:
                anadir_paso(
                    "calculadora",
                    "Cuánto falta",
                    {
                        "nombre_nueva": "cuanto_falta",
                        "expresion": f"[{numeros[0]}] - [{numeros[1]}]",
                    },
                )
    elif base_id == "sec-vencimientos-proximos":
        p = params("vencimientos_caducidades")
        if p is not None:
            if v == "orden-urgencia":
                p["ordenar_urgencia"] = True
                p["umbral_urgente"] = 7
                p["umbral_proximo"] = 30
            elif v == "solo-vencidos":
                p["ordenar_urgencia"] = True
                anadir_paso(
                    "filtrar",
                    "Solo vencidos",
                    {
                        "columna": "estado del vencimiento",
                        "operador": "igual",
                        "valor": "vencido",
                    },
                )
            elif v == "proximos-a-vencer":
                p["ordenar_urgencia"] = True
                p["umbral_proximo"] = 30
                anadir_paso(
                    "filtrar",
                    "Próximos a vencer",
                    {
                        "condiciones": [
                            {
                                "columna": "estado del vencimiento",
                                "operador": "igual",
                                "valor": "vence muy pronto",
                            },
                            {
                                "columna": "estado del vencimiento",
                                "operador": "igual",
                                "valor": "próximo",
                            },
                        ],
                        "conjuncion": "alguna",
                    },
                )
    elif base_id == "sec-solapes":
        p = params("detectar_solapes")
        if p is not None:
            p["modo"] = "todas" if v == "marcar-solapes" else "solo_conflictos"
    elif base_id == "gen-consumo-entre-lecturas":
        p = params("consumo_entre_lecturas")
        if p is not None:
            p["si_baja"] = {
                "consumo-normal": "error",
                "contador-cambiado": "reinicio",
                "contador-dio-la-vuelta": "vuelta",
            }[v]
    elif base_id == "sec-reponer-fabricar":
        if v == "que-fabricar-o-comprar":
            anadir_paso(
                "columna_valor_fijo",
                "Qué fabricar o comprar",
                {"nueva_columna": "decision", "valor": "fabricar o comprar"},
            )
        elif v == "coste-de-receta":
            numeros = [nombre for nombre, tipo in columnas_huecos if tipo in ("numero", "entero")]
            if len(numeros) >= 2:
                anadir_paso(
                    "calculadora",
                    "Coste de la receta",
                    {
                        "nombre_nueva": "coste_receta",
                        "expresion": f"[{numeros[0]}] * [{numeros[1]}]",
                    },
                )
        elif v == "que-reponer" and paso_de("filtrar") is None:
            # En la sectorial de food cost no hay stock: «qué reponer»
            # son los platos cuyo coste se dispara, con su columna.
            anadir_paso(
                "columna_segun_condicion",
                "Qué reponer o revisar",
                {
                    "nueva_columna": "revisar",
                    "reglas": [
                        {
                            "columna": ((params("agrupar_resumir") or {}).get("medidas") or [{}])[
                                0
                            ].get("nombre")
                            or columna_de(("numero", "entero")),
                            "operador": "mayor",
                            "valor": "0",
                            "resultado": "revisar",
                        }
                    ],
                    "valor_defecto": "correcto",
                },
            )
    elif base_id == "gen-girar-tabla":
        paso = paso_de("columnas_a_filas") or paso_de("filas_a_columnas")
        if paso is not None:
            if v == "filas-a-columnas":
                texto = columna_de(("texto",))
                numeros = [
                    nombre for nombre, tipo in columnas_huecos if tipo in ("numero", "entero")
                ]
                reemplazar(
                    paso,
                    "filas_a_columnas",
                    "Filas a columnas",
                    {
                        "agrupar": [texto],
                        "columna_clave": numeros[0] if numeros else texto,
                        "columna_valor": numeros[1] if len(numeros) > 1 else texto,
                        "medida": "sumar",
                    },
                )
            else:
                numeros = [
                    nombre for nombre, tipo in columnas_huecos if tipo in ("numero", "entero")
                ]
                reemplazar(
                    paso,
                    "columnas_a_filas",
                    "Columnas a filas",
                    {
                        "columnas": numeros,
                        "nombre_concepto": "mes",
                        "nombre_valor": "importe",
                    },
                )
    elif base_id == "gen-partir-unir-texto":
        paso = paso_de("dividir_columna") or paso_de("unir_columnas") or paso_de("parte_texto")
        texto = columna_de(("texto", "email"))
        if paso is not None:
            if v == "unir-columnas":
                otra = next(
                    (
                        nombre
                        for nombre, tipo in columnas_huecos
                        if nombre != texto and tipo in ("texto", "email")
                    ),
                    texto,
                )
                reemplazar(
                    paso,
                    "unir_columnas",
                    "Unir columnas",
                    {
                        "columnas": [texto, otra],
                        "separador": " ",
                        "nueva_columna": f"{texto}_completa",
                    },
                )
            elif v == "quedarse-con-parte":
                reemplazar(
                    paso,
                    "parte_texto",
                    "Quedarse con una parte",
                    {
                        "columna": texto,
                        "modo": "antes_de",
                        "separador": " ",
                        "nueva_columna": f"parte_de_{texto}",
                    },
                )
            else:
                reemplazar(
                    paso,
                    "dividir_columna",
                    "Partir una columna",
                    {
                        "columna": texto,
                        "separador": " ",
                        "nueva_columna_1": "nombre",
                        "nueva_columna_2": "apellidos",
                    },
                )
    elif base_id == "gen-calcular-fechas":
        paso = paso_de("calcular_fechas") or paso_de("sacar_parte_fecha")
        fecha = columna_de(("fecha", "fecha_hora"), "fecha")
        if paso is not None:
            if v == "dias-entre-fechas":
                reemplazar(
                    paso,
                    "calcular_fechas",
                    "Días entre fechas",
                    {
                        "columna": fecha,
                        "operacion": "dias_hasta_hoy",
                        "nueva_columna": "dias_desde",
                    },
                )
            elif v == "parte-de-la-fecha":
                reemplazar(
                    paso,
                    "sacar_parte_fecha",
                    "Sacar parte de la fecha",
                    {"columna": fecha, "parte": "mes_anno", "nueva_columna": "mes"},
                )
            else:
                reemplazar(
                    paso,
                    "calcular_fechas",
                    "Sumar o restar días",
                    {
                        "columna": fecha,
                        "operacion": "sumar_dias",
                        "cantidad": 30,
                        "nueva_columna": f"{fecha}_mas_30",
                    },
                )
    elif base_id == "sec-mes-nuevo-repetir":
        if v == "ver-que-cambio-al-repetir":
            texto = columna_de(("texto",))
            fecha = columna_de(("fecha", "fecha_hora"), "fecha")
            numero = columna_de(("numero", "entero"))
            resumen = paso_de("agrupar_resumir")
            if resumen is not None and resumen["entradas"]:
                plantilla["pasos"].insert(
                    plantilla["pasos"].index(resumen),
                    {
                        "clave": "variante_historico",
                        "accion": "historico_cambios",
                        "nombre": "Ver qué cambió al repetir",
                        "parametros": {
                            "columnas_clave": [texto],
                            "columnas_vigilar": [numero],
                            "columna_fecha": fecha,
                            "si_desaparece": "cerrar",
                        },
                        "entradas": list(resumen["entradas"]),
                    },
                )
                resumen["entradas"] = ["variante_historico"]
            else:
                anadir_paso(
                    "columna_valor_fijo",
                    "Ver qué cambió al repetir",
                    {"nueva_columna": "cambio", "valor": "revisar"},
                )
        elif v == "repetir-con-archivo-nuevo":
            anadir_paso(
                "columna_valor_fijo",
                "Archivo nuevo repetido",
                {"nueva_columna": "periodo", "valor": "nuevo"},
            )
    elif base_id == "sec-informe-direccion":
        # El informe preparado cambia con la variante: gráfico agrupa
        # y suma, texto cuenta filas, dashboard deja la media viva.
        informe = plantilla.get("informe")
        if isinstance(informe, dict):
            if v == "informe-en-texto":
                informe["nombre"] = "Informe en texto con cifras"
                informe["medida"] = "contar"
                informe["campo_medida"] = None
            elif v == "dashboard-que-se-refresca":
                informe["nombre"] = "Dashboard que se refresca"
                informe["medida"] = "media"
            else:
                informe["nombre"] = "Informe con gráfico"
                informe["medida"] = "sumar"
    elif base_id == "gen-descriptivos-frecuencias":
        p = params("agrupar_resumir")
        if p is not None:
            grupo = (p.get("agrupar") or [columna_de(("texto",))])[0]
            numero = columna_de(("numero", "entero"))
            if v == "cuantos-de-cada-valor":
                p["agrupar"] = [grupo]
                p["medidas"] = [
                    {"campo": None, "medida": "contar", "nombre": "cuantos"},
                    {"campo": numero, "medida": "porcentaje_total", "nombre": "porcentaje"},
                ]
            elif v == "valores-raros":
                p["agrupar"] = [grupo]
                p["medidas"] = [
                    {"campo": numero, "medida": "media", "nombre": "media"},
                    {"campo": numero, "medida": "percentil_75", "nombre": "percentil_75"},
                    {"campo": numero, "medida": "maximo", "nombre": "maximo"},
                ]
            else:
                p["agrupar"] = [grupo]
                p["medidas"] = [
                    {"campo": numero, "medida": "media", "nombre": "media"},
                    {"campo": numero, "medida": "mediana", "nombre": "mediana"},
                ]
    elif base_id == "gen-estadistica-comparada":
        # La pieza del banco cambia con la variante (ver
        # _crear_banco_plantilla); el flujo deja la base que esa
        # pieza necesita, con las columnas del hueco.
        p = params("agrupar_resumir")
        if p is not None:
            grupo = (p.get("agrupar") or [columna_de(("texto",))])[0]
            numero = columna_de(("numero", "entero"))
            if v == "dependen-dos-categorias":
                p["agrupar"] = [grupo]
                p["medidas"] = [{"campo": None, "medida": "contar", "nombre": "cuantos"}]
            elif v == "se-relacionan-dos-cantidades":
                p["agrupar"] = [grupo]
                p["medidas"] = [
                    {"campo": numero, "medida": "media", "nombre": "media"},
                    {"campo": numero, "medida": "contar", "nombre": "filas"},
                ]
            elif v == "cuanto-influye-una-en-otra":
                p["agrupar"] = [grupo]
                p["medidas"] = [
                    {"campo": numero, "medida": "sumar", "nombre": "total"},
                    {"campo": numero, "medida": "media", "nombre": "media"},
                ]
            else:
                p["agrupar"] = [grupo]
                p["medidas"] = [{"campo": numero, "medida": "media", "nombre": "media"}]
    # El informe preparado sigue a la variante: apunta a columnas que
    # la salida de esa variante sí trae, no a las de la preseleccionada.
    _informe_variante = {
        ("sec-apilar-archivos", "apilar-sin-origen"): (
            "Importe por entidad",
            ["entidad"],
            "sumar",
            "importe",
        ),
        ("sec-serie-temporal", "evolucion-por-trimestre"): (
            "Importe por trimestre",
            ["trimestre"],
            "sumar",
            "importe_total",
        ),
        ("gen-columna-calculada", "segun-condicion"): (
            "Total según condición por entidad",
            ["entidad"],
            "sumar",
            "segun_condicion",
        ),
        ("gen-columna-calculada", "redondear-o-unidades"): (
            "Importe por entidad",
            ["entidad"],
            "sumar",
            "importe",
        ),
        ("sec-solapes", "solo-parejas-que-se-pisan"): (
            "Solapes por entidad",
            ["entidad"],
            "contar",
            None,
        ),
        ("gen-girar-tabla", "filas-a-columnas"): ("Filas por entidad", ["entidad"], "contar", None),
        ("gen-partir-unir-texto", "unir-columnas"): (
            "Importe por entidad completa",
            ["entidad_completa"],
            "sumar",
            "importe",
        ),
        ("gen-partir-unir-texto", "quedarse-con-parte"): (
            "Importe por parte",
            ["parte_de_entidad"],
            "sumar",
            "importe",
        ),
        ("gen-hacer-grafico", "informe-en-texto"): (
            "Informe en texto con cifras",
            ["grupo"],
            "sumar",
            "importe_total",
        ),
        ("gen-hacer-grafico", "dashboard-que-se-refresca"): (
            "Dashboard que se refresca",
            ["grupo"],
            "sumar",
            "importe_total",
        ),
        ("gen-descriptivos-frecuencias", "cuantos-de-cada-valor"): (
            "Cuántos por grupo",
            ["grupo"],
            "sumar",
            "cuantos",
        ),
        ("gen-estadistica-comparada", "dependen-dos-categorias"): (
            "Cuántos por grupo",
            ["grupo"],
            "sumar",
            "cuantos",
        ),
        ("consolidar-sedes-analista", "apilar-sin-origen"): (
            "Importe por mes",
            ["mes"],
            "sumar",
            "importe_total",
        ),
    }.get((plantilla["id"], v)) or {
        ("sec-apilar-archivos", "apilar-sin-origen"): (
            "Importe por entidad",
            ["entidad"],
            "sumar",
            "importe",
        ),
    }.get((base_id, v))
    if _informe_variante and plantilla.get("informe"):
        nombre_i, agrupar_i, medida_i, campo_i = _informe_variante
        plantilla["informe"].update(
            nombre=nombre_i, agrupar=agrupar_i, medida=medida_i, campo_medida=campo_i
        )
    # Ajuste aparte: columnas finales (compatible con cualquier variante).
    columnas: list[str] = []
    if isinstance(ajuste, (list, tuple)):
        if not all(isinstance(c, str) for c in ajuste):
            raise ValueError(
                "Las columnas finales deben ser nombres de columna escritos, separados por comas."
            )
        columnas = [c.strip() for c in ajuste if c.strip()]
    elif isinstance(ajuste, str) and ajuste.strip():
        columnas = [c.strip() for c in ajuste.split(",") if c.strip()]
    elif isinstance(ajuste, dict):
        crudas = ajuste.get("columnas", [])
        if not isinstance(crudas, (list, tuple)) or not all(isinstance(c, str) for c in crudas):
            raise ValueError(
                "Las columnas finales deben ser nombres de columna escritos, separados por comas."
            )
        columnas = [c.strip() for c in crudas if c.strip()]
    elif ajuste is not None:
        raise ValueError(
            "Las columnas finales deben ser nombres de columna escritos, separados por comas."
        )
    nota = nota_declarada
    if ajuste not in (None, "", [], {}) and not columnas:
        raise ValueError(
            "Has pedido elegir columnas finales pero no has escrito "
            "ninguna. Escribe al menos una; no se ha creado nada."
        )
    if len(set(columnas)) != len(columnas):
        raise ValueError(
            "Las columnas finales están repetidas. Deja cada una una "
            "sola vez; no se ha creado nada."
        )
    if columnas:
        # Validar contra lo que el flujo produce: huecos, medidas y
        # columnas nuevas de los pasos. Una columna inventada no
        # crea un proyecto que rompe al ejecutar.
        conocidas = {nombre for nombre, _tipo in columnas_huecos}
        for paso in plantilla["pasos"]:
            parametros = paso.get("parametros") or {}
            for clave in (
                "nueva_columna",
                "nombre_nueva",
                "nueva_columna_1",
                "nueva_columna_2",
                "nombre_concepto",
                "nombre_valor",
            ):
                if isinstance(parametros.get(clave), str):
                    conocidas.add(parametros[clave])
            for medida in parametros.get("medidas") or []:
                if isinstance(medida, dict) and medida.get("nombre"):
                    conocidas.add(str(medida["nombre"]))
            for asignacion in parametros.get("asignaciones") or []:
                if isinstance(asignacion, dict) and asignacion.get("campo_receptor"):
                    conocidas.add(str(asignacion["campo_receptor"]))
            if paso["accion"] == "agrupar_resumir":
                conocidas.update(parametros.get("agrupar") or [])
        desconocidas = [c for c in columnas if c not in conocidas]
        if desconocidas:
            raise ValueError(
                "Esas columnas finales no salen de esta plantilla: "
                + ", ".join(desconocidas)
                + ". Elige columnas de las que trae el flujo; no se ha creado nada."
            )
        clave = "elegir_columnas_finales"
        plantilla["pasos"].append(
            {
                "clave": clave,
                "accion": "seleccionar_renombrar",
                "nombre": "Elegir columnas finales",
                "parametros": {"columnas": [{"origen": c, "destino": c} for c in columnas]},
                "entradas": [plantilla["salida"]["entrada"]],
            }
        )
        plantilla["salida"]["entrada"] = clave
        if plantilla.get("informe"):
            informe = plantilla["informe"]
            agrupar = [c for c in informe["agrupar"] if c in columnas] or columnas[:1]
            campo = informe.get("campo_medida")
            if campo not in columnas:
                resto = [c for c in columnas if c not in agrupar]
                if resto:
                    informe["medida"] = "sumar"
                    campo = resto[0]
                else:
                    informe["medida"] = "contar"
                    campo = None
            informe["agrupar"] = agrupar
            informe["campo_medida"] = campo
        nota = (
            (nota + " " if nota else "") + "Columnas finales elegidas: " + ", ".join(columnas) + "."
        )
    return nota
