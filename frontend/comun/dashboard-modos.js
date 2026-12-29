"use strict";
/* Dashboard: panel guiado con tres modos de vista del mismo panel:
   taller (inspector al
   editar), historia (lectura en capítulos) y mando (alertas primero,
   densidad alta). Lienzo libre en rejilla de 12 columnas con imán
   suave (GridStack vendorizado), gráficos con ECharts vendorizado,
   sin CDN. Ver no es editar: la composición vive detrás de «Editar
   panel». Sesión de edición: sin guardado
   automático mientras se edita; deshacer solo vale dentro de la
   sesión actual y al guardar se cierra —para volver atrás después
   se restaura una versión pasada—. Salir de editar guarda y la
   vista normal no deja la sesión abierta. */
"use strict";
const PD = {
  panel: null,          // panel activo {id,nombre,definicion,guardado}
  proyectoId: null,     // proyecto al que pertenece el panel activo
  editando: false,
  seleccionada: null,   // id de pieza elegida
  rejilla: null,        // instancia GridStack
  graficos: [],         // instancias ECharts vivas
  historial: [],        // fotos anteriores (deshacer, solo sesión)
  rehacer: [],          // Fotos deshechas (rehacer, solo sesión)
  historialVista: [],   // vistas anteriores periodo/filtro
  deshaciendoVista: false, // deshacer vista no apila otra vista
  sucioSesion: false,   // cambios de la sesión aún sin guardar
  fotoInicialSesion: null, // definición+nombre al entrar/guardar
  blancoSinGuardar: false, // panel en blanco solo local
  panelAnteriorBlanco: null, // al que volver si se sale sin guardar
  // Guardados pendientes por proyecto+panel: editar otro panel u
  // otro proyecto nunca cancela el guardado pendiente del anterior.
  pendientes: new Map(),
  // Revisión de la última foto programada por proyecto+panel: una
  // foto vieja que falla no se reintenta si ya hay una más nueva.
  revisiones: new Map(),
  colaGuardado: Promise.resolve(),
  detalleEstado: new Map(), // filas pintadas + buscador/orden por pieza
  geoEstado: new Map(), // nivel y territorio elegido por pieza mapa
  geoFilas: new Map(), // agregación visible del mapa por pieza
  geoJsonCache: new Map(),
  filtrosAbiertos: new Set(), // desplegables de categoría abiertos
  rangoSinAplicar: new Map(), // texto tecleado en rango sin aplicar
  rangoDestinoFoco: null, // control pulsado al salir del rango
  detalleSeq: new Map(), // secuencia anti-respuestas viejas del detalle
  recalculoSeq: 0, // secuencia anti-respuestas viejas al filtrar
  actualizando: new Map(), // pieza -> secuencia que la marcó
  umbralEsqueletoHasta: 0, // Antes de esto no se enseña esqueleto
  umbralEsqueletoSeq: 0, // token anti-temporizador viejo del umbral
  cargaPiezasEnCurso: null, // {panelId, promesa} primera pintura en curso
  controlRecalculo: null, // AbortController del recálculo en curso
  compararModoPendiente: null, // modo elegido sin aplicar (no se guarda)
  compararAbierta: false, // ventana flotante de comparar (opción elegida)
  moviendoTeclado: false, // asa con flechas: la sincronización del gesto no duplica foto
  objetivoSinAplicar: undefined,
  columnaSinAplicar: undefined, // columna de otra categoría sin aplicar
  categoriaSinAplicar: undefined, // valor frente a, sin aplicar
  elegidaSinAplicar: undefined, // cifra de: "" resto, valor elegida
  compararErrorObjetivo: "", // texto en llano dentro de la ventana
  avisoFiltrosVisto: null, // clave ya anunciada (persistencia)
  avisoFiltrosSuprimir: false,
  menuAbiertoPor: null, // botón que abrió el menú visible
  menuAbiertoId: null,
  vistaExpandido: new Set(), // grupos/tabla desplegados (5 y «y N más»)
  vistaOrdenTabla: new Map(), // orden por cifra elegido en tabla
  vistaBuscarTabla: new Map(), // texto buscado en tabla por pieza
  vistaCalienteEstado: new Map(), // pieza -> {ok} del último refresco
  vistaCalienteTemporizador: null, // un temporizador por panel
};
/* «Actualizar ahora» en curso (sondeo) y acción pendiente
   del diálogo de contraseña/elección. Declarado arriba porque
   pintarBotonEjecutar lo lee antes de su bloque. */
let actualizacionEnCurso = null;
let confirmarActualizacionPendiente = null;
/* Paneles abiertos que deben
   repintar la verdad al terminar «Actualizar ahora», no quedarse
   con la de antes junto a las cifras nuevas. Detalle «Filas
   detrás» abierto: su vía de repintado (clausura de
   bajarAlDetalle). Flotante de procedencia: en qué modo está
   (historial de una salida o «De dónde sale» de una pieza), para
   repintar solo el historial y solo de la misma salida. */
let detalleCifraAbierto = null;
let flotanteProcedenciaModo = null;
/* Ventana de exportar (preparación, trabajando y
   cancelación de la generación del PDF). */
const exportacionPanel = {
  preparacion: null, trabajando: false, control: null,
  secuencia: 0, cierreAnunciado: false,
  nombrePrevisto: "", nombrePrevistoClave: "",
  nombrePrevistoSecuencia: 0, nombrePrevistoTemporizador: null,
  // Título recordable ya tapado por el servidor, con la
  // clave del nombre previsto al que pertenece; solo se guarda
  // en este equipo tras una exportación completada.
  tituloRecordable: "", tituloRecordableClave: "",
  // Retorno tras ir a «Qué promete ETLMaster» desde la ventana
  // Formato y título que se tenían, solo
  // para reabrir en el mismo panel; nada se guarda fuera.
  retornoCasa: null,
  piezaId: null, // Compartir/exportar acotado a un resultado
};
const MODOS = {
  panel: "Panel guiado",
  historia: "Historia (leer y compartir)",
  mando: "Centro de mando",
  taller: "Taller (inspector)",
};
/* Se pintan 8 y se cuentan las que de verdad se ven enteras
   (ajustarTotalesVisibles mide el DOM): con 3 fijas el detalle
   dejaba medio hueco en blanco a 1440 y «3 filas» parecía el
   detalle entero. */
const FILAS_DETALLE_VISIBLES = 8;

/* Foco visible de verdad: enfocar
   con preventScroll dejaba el foco fuera de viewport al
   terminar la guía (y=-520) y tras cruzar (y=938). Se enfoca
   y se trae a la vista con el desplazamiento justo (nearest:
   si ya se ve, la página no se mueve), respetando el
   scroll-padding de cabecera fija. */
function mantenerFocoEnViewport(elemento) {
  /* El repintado posterior al enfoque
     (gráfico del mapa, celda del lienzo al buscar en detalle)
     movía la pieza y el foco enfocado quedaba fuera de
     viewport (miga y=1813, buscador y=2353). Asentado el
     layout, si ese mismo elemento sigue enfocado y fuera, se
     trae al centro; si el foco ya se movió, no se roba. */
  if (!elemento || document.activeElement !== elemento ||
      typeof elemento.scrollIntoView !== "function") return;
  const caja = elemento.getBoundingClientRect();
  if (!caja.width && !caja.height) return;
  if (caja.bottom < 0 || caja.top > window.innerHeight ||
      caja.right < 0 || caja.left > window.innerWidth) {
    elemento.scrollIntoView({ block: "center",
      inline: "nearest", behavior: "instant" });
  }
}
function enfocarVisible(elemento) {
  if (!elemento || typeof elemento.focus !== "function") return;
  elemento.focus({ preventScroll: true });
  if (document.activeElement === elemento &&
      typeof elemento.scrollIntoView === "function") {
    /* Instantáneo y comprobado: en
       diálogos con scroll propio el ciclo Tab dejaba el foco
       fuera de viewport (radio de Exportar y=-392, campo tras
       crear aviso y=-186). Si tras el desplazamiento justo
       sigue fuera, se centra en su zona desplazable. */
    elemento.scrollIntoView({ block: "nearest",
      inline: "nearest", behavior: "instant" });
    const caja = elemento.getBoundingClientRect();
    if (caja.bottom < 0 || caja.top > window.innerHeight ||
        caja.right < 0 || caja.left > window.innerWidth ||
        caja.left < 0 || caja.right > window.innerWidth) {
      elemento.scrollIntoView({ block: "center",
        inline: "nearest", behavior: "instant" });
    }
    /* Y otra vez asentado el repintado que sigue al enfoque
bajar el mapa o reajustar la celda
       mueve la pieza después de enfocar. */
    requestAnimationFrame(() =>
      mantenerFocoEnViewport(elemento));
    setTimeout(() => mantenerFocoEnViewport(elemento), 400);
  }
}

/* Foco que no se pierde a BODY al repintar: se captura qué control tenía el foco dentro de la
   zona que se va a reconstruir y se devuelve al equivalente. */
function capturarFoco(zona) {
  const activo = document.activeElement;
  if (!zona || !activo || activo === document.body ||
      !zona.contains(activo)) return null;
  const datos = { ...activo.dataset };
  return { datos, id: activo.id || "", etiqueta: activo.tagName,
    ariaLabel: activo.getAttribute
      ? activo.getAttribute("aria-label") : null,
    valor: activo.value, texto: (activo.textContent || "").trim().slice(0, 80),
    /* Selección/cursor del campo de texto: al repintar se repone
       tal cual (Enter en el rango no mueve el
       cursor ni pierde lo seleccionado). */
    seleccion: typeof activo.selectionStart === "number"
      ? { inicio: activo.selectionStart, fin: activo.selectionEnd,
          direccion: activo.selectionDirection }
      : null };
}
function restaurarFoco(zona, capturado) {
  if (!zona || !capturado) return;
  if (document.activeElement && document.activeElement !== document.body &&
      zona.contains(document.activeElement)) return;
  let destino = null;
  /* La tarjeta misma tenía el foco y la zona es su sustituta
     (repintarPieza al recalcular la recién añadida): los
     candidatos son descendientes y nunca la encuentran, así
     que el foco caía a BODY. */
  if (capturado.datos.pieza && zona.dataset &&
      zona.dataset.pieza === capturado.datos.pieza &&
      zona.tabIndex >= 0) {
    destino = zona;
  }
  if (!destino && capturado.id) {
    destino = zona.querySelector("#" + CSS.escape(capturado.id));
  }
  if (!destino) {
    const claves = Object.keys(capturado.datos);
    const candidatos = zona.querySelectorAll(
      "button,input,select,summary,[tabindex]");
    /* El rango se repinta formateado («1000» -> «1.000»): casar
       por valor perdía el foco a BODY al aplicar con Enter
. Su dataset ya lo identifica sin ambigüedad. */
    const esRango = claves.includes("filtroRangoDesde") ||
      claves.includes("filtroRangoHasta");
    /* El «Ver» del mapa no casa por
       dataset genérico (casaba el «Ver» de la primera
       provincia del nivel nuevo); al bajar, el foco va a la
       miga del nivel al que se bajó, en la rama geoVer. */
    destino = capturado.datos.geoVer === undefined
      ? [...candidatos].find((nodo) =>
      nodo.tagName === capturado.etiqueta &&
      claves.every((clave) => nodo.dataset[clave] === capturado.datos[clave]) &&
      (esRango || capturado.etiqueta !== "INPUT" ||
        capturado.valor === undefined ||
        nodo.value === capturado.valor) &&
      (claves.length || (nodo.textContent || "").trim().slice(0, 80) === capturado.texto))
      : null;
    if (destino && esRango) capturado.valor = undefined;
  }
  if (!destino && capturado.datos.geoVer !== undefined) {
    /* «Ver» del mapa al bajar de nivel: en el nivel de datos los botones «Ver»
       desaparecen y no hay equivalente exacto; el foco va a
       la miga del nivel al que se bajó, dentro de la misma
       pieza, para seguir tabulando desde ahí y no desde BODY. */
    const tarjetaGeo = zona.dataset &&
        zona.dataset.pieza === capturado.datos.geoPieza
      ? zona
      : zona.querySelector('[data-pieza="' +
          CSS.escape(capturado.datos.geoPieza || "") + '"]');
    if (tarjetaGeo) {
      /* A municipios, la miga actual
         (la provincia); a provincias, la miga de la comunidad,
         que es su nivel. Visible en viewport por enfocarVisible
         de quien restaura. */
      destino = tarjetaGeo.querySelector("[data-geo-actual]") ||
        tarjetaGeo.querySelector(
          '[data-geo-nivel="provincia"]') ||
        tarjetaGeo.querySelector('[data-geo-nivel="comunidad"]');
    }
  }
  if (!destino && capturado.ariaLabel) {
    /* Equivalente por nombre dentro de la misma pieza: el
       índice de «Filtrar» en el mapa cambia al recortarse y
       el dataset ya no casa, pero «Filtrar por Sevilla» sigue
       ahí; sin esto el respaldo dejaba el foco en la tarjeta
       y se perdía el botón exacto que ya devolvía. */
    for (const valor of Object.values(capturado.datos)) {
      if (!valor) continue;
      const tarjeta = zona.dataset && zona.dataset.pieza === valor
        ? zona
        : zona.querySelector('[data-pieza="' +
            CSS.escape(valor) + '"]');
      if (!tarjeta) continue;
      destino = [...tarjeta.querySelectorAll(
        "button,input,select,summary,[tabindex]")].find((nodo) =>
        nodo.getAttribute("aria-label") === capturado.ariaLabel);
      if (destino) break;
    }
  }
  if (!destino) {
    /* La tarjeta misma tenía el foco, o un control que nombra
       su pieza y ya no existe tras repintar:
       Ctrl+S guardando y Ctrl+Z deshaciendo repintan el
       lienzo y los candidatos son descendientes, así que la
       tarjeta sustituta nunca casaba y el foco caía a BODY.
       Respaldo último: la tarjeta de esa pieza, si sigue en
       la zona. Solo actúa cuando hoy se perdería el foco. */
    for (const valor of Object.values(capturado.datos)) {
      if (!valor) continue;
      const tarjeta = zona.dataset && zona.dataset.pieza === valor
        ? zona
        : zona.querySelector('[data-pieza="' +
            CSS.escape(valor) + '"]');
      if (tarjeta && tarjeta.tabIndex >= 0) {
        destino = tarjeta;
        break;
      }
    }
  }
  if (destino) {
    if (capturado.valor !== undefined && destino.value !== undefined &&
        destino.tagName === "INPUT" && destino.type !== "checkbox") {
      destino.value = capturado.valor;
    }
    /* Devolver el foco sin traerlo
       a la vista dejaba el foco fuera de viewport tras cruzar
       con Enter (y=1440 con la vista arriba). Nearest: si ya
       se ve entero, la página no se mueve. */
    enfocarVisible(destino);
    if (capturado.seleccion && destino.setSelectionRange) {
      try {
        destino.setSelectionRange(capturado.seleccion.inicio,
          capturado.seleccion.fin, capturado.seleccion.direccion);
      } catch (e) { /* campo sin selección posible: foco basta */ }
    }
  }
}
function enlazarActivacion(boton, accion) {
  /* Ratón, Enter y Espacio activan una sola vez: keydown actúa
     y marca el gesto para que el clic sintético de teclado no
     lo repita (en un cruce, repetir lo quitaría). El clic
     programático sin tecla previa sí actúa: detail 0 no
     distingue teclado de programa. */
  boton.addEventListener("click", (evento) => {
    if (boton.dataset.activadoPorTeclado) {
      delete boton.dataset.activadoPorTeclado;
      return;
    }
    accion(evento);
  });
  boton.addEventListener("keydown", (evento) => {
    if (evento.key === "Enter" || evento.key === " ") {
      evento.preventDefault();
      boton.dataset.activadoPorTeclado = "1";
      setTimeout(() => {
        delete boton.dataset.activadoPorTeclado;
      }, 400);
      accion(evento);
    }
  });
}
function nombreLegible(nombre) {
  /* Nombre de columna en lenguaje de negocio: la cabecera del detalle decía «importe_eur» y
     «categoria_con_nombre_muy_largo». El crudo sigue en
     procedencia y en el title de la cabecera. */
  let partes = String(nombre || "").toLowerCase()
    .normalize("NFD").replace(/[\u0300-\u036f]/g, "")
    .split("_").filter(Boolean);
  if (partes.length > 1 && ["id", "cod", "codigo"].includes(partes[0])) {
    partes = partes.slice(1);
  }
  if (partes.length > 1 &&
      ["id", "cod", "codigo", "eur", "euro", "euros"]
        .includes(partes[partes.length - 1])) {
    partes = partes.slice(0, -1);
  }
  const acentos = { anio: "año", ano: "año", categoria: "categoría",
    region: "región", telefono: "teléfono", direccion: "dirección",
    poblacion: "población", numero: "número", codigo: "código" };
  if (partes.length && partes[partes.length - 1] === "pct") {
    const resto = partes.slice(0, -1)
      .map((parte) => acentos[parte] || parte).join(" ");
    return resto ? resto + " (%)" : "%";
  }
  if (partes.length && partes[0] === "pct") {
    const resto = partes.slice(1)
      .map((parte) => acentos[parte] || parte).join(" ");
    return resto ? "% de " + resto : "%";
  }
  const llano = partes.map((parte) => acentos[parte] || parte).join(" ");
  return llano ? llano[0].toUpperCase() + llano.slice(1)
    : String(nombre || "");
}
function nombreOrdenLlano(nombre) {
  /* «ordenado por importe», nunca «importe_eur»: el crudo sigue en title y procedencia. */
  const llano = nombreLegible(nombre);
  return llano ? llano[0].toLowerCase() + llano.slice(1) : llano;
}
function nombreDistinguible(texto, maximo) {
  /* Nombre largo acortado por el medio:
     truncar por la derecha dejaba dos categorías idénticas
     («Categoría extraordinariamente…») sin el número final que
     las distingue. Se conserva la cola de palabras finales y
     el nombre entero sigue en title/aria/tabla exacta. */
  const limpio = String(texto ?? "");
  const tope = maximo || 36;
  if (limpio.length <= tope) return limpio;
  const palabras = limpio.split(/\s+/).filter(Boolean);
  let cola = "";
  for (let i = palabras.length - 1; i >= 0; i -= 1) {
    const candidata = palabras[i] + (cola ? " " + cola : "");
    if (candidata.length > 16) break;
    cola = candidata;
  }
  if (!cola || cola.length >= tope - 8) {
    return limpio.slice(0, tope - 1).trimEnd() + "…";
  }
  const cabeza = limpio.slice(0, tope - cola.length - 2).trimEnd();
  return cabeza + "… " + cola;
}
function definicion() { return PD.panel.definicion; }
function piezas() { return definicion().piezas || []; }
function piezaPorId(id) { return piezas().find((p) => p.id === id) || null; }
function informeDe(pieza) {
  const informes = (estado.dashboard && estado.dashboard.informes) || [];
  return informes.find((i) => i.id === pieza.informe_id) || null;
}
function rutaPaneles(proyectoId) {
  return "/api/proyectos/" +
    encodeURIComponent(proyectoId || estado.proyectoId) +
    "/dashboard/paneles";
}

/* ---------- Sesión de edición, guardado y deshacer ---------- */
function marcarGuardadoPanel(texto) {
  const zona = $("dashboard-guardado");
  if (zona) zona.textContent = texto;
}
function cerrarDialogosDashboard() {
  /* Ningún modal del dashboard sobrevive a salir de edición ni
     tapa la vista ampliada: el de versiones quedaba abierto
     tras «Salir sin guardar». */
  document.querySelectorAll(
    "#dialogo-historial-panel, #dialogo-catalogo-dashboard, " +
    "#dialogo-plantillas-panel, #dialogo-modificar-pieza, " +
    "#dialogo-detalle-cifra, #dialogo-salir-sin-guardar, " +
    "#dialogo-exportar-panel, " +
    "#dialogo-aviso-editor, " +
    "#dialogo-centro-avisos")
    .forEach((dialogo) => { if (dialogo.open) dialogo.close(); });
  if (exportacionPanel.control) exportacionPanel.control.abort();
  const procedencia = $("dashboard-procedencia-flotante");
  if (procedencia) procedencia.hidden = true;
  flotanteProcedenciaModo = null;
}
function abrirDialogoDashboard(dialogo, abridorExacto) {
  /* Un solo modal del dashboard a la vez:
     Modificar y Versiones se apilaban y al cerrar uno el otro
     seguía debajo. Abrir uno cierra los demás. */
  if (!dialogo) return;
  /* El retorno exacto también a la
     vista. Al cerrar, si el foco quedó en quien abrió o cayó
     a BODY y quien abrió sigue visible, se trae a viewport
     sin necesitar el siguiente Tab; si otra pieza ya puso el
     foco en su sitio (añadir, «Editar ▾» al salir, restaurar
     repintando) no se roba, y con otro modal abierto tampoco
     se enfoca detrás de él. */
  /* Quien abre tras un await
     (historial) captura su botón antes de esperar; si no,
     el retorno caía en «Añadir una pieza». */
  const abridor = abridorExacto &&
      abridorExacto !== document.body
    ? abridorExacto
    : document.activeElement &&
      document.activeElement !== document.body
      ? document.activeElement : null;
  /* Quien abrió desde un menú (historial desde «Editar ▾»)
     queda oculto al cerrarse el menú: el retorno exacto
     posible es el botón del menú, nunca BODY. */
  if (abridor) dialogo._focoAbridor = abridor;
  if (!dialogo.dataset.retornoVisibleEnlazado) {
    dialogo.dataset.retornoVisibleEnlazado = "1";
    dialogo.addEventListener("close", () => {
      const destino = dialogo._focoAbridor;
      dialogo._focoAbridor = null;
      if (!destino) return;
      /* El retorno no espera a un
         frame de pintado (en Chromium headless el rAF puede
         no llegar y el foco quedaba en BODY tras Escape en
         historial); asentado el cierre, si nadie puso el foco
         en su sitio, vuelve a quien abrió. */
      setTimeout(() => {
        if (document.querySelector("dialog:modal")) return;
        const activo = document.activeElement;
        /* Solo se respeta un foco
           visible fuera del diálogo cerrado. Un foco que
           quedó dentro del diálogo ya cerrado o sobre el
           abridor oculto del menú no está «puesto»: leerlo
           como puesto dejaba BODY tras Escape en «Restaurar
           una versión pasada». */
        if (activo && activo !== document.body &&
            activo !== destino && !dialogo.contains(activo) &&
            esVisibleParaFoco(activo)) return;
        const retorno = destinoRetornoDialogo(destino);
        if (retorno) enfocarVisible(retorno);
        else {
          /* Abridor ya inexistente
             (repintado) no deja el foco en BODY: respaldo
             visible de la barra del panel. */
          devolverFocoSinCaerEnBody(destino, null);
        }
      });
    });
  }
  cerrarDialogosDashboard();
  /* Ningún menú queda abierto detrás del modal (Extra). */
  if (typeof cerrarMenus === "function") cerrarMenus();
  if (!dialogo.open) dialogo.showModal();
}
function limpiarAvisoCopia() {
  /* El aviso «Copia creada…» muere cuando la copia ya no está
     (deshacer, salir sin guardar): obsoleto no se queda. */
  const caja = $("mensaje-informes");
  if (caja && /Copia creada/i.test(caja.textContent)) {
    caja.textContent = "";
    caja.className = "mensaje";
  }
}
function fotoSesion() {
  return JSON.stringify({ nombre: PD.panel.nombre,
    definicion: definicion() });
}
function pintarEstadoSesion() {
  const zona = $("dashboard-estado-sesion");
  if (zona) {
    zona.textContent = PD.sucioSesion
      ? "● Cambios sin guardar en esta sesión"
      : "✓ Sin cambios sin guardar";
    zona.classList.toggle("sin-guardar", PD.sucioSesion);
  }
  if (PD.editando) {
    marcarGuardadoPanel(PD.sucioSesion
      ? "Sin guardar: pulsa «Guardar» o «Guardar y salir»"
      : "Guardado");
  }
  actualizarDeshacer();
}
function marcarSucioSesion() {
  if (!PD.editando) return;
  /* El blanco local aún no existe en la API: sucio hasta guardar,
     aunque su foto no cambie. */
  PD.sucioSesion = PD.blancoSinGuardar ||
    fotoSesion() !== PD.fotoInicialSesion;
  pintarEstadoSesion();
}
function cerrarDeshacerSesion() {
  /* Al guardar, deshacer ya no vuelve atrás: la foto inicial pasa
     a ser lo guardado y el historial de la sesión se vacía. Para
     volver a un estado anterior, restaurar una versión pasada. */
  PD.historial = []; PD.rehacer = [];
  PD.sucioSesion = false;
  if (PD.panel) PD.fotoInicialSesion = fotoSesion();
  // El aviso verde de «sin guardar» muere al guardar: seguir
  // enseñándolo tras Guardar y salir era un aviso obsoleto.
  const caja = $("mensaje-informes");
  if (caja && /sin guardar/i.test(caja.textContent)) {
    caja.textContent = "";
    caja.className = "mensaje";
  }
  pintarEstadoSesion();
}
function fotoParaDeshacer() {
  /* Historial interno, solo Deshacer/Rehacer
     visibles y repetibles. La foto lleva nombre + definición
     (renombrar el panel también se deshace y las cuentas de
     «sin guardar» cuadran). Un gesto nuevo tras deshacer vacía
     Rehacer: el futuro deshecho no resucita.*/
  if (!PD.editando) return;
  PD.historial.push(fotoSesion());
  if (PD.historial.length > 50) PD.historial.shift();
  PD.rehacer = [];
  actualizarDeshacer();
}
function restaurarFotoSesion(foto) {
  const datos = JSON.parse(foto);
  if (datos && datos.definicion) {
    PD.panel.nombre = datos.nombre;
    PD.panel.definicion = datos.definicion;
    const campoNombre = $("dashboard-nombre-panel");
    if (campoNombre) campoNombre.value = datos.nombre || "";
  } else {
    PD.panel.definicion = datos;
  }
  limpiarAvisoCopia();
  pintarContexto();
  pintarPropuestas();
  pintarLienzoPanel();
  if (!document.activeElement ||
      document.activeElement === document.body ||
      !esVisibleParaFoco(document.activeElement)) {
    const destino = [$("dashboard-rehacer"), $("dashboard-deshacer")]
      .find((b) => b && !b.disabled) ||
      document.querySelector("#dashboard-lienzo [data-pieza]") ||
      $("dashboard-anadir");
    if (destino) destino.focus({ preventScroll: true });
  }
  marcarSucioSesion();
}
function descripcionVista(filtros, interaccion) {
  /* En llano, qué vista es: periodo, filtros, cruce y
     comparación puestos; sin nada, todo el periodo. */
  const puestos = [];
  for (const filtro of filtros || []) {
    const datos = filtro.datos || {};
    if (datos.tipo_filtro === "periodo") {
      if (!datos.seleccion || datos.seleccion === "todo") continue;
      const opcion = (datos.opciones || []).find((o) =>
        String(o.valor) === String(datos.seleccion));
      puestos.push("periodo " + (datos.seleccion === "ultimo"
        ? "último" : opcion ? opcion.etiqueta : datos.seleccion));
    } else if (datos.tipo_filtro === "categoria" &&
        Array.isArray(datos.seleccion) && datos.seleccion.length) {
      puestos.push(String(filtro.titulo || "filtro").toLowerCase() +
        " = " + datos.seleccion.join(", "));
    } else if (datos.tipo_filtro === "rango" && datos.seleccion &&
        (datos.seleccion.desde !== null &&
          datos.seleccion.desde !== undefined ||
         datos.seleccion.hasta !== null &&
          datos.seleccion.hasta !== undefined)) {
      puestos.push(String(filtro.titulo || "filtro").toLowerCase() +
        (datos.seleccion.desde !== null &&
          datos.seleccion.desde !== undefined
          ? " desde " + formatoNumeroEspanol(datos.seleccion.desde)
          : "") +
        (datos.seleccion.hasta !== null &&
          datos.seleccion.hasta !== undefined
          ? " hasta " + formatoNumeroEspanol(datos.seleccion.hasta)
          : ""));
    }
  }
  const cruce = interaccion && interaccion.cruce;
  if (cruce) {
    puestos.push(String(cruce.columna).replaceAll("_", " ") +
      " = " + (cruce.etiqueta || cruce.valor) +
      (cruce.excluir ? " (el resto)" : ""));
  }
  const comparacion = interaccion && interaccion.comparacion;
  if (comparacion && comparacion.modo === "categoria" &&
      comparacion.valor) {
    puestos.push("comparar frente a " + comparacion.valor);
  } else if (comparacion && comparacion.modo === "objetivo" &&
      comparacion.objetivo !== null &&
      comparacion.objetivo !== undefined) {
    puestos.push("comparar contra el objetivo " +
      formatoNumeroEspanol(comparacion.objetivo));
  }
  return puestos.length ? puestos.join("; ")
    : "todo el periodo, sin filtros";
}
function vistaDeshacible() {
  if (!PD.panel) return null;
  for (let i = PD.historialVista.length - 1; i >= 0; i -= 1) {
    const entrada = PD.historialVista[i];
    if (entrada.proyectoId === estado.proyectoId &&
        entrada.panelId === PD.panel.id) return entrada;
  }
  return null;
}
function actualizarDeshacer() {
  const boton = $("dashboard-deshacer");
  if (!boton) return;
  const botonRehacer = $("dashboard-rehacer");
  if (PD.editando) {
    boton.disabled = !PD.historial.length;
    boton.textContent = "Deshacer";
    boton.title = PD.historial.length
      ? "Deshacer el último gesto de esta sesión de edición; " +
        "púlsalo otra vez para deshacer el anterior (Ctrl+Z)"
      : "Sin gestos que deshacer en esta sesión de edición (Ctrl+Z)";
    boton.setAttribute("aria-label", boton.title);
    if (botonRehacer) {
      botonRehacer.disabled = !PD.rehacer.length;
      botonRehacer.title = PD.rehacer.length
        ? "Rehacer el gesto deshecho; púlsalo otra vez para " +
          "rehacer el siguiente (Ctrl+Y o Ctrl+Mayús+Z)"
        : "Sin gestos que rehacer: Rehacer devuelve lo que " +
          "Deshacer quitó en esta sesión (Ctrl+Y)";
      botonRehacer.setAttribute("aria-label", botonRehacer.title);
    }
    return;
  }
  if (botonRehacer) {
    /* Fuera de edición Rehacer va apagado en su sitio, dicho:
       solo rehace gestos de la sesión de edición. */
    botonRehacer.disabled = true;
    botonRehacer.title = "Rehacer solo vale editando: devuelve " +
      "gesto a gesto lo que Deshacer quitó en la sesión (Ctrl+Y)";
    botonRehacer.setAttribute("aria-label", botonRehacer.title);
  }
  const entrada = vistaDeshacible();
  if (entrada) {
    boton.disabled = false;
    boton.textContent = "Deshacer: volver a " + entrada.etiqueta;
    boton.title = "Deshacer el último cambio de periodo, un " +
      "filtro o un cruce y volver a " + entrada.etiqueta +
      " (Ctrl+Z)";
    boton.setAttribute("aria-label", boton.title);
  } else {
    boton.disabled = true;
    boton.textContent = "Deshacer";
    boton.title = "Deshace el último cambio de periodo, un " +
      "filtro o un cruce; la composición guardada no la " +
      "deshace: para eso, restaura una versión pasada " +
      "desde «Editar panel» (Ctrl+Z)";
    boton.setAttribute("aria-label", boton.title);
  }
}
function deshacer() {
  if (!PD.editando) {
    const entrada = vistaDeshacible();
    if (!entrada) {
      anunciar("No hay cambio de periodo, filtro o cruce que " +
        "deshacer. La composición guardada no se deshace así: " +
        "para volver a un estado guardado, restaura una " +
        "versión pasada desde «Editar panel».");
      return;
    }
    PD.historialVista.splice(
      PD.historialVista.indexOf(entrada), 1);
    PD.deshaciendoVista = true;
    actualizarDeshacer();
    const promesa = aplicarInteraccion((def) => {
      def.filtros = JSON.parse(JSON.stringify(entrada.filtros));
      def.arranque = def.arranque || {};
      if (entrada.interaccion) {
        def.arranque.interaccion = JSON.parse(
          JSON.stringify(entrada.interaccion));
      } else {
        delete def.arranque.interaccion;
      }
    }, afectadasArranque(null),
    "Deshecho: vuelves a " + entrada.etiqueta);
    return Promise.resolve(promesa).then((resultado) => {
      PD.deshaciendoVista = false;
      if (resultado === false) {
        // No se pudo volver: la vista sigue deshacible.
        PD.historialVista.push(entrada);
      }
      actualizarDeshacer();
      return resultado;
    });
  }
  const anterior = PD.historial.pop();
  if (!anterior) {
    anunciar("No hay más gestos que deshacer en esta sesión " +
      "de edición.");
    return;
  }
  PD.rehacer.push(fotoSesion());
  if (PD.rehacer.length > 50) PD.rehacer.shift();
  restaurarFotoSesion(anterior);
  actualizarDeshacer();
  anunciar("Cambio deshecho dentro de esta sesión de edición." +
    (PD.historial.length
      ? " Deshacer otra vez quita el gesto anterior; Rehacer " +
        "lo devuelve."
      : " Ya estás en la composición de al entrar en edición."));
}
function rehacer() {
  /* Rehacer devuelve gesto a gesto lo deshecho, sin
     guardar solo, sin ejecutar y sin traer fuentes: restaura
     la composición y la cifra se recompone del resultado
     vigente, como al deshacer. */
  if (!PD.editando) {
    anunciar("Rehacer solo vale editando: entra en «Editar» y " +
      "devuelve gesto a gesto lo que Deshacer quitó.");
    return;
  }
  const siguiente = PD.rehacer.pop();
  if (!siguiente) {
    anunciar("No hay gestos que rehacer en esta sesión de edición.");
    return;
  }
  PD.historial.push(fotoSesion());
  if (PD.historial.length > 50) PD.historial.shift();
  restaurarFotoSesion(siguiente);
  actualizarDeshacer();
  anunciar("Cambio rehecho dentro de esta sesión de edición." +
    (PD.rehacer.length
      ? " Rehacer otra vez devuelve el siguiente gesto."
      : ""));
}
function claveGuardado(proyectoId, panelId) {
  return String(proyectoId) + "|" + String(panelId);
}
function programarGuardado(motivo, silencioso) {
  if (!PD.panel) return;
  if (PD.editando) {
    // Sin guardado automático en la sesión: se guarda al pulsar
    // «Guardar» / «Guardar y salir» (o una acción del servidor).
    marcarSucioSesion();
    return;
  }
  /* Silencioso: memoria de la guía al abrir/saltar, sin
     «Guardando…/Guardado» encubierto sin acción. */
  if (!silencioso) marcarGuardadoPanel("Guardando…");
  /* Foto del panel Y del proyecto al programar, con temporizador
     propio por proyecto+panel: cambiar de panel o de proyecto y
     editar allí no cancela ni desvía este guardado. */
  const clave = claveGuardado(estado.proyectoId, PD.panel.id);
  const revision = (PD.revisiones.get(clave) || 0) + 1;
  PD.revisiones.set(clave, revision);
  const entrada = {
    panel: JSON.parse(JSON.stringify(PD.panel)),
    proyectoId: estado.proyectoId,
    motivo: motivo || "Guardado",
    silencioso: Boolean(silencioso),
    temporizador: null,
    clave,
    revision,
  };
  const anterior = PD.pendientes.get(clave);
  if (anterior) clearTimeout(anterior.temporizador);
  entrada.temporizador = setTimeout(() => {
    PD.pendientes.delete(clave);
    encolarGuardado(entrada);
  }, 600);
  PD.pendientes.set(clave, entrada);
}
function encolarGuardado(entrada) {
  // Cola en serie: dos guardados nunca se pisan en el servidor.
  PD.colaGuardado = PD.colaGuardado.then(() => guardar(entrada));
  return PD.colaGuardado;
}
async function vaciarGuardados() {
  /* Antes de duplicar, copiar, borrar o restaurar: lo pendiente se
     guarda primero, para que la acción del servidor parta de la
     composición que la persona está viendo. Si mientras un guardado
     está en curso se sigue editando, esa edición también se vacía:
     se repite hasta que no queda nada pendiente ni en la cola. */
  for (let vuelta = 0; vuelta < 100; vuelta += 1) {
    const entradas = [...PD.pendientes.values()];
    PD.pendientes.clear();
    for (const entrada of entradas) {
      clearTimeout(entrada.temporizador);
      encolarGuardado(entrada);
    }
    const cola = PD.colaGuardado;
    const ok = await cola;
    if (ok === false) return false;
    if (!PD.pendientes.size && PD.colaGuardado === cola) return true;
  }
  return true;
}
function fusionarEdiciones(base, local, respuesta) {
  /* Ediciones hechas mientras una acción del servidor (duplicar,
     restaurar) estaba en curso: se aplican sobre su respuesta en
     vez de perderse al adoptarla. Lo que la acción añadió y no
     estaba en la base (la pieza duplicada) se conserva. */
  const fusionado = JSON.parse(JSON.stringify(respuesta));
  if (local.nombre !== base.nombre) fusionado.nombre = local.nombre;
  const defBase = base.definicion || {};
  const defLocal = local.definicion || {};
  const defFusion = fusionado.definicion;
  if (defLocal.modo_vista !== defBase.modo_vista) {
    defFusion.modo_vista = defLocal.modo_vista;
  }
  if (defLocal.zoom !== defBase.zoom) defFusion.zoom = defLocal.zoom;
  /* Filtros/comparación cambiados mientras guardaba no se pierden
     al adoptar la respuesta (guardar conserva el periodo). */
  if (JSON.stringify((defLocal.arranque || {}).interaccion || null) !==
      JSON.stringify((defBase.arranque || {}).interaccion || null)) {
    defFusion.arranque = defFusion.arranque || {};
    defFusion.arranque.interaccion = JSON.parse(JSON.stringify(
      (defLocal.arranque || {}).interaccion || {}));
  }
  for (const campo of ["piezas", "filtros"]) {
    const enBase = new Map((defBase[campo] || []).map((p) => [p.id, p]));
    const enLocal = new Map((defLocal[campo] || []).map((p) => [p.id, p]));
    const salida = [];
    for (const pieza of defFusion[campo] || []) {
      if (enBase.has(pieza.id) && !enLocal.has(pieza.id)) continue;
      const editada = enLocal.get(pieza.id);
      salida.push(editada &&
        JSON.stringify(editada) !== JSON.stringify(enBase.get(pieza.id))
        ? JSON.parse(JSON.stringify(editada)) : pieza);
    }
    for (const pieza of defLocal[campo] || []) {
      if (!enBase.has(pieza.id) &&
          !salida.some((p) => p.id === pieza.id)) {
        salida.push(JSON.parse(JSON.stringify(pieza)));
      }
    }
    defFusion[campo] = salida;
  }
  return fusionado;
}
function adoptarRespuestaServidor(base, clave, revision, respuesta) {
  if ((PD.revisiones.get(clave) || 0) === revision) {
    PD.panel = respuesta;
    return;
  }
  // Se editó mientras la acción esperaba: la foto pendiente de esa
  // edición no conoce la respuesta (p. ej. la pieza duplicada) y la
  // pisaría; se cancela y se guarda la composición fusionada.
  const pendiente = PD.pendientes.get(clave);
  if (pendiente) {
    clearTimeout(pendiente.temporizador);
    PD.pendientes.delete(clave);
  }
  PD.panel = fusionarEdiciones(base, PD.panel, respuesta);
  // En edición no hay autosave: queda como cambio sin guardar de
  // la sesión; fuera de edición se guarda como antes.
  programarGuardado("Conservar ediciones hechas mientras guardaba");
}
function detalleErrorLlano(error) {
  /* Sin texto técnico crudo:
     «Failed to fetch» no le dice nada a nadie, igual que ya
     se cerró en recalcular y detalle. Solo se
     enseña el detalle llano de un rechazo del servidor
     (4xx, redactado para la persona); sin respuesta o con
     fallo del servidor se dice en llano qué comprobar. */
  return error && error.estadoHttp && error.estadoHttp < 500
    ? error.message
    : "la aplicación no ha respondido. Comprueba que sigue " +
      "en marcha en este equipo y vuelve a intentarlo.";
}
async function guardarSesion(motivo) {
  /* Guardar de verdad la sesión: persiste y cierra el deshacer. */
  if (!PD.panel) return false;
  let ok = await vaciarGuardados();
  if (ok && (PD.sucioSesion || !PD.panel.guardado)) {
    const clave = claveGuardado(estado.proyectoId, PD.panel.id);
    ok = await encolarGuardado({
      panel: JSON.parse(JSON.stringify(PD.panel)),
      proyectoId: estado.proyectoId,
      motivo: motivo || "Guardar sesión de edición",
      temporizador: null,
      clave,
      revision: PD.revisiones.get(clave) || 0,
    });
  }
  if (ok) cerrarDeshacerSesion();
  return ok;
}
async function asegurarPanelGuardado() {
  // Una acción del servidor (duplicar panel, copiar, componer,
  // aceptar propuesta) parte de lo que se ve: si la sesión tiene
  // cambios, se guardan antes y el deshacer de la sesión se cierra.
  if (PD.editando && PD.sucioSesion) return guardarSesion();
  let ok = await vaciarGuardados();
  if (ok && PD.panel && !PD.panel.guardado) {
    const clave = claveGuardado(estado.proyectoId, PD.panel.id);
    ok = await encolarGuardado({
      panel: JSON.parse(JSON.stringify(PD.panel)),
      proyectoId: estado.proyectoId,
      motivo: "Guardar panel",
      temporizador: null,
      clave,
      revision: PD.revisiones.get(clave) || 0,
    });
  }
  return ok;
}
function actualizarCachePaneles(guardado, proyectoId, idAnterior) {
  if (proyectoId !== estado.proyectoId || !estado.dashboard) return;
  const paneles = estado.dashboard.paneles || (estado.dashboard.paneles = []);
  let indice = paneles.findIndex((p) => p.id === guardado.id);
  if (indice < 0 && idAnterior && idAnterior !== guardado.id) {
    // El «Resumen» virtual (por-defecto) nace con id real al
    // guardarse tras la guía: su pestaña se sustituye, no se
    // duplica en dos «Resumen».
    indice = paneles.findIndex((p) => p.id === idAnterior);
  }
  const copia = JSON.parse(JSON.stringify(guardado));
  if (indice >= 0) paneles[indice] = copia; else paneles.push(copia);
}
async function guardar(entrada) {
  const panel = entrada.panel;
  const proyectoId = entrada.proyectoId;
  try {
    let guardado;
    if (!panel.guardado) {
      guardado = await apiJson(rutaPaneles(proyectoId), "POST", {
        nombre: panel.nombre, definicion: panel.definicion,
      });
      // El panel por defecto nace con id real: las fotos pendientes
      // del mismo panel apuntan ya a ese id, no crean otro panel.
      for (const pendiente of PD.pendientes.values()) {
        if (pendiente.proyectoId === proyectoId &&
            pendiente.panel.id === panel.id) {
          pendiente.panel.id = guardado.id;
          pendiente.panel.guardado = true;
        }
      }
      if (PD.panel && PD.panel.id === panel.id &&
          PD.proyectoId === proyectoId &&
          proyectoId === estado.proyectoId) {
        PD.panel.id = guardado.id;
        PD.panel.guardado = true;
      }
    } else {
      guardado = await apiJson(
        rutaPaneles(proyectoId) + "/" + encodeURIComponent(panel.id), "PUT",
        { nombre: panel.nombre, definicion: panel.definicion,
          motivo: entrada.motivo });
    }
    actualizarCachePaneles(guardado, proyectoId, panel.id);
    if (PD.blancoSinGuardar && proyectoId === estado.proyectoId) {
      /* El blanco ya existe en la API: deja de ser solo local. */
      PD.blancoSinGuardar = false;
      PD.panelAnteriorBlanco = null;
    }
    const esActivo = PD.panel && PD.panel.id === guardado.id &&
      PD.proyectoId === proyectoId && proyectoId === estado.proyectoId;
    if (esActivo) {
      const localIgualAFoto =
        PD.panel.nombre === panel.nombre &&
        JSON.stringify(definicion()) === JSON.stringify(panel.definicion);
      const soloFiltrosDifieren = !localIgualAFoto && (() => {
        const sinFiltros = (def) => {
          const copia = JSON.parse(JSON.stringify(def || {}));
          copia.filtros = (copia.filtros || []).map((f) => {
            const limpio = { ...f };
            limpio.datos = { ...(f.datos || {}) };
            delete limpio.datos.seleccion;
            return limpio;
          });
          if (copia.arranque) delete copia.arranque.interaccion;
          return JSON.stringify(copia);
        };
        return PD.panel.nombre === panel.nombre &&
          sinFiltros(definicion()) === sinFiltros(panel.definicion);
      })();
      if (localIgualAFoto || soloFiltrosDifieren) {
        if (soloFiltrosDifieren) {
          const filtrosLocales = JSON.parse(JSON.stringify(
            definicion().filtros || []));
          const interaccionLocal = JSON.parse(JSON.stringify(
            (definicion().arranque || {}).interaccion || {}));
          guardado.definicion.filtros = filtrosLocales;
          guardado.definicion.arranque = guardado.definicion.arranque || {};
          guardado.definicion.arranque.interaccion = interaccionLocal;
          if (PD.editando) marcarSucioSesion();
        }
        // Sin ediciones nuevas: se adopta lo normalizado por el
        // servidor y se repinta si la normalización cambió algo
        // (p. ej. el formato de una cifra): lo que se lee es lo
        // guardado, no el formateado local provisional. Las
        // cifras de arranque que la respuesta trae recalculadas
        // no cuentan: al filtrar, el autosave llegaba antes que
        // el recálculo y repintaba el lienzo entero —la pieza
        // manual incluida— contra el «resto sin parpadeo» del
        // Esas cifras las repinta el recálculo
        // solo en las afectadas.
        const sinCifrasArranque = (def) => {
          const copia = JSON.parse(JSON.stringify(def || {}));
          for (const pieza of copia.piezas || []) {
            const receta = (pieza.opciones &&
              pieza.opciones.arranque) || {};
            if (receta.rol) delete pieza.datos;
          }
          return JSON.stringify(copia);
        };
        const normalizadoDifiere =
          sinCifrasArranque(guardado.definicion) !==
          sinCifrasArranque(panel.definicion);
        PD.panel = guardado;
        if (normalizadoDifiere) pintarLienzoPanel();
      }
      // Si se siguió editando mientras guardaba, lo local manda y su
      // propio guardado pendiente lo persiste; nunca se re-guarda una
      // foto vieja encima de una edición posterior.
      pintarPestanas();
    }
    /* Al guardar por fin, el aviso de error anterior se va:
       quedarse decía «no se ha podido» con el panel ya
       guardado. */
    if (PD.errorGuardado) {
      PD.errorGuardado = false;
      mensaje("mensaje-informes", "", "exito");
    }
    if (!entrada.silencioso) {
      /* El guardado de filtros es automático y se dice: nada de
         un «Guardado» a secas que parezca pedido. */
      const esFiltros = String(entrada.motivo || "")
        .startsWith("Recordar periodo");
      marcarGuardadoPanel((esFiltros
        ? "Guardado automático de filtros · " : "Guardado · ") +
        new Date().toLocaleTimeString("es-ES",
          { timeZone: "Europe/Madrid", hour: "2-digit",
            minute: "2-digit" }));
    }
    return true;
  } catch (error) {
    // Una foto ya superada por otra más nueva del mismo panel no se
    // reintenta: la nueva lleva la composición completa y reintentar
    // la vieja pisaría ediciones posteriores (o una duplicada).
    if (entrada.clave &&
        (PD.revisiones.get(entrada.clave) || 0) > entrada.revision) {
      return true;
    }
    // El guardado fallido vuelve a pendientes: no se pierde en
    // silencio y la siguiente acción lo reintenta antes de seguir.
    entrada.temporizador = null;
    PD.pendientes.set(claveGuardado(proyectoId, panel.id), entrada);
    const detalleLlano = detalleErrorLlano(error);
    PD.errorGuardado = true;
    marcarGuardadoPanel("No se ha podido guardar: " + detalleLlano);
    mensajeFalloLimite(
      "No se ha podido guardar: " + detalleLlano +
      " Tu composición sigue en pantalla, sin perder nada: " +
      (PD.editando
        ? "pulsa «Guardar» para volver a intentarlo."
        : "se volverá a intentar al guardar el panel."));
    return false;
  }
}
function cambiar(mutacion, motivo) {
  fotoParaDeshacer();
  mutacion(definicion());
  // Contexto y propuestas siguen al panel también tras
  // cambiarlo: borrarlo todo no deja la cabecera de su salida.
  // Antes del lienzo, para medirlo con la cabecera real.
  pintarContexto();
  pintarPropuestas();
  pintarLienzoPanel();
  programarGuardado(motivo || "Guardado");
}


/* ---------- Mapa geográfico España por niveles ---------- */
