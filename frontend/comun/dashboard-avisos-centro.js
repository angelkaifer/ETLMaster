"use strict";
function htmlVigilasCentro(regla) {
  if (regla.corrupta) {
    const confirmando =
      centroAvisos.confirmandoBorrarId === regla.id;
    return "<li><p><strong>" + escapar(regla.estado_texto || "") +
      "</strong>" +
      (regla.ultima_comprobacion_texto
        ? " Última comprobación: " +
          escapar(regla.ultima_comprobacion_texto) + "."
        : " Todavía sin comprobación registrada.") +
      '</p><div class="fila-botones">' +
      (confirmando
        ? "<span>¿Borrar este aviso? Se borra con sus " +
          "episodios; su historia quedará en el histórico " +
          "declarada como de regla borrada. Podrás " +
          "deshacerlo justo después y " +
          "volverá tal cual estaba. Las demás reglas no se " +
          "tocan.</span>" +
          '<button type="button" class="boton peligro" ' +
          'data-centro-borrar-confirmar="' + escapar(regla.id) +
          '">Confirmar borrado</button>' +
          '<button type="button" class="boton secundario" ' +
          'data-centro-borrar-cancelar>Cancelar</button>'
        : '<button type="button" class="boton secundario" ' +
          'data-centro-borrar="' + escapar(regla.id) +
          '">Borrar</button>') + "</div></li>";
  }
  const confirmando = centroAvisos.confirmandoBorrarId === regla.id;
  const comprobacion = regla.ultima_comprobacion;
  return "<li><p>«" + escapar(regla.frase || "") + "»</p>" +
    "<p><strong>" + escapar(regla.estado_texto || "") + "</strong>" +
    (comprobacion && comprobacion.comprobada_en
      ? " Última comprobación: " +
        escapar(momentoMadridLlano(
          Date.parse(comprobacion.comprobada_en))) + "."
      : "") + "</p>" +
    '<div class="fila-botones">' +
    '<button type="button" class="boton secundario" ' +
    'data-centro-editar="' + escapar(regla.id) + '">Editar</button>' +
    '<button type="button" class="boton secundario" ' +
    'data-centro-estado="' + escapar(regla.id) + '">' +
    (regla.estado === "pausada" ? "Reactivar" : "Pausar") +
    "</button>" +
    (confirmando
      ? '<span>¿Borrar este aviso? Se borra con sus ' +
        'episodios (visto o pospuesto y «desde cuándo» ' +
        'incluidos); su historia quedará en el histórico ' +
        'declarada como de regla borrada. Podrás ' +
        'deshacerlo justo después y ' +
        'volverá tal cual estaba. Las demás reglas no se ' +
        'tocan.</span>' +
        '<button type="button" class="boton peligro" ' +
        'data-centro-borrar-confirmar="' + escapar(regla.id) +
        '">Confirmar borrado</button>' +
        '<button type="button" class="boton secundario" ' +
        'data-centro-borrar-cancelar>Cancelar</button>'
      : '<button type="button" class="boton secundario" ' +
        'data-centro-borrar="' + escapar(regla.id) +
        '">Borrar</button>') +
    "</div></li>";
}
function htmlResumenCentro(resumen) {
  /* Tarjeta de resumen B: vive en el centro,
     no flota ni roba el foco; el lector oye día, cuentas y si
     hay algo urgente en su etiqueta. */
  if (!resumen) return "";
  const lista = (items) => "<ul>" + items.map((item) =>
    "<li><strong>" + escapar(item.titulo_corto || "un aviso") +
    "</strong>" +
    (item.desde_cuando
      ? " · desde " + escapar(item.desde_cuando) : "") +
    (item.resuelta_texto
      ? " · resuelto el " + escapar(item.resuelta_texto) : "") +
    (item.bloqueo_texto
      ? "<br>" + escapar(item.bloqueo_texto) : "") +
    "</li>").join("") + "</ul>";
  let html = '<article class="centro-aviso-tarjeta ' +
    'centro-resumen nivel-' + escapar(resumen.nivel || "verde") +
    '" data-centro-resumen="' + escapar(resumen.id) +
    '" aria-label="' + escapar(resumen.lectura_lector || "") +
    '"><div class="centro-aviso-cabecera">' +
    '<span class="centro-aviso-nivel">' +
    escapar(resumen.nada_urgente ? "Nada urgente:"
      : (resumen.urgentes_sin_comprobar &&
         !resumen.hay_urgente_abierto)
        ? "Urgente sin comprobar:" : "Resumen:") +
    "</span> <strong>" + escapar(resumen.titulo) +
    "</strong></div><p>" + escapar(resumen.declaracion || "") +
    "</p>";
  if (resumen.menores.length) {
    html += "<h4>Avisos menores nuevos</h4>" +
      lista(resumen.menores);
  }
  if (resumen.menores_pendientes.length) {
    html += "<h4>Menores pendientes del resumen anterior</h4>" +
      lista(resumen.menores_pendientes);
  }
  if (resumen.fuente_tarde.length) {
    html += "<h4>Fuentes tarde conocidas</h4>" +
      lista(resumen.fuente_tarde);
  }
  if (resumen.resueltos.length) {
    html += "<h4>Resueltos</h4>" + lista(resumen.resueltos);
  }
  if (resumen.no_evaluables.length) {
    html += "<h4>No se ha podido comprobar</h4><ul>" +
      resumen.no_evaluables.map((fila) => "<li>" +
        escapar(fila.frase || "un aviso") + " — " +
        escapar(fila.motivo || "") +
        (fila.ultima_comprobacion_texto
          ? " Última comprobación: " +
            escapar(fila.ultima_comprobacion_texto) + "." : "") +
        "</li>").join("") + "</ul>";
  }
  if (resumen.urgentes.length) {
    html += "<h4>Urgentes, declarados aparte</h4>" +
      lista(resumen.urgentes);
  }
  html += resumen.visto
    ? "<p><strong>Resumen visto el " +
      escapar(resumen.visto_texto || "") +
      ": no vuelve al aviso de la barra por comprobar lo " +
      "mismo.</strong></p>"
    : '<div class="fila-botones"><button type="button" ' +
      'class="boton secundario" data-centro-resumen-visto="' +
      escapar(resumen.id) +
      '">Marcar resumen como visto</button></div>';
  return html + "</article>";
}
function htmlSilencioCentro(datos) {
  /* Silencio del proyecto editable desde el centro con la
     misma verdad que el editor. */
  const silencio = datos.silencio;
  return "<h3>Silencio y resumen</h3><p>" +
    escapar(datos.silencio_declarado || "") + "</p>" +
    (datos.silencio_aviso
      ? '<p class="aviso-campo-error">' +
        escapar(datos.silencio_aviso) + "</p>" : "") +
    '<div class="aviso-fila"><label><input type="checkbox" ' +
    'id="centro-sin-silencio"' + (silencio ? "" : " checked") +
    "> Sin silencio</label>" +
    '<label>Silencio de <input type="time" ' +
    'id="centro-silencio-desde" value="' +
    escapar((silencio || {}).desde || "22:00") + '"' +
    (silencio ? "" : " disabled") + "></label>" +
    '<label>a <input type="time" id="centro-silencio-hasta" ' +
    'value="' + escapar((silencio || {}).hasta || "08:00") +
    '"' + (silencio ? "" : " disabled") + "></label>" +
    '<button type="button" class="boton secundario" ' +
    'id="centro-guardar-silencio">Guardar silencio</button></div>' +
    '<p class="aviso-campo-error" id="centro-silencio-error"></p>';
}
function htmlHistoricoCentro() {
  /* Histórico y registro: filtros llanos con nombre,
     lista recorrible con teclado y lector que oye episodio,
     fechas y estado. El cliente solo presenta lo que el
     servidor declara; al listar se purga lo caducado. */
  const datos = centroAvisos.datos || {};
  const resumen = datos.historico || {};
  const cuentas = resumen.cuentas || {};
  const filtros = [
    ["todos", "Todos"], ["abiertos", "Abiertos"],
    ["resueltos", "Resueltos"], ["fuente", "De fuente"],
  ];
  let html = '<section class="centro-historico" ' +
    'aria-labelledby="centro-historico-titulo">' +
    '<h3 id="centro-historico-titulo">Histórico y registro</h3>' +
    "<p>Qué avisó, cuándo, con qué cifra y umbral, cuándo se " +
    "vio, se pospuso, se ajustó y cuándo se resolvió. " +
    escapar(resumen.retencion_declaracion || "") + "</p>" +
    '<div class="fila-botones" role="group" ' +
    'aria-label="Filtrar el histórico de avisos">' +
    filtros.map(([clave, texto]) =>
      '<button type="button" class="boton secundario" ' +
      'data-centro-historico-filtro="' + clave + '" ' +
      'aria-pressed="' +
      (centroAvisos.historicoFiltro === clave
        ? "true" : "false") + '">' + texto +
      (clave === "abiertos" && cuentas.abiertos !== undefined
        ? " (" + cuentas.abiertos + ")" : "") +
      (clave === "resueltos" && cuentas.resueltos !== undefined
        ? " (" + cuentas.resueltos + ")" : "") +
      (clave === "fuente" && cuentas.fuente !== undefined
        ? " (" + cuentas.fuente + ")" : "") +
      "</button>").join("") + "</div>" +
    '<div data-centro-historico-cuerpo>' +
    (centroAvisos.historicoDatos
      ? htmlHistoricoDatos(centroAvisos.historicoDatos)
      : "<p>Cargando el histórico…</p>") +
    "</div></section>";
  return html;
}
function htmlHistoricoDatos(historico) {
  let html = "<p>" + escapar(historico.declaracion || "") +
    "</p><p>" + escapar(historico.orden_declarado || "") +
    "</p><p>" +
    escapar((historico.retencion || {}).declaracion || "") +
    " " + escapar(((historico.retencion || {}).purga || {})
      .declaracion || "") + "</p><p>" +
    escapar((historico.limite || {}).declaracion || "") +
    " " + escapar((historico.limite || {})
      .reglas_declaracion || "") + "</p>";
  if (historico.vacio && historico.vacio.es_vacio) {
    html += '<div class="centro-aviso-vacia"><p>' +
      escapar(historico.vacio.declaracion || "") + "</p></div>";
  } else if (!historico.episodios.length) {
    html += "<p>" +
      escapar((historico.vacio || {}).declaracion ||
        "Sin episodios en este filtro.") + "</p>";
  } else {
    html += '<ul class="centro-historico-lista">' +
      historico.episodios.map((episodio) =>
        '<li class="centro-historico-episodio" tabindex="0" ' +
        'aria-label="' + escapar(episodio.lectura_lector || "") +
        '"><p><strong>' + escapar(episodio.estado_texto) +
        ":</strong> «" +
        escapar(episodio.frase_entonces || "un aviso vigilado") +
        "»</p><p>" +
        (episodio.cifra_texto
          ? "Valía " + escapar(episodio.cifra_texto) +
            (episodio.umbral_texto
              ? " (avisaba al pasar de " +
                escapar(episodio.umbral_texto) + ")" : "") +
            (episodio.periodo
              ? " en " + escapar(episodio.periodo) : "") + ". "
          : "") +
        (episodio.recorte_texto
          ? "Recorte: " + escapar(episodio.recorte_texto) + ". "
          : "") +
        "Abierto el " + escapar(episodio.abierta_texto || "") +
        (episodio.desde_cuando
          ? ", desde " + escapar(episodio.desde_cuando) : "") +
        (episodio.resuelta_texto
          ? ". Resuelto el " + escapar(episodio.resuelta_texto)
          : episodio.ultima_comprobacion_texto
            ? ". Última comprobación: " +
              escapar(episodio.ultima_comprobacion_texto)
            : "") + ".</p>" +
        (episodio.visto_texto
          ? "<p>Visto el " + escapar(episodio.visto_texto) +
            ".</p>" : "") +
        (episodio.pospuesto_texto
          ? "<p>Pospuesto hasta el " +
            escapar(episodio.pospuesto_texto) + ".</p>" : "") +
        (episodio.antiguedad_texto
          ? "<p>" + escapar(episodio.antiguedad_texto) +
            "</p>" : "") +
        "<p>" + escapar(episodio.conserva_hasta_texto || "") +
        "</p></li>").join("") + "</ul>";
  }
  if (historico.resumenes && historico.resumenes.length) {
    html += "<h4>Resúmenes diarios guardados</h4>" +
      '<ul class="centro-historico-lista">' +
      historico.resumenes.map((resumen) =>
        '<li tabindex="0" aria-label="' +
        escapar(resumen.lectura_lector || "") +
        '"><p><strong>' + escapar(resumen.titulo) +
        "</strong> · compuesto el " +
        escapar(resumen.compuesto_texto || "") + "</p><p>" +
        escapar(resumen.declaracion || "") + "</p>" +
        (resumen.visto_texto
          ? "<p>Visto el " + escapar(resumen.visto_texto) +
            ".</p>" : "") + "</li>").join("") + "</ul>";
  }
  if (historico.eventos && historico.eventos.length) {
    html += "<h4>Registro de hechos</h4>" +
      '<ul class="centro-historico-lista">' +
      historico.eventos.map((evento) =>
        '<li tabindex="0" aria-label="' +
        escapar(evento.lectura_lector || "") + '"><p>' +
        escapar(evento.fecha_texto || "") + " · " +
        escapar(evento.quien || "") +
        (evento.regla_borrada
          ? " · de regla borrada" : "") + "</p><p>" +
        escapar(evento.texto || "") + "</p></li>").join("") +
      "</ul>";
  }
  return html;
}
async function cargarHistoricoCentro() {
  const zona = document.querySelector(
    "[data-centro-historico-cuerpo]");
  if (!zona || !estado.proyectoId) return;
  const proyectoId = estado.proyectoId;
  const filtro = centroAvisos.historicoFiltro || "todos";
  try {
    const datos = await api(rutaAvisos(
      "/historico?filtro=" + encodeURIComponent(filtro)));
    if (estado.proyectoId !== proyectoId ||
        centroAvisos.historicoFiltro !== filtro) return;
    centroAvisos.historicoDatos = datos;
    const zonaViva = document.querySelector(
      "[data-centro-historico-cuerpo]");
    if (zonaViva) zonaViva.innerHTML = htmlHistoricoDatos(datos);
  } catch (error) {
    const zonaViva = document.querySelector(
      "[data-centro-historico-cuerpo]");
    if (zonaViva) {
      zonaViva.innerHTML = "<p>" + escapar(error.message ||
        "No se ha podido cargar el histórico: el resto del " +
        "centro sigue vivo.") + "</p>";
    }
  }
}
function pintarCentroAvisos() {
  const cuerpo = $("centro-avisos-cuerpo");
  const datos = centroAvisos.datos;
  if (!cuerpo || !datos) return;
  const alertables = piezas().filter(esAlertableAviso);
  let html = "<p>Un aviso por problema, no por cada " +
    "comprobación. Lo menor va agrupado en el resumen diario, " +
    "sin gotear al aviso de la barra; lo urgente se ve al " +
    "momento, también en hora de silencio.</p>" +
    "<p>" + escapar(datos.declaracion || "") + "</p>" +
    htmlResumenCentro(datos.resumen);
  if (datos.tarjetas.length) {
    html += datos.tarjetas.map(htmlTarjetaCentro).join("");
  } else {
    html += '<div class="centro-aviso-vacia"><p>' +
      escapar(datos.vacio.declaracion || "") + "</p></div>";
  }
  for (const fila of datos.no_evaluables || []) {
    html += '<article class="centro-aviso-tarjeta nivel-ambar">' +
      '<div class="centro-aviso-cabecera">' +
      '<span class="centro-aviso-nivel">No se ha podido ' +
      "comprobar:</span> <strong>" +
      escapar(fila.frase || "un aviso") + "</strong></div>" +
      "<p>" + escapar(fila.motivo || "") + "</p>" +
      "<p>" + escapar(fila.declaracion || "") +
      (fila.ultima_comprobacion_texto
        ? " Última comprobación: " +
          escapar(fila.ultima_comprobacion_texto) + "."
        : "") + "</p>" +
      '<div class="fila-botones">' +
      '<button type="button" class="boton secundario" ' +
      'data-centro-editar="' + escapar(fila.regla_id) +
      '">Editar aviso</button></div></article>';
  }
  if (datos.avisos_que_vigilas.length) {
    html += htmlSilencioCentro(datos);
  }
  html += "<h3>Avisos que vigilas</h3>";
  /* «Deshacer borrado» vive en el pie, junto a la caja de
     resultado que lo promete: en el cuerpo quedaba
     fuera de vista tras las tarjetas al borrar desde abajo.
     Solo se enseña con token de este proyecto: en otro no se
     ofrece deshacer un borrado ajeno. */
  const botonDeshacerBorrado = $("centro-deshacer-borrado");
  if (botonDeshacerBorrado) {
    botonDeshacerBorrado.hidden = !(
      centroAvisos.deshacerToken &&
      centroAvisos.deshacerProyectoId === estado.proyectoId);
  }
  if (datos.avisos_que_vigilas.length) {
    html += '<ul class="aviso-reglas">' +
      datos.avisos_que_vigilas.map(htmlVigilasCentro).join("") +
      "</ul>";
  } else {
    html += "<p>Todavía no vigilas ninguna cifra en este " +
      "proyecto.</p>";
  }
  html += htmlHistoricoCentro();
  html += "<h3>Nuevo aviso</h3>";
  if (alertables.length) {
    html += '<p><button type="button" class="boton" ' +
      'id="centro-nuevo-aviso">+ Nuevo aviso desde un indicador</button></p>' +
      '<div id="centro-elegir-indicador" hidden>' +
      "<p>Elige la cifra que quieres vigilar:</p>" +
      '<div class="fila-botones">' + alertables.map((pieza) =>
        '<button type="button" class="boton secundario" ' +
        'data-centro-desde="' + escapar(pieza.id) + '">' +
        escapar(pieza.titulo) + "</button>").join("") +
      "</div></div>";
  } else {
    /* Sin cifras alertables se declara qué falta:
       un panel en blanco o solo con gráfico, tabla o salud no
       tiene indicador que vigilar; no se finge un botón. */
    html += "<p>Este panel no tiene ninguna cifra que pueda " +
      "avisar todavía: falta un indicador (una cifra de una " +
      "salida, como una media o un total). Añade uno al panel " +
      "desde «Editar panel» o componiendo en «Calcular», y crea " +
      "el aviso desde él con «Avisarme cuando…». Gráficos, " +
      "tablas y la pieza de salud no avisan en esta versión, y " +
      "no se finge un aviso sin cifra.</p>";
  }
  cuerpo.innerHTML = html;
  enlazarAccionesCentro();
  cargarHistoricoCentro();
}
function resultadoCentro(texto) {
  const caja = $("centro-avisos-resultado");
  if (caja) {
    caja.textContent = texto || "";
    caja.hidden = !texto;
  }
  if (texto) anunciar(texto);
}
function errorCentro(texto) {
  const caja = $("centro-avisos-error");
  if (caja) {
    caja.textContent = texto || "";
    caja.hidden = !texto;
  }
  if (texto) anunciar(texto);
}
async function refrescarCentroAvisos() {
  const datos = await api(rutaAvisos("/centro"));
  centroAvisos.datos = datos;
  centroAvisos.cuentaAnunciada =
    datos.chip.cuenta_anunciable !== undefined
      ? datos.chip.cuenta_anunciable : datos.chip.cuenta;
  pintarChipAvisos(datos.chip);
  pintarCentroAvisos();
  return datos;
}
async function accionEpisodioCentro(ruta, cuerpoDatos) {
  errorCentro("");
  try {
    const respuesta = await apiJson(ruta, "POST", cuerpoDatos || {});
    await refrescarCentroAvisos();
    resultadoCentro(respuesta.declaracion || "Hecho.");
    return respuesta;
  } catch (error) {
    errorCentro(error.message ||
      "No se ha podido hacer: el aviso sigue como estaba.");
    return null;
  }
}
async function abrirCentroAvisos(boton) {
  const dialogo = $("dialogo-centro-avisos");
  if (!dialogo || !estado.proyectoId) return;
  cerrarMenus();
  centroAvisos.focoPrevio = boton || $("dashboard-avisos-chip");
  centroAvisos.confirmandoBorrarId = null;
  errorCentro("");
  resultadoCentro("");
  $("centro-avisos-cuerpo").innerHTML =
    "<p>Comprobando tus avisos con los datos guardados…</p>";
  if (!dialogo.open) dialogo.showModal();
  $("centro-avisos-titulo").focus({ preventScroll: true });
  try {
    /* Momento perezoso declarado: al abrir el centro se
       comprueba con el resultado guardado, sin ejecutar ni
       recargar nada y sin fechar atrás. */
    await apiJson(rutaAvisos("/evaluar"), "POST", {});
    const datos = await refrescarCentroAvisos();
    anunciar("Centro de avisos: " + datos.chip.texto + ". " +
      datos.tarjetas.length +
      (datos.tarjetas.length === 1
        ? " aviso abierto. " : " avisos abiertos. ") +
      (datos.resumen ? datos.resumen.lectura_lector : ""));
  } catch (error) {
    errorCentro(error.message ||
      "No se ha podido abrir el centro de avisos.");
    try { await refrescarCentroAvisos(); } catch (e) { /* declarado */ }
  }
}
async function abrirEditorDesdeReglaCentro(reglaId, boton) {
  /* Ajustar/editar reutiliza el editor A con la frase actual
el recorte fijo de la regla manda, no el que se
     esté mirando ahora en el panel, y el origen guardado no se
     reescribe por ajustar desde el centro. */
  const payload = ((centroAvisos.datos || {}).avisos_que_vigilas || [])
    .find((r) => r.id === reglaId);
  if (!payload || payload.corrupta) return;
  const regla = payload.regla;
  const dialogo = $("dialogo-aviso-editor");
  if (!dialogo) return;
  editorAviso.focoPrevio = boton || document.activeElement;
  editorAviso.desdeCentro = true;
  editorAviso.origenPanelId = regla.panel_id || null;
  editorAviso.origenPiezaId = regla.pieza_id || null;
  const piezaViva = regla.pieza_id
    ? piezaPorId(regla.pieza_id) : null;
  editorAviso.pieza = piezaViva || {
    id: regla.pieza_id || ("aviso-" + reglaId),
    titulo: regla.titulo_cifra || "la cifra vigilada",
  };
  editorAviso.receta = regla.receta ? { ...regla.receta } : null;
  editorAviso.salidaId = regla.salida_id;
  editorAviso.recorte = JSON.parse(JSON.stringify(
    regla.recorte || { filtros: [] }));
  editorAviso.cruceNoRecorta = false;
  editorAviso.tituloCifra = regla.titulo_cifra || null;
  editorAviso.editandoId = null;
  editorAviso.estadoEditando = null;
  editorAviso.deshacerToken = null;
  editorAviso.confirmandoBorrarId = null;
  editorAviso.propuestaAplicada = false;
  editorAviso.propuestaValores = {};
  const resultado = $("aviso-editor-resultado");
  resultado.hidden = true;
  resultado.textContent = "";
  limpiarErroresEditorAviso();
  const guardar = $("aviso-editor-guardar");
  guardar.hidden = false;
  guardar.textContent = "Guardar cambios";
  $("aviso-editor-titulo").textContent = "Ajustar aviso";
  editorAviso.contexto = null;
  $("aviso-editor-cuerpo").innerHTML = htmlEditorAviso();
  enlazarCamposEditorAviso();
  if (!dialogo.open) dialogo.showModal();
  $("aviso-editor-titulo").focus({ preventScroll: true });
  try {
    await refrescarContextoEditorAviso();
    if (!editorAviso.contexto.reglas_de_esta_cifra
        .some((r) => r.id === reglaId)) {
      editorAviso.contexto.reglas_de_esta_cifra = [
        payload, ...editorAviso.contexto.reglas_de_esta_cifra];
    }
    $("aviso-editor-cuerpo").innerHTML = htmlEditorAviso();
    enlazarCamposEditorAviso();
    pintarReglasEditorAviso();
    cargarReglaEnEditorAviso(reglaId);
  } catch (error) {
    errorEditorAviso(error.message ||
      "No se ha podido preparar el editor de este aviso.");
  }
}
function aplicarRecorteAvisoEnPanel(datos) {
  /* Reaplica el recorte fijo sobre la interacción del panel
     de origen (o el actual si ya no está), declarado y sin
     guardar: deshacer devuelve la vista anterior tal cual. */
  const paneles = (estado.dashboard && estado.dashboard.paneles) || [];
  let panelDestino = datos.panel_id
    ? paneles.find((p) => p.id === datos.panel_id) : null;
  const declaraciones = [];
  if (datos.panel_id && !panelDestino) {
    declaraciones.push("El panel de origen ya no está: se " +
      "reaplica el recorte en el panel que estás mirando.");
  }
  if (panelDestino && PD.panel && panelDestino.id !== PD.panel.id) {
    if (PD.editando) {
      declaraciones.push("Estás editando otro panel: se " +
        "reaplica el recorte en este, sin salir de la edición.");
      panelDestino = null;
    } else {
      PD.panel = JSON.parse(JSON.stringify(panelDestino));
      PD.historial = []; PD.rehacer = [];
      PD.seleccionada = null;
      pintarTodo();
      declaraciones.push("Has saltado al panel de origen del aviso.");
    }
  }
  if (!PD.panel) return false;
  centroAvisos.vistaAnterior = {
    panelId: PD.panel.id,
    filtros: JSON.parse(JSON.stringify(definicion().filtros || [])),
    arranque: JSON.parse(JSON.stringify(
      definicion().arranque || null)),
  };
  const def = definicion();
  def.filtros = def.filtros || [];
  def.arranque = def.arranque || {};
  def.arranque.interaccion = def.arranque.interaccion || {};
  const afectadas = afectadasArranque(null);
  /* La vista del aviso es exactamente su recorte fijo y su
     periodo, nada más: todo filtro previo que no
     sea del recorte —rango, categoría de otra columna, periodo
     si el aviso es total, cruce, comparación o periodo exacto
     de un salto anterior— se retira mientras se mira el aviso
     y se declara en la banda; si no, sigue recortando en
     silencio y la cifra vista no cuadra con la tarjeta.
     Deshacer devuelve la vista anterior tal cual. No se
     repiten los valores de categoría elegidos («2 elegidas»):
     podrían ser personales. */
  const retirados = [];
  const enRecorte = new Set((datos.recorte.filtros || []).map(
    (f) => (f.valores ? "filtro_categoria" : "filtro_rango") +
      ":" + f.columna));
  for (const filtroPrevio of def.filtros) {
    const recetaPrevia = recetaPieza(filtroPrevio);
    if (enRecorte.has(
        recetaPrevia.rol + ":" + recetaPrevia.columna)) continue;
    const datosPrevios = filtroPrevio.datos || {};
    const nombrePrevio = filtroPrevio.titulo ||
      nombreLegible(recetaPrevia.columna || "");
    if (recetaPrevia.rol === "filtro_categoria" &&
        Array.isArray(datosPrevios.seleccion) &&
        datosPrevios.seleccion.length) {
      retirados.push(nombrePrevio + " (" +
        datosPrevios.seleccion.length +
        (datosPrevios.seleccion.length === 1
          ? " elegida" : " elegidas") + ")");
      datosPrevios.seleccion = [];
      delete datosPrevios.excluir;
    } else if (recetaPrevia.rol === "filtro_rango" &&
        datosPrevios.seleccion &&
        (datosPrevios.seleccion.desde != null ||
         datosPrevios.seleccion.hasta != null)) {
      const desdePrevio = datosPrevios.seleccion.desde;
      const hastaPrevio = datosPrevios.seleccion.hasta;
      retirados.push(nombrePrevio + " (" +
        (desdePrevio != null ? "desde " + desdePrevio : "") +
        (desdePrevio != null && hastaPrevio != null
          ? " y " : "") +
        (hastaPrevio != null ? "hasta " + hastaPrevio : "") +
        ")");
      datosPrevios.seleccion = { desde: null, hasta: null };
    } else if (recetaPrevia.rol === "filtro_periodo" &&
        datosPrevios.seleccion &&
        datosPrevios.seleccion !== "todo" &&
        (datos.periodo_exacto ||
         datos.granularidad === "total")) {
      if (datos.granularidad === "total") {
        retirados.push(nombrePrevio +
          " (el periodo que tenías puesto; la cifra del " +
          "aviso es el total)");
      }
      datosPrevios.seleccion = "todo";
    }
  }
  const interaccion = def.arranque.interaccion;
  const cruceRecorte = datos.recorte.cruce;
  if (interaccion.cruce &&
      (!cruceRecorte || cruceRecorte.personal_oculto ||
       interaccion.cruce.columna !== cruceRecorte.columna ||
       JSON.stringify(interaccion.cruce.valores || []) !==
         JSON.stringify(cruceRecorte.valores || []))) {
    retirados.push("el cruce que tenías puesto (" +
      nombreLegible(interaccion.cruce.columna) + ")");
  }
  if (interaccion.comparacion) {
    retirados.push("la comparación que tenías puesta");
    delete interaccion.comparacion;
  }
  if (interaccion.periodo_exacto && !datos.periodo_exacto) {
    retirados.push("el periodo exacto de un aviso anterior");
  }
  if (!datos.periodo_exacto) delete interaccion.periodo_exacto;
  if (interaccion.aviso_recorte &&
      interaccion.aviso_recorte.episodio_id !== datos.episodio_id) {
    retirados.push("el recorte personal de un aviso anterior");
  }
  if (retirados.length) {
    declaraciones.push("Para que la cifra vista sea la de la " +
      "tarjeta, se ha retirado mientras miras el aviso: " +
      retirados.join("; ") +
      ". Deshacer devuelve tu vista anterior tal cual.");
  }
  let hayPersonal = false;
  const ponerFiltro = (filtro) => {
    if (filtro.personal_oculto) {
      /* El valor personal no viaja ni se guarda:
         en la definición solo queda la referencia al episodio
         y el servidor resuelve el recorte por dentro. La barra
         no enseña selección alguna de esa columna. */
      hayPersonal = true;
      const piezaPrevia = def.filtros.find((f) => {
        const receta = recetaPieza(f);
        return receta.rol === "filtro_categoria" &&
          receta.columna === filtro.columna;
      });
      if (piezaPrevia) {
        piezaPrevia.datos = {
          ...piezaPrevia.datos, seleccion: [] };
        delete piezaPrevia.datos.excluir;
      }
      return;
    }
    const rol = filtro.valores ? "filtro_categoria" : "filtro_rango";
    let piezaFiltro = def.filtros.find((f) => {
      const receta = recetaPieza(f);
      return receta.rol === rol &&
        receta.columna === filtro.columna;
    });
    if (!piezaFiltro) {
      piezaFiltro = {
        id: "aviso-filtro-" + filtro.columna,
        tipo: "filtro",
        titulo: nombreLegible(filtro.columna),
        posicion: { x: 0, y: 0, ancho: 3, alto: 2 },
        bloqueada: false, informe_id: null,
        datos: {}, opciones: { arranque: {
          rol, salida_id: datos.salida_id,
          columna: filtro.columna } },
      };
      def.filtros.push(piezaFiltro);
    }
    if (filtro.valores) {
      /* El catálogo de opciones del filtro que ya tenía el
         panel no se pisa con solo las elegidas: la barra sigue
         enseñando todas y se añaden las que falten. «Excluir»
         solo viaja si es «el resto»: ponerlo a false degradaba
         el filtro en el servidor y el recorte no recortaba
         aunque la banda lo prometía. */
      const opciones = [...(piezaFiltro.datos.opciones || [])];
      for (const valor of filtro.valores) {
        if (!opciones.some((o) =>
            String(o.valor) === String(valor))) {
          opciones.push({ valor, etiqueta: String(valor) });
        }
      }
      piezaFiltro.datos = {
        ...piezaFiltro.datos,
        avisos: piezaFiltro.datos.avisos || [],
        tipo_filtro: "categoria",
        seleccion: [...filtro.valores],
        opciones, limites: null, afectadas,
      };
      if (filtro.excluir) piezaFiltro.datos.excluir = true;
      else delete piezaFiltro.datos.excluir;
    } else {
      const desde = filtro.desde ?? null;
      const hasta = filtro.hasta ?? null;
      const limitesPrevios = piezaFiltro.datos.limites || {};
      piezaFiltro.datos = {
        ...piezaFiltro.datos,
        avisos: piezaFiltro.datos.avisos || [],
        tipo_filtro: "rango",
        seleccion: { desde, hasta },
        opciones: [],
        limites: {
          minimo: limitesPrevios.minimo ?? desde ?? hasta,
          maximo: limitesPrevios.maximo ?? hasta ?? desde,
          paso: limitesPrevios.paso ?? null },
        afectadas,
      };
      piezaFiltro.datos.constante =
        piezaFiltro.datos.limites.minimo ===
          piezaFiltro.datos.limites.maximo &&
        Boolean(limitesPrevios.minimo !== undefined &&
          limitesPrevios.minimo === limitesPrevios.maximo);
      if (piezaFiltro.datos.constante !==
          (piezaFiltro.datos.limites.minimo ===
           piezaFiltro.datos.limites.maximo)) {
        /* Sin límites previos conocidos, los de la selección
           no declaran constante: se ensancha el informativo
           para que el filtro se enseñe como rango. */
        piezaFiltro.datos.limites.maximo =
          Number(piezaFiltro.datos.limites.maximo) + 1;
      }
      delete piezaFiltro.datos.excluir;
    }
  };
  for (const filtro of datos.recorte.filtros || []) {
    ponerFiltro(filtro);
  }
  const cruce = datos.recorte.cruce;
  if (cruce && cruce.personal_oculto) {
    /* Cruce personal: como el filtro personal, solo la
       referencia al episodio; el valor no viaja. */
    hayPersonal = true;
    delete def.arranque.interaccion.cruce;
  } else if (cruce) {
    def.arranque.interaccion.cruce = {
      columna: cruce.columna,
      valor: cruce.valores[0],
      valores: [...cruce.valores],
      ...(cruce.excluir ? { excluir: true } : {}),
      ...(cruce.pieza_id ? { pieza_id: cruce.pieza_id } : {}),
      etiqueta: cruce.valores.map(String).join(", "),
    };
  } else {
    delete def.arranque.interaccion.cruce;
  }
  if (hayPersonal) {
    def.arranque.interaccion.aviso_recorte = {
      episodio_id: datos.episodio_id };
  } else {
    delete def.arranque.interaccion.aviso_recorte;
  }
  /* Periodo del aviso: solo se pone si el panel lo ofrece con
     esa clave; si no, se declara y no se inventa otro. */
  let periodoPuesto = false;
  if (datos.periodo_exacto) {
    def.arranque.interaccion.periodo_exacto = datos.periodo_exacto;
    const filtroPeriodo = def.filtros.find((f) =>
      recetaPieza(f).rol === "filtro_periodo");
    if (filtroPeriodo) filtroPeriodo.datos.seleccion = "todo";
    periodoPuesto = true;
    declaraciones.push("Periodo del aviso puesto exacto (" +
      (datos.periodo || datos.periodo_exacto.desde) +
      "); el filtro de periodo del panel queda en «Todo» " +
      "mientras tanto, declarado.");
  } else if (datos.periodo_clave && datos.granularidad !== "total") {
    const filtroPeriodo = def.filtros.find((f) =>
      recetaPieza(f).rol === "filtro_periodo");
    const opciones = (filtroPeriodo && filtroPeriodo.datos &&
      filtroPeriodo.datos.opciones) || [];
    if (filtroPeriodo && opciones.some(
        (o) => String(o.valor) === String(datos.periodo_clave))) {
      filtroPeriodo.datos.seleccion = datos.periodo_clave;
      periodoPuesto = true;
    }
  }
  PD.avisoFiltrosSuprimir = true;
  pintarFiltros();
  const texto = datos.declaracion +
    (declaraciones.length ? " " + declaraciones.join(" ") : "") +
    (datos.granularidad !== "total" && !periodoPuesto
      ? " El periodo concreto del aviso (" +
        (datos.periodo || "") + ") no está entre los periodos " +
        "que ofrece este panel: el recorte se ha puesto y el " +
        "periodo queda como lo tenías, declarado."
      : "") +
    " Este recorte no se ha guardado: si guardas el panel, " +
    "quedará puesto.";
  const banda = $("dashboard-ver-aviso");
  if (banda) {
    banda.innerHTML = "<span>" + escapar(texto) + "</span>" +
      '<button type="button" class="boton secundario" ' +
      'id="dashboard-ver-aviso-deshacer">Deshacer y volver a ' +
      "mi vista</button>";
    banda.hidden = false;
    $("dashboard-ver-aviso-deshacer").addEventListener(
      "click", deshacerVerEnPanelAviso);
  }
  anunciar(texto);
  recalcularAfectadas(afectadas,
    "Recorte del aviso reaplicado en el panel");
  const piezaDestino = datos.pieza_id
    ? document.querySelector('[data-pieza="' +
        CSS.escape(datos.pieza_id) + '"]') : null;
  if (piezaDestino) {
    piezaDestino.scrollIntoView({ block: "nearest" });
    piezaDestino.setAttribute("tabindex", "-1");
    piezaDestino.focus({ preventScroll: true });
  }
  return true;
}
function deshacerVerEnPanelAviso() {
  const anterior = centroAvisos.vistaAnterior;
  const banda = $("dashboard-ver-aviso");
  if (banda) banda.hidden = true;
  if (!anterior || !PD.panel || anterior.panelId !== PD.panel.id) {
    anunciar("Ya no se puede deshacer ese salto: la vista " +
      "anterior era de otro panel.");
    centroAvisos.vistaAnterior = null;
    return;
  }
  definicion().filtros = anterior.filtros;
  if (anterior.arranque) definicion().arranque = anterior.arranque;
  else delete definicion().arranque;
  centroAvisos.vistaAnterior = null;
  PD.avisoFiltrosSuprimir = true;
  pintarFiltros();
  recalcularAfectadas(afectadasArranque(null),
    "Vista anterior al aviso restaurada");
  anunciar("Vista anterior restaurada: el recorte del aviso " +
    "ya no está puesto y nada se ha guardado por el salto.");
  const chip = $("dashboard-avisos-chip");
  if (chip) chip.focus({ preventScroll: true });
}
async function verEnPanelCentro(episodioId) {
  errorCentro("");
  try {
    const datos = await apiJson(
      rutaAvisos("/episodios/" + encodeURIComponent(episodioId) +
        "/ver-en-panel"), "POST", {});
    const dialogo = $("dialogo-centro-avisos");
    if (dialogo && dialogo.open) dialogo.close();
    aplicarRecorteAvisoEnPanel(datos);
  } catch (error) {
    errorCentro(error.message ||
      "No se ha podido ver el aviso en el panel.");
  }
}
function enlazarAccionesCentro() {
  const cuerpo = $("centro-avisos-cuerpo");
  if (!cuerpo) return;
  cuerpo.querySelectorAll("[data-centro-historico-filtro]")
    .forEach((boton) => boton.addEventListener("click", () => {
      centroAvisos.historicoFiltro =
        boton.dataset.centroHistoricoFiltro;
      centroAvisos.historicoDatos = null;
      pintarCentroAvisos();
      const activo = cuerpo.querySelector(
        '[data-centro-historico-filtro="' +
        centroAvisos.historicoFiltro + '"]');
      if (activo) activo.focus({ preventScroll: true });
      anunciar("Histórico de avisos: filtro " +
        boton.textContent.trim() + ".");
    }));
  cuerpo.querySelectorAll("[data-centro-visto]").forEach((boton) =>
    boton.addEventListener("click", () => accionEpisodioCentro(
      rutaAvisos("/episodios/" +
        encodeURIComponent(boton.dataset.centroVisto) + "/visto"))));
  cuerpo.querySelectorAll("[data-centro-posponer]").forEach((boton) =>
    boton.addEventListener("click", () => accionEpisodioCentro(
      rutaAvisos("/episodios/" +
        encodeURIComponent(boton.dataset.centroEpisodio) +
        "/posponer"),
      { datos: { hasta: boton.dataset.centroPosponer } })));
  cuerpo.querySelectorAll("[data-centro-deshacer]").forEach((boton) =>
    boton.addEventListener("click", () => accionEpisodioCentro(
      rutaAvisos("/episodios/" +
        encodeURIComponent(boton.dataset.centroDeshacer) +
        "/deshacer-presentacion"))));
  cuerpo.querySelectorAll("[data-centro-ver]").forEach((boton) =>
    boton.addEventListener("click", () =>
      verEnPanelCentro(boton.dataset.centroVer)));
  cuerpo.querySelectorAll("[data-centro-fuentes]").forEach((boton) =>
    boton.addEventListener("click", () => {
      const dialogo = $("dialogo-centro-avisos");
      if (dialogo && dialogo.open) dialogo.close();
      const chipTarde = document.querySelector("[data-chip-tarde]");
      const reloj = document.querySelector("[data-reloj-llegada]");
      abrirDetalleFuentes(chipTarde || reloj ||
        $("dashboard-avisos-chip"));
    }));
  cuerpo.querySelectorAll("[data-centro-ajustar],[data-centro-editar]")
    .forEach((boton) => boton.addEventListener("click", () =>
      abrirEditorDesdeReglaCentro(
        boton.dataset.centroAjustar || boton.dataset.centroEditar,
        boton)));
  cuerpo.querySelectorAll("[data-centro-estado]").forEach((boton) =>
    boton.addEventListener("click", async () => {
      const regla = ((centroAvisos.datos || {})
        .avisos_que_vigilas || [])
        .find((r) => r.id === boton.dataset.centroEstado);
      if (!regla) return;
      const accion = regla.estado === "pausada"
        ? "reactivar" : "pausar";
      errorCentro("");
      try {
        const respuesta = await apiJson(
          rutaAvisos("/reglas/" +
            encodeURIComponent(regla.id) + "/" + accion),
          "POST", {});
        await refrescarCentroAvisos();
        resultadoCentro((respuesta.declaracion ||
          "Estado cambiado.") +
          " Puedes deshacerlo con el botón contrario de su fila.");
      } catch (error) {
        errorCentro(error.message ||
          "No se ha podido cambiar el estado del aviso.");
      }
    }));
  cuerpo.querySelectorAll("[data-centro-borrar]").forEach((boton) =>
    boton.addEventListener("click", () => {
      centroAvisos.confirmandoBorrarId = boton.dataset.centroBorrar;
      pintarCentroAvisos();
      const confirmar = cuerpo.querySelector(
        "[data-centro-borrar-confirmar]");
      if (confirmar) confirmar.focus({ preventScroll: true });
    }));
  cuerpo.querySelectorAll("[data-centro-borrar-cancelar]")
    .forEach((boton) => boton.addEventListener("click", () => {
      centroAvisos.confirmandoBorrarId = null;
      pintarCentroAvisos();
    }));
  cuerpo.querySelectorAll("[data-centro-borrar-confirmar]")
    .forEach((boton) => boton.addEventListener("click", async () => {
      errorCentro("");
      try {
        const respuesta = await api(
          rutaAvisos("/reglas/" +
            encodeURIComponent(boton.dataset.centroBorrarConfirmar) +
            "?confirmar=true"), { method: "DELETE" });
        centroAvisos.confirmandoBorrarId = null;
        centroAvisos.deshacerToken =
          respuesta.deshacer_token || null;
        centroAvisos.deshacerProyectoId = estado.proyectoId;
        await refrescarCentroAvisos();
        resultadoCentro(respuesta.declaracion || "Aviso borrado.");
        /* El foco trae el botón a la vista, junto al resultado
           que lo promete: con preventScroll quedaba
           enfocado fuera de vista tras las tarjetas. */
        const deshacer = $("centro-deshacer-borrado");
        if (deshacer && !deshacer.hidden) {
          deshacer.scrollIntoView({ block: "nearest" });
          deshacer.focus({ preventScroll: true });
        }
      } catch (error) {
        errorCentro(error.message ||
          "No se ha podido borrar el aviso.");
      }
    }));
  /* El botón vive en el pie del diálogo, fuera del cuerpo que
     se repinta: se enlaza una sola vez. */
  const deshacerBorrado = $("centro-deshacer-borrado");
  if (deshacerBorrado && !deshacerBorrado.dataset.enlazado) {
    deshacerBorrado.dataset.enlazado = "1";
    deshacerBorrado.addEventListener("click", async () => {
      if (!centroAvisos.deshacerToken ||
          centroAvisos.deshacerProyectoId !== estado.proyectoId) {
        return;
      }
      try {
        const respuesta = await apiJson(
          rutaAvisos("/deshacer-borrado"), "POST",
          { datos: { token: centroAvisos.deshacerToken } });
        centroAvisos.deshacerToken = null;
        centroAvisos.deshacerProyectoId = null;
        await refrescarCentroAvisos();
        resultadoCentro(respuesta.declaracion ||
          "Borrado deshecho.");
        /* El botón se esconde al deshacer: el foco no cae al
           cuerpo de la página, va a «Cerrar» del mismo pie. */
        const cerrar = $("centro-avisos-cerrar");
        if (cerrar) cerrar.focus({ preventScroll: true });
      } catch (error) {
        errorCentro(error.message ||
          "Ya no se puede deshacer ese borrado.");
      }
    });
  }
  cuerpo.querySelectorAll("[data-centro-resumen-visto]")
    .forEach((boton) => boton.addEventListener("click", () =>
      accionEpisodioCentro(rutaAvisos("/resumen/" +
        encodeURIComponent(boton.dataset.centroResumenVisto) +
        "/visto"))));
  const sinSilencioCentro = $("centro-sin-silencio");
  if (sinSilencioCentro) {
    sinSilencioCentro.addEventListener("change", () => {
      $("centro-silencio-desde").disabled =
        sinSilencioCentro.checked;
      $("centro-silencio-hasta").disabled =
        sinSilencioCentro.checked;
    });
  }
  const guardarSilencio = $("centro-guardar-silencio");
  if (guardarSilencio) {
    guardarSilencio.addEventListener("click", async () => {
      const error = $("centro-silencio-error");
      const sin = $("centro-sin-silencio").checked;
      const desde = $("centro-silencio-desde").value || "";
      const hasta = $("centro-silencio-hasta").value || "";
      if (!sin && (!desde || !hasta || desde === hasta)) {
        error.textContent = !desde || !hasta
          ? "Pon las dos horas del silencio, o marca «sin silencio»."
          : "El silencio no puede empezar y terminar a la " +
            "misma hora: elige dos horas distintas o marca " +
            "«sin silencio».";
        (desde ? $("centro-silencio-hasta")
          : $("centro-silencio-desde")).focus();
        return;
      }
      error.textContent = "";
      errorCentro("");
      try {
        const respuesta = await apiJson(
          rutaAvisos("/silencio"), "PUT",
          { datos: { silencio: sin ? null : { desde, hasta } } });
        await refrescarCentroAvisos();
        resultadoCentro(respuesta.declaracion ||
          "Silencio guardado.");
        const guardar = $("centro-guardar-silencio");
        if (guardar) guardar.focus({ preventScroll: true });
      } catch (e) {
        error.textContent = e.message ||
          "No se ha podido guardar el silencio.";
      }
    });
  }
  const nuevo = $("centro-nuevo-aviso");
  if (nuevo) {
    nuevo.addEventListener("click", () => {
      const elegir = $("centro-elegir-indicador");
      if (elegir) {
        elegir.hidden = false;
        const primero = elegir.querySelector("[data-centro-desde]");
        if (primero) primero.focus({ preventScroll: true });
      }
    });
  }
  cuerpo.querySelectorAll("[data-centro-desde]").forEach((boton) =>
    boton.addEventListener("click", () => {
      const dialogo = $("dialogo-centro-avisos");
      if (dialogo && dialogo.open) dialogo.close();
      abrirEditorAviso(boton.dataset.centroDesde,
        $("dashboard-avisos-chip"));
    }));
}
function enlazarCentroAvisos() {
  const chip = $("dashboard-avisos-chip");
  const dialogo = $("dialogo-centro-avisos");
  if (!chip || !dialogo || chip.dataset.enlazado) return;
  chip.dataset.enlazado = "1";
  arrancarSondeoChipAvisos();
  chip.addEventListener("click", () => abrirCentroAvisos(chip));
  /* La trampa vive en el documento,
     como catálogo/editor: si el foco ya cayó a BODY, el
     keydown no llega al diálogo. Solo actúa abierto. */
  document.addEventListener("keydown",
    (evento) => tabularSinSaltoEn(dialogo, evento));
  $("centro-avisos-cerrar").addEventListener("click", () => {
    dialogo.close();
  });
  dialogo.addEventListener("close", () => {
    anunciar("Centro de avisos cerrado.");
    devolverFocoSinCaerEnBody(
      centroAvisos.focoPrevio, "#dashboard-avisos-chip");
  });
}

/* ---------- Exportar/compartir esta vista ----------
   Ventana flotante A: solo informes PDF A4 apaisado +
   anexo, imagen PNG documento en claro y HTML congelado
   autónomo sin JavaScript ni red. Las tablas se exportan
   desde Salida, no desde el Dashboard: la ruta y el
   servicio de datos quedan dentro, inalcanzables desde
   esta ventana, sin uso en la interfaz.
   Compartir es entregar ese archivo
   local a otra persona, que verá exactamente esta vista
   congelada: nadie se conecta, no hay enlace ni cuenta, el
   nombre previsto lleva proyecto, título y fecha, y la
   exportación completada queda registrada en la actividad
   del proyecto. La verdad la
   compone el servidor desde la foto con la definición
   viva tal como se ve; el cliente solo entrega la imagen de
   cada gráfico (capturada en claro aunque la app esté
   en oscuro) y las confirmaciones /personales. */
