"use strict";
/* ---------- Lienzo ---------- */
function ordenLectura(lista) {
  return [...lista].sort((a, b) =>
    a.posicion.y - b.posicion.y || a.posicion.x - b.posicion.x);
}
function bandaPieza(pieza) {
  /* Banda de lectura «De una pasada»: alertas, cifras,
     gráficos y resto. Dentro de cada banda manda el orden
     de lectura guardado; entre bandas, las cifras abren y
     los gráficos van debajo, enteros. */
  const rol = (recetaEnviado(pieza) || {}).rol;
  if (pieza.tipo === "alerta") return 0;
  if (pieza.tipo === "indicador" || rol === "cifra") return 1;
  if (pieza.tipo === "grafico" || pieza.tipo === "flujo" ||
      rol === "reparto" || rol === "serie") return 2;
  return 3;
}
function esGraficoPieza(pieza) {
  return bandaPieza(pieza) === 2;
}
function esCifraSolaPieza(pieza) {
  /* Tarjeta de una sola cifra grande (KPI por cable, cifra
     única o grupo elegido de la banda): su contenido es
     etiqueta y cifra, no una lista que crezca con los datos. */
  const receta = recetaEnviado(pieza) || {};
  if (receta.rol === "cifra") {
    return receta.naturaleza === "cifra_kpi" ||
      receta.naturaleza === "cifra_unica" ||
      Boolean(receta.corte_elegido);
  }
  const vista = recetaVista(pieza) || {};
  if (vista.vista === "banda" || vista.vista === "indicador") {
    return vista.vista === "indicador" ||
      Boolean(vista.corte_elegido);
  }
  return pieza.tipo === "indicador" && !receta.rol;
}
function esTablaPieza(pieza) {
  const rol = (recetaEnviado(pieza) || {}).rol;
  const vista = (recetaVista(pieza) || {}).vista;
  return pieza.tipo === "tabla" || rol === "tabla" ||
    vista === "tabla";
}
function cuantosDatosPieza(pieza) {
  const datos = pieza.datos || {};
  const informe = pieza.informe_id ? informeDe(pieza) : null;
  const filasInforme = informe && informe.tabla
    ? (informe.tabla.filas || []).length : 0;
  return Math.max(
    (datos.puntos || []).length, (datos.pares || []).length,
    (datos.filas || []).length, (datos.bandas || []).length,
    filasInforme);
}
function gruposVisiblesPieza(pieza) {
  /* Grupos que la tarjeta enseña de verdad: con un corte
     puesto son solo los de ese corte ya calculado, no todas
     las filas enviadas; sin corte, todas. */
  const receta = recetaEnviado(pieza) || {};
  const informe = pieza.informe_id ? informeDe(pieza) : null;
  const filas = (informe && informe.tabla
    ? informe.tabla.filas : null) || [];
  if (filas.length && receta.corte_elegido) {
    if (receta.rol === "cifra") return 1;
    const corte = typeof corteEnviado === "function"
      ? corteEnviado(receta,
          (informe.tabla && informe.tabla.columnas) || [], filas)
      : null;
    if (corte && corte.elegido &&
        corte.columna !== receta.columna_etiqueta) {
      const visibles = filas.filter((fila) =>
        String(fila[corte.columna]) === corte.elegido).length;
      if (visibles) return visibles;
    }
  }
  if (filas.length) return filas.length;
  return cuantosDatosPieza(pieza);
}
function altoGraficoPieza(pieza) {
  /* El alto de lectura se adapta a los grupos visibles:
     más grupos, más alto, para que el gráfico se vea entero
     de una pasada sin desplazar dentro de la pieza y sin
     hueco cuando el corte enseña menos grupos que el total
     enviado. Solo es la vista; lo guardado no se reescribe. */
  const receta = recetaEnviado(pieza) || {};
  if (receta.rol === "reparto" || receta.rol === "serie") {
    const cuantos = Math.max(1, gruposVisiblesPieza(pieza));
    const movil = window.innerWidth <= 760;
    if (["tarta", "rosquilla", "reparto"].includes(receta.forma)) {
      const px = movil ? 330 + 44 * cuantos : 260 + 48 * cuantos;
      return Math.max(6, Math.ceil(px / 64));
    }
    if (receta.rol === "serie" &&
        (!receta.forma || receta.forma === "linea")) {
      return Math.max(6, Math.min(8, pieza.posicion.alto || 6));
    }
    const px = 190 + 54 * cuantos;
    return Math.max(5, Math.ceil(px / 64));
  }
  const cuantos = cuantosDatosPieza(pieza);
  const segunDatos = cuantos <= 3 ? 4 : cuantos <= 5 ? 5
    : cuantos <= 8 ? 6 : 7;
  return Math.max(pieza.posicion.alto, segunDatos);
}
function reflujoBandasPieza(lista) {
  /* Rejilla ordenada en lectura: cifras arriba, gráficos
     debajo en rejilla (uno solo a todo ancho; varios, dos
     por fila y el último impar a todo ancho) y el resto
     debajo. Solo es la vista: la posición guardada no se
     reescribe y al editar se ve lo guardado. Sin cifras o
     sin gráficos no hay banda que ordenar y se respeta
     lo guardado tal cual. */
  const graficos = lista.filter(esGraficoPieza);
  if (!graficos.length) return lista;
  const cifras = lista.filter((pieza) =>
    bandaPieza(pieza) === 1);
  const ordenadas = lista.map((pieza, indice) => ({ pieza, indice }))
    .sort((a, b) => bandaPieza(a.pieza) - bandaPieza(b.pieza) ||
      a.indice - b.indice)
    .map(({ pieza }) => pieza);
  const vista = [];
  let x = 0;
  let y = 0;
  let altoFila = 0;
  let indiceGrafico = 0;
  const cerrarFila = () => {
    if (x) { y += altoFila; x = 0; altoFila = 0; }
  };
  for (const pieza of ordenadas) {
    const banda = bandaPieza(pieza);
    let ancho;
    let alto = pieza.posicion.alto;
    if (banda === 0) {
      ancho = 12;
    } else if (banda === 1) {
      ancho = cifras.length === 1
        ? 12 : Math.min(pieza.posicion.ancho, 6);
      /* La cifra sola se ajusta a su contenido también en un
         panel guardado con alto de más: es solo esta vista de
         una pasada, la posición guardada del lienzo libre no
         se reescribe y al editar se ve lo guardado. Si el
         contenido pide más (filtro, etiqueta larga), el
         ajuste de alto en lectura la hace crecer lo justo. */
      if (esCifraSolaPieza(pieza)) alto = Math.min(alto, 4);
    } else if (banda === 2) {
      indiceGrafico += 1;
      ancho = graficos.length === 1 ||
          (indiceGrafico === graficos.length &&
            graficos.length % 2 === 1)
        ? 12 : 6;
      alto = altoGraficoPieza(pieza);
    } else if (esTablaPieza(pieza) || pieza.tipo === "texto") {
      ancho = 12;
      alto = Math.max(alto, 4);
    } else {
      ancho = pieza.posicion.ancho;
    }
    if (x + ancho > 12) cerrarFila();
    vista.push({ ...pieza, posicion: { x, y, ancho, alto } });
    x += ancho;
    altoFila = Math.max(altoFila, alto);
    if (x >= 12) cerrarFila();
  }
  return vista;
}
function reflujoMovilBanda(lista) {
  /* En móvil las cifras se leen de una pasada en dos
     columnas, en el mismo orden que en PC (el de lectura):
     las piezas indicador estrechas se emparejan a media
     anchura y el resto va a todo ancho en ese orden. Solo
     es la vista: la posición guardada no se reescribe. Un
     indicador ancho guardado se respeta a todo ancho, y la
     pieza cifra enviada no se empareja: su banda interna
     ya va en dos columnas. */
  const vista = [];
  let x = 0;
  let y = 0;
  let altoFila = 0;
  const cerrarFila = () => {
    if (x) { y += altoFila; x = 0; altoFila = 0; }
  };
  for (const pieza of lista) {
    /* La banda de cifras enviada no se empareja: su banda
       interna ya va en dos columnas a todo ancho. */
    const empareja = pieza.tipo === "indicador" &&
      pieza.posicion.ancho <= 6 &&
      (recetaEnviado(pieza) || {}).rol !== "cifra";
    /* Tras el reflujo de una pasada, la cifra sola también
       en móvil se ajusta a su contenido aunque el panel
       guardado traiga alto de más (solo la vista). */
    const altoCifra = PD.reflujoPieza && esCifraSolaPieza(pieza)
      ? Math.min(pieza.posicion.alto, 4) : pieza.posicion.alto;
    if (empareja) {
      vista.push({ ...pieza, movil_cifra_par: true,
        posicion: { x, y, ancho: 6, alto: altoCifra } });
      x += 6;
      altoFila = Math.max(altoFila, altoCifra);
      if (x >= 12) cerrarFila();
    } else {
      cerrarFila();
      const alto = esGraficoPieza(pieza)
        ? altoGraficoPieza(pieza) : altoCifra;
      vista.push({ ...pieza,
        posicion: { x: 0, y, ancho: 12, alto } });
      y += alto;
    }
  }
  return vista;
}
function ajustarAltoCorteEnVivo(pieza) {
  /* Al elegir el corte en la tarjeta, el alto se ajusta en
     vivo igual que al guardar y reabrir: se reaplican las
     posiciones de vista de una pasada (gráfico según los
     grupos visibles tras el corte, cifra sola ajustada a su
     contenido) sobre la rejilla que se está mirando, en PC
     y en móvil, y las vecinas quedan donde quedarían al
     reabrir, sin hueco de miles de píxeles bajo la tarjeta
     hasta recargar. Solo es la vista de lectura: la
     posición guardada del lienzo libre no se reescribe y
     editando no se toca la rejilla, que ahí manda lo
     guardado. El contenido de las vecinas no se repinta:
     solo se mueven en la rejilla. */
  const zona = $("dashboard-lienzo");
  if (!zona || !PD.rejilla || PD.editando) return;
  const modo = definicion().modo_vista;
  const movil = window.innerWidth <= 760;
  if (modo === "historia" || (!PD.reflujoPieza && !movil)) return;
  let lista = ordenLectura(piezas());
  if (modo === "mando") {
    const ordenadas = [...piezas()].sort((a, b) =>
      (b.tipo === "alerta") - (a.tipo === "alerta") ||
      a.posicion.y - b.posicion.y || a.posicion.x - b.posicion.x);
    let x = 0; let y = 0; let altoFila = 0;
    lista = ordenadas.map((piezaMando) => {
      const ancho = piezaMando.tipo === "alerta"
        ? 12 : piezaMando.posicion.ancho;
      if (x + ancho > 12) { x = 0; y += altoFila; altoFila = 0; }
      const vista = { ...piezaMando, posicion: {
        x, y, ancho, alto: piezaMando.posicion.alto } };
      x += ancho; altoFila = Math.max(altoFila, piezaMando.posicion.alto);
      return vista;
    });
  }
  if (modo === "panel") lista = reflujoBandasPieza(lista);
  if (movil) lista = reflujoMovilBanda(lista);
  const items = new Map(
    [...zona.querySelectorAll(".grid-stack-item")].map((item) =>
      [item.getAttribute("gs-id"), item]));
  /* Sin transición durante el ajuste: medir el contenido a
     mitad de animación sumaba filas sin fin, y la posición
     de reapertura es el estado final, sin hueco ni recorte
     intermedio que se vea. */
  zona.classList.add("ajustando-celda");
  let enLote = false;
  try {
    if (PD.rejilla.batchUpdate) {
      PD.rejilla.batchUpdate();
      enLote = true;
    }
    for (const vista of lista) {
      const item = items.get(vista.id);
      if (!item) continue;
      const nodo = item.gridstackNode || {};
      const destino = { x: vista.posicion.x, y: vista.posicion.y,
        w: vista.posicion.ancho, h: vista.posicion.alto };
      if (nodo.x === destino.x && nodo.y === destino.y &&
          nodo.w === destino.w && nodo.h === destino.h) continue;
      /* La tarjeta del corte vuelve a medirse desde su alto
         de vista: la firma de la expansión anterior era del
         corte anterior y no debe frenar el ajuste nuevo. En
         las vecinas solo se suelta la espera de animación;
         su firma sigue impidiendo crecer sin fin y la cifra
         sola vecina recupera su alto en esta misma pasada,
         sin salto visible. */
      delete item.dataset.bandaCreciendoHasta;
      if (vista.id === pieza.id) {
        delete item.dataset.bandaFirmaAlto;
        delete item.dataset.bandaDestinoAlto;
      }
      try { PD.rejilla.update(item, destino); } catch (e) { /* sin rejilla viva */ }
    }
    if (enLote) {
      PD.rejilla.batchUpdate(false);
      enLote = false;
    }
    void zona.offsetHeight;
    /* Si el contenido pide más que el alto de vista (filtro,
       nota del corte, procedencia, leyenda), la tarjeta
       crece lo justo en esta misma pasada, como al reabrir,
       empujando a las vecinas que estorban en vez de
       dejarlas tapadas. */
    expandirEnviadoMovil(zona);
    void zona.offsetHeight;
  } finally {
    if (enLote) {
      try { PD.rejilla.batchUpdate(false); } catch (e) { /* sin rejilla viva */ }
    }
    zona.classList.remove("ajustando-celda");
  }
  PD.filasRejilla = lista.reduce((max, vista) =>
    Math.max(max, vista.posicion.y + vista.posicion.alto), 0);
  PD.filasPrimeraPantalla =
    filasPrimeraPantalla(lista) || PD.filasRejilla;
  declararUnaPantalla(zona);
  requestAnimationFrame(() => {
    for (const grafico of PD.graficos) {
      try { grafico.resize(); } catch (e) { /* ya fuera */ }
    }
    ajustarTotalesVisibles();
    declararUnaPantalla(zona);
  });
  /* Y asentado el encogido: si el panel vuelve a caber en
     una pantalla, el aviso «Panel largo» no queda heredado
     del corte anterior con todo lo enviado. */
  setTimeout(() => declararUnaPantalla(zona), 1000);
}
function reordenarRejillaPorPantalla() {
  /* Tras mover/redimensionar con el asa, el DOM sigue el orden
     visual fila a fila sin repintar (GridStack coloca por
     posición, no por orden DOM). */
  const rejilla = $("dashboard-rejilla");
  if (!rejilla) return;
  const items = [...rejilla.querySelectorAll(
    ":scope > .grid-stack-item")];
  const ordenados = items.slice().sort((a, b) => {
    const pa = piezaPorId(a.getAttribute("gs-id"));
    const pb = piezaPorId(b.getAttribute("gs-id"));
    if (!pa || !pb) return 0;
    return pa.posicion.y - pb.posicion.y ||
      pa.posicion.x - pb.posicion.x;
  });
  ordenados.forEach((item) => rejilla.appendChild(item));
}
function capitulosHistoria() {
  /* La historia se lee en capítulos siempre: si el panel trae
     textos de capítulo («1 · Qué pasó») mandan ellos; si no, el
     modo agrupa las piezas genéricas por la pregunta que responden. */
  const lista = ordenLectura(piezas());
  const esCapitulo = (pieza) =>
    pieza.tipo === "texto" && /^\d+\s*·/.test(pieza.titulo);
  if (lista.some(esCapitulo)) {
    const capitulos = [];
    // Un capítulo de texto sin piezas detrás también se lee: su
    // título y su intro son contenido (plantilla historia). Solo el
    // «Resumen» inicial vacío, antes del primer capítulo, no sale.
    let actual = { titulo: "Resumen", intro: "", piezas: [], deCapitulo: false };
    for (const pieza of lista) {
      if (esCapitulo(pieza)) {
        if (actual.deCapitulo || actual.piezas.length) capitulos.push(actual);
        actual = {
          titulo: pieza.titulo.replace(/^\d+\s*·\s*/, ""),
          intro: (pieza.datos && pieza.datos.texto) || "",
          piezas: [],
          deCapitulo: true,
        };
      } else {
        actual.piezas.push(pieza);
      }
    }
    if (actual.deCapitulo || actual.piezas.length) capitulos.push(actual);
    return capitulos;
  }
  const grupos = [
    ["Qué pasó", "Alertas y cifras con su comparación, primero.", ["alerta", "indicador"]],
    ["Por qué", "La evolución y el reparto que lo explican.", ["grafico"]],
    ["Qué mirar", "Conclusiones y lo que pide acción.", ["texto"]],
    ["El detalle", "La tabla donde se comprueba que las cifras cuadran.", ["tabla", "filtro"]],
  ];
  const usadas = new Set();
  const capitulos = grupos.map(([titulo, intro, tipos]) => {
    const delGrupo = lista.filter((pieza) => tipos.includes(pieza.tipo));
    delGrupo.forEach((pieza) => usadas.add(pieza.id));
    return { titulo, intro, piezas: delGrupo };
  }).filter((capitulo) => capitulo.piezas.length);
  const resto = lista.filter((pieza) => !usadas.has(pieza.id));
  if (resto.length) {
    capitulos.push({ titulo: "El detalle", intro: "", piezas: resto });
  }
  return capitulos;
}
/* Compacto siempre que la pantalla no da la celda completa:
   el contenido no compacto solo cabe con celda 76 (indicador
   necesita ~135 px de pieza); con celda 57 —1366×768 sin banda
   «falta R», el caso normal— cortaba nota, mapa, detalle y
   top 10. La reserva de pie (20)
   cubre el relleno bajo el lienzo: sin ella scrollH medía
   777-778 a 768 de alto (Extra). */
const RESERVA_PIE_LIENZO = 20;
function techoCeldaLienzo() {
  return definicion().modo_vista === "mando" ? 52
    : Math.round(76 * (definicion().zoom || 1));
}
function celdaEsCompacta(celda) {
  return celda < techoCeldaLienzo() || celda <= 56;
}
/* Filas de la primera pantalla: el
   armazón cierra en detalle/alertas (10 filas); las piezas
   añadidas debajo hacen el panel largo declarado, pero no
   encogen la celda ni empujan el detalle bajo el pliegue
   cuando la banda «Falta R» está puesta. */
function filasPrimeraPantalla(lista) {
  const total = (lista || []).reduce((max, pieza) =>
    Math.max(max, pieza.posicion.y + pieza.posicion.alto), 0);
  if (!total) return 0;
  const cierre = (lista || [])
    .filter((pieza) => pieza.opciones && pieza.opciones.arranque &&
      ["detalle", "alertas"].includes(pieza.opciones.arranque.rol))
    .concat((lista || []).filter((pieza) =>
      pieza.opciones && pieza.opciones.enviado &&
      pieza.opciones.enviado.rol === "tabla").slice(0, 1))
    .reduce((max, pieza) =>
      Math.max(max, pieza.posicion.y + pieza.posicion.alto), 0);
  if (cierre) return Math.min(total, Math.min(cierre, 12));
  return Math.min(total, 10);
}
/* Cuánto hay que subir la celda para que ninguna tarjeta
   compacta recorte su contenido (scrollHeight > clientHeight
   con overflow hidden). Las piezas con scroll interno propio
   (tabla, desglose) miden sh == ch: su contenido se alcanza
   dentro y no fuerzan la subida. */
function subidaPorRecorte(zona, filasPrimera) {
  let subida = 0;
  zona.querySelectorAll(".pieza-dashboard").forEach((pieza) => {
    if (pieza.classList.contains("vista-ampliada")) return;
    /* Solo la primera pantalla fuerza la celda: una
       pieza añadida bajo el pliegue se lee bajando y su
       recorte no empuja el detalle fuera de pantalla. */
    const itemPrevio = pieza.closest(".grid-stack-item");
    const nodoPrevio = itemPrevio && itemPrevio.gridstackNode;
    const yPrevia = nodoPrevio
      ? nodoPrevio.y
      : parseInt((itemPrevio &&
          itemPrevio.getAttribute("gs-y")) || "0", 10) || 0;
    if (filasPrimera && yPrevia >= filasPrimera) return;
    /* Alerta e indicador desbordan con
       overflow visible y scrollHeight de la tarjeta no lo
       veía: se mide el fondo real del contenido. */
    let fondoContenido = pieza.getBoundingClientRect().top;
    pieza.querySelectorAll(
      ".pieza-alerta,.indicador-nota,.pieza-cuerpo,.resumen-grafico," +
      ".pieza-cuerpo>.tabla-envoltura")
      .forEach((nodo) => {
        fondoContenido = Math.max(
          fondoContenido, nodo.getBoundingClientRect().bottom);
      });
    const desborde = Math.ceil(
      fondoContenido - pieza.getBoundingClientRect().bottom);
    const deficit = Math.max(
      pieza.scrollHeight - pieza.clientHeight, desborde);
    if (deficit <= 1) return;
    const item = pieza.closest(".grid-stack-item");
    const nodo = item && item.gridstackNode;
    const alto = Math.max(1,
      (nodo && nodo.h) ||
      parseInt((item && item.getAttribute("gs-h")) || "2", 10) || 2);
    subida = Math.max(subida, Math.ceil((deficit + 2) / alto));
  });
  return subida;
}
function ajustarCeldaLienzo(zona) {
  if (!PD.rejilla || PD.editando || !PD.filasRejilla || !zona) return;
  /* Top absoluto: con la página desplazada (salir de edición
     tras duplicar) el top relativo era negativo y la celda
     nacía a techo 76, panel largo y aviso heredado (Extra). */
  const disponible = window.innerHeight -
    (zona.getBoundingClientRect().top + window.scrollY) -
    RESERVA_PIE_LIENZO;
  const techo = techoCeldaLienzo();
  const filasPrimera = PD.filasPrimeraPantalla || PD.filasRejilla;
  /* De una pasada: la celda legible no se encoge para caber
     en una pantalla ni compacta el gráfico; la página se
     desplaza y el panel largo se declara. */
  let celda = PD.reflujoPieza
    ? Math.min(techo, Math.max(52,
        Math.round(64 * (definicion().zoom || 1))))
    : Math.max(38,
        Math.min(techo, Math.floor(disponible / filasPrimera)));
  const compacto = PD.reflujoPieza ? false : celdaEsCompacta(celda);
  /* Una pantalla manda hasta donde el contenido cabe: con
     banda de persistencia larga (2 líneas) o muchos filtros
     la celda de una pantalla recortaba la nota del% pagado
. Sea cual sea la
     banda o los filtros, si una tarjeta compacta recorta, la
     celda sube lo justo y el panel crece declarado largo en
     vez de esconder texto. Compacto se mantiene al subir:
     el contenido no compacto es más alto y nunca ayuda. */
  const celdaMaxima = Math.max(techo,
    Math.round(160 * (definicion().zoom || 1)));
  const claseCambia =
    zona.classList.contains("compacto") !== compacto;
  let aplicada = claseCambia ? null : PD.celdaActual;
  /* Sin transición durante el ajuste: GridStack anima el
     alto y medir el recorte a mitad de animación sumaba el
     mismo déficit en cada vuelta (celda 44 → 114). */
  zona.classList.add("ajustando-celda");
  void zona.offsetHeight;
  for (let intento = 0; intento < 8; intento++) {
    if (aplicada !== celda ||
        zona.classList.contains("compacto") !== compacto) {
      zona.classList.toggle("compacto", compacto);
      try { PD.rejilla.cellHeight(celda); } catch (e) { /* sin rejilla */ }
      aplicada = celda;
    }
    if (!compacto || celda >= celdaMaxima) break;
    const subida = subidaPorRecorte(zona, filasPrimera);
    if (!subida) break;
    celda = Math.min(celdaMaxima, celda + subida);
  }
  zona.classList.remove("ajustando-celda");
  if (aplicada !== null &&
      (aplicada !== PD.celdaActual || claseCambia)) {
    PD.celdaActual = aplicada;
    for (const grafico of PD.graficos) {
      try { grafico.resize(); } catch (e) { /* ya fuera */ }
    }
    ajustarTotalesVisibles();
  }
  declararUnaPantalla(zona);
  /* Y otra vez asentado el alto: el aviso «Panel largo» no
     queda heredado de un ajuste intermedio. */
  requestAnimationFrame(() => declararUnaPantalla(zona));
}
function expandirEnviadoMovil(zona) {
  /* En móvil la etiqueta larga va a todo ancho y
     la cifra debajo; si el grupo no cabe en el alto guardado
     de la pieza, la pieza crece en la rejilla de esta vista
     (sin tocar la posición guardada ni mover nada al editar)
     en vez de partir la etiqueta o cortarla dentro. */
  if (!PD.rejilla || PD.editando) return;
  let otraPasada = false;
  zona.querySelectorAll(".grid-stack-item").forEach((item) => {
    /* La banda de cifras crece en cualquier ancho: ninguna
       cifra queda tras scroll dentro de su pieza. El gráfico
       entero y la tabla vecina también crecen en la vista
       (salvo en mando, que conserva su una pantalla): si el
       contenido no cabe, la tarjeta se hace más alta y la
       página se desplaza, sin scroll dentro de la pieza. */
    const piezaPrevia = item.querySelector(".pieza-dashboard");
    /* La cifra sola lleva línea de origen como las demás,
       pero no es un gráfico: su fondo se mide por etiqueta
       y cifra. Tratarla como gráfico medía la caja de la
       cifra, que se estira con la tarjeta y centra el
       contenido, y cada pasada sumaba una fila sin fin
       (KPI guardado con alto 3 pintado a 624 px). */
    const esCifraSola = piezaPrevia &&
      piezaPrevia.querySelector(".banda-cifra-sola");
    const esGraficoOTabla = piezaPrevia && !esCifraSola &&
      (piezaPrevia.classList.contains("pieza-grafico-tarjeta") ||
        piezaPrevia.classList.contains("pieza-tabla-tarjeta") ||
        piezaPrevia.querySelector(".procedencia-linea")) &&
      !zona.classList.contains("modo-mando");
    const grupos = item.querySelector(".banda-cifras, .banda-cifra-sola") ||
      item.querySelector(".enviado-grupos");
    if (!grupos && !esGraficoOTabla) return;
    if (grupos && !esGraficoOTabla &&
        !item.querySelector(".banda-cifras, .banda-cifra-sola") &&
        window.innerWidth > 760) return;
    /* El deficit se mide
       por el fondo real de grupos y notas dentro de la
       pieza, no por scrollHeight de la tarjeta: la lista
       no se recortaba (crecia dentro con scroll interno,
       748 px de contenido en caja de 210 a 390x900) y el
       scrollHeight total incluye capas absolutas que
       harian crecer la pieza sin fin. Una sola pasada
       acotada; crecer es solo de esta vista movil, la
       posicion guardada no se toca. */
    const nodo = item.gridstackNode || {};
    const altoActual = nodo.h ||
      parseInt(item.getAttribute("gs-h") || "0", 10);
    if (!altoActual) return;
    const celda = item.getBoundingClientRect().height / altoActual;
    if (!celda) return;
    const pieza = item.querySelector(".pieza-dashboard");
    if (!pieza) return;
    const cajaPieza = pieza.getBoundingClientRect();
    let fondo;
    if (esGraficoOTabla) {
      /* Fondo real de todo el contenido visible del gráfico
         o la tabla: cabecera, gráfico, leyenda, resumen y
         tabla exacta abierta. Fuera capas absolutas
         (procedencia), el detalle de vista ampliada y lo
         plegado tras un desplegable cerrado. */
      fondo = cajaPieza.top;
      pieza.querySelectorAll(
        ".pieza-cabecera, .procedencia-linea, .pieza-cuerpo *")
        .forEach((nodo) => {
          if (nodo.closest(
              ".pieza-ampliada-detalle, .procedencia")) return;
          /* Las cajas que se estiran con la tarjeta (la cifra
             centrada, la lista de grupos, la serie) no son
             fondo real: su borde baja al crecer la tarjeta y
             el déficit reaparecería en cada pasada. Mandan
             sus hijos, que sí se miden. */
          if (nodo.classList && [...nodo.classList].some((clase) =>
              ["enviado-cifra-unica", "banda-cifra-sola",
               "kpi-cifra", "enviado-grupos", "banda-cifras",
               "enviado-serie", "tarta-envoltura",
               "pieza-cuerpo"].includes(clase))) return;
          /* La linea de procedencia y su detalle desplegado
             si cuentan: son flujo de la tarjeta. */
          const desplegable = nodo.closest("details");
          if (desplegable && !desplegable.open &&
              nodo.tagName !== "SUMMARY" &&
              !nodo.closest("summary")) return;
          const caja = nodo.getBoundingClientRect();
          if (caja.height || caja.width) {
            fondo = Math.max(fondo, caja.bottom);
          }
        });
      fondo += 8;
    } else {
      /* Fondo real del contenido: último hijo visible, no la
         caja de la cifra, que puede estirarse con la pieza. */
      fondo = grupos.getBoundingClientRect().top;
      [...grupos.children].forEach((hijo) => {
        if (hijo.offsetParent !== null || hijo.getClientRects().length) {
          fondo = Math.max(fondo, hijo.getBoundingClientRect().bottom);
        }
      });
      if (fondo <= grupos.getBoundingClientRect().top) {
        fondo = grupos.getBoundingClientRect().bottom;
      }
      pieza.querySelectorAll(".enviado-nota,.aviso-pieza-enviado")
        .forEach((nota) => {
          if (nota.offsetParent !== null)
            fondo = Math.max(fondo,
              nota.getBoundingClientRect().bottom);
        });
    }
    if (pieza.classList.contains("pieza-cifra-movil-par")) {
      /* Las acciones van al pie de la tarjeta emparejada,
         fuera del cuerpo: su fondo también manda. */
      pieza.querySelectorAll(".pieza-cabecera .boton")
        .forEach((boton) => {
          if (boton.offsetParent !== null)
            fondo = Math.max(fondo,
              boton.getBoundingClientRect().bottom);
        });
    }
    const deficit = fondo - cajaPieza.bottom + 2;
    if (deficit <= 1) return;
    const filasExtra = esGraficoOTabla
      ? Math.ceil(deficit / celda)
      : Math.min(
          Math.ceil(deficit / celda), Math.ceil(720 / celda));
    /* Crecer una sola vez por destino: mientras la rejilla
       anima el alto nuevo, el déficit medido sigue siendo
       el viejo y cada repintado sumaba filas sin fin. */
    const destino = altoActual + filasExtra;
    if (Date.now() < Number(item.dataset.bandaCreciendoHasta || 0)) {
      otraPasada = true;
      return;
    }
    /* Mismo contenido, mismo destino: si al crecer la celda
       se encoge para caber en una pantalla, el déficit en
       píxeles reaparece y crecer otra vez solo alarga el
       panel sin enseñar más. Contenido más alto, firma
       nueva y se vuelve a crecer. */
    const cabecera = pieza.querySelector(".pieza-cabecera");
    const cajaCabecera = cabecera
      ? cabecera.getBoundingClientRect() : null;
    /* Cabecera sin caja propia (display:contents en la
       tarjeta emparejada): su rect es 0 y la firma salía
       absoluta, haciendo crecer la pieza sin fin. */
    const firma = Math.round(fondo -
      (cajaCabecera && cajaCabecera.height
        ? cajaCabecera.top : cajaPieza.top));
    if (Math.abs(firma - Number(item.dataset.bandaFirmaAlto || -999)) <= 4 &&
        altoActual >= Number(item.dataset.bandaDestinoAlto || 0)) {
      return;
    }
    item.dataset.bandaFirmaAlto = String(firma);
    item.dataset.bandaDestinoAlto = String(destino);
    item.dataset.bandaCreciendoHasta = String(Date.now() + 700);
    try {
      PD.rejilla.update(item, { h: destino });
      otraPasada = true;
    } catch (e) { /* sin rejilla viva: queda como estaba */ }
  });
  /* Asentado el alto nuevo se vuelve a medir una vez: en
     móvil la tabla vecina envuelve más alta tras el primer
     crecimiento y sin esta pasada quedaba cortada. La firma
     impide crecer sin fin con el mismo contenido. */
  if (otraPasada) {
    clearTimeout(PD.piezaExpandirTimer);
    PD.piezaExpandirTimer = setTimeout(
      () => expandirEnviadoMovil(zona), 850);
  }
  /* Con el alto ya puesto, el aviso de panel largo manda
     sobre lo que se ve ahora: al encoger por un corte no
     queda heredado de cuando se enseñaba todo. */
  declararUnaPantalla(zona);
}
function pintarLienzoPanel() {
  const zona = $("dashboard-lienzo");
  if (!zona) return;
  cerrarDetalleInferiorVista();
  if (!PD.panel) { zona.innerHTML = ""; return; }
  const focoCapturado = capturarFoco(zona);
  const modo = definicion().modo_vista;
  zona.className = "dashboard-lienzo modo-" + modo +
    (PD.editando ? " editando" : "");
  zona.style.setProperty("--zoom-panel", String(definicion().zoom || 1));
  pintarBandaR();
  pintarFiltros();
  if (PD.rejilla) { try { PD.rejilla.destroy(false); } catch (e) { /* sin rejilla */ } PD.rejilla = null; }
  /* H1 etapa → H2 panel → H3 pieza → H4 detalle:
     el nombre del panel ya se ve en pestaña y contexto, así
     que el H2 es solo para lector y no roba alto al panel. */
  const tituloPanelHtml = '<h2 class="solo-lector">Panel «' +
    escapar(PD.panel.nombre || "Resumen") + '»</h2>';
  if (!piezas().length) {
    /* Sin resultados enviados el Dashboard nace
       vacío diciendo qué falta y dónde se manda, sin piezas de
       salidas no enviadas, sin ejemplo, sin ejecutar ni componer
       desde salidas como puerta de entrada. Solo llega lo que
       se manda desde el nodo Salida en 4 · Salida. */
    const hayEnviados = Boolean(estado.dashboard &&
      (estado.dashboard.informes || []).length);
    zona.innerHTML = tituloPanelHtml +
      '<div class="tarjeta dashboard-vacio enviado-vacio"><h3>' +
      "Todavía no hay ningún resultado" + "</h3>" +
      "<p>" + (hayEnviados
        ? "Este panel está en blanco. Los resultados conectados " +
          "a la Salida siguen en el catálogo: añádelos con " +
          "«+ Añade una pieza» o conecta otro a la pieza Salida " +
          "en 4 · Salida y pulsa «▶ Ejecutar banco»."
        : "Conecta un resultado a la pieza Salida en 4 · Salida, " +
          "pulsa «▶ Ejecutar banco» y nacerá aquí como tarjeta, con su " +
          "cifra y su tabla exacta.") + "</p>" +
      '<span class="fila-botones">' +
      '<button type="button" class="boton" id="dashboard-vacio-salida">' +
      "Ir a 4 · Salida</button>" +
      '<button type="button" class="boton secundario" ' +
      'id="dashboard-vacio-anadir">+ Añade una pieza</button>' +
      "</span></div>";
    const irSalida = $("dashboard-vacio-salida");
    if (irSalida) irSalida.addEventListener("click", () => {
      const boton = [...document.querySelectorAll("nav.etapas button")]
        .find((e) => e.textContent.includes("Salida"));
      if (boton) boton.click();
    });
    const boton = $("dashboard-vacio-anadir");
    if (boton) boton.addEventListener("click", () => {
      if (!PD.editando) entrarEdicion();
      abrirCatalogo();
    });
    pintarInspector();
    declararUnaPantalla(zona);
    restaurarFoco(zona, focoCapturado);
    return;
  }
  if (modo === "historia" && !PD.editando) {
    zona.innerHTML = tituloPanelHtml + '<div class="dashboard-historia">' +
      capitulosHistoria().map((capitulo) =>
        '<section class="capitulo-historia"><h2>' +
        escapar(capitulo.titulo) + "</h2>" +
        (capitulo.intro ? '<p class="suave">' + escapar(capitulo.intro) + "</p>" : "") +
        capitulo.piezas.map(htmlPieza).join("") + "</section>").join("") +
      "</div>";
  } else {
    /* Orden de Tab = orden visual fila a fila: el DOM en orden de creación recorría las
       piezas por columnas con saltos entre filas. */
    let lista = ordenLectura(piezas());
    if (modo === "mando" && !PD.editando) {
      const ordenadas = [...piezas()].sort((a, b) =>
        (b.tipo === "alerta") - (a.tipo === "alerta") ||
        a.posicion.y - b.posicion.y || a.posicion.x - b.posicion.x);
      let x = 0; let y = 0; let altoFila = 0;
      lista = ordenadas.map((pieza) => {
        const ancho = pieza.tipo === "alerta" ? 12 : pieza.posicion.ancho;
        if (x + ancho > 12) { x = 0; y += altoFila; altoFila = 0; }
        const vista = { ...pieza, posicion: { x, y, ancho, alto: pieza.posicion.alto } };
        x += ancho; altoFila = Math.max(altoFila, pieza.posicion.alto);
        return vista;
      });
    }
    /* De una pasada en lectura: cifras arriba, gráficos
       enteros debajo en rejilla ordenada y el resto debajo.
       Mando conserva su orden e historia sus capítulos. */
    PD.reflujoPieza = false;
    if (!PD.editando && modo === "panel") {
      const ordenada = reflujoBandasPieza(lista);
      PD.reflujoPieza = ordenada !== lista;
      lista = ordenada;
    }
    if (!PD.editando && window.innerWidth <= 760) {
      lista = reflujoMovilBanda(lista);
    }
    zona.innerHTML = tituloPanelHtml +
      '<div class="grid-stack" id="dashboard-rejilla">' +
      lista.map((pieza) =>
        '<div class="grid-stack-item" gs-id="' + escapar(pieza.id) +
        '" gs-x="' + pieza.posicion.x + '" gs-y="' + pieza.posicion.y +
        '" gs-w="' + pieza.posicion.ancho + '" gs-h="' + pieza.posicion.alto + '"' +
        (pieza.bloqueada ? ' gs-locked="true" gs-no-move="true" gs-no-resize="true"' : "") +
        '><div class="grid-stack-item-content">' + htmlPieza(pieza) +
        "</div></div>").join("") + "</div>";
    if (window.GridStack) {
      PD.rejilla = window.GridStack.init({
        column: 12,
        /* Editando bajo 760 px la rejilla de 12 columnas
           aplastaba las piezas en columnas de ~90 px con el
           texto en vertical y botones fuera: una columna en
           su orden, sobre lo guardado. En lectura el reflujo
           móvil ya viene puesto en las posiciones de vista
           (cifras en dos columnas, resto a todo ancho) y al
           redimensionar se repinta el lienzo; el colapso a
           una columna de GridStack reordenaba las cifras. */
        ...(PD.editando ? { columnOpts: {
          breakpoints: [{ w: 760, c: 1 }],
          layout: "list",
        } } : {}),
        // En lectura la celda usa el alto disponible de la
        // pantalla: con el tope de 52 los
        // gráficos quedaban a 93 px y el detalle aplastado con
        // medio lienzo en blanco debajo. Ahora la celda crece
        // hasta 76 si la pantalla lo da, y compacta solo lo
        // justo para seguir en una pantalla también a 1366×768.
        // Editando, la celda crece: la barra de edición de cada
        // pieza necesita sitio sin tapar su contenido.
        cellHeight: (() => {
          const base = Math.round((modo === "mando" ? 42 : 52) *
            (definicion().zoom || 1) * (PD.editando ? 2 : 1));
          if (PD.editando || modo === "historia") return base;
          const filas = lista.reduce((max, pieza) =>
            Math.max(max, pieza.posicion.y + pieza.posicion.alto), 0);
          if (!filas) return base;
          const disponible = window.innerHeight -
            (zona.getBoundingClientRect().top + window.scrollY) -
            RESERVA_PIE_LIENZO;
          const techo = techoCeldaLienzo();
          /* La celda manda sobre la primera pantalla del
             armazón, no sobre el total con añadidas. */
          const filasPrimera = filasPrimeraPantalla(lista) || filas;
          if (PD.reflujoPieza) {
            /* De una pasada la celda no se encoge para caber
               en una pantalla: el gráfico entero manda y la
               página se desplaza, declarado panel largo. */
            const celdaPieza = Math.min(techo, Math.max(52,
              Math.round(64 * (definicion().zoom || 1))));
            zona.classList.toggle("compacto", false);
            PD.celdaActual = celdaPieza;
            PD.filasRejilla = filas;
            PD.filasPrimeraPantalla = filasPrimera;
            return celdaPieza;
          }
          /* Sin suelo de 52: a 1366×768 impedía caber en una
             pantalla y el modo compacto era inalcanzable
. Suelo 38 legible en compacto. */
          const celda = Math.max(38,
            Math.min(techo, Math.floor(disponible / filasPrimera)));
          zona.classList.toggle("compacto", celdaEsCompacta(celda));
          PD.celdaActual = celda;
          PD.filasRejilla = filas;
          PD.filasPrimeraPantalla = filasPrimera;
          return celda;
        })(),
        margin: 8,
        float: true,
        animate: !window.matchMedia("(prefers-reduced-motion: reduce)").matches,
        /* Sin auto-scroll al arrastrar: el scroll automático de GridStack se
           realimentaba al crecer la rejilla y soltar
           +180 px aterrizaba 16 filas más abajo, con un
           hueco enorme. Sin él, la pieza queda donde se
           suelta; para llevarla lejos se desplaza primero
           la página o se mueve con el asa de teclado. */
        draggable: { handle: ".pieza-asa", scroll: false },
        // autoHide fuera: el asa se ve siempre editando (con
        // autoHide medía 0×0 y redimensionar no funcionaba).
        resizable: { handles: "n,ne,e,se,s,sw,w,nw", autoHide: false },
        staticGrid: !PD.editando,
      }, "#dashboard-rejilla");
      /* Mover/redimensionar marca sin guardar: tras redimensionar ancho 6→9 el estado seguía
         diciendo «Sin cambios sin guardar». Las posiciones se
         leen del DOM de la rejilla (gs-x/y/w/h y gridstackNode),
         no solo de los nodos del evento, y si algo cambió de
         verdad la sesión queda sucia sí o sí. */
      const rejillaDesde = Date.now();
      /* Un gesto, una foto para deshacer:
         «change» salta en cada paso intermedio del arrastre y
         apilaba fotos 4→5→6; Deshacer deshacía solo el último
         paso y la pieza seguía en 6×2. La foto buena es la de
         antes de empezar el gesto (dragstart/resizestart) y se
         apila una sola vez al soltar. */
      let fotoAntesGesto = null;
      const sincronizarPosiciones = (nodos, finGesto) => {
        if (!PD.editando) return;
        /* El asa de teclado mueve en la rejilla viva y
           sincroniza ella misma con su foto de deshacer:
           el «change» de ese movimiento no apila otra. */
        if (PD.moviendoTeclado) return;
        // La compactación inicial de GridStack al pintar no es
        // un cambio de la persona: no ensucia la sesión.
        if (Date.now() - rejillaDesde < 250) return;
        const antes = JSON.stringify(piezas().map((pieza) => pieza.posicion));
        for (const nodo of nodos || []) {
          const pieza = piezaPorId(nodo.id);
          if (pieza && !pieza.bloqueada) {
            pieza.posicion = { x: nodo.x, y: nodo.y, ancho: nodo.w, alto: nodo.h };
          }
        }
        document.querySelectorAll("#dashboard-rejilla .grid-stack-item")
          .forEach((elemento) => {
            const pieza = piezaPorId(elemento.getAttribute("gs-id"));
            if (!pieza || pieza.bloqueada) return;
            const nodo = elemento.gridstackNode || {};
            const numero = (valor, respaldo) => {
              const n = Number(valor);
              return Number.isFinite(n) ? n : respaldo;
            };
            pieza.posicion = {
              x: numero(nodo.x ?? elemento.getAttribute("gs-x"), pieza.posicion.x),
              y: numero(nodo.y ?? elemento.getAttribute("gs-y"), pieza.posicion.y),
              ancho: numero(nodo.w ?? elemento.getAttribute("gs-w"), pieza.posicion.ancho),
              alto: numero(nodo.h ?? elemento.getAttribute("gs-h"), pieza.posicion.alto),
            };
          });
        const despues = JSON.stringify(piezas().map((pieza) => pieza.posicion));
        const fotoPrevia = fotoAntesGesto
          ? JSON.stringify((JSON.parse(fotoAntesGesto).definicion ||
              JSON.parse(fotoAntesGesto)).piezas
              .map((pieza) => pieza.posicion))
          : antes;
        if (despues === fotoPrevia) {
          if (finGesto) {
            fotoAntesGesto = null;
            marcarSucioSesion();
          }
          return;
        }
        if (!fotoAntesGesto || finGesto) {
          PD.historial.push(fotoAntesGesto || JSON.stringify({
            nombre: PD.panel.nombre,
            definicion: { ...definicion(),
              piezas: piezas().map((pieza, indice) => ({
                ...pieza, posicion: JSON.parse(antes)[indice] })) },
          }));
          if (PD.historial.length > 50) PD.historial.shift();
          PD.rehacer = [];
          actualizarDeshacer();
        }
        if (finGesto) fotoAntesGesto = null;
        programarGuardado("Mover o redimensionar piezas");
        if (!PD.sucioSesion) {
          PD.sucioSesion = true;
          pintarEstadoSesion();
        }
        if (finGesto && !PD.silenciarAnuncioGesto) {
          anunciar("Pieza movida o redimensionada. Cambios sin " +
            "guardar en esta sesión: pulsa «Guardar» cuando termines.");
        }
        requestAnimationFrame(ajustarTotalesVisibles);
      };
      let arrastreInicio = null;
      const quitarMarcaArrastreEdicion = () => {
        document.querySelectorAll(
          ".edicion-pastilla-arrastrando,.edicion-hueco-aqui-estaba")
          .forEach((nodo) => nodo.remove());
      };
      PD.rejilla.on("dragstart resizestart", (evento, elemento) => {
        /* Lámina: pastilla «Arrastrando la pieza» y hueco
           discontinuo «aquí estaba» en el origen mientras dura
           el gesto; al soltar, fuera. */
        quitarMarcaArrastreEdicion();
        if (PD.editando && elemento) {
          const caja = elemento.getBoundingClientRect();
          const hueco = document.createElement("div");
          hueco.className = "edicion-hueco-aqui-estaba";
          hueco.textContent = "aquí estaba";
          hueco.style.cssText = "left:" + (caja.left + window.scrollX) +
            "px;top:" + (caja.top + window.scrollY) + "px;width:" +
            caja.width + "px;height:" + caja.height + "px";
          document.body.appendChild(hueco);
          const pastilla = document.createElement("div");
          pastilla.className = "edicion-pastilla-arrastrando";
          pastilla.textContent = "Arrastrando la pieza";
          pastilla.style.cssText = "left:" +
            (caja.left + window.scrollX) + "px;top:" +
            (caja.top + window.scrollY - 40) + "px";
          document.body.appendChild(pastilla);
        }
        if (PD.editando && !fotoAntesGesto) {
          fotoAntesGesto = fotoSesion();
        }
        /* Dónde se agarró la pieza, para saber dónde se
           suelta. */
        if (evento && elemento &&
            Number.isFinite(evento.clientX)) {
          const caja = elemento.getBoundingClientRect();
          const nodo = elemento.gridstackNode || {};
          const cajaRejilla = zona.getBoundingClientRect();
          arrastreInicio = {
            id: elemento.getAttribute("gs-id"),
            agarreX: evento.clientX - caja.left,
            agarreY: evento.clientY - caja.top,
            rejillaX: cajaRejilla.left + window.scrollX,
            rejillaY: cajaRejilla.top + window.scrollY,
            celdaAncho: cajaRejilla.width / 12,
            celdaAlto: nodo.h ? caja.height / nodo.h : 0,
          };
        }
      });
      PD.rejilla.on("change", (_evento, nodos) => sincronizarPosiciones(nodos));
      PD.rejilla.on("resizestop", () => {
        quitarMarcaArrastreEdicion();
        sincronizarPosiciones(null, true);
      });
      PD.rejilla.on("dragstop", (evento, elemento) => {
        /* Soltar sobre otra pieza: el motor de
           arrastre revierte si el solape no pasa su umbral
           y la pieza volvía a su sitio en silencio, aunque
           se soltó a tres columnas. Al soltar manda el
           destino del puntero, como con las flechas: la
           pieza aterriza ahí y las que estorban se corren
           declarándolo. La foto de deshacer sigue siendo
           la de antes del gesto, una sola. */
        const inicio = arrastreInicio;
        arrastreInicio = null;
        let corridas = 0;
        if (PD.editando && inicio && elemento && evento &&
            Number.isFinite(evento.clientX) &&
            inicio.celdaAncho && inicio.celdaAlto) {
          const nodo = elemento.gridstackNode || {};
          const destino = {
            x: Math.min(12 - (nodo.w || 1), Math.max(0,
              Math.round((evento.clientX + window.scrollX -
                inicio.agarreX - inicio.rejillaX) /
                inicio.celdaAncho))),
            y: Math.max(0,
              Math.round((evento.clientY + window.scrollY -
                inicio.agarreY - inicio.rejillaY) /
                inicio.celdaAlto)),
          };
          if (nodo.x !== destino.x || nodo.y !== destino.y) {
            const antes = fotoAntesGesto
              ? (JSON.parse(fotoAntesGesto).definicion ||
                  JSON.parse(fotoAntesGesto)).piezas
              : piezas();
            PD.moviendoTeclado = true;
            try {
              PD.rejilla.update(elemento, destino);
            } finally {
              PD.moviendoTeclado = false;
            }
            corridas = piezas().filter((pieza) => {
              if (pieza.id === inicio.id) return false;
              const previa = antes.find(
                (p) => p.id === pieza.id);
              const item = document.querySelector(
                '.grid-stack-item[gs-id="' +
                CSS.escape(pieza.id) + '"]');
              const nodoOtra = item && item.gridstackNode;
              return previa && nodoOtra &&
                (nodoOtra.x !== previa.posicion.x ||
                 nodoOtra.y !== previa.posicion.y);
            }).length;
          }
        }
        quitarMarcaArrastreEdicion();
        PD.silenciarAnuncioGesto = corridas > 0;
        sincronizarPosiciones(null, true);
        PD.silenciarAnuncioGesto = false;
        if (corridas) {
          anunciar("Pieza movida donde la soltaste. " +
            corridas + (corridas === 1
              ? " pieza que estorbaba se ha corrido"
              : " piezas que estorbaban se han corrido") +
            "; deshacer lo devuelve. Cambios sin guardar " +
            "en esta sesión.");
        }
        /* El arrastre desenfoca al agarrar: el foco queda
           en el asa, nunca en BODY. */
        if (elemento &&
            (!document.activeElement ||
             document.activeElement === document.body)) {
          const asa = elemento.querySelector("[data-asa-pieza]");
          if (asa) asa.focus({ preventScroll: true });
        }
      });
    }
  }
  expandirEnviadoMovil(zona);
  /* Hueco discontinuo «+ Añade una pieza» como pieza del
     lienzo, debajo de las piezas y sin tapar datos; abre el
     catálogo actual. Cuando el lienzo se
     llena (60 piezas) desaparece. */
  if (piezas().length && piezas().length < 60) {
    const hueco = document.createElement("button");
    hueco.type = "button";
    hueco.className = "enviado-hueco-anadir";
    hueco.id = "dashboard-hueco-anadir";
    hueco.innerHTML = "<strong>+ Añade una pieza</strong>" +
      "<span>Eliges el resultado y cómo verlo: tabla, gráfico, cifras por grupo, " +
      "mapa de flujo o indicador en caliente. Con previa antes " +
      "de añadir. Rejilla ordenada: cada pieza queda en su " +
      "hueco.</span>";
    hueco.addEventListener("click", () => {
      if (!PD.editando) entrarEdicion();
      abrirCatalogo();
    });
    zona.appendChild(hueco);
  }
  /* La celda nace con el contexto aún sin asentar (banda R,
     aviso de filtros): al siguiente frame se recalcula
     con el alto real y el lienzo usa la pantalla entera en
     vez de dejar 80 px libres y recortar tarjetas (Extra). */
  if (PD.rejilla && !PD.editando && PD.filasRejilla) {
    requestAnimationFrame(() => {
      ajustarCeldaLienzo(zona);
      expandirEnviadoMovil(zona);
    });
  }
  enlazarPiezas(zona);
  pintarGraficos();
  // ECharts nace antes de que la rejilla asiente su altura: al
  // siguiente frame cada gráfico se ajusta a su hueco real.
  requestAnimationFrame(() => {
    for (const grafico of PD.graficos) {
      try { grafico.resize(); } catch (e) { /* ya fuera */ }
    }
    ajustarTotalesVisibles();
  });
  pintarInspector();
  actualizarDeshacer();
  declararUnaPantalla(zona);
  /* Tras asentar rejilla y gráficos: el aviso «Panel largo» no
     queda heredado de un duplicado ya deshecho (Extra). */
  requestAnimationFrame(() => declararUnaPantalla(zona));
  /* Orden/buscador del detalle sobreviven al repintado entero
aplicar filtros o volver pintaba las filas
     en orden original bajo un total que anunciaba el orden
     elegido. Se refresca contra el productor, como al
     repintar solo la pieza. */
  for (const pieza of piezas()) {
    const estadoDetalle = PD.detalleEstado.get(pieza.id);
    if (pieza.tipo === "tabla" && estadoDetalle &&
        (estadoDetalle.buscado || estadoDetalle.orden)) {
      refrescarDetalle(pieza);
    }
  }
  restaurarFoco(zona, focoCapturado);
  programarCalienteVista();
}
/* ---------- Interacción ---------- */
function interaccionActual() {
  return (definicion().arranque && definicion().arranque.interaccion) || {};
}
function cruceDeColumna(columna) {
  /* Lo elegido se resalta y el resto se atenúa en la
     propia pieza, no solo en el chip de la barra. */
  const cruce = interaccionActual().cruce;
  return cruce && columna && cruce.columna === columna ? cruce : null;
}
function esCruceElegido(columna, valor, etiqueta, valores) {
  const cruce = cruceDeColumna(columna);
  if (!cruce) return false;
  /* «Otros» por exclusión: valores
     son las nombradas excluidas, no las elegidas; solo la
     fila «Otros» (su etiqueta) está elegida y las nombradas
     quedan atenuadas. */
  if (cruce.excluir) {
    return String(cruce.etiqueta || cruce.valor) ===
        String(etiqueta ?? valor) ||
      String(cruce.valor) === String(valor);
  }
  if (etiqueta !== undefined && etiqueta !== null &&
      String(cruce.etiqueta || cruce.valor) === String(etiqueta)) {
    return true;
  }
  const elegidos = (cruce.valores || [cruce.valor]).map(String);
  if (valores && valores.length) {
    return valores.every((v) => elegidos.includes(String(v)));
  }
  return valor !== undefined && valor !== null &&
    elegidos.includes(String(valor));
}
function claseCruce(columna, valor, etiqueta, valores) {
  if (!cruceDeColumna(columna)) return "";
  return esCruceElegido(columna, valor, etiqueta, valores)
    ? " cruce-elegida" : " cruce-atenuada";
}
const ETIQUETA_OTROS = "Otros (suma de las restantes)";
function esOtrosAgrupado(pieza) {
  /* «Otros» agrupado solo cuando el productor lo declara
     top 10; una categoría real llamada Otros no se disfraza. */
  return Boolean(pieza && pieza.datos && pieza.datos.extras &&
    pieza.datos.extras.top10_otros &&
    (pieza.datos.puntos || []).some(
      (punto) => String(punto.x) === "Otros"));
}
function excluidosOtros(pieza) {
  return (pieza.datos.puntos || [])
    .map((punto) => String(punto.x))
    .filter((nombre) => nombre !== "Otros");
}
function cruzarPorOtros(pieza, receta) {
  /* Filtra el resto agrupado excluyendo las nombradas del
     top 10: lista acotada (10) en la definición, sin guardar
     las restantes una a una. */
  return ponerCruce(receta.columna, "Otros", pieza.id,
    excluidosOtros(pieza), ETIQUETA_OTROS, true);
}
/* Una parada Tab por pieza: los
   grupos de opciones de un gráfico (dispersión con 1.000
   puntos, desglose, anillo y mapa con muchas categorías)
   llevaban cientos de paradas Tab. Roving tabindex: la
   elegida o la primera es la parada y las flechas exploran
   el grupo sin salir de la pieza, anunciado en la ayuda del
   grupo y en la pista visible del resumen. Enter/Espacio
   sigue cruzando y «Filas» bajando al detalle. */
function attrsRoving(grupo, parada) {
  return ' data-roving-grupo="' + escapar(grupo) +
    '" tabindex="' + (parada ? "0" : "-1") +
    '" aria-describedby="ayuda-roving-' + escapar(grupo) + '"';
}
function htmlAyudaRoving(grupo, cuantas) {
  return '<span class="solo-lector" id="ayuda-roving-' +
    escapar(grupo) + '">Hay ' + cuantas +
    ' opciones en esta pieza: con las flechas te mueves ' +
    'entre ellas sin salir de la pieza y Tab sigue a la ' +
    'siguiente pieza. Enter o Espacio activa la opción ' +
    'enfocada.</span>';
}
function htmlBotonFilas(piezaId, contexto, etiqueta, cifraTexto,
                        roving) {
  const piezaFilas = piezaPorId(piezaId);
  /* Bajar al detalle desde esta cifra concreta:
     el contexto viaja en el botón y se valida en el servidor. */
  return '<button type="button" class="boton secundario boton-filas" ' +
    'data-detalle-contexto="' + escapar(piezaId) + '" ' +
    (contexto && contexto.columna
      ? 'data-detalle-columna="' + escapar(contexto.columna) + '" ' +
        'data-detalle-valores="' +
        escapar(JSON.stringify(contexto.valores || [])) + '" ' +
        (contexto.excluir ? 'data-detalle-excluir="1" ' : "")
      : "") +
    (contexto && contexto.periodo
      ? 'data-detalle-periodo="' + escapar(contexto.periodo) + '" '
      : "") +
    'data-detalle-etiqueta="' + escapar(etiqueta || "") + '" ' +
    'data-detalle-cifra-texto="' + escapar(cifraTexto || "") + '" ' +
    'aria-label="Ver las filas detrás de ' + escapar(etiqueta || "esta cifra") +
    (cifraTexto ? ": " + escapar(cifraTexto) : "") +
    (piezaFilas ? " en «" + escapar(piezaFilas.titulo) + "»" : "") +
    '"' + (roving ? attrsRoving(roving.grupo, roving.parada) : "") +
    '>Filas</button>';
}
function htmlCruceTeclado(pieza, opciones) {
  /* Equivalente de teclado/lector del clic en el gráfico
botones reales, visibles al recibir el foco,
     sin robar alto al lienzo en reposo. */
  if (!opciones || !opciones.length || PD.editando) return "";
  /* También en el equivalente de teclado: la elegida lleva la clase ámbar y el resto
     la atenuada, igual que anillo/top10/geo; sin esto, en
     barras, dispersión y tendencia solo lo decía aria-pressed
     y el foco, y en la captura no se veía selección. */
  const hayElegida = opciones.some((opcion) => opcion.elegida);
  const grupo = pieza.id + "-cruce";
  const parada = Math.max(0,
    opciones.findIndex((opcion) => opcion.elegida));
  return '<div class="cruce-teclado" role="group" aria-label="' +
    'Filtrar o ver filas sin ratón en «' + escapar(pieza.titulo) +
    '»: ' + opciones.length + ' opciones, una parada Tab y ' +
    'flechas para moverte entre ellas">' +
    htmlAyudaRoving(grupo, opciones.length) +
    '<span class="cruce-teclado-ayuda">Flechas para moverte ' +
    'entre las ' + opciones.length + ' opciones; Tab sigue ' +
    'a la siguiente pieza.</span>' +
    opciones.map((opcion, indice) =>
      '<span class="cruce-teclado-opcion' +
      (opcion.elegida ? " cruce-elegida"
        : hayElegida ? " cruce-atenuada" : "") + '">' +
      (opcion.periodo
        ? '<button type="button" class="boton secundario" ' +
          'data-cruce-periodo="' + escapar(opcion.periodo) + '" ' +
          'data-cruce-pieza="' + escapar(pieza.id) + '" ' +
          'aria-pressed="' + String(Boolean(opcion.elegida)) + '" ' +
          'aria-label="Ver solo el periodo ' + escapar(opcion.etiqueta) +
          (opcion.cifra ? ": " + escapar(opcion.cifra) : "") + '"' +
          attrsRoving(grupo, indice === parada) + '>' +
          escapar(opcion.etiqueta) + "</button>"
        : '<button type="button" class="boton secundario" ' +
          'data-cruce-valor="' + escapar(String(opcion.valor)) + '" ' +
          'data-cruce-pieza="' + escapar(pieza.id) + '" ' +
          'aria-pressed="' + String(Boolean(opcion.elegida)) + '" ' +
          'aria-label="Filtrar por ' + escapar(opcion.etiqueta) +
          (opcion.cifra ? ": " + escapar(opcion.cifra) : "") + '"' +
          attrsRoving(grupo, indice === parada) + '>' +
          escapar(opcion.etiqueta) + "</button>") +
      htmlBotonFilas(pieza.id, opcion.contexto, opcion.etiqueta,
        opcion.cifra, { grupo, parada: false }) +
      "</span>").join("") + "</div>";
}
function afectadasArranque(excluirId) {
  return piezas()
    .filter((pieza) => pieza.opciones && pieza.opciones.arranque &&
      pieza.opciones.arranque.rol && pieza.id !== excluirId)
    .map((pieza) => pieza.id);
}
