"use strict";
function pintarFamiliaEditorAviso() {
  const familia = familiaEditorAviso();
  for (const tipo of ["umbral", "variacion", "fuente", "ausencia"]) {
    const zona = $("aviso-familia-" + tipo);
    if (!zona) continue;
    /* La frase de comparación/cifra/seguidos es la misma para
       umbral y variación: nunca queda escondida tras la familia
       elegida. */
    zona.hidden = tipo === "umbral"
      ? !["umbral", "variacion"].includes(familia)
      : tipo !== familia;
  }
  const ventanaZona = $("aviso-ventana-zona");
  if (ventanaZona) ventanaZona.hidden = familia === "fuente";
}
function opcionesVentanaAviso(elegida) {
  const opciones = [
    ["dia", "cada día"], ["semana", "cada semana"],
    ["mes", "cada mes"], ["ano", "cada año"],
    ["total", "en total"],
  ];
  return opciones.map(([valor, texto]) =>
    '<option value="' + valor + '"' +
    (valor === elegida ? " selected" : "") + ">" + texto +
    "</option>").join("");
}
function htmlEditorAviso() {
  const pieza = editorAviso.pieza;
  const contexto = editorAviso.contexto || {};
  const columnas = contexto.columnas_entidad || [];
  const fuentes = contexto.fuentes || [];
  const receta = editorAviso.receta || {};
  const ausenciaPosible = ["indicador_medida", "indicador_registros"]
    .includes(receta.rol) &&
    ["suma", "conteo", undefined].includes(receta.agregacion);
  return "" +
    '<p>Estás mirando «' + escapar(pieza.titulo) + '». Elige qué ' +
    "quieres que te avise: la frase se lee tal cual se guardará.</p>" +
    (PD.panel && (!PD.panel.guardado ||
        (PD.editando && PD.sucioSesion))
      ? '<p id="aviso-panel-sin-guardar">Este panel aún no está ' +
        "guardado tal cual lo ves. Al " +
        "crear el aviso se guarda primero el panel, para que el " +
        "aviso quede ligado a esta cifra; cancelar no guarda ni " +
        "el panel ni el aviso.</p>"
      : "") +
    '<fieldset class="aviso-fila" style="border:0;padding:0;margin:0">' +
    "<legend><strong>¿Qué quieres vigilar?</strong></legend>" +
    [["umbral", "Que la cifra baje o suba de una cantidad"],
     ["variacion", "Que varíe frente al periodo anterior"],
     ["fuente", "Que la fuente deje de actualizar"],
     ["ausencia", "Que una entidad importante deje de tener actividad"]]
      .map(([valor, texto], indice) =>
        '<label><input type="radio" name="aviso-familia" value="' +
        valor + '"' + (indice === 0 ? " checked" : "") + "> " +
        escapar(texto) + "</label>").join("") +
    "</fieldset>" +
    '<div id="aviso-familia-umbral">' +
    '<p class="aviso-frase">Avísame si esta cifra ' +
    '<label class="solo-lector" for="aviso-comparador">Comparación</label>' +
    '<select id="aviso-comparador">' +
    '<option value="menor">baja de</option>' +
    '<option value="menor_igual">llega a … o menos</option>' +
    '<option value="mayor">sube de</option>' +
    '<option value="mayor_igual">llega a … o más</option>' +
    "</select> " +
    '<label class="solo-lector" for="aviso-umbral">Cifra del aviso</label>' +
    '<input type="text" inputmode="decimal" id="aviso-umbral" ' +
    'aria-describedby="aviso-umbral-error" autocomplete="off"> ' +
    'durante <label class="solo-lector" for="aviso-persistencia">' +
    "Cuántos seguidos</label>" +
    '<input type="number" id="aviso-persistencia" min="1" max="31" ' +
    'step="1" value="1" aria-describedby="aviso-persistencia-error"> ' +
    "seguidos.</p>" +
    '<p class="aviso-campo-error" id="aviso-umbral-error"></p>' +
    '<p class="aviso-campo-error" id="aviso-persistencia-error"></p>' +
    "</div>" +
    '<div id="aviso-familia-variacion" hidden>' +
    '<p class="aviso-frase">…frente al periodo anterior, ' +
    "contado así: " +
    '<label class="solo-lector" for="aviso-unidad">Unidad de la variación</label>' +
    '<select id="aviso-unidad">' +
    '<option value="porcentaje">en porcentaje (%)</option>' +
    '<option value="cifra">en cifra</option></select>.</p>' +
    "<p>Con el periodo en curso se compara el tramo equivalente " +
    "del anterior y se declara la cobertura: un martes flojo no " +
    "es una alarma.</p></div>" +
    '<div id="aviso-familia-fuente" hidden>' +
    '<p class="aviso-frase">Avísame si la fuente deja de ' +
    "actualizar según su cadencia declarada.</p>" +
    (fuentes.length
      ? '<div class="aviso-fila">' + fuentes.map((fuente) =>
          '<label><input type="checkbox" name="aviso-fuente" value="' +
          escapar(fuente.nombre) + '"> «' + escapar(fuente.nombre) +
          "»" + (fuente.cadencia_dias
            ? " (cadencia declarada: cada " + fuente.cadencia_dias +
              (fuente.cadencia_dias === 1 ? " día" : " días") + ")"
            : " (sin cadencia declarada: no se puede saber si va " +
              "tarde; declárala en «De dónde sale»)") +
          "</label>").join("") + "</div>" +
        "<p>Si no marcas ninguna, se vigilan todas las fuentes " +
        "de esta salida. Sin cadencia declarada no se inventa " +
        "«tarde».</p>"
      : "<p>Esta salida no declara fuentes alimentadoras: no " +
        "hay llegada que vigilar.</p>") +
    "</div>" +
    '<div id="aviso-familia-ausencia" hidden>' +
    (ausenciaPosible
      ? '<p class="aviso-frase">Avísame si ' +
        '<label><input type="radio" name="aviso-ausencia-modo" ' +
        'value="importante" checked> cualquier entidad importante' +
        "</label> " +
        '<label><input type="radio" name="aviso-ausencia-modo" ' +
        'value="concreta"> una entidad concreta</label> de ' +
        '<label class="solo-lector" for="aviso-columna-entidad">' +
        "Columna de la entidad</label>" +
        '<select id="aviso-columna-entidad" ' +
        'aria-describedby="aviso-columna-entidad-error">' +
        '<option value="">elige la columna…</option>' +
        columnas.map((columna) =>
          '<option value="' + escapar(columna.nombre) + '">' +
          escapar(nombreLegible(columna.nombre)) +
          (columna.personal ? " (dato personal: se ocultará)" : "") +
          "</option>").join("") +
        "</select> deja de tener actividad durante " +
        '<label class="solo-lector" for="aviso-periodos">' +
        "Periodos sin actividad</label>" +
        '<input type="number" id="aviso-periodos" min="1" max="31" ' +
        'step="1" value="2" aria-describedby="aviso-periodos-error"> ' +
        "periodos seguidos.</p>" +
        '<p class="aviso-campo-error" ' +
        'id="aviso-columna-entidad-error"></p>' +
        '<p class="aviso-campo-error" id="aviso-periodos-error"></p>' +
        '<div class="aviso-fila"><label>Entidad concreta ' +
        '<input type="text" id="aviso-entidad-valor" ' +
        'aria-describedby="aviso-entidad-valor-error" ' +
        'autocomplete="off"></label></div>' +
        '<p class="aviso-campo-error" ' +
        'id="aviso-entidad-valor-error"></p>' +
        '<div class="aviso-fila"><label>Importante es: esta cifra ' +
        'de <input type="text" inputmode="decimal" ' +
        'id="aviso-importancia" ' +
        'aria-describedby="aviso-importancia-error" ' +
        'autocomplete="off"> o más en un periodo</label></div>' +
        '<p class="aviso-campo-error" id="aviso-importancia-error"></p>' +
        "<p>La importancia se juzga en el último periodo con " +
        "actividad: quien fue importante y dejó de serlo antes " +
        "de irse no salta. El periodo en curso no completa una " +
        "ausencia. Si la columna es personal, la frase dirá «un " +
        "cliente (dato personal oculto)» y nunca el nombre.</p>"
      : "<p>Con esta cifra no se puede vigilar la ausencia: la " +
        "actividad de una entidad se mide sumando una medida o " +
        "contando filas. Crea el aviso desde un indicador de " +
        "suma o de número de filas de esta salida.</p>") +
    "</div>" +
    '<div class="aviso-fila" id="aviso-ventana-zona">' +
    '<label>Cada cuánto se mira <select id="aviso-ventana" ' +
    'aria-describedby="aviso-ventana-error">' +
    opcionesVentanaAviso("dia") + "</select></label></div>" +
    '<p class="aviso-campo-error" id="aviso-ventana-error"></p>' +
    '<div class="aviso-editor-caja" id="aviso-recorte"><h3>Qué cifra ' +
    "exactamente</h3><p>" + escapar(textoRecorteEditor()) + "</p>" +
    (editorAviso.cruceNoRecorta
      ? "<p>El cruce que pusiste desde esta misma pieza no " +
        "recorta esta cifra (filtra el resto), así que no entra " +
        "en el recorte fijo.</p>" : "") +
    "</div>" +
    '<div class="aviso-editor-caja" id="aviso-propuesta"><h3>Propuesta ' +
    "desde el histórico</h3><p>Comprobando el histórico…</p></div>" +
    '<div class="aviso-editor-caja" id="aviso-previa"><h3>Con los datos ' +
    "de hoy</h3><p>Escribe la cifra y te digo si saltaría, sin " +
    "guardar nada.</p></div>" +
    "<h3>Dónde y cuándo avisa</h3>" +
    "<p><strong>Dentro de ETLMaster al entrar.</strong> Se " +
    "comprueba cuando llegan datos nuevos o al entrar; con " +
    "ETLMaster cerrado no avisa, y al volver te lo enseña con " +
    "su fecha. Todavía no hay correo ni mensaje.</p>" +
    '<fieldset class="aviso-fila" style="border:0;padding:0;margin:0">' +
    "<legend><strong>Urgencia</strong></legend>" +
    '<label><input type="radio" name="aviso-urgencia" ' +
    'value="menor" checked> Menor: irá al resumen de lo menor ' +
    "(propuesta por defecto)</label>" +
    '<label><input type="radio" name="aviso-urgencia" ' +
    'value="urgente"> Urgente: se verá aunque sea hora de ' +
    "silencio</label></fieldset>" +
    '<div class="aviso-fila"><label><input type="checkbox" ' +
    'id="aviso-sin-silencio"' +
    ((editorAviso.contexto &&
      "silencio_proyecto" in editorAviso.contexto &&
      !editorAviso.contexto.silencio_proyecto)
      ? " checked" : "") +
    '> Sin silencio</label>' +
    '<label>Silencio de <input type="time" ' +
    'id="aviso-silencio-desde" value="' +
    escapar(((editorAviso.contexto || {}).silencio_proyecto ||
      {}).desde || "22:00") + '" ' +
    'aria-describedby="aviso-silencio-desde-error"></label>' +
    '<label>a <input type="time" id="aviso-silencio-hasta" ' +
    'value="' + escapar(((editorAviso.contexto || {})
      .silencio_proyecto || {}).hasta || "08:00") +
    '" aria-describedby="aviso-silencio-hasta-error">' +
    "</label></div>" +
    '<p class="aviso-campo-error" id="aviso-silencio-desde-error"></p>' +
    '<p class="aviso-campo-error" id="aviso-silencio-hasta-error"></p>' +
    "<p>El silencio es del proyecto entero y es el mismo aquí " +
    "y en el centro de avisos. En horas de silencio lo menor " +
    "no subirá al aviso de la barra ni se anunciará al entrar, " +
    "salvo lo urgente, que se verá siempre; irá agrupado en el " +
    "resumen diario. El silencio nunca esconde el aviso a " +
    "quien viene a mirar el centro.</p>" +
    '<div id="aviso-reglas-zona"></div>' +
    "<details><summary>¿Y si quiero otra condición?</summary>" +
    "<p>Todavía no existe: combinar varias cifras, escribir una " +
    "fórmula, anomalía o estacionalidad automática, banda de " +
    "dos cantidades, previsión, comparar con el año anterior o " +
    "con un objetivo con fecha, y avisar por correo o mensaje " +
    "están apuntados como pendientes de valor, sin fecha " +
    "prometida. De momento se puede avisar si una cifra baja o " +
    "sube de una cantidad, si varía frente al periodo anterior, " +
    "si la fuente deja de actualizar o si una entidad " +
    "importante deja de tener actividad.</p></details>";
}
function pintarReglasEditorAviso() {
  const zona = $("aviso-reglas-zona");
  if (!zona) return;
  const reglas = (editorAviso.contexto || {}).reglas_de_esta_cifra || [];
  let html = "<h3>Avisos ya creados sobre esta cifra</h3>";
  if (editorAviso.deshacerToken &&
      editorAviso.deshacerProyectoId === estado.proyectoId) {
    html += '<div class="aviso-resultado"><p>Aviso borrado. ' +
      '<button type="button" class="boton secundario" ' +
      'id="aviso-deshacer-borrado">Deshacer el borrado</button>' +
      "</p></div>";
  }
  if (!reglas.length) {
    html += "<p>Todavía no hay ningún aviso sobre esta cifra " +
      "con este recorte fijo.</p>";
  } else {
    html += '<ul class="aviso-reglas">' + reglas.map((regla) => {
      const estado = regla.estado === "pausada"
        ? "Pausada: no se comprueba hasta reactivarla"
        : regla.pasando_ahora
          ? "Activa y pasando ahora"
          : "Activa, hoy no pasa";
      const urgencia = regla.urgencia === "urgente"
        ? "Urgente" : "Menor";
      /* Silencio del proyecto, misma verdad que campos y
         centro: la fila no declara el guardado en la
         regla al crearla tras cambiar el del proyecto. */
      const silencioFila = "silencio_proyecto" in regla
        ? (regla.silencio_proyecto
          ? "Silencio de " + regla.silencio_proyecto.desde +
            " a " + regla.silencio_proyecto.hasta +
            " salvo lo urgente."
          : "Sin silencio: lo menor agrupado y lo urgente se " +
            "ven al entrar a cualquier hora.")
        : (regla.silencio_declarado || "");
      const confirmando =
        editorAviso.confirmandoBorrarId === regla.id;
      return "<li><p>" + escapar(regla.frase || "") + "</p>" +
        '<p><span class="aviso-estado">' + escapar(estado) +
        "</span> · " + escapar(urgencia) + ". " +
        escapar(silencioFila) + "</p>" +
        '<div class="fila-botones">' +
        '<button type="button" class="boton secundario" ' +
        'data-aviso-editar="' + escapar(regla.id) + '">Editar</button>' +
        '<button type="button" class="boton secundario" ' +
        'data-aviso-estado="' + escapar(regla.id) + '">' +
        (regla.estado === "pausada" ? "Reactivar" : "Pausar") +
        "</button>" +
        (confirmando
          ? '<button type="button" class="boton peligro" ' +
            'data-aviso-borrar-confirmar="' + escapar(regla.id) +
            '">Sí, borrar este aviso</button>' +
            '<button type="button" class="boton secundario" ' +
            'data-aviso-borrar-cancelar="1">No borrar</button>' +
            "<p>Se borrará solo este aviso, con sus episodios. " +
            "Podrás deshacerlo justo después y volverá tal " +
            "cual estaba, con sus episodios; si no lo " +
            "deshaces, los episodios se borran con él.</p>"
          : '<button type="button" class="boton peligro" ' +
            'data-aviso-borrar="' + escapar(regla.id) +
            '">Borrar</button>') +
        "</div></li>";
    }).join("") + "</ul>";
  }
  zona.innerHTML = html;
  zona.querySelectorAll("[data-aviso-editar]").forEach((boton) =>
    boton.addEventListener("click", () =>
      cargarReglaEnEditorAviso(boton.dataset.avisoEditar)));
  zona.querySelectorAll("[data-aviso-estado]").forEach((boton) =>
    boton.addEventListener("click", () =>
      cambiarEstadoReglaEditorAviso(boton.dataset.avisoEstado)));
  zona.querySelectorAll("[data-aviso-borrar]").forEach((boton) =>
    boton.addEventListener("click", () => {
      editorAviso.confirmandoBorrarId = boton.dataset.avisoBorrar;
      pintarReglasEditorAviso();
      const confirmar = zona.querySelector(
        "[data-aviso-borrar-confirmar]");
      if (confirmar) confirmar.focus({ preventScroll: true });
    }));
  zona.querySelectorAll("[data-aviso-borrar-cancelar]")
    .forEach((boton) => boton.addEventListener("click", () => {
      editorAviso.confirmandoBorrarId = null;
      pintarReglasEditorAviso();
    }));
  zona.querySelectorAll("[data-aviso-borrar-confirmar]")
    .forEach((boton) => boton.addEventListener("click", () =>
      borrarReglaEditorAviso(boton.dataset.avisoBorrarConfirmar)));
  const deshacer = $("aviso-deshacer-borrado");
  if (deshacer) deshacer.addEventListener("click",
    deshacerBorradoEditorAviso);
}
async function refrescarContextoEditorAviso() {
  const respuesta = await apiJson(rutaAvisos("/contexto-editor"),
    "POST", { datos: {
      regla_id: editorAviso.editandoId || null,
      salida_id: editorAviso.salidaId,
      panel_id: PD.panel ? PD.panel.id : null,
      pieza_id: editorAviso.pieza.id,
      titulo_cifra: editorAviso.tituloCifra || null,
      receta: editorAviso.receta,
      recorte: editorAviso.recorte,
    } });
  editorAviso.contexto = respuesta;
  const recorte = $("aviso-recorte");
  if (recorte) {
    recorte.innerHTML = "<h3>Qué cifra exactamente</h3><p>" +
      escapar(textoRecorteEditor()) + "</p>" +
      (editorAviso.cruceNoRecorta
        ? "<p>El cruce que pusiste desde esta misma pieza no " +
          "recorta esta cifra (filtra el resto), así que no " +
          "entra en el recorte fijo.</p>" : "");
  }
  pintarReglasEditorAviso();
  return respuesta;
}
function direccionPropuestaAviso() {
  const comparador = ($("aviso-comparador") || {}).value || "menor";
  return comparador.startsWith("menor") ? "baja" : "sube";
}
async function pedirPropuestaEditorAviso() {
  const zona = $("aviso-propuesta");
  if (!zona) return;
  const familia = familiaEditorAviso();
  if (familia === "fuente") {
    editorAviso.secuenciaPropuesta += 1;
    zona.innerHTML = "<h3>Propuesta desde el histórico</h3><p>" +
      "Para la fuente no hay cifra que proponer: manda la " +
      "cadencia declarada.</p>";
    return;
  }
  if (familia === "variacion") {
    /* La propuesta del histórico es una cifra absoluta (baja de
       243 €): ponerla como variación la leería como 243% y la
       previa nacería en error. Sin propuesta de
       variación se dice en llano y la cifra la pone la persona. */
    editorAviso.secuenciaPropuesta += 1;
    zona.innerHTML = "<h3>Propuesta desde el histórico</h3><p>" +
      "Para la variación frente al periodo anterior no hay " +
      "propuesta automática todavía: pon tú cuánto tiene que " +
      "variar y la vista previa de abajo te dice si con los " +
      "datos de hoy saltaría.</p>";
    return;
  }
  const secuencia = ++editorAviso.secuenciaPropuesta;
  try {
    let datos;
    if (familia === "ausencia") {
      const columna = ($("aviso-columna-entidad") || {}).value;
      if (!columna) {
        zona.innerHTML = "<h3>Propuesta desde el histórico</h3>" +
          "<p>Elige la columna de la entidad y te propongo una " +
          "importancia desde el histórico, con su cuenta.</p>";
        return;
      }
      datos = { ...reglaDesdeEditorAviso(),
        regla_id: editorAviso.editandoId || null,
        condicion: { tipo: "ausencia", columna_entidad: columna,
          entidad_valor: null, umbral_importancia: 1,
          periodos_ausencia:
            numeroEditorAviso("aviso-periodos") || 2 } };
    } else {
      datos = {
        regla_id: editorAviso.editandoId || null,
        salida_id: editorAviso.salidaId,
        panel_id: PD.panel ? PD.panel.id : null,
        pieza_id: editorAviso.pieza.id,
        titulo_cifra: editorAviso.tituloCifra || null,
        receta: editorAviso.receta,
        recorte: editorAviso.recorte,
        ventana: { granularidad:
          ($("aviso-ventana") || {}).value || "dia" },
        direccion: direccionPropuestaAviso(),
        persistencia: numeroEditorAviso("aviso-persistencia") || 1,
      };
    }
    const propuesta = await apiJson(rutaAvisos("/propuesta"),
      "POST", { datos });
    if (secuencia !== editorAviso.secuenciaPropuesta) return;
    if (!propuesta.hay_propuesta) {
      zona.innerHTML = "<h3>Propuesta desde el histórico</h3><p>" +
        escapar(propuesta.motivo || "No hay propuesta.") + "</p>";
      return;
    }
    const cifra = familia === "ausencia"
      ? propuesta.umbral_importancia_propuesto
      : propuesta.umbral_propuesto;
    zona.innerHTML = "<h3>Propuesta desde el histórico</h3><p>" +
      escapar(propuesta.explicacion || "") + "</p><p>" +
      escapar(propuesta.declaracion || "") + "</p>" +
      '<div class="fila-botones"><button type="button" ' +
      'class="boton secundario" id="aviso-usar-propuesta">' +
      "Usar esta propuesta</button></div>";
    const usar = $("aviso-usar-propuesta");
    if (usar) usar.addEventListener("click", () => {
      const campo = $(familia === "ausencia"
        ? "aviso-importancia" : "aviso-umbral");
      if (campo && cifra !== null && cifra !== undefined) {
        campo.value = String(cifra).replace(".", ",");
        editorAviso.propuestaAplicada = true;
        editorAviso.propuestaValores[campo.id] = campo.value;
        anunciar("Propuesta puesta en la frase: sigue siendo " +
          "editable antes de guardar y no se guarda sola.");
        programarPreviaEditorAviso();
      }
    });
    /* En un aviso nuevo, la propuesta nace puesta en la frase
       y declarada como propuesta editable (muestra elegida); guardar
       explícito es aceptarla, nunca se guarda sola. */
    const campo = $(familia === "ausencia"
      ? "aviso-importancia" : "aviso-umbral");
    if (!editorAviso.editandoId && campo && !campo.value &&
        cifra !== null && cifra !== undefined) {
      campo.value = String(cifra).replace(".", ",");
      editorAviso.propuestaAplicada = true;
      editorAviso.propuestaValores[campo.id] = campo.value;
      programarPreviaEditorAviso();
    }
  } catch (error) {
    if (secuencia !== editorAviso.secuenciaPropuesta) return;
    zona.innerHTML = "<h3>Propuesta desde el histórico</h3><p>" +
      escapar(error.message || "No se ha podido proponer.") +
      "</p>";
  }
}
async function pedirPreviaEditorAviso() {
  const zona = $("aviso-previa");
  if (!zona) return;
  const familia = familiaEditorAviso();
  if ((familia === "umbral" || familia === "variacion") &&
      (numeroEditorAviso("aviso-umbral") === null ||
       Number.isNaN(numeroEditorAviso("aviso-umbral")))) {
    /* «abc» no viaja al servidor: NaN se volvía null y la
       previa enseñaba «se ha recibido None». En llano aquí, y el error de campo al guardar. */
    zona.innerHTML = "<h3>Con los datos de hoy</h3><p>Escribe la " +
      "cifra a partir de la que quieres que avise, por ejemplo " +
      "100 o 100,50, y te digo si saltaría, sin guardar nada.</p>";
    return;
  }
  if (familia === "ausencia" &&
      !($("aviso-columna-entidad") || {}).value) {
    zona.innerHTML = "<h3>Con los datos de hoy</h3><p>Elige la " +
      "columna de la entidad y te digo si saltaría, sin " +
      "guardar nada.</p>";
    return;
  }
  const secuencia = ++editorAviso.secuencia;
  try {
    const previa = await apiJson(rutaAvisos("/vista-previa"),
      "POST", { regla: reglaDesdeEditorAviso(),
        regla_id: editorAviso.editandoId || null });
    if (secuencia !== editorAviso.secuencia) return;
    zona.innerHTML = "<h3>Con los datos de hoy</h3>" +
      (previa.frase
        ? '<p class="aviso-frase">' + escapar(previa.frase) + "</p>"
        : "") +
      "<p>" + escapar(previa.declaracion || "") + "</p>" +
      (previa.frescura && previa.frescura.declaracion
        ? "<p>" + escapar(previa.frescura.declaracion) + "</p>" : "") +
      "<p>" + escapar(previa.declaracion_sin_episodio || "") + "</p>";
  } catch (error) {
    if (secuencia !== editorAviso.secuencia) return;
    zona.innerHTML = "<h3>Con los datos de hoy</h3><p>" +
      escapar(error.message ||
        "No se ha podido mirar con los datos de hoy.") + "</p>";
  }
}
function programarPreviaEditorAviso() {
  clearTimeout(editorAviso.temporizador);
  editorAviso.temporizador = setTimeout(
    pedirPreviaEditorAviso, 350);
}
function cargarReglaEnEditorAviso(reglaId) {
  const payload = ((editorAviso.contexto || {})
    .reglas_de_esta_cifra || []).find((r) => r.id === reglaId);
  if (!payload) return;
  const regla = payload.regla;
  editorAviso.editandoId = reglaId;
  editorAviso.propuestaAplicada = false;
  editorAviso.propuestaValores = {};
  editorAviso.estadoEditando = regla.estado;
  editorAviso.confirmandoBorrarId = null;
  const familia = regla.condicion.tipo;
  document.querySelectorAll('input[name="aviso-familia"]')
    .forEach((radio) => { radio.checked = radio.value === familia; });
  pintarFamiliaEditorAviso();
  const ventana = $("aviso-ventana");
  if (ventana) ventana.value = regla.ventana.granularidad;
  if (familia === "umbral" || familia === "variacion") {
    $("aviso-comparador").value = regla.condicion.comparador;
    $("aviso-umbral").value =
      String(regla.condicion.umbral).replace(".", ",");
    $("aviso-persistencia").value = regla.condicion.persistencia || 1;
    if (familia === "variacion") {
      $("aviso-unidad").value = regla.condicion.unidad || "porcentaje";
    }
  } else if (familia === "fuente") {
    const fuentes = new Set(regla.condicion.fuentes || []);
    document.querySelectorAll('input[name="aviso-fuente"]')
      .forEach((caja) => { caja.checked = fuentes.has(caja.value); });
  } else if (familia === "ausencia") {
    const columna = $("aviso-columna-entidad");
    if (columna) columna.value = regla.condicion.columna_entidad;
    const concreta = regla.condicion.entidad_valor !== null &&
      regla.condicion.entidad_valor !== undefined;
    document.querySelectorAll('input[name="aviso-ausencia-modo"]')
      .forEach((radio) => {
        radio.checked = radio.value ===
          (concreta ? "concreta" : "importante");
      });
    const entidad = $("aviso-entidad-valor");
    if (entidad) {
      /* El valor personal nunca viaja al editor: si es
         el marcador, se deja vacío y el servidor conserva el
         guardado al editar. */
      entidad.value = concreta &&
        regla.condicion.entidad_valor !== "(dato personal oculto)"
        ? String(regla.condicion.entidad_valor) : "";
      entidad.placeholder = concreta && !entidad.value
        ? "entidad guardada (dato personal oculto)" : "";
    }
    const importancia = $("aviso-importancia");
    if (importancia) {
      importancia.value = regla.condicion.umbral_importancia
        ? String(regla.condicion.umbral_importancia).replace(".", ",")
        : "";
    }
    const periodos = $("aviso-periodos");
    if (periodos) periodos.value = regla.condicion.periodos_ausencia;
  }
  document.querySelectorAll('input[name="aviso-urgencia"]')
    .forEach((radio) => {
      radio.checked = radio.value === regla.urgencia;
    });
  const sinSilencio = $("aviso-sin-silencio");
  if (sinSilencio) {
    /* Editor y centro leen el silencio del proyecto. */
    const silencio = "silencio_proyecto" in payload
      ? payload.silencio_proyecto : regla.silencio;
    sinSilencio.checked = !silencio;
    $("aviso-silencio-desde").disabled = !silencio;
    $("aviso-silencio-hasta").disabled = !silencio;
    if (silencio) {
      $("aviso-silencio-desde").value = silencio.desde;
      $("aviso-silencio-hasta").value = silencio.hasta;
    }
  }
  $("aviso-editor-guardar").textContent = "Guardar cambios";
  $("aviso-editor-titulo").textContent =
    "Editar aviso: " + (payload.frase || "");
  limpiarErroresEditorAviso();
  anunciar("Editando el aviso: " + (payload.frase || "") +
    " Guardar reevalúa al momento y declara el resultado.");
  pedirPropuestaEditorAviso();
  programarPreviaEditorAviso();
  $("aviso-editor-titulo").focus({ preventScroll: true });
}
async function cambiarEstadoReglaEditorAviso(reglaId) {
  const payload = ((editorAviso.contexto || {})
    .reglas_de_esta_cifra || []).find((r) => r.id === reglaId);
  if (!payload) return;
  const accion = payload.estado === "pausada" ? "reactivar" : "pausar";
  try {
    const respuesta = await apiJson(
      rutaAvisos("/reglas/" + encodeURIComponent(reglaId) + "/" +
        accion), "POST", {});
    await refrescarContextoEditorAviso();
    const texto = respuesta.declaracion ||
      (accion === "pausar" ? "Aviso pausado." : "Aviso reactivado.");
    const resultado = $("aviso-editor-resultado");
    resultado.textContent = texto;
    resultado.hidden = false;
    anunciar(texto);
  } catch (error) {
    errorEditorAviso(error.message ||
      "No se ha podido cambiar el estado del aviso.");
  }
}
async function borrarReglaEditorAviso(reglaId) {
  try {
    const respuesta = await api(
      rutaAvisos("/reglas/" + encodeURIComponent(reglaId) +
        "?confirmar=true"), { method: "DELETE" });
    editorAviso.confirmandoBorrarId = null;
    editorAviso.deshacerToken = respuesta.deshacer_token || null;
    editorAviso.deshacerProyectoId = estado.proyectoId;
    if (editorAviso.editandoId === reglaId) {
      editorAviso.editandoId = null;
      editorAviso.estadoEditando = null;
      $("aviso-editor-guardar").textContent = "Crear aviso";
    }
    await refrescarContextoEditorAviso();
    const resultado = $("aviso-editor-resultado");
    resultado.textContent = respuesta.declaracion || "Aviso borrado.";
    resultado.hidden = false;
    anunciar(resultado.textContent);
    /* Como en el centro: el foco trae el deshacer
       a la vista, no lo deja enfocado fuera de pantalla. */
    const deshacer = $("aviso-deshacer-borrado");
    if (deshacer) {
      deshacer.scrollIntoView({ block: "nearest" });
      deshacer.focus({ preventScroll: true });
    }
  } catch (error) {
    errorEditorAviso(error.message ||
      "No se ha podido borrar el aviso.");
  }
}
async function deshacerBorradoEditorAviso() {
  if (!editorAviso.deshacerToken ||
      editorAviso.deshacerProyectoId !== estado.proyectoId) return;
  try {
    const respuesta = await apiJson(rutaAvisos("/deshacer-borrado"),
      "POST", { datos: { token: editorAviso.deshacerToken } });
    editorAviso.deshacerToken = null;
    editorAviso.deshacerProyectoId = null;
    await refrescarContextoEditorAviso();
    const resultado = $("aviso-editor-resultado");
    resultado.textContent = respuesta.declaracion ||
      "Borrado deshecho.";
    resultado.hidden = false;
    anunciar(resultado.textContent);
  } catch (error) {
    errorEditorAviso(error.message ||
      "Ya no se puede deshacer ese borrado.");
  }
}
function notaEnPiezaAviso(texto) {
  /* El resultado también se dice en la pieza, no solo
     en el flotante: nota visible en su tarjeta hasta el próximo
     repintado, y el centro B recoge el episodio. */
  if (!editorAviso.pieza) return;
  const tarjeta = document.querySelector(
    '[data-pieza="' + CSS.escape(editorAviso.pieza.id) + '"]');
  if (!tarjeta) return;
  tarjeta.querySelectorAll(".aviso-creado-nota")
    .forEach((nota) => nota.remove());
  const nota = document.createElement("p");
  nota.className = "aviso-creado-nota";
  /* Sin role=status: el anuncio va
     una sola vez por la región viva #anuncio; la nota es el
     resultado visible en la pieza, no otro anuncio. */
  nota.textContent = texto;
  const cuerpo = tarjeta.querySelector(".pieza-cuerpo");
  (cuerpo || tarjeta).prepend(nota);
}
async function guardarEditorAviso() {
  if (!validarEditorAviso()) return;
  const regla = reglaDesdeEditorAviso();
  /* Duplicada avisada en el editor con ir a ella: misma
     ventana y condición entre las reglas de esta cifra. El
     servidor sigue rechazando la gemela si algo se escapa. */
  const personales = new Set(
    (editorAviso.contexto || {}).columnas_personales || []);
  const clave = (r) => {
    const condicion = { ...r.condicion };
    if (condicion.tipo === "umbral") delete condicion.unidad;
    if (condicion.umbral !== undefined) {
      condicion.umbral = Number(condicion.umbral);
    }
    if (condicion.umbral_importancia) {
      condicion.umbral_importancia =
        Number(condicion.umbral_importancia);
    }
    if (condicion.fuentes) {
      condicion.fuentes = [...condicion.fuentes].sort();
    }
    /* La entidad personal viaja tapada en la lista y real en la
       frase nueva: sin normalizar, la duplicada personal no se
       detectaba en el editor y no salía «ir a ese aviso»
. */
    if (condicion.entidad_valor !== null &&
        condicion.entidad_valor !== undefined &&
        (personales.has(condicion.columna_entidad) ||
         condicion.entidad_valor === "(dato personal oculto)")) {
      condicion.entidad_valor = "(dato personal oculto)";
    }
    return JSON.stringify({ ventana: r.ventana, condicion });
  };
  const duplicada = ((editorAviso.contexto || {})
    .reglas_de_esta_cifra || []).find((payload) =>
      payload.id !== editorAviso.editandoId &&
      clave(payload.regla) === clave(regla));
  if (duplicada) {
    const caja = $("aviso-editor-error");
    caja.innerHTML = "Ya existe un aviso igual: «" +
      escapar(duplicada.frase || "") + "» No se ha creado una " +
      "gemela. Cambia la cifra o " +
      '<button type="button" class="boton secundario" ' +
      'id="aviso-ir-duplicada">ir a ese aviso</button>';
    caja.hidden = false;
    anunciar("Ya existe un aviso igual; no se ha creado una gemela.");
    const ir = $("aviso-ir-duplicada");
    if (ir) {
      ir.addEventListener("click", () =>
        cargarReglaEnEditorAviso(duplicada.id));
      ir.focus({ preventScroll: true });
    }
    return;
  }
  const boton = $("aviso-editor-guardar");
  /* Aria-disabled y no
     disabled; el foco visible se queda en el botón durante la
     espera, no cae a BODY hasta el finally. */
  if (boton.getAttribute("aria-disabled") === "true") return;
  boton.setAttribute("aria-disabled", "true");
  let avisoGuardado = false;
  try {
    /* Primer aviso en panel de arranque sin guardar:
       se guarda primero el panel tal cual se ve —declarado en
       el editor— y el aviso nace ligado a su id real; si ese
       guardado falla, no se crea aviso y se dice. */
    if (PD.panel && editorAviso.origenPanelId === undefined &&
        (!PD.panel.guardado ||
        (PD.editando && PD.sucioSesion))) {
      const panelOk = await asegurarPanelGuardado();
      if (!panelOk) {
        errorEditorAviso("No se ha podido guardar primero este " +
          "panel, así que no se ha creado el aviso. Tu frase " +
          "sigue puesta: vuelve a pulsar «Crear aviso» cuando " +
          "el panel se pueda guardar.");
        return;
      }
    }
    const notaPanel = $("aviso-panel-sin-guardar");
    if (notaPanel) notaPanel.remove();
    const reglaGuardada = reglaDesdeEditorAviso();
    const respuesta = editorAviso.editandoId
      ? await apiJson(rutaAvisos("/reglas/" +
          encodeURIComponent(editorAviso.editandoId)), "PUT",
          { regla: reglaGuardada })
      : await apiJson(rutaAvisos("/reglas"), "POST",
          { regla: reglaGuardada });
    const texto = (respuesta.declaracion ||
      respuesta.cambio_declarado || "Aviso guardado.") +
      (respuesta.frase ? " «" + respuesta.frase + "»" : "") +
      " Queda en el centro de avisos de la barra, con su " +
      "cuenta al día.";
    const resultado = $("aviso-editor-resultado");
    resultado.textContent = texto;
    resultado.hidden = false;
    notaEnPiezaAviso(texto);
    editorAviso.editandoId = respuesta.id;
    editorAviso.estadoEditando = respuesta.estado;
    boton.textContent = "Guardar cambios";
    await refrescarContextoEditorAviso();
    refrescarChipAvisos(false);
    /* Anuncio una sola vez por la región viva: el resultado visible ya no lleva
       role=status ni recibe el foco, y la nota en la pieza
       tampoco anuncia. El foco va visible a «Guardar
       cambios» en el pie del diálogo, con el resultado
       justo encima. */
    avisoGuardado = true;
    anunciar(texto);
  } catch (error) {
    errorEditorAviso(error.message ||
      "No se ha podido guardar el aviso; no se ha guardado nada.");
  } finally {
    boton.removeAttribute("aria-disabled");
    const dialogoAviso = $("dialogo-aviso-editor");
    if (avisoGuardado && dialogoAviso && dialogoAviso.open) {
      enfocarVisible(boton);
    } else if (dialogoAviso && dialogoAviso.open &&
        (!document.activeElement ||
         document.activeElement === document.body)) {
      /* Guarda anti-BODY dentro del diálogo: vuelve a
         «Guardar cambios». */
      enfocarVisible(boton);
    }
  }
}
function htmlNoAlertableAviso(pieza) {
  const alertables = piezas().filter(esAlertableAviso);
  return "<p>«" + escapar(pieza.titulo) + "» todavía no puede " +
    "vigilarse con un aviso: de momento avisan los indicadores " +
    "(una cifra de una salida). Gráficos, tablas, textos, " +
    "filtros y piezas manuales o del banco no avisan en esta " +
    "versión, y no se finge que sí.</p>" +
    (alertables.length
      ? "<p>Crea el aviso desde uno de estos indicadores:</p>" +
        '<div class="fila-botones">' + alertables.map((otra) =>
          '<button type="button" class="boton secundario" ' +
          'data-aviso-desde="' + escapar(otra.id) + '">' +
          escapar(otra.titulo) + "</button>").join("") + "</div>"
      : "<p>Este panel no tiene indicadores de una salida: " +
        "añade uno y crea el aviso desde él.</p>");
}
async function abrirEditorAviso(piezaId, boton) {
  const pieza = piezaPorId(piezaId);
  const dialogo = $("dialogo-aviso-editor");
  if (!pieza || !dialogo) return;
  cerrarMenus();
  const procedencia = $("dashboard-procedencia-flotante");
  if (procedencia) procedencia.hidden = true;
  flotanteProcedenciaModo = null;
  editorAviso.focoPrevio = boton || document.activeElement;
  editorAviso.desdeCentro = false;
  editorAviso.origenPanelId = undefined;
  editorAviso.origenPiezaId = undefined;
  editorAviso.pieza = pieza;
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
  if (!esAlertableAviso(pieza)) {
    editorAviso.receta = null;
    $("aviso-editor-titulo").textContent = "Avisarme cuando…";
    $("aviso-editor-cuerpo").innerHTML = htmlNoAlertableAviso(pieza);
    guardar.hidden = true;
    $("aviso-editor-cuerpo")
      .querySelectorAll("[data-aviso-desde]").forEach((nodo) =>
        nodo.addEventListener("click", () =>
          abrirEditorAviso(nodo.dataset.avisoDesde,
            editorAviso.focoPrevio)));
    if (!dialogo.open) dialogo.showModal();
    $("aviso-editor-titulo").focus({ preventScroll: true });
    anunciar("Esta pieza todavía no puede vigilarse con un aviso; " +
      "se declara qué cifras pueden avisar.");
    return;
  }
  guardar.hidden = false;
  guardar.textContent = "Crear aviso";
  const receta = { ...recetaPieza(pieza) };
  editorAviso.receta = receta;
  editorAviso.salidaId = receta.salida_id || definicion().salida_id;
  const congelado = recorteCongeladoDePieza(pieza);
  editorAviso.recorte = congelado.recorte;
  editorAviso.cruceNoRecorta = congelado.cruceNoRecorta;
  /* Título de cifra solo si es nombre de negocio corto puesto a
     mano; una pregunta no entra en la frase como sujeto. */
  editorAviso.tituloCifra = receta.titulo_manual &&
    pieza.titulo && !pieza.titulo.includes("?")
    ? pieza.titulo : null;
  editorAviso.contexto = null;
  $("aviso-editor-titulo").textContent = "Avisarme cuando…";
  $("aviso-editor-cuerpo").innerHTML = htmlEditorAviso();
  enlazarCamposEditorAviso();
  if (!dialogo.open) dialogo.showModal();
  $("aviso-editor-titulo").focus({ preventScroll: true });
  anunciar("Editor de aviso abierto para «" + pieza.titulo +
    "». Cancelar o Escape no guarda nada.");
  try {
    await refrescarContextoEditorAviso();
    /* Columnas de entidad y fuentes llegan con el contexto: se
       repinta el cuerpo conservando lo ya escrito si la persona
       fue más rápida que la red. */
    const escrito = {
      umbral: ($("aviso-umbral") || {}).value || "",
      familia: familiaEditorAviso(),
    };
    if (!editorAviso.editandoId) {
      $("aviso-editor-cuerpo").innerHTML = htmlEditorAviso();
      enlazarCamposEditorAviso();
      if (escrito.umbral) $("aviso-umbral").value = escrito.umbral;
      document.querySelectorAll('input[name="aviso-familia"]')
        .forEach((radio) => {
          radio.checked = radio.value === escrito.familia;
        });
      pintarFamiliaEditorAviso();
      /* Repintar el cuerpo borra la lista ya pintada: se vuelve
         a pintar desde el contexto recién leído. */
      pintarReglasEditorAviso();
    }
    pedirPropuestaEditorAviso();
    programarPreviaEditorAviso();
  } catch (error) {
    errorEditorAviso(error.message ||
      "No se ha podido preparar el editor de aviso.");
  }
}
function enlazarCamposEditorAviso() {
  document.querySelectorAll('input[name="aviso-familia"]')
    .forEach((radio) => radio.addEventListener("change", () => {
      /* La propuesta puesta en la frase es de su familia: al
         cambiar, no se arrastra con otro significado. Lo escrito a mano se
         conserva tal cual. */
      const campo = $("aviso-umbral");
      if (campo && campo.value &&
          campo.value ===
            editorAviso.propuestaValores["aviso-umbral"] &&
          radio.value !== "umbral") {
        campo.value = "";
        delete editorAviso.propuestaValores["aviso-umbral"];
        anunciar("La cifra propuesta era para avisar si la " +
          "cantidad baja o sube de ella; para esta otra " +
          "condición pon tú la cifra.");
      }
      pintarFamiliaEditorAviso();
      pedirPropuestaEditorAviso();
      programarPreviaEditorAviso();
    }));
  for (const id of ["aviso-comparador", "aviso-ventana",
                    "aviso-unidad", "aviso-columna-entidad"]) {
    const campo = $(id);
    if (campo) campo.addEventListener("change", () => {
      /* Cambiar comparación, periodo o columna cambia la
         propuesta: la anterior puesta y no tocada se retira
         para que nazca la nueva; lo escrito a mano se queda. */
      if (id !== "aviso-unidad") {
        for (const campoId of ["aviso-umbral",
                               "aviso-importancia"]) {
          const cifra = $(campoId);
          if (cifra && cifra.value &&
              cifra.value ===
                editorAviso.propuestaValores[campoId]) {
            cifra.value = "";
            delete editorAviso.propuestaValores[campoId];
          }
        }
      }
      pedirPropuestaEditorAviso();
      programarPreviaEditorAviso();
    });
  }
  for (const id of ["aviso-umbral", "aviso-persistencia",
                    "aviso-importancia", "aviso-periodos",
                    "aviso-entidad-valor"]) {
    const campo = $(id);
    if (campo) campo.addEventListener("input", () => {
      /* Tocar la cifra la hace tuya: ya no es la propuesta
         arrastrada y cambiar de familia no la borra. */
      if ((id === "aviso-umbral" || id === "aviso-importancia") &&
          campo.value !== editorAviso.propuestaValores[id]) {
        delete editorAviso.propuestaValores[id];
      }
      programarPreviaEditorAviso();
    });
  }
  document.querySelectorAll('input[name="aviso-ausencia-modo"]')
    .forEach((radio) => radio.addEventListener("change",
      programarPreviaEditorAviso));
  const sinSilencio = $("aviso-sin-silencio");
  if (sinSilencio) sinSilencio.addEventListener("change", () => {
    $("aviso-silencio-desde").disabled = sinSilencio.checked;
    $("aviso-silencio-hasta").disabled = sinSilencio.checked;
  });
}
function enlazarEditorAviso() {
  const dialogo = $("dialogo-aviso-editor");
  if (!dialogo || dialogo.dataset.enlazado) return;
  dialogo.dataset.enlazado = "1";
  /* El ciclo nativo del modal
     pasaba por BODY sin contorno cada vuelta. Misma trampa
     que el centro de avisos: Tab/Shift+Tab entre controles
     reales, envolviendo, foco siempre visible. Vive en el
     documento: si el foco ya está en BODY, el keydown no
     llega al diálogo; solo actúa con este diálogo abierto. */
  document.addEventListener("keydown",
    (evento) => tabularSinSaltoEn(dialogo, evento));
  $("aviso-editor-guardar").addEventListener("click",
    guardarEditorAviso);
  $("aviso-editor-cancelar").addEventListener("click", () => {
    dialogo.close();
  });
  dialogo.addEventListener("close", async () => {
    clearTimeout(editorAviso.temporizador);
    editorAviso.secuencia += 1;
    editorAviso.secuenciaPropuesta += 1;
    anunciar("Editor de aviso cerrado; cancelar no guarda nada " +
      "de lo no guardado.");
    if (editorAviso.desdeCentro) {
      editorAviso.desdeCentro = false;
      try { await refrescarCentroAvisos(); } catch (e) { /* declarado */ }
      const centro = $("dialogo-centro-avisos");
      if (centro && centro.open) {
        $("centro-avisos-titulo").focus({ preventScroll: true });
        return;
      }
    }
    devolverFocoSinCaerEnBody(editorAviso.focoPrevio,
      editorAviso.pieza
        ? '[data-aviso-pieza="' +
          CSS.escape(editorAviso.pieza.id) + '"]' : null);
  });
}


/* ---------- Centro de avisos B + chip ----------
   Visual elegida: chip en la barra con la cuenta
   verdadera («1 aviso: ticket medio»), centro con tarjetas
   semáforo (qué ha pasado, cuánto vale, umbral, desde cuándo y
   frescura), «Ver en el panel» reaplicando el recorte fijo
   declarado con deshacer, visto/posponer/ajustar desde el
   propio aviso y «Avisos que vigilas». añade la
   tarjeta de resumen diario de lo menor y el silencio del
   proyecto (ordena el chip, nunca esconde el centro).
   El cliente solo presenta: cuenta, resumen, tarjetas y
   estados salen del servidor; aquí
   no se calcula ningún aviso. añade histórico y registro
   con retención de 13 meses en el propio centro. Sin correo
   y. La alerta generada de salud y el
   chip de fuente tarde conviven sin contarse dos veces. */
const centroAvisos = {
  datos: null, focoPrevio: null, secuencia: 0,
  cuentaAnunciada: null, proyectoId: null,
  confirmandoBorrarId: null, deshacerToken: null,
  deshacerProyectoId: null,
  vistaAnterior: null, temporizadorChip: null,
  historicoFiltro: "todos", historicoDatos: null,
};
function pintarChipAvisos(chip) {
  const boton = $("dashboard-avisos-chip");
  if (!boton || !chip) return;
  boton.textContent = chip.texto;
  boton.className = "boton secundario chip-avisos nivel-" +
    (chip.nivel || "verde");
  boton.setAttribute("aria-label", chip.texto +
    ". Abrir el centro de avisos");
}
async function refrescarChipAvisos(anunciarSiSube) {
  /* Al entrar y tras cada acción: la cuenta sale del servidor,
     sin robar el foco ni tapar nada si llega un aviso nuevo
     con el panel abierto: solo cambia el chip y se
     anuncia. */
  if (!estado.proyectoId) return;
  const proyectoId = estado.proyectoId;
  const secuencia = ++centroAvisos.secuencia;
  try {
    const datos = await api(rutaAvisos("/centro"));
    if (secuencia !== centroAvisos.secuencia ||
        estado.proyectoId !== proyectoId) return;
    centroAvisos.datos = datos;
    centroAvisos.proyectoId = proyectoId;
    pintarChipAvisos(datos.chip);
    /*Lo menor suelto no se anuncia uno a uno; se
       anuncia lo urgente, lo empeorado y el resumen agrupado
       una sola vez (también al terminar el silencio). */
    const cuenta = datos.chip.cuenta_anunciable !== undefined
      ? datos.chip.cuenta_anunciable : datos.chip.cuenta;
    if (anunciarSiSube && centroAvisos.cuentaAnunciada !== null &&
        cuenta > centroAvisos.cuentaAnunciada &&
        datos.chip.anuncio_texto) {
      anunciar(datos.chip.anuncio_texto +
        ". Está en el centro de avisos, en la barra del panel.");
    }
    centroAvisos.cuentaAnunciada = cuenta;
  } catch (error) { /* el chip conserva su última verdad */ }
}
function arrancarSondeoChipAvisos() {
  /* Aviso nuevo con el panel abierto: el chip se
     actualiza solo cada pocos segundos y se anuncia si la
     cuenta sube, sin mover el foco ni tapar controles. Solo
     repinta el texto del chip; con el centro abierto no se
     toca lo que se está mirando, y con la pestaña oculta no
     se pide nada. La cuenta sigue saliendo del servidor. */
  if (centroAvisos.temporizadorChip) return;
  centroAvisos.temporizadorChip = setInterval(() => {
    if (!estado.proyectoId || document.hidden) return;
    const dialogo = $("dialogo-centro-avisos");
    if (dialogo && dialogo.open) return;
    if (!$("dashboard-avisos-chip")) return;
    refrescarChipAvisos(true);
  }, 5000);
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden && estado.proyectoId) {
      refrescarChipAvisos(true);
    }
  });
  window.addEventListener("focus", () => {
    if (estado.proyectoId) refrescarChipAvisos(true);
  });
}
function htmlTarjetaCentro(tarjeta) {
  const esFuente = tarjeta.tipo === "fuente";
  const cifra = tarjeta.cifra_texto
    ? "<p><strong>" + (tarjeta.no_evaluable
        ? "Última cifra conocida " : "Ahora vale ") +
      escapar(tarjeta.cifra_texto) +
      "</strong>" +
      (tarjeta.umbral_texto
        ? " (avisa al pasar de " + escapar(tarjeta.umbral_texto) + ")"
        : "") +
      (tarjeta.periodo
        ? " en " + escapar(tarjeta.periodo) : "") + ".</p>"
    : "";
  const desde = tarjeta.desde_cuando
    ? "<p>Desde cuándo: " + escapar(tarjeta.desde_cuando) +
      " (abierto el " + escapar(tarjeta.abierta_texto || "") + ").</p>"
    : "<p>Abierto el " + escapar(tarjeta.abierta_texto || "") + ".</p>";
  const acciones = [];
  if (esFuente) {
    acciones.push('<button type="button" class="boton secundario" ' +
      'data-centro-fuentes="' + escapar(tarjeta.id) +
      '">Ver fuentes</button>');
  } else if (tarjeta.ver_en_panel) {
    acciones.push('<button type="button" class="boton secundario" ' +
      'data-centro-ver="' + escapar(tarjeta.id) +
      '">Ver en el panel</button>');
  }
  if (tarjeta.no_evaluable) {
    /* No cuenta ni se presenta como aviso de hoy:
       sin visto/posponer que fingir; ajustar sigue en su fila
       de «Avisos que vigilas» si la regla se puede editar. */
  } else if (tarjeta.estado_presentacion === "visto" ||
      tarjeta.estado_presentacion === "pospuesto") {
    acciones.push('<button type="button" class="boton secundario" ' +
      'data-centro-deshacer="' + escapar(tarjeta.id) +
      '">Deshacer</button>');
  } else {
    acciones.push('<button type="button" class="boton secundario" ' +
      'data-centro-visto="' + escapar(tarjeta.id) +
      '">Visto</button>');
    acciones.push('<button type="button" class="boton secundario" ' +
      'data-centro-posponer="manana" data-centro-episodio="' +
      escapar(tarjeta.id) + '">Posponer hasta mañana</button>');
    acciones.push('<button type="button" class="boton secundario" ' +
      'data-centro-posponer="semana" data-centro-episodio="' +
      escapar(tarjeta.id) + '">Posponer una semana</button>');
  }
  if (!tarjeta.regla_corrupta) {
    acciones.push('<button type="button" class="boton secundario" ' +
      'data-centro-ajustar="' + escapar(tarjeta.regla_id) +
      '">Ajustar aviso</button>');
  }
  return '<article class="centro-aviso-tarjeta nivel-' +
    escapar(tarjeta.nivel) + '" data-centro-tarjeta="' +
    escapar(tarjeta.id) + '">' +
    '<div class="centro-aviso-cabecera">' +
    '<span class="centro-aviso-nivel">' +
    escapar(tarjeta.nivel_texto) + ":</span> <strong>" +
    escapar(tarjeta.titulo_corto) + "</strong></div>" +
    "<p>" + escapar(tarjeta.declaracion || "") + "</p>" +
    cifra + desde +
    (tarjeta.frase
      ? '<p class="suave">«' + escapar(tarjeta.frase) + "»</p>" : "") +
    "<p>Frescura: " + escapar(tarjeta.frescura_texto || "") +
    " Última comprobación: " +
    escapar(tarjeta.ultima_comprobacion_texto || "") + ".</p>" +
    "<p><strong>" + escapar(tarjeta.presentacion_texto || "") +
    "</strong></p>" +
    '<div class="fila-botones">' + acciones.join("") + "</div>" +
    "</article>";
}
