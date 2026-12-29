"use strict";
function cerrarMenus(devolverFoco) {
  const abridor = PD.menuAbiertoPor;
  document.querySelectorAll("[data-menu-dashboard]").forEach((boton) => {
    boton.setAttribute("aria-expanded", "false");
    const menu = $("menu-dashboard-" + boton.dataset.menuDashboard);
    if (menu) menu.hidden = true;
  });
  for (const id of ["dashboard-propuestas-boton",
                    "dashboard-propuestas-edicion"]) {
    const boton = $(id);
    if (boton) boton.setAttribute("aria-expanded", "false");
  }
  PD.menuAbiertoPor = null;
  PD.menuAbiertoId = null;
  /* Esc devuelve el foco a quien abrió:
     propuestas vuelve a «✦ Propuestas», no a body ni a
     Calcular. */
  if (devolverFoco && abridor) {
    devolverFocoSinCaerEnBody(abridor, null);
  }
}
function cerrarFiltrosCategoria() {
  if (!PD.filtrosAbiertos.size) return;
  PD.filtrosAbiertos.clear();
  if (PD.panel) pintarFiltros();
}
function posicionarMenuDashboard(menu, boton) {
  /* El menú se ancla al botón que lo abre y se acota a la
     ventana: el de propuestas nacía
     en x=-20 porque seguía anclado a Calcular con 500 px. */
  menu.style.position = "fixed";
  menu.style.right = "auto";
  /* Traer/Editar son menús de acciones
     (340 px); solo Calcular necesita 500 para propuestas.
     Traer heredaba 500 y nacía ~135 px a la izquierda de su
     botón, bajo Calcular. Ancho fijado antes de medir. */
  const anchoMenu = menu.id === "menu-dashboard-calcular" ? 540 : 340;
  menu.style.width =
    Math.min(anchoMenu, window.innerWidth - 16) + "px";
  menu.style.minWidth = "0";
  menu.style.maxWidth =
    Math.min(anchoMenu, window.innerWidth - 16) + "px";
  const cajaBoton = boton.getBoundingClientRect();
  const ancho = menu.getBoundingClientRect().width ||
    Math.min(anchoMenu, window.innerWidth - 16);
  const izquierda = Math.max(8, Math.min(cajaBoton.left,
    window.innerWidth - ancho - 8));
  const arriba = cajaBoton.bottom + 6;
  menu.style.left = izquierda + "px";
  menu.style.top = arriba + "px";
  menu.style.maxHeight =
    Math.max(180, window.innerHeight - arriba - 12) + "px";
}
function abrirMenuDashboard(nombre, boton) {
  const menu = $("menu-dashboard-" + nombre);
  if (!menu || !boton) return false;
  const yaAbierto = !menu.hidden &&
    PD.menuAbiertoId === nombre && PD.menuAbiertoPor === boton;
  cerrarMenus();
  if (yaAbierto) {
    devolverFocoSinCaerEnBody(boton, null);
    return false;
  }
  /* Una sola capa desplegable: el panel de categorías
     del filtro Canal no queda abierto bajo propuestas. */
  cerrarFiltrosCategoria();
  menu.hidden = false;
  PD.menuAbiertoPor = boton;
  PD.menuAbiertoId = nombre;
  posicionarMenuDashboard(menu, boton);
  /* Reanclaje tras el pintado: si la barra
     se mueve al abrir (texto de guardado, panel largo), el
     menú fijo quedaba desplazado ~un botón de su botón. */
  requestAnimationFrame(() => {
    if (!menu.hidden && PD.menuAbiertoId === nombre) {
      posicionarMenuDashboard(menu, boton);
    }
  });
  setTimeout(() => {
    if (!menu.hidden && PD.menuAbiertoId === nombre) {
      posicionarMenuDashboard(menu, boton);
    }
  }, 120);
  const botonMenu = document.querySelector(
    '[data-menu-dashboard="' + nombre + '"]');
  if (botonMenu) botonMenu.setAttribute("aria-expanded", "true");
  if (boton.id === "dashboard-propuestas-boton" ||
      boton.id === "dashboard-propuestas-edicion") {
    boton.setAttribute("aria-expanded", "true");
  }
  const alDesplazar = () => {
    if (menu.hidden || PD.menuAbiertoId !== nombre) {
      window.removeEventListener("scroll", alDesplazar, true);
      window.removeEventListener("resize", alDesplazar);
      return;
    }
    posicionarMenuDashboard(menu, boton);
  };
  window.addEventListener("scroll", alDesplazar, true);
  window.addEventListener("resize", alDesplazar);
  return true;
}

/* ---------- Pieza lenta en su hueco (visual elegida) ----------
   Esqueleto con la forma de la pieza y texto llano con lo que se
   sabe de verdad, sin porcentaje inventado. Primera pintura: el
   esqueleto sale de la definición guardada (endpoint barato, sin
   calcular) y solo si la espera pasa de 400 ms (el temporizador vive en cargarInformes). Si el panel ya está
   pintado con cifras verdaderas, nunca se sustituyen por un
   esqueleto: eso es recálculo y conserva su cifra marcada.
   Honestidad: en primera pintura el resto del panel aún no está
   listo (llega en la misma petición), así que el texto dice que
   se puede seguir con el resto de la aplicación; «el resto del
   panel ya está listo» solo se dice en recálculo, donde es verdad. */
const ESPERA_LARGA_MS = 30000;
const UMBRAL_ESQUELETO_MS = 400;
function filasConocidasPanel() {
  const arranque = (typeof arranqueActual === "function"
    ? arranqueActual() : null) || {};
  const perfil = arranque.perfil || {};
  if (Number(perfil.num_filas) > 0) return Number(perfil.num_filas);
  const salidas = (estado.dashboard && estado.dashboard.arranque &&
    estado.dashboard.arranque.salidas) || [];
  const maximo = salidas.reduce((max, salida) =>
    Math.max(max, Number(salida.num_filas) || 0), 0);
  return maximo || null;
}
function textoCalculandoFilas(filas) {
  return filas
    ? "Calculando con " + Number(filas).toLocaleString("es-ES") +
      " filas…"
    : "Calculando tu panel…";
}
function textoRestoPanel(exceptoId) {
  /* Texto verdadero: «el resto ya está
     listo» solo si ninguna otra pieza sigue calculando o
     actualizando; en primera pintura de muchas piezas no lo
     está y se dice lo que sí pasa. */
  const quedaOtra = (PD.panel ? piezas() : []).some((otra) =>
    otra.id !== exceptoId &&
    ((otra.datos && otra.datos.calculando) ||
      PD.actualizando.has(otra.id)));
  return quedaOtra
    ? "Cada pieza aparecerá en su hueco en cuanto esté calculada."
    : "El resto del panel ya está listo.";
}
function formaEsqueletoHtml(tipo, subtipo, rol) {
  /* Forma de verdad: mapa como mapa, línea
     como línea, anillo como anillo; nunca barras para todo. */
  const forma = subtipo || (rol === "alertas" ? "alerta" : tipo);
  if (forma === "mapa" || forma === "mapa_puntos" ||
      forma === "mapa_calor" || rol === "geo") {
    return '<div class="esqueleto-forma esqueleto-mapa" ' +
      'aria-hidden="true"><svg viewBox="0 0 100 70" ' +
      'class="esqueleto-svg"><path d="M8 18 L34 8 L62 12 L88 20 ' +
      'L92 44 L74 62 L44 66 L16 56 L6 36 Z" ' +
      'class="esqueleto-siluetas"/><circle cx="34" cy="30" r="4" ' +
      'class="esqueleto-punto"/><circle cx="58" cy="24" r="3" ' +
      'class="esqueleto-punto"/><circle cx="66" cy="44" r="5" ' +
      'class="esqueleto-punto"/><circle cx="42" cy="50" r="3" ' +
      'class="esqueleto-punto"/></svg></div>';
  }
  if (forma === "linea" || rol === "tendencia") {
    return '<div class="esqueleto-forma esqueleto-linea" ' +
      'aria-hidden="true"><svg viewBox="0 0 100 60" ' +
      'class="esqueleto-svg"><polyline points="4,48 22,36 40,42 ' +
      '58,22 76,28 96,12" class="esqueleto-trazo"/></svg></div>';
  }
  if (forma === "anillo" || rol === "proporcion") {
    return '<div class="esqueleto-forma esqueleto-anillo" ' +
      'aria-hidden="true"><svg viewBox="0 0 60 60" ' +
      'class="esqueleto-svg"><circle cx="30" cy="30" r="22" ' +
      'class="esqueleto-anillo-circulo"/></svg></div>';
  }
  if (forma === "dispersion") {
    return '<div class="esqueleto-forma" aria-hidden="true">' +
      '<svg viewBox="0 0 100 60" class="esqueleto-svg">' +
      [[18,44],[34,30],[48,38],[62,20],[78,26],[88,12]].map(
        (pt) => '<circle cx="' + pt[0] + '" cy="' + pt[1] +
          '" r="3.5" class="esqueleto-punto"/>').join("") +
      "</svg></div>";
  }
  if (tipo === "alerta" || forma === "alerta") {
    return '<div class="esqueleto-forma esqueleto-alerta" ' +
      'aria-hidden="true"><span class="esqueleto-semaforo"></span>' +
      '<span class="esqueleto-barra"></span>' +
      '<span class="esqueleto-barra esqueleto-corta"></span></div>';
  }
  if (tipo === "indicador") {
    return '<div class="esqueleto-forma" aria-hidden="true">' +
      '<span class="esqueleto-barra esqueleto-valor"></span>' +
      '<span class="esqueleto-barra esqueleto-corta"></span></div>';
  }
  if (tipo === "tabla") {
    return '<div class="esqueleto-forma" aria-hidden="true">' +
      '<span class="esqueleto-barra"></span>'.repeat(5) + "</div>";
  }
  if (tipo === "grafico") {
    return '<div class="esqueleto-forma esqueleto-grafico" ' +
      'aria-hidden="true">' +
      [45, 70, 55, 90, 65, 80].map((alto) =>
        '<span class="esqueleto-columna" style="height:' + alto +
        '%"></span>').join("") + "</div>";
  }
  return '<div class="esqueleto-forma" aria-hidden="true">' +
    '<span class="esqueleto-barra"></span>' +
    '<span class="esqueleto-barra esqueleto-corta"></span></div>';
}
/* Único aviso visible de carga del panel: titular y una línea,
   en el lienzo. La barra ya no repite el aviso y el anuncio para
   lector de pantalla va aparte, sin sitio visible. */
function avisoCargaPanelHtml(componiendo) {
  /* «Componiendo tu panel…» solo cuando de verdad hay piezas
     calculando; en la primera entrada el panel nace vacío y
     componer es gesto expreso, no se anuncia lo que no va a
     pasar. */
  return '<div class="aviso-carga-panel" role="status">' +
    "<strong>Cargando tu dashboard</strong>" +
    '<p class="suave">' + (componiendo
      ? "Componiendo tu panel desde tus salidas finales…"
      : "Abriendo tu panel…") + "</p></div>";
}
function pintarEsqueleto(datos) {
  const zona = $("dashboard-lienzo");
  if (!zona) return false;
  /* Cifras verdaderas ya pintadas: no se borran por un esqueleto. */
  if (zona.querySelector("[data-pieza]")) return false;
  const paneles = (datos && datos.paneles) || [];
  let recordado = null;
  try {
    recordado = paneles.find((panel) => panel.id ===
      localStorage.getItem(
        "etlmaster-panel-" + estado.proyectoId)) || null;
  } catch (error) { recordado = null; }
  const panel = recordado || paneles[0] || null;
  const filas = ((datos && datos.salidas) || []).reduce(
    (max, salida) => Math.max(max, Number(salida.num_filas) || 0), 0);
  const piezasReales = panel && panel.piezas && panel.piezas.length
    ? panel.piezas : null;
  estado.esqueletoLimite = {
    filas: filas || null,
    limites: (datos && datos.limites) || null,
    salida_limite: (panel && panel.salida_limite) || null,
    salida_limite_origen:
      (panel && panel.salida_limite_origen) || null,
    /* Sin piezas reales no hay nada calculando ni banda de
       límite que ofrecer: la banda nace al componer. */
    sin_piezas: !piezasReales,
  };
  pintarLimitePanel();
  if (!piezasReales) {
    zona.innerHTML = avisoCargaPanelHtml(false);
    anunciar("Cargando tu dashboard…");
    return true;
  }
  const texto = textoCalculandoFilas(filas || null) +
    " Cada pieza aparecerá en su hueco en cuanto esté calculada; " +
    "puedes seguir usando el resto de la aplicación.";
  const piezasEsqueleto = piezasReales;
  zona.innerHTML =
    avisoCargaPanelHtml(true) +
    '<div class="esqueleto-rejilla" aria-busy="true" ' +
    'aria-label="Panel calculando">' +
    piezasEsqueleto.map((pieza) => {
      const pos = pieza.posicion || {};
      const x = Math.min(11, Math.max(0, Number(pos.x) || 0));
      const y = Math.max(0, Number(pos.y) || 0);
      const ancho = Math.min(12 - x, Math.max(1,
        Number(pos.ancho) || 4));
      const alto = Math.max(1, Number(pos.alto) || 2);
      return '<article class="tarjeta pieza-dashboard ' +
        'pieza-esqueleto" data-esqueleto-pieza="' +
        escapar(pieza.id || "") + '" style="grid-column:' +
        (x + 1) + " / span " + ancho + ";grid-row:" + (y + 1) +
        " / span " + alto + '">' +
        "<h3>" + escapar(pieza.titulo || "Pieza") + "</h3>" +
        formaEsqueletoHtml(pieza.tipo, pieza.subtipo, pieza.rol) + "</article>";
    }).join("") + "</div>";
  anunciar(texto);
  return true;
}
function marcarEsperaLarga(alReintentar) {
  /* Tiempo límite con salida: no se aborta en
     silencio ni se mata un cálculo legítimo; se dice qué ha
     pasado y qué puede hacer, y el resto sigue vivo. */
  const zona = $("dashboard-lienzo");
  if (!zona || zona.querySelector("[data-espera-larga]")) return;
  /* Con piezas ya pintadas en su hueco
     manda el aviso de cada pieza a los 30 s, con quitar la
     pieza; el aviso de panel solo queda si el armazón aún no
     ha llegado y no hay hueco donde decirlo. Muestra no se
     ofrece: no existe cálculo con muestra de pieza. */
  if (zona.querySelector("[data-pieza]")) return;
  const aviso = document.createElement("div");
  aviso.className = "tarjeta aviso-espera-larga";
  aviso.setAttribute("data-espera-larga", "1");
  aviso.setAttribute("role", "alert");
  aviso.innerHTML =
    "<h3>Está tardando más de lo normal</h3>" +
    "<p>El panel sigue calculando y no se ha perdido nada. " +
    "Puedes seguir esperando, seguir usando el resto de la " +
    "aplicación o reintentar la carga." +
    ((estado.esqueletoLimite && estado.esqueletoLimite.filas >
      (Number((estado.esqueletoLimite.limites || {})
        .filas_prometidas) || 200000))
      ? " Esta salida supera el límite probado: en la banda de " +
        "arriba tienes las salidas (agregar antes de pintar, " +
        "muestra declarada o seguir donde es seguro)."
      : "") + "</p>" +
    '<span class="fila-botones">' +
    '<button type="button" class="boton" ' +
    'data-espera-seguir="1">Seguir esperando</button>' +
    '<button type="button" class="boton secundario" ' +
    'data-espera-reintentar="1">Reintentar</button></span>';
  zona.prepend(aviso);
  aviso.querySelector("[data-espera-seguir]")
    .addEventListener("click", () => {
      aviso.remove();
      anunciar("Sigues esperando: el panel aparecerá en cuanto " +
        "esté calculado.");
    });
  aviso.querySelector("[data-espera-reintentar]")
    .addEventListener("click", () => {
      if (typeof alReintentar === "function") alReintentar();
    });
  anunciar("El panel está tardando más de lo normal. Sigue " +
    "calculando y no se ha perdido nada: puedes seguir " +
    "esperando o reintentar.");
}
function pintarErrorEspera(texto, alReintentar) {
  /* Error en su hueco, no pantalla caída. */
  const zona = $("dashboard-lienzo");
  if (!zona) return;
  zona.innerHTML =
    '<div class="tarjeta aviso-espera-larga" role="alert" ' +
    'data-error-panel="1">' +
    "<h3>No se ha podido cargar el panel</h3><p>" +
    escapar(texto || "La aplicación no ha respondido.") +
    "</p><p>No se ha perdido nada: tus datos siguen guardados. " +
    "Puedes reintentar o seguir con el resto de la aplicación.</p>" +
    '<span class="fila-botones"><button type="button" ' +
    'class="boton" data-espera-reintentar="1">Reintentar</button>' +
    "</span></div>";
  const boton = zona.querySelector("[data-espera-reintentar]");
  if (boton) boton.addEventListener("click", () => {
    if (typeof alReintentar === "function") alReintentar();
  });
}

/* ---------- Entrada: pintar desde el dashboard cargado ---------- */
function limpiarParaProyecto(proyectoId) {
  if (PD.proyectoId === proyectoId && PD.panel) return;
  if (PD.rejilla) { try { PD.rejilla.destroy(false); } catch (e) {} PD.rejilla = null; }
  for (const grafico of PD.graficos) { try { grafico.dispose(); } catch (e) {} }
  PD.graficos = []; PD.panel = null; PD.proyectoId = proyectoId;
  PD.blancoSinGuardar = false; PD.panelAnteriorBlanco = null;
  PD.editando = false; PD.historial = []; PD.rehacer = []; PD.sucioSesion = false;
  PD.fotoInicialSesion = null; PD.seleccionada = null;
  PD.detalleEstado.clear(); PD.guiaPara = null; PD.guiaManual = false;
  PD.actualizando.clear(); PD.rangoSinAplicar.clear();
  PD.filtrosAbiertos.clear();
  PD.compararAbierta = false; PD.compararModoPendiente = null;
  PD.objetivoSinAplicar = undefined; PD.categoriaSinAplicar = undefined;
  PD.columnaSinAplicar = undefined; PD.elegidaSinAplicar = undefined;
  PD.compararErrorObjetivo = "";
  cerrarDialogosDashboard(); cerrarMenus();
  for (const id of ["dashboard-lienzo", "dashboard-paneles",
    "dashboard-propuestas", "dashboard-contexto-texto",
    "dashboard-copias-conservadas"]) {
    const zona = $(id); if (zona) zona.innerHTML = "";
  }
  const contexto = $("dashboard-contexto"); if (contexto) contexto.hidden = true;
  limpiarMensajeHeredado();
}
function pintar(dashboard) {
  const paneles = dashboard.paneles || [];
  // El panel activo pertenece a un proyecto: al cambiar de proyecto
  // nunca se conserva el anterior, aunque ambos tengan panel por
  // defecto con el mismo id «por-defecto» (contaminaría el destino
  // con piezas del origen al editar y guardar allí).
  const cambioProyecto = PD.proyectoId !== estado.proyectoId;
  if (cambioProyecto) {
    PD.blancoSinGuardar = false;
    PD.panelAnteriorBlanco = null;
    /* Ni marcas ni tecleado de rango del proyecto anterior: los id
       de pieza se repiten entre proyectos. */
    PD.actualizando.clear();
    PD.rangoSinAplicar.clear();
    PD.filtrosAbiertos.clear();
  }
  /* El blanco local no está en la API: recargar informes en su
     sesión no lo pisa ni cierra la edición. */
  const blancoVivo = PD.blancoSinGuardar && PD.editando && !cambioProyecto;
  if (!blancoVivo && (cambioProyecto || !PD.panel ||
      !paneles.some((p) => p.id === PD.panel.id))) {
    let recordado = null;
    try {
      recordado = paneles.find((p) => p.id ===
        localStorage.getItem(
          "etlmaster-panel-" + estado.proyectoId)) || null;
    } catch (error) { recordado = null; }
    const primero = recordado ||
      (paneles.length ? paneles[0] : null);
    const pendiente = primero
      ? PD.pendientes.get(claveGuardado(estado.proyectoId, primero.id))
      : null;
    PD.panel = pendiente
      ? JSON.parse(JSON.stringify(pendiente.panel))
      : (primero ? JSON.parse(JSON.stringify(primero)) : null);
    PD.historial = []; PD.rehacer = [];
    PD.editando = false;
    PD.sucioSesion = false;
    PD.fotoInicialSesion = null;
    PD.seleccionada = null;
    limpiarMensajeHeredado();
  } else if (!PD.editando) {
    const pendiente = PD.pendientes.get(
      claveGuardado(estado.proyectoId, PD.panel.id));
    if (pendiente) {
      PD.panel = JSON.parse(JSON.stringify(pendiente.panel));
    } else {
      const fresco = paneles.find((p) => p.id === PD.panel.id);
      if (fresco) PD.panel = JSON.parse(JSON.stringify(fresco));
    }
  }
  PD.proyectoId = estado.proyectoId;
  const destino = $("dashboard-copiar-destino");
  if (destino && typeof proyectosCache !== "undefined") {
    destino.innerHTML = '<option value="">Copiar a otro proyecto…</option>' +
      proyectosCache.filter((p) => !p.eliminado_en).filter((p) => p.id !== estado.proyectoId)
        .map((p) => '<option value="' + escapar(p.id) + '">' +
          escapar(p.nombre) + "</option>").join("");
  }
  const conservadas = (dashboard.copias_conservadas || []);
  const zonaCopias = $("dashboard-copias-conservadas");
  if (zonaCopias) {
    zonaCopias.innerHTML = conservadas.length
      ? '<div class="tarjeta copias-conservadas"><h3>Copias fijas de hoy conservadas</h3>' +
        "<p class='suave'>El registro de sus copias fijas de hoy se conserva.</p><ul class='limpia'>" + conservadas.map((copia) =>
          "<li>«" + escapar(copia.informe_nombre || "Informe eliminado") +
          "» · " + escapar(fechaLegible(copia.fecha)) + " · " +
          escapar(copia.destino) + "</li>").join("") + "</ul></div>"
      : "";
  }
  pintarTodo();
  /* Chip de avisos al entrar en el proyecto; si la
     cuenta subió con el panel abierto se anuncia sin mover
     el foco ni tapar controles. */
  refrescarChipAvisos(true);
}
async function cargarCalidad() {
  const zona = $("calidad-proyecto-activo");
  if (!zona || !estado.proyectoId) { if (zona) zona.hidden = true; return; }
  try {
    // Payload propio de calidad: sin paneles ni informes, y sin
    // pisar el dashboard cargado de la pestaña Dashboard.
    const calidad = await api("/api/proyectos/" +
      encodeURIComponent(estado.proyectoId) + "/dashboard/calidad");
    pintarCalidadProyecto(calidad);
  } catch (error) { zona.hidden = true; }
}

/* ---------- Enlaces de la barra y atajos ---------- */
async function componerDesdeSalida(salidaId) {
  // Componer un panel nuevo desde la salida elegida: sin
  // elección, desde la principal; el resto de salidas se ofrece
  // en «Calcular» con su nombre y sus filas.
  cerrarMenus();
  try {
    if (!await asegurarPanelGuardado()) return;
    /* Aquí sí se compone de verdad: la espera se anuncia
       antes de pedirla (la primera vez con una salida grande
       tarda; con la caché caliente es un momento). */
    mensaje("mensaje-informes",
      "Componiendo tu panel desde tus salidas…", "exito");
    anunciar("Componiendo tu panel desde tus salidas…");
    const creado = await apiJson(
      "/api/proyectos/" + encodeURIComponent(estado.proyectoId) +
      "/dashboard/arranque", "POST",
      salidaId ? { salida_id: salidaId } : {});
    await cargarInformes();
    const paneles = estado.dashboard.paneles || [];
    const panel = paneles.find((p) => p.id === creado.id);
    if (panel) {
      PD.panel = JSON.parse(JSON.stringify(panel));
      PD.historial = []; PD.rehacer = [];
      PD.editando = false;
      PD.sucioSesion = false;
      PD.fotoInicialSesion = null;
      limpiarMensajeHeredado();
      // El mensaje empuja el lienzo: nace antes de medirlo.
      mensaje("mensaje-informes",
        "Panel compuesto desde tus salidas: «" + creado.nombre + "».", "exito");
      iniciarUmbralEsqueleto();
      pintarTodo();
    }
  } catch (error) { mensajeFalloLimite(error.message); }
}
async function crearPanelEnBlanco() {
  /* /: panel nuevo en blanco a un clic, sin heredar
     piezas, filtros ni memoria de guía, y sin tocar la API: nace
     solo en esta sesión y solo existe en el servidor al pulsar
     «Guardar». Salir sin guardar lo retira. */
  cerrarMenus();
  cerrarDialogosDashboard();
  if (PD.blancoSinGuardar) {
    anunciar("Ya estás en un panel en blanco sin guardar: " +
      "guárdalo o sal sin guardar para retirarlo.");
    return;
  }
  /* El panel 21 se rechaza al pedirlo en sesión, no al
     guardar; mismo texto en llano que el servidor y sin crear
     nada ni tocar el panel que se mira. */
  const maxPaneles = Number(limitesPanel().paneles_por_proyecto) || 20;
  const guardados = ((estado.dashboard && estado.dashboard.paneles) || [])
    .filter((p) => p.guardado !== false && p.id !== "por-defecto").length;
  if (guardados >= maxPaneles) {
    const texto = "Este proyecto ya tiene " + maxPaneles +
      " paneles, el máximo por proyecto: borra uno antes de " +
      "crear, duplicar o copiar otro. No se ha creado nada. " +
      "El porqué está en «Qué promete ETLMaster», en Ajustes " +
      "y ayuda.";
    mensajeFalloLimite(texto);
    anunciar(texto);
    return;
  }
  if (PD.editando && PD.sucioSesion) {
    if (!await confirmarDashboard("Panel en blanco",
        "Tienes cambios sin guardar en esta sesión. " +
        "¿Guardarlos y crear el panel en blanco?",
        "Guardar y crear", "Seguir aquí", "llano")) return;
    if (!await guardarSesion()) return;
  }
  PD.panelAnteriorBlanco = PD.panel
    ? JSON.parse(JSON.stringify(PD.panel)) : null;
  PD.panel = {
    id: "blanco-sin-guardar-" + Date.now(),
    nombre: "Panel en blanco",
    guardado: false,
    definicion: { version: 1, modo_vista: "panel", zoom: 1,
      filtros: [], piezas: [] },
  };
  PD.blancoSinGuardar = true;
  PD.historial = []; PD.rehacer = [];
  PD.seleccionada = null;
  limpiarMensajeHeredado();
  entrarEdicion();
  PD.sucioSesion = true;
  pintarEstadoSesion();
  mensaje("mensaje-informes",
    "Panel en blanco en esta sesión, aún sin guardar: añade tu " +
    "primera pieza o compone desde tus salidas en «Calcular». " +
    "No existirá en el servidor hasta que pulses «Guardar».",
    "exito");
  anunciar("Panel en blanco en edición, sin guardar. Nada se " +
    "guarda solo: guarda el panel cuando quieras; salir sin " +
    "guardar lo retira.");
}
async function borrarTodoPanel() {
  /*Borrar todo dentro de la sesión: piezas, filtros y
     memoria del arranque se van juntos y se dice; deshacer en la
     sesión o salir sin guardar lo devuelve, y la API no cambia
     hasta «Guardar». */
  cerrarMenus();
  if (!PD.panel) return;
  if (!piezas().length && !definicion().filtros.length) {
    anunciar("El panel ya está en blanco: no hay nada que borrar.");
    return;
  }
  if (!await confirmarDashboard("Borrar todo",
      "¿Borrar todas las piezas y empezar en blanco? " +
      "También se van los filtros puestos y la memoria de " +
      "propuestas de este panel. Se puede deshacer con Ctrl+Z " +
      "dentro de esta sesión, antes de guardar; nada se guarda " +
      "hasta pulsar «Guardar».",
      "Borrar todo", "Cancelar", "peligro")) return;
  if (!PD.editando) entrarEdicion();
  cerrarDialogosDashboard();
  cambiar((def) => {
    def.piezas = [];
    def.filtros = [];
    delete def.arranque;
  }, "Borrar todo y empezar en blanco");
  PD.seleccionada = null;
  pintarTodo();
  /* Aceptado desde el editor, cerrar
     el editor dejaba el foco en BODY; queda en un control
     visible de la edición. */
  if (!document.activeElement ||
      document.activeElement === document.body) {
    devolverFocoSinCaerEnBody($("dashboard-anadir"), null);
  }
  anunciar("Panel en blanco en esta sesión. Deshacer lo devuelve; " +
    "guarda el panel para que quede así.");
}
/* ---------- Editor flotante «Avisarme cuando…» ----------
   Visual elegida: desde el indicador, frase por
   piezas, propuesta desde el histórico explicada, «dentro de
   ETLMaster al entrar» y silencio salvo urgente. El editor solo
   presenta y recoge: frase, propuesta, vista previa y evaluación
   salen del servidor (mismo productor que el panel); aquí no se
   calcula ningún umbral ni episodio. El resultado de guardar
   se dice en este flotante y en la pieza, y queda en el
   centro de avisos B de la barra. Sin correo, sin
   aviso con la app cerrada y. */
const ROLES_ALERTABLES_AVISO = [
  "indicador_medida", "indicador_media", "indicador_maximo",
  "indicador_registros", "indicador_booleana", "indicador_distintos",
];
const editorAviso = {
  pieza: null, receta: null, salidaId: null, recorte: null,
  recorteDeclarado: "", contexto: null, editandoId: null,
  focoPrevio: null, secuencia: 0, secuenciaPropuesta: 0,
  temporizador: null,
  deshacerToken: null, deshacerProyectoId: null,
  confirmandoBorrarId: null, propuestaAplicada: false, propuestaValores: {},
  desdeCentro: false, origenPanelId: undefined,
  origenPiezaId: undefined,
};
function recetaPieza(pieza) {
  return (pieza && pieza.opciones && pieza.opciones.arranque) || {};
}
function esAlertableAviso(pieza) {
  const receta = recetaPieza(pieza);
  return Boolean(pieza && !pieza.informe_id &&
    ROLES_ALERTABLES_AVISO.includes(receta.rol) &&
    (receta.salida_id || definicion().salida_id));
}
function botonAvisoHtml(pieza) {
  /* En las piezas de datos enviadas el aviso de regla se
     recoge al centro de avisos de la barra secundaria; su forma
     final es de y no compite con la cifra. */
  if (recetaEnviado(pieza)) return "";
  /* A un gesto desde la cifra que se mira; en la
     pieza no alertable la misma entrada declara qué cifras
     pueden avisar en v1, sin fingir. */
  return '<button type="button" class="boton secundario boton-aviso" ' +
    'data-aviso-pieza="' + escapar(pieza.id) + '" aria-haspopup="dialog" ' +
    'aria-label="Avisarme cuando… en «' + escapar(pieza.titulo) +
    '»">' + "Avisarme cuando…</button>";
}
function recorteCongeladoDePieza(pieza) {
  /* El recorte que de verdad recorta esta cifra ahora mismo
filtros de la barra + cruce aplicable, con
     la misma regla que el productor (pulsar una barra filtra el
     resto; la pieza pulsada sigue enseñando su reparto). El
     periodo que se mira hoy no se congela como mes concreto:
     se vigila cada ventana que se elija en la frase. */
  const filtros = [];
  const declarados = [];
  for (const filtro of definicion().filtros || []) {
    const receta = recetaPieza(filtro);
    const seleccion = (filtro.datos || {}).seleccion;
    if (receta.rol === "filtro_categoria" && seleccion &&
        seleccion.length) {
      filtros.push({ columna: receta.columna,
        valores: [...seleccion] });
      declarados.push(receta.columna);
    } else if (receta.rol === "filtro_rango" && seleccion &&
        (seleccion.desde !== null && seleccion.desde !== undefined ||
         seleccion.hasta !== null && seleccion.hasta !== undefined)) {
      const rango = { columna: receta.columna };
      if (seleccion.desde !== null && seleccion.desde !== undefined) {
        rango.desde = Number(seleccion.desde);
      }
      if (seleccion.hasta !== null && seleccion.hasta !== undefined) {
        rango.hasta = Number(seleccion.hasta);
      }
      filtros.push(rango);
      declarados.push(receta.columna);
    }
  }
  const cruce = interaccionActual().cruce;
  let cruceCongelado = null;
  let cruceNoRecorta = false;
  if (cruce && cruce.columna &&
      (cruce.valor !== null && cruce.valor !== undefined ||
       (cruce.valores || []).length)) {
    const receta = recetaPieza(pieza);
    if (cruce.pieza_id === pieza.id && receta.columna &&
        receta.columna === cruce.columna) {
      cruceNoRecorta = true;
    } else {
      cruceCongelado = {
        columna: cruce.columna,
        valores: [...(cruce.valores || [cruce.valor])],
        ...(cruce.excluir ? { excluir: true } : {}),
        ...(cruce.pieza_id ? { pieza_id: cruce.pieza_id } : {}),
      };
      declarados.push(cruce.columna);
    }
  }
  return {
    recorte: { filtros,
      ...(cruceCongelado ? { cruce: cruceCongelado } : {}) },
    columnas: declarados, cruceNoRecorta,
  };
}
function textoRecorteEditor() {
  /* Recorte declarado en llano antes de guardar, con los
     valores personales tapados en cuanto el servidor dice qué
     columnas lo son: la columna se nombra, el valor no. */
  const personales = new Set(
    (editorAviso.contexto || {}).columnas_personales || []);
  const partes = [];
  const valorTexto = (columna, valores) => personales.has(columna)
    ? "un cliente (dato personal oculto)"
    : valores.map(String).join(", ");
  for (const filtro of editorAviso.recorte.filtros || []) {
    if (filtro.valores) {
      partes.push((filtro.excluir ? "sin " : "con ") + filtro.columna +
        " = " + valorTexto(filtro.columna, filtro.valores) +
        (filtro.excluir ? " (el resto)" : ""));
    } else {
      partes.push("con " + filtro.columna +
        (filtro.desde !== undefined ? " desde " + filtro.desde : "") +
        (filtro.hasta !== undefined ? " hasta " + filtro.hasta : ""));
    }
  }
  const cruce = editorAviso.recorte.cruce;
  if (cruce) {
    partes.push("con el cruce " + (cruce.excluir ? "sin " : "") +
      cruce.columna + " = " + valorTexto(cruce.columna, cruce.valores) +
      (cruce.excluir ? " (el resto)" : ""));
  }
  if (!partes.length) {
    return "Sin filtros ni cruce: se vigila la cifra entera de " +
      "la salida. El recorte queda fijo tal cual al guardar; " +
      "mirar el panel de otra forma después no lo cambia.";
  }
  return "Recorte que quedará fijo al guardar: " + partes.join(", ") +
    ". Mirar el panel de otra forma después no lo cambia; el " +
    "periodo concreto que miras hoy no se congela: se vigila " +
    "periodo a periodo, como elijas abajo (cada día, cada " +
    "semana, cada mes o cada año).";
}
function rutaAvisos(sufijo) {
  return "/api/proyectos/" + encodeURIComponent(estado.proyectoId) +
    "/dashboard/avisos" + sufijo;
}
function errorEditorAviso(texto, campoId) {
  const caja = $("aviso-editor-error");
  if (caja) {
    caja.textContent = texto || "";
    caja.hidden = !texto;
  }
  if (texto) anunciar(texto);
  if (campoId) {
    const campo = $(campoId);
    if (campo) {
      campo.setAttribute("aria-invalid", "true");
      campo.focus({ preventScroll: true });
    }
  }
}
function limpiarErroresEditorAviso() {
  errorEditorAviso("");
  document.querySelectorAll("#dialogo-aviso-editor [aria-invalid]")
    .forEach((campo) => campo.removeAttribute("aria-invalid"));
  document.querySelectorAll("#dialogo-aviso-editor .aviso-campo-error")
    .forEach((nodo) => { nodo.textContent = ""; });
}
function errorCampoAviso(campoId, texto) {
  /* Error que enseña junto al campo, sin perder lo escrito y
     con el foco en el problema. */
  const campo = $(campoId);
  const zona = $(campoId + "-error");
  if (zona) zona.textContent = texto;
  if (campo) {
    campo.setAttribute("aria-invalid", "true");
    enfocarVisible(campo);
  }
  anunciar(texto);
}
function numeroEditorAviso(id) {
  const campo = $(id);
  if (!campo) return null;
  const texto = String(campo.value || "").trim().replace(/\./g, "")
    .replace(",", ".");
  if (!texto) return null;
  const numero = Number(texto);
  return Number.isFinite(numero) ? numero : NaN;
}
function familiaEditorAviso() {
  const elegido = document.querySelector(
    'input[name="aviso-familia"]:checked');
  return elegido ? elegido.value : "umbral";
}
function reglaDesdeEditorAviso() {
  /* La regla tal cual la enseña la frase por piezas: guardar
     manda esto y nada más. */
  const familia = familiaEditorAviso();
  const ventana = ($("aviso-ventana") || {}).value || "dia";
  let condicion;
  if (familia === "fuente") {
    const fuentes = [...document.querySelectorAll(
      'input[name="aviso-fuente"]:checked')].map((c) => c.value);
    condicion = { tipo: "fuente", fuentes };
  } else if (familia === "ausencia") {
    const modo = document.querySelector(
      'input[name="aviso-ausencia-modo"]:checked');
    const concreta = modo && modo.value === "concreta";
    const entidad = concreta
      ? String(($("aviso-entidad-valor") || {}).value || "").trim()
      : "";
    condicion = {
      tipo: "ausencia",
      columna_entidad: ($("aviso-columna-entidad") || {}).value || "",
      entidad_valor: entidad || null,
      umbral_importancia: numeroEditorAviso("aviso-importancia"),
      periodos_ausencia: numeroEditorAviso("aviso-periodos"),
    };
  } else if (familia === "variacion") {
    condicion = {
      tipo: "variacion",
      comparador: ($("aviso-comparador") || {}).value || "menor",
      umbral: numeroEditorAviso("aviso-umbral"),
      unidad: ($("aviso-unidad") || {}).value || "porcentaje",
      persistencia: numeroEditorAviso("aviso-persistencia"),
    };
  } else {
    condicion = {
      tipo: "umbral",
      comparador: ($("aviso-comparador") || {}).value || "menor",
      umbral: numeroEditorAviso("aviso-umbral"),
      persistencia: numeroEditorAviso("aviso-persistencia"),
    };
  }
  const sinSilencio = ($("aviso-sin-silencio") || {}).checked;
  const urgencia = document.querySelector(
    'input[name="aviso-urgencia"]:checked');
  const receta = { ...editorAviso.receta };
  delete receta.comparacion;
  return {
    panel_id: editorAviso.origenPanelId !== undefined
      ? editorAviso.origenPanelId
      : (PD.panel ? PD.panel.id : null),
    pieza_id: editorAviso.origenPiezaId !== undefined
      ? editorAviso.origenPiezaId
      : (editorAviso.pieza ? editorAviso.pieza.id : null),
    salida_id: editorAviso.salidaId,
    titulo_cifra: editorAviso.tituloCifra || null,
    receta: familia === "fuente" ? null : receta,
    recorte: familia === "fuente"
      ? { filtros: [] } : editorAviso.recorte,
    ventana: { granularidad: familia === "fuente" ? "total" : ventana },
    condicion,
    urgencia: urgencia ? urgencia.value : "menor",
    silencio: sinSilencio ? null : {
      desde: ($("aviso-silencio-desde") || {}).value || "22:00",
      hasta: ($("aviso-silencio-hasta") || {}).value || "08:00",
    },
    ...(editorAviso.estadoEditando
      ? { estado: editorAviso.estadoEditando } : {}),
  };
}
function validarEditorAviso() {
  /* Lo que se puede decir sin servidor se dice junto al campo;
     el servidor sigue validando en el borde con sus errores. */
  limpiarErroresEditorAviso();
  const familia = familiaEditorAviso();
  if (familia === "umbral" || familia === "variacion") {
    const umbral = numeroEditorAviso("aviso-umbral");
    if (umbral === null || Number.isNaN(umbral)) {
      errorCampoAviso("aviso-umbral",
        "Pon la cifra a partir de la que quieres que avise: " +
        "sin cifra no hay aviso que guardar.");
      return false;
    }
    if (umbral <= 0) {
      errorCampoAviso("aviso-umbral",
        "Esa cifra tiene que ser mayor que cero para vigilar " +
        "una bajada o una subida que importe. Pon la cifra a " +
        "partir de la que quieres que avise.");
      return false;
    }
    const persistencia = numeroEditorAviso("aviso-persistencia");
    if (!Number.isInteger(persistencia) || persistencia < 1 ||
        persistencia > 31) {
      errorCampoAviso("aviso-persistencia",
        "«Durante cuántos seguidos» tiene que ser un número " +
        "entero de 1 a 31.");
      return false;
    }
    if (persistencia > 1 &&
        ($("aviso-ventana") || {}).value === "total") {
      errorCampoAviso("aviso-ventana",
        "«Durante varios seguidos» se mira por periodos: elige " +
        "cada día, cada semana, cada mes o cada año.");
      return false;
    }
    if (familia === "variacion" &&
        ($("aviso-ventana") || {}).value === "total") {
      errorCampoAviso("aviso-ventana",
        "La variación frente al periodo anterior se mira por " +
        "periodos: elige cada día, cada semana, cada mes o cada " +
        "año.");
      return false;
    }
  }
  if (familia === "ausencia") {
    if (!($("aviso-columna-entidad") || {}).value) {
      errorCampoAviso("aviso-columna-entidad",
        "Elige de qué columna sale la entidad: por ejemplo, " +
        "el cliente o el almacén.");
      return false;
    }
    const modo = document.querySelector(
      'input[name="aviso-ausencia-modo"]:checked');
    const concreta = modo && modo.value === "concreta";
    const importancia = numeroEditorAviso("aviso-importancia");
    if (!concreta && (importancia === null ||
        Number.isNaN(importancia))) {
      errorCampoAviso("aviso-importancia",
        "«Importante» lo defines tú con una cifra: pon a partir " +
        "de qué cifra por periodo una entidad cuenta como " +
        "importante.");
      return false;
    }
    if (importancia !== null && (Number.isNaN(importancia) ||
        importancia <= 0)) {
      errorCampoAviso("aviso-importancia",
        "La importancia tiene que ser mayor que cero: es la " +
        "cifra por periodo a partir de la que una entidad " +
        "cuenta como importante.");
      return false;
    }
    if (concreta &&
        !String(($("aviso-entidad-valor") || {}).value || "").trim()) {
      errorCampoAviso("aviso-entidad-valor",
        "Escribe qué entidad concreta quieres vigilar, o elige " +
        "«cualquier entidad importante».");
      return false;
    }
    const periodos = numeroEditorAviso("aviso-periodos");
    if (!Number.isInteger(periodos) || periodos < 1 || periodos > 31) {
      errorCampoAviso("aviso-periodos",
        "«Durante cuántos periodos sin actividad» tiene que " +
        "ser un número entero de 1 a 31.");
      return false;
    }
    if (($("aviso-ventana") || {}).value === "total") {
      errorCampoAviso("aviso-ventana",
        "La ausencia se cuenta por periodos: elige cada día, " +
        "cada semana, cada mes o cada año.");
      return false;
    }
  }
  if (!($("aviso-sin-silencio") || {}).checked) {
    const desde = ($("aviso-silencio-desde") || {}).value || "";
    const hasta = ($("aviso-silencio-hasta") || {}).value || "";
    if (!desde || !hasta) {
      errorCampoAviso(desde ? "aviso-silencio-hasta"
        : "aviso-silencio-desde",
        "Pon las dos horas del silencio, o marca «sin silencio».");
      return false;
    }
    if (desde === hasta) {
      errorCampoAviso("aviso-silencio-hasta",
        "El silencio no puede empezar y terminar a la misma " +
        "hora (" + desde + "): elige dos horas distintas o " +
        "marca «sin silencio».");
      return false;
    }
  }
  return true;
}
