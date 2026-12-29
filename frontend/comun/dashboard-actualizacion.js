"use strict";
async function lanzarActualizacion(cuerpo) {
  const proyectoId = estado.proyectoId;
  const token = (actualizacionEnCurso
    ? actualizacionEnCurso.token + 1 : 1) + Date.now();
  actualizacionEnCurso = {
    proyectoId, salidaId: cuerpo.salida_id, token, estado: null,
    temporizador: null, ultimoResumen: "",
  };
  pintarContexto();
  pintarBotonEjecutar();
  anunciar(cuerpo.solo_recalcular
    ? "Recalculando con lo ya cargado, sin traer datos nuevos…"
    : "Trayendo datos nuevos de las fuentes conectadas de esta " +
      "salida…");
  try {
    const estadoNuevo = await apiJson(
      "/api/proyectos/" + encodeURIComponent(proyectoId) +
      "/dashboard/actualizar-ahora", "POST", cuerpo);
    if (!actualizacionEnCurso ||
        actualizacionEnCurso.token !== token) return;
    aplicarEstadoActualizacion(estadoNuevo);
    if (actualizacionEnCurso &&
        actualizacionEnCurso.token === token) {
      actualizacionEnCurso.temporizador = setInterval(async () => {
        if (!actualizacionEnCurso ||
            actualizacionEnCurso.token !== token ||
            estado.proyectoId !== proyectoId) return;
        try {
          const nuevo = await api(
            "/api/proyectos/" + encodeURIComponent(proyectoId) +
            "/dashboard/actualizar-ahora");
          if (actualizacionEnCurso &&
              actualizacionEnCurso.token === token) {
            aplicarEstadoActualizacion(nuevo);
          }
        } catch (error) { /* el siguiente tick lo reintenta */ }
      }, 400);
    }
  } catch (error) {
    if (actualizacionEnCurso &&
        actualizacionEnCurso.token === token) {
      actualizacionEnCurso = null;
    }
    pintarContexto();
    pintarBotonEjecutar();
    mensaje("mensaje-informes",
      (error && error.message) ||
      "No se ha podido actualizar. No se ha cambiado nada.",
      "fallo");
    anunciar("No se ha podido actualizar: " +
      ((error && error.message) || "error desconocido"));
  }
}
function aplicarEstadoActualizacion(estadoNuevo) {
  if (!actualizacionEnCurso || !estadoNuevo) return;
  actualizacionEnCurso.estado = estadoNuevo;
  if (estadoNuevo.actualizando) {
    pintarContexto();
    if (estadoNuevo.resumen &&
        estadoNuevo.resumen !== actualizacionEnCurso.ultimoResumen) {
      actualizacionEnCurso.ultimoResumen = estadoNuevo.resumen;
      anunciar(estadoNuevo.resumen);
    }
    return;
  }
  const enCurso = actualizacionEnCurso;
  if (enCurso.temporizador) clearInterval(enCurso.temporizador);
  actualizacionEnCurso = null;
  terminarActualizacion(estadoNuevo, enCurso.proyectoId);
}
function descriptorFocoActual() {
  const activo = document.activeElement;
  if (!activo || activo === document.body) return null;
  if (activo.hasAttribute && activo.hasAttribute("data-actualizar-ahora")) {
    return "[data-actualizar-ahora]";
  }
  if (activo.hasAttribute &&
      activo.hasAttribute("data-detener-actualizacion")) {
    return "[data-actualizar-ahora]";
  }
  if (activo.id) return "#" + CSS.escape(activo.id);
  const tarjeta = activo.closest
    ? activo.closest("[data-pieza]") : null;
  if (tarjeta) {
    const etiqueta = activo.getAttribute &&
      activo.getAttribute("aria-label");
    return { pieza: tarjeta.dataset.pieza, etiqueta,
      texto: (activo.textContent || "").trim().slice(0, 60) };
  }
  return null;
}
/* Nombre distinto de restaurarFoco(zona, capturado) de:
   con el mismo nombre, esta declaración sombreaba aquella por
   hoisting y la devolución del foco al repintar no funcionaba. */
function restaurarFocoActualizacion(descriptor) {
  if (!descriptor) return;
  if (document.activeElement &&
      document.activeElement !== document.body) return;
  let destino = null;
  if (typeof descriptor === "string") {
    destino = document.querySelector(descriptor);
  } else {
    const tarjeta = document.querySelector(
      '[data-pieza="' + CSS.escape(descriptor.pieza) + '"]');
    if (tarjeta) {
      const candidatos = tarjeta.querySelectorAll(
        "button, select, input, [tabindex]");
      destino = [...candidatos].find((c) =>
        (descriptor.etiqueta &&
          c.getAttribute("aria-label") === descriptor.etiqueta) ||
        (descriptor.texto &&
          (c.textContent || "").trim().slice(0, 60) ===
            descriptor.texto)) || tarjeta;
    }
  }
  if (destino && typeof destino.focus === "function") {
    destino.focus({ preventScroll: true });
  }
}
async function terminarActualizacion(estadoFinal, proyectoId) {
  /* Intacto: filtros, cruce, comparación, detalle y foco
     quedan como estaban; una sesión de edición sin guardar no se
     pisa ni se guarda en silencio. cargarInformes limpia el
     mensaje, así que el resumen se pinta después. */
  const foco = descriptorFocoActual();
  const panelId = PD.panel ? PD.panel.id : null;
  const editando = PD.editando;
  const filtrosAntes = PD.panel
    ? JSON.parse(JSON.stringify(definicion().filtros || [])) : null;
  const interaccionAntes = PD.panel && definicion().arranque
    ? JSON.parse(JSON.stringify(
        definicion().arranque.interaccion || null)) : null;
  if (estado.proyectoId === proyectoId &&
      estado.etapa === "informes" &&
      typeof cargarInformes === "function") {
    try { await cargarInformes(); } catch (error) { /* el resumen manda */ }
  }
  if (estado.proyectoId === proyectoId && PD.panel &&
      PD.panel.id === panelId) {
    let restaurar = false;
    if (!editando && !PD.editando) {
      if (JSON.stringify(definicion().filtros || []) !==
          JSON.stringify(filtrosAntes)) {
        definicion().filtros = filtrosAntes;
        restaurar = true;
      }
      const interaccionAhora = definicion().arranque
        ? definicion().arranque.interaccion || null : null;
      if (JSON.stringify(interaccionAhora) !==
          JSON.stringify(interaccionAntes)) {
        definicion().arranque = definicion().arranque || {};
        if (interaccionAntes) {
          definicion().arranque.interaccion = interaccionAntes;
        } else {
          delete definicion().arranque.interaccion;
        }
        restaurar = true;
      }
    }
    if (restaurar) pintarTodo();
    if (editando && PD.editando && estadoFinal.ejecutado) {
      /* En sesión de edición el panel local no se sustituye:
         las cifras se recalculan en sitio con el dato nuevo. */
      await recalcularAfectadas(
        piezas().map((pieza) => pieza.id),
        "Actualizar ahora");
    } else if (restaurar && estadoFinal.ejecutado) {
      await recalcularAfectadas(
        piezas().map((pieza) => pieza.id),
        "Actualizar ahora");
    }
  }
  pintarContexto();
  pintarBotonEjecutar();
  /* Paneles abiertos repintan la verdad nueva: el
     historial con el contexto ya refrescado y el detalle
     pidiendo sus filas ahora, con filtro/buscador/orden como
     estaban. Solo mismo proyecto y panel: otro sujeto no se
     repinta en silencio. En éxito, fallo con cargas que sí
     llegaron, detenida y solo-recalcular por igual: la verdad
     es la que haya ahora, sin fingir la que no llegó. */
  let historialRepintado = false;
  let detalleRepintado = null;
  if (estado.proyectoId === proyectoId && PD.panel &&
      PD.panel.id === panelId) {
    historialRepintado = repintarHistorialFuentesAbierto();
    if (historialRepintado) enlazarHistoricoFotos();
    detalleRepintado = await repintarDetalleCifraAbierto();
  }
  pintarResumenActualizacion(estadoFinal);
  restaurarFocoActualizacion(foco);
  anunciar(estadoFinal.resumen +
    " El detalle por fuente está en el aviso de la cabecera." +
    (historialRepintado
      ? " El historial de fuentes abierto se ha repintado con " +
        "la verdad nueva." : "") +
    (detalleRepintado && detalleRepintado.texto
      ? " El detalle abierto se ha repintado: " +
        detalleRepintado.texto
      : detalleRepintado && detalleRepintado.error
        ? " El detalle abierto no se ha podido repintar: " +
          detalleRepintado.error
        : ""));
}
function pintarResumenActualizacion(estadoFinal) {
  const caja = $("mensaje-informes");
  if (!caja) return;
  if (typeof temporizadoresMensaje !== "undefined") {
    clearTimeout(temporizadoresMensaje.get("mensaje-informes"));
  }
  const hayFallo = (estadoFinal.fuentes || []).some((f) =>
    f.estado === "fallo");
  const hayAviso = estadoFinal.detenida ||
    (estadoFinal.fuentes || []).some((f) =>
      ["sin_tocar", "detenida", "archivo", "foto", "declarada"]
        .includes(f.estado));
  caja.className = "mensaje " +
    (hayFallo ? "fallo" : hayAviso ? "aviso-msg" : "exito");
  caja.setAttribute("role", hayFallo ? "alert" : "status");
  const lineas = (estadoFinal.fuentes || [])
    .filter((f) => f.texto)
    .map((f) => "<li>" + escapar(f.texto) + "</li>").join("");
  caja.innerHTML = "<strong>" + escapar(estadoFinal.resumen) +
    "</strong>" + (lineas
      ? '<ul class="resumen-actualizacion">' + lineas + "</ul>"
      : "") +
    '<span class="fila-botones">' +
    (estadoFinal.hay_archivos
      ? '<button type="button" class="boton secundario" ' +
        'data-actualizar-ir-llegada>Ir a «2 · Llegada de ' +
        "datos»</button>" : "") +
    '<button type="button" class="boton secundario" ' +
    'data-actualizar-cerrar-aviso>Cerrar aviso</button></span>';
  const irLlegada = caja.querySelector("[data-actualizar-ir-llegada]");
  if (irLlegada) irLlegada.addEventListener("click", () => {
    if (typeof mostrarEtapa === "function") mostrarEtapa("llegada");
  });
  const cerrar = caja.querySelector("[data-actualizar-cerrar-aviso]");
  if (cerrar) cerrar.addEventListener("click", () => {
    caja.innerHTML = "";
    caja.className = "mensaje";
    const boton = document.querySelector("[data-actualizar-ahora]");
    if (boton) boton.focus({ preventScroll: true });
  });
}
async function detenerActualizacion() {
  if (!actualizacionEnCurso) return;
  const proyectoId = actualizacionEnCurso.proyectoId;
  try {
    const estadoNuevo = await apiJson(
      "/api/proyectos/" + encodeURIComponent(proyectoId) +
      "/dashboard/actualizar-ahora/detener", "POST", {});
    aplicarEstadoActualizacion(estadoNuevo);
    /* El anuncio es el resumen del servidor, honesto por fase:
       trayendo habla de la fuente en curso y ya recalculando
       habla de cortar entre pasos, nunca de una fuente que ya
       no está llegando. */
    anunciar((estadoNuevo && estadoNuevo.resumen) ||
      "Deteniendo la actualización.");
  } catch (error) {
    anunciar("No se ha podido pedir la detención: " +
      ((error && error.message) || "error desconocido"));
  }
}
async function reanudarActualizacionSiEnCurso() {
  /* Recargar la página o volver a Dashboard con una actualización
     en marcha: se reengancha el sondeo, no se lanza otra. */
  if (actualizacionEnCurso || !estado.proyectoId) return;
  const proyectoId = estado.proyectoId;
  try {
    const estadoNuevo = await api(
      "/api/proyectos/" + encodeURIComponent(proyectoId) +
      "/dashboard/actualizar-ahora");
    if (!estadoNuevo || !estadoNuevo.actualizando ||
        actualizacionEnCurso || estado.proyectoId !== proyectoId) {
      return;
    }
    actualizacionEnCurso = {
      proyectoId, salidaId: null, token: Date.now(),
      estado: estadoNuevo, temporizador: null, ultimoResumen: "",
    };
    const token = actualizacionEnCurso.token;
    aplicarEstadoActualizacion(estadoNuevo);
    if (actualizacionEnCurso &&
        actualizacionEnCurso.token === token) {
      actualizacionEnCurso.temporizador = setInterval(async () => {
        if (!actualizacionEnCurso ||
            actualizacionEnCurso.token !== token ||
            estado.proyectoId !== proyectoId) return;
        try {
          const nuevo = await api(
            "/api/proyectos/" + encodeURIComponent(proyectoId) +
            "/dashboard/actualizar-ahora");
          if (actualizacionEnCurso &&
              actualizacionEnCurso.token === token) {
            aplicarEstadoActualizacion(nuevo);
          }
        } catch (error) { /* el siguiente tick lo reintenta */ }
      }, 400);
    }
  } catch (error) { /* sin actualización que reanudar */ }
}

function limitesPanel() {
  /* Los números vienen del servidor (una sola fuente de
     verdad con Ayuda y archivo); el respaldo solo cubre un
     payload viejo sin declaración. */
  const limites = (estado.dashboard && estado.dashboard.arranque &&
    estado.dashboard.arranque.limites) ||
    (estado.esqueletoLimite && estado.esqueletoLimite.limites);
  return limites || { filas_prometidas: 200000, filas_muestra: 1000,
    filas_seguir_seguro: 500000, piezas_por_panel: 60,
    paneles_por_proyecto: 20 };
}
function salidaLimiteActual() {
  const interaccion = (definicion().arranque || {}).interaccion || {};
  return ["agregar", "muestra", "seguir"].includes(
    interaccion.salida_limite) ? interaccion.salida_limite : null;
}
function salidaLimiteOrigenActual() {
  const interaccion = (definicion().arranque || {}).interaccion || {};
  return ["limite", "espera"].includes(
    interaccion.salida_limite_origen)
    ? interaccion.salida_limite_origen : null;
}
function elegirSalidaLimite(modo, origen) {
  /* Elegir, cambiar o deshacer la salida sin perder
     composición ni filtros. Desde la banda del
     esqueleto (antes de que cargue el panel) la elección queda
     pendiente y se aplica en cuanto el panel existe. El origen
     manda al volver dentro del límite: la
     elección de la banda caduca y restaura las cifras enteras;
     la muestra del aviso de espera sigue dentro, con banda
     y deshacer en pantalla. */
  const origenEfectivo = modo
    ? (origen === "espera" ? "espera" : "limite") : null;
  if (!PD.panel) {
    estado.salidaLimitePendiente = modo;
    estado.salidaLimiteOrigenPendiente = origenEfectivo;
    if (estado.esqueletoLimite) {
      estado.esqueletoLimite.salida_limite = modo;
      estado.esqueletoLimite.salida_limite_origen = origenEfectivo;
    }
    pintarLimitePanel();
    anunciar("Salida elegida: se aplicará en cuanto cargue el panel.");
    return;
  }
  if (!afectadasArranque(null).length) {
    /* Panel vacío o sin piezas de arranque: no hay nada que
       recalcular y elegir salida no es un error. La elección
       queda anotada y la banda nace al componer; nunca
       «No se ha podido recalcular» por pulsar en el vacío. */
    const def = definicion();
    def.arranque = def.arranque || {};
    def.arranque.interaccion = def.arranque.interaccion || {};
    if (modo) {
      def.arranque.interaccion.salida_limite = modo;
      def.arranque.interaccion.salida_limite_origen =
        origenEfectivo;
    } else {
      delete def.arranque.interaccion.salida_limite;
      delete def.arranque.interaccion.salida_limite_origen;
    }
    pintarLimitePanel();
    anunciar(modo
      ? "Salida elegida: se aplicará cuando compongas tu panel."
      : "Elección de salida deshecha.");
    return;
  }
  aplicarInteraccion((def) => {
    def.arranque = def.arranque || {};
    def.arranque.interaccion = def.arranque.interaccion || {};
    if (modo) {
      def.arranque.interaccion.salida_limite = modo;
      def.arranque.interaccion.salida_limite_origen =
        origenEfectivo;
    } else {
      delete def.arranque.interaccion.salida_limite;
      delete def.arranque.interaccion.salida_limite_origen;
    }
  }, afectadasArranque(null),
  modo === "agregar" ? "Agregando antes de pintar"
    : modo === "muestra" ? "Trabajando con muestra declarada"
    : modo === "seguir" ? "Siguiendo con todas las filas"
    : "Salida al superar el límite deshecha");
  /* Cabecera y banda a la vez. */
  pintarContexto();
}
function abrirDeclaracionAccesibilidad() {
  const boton = document.querySelector(
    'nav.etapas button[data-etapa="herramientas"]');
  if (boton) boton.click();
  const casa = document.getElementById(
    "declaracion-accesibilidad");
  if (casa) {
    casa.open = true;
    casa.scrollIntoView({ block: "start" });
    const resumen = casa.querySelector("summary");
    if (resumen) resumen.focus();
  }
}
function abrirQuePromete() {
  const boton = document.querySelector(
    'nav.etapas button[data-etapa="herramientas"]');
  if (boton) boton.click();
  const casa = document.getElementById("que-promete-etlmaster");
  if (casa) {
    casa.open = true;
    casa.scrollIntoView({ block: "start" });
    const resumen = casa.querySelector("summary");
    if (resumen) resumen.focus({ preventScroll: true });
  }
}
function pintarLimitePanel() {
  /* Esencia C: aviso en contexto al
     superar, también desde el esqueleto antes del cálculo
     pesado. Sin elección manda la muestra guardada
     declarada; seguir solo hasta el tope seguro y por
     encima se dice por qué no. El botón en teal es el elegido. */
  const zona = $("dashboard-limite");
  if (!zona) return;
  /* Sin piezas de arranque que recalcular (primera entrada,
     panel vacío, solo enviados) la banda no se ofrece: no hay
     cifras que agregar ni muestra que declarar todavía. */
  const hayPiezasArranque = PD.panel
    ? afectadasArranque(null).length > 0
    : !(estado.esqueletoLimite &&
        estado.esqueletoLimite.sin_piezas);
  if (!hayPiezasArranque) {
    zona.hidden = true;
    zona.innerHTML = "";
    return;
  }
  if (PD.panel && estado.salidaLimitePendiente !== undefined) {
    /* Pendiente puede ser deshacer (null): también se aplica. */
    const pendiente = estado.salidaLimitePendiente;
    const origenPendiente = estado.salidaLimiteOrigenPendiente;
    estado.salidaLimitePendiente = undefined;
    estado.salidaLimiteOrigenPendiente = undefined;
    if (salidaLimiteActual() !== pendiente ||
        salidaLimiteOrigenActual() !== (origenPendiente || null)) {
      setTimeout(
        () => elegirSalidaLimite(pendiente, origenPendiente), 0);
    }
  }
  const esq = estado.esqueletoLimite || {};
  const filas = filasConocidasPanel() || esq.filas || null;
  const limites = limitesPanel();
  const prometidas = Number(limites.filas_prometidas) || 200000;
  const seguro = Number(limites.filas_seguir_seguro) || 500000;
  const fmt0 = (n) => String(Number(n)).replace(
    /\B(?=(\d{3})+(?!\d))/g, ".");
  if (!filas || filas <= prometidas) {
    /* Dentro del límite la elección de la banda caducó y las
       cifras son enteras: sin banda. Solo la muestra
       elegida por la espera sigue puesta, y se declara con
       su salida a las cifras enteras, nunca atrapada. */
    const modoDentro = PD.panel ? salidaLimiteActual()
      : (esq.salida_limite || null);
    const origenDentro = PD.panel ? salidaLimiteOrigenActual()
      : (esq.salida_limite_origen || null);
    if (filas && modoDentro === "muestra" &&
        origenDentro === "espera") {
      zona.hidden = false;
      zona.innerHTML =
        "<span><strong>Estás trabajando con una muestra " +
        "declarada de " + fmt0(limites.filas_muestra) +
        " filas repartidas de las " + fmt0(filas) +
        " de la salida</strong> por la espera larga: ninguna " +
        "cifra de la muestra es el total y no se compara " +
        "contra la muestra.</span>" +
        '<span class="fila-botones" role="group" ' +
        'aria-label="Salir de la muestra de espera">' +
        '<button type="button" class="boton" ' +
        'data-salida-limite="">Volver a las cifras enteras' +
        "</button>" +
        '<button type="button" class="boton secundario" ' +
        'data-que-promete="1">Qué promete ETLMaster</button>' +
        "</span>";
      zona.querySelectorAll("[data-salida-limite]").forEach(
        (boton) => boton.addEventListener("click", () =>
          elegirSalidaLimite(boton.dataset.salidaLimite || null)));
      const prometeDentro = zona.querySelector("[data-que-promete]");
      if (prometeDentro) prometeDentro.addEventListener(
        "click", abrirQuePromete);
      return;
    }
    zona.hidden = true;
    zona.innerHTML = "";
    return;
  }
  const modo = PD.panel ? salidaLimiteActual()
    : (esq.salida_limite || null);
  const efectivo = modo === "agregar" ? "agregar"
    : modo === "seguir" && filas <= seguro ? "seguir" : "muestra";
  const fmt = (n) => String(Number(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  const efecto = efectivo === "agregar"
    ? " Has elegido agregar antes de pintar: las sumas se " +
      "agrupan por mes y categoría y el total se conserva; el " +
      "conteo cuenta grupos y los valores distintos cuentan " +
      "grupos, no clientes ni filas. La comparación es contra " +
      "el mismo periodo anterior, ya agregado."
    : efectivo === "seguir"
      ? " Has elegido seguir con todas las filas asumiendo la " +
        "espera: las cifras son los totales exactos, pero puede " +
        "tardar más de lo prometido."
      : modo === "seguir"
        ? " Seguir con todas no es seguro con " + fmt(filas) +
          " filas: el cálculo entero solo se ofrece hasta las " +
          fmt(seguro) + " filas, porque por encima puede dejar " +
          "la aplicación sin responder. Quedan agregar antes de " +
          "pintar (recomendada) o la muestra guardada declarada " +
          "de " + fmt(limites.filas_muestra) + " filas repartidas: " +
          "ninguna cifra de la muestra es el total."
        : modo === "muestra"
          ? " Has elegido muestra guardada declarada de " +
            fmt(limites.filas_muestra) + " filas repartidas: " +
            "ninguna cifra de la muestra es el total y no se " +
            "compara contra la muestra."
          : " Sin elegir otra salida se trabaja con una muestra " +
            "guardada declarada de " + fmt(limites.filas_muestra) +
            " filas repartidas: ninguna cifra de la muestra es " +
            "el total y no se compara contra la muestra." +
            (filas > seguro
              ? " Seguir con todas no es seguro por encima de " +
                fmt(seguro) + " filas, porque el cálculo entero " +
                "puede dejar la aplicación sin responder."
              : "");
  const clase = (nombre) => efectivo === nombre
    ? "boton" : "boton secundario";
  zona.hidden = false;
  zona.innerHTML =
    "<span><strong>Esta salida tiene " + fmt(filas) +
    " filas, por encima de las " + fmt(prometidas) +
    " probadas.</strong>" + escapar(efecto) + "</span>" +
    '<span class="fila-botones" role="group" ' +
    'aria-label="Salidas al superar el límite">' +
    '<button type="button" class="' + clase("agregar") +
    '" data-salida-limite="agregar" aria-pressed="' +
    (efectivo === "agregar") + '">' +
    "Agregar antes de pintar (recomendada)</button>" +
    '<button type="button" class="' + clase("muestra") +
    '" data-salida-limite="muestra" aria-pressed="' +
    (efectivo === "muestra") + '">Muestra declarada de ' +
    fmt(limites.filas_muestra) + " filas</button>" +
    (filas <= seguro
      ? '<button type="button" class="' + clase("seguir") +
        '" data-salida-limite="seguir" aria-pressed="' +
        (efectivo === "seguir") +
        '">Seguir con todas asumiendo la espera</button>'
      : '<button type="button" class="boton secundario" disabled ' +
        'aria-pressed="false" title="No es seguro por encima de ' +
        fmt(seguro) + ' filas">Seguir con todas (no seguro con ' +
        fmt(filas) + " filas)</button>") +
    (modo
      ? '<button type="button" class="boton secundario" ' +
        'data-salida-limite="">Deshacer la elección</button>'
      : "") +
    '<button type="button" class="boton secundario" ' +
    'data-que-promete="1">Qué promete ETLMaster</button></span>';
  zona.querySelectorAll("[data-salida-limite]").forEach((boton) =>
    boton.addEventListener("click", () =>
      elegirSalidaLimite(boton.dataset.salidaLimite || null)));
  const promete = zona.querySelector("[data-que-promete]");
  if (promete) promete.addEventListener("click", abrirQuePromete);
}
function pintarContexto() {
  pintarLimitePanel();
  const zona = $("dashboard-contexto");
  if (!zona) return;
  if (!PD.panel) { zona.hidden = true; return; }
  const texto = $("dashboard-contexto-texto");
  /* Fuera banda de frescura, reloj de llegada,
     chip de fuente tarde, banda de aviso de calidad, pastilla
     de procedencia y «Actualizar ahora» de esta pantalla. El
     periodo y los filtros, que son datos, quedan recogidos sin
     reloj ni procedencia; frescura y calidad se ven en el
     resumen de Proyectos. */
  const arranque = arranqueActual();
  const esArranque = piezas().some((pieza) =>
    pieza.opciones && pieza.opciones.arranque);
  const contexto = (arranque && arranque.contexto) || {};
  const hayContextoDatos = Boolean(esArranque && arranque &&
    arranque.hay_datos && (contexto.que_se_mira || contexto.periodo));
  zona.hidden = !(hayContextoDatos || definicion().filtros.length);
  if (texto) {
    texto.innerHTML = hayContextoDatos
      ? "<strong>" + escapar(contexto.que_se_mira || "") + "</strong>" +
        (contexto.periodo
          ? "<span>" + escapar(contexto.periodo) + "</span>" : "")
      : "";
  }
}
function propuestasVisibles() {
  const arranque = arranqueActual();
  if (!arranque || !arranque.hay_datos) return [];
  const descartadas = new Set(
    (definicion().arranque && definicion().arranque.descartadas) || []);
  const recetaEnPanel = new Map(piezas().map((pieza) => [pieza.id,
    (pieza.opciones && pieza.opciones.arranque) || {}]));
  const columnasVistas = new Set(
    [...recetaEnPanel.values()].map((r) => r.columna).filter(Boolean));
  /* Ya hay mapa por comunidades en el
     panel; ninguna propuesta añade otro, sea de la columna
     geográfica que sea (municipio duplicaba provincia). */
  const geoYaEnPanel = [...recetaEnPanel.values()]
    .some((r) => r.rol === "geo");
  return (arranque.propuestas || []).filter((propuesta) => {
    if (descartadas.has(propuesta.clave)) return false;
    const receta = (propuesta.pieza.opciones &&
      propuesta.pieza.opciones.arranque) || {};
    const columna = receta.columna;
    if (geoYaEnPanel && receta.rol === "geo" &&
        !(propuesta.cambia &&
          (recetaEnPanel.get(propuesta.cambia) || {}).rol === "geo" &&
          (recetaEnPanel.get(propuesta.cambia) || {}).columna === columna)) {
      /* Cambiar el propio mapa por sí mismo ya lo filtra el
         bloque de abajo; añadir/cambiar a otro mapa, no. */
      if (!propuesta.cambia) return false;
      const destino = recetaEnPanel.get(propuesta.cambia) || {};
      if (destino.rol !== "geo") return false;
    }
    if (propuesta.cambia) {
      // Ya aplicada: la pieza destino ya tiene ese rol y esa
      // columna (p. ej. el mapa de provincia tras «Cambiar»); la
      // propuesta desaparece y no se puede re-aplicar.
      const actual = recetaEnPanel.get(propuesta.cambia) || {};
      if (actual.rol === receta.rol && actual.columna === columna) return false;
      // Cambiar solo si la columna nueva no se ve ya en otra pieza
      // (la misma columna en la pieza destino sí puede cambiar de
      // desglose a mapa).
      return !columna || !columnasVistas.has(columna) ||
        actual.columna === columna;
    }
    /* Calor y puntos cruzan columnas ya visibles: añadir el
       mapa no consume la propuesta de calor. */
    if (["mapa_calor", "mapa_puntos", "dispersion",
         "barras_apiladas"].includes(receta.rol)) {
      return !piezaPorId(propuesta.pieza.id);
    }
    return !piezaPorId(propuesta.pieza.id) &&
      (!columna || !columnasVistas.has(columna));
  });
}
function pintarBotonPropuestas(cuenta) {
  // Las propuestas se ven sin abrir menús (prueba: no se
  // veían): botón con cuenta en la barra y en la barra de edición.
  /* Propuestas solo como gesto expreso dentro de Editar,
     nunca como puerta de entrada en la primera vista. */
  const botonBarra = $("dashboard-propuestas-boton");
  if (botonBarra) botonBarra.hidden = true;
  for (const id of ["dashboard-propuestas-edicion"]) {
    const boton = $(id);
    if (!boton) continue;
    /* Si se oculta
       estando enfocado (la cuenta bajó a 0 al repintar), el
       foco va visible a «Exportar», su vecino en la barra,
       nunca a BODY. */
    if (!cuenta && document.activeElement === boton) {
      enfocarVisible($("dashboard-exportar"));
    }
    boton.hidden = !cuenta;
    boton.textContent = "✦ Propuestas según tus datos (" + cuenta + ")";
    boton.setAttribute("aria-label",
      "Propuestas según tus datos (" + cuenta + "): verlas para " +
      "añadir, quitar o cambiar en el panel");
  }
}
function pintarPropuestas() {
  const zona = $("dashboard-propuestas");
  if (!zona) return;
  const arranque = arranqueActual();
  if (!arranque || !arranque.hay_datos) {
    pintarBotonPropuestas(0);
    // Panel en blanco o manual con salidas listas: componer
    // sigue ofrecido, sin propuestas de otra salida.
    const salidasListas = ((arranque && arranque.salidas) || [])
      .filter((salida) => salida.con_filas);
    zona.innerHTML = salidasListas.length
      ? "<h2>Tus salidas finales: componer desde…</h2>" +
        '<div class="salidas-arranque">' + salidasListas.map((salida) =>
          '<button type="button" class="boton secundario" data-componer-salida="' +
          escapar(salida.id) + '">' + escapar(salida.nombre) + " · " +
          Number(salida.num_filas || 0).toLocaleString("es-ES") +
          "</button>").join("") + "</div>"
      : arranque && arranque.motivo
        ? '<p class="suave">' + escapar(arranque.motivo) + "</p>" : "";
    zona.querySelectorAll("[data-componer-salida]").forEach((boton) =>
      boton.addEventListener("click", () =>
        componerDesdeSalida(boton.dataset.componerSalida)));
    return;
  }
  if (arranque.pendiente) {
    /* Primera entrada: perfil y propuestas aún no se han
       calculado (no se paga ese cálculo para un panel vacío).
       Se ofrece componer desde cada salida con filas, sin
       fingir que no hay propuestas. */
    pintarBotonPropuestas(0);
    const salidasListas = (arranque.salidas || [])
      .filter((salida) => salida.con_filas);
    zona.innerHTML =
      "<h2>Tus salidas finales: componer desde…</h2>" +
      '<div class="salidas-arranque">' + salidasListas.map((salida) =>
        '<button type="button" class="boton secundario" data-componer-salida="' +
        escapar(salida.id) + '">' + escapar(salida.nombre) + " · " +
        Number(salida.num_filas || 0).toLocaleString("es-ES") +
        " filas</button>").join("") + "</div>" +
      '<p class="suave">Al componer se calculan tus cifras y ' +
      "las propuestas según tus datos.</p>";
    zona.querySelectorAll("[data-componer-salida]").forEach((boton) =>
      boton.addEventListener("click", () =>
        componerDesdeSalida(boton.dataset.componerSalida)));
    return;
  }
  const propuestas = propuestasVisibles();
  pintarBotonPropuestas(propuestas.length);
  const salidas = arranque.salidas || [];
  const listaSalidas = salidas.length > 1
    ? "<h2>Tus salidas finales: componer desde…</h2>" +
      '<div class="salidas-arranque">' + salidas.map((salida) =>
        '<button type="button" class="boton secundario" data-componer-salida="' +
        escapar(salida.id) + '"' + (salida.con_filas ? "" : " disabled") +
        ' title="' + escapar(salida.nombre) + ": " +
        Number(salida.num_filas || 0).toLocaleString("es-ES") + " filas" +
        (salida.principal ? " · estás mirando esta" : "") +
        (salida.con_filas ? "" : " · sin filas guardadas") + '">' +
        escapar(salida.nombre) + " · " +
        Number(salida.num_filas || 0).toLocaleString("es-ES") +
        (salida.principal ? " ✓" : "") + "</button>"
      ).join("") + "</div>"
    : "";
  zona.innerHTML = listaSalidas + (propuestas.length
    ? "<h2>Propuestas según tus datos</h2>" + propuestas.map((propuesta) =>
        '<div class="propuesta-arranque"><strong>' +
        escapar(propuesta.titulo) + "</strong><p class='suave'>" +
        escapar(propuesta.motivo) + "</p>" +
        '<span class="fila-botones">' +
        '<button type="button" class="boton secundario" data-aceptar-propuesta="' +
        escapar(propuesta.clave) + '" aria-label="' +
        (propuesta.cambia ? "Cambiar por la propuesta «" : "Añadir la propuesta «") +
        escapar(propuesta.titulo) + '»">' +
        (propuesta.cambia ? "Cambiar" : "Añadir") + "</button>" +
        '<button type="button" class="boton secundario" data-quitar-propuesta="' +
        escapar(propuesta.clave) + '" aria-label="Quitar la propuesta «' +
        escapar(propuesta.titulo) + '»">Quitar propuesta</button></span></div>'
      ).join("")
    : '<p class="suave">Sin propuestas nuevas: el armazón ya cubre ' +
      "lo que tus datos dan de sí.</p>");
  zona.querySelectorAll("[data-componer-salida]").forEach((boton) =>
    boton.addEventListener("click", () =>
      componerDesdeSalida(boton.dataset.componerSalida)));
  zona.querySelectorAll("[data-aceptar-propuesta]").forEach((boton) =>
    boton.addEventListener("click", () =>
      aceptarPropuesta(boton.dataset.aceptarPropuesta)));
  zona.querySelectorAll("[data-quitar-propuesta]").forEach((boton) =>
    boton.addEventListener("click", () =>
      quitarPropuesta(boton.dataset.quitarPropuesta)));
}
async function aceptarPropuesta(clave) {
  const propuesta = propuestasVisibles().find((p) => p.clave === clave);
  if (!propuesta) return;
  if (!propuesta.cambia && rechazoPieza61()) return;
  // Aceptar/quitar es editar: entra en sesión y no guarda solo.
  if (!PD.editando) entrarEdicion();
  const pieza = JSON.parse(JSON.stringify(propuesta.pieza));
  cambiar((def) => {
    def.arranque = def.arranque || {
      salida_id: pieza.opciones.arranque.salida_id,
      primera_visita_hecha: false, descartadas: [],
    };
    if (propuesta.cambia) {
      const indice = def.piezas.findIndex((p) => p.id === propuesta.cambia);
      if (indice >= 0) {
        pieza.posicion = def.piezas[indice].posicion;
        def.piezas[indice] = pieza;
      } else {
        def.piezas.push(pieza);
      }
    } else {
      pieza.posicion = huecoLibre(pieza.posicion.ancho, pieza.posicion.alto);
      def.piezas.push(pieza);
    }
  }, propuesta.cambia ? "Cambiar desglose" : "Añadir propuesta del arranque");
  anunciar("Propuesta «" + propuesta.titulo + "» en tu panel: " +
    "te llevo a ella. Cambios sin guardar en esta sesión: " +
    "pulsa «Guardar» cuando termines.");
  cerrarMenus();
  pintarEstadoSesion();
  mostrarPiezaNueva(pieza.id);
  /* La propuesta viajaba calculada con todo el periodo: al
     entrar sigue el periodo y los filtros puestos, como
     anuncia su motivo. */
  recalcularAfectadas([pieza.id],
    "Propuesta «" + propuesta.titulo + "» con el filtro puesto");
}
function quitarPropuesta(clave) {
  const propuesta = propuestasVisibles().find((p) => p.clave === clave);
  const anotarDescartada = (def) => {
    def.arranque = def.arranque || {
      salida_id: null, primera_visita_hecha: false, descartadas: [],
    };
    def.arranque.descartadas = def.arranque.descartadas || [];
    if (!def.arranque.descartadas.includes(clave)) {
      def.arranque.descartadas.push(clave);
    }
  };
  if (PD.editando) {
    /* Ya editando, quitar es un cambio más de la sesión:
       deshacible y sin guardar hasta «Guardar». */
    cambiar(anotarDescartada, "Quitar propuesta del arranque");
    pintarPropuestas();
    return;
  }
  /* Fuera de edición, quitar una propuesta no es editar el
     panel: no abre sesión ni deja
     «Cambios sin guardar». Solo se anota la descartada y se
     guarda como la memoria de filtros y de la guía, para
     que no vuelva al recargar. */
  anotarDescartada(definicion());
  pintarPropuestas();
  programarGuardado("Quitar propuesta del arranque");
  anunciar("Propuesta" +
    (propuesta ? " «" + propuesta.titulo + "»" : "") +
    " quitada: no volverá a proponerse. El panel no se ha " +
    "editado; se guarda solo esta elección.");
  const zona = $("dashboard-propuestas");
  const siguiente = zona && zona.querySelector(
    "[data-quitar-propuesta],[data-aceptar-propuesta]");
  const boton = $("dashboard-propuestas-boton");
  if (siguiente) siguiente.focus({ preventScroll: true });
  else if (boton && !boton.hidden) boton.focus({ preventScroll: true });
}
