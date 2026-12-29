"use strict";
/* Detalle de fuentes e historial de cargas al
   pulsar el reloj (y «De dónde sale» de la cabecera abre el mismo
   panel: una sola verdad). añade el editor de cadencia
   declarada por fuente y el chip de tarde abre este mismo
   panel. Sin actualizar/recargar, sin borrar ni restaurar
   cargas. Abrir no hace peticiones ni ejecuta nada; solo guardar
   una cadencia pide al servidor, y no recarga ni ejecuta. */
const VIA_FUENTE = {
  archivo: "la trajiste tú, a mano, desde un archivo",
  base_datos: "desde una tabla de tu base de datos",
  api: "desde una API",
  url: "desde una dirección web",
  sheets: "desde una hoja de Sheets",
  foto: "foto fija de una salida, no se actualiza",
};
function filasAvisosLlano(numFilas, avisoTotal) {
  const filas = Number(numFilas || 0).toLocaleString("es-ES") +
    (Number(numFilas || 0) === 1 ? " fila" : " filas");
  const avisos = Number(avisoTotal || 0);
  if (!avisos) return filas + " · sin avisos de tipos";
  return filas + " · " + avisos.toLocaleString("es-ES") +
    (avisos === 1 ? " aviso" : " avisos") +
    " (valores que no encajan con el tipo detectado de su columna)";
}
function cadenciaFuenteHtml(fuente, indice, ahora) {
  /* Cadencia declarada editable en el detalle.
     La foto no admite cadencia (no se actualiza). La propuesta
     del historial solo rellena el editor: guardar es el acto de
     confirmación de la persona, nunca se aplica sola. */
  if (fuente.origen === "foto") return "";
  const dias = Number.isInteger(fuente.cadencia_dias)
    ? fuente.cadencia_dias : null;
  const llegada = fuente.llegada_en
    ? Date.parse(fuente.llegada_en) : NaN;
  let html = '<div class="cadencia-fuente" data-cadencia-fuente="' +
    indice + '">';
  if (dias) {
    html += "<p><strong>Cadencia declarada:</strong> esperas datos " +
      "nuevos " + escapar(cadenciaLlana(dias)) + ".";
    if (!Number.isNaN(llegada) && llegada <= ahora) {
      const esperada = llegada + dias * 86400000;
      html += fuenteTarde(fuente, ahora)
        ? " <strong>Llega tarde:</strong> se esperaba hacia el " +
          escapar(momentoMadridLlano(esperada)) +
          " y la última vez fue el " +
          escapar(momentoMadridLlano(llegada)) + "."
        : " La próxima se espera hacia el " +
          escapar(momentoMadridLlano(esperada)) + ".";
    } else if (Number.isNaN(llegada)) {
      html += " Aún sin cargar: la cuenta empieza con la " +
        "primera carga.";
    }
    html += "</p>";
  } else {
    html += "<p>Sin cadencia declarada: esta fuente no avisará " +
      "de que llega tarde.</p>";
    if (Number.isInteger(fuente.cadencia_propuesta_dias)) {
      html += "<p>Por tu historial (" +
        Number(fuente.cadencia_propuesta_cargas || 0)
          .toLocaleString("es-ES") +
        " cargas) sueles cargarla " +
        escapar(cadenciaLlana(fuente.cadencia_propuesta_dias)) +
        ". Si te encaja, confírmala: " +
        '<button type="button" class="boton secundario" ' +
        'data-cadencia-propuesta="' + indice + '" data-dias="' +
        fuente.cadencia_propuesta_dias + '">Usar la propuesta (' +
        escapar(cadenciaLlana(fuente.cadencia_propuesta_dias)) +
        ")</button> y pulsa «Guardar cadencia».</p>";
    }
  }
  const esN = dias !== null && dias !== 1 && dias !== 7 && dias !== 30;
  const opcion = (valor, texto, marcada) =>
    '<option value="' + valor + '"' +
    (marcada ? " selected" : "") + ">" + texto + "</option>";
  html += '<label>Espero datos nuevos cada… ' +
    '<select data-cadencia-select="' + indice + '" ' +
    'aria-label="Cadencia esperada de «' +
    escapar(fuente.nombre || "Fuente") + '">' +
    opcion("", "sin cadencia (no avisar)", dias === null) +
    opcion("1", "cada día", dias === 1) +
    opcion("7", "cada semana", dias === 7) +
    opcion("30", "cada mes (30 días)", dias === 30) +
    opcion("n", "cada N días…", esN) +
    "</select></label> " +
    '<label data-cadencia-dias-zona="' + indice + '"' +
    (esN ? "" : " hidden") + '>N = ' +
    '<input type="number" min="1" max="365" step="1" ' +
    'data-cadencia-dias="' + indice + '" value="' +
    (esN ? dias : "") + '" aria-label="Número de días de la ' +
    'cadencia de «' + escapar(fuente.nombre || "Fuente") +
    '"> días</label> ' +
    '<button type="button" class="boton secundario" ' +
    'data-cadencia-guardar="' + indice + '">Guardar cadencia</button>' +
    '<p class="cadencia-error" data-cadencia-error="' + indice +
    '" role="alert" hidden></p></div>';
  return html;
}
function detalleFuentesHtml(contexto) {
  const reloj = (contexto && contexto.reloj) || {};
  const fuentes = reloj.fuentes || contexto.fuentes || [];
  const ahora = Date.now();
  const ejecutado = reloj.ejecutado_en
    ? Date.parse(reloj.ejecutado_en) : NaN;
  /* Sin ejecutar se declara también por fuente:
     su carga aún no está en ninguna cifra, y el historial no la
     marca vigente. */
  const sinEjecutar = Number.isNaN(ejecutado);
  const partes = [];
  if (contexto.procedencia) {
    partes.push("<p>" + escapar(contexto.procedencia) + "</p>");
  }
  if (!fuentes.length) {
    partes.push("<p>Esta salida no tiene fuentes alimentadoras " +
      "conectadas en el lienzo, así que no hay llegadas que " +
      "enseñar.</p>");
  }
  for (const [indiceFuente, fuente] of fuentes.entries()) {
    const nombre = fuente.nombre || "Fuente";
    const via = VIA_FUENTE[fuente.origen] || "desde su origen";
    const llegada = fuente.llegada_en
      ? Date.parse(fuente.llegada_en) : NaN;
    let html = '<section class="detalle-fuente"><h4>«' +
      escapar(nombre) + "»</h4><p>" + escapar(via) +
      (fuente.de_donde
        ? ": " + escapar(fuente.de_donde) + "." : ".") + "</p>";
    if (fuente.sin_cargar || Number.isNaN(llegada)) {
      html += "<p><strong>Aún sin cargar:</strong> todavía no ha " +
        "llegado ningún dato de esta fuente, así que no hay fecha, " +
        "filas ni historial que enseñar.</p>";
      if (sinEjecutar) {
        html += "<p>La salida aún no se ha ejecutado, así que " +
          "aún no hay cifras de esta fuente.</p>";
      }
    } else {
      html += "<p><strong>Última carga:</strong> llegó el " +
        escapar(momentoMadridLlano(llegada)) +
        (llegada <= ahora
          ? " (" + escapar(haceLlano((ahora - llegada) / 1000)) + ")"
          : "") + " · " +
        escapar(filasAvisosLlano(fuente.num_filas,
          fuente.aviso_total)) + ".</p>";
      if (llegada > ahora) {
        html += "<p>Esa llegada tiene fecha futura: revisa el " +
          "reloj del equipo.</p>";
      } else if (!sinEjecutar && llegada > ejecutado &&
          !fuente.recarga_identica) {
        html += "<p>Llegó después de la última ejecución, así que " +
          "este dato nuevo aún no está en las cifras que se ven.</p>";
      }
      if (sinEjecutar) {
        html += "<p>La salida aún no se ha ejecutado, así que " +
          "esta carga aún no está en ninguna cifra.</p>";
      }
      if (fuente.recarga_identica) {
        html += "<p>La última recarga era idéntica a la anterior, " +
          "así que los datos no han cambiado.</p>";
      }
      if (fuente.origen === "foto") {
        html += "<p>Es una foto fija: no se actualiza ni se puede " +
          "volver a cargar; su historial no son recargas vivas.</p>";
      }
    }
    const clase = claseReconsulta(fuente);
    if (clase === "archivo") {
      html += "<p>Es un archivo: «Actualizar ahora» no lo trae; " +
        "vuelve a cargarlo en «2 · Llegada de datos» si hay uno " +
        "nuevo.</p>";
    } else if (clase === "contrasena" && fuente.llave_guardada) {
      html += "<p>«Actualizar ahora» y la pasada automática la " +
        "traen con su llave guardada, sin pedirla.</p>";
    } else if (clase === "contrasena") {
      html += "<p>«Actualizar ahora» te pedirá su contraseña en " +
        "el momento para traerla; si guardas su llave en " +
        "Ajustes, «Llaves de fuentes», la pasada automática la " +
        "traerá sola.</p>";
    } else if (clase === "directa") {
      html += "<p>«Actualizar ahora» la vuelve a traer desde " +
        "su origen y después recalcula.</p>";
    } else if (clase === "no_en_servidor") {
      html += "<p>Es una base de datos de archivo: en el " +
        "servicio web no se conecta a archivos del servidor, " +
        "así que «Actualizar ahora» la declara y no la intenta.</p>";
    }
    html += cadenciaFuenteHtml(fuente, indiceFuente, ahora);
    const historial = fuente.historial || [];
    const total = Number(fuente.historial_total ?? historial.length);
    if (!total) {
      html += "<p>Historial de cargas: vacío, sin ninguna carga " +
        "registrada.</p>";
    } else {
      html += "<p><strong>Historial de cargas</strong> (de la más " +
        "reciente a la más antigua" +
        (total > historial.length
          ? "; se enseñan las " + historial.length +
            " más recientes de " + total.toLocaleString("es-ES")
          : "") + "):</p>" +
        (total === 1
          ? "<p>Solo consta esta carga; no hay cargas " +
            "anteriores.</p>" : "") +
        '<ul class="historial-cargas">' + historial.map((carga) => {
          const fecha = Date.parse(carga.fecha);
          return "<li>" + (carga.es_ultima
            ? (sinEjecutar
              ? "<strong>Última carga:</strong> "
              : "<strong>Última carga (la vigente):</strong> ")
            : "Carga anterior: ") +
            escapar(Number.isNaN(fecha)
              ? String(carga.fecha || "")
              : momentoMadridLlano(fecha)) + " · " +
            escapar(filasAvisosLlano(carga.num_filas,
              carga.aviso_total)) + ".</li>";
        }).join("") + "</ul>";
    }
    html += "</section>";
    partes.push(html);
  }
  const retencion = Number(reloj.retencion_cargas || 0);
  partes.push('<p class="suave">' + (retencion > 0
    ? "Retención configurada: se conservan las " + retencion +
      (retencion === 1 ? " carga más reciente" : " cargas más recientes") +
      " de cada fuente y las anteriores se purgan al recargar."
    : "Se conservan todas las cargas de cada fuente: el historial " +
      "no se purga.") + "</p>");
  /* Histórico de fotos del panel dentro del mismo
     detalle. Se rellena al abrir (lectura; no ejecuta ni
     recarga nada) y comparar contra una foto vive aquí dentro:
     la cabecera y el reloj siguen diciendo la frescura viva. */
  partes.push(historicoFotosPlaceholderHtml());
  return partes.join("");
}
let historicoFotosSeq = 0;
let comparacionFotoAbierta = null;
let historicoFocoPendiente = null;
function historicoFotosPlaceholderHtml() {
  const nombre = (PD.panel && PD.panel.nombre) || "Panel";
  return '<section class="historico-fotos" data-historico-fotos>' +
    "<h4>Histórico del panel «" + escapar(nombre) + "»</h4>" +
    "<p>Cargando las fotos históricas…</p></section>";
}
function rutaFotosPanel() {
  return rutaPaneles() + "/" + encodeURIComponent(PD.panel.id) +
    "/fotos";
}
function cifraFotoLlana(cifra, resumen) {
  if (cifra && cifra.valor_formateado) {
    return cifra.valor_formateado +
      (cifra.etiqueta ? " (" + cifra.etiqueta + ")" : "");
  }
  if (cifra && typeof cifra.valor === "number") {
    return String(cifra.valor) +
      (cifra.etiqueta ? " (" + cifra.etiqueta + ")" : "");
  }
  return resumen || "sin cifra única";
}
function historicoFotosHtml(datos) {
  const panel = datos.panel || {};
  const fotos = datos.fotos || [];
  let html = "<h4>Histórico del panel «" +
    escapar(panel.nombre || "") + "»</h4>" +
    "<p>Fotos fechadas e inmutables de este panel (definición, " +
    "agregados y procedencia de ese momento) para comparar tal " +
    "como se vio, aunque el origen se corrija después. No " +
    "sustituyen a la cifra viva ni restauran el panel.</p>" +
    "<p>" + escapar((datos.automatica || {}).texto || "") + "</p>" +
    "<p>" + escapar(datos.limite_automatica || "") + "</p>" +
    "<p>" + escapar((datos.retencion || {}).texto || "") + "</p>" +
    "<p>" + escapar((datos.limites || {}).texto || "") + "</p>" +
    '<button type="button" class="boton secundario" ' +
    'data-que-promete="1">Qué promete ETLMaster</button>';
  if (Number(panel.num_piezas || 0) > 0) {
    html += '<button type="button" class="boton" ' +
      'data-guardar-foto-hoy>Guardar foto de hoy del panel «' +
      escapar(panel.nombre || "") + "»</button>";
  } else {
    html += '<button type="button" class="boton" disabled ' +
      'data-guardar-foto-hoy>Guardar foto de hoy del panel «' +
      escapar(panel.nombre || "") + "»</button>" +
      "<p>Este panel no tiene piezas: añade alguna antes de " +
      "guardar su foto de hoy.</p>";
  }
  html += '<p data-historico-mensaje role="status"></p>';
  if (!fotos.length) {
    html += "<p>Todavía no hay fotos guardadas de este panel: el " +
      "histórico nace vacío. Guarda la foto de hoy o espera al " +
      "cierre del periodo de comparación.</p>";
  } else {
    html += '<ul class="lista-fotos-panel">' + fotos.map((foto) => {
      const procedencia = foto.procedencia || {};
      const salidas = (procedencia.salidas || []).map((salida) =>
        "<p>Salida «" + escapar(salida.salida || "") + "» · " +
        escapar(salida.periodo || "") + " · " +
        escapar(salida.frescura || "") + "</p>" +
        (salida.fuentes || []).map((fuente) =>
          "<p>Fuente «" + escapar(fuente.nombre || "") + "»" +
          (fuente.de_donde
            ? ": " + escapar(fuente.de_donde) : "") +
          (fuente.llegada_en
            ? " · llegó el " +
              escapar(momentoMadridLlano(Date.parse(fuente.llegada_en)))
            : " · aún sin cargar") + ".</p>").join("")
      ).join("");
      const piezas = (foto.piezas || []).map((pieza) =>
        "<li>«" + escapar(pieza.titulo || "") + "»: " +
        escapar(cifraFotoLlana(pieza.cifra, pieza.resumen)) +
        (pieza.declaracion
          ? " " + escapar(pieza.declaracion) : "") + "</li>").join("");
      return "<li><strong>" + escapar(foto.periodo_etiqueta) +
        "</strong> · foto " + escapar(foto.disparador_texto) +
        " · tomada el " + escapar(foto.tomada_texto) + " · " +
        Number(foto.num_piezas || 0) + " piezas" +
        "<p>" + escapar((foto.filtros_declarados || []).join(" · ")) +
        "</p>" +
        "<details><summary>Procedencia y cifras guardadas de " +
        "esta foto</summary>" + salidas +
        "<p>" + escapar(procedencia.nota || "") + "</p>" +
        "<ul>" + piezas + "</ul></details>" +
        '<button type="button" class="boton secundario" ' +
        'data-comparar-foto="' + escapar(foto.id) + '" ' +
        'aria-label="Comparar lo vivo de hoy con la foto de ' +
        escapar(foto.periodo_etiqueta) + " tomada el " +
        escapar(foto.tomada_texto) + '">Comparar con hoy</button>' +
        "</li>";
    }).join("") + "</ul>";
  }
  html += '<div data-comparacion-foto></div>';
  return html;
}
function comparacionFotoHtml(datos) {
  const foto = datos.foto || {};
  let html = '<section class="comparacion-foto">' +
    '<h5 tabindex="-1" data-comparacion-titulo>Comparando con ' +
    "la foto de " + escapar(foto.periodo_etiqueta || "") +
    " tomada el " + escapar(foto.tomada_texto || "") + "</h5>" +
    "<p>" + escapar(datos.declaracion || "") + "</p><ul>";
  for (const fila of datos.filas || []) {
    html += "<li><strong>«" + escapar(fila.titulo || "") +
      "»</strong>";
    if (fila.hoy) {
      html += "<p>Hoy (" + escapar(fila.hoy.periodo || "") +
        "): " + escapar(cifraFotoLlana(fila.hoy.cifra,
          fila.hoy.resumen)) + ".</p>";
    }
    if (fila.foto) {
      html += "<p>Foto (" + escapar(fila.foto.periodo || "") +
        ", tomada el " + escapar(fila.foto.tomada_texto || "") +
        "): " + escapar(cifraFotoLlana(fila.foto.cifra,
          fila.foto.resumen)) + ".</p>";
    }
    if (fila.diferencia) {
      html += "<p><strong>Diferencia hoy − foto: " +
        escapar(fila.diferencia.texto) + ".</strong></p>";
    }
    if (fila.declaracion) {
      html += "<p>" + escapar(fila.declaracion) + "</p>";
    }
    html += "</li>";
  }
  html += "</ul>" +
    '<button type="button" class="boton secundario" ' +
    'data-salir-comparacion-foto>Salir de la comparación</button>' +
    "<p>Al salir, la vista viva queda intacta, con sus filtros, " +
    "cruce y comparación como estaban.</p></section>";
  return html;
}
async function cargarHistoricoFotos(zona, opciones) {
  const seq = ++historicoFotosSeq;
  const opts = opciones || {};
  if (!PD.panel) return;
  if (!PD.panel.guardado) {
    /* Panel compuesto aún sin guardar: no se guarda en silencio
       al abrir; guardar la foto guarda antes el panel, declarado. */
    zona.innerHTML = "<h4>Histórico del panel «" +
      escapar(PD.panel.nombre || "") + "»</h4>" +
      "<p>Este panel aún no está guardado, así que todavía no " +
      "tiene histórico ni foto automática. Se conservan las " +
      "fotos de los últimos 13 meses desde su fecha de toma. " +
      "Al pulsar «Guardar foto de hoy» se guarda primero el " +
      "panel y después su foto.</p>" +
      '<button type="button" class="boton secundario" ' +
      'data-que-promete="1">Qué promete ETLMaster</button>' +
      '<button type="button" class="boton" ' +
      'data-guardar-foto-hoy>Guardar foto de hoy del panel «' +
      escapar(PD.panel.nombre || "") + "»</button>" +
      '<p data-historico-mensaje role="status"></p>' +
      '<div data-comparacion-foto></div>';
    enlazarBotonesHistorico(zona);
    return;
  }
  try {
    const datos = await api(rutaFotosPanel());
    if (seq !== historicoFotosSeq || !zona.isConnected) return;
    zona.innerHTML = historicoFotosHtml(datos);
    enlazarBotonesHistorico(zona);
    if (opts.mensaje) {
      const mensaje = zona.querySelector("[data-historico-mensaje]");
      if (mensaje) mensaje.textContent = opts.mensaje;
    }
    if (opts.enfocarGuardar) {
      const boton = zona.querySelector("[data-guardar-foto-hoy]");
      if (boton) boton.focus({ preventScroll: true });
    }
    if (comparacionFotoAbierta) {
      await mostrarComparacionFoto(zona, comparacionFotoAbierta,
        { sinFoco: true });
    }
    if (historicoFocoPendiente) {
      const destino = zona.querySelector(historicoFocoPendiente);
      historicoFocoPendiente = null;
      if (destino) destino.focus({ preventScroll: true });
    }
  } catch (error) {
    if (seq !== historicoFotosSeq || !zona.isConnected) return;
    zona.innerHTML = "<h4>Histórico del panel</h4><p>No se ha " +
      "podido cargar el histórico: " +
      escapar(detalleErrorLlano(error)) +
      " Las cifras vivas no se han tocado.</p>";
  }
}
function salirComparacionFoto(zona) {
  /* La comparación es la
     capa superior dentro del flotante de procedencia. Salir de
     ella —botón o Escape— deja la procedencia abierta y el
     foco visible en «Comparar con hoy» de esa foto. */
  const fotoId = comparacionFotoAbierta;
  if (!fotoId || !zona) return false;
  const destino = zona.querySelector("[data-comparacion-foto]");
  if (!destino || !destino.innerHTML) return false;
  comparacionFotoAbierta = null;
  destino.innerHTML = "";
  const boton = zona.querySelector(
    '[data-comparar-foto="' + CSS.escape(fotoId) + '"]');
  if (boton) enfocarVisible(boton);
  anunciar("Comparación contra la foto cerrada. La vista " +
    "viva sigue intacta.");
  return true;
}
async function mostrarComparacionFoto(zona, fotoId, opciones) {
  const opts = opciones || {};
  const destino = zona.querySelector("[data-comparacion-foto]");
  if (!destino) return;
  destino.innerHTML = "<p>Comparando con la foto…</p>";
  try {
    const datos = await api(rutaFotosPanel() + "/" +
      encodeURIComponent(fotoId) + "/comparar");
    if (!destino.isConnected) return;
    comparacionFotoAbierta = fotoId;
    destino.innerHTML = comparacionFotoHtml(datos);
    const salir = destino.querySelector(
      "[data-salir-comparacion-foto]");
    if (salir) salir.addEventListener("click", () =>
      salirComparacionFoto(zona));
    if (!opts.sinFoco) {
      const titulo = destino.querySelector(
        "[data-comparacion-titulo]");
      if (titulo) titulo.focus({ preventScroll: true });
      anunciar("Comparación contra la foto abierta. La cabecera " +
        "sigue diciendo la frescura viva de hoy.");
    }
  } catch (error) {
    if (!destino.isConnected) return;
    destino.innerHTML = "<p>No se ha podido comparar con la " +
      "foto: " + escapar(detalleErrorLlano(error)) + "</p>";
  }
}
function enlazarBotonesHistorico(zona) {
  const promete = zona.querySelector("[data-que-promete]");
  if (promete) promete.addEventListener("click", abrirQuePromete);
  const guardar = zona.querySelector("[data-guardar-foto-hoy]");
  if (guardar && !guardar.disabled) {
    guardar.addEventListener("click", async () => {
      /* Aria-disabled y no
         disabled; el foco visible se queda en el botón. */
      if (guardar.getAttribute("aria-disabled") === "true") {
        return;
      }
      guardar.setAttribute("aria-disabled", "true");
      guardar.textContent = "Guardando foto…";
      try {
        if (!await asegurarPanelGuardado()) {
          throw new Error("No se ha podido guardar el panel " +
            "antes de su foto; no se ha guardado ninguna foto.");
        }
        const respuesta = await apiJson(rutaFotosPanel(), "POST", {});
        anunciar(respuesta.anuncio || "Foto de hoy guardada.");
        await cargarHistoricoFotos(zona, {
          mensaje: respuesta.anuncio || "Foto de hoy guardada.",
          enfocarGuardar: true,
        });
      } catch (error) {
        const texto = detalleErrorLlano(error);
        const mensaje = zona.querySelector(
          "[data-historico-mensaje]");
        if (mensaje) mensaje.textContent = texto;
        anunciar(texto);
        guardar.removeAttribute("aria-disabled");
        guardar.textContent = "Guardar foto de hoy del panel «" +
          ((PD.panel && PD.panel.nombre) || "") + "»";
        guardar.focus({ preventScroll: true });
      }
    });
  }
  zona.querySelectorAll("[data-comparar-foto]")
    .forEach((boton) => boton.addEventListener("click", () =>
      mostrarComparacionFoto(zona, boton.dataset.compararFoto)));
}
function enlazarHistoricoFotos() {
  const cuerpo = $("procedencia-flotante-cuerpo");
  if (!cuerpo) return;
  const zona = cuerpo.querySelector("[data-historico-fotos]");
  if (zona) cargarHistoricoFotos(zona);
}
function abrirHistoricoPanel(boton) {
  /* Entrada al histórico también en paneles manuales o de banco,
     sin contexto de salida: misma flotante C, mismo foco/Esc. */
  const zonaFlotante = $("dashboard-procedencia-flotante");
  if (!PD.panel || !zonaFlotante) return;
  cerrarMenus();
  flotanteProcedenciaModo = { tipo: "historico" };
  focoAntesProcedencia = boton || document.activeElement;
  selectorFocoProcedencia = "[data-historico-panel]";
  $("procedencia-flotante-titulo").textContent =
    "Histórico del panel «" + PD.panel.nombre + "»";
  $("procedencia-flotante-cuerpo").innerHTML =
    historicoFotosPlaceholderHtml();
  enlazarHistoricoFotos();
  zonaFlotante.hidden = false;
  /* Sin heredar el scroll de la
     apertura anterior, «Cerrar» nacía fuera de viewport. */
  zonaFlotante.scrollTop = 0;
  posicionarFlotante(zonaFlotante, boton);
  enfocarVisible($("procedencia-flotante-cerrar"));
  anunciar("Histórico del panel abierto. Ciérralo con Esc o " +
    "con «Cerrar».");
}
function actualizarCadenciaEnMemoria(nombre, respuesta) {
  /* Todas las copias de la fuente en el payload cargado dicen lo
     mismo sin refetch del dashboard: filtros, cruce y comparación
     no se pierden por guardar una cadencia. */
  const arranque = (estado.dashboard && estado.dashboard.arranque) || {};
  const listas = [];
  const recoger = (contexto, perfil) => {
    if (contexto) {
      if (contexto.fuentes) listas.push(contexto.fuentes);
      if (contexto.reloj && contexto.reloj.fuentes) {
        listas.push(contexto.reloj.fuentes);
      }
    }
    if (perfil && perfil.fuentes_alimentadoras) {
      listas.push(perfil.fuentes_alimentadoras);
    }
  };
  recoger(arranque.contexto, arranque.perfil);
  for (const propio of Object.values(arranque.por_salida || {})) {
    if (propio) recoger(propio.contexto, propio.perfil);
  }
  for (const lista of listas) {
    for (const fuente of lista) {
      if (fuente.nombre !== nombre) continue;
      fuente.cadencia_dias = respuesta.cadencia_dias;
      fuente.cadencia_propuesta_dias =
        respuesta.cadencia_propuesta_dias;
      fuente.cadencia_propuesta_cargas =
        respuesta.cadencia_propuesta_cargas;
      fuente.tarde = fuenteTarde(fuente, Date.now());
      fuente.esperada_en = fuente.cadencia_dias && fuente.llegada_en
        ? new Date(Date.parse(fuente.llegada_en) +
            fuente.cadencia_dias * 86400000).toISOString()
        : null;
    }
  }
}
async function refrescarVerdadFuentes() {
  /* Tras guardar una cadencia, la procedencia (contexto y
     piezas) la reescribe el servidor: se refrescan solo
     contextos/perfiles y textos de procedencia, sin tocar la
     definición local (filtros, cruce y comparación intactos). */
  const tablero = await api("/api/proyectos/" +
    encodeURIComponent(estado.proyectoId) + "/dashboard");
  const arranque = estado.dashboard && estado.dashboard.arranque;
  const nuevo = tablero && tablero.arranque;
  if (!arranque || !nuevo) return;
  arranque.contexto = nuevo.contexto;
  arranque.perfil = nuevo.perfil;
  arranque.por_salida = nuevo.por_salida;
  arranque.propuestas = nuevo.propuestas;
  const procedenciaPorPieza = new Map();
  const recoger = (piezasLista) => {
    for (const pieza of piezasLista || []) {
      if (pieza && pieza.id && pieza.opciones &&
          pieza.opciones.procedencia) {
        procedenciaPorPieza.set(pieza.id, pieza.opciones.procedencia);
      }
    }
  };
  for (const panel of tablero.paneles || []) {
    recoger(panel.definicion && panel.definicion.piezas);
  }
  for (const propuesta of nuevo.propuestas || []) {
    recoger([propuesta.pieza]);
  }
  for (const propio of Object.values(nuevo.por_salida || {})) {
    for (const propuesta of (propio && propio.propuestas) || []) {
      recoger([propuesta.pieza]);
    }
  }
  for (const pieza of piezas()) {
    const texto = procedenciaPorPieza.get(pieza.id);
    if (texto && pieza.opciones) pieza.opciones.procedencia = texto;
  }
}
function enlazarCadenciaFuentes(contexto) {
  const cuerpo = $("procedencia-flotante-cuerpo");
  if (!cuerpo) return;
  const reloj = (contexto && contexto.reloj) || {};
  const fuentes = reloj.fuentes || contexto.fuentes || [];
  cuerpo.querySelectorAll("[data-cadencia-propuesta]")
    .forEach((boton) => boton.addEventListener("click", () => {
      const indice = boton.dataset.cadenciaPropuesta;
      const dias = Number(boton.dataset.dias);
      const select = cuerpo.querySelector(
        '[data-cadencia-select="' + indice + '"]');
      const entrada = cuerpo.querySelector(
        '[data-cadencia-dias="' + indice + '"]');
      const zonaDias = cuerpo.querySelector(
        '[data-cadencia-dias-zona="' + indice + '"]');
      if ([1, 7, 30].includes(dias)) {
        select.value = String(dias);
        zonaDias.hidden = true;
      } else {
        select.value = "n";
        entrada.value = String(dias);
        zonaDias.hidden = false;
      }
      const guardar = cuerpo.querySelector(
        '[data-cadencia-guardar="' + indice + '"]');
      if (guardar) guardar.focus({ preventScroll: true });
      anunciar("Propuesta puesta en el editor: pulsa «Guardar " +
        "cadencia» para confirmarla. Aún no se ha guardado nada.");
    }));
  cuerpo.querySelectorAll("[data-cadencia-select]")
    .forEach((select) => select.addEventListener("change", () => {
      const zonaDias = cuerpo.querySelector(
        '[data-cadencia-dias-zona="' +
        select.dataset.cadenciaSelect + '"]');
      if (zonaDias) zonaDias.hidden = select.value !== "n";
    }));
  cuerpo.querySelectorAll("[data-cadencia-guardar]")
    .forEach((boton) => boton.addEventListener("click", async () => {
      const indice = Number(boton.dataset.cadenciaGuardar);
      const fuente = fuentes[indice];
      if (!fuente) return;
      const error = cuerpo.querySelector(
        '[data-cadencia-error="' + indice + '"]');
      const mostrarError = (texto) => {
        if (error) { error.textContent = texto; error.hidden = false; }
        anunciar(texto);
      };
      const select = cuerpo.querySelector(
        '[data-cadencia-select="' + indice + '"]');
      let dias = null;
      if (select.value === "n") {
        const entrada = cuerpo.querySelector(
          '[data-cadencia-dias="' + indice + '"]');
        dias = Number(entrada.value);
        if (!Number.isInteger(dias) || dias < 1 || dias > 365) {
          mostrarError("La cadencia tiene que ser un número " +
            "entero de días entre 1 y 365. No se ha guardado nada.");
          entrada.focus({ preventScroll: true });
          return;
        }
      } else if (select.value !== "") {
        dias = Number(select.value);
      }
      /* Aria-disabled y no
         disabled; el foco visible se queda en el botón. */
      if (boton.getAttribute("aria-disabled") === "true") return;
      boton.setAttribute("aria-disabled", "true");
      boton.textContent = "Guardando…";
      try {
        const respuesta = await apiJson(
          "/api/proyectos/" + encodeURIComponent(estado.proyectoId) +
          "/dashboard/cadencia-fuente", "PUT", {
            salida_id: reloj.salida_id,
            nombre_fuente: fuente.nombre,
            cadencia_dias: dias,
          });
        actualizarCadenciaEnMemoria(fuente.nombre, respuesta);
        try { await refrescarVerdadFuentes(); } catch (e) { /* la cadencia ya está guardada; la procedencia se pone al día al recargar */ }
        pintarContexto();
        repintarAvisosTarde();
        tardeEnPantalla = claveTardeEnPantalla();
        const actual = arranqueActual();
        const contextoActual = (actual && actual.contexto) || contexto;
        cuerpo.innerHTML = detalleFuentesHtml(contextoActual);
        enlazarCadenciaFuentes(contextoActual);
        enlazarHistoricoFotos();
        const guardar = cuerpo.querySelector(
          '[data-cadencia-guardar="' + indice + '"]');
        if (guardar) guardar.focus({ preventScroll: true });
        anunciar(dias
          ? "Cadencia guardada: esperas datos nuevos " +
            cadenciaLlana(dias) + " de «" + fuente.nombre + "»."
          : "Cadencia quitada de «" + fuente.nombre +
            "»: ya no avisará de que llega tarde.");
      } catch (fallo) {
        boton.removeAttribute("aria-disabled");
        boton.textContent = "Guardar cadencia";
        mostrarError((fallo && fallo.message) ||
          "No se ha podido guardar la cadencia. " +
          "No se ha guardado nada.");
        boton.focus({ preventScroll: true });
      }
    }));
}
function abrirDetalleFuentes(boton) {
  const arranque = arranqueActual();
  const contexto = arranque && arranque.contexto;
  const zonaFlotante = $("dashboard-procedencia-flotante");
  if (!contexto || !zonaFlotante) return;
  cerrarMenus();
  flotanteProcedenciaModo = { tipo: "historial",
    salidaId: (contexto.reloj && contexto.reloj.salida_id) || null };
  focoAntesProcedencia = boton || document.activeElement;
  selectorFocoProcedencia = boton &&
    boton.hasAttribute("data-chip-tarde")
    ? "[data-chip-tarde]"
    : boton && boton.hasAttribute("data-reloj-llegada")
      ? "[data-reloj-llegada]" : "[data-procedencia-contexto]";
  const salida = (contexto.reloj && contexto.reloj.salida) ||
    contexto.que_se_mira || "";
  $("procedencia-flotante-titulo").textContent =
    "Fuentes e historial de cargas" +
    (salida ? " de la salida «" + salida + "»" : "");
  $("procedencia-flotante-cuerpo").innerHTML =
    detalleFuentesHtml(contexto);
  enlazarCadenciaFuentes(contexto);
  enlazarHistoricoFotos();
  zonaFlotante.hidden = false;
  /* Sin heredar el scroll de la
     apertura anterior, «Cerrar» nacía fuera de viewport. */
  zonaFlotante.scrollTop = 0;
  posicionarFlotante(zonaFlotante, boton);
  enfocarVisible($("procedencia-flotante-cerrar"));
  anunciar("Fuentes e historial de cargas abierto. " +
    "Ciérralo con Esc o con «Cerrar».");
}
function repintarHistorialFuentesAbierto() {
  /* Con el historial abierto, «Actualizar ahora» puede
     terminar (flotante no modal) y el cuerpo quedaba con la
     última carga de antes junto al resumen nuevo. Se repinta en
     sitio con el contexto ya refrescado por cargarInformes, sin
     peticiones nuevas y con el mismo HTML de siempre. Solo en
     modo historial y solo si sigue siendo la misma salida: una
     «De dónde sale» de pieza no se pisa y otro panel no cambia
     el sujeto en silencio. Editor de cadencia sin guardar, foco
     dentro del cuerpo y scroll se conservan. */
  const zona = $("dashboard-procedencia-flotante");
  const cuerpo = $("procedencia-flotante-cuerpo");
  if (!zona || zona.hidden || !cuerpo ||
      !flotanteProcedenciaModo ||
      flotanteProcedenciaModo.tipo !== "historial") return false;
  const arranque = arranqueActual();
  const contexto = arranque && arranque.contexto;
  const salidaId = contexto && contexto.reloj &&
    contexto.reloj.salida_id;
  if (!contexto || !salidaId ||
      salidaId !== flotanteProcedenciaModo.salidaId) return false;
  const editores = new Map();
  cuerpo.querySelectorAll("[data-cadencia-select]")
    .forEach((select) => {
      const indice = select.dataset.cadenciaSelect;
      const entrada = cuerpo.querySelector(
        '[data-cadencia-dias="' + indice + '"]');
      const error = cuerpo.querySelector(
        '[data-cadencia-error="' + indice + '"]');
      editores.set(indice, { select: select.value,
        dias: entrada ? entrada.value : "",
        error: error && !error.hidden ? error.textContent : "" });
    });
  const activo = document.activeElement;
  let selectorFoco = null;
  let cursorFoco = null;
  if (activo && cuerpo.contains(activo) &&
      activo.hasAttribute) {
    for (const atributo of ["data-cadencia-select",
        "data-cadencia-dias", "data-cadencia-guardar",
        "data-cadencia-propuesta", "data-guardar-foto-hoy",
        "data-comparar-foto", "data-salir-comparacion-foto"]) {
      if (activo.hasAttribute(atributo)) {
        const valorAtributo = activo.getAttribute(atributo);
        selectorFoco = valorAtributo
          ? "[" + atributo + '="' + valorAtributo + '"]'
          : "[" + atributo + "]";
        break;
      }
    }
    if (typeof activo.selectionStart === "number") {
      cursorFoco = activo.selectionStart;
    }
  }
  const scrollZona = zona.scrollTop;
  const scrollCuerpo = cuerpo.scrollTop;
  const salida = (contexto.reloj && contexto.reloj.salida) ||
    contexto.que_se_mira || "";
  $("procedencia-flotante-titulo").textContent =
    "Fuentes e historial de cargas" +
    (salida ? " de la salida «" + salida + "»" : "");
  cuerpo.innerHTML = detalleFuentesHtml(contexto);
  enlazarCadenciaFuentes(contexto);
  for (const [indice, editor] of editores) {
    const select = cuerpo.querySelector(
      '[data-cadencia-select="' + indice + '"]');
    if (!select) continue;
    if ([...select.options].some((o) => o.value === editor.select)) {
      select.value = editor.select;
    }
    const zonaDias = cuerpo.querySelector(
      '[data-cadencia-dias-zona="' + indice + '"]');
    if (zonaDias) zonaDias.hidden = select.value !== "n";
    const entrada = cuerpo.querySelector(
      '[data-cadencia-dias="' + indice + '"]');
    if (entrada) entrada.value = editor.dias;
    if (editor.error) {
      const error = cuerpo.querySelector(
        '[data-cadencia-error="' + indice + '"]');
      if (error) {
        error.textContent = editor.error;
        error.hidden = false;
      }
    }
  }
  zona.scrollTop = scrollZona;
  cuerpo.scrollTop = scrollCuerpo;
  if (selectorFoco) {
    const destino = cuerpo.querySelector(selectorFoco);
    if (destino) {
      destino.focus({ preventScroll: true });
      if (cursorFoco !== null && destino.setSelectionRange) {
        try { destino.setSelectionRange(cursorFoco, cursorFoco); }
        catch (e) { /* foco basta */ }
      }
    } else if (selectorFoco.includes("foto")) {
      /* El histórico se rellena al llegar su lectura: el foco
         vuelve a su botón equivalente cuando aparece. */
      historicoFocoPendiente = selectorFoco;
    }
  }
  return true;
}
/* «Actualizar ahora» manual y honesto. Trae datos
   nuevos de las fuentes conectadas que alimentan esta salida
   (URL/API/Sheets/BD y archivo en su mesa de Programar,
   que se relee de donde vive si encaja) y después recalcula; un
   archivo sin mesa se declara con enlace a Llegada y la foto
   fija no se toca. La
   contraseña de una BD de servidor sin llave guardada se pide
   en el momento, viaja solo en esa petición y la tecleada no
   se guarda; con llave guardada se usa esa. Sin tocar
   Programar. */
function claseReconsulta(fuente) {
  if (fuente && fuente.reconsulta) return fuente.reconsulta;
  if (!fuente) return "sin_conexion";
  if (fuente.origen === "archivo") return "archivo";
  if (fuente.origen === "foto") return "foto";
  return "directa";
}
function textoAyudaActualizar(fuentes) {
  const traibles = fuentes.filter((f) =>
    ["directa", "ruta_vigilada", "contrasena", "sin_conexion"]
      .includes(claseReconsulta(f)));
  const archivos = fuentes.filter((f) =>
    claseReconsulta(f) === "archivo");
  const fotos = fuentes.filter((f) => claseReconsulta(f) === "foto");
  const noEnServidor = fuentes.filter((f) =>
    claseReconsulta(f) === "no_en_servidor");
  const nombres = (lista) => lista.map((f) =>
    "«" + f.nombre + "»").join(", ");
  /* Lo no traíble se declara por clase y nombre, con las mismas
     palabras del diálogo al pulsar, haya o no traíbles. */
  let declaraciones = "";
  if (archivos.length) {
    declaraciones += " Los archivos sin mesa en «6 · Programar» (" +
      nombres(archivos) +
      ") se vuelven a cargar en «2 · Llegada de datos»: " +
      "desde aquí no se traen.";
  }
  const conRuta = fuentes.filter((f) =>
    claseReconsulta(f) === "ruta_vigilada");
  if (conRuta.length) {
    declaraciones += " El archivo en su mesa (" +
      nombres(conRuta) + ") se relee de donde vive, " +
      "como quedó en su mesa de «6 · Programar», si encaja.";
  }
  if (fotos.length) {
    declaraciones += fotos.length === 1
      ? " La foto fija (" + nombres(fotos) + ") no se actualiza."
      : " Las fotos fijas (" + nombres(fotos) +
        ") no se actualizan.";
  }
  if (noEnServidor.length) {
    declaraciones += noEnServidor.length === 1
      ? " La base de datos de archivo (" + nombres(noEnServidor) +
        ") en el servicio web no se conecta a archivos del " +
        "servidor."
      : " Las bases de datos de archivo (" +
        nombres(noEnServidor) + ") en el servicio web no se " +
        "conectan a archivos del servidor.";
  }
  if (!traibles.length) {
    /* Sin traíbles la ayuda no promete traer de una lista vacía
declara que ninguna se
       trae desde aquí y lo que sí se puede al pulsar. */
    return "Ninguna fuente de esta salida se puede traer desde " +
      "aquí, así que «Actualizar ahora» no traería datos " +
      "nuevos." + declaraciones + (archivos.length
        ? " Al pulsar puedes ir a «2 · Llegada de datos» o solo " +
          "recalcular con lo ya cargado, sin que la llegada de " +
          "ninguna fuente se mueva."
        : " Al pulsar puedes solo recalcular con lo ya cargado, " +
          "sin que la llegada de ninguna fuente se mueva.") +
      " «▶ Ejecutar transformación» también solo recalcula con " +
      "lo ya cargado.";
  }
  return "Trae datos nuevos de las fuentes conectadas de " +
    "esta salida (" + nombres(traibles) + ") y después " +
    "recalcula las cifras. «▶ Ejecutar transformación» " +
    "solo recalcula con lo ya cargado." + declaraciones;
}
function botonActualizarHtml(contexto) {
  const fuentes = (contexto.reloj && contexto.reloj.fuentes) ||
    contexto.fuentes || [];
  if (!fuentes.length) return "";
  const enCurso = actualizacionEnCurso &&
    actualizacionEnCurso.proyectoId === estado.proyectoId;
  const estadoVisible = enCurso && actualizacionEnCurso.estado;
  const resumen = (estadoVisible && estadoVisible.resumen) || "";
  const etiqueta = enCurso
    ? "◐ " + (resumen || "Actualizando…")
    : "↻ Actualizar ahora";
  /* aria-disabled y no disabled: un botón disabled echa el foco
     a BODY y se pierde dónde estaba la persona; el
     clic en curso se rechaza en llano en alPulsarActualizar. */
  let html = '<button type="button" class="boton secundario" ' +
    'data-actualizar-ahora' +
    (enCurso ? ' aria-disabled="true"' : "") +
    ' title="' + escapar(textoAyudaActualizar(fuentes)) + '"' +
    ' aria-label="' + escapar(enCurso
      ? etiqueta + ". Actualización en curso: el resto de la " +
        "pantalla sigue respondiendo."
      : "Actualizar ahora") + '"' +
    ' aria-description="' +
    escapar(textoAyudaActualizar(fuentes)) +
    '">' + escapar(etiqueta) + "</button>";
  if (enCurso) {
    html += '<button type="button" class="boton secundario" ' +
      'data-detener-actualizacion aria-label="Detener la ' +
      "actualización: no se traerá ninguna fuente más ni se " +
      'recalculará a medias">■ Detener</button>' +
      '<span class="solo-lector" role="status">' +
      escapar(resumen || "Actualizando…") + "</span>";
  }
  return html;
}
function abrirDialogoActualizar(cuerpoHtml, textoConfirmar,
    alConfirmar, mostrarLlegada) {
  const dialogo = $("dialogo-actualizar-ahora");
  if (!dialogo) return;
  $("actualizar-ahora-cuerpo").innerHTML = cuerpoHtml;
  const confirmar = $("actualizar-ahora-confirmar");
  confirmar.textContent = textoConfirmar;
  confirmarActualizacionPendiente = alConfirmar;
  const llegada = $("actualizar-ahora-llegada");
  if (llegada) llegada.hidden = !mostrarLlegada;
  abrirDialogoDashboard(dialogo);
  const primerCampo = dialogo.querySelector(
    'input[type="password"]');
  /* La segura manda tambien sin ser destructiva;
     con contrasena el foco va al campo que se viene a
     rellenar, sin ella a «No actualizar nada». */
  (primerCampo || $("actualizar-ahora-cancelar"))
    .focus({ preventScroll: true });
}
function cerrarDialogoActualizar() {
  const dialogo = $("dialogo-actualizar-ahora");
  if (dialogo) {
    dialogo.querySelectorAll('input[type="password"]')
      .forEach((campo) => { campo.value = ""; });
    if (dialogo.open) dialogo.close();
  }
  confirmarActualizacionPendiente = null;
}
function alPulsarActualizar(boton) {
  if (actualizacionEnCurso) {
    anunciar("Ya se están actualizando las fuentes de esta " +
      "salida: espera a que termine o pulsa «Detener».");
    return;
  }
  const arranque = arranqueActual();
  const contexto = arranque && arranque.contexto;
  const reloj = (contexto && contexto.reloj) || {};
  const fuentes = reloj.fuentes || (contexto && contexto.fuentes) || [];
  if (!contexto || !reloj.salida_id || !fuentes.length) {
    mensaje("mensaje-informes",
      "Esta salida no tiene fuentes alimentadoras conectadas en " +
      "el lienzo, así que no hay nada que traer desde aquí. " +
      "Conecta una fuente en «3 · Trabajo» y vuelve a " +
      "intentarlo; no se ha cambiado nada.", "fallo");
    anunciar("Sin fuentes alimentadoras: no hay nada que traer " +
      "desde aquí.");
    return;
  }
  const salidaId = reloj.salida_id;
  const traibles = fuentes.filter((f) =>
    ["directa", "ruta_vigilada", "contrasena", "sin_conexion"]
      .includes(claseReconsulta(f)));
  const archivos = fuentes.filter((f) =>
    claseReconsulta(f) === "archivo");
  const fotos = fuentes.filter((f) => claseReconsulta(f) === "foto");
  if (!traibles.length) {
    /* Sin ninguna reconsultable no se promete frescura:
       elegir entre ir a Llegada o solo recalcular, declarado. */
    const lista = fuentes.map((f) => "<li>«" +
      escapar(f.nombre || "Fuente") + "»: " +
      (claseReconsulta(f) === "foto"
        ? "foto fija, no se actualiza."
        : claseReconsulta(f) === "no_en_servidor"
          ? "base de datos de archivo: en el servicio web no se " +
            "conecta a archivos del servidor."
          : "es un archivo; vuelve a cargarlo en " +
            "«2 · Llegada de datos».") + "</li>").join("");
    abrirDialogoActualizar(
      "<p>Ninguna fuente de esta salida se puede traer desde " +
      "aquí, así que «Actualizar ahora» no traería datos " +
      "nuevos:</p><ul>" + lista + "</ul><p>Puedes ir a " +
      "«2 · Llegada de datos» a volver a cargar los archivos, " +
      "o solo recalcular con lo ya cargado, sin que la llegada " +
      "de ninguna fuente se mueva.</p>",
      "Solo recalcular con lo cargado",
      () => lanzarActualizacion(
        { salida_id: salidaId, contrasenas: [],
          solo_recalcular: true }),
      true);
    return;
  }
  const bds = fuentes.filter((f) =>
    claseReconsulta(f) === "contrasena" && !f.llave_guardada);
  if (!bds.length) {
    lanzarActualizacion(
      { salida_id: salidaId, contrasenas: [], solo_recalcular: false });
    return;
  }
  /* BD de servidor sin llave guardada: contraseña en el
     momento y la tecleada no se guarda.
     Marcar «No traerla ahora» deja esa fuente sin tocar y
     declarada en el resumen; el resto sigue su curso. */
  const campos = bds.map((fuente, indice) =>
    '<div class="actualizar-fuente-bd">' +
    "<p><strong>«" + escapar(fuente.nombre || "Fuente") +
    "»</strong> (tabla «" + escapar(fuente.tabla_bd || "") +
    (fuente.contrasena_opcional
      ? "») es un archivo Access que puede llevar contraseña: " +
        "si la lleva, escríbela; si no, deja el campo vacío y " +
        "se traerá igual. No está guardada.</p>"
      : "») es una base de datos de servidor y su contraseña no " +
        "está guardada: escríbela aquí o guarda su llave en " +
        "Ajustes, «Llaves de fuentes».</p>") +
    '<label>Contraseña de «' + escapar(fuente.nombre || "Fuente") +
    '» <input type="password" autocomplete="off" ' +
    'data-contrasena-bd="' + indice + '"></label> ' +
    '<label><input type="checkbox" data-no-traer-bd="' + indice +
    '"> No traerla ahora (queda como está)</label></div>').join("");
  const notaArchivos = archivos.length
    ? "<p>Los archivos sin mesa en «6 · Programar» (" +
      archivos.map((f) =>
        "«" + escapar(f.nombre) + "»").join(", ") +
      ") no se traen desde aquí: se vuelven a cargar en " +
      "«2 · Llegada de datos».</p>" : "";
  const notaFotos = fotos.length
    ? "<p>La foto fija (" + fotos.map((f) =>
        "«" + escapar(f.nombre) + "»").join(", ") +
      ") no se actualiza.</p>" : "";
  abrirDialogoActualizar(
    "<p>Para traer datos nuevos de " +
    traibles.map((f) => "«" + escapar(f.nombre) + "»").join(", ") +
    " y recalcular después, hace falta la contraseña de cada " +
    "base de datos de servidor (en un archivo Access, solo si " +
    "la lleva). Solo se usa para conectar " +
    "ahora en solo lectura: la que escribas aquí no se " +
    "guarda, se olvida al terminar " +
    "o fallar, no queda en registros ni se enseña " +
    "en ningún resumen.</p>" + campos + notaArchivos + notaFotos,
    "Traer datos nuevos y recalcular",
    () => {
      const dialogo = $("dialogo-actualizar-ahora");
      const contrasenas = [];
      bds.forEach((fuente, indice) => {
        const noTraer = dialogo.querySelector(
          '[data-no-traer-bd="' + indice + '"]');
        if (noTraer && noTraer.checked) return;
        const campo = dialogo.querySelector(
          '[data-contrasena-bd="' + indice + '"]');
        contrasenas.push({
          nombre: fuente.nombre,
          tabla: fuente.tabla_bd || "",
          contrasena: campo ? campo.value : "",
        });
      });
      lanzarActualizacion(
        { salida_id: salidaId, contrasenas, solo_recalcular: false });
    },
    false);
}
