"use strict";
/* Cerrar «Editar paso»: clic fuera del cuadro
   cierra igual que los diálogos ya corregidos (clicFueraDeDialogo),
   y Cancelar y Escape hacen lo mismo. Sin cambios, cierra directo;
   con cambios sin guardar pregunta antes de tirar el borrador, que
   no toca el nodo hasta Guardar. */
function fotoFormularioNodo() {
  return [...$("dialogo-nodo")
    .querySelectorAll("input,select,textarea")]
    .filter((campo) => !campo.hasAttribute("data-buscar-columnas"))
    .map((campo) =>
      campo.type === "checkbox" || campo.type === "radio"
        ? (campo.checked ? "1" : "0")
        : campo.value).join("\u0001");
}
function hayCambiosSinGuardarNodo() {
  return estado.fotoFormularioNodo !== null &&
    fotoFormularioNodo() !== estado.fotoFormularioNodo;
}
async function intentarCerrarEditorNodo() {
  if (hayCambiosSinGuardarNodo()) {
    const nodo = estado.nodoEditando;
    if (!await confirmarCapa({
        titulo: "¿Cerrar sin guardar?",
        texto: "Tienes cambios sin guardar en «" +
          (nodo ? nombreNodoVisible(nodo) : "este paso") +
          "». Si cierras ahora, se tiran y queda como estaba.",
        aceptar: "Cerrar sin guardar",
        cancelar: "Seguir editando", neutro: true })) return false;
  }
  $("dialogo-nodo").close();
  return true;
}
$("nodo-cerrar").addEventListener("click", intentarCerrarEditorNodo);
$("dialogo-nodo").addEventListener("click", (evento) => {
  if (clicFueraDeDialogo($("dialogo-nodo"), evento))
    intentarCerrarEditorNodo();
});
$("dialogo-nodo").addEventListener("cancel", (evento) => {
  /* Escape pasa por el mismo aviso que el clic fuera y Cancelar. */
  evento.preventDefault();
  intentarCerrarEditorNodo();
});
$("dialogo-nodo").addEventListener("close", () => {
  limpiarEstadoEditorNodo();
});
/* Cambiar parámetros: previa con pequeña espera, sin inundar; y los
   editores de lista (añadir/quitar/subir/bajar) por delegación. */
$("nodo-parametros").addEventListener("input", (evento) => {
  if (evento.target.closest("[data-buscar-columnas]")) return;
  const campo = evento.target.closest(".campo, fieldset.grupo-param");
  if (campo) {
    const error = campo.querySelector(".error-campo");
    if (error) { error.hidden = true; error.textContent = ""; }
    evento.target.removeAttribute("aria-invalid");
  }
  const filaCalidad = evento.target.closest("[data-fila-editor]");
  if (filaCalidad && filaCalidad.querySelector("[data-calidad-regla]") &&
      evento.target.matches("[data-calidad-valor], [data-calidad-valor2]"))
    actualizarCamposCalidad(filaCalidad);
  programarPreviaImpacto();
});
$("nodo-parametros").addEventListener("change", (evento) => {
  const fila = evento.target.closest("[data-fila-editor]");
  if (fila && (evento.target.matches("[data-cambio-fila]") ||
      (evento.target.matches("[data-columna-editor]") &&
       fila.querySelector("[data-cambio-fila]")))) {
    const columna = fila.querySelector("[data-columna-editor]").value;
    const numeroFila = Number(fila.querySelector("[data-cambio-fila]").value);
    const filaDatos = (estado.filasEntrada[0] || [])[numeroFila - 1];
    const actual = filaDatos && columna ? filaDatos[columna] : null;
    const span = fila.querySelector("[data-cambio-actual]");
    if (span) span.textContent = numeroFila && columna
      ? valorCelda(actual) : "elige la celda";
    const oculto = fila.querySelector("[data-cambio-valor-actual]");
    if (oculto) oculto.value = JSON.stringify(actual === undefined ? null : actual);
    const cambios = leerEditorLista("cambios", "cambios") || [];
    const elegidas = new Set(cambios.filter((c) => c.fila && c.columna)
      .map((c) => c.fila + ":" + c.columna));
    document.querySelectorAll("[data-celda-cambio]").forEach((celda) =>
      celda.classList.toggle("elegida",
        elegidas.has(celda.dataset.fila + ":" + celda.dataset.columna)));
  }
  if (fila && (evento.target.matches("[data-cond-operador]") ||
      evento.target.matches("[data-cond-comparar]")))
    actualizarCamposCondicion(fila);
  if (fila && evento.target.matches("[data-comparar-tal-cual]")) {
    const aviso = fila.querySelector("[data-aviso-comparacion]");
    if (aviso) aviso.textContent =
      textoAvisoComparacion(evento.target.checked);
    if (fila.querySelector("[data-calidad-regla]"))
      actualizarCamposCalidad(fila);
  }
  if (fila && (evento.target.matches("[data-calidad-regla]") ||
      evento.target.matches("[data-calidad-formato]") ||
      evento.target.matches("[data-calidad-valor]") ||
      evento.target.matches("[data-calidad-valor2]") ||
      (evento.target.matches("[data-columna-editor]") &&
       fila.querySelector("[data-calidad-regla]"))))
    actualizarCamposCalidad(fila);
  actualizarOperacionesModificarValor();
  actualizarVisibilidadParametros();
  programarPreviaImpacto();
});
$("nodo-parametros").addEventListener("click", (evento) => {
  const boton = evento.target.closest("button");
  if (!boton) return;
  if (boton.id === "anadir-medida" || boton.hasAttribute("data-quitar-medida") ||
      boton.hasAttribute("data-subir") || boton.hasAttribute("data-bajar")) {
    programarPreviaImpacto();
    return;
  }
  const zonaEditor = boton.closest("[data-editor-clave]");
  if (!zonaEditor) return;
  if (boton.hasAttribute("data-celda-cambio")) {
    const claveCelda = zonaEditor.dataset.editorClave;
    const filasCelda = leerEditorLista(claveCelda, "cambios") || [];
    const filaElegida = Number(boton.dataset.fila);
    const columnaElegida = boton.dataset.columna;
    let indice = filasCelda.length - 1;
    const ultimo = filasCelda[indice];
    if (!ultimo || (String(ultimo.valor_nuevo || "").trim() &&
        !(Number(ultimo.fila) === filaElegida &&
          ultimo.columna === columnaElegida))) {
      filasCelda.push({ columna: "", fila: "", valor_actual: null, valor_nuevo: "" });
      indice = filasCelda.length - 1;
    }
    const filaDatos = (estado.filasEntrada[0] || [])[filaElegida - 1] || {};
    filasCelda[indice] = { columna: columnaElegida, fila: filaElegida,
      valor_actual: filaDatos[columnaElegida] === undefined
        ? null : filaDatos[columnaElegida],
      valor_nuevo: filasCelda[indice].valor_nuevo || "" };
    repintarEditorLista(claveCelda, "cambios", filasCelda,
      '[data-fila-editor="' + indice + '"] [data-cambio-valor-nuevo]');
    programarPreviaImpacto();
    return;
  }
  const clave = zonaEditor.dataset.editorClave;
  const tipo = zonaEditor.dataset.tipoEditor;
  const filas = leerEditorLista(clave, tipo) || [];
  if (boton.dataset.anadirFila !== undefined &&
      boton.hasAttribute("data-anadir-fila")) {
    filas.push(FILA_VACIA_EDITOR[tipo]());
    repintarEditorLista(clave, tipo, filas,
      '[data-fila-editor="' + (filas.length - 1) + '"] [data-columna-editor]');
  } else if (boton.hasAttribute("data-quitar-fila")) {
    const indice = Number(boton.dataset.quitarFila);
    /* La fila de arranque vacía no está en «filas»: quitarla la deja
       como estaba, con una fila vacía lista para escribir. */
    if (indice < filas.length) filas.splice(indice, 1);
    repintarEditorLista(clave, tipo, filas,
      '[data-anadir-fila="' + clave + '"]');
  } else if (boton.hasAttribute("data-subir-fila") ||
      boton.hasAttribute("data-bajar-fila")) {
    const indice = Number(boton.dataset.subirFila !== undefined &&
      boton.hasAttribute("data-subir-fila")
      ? boton.dataset.subirFila : boton.dataset.bajarFila);
    const destino = indice + (boton.hasAttribute("data-subir-fila") ? -1 : 1);
    if (destino < 0 || destino >= filas.length) return;
    [filas[indice], filas[destino]] = [filas[destino], filas[indice]];
    repintarEditorLista(clave, tipo, filas,
      '[data-fila-editor="' + destino + '"] [' +
      (boton.hasAttribute("data-subir-fila")
        ? "data-subir-fila" : "data-bajar-fila") + ']');
  } else return;
  programarPreviaImpacto();
});

/* Sugerencias del panel: añadir el paso siguiente junto al nodo */

function posicionJuntoA(origen) {
  let x = (origen.x || 40) + 270;
  let y = origen.y || 40;
  const ocupada = () => estado.flujo.nodos.some((n) =>
    Math.abs((n.x || 0) - x) < 250 && Math.abs((n.y || 0) - y) < 185);
  while (ocupada() && y < 1800 - 160) y += 185;
  if (ocupada()) { x = Math.max(24, (origen.x || 40) - 270); y = origen.y || 40;
    while (ocupada() && y < 1800 - 160) y += 185; }
  return { x: Math.min(Math.max(0, x), 2600 - 216),
    y: Math.min(Math.max(0, y), 1800 - 160) };
}
function nombreSalidaLibre() {
  const usados = new Set(estado.flujo.nodos.map((n) => n.nombre));
  let numero = estado.flujo.nodos.filter((n) => n.tipo === "salida").length + 1;
  while (usados.has("Salida " + numero)) numero += 1;
  return "Salida " + numero;
}
async function anadirNodoTras(origen, sugerencia, opciones) {
  const opts = opciones || {};
  const accion = accionDe(sugerencia.accion);
  const posicion = posicionJuntoA(origen);
  let nodo;
  if (sugerencia.accion === "salida") {
    nodo = { id: nuevoId(), tipo: "salida", accion: null, nombre: nombreSalidaLibre(),
      nombre_propio: false, nombre_visible: nombreSalidaLibre(),
      parametros: {}, fuente_id: null, x: posicion.x, y: posicion.y };
  } else {
    nodo = { id: nuevoId(), tipo: "accion", accion: sugerencia.accion,
      nombre: accion ? accion.nombre : sugerencia.accion,
      parametros: Object.assign({}, parametrosPorDefecto(accion || {}),
        sugerencia.parametros || {}),
      fuente_id: null, x: posicion.x, y: posicion.y };
  }
  estado.flujo.nodos.push(nodo);
  estado.flujo.conexiones.push({ id: nuevoId(), origen_id: origen.id,
    destino_id: nodo.id, salida: sugerencia.salida || "correcta", puerto: 0 });
  if (estado.etapa === "trabajo") {
    pintarLienzo();
    mostrarNodoNuevo(nodo);
  }
  const guardado = await guardarFlujo(
    "Paso «" + nodo.nombre + "» añadido y conectado.", true, opts.mensajeId);
  if (!guardado) return { nodo, guardado: false };
  if (!opts.sinAbrirPanel) {
    const faltaAlgo = ["agrupar_resumir", "salida"].includes(sugerencia.accion) ||
      (sugerencia.accion === "rellenar_vacios" && !nodo.parametros.valor);
    if (faltaAlgo) abrirEditor(nodo);
    else abrirPanel(nodo, "vistazo");
  }
  return { nodo, guardado: true };
}
function htmlBotonesAccion(lista, clase, titulo) {
  if (!lista || !lista.length) return "";
  return '<div class="' + clase + '"><h3>' + escapar(titulo) + "</h3>" +
    lista.map((item, indice) =>
      '<div class="sugerencia-fila"><button type="button" class="boton secundario" ' +
      'data-' + clase + '="' + indice + '">' + escapar(item.nombre) + "</button>" +
      '<span class="motivo">' + escapar(item.motivo || "") + "</span></div>").join("") +
    "</div>";
}
/* ---------- Panel inferior de datos ----------
   Solo con seleccion: sin seleccion no hay panel ni hueco y la
   mesa ocupa todo el alto; al deseleccionar se va. Los datos
   mandan: con error en una fila, aviso claro arriba y debajo
   tabla y cuentas, nunca la vista entera del error. Tamanos
   Recogido/Vistazo/Amplio con botones y asa de arrastre,
   recordados por etapa; recoger no deselecciona. Escritorio
   columnas ajustadas con desplazamiento; estrecho/movil ficha
   campo a campo y movil pantalla propia con Volver. */

const ETAPA_DE_SELECCION = { fuente: "llegada", nodo: "trabajo", salida: "salida" };
const formateadorEntero = new Intl.NumberFormat("es-ES",
  { useGrouping: "always", maximumFractionDigits: 0 });
const numeroAgrupado = (n) => formateadorEntero.format(Number(n) || 0);
const esColumnaNumerica = (columna) =>
  Boolean(columna) && (columna.tipo === "entero" || columna.tipo === "numero" ||
    columna.tipo === "porcentaje" || columna.tipo === "duracion");

function consultaPanelPorDefecto(columnas) {
  const lista = columnas || [];
  /* El total por defecto prefiere una columna de importes: sumar
     porcentajes no suele ser el total que se busca. */
  const primeraNumerica = lista.find((c) => esColumnaNumerica(c) &&
    c.tipo !== "porcentaje") || lista.find(esColumnaNumerica);
  return {
    buscar: "", soloErrores: false, ordenar: "", direccion: "asc",
    pagina: 1, tamano: 100,
    columnaTotal: primeraNumerica ? primeraNumerica.nombre
      : (lista.length ? lista[0].nombre : ""),
  };
}
const claveSeleccionPanel = (seleccion) => seleccion.tipo + ":" + seleccion.id;

function etapaPanelActual() {
  const seleccion = estado.panelSeleccion;
  return seleccion ? ETAPA_DE_SELECCION[seleccion.tipo] : estado.etapa;
}
function leerAlturasPanel() {
  try {
    const guardados = JSON.parse(
      localStorage.getItem("etlmaster-panel-datos-tamanos") || "{}");
    for (const etapa of ["llegada", "trabajo", "salida"]) {
      const entrada = guardados[etapa] || {};
      if (["recogido", "vistazo", "amplio"].includes(entrada.estado)) {
        estado.panelTamanosPorEtapa[etapa] = entrada.estado;
      }
      estado.panelAlturas[etapa] = {};
      for (const clave of ["vistazo", "amplio"]) {
        const valor = Number((entrada.alturas || {})[clave]);
        if (Number.isFinite(valor) && valor >= 160 && valor <= 4000) {
          estado.panelAlturas[etapa][clave] = valor;
        }
      }
    }
    /* Migracion: las alturas viejas eran globales, sin etapa. */
    const viejas = JSON.parse(
      localStorage.getItem("etlmaster-panel-datos-alturas") || "{}");
    for (const etapa of ["llegada", "trabajo", "salida"]) {
      for (const clave of ["vistazo", "amplio"]) {
        const valor = Number(viejas[clave]);
        if (!estado.panelAlturas[etapa][clave] &&
            Number.isFinite(valor) && valor >= 160 && valor <= 4000) {
          estado.panelAlturas[etapa][clave] = valor;
        }
      }
    }
  } catch (error) { /* Sin almacenamiento, tamanos por defecto. */ }
}
function guardarAlturaPanel() {
  try {
    const guardados = {};
    for (const etapa of ["llegada", "trabajo", "salida"]) {
      guardados[etapa] = {
        estado: estado.panelTamanosPorEtapa[etapa] || null,
        alturas: estado.panelAlturas[etapa] || {},
      };
    }
    localStorage.setItem("etlmaster-panel-datos-tamanos",
      JSON.stringify(guardados));
  } catch (error) { /* Sin guardar: vale para esta sesión. */ }
}
leerAlturasPanel();

/* Entrada única: fuente (Llegada), nodo (Trabajo) o salida (Salida). */
function seleccionarPanel(seleccion, modo, focoOrigen, opciones) {
  const opts = opciones || {};
  const clave = claveSeleccionPanel(seleccion);
  let entrada = estado.panelCache[clave];
  if (!entrada) {
    entrada = {
      seleccion: seleccion,
      consulta: consultaPanelPorDefecto(seleccion.columnasLocales),
      datos: null, error: "",
    };
    estado.panelCache[clave] = entrada;
  } else {
    /* Misma selección que antes: se conserva su consulta y se refresca
       la ficha (nombre, resumen) con lo que se sabe ahora. */
    Object.assign(entrada.seleccion, seleccion);
  }
  estado.panelSeleccion = entrada.seleccion;
  estado.panelConsulta = entrada.consulta;
  estado.panelDatos = entrada.datos;
  estado.panelError = entrada.error || "";
  estado.panelExtrasAbierto = null;
  estado.panelSeleccionPorEtapa[ETAPA_DE_SELECCION[seleccion.tipo]] = clave;
  if (focoOrigen) estado.panelFocoOrigen = focoOrigen;
  estado.panelEstado = modo || "vistazo";
  pintarPanelDatos();
  marcarSeleccionadosPanel();
  if (opts.enfocarTitulo) $("panel-datos-titulo").focus({ preventScroll: true });
  if (opts.cargar !== false) cargarDatosPanel();
  if (estado.panelEstado !== "recogido") {
    anunciar("Datos de " + entrada.seleccion.nombre + " en el panel inferior.");
  }
}

function abrirPanel(nodo, modo, focoOrigen, enfocarTitulo, opciones) {
  const fuente = nodo.tipo === "fuente"
    ? ((estado.proyecto && estado.proyecto.fuentes) || [])
        .find((f) => f.id === nodo.fuente_id) : null;
  seleccionarPanel({
    tipo: "nodo", id: nodo.id, nombre: nodo.nombre, nodoTipo: nodo.tipo,
    resumenLocal: fuente
      ? numeroAgrupado(fuente.num_filas) + " filas tal cual" +
        (fuente.aviso && fuente.aviso.total
          ? " · ⚠ " + numeroAgrupado(fuente.aviso.total) +
            (fuente.aviso.total === 1 ? " valor no encaja" : " valores no encajan")
          : "")
      : "",
    columnasLocales: fuente ? fuente.columnas : null,
  }, modo || "vistazo", focoOrigen,
  { enfocarTitulo: Boolean(enfocarTitulo),
    cargar: !opciones || opciones.cargar !== false });
}

function verDatosFuente(fuenteId, nombre, boton) {
  const fuente = ((estado.proyecto && estado.proyecto.fuentes) || [])
    .find((f) => f.id === fuenteId);
  seleccionarPanel({
    tipo: "fuente", id: fuenteId,
    nombre: (fuente && fuente.nombre) || nombre || "la fuente",
    resumenLocal: fuente
      ? numeroAgrupado(fuente.num_filas) + " filas tal cual" +
        (fuente.aviso && fuente.aviso.total
          ? " · ⚠ " + numeroAgrupado(fuente.aviso.total) +
            (fuente.aviso.total === 1 ? " valor no encaja" : " valores no encajan")
          : "")
      : "",
    columnasLocales: fuente ? fuente.columnas : null,
  }, "amplio", boton, { enfocarTitulo: true });
}

function seleccionarSalidaPanel(salida, modo, focoOrigen) {
  seleccionarPanel({
    tipo: "salida", id: salida.id, nombre: salida.nombre,
    resumenLocal: numeroAgrupado(filasBuenasSalida(salida)) +
      (filasBuenasSalida(salida) === 1
        ? " fila en la salida" : " filas en la salida"),
    columnasLocales: salida.esquema || null,
  }, modo || "recogido", focoOrigen,
  { enfocarTitulo: modo === "amplio" });
}

/* Al cambiar de etapa vuelve la seleccion de esa etapa en su
   tamano recordado (recogido si nunca se eligio otro); sin
   seleccion en la etapa no hay panel. */
function actualizarPanelPorEtapa(etapa) {
  const visible = Boolean(estado.proyectoId) &&
    ["llegada", "trabajo", "salida"].includes(etapa);
  estado.panelEstado = estado.panelTamanosPorEtapa[etapa] || "recogido";
  if (visible) {
    const clave = estado.panelSeleccionPorEtapa[etapa];
    const entrada = clave ? estado.panelCache[clave] : null;
    if (entrada && ETAPA_DE_SELECCION[entrada.seleccion.tipo] === etapa) {
      estado.panelSeleccion = entrada.seleccion;
      estado.panelConsulta = entrada.consulta;
      estado.panelDatos = entrada.datos;
      estado.panelError = entrada.error || "";
    } else if (!estado.panelSeleccion ||
        ETAPA_DE_SELECCION[estado.panelSeleccion.tipo] !== etapa) {
      estado.panelSeleccion = null;
      estado.panelConsulta = null;
      estado.panelDatos = null;
      estado.panelError = "";
    }
  }
  pintarPanelDatos();
  marcarSeleccionadosPanel();
  if (visible && estado.panelSeleccion &&
      estado.panelEstado !== "recogido") cargarDatosPanel();
}

/* Deseleccionar retira el panel entero (la mesa recupera el
   alto); la cache conserva la consulta por si se vuelve a
   elegir la misma pieza. Recoger, en cambio, no deselecciona. */
function deseleccionarPanel(devolverFoco) {
  if (!estado.panelSeleccion) return;
  const seleccionPrevia = estado.panelSeleccion;
  const etapa = ETAPA_DE_SELECCION[estado.panelSeleccion.tipo];
  delete estado.panelSeleccionPorEtapa[etapa];
  estado.panelSeleccion = null;
  estado.panelConsulta = null;
  estado.panelDatos = null;
  estado.panelError = "";
  estado.panelEstado = "recogido";
  estado.panelToken += 1;
  estado.panelCargando = false;
  pintarPanelDatos();
  marcarSeleccionadosPanel();
  /* Repintar la lista al instante (cabecera veraz, sin
     «Seleccionada» obsoleta) y resolver el retorno despues,
     sobre el control vivo equivalente, nunca el nodo oculto. */
  if (typeof listaPasosVisible !== "undefined" && listaPasosVisible &&
      etapa === "trabajo") pintarListaPasos();
  anunciar("Sin selección: el panel de datos se ha ido y la mesa " +
    "ocupa todo el alto.");
  if (devolverFoco) {
    const origen = resolverFocoOrigenPanel(seleccionPrevia);
    if (origen) enfocarRetornoPanel(origen);
  }
}

/* Si lo elegido ya no existe (fuente o nodo borrados), se limpia. */
function validarSeleccionPanel() {
  const seleccion = estado.panelSeleccion;
  if (!seleccion) return;
  if (seleccion.tipo === "fuente" && estado.etapa === "llegada") {
    const existe = ((estado.proyecto && estado.proyecto.fuentes) || [])
      .some((f) => f.id === seleccion.id);
    if (!existe) limpiarSeleccionPanel("fuente", seleccion.id);
  }
  if (seleccion.tipo === "nodo" && estado.etapa === "trabajo") {
    const nodo = nodoDe(seleccion.id);
    if (!nodo) limpiarSeleccionPanel("nodo", seleccion.id);
    else seleccion.nombre = nodo.nombre;
  }
}

/* El paso del panel puede
   desaparecer al deshacer/rehacer/volver en el historial (o en
   cualquier cambio de flujo). Sin seleccion fantasma: la cache y
   la seleccion recordada de Trabajo se podan de pasos que ya no
   estan, y si el ensenado desaparecio la seleccion pasa, con el
   mismo tamano de panel, a su entrada que sigue en la mesa (o al
   ultimo paso restante); sin ningun paso, sin seleccion veraz y
   el panel se va. Los datos viejos no se ensenan como nuevos:
   el panel queda cargando hasta que invalidarPanelTrasFlujo (o
   quien viaje) pide los del paso que si esta. Devuelve si la
   seleccion cambio. */
function sanearSeleccionPanelTrasFlujo(flujoAnterior) {
  if (!estado.flujo || !Array.isArray(estado.flujo.nodos)) return false;
  const vivos = new Set(estado.flujo.nodos.map((nodo) => nodo.id));
  for (const clave of Object.keys(estado.panelCache || {})) {
    if (clave.startsWith("nodo:") && !vivos.has(clave.slice(5)))
      delete estado.panelCache[clave];
  }
  const recordada = estado.panelSeleccionPorEtapa &&
    estado.panelSeleccionPorEtapa.trabajo;
  if (recordada && recordada.startsWith("nodo:") &&
      !vivos.has(recordada.slice(5)))
    delete estado.panelSeleccionPorEtapa.trabajo;
  const seleccion = estado.panelSeleccion;
  if (!seleccion || seleccion.tipo !== "nodo") return false;
  if (vivos.has(seleccion.id)) {
    seleccion.nombre = nodoDe(seleccion.id).nombre;
    return false;
  }
  const nombreFuera = seleccion.nombre;
  const modoPrevio = seleccion.modo;
  const tamano = estado.panelEstado || "recogido";
  const anterior = flujoAnterior || { nodos: [], conexiones: [] };
  let destino = null;
  for (const conexion of anterior.conexiones || []) {
    if (conexion.destino_id !== seleccion.id) continue;
    destino = nodoDe(conexion.origen_id);
    if (destino) break;
  }
  if (!destino) {
    const restantes = estado.flujo.nodos.filter((nodo) => !nodo.padre_id);
    destino = restantes[restantes.length - 1] ||
      estado.flujo.nodos[estado.flujo.nodos.length - 1] || null;
  }
  estado.panelSeleccion = null;
  estado.panelConsulta = null;
  estado.panelDatos = null;
  estado.panelError = "";
  estado.panelToken += 1;
  estado.panelCargando = false;
  estado.panelFocoOrigen = null;
  if (destino) {
    abrirPanel(destino, tamano, null, false, { cargar: false });
    if (modoPrevio) estado.panelSeleccion.modo = modoPrevio;
    const entrada = estado.panelCache["nodo:" + destino.id];
    if (entrada) { entrada.datos = null; entrada.error = ""; }
    estado.panelDatos = null;
    estado.panelError = "";
    estado.panelCargando = true;
    pintarPanelDatos();
    marcarSeleccionadosPanel();
    anunciar("«" + nombreFuera + "» ya no está en la mesa: el panel " +
      "enseña ahora «" + destino.nombre + "», que sí está.");
  } else {
    estado.panelEstado = "recogido";
    pintarPanelDatos();
    marcarSeleccionadosPanel();
    $("panel-datos-resumen").innerHTML = "";
    $("panel-datos-titulo").textContent = "Datos";
    $("panel-datos-estado").hidden = true;
    anunciar("«" + nombreFuera + "» ya no está en la mesa y no queda " +
      "ningún paso: sin selección, el panel de datos se ha ido.");
  }
  return true;
}

function limpiarSeleccionPanel(tipo, id) {
  const clave = tipo + ":" + id;
  delete estado.panelCache[clave];
  const etapa = ETAPA_DE_SELECCION[tipo];
  if (estado.panelSeleccionPorEtapa[etapa] === clave) {
    delete estado.panelSeleccionPorEtapa[etapa];
  }
  if (estado.panelSeleccion && claveSeleccionPanel(estado.panelSeleccion) === clave) {
    estado.panelSeleccion = null;
    estado.panelConsulta = null;
    estado.panelDatos = null;
    estado.panelError = "";
    estado.panelEstado = "recogido";
    estado.panelToken += 1;
    estado.panelCargando = false;
  }
  pintarPanelDatos();
  marcarSeleccionadosPanel();
}

function reiniciarPanelDatos() {
  estado.panelCache = {};
  estado.panelSeleccionPorEtapa = {};
  estado.panelSeleccion = null;
  estado.panelConsulta = null;
  estado.panelDatos = null;
  estado.panelError = "";
  estado.panelEstado = "recogido";
  estado.panelToken += 1;
  estado.panelCargando = false;
  estado.panelFocoOrigen = null;
  pintarPanelDatos();
}

/* Tras guardar un paso o recargar una fuente, el panel se pone al día. */
function refrescarPanelSiEs(tipo, id, nombreNuevo) {
  const clave = tipo + ":" + id;
  const entrada = estado.panelCache[clave];
  if (!entrada) return;
  if (nombreNuevo) entrada.seleccion.nombre = nombreNuevo;
  if (estado.panelSeleccion &&
      claveSeleccionPanel(estado.panelSeleccion) === clave) {
    cargarDatosPanel();
  }
}

function enfocarVerPanel() {
  const ver = $("panel-datos-ver");
  if (ver.offsetParent !== null) { ver.focus({ preventScroll: true }); return; }
  const vistazo = document.querySelector(
    '.panel-datos-barra [data-tamano-panel="vistazo"]');
  if (vistazo) vistazo.focus({ preventScroll: true });
}
function cambiarEstadoPanel(nuevo, opciones) {
  const opts = opciones || {};
  const anterior = estado.panelEstado;
  estado.panelEstado = nuevo;
  /* El tamano elegido con botones/asa/Escape se recuerda por
     etapa; recoger no deselecciona. */
  if (estado.panelSeleccion) {
    estado.panelTamanosPorEtapa[etapaPanelActual()] = nuevo;
    guardarAlturaPanel();
  }
  pintarPanelDatos();
  if (opts.enfocar === "ver") enfocarVerPanel();
  else if (opts.enfocar === "titulo") {
    $("panel-datos-titulo").focus({ preventScroll: true });
  }
  if (nuevo !== "recogido" && nuevo !== anterior && opts.cargar !== false &&
      estado.panelSeleccion) {
    cargarDatosPanel();
  }
}

/* Escape y Cerrar: bajar un nivel, nunca desaparecer. Al recoger, el foco
   vuelve a donde estaba (el nodo, el botón «Ver datos»…). */
function bajarNivelPanel(devolverFocoOrigen) {
  if (estado.panelEstado === "amplio") cambiarEstadoPanel("vistazo");
  else if (estado.panelEstado === "vistazo") {
    cambiarEstadoPanel("recogido", { cargar: false });
    if (devolverFocoOrigen) {
      const origen = resolverFocoOrigenPanel();
      if (origen) enfocarRetornoPanel(origen);
      else enfocarVerPanel();
    }
  }
}
function cerrarPanel(devolverFoco) { bajarNivelPanel(devolverFoco); }

/* Retorno del panel: en la lista, enfocar y dejar entero a la
   vista sobre el panel recogido; fuera, como siempre. */
function enfocarRetornoPanel(elemento) {
  if (typeof listaPasosVisible !== "undefined" && listaPasosVisible &&
      $("lista-pasos-trabajo") &&
      $("lista-pasos-trabajo").contains(elemento)) {
    enfocarLista(elemento);
    return;
  }
  elemento.focus({ preventScroll: true });
}
function resolverFocoOrigenPanel(seleccionPrevia) {
  const guardado = estado.panelFocoOrigen;
  /* Guardado solo si sigue vivo y visible: el nodo del lienzo
     oculto en vista Lista enfocaba a BODY. */
  if (guardado && document.contains(guardado) &&
      guardado.getClientRects().length) return guardado;
  const seleccion = estado.panelSeleccion || seleccionPrevia;
  if (!seleccion) return null;
  if (seleccion.tipo === "nodo") {
    if (typeof listaPasosVisible !== "undefined" && listaPasosVisible) {
      return controlListaEquivalente(
          { accion: "seleccionar", id: seleccion.id }) ||
        controlListaEquivalente(
          { accion: "ver-datos", id: seleccion.id });
    }
    return document.querySelector('[data-nodo=\"' + CSS.escape(String(seleccion.id)) + '\"]');
  }
  if (seleccion.tipo === "fuente") {
    return document.querySelector('[data-ver-fuente="' + seleccion.id + '"]');
  }
  return document.querySelector('[data-ver-salida="' + seleccion.id + '"]');
}

function marcarSeleccionadosPanel() {
  const seleccion = estado.panelSeleccion;
  document.querySelectorAll(".nodo").forEach((elemento) => {
    elemento.classList.toggle("seleccionado",
      (Boolean(seleccion) && seleccion.tipo === "nodo" &&
        seleccion.id === elemento.dataset.nodo) ||
      estado.nodosSeleccionados.includes(elemento.dataset.nodo));
  });
  document.querySelectorAll("[data-fuente]").forEach((tarjeta) => {
    tarjeta.classList.toggle("seleccionada-panel", Boolean(seleccion) &&
      seleccion.tipo === "fuente" && seleccion.id === tarjeta.dataset.fuente);
  });
  document.querySelectorAll("[data-salida-pestana]").forEach((tarjeta) => {
    tarjeta.classList.toggle("seleccionada-panel", Boolean(seleccion) &&
      seleccion.tipo === "salida" &&
      seleccion.id === tarjeta.dataset.salidaPestana);
  });
}

/* ---------- Carga de datos del panel ---------- */

function rutaDatosPanel(seleccion) {
  const base = "/api/proyectos/" + encodeURIComponent(estado.proyectoId);
  if (seleccion.tipo === "fuente") {
    return base + "/fuentes/" + encodeURIComponent(seleccion.id) + "/filas";
  }
  if (seleccion.tipo === "nodo") {
    return base + "/nodos/" + encodeURIComponent(seleccion.id) + "/vista-previa";
  }
  return base + "/salidas/" + encodeURIComponent(seleccion.id);
}

/* Contrato del servidor, con red de seguridad si falta algún campo. */
function normalizarDatosPanel(datos, seleccion) {
  const consulta = estado.panelConsulta;
  const columnas = datos.columnas || seleccion.columnasLocales || [];
  let filasPanel = datos.filas_panel;
  if (!Array.isArray(filasPanel)) {
    filasPanel = (datos.filas || []).map((fila, indice) => ({
      numero: (datos.desde || 0) + indice + 1, valores: fila,
      es_error: false, columnas_malas: [], motivo: "",
    }));
  }
  const total = datos.total !== undefined ? datos.total : filasPanel.length;
  const limite = estado.panelEstado === "amplio" ? consulta.tamano : 15;
  const totalErrores = datos.total_filas_error || 0;
  return {
    nombre: datos.nombre || seleccion.nombre,
    origen: datos.origen || "",
    estadoDatos: datos.estado_datos || null,
    columnas: columnas,
    filasPanel: filasPanel,
    total: total,
    totalGeneral: datos.total_general !== undefined ? datos.total_general : total,
    totalFilasError: totalErrores,
    totalFilasErrorGeneral: datos.total_filas_error_general !== undefined
      ? datos.total_filas_error_general : totalErrores,
    desde: datos.desde || 0,
    mostrando: datos.mostrando !== undefined
      ? datos.mostrando : filasPanel.length,
    pagina: datos.pagina || consulta.pagina,
    paginas: datos.paginas || Math.max(1, Math.ceil(total / limite)),
    totales: datos.totales || null,
    avisos: datos.avisos || [],
    avisosTotales: datos.avisos_totales || [],
    sugerencias: datos.sugerencias || [],
    correcciones: datos.correcciones || [],
    filasError: datos.filas_error || [],
    descartadas: datos.descartadas || 0,
    apartadasDescartadas: datos.apartadas_descartadas || [],
  };
}

async function cargarDatosPanel(opciones) {
  /* Nunca pedir datos de un paso que ya no
     esta; la seleccion se sanea y se carga el que si esta. */
  if (estado.panelSeleccion && estado.panelSeleccion.tipo === "nodo" &&
      estado.flujo && !nodoDe(estado.panelSeleccion.id)) {
    sanearSeleccionPanelTrasFlujo();
    if (!estado.panelSeleccion) return;
  }
  const seleccion = estado.panelSeleccion;
  if (!seleccion || !estado.proyectoId) return;
  const consulta = estado.panelConsulta;
  const token = (estado.panelToken += 1);
  estado.panelCargando = true;
  estado.panelError = "";
  pintarPanelDatos();
  const amplio = estado.panelEstado === "amplio";
  const parametros = new URLSearchParams();
  parametros.set("limite", String(amplio ? consulta.tamano : 15));
  parametros.set("desde",
    String(amplio ? (consulta.pagina - 1) * consulta.tamano : 0));
  if (consulta.buscar.trim()) parametros.set("buscar", consulta.buscar.trim());
  if (consulta.soloErrores) parametros.set("solo_errores", "1");
  if (consulta.ordenar) {
    parametros.set("ordenar", consulta.ordenar);
    parametros.set("direccion", consulta.direccion);
  }
  if (consulta.columnaTotal) parametros.set("columna_total", consulta.columnaTotal);
  if (seleccion.tipo === "nodo" && seleccion.modo === "muestra") {
    parametros.set("modo", "muestra");
    parametros.set("tamano_muestra", String(tamanoMuestra()));
  }
  try {
    const respuesta = await api(rutaDatosPanel(seleccion) + "?" + parametros);
    if (token !== estado.panelToken) return; /* llegó una petición más nueva */
    const datos = normalizarDatosPanel(respuesta || {}, seleccion);
    const entrada = estado.panelCache[claveSeleccionPanel(seleccion)];
    if (entrada) { entrada.datos = datos; entrada.error = ""; }
    estado.panelDatos = datos;
    seleccion.nombre = datos.nombre;
    estado.panelCargando = false;
    /* Columna de totales por defecto: primera numérica o primera. Si el
       servidor no trajo totales de esa columna, se piden una sola vez. */
    let pedirOtraVez = false;
    if (datos.columnas.length &&
        !datos.columnas.some((c) => c.nombre === consulta.columnaTotal)) {
      consulta.columnaTotal =
        consultaPanelPorDefecto(datos.columnas).columnaTotal;
      pedirOtraVez = estado.panelEstado !== "recogido";
    } else if (estado.panelEstado !== "recogido" && consulta.columnaTotal &&
        (!datos.totales || datos.totales.columna !== consulta.columnaTotal)) {
      pedirOtraVez = true;
    }
    if (estado.panelEstado === "amplio" && consulta.pagina > datos.paginas) {
      consulta.pagina = datos.paginas;
      if (!datos.mostrando && datos.total > 0) pedirOtraVez = true;
    }
    pintarPanelDatos();
    if (pedirOtraVez && !(opciones && opciones.interno)) {
      cargarDatosPanel({ interno: true });
    }
  } catch (error) {
    if (token !== estado.panelToken) return;
    estado.panelCargando = false;
    estado.panelError = error.message;
    const entrada = estado.panelCache[claveSeleccionPanel(seleccion)];
    if (entrada) entrada.error = error.message;
    pintarPanelDatos();
  }
}

/* ---------- Formato español de valores ---------- */

function formatearNumeroPanel(valor, columna) {
  /* La columna «valor p» de correlación/regresión: un valor p nunca
     es exactamente cero, así que por debajo de 0,001 se enseña
     «< 0,001», igual que en las cifras y supuestos del banco. */
  if (columna && columna.nombre === "valor p" &&
      Number.isFinite(Number(valor)) &&
      Number(valor) >= 0 && Number(valor) < 0.001) return "< 0,001";
  /* Porcentaje: puntos porcentuales con coma y signo, dos decimales
     como mucho y sin ceros de relleno (28,5 %; 76,92 %; 30 %). */
  if (columna && columna.tipo === "duracion" &&
      Number.isFinite(Number(valor))) {
    const total = Math.round(Math.abs(Number(valor)) * 60);
    const signo = Number(valor) < 0 ? "-" : "";
    const h = Math.floor(total / 3600), m = Math.floor(total % 3600 / 60), seg = total % 60;
    return signo + h + ":" + String(m).padStart(2, "0") +
      (seg ? ":" + String(seg).padStart(2, "0") : "");
  }
  if (columna && columna.tipo === "porcentaje" &&
      Number.isFinite(Number(valor))) {
    return new Intl.NumberFormat("es-ES", { useGrouping: "always",
      minimumFractionDigits: 0, maximumFractionDigits: 2,
    }).format(Number(valor)) + " %";
  }
  /* Sin ruido binario: 89719.660000000000406 se enseña 89.719,66.
     Misma regla que la descarga: redondeo a 10 decimales. */
  const numero = Number(valor);
  if (Number.isFinite(numero)) valor = Math.round(numero * 1e10) / 1e10;
  const texto = String(valor);
  let decimales = 0;
  if (/^-?\d+\.\d+$/.test(texto)) decimales = texto.split(".")[1].length;
  else if (typeof valor === "number" && !Number.isInteger(valor)) {
    decimales = Math.min(10, (texto.split(".")[1] || "").length);
  }
  /* Una columna «número» se lee como importe: 120,50 y 1.240,00. Si el
     valor trae más decimales, se conservan todos. */
  const minimo = columna && columna.tipo === "numero"
    ? Math.max(2, decimales) : decimales;
  return new Intl.NumberFormat("es-ES", { useGrouping: "always",
    minimumFractionDigits: minimo,
    maximumFractionDigits: Math.max(minimo, decimales),
  }).format(Number(valor));
}

function formatearValorPanel(valor, columna, esMala) {
  if (valor === null || valor === undefined || valor === "") return "—";
  if (esMala) return String(valor); /* el error se ve tal cual llegó */
  const tipo = columna ? columna.tipo : "";
  if (valor === true || (tipo === "si_no" &&
      (valor === 1 || valor === "sí" || valor === "si"))) return "sí";
  if (valor === false || (tipo === "si_no" &&
      (valor === 0 || valor === "no"))) return "no";
  if (typeof valor === "number" && Number.isFinite(valor)) {
    return formatearNumeroPanel(valor, columna);
  }
  if (tipo === "porcentaje" && typeof valor === "string" &&
      /^-?\d+([.,]\d+)?\s*%$/.test(valor.trim())) {
    return formatearNumeroPanel(
      valor.trim().replace(/\s*%$/, "").replace(",", "."), columna);
  }
  if (esColumnaNumerica(columna) && typeof valor === "string" &&
      /^-?\d+(\.\d+)?$/.test(valor.trim())) {
    return formatearNumeroPanel(valor.trim(), columna);
  }
  if (typeof valor === "string" && (tipo === "fecha" || tipo === "fecha_hora")) {
    const conZona = /(Z|[+-]\d{2}:?\d{2})$/.test(valor.trim());
    if (conZona) {
      const fecha = new Date(valor);
      if (!isNaN(fecha)) {
        return fecha.toLocaleString("es-ES", {
          timeZone: "Europe/Madrid", day: "2-digit", month: "2-digit",
          year: "numeric",
          ...(tipo === "fecha_hora"
            ? { hour: "2-digit", minute: "2-digit" } : {}),
        }).replace(",", "");
      }
    }
    const partes = valor.trim().match(
      /^(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2}))?/);
    if (partes) {
      const base = partes[3] + "/" + partes[2] + "/" + partes[1];
      return tipo === "fecha_hora" && partes[4]
        ? base + " " + partes[4] + ":" + partes[5] : base;
    }
  }
  if (tipo === "hora" && typeof valor === "string") {
    const hora = valor.trim().match(/^(\d{2}):(\d{2})/);
    if (hora) return hora[1] + ":" + hora[2];
  }
  if (typeof valor === "object") return JSON.stringify(valor);
  if (typeof valor === "number" && Number.isFinite(valor)) {
    return String(Math.round(valor * 1e10) / 1e10);
  }
  return String(valor);
}

/* ---------- Pintado del panel ---------- */

function textoContadorPanel() {
  const datos = estado.panelDatos;
  const consulta = estado.panelConsulta;
  if (estado.panelError) return "No se han podido cargar los datos.";
  if (!datos) return estado.panelCargando ? "Cargando…" : "";
  let texto;
  if (!datos.mostrando) {
    texto = "Viendo 0 de " + numeroAgrupado(datos.total) + " filas";
  } else {
    texto = "Viendo " + numeroAgrupado(datos.desde + 1) + "–" +
      numeroAgrupado(datos.desde + datos.mostrando) + " de " +
      numeroAgrupado(datos.total) + " filas";
  }
  if (consulta && (consulta.buscar.trim() || consulta.soloErrores)) {
    texto += consulta.buscar.trim()
      ? (consulta.soloErrores
          ? " que coinciden y tienen errores" : " que coinciden")
      : " con errores";
    texto += " · " + numeroAgrupado(datos.totalGeneral) + " en total";
  }
  if (datos.descartadas) {
    texto += " · " + numeroAgrupado(datos.descartadas) + " descartadas";
  }
  if (estado.panelCargando) texto += " · actualizando…";
  return texto;
}

/* Cuentas en el panel con la forma de la decision y datos
   reales: entraron = usadas/agrupadas + apartadas con motivo,
   salieron/grupos reales, sin total automatico. Sin ejecucion no
   hay cuenta inventada y la muestra se etiqueta como muestra. */
function infoCuentasPanel() {
  const datos = estado.panelDatos;
  const seleccion = estado.panelSeleccion;
  if (!datos || !seleccion) return null;
  /* Sin cuenta de un paso fuera de la mesa. */
  if (seleccion.tipo === "nodo" && estado.flujo &&
      !nodoDe(seleccion.id)) return null;
  const consulta = estado.panelConsulta;
  const coletillaConsulta = consulta &&
      (consulta.buscar.trim() || consulta.soloErrores)
    ? " (cuentas de todo el conjunto; lo que se ve lo dice el contador)"
    : "";
  if (seleccion.tipo === "nodo" && seleccion.modo === "muestra") {
    const total = datos.totalGeneral;
    const errores = datos.totalFilasErrorGeneral;
    return { apartadas: errores,
      fraseApartadas: numeroAgrupado(errores) +
        (errores === 1 ? " con error" : " con error"),
      texto: "Cuentas de la muestra (no es el resultado completo): " +
        numeroAgrupado(total) + " = " +
        numeroAgrupado(total - errores) + " sin error + " +
        numeroAgrupado(errores) + " con error · cuadra" +
        coletillaConsulta };
  }
  if (seleccion.tipo === "nodo") {
    const nodo = nodoDe(seleccion.id);
    const vigencia = estado.ejecucion && estado.ejecucion.datos &&
      estado.ejecucion.datos.nodos
      ? estado.ejecucion.datos.nodos[seleccion.id] : null;
    const cuentas = cuentasDeVigencia(vigencia);
    if (!cuentas) {
      /* Paso de dentro ya ejecutado pero sin cuentas guardadas
         (ejecución anterior a guardarlas): nunca decir que no se
         ha ejecutado junto a «✓ Ejecutado y al día». */
      if (nodo && nodo.padre_id && vigencia &&
          ["actual", "parcial", "cambios_sin_ejecutar"]
            .includes(vigencia.codigo)) {
        return { apartadas: 0, fraseApartadas: "",
          texto: "Este paso se ejecutó dentro de su caja. " +
            "Vuelve a ejecutar y aquí verás su cuenta." };
      }
      return { apartadas: 0, fraseApartadas: "",
        texto: "Sin cuenta del resultado todavía: este paso no se " +
          "ha ejecutado. La muestra solo sirve para preparar." };
    }
    const agrupa = nodo && nodo.accion === "agrupar_resumir";
    const usadas = agrupa ? "agrupadas" : "usadas";
    const fraseApartadas = numeroAgrupado(cuentas.apartadas) +
      (cuentas.apartadas === 1
        ? " apartada con motivo" : " apartadas con motivo");
    let texto = (vigencia.codigo === "actual"
        ? "Cuentas del paso: " : "Cuentas de la última ejecución del paso: ") +
      numeroAgrupado(cuentas.entraron) + " entraron = " +
      numeroAgrupado(cuentas.usadas) + " " + usadas + " + " +
      fraseApartadas + " · " +
      (agrupa
        ? "resultado en " + numeroAgrupado(cuentas.salieron) +
          (cuentas.salieron === 1 ? " grupo" : " grupos")
        : "salieron " + numeroAgrupado(cuentas.salieron)) +
      " · cuadra";
    if (vigencia.codigo === "cambios_sin_ejecutar")
      texto += " · cambios sin ejecutar";
    return { apartadas: cuentas.apartadas, fraseApartadas,
      conError: cuentas.errores,
      texto: texto + coletillaConsulta };
  }
  const total = datos.totalGeneral;
  const errores = datos.totalFilasErrorGeneral;
  if (seleccion.tipo === "salida" && total === 0 &&
      (datos.estadoDatos || {}).codigo === "sin_ejecutar") {
    return { apartadas: 0, fraseApartadas: "",
      texto: "Sin ejecutar todavía: aún no hay filas de esta " +
        "salida que contar." };
  }
  const buenas = total - errores;
  let texto = errores > 0
    ? "Cuentas: " + numeroAgrupado(total) + " = " +
      numeroAgrupado(buenas) + " sin error + " +
      numeroAgrupado(errores) + " con error"
    : "Cuentas: " + numeroAgrupado(total) +
      (total === 1 ? " fila, sin error" : " filas, todas sin error");
  texto += " · cuadra";
  if (datos.descartadas) {
    texto += " · " + numeroAgrupado(datos.descartadas) +
      (datos.descartadas === 1
        ? " apartada fuera de este conjunto"
        : " apartadas fuera de este conjunto");
  }
  return { apartadas: errores,
    fraseApartadas: numeroAgrupado(errores) + " con error",
    texto: texto + coletillaConsulta };
}
function textoCuentasPanel() {
  const info = infoCuentasPanel();
  return info ? info.texto : "";
}
/* Apartadas al tocar: la frase de apartadas es boton y lleva al
   detalle de filas con su motivo, sin inventar el motivo. */
function cuentasPanelHtml() {
  const info = infoCuentasPanel();
  if (!info) return "";
  let html = escapar(info.texto).replace("· cuadra",
    '· <span class="cuadra">✓ cuadra</span>');
  if (info.apartadas > 0 && info.fraseApartadas) {
    html = html.replace(escapar(info.fraseApartadas),
      '<button type="button" class="apartadas-tocar" ' +
      'data-apartadas-tocar aria-label="Ver el detalle de las ' +
      'filas apartadas, con su motivo">' +
      escapar(info.fraseApartadas) + " · ver detalle</button>");
  }
  return html;
}

function textoTotalesPanel(corto) {
  const datos = estado.panelDatos;
  const consulta = estado.panelConsulta;
  if (!datos || !consulta) return "";
  const totales = datos.totales;
  if (!totales) {
    return estado.panelCargando ? "Calculando totales…" : "";
  }
  const columna = datos.columnas.find(
    (c) => c.nombre === totales.columna) ||
    { nombre: totales.columna, tipo: "numero" };
  const alcance = consulta.buscar.trim() || consulta.soloErrores
    ? "En las filas que coinciden: " : "En todas las filas: ";
  /* La cifra siempre nombra su columna: en vistazo el selector
     vive en el pie de amplio y sin nombre no dice de que es. */
  return alcance + "de «" + totales.columna + "»: " +
    "cuenta " + numeroAgrupado(totales.cuenta || 0) +
    " · suma " + (totales.suma === null || totales.suma === undefined
      ? "—" : formatearNumeroPanel(totales.suma, columna)) +
    " · media " + (totales.media === null || totales.media === undefined
      ? "—" : columna.tipo === "porcentaje" || columna.tipo === "duracion"
        ? formatearNumeroPanel(totales.media, columna)
        : new Intl.NumberFormat("es-ES", { useGrouping: "always",
            minimumFractionDigits: 2, maximumFractionDigits: 4,
          }).format(Number(totales.media))) +
    ((datos.avisosTotales || []).length
      ? (corto
          ? " ⚠ suma y media no calculadas: hay valores que no " +
            "encajan y no se enseña una cifra parcial"
          : " ⚠ " + datos.avisosTotales.join(" ")) : "");
}

/* Banda de error arriba: aviso claro con icono y palabra, la
   primera fila que falla y su motivo; debajo los datos mandan.
   Vacio si no hay error: sin banda y sin vista del error. */
function textoBandaErrorPanel() {
  const datos = estado.panelDatos;
  const seleccion = estado.panelSeleccion;
  if (estado.panelError && datos) {
    return "Error al actualizar los datos de «" + seleccion.nombre +
      "»: " + estado.panelError +
      " Se siguen viendo debajo los datos anteriores.";
  }
  if (!datos) return "";
  const consulta = estado.panelConsulta;
  const numErrores = consulta && consulta.buscar.trim()
    ? datos.totalFilasError : datos.totalFilasErrorGeneral;
  if (!(numErrores > 0)) return "";
  let detalle = "";
  const primera = datos.filasPanel.find((fila) => fila.es_error);
  if (primera) {
    detalle = " · fila " + numeroAgrupado(primera.numero) +
      (primera.motivo
        ? ": " + primera.motivo.replace(/\.+$/, "") : "");
  } else if (datos.filasError && datos.filasError.length) {
    const motivo = datos.filasError[0].motivo;
    if (motivo) detalle = " · " + motivo.replace(/\.+$/, "");
  }
  let texto = "Error en " + numeroAgrupado(numErrores) +
    (numErrores === 1 ? " fila" : " filas") + detalle +
    ". Los datos siguen debajo y mandan: la fila con error no " +
    "se inventa ni se esconde, y ninguna suma la da por buena.";
  if (consulta && consulta.soloErrores) {
    texto += " Estás viendo solo las filas con errores; pulsa " +
      "«Todas» para ver todas las filas.";
  }
  return texto;
}
