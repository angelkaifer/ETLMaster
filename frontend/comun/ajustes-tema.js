"use strict";
/* ETLMaster: interfaz por pantallas, sin librerías. */

const estado = {
  proyectoId: localStorage.getItem("etlmaster-proyecto") || null,
  proyecto: null,
  etapa: "proyectos",
  menu: [],
  flujo: { nodos: [], conexiones: [] },
  salidas: [],
  salidaElegida: null,
  dashboard: null,
  conexionSeleccionada: null,
  /* Nodos seleccionados en el lienzo: el primer clic solo
     selecciona; el marco Ctrl+arrastrar y Ctrl+clic/Ctrl+Espacio
     hacen la selección múltiple. Distinta de panelSeleccion, que es
     lo que enseña el panel de datos. */
  nodosSeleccionados: [],
  ultimoNodoUsadoId: null,  // La nueva cae pegada a la ultima usada
  conexionTeclado: null,
  focoAlCerrar: null,
  /* Retorno de la info (ⓘ/Ayuda): dónde estaba la persona al abrirla,
     para volver ahí al cerrarla sin cerrar lo de detrás. */
  ayudaRetorno: null,
  nodoEditando: null,
  /* Borrador del diálogo: Cancelar no toca el nodo; solo
     Guardar copia el borrador sobre el nodo del lienzo. */
  borradorNodo: null,
  accionEditando: null,
  /* Foto del formulario al abrir «Editar paso»: cerrar fuera, con
     Escape o Cancelar avisa si hay cambios sin guardar. */
  fotoFormularioNodo: null,
  /* Código probado en la previa y con error: «Aplicar paso» no se
     enciende para ese código exacto; al cambiarlo, el freno cae. */
  errorCodigoPythonEditor: null,
  errorCodigoRBanco: null,
  previaToken: 0,
  previaTemporizador: null,
  avisosMigracionCerrados: {},
  columnasEntrada: { 0: null, 1: null },
  nombresEntrada: {},
  guardadoEn: null,
  tiposBaseDatos: [],
  tiposBaseDatosCargados: false,
  baseDatosProbada: false,
  exportacionProbada: false,
  exportacionSalidaId: null,
  previaExportar: null,
  informeEditando: null,
  copiaInformeId: null,
  copiaBdProbada: false,
  googleEstadoCargado: false,
  historialFlujo: [],
  etiquetasHistorial: [],
  indiceHistorial: -1,
  /* Panel inferior único de datos. La selección y su consulta se
     guardan por fuente/nodo/salida en panelCache: reabrir la misma conserva
     búsqueda, filtro, orden y página; cambiar de selección parte de cero. */
  panelEstado: "recogido",
  panelSeleccion: null,
  panelConsulta: null,
  panelDatos: null,
  panelError: "",
  panelCargando: false,
  panelToken: 0,
  panelCache: {},
  panelSeleccionPorEtapa: {},
  panelAlturas: {},
  /* Tamano elegido recordado por etapa. */
  panelTamanosPorEtapa: {},
  panelFocoOrigen: null,
  panelTemporizadorBuscar: null,
  panelOrdenPendienteFoco: null,
  panelAvisoPendienteFoco: null,
  panelExtrasAbierto: null,
  filasEntrada: { 0: null, 1: null },
  ejecucion: null,
  /* Caja «Repetir por cada…» abierta dentro del lienzo, o null. */
  cajaAbierta: null,
  /* Guía de la plantilla recién creada: se ve en Proyectos y, si la
     persona decide ir, también en Llegada. Nunca mueve de etapa. */
  guiaPlantilla: null,
  /* Resumen de programaciones ya cargadas, para el
     distintivo de «6 · Programar» sin entrar en la etapa. */
  programacionesResumen: null,
};

const $ = (id) => document.getElementById(id);
/* Al cerrar un diálogo (Escape o Cancelar), el foco vuelve al
   botón que lo abrió, no se pierde al principio de la página. */
(() => {
  const abrirOriginal = HTMLDialogElement.prototype.showModal;
  HTMLDialogElement.prototype.showModal = function () {
    this._focoPrevio = document.activeElement;
    const resultado = abrirOriginal.call(this);
    /* Cancelar o Cerrar manda al abrir: un Enter distraído no
       aplica nada. Si el diálogo ya enfocó un campo, se respeta. */
    const activo = document.activeElement;
    if (!activo || activo === document.body ||
        activo.tagName === "BUTTON") {
      const seguro = [...this.querySelectorAll("button")]
        .find((b) => /^(cancelar|cerrar|seguir aquí|no, gracias)/i
          .test(b.textContent.trim()));
      if (seguro) seguro.focus({ preventScroll: true });
    }
    return resultado;
  };
  window.addEventListener("beforeunload", (evento) => {
    const editorAbierto = document.querySelector(
      "dialog[open] input, dialog[open] select, dialog[open] textarea");
    if (editorAbierto) { evento.preventDefault(); evento.returnValue = ""; }
  });
  document.addEventListener("close", (evento) => {
    const dialogo = evento.target;
    if (!(dialogo instanceof HTMLDialogElement)) return;
    const previo = dialogo._focoPrevio;
    if (previo && previo !== document.body &&
        document.contains(previo) &&
        (document.activeElement === document.body ||
         dialogo.contains(document.activeElement)))
      previo.focus({ preventScroll: true });
  }, true);
})();

/* Ajustes acordeon: tema de tres opciones (Automatico
   sigue a tu equipo, Claro, Oscuro; el modo por hora ya no existe
   y su migracion se declara con un aviso una sola vez), letra y
   densidad en una tarjeta y Restablecer solo apariencia. Tocar
   alimenta un borrador y la previa dentro de la tarjeta abierta:
   nada se aplica ni se guarda hasta Guardar cambios, junto al
   titulo. Descartar vuelve a lo guardado sin escribir claves.
   Salir con cambios pregunta; recargar o cerrar la pestana con
   cambios sin guardar los pierde, declarado en la ayuda. El resto
   de tarjetas de Ajustes no entra en el borrador ni en la
   pregunta.*/
const ESCALAS_LETRA = [0.9, 1, 1.125, 1.25];
function nombreDensidad(densidad) {
  return densidad === "compacta" ? "compacta" : "cómoda";
}
function nombreLetra(escala) {
  return escala === 0.9 ? "pequeña" : escala === 1 ? "normal"
    : escala === 1.125 ? "grande" : "muy grande";
}
function equipoEnOscuro() {
  return window.matchMedia("(prefers-color-scheme: dark)").matches;
}
function temaEfectivo(preferencia) {
  return temaEfectivoDe(preferencia, equipoEnOscuro());
}
function aplicarTema(tema, guardar) {
  const valido = ["claro", "oscuro", "automatico"].includes(tema)
    ? tema : "claro";
  document.documentElement.dataset.tema = valido;
  document.documentElement.dataset.temaEfectivo = temaEfectivo(valido);
  const selector = $("selector-tema");
  if (selector) selector.value = valido;
  if (guardar) {
    try { localStorage.setItem("etlmaster-tema", valido); } catch (error) { /* Sin guardar. */ }
  }
}
function aplicarDensidad(densidad, guardar) {
  const valida = ["comoda", "compacta"].includes(densidad) ? densidad : "comoda";
  document.documentElement.dataset.densidad = valida;
  if (guardar) {
    try { localStorage.setItem("etlmaster-densidad", valida); }
    catch (error) { /* Sin guardar: vale para esta sesión. */ }
  }
}
function aplicarLetraGuardada(escala, guardar) {
  document.documentElement.dataset.letra = String(escala);
  document.documentElement.style.fontSize = (16 * escala) + "px";
  if (guardar) {
    try { localStorage.setItem("etlmaster-letra", String(escala)); }
    catch (error) { /* Sin guardar: vale para esta sesión. */ }
  }
  ajustarAltoCabecera();
  requestAnimationFrame(ajustarAltoCabecera);
  if (typeof pintarConexiones === "function") pintarConexiones();
  if (typeof pintarCablesBanco === "function" && estado.banco) {
    pintarCablesBanco();
  }
}
aplicarTema(document.documentElement.dataset.tema || "claro", false);
aplicarDensidad(document.documentElement.dataset.densidad || "comoda", false);
const guardadoAjustes = {
  tema: document.documentElement.dataset.tema || "claro",
  letra: ESCALAS_LETRA.includes(
    Number(document.documentElement.dataset.letra))
    ? Number(document.documentElement.dataset.letra) : 1,
  densidad: document.documentElement.dataset.densidad || "comoda",
};
let borradorAjustes = { ...guardadoAjustes };
let tarjetaAcordeonAbierta = null;
function ajustesSucios() {
  return borradorAjustes.tema !== guardadoAjustes.tema ||
    borradorAjustes.letra !== guardadoAjustes.letra ||
    borradorAjustes.densidad !== guardadoAjustes.densidad;
}
function descripcionTema(tema) {
  if (tema === "automatico") {
    return "automático, sigue a tu equipo · ahora " +
      temaEfectivo("automatico");
  }
  return tema + " siempre";
}
function cambiosAjustesEnLlano() {
  const cambios = [];
  if (borradorAjustes.tema !== guardadoAjustes.tema) {
    cambios.push("el tema a " + borradorAjustes.tema);
  }
  if (borradorAjustes.letra !== guardadoAjustes.letra) {
    cambios.push("la letra a " + nombreLetra(borradorAjustes.letra));
  }
  if (borradorAjustes.densidad !== guardadoAjustes.densidad) {
    cambios.push("la densidad a " + nombreDensidad(borradorAjustes.densidad));
  }
  return cambios;
}
function pintarAjustes() {
  const sucio = ajustesSucios();
  document.querySelectorAll("[data-tema-opcion]").forEach((boton) => {
    boton.setAttribute("aria-pressed",
      String(boton.dataset.temaOpcion === borradorAjustes.tema));
  });
  document.querySelectorAll("[data-densidad-opcion]").forEach((boton) => {
    boton.setAttribute("aria-pressed",
      String(boton.dataset.densidadOpcion === borradorAjustes.densidad));
  });
  const estadoLetra = $("estado-letra-ajustes");
  if (estadoLetra) {
    estadoLetra.textContent = "Letra " + nombreLetra(borradorAjustes.letra);
  }
  document.querySelectorAll("#boton-letra-menos,[data-letra-menos]")
    .forEach((boton) => {
      boton.disabled = borradorAjustes.letra <= ESCALAS_LETRA[0];
    });
  document.querySelectorAll("#boton-letra-mas,[data-letra-mas]")
    .forEach((boton) => {
      boton.disabled = borradorAjustes.letra >=
        ESCALAS_LETRA[ESCALAS_LETRA.length - 1];
    });
  const equipo = equipoEnOscuro() ? "oscuro" : "claro";
  $("estado-equipo-tema").textContent = "Ahora: " + equipo + ".";
  /* El movimiento sigue al equipo y se dice en
     palabras, en vivo si el equipo cambia; no hay ajuste propio
     que pise al equipo.*/
  const estadoMovimiento = $("estado-movimiento-equipo");
  if (estadoMovimiento) {
    estadoMovimiento.textContent = window.matchMedia(
      "(prefers-reduced-motion: reduce)").matches
      ? "Movimiento: reducido en tu equipo, respetado."
      : "Movimiento: sigue a tu equipo.";
  }
  const previaTema = $("previa-tema");
  previaTema.dataset.previaTema = temaEfectivo(borradorAjustes.tema);
  $("previa-tema-estado").textContent =
    borradorAjustes.tema === "automatico"
      ? "Automático · ahora " + temaEfectivo("automatico")
      : (borradorAjustes.tema === "claro" ? "Claro · siempre claro"
        : "Oscuro · siempre oscuro");
  const dondeVive = $("donde-vive-ajustes");
  if (dondeVive && !almacenamientoDisponible() &&
      !dondeVive.dataset.sinAlmacen) {
    dondeVive.dataset.sinAlmacen = "1";
    dondeVive.textContent += " Este navegador no deja guardar: valdrá solo esta sesión.";
  }
  const previaLetra = $("previa-letra");
  previaLetra.style.fontSize = (16 * borradorAjustes.letra) + "px";
  previaLetra.dataset.densidadPrevia = borradorAjustes.densidad;
  $("previa-letra-ayuda").style.fontSize =
    (15 * borradorAjustes.letra) + "px";
  $("previa-letra-ayuda").style.lineHeight = "1.45";
  $("previa-letra-estado").textContent = "Letra " +
    nombreLetra(borradorAjustes.letra) + " · " +
    nombreDensidad(borradorAjustes.densidad);
  document.querySelectorAll("[data-distintivo-sin-guardar]")
    .forEach((distintivo) => { distintivo.hidden = !sucio; });
  $("ajustes-guardar").disabled = !sucio;
  $("ajustes-descartar").disabled = !sucio;
  const sucioTema = borradorAjustes.tema !== guardadoAjustes.tema;
  $("resumen-acordeon-tema").textContent =
    (sucioTema ? "Sin guardar: " : "Ahora: ") +
    descripcionTema(borradorAjustes.tema) + ".";
  const sucioLetra = borradorAjustes.letra !== guardadoAjustes.letra ||
    borradorAjustes.densidad !== guardadoAjustes.densidad;
  $("resumen-acordeon-letra").textContent =
    (sucioLetra ? "Sin guardar: " : "Ahora: ") + "letra " +
    nombreLetra(borradorAjustes.letra) + " · " +
    nombreDensidad(borradorAjustes.densidad) + ".";
}
function fijarAcordeonAjustes(nombre) {
  /* Un tema cada vez en toda la pantalla: abrir una tarjeta
     acordeon cierra la que estuviera abierta, sea Tema,
     Dependencias externas, una de estado o Ayuda. */
  tarjetaAcordeonAbierta = nombre;
  document.querySelectorAll("#etapa-herramientas [data-acordeon]")
    .forEach((tarjeta) => {
    const abierta = tarjeta.dataset.acordeon === tarjetaAcordeonAbierta;
    tarjeta.classList.toggle("abierta", abierta);
    tarjeta.querySelector(".cabecera-acordeon")
      .setAttribute("aria-expanded", String(abierta));
    tarjeta.querySelector(".cuerpo-acordeon").hidden = !abierta;
  });
  pintarAjustes();
  if (typeof pintarResumenDependencias === "function")
    pintarResumenDependencias();
}
function abrirTarjetaAcordeon(nombre) {
  fijarAcordeonAjustes(
    tarjetaAcordeonAbierta === nombre ? null : nombre);
}
function abrirAcordeonDe(el) {
  const tarjeta = el && el.closest
    ? el.closest("[data-acordeon]") : null;
  if (tarjeta) fijarAcordeonAjustes(tarjeta.dataset.acordeon);
  return tarjeta;
}
document.querySelectorAll("[data-acordeon] .cabecera-acordeon")
  .forEach((boton) => {
    boton.addEventListener("click", () =>
      abrirTarjetaAcordeon(boton.closest("[data-acordeon]").dataset.acordeon));
  });

/* ---------- Ayuda buscador ----------
   Una sola pantalla de herramientas: buscador protagonista en llano
   arriba, banda de capitulos e indice de apartados reales (sin
   inventar textos nuevos). Teclear no abre, instala ni guarda nada
   solo: sugiere encajes pulsables y la persona pulsa. Todas las
   tarjetas son acordeones a ancho completo del mismo sistema;
   Dependencias externas es un solo nodo desde Ajustes y desde
   Ayuda, R primero y Parquet segunda bajo R con su estado y
   acciones reales.*/
let resumenROverride = null;
let resumenParquetOverride = null;
function cortoEstadoR() {
  if (resumenROverride) return resumenROverride;
  const e = typeof ultimoEstadoR !== "undefined" ? ultimoEstadoR : null;
  if (!e) return "R: comprobando…";
  if (e.disponible && e.estado === "listo") return "✓ R listo";
  if (e.disponible) return "⚠ R instalado, con aviso";
  if (e.estado === "sin_comprobar") return "⚠ R sin comprobar";
  return modoUso === "servidor"
    ? "⏳ R en espera: falta en el servidor"
    : "⏳ R en espera: falta en este equipo";
}
function cortoEstadoParquet() {
  if (resumenParquetOverride) return resumenParquetOverride;
  const e = typeof ultimoEstadoParquet !== "undefined"
    ? ultimoEstadoParquet : null;
  if (!e) return "Parquet: comprobando…";
  return e.disponible ? "✓ Parquet listo"
    : "⏳ Parquet en espera: falta el extra";
}
function pintarResumenDependencias() {
  const resumen = $("resumen-dependencias");
  if (!resumen) return;
  resumen.textContent =
    (tarjetaAcordeonAbierta === "dependencias" ? "Abierta" : "Cerrada") +
    " · " + cortoEstadoR() + " · " + cortoEstadoParquet() + ".";
}
function abrirDependencias(abrir) {
  const quiero = abrir === undefined
    ? tarjetaAcordeonAbierta !== "dependencias" : Boolean(abrir);
  fijarAcordeonAjustes(quiero ? "dependencias"
    : tarjetaAcordeonAbierta === "dependencias"
      ? null : tarjetaAcordeonAbierta);
}
function actualizarChecklistR() {
  /* Casillas 1-2 manuales; la 3 es derivada del estado real: nadie
     puede marcar a mano que «Comprobar R» dice que esta. */
  const e = typeof ultimoEstadoR !== "undefined" ? ultimoEstadoR : null;
  const listo = Boolean(e && e.disponible && e.estado === "listo")
    && !resumenROverride;
  const derivada = $("paso-r-comprobado");
  if (derivada) derivada.checked = listo;
  const estado = $("estado-paso-r-comprobado");
  if (estado) estado.textContent = listo
    ? "Comprobado: R está y el gris del banco se levanta."
    : (e && e.estado === "sin_comprobar") || resumenROverride
      ? "No se ha podido comprobar todavía; no se afirma que falte."
      : "Todavía sin comprobar que R esté.";
  const manuales = document.querySelectorAll("[data-paso-r]:checked").length;
  const hechos = manuales + (listo ? 1 : 0);
  const progreso = $("progreso-guia-r");
  if (progreso) progreso.textContent = hechos + " de 3 pasos hechos" +
    (hechos === 3 ? "."
      : manuales === 2 && !listo
        ? ": falta que «Comprobar R» diga que está." : ".");
}
let cortoExtrasLlaves = null;
let cortoExtrasRed = null;
function pintarResumenExtras() {
  const resumen = $("resumen-acordeon-extras");
  if (!resumen) return;
  const partes = [cortoExtrasLlaves, cortoExtrasRed].filter(Boolean);
  resumen.textContent = partes.length
    ? partes.join(" · ") + "."
    : "Comprobando llaves y red local…";
}
const NOMBRES_CAPITULO = {
  todo: "Todo", ajustes: "Ajustes", empezar: "Empezar", traer: "Traer datos",
  lienzo: "Lienzo", "salida-r": "Salida y R",
  dependencias: "Dependencias externas", extras: "Extras",
  copia: "Copia", version: "Versión",
};
/* Tabla capitulo -> apartados reales : cada encaje aterriza en
   contenido que ya existe; ningun capitulo vacio ni fingido. */
const APARTADOS_AYUDA = [
  { titulo: "Tema", capitulo: "ajustes", tipo: "acordeon", nombre: "tema",
    claves: "tema claro oscuro automatico noche apariencia color" },
  { titulo: "Letra y densidad", capitulo: "ajustes", tipo: "acordeon",
    nombre: "letra",
    claves: "letra densidad compacta comoda tamano texto grande pequena" },
  { titulo: "Restablecer todo Ajustes", capitulo: "ajustes",
    tipo: "acordeon", nombre: "restablecer",
    claves: "restablecer reiniciar apariencia volver fabrica deshacer ajustes" },
  { titulo: "Ver el ejemplo", capitulo: "empezar", tipo: "details",
    id: "detalle-ejemplo",
    claves: "empezar ejemplo prueba datos ficticios primera vez" },
  { titulo: "Qué promete ETLMaster (límites honestos)",
    capitulo: "empezar", tipo: "details", id: "que-promete-etlmaster",
    claves: "limites promete filas paneles maximo volumen" },
  { titulo: "Cómo se anota un formato libre (expresión regular)",
    capitulo: "traer", tipo: "details", id: "detalle-formato-libre",
    claves: "traer datos formato libre expresion regular patron comprobar codigo postal" },
  { titulo: "Llaves de fuentes", capitulo: "traer", tipo: "tarjeta",
    foco: "titulo-llaves",
    claves: "llave llaves fuentes contrasena token google api guardar clave" },
  { titulo: "Atajos de teclado, por bancos", capitulo: "lienzo",
    tipo: "details", id: "atajos-teclado",
    claves: "atajos teclado lienzo banco dashboard teclas ctrl" },
  { titulo: "Qué significa cada aviso", capitulo: "lienzo",
    tipo: "details", id: "detalle-avisos",
    claves: "avisos significa aviso falta gris desactualizada error" },
  { titulo: "R: instalar y comprobar", capitulo: "salida-r",
    tipo: "dependencias", foco: "titulo-tarjeta-r",
    claves: "r instalar comprobar descargar cran banco salida estadistica paquetes" },
  { titulo: "Dependencias externas", capitulo: "dependencias",
    tipo: "dependencias", foco: "boton-acordeon-dependencias",
    claves: "dependencias externas dependencia" },
  { titulo: "Parquet, Feather y ORC", capitulo: "dependencias",
    tipo: "dependencias", foco: "titulo-tarjeta-parquet",
    claves: "parquet feather orc pyarrow extra instalar comprobar formatos grandes" },
  { titulo: "Extras y conexión", capitulo: "extras", tipo: "tarjeta",
    foco: "titulo-extras", claves: "extras conexion" },
  { titulo: "Probar en el móvil (red local)", capitulo: "extras",
    tipo: "tarjeta", foco: "titulo-red-local",
    claves: "red local movil wifi codigo sesion probar telefono exponer" },
  { titulo: "Protección de tu panel", capitulo: "extras",
    tipo: "tarjeta", foco: "titulo-proteccion",
    claves: "proteccion panel personales compartir ocultar" },
  { titulo: "Acceso", capitulo: "extras", tipo: "tarjeta",
    foco: "titulo-acceso",
    claves: "acceso cuenta contrasena servidor modo entrar sesion" },
  { titulo: "Registro: quién hizo qué", capitulo: "extras",
    tipo: "tarjeta", foco: "titulo-registro",
    claves: "registro quien hizo que historial actividad" },
  { titulo: "Administración del servidor", capitulo: "extras",
    tipo: "tarjeta", foco: "titulo-admin",
    claves: "administracion servidor cuentas crear admin cuota" },
  { titulo: "Declaración de accesibilidad", capitulo: "extras",
    tipo: "details", id: "declaracion-accesibilidad",
    claves: "accesibilidad lector pantalla teclado zoom wcag" },
  { titulo: "Copia de seguridad", capitulo: "copia", tipo: "copia",
    claves: "copia seguridad descargar fecha hacer copia ahora respaldo" },
  { titulo: "Probar o restaurar una copia", capitulo: "copia",
    tipo: "copia-tarjeta",
    claves: "probar restaurar copia restauracion recuperar zip" },
  { titulo: "Versión de ETLMaster", capitulo: "version",
    tipo: "tarjeta", foco: "titulo-version",
    claves: "version numero que version tengo" },
  { titulo: "Qué es ETLMaster e historial", capitulo: "version",
    tipo: "tarjeta", foco: "titulo-que-es",
    claves: "que es etlmaster historial retencion cargas" },
  /* La pasada vive en su etapa: el encaje lleva a «6 · Programar»
     y el apartado de Ayuda cuenta lo mismo en titular y dos
     líneas para quien lo abra desde el acordeón. */
  { titulo: "Programar la pasada: el archivo renovado cada mañana",
    capitulo: "empezar", tipo: "details", id: "detalle-programar-pasada",
    etapa: "programar",
    claves: "programar programacion pasada automatica mesa llegada " +
      "archivo renovado renovada cada manana" },
];
function apartadoVisible(apartado) {
  const id = apartado.tipo === "details" ? apartado.id
    : apartado.tipo === "acordeon" ? "boton-acordeon-" + apartado.nombre
    : apartado.tipo === "copia" ? "tarjeta-copia-resumen"
    : apartado.tipo === "copia-tarjeta"
      ? (modoUso === "servidor" ? "tarjeta-cuenta-servidor"
         : "tarjeta-copia-local")
    : apartado.foco;
  const el = $(id);
  if (!el) return false;
  /* Plegado no es ausente: un apartado dentro de un
     acordeon cerrado sigue existiendo y el buscador lo sugiere;
     pulsar el encaje lo despliega y aterriza con foco
     (irApartadoAyuda). Solo deja de encajar lo que el modo oculta
     de verdad (tarjeta hidden en servidor/local), nunca el cuerpo
     plegado de un acordeon: teclear no abre nada solo. */
  for (let nodo = el; nodo; nodo = nodo.parentElement) {
    /* El filtro de capítulo tampoco es ausencia: pulsar el
       encaje lo quita antes de aterrizar (irApartadoAyuda), así
       que «tema oscuro» encaja aunque el capítulo puesto sea
       otro. Solo deja de encajar lo oculto por modo. */
    if (nodo.hidden && !nodo.classList.contains("cuerpo-acordeon") &&
        nodo.dataset.filtradoCapitulo !== "1")
      return false;
  }
  return true;
}
function marcarCapitulo(nombre) {
  document.querySelectorAll("[data-capitulo]").forEach((boton) => {
    const actual = boton.dataset.capitulo === nombre;
    boton.classList.toggle("actual", actual);
    if (actual) boton.setAttribute("aria-current", "true");
    else boton.removeAttribute("aria-current");
    const marca = boton.querySelector(".capitulo-actual");
    if (marca) marca.hidden = !actual;
  });
}
function aterrizarAyuda(el) {
  if (!el) return;
  el.scrollIntoView({ block: "start" });
  requestAnimationFrame(() => el.focus({ preventScroll: true }));
}
function filtrarCapitulo(nombre) {
  marcarCapitulo(nombre);
  document.querySelectorAll("[data-capitulo-bloque]").forEach((bloque) => {
    const suyo = nombre === "todo" ||
      bloque.dataset.capituloBloque.split(" ").includes(nombre);
    /* Solo se oculta lo visible y solo se reenseña lo que el
       propio filtro ocultó: lo oculto por modo no resucita. */
    if (!suyo && !bloque.hidden) {
      bloque.hidden = true;
      bloque.dataset.filtradoCapitulo = "1";
    } else if (suyo && bloque.dataset.filtradoCapitulo === "1") {
      bloque.hidden = false;
      delete bloque.dataset.filtradoCapitulo;
    }
  });
  document.querySelectorAll(
    ".lista-acordeones-ajustes,.acordeon-ajustes").forEach((lista) => {
    const alguna = [...lista.children].some((hijo) => !hijo.hidden);
    if (!alguna && !lista.hidden) {
      lista.hidden = true;
      lista.dataset.filtradoCapitulo = "1";
    } else if (alguna && lista.dataset.filtradoCapitulo === "1") {
      lista.hidden = false;
      delete lista.dataset.filtradoCapitulo;
    }
  });
}
function abrirDetalleEstado(id) {
  const detalle = $(id);
  if (!detalle) return null;
  if (detalle.tagName === "DETAILS") detalle.open = true;
  else abrirAcordeonDe(detalle);
  return detalle;
}
function abrirDetalleDeTarjeta(el) {
  /* El buscador aterriza abriendo la tarjeta elegida: nace
     recogida y su texto entero vive dentro. */
  abrirAcordeonDe(el);
}
function irApartadoAyuda(apartado) {
  filtrarCapitulo("todo");
  marcarCapitulo(apartado.capitulo);
  if (apartado.etapa) {
    mostrarEtapa(apartado.etapa);
    return;
  }
  if (apartado.tipo === "acordeon") {
    const boton = $("boton-acordeon-" + apartado.nombre);
    if (boton.getAttribute("aria-expanded") !== "true")
      abrirTarjetaAcordeon(apartado.nombre);
    aterrizarAyuda(boton);
  } else if (apartado.tipo === "dependencias") {
    abrirDependencias(true);
    aterrizarAyuda($(apartado.foco));
  } else if (apartado.tipo === "details") {
    const detalle = $(apartado.id);
    abrirAcordeonDe(detalle);
    detalle.open = true;
    aterrizarAyuda(detalle.querySelector("summary"));
  } else if (apartado.tipo === "copia") {
    abrirAcordeonDe($("titulo-copia-resumen"));
    aterrizarAyuda($("titulo-copia-resumen"));
  } else if (apartado.tipo === "copia-tarjeta") {
    const tituloCopia = $(modoUso === "servidor"
      ? "titulo-copia-cuenta" : "titulo-copia-local");
    abrirDetalleDeTarjeta(tituloCopia);
    aterrizarAyuda(tituloCopia);
  } else {
    const destino = $(apartado.foco);
    abrirDetalleDeTarjeta(destino);
    aterrizarAyuda(destino);
  }
}
/* Los capítulos filtran en sitio: enseñan solo sus bloques,
   sin scroll ni mover el foco. */
document.querySelectorAll("[data-capitulo]").forEach((boton) => {
  boton.addEventListener("click", () =>
    filtrarCapitulo(boton.dataset.capitulo));
});
const PALABRAS_VACIAS_AYUDA = new Set(("que quieres quiero hacer como se " +
  "el la los las un una unos unas de del en a al para por con sin y o " +
  "es esta este mi tu me lo le").split(" "));
function buscarApartadosAyuda(consulta) {
  const frase = sinAcentos(consulta).trim();
  const palabras = frase.split(/[^a-z0-9]+/)
    .filter((p) => p && !PALABRAS_VACIAS_AYUDA.has(p));
  if (!palabras.length) return null;
  return APARTADOS_AYUDA
    .map((apartado, indice) => {
      const titulo = sinAcentos(apartado.titulo);
      const bolsa = (titulo + " " + apartado.claves + " " +
        sinAcentos(NOMBRES_CAPITULO[apartado.capitulo]))
        .split(/[^a-z0-9]+/).filter(Boolean);
      /* Por palabra (o su principio: llave->llaves), nunca por letra
         suelta dentro de otra palabra: «instalar R» no es Parquet. */
      const encaja = (p) => bolsa.some((w) => w === p ||
        (p.length >= 3 && w.startsWith(p)));
      if (!palabras.every(encaja)) return null;
      let puntos = indice;
      if (titulo.includes(frase)) puntos -= 100;
      if (apartado.claves.split(" ").includes(frase)) puntos -= 50;
      if (palabras.every((p) => titulo.split(/[^a-z0-9]+/)
          .some((w) => w === p || (p.length >= 3 && w.startsWith(p)))))
        puntos -= 25;
      return { apartado, puntos };
    })
    .filter(Boolean)
    .sort((a, b) => a.puntos - b.puntos)
    .map((x) => x.apartado)
    .filter(apartadoVisible);
}
let encajesAyudaActuales = [];
function pintarEncajesAyuda() {
  const consulta = $("buscar-ayuda").value;
  const texto = $("resultado-ayuda-texto");
  const zona = $("encajes-ayuda");
  zona.innerHTML = "";
  encajesAyudaActuales = [];
  if (!consulta.trim()) {
    texto.textContent = "Escribe en llano: te enseño los apartados que encajan.";
    return;
  }
  const encajes = buscarApartadosAyuda(consulta);
  if (encajes === null) {
    texto.textContent = "Escribe una palabra en llano, como «copia» o «llave».";
    return;
  }
  encajesAyudaActuales = encajes;
  if (!encajes.length) {
    texto.textContent = "Ningún apartado encaja con «" +
      consulta.trim() + "». Prueba con «copia» o «llave».";
    const boton = document.createElement("button");
    boton.type = "button";
    boton.className = "encaje-ayuda";
    boton.textContent = "Ver todo";
    boton.addEventListener("click", () => {
      $("banda-capitulos").scrollIntoView({ block: "start" });
      const primero = document.querySelector("[data-capitulo]");
      if (primero) primero.focus({ preventScroll: true });
    });
    zona.appendChild(boton);
    return;
  }
  texto.textContent = encajes.length === 1
    ? "1 apartado encaja: " + encajes[0].titulo + "."
    : encajes.length + " apartados encajan: " +
      encajes.map((a) => a.titulo).join(", ") + ".";
  for (const apartado of encajes) {
    const boton = document.createElement("button");
    boton.type = "button";
    boton.className = "encaje-ayuda";
    boton.dataset.encajeAyuda = apartado.titulo;
    const nombre = document.createElement("span");
    nombre.textContent = apartado.titulo;
    const capitulo = document.createElement("span");
    capitulo.className = "encaje-capitulo";
    capitulo.textContent = "Capítulo: " +
      NOMBRES_CAPITULO[apartado.capitulo];
    boton.append(nombre, capitulo);
    boton.addEventListener("click", () => irApartadoAyuda(apartado));
    zona.appendChild(boton);
  }
}
$("buscar-ayuda").addEventListener("input", pintarEncajesAyuda);
$("buscar-ayuda").addEventListener("keydown", (evento) => {
  if (evento.key === "Enter" && encajesAyudaActuales.length) {
    evento.preventDefault();
    irApartadoAyuda(encajesAyudaActuales[0]);
  }
});
$("ir-extras").addEventListener("click", () =>
  irApartadoAyuda(APARTADOS_AYUDA[6]));
$("ir-programar-ayuda").addEventListener("click", () =>
  mostrarEtapa("programar"));
$("hacer-copia-ahora").addEventListener("click", () => {
  /* Hacer copia ahora = descargar la copia existente, con su
     confirmacion de que no va cifrada; ninguna semantica nueva. */
  abrirDetalleEstado(modoUso === "servidor"
    ? "detalle-copia-cuenta" : "detalle-copia-local");
  const boton = $(modoUso === "servidor"
    ? "descargar-copia-cuenta" : "descargar-copia-local");
  if (boton) boton.click();
});
let temporizadorAvisoGuardadoAjustes = null;
function almacenamientoDisponible() {
  try {
    localStorage.setItem("etlmaster-prueba-almacen", "1");
    localStorage.removeItem("etlmaster-prueba-almacen");
    return true;
  } catch (error) { return false; }
}
function guardarAjustes() {
  aplicarTema(borradorAjustes.tema, true);
  aplicarDensidad(borradorAjustes.densidad, true);
  aplicarLetraGuardada(borradorAjustes.letra, true);
  Object.assign(guardadoAjustes, borradorAjustes);
  try { localStorage.setItem("etlmaster-aviso-tema", "visto"); }
  catch (error) { /* Sin guardar. */ }
  $("aviso-tema").hidden = true;
  pintarAjustes();
  const aviso = $("ajustes-guardado-aviso");
  aviso.textContent = (almacenamientoDisponible()
    ? "Guardado · " : "Aplicado para esta sesión, sin guardar · ") +
    new Date().toLocaleTimeString("es-ES",
    { timeZone: "Europe/Madrid", hour: "2-digit", minute: "2-digit" });
  aviso.hidden = false;
  clearTimeout(temporizadorAvisoGuardadoAjustes);
  temporizadorAvisoGuardadoAjustes = setTimeout(() => {
    aviso.hidden = true;
  }, 6000);
  anunciar(almacenamientoDisponible() ? "Ajustes guardados."
    : "Ajustes aplicados para esta sesión: este navegador no " +
      "deja guardarlos.");
}
function descartarAjustes() {
  borradorAjustes = { ...guardadoAjustes };
  pintarAjustes();
  anunciar("Cambios descartados.");
}
$("ajustes-guardar").addEventListener("click", guardarAjustes);
$("ajustes-descartar").addEventListener("click", descartarAjustes);
document.querySelectorAll("[data-tema-opcion]").forEach((boton) => {
  boton.addEventListener("click", () => {
    borradorAjustes.tema = boton.dataset.temaOpcion;
    pintarAjustes();
    anunciar(ajustesSucios()
      ? "Tema " + boton.dataset.temaOpcion +
        " en la previa. Guardado todavía no está."
      : "Tema " + boton.dataset.temaOpcion + ", como estaba guardado.");
  });
});
document.querySelectorAll("[data-densidad-opcion]").forEach((boton) => {
  boton.addEventListener("click", () => {
    borradorAjustes.densidad = boton.dataset.densidadOpcion;
    pintarAjustes();
    anunciar(ajustesSucios()
      ? "Densidad " + nombreDensidad(boton.dataset.densidadOpcion) +
        " en la previa. Guardado todavía no está. Los objetivos " +
        "siguen midiendo al menos 48 píxeles."
      : "Densidad " + nombreDensidad(boton.dataset.densidadOpcion) +
        ", como estaba guardada.");
  });
});
function cambiarLetra(paso) {
  const indice = ESCALAS_LETRA.indexOf(borradorAjustes.letra) + paso;
  if (indice < 0 || indice >= ESCALAS_LETRA.length) return;
  borradorAjustes.letra = ESCALAS_LETRA[indice];
  pintarAjustes();
  anunciar(ajustesSucios()
    ? "Letra " + nombreLetra(borradorAjustes.letra) +
      " en la previa. Guardada todavía no está."
    : "Letra " + nombreLetra(borradorAjustes.letra) +
      ", como estaba guardada.");
}
document.querySelectorAll("#boton-letra-menos,[data-letra-menos]")
  .forEach((boton) => boton.addEventListener("click", () => cambiarLetra(-1)));
document.querySelectorAll("#boton-letra-mas,[data-letra-mas]")
  .forEach((boton) => boton.addEventListener("click", () => cambiarLetra(1)));
$("selector-tema").addEventListener("change", (evento) => {
  borradorAjustes.tema = evento.target.value;
  pintarAjustes();
});
$("ajustes-restablecer").addEventListener("click", async (evento) => {
  const confirmado = await confirmarCapa({
    titulo: "¿Restablecer la apariencia?",
    texto: "Tema claro, letra normal y densidad cómoda. Nada más se toca.",
    aceptar: "Restablecer", neutro: true,
    cancelar: "Cancelar",
    focoRetorno: evento.currentTarget,
  });
  if (!confirmado) return;
  borradorAjustes = { tema: "claro", letra: 1, densidad: "comoda" };
  guardarAjustes();
  anunciar("✓ Apariencia restablecida.");
});
let resolverSalirAjustes = null;
let focoRetornoSalirAjustes = null;
function terminarSalirAjustes(eleccion) {
  const resolver = resolverSalirAjustes;
  resolverSalirAjustes = null;
  const dialogo = $("dialogo-salir-ajustes");
  if (dialogo.open) dialogo.close();
  const destino = focoRetornoSalirAjustes;
  focoRetornoSalirAjustes = null;
  if (destino && destino.isConnected && !destino.hidden &&
      destino !== document.body) destino.focus({ preventScroll: true });
  if (resolver) resolver(eleccion);
}
function preguntarSalirAjustes() {
  if (!ajustesSucios()) return Promise.resolve("limpio");
  if (resolverSalirAjustes) {
    return new Promise((resolver) => {
      const anterior = resolverSalirAjustes;
      resolverSalirAjustes = (eleccion) => {
        anterior(eleccion);
        resolver(eleccion);
      };
    });
  }
  return new Promise((resolver) => {
    resolverSalirAjustes = resolver;
    focoRetornoSalirAjustes = document.activeElement;
    const cambios = cambiosAjustesEnLlano();
    $("salir-ajustes-texto").textContent = "Has cambiado " +
      cambios.join(", ").replace(/, ([^,]*)$/, " y $1") +
      ". En la previa ya se ven; guardados todavía no están.";
    const dialogo = $("dialogo-salir-ajustes");
    if (!dialogo.open) dialogo.showModal();
    $("salir-ajustes-seguir").focus({ preventScroll: true });
  });
}
$("salir-ajustes-seguir").addEventListener("click",
  () => terminarSalirAjustes("seguir"));
$("salir-ajustes-guardar").addEventListener("click",
  () => terminarSalirAjustes("guardar"));
$("salir-ajustes-sin-guardar").addEventListener("click",
  () => terminarSalirAjustes("descartar"));
$("dialogo-salir-ajustes").addEventListener("cancel", (evento) => {
  evento.preventDefault();
  terminarSalirAjustes("seguir");
});
$("dialogo-salir-ajustes").addEventListener("click", (evento) => {
  if (clicFueraDeDialogo($("dialogo-salir-ajustes"), evento)) {
    terminarSalirAjustes("seguir");
  }
});
window.matchMedia("(prefers-color-scheme: dark)")
  .addEventListener("change", () => {
    if (guardadoAjustes.tema === "automatico") {
      aplicarTema("automatico", false);
    }
    pintarAjustes();
  });
window.matchMedia("(prefers-reduced-motion: reduce)")
  .addEventListener("change", () => pintarAjustes());
try {
  const sinEleccion = !localStorage.getItem("etlmaster-tema") &&
    !localStorage.getItem("etlmaster-aviso-tema");
  if (sinEleccion && equipoEnOscuro()) {
    $("aviso-tema").hidden = false;
  }
} catch (error) { /* Sin almacenamiento no se enseña el aviso. */ }
function cerrarAvisoTema(tema) {
  aplicarTema(tema, true);
  guardadoAjustes.tema = tema;
  borradorAjustes.tema = tema;
  try { localStorage.setItem("etlmaster-aviso-tema", "visto"); }
  catch (error) { /* Sin guardar. */ }
  $("aviso-tema").hidden = true;
  pintarAjustes();
}
$("aviso-tema-oscuro").addEventListener("click", () => cerrarAvisoTema("oscuro"));
$("aviso-tema-claro").addEventListener("click", () => cerrarAvisoTema("claro"));
if (document.documentElement.dataset.avisoTemaPorHora === "pendiente") {
  $("aviso-migracion-tema").hidden = false;
}
$("aviso-migracion-tema-entendido").addEventListener("click", () => {
  try { localStorage.setItem("etlmaster-aviso-tema-por-hora", "visto"); }
  catch (error) { /* Sin guardar. */ }
  delete document.documentElement.dataset.avisoTemaPorHora;
  $("aviso-migracion-tema").hidden = true;
});
pintarAjustes();
$("ajustes-ejemplo").addEventListener("click", async (evento) => {
  evento.target.disabled = true;
  try {
    const ejemplo = await apiJson("/api/proyectos/ejemplo", "POST", {});
    await abrirProyecto(ejemplo.id);
    mensajeConIrA("mensaje-ajustes-ejemplo",
      "Ejemplo creado y activo, con datos ficticios etiquetados.",
      "proyectos");
  } catch (error) { mensaje("mensaje-ajustes-ejemplo", error.message, "fallo"); }
  finally { evento.target.disabled = false; }
});

/* Ayuda ⓘ: el texto que antes era párrafo permanente, sin perderlo. */
document.querySelectorAll("[data-ayuda-texto]").forEach((boton) => {
  boton.addEventListener("click", () => {
    abrirAyudaTexto(boton.dataset.ayudaTitulo || "Ayuda",
      boton.dataset.ayudaTexto || "", "", boton, null);
  });
});
const escapar = (valor) => String(valor === null || valor === undefined ? "" : valor)
  .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
  .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
const idSeguro = (valor) => String(valor).replace(/[^A-Za-z0-9_-]/g, "_");
const sinAcentos = (texto) => String(texto).normalize("NFD")
  .replace(/[\u0300-\u036f]/g, "").toLowerCase();
const nuevoId = () => (window.crypto && crypto.randomUUID)
  ? crypto.randomUUID().replace(/-/g, "")
  : "id" + Date.now().toString(36) + Math.random().toString(36).slice(2, 12);

/* Nombre en llano para enseñar: «ventas_limpias» → «ventas limpias». */
const nombreComprensible = (nombre) =>
  String(nombre || "").replace(/_/g, " ").replace(/\s+/g, " ").trim();
function fechaLegible(iso) {
  if (!iso) return "";
  const fecha = new Date(iso);
  if (isNaN(fecha)) return String(iso);
  return fecha.toLocaleString("es-ES", { timeZone: "Europe/Madrid",
    day: "2-digit", month: "2-digit", year: "numeric",
    hour: "2-digit", minute: "2-digit" });
}
function valorCelda(valor) {
  if (valor === null || valor === undefined || valor === "") return "—";
  if (valor === true) return "sí";
  if (valor === false) return "no";
  if (typeof valor === "object") return JSON.stringify(valor);
  if (typeof valor === "number" && Number.isFinite(valor)) {
    return String(Math.round(valor * 1e10) / 1e10);
  }
  return String(valor);
}
/* Mensajes temporales: el éxito caduca solo; el fallo se
   anuncia con role=alert y se limpia al cambiar de etapa o proyecto,
   para que ningún mensaje viejo siga visible tras seguir trabajando. */
const temporizadoresMensaje = new Map();
function pintarMensaje(caja, texto, tipo) {
  if (!caja) return;
  const clave = caja.id || caja.dataset.mensajeFuente || "";
  clearTimeout(temporizadoresMensaje.get(clave));
  const iconoEstado = {exito:"✓ ", "aviso-msg":"⚠ ", fallo:"✕ "}[(tipo || "exito")] || "";
  caja.textContent = texto ? (/^[✓⚠✕⏳]/.test(texto) ? texto : iconoEstado + texto) : "";
  caja.className = "mensaje" + (texto ? " " + (tipo || "exito") : "");
  caja.setAttribute("role", tipo === "fallo" ? "alert" : "status");
  if (texto && (tipo || "exito") === "exito") {
    temporizadoresMensaje.set(clave, setTimeout(() => {
      caja.textContent = ""; caja.className = "mensaje";
    }, 10000));
  }
}
/* Mi decisión: ETLMaster no instala R
   automáticamente. Todo aviso de que falta R lleva, en el propio
   aviso, el enlace oficial de CRAN para descargar la última
   versión de R y el botón «Comprobar R». */
function esAvisoFaltaR(texto) {
  return /(?:falta R\b|R no encontrado|sin contraste: falta R|sin contraste de R|sin intervalo: falta R|en espera: falta R|sin R no hay contraste|sin R no se puede ejecutar|necesita R,)/i
    .test(String(texto || ""));
}
/* Enlace oficial según el sistema del
   servidor (lo dice el estado R); antes de comprobarlo, una
   estimación por el navegador, nunca Windows por defecto en
   Linux. */
function enlaceROficial() {
  const delServidor = document.documentElement.dataset.enlaceR;
  if (delServidor) return delServidor;
  const plataforma = String(navigator.platform || navigator.userAgent || "");
  if (/Win/i.test(plataforma)) {
    return "https://cran.r-project.org/bin/windows/base/";
  }
  if (/Mac/i.test(plataforma)) {
    return "https://cran.r-project.org/bin/macosx/";
  }
  return "https://cran.r-project.org/bin/linux/";
}
function accionesRHtml(clase) {
  return '<a class="boton ' + (clase || "secundario") + '" href="' +
    enlaceROficial() + '" target="_blank" rel="noopener">' +
    'Descargar la última versión de R desde CRAN (sitio oficial)</a>' +
    '<button type="button" class="boton ' + (clase || "secundario") +
    '" data-comprobar-r>Comprobar R</button>';
}
function avisoConAccionesRHtml(texto) {
  return '<div class="aviso-caja">⚠ ' + escapar(texto) +
    (esAvisoFaltaR(texto)
      ? '<span class="fila-botones">' + accionesRHtml() + "</span>"
      : "") + "</div>";
}
function mensajeFuente(fuenteId, texto, tipo) {
  const caja = document.querySelector(
    '[data-mensaje-fuente="' + CSS.escape(String(fuenteId)) + '"]');
  if (caja && esAvisoFaltaR(texto)) {
    pintarMensajeConAccionesR(caja, texto, tipo);
    return;
  }
  pintarMensaje(caja, texto, tipo);
}
function mensaje(id, texto, tipo) {
  const caja = $(id);
  if (caja && esAvisoFaltaR(texto)) {
    pintarMensajeConAccionesR(caja, texto, tipo);
    return;
  }
  pintarMensaje(caja, texto, tipo);
}
/* Guardado automático con aviso: cada cambio se guarda solo y un
   aviso corto de acierto lo confirma en la caja de mensajes de la
   etapa, en el flujo y sin robar el foco, además de la pastilla de
   cabecera. No pisa un aviso ni un fallo visible en esa caja: eso
   manda y la pastilla queda como confirmación. La hora va en
   Europe/Madrid, como la de la pastilla. */
function avisoGuardadoAutomatico(id) {
  const caja = $(id);
  if (!caja) return;
  if (caja.textContent &&
      (caja.classList.contains("aviso-msg") ||
       caja.classList.contains("fallo"))) return;
  mensaje(id, "Guardado automáticamente a las " +
    new Date().toLocaleTimeString("es-ES",
      { hour: "2-digit", minute: "2-digit",
        timeZone: "Europe/Madrid" }) + ".", "exito");
}
function pintarMensajeConAccionesR(caja, texto, tipo) {
  clearTimeout(temporizadoresMensaje.get(caja.id));
  caja.className = "mensaje " + (tipo || "aviso-msg");
  caja.setAttribute("role", tipo === "fallo" ? "alert" : "status");
  caja.textContent = "";
  const frase = document.createElement("span");
  frase.textContent = texto;
  const acciones = document.createElement("span");
  acciones.className = "fila-botones";
  acciones.innerHTML = accionesRHtml();
  caja.append(frase, acciones);
}
/* Mensaje que ofrece una acción sin ejecutarla: la persona se queda
   donde está y solo se mueve si pulsa el botón. No caduca como el
   éxito ordinario, porque el botón debe seguir disponible. */
function mensajeConAccion(id, texto, tipo, etiquetaBoton, accion) {
  const caja = $(id);
  if (!caja) return;
  clearTimeout(temporizadoresMensaje.get(caja.id));
  caja.className = "mensaje " + (tipo || "exito");
  caja.setAttribute("role", tipo === "fallo" ? "alert" : "status");
  caja.textContent = "";
  const frase = document.createElement("span");
  frase.textContent = (tipo || "exito") === "exito" &&
    !/^[✓⚠✕⏳]/.test(texto) ? "✓ " + texto : texto;
  const boton = document.createElement("button");
  boton.type = "button";
  boton.className = "boton secundario";
  boton.textContent = etiquetaBoton;
  boton.addEventListener("click", accion);
  caja.append(frase, boton);
}
/* Aviso con titular diferenciado y cuerpo debajo, en la misma caja
   de siempre: titular de una línea y cuerpo breve, en un solo sitio. */
function mensajeConTitular(id, titular, cuerpo, tipo) {
  const caja = $(id);
  if (!caja) return;
  clearTimeout(temporizadoresMensaje.get(caja.id));
  caja.className = "mensaje " + (tipo || "fallo");
  caja.setAttribute("role", tipo === "fallo" ? "alert" : "status");
  caja.textContent = "";
  const iconoEstado = {exito:"✓ ", "aviso-msg":"⚠ ", fallo:"✕ "}[tipo] || "";
  const titulo = document.createElement("strong");
  titulo.className = "mensaje-titular";
  titulo.textContent = iconoEstado + titular;
  const texto = document.createElement("span");
  texto.className = "mensaje-cuerpo";
  texto.textContent = cuerpo;
  caja.append(titulo, texto);
}
function limpiarMensajes() {
  document.querySelectorAll(".mensaje").forEach((caja) => {
    if (caja.textContent) pintarMensaje(caja, "", "exito");
  });
}
let csrfServidor = null;  // token CSRF de la sesión (modo servidor)
let modoServidor = false;
let modoUso = "este_equipo";  // este_equipo | red_local | servidor
let correoServidor = null;  // cuenta con la que se cargó la página
let sesionServidor = null;  // plazos que declara el servidor
let temporizadorAvisoSesion = null;
let temporizadorCierreSesion = null;
let cuentaAtrasSesion = null;
let ultimoUsoSesion = 0;
let accesoCaducadoMostrado = false;
async function api(ruta, opciones) {
  const opts = Object.assign({}, opciones || {});
  if (csrfServidor && opts.method && opts.method !== "GET") {
    opts.headers = Object.assign({}, opts.headers || {},
      { "X-CSRF-Token": csrfServidor });
  }
  let temporizador = null;
  if (opts.timeout_ms) {
    const control = new AbortController();
    opts.signal = control.signal;
    temporizador = setTimeout(() => control.abort(), opts.timeout_ms);
    delete opts.timeout_ms;
  }
  let respuesta;
  try {
    respuesta = await fetch(ruta, opts);
  } catch (error) {
    if (error && error.name === "AbortError") {
      throw new Error("La comprobación ha tardado demasiado y se ha detenido. " +
        "Inténtalo de nuevo; si sigue pasando, revisa que la aplicación " +
        "sigue en marcha en este equipo.");
    }
    throw error;
  } finally {
    if (temporizador) clearTimeout(temporizador);
  }
  if (respuesta.status === 204) return null;
  const datos = await respuesta.json().catch(() => null);
  if (!respuesta.ok) {
    // El detalle llano puede venir como «detalle» o como «detail».
    const texto = datos && (datos.detalle || datos.detail);
    const detalle = texto && typeof texto === "string" ? texto
      : "Algo ha fallado y no se ha guardado nada. Inténtalo de nuevo.";
    const error = new Error(detalle);
    error.estadoHttp = respuesta.status;
    /* Sesión caducada a mitad de trabajo: la pantalla de acceso
       aparece sobre esta misma página, sin recargar ni tirar lo
       que se estaba haciendo; al entrar con la misma cuenta se
       sigue donde se estaba. */
    if (respuesta.status === 401 && modoServidor &&
        !ruta.startsWith("/api/cuenta/login") &&
        !ruta.startsWith("/api/cuenta/registro") &&
        !ruta.startsWith("/api/servidor/estado") &&
        typeof mostrarAccesoCaducada === "function") {
      mostrarAccesoCaducada();
    }
    /* 409 con elección: el servidor pide elegir (archivo del ZIP, tabla
       SQLite, lista JSON o columnas de ancho fijo) antes de cargar. */
    if (datos && datos.eleccion) error.eleccion = datos.eleccion;
    if (datos && datos.llaves_no_borradas) {
      error.llavesNoBorradas = datos.llaves_no_borradas;
    }
    throw error;
  }
  return datos;
}
