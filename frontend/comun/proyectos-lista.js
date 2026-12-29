"use strict";
function ensenarProyectoEnLista(id) {
  /* Que la tarjeta recién creada o abierta se vea en Proyectos:
     sin filtro que la esconda y desplazada a la vista. */
  if ($("buscar-proyecto").value) {
    $("buscar-proyecto").value = "";
    pintarProyectos();
  }
  const tarjeta = document.querySelector(
    '[data-proyecto="' + CSS.escape(String(id)) + '"]');
  if (tarjeta) tarjeta.scrollIntoView({ block: "nearest" });
  return tarjeta;
}
async function cargarProyectos() {
  proyectosCache = await api("/api/proyectos");
  const selector = $("selector-proyecto");
  const elegibles = proyectosCache.filter((p) => !p.eliminado_en && !p.archivado);
  selector.innerHTML = '<option value="">Elige un proyecto…</option>' + elegibles.map((p) =>
    '<option value="' + escapar(p.id) + '">' + escapar(p.nombre) + "</option>").join("");
  if (estado.proyectoId) selector.value = estado.proyectoId;
  selector.title = selector.selectedOptions[0]
    ? selector.selectedOptions[0].textContent : "";
  pintarProyectos();
  return proyectosCache;
}
$("buscar-proyecto").addEventListener("input", pintarProyectos);
$("orden-proyectos").addEventListener("change", pintarProyectos);
/* Buscador de intención. Escribir o tocar un atajo solo
   sugiere (con el porqué de la coincidencia, del mismo buscador de
   plantillas); nada se crea solo: crear exige pulsar la sugerencia.*/
let intencionToken = 0;
let intencionTemporizador = null;
const NOMBRES_ATAJO = {
  "gen-limpiar-excel": "Limpiar un Excel",
  "gen-juntar-dos-archivos": "Juntar dos archivos por una columna común",
  "gen-hacer-grafico": "Hacer un gráfico de tus datos",
};
function pintarSugerenciasIntencion(resultados, texto) {
  const zona = $("sugerencias-intencion");
  const nivel = $("etapa-proyectos").classList.contains("con-proyectos")
    ? "h4" : "h3";
  if (!resultados.length) {
    zona.innerHTML = '<p class="suave">Ninguna plantilla encaja todavía ' +
      "con «" + escapar(texto) + "». Prueba con otra palabra de tu tarea " +
      "o elige un camino de abajo; no se ha creado nada.</p>";
    return;
  }
  zona.innerHTML = resultados.slice(0, 3).map((r) => {
    const p = r.plantilla;
    const obtienes = (p.obtienes || "")
      .replace(/^(\s*Obtienes\s*:\s*)+/i, "");
    return '<article class="tarjeta sugerencia-intencion">' +
      "<" + nivel + ">" + escapar(p.nombre) + "</" + nivel + ">" +
      (p.sector ? '<p class="suave">' + escapar(p.sector) + "</p>" : "") +
      (r.motivo ? '<p class="motivo">' + escapar(r.motivo) + "</p>" : "") +
      (obtienes ? '<p><strong>Obtienes:</strong> ' +
        escapar(obtienes) + "</p>" : "") +
      '<div class="fila-botones"><button type="button" class="boton parejo" ' +
      'data-sugerencia-plantilla="' + escapar(p.id) + '">' +
      "Empezar con esta plantilla</button>" +
      '<button type="button" class="boton parejo" ' +
      'data-sugerencia-ejemplo="' + escapar(p.id) + '" ' +
      'aria-label="Partir con un ejemplo: ' + escapar(p.nombre) + '">' +
      "Partir con un ejemplo</button></div></article>";
  }).join("");
  zona.querySelectorAll("[data-sugerencia-plantilla]").forEach((boton) =>
    boton.addEventListener("click", () =>
      crearProyectoDesdePlantilla(boton.dataset.sugerenciaPlantilla, boton)));
  zona.querySelectorAll("[data-sugerencia-ejemplo]").forEach((boton) =>
    boton.addEventListener("click", () =>
      crearProyectoDesdePlantilla(
        boton.dataset.sugerenciaEjemplo, boton, "", null, true)));
}
async function buscarIntencion(texto, plantillaAtajo) {
  const token = ++intencionToken;
  const limpio = (texto || "").trim();
  if (limpio.length < 2) { $("sugerencias-intencion").innerHTML = ""; return; }
  try {
    if (!catalogoPlantillas.length)
      catalogoPlantillas = await api("/api/plantillas");
    const encontrados = await api(
      "/api/plantillas/buscar?texto=" + encodeURIComponent(limpio) +
      "&sector=");
    if (token !== intencionToken) return;
    const porId = new Map(catalogoPlantillas.map((p) => [p.id, p]));
    let resultados = (encontrados || [])
      .filter((r) => porId.has(r.plantilla_id))
      .map((r) => ({ plantilla: porId.get(r.plantilla_id),
        motivo: r.motivo || "" }));
    if (plantillaAtajo && porId.has(plantillaAtajo)) {
      const suya = resultados.find((r) => r.plantilla.id === plantillaAtajo);
      resultados = resultados.filter(
        (r) => r.plantilla.id !== plantillaAtajo);
      resultados.unshift(suya || { plantilla: porId.get(plantillaAtajo),
        motivo: "Coincide con la tarea que has tocado." });
    }
    pintarSugerenciasIntencion(resultados, limpio);
  } catch (error) {
    if (token !== intencionToken) return;
    if (plantillaAtajo) {
      pintarSugerenciasIntencion([{ plantilla: {
        id: plantillaAtajo,
        nombre: NOMBRES_ATAJO[plantillaAtajo] || limpio, sector: "General",
        obtienes: "" }, motivo: "Coincide con la tarea que has tocado." }],
        limpio);
    } else {
      $("sugerencias-intencion").innerHTML =
        '<p class="suave">No se han podido buscar sugerencias: ' +
        escapar(error.message) + ". No se ha creado nada; elige un " +
        "camino de abajo.</p>";
    }
  }
}
$("buscar-intencion").addEventListener("input", (evento) => {
  clearTimeout(intencionTemporizador);
  intencionTemporizador = setTimeout(
    () => buscarIntencion(evento.target.value), 250);
});
document.querySelectorAll("[data-atajo-intencion]").forEach((boton) =>
  boton.addEventListener("click", () => {
    $("buscar-intencion").value = boton.dataset.atajoIntencion;
    buscarIntencion(boton.dataset.atajoIntencion,
      boton.dataset.plantillaAtajo);
  }));
/* Soltar un archivo en la entrada: crea un proyecto nuevo con el
   nombre del archivo y lo carga tal cual en su Llegada (misma subida
   que la mesa de carga, con elección si el archivo trae varias
   cosas). Se queda en Proyectos; el aviso ofrece ir a ver qué trae.
   Si la carga se cancela o falla, el proyecto queda creado y vacío,
   y el aviso lo dice: se puede borrar o cargar el archivo en Llegada. */
let cargandoDesdeEntrada = false;
async function cargarArchivoDesdeEntrada(archivo) {
  if (!archivo || cargandoDesdeEntrada) return;
  if (!extensionAdmitida(archivo.name)) {
    mensaje("mensaje-proyecto",
      "Ese archivo no se puede cargar: su formato no está entre los " +
      "admitidos. " + TEXTO_FORMATOS_ADMITIDOS +
      " No se ha creado ningún proyecto.", "fallo");
    $("mensaje-proyecto").focus();
    return;
  }
  cargandoDesdeEntrada = true;
  const boton = $("boton-soltar-entrada");
  boton.disabled = true;
  try {
    const base = archivo.name.replace(/\.[^.]+$/, "")
      .replace(/[-_]+/g, " ").replace(/\s+/g, " ").trim();
    const nombre = base
      ? base.charAt(0).toUpperCase() + base.slice(1) : "Mi archivo";
    const proyecto = await apiJson("/api/proyectos", "POST",
      { nombre: nombre.slice(0, 200), descripcion: "" });
    await abrirProyecto(proyecto.id);
    const subida = await enviarArchivoConEleccion(
      "/api/proyectos/" + encodeURIComponent(proyecto.id) + "/fuentes",
      archivo, null, true);
    await cargarProyectos();
    ensenarProyectoEnLista(proyecto.id);
    if (!subida) {
      mensajeConIrA("mensaje-proyecto",
        "Carga cancelada: el proyecto «" + proyecto.nombre + "» quedó creado " +
        "y vacío. Puedes cargar el archivo en Llegada o borrar el proyecto.",
        "llegada");
    } else if (subida.varias && subida.no_cargadas.length) {
      const avisos = (subida.avisos_archivo || []).join(" ");
      mensajeConTitular("mensaje-proyecto",
        "Proyecto «" + proyecto.nombre + "» creado, con una parte sin entrar",
        resumenFuentesCargadas(subida, archivo.name, true) +
          (avisos ? " " + avisos : ""), "aviso-msg");
    } else {
      const avisos = (subida.avisos_archivo || []).join(" ");
      mensajeConIrA("mensaje-proyecto",
        subida.varias
          ? "Proyecto «" + proyecto.nombre + "» creado. " +
            resumenFuentesCargadas(subida, archivo.name) +
            (avisos ? " " + avisos : "")
          : "Proyecto «" + proyecto.nombre + "» creado y archivo cargado." +
            (avisos ? " " + avisos : ""), "llegada");
    }
    $("mensaje-proyecto").focus();
  } catch (error) {
    mensajeConTitular("mensaje-proyecto",
      "No se ha podido cargar el archivo", error.message, "fallo");
    $("mensaje-proyecto").focus();
  } finally {
    cargandoDesdeEntrada = false;
    boton.disabled = false;
    $("archivo-entrada").value = "";
  }
}
$("boton-soltar-entrada").addEventListener("click", () =>
  $("archivo-entrada").click());
$("archivo-entrada").addEventListener("change", (evento) => {
  if (evento.target.files.length)
    cargarArchivoDesdeEntrada(evento.target.files[0]);
});
const zonaSoltarEntrada = $("zona-soltar-entrada");
let arrastreEntrada = 0;
zonaSoltarEntrada.addEventListener("dragenter", (evento) => {
  evento.preventDefault();
  arrastreEntrada += 1;
  zonaSoltarEntrada.classList.add("activa");
});
zonaSoltarEntrada.addEventListener("dragover", (evento) => {
  evento.preventDefault();
  if (evento.dataTransfer) evento.dataTransfer.dropEffect = "copy";
  zonaSoltarEntrada.classList.add("activa");
});
zonaSoltarEntrada.addEventListener("dragleave", () => {
  arrastreEntrada = Math.max(0, arrastreEntrada - 1);
  if (!arrastreEntrada) zonaSoltarEntrada.classList.remove("activa");
});
zonaSoltarEntrada.addEventListener("drop", (evento) => {
  evento.preventDefault();
  arrastreEntrada = 0;
  zonaSoltarEntrada.classList.remove("activa");
  const archivos = evento.dataTransfer ? evento.dataTransfer.files : null;
  if (!archivos || !archivos.length) return;
  if (archivos.length > 1) {
    mensaje("mensaje-proyecto",
      "Suelta un archivo cada vez: así cada proyecto empieza con su nombre " +
      "y su historial. No se ha creado nada.", "fallo");
    $("mensaje-proyecto").focus();
    return;
  }
  cargarArchivoDesdeEntrada(archivos[0]);
});
/* ---------- 1 · Proyectos completo ----------
   Plantillas, importar/exportar.etlmaster e historial, contra el
   contrato cerrado con el backend. Escape cierra cada diálogo (nativo)
   y el foco vuelve al botón que lo abrió. */
let focoRetornoDialogo = null;
/* Clic fuera de un cuadro: el clic cae en el propio <dialog> (su velo)
   y fuera de su caja; un clic en el relleno interior no cuenta. */
function clicFueraDeDialogo(dialogo, evento) {
  if (evento.target !== dialogo) return false;
  const caja = dialogo.getBoundingClientRect();
  return evento.clientX < caja.left || evento.clientX > caja.right ||
    evento.clientY < caja.top || evento.clientY > caja.bottom;
}
function abrirDialogoProyecto(idDialogo, focoRetorno) {
  focoRetornoDialogo = focoRetorno || document.activeElement;
  const dialogo = $(idDialogo);
  if (!dialogo.open) dialogo.showModal();
}
for (const idDialogo of ["dialogo-plantillas", "dialogo-importar",
    "dialogo-exportar-proyecto", "dialogo-historial",
    "dialogo-proyecto", "dialogo-duplicar", "dialogo-propiedades-proyecto",
    "dialogo-eliminar-proyecto"]) {
  $(idDialogo).addEventListener("close", () => {
    const destino = focoRetornoDialogo;
    focoRetornoDialogo = null;
    if (destino && destino.isConnected && !destino.hidden &&
        destino.offsetParent !== null) destino.focus();
  });
}

/* Pila de capas ordenada por apertura (dialogos
   modales y menus), Escape y atras movil cierran solo la de
   arriba como cancelar, y confirmar/critico/pedir texto en la
   pagina sin confirm/prompt nativos. Una entrada de
   historial por capa: cerrar por boton retira su entrada sin
   salir de la app; atras cierra la capa y no la app. Si la
   capa pregunta antes de cerrar (plantillas, editor con
   cambios), la pregunta nace encima y la capa conserva su
   sitio en la pila con su entrada restaurada.*/
const pilaCapas = [];
let secuenciaCapa = 0;
let suprimiendoPopstate = 0;
let retiradasPendientes = 0;
let focoAntesDeRetirar = null;
const pushesPendientes = [];
const cerrandoDesdeAtras = new Set();
function capaSuperior() { return pilaCapas[pilaCapas.length - 1] || null; }
function empujarEntradaCapa(capa) {
  if (suprimiendoPopstate > 0 || retiradasPendientes > 0) {
    pushesPendientes.push(capa); return;
  }
  try { history.pushState({ etlmasterCapa: capa.id }, ""); }
  catch (error) { /* sin historial, Escape sigue mandando */ }
}
function registrarCapa(el, tipo, cerrar) {
  if (!el || pilaCapas.some((capa) => capa.el === el)) return;
  const capa = { el, tipo, cerrar, id: ++secuenciaCapa };
  pilaCapas.push(capa);
  empujarEntradaCapa(capa);
}
function retirarCapa(el) {
  const indice = pilaCapas.findIndex((capa) => capa.el === el);
  if (indice === -1) return;
  const eraSuperior = indice === pilaCapas.length - 1;
  pilaCapas.splice(indice, 1);
  if (eraSuperior && !cerrandoDesdeAtras.has(el)) {
    /* En el siguiente turno: los close de la capa ya han
       devuelto el foco a quien la abrio y la travesia de
       historial no debe tirarlo al cuerpo. */
    retiradasPendientes += 1;
    setTimeout(() => {
      retiradasPendientes -= 1;
      focoAntesDeRetirar = document.activeElement;
      suprimiendoPopstate += 1;
      try { history.back(); }
      catch (error) { suprimiendoPopstate -= 1; }
    }, 0);
  }
}
function cancelarDialogoCapa(dialogo) {
  const cancelacion = new Event("cancel", { cancelable: true });
  dialogo.dispatchEvent(cancelacion);
  if (!cancelacion.defaultPrevented && dialogo.open) dialogo.close();
}
function registrarDialogoCapa(dialogo) {
  registrarCapa(dialogo, "dialogo", () => cancelarDialogoCapa(dialogo));
}
/* en estrecho (<=760) tambien entran en la pila las
   pantallas y capas de este grupo y las heredadas de:
   anadir pantalla entera, datos vistazo/amplio bajando por
   niveles, paleta del banco y detalle inferior del
   Dashboard. Atras y Escape cierran solo
   la de arriba como cancelar, con su vuelta de foco; cerrar
   por boton retira su entrada sin salir de la app. Los menus
   pequenos se quedan fuera como lo cerro, y sin capa
   abierta el atras no se intercepta. En PC estas capas
   conservan su Escape propio y no tocan el historial. */
const esEstrechoG83 = () =>
  window.matchMedia("(max-width: 760px)").matches;
function capaPantallaG83(el) {
  if (!el || !el.id) return null;
  if (el.id === "panel-pasos")
    return el.classList.contains("pantalla-movil") && !el.hidden
      ? () => {
          cerrarPanelPasos(estado.anadirMovil &&
            estado.anadirMovil.origen);
          retirarCapa(el);
        } : false;
  if (el.id === "panel-datos")
    return !el.hidden && (el.classList.contains("vistazo") ||
        el.classList.contains("amplio"))
      ? () => {
          bajarNivelPanel(true);
          if (estado.panelEstado === "recogido") retirarCapa(el);
        } : false;
  if (el.id === "banco-paleta")
    return !el.hidden ? () => {
      const familia = estado.bancoFamiliaPaleta;
      const buscador = $("banco-buscador-piezas");
      const desdeBuscador = document.activeElement === buscador;
      recogerPaletaBanco(true);
      if (desdeBuscador && buscador.value) {
        buscador.value = "";
        if (typeof pintarBanco === "function") pintarBanco();
        buscador.focus();
      } else {
        const chip = $("banco-grupos-piezas").querySelector(
          '[data-banco-grupo="' + CSS.escape(familia || "") + '"]');
        if (chip) chip.focus();
      }
      retirarCapa(el);
    } : false;
  if (el.id === "dashboard-detalle-inferior")
    return !el.hidden ? () => {
      $("detalle-inferior-cerrar").click();
      retirarCapa(el);
    } : false;
  return null;
}
const observadorCapas = new MutationObserver((mutaciones) => {
  for (const mutacion of mutaciones) {
    const el = mutacion.target;
    const cerrarPantalla = capaPantallaG83(el);
    if (cerrarPantalla) {
      if (esEstrechoG83()) registrarCapa(el, "pantalla", cerrarPantalla);
    } else if (cerrarPantalla === false) {
      retirarCapa(el);
    } else if (el.tagName === "DIALOG") {
      if (el.open) registrarDialogoCapa(el); else retirarCapa(el);
    } else if (el.classList && el.classList.contains("menu-desplegable") &&
        el.closest(".menu-proyecto, .menu-fuente")) {
      if (!el.hidden) {
        registrarCapa(el, "menu", () => {
          el.hidden = true;
          const boton = el.closest(".menu-proyecto, .menu-fuente")
            .querySelector("[aria-expanded]");
          if (boton) {
            boton.setAttribute("aria-expanded", "false");
            boton.focus();
          }
        });
      } else retirarCapa(el);
    }
    for (const nodo of mutacion.addedNodes || []) {
      if (nodo.id === "menu-contextual")
        registrarCapa(nodo, "menu", () => cerrarMenuContextual(true));
    }
    for (const nodo of mutacion.removedNodes || []) {
      if (nodo.id === "menu-contextual") retirarCapa(nodo);
    }
  }
});
document.querySelectorAll("dialog").forEach((dialogo) => {
  observadorCapas.observe(dialogo,
    { attributes: true, attributeFilter: ["open"] });
  dialogo.addEventListener("close", () => retirarCapa(dialogo));
});
observadorCapas.observe(document.body,
  { subtree: true, attributes: true,
    attributeFilter: ["hidden", "class"], childList: true });
window.addEventListener("popstate", () => {
  if (suprimiendoPopstate > 0) {
    suprimiendoPopstate -= 1;
    const focoRestaurar = focoAntesDeRetirar;
    focoAntesDeRetirar = null;
    if (focoRestaurar && focoRestaurar.isConnected &&
        focoRestaurar !== document.body) {
      /* La travesia puede resetear el foco tras el popstate:
         se restaura en el turno siguiente si cayo al cuerpo. */
      setTimeout(() => {
        if (document.activeElement === document.body &&
            focoRestaurar.isConnected && !focoRestaurar.hidden)
          focoRestaurar.focus({ preventScroll: true });
      }, 0);
    }
    while (pushesPendientes.length && suprimiendoPopstate === 0) {
      const capa = pushesPendientes.shift();
      if (pilaCapas.includes(capa)) empujarEntradaCapa(capa);
    }
    return;
  }
  const capa = capaSuperior();
  if (!capa) return;
  cerrandoDesdeAtras.add(capa.el);
  capa.cerrar();
  /* El observador de capas corre en microtarea; la marca
     se retira despues para que retirarCapa sepa que este cierre
     vino del atras y no pida otra travesia de historial. */
  queueMicrotask(() => cerrandoDesdeAtras.delete(capa.el));
  /* Si la capa sigue abierta es que pregunto antes de cerrar:
     conserva su sitio y su entrada; la pregunta va encima. */
  if (pilaCapas.includes(capa)) empujarEntradaCapa(capa);
});
/* Margen oscurecido = cancelar en todo dialogo sin gesto propio
   de margen; nunca confirma ni descarta por accidente. */
const DIALOGOS_MARGEN_PROPIO = new Set([
  "dialogo-plantillas", "dialogo-confirmar-cierre-plantillas",
  "dialogo-ayuda", "dialogo-nodo", "dialogo-pieza-banco",
  "dialogo-salir-ajustes", "dialogo-eleccion",
  "dialogo-codigo-pieza-banco", "dialogo-ayuda-pieza-banco",
  "dialogo-exportar-archivo", "dialogo-exportar-foto",
  "dialogo-exportar-bd", "dialogo-confirmar-capa",
  "dialogo-pedir-texto-capa", "dialogo-critico-capa",
]);
document.querySelectorAll("dialog").forEach((dialogo) => {
  if (DIALOGOS_MARGEN_PROPIO.has(dialogo.id)) return;
  dialogo.addEventListener("click", (evento) => {
    if (clicFueraDeDialogo(dialogo, evento))
      cancelarDialogoCapa(dialogo);
  });
});
/* Confirmar generico: Cancelar seguro principal, primero y con
   el foco; la accion en llano sin mandar. Apilable sobre otra
   capa; al cerrar el foco vuelve a quien lo abrio. */
let resolverConfirmarCapa = null;
let focoRetornoConfirmarCapa = null;
function terminarConfirmarCapa(valor) {
  const resolver = resolverConfirmarCapa;
  resolverConfirmarCapa = null;
  const dialogo = $("dialogo-confirmar-capa");
  if (dialogo.open) dialogo.close();
  const destino = focoRetornoConfirmarCapa;
  focoRetornoConfirmarCapa = null;
  if (destino && destino.isConnected && !destino.hidden &&
      destino !== document.body) destino.focus({ preventScroll: true });
  if (resolver) resolver(valor);
}
function confirmarCapa(opciones) {
  const o = typeof opciones === "string" ? { texto: opciones }
    : (opciones || {});
  return new Promise((resolver) => {
    if (resolverConfirmarCapa) terminarConfirmarCapa(false);
    resolverConfirmarCapa = resolver;
    focoRetornoConfirmarCapa = o.focoRetorno || document.activeElement;
    $("confirmar-capa-titulo").textContent = o.titulo || "Confirmar";
    $("confirmar-capa-texto").textContent = o.texto || "";
    const aceptar = $("confirmar-capa-aceptar");
    aceptar.textContent = o.aceptar || "Confirmar";
    /* Rojo solo borrar/error: cada llamada declara
       peligro (borrar), neutro (descartar/quitar/escribir) o
       llano (peligro: false)
       por defecto. */
    aceptar.className = o.neutro ? "boton secundario quitar-neutro"
      : "boton" + (o.peligro ? " peligro" : "");
    $("confirmar-capa-cancelar").textContent = o.cancelar || "Cancelar";
    const dialogo = $("dialogo-confirmar-capa");
    if (!dialogo.open) dialogo.showModal();
    $("confirmar-capa-cancelar").focus({ preventScroll: true });
  });
}
$("confirmar-capa-cancelar").addEventListener("click",
  () => terminarConfirmarCapa(false));
$("confirmar-capa-aceptar").addEventListener("click",
  () => terminarConfirmarCapa(true));
$("dialogo-confirmar-capa").addEventListener("cancel", (evento) => {
  evento.preventDefault();
  terminarConfirmarCapa(false);
});
$("dialogo-confirmar-capa").addEventListener("click", (evento) => {
  if (clicFueraDeDialogo($("dialogo-confirmar-capa"), evento))
    terminarConfirmarCapa(false);
});
/* Pedir texto generico (sustituye prompt nativo): Cancelar
   seguro manda y no cambia nada; el foco va al campo. */
let resolverPedirTextoCapa = null;
let focoRetornoPedirTextoCapa = null;
function terminarPedirTextoCapa(valor) {
  const resolver = resolverPedirTextoCapa;
  resolverPedirTextoCapa = null;
  const dialogo = $("dialogo-pedir-texto-capa");
  if (dialogo.open) dialogo.close();
  const destino = focoRetornoPedirTextoCapa;
  focoRetornoPedirTextoCapa = null;
  if (destino && destino.isConnected && !destino.hidden &&
      destino !== document.body) destino.focus({ preventScroll: true });
  if (resolver) resolver(valor);
}
function pedirTextoCapa(opciones) {
  const o = opciones || {};
  return new Promise((resolver) => {
    if (resolverPedirTextoCapa) terminarPedirTextoCapa(null);
    resolverPedirTextoCapa = resolver;
    focoRetornoPedirTextoCapa = document.activeElement;
    $("pedir-texto-capa-titulo").textContent = o.titulo || "Escribe un valor";
    $("pedir-texto-capa-texto").textContent = o.texto || "";
    $("pedir-texto-capa-aceptar").textContent = o.aceptar || "Aceptar";
    const campo = $("pedir-texto-capa-valor");
    campo.value = o.valor === undefined ? "" : String(o.valor);
    const dialogo = $("dialogo-pedir-texto-capa");
    if (!dialogo.open) dialogo.showModal();
    campo.focus({ preventScroll: true });
    campo.select();
  });
}
$("formulario-pedir-texto-capa").addEventListener("submit", (evento) => {
  evento.preventDefault();
  terminarPedirTextoCapa($("pedir-texto-capa-valor").value);
});
$("pedir-texto-capa-cancelar").addEventListener("click",
  () => terminarPedirTextoCapa(null));
$("dialogo-pedir-texto-capa").addEventListener("cancel", (evento) => {
  evento.preventDefault();
  terminarPedirTextoCapa(null);
});
$("dialogo-pedir-texto-capa").addEventListener("click", (evento) => {
  if (clicFueraDeDialogo($("dialogo-pedir-texto-capa"), evento))
    terminarPedirTextoCapa(null);
});
/* Critico: interrumpe solo si rompe la logica. Tres bloques
   (que se ha roto / que no se ha hecho / paso para salir) y
   «Volver y corregir» con el foco; el foco vuelve a la pieza. */
let focoRetornoCriticoCapa = null;
function interrumpirCritico(opciones) {
  const o = opciones || {};
  focoRetornoCriticoCapa = o.focoRetorno || document.activeElement;
  $("critico-capa-titulo").textContent =
    o.titulo || "✕ Esto rompería el flujo";
  $("critico-capa-roto").textContent = o.roto || "";
  $("critico-capa-no-hecho").textContent = o.noHecho || "";
  $("critico-capa-salir").textContent = o.salir || "";
  $("critico-capa-volver").textContent = o.volverTexto || "Volver y corregir";
  const dialogo = $("dialogo-critico-capa");
  if (!dialogo.open) dialogo.showModal();
  $("critico-capa-volver").focus({ preventScroll: true });
}
$("critico-capa-volver").addEventListener("click",
  () => $("dialogo-critico-capa").close());
$("dialogo-critico-capa").addEventListener("click", (evento) => {
  if (clicFueraDeDialogo($("dialogo-critico-capa"), evento))
    $("dialogo-critico-capa").close();
});
$("dialogo-critico-capa").addEventListener("close", () => {
  const destino = focoRetornoCriticoCapa;
  focoRetornoCriticoCapa = null;
  if (destino && destino.isConnected && !destino.hidden &&
      destino !== document.body) destino.focus({ preventScroll: true });
});

/* Formularios con cambios: cerrar por margen, Escape,
   atras o Cancelar/Cerrar nunca descarta en silencio lo
   tecleado. Si la persona ha tocado campos (input/change de
   verdad, no el relleno programatico al abrir), se pregunta
   encima con la segura mandando; seguir aqui no pierde nada
   y cerrar sin guardar lo dice en llano. Los editores de nodo
   y pieza ya preguntan con su gesto propio y no entran aqui;
   actualizar ahora cancela declarado limpiando contrasenas y
   el asistente se salta declarándolo y exportar panel cierra
   anunciando que no se ha exportado nada con el titulo
   recordado anterior intacto, sin silencio. */
const FORMULARIOS_CON_CAMBIOS = new Map([
  ["dialogo-proyecto", "Tienes cambios sin guardar en el nombre o la descripción del proyecto. Si cierras ahora, se tiran y el proyecto queda como estaba."],
  ["dialogo-duplicar", "Has cambiado cómo se duplicaría el proyecto y todavía no se ha duplicado nada. Si cierras ahora, esa elección se pierde."],
  ["dialogo-exportar-proyecto", "Has cambiado cómo se exportaría el proyecto y todavía no se ha descargado nada. Si cierras ahora, esa elección se pierde."],
  ["dialogo-codigo-pieza-banco", "Tienes código tocado sin guardar en esta ventana. Si cierras ahora, se tira y la pieza queda con el código de antes."],
  ["dialogo-exportar-foto", "Tienes cambios sin guardar en la foto de los datos y todavía no se ha guardado ninguna foto. Si cierras ahora, se tiran."],
  ["dialogo-exportar-bd", "Tienes cambios sin guardar en la exportación a base de datos y todavía no se ha escrito nada. Si cierras ahora, se tiran."],
  ["dialogo-aviso-editor", "Tienes cambios sin guardar en este aviso. Si cierras ahora, se tiran y el aviso queda como estaba."],
  ["dialogo-ancho-fijo", "Tienes cambios sin guardar en las columnas definidas y todavía no se ha cargado nada. Si cierras ahora, se tiran."],
]);
for (const [idDialogo, textoPerdida] of FORMULARIOS_CON_CAMBIOS) {
  const dialogo = $(idDialogo);
  if (!dialogo) continue;
  let sucio = false;
  let preguntando = false;
  let permitirCierre = false;
  const exportandoPanel = () => idDialogo === "dialogo-exportar-panel" &&
    $("exportar-cancelar") &&
    $("exportar-cancelar").textContent.includes("Cancelar la exportación");
  const sigueSucio = () => {
    if (idDialogo === "dialogo-codigo-pieza-banco" &&
        $("codigo-pieza-banco-texto").value ===
          estado.bancoCodigoAlAbrir) sucio = false;
    return sucio;
  };
  const preguntar = async () => {
    if (preguntando) return;
    preguntando = true;
    const cerrar = await confirmarCapa({
      titulo: "¿Cerrar sin guardar?", texto: textoPerdida,
      aceptar: "Cerrar sin guardar", cancelar: "Seguir aquí",
      neutro: true });
    preguntando = false;
    if (!cerrar) return;
    sucio = false;
    permitirCierre = true;
    const cancelacion = new Event("cancel", { cancelable: true });
    dialogo.dispatchEvent(cancelacion);
    if (!cancelacion.defaultPrevented && dialogo.open) dialogo.close();
    permitirCierre = false;
  };
  dialogo.addEventListener("input", (evento) => {
    if (evento.isTrusted) sucio = true;
  });
  dialogo.addEventListener("change", (evento) => {
    if (evento.isTrusted) sucio = true;
  });
  dialogo.addEventListener("click", (evento) => {
    const boton = evento.target.closest
      ? evento.target.closest("button") : null;
    if (boton && boton.matches("#ancho-anadir, [data-ancho-quitar]"))
      sucio = true;
    if (permitirCierre || !sigueSucio() || exportandoPanel()) return;
    const esCancelar = boton && (boton.matches("[data-cerrar-exportar]") ||
      /-(cancelar|cerrar)$/.test(boton.id || ""));
    if (esCancelar || clicFueraDeDialogo(dialogo, evento)) {
      evento.preventDefault();
      evento.stopImmediatePropagation();
      preguntar();
    }
  }, true);
  dialogo.addEventListener("cancel", (evento) => {
    if (permitirCierre || !sigueSucio() || exportandoPanel()) return;
    evento.preventDefault();
    evento.stopImmediatePropagation();
    preguntar();
  });
  dialogo.addEventListener("close", () => { sucio = false; });
}
/* Inventario entero de diálogos.
   Todo modal sin trampa propia (plantillas y su confirmación
   de cierre, importar/exportar/historial de proyecto, crear/
   duplicar/eliminar proyecto, pieza del banco, exportar
   archivo/foto/BD, editor de nodo, elección y ancho fijo)
   envuelve Tab/Mayús+Tab entre controles reales visibles sin
   pasar por la parada BODY invisible del ciclo nativo, con
   radios como una parada y foco a viewport. Los que ya
   cumplen con su trampa (Dashboard auditados, ayuda y
   asistente de protección) no se tocan. Retorno y Escape de
   cada diálogo, como ya estaban. */
const DIALOGOS_CON_TRAMPA_PROPIA = new Set([
  "asistente-proteccion", "dialogo-actualizar-ahora",
  "dialogo-catalogo-dashboard", "dialogo-plantillas-panel",
  "dialogo-historial-panel", "dialogo-salir-sin-guardar",
  "dialogo-confirmar-dashboard", "dialogo-detalle-cifra",
  "dialogo-exportar-panel", "dialogo-aviso-editor",
  "dialogo-centro-avisos", "dialogo-modificar-pieza",
  "dialogo-ayuda",
]);
document.addEventListener("keydown", (evento) => {
  if (evento.key !== "Tab" || evento.defaultPrevented) return;
  const modales = [...document.querySelectorAll("dialog:modal")];
  if (!modales.length) return;
  /* Manda la capa de arriba real (ultima abierta en la
     pila), no el ultimo modal en el documento; si tiene
     trampa propia, la generica no se mete detras de el. */
  const superior = capaSuperior();
  const dialogo = superior && superior.tipo === "dialogo" &&
      modales.includes(superior.el)
    ? superior.el : modales[modales.length - 1];
  if (DIALOGOS_CON_TRAMPA_PROPIA.has(dialogo.id)) return;
  let enfocables = [...dialogo.querySelectorAll(
    "button:not([disabled]), a[href], input:not([disabled]), " +
    "select:not([disabled]), textarea:not([disabled]), " +
    "summary, [tabindex]:not([tabindex=\"-1\"])")]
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
  destino.focus({ preventScroll: true });
  destino.scrollIntoView({ block: "nearest", inline: "nearest",
    behavior: "instant" });
  const caja = destino.getBoundingClientRect();
  if (caja.bottom < 0 || caja.top > window.innerHeight ||
      caja.left < 0 || caja.right > window.innerWidth) {
    destino.scrollIntoView({ block: "center",
      inline: "nearest", behavior: "instant" });
  }
});
/* Escape explícito en todo el inventario
   de diálogos. Solo cuatro diálogos del Dashboard
   tenían Escape propio; el resto dependía del cancel nativo y
   la de lo encontró sin cerrar «Borrar
   todo», Exportar, Ayuda, editor y centro de avisos, Plantillas
   y las confirmaciones de salir sin guardar, contra lo que la
   ayuda promete. Aquí, en captura y antes que cualquier cadena
   de flotantes: si hay un modal abierto manda el de encima (el
   que contiene el foco; si el foco cayó fuera, el último modal
   del documento) y solo ese recibe su cancel, la misma vía que
   Cancelar de cada diálogo (confirmar resuelve «no», Exportar
   generando aborta, el editor con cambios pregunta). Si nadie
   impide el cancel, se cierra; el keydown no sigue a las capas
   de debajo (editor, procedencia, menús, guía): una capa por
   Escape, con el retorno exacto de cada close. Sin modal no se
   toca nada y mandan las cadenas de flotantes de cada banco. */
document.addEventListener("keydown", (evento) => {
  if (evento.key !== "Escape" || evento.defaultPrevented) return;
  /* Escape cierra solo la capa de arriba de la pila
     (menu o dialogo), como cancelar; nunca todo de golpe. */
  const superior = capaSuperior();
  if (superior) {
    evento.preventDefault();
    evento.stopPropagation();
    superior.cerrar();
    return;
  }
  const modales = [...document.querySelectorAll("dialog:modal")];
  if (!modales.length) return;
  const dialogo = modales.find((modal) =>
    modal.contains(document.activeElement)) ||
    modales[modales.length - 1];
  evento.preventDefault();
  evento.stopPropagation();
  cancelarDialogoCapa(dialogo);
}, true);
const numeroLegible = (n) => Number(n || 0).toLocaleString("es-ES",
  { useGrouping: "always" });
const pluralNumero = (n, singular, plural_) =>
  numeroLegible(n) + " " + (Number(n) === 1 ? singular : plural_);
function alcanceLegible(alcance) {
  if (!alcance) return "";
  if (typeof alcance === "object") {
    if (alcance.tipo === "completa") return "Completa";
    return alcance.etiqueta || "Parcial";
  }
  const texto = String(alcance).trim();
  if (!texto) return "";
  if (texto.toLowerCase() === "completa") return "Completa";
  return texto.charAt(0).toUpperCase() + texto.slice(1);
}
function duracionLegible(ms) {
  const total = Number(ms);
  if (!isFinite(total) || total < 0) return "";
  if (total < 1000) return Math.round(total) + " ms";
  if (total < 60000)
    return (total / 1000).toLocaleString("es-ES",
      { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + " s";
  const minutos = Math.floor(total / 60000);
  const segundos = Math.round((total % 60000) / 1000);
  return minutos + " min" + (segundos ? " " + segundos + " s" : "");
}

/* Plantillas opción elegida: asistente «¿Qué quieres resolver?» en ventana
   flotante. El catálogo llega como datos (sector, tipos de negocio,
   ritmo, palabras clave); crecer por tipo de negocio no toca esta UI. */
let catalogoPlantillas = [];
function tarjetaPlantilla(plantilla, motivo, varianteId) {
  const variante = (plantilla.variantes || []).find((v) => v.id === varianteId) ||
    (plantilla.variantes || []).find((v) => v.id === plantilla.variante_preseleccionada);
  const frase = plantilla.para_quien || plantilla.tarea_llano || "";
  return '<div class="plantilla">' +
    '<div class="plantilla-cabecera"><div>' +
    '<p class="sector-plantilla">' + escapar(plantilla.sector || "General") + "</p>" +
    "<h4>" + escapar(plantilla.nombre) + "</h4></div>" +
    '<button type="button" class="boton secundario plantilla-info" ' +
    'data-plantilla-info="' + escapar(plantilla.id) + '" ' +
    'data-variante="' + escapar(variante ? variante.id : "") + '" ' +
    'aria-label="Información de la plantilla ' + escapar(plantilla.nombre) +
    '" title="Ver detalle y variantes">ⓘ Ayuda</button></div>' +
    (plantilla.declaracion_base
      ? '<p class="suave">' + escapar(plantilla.declaracion_base) + "</p>" : "") +
    (frase ? '<p class="frase-plantilla">' + escapar(frase) + "</p>" : "") +
    (plantilla.ejemplo_guiado
      ? '<p class="ejemplo-plantilla">Ejemplo: ' +
        escapar(plantilla.ejemplo_guiado.entrada) + " " +
        escapar(plantilla.ejemplo_guiado.salida) + "</p>" : "") +
    (motivo ? '<p class="motivo">Encaja con tu búsqueda: ' + escapar(motivo) + "</p>" : "") +
    (plantilla.obtienes ? '<p class="dato-plantilla"><strong>Obtienes:</strong> ' +
      escapar(plantilla.obtienes) + "</p>" : "") +
    (plantilla.necesitas ? '<p class="dato-plantilla"><strong>Necesitas:</strong> ' +
      escapar(plantilla.necesitas) + "</p>" : "") +
    ((plantilla.variantes || []).length > 1
      ? '<p class="suave">Tiene ' + plantilla.variantes.length +
        ' formas de hacerlo: pulsa ⓘ para verlas y elegir.</p>' : "") +
    ((plantilla.preguntas || []).length
      ? '<p class="suave">Al usarla, unas preguntas simples para ' +
        "dejarla con tus nombres (puedes saltarlas).</p>" : "") +
    '<div class="fila-botones"><button type="button" class="boton secundario" ' +
    'data-plantilla="' + escapar(plantilla.id) + '" data-variante="' +
    escapar(variante ? variante.id : "") +
    '" aria-label="Usar la plantilla ' + escapar(plantilla.nombre) +
    '">Usar esta plantilla</button></div></div>';
}
/* Búsqueda de plantillas: manda el backend
   (/api/plantillas/buscar?texto=…&sector=…), con el sector elegido
   como impulso, no como filtro, y la misma regla para General,
   sectoriales y contextualizadas: vacías ampliadas fuera, raíces
   verbales («faltan» encuentra «faltas»), sinónimos de intención
   («pagado» encuentra «impagos»), campos que suman con rareza,
   errata de una edición si salen pocos y nombre exacto primero.
   Esta puntuación local solo es el repuesto si el backend no
   responde, y sigue la misma regla con el corpus que ya trae el
   catálogo (las contextualizadas llevan intención, salida y
   errores en palabras_clave); sin rareza del catálogo completo,
   que es lo único que el repuesto no puede saber. */
const PALABRAS_VACIAS_BUSQUEDA = new Set(["a", "ahora", "al", "algo",
  "alguien", "algun", "alguna", "algunas", "alguno", "algunos", "ante",
  "antes", "asi", "aun", "aunque", "bajo", "bien", "busca", "buscar",
  "busco", "cada", "como", "con", "contra", "cual", "cuales", "cuando",
  "cuanta", "cuantas", "cuanto", "cuantos", "dame", "de", "deberia",
  "deberian", "del", "demas", "desde", "despues", "dime", "donde",
  "durante", "e", "el", "ella", "ellas", "ello", "ellos", "en", "ensename",
  "ensenar", "entre", "es", "esa", "esas", "ese", "eso", "esos", "esta",
  "estan", "estas", "este", "esto", "estos", "estoy", "fue", "fueron",
  "gustaria", "ha", "habia", "habian", "hace", "hacen", "han", "hasta",
  "hay", "he", "hemos", "hola", "hoy", "la", "las", "le", "les", "lo",
  "los", "mas", "me", "mi", "mis", "mostrar", "mucha", "muchas", "mucho",
  "muchos", "muestra", "muy", "nadie", "necesito", "ni", "no", "nos",
  "nosotros", "nuestra", "nuestro", "nunca", "o", "os", "otra", "otras",
  "otro", "otros", "para", "pero", "poca", "poco", "podria", "podrian",
  "por", "porque", "puede", "pueden", "puedo", "que", "quien", "quienes",
  "quieres", "quiero", "quisiera", "saber", "se", "segun", "ser", "si",
  "siempre", "sin", "sobre", "sola", "solamente", "solo", "son", "su",
  "sus", "tambien", "te", "tengo", "tiene", "tienen", "toda", "todas",
  "todavia", "todo", "todos", "tras", "tu", "tus", "ultimamente", "un",
  "una", "unas", "uno", "unos", "ver", "vosotros", "vs", "y", "ya", "yo"]);
const GRUPOS_SINONIMOS_BUSQUEDA = [
  ["pago", "pagan", "pagado", "pagar", "deuda", "debe", "deben", "deber",
   "deudor", "impago", "impagado", "moroso", "cobro", "cobran", "cobrado",
   "cobrar", "fiado"],
  ["falta", "faltan", "faltar", "ausencia", "ausente", "asistencia",
   "absentismo", "venido", "viene", "vienen", "venir"],
  ["vencido", "vence", "vencen", "vencimiento", "caducado", "caduca",
   "caducan", "caducar", "caduque", "caducidad", "expira", "expirado",
   "atrasado", "plazo"],
  ["duplicado", "repetido", "repiten", "duplican"],
  ["stock", "inventario", "existencias", "almacen"],
  ["factura", "facturacion", "recibo", "emitir", "emite", "emitida",
   "emitidas", "emitido", "expedir", "facturar", "facturada"],
  ["nomina", "salario", "sueldo", "paga"],
  ["alumno", "estudiante", "escolar"],
  ["profesor", "docente", "maestro"],
  ["cita", "consulta", "agenda"],
  ["empleado", "trabajador", "personal", "operario"],
  ["cliente", "comprador"],
  ["venta", "vende", "venden", "vendido", "vender"],
  ["compra", "compran", "comprado", "adquirir"],
  ["pedido", "encargo"],
  ["devolucion", "devuelve", "devuelven", "devuelto", "retorno"],
  ["cancelado", "cancela", "cancelan", "anulado", "anula", "baja", "bajas"],
  ["respuesta", "responde", "responden", "contestado", "contesta"],
  ["manda", "mandan", "mandado", "envia", "envian", "enviado", "remite"],
  ["llegada", "llega", "llegan", "reciben", "recibido", "pendiente",
   "esperando"],
  ["contar", "cuentan", "cantidad"],
  ["suma", "suman", "sumar", "total", "totales"],
  ["juntar", "junta", "juntan", "unir", "une", "unen", "unido", "fusionar",
   "cruzar", "cruza", "combinar"],
  ["limpiar", "limpieza", "depurar", "depuracion"],
  ["grafico", "diagrama"],
  ["informe", "listado", "reporte", "resumen"],
  ["precio", "coste", "costo"],
  ["hora", "horario", "horas"],
  ["turno", "guardia", "cuadrante", "horario"],
  ["vacaciones", "permiso", "ausencia"],
  ["fichaje", "fichar"],
  ["produccion", "fabricacion", "fabrica"],
  ["calidad", "defecto", "defectos", "defectuoso", "defectuosa", "rechazo",
   "rechazado", "fallo", "fallos", "falla", "fallan", "error", "errores",
   "reproceso", "retrabajo"],
  ["lote", "serie", "trazabilidad"],
  ["ruta", "reparto", "entrega", "repartidor"],
  ["proveedor", "suministrador"],
  ["margen", "beneficio", "ganancia", "rentabilidad", "rentable"],
  ["gasto", "gastos", "coste"],
  ["presupuesto", "cotizacion", "oferta"],
  ["contrato", "acuerdo", "firmado", "firma"],
  ["correo", "email", "mail", "mensaje"],
  ["telefono", "movil", "contacto", "contactos"],
  ["direccion", "domicilio", "calle"],
  ["mes", "mensual", "mensualidad", "recurrente", "recurrentes", "periodico",
   "periodica", "cuota", "cuotas", "suscripcion", "suscripciones"],
  ["semana", "semanal"],
  ["ano", "anual", "anualidad"],
  ["dia", "diario", "diaria"],
  ["trimestre", "trimestral"],
  ["vehiculo", "camion", "furgoneta", "coche", "flota"],
  ["poliza", "seguro", "aseguradora"],
  ["vivienda", "piso", "inmueble", "casa"],
  ["alquiler", "arrendamiento", "renta", "inquilino"],
  ["reserva", "reservado", "ocupacion", "huesped"],
  ["averia", "roto", "rotura", "reparacion", "incidencia", "garantia"],
  ["matricula", "inscripcion", "apuntado"],
  ["renovacion", "renovar", "renueva", "renovado"],
  ["examen", "prueba", "convocatoria"],
  ["energia", "luz", "electricidad", "suministro", "suministros"],
  ["banco", "bancario", "bancaria", "extracto"],
  ["vecino", "comunidad", "cuotas", "derrama"],
  ["sede", "sucursal", "delegacion", "oficina", "centro", "tienda",
   "tiendas", "local", "locales", "establecimiento"],
  ["campana", "anuncio", "publicidad", "marketing"],
  ["cosecha", "cultivo", "campo", "cooperativa"],
  ["habitacion", "cuarto", "huesped"],
  ["menu", "plato", "carta", "cocina", "restaurante", "comida", "alimento",
   "alimentos"],
  ["mesa", "comensal", "camarero"],
  ["obra", "construccion", "certificacion", "albaran"],
  ["impuesto", "tasa", "tributo", "hacienda", "iva"],
  ["expediente", "tramite", "solicitud", "subvencion", "beca"],
  ["descuento", "rebaja", "promocion", "oferta"],
  ["comision", "comisiones", "incentivo"],
  ["objetivo", "meta", "cumplimiento"],
  ["abandono", "abandonar", "abandona", "abandonan", "dejar", "deja",
   "dejan", "dejado", "fuga", "baja", "bajas", "desercion", "renueva",
   "renuevan"],
  ["captacion", "captar", "lead", "leads", "interesado"],
  ["visita", "visitas", "interesado"],
  ["envio", "envios", "paquete", "transportista", "reparto"],
  ["queja", "reclamacion", "resena", "opinion", "satisfaccion"],
  ["encuesta", "cuestionario", "respuestas", "satisfaccion"],
  ["error", "fallo", "incorrecto", "problema", "incidencia"],
  ["vacio", "hueco", "incompleto", "incompleta", "falta"],
  ["ordenar", "ordenado", "ranking", "primeros", "mayores", "menores"],
  ["agrupar", "grupo", "grupos"],
  ["apilar", "apila", "exportaciones"],
  ["girar", "transponer"],
  ["fecha", "fechas", "calendario", "plazo"],
  ["edad", "edades", "cumpleanos", "nacimiento", "antiguedad"],
  ["nombre", "nombres", "apellidos", "denominacion"],
  ["texto", "cadena", "palabras"],
  ["numero", "numeros", "cantidad", "importe"],
  ["porcentaje", "ratio", "proporcion", "tasa"],
  ["media", "promedio", "mediana"],
  ["comparar", "comparacion", "diferencia", "diferencias"],
  ["crecimiento", "crece", "crecen", "variacion", "cambio", "cambios"],
  ["historico", "historia", "evolucion", "tendencia"],
  ["prevision", "previsto", "pronostico", "estimacion"],
  ["ocupacion", "ocupado", "ocupa", "ocupan", "ocupando", "libre",
   "disponibilidad", "hueco"],
  ["espera", "esperando", "pendiente", "pendientes", "cola"],
  ["aprobado", "aprobacion", "autorizado", "autorizacion", "permiso"],
  ["documento", "documentos", "documentacion", "papel", "papeles", "papeleo",
   "certificado", "certificados", "archivo", "fichero"],
  ["registro", "registros", "apunte", "apuntes", "anotado", "anotar"],
  ["control", "seguimiento", "revisar", "revision", "comprobacion",
   "comprobar"],
  ["actualizar", "actualizado", "actualizacion", "refrescar"],
  ["importar", "importacion", "cargar", "carga", "subir"],
  ["exportar", "exportacion", "descargar", "descarga"],
  ["sincronizar", "sincronizacion", "replicar", "migracion", "migrar"],
  ["clave", "claves", "identificador", "codigo", "referencia", "sku"],
  ["producto", "articulo", "referencia", "sku", "genero", "mercancia",
   "mercancias"],
  ["categoria", "familia", "tipo", "clase", "grupo"],
  ["zona", "barrio", "region", "territorio", "area"],
  ["canal", "origen", "fuente", "procedencia"],
  ["motivo", "causa", "razon"],
  ["estado", "situacion", "fase", "etapa"],
  ["nivel", "grado", "escala"],
  ["puntos", "puntuacion", "nota", "notas", "calificacion", "boletin"],
  ["asignatura", "materia", "curso", "clase"],
  ["grupo", "clase", "aula"],
  ["material", "libro", "libros", "manual"],
  ["bono", "bonos", "vale", "cupon", "tarjeta"],
  ["sesion", "sesiones", "clase", "tratamiento", "terapia"],
  ["diagnostico", "enfermedad", "patologia"],
  ["receta", "medicacion", "farmaco", "ingrediente", "escandallo"],
  ["sustituto", "sustitucion", "cobertura", "suplente"],
  ["formacion", "curso", "capacitacion"],
  ["contratacion", "contratar", "incorporacion", "alta", "altas"],
  ["despido", "despidos", "bajas"],
  ["jubilacion", "pension", "retiro"],
  ["extra", "extras"],
  ["dieta", "dietas", "kilometraje", "kilometros", "desplazamiento"],
  ["gasoil", "combustible", "carburante", "gasolina", "diesel"],
  ["mantenimiento", "revision", "averia", "preventivo"],
  ["neumatico", "ruedas", "itv"],
  ["carga", "mercancia", "palet", "palets", "bultos"],
  ["almacen", "almacenaje", "ubicacion", "estanteria"],
  ["preparacion", "picking", "expedicion", "envio"],
  ["tesoreria", "caja", "liquidez", "saldo", "banco"],
  ["contabilidad", "contable", "asiento", "asientos"],
  ["balance", "balances", "cierre", "cerrar", "cerrado"],
  ["inversion", "inversiones", "activo", "activos", "amortizacion"],
  ["prestamo", "prestamos", "credito", "deuda", "hipoteca"],
  ["interes", "intereses"],
  ["comunidad", "vecinos", "junta", "acta", "actas"],
  ["derramas", "cuota", "cuotas"],
  ["agua", "ascensor", "suministros"],
  ["compraventa", "escritura", "notaria"],
  ["siniestro", "siniestros", "perito", "indemnizacion"],
  ["prima", "primas"],
  ["consumo", "consumos", "consume", "consumen", "gasto", "gastos",
   "electricidad", "luz", "energia"],
  ["potencia", "kw", "kwh", "tarifa", "tarifas"],
  ["panel", "paneles", "solar", "fotovoltaica", "autoconsumo"],
  ["bateria", "baterias"],
  ["cargador", "cargadores"],
  ["socio", "socios", "cooperativa", "aportacion", "aportaciones"],
  ["almazara", "bodega", "cooperativa"],
  ["abono", "abonos", "fertilizante", "fitosanitario"],
  ["riego", "regadio", "agua", "sequia"],
  ["ganado", "animales", "vacas", "ovejas", "leche"],
  ["ticket", "tickets"],
  ["temporada", "estacional", "rebajas"],
  ["online", "web", "ecommerce", "internet"],
  ["carrito", "checkout", "conversion"],
  ["marketplace", "amazon", "plataforma", "canal"],
  ["comanda", "comandas", "cocina"],
  ["bebida", "bebidas", "vino", "cerveza", "cafe"],
  ["merma", "mermas", "desperdicio", "desperdiciar", "tirar", "tira",
   "tiran", "tirado", "tirada", "desechar", "desecho", "sobra", "sobras",
   "resto", "restos", "basura"],
  ["delivery", "reparto", "pedidos"],
  ["hotel", "alojamiento", "huespedes", "habitaciones"],
  ["checkin", "checkout", "huesped"],
  ["tecnico", "tecnicos", "instalador", "instalacion", "montaje"],
  ["pieza", "piezas", "repuesto", "repuestos", "recambio", "recambios"],
  ["paciente", "pacientes", "cita", "consulta"],
  ["roturas", "rotura", "sin stock", "agotado", "agotados"],
  ["fefo", "fifo", "gastar", "gasta", "gastan", "consumir", "consume",
   "primero", "prioridad", "prioritario", "retirar", "retira"],
  ["rota", "rotan", "rotacion", "vende", "venden", "vender", "vendido",
   "mueve", "mueven", "parado", "parada", "estancado", "estancada"],
  ["urgencia", "urgencias", "urgente", "urgentes", "emergencia",
   "emergencias", "inmediata", "inmediato", "prioritaria"],
  ["horario", "noche", "nocturno", "nocturna", "nocturnos", "madrugada",
   "festivo", "festivos", "guardia", "guardias", "finde", "domingo",
   "domingos"],
  ["publicable", "publicar", "publicado", "publicada", "anunciar", "anuncia",
   "anuncio", "anunciado", "portal", "portales", "publicidad", "difundir"],
  ["pareto", "frecuente", "frecuentes", "frecuencia", "repetido",
   "repetidos", "repite", "repiten", "comun", "comunes", "habitual",
   "habituales", "recurrente", "recurrentes", "vuelve", "vuelven", "volver",
   "regresa", "regresan"],
  ["desvia", "desvian", "desviacion", "desviada", "desviado", "peor",
   "peores", "mejor", "mejores", "media", "promedio", "comparativa",
   "comparativo", "debajo", "encima", "rinde", "rinden", "rendimiento",
   "flojo", "floja", "flojos", "flojas"]];
function normalizarBusqueda(texto) {
  return sinAcentos(texto).replace(/[^a-z0-9]+/g, " ").trim()
    .replace(/\s+/g, " ");
}
function raizPalabra(palabra) {
  let raiz = palabra;
  /* Pronombre pegado al infinitivo/gerundio: «dejarlo» busca como
     el verbo solo; la base ha de parecer infinitivo de verdad. */
  for (const clitico of ["los", "las", "les", "nos", "lo", "la", "le",
      "me", "te", "se", "os"]) {
    if (!raiz.endsWith(clitico)) continue;
    const base = raiz.slice(0, -clitico.length);
    if ((base.length >= 4 && (base.endsWith("ar") || base.endsWith("ir"))) ||
        (base.length >= 5 && base.endsWith("er")) ||
        (base.length >= 6 && (base.endsWith("ando") ||
          base.endsWith("iendo"))))
      raiz = base;
    break;
  }
  if (raiz.length > 4 && raiz.endsWith("ces"))
    raiz = raiz.slice(0, -3) + "z";
  const sufijos = ["aciones", "acion", "amientos", "amiento",
    "imientos", "imiento", "idades", "idad", "ables", "able", "ibles",
    "ible", "mente", "adores", "adoras", "ador", "adora", "ando",
    "iendo", "ados", "adas", "ado", "ada", "idos", "idas", "ido", "ida",
    "aron", "aban", "aste", "ar", "er", "ir", "an", "en"];
  for (const sufijo of sufijos) {
    const minimo = ["ables", "able", "ibles", "ible"].includes(sufijo)
      ? 5 : 3;
    if (raiz.endsWith(sufijo) && raiz.length - sufijo.length >= minimo) {
      raiz = raiz.slice(0, -sufijo.length);
      break;
    }
  }
  if (raiz.length > 4 && raiz.endsWith("es")) raiz = raiz.slice(0, -2);
  else if (raiz.length > 3 && raiz.endsWith("s")) raiz = raiz.slice(0, -1);
  if (raiz.length > 3 && "aeo".includes(raiz[raiz.length - 1]))
    raiz = raiz.slice(0, -1);
  if (raiz.endsWith("qu")) raiz = raiz.slice(0, -2) + "c";
  return raiz;
}
