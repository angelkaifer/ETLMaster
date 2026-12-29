"use strict";
const apiJson = (ruta, metodo, cuerpo) => api(ruta, {
  method: metodo,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(cuerpo),
});
const NOMBRE_TIPO = {
  texto: "texto", entero: "número sin decimales", numero: "número",
  fecha: "fecha", fecha_hora: "fecha y hora", hora: "hora", email: "correo",
  telefono: "teléfono", si_no: "sí o no", url: "dirección web", lista: "lista",
  porcentaje: "porcentaje", duracion: "duración (horas:minutos)",
  horas_decimales: "horas decimales (7,5)", minutos: "minutos (450)",
};
const nombreTipo = (tipo) => NOMBRE_TIPO[tipo] || tipo;
const plural = (n, singular, plural_) =>
  Number(n).toLocaleString("es-ES") + " " + (n === 1 ? singular : plural_);
const recortar = (texto, maximo) => {
  const t = String(texto);
  return t.length > maximo ? t.slice(0, maximo) + "…" : t;
};
function bloquearDobleEnvio(formulario) {
  if (formulario.dataset.enviando) return null;
  formulario.dataset.enviando = "1";
  formulario.setAttribute("aria-busy", "true");
  const boton = formulario.querySelector('[type="submit"]');
  if (boton) boton.disabled = true;
  return () => {
    delete formulario.dataset.enviando;
    formulario.removeAttribute("aria-busy");
    if (boton) boton.disabled = false;
  };
}
/* Avisos sin
   robar el foco, sin pisarse
   y sin anunciarse dos veces. La region polite recibe cada
   aviso en orden: los que llegan en el mismo instante esperan
   su turno en una cola corta en vez de pisar al anterior, el
   mismo texto emitido por dos caminos a la vez entra una sola
   vez, y repetir la accion despues si se re-anuncia (se limpia
   y se vuelve a poner, que es lo que el lector detecta). Lo
   urgente no pasa por aqui: interrumpe con alertdialog o
   role="alert". Editando en un campo o en una pieza, el aviso
   dice tambien donde sigues; en un boton recien pulsado no se
   anade ruido.*/
const colaAnuncios = [];
let temporizadorAnuncios = null;
let ultimoAnuncio = { texto: "", cuando: 0 };
/* La primera frase
   de un nombre accesible o de un aviso se corta en el punto
   que cierra la frase, nunca en el primer punto: el nombre de
   una fuente lleva la extension («ventas_sucias.csv»,
   «ventas.2026.enero.xlsx») y cortar por ahi lo mutilaba y
   dejaba la comilla sin cerrar en «Sigues en...» y en el
   nombre accesible del guardado. Solo corta un punto fuera de
   comillas «» y seguido de espacio o de fin de texto, asi el
   nombre entero, con extension y comillas cerradas, siempre
   llega al lector. */
function primeraFrase(texto) {
  const t = String(texto || "").trim();
  let entreComillas = false;
  for (let i = 0; i < t.length; i++) {
    if (t[i] === "«") entreComillas = true;
    else if (t[i] === "»") entreComillas = false;
    else if (t[i] === "." && !entreComillas &&
        (i === t.length - 1 || /\s/.test(t[i + 1])))
      return t.slice(0, i).trim();
  }
  return t;
}
function dondeSigues() {
  const activo = document.activeElement;
  if (!activo || activo === document.body) return "";
  if (activo.tagName === "BUTTON") return "";
  const etiqueta = (activo.getAttribute &&
    activo.getAttribute("aria-label")) || "";
  if (activo.closest && activo.closest(".nodo,.tarjeta-lista")) {
    const pieza = activo.closest(".nodo,.tarjeta-lista");
    const nombre = primeraFrase(pieza.getAttribute("aria-label"));
    return nombre ? " Sigues en " + nombre + "." : "";
  }
  const esCampo = /^(INPUT|SELECT|TEXTAREA)$/.test(activo.tagName) ||
    activo.isContentEditable;
  if (!esCampo) return "";
  let nombre = etiqueta;
  if (!nombre && activo.id) {
    const rotulo = document.querySelector(
      'label[for="' + CSS.escape(activo.id) + '"]');
    if (rotulo) nombre = rotulo.textContent.trim();
  }
  if (!nombre) nombre = activo.getAttribute("placeholder") || "";
  nombre = nombre.replace(/\s+/g, " ").trim().slice(0, 80);
  return nombre ? " Sigues en " + nombre + "." : "";
}
function anunciar(texto) {
  const zona = $("anuncio");
  if (!zona || !texto) return;
  let mensaje = String(texto);
  if (!/Sigues en|Estás en/.test(mensaje)) mensaje += dondeSigues();
  const ahora = Date.now();
  if (mensaje === ultimoAnuncio.texto &&
      ahora - ultimoAnuncio.cuando < 800) return;
  ultimoAnuncio = { texto: mensaje, cuando: ahora };
  colaAnuncios.push(mensaje);
  if (temporizadorAnuncios) return;
  const siguiente = () => {
    const actual = colaAnuncios.shift();
    if (actual === undefined) {
      temporizadorAnuncios = null;
      return;
    }
    zona.textContent = "";
    temporizadorAnuncios = setTimeout(() => {
      zona.textContent = actual;
      temporizadorAnuncios = setTimeout(siguiente,
        colaAnuncios.length ? 400 : 0);
    }, 40);
  };
  siguiente();
}
/* Enter activa igual que Espacio en los
   botones (Editar, Exportar, etapas y demás controles clave,
   como promete la ayuda). La activación nativa con Enter no
   llegaba en el recorrido real y Espacio sí; aquí Enter pulsa
   el botón enfocado una sola vez. Quien ya maneja Enter en su
   propio keydown (cruces, filtros de categoría) hace
   preventDefault antes y este manejador lo respeta; campos,
   enlaces y summary quedan con su comportamiento nativo. */
document.addEventListener("keydown", (evento) => {
  if (evento.key !== "Enter" || evento.defaultPrevented ||
      evento.ctrlKey || evento.metaKey || evento.altKey) return;
  const activo = document.activeElement;
  if (!activo || activo.tagName !== "BUTTON" || activo.disabled) return;
  evento.preventDefault();
  activo.click();
});
function desplazarA(elemento) {
  const suave = !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  elemento.scrollIntoView({ behavior: suave ? "smooth" : "auto", block: "start" });
}
function tablaHtml(columnas, filas) {
  if (!columnas || !columnas.length) {
    return '<p class="suave">Todavía no hay columnas que mostrar.</p>';
  }
  let html = '<table class="datos"><thead><tr>';
  for (const columna of columnas) {
    html += '<th scope="col">' + escapar(columna.nombre) +
      (columna.tipo ? ' <span class="suave">(' + escapar(nombreTipo(columna.tipo)) + ")</span>" : "") +
      "</th>";
  }
  html += "</tr></thead><tbody>";
  for (const fila of filas || []) {
    html += "<tr>";
    for (const columna of columnas) {
      const valor = fila[columna.nombre];
      /* La fecha se ve como fecha (01/01/2023), como en el panel,
         no el texto ISO que guarda la tabla. */
      const fecha = columna.tipo === "fecha" || columna.tipo === "fecha_hora";
      html += "<td>" + escapar(typeof valor === "number" &&
        Number.isFinite(valor)
        ? valor.toLocaleString("es-ES", { maximumFractionDigits: 4, useGrouping: "always" })
        : fecha ? formatearValorPanel(valor, columna, false)
        : valorCelda(valor)) + "</td>";
    }
    html += "</tr>";
  }
  return html + "</tbody></table>";
}
function chipsEsquema(esquema) {
  if (!esquema || !esquema.length) return '<span class="suave">Todavía no hay columnas que mostrar.</span>';
  return esquema.map((c) => '<span class="chip">' + escapar(c.nombre) +
    ' <span class="tipo">' + escapar(nombreTipo(c.tipo)) + "</span></span>").join("");
}

/* ---------- 6 · Programar ---------- */
/* Pestaña aparte después de Informes: horario en llano en hora del
   sistema (la zona la detecta el servidor y llega en la respuesta;
   aquí solo se enseña, nunca se supone Madrid), activar/pausar,
   próxima vez, historial y «Ejecutar ahora».
   Sin redirecciones automáticas: se llega por la navegación o por
   las flechas laterales, y crear o probar no mueve de pestaña. */
let programacionEditandoId = null;
let temporizadorProgramar = null;
/* Detalle abierto y menu abierto sobreviven al
   repintado de 2,5 s con una pasada en curso; al cambiar de
   proyecto se limpian para no ensenar lo del anterior.*/
let detalleAbiertoProgramacion = new Set();
let filtroProgramar = "todas";
document.querySelectorAll("[data-filtro-programar]").forEach((boton) => {
  boton.addEventListener("click", () => {
    filtroProgramar = boton.dataset.filtroProgramar;
    document.querySelectorAll("[data-filtro-programar]").forEach((b) =>
      b.setAttribute("aria-pressed",
        String(b.dataset.filtroProgramar === filtroProgramar)));
    if (ultimosDatosProgramarG83)
      pintarProgramaciones(ultimosDatosProgramarG83);
  });
});
let menuAbiertoProgramacion = null;
let proyectoProgramarPintado = null;
let ultimoAvisoPasadaClave = null;
let ultimosDatosProgramarG83 = null;
let deshacerProgramacionId = null;
/* Zona del sistema detectada en el servidor; hasta que
   llega la primera respuesta se dice solo «hora del sistema». */
let etiquetaHoraSistema = "hora del sistema";
const DIAS_SEMANA_PROGRAMAR = ["lunes", "martes", "miércoles",
  "jueves", "viernes", "sábado", "domingo"];
let contadorHorasExtraProgramacion = 0;
/* Tope declarado en la ayuda y en el servidor: como mucho 48
   horas el mismo día en una programación, contando la primera. */
const MAX_HORAS_DIA_PROGRAMACION = 48;
function camposHoraProgramacion() {
  return 1 + document.querySelectorAll(
    "#horas-extra-programacion input[type='time']").length;
}
function actualizarTopeHorasProgramacion() {
  /* Al llegar a 48 campos, añadir se apaga; al quitar una hora,
     vuelve. La ayuda junto al botón declara el tope antes. */
  $("anadir-hora-programacion").disabled =
    camposHoraProgramacion() >= MAX_HORAS_DIA_PROGRAMACION;
}
function horasFormularioProgramacion() {
  /* Todas las horas del día, ordenadas y sin repetir, como las
     guardará el servidor: la misma hora cuenta una sola vez. */
  const valores = [$("programacion-hora").value || "07:30"];
  for (const campo of document.querySelectorAll(
      "#horas-extra-programacion input[type='time']")) {
    if (campo.value) valores.push(campo.value);
  }
  return [...new Set(valores)].sort();
}
function anadirHoraExtraProgramacion(valor) {
  if (camposHoraProgramacion() >= MAX_HORAS_DIA_PROGRAMACION) {
    actualizarTopeHorasProgramacion();
    return null;
  }
  contadorHorasExtraProgramacion += 1;
  const id = "programacion-hora-extra-" + contadorHorasExtraProgramacion;
  const bloque = document.createElement("div");
  bloque.className = "campo";
  const etiqueta = document.createElement("label");
  etiqueta.htmlFor = id;
  etiqueta.textContent = "Otra hora el mismo día";
  const campo = document.createElement("input");
  campo.id = id;
  campo.type = "time";
  campo.value = valor || "14:00";
  campo.required = true;
  const quitar = document.createElement("button");
  quitar.type = "button";
  quitar.className = "boton secundario";
  quitar.textContent = "Quitar esta hora";
  quitar.setAttribute("aria-label",
    "Quitar la hora " + campo.value + " de esta programación");
  quitar.addEventListener("click", () => {
    bloque.remove();
    resumenFormularioProgramacion();
    $("anadir-hora-programacion").focus();
  });
  campo.addEventListener("input", () => {
    quitar.setAttribute("aria-label",
      "Quitar la hora " + (campo.value || "") + " de esta programación");
    resumenFormularioProgramacion();
  });
  campo.addEventListener("change", resumenFormularioProgramacion);
  bloque.append(etiqueta, campo, quitar);
  $("horas-extra-programacion").append(bloque);
  actualizarTopeHorasProgramacion();
  return campo;
}
function resumenFormularioProgramacion() {
  actualizarTopeHorasProgramacion();
  const frecuencia = $("programacion-frecuencia").value;
  const horas = horasFormularioProgramacion();
  let cuando = "Cada día";
  if (frecuencia === "laborables") {
    cuando = "De lunes a viernes";
  } else if (frecuencia === "semanal") {
    cuando = "Cada " + DIAS_SEMANA_PROGRAMAR[Number($("programacion-dia-semana").value)];
  } else if (frecuencia === "mensual") {
    const dia = Number($("programacion-dia-mes").value) || 1;
    cuando = "El día " + dia + " de cada mes" +
      (dia > 28 ? " (en los meses más cortos, el último día)" : "");
  }
  const aLas = horas.length === 1
    ? "a las " + horas[0]
    : horas.slice(0, -1).map((h) => "a las " + h).join(", ") +
      " y a las " + horas[horas.length - 1];
  let destinoTexto = "";
  if ($("programacion-destino-activo").checked) {
    const formato = $("programacion-destino-formato");
    const salida = $("programacion-destino-salida");
    destinoTexto = " Dejará «" +
      (salida.options[salida.selectedIndex]
        ? salida.options[salida.selectedIndex].textContent
        : "la salida elegida") + "» en " +
      formato.options[formato.selectedIndex].textContent +
      (formato.value === "csv"
        ? " con decimales con " +
          $("programacion-destino-decimal").value : "") +
      " en la carpeta, " +
      ($("programacion-destino-personales").checked
        ? "con los datos personales."
        : "sin datos personales.");
  }
  $("resumen-programacion").textContent =
    cuando + " " + aLas + ", " + etiquetaHoraSistema + "." +
    destinoTexto;
}
function actualizarDestinoProgramacion() {
  $("campos-destino-programacion").hidden =
    !$("programacion-destino-activo").checked;
  /* El decimal solo manda en CSV: con Excel o HTML no se enseña. */
  $("campo-decimal-destino-programacion").hidden =
    $("programacion-destino-formato").value !== "csv";
  resumenFormularioProgramacion();
}
function actualizarCamposProgramacion() {
  const frecuencia = $("programacion-frecuencia").value;
  $("campo-dia-semana").hidden = frecuencia !== "semanal";
  $("campo-dia-mes").hidden = frecuencia !== "mensual";
  resumenFormularioProgramacion();
}
function datosFormularioProgramacion() {
  const frecuencia = $("programacion-frecuencia").value;
  const horas = horasFormularioProgramacion();
  return {
    nombre: $("programacion-nombre").value.trim(),
    frecuencia,
    hora: horas[0],
    horas,
    dia_semana: frecuencia === "semanal"
      ? Number($("programacion-dia-semana").value) : null,
    dia_mes: frecuencia === "mensual"
      ? Number($("programacion-dia-mes").value) : null,
    /* Destino expreso o nulo expreso para quitarlo. */
    destino: $("programacion-destino-activo").checked ? {
      carpeta: $("programacion-destino-carpeta").value.trim(),
      salida_id: $("programacion-destino-salida").value,
      formato: $("programacion-destino-formato").value,
      decimal_csv: $("programacion-destino-decimal").value,
      incluir_personales:
        $("programacion-destino-personales").checked,
    } : null,
  };
}
/* La misma tarjeta de aviso de la pasada
   fallida en Programar, al entrar en el proyecto (franja) y en
   el Dashboard; una omitida posterior no la borra. */
/* Tarjeta y franja dicen lo que pasó
   según el tipo de aviso; con pasada buena y destino no dejado
   no se dice «no se ejecutó», porque sí se ejecutó. */
function textoAvisoPasadaCorto(avisoPasada) {
  const nombre = "«" + escapar(avisoPasada.programacion_nombre) + "»";
  if (avisoPasada.tipo === "destino_no_dejado")
    return "⚠ Última pasada programada (" + nombre + ") fue buena, " +
      "pero el resultado no se dejó en la carpeta destino: " +
      "mira el aviso y reintenta en «6 · Programar»";
  return "⚠ Última pasada programada (" + nombre + ") no se " +
    "ejecutó: mira el aviso y reintenta en «6 · Programar»";
}
function nombreProyectoProgramar() {
  return (estado.proyecto && estado.proyecto.nombre) || "este proyecto";
}
function subtituloFuentesProgramar(fuentes) {
  const lista = fuentes || [];
  if (!lista.length) return "sin fuentes";
  return lista.length === 1 ? "1 fuente"
    : lista.length + " fuentes";
}
function resumidoProgramacion(p, fuentes) {
  const deja = p.destino
    ? "deja «" + (p.destino.salida_nombre || "una salida que ya no existe") +
      "» en la carpeta"
    : "no deja archivo fuera";
  return "Ejecuta el proyecto entero y " + deja + ".";
}
function proximaCortaProgramacion(p) {
  /* Fecha y hora en corto desde la próxima ya dicha por el
     servidor, sin recalcular la zona en el navegador; el día de
     la semana y la zona enteros viven en el detalle («Próxima»). */
  const encaje = /(\d{2}\/\d{2}\/\d{4}) a las (\d{2}:\d{2})/
    .exec(p.proxima_texto || "");
  return encaje ? encaje[1] + " " + encaje[2] : (p.proxima_texto || "");
}
function pastillaProgramacion(p) {
  if (p.en_curso)
    return '<span class="pastilla-programacion en-curso">◷ En curso' +
      " · pasada en marcha</span>";
  if (p.activa)
    return '<span class="pastilla-programacion activa">✓ Activa' +
      " · próxima: " + escapar(proximaCortaProgramacion(p)) + "</span>";
  return '<span class="pastilla-programacion pausada">⏸ Pausada' +
    " · no se ejecutará</span>";
}
function resumenCortoFuentesPasada(fuentes) {
  const lista = fuentes || [];
  if (!lista.length)
    return "Sin fuentes: recalcula con lo ya cargado.";
  const bloquean = lista.filter((f) =>
    (f.mesa ? f.mesa.estado !== "listo"
      : !["directa", "ruta_vigilada", "llave_guardada"]
        .includes(f.clase_pasada))).length;
  const cuantas = lista.length === 1 ? "1 fuente"
    : lista.length + " fuentes";
  if (bloquean)
    return cuantas + " · " + (bloquean === 1
      ? "1 bloquea la pasada: abre y mira qué falta."
      : bloquean + " bloquean la pasada: abre y mira qué falta.");
  return cuantas + " · completa o nada.";
}
function resumenCortoCuandoProgramar(datos) {
  if (datos.modo_servidor)
    return "En el servidor a su hora, aunque apagues tu equipo.";
  if (datos.segundo_plano &&
      datos.segundo_plano.programador_externo_en_marcha)
    return "Segundo plano en marcha: corre a su hora.";
  return "A su hora, con la app abierta o en segundo plano.";
}
function ultimaVezProgramacion(p) {
  const vez = (p.historial || [])[0];
  if (!vez) return "Todavía no ha tocado ninguna vez.";
  let texto = vez.etiqueta + " · " + vez.origen_texto +
    " · tocaba el " + vez.prevista_texto;
  if (vez.destino_archivo)
    texto += " · resultado dejado en " + vez.destino_archivo;
  else if (vez.destino_error)
    texto += " · el resultado no se dejó en la carpeta";
  return texto;
}
function htmlAvisoUltimaPasada(avisoPasada, datos, enTarjeta) {
  if (!avisoPasada) { ultimoAvisoPasadaClave = null; return ""; }
  const programaciones = (datos && datos.programaciones) || [];
  const suya = programaciones.find(
    (p) => p.id === avisoPasada.programacion_id);
  const enCurso = Boolean(suya && suya.en_curso);
  const pausada = suya ? !suya.activa
    : avisoPasada.programacion_activa === false;
  const clave = avisoPasada.programacion_id + "|" +
    avisoPasada.tipo + "|" + avisoPasada.prevista_texto;
  /* Al repintar el mismo aviso no se vuelve a anunciar ni se
     roba el foco; un aviso nuevo sí se anuncia. */
  const rol = clave === ultimoAvisoPasadaClave ? "status" : "alert";
  ultimoAvisoPasadaClave = clave;
  let titulo;
  let intacto;
  let semantica;
  if (avisoPasada.tipo === "destino_no_dejado") {
    titulo = "⚠ Resultado no dejado en la carpeta: «" +
      avisoPasada.programacion_nombre + "»";
    intacto = "Las cifras nuevas sí quedan guardadas en " +
      "ETLMaster; lo que no se dejó es el archivo en la carpeta.";
    semantica = "«Reintentar ahora» repite la pasada completa, sin mover la próxima vez.";
  } else if (avisoPasada.estado === "omitida") {
    titulo = "⚠ No se ejecutó: «" + avisoPasada.programacion_nombre +
      "» se omitió";
    intacto = "El resultado anterior sigue intacto; no se ha " +
      "entregado nada a medias.";
    semantica = "«Reintentar ahora» ejecuta la pasada completa; la próxima vez no se mueve.";
  } else {
    titulo = "⚠ No se pudo importar ni ejecutar: «" +
      avisoPasada.programacion_nombre + "»";
    intacto = "El resultado anterior sigue intacto; no se ha " +
      "entregado nada a medias.";
    semantica = "«Reintentar ahora» reintenta la pasada completa, sin mover la próxima vez.";
  }
  if (pausada && !enCurso)
    semantica += " Está pausada: esta pasada no la activa.";
  if (enCurso)
    semantica += " Ahora mismo hay una pasada en curso: espera " +
      "a que termine, no se lanza otra encima.";
  return '<div class="tarjeta aviso-pasada' +
    (enTarjeta ? " aviso-en-tarjeta" : "") +
    '" role="' + rol + '">' +
    "<h2>" + escapar(titulo) + "</h2>" +
    "<p><strong>" + escapar(avisoPasada.etiqueta) + "</strong> · " +
    escapar(avisoPasada.programacion_nombre) + " · tocaba el " +
    escapar(avisoPasada.prevista_texto) + "</p>" +
    "<p>Qué y por qué: " + escapar(avisoPasada.texto) + "</p>" +
    "<p>" + escapar(intacto) + "</p>" +
    "<p>" + escapar(semantica) + "</p>" +
    (avisoPasada.aviso_al_entrar_texto
      ? "<p>" + escapar(avisoPasada.aviso_al_entrar_texto) + "</p>" : "") +
    '<div class="fila-botones">' +
    '<button type="button" class="boton" data-reintentar-programacion="' +
    escapar(avisoPasada.programacion_id) + '"' +
    (enCurso ? " disabled" : "") + ">Reintentar ahora</button>" +
    '<button type="button" class="boton secundario" ' +
    'data-ver-programacion="' +
    escapar(avisoPasada.programacion_id) + '">' +
    (enTarjeta ? "Ver detalle" : "Ver en el proyecto") +
    "</button>" +
    "</div></div>";
}
function htmlMenuProgramacion(p, ilegible) {
  const abierto = menuAbiertoProgramacion === p.id;
  const items = ilegible
    ? '<button type="button" role="menuitem" class="peligro-texto" ' +
      'data-accion-programacion="eliminar" data-ilegible="1" data-id="' +
      escapar(p.id) + '">Borrar programación</button>' +
      '<p class="nota-menu">Al no poder leerse, borrarla no deja ' +
      "deshacer.</p>"
    : '<button type="button" role="menuitem" ' +
      'data-accion-programacion="editar" data-id="' + escapar(p.id) +
      '">Editar cuándo y dónde</button>' +
      '<button type="button" role="menuitem" ' +
      'data-accion-programacion="ahora" data-id="' + escapar(p.id) +
      '">Ejecutar ahora</button>' +
      '<button type="button" role="menuitem" ' +
      'data-accion-programacion="alternar" data-id="' + escapar(p.id) +
      '" data-activa="' + (p.activa ? "1" : "0") + '">' +
      (p.activa ? "Pausar" : "Activar") + "</button>" +
      '<button type="button" role="menuitem" ' +
      'data-accion-programacion="duplicar" data-id="' + escapar(p.id) +
      '">Duplicar en este proyecto</button>' +
      '<div class="separador-menu"></div>' +
      '<button type="button" role="menuitem" class="peligro-texto" ' +
      'data-accion-programacion="eliminar" data-id="' + escapar(p.id) +
      '">Borrar programación</button>' +
      '<p class="nota-menu">Borrar confirma y deja deshacer ' +
      "mientras ETLMaster sigue abierto.</p>";
  return '<div class="menu-programacion">' +
    '<button type="button" class="boton-menu" data-menu-programacion="' +
    escapar(p.id) + '" aria-haspopup="menu" aria-expanded="' +
    (abierto ? "true" : "false") + '" aria-label="Menú de la ' +
    "programación «" + escapar(p.nombre) + '">⋯</button>' +
    '<div class="menu-desplegable" role="menu" aria-label="Menú de ' +
    "la programación «" + escapar(p.nombre) + '"' +
    (abierto ? "" : " hidden") + ">" + items + "</div></div>";
}
function pintarProgramaciones(datos) {
  if (proyectoProgramarPintado !== estado.proyectoId) {
    proyectoProgramarPintado = estado.proyectoId;
    detalleAbiertoProgramacion = new Set();
    menuAbiertoProgramacion = null;
    ultimoAvisoPasadaClave = null;
    deshacerProgramacionId = null;
    $("deshacer-programacion").hidden = true;
    cerrarFormularioProgramacion();
  }
  /* Foco dentro de la lista o del aviso: se conserva el mismo
     gesto tras repintar (refresco en curso sin perder sitio). */
  const activo = document.activeElement;
  let focoGesto = null;
  if (activo && activo.closest &&
      (activo.closest("#lista-programaciones") ||
       activo.closest("#aviso-ultima-pasada"))) {
    focoGesto = {
      accion: activo.dataset.accionProgramacion || "",
      id: activo.dataset.id || activo.dataset.menuProgramacion ||
        activo.dataset.detalleProgramacion ||
        activo.dataset.reintentarProgramacion ||
        activo.dataset.verProgramacion || "",
      menu: Boolean(activo.dataset.menuProgramacion),
      detalle: Boolean(activo.dataset.detalleProgramacion),
      reintentar: Boolean(activo.dataset.reintentarProgramacion),
      ver: Boolean(activo.dataset.verProgramacion),
      enMenu: Boolean(activo.closest(".menu-desplegable")),
    };
  }
  if (datos.etiqueta_hora) {
    etiquetaHoraSistema = datos.etiqueta_hora;
    const etiqueta = etiquetaHoraSistema.charAt(0).toUpperCase() +
      etiquetaHoraSistema.slice(1);
    /* El título es «Hora» a secas; la zona detectada se
       enseña en el subtexto de debajo, sin duplicar el título. */
    $("ayuda-hora-programacion").textContent = etiqueta +
      (datos.modo_servidor ? " del servidor." : " de este equipo.");
    resumenFormularioProgramacion();
  }
  if (datos.limite) $("programar-limite").textContent = datos.limite;
  $("resumen-corto-cuando-programar").textContent =
    resumenCortoCuandoProgramar(datos);
  /* Salidas elegibles para la carpeta destino y dónde vive
     esa carpeta según el modo (servidor no es tu disco). */
  const selectSalidaDestino = $("programacion-destino-salida");
  const salidaElegida = selectSalidaDestino.value;
  selectSalidaDestino.innerHTML = (datos.salidas_destino || []).map(
    (salida) => '<option value="' + escapar(salida.id) + '">' +
      escapar(salida.nombre) + "</option>").join("");
  if (salidaElegida) selectSalidaDestino.value = salidaElegida;
  $("ayuda-destino-carpeta").textContent = datos.modo_servidor
    ? "Carpeta del servidor, dentro de tu cuenta."
    : "Carpeta que ya exista en este equipo.";
  if (datos.que_hace) $("programar-que-hace").textContent = datos.que_hace;
  $("programar-proyecto-actual").textContent =
    "Proyecto: «" + nombreProyectoProgramar() + "».";
  /* en estrecho el fallo y «Reintentar ahora» viven
     en la tarjeta de su programacion (que/porque, intacto y
     semantica de pasada completa dichos una sola vez, sin dos
     botones que reintenten lo mismo); en PC se queda el aviso
     separado. El backend solo da el aviso de la ultima
     pasada: solo su tarjeta lleva el fallo y las demas no
     fingen estado. */
  ultimosDatosProgramarG83 = datos;
  const avisoEnTarjetaG83 = esEstrechoG83() &&
    datos.aviso_ultima_pasada &&
    (datos.programaciones || []).some(
      (p) => p.id === datos.aviso_ultima_pasada.programacion_id);
  const htmlAvisoG83 = htmlAvisoUltimaPasada(
    datos.aviso_ultima_pasada, datos, avisoEnTarjetaG83);
  $("aviso-ultima-pasada").innerHTML =
    avisoEnTarjetaG83 ? "" : htmlAvisoG83;
  /* Fuentes necesarias de la pasada: una mesa por fuente
     archivo, como la de Llegada (soltar o elegir y el programa
     guarda solo dónde vive); las demás, su texto en llano. */
  const fuentesPasada = datos.fuentes || [];
  $("resumen-corto-fuentes-pasada").textContent =
    resumenCortoFuentesPasada(fuentesPasada);
  $("fuentes-pasada").innerHTML = fuentesPasada.length
    ? fuentesPasada.map((f) =>
        '<div class="fuente-pasada"><p><strong>«' + escapar(f.nombre) +
        "»</strong>" + (f.mesa ? "" : " · " + escapar(f.texto_pasada)) +
        "</p>" + (f.mesa ? htmlMesaPasada(f) : "") +
        (f.texto_cadencia
          ? '<p class="suave">' + escapar(f.texto_cadencia) + "</p>" : "") +
        "</div>").join("")
    : '<p class="suave">Sin fuentes: la pasada recalcula con ' +
      "los datos ya cargados.</p>";
  const lista = $("lista-programaciones");
  const programaciones = datos.programaciones || [];
  const ilegibles = datos.programaciones_ilegibles || [];
  /* Distintivo de «6 · Programar» al día tras crear,
     pausar o borrar, sin esperar a refrescar el proyecto. */
  estado.programacionesResumen = {
    proyectoId: estado.proyectoId,
    activas: programaciones.filter((p) => p.activa).length,
    ilegibles: ilegibles.length,
    enCurso: programaciones.some((p) => p.en_curso),
  };
  /* Franja y distintivo dicen lo mismo que la tarjeta al
     terminar la pasada, sin esperar a recargar el proyecto. */
  if (estado.proyecto &&
      estado.proyecto.id === estado.proyectoId) {
    estado.proyecto.aviso_ultima_pasada =
      datos.aviso_ultima_pasada || null;
    if (estado.proyecto.estado_etapas) {
      estado.proyecto.estado_etapas.programar =
        ilegibles.length
          ? { codigo: "aviso",
              detalle: "hay una programación que no se puede leer" }
          : datos.aviso_ultima_pasada
            ? { codigo: "aviso",
                detalle: datos.aviso_ultima_pasada.tipo ===
                    "destino_no_dejado"
                  ? "el resultado no se dejó en la carpeta destino"
                  : datos.aviso_ultima_pasada.estado === "omitida"
                    ? "la última pasada programada se omitió"
                    : "la última pasada programada no se ejecutó" }
            : estado.programacionesResumen.enCurso
              ? { codigo: "espera",
                  detalle: "pasada programada en curso" }
              : estado.programacionesResumen.activas > 0
                ? { codigo: "espera",
                    detalle: estado.programacionesResumen.activas +
                      (estado.programacionesResumen.activas === 1
                        ? " programación activa esperando su hora"
                        : " programaciones activas esperando su hora") }
                : { codigo: "pendiente",
                    detalle: "sin programaciones activas" };
    }
  }
  pintarFranja();
  const modoTexto = datos.modo_servidor
    ? ((datos.servidor && datos.servidor.texto) || "")
    : ((datos.segundo_plano && datos.segundo_plano.texto) || "");
  const queTrae = fuentesPasada.length
    ? fuentesPasada.map((f) => "«" + f.nombre + "»").join(", ") + "."
    : "Sin fuentes: recalcula con los datos ya cargados.";
  const visibles = programaciones.filter((p) =>
    filtroProgramar === "todas" ||
    (filtroProgramar === "activas" ? p.activa : !p.activa));
  const ilegiblesVisibles = filtroProgramar === "todas" ? ilegibles : [];
  if (!programaciones.length && !ilegibles.length) {
    lista.innerHTML = '<div class="tarjeta"><p>Todavía no hay ' +
      "ninguna programación. Crea la primera con «+ Programar " +
      "desde este proyecto».</p></div>";
  } else if (!visibles.length && !ilegiblesVisibles.length) {
    lista.innerHTML = '<div class="tarjeta"><p>Ninguna ' +
      "programación " + (filtroProgramar === "activas"
        ? "activa" : "pausada") + " en este proyecto.</p></div>";
  } else {
    lista.innerHTML = visibles.map((p) => {
      const historial = (p.historial || []).map((vez) => {
        /* Historial por pasos en llano, sin resumir de más. */
        const pasos = (vez.pasos && vez.pasos.length)
          ? vez.pasos
          : [vez.resumen, vez.error].filter(Boolean);
        return "<li><strong>" + escapar(vez.etiqueta) + "</strong> · " +
          escapar(vez.origen_texto) + " · tocaba el " +
          escapar(vez.prevista_texto) +
          (pasos.length
            ? '<ul class="historial-programacion">' + pasos.map((paso) =>
                "<li>" + escapar(paso) + "</li>").join("") + "</ul>"
            : "") + "</li>";
      }).join("");
      const abierto = detalleAbiertoProgramacion.has(p.id);
      return '<article class="tarjeta programacion" data-programacion="' +
        escapar(p.id) + '">' +
        '<div class="cabecera-programacion">' +
        '<span class="disco-programacion" aria-hidden="true">6</span>' +
        '<div class="titulo-programacion"><h3>' + escapar(p.nombre) +
        "</h3>" +
        '<p class="subtitulo-programacion">Proyecto: ' +
        escapar(nombreProyectoProgramar()) + " · " +
        escapar(subtituloFuentesProgramar(fuentesPasada)) + "</p>" +
        pastillaProgramacion(p) +
        '<p class="resumido-programacion">' +
        escapar(resumidoProgramacion(p, fuentesPasada)) + "</p>" +
        '<button type="button" class="boton secundario ' +
        'boton-detalle-programacion" data-detalle-programacion="' +
        escapar(p.id) + '" aria-expanded="' +
        (abierto ? "true" : "false") + '" aria-controls="detalle-' +
        "programacion-" + escapar(p.id) + '">' +
        (abierto ? "Cerrar detalle" : "Ver detalle") + "</button>" +
        "</div>" + htmlMenuProgramacion(p, false) + "</div>" +
        (avisoEnTarjetaG83 &&
            datos.aviso_ultima_pasada.programacion_id === p.id
          ? htmlAvisoG83 : "") +
        '<div class="detalle-programacion" id="detalle-programacion-' +
        escapar(p.id) + '" role="region" aria-label="Detalle de la ' +
        "programación «" + escapar(p.nombre) + '"' +
        (abierto ? "" : " hidden") + ">" +
        '<dl class="filas-detalle-programacion">' +
        '<div class="fila-detalle-programacion"><dt>Cuándo</dt><dd>' +
        escapar(p.descripcion) +
        (modoTexto ? " " + escapar(modoTexto) : "") + "</dd></div>" +
        '<div class="fila-detalle-programacion"><dt>Qué trae</dt><dd>' +
        escapar(queTrae) + "</dd></div>" +
        '<div class="fila-detalle-programacion"><dt>Qué hace</dt><dd>' +
        "Ejecuta el proyecto entero con los datos actualizados. " +
        escapar(p.destino_texto || "") + "</dd></div>" +
        '<div class="fila-detalle-programacion"><dt>Última vez</dt><dd>' +
        escapar(ultimaVezProgramacion(p)) + "</dd></div>" +
        '<div class="fila-detalle-programacion"><dt>Próxima</dt><dd>' +
        escapar(p.activa ? p.proxima_texto
          : "Pausada: no se ejecutará hasta que la actives") +
        "</dd></div></dl>" +
        '<div class="fila-botones">' +
        '<button type="button" class="boton" ' +
        'data-accion-programacion="ahora" data-id="' + escapar(p.id) +
        '">Ejecutar ahora</button>' +
        '<button type="button" class="boton secundario" ' +
        'data-accion-programacion="alternar" data-id="' + escapar(p.id) +
        '" data-activa="' + (p.activa ? "1" : "0") + '">' +
        (p.activa ? "Pausar" : "Activar") + "</button>" +
        "</div>" +
        '<p class="suave">«Ejecutar ahora» prueba sin mover la ' +
        "próxima vez.</p>" +
        "<h4>Historial</h4>" +
        (historial
          ? '<ul class="historial-programacion">' + historial + "</ul>"
          : '<p class="suave">Todavía no ha tocado ninguna vez.</p>') +
        "</div></article>";
    }).join("") + ilegiblesVisibles.map((p) =>
      /* Ilegible declarada en ambar: se ve, no bloquea y se puede
         borrar desde su menu, sin deshacer al no poder leerse. */
      '<article class="tarjeta programacion" data-programacion="' +
      escapar(p.id) + '">' +
      '<div class="cabecera-programacion">' +
      '<span class="disco-programacion" aria-hidden="true">6</span>' +
      '<div class="titulo-programacion"><h3>' + escapar(p.nombre) +
      "</h3>" +
      '<span class="pastilla-programacion ilegible">⚠ No se puede ' +
      "leer</span>" +
      "<p>" + escapar(p.texto) + "</p></div>" +
      htmlMenuProgramacion(p, true) + "</div></article>").join("");
  }
  if (focoGesto) {
    let destino = null;
    if (focoGesto.reintentar)
      destino = document.querySelector(
        '[data-reintentar-programacion="' + focoGesto.id + '"]');
    else if (focoGesto.ver)
      destino = document.querySelector(
        '[data-ver-programacion="' + focoGesto.id + '"]');
    else if (focoGesto.menu)
      destino = document.querySelector(
        '[data-menu-programacion="' + focoGesto.id + '"]');
    else if (focoGesto.detalle)
      destino = document.querySelector(
        '[data-detalle-programacion="' + focoGesto.id + '"]');
    else if (focoGesto.accion) {
      const candidatos = [...document.querySelectorAll(
        '[data-accion-programacion="' + focoGesto.accion +
        '"][data-id="' + focoGesto.id + '"]')];
      destino = focoGesto.enMenu
        ? candidatos.find((c) => c.closest(".menu-desplegable"))
        : candidatos.find((c) => !c.closest(".menu-desplegable")) ||
          candidatos[0];
    }
    if (destino && !destino.disabled)
      destino.focus({ preventScroll: true });
  }
  /* Si alguna prueba o ejecución está en curso, se refresca sola
     cada pocos segundos mientras la persona sigue en esta pestaña;
     no mueve de pestaña ni roba el foco ni cierra detalle o menu. */
  const enCurso = programaciones.some((p) => p.en_curso);
  if (temporizadorProgramar) clearTimeout(temporizadorProgramar);
  if (enCurso && estado.etapa === "programar") {
    temporizadorProgramar = setTimeout(() => {
      if (estado.etapa === "programar") cargarProgramar().catch(() => {});
    }, 2500);
  }
}
function cerrarMenusProgramacion() {
  menuAbiertoProgramacion = null;
  document.querySelectorAll(".menu-programacion .menu-desplegable")
    .forEach((m) => { m.hidden = true; });
  document.querySelectorAll("[data-menu-programacion]").forEach((b) =>
    b.setAttribute("aria-expanded", "false"));
}
function abrirFormularioProgramacion() {
  $("tarjeta-formulario-programacion").hidden = false;
  $("programacion-nombre").scrollIntoView({ block: "center" });
  $("programacion-nombre").focus({ preventScroll: true });
}
function cerrarFormularioProgramacion() {
  const tarjeta = $("tarjeta-formulario-programacion");
  if (tarjeta) tarjeta.hidden = true;
}
async function cargarProgramar() {
  if (!estado.proyectoId) return;
  const datos = await api("/api/proyectos/" + estado.proyectoId +
    "/programaciones");
  pintarProgramaciones(datos);
}
/* Cruzar el corte recoloca el aviso en su tarjeta o
   separado, sin pedir datos otra vez ni perder detalle/foco. */
window.matchMedia("(max-width: 760px)")
  .addEventListener("change", () => {
    if (estado.etapa === "programar" && ultimosDatosProgramarG83)
      pintarProgramaciones(ultimosDatosProgramarG83);
  });
function salirEdicionProgramacion() {
  programacionEditandoId = null;
  $("titulo-formulario-programacion").textContent = "Nueva programación";
  $("guardar-programacion").textContent = "Crear programación";
  $("formulario-programacion").reset();
  $("horas-extra-programacion").innerHTML = "";
  $("programacion-hora").value = "07:30";
  actualizarDestinoProgramacion();
  actualizarCamposProgramacion();
}
function enfocarTarjetaProgramacion(id) {
  const boton = document.querySelector(
    '[data-detalle-programacion="' + id + '"]') ||
    document.querySelector('[data-menu-programacion="' + id + '"]');
  if (boton) {
    boton.scrollIntoView({ block: "center" });
    boton.focus({ preventScroll: true });
  }
}
$("crear-programacion").addEventListener("click", () => {
  cerrarMenusProgramacion();
  salirEdicionProgramacion();
  abrirFormularioProgramacion();
});
$("boton-deshacer-programacion").addEventListener("click", async () => {
  if (!estado.proyectoId || !deshacerProgramacionId) return;
  const id = deshacerProgramacionId;
  try {
    const restaurada = await api("/api/proyectos/" + estado.proyectoId +
      "/programaciones/" + id + "/restaurar", { method: "POST" });
    deshacerProgramacionId = null;
    $("deshacer-programacion").hidden = true;
    detalleAbiertoProgramacion.add(id);
    await cargarProgramar();
    mensaje("mensaje-programar",
      "Borrado deshecho: «" + restaurada.nombre + "» vuelve con " +
      "su historial.", "exito");
    enfocarTarjetaProgramacion(id);
  } catch (error) {
    mensaje("mensaje-programar", error.message, "fallo");
  }
});
$("descartar-deshacer-programacion").addEventListener("click", () => {
  deshacerProgramacionId = null;
  $("deshacer-programacion").hidden = true;
  $("crear-programacion").focus();
});
/* El aviso puede vivir en su tarjeta (estrecho) o
   separado (PC); el gesto se escucha en toda la etapa, una
   sola vez. */
$("etapa-programar").addEventListener("click", async (evento) => {
  const ver = evento.target.closest("[data-ver-programacion]");
  if (ver) {
    detalleAbiertoProgramacion.add(ver.dataset.verProgramacion);
    const detalle = $("detalle-programacion-" +
      ver.dataset.verProgramacion);
    const botonDetalle = document.querySelector(
      '[data-detalle-programacion="' + ver.dataset.verProgramacion +
      '"]');
    if (detalle) detalle.hidden = false;
    if (botonDetalle) {
      botonDetalle.setAttribute("aria-expanded", "true");
      botonDetalle.textContent = "Cerrar detalle";
      botonDetalle.scrollIntoView({ block: "center" });
      botonDetalle.focus({ preventScroll: true });
    }
    return;
  }
  const boton = evento.target.closest("[data-reintentar-programacion]");
  if (!boton || boton.disabled || !estado.proyectoId) return;
  /* Reintentar = ejecutar ahora la pasada completa de esa
     programacion, sin mover la proxima y sin activarla si esta
     pausada; el aviso solo lo limpia una pasada buena. */
  try {
    await api("/api/proyectos/" + estado.proyectoId +
      "/programaciones/" + boton.dataset.reintentarProgramacion +
      "/ejecutar-ahora", { method: "POST" });
    detalleAbiertoProgramacion.add(boton.dataset.reintentarProgramacion);
    await cargarProgramar();
    mensaje("mensaje-programar",
      "Reintento en marcha.",
      "exito");
  } catch (error) {
    mensaje("mensaje-programar", error.message, "fallo");
  }
});
$("programacion-frecuencia").addEventListener("change",
  actualizarCamposProgramacion);
$("programacion-destino-activo").addEventListener("change",
  actualizarDestinoProgramacion);
for (const id of ["programacion-destino-carpeta",
    "programacion-destino-salida", "programacion-destino-formato",
    "programacion-destino-decimal",
    "programacion-destino-personales"]) {
  $(id).addEventListener("input", actualizarDestinoProgramacion);
  $(id).addEventListener("change", actualizarDestinoProgramacion);
}
$("anadir-hora-programacion").addEventListener("click", () => {
  const campo = anadirHoraExtraProgramacion();
  if (campo) campo.focus();
  resumenFormularioProgramacion();
});
for (const id of ["programacion-dia-semana", "programacion-dia-mes",
    "programacion-hora"]) {
  $(id).addEventListener("input", resumenFormularioProgramacion);
  $(id).addEventListener("change", resumenFormularioProgramacion);
}
$("cancelar-edicion-programacion").addEventListener("click", () => {
  const editando = programacionEditandoId;
  salirEdicionProgramacion();
  cerrarFormularioProgramacion();
  if (editando) enfocarTarjetaProgramacion(editando);
  else $("crear-programacion").focus();
});
$("formulario-programacion").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  if (!estado.proyectoId) return;
  if (!$("programacion-nombre").value.trim()) {
    mensaje("mensaje-programar",
      "Escribe un nombre para esta programación, por ejemplo " +
      "«Ventas de cada mañana».", "fallo");
    $("programacion-nombre").focus();
    return;
  }
  const datos = datosFormularioProgramacion();
  try {
    const guardada = programacionEditandoId
      ? await api("/api/proyectos/" + estado.proyectoId +
          "/programaciones/" + programacionEditandoId, {
            method: "PUT",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(datos),
          })
      : await api("/api/proyectos/" + estado.proyectoId +
          "/programaciones", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(datos),
          });
    salirEdicionProgramacion();
    cerrarFormularioProgramacion();
    detalleAbiertoProgramacion.add(guardada.id);
    await cargarProgramar();
    mensaje("mensaje-programar",
      "Programación «" + guardada.nombre + "» guardada.", "exito");
    enfocarTarjetaProgramacion(guardada.id);
  } catch (error) {
    mensaje("mensaje-programar", error.message, "fallo");
  }
});
/* Mesa de la pasada: soltar o elegir el archivo y el programa
   guarda solo dónde vive. Con copias idénticas no adivina:
   enseña las carpetas y se toca la suya. */
const archivoMesaPendiente = new Map();
function htmlMesaPasada(f) {
  const mesa = f.mesa;
  const boton = mesa.estado === "listo" ? "Cambiar de archivo"
    : mesa.estado === "no_se_encuentra" ? "Volver a elegirlo"
    : "Elegir el archivo";
  const cabecera = mesa.estado === "sin_elegir"
    ? '<p class="mesa-invita">Suelta aquí el archivo de «' +
      escapar(f.nombre) + '» o elígelo.</p>' +
      '<p class="suave">' + escapar(mesa.texto) + "</p>"
    : '<p class="mesa-archivo">' + escapar(mesa.archivo) + "</p>" +
      '<p class="suave mesa-carpeta">' + escapar(mesa.carpeta) +
      "</p>" +
      '<p class="mesa-estado' +
      (mesa.estado === "listo" ? " mesa-lista" : " mesa-falta") +
      '">' + escapar(mesa.texto) + "</p>" +
      '<details class="mesa-ruta"><summary>Ver ruta completa' +
      '</summary><p><code>' + escapar(mesa.ruta_completa) +
      "</code></p></details>";
  return '<div class="mesa-pasada" data-mesa="' + escapar(f.id) +
    '" aria-label="Mesa de «' + escapar(f.nombre) + '">' +
    cabecera +
    '<div class="fila-botones"><button type="button" ' +
    'class="boton secundario" data-elegir-mesa="' + escapar(f.id) +
    '">' + boton + "</button></div>" +
    '<p class="suave mesa-pista">O suéltalo aquí encima.</p>' +
    '<input type="file" class="input-oculto" data-archivo-mesa="' +
    escapar(f.id) + '" aria-label="Elegir el archivo de «' +
    escapar(f.nombre) + '" tabindex="-1">' +
    '<div class="mesa-candidatas" data-candidatas-mesa="' +
    escapar(f.id) + '" hidden></div></div>';
}
async function enviarArchivoMesa(fuenteId, archivo, candidata) {
  const datos = new FormData();
  datos.append("archivo", archivo);
  if (candidata) datos.append("candidata", candidata);
  const respuesta = await api("/api/proyectos/" + estado.proyectoId +
    "/fuentes/" + fuenteId + "/mesa-pasada",
    { method: "POST", body: datos });
  if (respuesta.necesita_elegir) {
    archivoMesaPendiente.set(fuenteId, archivo);
    const zona = document.querySelector(
      '[data-candidatas-mesa="' + fuenteId + '"]');
    if (zona) {
      zona.hidden = false;
      zona.innerHTML = "<p><strong>" + escapar(respuesta.mensaje) +
        "</strong></p>" + respuesta.candidatas.map((c) =>
          '<div class="fila-botones"><button type="button" ' +
          'class="boton secundario" data-candidata-mesa="' +
          escapar(fuenteId) + '" data-ruta-candidata="' +
          escapar(c.ruta) + '">' + escapar(c.carpeta) +
          "</button></div>").join("");
    }
    mensaje("mensaje-programar", respuesta.mensaje, "aviso-msg");
    return;
  }
  archivoMesaPendiente.delete(fuenteId);
  await cargarProgramar();
  mensaje("mensaje-programar", respuesta.mensaje, "exito");
}
async function intentarArchivoMesa(fuenteId, archivo, candidata) {
  if (!archivo || !estado.proyectoId) return;
  /* Localizar dónde vive puede llevar un rato si hay que
     recorrer todo el equipo: se dice mientras tanto. */
  mensaje("mensaje-programar",
    "Buscando dónde vive el archivo en este equipo…", "aviso-msg");
  try {
    await enviarArchivoMesa(fuenteId, archivo, candidata);
  } catch (error) {
    mensaje("mensaje-programar", error.message, "fallo");
  }
}
$("fuentes-pasada").addEventListener("click", async (evento) => {
  const candidata = evento.target.closest("[data-candidata-mesa]");
  if (candidata) {
    const fuenteId = candidata.dataset.candidataMesa;
    await intentarArchivoMesa(fuenteId,
      archivoMesaPendiente.get(fuenteId),
      candidata.dataset.rutaCandidata);
    return;
  }
  const boton = evento.target.closest("[data-elegir-mesa]");
  if (!boton) return;
  const campo = document.querySelector(
    '[data-archivo-mesa="' + boton.dataset.elegirMesa + '"]');
  if (campo) campo.click();
});
$("fuentes-pasada").addEventListener("change", async (evento) => {
  const campo = evento.target.closest("[data-archivo-mesa]");
  if (!campo || !campo.files.length) return;
  await intentarArchivoMesa(
    campo.dataset.archivoMesa, campo.files[0]);
  campo.value = "";
});
$("fuentes-pasada").addEventListener("dragover", (evento) => {
  const mesa = evento.target.closest("[data-mesa]");
  if (!mesa) return;
  evento.preventDefault();
  mesa.classList.add("activa");
});
$("fuentes-pasada").addEventListener("dragleave", (evento) => {
  const mesa = evento.target.closest("[data-mesa]");
  if (mesa) mesa.classList.remove("activa");
});
$("fuentes-pasada").addEventListener("drop", async (evento) => {
  const mesa = evento.target.closest("[data-mesa]");
  if (!mesa) return;
  evento.preventDefault();
  mesa.classList.remove("activa");
  const archivo = evento.dataTransfer &&
    evento.dataTransfer.files[0];
  await intentarArchivoMesa(mesa.dataset.mesa, archivo);
});
$("lista-programaciones").addEventListener("keydown", (evento) => {
  const menu = evento.target.closest(".menu-programacion");
  if (!menu) return;
  const botonMenu = menu.querySelector("[data-menu-programacion]");
  const opciones = [...menu.querySelectorAll(
    ".menu-desplegable button")];
  const indice = opciones.indexOf(document.activeElement);
  if (evento.key === "Escape") {
    evento.preventDefault();
    cerrarMenusProgramacion();
    if (botonMenu) botonMenu.focus();
  } else if (evento.key === "ArrowDown" && opciones.length) {
    evento.preventDefault();
    opciones[(indice + 1) % opciones.length].focus();
  } else if (evento.key === "ArrowUp" && opciones.length) {
    evento.preventDefault();
    opciones[(indice - 1 + opciones.length) % opciones.length].focus();
  } else if (evento.key === "Tab") {
    cerrarMenusProgramacion();
  }
});
document.addEventListener("click", (evento) => {
  if (!evento.target.closest(".menu-programacion"))
    cerrarMenusProgramacion();
});
$("lista-programaciones").addEventListener("click", async (evento) => {
  const botonDetalle = evento.target.closest(
    "[data-detalle-programacion]");
  if (botonDetalle) {
    const id = botonDetalle.dataset.detalleProgramacion;
    const detalle = $("detalle-programacion-" + id);
    const abrir = !detalleAbiertoProgramacion.has(id);
    if (abrir) detalleAbiertoProgramacion.add(id);
    else detalleAbiertoProgramacion.delete(id);
    if (detalle) detalle.hidden = !abrir;
    botonDetalle.setAttribute("aria-expanded",
      abrir ? "true" : "false");
    botonDetalle.textContent = abrir ? "Cerrar detalle" : "Ver detalle";
    return;
  }
  const botonMenu = evento.target.closest("[data-menu-programacion]");
  if (botonMenu) {
    const id = botonMenu.dataset.menuProgramacion;
    const estabaAbierto = menuAbiertoProgramacion === id;
    cerrarMenusProgramacion();
    if (!estabaAbierto) {
      menuAbiertoProgramacion = id;
      const menu = botonMenu.parentElement.querySelector(
        ".menu-desplegable");
      menu.hidden = false;
      botonMenu.setAttribute("aria-expanded", "true");
      const primero = menu.querySelector("button");
      if (primero) primero.focus();
    }
    return;
  }
  const boton = evento.target.closest("[data-accion-programacion]");
  if (!boton || !estado.proyectoId) return;
  const id = boton.dataset.id;
  const accion = boton.dataset.accionProgramacion;
  const enMenu = Boolean(boton.closest(".menu-desplegable"));
  if (enMenu) cerrarMenusProgramacion();
  const base = "/api/proyectos/" + estado.proyectoId + "/programaciones/" + id;
  try {
    if (accion === "alternar") {
      const activar = boton.dataset.activa !== "1";
      const cambiada = await api(base + "/activar", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ activa: activar }),
      });
      await cargarProgramar();
      mensaje("mensaje-programar",
        "Programación «" + cambiada.nombre + "» " +
        (activar ? "activada." : "pausada."),
        "exito");
    } else if (accion === "ahora") {
      await api(base + "/ejecutar-ahora", { method: "POST" });
      detalleAbiertoProgramacion.add(id);
      await cargarProgramar();
      mensaje("mensaje-programar",
        "Prueba en marcha.",
        "exito");
    } else if (accion === "duplicar") {
      const copia = await api(base + "/duplicar", { method: "POST" });
      detalleAbiertoProgramacion.add(copia.id);
      await cargarProgramar();
      mensaje("mensaje-programar",
        "Programación duplicada: «" + copia.nombre + "».", "exito");
      enfocarTarjetaProgramacion(copia.id);
    } else if (accion === "editar") {
      const datos = await api("/api/proyectos/" + estado.proyectoId +
        "/programaciones");
      const p = (datos.programaciones || []).find((x) => x.id === id);
      if (!p) return;
      programacionEditandoId = id;
      $("titulo-formulario-programacion").textContent =
        "Editar programación";
      $("guardar-programacion").textContent = "Guardar cambios";
      $("programacion-nombre").value = p.nombre;
      $("programacion-frecuencia").value = p.frecuencia;
      const horasGuardadas = (p.horas && p.horas.length)
        ? p.horas : [p.hora];
      $("programacion-hora").value = horasGuardadas[0];
      $("horas-extra-programacion").innerHTML = "";
      for (const horaExtra of horasGuardadas.slice(1)) {
        anadirHoraExtraProgramacion(horaExtra);
      }
      if (p.dia_semana !== null && p.dia_semana !== undefined) {
        $("programacion-dia-semana").value = String(p.dia_semana);
      }
      if (p.dia_mes) $("programacion-dia-mes").value = String(p.dia_mes);
      /* Destino declarado o apagado; desmarcar y guardar
         lo quita. */
      $("programacion-destino-activo").checked = Boolean(p.destino);
      if (p.destino) {
        $("programacion-destino-carpeta").value = p.destino.carpeta;
        $("programacion-destino-salida").value = p.destino.salida_id;
        /* Si la salida declarada ya no
           existe, el select no queda vacío en silencio: se enseña
           declarada y guardar nombre u horario la conserva; para
           cambiarla se elige otra salida o se quita el destino. */
        if ($("programacion-destino-salida").value !==
            p.destino.salida_id) {
          const opcion = document.createElement("option");
          opcion.value = p.destino.salida_id;
          opcion.textContent =
            "una salida que ya no existe en este proyecto";
          $("programacion-destino-salida").append(opcion);
          $("programacion-destino-salida").value =
            p.destino.salida_id;
        }
        $("programacion-destino-formato").value = p.destino.formato;
        $("programacion-destino-decimal").value =
          p.destino.decimal_csv === "punto" ? "punto" : "coma";
        $("programacion-destino-personales").checked =
          Boolean(p.destino.incluir_personales);
      }
      actualizarDestinoProgramacion();
      actualizarCamposProgramacion();
      abrirFormularioProgramacion();
    } else if (accion === "eliminar") {
      const tarjeta = boton.closest("[data-programacion]");
      const nombre = tarjeta
        ? tarjeta.querySelector("h3").textContent : "esta programación";
      const ilegible = boton.dataset.ilegible === "1";
      /* Confirmar con Cancelar principal y foco, sin
         dialogo del navegador; rojo solo en borrar. */
      if (!await confirmarCapa({
        titulo: "¿Borrar la programación «" + nombre + "»?",
        texto: ilegible
          ? "Se borrará esta programación ilegible. Al no poder " +
            "leerse no se puede deshacer. El proyecto y sus " +
            "salidas no se tocan."
          : "Se borrará la programación y su historial. Podrás " +
            "deshacerlo con su historial mientras ETLMaster sigue " +
            "abierto; si lo cierras, ya no se podrá. El proyecto " +
            "y sus salidas no se tocan.",
        aceptar: "Borrar programación", peligro: true,
      })) {
        enfocarTarjetaProgramacion(id);
        return;
      }
      const respuesta = await api(base, { method: "DELETE" });
      if (programacionEditandoId === id) {
        salirEdicionProgramacion();
        cerrarFormularioProgramacion();
      }
      detalleAbiertoProgramacion.delete(id);
      await cargarProgramar();
      mensaje("mensaje-programar", respuesta.mensaje, "exito");
      if (respuesta.puede_deshacer) {
        deshacerProgramacionId = id;
        $("deshacer-programacion-texto").textContent =
          respuesta.mensaje;
        $("deshacer-programacion").hidden = false;
        $("boton-deshacer-programacion").focus();
      } else {
        $("crear-programacion").focus();
      }
    }
  } catch (error) {
    mensaje("mensaje-programar", error.message, "fallo");
  }
});
actualizarCamposProgramacion();
