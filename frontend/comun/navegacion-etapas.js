"use strict";
/* ---------- Navegación y armazón ---------- */
const NOMBRES_ETAPA = {
  proyectos: "1 · Proyectos", llegada: "2 · Llegada de datos",
  trabajo: "3 · Trabajo con los datos", salida: "4 · Salida e informes",
  informes: "5 · Dashboard", programar: "6 · Programar",
  herramientas: "Ajustes y ayuda",
};
/* Orden de la banda de etapas bajo la cabecera.
   Ajustes vive fuera de la banda, en la cabecera. Sin
   boton «Ir a»: se pulsa la pestana entera y ninguna etapa se
   abre sola.*/
const ORDEN_ETAPAS = ["proyectos", "llegada", "trabajo", "salida",
  "informes", "programar"];
const nombreEtapaCorto = (etapa) =>
  NOMBRES_ETAPA[etapa].replace(/^\d+ · /, "");
/* Estado de cada etapa a la vista en su circulito: forma
   distinta ademas de color (visto, triangulo, aspa, reloj;
   pendiente neutro sin distintivo) y el mismo estado en
   palabras para lector y titulo. La base viene del detalle
   del proyecto (estado_etapas, datos ya guardados); encima,
   lo que esta pasando ahora: ejecucion en curso y
   programaciones ya cargadas en esta sesion. */
const DISTINTIVO_ETAPA = {
  listo: "✓", aviso: "⚠", error: "✕", espera: "◷", pendiente: "",
};
function pintarEstadosEtapas() {
  const base = (estado.proyecto && estado.proyecto.estado_etapas)
    || {};
  const estados = {};
  for (const etapa of ORDEN_ETAPAS) {
    estados[etapa] = base[etapa]
      ? { codigo: base[etapa].codigo || "pendiente",
          detalle: base[etapa].detalle || "" }
      : { codigo: "pendiente",
          detalle: estado.proyecto ? ""
            : (etapa === "proyectos"
                ? "todavía sin proyecto activo"
                : "primero crea o abre un proyecto") };
  }
  const datosEjecucion = estado.ejecucion
    && estado.ejecucion.datos;
  if (datosEjecucion && datosEjecucion.ejecutando
      && estado.ejecucion.proyectoId === estado.proyectoId) {
    estados.trabajo = { codigo: "espera",
      detalle: "ejecutando la transformación" };
  }
  const resumenProgramar = estado.programacionesResumen;
  if (resumenProgramar
      && resumenProgramar.proyectoId === estado.proyectoId) {
    if (resumenProgramar.ilegibles > 0) {
      estados.programar = { codigo: "aviso",
        detalle: "hay una programación que no se puede leer" };
    } else if (estados.programar.codigo !== "aviso") {
      if (resumenProgramar.enCurso) {
        estados.programar = { codigo: "espera",
          detalle: "pasada programada en curso" };
      } else if (resumenProgramar.activas > 0) {
        estados.programar = { codigo: "espera",
          detalle: resumenProgramar.activas + " "
            + (resumenProgramar.activas === 1
                ? "programación activa esperando su hora"
                : "programaciones activas esperando su hora") };
      } else if (estados.programar.codigo === "espera") {
        estados.programar = { codigo: "pendiente",
          detalle: "sin programaciones activas" };
      }
    }
  }
  ORDEN_ETAPAS.forEach((etapa, indice) => {
    const boton = document.querySelector(
      'nav.etapas button[data-etapa="' + etapa + '"]');
    if (!boton) return;
    const { codigo, detalle } = estados[etapa];
    boton.dataset.estado = codigo;
    const distintivo = boton.querySelector(".distintivo-etapa");
    if (distintivo) distintivo.textContent =
      DISTINTIVO_ETAPA[codigo] || "";
    const etiqueta = "Etapa " + (indice + 1) + " de 6: "
      + nombreEtapaCorto(etapa) + ", " + codigo
      + (detalle ? ": " + detalle : "");
    boton.setAttribute("aria-label", etiqueta);
    boton.title = etiqueta;
  });
}
async function cargarLlavesFuentes() {
  const declaracion = $("llaves-declaracion");
  const lista = $("llaves-lista");
  if (!declaracion || !lista) return;
  try {
    const estadoLlaves = await api("/api/llaves-fuentes");
    declaracion.textContent = estadoLlaves.declaracion || "";
    const resumenLlaves = $("resumen-llaves");
    const fuentesLlaves = estadoLlaves.fuentes || [];
    const guardadas = fuentesLlaves.filter((f) => f.guardada).length;
    const cortoLlaves = "Google " +
      ((estadoLlaves.google || {}).estado || "sin conectar") +
      " · " + guardadas + " de " + fuentesLlaves.length +
      " fuentes con llave.";
    if (resumenLlaves) resumenLlaves.textContent = cortoLlaves;
    const resumenCortoLlaves = $("resumen-corto-llaves");
    if (resumenCortoLlaves) resumenCortoLlaves.textContent = cortoLlaves;
    cortoExtrasLlaves = guardadas + " de " + fuentesLlaves.length +
      " fuentes con llave";
    pintarResumenExtras();
    const lineas = [
      "Google: " + ((estadoLlaves.google || {}).estado || "sin conectar"),
      "Llave de la fuente por internet: " +
        ((estadoLlaves.clave_api || {}).estado || "sin poner"),
      "Estado comprobado el " +
        fechaCopiaTexto(estadoLlaves.comprobado_en) + ".",
    ];
    lista.innerHTML = lineas.map((linea) =>
      "<li>" + escapar(linea) + "</li>").join("") +
      (estadoLlaves.fuentes || []).map((f) => {
        let html = "<li>«" + escapar(f.fuente) + "» (" +
          escapar(f.proyecto) + "): " + escapar(f.estado);
        if (f.puede_guardar) {
          /* Campo tapado patrón existente; el valor nunca
             vuelve del servidor y se borra del campo al guardar. */
          html += ' <label class="solo-lector" for="llave-' +
            escapar(f.fuente_id) + '">Llave de «' + escapar(f.fuente) +
            '»</label><input type="password" autocomplete="off" id="llave-' +
            escapar(f.fuente_id) + '" placeholder="' +
            (f.guardada ? "Escribe la llave nueva para cambiarla"
                        : "Escribe la llave para guardarla") + '">' +
            ' <button type="button" class="boton secundario" ' +
            'data-guardar-llave="' + escapar(f.fuente_id) +
            '" data-proyecto-llave="' + escapar(f.proyecto_id) + '">' +
            (f.guardada ? "Cambiar llave" : "Guardar llave") + "</button>";
          if (f.guardada) {
            html += ' <button type="button" class="boton secundario" ' +
              'data-borrar-llave="' + escapar(f.fuente_id) +
              '" data-proyecto-llave="' + escapar(f.proyecto_id) +
              '">Borrar llave</button>';
          }
        }
        return html + "</li>";
      }).join("");
  } catch (error) {
    declaracion.textContent =
      "No se ha podido comprobar el estado de las llaves: " + error.message;
    const resumenLlaves = $("resumen-llaves");
    if (resumenLlaves) resumenLlaves.textContent =
      "no se ha podido comprobar su estado.";
    const resumenCortoLlaves = $("resumen-corto-llaves");
    if (resumenCortoLlaves) resumenCortoLlaves.textContent =
      "⚠ No se ha podido comprobar.";
    cortoExtrasLlaves = "⚠ llaves sin comprobar";
    pintarResumenExtras();
    lista.innerHTML = "";
  }
}
document.addEventListener("click", async (evento) => {
  const guardar = evento.target.closest("[data-guardar-llave]");
  const borrar = evento.target.closest("[data-borrar-llave]");
  if (!guardar && !borrar) return;
  const boton = guardar || borrar;
  const fuenteId = guardar ? guardar.dataset.guardarLlave
                           : borrar.dataset.borrarLlave;
  const ruta = "/api/llaves-fuentes/" +
    encodeURIComponent(boton.dataset.proyectoLlave) + "/" +
    encodeURIComponent(fuenteId);
  const campo = $("llave-" + fuenteId);
  try {
    let resultado;
    if (guardar) {
      resultado = await apiJson(ruta, "POST",
        { llave: campo ? campo.value : "" });
      if (campo) campo.value = "";
    } else {
      resultado = await api(ruta, { method: "DELETE" });
    }
    await cargarLlavesFuentes();
    mensaje("llaves-mensaje", resultado.mensaje || "Hecho.", "exito");
  } catch (error) {
    if (campo) campo.value = "";
    mensaje("llaves-mensaje", error.message, "error");
  }
});

function mostrarEtapa(etapa) {
  /* Salir de Ajustes con cambios sin guardar pregunta antes
     (Guardar y salir / Salir sin guardar / Seguir aquí); sin
     cambios no pregunta. Vale para etapas, cabecera e «Ir a»,
     porque todas pasan por esta puerta. */
  if (estado.etapa === "herramientas" && etapa !== "herramientas" &&
      ajustesSucios()) {
    preguntarSalirAjustes().then((eleccion) => {
      if (eleccion === "seguir") return;
      if (eleccion === "guardar") guardarAjustes();
      else descartarAjustes();
      mostrarEtapa(etapa);
    });
    return;
  }
  /* Ningún diálogo sobrevive a un cambio de etapa: si quedara abierto
     en la capa superior, taparía las pestañas siguientes. */
  document.querySelectorAll("dialog[open]").forEach((dialogo) => dialogo.close());
  limpiarMensajes();
  if (!estado.proyectoId && etapa !== "proyectos" && etapa !== "herramientas") {
    etapa = "proyectos";
    mensaje("mensaje-proyecto",
      "Primero crea o abre un proyecto: las etapas 2 a 6 trabajan sobre el proyecto activo.",
      "aviso-msg");
  }
  estado.etapa = etapa;
  /*Cada entrada a Trabajo en <=760 nace en lista;
     dentro de la visita el gesto a lienzo se respeta. */
  if (etapa === "trabajo" && typeof esMovilG82 !== "undefined" &&
      esMovilG82() && typeof cambiarVistaTrabajo === "function")
    cambiarVistaTrabajo(true);
  /* cada entrada a Salida en <=760 nace con la mesa
     del banco en columna; dentro de la visita, lienzo a un
     gesto y se respeta. */
  if (etapa === "salida" && typeof esEstrechoG83 !== "undefined" &&
      esEstrechoG83() && typeof estado !== "undefined")
    estado.bancoListaVisible = true;
  /* La etapa en el cuerpo: la franja reservada de la pastilla en
     el panel solo existe en Trabajo. */
  document.body.dataset.etapa = etapa;
  localStorage.setItem("etlmaster-etapa", etapa);
  for (const seccion of document.querySelectorAll("section.etapa")) {
    seccion.classList.toggle("visible", seccion.id === "etapa-" + etapa);
  }
  for (const boton of document.querySelectorAll("header.barra [data-etapa]")) {
    boton.classList.toggle("activa", boton.dataset.etapa === etapa);
    if (boton.dataset.etapa === etapa) boton.setAttribute("aria-current", "page");
    else boton.removeAttribute("aria-current");
  }
  $("etapa-actual-mini").textContent = NOMBRES_ETAPA[etapa];
  /* Mini: etapa corta en una linea con el proyecto; la
     entera va debajo en la cabecera entera y en la barra. */
  /* Sin numero en la mini: proyecto y etapa en una linea como
     la («Ventas del mes · Trabajo»).*/
  $("etapa-actual-corta").textContent =
    etapa === "herramientas" ? "Ajustes"
    : ({ llegada: "Llegada", trabajo: "Trabajo",
         salida: "Salida" }[etapa] ||
       NOMBRES_ETAPA[etapa].replace(/^\d+ · /, ""));
  pintarFranja();
  actualizarPanelPorEtapa(etapa);
  actualizarTituloDocumento();
  /* Las plantillas no se abren solas al entrar: solo cuando la
     persona pulsa «Ver las plantillas». */
  const cargarDestino = () => {
    if (etapa === "proyectos") { cargarProyectos().catch(() => {}); if (window.PanelDashboard) window.PanelDashboard.cargarCalidad(); }
    if (etapa === "llegada") cargarLlegada();
    if (etapa === "trabajo") cargarTrabajo();
    if (etapa === "salida") cargarSalida();
    if (etapa === "informes") {
      if (window.PanelDashboard && PanelDashboard.alEntrarDashboard) {
        PanelDashboard.alEntrarDashboard();
      }
      cargarInformes();
      /* Primera vez del Dashboard de este proyecto,
         con el panel ya pintado detras y sin pisar la guia. */
      setTimeout(() => quizaAsistenteProteccion(), 700);
    }
    if (etapa === "programar") cargarProgramar().catch(() => {});
    if (etapa === "herramientas") { cargarEstadoR(); cargarEstadoParquet(); cargarRedLocal(); cargarLlavesFuentes(); cargarEstadoCopia().then(() => cargarTarjetasProteccion()); }
  };
  /* Salir de Llegada confirma lo quitado con deshacer
     pendiente antes de cargar la etapa destino. */
  const pendientes = etapa !== "llegada" &&
    typeof confirmarQuitarFuentesPendientes === "function"
    ? confirmarQuitarFuentesPendientes(MENSAJE_DE_ETAPA[etapa])
    : null;
  if (pendientes) pendientes.then(cargarDestino);
  else cargarDestino();
}
/* Ofrece ir a otra etapa sin imponerla (mi regla: sin
   redirecciones entre pestañas salvo caso muy específico). */
const MENSAJE_DE_ETAPA = {
  proyectos: "mensaje-proyecto", llegada: "mensaje-subida",
  trabajo: "mensaje-lienzo", salida: "mensaje-salida",
  informes: "mensaje-informes", programar: "mensaje-programar",
  herramientas: "mensaje-r",
};
function mensajeConIrA(id, texto, etapaDestino) {
  mensajeConAccion(id, texto, "exito",
    "Ir a " + NOMBRES_ETAPA[etapaDestino],
    () => mostrarEtapa(etapaDestino));
}
/* Refresca el contenido de la etapa en la que ya está la persona,
   por ejemplo al activar otro proyecto desde el selector superior. */
async function refrescarEtapaActual() {
  if (estado.etapa === "proyectos") await cargarProyectos();
  else if (estado.etapa === "llegada") await cargarLlegada();
  else if (estado.etapa === "trabajo") await cargarTrabajo();
  else if (estado.etapa === "salida") await cargarSalida();
  else if (estado.etapa === "informes") await cargarInformes();
  else if (estado.etapa === "programar") await cargarProgramar();
  pintarGuiaPlantilla();
}
let estadoRCabecera = null;  // null = sin comprobar; objeto = estado R
function avisoRCabeceraHtml() {
  if (!estadoRCabecera) return "";
  const listo = estadoRCabecera.disponible &&
    estadoRCabecera.estado === "listo";
  if (listo) return "";
  const breve = "R es el programa estadístico gratuito del bloque " +
    "estadístico (banco de trabajo de R): sin él, el banco queda " +
    "en gris y no deja hacer nada dentro; el resto funciona igual.";
  /* En servidor R vive en el servidor: descargar R en tu equipo
     no sirve, así que no se ofrece ese enlace. */
  /* Estado veraz: sin comprobar o con paquetes por instalar no
     se afirma «Falta R» ni se ofrece descargar R. */
  const sinComprobar = estadoRCabecera.estado === "sin_comprobar";
  const faltanPaquetes = Boolean(estadoRCabecera.disponible);
  const etiqueta = sinComprobar ? "⚠ R sin comprobar"
    : faltanPaquetes ? "⚠ Faltan paquetes de R" : "⚠ Falta R";
  const acciones = (modoUso === "servidor" || sinComprobar ||
      faltanPaquetes ? "" :
    '<a class="enlace-boton" href="' + enlaceROficial() +
    '" target="_blank" rel="noopener" title="' + escapar(breve) +
    '">Descargar la última versión de R</a>') +
    '<button type="button" data-comprobar-r title="' +
    escapar(breve) + '">Comprobar R</button>';
  return '<span class="aviso-r-cabecera" id="aviso-r-cabecera" ' +
    'title="' + escapar(breve) + '">' + etiqueta + " " + acciones + '</span>';
}
let temporizadorGuardado = null;
let guardadoProgramadoPara = null;  // instante ya con temporizador
let destinoResumen = "llegada";     // a donde lleva la pastilla
function marcarGuardado() {
  estado.guardadoEn = new Date();
  pintarFranja();
}
function pintarFranja() {
  /* El resumen vive una sola vez, en la pastilla de la
     cabecera (sin franja duplicada), y solo si hay aviso o
     error. Aviso y error de pasada se distinguen con palabra;
     el destino y el aria-label dicen lo que resume: error de
     pasada -> Programar, avisos -> Llegada. La espera de R no
     sube a cabecera. Guardado, transitorio con temporizador
     fijo desde el guardado: repintar no lo reinicia. */
  const avisos = estado.proyecto ? (estado.proyecto.avisos_total || 0) : 0;
  const avisoPasadaProyecto = estado.proyecto
    ? estado.proyecto.aviso_ultima_pasada : null;
  const franja = $("franja-estado");
  if (franja) franja.classList.remove("con-resumen");
  const contador = $("contador-avisos");
  contador.hidden = avisos === 0 && !avisoPasadaProyecto;
  const partes = [];
  if (avisos > 0) partes.push('<span class="parte-resumen parte-avisos">⚠ ' +
    avisos + '<span class="palabra-resumen">' +
    (avisos === 1 ? " aviso" : " avisos") + "</span></span>");
  if (avisoPasadaProyecto) partes.push(
    '<span class="parte-resumen parte-error">⚠ 1<span class="palabra-resumen"> aviso de pasada</span></span>');
  contador.innerHTML = partes.join(
    '<span class="separador-resumen"> · </span>');
  contador.classList.toggle("con-error", Boolean(avisoPasadaProyecto));
  contador.classList.toggle("sin-avisos", false);
  destinoResumen = avisoPasadaProyecto ? "programar" : "llegada";
  /* La banda de aviso en estrecho sustituye a la
     pastilla (CSS la oculta bajo 1024); mismo resumen una sola
     vez, texto en llano y destino verdadero en el aria. */
  const bandaAviso = $("banda-aviso-movil");
  if (bandaAviso) {
    bandaAviso.hidden = contador.hidden;
    $("banda-aviso-texto").textContent = contador.hidden ? ""
      : "⚠ " + (avisos > 0 && avisoPasadaProyecto
          ? avisos + (avisos === 1 ? " aviso" : " avisos") +
            " en la llegada y 1 en la última pasada"
          : avisos > 0
            ? avisos + (avisos === 1 ? " aviso" : " avisos") +
              " en la llegada de datos"
            : "1 aviso en la última pasada programada");
  }
  contador.setAttribute("aria-label", avisoPasadaProyecto
    ? (avisos > 0
        ? avisos + (avisos === 1 ? " aviso" : " avisos") +
          " en la llegada y 1 aviso en la última pasada " +
          "programada. Ver el aviso y reintentar en Programar"
        : "1 aviso en la última pasada programada. " +
          "Ver el aviso y reintentar en Programar")
    : avisos + (avisos === 1 ? " aviso" : " avisos") +
      " en la llegada. Ver los avisos en la llegada de datos");
  if (bandaAviso) $("banda-aviso-ver").setAttribute(
    "aria-label", contador.getAttribute("aria-label"));
  const guardado = $("guardado-transitorio");
  if (estado.guardadoEn) {
    /* Guardado: sitio unico declarado, la pastilla de
       cabecera, con icono y palabra y la hora en Europe/Madrid,
       como el resto de fechas que enseña el programa; si no, en
       un equipo en otra zona la hora guardada no cuadraba con la
       de llegada y ejecución de la misma pantalla. Se va sola
       a los 6 s.
       se anuncia una sola vez por guardado (repintar la
       cabecera no lo re-anuncia) y su nombre accesible dice
       donde sigues sin cambiar lo que se ve ni mover el foco. */
    if (guardadoProgramadoPara !== estado.guardadoEn.getTime()) {
      guardadoProgramadoPara = estado.guardadoEn.getTime();
      const textoGuardado = "✓ Guardado a las " +
        estado.guardadoEn.toLocaleTimeString("es-ES",
          { hour: "2-digit", minute: "2-digit",
            timeZone: "Europe/Madrid" });
      guardado.textContent = textoGuardado;
      guardado.setAttribute("aria-label",
        textoGuardado + dondeSigues());
      clearTimeout(temporizadorGuardado);
      temporizadorGuardado = setTimeout(() => {
        guardado.hidden = true; estado.guardadoEn = null;
        guardadoProgramadoPara = null;
      }, 6000);
    }
    guardado.hidden = false;
  } else {
    guardado.hidden = true;
    guardadoProgramadoPara = null;
    clearTimeout(temporizadorGuardado);
  }
  pintarEstadosEtapas();
  ajustarAltoCabecera();
}
function ajustarAltoCabecera() {
  const barra = document.querySelector("header.barra");
  const franja = $("franja-estado");
  if (!barra || !franja) return;
  /* Altura real con decimales, no offsetHeight entero: al poner la
     letra más pequeña y alejarse (zoom), el entero dejaba la franja
     Proyecto/Etapa despegada de la barra y se veía una franja blanca
     entre «Sin avisos» y la franja. */
  const altoBarra = barra.getBoundingClientRect().height;
  const altoFranja = franja.getBoundingClientRect().height;
  document.documentElement.style.setProperty(
    "--alto-barra", altoBarra + "px");
  document.documentElement.style.setProperty(
    "--alto-cabecera", (altoBarra + altoFranja) + "px");
}
/* Cualquier cambio de alto de la barra o la franja recoloca lo
   pegajoso al momento: letra A−/A+, zoom del navegador, giro,
   ventana estrecha o fuente que termina de cargar. */
if (window.ResizeObserver) {
  const observadorCabecera = new ResizeObserver(() => ajustarAltoCabecera());
  const barraCabecera = document.querySelector("header.barra");
  if (barraCabecera) observadorCabecera.observe(barraCabecera);
  if ($("franja-estado")) observadorCabecera.observe($("franja-estado"));
}
/* Alto real de la pastilla
   Ejecutar en --alto-pastilla-ejecutar para que el panel
   recogido de Trabajo descanse sobre su borde real en
   estrecho (dos filas, progreso al ejecutar, letra grande),
   sin franja fija que se quede corta ni sobre. Oculta fuera
   de Trabajo no se escribe: queda el ultimo alto real o el
   de reserva del CSS. */
function ajustarReservaPastilla() {
  const pastilla = $("pastilla-ejecutar");
  if (!pastilla) return;
  const alto = pastilla.getBoundingClientRect().height;
  if (alto > 0) document.documentElement.style.setProperty(
    "--alto-pastilla-ejecutar", alto + "px");
}
if (window.ResizeObserver && $("pastilla-ejecutar"))
  new ResizeObserver(ajustarReservaPastilla)
    .observe($("pastilla-ejecutar"));
ajustarReservaPastilla();
document.querySelectorAll("header.barra [data-etapa]").forEach((boton) => {
  boton.addEventListener("click", async () => {
    await mostrarEtapa(boton.dataset.etapa);
    if (boton.dataset.etapa === "herramientas") {
      /* Ajustes aterriza en su acordeon de la misma
         pantalla; Ayuda, en el buscador. Dependencias, un solo nodo
         entre ambos. */
      filtrarCapitulo("todo");
      /* Abrir Ajustes deja ver título, buscador y Guardar:
         saltar directo al tema Tema escondía todo eso. */
      window.scrollTo({ top: 0, behavior: "auto" });
    }
  });
});
/* Recoger y expandir con dos umbrales separados: la cabecera
   entera mide unos 96 px mas que la recogida, y al cambiar de
   alto el navegador recoloca el desplazamiento en esa misma
   medida. Con un solo umbral, ese recolocado cruzaba el umbral
   de vuelta y la cabecera se recogia y se expandia en bucle,
   parpadeando. Separados mas que el salto de alto, el
   recolocado nunca alcanza el umbral contrario. */
window.addEventListener("scroll", () => {
  const recogida = document.body.classList
    .contains("cabecera-recogida");
  if (!recogida && window.scrollY > 300)
    document.body.classList.add("cabecera-recogida");
  else if (recogida && window.scrollY < 120)
    document.body.classList.remove("cabecera-recogida");
}, { passive: true });
/* Recogida sin retirar las etapas del teclado/lector: al tabular
   hasta ellas (o pasar el raton por la cabecera) la banda vuelve
   entera con el foco visible; al salir el foco se recoge. */
const navEtapas = document.querySelector("nav.etapas");
if (navEtapas) {
  navEtapas.addEventListener("focusin", () =>
    document.body.classList.add("cabecera-expandida"));
  navEtapas.addEventListener("focusout", (evento) => {
    if (!navEtapas.contains(evento.relatedTarget))
      document.body.classList.remove("cabecera-expandida");
  });
  /* Teclado: las seis etapas siguen en Tab; ademas las
     flechas mueven el foco entre etapas (arriba/abajo saltan
     de fila en el movil 2x3) e Inicio/Fin van a los extremos.
     Mover el foco no navega: activa Enter/Espacio. */
  navEtapas.addEventListener("keydown", (evento) => {
    const boton = evento.target.closest("button[data-etapa]");
    if (!boton) return;
    const indice = ORDEN_ETAPAS.indexOf(boton.dataset.etapa);
    let destino = null;
    /* Flechas segun forma: barra inferior lateral,
       carril vertical (y lateral tambien), banda PC lateral;
       sin salto de fila 2x3, que ya no existe. */
    const enCarril = window.innerWidth >= 640 &&
      window.innerWidth <= 1023;
    if (evento.key === "ArrowRight") destino = indice + 1;
    else if (evento.key === "ArrowLeft") destino = indice - 1;
    else if (evento.key === "ArrowDown" && enCarril)
      destino = indice + 1;
    else if (evento.key === "ArrowUp" && enCarril)
      destino = indice - 1;
    else if (evento.key === "Home") destino = 0;
    else if (evento.key === "End") destino = ORDEN_ETAPAS.length - 1;
    if (destino === null || destino < 0
        || destino >= ORDEN_ETAPAS.length) return;
    evento.preventDefault();
    const siguiente = navEtapas.querySelector(
      'button[data-etapa="' + ORDEN_ETAPAS[destino] + '"]');
    if (siguiente) siguiente.focus();
  });
}
const barraCabeceraEl = document.querySelector("header.barra");
if (barraCabeceraEl) {
  barraCabeceraEl.addEventListener("mouseenter", () =>
    document.body.classList.add("cabecera-expandida"));
  barraCabeceraEl.addEventListener("mouseleave", () => {
    const focoEnEtapas = document.activeElement &&
      document.activeElement.closest &&
      document.activeElement.closest("nav.etapas");
    if (!focoEnEtapas)
      document.body.classList.remove("cabecera-expandida");
  });
}
const proyectoActualEl = document.querySelector(".proyecto-actual");
if (proyectoActualEl) {
  proyectoActualEl.addEventListener("click", (evento) => {
    if (evento.target.closest("select,label")) return;
    const selector = $("selector-proyecto");
    selector.focus();
    if (selector.showPicker) {
      try { selector.showPicker(); } catch (error) { /* foco basta */ }
    }
  });
}
$("contador-avisos").addEventListener("click", () => {
  if (estado.proyectoId) mostrarEtapa(destinoResumen);
});
$("banda-aviso-ver").addEventListener("click", () => {
  if (estado.proyectoId) mostrarEtapa(destinoResumen);
});
$("boton-ayuda-cabecera").addEventListener("click", async () => {
  /* Ayuda aterriza en el buscador protagonista de la misma
     pantalla de herramientas; el acordeon Dependencias es el mismo
     nodo que desde Ajustes. */
  await mostrarEtapa("herramientas");
  filtrarCapitulo("todo");
  window.scrollTo({ behavior: "instant", top: 0 });
  const buscador = $("buscar-ayuda");
  if (buscador) buscador.focus({ preventScroll: true });
});

/* ---------- 1 · Proyectos ---------- */
let proyectosCache = [];
let proyectoEnMenu = null;

function actividadLegible(iso) {
  if (!iso) return "";
  const fecha = new Date(iso);
  if (isNaN(fecha)) return "";
  const hoy = new Date();
  const diaMadrid = (d) => d.toLocaleDateString("es-ES",
    { timeZone: "Europe/Madrid", year: "numeric", month: "2-digit", day: "2-digit" });
  const mismoDia = (a, b) => diaMadrid(a) === diaMadrid(b);
  const hora = fecha.toLocaleTimeString("es-ES", { timeZone: "Europe/Madrid",
    hour: "2-digit", minute: "2-digit" });
  if (mismoDia(fecha, hoy)) return "Editado hoy " + hora;
  const ayer = new Date(hoy); ayer.setDate(hoy.getDate() - 1);
  if (mismoDia(fecha, ayer)) return "Editado ayer " + hora;
  return "Editado el " + fechaLegible(iso);
}
const ICONOS_ORIGEN = { archivo: "▦", base_datos: "⛁", api: "⇄", url: "↗", sheets: "▤" };
function tarjetaProyecto(p) {
  /* Lista ancha, nombre, creado, ultima ejecucion y
     calidad del resultado con icono+palabra y tinte donde toca.
     Sin filas ni cuentas: puede haber varias salidas. Abrir
     tocando la tarjeta; el nombre es el boton de teclado.*/
  const esActivo = estado.proyectoId === p.id;
  const calidad = p.calidad_resultado || { codigo: "sin_resultado",
    texto: "◷ Sin resultado todavía" };
  const distintivos = [];
  if (esActivo && !p.archivado && !p.eliminado_en)
    distintivos.push('<span class="distintivo">Abierto</span>');
  if (p.archivado && !p.eliminado_en)
    distintivos.push('<span class="distintivo archivado">Archivado</span>');
  if (p.es_ejemplo && !p.eliminado_en)
    distintivos.push('<span class="distintivo ejemplo">Ejemplo · datos ficticios</span>');
  let html = '<article class="tarjeta tarjeta-proyecto calidad-' +
    escapar(calidad.codigo) + (esActivo ? " activa" : "") +
    '" data-proyecto="' + escapar(p.id) +
    '" aria-label="Proyecto ' + escapar(p.nombre) + '">';
  html += '<div class="cabecera-tarjeta-proyecto">' +
    '<span class="disco-proyecto" aria-hidden="true">' +
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" ' +
    'stroke-width="1.8" stroke-linecap="round" ' +
    'stroke-linejoin="round" focusable="false">' +
    '<path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 ' +
    '2-2h5l2 3h9a2 2 0 0 1 2 2z"/></svg></span><div>';
  if (p.eliminado_en) {
    html += "<h2>" + escapar(p.nombre) + "</h2>";
  } else {
    html += '<h2><button type="button" class="nombre-proyecto-tarjeta" ' +
      'data-abrir="' + escapar(p.id) + '" aria-label="Abrir proyecto ' +
      escapar(p.nombre) + '">' + escapar(p.nombre) + "</button></h2>";
  }
  const ultima = p.ultima_ejecucion;
  html += '<p class="fechas-proyecto">Creado el ' +
    escapar(fechaLegible(p.creado_en)) + " · " +
    (ultima
      ? "última ejecución " + escapar(fechaLegible(ultima.fecha)) +
        (ultima.alcance && ultima.alcance.tipo &&
         ultima.alcance.tipo !== "completa" ? " (parcial)" : "")
      : "sin ejecutar todavía") + "</p>";
  if (distintivos.length) html += "<p>" + distintivos.join(" ") + "</p>";
  if (p.descripcion) html += '<p class="suave">' + escapar(p.descripcion) + "</p>";
  html += "</div></div>";
  if (p.eliminado_en) {
    const definitivo = new Date(new Date(p.eliminado_en).getTime() + 30 * 86400000);
    html += '<p class="suave">En la papelera desde el ' + escapar(fechaLegible(p.eliminado_en)) +
      "; se borrará del todo el <strong>" +
      escapar(fechaLegible(definitivo.toISOString())) +
      "</strong> si no lo restauras antes. Tus archivos originales no se tocan.</p>";
    html += '<div class="fila-botones">' +
      '<button type="button" class="boton" data-restaurar="' + escapar(p.id) +
      '" aria-label="Restaurar el proyecto ' + escapar(p.nombre) + '">Restaurar</button>' +
      '<button type="button" class="boton peligro" data-purgar="' + escapar(p.id) +
      '" data-nombre="' + escapar(p.nombre) +
      '" aria-label="Borrar del todo el proyecto ' + escapar(p.nombre) +
      ', sin vuelta atrás">Borrar del todo</button></div>';
  } else {
    html += '<p class="calidad-resultado calidad-' + escapar(calidad.codigo) +
      '">' + escapar(calidad.texto) + "</p>";
    /* Menu de exactamente seis acciones. Exportar
       y archivar viven en Propiedades, no se pierden. */
    html += '<div class="menu-proyecto">' +
      '<button type="button" class="boton-menu" data-menu-proyecto="' + escapar(p.id) +
      '" aria-haspopup="menu" aria-expanded="false" aria-label="Acciones del proyecto ' +
      escapar(p.nombre) + '">⋯ Acciones</button>' +
      '<div class="menu-desplegable" role="menu" hidden>' +
      '<button type="button" role="menuitem" data-accion="editar">Editar…</button>' +
      '<button type="button" role="menuitem" data-accion="actualizar-ficheros">Actualizar ficheros</button>' +
      '<button type="button" role="menuitem" data-accion="propiedades">Propiedades…</button>' +
      '<button type="button" role="menuitem" data-accion="duplicar">Duplicar…</button>' +
      '<button type="button" role="menuitem" data-accion="historial">Historial…</button>' +
      '<button type="button" role="menuitem" data-accion="archivar">' +
      (p.archivado ? "Desarchivar" : "Archivar") + '</button>' +
      '<button type="button" role="menuitem" class="peligro-texto separador-menu" data-accion="eliminar">Eliminar…</button>' +
      "</div></div>";
  }
  return html + "</article>";
}
function coincideBusqueda(p, texto) {
  if (!texto) return true;
  const bolsa = sinAcentos([p.nombre, p.descripcion || "",
    ...(p.fuentes || []).map((f) => f.nombre),
    ...(p.salidas_nombres || [])].join(" "));
  return sinAcentos(texto).split(/\s+/).every((palabra) => bolsa.includes(palabra));
}
/* Con al menos un proyecto vivo, la
   visualización y elección de proyectos va arriba del todo, lo
   primero que se ve; caminos, plantillas y crear quedan debajo.
   Sin proyectos, la entrada «¿Qué quieres resolver hoy?» tal cual.
   Se reordena el DOM (no solo lo visual) para que tabulación y
   lector de pantalla sigan el mismo orden, y solo cuando el estado
   cambia, para no perder el foco al buscar u ordenar. Los niveles
   de encabezado acompañan: «Tu trabajo de este mes» pasa a h1 y
   «¿Qué quieres resolver hoy?» a h2 con sus apartados en h3. */
function cambiarNivelEncabezado(elemento, nivel) {
  if (!elemento || elemento.tagName === nivel) return;
  const nuevo = document.createElement(nivel);
  for (const atributo of elemento.attributes)
    nuevo.setAttribute(atributo.name, atributo.value);
  nuevo.innerHTML = elemento.innerHTML;
  elemento.replaceWith(nuevo);
}
function ordenarEntradaProyectos(hayProyectos) {
  const seccion = $("etapa-proyectos");
  const orden = hayProyectos ? "con-proyectos" : "sin-proyectos";
  if (seccion.dataset.ordenEntrada === orden) return;
  seccion.dataset.ordenEntrada = orden;
  seccion.classList.toggle("con-proyectos", hayProyectos);
  const bloques = hayProyectos
    ? ["bloque-tus-proyectos", "guia-plantilla-proyectos", "bloque-empezar-nuevo"]
    : ["bloque-empezar-nuevo", "guia-plantilla-proyectos", "bloque-tus-proyectos"];
  for (const id of bloques) seccion.appendChild($(id));
  /* El dashboard de calidad va siempre
     después de los bloques; sin esto quedaba primero al
     reordenar y su H2 precedía al H1 de la entrada. */
  const calidad = $("calidad-proyecto-activo");
  if (calidad) seccion.appendChild(calidad);
  cambiarNivelEncabezado($("titulo-trabajo-mes"), hayProyectos ? "H1" : "H2");
  cambiarNivelEncabezado($("titulo-entrada"), hayProyectos ? "H2" : "H1");
  /* Con proyecto manda la selección arriba; la intención
     vuelve al empezar otro, discreta dentro de «Empezar otro
     proyecto» (buscador, atajos y sugerencias) junto a los caminos,
     sin competir con la lista.*/
  $("titulo-entrada").textContent = hayProyectos
    ? "Empezar otro proyecto" : "¿Qué quieres resolver hoy?";
  $("intencion-entrada").hidden = false;
  document.querySelectorAll("#bloque-empezar-nuevo .encabezado-empezar")
    .forEach((encabezado) =>
      cambiarNivelEncabezado(encabezado, hayProyectos ? "H3" : "H2"));
}
function pintarProyectos() {
  const texto = $("buscar-proyecto").value.trim();
  const orden = $("orden-proyectos").value;
  const ordenar = (lista) => lista.slice().sort((a, b) => {
    if (orden === "nombre") return a.nombre.localeCompare(b.nombre, "es");
    if (orden === "creacion") return String(a.creado_en).localeCompare(String(b.creado_en));
    return String(b.ultima_actividad).localeCompare(String(a.ultima_actividad));
  });
  const vivos = proyectosCache.filter((p) => !p.eliminado_en);
  /* Solo papelera no cuenta: no hay proyecto que elegir, así que la
     entrada de crear sigue primero y la papelera queda debajo. */
  ordenarEntradaProyectos(vivos.length > 0);
  const principales = ordenar(vivos.filter((p) => !p.archivado && coincideBusqueda(p, texto)));
  const archivados = ordenar(vivos.filter((p) => p.archivado && coincideBusqueda(p, texto)));
  const papelera = ordenar(proyectosCache.filter((p) => p.eliminado_en));
  /* Buscar siempre que haya proyectos, aunque haya uno.
     Sin proyecto y sin papelera el bloque de elegir sobra entero
solo papelera ensena solo la papelera. */
  $("bloque-tus-proyectos").hidden = !vivos.length && !papelera.length;
  $("titulo-trabajo-mes").hidden = !vivos.length;
  $("subtitulo-trabajo-mes").hidden = !vivos.length;
  $("barra-lista-proyectos").hidden = vivos.length === 0;
  const lista = $("lista-proyectos");
  lista.hidden = !vivos.length;
  if (!vivos.length) {
    lista.innerHTML = "";
  } else if (!principales.length && !archivados.length) {
    lista.innerHTML = '<div class="tarjeta"><p>Ningún proyecto coincide con «' +
      escapar(texto) + '».</p><div class="fila-botones">' +
      '<button type="button" class="boton secundario" id="limpiar-busqueda">Limpiar búsqueda</button></div></div>';
    $("limpiar-busqueda").addEventListener("click", () => {
      $("buscar-proyecto").value = ""; pintarProyectos(); $("buscar-proyecto").focus();
    });
  } else {
    lista.innerHTML = principales.length
      ? '<div class="rejilla-proyectos">' + principales.map(tarjetaProyecto).join("") + "</div>"
      : '<p class="suave">No hay proyectos sin archivar.</p>';
  }
  $("seccion-archivados").hidden = !archivados.length;
  $("num-archivados").textContent = archivados.length;
  $("lista-archivados").innerHTML = archivados.length
    ? '<div class="rejilla-proyectos">' + archivados.map(tarjetaProyecto).join("") + "</div>" : "";
  $("nota-solo-papelera").hidden = !(papelera.length && !vivos.length);
  $("seccion-papelera").hidden = !papelera.length;
  $("num-papelera").textContent = papelera.length;
  $("lista-papelera").innerHTML = papelera.length
    ? '<div class="rejilla-proyectos">' + papelera.map(tarjetaProyecto).join("") + "</div>" : "";
  conectarTarjetasProyecto();
}
function cerrarMenusProyecto() {
  document.querySelectorAll(".menu-proyecto .menu-desplegable")
    .forEach((m) => { m.hidden = true; });
  document.querySelectorAll("[data-menu-proyecto]").forEach((b) =>
    b.setAttribute("aria-expanded", "false"));
}
function conectarTarjetasProyecto() {
  document.querySelectorAll("[data-abrir]").forEach((boton) =>
    boton.addEventListener("click", async () => {
      await abrirProyecto(boton.dataset.abrir);
      ensenarProyectoEnLista(boton.dataset.abrir);
      mensajeConIrA("mensaje-proyecto",
        "Proyecto «" + (estado.proyecto ? estado.proyecto.nombre : "") +
        "» activo.", "llegada");
      $("mensaje-proyecto").focus();
    }));
  /* Abrir tocando la tarjeta (fuera del menu y de botones). */
  document.querySelectorAll(".tarjeta-proyecto[data-proyecto]").forEach((tarjeta) =>
    tarjeta.addEventListener("click", async (evento) => {
      if (evento.target.closest("button, a, input, select, .menu-proyecto")) return;
      const id = tarjeta.dataset.proyecto;
      if (!proyectosCache.some((x) => x.id === id && !x.eliminado_en)) return;
      await abrirProyecto(id);
      ensenarProyectoEnLista(id);
      mensajeConIrA("mensaje-proyecto",
        "Proyecto «" + (estado.proyecto ? estado.proyecto.nombre : "") +
        "» activo.", "llegada");
      $("mensaje-proyecto").focus();
    }));
  document.querySelectorAll("[data-restaurar]").forEach((boton) =>
    boton.addEventListener("click", async () => {
      try {
        await apiJson("/api/proyectos/" + encodeURIComponent(boton.dataset.restaurar) +
          "/restaurar", "POST", {});
        if (proyectoBorradoReciente &&
            proyectoBorradoReciente.id === boton.dataset.restaurar) {
          clearTimeout(temporizadorDeshacer);
          $("aviso-deshacer-proyecto").hidden = true;
          proyectoBorradoReciente = null;
        }
        mensaje("mensaje-proyecto", "Proyecto restaurado correctamente.", "exito");
        await cargarProyectos();
      } catch (error) { mensaje("mensaje-proyecto", error.message, "fallo"); }
    }));
  document.querySelectorAll("[data-purgar]").forEach((boton) =>
    boton.addEventListener("click", async () => {
      if (!await confirmarCapa({ titulo: "¿Borrar del todo «" +
          boton.dataset.nombre + "»?",
          texto: "Esto ya no se puede deshacer. Tus archivos " +
            "originales no se tocan.",
          aceptar: "Borrar del todo", peligro: true })) return;
      try {
        await api("/api/proyectos/" + encodeURIComponent(boton.dataset.purgar) + "/purgar",
          { method: "POST" });
        mensaje("mensaje-proyecto", "Proyecto borrado del todo.", "exito");
        await cargarProyectos();
      } catch (error) {
        if (error.llavesNoBorradas && error.llavesNoBorradas.length &&
            await confirmarCapa({ titulo: "¿Borrar el proyecto igualmente?",
              texto: error.message + " Las llaves se quedarían en " +
                "el almacén de llaves.",
              aceptar: "Borrar igualmente", peligro: true })) {
          try {
            const resultado = await api(
              "/api/proyectos/" + encodeURIComponent(boton.dataset.purgar) +
              "/purgar?forzar=true", { method: "POST" });
            mensaje("mensaje-proyecto",
              (resultado && resultado.aviso) || "Proyecto borrado del todo.",
              "aviso-msg");
            await cargarProyectos();
          } catch (errorForzado) {
            mensaje("mensaje-proyecto", errorForzado.message, "fallo");
          }
        } else {
          mensaje("mensaje-proyecto", error.message, "fallo");
        }
      }
    }));
  document.querySelectorAll("[data-menu-proyecto]").forEach((boton) => {
    const menu = boton.parentElement.querySelector(".menu-desplegable");
    boton.addEventListener("click", () => {
      const abierto = !menu.hidden;
      cerrarMenusProyecto();
      if (!abierto) {
        menu.hidden = false;
        boton.setAttribute("aria-expanded", "true");
        const primero = menu.querySelector("button");
        if (primero) primero.focus();
      }
    });
    menu.addEventListener("keydown", (evento) => {
      const opciones = [...menu.querySelectorAll("button")];
      const indice = opciones.indexOf(document.activeElement);
      if (evento.key === "Escape") { cerrarMenusProyecto(); boton.focus(); }
      else if (evento.key === "ArrowDown") {
        evento.preventDefault(); opciones[(indice + 1) % opciones.length].focus();
      } else if (evento.key === "ArrowUp") {
        evento.preventDefault();
        opciones[(indice - 1 + opciones.length) % opciones.length].focus();
      } else if (evento.key === "Tab") cerrarMenusProyecto();
    });
    menu.querySelectorAll("[data-accion]").forEach((opcion) =>
      opcion.addEventListener("click", () => {
        cerrarMenusProyecto();
        accionProyecto(boton.dataset.menuProyecto, opcion.dataset.accion, boton);
      }));
  });
}
document.addEventListener("click", (evento) => {
  /* Un clic dentro de un cuadro no cierra lo que haya detrás. */
  if (evento.target.closest("dialog")) return;
  if (!evento.target.closest(".menu-proyecto")) cerrarMenusProyecto();
});
async function accionProyecto(id, accion, botonMenu) {
  const p = proyectosCache.find((x) => x.id === id);
  if (!p) return;
  proyectoEnMenu = p;
  try {
    if (accion === "editar") {
      $("renombrar-nombre").value = p.nombre;
      $("renombrar-descripcion").value = p.descripcion || "";
      mensaje("mensaje-renombrar", "", "exito");
      abrirDialogoProyecto("dialogo-proyecto", botonMenu);
      $("renombrar-nombre").focus();
      return;
    }
    if (accion === "actualizar-ficheros") {
      /* Mismo trabajo, archivo nuevo: se abre ese proyecto y se va
         a Llegada, donde cada fuente se recarga sin rehacer pasos.
         Es la accion pedida al pulsar; ninguna otra redirige. */
      await abrirProyecto(id);
      mostrarEtapa("llegada");
      mensaje("mensaje-subida",
        "Proyecto abierto para actualizar ficheros.",
        "exito");
      return;
    }
    if (accion === "propiedades") { await abrirPropiedades(p, botonMenu); return; }
    if (accion === "duplicar") {
      $("duplicar-texto").textContent = "Se creará «" + p.nombre + " (copia)» con " +
        plural(p.num_fuentes || 0, "fuente", "fuentes") + ", " +
        plural(p.num_pasos || 0, "paso", "pasos") + ", " +
        plural(p.num_salidas || 0, "salida", "salidas") + " y " +
        plural(p.num_informes || 0, "informe", "informes") + ".";
      mensaje("mensaje-duplicar", "", "exito");
      abrirDialogoProyecto("dialogo-duplicar", botonMenu);
      return;
    }
    if (accion === "historial") { await abrirHistorial(p, botonMenu); return; }
    if (accion === "archivar") {
      await apiJson("/api/proyectos/" + encodeURIComponent(p.id) + "/archivar",
        "POST", { archivado: !p.archivado });
      if (!p.archivado && estado.proyectoId === p.id) soltarProyectoActivo();
      mensaje("mensaje-proyecto", p.archivado
        ? "Proyecto desarchivado correctamente."
        : "Proyecto archivado correctamente.", "exito");
      await cargarProyectos(); pintarFranja();
      return;
    }
    if (accion === "eliminar") {
      $("eliminar-texto").textContent = "Se moverá a la papelera «" + p.nombre + "» con " +
        plural(p.num_fuentes || 0, "fuente", "fuentes") + ", " +
        plural(p.num_pasos || 0, "paso", "pasos") + ", " +
        plural(p.num_salidas || 0, "salida", "salidas") + " y " +
        plural(p.num_informes || 0, "informe", "informes") +
        ". Podrás deshacerlo durante 12 segundos y restaurarlo durante 30 días. Tus archivos originales no se tocan.";
      mensaje("mensaje-eliminar", "", "exito");
      abrirDialogoProyecto("dialogo-eliminar-proyecto", botonMenu);
      /* Cancelar seguro manda y lleva el foco al abrir. */
      $("eliminar-cancelar").focus({ preventScroll: true });
    }
  } catch (error) { mensaje("mensaje-proyecto", error.message, "fallo"); }
}
async function abrirPropiedades(p, botonMenu) {
  /* Propiedades solo en Proyectos: nombre, fechas, calidad
     y frescura del resultado y copias (exportar/archivar). */
  proyectoEnMenu = p;
  const calidad = p.calidad_resultado || { codigo: "sin_resultado",
    texto: "◷ Sin resultado todavía" };
  $("dialogo-propiedades-titulo").textContent = "Propiedades de «" + p.nombre + "»";
  $("propiedades-resumen").textContent = "Creado el " + fechaLegible(p.creado_en) +
    " · " + (p.ultima_ejecucion
      ? "última ejecución " + fechaLegible(p.ultima_ejecucion.fecha)
      : "sin ejecutar todavía") +
    (p.descripcion ? " · " + p.descripcion : "");
  const linea = $("propiedades-calidad");
  linea.textContent = calidad.texto;
  linea.className = "calidad-resultado calidad-" + calidad.codigo;
  $("propiedades-archivar").textContent = p.archivado ? "Desarchivar" : "Archivar";
  mensaje("mensaje-propiedades", "", "exito");
  $("propiedades-elementos").innerHTML =
    '<p class="suave">Cargando la calidad del proyecto…</p>';
  abrirDialogoProyecto("dialogo-propiedades-proyecto", botonMenu);
  try {
    const datos = await api("/api/proyectos/" + encodeURIComponent(p.id) +
      "/dashboard/calidad");
    const elementos = (datos.calidad_proyecto &&
      datos.calidad_proyecto.elementos) || [];
    $("propiedades-elementos").innerHTML = elementos.map((elemento) =>
      '<div class="tarjeta elemento-defecto"><h3>' + escapar(elemento.titulo) +
      '</h3><div class="elemento-valor">' + escapar(
        typeof elemento.valor === "number"
          ? numeroAgrupado(elemento.valor) : valorCelda(elemento.valor)) +
      "</div>" + (elemento.detalle
        ? '<p class="suave">' + escapar(String(elemento.detalle).split("\n")[0]) + "</p>"
        : "") + "</div>").join("");
  } catch (error) { mensaje("mensaje-propiedades", error.message, "fallo"); }
}
$("propiedades-cerrar").addEventListener("click", () =>
  $("dialogo-propiedades-proyecto").close());
$("propiedades-exportar").addEventListener("click", () => {
  const p = proyectoEnMenu;
  if (!p) return;
  $("dialogo-propiedades-proyecto").close();
  $("exportar-texto").textContent = "Se descargará un archivo .etlmaster con «" +
    p.nombre + "» (" + plural(p.num_fuentes || 0, "fuente", "fuentes") + ", " +
    plural(p.num_pasos || 0, "paso", "pasos") + ", " +
    plural(p.num_salidas || 0, "salida", "salidas") + " y " +
    plural(p.num_informes || 0, "informe", "informes") +
    "), para guardarlo o importarlo en otro equipo.";
  const soloPasos = document.querySelector(
    'input[name="exportar-modo"][value="solo-pasos"]');
  if (soloPasos) soloPasos.checked = true;
  $("exportar-aviso-datos").hidden = true;
  mensaje("mensaje-exportar-proyecto", "", "exito");
  abrirDialogoProyecto("dialogo-exportar-proyecto", null);
});
$("propiedades-archivar").addEventListener("click", async () => {
  const p = proyectoEnMenu;
  if (!p) return;
  try {
    await apiJson("/api/proyectos/" + encodeURIComponent(p.id) + "/archivar", "POST",
      { archivado: !p.archivado });
    if (p.archivado === false && estado.proyectoId === p.id) soltarProyectoActivo();
    $("dialogo-propiedades-proyecto").close();
    mensaje("mensaje-proyecto", p.archivado
      ? "Proyecto desarchivado correctamente." : "Proyecto archivado correctamente.", "exito");
    await cargarProyectos(); pintarFranja();
  } catch (error) { mensaje("mensaje-propiedades", error.message, "fallo"); }
});
function soltarProyectoActivo() {
  cerrarAvisoNoEncajan();
  limpiarEstadoEditorNodo();
  limpiarResiduosProyectoAnterior();
  estado.proyectoId = null; estado.proyecto = null; estado.guardadoEn = null;
  estado.programacionesResumen = null;
  reiniciarEjecucion(); pintarEjecucion();
  reiniciarPanelDatos();
  localStorage.removeItem("etlmaster-proyecto");
  $("selector-proyecto").value = "";
  const calidad = $("calidad-proyecto-activo");
  if (calidad) calidad.hidden = true;
}
$("formulario-renombrar").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  if (!proyectoEnMenu) return;
  if (!$("renombrar-nombre").value.trim()) {
    mensaje("mensaje-renombrar",
      "Escribe el nombre del proyecto.", "fallo");
    $("renombrar-nombre").focus();
    return;
  }
  try {
    await apiJson("/api/proyectos/" + encodeURIComponent(proyectoEnMenu.id), "PUT", {
      nombre: $("renombrar-nombre").value.trim(),
      descripcion: $("renombrar-descripcion").value.trim(),
    });
    $("dialogo-proyecto").close();
    mensaje("mensaje-proyecto", "Proyecto editado correctamente.", "exito");
    await cargarProyectos();
    if (estado.proyectoId === proyectoEnMenu.id) await refrescarProyecto();
    pintarFranja();
  } catch (error) { mensaje("mensaje-renombrar", error.message, "fallo"); }
});
$("renombrar-cancelar").addEventListener("click", () => $("dialogo-proyecto").close());
$("formulario-duplicar").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  if (!proyectoEnMenu) return;
  const modo = document.querySelector('input[name="duplicar-modo"]:checked');
  try {
    const copia = await apiJson(
      "/api/proyectos/" + encodeURIComponent(proyectoEnMenu.id) + "/duplicar", "POST",
      { con_datos: !modo || modo.value === "con-datos" });
    $("dialogo-duplicar").close();
    mensaje("mensaje-proyecto", "Proyecto duplicado correctamente: «" + copia.nombre + "».", "exito");
    await cargarProyectos();
  } catch (error) { mensaje("mensaje-duplicar", error.message, "fallo"); }
});
$("duplicar-cancelar").addEventListener("click", () => $("dialogo-duplicar").close());
$("eliminar-cancelar").addEventListener("click", () => $("dialogo-eliminar-proyecto").close());
let temporizadorDeshacer = null;
let proyectoBorradoReciente = null;
$("eliminar-confirmar").addEventListener("click", async () => {
  if (!proyectoEnMenu) return;
  const borrado = proyectoEnMenu;
  try {
    await api("/api/proyectos/" + encodeURIComponent(borrado.id), { method: "DELETE" });
    $("dialogo-eliminar-proyecto").close();
    if (estado.proyectoId === borrado.id) soltarProyectoActivo();
    mensaje("mensaje-proyecto", "", "exito");
    await cargarProyectos(); pintarFranja();
    /* Confirmar + deshacer temporal, las dos protecciones. */
    proyectoBorradoReciente = borrado;
    const aviso = $("aviso-deshacer-proyecto");
    aviso.hidden = false;
    clearTimeout(temporizadorDeshacer);
    temporizadorDeshacer = setTimeout(() => {
      aviso.hidden = true; proyectoBorradoReciente = null;
    }, 12000);
    $("deshacer-eliminar-proyecto").focus();
  } catch (error) { mensaje("mensaje-eliminar", error.message, "fallo"); }
});
$("deshacer-eliminar-proyecto").addEventListener("click", async () => {
  if (!proyectoBorradoReciente) return;
  const borrado = proyectoBorradoReciente;
  clearTimeout(temporizadorDeshacer);
  $("aviso-deshacer-proyecto").hidden = true;
  proyectoBorradoReciente = null;
  try {
    await apiJson("/api/proyectos/" + encodeURIComponent(borrado.id) +
      "/restaurar", "POST", {});
    mensaje("mensaje-lista-proyectos",
      "Proyecto «" + borrado.nombre + "» restaurado.",
      "exito");
    await cargarProyectos();
  } catch (error) { mensaje("mensaje-proyecto", error.message, "fallo"); }
});
function pintarGuiaPlantilla() {
  const guia = estado.guiaPlantilla;
  const vigente = Boolean(guia && guia.proyectoId === estado.proyectoId &&
    Array.isArray(guia.pasos) && guia.pasos.length);
  /* La guia dice el estado real de ahora, no el del nacimiento:
     si los huecos ya estan cargados no sigue diciendo «Aun sin
     cargar», y si falta alguno nombra solo los que faltan. */
  let pasos = vigente ? guia.pasos : [];
  const fuentes = (estado.proyecto && estado.proyecto.fuentes) || null;
  if (vigente && fuentes && fuentes.length && pasos.length > 1) {
    const faltan = fuentes.filter((f) => f.sin_cargar);
    const pasoArchivos = faltan.length
      ? "Suelta tus archivos en los huecos de Llegada que faltan: " +
        faltan.map((f) => "«" + f.nombre + "»").join(", ") +
        ". Aún sin cargar."
      : "Ya están cargados tus archivos en sus huecos de Llegada.";
    pasos = pasos.map((paso, indice) =>
      indice === 1 ? pasoArchivos : paso);
  }
  for (const [cajaId, pasosId] of [
      ["guia-plantilla-proyectos", "guia-plantilla-proyectos-pasos"],
      ["guia-plantilla", "guia-plantilla-pasos"]]) {
    const caja = $(cajaId);
    if (!caja) continue;
    caja.hidden = !vigente;
    if (vigente) {
      $(pasosId).innerHTML = pasos.map((paso) =>
        "<li>" + escapar(paso) + "</li>").join("");
    }
  }
}
