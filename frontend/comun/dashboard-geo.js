"use strict";
function geoAgregacion(pieza) {
  const geo = (pieza.datos && pieza.datos.extras &&
    pieza.datos.extras.geo) || {};
  const territorios = geo.territorios || [];
  const nivelDatos = geo.nivel_datos || "provincia";
  let estadoGeo = PD.geoEstado.get(pieza.id);
  if (!estadoGeo) {
    estadoGeo = { nivel: "comunidad", comunidad: null,
      comunidadNombre: null, provincia: null, provinciaNombre: null };
    PD.geoEstado.set(pieza.id, estadoGeo);
  }
  const orden = { pais: 0, comunidad: 1, provincia: 2, municipio: 3 };
  if (orden[estadoGeo.nivel] > orden[nivelDatos]) {
    estadoGeo.nivel = nivelDatos;
  }
  const grupos = new Map();
  for (const territorio of territorios) {
    if (estadoGeo.nivel === "provincia" && estadoGeo.comunidad &&
        String(territorio.comunidad_codigo) !== String(estadoGeo.comunidad)) continue;
    if (estadoGeo.nivel === "municipio" && estadoGeo.provincia &&
        String(territorio.provincia_codigo) !== String(estadoGeo.provincia)) continue;
    let codigo, nombre;
    if (estadoGeo.nivel === "comunidad") {
      codigo = territorio.comunidad_codigo || territorio.codigo;
      nombre = territorio.comunidad_nombre || territorio.nombre;
    } else if (estadoGeo.nivel === "provincia") {
      codigo = territorio.provincia_codigo || territorio.codigo;
      nombre = territorio.provincia_nombre || territorio.nombre;
    } else {
      codigo = territorio.codigo;
      nombre = territorio.nombre;
    }
    if (!codigo) continue;
    const grupo = grupos.get(String(codigo)) || {
      codigo: String(codigo), nombre, valor: null,
      comunidad: territorio.comunidad_codigo,
      comunidadNombre: territorio.comunidad_nombre,
      provincia: territorio.provincia_codigo,
      provinciaNombre: territorio.provincia_nombre,
      valoresOriginales: [],
    };
    if (territorio.valor !== null && territorio.valor !== undefined) {
      /* Al subir de nivel se agrega como manda la receta,
         no sumando siempre (una media de comunidades no es la
         suma de medias de provincias). */
      const agregacionGeo = geo.agregacion || "suma";
      const valorGeo = Number(territorio.valor);
      const cuantosGeo = Number(territorio.cuantos || 0);
      if (grupo.valor === null || grupo.valor === undefined) {
        grupo.valor = valorGeo;
      } else if (agregacionGeo === "media" || agregacionGeo === "porcentaje") {
        const pesoPrevio = grupo.cuantos || 0;
        grupo.valor = pesoPrevio + cuantosGeo
          ? (grupo.valor * pesoPrevio + valorGeo * cuantosGeo) /
            (pesoPrevio + cuantosGeo)
          : valorGeo;
      } else if (agregacionGeo === "maximo") {
        grupo.valor = Math.max(grupo.valor, valorGeo);
      } else if (agregacionGeo === "minimo") {
        grupo.valor = Math.min(grupo.valor, valorGeo);
      } else {
        grupo.valor += valorGeo;
      }
      grupo.cuantos = (grupo.cuantos || 0) + cuantosGeo;
    }
    grupo.valoresOriginales.push(...(territorio.valores_originales || []));
    grupos.set(String(codigo), grupo);
  }
  const filasGeo = [...grupos.values()]
    .sort((a, b) => (b.valor || 0) - (a.valor || 0));
  PD.geoFilas.set(pieza.id, filasGeo);
  return { geo, nivelDatos, estadoGeo, filasGeo, orden };
}
function profundizarGeo(pieza, fila) {
  const estadoGeo = PD.geoEstado.get(pieza.id) || { nivel: "comunidad" };
  let anuncioNivel = "";
  if (estadoGeo.nivel === "comunidad") {
    PD.geoEstado.set(pieza.id, { nivel: "provincia",
      comunidad: fila.codigo, comunidadNombre: fila.nombre,
      provincia: null, provinciaNombre: null });
    anuncioNivel = "Mapa de «" + pieza.titulo +
      "»: provincias de " + fila.nombre + ".";
  } else if (estadoGeo.nivel === "provincia") {
    PD.geoEstado.set(pieza.id, { ...estadoGeo, nivel: "municipio",
      provincia: fila.codigo, provinciaNombre: fila.nombre });
    anuncioNivel = "Mapa de «" + pieza.titulo +
      "»: municipios de " + fila.nombre + ".";
  }
  repintarPieza(pieza);
  /* Bajar de nivel también se anuncia: con «Ver»
     no había anuncio y el lector no sabía dónde estaba. Si el
     gesto además filtra (clic en el mapa), el anuncio del
     cruce llega después y es el que queda. */
  if (anuncioNivel) anunciar(anuncioNivel);
}
function nombreCortoGeo(nombre) {
  const corto = {
    "Cataluña/Catalunya": "Cataluña", "País Vasco/Euskadi": "Euskadi",
    "Comunidad de Madrid": "Madrid",
    "Castilla-La Mancha": "C-La Mancha", "Castilla y León": "C. y León",
    "Illes Balears": "Balears", "Principado de Asturias": "Asturias",
    "Región de Murcia": "Murcia", "Comunidad Foral de Navarra": "Navarra",
    "Santa Cruz de Tenerife": "S. C. Tenerife",
  };
  return corto[nombre] || nombre;
}
function tituloVisiblePieza(pieza) {
  /* Título que se enseña: en el mapa dice el nivel mirado
     (aria, resumen y tabla
     exacta decían «comunidades» mirando municipios). El
     guardado no se reescribe y el manual se respeta. */
  let titulo = (pieza.datos && pieza.datos.extras &&
    pieza.datos.extras.titulo_visible) || pieza.titulo;
  const receta = (pieza.opciones && pieza.opciones.arranque) || {};
  if (pieza.datos && pieza.datos.extras && pieza.datos.extras.geo &&
      !receta.titulo_manual) {
    const nivel = (PD.geoEstado.get(pieza.id) || {}).nivel ||
      "comunidad";
    const enMuestra = /en la muestra/.test(titulo || "");
    titulo = "¿Dónde pasa? Mapa por " +
      (nivel === "provincia" ? "provincias"
        : nivel === "municipio" ? "municipios" : "comunidades") +
      (enMuestra ? " (en la muestra)" : "");
  }
  return titulo;
}
function conclusionGrafico(pieza, datos, cifra, corta) {
  /* Resumen visible con nombres muy largos acortados: el nombre entero sigue en el aria-label,
     la leyenda/lista, la procedencia y la tabla exacta.
     los empates se dicen enteros
     («Málaga mayor» escondía a Granada empatada) y la
     dispersión concluye en llano, nunca como categorías. */
  const acorta = (texto) => corta
    ? nombreDistinguible(texto, 30) : String(texto);
  const lista = (nombres) => nombres.length <= 1
    ? (nombres[0] || "")
    : nombres.slice(0, -1).join(", ") + " y " +
      nombres[nombres.length - 1];
  /* Apiladas y calor enseñan 20×12 en
     el gráfico, pero mayor/menor y empates miran todas las
     combinaciones reales (extras.combinaciones del productor);
     si se enseñan menos de las que hay, se declara cuántas de
     cuántas. Sin extras (foto vieja) se concluye sobre los
     puntos enseñados, sin inventar totales. */
  const combinaciones = datos.extras &&
    datos.extras.combinaciones;
  const cuenta = (n) => String(n)
    .replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  const notaEnsenadas = combinaciones &&
      combinaciones.ensenadas < combinaciones.total
    ? "; el gráfico enseña " + cuenta(combinaciones.ensenadas) +
      " de " + cuenta(combinaciones.total) + " combinaciones"
    : "";
  if (datos.tipo_grafico === "mapa_calor" ||
      datos.tipo_grafico === "barras_apiladas") {
    const esCalor = datos.tipo_grafico === "mapa_calor";
    const ensenados = (datos.puntos || []).map((punto) => ({
      nombre: String(punto.x) + " · " +
        (esCalor ? punto.y : punto.serie),
      valor: esCalor
        ? (punto.extras ? punto.extras.valor : null) : punto.y,
    })).filter((punto) => punto.valor !== null &&
      punto.valor !== undefined &&
      Number.isFinite(Number(punto.valor)));
    const mayor = combinaciones && combinaciones.mayor
      ? { valor: Number(combinaciones.mayor.valor),
          nombres: combinaciones.mayor.nombres.map(
            (par) => par[0] + " · " + par[1]) }
      : null;
    const menor = combinaciones && combinaciones.menor
      ? { valor: Number(combinaciones.menor.valor),
          nombres: combinaciones.menor.nombres.map(
            (par) => par[0] + " · " + par[1]) }
      : null;
    if (!mayor && !ensenados.length) {
      return "Sin valores que resumir en el periodo que miras.";
    }
    const extremoReal = (extremo, etiqueta, etiquetaEmpate) =>
      extremo.nombres.length === 1
        ? extremo.nombres[0] + " " + etiqueta +
          " (" + cifra(extremo.valor) + ")"
        : lista(extremo.nombres) + " empatan como " +
          (etiquetaEmpate || etiqueta) +
          " (" + cifra(extremo.valor) + " cada una)";
    if (mayor && menor) {
      const total = combinaciones.total;
      if (mayor.valor === menor.valor) {
        return "Todas las combinaciones empatan a " +
          cifra(mayor.valor) + " en " + cuenta(total) +
          (total === 1 ? " combinación" : " combinaciones") +
          notaEnsenadas + ".";
      }
      return extremoReal(mayor, esCalor
          ? "es la celda mayor" : "mayor",
          esCalor ? "la celda mayor" : "mayor") + ", " +
        extremoReal(menor, esCalor
          ? "la celda menor" : "menor") +
        " en " + cuenta(total) +
        (total === 1 ? " combinación" : " combinaciones") +
        notaEnsenadas + ".";
    }
    const valores = ensenados.map((p) => Number(p.valor));
    const mayorV = Math.max(...valores);
    const menorV = Math.min(...valores);
    if (mayorV === menorV) {
      return "Todas las combinaciones empatan a " +
        cifra(mayorV) + " en " + ensenados.length +
        (ensenados.length === 1
          ? " combinación." : " combinaciones.");
    }
    return extremoReal({ valor: mayorV, nombres: ensenados
          .filter((p) => Number(p.valor) === mayorV)
          .map((p) => p.nombre) },
        esCalor ? "es la celda mayor" : "mayor",
        esCalor ? "la celda mayor" : "mayor") + ", " +
      extremoReal({ valor: menorV, nombres: ensenados
          .filter((p) => Number(p.valor) === menorV)
          .map((p) => p.nombre) },
        esCalor ? "la celda menor" : "menor") +
      " en " + ensenados.length +
      (ensenados.length === 1
        ? " combinación." : " combinaciones.");
  }
  if (datos.tipo_grafico === "mapa_puntos") {
    const pts = (datos.puntos || []).filter((punto) =>
      Number.isFinite(Number(punto.x)) && Number.isFinite(Number(punto.y)));
    if (!pts.length) return "Sin puntos que resumir en el periodo que miras.";
    const num = (v) => Number(v).toLocaleString("es-ES",
      { minimumFractionDigits: 4, maximumFractionDigits: 4 });
    return pts.length + (pts.length === 1 ? " punto" : " puntos") +
      " en su sitio: latitud entre " +
      num(Math.min(...pts.map((q) => Number(q.y)))) + " y " +
      num(Math.max(...pts.map((q) => Number(q.y)))) +
      ", longitud entre " +
      num(Math.min(...pts.map((q) => Number(q.x)))) + " y " +
      num(Math.max(...pts.map((q) => Number(q.x)))) + ".";
  }
  const puntos = (datos.puntos || []).filter((punto) =>
    punto.y !== null && punto.y !== undefined &&
    Number.isFinite(Number(punto.y)));
  if (!puntos.length) return "Sin valores que resumir en el periodo que miras.";
  const mayorY = Math.max(...puntos.map((p) => Number(p.y)));
  const menorY = Math.min(...puntos.map((p) => Number(p.y)));
  const nombre = (punto) => acorta(String(punto.x) +
    (punto.serie && punto.serie !== pieza.titulo ? " · " + punto.serie : ""));
  const extremo = (listaPuntos, valor, etiqueta, cada) => {
    const empatadas = listaPuntos
      .filter((p) => Number(p.y) === valor).map(nombre);
    return empatadas.length === 1
      ? empatadas[0] + " " + etiqueta + " (" + cifra(valor) + ")"
      : lista(empatadas) + " empatan como " + etiqueta +
        " (" + cifra(valor) + " " + (cada || "cada una") + ")";
  };
  /* Nivel real del mapa mirado: el
     resumen nombra comunidad/provincia/municipio según el
     nivel, con género y singular/plural; sin nivel declarado
     (otros gráficos) no se inventa ninguno. */
  const nivelMapa = datos.tipo_grafico === "mapa"
    ? ({ comunidad: { singular: "comunidad",
          plural: "comunidades", articulo: "la única",
          todas: "Todas las comunidades", cada: "cada una" },
        provincia: { singular: "provincia",
          plural: "provincias", articulo: "la única",
          todas: "Todas las provincias", cada: "cada una" },
        municipio: { singular: "municipio",
          plural: "municipios", articulo: "el único",
          todas: "Todos los municipios", cada: "cada uno" } }
      [datos.nivel_geo] || { singular: "comunidad",
        plural: "comunidades", articulo: "la única",
        todas: "Todas las comunidades", cada: "cada una" })
    : null;
  if (datos.tipo_grafico === "dispersion") {
    const pares = puntos
      .filter((p) => Number.isFinite(Number(p.x)))
      .map((p) => [Number(p.x), Number(p.y)]);
    if (!pares.length) return "Sin puntos que resumir en el periodo que miras.";
    const columnaX = datos.columna_x || "la primera cifra";
    const columnaY = datos.columna_y || "la segunda cifra";
    const xs = pares.map((par) => par[0]);
    const ys = pares.map((par) => par[1]);
    const numeroX = (valor) => Number(valor).toLocaleString("es-ES",
      { maximumFractionDigits: 2 });
    /* Rangos y medias miran las
       filas reales del recorte (extras.dispersion del
       productor), no la muestra enseñada; la muestra se
       declara. Sin extras (foto vieja) se concluye sobre los
       puntos enseñados, sin inventar totales. Espejo del HTML. */
    const real = datos.extras && datos.extras.dispersion;
    const cuenta = (n) => String(n)
      .replace(/\B(?=(\d{3})+(?!\d))/g, ".");
    const ensenados = real ? Number(real.ensenados) : pares.length;
    const xMin = real ? Number(real.x_min) : Math.min(...xs);
    const xMax = real ? Number(real.x_max) : Math.max(...xs);
    const yMin = real ? Number(real.y_min) : Math.min(...ys);
    const yMax = real ? Number(real.y_max) : Math.max(...ys);
    let texto = cuenta(ensenados) +
      (ensenados === 1 ? " punto" : " puntos") +
      (real && real.muestra
        ? " de muestra repartida de " + cuenta(real.filas) +
          " filas con las dos cifras"
        : ", uno por fila") +
      ": " + columnaX + " entre " +
      numeroX(xMin) + " y " + numeroX(xMax) +
      ", y " + columnaY + " entre " + cifra(yMin) +
      " y " + cifra(yMax) + ".";
    let mediaBaja = null;
    let mediaAlta = null;
    let relacion = null;
    if (real) {
      mediaBaja = real.media_baja;
      mediaAlta = real.media_alta;
      relacion = real.relacion;
    } else if (pares.length >= 4 && xMax > xMin) {
      const ordenados = [...pares].sort((a, b) => a[0] - b[0]);
      const mitad = Math.floor(ordenados.length / 2);
      const baja = ordenados.slice(0, mitad);
      const alta = ordenados.slice(mitad);
      const media = (grupo) =>
        grupo.reduce((suma, par) => suma + par[1], 0) / grupo.length;
      mediaBaja = media(baja);
      mediaAlta = media(alta);
      const rango = yMax - yMin;
      if (rango && Math.abs(mediaAlta - mediaBaja) > 0.1 * rango) {
        relacion = mediaAlta > mediaBaja ? "mayor" : "menor";
      }
    }
    const totalPares = real ? Number(real.filas) : pares.length;
    if (mediaBaja !== null && mediaBaja !== undefined &&
        mediaAlta !== null && mediaAlta !== undefined &&
        totalPares >= 4 && xMax > xMin) {
      if (relacion) {
        texto += " Cuando " + columnaX + " es mayor, " + columnaY +
          " tiende a ser " + relacion +
          " (media " + cifra(mediaAlta) + " frente a " +
          cifra(mediaBaja) + " en la mitad baja).";
      } else {
        texto += " No se ve una relación clara entre " + columnaX +
          " y " + columnaY + " en estos puntos.";
      }
    }
    return texto;
  }
  if (datos.tipo_grafico === "linea") {
    const primero = puntos[0]; const ultimo = puntos[puntos.length - 1];
    const direccion = Number(ultimo.y) > Number(primero.y) ? "Sube"
      : Number(ultimo.y) < Number(primero.y) ? "Baja" : "Se mantiene";
    return direccion + " de " + cifra(primero.y) + " (" + nombre(primero) +
      ") a " + cifra(ultimo.y) + " (" + nombre(ultimo) + "); máximo " +
      cifra(mayorY) + " en " +
      lista(puntos.filter((p) => Number(p.y) === mayorY).map(nombre)) +
      " y mínimo " + cifra(menorY) + " en " +
      lista(puntos.filter((p) => Number(p.y) === menorY).map(nombre)) + ".";
  }
  if (datos.tipo_grafico === "anillo") {
    const total = puntos.reduce((suma, punto) => suma + Number(punto.y), 0);
    const lideres = puntos.filter((p) => Number(p.y) === mayorY);
    const pct = total ? " (" + (100 * mayorY / total)
      .toLocaleString("es-ES", { maximumFractionDigits: 1 }) +
      " % del total" + (lideres.length > 1 ? " cada una)" : ")") : "";
    if (lideres.length > 1) {
      return lista(lideres.map(nombre)) + " empatan en cabeza: " +
        cifra(mayorY) + " cada una" + pct + ".";
    }
    return nombre(lideres[0]) + " lidera: " + cifra(mayorY) + pct + ".";
  }
  const nombradas = puntos.filter((punto) => String(punto.x) !== "Otros");
  const otros = puntos.find((punto) => String(punto.x) === "Otros");
  if (otros && nombradas.length) {
    if (nombradas.length === 1) {
      return nombre(nombradas[0]) + " (" + cifra(nombradas[0].y) +
        ") es la única categoría nombrada; «Otros» " +
        cifra(otros.y) + ".";
    }
    const mayorN = Math.max(...nombradas.map((p) => Number(p.y)));
    const menorN = Math.min(...nombradas.map((p) => Number(p.y)));
    if (mayorN === menorN) {
      return "Todas las categorías nombradas empatan a " +
        cifra(mayorN) + " entre " + nombradas.length +
        "; «Otros» " + cifra(otros.y) + ".";
    }
    return extremo(nombradas, mayorN, "mayor") + ", " +
      extremo(nombradas, menorN, "menor") +
      " entre " + nombradas.length + "; «Otros» " + cifra(otros.y) + ".";
  }
  const todasCategorias = new Set(
    (datos.puntos || []).map((punto) => String(punto.x)));
  const sinDatos = [...todasCategorias].filter((categoria) =>
    !puntos.some((punto) => String(punto.x) === categoria)).length;
  if (puntos.length === 1) {
    const queEs = nivelMapa
      ? nivelMapa.articulo + " " + nivelMapa.singular + " con datos"
      : "la única categoría con datos";
    return nombre(puntos[0]) + " (" + cifra(mayorY) + ") es " + queEs +
      (sinDatos
        ? ", de " + todasCategorias.size + " en la lista (" +
          sinDatos + " sin datos)."
        : ".");
  }
  if (mayorY === menorY) {
    return (nivelMapa ? nivelMapa.todas + " empatan: "
        : "Todas empatan: ") + lista(puntos.map(nombre)) +
      " (" + cifra(mayorY) + " " +
      (nivelMapa ? nivelMapa.cada : "cada una") + ")" +
      (datos.tipo_grafico !== "mapa" && todasCategorias.size > 1
        ? " en " + todasCategorias.size + " categorías" +
          (sinDatos ? " (" + sinDatos + " sin datos)." : ".")
        : ".");
  }
  if (datos.tipo_grafico === "mapa") {
    return extremo(puntos, mayorY, "mayor", nivelMapa.cada) + ", " +
      extremo(puntos, menorY, "menor", nivelMapa.cada) +
      ", entre " + puntos.length + " " +
      (puntos.length === 1 ? nivelMapa.singular
        : nivelMapa.plural) +
      (sinDatos ? ", con " + sinDatos + " sin datos." : ".");
  }
  return extremo(puntos, mayorY, "mayor") + ", " +
    extremo(puntos, menorY, "menor") +
    (todasCategorias.size > 1
      ? " en " + todasCategorias.size + " categorías" +
        (sinDatos ? " (" + sinDatos + " sin datos)." : ".")
      : ".");
}
function resumenGraficoHtml(pieza, datos, cifra, pista) {
  /* datos puede traer puntos del nivel que se está mirando
     (mapa por comunidad/provincia): la conclusión sale de ahí. */
  /* Resumen del gráfico solo para el lector de pantalla:
     conclusión + nota veraz del productor entera, sin truncar.
     A la vista no se enseña; las cifras exactas viven en su
     pieza tabla. */
  const partes = [conclusionGrafico(pieza, datos, cifra, true)];
  const corto = datos.extras && datos.extras.resumen_corto;
  const visible = typeof corto === "string" ? corto : datos.resumen;
  if (visible) partes.push(visible);
  /* Durante un cruce el resumen declara qué reparto describe:
     la pieza origen enseña el reparto completo sin su propio
     cruce, que filtra el resto; las demás ya van filtradas
     por él. El mapa se recalcula también en origen, así que
     va filtrado. */
  const cruceResumen = interaccionActual().cruce;
  const recetaResumen = (pieza.opciones &&
    pieza.opciones.arranque) || {};
  if (cruceResumen && recetaResumen.rol) {
    const queCruce = "«" +
      String(cruceResumen.columna).replaceAll("_", " ") + " = " +
      (cruceResumen.etiqueta || cruceResumen.valor) + "»";
    const esOrigenCompleto = cruceResumen.pieza_id === pieza.id &&
      recetaResumen.rol !== "geo" &&
      recetaResumen.subtipo !== "mapa" &&
      datos.tipo_grafico !== "mapa";
    partes.push(esOrigenCompleto
      ? "Este reparto es el completo, sin aplicar el cruce " +
        "puesto (" + queCruce + "), que filtra el resto del panel."
      : "Este reparto ya va filtrado por el cruce puesto (" +
        queCruce + ").");
  }
  if (pista) partes.push(pista.trim());
  return '<p class="resumen-grafico solo-lector" ' +
    'id="resumen-grafico-' + escapar(pieza.id) + '">' +
    '<strong>Resumen del gráfico:</strong> ' +
    escapar(partes.join(" ")) + "</p>";
}
function resumenSoloLectorHtml(pieza, texto) {
  if (!texto) return "";
  return '<p class="resumen-grafico solo-lector" ' +
    'id="resumen-grafico-' + escapar(pieza.id) + '">' +
    '<strong>Resumen del gráfico:</strong> ' +
    escapar(texto) + "</p>";
}
/* Resumen solo-lector de las piezas gráficas enviadas (reparto,
   serie, vista gráfico): la misma conclusión que las de arranque,
   sobre TODOS los pares del resultado enviado y no solo los
   enseñados, con los nombres enteros y el mismo formato de cifra
   de la pieza. De una pasada se enseñan todos los grupos.
   La forma reparto concluye como anillo (líder y su parte del
   total) solo si ningún valor es negativo; en barras no se
   inventa total ni porcentaje. */
function resumenParesHtml(pieza, pares, formato, forma, ensenados) {
  const validos = (pares || []).filter((par) =>
    par.valor !== null && par.valor !== undefined &&
    Number.isFinite(Number(par.valor)));
  if (!validos.length) return "";
  const tipo = ["reparto", "tarta", "rosquilla"].includes(forma) &&
      validos.every((par) => Number(par.valor) >= 0)
    ? "anillo" : forma === "linea" ? "linea" : "barras";
  const datos = { tipo_grafico: tipo,
    puntos: validos.map((par) => ({ x: par.etiqueta, y: par.valor })) };
  let texto = conclusionGrafico(pieza, datos,
    (valor) => formatearCifraUnica(valor, formato), false);
  if (ensenados && ensenados < pares.length) {
    texto += " En pantalla se enseñan " + ensenados + " de " +
      pares.length + " grupos; este resumen mira los " +
      pares.length + ".";
  }
  return resumenSoloLectorHtml(pieza, texto);
}
function etiquetaGrafico(pieza, datos, cifra) {
  const clase = datos.tipo_grafico === "mapa_puntos" ? "Mapa de puntos"
    : datos.tipo_grafico === "mapa_calor" ? "Mapa de calor" : "Gráfico";
  return clase + " «" + tituloVisiblePieza(pieza) + "». " +
    conclusionGrafico(pieza, datos, cifra) +
    (datos.resumen ? " " + datos.resumen : "");
}
function geoHtml(pieza, nota, cifra) {
  const { geo, nivelDatos, estadoGeo, filasGeo, orden } =
    geoAgregacion(pieza);
  const puedeProfundizar = orden[estadoGeo.nivel] < orden[nivelDatos];
  const migas = ['<button type="button" class="boton secundario" ' +
    'data-geo-nivel="comunidad" data-geo-pieza="' + escapar(pieza.id) +
    '">España</button>'];
  if (estadoGeo.comunidadNombre) {
    migas.push('<button type="button" class="boton secundario" ' +
      'data-geo-nivel="provincia" data-geo-pieza="' + escapar(pieza.id) +
      '">' + escapar(nombreCortoGeo(estadoGeo.comunidadNombre)) + "</button>");
  }
  if (estadoGeo.provinciaNombre && nivelDatos === "municipio") {
    /* La miga del nivel actual
       (municipios de esta provincia) es enfocable con
       tabindex -1 para recibir el foco al bajar; sin esto el
       foco caía a la miga anterior (la comunidad). No es una
       parada Tab nueva: solo destino del retorno. */
    migas.push('<span aria-current="page" tabindex="-1" ' +
      'data-geo-actual="1">' +
      escapar(estadoGeo.provinciaNombre) + "</span>");
  }
  const recetaGeo = (pieza.opciones && pieza.opciones.arranque) || {};
  const grupoGeo = pieza.id + "-mapa";
  const hayBotonesGeo = filasGeo.length &&
    (puedeProfundizar || !PD.editando);
  const filas = filasGeo.map((fila, indice) => {
    const elegidaGeo = esCruceElegido(recetaGeo.columna,
      fila.valoresOriginales[0], fila.nombre, fila.valoresOriginales);
    return '<div class="desglose-fila mapa-fila' +
    claseCruce(recetaGeo.columna, fila.valoresOriginales[0],
      fila.nombre, fila.valoresOriginales) +
    '"><span class="desglose-nombre" title="' +
    escapar(fila.nombre) + '">' +
    escapar(nombreCortoGeo(fila.nombre)) + '</span><span class="desglose-valor">' +
    escapar(cifra(fila.valor)) + '</span>' +
    (puedeProfundizar
      ? '<button type="button" class="boton secundario" data-geo-ver="' +
        indice + '" data-geo-pieza="' + escapar(pieza.id) +
        '" aria-label="Ver dentro de ' + escapar(fila.nombre) +
        '"' + attrsRoving(grupoGeo, indice === 0) +
        '>Ver</button>' : "") +
    /* Editando no se filtra:
       «Filtrar» fuera en edición, como «Filas»; «Ver» baja
       de nivel sin filtrar y se queda. */
    (PD.editando ? "" :
    '<button type="button" class="boton secundario" data-geo-filtrar="' +
    indice + '" data-geo-pieza="' + escapar(pieza.id) +
    '" aria-pressed="' + String(elegidaGeo) +
    '" aria-label="Filtrar por ' + escapar(fila.nombre) +
    '"' + attrsRoving(grupoGeo,
      indice === 0 && !puedeProfundizar) +
    '>Filtrar</button>') +
    (recetaGeo.columna && !PD.editando
      ? htmlBotonFilas(pieza.id,
          { columna: recetaGeo.columna,
            valores: fila.valoresOriginales },
          fila.nombre, cifra(fila.valor),
          { grupo: grupoGeo, parada: false })
      : "") + "</div>";
  }).join("");
  const noRec = (estadoGeo.nivel === "comunidad"
    ? (geo.no_reconocidos || []) : []).map((n) =>
    '<div class="desglose-fila mapa-fila"><span class="desglose-nombre">' +
    escapar(n.nombre) + " (sin sitio en el mapa: " +
    escapar(n.motivo || "no reconocido") +
    ')</span><span class="desglose-valor">' + escapar(cifra(n.valor)) +
    "</span></div>").join("");
  const datosNivel = { ...(pieza.datos || {}), tipo_grafico: "mapa",
    nivel_geo: estadoGeo.nivel,
    puntos: filasGeo.map((fila) => ({
      x: nombreCortoGeo(fila.nombre), y: fila.valor })) };
  return '<nav class="mapa-migas" aria-label="Nivel del mapa">' +
    migas.join(" › ") + "</nav>" +
    '<div class="mapa-envoltura"><div class="pieza-grafico mapa-geo" data-grafico-pieza="' +
    escapar(pieza.id) + '" role="img" aria-label="' +
    escapar(etiquetaGrafico(pieza, datosNivel, cifra)
      .replace(/^Gráfico/, "Mapa")) +
    ' Las cifras exactas también están en la tabla siguiente." ' +
    'aria-describedby="resumen-grafico-' + escapar(pieza.id) +
    '"></div>' +
    '<div class="desglose-lista mapa-tabla"' +
    (hayBotonesGeo ? "" : ' tabindex="0"') + ' role="region" ' +
    'aria-label="Tabla del mapa «' +
    escapar(tituloVisiblePieza(pieza)) + '»' +
    (hayBotonesGeo
      ? ": " + filasGeo.length + " territorios, una parada Tab " +
        "y flechas para moverte entre ellos" : "") + '">' +
    (hayBotonesGeo ? htmlAyudaRoving(grupoGeo, filasGeo.length)
      : "") +
    filas + noRec + "</div></div>" +
    resumenGraficoHtml(pieza, datosNivel, cifra, nota) +
    '<p class="suave mapa-fuente">' + escapar(geo.fuente || "") + "</p>";
}
/* ---------- Contenido de cada pieza ---------- */

/* Piezas de datos nacidas solo de
   lo enviado desde Salida. La cifra es la del resultado enviado,
   con el mismo formato en cifra grande, reparto/serie y tabla
   exacta; nada se recalcula aquí y no hay pieza, banda ni
   pastilla de frescura, calidad o procedencia en esta pantalla
   (viven en el resumen de Proyectos y en la tarjeta). */
function recetaEnviado(pieza) {
  return (pieza.opciones && pieza.opciones.enviado) || null;
}
function formatearCifraEnviado(valor, formato) {
  if (valor === null || valor === undefined || valor === "") return "—";
  const numero = Number(valor);
  if (!Number.isFinite(numero)) return String(valor);
  if (formato === "moneda") {
    return numero.toLocaleString("es-ES", {
      minimumFractionDigits: 2, maximumFractionDigits: 2,
      useGrouping: "always" }) + " €";
  }
  if (formato === "porcentaje") {
    return numero.toLocaleString("es-ES", {
      minimumFractionDigits: 0, maximumFractionDigits: 2,
      useGrouping: "always" }) + " %";
  }
  return numero.toLocaleString("es-ES", {
    minimumFractionDigits: 0, maximumFractionDigits: 4,
    useGrouping: "always" });
}
/* Un solo formato por naturaleza en tabla, gráfico,
   flujo, indicador, previa y panel inferior (y el mismo que en
   Salida): dinero siempre 2 decimales («410,40 €», nunca
   «410,4 €»), conteo sin decimales, porcentaje como en Salida.*/
function formatearCifraUnica(valor, formato) {
  if (valor === null || valor === undefined || valor === "") return "—";
  const numero = Number(valor);
  if (!Number.isFinite(numero)) return String(valor);
  if (formato === "moneda") {
    return numero.toLocaleString("es-ES", {
      minimumFractionDigits: 2, maximumFractionDigits: 2,
      useGrouping: "always" }) + " €";
  }
  if (formato === "porcentaje") {
    return numero.toLocaleString("es-ES", {
      minimumFractionDigits: 0, maximumFractionDigits: 2,
      useGrouping: "always" }) + " %";
  }
  return numero.toLocaleString("es-ES", {
    minimumFractionDigits: 0,
    maximumFractionDigits: Number.isInteger(numero) ? 0 : 4,
    useGrouping: "always" });
}
function etiquetaEnviado(valor) {
  if (valor === null || valor === undefined || valor === "") {
    return "Sin valor";
  }
  const texto = String(valor);
  const fecha = texto.match(/^(\d{4})-(\d{2})-(\d{2})/);
  if (fecha) return fecha[3] + "/" + fecha[2] + "/" + fecha[1];
  const mes = texto.match(/^(\d{4})-(\d{2})$/);
  if (mes) return mes[2] + "/" + mes[1];
  return texto;
}
function nombreMedidaBanda(columna) {
  /* Nombre de columna en llano para la etiqueta de la cifra:
     «total_de_importe» se lee «Total de importe». */
  const texto = String(columna || "").replaceAll("_", " ").trim();
  return texto ? texto.charAt(0).toUpperCase() + texto.slice(1) : "";
}
function bandaCifras(pieza, pares, formato, receta) {
  /* Banda de cifras grandes: cada grupo es una tarjeta con su
     etiqueta arriba y la cifra debajo, y una línea dice qué
     mide el conjunto con los nombres reales del resultado.
     Sin barra de reparto (eso es el gráfico vecino) y sin
     nota de orden. Tocar una cifra baja su detalle. De una
     pasada: todos los grupos enteros, sin recorte a 5. */
  const visibles = pares;
  const medida = nombreMedidaBanda(receta.columna_valor);
  const grupo = String(receta.columna_etiqueta || "")
    .replaceAll("_", " ").trim();
  const contexto = medida
    ? medida + (grupo ? " por " + grupo : "") + "."
    : "";
  const tarjetas = visibles.map((par) =>
    '<button type="button" class="banda-tarjeta-cifra"' +
    attrsDetalleVista(pieza, "grupo", par.clave || par.etiqueta) +
    ' aria-label="Ver detalle de ' + escapar(par.etiqueta) + ": " +
    escapar(formatearCifraUnica(par.valor, formato)) +
    (contexto ? ". " + escapar(contexto) : "") + '">' +
    '<span class="banda-etiqueta" title="' + escapar(par.etiqueta) +
    '">' + escapar(par.etiqueta) + "</span>" +
    '<span class="banda-cifra">' +
    escapar(formatearCifraUnica(par.valor, formato)) +
    "</span></button>").join("");
  const nota = cuentaEnteraHtml(pares.length, "grupos visibles");
  return (contexto
    ? '<p class="banda-contexto-banda">' + escapar(contexto) + "</p>"
    : "") +
    '<div class="banda-cifras">' + tarjetas + "</div>" + nota;
}

function cuentaEnteraHtml(total, palabra) {
  /* Pastilla de la muestra elegida: todo entero de una pasada,
     con la cuenta dicha, nunca un recorte callado. */
  if (!total) return "";
  return '<p class="enviado-cuenta"><span class="pastilla-cuenta">' +
    total + " de " + total + " " + escapar(palabra) +
    " · sin recorte</span></p>";
}
function valoresDistintosEnviado(filas, columna) {
  const valores = [];
  for (const fila of filas || []) {
    const valor = fila ? fila[columna] : null;
    if (valor === null || valor === undefined || valor === "") continue;
    const texto = String(valor);
    if (!valores.includes(texto)) valores.push(texto);
  }
  return valores;
}
function corteEnviado(receta, columnas, filas) {
  /* Corte ya calculado que la tarjeta puede enseñar: la segunda
     dimensión que trae la tabla (región en región×mes, grupo del
     gráfico) o, en la banda de cifras, sus propios grupos. El
     Dashboard no calcula: solo enseña las filas de ese corte. */
  if (!receta || receta.rol === "texto") return null;
  let columna = receta.columna_corte || null;
  if (!columna && receta.rol === "cifra" &&
      receta.naturaleza !== "cifra_unica" &&
      receta.naturaleza !== "cifra_kpi") {
    columna = receta.columna_etiqueta || null;
  }
  if (!columna && ["reparto", "serie", "tabla"].includes(receta.rol)) {
    for (const candidata of columnas || []) {
      const nombre = candidata.nombre;
      if (!nombre || nombre === receta.columna_etiqueta ||
          nombre === receta.columna_valor) continue;
      const numerica = ["numero", "moneda", "porcentaje", "entero",
        "decimal"].includes(String(candidata.tipo || "").toLowerCase()) ||
        (filas.length > 0 && filas.every((fila) =>
          typeof fila[nombre] === "number"));
      if (numerica) continue;
      if (valoresDistintosEnviado(filas, nombre).length >= 2) {
        columna = nombre;
        break;
      }
    }
  }
  if (!columna) return null;
  const valores = valoresDistintosEnviado(filas, columna);
  if (valores.length < 2) return null;
  const guardado = receta.corte_elegido || null;
  const elegido = guardado && valores.includes(String(guardado))
    ? String(guardado) : null;
  return { columna, valores, elegido,
    caducado: Boolean(guardado && !elegido), guardado };
}
function filtroCorteHtml(pieza, corte) {
  if (!corte) return "";
  const nombre = nombreMedidaBanda(corte.columna) || corte.columna;
  const opciones = ['<option value="">Todo lo enviado</option>']
    .concat(corte.valores.map((valor) =>
      '<option value="' + escapar(valor) + '"' +
      (corte.elegido === valor ? " selected" : "") + ">" +
      escapar(etiquetaEnviado(valor)) + "</option>")).join("");
  const nota = corte.caducado
    ? '<p class="suave enviado-nota">El corte guardado («' +
      escapar(etiquetaEnviado(corte.guardado)) +
      "») ya no viene en el resultado: se enseña todo lo " +
      "enviado.</p>"
    : corte.elegido
      ? '<p class="suave enviado-nota">Corte enseñado: ' +
        escapar(nombre) + " = " +
        escapar(etiquetaEnviado(corte.elegido)) +
        ", de lo ya calculado en el banco. Aquí no se " +
        "recalcula nada.</p>"
      : "";
  return '<div class="filtro-corte"><label class="filtro-corte-etiqueta" ' +
    'for="corte-' + escapar(pieza.id) + '">' + escapar(nombre) +
    ':</label><select id="corte-' + escapar(pieza.id) +
    '" class="filtro-corte-select" data-corte-enviado="' +
    escapar(pieza.id) + '" aria-label="Enseñar solo un corte ya ' +
    'calculado de ' + escapar(nombre) + '">' + opciones +
    "</select></div>" + nota;
}
const COLORES_TARTA = ["#007A8C", "#E69F00", "#087F5B", "#006DAE",
  "#7FB069", "#B5651D", "#6C5CE7", "#C2185B", "#00838F", "#558B2F"];
function porcentajeTarta(valor, total) {
  return (valor / total * 100).toLocaleString("es-ES", {
    minimumFractionDigits: 1, maximumFractionDigits: 1 }) + " %";
}
function tartaHtmlVista(pieza, pares, formato, forma, previa) {
  /* Tarta de verdad: porción completa con etiqueta fuera
     (nombre y porcentaje) y leyenda entera nombre, porcentaje
     y cifra exacta. La porción pequeña se nombra igual: su
     etiqueta se reparte en vertical para no pisarse. */
  const validos = pares.filter((par) =>
    par.valor !== null && par.valor !== undefined &&
    Number.isFinite(Number(par.valor)));
  const total = validos.reduce(
    (suma, par) => suma + Number(par.valor), 0);
  if (!validos.length || total <= 0 ||
      validos.some((par) => Number(par.valor) < 0)) {
    return '<p class="aviso-pieza-enviado">Esto no se puede ' +
      "pintar como tarta: hay cifras negativas o el total no " +
      "suma. Se enseña la lista con sus cifras exactas.</p>" +
      gruposHtmlVista(pieza, pares, formato,
        { orden: "el del resultado conectado", forma: "barras",
          previa, sinCuenta: true });
  }
  const alto = Math.max(280, validos.length * 34 + 40);
  const cx = 190, cy = alto / 2, radio = 96;
  /* «Reparto» es tarta completa; solo rosquilla tapa centro. */
  const interior = forma === "rosquilla" ? 48 : 0;
  let acumulado = 0;
  const porciones = validos.map((par, indice) => {
    const fraccion = Number(par.valor) / total;
    const desde = acumulado; acumulado += fraccion;
    const medio = (desde + fraccion / 2) * 2 * Math.PI - Math.PI / 2;
    return { par, indice, fraccion, desde, hasta: acumulado, medio,
      porcentaje: Number(par.valor) / total * 100 };
  });
  const punto = (angulo, distancia) => [
    cx + distancia * Math.cos(angulo),
    cy + distancia * Math.sin(angulo)];
  const trazos = porciones.map((porcion) => {
    const color = COLORES_TARTA[porcion.indice % COLORES_TARTA.length];
    if (porciones.length === 1) {
      return interior
        ? '<circle cx="' + cx + '" cy="' + cy + '" r="' +
          ((radio + interior) / 2) + '" fill="none" stroke="' +
          color + '" stroke-width="' + (radio - interior) + '"/>'
        : '<circle cx="' + cx + '" cy="' + cy + '" r="' + radio +
          '" fill="' + color + '"/>';
    }
    const a1 = porcion.desde * 2 * Math.PI - Math.PI / 2;
    const a2 = porcion.hasta * 2 * Math.PI - Math.PI / 2;
    const [x1, y1] = punto(a1, radio);
    const [x2, y2] = punto(a2, radio);
    const grande = porcion.fraccion > 0.5 ? 1 : 0;
    if (!interior) {
      return '<path d="M' + cx + "," + cy + " L" + x1.toFixed(1) +
        "," + y1.toFixed(1) + " A" + radio + "," + radio + " 0 " +
        grande + " 1 " + x2.toFixed(1) + "," + y2.toFixed(1) +
        ' Z" fill="' + color + '"><title>' +
        escapar(porcion.par.etiqueta) + ": " +
        escapar(porcentajeTarta(Number(porcion.par.valor), total)) +
        "</title></path>";
    }
    const [ix1, iy1] = punto(a1, interior);
    const [ix2, iy2] = punto(a2, interior);
    return '<path d="M' + x1.toFixed(1) + "," + y1.toFixed(1) +
      " A" + radio + "," + radio + " 0 " + grande + " 1 " +
      x2.toFixed(1) + "," + y2.toFixed(1) + " L" + ix2.toFixed(1) +
      "," + iy2.toFixed(1) + " A" + interior + "," + interior +
      " 0 " + grande + " 0 " + ix1.toFixed(1) + "," + iy1.toFixed(1) +
      ' Z" fill="' + color + '"><title>' +
      escapar(porcion.par.etiqueta) + ": " +
      escapar(porcentajeTarta(Number(porcion.par.valor), total)) +
      "</title></path>";
  }).join("");
  /* Etiquetas de fuera repartidas: cada lado ordenado por su
     altura y separado lo justo para leerse, con su línea. */
  const etiquetas = porciones.map((porcion) => {
    const [bordeX, bordeY] = punto(porcion.medio, radio);
    const derecha = Math.cos(porcion.medio) >= 0;
    return { porcion, bordeX, bordeY, derecha,
      x: cx + (derecha ? radio + 34 : -radio - 34), y: bordeY };
  });
  for (const lado of [true, false]) {
    const delLado = etiquetas.filter((e) => e.derecha === lado)
      .sort((a, b) => a.y - b.y);
    let anterior = 18;
    for (const etiqueta of delLado) {
      etiqueta.y = Math.max(etiqueta.y, anterior);
      anterior = etiqueta.y + 30;
    }
    const exceso = anterior - 30 - (alto - 14);
    if (exceso > 0) {
      for (const etiqueta of delLado) etiqueta.y -= exceso;
    }
  }
  const textos = etiquetas.map(({ porcion, bordeX, bordeY, derecha, x, y }) => {
    const nombre = String(porcion.par.etiqueta);
    const corto = nombre.length > 14 ? nombre.slice(0, 13) + "…" : nombre;
    const ancla = derecha ? "start" : "end";
    const codoX = cx + (derecha ? radio + 16 : -radio - 16);
    return '<polyline class="tarta-guia" points="' +
      bordeX.toFixed(1) + "," + bordeY.toFixed(1) + " " +
      codoX.toFixed(1) + "," + y.toFixed(1) + " " +
      (x + (derecha ? -4 : 4)).toFixed(1) + "," + y.toFixed(1) +
      '"/><text class="tarta-etiqueta" x="' + x.toFixed(1) +
      '" y="' + (y - 2).toFixed(1) + '" text-anchor="' + ancla +
      '">' + escapar(corto) + '</text><text class="tarta-porcentaje" x="' +
      x.toFixed(1) + '" y="' + (y + 14).toFixed(1) +
      '" text-anchor="' + ancla + '">' +
      escapar(porcentajeTarta(Number(porcion.par.valor), total)) +
      "</text>";
  }).join("");
  const leyenda = porciones.map((porcion) => {
    const interiorLeyenda =
      '<span class="tarta-punto" style="background:' +
      COLORES_TARTA[porcion.indice % COLORES_TARTA.length] +
      '" aria-hidden="true"></span>' +
      '<span class="tarta-leyenda-nombre" title="' +
      escapar(porcion.par.etiqueta) + '">' +
      escapar(porcion.par.etiqueta) + "</span>" +
      '<span class="tarta-leyenda-porcentaje">' +
      escapar(porcentajeTarta(Number(porcion.par.valor), total)) +
      '</span><span class="tarta-leyenda-cifra">' +
      escapar(formatearCifraUnica(porcion.par.valor, formato)) +
      "</span>";
    const datos = ' data-tarta-grupo="' + escapar(porcion.par.etiqueta) +
      '" data-tarta-valor="' + escapar(String(porcion.par.valor)) +
      '" data-tarta-porcentaje="' + porcion.porcentaje.toFixed(4) + '"';
    if (previa) {
      return '<li class="tarta-leyenda-fila"' + datos + ">" +
        interiorLeyenda + "</li>";
    }
    return '<li><button type="button" class="tarta-leyenda-fila"' +
      datos + attrsDetalleVista(pieza, "grupo",
        porcion.par.clave || porcion.par.etiqueta) +
      ' aria-label="Ver detalle de ' + escapar(porcion.par.etiqueta) +
      ": " + escapar(porcentajeTarta(Number(porcion.par.valor), total)) +
      ", " + escapar(formatearCifraUnica(porcion.par.valor, formato)) +
      '">' + interiorLeyenda + "</button></li>";
  }).join("");
  const descripcion = "Tarta: " + porciones.map((porcion) =>
    porcion.par.etiqueta + " " +
    porcentajeTarta(Number(porcion.par.valor), total) + " (" +
    formatearCifraUnica(porcion.par.valor, formato) + ")")
    .join(", ") + ".";
  return '<div class="tarta-envoltura"><svg class="tarta-svg" ' +
    'viewBox="-60 0 520 ' + alto + '" role="img" aria-label="' +
    escapar(descripcion) + '">' + trazos + textos + "</svg>" +
    '<ul class="tarta-leyenda">' + leyenda + "</ul></div>" +
    cuentaEnteraHtml(validos.length, "porciones con etiqueta");
}
function contenidoEnviado(pieza) {
  const receta = recetaEnviado(pieza);
  const informe = informeDe(pieza);
  if (!informe) {
    return '<p class="suave">Esta pieza apuntaba a un resultado que ya no ' +
      "está en el proyecto. Quítala del panel o enlaza otra desde " +
      "«Añadir una pieza».</p>";
  }
  const tabla = informe.tabla || { columnas: [], filas: [] };
  const columnas = (tabla.columnas || []).map((c) =>
    typeof c === "string" ? { nombre: c } : c);
  const filas = tabla.filas || [];
  const avisos = avisosEnviadoHtml(informe, receta, columnas, filas);
  if (receta.rol === "texto") {
    return (informe.texto
      ? '<div class="banco-texto-resultado enviado-texto">' +
        textoResultadoHtml(informe.texto) + "</div>"
      : '<p class="suave">Este resultado no trae texto que enseñar.</p>') +
      avisos;
  }
  if (receta.rol === "cifra" &&
      (receta.naturaleza === "cifra_kpi" ||
       informe.clase_dashboard === "cifra")) {
    /* Solo el cable de cifra a la Salida: tarjeta KPI con su
       cifra y su etiqueta en llano, sin clave ni código. La
       procedencia va en su línea «Origen» de la tarjeta. */
    const kpi = informe.cifra_kpi;
    if (!kpi) {
      return '<p class="aviso-pieza-enviado">La pieza trae ' +
        "varias cifras y ninguna manda como total: conecta " +
        "también su tabla o elige en el banco la cifra que " +
        "quieres enseñar. Aquí no se elige a ciegas.</p>" + avisos;
    }
    return '<div class="enviado-cifra-unica banda-cifra-sola kpi-cifra">' +
      '<span class="enviado-cifra-etiqueta banda-etiqueta">' +
      escapar(kpi.etiqueta || pieza.titulo) +
      '</span><span class="enviado-cifra-grande">' +
      escapar(formatearCifraEnviado(kpi.valor,
        kpi.formato || receta.formato || "numero")) +
      "</span></div>" + avisos;
  }
  if (!filas.length) {
    return avisos ||
      '<p class="suave">Este resultado no trae filas que ' +
      "enseñar todavía.</p>";
  }
  const colEtiqueta = receta.columna_etiqueta;
  const colValor = receta.columna_valor;
  const formato = receta.formato || "numero";
  const corte = corteEnviado(receta, columnas, filas);
  const filtro = filtroCorteHtml(pieza, corte);
  const esBanda = receta.rol === "cifra" &&
    receta.naturaleza !== "cifra_unica";
  const filasVisibles = filasFiltroArriba(filas, columnas).filter((f) =>
    !(corte && corte.elegido && !esBanda) ||
    String(f[corte.columna]) === corte.elegido);
  if (!filasVisibles.length) return filtro +
    '<p class="suave">Sin filas con el filtro de arriba.</p>' + avisos;
  const pares = filasVisibles.map((fila) => {
    const base = colEtiqueta
      ? etiquetaEnviado(fila[colEtiqueta]) : pieza.titulo;
    /* Todo lo enviado con corte: cada fila dice también su
       corte, para no mezclar dos cifras con el mismo nombre. */
    const conCorte = corte && !corte.elegido && !esBanda &&
      corte.columna !== colEtiqueta && fila[corte.columna] !== null &&
      fila[corte.columna] !== undefined
      ? base + " · " + etiquetaEnviado(fila[corte.columna]) : base;
    return { etiqueta: conCorte, clave: base,
      valor: colValor ? fila[colValor] : null };
  });
  if (receta.rol === "cifra" && receta.naturaleza === "cifra_unica") {
    /* Etiqueta arriba diciendo qué mide (la columna del
       resultado), cifra grande y la fila como contexto. */
    const par = pares[0];
    const medida = nombreMedidaBanda(colValor);
    const etiqueta = medida || par.etiqueta;
    const contexto = medida && par.etiqueta &&
        par.etiqueta !== pieza.titulo
      ? par.etiqueta : "";
    return '<div class="enviado-cifra-unica banda-cifra-sola">' +
      '<span class="enviado-cifra-etiqueta banda-etiqueta">' +
      escapar(etiqueta) + '</span><span class="enviado-cifra-grande">' +
      escapar(formatearCifraEnviado(par.valor, formato)) + "</span>" +
      (contexto
        ? '<span class="banda-contexto">' + escapar(contexto) +
          "</span>"
        : "") + "</div>" + avisos;
  }
  if (receta.rol === "cifra") {
    if (corte && corte.elegido) {
      const par = pares.find((candidato) =>
        candidato.clave === etiquetaEnviado(corte.elegido) ||
        candidato.etiqueta === corte.elegido);
      if (par) {
        const medida = nombreMedidaBanda(colValor);
        return filtro +
          '<div class="enviado-cifra-unica banda-cifra-sola kpi-cifra">' +
          '<span class="enviado-cifra-etiqueta banda-etiqueta">' +
          escapar(par.etiqueta + (medida ? " · " + medida : "")) +
          '</span><span class="enviado-cifra-grande">' +
          escapar(formatearCifraEnviado(par.valor, formato)) +
          "</span></div>" + avisos;
      }
    }
    return filtro + bandaCifras(pieza, pares, formato, receta) + avisos;
  }
  if (receta.rol === "reparto") {
    /* Tocar el grupo baja el panel inferior con la misma
       cifra; de una pasada, todos los grupos con su cuenta. */
    return filtro + gruposHtmlVista(pieza, pares, formato,
      { orden: "el del resultado conectado",
        forma: receta.forma || "barras" })
      .replace('class="enviado-grupos vista-grupos ',
        'class="enviado-grupos vista-grupos enviado-' + escapar(receta.rol) + ' ')
      + avisos;
  }
  if (receta.rol === "serie" && receta.forma &&
      receta.forma !== "linea") {
    return filtro + gruposHtmlVista(pieza, pares, formato,
      { orden: "el del resultado conectado", forma: receta.forma })
      + avisos;
  }
  if (receta.rol === "serie") {
    const valores = pares.map((par) => Number(par.valor));
    const finitos = valores.filter((v) => Number.isFinite(v));
    if (!finitos.length) return avisos;
    const min = Math.min(...finitos), max = Math.max(...finitos);
    const rango = max - min || 1;
    const puntos = pares.map((par, indice) => {
      const x = pares.length === 1 ? 50
        : 4 + indice * 92 / (pares.length - 1);
      const y = 32 - (Number(par.valor) - min) / rango * 26;
      return { x, y, par };
    });
    const trazo = puntos.map((punto) =>
      punto.x.toFixed(1) + "," + punto.y.toFixed(1)).join(" ");
    const etiquetaSerie = "Serie: " + pares.map((par) =>
      par.etiqueta + " " + formatearCifraEnviado(par.valor, formato)
    ).join(", ") + ".";
    return filtro + cuentaEnteraHtml(pares.length, "puntos visibles") +
      '<div class="enviado-serie" role="img" aria-label="' +
      escapar(etiquetaSerie) + '" aria-describedby="resumen-grafico-' +
      escapar(pieza.id) + '">' +
      '<svg viewBox="0 0 100 40" preserveAspectRatio="none" ' +
      'aria-hidden="true" focusable="false">' +
      '<polyline points="' + trazo + '"/></svg>' +
      '<span class="enviado-serie-extremos"><span>' +
      escapar(pares[0].etiqueta) + " · " +
      escapar(formatearCifraEnviado(pares[0].valor, formato)) +
      "</span><span>" + escapar(pares[pares.length - 1].etiqueta) +
      " · " + escapar(formatearCifraEnviado(
        pares[pares.length - 1].valor, formato)) +
      "</span></span></div>" +
      resumenParesHtml(pieza, pares, formato, "linea") +
      avisos;
  }
  /* Tabla exacta como pieza propia: la tabla tal cual salió de
     Salida, sin fila añadida ni total automático. */
  const cabecera = columnas.map((columna) =>
    '<th scope="col">' + escapar(columna.nombre) + "</th>").join("");
  const cuerpo = filasVisibles.map((fila) => {
    const indiceFila = filas.indexOf(fila);
    return (
    "<tr>" + columnas.map((columna, indiceCol) => {
    const valor = fila[columna.nombre];
    const texto = columna.nombre === colValor
      ? formatearCifraUnica(valor, formato)
      : typeof valor === "number"
        ? formatearCifraUnica(valor,
            formatoColumnaVista(columna.nombre, columnas))
        : valor === null || valor === undefined || valor === ""
          ? "—" : etiquetaEnviado(valor);
    if (indiceCol === 0) {
      return '<td><button type="button" class="vista-fila-boton"' +
        attrsDetalleVista(pieza, "fila", String(indiceFila)) +
        ' aria-label="Ver detalle de la fila ' + escapar(texto) +
        '">' + escapar(texto) + "</button></td>";
    }
    return "<td>" + escapar(texto) + "</td>";
  }).join("") + "</tr>"); }).join("");
  /* El texto del resultado (reglas del árbol, resumen de grupos) va
     encima de su tabla, como en la previa del banco. */
  const textoResultado = informe.texto
    ? '<div class="banco-texto-resultado enviado-texto">' + textoResultadoHtml(informe.texto) + "</div>" : "";
  return textoResultado + filtro +
    '<div class="tabla-envoltura enviado-tabla-envoltura" tabindex="0" ' +
    'role="region" aria-label="Tabla exacta de «' +
    escapar(informe.nombre || pieza.titulo) + '">' +
    '<table class="datos enviado-tabla"><thead><tr>' + cabecera +
    "</tr></thead><tbody>" + cuerpo + "</tbody></table></div>" +
    '<p class="suave enviado-nota">Nada se recalcula aquí: la tabla ' +
    "tal cual salió de Salida." +
    (columnas.length > 6
      ? " Tabla ancha: se recorre de lado dentro de la pieza."
      : "") + "</p>" + avisos;
}
/* (rejilla ordenada): el usuario elige cómo ver un
   resultado mandado desde Salida —tabla exacta, gráfico, mapa
   de flujo o indicador en caliente— al añadir, con previa, y
   cambia el tipo en Editar sin rehacer el Dashboard. La receta
   guardada es vista + columnas/medida; la cifra
   se recalcula del resultado vigente, nunca se guarda pintada.
   Espejo de compatibilidad_vista/vista_elegida del panel.*/
const VISTAS_ENVIADO = [
  { vista: "tabla", nombre: "Tabla", tipo: "tabla",
    que: "La tabla exacta tal cual salió de Salida, sin fila añadida ni total automático." },
  { vista: "grafico", nombre: "Gráfico", tipo: "grafico",
    que: "Barras por grupo con la cifra exacta junto a cada barra." },
  { vista: "banda", nombre: "Cifras por grupo", tipo: "indicador",
    que: "Cada grupo con su cifra grande y su etiqueta; el filtro de la tarjeta enseña un grupo solo." },
  { vista: "flujo", nombre: "Flujo", tipo: "flujo",
    que: "Mapa de flujo: de dónde sale a dónde llega, con la cifra exacta en cada nodo y cada banda." },
  { vista: "indicador", nombre: "Indicador en caliente", tipo: "indicador",
    que: "Una cifra grande que se refresca sola cada minuto releyendo el resultado conectado." },
];
function recetaVista(pieza) {
  return (pieza.opciones && pieza.opciones.vista) || null;
}
function nombreTipoPieza(pieza) {
  const receta = recetaVista(pieza);
  if (receta) {
    const vista = VISTAS_ENVIADO.find((v) => v.vista === receta.vista);
    if (vista) return vista.nombre;
  }
  const enviado = recetaEnviado(pieza);
  if (enviado) {
    return { cifra: "Indicador", reparto: "Gráfico", serie: "Gráfico",
      tabla: "Tabla", texto: "Texto" }[enviado.rol] || "Tabla";
  }
  return { indicador: "Indicador", grafico: "Gráfico", tabla: "Tabla",
    flujo: "Flujo", texto: "Texto", alerta: "Alerta",
    filtro: "Filtro" }[pieza.tipo] || pieza.tipo;
}
const DINERO_VISTA = ["importe", "precio", "coste", "costo",
  "gasto", "ingreso", "facturacion", "salario", "sueldo", "margen",
  "beneficio", "venta", "cobro", "pago", "eur", "euro"];
function formatoColumnaVista(nombre, columnas) {
  const columna = columnas.find((c) => c.nombre === nombre) || {};
  if (columna.tipo === "porcentaje") return "porcentaje";
  const limpio = String(nombre || "").toLowerCase()
    .replace(/[^a-z ]/g, " ");
  return DINERO_VISTA.some((palabra) => limpio.includes(palabra))
    ? "moneda" : "numero";
}
function analisisVista(informe) {
  const tabla = (informe && informe.tabla) || {};
  const columnas = (tabla.columnas || []).map((c) =>
    typeof c === "string" ? { nombre: c } : c);
  const filas = tabla.filas || [];
  const numericas = [], dimensiones = [];
  for (const columna of columnas) {
    const valores = filas.map((f) => f[columna.nombre])
      .filter((v) => v !== null && v !== undefined && v !== "");
    const esNumerica = ["entero", "numero", "porcentaje"]
      .includes(columna.tipo) ||
      (valores.length && valores.every((v) =>
        typeof v === "number" && Number.isFinite(v)));
    (esNumerica ? numericas : dimensiones).push(columna);
  }
  /* La cifra que manda no es un conteo de filas: en un
     descriptivo, «media» manda sobre «filas usadas». */
  const esConteo = (nombre) =>
    /^(filas usadas|ausentes|atípicos|filas|conteo|n)$/i
      .test(String(nombre).trim());
  const medida = numericas.find((c) =>
      /^(media|valor|total|suma)/i.test(String(c.nombre).trim()))
    || numericas.find((c) => !esConteo(c.nombre))
    || numericas[0] || null;
  const formato = medida
    ? formatoColumnaVista(medida.nombre, columnas) : "numero";
  const recetaBase = {
    columna_etiqueta: dimensiones[0] ? dimensiones[0].nombre : null,
    columna_destino: dimensiones[1] ? dimensiones[1].nombre : null,
    columna_valor: medida ? medida.nombre : null,
    formato, forma: "barras", corte_elegido: null,
  };
  const noSumable = () => {
    if (!medida) return null;
    const limpio = String(medida.nombre).toLowerCase()
      .replace(/[^a-z ]/g, " ");
    if (formato === "porcentaje" || medida.tipo === "porcentaje") {
      return "«" + medida.nombre + "» es un porcentaje: no se suma " +
        "entre grupos; míralo en tabla o en gráfico.";
    }
    if (["media", "promedio", "porcentaje", "ratio", "tasa"]
        .some((palabra) => limpio.includes(palabra))) {
      return "«" + medida.nombre + "» es una media o una tasa: " +
        "sumarla entre grupos diría una cifra falsa; míralo en " +
        "tabla o en gráfico.";
    }
    return null;
  };
  const esTexto = informe && (informe.clase_dashboard === "texto" ||
    (informe.texto && !filas.length));
  const salida = {};
  const poner = (vista, motivo, grande) => {
    salida[vista] = motivo
      ? { compatible: false, motivo, receta: null }
      : { compatible: true, motivo: null,
          receta: { ...recetaBase, vista, grande: Boolean(grande) } };
  };
  if (esTexto || !columnas.length || !filas.length) {
    const motivo = esTexto
      ? "Este resultado es un texto: no trae tabla que ver en otro tipo."
      : "Este resultado no trae filas todavía.";
    VISTAS_ENVIADO.forEach((v) => poner(v.vista, motivo));
    return { columnas, filas, numericas, dimensiones, medida,
      formato, compat: salida };
  }
  poner("tabla", null, columnas.length > 2);
  poner("grafico", !dimensiones.length
    ? "El gráfico necesita una columna de grupos (canal, provincia, mes…) y este resultado no la trae."
    : !medida
      ? "El gráfico necesita una cifra que repartir y este resultado no trae ninguna columna de cifra."
      : null);
  /* Banda: nace del catálogo; media o tasa no se suma. */
  poner("banda", !dimensiones.length
    ? "Las cifras por grupo necesitan una columna de grupos (región, canal, mes…) y este resultado no la trae."
    : !medida ? "Las cifras por grupo necesitan una cifra que enseñar y este resultado no trae ninguna columna de cifra."
      : noSumable(), true);
  if (dimensiones.length < 2) {
    poner("flujo", "El mapa de flujo necesita dos columnas de grupos " +
      "(de dónde sale y a dónde llega, como canal y estado de cobro) " +
      "y este resultado solo trae " +
      (dimensiones.length ? "una." : "ninguna."));
  } else if (!medida) {
    poner("flujo", "El mapa de flujo necesita una cifra sumable que " +
      "lleven las bandas y este resultado no trae ninguna.");
  } else {
    let motivo = noSumable();
    if (!motivo && filas.some((f) =>
        typeof f[medida.nombre] === "number" && f[medida.nombre] < 0)) {
      motivo = "«" + medida.nombre + "» trae valores negativos: una " +
        "banda no puede llevar menos que nada; míralo en tabla o en gráfico.";
    }
    if (!motivo) {
      const origen = dimensiones[0].nombre;
      const destino = dimensiones[1].nombre;
      const nodos = new Set();
      const bandas = new Set();
      filas.forEach((f) => {
        nodos.add(String(f[origen])); nodos.add(String(f[destino]));
        bandas.add(String(f[origen]) + "|" + String(f[destino]));
      });
      if (nodos.size > 12 || bandas.size > 24) {
        motivo = "Serían " + nodos.size + " nodos y " + bandas.size +
          " bandas: demasiados para leer el flujo de un vistazo; " +
          "agrupa el resultado en Salida o míralo en tabla.";
      }
    }
    poner("flujo", motivo, true);
  }
  poner("indicador", !medida
    ? "El indicador en caliente necesita una cifra que sumar y este resultado no trae ninguna columna de cifra."
    : filas.length === 1 ? null : noSumable());
  return { columnas, filas, numericas, dimensiones, medida,
    formato, compat: salida };
}
function etiquetaValorVista(valor) {
  return valor === null || valor === undefined || valor === ""
    ? "Sin valor" : etiquetaEnviado(valor);
}
function vistaDatosVista(informe, receta) {
  const analisis = analisisVista(informe);
  const columnas = analisis.columnas, filas = filasFiltroArriba(analisis.filas, columnas);
  if (!receta.columna_valor && analisis.medida) {
    receta.columna_valor = analisis.medida.nombre;
    receta.formato = analisis.formato;
  }
  const formato = receta.formato || "numero";
  if (receta.vista === "tabla") {
    return { columnas, filas, formato,
      columna_valor: receta.columna_valor };
  }
  if (receta.vista === "grafico") {
    const grupos = new Map();
    filas.forEach((fila) => {
      const valor = fila[receta.columna_valor];
      if (typeof valor !== "number" || !Number.isFinite(valor)) return;
      const etiqueta = etiquetaValorVista(fila[receta.columna_etiqueta]);
      grupos.set(etiqueta, (grupos.get(etiqueta) || 0) + valor);
    });
    const pares = [...grupos.entries()]
      .map(([etiqueta, valor]) => ({ etiqueta, valor }))
      .sort((a, b) => b.valor - a.valor);
    return { pares, formato, orden: "por cifra, de mayor a menor" };
  }
  if (receta.vista === "banda") {
    const grupos = new Map();
    filas.forEach((fila) => {
      const valor = fila[receta.columna_valor];
      if (typeof valor !== "number" || !Number.isFinite(valor)) return;
      const etiqueta = etiquetaValorVista(fila[receta.columna_etiqueta]);
      grupos.set(etiqueta, (grupos.get(etiqueta) || 0) + valor);
    });
    const pares = [...grupos.entries()].map(([etiqueta, valor]) => ({ etiqueta, valor }));
    const elegido = receta.corte_elegido || null;
    return { pares, formato, orden: "el del resultado conectado",
      corte: { columna: receta.columna_etiqueta, guardado: elegido,
        valores: pares.map((par) => par.etiqueta),
        elegido: elegido && grupos.has(elegido) ? elegido : null,
        caducado: Boolean(elegido && !grupos.has(elegido)) } };
  }
  if (receta.vista === "flujo") {
    const bandasMap = new Map();
    filas.forEach((fila) => {
      const valor = fila[receta.columna_valor];
      if (typeof valor !== "number" || !Number.isFinite(valor)) return;
      const origen = etiquetaValorVista(fila[receta.columna_etiqueta]);
      const destino = etiquetaValorVista(fila[receta.columna_destino]);
      const clave = origen + "\u0000" + destino;
      const previa = bandasMap.get(clave) ||
        { origen, destino, valor: 0 };
      previa.valor += valor;
      bandasMap.set(clave, previa);
    });
    const bandas = [...bandasMap.values()]
      .sort((a, b) => b.valor - a.valor);
    const sumas = (campo) => {
      const mapa = new Map();
      bandas.forEach((banda) => mapa.set(banda[campo],
        (mapa.get(banda[campo]) || 0) + banda.valor));
      return [...mapa.entries()]
        .map(([etiqueta, valor]) => ({ etiqueta, valor }))
        .sort((a, b) => b.valor - a.valor);
    };
    return { bandas, origenes: sumas("origen"),
      destinos: sumas("destino"), formato };
  }
  const valor = filas.reduce((suma, fila) => {
    const v = fila[receta.columna_valor];
    return suma + (typeof v === "number" && Number.isFinite(v) ? v : 0);
  }, 0);
  return { valor, formato };
}
function tituloVistaVista(informe, receta) {
  const nombre = (informe && informe.nombre) || "Resultado enviado";
  if (receta.vista === "grafico") {
    return "Reparto por " +
      String(receta.columna_etiqueta || "grupo").replaceAll("_", " ");
  }
  if (receta.vista === "banda") {
    return "Cifras por " +
      String(receta.columna_etiqueta || "grupo").replaceAll("_", " ");
  }
  if (receta.vista === "banda") {
    const grupos = new Map();
    filas.forEach((fila) => {
      const valor = fila[receta.columna_valor];
      if (typeof valor !== "number" || !Number.isFinite(valor)) return;
      const etiqueta = etiquetaValorVista(fila[receta.columna_etiqueta]);
      grupos.set(etiqueta, (grupos.get(etiqueta) || 0) + valor);
    });
    const pares = [...grupos.entries()].map(([etiqueta, valor]) => ({ etiqueta, valor }));
    const elegido = receta.corte_elegido || null;
    return { pares, formato, orden: "el del resultado conectado",
      corte: { columna: receta.columna_etiqueta, guardado: elegido,
        valores: pares.map((par) => par.etiqueta),
        elegido: elegido && grupos.has(elegido) ? elegido : null,
        caducado: Boolean(elegido && !grupos.has(elegido)) } };
  }
  if (receta.vista === "flujo") {
    return "Del " + String(receta.columna_etiqueta || "origen")
      .replaceAll("_", " ") + " al " +
      String(receta.columna_destino || "destino").replaceAll("_", " ");
  }
  return nombre;
}
function huecoRejillaVista(grande) {
  /* Rejilla ordenada: tarjeta uniforme 6x4, grande = dos
     huecos (12x4) declarado; lo ya colocado no se recoloca.*/
  const ancho = grande ? 12 : 6, alto = 4;
  const ocupadas = piezas().map((p) => p.posicion);
  const libre = (x, y) => !ocupadas.some((o) =>
    x < o.x + o.ancho && o.x < x + ancho &&
    y < o.y + o.alto && o.y < y + alto);
  const fondo = ocupadas.reduce(
    (max, o) => Math.max(max, o.y + o.alto), 0);
  for (let y = 0; y <= fondo + alto; y += alto) {
    for (const x of (grande ? [0] : [0, 6])) {
      if (libre(x, y)) return { x, y, ancho, alto };
    }
  }
  return { x: 0, y: fondo, ancho, alto };
}
function attrsDetalleVista(pieza, clase, clave, previa) {
  if (previa) return "";
  return ' data-vista-detalle="' + escapar(pieza.id) + "|" + clase +
    "|" + escapar(encodeURIComponent(clave)) + '"';
}
function gruposHtmlVista(pieza, pares, formato, opciones) {
  const opts = opciones || {};
  /* De una pasada: todos los grupos enteros, sin recorte a 5
     ni botón para ver el resto; la tarjeta crece. */
  const visibles = pares;
  const maximo = Math.max(...pares.map((par) =>
    Math.abs(Number(par.valor) || 0)), 0) || 1;
  const filasHtml = visibles.map((par) => {
    const ancho = Math.max(2,
      Math.abs(Number(par.valor) || 0) / maximo * 100);
    const interior = '<span class="enviado-grupo-etiqueta" title="' +
      escapar(par.etiqueta) + '">' + escapar(par.etiqueta) + "</span>" +
      '<span class="enviado-grupo-cifra">' +
      escapar(formatearCifraUnica(par.valor, formato)) + "</span>" +
      '<span class="enviado-barra" aria-hidden="true">' +
      '<span class="enviado-barra-relleno" style="width:' +
      ancho.toFixed(1) + '%"></span></span>';
    if (opts.previa) {
      return '<div class="enviado-grupo">' + interior + "</div>";
    }
    return '<button type="button" class="enviado-grupo vista-grupo-boton"' +
      attrsDetalleVista(pieza, "grupo", par.clave || par.etiqueta) +
      ' aria-label="Ver detalle de ' + escapar(par.etiqueta) + ": " +
      escapar(formatearCifraUnica(par.valor, formato)) + '">' +
      interior + "</button>";
  }).join("");
  const nota = (opts.sinCuenta ? ""
      : cuentaEnteraHtml(pares.length, "grupos visibles")) +
    (opts.orden
      ? '<p class="suave enviado-nota">Orden: ' + opts.orden + ".</p>"
      : "");
  /* Cambiar el gráfico: misma cifra exacta y mismo
     formato en cada forma; la lista con detalle queda siempre
     entera y solo la tarta reparte el total en porcentajes. */
  const forma = opts.forma || "barras";
  let visual = "";
  if (forma === "columnas" && visibles.length) {
    visual = '<div class="edicion-columnas" aria-hidden="true">' +
      visibles.map((par) =>
        '<span class="edicion-columna"><span class="edicion-columna-relleno" ' +
        'style="height:' + Math.max(4,
          Math.abs(Number(par.valor) || 0) / maximo * 100).toFixed(1) +
        '%"></span><span class="edicion-columna-etiqueta">' +
        escapar(par.etiqueta) + "</span></span>").join("") + "</div>";
  } else if (forma === "linea" && visibles.length > 1) {
    const valores = visibles.map((par) => Number(par.valor) || 0);
    const min = Math.min(...valores, 0), max = Math.max(...valores, 0);
    const rango = (max - min) || 1;
    const puntos = valores.map((valor, i) =>
      (i / (valores.length - 1) * 96 + 2).toFixed(1) + "," +
      (92 - (valor - min) / rango * 84).toFixed(1)).join(" ");
    visual = '<svg class="edicion-linea" viewBox="0 0 100 100" ' +
      'preserveAspectRatio="none" aria-hidden="true">' +
      '<polyline points="' + puntos + '" fill="none" ' +
      'stroke="currentColor" stroke-width="2.5" ' +
      'vector-effect="non-scaling-stroke"/></svg>';
  } else if (["reparto", "tarta", "rosquilla"].includes(forma) &&
      visibles.length) {
    /* Tarta de verdad con etiqueta fuera y leyenda entera;
       la lista de barras no se duplica debajo. */
    return resumenParesHtml(pieza, pares, formato, forma) +
      tartaHtmlVista(pieza, pares, formato, forma, opts.previa);
  }
  const lista = '<div class="enviado-grupos vista-grupos edicion-forma-' +
    forma + '" role="group" aria-label="Gráfico «' +
    escapar(pieza.titulo) + '»" aria-describedby="resumen-grafico-' +
    escapar(pieza.id) + '">' + filasHtml + "</div>";
  /* Forma y lista de cifras lado a lado, no
     apiladas: en una pieza de alto 4 la forma se ve entera
     sin scroll interno de la pieza. */
  return resumenParesHtml(pieza, pares, formato, forma,
      visibles.length) + nota + (visual
    ? '<div class="edicion-forma-fila">' + visual + lista + "</div>"
    : lista);
}
