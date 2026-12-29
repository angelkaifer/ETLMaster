"use strict";
let suprimirClicLienzo = false;
$("lienzo").addEventListener("click", (evento) => {
  /* El clic que sigue a arrastrar la vista no deselecciona nada. */
  if (suprimirClicLienzo) { suprimirClicLienzo = false; return; }
  if (evento.target === $("lienzo") || evento.target === $("svg-conexiones")) {
    estado.conexionSeleccionada = null;
    pintarConexiones(); pintarBarraConexion();
    limpiarSeleccionNodos(true);
    /* Clic en el vacio deselecciona y el panel se va. */
    if (estado.panelSeleccion &&
        estado.panelSeleccion.tipo === "nodo") {
      deseleccionarPanel(false);
    }
  }
});


/* ---------- Selección de nodos ----------
   Primer clic: solo selecciona. Clic sobre el ya seleccionado (único):
   abre edición (paso) o vistazo (fuente, salida, caja). Marco con
   Ctrl+arrastrar en el vacío, Ctrl+clic y Ctrl+Espacio hacen la
   selección múltiple para eliminar varios a la vez, con cuentas en
   llano, confirmación y deshacer (Ctrl+Z, por el historial de
   guardarFlujo). Las fuentes de entrada se pueden seleccionar, pero
   no se quitan desde el lienzo, igual que en su menú: se quitan en
   Llegada, y la barra lo dice con palabras. */
function nodosSeleccionadosValidos() {
  estado.nodosSeleccionados = estado.nodosSeleccionados
    .filter((id) => nodoDe(id));
  return estado.nodosSeleccionados.map((id) => nodoDe(id));
}
function cuentasSeleccion(nodos) {
  const eliminables = nodos.filter((n) => n.tipo !== "fuente");
  const idsFuera = new Set();
  let hijos = 0;
  for (const nodo of eliminables) {
    idsFuera.add(nodo.id);
    for (const hijo of hijosDe(nodo)) {
      if (!idsFuera.has(hijo.id)) hijos += 1;
      idsFuera.add(hijo.id);
    }
  }
  return {
    pasos: eliminables.filter((n) => n.tipo === "accion").length,
    salidas: eliminables.filter((n) => n.tipo === "salida").length,
    cajas: eliminables.filter((n) => n.tipo === "repetir").length,
    fuentes: nodos.filter((n) => n.tipo === "fuente").length,
    hijos,
    eliminables,
    idsFuera,
    conexiones: estado.flujo.conexiones.filter((c) =>
      idsFuera.has(c.origen_id) || idsFuera.has(c.destino_id)).length,
  };
}
function textoCuentasSeleccion(cuentas, total) {
  const partes = [];
  if (cuentas.pasos) partes.push(plural(cuentas.pasos, "paso", "pasos"));
  if (cuentas.salidas)
    partes.push(plural(cuentas.salidas, "salida", "salidas"));
  if (cuentas.cajas) partes.push(plural(cuentas.cajas, "caja", "cajas") +
    (cuentas.hijos ? " con sus " +
      plural(cuentas.hijos, "paso de dentro", "pasos de dentro") : ""));
  if (cuentas.fuentes)
    partes.push(plural(cuentas.fuentes, "fuente de entrada",
      "fuentes de entrada"));
  let texto = plural(total, "nodo seleccionado", "nodos seleccionados") +
    (partes.length ? ": " + partes.join(", ") + "." : ".");
  if (cuentas.eliminables.length && cuentas.conexiones)
    texto += " Al eliminar se quitan también " +
      plural(cuentas.conexiones, "conexión", "conexiones") + ".";
  if (cuentas.fuentes)
    texto += " " + (cuentas.fuentes === 1
      ? "La fuente de entrada no se quita desde el lienzo: se queda " +
        "(se quita en «2 · Llegada de datos»)."
      : "Las fuentes de entrada no se quitan desde el lienzo: se " +
        "quedan (se quitan en «2 · Llegada de datos»).");
  if (cuentas.eliminables.length)
    texto += " Puedes deshacerlo con Ctrl+Z.";
  return texto;
}
function pintarSeleccionNodos() {
  const nodos = nodosSeleccionadosValidos();
  document.querySelectorAll("#lienzo .nodo").forEach((elemento) => {
    const elegido = estado.nodosSeleccionados.includes(elemento.dataset.nodo) ||
      (estado.panelSeleccion && estado.panelSeleccion.tipo === "nodo" &&
        estado.panelSeleccion.id === elemento.dataset.nodo);
    elemento.classList.toggle("seleccionado", elegido);
    elemento.classList.toggle("en-seleccion",
      estado.nodosSeleccionados.includes(elemento.dataset.nodo));
    if (elemento.dataset.etiquetaBase)
      elemento.setAttribute("aria-label", elemento.dataset.etiquetaBase +
        (estado.nodosSeleccionados.includes(elemento.dataset.nodo)
          ? " Seleccionado." : ""));
  });
  const barra = $("barra-seleccion");
  if (!barra) return;
  /* La barra con cuentas sale con selección múltiple; con uno solo,
     el anillo y el anuncio ya lo dicen y no se mueve el lienzo. */
  const visible = nodos.length >= 2;
  barra.hidden = !visible;
  barra.classList.toggle("visible", visible);
  if (visible) {
    const cuentas = cuentasSeleccion(nodos);
    $("texto-seleccion").textContent =
      textoCuentasSeleccion(cuentas, nodos.length);
    const eliminar = $("boton-eliminar-seleccion");
    eliminar.disabled = !cuentas.eliminables.length;
    eliminar.textContent = cuentas.eliminables.length
      ? "Eliminar seleccionados (" + cuentas.eliminables.length + ")"
      : "Eliminar seleccionados";
  }
}
function fijarSeleccionNodos(ids, anuncio) {
  estado.nodosSeleccionados = [...new Set(ids)].filter((id) => nodoDe(id));
  if (estado.nodosSeleccionados.length === 1)
    estado.ultimoNodoUsadoId = estado.nodosSeleccionados[0];
  pintarSeleccionNodos();
  if (anuncio) anunciar(anuncio);
}
function alternarSeleccionNodo(nodo) {
  const ya = estado.nodosSeleccionados.includes(nodo.id);
  fijarSeleccionNodos(ya
    ? estado.nodosSeleccionados.filter((id) => id !== nodo.id)
    : [...estado.nodosSeleccionados, nodo.id]);
  const total = estado.nodosSeleccionados.length;
  anunciar(ya
    ? "«" + nombreNodoVisible(nodo) + "» fuera de la selección. " +
      (total ? plural(total, "nodo seleccionado", "nodos seleccionados") + "."
        : "Sin selección.")
    : "«" + nombreNodoVisible(nodo) + "» añadido a la selección. " +
      plural(total, "nodo seleccionado", "nodos seleccionados") + ".");
}
function limpiarSeleccionNodos(avisar) {
  if (!estado.nodosSeleccionados.length) return;
  estado.nodosSeleccionados = [];
  pintarSeleccionNodos();
  /* La lista dice la verdad al instante; sin repintar,
     tarjeta y detalle seguian «Seleccionada» + aria-current
     hasta que otra cosa repintaba. El foco se conserva vivo. */
  if (typeof listaPasosVisible !== "undefined" && listaPasosVisible)
    pintarListaPasos();
  if (avisar) anunciar("Selección quitada.");
}
/* Cuentas: si el panel ya está en la mesa (recogido, vistazo
   o amplio), sigue al paso recién seleccionado en el lienzo con
   su mismo tamaño: sus cuentas son las del paso seleccionado, no
   las del anterior hasta pedir «Ver datos». Sin panel, el primer
   clic sigue solo seleccionando, como estaba. */
function seguirPanelSeleccionado(nodo, elemento) {
  if (!estado.panelSeleccion || estado.panelSeleccion.tipo !== "nodo" ||
      estado.panelSeleccion.id === nodo.id) return;
  abrirPanel(nodo, estado.panelEstado || "recogido", elemento);
}
function abrirNodoSeleccionado(nodo, elemento) {
  /* Una vez seleccionado, un clic abre según el nodo, como antes:
     paso = edición; fuente, salida y caja = vistazo de sus datos. */
  if (nodo.tipo === "accion") abrirEditor(nodo);
  else abrirPanel(nodo, "vistazo", elemento);
}
async function eliminarSeleccionados() {
  const nodos = nodosSeleccionadosValidos();
  const cuentas = cuentasSeleccion(nodos);
  if (!cuentas.eliminables.length) {
    anunciar("No hay nada que eliminar desde el lienzo: las fuentes " +
      "de entrada se quitan en «2 · Llegada de datos».");
    return;
  }
  if (!await confirmarCapa({ titulo: "¿Eliminar lo seleccionado?",
      texto: "Se eliminará " +
        textoCuentasSeleccion(cuentas, nodos.length) +
        " Puedes deshacerlo con Ctrl+Z.",
      aceptar: "Eliminar", peligro: true })) return;
  for (const id of cuentas.idsFuera) limpiarSeleccionPanel("nodo", id);
  if (estado.cajaAbierta && cuentas.idsFuera.has(estado.cajaAbierta))
    estado.cajaAbierta = null;
  estado.flujo.nodos = estado.flujo.nodos
    .filter((n) => !cuentas.idsFuera.has(n.id));
  estado.flujo.conexiones = estado.flujo.conexiones
    .filter((c) => !cuentas.idsFuera.has(c.origen_id) &&
      !cuentas.idsFuera.has(c.destino_id));
  /* Las fuentes seleccionadas se quedan y siguen seleccionadas. */
  estado.nodosSeleccionados = estado.nodosSeleccionados
    .filter((id) => !cuentas.idsFuera.has(id));
  pintarLienzo();
  const cuantos = cuentas.eliminables.length;
  if (await guardarFlujo("Eliminados " +
      plural(cuantos, "nodo", "nodos") + "."))
    invalidarPanelTrasFlujo();
  anunciar("Eliminados " + plural(cuantos, "nodo", "nodos") + ".");
  const siguiente = document.querySelector("#lienzo .nodo") ||
    $("boton-anadir-salida");
  if (siguiente) siguiente.focus();
}
$("boton-eliminar-seleccion").addEventListener("click", eliminarSeleccionados);
$("boton-quitar-seleccion").addEventListener("click", () => {
  limpiarSeleccionNodos(true);
  const lienzo = $("lienzo-envoltura");
  if (lienzo) lienzo.focus();
});

/* Pan del lienzo: arrastrar en el vacío mueve la vista con
   el ratón; con tacto manda el desplazamiento nativo del contenedor,
   que ya mueve la vista y conserva el zoom de pinza. Al arrastrar un
   nodo o una flecha de conexión hasta el borde visible, la vista se
   desplaza sola para poder seguir llevándolo, y «Volver al centro»
   encuadra todos los nodos. */
const MARGEN_AUTO_PAN = 56;
const VELOCIDAD_AUTO_PAN = 18;
function desplazarVistaSiBorde(clientX, clientY, idEnvoltura) {
  const envoltura = $(idEnvoltura || "lienzo-envoltura");
  const rect = envoltura.getBoundingClientRect();
  /* Lejos del lienzo no hay auto-desplazamiento: solo junto al borde. */
  if (clientX < rect.left - 64 || clientX > rect.right + 64 ||
      clientY < rect.top - 64 || clientY > rect.bottom + 64)
    return { x: 0, y: 0 };
  const velocidad = (distancia) => distancia >= MARGEN_AUTO_PAN ? 0
    : Math.ceil((1 - Math.max(0, distancia) / MARGEN_AUTO_PAN) *
        VELOCIDAD_AUTO_PAN);
  let dx = 0, dy = 0;
  if (clientX < rect.left + MARGEN_AUTO_PAN)
    dx = -velocidad(clientX - rect.left);
  else if (clientX > rect.right - MARGEN_AUTO_PAN)
    dx = velocidad(rect.right - clientX);
  if (clientY < rect.top + MARGEN_AUTO_PAN)
    dy = -velocidad(clientY - rect.top);
  else if (clientY > rect.bottom - MARGEN_AUTO_PAN)
    dy = velocidad(rect.bottom - clientY);
  if (!dx && !dy) return { x: 0, y: 0 };
  const antesX = envoltura.scrollLeft, antesY = envoltura.scrollTop;
  envoltura.scrollLeft += dx;
  envoltura.scrollTop += dy;
  return { x: envoltura.scrollLeft - antesX,
    y: envoltura.scrollTop - antesY };
}
/* Bucle mientras dura el arrastre: desplaza también con el puntero
   quieto pegado al borde, y avisa para recolocar lo arrastrado. */
function crearAutoPan(alDesplazar, idEnvoltura) {
  let punto = null, cuadro = null;
  const paso = () => {
    cuadro = null;
    if (!punto) return;
    const desplazamiento = desplazarVistaSiBorde(
      punto.clientX, punto.clientY, idEnvoltura);
    if (desplazamiento.x || desplazamiento.y) alDesplazar(punto);
    cuadro = requestAnimationFrame(paso);
  };
  return {
    actualizar(clientX, clientY) {
      punto = { clientX, clientY };
      if (!cuadro) cuadro = requestAnimationFrame(paso);
    },
    parar() {
      punto = null;
      if (cuadro) cancelAnimationFrame(cuadro);
      cuadro = null;
    },
  };
}
/* Zoom de las dos formas: controles visibles (,%, +,
   Encajar) y tambien Ctrl+rueda y teclado sobre el lienzo; el
   pellizco sigue siendo el zoom del navegador. */
estado.lienzoZoom = 1;
function aplicarZoomLienzo() {
  $("lienzo").style.transform = "scale(" + estado.lienzoZoom + ")";
  $("lienzo-zoom-nivel").textContent =
    Math.round(estado.lienzoZoom * 100) + " %";
}
function fijarZoomLienzo(zoom, suelo) {
  /* Suelo manual 10 %; Encajar pasa el suyo, mas bajo, para que
     un flujo ancho quepa entero en movil sin recorte lateral. */
  const minimo = suelo === undefined ? 0.1 : suelo;
  estado.lienzoZoom = Math.max(minimo, Math.min(1.6, zoom));
  aplicarZoomLienzo();
}
$("lienzo-zoom-mas").addEventListener("click", () => {
  fijarZoomLienzo(estado.lienzoZoom + 0.15);
  anunciar("Zoom del lienzo al " +
    Math.round(estado.lienzoZoom * 100) + " por ciento.");
});
$("lienzo-zoom-menos").addEventListener("click", () => {
  fijarZoomLienzo(estado.lienzoZoom - 0.15,
    Math.min(0.1, estado.lienzoZoom));
  anunciar("Zoom del lienzo al " +
    Math.round(estado.lienzoZoom * 100) + " por ciento.");
});
$("lienzo-encajar").addEventListener("click", () => {
  const envoltura = $("lienzo-envoltura");
  const elementos = [...$("lienzo").querySelectorAll(".nodo")];
  if (!elementos.length) {
    fijarZoomLienzo(1);
    envoltura.scrollLeft = 0; envoltura.scrollTop = 0;
    anunciar("Vista al principio del lienzo: todavía no hay nodos.");
    return;
  }
  const minX = Math.min(...elementos.map((el) => el.offsetLeft));
  const minY = Math.min(...elementos.map((el) => el.offsetTop));
  const maxX = Math.max(...elementos.map(
    (el) => el.offsetLeft + el.offsetWidth));
  const maxY = Math.max(...elementos.map(
    (el) => el.offsetTop + el.offsetHeight));
  /* Encajar respeta la franja inferior de los controles flotantes
     (zoom a la izquierda, Volver al centro a la derecha; en movil
     el zoom ocupa dos filas): la pieza inferior nunca queda bajo
     ellos tapando, p. ej., «Enviar a exportar». */
  const controlesZoom = document.querySelector(".controles-zoom-lienzo");
  const botonVolver = $("boton-volver-centro");
  const reservaInferior = Math.max(
    controlesZoom ? controlesZoom.offsetHeight : 0,
    botonVolver ? botonVolver.offsetHeight : 0) + 24;
  const altoUtil = Math.max(96, envoltura.clientHeight - reservaInferior);
  const zoom = Math.min(
    (envoltura.clientWidth - 48) / Math.max(1, maxX - minX),
    (altoUtil - 24) / Math.max(1, maxY - minY), 1);
  /* Manda la dimension que mas exige: si el flujo es mas ancho
     que alto, el zoom sale del ancho util real y todo el flujo
     queda dentro del lienzo, sin recorte lateral. */
  fijarZoomLienzo(zoom, 0.01);
  envoltura.scrollLeft = Math.max(0,
    (minX + maxX) / 2 * estado.lienzoZoom - envoltura.clientWidth / 2);
  envoltura.scrollTop = Math.max(0,
    (minY + maxY) / 2 * estado.lienzoZoom - altoUtil / 2);
  anunciar("Todos los nodos encajados en la vista, zoom al " +
    Math.round(estado.lienzoZoom * 100) + " por ciento.");
});
$("lienzo-envoltura").addEventListener("wheel", (evento) => {
  if (!evento.ctrlKey && !evento.metaKey) return;
  evento.preventDefault();
  fijarZoomLienzo(estado.lienzoZoom +
    (evento.deltaY < 0 ? 0.1 : -0.1),
    Math.min(0.1, estado.lienzoZoom));
}, { passive: false });
$("lienzo-envoltura").addEventListener("keydown", (evento) => {
  if (evento.target !== $("lienzo-envoltura")) return;
  if (evento.key === "+" || evento.key === "=") {
    evento.preventDefault();
    fijarZoomLienzo(estado.lienzoZoom + 0.15);
  } else if (evento.key === "-") {
    evento.preventDefault();
    fijarZoomLienzo(estado.lienzoZoom - 0.15,
      Math.min(0.1, estado.lienzoZoom));
  } else if (evento.key === "0") {
    evento.preventDefault();
    fijarZoomLienzo(1);
  }
});
function volverAlCentro() {
  const envoltura = $("lienzo-envoltura");
  const lienzo = $("lienzo");
  const elementos = [...lienzo.querySelectorAll(".nodo")];
  if (!elementos.length) {
    envoltura.scrollLeft = 0;
    envoltura.scrollTop = 0;
    anunciar("Vista al principio del lienzo: todavía no hay nodos.");
    return;
  }
  const zoom = estado.lienzoZoom || 1;
  const minX = Math.min(...elementos.map((el) => el.offsetLeft)) * zoom;
  const minY = Math.min(...elementos.map((el) => el.offsetTop)) * zoom;
  const maxX = Math.max(...elementos.map(
    (el) => el.offsetLeft + el.offsetWidth)) * zoom;
  const maxY = Math.max(...elementos.map(
    (el) => el.offsetTop + el.offsetHeight)) * zoom;
  envoltura.scrollLeft = maxX - minX <= envoltura.clientWidth
    ? (minX + maxX) / 2 - envoltura.clientWidth / 2
    : Math.max(0, minX - 24);
  envoltura.scrollTop = maxY - minY <= envoltura.clientHeight
    ? (minY + maxY) / 2 - envoltura.clientHeight / 2
    : Math.max(0, minY - 24);
  anunciar("Vista centrada en tus nodos.");
}
$("boton-volver-centro").addEventListener("click", volverAlCentro);
$("lienzo-envoltura").addEventListener("pointerdown", (evento) => {
  if (evento.button !== 0 || evento.pointerType === "touch") return;
  const destino = evento.target;
  const envoltura = $("lienzo-envoltura");
  const enVacio = destino === envoltura || destino === $("lienzo") ||
    destino === $("svg-conexiones") ||
    (destino.closest && destino.closest("#lienzo-vacio"));
  if (!enVacio) return;
  /* La barra de desplazamiento sigue siendo suya. */
  if (destino === envoltura &&
      (evento.offsetX > envoltura.clientWidth ||
       evento.offsetY > envoltura.clientHeight)) return;
  const inicioX = evento.clientX, inicioY = evento.clientY;
  const inicioScrollX = envoltura.scrollLeft;
  const inicioScrollY = envoltura.scrollTop;
  let movido = false;
  /* Ctrl+clic izquierdo arrastrado en el vacío:
     marco de selección múltiple típico, sin mover la vista. Sin
     Ctrl, el pan de siempre, intacto. En Mac vale también Cmd. */
  const conMarco = evento.ctrlKey || evento.metaKey;
  const lienzo = $("lienzo");
  const puntoLienzo = (e) => {
    const rect = lienzo.getBoundingClientRect();
    const escalaX = rect.width / (lienzo.offsetWidth || rect.width || 1);
    const escalaY = rect.height / (lienzo.offsetHeight || rect.height || 1);
    return { x: (e.clientX - rect.left) / (escalaX || 1),
      y: (e.clientY - rect.top) / (escalaY || 1) };
  };
  const origenMarco = conMarco ? puntoLienzo(evento) : null;
  const seleccionPrevia = [...estado.nodosSeleccionados];
  let marco = null;
  let ultimoMarco = null;
  const pintarMarco = (e) => {
    ultimoMarco = puntoLienzo(e);
    const x = Math.min(origenMarco.x, ultimoMarco.x);
    const y = Math.min(origenMarco.y, ultimoMarco.y);
    const ancho = Math.abs(ultimoMarco.x - origenMarco.x);
    const alto = Math.abs(ultimoMarco.y - origenMarco.y);
    if (!marco) {
      marco = document.createElement("div");
      marco.className = "marco-seleccion";
      marco.setAttribute("aria-hidden", "true");
      lienzo.appendChild(marco);
      lienzo.classList.add("seleccionando-marco");
      envoltura.classList.add("seleccionando-marco");
    }
    marco.style.left = x + "px"; marco.style.top = y + "px";
    marco.style.width = ancho + "px"; marco.style.height = alto + "px";
    /* Dentro del marco = se cruza con la tarjeta pintada; se suma a
       lo ya seleccionado, como en el explorador de archivos. */
    const dentro = [...lienzo.querySelectorAll(".nodo")].filter((el) => {
      const nx = el.offsetLeft, ny = el.offsetTop;
      return nx < x + ancho && nx + el.offsetWidth > x &&
        ny < y + alto && ny + el.offsetHeight > y;
    }).map((el) => el.dataset.nodo);
    fijarSeleccionNodos([...seleccionPrevia, ...dentro]);
  };
  const mover = (e) => {
    const dx = e.clientX - inicioX, dy = e.clientY - inicioY;
    if (!movido && Math.hypot(dx, dy) < 4) return;
    movido = true;
    if (conMarco) { pintarMarco(e); return; }
    envoltura.classList.add("arrastrando-vista");
    envoltura.scrollLeft = inicioScrollX - dx;
    envoltura.scrollTop = inicioScrollY - dy;
  };
  const soltar = (e) => {
    document.removeEventListener("pointermove", mover);
    document.removeEventListener("pointerup", soltar);
    document.removeEventListener("pointercancel", soltar);
    envoltura.classList.remove("arrastrando-vista");
    if (marco) {
      marco.remove();
      lienzo.classList.remove("seleccionando-marco");
      envoltura.classList.remove("seleccionando-marco");
    }
    if (movido) suprimirClicLienzo = true;
    if (conMarco && movido) {
      const total = estado.nodosSeleccionados.length;
      anunciar(total
        ? textoCuentasSeleccion(
            cuentasSeleccion(nodosSeleccionadosValidos()), total)
        : "El marco no ha cogido ningún nodo. Sin selección.");
    } else if (conMarco && !movido && e && e.type === "pointerup") {
      /* Ctrl+clic en el vacío sin arrastrar: no deselecciona. */
      suprimirClicLienzo = true;
    }
  };
  document.addEventListener("pointermove", mover);
  document.addEventListener("pointerup", soltar);
  document.addEventListener("pointercancel", soltar);
});

function prepararNodo(elemento, nodo) {
  elemento.addEventListener("dblclick", (evento) => {
    evento.preventDefault();
    if (evento.target.closest("button")) return;
    if (nodo.tipo === "fuente") abrirPanel(nodo, "amplio", elemento, true);
    else if (nodo.tipo === "repetir" && !estado.cajaAbierta) abrirCaja(nodo);
    else abrirEditor(nodo);
  });
  const botonTres = elemento.querySelector("[data-tres-puntos]");
  if (botonTres) botonTres.addEventListener("click", (evento) => {
    evento.stopPropagation();
    const rect = botonTres.getBoundingClientRect();
    abrirMenuContextual(nodo, rect.left, rect.bottom, true, botonTres);
  });
  const botonAbrir = elemento.querySelector("[data-abrir-caja]");
  if (botonAbrir) botonAbrir.addEventListener("click", (evento) => {
    evento.stopPropagation(); abrirCaja(nodo);
  });
  const botonRecoger = elemento.querySelector("[data-recoger-caja]");
  if (botonRecoger) botonRecoger.addEventListener("click", async (evento) => {
    evento.stopPropagation();
    nodo.parametros = nodo.parametros || {};
    nodo.parametros.recogida = !nodo.parametros.recogida;
    pintarLienzo();
    await guardarFlujo(nodo.parametros.recogida
      ? "Caja recogida." : "Caja desplegada.");
    const otra = document.querySelector(
      '[data-nodo="' + CSS.escape(String(nodo.id)) + '"]');
    if (otra) otra.focus();
  });
  const botonConfigurar = elemento.querySelector("[data-configurar-caja]");
  if (botonConfigurar) botonConfigurar.addEventListener("click", (evento) => {
    evento.stopPropagation(); abrirEditor(nodo);
  });
  elemento.addEventListener("keydown", async (evento) => {
    if (evento.target !== elemento) return; /* botones internos: lo suyo */
    const flechas = { ArrowLeft: [-1, 0], ArrowRight: [1, 0],
      ArrowUp: [0, -1], ArrowDown: [0, 1] };
    if ((evento.ctrlKey || evento.metaKey) &&
        (evento.key === " " || evento.key === "Enter")) {
      /* Equivalente de teclado del marco/Ctrl+clic. */
      evento.preventDefault();
      alternarSeleccionNodo(nodo);
    } else if (evento.key === "Enter" || evento.key === " ") {
      evento.preventDefault();
      if (estado.conexionTeclado && estado.conexionTeclado.id !== nodo.id) {
        const origen = estado.conexionTeclado;
        estado.conexionTeclado = null;
        const rect = elemento.getBoundingClientRect();
        mostrarSelectorSalida(origen, nodo, rect.left, rect.bottom, true);
      } else abrirPanel(nodo, "vistazo", elemento, true);
    } else if (flechas[evento.key]) {
      evento.preventDefault();
      const paso = evento.shiftKey ? 50 : 10;
      const dxTeclado = flechas[evento.key][0] * paso;
      const dyTeclado = flechas[evento.key][1] * paso;
      nodo.x = Math.min(2600 - 240, Math.max(0, nodo.x + dxTeclado));
      nodo.y = Math.min(1800 - 190, Math.max(0, nodo.y + dyTeclado));
      if (nodo.tipo === "repetir")
        hijosDe(nodo).forEach((hijo) => { hijo.x += dxTeclado; hijo.y += dyTeclado; });
      elemento.scrollIntoView({ block: "nearest", inline: "nearest" });
      elemento.style.left = (Number(nodo.x) || 0) + "px";
      elemento.style.top = (Number(nodo.y) || 0) + "px";
      pintarConexiones();
      anunciar("Paso «" + nodo.nombre + "» movido.");
      clearTimeout(elemento._guardarTeclado);
      elemento._guardarTeclado = setTimeout(
        () => guardarFlujo("", true, null, true), 400);
    } else if ((evento.key === "Delete" || evento.key === "Backspace") &&
        estado.nodosSeleccionados.length >= 2 &&
        estado.nodosSeleccionados.includes(nodo.id)) {
      evento.preventDefault();
      await eliminarSeleccionados();
    } else if ((evento.key === "Delete" || evento.key === "Backspace") &&
        nodo.tipo !== "fuente") {
      evento.preventDefault();
      if (await confirmarCapa({ titulo: nodo.tipo === "repetir"
          ? "¿Eliminar la caja «" + nodo.nombre + "»?"
          : "¿Eliminar el paso «" + nodo.nombre + "»?",
          texto: nodo.tipo === "repetir"
            ? "Se elimina con sus " + hijosDe(nodo).length +
              " pasos de dentro. Puedes deshacerlo con Ctrl+Z."
            : "Sus conexiones también se quitan. Puedes " +
              "deshacerlo con Ctrl+Z.",
          aceptar: "Eliminar", peligro: true })) {
        await quitarNodo(nodo);
        const siguiente = document.querySelector(".nodo");
        if (siguiente) siguiente.focus();
      }
    } else if (evento.key === "ContextMenu" ||
        (evento.shiftKey && evento.key === "F10")) {
      evento.preventDefault();
      const rect = elemento.getBoundingClientRect();
      abrirMenuContextual(nodo, rect.left + 20, rect.top + 20, true);
    }
  });
  elemento.addEventListener("contextmenu", (evento) => {
    if (evento.shiftKey && evento.target.closest(".flecha")) return;
    evento.preventDefault();
    abrirMenuContextual(nodo, evento.clientX, evento.clientY);
  });
  const enviar = elemento.querySelector("[data-enviar]");
  if (enviar) enviar.addEventListener("click", (evento) => {
    evento.stopPropagation();
    estado.salidaElegida = nodo.id;
    mostrarEtapa("salida");
  });
  const flecha = elemento.querySelector(".flecha");
  flecha.addEventListener("pointerdown", (evento) => empezarConexion(evento, nodo));
  flecha.addEventListener("click", (evento) => {
    evento.stopPropagation();
    if (evento.detail === 0) { /* Enter o Espacio sobre la flecha */
      estado.conexionTeclado = nodo;
      mensaje("mensaje-lienzo", "Conectando desde «" + nodo.nombre +
        "»: pulsa Tab hasta el nodo destino y Enter para elegir la salida. " +
        "Escape cancela.", "aviso-msg");
      anunciar("Conectando desde " + nodo.nombre +
        ". Tab hasta el nodo destino y Enter.");
      const destino = document.querySelector(
        '.nodo:not([data-nodo="' + nodo.id + '"])');
      if (destino) destino.focus();
    }
  });

  elemento.addEventListener("pointerdown", (evento) => {
    if (evento.button !== 0 || evento.target.closest(".flecha") ||
      evento.target.closest("[data-enviar]") ||
      evento.target.closest("[data-tres-puntos]") ||
      evento.target.closest(".boton-caja")) return;
    const inicioX = evento.clientX, inicioY = evento.clientY;
    const envoltura = $("lienzo-envoltura");
    const scrollInicioX = envoltura.scrollLeft;
    const scrollInicioY = envoltura.scrollTop;
    /* Primer clic solo selecciona: se marca al
       pulsar para ver el anillo ya si se arrastra, y al soltar sin
       arrastrar se anuncia sin abrir nada. Ctrl+clic alterna en la
       selección múltiple. Con varios seleccionados, arrastrar uno
       mueve todos; un clic sin arrastrar deja solo ese. */
    const conCtrl = evento.ctrlKey || evento.metaKey;
    const yaSeleccionado = estado.nodosSeleccionados.includes(nodo.id);
    const enSeleccionMultiple = yaSeleccionado &&
      estado.nodosSeleccionados.length > 1;
    if (!conCtrl && !yaSeleccionado) fijarSeleccionNodos([nodo.id]);
    const baseArrastre = enSeleccionMultiple && !conCtrl
      ? nodosSeleccionadosValidos() : [nodo];
    const idsArrastre = new Set(baseArrastre.map((n) => n.id));
    const conjuntoArrastre = [...baseArrastre];
    for (const base of baseArrastre)
      for (const hijo of hijosDe(base))
        if (!idsArrastre.has(hijo.id)) {
          idsArrastre.add(hijo.id);
          conjuntoArrastre.push(hijo);
        }
    const origenes = conjuntoArrastre.map((n) => ({
      nodo: n, x: Number(n.x) || 0, y: Number(n.y) || 0,
      elemento: document.querySelector(
        '[data-nodo="' + CSS.escape(String(n.id)) + '"]'),
    }));
    const minOrigenX = Math.min(...origenes.map((o) => o.x));
    const minOrigenY = Math.min(...origenes.map((o) => o.y));
    let movido = false;
    let ultimo = { clientX: inicioX, clientY: inicioY };
    const aplicar = () => {
      /* Lo desplazado por el auto-pan suma al arrastre: el nodo se
         queda bajo el puntero aunque la vista se mueva sola. */
      const zoom = estado.lienzoZoom || 1;
      const dxBruto = (ultimo.clientX - inicioX +
        (envoltura.scrollLeft - scrollInicioX)) / zoom;
      const dyBruto = (ultimo.clientY - inicioY +
        (envoltura.scrollTop - scrollInicioY)) / zoom;
      if (!movido && Math.hypot(dxBruto, dyBruto) < 4) return;
      movido = true;
      const dx = Math.max(dxBruto, -minOrigenX);
      const dy = Math.max(dyBruto, -minOrigenY);
      for (const origen of origenes) {
        origen.nodo.x = origen.x + dx;
        origen.nodo.y = origen.y + dy;
        if (origen.elemento) {
          origen.elemento.style.left = origen.nodo.x + "px";
          origen.elemento.style.top = origen.nodo.y + "px";
        }
      }
      pintarConexiones();
    };
    const autoPan = crearAutoPan((punto) => { ultimo = punto; aplicar(); });
    const mover = (e) => {
      ultimo = { clientX: e.clientX, clientY: e.clientY };
      aplicar();
      if (movido) autoPan.actualizar(e.clientX, e.clientY);
    };
    const soltar = async (e) => {
      autoPan.parar();
      document.removeEventListener("pointermove", mover);
      document.removeEventListener("pointerup", soltar);
      document.removeEventListener("pointercancel", soltar);
      /* Arrastrar mueve y guarda, nunca abre. */
      if (movido) { await guardarFlujo("", true, null, true); return; }
      if (!e || e.type === "pointercancel") return;
      if (conCtrl) { alternarSeleccionNodo(nodo); return; }
      if (!yaSeleccionado) {
        seguirPanelSeleccionado(nodo, elemento);
        anunciar("«" + nombreNodoVisible(nodo) + "» seleccionado. " +
          (nodo.tipo === "accion"
            ? "Pulsa otra vez para editarlo."
            : "Pulsa otra vez para ver sus datos."));
        return;
      }
      if (enSeleccionMultiple) {
        fijarSeleccionNodos([nodo.id],
          "«" + nombreNodoVisible(nodo) + "» seleccionado. " +
          (nodo.tipo === "accion"
            ? "Pulsa otra vez para editarlo."
            : "Pulsa otra vez para ver sus datos."));
        seguirPanelSeleccionado(nodo, elemento);
        return;
      }
      /* Segundo clic de un doble clic: manda el dblclick de siempre
         (fuente en grande, caja abierta, paso en edición). */
      if (e.detail >= 2) return;
      abrirNodoSeleccionado(nodo, elemento);
    };
    document.addEventListener("pointermove", mover);
    document.addEventListener("pointerup", soltar);
    document.addEventListener("pointercancel", soltar);
  });
}

/* Destino del arrastre de conexion por geometria del lienzo, no
   por elementFromPoint: lo que encaja la temporal es exactamente
   lo que recibe al soltar, aunque bajo el puntero haya un asa, la
   zona de clic de una linea, un control flotante u otro nodo
   encima. El margen lateral de 24 es el objetivo del asa de
   entrada/salida; si varios nodos contienen el punto (caja y paso
   de dentro), manda el mas pequeno. */
function nodoEnPuntoConexion(candidatos, punto) {
  const dentro = candidatos.filter(({ rect }) => rect &&
    punto.x >= rect.x - 24 && punto.x <= rect.x + rect.ancho + 24 &&
    punto.y >= rect.y && punto.y <= rect.y + rect.alto);
  dentro.sort((a, b) =>
    (a.rect.ancho * a.rect.alto) - (b.rect.ancho * b.rect.alto));
  return dentro.length ? dentro[0].nodo : null;
}
function destinoConexion(clientX, clientY) {
  const lienzo = $("lienzo");
  const rect = lienzo.getBoundingClientRect();
  const escalaX = rect.width / (lienzo.offsetWidth || rect.width || 1);
  const escalaY = rect.height / (lienzo.offsetHeight || rect.height || 1);
  const punto = {
    x: (clientX - rect.left) / (escalaX || 1),
    y: (clientY - rect.top) / (escalaY || 1),
  };
  const candidatos = [...lienzo.querySelectorAll(".nodo")]
    .map((el) => nodoDe(el.dataset.nodo)).filter(Boolean)
    .map((nodo) => ({ nodo, rect: rectanguloNodo(nodo) }));
  return nodoEnPuntoConexion(candidatos, punto);
}

/* Conexión arrastrando la flecha del asa del borde: soltar sobre
   un nodo valido crea la conexion; soltar fuera avisa en llano y
   no conecta nada. La pregunta correcta/incorrecta solo sale si
   el nodo tiene las dos salidas; Mayus sigue siendo la directa. */
function empezarConexion(evento, origen) {
  evento.preventDefault();
  evento.stopPropagation();
  const directa = evento.shiftKey
    ? (evento.button === 2 ? "error" : "correcta") : null;
  const lienzo = $("lienzo");
  const svg = $("svg-conexiones");
  const temporal = document.createElementNS("http://www.w3.org/2000/svg", "path");
  temporal.setAttribute("class", "linea-temporal");
  const puntaTemporal = document.createElementNS(
    "http://www.w3.org/2000/svg", "polygon");
  puntaTemporal.setAttribute("class", "punta-temporal");
  svg.appendChild(temporal);
  svg.appendChild(puntaTemporal);
  const inicioConexion = { clientX: evento.clientX, clientY: evento.clientY };
  const mover = (e) => {
    /* Coordenadas del lienzo en cada movimiento: así el desplazamiento
       (scroll/pan), el zoom del navegador y el tamaño móvil no
       descolocan ni el origen ni la punta. */
    const rect = lienzo.getBoundingClientRect();
    const escalaX = rect.width / (lienzo.offsetWidth || rect.width || 1);
    const escalaY = rect.height / (lienzo.offsetHeight || rect.height || 1);
    const punto = {
      x: (e.clientX - rect.left) / (escalaX || 1),
      y: (e.clientY - rect.top) / (escalaY || 1),
    };
    const rectOrigen = rectanguloNodo(origen);
    if (!rectOrigen) return;
    const destino = destinoConexion(e.clientX, e.clientY);
    let geometria;
    if (destino && destino.id !== origen.id && rectanguloNodo(destino)) {
      /* Sobre una tarjeta, la punta ya encaja en el centro del lado
         que recibirá la conexión, igual que al soltar. */
      geometria = geometriaConexion(rectOrigen, rectanguloNodo(destino));
    } else {
      const lados = ladosConexion(rectOrigen,
        { x: punto.x, y: punto.y, ancho: 0, alto: 0 });
      const desde = centroLado(rectOrigen, lados.origen);
      const ladoDestino = LADO_OPUESTO[lados.origen];
      const trazo = trazoConexion(desde, lados.origen, punto, ladoDestino);
      geometria = { d: trazo.d, punta: puntosPunta(punto, desde) };
    }
    temporal.setAttribute("d", geometria.d);
    puntaTemporal.setAttribute("points", geometria.punta);
  };
  /* Al borde, la vista se desplaza sola y la punta se recalcula con
     el rectángulo ya movido, igual que al arrastrar un nodo. */
  const autoPan = crearAutoPan((punto) => mover(punto));
  const moverConAutoPan = (e) => {
    mover(e);
    if (Math.hypot(e.clientX - inicioConexion.clientX,
        e.clientY - inicioConexion.clientY) >= 4)
      autoPan.actualizar(e.clientX, e.clientY);
  };
  mover(evento);
  const soltar = (e) => {
    autoPan.parar();
    document.removeEventListener("pointermove", moverConAutoPan);
    document.removeEventListener("pointerup", soltar);
    document.removeEventListener("pointercancel", cancelar);
    temporal.remove();
    puntaTemporal.remove();
    if (Math.hypot(e.clientX - inicioConexion.clientX,
        e.clientY - inicioConexion.clientY) < 4) {
      mensaje("mensaje-lienzo", "Arrastra el asa hasta otro nodo y " +
        "suelta sobre él para conectar, o pulsa Enter en el asa y " +
        "elige el destino con Tab.", "aviso-msg");
      return;
    }
    const destino = destinoConexion(e.clientX, e.clientY);
    if (!destino) {
      mensaje("mensaje-lienzo", "No se ha conectado nada: has " +
        "soltado fuera de un nodo. Arrastra el asa hasta otro nodo " +
        "y suelta sobre él.", "aviso-msg");
      anunciar("No se ha conectado nada: soltaste fuera de un nodo.");
      return;
    }
    if (destino.id === origen.id) {
      mensaje("mensaje-lienzo", "Un paso no se puede conectar consigo mismo.", "fallo");
      return;
    }
    if (directa) conectar(origen, destino, directa);
    else mostrarSelectorSalida(origen, destino, e.clientX, e.clientY, false);
  };
  const cancelar = () => {
    autoPan.parar();
    document.removeEventListener("pointermove", moverConAutoPan);
    document.removeEventListener("pointerup", soltar);
    document.removeEventListener("pointercancel", cancelar);
    temporal.remove();
    puntaTemporal.remove();
  };
  document.addEventListener("pointermove", moverConAutoPan);
  document.addEventListener("pointerup", soltar);
  document.addEventListener("pointercancel", cancelar);
}
/* Nodos de Trabajo con dos salidas: las filas que pasan y las que
   el paso aparta a propósito o por no cumplir. Solo esos preguntan
   correcta o incorrecta al conectar; la fuente, la caja y el resto
   de pasos tienen una sola salida posible y conectan directos a la
   correcta, sin pregunta. Sus apartadas por tipo siguen en el panel
   y en el menú «Dirigir los errores…», y un cable de error ya
   guardado desde ellos se sigue ejecutando tal cual. Las piezas del
   banco R no son nodos de Trabajo y su pregunta queda como estaba. */
const ACCIONES_DOS_SALIDAS = ["filtrar", "quitar_duplicados",
  "comprobar_datos", "comprobar_calidad"];
function tieneDosSalidas(origen) {
  return Boolean(origen) && origen.tipo === "accion" &&
    ACCIONES_DOS_SALIDAS.includes(origen.accion);
}
function esNodoTrabajo(origen) {
  return Boolean(origen) &&
    ["fuente", "accion", "salida", "repetir"].includes(origen.tipo);
}
function mostrarSelectorSalida(origen, destino, x, y, conTeclado, alElegir, textoError) {
  cerrarSelectorSalida();
  if (esNodoTrabajo(origen) && !tieneDosSalidas(origen)) {
    /* Sin elección que hacer no se pregunta: salida correcta. */
    if (alElegir) alElegir("correcta");
    else conectar(origen, destino, "correcta");
    return;
  }
  const selector = document.createElement("div");
  selector.className = "selector-salida";
  selector.id = "selector-salida";
  selector.style.left = Math.max(8, Math.min(x, window.innerWidth - 320)) + "px";
  selector.style.top = Math.max(8, Math.min(y, window.innerHeight - 280)) + "px";
  selector.setAttribute("role", "dialog");
  selector.setAttribute("aria-label",
    "¿Qué salida conectas desde " + origen.nombre + " hasta " + destino.nombre + "?");
  selector._origen = origen;
  selector.innerHTML = "<strong>¿Qué salida conectas?</strong>" +
    '<button type="button" data-salida="correcta"><strong>Salida correcta</strong><br>' +
    '<span class="suave">las filas que pasan</span></button>' +
    '<button type="button" class="error-op" data-salida="error"><strong>Salida incorrecta (errores)</strong><br>' +
    '<span class="suave">' + (textoError ||
      (destino.accion === "ver_filas_con_errores"
        ? "errores y lo que no pasa filtros o validaciones, con su motivo"
        : "errores y lo que no pasa filtros o validaciones")) +
    "</span></button>" +
    '<button type="button" data-salida="">Cancelar</button>';
  document.body.appendChild(selector);
  // Encajar con el tamaño real: en ventana pequeña no debe salirse.
  const rectSelector = selector.getBoundingClientRect();
  selector.style.left = Math.max(8,
    Math.min(x, window.innerWidth - rectSelector.width - 8)) + "px";
  selector.style.top = Math.max(8,
    Math.min(y, window.innerHeight - rectSelector.height - 8)) + "px";
  /* Resolver una sola vez: elegir, Cancelar, Escape y clic
     fuera pasan por el mismo sitio. Cancelar avisa a quien
     abrio (la lista repinta y devuelve el foco a un control
     vivo); sin aviso, Escape dejaba el foco en BODY. */
  let resuelto = false;
  const resolver = (salida) => {
    if (resuelto) return;
    resuelto = true;
    cerrarSelectorSalida();
    /* La lista valida y sustituye solo tras elegir salida;
       cancelar no quita la conexion vieja. */
    if (alElegir) alElegir(salida || null);
    else if (salida) conectar(origen, destino, salida);
  };
  selector._cancelar = () => resolver(null);
  selector.querySelectorAll("[data-salida]").forEach((boton) =>
    boton.addEventListener("click", () => resolver(boton.dataset.salida)));
  /* El clic que el navegador dispara tras soltar el arrastre no debe cerrar
     el selector: se ignora el primer clic fuera y se escucha desde el siguiente. */
  let primerClic = true;
  const alPulsarFuera = (evento) => {
    if (primerClic) { primerClic = false; return; }
    if (!selector.contains(evento.target)) {
      document.removeEventListener("click", alPulsarFuera, true);
      resolver(null);
    }
  };
  document.addEventListener("click", alPulsarFuera, true);
  selector._limpiar = () => document.removeEventListener("click", alPulsarFuera, true);
  selector.querySelector('[data-salida=""]').focus();
}
function preguntarDuplicarRepartir(origen, destino) {
  /* Un mismo nodo a dos destinos duplica (copiar,
     por defecto) o reparte por turnos. */
  return new Promise((resolver) => {
    cerrarSelectorSalida();
    const selector = document.createElement("div");
    selector.className = "selector-salida";
    selector.id = "selector-salida";
    selector.setAttribute("role", "dialog");
    selector.setAttribute("aria-label",
      "«" + origen.nombre + "» ya sale a otro destino: ¿duplicar o repartir?");
    selector.innerHTML =
      "<strong>«" + escapar(origen.nombre) +
      "» ya sale a otro destino. ¿Duplicar o repartir?</strong>" +
      '<button type="button" data-modo="copiar"><strong>Duplicar (copiar)</strong><br>' +
      '<span class="suave">todas las filas a cada destino</span></button>' +
      '<button type="button" data-modo="repartir"><strong>Repartir</strong><br>' +
      '<span class="suave">cada fila a un solo destino, por turnos: ' +
      "fila 1 a uno, fila 2 al otro, fila 3 al primero…</span></button>" +
      '<button type="button" data-modo="">Cancelar</button>';
    document.body.appendChild(selector);
    const rect = selector.getBoundingClientRect();
    selector.style.left = Math.max(8,
      (window.innerWidth - rect.width) / 2) + "px";
    selector.style.top = Math.max(8,
      (window.innerHeight - rect.height) / 2) + "px";
    selector.querySelectorAll("[data-modo]").forEach((boton) =>
      boton.addEventListener("click", () => {
        selector.remove();
        resolver(boton.dataset.modo || null);
      }));
    selector.querySelector('[data-modo=""]').focus();
  });
}
function cancelarConexionTeclado() {
  const origen = estado.conexionTeclado;
  estado.conexionTeclado = null;
  mensaje("mensaje-lienzo", "Conexión cancelada.", "aviso-msg");
  anunciar("Conexión cancelada.");
  if (listaPasosVisible) {
    pintarListaPasos();
    const boton = origen && document.querySelector(
      '[data-lista-accion="seleccionar"][data-lista-id="' +
      CSS.escape(String(origen.id)) + '"]');
    if (boton) { boton.focus(); return; }
  }
  if (origen) {
    const elemento = document.querySelector('[data-nodo=\"' + CSS.escape(String(origen.id)) + '\"]');
    if (elemento) elemento.focus();
  }
}
function cerrarSelectorSalida(devolverFoco) {
  const selector = $("selector-salida");
  if (selector) {
    /* Escape: cancelar de verdad, avisando a quien abrio el
       selector para que devuelva el foco a un control vivo
       (en la lista, la opcion que lo abrio; el nodo del lienzo
       esta oculto y enfocarlo dejaba el foco en BODY). */
    if (devolverFoco && selector._cancelar &&
        typeof listaPasosVisible !== "undefined" && listaPasosVisible) {
      selector._cancelar();
      return;
    }
    if (selector._limpiar) selector._limpiar();
    const origen = selector._origen;
    selector.remove();
    if (devolverFoco && origen) {
      const elemento = document.querySelector('[data-nodo=\"' + CSS.escape(String(origen.id)) + '\"]');
      if (elemento) elemento.focus();
    }
  }
}
/* Tras cambiar conexiones, el panel no enseña datos viejos.
   antes de recargar, la seleccion se sanea
   contra el flujo nuevo; nunca se piden datos de un paso que ya
   no esta ni se repinta su barra fantasma. */
function invalidarPanelTrasFlujo() {
  if (!estado.panelCache) return;
  sanearSeleccionPanelTrasFlujo();
  for (const clave of Object.keys(estado.panelCache))
    if (clave.startsWith("nodo:") || clave.startsWith("salida:"))
      delete estado.panelCache[clave];
  const seleccion = estado.panelSeleccion;
  if (seleccion && (seleccion.tipo === "nodo" || seleccion.tipo === "salida") &&
      typeof cargarDatosPanel === "function")
    cargarDatosPanel({ conservarConsulta: true }).catch(() => {});
}

/* ---------- Filas que no han pasado a una salida ----------
   mi decisión: rechazo sí o sí de las filas con valores que no
   encajan en el tipo de su columna; no hay opción de incluirlas tal
   cual ni diálogo que bloquee. Al conectar a Salida y al terminar de
   ejecutar se enseña un aviso flotante pequeño, no modal, de 10 s:
   atrapa a quien se salta eliminar los registros inválidos llevándolos
   directo a Salida, sin frenar a quien ya sabe lo que hace. «Omitir»
   confirma y cierra ya; «Deshacer» quita la conexión correcta hacia
   esa salida sin cambiar de pestaña; si expira, se cierra solo y el
   sin dejar rastro: tras el aviso no se mencionan más. */
const AVISO_NO_ENCAJAN_MS = 10000;
let avisoNoEncajan = null; /* {salida, informe, conexionId, origenId,
  proyectoId, clave, temporizador, limite, focoPrevio} */
const avisosNoEncajanVistos = new Set();
function claveInformeNoEncajan(salida, informe) {
  return [estado.proyectoId, salida.id, informe.origen, informe.filas,
    (informe.columnas || []).map((c) =>
      [c.columna, c.tipo, c.clase || "", c.filas, (c.ejemplos || []).join(",")].join(":")
    ).join("|")].join("·");
}
function filasBuenasSalida(salida) {
  return salida.filas_buenas !== undefined && salida.filas_buenas !== null
    ? salida.filas_buenas : (salida.num_filas || 0);
}
function textoColumnasNoEncajan(informe, maximo) {
  const columnas = informe.columnas || [];
  let html = "<ul>";
  for (const columna of columnas.slice(0, maximo)) {
    html += columna.clase === "calidad"
      ? "<li>En «" + escapar(columna.columna) +
        "» hay valores que no cumplen la regla de calidad" +
        (columna.motivo ? " (" + escapar(recortar(columna.motivo, 90)) + ")" : "")
      : columna.clase === "motivo"
        ? "<li>En «" + escapar(columna.columna) + "» no ha pasado: " +
          escapar(recortar(columna.motivo || "motivo del paso", 120))
        : "<li>En «" + escapar(columna.columna) +
          "» hay valores que no son «" + escapar(nombreTipo(columna.tipo)) + "»";
    html += "" +
      ((columna.ejemplos || []).length
        ? ": " + columna.ejemplos.slice(0, 3).map((ejemplo) =>
            "«" + escapar(recortar(ejemplo, 40)) + "»").join(", ")
        : "") +
      " (" + numeroAgrupado(columna.filas) +
      (columna.filas === 1 ? " fila" : " filas") +
      (columna.solapadas
        ? "; " + numeroAgrupado(columna.solapadas) + " de " +
          (columna.filas === 1 ? "ella" : "ellas") +
          " también trae otro valor que no encaja"
        : "") +
      ").</li>";
  }
  html += "</ul>";
  if (columnas.length > maximo) {
    html += "<p>Y " + numeroAgrupado(columnas.length - maximo) +
      (columnas.length - maximo === 1
        ? " columna más con valores que no encajan."
        : " columnas más con valores que no encajan.") + "</p>";
  }
  return html;
}
function tituloAvisoNoEncajan(informe) {
  const filas = informe.filas || 0;
  return numeroAgrupado(filas) + (filas === 1
    ? " fila no ha pasado a la salida"
    : " filas no han pasado a la salida");
}
function textoAvisoNoEncajan(salida, informe, hayMasSalidas) {
  const filas = informe.filas || 0;
  const muestra = informe.origen === "muestra";
  const buenas = filasBuenasSalida(salida);
  let html = "";
  if (!muestra && buenas === 0) {
    html += "<p><strong>No ha pasado ninguna fila a «" +
      escapar(salida.nombre) + "»: la salida queda vacía.</strong></p>";
  } else if (!muestra) {
    html += "<p>La salida «" + escapar(salida.nombre) + "» lleva las " +
      numeroAgrupado(buenas) +
      (buenas === 1 ? " fila buena" : " filas buenas") + ".</p>";
  }
  html += textoColumnasNoEncajan(informe, 2);
  if (muestra) {
    html += "<p>En la muestra de preparación; al ejecutar se confirman " +
      "los números.</p>";
  }
  html += "<p>Si no quieres esta salida así, quita su conexión " +
      "y corrige los datos antes.</p>";
  if (hayMasSalidas) {
    html += "<p>Hay más salidas en la misma situación.</p>";
  }
  return html;
}
function pintarCuentaAtrasNoEncajan() {
  if (!avisoNoEncajan) return;
  const restante = Math.max(0, avisoNoEncajan.limite - Date.now());
  const segundos = Math.ceil(restante / 1000);
  $("aviso-no-encajan-cuenta-texto").textContent =
    "Este aviso se cierra en " + segundos + " s.";
  $("aviso-no-encajan-barra").style.width =
    (restante / AVISO_NO_ENCAJAN_MS * 100) + "%";
}
function cerrarAvisoNoEncajan(devolverFoco) {
  if (avisoNoEncajan && avisoNoEncajan.temporizador)
    clearInterval(avisoNoEncajan.temporizador);
  const aviso = avisoNoEncajan;
  avisoNoEncajan = null;
  const caja = $("aviso-no-encajan");
  if (!caja) return;
  const focoDentro = caja.contains(document.activeElement);
  caja.hidden = true;
  /* Si el foco estaba en Deshacer/Omitir y el aviso se cierra (Omitir o
     expiración), vuelve a donde estaba antes de enseñarlo si sigue
     visible; si no, al contenido principal. Nunca queda en el vacío. */
  if (devolverFoco !== false && focoDentro && aviso) {
    const previo = aviso.focoPrevio;
    if (previo && previo.isConnected && previo.offsetParent !== null &&
        previo !== document.body) previo.focus();
    else $("contenido").focus();
  }
}
function mostrarAvisoNoEncajan(salida, informe, opciones) {
  if (!salida || !informe || !(informe.filas > 0)) return;
  const clave = claveInformeNoEncajan(salida, informe);
  /* No repetir el mismo informe en bucle: tras Omitir o expirar no se
     reenseña hasta una nueva conexión o ejecución, que es quien limpia
     la marca en revisarNoEncajanAlConectar/TrasEjecutar. */
  if (avisosNoEncajanVistos.has(clave)) return;
  avisosNoEncajanVistos.add(clave);
  const focoPrevio = avisoNoEncajan
    ? avisoNoEncajan.focoPrevio : document.activeElement;
  const cajaPrevia = $("aviso-no-encajan");
  const focoEnAviso = cajaPrevia && cajaPrevia.contains(document.activeElement)
    ? document.activeElement : null;
  /* Si llega otro aviso, sustituye al anterior y reinicia el temporizador. */
  cerrarAvisoNoEncajan(false);
  const caja = $("aviso-no-encajan");
  $("aviso-no-encajan-titulo").textContent = tituloAvisoNoEncajan(informe);
  $("aviso-no-encajan-texto").innerHTML =
    textoAvisoNoEncajan(salida, informe, Boolean(opciones && opciones.hayMasSalidas));
  $("aviso-no-encajan-deshacer").setAttribute("aria-label",
    "Deshacer: quitar la conexión a la salida «" + salida.nombre +
    "» sin cambiar de pestaña");
  $("aviso-no-encajan-omitir").setAttribute("aria-label",
    "Omitir: la salida «" + salida.nombre +
    "» lleva solo las filas buenas");
  avisoNoEncajan = {
    salida, informe, clave, proyectoId: estado.proyectoId,
    conexionId: (opciones && opciones.conexionId) || null,
    origenId: (opciones && opciones.origenId) || null,
    focoPrevio, limite: Date.now() + AVISO_NO_ENCAJAN_MS,
    temporizador: null,
  };
  pintarCuentaAtrasNoEncajan();
  /* Se rellena oculto y se enseña sin mover el foco; el anuncio inicial
     único lo hace anunciar() y el contador va aria-hidden. */
  caja.hidden = false;
  /* Ocultar para rellenar manda el foco al cuerpo si estaba en un botón
     del aviso anterior: se devuelve al mismo botón del aviso nuevo. */
  if (focoEnAviso) focoEnAviso.focus();
  anunciar(tituloAvisoNoEncajan(informe) + " «" + salida.nombre + "». " +
    (informe.origen === "muestra"
      ? "En la muestra de preparación; al ejecutar se confirman los " +
        "números. La salida llevará solo las filas que encajan."
      : "La salida lleva solo las filas buenas.") +
    " Puedes deshacer la conexión u omitir; el aviso se cierra en 10 segundos.");
  avisoNoEncajan.temporizador = setInterval(() => {
    if (!avisoNoEncajan) return;
    /* Desaparece solo, pero la cuenta se pausa mientras
       la persona lo mira o lo opera (foco o raton dentro):
       nunca expira debajo de quien esta decidiendo. */
    const cajaAviso = $("aviso-no-encajan");
    if (cajaAviso.contains(document.activeElement) ||
        cajaAviso.matches(":hover")) {
      avisoNoEncajan.limite += 250;
      $("aviso-no-encajan-cuenta-texto").textContent =
        "Este aviso se queda mientras lo miras.";
      return;
    }
    pintarCuentaAtrasNoEncajan();
    if (Date.now() >= avisoNoEncajan.limite) cerrarAvisoNoEncajan();
  }, 250);
}
