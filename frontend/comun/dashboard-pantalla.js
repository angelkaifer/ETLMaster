"use strict";
function declararUnaPantalla(zona) {
  // Resumen y plantillas nacen en una pantalla; un panel libre
  // puede crecer (libertad de composición), pero se declara.
  const aviso = $("dashboard-una-pantalla");
  if (!aviso) return;
  // El propio aviso ocupa una fila de la barra y empuja el lienzo:
  // se mide sin su altura, o un panel que cabe seguiría declarado
  // largo por el aviso heredado del panel anterior.
  const altoAviso = aviso.hidden
    ? 0 : aviso.getBoundingClientRect().height + 10;
  const fin = zona.getBoundingClientRect().bottom + window.scrollY -
    altoAviso;
  const crece = !PD.editando && piezas().length &&
    fin > window.innerHeight + 4 &&
    document.documentElement.scrollHeight > window.innerHeight + 4;
  aviso.hidden = !crece;
  if (crece) {
    /* Una línea: el aviso no estrecha la barra ni empuja el
       lienzo hasta declarar largo un panel que sí cabía. */
    aviso.textContent = "Panel largo: crece más de una pantalla y se lee bajando.";
  }
}
const NOMBRES_TIPO = {
  indicador: "Indicador", grafico: "Gráfico", tabla: "Tabla de detalle", flujo: "Flujo",
  texto: "Texto", alerta: "Alerta", filtro: "Filtro",
};
function pintarInspector() {
  const zona = $("dashboard-inspector");
  if (!zona) return;
  // El inspector es un control de composición del taller: solo al
  // editar. En lectura el panel se lee sin controles de composición,
  // también en modo taller. Fuera del taller no aparece.
  const visible = definicion().modo_vista === "taller" && PD.editando;
  zona.hidden = !visible;
  if (!visible) return;
  let pieza = piezaPorId(PD.seleccionada);
  if (!pieza && piezas().length) {
    pieza = ordenLectura(piezas())[0];
    PD.seleccionada = pieza.id;
  }
  if (!pieza) {
    zona.innerHTML = "<h3>Inspector</h3><p class='suave'>Añade una pieza " +
      "editando el panel y aquí verás su título, posición, tamaño y bloqueo.</p>";
    return;
  }
  const editable = PD.editando;
  const posicionBloqueada = !editable || pieza.bloqueada;
  const origen = pieza.informe_id
    ? "Resultado enviado al dashboard"
    : "Pieza propia del panel";
  zona.innerHTML = "<h3>Inspector · " + escapar(pieza.titulo) + "</h3>" +
    '<p class="suave inspector-origen">' +
    escapar(nombreTipoPieza(pieza)) + " · " + origen +
    (editable ? "" : " · Estás leyendo: pulsa «Editar panel» para ajustar.") +
    "</p>" +
    '<label>Título <input type="text" maxlength="200" value="' +
    escapar(pieza.titulo) + '" data-inspector-titulo' +
    (editable ? "" : " disabled") + "></label>" +
    ["x", "y", "ancho", "alto"].map((campo) =>
      '<label>' + campo + ' <input type="number" min="0" max="24" value="' +
      pieza.posicion[campo] + '" data-inspector="' + campo + '"' +
      (posicionBloqueada ? " disabled" : "") + "></label>").join("") +
    '<label><input type="checkbox" data-inspector-bloqueada' +
    (pieza.bloqueada ? " checked" : "") + (editable ? "" : " disabled") +
    "> Bloqueada</label>" +
    (pieza.bloqueada
      ? '<p class="suave">Bloqueada: ni el lienzo ni el servidor la ' +
        "mueven ni la redimensionan. Desbloquéala para colocarla.</p>" : "") +
    (editable
      ? '<span class="fila-botones">' +
        '<button type="button" class="boton secundario" data-inspector-modificar>' +
        "Editar pieza</button>" +
        '<button type="button" class="boton secundario" data-inspector-duplicar>' +
        "Duplicar</button></span>"
      : "");
  const titulo = zona.querySelector("[data-inspector-titulo]");
  if (titulo) titulo.addEventListener("change", () => {
    const nuevo = titulo.value.trim();
    if (!nuevo) { mensaje("mensaje-informes", "Pon un título a la pieza.", "fallo"); return; }
    cambiar((def) => {
      const destino = def.piezas.find((p) => p.id === pieza.id);
      if (destino) {
        destino.titulo = nuevo;
        destino.opciones = destino.opciones || {};
        if (destino.opciones.arranque) {
          destino.opciones.arranque.titulo_manual = true;
        } else {
          destino.opciones.titulo_manual = true;
        }
      }
    }, "Renombrar pieza en el inspector");
  });
  zona.querySelectorAll("[data-inspector]").forEach((entrada) =>
    entrada.addEventListener("change", () => {
      cambiar((def) => {
        const destino = def.piezas.find((p) => p.id === pieza.id);
        if (destino && !destino.bloqueada) {
          destino.posicion[entrada.dataset.inspector] = Number(entrada.value);
        }
      }, "Ajustar pieza en el inspector");
    }));
  const casilla = zona.querySelector("[data-inspector-bloqueada]");
  if (casilla) casilla.addEventListener("change", () => {
    cambiar((def) => {
      const destino = def.piezas.find((p) => p.id === pieza.id);
      if (destino) destino.bloqueada = casilla.checked;
    }, "Bloquear o desbloquear pieza");
  });
  const modificar = zona.querySelector("[data-inspector-modificar]");
  if (modificar) modificar.addEventListener("click", () => abrirModificar(pieza.id));
  const duplicar = zona.querySelector("[data-inspector-duplicar]");
  if (duplicar) duplicar.addEventListener("click", () => duplicarPieza(pieza.id));
}
function huecoDebajoDe(original) {
  // La copia nace debajo de la original si cabe; si no, en el
  // primer hueco libre desde su fila hacia abajo, sin empujar a
  // las demás piezas del mapa ya compuesto.
  const ancho = original.posicion.ancho;
  const alto = original.posicion.alto;
  const ocupadas = piezas().map((p) => p.posicion);
  const libre = (x, y) => !ocupadas.some((o) =>
    x < o.x + o.ancho && o.x < x + ancho && y < o.y + o.alto && o.y < y + alto);
  const debajo = { x: original.posicion.x,
    y: original.posicion.y + alto, ancho, alto };
  if (libre(debajo.x, debajo.y)) return debajo;
  const fondo = ocupadas.reduce((max, o) => Math.max(max, o.y + o.alto), 0);
  for (let y = original.posicion.y; y <= fondo; y += 1) {
    for (let x = 0; x + ancho <= 12; x += 1) {
      if (libre(x, y)) return { x, y, ancho, alto };
    }
  }
  return { x: 0, y: fondo, ancho, alto };
}
function piezaDelAtajo() {
  /* Ctrl+D/Supr actúan sobre la pieza enfocada: tabular hasta el asa o un control de una
     pieza la señala para el atajo, aunque la «elegida» del
     inspector sea otra. Sin foco en ninguna pieza (barra de
     edición, por ejemplo) se cae a la elegida de siempre. */
  const activo = document.activeElement;
  const tarjeta = activo && activo.closest
    ? activo.closest("[data-pieza]") : null;
  if (tarjeta && piezaPorId(tarjeta.dataset.pieza)) {
    return tarjeta.dataset.pieza;
  }
  return PD.seleccionada;
}
function duplicarPieza(piezaId) {
  /* Duplicar dentro de la sesión de edición: la copia nace debajo
     de la original, seleccionada y resaltada, con aviso de dónde
     quedó (antes nacía abajo y no se enteraba).
     Sin guardar todavía: se deshace en la sesión y se persiste
     al pulsar Guardar, como el resto de la composición. */
  const original = piezaPorId(piezaId);
  if (!original) return;
  if (rechazoPieza61()) return;
  const copia = JSON.parse(JSON.stringify(original));
  copia.id = idNuevo("copia");
  copia.titulo = (original.titulo + " (copia)").slice(0, 200);
  copia.opciones = copia.opciones || {};
  if (copia.opciones.arranque) copia.opciones.arranque.titulo_manual = true;
  else copia.opciones.titulo_manual = true;
  copia.bloqueada = false;
  copia.posicion = huecoDebajoDe(original);
  cambiar((def) => { def.piezas.push(copia); }, "Duplicar pieza");
  PD.seleccionada = copia.id;
  pintarLienzoPanel();
  const tarjeta = document.querySelector(
    '[data-pieza="' + CSS.escape(copia.id) + '"]');
  if (tarjeta) {
    tarjeta.classList.add("pieza-recien-duplicada", "seleccionada");
    tarjeta.scrollIntoView({ block: "center", behavior: "auto" });
    // La barra de edición pegajosa no debe tapar la copia.
    setTimeout(() => window.scrollBy(0, 190), 450);
    tarjeta.focus({ preventScroll: true });
    setTimeout(() =>
      tarjeta.classList.remove("pieza-recien-duplicada"), 6000);
  }
  const texto = "Copia creada debajo de «" + original.titulo +
    "»: «" + copia.titulo + "», seleccionada y resaltada. " +
    "Cambios sin guardar en esta sesión.";
  mensaje("mensaje-informes", texto, "exito");
  anunciar(texto);
}
function compactarTrasBorrar(def) {
  // Borrar no deja huecos: gravedad hacia arriba hasta punto
  // fijo y, si una pieza queda encajada bajo otra, se corre a
  // la izquierda cuando eso le permite subir. Las bloqueadas
  // no se mueven y actúan de suelo.
  const solapan = (a, b) => a.x < b.x + b.ancho && b.x < a.x + a.ancho &&
    a.y < b.y + b.alto && b.y < a.y + a.alto;
  const choca = (pieza, posicion) => def.piezas.some((otra) =>
    otra !== pieza && solapan(posicion, otra.posicion));
  let cambio = true;
  while (cambio) {
    cambio = false;
    const ordenadas = [...def.piezas].sort((a, b) =>
      a.posicion.y - b.posicion.y || a.posicion.x - b.posicion.x);
    for (const pieza of ordenadas) {
      if (pieza.bloqueada) continue;
      while (pieza.posicion.y > 0 &&
          !choca(pieza, { ...pieza.posicion, y: pieza.posicion.y - 1 })) {
        pieza.posicion.y -= 1;
        cambio = true;
      }
      // Encajada: probar columnas a la izquierda desde las que
      // sí pueda subir; solo se mueve si gana altura.
      for (let x = pieza.posicion.x - 1; x >= 0; x -= 1) {
        const candidata = { ...pieza.posicion, x };
        if (!choca(pieza, candidata) &&
            !choca(pieza, { ...candidata, y: candidata.y - 1 }) &&
            candidata.y > 0) {
          pieza.posicion.x = x;
          cambio = true;
          break;
        }
      }
    }
  }
}
function quitarPieza(piezaId) {
  /* Foco tras quitar: el botón
     muere con la pieza y el foco caía a BODY. Queda en la
     pieza que ocupa su sitio (o la anterior, o «Añadir una
     pieza» si el panel queda en blanco). */
  const lista = piezas();
  const indice = lista.findIndex((p) => p.id === piezaId);
  const siguiente = lista[indice + 1] || lista[indice - 1] || null;
  if (PD.seleccionada === piezaId) {
    PD.seleccionada = siguiente ? siguiente.id : null;
  }
  cambiar((def) => {
    def.piezas = def.piezas.filter((p) => p.id !== piezaId);
    compactarTrasBorrar(def);
  }, "Quitar pieza");
  const destino = siguiente
    ? document.querySelector(
        '[data-pieza="' + CSS.escape(siguiente.id) + '"]')
    : $("dashboard-vacio-anadir");
  if (destino) {
    destino.scrollIntoView({ block: "nearest", behavior: "auto" });
    destino.focus({ preventScroll: true });
  }
}
let huecoVistaAmpliada = null;
let tarjetaPantallaCompleta = null;
let ultimaSalidaCompleta = 0;
function salirPantallaCompleta() {
  /* Marca de salida para que el gesto que
     sale no re-entre en otra pieza al caer el clic tras el
     cambio de layout. */
  ultimaSalidaCompleta = Date.now();
  if (document.fullscreenElement) {
    document.exitFullscreen();
    return;
  }
  document.querySelectorAll(".pieza-dashboard.vista-ampliada")
    .forEach((tarjeta) => {
      tarjeta.classList.remove("vista-ampliada");
      /* La tarjeta vuelve a su hueco de la rejilla. */
      if (huecoVistaAmpliada && huecoVistaAmpliada.isConnected) {
        huecoVistaAmpliada.replaceWith(tarjeta);
      }
      huecoVistaAmpliada = null;
      tarjetaPantallaCompleta = null;
      const salir = tarjeta.querySelector("[data-completa]");
      /* Retorno a viewport, sin
         esperar al siguiente Tab. */
      if (salir) enfocarVisible(salir);
    });
  for (const grafico of PD.graficos) {
    try { grafico.resize(); } catch (e) { /* fuera */ }
  }
}
function alternarPantallaCompleta(tarjeta) {
  /* El icono entra y sale: en pantalla completa, el mismo icono,
     el botón «Salir» y Esc salen. Si el navegador no deja
     pantalla completa, vista ampliada limpia con la misma
     salida: la tarjeta sale de la rejilla a un portal en body,
     porque dentro del item con transform de GridStack el
     position:fixed quedaba atrapado en la celda y se solapaba
     con las demás piezas cortando título y cifra. */
  if (document.fullscreenElement === tarjeta ||
      tarjeta.classList.contains("vista-ampliada")) {
    salirPantallaCompleta();
    anunciar("Has salido de la vista ampliada.");
    return;
  }
  if (Date.now() - ultimaSalidaCompleta < 700) return;
  cerrarDialogosDashboard();
  cerrarMenus();
  cerrarProcedencia();
  tarjetaPantallaCompleta = tarjeta;
  const preparar = () => {
    /* Vista detallada sin flotantes: la procedencia no se abre
       encima; su texto ya vive en «En detalle» y su botón sigue
       dentro de la pieza ampliada. */
    const salir = tarjeta.querySelector("[data-salir-completa]");
    if (salir) {
      salir.focus({ preventScroll: true });
      salir.scrollIntoView({ block: "nearest" });
    }
    requestAnimationFrame(() => {
      for (const grafico of PD.graficos) {
        try { grafico.resize(); } catch (e) { /* fuera */ }
      }
      ajustarTotalesVisibles();
    });
  };
  const vistaAmpliada = () => {
    huecoVistaAmpliada = document.createComment("hueco-vista-ampliada");
    tarjeta.replaceWith(huecoVistaAmpliada);
    document.body.appendChild(tarjeta);
    tarjeta.classList.add("vista-ampliada");
    preparar();
  };
  if (tarjeta.requestFullscreen) {
    const promesa = tarjeta.requestFullscreen();
    if (promesa && promesa.catch) {
      promesa.then(preparar).catch(vistaAmpliada);
    } else {
      preparar();
    }
  } else {
    vistaAmpliada();
  }
  anunciar("Vista ampliada de «" +
    (tarjeta.getAttribute("aria-label") || "la pieza") +
    "». Sal con el icono, con «Salir de pantalla completa» o con Esc.");
}
function textoBusquedaLocal(valor) {
  return String(valor ?? "").toLowerCase()
    .normalize("NFKD").replace(/[\u0300-\u036f]/g, "");
}
function pintarFilasDetalle(pieza, filasMuestra, totalCoincidencias, sumas) {
  const tarjeta = document.querySelector(
    '[data-pieza="' + CSS.escape(pieza.id) + '"]');
  if (!tarjeta) return;
  const estadoDetalle = PD.detalleEstado.get(pieza.id) || {};
  const visibles = filasMuestra.slice(0, FILAS_DETALLE_VISIBLES);
  const ordenable = { piezaId: pieza.id, titulo: pieza.titulo,
    orden: estadoDetalle.orden ||
      (pieza.datos.extras && pieza.datos.extras.orden_defecto) || null };
  const semantica = pieza.datos.extras &&
    pieza.datos.extras.columnas_semantica;
  const envoltura = tarjeta.querySelector(".pieza-cuerpo>.tabla-envoltura");
  if (envoltura) {
    envoltura.innerHTML = tablaHtmlDetalle(
      pieza.datos.columnas, visibles, semantica,
      { ...ordenable, compacta: true,
        contexto: "en la vista corta de «" + pieza.titulo + "»" });
  }
  const completa = tarjeta.querySelector("[data-tabla-completa]");
  if (completa) {
    completa.innerHTML = tablaHtmlDetalle(
      pieza.datos.columnas, filasMuestra, semantica,
      { ...ordenable,
        contexto: "en todas las filas de «" + pieza.titulo + "»" });
  }
  const resumenDetalle = tarjeta.querySelector(".resumen-detalle");
  if (resumenDetalle) {
    /* La nota de alcance no desaparece al buscar: con comparación puesta, el
       alcance se sigue declarando en la pieza mientras se
       busca dentro de ella. Antes se ocultaba con texto en
       el buscador y el alcance dejaba de decirse justo ahí.
       el resumen dice lo de ahora,
       sin residuales de la búsqueda anterior («Muestra de
       100 de 2.000» con 0 coincidencias, o «100 de 500» y
       «100 de 2.000» a la vez buscando «Sevilla»). Al
       limpiar vuelve el texto de nacimiento. */
    if (!resumenDetalle.dataset.resumenNacimiento) {
      resumenDetalle.dataset.resumenNacimiento =
        resumenDetalle.textContent;
    }
    const nacimiento = resumenDetalle.dataset.resumenNacimiento;
    const buscadoAhora = estadoDetalle.buscado || "";
    const baseFilas = (pieza.datos.cuentas &&
      pieza.datos.cuentas.filas_entrada) ??
      (pieza.datos.filas || []).length;
    const cuentaFilas = (n) => Number(n)
      .toLocaleString("es-ES", { useGrouping: "always" });
    if (buscadoAhora) {
      resumenDetalle.textContent = totalCoincidencias
        ? "Buscando «" + buscadoAhora + "»: " +
          cuentaFilas(totalCoincidencias) +
          (totalCoincidencias === 1
            ? " coincidencia de " : " coincidencias de ") +
          cuentaFilas(baseFilas) +
          " filas que pasan periodo y filtros; se enseñan " +
          cuentaFilas(filasMuestra.length) + "."
        : "Sin filas que coincidan con «" + buscadoAhora +
          "» entre las " + cuentaFilas(baseFilas) +
          " filas que pasan periodo y filtros.";
      if (/Sigue en el total/.test(nacimiento)) {
        resumenDetalle.textContent +=
          " Sigue en el total, sin recortar por la comparación.";
      }
    } else {
      resumenDetalle.textContent = nacimiento;
    }
    resumenDetalle.hidden = false;
    /* El texto «En detalle» de la pieza tampoco conserva la
       muestra de nacimiento mientras se busca: dice lo de
       ahora y al limpiar vuelve. */
    const detalleTexto = tarjeta.querySelector(
      ".pieza-ampliada-detalle p");
    if (detalleTexto) {
      if (!detalleTexto.dataset.resumenNacimiento) {
        detalleTexto.dataset.resumenNacimiento =
          detalleTexto.textContent;
      }
      detalleTexto.textContent = buscadoAhora
        ? resumenDetalle.textContent
        : detalleTexto.dataset.resumenNacimiento;
    }
  }
  if (!visibles.length && envoltura) {
    envoltura.innerHTML += '<p class="suave" role="status">' +
      (estadoDetalle.buscado
        ? "Sin filas que coincidan con «" +
          escapar(estadoDetalle.buscado) + "»."
        : "Sin filas en el recorte que miras.") + "</p>";
  }
  const verTodas = tarjeta.querySelector("[data-ver-todas]");
  if (verTodas) {
    /* Sin coincidencias no queda acción vacía «Ver todas
       las filas (0)». */
    const desplegable = verTodas.closest("details");
    if (desplegable) desplegable.hidden = !totalCoincidencias;
    verTodas.textContent = filasMuestra.length < totalCoincidencias
      ? "Ver la muestra de coincidencias (" + filasMuestra.length +
        " de " + Number(totalCoincidencias).toLocaleString("es-ES") + " filas)"
      : "Ver todas las filas (" + totalCoincidencias + ")";
  }
  PD.detalleEstado.set(pieza.id, { ...estadoDetalle, filas: visibles,
    coincidencias: totalCoincidencias,
    totalesBusqueda: (estadoDetalle.buscado || estadoDetalle.orden)
      ? { filas: totalCoincidencias, sumas: sumas || {} } : undefined });
  ajustarTotalesVisibles();
  /* Ordenar/buscar hace crecer las herramientas (el total suma
     su sufijo y envuelve a otra línea): con el suelo de la
     envoltura la pieza recorta y
     la celda sube lo justo en vez de aplastar la tabla. Al
     limpiar, el mismo reajuste devuelve la celda a una
     pantalla. En ampliada/pantalla completa sobra alto y no se
     toca la celda de detrás. */
  if (!tarjeta.classList.contains("vista-ampliada") &&
      !document.fullscreenElement) {
    requestAnimationFrame(() => {
      ajustarCeldaLienzo($("dashboard-lienzo"));
      /* Reajustar la celda movía el
         buscador enfocado fuera de viewport (y=2353) tras
         buscar; si el foco sigue en esta pieza, se trae a
         la vista sin mover el cursor. */
      if (tarjeta.contains(document.activeElement)) {
        mantenerFocoEnViewport(document.activeElement);
      }
    });
  }
}
async function refrescarDetalle(pieza) {
  /* Buscador y orden del detalle:
     el productor busca y ordena sobre TODAS las filas que pasan
     periodo y filtros y devuelve el total de coincidencias; el
     lienzo solo pinta la muestra que cabe. Antes se buscaba
     sobre las 100 filas de la muestra y el total mentía. */
  if (!pieza || !pieza.datos || !pieza.datos.columnas) return;
  const estadoDetalle = PD.detalleEstado.get(pieza.id) || {};
  const buscado = estadoDetalle.buscado || "";
  const orden = estadoDetalle.orden || null;
  const receta = (pieza.opciones && pieza.opciones.arranque) || {};
  if (!buscado && !orden) {
    pintarFilasDetalle(pieza, pieza.datos.filas || [],
      (pieza.datos.cuentas && pieza.datos.cuentas.filas_entrada) ??
        (pieza.datos.filas || []).length, null);
    return;
  }
  if (receta.rol === "detalle") {
    const secuencia = (PD.detalleSeq.get(pieza.id) || 0) + 1;
    PD.detalleSeq.set(pieza.id, secuencia);
    try {
      const detalle = await apiJson(
        "/api/proyectos/" + encodeURIComponent(estado.proyectoId) +
          "/dashboard/detalle",
        "POST", { definicion: definicion(), pieza_id: pieza.id,
          buscar: buscado || null,
          orden_columna: orden ? orden.columna : null,
          orden_direccion: orden ? orden.direccion : null });
      if (PD.detalleSeq.get(pieza.id) !== secuencia) return;
      pintarFilasDetalle(pieza, detalle.filas || [],
        detalle.total_filas, detalle.sumas || {});
      anunciar(detalle.total_filas +
        (detalle.total_filas === 1 ? " fila coincide" : " filas coinciden") +
        (buscado ? " con «" + buscado + "»" : "") +
        (orden ? "; ordenado por " + nombreOrdenLlano(orden.columna) + " " +
          (orden.direccion === "desc" ? "de mayor a menor" : "de menor a mayor") : "") +
        ".");
    } catch (error) {
      anunciar("No se ha podido buscar en el detalle: " + error.message);
    }
    return;
  }
  /* Pieza que no sale del arranque: sus filas son las que trae;
     se busca y ordena sobre ellas y el total lo dice. */
  const aguja = textoBusquedaLocal(buscado);
  let coincidencias = (pieza.datos.filas || []).filter((fila) =>
    !aguja || Object.values(fila).some((v) =>
      textoBusquedaLocal(v).includes(aguja)));
  if (orden) {
    const columna = (pieza.datos.columnas || [])
      .find((c) => c.nombre === orden.columna) || {};
    const clave = (fila) => {
      const valor = fila[orden.columna];
      if (valor === null || valor === undefined || valor === "") return null;
      if (["entero", "numero", "porcentaje"].includes(columna.tipo)) {
        const numero = Number(String(valor).replace(",", "."));
        return Number.isFinite(numero) ? numero : null;
      }
      if (["fecha", "fecha_hora", "hora"].includes(columna.tipo)) {
        const fecha = Date.parse(String(valor).replace(
          /^(\d{2})\/(\d{2})\/(\d{4})/, "$3-$2-$1"));
        return Number.isFinite(fecha) ? fecha : null;
      }
      if (columna.tipo === "si_no") {
        return valor === true || valor === "si" || valor === "sí" ? 1 : 0;
      }
      return textoBusquedaLocal(valor);
    };
    const conValor = coincidencias.filter((f) => clave(f) !== null);
    const sinValor = coincidencias.filter((f) => clave(f) === null);
    conValor.sort((a, b) => {
      const ka = clave(a); const kb = clave(b);
      const cmp = ka < kb ? -1 : ka > kb ? 1 : 0;
      return orden.direccion === "desc" ? -cmp : cmp;
    });
    coincidencias = conValor.concat(sinValor);
  }
  const semantica = (pieza.datos.extras &&
    pieza.datos.extras.columnas_semantica) || {};
  const sumas = {};
  for (const columna of pieza.datos.columnas || []) {
    if ((semantica[columna.nombre] || {}).agregacion !== "suma") continue;
    const valores = coincidencias
      .map((f) => Number(f[columna.nombre]))
      .filter((v) => Number.isFinite(v));
    if (valores.length) sumas[columna.nombre] = valores.reduce((a, b) => a + b, 0);
  }
  pintarFilasDetalle(pieza, coincidencias, coincidencias.length, sumas);
}
function enlazarPiezas(zona) {
  /* Flechas del grupo roving: una
     parada Tab por pieza y exploración por flechas dentro del
     grupo; la parada se mueve con el foco para volver a la
     misma opción al tabular de nuevo a la pieza. */
  zona.addEventListener("keydown", (evento) => {
    if (evento.__rovingTratado) return;
    const pasos = { ArrowRight: 1, ArrowDown: 1,
      ArrowLeft: -1, ArrowUp: -1 };
    if (!(evento.key in pasos) && evento.key !== "Home" &&
        evento.key !== "End") return;
    const boton = evento.target.closest &&
      evento.target.closest("[data-roving-grupo]");
    if (!boton) return;
    evento.__rovingTratado = true;
    const grupo = [...document.querySelectorAll(
      '[data-roving-grupo="' +
      CSS.escape(boton.dataset.rovingGrupo) + '"]')]
      .filter((nodo) => !nodo.disabled &&
        nodo.getClientRects().length);
    const indice = grupo.indexOf(boton);
    if (indice < 0 || grupo.length < 2) return;
    evento.preventDefault();
    evento.stopPropagation();
    const destino = evento.key === "Home" ? grupo[0]
      : evento.key === "End" ? grupo[grupo.length - 1]
      : grupo[(indice + pasos[evento.key] + grupo.length) %
          grupo.length];
    grupo.forEach((nodo) => {
      nodo.tabIndex = nodo === destino ? 0 : -1;
    });
    enfocarVisible(destino);
  });
  /* Al abrir el detalle dentro de una pieza, la tarjeta
     crece en la vista y empuja la página: nunca una
     ventanita con su propio scroll. */
  zona.querySelectorAll(".pieza-detalle").forEach((desplegable) => {
    desplegable.addEventListener("toggle", () => {
      if (desplegable.open) {
        setTimeout(
          () => expandirEnviadoMovil($("dashboard-lienzo")), 60);
      }
    });
  });
  zona.querySelectorAll("[data-procedencia-pieza]").forEach((boton) =>
    boton.addEventListener("click", (evento) => {
      evento.stopPropagation();
      const pieza = piezaPorId(boton.dataset.procedenciaPieza);
      if (pieza) abrirProcedenciaPieza(pieza, boton);
    }));
  zona.querySelectorAll("[data-reintentar-pieza]").forEach((boton) =>
    boton.addEventListener("click", (evento) => {
      evento.stopPropagation();
      recalcularAfectadas([boton.dataset.reintentarPieza],
        "Reintento");
    }));
  zona.querySelectorAll("[data-vista-detalle]").forEach((boton) =>
    boton.addEventListener("click", (evento) => {
      evento.stopPropagation();
      const [piezaId, clase, clave] =
        boton.dataset.vistaDetalle.split("|");
      const pieza = piezaPorId(piezaId);
      if (pieza) {
        detalleVista(pieza, clase, decodeURIComponent(clave || ""), boton);
      }
    }));
  zona.querySelectorAll("[data-vista-ver-todos]").forEach((boton) =>
    boton.addEventListener("click", (evento) => {
      evento.stopPropagation();
      const clave = boton.dataset.vistaVerTodos;
      if (PD.vistaExpandido.has(clave)) PD.vistaExpandido.delete(clave);
      else PD.vistaExpandido.add(clave);
      const pieza = piezaPorId(clave.split(":")[0]);
      if (pieza) repintarPieza(pieza);
    }));
  zona.querySelectorAll("[data-corte-enviado]").forEach((selector) =>
    selector.addEventListener("change", (evento) => {
      /* Filtro de la tarjeta: solo enseña el corte ya
         calculado en el banco; la elección se guarda en la
         receta para reabrir y exportar igual. */
      evento.stopPropagation();
      const pieza = piezaPorId(selector.dataset.corteEnviado);
      const recetaCorte = pieza && (recetaEnviado(pieza) ||
        (recetaVista(pieza) && recetaVista(pieza).vista === "banda"
          ? recetaVista(pieza) : null));
      if (!pieza || !recetaCorte) return;
      if (selector.value) {
        recetaCorte.corte_elegido = selector.value;
      } else {
        recetaCorte.corte_elegido = null;
      }
      repintarPieza(pieza);
      /* El alto se ajusta en vivo a los grupos que quedan
         visibles, sin esperar a guardar y reabrir. */
      ajustarAltoCorteEnVivo(pieza);
      programarGuardado("Enseñar un corte ya calculado");
      const nuevo = zona.querySelector(
        '[data-corte-enviado="' + pieza.id + '"]');
      if (nuevo) nuevo.focus({ preventScroll: true });
    }));
  zona.querySelectorAll("[data-vista-buscar]").forEach((entrada) =>
    entrada.addEventListener("input", () => {
      /* No esconder filas del DOM (solo
         existían las 8 enseñadas); guardar el texto y repintar
         la pieza, que busca sobre todas las filas. El repintado
         repone foco y cursor en el buscador. */
      const pieza = piezaPorId(entrada.dataset.vistaBuscar);
      if (!pieza) return;
      if (entrada.value) {
        PD.vistaBuscarTabla.set(pieza.id, entrada.value);
      } else {
        PD.vistaBuscarTabla.delete(pieza.id);
      }
      repintarPieza(pieza);
    }));
  zona.querySelectorAll("[data-vista-ordenar]").forEach((boton) =>
    boton.addEventListener("click", (evento) => {
      evento.stopPropagation();
      const pieza = piezaPorId(boton.dataset.vistaOrdenar);
      if (!pieza) return;
      const actual = PD.vistaOrdenTabla.get(pieza.id);
      if (actual === "desc") PD.vistaOrdenTabla.set(pieza.id, "asc");
      else if (actual === "asc") PD.vistaOrdenTabla.delete(pieza.id);
      else PD.vistaOrdenTabla.set(pieza.id, "desc");
      repintarPieza(pieza);
    }));
  zona.querySelectorAll("[data-pieza]").forEach((tarjeta) => {
    tarjeta.addEventListener("click", () => {
      PD.seleccionada = tarjeta.dataset.pieza;
      zona.querySelectorAll("[data-pieza]").forEach((otra) =>
        otra.classList.toggle("seleccionada", otra === tarjeta));
      pintarInspector();
    });
  });
  zona.querySelectorAll("[data-cruce-valor]").forEach((boton) => {
    const cruzar = (evento) => {
      evento.stopPropagation();
      const pieza = piezaPorId(boton.dataset.crucePieza);
      const receta = (pieza && pieza.opciones && pieza.opciones.arranque) || {};
      if (!receta.columna) return;
      /* Foco en el botón pulsado y de vuelta a su equivalente
         tras repintar: nunca a BODY. */
      boton.focus({ preventScroll: true });
      const etiquetaBoton = boton.getAttribute("aria-label");
      const promesa = boton.dataset.cruceValor === "Otros" &&
          esOtrosAgrupado(pieza)
        ? cruzarPorOtros(pieza, receta)
        : ponerCruce(
          receta.columna, boton.dataset.cruceValor, pieza.id);
      if (promesa && promesa.then) promesa.then(() => {
        if (document.activeElement !== document.body) return;
        const tarjeta = document.querySelector(
          '[data-pieza="' + CSS.escape(pieza.id) + '"]');
        const equivalente = tarjeta && [...tarjeta.querySelectorAll(
          "[data-cruce-valor]")].find((nodo) =>
          nodo.getAttribute("aria-label") === etiquetaBoton);
        if (equivalente) enfocarVisible(equivalente);
      });
    };
    enlazarActivacion(boton, cruzar);
  });
  zona.querySelectorAll("[data-geo-nivel]").forEach((boton) =>
    boton.addEventListener("click", (evento) => {
      evento.stopPropagation();
      const pieza = piezaPorId(boton.dataset.geoPieza);
      if (!pieza) return;
      const estadoGeo = PD.geoEstado.get(pieza.id) || {};
      if (boton.dataset.geoNivel === "comunidad") {
        PD.geoEstado.set(pieza.id, { nivel: "comunidad",
          comunidad: null, comunidadNombre: null,
          provincia: null, provinciaNombre: null });
      } else {
        estadoGeo.nivel = "provincia";
        estadoGeo.provincia = null;
        estadoGeo.provinciaNombre = null;
        PD.geoEstado.set(pieza.id, estadoGeo);
      }
      repintarPieza(pieza);
      anunciar("Mapa de «" + pieza.titulo + "»: " +
        (boton.dataset.geoNivel === "comunidad"
          ? "comunidades de España."
          : "provincias de " +
            (estadoGeo.comunidadNombre || "la comunidad") + "."));
    }));
  zona.querySelectorAll("[data-geo-ver]").forEach((boton) =>
    boton.addEventListener("click", (evento) => {
      evento.stopPropagation();
      const pieza = piezaPorId(boton.dataset.geoPieza);
      const fila = (PD.geoFilas.get(pieza.id) || [])[
        Number(boton.dataset.geoVer)];
      if (!pieza || !fila) return;
      profundizarGeo(pieza, fila);
    }));
  zona.querySelectorAll("[data-geo-filtrar]").forEach((boton) => {
    const filtrarGeo = (evento) => {
      evento.stopPropagation();
      const pieza = piezaPorId(boton.dataset.geoPieza);
      const fila = (PD.geoFilas.get(pieza.id) || [])[
        Number(boton.dataset.geoFiltrar)];
      const receta = (pieza && pieza.opciones &&
        pieza.opciones.arranque) || {};
      if (!pieza || !fila || !receta.columna) return;
      /* Foco en «Filtrar» y de vuelta a su equivalente tras
         repintar la pieza: nunca a BODY. */
      boton.focus({ preventScroll: true });
      const etiquetaBoton = boton.getAttribute("aria-label");
      const promesa = ponerCruce(receta.columna,
        fila.valoresOriginales[0], pieza.id,
        fila.valoresOriginales, fila.nombre);
      if (promesa && promesa.then) promesa.then(() => {
        if (document.activeElement !== document.body) return;
        const tarjeta = document.querySelector(
          '[data-pieza="' + CSS.escape(pieza.id) + '"]');
        const equivalente = tarjeta && [...tarjeta.querySelectorAll(
          "[data-geo-filtrar]")].find((nodo) =>
          nodo.getAttribute("aria-label") === etiquetaBoton);
        if (equivalente) enfocarVisible(equivalente);
      });
    };
    enlazarActivacion(boton, filtrarGeo);
  });
  zona.querySelectorAll("[data-asa-pieza]").forEach((asa) =>
    asa.addEventListener("keydown", (evento) => {
      const flechas = { ArrowLeft: [-1, 0], ArrowRight: [1, 0],
        ArrowUp: [0, -1], ArrowDown: [0, 1] };
      const paso = flechas[evento.key];
      if (!paso || !PD.editando) return;
      evento.preventDefault();
      evento.stopPropagation();
      const pieza = piezaPorId(asa.dataset.asaPieza);
      if (!pieza || pieza.bloqueada) {
        anunciar("Esta pieza está bloqueada: desbloquéala para moverla.");
        return;
      }
      const redimensiona = evento.shiftKey;
      /* Mover en la rejilla viva, como al arrastrar
mutar la posición y
         repintar el lienzo creaba solapes en la definición
         y GridStack al nacer empujaba piezas (la movida
         saltaba de fila, desplazaba la copia y hacia abajo
         no se movía). En la rejilla viva la pieza aterriza
         donde manda la flecha y las que estorban se corren
         declarándolo, sin solapar en silencio. */
      const antes = JSON.stringify(
        piezas().map((p) => p.posicion));
      const destino = redimensiona
        ? { w: Math.min(12 - pieza.posicion.x, Math.max(2,
              pieza.posicion.ancho + paso[0])),
            h: Math.min(12, Math.max(2,
              pieza.posicion.alto + paso[1])) }
        : { x: Math.min(12 - pieza.posicion.ancho,
              Math.max(0, pieza.posicion.x + paso[0])),
            y: Math.max(0, pieza.posicion.y + paso[1]) };
      const item = asa.closest(".grid-stack-item");
      const rehacerAntesTeclado = PD.rehacer;
      fotoParaDeshacer();
      if (PD.rejilla && item) {
        PD.moviendoTeclado = true;
        try {
          PD.rejilla.update(item, destino);
        } finally {
          PD.moviendoTeclado = false;
        }
        document.querySelectorAll(
          "#dashboard-rejilla .grid-stack-item")
          .forEach((elemento) => {
            const otra = piezaPorId(
              elemento.getAttribute("gs-id"));
            const nodo = elemento.gridstackNode || {};
            if (otra && !otra.bloqueada &&
                Number.isFinite(nodo.x)) {
              otra.posicion = { x: nodo.x, y: nodo.y,
                ancho: nodo.w, alto: nodo.h };
            }
          });
      } else {
        if (redimensiona) {
          pieza.posicion.ancho = destino.w;
          pieza.posicion.alto = destino.h;
        } else {
          pieza.posicion.x = destino.x;
          pieza.posicion.y = destino.y;
        }
        pintarLienzoPanel();
      }
      const despues = JSON.stringify(
        piezas().map((p) => p.posicion));
      if (despues === antes) {
        PD.historial.pop();
        PD.rehacer = rehacerAntesTeclado;
        actualizarDeshacer();
        anunciar("«" + pieza.titulo + "» ya está en el borde " +
          "de la rejilla: no se ha movido.");
        return;
      }
      marcarSucioSesion();
      pintarInspector();
      const movida = piezaPorId(pieza.id);
      const corridas = piezas().filter((p, indice) =>
        p.id !== pieza.id &&
        JSON.stringify(p.posicion) !==
          JSON.stringify(JSON.parse(antes)[indice])).length;
      anunciar("«" + pieza.titulo + "»: columna " +
        (movida.posicion.x + 1) + ", fila " + (movida.posicion.y + 1) +
        ", ancho " + movida.posicion.ancho + ", alto " +
        movida.posicion.alto + "." +
        (corridas
          ? " " + corridas + (corridas === 1
              ? " pieza que estorbaba se ha corrido"
              : " piezas que estorbaban se han corrido") +
            "; deshacer lo devuelve."
          : "") +
        " Cambios sin guardar en esta sesión.");
      reordenarRejillaPorPantalla();
      const nuevaAsa = document.querySelector(
        '[data-asa-pieza="' + CSS.escape(pieza.id) + '"]');
      if (nuevaAsa) enfocarVisible(nuevaAsa);
      requestAnimationFrame(ajustarTotalesVisibles);
    }));
  zona.querySelectorAll("[data-descargar-pdf]").forEach((boton) =>
    boton.addEventListener("click", (evento) => {
      evento.stopPropagation();
      exportarCopia(boton.dataset.descargarPdf, "pdf");
    }));
  zona.querySelectorAll("[data-editar-informe]").forEach((boton) =>
    boton.addEventListener("click", (evento) => {
      evento.stopPropagation();
      editarInforme(boton.dataset.editarInforme);
    }));
  zona.querySelectorAll("[data-ir-trabajo]").forEach((boton) =>
    boton.addEventListener("click", () => mostrarEtapa("trabajo")));
  zona.querySelectorAll("[data-exportar-copia]").forEach((boton) =>
    boton.addEventListener("click", (evento) => {
      evento.stopPropagation();
      exportarCopia(boton.dataset.exportarCopia, boton.dataset.formato);
    }));
  zona.querySelectorAll("[data-copia-bd]").forEach((boton) =>
    boton.addEventListener("click", (evento) => {
      evento.stopPropagation();
      abrirCopiaBd(boton.dataset.copiaBd);
    }));
  zona.querySelectorAll("[data-ver-pieza-banco]").forEach((boton) =>
    boton.addEventListener("click", (evento) => {
      evento.stopPropagation();
      estado.bancoPiezaPendiente = boton.dataset.verPiezaBanco;
      mostrarEtapa("salida");
    }));
  zona.querySelectorAll("[data-aviso-pieza]").forEach((boton) => {
    boton.addEventListener("click", (evento) => {
      evento.stopPropagation();
      abrirEditorAviso(boton.dataset.avisoPieza, boton);
    });
    boton.addEventListener("keydown", (evento) => {
      if (evento.key === "Enter" || evento.key === " ") {
        evento.preventDefault();
        evento.stopPropagation();
        abrirEditorAviso(boton.dataset.avisoPieza, boton);
      }
    });
  });
  zona.querySelectorAll("[data-completa]").forEach((boton) => {
    if (boton.dataset.enlazadoCompleta) return;
    boton.dataset.enlazadoCompleta = "1";
    const alternar = (evento) => {
      evento.stopPropagation();
      /* La tarjeta del propio icono: buscar por id encontraba
         el duplicado del lienzo tras repintar y el icono de la
         ampliada no salía. */
      const tarjeta = boton.closest("[data-pieza]") ||
        document.querySelector(
          '[data-pieza="' + CSS.escape(boton.dataset.completa) + '"]');
      if (tarjeta) alternarPantallaCompleta(tarjeta);
    };
    boton.addEventListener("click", alternar);
    /* Enter y Espacio entran igual que el ratón: sin depender del clic sintético del botón. */
    boton.addEventListener("keydown", (evento) => {
      if (evento.key === "Enter" || evento.key === " ") {
        evento.preventDefault();
        alternar(evento);
      }
    });
  });
  zona.querySelectorAll("[data-salir-completa]").forEach((boton) => {
    if (boton.dataset.enlazadoCompleta) return;
    boton.dataset.enlazadoCompleta = "1";
    boton.addEventListener("click", (evento) => {
      evento.stopPropagation();
      salirPantallaCompleta();
      anunciar("Has salido de la vista ampliada.");
    });
  });
  zona.querySelectorAll("[data-titulo-pieza]").forEach((entrada) =>
    entrada.addEventListener("change", () => {
      const titulo = entrada.value.trim();
      if (!titulo) { mensaje("mensaje-informes", "Pon un título a la pieza.", "fallo"); return; }
      cambiar((def) => {
        const destino = def.piezas.find((p) => p.id === entrada.dataset.tituloPieza);
        if (destino) {
          destino.titulo = titulo;
          destino.opciones = destino.opciones || {};
          if (destino.opciones.arranque) {
            destino.opciones.arranque.titulo_manual = true;
          } else {
            destino.opciones.titulo_manual = true;
          }
        }
      }, "Renombrar pieza");
    }));
  /* semántica fijada: Subir/Bajar cambia el orden
     de lectura con la vecina y recoloca el panel en filas
     sin solapar, tamaños intactos; un gesto, una foto de
     Deshacer. Si la pieza o su vecina está bloqueada, si ya
     está en el borde o si recolocar movería una bloqueada,
     no se mueve nada y se dice en llano. Persiste en la
     sesión como cualquier arrastre, sin tocar el dato; al
     volver a PC la composición es la dejada, en filas. */
  const moverPiezaG83 = (piezaId, direccion, boton) => {
    const orden = ordenLectura(piezas());
    const indice = orden.findIndex((p) => p.id === piezaId);
    const pieza = orden[indice];
    if (!pieza || !PD.editando) return;
    const vecina = orden[indice + direccion];
    if (!vecina) {
      anunciar("«" + pieza.titulo + "» ya está " +
        (direccion < 0 ? "la primera" : "la última") +
        " del panel: no se ha movido.");
      return;
    }
    if (pieza.bloqueada || vecina.bloqueada) {
      anunciar((pieza.bloqueada
        ? "«" + pieza.titulo + "» está bloqueada"
        : "«" + vecina.titulo + "» está bloqueada") +
        ": desbloquéala para " +
        (direccion < 0 ? "subir" : "bajar") +
        ". No se ha movido nada.");
      return;
    }
    /* Recolocado en filas de 12 sin solapar. */
    const nuevoOrdenPrevio = orden.slice();
    nuevoOrdenPrevio[indice] = vecina;
    nuevoOrdenPrevio[indice + direccion] = pieza;
    const destinos = new Map();
    let cx = 0, cy = 0, altoFila = 0;
    for (const p of nuevoOrdenPrevio) {
      const ancho = Math.min(12, p.posicion.ancho);
      if (cx + ancho > 12) { cx = 0; cy += altoFila; altoFila = 0; }
      destinos.set(p.id, { ...p.posicion, x: cx, y: cy, ancho });
      cx += ancho;
      altoFila = Math.max(altoFila, p.posicion.alto);
    }
    const bloqueadaMovida = nuevoOrdenPrevio.find((p) =>
      p.bloqueada && (destinos.get(p.id).x !== p.posicion.x ||
        destinos.get(p.id).y !== p.posicion.y));
    if (bloqueadaMovida) {
      anunciar("«" + bloqueadaMovida.titulo + "» está " +
        "bloqueada y recolocar el panel la movería: " +
        "desbloquéala para " +
        (direccion < 0 ? "subir" : "bajar") +
        ". No se ha movido nada.");
      return;
    }
    fotoParaDeshacer();
    for (const p of nuevoOrdenPrevio) p.posicion = destinos.get(p.id);
    PD.seleccionada = pieza.id;
    pintarLienzoPanel();
    marcarSucioSesion();
    const nuevoOrden = ordenLectura(piezas());
    const sitio = nuevoOrden.findIndex((p) => p.id === pieza.id) + 1;
    anunciar("«" + pieza.titulo + "» ahora va la " + sitio +
      " de " + nuevoOrden.length + ", " +
      (direccion < 0 ? "antes" : "después") + " de «" +
      vecina.titulo + "». Editar solo enseña distinto, nunca " +
      "toca el dato. Cambios sin guardar en esta sesión.");
    const equivalente = document.querySelector(
      (direccion < 0 ? '[data-subir-pieza="' : '[data-bajar-pieza="') +
      CSS.escape(pieza.id) + '"]');
    if (equivalente) enfocarVisible(equivalente);
    else if (boton && boton.isConnected) boton.focus();
  };
  zona.querySelectorAll("[data-subir-pieza]").forEach((boton) =>
    boton.addEventListener("click", () =>
      moverPiezaG83(boton.dataset.subirPieza, -1, boton)));
  zona.querySelectorAll("[data-bajar-pieza]").forEach((boton) =>
    boton.addEventListener("click", () =>
      moverPiezaG83(boton.dataset.bajarPieza, 1, boton)));
  zona.querySelectorAll("[data-quitar-pieza]").forEach((boton) =>
    boton.addEventListener("click", () => {
      /* Sin confirmación nativa: hay deshacer en la sesión
. Solo lo irreversible pide confirmación. */
      const pieza = piezaPorId(boton.dataset.quitarPieza);
      quitarPieza(boton.dataset.quitarPieza);
      anunciar("«" + (pieza ? pieza.titulo : "La pieza") +
        "» quitada. Puedes deshacerlo con «Deshacer» o Ctrl+Z " +
        "en esta sesión de edición.");
    }));
  zona.querySelectorAll("[data-bloquear]").forEach((boton) =>
    boton.addEventListener("click", () => {
      cambiar((def) => {
        const destino = def.piezas.find((p) => p.id === boton.dataset.bloquear);
        if (destino) destino.bloqueada = !destino.bloqueada;
      }, "Bloquear o desbloquear pieza");
    }));
  zona.querySelectorAll("[data-duplicar-pieza]").forEach((boton) =>
    boton.addEventListener("click", () =>
      duplicarPieza(boton.dataset.duplicarPieza)));
  zona.querySelectorAll("[data-modificar]").forEach((boton) =>
    boton.addEventListener("click", () => abrirModificar(boton.dataset.modificar)));
  zona.querySelectorAll("[data-compartir-pieza]").forEach((boton) =>
    boton.addEventListener("click", () =>
      abrirExportarPanel(boton.dataset.compartirPieza)));
  zona.querySelectorAll("[data-detalle-cifra]").forEach((boton) =>
    enlazarActivacion(boton, (evento) => {
      evento.stopPropagation();
      boton.focus({ preventScroll: true });
      bajarAlDetalle(boton.dataset.detalleCifra);
    }));
  zona.querySelectorAll("[data-detalle-contexto]").forEach((boton) =>
    enlazarActivacion(boton, (evento) => {
      evento.stopPropagation();
      boton.focus({ preventScroll: true });
      let contexto = null;
      if (boton.dataset.detalleColumna) {
        let valores = [];
        try {
          valores = JSON.parse(boton.dataset.detalleValores || "[]");
        } catch (e) { valores = []; }
        contexto = { columna: boton.dataset.detalleColumna, valores,
          ...(boton.dataset.detalleExcluir ? { excluir: true } : {}) };
      } else if (boton.dataset.detallePeriodo) {
        contexto = { periodo: boton.dataset.detallePeriodo };
      }
      bajarAlDetalle(boton.dataset.detalleContexto, contexto,
        boton.dataset.detalleEtiqueta,
        boton.dataset.detalleCifraTexto);
    }));
  zona.querySelectorAll("[data-cruce-periodo]").forEach((boton) => {
    const cruzarPeriodo = (evento) => {
      evento.stopPropagation();
      boton.focus({ preventScroll: true });
      const filtroPeriodo = (definicion().filtros || []).find((f) =>
        f.opciones && f.opciones.arranque &&
        f.opciones.arranque.rol === "filtro_periodo");
      if (!filtroPeriodo) return;
      const opcion = (filtroPeriodo.datos.opciones || []).find(
        (o) => String(o.valor) === boton.dataset.crucePeriodo);
      if (!opcion) return;
      const yaPuesto = String(filtroPeriodo.datos.seleccion) ===
        String(opcion.valor);
      aplicarInteraccion((def) => {
        const filtro = def.filtros.find(
          (f) => f.id === filtroPeriodo.id);
        if (filtro) {
          filtro.datos.seleccion = yaPuesto ? "todo" : opcion.valor;
        }
      }, afectadasArranque(null),
      yaPuesto ? "Filtro quitado: todo el periodo"
        : "Periodo " + opcion.etiqueta);
    };
    enlazarActivacion(boton, cruzarPeriodo);
  });
  zona.querySelectorAll(".pieza-detalle").forEach((detalle) =>
    detalle.addEventListener("toggle", () =>
      requestAnimationFrame(ajustarTotalesVisibles)));
  zona.querySelectorAll("[data-buscador-detalle]").forEach((entrada) => {
    let temporizador = null;
    entrada.addEventListener("input", () => {
      const pieza = piezaPorId(entrada.dataset.buscadorDetalle);
      if (!pieza || !pieza.datos) return;
      const estado = PD.detalleEstado.get(pieza.id) || {};
      PD.detalleEstado.set(pieza.id,
        { ...estado, buscado: entrada.value.trim() });
      clearTimeout(temporizador);
      temporizador = setTimeout(() => refrescarDetalle(pieza), 250);
    });
    entrada.addEventListener("search", () => {
      const pieza = piezaPorId(entrada.dataset.buscadorDetalle);
      if (pieza && entrada.value === "") {
        const estado = PD.detalleEstado.get(pieza.id) || {};
        PD.detalleEstado.set(pieza.id, { ...estado, buscado: "" });
        refrescarDetalle(pieza);
      }
    });
  });
  if (!zona.dataset.ordenDetalleEnlazado) {
    zona.dataset.ordenDetalleEnlazado = "1";
    const ordenarDesdeBoton = (boton) => {
      const pieza = piezaPorId(boton.dataset.ordenDetalle);
      if (!pieza) return;
      const estado = PD.detalleEstado.get(pieza.id) || {};
      const columna = boton.dataset.ordenColumna;
      const direccion = estado.orden &&
        estado.orden.columna === columna &&
        estado.orden.direccion === "asc" ? "desc" : "asc";
      PD.detalleEstado.set(pieza.id,
        { ...estado, orden: { columna, direccion } });
      refrescarDetalle(pieza).then(() => {
        const nuevo = document.querySelector(
          '[data-pieza="' + CSS.escape(pieza.id) + '"] ' +
          '.pieza-cuerpo>.tabla-envoltura ' +
          '[data-orden-columna="' + CSS.escape(columna) + '"]');
        if (nuevo && document.activeElement === document.body) {
          nuevo.focus({ preventScroll: true });
        }
      });
    };
    zona.addEventListener("click", (evento) => {
      if (evento.__ordenDetalleTratado) return;
      const boton = evento.target.closest("[data-orden-detalle]");
      if (!boton) return;
      evento.__ordenDetalleTratado = true;
      ordenarDesdeBoton(boton);
    });
    zona.addEventListener("keydown", (evento) => {
      /* Enter ordena: la cabecera es botón
         nativo con aria-sort, pero Enter no llegaba al clic
         delegado; Espacio y ratón siguen por clic. preventDefault
         evita que el clic nativo de Enter ordene dos veces. */
      if (evento.key !== "Enter") return;
      if (evento.__ordenDetalleTratado) return;
      const boton = evento.target.closest &&
        evento.target.closest("[data-orden-detalle]");
      if (!boton) return;
      /* La tarjeta repintada y el lienzo delegan los dos: sin
         guarda, Enter ordenaba dos veces y anunciaba desc
         quedando asc. */
      evento.__ordenDetalleTratado = true;
      evento.preventDefault();
      ordenarDesdeBoton(boton);
    });
  }
}
