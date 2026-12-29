"use strict";
/* Buscador de columnas y sincronía radio/casilla con su control,
   igual que en el editor de nodos. */
$("dialogo-pieza-banco").addEventListener("input", (evento) => {
  const buscador = evento.target.closest("[data-buscar-columnas]");
  if (!buscador) return;
  const zona = buscador.closest("[data-selector-columnas]");
  if (!zona) return;
  const texto = buscador.value.trim().toLowerCase();
  let visibles = 0, total = 0, algunaVisible = false;
  zona.querySelectorAll("[data-fila-columna-buscar]").forEach((fila) => {
    const coincide = !texto ||
      (fila.dataset.nombreColumna || "").includes(texto);
    fila.hidden = !coincide;
    if (coincide) algunaVisible = true;
    const entrada = fila.querySelector("input");
    if (!entrada || entrada.value === "") return;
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
});
$("dialogo-pieza-banco").addEventListener("change", (evento) => {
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
      control.dataset.tocado = "1";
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
});

/* ---------- Salida a Dashboard sin hoja ----------
   Conectar a la pieza Salida y pulsar «▶ Ejecutar banco» es todo
   el gesto: al terminar, el Dashboard lleva exactamente lo
   conectado, una tarjeta por pieza. La confirmación vive en la
   segunda fila de la cabecera, como chip con las cuentas que
   cuadran e «Ir a Dashboard»; los avisos van dentro del chip,
   que solo crece si los hay. En móvil el chip baja a una tercera
   fila fina y se abrevia. */
function pintarResultadoDashboard(dashboard) {
  const zona = $("banco-dashboard-resultado");
  if (!zona) return;
  if (!dashboard) { zona.hidden = true; zona.innerHTML = ""; return; }
  const avisos = dashboard.avisos || [];
  /* El titular viene compuesto: distingue resultados y fallos.
     Solo se abrevia en móvil el « en el Dashboard», como antes. */
  const mensaje = escapar(dashboard.mensaje || "").replace(
    " en el Dashboard",
    '<span class="en-dashboard"> en el Dashboard</span>');
  const conFallos = (dashboard.resultados || [])
    .some((resultado) => resultado.fallo);
  zona.classList.toggle("con-fallos", conFallos);
  zona.innerHTML = '<p class="banco-dashboard-mensaje">' +
    mensaje + "</p>" +
    '<button type="button" class="boton banco-ir-dashboard" ' +
    'id="banco-ir-dashboard">Ir a Dashboard →</button>' +
    (avisos.length
      ? '<ul class="banco-dashboard-avisos">' + avisos.map((aviso) =>
          "<li>⚠ " + escapar(aviso) + "</li>").join("") + "</ul>"
      : "");
  zona.hidden = false;
  /* Con el chip en la fila, las familias vuelven al principio:
     «Entrada de la mesa» se ve primera, como al abrir. */
  const grupos = $("banco-grupos-piezas");
  if (grupos) grupos.scrollLeft = 0;
  $("banco-ir-dashboard").addEventListener("click", () =>
    mostrarEtapa("informes"));
  anunciar([dashboard.mensaje, ...avisos].join(" "));
}

/* Menú contextual del banco: clic derecho o
   Mayús+ en una pieza, como en Trabajo con los datos. Mismas
   acciones que ya tienen sus botones; nada nuevo ni mágico. */
function navegarMenuContextual(menu) {
  menu.addEventListener("keydown", (evento) => {
    const items = [...menu.querySelectorAll("button:not(:disabled)")];
    const indice = items.indexOf(document.activeElement);
    if (evento.key === "Escape") {
      evento.preventDefault(); cerrarMenuContextual(true);
    } else if (evento.key === "Tab") cerrarMenuContextual();
    else if (evento.key === "ArrowDown" || evento.key === "ArrowUp") {
      evento.preventDefault();
      const paso = evento.key === "ArrowDown" ? 1 : -1;
      items[(indice + paso + items.length) % items.length].focus();
    } else if (evento.key === "Home") {
      evento.preventDefault(); items[0].focus();
    } else if (evento.key === "End") {
      evento.preventDefault(); items[items.length - 1].focus();
    }
  });
  setTimeout(() => document.addEventListener("click",
    () => cerrarMenuContextual(), { once: true }), 0);
}
function colocarMenuContextual(menu, x, y) {
  document.body.appendChild(menu);
  const rectMenu = menu.getBoundingClientRect();
  menu.style.left = Math.max(8,
    Math.min(x, window.innerWidth - rectMenu.width - 8)) + "px";
  menu.style.top = Math.max(8,
    Math.min(y, window.innerHeight - rectMenu.height - 8)) + "px";
}
function verDatosPiezaBanco(piezaId) {
  seleccionarPiezaBanco(piezaId);
  fijarPanelBanco(false);
  const titulo = $("banco-panel-titulo");
  if (titulo) titulo.focus();
}
function abrirMenuContextualBanco(pieza, x, y, conTeclado) {
  cerrarMenuContextual();
  const catalogo = bancoCatalogo(pieza.tipo);
  const menu = document.createElement("div");
  menu.className = "menu-contextual";
  menu.id = "menu-contextual";
  menu.setAttribute("role", "menu");
  menu.setAttribute("aria-label", "Acciones de la pieza " + pieza.nombre);
  menu._piezaBanco = pieza.id;
  menu.innerHTML =
    '<button type="button" role="menuitem" data-op-banco="editar">Editar pieza</button>' +
    '<button type="button" role="menuitem" data-op-banco="renombrar">Renombrar…</button>' +
    '<button type="button" role="menuitem" data-op-banco="ver">Ver datos</button>' +
    '<button type="button" role="menuitem" data-op-banco="ayuda">Ayuda</button>' +
    '<button type="button" role="menuitem" data-op-banco="ejecutar">▶ Ejecutar hasta aquí</button>' +
    ((catalogo.salidas || []).length
      ? '<button type="button" role="menuitem" data-op-banco="conectar">Conectar desde aquí</button>'
      : "") +
    '<button type="button" role="menuitem" data-op-banco="codigo">Ver código R de esta pieza</button>' +
    '<button type="button" role="menuitem" data-op-banco="eliminar">Eliminar</button>';
  colocarMenuContextual(menu, x, y);
  menu.querySelectorAll("[data-op-banco]").forEach((boton) =>
    boton.addEventListener("click", async (evento) => {
      evento.stopPropagation();
      const op = boton.dataset.opBanco;
      cerrarMenuContextual();
      if (op === "renombrar") {
        const nuevo = await pedirTextoCapa({
          titulo: "Renombrar la pieza",
          texto: "Por defecto lleva el nombre de la pieza; si " +
            "pones uno, la tarjeta enseña el tuyo.",
          valor: pieza.nombre, aceptar: "Guardar nombre" });
        if (nuevo !== null) {
          pieza.nombre = nombreAlAplicarBanco(pieza, nuevo);
          pintarPiezasBanco();
          await guardarBanco();
          mensaje("mensaje-banco", "Pieza renombrada a «" +
            pieza.nombre + "» correctamente.", "exito");
        }
      } else if (op === "editar") abrirEditorPiezaBanco(pieza.id);
      else if (op === "ver") verDatosPiezaBanco(pieza.id);
      else if (op === "ayuda") {
        abrirAyudaTexto(catalogo.titulo || pieza.nombre,
          (catalogo.descripcion || "") + ". " +
            explicacionEstadoBanco(pieza),
          "Botón derecho (o Mayús+F10) en la pieza abre este menú, " +
            "como en Trabajo con los datos.", null, null);
      } else if (op === "ejecutar") {
        estado.bancoSeleccionada = pieza.id;
        await ejecutarBanco(pieza.id);
      } else if (op === "conectar") {
        estado.bancoConectandoDesde = pieza.id;
        pintarPiezasBanco();
        const textoConectar = "Conectando desde «" + pieza.nombre +
          "»: pulsa la pieza destino para poner el cable, o arrastra " +
          "hasta ella. Escape cancela.";
        mensaje("mensaje-banco", textoConectar, "aviso-msg");
        anunciar(textoConectar);
        const elemento = document.querySelector(
          '[data-banco-pieza="' + CSS.escape(String(pieza.id)) + '"]');
        if (elemento) elemento.focus();
      } else if (op === "codigo") {
        seleccionarPiezaBanco(pieza.id);
        fijarPanelBanco(false);
        try {
          await cargarCodigoBanco();
          $("banco-codigo-r").focus();
        } catch (error) { mostrarErrorCodigoBanco(error); }
      } else if (op === "eliminar") {
        const avisoDashboard = pieza.dashboard &&
            pieza.dashboard.en_dashboard
          ? " Tiene la tarjeta «" + pieza.dashboard.en_dashboard.nombre +
            "» en el Dashboard, que se retirará en la siguiente " +
            "ejecución del banco."
          : "";
        if (await confirmarCapa({
            titulo: "¿Eliminar la pieza «" + pieza.nombre + "»?",
            texto: "Sus cables también se quitan." + avisoDashboard,
            aceptar: "Eliminar la pieza", peligro: true })) {
          await quitarPiezaBanco(pieza.id, true);
        }
      }
    }));
  navegarMenuContextual(menu);
  if (conTeclado) menu.querySelector("[data-op-banco]").focus();
}
function abrirMenuContextualCableBanco(cable, x, y) {
  cerrarMenuContextual();
  const origen = bancoPieza(cable.origen_id);
  const destino = bancoPieza(cable.destino_id);
  const menu = document.createElement("div");
  menu.className = "menu-contextual";
  menu.id = "menu-contextual";
  menu.setAttribute("role", "menu");
  menu.setAttribute("aria-label", "Acciones del cable de " +
    (origen ? origen.nombre : "?") + " a " + (destino ? destino.nombre : "?"));
  menu._piezaBanco = cable.origen_id;
  menu.innerHTML =
    '<button type="button" role="menuitem" data-op-cable="ver">Ver datos que pasan aquí</button>' +
    '<button type="button" role="menuitem" data-op-cable="quitar">Quitar cable</button>';
  colocarMenuContextual(menu, x, y);
  menu.querySelectorAll("[data-op-cable]").forEach((boton) =>
    boton.addEventListener("click", async (evento) => {
      evento.stopPropagation();
      const op = boton.dataset.opCable;
      cerrarMenuContextual();
      estado.bancoCableSeleccionado = cable.id;
      estado.bancoSeleccionada = cable.origen_id;
      if (op === "ver") {
        pintarPiezasBanco(); pintarConfigBanco();
        fijarPanelBanco(false);
        await inspeccionarBanco({ cable_id: cable.id });
        const titulo = $("banco-panel-titulo");
        if (titulo) titulo.focus();
      } else if (op === "quitar") {
        estado.banco.cables = (estado.banco.cables || [])
          .filter((item) => item.id !== cable.id);
        estado.bancoCableSeleccionado = null;
        if (await guardarBanco(null)) recogerPanelBancoTrasQuitar(
          "Cable quitado. La ventana de datos se ha recogido: " +
          "pulsa una pieza o un cable para ver los datos que pasan.");
      }
    }));
  navegarMenuContextual(menu);
}
async function ejecutarBanco(hastaPiezaId) {
  if (bancoBloqueadoSinR()) return;
  if (hastaPiezaId && (bancoPieza(hastaPiezaId) || {}).sin_guardar) {
    mensaje("mensaje-banco",
      "La pieza nueva aún no está guardada: complétala y aplica su " +
      "paso antes de ejecutarla.", "aviso-msg");
    return;
  }
  const borradores = borradoresBancoLocales();
  try {
    estado.banco = reinsertarBorradoresBanco(
      await apiJson(bancoUrl() + "/ejecutar", "POST",
        { hasta_pieza_id: hastaPiezaId || null }), borradores);
    pintarBanco();
    limpiarAnuncioConexionBanco();
    const ejecucion = estado.banco.ejecucion || {};
    pintarResultadoDashboard(ejecucion.dashboard || null);
    if (!ejecucion.dashboard)
      mensaje("mensaje-banco", ejecucion.mensaje || "Banco ejecutado.",
        (ejecucion.errores || []).length ? "aviso-msg" : "exito");
    else mensaje("mensaje-banco", "", "");
    if (hastaPiezaId) seleccionarPiezaBanco(hastaPiezaId);
    else if (estado.bancoSeleccionada) {
      inspeccionarBanco({ pieza_id: estado.bancoSeleccionada });
    }
  } catch (error) { mensaje("mensaje-banco", error.message, "fallo"); }
}
$("banco-ejecutar-todo").addEventListener("click", () => ejecutarBanco(null));
$("banco-ejecutar-hasta").addEventListener("click", () =>
  ejecutarBanco(estado.bancoSeleccionada));
$("banco-guardar-componente").addEventListener("click", async () => {
  const nombre = $("banco-nombre-componente").value.trim();
  if (!nombre) {
    mensaje("mensaje-banco", "Ponle un nombre a tu conjunto de pasos, por ejemplo «mi análisis mensual».", "aviso-msg");
    return;
  }
  try {
    estado.banco = reinsertarBorradoresBanco(
      await apiJson(bancoUrl() + "/componentes", "POST",
        { nombre, hasta_pieza_id: estado.bancoSeleccionada || null }),
      borradoresBancoLocales());
    pintarBanco();
    mensaje("mensaje-banco",
      "Guardado como «" + nombre + "».", "exito");
  } catch (error) { mensaje("mensaje-banco", error.message, "fallo"); }
});
async function quitarPiezaBanco(piezaId, yaConfirmado) {
  const pieza = bancoPieza(piezaId);
  if (!pieza) return;
  if (!yaConfirmado && pieza.dashboard && pieza.dashboard.en_dashboard &&
      !await confirmarCapa({ titulo: "¿Quitar la pieza del banco?",
        texto: "Esta pieza tiene la tarjeta «" +
          pieza.dashboard.en_dashboard.nombre + "» en el Dashboard. " +
          "Si quitas la pieza, la tarjeta se retirará en la " +
          "siguiente ejecución del banco.",
        aceptar: "Quitar la pieza", neutro: true })) return;
  const eraBorrador = Boolean(pieza.sin_guardar);
  estado.banco.piezas = (estado.banco.piezas || []).filter((pieza) => pieza.id !== piezaId);
  estado.banco.cables = (estado.banco.cables || [])
    .filter((cable) => cable.origen_id !== piezaId && cable.destino_id !== piezaId);
  estado.bancoSeleccionada = null;
  estado.bancoCableSeleccionado = null;
  if (eraBorrador) {
    pintarBanco();
    recogerPanelBancoTrasQuitar(
      "Pieza nueva retirada de la mesa. La ventana de datos se " +
      "ha recogido: pulsa una pieza o un cable para ver los " +
      "datos que pasan.");
    return;
  }
  if (await guardarBanco(null)) recogerPanelBancoTrasQuitar(
    "Pieza quitada del banco. La ventana de datos se ha " +
    "recogido: pulsa una pieza o un cable para ver los datos " +
    "que pasan.");
}
$("banco-quitar-pieza").addEventListener("click", () => {
  if (estado.bancoSeleccionada) quitarPiezaBanco(estado.bancoSeleccionada);
});
$("banco-quitar-cable").addEventListener("click", async () => {
  if (!estado.bancoCableSeleccionado) return;
  const cableQuitado = (estado.banco.cables || [])
    .find((cable) => cable.id === estado.bancoCableSeleccionado);
  const tocaBorrador = cableQuitado &&
    [cableQuitado.origen_id, cableQuitado.destino_id]
      .some((id) => (bancoPieza(id) || {}).sin_guardar);
  estado.banco.cables = (estado.banco.cables || [])
    .filter((cable) => cable.id !== estado.bancoCableSeleccionado);
  estado.bancoCableSeleccionado = null;
  if (tocaBorrador) {
    pintarBanco();
  } else if (!await guardarBanco(null)) {
    return;
  }
  recogerPanelBancoTrasQuitar(
    "Cable quitado. La ventana de datos se ha recogido: pulsa " +
    "una pieza o un cable para ver los datos que pasan.");
});
/* Código R de la pieza: R es el lenguaje del banco. Donde
   aplica se puede tocar; editar marca la pieza como «código tocado»,
   deshacer y «volver al código generado» siempre están disponibles, y
   el código tocado solo se ejecuta al pulsar ejecutar. */
estado.bancoCodigo = null;
estado.bancoCodigoHistorial = [];
function pintarCodigoBanco(datos) {
  estado.bancoCodigo = datos;
  const zona = $("banco-codigo-r");
  zona.value = datos.codigo;
  zona.scrollTop = 0;
  zona.setSelectionRange(0, 0);
  zona.readOnly = !datos.editable || Boolean(datos.sin_guardar);
  $("banco-codigo-estado").textContent = datos.sin_guardar
    ? "Pieza nueva sin guardar todavía: este es el código R de tu " +
      "borrador, tal cual se generará. Aquí se ve y se copia; " +
      "tocarlo y guardarlo se hace en su editor, al aplicar el paso."
    : datos.propio
    ? "Paso avanzado · Mi código R: es tu código, entra «datos» y sale " +
      "«resultado». Solo se ejecuta cuando pulsas ejecutar. Semilla " +
      "visible: " + datos.semilla + "."
    : datos.tocado
      ? "Código tocado por ti: esta pieza está marcada como tal y solo " +
        "se ejecuta cuando pulsas ejecutar. Semilla visible: " + datos.semilla + "."
      : datos.editable
        ? "Código generado desde la configuración. Puedes tocarlo: al " +
          "guardarlo, la pieza quedará marcada como código tocado. " +
          "Semilla visible: " + datos.semilla + "."
        : "Código generado, solo para ver y copiar.";
  $("banco-guardar-codigo-r").textContent = datos.propio
    ? "Guardar mi código R" : "Guardar código tocado";
  $("banco-volver-codigo-r").textContent = datos.propio
    ? "Volver a la plantilla" : "Volver al código generado";
  $("banco-codigo-limites").textContent = datos.limites || "";
  $("banco-guardar-codigo-r").hidden = !datos.editable ||
    Boolean(datos.sin_guardar);
  $("banco-volver-codigo-r").hidden = !datos.editable ||
    Boolean(datos.sin_guardar);
  $("banco-deshacer-codigo-r").hidden = !datos.editable ||
    Boolean(datos.sin_guardar);
  $("banco-deshacer-codigo-r").disabled = !estado.bancoCodigoHistorial.length;
  $("banco-codigo-zona").hidden = false;
}
async function cargarCodigoBanco() {
  if (!estado.bancoSeleccionada) return null;
  const elegida = bancoPieza(estado.bancoSeleccionada);
  if (elegida && elegida.sin_guardar) {
    /* Sin guardar no hay pieza en el proyecto, pero su código ya
       existe: es el del borrador, el mismo que enseña su editor.
       Se pide a la previa del borrador y se ve aquí, en datos que
       pasan, sin guardar nada. */
    const previa = await apiJson(bancoUrl() + "/previa", "POST", {
      pieza: { id: elegida.id, tipo: elegida.tipo,
        nombre: elegida.nombre,
        parametros: elegida.parametros || {},
        x: elegida.x, y: elegida.y,
        cables: ((estado.banco && estado.banco.cables) || [])
          .filter((cable) => cable.destino_id === elegida.id)
          .map((cable) => ({ id: cable.id,
            origen_id: cable.origen_id,
            puerto_origen: cable.puerto_origen,
            puerto_destino: cable.puerto_destino,
              salida: cable.salida || "correcta",
              modo: cable.modo || "copiar" })) },
      probar_codigo: false,
    });
    const datos = { ...(previa.codigo_r || {}), sin_guardar: true };
    pintarCodigoBanco(datos);
    return datos;
  }
  const datos = await api(bancoUrl() + "/piezas/" +
    encodeURIComponent(estado.bancoSeleccionada) + "/codigo-r");
  pintarCodigoBanco(datos);
  return datos;
}
async function guardarCodigoBanco(codigo, mensajeExito) {
  const pieza = bancoPieza(estado.bancoSeleccionada);
  if (!pieza || pieza.sin_guardar) return;
  const anterior = (pieza.parametros || {}).codigo_r_editado || "";
  estado.bancoCodigoHistorial.push(anterior);
  pieza.parametros = { ...(pieza.parametros || {}),
    codigo_r_editado: codigo };
  const guardado = await guardarBanco(mensajeExito);
  if (!guardado) { estado.bancoCodigoHistorial.pop(); return; }
  seleccionarPiezaBanco(pieza.id);
  await cargarCodigoBanco();
}
function mostrarErrorCodigoBanco(error) {
  mensaje("mensaje-banco", error.message, "fallo");
  estado.bancoCodigo = null;
  $("banco-codigo-r").value = "";
  $("banco-codigo-r").readOnly = true;
  $("banco-codigo-estado").textContent =
    "No se ha podido enseñar el código R de esta pieza: " +
    error.message;
  $("banco-codigo-limites").textContent = "";
  $("banco-guardar-codigo-r").hidden = true;
  $("banco-volver-codigo-r").hidden = true;
  $("banco-deshacer-codigo-r").hidden = true;
  $("banco-codigo-zona").hidden = false;
}
$("banco-ver-codigo-r").addEventListener("click", async () => {
  try {
    await cargarCodigoBanco();
    $("banco-codigo-r").focus();
  } catch (error) { mostrarErrorCodigoBanco(error); }
});
$("banco-guardar-codigo-r").addEventListener("click", async () => {
  const datos = estado.bancoCodigo;
  if (!datos) return;
  const codigo = $("banco-codigo-r").value;
  if (codigo.trim() === String(datos.codigo_generado || "").trim()) {
    await guardarCodigoBanco("",
      datos.propio
        ? "Ese código es la plantilla: la pieza queda con la plantilla."
        : "Ese código es el generado: la pieza deja de estar tocada.");
    return;
  }
  await guardarCodigoBanco(codigo,
    datos.propio
      ? "Tu código R está guardado y solo se ejecutará cuando pulses " +
        "«Ejecutar hasta aquí»."
      : "Código tocado guardado: la pieza está marcada como código tocado " +
        "y solo se ejecutará cuando pulses «Ejecutar hasta aquí».");
});
$("banco-volver-codigo-r").addEventListener("click", async () => {
  const datos = estado.bancoCodigo;
  await guardarCodigoBanco("",
    datos && datos.propio
      ? "De vuelta a la plantilla de tu código."
      : "De vuelta al código generado: la pieza ya no está tocada.");
});
$("banco-deshacer-codigo-r").addEventListener("click", async () => {
  const pieza = bancoPieza(estado.bancoSeleccionada);
  if (!pieza || !estado.bancoCodigoHistorial.length) return;
  const anterior = estado.bancoCodigoHistorial.pop();
  pieza.parametros = { ...(pieza.parametros || {}),
    codigo_r_editado: anterior };
  const guardado = await guardarBanco("Cambio de código deshecho.");
  if (!guardado) return;
  seleccionarPiezaBanco(pieza.id);
  await cargarCodigoBanco();
});
$("banco-copiar-codigo-r").addEventListener("click", async () => {
  const codigo = $("banco-codigo-r").value;
  try {
    await navigator.clipboard.writeText(codigo);
    mensaje("mensaje-banco", "Código R copiado.", "exito");
  } catch (error) {
    $("banco-codigo-r").select();
    mensaje("mensaje-banco", "Código R seleccionado: cópialo con Ctrl+C.", "aviso-msg");
  }
});
function aplicarZoomBanco() {
  $("banco-lienzo").style.transform = "scale(" + estado.bancoZoom + ")";
}
$("banco-zoom-mas").addEventListener("click", () => {
  estado.bancoZoom = Math.min(1.6, estado.bancoZoom + 0.15); aplicarZoomBanco();
});
$("banco-zoom-menos").addEventListener("click", () => {
  estado.bancoZoom = Math.max(0.45, estado.bancoZoom - 0.15); aplicarZoomBanco();
});
/* «Volver al centro» del banco: encuadra todas las piezas, como
   en Trabajo; sin piezas, al principio del lienzo. */
function volverAlCentroBanco() {
  estado.bancoZoom = 1; aplicarZoomBanco();
  const envoltura = $("banco-envoltura");
  const elementos = [...$("banco-piezas").querySelectorAll("[data-banco-pieza]")];
  if (!elementos.length) {
    envoltura.scrollLeft = 0;
    envoltura.scrollTop = 0;
    anunciar("Vista al principio del lienzo: todavía no hay piezas.");
    return;
  }
  const minX = Math.min(...elementos.map((el) => el.offsetLeft));
  const minY = Math.min(...elementos.map((el) => el.offsetTop));
  const maxX = Math.max(...elementos.map(
    (el) => el.offsetLeft + el.offsetWidth));
  const maxY = Math.max(...elementos.map(
    (el) => el.offsetTop + el.offsetHeight));
  envoltura.scrollLeft = maxX - minX <= envoltura.clientWidth
    ? (minX + maxX) / 2 - envoltura.clientWidth / 2
    : Math.max(0, minX - 24);
  envoltura.scrollTop = maxY - minY <= envoltura.clientHeight
    ? (minY + maxY) / 2 - envoltura.clientHeight / 2
    : Math.max(0, minY - 24);
  anunciar("Vista centrada en tus piezas.");
}
$("banco-volver-centro").addEventListener("click", volverAlCentroBanco);
/* Pan: arrastrar el vacío del lienzo mueve la vista, como en Trabajo.
   Con tacto manda el desplazamiento nativo del contenedor. */
$("banco-envoltura").addEventListener("pointerdown", (evento) => {
  if (evento.button !== 0 || evento.pointerType === "touch" ||
      evento.target.closest("[data-banco-pieza]") ||
      evento.target.closest("[data-banco-cable]")) return;
  const envoltura = $("banco-envoltura");
  const inicioX = evento.clientX, inicioY = evento.clientY;
  const scrollX = envoltura.scrollLeft, scrollY = envoltura.scrollTop;
  const mover = (ev) => {
    envoltura.classList.add("arrastrando-vista");
    envoltura.scrollLeft = scrollX - (ev.clientX - inicioX);
    envoltura.scrollTop = scrollY - (ev.clientY - inicioY);
  };
  const soltar = () => {
    envoltura.classList.remove("arrastrando-vista");
    document.removeEventListener("pointermove", mover);
    document.removeEventListener("pointerup", soltar);
    document.removeEventListener("pointercancel", soltar);
  };
  document.addEventListener("pointermove", mover);
  document.addEventListener("pointerup", soltar);
  document.addEventListener("pointercancel", soltar);
});
$("banco-envoltura").addEventListener("dragover", (evento) => evento.preventDefault());
$("banco-envoltura").addEventListener("drop", (evento) => {
  evento.preventDefault();
  const dato = evento.dataTransfer.getData("text/plain") || "";
  if (!dato.startsWith("banco:")) return;
  const rect = $("banco-lienzo").getBoundingClientRect();
  anadirPiezaBanco(dato.slice(6), {
    x: Math.max(0, (evento.clientX - rect.left) / estado.bancoZoom - 100),
    y: Math.max(0, (evento.clientY - rect.top) / estado.bancoZoom - 40),
  });
});
document.addEventListener("keydown", (evento) => {
  if (evento.key === "Escape" && estado.bancoConectandoDesde) {
    estado.bancoConectandoDesde = null;
    pintarPiezasBanco();
    mensaje("mensaje-banco",
      "Conexión cancelada: no se ha conectado nada.", "aviso-msg");
  }
  /* Suprimir elimina la pieza elegida del banco, también desde la
     lista de pasos; nunca escribiendo en un campo ni con una
     ventana abierta. Vale con el foco dentro del banco y también
     sin foco útil (BODY): repintar la mesa al seleccionar con el
     ratón soltaba el foco ahí y la tecla tras el clic no hacía
     nada. Con la tarjeta enfocada manda su propio keydown. */
  if ((evento.key === "Delete" || evento.key === "Backspace") &&
      !evento.ctrlKey && !evento.metaKey && !evento.altKey &&
      estado.etapa === "salida" && estado.bancoSeleccionada &&
      !estado.bancoCableSeleccionado && !estado.bancoSinR && !estado.bancoComprobandoR &&
      !document.querySelector("dialog[open]")) {
    const foco = document.activeElement;
    const escribiendo = foco && (/INPUT|TEXTAREA|SELECT/.test(foco.tagName) ||
      foco.isContentEditable);
    const enBanco = foco && foco.closest &&
      foco.closest("#seccion-banco");
    const sinFocoUtil = !foco || foco === document.body ||
      foco === document.documentElement;
    if (!escribiendo && (sinFocoUtil ||
        (enBanco && !foco.closest("[data-banco-pieza]")))) {
      evento.preventDefault();
      quitarPiezaBanco(estado.bancoSeleccionada);
    }
  }
});
/* Debajo del banco no queda nada: Informes vive en su
   pestaña 5 y Programar en su pestaña 6, sin duplicar en Salida e informes. */
function verSalida(salida, modo, focoOrigen) {
  estado.salidaElegida = salida.id;
  $("exportar-archivo-nombre").textContent = salida.nombre;
  const base = "/api/proyectos/" + encodeURIComponent(estado.proyectoId) +
    "/salidas/" + encodeURIComponent(salida.id);
  pintarExportarDesdeSalida(salida);
  cargarTiposBaseDatos("mensaje-exportar-bd");
  /* Decimal del CSV recordado en esta salida: el radio nace
     marcado con lo guardado y solo manda si se pulsa CSV. */
  const decimalCsv = salida.decimal_csv === "punto" ? "punto" : "coma";
  document.querySelectorAll('input[name="decimal-csv"]').forEach((radio) => {
    radio.checked = radio.value === decimalCsv;
  });
  const estadoSalida = salida.estado_datos || { codigo: "sin_ejecutar" };
  mensaje("mensaje-descarga-salida", "", "exito");
  mensaje("resumen-error-exportar", "", "exito");
  /* comunes reales arriba, demás formatos
     debajo; foto y BD como otras entregas bajo los formatos. */
  const botonFormato = (formato) => {
    if (estadoSalida.codigo === "actual") {
      return '<button type="button" class="boton" data-formato="' +
        formato.id + '" data-descargar-archivo="' + base +
        "/descargar?formato=" + formato.id +
        (formato.id === "csv" ? "&decimal=" + decimalCsv : "") +
        '" aria-label="Descargar esta salida en ' +
        escapar(nombreFormatoConExtension(formato)) + '">' +
        etiquetaFormato(formato) + "</button>";
    }
    if (estadoSalida.codigo === "sin_ejecutar") {
      return '<button type="button" class="boton" disabled>' +
        etiquetaFormato(formato) + "</button>";
    }
    const fecha = estadoSalida.ejecutado_en
      ? fechaLegible(estadoSalida.ejecutado_en) : "";
    return '<button type="button" class="boton secundario" data-formato="' +
      formato.id + '" data-descargar-archivo="' + base +
      "/descargar?formato=" + formato.id +
      (formato.id === "csv" ? "&decimal=" + decimalCsv : "") +
      '&confirmar_antiguo=1" aria-label="Descargar el resultado anterior (' +
      escapar(fecha) + ") en " +
      escapar(nombreFormatoConExtension(formato)) + '">' +
      etiquetaFormato(formato) + '<span class="anterior-formato">' +
      "Anterior (" + escapar(fecha) + ")</span></button>";
  };
  $("descargas-salida-comunes").innerHTML = FORMATOS_DESCARGA
    .filter((formato) => formato.comun).map(botonFormato).join("");
  $("descargas-salida").innerHTML = FORMATOS_DESCARGA
    .filter((formato) => !formato.comun).map(botonFormato).join("");
  document.querySelectorAll("[data-exportar-opcion]").forEach((boton) => {
    boton.disabled = estadoSalida.codigo === "sin_ejecutar";
    boton.title = boton.disabled
      ? "Primero ejecuta la transformación en «3 · Trabajo»."
      : "";
  });
  if (estadoSalida.codigo === "actual") {
    mensaje("bloqueo-salida", salida.aviso_esquema
      ? salida.aviso_esquema + " Puedes descargar el resultado " +
        "guardado tal cual; ejecuta la transformación cuando " +
        "quieras las columnas nuevas."
      : "", salida.aviso_esquema ? "aviso-msg" : "exito");
  } else if (estadoSalida.codigo === "sin_ejecutar") {
    mensaje("bloqueo-salida",
      "○ Sin ejecutar todavía: pulsa «▶ Ejecutar» en " +
      "«3 · Trabajo» para producir el resultado y poder descargarlo o " +
      "guardarlo en una base de datos.", "aviso-msg");
  } else {
    const fecha = estadoSalida.ejecutado_en
      ? fechaLegible(estadoSalida.ejecutado_en) : "";
    mensaje("bloqueo-salida",
      "⚠ Cambios sin ejecutar: lo guardado es del " + fecha + ". " +
      "Ejecuta la transformación en «3 · Trabajo» para descargar lo " +
      "nuevo y poder guardarlo en una base de datos; si descargas " +
      "ahora, bajas el resultado anterior con su fecha en el nombre." +
      (salida.aviso_esquema ? " " + salida.aviso_esquema : ""),
      "aviso-msg");
  }
  $("boton-guardar-foto").disabled = estadoSalida.codigo === "sin_ejecutar";
  mensaje("mensaje-foto-salida", "", "exito");
  conectarDescargas($("dialogo-exportar-archivo"),
    "mensaje-descarga-salida", (nombreArchivo) => {
      const actual = estado.salidas.find((s) => s.id === estado.salidaElegida);
      const que = "✓ Exportado «" + nombreArchivo + "».";
      mensaje("resumen-error-exportar", "", "exito");
      mensaje("mensaje-descarga-salida", que, "exito");
      mostrarExitoExportar(que);
    }, (error) => {
      /* El error va al resumen de arriba de la ventana, visible y
         anunciado; el exito anterior de la ventana se limpia y la
         banda de fuera se oculta en falloExportarVisible. */
      mensaje("mensaje-descarga-salida", "", "exito");
      falloExportarVisible("resumen-error-exportar", error.message);
    });
  actualizarBotonExportar();
  mensaje("mensaje-salida", "", "exito");
  /* Las filas viven en el panel inferior único: recogido al entrar en la
     etapa (no tapa las acciones sin pedirlo), amplio desde «Ver datos». */
  seleccionarSalidaPanel(salida, modo || "recogido", focoOrigen);
  marcarSeleccionadosPanel();
}
/* Cambiar el decimal reescribe solo la descarga CSV de la
   ventana abierta; al descargar queda recordado en la salida. */
document.querySelectorAll('input[name="decimal-csv"]').forEach((radio) => {
  radio.addEventListener("change", () => {
    if (!radio.checked) return;
    const actual = estado.salidas.find((s) => s.id === estado.salidaElegida);
    if (actual) actual.decimal_csv = radio.value;
    document.querySelectorAll(
      '#dialogo-exportar-archivo [data-formato="csv"]').forEach((boton) => {
        boton.dataset.descargarArchivo = boton.dataset.descargarArchivo
          .replace(/([?&]decimal=)(coma|punto)/, "$1" + radio.value);
      });
  });
});
$("formulario-foto-salida").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const salida = estado.salidas.find((s) => s.id === estado.salidaElegida);
  if (!salida) return;
  const antiguo = salida.estado_datos && salida.estado_datos.codigo !== "actual";
  if (antiguo && !await confirmarCapa({
      titulo: "¿Guardar la foto del resultado anterior?",
      texto: "Esta salida tiene cambios sin ejecutar. La foto " +
        "guardará el resultado anterior, con su fecha.",
      aceptar: "Guardar la foto anterior", peligro: false })) return;
  const boton = $("boton-guardar-foto");
  boton.disabled = true;
  try {
    const foto = await apiJson("/api/proyectos/" + encodeURIComponent(estado.proyectoId) +
      "/salidas/" + encodeURIComponent(salida.id) + "/foto", "POST", {
        nombre: $("foto-nombre").value,
        fecha_foto: $("foto-fecha").value,
        confirmar_antiguo: Boolean(antiguo),
      });
    await refrescarProyecto();
    mensaje("mensaje-foto-salida", foto.mensaje ||
      "Copia fija de hoy guardada.", "exito");
    mostrarExitoExportar(
      "✓ Foto guardada de «" + salida.nombre + "».");
  } catch (error) {
    falloExportarVisible("mensaje-foto-salida", error.message);
  } finally { boton.disabled = false; }
});

const MEDIDAS_NUMERICAS = ["sumar", "media", "mediana", "percentil_25",
  "percentil_75", "percentil_90", "media_ponderada", "porcentaje",
  "porcentaje_total"];
function columnasParaMedida(esquema, medida) {
  // Sumar/media/mediana/porcentaje solo numéricas; el resto, cualquiera.
  if (!MEDIDAS_NUMERICAS.includes(medida)) return esquema;
  return esquema.filter(esColumnaNumerica);
}
function pintarOpcionesCampoMedida(selector, esquema, medida, elegido) {
  const columnas = columnasParaMedida(esquema, medida);
  selector.innerHTML = columnas.length
    ? columnas.map((c) => '<option value="' + escapar(c.nombre) + '">' +
      escapar(c.nombre) + " (" + escapar(nombreTipo(c.tipo)) + ")</option>").join("")
    : '<option value="">No hay columnas numéricas en esta salida</option>';
  if (elegido && columnas.some((c) => c.nombre === elegido)) selector.value = elegido;
  return columnas.length > 0;
}

/* ---------- 4 · Salida: exportar a base de datos ---------- */
function tipoExportarElegido() {
  const valor = $("expbd-tipo").value;
  return estado.tiposBaseDatos.find((t) => String(t.id) === valor) || null;
}
function modoExportar() {
  const elegido = document.querySelector('input[name="expbd-modo"]:checked');
  return elegido ? elegido.value : "insertar";
}
function tablaDestinoExportar() {
  const elegida = $("expbd-tabla").value;
  if (elegida === "__nueva__") return $("expbd-tabla-nueva").value.trim();
  return elegida;
}
function claveExportar() {
  return Array.from($("expbd-clave").querySelectorAll("input:checked"))
    .map((c) => c.value);
}
function huellaPreviaExportar() {
  return [estado.salidaElegida, tablaDestinoExportar(), modoExportar(),
    claveExportar().join(",")].join("|");
}
function actualizarBotonExportar() {
  const salida = estado.salidas.find((s) => s.id === estado.salidaElegida);
  const alDia = Boolean(salida && salida.estado_datos &&
    salida.estado_datos.codigo === "actual");
  const baseLista = alDia && estado.exportacionProbada &&
    Boolean(tablaDestinoExportar()) &&
    (modoExportar() !== "actualizar" || claveExportar().length > 0);
  $("expbd-previa").disabled = !baseLista;
  const previaVigente = Boolean(estado.previaExportar) &&
    estado.previaExportar.huella === huellaPreviaExportar() &&
    !estado.previaExportar.rechazadas;
  const listo = baseLista && previaVigente;
  $("expbd-exportar").disabled = !listo;
  $("expbd-exportar").title = alDia ? ""
    : "Primero ejecuta la transformación en «3 · Trabajo»: en una base " +
      "de datos solo entra el resultado al día.";
}
function limpiarPreviaExportar(limpiarResultado) {
  estado.previaExportar = null;
  mensaje("previa-exportar-bd", "", "exito");
  if (limpiarResultado) mensaje("resultado-exportar-bd", "", "exito");
}
function invalidarPruebaExportar() {
  // Si cambia la conexión, hay que probar otra vez antes de exportar.
  // Lo escrito (tabla nueva, modo, clave) se conserva.
  if (estado.exportacionProbada) {
    mensaje("mensaje-exportar-bd", "", "exito");
    mensaje("resultado-exportar-bd", "", "exito");
  }
  estado.exportacionProbada = false;
  estado.previaExportar = null;
  mensaje("previa-exportar-bd", "", "exito");
  const tablas = $("expbd-tabla");
  tablas.innerHTML = '<option value="">Primero prueba la conexión</option>';
  tablas.disabled = true;
  $("expbd-tabla-nueva-envoltura").hidden = true;
  actualizarBotonExportar();
}
