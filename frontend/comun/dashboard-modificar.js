"use strict";
async function guardarModificar() {
  const dialogo = $("dialogo-modificar-pieza");
  const piezaId = dialogo.dataset.pieza;
  const pieza = piezaPorId(piezaId);
  if (!pieza) { cerrarInspector(true); return false; }
  if (esArranque(pieza) && !pieza.informe_id) {
    const medida = $("modificar-medida");
    const columna = $("modificar-columna");
    const columna2 = $("modificar-columna2");
    const agregacion = $("modificar-agregacion");
    const formato = $("modificar-formato");
    const comparacion = $("modificar-comparacion");
    const objetivo = $("modificar-objetivo");
    if (comparacion && comparacion.value === "objetivo" &&
        (!objetivo || objetivo.value.trim() === "" ||
          !Number.isFinite(Number(objetivo.value)))) {
      mensaje("mensaje-informes",
        "Pon la cifra del objetivo para comparar contra él.", "fallo");
      if (objetivo) objetivo.focus();
      return false;
    }
    /* Solo esta pieza:
       cambiar repintaba el lienzo entero y recreaba los
       nodos de las demás piezas. Se muta la receta, se
       repinta solo esta tarjeta y se recalcula solo ella;
       el resto ni se toca ni parpadea. */
    const crucePuesto = interaccionActual().cruce;
    const recetaAntes = (pieza.opciones &&
      pieza.opciones.arranque) || {};
    const casabaConCruce = Boolean(crucePuesto &&
      crucePuesto.pieza_id === piezaId &&
      recetaAntes.columna === crucePuesto.columna &&
      recetaAntes.rol !== "geo" &&
      recetaAntes.subtipo !== "mapa");
    fotoParaDeshacer();
    aplicarTituloInspector(pieza);
    const receta = pieza.opciones.arranque;
    if (medida && !medida.disabled) receta.medida = medida.value;
    if (columna) receta.columna = columna.value;
    if (columna2) receta.columna2 = columna2.value;
    if (agregacion) receta.agregacion = agregacion.value;
    if (formato) receta.formato = formato.value;
    if (comparacion) {
      receta.comparacion = comparacion.value === "objetivo"
        ? { modo: "objetivo", objetivo: Number(objetivo.value) }
        : { modo: comparacion.value };
    }
    marcarSucioSesion();
    pintarPropuestas();
    repintarPieza(pieza);
    pintarInspector();
    cerrarInspector(true);
    const recalculada = await recalcularAfectadas([piezaId],
      "Cifra recalculada desde tu salida");
    pintarEstadoSesion();
    if (recalculada !== false) {
      /* Descasado declarado: la origen que deja
         de desglosar por la columna del cruce pasa a
         mirarlo como el resto, y se dice; si vuelve a
         desglosar por ella, enseña su reparto entero. */
      const casaConCruce = Boolean(crucePuesto &&
        crucePuesto.pieza_id === piezaId &&
        receta.columna === crucePuesto.columna &&
        receta.rol !== "geo" && receta.subtipo !== "mapa");
      const filtroCruce = crucePuesto
        ? String(crucePuesto.columna).replaceAll("_", " ") +
          " = " + (crucePuesto.etiqueta || crucePuesto.valor)
        : "";
      anunciar("Pieza modificada. Cambios sin guardar en esta " +
        "sesión: el deshacer sigue disponible." +
        (casabaConCruce && !casaConCruce
          ? " Ya no desglosa por " +
            String(crucePuesto.columna).replaceAll("_", " ") +
            ", así que el filtro " + filtroCruce +
            " también le aplica: sus cifras son las de ese " +
            "filtro, como el resto del panel."
          : !casabaConCruce && casaConCruce
            ? " Vuelve a desglosar por " +
              String(crucePuesto.columna).replaceAll("_", " ") +
              ": enseña todo su reparto con el filtro " +
              filtroCruce + " marcado, sin recortarse."
            : ""));
    }
    return true;
  }
  /* Manual también solo esta pieza: sin
     repintar el lienzo entero por cambiar un texto. */
  fotoParaDeshacer();
  {
    const destino = pieza;
    aplicarTituloInspector(destino);
    if (destino.informe_id) {
      /* Título y, si se eligió, cambio de tipo conservando
         resultado, título, sitio y huecos (fotoParaDeshacer ya
         guardó la sesión: deshacer lo revierte). */
      const vistaElegida = dialogo.dataset.vistaElegida;
      const informe = informeDe(destino);
      if (vistaElegida && informe &&
          vistaElegida !== vistaActualVista(destino) &&
          !destino.bloqueada) {
        const compat = analisisVista(informe).compat[vistaElegida];
        if (compat && compat.compatible) {
          destino.tipo = VISTAS_ENVIADO.find(
            (v) => v.vista === vistaElegida).tipo;
          destino.opciones = destino.opciones || {};
          delete destino.opciones.enviado;
          destino.opciones.vista = compat.receta;
          destino.datos = {};
        }
      }
    } else if (destino.tipo === "texto") {
      destino.datos = { ...destino.datos,
        texto: $("modificar-texto").value };
    } else if (destino.tipo === "alerta") {
      destino.datos = { ...destino.datos,
        nivel: $("modificar-nivel").value,
        mensaje: $("modificar-mensaje").value,
        detalle: $("modificar-detalle").value || null };
    } else if (destino.tipo === "grafico") {
      const puntos = (destino.datos.puntos || []).map((punto, indice) => {
        const entrada = dialogo.querySelector(
          '[data-modificar-punto="' + indice + '"]');
        return { ...punto,
          y: entrada ? Number(entrada.value) : punto.y };
      });
      destino.datos = { ...destino.datos,
        tipo_grafico: $("modificar-tipo-grafico").value, puntos };
    } else if (destino.tipo === "tabla") {
      const columnas = (destino.datos.columnas || []).map((c) =>
        typeof c === "string" ? { nombre: c } : c);
      const filas = (destino.datos.filas || []).map((fila, indiceFila) => {
        const nueva = { ...fila };
        for (const columna of columnas) {
          const entrada = dialogo.querySelector(
            '[data-modificar-celda="' + indiceFila + "|" +
            CSS.escape(columna.nombre) + '"]');
          if (entrada) {
            const numero = Number(entrada.value.replace(",", "."));
            nueva[columna.nombre] =
              entrada.value.trim() !== "" && !Number.isNaN(numero) &&
              columna.tipo !== "texto"
                ? numero : entrada.value;
          }
        }
        return nueva;
      });
      destino.datos = { ...destino.datos, filas };
    } else if (destino.tipo === "indicador") {
      const valor = Number($("modificar-valor").value);
      const anterior = Number($("modificar-anterior").value);
      const formato = $("modificar-formato").value;
      const modo = $("modificar-comparacion").value;
      const decimales = formato === "porcentaje" ? 1 : 2;
      const formatear = (n, conSigno) => n.toLocaleString("es-ES", {
        minimumFractionDigits: decimales, maximumFractionDigits: decimales,
        useGrouping: "always",
        signDisplay: conSigno ? "always" : "auto" }) +
        (formato === "moneda" ? " €" : formato === "porcentaje" ? " %" : "");
      /* La diferencia entre dos% son
         puntos porcentuales (pp), no otro%. */
      const formatearVariacion = (n) => formato === "porcentaje"
        ? n.toLocaleString("es-ES", {
            minimumFractionDigits: decimales,
            maximumFractionDigits: decimales,
            useGrouping: "always", signDisplay: "always" }) + " pp"
        : formatear(n, true);
      destino.opciones = destino.opciones || {};
      destino.opciones.ocultar_comparacion = modo === "ninguna";
      destino.datos = { ...destino.datos, valor,
        valor_anterior: anterior, formato,
        moneda: formato === "moneda" ? "EUR" : null,
        etiqueta: $("modificar-etiqueta").value || null,
        valor_formateado: formatear(valor, false),
        comparacion: { valor_anterior: anterior,
          variacion_absoluta: valor - anterior,
          variacion_formateada: formatearVariacion(valor - anterior),
          variacion_porcentual: anterior
            ? (valor - anterior) / Math.abs(anterior) * 100 : null,
          etiqueta: modo === "objetivo"
            ? "frente al objetivo " + formatear(anterior, false)
            : modo === "ninguna"
              ? "sin comparación, elegido en «Editar pieza»"
              : "vs. periodo anterior" } };
    }
  }
  marcarSucioSesion();
  repintarPieza(pieza);
  pintarInspector();
  cerrarInspector(true);
  anunciar("Pieza modificada. Cambios sin guardar en esta sesión.");
  return true;
}

/* ---------- Barra del panel: pestañas y acciones ---------- */
function limpiarMensajeHeredado() {
  // El mensaje (con el título del panel anterior dentro) y el
  // «guardado» son del panel que se estaba mirando: al cambiar de
  // panel o de proyecto no se heredan.
  const caja = $("mensaje-informes");
  if (caja) { caja.textContent = ""; caja.className = "mensaje"; }
  marcarGuardadoPanel("");
  const aviso = $("dashboard-una-pantalla");
  if (aviso) aviso.hidden = true;
}
function pintarPestanas() {
  const zona = $("dashboard-paneles");
  if (!zona || !estado.dashboard) return;
  const paneles = [...(estado.dashboard.paneles || [])];
  /* Blanco solo local: su pestaña vive en esta sesión y se va
     si se sale sin guardar; no existe en la API. */
  if (PD.blancoSinGuardar && PD.panel &&
      !paneles.some((p) => p.id === PD.panel.id)) {
    paneles.push({ id: PD.panel.id, nombre: PD.panel.nombre });
  }
  zona.innerHTML = paneles.map((panel) =>
    '<button type="button" class="boton secundario pestana-panel' +
    (PD.panel && panel.id === PD.panel.id ? " activa" : "") +
    '" data-panel="' + escapar(panel.id) + '" aria-pressed="' +
    String(Boolean(PD.panel && panel.id === PD.panel.id)) + '">' +
    escapar(panel.nombre) + "</button>").join("");
  zona.querySelectorAll("[data-panel]").forEach((boton) =>
    boton.addEventListener("click", async () => {
      const panel = paneles.find((p) => p.id === boton.dataset.panel);
      if (panel && PD.panel && panel.id === PD.panel.id) return;
      if (panel && PD.editando && PD.sucioSesion) {
        // Nada se pierde en silencio al cambiar de panel editando.
        if (!await confirmarDashboard("Cambiar de panel",
            "Tienes cambios sin guardar en esta sesión. " +
            "¿Guardarlos y cambiar de panel?",
            "Guardar y cambiar", "Seguir aquí", "llano")) return;
        if (!await guardarSesion()) return;
        PD.editando = false;
        PD.historial = []; PD.rehacer = [];
      }
      if (panel) {
        const pendiente = PD.pendientes.get(
          claveGuardado(estado.proyectoId, panel.id));
        PD.panel = JSON.parse(JSON.stringify(
          pendiente ? pendiente.panel : panel));
        PD.historial = []; PD.rehacer = [];
        PD.sucioSesion = false;
        PD.fotoInicialSesion = null;
        PD.seleccionada = null;
        limpiarMensajeHeredado();
        /* También al cambiar de panel: el esqueleto no se
           enseña antes de 400 ms desde el clic. */
        iniciarUmbralEsqueleto();
        pintarTodo();
      }
    }));
  const titulo = $("dashboard-nombre-panel");
  if (titulo && PD.panel && document.activeElement !== titulo) {
    titulo.value = PD.panel.nombre;
  }
  const modo = $("dashboard-modo");
  if (modo && PD.panel) modo.value = definicion().modo_vista;
  const zoom = $("dashboard-zoom");
  if (zoom && PD.panel) zoom.value = String(definicion().zoom || 1);
}
function entrarEdicion(desdeAtajo) {
  PD.editando = true;
  PD.historial = []; PD.rehacer = [];
  PD.sucioSesion = false;
  PD.fotoInicialSesion = PD.panel ? fotoSesion() : null;
  cerrarMenus();
  pintarTodo();
  /* Foco al entrar: desde el menú
     «Editar ▾» el botón pulsado queda oculto con el menú
     y el foco caía a BODY. Queda en la primera pieza; si el foco ya
     está en un control vivo (tecla E, propuesta), no se toca. */
  const activo = document.activeElement;
  /* Con el atajo E el foco entra
     en la barra de edición aunque estuviera en un control
     vivo ajeno («5 · Dashboard»): entrar en edición sin
     foco útil de edición dejaba a la persona fuera. Las
     demás entradas (menú, propuesta) conservan su foco. */
  if (desdeAtajo || !activo || activo === document.body ||
      !esVisibleParaFoco(activo)) {
    const destino = document.querySelector(
      ".dashboard-barra-edicion .boton, " +
      ".dashboard-barra-edicion button") ||
      document.querySelector("#dashboard-lienzo [data-pieza]") ||
      $("dashboard-anadir");
    if (destino) enfocarVisible(destino);
  }
  anunciar("Editando el panel: mueve y redimensiona arrastrando, " +
    "cambia cada pieza con «Editar pieza» y la vista en la barra de " +
    "edición. Sin guardado automático: guarda con «Guardar y salir».");
}
function confirmarDashboard(titulo, texto, aceptar, cancelar, tipo) {
  /* Rojo solo borrar/error: tipo "peligro" solo al
     borrar, "neutro" al descartar/restaurar y llano si no
     se declara; Cancelar segura principal primero y foco. */
  /* Diálogo propio opaco, sin confirm nativo: el nativo bloquea el renderer y en Chromium
     sin gestor de diálogos «Borrar todo»/«Editar» colgaban
     la página >20 s. Foco al botón seguro, Esc cancela y el
     foco vuelve a quien lo abrió. */
  return new Promise((resolver) => {
    const dialogo = $("dialogo-confirmar-dashboard");
    if (!dialogo) { resolver(false); return; }
    $("confirmar-dashboard-titulo").textContent = titulo;
    $("confirmar-dashboard-texto").textContent = texto;
    const botonAceptar = $("confirmar-dashboard-aceptar");
    const botonCancelar = $("confirmar-dashboard-cancelar");
    botonAceptar.textContent = aceptar || "Confirmar";
    botonAceptar.className = tipo === "peligro" ? "boton peligro"
      : tipo === "neutro" ? "boton secundario quitar-neutro"
      : "boton";
    botonCancelar.textContent = cancelar || "Cancelar";
    const focoPrevio = document.activeElement;
    let resuelto = false;
    const terminar = (valor) => {
      if (resuelto) return;
      resuelto = true;
      dialogo.removeEventListener("cancel", alCancelar);
      dialogo.removeEventListener("close", alCerrar);
      if (dialogo.open) dialogo.close();
      /* Retorno exacto y visible por
         la vía central; enfocar el nodo capturado dejaba
         «Borrar todo» en BODY al abrir desde el menú cerrado
         (desde el editor sigue volviendo a su botón exacto). */
      devolverFocoSinCaerEnBody(focoPrevio, null);
      resolver(valor);
    };
    const alCancelar = (evento) => {
      evento.preventDefault();
      terminar(false);
    };
    const alCerrar = () => terminar(false);
    dialogo.addEventListener("cancel", alCancelar);
    dialogo.addEventListener("close", alCerrar);
    botonAceptar.onclick = () => terminar(true);
    botonCancelar.onclick = () => terminar(false);
    cerrarMenus();
    if (!dialogo.open) dialogo.showModal();
    botonCancelar.focus({ preventScroll: true });
  });
}
function confirmarSalirSinGuardar() {
  /* Diálogo propio opaco, sin confirm() nativo: el
     nativo bloquea el renderer hasta responder y en
     Chromium sin gestor de diálogos la página quedaba
     muerta («cuelgue al salir sin guardar»). Esc o «Seguir
     editando» no descarta nada; el foco vuelve al botón. */
  return new Promise((resolver) => {
    const dialogo = $("dialogo-salir-sin-guardar");
    if (!dialogo) { resolver(true); return; }
    const texto = $("salir-sin-guardar-texto");
    if (texto) {
      texto.textContent = PD.blancoSinGuardar
        ? "Salir sin guardar retira este panel en blanco: nunca " +
          "se creó en el servidor. ¿Retirarlo?"
        : "Salir sin guardar descarta los cambios de esta " +
          "sesión de edición. ¿Descartarlos?";
    }
    const botonDescartar = $("salir-sin-guardar-descartar");
    const botonSeguir = $("salir-sin-guardar-seguir");
    const focoPrevio = document.activeElement;
    const terminar = (valor) => {
      dialogo.removeEventListener("cancel", alCancelar);
      if (dialogo.open) dialogo.close();
      /* Retorno exacto y visible por
         la vía central; enfocar el nodo capturado dejaba
         «Borrar todo» en BODY al abrir desde el menú cerrado
         (desde el editor sigue volviendo a su botón exacto). */
      devolverFocoSinCaerEnBody(focoPrevio, null);
      resolver(valor);
    };
    const alCancelar = (evento) => {
      evento.preventDefault();
      terminar(false);
    };
    dialogo.addEventListener("cancel", alCancelar);
    if (botonDescartar) botonDescartar.onclick = () => terminar(true);
    if (botonSeguir) botonSeguir.onclick = () => terminar(false);
    abrirDialogoDashboard(dialogo);
    if (botonSeguir) botonSeguir.focus({ preventScroll: true });
  });
}
async function salirEdicion(guardar) {
  if (!PD.editando) return;
  if (guardar) {
    if (!await guardarSesion("Guardar al salir de editar")) return;
  } else if (PD.sucioSesion || PD.blancoSinGuardar) {
    if (!await confirmarSalirSinGuardar()) return;
    if (PD.blancoSinGuardar) {
      /* El blanco nunca llegó a la API: se retira y se vuelve
         al panel anterior. */
      PD.panel = PD.panelAnteriorBlanco
        ? JSON.parse(JSON.stringify(PD.panelAnteriorBlanco)) : null;
      PD.blancoSinGuardar = false;
      PD.panelAnteriorBlanco = null;
      PD.seleccionada = null;
      limpiarMensajeHeredado();
    } else {
      const inicial = JSON.parse(PD.fotoInicialSesion || "{}");
      if (inicial.definicion) {
        PD.panel.nombre = inicial.nombre;
        PD.panel.definicion = inicial.definicion;
      }
    }
  }
  PD.editando = false;
  PD.historial = []; PD.rehacer = [];
  PD.sucioSesion = false;
  PD.fotoInicialSesion = null;
  cerrarMenus();
  cerrarDialogosDashboard();
  if (!guardar) limpiarAvisoCopia();
  pintarTodo();
  marcarGuardadoPanel(guardar ? "Guardado" : "");
  /* Foco al salir: la barra de
     edición se oculta con «Guardar y salir» enfocado y el
     foco caía a BODY. Queda en «Editar ▾», visible en la
     barra del panel. */
  const botonEditarMenu = document.querySelector(
    '[data-menu-dashboard="editar"]');
  if (botonEditarMenu) {
    /* Terminar con E dejaba «Editar ▾»
       enfocado fuera de viewport (y=-67); a la vista. */
    enfocarVisible(botonEditarMenu);
  }
  anunciar(guardar
    ? "Cambios guardados. Sesión de edición cerrada: Deshacer ya " +
      "no vuelve atrás; para volver, restaura una versión pasada."
    : "Has salido sin guardar: el panel queda como estaba.");
}
function pintarBotonEjecutar() {
  /* Ejecutar vive en Trabajo/Salida; en el Dashboard las
     cifras mandan y abrir nunca ejecuta nada en silencio. */
  const botonEnviado = $("dashboard-ejecutar");
  if (botonEnviado) botonEnviado.hidden = true;
  return;
  /* Ejecutar desde el Dashboard cuando falta ejecutar o hay
     cambios sin ejecutar: el aviso no manda a otra etapa sin
     dar el botón aquí mismo. */
  const boton = $("dashboard-ejecutar");
  if (!boton) return;
  const ejecucion = (estado.dashboard && estado.dashboard.ejecucion) || {};
  const codigos = Object.values(ejecucion.nodos || {})
    .map((nodo) => nodo && nodo.codigo);
  const falta = codigos.some((codigo) =>
    ["sin_ejecutar", "cambios_sin_ejecutar", "error", "parcial"]
      .includes(codigo));
  const arranque = estado.dashboard && estado.dashboard.arranque;
  const ocultar = !(falta || ejecucion.ejecutando ||
    (arranque && !arranque.hay_datos));
  /* Si se oculta estando
     enfocado (terminó la ejecución), el foco va visible a
     «Exportar», su vecino en la barra, nunca a BODY. */
  if (ocultar && document.activeElement === boton) {
    enfocarVisible($("dashboard-exportar"));
  }
  boton.hidden = ocultar;
  const actualizando = Boolean(actualizacionEnCurso);
  /* aria-disabled y no disabled: deshabilitarlo ejecutando
     echaba el foco a BODY a quien lo pulsó con teclado. */
  if (ejecucion.ejecutando || actualizando) {
    boton.setAttribute("aria-disabled", "true");
  } else {
    boton.removeAttribute("aria-disabled");
  }
  boton.textContent = actualizando
    ? "◐ Actualizando fuentes…"
    : ejecucion.ejecutando
      ? "◐ Ejecutando…"
      : "▶ Ejecutar transformación";
  boton.title = actualizando
    ? "No disponible mientras se actualizan las fuentes: " +
      "«Actualizar ahora» ya recalcula al terminar."
    : "Solo recalcula con lo ya cargado; no trae datos nuevos " +
      "de ninguna fuente.";
}
function pintarTodo() {
  /* Dónde estaba (proyecto y panel), sin datos del
     trabajo, para volver ahí si la sesión se cierra y se entra
     de nuevo. El blanco sin guardar no se recuerda: no existe
     en el servidor y no se finge guardado. */
  try {
    if (PD.panel && !PD.blancoSinGuardar && estado.proyectoId) {
      localStorage.setItem(
        "etlmaster-panel-" + estado.proyectoId, PD.panel.id);
    }
  } catch (error) { /* sin guardar, como siempre */ }
  pintarBotonEjecutar();
  /* «Calcular» (componer desde salidas y propuestas) solo
     aparece dentro de Editar; la pastilla flotante Editar
     Compartir foto manda en la primera vista. */
  const menuCalcular = document.querySelector(
    '[data-menu-dashboard="calcular"]');
  if (menuCalcular) {
    const envoltura = menuCalcular.closest(".menu-flotante");
    if (envoltura) envoltura.hidden = !PD.editando;
  }
  const pastillaEditar = $("dashboard-pastilla-editar");
  if (pastillaEditar) {
    pastillaEditar.textContent = PD.editando
      ? "Guardar y salir" : "Editar";
    pastillaEditar.setAttribute("aria-pressed", String(PD.editando));
  }
  pintarPestanas();
  pintarContexto();
  pintarPropuestas();
  pintarLienzoPanel();
  const botonEditar = $("dashboard-editar");
  if (botonEditar) {
    botonEditar.textContent = PD.editando ? "Guardar y salir" : "Editar panel";
    botonEditar.setAttribute("aria-pressed", String(PD.editando));
  }
  const barra = $("dashboard-barra-edicion");
  if (barra) barra.hidden = !PD.editando;
  /* Editando, Deshacer/Rehacer viven en la barra
     fija de edición (pegajosa), visibles al bajar por el
     lienzo; fuera de edición vuelven a la barra secundaria,
     donde Deshacer deshace la vista. Son los mismos botones:
     un solo sitio en cada momento. */
  const botonDeshacer = $("dashboard-deshacer");
  const botonRehacer = $("dashboard-rehacer");
  if (barra && botonDeshacer && botonRehacer) {
    if (PD.editando && botonDeshacer.parentElement !== barra) {
      const estadoSesion = $("dashboard-estado-sesion");
      estadoSesion.after(botonDeshacer, botonRehacer);
    } else if (!PD.editando &&
        botonDeshacer.parentElement === barra) {
      const ayuda = document.querySelector(".ayuda-dashboard");
      if (ayuda) ayuda.before(botonDeshacer, botonRehacer);
    }
  }
  document.querySelectorAll(".solo-edicion-dashboard").forEach((nodo) => {
    nodo.hidden = !PD.editando;
  });
  pintarEstadoSesion();
  /* Un panel pintado con piezas
     calculando pide sus cifras sea cual sea el camino que lo
     trajo (abrir, cambiar de pestaña, componer, plantilla);
     sin esto el esqueleto esperaba una petición que nunca
     salía. La guardia por panel evita duplicar la carga. */
  if (PD.panel && piezas().some((pieza) =>
      pieza.datos && pieza.datos.calculando)) {
    cargarPiezasCalculando();
  }
}
async function accionPanel(accion) {
  /* Quien abre desde el menú se
     captura antes de cualquier await y de que el menú se
     cierre; si no, el retorno del historial caía a BODY. */
  const abridorAccion = document.activeElement &&
      document.activeElement !== document.body
    ? document.activeElement : null;
  try {
    if (accion === "nuevo") { abrirPlantillas(abridorAccion); return; }
    if (!await asegurarPanelGuardado()) return;
    if (accion === "duplicar") {
      const copia = await apiJson(rutaPaneles() + "/" +
        encodeURIComponent(PD.panel.id) + "/duplicar", "POST", {});
      mensaje("mensaje-informes", "Panel duplicado: «" + copia.nombre +
        "», sin las fotos históricas del original.", "exito");
      await cargarInformes();
    } else if (accion === "borrar") {
      if (!await confirmarDashboard("Borrar panel",
        "¿Borrar el panel «" + PD.panel.nombre +
        "»? Sus piezas, su historial de versiones y sus fotos " +
        "históricas se van con él; los resultados del proyecto " +
        "no se tocan.",
        "Borrar panel", "Cancelar", "peligro")) return;
      await api(rutaPaneles() + "/" + encodeURIComponent(PD.panel.id),
        { method: "DELETE" });
      PD.panel = null;
      await cargarInformes();
    } else if (accion === "copiar") {
      const destino = $("dashboard-copiar-destino").value;
      if (!destino) {
        mensaje("mensaje-informes", "Elige primero el proyecto destino.", "fallo");
        return;
      }
      if (!await confirmarDashboard("Copiar panel a otro proyecto",
        "Se copia solo la composición del panel «" + PD.panel.nombre +
        "»: no viajan cifras ni fotos históricas de este proyecto.",
        "Copiar panel", "Cancelar", "llano")) return;
      const copia = await apiJson(rutaPaneles() + "/" +
        encodeURIComponent(PD.panel.id) + "/copiar", "POST",
        { proyecto_destino_id: destino });
      mensaje("mensaje-informes",
        "Panel copiado al otro proyecto como «" + copia.nombre +
        "», sin cifras ni fotos históricas de este proyecto.",
        "exito");
    } else if (accion === "historial") {
      await abrirHistorialPanel(abridorAccion);
    }
  } catch (error) {
    const que = { duplicar: "duplicar el panel",
      borrar: "borrar el panel",
      copiar: "copiar el panel a otro proyecto",
      historial: "abrir las versiones del panel" }[accion] ||
      "completar la acción";
    mensajeFalloLimite(
      "No se ha podido " + que + ": " +
      detalleErrorLlano(error) +
      " Tu panel sigue como estaba en pantalla; " +
      "vuelve a intentarlo.");
  }
}
function abrirPlantillas(abridorExacto) {
  const dialogo = $("dialogo-plantillas-panel");
  const plantillas = (estado.dashboard && estado.dashboard.plantillas_panel) || [];
  $("plantillas-panel-lista").innerHTML = plantillas.map((plantilla) =>
    '<button type="button" class="boton secundario plantilla-panel" ' +
    'data-plantilla-panel="' + escapar(plantilla.clave) + '"><strong>' +
    escapar(plantilla.nombre) + "</strong><span>" +
    escapar(plantilla.descripcion) + "</span></button>").join("");
  dialogo.querySelectorAll("[data-plantilla-panel]").forEach((boton) =>
    boton.addEventListener("click", async () => {
      try {
        const creado = await apiJson(rutaPaneles(), "POST",
          { plantilla: boton.dataset.plantillaPanel });
        dialogo.close();
        await cargarInformes();
        const paneles = estado.dashboard.paneles || [];
        const panel = paneles.find((p) => p.id === creado.id);
        if (panel) {
          PD.panel = JSON.parse(JSON.stringify(panel));
          PD.historial = []; PD.rehacer = [];
          PD.editando = false;
          PD.sucioSesion = false;
          PD.fotoInicialSesion = null;
          iniciarUmbralEsqueleto();
          pintarTodo();
        }
        mensaje("mensaje-informes",
          "Panel «" + creado.nombre + "» creado desde plantilla.", "exito");
      } catch (error) { mensajeFalloLimite(error.message); }
    }));
  abrirDialogoDashboard(dialogo, abridorExacto);
}
async function abrirHistorialPanel(abridorExacto) {
  const abridorHistorial = abridorExacto ||
    (document.activeElement &&
      document.activeElement !== document.body
      ? document.activeElement : null);
  const dialogo = $("dialogo-historial-panel");
  const versiones = await api(rutaPaneles() + "/" +
    encodeURIComponent(PD.panel.id) + "/versiones");
  $("historial-panel-lista").innerHTML = versiones.length
    ? versiones.map((version) =>
        "<li>" + escapar(fechaLegible(version.creada_en)) + " · " +
        escapar(version.motivo || "Guardado") + " · " +
        version.num_piezas + " piezas " +
        '<button type="button" class="boton secundario" data-restaurar="' +
        escapar(version.id) + '">Volver a esta versión</button></li>').join("")
    : '<li class="suave">Todavía no hay versiones anteriores: cada ' +
      "guardado deja aquí la composición previa.</li>";
  dialogo.querySelectorAll("[data-restaurar]").forEach((boton) =>
    boton.addEventListener("click", async () => {
      try {
        if (PD.editando && PD.sucioSesion && !await confirmarDashboard(
            "Restaurar versión",
            "Restaurar una versión descarta los cambios sin " +
            "guardar de esta sesión. ¿Restaurar igualmente?",
            "Restaurar", "Seguir editando", "neutro")) return;
        if (!await vaciarGuardados()) return;
        const base = JSON.parse(JSON.stringify(PD.panel));
        const clave = claveGuardado(estado.proyectoId, PD.panel.id);
        const revision = PD.revisiones.get(clave) || 0;
        const respuesta = await apiJson(rutaPaneles() + "/" +
          encodeURIComponent(PD.panel.id) + "/versiones/" +
          encodeURIComponent(boton.dataset.restaurar) + "/restaurar", "POST", {});
        adoptarRespuestaServidor(base, clave, revision, respuesta);
        dialogo.close();
        // Restaurar es guardar un estado pasado: el deshacer de
        // la sesión se cierra, no se vuelve con Ctrl+Z.
        cerrarDeshacerSesion();
        pintarTodo();
        mensaje("mensaje-informes",
          "Versión restaurada y guardada. Para volver a otra, " +
          "restaura otra versión pasada.", "exito");
        anunciar("Versión pasada restaurada y guardada.");
      } catch (error) { mensajeFalloLimite(error.message); }
    }));
  abrirDialogoDashboard(dialogo, abridorHistorial);
}


/* ---------- Arranque: contexto y propuestas ---------- */
function salidaDelPanel() {
  // La salida de la que habla ESTE panel: la guardada en su
  // memoria de arranque o la de sus piezas; tras borrarlo todo
  // (sin piezas) no habla de ninguna.
  const memoria = definicion().arranque;
  if (memoria && memoria.salida_id && piezas().length) {
    return memoria.salida_id;
  }
  const conReceta = piezas().find((pieza) =>
    pieza.opciones && pieza.opciones.arranque &&
    pieza.opciones.arranque.salida_id);
  return conReceta ? conReceta.opciones.arranque.salida_id : null;
}
function arranqueActual() {
  const arranque = (estado.dashboard && estado.dashboard.arranque) || null;
  if (!arranque) return null;
  const salidaId = salidaDelPanel();
  const propio = salidaId && arranque.por_salida
    ? arranque.por_salida[salidaId] : null;
  if (propio) {
    // Contexto, perfil (guía) y propuestas de la salida del
    // panel que se mira, no de la principal del proyecto.
    return { ...arranque, ...propio, salidas: arranque.salidas };
  }
  if (salidaId) return arranque;
  /* Panel en blanco (sin piezas) y
     salida sin ejecutar/sin filas: el reloj de esa salida sí se
     enseña en cabecera. Panel manual o con piezas de otro
     origen sigue sin heredar contexto ajeno. */
  if (!arranque.hay_datos && arranque.contexto && !piezas().length) {
    return arranque;
  }
  /* Primera entrada con arranque pendiente: el panel vacío sí
     hereda las salidas desde las que componer (sin contexto ni
     propuestas calculadas todavía). */
  if (arranque.pendiente && !piezas().length) return arranque;
  // Panel en blanco o manual: sin contexto ni propuestas de otra
  // salida; solo el motivo si aún no hay datos que componer.
  return { ...arranque, hay_datos: false, contexto: null,
    perfil: null, propuestas: [] };
}
function estadoRDashboard() {
  /* Una sola verdad de R: la de la cabecera/Ajustes. */
  if (typeof estadoRCabecera !== "undefined" && estadoRCabecera) {
    return estadoRCabecera;
  }
  if (typeof ultimoEstadoR !== "undefined" && ultimoEstadoR) {
    return ultimoEstadoR;
  }
  return null;
}
function pintarBandaR() {
  /* Sin R el Dashboard sigue perfecto con lo ya enviado;
     la banda de falta de R sale de esta superficie (el banco en
     gris y Ajustes ya lo dicen, y la pieza en espera de R lo
     dice en su hueco). */
  const zonaEnviado = $("dashboard-banda-r");
  if (zonaEnviado) { zonaEnviado.hidden = true; zonaEnviado.innerHTML = ""; }
  return;
  /* Banda falta R donde se trabaja: en
     Dashboard la franja de estado está oculta y la cabecera
     decía «Sin avisos»; sin R el panel lo declara en ámbar
     con enlace oficial y «Comprobar R». Con R listo o sin
     comprobar todavía, no se pinta nada. */
  const zona = $("dashboard-banda-r");
  if (!zona) return;
  const estadoR = estadoRDashboard();
  const listo = estadoR && estadoR.disponible &&
    estadoR.estado === "listo";
  const estabaOculta = zona.hidden;
  if (!estadoR || listo) {
    zona.hidden = true;
    zona.dataset.clave = "";
    if (!estabaOculta && PD.panel) {
      requestAnimationFrame(() => pintarLienzoPanel());
    }
    return;
  }
  /* En servidor R vive en el servidor: la banda no
     ofrece descargar R en tu equipo. El modo lo declara la
     interfaz desde /api/servidor/estado. */
  const enServidor = window.modoUsoETLMaster === "servidor";
  const clave = "falta-r|" + (enServidor ? "servidor|" : "") +
    (estadoR.estado || "") + "|" + (estadoR.enlace_oficial || "");
  if (zona.dataset.clave === clave && !zona.hidden) return;
  zona.dataset.clave = clave;
  zona.hidden = false;
  if (estabaOculta && PD.panel) {
    requestAnimationFrame(() => pintarLienzoPanel());
  }
  /* Enlace oficial del sistema del servidor, no siempre
     el instalador de Windows. */
  const enlaceR = estadoR.enlace_oficial &&
    String(estadoR.enlace_oficial).startsWith("https://cran.r-project.org/")
    ? estadoR.enlace_oficial : "https://cran.r-project.org/";
  const sinComprobar = estadoR.estado === "sin_comprobar";
  const faltanPaquetes = Boolean(estadoR.disponible);
  zona.innerHTML = "<span>" + (sinComprobar
    ? "⚠ No se ha podido comprobar si R está: no se afirma " +
      "que falte. El resto del panel funciona sin cifra inventada."
    : faltanPaquetes
      ? "⚠ R está, pero falta algún paquete en su versión " +
        "fijada: " + (enServidor
          ? "pide a quien administra que instale lo que falta " +
            "en el servidor."
          : "en Ayuda instalas lo que falta, solo con tu " +
            "consentimiento expreso.") +
        " El resto del panel funciona."
      : "⏳ Falta R: el resto del panel funciona; el banco de " +
        "trabajo de R queda en gris y no deja hacer nada dentro, " +
        "sin cifra inventada.") +
    (enServidor && !sinComprobar
      ? " R vive en el servidor: pide a quien administra que " +
        "lo instale allí."
      : "") +
    "</span>" +
    '<span class="fila-botones">' +
    (enServidor || sinComprobar || faltanPaquetes ? "" :
      '<a class="boton secundario" href="' + escapar(enlaceR) + '" ' +
      'target="_blank" rel="noopener" ' +
      'title="Descargar la última versión de R desde CRAN (sitio oficial)">' +
      "Descargar R desde CRAN (oficial)</a>") +
    '<button type="button" class="boton secundario" ' +
    "data-comprobar-r>Comprobar R</button></span>";
}
/* Reloj de verdad de llegada. El «hace X» avanza sin
   recargar ni recalcular piezas y sin robar el foco; llegada y
   ejecución son dos verdades y nunca se sustituyen. Sin chip
   nuevo: el de fuente tarde es y espera decisión. */
function haceLlano(segundos) {
  if (segundos < 90) return "ahora mismo";
  const plural = (n, s, p) => n + " " + (n === 1 ? s : p);
  if (segundos < 3600) return "hace " + plural(Math.round(segundos / 60), "minuto", "minutos");
  if (segundos < 86400) return "hace " + plural(Math.round(segundos / 3600), "hora", "horas");
  return "hace " + plural(Math.round(segundos / 86400), "día", "días");
}
function momentoMadridLlano(ms) {
  const partes = new Intl.DateTimeFormat("es-ES", {
    timeZone: "Europe/Madrid", day: "2-digit", month: "2-digit",
    year: "numeric", hour: "2-digit", minute: "2-digit",
    hourCycle: "h23",
  }).formatToParts(new Date(ms));
  const de = (tipo) => (partes.find((x) => x.type === tipo) || {}).value || "";
  return de("day") + "/" + de("month") + "/" + de("year") +
    " a las " + de("hour") + ":" + de("minute") + " (hora de Madrid)";
}
/* Fuente tarde sin fingir. Espejo de
   _resumen_llegada: tarde solo con cadencia declarada, última
   carga no futura y ahora > llegada + cadencia (en el límite
   exacto aún no). Sin cadencia, foto, sin cargar o futura nunca
   son «tarde». Recalcular en cliente hace que el aviso nazca al
   cumplirse la cadencia con la pantalla abierta. */
function cadenciaLlana(dias) {
  if (dias === 1) return "cada día";
  if (dias === 7) return "cada semana";
  if (dias === 30) return "cada mes (30 días)";
  return "cada " + dias + " días";
}
function fuenteTarde(fuente, ahoraMs) {
  const dias = fuente && fuente.cadencia_dias;
  if (!Number.isInteger(dias) || dias < 1 || dias > 365) return false;
  if (fuente.origen === "foto" || !fuente.llegada_en) return false;
  const llegada = Date.parse(fuente.llegada_en);
  if (Number.isNaN(llegada) || llegada > ahoraMs) return false;
  return ahoraMs > llegada + dias * 86400000;
}
function fuentesTardeDeContexto(contexto, ahoraMs) {
  const reloj = (contexto && contexto.reloj) || {};
  const fuentes = reloj.fuentes || (contexto && contexto.fuentes) || [];
  const ahora = ahoraMs === undefined ? Date.now() : ahoraMs;
  return fuentes.filter((f) => fuenteTarde(f, ahora));
}
function contextoDeSalida(salidaId) {
  const arranque = (estado.dashboard && estado.dashboard.arranque) || null;
  if (!arranque || !salidaId) return null;
  const propio = arranque.por_salida
    ? arranque.por_salida[salidaId] : null;
  if (propio) return propio.contexto || null;
  const actual = arranqueActual();
  return actual && actual.contexto &&
    actual.contexto.reloj &&
    actual.contexto.reloj.salida_id === salidaId
    ? actual.contexto : null;
}
function textoUltimaVezTarde(fuente) {
  return "«" + (fuente.nombre || "Fuente") + "» llega tarde: " +
    "última vez el " +
    momentoMadridLlano(Date.parse(fuente.llegada_en));
}
function textoChipTarde(tardes) {
  if (tardes.length === 1) return "⚠ " + textoUltimaVezTarde(tardes[0]);
  return "⚠ " + tardes.length + " fuentes llegan tarde: " +
    tardes.map((f) => "«" + (f.nombre || "Fuente") +
      "» (última vez el " +
      momentoMadridLlano(Date.parse(f.llegada_en)) + ")").join(", ");
}
function avisoTardePiezaHtml(pieza) {
  /* El aviso de fuente tarde es frescura y sale
     de la superficie; se ve en el resumen de Proyectos. */
  return "";
  // eslint-disable-next-line no-unreachable
  /* Aviso en el hueco de las piezas afectadas: solo
     piezas de arranque de la salida que la fuente alimenta; las
     de banco, manuales o de informe no heredan aviso ajeno. La
     cifra sigue visible y viva: el aviso no la tapa ni la
     recalcula. */
  const receta = (pieza.opciones && pieza.opciones.arranque) || {};
  if (!receta.salida_id || pieza.informe_id) return "";
  const tardes = fuentesTardeDeContexto(
    contextoDeSalida(receta.salida_id));
  if (!tardes.length) return "";
  const partes = tardes.map((f) =>
    "⚠ «" + escapar(f.nombre || "Fuente") + "» llega tarde: " +
    "última hora buena el " +
    escapar(momentoMadridLlano(Date.parse(f.llegada_en))) +
    "; esperabas datos nuevos " +
    escapar(cadenciaLlana(f.cadencia_dias)) + ".");
  return '<p class="aviso-fuente-tarde" data-aviso-tarde>' +
    partes.join(" ") +
    " Las cifras son de esa última llegada.</p>";
}
function textoRelojLlegada(contexto) {
  /* Espejo de _frescura_llana: dato
     nuevo, recarga idéntica y fecha futura se miran por
     alimentadora, no solo en la más antigua. */
  const reloj = contexto && contexto.reloj;
  if (!reloj) return (contexto && contexto.frescura) || "";
  const ahora = Date.now();
  const partes = [];
  const fuentes = reloj.fuentes || [];
  const ejecutado = reloj.ejecutado_en ? Date.parse(reloj.ejecutado_en) : NaN;
  const conFecha = fuentes
    .map((f) => ({ ...f, llegadaMs: f.llegada_en ? Date.parse(f.llegada_en) : NaN }))
    .filter((f) => !Number.isNaN(f.llegadaMs));
  const futuras = conFecha.filter((f) => f.llegadaMs > ahora);
  const trasEjecutar = conFecha.filter((f) =>
    !Number.isNaN(ejecutado) && f.llegadaMs > ejecutado && f.llegadaMs <= ahora);
  const nuevas = trasEjecutar.filter((f) => !f.recarga_identica);
  const identicas = trasEjecutar.filter((f) => f.recarga_identica);
  if (fuentes.length) {
    if ((reloj.sin_cargar || []).length) {
      partes.push(reloj.sin_cargar.map((n) => "«" + n + "»").join(", ") +
        " aún sin cargar");
    } else if (reloj.llegada_en) {
      const llegada = Date.parse(reloj.llegada_en);
      if (!Number.isNaN(llegada) && llegada <= ahora) {
        if (reloj.es_foto) {
          partes.push("datos de foto fija de " +
            haceLlano((ahora - llegada) / 1000) + ", no se actualiza");
        } else {
          let texto = "datos llegados " + haceLlano((ahora - llegada) / 1000);
          if (fuentes.length > 1 && reloj.fuente_mas_antigua) {
            texto += " (lo más antiguo, «" + reloj.fuente_mas_antigua + "»)";
          }
          partes.push(texto);
        }
      }
    }
    for (const fuente of futuras) {
      partes.push("la llegada de «" + (fuente.nombre || "Fuente") +
        "» tiene fecha futura (" + momentoMadridLlano(fuente.llegadaMs) +
        "): revisa el reloj del equipo");
    }
    if (nuevas.length) {
      const detalle = nuevas.map((f) => "«" + (f.nombre || "Fuente") +
        "» llegó " + haceLlano((ahora - f.llegadaMs) / 1000)).join(", ");
      partes.push("llegó dato nuevo y lo que se ve es de la ejecución " +
        "anterior (" + detalle + ")");
    } else if (identicas.length) {
      partes.push("la última recarga de " +
        identicas.map((f) => "«" + (f.nombre || "Fuente") + "»").join(", ") +
        " era idéntica a la anterior, así que los datos no han cambiado");
    }
  }
  if (!reloj.ejecutado_en) {
    partes.push("sin ejecutar todavía");
  } else if (!Number.isNaN(ejecutado) && ejecutado > ahora) {
    partes.push("la ejecución tiene fecha futura (" +
      momentoMadridLlano(ejecutado) + "): revisa el reloj del equipo");
  } else if (!Number.isNaN(ejecutado)) {
    partes.push("ejecutado " + haceLlano((ahora - ejecutado) / 1000));
  }
  let texto = partes.join(" · ");
  const codigo = reloj.estado_codigo;
  if (codigo && codigo !== "actual" && codigo !== "sin_ejecutar" &&
      codigo !== "cambios_sin_ejecutar") {
    texto = (reloj.estado_etiqueta || "datos no al día") + " · " + texto;
  } else if (codigo === "cambios_sin_ejecutar" && (!fuentes.length ||
      (identicas.length && !reloj.solo_recarga_identica && !nuevas.length))) {
    texto = (reloj.estado_etiqueta || "cambios sin ejecutar") + " · " + texto;
  }
  return texto || contexto.frescura || "";
}
let temporizadorReloj = null;
let tardeEnPantalla = null;
function claveTardeEnPantalla() {
  /* Conjunto de tarde de todas las salidas del payload: si
     cambia con la pantalla abierta (se cumplió una cadencia),
     chip y avisos se repintan en sitio. */
  const arranque = (estado.dashboard && estado.dashboard.arranque) || {};
  const contextos = [];
  if (arranque.contexto) contextos.push(arranque.contexto);
  for (const propio of Object.values(arranque.por_salida || {})) {
    if (propio && propio.contexto) contextos.push(propio.contexto);
  }
  const claves = new Set();
  for (const contexto of contextos) {
    for (const f of fuentesTardeDeContexto(contexto)) {
      claves.add(((contexto.reloj || {}).salida_id || "") +
        "|" + (f.nombre || ""));
    }
  }
  return [...claves].sort().join(";");
}
/* Anuncio único de fuente tarde al entrar: texto visible y chip ya existían, pero la región
   viva solo decía «Dashboard listo…». Una vez por visita y
   por fuente+llegada; tabular o esperar no repite, y los
   recálculos siguientes no lo vuelven a anunciar. */
let tardeAnunciadaEnVisita = null;
function textoAnuncioTardePendiente() {
  const arranque = (estado.dashboard && estado.dashboard.arranque) || {};
  const contextos = [];
  if (arranque.contexto) contextos.push(arranque.contexto);
  for (const propio of Object.values(arranque.por_salida || {})) {
    if (propio && propio.contexto) contextos.push(propio.contexto);
  }
  const tardes = new Map();
  for (const contexto of contextos) {
    for (const f of fuentesTardeDeContexto(contexto)) {
      tardes.set((f.nombre || "") + "|" + (f.llegada_en || ""), f);
    }
  }
  if (!tardes.size) return "";
  const clave = [...tardes.keys()].sort().join(";");
  if (clave === tardeAnunciadaEnVisita) return "";
  tardeAnunciadaEnVisita = clave;
  return [...tardes.values()].map((f) =>
    "⚠ «" + (f.nombre || "Fuente") + "» llega tarde: " +
    "última hora buena el " +
    momentoMadridLlano(Date.parse(f.llegada_en)) +
    "; esperabas datos nuevos " +
    cadenciaLlana(f.cadencia_dias) +
    ". Las cifras son de esa última llegada.").join(" ");
}
function anunciarFuenteTardePendiente() {
  /* Región viva propia, que ni el
     recálculo «Dashboard listo» ni la foto automática pisan.
     Una vez por entrada y por fuente+llegada; si el dato
     llega después de entrar, se completa entonces y tabular
     o esperar no repite. */
  const texto = textoAnuncioTardePendiente();
  if (!texto) return;
  const zona = $("anuncio-fuente-tarde");
  if (!zona) { anunciar(texto); return; }
  zona.textContent = "";
  requestAnimationFrame(() => { zona.textContent = texto; });
}
function repintarAvisosTarde() {
  /* Avisos de pieza en sitio, sin reconstruir tarjetas (foco,
     gráficos y filtros intactos): se inserta o retira solo el
     <p data-aviso-tarde> de cada pieza afectada. */
  document.querySelectorAll("[data-pieza]").forEach((tarjeta) => {
    const pieza = piezaPorId(tarjeta.dataset.pieza);
    if (!pieza) return;
    const cuerpo = tarjeta.querySelector(".pieza-cuerpo");
    if (!cuerpo) return;
    const html = avisoTardePiezaHtml(pieza);
    const actual = cuerpo.querySelector("[data-aviso-tarde]");
    if (!html && actual) actual.remove();
    else if (html && !actual) {
      cuerpo.insertAdjacentHTML("afterbegin", html);
    } else if (html && actual && actual.outerHTML !== html) {
      actual.outerHTML = html;
    }
  });
}
function programarRelojLlegada() {
  if (temporizadorReloj) return;
  temporizadorReloj = setInterval(() => {
    const span = document.querySelector("[data-reloj-llegada]");
    if (!span) return;
    const arranque = arranqueActual();
    if (!arranque || !arranque.contexto) return;
    const nuevo = textoRelojLlegada(arranque.contexto);
    if (nuevo && span.textContent !== nuevo) {
      span.textContent = nuevo;
      span.setAttribute("aria-label", nuevo +
        ". Ver fuentes e historial de cargas");
    }
    /* Si una cadencia se cumple con el Dashboard
       abierto, chip y avisos nacen en este avance sin robar el
       foco: si el foco estaba en reloj/chip, vuelve a su
       equivalente tras repintar la cabecera. */
    const clave = claveTardeEnPantalla();
    if (tardeEnPantalla !== null && clave !== tardeEnPantalla) {
      const activo = document.activeElement;
      const selectorFoco = activo && activo.hasAttribute &&
        activo.hasAttribute("data-chip-tarde")
        ? "[data-chip-tarde]"
        : activo && activo.hasAttribute &&
          activo.hasAttribute("data-reloj-llegada")
          ? "[data-reloj-llegada]" : null;
      pintarContexto();
      repintarAvisosTarde();
      if (selectorFoco) {
        const destino = document.querySelector(selectorFoco) ||
          document.querySelector("[data-reloj-llegada]");
        if (destino) destino.focus({ preventScroll: true });
      }
      if (clave) {
        /* Cadencia cumplida con la
           pantalla abierta, mismo anuncio único con nombre
           y última hora buena en su región propia. */
        anunciarFuenteTardePendiente();
      }
    }
    tardeEnPantalla = clave;
  }, 30000);
}
