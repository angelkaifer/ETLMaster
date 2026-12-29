"use strict";
/* Orden: primero lo fundamental, saltos, atajos sin choque con el
   navegador y vuelta de datos.: mesa ->
   Ejecutar/Deshacer -> datos -> etapas -> cabecera sin la
   cinta intercalada (el resto de Trabajo va despues de la
   cabecera, dicho en Ayuda), Tab sale de la pagina en los
   dos extremos sin ciclo, y Ctrl+Alt+D ensena los datos
   aunque el panel este recogido u oculto. */
(() => {
  const ETAPAS = ["proyectos","llegada","trabajo","salida",
    "informes","programar"];
  let origenDatos = null;
  let salioDeLaPagina = false;
  document.querySelectorAll("nav.etapas button[data-etapa]")
    .forEach((b, i) => {
      b.title = "Ctrl+Alt+" + (i + 1);
      b.setAttribute("aria-keyshortcuts",
        "Control+Alt+" + (i + 1)); });
  const ejecutar = document.getElementById("boton-ejecutar");
  if (ejecutar) ejecutar.setAttribute("aria-keyshortcuts",
    "Control+Alt+E");
  function visible(el) {
    if (!el || el.disabled) return false;
    if (el.checkVisibility) return el.checkVisibility(
      {checkOpacity: true, checkVisibilityCSS: true});
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  }
  function zona(el) {
    if (el.classList.contains("saltar")) return -1;
    if (el.closest(".saltos")) return 0;
    if (el.closest(".nodo,.tarjeta-lista")) return 1;
    /* Capa abierta (menu o panel de pasos): tras la mesa,
       porque se acaba de abrir; cerrada no hay paradas. */
    if (el.closest(".menu-desplegable,.menu-contextual," +
        ".panel-pasos")) return 1.5;
    if (el.id === "boton-ejecutar") return 2;
    if (el.closest(".pastilla-ejecutar")) return 2.1;
    if (el.closest("#panel-datos")) return 3;
    if (el.closest("nav.etapas")) return 5;
    if (el.closest("header.barra")) return 6;
    /* Resto de Trabajo (cinta, vista, zoom, detalle de
       lista): despues de la cabecera, nunca entre la mesa
       y Ejecutar. En el resto de etapas el contenido es
       lo fundamental y va antes de etapas y cabecera. */
    if (el.closest("#etapa-trabajo")) return 7;
    return 4;
  }
  function paradas() {
    const sel = "a[href],button,input,select,textarea,summary," +
      "[tabindex]:not([tabindex='-1']),[contenteditable='true']";
    return [...document.querySelectorAll(sel)]
      .filter(el => visible(el) &&
        !el.closest("[inert]") &&
        !el.closest(".flecha") &&
        !el.classList.contains("tres-puntos-nodo") &&
        !el.classList.contains("tres-puntos-lista") &&
        el.getAttribute("aria-hidden") !== "true")
      .map((el, i) => [zona(el), i, el])
      .sort((a, b) => a[0] - b[0] || a[1] - b[1])
      .map(x => x[2]);
  }
  function primeraPieza() {
    return document.querySelector(
      ".nodo.seleccionado,.tarjeta-lista.seleccionada") ||
      document.querySelector(".nodo,.tarjeta-lista") ||
      document.getElementById("boton-ver-lista") ||
      document.getElementById("buscador-acciones");
  }
  document.getElementById("salto-mesa")?.addEventListener(
    "click", () => primeraPieza()?.focus());
  document.getElementById("salto-ejecutar")?.addEventListener(
    "click", () => ejecutar?.focus());
  document.addEventListener("focusin", e => {
    const pieza = e.target.closest?.(".nodo,.tarjeta-lista");
    if (pieza) origenDatos = pieza;
  });
  function volverAlOrigen() {
    const destino = (origenDatos && document.contains(origenDatos)
      && visible(origenDatos)) ? origenDatos : primeraPieza();
    destino?.focus();
  }
  /* Ctrl+Alt+D: ensenar los datos de la pieza elegida,
     tambien con el panel recogido u oculto tras Escape.
     Pieza: la enfocada, la de origen recordada, la de la
     seleccion del panel o la primera de la mesa. Fuera de
     Trabajo/Llegada/Salida lleva a Trabajo y los ensena. */
  function ensenarDatos() {
    const panel = document.getElementById("panel-datos");
    const etapa = document.body.dataset.etapa;
    const enfocada = document.activeElement?.closest?.(
      ".nodo,.tarjeta-lista");
    const pieza = enfocada ||
      (origenDatos && document.contains(origenDatos) &&
        visible(origenDatos) ? origenDatos : null) ||
      primeraPieza();
    const id = pieza?.dataset?.nodo ||
      pieza?.dataset?.listaId ||
      (typeof estado !== "undefined" &&
        estado.panelSeleccion?.id);
    const nodo = id && typeof nodoDe === "function"
      ? nodoDe(id) : null;
    if (etapa === "trabajo" && nodo &&
        typeof abrirPanel === "function") {
      if (pieza) origenDatos = pieza;
      abrirPanel(nodo, "vistazo", pieza, true);
      return;
    }
    if (panel && !panel.hidden &&
        typeof estado !== "undefined" &&
        estado.panelSeleccion &&
        typeof cambiarEstadoPanel === "function") {
      if (panel.classList.contains("recogido"))
        cambiarEstadoPanel("vistazo", {enfocar: "titulo"});
      else document.getElementById("panel-datos-titulo")
        ?.focus();
      return;
    }
    if (etapa !== "trabajo") {
      document.querySelector(
        'nav.etapas button[data-etapa="trabajo"]')?.click();
      setTimeout(ensenarDatos, 350);
      return;
    }
    primeraPieza()?.focus();
  }
  document.getElementById("panel-datos-volver")
    ?.addEventListener("click", () =>
      setTimeout(volverAlOrigen, 80));
  document.addEventListener("keydown", e => {
    const enDialogo = document.querySelector("dialog[open]");
    /* La visita guiada es un modal en un div, no un dialog:
       su Tab lo manda su propia trampa de foco. Si este
       manejador tambien moviera el foco, la visita leeria el
       foco ya cambiado y lo devolveria, clavandolo. */
    const enVisita = document.getElementById("visita-guiada");
    const t = e.target;
    const escribiendo = t && (t.tagName === "INPUT" ||
      t.tagName === "TEXTAREA" || t.tagName === "SELECT" ||
      t.isContentEditable);
    if (e.key === "Escape" && t?.closest?.("#panel-datos")) {
      setTimeout(() => {
        const panel = document.getElementById("panel-datos");
        if (!panel || panel.hidden ||
            panel.classList.contains("recogido")) volverAlOrigen();
      }, 120);
      return;
    }
    if (e.key === "Tab" && !enDialogo && !enVisita) {
      const lista = paradas();
      if (!lista.length) return;
      const activo = document.activeElement;
      const i = lista.indexOf(activo);
      /* Sin ciclo ni trampa: en el ultimo control Tab sale
         de la pagina (el foco deja los controles, como al
         pasar a la barra del navegador; el siguiente Tab
         reentra por «Saltar al contenido») y en el primero
         Mayus+Tab sale hacia atras por el orden natural,
         porque «Saltar al contenido» es el primer control
         del documento. Nunca envuelve al otro extremo. */
      if (i === lista.length - 1 && !e.shiftKey) {
        e.preventDefault();
        salioDeLaPagina = true;
        activo.blur();
        return;
      }
      if (i === 0 && e.shiftKey) return;
      if (i === -1 && salioDeLaPagina && !e.shiftKey) {
        /* Reentrar desde fuera: primer control de la
           pagina, «Saltar al contenido». */
        e.preventDefault();
        salioDeLaPagina = false;
        lista[0].focus();
        return;
      }
      if (i === -1 && e.shiftKey &&
          (!activo || activo === document.body)) return;
      if (i === -1 && !e.shiftKey &&
          (!activo || activo === document.body)) {
        e.preventDefault();
        lista[0].focus();
        return;
      }
      e.preventDefault();
      salioDeLaPagina = false;
      if (i !== -1) {
        lista[i + (e.shiftKey ? -1 : 1)].focus();
        return;
      }
      /* Foco en una parada excluida (asa, tres puntos,
         titulo): seguir desde su zona, sin saltar al
         principio ni envolver. */
      const z = activo && activo.closest ? zona(activo) : -2;
      const despues = lista.filter(el => zona(el) > z ||
        (zona(el) === z && activo.compareDocumentPosition(el) &
          Node.DOCUMENT_POSITION_FOLLOWING));
      const antes = lista.filter(el => zona(el) < z ||
        (zona(el) === z && activo.compareDocumentPosition(el) &
          Node.DOCUMENT_POSITION_PRECEDING));
      const destino = e.shiftKey
        ? antes[antes.length - 1] : despues[0];
      if (destino) destino.focus();
      else if (!e.shiftKey) {
        salioDeLaPagina = true;
        activo.blur();
      } else lista[0].focus();
      return;
    }
    if (enDialogo || escribiendo) return;
    if (e.ctrlKey && e.altKey && !e.metaKey) {
      const digito = /^Digit([1-6])$/.exec(e.code || "");
      if (digito) {
        e.preventDefault();
        document.querySelector(
          `nav.etapas button[data-etapa="${ETAPAS[+digito[1]-1]}"]`)
          ?.click();
      } else if (e.code === "KeyE") {
        e.preventDefault();
        const enTrabajo = document.body.dataset.etapa === "trabajo";
        if (!enTrabajo) {
          document.querySelector(
            'nav.etapas button[data-etapa="trabajo"]')?.click();
        } else if (ejecutar && !ejecutar.disabled &&
            visible(ejecutar)) {
          ejecutar.click();
        }
      } else if (e.code === "KeyD") {
        e.preventDefault();
        ensenarDatos();
      }
      return;
    }
    if (e.key === "?" && !e.ctrlKey && !e.altKey && !e.metaKey) {
      e.preventDefault();
      document.getElementById("boton-ayuda-cabecera")?.click();
      setTimeout(() => {
        const d = document.getElementById("atajos-teclado");
        if (d) { d.open = true;
          d.querySelector("summary")?.focus(); }
      }, 600);
      return;
    }
    if ((e.key === "c" || e.key === "C") && !e.ctrlKey &&
        !e.altKey && !e.metaKey) {
      const nodo = t?.closest?.(".nodo");
      if (nodo && t === nodo) {
        e.preventDefault();
        nodo.querySelector(".flecha")?.click();
      }
    }
  }, true);
})();
