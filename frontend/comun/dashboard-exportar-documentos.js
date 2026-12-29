"use strict";
async function exportarDocumentoPanel() {
  const dialogo = $("dialogo-exportar-panel");
  if (exportacionPanel.trabajando ||
      !exportacionPanel.preparacion) return;
  const formato = formatoExportar();
  const nombreFormato = formato === "png"
    ? "la imagen PNG" : formato === "html" ? "el HTML"
    : "el PDF";
  const titulo = $("exportar-titulo").value.trim();
  if (!titulo) {
    errorExportar("Pon un título al documento antes de " +
      "exportar " + nombreFormato + ": no se ha generado nada.");
    $("exportar-titulo").focus({ preventScroll: true });
    return;
  }
  /* Carpeta solo donde el navegador la deja elegir de
     verdad (Chromium, showSaveFilePicker): se elige antes de
     generar, con el gesto de la persona intacto y el nombre
     previsto como propuesto; el navegador recuerda la última
     carpeta para este id en este equipo. Cancelar aquí no
     genera nada, no descarga y no registra. Sin picker
     (Firefox/Safari/móvil) baja a descargas del navegador,
     declarado en la ventana y al terminar. */
  const incluirPrevio = $("exportar-incluir-personales");
  const extensionPrevia = formato;
  const claveExportar = [extensionPrevia,
    incluirPrevio && incluirPrevio.checked ? "si" : "no",
    titulo].join("|");
  let destinoElegido = null;
  let carpetaNoDejo = false;
  const casillaCarpeta = $("exportar-elegir-carpeta");
  if (puedeElegirCarpetaExportar() &&
      casillaCarpeta && casillaCarpeta.checked) {
    const tipos = {
      html: [{ description: "HTML congelado",
        accept: { "text/html": [".html"] } }],
      pdf: [{ description: "PDF",
        accept: { "application/pdf": [".pdf"] } }],
      png: [{ description: "Imagen PNG",
        accept: { "image/png": [".png"] } }],
    }[extensionPrevia] || [];
    try {
      destinoElegido = await window.showSaveFilePicker({
        id: "etlmaster-exportar",
        suggestedName:
          exportacionPanel.nombrePrevistoClave === claveExportar
            && exportacionPanel.nombrePrevisto
            ? exportacionPanel.nombrePrevisto
            : titulo + "." + extensionPrevia,
        types: tipos,
      });
    } catch (errorPicker) {
      if (errorPicker && errorPicker.name === "AbortError") {
        $("exportar-estado").textContent =
          "Exportación cancelada: no se ha descargado nada " +
          "y no queda registrada en la actividad del " +
          "proyecto. Tu vista queda como estaba.";
        anunciar("Exportación cancelada: no se ha " +
          "descargado nada.");
        enfocarVisible($("exportar-confirmar"));
        return;
      }
      carpetaNoDejo = true;
    }
  }
  errorExportar("");
  exportacionPanel.trabajando = true;
  const control = new AbortController();
  exportacionPanel.control = control;
  dialogo.setAttribute("aria-busy", "true");
  $("exportar-cancelar").textContent = "Cancelar la exportación";
  /* El foco va visible a «Cancelar
     la exportación» ANTES de deshabilitar inputs y confirmar.
     Deshabilitar el botón enfocado («Exportar HTML» y demás
     formatos) echaba el foco a BODY durante «Generando…», sin
     foco visible y fuera de la trampa; Escape cancelaba y el
     foco seguía en BODY hasta pulsar Tab. */
  enfocarVisible($("exportar-cancelar"));
  for (const nodo of dialogo.querySelectorAll(
      "input, #exportar-confirmar")) {
    nodo.disabled = true;
  }
  $("exportar-estado").textContent = formato === "png"
    ? "Generando la imagen PNG… Puedes cancelar; no se " +
      "descargará nada hasta que termine."
    : formato === "html"
      ? "Generando el HTML… Puedes cancelar; no se " +
        "descargará nada hasta que termine."
      : "Generando el PDF… Puedes cancelar; no se " +
          "descargará nada hasta que termine.";
  anunciar(formato === "png"
    ? "Generando la imagen PNG de esta vista…"
    : formato === "html"
      ? "Generando el HTML de esta vista…"
      : "Generando el PDF de esta vista…");
  const viejos = $("exportar-confirmar-viejos");
  const incluir = $("exportar-incluir-personales");
  try {
    const respuesta = await fetch(
      rutaExportarPanel(formato === "png"
        ? "/exportar-png" : formato === "html"
          ? "/exportar-html" : "/exportar-pdf"), {
        method: "POST",
        headers: Object.assign(
          { "Content-Type": "application/json" },
          csrfServidor ? { "X-CSRF-Token": csrfServidor } : {}),
        body: JSON.stringify(cuerpoExportarPanel({
          titulo,
          confirmar_datos_viejos: Boolean(viejos && viejos.checked),
          incluir_personales: Boolean(incluir && incluir.checked),
          imagenes: capturarImagenesGraficos(formato),
        })),
        signal: control.signal,
      });
    if (!respuesta.ok) {
      const datos = await respuesta.json().catch(() => null);
      const texto = datos && (datos.detalle || datos.detail);
      /* El estado viaja con el
         error para enseñar solo el detalle llano de un
         rechazo del servidor (4xx); un 5xx no enseña su
         texto técnico. */
      const fallo = new Error(texto && typeof texto === "string"
        ? texto
        : "Algo ha fallado y no se ha generado " +
          nombreFormato + ". Inténtalo de nuevo.");
      fallo.estadoHttp = respuesta.status;
      throw fallo;
    }
    const cabecera = respuesta.headers.get(
      "Content-Disposition") || "";
    const coincidencia = cabecera.match(
      /filename\*=UTF-8''([^;]+)/) ||
      cabecera.match(/filename="([^"]+)"/);
    const nombre = coincidencia
      ? decodeURIComponent(coincidencia[1])
      : (formato === "png" ? "panel.png"
        : formato === "html" ? "panel.html"
        : "panel.pdf");
    /* Progreso B solo medido: bytes de
       verdad recibidos y porcentaje solo si el total viaja en
       Content-Length; nada estimado durante la generación. */
    let blob;
    const totalBytes = Number(
      respuesta.headers.get("Content-Length")) || 0;
    if (respuesta.body && respuesta.body.getReader) {
      const lector = respuesta.body.getReader();
      const trozos = [];
      let recibidos = 0;
      for (;;) {
        const { done, value } = await lector.read();
        if (done) break;
        trozos.push(value);
        recibidos += value.length;
        $("exportar-estado").textContent =
          "Recibiendo el archivo: " +
          recibidos.toLocaleString("es-ES") + " bytes" +
          (totalBytes
            ? " de " + totalBytes.toLocaleString("es-ES") +
              " (" + Math.floor(recibidos * 100 / totalBytes) +
              " % medido)"
            : "") + ". Puedes cancelar; no se descargará " +
          "nada hasta que termine.";
      }
      blob = new Blob(trozos, {
        type: respuesta.headers.get("Content-Type") || "" });
    } else {
      blob = await respuesta.blob();
    }
    let nombreFinal = nombre;
    let destinoTexto = "";
    if (destinoElegido) {
      const escritura = await destinoElegido.createWritable();
      await escritura.write(blob);
      await escritura.close();
      nombreFinal = destinoElegido.name || nombre;
      destinoTexto = " Guardado en la carpeta que " +
        "elegiste; tu navegador la recordará la próxima vez.";
    } else {
      const enlace = document.createElement("a");
      enlace.href = URL.createObjectURL(blob);
      enlace.download = nombre;
      document.body.appendChild(enlace);
      enlace.click();
      enlace.remove();
      URL.revokeObjectURL(enlace.href);
      destinoTexto = carpetaNoDejo
        ? " Tu navegador no dejó elegir carpeta esta vez: " +
          "bajó a su carpeta de descargas."
        : " Bajó a la carpeta de descargas de tu navegador.";
    }
    /* Completada la exportación, el título tapado
       queda recordado en este equipo para este
       panel/resultado y se propondrá la próxima vez. */
    if (exportacionPanel.tituloRecordableClave ===
          claveExportar) {
      recordarTituloExportar(
        exportacionPanel.tituloRecordable);
    }
    exportacionPanel.cierreAnunciado = true;
    if (dialogo.open) dialogo.close();
    mensaje("mensaje-informes",
      (formato === "png" ? "Imagen PNG exportada: «"
        : formato === "html" ? "HTML exportado: «"
        : "PDF exportado: «") + nombreFinal +
      "», con el recorte, la procedencia y la frescura " +
          "impresos. Es un archivo local para enviar a otra " +
          "persona, que verá exactamente esta vista " +
          "congelada" +
          (formato === "png" ? ", o pegar en un correo."
            : formato === "html"
              ? " y abrir en cualquier navegador, sin red."
              : " o imprimir.") +
      " Queda registrado en la actividad del proyecto." +
      destinoTexto,
      "exito");
    anunciar((formato === "png" ? "Imagen PNG exportada: "
      : formato === "html" ? "HTML exportado: "
      : "PDF exportado: ") + nombreFinal +
      ". Queda registrado en la actividad del proyecto." +
      destinoTexto);
  } catch (error) {
    if (error && error.name === "AbortError") {
      $("exportar-estado").textContent =
        "Exportación cancelada: no se ha descargado nada y tu " +
        "vista queda como estaba. Si cancelaste justo cuando " +
        "terminaba de generarse, revisa la actividad del " +
        "proyecto por si quedó registrada.";
      anunciar("Exportación cancelada: no se ha descargado " +
        "nada.");
    } else {
      $("exportar-estado").textContent = "";
      /* El error de generación
         recibe el foco visible, como el de preparación.
         en llano español con qué hacer,
         sin «Failed to fetch» ni texto técnico: sin
         respuesta o con fallo del servidor se dice qué
         comprobar; el detalle llano de un rechazo (4xx) se
         enseña tal cual, que ya dice qué corregir. */
      const textoError = "No se ha podido generar " +
        nombreFormato + ": " + detalleErrorLlano(error) +
        " No se ha descargado nada y tu vista queda como estaba." +
        (destinoElegido
          ? " En la carpeta que elegiste puede quedar un " +
            "archivo vacío con ese nombre: bórralo."
          : "");
      errorExportar(textoError, true);
      anunciar(textoError);
    }
  } finally {
    exportacionPanel.trabajando = false;
    exportacionPanel.control = null;
    dialogo.removeAttribute("aria-busy");
    for (const nodo of dialogo.querySelectorAll("input")) {
      nodo.disabled = false;
    }
    $("exportar-cancelar").textContent = "Cancelar";
    if (dialogo.open) actualizarBotonExportarPanel();
    /* Guarda anti-BODY. Cancelado
       o hecho el foco ya está visible (Cancelar o «Exportar»
       al cerrar); si por cualquier vía quedó en BODY con el
       diálogo abierto, vuelve visible a «Cancelar» sin
       necesitar Tab para recuperarlo. */
    if (dialogo.open &&
        (!document.activeElement ||
         document.activeElement === document.body)) {
      enfocarVisible($("exportar-cancelar"));
    }
  }
}
function enlazarExportarPanel() {
  const boton = $("dashboard-exportar");
  const dialogo = $("dialogo-exportar-panel");
  if (!boton || !dialogo || boton.dataset.enlazadoExportar) return;
  boton.dataset.enlazadoExportar = "1";
  boton.addEventListener("click", abrirExportarPanel);
  $("exportar-confirmar").addEventListener("click",
    exportarDocumentoPanel);
  for (const radio of dialogo.querySelectorAll(
      'input[name="exportar-formato"]')) {
    radio.addEventListener("change", () => {
      if (exportacionPanel.preparacion) {
        pintarPreparacionExportar(
          exportacionPanel.preparacion, true);
      } else {
        actualizarBotonExportarPanel();
      }
    });
  }
  $("exportar-cancelar").addEventListener("click", () => {
    if (exportacionPanel.trabajando &&
        exportacionPanel.control) {
      exportacionPanel.control.abort();
      return;
    }
    if (dialogo.open) dialogo.close();
  });
  $("exportar-titulo").addEventListener("input",
    actualizarBotonExportarPanel);
  dialogo.addEventListener("cancel", (evento) => {
    /* Escape generando: cancela la generación, no cierra a
       medias; el siguiente Escape ya cierra sin exportar. */
    if (exportacionPanel.trabajando &&
        exportacionPanel.control) {
      evento.preventDefault();
      exportacionPanel.control.abort();
    }
  });
  dialogo.addEventListener("close", () => {
    exportacionPanel.secuencia += 1;
    exportacionPanel.nombrePrevistoSecuencia += 1;
    if (exportacionPanel.control) {
      exportacionPanel.control.abort();
    }
    const destino = (exportacionPanel.piezaId &&
      document.querySelector('[data-compartir-pieza="' +
        CSS.escape(exportacionPanel.piezaId) + '"]')) ||
      $("dashboard-exportar");
    if (destino && document.body.contains(destino)) {
      destino.focus({ preventScroll: true });
    }
    if (!exportacionPanel.cierreAnunciado) {
      anunciar("Ventana de exportar cerrada sin exportar; tu " +
        "vista queda como estaba.");
    }
    exportacionPanel.cierreAnunciado = false;
  });
}
function enlazar() {
  const editar = $("dashboard-editar");
  if (!editar || editar.dataset.enlazado) return;
  editar.dataset.enlazado = "1";
  editar.addEventListener("click", () => {
    // Salir de editar guarda y cierra la sesión (sin autosave
    // mientras se edita y sin sesión abierta en la vista normal).
    if (PD.editando) salirEdicion(true);
    else entrarEdicion();
  });
  /* Pastilla flotante opaca. Editar abre el editor
     actual y Compartir foto el exportar actual, sin cambiar su
     semántica. */
  const pastillaEditar = $("dashboard-pastilla-editar");
  if (pastillaEditar) pastillaEditar.addEventListener("click", () => {
    if (PD.editando) salirEdicion(true);
    else entrarEdicion();
  });
  const pastillaCompartir = $("dashboard-pastilla-compartir");
  if (pastillaCompartir) {
    pastillaCompartir.addEventListener("click", abrirExportarPanel);
  }
  $("dashboard-guardar-sesion").addEventListener("click", async () => {
    if (await guardarSesion()) {
      pintarTodo();
      anunciar("Guardado. Deshacer de esta sesión se ha cerrado: " +
        "para volver atrás, restaura una versión pasada.");
    }
  });
  $("dashboard-guardar-salir").addEventListener("click", () =>
    salirEdicion(true));
  $("dashboard-salir-sin-guardar").addEventListener("click", () =>
    salirEdicion(false));
  $("dashboard-restaurar-version").addEventListener("click", () =>
    accionPanel("historial"));
  $("dashboard-anadir").addEventListener("click", abrirCatalogo);
  document.querySelectorAll("[data-menu-dashboard]").forEach((boton) =>
    boton.addEventListener("click", (evento) => {
      evento.stopPropagation();
      abrirMenuDashboard(boton.dataset.menuDashboard, boton);
    }));
  document.addEventListener("click", (evento) => {
    if (!evento.target.closest(".menu-flotante")) cerrarMenus();
  });
  /* Tabular fuera de un menú abierto lo cierra,
     para que el foco nunca quede tapado bajo el flotante
     (propuestas tapaba «Comprobar R» y «De dónde sale»). El
     foco sigue su camino; no se devuelve ni se atrapa. */
  document.addEventListener("focusin", (evento) => {
    if (PD.menuAbiertoId) {
      const menu = $("menu-dashboard-" + PD.menuAbiertoId);
      const dentro = menu && menu.contains(evento.target);
      const enAbridor = PD.menuAbiertoPor &&
        (PD.menuAbiertoPor === evento.target ||
         PD.menuAbiertoPor.contains(evento.target));
      if (!dentro && !enAbridor) cerrarMenus();
    }
    if (PD.filtrosAbiertos.size &&
        !evento.target.closest(".filtro-categoria")) {
      cerrarFiltrosCategoria();
    }
  });
  /* Foco dentro de viewport en diálogos con scroll propio
al ciclar Tab en Exportar o
     en el editor/centro de avisos, el enfocado se trae a la
     vista dentro de su diálogo, sin mover la página. */
  document.addEventListener("focusin", (evento) => {
    const destino = evento.target;
    if (!destino || !destino.closest ||
        !destino.closest("#dialogo-exportar-panel, " +
          "#dialogo-aviso-editor, #dialogo-centro-avisos")) return;
    const caja = destino.getBoundingClientRect();
    if (caja.bottom < 0 || caja.top > window.innerHeight ||
        caja.right < 0 || caja.left > window.innerWidth) {
      destino.scrollIntoView({ block: "center",
        inline: "nearest", behavior: "instant" });
    }
  });
  $("dashboard-arranque").addEventListener("click", () =>
    componerDesdeSalida(null));
  const botonConfirmarAct = $("actualizar-ahora-confirmar");
  if (botonConfirmarAct) botonConfirmarAct.addEventListener(
    "click", () => {
      /* La acción lee las contraseñas de los campos del diálogo:
         tiene que correr ANTES de cerrar, porque cerrar los
         borra. Cerrar va en finally para que los campos queden
         borrados en el mismo tick también si la acción lanza;
         el secreto no se guarda en ningún sitio, solo viaja en
         el cuerpo de la petición que lanza la acción. */
      const accion = confirmarActualizacionPendiente;
      try {
        if (accion) accion();
      } finally {
        cerrarDialogoActualizar();
      }
    });
  const botonCancelarAct = $("actualizar-ahora-cancelar");
  if (botonCancelarAct) botonCancelarAct.addEventListener(
    "click", () => {
      cerrarDialogoActualizar();
      anunciar("Actualización cancelada: no se ha traído ni " +
        "recalculado nada.");
      const boton = document.querySelector("[data-actualizar-ahora]");
      if (boton) enfocarVisible(boton);
    });
  /* Escape en «Actualizar ahora» hace
     lo mismo que su botón Cancelar (limpia las contraseñas,
     anuncia y devuelve el foco); cerrar por el cancel nativo
     sin más dejaba las contraseñas en los campos. */
  $("dialogo-actualizar-ahora").addEventListener("cancel",
    (evento) => {
      evento.preventDefault();
      cerrarDialogoActualizar();
      anunciar("Actualización cancelada: no se ha traído ni " +
        "recalculado nada.");
      const boton = document.querySelector("[data-actualizar-ahora]");
      if (boton) enfocarVisible(boton);
    });
  const botonLlegadaAct = $("actualizar-ahora-llegada");
  if (botonLlegadaAct) botonLlegadaAct.addEventListener(
    "click", () => {
      cerrarDialogoActualizar();
      if (typeof mostrarEtapa === "function") mostrarEtapa("llegada");
    });
  const botonEjecutar = $("dashboard-ejecutar");
  if (botonEjecutar) botonEjecutar.addEventListener("click", () => {
    /* Con aria-disabled el
       clic en curso se rechaza en llano, sin reejecutar. */
    if (botonEjecutar.getAttribute("aria-disabled") === "true") {
      anunciar("Ya se está ejecutando o actualizando: espera " +
        "a que termine.");
      return;
    }
    if (typeof ejecutarTransformacion === "function") {
      ejecutarTransformacion();
    }
  });
  for (const id of ["dashboard-propuestas-boton",
                    "dashboard-propuestas-edicion"]) {
    $(id).addEventListener("click", (evento) => {
      evento.stopPropagation();
      const menu = $("menu-dashboard-calcular");
      if (abrirMenuDashboard("calcular", $(id))) {
        const primera = menu.querySelector(
          "[data-aceptar-propuesta],[data-componer-salida]");
        if (primera) primera.focus();
      }
    });
  }
  $("dashboard-traer-catalogo").addEventListener("click", () => {
    cerrarMenus();
    if (!PD.editando) $("dashboard-editar").click();
    abrirCatalogo();
  });
  document.querySelectorAll("[data-historico-panel]").forEach((boton) =>
    boton.addEventListener("click", () => abrirHistoricoPanel(boton)));
  $("dashboard-borrar-todo").addEventListener("click", borrarTodoPanel);
  $("dashboard-panel-blanco").addEventListener("click", crearPanelEnBlanco);
  $("modificar-panel-blanco").addEventListener("click", crearPanelEnBlanco);
  $("modificar-borrar-todo").addEventListener("click", borrarTodoPanel);
  $("procedencia-flotante-cerrar").addEventListener("click",
    cerrarProcedencia);
  /* Procedencia/fuentes y menús atrapan en el manejador
     común de abajo, con prioridad
     por capas y cediendo ante un modal abierto encima. */
  $("dialogo-exportar-panel").addEventListener("keydown",
    (evento) => atraparTabEn($("dialogo-exportar-panel"), evento));
  /* «Añadir una pieza» sin parada
     BODY invisible en el ciclo Tab (misma trampa que el
     centro de avisos; Escape y retorno exactos intactos). */
  document.addEventListener("keydown",
    (evento) => tabularSinSaltoEn(
      $("dialogo-catalogo-dashboard"), evento));
  /* «Salir sin guardar» pasaba por
     BODY entre «Descartar y salir» y «Seguir editando» en Tab
     y Mayús+Tab. Auditoría de la misma pieza: confirmar,
     historial, plantillas y actualizar-ahora tampoco tenían
     trampa y el ciclo nativo les dejaba la misma parada
     invisible. Misma trampa del centro: Tab/Mayús+Tab entre
     controles reales envolviendo, sin BODY, entrada, Escape
     y retorno exactos intactos. Exportar, detalle-cifra y
     protección ya tenían la suya y cumplen: no se tocan. */
  for (const idDialogo of ["dialogo-salir-sin-guardar",
                           "dialogo-confirmar-dashboard",
                           "dialogo-historial-panel",
                           "dialogo-plantillas-panel",
                           "dialogo-actualizar-ahora"]) {
    document.addEventListener("keydown",
      (evento) => tabularSinSaltoEn($(idDialogo), evento));
  }
  /* Inventario entero de
     flotantes sin <dialog> modal, una trampa común con
     prioridad por capas. Con un modal abierto manda su
     trampa (confirmar sobre el editor, detalle sobre la
     ampliada) y aquí no se toca nada; si no, Tab envuelve
     dentro de la capa abierta sin pasar por BODY ni por la
     página de detrás: vista ampliada/pantalla completa,
     editor «Modificar pieza», procedencia/fuentes/histórico,
     comparar, guía expandida (minimizada va en flujo, sin
     trampa), menú abierto y filtro de categoría. Escape y
     retorno exacto de cada capa, como ya estaban. */
  document.addEventListener("keydown", (evento) => {
    if (evento.key !== "Tab" || evento.defaultPrevented) return;
    if (document.querySelector("dialog:modal")) return;
    const ampliada = document.querySelector(
      ".pieza-dashboard.vista-ampliada") ||
      (document.fullscreenElement &&
       document.fullscreenElement.classList &&
       document.fullscreenElement.classList.contains(
         "pieza-dashboard")
        ? document.fullscreenElement : null);
    if (ampliada) { tabularSinSaltoEn(ampliada, evento); return; }
    const inspector = $("dialogo-modificar-pieza");
    if (inspector && inspector.open) {
      tabularSinSaltoEn(inspector, evento); return;
    }
    const procedencia = $("dashboard-procedencia-flotante");
    if (procedencia && !procedencia.hidden) {
      tabularSinSaltoEn(procedencia, evento); return;
    }
    if (PD.compararAbierta) {
      const ventana = document.querySelector(
        "[data-comparar-ventana]:not([hidden])");
      if (ventana) { tabularSinSaltoEn(ventana, evento); return; }
    }
    if (PD.menuAbiertoId) {
      const menu = $("menu-dashboard-" + PD.menuAbiertoId);
      if (menu && !menu.hidden) {
        tabularSinSaltoEn(menu, evento); return;
      }
    }
    if (PD.filtrosAbiertos.size) {
      const panel = document.querySelector(
        ".filtro-categoria-panel:not([hidden])");
      const zonaFiltro = panel &&
        panel.closest(".filtro-categoria");
      if (zonaFiltro) tabularSinSaltoEn(zonaFiltro, evento);
    }
  });
  $("dashboard-deshacer").addEventListener("click", deshacer);
  const botonRehacer = $("dashboard-rehacer");
  if (botonRehacer) botonRehacer.addEventListener("click", rehacer);
  const botonAccesibilidad = $("dashboard-accesibilidad");
  if (botonAccesibilidad) {
    botonAccesibilidad.addEventListener("click",
      abrirDeclaracionAccesibilidad);
  }
  enlazarExportarPanel();
  enlazarEditorAviso();
  enlazarCentroAvisos();
  $("dashboard-nombre-panel").addEventListener("change", (evento) => {
    const nombre = evento.target.value.trim();
    if (!nombre || nombre === PD.panel.nombre) return;
    /* Renombrar el panel entra en la foto de la sesión. */
    fotoParaDeshacer();
    PD.panel.nombre = nombre;
    // En edición queda sin guardar hasta «Guardar»; fuera, como antes.
    programarGuardado("Renombrar panel");
    pintarPestanas();
    pintarEstadoSesion();
  });
  $("dashboard-modo").addEventListener("change", (evento) => {
    cambiar((def) => { def.modo_vista = evento.target.value; },
      "Cambiar modo de vista");
  });
  $("dashboard-zoom").addEventListener("change", (evento) => {
    cambiar((def) => { def.zoom = Number(evento.target.value); }, "Cambiar zoom");
  });
  document.querySelectorAll("[data-accion-panel]").forEach((boton) =>
    boton.addEventListener("click", () => accionPanel(boton.dataset.accionPanel)));
  document.querySelectorAll("[data-anadir-propia]").forEach((boton) =>
    boton.addEventListener("click", () => {
      anadirPropia(boton.dataset.anadirPropia);
      $("dialogo-catalogo-dashboard").close();
    }));
  $("modificar-pieza-guardar").addEventListener("click", guardarModificar);
  $("modificar-pieza-cerrar").addEventListener("click",
    () => cerrarInspector());
  for (const tipoEvento of ["input", "change"]) {
    $("dialogo-modificar-pieza").addEventListener(tipoEvento,
      (evento) => { if (evento.isTrusted) inspectorSucio = true; });
  }
  /* Escape (y clic fuera) llega como «cancel» de
     la capa genérica y cerraba el diálogo sin pasar por
     cerrarInspector: el foco caía en «Editar ▾» de la barra
     secundaria. Cancelar aquí es cerrar igual que Cerrar,
     con retorno exacto al botón «Editar pieza» que abrió. */
  $("dialogo-modificar-pieza").addEventListener("cancel",
    (evento) => {
      evento.preventDefault();
      cerrarInspector();
    });
  $("modificar-pieza-guardar-panel").addEventListener("click", async () => {
    if (!await guardarModificar()) return;
    if (await guardarSesion()) {
      pintarTodo();
      anunciar("Panel guardado. Deshacer de esta sesión se ha " +
        "cerrado: para volver atrás, restaura una versión pasada.");
    }
  });
  $("modificar-pieza-deshacer").addEventListener("click", () => {
    cerrarInspector(true);
    deshacer();
  });
  document.addEventListener("keydown", (evento) => {
    if (evento.key === "Escape") {
      const dialogoAbierto = document.querySelector(
        "#dialogo-catalogo-dashboard[open], " +
        "#dialogo-plantillas-panel[open], " +
        "#dialogo-historial-panel[open], " +
        "#dialogo-detalle-cifra[open]");
      if (dialogoAbierto) {
        /* Esc cierra el catálogo (y demás diálogos del panel)
           siempre, sin depender del cancel nativo.
           el retorno es a quien lo
           abrió (historial volvía a «Añadir una pieza» en vez
           de a «Restaurar una versión…»); «Añadir» solo como
           respaldo del catálogo en edición. */
        evento.preventDefault();
        const abridor = dialogoAbierto._focoAbridor;
        dialogoAbierto.close();
        const destino = destinoRetornoDialogo(abridor) ||
          (PD.editando ? $("dashboard-anadir") : null);
        if (destino) enfocarVisible(destino);
        else devolverFocoSinCaerEnBody(abridor, null);
        return;
      }
      /* Con un modal abierto encima
         (confirmar «Borrar todo» sobre el editor, salir sin
         guardar, aviso, exportar…), Escape es suyo y no cierra
         las capas de debajo: antes cerraba también el editor y
         el foco caía a BODY.: el Escape del modal
         lo despacha el manejador central de la interfaz en
         captura (su cancel, igual que Cancelar, con retorno
         exacto) y no llega aquí; esta guarda queda de respaldo. */
      if (document.querySelector("dialog:modal")) return;
      const procedencia = $("dashboard-procedencia-flotante");
      if (procedencia && !procedencia.hidden) {
        /* Con la
           comparación contra foto abierta dentro de la
           procedencia, Escape cierra solo esa capa superior y
           la procedencia sigue; el siguiente Escape ya la
           cierra con su retorno de siempre. */
        if (salirComparacionFoto(procedencia)) return;
        cerrarProcedencia();
        return;
      }
      /* Comparar cierra con Escape en
         la cadena común, no solo con el foco dentro de su
         ventana; retorno a su botón-resumen, igual que
         Cancelar. */
      if (PD.compararAbierta && PD.cerrarComparar) {
        PD.cerrarComparar();
        return;
      }
      const inspector = $("dialogo-modificar-pieza");
      if (inspector && inspector.open) {
        cerrarInspector();
        return;
      }
      /* Salir de la vista ampliada va antes que la guía
la guía de primera
         visita nace visible y consumía Escape, así que la
         ampliada no salía pese a prometer «(Esc)». La guía
         puede tapar un momento; no atrapar la salida. */
      if (document.querySelector(".pieza-dashboard.vista-ampliada")) {
        salirPantallaCompleta();
        anunciar("Has salido de la vista ampliada.");
        return;
      }
      /* La guía no se salta con Escape, pero tampoco
         consume el Escape de las capas abiertas encima: con la
         guía minimizada (pastilla visible) los menús no se
         cerraban ni devolvían el foco. Menú y filtro van antes. */
      if (PD.menuAbiertoId) {
        cerrarMenus(true);
        return;
      }
      if (PD.filtrosAbiertos.size) {
        const columna = [...PD.filtrosAbiertos][0];
        cerrarFiltrosCategoria();
        devolverFocoSinCaerEnBody(document.querySelector(
          '[data-filtro-categoria-boton="' +
          CSS.escape(columna) + '"]'), null);
        return;
      }
      cerrarMenus();
      return;
    }
    if (estado.etapa !== "informes" || !PD.panel) return;
    const activo = document.activeElement;
    const enCampo = activo && (/INPUT|TEXTAREA|SELECT/.test(activo.tagName) ||
      activo.isContentEditable);
    // Dentro de un campo, Ctrl+Z es el deshacer del texto y Supr
    // borra caracteres: los atajos del panel no se meten en medio.
    if (enCampo) return;
    if ((evento.ctrlKey || evento.metaKey) &&
        evento.key.toLowerCase() === "z") {
      evento.preventDefault();
      if (evento.shiftKey) rehacer(); else deshacer();
      return;
    }
    if ((evento.ctrlKey || evento.metaKey) &&
        evento.key.toLowerCase() === "y") {
      evento.preventDefault(); rehacer(); return;
    }
    if ((evento.ctrlKey || evento.metaKey) && evento.key.toLowerCase() === "s") {
      evento.preventDefault();
      if (PD.editando) {
        guardarSesion().then((ok) => {
          if (ok) anunciar("Guardado. Deshacer de esta sesión cerrado.");
        });
      }
      return;
    }
    if (document.querySelector("dialog[open]")) return;
    if (evento.key.toLowerCase() === "e" && !evento.ctrlKey &&
        !evento.altKey && !evento.metaKey) {
      /* E editando sale guardando (retorno a «Editar ▾»);
         sin editar entra con foco en la barra de edición. */
      if (PD.editando) editar.click();
      else entrarEdicion(true);
    }
    else if (evento.key === "+" && PD.editando) { abrirCatalogo(); }
    else if (evento.key === "Delete" && PD.editando &&
        piezaDelAtajo()) {
      /* Sobre la enfocada, no la elegida: con el foco en el asa de la medida, Supr quitaba
         el desglose elegido y encima sin anuncio. Anuncia igual
         que el botón «Quitar» de la pieza. */
      const pieza = piezaPorId(piezaDelAtajo());
      if (!pieza) return;
      if (pieza.bloqueada) {
        const textoBloqueada = "«" + pieza.titulo +
          "» está bloqueada: desbloquéala primero para quitarla.";
        mensaje("mensaje-informes", textoBloqueada, "fallo");
        anunciar(textoBloqueada);
        return;
      }
      PD.seleccionada = pieza.id;
      quitarPieza(pieza.id);
      anunciar("«" + pieza.titulo +
        "» quitada. Puedes deshacerlo con «Deshacer» o Ctrl+Z " +
        "en esta sesión de edición.");
    } else if ((evento.ctrlKey || evento.metaKey) &&
        evento.key.toLowerCase() === "d" && PD.editando &&
        piezaDelAtajo()) {
      evento.preventDefault();
      const idPieza = piezaDelAtajo();
      PD.seleccionada = idPieza;
      const boton = document.querySelector(
        '[data-duplicar-pieza="' + CSS.escape(idPieza) + '"]');
      if (boton) boton.click();
      else duplicarPieza(idPieza);
    }
  });
  /* Si la barra del dashboard envuelve
     a dos filas (guardado automático, aviso) o la banda R
     aparece, el lienzo baja y el detalle quedaba cortado al
     fondo de 1366×768. Al cambiar el alto de lo que hay
     encima, la celda se recalcula y el armazón vuelve a
     caber entero en una pantalla. */
  if (window.ResizeObserver) {
    const altosPrevios = new Map();
    let temporizadorAlto = null;
    const observadorAlto = new ResizeObserver((entradas) => {
      let cambia = false;
      for (const entrada of entradas) {
        const alto = entrada.contentRect.height;
        const previo = altosPrevios.get(entrada.target);
        altosPrevios.set(entrada.target, alto);
        if (previo !== undefined && Math.abs(alto - previo) >= 4) {
          cambia = true;
        }
      }
      if (!cambia) return;
      clearTimeout(temporizadorAlto);
      temporizadorAlto = setTimeout(() => {
        const etapa = $("etapa-informes");
        if (PD.panel && !PD.editando && etapa &&
            etapa.classList.contains("visible") &&
            !document.querySelector(".pieza-dashboard.vista-ampliada")) {
          ajustarCeldaLienzo($("dashboard-lienzo"));
        }
      }, 120);
    });
    for (const selector of [".barra-dashboard",
                            "#dashboard-contexto",
                            "#dashboard-banda-r"]) {
      const nodo = document.querySelector(selector);
      if (nodo) observadorAlto.observe(nodo);
    }
  }
  let temporizadorResize = null;
  window.addEventListener("resize", () => {
    for (const grafico of PD.graficos) { try { grafico.resize(); } catch (e) { /* fuera */ } }
    requestAnimationFrame(ajustarTotalesVisibles);
    /* La celda de lectura depende del alto de la ventana: sin
       repintar, pasar de 1366×768 a una pantalla mayor dejaba
       los gráficos diminutos de la ventana pequeña. */
    clearTimeout(temporizadorResize);
    temporizadorResize = setTimeout(() => {
      const etapa = $("etapa-informes");
      /* Con vista ampliada/pantalla completa no se repinta el
         lienzo: duplicaba la pieza y el icono dejaba de salir. */
      if (document.querySelector(".pieza-dashboard.vista-ampliada") ||
          document.fullscreenElement) return;
      if (PD.panel && !PD.editando && etapa &&
          etapa.classList.contains("visible")) {
        pintarLienzoPanel();
      }
    }, 250);
  });
  document.addEventListener("fullscreenchange", () => {
    /* Salir con el icono, el botón o Esc devuelve la pieza a
       su hueco y el foco al icono que la amplió. */
    if (!document.fullscreenElement && tarjetaPantallaCompleta) {
      ultimaSalidaCompleta = Date.now();
      const icono = tarjetaPantallaCompleta.querySelector("[data-completa]");
      tarjetaPantallaCompleta = null;
      /* El icono que amplió vuelve
         enfocado y dentro de viewport (quedaba en y=3979). */
      if (icono) enfocarVisible(icono);
    }
    requestAnimationFrame(() => {
      for (const grafico of PD.graficos) {
        try { grafico.resize(); } catch (e) { /* fuera */ }
      }
    });
  });
  // El gráfico sigue el tema de la app al cambiarlo, sin esperar a
  // repintar el panel: ECharts nace con tema y no lo cambia solo.
  let temaPintado = document.documentElement.dataset.temaEfectivo;
  new MutationObserver(() => {
    const tema = document.documentElement.dataset.temaEfectivo;
    if (tema === temaPintado) return;
    temaPintado = tema;
    if (PD.graficos.length) pintarGraficos();
  }).observe(document.documentElement, {
    attributes: true, attributeFilter: ["data-tema", "data-tema-efectivo"],
  });
}
document.addEventListener("DOMContentLoaded", enlazar);
if (document.readyState !== "loading") enlazar();
function alEntrarDashboard() {
  /* Volver a Dashboard re-anuncia lo que sigue puesto:
     dentro de la visita Entendido/aplicar lo suprime, pero al
     salir a otra etapa y volver el chip vuelve a salir. */
  PD.avisoFiltrosVisto = null;
  PD.avisoFiltrosAnunciado = null;
  /* Fuente tarde: una vez por entrada,
     en su región viva propia: el recálculo y la foto
     automática que compiten al entrar escriben en la general
     y no la pisan. Si el dato aún no ha llegado, el recálculo
     o la cabecera lo completan una sola vez. */
  tardeAnunciadaEnVisita = null;
  const zonaTarde = $("anuncio-fuente-tarde");
  if (zonaTarde) zonaTarde.textContent = "";
  if (PD.panel) pintarFiltros();
  if (PD.panel) anunciarFuenteTardePendiente();
  reanudarActualizacionSiEnCurso();
}
function iniciarUmbralEsqueleto() {
  /* Umbral de la primera pintura:
     400 ms desde el inicio de la carga sin enseñar esqueleto;
     al cumplirse, las piezas que sigan calculando enseñan su
     forma y su texto en su hueco (antes de 1 s del clic). El
     token impide que un temporizador de una carga anterior
     repinte el panel nuevo. */
  const secuencia = ++PD.umbralEsqueletoSeq;
  PD.umbralEsqueletoHasta = Date.now() + UMBRAL_ESQUELETO_MS;
  setTimeout(() => {
    if (secuencia !== PD.umbralEsqueletoSeq || !PD.panel) return;
    piezas().filter((pieza) => pieza.datos &&
      pieza.datos.calculando).forEach((pieza) =>
      repintarPieza(pieza));
  }, UMBRAL_ESQUELETO_MS);
}
function cargarPiezasCalculando() {
  /* Primera pintura por pieza: el
     armazón ya está pintado con cada pieza calculando en su
     hueco; cada cifra llega por su propia petición.
     el armazón marca calculando las
     piezas de TODOS los paneles y solo se pedían las del
     activo al abrir; al cambiar de pestaña nadie pedía las
     del panel nuevo y quedaban en esqueleto sin petición, sin
     aviso de espera y sin cifra. Ahora todo panel que se
     pinta calculando pide sus cifras (pintarTodo), con guardia
     por panel para no duplicar la carga ni superarse la
     secuencia entre repintados. */
  if (!PD.panel) return Promise.resolve(false);
  const ids = piezas().filter((pieza) =>
    pieza.datos && pieza.datos.calculando).map((pieza) => pieza.id);
  if (!ids.length) return Promise.resolve(true);
  const enCurso = PD.cargaPiezasEnCurso;
  if (enCurso && enCurso.panelId === PD.panel.id) {
    return enCurso.promesa;
  }
  const carga = { panelId: PD.panel.id, promesa: null };
  carga.promesa = recalcularAfectadas(ids, "Dashboard listo",
    { abortarAnterior: true })
    .finally(() => {
      if (PD.cargaPiezasEnCurso === carga) {
        PD.cargaPiezasEnCurso = null;
      }
    });
  PD.cargaPiezasEnCurso = carga;
  return carga.promesa;
}
function hayPiezasCalculando() {
  return Boolean(PD.panel && piezas().some((pieza) =>
    (pieza.datos && pieza.datos.calculando) ||
    PD.actualizando.has(pieza.id)));
}
const PanelDashboard = { pintar, cargarCalidad, limpiarParaProyecto, MODOS,
  pintarBandaR, alEntrarDashboard, pintarEsqueleto,
  avisoCargaPanelHtml,
  marcarEsperaLarga, pintarErrorEspera, ESPERA_LARGA_MS,
  cargarPiezasCalculando, hayPiezasCalculando,
  iniciarUmbralEsqueleto, UMBRAL_ESQUELETO_MS,
  abrirQuePromete };
window.PanelDashboard = PanelDashboard;
