"""HTML congelado autónomo del panel.

El archivo se lee de una pasada, como la pantalla: banda de cifras
con la etiqueta arriba, gráficos enteros debajo y el resto después,
sin depender de la posición guardada. Título y piezas sin nada que
compita arriba salvo la advertencia corta de datos viejos o
personales incluidos, tabla exacta desplegable en cada gráfico con
``details``/``summary`` nativos sin JavaScript (plegada al abrir),
fijo en claro entero (``color-scheme: light``, abra quien abra) y
una sola nota al pie veraz con la foto fechada, que no se actualiza
sola, procedencia completa, recorte, personales y límites. Detalle
del recorte y comparación, si viajan, van como anexo declarado tras
las piezas, no como piezas. Es un archivo local congelado: nadie se
conecta al programa ni a un enlace servidor.

Escritor puro: viste la foto de exportación tal cual, sin
recalcular ninguna cifra ni redeclarar recorte o frescura por otro
camino. Un solo archivo estático, sin JavaScript y sin red: el
estilo va incrustado, las imágenes de gráfico incrustadas como datos
y ningún enlace a ninguna parte. Se abre en cualquier navegador sin
ETLMaster y con la red cortada, porque no ejecuta nada ni llama a
casa.

Todo texto de datos, título o foto se escapa como texto HTML: un
valor con ``<script>`` en los datos es texto visible e inerte, nunca
código, y un valor con forma de URL sale como texto escapado, nunca
como enlace. Las rutas del equipo se omiten declaradas y la
procedencia ya llega sin URLs desde la foto. Los gráficos llegan
como imagen PNG del cliente en claro y se incrustan re-codificados
desde sus píxeles validados: solo píxeles, sin metadatos ni
contenido ajeno disfrazado. Título, resumen, leyenda y cifras
exactas los escribe este módulo desde la foto; sin imagen válida la
pieza entra con su leyenda exacta y la declaración de que va sin
imagen: nunca hueco mudo.

El detalle va como tabla de la muestra de la foto con su total del
recorte, el total real de la salida, las filas que el recorte deja
fuera y la suma de la medida declarados: la muestra no finge ser el
todo.
"""

from .exportacion import (
    banda_cifras_grupo,
    foto_sin_valores_personales_ocultos,
    piezas_una_pasada,
)
from .exportacion_html_conclusion import (
    _ESTILO,
    _ancho_pieza,
    _conclusion_grafico,
    _desplegable_tabla,
    _e,
    _geometria_piezas,
    _grupos_mapa,
    _imagen_incrustada,
    _leyenda_grafico,
    _nivel_visto_mapa,
    _parrafos,
    _tabla_html,
    _titulo_pieza,
)
from .exportacion_pdf import _numero, _resumen_dispersion, _valor_celda


def _pieza_html(foto: dict, pieza: dict,
                imagenes: dict[str, bytes],
                descartadas: set[str],
                estilo_grid: str = "") -> str:
    datos = pieza.get("datos") or {}
    tipo = pieza.get("tipo")
    titulo = _titulo_pieza(pieza)
    clases = ["pieza"]
    # La pieza es H2 tras el H1 del documento; antes era
    # H3 y la jerarquía saltaba un nivel (1.3.1/2.4.6).
    cuerpo: list[str] = [f"<h2>{_e(titulo)}</h2>"]
    if pieza.get("aviso_en_su_hueco"):
        clases.append("rota")
        cuerpo.append(
            f'<p class="negrita">Aviso: '
            f'{_e(pieza["aviso_en_su_hueco"])}</p>')
    elif tipo == "flujo" or datos.get("bandas") is not None:
        # Mapa de flujo congelado con la cifra exacta en
        # palabra en cada nodo y cada banda, mismo formato que
        # en pantalla; sin JavaScript ni refresco en el archivo.
        etiquetas = {}
        for lado, palabra in (("origen", "Sale de"), ("destino", "Llega a")):
            nodos = [n for n in datos.get("nodos") or []
                     if n.get("lado") == lado]
            for nodo in nodos:
                etiquetas[nodo.get("id")] = nodo.get("etiqueta")
            if nodos:
                cuerpo.append(_parrafos(
                    palabra + " " + str(
                        datos.get("columna_origen" if lado == "origen"
                                  else "columna_destino") or "") + ": "
                    + " · ".join(
                        f"{n.get('etiqueta')}: {n.get('valor_formateado')}"
                        for n in nodos)))
        for banda in datos.get("bandas") or []:
            cuerpo.append(_parrafos(
                f"{etiquetas.get(banda.get('origen'), banda.get('origen'))} "
                f"a {etiquetas.get(banda.get('destino'), banda.get('destino'))}: "
                f"{banda.get('valor_formateado')}"))
    elif tipo == "indicador" or datos.get("valor") is not None:
        cifra = pieza.get("cifra") or {}
        valor = cifra.get("valor_formateado") or datos.get(
            "valor_formateado")
        if valor is None and datos.get("valor") is not None:
            valor = _numero(datos["valor"], datos.get("decimales") or 0)
        etiqueta = None
        if valor is None and banda_cifras_grupo(pieza):
            # Cifra por grupos enviada: banda de tarjetas
            # como en pantalla, etiqueta arriba y cifra grande
            # debajo por grupo; sin cifra única inventada ni
            # total añadido.
            contexto, tarjetas = banda_cifras_grupo(pieza)
            if contexto:
                cuerpo.append(_parrafos(contexto, "suave"))
            cuerpo.append(
                '<div class="banda-cifras">'
                + "".join(
                    '<div class="tarjeta-cifra">'
                    f'<span class="etiqueta">{_e(etiqueta)}</span>'
                    '<span class="cifra-grupo">'
                    + _e(_valor_celda(
                        cifra_grupo,
                        "moneda" if formato == "moneda" else "numero")
                        + (" €" if formato == "moneda" else
                           " %" if formato == "porcentaje" else ""))
                    + "</span></div>"
                    for etiqueta, cifra_grupo, formato in tarjetas)
                + "</div>")
        else:
            # Etiqueta arriba de la cifra, como en la banda
            # de pantalla: primero qué mide, luego cuánto.
            etiqueta = cifra.get("etiqueta") or datos.get(
                "etiqueta")
            if etiqueta:
                cuerpo.append(_parrafos(etiqueta, "suave"))
            cuerpo.append(
                f'<p class="cifra">{_e(valor if valor is not None else "Sin cifra")}</p>')
            etiqueta = None
        if etiqueta:
            cuerpo.append(_parrafos(etiqueta, "suave"))
        comparacion = cifra.get("comparacion") or datos.get("comparacion")
        if comparacion:
            texto = comparacion.get("variacion_formateada") or ""
            if comparacion.get("etiqueta"):
                texto += " " + comparacion["etiqueta"]
            if comparacion.get("valor_anterior") is not None:
                anterior = _numero(
                    comparacion["valor_anterior"],
                    cifra.get("decimales") or datos.get("decimales") or 0)
                if (cifra.get("moneda") or datos.get("moneda")) == "EUR":
                    anterior += " €"
                texto += f" (antes: {anterior})"
            if texto.strip():
                cuerpo.append(_parrafos(texto.strip(), "suave"))
        semaforo = datos.get("semaforo")
        if semaforo:
            nivel = str(semaforo.get("nivel") or "")
            palabra = {"verde": "Verde", "ambar": "Ámbar",
                       "rojo": "Rojo"}.get(nivel, nivel)
            clase = f"semaforo-{nivel}" if nivel in (
                "verde", "ambar", "rojo") else "negrita"
            cuerpo.append(
                f'<p class="{clase}">Semáforo: {_e(palabra)}</p>')
        if datos.get("resumen"):
            cuerpo.append(_parrafos(datos["resumen"], "suave"))
    elif tipo == "grafico" or datos.get("puntos") is not None:
        conclusion = _conclusion_grafico(pieza, datos)
        incrustada = _imagen_incrustada(imagenes.get(pieza["id"]))
        if incrustada:
            # El alt lleva la conclusión, no «Gráfico
            # «título»» a secas; y la conclusión va también como
            # texto visible bajo la imagen, como en el lienzo.
            cuerpo.append(
                f'<img class="grafico" src="{incrustada}" '
                f'alt="Gráfico «{_e(titulo)}». {_e(conclusion)}">')
        cuerpo.append(_parrafos(conclusion))
        resumen = (datos.get("extras") or {}).get("resumen_corto") \
            or datos.get("resumen")
        if resumen and resumen.strip() != conclusion:
            cuerpo.append(_parrafos(resumen, "suave"))
        # Durante un cruce, el resumen declara qué reparto
        # describe. En el archivo el cruce filtra también a su
        # pieza origen; solo una pieza manual/de banco,
        # que no se recalcula, sale completa y se declara.
        cruce = ((foto.get("contexto") or {}).get("interaccion")
                 or {}).get("cruce")
        if cruce:
            que_cruce = (
                "«" + str(cruce.get("columna") or "").replace(
                    "_", " ") + " = "
                + str(cruce.get("etiqueta")
                      or cruce.get("valor")) + "»")
            es_manual_completo = (
                "receta" in pieza
                and not (pieza.get("receta") or {}).get("rol")
                and datos.get("tipo_grafico") != "mapa")
            cuerpo.append(_parrafos(
                "Este reparto es el completo, sin aplicar el "
                "cruce puesto (" + que_cruce + "): es una pieza "
                "manual o de banco y el recorte no la recorta."
                if es_manual_completo else
                "Este reparto ya va filtrado por el cruce puesto ("
                + que_cruce + ").", "suave"))
        grupos_mapa = (_grupos_mapa(pieza, datos)
                       if datos.get("tipo_grafico") == "mapa"
                       else None)
        if grupos_mapa:
            nivel_mapa, _singular, filas_mapa, no_rec = grupos_mapa
            medida_mapa = datos.get("columna_y") or "Valor"
            visto_mapa = _nivel_visto_mapa(datos)
            ambito_mapa = (
                f" de {visto_mapa['comunidad_nombre']}"
                if nivel_mapa == "Provincia"
                and visto_mapa.get("comunidad_nombre")
                else f" de {visto_mapa['provincia_nombre']}"
                if nivel_mapa == "Municipio"
                and visto_mapa.get("provincia_nombre") else "")
            cuerpo.append(_desplegable_tabla(
                "tabla exacta de este gráfico",
                _tabla_html(
                    [nivel_mapa, medida_mapa],
                    [{nivel_mapa: nombre, medida_mapa: valor}
                     for nombre, valor in filas_mapa + no_rec],
                    titulo="Leyenda con valores exactos por "
                           + {"Comunidad": "comunidades",
                              "Provincia": "provincias",
                              "Municipio": "municipios"}[nivel_mapa]
                           + ambito_mapa
                           + ", al nivel que se miraba al exportar")))
        elif (tabla := datos.get("tabla_exacta") or {}) and \
                (columnas := [c.get("nombre")
                              for c in tabla.get("columnas") or []]) \
                and tabla.get("filas"):
            combinaciones = (datos.get("extras") or {}).get(
                "combinaciones") or {}
            dispersion = (datos.get("extras") or {}).get(
                "dispersion") or {}
            # La leyenda de dispersión
            # trae los puntos enseñados y declara la muestra con
            # las filas reales, como la tabla exacta de la app.
            if dispersion.get("muestra"):
                titulo_leyenda = (
                    "Leyenda con valores exactos: muestra "
                    "repartida de "
                    f"{_numero(dispersion['ensenados'])} de "
                    f"{_numero(dispersion['filas'])} filas con las "
                    "dos cifras; rangos, medias y sumas por valor "
                    f"miran las {_numero(dispersion['filas'])} "
                    "filas enteras del recorte")
            # La foto acota listas: si la leyenda trae menos
            # filas que combinaciones reales, el corte se
            # declara con el total verdadero, venga del corte
            # de tabla o del acotado de la foto.
            elif combinaciones.get("total") and \
                    len(tabla["filas"]) < combinaciones["total"]:
                titulo_leyenda = (
                    "Leyenda con valores exactos: se enseñan las "
                    f"primeras {_numero(len(tabla['filas']))} "
                    f"de {_numero(combinaciones['total'])} "
                    "combinaciones; el resto se ve exportando los "
                    "datos del detalle filtrado desde «Exportar» "
                    "en la aplicación")
            elif combinaciones.get("ensenadas", 0) < \
                    combinaciones.get("total", 0):
                titulo_leyenda = (
                    "Leyenda con valores exactos: todas las "
                    f"{_numero(combinaciones['total'])} "
                    "combinaciones; el gráfico enseña "
                    f"{_numero(combinaciones['ensenadas'])} de "
                    f"{_numero(combinaciones['total'])}")
            else:
                titulo_leyenda = "Leyenda con valores exactos"
            resumen_disp = _resumen_dispersion(pieza)
            if resumen_disp is not None:
                cuerpo.append(_desplegable_tabla(
                    "tabla exacta de este gráfico",
                    '<p class="negrita">' + _e(titulo_leyenda)
                    + ':</p><ul class="leyenda">'
                    + "".join(f"<li>{_e(linea)}</li>"
                              for linea in resumen_disp)
                    + "</ul>"))
            else:
                cuerpo.append(_desplegable_tabla(
                    "tabla exacta de este gráfico",
                    _tabla_html(
                        columnas, tabla["filas"],
                        titulo=titulo_leyenda)))
        else:
            # La tabla exacta del gráfico enviado va
            # desplegable con todas sus filas y sus cuentas
            # dichas: de una pasada se enseñan todos los grupos,
            # sin recorte a 5, igual que en pantalla.
            puntos = [p for p in datos.get("puntos") or []
                      if isinstance(p, dict)]
            if puntos:
                es_tarta = datos.get("tipo_grafico") in (
                    "tarta", "rosquilla")
                cuerpo.append(_parrafos(
                    f"{_numero(len(puntos))} de "
                    f"{_numero(len(puntos))} "
                    + ("porciones con etiqueta"
                       if es_tarta else "grupos visibles")
                    + " · sin recorte.",
                    "suave"))
                etiqueta = str(
                    datos.get("columna_etiqueta")
                    or datos.get("columna_x") or "Grupo")
                medida = str(
                    datos.get("columna_valor")
                    or datos.get("columna_y") or "Valor")
                formato_y = (datos.get("extras") or {}).get(
                    "formato_y") or datos.get("formato")
                con_serie = any(p.get("serie") for p in puntos)
                con_porcentaje = any(
                    isinstance((p.get("extras") or {}).get(
                        "porcentaje"), int | float)
                    for p in puntos)
                columnas_puntos = [etiqueta] + (
                    ["Serie"] if con_serie else []) + [medida] + (
                    ["Porcentaje"] if con_porcentaje else [])
                filas_puntos = []
                for punto in puntos:
                    fila = {etiqueta: punto.get("x"),
                            medida: punto.get("y")}
                    if con_serie:
                        fila["Serie"] = punto.get("serie")
                    if con_porcentaje:
                        fila["Porcentaje"] = (
                            punto.get("extras") or {}).get(
                                "porcentaje")
                    filas_puntos.append(fila)
                cuerpo.append(_desplegable_tabla(
                    "tabla exacta de este gráfico",
                    _tabla_html(
                        columnas_puntos, filas_puntos,
                        tipos={medida: formato_y or "",
                               "Porcentaje": "porcentaje"},
                        titulo="Leyenda con valores exactos: "
                               f"{_numero(len(puntos))} de "
                               f"{_numero(len(puntos))} "
                               f"{'fila' if len(puntos) == 1 else 'filas'}, "
                               "sin fila añadida")))
            else:
                leyenda = _leyenda_grafico(pieza)
                if leyenda:
                    cuerpo.append(_desplegable_tabla(
                        "tabla exacta de este gráfico",
                        '<p class="negrita">Leyenda con '
                        'valores:</p><ul class="leyenda">'
                        + "".join(f"<li>{_e(linea)}</li>"
                                  for linea in leyenda)
                        + "</ul>"))
        if not incrustada:
            if pieza["id"] in descartadas or imagenes.get(pieza["id"]):
                cuerpo.append(_parrafos(
                    "La imagen de este gráfico no se ha podido "
                    "incrustar (no era una imagen válida o la pieza "
                    "agrupa una columna personal oculta o en pantalla "
                    "enseña el reparto completo sin el cruce "
                    "puesto); lo que viaja de esta pieza va escrito en "
                    "la leyenda.", "suave"))
            else:
                cuerpo.append(_parrafos(
                    "Sin imagen de este gráfico en el documento; "
                    "van sus cifras exactas en la leyenda.", "suave"))
    elif tipo == "alerta" or datos.get("mensaje"):
        nivel = str(datos.get("nivel") or "ambar")
        if nivel in ("verde", "ambar", "rojo"):
            clases.append(f"alerta-{nivel}")
        palabra = {"verde": "Verde", "ambar": "Ámbar",
                   "rojo": "Rojo"}.get(nivel, nivel)
        clase = f"semaforo-{nivel}" if nivel in (
            "verde", "ambar", "rojo") else "negrita"
        cuerpo.append(
            f'<p class="{clase}">{_e(palabra)} · '
            f'{_e(datos.get("mensaje") or "")}</p>')
        if datos.get("detalle"):
            cuerpo.append(_parrafos(datos["detalle"]))
        if datos.get("valor") is not None:
            texto = f"Valor: {_valor_celda(datos['valor'])}"
            if datos.get("umbral") is not None:
                texto += f" · Umbral: {_valor_celda(datos['umbral'])}"
            cuerpo.append(_parrafos(texto, "suave"))
    elif tipo == "texto" or datos.get("texto"):
        cuerpo.append(_parrafos(datos.get("texto") or ""))
    elif tipo == "tabla" or datos.get("filas") is not None:
        if datos.get("resumen"):
            cuerpo.append(_parrafos(datos["resumen"], "suave"))
        detalle = foto.get("detalle") or {}
        if detalle.get("pieza_id") == pieza["id"] \
                and detalle.get("declaracion"):
            cuerpo.append(_parrafos(detalle["declaracion"]))
            if detalle.get("suma_medida") is not None and not detalle.get("tabla_exacta"):
                # Sin total añadido en tabla exacta
                medida = detalle.get("medida_llana") or detalle.get(
                    "medida") or "la medida"
                suma = _numero(
                    detalle["suma_medida"],
                    0 if float(detalle["suma_medida"]).is_integer()
                    else 2)
                if detalle.get("formato") == "moneda":
                    suma += " €"
                cuerpo.append(
                    f'<p class="negrita">Suma de {_e(medida)} sobre '
                    f'todas las filas filtradas: {_e(suma)}.</p>')
            cuerpo.append(_parrafos(
                "Las filas de la muestra van en la tabla "
                "«Detalle del recorte» de este documento.", "suave"))
        else:
            columnas_datos = datos.get("columnas") or []
            columnas = [c.get("nombre") for c in columnas_datos]
            tipos = {c.get("nombre"): c.get("tipo")
                     for c in columnas_datos}
            if datos.get("formato") == "moneda" \
                    and datos.get("columna_valor"):
                tipos[datos["columna_valor"]] = "moneda"
            filas = datos.get("filas") or []
            if filas and columnas:
                cuerpo.append(_tabla_html(columnas, filas, tipos))
            elif not filas:
                cuerpo.append(_parrafos(
                    "Sin filas que enseñar.", "suave"))
    elif tipo == "filtro":
        cuerpo.append(_parrafos(
            datos.get("texto") or datos.get("resumen")
            or "Filtro puesto en la vista."))
    else:
        cuerpo.append(_parrafos(
            datos.get("resumen") or datos.get("texto")
            or "Pieza sin cifra única que congelar; su procedencia "
               "va en el pie de este documento."))
    if pieza.get("declaracion"):
        cuerpo.append(_parrafos(pieza["declaracion"], "suave"))
    alcance = foto.get("alcance") or {}
    if alcance.get("tipo_panel") != "arranque" \
            and pieza.get("procedencia"):
        cuerpo.append(_parrafos(
            "Procedencia: " + str(pieza["procedencia"]), "suave"))
    return (f'<section class="{" ".join(clases)}" '
            f'style="{estilo_grid or f"grid-column:span {_ancho_pieza(pieza)}"}">'
            + "".join(cuerpo) + "</section>")


def _detalle_html(foto: dict) -> str:
    detalle = foto.get("detalle") or {}
    if not detalle.get("declaracion") \
            and not detalle.get("filas"):
        return ""
    partes = ["<h3>Detalle del recorte</h3>"]
    if detalle.get("titulo"):
        partes.append(f'<p class="negrita">{_e(detalle["titulo"])}</p>')
    if detalle.get("declaracion"):
        partes.append(_parrafos(detalle["declaracion"]))
    if detalle.get("suma_medida") is not None and not detalle.get("tabla_exacta"):
        # Sin total añadido en tabla exacta
        medida = detalle.get("medida_llana") or detalle.get(
            "medida") or "la medida"
        suma = _numero(detalle["suma_medida"],
                       0 if float(detalle["suma_medida"]).is_integer()
                       else 2)
        if detalle.get("formato") == "moneda":
            suma += " €"
        if detalle.get("completo") is False:
            partes.append(
                f'<p class="negrita">Suma de {_e(medida)} sobre la '
                f'muestra filtrada guardada: {_e(suma)}. No es la '
                'suma del recorte entero.</p>')
        else:
            partes.append(
                f'<p class="negrita">Suma de {_e(medida)} sobre '
                f'todas las filas filtradas: {_e(suma)}.</p>')
    columnas_datos = detalle.get("columnas") or []
    columnas = [c.get("nombre") for c in columnas_datos]
    tipos = {c.get("nombre"): c.get("tipo") for c in columnas_datos}
    if detalle.get("tabla_exacta") \
            and detalle.get("formato") == "moneda" \
            and detalle.get("medida"):
        tipos[detalle["medida"]] = "moneda"
    if columnas and detalle.get("filas"):
        partes.append(_tabla_html(
            columnas, detalle["filas"], tipos,
            titulo="Filas de la muestra declarada"))
    elif columnas:
        partes.append(_parrafos(
            "La muestra no lleva filas que enseñar.", "suave"))
    return "<section>" + "".join(partes) + "</section>"


def _comparacion_html(foto: dict) -> str:
    comparacion = foto.get("comparacion_foto")
    if not comparacion:
        return ""
    partes = ["<h3>Comparación contra la foto histórica</h3>"]
    if comparacion.get("declaracion"):
        partes.append(_parrafos(comparacion["declaracion"]))
    partes.append(_parrafos(
        "Recorte de hoy: "
        + " · ".join(comparacion.get("recorte_vivo") or []), "suave"))
    partes.append(_parrafos(
        "Recorte de la foto: "
        + " · ".join(comparacion.get("recorte_foto") or []), "suave"))
    filas = []
    for fila in comparacion.get("filas") or []:
        hoy = (fila.get("hoy") or {}).get("cifra") or {}
        foto_cifra = (fila.get("foto") or {}).get("cifra") or {}
        diferencia = (fila.get("diferencia") or {}).get("texto")
        filas.append({
            "Pieza": fila.get("titulo") or "",
            "Hoy": hoy.get("valor_formateado") or "Sin cifra única",
            "Foto histórica": foto_cifra.get("valor_formateado")
            or "Sin cifra única",
            "Diferencia": diferencia or fila.get("declaracion")
            or "No se resta",
        })
    if filas:
        partes.append(_tabla_html(
            ["Pieza", "Hoy", "Foto histórica", "Diferencia"], filas))
    return "<section>" + "".join(partes) + "</section>"


def _pie_html(foto: dict, geometria_fiel: bool = True) -> str:
    """Una sola nota al pie, entera y veraz.

    Foto fechada y «no se actualiza sola», procedencia completa
    por salida (archivo tal cual llegó, cuándo llegó, quién lo
    trajo o «no consta en este equipo», cuándo se ejecutó),
    recorte puesto, personales y límites sin perder nada del
    pie anterior, «solo viaja lo que se enseñaba» sin afirmar
    «nada falta» sobre lo acotado, fijo en claro y nadie se
    conecta al programa. Sin frescura/calidad como pieza ni
    banda: su declaración fechada vive aquí, en llano.
    """
    proyecto = (foto.get("proyecto") or {}).get("nombre") or ""
    panel = (foto.get("panel") or {}).get("nombre") or ""
    partes = ["<h2>Nota al pie: foto congelada</h2>"]
    partes.append(_parrafos(
        f"Esto es una foto del Dashboard tomada el "
        + str(foto.get("exportada_texto") or "").replace(
            "(hora de Madrid)",
            f"({foto.get('zona') or 'Europe/Madrid'})")
        + ". "
        "No se actualiza sola: si los datos cambian después, "
        "aquí seguirán los de este momento. Documento "
        "congelado: no cambia aunque los datos cambien "
        "después. Siempre en claro, abra quien abra, aunque "
        "su sistema esté en oscuro; al imprimir sale en claro "
        "y como se ve (una tabla plegada imprime plegada)."))
    origen = " · ".join(parte for parte in (
        f"Sale de «{proyecto}»" if proyecto else "",
        f"panel «{panel}»" if panel else "",
    ) if parte)
    if origen:
        partes.append(_parrafos(origen + "."))
    alcance = foto.get("alcance") or {}
    if alcance.get("declaracion"):
        partes.append(_parrafos(alcance["declaracion"]))
    partes.append(_parrafos(
        "Solo viaja lo que se enseñaba en el Dashboard: no "
        "falta ninguna pieza y no lleva controles de edición "
        "ni de actualización. Lo que va acotado (listas "
        "de un gráfico, muestra de detalle, lista acotada o "
        "imagen descartada) se declara en su sitio con sus "
        "cuentas; esta nota no afirma que no falte nada de "
        "lo acotado."))
    if not geometria_fiel:
        partes.append(_parrafos(
            "La posición guardada de alguna pieza no cabía tal "
            "cual en la rejilla (sitio no válido o piezas que "
            "se pisaban): las piezas van en orden de rejilla "
            "con su ancho, sin pisarse, y no se ha recolocado "
            "nada en silencio."))
    contexto = foto.get("contexto") or {}
    recorte = contexto.get("recorte_declarado") or []
    if recorte:
        partes.append("<h3>Recorte puesto</h3>")
        partes.append(
            '<ul class="recorte">'
            + "".join(f"<li>{_e(linea)}</li>" for linea in recorte)
            + "</ul>")
    partes.append("<h3>Procedencia y frescura</h3>")
    salidas = foto.get("salidas") or []
    if not salidas:
        partes.append(_parrafos(
            "Panel manual o de banco: cada pieza declara su "
            "procedencia en su caja y aquí debajo."))
    for salida in salidas:
        partes.append(
            f'<p class="negrita">Salida «{_e(salida.get("salida"))}»</p>')
        if salida.get("periodo"):
            partes.append(_parrafos(
                f"Periodo de los datos: {salida['periodo']}.", "suave"))
        if salida.get("frescura"):
            partes.append(_parrafos(f"Frescura: {salida['frescura']}"))
        if salida.get("ejecutado_texto"):
            partes.append(_parrafos(
                f"Se ejecutó el {salida['ejecutado_texto']}."))
        elif salida.get("estado_codigo") == "sin_ejecutar":
            partes.append(
                '<p class="negrita">Sin ejecutar: no hay cifras de '
                'hoy de esta salida.</p>')
        fuentes = salida.get("fuentes") or []
        if fuentes:
            lineas = []
            for fuente in fuentes:
                texto = f"Fuente «{fuente.get('nombre')}»"
                if fuente.get("de_donde"):
                    texto += f" ({fuente['de_donde']})"
                texto += ", tal cual llegó"
                if fuente.get("sin_cargar"):
                    texto += ": aún sin cargar."
                elif fuente.get("llegada_texto"):
                    texto += f": llegó el {fuente['llegada_texto']}."
                else:
                    texto += "."
                quien = str(fuente.get("traido_por") or "").strip()
                texto += (f" Traído por {quien}." if quien else
                          " Quién lo trajo no consta en este equipo.")
                if fuente.get("tarde"):
                    texto += " Llega tarde."
                if fuente.get("num_filas") is not None:
                    texto += f" {_numero(fuente['num_filas'])} filas."
                lineas.append(f"<li>{_e(texto)}</li>")
            partes.append("<ul>" + "".join(lineas) + "</ul>")
        for aviso in salida.get("avisos") or []:
            partes.append(
                f'<p class="semaforo-ambar">Aviso: {_e(aviso)}</p>')
        if salida.get("procedencia"):
            partes.append(_parrafos(salida["procedencia"], "suave"))
    # Procedencia por pieza, agrupando las idénticas (las de
    # arranque comparten la de su salida): entera una vez con las
    # piezas que la comparten, no repetida por cada tarjeta.
    por_procedencia: dict[str, list[str]] = {}
    for pieza in foto.get("piezas") or []:
        if pieza.get("procedencia"):
            por_procedencia.setdefault(
                pieza["procedencia"], []).append(_titulo_pieza(pieza))
    for procedencia, titulos in por_procedencia.items():
        partes.append(_parrafos(
            " · ".join(titulos) + ": " + procedencia, "suave"))
    if foto.get("avisos_datos"):
        partes.append("<h3>Avisos de datos al exportar</h3>")
        for aviso in foto["avisos_datos"]:
            partes.append(
                f'<p class="semaforo-ambar">{_e(aviso)}</p>')
        partes.append(_parrafos(
            "Se exportó confirmando estos avisos; el documento "
            "los lleva impresos."))
    personales = foto.get("personales") or {}
    partes.append("<h3>Datos personales</h3>")
    if personales.get("incluidas"):
        partes.append(_parrafos(
            "Datos personales incluidos porque se pidió "
            "expresamente: "
            + ", ".join(personales["incluidas"])
            + ". Quien reciba este archivo los verá.", "negrita"))
    elif personales.get("ocultadas"):
        partes.append(_parrafos(
            "Personales ocultados: "
            + ", ".join(personales["ocultadas"])
            + ". Sus valores no viajan en este documento."))
    if personales.get("declaracion"):
        clase = "negrita" if personales.get("incluidas") else ""
        partes.append(_parrafos(personales["declaracion"], clase))
    if personales.get("criterio"):
        partes.append(_parrafos(personales["criterio"], "suave"))
    limites = foto.get("limites") or {}
    if limites.get("declaracion"):
        partes.append("<h3>Límites declarados</h3>")
        partes.append(_parrafos(limites["declaracion"], "suave"))
    partes.append(_parrafos(
        "Archivo local congelado, nivel 1: se abre en el "
        "navegador de quien lo recibe sin ETLMaster y sin red, "
        "y nadie se conecta a tu programa ni a un enlace "
        "servidor para verlo."))
    if foto.get("declaracion_archivo_local"):
        partes.append(_parrafos(
            foto["declaracion_archivo_local"], "suave"))
    return "<footer>" + "".join(partes) + "</footer>"


def escribir_html_panel(
    foto: dict,
    titulo: str,
    imagenes_png: dict[str, bytes] | None = None,
    imagenes_descartadas: set[str] | None = None,
) -> bytes:
    """HTML congelado autónomo desde la foto (bytes UTF-8).

    Sin JavaScript, sin red y sin enlaces: estilo incrustado,
    imágenes de gráfico incrustadas re-codificadas desde píxeles
    validados y todo texto escapado. Las cifras salen de la foto,
    nunca de la imagen.: arriba solo título, subtítulo
    llano y las piezas en su composición; la declaración entera
    va en la nota al pie, salvo la advertencia corta de datos
    viejos confirmados o personales incluidos, que no baja.
    """
    # Red: ninguna pieza enseña valores de una personal oculta,
    # venga la foto del camino que venga.
    foto = foto_sin_valores_personales_ocultos(foto)
    imagenes = imagenes_png or {}
    descartadas = imagenes_descartadas or set()
    proyecto = (foto.get("proyecto") or {}).get("nombre") or ""
    panel = (foto.get("panel") or {}).get("nombre") or ""
    personales = foto.get("personales") or {}
    cabecera = [f"<h1>{_e(titulo)}</h1>"]
    subtitulo = " · ".join(parte for parte in (
        proyecto if proyecto and proyecto != titulo else "",
        panel if panel and panel != titulo and panel != proyecto
        else "",
        "Dashboard · resultado final",
    ) if parte)
    cabecera.append(f'<p class="meta">{_e(subtitulo)}</p>')
    if foto.get("avisos_datos"):
        cabecera.append(
            '<div class="aviso"><p>Antes de leer, ten en '
            'cuenta:</p><ul>'
            + "".join(f"<li>{_e(aviso)}</li>"
                      for aviso in foto["avisos_datos"])
            + "</ul><p>Se exportó confirmando estos avisos; van "
              "impresos también en la nota al pie.</p></div>")
    if personales.get("incluidas"):
        cabecera.append(
            '<div class="aviso"><p>Datos personales incluidos '
            'porque se pidió expresamente: '
            + _e(", ".join(personales["incluidas"]))
            + ". Quien reciba este archivo los verá.</p></div>")
    # «De una pasada», como en pantalla: banda de
    # cifras, gráficos enteros debajo y el resto después,
    # sin depender de la posición guardada.
    ordenadas, geometria_fiel = _geometria_piezas(
        piezas_una_pasada(foto.get("piezas") or []))
    piezas = "".join(
        _pieza_html(foto, pieza, imagenes, descartadas, estilo)
        for pieza, estilo in ordenadas)
    anexo = _detalle_html(foto) + _comparacion_html(foto)
    if anexo:
        anexo = (
            '<section class="anexo"><h2>Anexo declarado</h2>'
            '<p class="suave">Esto no estaba en el Dashboard '
            'como pieza: viaja como anexo de la foto, tras las '
            'piezas.</p>' + anexo + "</section>")
    documento = (
        "<!DOCTYPE html>\n"
        '<html lang="es">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, '
        'initial-scale=1">\n'
        '<meta name="color-scheme" content="light">\n'
        f"<title>{_e(titulo)}</title>\n"
        f"<style>\n{_ESTILO}\n</style>\n</head>\n<body>\n"
        '<main class="documento">\n'
        + "".join(cabecera)
        + f'\n<div class="rejilla">{piezas}</div>\n'
        + anexo
        + _pie_html(foto, geometria_fiel)
        + "\n</main>\n</body>\n</html>\n")
    return documento.encode("utf-8")


__all__ = [
    "escribir_html_panel",
]
