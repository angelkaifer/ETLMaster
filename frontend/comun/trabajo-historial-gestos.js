"use strict";
function abrirHistorialGestos(nodoSenalado, focoRetorno) {
  nodoSenaladoHistorial = nodoSenalado || null;
  focoRetornoHistorialGestos = focoRetorno || document.activeElement;
  pintarHistorialGestos();
  const dialogo = $("dialogo-historial-gestos");
  if (!dialogo.open) dialogo.showModal();
  const senalada = dialogo.querySelector("li.senalado");
  if (senalada) {
    senalada.scrollIntoView({ block: "center" });
    senalada.focus({ preventScroll: true });
  } else $("historial-gestos-cerrar").focus({ preventScroll: true });
}
$("boton-historial-gestos").addEventListener("click", () =>
  abrirHistorialGestos(null, $("boton-historial-gestos")));
$("historial-gestos-cerrar").addEventListener("click", () =>
  $("dialogo-historial-gestos").close());
$("dialogo-historial-gestos").addEventListener("close", () => {
  const destino = focoRetornoHistorialGestos;
  focoRetornoHistorialGestos = null;
  nodoSenaladoHistorial = null;
  if (destino && destino.isConnected && !destino.hidden &&
      destino.getClientRects().length)
    destino.focus({ preventScroll: true });
  else $("boton-historial-gestos").focus({ preventScroll: true });
});

/* ---------- Muestra configurable ---------- */
/* Primeras N filas de cada fuente para preparar; nunca es el resultado
   completo. El tamaño elegido se recuerda entre sesiones. */
const TAMANOS_MUESTRA = [100, 500, 1000, 5000, 10000];
const ETIQUETAS_TAMANO_MUESTRA = {
  100: "primeras 100 filas", 500: "primeras 500 filas",
  1000: "primeras 1.000 filas", 5000: "primeras 5.000 filas",
  10000: "primeras 10.000 filas",
};
let tamanoMuestraActual = null;
function tamanoMuestra() {
  if (TAMANOS_MUESTRA.includes(tamanoMuestraActual))
    return tamanoMuestraActual;
  let guardado = NaN;
  try {
    guardado = Number(localStorage.getItem("etlmaster-tamano-muestra"));
  } catch (error) { /* Sin leer: vale el defecto. */ }
  tamanoMuestraActual = TAMANOS_MUESTRA.includes(guardado) ? guardado : 1000;
  return tamanoMuestraActual;
}
function iniciarSelectorMuestra() {
  const selector = $("selector-tamano-muestra");
  if (!selector) return;
  selector.value = String(tamanoMuestra());
  selector.addEventListener("change", () => {
    const tamano = Number(selector.value);
    if (!TAMANOS_MUESTRA.includes(tamano)) {
      selector.value = String(tamanoMuestra());
      return;
    }
    tamanoMuestraActual = tamano;
    try {
      localStorage.setItem("etlmaster-tamano-muestra", String(tamano));
    } catch (error) { /* Sin guardar: vale para esta sesión. */ }
    /* La muestra con el tamaño viejo ya no vale: fuera la caché de
       nodos del panel (mismo criterio que al terminar una ejecución). */
    Object.keys(estado.panelCache).forEach((clave) => {
      if (clave.startsWith("nodo:")) delete estado.panelCache[clave];
    });
    anunciar("Muestra para preparar: " + ETIQUETAS_TAMANO_MUESTRA[tamano] +
      " de cada fuente. No es el resultado completo.");
    if (estado.panelSeleccion && estado.panelSeleccion.tipo === "nodo" &&
        estado.panelSeleccion.modo === "muestra")
      cargarDatosPanel({ conservarConsulta: true });
  });
}
iniciarSelectorMuestra();

/* ---------- Motor de ejecución: ▶ Ejecutar transformación ---------- */
/* Muestra para preparar; resultado completo solo al ejecutar. La vigencia
   viene del servidor (huella encadenada): aquí solo se pinta, con icono,
   color y texto, en botón, nodos, salidas y panel. */
function reiniciarEjecucion() {
  if (estado.ejecucion && estado.ejecucion.temporizador)
    clearTimeout(estado.ejecucion.temporizador);
  estado.ejecucion = {
    datos: null, proyectoId: estado.proyectoId, token: 0, temporizador: null,
    arrancando: false, sondeando: false,
  };
}
/* Sondeo secuencial del estado: el siguiente se pide 400 ms
   después de que el anterior termina, nunca apilado. Con
   setInterval, bajo carga (500.000 filas ejecutando en la
   misma CPU) cada sondeo tardaba más que el intervalo y las
   peticiones se apilaban compitiendo con la ejecución que
   debían reflejar: la vista seguía en «Sin ejecutar todavía»
   con la ejecución ya corriendo en el servidor. */
function programarSondeoEjecucion() {
  if (!estado.ejecucion || estado.ejecucion.sondeando) return;
  estado.ejecucion.sondeando = true;
  const token = ++estado.ejecucion.token;
  const proyectoId = estado.proyectoId;
  const sondear = async () => {
    estado.ejecucion.temporizador = null;
    if (token !== estado.ejecucion.token ||
        proyectoId !== estado.proyectoId) {
      estado.ejecucion.sondeando = false;
      return;
    }
    try {
      const nuevo = await api("/api/proyectos/" +
        encodeURIComponent(proyectoId) + "/ejecucion");
      if (token !== estado.ejecucion.token ||
          proyectoId !== estado.proyectoId) {
        estado.ejecucion.sondeando = false;
        return;
      }
      aplicarEjecucion(nuevo, true);
    } catch (error) { /* el siguiente sondeo lo reintenta */ }
    const datos = estado.ejecucion.datos;
    if (token === estado.ejecucion.token &&
        proyectoId === estado.proyectoId &&
        (estado.ejecucion.arrancando ||
         (datos && datos.ejecutando))) {
      estado.ejecucion.temporizador = setTimeout(sondear, 400);
    } else {
      estado.ejecucion.sondeando = false;
    }
  };
  estado.ejecucion.temporizador = setTimeout(sondear, 400);
}
function pararSondeoEjecucion() {
  if (!estado.ejecucion) return;
  if (estado.ejecucion.temporizador)
    clearTimeout(estado.ejecucion.temporizador);
  estado.ejecucion.temporizador = null;
  estado.ejecucion.sondeando = false;
  estado.ejecucion.token += 1;
}
function etiquetaEstadoNodo(vigencia) {
  if (!vigencia) return "";
  let texto = vigencia.etiqueta || "";
  if (vigencia.filas_salida !== null && vigencia.filas_salida !== undefined &&
      vigencia.codigo !== "sin_ejecutar") {
    texto += " · entraron " + (vigencia.filas_entrada ?? "—") +
      " → salieron " + vigencia.filas_salida;
    if (vigencia.filas_error) texto += " · " + vigencia.filas_error + " en error";
  }
  if (vigencia.ejecutado_en && vigencia.codigo !== "sin_ejecutar")
    texto += " · " + fechaLegible(vigencia.ejecutado_en);
  return texto;
}
function pintarEstadosNodos() {
  const datos = estado.ejecucion && estado.ejecucion.datos;
  const vigencias = (datos && datos.nodos) || {};
  document.querySelectorAll("#lienzo .nodo").forEach((elemento) => {
    const vigencia = vigencias[elemento.dataset.nodo];
    elemento.classList.remove("estado-actual", "estado-cambios_sin_ejecutar",
      "estado-sin_ejecutar", "estado-error", "estado-ejecutando",
      "estado-parcial");
    const pie = elemento.querySelector(".estado-nodo");
    if (!vigencia) { if (pie) pie.textContent = ""; return; }
    elemento.classList.add("estado-" + vigencia.codigo);
    /* En la ficha solo icono + palabra, nunca datos; las
       cuentas quedan en la lista y en el panel de datos. */
    if (pie) pie.textContent = vigencia.etiqueta || "";
    if (elemento.dataset.etiquetaBase)
      elemento.setAttribute("aria-label", elemento.dataset.etiquetaBase +
        " Estado: " + (vigencia.etiqueta || "") + ".");
  });
  /* El texto de estado cambia la altura de la tarjeta: las flechas se
     miden después, no con la altura de antes de rellenarlo. */
  pintarConexiones();
}
/* Estado global en palabra, veraz desde la vigencia real del
   servidor: error > cambios sin ejecutar > sin ejecutar > parcial >
   al dia. Sin proyecto o sin pasos lo dice en llano. */
function pintarEstadoPastilla() {
  const zona = $("estado-pastilla");
  if (!zona) return;
  const datos = estado.ejecucion && estado.ejecucion.datos;
  const nodos = ((estado.flujo && estado.flujo.nodos) || [])
    .filter((nodo) => !nodo.padre_id);
  let texto; let clase; let corto;
  if (!estado.proyectoId) {
    texto = "○ Sin proyecto abierto"; corto = "○ Sin proyecto"; clase = "info";
  } else if (!nodos.length) {
    texto = "○ Sin pasos todavía"; corto = "○ Sin pasos"; clase = "info";
  } else if (datos && datos.ejecutando) {
    /* Corto a proposito: la fila de progreso encima dice
       «Paso N de M: nombre» entero; el estado no empuja botones. */
    /* Sin aviso rojo: ejecutando es lo normal y la barra de
       progreso ya lo representa; la pastilla va neutra. */
    texto = "◐ Ejecutando…" + (datos.pasos_total
      ? " " + (datos.paso_actual || 0) + " de " + datos.pasos_total
      : ""); corto = "◐ Ejecutando…"; clase = "info";
  } else {
    const vigencias = (datos && datos.nodos) || {};
    const codigos = nodos.map((nodo) => vigencias[nodo.id] &&
      vigencias[nodo.id].codigo).filter(Boolean);
    if (codigos.includes("error")) {
      texto = "✕ Error en la última ejecución"; corto = "✕ Error";
      clase = "error";
    } else if (codigos.includes("cambios_sin_ejecutar")) {
      texto = "⚠ Cambios sin ejecutar"; corto = "⚠ Por ejecutar";
      clase = "aviso";
    } else if (!codigos.length || codigos.includes("sin_ejecutar")) {
      const quedan = codigos.includes("actual");
      texto = quedan
        ? "○ Quedan pasos sin ejecutar" : "○ Sin ejecutar todavía";
      corto = quedan ? "○ Faltan pasos" : "○ Sin ejecutar";
      clase = "info";
    } else if (codigos.includes("parcial")) {
      texto = "◐ Parcial: revisa el aviso"; corto = "◐ Parcial";
      clase = "aviso";
    } else {
      texto = "✓ Al día"; corto = "✓ Al día"; clase = "actual";
    }
  }
  zona.textContent = texto;
  /* En el teléfono se lee la forma corta, entera y sin puntos
     suspensivos; el texto completo queda para el lector de
     pantalla y para el título. */
  zona.dataset.corto = corto;
  zona.title = texto;
  zona.className = "estado-pastilla " + clase;
}
function pintarEjecucion() {
  const datos = estado.ejecucion && estado.ejecucion.datos;
  const ejecutando = Boolean(datos && datos.ejecutando);
  const boton = $("boton-ejecutar");
  const detener = $("boton-detener");
  if (!boton) return;
  /* Aria-disabled y no disabled
     ejecutando; deshabilitar el botón enfocado («Ejecutar
     transformación») echaba el foco a BODY y, si terminaba
     rápido, nadie lo devolvía. Sin proyecto sí se deshabilita
     (no hay nada que ejecutar ni foco que conservar). */
  boton.disabled = !estado.proyectoId ||
    !((estado.flujo && estado.flujo.nodos) || []).length;
  if (ejecutando) boton.setAttribute("aria-disabled", "true");
  else boton.removeAttribute("aria-disabled");
  boton.innerHTML = ejecutando ? "◐ Ejecutando…"
    : '▶ Ejecutar<span class="texto-ejecutar-largo"> transformación</span> ' +
      '<span class="atajo-en-boton">(Ctrl+Alt+E)</span>';
  detener.hidden = !ejecutando;
  detener.disabled = !ejecutando;
  const progreso = $("progreso-ejecucion");
  progreso.hidden = !ejecutando;
  if (ejecutando) {
    const barra = $("barra-progreso-ejecucion");
    barra.max = Math.max(1, datos.pasos_total || 1);
    barra.value = datos.paso_actual || 0;
    $("texto-progreso-ejecucion").textContent =
      "Paso " + (datos.paso_actual || 0) + " de " + (datos.pasos_total || 0) +
      (datos.paso_nombre ? ": «" + datos.paso_nombre + "»" : "");
  }
  /* El chip del registro está desde el principio, en su sitio
     fijo: sin ejecutar lo dice, y tras ejecutar enseña lo
     esencial entero, con el resumen completo y el paso a
     paso en su capa. Mientras ejecuta manda la barra de
     progreso y el chip conserva el resumen anterior, sin
     mover la cabecera. */
  const registro = (datos && datos.registro) || [];
  if (!ejecutando) {
  const chipRegistro = $("registro-ejecucion");
  const resumenCompleto = registro.length || (datos && datos.error)
    ? ((datos && datos.resumen) || "Registro de la última ejecución")
    : "Sin ejecutar todavía";
  const codigosRegistro = Object.values(
    (datos && datos.nodos) || {}).map((nodo) => nodo && nodo.codigo);
  const conError = Boolean(codigosRegistro.includes("error") ||
    (datos && datos.error));
  /* El chip dice lo esencial entero, sin cortarlo con puntos
     suspensivos: qué pasó y, si salió bien, cuántas filas. El
     resumen completo va en el título y abre el registro al
     desplegarlo. En el teléfono, aún más corto. */
  const ultima = (datos && datos.ultima_ejecucion) || {};
  const filas = ultima.filas_salida;
  const textoFilas = typeof filas === "number"
    ? ": " + filas.toLocaleString("es-ES") +
      (filas === 1 ? " fila" : " filas") : "";
  let resumenChip; let cortoMovil;
  if (conError) {
    resumenChip = "✕ Mira el registro"; cortoMovil = "✕ Error";
  } else if (/con avisos|con errores/i.test(resumenCompleto)) {
    resumenChip = "⚠ Terminado con avisos"; cortoMovil = "⚠ Avisos";
  } else if (/detenida/i.test(resumenCompleto)) {
    resumenChip = "■ Ejecución detenida"; cortoMovil = "■ Detenida";
  } else if (/^✓ Ejecutado (solo|desde|hasta)\b/.test(resumenCompleto)) {
    resumenChip = "✓ Ejecutado en parte" + textoFilas;
    cortoMovil = "✓ Ejecutado";
  } else if (/^✓/.test(resumenCompleto)) {
    resumenChip = "✓ Ejecutado" + textoFilas; cortoMovil = "✓ Ejecutado";
  } else {
    resumenChip = resumenCompleto.length <= 34
      ? resumenCompleto : "Registro de la última ejecución";
    cortoMovil = "Registro";
  }
  const zonaResumen = $("resumen-ejecucion");
  zonaResumen.textContent = resumenChip;
  zonaResumen.dataset.cortoMovil = cortoMovil;
  chipRegistro.querySelector("summary").title = resumenCompleto;
  chipRegistro.dataset.estado = conError ? "error"
    : !registro.length ? "sin-registro" : "ok";
  $("lista-registro-ejecucion").innerHTML = registro.length
    ? (resumenChip !== resumenCompleto
        ? '<li class="resumen-registro">' + escapar(resumenCompleto) +
          "</li>" : "") +
      registro.map((paso) =>
        "<li>" + escapar(paso.texto || paso.nombre || "") + "</li>").join("")
    : conError
      ? '<li class="resumen-registro">' + escapar(resumenCompleto) +
        "</li>"
      : "<li>Todavía no hay registro: ejecuta la transformación y " +
        "aquí verás el paso a paso.</li>";
  }
  pintarEstadosNodos();
  pintarEstadoPastilla();
  const lienzo = $("lienzo");
  if (lienzo) lienzo.classList.toggle("ejecutando", ejecutando);
  pintarCuentasLienzo();
  if (listaPasosVisible) pintarListaPasos();
  /* El distintivo, las
     cuentas y el resumen del panel se refrescan con la vigencia
     nueva en cada pintado de ejecucion —al editar, deshacer y
     al terminar, tambien si termino antes del primer sondeo—,
     sin reseleccionar y sin tocar el cuerpo ni el foco. */
  refrescarEstadoPanel();
  pintarEstadosEtapas();
}
let focoRetornoEjecucion = null;
let focoRetornoEjecucionInfo = null; /* {nodoId} parcial pedida */
/* Quien pidio la ejecucion parcial, vivo tras repintar: en la
   lista, su boton «Ejecutar hasta aqui» (o su tarjeta), nunca el
   nodo del lienzo oculto; en el lienzo, el nodo de siempre. */
function destinoRetornoEjecucion() {
  const info = focoRetornoEjecucionInfo;
  if (info && info.nodoId && typeof listaPasosVisible !== "undefined" &&
      listaPasosVisible) {
    const botonLista = controlListaEquivalente(
      { accion: "ejecutar-hasta", id: info.nodoId });
    if (botonLista) return botonLista;
    const tarjeta = controlListaEquivalente(
      { accion: "seleccionar", id: info.nodoId });
    if (tarjeta) return tarjeta;
  }
  if (focoRetornoEjecucion &&
      document.body.contains(focoRetornoEjecucion) &&
      focoRetornoEjecucion.getClientRects().length)
    return focoRetornoEjecucion;
  if (info && info.nodoId) {
    const nodo = document.querySelector('[data-nodo="' +
      CSS.escape(String(info.nodoId)) + '"]');
    if (nodo && nodo.getClientRects().length) return nodo;
  }
  return $("boton-ejecutar");
}
function enfocarDestinoEjecucion(destino) {
  if (!destino) return;
  if (typeof listaPasosVisible !== "undefined" && listaPasosVisible &&
      $("lista-pasos-trabajo") &&
      $("lista-pasos-trabajo").contains(destino)) {
    enfocarLista(destino);
    return;
  }
  destino.focus({ preventScroll: true });
  destino.scrollIntoView({ block: "nearest", inline: "nearest",
    behavior: "instant" });
}
function aplicarEjecucion(datos, anunciarFin) {
  if (!datos) return;
  if (!estado.ejecucion) reiniciarEjecucion();
  /* Arranque en curso: el POST de ejecutar aún no ha resuelto
     y un sondeo puede leer el estado anterior («sin ejecutar»)
     de antes de que el servidor registre la ejecución. Ese
     estado viejo no pisa el «Ejecutando…» ya pintado; manda el
     primer estado en curso o el que traiga la respuesta. */
  if (estado.ejecucion.arrancando && !datos.ejecutando) return;
  const estaba = Boolean(estado.ejecucion.datos && estado.ejecucion.datos.ejecutando);
  /* Dónde está el foco se captura
     ANTES de pintar; pintarEjecucion oculta y deshabilita
     «Detener» al terminar y eso echaba el foco a BODY antes
     de poder devolverlo a «Ejecutar» o al nodo parcial. */
  const focoEnDetener = document.activeElement === $("boton-detener");
  const focoEnEjecutar = document.activeElement === $("boton-ejecutar");
  estado.ejecucion.datos = datos;
  estado.ejecucion.proyectoId = estado.proyectoId;
  pintarEjecucion();
  if (datos.ejecutando) {
    programarSondeoEjecucion();
  } else {
    pararSondeoEjecucion();
    if (estaba) {
      /* Al terminar: el panel y la salida enseñan el resultado nuevo. */
      Object.keys(estado.panelCache).forEach((clave) => {
        if (clave.startsWith("nodo:") || clave.startsWith("salida:"))
          delete estado.panelCache[clave];
      });
      if (estado.panelSeleccion &&
          (estado.panelSeleccion.tipo === "nodo" ||
           estado.panelSeleccion.tipo === "salida")) {
        estado.panelSeleccion.modo = "resultado";
        cargarDatosPanel({ conservarConsulta: true });
      }
      if (estado.etapa === "salida") cargarSalida();
      if (estado.etapa === "informes") cargarInformes();
      /* Los distintivos de Trabajo/Salida/Dashboard se
         repintan con el resultado ya guardado. */
      refrescarProyecto().catch(() => {});
      if (anunciarFin && datos.resumen) anunciar(datos.resumen);
      revisarNoEncajanTrasEjecutar();
      /* Retorno exacto y visible, nunca BODY: si el foco estaba
         en «Detener» (o cayó a BODY al ocultarlo) vuelve a
         quien pidió la ejecución —el nodo en la parcial,
         «Ejecutar transformación» en la completa—; si estaba
         en «Ejecutar» se queda ahí, ya sin aria-disabled. */
      const destino = destinoRetornoEjecucion();
      focoRetornoEjecucion = null;
      focoRetornoEjecucionInfo = null;
      if (destino && (focoEnDetener || focoEnEjecutar ||
          !document.activeElement ||
          document.activeElement === document.body)) {
        enfocarDestinoEjecucion(destino);
      }
      /* Interrupcion si rompe: solo rotura de verdad (paso en
         error o fallo al ejecutar), nunca apartadas con motivo,
         sin conectar, parcial ni Detener pedido. Sin robar foco si
         la persona ya esta en otra capa o fuera de Trabajo: ahi
         manda el resumen en llano de la pastilla. */
      const pasoRoto = (datos.registro || [])
        .find((paso) => paso.estado === "error");
      if ((pasoRoto || datos.error) && estado.etapa === "trabajo" &&
          !document.querySelector("dialog:modal")) {
        interrumpirCritico({
          titulo: "✕ La ejecución se ha interrumpido",
          roto: pasoRoto ? pasoRoto.texto
            : String(datos.error || datos.resumen || "Algo ha fallado al ejecutar."),
          noHecho: "No se ha guardado ningún resultado a medias de " +
            "ese paso ni se ha pisado su resultado anterior; la mesa " +
            "queda como estaba y el estado de la pastilla dice la " +
            "verdad. Los pasos que sí terminaron antes quedan guardados.",
          salir: "Revisa el paso señalado en la mesa, corrígelo y " +
            "vuelve a ejecutar cuando quieras. Nada se ejecuta solo.",
          volverTexto: "Volver y revisar",
          focoRetorno: destino || $("boton-ejecutar"),
        });
      }
    } else if (anunciarFin && datos.ultima_ejecucion &&
        estado.panelSeleccion &&
        (estado.panelSeleccion.tipo === "nodo" ||
         estado.panelSeleccion.tipo === "salida")) {
      /* Termino antes de que el sondeo la viera ejecutando: el
         panel ensena igualmente el resultado nuevo, sin esperar
         a reseleccionar. */
      Object.keys(estado.panelCache).forEach((clave) => {
        if (clave.startsWith("nodo:") || clave.startsWith("salida:"))
          delete estado.panelCache[clave];
      });
      estado.panelSeleccion.modo = "resultado";
      cargarDatosPanel({ conservarConsulta: true });
    }
  }
}
/* Sin alcance: ejecución completa (pastilla). Con alcance
   {tipo: "solo"|"hasta"|"desde", nodo}: parcial desde el menú del
   nodo. «Solo» es alcance real de la API (solo ese paso sobre sus
   entradas al día), nunca «hasta» disfrazado. El sondeo, Detener y
   el resumen honesto son los mismos en todos. */
async function ejecutarTransformacion(alcance) {
  if (!estado.proyectoId) return;
  const parcial = alcance &&
    ["solo", "hasta", "desde"].includes(alcance.tipo) && alcance.nodo
    ? alcance : null;
  const cuerpo = !parcial ? {}
    : parcial.tipo === "hasta" ? { hasta_nodo_id: parcial.nodo.id }
    : parcial.tipo === "solo" ? { solo_nodo_id: parcial.nodo.id }
    : { desde_nodo_id: parcial.nodo.id };
  const boton = $("boton-ejecutar");
  /* Con aria-disabled el clic en
     curso se rechaza en llano, sin reejecutar ni echar el
     foco a BODY deshabilitando el botón enfocado. */
  if (boton.getAttribute("aria-disabled") === "true") {
    anunciar("Ya se está ejecutando la transformación: espera " +
      "a que termine o pulsa «Detener».");
    return;
  }
  boton.setAttribute("aria-disabled", "true");
  boton.innerHTML = "◐ Ejecutando…";
  focoRetornoEjecucionInfo = parcial ? { nodoId: parcial.nodo.id } : null;
  focoRetornoEjecucion = parcial
    ? (typeof listaPasosVisible !== "undefined" && listaPasosVisible
        ? controlListaEquivalente(
            { accion: "ejecutar-hasta", id: parcial.nodo.id })
        : document.querySelector('[data-nodo="' + parcial.nodo.id + '"]'))
    : boton;
  /* La vista refleja la ejecución desde el clic, sin esperar a
     que el POST responda: pastilla, progreso y Detener se
     pintan ya y el sondeo arranca en paralelo. Con 500.000
     filas la respuesta puede tardar bajo carga y la vista se
     quedaba en «Sin ejecutar todavía» con la ejecución ya
     corriendo en el servidor, hasta recargar. */
  if (!estado.ejecucion) reiniciarEjecucion();
  const datosPrevios = estado.ejecucion.datos;
  const resumenArranque = parcial
    ? (parcial.tipo === "solo"
        ? "Ejecutando solo «" + parcial.nodo.nombre + "»…"
        : "Ejecutando " + parcial.tipo + " «" + parcial.nodo.nombre + "»…")
    : "Ejecutando la transformación…";
  estado.ejecucion.arrancando = true;
  aplicarEjecucion({
    ...(datosPrevios || {}), ejecutando: true, paso_actual: 0,
    pasos_total: 0, paso_nombre: "", resumen: resumenArranque,
    registro: [],
  }, false);
  anunciar(resumenArranque);
  const detenerYa = $("boton-detener");
  if (detenerYa && !detenerYa.hidden && estado.etapa === "trabajo")
    detenerYa.focus();
  try {
    const datos = await apiJson("/api/proyectos/" +
      encodeURIComponent(estado.proyectoId) + "/ejecutar", "POST", cuerpo);
    estado.ejecucion.arrancando = false;
    aplicarEjecucion(datos, true);
    const detener = $("boton-detener");
    if (detener && !detener.hidden && estado.etapa === "trabajo") detener.focus();
    else if (parcial) {
      /* Termino antes de ensenar Detener: el foco vuelve a quien
         lo pidio vivo (en la lista su boton recreado, no el nodo
         del lienzo oculto), porque su menu ya se cerro. */
      enfocarDestinoEjecucion(destinoRetornoEjecucion());
      focoRetornoEjecucion = null;
      focoRetornoEjecucionInfo = null;
    }
  } catch (error) {
    /* No arrancó: fuera el «Ejecutando…» optimista y de vuelta
       el estado real del servidor (o el anterior si ni eso
       responde), nunca una ejecución fantasma en la vista. */
    estado.ejecucion.arrancando = false;
    pararSondeoEjecucion();
    mensaje(estado.etapa === "informes" ? "mensaje-informes" : "mensaje-lienzo",
      error.message, "fallo");
    try {
      const real = await api("/api/proyectos/" +
        encodeURIComponent(estado.proyectoId) + "/ejecucion");
      aplicarEjecucion(real, false);
    } catch (sinEstado) {
      estado.ejecucion.datos = datosPrevios;
      pintarEjecucion();
    }
    if (window.PanelDashboard && estado.etapa === "informes") cargarInformes();
    /* Sin BODY también si ni siquiera arrancó: el foco vuelve
       visible a quien lo pidió. */
    const destinoError = destinoRetornoEjecucion();
    focoRetornoEjecucion = null;
    focoRetornoEjecucionInfo = null;
    if (destinoError && (!document.activeElement ||
        document.activeElement === document.body ||
        document.activeElement === $("boton-detener") ||
        parcial)) {
      enfocarDestinoEjecucion(destinoError);
    }
  }
}
async function detenerEjecucion() {
  if (!estado.proyectoId) return;
  try {
    const datos = await apiJson("/api/proyectos/" +
      encodeURIComponent(estado.proyectoId) + "/ejecucion/detener", "POST", {});
    aplicarEjecucion(datos, true);
    anunciar("Deteniendo tras el paso en curso…");
  } catch (error) { mensaje("mensaje-lienzo", error.message, "fallo"); }
}
$("boton-ejecutar").addEventListener("click", () => ejecutarTransformacion());
$("boton-detener").addEventListener("click", detenerEjecucion);

$("boton-deshacer").addEventListener("click", () => viajarHistorial(-1));
$("boton-rehacer").addEventListener("click", () => viajarHistorial(1));

/* Letra A-/A+: el mando vive en la tarjeta Letra y
   densidad de Ajustes y alimenta el borrador; al guardar,
   aplicarLetraGuardada escala la raiz rem de toda la interfaz y
   remide cabecera, conexiones del lienzo y cables del banco. */

/* Estados en llano: qué significa cada estado y qué pasa si
   no ejecutas. Sin renombrar el dominio interno. */
const EXPLICACION_ESTADO = {
  actual: "Al día: el resultado guardado corresponde a tus pasos actuales.",
  cambios_sin_ejecutar: "Cambios sin ejecutar: lo que ves en Salida e informes es " +
    "de la ejecución anterior. Pulsa «Ejecutar» para actualizarlo; si " +
    "no ejecutas, nada se rompe y tus pasos quedan guardados.",
  sin_ejecutar: "Sin ejecutar todavía: aún no hay resultado completo " +
    "(la muestra solo sirve para preparar). Pulsa «Ejecutar» cuando " +
    "quieras; si no, no pasa nada.",
  error: "Error en la última ejecución: mira el aviso del paso, " +
    "corrígelo y vuelve a ejecutar. Lo guardado de antes no se pierde.",
  ejecutando: "Ejecutando ahora mismo: espera a que termine o pulsa Detener.",
  parcial: "Parcial: no se completó para todos los valores; mira el aviso.",
  muestra: "Muestra para preparar: solo unas filas para construir, " +
    "nunca el resultado completo.",
};
function explicacionEstado(codigo) {
  return EXPLICACION_ESTADO[codigo] || "";
}
/* Cuentas reconciliadas de un paso ejecutado: entraron = usadas +
   apartadas por construcción (usadas = las que siguieron sin
   apartarse); salieron es la cifra real tras filtrar o agrupar. */
function cuentasDeVigencia(vigencia) {
  if (!vigencia || vigencia.filas_entrada === null ||
      vigencia.filas_entrada === undefined ||
      vigencia.filas_salida === null ||
      vigencia.filas_salida === undefined ||
      vigencia.codigo === "sin_ejecutar") return null;
  const apartadas = (vigencia.filas_error || 0) +
    (vigencia.descartadas || 0);
  return { entraron: vigencia.filas_entrada,
    usadas: Math.max(0, vigencia.filas_entrada - apartadas),
    apartadas, errores: vigencia.filas_error || 0,
    descartadas: vigencia.descartadas || 0,
    salieron: vigencia.filas_salida };
}
function textoCuentas(cuentas, nodo) {
  /* La fuente no aparta: llegaron filas y unas traen error. Su
     cuenta se dice así, sin atribuirle las apartadas del paso. */
  if (nodo && nodo.tipo === "fuente") {
    return "Llegaron " + numeroAgrupado(cuentas.entraron) +
      " · sin error " + numeroAgrupado(cuentas.usadas) +
      " · con error " + numeroAgrupado(cuentas.errores) +
      " · salieron " + numeroAgrupado(cuentas.salieron);
  }
  return "Entraron " + numeroAgrupado(cuentas.entraron) +
    " · usadas " + numeroAgrupado(cuentas.usadas) +
    " · apartadas " + numeroAgrupado(cuentas.apartadas) +
    " · salieron " + numeroAgrupado(cuentas.salieron);
}
/* Cuentas bajo el lienzo: solo con ejecución real que las sostenga,
   paso a paso y en orden. Un total global duplicaría apartadas (la
   misma fila puede apartarse en la fuente y en el paso que la
   rescata), así que cada paso enseña su cuenta reconciliada y
   ninguna cifra se inventa. */
function pintarCuentasLienzo() {
  const zona = $("cuentas-lienzo");
  if (!zona) return;
  const datos = estado.ejecucion && estado.ejecucion.datos;
  const vigencias = (datos && datos.nodos) || {};
  const nodos = (estado.flujo && estado.flujo.nodos) || [];
  const conexiones = (estado.flujo && estado.flujo.conexiones) || [];
  const conCuentas = ordenListaPasos(nodos, conexiones)
    .map((nodo) => ({ nodo, cuentas: cuentasDeVigencia(vigencias[nodo.id]) }))
    .filter((fila) => fila.cuentas);
  if (!conCuentas.length) {
    zona.hidden = true; zona.innerHTML = ""; return;
  }
  const codigos = nodos.map((n) => vigencias[n.id] && vigencias[n.id].codigo)
    .filter(Boolean);
  const estadoGeneral = codigos.includes("error") ? "error"
    : codigos.includes("cambios_sin_ejecutar") ? "cambios_sin_ejecutar"
    : codigos.includes("sin_ejecutar") ? "sin_ejecutar" : "actual";
  zona.innerHTML = '<p class="cifras">Cuentas de la última ejecución, ' +
    'paso a paso:</p><ul class="cuentas-pasos">' +
    conCuentas.map((fila) => "<li>«" +
      escapar(nombreNodoVisible(fila.nodo)) + "»: " +
      escapar(textoCuentas(fila.cuentas, fila.nodo)) + "</li>").join("") +
    '</ul><p class="suave">Las apartadas con error siguen visibles en ' +
    "la salida de error de su paso y las descartadas a propósito " +
    "quedan dichas en el panel con su motivo; si un paso filtra o " +
    "agrupa, salen menos sin que se pierda nada. " +
    escapar(explicacionEstado(estadoGeneral)) +
    "</p>";
  zona.hidden = false;
}

/* lista accesible: tarjetas en orden de flujo +
   detalle de conexion de la seleccionada (RECIBE DE ->
   seleccionada -> SALE A). Misma construccion que el lienzo,
   legible sin lienzo: cada pieza dice recibe de / sale a y su
   estado icono+palabra; conectar se pregunta en llano con
   nombres y nada se conecta solo; ciclo = aviso ambar.*/
let listaPasosVisible = false;
let listaDetalleId = null;
let listaPregunta = null; /* {tipo, nodoId, conexionId, origen} */
let listaPreguntaOculta = null; /* {tipo, nodoId} implicita cancelada */
let listaDetalleVisibleId = null; /* pieza que el detalle ensena */
let listaAvisoCiclo = null; /* {texto, opcionId} */
function ordenListaPasosInfo(nodos, conexiones) {
  const porId = new Map(nodos.map((n) => [n.id, n]));
  const grado = new Map(nodos.map((n) => [n.id, 0]));
  const siguientes = new Map(nodos.map((n) => [n.id, []]));
  for (const conexion of conexiones) {
    if (!porId.has(conexion.origen_id) ||
        !porId.has(conexion.destino_id)) continue;
    siguientes.get(conexion.origen_id).push(conexion.destino_id);
    grado.set(conexion.destino_id, grado.get(conexion.destino_id) + 1);
  }
  const ordenVisual = (a, b) =>
    (Number(a.y) || 0) - (Number(b.y) || 0) ||
    (Number(a.x) || 0) - (Number(b.x) || 0) ||
    String(a.nombre).localeCompare(String(b.nombre), "es");
  const listos = nodos.filter((n) => grado.get(n.id) === 0).sort(ordenVisual);
  const orden = [];
  while (listos.length) {
    const nodo = listos.shift();
    orden.push(nodo);
    for (const destinoId of siguientes.get(nodo.id)) {
      grado.set(destinoId, grado.get(destinoId) - 1);
      if (grado.get(destinoId) === 0) {
        listos.push(porId.get(destinoId)); listos.sort(ordenVisual);
      }
    }
  }
  /* Lo que Kahn no alcanza esta en un ciclo o cuelga de el: se
     senala y se lista igual, sin esconder ninguna pieza. En el
     ciclo de verdad esta quien se alcanza a si mismo siguiendo
     flechas; el resto cuelga del ciclo y se dice asi. */
  const noAlcanzados = nodos.filter((n) => !orden.includes(n));
  const enCiclo = new Set(noAlcanzados.filter((nodo) => {
    const vistos = new Set(); const pila = [...siguientes.get(nodo.id)];
    while (pila.length) {
      const actual = pila.pop();
      if (actual === nodo.id) return true;
      if (vistos.has(actual)) continue;
      vistos.add(actual);
      pila.push(...(siguientes.get(actual) || []));
    }
    return false;
  }).map((n) => n.id));
  const trasCiclo = new Set(noAlcanzados
    .filter((n) => !enCiclo.has(n.id)).map((n) => n.id));
  for (const nodo of noAlcanzados.sort(ordenVisual)) orden.push(nodo);
  return { orden, enCiclo, trasCiclo };
}
function ordenListaPasos(nodos, conexiones) {
  return ordenListaPasosInfo(nodos, conexiones).orden;
}
function conexionesLista() {
  return ((estado.flujo && estado.flujo.conexiones) || [])
    .filter((c) => !esPuertoCaja(c) && nodoDe(c.origen_id) &&
      nodoDe(c.destino_id));
}
/* Recibe/sale de una pieza para la tarjeta y para el detalle:
   al paso de dentro le llega la entrada de su caja y puede ser
   su salida, y ambas vistas lo dicen nombrando la caja. A la
   caja misma no se le suman sus puertos: fuera recibe y sale
   por las conexiones del lienzo. */
function conexionesDePiezaLista(nodo, conexiones) {
  const recibe = conexiones.filter((c) => c.destino_id === nodo.id);
  const sale = conexiones.filter((c) => c.origen_id === nodo.id);
  if (nodo.padre_id) {
    ((estado.flujo && estado.flujo.conexiones) || []).forEach((c) => {
      if (!esPuertoCaja(c)) return;
      if (c.destino_id === nodo.id) recibe.push(c);
      if (c.origen_id === nodo.id) sale.push(c);
    });
  }
  return { recibe, sale };
}
function nombrePiezaLista(nodo) {
  const generico = nombreGenericoNodo(nodo);
  const propio = nombreNodoVisible(nodo);
  return propio && propio !== generico
    ? generico + " «" + propio + "»" : generico;
}
function claseFamiliaLista(nodo) {
  if (nodo.tipo === "fuente") return "fuente";
  if (nodo.tipo === "salida") return "salida";
  const accion = nodo.tipo === "accion" ? accionDe(nodo.accion) : null;
  return accion && accion.grupo ? familiaGrupo(accion.grupo) : "";
}
function iconoLista(nodo) {
  if (nodo.tipo === "fuente") return "▦";
  if (nodo.tipo === "salida") return "→";
  if (nodo.tipo === "repetir") return "↻";
  const accion = accionDe(nodo.accion);
  return (accion && accion.icono) || "·";
}
/* Estado icono+palabra de cada tarjeta: de la vigencia real del
   servidor o, sin ella, de la conexion (espera/sin ejecutar).
   Nunca solo color y rojo solo en error. */
function estadoLista(nodo, vigencia, suelto) {
  /* La cuarentena se declara en la tarjeta, como en el lienzo:
     manda sobre el estado de ejecución, que sigue en su código. */
  if (vigencia && vigencia.cuarentena)
    return { texto: vigencia.etiqueta || "⚠ Código importado en cuarentena",
      clase: vigencia.codigo === "error" ? "error" : "aviso",
      codigo: vigencia.codigo || "" };
  const porCodigo = {
    actual: ["✓ Listo", "ok"],
    cambios_sin_ejecutar: ["⚠ Cambios sin ejecutar", "aviso"],
    sin_ejecutar: ["○ Sin ejecutar todavía", "info"],
    error: ["✕ Error", "error"],
    ejecutando: ["◐ Ejecutando", "aviso"],
    parcial: ["⚠ Parcial", "aviso"],
    muestra: ["◐ Muestra para preparar", "info"],
  };
  if (suelto && (!vigencia || vigencia.codigo === "sin_ejecutar"))
    return { texto: "◷ Espera — sin conectar", clase: "espera",
      codigo: "espera" };
  if (vigencia && porCodigo[vigencia.codigo]) {
    const [texto, clase] = porCodigo[vigencia.codigo];
    return { texto, clase, codigo: vigencia.codigo };
  }
  if (vigencia && vigencia.etiqueta)
    return { texto: vigencia.etiqueta, clase: "info",
      codigo: vigencia.codigo || "" };
  return suelto
    ? { texto: "◷ Espera — sin conectar", clase: "espera", codigo: "espera" }
    : { texto: "○ Sin ejecutar todavía", clase: "info",
        codigo: "sin_ejecutar" };
}
function chipEstadoLista(estadoPieza) {
  return '<span class="estado-lista ' + escapar(estadoPieza.clase) +
    '">' + escapar(estadoPieza.texto) + "</span>";
}
function textoRecibeLista(nodo, recibe) {
  if (nodo.tipo === "fuente") return "— es la entrada";
  if (!recibe.length) return "nadie todavía";
  return recibe.map((c) => nombrePiezaLista(nodoDe(c.origen_id)) +
    (c.salida === "error" ? " (sus filas apartadas)" : "")).join(", ");
}
function textoSaleLista(nodo, sale) {
  /* Simetrico con recibe: «nadie todavia» / «a nadie todavia». */
  if (!sale.length) return "a nadie todavía";
  return sale.map((c) => nombrePiezaLista(nodoDe(c.destino_id)) +
    (c.salida === "error" ? " (sus filas apartadas)" : "")).join(", ");
}
function seleccionLista(nodos) {
  const panel = estado.panelSeleccion;
  if (panel && panel.tipo === "nodo" && nodoDe(panel.id))
    return { nodo: nodoDe(panel.id), real: true, motivo: "seleccionada" };
  const marcada = (estado.nodosSeleccionados || [])
    .map((id) => nodoDe(id)).find(Boolean);
  if (marcada) return { nodo: marcada, real: true, motivo: "seleccionada" };
  /* Sin seleccion real, el detalle conserva la ultima pieza
     trabajada y la cabecera lo dice asi; solo sin ninguna
     trabajada ensena la primera y tambien lo dice. */
  if (listaDetalleId && nodoDe(listaDetalleId))
    return { nodo: nodoDe(listaDetalleId), real: false, motivo: "ultima" };
  return { nodo: nodos[0] || null, real: false, motivo: "primera" };
}
/* Pregunta implicita del detalle: primero de quien recibe y
   despues a quien sale, como la; la salida final no
   pregunta salir (es el final, con «salir tambien» a mano).*/
function preguntaImplicitaLista(nodo, recibe, sale) {
  if (nodo.tipo !== "fuente" && entradasDe(nodo) > 0 && !recibe.length)
    return "recibe";
  if (!sale.length && nodo.tipo !== "salida") return "sale";
  return null;
}
function opcionesConexionLista(nodo, tipo, conexionVieja) {
  const conexiones = conexionesLista();
  return ((estado.flujo && estado.flujo.nodos) || []).filter((otra) => {
    if (otra.id === nodo.id) return false;
    if ((otra.padre_id || null) !== (nodo.padre_id || null)) return false;
    if (tipo === "recibe") {
      if (conexionVieja && otra.id === conexionVieja.origen_id) return false;
      return !conexiones.some((c) => c.origen_id === otra.id &&
        c.destino_id === nodo.id &&
        (!conexionVieja || c.id !== conexionVieja.id));
    }
    if (entradasDe(otra) === 0) return false;
    /* Destino con todas sus entradas ocupadas no se ofrece:
       conectarlo solo daria un rechazo. */
    const ocupadas = conexiones.filter((c) =>
      c.destino_id === otra.id &&
      (!conexionVieja || c.id !== conexionVieja.id)).length;
    if (ocupadas >= entradasDe(otra)) return false;
    if (conexionVieja && otra.id === conexionVieja.destino_id) return false;
    return !conexiones.some((c) => c.origen_id === nodo.id &&
      c.destino_id === otra.id &&
      (!conexionVieja || c.id !== conexionVieja.id));
  });
}
function htmlPreguntaLista(nodo, tipo, conexionVieja, vigencias, sueltos) {
  const opciones = opcionesConexionLista(nodo, tipo, conexionVieja);
  const pregunta = nombrePiezaLista(nodo) +
    (tipo === "recibe" ? " recibe de:" : " sale a:");
  let html = '<div class="pregunta-conexion"><p><strong>' +
    escapar(pregunta) + "</strong></p>";
  if (!opciones.length)
    html += '<p class="suave">Ahora mismo no hay otra pieza a la que ' +
      "conectarla aquí. Añade una pieza arriba o quita antes una " +
      "conexión.</p>";
  html += opciones.map((otra) => {
    const estadoOtra = estadoLista(otra, vigencias[otra.id],
      sueltos.has(otra.id));
    return '<button type="button" class="opcion-conexion" ' +
      'data-lista-opcion="' + escapar(otra.id) + '" ' +
      'data-lista-pregunta="' + tipo + '"' +
      (conexionVieja
        ? ' data-lista-conexion="' + escapar(conexionVieja.id) + '"' : "") +
      ' aria-label="' + escapar(pregunta + " " + nombrePiezaLista(otra) +
        ". " + funcionNodo(otra) + ". " + estadoOtra.texto) + '">' +
      "<span aria-hidden=\"true\">○</span><strong>" +
      escapar(nombrePiezaLista(otra)) + '</strong><span class="suave">' +
      escapar(funcionNodo(otra)) + "</span>" +
      chipEstadoLista(estadoOtra) + "</button>";
  }).join("");
  if (conexionVieja || listaPregunta)
    html += '<button type="button" class="boton secundario" ' +
      'data-lista-accion="cancelar-pregunta">Cancelar, dejarlo como ' +
      "está</button>";
  return html + "</div>";
}
function htmlBloqueConexionLista(nodo, tipo, recibe, sale, vigencias,
    sueltos) {
  const esRecibe = tipo === "recibe";
  const lista = esRecibe ? recibe : sale;
  let html = '<div class="bloque-conexion"><p class="etiqueta-bloque">' +
    (esRecibe ? "Recibe de" : "Sale a") + "</p>";
  if (esRecibe && nodo.tipo === "fuente") {
    html += "<p><strong>— es la entrada:</strong> trae los datos en " +
      "bruto y no recibe de nadie.</p></div>";
    return html;
  }
  for (const conexion of lista) {
    const otra = nodoDe(esRecibe ? conexion.origen_id : conexion.destino_id);
    const estadoOtra = estadoLista(otra, vigencias[otra.id],
      sueltos.has(otra.id));
    /* La conexion por puerto de caja nombra la caja, como la
       tarjeta, y se cambia en «Configurar la caja»: sin
       Cambiar ni Quitar aqui. */
    const esPuerto = esPuertoCaja(conexion);
    html += '<div class="fila-conexion-detalle"><span class="quien">' +
      "<strong>" + escapar(nombrePiezaLista(otra)) + "</strong> " +
      '<span class="suave">' + escapar(funcionNodo(otra)) +
      (esPuerto
        ? (esRecibe
          ? " · dentro de la caja: la tabla que entra en la caja " +
            "llega a este paso"
          : " · dentro de la caja: el resultado de la caja sale " +
            "de este paso")
        : conexion.salida === "error"
          ? " · sus filas apartadas (salida de error)" : "") +
      "</span></span>" + chipEstadoLista(estadoOtra) +
      (esPuerto ? "</div>"
        : '<button type="button" class="boton secundario" ' +
      'data-lista-accion="cambiar-' + tipo + '" data-lista-conexion="' +
      escapar(conexion.id) + '" aria-label="Cambiar ' +
      (esRecibe ? "de quién recibe " : "a quién sale ") +
      escapar(nombrePiezaLista(nodo)) + ": ahora " +
      (esRecibe ? "recibe de " : "sale a ") +
      escapar(nombrePiezaLista(otra)) + '">Cambiar</button>' +
      '<button type="button" class="boton secundario" ' +
      'data-lista-accion="quitar-conexion" data-lista-conexion="' +
      escapar(conexion.id) + '" aria-label="Quitar la conexión ' +
      (esRecibe
        ? "de " + escapar(nombrePiezaLista(otra)) + " a " +
          escapar(nombrePiezaLista(nodo))
        : "de " + escapar(nombrePiezaLista(nodo)) + " a " +
          escapar(nombrePiezaLista(otra))) + '">Quitar</button></div>');
  }
  const preguntaAbierta = listaPregunta &&
    listaPregunta.nodoId === nodo.id && listaPregunta.tipo === tipo
    ? listaPregunta : null;
  const oculta = Boolean(listaPreguntaOculta &&
    listaPreguntaOculta.nodoId === nodo.id &&
    listaPreguntaOculta.tipo === tipo);
  const implicita = !preguntaAbierta && !oculta &&
    preguntaImplicitaLista(nodo, recibe, sale) === tipo;
  if (preguntaAbierta) {
    const vieja = preguntaAbierta.conexionId
      ? conexionesLista().find((c) => c.id === preguntaAbierta.conexionId)
      : null;
    html += htmlPreguntaLista(nodo, tipo, vieja, vigencias, sueltos);
  } else if (implicita) {
    html += htmlPreguntaLista(nodo, tipo, null, vigencias, sueltos);
  } else if (!lista.length) {
    html += "<p><strong>" +
      (esRecibe ? "Nadie todavía." : "A nadie todavía.") +
      "</strong>" + (!esRecibe && nodo.tipo === "salida"
        ? " Es la salida: el resultado termina aquí salvo que la " +
          "conectes a otra pieza." : "") + "</p>";
  }
  /* Gesto de anadir tambien con cero conexiones cuando el texto
     lo promete: la Salida sin saliente puede salir a otra pieza
     como en el lienzo (el modelo no restringe el origen de una
     conexion) y la pregunta implicita cancelada con Escape se
     puede reabrir. Sin gesto, el «salvo que la conectes» mentia. */
  if (!preguntaAbierta && !implicita &&
      (lista.length || oculta ||
       (!esRecibe && nodo.tipo === "salida"))) {
    /* Con conexion por puerto de caja, «tambien» solo si de
       verdad hay otra pieza de dentro a la que conectar: si no,
       el boton abriria una pregunta sin ninguna opcion. */
    const puedeMas = (esRecibe
      ? lista.length < entradasDe(nodo) : true) &&
      (!lista.some((c) => esPuertoCaja(c)) ||
        opcionesConexionLista(nodo, tipo, null).length > 0);
    if (puedeMas)
      html += '<button type="button" class="boton secundario" ' +
        'data-lista-accion="anadir-' + tipo + '">' +
        (esRecibe
          ? (lista.length ? "＋ Recibir también de…" : "＋ Recibir de…")
          : "＋ Salir también a…") +
        "</button>";
  }
  return html + "</div>";
}
function pintarListaPasos() {
  const seccion = $("lista-pasos-trabajo");
  if (!seccion) return;
  /* En movil el detalle vive tras la tarjeta seleccionada;
     antes de repintar las filas vuelve a su rejilla para que
     vaciar la lista no lo destruya. */
  const detallePrevio = $("detalle-conexion-lista");
  const rejillaPrevia = seccion.querySelector(".rejilla-lista-detalle");
  if (detallePrevio && rejillaPrevia &&
      detallePrevio.parentElement !== rejillaPrevia)
    rejillaPrevia.appendChild(detallePrevio);
  /* Repintar recrea tarjetas y detalle: se guarda quien tenia el
     foco dentro de la lista (y quien abrio el panel) por su
     identidad, para devolverlo al control equivalente vivo y
     que nunca caiga a BODY (ejecucion que llega, Escape que
     quita la seleccion, sondeo de ejecucion). */
  const focoPrevio = descriptorFocoLista(document.activeElement, true);
  const origenPanelPrevio = descriptorFocoLista(estado.panelFocoOrigen);
  const nodos = (estado.flujo && estado.flujo.nodos) || [];
  const conexiones = conexionesLista();
  const vigencias = (estado.ejecucion && estado.ejecucion.datos &&
    estado.ejecucion.datos.nodos) || {};
  const { orden, enCiclo, trasCiclo } =
    ordenListaPasosInfo(nodos, conexiones);
  const conConexion = new Set();
  conexiones.forEach((c) => {
    conConexion.add(c.origen_id); conConexion.add(c.destino_id);
  });
  /* El paso de dentro conectado por los puertos de su caja
     (le llega una entrada o es la salida de la caja) esta
     conectado de verdad: no espera. La caja si sigue esperando
     si fuera no tiene ninguna conexion. */
  ((estado.flujo && estado.flujo.conexiones) || []).forEach((c) => {
    if (!esPuertoCaja(c)) return;
    const deDentro = c.salida === "salida_caja" ? c.origen_id : c.destino_id;
    const paso = nodoDe(deDentro);
    if (paso && paso.padre_id) conConexion.add(deDentro);
  });
  const sueltos = new Set(nodos.filter((n) => !conConexion.has(n.id))
    .map((n) => n.id));
  /* Flujo primero, ciclo senalado despues y sueltas al final
     bajo «Sin conectar todavia»: ninguna pieza se esconde. */
  const enFlujo = orden.filter((n) => !sueltos.has(n.id) &&
    !enCiclo.has(n.id) && !trasCiclo.has(n.id));
  const delCiclo = orden.filter((n) => enCiclo.has(n.id) ||
    trasCiclo.has(n.id));
  const esperando = orden.filter((n) => sueltos.has(n.id));
  const visibles = [...enFlujo, ...delCiclo, ...esperando];
  const seleccion = seleccionLista(visibles);
  const detalle = seleccion.nodo;
  listaDetalleVisibleId = detalle ? detalle.id : null;
  /* La primera por defecto no se guarda como trabajada: si se
     guardara, al repintar pasaria a «ultima» sin haberla tocado. */
  if (detalle && seleccion.motivo !== "primera")
    listaDetalleId = detalle.id;
  else if (seleccion.motivo === "primera") listaDetalleId = null;
  $("lista-pasos-vacia").hidden = visibles.length > 0;
  $("cuentas-equivalencia-lista").textContent = visibles.length
    ? "Misma construcción que el lienzo: " +
      plural(visibles.length, "pieza", "piezas") + " · " +
      plural(conexiones.length, "conexión", "conexiones") + " · " +
      esperando.length + " esperando"
    : "";
  const avisoCiclo = $("aviso-ciclo-lista");
  if (delCiclo.length) {
    const delCicloPropio = delCiclo.filter((n) => enCiclo.has(n.id));
    avisoCiclo.innerHTML = "<p><strong>⚠ Aviso: hay un ciclo en tu " +
      "construcción.</strong> " +
      escapar(delCicloPropio.map((n) => "«" + nombrePiezaLista(n) + "»")
        .join(", ")) +
      (delCicloPropio.length === 1 ? " se recibe" : " se reciben") +
      " en círculo: los datos darían vueltas y nunca llegarían a la " +
      "salida." + (trasCiclo.size
        ? " Las piezas que cuelgan del ciclo tampoco pueden " +
          "terminar hasta quitarlo." : "") +
      " Quita una de esas conexiones en el detalle y el " +
      "flujo volverá a leerse de la entrada a la salida.</p>";
    avisoCiclo.hidden = false;
  } else {
    avisoCiclo.hidden = true; avisoCiclo.innerHTML = "";
  }
  const tarjeta = (nodo, indice) => {
    const { recibe, sale } = conexionesDePiezaLista(nodo, conexiones);
    const estadoPieza = estadoLista(nodo, vigencias[nodo.id],
      sueltos.has(nodo.id));
    const esDetalle = detalle && detalle.id === nodo.id;
    const seleccionada = esDetalle && seleccion.real;
    const generico = nombreGenericoNodo(nodo);
    const propio = nombreNodoVisible(nodo);
    const padre = nodo.padre_id ? nodoDe(nodo.padre_id) : null;
    const etiqueta = "Tarjeta " + (indice + 1) + " de " +
      visibles.length + ". " + nombrePiezaLista(nodo) + ". " +
      funcionNodo(nodo) + ". " + estadoPieza.texto + ". Recibe de " +
      textoRecibeLista(nodo, recibe) + ". Sale " +
      (sale.length ? "a " + textoSaleLista(nodo, sale)
        : "a nadie todavía") + "." +
      (padre ? " Dentro de la caja «" + nombreNodoVisible(padre) +
        "»." : "") +
      (enCiclo.has(nodo.id) ? " Está en un ciclo."
        : trasCiclo.has(nodo.id) ? " Cuelga de un ciclo." : "") +
      (seleccionada ? " Seleccionada." +
        (esMovilG82() ? " Toca de nuevo para ver sus datos." : "")
        : "");
    return '<li class="fila-tarjeta-lista"><button type="button" class="tarjeta-lista ' +
      escapar(nodo.tipo) + " " + escapar(claseFamiliaLista(nodo)) +
      (seleccionada ? " seleccionada" : "") +
      '" data-lista-accion="seleccionar" data-lista-id="' +
      escapar(nodo.id) + '"' +
      (seleccionada ? ' aria-current="true"' : "") +
      ' aria-label="' + escapar(etiqueta) + '">' +
      '<span class="numero-flujo" aria-hidden="true">' +
      (indice + 1) + '</span><span class="disco-lista" aria-hidden="true">' +
      iconoTrazoMedio(iconoLista(nodo)) + "</span>" +
      '<span class="textos-tarjeta-lista">' +
      '<span class="nombre-tarjeta-lista">' + escapar(generico) +
      "</span>" +
      (propio && propio !== generico
        ? '<span class="nombre-propio-lista">«' + escapar(propio) +
          "»</span>" : "") +
      '<span class="funcion-lista">' + escapar(funcionNodo(nodo)) +
      (padre ? " · dentro de la caja" : "") + "</span>" +
      '<span class="conexion-lista"><strong>Recibe de:</strong> ' +
      escapar(textoRecibeLista(nodo, recibe)) + "</span>" +
      '<span class="conexion-lista"><strong>Sale a:</strong> ' +
      escapar(textoSaleLista(nodo, sale)) + "</span></span>" +
      '<span class="marcas-tarjeta-lista">' +
      chipEstadoLista(estadoPieza) +
      (seleccionada
        ? '<span class="marca-seleccionada">Seleccionada' +
          '<span class="texto-movil"> · toca para ver datos</span></span>'
        : "") +
      "</span></button>" +
      '<button type="button" class="tres-puntos-lista" ' +
      'data-lista-menu="' + escapar(nodo.id) + '" aria-haspopup="menu" ' +
      'aria-label="Acciones de ' + escapar(nombrePiezaLista(nodo)) +
      '">⋮</button>' +
      (seleccionada
        ? '<span class="acciones-tarjeta-movil">' +
          '<button type="button" class="boton secundario" ' +
          'data-accion-tarjeta="ver-datos" data-lista-id="' +
          escapar(nodo.id) + '">Ver datos</button>' +
          (nodo.tipo !== "fuente"
            ? '<button type="button" class="boton secundario" ' +
              'data-accion-tarjeta="editar" data-lista-id="' +
              escapar(nodo.id) + '">Editar paso</button>' : "") +
          '<button type="button" class="boton secundario" ' +
          'data-accion-tarjeta="conexion" data-lista-id="' +
          escapar(nodo.id) + '">Conexión</button></span>'
        : "") + "</li>";
  };
  let indice = 0;
  let htmlTarjetas = enFlujo.map((n) => tarjeta(n, indice++)).join("");
  if (delCiclo.length)
    htmlTarjetas += '<li class="separador-lista">En un ciclo — ' +
      "revisa estas conexiones:</li>" +
      delCiclo.map((n) => tarjeta(n, indice++)).join("");
  if (esperando.length)
    htmlTarjetas += '<li class="separador-lista">Sin conectar ' +
      "todavía — espera al final:</li>" +
      esperando.map((n) => tarjeta(n, indice++)).join("");
  $("filas-lista-pasos").innerHTML = htmlTarjetas;
  /* Detalle de conexion de la seleccionada. */
  const zonaDetalle = $("detalle-conexion-lista");
  if (!detalle) {
    zonaDetalle.innerHTML = '<h3 id="titulo-detalle-conexion">Detalle ' +
      'de conexión</h3><p class="suave">Cuando haya piezas, aquí se ' +
      "verá de quién recibe y a quién sale la seleccionada.</p>";
  } else {
    const { recibe, sale } = conexionesDePiezaLista(detalle, conexiones);
    const hayPuerto = recibe.concat(sale)
      .some((c) => esPuertoCaja(c));
    const hayNormal = recibe.concat(sale)
      .some((c) => !esPuertoCaja(c));
    const notaDetalle = (hayNormal || !hayPuerto
        ? "Cambiar pregunta en llano, con nombres. " : "") +
      (hayPuerto
        ? "La conexión con la caja se cambia en «Configurar la " +
          "caja». " : "") +
      "Nada se conecta solo y el estado se dice en cada tarjeta.";
    const estadoPieza = estadoLista(detalle, vigencias[detalle.id],
      sueltos.has(detalle.id));
    const posicion = visibles.indexOf(detalle) + 1;
    const generico = nombreGenericoNodo(detalle);
    const propio = nombreNodoVisible(detalle);
    const cuentas = cuentasDeVigencia(vigencias[detalle.id]);
    zonaDetalle.innerHTML =
      '<h3 id="titulo-detalle-conexion">Detalle de conexión</h3>' +
      '<p class="suave">' + (seleccion.real
        ? "La seleccionada, y de quién recibe y a quién sale."
        : seleccion.motivo === "ultima"
          ? "Ninguna pieza está seleccionada todavía: se enseña la " +
            "última pieza trabajada, «" +
            escapar(nombrePiezaLista(detalle)) + "» (" + posicion +
            " de " + visibles.length + "), sin seleccionarla. " +
            "Toca una tarjeta para seleccionarla."
          : "Ninguna pieza está seleccionada todavía: se enseña la " +
            "primera del flujo. Toca una tarjeta para seleccionarla.") +
      "</p>" +
      (listaAvisoCiclo
        ? '<div class="aviso-ciclo-lista" role="alert"><p><strong>⚠ ' +
          escapar(listaAvisoCiclo.texto) + "</strong></p>" +
          '<button type="button" class="boton secundario" ' +
          'data-lista-accion="entendido-ciclo">Entendido</button></div>'
        : "") +
      htmlBloqueConexionLista(detalle, "recibe", recibe, sale,
        vigencias, sueltos) +
      '<div class="flecha-detalle" aria-hidden="true">↓</div>' +
      '<div class="protagonista-lista ' + escapar(detalle.tipo) + " " +
      escapar(claseFamiliaLista(detalle)) + '">' +
      '<span class="disco-lista" aria-hidden="true">' +
      iconoTrazoMedio(iconoLista(detalle)) + "</span>" +
      '<span class="textos-tarjeta-lista">' +
      '<span class="nombre-tarjeta-lista">' + escapar(generico) +
      "</span>" +
      (propio && propio !== generico
        ? '<span class="nombre-propio-lista">«' + escapar(propio) +
          "»</span>" : "") +
      '<span class="funcion-lista">' + escapar(funcionNodo(detalle)) +
      (detalle.padre_id ? " · dentro de la caja" : "") +
      "</span></span>" +
      '<span class="marcas-tarjeta-lista">' +
      chipEstadoLista(estadoPieza) +
      (seleccion.real
        ? '<span class="marca-seleccionada">Seleccionada · ' +
          posicion + " de " + visibles.length + "</span>"
        : seleccion.motivo === "ultima"
          ? '<span class="marca-seleccionada">Última trabajada · ' +
            posicion + " de " + visibles.length + "</span>"
          : '<span class="marca-seleccionada">' + posicion + " de " +
            visibles.length + "</span>") +
      "</span></div>" +
      '<div class="flecha-detalle" aria-hidden="true">↓</div>' +
      htmlBloqueConexionLista(detalle, "sale", recibe, sale,
        vigencias, sueltos) +
      '<p class="suave">' + escapar(notaDetalle) + "</p>" +
      (cuentas
        ? '<p class="cuentas-detalle-lista"><strong>' +
          escapar(textoCuentas(cuentas, detalle)) + "</strong></p>"
        : "") +
      (vigencias[detalle.id] &&
          explicacionEstado(vigencias[detalle.id].codigo)
        ? '<p class="suave">' +
          escapar(explicacionEstado(vigencias[detalle.id].codigo)) +
          "</p>" : "") +
      '<div class="acciones-detalle-lista">' +
      '<button type="button" class="boton secundario" ' +
      'data-lista-accion="ver-datos" data-lista-id="' +
      escapar(detalle.id) + '">Seleccionar y ver datos</button>' +
      (detalle.tipo !== "fuente"
        ? '<button type="button" class="boton secundario" ' +
          'data-lista-accion="editar" data-lista-id="' +
          escapar(detalle.id) + '">Editar paso</button>' : "") +
      '<button type="button" class="boton secundario" ' +
      'data-lista-accion="ejecutar-hasta" data-lista-id="' +
      escapar(detalle.id) + '">▶ Ejecutar hasta aquí</button></div>';
  }
  enlazarListaPasos(detalle);
  ubicarDetalleListaG82(detalle);
  if (origenPanelPrevio) {
    const equivalente = controlListaEquivalente(origenPanelPrevio);
    if (equivalente) estado.panelFocoOrigen = equivalente;
  }
  if (focoPrevio && (!document.activeElement ||
      document.activeElement === document.body)) {
    const equivalente = controlListaEquivalente(focoPrevio);
    if (equivalente) enfocarLista(equivalente);
    else if (detalle) enfocarTarjetaLista(detalle.id);
  }
}
