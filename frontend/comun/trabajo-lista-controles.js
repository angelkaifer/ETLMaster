"use strict";
/* Identidad de un control de la lista para encontrar su
   equivalente vivo tras repintar (accion+pieza/conexion u
   opcion+pregunta). Sin identidad no hay retorno inventado. */
function descriptorFocoLista(elemento, exigirDentro) {
  if (!elemento || !elemento.dataset) return null;
  if (exigirDentro &&
      !$("lista-pasos-trabajo").contains(elemento)) return null;
  const datos = elemento.dataset;
  if (datos.listaOpcion)
    return { opcion: datos.listaOpcion,
      pregunta: datos.listaPregunta || "",
      conexion: datos.listaConexion || "" };
  if (datos.listaMenu)
    return { accion: "menu", id: datos.listaMenu };
  if (datos.listaAccion)
    return { accion: datos.listaAccion, id: datos.listaId || "",
      conexion: datos.listaConexion || "" };
  return null;
}
function controlListaEquivalente(descriptor) {
  if (!descriptor) return null;
  const zona = $("lista-pasos-trabajo");
  if (!zona) return null;
  let selector;
  if (descriptor.opcion) {
    selector = '[data-lista-opcion="' +
      CSS.escape(String(descriptor.opcion)) + '"]';
    if (descriptor.pregunta)
      selector += '[data-lista-pregunta="' +
        CSS.escape(String(descriptor.pregunta)) + '"]';
  } else if (descriptor.accion === "menu") {
    selector = '[data-lista-menu="' +
      CSS.escape(String(descriptor.id)) + '"]';
    return zona.querySelector(selector);
  } else if (descriptor.accion) {
    selector = '[data-lista-accion="' +
      CSS.escape(String(descriptor.accion)) + '"]';
    if (descriptor.id)
      selector += '[data-lista-id="' +
        CSS.escape(String(descriptor.id)) + '"]';
    if (descriptor.conexion)
      selector += '[data-lista-conexion="' +
        CSS.escape(String(descriptor.conexion)) + '"]';
  } else return null;
  return zona.querySelector(selector);
}
/* Enfocar en la lista y dejar el control entero a la vista: el
   panel recogido fijo de abajo y la cabecera
   con la banda de arriba no deben taparlo ni a 390 px. Se mide
   el panel real y se desplaza solo lo que falta. */
function asegurarVisibleLista(elemento) {
  const rect = elemento.getBoundingClientRect();
  const panel = $("panel-datos");
  let limiteInferior = panel && !panel.hidden
    ? panel.getBoundingClientRect().top - 8
    : window.innerHeight - 8;
  const pastilla = $("pastilla-ejecutar");
  if (pastilla) {
    const rectPastilla = pastilla.getBoundingClientRect();
    if (rectPastilla.top < limiteInferior &&
        rectPastilla.bottom > window.innerHeight / 2)
      limiteInferior = Math.min(limiteInferior, rectPastilla.top - 8);
  }
  let limiteSuperior = 8;
  const barra = document.querySelector("header.barra");
  if (barra)
    limiteSuperior = Math.max(limiteSuperior,
      barra.getBoundingClientRect().bottom + 4);
  const franja = document.querySelector(".franja");
  if (franja) {
    const rectFranja = franja.getBoundingClientRect();
    if (rectFranja.top < 220 && rectFranja.bottom > limiteSuperior)
      limiteSuperior = rectFranja.bottom + 4;
  }
  /* La barra de ejecucion tambien es pegajosa (segmentado
     Lienzo|Lista incluido): en PC la primera opcion quedaba
     tras ella si solo se contaba cabecera+banda. */
  const barraEjecucion = document.querySelector(".barra-ejecucion");
  if (barraEjecucion) {
    const rectBarra = barraEjecucion.getBoundingClientRect();
    if (rectBarra.top < 220 && rectBarra.bottom > limiteSuperior)
      limiteSuperior = rectBarra.bottom + 4;
  }
  if (rect.bottom > limiteInferior)
    window.scrollBy(0, rect.bottom - limiteInferior);
  else if (rect.top < limiteSuperior)
    window.scrollBy(0, rect.top - limiteSuperior);
}
/* En frio el panel recogido crece despues de enfocar: al llegar
   los datos, su resumen pasa de solo el nombre a nombre +
   cuentas + estado y a 390 px envuelve mas lineas, asi que su
   borde superior sube y tapa la opcion recien enfocada (medido:
   panel top 665 al enfocar, 619 al llegar los datos, 38 px
   tapados). Se recuerda el foco reciente de la lista y cada
   repintado del panel lo vuelve a dejar entero sobre el panel
   real; la ventana de 5 s evita tirar de la vista si la persona
   ya se desplazo a otra cosa. `var` a proposito: pintarPanelDatos
   puede llamarse antes de que esta zona del guion se ejecute. */
var listaFocoReciente = null; /* {elemento, hasta} */
document.addEventListener("focusin", (evento) => {
  const zona = $("lista-pasos-trabajo");
  if (zona && evento.target && zona.contains(evento.target))
    listaFocoReciente = { elemento: evento.target,
      hasta: Date.now() + 5000 };
});
function reasegurarFocoListaTrasPanel() {
  const reciente = listaFocoReciente;
  if (!reciente || Date.now() > reciente.hasta ||
      document.activeElement !== reciente.elemento ||
      !reciente.elemento.isConnected) return;
  asegurarVisibleLista(reciente.elemento);
}
function enfocarLista(elemento) {
  if (!elemento) return false;
  elemento.focus({ preventScroll: true });
  asegurarVisibleLista(elemento);
  /* Recalculo tras pintar: si el panel o la lista aun cambian de
     alto en los dos fotogramas siguientes, el control enfocado
     se vuelve a dejar entero sin esperar a otro gesto. */
  requestAnimationFrame(() => requestAnimationFrame(() => {
    if (document.activeElement === elemento && elemento.isConnected)
      asegurarVisibleLista(elemento);
  }));
  return document.activeElement === elemento;
}
function enfocarTarjetaLista(id) {
  const tarjeta = controlListaEquivalente(
    { accion: "seleccionar", id: String(id) });
  return tarjeta ? enfocarLista(tarjeta) : false;
}
function enfocarPrimeraOpcionLista() {
  const opcion = document.querySelector(
    "#detalle-conexion-lista [data-lista-opcion]");
  if (opcion) return enfocarLista(opcion);
  /* Pregunta sin opciones posibles («Salir tambien a...» y
     demas): el foco va a Cancelar, control vivo, nunca a BODY
     por haber repintado el boton que abrio la pregunta. */
  const cancelar = document.querySelector(
    '#detalle-conexion-lista [data-lista-accion="cancelar-pregunta"]');
  if (cancelar) return enfocarLista(cancelar);
  return false;
}
function enfocarOpcionLista(opcionId) {
  if (!opcionId) return false;
  const opcion = document.querySelector(
    '#detalle-conexion-lista [data-lista-opcion="' +
    CSS.escape(String(opcionId)) + '"]');
  return opcion ? enfocarLista(opcion) : false;
}
/* Cancelar la pregunta (boton o Escape): no se conecta nada y
   el foco vuelve a quien la abrio (Cambiar / «Salir tambien
   a...»), no a la tarjeta; la implicita de la que espera se
   cierra y queda su gesto para reabrirla, foco a su tarjeta. */
function cancelarPreguntaLista() {
  if (listaPregunta) {
    const origen = listaPregunta.origen;
    const nodoId = listaPregunta.nodoId;
    listaPregunta = null;
    pintarListaPasos();
    const destino = controlListaEquivalente(origen);
    if (destino) enfocarLista(destino);
    else enfocarTarjetaLista(nodoId);
    anunciar("Pregunta cancelada: no se ha conectado nada.");
    return true;
  }
  const detalle = listaDetalleVisibleId
    ? nodoDe(listaDetalleVisibleId) : null;
  if (!detalle) return false;
  const conexiones = conexionesLista();
  const tipo = preguntaImplicitaLista(detalle,
    conexiones.filter((c) => c.destino_id === detalle.id),
    conexiones.filter((c) => c.origen_id === detalle.id));
  if (!tipo || (listaPreguntaOculta &&
      listaPreguntaOculta.nodoId === detalle.id &&
      listaPreguntaOculta.tipo === tipo)) return false;
  listaPreguntaOculta = { tipo, nodoId: detalle.id };
  pintarListaPasos();
  enfocarTarjetaLista(detalle.id);
  anunciar("Pregunta cancelada: no se ha conectado nada. El botón «" +
    (tipo === "recibe" ? "＋ Recibir de…" : "＋ Salir también a…") +
    "» la vuelve a abrir.");
  return true;
}
async function conectarDesdeLista(origen, destino, conexionViejaId, boton) {
  const resto = conexionesLista()
    .filter((c) => c.id !== conexionViejaId);
  if (conexionCreaCiclo(resto, origen.id, destino.id)) {
    listaAvisoCiclo = {
      texto: "Aviso: eso haría un ciclo. «" +
        nombrePiezaLista(origen) + "» no puede salir a «" +
        nombrePiezaLista(destino) + "»: los datos darían vueltas y " +
        "nunca llegarían a la salida. No se ha conectado nada.",
      opcionId: boton && boton.dataset ? boton.dataset.listaOpcion : null,
    };
    listaPregunta = null;
    pintarListaPasos();
    anunciar(listaAvisoCiclo.texto);
    const entendido = document.querySelector(
      '[data-lista-accion="entendido-ciclo"]');
    if (entendido) enfocarLista(entendido);
    return;
  }
  if ((origen.padre_id || null) !== (destino.padre_id || null)) {
    mensaje("mensaje-lienzo",
      "Esa conexión cruzaría la pared de una caja: dentro y fuera " +
      "solo se comunican por las entradas y la salida declaradas.",
      "fallo");
    return;
  }
  const maximo = entradasDe(destino);
  const ocupadas = resto.filter((c) => c.destino_id === destino.id).length;
  if (maximo === 0 || ocupadas >= maximo) {
    mensaje("mensaje-lienzo", "«" + nombrePiezaLista(destino) +
      "» ya tiene todas sus entradas ocupadas. Quita una conexión " +
      "antes de añadir otra.", "fallo");
    anunciar("«" + nombrePiezaLista(destino) +
      "» ya tiene todas sus entradas ocupadas.");
    return;
  }
  listaAvisoCiclo = null;
  const rect = boton ? boton.getBoundingClientRect()
    : { left: 8, bottom: 8 };
  const opcionQueAbrio = boton && boton.dataset
    ? boton.dataset.listaOpcion : null;
  mostrarSelectorSalida(origen, destino, rect.left, rect.bottom, true,
    async (salida) => {
      if (!salida) {
        /* Cancelar (boton, Escape o clic fuera): no se conecta
           nada y el foco vuelve a la opcion que abrio el
           selector, o a la primera/Cancelar/tarjeta viva. */
        pintarListaPasos();
        if (!enfocarOpcionLista(opcionQueAbrio) &&
            !enfocarPrimeraOpcionLista() && listaDetalleId)
          enfocarTarjetaLista(listaDetalleId);
        anunciar("Conexión cancelada: no se ha conectado nada.");
        return;
      }
      if (conexionViejaId) {
        /* Sustituir solo tras elegir salida: cancelar no quita
           la conexion vieja. Apilar renumera como al quitar. */
        const vieja = estado.flujo.conexiones
          .find((c) => c.id === conexionViejaId);
        estado.flujo.conexiones = estado.flujo.conexiones
          .filter((c) => c.id !== conexionViejaId);
        const destinoViejo = vieja ? nodoDe(vieja.destino_id) : null;
        if (destinoViejo && destinoViejo.accion === "apilar") {
          const restantes = estado.flujo.conexiones
            .filter((c) => c.destino_id === destinoViejo.id)
            .sort((a, b) => a.puerto - b.puerto);
          if (Array.isArray(destinoViejo.parametros?.origenes)) {
            destinoViejo.parametros.origenes = restantes.map((c) =>
              destinoViejo.parametros.origenes[c.puerto] ||
              (nodoDe(c.origen_id) || {}).nombre ||
              "tabla " + (c.puerto + 1));
          }
          restantes.forEach((c, i) => { c.puerto = i; });
        }
      }
      listaPregunta = null;
      listaPreguntaOculta = null;
      await conectar(origen, destino, salida);
      pintarListaPasos();
      /* Tras «recibe de», la siguiente pregunta es «sale a» con
         el foco en la primera opcion, como la.*/
      if (!enfocarPrimeraOpcionLista() && listaDetalleId)
        enfocarTarjetaLista(listaDetalleId);
    });
}
/* detalle pegado a la seleccionada en <=760 (no al
   final de una lista larga); en PC vuelve a la derecha. */
function ubicarDetalleListaG82(detalle) {
  const zona = $("detalle-conexion-lista");
  const rejilla = document.querySelector(".rejilla-lista-detalle");
  if (!zona || !rejilla) return;
  if (!esMovilG82() || !detalle) {
    if (zona.parentElement !== rejilla) rejilla.appendChild(zona);
    return;
  }
  const tarjeta = document.querySelector(
    '#filas-lista-pasos [data-lista-accion="seleccionar"]' +
    '[data-lista-id="' + CSS.escape(String(detalle.id)) + '"]');
  const fila = tarjeta && tarjeta.closest("li.fila-tarjeta-lista");
  if (!fila) { rejilla.appendChild(zona); return; }
  const envoltorio = document.createElement("li");
  envoltorio.className = "detalle-en-lista";
  envoltorio.appendChild(zona);
  fila.after(envoltorio);
}
function enlazarListaPasos(detalle) {
  document.querySelectorAll("#filas-lista-pasos [data-accion-tarjeta]")
    .forEach((boton) => boton.addEventListener("click", () => {
      const nodo = nodoDe(boton.dataset.listaId);
      if (!nodo) return;
      listaDetalleId = nodo.id;
      if (boton.dataset.accionTarjeta === "ver-datos") {
        fijarSeleccionNodos([nodo.id]);
        abrirPanel(nodo, "vistazo", boton, true);
        pintarListaPasos();
      } else if (boton.dataset.accionTarjeta === "editar") {
        abrirEditor(nodo);
      } else {
        const zona = $("detalle-conexion-lista");
        if (zona) {
          zona.scrollIntoView({ block: "start" });
          const titulo = $("titulo-detalle-conexion");
          if (titulo) { titulo.tabIndex = -1; titulo.focus(); }
        }
      }
    }));
  document.querySelectorAll("#filas-lista-pasos [data-lista-menu]")
    .forEach((boton) => boton.addEventListener("click", () => {
      const nodo = nodoDe(boton.dataset.listaMenu);
      if (!nodo) return;
      listaDetalleId = nodo.id;
      const rect = boton.getBoundingClientRect();
      abrirMenuContextual(nodo, rect.left, rect.bottom, true, boton);
    }));
  document.querySelectorAll("#filas-lista-pasos [data-lista-accion]")
    .forEach((boton) => boton.addEventListener("click", () => {
      const nodo = nodoDe(boton.dataset.listaId);
      if (!nodo) return;
      /* Tocar la tarjeta ya seleccionada
         (tambien su pastilla «toca para ver datos», dentro del
         mismo boton) abre sus datos en pantalla entera, como
         «Ver datos», con vuelta a la pieza por su nombre. El
         primer toque solo selecciona y pega su detalle. En PC
         (>760) tocar la seleccionada no cambia de gesto. */
      if (boton.dataset.listaAccion === "seleccionar" &&
          esMovilG82() && boton.classList.contains("seleccionada")) {
        listaDetalleId = nodo.id;
        listaPregunta = null;
        listaPreguntaOculta = null;
        listaAvisoCiclo = null;
        fijarSeleccionNodos([nodo.id]);
        abrirPanel(nodo, "vistazo", boton, true);
        pintarListaPasos();
        return;
      }
      listaDetalleId = nodo.id;
      listaPregunta = null;
      listaPreguntaOculta = null;
      listaAvisoCiclo = null;
      /* Seleccion sincronizada lienzo/panel sin robar el foco de
         la tarjeta ni tapar la lista: panel recogido si nadie lo
         tenia abierto, su tamano si ya estaba. */
      fijarSeleccionNodos([nodo.id]);
      abrirPanel(nodo, estado.panelEstado || "recogido", boton);
      pintarListaPasos();
      anunciar("Seleccionada «" + nombrePiezaLista(nodo) + "». " +
        "Su detalle de conexión está " +
        (esMovilG82() ? "pegado a su tarjeta."
          : window.innerWidth <= 900 ? "debajo de la lista."
          : "a la derecha."));
      const conexiones = conexionesLista();
      const recibe = conexiones.filter((c) => c.destino_id === nodo.id);
      const sale = conexiones.filter((c) => c.origen_id === nodo.id);
      /* Al tocar la que espera, su detalle pregunta con el foco
         en la primera opcion.*/
      if (preguntaImplicitaLista(nodo, recibe, sale) &&
          enfocarPrimeraOpcionLista()) return;
      enfocarTarjetaLista(nodo.id);
    }));
  const zona = $("detalle-conexion-lista");
  if (!zona || !detalle) return;
  zona.querySelectorAll("[data-lista-opcion]")
    .forEach((boton) => boton.addEventListener("click", () => {
      listaDetalleId = detalle.id;
      const otra = nodoDe(boton.dataset.listaOpcion);
      if (!otra) return;
      const viejaId = boton.dataset.listaConexion || null;
      if (boton.dataset.listaPregunta === "recibe")
        conectarDesdeLista(otra, detalle, viejaId, boton);
      else conectarDesdeLista(detalle, otra, viejaId, boton);
    }));
  zona.querySelectorAll("[data-lista-accion]")
    .forEach((boton) => boton.addEventListener("click", async () => {
      listaDetalleId = detalle.id;
      const accion = boton.dataset.listaAccion;
      if (accion === "ver-datos") {
        fijarSeleccionNodos([detalle.id]);
        abrirPanel(detalle, "vistazo", boton, true);
        pintarListaPasos();
      } else if (accion === "editar") abrirEditor(detalle);
      else if (accion === "ejecutar-hasta")
        ejecutarTransformacion({ tipo: "hasta", nodo: detalle });
      else if (accion === "cambiar-recibe" ||
          accion === "cambiar-sale") {
        listaPregunta = {
          tipo: accion === "cambiar-recibe" ? "recibe" : "sale",
          nodoId: detalle.id,
          conexionId: boton.dataset.listaConexion,
          origen: descriptorFocoLista(boton),
        };
        listaAvisoCiclo = null;
        pintarListaPasos();
        enfocarPrimeraOpcionLista();
      } else if (accion === "anadir-recibe" ||
          accion === "anadir-sale") {
        listaPregunta = {
          tipo: accion === "anadir-recibe" ? "recibe" : "sale",
          nodoId: detalle.id, conexionId: null,
          origen: descriptorFocoLista(boton),
        };
        listaAvisoCiclo = null;
        pintarListaPasos();
        enfocarPrimeraOpcionLista();
      } else if (accion === "cancelar-pregunta") {
        cancelarPreguntaLista();
      } else if (accion === "entendido-ciclo") {
        const opcionId = listaAvisoCiclo && listaAvisoCiclo.opcionId;
        listaAvisoCiclo = null;
        pintarListaPasos();
        const opcion = opcionId && document.querySelector(
          '[data-lista-opcion="' + CSS.escape(String(opcionId)) + '"]');
        if (opcion) enfocarLista(opcion);
        else if (!enfocarPrimeraOpcionLista())
          enfocarTarjetaLista(detalle.id);
      } else if (accion === "quitar-conexion") {
        estado.conexionSeleccionada = boton.dataset.listaConexion;
        await quitarConexionSeleccionada();
        pintarListaPasos();
        if (!enfocarPrimeraOpcionLista())
          enfocarTarjetaLista(detalle.id);
      }
    }));
}
function cambiarVistaTrabajo(enLista) {
  listaPasosVisible = enLista;
  document.body.classList.toggle("vista-lista-movil", enLista);
  $("lista-pasos-trabajo").hidden = !enLista;
  $("lienzo-zona-trabajo").hidden = enLista;
  $("boton-ver-lista").setAttribute("aria-pressed", String(enLista));
  $("boton-vista-lienzo").setAttribute("aria-pressed", String(!enLista));
  if (enLista) {
    pintarListaPasos();
    anunciar("Lista de tarjetas en orden de flujo, con el detalle " +
      "de conexión de la seleccionada. El lienzo sigue ahí: " +
      "«Lienzo» vuelve a él sin cambiar nada.");
  } else {
    pintarConexiones();
    anunciar("Lienzo a la vista, como estaba, con la misma pieza " +
      "seleccionada.");
  }
}
let temporizadorResizeG82 = null;
window.addEventListener("resize", () => {
  clearTimeout(temporizadorResizeG82);
  temporizadorResizeG82 = setTimeout(() => {
    /* Cruzar 760 no cambia la vista elegida; solo el detalle
       pegado y el titulo de llegada siguen al ancho. */
    if (listaPasosVisible) pintarListaPasos();
    if (estado.etapa === "llegada" && estado.proyecto) pintarFuentes();
    if (!esMovilG82() &&
        $("panel-pasos").classList.contains("pantalla-movil"))
      cerrarPanelPasos($("buscador-acciones"));
  }, 180);
});
$("boton-ver-lista").addEventListener("click", () =>
  cambiarVistaTrabajo(true));
$("boton-vista-lienzo").addEventListener("click", () =>
  cambiarVistaTrabajo(false));


/* Frase-resumen del paso: segunda línea del nodo y pie del
   diálogo, solo cuando se deriva de parámetros simples. Si no se puede
   derivar sin inventar, se queda la descripción corta de siempre. */
const OPERADORES_CONDICION = [
  ["igual", "es igual a", "es"],
  ["distinto", "es distinto de", "no es"],
  ["contiene", "contiene", "contiene"],
  ["no_contiene", "no contiene", "no contiene"],
  ["empieza", "empieza por", "empieza por"],
  ["termina", "termina en", "termina en"],
  ["mayor", "es mayor que", "es mayor que"],
  ["menor", "es menor que", "es menor que"],
  ["mayor_igual", "es mayor o igual que", "es mayor o igual que"],
  ["menor_igual", "es menor o igual que", "es menor o igual que"],
  ["vacio", "está vacío", "está vacío"],
  ["no_vacio", "no está vacío", "no está vacío"],
];
/* Operadores de las condiciones de unión entre dos tablas. */
const OPERADORES_UNION = [
  ["igual", "es igual a", "="],
  ["distinto", "es distinto de", "≠"],
  ["menor", "es menor que", "<"],
  ["menor_igual", "es menor o igual que", "≤"],
  ["mayor", "es mayor que", ">"],
  ["mayor_igual", "es mayor o igual que", "≥"],
  ["contiene", "contiene", "contiene"],
];
const etiquetaOperador = (operador) => {
  const fila = OPERADORES_CONDICION.find(([valor]) => valor === operador);
  return fila ? fila[1] : String(operador || "");
};
const fraseOperador = (operador) => {
  const fila = OPERADORES_CONDICION.find(([valor]) => valor === operador);
  return fila ? fila[2] : String(operador || "");
};
function fraseCondicion(condicion) {
  if (!condicion || !condicion.columna) return "";
  const operador = condicion.operador || "igual";
  if (operador === "vacio" || operador === "no_vacio")
    return condicion.columna + " " + fraseOperador(operador);
  const comparar = condicion.comparar_con || "valor";
  let derecha = "";
  if (comparar === "columna") derecha = condicion.columna_comparar || "";
  else if (comparar === "hoy") derecha = "hoy";
  else if (comparar === "vacio") derecha = "vacío";
  else derecha = condicion.valor === undefined || condicion.valor === null
    ? "" : String(condicion.valor);
  if (!derecha) return "";
  return condicion.columna + " " + fraseOperador(operador) + " " + derecha;
}
function fraseResumenParametros(parametros) {
  const p = parametros || {};
  if (Array.isArray(p.cambios) && p.cambios.length &&
      p.cambios[0] && p.cambios[0].columna) {
    const primero = p.cambios[0];
    const donde = primero.fila ? "fila " + primero.fila
      : "la fila donde «" + (primero.columna_referencia || primero.columna) +
        "» es «" + (primero.valor_referencia || "") + "»";
    let frase = "«" + primero.columna + "» de la " + donde + " → " +
      (String(primero.valor_nuevo || "").trim()
        ? "«" + primero.valor_nuevo + "»" : "vacío");
    if (p.cambios.length > 1)
      frase += " (+" + (p.cambios.length - 1) +
        (p.cambios.length === 2 ? " cambio más)" : " cambios más)");
    return frase;
  }
  for (const clave of Object.keys(p)) {
    const valor = p[clave];
    if (!Array.isArray(valor) || !valor.length) continue;
    if (valor[0] && typeof valor[0] === "object" && "resultado" in valor[0]) {
      const frases = valor.filter((r) => !r.defecto)
        .map((r) => fraseCondicion(r)).filter(Boolean);
      if (!frases.length) continue;
      const primera = valor.find((r) => !r.defecto && fraseCondicion(r));
      let frase = "si " + frases[0] + " → " + primera.resultado;
      if (frases.length > 1)
        frase += " (+" + (frases.length - 1) +
          (frases.length === 2 ? " regla más)" : " reglas más)");
      return frase;
    }
    if (valor[0] && typeof valor[0] === "object" && "operador" in valor[0]) {
      const frases = valor.map((c) => fraseCondicion(c)).filter(Boolean);
      if (frases.length)
        return frases.join(p.conjuncion === "alguna" ? " o " : " y ");
    }
    if (valor[0] && typeof valor[0] === "object" && "principal" in valor[0]) {
      const frases = valor.filter((c) => c.principal && c.secundaria)
        .map((c) => {
          const op = OPERADORES_UNION.find(
            ([v]) => v === (c.operador || "igual"));
          return c.principal + " " + (op ? op[2] : "=") + " " + c.secundaria;
        });
      if (frases.length) return frases.join(" y ");
    }
    if (valor[0] && typeof valor[0] === "object" && "direccion" in valor[0]) {
      const frases = valor.filter((o) => o.columna)
        .map((o) => o.columna +
          (o.direccion === "descendente" ? " ↓" : " ↑"));
      if (frases.length) return "por " + frases.join(", ");
    }
  }
  if (p.columna && "valor_nuevo" in p && "valor_referencia" in p) {
    const referencia = p.columna_referencia || p.columna;
    const buscado = String(p.valor_referencia || "").trim();
    const nuevo = String(p.valor_nuevo || "").trim();
    return "«" + p.columna + "» de la fila donde «" + referencia + "» " +
      (buscado ? "es «" + buscado + "»" : "está vacía") + " → " +
      (nuevo ? "«" + nuevo + "»" : "vacío");
  }
  if (p.columna && p.operador) {
    const frase = fraseCondicion({ columna: p.columna, operador: p.operador,
      valor: p.valor, comparar_con: "valor" });
    if (frase) return frase;
  }
  if (p.columna && p.direccion)
    return "por " + p.columna + (p.direccion === "descendente" ? " ↓" : " ↑");
  if (p.columna && p.tipo_nuevo)
    return p.columna + " → " + nombreTipo(p.tipo_nuevo);
  if (p.clave_principal && p.clave_secundaria)
    return p.clave_principal + " = " + p.clave_secundaria;
  return "";
}

/* Nombre con el que se presenta un nodo: en una salida sin renombrar,
   el de su origen (lo calcula el servidor en nombre_visible); si la
   persona la renombró, ese nombre manda en todas partes. */
function nombreNodoVisible(nodo) {
  const nombre = nodo.tipo === "salida" && nodo.nombre_visible
    ? nodo.nombre_visible : nodo.nombre;
  /* El hueco de una plantilla nace diciendo «Aún sin cargar» en su
     nombre; con su archivo ya cargado, eso ya no es verdad y la
     ficha deja de decirlo. El nombre guardado no se toca. */
  if (nodo.tipo === "fuente" && nodo.fuente_cargada && nombre)
    return nombre.replace(/\.?\s*Aún sin cargar\.?$/, "");
  return nombre;
}
/* La ficha enseña el nombre genérico de la pieza y qué
   hace, nunca datos (los nodos informan qué
   hacen, no datos; nombre genérico, no el puesto por el usuario).
   El nombre del usuario sigue en editor, lista, panel, menús y
   en el aria-label para distinguir piezas iguales al lector. */
function nombreGenericoNodo(nodo) {
  // Por defecto el nombre del paso; si pones uno, la tarjeta
  // enseña el tuyo para que lo reconozcas.
  if (nodo.nombre_propio && nodo.nombre) return nombreNodoVisible(nodo);
  if (nodo.tipo === "fuente") return "Entrada de datos";
  if (nodo.tipo === "salida") return "Salida de datos";
  if (nodo.tipo === "repetir") return "Repetir pasos";
  const accion = accionDe(nodo.accion);
  return (accion && accion.nombre) || nodo.accion_nombre ||
    "Paso";
}
function funcionNodo(nodo) {
  if (nodo.tipo === "fuente") {
    /* Con varias fuentes, tres fichas idénticas no se distinguen:
       el nombre de su archivo manda en el detalle. */
    const nombre = nombreNodoVisible(nodo);
    return nombre && nombre !== "Entrada de datos"
      ? nombre + " · trae los datos en bruto, sin tocar"
      : "Trae los datos en bruto, sin tocar";
  }
  if (nodo.tipo === "salida")
    return "Entrega el resultado para exportar";
  if (nodo.tipo === "repetir")
    return "Repite los pasos de dentro por cada valor";
  if (nodo.accion === "ver_filas_con_errores")
    return "Recoge las filas apartadas con su motivo";
  const accion = accionDe(nodo.accion);
  const descripcion = (accion && accion.descripcion) || "";
  /* Subtexto corto de funcion: primera clausula de la descripcion
     del catalogo, acotada para que la ficha no crezca sin fin. */
  let primera = descripcion.split(". ")[0].trim()
    .split(/[:;(]/)[0].trim();
  if (primera.length > 95) {
    const corte = primera.lastIndexOf(", ", 95);
    primera = (corte > 40 ? primera.slice(0, corte)
      : primera.slice(0, primera.lastIndexOf(" ", 95))).trim();
  }
  return primera
    ? primera.charAt(0).toUpperCase() + primera.slice(1)
    : "Trabaja los datos que recibe";
}
/* Descubrimiento «Repetir pasos por cada…» por sede/grupo:
   si una fuente trae columna sede/grupo/centro y no hay caja, se
   propone aquí, en el lienzo, sin crear nada hasta pulsar. La salida
   juntada lleva la columna como procedencia de cada fila y las
   cuentas reconciliadas de la caja se ven bajo el lienzo. */
let avisoRepetirDescartado = "";
async function crearCajaRepetirSugerida(columna) {
  const posicion = posicionLibre();
  const nodoCaja = {
    id: nuevoId(), tipo: "repetir", accion: "repetir_por_cada",
    fuente_id: null, nombre: "Repetir por cada " + columna,
    parametros: { columna: columna,
      entradas: [{ modo: "repartida", columna: columna }],
      recogida: false, ancho: 640, alto: 380 },
    x: posicion.x, y: posicion.y, padre_id: null,
  };
  estado.flujo.nodos.push(nodoCaja);
  estado.flujo.sugerencia_repetir = null;
  pintarLienzo();
  mostrarNodoNuevo(nodoCaja);
  const elementoCaja = document.querySelector(
    '[data-nodo="' + CSS.escape(String(nodoCaja.id)) + '"]');
  if (elementoCaja) elementoCaja.focus();
  await guardarFlujo("Caja «Repetir por cada " + columna + "» creada.");
}
function pintarAvisoRepetir() {
  const zona = $("aviso-repetir-sede");
  if (!zona) return;
  const sugerencia = estado.flujo && estado.flujo.sugerencia_repetir;
  if (!sugerencia || avisoRepetirDescartado ===
      (estado.proyectoId + ":" + sugerencia.columna)) {
    zona.hidden = true; zona.innerHTML = ""; return;
  }
  const valores = sugerencia.valores
    ? " Hay " + sugerencia.valores + " valores" +
      (sugerencia.ejemplos && sugerencia.ejemplos.length
        ? " (" + sugerencia.ejemplos.join(", ") +
          (sugerencia.valores > sugerencia.ejemplos.length ? "…" : "") + ")"
        : "") + "."
    : "";
  zona.innerHTML = "<p><strong>¿Lo mismo por cada " +
    escapar(sugerencia.columna) + "?</strong> Tu fuente «" +
    escapar(sugerencia.fuente) + "» trae la columna «" +
    escapar(sugerencia.columna) + "»." + escapar(valores) +
    " Con «Repetir pasos por cada…» montas los pasos una sola vez " +
    "dentro de una caja y se hacen igual por cada " +
    escapar(sugerencia.columna) + "; la salida se junta en una sola " +
    "tabla con «" + escapar(sugerencia.columna) + "» en cada fila " +
    "(su procedencia) y sus cuentas reconciliadas.</p>" +
    '<div class="fila-botones"><button type="button" class="boton" ' +
    'id="boton-crear-caja-repetir">Crear la caja «Repetir por cada ' +
    escapar(sugerencia.columna) + '»</button>' +
    '<button type="button" class="boton secundario" ' +
    'id="boton-descartar-repetir">Ahora no</button></div>';
  zona.hidden = false;
  $("boton-crear-caja-repetir").addEventListener("click", () =>
    crearCajaRepetirSugerida(sugerencia.columna));
  $("boton-descartar-repetir").addEventListener("click", () => {
    avisoRepetirDescartado = estado.proyectoId + ":" + sugerencia.columna;
    pintarAvisoRepetir();
  });
}
function pintarLienzo() {
  pintarAvisoRepetir();
  const lienzo = $("lienzo");
  lienzo.querySelectorAll(".nodo").forEach((el) => el.remove());
  const cajaAbierta = cajaAbiertaNodo();
  if (estado.cajaAbierta && !cajaAbierta) estado.cajaAbierta = null;
  for (const nodo of estado.flujo.nodos) {
    /* Dentro de una caja abierta solo se ven la caja y sus pasos;
       recogida, la caja es tarjeta resumen y sus pasos se esconden. */
    if (cajaAbierta && nodo.id !== cajaAbierta.id &&
        nodo.padre_id !== cajaAbierta.id) continue;
    if (!cajaAbierta && nodo.padre_id) {
      const padre = nodoDe(nodo.padre_id);
      if (padre && padre.parametros && padre.parametros.recogida) continue;
    }
    const elemento = document.createElement("div");
    const accionNodo = nodo.tipo === "accion" ? accionDe(nodo.accion) : null;
    const familiaNodo = accionNodo && accionNodo.grupo
      ? " " + familiaGrupo(accionNodo.grupo) : "";
    const seleccionado = (estado.panelSeleccion &&
      estado.panelSeleccion.tipo === "nodo" &&
      estado.panelSeleccion.id === nodo.id) ||
      estado.nodosSeleccionados.includes(nodo.id);
    elemento.className = "nodo " + nodo.tipo + familiaNodo +
      (nodo.padre_id ? " dentro-caja" : "") +
      (nodo.retirada ? " retirado" : "") +
      (seleccionado ? " seleccionado" : "") +
      (estado.nodosSeleccionados.includes(nodo.id) ? " en-seleccion" : "");
    elemento.dataset.nodo = nodo.id;
    elemento.style.left = (Number(nodo.x) || 0) + "px";
    elemento.style.top = (Number(nodo.y) || 0) + "px";
    if (nodo.tipo === "repetir") {
      const recogida = Boolean(nodo.parametros && nodo.parametros.recogida) &&
        !cajaAbierta;
      elemento.style.width = (recogida ? 300
        : Math.max(320, Number(nodo.parametros && nodo.parametros.ancho) || 640)) + "px";
      elemento.style.minHeight = (recogida ? 96
        : Math.max(220, Number(nodo.parametros && nodo.parametros.alto) || 380)) + "px";
    }
    elemento.setAttribute("role", "group");
    elemento.setAttribute("tabindex", "0");
    const tipoNodo = nodo.tipo === "fuente" ? "Fuente"
      : nodo.tipo === "salida" ? "Salida"
      : nodo.tipo === "repetir" ? "Caja de repetición"
      : nodo.padre_id ? "Paso dentro de la caja" : "Paso";
    const detalleTexto = funcionNodo(nodo);
    const entradasTexto = estado.flujo.conexiones
      .filter((c) => c.destino_id === nodo.id && !esPuertoCaja(c))
      .map((c) => { const o = nodoDe(c.origen_id);
        return "Recibe de «" + (o ? nombreNodoVisible(o) : "?") + "» (" +
          (c.salida === "error" ? "salida de error" : "salida correcta") + ")"; })
      .join(". ");
    const salidasTexto = estado.flujo.conexiones
      .filter((c) => c.origen_id === nodo.id && !esPuertoCaja(c))
      .map((c) => { const d = nodoDe(c.destino_id);
        return "Envía a «" + (d ? nombreNodoVisible(d) : "?") + "» (" +
          (c.salida === "error" ? "salida de error" : "salida correcta") + ")"; })
      .join(". ");
    elemento.dataset.etiquetaBase = tipoNodo + " " + nombreGenericoNodo(nodo) +
      (nombreNodoVisible(nodo) &&
        nombreNodoVisible(nodo) !== nombreGenericoNodo(nodo)
        ? " «" + nombreNodoVisible(nodo) + "»" : "") + ". " +
      (detalleTexto ? detalleTexto + ". " : "") +
      (entradasTexto ? entradasTexto + ". " : "") +
      (salidasTexto ? salidasTexto + ". " : "") +
      (nodo.retirada
        ? "Paso retirado del menú: sigue funcionando y se puede sustituir. "
        : "") +
      "Primer clic para seleccionarlo; una vez seleccionado, un clic " +
      (nodo.tipo === "accion"
        ? "para editarlo. Ver datos en el clic derecho y en su " +
          "tarjeta de edición. "
        : "para ver sus datos en vistazo. ") +
      "Ctrl+clic o Ctrl+Espacio para añadirlo o quitarlo de la " +
      "selección múltiple. " +
      "Enter o Espacio para ver sus datos en el panel inferior y llevar el " +
      "foco al panel. Doble clic para " +
      (nodo.tipo === "fuente" ? "verlos en grande. "
        : nodo.tipo === "repetir" ? "abrir la caja dentro del lienzo. "
        : "editarlo. ") +
      "Flechas para moverlo" +
      (nodo.tipo === "fuente" ? "." : ", Suprimir para eliminarlo.");
    elemento.setAttribute("aria-label", elemento.dataset.etiquetaBase);
    const salidaConectada = estado.flujo.conexiones.some(
      (c) => c.origen_id === nodo.id && !esPuertoCaja(c));
    const asaEntrada = nodo.tipo === "fuente" ? ""
      : '<span class="asa-entrada" aria-hidden="true">' +
        '<svg viewBox="0 0 22 22" focusable="false">' +
        '<polygon class="punta-asa" points="19,11 5,3 9,11 5,19"/></svg></span>';
    const asaSalida = '<button type="button" class="flecha' +
      (salidaConectada ? " conectada" : "") + '" data-flecha="' +
      escapar(nodo.id) + '" aria-label="Conectar desde ' +
      escapar(nombreGenericoNodo(nodo)) + " «" +
      escapar(nombreNodoVisible(nodo)) +
      '»" title="Arrastra hasta otro nodo para conectar, o pulsa Enter y elige el destino con Tab">' +
      '<svg viewBox="0 0 22 22" aria-hidden="true" focusable="false">' +
      '<polygon class="punta-asa" points="20,11 4,3 8,11 4,19"/></svg></button>';
    const tresPuntos = '<button type="button" class="tres-puntos-nodo" ' +
      'data-tres-puntos="' + escapar(nodo.id) + '" aria-haspopup="menu" ' +
      'aria-label="Acciones de ' + escapar(nombreGenericoNodo(nodo)) +
      ' «' + escapar(nombreNodoVisible(nodo)) + '»">⋮</button>';
    const iconoNodo = nodo.tipo === "fuente" ? "▦"
      : nodo.tipo === "salida" ? "→"
      : nodo.tipo === "repetir" ? "↻"
      : ((accionNodo && accionNodo.icono) || "·");
    if (nodo.tipo === "repetir") {
      const recogida = Boolean(nodo.parametros && nodo.parametros.recogida) &&
        !cajaAbierta;
      elemento.innerHTML = '<div class="cabecera-caja">' +
        '<span class="icono-nodo" aria-hidden="true">' + iconoTrazoMedio("↻") + '</span>' +
        '<div class="texto-nodo"><div class="nombre">' + escapar(nombreGenericoNodo(nodo)) +
        '</div><div class="detalle">' + escapar(funcionNodo(nodo)) + "</div>" +
        '<span class="estado-nodo"></span></div>' +
        (cajaAbierta
          ? '<button type="button" class="boton secundario boton-caja" ' +
            'data-configurar-caja="' + escapar(nodo.id) +
            '">Configurar</button>'
          : '<button type="button" class="boton secundario boton-caja" ' +
            'data-abrir-caja="' + escapar(nodo.id) + '">Abrir caja</button>' +
            '<button type="button" class="boton secundario boton-caja" ' +
            'data-recoger-caja="' + escapar(nodo.id) + '">' +
            (recogida ? "Desplegar" : "Recoger") + "</button>") +
        "</div>" +
        tresPuntos + asaEntrada + asaSalida;
      lienzo.appendChild(elemento);
      prepararNodo(elemento, nodo);
      continue;
    }
    elemento.innerHTML = '<div class="banda-nodo">' +
      '<span class="icono-nodo" aria-hidden="true">' +
      iconoTrazoMedio(iconoNodo) + '</span></div>' +
      '<div class="texto-nodo">' +
      '<div class="nombre">' + escapar(nombreGenericoNodo(nodo)) + "</div>" +
      '<div class="detalle">' + escapar(funcionNodo(nodo)) + "</div>" +
      (accionNodo && accionNodo.avanzado
        ? '<span class="distintivo-retirado">Paso avanzado · código propio</span>'
        : "") +
      (nodo.retirada
        ? '<span class="distintivo-retirado">Paso retirado</span>' +
          '<span class="nota-retirado">Sigue funcionando; puedes ' +
          "sustituirlo por un paso del menú.</span>"
        : "") +
      '<span class="estado-nodo"></span></div>' +
      (nodo.tipo === "salida"
        ? '<button type="button" class="boton verde enviar" data-enviar="' +
          escapar(nodo.id) + '">Enviar a exportar</button>' : "") +
      tresPuntos + asaEntrada + asaSalida;
    lienzo.appendChild(elemento);
    prepararNodo(elemento, nodo);
  }
  /* Las conexiones las pinta pintarEstadosNodos al final, con las
     alturas ya definitivas de cada tarjeta. */
  /* «Añade un paso» vive fuera del lienzo, en su barra sobre
     la mesa: el lienzo queda limpio y ningún nodo tapado;
     nada se conecta solo. */
  const soloFuentes = estado.flujo.nodos.length > 0 &&
    estado.flujo.nodos.every((n) => n.tipo === "fuente");
  $("barra-anade-paso").hidden = !(soloFuentes && !cajaAbierta);
  $("lienzo-vacio").hidden = estado.flujo.nodos.length > 0;
  const fuentes = estado.flujo.nodos.filter((n) => n.tipo === "fuente").length;
  const salidas = estado.flujo.nodos.filter((n) => n.tipo === "salida").length;
  const cajas = estado.flujo.nodos.filter((n) => n.tipo === "repetir").length;
  $("resumen-lienzo").textContent = plural(fuentes, "fuente", "fuentes") + " · " +
    plural(estado.flujo.nodos.filter((n) => n.tipo === "accion").length, "paso", "pasos") +
    (cajas ? " · " + plural(cajas, "caja de repetición", "cajas de repetición") : "") +
    " · " + plural(salidas, "salida", "salidas");
  pintarBarraConexion();
  pintarSeleccionNodos();
  pintarBarraCaja();
  pintarEstadosNodos();
  pintarCuentasLienzo();
  if (listaPasosVisible) pintarListaPasos();
}
function pintarBarraCaja() {
  const caja = cajaAbiertaNodo();
  const barra = $("barra-caja");
  if (!barra) return;
  barra.hidden = !caja;
  barra.classList.toggle("visible", Boolean(caja));
  if (caja) {
    const columna = (caja.parametros && caja.parametros.columna) || "la columna";
    $("texto-barra-caja").innerHTML = "Dentro de <strong>«" +
      escapar(caja.nombre) + "»</strong>: estos pasos se hacen igual para " +
      "cada valor de «" + escapar(columna) + "» y al final se juntan. " +
      "Los cambios valen para todos los valores. Añade pasos desde la " +
      "cinta de arriba; Escape o «Volver» sale de la caja.";
  }
}
function abrirCaja(caja) {
  estado.cajaAbierta = caja.id;
  if (caja.parametros) caja.parametros.recogida = false;
  pintarLienzo();
  mostrarNodoNuevo(caja);
  anunciar("Dentro de «" + caja.nombre + "». Los pasos de dentro se " +
    "hacen igual para cada valor. Escape para volver al lienzo.");
  const volver = $("boton-volver-caja");
  if (volver) volver.focus();
}
function cerrarCaja() {
  const caja = cajaAbiertaNodo();
  estado.cajaAbierta = null;
  pintarLienzo();
  anunciar("De vuelta en el lienzo principal.");
  if (caja) {
    const elemento = document.querySelector(
      '[data-nodo="' + CSS.escape(String(caja.id)) + '"]');
    if (elemento) elemento.focus();
  }
}
/* una flecha recta siempre sale del
   centro de un lado de su tarjeta y llega, con la punta en el
   borde, al centro de un lado de la tarjeta destino. El eje se
   elige por la dirección dominante entre centros; si solo un eje
   separa las tarjetas, manda ese eje para no cruzarlas. Vale igual
   para nodos normales y para la caja grande de «Repetir por
   cada…», recogida o desplegada, porque se mide el rectángulo
   real ya pintado. */
const NORMAL_LADO = {
  izquierda: { x: -1, y: 0 },
  derecha: { x: 1, y: 0 },
  arriba: { x: 0, y: -1 },
  abajo: { x: 0, y: 1 },
};
const LADO_OPUESTO = {
  izquierda: "derecha", derecha: "izquierda",
  arriba: "abajo", abajo: "arriba",
};
function rectanguloNodo(nodo) {
  const elemento = $("lienzo").querySelector(
    '[data-nodo="' + CSS.escape(String(nodo.id)) + '"]');
  if (!elemento) return null;
  return {
    x: Number(nodo.x) || 0,
    y: Number(nodo.y) || 0,
    ancho: elemento.offsetWidth || 192,
    alto: elemento.offsetHeight || 96,
  };
}
function centroRectangulo(rect) {
  return { x: rect.x + rect.ancho / 2, y: rect.y + rect.alto / 2 };
}
function centroLado(rect, lado) {
  const centro = centroRectangulo(rect);
  if (lado === "izquierda") return { x: rect.x, y: centro.y };
  if (lado === "derecha") return { x: rect.x + rect.ancho, y: centro.y };
  if (lado === "arriba") return { x: centro.x, y: rect.y };
  return { x: centro.x, y: rect.y + rect.alto };
}
function ladosConexion(rectOrigen, rectDestino) {
  const centroOrigen = centroRectangulo(rectOrigen);
  const centroDestino = centroRectangulo(rectDestino);
  const dx = centroDestino.x - centroOrigen.x;
  const dy = centroDestino.y - centroOrigen.y;
  const separaX = rectDestino.x >= rectOrigen.x + rectOrigen.ancho ||
    rectDestino.x + rectDestino.ancho <= rectOrigen.x;
  const separaY = rectDestino.y >= rectOrigen.y + rectOrigen.alto ||
    rectDestino.y + rectDestino.alto <= rectOrigen.y;
  /* En diagonal manda la componente mayor; en empate, el flujo
     natural de arriba abajo. Si las tarjetas se solapan en un eje,
     el otro eje es el único que puede salir sin atravesarlas. */
  const horizontal = separaX && !separaY ? true
    : separaY && !separaX ? false
    : Math.abs(dx) > Math.abs(dy);
  if (horizontal) {
    return dx >= 0
      ? { origen: "derecha", destino: "izquierda" }
      : { origen: "izquierda", destino: "derecha" };
  }
  return dy >= 0
    ? { origen: "abajo", destino: "arriba" }
    : { origen: "arriba", destino: "abajo" };
}
function numeroSvg(valor) {
  return String(Math.round(valor * 100) / 100);
}
function trazoConexion(desde, ladoOrigen, hasta, ladoDestino, rectOrigen, rectDestino) {
  /* Un solo segmento recto diagonal serio entre el
     centro exacto del lado de salida y el de entrada. Sin curva,
     sin codo, sin panza.*/
  return {
    d: "M" + numeroSvg(desde.x) + " " + numeroSvg(desde.y) +
      " L" + numeroSvg(hasta.x) + " " + numeroSvg(hasta.y),
    medio: { x: (desde.x + hasta.x) / 2, y: (desde.y + hasta.y) / 2 },
  };
}
function puntosPunta(hasta, desde) {
  /* Cabeza triangular pequena de 15x17 alineada con el vector de
     la recta: en diagonal apunta en diagonal, y la punta aterriza
     exactamente en el borde (centro del lado destino). */
  const dx = hasta.x - desde.x, dy = hasta.y - desde.y;
  const largo = Math.hypot(dx, dy) || 1;
  const ux = dx / largo, uy = dy / largo;
  const base = { x: hasta.x - ux * 15, y: hasta.y - uy * 15 };
  const perpendicular = { x: -uy * 8.5, y: ux * 8.5 };
  return [
    hasta,
    { x: base.x + perpendicular.x, y: base.y + perpendicular.y },
    { x: base.x - perpendicular.x, y: base.y - perpendicular.y },
  ].map((punto) => numeroSvg(punto.x) + "," + numeroSvg(punto.y)).join(" ");
}
function geometriaConexion(rectOrigen, rectDestino) {
  const lados = ladosConexion(rectOrigen, rectDestino);
  const desde = centroLado(rectOrigen, lados.origen);
  const hasta = centroLado(rectDestino, lados.destino);
  const trazo = trazoConexion(
    desde, lados.origen, hasta, lados.destino, rectOrigen, rectDestino);
  return {
    desde, hasta,
    ladoOrigen: lados.origen,
    ladoDestino: lados.destino,
    d: trazo.d,
    medio: trazo.medio,
    punta: puntosPunta(hasta, desde),
  };
}
function pintarConexiones() {
  const svg = $("svg-conexiones");
  if (!svg || !estado.flujo) return;
  let html = "";
  for (const conexion of estado.flujo.conexiones) {
    if (esPuertoCaja(conexion)) continue;
    const origen = nodoDe(conexion.origen_id);
    const destino = nodoDe(conexion.destino_id);
    if (!origen || !destino) continue;
    const rectOrigen = rectanguloNodo(origen);
    const rectDestino = rectanguloNodo(destino);
    if (!rectOrigen || !rectDestino) continue;
    const geometria = geometriaConexion(rectOrigen, rectDestino);
    const clase = "linea-conexion" + (conexion.salida === "error" ? " error" : "") +
      (estado.conexionSeleccionada === conexion.id ? " seleccionada" : "");
    const clasePunta = "punta-conexion" +
      (conexion.salida === "error" ? " error" : "") +
      (estado.conexionSeleccionada === conexion.id ? " seleccionada" : "");
    html += '<path class="zona-clic" data-conexion="' + escapar(conexion.id) +
      '" d="' + geometria.d + '"/>' +
      '<path class="' + clase + '" data-conexion="' + escapar(conexion.id) +
      '" data-lado-origen="' + geometria.ladoOrigen +
      '" data-lado-destino="' + geometria.ladoDestino +
      '" d="' + geometria.d + '"/>' +
      '<polygon class="' + clasePunta + '" data-conexion="' +
      escapar(conexion.id) + '" points="' + geometria.punta + '"/>';
    if (conexion.salida === "error") {
      html += '<text class="marca-error" data-conexion="' + escapar(conexion.id) +
        '" x="' + numeroSvg(geometria.medio.x + 8) + '" y="' +
        numeroSvg(geometria.medio.y - 6) + '">!</text>';
    }
  }
  svg.innerHTML = html;
  svg.querySelectorAll("[data-conexion]").forEach((elemento) =>
    elemento.addEventListener("click", (evento) => {
      evento.stopPropagation();
      estado.conexionSeleccionada = elemento.dataset.conexion;
      pintarConexiones(); pintarBarraConexion();
    }));
}
function pintarBarraConexion() {
  const conexion = estado.flujo.conexiones
    .find((c) => c.id === estado.conexionSeleccionada);
  $("barra-conexion").classList.toggle("visible", Boolean(conexion));
  if (conexion) {
    const origen = nodoDe(conexion.origen_id);
    const destino = nodoDe(conexion.destino_id);
    $("texto-conexion").textContent = "Conexión elegida: «" + (origen ? origen.nombre : "?") +
      "» → «" + (destino ? destino.nombre : "?") + "» (" +
      (conexion.salida === "error" ? "salida de error" : "salida correcta") + "). " +
      "Pulsa Supr o el botón para quitarla.";
  }
}
async function quitarConexionSeleccionada() {
  if (!estado.conexionSeleccionada) return;
  const quitada = estado.flujo.conexiones
    .find((c) => c.id === estado.conexionSeleccionada);
  estado.flujo.conexiones = estado.flujo.conexiones
    .filter((c) => c.id !== estado.conexionSeleccionada);
  /* Quitar una tabla de un Apilar no pierde el resto: las entradas
     se renumeran en orden y los nombres de origen siguen a su tabla. */
  const destino = quitada ? nodoDe(quitada.destino_id) : null;
  if (destino && destino.accion === "apilar") {
    const restantes = estado.flujo.conexiones
      .filter((c) => c.destino_id === destino.id)
      .sort((a, b) => a.puerto - b.puerto);
    if (Array.isArray(destino.parametros?.origenes)) {
      destino.parametros.origenes = restantes.map((c) =>
        destino.parametros.origenes[c.puerto] ||
        (nodoDe(c.origen_id) || {}).nombre || "tabla " + (c.puerto + 1));
    }
    restantes.forEach((c, i) => { c.puerto = i; });
  }
  estado.conexionSeleccionada = null;
  pintarLienzo();
  if (await guardarFlujo("Conexión quitada correctamente."))
    invalidarPanelTrasFlujo();
}
$("boton-quitar-conexion").addEventListener("click", quitarConexionSeleccionada);
$("boton-volver-caja").addEventListener("click", cerrarCaja);
$("boton-configurar-caja").addEventListener("click", () => {
  const caja = cajaAbiertaNodo();
  if (caja) abrirEditor(caja);
});
document.addEventListener("keydown", (evento) => {
  const escribiendo = /INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName) ||
    document.activeElement.isContentEditable ||
    $("dialogo-nodo").open || $("dialogo-ayuda").open;
  const tecla = evento.key.toLowerCase();
  if ((evento.ctrlKey || evento.metaKey) && !escribiendo && estado.etapa === "trabajo" &&
    (tecla === "z" || tecla === "y")) {
    evento.preventDefault();
    viajarHistorial(tecla === "y" || evento.shiftKey ? 1 : -1);
    return;
  }
  if (evento.key === "Escape" && !document.querySelector("dialog[open]")) {
    /* De uno en uno: panel de pasos, menú, selector, conexión por teclado,
       panel (baja un nivel: amplio → vistazo → recogido) y conexión elegida.
       Los menús de proyecto se cierran con su propio Escape y no se tocan aquí. */
    if (!$("panel-pasos").hidden) {
      const chip = estado.panelPasos.grupo
        ? document.querySelector('[data-grupo-pasos="' +
            estado.panelPasos.grupo + '"]')
        : $("buscador-acciones");
      cerrarPanelPasos(chip);
    }
    else if ($("menu-contextual")) cerrarMenuContextual(true);
    else if ($("selector-salida")) cerrarSelectorSalida(true);
    else if (typeof listaPasosVisible !== "undefined" &&
        listaPasosVisible && estado.etapa === "trabajo" &&
        $("lista-pasos-trabajo").contains(document.activeElement) &&
        (listaPregunta ||
         document.activeElement.closest(".pregunta-conexion")) &&
        cancelarPreguntaLista()) {
      /* Escape cancela primero la pregunta abierta y
         devuelve el foco a quien la abrio; el panel y la
         seleccion se tocan en los siguientes Escape. */
      evento.preventDefault();
    }
    else if (document.querySelector(".menu-desplegable:not([hidden])")) {
      /* lo cierra su propio menú */
    }
    else if (estado.conexionTeclado) cancelarConexionTeclado();
    else if (estado.cajaAbierta && estado.panelEstado === "recogido") cerrarCaja();
    else if (estado.panelEstado !== "recogido" && !$("panel-datos").hidden) {
      evento.preventDefault();
      bajarNivelPanel(true);
    } else if (!$("panel-datos").hidden && estado.panelSeleccion) {
      /* En recogido, Escape deselecciona y el panel se va. */
      evento.preventDefault();
      deseleccionarPanel(true);
    } else if (estado.nodosSeleccionados.length) {
      limpiarSeleccionNodos(true);
    } else if (estado.conexionSeleccionada) {
      estado.conexionSeleccionada = null;
      pintarConexiones(); pintarBarraConexion();
    }
  }
  if ((evento.key === "Delete" || evento.key === "Backspace") && !escribiendo &&
    estado.etapa === "trabajo" && estado.conexionSeleccionada) {
    evento.preventDefault();
    quitarConexionSeleccionada();
  }
});
