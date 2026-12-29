"""Conclusión y ayudas del HTML congelado del panel.

Estilo incrustado, escape de texto, leyendas, tablas exactas,
geometría de piezas y la conclusión en llano de cada gráfico, que
escribe el servidor desde la foto sin recalcular cifras.
"""

import base64
import html
import struct
import zlib
from typing import Any

from .exportacion import sin_rutas
from .exportacion_pdf import _numero, _resumen_dispersion, _valor_celda, decodificar_png

# Estilo fijo del documento: ningún dato entra aquí. Fondo papel
# claro y tinta oscura siempre,
# pila de fuentes del sistema (sin fuentes web: sin red), rejilla
# de 12 como el panel y una columna en móvil estrecho, tablas que
# desplazan dentro de su caja y estilo de impresión legible.
_ESTILO = """
:root{color-scheme:light}
html{color-scheme:light}
*{box-sizing:border-box}
body{margin:0;background:#fbfbf9;color:#1c2b33;
font-family:system-ui,-apple-system,"Segoe UI",Roboto,
"Helvetica Neue",Arial,sans-serif;line-height:1.45}
.documento{max-width:1180px;margin:0 auto;padding:28px 22px 36px}
h1{font-size:1.7rem;line-height:1.2;margin:.1rem 0 .4rem;
overflow-wrap:anywhere}
h2{font-size:1.15rem;margin:1.6rem 0 .5rem;color:#0d5c63}
h3{font-size:1rem;margin:.1rem 0 .45rem;color:#0d5c63;
overflow-wrap:anywhere}
p{margin:.35rem 0;overflow-wrap:anywhere}
.meta{color:#54676e}
.recorte{margin:.4rem 0 .2rem;padding-left:1.2rem}
.aviso{background:#fff4d6;border:2px solid #b45309;
border-radius:10px;padding:10px 14px;margin:14px 0}
.aviso p{font-weight:600}
.rejilla{display:grid;grid-template-columns:repeat(12,1fr);
gap:14px;margin-top:18px}
.pieza{background:#fff;border:1.5px solid #cfdadd;
border-radius:12px;padding:14px 16px;min-width:0}
.pieza.rota{background:#fff4d6;border-color:#b45309}
.pieza.alerta-verde{border-color:#1d7a3a}
.pieza.alerta-ambar{background:#fff8e6;border-color:#b45309}
.pieza.alerta-rojo{background:#fdf0ef;border-color:#b3261e}
.cifra{font-size:2.1rem;font-weight:700;line-height:1.15;
overflow-wrap:anywhere}
.suave{color:#54676e}
.negrita{font-weight:700}
.semaforo-verde{color:#1d7a3a;font-weight:700}
.semaforo-ambar{color:#92400e;font-weight:700}
.semaforo-rojo{color:#b3261e;font-weight:700}
img.grafico{display:block;max-width:100%;height:auto;
background:#fff;margin:.3rem auto}
.leyenda{margin:.4rem 0;padding-left:1.2rem}
.banda-cifras{display:grid;gap:12px;margin:.5rem 0 .2rem;
grid-template-columns:repeat(auto-fit,minmax(150px,1fr))}
.tarjeta-cifra{border:1.5px solid #cfdadd;border-radius:10px;
padding:10px 14px;background:#fbfbf9;min-width:0}
.tarjeta-cifra .etiqueta{display:block;color:#54676e;
font-size:.92rem;overflow-wrap:anywhere}
.tarjeta-cifra .cifra-grupo{display:block;font-size:1.9rem;
font-weight:700;line-height:1.15;overflow-wrap:anywhere}
.tabla-caja{overflow-x:auto;margin:.5rem 0}
table{border-collapse:collapse;min-width:100%;
font-size:.93rem}
th,td{border:1px solid #cfdadd;padding:5px 9px;text-align:left;
vertical-align:top;overflow-wrap:anywhere}
th{background:#eef4f4}
caption{text-align:left;font-weight:700;padding:.3rem 0}
details.tabla-exacta{margin:.55rem 0 .2rem;
border:1.5px solid #cfdadd;border-radius:10px;padding:0 12px;
background:#fff}
details.tabla-exacta summary{display:flex;align-items:center;
gap:.45rem;min-height:48px;cursor:pointer;font-weight:700;
color:#0d5c63;list-style:none;padding:.35rem 0}
details.tabla-exacta summary::-webkit-details-marker{display:none}
details.tabla-exacta summary .chevron{flex:0 0 auto;
display:inline-block;transition:transform .15s ease}
details.tabla-exacta summary .chevron::before{content:"\\25B8"}
details.tabla-exacta[open] summary .chevron{transform:rotate(90deg)}
details.tabla-exacta summary .ocultar{display:none}
details.tabla-exacta[open] summary .ocultar{display:inline}
details.tabla-exacta[open] summary .ver{display:none}
details.tabla-exacta summary:focus-visible{outline:3px solid #007A8C;
outline-offset:2px;border-radius:6px;box-shadow:0 0 0 2px #fff}
details.tabla-exacta .tabla-caja{margin:.2rem 0 .6rem}
.anexo{border-top:2px dashed #cfdadd;margin-top:28px;
padding-top:6px}
footer{border-top:2px solid #cfdadd;margin-top:28px;
padding-top:14px}
footer h2{margin-top:.2rem}
footer h3{margin-top:1rem}
ul{margin:.35rem 0;padding-left:1.2rem}
@media (max-width:720px){
.documento{padding:18px 12px 28px}
.rejilla{grid-template-columns:1fr}
.pieza{grid-column:1/-1 !important;grid-row:auto !important}
h1{font-size:1.4rem}
.cifra{font-size:1.8rem}
.tarjeta-cifra .cifra-grupo{font-size:1.55rem}
}
@media print{
body{background:#fff}
.documento{max-width:none;padding:0}
.pieza,.aviso{break-inside:avoid}
.tabla-caja{overflow:visible}
table{font-size:.85rem}
footer{break-inside:auto}
}
@page{size:A4 landscape;margin:14mm}
""".strip()


def _e(valor: Any) -> str:
    """Texto de datos listo para HTML: escapado e inerte.

    Sin rutas del equipo (declaradas omitidas, como en la foto),
    sin caracteres de control y con todo lo demás escapado:
    ``<script>`` en un dato sale como texto visible y una URL de
    los datos sale como texto escapado, nunca como enlace
    (la procedencia ya llega
    sin URLs desde la foto).
    """
    texto = str(valor if valor is not None else "")
    texto = sin_rutas(texto)
    texto = "".join(
        caracter for caracter in texto
        if caracter in "\n\t" or ord(caracter) >= 0x20
        and ord(caracter) != 0x7F)
    return html.escape(texto, quote=True)


def _parrafos(texto: Any, clase: str = "") -> str:
    """Texto entero en párrafos, sin truncar ni perder saltos."""
    atributo = f' class="{clase}"' if clase else ""
    partes = [parte.strip() for parte in str(texto or "").split("\n")]
    return "".join(
        f"<p{atributo}>{_e(parte)}</p>" for parte in partes if parte)


def _nivel_visto_mapa(datos: dict) -> dict:
    """Nivel del mapa mirado al exportar, sellado en la foto."""
    geo = (datos.get("extras") or {}).get("geo") or {}
    visto = geo.get("nivel_visto") or {}
    return visto if isinstance(visto, dict) else {}


def _titulo_pieza(pieza: dict) -> str:
    datos = pieza.get("datos") or {}
    extras = datos.get("extras") or {}
    titulo = str(extras.get("titulo_visible") or pieza.get("titulo")
                 or "Pieza")
    # El título automático dice el
    # nivel mirado, como en la app; uno manual se respeta.
    nivel = _nivel_visto_mapa(datos).get("nivel")
    plural = {"comunidad": "comunidades", "provincia": "provincias",
              "municipio": "municipios"}.get(nivel)
    if plural:
        for otro in ("comunidades", "provincias", "municipios"):
            titulo = titulo.replace(
                f"Mapa por {otro}", f"Mapa por {plural}")
    return titulo


def _grupos_mapa(pieza: dict, datos: dict):
    """Territorios agregados al nivel que dice la pieza.

    Conclusión, leyenda y tabla exacta
    del mapa van al mismo nivel (comunidades si comunidades),
    sin mezclar municipios en la tabla de comunidades. Devuelve
    (nivel, singular, [(nombre, valor o None)], no_reconocidos)
    o None si no hay territorios geo.
    """
    geo = (datos.get("extras") or {}).get("geo") or {}
    territorios = geo.get("territorios") or []
    if not territorios:
        return None
    # Manda el nivel mirado sellado
    # en la foto (con su ámbito: provincias de la comunidad
    # mirada, municipios de la provincia mirada, como la
    # app). Sin sello (fotos viejas) se infiere del título,
    # como hasta ahora.
    visto = _nivel_visto_mapa(datos)
    if visto.get("nivel") in ("comunidad", "provincia", "municipio"):
        singular = visto["nivel"]
        nivel = singular.capitalize()
        if singular == "provincia" and visto.get("comunidad_codigo"):
            territorios = [
                t for t in territorios
                if str(t.get("comunidad_codigo") or "")
                == str(visto["comunidad_codigo"])]
        elif singular == "municipio" and visto.get("provincia_codigo"):
            territorios = [
                t for t in territorios
                if str(t.get("provincia_codigo") or "")
                == str(visto["provincia_codigo"])]
        if not territorios:
            return None
    else:
        titulo_mapa = str(pieza.get("titulo") or "").casefold()
        if "provincias" in titulo_mapa:
            nivel, singular = "Provincia", "provincia"
        elif "municipios" in titulo_mapa:
            nivel, singular = "Municipio", "municipio"
        else:
            nivel, singular = "Comunidad", "comunidad"
    agregacion = geo.get("agregacion") or "suma"
    grupos: dict[str, dict] = {}
    for territorio in territorios:
        if nivel == "Comunidad":
            codigo = (territorio.get("comunidad_codigo")
                      or territorio.get("codigo"))
            nombre_grupo = (territorio.get("comunidad_nombre")
                            or territorio.get("nombre"))
        elif nivel == "Provincia":
            codigo = (territorio.get("provincia_codigo")
                      or territorio.get("codigo"))
            nombre_grupo = (territorio.get("provincia_nombre")
                            or territorio.get("nombre"))
        else:
            codigo = territorio.get("codigo")
            nombre_grupo = territorio.get("nombre")
        if not codigo or not nombre_grupo:
            continue
        grupo = grupos.setdefault(str(codigo), {
            "x": str(nombre_grupo), "valor": None, "cuantos": 0})
        valor = territorio.get("valor")
        if valor is None:
            continue
        valor = float(valor)
        cuantos = float(territorio.get("cuantos") or 0)
        if grupo["valor"] is None:
            grupo["valor"] = valor
        elif agregacion in ("media", "porcentaje"):
            peso = grupo["cuantos"]
            grupo["valor"] = (
                (grupo["valor"] * peso + valor * cuantos)
                / (peso + cuantos) if peso + cuantos else valor)
        elif agregacion == "maximo":
            grupo["valor"] = max(grupo["valor"], valor)
        elif agregacion == "minimo":
            grupo["valor"] = min(grupo["valor"], valor)
        else:
            grupo["valor"] += valor
        grupo["cuantos"] += cuantos
    filas = sorted(
        ((grupo["x"], grupo["valor"]) for grupo in grupos.values()),
        key=lambda fila: -(fila[1] or 0))
    no_reconocidos = []
    if nivel == "Comunidad":
        for n in geo.get("no_reconocidos") or []:
            no_reconocidos.append((
                f"{n.get('nombre')} (sin sitio en el mapa: "
                f"{n.get('motivo') or 'no reconocido'})",
                n.get("valor")))
    return nivel, singular, filas, no_reconocidos


def _leyenda_grafico(pieza: dict) -> list[str]:
    """Leyenda textual con valores exactos de la foto, no del píxel.

    Misma lectura que PDF/PNG, en UTF-8: los símbolos de pantalla
    se escriben tal cual escapados, sin rechazo de fuente.
    """
    resumen = _resumen_dispersion(pieza)
    if resumen is not None:
        return resumen
    datos = pieza.get("datos") or {}
    if datos.get("tipo_grafico") == "mapa":
        grupos = _grupos_mapa(pieza, datos)
        if grupos:
            _nivel, _singular, filas_mapa, no_rec = grupos
            return [f"{nombre}: {_valor_celda(valor)}"
                    for nombre, valor in filas_mapa + no_rec]
    tabla = datos.get("tabla_exacta") or {}
    filas = tabla.get("filas") or []
    columnas = [c.get("nombre") for c in tabla.get("columnas") or []]
    lineas = []
    if filas and len(columnas) >= 2:
        for fila in filas:
            if not isinstance(fila, dict):
                continue
            partes = [_valor_celda(fila.get(nombre))
                      for nombre in columnas]
            lineas.append(": ".join(p for p in partes if p != ""))
        return lineas
    formato_y = (datos.get("extras") or {}).get("formato_y")
    for punto in datos.get("puntos") or []:
        if isinstance(punto, dict):
            # La leyenda lleva la cifra exacta con su
            # formato (410,40 €, nunca 410,4 ni sin moneda).
            valor = _valor_celda(
                punto.get("y"),
                "moneda" if formato_y == "moneda" else "numero")
            if formato_y == "moneda":
                valor += " €"
            elif formato_y == "porcentaje":
                valor += " %"
            texto = f"{punto.get('x')}: {valor}"
            porcentaje = (punto.get("extras") or {}).get("porcentaje")
            if isinstance(porcentaje, int | float):
                texto += (" (" + _numero(float(porcentaje), 1)
                          + " %)")
            if punto.get("serie"):
                texto += f" ({punto['serie']})"
            lineas.append(texto)
    return lineas


def _tabla_html(columnas: list, filas: list, tipos: dict | None = None,
                titulo: str = "") -> str:
    """Tabla entera escapada, dentro de su caja desplazable."""
    tipos = tipos or {}
    nombres = [str(nombre) for nombre in columnas if nombre is not None]
    if not nombres:
        return ""
    cabecera = "".join(f"<th scope=\"col\">{_e(nombre)}</th>"
                       for nombre in nombres)
    cuerpo = []
    for fila in filas or []:
        if not isinstance(fila, dict):
            continue
        def _celda(nombre: str) -> str:
            texto = _valor_celda(
                fila.get(nombre), tipos.get(nombre, ""))
            # Dinero con su € y dos decimales, como en pantalla.
            if tipos.get(nombre) == "moneda" and texto:
                texto += " €"
            elif tipos.get(nombre) == "porcentaje" and texto:
                texto += " %"
            return texto

        celdas = "".join(
            f"<td>{_e(_celda(nombre))}</td>"
            for nombre in nombres)
        cuerpo.append(f"<tr>{celdas}</tr>")
    pie = f"<caption>{_e(titulo)}</caption>" if titulo else ""
    return (f'<div class="tabla-caja"><table>{pie}'
            f"<thead><tr>{cabecera}</tr></thead>"
            f"<tbody>{''.join(cuerpo)}</tbody></table></div>")


def _codificar_png_rgb(ancho: int, alto: int, rgb: bytes) -> bytes:
    """PNG RGB desde píxeles validados, sin metadatos de texto."""

    def trozo(clase: bytes, cuerpo: bytes) -> bytes:
        return (struct.pack(">I", len(cuerpo)) + clase + cuerpo
                + struct.pack(">I", zlib.crc32(clase + cuerpo)
                              & 0xFFFFFFFF))

    paso = ancho * 3
    crudo = b"".join(
        b"\x00" + rgb[fila * paso:(fila + 1) * paso]
        for fila in range(alto))
    return (b"\x89PNG\r\n\x1a\n"
            + trozo(b"IHDR", struct.pack(">IIBBBBB", ancho, alto,
                                         8, 2, 0, 0, 0))
            + trozo(b"IDAT", zlib.compress(crudo, 6))
            + trozo(b"IEND", b""))


def _imagen_incrustada(png_crudo: bytes | None) -> str | None:
    """Imagen del cliente como datos incrustados, o None.

    Se decodifica y se re-codifica desde los píxeles: lo que
    entra en el archivo son píxeles comprobados, nunca los bytes
    crudos del cliente (un contenido disfrazado de PNG no cuela).
    """
    if not png_crudo:
        return None
    decodificada = decodificar_png(png_crudo)
    if decodificada is None:
        return None
    ancho, alto, rgb = decodificada
    codificada = _codificar_png_rgb(ancho, alto, rgb)
    return ("data:image/png;base64,"
            + base64.b64encode(codificada).decode("ascii"))


def _ancho_pieza(pieza: dict) -> int:
    posicion = pieza.get("posicion") or {}
    try:
        ancho = int(posicion.get("ancho") or 4)
    except (TypeError, ValueError):
        ancho = 4
    return min(max(ancho, 2), 12)


def _geometria_piezas(piezas: list) -> tuple[list, bool]:
    """Orden y sitio de cada pieza en la rejilla de 12.

    Misma composición que el Dashboard: orden de lectura de la
    rejilla (fila y columna), ancho y columna de cada pieza y
    huecos donde el lienzo los tiene (las filas distintas del
    lienzo se normalizan a filas de la rejilla del archivo, sin
    filas vacías fingidas). Si alguna pieza no trae sitio
    válido o dos se pisan (definiciones viejas), no se recoloca
    en silencio: se cae a orden de rejilla con solo el ancho,
    sin solape, y la nota al pie lo declara. Devuelve
    ([(pieza, estilo_grid)], geometria_fiel).
    """
    sitios = []
    fiel = True
    for indice, pieza in enumerate(piezas):
        posicion = pieza.get("posicion") or {}
        try:
            x = int(posicion["x"])
            y = int(posicion["y"])
            ancho = int(posicion["ancho"])
            alto = int(posicion.get("alto") or 4)
        except (KeyError, TypeError, ValueError):
            fiel = False
            x = y = 0
            ancho = _ancho_pieza(pieza)
            alto = 4
        if not (0 <= x <= 11 and y >= 0 and 2 <= ancho <= 12
                and x + ancho <= 12 and 1 <= alto <= 24):
            fiel = False
        sitios.append((y, x, indice, pieza,
                       min(max(ancho, 2), 12), max(alto, 1)))
    if fiel:
        for i, (y1, x1, _i, _p, a1, h1) in enumerate(sitios):
            for y2, x2, _j, _q, a2, h2 in sitios[i + 1:]:
                if (x1 < x2 + a2 and x2 < x1 + a1
                        and y1 < y2 + h2 and y2 < y1 + h1):
                    fiel = False
    ordenadas = sorted(sitios, key=lambda s: (s[0], s[1], s[2]))
    filas = {y: fila + 1 for fila, y in enumerate(
        sorted({s[0] for s in ordenadas}))}
    resultado = []
    for y, x, _indice, pieza, ancho, _alto in ordenadas:
        if fiel:
            estilo = (f"grid-column:{x + 1} / span {ancho};"
                      f"grid-row:{filas[y]}")
        else:
            estilo = f"grid-column:span {ancho}"
        resultado.append((pieza, estilo))
    return resultado, fiel


def _desplegable_tabla(titulo_tabla: str, contenido: str) -> str:
    """Tabla exacta plegada al abrir, sin JavaScript.

    ``details``/``summary`` nativos: «Ver tabla» con chevron y
    palabra, «Ocultar» la recoge (el cambio de palabra va por
    CSS sobre ``details[open]``, nunca solo color ni solo
    chevron), despliega en su sitio sin salir del archivo y el
    lector de pantalla lo anuncia como desplegable con su
    estado. Al imprimir sale como se ve: plegada imprime
    plegada, declarado en la nota al pie.
    """
    if not contenido:
        return ""
    return (
        '<details class="tabla-exacta"><summary>'
        '<span class="chevron" aria-hidden="true"></span>'
        '<span class="ver">Ver tabla</span>'
        '<span class="ocultar">Ocultar</span>'
        f'<span>· {_e(titulo_tabla)}</span></summary>'
        + contenido + "</details>")


def _conclusion_grafico(pieza: dict, datos: dict) -> str:
    """Conclusión en llano del gráfico.

    Espejo de la conclusión que el lienzo enseña y anuncia
    (``conclusionGrafico`` en frontend/comun): se compone desde los
    mismos puntos exactos que lleva la leyenda, sin recalcular
    ninguna cifra nueva. Los empates se dicen enteros («Málaga mayor» escondía a Granada empatada a
    1.500 €) y la dispersión concluye en llano (puntos, rangos y
    relación), nunca como categorías.
    """
    cifra_info = pieza.get("cifra") or {}
    decimales = cifra_info.get("decimales") or datos.get(
        "decimales") or 0
    moneda = cifra_info.get("moneda") or datos.get("moneda")
    # La cifra exacta manda con su formato también en la
    # conclusión (412,30 €, nunca 412 € redondeado).
    if not decimales and (
            moneda == "EUR"
            or (datos.get("extras") or {}).get("formato_y")
            == "moneda"
            or datos.get("formato") == "moneda"):
        decimales = 2

    def cifra(valor: Any) -> str:
        texto = _numero(valor, decimales)
        formato_y = (datos.get("extras") or {}).get("formato_y")
        if moneda == "EUR" or formato_y == "moneda":
            return texto + " €"
        if formato_y == "porcentaje":
            return texto + " %"
        return texto

    def numero_sin_relleno(valor: Any) -> str:
        """Hasta 2 decimales sin ceros de relleno, como la app
        (``maximumFractionDigits: 2``): 7,74 y 0,6, no 8 ni 0,60.
        la media del HTML redondeaba a
        enteros y no decía lo mismo que el resumen de la app."""
        texto = _numero(valor, 2)
        if "," in texto:
            texto = texto.rstrip("0").rstrip(",")
        return texto

    def cifra_dispersion(valor: Any) -> str:
        formato_y = (datos.get("extras") or {}).get("formato_y")
        texto = numero_sin_relleno(valor)
        if formato_y == "moneda" or moneda == "EUR":
            return texto + " €"
        if formato_y == "porcentaje":
            return texto + " %"
        return texto

    def nombre(punto: dict) -> str:
        base = str(punto.get("x"))
        serie = punto.get("serie")
        if serie and serie != pieza.get("titulo"):
            base += " · " + str(serie)
        return base

    def lista(nombres: list[str]) -> str:
        if len(nombres) <= 1:
            return nombres[0] if nombres else ""
        return ", ".join(nombres[:-1]) + " y " + nombres[-1]

    def extremo(pares, valor, etiqueta, cada="cada una"):
        """«A mayor (10 €)» o «A y B empatan como mayor
        (10 € cada una)» con todas las empatadas."""
        empatadas = [nombre(punto) for y, punto in pares
                     if y == valor]
        if len(empatadas) == 1:
            return f"{empatadas[0]} {etiqueta} ({cifra(valor)})"
        return (f"{lista(empatadas)} empatan como {etiqueta} "
                f"({cifra(valor)} {cada})")

    # Apiladas y calor concluyen
    # sobre todas las combinaciones reales (extras del
    # productor), no sobre las enseñadas en el gráfico, y
    # declaran cuántas se enseñan de cuántas. Espejo de la app.
    combinaciones = (datos.get("extras") or {}).get(
        "combinaciones")
    if datos.get("tipo_grafico") in (
            "mapa_calor", "barras_apiladas"):
        es_calor = datos.get("tipo_grafico") == "mapa_calor"
        ensenados = []
        for punto in datos.get("puntos") or []:
            valor_punto = ((punto.get("extras") or {}).get("valor")
                           if es_calor else punto.get("y"))
            if valor_punto is None:
                continue
            try:
                valor_punto = float(valor_punto)
            except (TypeError, ValueError):
                continue
            ensenados.append((
                f"{punto.get('x')} · "
                f"{punto.get('y') if es_calor else punto.get('serie')}",
                valor_punto))

        def extremo_real(extremo, etiqueta, etiqueta_empate=None):
            nombres = extremo["nombres"]
            if len(nombres) == 1:
                return (f"{nombres[0]} {etiqueta} "
                        f"({cifra(extremo['valor'])})")
            return (f"{lista(nombres)} empatan como "
                    f"{etiqueta_empate or etiqueta} "
                    f"({cifra(extremo['valor'])} cada una)")

        mayor = menor = None
        total = None
        nota = ""
        if combinaciones and combinaciones.get("mayor") \
                and combinaciones.get("menor"):
            mayor = {
                "valor": float(combinaciones["mayor"]["valor"]),
                "nombres": [f"{par[0]} · {par[1]}" for par in
                            combinaciones["mayor"]["nombres"]]}
            menor = {
                "valor": float(combinaciones["menor"]["valor"]),
                "nombres": [f"{par[0]} · {par[1]}" for par in
                            combinaciones["menor"]["nombres"]]}
            total = int(combinaciones["total"])
            if combinaciones.get("ensenadas", total) < total:
                nota = (f"; el gráfico enseña "
                        f"{_numero(combinaciones['ensenadas'])} de "
                        f"{_numero(total)} combinaciones")
        elif ensenados:
            mayor_y = max(v for _n, v in ensenados)
            menor_y = min(v for _n, v in ensenados)
            mayor = {"valor": mayor_y, "nombres": [
                n for n, v in ensenados if v == mayor_y]}
            menor = {"valor": menor_y, "nombres": [
                n for n, v in ensenados if v == menor_y]}
            total = len(ensenados)
        if mayor is None:
            return "Sin valores que resumir en el periodo que miras."
        palabra = ("combinación" if total == 1
                   else "combinaciones")
        if mayor["valor"] == menor["valor"]:
            return (f"Todas las combinaciones empatan a "
                    f"{cifra(mayor['valor'])} en {_numero(total)} "
                    f"{palabra}{nota}.")
        mayor_txt = extremo_real(
            mayor, "es la celda mayor" if es_calor else "mayor",
            "la celda mayor" if es_calor else "mayor")
        menor_txt = extremo_real(
            menor, "la celda menor" if es_calor else "menor")
        return (f"{mayor_txt}, {menor_txt} "
                f"en {_numero(total)} {palabra}{nota}.")
    puntos = []
    for punto in datos.get("puntos") or []:
        try:
            y = float(punto.get("y"))
        except (TypeError, ValueError):
            continue
        puntos.append((y, punto))
    if not puntos:
        return "Sin valores que resumir en el periodo que miras."
    mayor_y = max(y for y, _ in puntos)
    menor_y = min(y for y, _ in puntos)
    tipo = datos.get("tipo_grafico")
    if tipo == "mapa":
        # Nivel real de la pieza:
        # conclusión, leyenda y tabla agregan los territorios
        # al nivel que dice la pieza, como la app.
        grupos_mapa = _grupos_mapa(pieza, datos)
        if grupos_mapa:
            _nivel, singular, filas_mapa, _no_rec = grupos_mapa
            con_valor = [(valor, {"x": nombre_grupo})
                         for nombre_grupo, valor in filas_mapa
                         if valor is not None]
            if con_valor:
                mayor_mapa = max(y for y, _ in con_valor)
                menor_mapa = min(y for y, _ in con_valor)
                # Nivel real con género y número, igual que
                # el resumen de la app.
                articulo = ("el único" if singular == "municipio"
                            else "la única")
                plural = {"comunidad": "comunidades",
                          "provincia": "provincias",
                          "municipio": "municipios"}[singular]
                todas_palabra = (
                    "Todos los municipios" if singular == "municipio"
                    else f"Todas las {plural}")
                cada = ("cada uno" if singular == "municipio"
                        else "cada una")
                if len(con_valor) == 1:
                    return (
                        f"{con_valor[0][1]['x']} "
                        f"({cifra(mayor_mapa)}) es {articulo} "
                        f"{singular} con datos.")
                if mayor_mapa == menor_mapa:
                    todas = lista([nombre(p) for _, p in con_valor])
                    return (f"{todas_palabra} empatan: {todas} "
                            f"({cifra(mayor_mapa)} {cada}).")
                return (
                    f"{extremo(con_valor, mayor_mapa, 'mayor', cada)}, "
                    f"{extremo(con_valor, menor_mapa, 'menor', cada)}, "
                    f"entre {len(con_valor)} "
                    f"{singular if len(con_valor) == 1 else plural}.")
    if tipo == "dispersion":
        pares = []
        for y, punto in puntos:
            try:
                pares.append((float(punto.get("x")), y))
            except (TypeError, ValueError):
                continue
        if not pares:
            return "Sin puntos que resumir en el periodo que miras."
        columna_x = str(datos.get("columna_x") or "la primera cifra")
        columna_y = str(datos.get("columna_y") or "la segunda cifra")
        # Rangos y medias reales del
        # recorte (extras.dispersion), espejo de la app; sin
        # extras se ordena solo por x estable como la app
        # (ordenar tuplas cambiaba las mitades y las medias).
        real = (datos.get("extras") or {}).get("dispersion")
        xs = [x for x, _ in pares]
        ys = [y for _, y in pares]
        ensenados = int(real["ensenados"]) if real else len(pares)
        x_min = float(real["x_min"]) if real else min(xs)
        x_max = float(real["x_max"]) if real else max(xs)
        y_min = float(real["y_min"]) if real else min(ys)
        y_max = float(real["y_max"]) if real else max(ys)
        muestra_txt = (
            f" de muestra repartida de {_numero(real['filas'])} "
            "filas con las dos cifras"
            if real and real.get("muestra") else ", uno por fila")
        texto = (
            f"{_numero(ensenados)} "
            f"{'punto' if ensenados == 1 else 'puntos'}"
            f"{muestra_txt}: {columna_x} entre "
            f"{numero_sin_relleno(x_min)} y "
            f"{numero_sin_relleno(x_max)}, y {columna_y} entre "
            f"{cifra_dispersion(y_min)} y "
            f"{cifra_dispersion(y_max)}.")
        total_pares = int(real["filas"]) if real else len(pares)
        if total_pares >= 4 and x_max > x_min:
            if real:
                media_baja = real.get("media_baja")
                media_alta = real.get("media_alta")
                relacion = real.get("relacion")
            else:
                ordenados = sorted(pares, key=lambda par: par[0])
                mitad = len(ordenados) // 2
                baja = ordenados[:mitad]
                alta = ordenados[mitad:]
                media_baja = sum(y for _, y in baja) / len(baja)
                media_alta = sum(y for _, y in alta) / len(alta)
                rango = y_max - y_min
                relacion = (
                    ("mayor" if media_alta > media_baja else "menor")
                    if rango and abs(media_alta - media_baja)
                    > 0.1 * rango else None)
            if media_baja is not None and media_alta is not None:
                if relacion:
                    texto += (
                        f" Cuando {columna_x} es mayor, {columna_y} "
                        f"tiende a ser {relacion} (media "
                        f"{cifra_dispersion(media_alta)} frente a "
                        f"{cifra_dispersion(media_baja)} "
                        "en la mitad baja).")
                else:
                    texto += (
                        f" No se ve una relación clara entre "
                        f"{columna_x} y {columna_y} en estos puntos.")
        return texto
    if tipo == "linea":
        primero_y, primero = puntos[0]
        ultimo_y, ultimo = puntos[-1]
        direccion = ("Sube" if ultimo_y > primero_y else
                     "Baja" if ultimo_y < primero_y else
                     "Se mantiene")
        maximos = lista([nombre(p) for y, p in puntos
                         if y == mayor_y])
        minimos = lista([nombre(p) for y, p in puntos
                         if y == menor_y])
        return (
            f"{direccion} de {cifra(primero_y)} "
            f"({nombre(primero)}) a {cifra(ultimo_y)} "
            f"({nombre(ultimo)}); máximo {cifra(mayor_y)} en "
            f"{maximos} y mínimo {cifra(menor_y)} en "
            f"{minimos}.")
    if tipo in ("anillo", "tarta", "rosquilla"):
        total = sum(y for y, _ in puntos)
        pct = ""
        if total:
            pct = (" (" + _numero(100 * mayor_y / total, 1)
                   + " % del total"
                   + (" cada una)" if sum(
                       1 for y, _ in puntos if y == mayor_y) > 1
                      else ")"))
        lideres = [nombre(p) for y, p in puntos if y == mayor_y]
        if len(lideres) > 1:
            return (f"{lista(lideres)} empatan en cabeza: "
                    f"{cifra(mayor_y)} cada una{pct}.")
        return f"{lideres[0]} lidera: {cifra(mayor_y)}{pct}."
    nombradas = [(y, punto) for y, punto in puntos
                 if str(punto.get("x")) != "Otros"]
    otros = [(y, punto) for y, punto in puntos
             if str(punto.get("x")) == "Otros"]
    if otros and nombradas:
        if len(nombradas) == 1:
            y, punto = nombradas[0]
            return (f"{nombre(punto)} ({cifra(y)}) es la única "
                    f"categoría nombrada; «Otros» "
                    f"{cifra(otros[0][0])}.")
        mayor_n = max(y for y, _ in nombradas)
        menor_n = min(y for y, _ in nombradas)
        if mayor_n == menor_n:
            return (f"Todas las categorías nombradas empatan a "
                    f"{cifra(mayor_n)} entre {len(nombradas)}; "
                    f"«Otros» {cifra(otros[0][0])}.")
        return (
            f"{extremo(nombradas, mayor_n, 'mayor')}, "
            f"{extremo(nombradas, menor_n, 'menor')} "
            f"entre {len(nombradas)}; «Otros» "
            f"{cifra(otros[0][0])}.")
    if len(puntos) == 1:
        singular_visto = _nivel_visto_mapa(datos).get("nivel") \
            if tipo == "mapa" else None
        que = (
            f"{'el único' if singular_visto == 'municipio' else 'la única'} "
            f"{singular_visto} con datos"
            if singular_visto in ("comunidad", "provincia", "municipio")
            else "la única comunidad con datos" if tipo == "mapa"
            else "la única categoría con datos")
        return f"{nombre(puntos[0][1])} ({cifra(mayor_y)}) es {que}."
    categorias = {str(punto.get("x"))
                  for punto in datos.get("puntos") or []}
    if mayor_y == menor_y:
        todas = lista([nombre(p) for _, p in puntos])
        cola = (f" en {len(categorias)} categorías."
                if tipo != "mapa" and len(categorias) > 1 else ".")
        return (f"Todas empatan: {todas} "
                f"({cifra(mayor_y)} cada una)" + cola)
    if tipo == "mapa":
        return (f"{extremo(puntos, mayor_y, 'mayor')}, "
                f"{extremo(puntos, menor_y, 'menor')}.")
    cola = (f" en {len(categorias)} categorías."
            if len(categorias) > 1 else ".")
    return (f"{extremo(puntos, mayor_y, 'mayor')}, "
            f"{extremo(puntos, menor_y, 'menor')}" + cola)
