"use strict";
/* El estado del panel manda
   desde la vigencia real del servidor, no desde la foto que
   trajo la carga de datos. Al editar, deshacer o terminar una
   ejecucion, la vigencia cambia y el distintivo, el resumen de
   la barra recogida y las cuentas dicen lo nuevo sin
   reseleccionar; nunca «Cambios» estando al dia ni dos textos
   contradictorios a la vez. La muestra se sigue diciendo
   muestra: es lo que el panel ensena. */
function estadoPanelVeraz() {
  const seleccion = estado.panelSeleccion;
  const datos = estado.panelDatos;
  if (!seleccion || !datos) return null;
  /* Sin distintivo de un paso fuera de la mesa: nunca «Sin
     cuenta…» pegado a «✓ Al día» con el paso ya fuera. */
  if (seleccion.tipo === "nodo" && estado.flujo &&
      !nodoDe(seleccion.id)) return null;
  const base = datos.estadoDatos || null;
  if (seleccion.tipo === "nodo" && seleccion.modo === "muestra" &&
      base && base.codigo === "muestra") return base;
  const vigencias = (estado.ejecucion && estado.ejecucion.datos &&
    estado.ejecucion.datos.nodos) || {};
  let vigencia = vigencias[seleccion.id] || null;
  if (!vigencia && seleccion.tipo === "fuente") {
    const nodoFuente = ((estado.flujo && estado.flujo.nodos) || [])
      .find((nodo) => nodo.tipo === "fuente" &&
        nodo.fuente_id === seleccion.id);
    vigencia = nodoFuente ? vigencias[nodoFuente.id] || null : null;
  }
  if (vigencia && vigencia.codigo) {
    const etiquetas = {
      actual: "✓ Ejecutado y al día",
      cambios_sin_ejecutar: "⚠ Cambios sin ejecutar",
      sin_ejecutar: "○ Sin ejecutar todavía",
      error: "✕ Error en la última ejecución",
      ejecutando: "◐ Ejecutando…",
      parcial: "◐ Parcial: no se completó para todos los valores",
      muestra: "◐ Muestra para preparar",
    };
    return {
      codigo: vigencia.codigo,
      /* En cuarentena manda su declaración, no la etiqueta genérica
         del estado de ejecución. */
      etiqueta: vigencia.cuarentena
        ? vigencia.etiqueta || "⚠ Código importado en cuarentena"
        : etiquetas[vigencia.codigo] || vigencia.etiqueta || "",
      ejecutado_en: vigencia.ejecutado_en ||
        (base ? base.ejecutado_en : null),
      cambios_sin_ejecutar: vigencia.codigo === "cambios_sin_ejecutar",
      motivo: vigencia.cuarentena
        ? vigencia.motivo || ""
        : base ? base.motivo || "" : "",
    };
  }
  if (!base) return null;
  /* Sin vigencia que mande, la foto de la carga se sanea: un
     solo texto, nunca «cambios» pegado a «al dia». */
  if (base.cambios_sin_ejecutar && /al día/i.test(base.etiqueta || ""))
    return { ...base, codigo: "cambios_sin_ejecutar",
      etiqueta: "⚠ Cambios sin ejecutar" };
  if (base.codigo === "actual" &&
      /cambios sin ejecutar/i.test(base.etiqueta || ""))
    return { ...base, etiqueta: "✓ Ejecutado y al día",
      cambios_sin_ejecutar: false };
  return base;
}
function pintarDistintivoPanel() {
  const distintivo = $("panel-datos-estado");
  if (!distintivo) return;
  const estadoDatos = estadoPanelVeraz();
  if (!estadoDatos || !estadoDatos.etiqueta) {
    distintivo.hidden = true;
    return;
  }
  let etiqueta = estadoDatos.etiqueta;
  if (estadoDatos.ejecutado_en && !/\d{1,2}:\d{2}/.test(etiqueta) &&
      /ejecutado/i.test(estadoDatos.codigo || etiqueta)) {
    const cuando = new Date(estadoDatos.ejecutado_en);
    if (!isNaN(cuando)) {
      etiqueta += " · " + cuando.toLocaleTimeString("es-ES", {
        timeZone: "Europe/Madrid", hour: "2-digit", minute: "2-digit" });
    }
  }
  distintivo.textContent = etiqueta;
  distintivo.className = "distintivo " + (
    estadoDatos.codigo === "cambios_sin_ejecutar" ||
    estadoDatos.codigo === "muestra" ||
    estadoDatos.codigo === "parcial" ||
    estadoDatos.codigo === "ejecutando"
      ? "estado-aviso"
      : /error/i.test(estadoDatos.codigo || etiqueta)
        ? "estado-error" : "estado-ok");
  distintivo.hidden = false;
}
/* Refresco ligero tras cambiar la vigencia: distintivo, resumen
   de la barra recogida y cuentas, sin repintar el cuerpo (la
   tabla, su desplazamiento y el foco quedan como estaban). */
function refrescarEstadoPanel() {
  if (!estado.panelSeleccion || !estado.panelDatos) return;
  const veraz = estadoPanelVeraz();
  if (veraz) estado.panelDatos.estadoDatos = veraz;
  const panel = $("panel-datos");
  if (!panel || panel.hidden) return;
  pintarDistintivoPanel();
  $("panel-datos-resumen").innerHTML = resumenBarraPanel();
  const cuentas = $("panel-datos-cuentas");
  const textoCuentas = textoCuentasPanel();
  const totalesLinea = estado.panelEstado === "vistazo" ||
      (estado.panelEstado === "amplio" && esMovilPanel())
    ? textoTotalesPanel(true) : "";
  cuentas.innerHTML = textoCuentas
    ? cuentasPanelHtml() +
      (totalesLinea ? " · " + escapar(totalesLinea) : "") : "";
  cuentas.hidden = !textoCuentas;
}

function resumenBarraPanel() {
  const seleccion = estado.panelSeleccion;
  if (!seleccion) return "";
  if (seleccion.tipo === "nodo" && estado.flujo &&
      !nodoDe(seleccion.id)) return "";
  const datos = estado.panelDatos;
  let texto = escapar(seleccion.nombre);
  if (datos) {
    texto += ' <span class="suave">· ' + cuentasPanelHtml() + "</span>";
    if (datos.totalFilasErrorGeneral > 0) {
      texto += ' <span class="panel-datos-errores">✕ Error en ' +
        numeroAgrupado(datos.totalFilasErrorGeneral) +
        (datos.totalFilasErrorGeneral === 1 ? " fila" : " filas") +
        "</span>";
    }
    const estadoVeraz = estadoPanelVeraz();
    if (estadoVeraz && estadoVeraz.etiqueta) {
      texto += ' <span class="suave">· ' +
        escapar(estadoVeraz.etiqueta) + "</span>";
    }
  } else if (seleccion.resumenLocal) {
    texto += ' <span class="suave">· ' + escapar(seleccion.resumenLocal) + "</span>";
  }
  const consulta = estado.panelConsulta;
  if (consulta && (consulta.buscar.trim() || consulta.soloErrores)) {
    texto += ' <span class="suave">· con búsqueda o filtro activo</span>';
  }
  return texto;
}

const esMovilPanel = () =>
  window.matchMedia("(max-width: 760px)").matches;

function pintarPanelDatos() {
  const panel = $("panel-datos");
  if (!panel) return;
  /* Solo con seleccion de esta etapa: sin seleccion no hay
     panel, ni hueco reservado, ni nada tapado. */
  const seleccionVisible = estado.panelSeleccion &&
    ETAPA_DE_SELECCION[estado.panelSeleccion.tipo] === estado.etapa &&
    !(estado.panelSeleccion.tipo === "nodo" && estado.flujo &&
      !nodoDe(estado.panelSeleccion.id))
    ? estado.panelSeleccion : null;
  const visible = Boolean(estado.proyectoId) && Boolean(seleccionVisible) &&
    ["llegada", "trabajo", "salida"].includes(estado.etapa);
  panel.hidden = !visible;
  document.body.classList.toggle("con-panel-datos", visible);
  if (!visible) {
    document.body.style.paddingBottom = "";
    document.documentElement.style.setProperty("--alto-panel-datos", "0px");
    aplicarPantallaPropiaPanel(false);
    return;
  }
  panel.className = "panel-datos " + estado.panelEstado;
  panel.setAttribute("aria-busy", String(estado.panelCargando));
  aplicarAlturaPanel();
  const seleccion = estado.panelSeleccion;
  const datos = estado.panelDatos;
  const consulta = estado.panelConsulta;

  $("panel-datos-resumen").innerHTML = resumenBarraPanel();
  const botonVer = $("panel-datos-ver");
  botonVer.disabled = !seleccion;
  botonVer.setAttribute("aria-label", seleccion
    ? "Ver datos de " + seleccion.nombre + " en vistazo"
    : "Ver datos: primero elige una fuente, un nodo o una salida");

  $("panel-datos-titulo").textContent = seleccion
    ? "Datos de " + (datos ? datos.nombre : seleccion.nombre) : "Datos";
  $("panel-datos-origen").textContent = datos && datos.origen ? datos.origen : "";
  /* Distintivo desde la vigencia real (estadoPanelVeraz): un
     solo texto veraz, nunca «cambios» pegado a «al dia». */
  pintarDistintivoPanel();
  $("panel-datos-contador").textContent = textoContadorPanel();
  /* Banda de error arriba; solo se reescribe si el texto cambia,
     para no reanunciarla al lector en cada repintado. */
  const banda = $("panel-datos-errores");
  const textoBanda = textoBandaErrorPanel();
  if (banda.dataset.texto !== textoBanda) {
    banda.dataset.texto = textoBanda;
    banda.innerHTML = textoBanda
      ? '<span class="icono-error-panel" aria-hidden="true">✕</span>' +
        "<span>" + escapar(textoBanda) + "</span>" : "";
  }
  banda.hidden = !textoBanda;
  /* Cuentas reconciliadas primero, tabla despues. En amplio los
     totales viven en el pie; en vistazo, y en movil amplio para
     que el pie no robe ficha, van nombrados en esta linea. */
  const cuentas = $("panel-datos-cuentas");
  const textoCuentas = textoCuentasPanel();
  estado.panelMovil = esMovilPanel();
  const totalesLinea = estado.panelEstado === "vistazo" ||
      (estado.panelEstado === "amplio" && estado.panelMovil)
    ? textoTotalesPanel(true) : "";
  cuentas.innerHTML = textoCuentas
    ? cuentasPanelHtml() +
      (totalesLinea ? " · " + escapar(totalesLinea) : "") : "";
  cuentas.hidden = !textoCuentas;
  /* Botones de tamano sincronizados en barra y cabecera. */
  document.querySelectorAll("[data-tamano-panel]").forEach((boton) => {
    boton.setAttribute("aria-pressed",
      String(boton.dataset.tamanoPanel === estado.panelEstado));
  });
  const nombreEtapa = { llegada: "Llegada", trabajo: "Trabajo",
    salida: "Salida" }[estado.etapa] || "Trabajo";
  /* en Trabajo movil se vuelve a la pieza por su
     nombre; ficha y error rojo se quedan. */
  const nodoVolver = estado.etapa === "trabajo" && esMovilG82() &&
      seleccion && seleccion.tipo === "nodo"
    ? nodoDe(seleccion.id) : null;
  if (nodoVolver) {
    const nombrePieza = nombrePiezaLista(nodoVolver);
    $("panel-datos-volver").innerHTML =
      '<span aria-hidden="true">‹</span> Volver a «' +
      escapar(nombrePieza) + "»";
    $("panel-datos-volver").setAttribute("aria-label",
      "Volver a «" + nombrePieza + "», la misma pieza seleccionada " +
      "en la lista");
  } else {
    $("panel-datos-volver").innerHTML =
      '<span aria-hidden="true">‹</span> Volver a ' + nombreEtapa;
    $("panel-datos-volver").setAttribute("aria-label",
      "Volver a " + nombreEtapa + ", a la misma pieza seleccionada");
  }

  const nodo = seleccion && seleccion.tipo === "nodo"
    ? nodoDe(seleccion.id) : null;
  $("panel-datos-editar").hidden = !(nodo && nodo.tipo !== "fuente");
  const botonMuestra = $("panel-datos-muestra");
  const esNodo = Boolean(seleccion && seleccion.tipo === "nodo");
  botonMuestra.hidden = !esNodo;
  if (esNodo) {
    botonMuestra.textContent = seleccion.modo === "muestra"
      ? "Ver resultado guardado" : "Ver muestra";
  }

  const conmutador = $("panel-datos-conmutador");
  const hayErrores = (datos && datos.totalFilasErrorGeneral > 0) ||
    Boolean(consulta && consulta.soloErrores);
  conmutador.hidden = !hayErrores;
  $("panel-datos-todas").setAttribute("aria-pressed",
    String(!(consulta && consulta.soloErrores)));
  const botonSolo = $("panel-datos-solo-errores");
  botonSolo.setAttribute("aria-pressed",
    String(Boolean(consulta && consulta.soloErrores)));
  botonSolo.textContent = "Solo filas con errores" +
    (datos ? " (" + numeroAgrupado(datos.totalFilasError) + ")" : "");

  const buscador = $("panel-datos-buscar");
  if (document.activeElement !== buscador) {
    buscador.value = consulta ? consulta.buscar : "";
  }
  $("panel-datos-limpiar").hidden = !(consulta && consulta.buscar);

  const botonAmpliar = $("panel-datos-ampliar");
  if (estado.panelEstado === "amplio") {
    botonAmpliar.innerHTML = 'Recoger <span aria-hidden="true">▾</span>';
    botonAmpliar.setAttribute("aria-label",
      "Recoger el panel de datos a vistazo");
  } else {
    botonAmpliar.innerHTML = 'Ampliar <span aria-hidden="true">⤢</span>';
    botonAmpliar.setAttribute("aria-label",
      "Ampliar el panel de datos a casi toda la ventana");
  }

  pintarCuerpoPanel();
  pintarPiePanel();
  aplicarPantallaPropiaPanel(true);
  actualizarPaddingCuerpo();
  actualizarAriaAlturaPanel();
  /* Si el panel acaba de crecer (llegaron los datos y su
     resumen envuelve mas), el foco reciente de la lista se
     vuelve a dejar entero sobre el panel ya pintado. */
  reasegurarFocoListaTrasPanel();
}

/* Movil pantalla propia: abierto, el fondo queda inerte y el
   foco entra en el panel; Volver devuelve a la misma pieza. */
function aplicarPantallaPropiaPanel(visible) {
  const movil = window.matchMedia("(max-width: 760px)").matches;
  const propia = Boolean(visible) && movil &&
    estado.panelEstado !== "recogido";
  document.body.classList.toggle("panel-pantalla-propia", propia);
  for (const elemento of [document.querySelector("header.barra"),
      $("franja-estado"), $("contenido")]) {
    if (elemento) elemento.inert = propia;
  }
  if (propia && !$("panel-datos").contains(document.activeElement)) {
    $("panel-datos-titulo").focus({ preventScroll: true });
  }
}
const esEstrechoFichaG84 = () =>
  window.matchMedia("(max-width: 760px)").matches;
const esFichaPanel = () => esEstrechoFichaG84() &&
  estado.panelVistaDatos !== "tabla";
function textosFichaTabla(enTabla, corto) {
  if (corto) return enTabla
    ? "En Tabla se desplaza de lado; en Ficha, no."
    : "Ficha sin desplazamiento de lado; Tabla se " +
      "desplaza de lado.";
  return enTabla
    ? "Estás en Tabla: se desplaza de lado para ver todas " +
      "las columnas. Vuelve a Ficha y el desplazamiento se quita."
    : "En estrecho cada fila es una ficha, sin desplazamiento " +
      "de lado. La tabla solo si la pides: ahí sí se desplaza " +
      "de lado.";
}
function conmutadorFichaTablaHtml(vista, corto) {
  const enTabla = vista === "tabla";
  return '<div class="conmutador-ficha-tabla" role="group" ' +
    'aria-label="Cómo leer la tabla ancha: ficha por fila o tabla">' +
    '<span class="grupo-ficha-tabla">' +
    '<button type="button" data-vista-datos="ficha" aria-pressed="' +
    String(!enTabla) + '">Ficha</button>' +
    '<button type="button" data-vista-datos="tabla" aria-pressed="' +
    String(enTabla) + '">Tabla</button></span>' +
    '<p class="aviso-ficha-tabla">' +
    textosFichaTabla(enTabla, corto) + "</p></div>";
}


/* ficha por fila generica para las tablas anchas que
   no son el panel (previa del editor, previa del banco, pieza
   y detalle del Dashboard). Observa las envolturas nuevas y
   les pone conmutador Ficha/Tabla solo en <=760; la ficha se
   construye de la propia tabla pintada, sin recalcular. */
function fichaGenericaG84(tabla) {
  /* Nombre y tipo separados siempre: la cabecera del
     editor los trae en nodos pegados sin espacio y el
     textContent los fundia («clientetexto»); el tipo se
     saca a su span, como en la ficha del panel. */
  const cabeceras = [...tabla.querySelectorAll("thead th")]
    .map((th) => {
      const tipo = th.querySelector(".tipo-columna, .tipo");
      const nombre = [...th.childNodes]
        .filter((nodo) => nodo !== tipo)
        .map((nodo) => nodo.textContent.trim())
        .filter(Boolean).join(" ");
      return { nombre: nombre || th.textContent.trim()
          .replace(/\s+/g, " "),
        tipo: tipo ? tipo.textContent.trim() : "" };
    });
  const filas = [...tabla.querySelectorAll("tbody tr")];
  const ficha = document.createElement("div");
  ficha.className = "ficha-generica";
  ficha.setAttribute("role", "region");
  ficha.setAttribute("aria-label",
    "Ficha por fila de la tabla ancha");
  filas.forEach((tr, indiceFila) => {
    const celdas = [...tr.children];
    const articulo = document.createElement("article");
    articulo.className = "ficha-fila";
    const titulo = document.createElement("h3");
    const numero = document.createElement("span");
    numero.className = "ficha-numero";
    numero.textContent = "Fila " + (indiceFila + 1);
    titulo.appendChild(numero);
    if (cabeceras[0] && celdas[0]) {
      const columna = document.createElement("span");
      columna.className = "ficha-titulo-columna";
      columna.textContent = " · " + cabeceras[0].nombre;
      if (cabeceras[0].tipo) {
        const tipo = document.createElement("span");
        tipo.className = "tipo";
        tipo.textContent = " " + cabeceras[0].tipo;
        columna.appendChild(tipo);
      }
      columna.appendChild(document.createTextNode(" "));
      const valor = document.createElement("span");
      valor.className = "ficha-titulo-valor";
      const texto = celdas[0].textContent.trim();
      valor.textContent = texto + (texto === "—" || !texto
        ? " (vacío)" : "");
      titulo.append(columna, valor);
    }
    articulo.appendChild(titulo);
    const dl = document.createElement("dl");
    celdas.forEach((celda, indice) => {
      if (indice === 0) return;
      const campo = document.createElement("div");
      campo.className = "ficha-campo";
      const dt = document.createElement("dt");
      const cabecera = cabeceras[indice];
      dt.textContent = (cabecera && cabecera.nombre) ||
        ("Columna " + (indice + 1));
      if (cabecera && cabecera.tipo) {
        const tipo = document.createElement("span");
        tipo.className = "tipo";
        tipo.textContent = " " + cabecera.tipo;
        dt.appendChild(tipo);
      }
      const dd = document.createElement("dd");
      const texto = celda.textContent.trim()
        .replace(/\s+/g, " ");
      dd.textContent = texto + (texto === "—" || !texto
        ? " (vacío)" : "");
      if (celda.classList.contains("mala")) dd.className = "mala";
      campo.append(dt, dd);
      dl.appendChild(campo);
    });
    articulo.appendChild(dl);
    ficha.appendChild(articulo);
  });
  return ficha;
}
function mejorarTablaFichaG84(envoltura) {
  if (!envoltura || envoltura.dataset.fichaG84) return;
  const tabla = envoltura.querySelector("table");
  if (!tabla || !tabla.querySelector("tbody tr")) return;
  envoltura.dataset.fichaG84 = "1";
  const ficha = fichaGenericaG84(tabla);
  const corto = Boolean(envoltura.closest(
    "#nodo-previa, #previa-pieza-banco"));
  const conmutador = document.createElement("div");
  conmutador.innerHTML = conmutadorFichaTablaHtml("ficha", corto);
  const barra = conmutador.firstElementChild;
  envoltura.before(barra);
  envoltura.after(ficha);
  const aplicar = (vista) => {
    const enTabla = vista === "tabla";
    envoltura.hidden = !enTabla;
    ficha.hidden = enTabla;
    barra.querySelectorAll("[data-vista-datos]")
      .forEach((boton) => boton.setAttribute("aria-pressed",
        String(boton.dataset.vistaDatos === vista)));
    barra.querySelector(".aviso-ficha-tabla").textContent =
      textosFichaTabla(enTabla, corto);
  };
  barra.querySelectorAll("[data-vista-datos]")
    .forEach((boton) => boton.addEventListener("click", () => {
      aplicar(boton.dataset.vistaDatos);
      anunciar(boton.dataset.vistaDatos === "tabla"
        ? "Tabla: se desplaza de lado para ver todas las columnas."
        : "Ficha por fila: sin desplazamiento de lado.");
    }));
  const estrecho = window.matchMedia("(max-width: 760px)");
  const sincronizar = () => {
    barra.hidden = !estrecho.matches;
    if (!estrecho.matches) {
      envoltura.hidden = false;
      ficha.hidden = true;
    } else {
      const vista = barra.querySelector(
        '[data-vista-datos="tabla"]')
        .getAttribute("aria-pressed") === "true"
        ? "tabla" : "ficha";
      aplicar(vista);
    }
  };
  estrecho.addEventListener("change", sincronizar);
  sincronizar();
}
function barrerTablasFichaG84(raiz) {
  (raiz || document).querySelectorAll(
    ".tabla-resultante-envoltura, .enviado-tabla-envoltura")
    .forEach(mejorarTablaFichaG84);
}
new MutationObserver((mutaciones) => {
  for (const mutacion of mutaciones) {
    for (const nodo of mutacion.addedNodes) {
      if (nodo.nodeType !== 1) continue;
      if (nodo.matches && nodo.matches(
          ".tabla-resultante-envoltura, .enviado-tabla-envoltura")) {
        mejorarTablaFichaG84(nodo);
      } else if (nodo.querySelectorAll) {
        barrerTablasFichaG84(nodo);
      }
    }
  }
}).observe(document.body, { childList: true, subtree: true });
barrerTablasFichaG84(document);

function textoVacioPanel() {
  const consulta = estado.panelConsulta;
  if (consulta && consulta.buscar.trim()) {
    return "Ninguna fila coincide con «" + consulta.buscar.trim() +
      "». Prueba con otro texto o limpia la búsqueda.";
  }
  if (consulta && consulta.soloErrores) {
    return "No hay filas con errores. Todo encaja.";
  }
  return "Todavía no hay filas que mostrar.";
}

/* Estrecho/movil: ficha campo a campo, cada fila su tarjeta con
   campo y valor; ordenar con su propio selector, sin perderlo. */
function fichaPanelHtml() {
  const datos = estado.panelDatos;
  const consulta = estado.panelConsulta;
  const columnas = datos.columnas;
  let html = '<div class="panel-datos-ficha" id="panel-datos-tabla" ' +
    'role="region" aria-label="Ficha de datos de ' +
    escapar(datos.nombre) + '">';
  html += '<div class="ficha-ordenar">' +
    '<label for="panel-datos-ordenar-ficha">Ordenar por</label>' +
    '<select id="panel-datos-ordenar-ficha" aria-label="Ordenar por">' +
    '<option value="">Orden de llegada</option>' +
    columnas.map((columna) => '<option value="' +
      escapar(columna.nombre) + '"' +
      (consulta && consulta.ordenar === columna.nombre
        ? " selected" : "") + ">" + escapar(columna.nombre) +
      (columna.tipo ? " (" + escapar(nombreTipo(columna.tipo)) + ")"
        : "") + "</option>").join("") +
    "</select>" +
    '<button type="button" class="boton secundario" ' +
    'id="panel-datos-direccion-ficha" aria-label="Cambiar el ' +
    'sentido del orden">' +
    (consulta && consulta.direccion === "desc"
      ? "De mayor a menor ↓" : "De menor a mayor ↑") +
    "</button></div>";
  if (!datos.filasPanel.length) {
    html += '<div class="panel-datos-estado">' +
      escapar(textoVacioPanel()) +
      (consulta && consulta.buscar.trim()
        ? ' <button type="button" class="boton secundario" ' +
          'id="panel-datos-limpiar-vacio">Limpiar la búsqueda</button>'
        : "") + "</div>";
  }
  for (const fila of datos.filasPanel) {
    const malas = fila.columnas_malas || [];
    const primera = columnas[0];
    const valorPrimera = primera
      ? (Array.isArray(fila.valores) ? fila.valores[0]
        : (fila.valores ? fila.valores[primera.nombre] : undefined))
      : undefined;
    html += '<article class="ficha-fila' +
      (fila.es_error ? " fila-error" : "") + '"><h3>' +
      '<span class="ficha-numero">Fila ' +
      numeroAgrupado(fila.numero) + "</span>" +
      (primera
        ? ' · <span class="ficha-titulo-columna">' +
          escapar(primera.nombre) + '</span> ' +
          '<span class="ficha-titulo-valor">' +
          escapar(formatearValorPanel(valorPrimera, primera,
            malas.includes(primera.nombre))) +
          (valorPrimera === null || valorPrimera === undefined ||
            valorPrimera === "" ? " (vacío)" : "") + "</span>"
        : "") +
      (fila.es_error
        ? ' <span class="ficha-error">✕ con error</span>' : "") +
      "</h3><dl>";
    for (let indice = 1; indice < columnas.length; indice += 1) {
      const columna = columnas[indice];
      const valor = Array.isArray(fila.valores)
        ? fila.valores[indice]
        : (fila.valores ? fila.valores[columna.nombre] : undefined);
      const esMala = malas.includes(columna.nombre);
      const numerica = esColumnaNumerica(columna) ||
        typeof valor === "number";
      html += '<div class="ficha-campo"><dt>' +
        escapar(columna.nombre) +
        (columna.tipo
          ? ' <span class="tipo">' + escapar(nombreTipo(columna.tipo)) +
            "</span>" : "") +
        (columna.con_aviso
          ? '<span class="solo-lector">, con valores que no ' +
            "encajan</span>" : "") +
        '</dt><dd class="' + (esMala ? "mala" : "") +
        (numerica ? " numerica" : "") + '">' +
        (esMala ? '<span aria-hidden="true">⚠ </span>' +
          '<span class="solo-lector">valor que no encaja: </span>' : "") +
        escapar(formatearValorPanel(valor, columna, esMala)) +
        (valor === null || valor === undefined || valor === ""
          ? " (vacío)" : "") +
        "</dd></div>";
    }
    if (fila.es_error && fila.motivo) {
      html += '<div class="ficha-campo"><dt>Motivo</dt>' +
        '<dd class="mala">' + escapar(fila.motivo) + "</dd></div>";
    }
    html += "</dl></article>";
  }
  return html + "</div>";
}

function tablaPanelHtml() {
  if (esFichaPanel()) return fichaPanelHtml();
  const datos = estado.panelDatos;
  const consulta = estado.panelConsulta;
  const columnas = datos.columnas;
  const hayMotivo = datos.filasPanel.some((fila) =>
    fila.es_error && fila.motivo);
  let html = '<div class="tabla-panel-envoltura" id="panel-datos-tabla" ' +
    'tabindex="0" role="region" aria-label="Tabla de datos de ' +
    escapar(datos.nombre) + '"><table class="datos tabla-panel">' +
    '<caption class="solo-lector">Datos de ' + escapar(datos.nombre) + ". " +
    escapar(textoContadorPanel()) + "</caption><thead><tr>" +
    '<th scope="col" class="numero" aria-label="Número de fila">#</th>';
  for (const columna of columnas) {
    const ordenada = consulta && consulta.ordenar === columna.nombre;
    const direccion = ordenada ? consulta.direccion : "";
    const soloErrores = Boolean(consulta && consulta.soloErrores);
    html += '<th scope="col"' + (esColumnaNumerica(columna) ? ' class="numerica"' : "") +
      (ordenada
        ? ' aria-sort="' +
          (direccion === "desc" ? "descending" : "ascending") + '"' : "") +
      '><span class="cabecera-columna">' +
      '<button type="button" class="ordenar" data-ordenar="' +
      escapar(columna.nombre) + '">' +
      '<span class="solo-lector">Ordenar por </span>' +
      "<span>" + escapar(columna.nombre) + "</span>" +
      (columna.tipo
        ? '<span class="tipo">' + escapar(nombreTipo(columna.tipo)) + "</span>" : "") +
      '<span class="flecha-orden" aria-hidden="true">' +
      (ordenada ? (direccion === "desc" ? "↓" : "↑") : "↕") + "</span>" +
      '<span class="solo-lector">' +
      (columna.con_aviso ? ", con valores que no encajan" : "") +
      (ordenada
        ? ". Ahora ordenada de " +
          (direccion === "desc" ? "mayor a menor" : "menor a mayor") +
          "; pulsa para cambiar el orden"
        : "; pulsa para ordenar de menor a mayor") +
      "</span></button>" +
      /* El ⚠ es su propio botón, hermano del de ordenar (nunca
         anidado): alterna «solo filas con errores». */
      (columna.con_aviso
        ? '<button type="button" class="aviso-columna-boton" ' +
          'data-solo-errores-columna="' + escapar(columna.nombre) + '" ' +
          'aria-pressed="' + String(soloErrores) + '" ' +
          'aria-label="' + (soloErrores
            ? "Estás viendo solo las filas con errores. Pulsa el aviso " +
              "de «" + escapar(columna.nombre) +
              "» otra vez para ver todas las filas"
            : "Ver solo las filas con errores: hay valores que no " +
              "encajan en «" + escapar(columna.nombre) + "»") + '" ' +
          'title="' + (soloErrores
            ? "Viendo solo las filas con errores; pulsa para ver todas"
            : "Ver solo las filas con errores") + '">' +
          '<span aria-hidden="true">⚠</span></button>'
        : "") +
      "</span></th>";
  }
  if (hayMotivo) html += '<th scope="col">Motivo</th>';
  html += "</tr></thead><tbody>";
  if (!datos.filasPanel.length) {
    html += '<tr><td colspan="' + (columnas.length + 1 + (hayMotivo ? 1 : 0)) +
      '">' + escapar(textoVacioPanel()) +
      (consulta && consulta.buscar.trim()
        ? ' <button type="button" class="boton secundario" ' +
          'id="panel-datos-limpiar-vacio">Limpiar la búsqueda</button>' : "") +
      "</td></tr>";
  }
  for (const fila of datos.filasPanel) {
    const malas = fila.columnas_malas || [];
    html += '<tr' + (fila.es_error ? ' class="fila-error"' : "") + ">" +
      '<th scope="row" class="numero">' + numeroAgrupado(fila.numero) +
      (fila.es_error
        ? '<span class="solo-lector"> (fila con error' +
          (fila.motivo ? ": " + escapar(fila.motivo) : "") + ")</span>" : "") +
      "</th>";
    for (let indice = 0; indice < columnas.length; indice += 1) {
      const columna = columnas[indice];
      const valor = Array.isArray(fila.valores)
        ? fila.valores[indice]
        : (fila.valores ? fila.valores[columna.nombre] : undefined);
      const esMala = malas.includes(columna.nombre);
      const numerica = esColumnaNumerica(columna) ||
        typeof valor === "number";
      html += "<td" + (esMala ? ' class="mala' : ' class="') +
        (numerica ? " numerica" : "") + '">' +
        (esMala ? '<span aria-hidden="true">⚠ </span>' +
          '<span class="solo-lector">valor que no encaja: </span>' : "") +
        escapar(formatearValorPanel(valor, columna, esMala)) + "</td>";
    }
    if (hayMotivo) {
      html += '<td class="' + (fila.es_error ? "mala" : "") + '">' +
        (fila.es_error && fila.motivo ? escapar(fila.motivo) : "—") + "</td>";
    }
    html += "</tr>";
  }
  return html + "</tbody></table></div>";
}

/* Indicador de mas columnas: se recalcula al repintar, al
   desplazar la tabla y al redimensionar la ventana (estrechar o
   zoom puede crear el desborde sin repintar). */
function actualizarMasColumnasPanel() {
  const tabla = $("panel-datos-tabla");
  const masColumnas = $("panel-datos-mas-columnas");
  if (!tabla || !masColumnas) return;
  masColumnas.hidden = !(tabla.scrollWidth > tabla.clientWidth + 4 &&
    tabla.scrollLeft + tabla.clientWidth < tabla.scrollWidth - 4);
}

/* Detalle de las apartadas a propósito al tocar su cuenta: fila
   apartada tal cual llegó al paso, motivo concreto y original
   intacto. Si el detalle guardado no llega a todas (tope o
   ejecución anterior sin detalle), se dice sin inventar filas. */
function htmlDetalleApartadas(datos) {
  const detalle = datos.apartadasDescartadas || [];
  const total = datos.descartadas || 0;
  const columnas = datos.columnas || [];
  let html = '<div class="detalle-apartadas" id="detalle-apartadas">' +
    "<h3>Filas apartadas a propósito (" + numeroAgrupado(total) + ")</h3>";
  if (!detalle.length) {
    html += "<p>De esta ejecución no quedó guardado el detalle fila " +
      "a fila de las apartadas; el motivo general está en los avisos " +
      "de arriba. Vuelve a ejecutar con «▶ Ejecutar» y el detalle " +
      "quedará guardado. Tu original queda intacto en su fuente.</p>";
  } else {
    html += "<ul>" + detalle.map((apartada) => {
      const valores = columnas.length
        ? columnas.map((columna) => columna.nombre + "=" +
            formatearValorPanel(
              apartada.fila ? apartada.fila[columna.nombre] : null,
              columna, false)).join(", ")
        : Object.entries(apartada.fila || {})
            .map(([nombre, valor]) => nombre + "=" + valor).join(", ");
      return "<li>" +
        (apartada.numero
          ? "<strong>Fila " + numeroAgrupado(apartada.numero) + "</strong> — "
          : "") +
        escapar(apartada.motivo || "Apartada a propósito.") +
        (valores ? " Valores: " + escapar(valores) + "." : "") +
        "</li>";
    }).join("") + "</ul>";
    if (detalle.length < total) {
      html += "<p>Se enseñan las primeras " +
        numeroAgrupado(detalle.length) + " de " +
        numeroAgrupado(total) +
        " apartadas; el conteo de la cuenta es exacto.</p>";
    }
    html += "<p>Tu original queda intacto en su fuente: estas filas " +
      "solo no siguen en este paso.</p>";
  }
  return html + "</div>";
}

function pintarCuerpoPanel() {
  estado.panelFicha = esFichaPanel();
  const cuerpo = $("panel-datos-cuerpo");
  const seleccion = estado.panelSeleccion;
  const datos = estado.panelDatos;
  const tablaAnterior = $("panel-datos-tabla");
  const scrollArriba = tablaAnterior ? tablaAnterior.scrollTop : 0;
  const scrollIzquierda = tablaAnterior ? tablaAnterior.scrollLeft : 0;
  const extrasAnterior = cuerpo.querySelector(".panel-datos-extras");
  if (extrasAnterior && estado.panelExtrasAbierto === null) {
    estado.panelExtrasAbierto = extrasAnterior.open;
  }
  let html = "";
  if (!seleccion) {
    html = '<div class="panel-datos-estado">Elige una fuente, un nodo o una ' +
      "salida y sus filas se verán aquí abajo.</div>";
  } else if (estado.panelError && !datos) {
    /* Sin datos que ensenar, el error y su salida; habiendo datos
       anteriores mandan ellos y el aviso va arriba en la banda. */
    html = '<div class="error-caja" role="alert">✕ Error: no se han ' +
      "podido cargar los datos de «" + escapar(seleccion.nombre) +
      "»: " + escapar(estado.panelError) + "</div>" +
      '<div class="fila-botones" style="margin-top:0">' +
      '<button type="button" class="boton secundario" id="panel-datos-reintentar">' +
      "Reintentar</button></div>";
  } else if (!datos) {
    html = '<div class="panel-datos-estado" role="status">' +
      (estado.panelCargando
        ? "Cargando los datos de «" + escapar(seleccion.nombre) + "»…"
        : "Pulsa «Ver datos» para cargar las filas de «" +
          escapar(seleccion.nombre) + "».") + "</div>";
  } else {
    html = (esEstrechoFichaG84()
      ? conmutadorFichaTablaHtml(esFichaPanel() ? "ficha" : "tabla")
      : "") + tablaPanelHtml();
    if (!esFichaPanel()) {
      html += '<button type="button" class="boton secundario ' +
        'panel-datos-mas-columnas" id="panel-datos-mas-columnas" hidden ' +
        'aria-label="Desplazar la tabla para ver más columnas">' +
        '› Más columnas</button>';
    }
    if (estado.panelEstado === "vistazo" && datos.total > 0) {
      const consulta = estado.panelConsulta;
      const matiz = consulta && consulta.buscar.trim()
        ? " que coinciden" : (consulta && consulta.soloErrores
            ? " con errores" : "");
      html += '<button type="button" class="boton secundario panel-datos-ver-todas" ' +
        'id="panel-datos-ver-todas">Ver las ' + numeroAgrupado(datos.total) +
        (datos.total === 1 ? " fila" : " filas") + matiz +
        ' <span aria-hidden="true">▴</span></button>';
    }
    const detalleApartadas = datos.apartadasDescartadas || [];
    const hayApartadas = (datos.descartadas || 0) > 0;
    const numExtras = (datos.avisos || []).length +
      (datos.sugerencias || []).length + (datos.correcciones || []).length +
      (hayApartadas ? 1 : 0);
    if (numExtras > 0) {
      /* En movil amplio los extras nacen cerrados: abiertos se
         comian la ficha y ampliar ensenaba menos que vistazo. */
      const abierto = estado.panelExtrasAbierto !== null
        ? estado.panelExtrasAbierto
        : estado.panelEstado === "amplio" && !esMovilPanel();
      html += '<details class="panel-datos-extras"' + (abierto ? " open" : "") +
        "><summary>Avisos y siguientes pasos (" + numExtras + ")</summary>" +
        (datos.avisos || []).map((aviso) =>
          '<div class="aviso-caja">⚠ ' + escapar(aviso) + "</div>").join("") +
        (hayApartadas ? htmlDetalleApartadas(datos) : "") +
        htmlBotonesAccion(datos.correcciones, "correcciones-panel",
          "Corregir con un clic (desde la salida de errores)") +
        htmlBotonesAccion(datos.sugerencias, "sugerencias-panel",
          "¿Qué quieres hacer ahora?") +
        "</details>";
    }
  }
  cuerpo.innerHTML = html;
  const tabla = $("panel-datos-tabla");
  if (tabla) {
    tabla.scrollTop = scrollArriba;
    tabla.scrollLeft = scrollIzquierda;
  }
  const masColumnas = $("panel-datos-mas-columnas");
  if (masColumnas && tabla) {
    tabla.addEventListener("scroll", actualizarMasColumnasPanel,
      { passive: true });
    masColumnas.addEventListener("click", () => {
      tabla.scrollBy({ left: Math.max(240, tabla.clientWidth * 0.7),
        behavior: "smooth" });
      tabla.focus({ preventScroll: true });
    });
    requestAnimationFrame(actualizarMasColumnasPanel);
  }
  cuerpo.querySelectorAll("[data-vista-datos]").forEach((boton) =>
    boton.addEventListener("click", () => {
      estado.panelVistaDatos = boton.dataset.vistaDatos;
      anunciar(estado.panelVistaDatos === "tabla"
        ? "Tabla: se desplaza de lado para ver todas las columnas."
        : "Ficha por fila: sin desplazamiento de lado.");
      pintarPanelDatos();
      const elegido = document.querySelector(
        '[data-vista-datos="' + estado.panelVistaDatos + '"]');
      if (elegido) elegido.focus({ preventScroll: true });
    }));
  const ordenarFicha = $("panel-datos-ordenar-ficha");
  if (ordenarFicha) {
    ordenarFicha.addEventListener("change", () => {
      const consulta = estado.panelConsulta;
      consulta.ordenar = ordenarFicha.value;
      consulta.direccion = "asc";
      consulta.pagina = 1;
      anunciar(consulta.ordenar
        ? "Ordenado por " + consulta.ordenar + " de menor a mayor."
        : "Sin orden: las filas vuelven a su orden de llegada.");
      cargarDatosPanel();
    });
  }
  const direccionFicha = $("panel-datos-direccion-ficha");
  if (direccionFicha) {
    direccionFicha.addEventListener("click", () => {
      const consulta = estado.panelConsulta;
      if (!consulta.ordenar) return;
      consulta.direccion = consulta.direccion === "desc" ? "asc" : "desc";
      consulta.pagina = 1;
      anunciar("Ordenado por " + consulta.ordenar + " de " +
        (consulta.direccion === "desc" ? "mayor a menor." : "menor a mayor."));
      cargarDatosPanel();
    });
  }
  cuerpo.querySelectorAll("[data-ordenar]").forEach((boton) =>
    boton.addEventListener("click", () => {
      const consulta = estado.panelConsulta;
      const columna = boton.dataset.ordenar;
      if (consulta.ordenar !== columna) {
        consulta.ordenar = columna;
        consulta.direccion = "asc";
      } else if (consulta.direccion === "asc") {
        consulta.direccion = "desc";
      } else {
        consulta.ordenar = "";
        consulta.direccion = "asc";
      }
      consulta.pagina = 1;
      estado.panelOrdenPendienteFoco = columna;
      anunciar(consulta.ordenar
        ? "Ordenado por " + columna + " de " +
          (consulta.direccion === "desc" ? "mayor a menor." : "menor a mayor.")
        : "Sin orden: las filas vuelven a su orden de llegada.");
      cargarDatosPanel();
    }));
  /* Clic (o Enter/Espacio) en el ⚠ de una columna: alterna «solo
     filas con errores». */
  cuerpo.querySelectorAll("[data-solo-errores-columna]").forEach((boton) =>
    boton.addEventListener("click", () =>
      alternarSoloErroresPanel(boton.dataset.soloErroresColumna)));
  const verTodas = $("panel-datos-ver-todas");
  if (verTodas) {
    verTodas.addEventListener("click", () =>
      cambiarEstadoPanel("amplio", { enfocar: "titulo" }));
  }
  const reintentar = $("panel-datos-reintentar");
  if (reintentar) reintentar.addEventListener("click", () => cargarDatosPanel());
  const limpiarVacio = $("panel-datos-limpiar-vacio");
  if (limpiarVacio) {
    limpiarVacio.addEventListener("click", () => limpiarBusquedaPanel(true));
  }
  const extras = cuerpo.querySelector(".panel-datos-extras");
  if (extras) {
    extras.addEventListener("toggle", () => {
      estado.panelExtrasAbierto = extras.open;
    });
  }
  const nodo = seleccion && seleccion.tipo === "nodo"
    ? nodoDe(seleccion.id) : null;
  if (nodo && datos) {
    cuerpo.querySelectorAll("[data-sugerencias-panel]").forEach((boton) =>
      boton.addEventListener("click", () =>
        anadirNodoTras(nodo, datos.sugerencias[Number(boton.dataset.sugerenciasPanel)])));
    cuerpo.querySelectorAll("[data-correcciones-panel]").forEach((boton) =>
      boton.addEventListener("click", () =>
        anadirNodoTras(nodo, datos.correcciones[Number(boton.dataset.correccionesPanel)])));
  }
  if (estado.panelOrdenPendienteFoco && !estado.panelCargando) {
    if (document.activeElement === document.body) {
      const boton = cuerpo.querySelector('[data-ordenar="' +
        CSS.escape(estado.panelOrdenPendienteFoco) + '"]');
      if (boton) boton.focus({ preventScroll: true });
    }
    estado.panelOrdenPendienteFoco = null;
  }
  /* Tras alternar con el ⚠, el foco vuelve a ese mismo ⚠: con el
     teclado se puede desactivar sin perder el sitio. */
  if (estado.panelAvisoPendienteFoco && !estado.panelCargando) {
    if (document.activeElement === document.body) {
      const boton = cuerpo.querySelector('[data-solo-errores-columna="' +
        CSS.escape(estado.panelAvisoPendienteFoco) + '"]');
      if (boton) boton.focus({ preventScroll: true });
    }
    estado.panelAvisoPendienteFoco = null;
  }
}

function pintarPiePanel() {
  const datos = estado.panelDatos;
  const consulta = estado.panelConsulta;
  if (!consulta) return;
  $("panel-datos-tamano").value = String(consulta.tamano);
  const pagina = datos ? datos.pagina : consulta.pagina;
  const paginas = datos ? datos.paginas : 1;
  $("panel-datos-pagina-texto").textContent =
    "Página " + numeroAgrupado(pagina) + " de " + numeroAgrupado(paginas);
  $("panel-datos-anterior").disabled = estado.panelCargando || pagina <= 1;
  $("panel-datos-siguiente").disabled = estado.panelCargando || pagina >= paginas;
  const ir = $("panel-datos-ir");
  ir.max = String(paginas);
  ir.placeholder = String(pagina);
  const columnas = datos ? datos.columnas
    : ((estado.panelSeleccion && estado.panelSeleccion.columnasLocales) || []);
  const selector = $("panel-datos-columna-total");
  const firma = columnas.map((c) => c.nombre).join("\n");
  if (selector.dataset.firma !== firma) {
    selector.dataset.firma = firma;
    selector.innerHTML = columnas.length
      ? columnas.map((c) => '<option value="' + escapar(c.nombre) + '">' +
          escapar(c.nombre) + " (" + escapar(nombreTipo(c.tipo)) + ")</option>"
        ).join("")
      : '<option value="">Sin columnas</option>';
  }
  if (consulta.columnaTotal) selector.value = consulta.columnaTotal;
  /* Misma cifra que la linea de cuentas: una sola cuenta. */
  $("panel-datos-totales-texto").textContent = textoTotalesPanel();
}

/* ---------- Altura del panel: arrastrar, teclado y memoria ---------- */

const alturaMaximaPanel = () =>
  Math.max(180, Math.floor(window.innerHeight * 0.92));
const limitarAlturaPanel = (px) =>
  Math.min(alturaMaximaPanel(), Math.max(160, Math.round(px)));

function aplicarAlturaPanel() {
  const panel = $("panel-datos");
  if (estado.panelEstado === "recogido" ||
      window.matchMedia("(max-width: 760px)").matches) {
    panel.style.height = "";
    return;
  }
  const porEtapa = estado.panelAlturas[etapaPanelActual()] || {};
  const guardada = porEtapa[estado.panelEstado];
  panel.style.height = guardada ? limitarAlturaPanel(guardada) + "px" : "";
}
function actualizarAriaAlturaPanel() {
  const panel = $("panel-datos");
  if (panel.hidden || !window.innerHeight) return;
  $("panel-datos-asa").setAttribute("aria-valuenow",
    String(Math.round(panel.offsetHeight / window.innerHeight * 100)));
}
function actualizarPaddingCuerpo() {
  const panel = $("panel-datos");
  if (panel.hidden) return;
  /* El panel empuja: se reserva su alto real para que formatos y
     contenido se alcancen desplazando, nunca tapados. En movil
     pantalla propia no hace falta reserva. */
  const propia = document.body.classList.contains("panel-pantalla-propia");
  /* Con panel recogido sobre la barra inferior, la
     reserva suma el alto real de la barra para que el ultimo
     contenido se lea entero sobre ella. */
  const navG81 = document.querySelector("nav.etapas");
  const reservaBarra = window.innerWidth < 640 && navG81
    ? navG81.offsetHeight : 0;
  document.body.style.paddingBottom = propia
    ? "" : (panel.offsetHeight + reservaBarra + 12) + "px";
  document.documentElement.style.setProperty("--alto-panel-datos",
    (propia ? 0 : panel.offsetHeight) + "px");
}
function fijarAlturaPanel(px, guardar) {
  const panel = $("panel-datos");
  const altura = limitarAlturaPanel(px);
  panel.style.height = altura + "px";
  if (guardar && estado.panelEstado !== "recogido") {
    const etapa = etapaPanelActual();
    estado.panelAlturas[etapa] = estado.panelAlturas[etapa] || {};
    estado.panelAlturas[etapa][estado.panelEstado] = altura;
    estado.panelTamanosPorEtapa[etapa] = estado.panelEstado;
    guardarAlturaPanel();
  }
  actualizarPaddingCuerpo();
  actualizarAriaAlturaPanel();
}

function limpiarBusquedaPanel(enfocarBuscador) {
  const consulta = estado.panelConsulta;
  if (!consulta) return;
  clearTimeout(estado.panelTemporizadorBuscar);
  consulta.buscar = "";
  consulta.pagina = 1;
  $("panel-datos-buscar").value = "";
  $("panel-datos-limpiar").hidden = true;
  if (enfocarBuscador) $("panel-datos-buscar").focus({ preventScroll: true });
  cargarDatosPanel();
}

/* Controles del panel. La cabecera y el pie son fijos en el HTML: al
   repintar no se pierde el foco del buscador ni de los selectores. */
$("panel-datos-ver").addEventListener("click", () =>
  cambiarEstadoPanel("vistazo", { enfocar: "titulo" }));
$("panel-datos-ampliar").addEventListener("click", () =>
  cambiarEstadoPanel(estado.panelEstado === "amplio" ? "vistazo" : "amplio"));
$("panel-datos-cerrar").addEventListener("click", () =>
  cambiarEstadoPanel("recogido", { cargar: false, enfocar: "ver" }));
/* Botones de tamano: saltar a un tamano conocido, recordado por
   etapa. Recogido no deselecciona; la pieza sigue marcada. */
document.querySelectorAll("[data-tamano-panel]").forEach((boton) =>
  boton.addEventListener("click", () => {
    if (!estado.panelSeleccion) return;
    const destino = boton.dataset.tamanoPanel;
    cambiarEstadoPanel(destino, destino === "recogido"
      ? { cargar: false, enfocar: "ver" } : {});
    anunciar("Panel de datos en " + destino + ".");
  }));
/* Movil pantalla propia: Volver a la misma pieza y sitio. */
$("panel-datos-volver").addEventListener("click", () => {
  cambiarEstadoPanel("recogido", { cargar: false });
  const origen = resolverFocoOrigenPanel();
  if (origen) enfocarRetornoPanel(origen);
  else enfocarVerPanel();
});
/* Quitar la seleccion retira el panel entero. */
for (const id of ["panel-datos-quitar", "panel-datos-quitar-barra"]) {
  $(id).addEventListener("click", () => deseleccionarPanel(true));
}
$("panel-datos-editar").addEventListener("click", () => {
  const seleccion = estado.panelSeleccion;
  const nodo = seleccion && seleccion.tipo === "nodo"
    ? nodoDe(seleccion.id) : null;
  if (nodo && nodo.tipo !== "fuente") abrirEditor(nodo);
});
$("panel-datos-muestra").addEventListener("click", () => {
  const seleccion = estado.panelSeleccion;
  if (!seleccion || seleccion.tipo !== "nodo") return;
  seleccion.modo = seleccion.modo === "muestra" ? "resultado" : "muestra";
  if (estado.panelConsulta) estado.panelConsulta.pagina = 1;
  cargarDatosPanel();
});
/* Un solo sitio cambia «solo filas con errores»: el conmutador
   Todas/Solo… y el ⚠ de cada columna con aviso quedan sincronizados
   (aria-pressed al momento y al repintar) y el contador sale de la
   misma consulta, así las cifras que se ven son las filas que llegan. */
function fijarSoloErroresPanel(valor, columnaAviso) {
  const consulta = estado.panelConsulta;
  if (!consulta || consulta.soloErrores === valor) return;
  consulta.soloErrores = valor;
  consulta.pagina = 1;
  $("panel-datos-todas").setAttribute("aria-pressed", String(!valor));
  $("panel-datos-solo-errores").setAttribute("aria-pressed", String(valor));
  document.querySelectorAll("[data-solo-errores-columna]").forEach((boton) =>
    boton.setAttribute("aria-pressed", String(valor)));
  if (columnaAviso) estado.panelAvisoPendienteFoco = columnaAviso;
  anunciar(valor
    ? "Viendo solo las filas con errores. Pulsa el aviso otra vez " +
      "o «Todas» para ver todas las filas."
    : "Viendo todas las filas.");
  cargarDatosPanel();
}
