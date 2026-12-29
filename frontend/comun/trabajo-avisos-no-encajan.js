"use strict";
async function deshacerAvisoNoEncajan() {
  const aviso = avisoNoEncajan;
  if (!aviso) return;
  cerrarAvisoNoEncajan(false);
  if (aviso.proyectoId !== estado.proyectoId) return;
  /* La conexión a quitar: la recién creada al conectar; tras ejecutar,
     la conexión correcta de entrada a ese nodo salida. Si el flujo aún
     no está cargado en esta etapa, se trae antes de tocar nada. */
  let conexion = estado.flujo.conexiones.find((c) =>
    aviso.conexionId ? c.id === aviso.conexionId
      : c.destino_id === aviso.salida.nodo_id && c.salida === "correcta");
  if (!conexion && !estado.flujo.nodos.length) {
    try {
      estado.flujo = await api("/api/proyectos/" +
        encodeURIComponent(estado.proyectoId) + "/flujo");
      conexion = estado.flujo.conexiones.find((c) =>
        aviso.conexionId ? c.id === aviso.conexionId
          : c.destino_id === aviso.salida.nodo_id && c.salida === "correcta");
    } catch (error) { /* se anuncia abajo como no encontrada */ }
  }
  const origenId = aviso.origenId || (conexion && conexion.origen_id);
  const origen = origenId ? nodoDe(origenId) : null;
  let texto;
  let correcto = false;
  if (!conexion) {
    texto = "Esa conexión ya no está: no hay nada que deshacer.";
    correcto = true;
  } else {
    estado.flujo.conexiones = estado.flujo.conexiones
      .filter((c) => c.id !== conexion.id);
    if (estado.conexionSeleccionada === conexion.id)
      estado.conexionSeleccionada = null;
    const guardado = await guardarFlujo("", true,
      MENSAJE_DE_ETAPA[estado.etapa]);
    if (guardado) {
      invalidarPanelTrasFlujo();
      correcto = true;
      texto = "Deshecho: se ha quitado la conexión" +
        (origen ? " de «" + origen.nombre + "»" : "") +
        " a la salida «" + aviso.salida.nombre +
        "». Corrige las filas en Trabajo cuando quieras y vuelve a conectar cuando encajen.";
    } else {
      texto = "No se ha podido quitar la conexión a la salida «" +
        aviso.salida.nombre + "»; se ha recargado el flujo guardado.";
    }
  }
  /* Sin redirección: se refresca la etapa actual y, si no es Trabajo,
     se ofrece ir con un botón. En Trabajo el foco vuelve al origen. */
  if (estado.etapa === "trabajo") pintarLienzo();
  else await refrescarEtapaActual();
  const mensajeId = MENSAJE_DE_ETAPA[estado.etapa];
  if (correcto && estado.etapa !== "trabajo")
    mensajeConIrA(mensajeId, texto, "trabajo");
  else mensaje(mensajeId, texto, correcto ? "exito" : "fallo");
  anunciar(texto);
  const nodoOrigen = estado.etapa === "trabajo" && origenId
    ? document.querySelector('[data-nodo=\"' + CSS.escape(String(origenId)) + '\"]') : null;
  if (nodoOrigen) nodoOrigen.focus();
  else if ($(mensajeId)) $(mensajeId).focus();
}
function omitirAvisoNoEncajan() {
  const aviso = avisoNoEncajan;
  if (!aviso) return;
  const muestra = aviso.informe.origen === "muestra";
  const buenas = filasBuenasSalida(aviso.salida);
  cerrarAvisoNoEncajan();
  anunciar(muestra
    ? "De acuerdo: «" + aviso.salida.nombre +
      "» llevará solo las filas que encajan."
    : "De acuerdo: «" + aviso.salida.nombre + "» lleva solo las " +
      numeroAgrupado(buenas) +
      (buenas === 1 ? " fila buena." : " filas buenas."));
}
$("aviso-no-encajan-deshacer").addEventListener("click", deshacerAvisoNoEncajan);
$("aviso-no-encajan-omitir").addEventListener("click", omitirAvisoNoEncajan);
async function revisarNoEncajanAlConectar(destino, conexionId, origenId) {
  const proyectoId = estado.proyectoId;
  try {
    estado.salidas = await api("/api/proyectos/" +
      encodeURIComponent(proyectoId) + "/salidas");
    if (proyectoId !== estado.proyectoId) return;
    const salida = estado.salidas.find((s) => s.nodo_id === destino.id);
    if (!salida) return;
    const respuesta = await api("/api/proyectos/" +
      encodeURIComponent(proyectoId) + "/salidas/" +
      encodeURIComponent(salida.id) + "/informe-no-encajan");
    if (proyectoId !== estado.proyectoId) return;
    if (respuesta && respuesta.informe) {
      /* Nueva conexión: el mismo informe puede volver a avisarse. */
      avisosNoEncajanVistos.delete(
        claveInformeNoEncajan(salida, respuesta.informe));
      mostrarAvisoNoEncajan(salida, respuesta.informe,
        { conexionId, origenId });
    }
  } catch (error) { /* conectar ya salió bien; el aviso se repite al ejecutar */ }
}
async function revisarNoEncajanTrasEjecutar() {
  const proyectoId = estado.proyectoId;
  try {
    estado.salidas = await api("/api/proyectos/" +
      encodeURIComponent(proyectoId) + "/salidas");
    if (proyectoId !== estado.proyectoId) return;
    /* El informe se pide solo en este momento para el aviso de 10 s;
       no queda guardado ni se enseña en ninguna tarjeta. */
    const conInforme = [];
    for (const salida of estado.salidas) {
      const respuesta = await api("/api/proyectos/" +
        encodeURIComponent(proyectoId) + "/salidas/" +
        encodeURIComponent(salida.id) + "/informe-no-encajan");
      if (proyectoId !== estado.proyectoId) return;
      if (respuesta && respuesta.informe)
        conInforme.push({ salida, informe: respuesta.informe });
    }
    if (!conInforme.length) return;
    const { salida, informe } = conInforme[0];
    avisosNoEncajanVistos.delete(claveInformeNoEncajan(salida, informe));
    const conexion = estado.flujo.conexiones.find((c) =>
      c.destino_id === salida.nodo_id && c.salida === "correcta");
    mostrarAvisoNoEncajan(salida, informe, {
      hayMasSalidas: conInforme.length > 1,
      conexionId: conexion ? conexion.id : null,
      origenId: conexion ? conexion.origen_id : null,
    });
  } catch (error) { /* sin aviso si falla la revisión; nada queda registrado */ }
}

/* Solo interrumpe lo que rompe la logica (autoconexion
   o ciclo): ni filas que no encajan ni esperas abren el
   critico; eso sigue en aviso pequeno o mensaje en la mesa. */
function conexionCreaCiclo(conexiones, origenId, destinoId) {
  if (origenId === destinoId) return true;
  const siguientes = new Map();
  for (const conexion of conexiones || []) {
    if (!siguientes.has(conexion.origen_id))
      siguientes.set(conexion.origen_id, []);
    siguientes.get(conexion.origen_id).push(conexion.destino_id);
  }
  const vistos = new Set();
  const pila = [destinoId];
  while (pila.length) {
    const actual = pila.pop();
    if (actual === origenId) return true;
    if (vistos.has(actual)) continue;
    vistos.add(actual);
    for (const siguiente of siguientes.get(actual) || [])
      pila.push(siguiente);
  }
  return false;
}
async function conectar(origen, destino, salida, modo) {
  if (conexionCreaCiclo(estado.flujo.conexiones, origen.id, destino.id)) {
    interrumpirCritico({
      titulo: "✕ Esta conexión haría un ciclo",
      roto: origen.id === destino.id
        ? "«" + origen.nombre + "» se recibiría de sí misma y " +
          "nunca saldría un resultado."
        : "«" + destino.nombre + "» ya llega, paso a paso, hasta «" +
          origen.nombre + "»: los datos darían vueltas y nunca " +
          "saldría un resultado.",
      noHecho: "No se ha conectado nada: el lienzo está como " +
        "estaba y no hay ningún resultado a medias.",
      salir: "Vuelve y conecta «" + origen.nombre + "» a otro " +
        "paso, o quita antes la conexión que cierra el ciclo.",
      focoRetorno: document.querySelector(
        '[data-nodo="' + CSS.escape(String(origen.id)) + '"]'),
    });
    return;
  }
  if ((origen.padre_id || null) !== (destino.padre_id || null)) {
    mensaje("mensaje-lienzo",
      "Esa conexión cruzaría la pared de una caja: dentro y fuera solo " +
      "se comunican por las entradas y la salida declaradas. Conecta la " +
      "tabla a la caja y di en «Configurar la caja» a qué paso de " +
      "dentro llega.", "fallo");
    return;
  }
  const maximo = entradasDe(destino);
  if (maximo === 0) {
    mensaje("mensaje-lienzo", "«" + destino.nombre + "» es una fuente: no recibe " +
      "conexiones, solo las envía.", "fallo");
    return;
  }
  const ocupados = estado.flujo.conexiones
    .filter((c) => c.destino_id === destino.id && !esPuertoCaja(c))
    .map((c) => c.puerto);
  let puerto = -1;
  for (let candidato = 0; candidato < maximo; candidato++) {
    if (!ocupados.includes(candidato)) { puerto = candidato; break; }
  }
  if (puerto === -1) {
    mensaje("mensaje-lienzo", destino.accion === "apilar"
      ? "«" + destino.nombre + "» ya apila " + maximo + " tablas, el máximo. " +
        "Quita una conexión antes de añadir otra."
      : "«" + destino.nombre + "» ya tiene todas sus entradas " +
        "ocupadas. Quita una conexión antes de añadir otra.", "fallo");
    return;
  }
  const hermanas = estado.flujo.conexiones.filter(
    (c) => c.origen_id === origen.id && c.salida === salida &&
      c.destino_id !== destino.id);
  if (hermanas.length && !modo) {
    modo = await preguntarDuplicarRepartir(origen, destino);
    if (!modo) {
      mensaje("mensaje-lienzo", "Conexión cancelada: no se ha conectado nada.",
        "aviso-msg");
      return;
    }
    if (modo === "repartir")
      hermanas.forEach((c) => { c.modo = "repartir"; });
  }
  const conexionNueva = {
    id: nuevoId(), origen_id: origen.id, destino_id: destino.id, salida, puerto,
    modo: modo || "copiar",
  };
  estado.flujo.conexiones.push(conexionNueva);
  /* Al apilar una tabla más, su nombre de origen entra en su sitio
     para que la columna de origen no se desalinee. */
  if (destino.accion === "apilar" && Array.isArray(destino.parametros?.origenes) &&
      destino.parametros.origenes.length === ocupados.length) {
    destino.parametros.origenes.splice(puerto, 0, origen.nombre);
  }
  pintarLienzo();
  const guardadoConexion = await guardarFlujo("Conectado «" + origen.nombre +
    "» → «" + destino.nombre + "» (" +
    (salida === "error" ? "salida de error" : "salida correcta") + ") correctamente.");
  if (guardadoConexion) {
    invalidarPanelTrasFlujo();
    anunciar("Conectado «" + origen.nombre + "» con «" + destino.nombre + "».");
    const destinoEl = document.querySelector('[data-nodo=\"' + CSS.escape(String(destino.id)) + '\"]');
    if (destinoEl && destinoEl.getClientRects().length &&
        document.activeElement === document.body) destinoEl.focus();
    if (destino.tipo === "salida") {
      mensajeConIrA("mensaje-lienzo",
        "Conectado «" + origen.nombre + "» → «" + destino.nombre +
        "».", "salida");
    }
    if (destino.tipo === "salida" && salida === "correcta") {
      revisarNoEncajanAlConectar(destino, conexionNueva.id, origen.id);
    }
  }
}

/* Menú contextual del nodo */
function abrirMenuContextual(nodo, x, y, conTeclado, focoRetorno) {
  cerrarMenuContextual();
  const menu = document.createElement("div");
  menu.className = "menu-contextual";
  menu.id = "menu-contextual";
  menu.setAttribute("role", "menu");
  menu.setAttribute("aria-label", "Acciones del nodo " + nodo.nombre);
  menu._nodo = nodo;
  menu._focoRetorno = focoRetorno || null;
  menu.style.left = Math.max(8, Math.min(x, window.innerWidth - 200)) + "px";
  menu.style.top = Math.max(8, Math.min(y, window.innerHeight - 200)) + "px";
  /* Ejecución parcial. «Desde aquí» parte del resultado
     guardado de las entradas directas: si alguna no está al día
     («actual»), se desactiva y el motivo se lee en el propio menú.
     Una fuente no tiene entradas: siempre activa. */
  const datosEjecucion = estado.ejecucion && estado.ejecucion.datos;
  const ejecutando = Boolean(datosEjecucion && datosEjecucion.ejecutando);
  let motivoDesde = "";
  if (ejecutando) motivoDesde = "Ya se está ejecutando.";
  else if (nodo.padre_id) {
    motivoDesde = "";
  }
  else if (nodo.tipo !== "fuente") {
    const entradas = estado.flujo.conexiones
      .filter((conexion) => conexion.destino_id === nodo.id && !esPuertoCaja(conexion));
    if (!entradas.length) motivoDesde = "Conecta este paso primero.";
    else {
      const vigencias = (datosEjecucion && datosEjecucion.nodos) || {};
      if (entradas.some((conexion) => !vigencias[conexion.origen_id] ||
          vigencias[conexion.origen_id].codigo !== "actual"))
        motivoDesde = "Antes ejecuta los pasos anteriores: deben estar al día.";
    }
  }
  const motivoHasta = ejecutando ? "Ya se está ejecutando." : "";
  /* «Ejecutar este paso» de verdad (alcance solo de la API):
     mismo freno que «desde aquí» si las entradas no están al día, y
     dentro de una caja se dice que no se ejecuta solo, sin fingirlo
     ejecutando la caja entera. */
  const motivoSolo = nodo.padre_id
    ? "Dentro de una caja no se ejecuta solo: la caja se ejecuta entera."
    : motivoDesde;
  const opcionEjecutar = (op, texto, motivo) =>
    '<button type="button" role="menuitem" data-op="' + op + '"' +
    (motivo ? ' disabled title="' + escapar(motivo) +
      '" aria-describedby="motivo-' + op + '"' : "") +
    ">" + texto + "</button>" +
    (motivo ? '<p class="motivo-menu" id="motivo-' + op + '">' +
      escapar(motivo) + "</p>" : "");
  const conexionesNodo = estado.flujo.conexiones.filter(
    (c) => c.origen_id === nodo.id || c.destino_id === nodo.id);
  const opcionesConexion = conexionesNodo
    .filter((c) => !esPuertoCaja(c)).map((c) => {
    const o = nodoDe(c.origen_id); const d = nodoDe(c.destino_id);
    return '<button type="button" role="menuitem" data-quitar-conexion="' +
      escapar(c.id) + '">Quitar conexión «' + escapar(o ? o.nombre : "?") +
      "» → «" + escapar(d ? d.nombre : "?") + "» (" +
      (c.salida === "error" ? "error" : "correcta") + ")</button>";
  }).join("");
  menu.innerHTML =
    (nodo.tipo === "repetir" && !estado.cajaAbierta
      ? '<button type="button" role="menuitem" data-op="abrir-caja">Abrir caja</button>' : "") +
    /* Una fuente de entrada no se edita: sin «Editar» en su menú,
       solo «Ver datos». Los pasos lo conservan. */
    (nodo.tipo !== "fuente"
      ? '<button type="button" role="menuitem" data-op="editar">' +
        (nodo.tipo === "repetir" ? "Configurar la caja" : "Editar") +
        "</button>" : "") +
    '<button type="button" role="menuitem" data-op="renombrar">Renombrar…</button>' +
    '<button type="button" role="menuitem" data-op="ver">Ver datos</button>' +
    (nodo.tipo !== "salida"
      ? '<button type="button" role="menuitem" data-op="dirigir-errores">' +
        "Dirigir errores a…</button>" : "") +
    (nodo.tipo === "accion" || nodo.tipo === "repetir"
      ? '<button type="button" role="menuitem" data-op="ayuda">Ayuda</button>' : "") +
    opcionesConexion +
    opcionEjecutar("ejecutar-este", "▶ Ejecutar este paso", motivoSolo) +
    opcionEjecutar("ejecutar-hasta", "▶ Ejecutar hasta aquí", motivoHasta) +
    opcionEjecutar("ejecutar-desde", "▶ Ejecutar desde aquí", motivoDesde) +
    '<button type="button" role="menuitem" data-op="ver-historial">' +
    "Ver en el historial</button>" +
    (nodo.tipo !== "fuente"
      ? '<button type="button" role="menuitem" data-op="eliminar">Eliminar</button>' : "");
  document.body.appendChild(menu);
  const rectMenu = menu.getBoundingClientRect();
  menu.style.left = Math.max(8,
    Math.min(x, window.innerWidth - rectMenu.width - 8)) + "px";
  menu.style.top = Math.max(8,
    Math.min(y, window.innerHeight - rectMenu.height - 8)) + "px";
  menu.querySelectorAll("[data-op]").forEach((boton) =>
    boton.addEventListener("click", async (evento) => {
      /* Sin esto, el clic que abre el submenú «Dirigir errores a…»
         llega al documento y el cierre al pulsar fuera lo cierra. */
      evento.stopPropagation();
      const op = boton.dataset.op;
      const rectMenuPrevio = menu.getBoundingClientRect();
      cerrarMenuContextual();
      if (op === "renombrar") renombrarNodo(nodo);
      else if (op === "abrir-caja") abrirCaja(nodo);
      else if (op === "editar") abrirEditor(nodo); else if (op === "ver") abrirPanel(nodo, "amplio", null, true);
      else if (op === "dirigir-errores")
        abrirMenuDirigirErrores(nodo, rectMenuPrevio.left, rectMenuPrevio.top);
      else if (op === "ayuda") abrirAyuda(nodo);
      else if (op === "ejecutar-este")
        ejecutarTransformacion({ tipo: "solo", nodo });
      else if (op === "ejecutar-hasta")
        ejecutarTransformacion({ tipo: "hasta", nodo });
      else if (op === "ver-historial") {
        const elemento = document.querySelector(
          '[data-nodo="' + CSS.escape(String(nodo.id)) + '"]');
        const tarjeta = typeof listaPasosVisible !== "undefined" &&
            listaPasosVisible
          ? controlListaEquivalente({ accion: "menu", id: nodo.id }) ||
            controlListaEquivalente({ accion: "seleccionar", id: nodo.id })
          : null;
        abrirHistorialGestos(nodo, tarjeta || elemento ||
          $("boton-historial-gestos"));
      }
      else if (op === "ejecutar-desde")
        ejecutarTransformacion({ tipo: "desde", nodo });
      else if (op === "eliminar") {
        if (await confirmarCapa({ titulo: nodo.tipo === "repetir"
            ? "¿Eliminar la caja «" + nodo.nombre + "»?"
            : "¿Eliminar el paso «" + nodo.nombre + "»?",
            texto: nodo.tipo === "repetir"
              ? "Se elimina con sus " + hijosDe(nodo).length +
                " pasos de dentro. Puedes deshacerlo con Ctrl+Z."
              : "Sus conexiones también se quitan. Puedes " +
                "deshacerlo con Ctrl+Z.",
            aceptar: "Eliminar", peligro: true }))
          await quitarNodo(nodo);
      }
    }));
  menu.querySelectorAll("[data-quitar-conexion]").forEach((boton) =>
    boton.addEventListener("click", async () => {
      estado.conexionSeleccionada = boton.dataset.quitarConexion;
      cerrarMenuContextual();
      await quitarConexionSeleccionada();
      const elemento = document.querySelector('[data-nodo=\"' + CSS.escape(String(nodo.id)) + '\"]');
      if (elemento) elemento.focus();
    }));
  menu.addEventListener("keydown", (evento) => {
    const items = [...menu.querySelectorAll("button:not(:disabled)")];
    const indice = items.indexOf(document.activeElement);
    if (evento.key === "Escape") { evento.preventDefault(); cerrarMenuContextual(true); }
    else if (evento.key === "Tab") cerrarMenuContextual();
    else if (evento.key === "ArrowDown" || evento.key === "ArrowUp") {
      evento.preventDefault();
      const paso = evento.key === "ArrowDown" ? 1 : -1;
      items[(indice + paso + items.length) % items.length].focus();
    } else if (evento.key === "Home") { evento.preventDefault(); items[0].focus(); }
    else if (evento.key === "End") {
      evento.preventDefault(); items[items.length - 1].focus();
    }
  });
  setTimeout(() => document.addEventListener("click",
    () => cerrarMenuContextual(), { once: true }), 0);
  if (conTeclado) menu.querySelector("[data-op]").focus();
}
function renombrarNodo(nodo) {
  /* El nodo se llama como quiera quien trabaja: también la
     entrada de datos. El nombre manda en la ficha y en la lista. */
  cerrarSelectorSalida();
  const selector = document.createElement("div");
  selector.className = "selector-salida";
  selector.id = "selector-salida";
  selector.setAttribute("role", "dialog");
  selector.setAttribute("aria-label", "Renombrar «" + nodo.nombre + "»");
  selector.innerHTML = "<strong>Renombrar este nodo</strong>" +
    '<label>Nombre <input type="text" id="renombrar-nodo-nombre" value="' +
    escapar(nombreNodoVisible(nodo)) + '"></label>' +
    '<button type="button" data-renombrar="guardar"><strong>Guardar nombre</strong></button>' +
    '<button type="button" data-renombrar="">Cancelar</button>';
  document.body.appendChild(selector);
  const rect = selector.getBoundingClientRect();
  selector.style.left = Math.max(8, (window.innerWidth - rect.width) / 2) + "px";
  selector.style.top = Math.max(8, (window.innerHeight - rect.height) / 2) + "px";
  const campo = selector.querySelector("#renombrar-nodo-nombre");
  campo.focus(); campo.select();
  selector.querySelectorAll("[data-renombrar]").forEach((boton) =>
    boton.addEventListener("click", async () => {
      const nuevo = campo.value.trim();
      selector.remove();
      if (!boton.dataset.renombrar || !nuevo) return;
      nodo.nombre = nuevo;
      nodo.nombre_propio = true;
      if (nodo.tipo === "salida") nodo.nombre_visible = nuevo;
      pintarLienzo();
      await guardarFlujo("Nodo renombrado a «" + nuevo + "» correctamente.");
    }));
}
function cerrarMenuContextual(devolverFoco) {
  const menu = $("menu-contextual");
  if (!menu) return;
  const nodo = menu._nodo;
  const piezaBanco = menu._piezaBanco;
  const focoRetorno = menu._focoRetorno;
  menu.remove();
  if (devolverFoco && focoRetorno && focoRetorno.isConnected &&
      focoRetorno.getClientRects().length) {
    focoRetorno.focus({ preventScroll: true });
  } else if (devolverFoco && nodo) {
    const elemento = document.querySelector('[data-nodo=\"' + CSS.escape(String(nodo.id)) + '\"]');
    if (elemento) elemento.focus();
  } else if (devolverFoco && piezaBanco) {
    const elemento = document.querySelector(
      '[data-banco-pieza="' + CSS.escape(String(piezaBanco)) + '"]');
    if (elemento) elemento.focus();
  }
}
/* Error Handling en llano: desde cualquier paso (o fuente) se dirigen
   sus filas apartadas a un «Ver filas con errores» ya creado o a uno
   nuevo, sin atajos ocultos. La conexión que se crea es la de error,
   visible en el lienzo como cualquier otra. */
function abrirMenuDirigirErrores(nodo, x, y) {
  cerrarMenuContextual();
  const menu = document.createElement("div");
  menu.className = "menu-contextual";
  menu.id = "menu-contextual";
  menu.setAttribute("role", "menu");
  menu.setAttribute("aria-label",
    "Dirigir los errores de " + nodo.nombre + " a un paso de errores");
  menu._nodo = nodo;
  menu.style.left = Math.max(8, Math.min(x, window.innerWidth - 280)) + "px";
  menu.style.top = Math.max(8, Math.min(y, window.innerHeight - 240)) + "px";
  const destinos = estado.flujo.nodos.filter((n) =>
    n.accion === "ver_filas_con_errores" &&
    (n.padre_id || null) === (nodo.padre_id || null) && n.id !== nodo.id);
  const yaDirigidos = new Set(estado.flujo.conexiones
    .filter((c) => c.origen_id === nodo.id && c.salida === "error")
    .map((c) => c.destino_id));
  menu.innerHTML =
    '<p class="motivo-menu">Las filas con errores de «' + escapar(nodo.nombre) +
    "» llegarán tal cual, con su motivo, al paso que elijas:</p>" +
    destinos.map((destino) =>
      '<button type="button" role="menuitem" data-dirigir-a="' +
      escapar(destino.id) + '"' +
      (yaDirigidos.has(destino.id) ? " disabled" : "") + ">" +
      (yaDirigidos.has(destino.id)
        ? "Ya dirigido a «" + escapar(destino.nombre) + "»"
        : "Dirigir a «" + escapar(destino.nombre) + "»") + "</button>").join("") +
    '<button type="button" role="menuitem" data-dirigir-nuevo>' +
    "Crear «Ver filas con errores» y dirigirlos ahí</button>" +
    '<button type="button" role="menuitem" data-dirigir-cancelar>Cancelar</button>';
  document.body.appendChild(menu);
  const rectMenu = menu.getBoundingClientRect();
  menu.style.left = Math.max(8,
    Math.min(x, window.innerWidth - rectMenu.width - 8)) + "px";
  menu.style.top = Math.max(8,
    Math.min(y, window.innerHeight - rectMenu.height - 8)) + "px";
  menu.querySelectorAll("[data-dirigir-a]").forEach((boton) =>
    boton.addEventListener("click", async () => {
      const destino = nodoDe(boton.dataset.dirigirA);
      cerrarMenuContextual();
      if (destino) await conectar(nodo, destino, "error");
    }));
  menu.querySelector("[data-dirigir-nuevo]").addEventListener("click", async () => {
    cerrarMenuContextual();
    const usados = new Set(estado.flujo.nodos.map((n) => n.nombre));
    let nombre = "Ver filas con errores";
    let numero = 2;
    while (usados.has(nombre)) { nombre = "Ver filas con errores " + numero; numero += 1; }
    const posicion = posicionJuntoA(nodo);
    const nuevo = { id: nuevoId(), tipo: "accion",
      accion: "ver_filas_con_errores", nombre, parametros: {},
      fuente_id: null, x: posicion.x, y: posicion.y,
      padre_id: nodo.padre_id || null };
    estado.flujo.nodos.push(nuevo);
    estado.flujo.conexiones.push({ id: nuevoId(), origen_id: nodo.id,
      destino_id: nuevo.id, salida: "error", puerto: 0 });
    pintarLienzo();
    if (await guardarFlujo("Errores de «" + nodo.nombre +
        "» dirigidos a «" + nombre + "».")) {
      invalidarPanelTrasFlujo();
      anunciar("Errores dirigidos a " + nombre + ".");
      abrirPanel(nuevo, "vistazo");
    }
  });
  menu.querySelector("[data-dirigir-cancelar]").addEventListener("click",
    () => cerrarMenuContextual(true));
  menu.addEventListener("keydown", (evento) => {
    const items = [...menu.querySelectorAll("button:not(:disabled)")];
    const indice = items.indexOf(document.activeElement);
    if (evento.key === "Escape") { evento.preventDefault(); cerrarMenuContextual(true); }
    else if (evento.key === "Tab") cerrarMenuContextual();
    else if (evento.key === "ArrowDown" || evento.key === "ArrowUp") {
      evento.preventDefault();
      const paso = evento.key === "ArrowDown" ? 1 : -1;
      items[(indice + paso + items.length) % items.length].focus();
    }
  });
  setTimeout(() => document.addEventListener("click",
    () => cerrarMenuContextual(), { once: true }), 0);
  const primero = menu.querySelector("button:not(:disabled)");
  if (primero) primero.focus();
}
async function quitarNodo(nodo) {
  estado.nodosSeleccionados = estado.nodosSeleccionados
    .filter((id) => id !== nodo.id &&
      !hijosDe(nodo).some((hijo) => hijo.id === id));
  limpiarSeleccionPanel("nodo", nodo.id);
  const idsFuera = new Set([nodo.id,
    ...hijosDe(nodo).map((hijo) => hijo.id)]);
  if (estado.cajaAbierta === nodo.id) estado.cajaAbierta = null;
  estado.flujo.nodos = estado.flujo.nodos.filter((n) => !idsFuera.has(n.id));
  estado.flujo.conexiones = estado.flujo.conexiones
    .filter((c) => !idsFuera.has(c.origen_id) && !idsFuera.has(c.destino_id));
  pintarLienzo();
  if (await guardarFlujo("Paso «" + nodo.nombre + "» quitado correctamente."))
    invalidarPanelTrasFlujo();
  const siguiente = document.querySelector(".nodo") || $("boton-anadir-salida");
  if (siguiente && document.activeElement === document.body) siguiente.focus();
}
function abrirAyuda(nodo) {
  abrirAyudaAccion(accionDeNodo(nodo), null, nodo);
}
/* Informacion completa antes de anadir: que hace, que
   necesitas (entradas y parametros reales del catalogo, en llano)
   y que obtienes, con boton de anadir solo desde el banco. */
function abrirAyudaAccion(accion, elementoFoco, nodo) {
  if (!accion) return;
  abrirAyudaTexto(accion.nombre, descripcionCortaPieza(accion),
    accion.ejemplo ? "Ejemplo: " + accion.ejemplo +
      " El ejemplo con tus datos lo ves al añadirla, en su editor." : "",
    elementoFoco, nodo);
  const entradas = accion.max_entradas ?? accion.num_entradas ?? 1;
  const parametros = (accion.parametros || [])
    .map((parametro) => parametro.etiqueta).filter(Boolean);
  const necesitas = (entradas > 1
      ? "Dos tablas conectadas a esta pieza. "
      : "Una tabla conectada a esta pieza. ") +
    (parametros.length
      ? "Al editarla dirás: " + parametros.slice(0, 6).join(", ") +
        (parametros.length > 6 ? "…" : "") + "."
      : "No pide nada más para empezar.");
  const info = $("dialogo-ayuda-info");
  info.innerHTML =
    "<div><h3>Qué hace</h3><p>" + escapar(accion.descripcion || "") +
    "</p></div>" +
    "<div><h3>Qué necesitas</h3><p>" + escapar(necesitas) + "</p></div>" +
    "<div><h3>Qué obtienes</h3><p>Una tabla con el resultado de «" +
    escapar(accion.nombre) + "», lista para conectar al siguiente " +
    "paso o a una Salida. Tu original no se toca.</p></div>";
  info.hidden = false;
  const desdeBanco = !nodo && elementoFoco && elementoFoco.dataset &&
    (elementoFoco.dataset.ayudaAccion || elementoFoco.dataset.accion);
  const anadir = $("ayuda-anadir-pieza");
  anadir.hidden = !desdeBanco;
  anadir.onclick = desdeBanco ? async () => {
    $("dialogo-ayuda").close();
    await anadirDesdePanel(accion.id);
  } : null;
}
/* Info (ⓘ/Ayuda) como cuadro encima de lo que haya: al abrirla se
   guarda dónde estaba la persona (elemento, nodo, etapa y
   desplazamientos de la página, la paleta y el cuadro de edición) y
   al cerrarla se vuelve ahí. Cerrar la info solo cierra la info:
   ni el cuadro de edición ni la paleta de pasos se tocan. */
function abrirAyudaTexto(titulo, descripcion, ejemplo, elementoFoco, nodo) {
  estado.ayudaRetorno = {
    elemento: elementoFoco || null,
    nodo: nodo || null,
    etapa: estado.etapa,
    desplazamientoPagina: window.scrollY,
    desplazamientoPaleta: $("panel-pasos").hidden
      ? null : $("panel-pasos").scrollTop,
    desplazamientoEdicion: $("dialogo-nodo").open
      ? $("dialogo-nodo").scrollTop : null,
  };
  $("dialogo-ayuda-info").hidden = true;
  $("dialogo-ayuda-info").innerHTML = "";
  $("ayuda-anadir-pieza").hidden = true;
  $("dialogo-ayuda-titulo").textContent = titulo;
  $("dialogo-ayuda-descripcion").textContent = descripcion;
  $("dialogo-ayuda-ejemplo").textContent = ejemplo;
  /* Si la ayuda avisa de que falta R, lleva la acción en el propio
     cuadro: ningún aviso de falta de R es solo informativo. */
  $("ayuda-acciones-r").hidden =
    !esAvisoFaltaR(descripcion + " " + ejemplo);
  if (!$("dialogo-ayuda").open) $("dialogo-ayuda").showModal();
}
$("ayuda-cerrar").addEventListener("click", () => $("dialogo-ayuda").close());
$("dialogo-ayuda").addEventListener("click", (evento) => {
  if (clicFueraDeDialogo($("dialogo-ayuda"), evento))
    $("dialogo-ayuda").close();
});
$("dialogo-ayuda").addEventListener("cancel", (evento) => {
  /* Escape cierra solo la info, igual que el clic fuera y Cerrar. */
  evento.preventDefault();
  $("dialogo-ayuda").close();
});
$("dialogo-ayuda").addEventListener("keydown", (evento) => {
  /* Tab circula dentro de la Ayuda:
     con solo «Cerrar» enfocable, Mayús+Tab del modal nativo
     pasaba por BODY entre «Cerrar» y «Cerrar» y el contorno
     desaparecía. Mismo patrón que el detalle del Dashboard;
     con las acciones de R visibles, también circulan ellas. */
  if (evento.key !== "Tab") return;
  const dialogo = $("dialogo-ayuda");
  const enfocables = [...dialogo.querySelectorAll(
    'a[href], button:not([disabled]), ' +
    'input:not([disabled]), select:not([disabled]), ' +
    'textarea:not([disabled]), ' +
    '[tabindex]:not([tabindex="-1"])')]
    .filter((el) => el.offsetParent !== null);
  if (!enfocables.length) return;
  const primero = enfocables[0];
  const ultimo = enfocables[enfocables.length - 1];
  const dentro = enfocables.includes(document.activeElement);
  const enfocarAyuda = (el) => {
    el.focus({ preventScroll: true });
    el.scrollIntoView({ block: "nearest", behavior: "instant" });
  };
  if (evento.shiftKey &&
      (!dentro || document.activeElement === primero)) {
    evento.preventDefault();
    enfocarAyuda(ultimo);
  } else if (!evento.shiftKey &&
      (!dentro || document.activeElement === ultimo)) {
    evento.preventDefault();
    enfocarAyuda(primero);
  }
});
$("dialogo-ayuda").addEventListener("close", () => {
  const retorno = estado.ayudaRetorno;
  estado.ayudaRetorno = null;
  if (!retorno || retorno.etapa !== estado.etapa) return;
  if (retorno.elemento && retorno.elemento.isConnected)
    retorno.elemento.focus({ preventScroll: true });
  else if (retorno.nodo && estado.etapa === "trabajo") {
    const elemento = document.querySelector(
      '[data-nodo=\"' + CSS.escape(String(retorno.nodo.id)) + '\"]');
    if (elemento) elemento.focus({ preventScroll: true });
  }
  if (retorno.desplazamientoEdicion !== null && $("dialogo-nodo").open)
    $("dialogo-nodo").scrollTop = retorno.desplazamientoEdicion;
  if (retorno.desplazamientoPaleta !== null && !$("panel-pasos").hidden)
    $("panel-pasos").scrollTop = retorno.desplazamientoPaleta;
  window.scrollTo(0, retorno.desplazamientoPagina);
});
/* El cuadro de edición tiene su propio retorno: al cerrarlo, el foco
   vuelve a su nodo en el lienzo. No comparte manejador con la info,
   para que cerrar una no arrastre al otro. */
$("dialogo-nodo").addEventListener("close", () => {
  const nodo = estado.focoAlCerrar;
  estado.focoAlCerrar = null;
  if (nodo && estado.etapa === "trabajo" && !$("dialogo-ayuda").open) {
    if (listaPasosVisible) {
      pintarListaPasos();
      const boton = document.querySelector(
        '[data-lista-accion="editar"][data-lista-id="' +
        CSS.escape(String(nodo.id)) + '"]') || document.querySelector(
        '[data-lista-accion="seleccionar"][data-lista-id="' +
        CSS.escape(String(nodo.id)) + '"]');
      if (boton) { boton.focus(); return; }
    }
    const elemento = document.querySelector(
      '[data-nodo=\"' + CSS.escape(String(nodo.id)) + '\"]');
    if (elemento) elemento.focus();
  }
});

/* Editor de nodo generado desde la definición de parámetros */
async function columnasDeEntrada(nodo) {
  const columnas = { 0: null, 1: null };
  estado.filasEntrada = { 0: null, 1: null };
  estado.totalesEntrada = { 0: null, 1: null };
  /* Nombre del paso de origen de cada puerto, para nombrar la
     tabla de cada lista de columnas en pasos de dos entradas. */
  estado.nombresEntrada = {};
  for (const conexion of estado.flujo.conexiones.filter(
      (c) => c.destino_id === nodo.id && c.salida !== "salida_caja")) {
    const origen = nodoDe(conexion.origen_id);
    if (origen) estado.nombresEntrada[conexion.puerto] = origen.nombre;
  }
  /* «Cambiar valores» elige la celda viendo los datos: necesita más
     filas que la muestra de 3 de los demás editores (hasta 100). */
  const limite = ["modificar_unico_valor", "comprobar_calidad"]
    .includes(nodo.accion) ? 100 : 3;
  for (const conexion of estado.flujo.conexiones.filter(
      (c) => c.destino_id === nodo.id && c.salida !== "salida_caja")) {
    try {
      const vista = await api("/api/proyectos/" + encodeURIComponent(estado.proyectoId) +
        "/nodos/" + encodeURIComponent(conexion.origen_id) +
        "/vista-previa?limite=" + limite +
        (conexion.salida === "error" ? "&solo_errores=true" : ""));
      columnas[conexion.puerto] = vista.columnas || [];
      /* Lo que de verdad llega por esta conexión: las buenas si es la
         salida correcta, las apartadas si es la de error. */
      const panel = Array.isArray(vista.filas_panel) ? vista.filas_panel : null;
      estado.filasEntrada[conexion.puerto] = panel
        ? panel.filter((f) => conexion.salida === "error" ? f.es_error : !f.es_error)
            .map((f) => f.valores)
        : (vista.filas || []);
      estado.totalesEntrada[conexion.puerto] = conexion.salida === "error"
        ? (typeof vista.total === "number" ? vista.total : null)
        : (typeof vista.total_general === "number"
            ? vista.total_general - (vista.total_filas_error_general || 0)
            : (typeof vista.total === "number" ? vista.total : null));
    } catch (error) { columnas[conexion.puerto] = null; }
  }
  return columnas;
}
const puertoDeParametro = (clave) => clave.includes("secundaria") ? 1 : 0;

/* ---------- Diálogo de paso: previa, editores y errores ---------- */
const TIPOS_LISTA_EDITOR = ["condiciones", "reglas", "claves", "orden",
  "reglas_calidad", "cambios", "operandos", "comprobaciones_datos"];
const COMPARAR_CON = [
  ["valor", "un valor que escribo"],
  ["columna", "otra columna"],
  ["hoy", "hoy"],
  ["vacio", "vacío"],
];
const puertoDeParametroEditor = (parametro) =>
  typeof parametro.puerto === "number" ? parametro.puerto
    : (parametro.clave.includes("secundaria") ||
       parametro.clave === "columnas_a_traer" ? 1 : 0);
/* Tabla nombrada de una entrada, para encabezar su lista de
   columnas en pasos de dos o más entradas: cada lista dice de qué
   tabla es, sin mezclar las columnas de las demás. */
function etiquetaTablaEntradaEditor(puerto) {
  const nombre = (estado.nombresEntrada || {})[puerto];
  const cual = puerto === 0 ? "la tabla principal"
    : puerto === 1 ? "la segunda tabla"
    : "la tabla " + (puerto + 1);
  return "Columnas de " + cual +
    (nombre ? ": «" + nombre + "»" : "") + ".";
}
/* Columnas en lista con tipo en llano y buscador. Una
   columna existente siempre se elige de la lista de columnas
   reales de la tabla, nunca se escribe a mano. Sin conectar no
   hay lista todavía: se dice y la elección guardada, si la había,
   se conserva marcada; nada se guarda a medias (solo completo). */
function filaColumnaEditorHtml(nombre, tipoLlano, tipoInput, grupo,
    marcada, papel, nota, nombreVisible) {
  return '<label class="fila-columna-editor' + (marcada ? " elegida" : "") +
    '" data-fila-columna-buscar data-nombre-columna="' +
    escapar(String(nombreVisible || nombre).toLowerCase()) + '">' +
    '<input type="' + tipoInput + '"' +
    (grupo ? ' name="' + escapar(grupo) + '"' : "") +
    ' value="' + escapar(nombre) + '"' +
    (tipoInput === "radio" ? " data-radio-columna" : " data-casilla-columna") +
    (marcada ? " checked" : "") + ">" +
    '<span class="textos-columna"><span class="nombre-columna">' +
    escapar(nombreVisible || nombre) +
    '</span><span class="tipo-columna">' +
    escapar(tipoLlano) + (nota || "") + "</span></span>" +
    (papel ? '<span class="papel-columna" data-papel-columna' +
      (marcada ? "" : " hidden") + ">" + escapar(papel) + "</span>" : "") +
    "</label>";
}
function buscadorColumnasHtml(idBase, total) {
  return '<div class="buscador-columnas">' +
    '<label class="solo-lectores" for="' + idBase + '-buscar">' +
    "Buscar columna por nombre</label>" +
    '<input type="search" id="' + idBase + '-buscar" ' +
    'data-buscar-columnas placeholder="Buscar columna…" ' +
    'autocomplete="off">' +
    '<p class="cuenta-columnas" data-cuenta-columnas role="status">' +
    total + (total === 1 ? " columna" : " columnas") + "</p></div>";
}
function papelColumnaParametro(accion, parametro) {
  if (parametro.clave === "agrupar") return "Agrupar por";
  if (parametro.clave === "columnas_a_traer" ||
      parametro.clave === "columnas_secundaria_a_anadir") return "Traer";
  if (parametro.clave.startsWith("claves") ||
      parametro.clave.startsWith("columnas_clave")) return "Clave";
  if (parametro.clave === "columnas_grupo") return "Agrupar por";
  if (["Columnas", "Medidas"].includes(parametro.etiqueta)) return "Elegida";
  return parametro.etiqueta;
}
function selectorColumnaUnicaHtml(id, columnas, valor, opciones) {
  const opts = opciones || {};
  const lista = (columnas || []).filter((columna) =>
    !opts.tipos || !opts.tipos.length ||
    opts.tipos.includes(columna.tipo) || columna.nombre === valor);
  const guardada = valor && valor !== "todas" &&
    !lista.some((c) => c.nombre === valor);
  let filas = "";
  if (opts.etiquetaVacia !== null)
    filas += filaColumnaEditorHtml("", "—", "radio", id + "-radio",
      !valor, "", "", opts.etiquetaVacia || "Sin elegir todavía");
  if (opts.incluirTodas)
    filas += filaColumnaEditorHtml("todas", "todas", "radio",
      id + "-radio", valor === "todas", opts.papel || "", "",
      "Todas las columnas");
  filas += lista.map((columna) => filaColumnaEditorHtml(columna.nombre,
    nombreTipo(columna.tipo), "radio", id + "-radio",
    columna.nombre === valor, opts.papel || "")).join("");
  if (guardada)
    filas += filaColumnaEditorHtml(valor, "guardada", "radio",
      id + "-radio", true, opts.papel || "");
  const total = lista.length + (guardada ? 1 : 0);
  return '<div class="selector-columnas" data-selector-columnas>' +
    buscadorColumnasHtml(id, total) +
    '<div class="lista-columnas" role="radiogroup" aria-label="' +
    escapar(opts.etiqueta || "Elige una columna") + '">' + filas +
    '<p class="sin-columnas-busqueda" data-sin-columnas hidden>' +
    "Ninguna columna se llama así. Borra la búsqueda para verlas " +
    "todas.</p></div>" +
    '<select id="' + id + '" class="oculto-columna" tabindex="-1" ' +
    'aria-hidden="true" ' + (opts.atributos || "") + ">" +
    opcionesColumna(columnas || [], valor || "", opts.incluirTodas,
      opts.tipos, opts.etiquetaVacia || undefined) + "</select></div>";
}
function controlColumnaEditor(id, puerto, valor, etiqueta, papel) {
  const columnas = estado.columnasEntrada[puerto];
  if (columnas)
    return selectorColumnaUnicaHtml(id, columnas, valor || "",
      { atributos: "data-columna-editor", etiqueta: etiqueta,
        papel: papel || etiqueta || "Elegida" });
  return '<div class="selector-columnas" data-selector-columnas>' +
    '<p class="ayuda">Conecta el paso para elegir la columna de la ' +
    "lista.</p>" +
    (valor ? '<div class="lista-columnas">' +
      filaColumnaEditorHtml(valor, "guardada", "radio", id + "-radio",
        true, papel || etiqueta || "Elegida") + "</div>" : "") +
    '<select id="' + id + '" class="oculto-columna" tabindex="-1" ' +
    'aria-hidden="true" data-columna-editor>' +
    '<option value="">Conecta el paso para elegir la columna</option>' +
    (valor ? '<option value="' + escapar(valor) + '" selected>' +
      escapar(valor) + " (guardada)</option>" : "") + "</select></div>";
}
function opcionesOperador(valorActual) {
  return OPERADORES_CONDICION.map(([valor, etiqueta]) =>
    '<option value="' + valor + '"' +
    (valor === valorActual ? " selected" : "") + ">" + etiqueta +
    "</option>").join("");
}
function opcionesCompararCon(valorActual) {
  return COMPARAR_CON.map(([valor, etiqueta]) =>
    '<option value="' + valor + '"' +
    (valor === valorActual ? " selected" : "") + ">" + etiqueta +
    "</option>").join("");
}
const compararConDe = (condicion) => condicion.comparar_con ||
  (condicion.operador === "vacio" || condicion.operador === "no_vacio"
    ? "vacio" : "valor");
/* Comparación de textos: aviso en llano de qué comparación se usa,
   titular y dos líneas, junto a la casilla «Comparar tal cual». */
function textoAvisoComparacion(marcada) {
  return marcada
    ? "Comparación tal cual. Las mayúsculas y los espacios del " +
      "principio y del final cuentan: «Sevilla», «sevilla» y " +
      "« Sevilla » son valores distintos. Los acentos cuentan " +
      "siempre: «Cadiz» y «Cádiz» no son lo mismo."
    : "Comparación sin distinguir mayúsculas ni espacios. " +
      "«Sevilla», «sevilla» y « Sevilla » cuentan como lo mismo. " +
      "Marca «Comparar tal cual» si deben contar como valores " +
      "distintos.";
}
const esTalCualGuardado = (valor) => valor === true || valor === 1 ||
  valor === "sí" || valor === "si" || valor === "true";
function casillaComparacionHtml(idBase, marcada, oculta) {
  return '<div class="subcampo casilla-si-no" ' +
    'data-comparacion-envoltura' + (oculta ? " hidden" : "") +
    '><label for="' + idBase + '-tal-cual">' +
    '<input type="checkbox" id="' + idBase + '-tal-cual" ' +
    'data-comparar-tal-cual' + (marcada ? " checked" : "") +
    "> Comparar tal cual</label>" +
    '<p class="criterio-visible" data-aviso-comparacion role="status">' +
    escapar(textoAvisoComparacion(marcada)) + "</p></div>";
}
/* Campos de una condición (columna → operador en palabras → comparar
   con), enseñando solo el campo que toca según la comparación. */
function camposCondicionHtml(clave, indice, condicion, prefijo, conTalCual) {
  const idBase = "param-" + idSeguro(clave) + "-" + indice;
  const operador = condicion.operador || "igual";
  const comparar = compararConDe(condicion);
  const sinComparacion = operador === "vacio" || operador === "no_vacio";
  return '<div class="subcampo"><label for="' + idBase + '-columna-buscar">' +
    prefijo + 'Columna</label>' +
    controlColumnaEditor(idBase + "-columna", 0, condicion.columna,
      "Columna de la condición",
      estado.accionEditando && estado.accionEditando.id === "filtrar"
        ? "Filtrar por" : "Condición") +
    '</div><div class="subcampo"><label for="' + idBase + '-operador">' +
    'Condición</label><select id="' + idBase + '-operador" data-cond-operador>' +
    opcionesOperador(operador) + "</select></div>" +
    '<div class="subcampo" data-cond-comparar-envoltura' +
    (sinComparacion ? " hidden" : "") + '><label for="' + idBase +
    '-comparar">Comparar con</label><select id="' + idBase +
    '-comparar" data-cond-comparar>' + opcionesCompararCon(comparar) +
    "</select></div>" +
    '<div class="subcampo" data-cond-valor-envoltura' +
    (sinComparacion || comparar !== "valor" ? " hidden" : "") +
    '><label for="' + idBase + '-valor">Valor</label>' +
    '<input type="text" id="' + idBase + '-valor" data-cond-valor value="' +
    escapar(condicion.valor === undefined || condicion.valor === null
      ? "" : condicion.valor) + '"></div>' +
    '<div class="subcampo" data-cond-columna-comparar-envoltura' +
    (sinComparacion || comparar !== "columna" ? " hidden" : "") +
    '><label for="' + idBase + '-columna-comparar-buscar">Otra columna</label>' +
    controlColumnaEditor(idBase + "-columna-comparar", 0,
      condicion.columna_comparar, "Otra columna", "Comparar con") +
    "</div>" +
    (conTalCual
      ? casillaComparacionHtml(idBase,
          esTalCualGuardado(condicion.comparar_tal_cual), false)
      : "");
}
function filaCondicionHtml(parametro, indice, condicion) {
  return '<div class="fila-editor fila-condicion" data-fila-editor="' +
    indice + '">' +
    camposCondicionHtml(parametro.clave, indice, condicion, "",
      estado.accionEditando && estado.accionEditando.id === "filtrar") +
    '<button type="button" class="boton secundario boton-icono-editor" ' +
    'data-quitar-fila="' + indice + '" aria-label="Quitar la condición ' +
    (indice + 1) + '">× Quitar</button></div>';
}
function tarjetaReglaHtml(parametro, indice, regla, total) {
  const idBase = "param-" + idSeguro(parametro.clave) + "-" + indice;
  return '<div class="tarjeta-regla" data-fila-editor="' + indice + '">' +
    '<div class="tarjeta-regla-cabecera"><strong>Regla ' + (indice + 1) +
    '</strong>' +
    '<button type="button" class="boton secundario boton-icono-editor" ' +
    'data-subir-fila="' + indice + '" aria-label="Subir la regla ' +
    (indice + 1) + '"' + (indice === 0 ? " disabled" : "") + ">↑ Subir</button>" +
    '<button type="button" class="boton secundario boton-icono-editor" ' +
    'data-bajar-fila="' + indice + '" aria-label="Bajar la regla ' +
    (indice + 1) + '"' + (indice === total - 1 ? " disabled" : "") +
    ">↓ Bajar</button>" +
    '<button type="button" class="boton secundario boton-icono-editor" ' +
    'data-quitar-fila="' + indice + '" aria-label="Quitar la regla ' +
    (indice + 1) + '">× Quitar</button></div>' +
    '<div class="fila-editor fila-condicion">' +
    camposCondicionHtml(parametro.clave, indice, regla, "Si ") +
    '<div class="subcampo"><label for="' + idBase +
    '-resultado">Entonces, el resultado es</label>' +
    '<input type="text" id="' + idBase + '-resultado" data-regla-resultado ' +
    'value="' + escapar(regla.resultado === undefined || regla.resultado === null
      ? "" : regla.resultado) + '"></div></div></div>';
}
function opcionesOperadorUnion(valorActual) {
  return OPERADORES_UNION.map(([valor, etiqueta]) =>
    '<option value="' + valor + '"' +
    (valor === valorActual ? " selected" : "") + ">" + etiqueta +
    "</option>").join("");
}
function filaClaveHtml(parametro, indice, clavePar) {
  const idBase = "param-" + idSeguro(parametro.clave) + "-" + indice;
  /* Cada clave nombra su tabla: la principal y la segunda, con el
     nombre del paso de origen de cada entrada. */
  const nombrePrincipal = (estado.nombresEntrada || {})[0];
  const nombreSegunda = (estado.nombresEntrada || {})[1];
  const etiquetaPrincipal = "Columna de la tabla principal" +
    (nombrePrincipal ? " «" + nombrePrincipal + "»" : "");
  const etiquetaSegunda = "Columna de la segunda tabla" +
    (nombreSegunda ? " «" + nombreSegunda + "»" : "");
  return '<div class="fila-editor fila-clave" data-fila-editor="' + indice +
    '"><div class="subcampo"><label for="' + idBase +
    '-principal-buscar">' + escapar(etiquetaPrincipal) + '</label>' +
    controlColumnaEditor(idBase + "-principal", 0, clavePar.principal,
      etiquetaPrincipal, "Clave") +
    '</div><div class="subcampo"><label for="' + idBase +
    '-operador">Condición</label><select id="' + idBase +
    '-operador" data-clave-operador>' +
    opcionesOperadorUnion(clavePar.operador || "igual") +
    '</select></div><div class="subcampo"><label for="' + idBase +
    '-secundaria-buscar">' + escapar(etiquetaSegunda) + '</label>' +
    controlColumnaEditor(idBase + "-secundaria", 1, clavePar.secundaria,
      etiquetaSegunda, "Clave") +
    '</div><button type="button" class="boton secundario boton-icono-editor" ' +
    'data-quitar-fila="' + indice + '" aria-label="Quitar la condición ' +
    (indice + 1) + '">× Quitar</button></div>';
}
function filaOrdenHtml(parametro, indice, orden, total) {
  const idBase = "param-" + idSeguro(parametro.clave) + "-" + indice;
  const direccion = orden.direccion || "ascendente";
  return '<div class="fila-editor fila-orden-param" data-fila-editor="' +
    indice + '"><div class="subcampo"><label for="' + idBase +
    '-columna-buscar">Columna</label>' +
    controlColumnaEditor(idBase + "-columna", 0, orden.columna,
      "Columna del orden", "Ordenar por") +
    '</div><div class="subcampo"><label for="' + idBase +
    '-direccion">Dirección</label><select id="' + idBase +
    '-direccion" data-orden-direccion>' +
    '<option value="ascendente"' +
    (direccion === "ascendente" ? " selected" : "") +
    ">De menor a mayor</option>" +
    '<option value="descendente"' +
    (direccion === "descendente" ? " selected" : "") +
    ">De mayor a menor</option></select></div>" +
    '<button type="button" class="boton secundario boton-icono-editor" ' +
    'data-subir-fila="' + indice + '" aria-label="Subir ' +
    escapar(orden.columna || "esta columna") + ' en el orden"' +
    (indice === 0 ? " disabled" : "") + ">↑ Subir</button>" +
    '<button type="button" class="boton secundario boton-icono-editor" ' +
    'data-bajar-fila="' + indice + '" aria-label="Bajar ' +
    escapar(orden.columna || "esta columna") + ' en el orden"' +
    (indice === total - 1 ? " disabled" : "") + ">↓ Bajar</button>" +
    '<button type="button" class="boton secundario boton-icono-editor" ' +
    'data-quitar-fila="' + indice + '" aria-label="Quitar ' +
    escapar(orden.columna || "esta columna") + ' del orden">× Quitar</button></div>';
}
const REGLAS_CALIDAD = [
  ["obligatorio", "no puede estar vacía"],
  ["rango", "está en un rango"],
  ["lista", "es uno de los valores permitidos"],
  ["patron", "cumple un patrón"],
  ["longitud", "longitud entre un mínimo y un máximo"],
  ["decimales", "como máximo tantos decimales"],
  ["unico", "no se repite en la columna"],
  ["positivo", "mayor que cero"],
  ["no_negativo", "no negativo (cero o más)"],
  ["distinto_cero", "distinto de cero"],
  ["comparar_columna", "comparada con otra columna"],
  ["obligatorio_si", "obligatoria según otra columna"],
];
const DOCUMENTOS_CALIDAD = ["dni", "nif", "nie", "cif", "iban", "correo",
  "telefono", "telefono_es", "codigo_postal", "matricula", "ean13",
  "isbn13", "uuid", "url", "ip"];
/* Las opciones cambian según el tipo de la columna elegida, como en
   un Data Validator: a una fecha no se le ofrece «positivo» y a un
   número no se le ofrece «formato de texto». */
const REGLAS_POR_TIPO = {
  texto: ["obligatorio", "lista", "patron",
    "longitud", "unico"],
  entero: ["obligatorio", "rango", "lista", "patron",
    "longitud", "unico", "positivo", "no_negativo",
    "distinto_cero"],
  numero: ["obligatorio", "rango", "lista", "patron",
    "decimales", "longitud", "unico", "positivo",
    "no_negativo", "distinto_cero"],
  porcentaje: ["obligatorio", "rango", "lista", "patron",
    "decimales", "longitud", "unico", "positivo",
    "no_negativo", "distinto_cero"],
  fecha: ["obligatorio", "rango", "lista", "patron",
    "longitud", "unico"],
  fecha_hora: ["obligatorio", "rango", "lista", "patron",
    "longitud", "unico"],
  hora: ["obligatorio", "rango", "lista", "patron",
    "longitud", "unico"],
  duracion: ["obligatorio", "rango", "lista", "patron",
    "longitud", "unico", "positivo", "no_negativo", "distinto_cero"],
  si_no: ["obligatorio", "lista", "patron",
    "longitud", "unico"],
  email: ["obligatorio", "lista", "patron", "longitud", "unico"],
  url: ["obligatorio", "lista", "patron", "longitud", "unico"],
};
for (const tipoColumna of Object.keys(REGLAS_POR_TIPO))
  REGLAS_POR_TIPO[tipoColumna].push("comparar_columna", "obligatorio_si");
const FORMATOS_CALIDAD = {
  formato_fecha: [["dd/mm/aaaa", "31/12/2026 (día/mes/año)"],
    ["dd-mm-aaaa", "31-12-2026"], ["aaaa-mm-dd", "2026-12-31 (ISO)"],
    ["dd.mm.aaaa", "31.12.2026"], ["dd/mm/aa", "31/12/26"],
    ["con_hora", "31/12/2026 09:30"],
    ["iso_hora", "2026-12-31T09:30:00 (ISO con hora)"]],
  formato_numero: [["es", "español: 1.234,56"],
    ["en", "inglés: 1,234.56"], ["entero", "sin decimales: 1234"],
    ["porcentaje", "con %: 28,5 %"], ["moneda", "con €: 1.234,56 €"]],
  formato_texto: [["mayusculas", "TODO EN MAYÚSCULAS"],
    ["minusculas", "todo en minúsculas"],
    ["titulo", "Cada Palabra Con Mayúscula"],
    ["sin_espacios_extremos", "sin espacios al principio/final"],
    ["solo_letras", "solo letras y espacios"],
    ["alfanumerico", "solo letras, cifras y espacios"]],
  formato_bool: [["si_no", "sí / no"], ["true_false", "true / false"],
    ["1_0", "1 / 0"], ["s_n", "S / N"]],
  formato_hora: [["hh:mm", "09:30 (dos cifras)"],
    ["h:mm", "9:30"], ["hh:mm:ss", "09:30:05 (con segundos)"]],
};
const EXPLICACION_REGLA = {
  obligatorio: "Una celda vacía incumple; el resto de reglas no juzgan vacías.",
  tipo_correcto: "Cada valor debe encajar con el tipo declarado de la columna.",
  rango: "Escribe el mínimo, el máximo o los dos; fuera de ahí, incumple.",
  lista: "Solo valen los valores escritos, separados con «;». En texto se comparan sin distinguir mayúsculas ni espacios extremos, salvo que marques «Comparar tal cual»: entonces cuentan. En número manda el valor: 01 y 1 son el mismo número.",
  patron: "Patrón completo del valor sin espacios extremos, por ejemplo \\d{5} para cinco cifras.",
  formato_fecha: "Fecha real en ese orden de día, mes y año; se aceptan una o dos cifras y espacios extremos.",
  formato_numero: "El número debe venir escrito así, sin contar espacios extremos.",
  formato_texto: "El texto debe venir escrito así.",
  formato_bool: "Esas dos formas de decir sí/no; también se aceptan sin tilde y en cualquier capitalización.",
  longitud: "Caracteres del valor entre el mínimo y el máximo que pongas.",
  decimales: "Decimales tras la coma o el punto, como máximo los indicados.",
  unico: "Ningún valor puede repetirse en la columna, sin contar vacías. En texto, «Sevilla» y «sevilla» se repiten entre sí salvo que marques «Comparar tal cual»: entonces son valores distintos.",
  positivo: "Mayor que cero; cero y negativos incumplen.",
  no_negativo: "Cero o más; los negativos incumplen.",
  distinto_cero: "Cualquier número menos cero.",
  formato_hora: "Hora real escrita así, con minutos de 00 a 59.",
  comparar_columna: "Esta columna debe quedar así frente a la otra: por ejemplo, la fecha de fin mayor o igual que la de inicio, o el importe menor o igual que el presupuesto. En texto se compara tal cual: las mayúsculas y los espacios extremos cuentan. Si alguna viene vacía, no se juzga.",
  obligatorio_si: "Solo es obligatoria cuando la otra columna vale lo que escribas (por ejemplo, fecha de pago obligatoria si el estado es «pagada»); sin valor, cuando la otra viene rellena. En texto, ese valor se compara sin distinguir mayúsculas ni espacios extremos, salvo que marques «Comparar tal cual».",
  dni: "8 cifras y su letra de control, como 12345678Z.",
  telefono_es: "9 cifras empezando por 6, 7, 8 o 9, como 612 345 678; se admite +34 delante.",
  telefono: "Con prefijo de país, como +34 612 345 678; sin prefijo, 9 cifras españolas.",
  correo: "Nombre, arroba y dominio con extensión, como nombre@dominio.es.",
};
function reglasCalidadParaColumna(nombreColumna, reglaActual) {
  const columna = (estado.columnasEntrada[0] || [])
    .find((c) => c.nombre === nombreColumna);
  const permitidas = columna && REGLAS_POR_TIPO[columna.tipo]
    ? REGLAS_POR_TIPO[columna.tipo]
    : REGLAS_CALIDAD.map(([valor]) => valor);
  const lista = permitidas.includes(reglaActual) || !reglaActual
    ? permitidas : [reglaActual, ...permitidas];
  return lista.map((valor) => {
    const entrada = REGLAS_CALIDAD.find(([v]) => v === valor);
    return [valor, entrada ? entrada[1] : valor];
  });
}
/* Criterio visible de una regla de calidad, donde se elige: tipo de
   la columna, formato exigido y criterio aplicado, sin abrir ayuda. */
const DOCUMENTOS_CON_CONTROL = ["dni", "nif", "nie", "cif", "iban", "ean13", "isbn13"];
const EJEMPLO_DOCUMENTO = {
  dni: "12345678Z (8 cifras y letra de control)",
  nif: "12345678Z o B12345678, con su control",
  nie: "X1234567L (X, Y o Z, 7 cifras y letra)",
  cif: "B12345678 (letra, 7 cifras y control)",
  iban: "ES91 2100 0418 4502 0005 1332",
  correo: "nombre@dominio.es",
  telefono: "+34 612 345 678 (con prefijo de país)",
  telefono_es: "612 345 678 (9 cifras desde 6, 7, 8 o 9)",
  codigo_postal: "41001 (5 cifras)",
  matricula: "1234BCD (4 cifras y 3 letras)",
  ean13: "13 cifras con dígito de control",
  isbn13: "978… (13 cifras con control)",
  uuid: "123e4567-e89b-12d3-a456-426614174000",
  url: "https://ejemplo.es",
  ip: "192.168.0.15",
};
