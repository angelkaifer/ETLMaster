"use strict";
function actualizarVisibilidadParametros() {
  actualizarComprobacionesDatos();
  const accion = estado.accionEditando;
  if (!accion) return;
  const reglas = VISIBILIDAD_PARAMETRO[accion.id] || {};
  for (const [clave, regla] of Object.entries(reglas)) {
    const campo = document.querySelector(
      '[data-param-campo="' + CSS.escape(clave) + '"]');
    if (!campo) continue;
    /* Una regla es [control, valores] o varias a la vez (todas). */
    const condiciones = Array.isArray(regla[0]) ? regla : [regla];
    campo.hidden = !condiciones.every(([claveControl, valores]) => {
      const control = document.querySelector(
        '[data-param="' + CSS.escape(claveControl) + '"]');
      if (!control) return false;
      const actual = control.type === "checkbox" ? control.checked
        : control.value;
      return Array.isArray(valores)
        ? valores.includes(actual) : actual === valores;
    });
  }
}

/* ---------- editor por pasos, solo completo ---------- */
function rescatarCamposEditor() {
  const form = $("formulario-nodo");
  const nombre = $("campo-nombre-editor");
  if (nombre && nombre.parentElement !== form) {
    nombre.hidden = true;
    form.insertBefore(nombre, $("nodo-parametros"));
  }
  const frase = $("nodo-frase");
  if (frase && frase.parentElement !== form)
    form.insertBefore(frase, $("nodo-previa"));
  const quitar = document.querySelector(".zona-quitar-paso");
  if (quitar && quitar.parentElement !== form) form.appendChild(quitar);
}
/* Al cerrar el editor o cambiar de proyecto no queda panel
   fantasma: sin nodo, sin borrador, sin parametros, sin previa y
   sin textos del paso o proyecto anterior. El dialogo cerrado,
   ademas, nunca se ve ni entra en el flujo (CSS :not([open])). */
function limpiarEstadoEditorNodo() {
  const dialogo = $("dialogo-nodo");
  if (dialogo.open) {
    estado.focoAlCerrar = null;
    dialogo.close();
  }
  estado.editorToken = (estado.editorToken || 0) + 1;
  clearTimeout(estado.previaTemporizador);
  estado.previaTemporizador = null;
  estado.previaToken += 1;
  estado.nodoEditando = null;
  estado.borradorNodo = null;
  estado.errorCodigoPythonEditor = null;
  estado.accionEditando = null;
  estado.fotoFormularioNodo = null;
  estado.faltasEditor = [];
  estado.pasosEditor = [];
  estado.pasoEditorActual = 0;
  estado.previaDatosEditor = null;
  estado.columnasEntrada = { 0: null, 1: null };
  estado.filasEntrada = { 0: null, 1: null };
  estado.totalesEntrada = { 0: null, 1: null };
  estado.borradorPuertosCaja = null;
  rescatarCamposEditor();
  limpiarErroresDialogo();
  $("dialogo-nodo-titulo").textContent = "Editar paso";
  $("dialogo-nodo-disco").textContent = "Σ";
  $("dialogo-nodo-ayuda-breve").textContent = "";
  $("dialogo-nodo-descripcion").hidden = true;
  $("dialogo-nodo-descripcion").textContent = "";
  $("dialogo-nodo-ejemplo-union").hidden = true;
  $("dialogo-nodo-retirado").hidden = true;
  $("dialogo-nodo-retirado").textContent = "";
  $("resumen-error-editor").hidden = true;
  $("resumen-error-detalle").innerHTML = "";
  $("pasos-editor").innerHTML = "";
  $("campo-nombre-editor").hidden = true;
  $("nodo-nombre").value = "";
  $("nodo-nombre-ayuda").hidden = true;
  $("nodo-nombre-ayuda").textContent = "";
  $("nodo-parametros").innerHTML = "";
  $("nodo-frase").hidden = true;
  $("nodo-frase").textContent = "";
  $("nodo-previa").hidden = true;
  $("nodo-previa-resumen").innerHTML = "";
  $("nodo-previa-detalle").innerHTML = "";
  mensaje("mensaje-nodo", "", "exito");
  $("solo-completo-editor").hidden = false;
  $("porque-aplicar").hidden = true;
  $("porque-aplicar").textContent = "";
  $("nodo-guardar").textContent = "Aplicar paso";
  $("nodo-guardar").disabled = true;
}
function etiquetaPasoEditor(accion, parametro) {
  if (accion && accion.id === "agrupar_resumir" &&
      parametro.clave === "medidas") return "Qué sumar";
  return parametro.etiqueta;
}
function resumenValorPaso(clave, parametros, parametro) {
  const valor = parametros ? parametros[clave] : undefined;
  if (Array.isArray(valor)) {
    if (!valor.length) return "sin elegir";
    if (typeof valor[0] === "object")
      return valor.length + (valor.length === 1 ? " fila" : " filas");
    return valor.join(", ");
  }
  if (clave === "medidas" && Array.isArray(valor) && valor.length)
    return valor.map((m) => m.campo || "filas").join(", ");
  if (valor === true) return "sí";
  if (valor === false) return "no";
  if (valor === undefined || valor === null || valor === "")
    return "sin elegir";
  const opcion = parametro && (parametro.opciones || []).find(
    (o) => o.valor === valor);
  if (opcion) return recortar(opcion.etiqueta, 42);
  return recortar(String(valor), 42);
}
function montarPasosEditor(nodo, accion) {
  rescatarCamposEditor();
  const zona = $("nodo-parametros");
  const pasos = [];
  const especiales = {
    repetir_por_cada: "Configurar la caja",
    mapear: "Dónde va cada columna",
    seleccionar_renombrar: "Columnas que se quedan",
  };
  if (accion && especiales[accion.id]) {
    const seccion = document.createElement("section");
    seccion.className = "seccion-paso-editor";
    seccion.dataset.pasoClave = "configurar";
    seccion.innerHTML = "<h3>" + especiales[accion.id] + "</h3>";
    while (zona.firstChild) seccion.appendChild(zona.firstChild);
    zona.appendChild(seccion);
    pasos.push({ clave: "configurar", etiqueta: especiales[accion.id],
      seccion });
  } else if (accion) {
    const visibles = parametrosVisibles(accion);
    const hijos = [...zona.children];
    hijos.forEach((hijo, indice) => {
      const parametro = visibles[indice] || {};
      const clave = hijo.dataset.paramCampo || hijo.dataset.editorClave ||
        parametro.clave || ("paso-" + indice);
      const definicion = visibles.find((x) => x.clave === clave) ||
        parametro;
      const seccion = document.createElement("section");
      seccion.className = "seccion-paso-editor";
      seccion.dataset.pasoClave = clave;
      const titulo = document.createElement("h3");
      titulo.textContent = "Paso " + (indice + 1) + " · " +
        etiquetaPasoEditor(accion, definicion) +
        (definicion.opcional ? " (opcional)" : "");
      seccion.appendChild(titulo);
      if (definicion.tipo === "columnas" || definicion.tipo === "columna" ||
          definicion.clave === "medidas") {
        const ayuda = document.createElement("p");
        ayuda.className = "ayuda-paso-editor";
        ayuda.textContent = definicion.clave === "medidas"
          ? "Tipo en llano: texto · número · fecha. Marca qué se suma."
          : "Columnas en lista, con su tipo en llano y buscador.";
        seccion.appendChild(ayuda);
      }
      zona.insertBefore(seccion, hijo);
      seccion.appendChild(hijo);
      pasos.push({ clave, etiqueta: etiquetaPasoEditor(accion, definicion),
        seccion, parametro: definicion });
    });
  }
  const revisar = document.createElement("section");
  revisar.className = "seccion-paso-editor";
  revisar.dataset.pasoClave = "revisar";
  revisar.innerHTML = "<h3>Revisar</h3>" +
    '<p class="ayuda-paso-editor">La previa del pie enseña la tabla ' +
    "resultante tal cual quedará. Todavía no se ha aplicado nada.</p>" +
    '<div id="revisar-editor"></div>';
  zona.appendChild(revisar);
  const nombre = $("campo-nombre-editor");
  if (nombre) {
    nombre.hidden = false;
    revisar.appendChild(nombre);
  }
  const frase = $("nodo-frase");
  if (frase) revisar.appendChild(frase);
  const quitar = document.querySelector(".zona-quitar-paso");
  if (quitar) revisar.appendChild(quitar);
  pasos.push({ clave: "revisar", etiqueta: "Revisar", seccion: revisar });
  estado.pasosEditor = pasos;
  const faltas = faltasEditor();
  const primeraFalta = pasos.findIndex((paso) =>
    faltas.some((falta) => falta.clave === paso.clave));
  estado.pasoEditorActual = primeraFalta >= 0 ? primeraFalta : 0;
  pintarPasosEditor();
  mostrarPasoEditor(estado.pasoEditorActual, false);
  actualizarEstadoEditor();
}
function faltasEditor() {
  const nodo = estado.nodoEditando;
  if (!nodo) return [];
  const parametros = nodo.tipo === "accion" || nodo.tipo === "repetir"
    ? leerParametros(estado.borradorNodo || nodo) : {};
  return validarDialogo(nodo, estado.accionEditando, parametros,
    { marcar: false });
}
function pintarPasosEditor() {
  const lista = $("pasos-editor");
  const pasos = estado.pasosEditor || [];
  lista.innerHTML = pasos.map((paso, indice) =>
    '<li><button type="button" class="paso-editor-boton" ' +
    'data-paso-editor="' + indice + '">' +
    '<span class="marca-paso" aria-hidden="true">' + (indice + 1) +
    '</span><span class="textos-paso"><strong>' +
    escapar(paso.etiqueta) + '</strong>' +
    '<span class="sub-paso"></span></span></button></li>').join("");
  lista.querySelectorAll("[data-paso-editor]").forEach((boton) =>
    boton.addEventListener("click", () =>
      mostrarPasoEditor(Number(boton.dataset.pasoEditor), true)));
}
/* El control que la persona ve y puede enfocar para un campo:
   el desplegable sincronizado nunca es destino de foco ni de
   marca; manda su buscador y se marca su selector. */
function resolverControlEditor(control) {
  if (!control) return { foco: null, marca: null };
  if (control.classList && control.classList.contains("oculto-columna")) {
    const selector = control.closest("[data-selector-columnas]");
    const foco = selector
      ? selector.querySelector("[data-buscar-columnas]") ||
        selector.querySelector("input[type=radio], input[type=checkbox]")
      : null;
    return { foco: foco || control, marca: selector || foco || control };
  }
  if (control.tagName === "DIV" || control.tagName === "FIELDSET") {
    const foco = control.querySelector("[data-buscar-columnas]") ||
      control.querySelector(
        "input:not([type=hidden]):not(.oculto-columna), " +
        "select:not(.oculto-columna), textarea");
    return { foco: foco || control, marca: control };
  }
  return { foco: control, marca: control };
}
function mostrarPasoEditor(indice, enfocar) {
  const pasos = estado.pasosEditor || [];
  if (!pasos.length) return;
  estado.pasoEditorActual = Math.max(0, Math.min(indice, pasos.length - 1));
  pasos.forEach((paso, i) => {
    paso.seccion.hidden = i !== estado.pasoEditorActual;
  });
  actualizarEstadoEditor();
  if (enfocar) {
    $("nodo-parametros").scrollTop = 0;
    $("dialogo-nodo").scrollTop = 0;
    const seccion = pasos[estado.pasoEditorActual].seccion;
    const destino = seccion.querySelector("[data-buscar-columnas]") ||
      seccion.querySelector(
        'select:not(.oculto-columna), textarea, ' +
        'input:not([type="hidden"]):not(.oculto-columna)') ||
      seccion.querySelector(
        "button:not([disabled]):not([data-anadir-fila])" +
        ":not(#anadir-medida)");
    if (destino) destino.focus({ preventScroll: true });
  }
}
function irAFaltaEditor(falta) {
  const pasos = estado.pasosEditor || [];
  const indice = pasos.findIndex((paso) => paso.clave === falta.clave);
  if (indice >= 0) mostrarPasoEditor(indice, false);
  /* Foco al campo que falta, nunca a «Añadir…»: el control de la
     falta ya viene resuelto a lo visible; si no, primer campo del
     paso sin contar los botones de añadir. */
  let destino = resolverControlEditor(falta.control).foco;
  if (!destino || !destino.isConnected || destino.offsetParent === null) {
    const seccion = pasos[estado.pasoEditorActual]
      ? pasos[estado.pasoEditorActual].seccion : null;
    destino = seccion ? seccion.querySelector(
      "[data-buscar-columnas], " +
      'input:not([type="hidden"]):not(.oculto-columna), ' +
      "select:not(.oculto-columna), textarea") : null;
  }
  if (destino && destino.focus) {
    destino.focus({ preventScroll: true });
    const zona = $("nodo-parametros");
    const rectZona = zona.getBoundingClientRect();
    const rect = destino.getBoundingClientRect();
    if (rect.top < rectZona.top || rect.bottom > rectZona.bottom)
      zona.scrollTop += rect.top - rectZona.top - 12;
    $("dialogo-nodo").scrollTop = 0;
  }
}
function actualizarEstadoEditor() {
  const nodo = estado.nodoEditando;
  if (!nodo || !$("dialogo-nodo").open) return;
  const parametros = nodo.tipo === "accion" || nodo.tipo === "repetir"
    ? leerParametros(estado.borradorNodo || nodo) : {};
  const faltas = validarDialogo(nodo, estado.accionEditando, parametros,
    { marcar: false });
  estado.faltasEditor = faltas;
  /* Marca en sitio, en vivo: aria-invalid y error junto al campo
     que falta; al corregirlo, la siguiente pasada lo limpia. */
  limpiarErroresDialogo();
  for (const falta of faltas)
    marcarErrorCampo(falta.idError, falta.texto, falta.marca || falta.control);
  const resumen = $("resumen-error-editor");
  resumen.hidden = !faltas.length;
  if (faltas.length) {
    $("resumen-error-titulo").textContent = faltas.length === 1
      ? "Falta completar el paso" : "Faltan cosas para completar el paso";
    $("resumen-error-detalle").innerHTML = "<ul>" + faltas.map((falta, i) =>
      '<li><button type="button" class="enlace-falta" ' +
      'data-falta-editor="' + i + '">' + escapar(falta.texto) +
      "</button></li>").join("") + "</ul>";
    $("resumen-error-detalle").querySelectorAll("[data-falta-editor]")
      .forEach((boton) => boton.addEventListener("click", () =>
        irAFaltaEditor(faltas[Number(boton.dataset.faltaEditor)])));
  }
  const guardar = $("nodo-guardar");
  const frenoCodigo = estado.accionEditando &&
    estado.accionEditando.id === "mi_codigo_python" &&
    estado.errorCodigoPythonEditor &&
    estado.errorCodigoPythonEditor.nodoId === nodo.id &&
    estado.errorCodigoPythonEditor.codigo ===
      String(parametros.codigo || "");
  guardar.disabled = faltas.length > 0 || Boolean(frenoCodigo);
  const porque = $("porque-aplicar");
  porque.hidden = !faltas.length && !frenoCodigo;
  porque.textContent = faltas.length
    ? "«Aplicar paso» se enciende cuando esté completo: " +
      faltas[0].texto
    : frenoCodigo
      ? "«Aplicar paso» espera: tu código ha fallado en la prueba. " +
        "Corrige el error de la previa y vuelve a probarlo."
      : "";
  const pasos = estado.pasosEditor || [];
  document.querySelectorAll("[data-paso-editor]").forEach((boton, indice) => {
    const paso = pasos[indice];
    if (!paso) return;
    const falta = faltas.some((f) => f.clave === paso.clave) ||
      (paso.clave === "configurar" && faltas.length &&
        estado.accionEditando &&
        ["repetir_por_cada", "mapear", "seleccionar_renombrar"]
          .includes(estado.accionEditando.id) &&
        faltas.some((f) => f.clave !== "nombre"));
    const ahora = indice === estado.pasoEditorActual;
    const opcional = paso.parametro && paso.parametro.opcional;
    const hecho = !falta && paso.clave !== "revisar" &&
      (opcional || resumenValorPaso(paso.clave, parametros) !== "sin elegir" ||
        paso.clave === "configurar");
    boton.classList.toggle("ahora", ahora);
    boton.classList.toggle("hecho", hecho && !ahora);
    boton.classList.toggle("falta", falta && !ahora);
    if (ahora) boton.setAttribute("aria-current", "step");
    else boton.removeAttribute("aria-current");
    const marca = boton.querySelector(".marca-paso");
    marca.textContent = hecho && !ahora ? "✓" : falta && !ahora ? "!" :
      String(indice + 1);
    const sub = boton.querySelector(".sub-paso");
    const valor = paso.clave === "revisar" ? "previa"
      : paso.clave === "configurar" ? "configurar"
      : paso.clave === "medidas"
        ? (Array.isArray(parametros.medidas) && parametros.medidas.length
            ? parametros.medidas.map((m) =>
                m.campo || (m.medida === "contar" ? "filas" : "sin elegir"))
                .join(", ")
            : "sin elegir")
        : resumenValorPaso(paso.clave, parametros, paso.parametro);
    sub.textContent = valor + " · " +
      (ahora ? "ahora" : falta ? "falta" : hecho ? "hecho" : "pendiente");
    boton.setAttribute("aria-label", "Paso " + (indice + 1) + " de " +
      pasos.length + ": " + paso.etiqueta + ". " + sub.textContent);
    const campo = paso.seccion.querySelector(
      "[data-param-campo], [data-editor-clave]");
    paso.seccion.hidden = !ahora ||
      Boolean(campo && campo.hidden && paso.clave !== "revisar");
    boton.closest("li").hidden = Boolean(campo && campo.hidden &&
      paso.clave !== "revisar");
  });
  const revisar = $("revisar-editor");
  if (revisar) {
    revisar.innerHTML = faltas.length
      ? '<div class="aviso-previa-editor"><span aria-hidden="true">⚠</span>' +
        "<p>Todavía falta: " +
        faltas.map((f) => escapar(f.texto)).join(" ") +
        " No se ha aplicado nada.</p></div>"
      : '<p><strong>✓ Completo.</strong> Puedes aplicar el paso; ' +
        "la previa del pie enseña cómo quedará.</p>";
  }
  actualizarFraseDialogo();
}
/* Buscador de columnas y sincronía radio/casilla con su control. */
$("dialogo-nodo").addEventListener("input", (evento) => {
  const buscador = evento.target.closest("[data-buscar-columnas]");
  if (buscador) {
    const zona = buscador.closest("[data-selector-columnas]");
    if (!zona) return;
    const texto = buscador.value.trim().toLowerCase();
    let visibles = 0;
    let total = 0;
    let algunaVisible = false;
    zona.querySelectorAll("[data-fila-columna-buscar]").forEach((fila) => {
      const coincide = !texto ||
        (fila.dataset.nombreColumna || "").includes(texto);
      fila.hidden = !coincide;
      if (coincide) algunaVisible = true;
      /* «Sin elegir todavía» y «Todas las columnas» no son
         columnas: la cuenta N de M es solo de columnas reales,
         igual que la inicial y que en marcar-varias. */
      const entrada = fila.querySelector("input");
      const esColumna = entrada && entrada.value !== "" &&
        entrada.value !== "todas";
      if (!esColumna) return;
      total += 1;
      if (coincide) visibles += 1;
    });
    const cuenta = zona.querySelector("[data-cuenta-columnas]");
    if (cuenta)
      cuenta.textContent = texto
        ? visibles + " de " + total + " columnas"
        : total + (total === 1 ? " columna" : " columnas");
    const sin = zona.querySelector("[data-sin-columnas]");
    if (sin) sin.hidden = algunaVisible;
    return;
  }
  if (evento.target.id === "nodo-nombre" ||
      evento.target.closest("#nodo-parametros"))
    actualizarEstadoEditor();
});
$("dialogo-nodo").addEventListener("change", (evento) => {
  const radio = evento.target.closest("[data-radio-columna]");
  if (radio) {
    const zona = radio.closest("[data-selector-columnas]");
    const control = zona ? zona.querySelector("select") : null;
    zona.querySelectorAll("[data-fila-columna-buscar]").forEach((fila) => {
      const elegida = fila.contains(radio);
      fila.classList.toggle("elegida", elegida);
      const papel = fila.querySelector("[data-papel-columna]");
      if (papel) papel.hidden = !elegida;
    });
    if (control && control.value !== radio.value) {
      control.value = radio.value;
      control.dispatchEvent(new Event("input", { bubbles: true }));
      control.dispatchEvent(new Event("change", { bubbles: true }));
    }
  }
  const casilla = evento.target.closest("[data-casilla-columna]");
  if (casilla) {
    const fila = casilla.closest("[data-fila-columna-buscar]");
    if (fila) {
      fila.classList.toggle("elegida", casilla.checked);
      const papel = fila.querySelector("[data-papel-columna]");
      if (papel) papel.hidden = !casilla.checked;
    }
  }
  if (evento.target.closest("#nodo-parametros") ||
      evento.target.id === "nodo-nombre")
    actualizarEstadoEditor();
});

/* Errores en el campo, en llano, con foco al primer error al guardar. */
function limpiarErroresDialogo() {
  document.querySelectorAll("#dialogo-nodo .error-campo").forEach((error) => {
    error.hidden = true;
    error.textContent = "";
  });
  document.querySelectorAll('#dialogo-nodo [aria-invalid="true"]')
    .forEach((control) => control.removeAttribute("aria-invalid"));
}
function marcarErrorCampo(idError, texto, control) {
  const error = $(idError);
  if (error) { error.textContent = texto; error.hidden = false; }
  if (control) control.setAttribute("aria-invalid", "true");
  return control || error;
}
const entradasConectadas = (nodo) => estado.flujo.conexiones
  .filter((c) => c.destino_id === nodo.id && c.salida !== "salida_caja")
  .sort((a, b) => (a.puerto || 0) - (b.puerto || 0));
function pasoConectado(nodo, accion) {
  const necesarias = accion && typeof accion.num_entradas === "number"
    ? accion.num_entradas : 1;
  return entradasConectadas(nodo).length >= necesarias;
}
/* Qué falta para guardar. Sin conectar se deja guardar la configuración
   parcial; conectado, un error de configuración bloquea Guardar y se
   explica junto al campo. */
/* Solo completo: qué falta, en llano y con su paso/campo.
   Sin marcar (en vivo, para el resumen de arriba y encender
   «Aplicar paso») o marcando el campo donde toca al intentarlo.
   También sin conectar: un paso a medias no se guarda. */
function validarDialogo(nodo, accion, parametros, opciones) {
  const marcar = !opciones || opciones.marcar !== false;
  const errores = [];
  const anadirFalta = (clave, texto, control, idError) => {
    const resuelto = resolverControlEditor(control);
    if (marcar && idError)
      marcarErrorCampo(idError, texto, resuelto.marca);
    errores.push({ clave, texto, control: resuelto.foco,
      marca: resuelto.marca, idError: idError || null });
  };
  const campoNombre = $("nodo-nombre");
  if (!campoNombre || !campoNombre.value.trim()) {
    anadirFalta("revisar", nodo.tipo === "salida"
      ? "Ponle un nombre a la salida antes de guardar."
      : "Ponle un nombre al paso antes de guardar.",
      $("nodo-nombre"), "error-nodo-nombre");
  }
  if (!accion || (nodo.tipo !== "accion" && nodo.tipo !== "repetir"))
    return errores;
  const ACCIONES_COLUMNAS_OBLIGATORIAS = ["cambiar_tipo", "rellenar_vacios",
    "mayusculas", "quitar_acentos", "redondear", "columnas_a_filas",
    "eliminar_columna", "buscar_en_otra", "valor_vigente_fecha",
    "historico_cambios"];
  const TEXTOS_OBLIGATORIOS = {
    buscar_reemplazar: ["buscar"], calculadora: ["expresion"],
    columna_segun_condicion: ["nueva_columna"],
    columna_valor_fijo: ["nueva_columna"], unir_columnas: ["nueva_columna"],
    mi_codigo_python: ["codigo"],
  };
  for (const parametro of parametrosVisibles(accion)) {
    const campoVisible = document.querySelector(
      '[data-param-campo="' + CSS.escape(parametro.clave) + '"]');
    if (campoVisible && campoVisible.hidden) continue;
    const valor = parametros[parametro.clave];
    const idError = "error-param-" + idSeguro(parametro.clave);
    let control = document.querySelector(
      '[data-param="' + CSS.escape(parametro.clave) + '"]');
    if (control && control.tagName === "DIV")
      control = control.querySelector('input[type="checkbox"]') || control;
    control = control ||
      document.querySelector(
        '[data-editor-clave="' + CSS.escape(parametro.clave) +
        '"] [data-columna-editor]');
    const requerido = parametro.requerido || parametro.obligatorio;
    let falta = "";
    if (parametro.tipo === "columna" && !valor && !parametro.opcional)
      falta = "Elige la columna sobre la que trabaja este paso.";
    else if (accion.id === "unir_tablas" &&
        ["columna_grupo_principal", "columna_grupo_secundaria"]
          .includes(parametro.clave) && !valor &&
        (parametros.columna_grupo_principal ||
         parametros.columna_grupo_secundaria))
      falta = "Elige la columna de grupo en las dos tablas, o en ninguna.";
    else if (accion.id === "unir_tablas" &&
        parametro.clave === "columna_signo_principal" && !valor &&
        parametros.signo_importes === "segun_valor")
      falta = "Elige la columna que dice el tipo, por ejemplo «tipo».";
    else if (accion.id === "unir_tablas" &&
        parametro.clave === "valor_signo_cambiado" &&
        !String(valor || "").trim() &&
        parametros.signo_importes === "segun_valor")
      falta = "Di qué valor va con el signo cambiado, por ejemplo «emitida».";
    else if (parametro.tipo === "numero" && !parametro.opcional &&
        (valor === "" || valor === undefined || Number.isNaN(Number(valor))))
      falta = "Escribe un número en «" + parametro.etiqueta + "».";
    else if (TIPOS_LISTA_EDITOR.includes(parametro.tipo)) {
      const filas = Array.isArray(valor) ? valor : [];
      if (!filas.length)
        falta = "Añade al menos una fila en «" + parametro.etiqueta + "».";
      else if (parametro.tipo === "condiciones" || parametro.tipo === "reglas") {
        const incompleta = filas.find((c) => !c.columna ||
          (c.comparar_con === "valor" && !String(c.valor).trim() &&
            c.operador !== "vacio" && c.operador !== "no_vacio") ||
          (c.comparar_con === "columna" && !c.columna_comparar));
        if (incompleta)
          falta = "Completa la condición: columna y qué comparar.";
        else if (parametro.tipo === "reglas" &&
            filas.some((r) => !String(r.resultado).trim()))
          falta = "Escribe el resultado de cada regla.";
      } else if (parametro.tipo === "cambios" &&
          filas.some((c) => !c.columna ||
            (!c.fila && !("valor_referencia" in c))))
        falta = "Cada cambio necesita su columna y su fila: pulsa la " +
          "celda en la tabla o elige columna y fila en las listas.";
      else if (parametro.tipo === "comprobaciones_datos" &&
          filas.some((c) => !c.columna ||
            (c.comprobacion === "formato_libre" &&
              !String(c.patron_libre || "").trim())))
        falta = "Completa cada comprobación: su columna y, en el " +
          "formato libre, su patrón como expresión regular " +
          "(por ejemplo \\d{5} para cinco cifras).";
      else if (parametro.tipo === "operandos" &&
          (filas.length < 2 ||
           filas.some((o) => !o.valor_clave || !o.columna)))
        falta = "Elige al menos dos valores completos: valor de la " +
          "clave de su fila y su columna en cada uno.";
      else if (parametro.tipo === "claves" &&
          filas.some((c) => !c.principal || !c.secundaria))
        falta = "Cada condición necesita la columna de las dos tablas.";
      else if (parametro.tipo === "reglas_calidad" &&
          filas.some((r) => !r.columna ||
            (["lista", "patron", "decimales"].includes(r.regla) &&
              !String(r.valor).trim()) ||
            (["rango", "longitud"].includes(r.regla) &&
              !String(r.valor).trim() && !String(r.valor2).trim())))
        falta = "Completa cada regla: columna y, cuando toca, su valor.";
    } else if (parametro.tipo === "columnas" && !parametro.opcional &&
        ACCIONES_COLUMNAS_OBLIGATORIAS.includes(accion.id) &&
        (!Array.isArray(valor) || !valor.length))
      falta = "Marca al menos una columna en «" + parametro.etiqueta + "».";
    else if (accion.id === "unir_columnas" && parametro.clave === "columnas" &&
        (!Array.isArray(valor) || valor.length < 2))
      falta = "Marca dos o más columnas para unirlas.";
    /* Unir tablas: no marcar ninguna columna de la otra tabla es
       válido (sale la principal emparejada, sin columnas añadidas);
       lo que no se hace es añadirlas todas sin elección, y eso ya
       lo evita la lista vacía guardada como elección. */
    else if (accion.id === "mapear" && parametro.clave === "asignaciones") {
      const asignaciones = Array.isArray(valor) ? valor : [];
      const especificadas = asignaciones.filter((a) =>
        a.origen === "campo" && a.valor ||
        a.origen === "fijo" && String(a.valor || "").trim());
      if (!especificadas.length) {
        falta = "Elige dónde va al menos una columna de origen, o un " +
          "valor fijo: lo que no especifiques se descarta y las filas " +
          "importadas saldrían vacías.";
        control = document.querySelector("[data-asignacion] select") || control;
      }
    }
    else if (parametro.clave === "medidas") {
      const medidas = Array.isArray(valor) ? valor : [];
      if (!medidas.length || medidas.some((m) => !m.medida))
        falta = "Falta elegir qué sumar. Elige al menos un cálculo.";
      else if (medidas.some((m) => m.medida !== "contar" && !m.campo))
        falta = "Falta elegir qué sumar. Elige al menos una columna " +
          "de número.";
      else if (medidas.some((m) =>
          ["porcentaje", "media_ponderada"].includes(m.medida) &&
          !m.campo_base))
        falta = "Elige la columna respecto a la que se calcula.";
      else {
        const nombres = medidas.map((m) => (m.nombre || "").trim())
          .filter(Boolean);
        const agrupadas = Array.isArray(parametros.agrupar)
          ? parametros.agrupar : [];
        if (nombres.some((nombre, i) =>
            nombres.indexOf(nombre) !== i ||
            agrupadas.includes(nombre)))
          falta = "El nombre de la columna resultante está repetido: " +
            "ponle otro.";
      }
      /* Foco al campo concreto que falta: qué calcular, la
         columna que se suma, la de referencia o el nombre. */
      const filasMedida = [...document.querySelectorAll("[data-medida]")];
      const sinTipo = filasMedida.find((f) =>
        !f.querySelector("[data-medida-tipo]").value);
      const sinCampo = filasMedida.find((f) =>
        f.querySelector("[data-medida-tipo]").value &&
        f.querySelector("[data-medida-tipo]").value !== "contar" &&
        !f.querySelector("[data-medida-campo]").value);
      const sinBase = filasMedida.find((f) =>
        ["porcentaje", "media_ponderada"].includes(
          f.querySelector("[data-medida-tipo]").value) &&
        !f.querySelector("[data-medida-base]").value);
      if (!filasMedida.length)
        control = document.querySelector("#anadir-medida") || control;
      else if (sinTipo)
        control = sinTipo.querySelector("[data-medida-tipo]");
      else if (sinCampo)
        control = sinCampo.querySelector("[data-medida-campo]");
      else if (sinBase)
        control = sinBase.querySelector("[data-medida-base]");
      else
        control = document.querySelector("[data-medida-nombre]") ||
          control;
    }
    else if (accion.id === "seleccionar_renombrar" &&
        parametro.clave === "columnas" &&
        (!Array.isArray(valor) || !valor.length))
      falta = "Marca al menos una columna que se quede.";
    else if (accion.id === "generar_esperadas" &&
        parametro.tipo === "columnas" &&
        (!Array.isArray(valor) || !valor.length))
      falta = "Marca al menos una columna de esta tabla.";
    else if (parametro.tipo === "origenes" && Array.isArray(valor) &&
        valor.some((nombre) => !String(nombre || "").trim()))
      falta = "Pon un nombre de origen a cada tabla.";
    else if ((TEXTOS_OBLIGATORIOS[accion.id] || []).includes(parametro.clave) &&
        !String(valor || "").trim())
      falta = "Completa «" + parametro.etiqueta + "» antes de guardar.";
    else if (requerido && (valor === "" || valor === undefined ||
        (Array.isArray(valor) && !valor.length)))
      falta = "Completa «" + parametro.etiqueta + "» antes de guardar.";
    if (falta && TIPOS_LISTA_EDITOR.includes(parametro.tipo)) {
      /* Foco a la primera fila incompleta y a su campo concreto;
         «Añadir…» solo cuando todavía no hay ninguna fila. */
      const zonaLista = document.querySelector(
        '[data-editor-clave="' + CSS.escape(parametro.clave) + '"]');
      const filasDom = zonaLista
        ? [...zonaLista.querySelectorAll("[data-fila-editor]")] : [];
      const filasValor = Array.isArray(valor) ? valor : [];
      if (!filasValor.length && !filasDom.length)
        control = zonaLista
          ? zonaLista.querySelector("[data-anadir-fila]") : control;
      else {
        const incompleta = filasDom.find((filaDom, i) => {
          const filaValor = filasValor[i] || {};
          return !filaValor.columna && !filaValor.principal ||
            (parametro.tipo === "condiciones" ||
              parametro.tipo === "reglas") &&
              filaValor.comparar_con === "valor" &&
              !String(filaValor.valor || "").trim() &&
              filaValor.operador !== "vacio" &&
              filaValor.operador !== "no_vacio" ||
            parametro.tipo === "claves" && !filaValor.secundaria ||
            parametro.tipo === "operandos" &&
              (!filaValor.valor_clave || !filaValor.columna);
        }) || filasDom[0];
        if (incompleta) {
          const filaValor = filasValor[filasDom.indexOf(incompleta)] || {};
          if ((parametro.tipo === "condiciones" ||
                parametro.tipo === "reglas") && filaValor.columna &&
              filaValor.comparar_con === "valor" &&
              !String(filaValor.valor || "").trim())
            control = incompleta.querySelector("[data-cond-valor]");
          else if (parametro.tipo === "reglas" && filaValor.columna &&
              !String(filaValor.resultado || "").trim())
            control = incompleta.querySelector("[data-regla-resultado]");
          else if (parametro.tipo === "claves" && filaValor.principal &&
              !filaValor.secundaria)
            control = incompleta.querySelectorAll(
              "[data-columna-editor]")[1];
          else if (parametro.tipo === "operandos" &&
              !filaValor.valor_clave)
            control = incompleta.querySelector("[data-operando-clave]");
          else
            control = incompleta.querySelector("[data-columna-editor]") ||
              control;
        }
      }
    }
    if (falta && parametro.tipo === "columnas") {
      const zonaColumnas = document.querySelector(
        '[data-param="' + CSS.escape(parametro.clave) + '"]');
      control = zonaColumnas || control;
    }
    if (falta) {
      const clavePaso = ["mapear", "seleccionar_renombrar",
        "repetir_por_cada"].includes(accion.id)
        ? "configurar" : parametro.clave;
      anadirFalta(clavePaso, falta, control, idError);
    }
  }
  if (nodo.tipo === "repetir") {
    if (!hijosDe(nodo).length)
      anadirFalta("configurar",
        "La caja todavía no tiene pasos dentro: ábrela y añade " +
        "pasos para completarla.", null, null);
    const sinDestino = [...document.querySelectorAll(
      "[data-caja-destino]")].find((d) => !d.value) || null;
    const destinos = document.querySelectorAll("[data-caja-destino]");
    if ([...destinos].some((d) => !d.value))
      anadirFalta("configurar",
        "Di a qué paso de dentro llega cada tabla que entra en la caja.",
        sinDestino, "error-param-entradas");
    const salidaCaja = document.querySelector("[data-caja-salida]");
    if (salidaCaja && !salidaCaja.value && hijosDe(nodo).length)
      anadirFalta("configurar",
        "Elige de qué paso de dentro sale el resultado de la caja.",
        salidaCaja, "error-param-salida_desde");
  }
  return errores;
}

/* Vista previa del impacto: nunca guarda ni ejecuta; solo pregunta. */
function pintarPrevia(textoResumen, htmlDetalle) {
  if (!htmlDetalle) estado.previaDatosEditor = null;
  $("nodo-previa").hidden = false;
  $("nodo-previa-resumen").innerHTML = textoResumen;
  $("nodo-previa-detalle").innerHTML = htmlDetalle || "";
}
function textoValorPrevia(valor) {
  return escapar(recortar(valorCelda(valor), 60));
}
function pintarResultadoPrevia(datos) {
  const antes = Number(datos.filas_antes) || 0;
  const despues = Number(datos.filas_despues) || 0;
  const accion = estado.accionEditando;
  const esAgrupar = accion && accion.id === "agrupar_resumir";
  const etiquetaMuestra = datos.muestra
    ? ' <span class="previa-etiqueta">(en una muestra de ' +
      numeroAgrupado(datos.total_muestra || antes) +
      " filas que llegan)</span>"
    : ' <span class="previa-etiqueta">(con todas las filas que ' +
      "llegan)</span>";
  let resumen;
  if (esAgrupar) {
    /* Al agrupar están todas las filas,
       agrupadas; nunca «se quedan G de N». */
    resumen = "<p><strong>" + numeroAgrupado(antes) +
      (antes === 1 ? " fila agrupada en " : " filas agrupadas en ") +
      numeroAgrupado(despues) +
      (despues === 1 ? " grupo." : " grupos.") +
      "</strong> Todas las filas cuentan, ninguna se pierde." +
      etiquetaMuestra + "</p>";
  } else {
    resumen = "<p><strong>Entran " + numeroAgrupado(antes) +
      (antes === 1 ? " fila" : " filas") + " y salen " +
      numeroAgrupado(despues) +
      (despues === 1 ? " fila." : " filas.") + "</strong>" +
      etiquetaMuestra + "</p>";
  }
  /* La nota sin total y «todavía no se ha aplicado nada» van
     justo tras las cuentas, visibles sin pliegue: la previa no
     tiene scroll interno que oculte filas ni textos en silencio. */
  resumen += esAgrupar
    ? '<p class="nota-sin-total">Sin fila de total: no ' +
      "modificamos tu tabla. Si quieres un total, pídelo como " +
      'paso tuyo. <span class="todavia-previa">Todavía no se ' +
      "ha aplicado nada.</span></p>"
    : "<p>Todavía no se ha aplicado nada.</p>";
  estado.previaDatosEditor = datos;
  const lineas = [];
  if (datos.descartadas)
    lineas.push((datos.descartadas === 1
      ? "Se descarta 1 fila."
      : "Se descartan " + numeroAgrupado(datos.descartadas) +
        " filas."));
  if (datos.filas_error)
    lineas.push(numeroAgrupado(datos.filas_error) +
      (datos.filas_error === 1
        ? " fila iría a la salida de error."
        : " filas irían a la salida de error."));
  for (const aviso of datos.avisos || []) lineas.push(escapar(aviso));
  let detalle = lineas.length
    ? '<p class="lineas-previa">' + lineas.join(" ") + "</p>" : "";
  /* Aviso solo cuando toca: filas sin columna de agrupación o sin
     el campo que se suma, contadas de los datos reales. */
  const sinValorLista = datos.filas_sin_valor || [];
  if (sinValorLista.length) {
    const partes = sinValorLista.map((sinValor) =>
      numeroAgrupado(sinValor.filas) +
      (sinValor.filas === 1 ? " fila" : " filas") + " sin «" +
      escapar(sinValor.columna) + "»");
    const totalSinValor = sinValorLista.reduce(
      (suma, sinValor) => suma + (Number(sinValor.filas) || 0), 0);
    const enumeracion = partes.length > 1
      ? partes.slice(0, -1).join(", ") + " y " + partes[partes.length - 1]
      : partes[0];
    detalle += '<div class="aviso-previa-editor" role="status">' +
      '<span aria-hidden="true">⚠</span><div class="avisos-previa">' +
      "<p><strong>Aviso:</strong> hay " + enumeracion +
      ". Revísala" + (totalSinValor === 1 ? "" : "s") +
      " antes de aplicar; el resto se agrupa igual.</p></div></div>";
  }
  const tabla = datos.tabla_resultante || {};
  const columnas = Array.isArray(tabla.columnas) ? tabla.columnas : [];
  const filas = Array.isArray(tabla.filas) ? tabla.filas : [];
  if (columnas.length) {
    /* Entera si cabe en el ancho de trabajo; si se recorta, el
       corte se etiqueta con «y N filas más» veraz justo bajo la
       tabla, sin scroll interno que oculte filas en silencio. */
    const filasVisibles = window.innerWidth <= 760 ? 4 : 5;
    const esNumero = (columna) =>
      ["entero", "numero", "porcentaje"].includes(columna.tipo);
    detalle += '<div class="tabla-resultante-envoltura" tabindex="0" ' +
      'role="region" aria-label="Tabla resultante de la previa">' +
      '<table class="tabla-resultante"><caption class="solo-lectores">' +
      "Tabla resultante tal cual quedará, sin fila de total " +
      "añadida</caption><thead><tr>" +
      columnas.map((columna) =>
        '<th scope="col"' + (esNumero(columna) ? ' class="numero"' : "") +
        ">" + escapar(columna.nombre) +
        ' <span class="tipo-columna">' +
        escapar(nombreTipo(columna.tipo)) + "</span></th>").join("") +
      "</tr></thead><tbody>" +
      filas.slice(0, filasVisibles).map((fila) => "<tr>" + columnas.map((columna) =>
        "<td" + (esNumero(columna) ? ' class="numero"' : "") + ">" +
        escapar(recortar(
          formatearValorPanel(fila[columna.nombre], columna, false), 60)) +
        "</td>").join("") + "</tr>").join("") +
      "</tbody></table></div>";
    const totalFilas = Number(tabla.total_filas) || despues;
    const mostradas = Math.min(filasVisibles, filas.length);
    if (totalFilas > mostradas)
      detalle += '<p class="nota-mas-filas">Y ' +
        numeroAgrupado(totalFilas - mostradas) +
        (totalFilas - mostradas === 1 ? " fila más" : " filas más") +
        " en la tabla resultante.</p>";
    if (!filas.length)
      detalle += "<p>La tabla resultante sale sin filas.</p>";
  }
  pintarPrevia(resumen, detalle);
}
let temporizadorPreviaAncho = null;
window.addEventListener("resize", () => {
  clearTimeout(temporizadorPreviaAncho);
  temporizadorPreviaAncho = setTimeout(() => {
    if ($("dialogo-nodo").open && estado.previaDatosEditor)
      pintarResultadoPrevia(estado.previaDatosEditor);
  }, 200);
});
async function pedirPreviaImpacto(forzar) {
  const nodo = estado.nodoEditando;
  const accion = estado.accionEditando;
  if (!nodo || nodo.tipo !== "accion" || !accion) return;
  const token = ++estado.previaToken;
  if (accion.id === "mi_codigo_python" &&
      (nodo.parametros || {}).codigo_importado_sin_aprobar) {
    pintarPrevia("<p><strong>Código importado en cuarentena:</strong> " +
      "revísalo aquí y aprueba su huella para que pueda ejecutarse. " +
      "Sin aprobar no corre ni en previa ni al ejecutar.</p>",
      '<div class="fila-botones"><button type="button" class="boton" ' +
      'id="boton-aprobar-codigo">He revisado este código: aprobar ' +
      "su huella</button></div>");
    const botonAprobar = $("boton-aprobar-codigo");
    if (botonAprobar) botonAprobar.addEventListener("click", async () => {
      nodo.parametros = nodo.parametros || {};
      const huella = nodo.parametros.huella_codigo_importado;
      nodo.parametros.aprobar_codigo_huella = huella;
      nodo.parametros.codigo_importado_sin_aprobar = false;
      /* El borrador del editor lleva la aprobación consigo: la previa
         y «Aplicar paso» leen del borrador, y sin esto la aprobación
         se deshacía en silencio al aplicar. La marca de cuarentena
         se queda en el borrador con la huella aprobada: si el código
         cambia después, vuelve a cuarentena como debe. */
      const borrador = estado.borradorNodo;
      if (borrador && borrador.id === nodo.id) {
        borrador.parametros = borrador.parametros || {};
        borrador.parametros.aprobar_codigo_huella = huella;
        const aprobadas = borrador.parametros.huellas_codigo_aprobadas || [];
        if (huella && !aprobadas.includes(huella)) aprobadas.push(huella);
        borrador.parametros.huellas_codigo_aprobadas = aprobadas;
      }
      await guardarFlujo();
      mensaje("mensaje-nodo", "Código aprobado.", "exito");
      pedirPreviaImpacto(true);
    });
    return;
  }
  if (accion.id === "mi_codigo_python" && !forzar) {
    /* Paso avanzado: el código no corre al teclear ni al abrir el
       editor; solo cuando la persona pulsa «Probar». */
    pintarPrevia("<p>Paso avanzado: tu código no se ejecuta al teclear. " +
      "Pulsa «Probar mi código con la muestra» para ver qué pasaría " +
      "con las primeras filas; la ejecución completa es al pulsar " +
      "«▶ Ejecutar». Todavía no se ha aplicado nada.</p>",
      '<div class="fila-botones"><button type="button" class="boton" ' +
      'id="boton-probar-codigo">Probar mi código con la muestra</button></div>');
    const botonProbar = $("boton-probar-codigo");
    if (botonProbar) botonProbar.addEventListener("click",
      () => pedirPreviaImpacto(true));
    return;
  }
  if (!pasoConectado(nodo, accion)) {
    pintarPrevia("<p>Conecta este paso para ver la previa al pie: " +
      "la tabla resultante tal cual quedará. Solo se guarda " +
      "completo; todavía no se ha aplicado nada.</p>", "");
    return;
  }
  const faltas = (estado.faltasEditor || []).filter(
    (falta) => falta.clave !== "revisar");
  if (faltas.length) {
    pintarPrevia("<p>Completa el paso para ver la tabla resultante: " +
      escapar(faltas[0].texto) +
      " Todavía no se ha aplicado nada.</p>", "");
    return;
  }
  pintarPrevia("<p>Mirando qué pasaría con los datos…</p>", "");
  const parametrosPrevia = leerParametros(estado.borradorNodo || nodo);
  try {
    const datos = await apiJson("/api/proyectos/" +
      encodeURIComponent(estado.proyectoId) + "/nodos/previa-impacto",
      "POST", {
        accion: nodo.accion,
        parametros: parametrosPrevia,
        entradas: entradasConectadas(nodo).map((c) => c.origen_id),
        nodo_id: nodo.id,
        tamano_muestra: tamanoMuestra(),
      });
    if (token !== estado.previaToken || !$("dialogo-nodo").open) return;
    if (accion.id === "mi_codigo_python") {
      estado.errorCodigoPythonEditor = null;
      actualizarEstadoEditor();
    }
    pintarResultadoPrevia(datos || {});
  } catch (error) {
    if (token !== estado.previaToken || !$("dialogo-nodo").open) return;
    /* Error de tu código probado: ese código exacto no se aplica
       como si nada. Cuarentena y conexión no son error del código:
       no frenan «Aplicar paso». */
    if (accion.id === "mi_codigo_python" &&
        /código python/i.test(error.message || "") &&
        !/cuarentena/i.test(error.message || "")) {
      estado.errorCodigoPythonEditor = {
        nodoId: nodo.id,
        codigo: String(parametrosPrevia.codigo || ""),
      };
      actualizarEstadoEditor();
    }
    pintarPrevia("<p>No se ha podido calcular la previa: " +
      escapar(error.message) +
      " Todavía no se ha aplicado nada.</p>", "");
  }
}
function programarPreviaImpacto() {
  clearTimeout(estado.previaTemporizador);
  estado.previaTemporizador = setTimeout(pedirPreviaImpacto, 450);
  actualizarEstadoEditor();
}
function enumerarLlano(partes) {
  const limpias = partes.filter(Boolean);
  if (limpias.length <= 1) return limpias.join("");
  return limpias.slice(0, -1).join(", ") + " y " +
    limpias[limpias.length - 1];
}
function fraseCalculoAgrupar(medida) {
  const campo = medida && medida.campo ? String(medida.campo) : "";
  const base = medida && medida.campo_base
    ? String(medida.campo_base) : "";
  const nombre = medida && medida.nombre
    ? String(medida.nombre).trim() : "";
  let calculo = "";
  switch (medida && medida.medida) {
    case "contar": calculo = "contar las filas"; break;
    case "sumar": calculo = campo ? "sumar " + campo : ""; break;
    case "media":
      calculo = campo ? "calcular la media de " + campo : ""; break;
    case "mediana":
      calculo = campo ? "calcular la mediana de " + campo : ""; break;
    case "percentil_25":
    case "percentil_75":
    case "percentil_90":
      calculo = campo ? "calcular el percentil " +
        medida.medida.slice(-2) + " de " + campo : ""; break;
    case "media_ponderada":
      calculo = campo && base ? "calcular la media ponderada de " +
        campo + " según " + base : ""; break;
    case "minimo":
      calculo = campo ? "buscar el mínimo de " + campo : ""; break;
    case "maximo":
      calculo = campo ? "buscar el máximo de " + campo : ""; break;
    case "distintos":
      calculo = campo ? "contar los valores distintos de " + campo : "";
      break;
    case "porcentaje":
      calculo = campo && base ? "calcular " + campo +
        " como porcentaje de " + base : ""; break;
    case "porcentaje_total":
      calculo = campo ? "calcular qué porcentaje del total suma " +
        campo : ""; break;
    default: calculo = "";
  }
  if (calculo && nombre && nombre !== campo)
    calculo += " (como «" + nombre + "»)";
  return calculo;
}
/* Frase de agrupar en Revisar, con las elecciones reales: completa
   («agrupar por canal y sumar importe») e incompleta diciendo qué
   falta, sin inventar columna ni cálculo que no se haya elegido. */
function fraseAgrupar(parametros) {
  const p = parametros || {};
  const grupos = (Array.isArray(p.agrupar) ? p.agrupar : [])
    .map((c) => String(c || "").trim()).filter(Boolean);
  const medidas = Array.isArray(p.medidas) ? p.medidas : [];
  const calculos = medidas.map(fraseCalculoAgrupar).filter(Boolean);
  const faltas = [];
  if (!grupos.length)
    faltas.push("elegir por qué columna agrupar");
  if (!medidas.length || medidas.some((m) => !m || !m.medida))
    faltas.push(calculos.length
      ? "completar el cálculo que falta" : "elegir qué sumar");
  else if (medidas.some((m) => m.medida !== "contar" && !m.campo))
    faltas.push("elegir qué columna sumar");
  else if (medidas.some((m) =>
      ["porcentaje", "media_ponderada"].includes(m.medida) &&
      !m.campo_base))
    faltas.push("elegir la columna respecto a la que se calcula");
  const partes = [];
  if (grupos.length)
    partes.push("agrupar por " + enumerarLlano(grupos));
  if (calculos.length) partes.push(enumerarLlano(calculos));
  let frase = partes.length ? partes.join(" y ")
    : "agrupar y resumir las filas";
  if (faltas.length)
    frase += "; todavía falta " + enumerarLlano(faltas);
  return frase + ".";
}
function actualizarFraseDialogo() {
  const nodo = estado.nodoEditando;
  const zona = $("nodo-frase");
  if (!zona) return;
  if (!nodo || nodo.tipo !== "accion") {
    zona.hidden = true; zona.textContent = ""; return;
  }
  let frase = "";
  try {
    const parametros = leerParametros(estado.borradorNodo || nodo);
    frase = estado.accionEditando &&
        estado.accionEditando.id === "agrupar_resumir"
      ? fraseAgrupar(parametros)
      : fraseResumenParametros(parametros);
  } catch (error) { frase = ""; }
  zona.hidden = !frase;
  zona.textContent = frase ? "Este paso: " + frase : "";
}

/* Banda llana y cerrable con los avisos de migración al abrir un
   proyecto con pasos antiguos convertidos. No bloquea nada. */
function pintarAvisosMigracion(avisos) {
  const banda = $("banda-migracion");
  if (!banda) return;
  const textos = (Array.isArray(avisos) ? avisos : [])
    .filter((a) => typeof a === "string" && a.trim());
  if (!textos.length) { banda.hidden = true; return; }
  const clave = estado.proyectoId + "|" + textos.join("|");
  banda.dataset.clave = clave;
  if (estado.avisosMigracionCerrados[clave]) { banda.hidden = true; return; }
  $("banda-migracion-textos").innerHTML =
    "<p><strong>Pasos antiguos convertidos al abrir el proyecto:</strong></p>" +
    textos.map((texto) => "<p>" + escapar(texto) + "</p>").join("");
  banda.hidden = false;
}
$("banda-migracion-cerrar").addEventListener("click", () => {
  const banda = $("banda-migracion");
  if (banda.dataset.clave)
    estado.avisosMigracionCerrados[banda.dataset.clave] = true;
  banda.hidden = true;
});
