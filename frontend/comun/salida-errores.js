"use strict";
function alternarSoloErroresPanel(columnaAviso) {
  if (!estado.panelConsulta) return;
  fijarSoloErroresPanel(!estado.panelConsulta.soloErrores, columnaAviso);
}
$("panel-datos").addEventListener("click", (evento) => {
  if (!evento.target.closest("[data-apartadas-tocar]")) return;
  /* Al tocar las apartadas: detalle de filas con motivo y original
     intacto, conservando seleccion y busqueda; «Todas» vuelve. */
  if (estado.panelEstado === "recogido")
    cambiarEstadoPanel("vistazo", { cargar: false });
  const datos = estado.panelDatos;
  if (datos && datos.totalFilasErrorGeneral > 0) {
    if (estado.panelConsulta && !estado.panelConsulta.soloErrores)
      fijarSoloErroresPanel(true);
    else cargarDatosPanel({ conservarConsulta: true });
    const destino = $("panel-datos-solo-errores");
    if (destino && !destino.closest("[hidden]"))
      destino.focus({ preventScroll: true });
    if (datos.descartadas > 0) {
      anunciar("Viendo solo las filas con errores. Las " +
        numeroAgrupado(datos.descartadas) +
        " apartadas a propósito están con su motivo en «Avisos y " +
        "siguientes pasos» del panel.");
    }
    return;
  }
  /* Descartadas a proposito (duplicadas, filtradas): no son filas
     de error; al tocar se abre su detalle guardado —fila apartada,
     motivo concreto y original intacto—, no solo el aviso general. */
  const extras = document.querySelector("#panel-datos-cuerpo .panel-datos-extras");
  if (extras) {
    extras.open = true;
    estado.panelExtrasAbierto = true;
    const detalle = extras.querySelector("#detalle-apartadas");
    (detalle || extras).scrollIntoView({ block: "center" });
    const resumen = extras.querySelector("summary");
    if (resumen) resumen.focus({ preventScroll: true });
  }
  const primera = datos && (datos.apartadasDescartadas || [])[0];
  anunciar("Filas apartadas a propósito: " +
    (primera
      ? (primera.numero ? "fila " + numeroAgrupado(primera.numero) +
          ", " : "") + primera.motivo
      : ((datos && datos.avisos && datos.avisos[0]) ||
        "mira los avisos del panel")) +
    " Tu original queda intacto en su fuente.");
});
$("panel-datos-todas").addEventListener("click", () =>
  fijarSoloErroresPanel(false));
$("panel-datos-solo-errores").addEventListener("click", () =>
  fijarSoloErroresPanel(true));
$("panel-datos-buscar").addEventListener("input", (evento) => {
  const consulta = estado.panelConsulta;
  if (!consulta) return;
  consulta.buscar = evento.target.value;
  consulta.pagina = 1;
  $("panel-datos-limpiar").hidden = !consulta.buscar;
  clearTimeout(estado.panelTemporizadorBuscar);
  estado.panelTemporizadorBuscar = setTimeout(() => cargarDatosPanel(), 350);
});
$("panel-datos-buscar-form").addEventListener("submit", (evento) => {
  evento.preventDefault();
  clearTimeout(estado.panelTemporizadorBuscar);
  if (estado.panelConsulta) estado.panelConsulta.pagina = 1;
  cargarDatosPanel();
});
$("panel-datos-limpiar").addEventListener("click", () =>
  limpiarBusquedaPanel(true));
$("panel-datos-tamano").addEventListener("change", (evento) => {
  if (!estado.panelConsulta) return;
  estado.panelConsulta.tamano = Number(evento.target.value) || 100;
  estado.panelConsulta.pagina = 1;
  cargarDatosPanel();
});
$("panel-datos-anterior").addEventListener("click", () => {
  const consulta = estado.panelConsulta;
  if (!consulta || consulta.pagina <= 1) return;
  consulta.pagina -= 1;
  cargarDatosPanel();
});
$("panel-datos-siguiente").addEventListener("click", () => {
  const consulta = estado.panelConsulta;
  const paginas = estado.panelDatos ? estado.panelDatos.paginas : 1;
  if (!consulta || consulta.pagina >= paginas) return;
  consulta.pagina += 1;
  cargarDatosPanel();
});
$("panel-datos-ir-form").addEventListener("submit", (evento) => {
  evento.preventDefault();
  const consulta = estado.panelConsulta;
  if (!consulta) return;
  const paginas = estado.panelDatos ? estado.panelDatos.paginas : 1;
  const destino = parseInt($("panel-datos-ir").value, 10);
  if (!Number.isFinite(destino)) return;
  consulta.pagina = Math.min(paginas, Math.max(1, destino));
  $("panel-datos-ir").value = "";
  cargarDatosPanel();
});
$("panel-datos-columna-total").addEventListener("change", (evento) => {
  if (!estado.panelConsulta) return;
  estado.panelConsulta.columnaTotal = evento.target.value;
  cargarDatosPanel();
});

/* Doble clic en la cabecera (o en la barra) alterna vistazo y amplio. */
for (const id of ["panel-datos-cabecera", "panel-datos-barra"]) {
  $(id).addEventListener("dblclick", (evento) => {
    if (evento.target.closest("button,input,select,a,label")) return;
    if (!estado.panelSeleccion) return;
    cambiarEstadoPanel(estado.panelEstado === "amplio" ? "vistazo" : "amplio");
  });
}

/* Arrastrar el borde superior; desde recogido, tirar hacia arriba abre. */
$("panel-datos-asa").addEventListener("pointerdown", (evento) => {
  if (evento.button !== 0) return;
  evento.preventDefault();
  const panel = $("panel-datos");
  const inicioY = evento.clientY;
  const alturaInicial = panel.offsetHeight;
  const estadoInicial = estado.panelEstado;
  panel.style.transition = "none";
  const mover = (e) => {
    const altura = alturaInicial + (inicioY - e.clientY);
    if (estado.panelEstado === "recogido") {
      if (altura > 100 && estado.panelSeleccion) {
        estado.panelEstado = "vistazo";
        panel.className = "panel-datos vistazo";
        pintarPanelDatos();
        panel.style.transition = "none";
      } else return;
    }
    fijarAlturaPanel(altura, false);
  };
  const soltar = () => {
    document.removeEventListener("pointermove", mover);
    document.removeEventListener("pointerup", soltar);
    panel.style.transition = "";
    if (estado.panelEstado === "recogido") return;
    if (panel.offsetHeight < 90) {
      cambiarEstadoPanel("recogido", { cargar: false, enfocar: "ver" });
      return;
    }
    fijarAlturaPanel(panel.offsetHeight, true);
    if (estadoInicial === "recogido") cargarDatosPanel();
  };
  document.addEventListener("pointermove", mover);
  document.addEventListener("pointerup", soltar);
});
$("panel-datos-asa").addEventListener("keydown", (evento) => {
  const paso = evento.shiftKey ? 96 : 24;
  const panel = $("panel-datos");
  if (evento.key === "ArrowUp" || evento.key === "PageUp") {
    evento.preventDefault();
    if (estado.panelEstado === "recogido") {
      if (!estado.panelSeleccion) return;
      cambiarEstadoPanel("vistazo");
      $("panel-datos-asa").focus({ preventScroll: true });
      return;
    }
    fijarAlturaPanel(panel.offsetHeight +
      (evento.key === "PageUp" ? window.innerHeight * 0.1 : paso), true);
  } else if (evento.key === "ArrowDown" || evento.key === "PageDown") {
    evento.preventDefault();
    if (estado.panelEstado === "recogido") return;
    const destino = panel.offsetHeight -
      (evento.key === "PageDown" ? window.innerHeight * 0.1 : paso);
    if (destino < 120) {
      cambiarEstadoPanel("recogido", { cargar: false, enfocar: "ver" });
    } else fijarAlturaPanel(destino, true);
  } else if (evento.key === "Home") {
    evento.preventDefault();
    cambiarEstadoPanel("recogido", { cargar: false, enfocar: "ver" });
  } else if (evento.key === "End") {
    evento.preventDefault();
    if (estado.panelSeleccion) {
      cambiarEstadoPanel("amplio");
      $("panel-datos-asa").focus({ preventScroll: true });
    }
  }
});
window.addEventListener("resize", () => {
  /* Zoom, giro o ventana estrecha pueden cambiar la altura real de
     una tarjeta; los anclajes se miden otra vez. La cabecera también
     puede cambiar de alto: lo pegajoso se recoloca. */
  ajustarAltoCabecera();
  pintarConexiones();
  if ($("panel-datos").hidden) return;
  /* Cruzar estrecho/escritorio cambia tabla por ficha (o al
     reves) y cruzar movil mueve los totales entre cuentas y pie,
     sin perder seleccion ni consulta. */
  const fichaAhora = esFichaPanel();
  const movilAhora = esMovilPanel();
  if (estado.panelDatos &&
      ((estado.panelFicha !== undefined &&
        estado.panelFicha !== fichaAhora) ||
       (estado.panelMovil !== undefined &&
        estado.panelMovil !== movilAhora))) {
    estado.panelFicha = fichaAhora;
    pintarPanelDatos();
    return;
  }
  estado.panelFicha = fichaAhora;
  estado.panelMovil = movilAhora;
  aplicarAlturaPanel();
  aplicarPantallaPropiaPanel(true);
  actualizarPaddingCuerpo();
  actualizarAriaAlturaPanel();
  /* Estrechar o zoom puede crear desborde lateral sin repintar:
     el aviso de mas columnas se recalcula tambien aqui. */
  requestAnimationFrame(actualizarMasColumnasPanel);
});
if (document.fonts && document.fonts.ready)
  document.fonts.ready.then(() => pintarConexiones()).catch(() => {});
if (window.ResizeObserver) {
  new ResizeObserver(() => {
    if (!$("panel-datos").hidden) actualizarPaddingCuerpo();
    actualizarAriaAlturaPanel();
    actualizarMasColumnasPanel();
  }).observe($("panel-datos"));
}

/* Formatos de descarga: icono real de cada formato (conjunto
   vscode-icons, CC BY-SA 4.0; manifiesto en activos), nombre amable manda y la extensión va
   subordinada tras él, pequeña y monoespaciada; cuando el nombre ya es
   la extensión (CSV, JSON, XML, TSV, PDF) no se repite. Parquet, Feather
   y ORC necesitan un extra opcional: si falta, el servidor devuelve un
   error en llano y hay que enseñarlo, así que todas las descargas van
   por fetch (un enlace download se tragaría el error en silencio). */
const FORMATOS_DESCARGA = [
  { id: "xlsx", nombre: "Excel", extension: ".xlsx", icono: "excel",
    comun: true, descripcion: "lo de cada mes" },
  { id: "csv", nombre: "CSV", icono: "csv",
    comun: true, descripcion: "para otro programa" },
  { id: "json", nombre: "JSON", icono: "json",
    comun: true, descripcion: "datos" },
  { id: "ods", nombre: "LibreOffice", extension: ".ods", icono: "ods",
    comun: true, descripcion: "hoja de cálculo" },
  { id: "jsonl", nombre: "JSON por líneas", extension: ".jsonl", icono: "json" },
  { id: "xml", nombre: "XML", icono: "xml" },
  { id: "tsv", nombre: "TSV", icono: "texto" },
  { id: "yaml", nombre: "YAML", extension: ".yaml", icono: "yaml" },
  { id: "html", nombre: "HTML", icono: "html" },
  { id: "sqlite", nombre: "SQLite", extension: ".sqlite", icono: "sqlite" },
  { id: "avro", nombre: "Avro", extension: ".avro", icono: "avro" },
  { id: "parquet", nombre: "Parquet", extension: ".parquet", icono: "parquet" },
  { id: "feather", nombre: "Feather", extension: ".feather", icono: "generico" },
  { id: "orc", nombre: "ORC", extension: ".orc", icono: "generico" },
];
const FORMATO_PDF = { id: "pdf", nombre: "PDF", icono: "pdf" };
function formatoDescarga(id) {
  return FORMATOS_DESCARGA.find((f) => f.id === id) ||
    (id === "pdf" ? FORMATO_PDF : { id, nombre: String(id).toUpperCase() });
}
function etiquetaFormato(formato) {
  return '<span class="icono-formato formato-' + escapar(formato.id) +
    '" aria-hidden="true"><img src="/activos/iconos-formatos/' +
    escapar(formato.icono || "generico") + '.svg" alt="" aria-hidden="true" ' +
    'width="32" height="32"></span><span class="formato-texto"><span>' +
    escapar(formato.nombre) + (formato.extension
    ? ' <span class="extension-formato">' + escapar(formato.extension) +
      "</span>" : "") + "</span>" + (formato.descripcion
    ? "<small>" + escapar(formato.descripcion) + "</small>" : "") +
    "</span>";
}
function nombreFormatoConExtension(formato) {
  return formato.nombre + (formato.extension
    ? " (" + formato.extension + ")" : "");
}
async function descargarArchivo(url, boton, mensajeId, alError) {
  if (boton) boton.disabled = true;
  try {
    const respuesta = await fetch(url);
    if (!respuesta.ok) {
      const datos = await respuesta.json().catch(() => null);
      const texto = datos && (datos.detalle || datos.detail);
      throw new Error(texto && typeof texto === "string" ? texto
        : "No se ha podido descargar el archivo. Inténtalo de nuevo.");
    }
    /* Nombre de archivo tal cual lo manda el servidor. */
    const cabecera = respuesta.headers.get("Content-Disposition") || "";
    const coincidencia = cabecera.match(/filename\*=UTF-8''([^;]+)/) ||
      cabecera.match(/filename="([^"]+)"/);
    const nombre = coincidencia
      ? decodeURIComponent(coincidencia[1])
      : "descarga." + ((boton && boton.dataset.formato) || "csv");
    const enlace = document.createElement("a");
    enlace.href = URL.createObjectURL(await respuesta.blob());
    enlace.download = nombre;
    document.body.appendChild(enlace);
    enlace.click();
    enlace.remove();
    setTimeout(() => URL.revokeObjectURL(enlace.href), 1000);
    return nombre;
  } catch (error) {
    if (alError) alError(error);
    else mensaje(mensajeId, error.message, "fallo");
    return null;
  }
  finally { if (boton) boton.disabled = false; }
}
function conectarDescargas(zona, mensajeId, alDescargar, alError) {
  zona.querySelectorAll("[data-descargar-archivo]").forEach((boton) =>
    boton.addEventListener("click", async () => {
      const nombre = await descargarArchivo(
        boton.dataset.descargarArchivo, boton, mensajeId, alError);
      if (nombre) {
        /* Foco veraz: tras descargar vuelve al formato pulsado, no
           cae a BODY por haberse desactivado mientras bajaba. */
        boton.focus({ preventScroll: true });
        if (alDescargar) alDescargar(nombre, boton);
      }
    }));
}
/* Todo error al exportar
   (formato, foto o base de datos) se ve sin desplazar a mano: se
   anuncia con role=alert, la ventana se desplaza hasta el error,
   el foco va al error y el exito anterior se oculta para que no
   conviva con el fallo como si nada hubiera pasado. Escape sigue
   cerrando solo esa capa y devolviendo el foco al Exportar que la
   abrio (estado.focoExportar no se toca aqui). */
function ocultarExitoExportarAnterior() {
  const exito = $("exito-exportar");
  if (exito) exito.hidden = true;
}
function falloExportarVisible(id, texto) {
  ocultarExitoExportarAnterior();
  mensaje(id, texto, "fallo");
  const caja = $(id);
  if (!caja) return;
  const dialogo = caja.closest("dialog");
  if (dialogo && dialogo.open) {
    const cajaRect = caja.getBoundingClientRect();
    const arribaEnContenido = dialogo.scrollTop + cajaRect.top -
      dialogo.getBoundingClientRect().top;
    /* Si el error cabe desde el principio, la ventana vuelve a su
       inicio y se ven titulo y resumen; si no, se desplaza hasta
       dejar el error arriba del todo de la ventana. */
    dialogo.scrollTop = arribaEnContenido + cajaRect.height <=
      dialogo.clientHeight
      ? 0 : Math.max(0, arribaEnContenido - 16);
  }
  caja.focus({ preventScroll: true });
}
/* Acierto corto al exportar: una frase con su ✓ y los botones
   de seguir. El detalle solo va en aviso o error. */
function mostrarExitoExportar(que) {
  $("exito-exportar-que").textContent = que;
  $("exito-exportar-nota").textContent = "";
  $("exito-exportar").hidden = false;
  anunciar(que);
}
$("exito-cerrar").addEventListener("click", () => {
  $("exito-exportar").hidden = true;
});
$("exito-dejar-listo").addEventListener("click", () => {
  $("exito-exportar-nota").textContent =
    "✓ Listo para el mes que viene.";
});
$("exito-repetir").addEventListener("click", () => mostrarEtapa("llegada"));

/* ---------- 4 · Salida ---------- */
async function cargarSalida() {
  $("exito-exportar").hidden = true;
  try {
    await refrescarProyecto();
    estado.salidas = await api("/api/proyectos/" +
      encodeURIComponent(estado.proyectoId) + "/salidas");
    pintarSalidas();
    comprobarAvisoPermanenteR();
    cargarBanco();
    const elegida = estado.salidas.find((s) => s.nodo_id === estado.salidaElegida) ||
      estado.salidas.find((s) => s.id === estado.salidaElegida) || estado.salidas[0];
    if (elegida) verSalida(elegida, "recogido");
    else {
      if (estado.panelSeleccion && estado.panelSeleccion.tipo === "salida") {
        limpiarSeleccionPanel("salida", estado.panelSeleccion.id);
      }
    }
  } catch (error) { mensaje("mensaje-salida", error.message, "fallo"); }
}
/* Pestañas de salida pegadas al banco. Todas a la
   vista con nombre y estado en palabras y su Exportar presente de
   primeras; la activa, pegada a su línea de detalle con estado,
   cuentas reales, «Ver datos» y Exportar primario. Un solo estado
   activo: estado.salidaElegida manda en detalle, panel recogido,
   descargas, foto y BD. La tabla del banco entra como pieza
   «Elegir tabla» y no es la pestaña activa.
   Con muchas salidas las pestañas se desplazan de lado con flecha
   y progreso honesto; ninguna escondida tras un desplegable y el
   banco no baja.*/
function salidaActivaG51() {
  return estado.salidas.find((s) => s.id === estado.salidaElegida) ||
    estado.salidas.find((s) => s.nodo_id === estado.salidaElegida) ||
    estado.salidas[0] || null;
}
function estadoCortoSalida(salida) {
  const codigo = (salida.estado_datos || {}).codigo || "sin_ejecutar";
  return {
    actual: "✓ al día",
    cambios_sin_ejecutar: "⚠ cambios sin ejecutar",
    sin_ejecutar: "○ sin ejecutar",
    error: "✕ error en la última ejecución",
    ejecutando: "◐ ejecutando…",
    parcial: "◐ parcial",
  }[codigo] || (salida.estado_datos || {}).etiqueta || "○ sin ejecutar";
}
function textoCuentasSalida(salida) {
  const estadoSalida = salida.estado_datos || {};
  const cuentas = salida.cuentas;
  if (!cuentas || estadoSalida.codigo === "sin_ejecutar") {
    return "Sin cuenta todavía: ejecuta en «3 · Trabajo» y aquí " +
      "verás las cuentas reales";
  }
  const salieron = numeroAgrupado(cuentas.salieron) + (cuentas.agrupa
    ? (cuentas.salieron === 1 ? " grupo" : " grupos")
    : (cuentas.salieron === 1 ? " fila" : " filas"));
  const usadas = numeroAgrupado(cuentas.usadas) + (cuentas.agrupa
    ? (cuentas.usadas === 1 ? " agrupada" : " agrupadas")
    : (cuentas.usadas === 1 ? " usada" : " usadas"));
  const apartadas = numeroAgrupado(cuentas.apartadas) +
    (cuentas.apartadas === 1
      ? " apartada con motivo" : " apartadas con motivo");
  return salieron + " · " + usadas + " + " + apartadas;
}
function extrasSalidaActiva(salida) {
  /* Lo que vivía en la tarjeta sigue alcanzable bajo el detalle de
     la activa, sin esconderlo tras un menú: avisos en tono suave,
     esquema cambiado y histórico de fotos en desplegables
     cerrados que no empujan el banco hasta que se abren. */
  return (salida.esquema_cambiado
      ? '<details class="detalle-columnas-salida"><summary>Ver las ' +
        "columnas guardadas y las nuevas</summary>" +
        '<p class="suave">Columnas del resultado guardado (lo que se ' +
        "descarga ahora):</p><p>" + chipsEsquema(salida.esquema_guardado) +
        '</p><p class="suave">Columnas nuevas al ejecutar:</p><p>' +
        chipsEsquema(salida.esquema) + "</p></details>"
      : "") +
    ((salida.historico_fotos || []).length
      ? '<details class="detalle-columnas-salida"><summary>Histórico ' +
        "mes a mes (" + salida.historico_fotos.length +
        (salida.historico_fotos.length === 1 ? " foto" : " fotos") +
        ')</summary><div class="historico-meses">' +
        '<p class="suave">Foto congelada por cierre, sin perder los ' +
        'meses anteriores; cada una se compara con la anterior en ' +
        'importe y en %, con el acumulado de los cierres guardados.</p><ul>' +
        salida.historico_fotos.map((foto) =>
          "<li><strong>" + escapar(foto.fecha || "") + "</strong> · «" +
          escapar(foto.nombre) + "»: " + foto.filas + " filas" +
          (foto.misma_fecha_que_anterior
            ? " (misma fecha que el cierre anterior: corrección de ese " +
              "cierre, no un mes más; la comparación es contra la foto " +
              "que corrige)"
            : "") +
          (foto.diferencia_filas !== null && foto.diferencia_filas !== undefined
            ? " (" + (foto.diferencia_filas > 0 ? "+" : "") +
              foto.diferencia_filas +
              (foto.misma_fecha_que_anterior
                ? " filas frente a la foto que corrige)"
                : " frente al mes anterior)") : "") +
          (foto.totales || []).map((total) =>
            " · «" + escapar(total.columna) + "» suma " +
            Number(total.total).toLocaleString("es-ES") +
            (total.diferencia !== null && total.diferencia !== undefined
              ? " (" + (total.diferencia > 0 ? "+" : "") +
                Number(total.diferencia).toLocaleString("es-ES") +
                (total.diferencia_pct !== null &&
                  total.diferencia_pct !== undefined
                  ? ", " + (total.diferencia_pct > 0 ? "+" : "") +
                    Number(total.diferencia_pct).toLocaleString("es-ES",
                      {maximumFractionDigits: 1}) + " %"
                  : "") + ")"
              : "") +
            (total.acumulado !== null && total.acumulado !== undefined
              ? " · acumulado " +
                Number(total.acumulado).toLocaleString("es-ES")
              : "")).join("") + "</li>").join("") +
        "</ul></div></details>"
      : "") +
    (salida.avisos || []).map((aviso) =>
      '<div class="aviso-salida" role="note"><span class="icono-info" ' +
      'aria-hidden="true">ℹ</span><span>' + escapar(aviso) +
      "</span></div>").join("");
}
function pintarSalidas() {
  const zona = $("lista-salidas");
  /* Si el foco estaba en una pestaña o en un Exportar, vuelve al
     control equivalente tras repintar: nunca cae a BODY. */
  const focoPrevio = zona.contains(document.activeElement)
    ? document.activeElement.dataset.focoSalida : null;
  if (!estado.salidas.length) {
    zona.innerHTML = '<div class="tarjeta hueco-sin-salidas"><div>' +
      "<p><strong>Si todavía no hay ninguna salida</strong></p>" +
      "<p>Conecta una pieza <strong>Salida</strong> en Trabajo y " +
      "ejecuta el flujo.</p></div>" +
      '<button type="button" class="boton secundario" ' +
      'data-ir-trabajo>Ir a Trabajo</button></div>';
    zona.querySelector("[data-ir-trabajo]").addEventListener("click",
      () => mostrarEtapa("trabajo"));
    return;
  }
  const activa = salidaActivaG51();
  const estadoActiva = activa.estado_datos || {};
  zona.innerHTML = '<div class="salidas">' +
    '<div class="salidas-cabecera"><h2>Tus salidas (' +
    estado.salidas.length + ')</h2></div>' +
    '<div class="pestanas-salida-envoltura">' +
    '<button type="button" class="flecha-pestanas" hidden ' +
    'data-desplazar-pestanas="-1" aria-label="Ver las salidas ' +
    'anteriores">‹</button>' +
    '<div class="pestanas-salida" role="group" ' +
    'aria-label="Tus salidas: toca una para hacerla activa">' +
    estado.salidas.map((salida) => {
      const esActiva = salida.id === activa.id;
      const codigo = (salida.estado_datos || {}).codigo || "sin_ejecutar";
      return '<div class="pestana-salida' + (esActiva ? " activa" : "") +
        (estado.panelSeleccion && estado.panelSeleccion.tipo === "salida" &&
          estado.panelSeleccion.id === salida.id
          ? " seleccionada-panel" : "") +
        '" data-salida-pestana="' + escapar(salida.id) + '">' +
        '<button type="button" class="pestana-salida-boton" ' +
        'data-activar-salida="' + escapar(salida.id) + '" ' +
        'data-foco-salida="pestana:' + escapar(salida.id) + '" ' +
        'aria-pressed="' + String(esActiva) + '" title="' +
        escapar(salida.nombre) + '" aria-label="Salida «' +
        escapar(salida.nombre) + "», " +
        escapar(estadoCortoSalida(salida).replace(/^[✓⚠○✕◐] /, "")) +
        (esActiva ? ", activa" : ". Tocar para hacerla activa") + '">' +
        '<span class="pestana-salida-nombre">' +
        escapar(salida.nombre) + "</span>" +
        '<span class="pestana-salida-estado estado-' + escapar(codigo) +
        '">' + escapar(estadoCortoSalida(salida)) +
        (esActiva ? " · activa" : "") + "</span></button>" +
        '<button type="button" class="boton secundario ' +
        'boton-exportar-pestana" data-exportar-salida="' +
        escapar(salida.id) + '" data-foco-salida="exportar:' +
        escapar(salida.id) + '" aria-haspopup="dialog" ' +
        'aria-label="Exportar la salida «' + escapar(salida.nombre) +
        '">Exportar ▾</button>' +
        "</div>";
    }).join("") + "</div>" +
    '<button type="button" class="flecha-pestanas" hidden ' +
    'data-desplazar-pestanas="1" aria-label="Ver las salidas ' +
    'siguientes">›</button></div>' +
    '<div class="progreso-pestanas" hidden aria-hidden="true">' +
    '<div class="progreso-pestanas-relleno"></div></div>' +
    '<div class="detalle-salida-activa" role="region" ' +
    'aria-label="Salida activa: ' + escapar(activa.nombre) + '">' +
    '<p class="detalle-salida-cuentas" role="status">' +
    escapar(estadoActiva.etiqueta || estadoCortoSalida(activa)) +
    (estadoActiva.ejecutado_en
      ? " · " + (estadoActiva.codigo === "actual" ? "" : "resultado del ") +
        escapar(fechaLegible(estadoActiva.ejecutado_en)) : "") +
    " · " + escapar(textoCuentasSalida(activa)) + "</p>" +
    '<div class="detalle-salida-botones">' +
    '<button type="button" class="boton secundario boton-ver-datos" ' +
    'data-ver-salida="' + escapar(activa.id) + '" ' +
    'data-foco-salida="ver:' + escapar(activa.id) + '" ' +
    'aria-label="Ver datos de la salida «' + escapar(activa.nombre) +
    '»"><span aria-hidden="true">👁</span> Ver datos</button>' +
    '<button type="button" class="boton" data-exportar-salida="' +
    escapar(activa.id) + '" data-foco-salida="exportar-detalle:' +
    escapar(activa.id) + '" aria-haspopup="dialog" ' +
    'aria-label="Exportar la salida «' + escapar(activa.nombre) +
    '">Exportar ▾</button></div></div>' +
    '<div class="detalle-salida-extras">' +
    extrasSalidaActiva(activa) + "</div></div>";
  zona.querySelectorAll("[data-activar-salida]").forEach((boton) => {
    boton.addEventListener("click", () => {
      const salida = estado.salidas.find(
        (s) => s.id === boton.dataset.activarSalida);
      if (salida && salida.id !== estado.salidaElegida)
        activarSalidaG51(salida, boton);
    });
    boton.addEventListener("keydown", (evento) => {
      if (!["ArrowRight", "ArrowLeft", "Home", "End"].includes(evento.key))
        return;
      evento.preventDefault();
      const botones = [...zona.querySelectorAll("[data-activar-salida]")];
      const indice = botones.indexOf(boton);
      const destino = evento.key === "Home" ? botones[0]
        : evento.key === "End" ? botones[botones.length - 1]
        : botones[(indice + (evento.key === "ArrowRight" ? 1 : -1) +
            botones.length) % botones.length];
      const salida = estado.salidas.find(
        (s) => s.id === destino.dataset.activarSalida);
      if (salida) activarSalidaG51(salida, destino, true);
    });
  });
  zona.querySelectorAll("[data-ver-salida]").forEach((boton) =>
    boton.addEventListener("click", () => {
      const salida = estado.salidas.find(
        (s) => s.id === boton.dataset.verSalida);
      if (salida) verSalida(salida, "amplio", boton);
    }));
  zona.querySelectorAll("[data-exportar-salida]").forEach((boton) =>
    boton.addEventListener("click", () => {
      const salida = estado.salidas.find(
        (s) => s.id === boton.dataset.exportarSalida);
      if (salida) abrirVentanaExportar(salida, boton);
    }));
  const carril = zona.querySelector(".pestanas-salida");
  zona.querySelectorAll("[data-desplazar-pestanas]").forEach((flecha) =>
    flecha.addEventListener("click", () => {
      carril.scrollBy({ left: Number(flecha.dataset.desplazarPestanas) *
        Math.max(240, carril.clientWidth * 0.8), behavior: "smooth" });
    }));
  carril.addEventListener("scroll", () => actualizarCarrilPestanas(zona),
    { passive: true });
  /* La activa siempre a la vista, sin mover la página ni el banco:
     solo se desplaza el carril de pestañas. */
  /* Flechas/progreso antes de medir: si aparecen despues, el
     carril se estrecha y la activa queda cortada por la flecha. */
  actualizarCarrilPestanas(zona);
  requestAnimationFrame(() => {
    actualizarCarrilPestanas(zona);
    const pestanaActiva = zona.querySelector(".pestana-salida.activa");
    if (pestanaActiva && carril.scrollWidth > carril.clientWidth) {
      const rectCarril = carril.getBoundingClientRect();
      const rectActiva = pestanaActiva.getBoundingClientRect();
      const izquierda = rectActiva.left - rectCarril.left +
        carril.scrollLeft;
      let destino = null;
      if (izquierda < carril.scrollLeft)
        destino = Math.max(0, izquierda - 8);
      else if (izquierda + pestanaActiva.offsetWidth >
          carril.scrollLeft + carril.clientWidth)
        destino = izquierda + pestanaActiva.offsetWidth -
          carril.clientWidth + 8;
      if (destino !== null)
        carril.scrollTo({ left: destino, behavior: "instant" });
    }
    actualizarCarrilPestanas(zona);
  });
  if (focoPrevio) {
    const destino = zona.querySelector(
      '[data-foco-salida="' + CSS.escape(focoPrevio) + '"]');
    if (destino) destino.focus({ preventScroll: true });
  }
  marcarSeleccionadosPanel();
}
function actualizarCarrilPestanas(zona) {
  const carril = zona.querySelector(".pestanas-salida");
  if (!carril) return;
  const desborda = carril.scrollWidth > carril.clientWidth + 1;
  zona.querySelectorAll("[data-desplazar-pestanas]").forEach((flecha) => {
    flecha.hidden = !desborda;
    const paso = Number(flecha.dataset.desplazarPestanas);
    flecha.disabled = !desborda || (paso < 0
      ? carril.scrollLeft <= 1
      : carril.scrollLeft + carril.clientWidth >= carril.scrollWidth - 1);
  });
  const progreso = zona.querySelector(".progreso-pestanas");
  if (progreso) {
    progreso.hidden = !desborda;
    if (desborda) {
      const relleno = progreso.querySelector(".progreso-pestanas-relleno");
      const visible = carril.clientWidth / carril.scrollWidth;
      const avance = carril.scrollLeft /
        Math.max(1, carril.scrollWidth - carril.clientWidth);
      relleno.style.width = (visible * 100) + "%";
      relleno.style.marginLeft = (avance * (1 - visible) * 100) + "%";
    }
  }
}
function activarSalidaG51(salida, focoOrigen, enfocarPestana) {
  /* Cambiar de pestaña hace activa esa salida en todo a la vez sin
     recargar la etapa ni mover el banco: detalle, panel recogido,
     descargas, foto y BD leen estado.salidaElegida; la tabla del banco es la de su pieza «Elegir tabla» y no cambia al tocar pestañas. */
  verSalida(salida, "recogido", focoOrigen);
  pintarSalidas();
  anunciar("Salida activa: «" + salida.nombre + "», " +
    estadoCortoSalida(salida).replace(/^[✓⚠○✕◐] /, "") + ". " +
    textoCuentasSalida(salida) + ".");
  if (enfocarPestana) {
    const boton = $("lista-salidas").querySelector(
      '[data-activar-salida="' + CSS.escape(salida.id) + '"]');
    if (boton) boton.focus({ preventScroll: true });
  }
}
/* Ventana flotante Exportar: se abre desde el Exportar de
   cualquier pestaña o del detalle, dice qué salida es (esa pasa a
   ser la activa, dicho en la ventana), formatos comunes reales
   arriba y demás formatos, foto y BD debajo. Nada se exporta
   hasta elegir; Escape cierra solo esta capa y el foco vuelve al
   Exportar que la abrió. Foto y BD abren su capa encima y al
   cerrarla el foco vuelve a su botón de la ventana. */
const DIALOGOS_EXPORTAR = { archivo: "dialogo-exportar-archivo",
  foto: "dialogo-exportar-foto", bd: "dialogo-exportar-bd" };
function abrirVentanaExportar(salida, botonOrigen) {
  const focoOrigen = botonOrigen && botonOrigen.dataset
    ? botonOrigen.dataset.focoSalida : null;
  activarSalidaG51(salida, botonOrigen);
  const boton = focoOrigen
    ? $("lista-salidas").querySelector(
        '[data-foco-salida="' + CSS.escape(focoOrigen) + '"]')
    : $("lista-salidas").querySelector(
        '[data-exportar-salida="' + CSS.escape(salida.id) + '"]');
  estado.focoExportar = boton || botonOrigen || document.activeElement;
  const dialogo = $(DIALOGOS_EXPORTAR.archivo);
  if (dialogo && !dialogo.open) dialogo.showModal();
}
function abrirExportarSalida(salida, opcion, botonOrigen) {
  /* Foto y BD desde la ventana: la salida ya es la activa; su capa
     va encima y el foco de vuelta es el botón de la ventana. */
  verSalida(salida, "recogido", botonOrigen);
  estado.focoEntregaExportar = botonOrigen || document.activeElement;
  const dialogo = $(DIALOGOS_EXPORTAR[opcion]);
  if (dialogo && !dialogo.open) dialogo.showModal();
}
document.querySelectorAll("[data-exportar-opcion]").forEach((boton) => {
  boton.addEventListener("click", () => {
    const salida = estado.salidas.find(
      (s) => s.id === estado.salidaElegida);
    if (salida) abrirExportarSalida(
      salida, boton.dataset.exportarOpcion, boton);
  });
});
for (const [opcion, idDialogo] of Object.entries(DIALOGOS_EXPORTAR)) {
  const dialogo = $(idDialogo);
  dialogo.querySelectorAll("[data-cerrar-exportar]").forEach((boton) =>
    boton.addEventListener("click", () => dialogo.close()));
  dialogo.addEventListener("click", (evento) => {
    if (clicFueraDeDialogo(dialogo, evento)) dialogo.close();
  });
  dialogo.addEventListener("close", () => {
    /* Escape o Cerrar cierran solo la capa de arriba: foto/BD
       devuelven el foco a su botón de la ventana si sigue abierta;
       la ventana lo devuelve al Exportar que la abrió. */
    const ventanaAbierta = $(DIALOGOS_EXPORTAR.archivo).open;
    const destino = opcion !== "archivo" && ventanaAbierta
      ? estado.focoEntregaExportar : estado.focoExportar;
    if (opcion === "archivo") estado.focoExportar = null;
    else estado.focoEntregaExportar = null;
    if (destino && destino.isConnected) destino.focus();
  });
}
/* ---------- Banco de construcción de resultados ----------
   Paleta de piezas, lienzo con cables centro-lado (misma
   geometría que el lienzo ETL) y panel «Datos que pasan aquí». El
   cálculo vive en el servidor: aquí solo se pinta y se guardan piezas
   y cables; las piezas baratas vuelven recalculadas en vivo y la cara
   (comparar grupos) espera a ejecutar. */
estado.banco = null;
estado.bancoSeleccionada = null;
estado.bancoCableSeleccionado = null;
estado.bancoConectandoDesde = null;
estado.bancoZoom = 1;
estado.bancoInspeccion = null;
estado.bancoInspeccionToken = 0;
estado.bancoProyectoId = null;
estado.bancoPiezaPendiente = null;  // vuelta desde una tarjeta de Informes
estado.bancoEnfoque = true;
estado.bancoListaVisible = false;
estado.bancoFamiliaPaleta = "";  // Grupo abierto arriba
estado.bancoPaletaAbierta = false;
estado.bancoConectandoLista = null;
estado.bancoEsperaOculta = new Set();
estado.bancoSinR = false;  // gris total confirmado
/* Borrador de «Editar pieza»: Cancelar no toca la pieza;
   solo Guardar copia el borrador, como en «Editar paso». */
estado.bancoBorrador = null;
estado.bancoPlantillaCodigoR = null;  // plantilla de «Mi código R» en su editor
estado.bancoFotoFormulario = null;
estado.bancoArrastreMovidoEn = 0;
let bancoGuardadoTemporizador = null;

const bancoPieza = (id) => ((estado.banco && estado.banco.piezas) || [])
  .find((pieza) => pieza.id === id) || null;
const bancoCatalogo = (tipo) => ((estado.banco && estado.banco.catalogo) || [])
  .find((pieza) => pieza.id === tipo) || { entradas: [], salidas: [] };
/* Puertos de una pieza de la mesa: los del catálogo visible o, en
   una guardada que ya no se ofrece (Filtrar, trasladadas), los que
   trae la propia pieza. Conecta como las demás. */
function puertosPiezaBanco(pieza) {
  const catalogo = bancoCatalogo(pieza.tipo);
  return {
    entradas: (catalogo.entradas || []).length
      ? catalogo.entradas : (pieza.entradas || []),
    salidas: (catalogo.salidas || []).length
      ? catalogo.salidas : (pieza.salidas_puertos || []),
  };
}
const bancoUrl = () => "/api/proyectos/" + encodeURIComponent(estado.proyectoId) + "/banco";
/* Sin tu nombre se ve el de la pieza, como promete la ayuda del
   editor: nombre vacio o solo espacios vuelve al titulo de
   catalogo. La «Elegir tabla» conserva el nombre de la salida
   que entra, que alimenta la procedencia de aguas abajo; sin
   salida cargada se llama como su tarjeta. */
function nombreAlAplicarBanco(pieza, nombre) {
  const limpio = String(nombre || "").trim();
  if (limpio) return limpio;
  if (pieza.tipo === "elegir_tabla") {
    const salida = ((estado.banco && estado.banco.salidas) || [])
      .find((item) => item.id === (pieza.parametros || {}).salida_id);
    return salida ? salida.nombre : "Elegir tabla";
  }
  return bancoCatalogo(pieza.tipo).titulo || pieza.titulo || pieza.tipo;
}
/* Ni el anuncio «Conectando desde...» ni
   el panel «Datos que pasan aqui» ensenan estados de otro momento
   o de otro proyecto. */
function limpiarAnuncioConexionBanco() {
  const anuncio = $("anuncio-lista-banco");
  if (anuncio) anuncio.textContent = "";
}
function limpiarPanelBanco() {
  estado.bancoInspeccion = null;
  estado.bancoInspeccionToken += 1;
  const zona = $("banco-inspeccion");
  const tituloPanel = $("banco-panel-titulo");
  if (tituloPanel) tituloPanel.textContent = "Datos que pasan aquí";
  const senal = $("banco-senal-tabla");
  if (senal) senal.hidden = true;
  if (zona) zona.innerHTML =
    '<p class="suave">Pulsa cualquier pieza o cable y ves los datos ' +
    'que pasan por ahí. Si algo no cuadra, te lo decimos aquí mismo.</p>';
}

let catalogoBuscador = null;
async function cargarPreguntasGuiadas() {
  /* Sin lista recogida de preguntas: el catálogo solo alimenta al
     buscador de intención de arriba. */
  try {
    if (!catalogoBuscador) catalogoBuscador = await api("/api/catalogo-buscador");
    pintarPreguntasGuiadas();
    if (estado.banco) pintarSugeridaBanco(estado.banco, []);
  } catch (error) {
    catalogoBuscador = null;
  }
}
function pintarPreguntasGuiadas() {
  if (!catalogoBuscador) return;
  /* Un solo buscador arriba: las preguntas que encajan con lo
     buscado se enseñan junto a él, sin lista recogida aparte. */
  const texto = sinAcentos($("banco-buscador-piezas").value || "").trim();
  const familia = "";
  const destinoPreguntas = texto
    ? destinoBancoPara($("banco-buscador-piezas").value || "")
    : null;
  /* Solo coherente o fuera: con destino, la pregunta debe ser de
     esa pieza y banco y hablar de lo preguntado; sin destino, la
     lista no ensena genericas que no encajan. */
  const preguntas = !texto
    ? catalogoBuscador.preguntas_guiadas.filter((q) =>
        !familia || q.familia === familia)
    : !destinoPreguntas || destinoPreguntas.duda ? []
    : catalogoBuscador.preguntas_guiadas.filter((q) =>
        (!familia || q.familia === familia) &&
        (q.destinos || []).some((d) =>
          d.pieza_id === destinoPreguntas.pieza_id &&
          d.banco === destinoPreguntas.banco) &&
        !preguntaNombraLoNegado(q,
          $("banco-buscador-piezas").value || "") &&
        solapePreguntaConsulta(q,
          $("banco-buscador-piezas").value || "") >= 1);
  if (texto) {
    /* La pregunta exacta primero, luego las que empiezan así. */
    const preguntaExacta = (q) => sinAcentos(q.pregunta).trim() === texto ? 0
      : sinAcentos(q.pregunta).startsWith(texto) ? 1
      : sinAcentos(q.pregunta).includes(texto) ? 2 : 3;
    preguntas.sort((a, b) => preguntaExacta(a) - preguntaExacta(b));
  }
  /* Si la familia del destino es lo negado, la tarjeta de
     la pregunta tampoco la nombra. */
  const familiaOculta = texto && destinoPreguntas &&
    destinoPreguntas.familia === "";
  const htmlPreguntas = preguntas.length ? preguntas.map((q) =>
    '<button type="button" class="boton secundario pregunta-guiada" data-pregunta-guiada="' +
    escapar(q.id) + '"><strong>' + escapar(q.pregunta) + "</strong><br><span>" +
    escapar(q.detalle || "") +
    (familiaOculta ? "" : " · " + escapar(q.familia)) +
    (q.estado === "comodin" ? " · comodín declarado" : "") + "</span></button>").join("")
    : '<p class="suave">Ninguna pregunta encaja con eso. Prueba con otra palabra, por ejemplo «media» o «qué canal vende más».</p>';
  /* Con el buscador vacío no encaja ninguna pregunta: el nodo
     queda vacío en el DOM también al vaciar, como al teclear o
     con Escape. */
  const encajan = $("banco-preguntas-encajan");
  const hayDuda = Boolean(destinoPreguntas &&
    destinoPreguntas.duda);
  if (encajan) encajan.innerHTML =
    texto && !hayDuda ? htmlPreguntas : "";
  const zonaEncajan = $("banco-resultados-preguntas");
  if (zonaEncajan) zonaEncajan.hidden = !texto || hayDuda ||
    destinoPreguntas === undefined;
  document.querySelectorAll(
    "#banco-preguntas-encajan [data-pregunta-guiada]").forEach((boton) =>
    boton.addEventListener("click", async () => {
      try {
        estado.banco = reinsertarBorradoresBanco(
          await apiJson(bancoUrl() + "/desde-pregunta", "POST",
            { pregunta_id: boton.dataset.preguntaGuiada }),
          borradoresBancoLocales());
        pintarBanco();
        if (estado.banco.plantilla_base_id) {
          mensaje("mensaje-banco",
            "Esa pregunta se resuelve con la plantilla general «" +
            estado.banco.plantilla_base_id + "», en Proyectos.", "exito");
        } else {
          mensaje("mensaje-banco",
            "Piezas creadas desde tu pregunta.", "exito");
          if (estado.banco.pieza_creada_id) seleccionarPiezaBanco(estado.banco.pieza_creada_id);
        }
      } catch (error) { mensaje("mensaje-banco", error.message, "fallo"); }
    }));
}
async function cargarBanco() {
  if (!estado.proyectoId) return;
  const proyectoBorrador = estado.bancoProyectoId;
  if (proyectoBorrador && proyectoBorrador !== estado.proyectoId) {
    estado.bancoSeleccionada = null;
    estado.bancoCableSeleccionado = null;
    estado.bancoConectandoDesde = null;
    estado.bancoConectandoLista = null;
    limpiarAnuncioConexionBanco();
    limpiarPanelBanco();
  }
  const borradores = proyectoBorrador === estado.proyectoId
    ? borradoresBancoLocales() : { piezas: [], cables: [] };
  try {
    estado.banco = reinsertarBorradoresBanco(
      await api(bancoUrl()), borradores);
    estado.bancoProyectoId = estado.proyectoId;
    pintarBanco();
    if (typeof pintarEcuacionesSinR === "function") pintarEcuacionesSinR();
    cargarPreguntasGuiadas();
    /* Vuelta pedida desde una tarjeta de Informes: se selecciona su
       pieza en el banco. Nunca es una redirección automática. */
    if (estado.bancoPiezaPendiente && bancoPieza(estado.bancoPiezaPendiente)) {
      const pendiente = estado.bancoPiezaPendiente;
      estado.bancoPiezaPendiente = null;
      seleccionarPiezaBanco(pendiente);
      $("seccion-banco").scrollIntoView({ behavior: "smooth", block: "start" });
      const elemento = $("banco-piezas").querySelector(
        '[data-banco-pieza="' + CSS.escape(String(pendiente)) + '"]');
      if (elemento) elemento.focus();
      return;
    }
    estado.bancoPiezaPendiente = null;
    if (estado.bancoSeleccionada && bancoPieza(estado.bancoSeleccionada)) {
      await inspeccionarBanco({ pieza_id: estado.bancoSeleccionada });
    } else if (estado.bancoCableSeleccionado &&
        (estado.banco.cables || []).some(
          (cable) => cable.id === estado.bancoCableSeleccionado)) {
      await inspeccionarBanco({ cable_id: estado.bancoCableSeleccionado });
    } else {
      estado.bancoSeleccionada = null;
      estado.bancoCableSeleccionado = null;
      limpiarPanelBanco();
    }
  } catch (error) { mensaje("mensaje-banco", error.message, "fallo"); }
}
/* ---------- banco de trabajo de R ----------
   Un solo banco, no uno por salida. Sin bloque fijo de cargar
   tabla: la tabla entra como pieza de la familia «Entrada de la
   mesa» —«Elegir tabla» y la salida de Trabajo que entra— y la
   pestaña activa de arriba no retargeta el banco en silencio.
   Sin R confirmado: gris total neutro e inerte, explicacion en
   llano e «Instalar R» a Ayuda; exportar nunca se bloquea. */
function salidasDelBanco() {
  return (estado.banco && estado.banco.salidas) || [];
}
function salidaDePiezaBanco(pieza) {
  const id = pieza && pieza.parametros ? pieza.parametros.salida_id : null;
  return salidasDelBanco().find((salida) => salida.id === id) || null;
}
function nombreSalidaBanco(pieza) {
  const salida = salidaDePiezaBanco(pieza);
  return salida ? salida.nombre : (pieza.nombre || "sin tabla elegida");
}
function estadoSalidaBanco(pieza) {
  const salida = salidaDePiezaBanco(pieza);
  if (!salida) return "esa salida ya no está arriba";
  return estadoCortoSalida(salida).replace(/^[✓⚠○✕◐] /, "");
}
function entradasBanco() {
  return ((estado.banco && estado.banco.piezas) || [])
    .filter((pieza) => pieza.tipo === "elegir_tabla");
}
/* Añadir la tabla elegida en la paleta: entra guardada como su
   pieza «Elegir tabla», sin tocar las que ya entran ni ningún
   cable. Si ya entra, se dice y no se duplica en silencio. */
async function anadirTablaBanco(salidaId) {
  const salida = salidasDelBanco().find((item) => item.id === salidaId);
  if (!salida || !estado.banco || bancoBloqueadoSinR()) return;
  if (entradasBanco().some(
      (pieza) => pieza.parametros && pieza.parametros.salida_id === salidaId)) {
    mensaje("mensaje-banco",
      "«" + salida.nombre + "» ya entra en el banco con su pieza " +
      "«Elegir tabla».", "exito");
    return;
  }
  const posicion = posicionNuevaPiezaBanco(salida.nombre);
  const pieza = {
    id: nuevoId(), tipo: "elegir_tabla", nombre: salida.nombre,
    parametros: { salida_id: salidaId }, x: posicion.x, y: posicion.y,
  };
  estado.banco.piezas = [...(estado.banco.piezas || []), pieza];
  estado.bancoSeleccionada = pieza.id;
  const guardado = await guardarBanco();
  if (!guardado) return;
  if (estado.bancoEnfoque) recogerPaletaBanco(true);
  mensaje("mensaje-banco",
    "«" + salida.nombre + "» ya entra en el banco como pieza " +
    "«Elegir tabla»: conéctala con un cable a la pieza que la usa.",
    "exito");
  const guardada = bancoPieza(pieza.id);
  if (guardada) {
    encuadrarPiezaBanco(guardada);
    const elemento = $("banco-piezas").querySelector(
      '[data-banco-pieza="' + CSS.escape(String(pieza.id)) + '"]');
    if (elemento) elemento.focus({ preventScroll: true });
  }
}
