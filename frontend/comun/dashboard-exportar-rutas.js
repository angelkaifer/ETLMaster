"use strict";
function rutaExportarPanel(sufijo) {
  return rutaPaneles() + "/" + encodeURIComponent(PD.panel.id) +
    sufijo;
}
function cuerpoExportarPanel(extra) {
  /* Nivel del mapa mirado: vive
     solo en PD.geoEstado y no viajaba a la foto, así que el
     HTML salía en comunidades mirando provincias. Viajan
     nivel y códigos por pieza mapa; el servidor los valida
     contra los territorios y deriva los nombres. */
  const nivelesMapa = piezas()
    .filter((pieza) => pieza.datos &&
      pieza.datos.tipo_grafico === "mapa" &&
      pieza.datos.extras && pieza.datos.extras.geo &&
      PD.geoEstado.has(pieza.id))
    .map((pieza) => {
      const estadoGeo = PD.geoEstado.get(pieza.id) || {};
      return { pieza_id: pieza.id,
        nivel: estadoGeo.nivel || "comunidad",
        comunidad_codigo: estadoGeo.comunidad || null,
        provincia_codigo: estadoGeo.provincia || null };
    });
  /* Por resultado, la definición viaja acotada a esa
     pieza.
     Compartir no cambia datos ni recalcula nada y no apila
     gesto de Deshacer. */
  const definicionEnvio = JSON.parse(JSON.stringify(definicion()));
  if (exportacionPanel.piezaId) {
    definicionEnvio.piezas = (definicionEnvio.piezas || [])
      .filter((pieza) => pieza.id === exportacionPanel.piezaId);
  }
  return Object.assign({
    definicion: definicionEnvio,
    foto_comparada_id: comparacionFotoAbierta,
    niveles_mapa: nivelesMapa.filter((nivel) =>
      !exportacionPanel.piezaId ||
      nivel.pieza_id === exportacionPanel.piezaId),
  }, extra || {});
}
function errorExportar(texto, enfocar) {
  const caja = $("exportar-error");
  if (!caja) return;
  caja.textContent = texto || "";
  caja.hidden = !texto;
  /* El error de preparación se anuncia (role
     alert) y el foco va a él, no se queda en el título como
     si el título fuera lo que hay que corregir. */
  if (texto && enfocar) caja.focus({ preventScroll: false });
}
function formatoExportar() {
  const elegido = document.querySelector(
    'input[name="exportar-formato"]:checked');
  return elegido && (elegido.value === "png" ||
    elegido.value === "html")
    ? elegido.value : "pdf";
}
function botonFormatoExportar() {
  const formato = formatoExportar();
  return formato === "png" ? "Exportar imagen PNG"
    : formato === "html" ? "Exportar HTML"
    : "Exportar PDF";
}
/* Nombre y carpeta recordados, sin fingir. Alcance
   declarado: el título de la última vez se recuerda en este
   equipo y navegador, por panel (y por resultado al
   compartir una pieza), y se propone al abrir la ventana;
   cambiarlo y completar la exportación lo actualiza. Lo que
   se guarda es el título ya tapado por el servidor
   (titulo_recordable), nunca el tecleado crudo: recordar no
   guarda valores personales en claro. La fecha sigue en el
   nombre (proyecto + título + fecha, decisión cerrada): dos
   fotos del mismo panel no se pisan. La carpeta solo se
   elige y la recuerda el navegador donde existe de verdad
   showSaveFilePicker (Chromium: Chrome/Edge); en Firefox,
   Safari y móvil no hay carpeta que recordar y el archivo
   baja a descargas del navegador, dicho en llano. Nunca se
   pinta una carpeta ficticia ni del servidor. */
function claveTituloRecordadoExportar() {
  if (!estado.proyectoId || !PD.panel) return "";
  return "etlmaster-exportar-titulo-" + estado.proyectoId +
    "-" + PD.panel.id +
    (exportacionPanel.piezaId
      ? "-" + exportacionPanel.piezaId : "");
}
function tituloRecordadoExportar() {
  const clave = claveTituloRecordadoExportar();
  if (!clave) return "";
  try {
    return String(localStorage.getItem(clave) || "").trim();
  } catch (error) { return ""; }
}
function recordarTituloExportar(tituloTapado) {
  const clave = claveTituloRecordadoExportar();
  const titulo = String(tituloTapado || "").trim();
  if (!clave || !titulo) return;
  try { localStorage.setItem(clave, titulo); }
  catch (error) { /* sin guardar, como siempre */ }
}
function puedeElegirCarpetaExportar() {
  return typeof window.showSaveFilePicker === "function";
}
function pintarDestinoExportar() {
  const nodo = $("exportar-destino");
  if (!nodo) return;
  const alcance = exportacionPanel.piezaId
    ? "para este resultado" : "para este panel";
  const fila = $("exportar-elegir-carpeta-fila");
  const casilla = $("exportar-elegir-carpeta");
  if (fila && casilla) {
    fila.hidden = !puedeElegirCarpetaExportar();
    try {
      casilla.checked = localStorage.getItem(
        "etlmaster-exportar-elegir-carpeta") === "1";
    } catch (error) { casilla.checked = false; }
    casilla.onchange = () => {
      try {
        localStorage.setItem(
          "etlmaster-exportar-elegir-carpeta",
          casilla.checked ? "1" : "0");
      } catch (error) { /* sin guardar, como siempre */ }
    };
  }
  nodo.textContent = (puedeElegirCarpetaExportar()
    ? "Marca «Elegir la carpeta al guardar» y tu " +
      "navegador te dejará elegirla y recordará la última " +
      "que elijas en este equipo (solo en navegadores " +
      "Chromium como Chrome o Edge); sin marcar, el " +
      "archivo baja a la carpeta de descargas de tu " +
      "navegador. "
    : "Este navegador no deja elegir ni recordar la " +
      "carpeta al guardar: el archivo bajará a la carpeta " +
      "de descargas de tu navegador. ") +
    "El título se recuerda en este equipo y navegador " +
    alcance + " y se propone la próxima vez; el nombre " +
    "del archivo lleva el proyecto, ese título y la fecha.";
}
function pintarNombrePrevistoExportar() {
  /* Nombre previsto fiel: lo
     compone el servidor con el mismo camino que el nombre
     real —proyecto y título tapados, prefijo de proyecto
     siempre con marcador personal—, sin replicar la regla en
     el cliente. Se pide con pausa al teclear y al cambiar
     formato o incluir personales; la secuencia descarta
     respuestas viejas y mientras tanto se dice que se está
     comprobando, sin inventar un nombre. */
  const nodo = $("exportar-nombre-previsto");
  if (!nodo) return;
  const preparacion = exportacionPanel.preparacion;
  if (!preparacion) {
    nodo.textContent = "";
    return;
  }
  const titulo = (($("exportar-titulo") || {}).value || "")
    .trim();
  if (!titulo) {
    exportacionPanel.nombrePrevistoClave = "";
    nodo.textContent = "Pon un título que se entienda en " +
      "una carpeta de descargas ajena: el nombre del " +
      "archivo llevará el proyecto, ese título y la fecha " +
      "de exportación.";
    return;
  }
  const formato = formatoExportar();
  const extension = formato;
  const incluir = $("exportar-incluir-personales");
  const incluyendo = Boolean(incluir && incluir.checked);
  const clave = [extension, incluyendo ? "si" : "no", titulo]
    .join("|");
  if (clave === exportacionPanel.nombrePrevistoClave &&
      exportacionPanel.nombrePrevisto) {
    nodo.innerHTML = "Nombre del archivo que recibirá: " +
      "<code>" + escapar(exportacionPanel.nombrePrevisto) +
      "</code>. Es exactamente el nombre real del " +
      "archivo, sin acentos ni símbolos especiales para " +
      "que la descarga conserve el nombre y la extensión. " +
      "Pon un título que se entienda en una carpeta de " +
      "descargas ajena.";
    return;
  }
  nodo.textContent = "Comprobando el nombre del archivo " +
    "que recibirá…";
  const secuencia = ++exportacionPanel.nombrePrevistoSecuencia;
  if (exportacionPanel.nombrePrevistoTemporizador) {
    clearTimeout(exportacionPanel.nombrePrevistoTemporizador);
  }
  exportacionPanel.nombrePrevistoTemporizador = setTimeout(
    async () => {
      try {
        const datos = await apiJson(
          rutaExportarPanel("/nombre-previsto-exportacion"),
          "POST", cuerpoExportarPanel({
            titulo, formato: extension,
            incluir_personales: incluyendo,
          }));
        if (secuencia !==
            exportacionPanel.nombrePrevistoSecuencia) return;
        if (datos.nombre_previsto) {
          exportacionPanel.nombrePrevisto =
            datos.nombre_previsto;
          exportacionPanel.nombrePrevistoClave = clave;
          exportacionPanel.tituloRecordable =
            datos.titulo_recordable || "";
          exportacionPanel.tituloRecordableClave = clave;
          nodo.innerHTML = "Nombre del archivo que " +
            "recibirá: <code>" +
            escapar(datos.nombre_previsto) +
            "</code>. Es exactamente el nombre real del " +
            "archivo, sin acentos ni símbolos especiales " +
            "para que la descarga conserve el nombre y la " +
            "extensión. Pon un título que se entienda en " +
            "una carpeta de descargas ajena.";
        } else {
          exportacionPanel.nombrePrevisto = "";
          exportacionPanel.nombrePrevistoClave = "";
          nodo.textContent = datos.motivo ||
            "Pon un título que se entienda en una carpeta " +
            "de descargas ajena.";
        }
      } catch (error) {
        if (secuencia !==
            exportacionPanel.nombrePrevistoSecuencia) return;
        exportacionPanel.nombrePrevisto = "";
        exportacionPanel.nombrePrevistoClave = "";
        /* En llano, sin
           «Failed to fetch» en la ventana de exportar. */
        nodo.textContent = "No se ha podido comprobar el " +
          "nombre del archivo: " + detalleErrorLlano(error);
      }
    }, 350);
}
function actualizarBotonExportarPanel() {
  const boton = $("exportar-confirmar");
  if (!boton) return;
  boton.textContent = botonFormatoExportar();
  const preparacion = exportacionPanel.preparacion;
  const titulo = ($("exportar-titulo") || {}).value || "";
  const viejos = $("exportar-confirmar-viejos");
  const incluir = $("exportar-incluir-personales");
  const confirmarPersonales = $("exportar-confirmar-personales");
  boton.disabled = !preparacion || exportacionPanel.trabajando ||
    !titulo.trim() ||
    Boolean(preparacion && (preparacion.avisos_datos || []).length &&
      !(viejos && viejos.checked)) ||
    Boolean(incluir && incluir.checked &&
      !(confirmarPersonales && confirmarPersonales.checked));
  pintarNombrePrevistoExportar();
}
function abrirQuePrometeDesdeExportar() {
  /* La ventana de exportar enlaza la casa
     de los límites, no solo la menciona. La ventana es modal y
     la casa vive en Ajustes y ayuda: se cierra sin exportar y
     se llega a la casa con el foco en su resumen. Formato y
     título quedan para reabrir en el mismo panel; la
     preparación se vuelve a pedir, no se finge la anterior.
     Generando no se cierra ni se aborta nada. */
  if (exportacionPanel.trabajando) {
    anunciar("La exportación se está generando: espera a que " +
      "termine o cancélala antes de ir a «Qué promete " +
      "ETLMaster».");
    return;
  }
  const dialogo = $("dialogo-exportar-panel");
  exportacionPanel.retornoCasa = {
    panelId: PD.panel ? PD.panel.id : null,
    formato: formatoExportar(),
    titulo: ($("exportar-titulo") || {}).value || "",
  };
  exportacionPanel.cierreAnunciado = true;
  if (dialogo && dialogo.open) dialogo.close();
  abrirQuePromete();
  anunciar("Ventana de exportar cerrada sin exportar: estás en " +
    "«Qué promete ETLMaster». Al volver al Dashboard, " +
    "«Exportar» conserva el formato y el título que tenías.");
}
function pintarPreparacionExportar(datos, conservar) {
  exportacionPanel.preparacion = datos;
  const formato = formatoExportar();
  const antes = conservar ? {
    titulo: $("exportar-titulo").value,
    viejos: Boolean($("exportar-confirmar-viejos") &&
      $("exportar-confirmar-viejos").checked),
    incluir: Boolean($("exportar-incluir-personales") &&
      $("exportar-incluir-personales").checked),
    confirmar: Boolean($("exportar-confirmar-personales") &&
      $("exportar-confirmar-personales").checked),
  } : null;
  const cuerpo = $("exportar-incluye-cuerpo");
  const lineas = [];
  if (exportacionPanel.piezaId) {
    const piezaAlcance = piezaPorId(exportacionPanel.piezaId);
    lineas.push("<li>Solo este resultado («" +
      escapar(piezaAlcance ? piezaAlcance.titulo : "") +
      "») tal cual se enseña, con su periodo y filtros " +
      "puestos: HTML congelado, PDF o imagen PNG de ese " +
      "resultado. Nada sale solo y " +
      "compartir no cambia datos ni recalcula nada.</li>");
  }
  /* El indicador en caliente se declara como tal
     al compartir: en el archivo sale congelado con su fecha y
     no se refresca, no una «vista congelada» en genérico. */
  const calientes = piezas().filter((pieza) =>
    (!exportacionPanel.piezaId ||
      pieza.id === exportacionPanel.piezaId) &&
    recetaVista(pieza) && recetaVista(pieza).vista === "indicador");
  for (const caliente of calientes) {
    lineas.push("<li>«" + escapar(caliente.titulo) +
      "» es un indicador en caliente: en el archivo sale " +
      "congelado con la cifra y la fecha de ahora y no se " +
      "refresca; en pantalla seguirá releyendo el resultado " +
      "enviado.</li>");
  }
  if (datos.compartir && datos.compartir.que_vera) {
    lineas.push("<li>" + escapar(datos.compartir.que_vera) +
      "</li>");
  }
  for (const linea of datos.recorte_declarado || []) {
    lineas.push("<li>" + escapar(linea) + "</li>");
  }
  for (const salida of datos.salidas || []) {
    const fuentes = (salida.fuentes || []).map((fuente) =>
      "«" + escapar(fuente.nombre || "Fuente") + "»" +
      (fuente.sin_cargar ? " aún sin cargar"
        : fuente.llegada_texto
          ? " llegó el " + escapar(fuente.llegada_texto) : "") +
      (fuente.tarde ? " (llega tarde)" : "")).join("; ");
    lineas.push("<li>Fuente y frescura: salida «" +
      escapar(salida.salida || "") + "»" +
      (fuentes ? ": " + fuentes : "") +
      (salida.ejecutado_texto
        ? " · ejecutado el " + escapar(salida.ejecutado_texto)
        : salida.estado_codigo === "sin_ejecutar"
          ? " · sin ejecutar" : "") + ".</li>");
    if (salida.frescura) {
      lineas.push("<li>Frescura: " + escapar(salida.frescura) +
        "</li>");
    }
  }
  if (datos.alcance && datos.alcance.tipo_panel !== "arranque") {
    lineas.push("<li>" + escapar(datos.alcance.declaracion || "") +
      "</li>");
  }
  const botonCasaExportar =
    ' <button type="button" class="boton secundario" ' +
    'data-que-promete-exportar="1">Qué promete ETLMaster' +
    "</button>";
  if (datos.detalle && datos.detalle.declaracion) {
    lineas.push("<li>" + (formato === "png"
      ? "Detalle declarado en la imagen, sin filas: "
      : formato === "html"
        ? "Detalle como tabla de la muestra declarada, " +
          "con su total: "
        : "Detalle en el anexo: ") +
      escapar(datos.detalle.declaracion) + botonCasaExportar +
      "</li>");
  }
  if (datos.comparacion_foto) {
    lineas.push("<li>" +
      escapar(datos.comparacion_foto.declaracion || "") + "</li>");
  }
  lineas.push(formato === "png"
    ? "<li>La imagen es el panel entero como documento en " +
      "claro, con todas las piezas aunque en pantalla haya " +
      "scroll; los gráficos van capturados en claro aunque la " +
      "app esté en oscuro, con sus cifras exactas escritas " +
      "desde los datos en la leyenda.</li>"
    : formato === "html"
      ? "<li>El HTML es un solo archivo estático, sin " +
        "JavaScript y sin red: se abre en cualquier navegador " +
        "sin ETLMaster, con todas las piezas y el detalle como " +
        "tabla; los gráficos van capturados en claro aunque " +
        "la app esté en oscuro, con sus cifras exactas " +
        "escritas desde los datos en la leyenda.</li>"
        : "<li>Los gráficos van como imagen tal como se ven, " +
          "con sus cifras exactas escritas desde los datos " +
          "en la leyenda y en el anexo.</li>");
  const ocultadas = (datos.personales &&
    datos.personales.ocultadas) || [];
  /* Lo preparado respeta el sí ya pedido: si viene con incluidas, se declaran como
     incluidas y la casilla nace marcada, nunca «sin
     personales detectadas». */
  const incluidas = (datos.personales &&
    datos.personales.incluidas) || [];
  const personales = ocultadas.concat(incluidas);
  if (incluidas.length) {
    lineas.push("<li>Personales incluidos porque se pidió " +
      "expresamente: " + escapar(incluidas.join(", ")) +
      ". Quien reciba el archivo los verá.</li>");
  } else if (ocultadas.length) {
    lineas.push("<li>Personales ocultos por defecto: " +
      escapar(ocultadas.join(", ")) +
      ". Una pieza que agrupe o muestre una de esas " +
      "columnas irá sin imagen ni cifras, con la " +
      "declaración de que sus valores no viajan.</li>");
  } else if (!((datos.personales &&
      datos.personales.candidatas) || []).length) {
    lineas.push("<li>Sin columnas personales detectadas por " +
      "nombre conocido; un nombre raro podría no caer en la " +
      "detección: revísalo antes de entregar el documento.</li>");
  }
  if (datos.compartir && datos.compartir.grafico_cruce) {
    lineas.push("<li>" + escapar(datos.compartir.grafico_cruce) +
      "</li>");
  }
  const candidatas = (datos.personales &&
    datos.personales.candidatas) || [];
  for (const candidata of candidatas) {
    lineas.push("<li>" + escapar(
      candidata.declaracion || candidata) + "</li>");
  }
  if (datos.compartir && datos.compartir.registro) {
    lineas.push("<li>" + escapar(datos.compartir.registro) +
      "</li>");
  }
  cuerpo.innerHTML =
    "<ul>" + lineas.join("") + "</ul>" +
    (formato === "png"
      ? "<p>Procedencia, frescura y recorte van impresos en " +
        "el pie de la imagen.</p>"
      : formato === "html"
        ? "<p>Procedencia, frescura y recorte van escritos " +
          "en el pie del archivo.</p>"
        : "<p>Procedencia, frescura y recorte van impresos " +
            "en el pie de cada página.</p>");
  cuerpo.querySelectorAll("[data-que-promete-exportar]")
    .forEach((boton) => boton.addEventListener(
      "click", abrirQuePrometeDesdeExportar));
  const avisos = datos.avisos_datos || [];
  $("exportar-avisos").innerHTML = avisos.length
    ? '<div class="exportar-aviso"><strong>Antes de exportar, ' +
      "ten en cuenta:</strong><ul>" +
      avisos.map((aviso) => "<li>" + escapar(aviso) + "</li>")
        .join("") + "</ul>" +
      '<label class="exportar-confirmar">' +
      '<input type="checkbox" id="exportar-confirmar-viejos">' +
      "<span>Confirmo que quiero exportar con estos datos; " +
      "quien reciba el archivo verá el aviso y la fecha de " +
      "los datos escritos en el documento.</span></label></div>"
    : "";
  $("exportar-personales").innerHTML = personales.length
    ? '<label class="exportar-confirmar">' +
      '<input type="checkbox" id="exportar-incluir-personales">' +
      "<span>Incluir también las columnas personales (" +
      escapar(personales.join(", ")) +
      ") en el documento que se enviará.</span></label>" +
      '<div class="exportar-aviso" id="exportar-confirmar-' +
      'personales-caja" hidden>' +
      '<label class="exportar-confirmar">' +
      '<input type="checkbox" id="exportar-confirmar-personales">' +
      "<span>Confirmo que quiero que salgan estos datos " +
      "personales en el documento: " +
      escapar(personales.join(", ")) +
      ". Quien reciba el archivo los verá, y quedará " +
      "registrado que van incluidos, sin sus valores en " +
      "el registro.</span></label></div>"
    : "";
  const viejos = $("exportar-confirmar-viejos");
  if (viejos) viejos.addEventListener("change",
    actualizarBotonExportarPanel);
  const incluir = $("exportar-incluir-personales");
  if (incluir) incluir.addEventListener("change", () => {
    const caja = $("exportar-confirmar-personales-caja");
    if (caja) caja.hidden = !incluir.checked;
    const confirmar = $("exportar-confirmar-personales");
    if (confirmar && !incluir.checked) confirmar.checked = false;
    actualizarBotonExportarPanel();
  });
  const confirmarPersonales = $("exportar-confirmar-personales");
  if (confirmarPersonales) confirmarPersonales.addEventListener(
    "change", actualizarBotonExportarPanel);
  const titulo = $("exportar-titulo");
  if (!antes && incluidas.length) {
    const incluirCaja = $("exportar-incluir-personales");
    if (incluirCaja) {
      incluirCaja.checked = true;
      const caja = $("exportar-confirmar-personales-caja");
      if (caja) caja.hidden = false;
    }
  }
  if (antes) {
    titulo.value = antes.titulo;
    const viejosCaja = $("exportar-confirmar-viejos");
    if (viejosCaja) viejosCaja.checked = antes.viejos;
    const incluirCaja = $("exportar-incluir-personales");
    if (incluirCaja) {
      incluirCaja.checked = antes.incluir;
      const caja = $("exportar-confirmar-personales-caja");
      if (caja) caja.hidden = !antes.incluir;
      const confirmarCaja = $("exportar-confirmar-personales");
      if (confirmarCaja) confirmarCaja.checked = antes.confirmar;
    }
  } else if (titulo && datos.titulo_sugerido &&
      !tituloRecordadoExportar()) {
    /* El título recordado de la última vez manda
       sobre el sugerido; sin recuerdo, el sugerido. */
    titulo.value = datos.titulo_sugerido;
  }
  $("exportar-estado").textContent = "";
  actualizarBotonExportarPanel();
}
async function abrirExportarPanel(piezaId) {
  const dialogo = $("dialogo-exportar-panel");
  if (!dialogo) return;
  exportacionPanel.piezaId = typeof piezaId === "string" && piezaId
    ? piezaId : null;
  const piezaAlcance = exportacionPanel.piezaId
    ? piezaPorId(exportacionPanel.piezaId) : null;
  const tituloDialogo = $("exportar-panel-titulo");
  if (tituloDialogo) {
    tituloDialogo.textContent = piezaAlcance
      ? "Compartir · Exportar este resultado: «" +
        piezaAlcance.titulo + "»"
      : "Exportar esta vista como documento";
  }
  exportacionPanel.preparacion = null;
  exportacionPanel.nombrePrevisto = "";
  exportacionPanel.nombrePrevistoClave = "";
  exportacionPanel.tituloRecordable = "";
  exportacionPanel.tituloRecordableClave = "";
  exportacionPanel.nombrePrevistoSecuencia += 1;
  exportacionPanel.trabajando = false;
  exportacionPanel.cierreAnunciado = false;
  errorExportar("");
  const nombrePrevisto = $("exportar-nombre-previsto");
  if (nombrePrevisto) nombrePrevisto.textContent = "";
  $("exportar-avisos").innerHTML = "";
  $("exportar-personales").innerHTML = "";
  /* Retorno de la casa: si se fue a «Qué
     promete ETLMaster» desde esta ventana y se reabre en el
     mismo panel, formato y título son los que se tenían; en
     otro panel el retorno se descarta y nace como siempre. */
  const retorno = exportacionPanel.retornoCasa;
  exportacionPanel.retornoCasa = null;
  const conservarRetorno = Boolean(retorno && PD.panel &&
    retorno.panelId === PD.panel.id);
  const formatoRetorno = conservarRetorno
    ? retorno.formato : "pdf";
  /* Se propone el título de la última vez recordado
     en este equipo para este panel/resultado; sin recuerdo,
     el de la pieza o el del panel, como siempre. */
  $("exportar-titulo").value = conservarRetorno
    ? retorno.titulo
    : tituloRecordadoExportar() ||
      (piezaAlcance ? piezaAlcance.titulo
      : (PD.panel && PD.panel.nombre) || "");
  pintarDestinoExportar();
  for (const radio of dialogo.querySelectorAll(
      'input[name="exportar-formato"]')) {
    radio.checked = radio.value === formatoRetorno;
  }
  /* Tras una exportación el diálogo se cierra generando y los
     inputs quedan deshabilitados: al reabrir se rehabilitan
     (título y formatos), o no se podría cambiar
     ni el título ni el formato en la segunda exportación. */
  for (const nodo of dialogo.querySelectorAll("input")) {
    nodo.disabled = false;
  }
  /* Compartiendo un solo resultado no se ofrece la imagen del
     panel entero: saldrían todas las piezas y no es lo que se
     está compartiendo. Quedan la vista congelada, el PDF y la
     tabla de ese resultado. */
  const radioPng = dialogo.querySelector(
    'input[name="exportar-formato"][value="png"]');
  if (radioPng) {
    const etiquetaPng = radioPng.closest("label");
    if (etiquetaPng) etiquetaPng.hidden = Boolean(piezaAlcance);
    radioPng.disabled = Boolean(piezaAlcance);
    if (piezaAlcance && radioPng.checked) {
      const radioPdf = dialogo.querySelector(
        'input[name="exportar-formato"][value="pdf"]');
      if (radioPdf) radioPdf.checked = true;
    }
  }
  actualizarBotonExportarPanel();
  $("exportar-confirmar").disabled = true;
  $("exportar-cancelar").textContent = "Cancelar";
  abrirDialogoDashboard(dialogo);
  /* Primera parada útil y visible: el formato elegido,
     con el diálogo arriba; antes el foco iba al título del
     documento fuera del viewport. */
  dialogo.scrollTop = 0;
  const formatoElegido = dialogo.querySelector(
    'input[name="exportar-formato"]:checked') ||
    dialogo.querySelector('input[name="exportar-formato"]');
  if (formatoElegido) {
    formatoElegido.focus({ preventScroll: true });
    formatoElegido.scrollIntoView({ block: "nearest" });
  }
  if (PD.panel && PD.proyectoId !== estado.proyectoId) {
    /* Cambiar de proyecto y abrir
       Exportar antes de que cargue su panel pedía la foto del
       panel anterior contra el proyecto nuevo («Ese panel no
       existe en este proyecto»). Se dice en llano y no se
       prepara nada con el panel viejo. */
    $("exportar-incluye-cuerpo").innerHTML =
      "<p>El panel de este proyecto aún se está cargando.</p>";
    errorExportar("Espera a que el panel termine de cargar y " +
      "vuelve a abrir «Exportar»: no se ha generado nada.", true);
    anunciar("El panel de este proyecto aún se está cargando: " +
      "espera a que termine y vuelve a abrir «Exportar».");
    return;
  }
  if (!PD.panel || PD.blancoSinGuardar) {
    $("exportar-incluye-cuerpo").innerHTML =
      "<p>Este panel aún no está guardado.</p>";
    errorExportar("Guarda primero el panel (Guardar y salir) y " +
      "después expórtalo: no se ha generado nada.", true);
    return;
  }
  if (!piezas().length) {
    $("exportar-incluye-cuerpo").innerHTML =
      "<p>Este panel no tiene piezas.</p>";
    errorExportar("Este panel no tiene piezas: añade alguna " +
      "antes de exportar su vista. No se ha generado nada.", true);
    return;
  }
  const secuencia = ++exportacionPanel.secuencia;
  $("exportar-incluye-cuerpo").innerHTML =
    "<p>Comprobando qué incluye…</p>";
  $("exportar-estado").textContent =
    "Comprobando qué incluye la exportación…";
  try {
    const datos = await apiJson(
      rutaExportarPanel("/preparar-exportacion"), "POST",
      cuerpoExportarPanel());
    if (secuencia !== exportacionPanel.secuencia || !dialogo.open) {
      return;
    }
    pintarPreparacionExportar(datos, conservarRetorno);
    anunciar("Exportar esta vista como documento: revisa qué " +
      "incluye y pulsa «" + botonFormatoExportar() + "».");
  } catch (error) {
    if (secuencia !== exportacionPanel.secuencia || !dialogo.open) {
      return;
    }
    $("exportar-incluye-cuerpo").innerHTML =
      "<p>No se ha podido comprobar qué incluye.</p>";
    $("exportar-estado").textContent = "";
    /* Mismo llano que
       el fallo de generación, sin texto técnico crudo. */
    errorExportar("No se ha podido comprobar qué incluye: " +
      detalleErrorLlano(error) +
      " Vuelve a abrir «Exportar»; tu vista queda como estaba.",
      true);
  }
}
function capturarGraficoEnClaro(grafico) {
  /* El documento PNG va en claro aunque la app esté en
     oscuro; la captura oscura sobre papel sería ilegible. Se
     repinta la opción en una instancia temporal sin tema
     oscuro, fondo blanco, paleta clara y textos oscuros. Si
     algo falla, la pieza va sin imagen declarada con su
     leyenda exacta: nunca imagen oscura en el documento. */
  if (!window.echarts) return null;
  /* Clon que conserva las funciones: el clon JSON las borraba
     y la captura perdía las etiquetas cortas de pantalla
el reparto de
     etiquetas de la tendencia y el formato de cifra con
     €/% de los ejes y las barras. Solo se copian objetos
     planos y arrays; las funciones (formatter/interval de
     pantalla, que solo leen datos ya pintados) viajan por
     referencia y la opción viva no se toca. */
  const clonar = (valor, vistos = new WeakMap()) => {
    if (!valor || typeof valor !== "object") return valor;
    if (vistos.has(valor)) return vistos.get(valor);
    if (Array.isArray(valor)) {
      const copia = [];
      vistos.set(valor, copia);
      for (const elemento of valor) {
        copia.push(clonar(elemento, vistos));
      }
      return copia;
    }
    const prototipo = Object.getPrototypeOf(valor);
    if (prototipo !== Object.prototype && prototipo !== null) {
      return valor;
    }
    const copia = {};
    vistos.set(valor, copia);
    for (const clave of Object.keys(valor)) {
      copia[clave] = clonar(valor[clave], vistos);
    }
    return copia;
  };
  const opcion = clonar(grafico.getOption() || {});
  opcion.animation = false;
  opcion.backgroundColor = "#ffffff";
  const paletaClara = ["#007A8C", "#E69F00", "#087F5B",
    "#006DAE", "#7FB069", "#855400"];
  opcion.color = paletaClara;
  /* Tamaños de documento: la instancia temporal es más grande
     que la tarjeta de pantalla y la imagen se lee en un correo
     a mitad de ancho; con los tamaños de pantalla las
     etiquetas salían diminutas. */
  opcion.textStyle = Object.assign({}, opcion.textStyle,
    { color: "#05303B", fontSize: 22 });
  /* Margen de documento de verdad: getOption devuelve el
     grid como array y el margen anterior solo se ponía si no
     lo era, así que nunca se aplicaba y la captura heredaba
     el grid de pantalla (top 6, left 2) con letra de 20 px:
     primera etiqueta rotada y marca superior cortadas en el
     borde. Aire según orientación: arriba
     para la marca superior (y la leyenda si la hay), a los
     lados para la primera y última etiqueta —en barras
     horizontales la cifra va a la derecha— y abajo para las
     rotadas y, en el mapa de calor, su escala. */
  const ejesX = [].concat(opcion.xAxis || []);
  const ejesY = [].concat(opcion.yAxis || []);
  const categoriaX = ejesX.some(
    (eje) => eje && eje.type === "category");
  const categoriaY = ejesY.some(
    (eje) => eje && eje.type === "category");
  const hayLeyenda = [].concat(opcion.legend || []).some(
    (parte) => parte && parte.show !== false);
  const hayEscala = [].concat(opcion.visualMap || []).length > 0 &&
    ![].concat(opcion.series || []).some(
      (serie) => serie && serie.type === "map");
  for (const rejilla of [].concat(opcion.grid || [])) {
    if (!rejilla || typeof rejilla !== "object") continue;
    Object.assign(rejilla, {
      left: categoriaY && !categoriaX ? 20 : 64,
      right: categoriaY && !categoriaX ? 72 : 44,
      top: hayLeyenda ? 64 : 44,
      bottom: hayEscala ? 124 : categoriaX ? 64 : 56,
      containLabel: true,
    });
  }
  const ejes = ejesX.map((eje) => [eje, true])
    .concat(ejesY.map((eje) => [eje, false]));
  for (const [eje, esX] of ejes) {
    if (!eje || typeof eje !== "object") continue;
    eje.axisLabel = Object.assign({}, eje.axisLabel,
      { color: "#38616B", fontSize: 20, hideOverlap: true });
    if (eje.type === "category") {
      /* Rotada solo la categoría horizontal sin salto de
         línea (tendencia, mapa de calor): las barras ya
         envuelven su nombre entero y la categoría vertical
         de las horizontales se lee sin rotar. El interval
         de pantalla se conserva: la captura enseña las
         mismas etiquetas cortas que la pantalla y la
         leyenda exacta del servidor lleva todas. */
      eje.axisLabel.rotate = esX && !eje.axisLabel.width ? 25 : 0;
      if (eje.axisLabel.width) {
        /* Nombre envuelto a letra de documento: el ancho y el
           alto de línea de pantalla dejaban las líneas
           pisándose en la captura (mirado en barras
           horizontales y verticales). */
        eje.axisLabel.width = Math.min(460,
          Math.round(eje.axisLabel.width * 1.8));
        eje.axisLabel.lineHeight = 24;
      }
    }
    if (eje.name) {
      /* Nombre del eje centrado: al final se cortaba contra
         el borde («Longitud» en mapa de puntos). */
      eje.nameLocation = "middle";
      eje.nameGap = esX ? 40 : 64;
    }
    eje.nameTextStyle = Object.assign({}, eje.nameTextStyle,
      { color: "#38616B", fontSize: 20 });
    eje.axisLine = Object.assign({}, eje.axisLine, {
      lineStyle: Object.assign(
        {}, eje.axisLine && eje.axisLine.lineStyle,
        { color: "#38616B" }) });
    eje.splitLine = Object.assign({}, eje.splitLine, {
      lineStyle: Object.assign(
        {}, eje.splitLine && eje.splitLine.lineStyle,
        { color: "#D3EFF3" }) });
  }
  for (const grupo of [opcion.legend, opcion.title,
                       opcion.visualMap]) {
    for (const parte of [].concat(grupo || [])) {
      if (parte && typeof parte === "object") {
        parte.textStyle = Object.assign({}, parte.textStyle,
          { color: "#05303B", fontSize: 20 });
      }
    }
  }
  const series = [].concat(opcion.series || []);
  if (series.some((s) => s && s.type === "map")) {
    /* El visualMap heredado trae la escala del tema oscuro y
       no se deja pisar de forma fiable en el repintado: se
       quita y cada territorio lleva su color de la escala
       clara calculado desde su valor. La leyenda escrita con
       valores manda; la escala Más/Menos no se enseñaba en
       la tarjeta. */
    delete opcion.visualMap;
    const mezclar = (desde, hasta, fraccion) => {
      const canal = (a, b) => Math.round(
        a + (b - a) * fraccion).toString(16).padStart(2, "0");
      return "#" + canal(desde[0], hasta[0]) +
        canal(desde[1], hasta[1]) + canal(desde[2], hasta[2]);
    };
    for (const serie of series) {
      if (!serie || serie.type !== "map") continue;
      const valores = [].concat(serie.data || [])
        .map((d) => d && Number(d.value))
        .filter((v) => Number.isFinite(v));
      const minimo = Math.min(0, ...valores);
      const maximo = Math.max(1, ...valores);
      for (const dato of [].concat(serie.data || [])) {
        if (!dato || typeof dato !== "object" ||
            !Number.isFinite(Number(dato.value))) continue;
        const fraccion = maximo > minimo
          ? (Number(dato.value) - minimo) / (maximo - minimo)
          : 1;
        dato.itemStyle = Object.assign({}, dato.itemStyle, {
          areaColor: mezclar([211, 239, 243], [0, 122, 140],
                             Math.min(Math.max(fraccion, 0), 1)),
          borderColor: "#38616B",
        });
      }
    }
  }
  series.forEach((serie, indice) => {
    if (!serie || typeof serie !== "object") return;
    const color = paletaClara[indice % paletaClara.length];
    if (serie.label) {
      serie.label = Object.assign({}, serie.label,
        { color: "#05303B", fontSize: 20 });
    }
    if (serie.type === "line" || serie.type === "bar" ||
        serie.type === "scatter") {
      serie.itemStyle = Object.assign({}, serie.itemStyle,
        { color });
      serie.lineStyle = Object.assign({}, serie.lineStyle,
        { color, width: 4, opacity: 1 });
      if (serie.type === "line") serie.symbolSize = 11;
    }
    if (serie.type === "map") {
      serie.itemStyle = Object.assign({}, serie.itemStyle,
        { areaColor: "#F7FBF9", borderColor: "#38616B" });
      if (serie.label) serie.label.fontSize = 16;
    }
    /* Atenuados de pantalla (cruce/periodo no elegido) a
       opacidad legible en papel: el elegido sigue marcado en
       ámbar y la leyenda escrita manda en las cifras. */
    for (const dato of [].concat(serie.data || [])) {
      if (dato && typeof dato === "object" && dato.itemStyle &&
          typeof dato.itemStyle.opacity === "number" &&
          dato.itemStyle.opacity < 0.85) {
        dato.itemStyle.opacity = 0.85;
      }
      if (dato && typeof dato === "object" &&
          typeof dato.symbolSize === "number") {
        dato.symbolSize = Math.max(dato.symbolSize * 2, 11);
      }
    }
  });
  /* Tamaño temporal según el aspecto de la tarjeta: un lienzo
     fijo 1000x600 dejaba el mapa diminuto en su caja y las
     etiquetas de la tendencia a mitad de tamaño relativo. */
  const anchoTemp = Math.round(Math.min(Math.max(
    (grafico.getWidth() || 500) * 2.2, 700), 1200));
  const altoTemp = Math.round(Math.min(Math.max(
    (grafico.getHeight() || 300) * 2.2, 420), 700));
  const nodo = document.createElement("div");
  nodo.style.cssText = "position:fixed;left:-10000px;top:0;" +
    "width:" + anchoTemp + "px;height:" + altoTemp +
    "px;background:#ffffff";
  document.body.appendChild(nodo);
  let temporal = null;
  try {
    temporal = window.echarts.init(nodo, null,
      { renderer: "canvas", width: anchoTemp, height: altoTemp });
    temporal.setOption(opcion);
    return temporal.getDataURL({
      type: "png", pixelRatio: 1.5, backgroundColor: "#ffffff",
    });
  } finally {
    if (temporal) temporal.dispose();
    nodo.remove();
  }
}
function capturarFormaEnviadaEnClaro(pieza) {
  /* El gráfico enviado no es
     ECharts: su forma puesta se captura en claro desde lo
     que se enseña en pantalla (todos los grupos, etiqueta y cifra
     exacta junto a cada barra), para que la foto sea fiel y
     no una foto vacía. La cifra que manda sigue siendo
     la del texto de la foto, nunca la del píxel. */
  const nodo = document.querySelector(
    '#dashboard-lienzo [data-pieza="' + CSS.escape(pieza.id) + '"]');
  if (!nodo) return null;
  let formaTarta = null;
  let grupos = [...nodo.querySelectorAll("[data-tarta-grupo]")]
    .map((fila) => ({
      etiqueta: fila.dataset.tartaGrupo || "",
      cifra: (fila.querySelector(".tarta-leyenda-cifra") || {})
        .textContent?.trim() || "",
      valor: Number(fila.dataset.tartaValor) || 0,
      porcentaje: Number(fila.dataset.tartaPorcentaje) || 0,
      fraccion: (Number(fila.dataset.tartaPorcentaje) || 0) / 100,
    })).filter((grupo) => grupo.etiqueta);
  if (grupos.length) {
    const receta = recetaEnviado(pieza) || recetaVista(pieza) || {};
    /* «Reparto» es tarta completa también en la foto; solo la
       rosquilla deja el centro tapado. */
    formaTarta = receta.forma === "rosquilla" ? "rosquilla" : "tarta";
  }
  if (!grupos.length) grupos = [...nodo.querySelectorAll(".enviado-grupo")]
    .map((grupo) => {
      const etiqueta = grupo.querySelector(".enviado-grupo-etiqueta");
      const cifra = grupo.querySelector(".enviado-grupo-cifra");
      const relleno = grupo.querySelector(".enviado-barra-relleno");
      return {
        etiqueta: etiqueta ? etiqueta.innerText.trim() : "",
        cifra: cifra ? cifra.innerText.trim() : "",
        fraccion: relleno
          ? Math.min(1, Math.max(0,
              parseFloat(relleno.style.width) / 100 || 0))
          : 0,
      };
    }).filter((grupo) => grupo.etiqueta || grupo.cifra);
  if (!grupos.length && nodo.querySelector(".desglose-lista")) {
    /* El desglose de barras (cinco o más categorías) es HTML,
       no ECharts ni forma enviada: sin leerlo aquí, el
       gráfico por producto salía sin imagen en PDF, HTML y
       PNG. Se captura lo que se ve: nombre entero, barra y
       cifra exacta de cada categoría. */
    grupos = [...nodo.querySelectorAll(
      ".desglose-lista .desglose-fila")].map((fila) => {
      const etiqueta = fila.querySelector(".desglose-nombre");
      const cifra = fila.querySelector(".desglose-valor");
      const barra = fila.querySelector(".desglose-barra");
      return {
        etiqueta: etiqueta ? etiqueta.textContent.trim() : "",
        cifra: cifra ? cifra.textContent.trim() : "",
        fraccion: barra
          ? Math.min(1, Math.max(0,
              parseFloat(barra.style.width) / 100 || 0))
          : 0,
      };
    }).filter((grupo) => grupo.etiqueta || grupo.cifra);
  }
  let forma = formaTarta;
  if (!grupos.length && nodo.querySelector(".enviado-serie")) {
    /* La serie enviada se pinta como línea SVG propia, sin
       grupos de barras: sin leerla aquí, la exportación
       salía sin imagen de la serie en los tres formatos,
       solo con su leyenda. Se captura la misma línea que se
       ve (forma entre el mínimo y el máximo, como en
       pantalla) desde el resultado enviado y su receta, con
       la etiqueta y la cifra exacta de cada punto. */
    const informe = informeDe(pieza);
    const receta = recetaEnviado(pieza) || {};
    const filas = (informe && informe.tabla &&
      informe.tabla.filas) || [];
    const filasSerie = filas.map((fila) => {
      const valor = receta.columna_valor
        ? fila[receta.columna_valor] : null;
      return {
        etiqueta: receta.columna_etiqueta
          ? etiquetaEnviado(fila[receta.columna_etiqueta]) : "",
        cifra: formatearCifraEnviado(valor, receta.formato || "numero"),
        numero: Number.isFinite(Number(valor)) && valor !== null &&
          valor !== "" ? Number(valor) : null,
      };
    }).filter((punto) => punto.etiqueta && punto.numero !== null);
    if (filasSerie.length) {
      const valores = filasSerie.map((punto) => punto.numero);
      const minimo = Math.min(...valores);
      const maximo = Math.max(...valores);
      const rango = maximo - minimo || 1;
      grupos = filasSerie.map((punto) => ({
        etiqueta: punto.etiqueta,
        cifra: punto.cifra,
        fraccion: (punto.numero - minimo) / rango,
      }));
      forma = "linea";
    }
  }
  if (!grupos.length) return null;
  if (!forma) {
    const formaNodo = nodo.querySelector(
      ".edicion-forma-barras,.edicion-forma-columnas,.edicion-forma-linea," +
      ".edicion-forma-reparto,.edicion-forma-tarta," +
      ".edicion-forma-rosquilla");
    forma = formaNodo
      ? [...formaNodo.classList].find((clase) =>
          clase.startsWith("edicion-forma-"))
          .slice("edicion-forma-".length)
      : "barras";
  }
  const escala = 2;
  const esTarta = ["tarta", "rosquilla", "reparto"].includes(forma);
  const ancho = esTarta ? 1040 : 880;
  const alto = forma === "barras"
    ? 56 * grupos.length + 36
    : ["tarta", "rosquilla", "reparto"].includes(forma)
      ? Math.max(440, 56 * grupos.length + 60) : 420;
  const lienzo = document.createElement("canvas");
  lienzo.width = ancho * escala;
  lienzo.height = alto * escala;
  const ctx = lienzo.getContext("2d");
  if (!ctx) return null;
  ctx.scale(escala, escala);
  ctx.fillStyle = "#ffffff";
  ctx.fillRect(0, 0, ancho, alto);
  ctx.fillStyle = "#1c2b33";
  ctx.font = "600 21px system-ui, sans-serif";
  const colores = ["#007A8C", "#E69F00", "#087F5B", "#006DAE",
    "#7FB069", "#B5651D", "#6C5CE7", "#C2185B", "#00838F",
    "#558B2F"];
  if (forma === "columnas") {
    const hueco = (ancho - 80) / grupos.length;
    grupos.forEach((grupo, indice) => {
      const x = 40 + indice * hueco + hueco * 0.18;
      const w = hueco * 0.64;
      const h = Math.max(6, grupo.fraccion * 250);
      ctx.fillStyle = "#0d5c63";
      ctx.fillRect(x, 310 - h, w, h);
      ctx.fillStyle = "#1c2b33";
      ctx.textAlign = "center";
      ctx.fillText(grupo.cifra, x + w / 2, 310 - h - 12,
        hueco - 8);
      ctx.font = "19px system-ui, sans-serif";
      ctx.fillText(grupo.etiqueta, x + w / 2, 345, hueco - 8);
      ctx.font = "600 21px system-ui, sans-serif";
    });
  } else if (forma === "linea" && grupos.length > 1) {
    ctx.strokeStyle = "#0d5c63";
    ctx.lineWidth = 4;
    ctx.beginPath();
    grupos.forEach((grupo, indice) => {
      const x = 70 + indice * (ancho - 140) /
        (grupos.length - 1);
      const y = 320 - grupo.fraccion * 240;
      if (indice) ctx.lineTo(x, y); else ctx.moveTo(x, y);
    });
    ctx.stroke();
    grupos.forEach((grupo, indice) => {
      const x = 70 + indice * (ancho - 140) /
        (grupos.length - 1);
      const y = 320 - grupo.fraccion * 240;
      ctx.fillStyle = "#0d5c63";
      ctx.beginPath();
      ctx.arc(x, y, 7, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "#1c2b33";
      ctx.textAlign = "center";
      ctx.fillText(grupo.cifra, x, y - 18, 170);
      ctx.font = "19px system-ui, sans-serif";
      ctx.fillText(grupo.etiqueta, x, 365, 170);
      ctx.font = "600 21px system-ui, sans-serif";
    });
  } else if (["tarta", "rosquilla", "reparto"].includes(forma)) {
    /* Como se ve: porción completa, etiqueta fuera con su
       porcentaje y leyenda nombre, porcentaje y cifra. */
    const total = grupos.reduce(
      (suma, grupo) => suma + Math.max(0, grupo.valor ||
        grupo.fraccion), 0) || 1;
    const centroX = 340, radioTarta = 145;
    const centroY = alto / 2;
    let angulo = -Math.PI / 2;
    const medios = [];
    grupos.forEach((grupo, indice) => {
      const parte = Math.max(0, grupo.valor || grupo.fraccion) / total;
      const paso = parte * Math.PI * 2;
      medios.push(angulo + paso / 2);
      ctx.fillStyle = colores[indice % colores.length];
      ctx.beginPath();
      if (grupos.length === 1) {
        ctx.arc(centroX, centroY, radioTarta, 0, Math.PI * 2);
      } else {
        ctx.moveTo(centroX, centroY);
        ctx.arc(centroX, centroY, radioTarta, angulo, angulo + paso);
        ctx.closePath();
      }
      ctx.fill();
      angulo += paso;
    });
    if (forma !== "tarta") {
      ctx.fillStyle = "#ffffff";
      ctx.beginPath();
      ctx.arc(centroX, centroY, 72, 0, Math.PI * 2);
      ctx.fill();
    }
    grupos.forEach((grupo, indice) => {
      const porcentaje = grupo.porcentaje ||
        Math.max(0, grupo.valor || grupo.fraccion) / total * 100;
      const textoPct = porcentaje.toLocaleString("es-ES", {
        minimumFractionDigits: 1, maximumFractionDigits: 1 }) + " %";
      const medio = medios[indice];
      const bordeX = centroX + radioTarta * Math.cos(medio);
      const bordeY = centroY + radioTarta * Math.sin(medio);
      const derecha = Math.cos(medio) >= 0;
      const etiquetaX = centroX + (derecha ? 185 : -185);
      ctx.strokeStyle = "#5a6b72";
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(bordeX, bordeY);
      ctx.lineTo(etiquetaX + (derecha ? -8 : 8), bordeY);
      ctx.stroke();
      ctx.fillStyle = "#1c2b33";
      ctx.textAlign = derecha ? "left" : "right";
      /* Etiqueta entera a ambos lados: la letra se ajusta al
         hueco en vez de cortarse contra el borde. */
      let tamEtiqueta = 19;
      ctx.font = "700 " + tamEtiqueta + "px system-ui, sans-serif";
      while (tamEtiqueta > 11 &&
          ctx.measureText(grupo.etiqueta).width > 145) {
        tamEtiqueta -= 1;
        ctx.font = "700 " + tamEtiqueta + "px system-ui, sans-serif";
      }
      ctx.fillText(grupo.etiqueta, etiquetaX, bordeY - 2);
      ctx.font = "19px system-ui, sans-serif";
      ctx.fillText(textoPct, etiquetaX, bordeY + 22);
      const y = 62 + indice * 56;
      ctx.fillStyle = colores[indice % colores.length];
      ctx.fillRect(690, y - 20, 22, 22);
      ctx.fillStyle = "#1c2b33";
      ctx.textAlign = "left";
      ctx.font = "600 20px system-ui, sans-serif";
      ctx.fillText(grupo.etiqueta + " · " + textoPct + " · " +
        grupo.cifra, 726, y, 300);
    });
  } else {
    grupos.forEach((grupo, indice) => {
      const y = 24 + indice * 56;
      ctx.fillStyle = "#1c2b33";
      ctx.textAlign = "left";
      ctx.fillText(grupo.etiqueta, 24, y + 24, 220);
      ctx.fillStyle = "#eef4f4";
      ctx.fillRect(260, y, 400, 26);
      ctx.fillStyle = "#0d5c63";
      ctx.fillRect(260, y, Math.max(6, grupo.fraccion * 400), 26);
      ctx.fillStyle = "#1c2b33";
      ctx.fillText(grupo.cifra, 676, y + 24, 190);
    });
  }
  return lienzo.toDataURL("image/png");
}
function capturarImagenesGraficos(formato) {
  const preparacion = exportacionPanel.preparacion || {};
  const ocultadas = new Set((preparacion.personales &&
    preparacion.personales.ocultadas) || []);
  const incluir = $("exportar-incluir-personales");
  const incluyendo = Boolean(incluir && incluir.checked);
  const oscuro = document.documentElement.dataset.temaEfectivo ===
    "oscuro";
  const imagenes = [];
  for (const grafico of PD.graficos || []) {
    const pieza = piezaPorId(grafico.__piezaId);
    if (!pieza || pieza.tipo !== "grafico") continue;
    if (exportacionPanel.piezaId &&
        pieza.id !== exportacionPanel.piezaId) continue;
    const receta = (pieza.opciones &&
      pieza.opciones.arranque) || {};
    const columnaX = pieza.datos && pieza.datos.columna_x;
    if (!incluyendo && (ocultadas.has(receta.columna) ||
        ocultadas.has(columnaX))) {
      continue;
    }
    try {
      let url = null;
      if (formato === "png" || formato === "html") {
        try {
          url = capturarGraficoEnClaro(grafico);
        } catch (e) {
          /* En claro, la captura de pantalla sigue valiendo;
             en oscuro no: iría ilegible sobre papel y la
             pieza va sin imagen declarada. */
          if (oscuro) throw e;
        }
      }
      if (!url) {
        /* Captura directa acotada: un gráfico a todo ancho
           (~1250 px en PC) a pixelRatio 2 daba un PNG de
           ~2500 px que el servidor rechazaba por tamaño y la
           dispersión salía sin imagen solo en PDF. El ratio
           se acota para no pasar de 1800×1350, como la
           captura en claro de HTML/PNG. */
        const ratio = Math.max(0.5, Math.min(2,
          1800 / Math.max(1, grafico.getWidth() || 600),
          1350 / Math.max(1, grafico.getHeight() || 300)));
        url = grafico.getDataURL({
          type: "png", pixelRatio: ratio,
          backgroundColor: formato !== "pdf" || !oscuro
            ? "#ffffff" : "#122126",
        });
      }
      if (url && url.length <= 3400000) {
        imagenes.push({ pieza_id: pieza.id, png_base64: url });
      }
    } catch (e) { /* sin imagen: cifras exactas declaradas */ }
  }
  if (formato === "html" || formato === "pdf" ||
      formato === "png") {
    for (const pieza of piezas()) {
      if (pieza.tipo !== "grafico") continue;
      if (exportacionPanel.piezaId &&
          pieza.id !== exportacionPanel.piezaId) continue;
      if (imagenes.some((imagen) =>
          imagen.pieza_id === pieza.id)) continue;
      const receta = (pieza.opciones &&
        (pieza.opciones.vista || pieza.opciones.enviado)) || {};
      if (!incluyendo &&
          ocultadas.has(receta.columna_etiqueta)) continue;
      try {
        const url = capturarFormaEnviadaEnClaro(pieza);
        if (url && url.length <= 3400000) {
          imagenes.push({ pieza_id: pieza.id, png_base64: url });
        }
      } catch (e) { /* sin imagen: cifras exactas declaradas */ }
    }
  }
  return imagenes;
}
