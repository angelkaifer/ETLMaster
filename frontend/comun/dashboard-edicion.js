"use strict";
function barraEdicion(pieza) {
  if (!PD.editando) {
    return '<button type="button" class="boton secundario" ' +
      'data-compartir-pieza="' + escapar(pieza.id) +
      '" aria-label="Compartir · Exportar «' + escapar(pieza.titulo) +
      '»" aria-haspopup="dialog">Compartir · Exportar</button>' +
      '<button type="button" class="boton secundario boton-pieza-completa" ' +
      'data-completa="' + escapar(pieza.id) + '" aria-label="Pantalla completa: «' +
      escapar(pieza.titulo) + '»" title="Pantalla completa (Esc para salir)">⛶</button>' +
      '<button type="button" class="boton secundario boton-salir-completa" ' +
      'data-salir-completa="' + escapar(pieza.id) + '">' +
      "Salir de pantalla completa (Esc)</button>";
  }
  return '<div class="pieza-barra-edicion">' +
    '<button type="button" class="pieza-asa" data-asa-pieza="' +
    escapar(pieza.id) + '" aria-label="Mover o redimensionar «' +
    escapar(pieza.titulo) + '» con el teclado: flechas para mover, ' +
    'Mayúsculas y flechas para cambiar el tamaño">⠿ mover</button>' +
    /* Subir/Bajar en palabra para dedo, teclado y
       lector (solo se enseña en estrecho; en PC mandan
       arrastre y flechas como siempre). */
    '<button type="button" class="boton secundario subir-bajar" ' +
    'data-subir-pieza="' + escapar(pieza.id) + '" aria-label="Subir «' +
    escapar(pieza.titulo) + '» un sitio en el orden del panel">' +
    "↑ Subir</button>" +
    '<button type="button" class="boton secundario subir-bajar" ' +
    'data-bajar-pieza="' + escapar(pieza.id) + '" aria-label="Bajar «' +
    escapar(pieza.titulo) + '» un sitio en el orden del panel">' +
    "↓ Bajar</button>" +
    '<label class="solo-lector" for="titulo-pieza-' + escapar(pieza.id) +
    '">Título de la pieza</label>' +
    '<input type="text" id="titulo-pieza-' + escapar(pieza.id) +
    '" maxlength="200" value="' + escapar(pieza.titulo) +
    '" title="' + escapar(pieza.titulo) +
    '" data-titulo-pieza="' + escapar(pieza.id) + '">' +
    '<button type="button" class="boton secundario" data-modificar="' +
    escapar(pieza.id) + '" aria-label="Editar pieza «' +
    escapar(pieza.titulo) + '»">Editar pieza</button>' +
    '<button type="button" class="boton secundario" ' +
    'data-compartir-pieza="' + escapar(pieza.id) +
    '" aria-label="Compartir · Exportar «' + escapar(pieza.titulo) +
    '»" aria-haspopup="dialog">Compartir · Exportar</button>' +
    '<button type="button" class="boton secundario" data-duplicar-pieza="' +
    escapar(pieza.id) + '" aria-label="Duplicar «' +
    escapar(pieza.titulo) + '»">Duplicar</button>' +
    '<button type="button" class="boton secundario" data-bloquear="' +
    escapar(pieza.id) + '" aria-pressed="' + String(Boolean(pieza.bloqueada)) +
    '" aria-label="' + (pieza.bloqueada ? "Desbloquear" : "Bloquear") +
    " «" + escapar(pieza.titulo) + '»">' +
    (pieza.bloqueada ? "Desbloquear" : "Bloquear") + "</button>" +
    '<button type="button" class="boton peligro" data-quitar-pieza="' +
    escapar(pieza.id) + '" aria-label="Quitar «' +
    escapar(pieza.titulo) + '» del panel"' +
    (pieza.bloqueada
      ? ' disabled title="Bloqueada: desbloquéala primero para quitarla"'
      : "") + ">Quitar</button></div>";
}
function textoProcedencia(pieza) {
  /* La procedencia regenerada al recalcular
     manda sobre la foto guardada al componer; una pieza manual o
     del banco dice quién la produce, nunca se queda sin origen. */
  const extras = (pieza.datos && pieza.datos.extras) || {};
  if (extras.procedencia) return extras.procedencia;
  if (pieza.opciones && pieza.opciones.procedencia) {
    return pieza.opciones.procedencia;
  }
  if (pieza.informe_id) {
    const informe = informeDe(pieza);
    if (informe && informe.procedencia_texto) return informe.procedencia_texto;
    return "Resultado enviado al dashboard desde su productor: " +
      "la cifra la calcula esa pieza, no este panel.";
  }
  return "Pieza manual de este panel: sus cifras se teclean en " +
    "«Editar pieza» editando el panel y quedan como cambio de la " +
    "sesión hasta guardar.";
}
function momentoCorto(valor) {
  /* «22 dic, 17:20» en hora de casa; sin fecha valida, nada:
     la linea no inventa un cuando que no consta. */
  const fecha = valor ? new Date(valor) : null;
  if (!fecha || Number.isNaN(fecha.getTime())) return "";
  const dia = fecha.toLocaleDateString("es-ES",
    { day: "numeric", month: "short", timeZone: "Europe/Madrid" })
    .replace(/\.$/, "");
  const hora = fecha.toLocaleTimeString("es-ES",
    { hour: "2-digit", minute: "2-digit", hourCycle: "h23",
      timeZone: "Europe/Madrid" });
  return dia + ", " + hora;
}
function momentoOrigen(valor) {
  /* «23/12 a las 09:00» en hora de casa; sin fecha válida,
     nada: la línea no inventa un cuándo que no consta. */
  const fecha = valor ? new Date(valor) : null;
  if (!fecha || Number.isNaN(fecha.getTime())) return "";
  const dia = fecha.toLocaleDateString("es-ES",
    { day: "2-digit", month: "2-digit", timeZone: "Europe/Madrid" });
  const hora = fecha.toLocaleTimeString("es-ES",
    { hour: "2-digit", minute: "2-digit", hourCycle: "h23",
      timeZone: "Europe/Madrid" });
  return dia + " a las " + hora;
}
function partesOrigen(pieza) {
  /* La línea de origen por partes: cada nombre va aparte para
     poder acortarlo a la vista sin perder la fecha, y el resto
     (cuándo se trajo) va fijo. Una línea con el archivo y cuándo
     se trajo, de lo que ya viaja estructurado (informe o
     extras/opciones de la pieza). Sin fuentes que consten se
     dice lo que consta en corto: de qué pieza o salida viene,
     o que es manual. */
  const informe = pieza.informe_id ? informeDe(pieza) : null;
  const fuentes = (informe && informe.origen) ||
    ((pieza.datos || {}).extras || {}).origen ||
    (pieza.opciones || {}).origen || [];
  if (Array.isArray(fuentes) && fuentes.length) {
    const cuandos = fuentes.map((fuente) =>
      momentoOrigen(fuente.llegada_en));
    /* Con más de una fuente la línea va en corto, igual en
       todas las piezas: nombres sin «De» ni comillas repetidas
       y cuándo corto. «De «a.csv» y «b.csv», traídos el 25/12
       a las 17:44» no cabía en la tarjeta indicador y el
       segundo nombre se perdía tras los puntos. Si llegaron a
       la vez, un solo «· 25/12 17:44» al final; si no, fecha
       y hora cortas tras cada nombre. La línea corta se
       entiende sola: es también el texto del lector. */
    const aLaVez = fuentes.length > 1 && cuandos[0] &&
      cuandos.every((cuando) => cuando === cuandos[0]);
    const partes = [];
    fuentes.forEach((fuente, indice) => {
      const cuando = cuandos[indice];
      const ultima = indice === fuentes.length - 1;
      if (fuentes.length === 1) {
        partes.push({
          antes: "De «",
          nombre: fuente.nombre || "Fuente",
          despues: "»" +
            (cuando ? ", traído el " + cuando : ", aún sin cargar"),
          cuando: cuando,
          sinCargar: !cuando,
        });
      } else {
        const corto = cuando
          ? cuando.replace(" a las ", " ") : "";
        partes.push({
          antes: indice === 0 ? "" : (ultima ? " y " : ", "),
          nombre: fuente.nombre || "Fuente",
          despues: aLaVez
            ? (ultima ? " · " + corto : "")
            : (corto ? " " + corto : " sin cargar"),
          corta: true,
        });
      }
    });
    return partes;
  }
  if (informe) {
    const origen = informe.pieza_nombre || informe.salida_nombre ||
      informe.nombre || "";
    const cuando = momentoCorto(informe.ejecutado_en ||
      (informe.estado_datos || {}).ejecutado_en);
    if (origen) {
      return [{
        antes: "De «", nombre: origen,
        despues: "»" + (cuando ? " · " + cuando : ""),
      }];
    }
  }
  const texto = textoProcedencia(pieza);
  if (/^Pieza manual/.test(texto)) {
    return [{ antes: "Pieza manual de este panel" }];
  }
  const citado = texto.match(/«([^»]+)»/);
  if (citado) return [{ antes: "De «", nombre: citado[1], despues: "»" }];
  return [{ antes: "De tu salida" }];
}
function lineaOrigen(pieza) {
  return partesOrigen(pieza).map((parte) =>
    (parte.antes || "") + (parte.nombre || "") +
    (parte.despues || "")).join("");
}
function nombreOrigenHtml(nombre, conPuntosDeCorte) {
  /* Principio y fin del nombre: si falta ancho, el principio se
     acorta con «…» y el fin (la extensión, o los últimos
     caracteres) se queda. El nombre entero sigue en el texto,
     así el lector de pantalla lo lee completo y en PC, si cabe,
     se ve entero. */
  const texto = String(nombre || "");
  const punto = texto.lastIndexOf(".");
  const corte = punto > 0 && texto.length - punto <= 8
    ? punto : Math.max(0, texto.length - 4);
  /* Puntos de corte tras cada «_» solo donde la línea
     envuelve (tarjeta indicador, con una fuente o con
     varias): el nombre parte por sus separadores y no a
     mitad de palabra. En una línea con recorte un <wbr>
     dentro del trozo flexible deshace el recorte y el texto
     se reparte en columnas, así que ahí no van. */
  const conCortes = (trozo) => conPuntosDeCorte
    ? escapar(trozo).replace(/_/g, "_<wbr>") : escapar(trozo);
  return '<span class="procedencia-nombre">' +
    '<span class="procedencia-principio">' +
    conCortes(texto.slice(0, corte)) + "</span>" +
    '<span class="procedencia-fin">' +
    conCortes(texto.slice(corte)) + "</span></span>";
}
function antesOrigenHtml(parte) {
  /* «De «» va en su span: en móvil se queda solo para el
     lector y a la vista queda «Origen archivo fecha hora», que
     es lo que cabe en una pieza estrecha con el nombre
     acortado con «…» y sin solape. */
  if (parte.antes === "De «") {
    return '<span class="procedencia-palabra">De «</span>';
  }
  /* El separador corto (« y », «, ») va tal cual: su espacio
     inicial lo conserva el CSS del trozo fijo y en la tarjeta
     indicador es un punto donde la línea puede partir. */
  return escapar(parte.antes || "");
}
function despuesOrigenHtml(parte) {
  /* Igual con «, traído el » y « a las »: palabras para el
     lector en móvil, fecha y hora siempre a la vista. En PC se
     ve la línea entera, palabra por palabra. */
  if (parte.cuando) {
    const trozos = parte.cuando.split(" a las ");
    if (trozos.length === 2) {
      return '<span class="procedencia-palabra">»</span>' +
        '<span class="procedencia-palabra">, traído el </span>' +
        '<span class="procedencia-fecha">' +
        escapar(trozos[0]) +
        '<span class="procedencia-palabra"> a las </span>' +
        '<span class="procedencia-hora">' + escapar(trozos[1]) +
        "</span></span>";
    }
  }
  if (parte.sinCargar) {
    return '<span class="procedencia-palabra">»</span>' +
      '<span class="procedencia-palabra">, aún</span>' +
      '<span class="procedencia-sin-cargar"> sin cargar</span>';
  }
  if ((parte.despues || "").startsWith("»")) {
    return '<span class="procedencia-palabra">»</span>' +
      escapar(parte.despues.slice(1)).replace(/^ /, "&nbsp;");
  }
  return escapar(parte.despues || "");
}
function procedenciaHtml(pieza) {
  /* Titular «Origen» y una línea con el archivo y cuándo se
     trajo, bajo el título de la pieza, también en móvil: el
     nombre se acorta con «…» conservando principio y fin, la
     fecha y la hora quedan visibles y el entero va en el título
     y en el texto para el lector. La línea es el gesto que abre
     el detalle entero de dónde sale, en el flotante. */
  const linea = lineaOrigen(pieza);
  const listaPartes = partesOrigen(pieza);
  const partes = listaPartes.map((parte) =>
    '<span class="procedencia-parte">' +
    '<span class="procedencia-fijo">' +
    antesOrigenHtml(parte) + "</span>" +
    (parte.nombre
      ? nombreOrigenHtml(parte.nombre,
          pieza.tipo === "indicador")
      : "") +
    '<span class="procedencia-fijo">' +
    despuesOrigenHtml(parte) + "</span></span>").join("");
  /* En la tarjeta indicador la línea lleva su marca: envuelve
     antes que truncar un nombre (CSS), con una fuente igual
     que con varias; en piezas anchas sigue en una línea. */
  return '<button type="button" class="procedencia-linea' +
    (pieza.tipo === "indicador" ? " procedencia-envuelve" : "") +
    '" data-procedencia-pieza="' + escapar(pieza.id) +
    '" aria-haspopup="dialog" aria-label="Origen: ' +
    escapar(linea) + '. Abrir el detalle de dónde sale" title="' +
    escapar("Origen: " + linea) + '">' +
    '<strong>Origen</strong> ' +
    '<span class="procedencia-texto">' + partes +
    "</span></button>";
}
function posicionarFlotante(elemento, tarjeta) {
  /* Inspector/procedencia al lado contrario de la pieza para no
     taparla, acotado a la pantalla.*/
  elemento.style.left = ""; elemento.style.right = "";
  if (window.innerWidth <= 760 &&
      elemento.id === "dialogo-modificar-pieza") {
    /* En móvil es hoja inferior (CSS): el top en
       línea la dejaba en 156 px visibles. */
    elemento.style.top = ""; elemento.style.maxHeight = "";
    return;
  }
  /* Con la barra de edición visible el flotante nace DEBAJO de
     ella: antes el inspector tapaba
     «Guardar y salir». Su alto se acota al hueco que queda y
     desplaza por dentro. */
  const barraEdicion = document.querySelector(
    ".dashboard-barra-edicion");
  /* El flotante nace bajo la cabecera fija
     (barra + franja), no bajo ella: «Cerrar» de procedencia
     quedaba tapado por la cabecera al ciclar con Tab. */
  const sueloCabecera = Math.max(8,
    ...["header.barra", ".franja"].map((selector) => {
      const nodo = document.querySelector(selector);
      if (!nodo) return 8;
      const caja = nodo.getBoundingClientRect();
      return caja.bottom > 0 && caja.top < window.innerHeight
        ? caja.bottom + 8 : 8;
    }));
  const sueloEdicion = Math.max(sueloCabecera,
    barraEdicion && !barraEdicion.hidden
      ? barraEdicion.getBoundingClientRect().bottom + 8 : 8);
  elemento.style.maxHeight =
    Math.max(160, window.innerHeight - sueloEdicion - 8) + "px";
  elemento.style.top = sueloEdicion + "px";
  /* Ancho real ya visible: procedencia mide 400 e inspector 380;
     suponer 380 sacaba la procedencia 8 px por la derecha a
     1366. Se mide y se acota a la pantalla. */
  const ancho = elemento.getBoundingClientRect().width ||
    Math.min(400, window.innerWidth - 16);
  let izquierda = window.innerWidth - ancho - 12;
  if (tarjeta) {
    const caja = tarjeta.getBoundingClientRect();
    if (caja.left + caja.width / 2 > window.innerWidth / 2) {
      izquierda = 12;
    }
    const alto = Math.min(elemento.scrollHeight || 480,
      window.innerHeight - sueloEdicion - 8);
    elemento.style.top = Math.max(sueloEdicion,
      Math.min(caja.top, window.innerHeight - alto - 8)) + "px";
  }
  izquierda = Math.max(8,
    Math.min(izquierda, window.innerWidth - ancho - 8));
  elemento.style.left = izquierda + "px";
}
let focoAntesProcedencia = null;
let selectorFocoProcedencia = null;
function esVisibleParaFoco(elemento) {
  if (!elemento || !elemento.isConnected) return false;
  if (elemento.hidden || elemento.disabled) return false;
  const caja = elemento.getBoundingClientRect();
  if (!caja.width || !caja.height) return false;
  const estilo = getComputedStyle(elemento);
  return estilo.display !== "none" && estilo.visibility !== "hidden";
}
function destinoRetornoDialogo(abridor) {
  /* Retorno a quien abrió; si abrió
     desde un menú ya cerrado (historial desde «Editar ▾»),
     al botón de ese menú, nunca a BODY. */
  if (!abridor) return null;
  if (esVisibleParaFoco(abridor)) return abridor;
  /* El abridor puede haberse
     repintado mientras el diálogo estaba abierto —al
     confirmar «Solo recalcular», pintarContexto sustituye
     «Actualizar ahora»— y el nodo capturado queda
     desconectado: el retorno es su equivalente vigente que
     lo pidió, no el respaldo genérico «Propuestas». */
  const equivalentes = [];
  if (abridor.hasAttribute &&
      abridor.hasAttribute("data-actualizar-ahora")) {
    equivalentes.push("[data-actualizar-ahora]");
  }
  if (abridor.id) equivalentes.push("#" + CSS.escape(abridor.id));
  if (abridor.dataset && abridor.dataset.accionPanel) {
    equivalentes.push('[data-accion-panel="' +
      CSS.escape(abridor.dataset.accionPanel) + '"]');
  }
  for (const selector of equivalentes) {
    const equivalente = document.querySelector(selector);
    if (equivalente && esVisibleParaFoco(equivalente)) {
      return equivalente;
    }
  }
  const menu = abridor.closest &&
    abridor.closest("[id^='menu-dashboard-']");
  if (menu) {
    const nombre = menu.id.replace("menu-dashboard-", "");
    const boton = document.querySelector(
      '[data-menu-dashboard="' + nombre + '"]');
    if (boton && esVisibleParaFoco(boton)) return boton;
  }
  return null;
}
function devolverFocoSinCaerEnBody(previo, selectorEquivalente) {
  /* Nunca BODY: Esc dejaba el foco en
     body/«Saltar al contenido» porque el respaldo era un
     botón dentro del menú Editar cerrado. Se enfoca el botón
     que abrió, o su equivalente repintado por selector, o un
     control VISIBLE de la barra del dashboard. */
  /* El destino exacto posible manda
     sobre cualquier respaldo: abridor visible, o botón del
     menú si el abridor quedó dentro de un menú ya cerrado
     (historial volvía a «Propuestas…», Borrar todo a BODY),
     o el equivalente por selector resuelto igual. */
  const equivalente = selectorEquivalente
    ? document.querySelector(selectorEquivalente) : null;
  const candidatos = [destinoRetornoDialogo(previo), previo,
    destinoRetornoDialogo(equivalente), equivalente,
    $("dashboard-propuestas-boton"),
    document.querySelector('[data-menu-dashboard="editar"]'),
    document.querySelector(
      ".dashboard-barra button:not([disabled])"),
    document.querySelector("#etapa-informes button:not([disabled])")];
  for (const destino of candidatos) {
    if (!esVisibleParaFoco(destino)) continue;
    /* El retorno exacto también a
       la vista (nearest: si ya se ve, la página no se mueve);
       con preventScroll podía quedar fuera de viewport. */
    enfocarVisible(destino);
    if (document.activeElement === destino) return;
  }
}
function cerrarProcedencia() {
  const zona = $("dashboard-procedencia-flotante");
  if (zona) zona.hidden = true;
  flotanteProcedenciaModo = null;
  devolverFocoSinCaerEnBody(focoAntesProcedencia,
    selectorFocoProcedencia);
  focoAntesProcedencia = null;
  selectorFocoProcedencia = null;
}
function abrirProcedenciaPieza(pieza, boton) {
  /* El detalle entero se abre desde la línea «Origen» de la
     propia tarjeta, en el flotante «De dónde sale» de siempre,
     con su foco y su Esc. */
  const zona = $("dashboard-procedencia-flotante");
  if (!zona || !pieza) return;
  cerrarMenus();
  flotanteProcedenciaModo = { tipo: "pieza", piezaId: pieza.id };
  focoAntesProcedencia = boton || document.activeElement;
  selectorFocoProcedencia = '[data-procedencia-pieza="' +
    CSS.escape(pieza.id) + '"]';
  const informe = pieza.informe_id ? informeDe(pieza) : null;
  const lineas = (informe && informe.procedencia_detalle &&
      informe.procedencia_detalle.length)
    ? informe.procedencia_detalle
    : [textoProcedencia(pieza)];
  $("procedencia-flotante-titulo").textContent =
    "De dónde sale «" + pieza.titulo + "»";
  $("procedencia-flotante-cuerpo").innerHTML =
    '<p><strong>Origen</strong> ' + escapar(lineaOrigen(pieza)) +
    "</p>" + lineas.map((linea) =>
      "<p>" + escapar(linea) + "</p>").join("");
  zona.hidden = false;
  zona.scrollTop = 0;
  const tarjeta = document.querySelector(
    '[data-pieza="' + CSS.escape(pieza.id) + '"]');
  posicionarFlotante(zona, tarjeta || boton);
  enfocarVisible($("procedencia-flotante-cerrar"));
  anunciar("Detalle de dónde sale «" + pieza.titulo +
    "» abierto. Ciérralo con Esc o con «Cerrar».");
}
function atraparTabEn(zona, evento) {
  /* El flotante atrapa el foco y cicla
     solo entre controles reales (sin BODY, sin el diálogo,
     sin títulos/errores con tabindex=-1; el grupo de radios
     es una parada, como manda el navegador). */
  if (evento.key !== "Tab" || !zona || zona.hidden) return;
  let enfocables = [...zona.querySelectorAll(
    'button:not([disabled]), a[href], input:not([disabled]), ' +
    'select:not([disabled]), textarea:not([disabled]), ' +
    'summary, [tabindex]:not([tabindex="-1"])')]
    .filter((el) => !el.closest("[hidden]") &&
      (el.offsetParent !== null || el === document.activeElement));
  const radios = enfocables.filter((el) =>
    el.tagName === "INPUT" && el.type === "radio");
  if (radios.length) {
    const elegida = radios.find((el) => el.checked) || radios[0];
    enfocables = enfocables.filter((el) =>
      !(el.tagName === "INPUT" && el.type === "radio") ||
      el === elegida);
  }
  if (!enfocables.length) { evento.preventDefault(); return; }
  const primero = enfocables[0];
  const ultimo = enfocables[enfocables.length - 1];
  /* Envolver también a viewport;
     con preventScroll «Cerrar» de fuentes quedaba en
     y=-1163 tras el ciclo. */
  if (evento.shiftKey && document.activeElement === primero) {
    evento.preventDefault(); enfocarVisible(ultimo);
  } else if (!evento.shiftKey && document.activeElement === ultimo) {
    evento.preventDefault(); enfocarVisible(primero);
  } else if (!zona.contains(document.activeElement)) {
    evento.preventDefault();
    enfocarVisible(evento.shiftKey ? ultimo : primero);
  }
}
function tabularSinSaltoEn(zona, evento) {
  /* Centro de avisos: Tab sigue la
     pantalla sin salto. El Tab nativo centra el control
     lejano («Marcar resumen como visto» y≈503 → «Ver en el
     panel» y≈410, hacia arriba); aquí el siguiente control
     entra con el desplazamiento justo (nearest, con el
     scroll-padding que libra el pie pegajoso) y el ciclo no
     pasa por BODY. */
  /* La misma trampa sirve para
     diálogos y para flotantes sin <dialog> (vista ampliada,
     guía expandida, menús, filtro de categoría): zona
     cerrada u oculta no atrapa. */
  if (evento.key !== "Tab" || !zona || zona.open === false ||
      zona.hidden) return;
  let enfocables = [...zona.querySelectorAll(
    'button:not([disabled]), a[href], input:not([disabled]), ' +
    'select:not([disabled]), textarea:not([disabled]), ' +
    'summary, [tabindex]:not([tabindex="-1"])')]
    .filter((el) => !el.closest("[hidden]") &&
      el.getClientRects().length);
  const radios = enfocables.filter((el) =>
    el.tagName === "INPUT" && el.type === "radio");
  if (radios.length) {
    const grupos = new Map();
    for (const radio of radios) {
      if (!grupos.has(radio.name)) grupos.set(radio.name, radio);
      if (radio.checked) grupos.set(radio.name, radio);
    }
    const elegidas = new Set(grupos.values());
    enfocables = enfocables.filter((el) =>
      !(el.tagName === "INPUT" && el.type === "radio") ||
      elegidas.has(el));
  }
  if (!enfocables.length) { evento.preventDefault(); return; }
  const indice = enfocables.indexOf(document.activeElement);
  const destino = indice === -1
    ? (evento.shiftKey
        ? enfocables[enfocables.length - 1] : enfocables[0])
    : enfocables[(indice + (evento.shiftKey ? -1 : 1) +
        enfocables.length) % enfocables.length];
  evento.preventDefault();
  enfocarVisible(destino);
}
function atraparTabProcedencia(evento) {
  /* Diálogo flotante no modal: Tab circula dentro (Cerrar ⇄
     tabla exacta y cualquier enlace/botón) y nunca sale por el
     final del documento cayendo en BODY antes de «Saltar al
     contenido». Esc cierra y devuelve. */
  if (evento.key !== "Tab") return;
  const zona = $("dashboard-procedencia-flotante");
  if (!zona || zona.hidden) return;
  const enfocables = [...zona.querySelectorAll(
    'button:not([disabled]), a[href], input:not([disabled]), ' +
    'select:not([disabled]), textarea:not([disabled]), ' +
    '[tabindex]:not([tabindex="-1"])')]
    .filter((el) => el.offsetParent !== null || el === document.activeElement);
  if (!enfocables.length) { evento.preventDefault(); return; }
  const primero = enfocables[0];
  const ultimo = enfocables[enfocables.length - 1];
  /* Envolver también a viewport;
     con preventScroll «Cerrar» de fuentes quedaba en
     y=-1163 tras el ciclo. */
  if (evento.shiftKey && document.activeElement === primero) {
    evento.preventDefault(); enfocarVisible(ultimo);
  } else if (!evento.shiftKey && document.activeElement === ultimo) {
    evento.preventDefault(); enfocarVisible(primero);
  } else if (!zona.contains(document.activeElement)) {
    evento.preventDefault();
    enfocarVisible(evento.shiftKey ? ultimo : primero);
  }
}
function tablaExactaPieza(pieza) {
  /* Tabla exacta al mismo nivel que la pieza y su resumen
en el mapa, comunidades si se
     miran comunidades, sin mezclar municipios de la tabla
     cruda; provincias/municipios solo si se bajó a ese nivel.
     Los no reconocidos van declarados, sin perder su cifra. */
  const datos = pieza.datos || {};
  if (datos.tipo_grafico === "mapa" && datos.extras &&
      datos.extras.geo) {
    const { geo, estadoGeo, filasGeo } = geoAgregacion(pieza);
    const nivel = estadoGeo.nivel === "provincia" ? "Provincia"
      : estadoGeo.nivel === "municipio" ? "Municipio"
      : "Comunidad";
    const medida = datos.columna_y || "Valor";
    const filas = filasGeo.map((fila) => ({
      [nivel]: fila.nombre, [medida]: fila.valor }));
    if (estadoGeo.nivel === "comunidad") {
      for (const n of geo.no_reconocidos || []) {
        filas.push({
          [nivel]: n.nombre + " (sin sitio en el mapa: " +
            (n.motivo || "no reconocido") + ")",
          [medida]: n.valor });
      }
    }
    return { columnas: [{ nombre: nivel, tipo: "texto" },
        { nombre: medida, tipo: "numero" }],
      filas, nivel: nivel.toLowerCase() };
  }
  return datos.tabla_exacta || null;
}
function notaTablaExacta(pieza) {
  /* La tabla exacta de apiladas/calor
     trae todas las combinaciones; si el gráfico enseña menos
     se declara, y si la tabla corta en 5.000 se dice el total
     verdadero y cómo ver el resto.: la de
     dispersión trae los puntos enseñados y declara la muestra
     con las filas reales del recorte. */
  const dispersion = pieza.datos && pieza.datos.extras &&
    pieza.datos.extras.dispersion;
  if (dispersion && dispersion.muestra) {
    const cuentaD = (n) => String(n)
      .replace(/\B(?=(\d{3})+(?!\d))/g, ".");
    return " — muestra repartida de " +
      cuentaD(dispersion.ensenados) + " de " +
      cuentaD(dispersion.filas) +
      " filas con las dos cifras; rangos, medias y sumas " +
      "por valor miran las " + cuentaD(dispersion.filas) +
      " filas enteras del recorte";
  }
  const combinaciones = pieza.datos && pieza.datos.extras &&
    pieza.datos.extras.combinaciones;
  if (!combinaciones) return "";
  const cuenta = (n) => String(n)
    .replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  if (combinaciones.tabla_corte) {
    return " — se enseñan las primeras " +
      cuenta(combinaciones.tabla_filas) + " de " +
      cuenta(combinaciones.total) +
      " combinaciones; el resto se ve exportando los datos " +
      "del detalle filtrado desde «Exportar»";
  }
  if (combinaciones.ensenadas < combinaciones.total) {
    return " — todas las " + cuenta(combinaciones.total) +
      " combinaciones; el gráfico enseña " +
      cuenta(combinaciones.ensenadas) + " de " +
      cuenta(combinaciones.total);
  }
  return "";
}
function detalleAmpliadoHtml(pieza) {
  /* Vista ampliada detallada con texto: qué dice la pieza, de
     dónde sale y sus cifras en palabras, no solo el gráfico
     grande. Solo se ve en pantalla completa / vista ampliada. */
  const datos = pieza.datos || {};
  const partes = [];
  if (pieza.informe_id) {
    const informe = informeDe(pieza);
    if (informe) {
      if (informe.resumen_texto) partes.push(informe.resumen_texto);
      if (informe.procedencia_texto) partes.push(informe.procedencia_texto);
    }
  } else {
    if (datos.resumen) partes.push(datos.resumen);
    if (pieza.tipo === "indicador" && datos.valor !== undefined &&
        datos.valor !== null) {
      partes.push("Valor: " + (datos.valor_formateado || datos.valor) +
        ((datos.comparacion || {}).etiqueta
          ? ". Comparación: " + datos.comparacion.etiqueta + "."
          : "."));
    }
    if (pieza.tipo === "grafico" && (datos.puntos || []).length) {
      /* Cada cifra nombra categoría y
         serie (provincia · municipio en apiladas); solo la
         provincia repetida era ambigua en pantalla completa.
         en el mapa de calor y es la
         segunda categoría (el canal) y la cifra vive en
         extras.valor; tratarlo como el resto decía
         «Málaga: NaN» y perdía el canal. Misma cifra que
         resumen, tabla exacta y HTML (agrupación siempre y
         €/% según formato_y), y nunca NaN: lo no numérico
         es «sin datos». */
      const formatoY = (datos.extras && datos.extras.formato_y) ||
        "numero";
      const cifraDetalle = (valor) =>
        valor === null || valor === undefined ||
            !Number.isFinite(Number(valor))
          ? "sin datos"
          : formatearCifraUnica(valor, formatoY);
      const esCalor = datos.tipo_grafico === "mapa_calor";
      partes.push("Cifras: " + datos.puntos.slice(0, 24).map((punto) =>
        esCalor
          ? String(punto.x) + " · " + String(punto.y) + ": " +
            cifraDetalle(punto.extras ? punto.extras.valor : null)
          : String(punto.x) +
            (punto.serie && punto.serie !== pieza.titulo
              ? " · " + punto.serie : "") + ": " +
            cifraDetalle(punto.y)).join(" · ") + ".");
    }
    if (pieza.tipo === "tabla" && (datos.filas || []).length) {
      partes.push("Tabla de detalle con " + datos.filas.length +
        " filas visibles; la tabla exacta completa está en " +
        "«Ver el detalle y exportar».");
    }
    if (pieza.tipo === "alerta" && datos.detalle) {
      partes.push(datos.detalle);
    }
  }
  partes.push("De dónde sale: " + textoProcedencia(pieza));
  if (!partes.length) return "";
  return '<div class="pieza-ampliada-detalle"><h4>En detalle</h4>' +
    partes.map((parte) => "<p>" + escapar(parte) + "</p>").join("") +
    "</div>";
}
function htmlPieza(pieza) {
  /* Título veraz del periodo: un top 10 con solo 5
     valores en el periodo se titula como lo que enseña; el
     título guardado de la pieza no se reescribe. */
  const tituloVisible = tituloVisiblePieza(pieza);
  /* Cabecera en flujo: título, «De dónde sale» y ⛶ con su
     sitio reservado. Flotando absolutos tapaban la leyenda,
     la primera barra del top 10 y la alerta. */
  /* «Actualizando…» vive en el estado, no solo en el DOM: si el
     guardado automático (u otro repintado) reconstruye la tarjeta
     con la petición aún en curso, la marca y el aria-busy vuelven
     con ella hasta que responde su secuencia (desaparecían a los <350 ms con la red pausada). */
  const actualizando = PD.actualizando.has(pieza.id) ||
    Boolean(pieza.datos && pieza.datos.calculando);
  return '<article class="tarjeta pieza-dashboard' +
    (pieza.tipo === "indicador" ? " pieza-cifra" : "") +
    (esGraficoPieza(pieza) ? " pieza-grafico-tarjeta" : "") +
    (esTablaPieza(pieza) ? " pieza-tabla-tarjeta" : "") +
    (pieza.movil_cifra_par ? " pieza-cifra-movil-par" : "") +
    (pieza.opciones && pieza.opciones.arranque ? " pieza-arranque" : "") +
    (pieza.bloqueada ? " bloqueada" : "") +
    (PD.seleccionada === pieza.id ? " seleccionada" : "") +
    (actualizando ? " actualizando" : "") +
    '" data-pieza="' + escapar(pieza.id) + '" tabindex="0" aria-label="Pieza «' +
    escapar(tituloVisible) + '», ' + escapar(nombreTipoPieza(pieza)) + '"' +
    (actualizando ? ' aria-busy="true"' : "") + ">" +
    (actualizando && !(pieza.datos && pieza.datos.calculando)
      ? '<span class="marca-actualizando">Actualizando…</span>' : "") +
    '<div class="pieza-cabecera"><h3>' + escapar(tituloVisible) +
    (pieza.informe_id && !recetaEnviado(pieza)
      ? ' <span class="chip-anadido">Añadido por ti</span>' : "") +
    (pieza.bloqueada ? ' <span class="etiqueta">bloqueada</span>' : "") + "</h3>" +
    '<span class="vista-tipo">' + escapar(nombreTipoPieza(pieza)) +
    "</span>" +
    botonAvisoHtml(pieza) +
    barraEdicion(pieza) +
    "</div>" +
    procedenciaHtml(pieza) +
    '<div class="pieza-cuerpo">' +
    avisoTardePiezaHtml(pieza) +
    (pieza.informe_id ? contenidoInforme(pieza) : contenidoPropia(pieza)) +
    (recetaEnviado(pieza) ? "" : detalleAmpliadoHtml(pieza)) +
    "</div></article>";
}

/* ---------- Gráficos ECharts ---------- */
function patronSerie(indice, oscuro) {
  /* Patrón distinto por
     serie/segmento (dirección y forma), visible en escala
     de grises; la serie no se distingue solo por color. El
     trazo va claro sobre series oscuras (tema claro) y
     oscuro sobre series claras (tema oscuro). */
  const patrones = [
    { symbol: "rect", dashArrayX: [1, 0], dashArrayY: [2, 5],
      rotation: -Math.PI / 4 },
    { symbol: "rect", dashArrayX: [1, 0], dashArrayY: [2, 5],
      rotation: Math.PI / 4 },
    { symbol: "circle", symbolSize: 1,
      dashArrayX: [[8, 8], [0, 8, 8, 0]], dashArrayY: [6, 0] },
    { symbol: "rect",
      dashArrayX: [[6, 6], [0, 6, 6, 0]], dashArrayY: [6, 0] },
    { symbol: "triangle",
      dashArrayX: [[9, 9], [0, 9, 9, 0]], dashArrayY: [7, 0],
      rotation: Math.PI / 4 },
    { symbol: "diamond",
      dashArrayX: [[10, 10], [0, 10, 10, 0]], dashArrayY: [8, 0] },
  ];
  return { ...patrones[Math.abs(indice || 0) % patrones.length],
    color: oscuro ? "rgba(0,0,0,0.55)" : "rgba(255,255,255,0.85)" };
}
function pintarGraficos(soloIds) {
  /* Con soloIds se repintan solo esos gráficos (el resto no
     parpadea); sin él, todos, como al pintar el lienzo entero. */
  const solo = soloIds ? new Set(soloIds) : null;
  PD.graficos = PD.graficos.filter((grafico) => {
    if (solo && !solo.has(grafico.__piezaId)) return true;
    try { grafico.__observador?.disconnect(); } catch (e) { /* ya fuera */ }
    try { grafico.dispose(); } catch (e) { /* ya fuera */ }
    return false;
  });
  if (!window.echarts) return;
  document.querySelectorAll("[data-grafico-pieza]").forEach((nodo) => {
    if (solo && !solo.has(nodo.dataset.graficoPieza)) return;
    const pieza = piezaPorId(nodo.dataset.graficoPieza);
    if (!pieza) return;
    const datos = pieza.datos || {};
    const puntos = datos.puntos || [];
    /* En el canvas: elegido con borde ámbar, resto
       atenuado sin desaparecer (nunca solo color: el chip y
       aria-pressed de la lista lo dicen en texto). */
    const recetaGrafico = (pieza.opciones &&
      pieza.opciones.arranque) || {};
    const estiloCruce = (valor) => {
      if (!cruceDeColumna(recetaGrafico.columna)) return undefined;
      return esCruceElegido(recetaGrafico.columna, valor)
        ? { opacity: 1, borderColor: "#955300", borderWidth: 3 }
        : { opacity: 0.22 };
    };
    /* Tendencia: la selección es el periodo elegido, no un
       cruce de columna. El punto
       de ese periodo va grande con borde ámbar y el resto
       atenuado; con «todo» ningún punto se marca. */
    const filtroPeriodoGrafico = (definicion().filtros || []).find(
      (f) => f.opciones && f.opciones.arranque &&
        f.opciones.arranque.rol === "filtro_periodo");
    const periodoElegido = filtroPeriodoGrafico &&
      filtroPeriodoGrafico.datos &&
      filtroPeriodoGrafico.datos.seleccion &&
      String(filtroPeriodoGrafico.datos.seleccion) !== "todo"
      ? String(filtroPeriodoGrafico.datos.seleccion) : null;
    const esPeriodoElegido = (categoria) => {
      if (!periodoElegido || !filtroPeriodoGrafico) return false;
      const opcion = (filtroPeriodoGrafico.datos.opciones || [])
        .find((o) => o.etiqueta === categoria);
      return Boolean(opcion &&
        String(opcion.valor) === periodoElegido);
    };
    // El gráfico sigue el tema de la app en todos los modos,
    // también en mando: nada de forzar oscuro sobre tema claro.
    const oscuro = document.documentElement.dataset.temaEfectivo === "oscuro";
    const grafico = window.echarts.init(nodo, oscuro ? "dark" : null);
    /* /: el rol y la etiqueta viven en el canvas real
       que crea ECharts, con título, resumen y dónde están las
       cifras exactas; el contenedor deja de anunciar lo mismo
       dos veces. Sin ECharts, el contenedor conserva su rol.*/
    const etiquetaContenedor = nodo.getAttribute("aria-label") ||
      ("Gráfico «" + pieza.titulo + "»");
    const accesibleCanvas = () => {
      /* El canvas nace en setOption, no en init: se llama tras
         pintar (y tras cargar el mapa) y es idempotente. */
      const lienzo = nodo.querySelector("canvas");
      if (!lienzo) return;
      lienzo.setAttribute("role", "img");
      lienzo.setAttribute("aria-label", etiquetaContenedor);
      lienzo.setAttribute("aria-describedby", "resumen-grafico-" + pieza.id);
      nodo.removeAttribute("role");
      nodo.removeAttribute("aria-label");
      nodo.removeAttribute("aria-describedby");
    };
    accesibleCanvas();
    const categorias = [...new Set(puntos.map((p) => String(p.x)))];
    const seriesNombres = [...new Set(puntos.map((p) => p.serie || pieza.titulo))];
    let opcion;
    if (datos.tipo_grafico === "mapa" && datos.extras && datos.extras.geo) {
      const { estadoGeo, filasGeo } = geoAgregacion(pieza);
      const rutaGeo = estadoGeo.nivel === "comunidad"
        ? "/activos/geo-espana/espana.geojson"
        : estadoGeo.nivel === "provincia"
          ? "/activos/geo-espana/provincias.geojson"
          : "/activos/geo-espana/municipios/" +
            encodeURIComponent(estadoGeo.provincia) + ".geojson";
      const nombreMapa = "es-" + estadoGeo.nivel + "-" +
        (estadoGeo.provincia || estadoGeo.comunidad || "todo");
      const pintarMapa = (geojson) => {
        if (!document.body.contains(nodo)) return;
        window.echarts.registerMap(nombreMapa, geojson);
        /* Encuadre a los territorios con datos: España entera
           con Canarias deja la península diminuta en tarjeta. */
        const codigosDatos = new Set(filasGeo.map((f) => f.codigo));
        let minLon = 180, maxLon = -180, minLat = 90, maxLat = -90;
        const recorrer = (coords) => {
          if (typeof coords[0] === "number") {
            minLon = Math.min(minLon, coords[0]);
            maxLon = Math.max(maxLon, coords[0]);
            minLat = Math.min(minLat, coords[1]);
            maxLat = Math.max(maxLat, coords[1]);
          } else coords.forEach(recorrer);
        };
        (geojson.features || []).forEach((feature) => {
          if (codigosDatos.has(feature.properties.codigo)) {
            recorrer(feature.geometry.coordinates);
          }
        });
        const encuadre = minLon < maxLon
          ? [[minLon - 0.6, maxLat + 0.4], [maxLon + 0.6, minLat - 0.4]]
          : undefined;
        const valores = filasGeo.map((f) => f.valor)
          .filter((v) => v !== null && v !== undefined);
        const formatoY = (datos.extras && datos.extras.formato_y) || "numero";
        grafico.setOption({
          tooltip: { formatter: (param) => param.name + ": " +
            (param.value === null || param.value === undefined ||
              Number.isNaN(param.value)
              ? "sin datos"
              : formatearCifraUnica(param.value, formatoY)) },
          visualMap: { show: nodo.clientWidth >= 420,
            min: Math.min(0, ...valores),
            max: Math.max(1, ...valores), calculable: true,
            orient: "horizontal", itemWidth: 10, itemHeight: 60,
            text: ["Más", "Menos"], left: 0, bottom: 0,
            inRange: { color: [
              getComputedStyle(document.documentElement)
                .getPropertyValue("--pista").trim() || "#D3EFF3",
              getComputedStyle(document.documentElement)
                .getPropertyValue("--serie-0").trim() || "#007A8C"] } },
          series: [{ type: "map", map: nombreMapa, roam: true,
            nameProperty: "codigo",
            boundingCoords: encuadre,
            layoutCenter: ["50%", "48%"], layoutSize: "96%",
            label: { show: estadoGeo.nivel !== "municipio", fontSize: 8,
              formatter: (param) => {
                if (!param.data || param.data.value === null ||
                    param.data.value === undefined) return "";
                return nombreCortoGeo(param.data.nombreVisible || "");
              } },
            labelLayout: { hideOverlap: true },
            emphasis: { label: { show: true } },
            data: filasGeo.map((f) => ({
              name: f.codigo, value: f.valor,
              nombreVisible: f.nombre })) }],
        });
        accesibleCanvas();
        grafico.off("click");
        grafico.on("click", (param) => {
          const fila = filasGeo.find((f) =>
            String(f.codigo) === String(param.name));
          if (!fila) return;
          /* Editando, el mapa no cruza: el resto de gráficos ya no cruzan en
             edición y el mapa ponía «provincia =
             Andalucía» en plena composición. «Ver» baja de
             nivel sin filtrar. */
          if (PD.editando) {
            anunciar("Editando no se filtra por «" + fila.nombre +
              "»: guarda y sal de la edición para filtrar; " +
              "«Ver» baja de nivel sin filtrar.");
            return;
          }
          const { nivelDatos, orden } = geoAgregacion(pieza);
          const receta = (pieza.opciones &&
            pieza.opciones.arranque) || {};
          if (orden[estadoGeo.nivel] < orden[nivelDatos]) {
            /* Primer clic filtra Y profundiza: el resumen promete «Pulsa un
               territorio para filtrar» y antes solo bajaba de
               nivel sin filtrar. Profundizar sin filtrar sigue
               en el botón «Ver»; «Filtrar» filtra sin bajar. */
            profundizarGeo(pieza, fila);
            if (receta.columna) {
              ponerCruce(receta.columna, fila.valoresOriginales[0],
                pieza.id, fila.valoresOriginales, fila.nombre);
            }
          } else {
            if (receta.columna) {
              ponerCruce(receta.columna, fila.valoresOriginales[0],
                pieza.id, fila.valoresOriginales, fila.nombre);
            }
          }
        });
      };
      if (PD.geoJsonCache.has(rutaGeo)) {
        pintarMapa(PD.geoJsonCache.get(rutaGeo));
      } else {
        fetch(rutaGeo).then((r) => {
          if (!r.ok) throw new Error("mapa no disponible");
          return r.json();
        }).then((geojson) => {
          PD.geoJsonCache.set(rutaGeo, geojson);
          pintarMapa(geojson);
        }).catch(() => {
          nodo.textContent = "No se ha podido cargar el mapa; " +
            "las cifras están en la tabla siguiente.";
        });
      }
      PD.graficos.push(Object.assign(grafico, { __piezaId: pieza.id }));
      return;
    }
    if (datos.tipo_grafico === "anillo") {
      /* Sin leyenda ECharts: la lista HTML lleva nombre entero,
         cifra y% sin solapar el anillo. */
      const totalAnillo = puntos.reduce((suma, p) => suma + (Number(p.y) || 0), 0);
      const formatoY = (datos.extras && datos.extras.formato_y) || "numero";
      opcion = { tooltip: { formatter: (param) =>
          param.name + ": " + Number(param.value).toLocaleString("es-ES") +
          (formatoY === "moneda" ? " €" : "") +
          (totalAnillo ? " (" + (100 * param.value / totalAnillo)
            .toLocaleString("es-ES", { maximumFractionDigits: 1 }) + " %)" : "") },
        series: [{ type: "pie", radius: ["42%", "74%"],
          center: ["50%", "50%"],
          /* Etiqueta directa en el
             segmento (nombre y%) además de la leyenda, y
             patrón distinto por segmento: en grises cada
             parte se sabe cuál es sin ir a la tabla. */
          labelLayout: { hideOverlap: true },
          /* Dentro del segmento solo el % y solo si el
             segmento lo admite: el nombre entero ya va en la
             leyenda HTML con su cifra, y nombre+% dentro se
             solapaba en segmentos chicos y en móvil. */
          label: { show: true, position: "inside",
            fontSize: 11, fontWeight: 700, lineHeight: 12,
            color: oscuro ? "#05303B" : "#ffffff",
            formatter: (param) => totalAnillo &&
                100 * param.value / totalAnillo >= 12
              ? (100 * param.value / totalAnillo)
                  .toLocaleString("es-ES",
                    { maximumFractionDigits: 0 }) + " %"
              : "" },
          data: puntos.map((p, indice) => ({
            name: String(p.x), value: p.y,
            itemStyle: { ...(estiloCruce(p.x) || {}),
              decal: patronSerie(indice, oscuro) } })) }] };
    } else if (datos.tipo_grafico === "dispersion" ||
               datos.tipo_grafico === "mapa_puntos") {
      const esMapaPuntos = datos.tipo_grafico === "mapa_puntos";
      opcion = {
        xAxis: esMapaPuntos ? { name: "Longitud", scale: true } : {},
        yAxis: esMapaPuntos ? { name: "Latitud", scale: true, splitNumber: 2,
            axisLabel: { hideOverlap: true } } : {},
        tooltip: esMapaPuntos ? { formatter: (param) =>
          "Latitud " + Number(param.value[1]).toLocaleString("es-ES",
            { minimumFractionDigits: 4, maximumFractionDigits: 4 }) +
          ", longitud " + Number(param.value[0]).toLocaleString("es-ES",
            { minimumFractionDigits: 4, maximumFractionDigits: 4 }) } : {},
        series: [{ type: "scatter",
          data: puntos.map((p) => {
            const estilo = estiloCruce(p.x);
            /* Elegido más grande y resto pequeño y atenuado:
               solo la opacidad no se leía en la captura. */
            return estilo
              ? { value: [p.x, p.y], itemStyle: estilo,
                  symbolSize: estilo.opacity === 1 ? 15 : 8 }
              : { value: [p.x, p.y] };
          }) }] };
    } else if (datos.tipo_grafico === "mapa_calor") {
      const ys = [...new Set(puntos.map((p) => String(p.y)))];
      const valoresCalor = puntos.map((p) =>
        Number(p.extras && p.extras.valor) || 0)
        .filter((valor) => Number.isFinite(valor));
      /* Escala con min/max reales y sitio reservado: sin ellos
         todo salía rojo y la escala tapaba las etiquetas.
         Sin celdas (filtro que lo deja vacío) o con todas
         iguales, min=max/Infinity hacía que ECharts
         interpolara un color «undefined» y el recálculo entero
         se presentaba como fallido: tramo real siempre. La escala va
         abajo del todo y el grid reserva etiquetas + escala,
         para que Menos/Más no tape las columnas. */
      const anchoCeldaCalor = (nodo.clientWidth || 320) /
        Math.max(1, categorias.length);
      const altoCeldaCalor = Math.max(0,
        (nodo.clientHeight || 160) - 80) /
        Math.max(1, ys.length);
      const minCalor = valoresCalor.length ? Math.min(...valoresCalor) : 0;
      const maxCalor = valoresCalor.length
        ? Math.max(...valoresCalor) : 1;
      opcion = {
        grid: { top: 8, bottom: 72, left: 8, right: 8, containLabel: true },
        xAxis: { type: "category", data: categorias,
          axisLabel: { fontSize: 11, interval: 0, hideOverlap: true,
            margin: 6 },
          splitArea: { show: true } },
        yAxis: { type: "category", data: ys,
          axisLabel: { fontSize: 11, interval: 0,
            hideOverlap: true }, splitArea: { show: true } },
        visualMap: { min: minCalor,
          max: maxCalor > minCalor ? maxCalor : minCalor + 1,
          calculable: false,
          orient: "horizontal", left: "center", bottom: 0,
          itemWidth: 60, itemHeight: 8, text: ["Más", "Menos"],
          textGap: 6,
          inRange: { color: ["#FFFFFF", "#955300", "#855400"] } },
        tooltip: { formatter: (param) => categorias[param.value[0]] +
          " · " + ys[param.value[1]] + ": " +
          Number(param.value[2]).toLocaleString("es-ES") },
        series: [{ type: "heatmap",
          /* La cifra de celda se
             dimensiona a su celda para no pisarse con la
             vecina; si ni a 8 px cabe, no se enseña pisada
             (resumen, tabla y tooltip la dicen entera). */
          labelLayout: { hideOverlap: true },
          label: { show: categorias.length * ys.length <= 36 &&
              anchoCeldaCalor >= 26 && altoCeldaCalor >= 14,
            fontSize: Math.max(8, Math.min(10,
              Math.floor(anchoCeldaCalor / 3.4))),
            formatter: (param) =>
              Number(param.value[2]).toLocaleString("es-ES") },
          itemStyle: { borderColor: "#fff", borderWidth: 1 },
          data: puntos.map((p) =>
            [categorias.indexOf(String(p.x)), ys.indexOf(String(p.y)),
             (p.extras && p.extras.valor) || 0]) }] };
    } else {
      // Pieza baja (una pantalla a 768): pocas marcas en los ejes
      // y letra pequeña, o las etiquetas se apilan solapadas. La
      // tendencia enseña unas seis fechas en horizontal, no todas
      // en diagonal pisándose.
      const altoGrafico = nodo.clientHeight || 120;
      const esLinea = datos.tipo_grafico === "linea";
      /* Top 10 y etiquetas largas en barras horizontales con el
         nombre entero: en vertical salían
         diagonales truncadas a «Producto 00 edi…» en lectura,
         mientras a 780 px el mismo top 10 pintaba horizontal
         con etiquetas enteras. Horizontal siempre que haya
         7+ categorías o nombres largos, con la etiqueta
         completa a la izquierda (salto de línea si hace falta,
         nunca «…») y alto útil de pieza para que quepan. */
      const etiquetaMasLarga = Math.max(0, ...categorias.map((c) => c.length));
      const esHorizontal = !esLinea &&
        datos.tipo_grafico !== "barras_apiladas" &&
        seriesNombres.length === 1 &&
        (categorias.length >= 7 || etiquetaMasLarga > 24);
      const anchoEtiqueta = esHorizontal
        ? Math.max(150, Math.min(340,
            Math.floor((nodo.clientWidth || 640) * 0.44)))
        : Math.max(56, Math.floor(
            (nodo.clientWidth || 420) / Math.max(1, categorias.length)) - 8);
      /* Tendencia: unas seis etiquetas repartidas
         incluyendo siempre la primera y la última; con interval
         fijo el último punto (sem. 14/12) quedaba sin etiqueta. */
      const indicesTendencia = new Set();
      if (esLinea && categorias.length) {
        /* Las que caben sin pisarse según el ancho real de la
           pieza: en móvil 390 las 12 etiquetas «ene 2026» se
           solapaban («feb 2026mar 2026…»); en PC ancho siguen
           todas. Primera y última siempre; los botones de
           periodo debajo dan todos los meses. */
        const anchoEtiquetaLinea = Math.max(48,
          etiquetaMasLarga * 6.2 + 12);
        const caben = Math.max(2, Math.floor(
          (nodo.clientWidth || 640) / anchoEtiquetaLinea));
        const cuantas = Math.min(
          categorias.length <= 12 ? categorias.length : 6,
          caben);
        for (let i = 0; i < cuantas; i += 1) {
          indicesTendencia.add(cuantas === 1 ? 0
            : Math.round(i * (categorias.length - 1) / (cuantas - 1)));
        }
      }
      const ejeCategoria = { type: "category", data: categorias,
        boundaryGap: !esLinea, inverse: esHorizontal,
        axisLabel: { fontSize: 11,
          /*Categorías de apiladas y meses de la línea sin
             pisarse en pieza estrecha. */
          hideOverlap: esLinea ||
            datos.tipo_grafico === "barras_apiladas",
          width: esLinea ? undefined : anchoEtiqueta,
          overflow: esLinea ? undefined : "break",
          lineHeight: 13,
          interval: esLinea
            ? (indice) => indicesTendencia.has(indice) : 0,
          rotate: 0,
          formatter: esLinea
            ? (valor) => String(valor).replace(/^semana del /, "")
            : (valor) => String(valor) } };
      const ejeValor = { splitNumber: altoGrafico < 90 ? 1 : altoGrafico < 140 ? 2 : 3,
          // Aire sobre la barra mayor para su cifra: sin él la
          // etiqueta se corta contra el borde de la pieza.
          max: (() => {
            /* En apiladas el techo
               es la suma de la pila por categoría; con el
               mayor tramo suelto la última serie quedaba
               recortada fuera del gráfico y ni patrón ni
               etiqueta podían distinguirla. */
            const mayor = datos.tipo_grafico === "barras_apiladas"
              ? Math.max(0, ...categorias.map((categoria) =>
                  puntos.filter((p) => p.x === categoria)
                    .reduce((suma, p) =>
                      suma + Math.max(0, Number(p.y) || 0), 0)))
              : Math.max(...puntos.map((p) => Number(p.y) || 0), 0);
            if (!mayor) return undefined;
            const bruto = mayor * (esLinea ? 1.15 : 1.18);
            const paso = 10 ** Math.max(0, Math.floor(Math.log10(bruto)) - 1);
            return Math.ceil(bruto / paso) * paso;
          })(),
          axisLabel: { fontSize: 10.5, hideOverlap: true,
            formatter: (valor) => Number(valor).toLocaleString("es-ES",
              { maximumFractionDigits: 2 }) +
              (((datos.extras || {}).formato_y) === "moneda" ? " €"
                : ((datos.extras || {}).formato_y) === "porcentaje" ? " %" : "") } };
      opcion = {
        // containLabel ya reserva sitio para las etiquetas:
        // márgenes grandes además dejaban el plot en 10 px y las
        // barras como una raya contra el eje.
        grid: { top: esLinea ? 6 : esHorizontal ? 2 : 14, bottom: 2,
          left: 2, right: esHorizontal ? 44 : esLinea ? 30 : 10,
          containLabel: true },
        tooltip: { formatter: (param) => {
          const valor = Array.isArray(param.value) ? param.value[1] : param.value;
          /* En apiladas el tooltip
             nombra categoría y serie (provincia · municipio). */
          const nombreTooltip = datos.tipo_grafico ===
              "barras_apiladas" && param.seriesName
            ? param.name + " · " + param.seriesName : param.name;
          return nombreTooltip + ": " + (valor === null || valor === undefined
            ? "sin datos"
            : formatearCifraUnica(
                valor, (datos.extras || {}).formato_y));
        } },
        /* Apiladas lleva su
           leyenda HTML en flujo; la de ECharts se pisaba con
           las etiquetas. El resto de multiserie la conserva. */
        legend: seriesNombres.length > 1 &&
            datos.tipo_grafico !== "barras_apiladas"
          ? {} : undefined,
        xAxis: esHorizontal ? ejeValor : ejeCategoria,
        yAxis: esHorizontal ? ejeCategoria : ejeValor,
        series: seriesNombres.map((nombre, indiceSerie) => ({
          name: nombre,
          type: datos.tipo_grafico === "linea" ? "line" : "bar",
          /* En apiladas cada serie
             lleva su patrón (visible en grises) además de la
             leyenda; el estilo de cruce se fusiona encima. */
          itemStyle: datos.tipo_grafico === "barras_apiladas"
            ? { decal: patronSerie(indiceSerie, oscuro) }
            : undefined,
          /* Hueco nulo = corte visible: la línea nunca
             puentea un periodo sin filas. */
          connectNulls: false,
          showSymbol: datos.tipo_grafico === "linea",
          symbolSize: 5,
          lineStyle: datos.tipo_grafico === "linea" && periodoElegido
            ? { opacity: 0.45 } : undefined,
          // La cifra dentro de la barra, arriba: encima se
          // cortaba contra la nota en la pieza baja del mapa.
          // La cifra encima de la barra, fuera: dentro de una
          // barra corta (top 10 contra «Otros») no se leía.
          /* En apiladas la cifra va
             dentro de su tramo y sin pisarse (hideOverlap; la
             exacta sigue en resumen, tabla y tooltip).
             la etiqueta directa nombra
             también la serie en el tramo, además de la
             leyenda, para casar tramo y serie sin color. */
          labelLayout: { hideOverlap: true },
          label: datos.tipo_grafico === "linea" ? undefined
            : { show: true,
                position: datos.tipo_grafico === "barras_apiladas"
                  ? "inside"
                  : esHorizontal ? "right" : "top",
                fontSize: 10.5,
                lineHeight: 12,
                fontWeight: datos.tipo_grafico ===
                    "barras_apiladas" ? 600 : undefined,
                color: datos.tipo_grafico === "barras_apiladas"
                  ? (oscuro ? "#05303B" : "#ffffff") : undefined,
                formatter: (param) =>
                param.value === null || param.value === undefined
                  ? "sin datos"
                  : (datos.tipo_grafico === "barras_apiladas" &&
                      param.seriesName
                      ? nombreDistinguible(param.seriesName, 18) +
                        "\n" : "") +
                    formatearCifraUnica(
                      param.value, (datos.extras || {}).formato_y) },
          stack: datos.tipo_grafico === "barras_apiladas" ? "total" : undefined,
          data: categorias.map((categoria) => {
            const punto = puntos.find((p) => String(p.x) === categoria &&
              (p.serie || pieza.titulo) === nombre);
            const valorPunto = punto ? punto.y : null;
            if (datos.tipo_grafico === "linea") {
              if (!periodoElegido) return valorPunto;
              return esPeriodoElegido(categoria)
                ? { value: valorPunto, symbolSize: 13,
                    itemStyle: { opacity: 1, color: "#955300",
                      borderColor: "#855400", borderWidth: 3 } }
                : { value: valorPunto, symbolSize: 5,
                    itemStyle: { opacity: 0.25 } };
            }
            const estilo = estiloCruce(categoria);
            return estilo
              ? { value: valorPunto, itemStyle: estilo }
              : valorPunto;
          }),
        })),
      };
    }
    // Sin animación: la cifra se lee al instante y ninguna
    // captura pilla las barras a medio crecer.
    /* Paleta del tema (-serie-*): la de fábrica de ECharts
       bajaba a 1,56:1 sobre blanco en el anillo. La
       leyenda HTML usa las mismas variables. */
    const estiloTema = getComputedStyle(document.documentElement);
    opcion.color = [0, 1, 2, 3, 4, 5].map((i) =>
      estiloTema.getPropertyValue("--serie-" + i).trim()).filter(Boolean);
    opcion.animation = false;
    opcion.textStyle = {
      fontSize: Math.round(12 * (definicion().zoom || 1)) };
    try {
      grafico.setOption(opcion);
    } catch (error) {
      /* Un gráfico que no pinta no tumba el recálculo entero
         ni se disfraza de «no se ha podido recalcular»: su
         hueco lo dice y las cifras siguen en la tabla. */
      nodo.textContent = "Este gráfico no se ha podido pintar (" +
        error.message + "); las cifras están en «Ver cifras " +
        "exactas en tabla».";
      grafico.__piezaId = pieza.id;
      PD.graficos.push(grafico);
      return;
    }
    accesibleCanvas();
    grafico.__piezaId = pieza.id;
    /* Pulsar para preguntar: una barra, un tramo del
       anillo o un punto de la tendencia filtra el resto. */
    const receta = (pieza.opciones && pieza.opciones.arranque) || {};
    if (receta.rol && !PD.editando) {
      grafico.on("click", (params) => {
        const conMayus = Boolean(params.event && params.event.event &&
          params.event.event.shiftKey);
        if (receta.rol === "tendencia" ||
            datos.tipo_grafico === "linea") {
          const filtroPeriodo = (definicion().filtros || []).find((f) =>
            f.opciones && f.opciones.arranque &&
            f.opciones.arranque.rol === "filtro_periodo");
          const opcion = filtroPeriodo &&
            (filtroPeriodo.datos.opciones || []).find((o) =>
              o.etiqueta === params.name);
          if (filtroPeriodo && opcion && conMayus) {
            bajarAlDetalle(pieza.id, { periodo: opcion.valor },
              opcion.etiqueta);
          } else if (filtroPeriodo && opcion) {
            /* Segundo clic en el mismo punto deshace:
               vuelve a «Todo», no reaplica el mismo periodo. */
            const yaPuesto = String(filtroPeriodo.datos.seleccion) ===
              String(opcion.valor);
            aplicarInteraccion((def) => {
              const filtro = def.filtros.find(
                (f) => f.id === filtroPeriodo.id);
              if (filtro) {
                filtro.datos.seleccion = yaPuesto ? "todo" : opcion.valor;
              }
            }, afectadasArranque(null),
            yaPuesto ? "Filtro quitado: todo el periodo"
              : "Periodo " + opcion.etiqueta);
          } else {
            anunciar("Ese punto es " + params.name +
              ": elige ese periodo en el filtro de arriba.");
          }
        } else if ((receta.rol === "dispersion" ||
            datos.tipo_grafico === "dispersion") && receta.columna &&
            Array.isArray(params.value)) {
          /* Antes la rama de columna capturaba el nombre de
             serie y el punto de dispersión nunca filtraba. La
             dispersión del catálogo nace grafico_manual con
             subtipo dispersion:
             sin el espejo por tipo_grafico —el mismo que ya
             tiene tendencia con linea— su clic caía en la rama
             de columna por params.name y no cruzaba, aunque el
             teclado sí filtraba. mapa_puntos comparte scatter
             pero no es dispersion y no entra aquí. */
          if (conMayus) {
            bajarAlDetalle(pieza.id,
              { columna: receta.columna, valores: [params.value[0]] },
              String(receta.columna).replaceAll("_", " ") + " = " +
                params.value[0]);
          } else {
            ponerCruce(receta.columna, params.value[0], pieza.id);
          }
        } else if (receta.columna && params.name !== undefined &&
            params.name !== "" && params.name !== "Otros") {
          if (conMayus) {
            bajarAlDetalle(pieza.id,
              { columna: receta.columna, valores: [params.name] },
              params.name);
          } else {
            ponerCruce(receta.columna, params.name, pieza.id);
          }
        } else if (params.name === "Otros" &&
            esOtrosAgrupado(pieza) && receta.columna) {
          if (conMayus) {
            bajarAlDetalle(pieza.id,
              { columna: receta.columna,
                valores: excluidosOtros(pieza), excluir: true },
              ETIQUETA_OTROS);
          } else {
            cruzarPorOtros(pieza, receta);
          }
        } else if (params.name === "Otros") {
          anunciar("«Otros» es la suma de las categorías que no " +
            "entran en el top 10.");
        }
      });
    }
    PD.graficos.push(grafico);
    // La rejilla asienta su altura después de pintar: sin esto el
    // gráfico nace en el hueco mínimo y queda aplastado (barras
    // invisibles y etiquetas pisadas a 9 piezas).
    if (window.ResizeObserver) {
      const observador = new ResizeObserver(() => {
        try { grafico.resize(); } catch (e) { observador.disconnect(); }
      });
      observador.observe(nodo);
      grafico.__observador = observador;
    }
  });
}
