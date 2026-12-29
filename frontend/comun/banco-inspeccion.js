"use strict";
/* Texto de resultado línea a línea con su sangría como relleno:
   la continuación de una línea larga (una hoja profunda de la
   cascada) cae alineada con su inicio, no al margen izquierdo. */
function textoResultadoHtml(texto) {
  return String(texto || "").split("\n").map((linea) => {
    const sangria = (linea.match(/^ */) || [""])[0].length;
    const contenido = linea.slice(sangria);
    return '<span class="banco-texto-linea" style="padding-left:' +
      sangria + 'ch">' + (contenido ? escapar(contenido) : "&nbsp;") +
      "</span>";
  }).join("");
}
/* Ventana flotante «Datos que pasan aquí» a la derecha del lienzo:
   recogida desaparece entera, sin ocupar sitio; queda la pista fina.
   Se abre al pulsar pieza o cable (o la pista, con la última elección). */
function panelBancoAbierto() { return !$("banco-panel").hidden; }
function fijarPanelBanco(recogido) {
  $("banco-panel").hidden = recogido;
  $("banco-pista-datos").hidden = !recogido;
  /* Al abrir, el cuerpo arranca arriba: sin esto heredaba el
     desplazamiento de la pieza anterior y el cable abría ya
     desplazado, sin estado ni cabecera de la tabla a la vista. */
  if (!recogido) $("banco-panel-cuerpo").scrollTop = 0;
  $("banco-plegar-panel").setAttribute("aria-expanded", String(!recogido));
  if (!recogido) requestAnimationFrame(encajarPanelBanco);
  else requestAnimationFrame(posicionarPistaBanco);
}
/* Suelo de la pantalla útil: el borde inferior o la barra fija
   de cuentas, lo que antes tape el pie de la ventana o la pista. */
function sueloUtilBanco() {
  const margen = 12;
  let suelo = window.innerHeight - margen;
  const barraCuentas = document.querySelector(".panel-datos");
  if (barraCuentas && barraCuentas.getClientRects().length) {
    const rectBarra = barraCuentas.getBoundingClientRect();
    if (rectBarra.top > margen + 220 && rectBarra.top < suelo)
      suelo = rectBarra.top - 6;
  }
  return suelo;
}
/* La ventana encajada dentro del lienzo: su techo nunca sube
   por encima del borde superior del lienzo (no tapa las
   familias de arriba) y su alto nunca supera el del lienzo.
   Dentro de eso, se recorta a la parte del lienzo que se ve en
   la pantalla útil para que cabecera y pie queden a la vista.
   En lista (móvil) ya es hoja fija y manda su regla. */
function encajarPanelBanco() {
  const panel = $("banco-panel");
  if (!panel || panel.hidden) return;
  if (getComputedStyle(panel).position === "fixed") {
    panel.style.top = ""; panel.style.maxHeight = ""; return;
  }
  const marco = panel.parentElement.getBoundingClientRect();
  const margen = 12;
  const techo = Math.max(marco.top + 14, margen);
  const suelo = Math.min(marco.bottom - 14, sueloUtilBanco());
  panel.style.top = Math.round(techo - marco.top) + "px";
  panel.style.maxHeight =
    Math.max(160, Math.round(suelo - techo)) + "px";
}
/* La pista vive en la parte del lienzo que se ve: pegada al
   fondo visible del lienzo, sin bajar al fondo real cuando este
   queda fuera de la pantalla útil. Al desplazar la página se
   recoloca dentro de lo visible; recogida no ocupa sitio. */
function posicionarPistaBanco() {
  const pista = $("banco-pista-datos");
  if (!pista || pista.hidden) return;
  if (getComputedStyle(pista).display === "none") return;
  const marco = pista.parentElement.getBoundingClientRect();
  const alto = pista.offsetHeight || 44;
  const fondoVisible = Math.min(marco.bottom, sueloUtilBanco());
  const techoVisible = Math.max(marco.top, 12);
  let arriba = fondoVisible - alto - 14;
  if (arriba < techoVisible + 14) arriba = techoVisible + 14;
  arriba = Math.max(marco.top + 14,
    Math.min(arriba, marco.bottom - alto - 14));
  pista.style.top = Math.round(arriba - marco.top) + "px";
  pista.style.bottom = "auto";
}
window.addEventListener("resize", () => {
  encajarPanelBanco(); posicionarPistaBanco();
});
/* Al desplazar la página, ventana y pista se reencajan dentro
   de la parte visible del lienzo: ni el pie tras la barra de
   cuentas ni la pista fuera de la pantalla útil. */
let reencajeBancoPendiente = false;
window.addEventListener("scroll", () => {
  if (reencajeBancoPendiente) return;
  reencajeBancoPendiente = true;
  requestAnimationFrame(() => {
    reencajeBancoPendiente = false;
    encajarPanelBanco(); posicionarPistaBanco();
  });
}, { passive: true });
function recogerPanelBanco() {
  fijarPanelBanco(true);
  /* El foco vuelve a la pista que reabre, ya colocada dentro de
     la pantalla útil; en lista (móvil), al botón de la pieza
     elegida en la lista, que es lo que se ve. Si aun así el
     destino quedara fuera, el foco lo trae a la vista. */
  const pista = $("banco-pista-datos");
  posicionarPistaBanco();
  let destino = pista;
  if (getComputedStyle(pista).display === "none") {
    destino = (estado.bancoSeleccionada &&
      document.querySelector('[data-lista-banco-ver="' +
        CSS.escape(estado.bancoSeleccionada) + '"]')) ||
      $("banco-ver-lista");
  }
  const rect = destino.getBoundingClientRect();
  const enPantalla = rect.bottom > 0 &&
    rect.top < sueloUtilBanco() && rect.right > 0 &&
    rect.left < window.innerWidth;
  destino.focus({ preventScroll: enPantalla });
  if (!enPantalla)
    destino.scrollIntoView({ block: "nearest" });
}
/* Al abrirla el foco entra en la ventana, a su cabecera: quien
   navega con teclado o lector queda dentro, y Escape devuelve
   el foco a la pista. */
function abrirPanelBanco() {
  fijarPanelBanco(false);
  $("banco-panel-titulo").focus({ preventScroll: true });
}
/* Tras quitar el cable o suprimir la pieza que la ventana
   enseñaba, la ventana se limpia y se recoge sola: nunca queda
   abierta enseñando datos de lo que ya no está. Aviso en llano
   y foco a la pista. */
function recogerPanelBancoTrasQuitar(aviso) {
  const estabaAbierto = panelBancoAbierto();
  /* Sin selección viva: la pista avisa de pulsar pieza o cable,
     no reabre lo que se acaba de quitar ni su pieza de origen. */
  estado.bancoSeleccionada = null;
  estado.bancoCableSeleccionado = null;
  /* La mesa y la lista se repintan ya sin selección: sin esto
     la pieza de origen del cable quitado seguía con su clase
     «seleccionada» y el borde grueso junto a la pista. */
  pintarPiezasBanco();
  pintarListaBanco();
  limpiarPanelBanco();
  $("banco-codigo-zona").hidden = true;
  if (estabaAbierto) recogerPanelBanco();
  mensaje("mensaje-banco", aviso, "exito");
  anunciar(aviso);
}
$("banco-plegar-panel").addEventListener("click", recogerPanelBanco);
$("banco-pista-datos").addEventListener("click", () => {
  if (!estado.bancoCableSeleccionado && !estado.bancoSeleccionada) {
    mensaje("mensaje-banco",
      "Primero pulsa una pieza o un cable de la mesa y verás aquí " +
      "los datos que pasan.", "aviso-msg");
    return;
  }
  abrirPanelBanco();
  if (estado.bancoCableSeleccionado)
    inspeccionarBanco({ cable_id: estado.bancoCableSeleccionado });
  else
    inspeccionarBanco({ pieza_id: estado.bancoSeleccionada });
});
$("banco-panel").addEventListener("keydown", (evento) => {
  if (evento.key === "Escape") { evento.stopPropagation(); recogerPanelBanco(); }
});
/* La señal vive fija sobre el pie de la ventana (salida.html):
   se ve entera al abrir, sin quedar partida por el pie ni
   escondida tras el desplazamiento del cuerpo. */
function senalTablaBancoHtml() { return ""; }
function pintarInspeccionBanco(consulta) {
  const datos = estado.bancoInspeccion;
  const zona = $("banco-inspeccion");
  if (!datos) return;
  /* El título de la ventana es el de la pieza o el cable, una
     sola vez, como en la muestra; dentro queda el estado. */
  $("banco-panel-titulo").textContent = datos.titulo;
  /* Estado y su explicación en una sola línea compacta: la
     muestra (la tabla) se ve a la primera mirada, sin desplazar
     el cuerpo de la ventana. */
  let html = '<p class="banco-estado-linea"><span class="banco-estado estado-' +
    escapar(datos.estado.espera_r ? "en_espera_r" : datos.estado.codigo) + '">' +
    escapar(datos.estado.etiqueta) + "</span> " +
    '<span class="banco-estado-explicado">' +
    escapar(EXPLICACION_ESTADO_BANCO[datos.estado.espera_r
      ? "en_espera_r" : datos.estado.codigo] || "") + "</span></p>";
  if (datos.resumen) html += "<p>" + escapar(datos.resumen) + "</p>";
  if (datos.codigo_propio) {
    html += '<p class="banco-en-dashboard">Paso avanzado · Mi código R · ' +
      "semilla visible: " + escapar(datos.semilla ?? "") + "</p>";
  } else if (datos.codigo_tocado) {
    html += '<p class="banco-en-dashboard">Código R tocado por ti · ' +
      "semilla visible: " + escapar(datos.semilla ?? "") + "</p>";
  }
  if (cuentasBancoTexto(datos)) {
    html += '<p class="banco-conteos">' + escapar(cuentasBancoTexto(datos)) + "</p>";
  }
  const piezaInspeccionada = bancoPieza(datos.pieza_id);
  const esperaR = piezaInspeccionada
    ? bloqueEsperaRBanco(piezaInspeccionada) : "";
  const avisosHtml = (datos.avisos || [])
    .map(avisoConAccionesRHtml).join("");
  let supuestosHtml = "";
  if ((datos.supuestos || []).length) {
    supuestosHtml = "<h4>Supuestos comprobados y frenos</h4><ul>" +
      datos.supuestos.map((supuesto) => "<li>" + escapar(supuesto) + "</li>").join("") +
      "</ul>";
  }
  /* Con tabla que enseñar, los avisos van plegados sobre ella,
     resumidos en una línea con su cuenta: el arranque de la
     tabla se ve sin desplazar y ningún aviso se pierde, se abre
     con un toque. Sin tabla, los avisos son el contenido y van
     desplegados como siempre. */
  const hayTabla = Boolean(
    (datos.tabla && (datos.tabla.columnas || []).length) ||
    (datos.tabla_coeficientes &&
      (datos.tabla_coeficientes.columnas || []).length));
  const bloqueAvisos = esperaR + avisosHtml + supuestosHtml;
  if (bloqueAvisos && hayTabla) {
    const cuenta = (datos.avisos || []).length;
    const resumenAvisos = cuenta
      ? "⚠ " + plural(cuenta, "aviso", "avisos") +
        " sobre estos datos · verlos"
      : "⚠ Avisos sobre estos datos · verlos";
    html += '<details class="banco-avisos-plegados"><summary>' +
      escapar(resumenAvisos) + "</summary>" + bloqueAvisos +
      "</details>";
  } else {
    html += bloqueAvisos;
  }
  if (datos.texto) {
    html += '<div class="banco-texto-resultado">' + textoResultadoHtml(datos.texto) + "</div>";
  }
  if (datos.grafico) html += graficoBancoHtml(datos.grafico);
  if (datos.cifra && Object.keys(datos.cifra).length) {
    html += '<dl class="banco-cifras">' + Object.entries(datos.cifra)
      .filter(([, valor]) => valor !== null && valor !== undefined)
      .map(([campo, valor]) => "<dt>" + escapar(etiquetaCifraBanco(campo)) + "</dt><dd>" +
        escapar(numeroBanco(valor, campo)) + "</dd>").join("") + "</dl>";
  }
  if (datos.tabla_coeficientes && (datos.tabla_coeficientes.columnas || []).length) {
    html += "<h4>Coeficientes del modelo</h4>" + senalTablaBancoHtml() +
      '<div class="tabla-envoltura" tabindex="0" role="region" ' +
      'aria-label="Coeficientes del modelo">' +
      tablaHtml(datos.tabla_coeficientes.columnas, datos.tabla_coeficientes.filas) +
      "</div>";
  }
  if (datos.tabla && (datos.tabla.columnas || []).length) {
    html += "<h4>" + (datos.tabla_coeficientes
        ? "Residuos, fila a fila (tabla que pasa aquí)"
        : datos.grafico ? "Tabla exacta del gráfico" : "Tabla que pasa aquí") +
      " (" + plural(datos.total_filas_tabla || 0, "fila", "filas") + ")</h4>" +
      senalTablaBancoHtml() +
      '<div class="tabla-envoltura" tabindex="0" role="region" aria-label="Datos que pasan aquí">' +
      tablaHtml(datos.tabla.columnas, datos.tabla.filas) + "</div>";
    const desde = datos.desde || 0, limite = datos.limite || 50;
    if (datos.total_filas_tabla > limite) {
      html += '<div class="fila-botones">' +
        '<button type="button" class="boton secundario" data-banco-pagina="anterior"' +
        (desde <= 0 ? " disabled" : "") + ">Anterior</button>" +
        '<span class="suave">Filas ' + (desde + 1) + "–" +
        Math.min(desde + limite, datos.total_filas_tabla) + " de " +
        datos.total_filas_tabla + "</span>" +
        '<button type="button" class="boton secundario" data-banco-pagina="siguiente"' +
        (desde + limite >= datos.total_filas_tabla ? " disabled" : "") +
        ">Siguiente</button></div>";
    }
  }
  zona.innerHTML = html;
  /* La señal de desplazamiento solo sale si la tabla de verdad
     no cabe de lado: sin ella un correo cortado parece el dato
     entero. Se mide ya pintada, con el ancho real de la ventana. */
  const hayTablaAncha = [...zona.querySelectorAll(".tabla-envoltura")]
    .some((envoltura) =>
      envoltura.scrollWidth > envoltura.clientWidth + 1);
  $("banco-senal-tabla").hidden = !hayTablaAncha;
  encajarPanelBanco();
  conectarEsperaRBanco(zona);
  zona.querySelectorAll("[data-banco-pagina]").forEach((boton) =>
    boton.addEventListener("click", () => {
      const paso = boton.dataset.bancoPagina === "siguiente" ? 50 : -50;
      inspeccionarBanco(consulta, Math.max(0, (datos.desde || 0) + paso));
    }));
}
/* Pieza «Agrupar y resumir con cálculo» migrada desde Trabajo
   : trae «medidas» con campo/medida/campo_base/nombre y
   puede no traer la forma singular que lee este editor. Se
   deriva de la primera medida para que abra completa, con su
   columna elegida y «Aplicar paso» encendido; «medidas» entera
   se conserva y manda en el ejecutor. */
function parametrosAgruparBanco(parametros) {
  const base = { ...(parametros || {}) };
  const primera = Array.isArray(base.medidas) && base.medidas[0] &&
      typeof base.medidas[0] === "object" ? base.medidas[0] : null;
  if (!primera) return base;
  if (!base.medida && primera.medida) base.medida = primera.medida;
  if (!base.campo_medida && primera.campo)
    base.campo_medida = primera.campo;
  if (!base.campo_base && primera.campo_base)
    base.campo_base = primera.campo_base;
  return base;
}
/* Al tocar medida/columna/base en una pieza migrada se
   sincroniza su primera medida: la previa y lo aplicado son lo
   que el editor enseña, no un cambio ignorado. El resto de
   medidas migradas queda intacto. */
function sincronizarPrimeraMedidaBanco(pieza, clave, valor) {
  if (pieza.tipo !== "agrupar_resumir") return;
  const parametros = pieza.parametros || {};
  if (!Array.isArray(parametros.medidas) || !parametros.medidas.length)
    return;
  const campo = { medida: "medida", campo_medida: "campo",
    campo_base: "campo_base" }[clave];
  if (!campo) return;
  pieza.parametros = { ...parametros,
    medidas: parametros.medidas.map((medida, indice) =>
      indice === 0 ? { ...medida, [campo]: valor || null } : medida) };
}
/* Entradas de tabla de una pieza, cada una con sus columnas y su
   tabla nombrada, en orden de cable: la primera es la principal y
   la segunda la otra, como las recibe la ejecución. Sin ese dato
   (pieza recién puesta en la mesa) se cae a la lista de siempre. */
function entradasTablaBanco(pieza) {
  if (Array.isArray(pieza.entradas_tabla)) return pieza.entradas_tabla;
  const columnas = pieza.columnas_entrada || [];
  return columnas.length ? [{ nombre: "", columnas }] : [];
}
/* De qué entrada elige un campo de columna: los campos de la otra
   tabla llevan «secundaria» en su clave (y «columnas a traer» en
   Buscar parecidos); en Comparar esperado y real la cantidad real
   viene de la segunda si hay dos tablas y de la primera si hay una,
   y las columnas que emparejan tienen que estar en las dos. El
   resto elige de la primera. Mismo criterio que el servidor. */
function entradaDeCampoBanco(pieza, clave) {
  const numEntradas = entradasTablaBanco(pieza).length;
  if (clave === "columnas_clave" && numEntradas >= 2) return "ambas";
  if (clave.includes("secundaria") || clave === "columnas_a_traer")
    return 1;
  if (clave === "columna_real" && numEntradas >= 2) return 1;
  return 0;
}
function esPiezaDosTablasBanco(pieza) {
  return (bancoCatalogo(pieza.tipo).entradas || [])
    .some((entrada) => entrada.max_tablas === 2) ||
    entradasTablaBanco(pieza).length >= 2;
}
/* Columnas que un campo puede elegir: solo las de su entrada, con
   la tabla nombrada cuando la pieza es de dos tablas. El campo que
   empareja solo ofrece las que están en las dos. */
function columnasDeCampoBanco(pieza, clave) {
  const entradas = entradasTablaBanco(pieza);
  const entrada = entradaDeCampoBanco(pieza, clave);
  const nombrar = esPiezaDosTablasBanco(pieza);
  const nombreDe = (indice) => entradas[indice] && entradas[indice].nombre
    ? "«" + entradas[indice].nombre + "»" : "";
  if (entrada === "ambas") {
    const segunda = new Set((entradas[1].columnas || [])
      .map((columna) => columna.nombre));
    return {
      columnas: (entradas[0].columnas || [])
        .filter((columna) => segunda.has(columna.nombre)),
      etiquetaTabla: nombrar
        ? "Columnas que están en las dos tablas: " +
          nombreDe(0) + " y " + nombreDe(1) + "."
        : "",
    };
  }
  const suya = entradas[entrada];
  return {
    columnas: suya ? suya.columnas || [] : [],
    etiquetaTabla: nombrar
      ? "Columnas de la " + (entrada === 1 ? "segunda" : "primera") +
        " tabla" + (nombreDe(entrada) ? ": " + nombreDe(entrada) : "") + "."
      : "",
  };
}
function opcionesColumnasBanco(pieza, clave) {
  const columnas = columnasDeCampoBanco(pieza, clave).columnas;
  const actual = String(
    parametrosAgruparBanco(pieza.parametros)[clave] || "");
  return '<option value="">Elige una columna…</option>' + columnas.map((columna) =>
    '<option value="' + escapar(columna.nombre) + '"' +
    (columna.nombre === actual ? " selected" : "") + ">" +
    escapar(columna.nombre) + " (" + escapar(nombreTipo(columna.tipo)) + ")</option>"
  ).join("") + (actual && !columnas.some((c) => c.nombre === actual)
    ? '<option value="' + escapar(actual) + '" selected>' +
      escapar(actual) + " (guardada)</option>"
    : "");
}
function campoBanco(etiqueta, interior, ayuda) {
  return '<div class="campo"><label>' + escapar(etiqueta) + interior + "</label>" +
    (ayuda ? '<p class="ayuda">' + escapar(ayuda) + "</p>" : "") + "</div>";
}
function validarCamposBanco(zona, pieza) {
  /* Error junto al campo, en llano y con qué hacer, pero
     solo en campos que la persona ya ha tocado:
     una pieza nueva nace «Sin configurar», neutra, sin una ristra de
     errores rojos antes de empezar. */
  zona.querySelectorAll(".error-campo,.aviso-campo")
    .forEach((nodo) => nodo.remove());
  const reglas = {
    salida_id: "Elige la salida de la que partir.",
    columna: "Elige la columna que quieres filtrar.",
    valor: "Escribe el valor con el que comparar, o elige «está vacío».",
    campo_medida: "Elige la columna que quieres medir (para contar filas no hace falta).",
    campo_base: "Elige la otra columna: la de referencia o la que hace de peso.",
    columna_grupo: "Elige la columna que separa los grupos.",
    columna_valor: "Elige la columna numérica a comparar.",
    grupo_a: "Escribe el primer grupo, por ejemplo «Tienda».",
    grupo_b: "Escribe el segundo grupo, distinto del primero.",
    columna_filas: "Elige la columna que va en las filas del cruce.",
    columna_columnas: "Elige la columna que va en las columnas del cruce.",
    columna_x: "Elige qué va en el eje horizontal.",
    columna_y: "Elige la columna numérica del eje vertical.",
    columna_respuesta: "Elige la columna que quieres explicar.",
    columna_tiempo: "Elige la columna del tiempo (fecha o número que ordena).",
    columna_valor: "Elige la columna numérica.",
    plantilla: "Escribe el texto con huecos entre llaves, por ejemplo «subió un {x} %».",
  };
  zona.querySelectorAll("[data-banco-param]").forEach((control) => {
    const clave = control.dataset.bancoParam;
    let falta = control.dataset.tocado === "1" &&
      !String(control.value || "").trim();
    if (clave === "valor" && ["vacio", "no_vacio"].includes(
        (pieza.parametros || {}).operador)) falta = false;
    if (clave === "campo_medida" &&
        ["contar", "cuenta"].includes(
          parametrosAgruparBanco(pieza.parametros).medida)) falta = false;
    if (clave === "campo_base" &&
        !["porcentaje", "media_ponderada"].includes(
          parametrosAgruparBanco(pieza.parametros).medida)) falta = false;
    if (clave === "columna_grupo") {
      /* Solo es obligatoria donde separa de verdad: comparar
         grupos, caja/violín y los gráficos con grupo. En el resto
         «Sin separar» es una elección válida. */
      const parametros = pieza.parametros || {};
      const obligatoria = pieza.tipo === "comparar_grupos" ||
        (pieza.tipo === "grafico_investigacion" &&
          ["caja_grupo", "violin"].includes(parametros.tipo_investigacion)) ||
        (pieza.tipo === "grafico" &&
          ["piramide", "mapa_calor", "barras_apiladas",
            "barras_agrupadas"].includes(parametros.tipo_grafico));
      if (!obligatoria) falta = false;
    }
    if (clave === "columna_x" && pieza.tipo === "grafico_investigacion" &&
        ["histograma", "densidad", "caja_grupo", "violin"].includes(
          (pieza.parametros || {}).tipo_investigacion)) falta = false;
    if (clave === "grupo_b" && !falta &&
        control.value.trim() === String((pieza.parametros || {}).grupo_a || "").trim()) {
      falta = true;
    }
    control.removeAttribute("aria-invalid");
    control.removeAttribute("data-falta-campo");
    if (!falta || !reglas[clave]) return;
    /* Falta por elegir, no error critico: ambar, sin rojo. */
    control.setAttribute("data-falta-campo", "1");
    const error = document.createElement("span");
    error.className = "aviso-campo";
    error.setAttribute("role", "note");
    error.textContent = reglas[clave];
    control.insertAdjacentElement("afterend", error);
  });
}
/* Criterio visible de una pieza estadística, donde se elige: tipo de
   cada columna elegida, formato exigido por su papel y criterio
   aplicado (método, medida, semilla), sin abrir ayuda oculta. */
const CRITERIO_PIEZA_BANCO = {
  agrupar_resumir: {
    columnas: [["agrupar_campos", "Agrupar por", "cualquier tipo que separe los grupos"],
      ["campo_medida", "Columna que quieres medir", "número para sumar/media/mediana/percentiles/porcentaje; cualquiera para contar, mínimo, máximo, distintos, primero y último"],
      ["campo_base", "Columna de referencia o peso", "número (solo porcentaje o media ponderada)"]],
    criterio: "Una fila por grupo con la medida elegida; el resultado declara filas usadas y ausentes.",
  },
  descriptivos: {
    columnas: [["columna_valor", "Columna a describir", "número"],
      ["columna_grupo", "Separar por grupo", "categoría (opcional)"]],
    criterio: "Media, mediana, dispersión, cuartiles y atípicos contados, con ausentes reconciliados. Calcula en vivo en el banco; sin R el banco queda en gris y no deja hacer nada.",
  },
  frecuencias: {
    columnas: [["columna", "Columna de la que contar valores", "categoría, texto, sí/no o fecha"]],
    criterio: "Cuántas veces sale cada valor y qué proporción es; los ausentes cuentan como «sin valor». Calcula en vivo en el banco; sin R el banco queda en gris y no deja hacer nada.",
  },
  comparar_grupos: {
    columnas: [["columna_grupo", "Columna que separa los grupos", "categoría con los dos grupos"],
      ["columna_valor", "Columna numérica a comparar", "número"]],
    criterio: "Diferencia del segundo grupo menos el primero (Welch, con Mann-Whitney y Shapiro-Wilk de supuestos), con tamaño del efecto; el valor p nunca es un veredicto. Contrasta con R al ejecutar; los demás grupos quedan fuera.",
  },
  contingencia: {
    columnas: [["columna_filas", "Columna de las filas", "categoría"],
      ["columna_columnas", "Columna de las columnas", "categoría"]],
    criterio: "Cruce de conteos; en automático, Fisher en cruces 2x2 con esperado menor que 5 y si no chi-cuadrado (con simulación y semilla si hay esperados pequeños). Supuestos antes y p nunca veredicto.",
  },
  correlacion: {
    columnas: [["columna_x", "Primera columna", "número"],
      ["columna_y", "Segunda columna", "número"]],
    criterio: "Coeficiente según el método elegido (Pearson en línea recta, Spearman por rangos); intervalo y p con R. Correlación no es causa.",
  },
  regresion: {
    columnas: [["columna_respuesta", "Columna que quieres explicar", "número"],
      ["columnas_predictoras", "Columnas que explican", "número (una categoría de texto bloquea la ejecución)"]],
    criterio: "Coeficientes, R² y residuos fila a fila; errores estándar y p con R. Regresión no es causa.",
  },
  serie_temporal: {
    columnas: [["columna_tiempo", "Columna del tiempo", "fecha o número que ordena, un valor por paso"],
      ["columna_valor", "Columna de la serie", "número"]],
    criterio: "Tendencia, media móvil (el suavizado de la serie) y previsión con su margen suponiendo que sigue igual; patrón estacional solo con dos vueltas completas y datos de sobra. Intervalo con R, sin promesa de acierto.",
  },
  grafico: {
    columnas: [["columna_x", "Categoría / eje horizontal / tramo", "categoría, fecha o número; en dispersión, número"],
      ["columna_y", "Valor (eje vertical)", "número"],
      ["columna_grupo", "Columna que separa los grupos", "categoría con los grupos (pirámide: exactamente dos)"]],
    criterio: "Gráfico del tipo elegido (barras, horizontales, apiladas, agrupadas, línea, área, dispersión, tarta, rosquilla, pirámide, embudo, cascada o mapa de calor) con su tabla exacta siempre junto a él; en dispersión el eje horizontal debe ser número y calcula en vivo en el banco; sin R el banco queda en gris y no deja hacer nada.",
  },
  filtrar: {
    columnas: [["columna", "Columna por la que filtrar", "cualquier tipo; el valor se compara según ese tipo"]],
    criterio: "Se quedan las filas que cumplen la comparación elegida; las demás quedan fuera y contadas.",
  },
  elegir_tabla: {
    columnas: [],
    criterio: "Parte de la tabla limpia ya ejecutada de la salida elegida; nunca de una muestra.",
  },
  texto_huecos: {
    columnas: [],
    criterio: "Texto con huecos entre llaves que se rellenan con los valores calculados por las piezas anteriores.",
  },
  mi_codigo_r: {
    columnas: [],
    criterio: "Tu código R manda: entra una tabla en «datos» y debe salir «resultado», sin archivos, red ni sistema; sin R el banco queda en gris y no deja hacer nada.",
  },
  grafico_investigacion: {
    columnas: [["columna_x", "Eje horizontal / tiempo / grupo", "número, fecha o categoría según el tipo"],
      ["columna_y", "Eje vertical", "número"],
      ["columna_grupo", "Separar por grupo", "categoría (caja y violín por grupo)"]],
    criterio: "Gráfico de investigación elegido (dispersión con recta, residuos, histograma, densidad, caja por grupo, violín por grupo o serie con previsión), en vivo en el banco, con su tabla exacta junto a él; sin R el banco queda en gris y no deja hacer nada.",
  },
};
function criterioPiezaBancoHtml(pieza, catalogoPieza) {
  const parametros = pieza.tipo === "agrupar_resumir"
    ? parametrosAgruparBanco(pieza.parametros)
    : { ...(pieza.parametros || {}) };
  if (pieza.tipo === "agrupar_resumir") {
    if (!parametros.agrupar_campos && parametros.agrupar)
      parametros.agrupar_campos = [parametros.agrupar];
    if (parametros.medida === "total") parametros.medida = "sumar";
  }
  /* El tipo es el de la tabla de su campo: con el mismo nombre en
     las dos entradas, cada campo lee el tipo de la suya. */
  const tipoDe = (nombre, clave) => {
    const columnas = columnasDeCampoBanco(pieza, clave || "").columnas;
    const columna = columnas.find((c) => c.nombre === nombre);
    return columna ? nombreTipo(columna.tipo)
      : (columnas.length ? "ya no llega: estaba guardada"
        : "sin conectar todavía");
  };
  const lineaColumna = (etiqueta, valor, formato, clave) => {
    const nombres = (Array.isArray(valor) ? valor : [valor]).filter(Boolean);
    const elegida = nombres.length
      ? nombres.map((n) => "«" + n + "» (" + tipoDe(n, clave) + ")").join(", ")
      : "sin elegir todavía";
    return "<p>Tipo de columna: " + escapar(etiqueta) + " = " +
      escapar(elegida) + ". Formato exigido: " + escapar(formato) + ".</p>";
  };
  if (pieza.codigo_tocado || pieza.codigo_propio ||
      parametros.codigo_r_editado) {
    return '<div class="criterio-visible" data-criterio-pieza role="status">' +
      "<p><strong>Qué se exige y con qué criterio</strong></p>" +
      "<p>Tipo de columna: la tabla que llega a la pieza. " +
      "Formato exigido: el que tu código espera.</p>" +
      "<p>Criterio aplicado: el código editado manda; el criterio " +
      "guiado de la pieza ya no se aplica. Vuelve al código generado " +
      "para recuperar el criterio guiado.</p></div>";
  }
  let lineas = "";
  let criterio = "";
  const definicion = CRITERIO_PIEZA_BANCO[pieza.tipo];
  if (definicion) {
    let columnasDef = definicion.columnas;
    if (pieza.tipo === "grafico_investigacion") {
      const tipoInv = parametros.tipo_investigacion || "dispersion_recta";
      if (["histograma", "densidad"].includes(tipoInv))
        columnasDef = columnasDef.filter(([clave]) => clave === "columna_y");
      else if (["caja_grupo", "violin"].includes(tipoInv))
        columnasDef = columnasDef.filter(([clave]) => clave !== "columna_x");
      else
        columnasDef = columnasDef.filter(([clave]) => clave !== "columna_grupo");
    }
    if (pieza.tipo === "grafico") {
      /* La columna de grupo solo manda en pirámide, mapa de calor y
         barras apiladas/agrupadas; en el resto no se exige. */
      const conGrupo = ["piramide", "mapa_calor", "barras_apiladas",
        "barras_agrupadas"].includes(parametros.tipo_grafico || "barras");
      if (!conGrupo)
        columnasDef = columnasDef.filter(([clave]) => clave !== "columna_grupo");
    }
    lineas = columnasDef.map(([clave, etiqueta, formato]) =>
      lineaColumna(etiqueta, parametros[clave], formato, clave)).join("");
    criterio = definicion.criterio;
    if (pieza.tipo === "comparar_grupos")
      criterio += " Grupos elegidos: primero «" +
        (parametros.grupo_a || "sin elegir") + "», segundo «" +
        (parametros.grupo_b || "sin elegir") + "».";
    if (pieza.tipo === "serie_temporal")
      criterio += " Periodo estacional: " +
        (parametros.periodo_estacional ?? "12") +
        "; pasos de previsión: " + (parametros.pasos_prevision ?? "3") +
        "; ventana de media móvil: " +
        (parametros.ventana_media_movil ?? "0") + ".";
    if (pieza.tipo === "grafico_investigacion" &&
        (parametros.tipo_investigacion || "") === "serie_prevision")
      criterio += " Previsión: " + (parametros.pasos_prevision ?? "3") +
        " pasos, intervalos: " + (parametros.intervalos ?? "0") + ".";
    if (pieza.tipo === "grafico_investigacion" &&
        (parametros.tipo_investigacion || "") === "violin")
      criterio += " Ancho del violín: " +
        ((parametros.ancho_violin || "igual") === "proporcional_n"
          ? "proporcional a cuántas filas tiene cada grupo"
          : "igual para todos los grupos") + ".";
    if (pieza.tipo === "grafico" &&
        ["tarta", "rosquilla"].includes(parametros.tipo_grafico || ""))
      criterio += " Corte de «Otras»: porciones por debajo del " +
        (parametros.umbral_otras_pct || "0") +
        " % se juntan en «Otras» (0 = sin juntar).";
    if (pieza.tipo === "grafico" &&
        (parametros.tipo_grafico || "") === "piramide")
      criterio += " Pirámide en " +
        ((parametros.piramide_en || "conteo") === "porcentaje"
          ? "porcentaje del total" : "conteo") + ", tramos " +
        ((parametros.orden_tramos || "como_llegan") === "de_menor_a_mayor"
          ? "de menor a mayor" : "como llegan en la tabla") + ".";
  } else if ((catalogoPieza.campos || []).length) {
    const formatoRol = { numerica: "número (porcentaje en puntos y duración en minutos)",
      conteo: "número entero de conteo desde 0",
      categorica: "categoría (cualquier tipo agrupable)",
      binaria: "dos valores distintos; una constante se rechaza",
      cualquiera: "cualquiera, según la pieza" };
    lineas = catalogoPieza.campos.map((campo) => {
      if (campo.tipo === "columna" || campo.tipo === "columnas") {
        const minimo = campo.minimo !== undefined && campo.minimo !== null
          ? "; mínimo " + campo.minimo + " columnas" : "";
        return lineaColumna(campo.etiqueta, parametros[campo.clave],
          (formatoRol[campo.rol] || "cualquiera, según la pieza") + minimo,
          campo.clave);
      }
      const valor = parametros[campo.clave] ?? campo.defecto ?? "";
      const limites = [
        campo.entero ? "número entero" : campo.tipo,
        campo.minimo !== undefined && campo.minimo !== null
          ? "mínimo " + campo.minimo : "",
        campo.maximo !== undefined && campo.maximo !== null
          ? "máximo " + campo.maximo : "",
        (campo.opciones || []).length
          ? "una de: " + campo.opciones.join(", ") : "",
        campo.requerido ? "obligatorio" : "opcional",
      ].filter(Boolean).join("; ");
      return "<p>Tipo de columna: no aplica a «" + escapar(campo.etiqueta) +
        "». Formato exigido: " + escapar(limites) + " (ahora: " +
        escapar(valor === "" ? "sin elegir" : valor) + ").</p>";
    }).join("");
    criterio = (catalogoPieza.descripcion || "Pieza estadística") +
      ". " + ((catalogoPieza.avisos_interpretacion || []).join(" "));
    if (catalogoPieza.no_disponible_hasta_fijar)
      criterio += " Esta pieza aún no se puede ejecutar hasta fijar su paquete: no se aplica ningún cálculo.";
  } else {
    return "";
  }
  const etiquetasMetodo = {
    chi_cuadrado: "chi-cuadrado", fisher: "Fisher", automatico: "automático",
    pearson: "Pearson", spearman: "Spearman", ambos: "ambos",
    barras: "barras", lineas: "líneas", dispersion: "dispersión",
    barras_horizontales: "barras horizontales",
    barras_apiladas: "barras apiladas", barras_agrupadas: "barras agrupadas",
    linea: "línea", area: "área", tarta: "tarta", rosquilla: "rosquilla",
    piramide: "pirámide", embudo: "embudo", cascada: "cascada",
    mapa_calor: "mapa de calor",
    dispersion_recta: "dispersión con recta", histograma: "histograma",
    densidad: "densidad", caja_grupo: "caja por grupo",
    violin: "violín por grupo", serie_prevision: "serie con previsión",
    sumar: "sumar", media: "media", mediana: "mediana", contar: "contar",
    minimo: "mínimo", maximo: "máximo", distintos: "valores distintos",
    primero: "primer valor", ultimo: "último valor",
    percentil_25: "percentil 25", percentil_75: "percentil 75",
    percentil_90: "percentil 90",
    porcentaje_total: "porcentaje del total",
    media_ponderada: "media ponderada", porcentaje: "porcentaje",
  };
  const metodoCrudo = parametros.metodo || parametros.medida ||
    parametros.tipo_grafico || parametros.tipo_investigacion || "";
  const metodo = etiquetasMetodo[metodoCrudo] || metodoCrudo;
  const semilla = parametros.semilla ??
    ((catalogoPieza.campos || []).length ? "20261213" : undefined);
  return '<div class="criterio-visible" data-criterio-pieza role="status">' +
    "<p><strong>Qué se exige y con qué criterio</strong></p>" + lineas +
    "<p>Criterio aplicado: " + escapar(criterio) +
    (metodo ? " Método/medida elegido: «" + escapar(metodo) + "»." : "") +
    (semilla !== undefined && semilla !== ""
      ? " Semilla visible: " + escapar(semilla) + "." : "") +
    "</p></div>";
}
function actualizarCriterioPiezaBanco(zona, pieza) {
  /* El criterio vive en «Ver ayuda completa»: si la capa
     está abierta se rehace con el borrador; en parámetros no va. */
  if ($("dialogo-ayuda-pieza-banco").open) abrirAyudaPiezaBanco();
}
function avisoRBancoHtml() {
  /* Solo cuando de verdad falta algo: con R listo el editor no
     lleva aviso de falta ni enlace CRAN ni «Comprobar R»
. Comprobando tampoco se afirma nada. */
  const estadoR = ultimoEstadoR;
  if (!estadoR || (estadoR.disponible && estadoR.estado === "listo"))
    return "";
  if (estadoR.estado === "sin_comprobar") {
    return '<div class="aviso-caja" role="note">⚠ No se ha podido ' +
      "comprobar si R está: no se afirma que falte ni que no esté " +
      'instalado.<span class="fila-botones">' +
      '<button type="button" class="boton secundario" ' +
      "data-comprobar-r>Comprobar R</button></span></div>";
  }
  if (estadoR.disponible) {
    return '<div class="aviso-caja" role="note">⚠ R está, pero ' +
      "falta algún paquete en su versión fijada" +
      ((estadoR.paquetes_faltantes || []).length
        ? ": " + escapar(estadoR.paquetes_faltantes.join(", ")) : "") +
      (modoUso === "servidor"
        ? ". R vive en el servidor: pide a quien administra que " +
          "instale lo que falta allí.</div>"
        : ". En Ayuda instalas lo que falta, solo con tu " +
          "consentimiento expreso; nada se instala solo.</div>");
  }
  if (modoUso === "servidor") {
    return '<div class="aviso-caja" role="note">⚠ Falta R en el ' +
      "servidor: el banco entero queda en gris y no deja hacer " +
      "nada dentro. R vive en el servidor: pide a quien " +
      "administra que lo instale allí.</div>";
  }
  return '<div class="aviso-caja" role="note">⚠ Falta R: el ' +
    "banco entero queda en gris y no deja hacer nada dentro " +
    "(«En espera: falta R»): no se inventa ningún contraste y el " +
    "resto del programa funciona perfecto. R es un programa " +
    "aparte y no viene dentro de ETLMaster: descarga la última " +
    "versión de R desde el enlace oficial de CRAN, instálala y " +
    'pulsa «Comprobar R».<span class="fila-botones">' +
    accionesRHtml() + "</span></div>";
}
/* ---------- pieza/editor R como los nodos ----------
   Pasos arriba tocables sin obligar en orden, columnas que le
   entran en lista con buscador/tipo en llano/papel, previa al pie
   solo con el resultado real del borrador (sin frase redactada,
   sin cuentas de la agrupación y sin total automático), código y
   ayuda completa solo al pedirlos, solo completo y error crítico
   que interrumpe. Conectar vive en la mesa y la salida es
   conectar a la pieza Salida y ejecutar el banco. */
estado.bancoPasosEditor = [];
estado.bancoPasoActual = 0;
estado.bancoEditorTocado = false;
estado.bancoFaltasEditor = [];
estado.bancoPreviaToken = 0;
estado.bancoPreviaTemporizador = null;
estado.bancoPreviaDatos = null;
estado.bancoCriticoMostrado = "";
estado.bancoCodigoAlAbrir = "";
const CLAVES_COLUMNA_BANCO = new Set([
  "columna", "campo_medida", "campo_base", "columna_grupo",
  "columna_valor", "columna_filas", "columna_columnas", "columna_x",
  "columna_y", "columna_respuesta", "columna_tiempo", "columna_texto",
  "columna_realidad", "columna_puntuacion", "columna_prevision",
  "columna_intervalo_min", "columna_intervalo_max",
]);
function papelColumnaBanco(clave, pieza) {
  const medida = (pieza.parametros || {}).medida;
  const papeles = {
    agrupar_campos: "Agrupar por",
    campo_medida: medida === "sumar" || medida === "total" ? "Sumar" : "Medir",
    campo_base: "Base",
    columna_grupo: "Separa grupos",
    /* Papel corto, como en Trabajo: sin él caía a la etiqueta
       entera del campo («Un comportamiento para cada valor de…»)
       y la píldora aplastaba el nombre de la columna en móvil. */
    columnas_grupo: "Agrupar por",
    columna_valor: "Valor",
    columna_filas: "Filas",
    columna_columnas: "Columnas",
    columna_x: "Eje horizontal",
    columna_y: "Eje vertical",
    columna_respuesta: "Explicar",
    columnas_predictoras: "Explica",
    columna_tiempo: "Tiempo",
    columna: "Elegida",
  };
  if (papeles[clave]) return papeles[clave];
  const campo = (bancoCatalogo(pieza.tipo).campos || [])
    .find((item) => item.clave === clave);
  return campo ? campo.etiqueta : "Elegida";
}
function selectorColumnasBancoHtml(pieza, clave, valor, etiquetaVacia) {
  /* Solo las columnas de la entrada de este campo, con su tabla
     nombrada: la lista mezclada de las dos tablas hacía elegir una
     columna de la otra y la previa decía que ya no estaba. */
  const { columnas, etiquetaTabla } = columnasDeCampoBanco(pieza, clave);
  const papel = papelColumnaBanco(clave, pieza);
  const grupo = "banco-col-" + clave;
  const enOtraTabla = valor && !columnas.some((c) => c.nombre === valor) &&
    entradasTablaBanco(pieza).some((entrada) =>
      (entrada.columnas || []).some((c) => c.nombre === valor));
  let filas = "";
  if (etiquetaVacia !== null)
    filas += filaColumnaEditorHtml("", "—", "radio", grupo, !valor, "",
      "", etiquetaVacia || "Sin elegir todavía");
  filas += columnas.map((columna) => filaColumnaEditorHtml(
    columna.nombre, nombreTipo(columna.tipo), "radio", grupo,
    columna.nombre === valor, papel)).join("");
  if (valor && !columnas.some((c) => c.nombre === valor))
    filas += filaColumnaEditorHtml(valor,
      enOtraTabla ? "está en la otra tabla: estaba guardada"
        : columnas.length ? "ya no llega: estaba guardada"
        : "guardada, sin conectar",
      "radio", grupo, true, papel);
  const etiqueta = etiquetaTabla
    ? '<p class="ayuda">' + escapar(etiquetaTabla) + "</p>" : "";
  if (!columnas.length)
    return '<div class="selector-columnas" data-selector-columnas>' +
      etiqueta +
      '<p class="ayuda">Sin tabla de entrada conectada todavía: ' +
      "conéctala en la mesa y aquí elegirás la columna de la lista, " +
      "con su tipo en llano. No se inventa ninguna columna.</p>" +
      (filas ? '<div class="lista-columnas">' + filas + "</div>" : "") +
      "</div>";
  return '<div class="selector-columnas" data-selector-columnas>' +
    etiqueta +
    /* El contador cuenta también la guardada que ya no está en su
       entrada: se enseña como tarjeta y la cuenta cuadra con lo
       que se ve. */
    buscadorColumnasHtml("banco-" + clave, columnas.length +
      (valor && !columnas.some((c) => c.nombre === valor) ? 1 : 0)) +
    '<div class="lista-columnas" role="radiogroup" aria-label="Columnas que le entran">' +
    filas +
    '<p class="sin-columnas-busqueda" data-sin-columnas hidden>' +
    "Ninguna columna se llama así. Borra la búsqueda para verlas " +
    "todas.</p></div></div>";
}
function transformarColumnasBanco(zona, pieza) {
  const camposCatalogo = bancoCatalogo(pieza.tipo).campos || [];
  zona.querySelectorAll("select[data-banco-param]").forEach((select) => {
    const clave = select.dataset.bancoParam;
    const campo = camposCatalogo.find((item) => item.clave === clave);
    if (!CLAVES_COLUMNA_BANCO.has(clave) &&
        !(campo && campo.tipo === "columna")) return;
    const opcionVacia = [...select.options]
      .find((opcion) => opcion.value === "" &&
        /sin (separar|elegir)|sin banda|sin previsión/i.test(opcion.textContent));
    const envoltura = document.createElement("div");
    envoltura.innerHTML = selectorColumnasBancoHtml(pieza, clave,
      select.value, opcionVacia ? opcionVacia.textContent.trim() : null);
    const selector = envoltura.firstElementChild;
    const campoDiv = select.closest(".campo");
    select.classList.add("oculto-columna");
    select.tabIndex = -1;
    select.setAttribute("aria-hidden", "true");
    selector.appendChild(select);
    if (campoDiv) campoDiv.appendChild(selector);
    else select.replaceWith(selector);
  });
  zona.querySelectorAll(".lista-casillas").forEach((lista) => {
    const primera = lista.querySelector("input[type=checkbox]");
    if (!primera) return;
    const clave = primera.hasAttribute("data-banco-agrupar-campo")
      ? "agrupar_campos"
      : primera.hasAttribute("data-banco-predictora")
        ? "columnas_predictoras"
        : primera.dataset.bancoCampoColumnas;
    const elegidas = [...lista.querySelectorAll("input:checked")]
      .map((casilla) => casilla.value);
    /* Solo las columnas de la entrada de este campo, con su tabla
       nombrada; la elegida que ya no está en su entrada sigue
       marcada como guardada, sin desaparecer. */
    const { columnas, etiquetaTabla } = columnasDeCampoBanco(pieza, clave);
    if (!columnas.length && !elegidas.length) return;
    const papel = papelColumnaBanco(clave, pieza);
    const guardadasFuera = elegidas.filter((nombre) =>
      !columnas.some((columna) => columna.nombre === nombre));
    lista.className = "selector-columnas";
    lista.setAttribute("data-selector-columnas", "");
    lista.innerHTML = (etiquetaTabla
        ? '<p class="ayuda">' + escapar(etiquetaTabla) + "</p>" : "") +
      buscadorColumnasHtml("banco-" + clave,
        columnas.length + guardadasFuera.length) +
      '<div class="lista-columnas">' + columnas.map((columna) =>
        filaColumnaEditorHtml(columna.nombre, nombreTipo(columna.tipo),
          "checkbox", "", elegidas.includes(columna.nombre), papel)
      ).join("") +
      guardadasFuera.map((nombre) => filaColumnaEditorHtml(nombre,
        entradasTablaBanco(pieza).some((entrada) =>
          (entrada.columnas || []).some((c) => c.nombre === nombre))
          ? "está en la otra tabla: estaba guardada"
          : "ya no llega: estaba guardada",
        "checkbox", "", true, papel)).join("") +
      '<p class="sin-columnas-busqueda" data-sin-columnas hidden>' +
      "Ninguna columna se llama así. Borra la búsqueda para verlas " +
      "todas.</p></div>";
    lista.querySelectorAll("input[type=checkbox]").forEach((casilla) => {
      if (clave === "agrupar_campos")
        casilla.setAttribute("data-banco-agrupar-campo", "");
      else if (clave === "columnas_predictoras")
        casilla.setAttribute("data-banco-predictora", "");
      else casilla.dataset.bancoCampoColumnas = clave;
    });
  });
}
function definicionPasosBanco(pieza) {
  const paso = (clave, etiqueta, claves) => ({ clave, etiqueta, claves });
  const porTipo = {
    elegir_tabla: [paso("tabla", "Qué tabla entra", ["__tabla"])],
    filtrar: [paso("columna", "Columna", ["columna"]),
      paso("comparacion", "Comparación", ["operador", "valor"])],
    agrupar_resumir: [paso("agrupar", "Agrupar por", ["agrupar_campos"]),
      paso("sumar", "Qué sumar", ["medida", "campo_medida", "campo_base"])],
    descriptivos: [paso("columna_valor", "Columna a describir", ["columna_valor"]),
      paso("columna_grupo", "Separar por grupo", ["columna_grupo"])],
    frecuencias: [paso("columna", "Columna", ["columna"])],
    comparar_grupos: [
      paso("columna_grupo", "Columna que separa", ["columna_grupo"]),
      paso("columna_valor", "Columna a comparar", ["columna_valor"]),
      paso("grupos", "Los dos grupos", ["grupo_a", "grupo_b"]),
      paso("semilla", "Semilla", ["semilla"])],
    contingencia: [paso("columna_filas", "Filas del cruce", ["columna_filas"]),
      paso("columna_columnas", "Columnas del cruce", ["columna_columnas"]),
      paso("metodo", "Contraste", ["metodo", "semilla"])],
    correlacion: [paso("columna_x", "Primera columna", ["columna_x"]),
      paso("columna_y", "Segunda columna", ["columna_y"]),
      paso("metodo", "Método", ["metodo", "semilla"])],
    regresion: [paso("columna_respuesta", "Qué explicar", ["columna_respuesta"]),
      paso("predictoras", "Columnas que explican", ["columnas_predictoras"]),
      paso("semilla", "Semilla", ["semilla"])],
    serie_temporal: [paso("columna_tiempo", "Columna del tiempo", ["columna_tiempo"]),
      paso("columna_valor", "Columna de la serie", ["columna_valor"]),
      paso("ajustes", "Periodo y previsión",
        ["periodo_estacional", "pasos_prevision", "ventana_media_movil", "semilla"])],
    grafico_investigacion: [
      paso("tipo", "Tipo de gráfico", ["tipo_investigacion"]),
      paso("ejes", "Ejes y grupos",
        ["columna_x", "columna_y", "columna_grupo"]),
      paso("ajustes", "Ajustes",
        ["ancho_violin", "columna_prevision", "columna_intervalo_min",
         "columna_intervalo_max", "intervalos"])],
    mi_codigo_r: [paso("codigo", "Tu código R", ["codigo_r_editado", "semilla"])],
    grafico: [paso("tipo", "Tipo de gráfico", ["tipo_grafico"]),
      paso("ejes", "Categoría y valor", ["columna_x", "columna_y", "columna_grupo"]),
      paso("ajustes", "Ajustes",
        ["umbral_otras_pct", "piramide_en", "orden_tramos"])],
    texto_huecos: [paso("texto", "Texto con huecos", ["plantilla"]),
      paso("cifras", "Cifra de cada hueco", ["__huecos"])],
  };
  if (porTipo[pieza.tipo]) return porTipo[pieza.tipo];
  const campos = bancoCatalogo(pieza.tipo).campos || [];
  if (campos.length)
    return [...campos.map((campo) =>
      paso(campo.clave, campo.etiqueta, [campo.clave])),
      paso("semilla", "Semilla", ["semilla"])];
  return [paso("configurar", "Configurar", [])];
}
function claveDeHijoBanco(hijo) {
  if (hijo.querySelector("[data-banco-info-tabla]") ||
      hijo.hasAttribute("data-banco-info-tabla")) return "__tabla";
  const hueco = hijo.querySelector("[data-banco-hueco]");
  if (hueco) return "__huecos";
  if (hijo.querySelector("[data-banco-agrupar-campo]")) return "agrupar_campos";
  if (hijo.querySelector("[data-banco-predictora]")) return "columnas_predictoras";
  const columnas = hijo.querySelector("[data-banco-campo-columnas]");
  if (columnas) return columnas.dataset.bancoCampoColumnas;
  const control = hijo.querySelector("[data-banco-param]");
  if (control) return control.dataset.bancoParam;
  return "";
}
function resumenPasoBanco(paso, pieza) {
  const parametros = pieza.parametros || {};
  if (paso.clave === "agrupar")
    return (parametros.agrupar_campos || []).join(", ") ||
      parametros.agrupar || "sin elegir";
  if (paso.clave === "sumar") {
    const agrupar = parametrosAgruparBanco(parametros);
    const medida = { total: "sumar", cuenta: "contar" }[agrupar.medida] ||
      agrupar.medida || "media";
    /* Contar guardado de antes: no hay columna que medir y no se
       arrastra el campo_medida anterior en el subtexto. */
    if (medida === "contar") return "contar filas";
    return agrupar.campo_medida
      ? medida + " · " + agrupar.campo_medida : medida + " · sin elegir";
  }
  if (paso.clave === "cifras") {
    const huecos = [...new Set([...String(parametros.plantilla || "")
      .matchAll(/\{([A-Za-z_][A-Za-z0-9_]*)\}/g)].map((m) => m[1]))];
    if (!huecos.length) return "sin huecos en el texto";
    const asignados = new Map((parametros.huecos || [])
      .filter((hueco) => hueco.campo && hueco.origen_id)
      .map((hueco) => [hueco.nombre, hueco.campo]));
    return huecos.map((hueco) => asignados.has(hueco)
      ? "{" + hueco + "} ← " + asignados.get(hueco)
      : "{" + hueco + "} sin elegir").join(" · ");
  }
  if (paso.clave === "semilla")
    return String(parametros.semilla ?? "20261213");
  if (paso.clave === "tipo" && pieza.tipo === "grafico")
    return parametros.tipo_grafico || "barras";
  if (paso.clave === "tipo" && pieza.tipo === "grafico_investigacion")
    return parametros.tipo_investigacion || "dispersion_recta";
  if (paso.clave === "ajustes" && pieza.tipo === "grafico")
    return "otras " + (parametros.umbral_otras_pct || "0") + " % · " +
      (parametros.piramide_en || "conteo") + " · " +
      (parametros.orden_tramos || "como_llegan").replaceAll("_", " ");
  if (paso.clave === "columna_grupo" && pieza.tipo === "descriptivos")
    return parametros.columna_grupo || "sin separar (opcional)";
  if (paso.clave === "tabla") {
    const salida = (estado.banco.salidas || [])
      .find((item) => item.id === parametros.salida_id);
    return salida ? salida.nombre : "sin tabla cargada";
  }
  if (paso.clave === "revisar") return "previa al pie";
  const camposCatalogo = bancoCatalogo(pieza.tipo).campos || [];
  const defectos = { operador: "igual", metodo: pieza.tipo === "contingencia"
      ? "auto" : "ambos", semilla: "20261213", periodo_estacional: "12",
    pasos_prevision: "3", ventana_media_movil: "0", intervalos: "0",
    ancho_violin: "igual" };
  const valores = paso.claves.map((clave) => {
    const campo = camposCatalogo.find((item) => item.clave === clave);
    const valor = parametros[clave] ??
      (campo ? campo.defecto : undefined) ?? defectos[clave];
    if (Array.isArray(valor)) return valor.join(", ");
    return valor === undefined || valor === null ? "" : String(valor);
  }).filter(Boolean);
  if (valores.length) return recortar(valores.join(" · "), 42);
  /* Campo opcional vacío no es una falta: se dice opcional y el
     paso queda hecho (vacío de columnas es «todas», de grupo es
     «sin separar», según la ayuda de cada campo). */
  const opcional = paso.claves.length && paso.claves.every((clave) => {
    const campo = camposCatalogo.find((item) => item.clave === clave);
    return campo && !campo.requerido;
  });
  return opcional ? "opcional" : "sin elegir";
}
function montarEditorPiezaBanco(zona, pieza) {
  transformarColumnasBanco(zona, pieza);
  const definicion = definicionPasosBanco(pieza);
  const hijos = [...zona.children];
  const nombreCampo = hijos.find((hijo) =>
    hijo.querySelector('[data-banco-param="__nombre"]'));
  const avisos = hijos.filter((hijo) =>
    hijo.classList.contains("aviso-caja"));
  const secciones = definicion.map((paso) => {
    const seccion = document.createElement("section");
    seccion.className = "seccion-paso-editor";
    seccion.dataset.pasoClave = paso.clave;
    const titulo = document.createElement("h3");
    titulo.textContent = paso.etiqueta;
    seccion.appendChild(titulo);
    if (paso.claves.some((clave) => CLAVES_COLUMNA_BANCO.has(clave) ||
        ["agrupar_campos", "columnas_predictoras"].includes(clave) ||
        (bancoCatalogo(pieza.tipo).campos || []).some((campo) =>
          campo.clave === clave && ["columna", "columnas"].includes(campo.tipo)))) {
      const ayuda = document.createElement("p");
      ayuda.className = "ayuda-paso-editor";
      ayuda.textContent = "Columnas que le entran, en lista con " +
        "buscador. Tipo en llano: texto · número · fecha. Si cambias " +
        "la marca, la previa del pie se rehace sin salir.";
      seccion.appendChild(ayuda);
    }
    return { ...paso, seccion };
  });
  let ultimaSeccion = secciones[0];
  for (const hijo of hijos) {
    if (hijo === nombreCampo || avisos.includes(hijo)) continue;
    const clave = claveDeHijoBanco(hijo);
    const destino = secciones.find((paso) => paso.claves.includes(clave)) ||
      ultimaSeccion;
    if (destino) { destino.seccion.appendChild(hijo); ultimaSeccion = destino; }
  }
  const revisar = document.createElement("section");
  revisar.className = "seccion-paso-editor";
  revisar.dataset.pasoClave = "revisar";
  const catalogo = bancoCatalogo(pieza.tipo);
  revisar.innerHTML = "<h3>Revisar</h3>" +
    '<p class="ayuda-paso-editor">' +
    escapar(catalogo.titulo || pieza.titulo || pieza.nombre) +
    (catalogo.descripcion
      ? ": " + escapar(catalogo.descripcion.replace(/\.+\s*$/, "")) + "."
      : ".") +
    " La previa del pie enseña el resultado tal cual quedará. " +
    "Todavía no se ha aplicado nada.</p>";
  if (nombreCampo) revisar.appendChild(nombreCampo);
  zona.innerHTML = "";
  avisos.forEach((aviso) => zona.appendChild(aviso));
  secciones.forEach((paso) => zona.appendChild(paso.seccion));
  zona.appendChild(revisar);
  estado.bancoPasosEditor = [...secciones,
    { clave: "revisar", etiqueta: "Revisar", claves: [], seccion: revisar }];
  estado.bancoPasoActual = Math.max(0, Math.min(
    estado.bancoPasoActual || 0, estado.bancoPasosEditor.length - 1));
  pintarPasosPiezaBanco();
  mostrarPasoPiezaBanco(estado.bancoPasoActual, false);
}
function pintarPasosPiezaBanco() {
  const lista = $("pasos-pieza-banco");
  const pasos = estado.bancoPasosEditor || [];
  lista.innerHTML = pasos.map((paso, indice) =>
    '<li><button type="button" class="paso-editor-boton" ' +
    'data-paso-pieza-banco="' + indice + '">' +
    '<span class="marca-paso" aria-hidden="true">' + (indice + 1) +
    '</span><span class="textos-paso"><strong>' +
    escapar(paso.etiqueta) + '</strong>' +
    '<span class="sub-paso"></span>' +
    '<span class="estado-paso"></span></span></button></li>').join("");
  lista.querySelectorAll("[data-paso-pieza-banco]").forEach((boton) =>
    boton.addEventListener("click", () =>
      mostrarPasoPiezaBanco(Number(boton.dataset.pasoPiezaBanco), true)));
}
function mostrarPasoPiezaBanco(indice, enfocar) {
  const pasos = estado.bancoPasosEditor || [];
  if (!pasos.length) return;
  estado.bancoPasoActual = Math.max(0, Math.min(indice, pasos.length - 1));
  pasos.forEach((paso, i) => {
    paso.seccion.hidden = i !== estado.bancoPasoActual;
  });
  actualizarEditorPiezaBanco();
  if (enfocar) {
    $("banco-config").scrollTop = 0;
    const seccion = pasos[estado.bancoPasoActual].seccion;
    const destino = seccion.querySelector("[data-buscar-columnas]") ||
      seccion.querySelector(
        'select:not(.oculto-columna), textarea, ' +
        'input:not([type="hidden"]):not(.oculto-columna)');
    if (destino) destino.focus({ preventScroll: true });
  }
}
function pasoDeClaveBanco(clave, pieza) {
  const definicion = definicionPasosBanco(pieza);
  const paso = definicion.find((item) => item.claves.includes(clave));
  return paso ? paso.clave : (definicion[0] || {}).clave || "revisar";
}
function codigoTocadoBorradorBanco(pieza) {
  if (pieza.tipo === "mi_codigo_r") return true;
  return Boolean(String((pieza.parametros || {}).codigo_r_editado || "").trim());
}
/* Aviso en llano si la columna elegida no está en la tabla de su
   campo, con el mismo texto que la previa del servidor. Con una
   sola entrada es la frase de siempre; con dos, si está en la otra
   tabla se dice dónde está y de cuál elige este campo. Una entrada
   sin conectar o sin resultado todavía no da este aviso. */
function motivoColumnaFueraDeSuEntradaBanco(pieza, clave, nombre) {
  const entradas = entradasTablaBanco(pieza);
  const nombres = entradas.map((entrada) =>
    new Set((entrada.columnas || []).map((columna) => columna.nombre)));
  if (entradas.length < 2) {
    /* Campo de la segunda tabla sin segunda conectada: lo dice la
       falta de conexión, no un falso «ya no está». */
    if (entradaDeCampoBanco(pieza, clave) === 1) return "";
    if (!nombres.length || !nombres[0].size) return "";
    const enPrimera = entradas[0].nombre
      ? " («" + entradas[0].nombre + "»)" : "";
    const emparejan = pieza.tipo === "comparar_cantidades" &&
        Array.isArray((pieza.parametros || {}).columnas_clave)
      ? pieza.parametros.columnas_clave
          .map((item) => String(item).trim()).filter(Boolean)
      : [];
    if (emparejan.length && clave === "columnas_clave")
      return "Falta conectar la segunda tabla: las columnas que " +
        "emparejan (" +
        emparejan.map((item) => "«" + item + "»").join(", ") +
        ") necesitan las dos tablas y solo entra la primera" +
        enPrimera + ". Conecta la segunda tabla con su cable en la " +
        "mesa; no se ha aplicado nada.";
    if (nombres[0].has(nombre)) return "";
    if (emparejan.length && clave === "columna_real")
      return "Falta conectar la segunda tabla: la columna «" +
        nombre + "» no está en la primera tabla que entra" +
        enPrimera + " y las columnas que emparejan necesitan las " +
        "dos tablas. Conecta la segunda tabla con su cable en la " +
        "mesa; no se ha aplicado nada.";
    if (pieza.tipo === "comparar_cantidades" && clave === "columna_real")
      return "La columna «" + nombre + "» ya no está en la tabla " +
        "que entra" + enPrimera + ". Si estaba en la segunda " +
        "tabla, falta conectar la segunda tabla con su cable en " +
        "la mesa; si no, elige otra columna en este campo. No se " +
        "ha aplicado nada.";
    return "La columna «" + nombre + "» ya no está en la tabla " +
      "que entra. Eso rompe la lógica de esta pieza.";
  }
  const ordinales = ["primera", "segunda"];
  const entrada = entradaDeCampoBanco(pieza, clave);
  if (entrada === "ambas") {
    if (!nombres[0].size || !nombres[1].size) return "";
    for (const indice of [0, 1])
      if (nombres[indice].has(nombre) && !nombres[1 - indice].has(nombre))
        return "La columna «" + nombre + "» está en la " +
          ordinales[indice] + " tabla que entra («" +
          entradas[indice].nombre + "»), pero no en la " +
          ordinales[1 - indice] + " («" + entradas[1 - indice].nombre +
          "»), y las columnas que emparejan tienen que estar en las " +
          "dos. Elige una columna que esté en las dos tablas; no se " +
          "ha aplicado nada.";
    return !nombres[0].has(nombre) && !nombres[1].has(nombre)
      ? "La columna «" + nombre + "» ya no está en ninguna de las " +
        "dos tablas que entran («" + entradas[0].nombre + "» y «" +
        entradas[1].nombre + "»). Eso rompe la lógica de esta " +
        "pieza. No se ha aplicado nada."
      : "";
  }
  if (entrada >= entradas.length || !nombres[entrada].size ||
      nombres[entrada].has(nombre))
    return "";
  const otra = 1 - entrada;
  if (nombres[otra].has(nombre))
    return "La columna «" + nombre + "» está en la " + ordinales[otra] +
      " tabla que entra («" + entradas[otra].nombre + "»), no en la " +
      ordinales[entrada] + " («" + entradas[entrada].nombre +
      "»), y este campo elige de la " + ordinales[entrada] +
      ". Elige una columna de la " + ordinales[entrada] +
      " tabla en este campo; no se ha aplicado nada.";
  return "La columna «" + nombre + "» ya no está en la " +
    ordinales[entrada] + " tabla que entra («" +
    entradas[entrada].nombre + "»). Eso rompe la lógica de esta " +
    "pieza. No se ha aplicado nada.";
}
function faltasPiezaBanco(pieza) {
  const parametros = pieza.parametros || {};
  const faltas = [];
  const anadir = (clave, texto, controlClave) =>
    faltas.push({ clave, texto, controlClave: controlClave || clave });
  const texto = (clave) => String(parametros[clave] || "").trim();
  if (pieza.cuarentena && !pieza.cuarentena.puede_ejecutar &&
      parametros.aprobar_codigo_huella !== pieza.cuarentena.huella)
    anadir(pasoDeClaveBanco("codigo_r_editado", pieza),
      "Código importado en cuarentena: revísalo y aprueba su huella " +
      "antes de aplicar; no se ejecuta en previa.");
  const entradas = bancoCatalogo(pieza.tipo).entradas || [];
  const cables = (estado.banco && estado.banco.cables) || [];
  if (entradas.length && !cables.some((cable) => cable.destino_id === pieza.id))
    anadir((definicionPasosBanco(pieza)[0] || {}).clave || "revisar",
      pieza.tipo === "texto_huecos"
        ? "Conecta en la mesa una pieza que dé una cifra: sin eso no hay texto que rellenar."
        : "Conecta una tabla de entrada con un cable en la mesa: sin eso no hay columnas que elegir ni previa que enseñar.");
  if (pieza.tipo === "elegir_tabla" && !texto("salida_id"))
    anadir("tabla", "Elige qué salida de Trabajo entra por esta pieza.");
  const tocado = codigoTocadoBorradorBanco(pieza);
  if (pieza.tipo === "mi_codigo_r" &&
      !texto("codigo_r_editado") &&
      !(estado.bancoPlantillaCodigoR &&
        estado.bancoPlantillaCodigoR.pieza_id === pieza.id))
    anadir("codigo", "Escribe tu código R o vuelve a la plantilla.",
      "codigo_r_editado");
  if (!tocado) {
    const exige = (clave, mensaje) => {
      if (!texto(clave)) anadir(pasoDeClaveBanco(clave, pieza), mensaje, clave);
    };
    if (pieza.tipo === "filtrar") {
      exige("columna", "Elige la columna por la que filtrar.");
      if (!["vacio", "no_vacio"].includes(parametros.operador || "igual"))
        exige("valor", "Escribe el valor con el que comparar, o elige «está vacío».");
    } else if (pieza.tipo === "agrupar_resumir") {
      const agrupar = parametrosAgruparBanco(parametros);
      const campos = agrupar.agrupar_campos || [];
      if (!campos.length && !texto("agrupar"))
        anadir("agrupar", "Elige al menos una columna por la que agrupar.",
          "agrupar_campos");
      const medida = { total: "sumar", cuenta: "contar" }[agrupar.medida] ||
        agrupar.medida || "media";
      if (medida !== "contar" && !String(agrupar.campo_medida || "").trim())
        anadir(pasoDeClaveBanco("campo_medida", pieza),
          "Elige la columna que quieres medir.", "campo_medida");
      if (["porcentaje", "media_ponderada"].includes(medida) &&
          !String(agrupar.campo_base || "").trim())
        anadir(pasoDeClaveBanco("campo_base", pieza),
          "Elige la otra columna: la de referencia o la que hace de peso.",
          "campo_base");
    } else if (pieza.tipo === "descriptivos") {
      exige("columna_valor", "Elige la columna numérica que quieres describir.");
    } else if (pieza.tipo === "frecuencias") {
      exige("columna", "Elige la columna de la que contar valores.");
    } else if (pieza.tipo === "comparar_grupos") {
      exige("columna_grupo", "Elige la columna que separa los grupos.");
      exige("columna_valor", "Elige la columna numérica que quieres comparar.");
      exige("grupo_a", "Escribe el primer grupo, por ejemplo «Tienda».");
      exige("grupo_b", "Escribe el segundo grupo, distinto del primero.");
      if (texto("grupo_a") && texto("grupo_a") === texto("grupo_b"))
        anadir("grupos", "El segundo grupo debe ser distinto del primero.", "grupo_b");
    } else if (pieza.tipo === "contingencia") {
      exige("columna_filas", "Elige la columna que va en las filas del cruce.");
      exige("columna_columnas", "Elige la columna que va en las columnas del cruce.");
      if (texto("columna_filas") &&
          texto("columna_filas") === texto("columna_columnas"))
        anadir("columna_columnas", "Elige dos columnas distintas para cruzarlas.",
          "columna_columnas");
    } else if (pieza.tipo === "correlacion") {
      exige("columna_x", "Elige la primera columna numérica.");
      exige("columna_y", "Elige la segunda columna numérica.");
      if (texto("columna_x") && texto("columna_x") === texto("columna_y"))
        anadir("columna_y", "Elige dos columnas distintas: una consigo misma siempre da 1.",
          "columna_y");
    } else if (pieza.tipo === "regresion") {
      exige("columna_respuesta", "Elige la columna que quieres explicar.");
      if (!(parametros.columnas_predictoras || []).length)
        anadir("predictoras", "Elige al menos una columna que explique.",
          "columnas_predictoras");
      if ((parametros.columnas_predictoras || []).includes(texto("columna_respuesta")) &&
          texto("columna_respuesta"))
        anadir("predictoras", "La columna a explicar no puede explicarse a sí misma.",
          "columnas_predictoras");
    } else if (pieza.tipo === "serie_temporal") {
      exige("columna_tiempo", "Elige la columna del tiempo.");
      exige("columna_valor", "Elige la columna numérica de la serie.");
    } else if (pieza.tipo === "grafico_investigacion") {
      const tipoInv = parametros.tipo_investigacion || "dispersion_recta";
      if (["dispersion_recta", "residuos", "serie_prevision"].includes(tipoInv)) {
        exige("columna_x", "Elige qué va en el eje horizontal.");
        exige("columna_y", "Elige la columna numérica del eje vertical.");
      } else if (["histograma", "densidad"].includes(tipoInv)) {
        exige("columna_y", "Elige la columna numérica que quieres mirar.");
      } else if (["caja_grupo", "violin"].includes(tipoInv)) {
        exige("columna_grupo", "Elige la columna que separa los grupos.");
        exige("columna_y", "Elige la columna numérica de cada grupo.");
      }
    } else if (pieza.tipo === "grafico") {
      exige("columna_x", "Elige la columna de categorías o del eje horizontal.");
      exige("columna_y", "Elige la columna numérica del valor.");
      if (["piramide", "mapa_calor", "barras_apiladas", "barras_agrupadas"]
          .includes(parametros.tipo_grafico || "barras"))
        exige("columna_grupo", "Elige la columna que separa los grupos.");
    } else if (pieza.tipo === "texto_huecos") {
      exige("plantilla", "Escribe el texto con huecos entre llaves.");
      const huecos = [...String(parametros.plantilla || "")
        .matchAll(/\{([A-Za-z_][A-Za-z0-9_]*)\}/g)].map((m) => m[1]);
      const asignados = new Set((parametros.huecos || [])
        .filter((h) => h.campo && h.origen_id).map((h) => h.nombre));
      for (const hueco of [...new Set(huecos)])
        if (!asignados.has(hueco))
          anadir("cifras", "Di qué cifra va en el hueco {" + hueco + "}.", "__huecos");
    }
    for (const campo of bancoCatalogo(pieza.tipo).campos || []) {
      const valor = parametros[campo.clave] ?? campo.defecto;
      if (campo.requerido && (valor === undefined || valor === null ||
          valor === "" || (Array.isArray(valor) && !valor.length)))
        anadir(campo.clave, "Elige «" + campo.etiqueta + "» para esta pieza.",
          campo.clave);
      if (campo.tipo === "columnas" && campo.minimo &&
          Array.isArray(valor) && valor.length < campo.minimo)
        anadir(campo.clave, "«" + campo.etiqueta + "» necesita al menos " +
          campo.minimo + " columnas.", campo.clave);
      if (campo.tipo === "numero" && valor !== "" && valor !== null &&
          valor !== undefined) {
        const numero = Number(String(valor).replace(",", "."));
        if (!Number.isFinite(numero) ||
            (campo.minimo !== null && campo.minimo !== undefined &&
             numero < campo.minimo) ||
            (campo.maximo !== null && campo.maximo !== undefined &&
             numero > campo.maximo))
          anadir(campo.clave, "«" + campo.etiqueta + "» debe ser un número" +
            (campo.minimo !== null && campo.minimo !== undefined
              ? " entre " + campo.minimo + " y " + campo.maximo : "") + ".",
            campo.clave);
      }
    }
    /* Columna guardada que ya no llega a la entrada de su campo:
       rompe la lógica, y se dice en llano dónde está si está en la
       otra tabla. */
    if ((pieza.columnas_entrada || []).length) {
      const configuradas = [];
      const parametrosColumnas = pieza.tipo === "agrupar_resumir"
        ? parametrosAgruparBanco(parametros) : parametros;
      for (const clave of CLAVES_COLUMNA_BANCO) {
        const valorColumna = String(parametrosColumnas[clave] || "").trim();
        if (valorColumna) configuradas.push([clave, valorColumna]);
      }
      for (const campo of parametros.agrupar_campos || [])
        configuradas.push(["agrupar_campos", campo]);
      for (const campo of parametros.columnas_predictoras || [])
        configuradas.push(["columnas_predictoras", campo]);
      for (const campo of bancoCatalogo(pieza.tipo).campos || []) {
        const valor = parametros[campo.clave];
        if (campo.tipo === "columna" && valor)
          configuradas.push([campo.clave, String(valor)]);
        if (campo.tipo === "columnas" && Array.isArray(valor))
          valor.forEach((item) => configuradas.push([campo.clave, String(item)]));
      }
      for (const [clave, nombre] of configuradas) {
        const motivo = motivoColumnaFueraDeSuEntradaBanco(
          pieza, clave, nombre);
        /* La segunda sin conectar se dice una vez, como en la
           previa: la cantidad real y las que emparejan la piden
           las dos y repetirlo no añade nada. */
        if (motivo && !(motivo.startsWith(
              "Falta conectar la segunda tabla") &&
            faltas.some((falta) => falta.texto.startsWith(
              "Falta conectar la segunda tabla"))))
          faltas.push({ clave: pasoDeClaveBanco(clave, pieza),
            texto: motivo, controlClave: clave, critico: true });
      }
    }
  }
  const semilla = parametros.semilla;
  if (semilla !== undefined && semilla !== "" && semilla !== null &&
      !/^\d+$/.test(String(semilla).trim()))
    anadir(pasoDeClaveBanco("semilla", pieza),
      "La semilla debe ser un número entero entre 0 y 2147483647.", "semilla");
  return faltas;
}
function actualizarEditorPiezaBanco() {
  const pieza = estado.bancoBorrador;
  if (!pieza || !$("dialogo-pieza-banco").open) return;
  const faltas = faltasPiezaBanco(pieza);
  estado.bancoFaltasEditor = faltas;
  const resumen = $("resumen-error-pieza-banco");
  resumen.hidden = !faltas.length;
  /* Falta no es error: resumen ambar siempre; rojo solo si hay un
     critico que rompe la logica de la pieza. */
  resumen.classList.toggle("neutro", !faltas.some((falta) => falta.critico));
  if (faltas.length) {
    $("resumen-error-pieza-banco-titulo").textContent = faltas.length === 1
      ? "Falta completar el paso" : "Faltan cosas para completar el paso";
    $("resumen-error-pieza-banco-detalle").innerHTML = "<ul>" +
      faltas.map((falta, i) => '<li><button type="button" ' +
        'class="enlace-falta" data-falta-pieza-banco="' + i + '">' +
        escapar(falta.texto) + "</button></li>").join("") + "</ul>";
    $("resumen-error-pieza-banco-detalle")
      .querySelectorAll("[data-falta-pieza-banco]").forEach((boton) =>
        boton.addEventListener("click", () =>
          irAFaltaPiezaBanco(faltas[Number(boton.dataset.faltaPiezaBanco)])));
  }
  const pasos = estado.bancoPasosEditor || [];
  document.querySelectorAll("#pasos-pieza-banco .paso-editor-boton")
    .forEach((boton, indice) => {
      const paso = pasos[indice];
      if (!paso) return;
      const critica = faltas.some(
        (item) => item.clave === paso.clave && item.critico);
      const subTexto = resumenPasoBanco(paso, pieza);
      /* Hecho solo completo: Revisar no esta hecho mientras falte
         algo en cualquier paso, y un paso «sin elegir» tampoco. */
      const falta = faltas.some((item) => item.clave === paso.clave) ||
        (paso.clave === "revisar" && faltas.length > 0) ||
        subTexto.includes("sin elegir");
      const ahora = indice === estado.bancoPasoActual;
      boton.classList.toggle("ahora", ahora);
      boton.classList.toggle("hecho", !falta && !ahora);
      boton.classList.toggle("falta", falta && !critica);
      boton.classList.toggle("critico", critica);
      boton.setAttribute("aria-current", ahora ? "step" : "false");
      const sub = boton.querySelector(".sub-paso");
      if (sub) sub.textContent = subTexto;
      const estadoPaso = boton.querySelector(".estado-paso");
      if (estadoPaso)
        estadoPaso.textContent = ahora ? "● ahora"
          : falta ? "falta" : "✓ hecho";
    });
  const aplicar = $("guardar-pieza-banco");
  const frenoCodigo = estado.errorCodigoRBanco &&
    estado.errorCodigoRBanco.piezaId === pieza.id &&
    estado.errorCodigoRBanco.codigo ===
      String((pieza.parametros || {}).codigo_r_editado || "");
  aplicar.disabled = faltas.length > 0 || Boolean(frenoCodigo);
  const porque = $("porque-aplicar-pieza-banco");
  porque.hidden = !faltas.length && !frenoCodigo;
  porque.textContent = faltas.length
    ? "«Aplicar paso» se enciende cuando esté completo: " + faltas[0].texto
    : frenoCodigo
      ? "«Aplicar paso» espera: tu código ha fallado en la prueba. " +
        "Corrige el error de la previa y vuelve a probarlo."
      : "";
  const probar = $("pieza-banco-probar-codigo");
  const propio = pieza.tipo === "mi_codigo_r";
  const enCuarentena = pieza.cuarentena && !pieza.cuarentena.puede_ejecutar &&
    (pieza.parametros || {}).aprobar_codigo_huella !==
      (pieza.cuarentena || {}).huella;
  probar.hidden = enCuarentena ||
    !(propio || codigoTocadoBorradorBanco(pieza));
  probar.textContent = propio ? "Probar mi código" : "Probar código tocado";
  $("pieza-banco-ver-codigo").hidden = propio;
  validarCamposBanco($("banco-config"), pieza);
}
function irAFaltaPiezaBanco(falta) {
  const pasos = estado.bancoPasosEditor || [];
  const indice = pasos.findIndex((paso) => paso.clave === falta.clave);
  if (indice >= 0) mostrarPasoPiezaBanco(indice, false);
  const zona = $("banco-config");
  const control = zona.querySelector(
    '[data-banco-param="' + CSS.escape(falta.controlClave || "") + '"]');
  const selector = control ? control.closest("[data-selector-columnas]") : null;
  const destino = (selector &&
      selector.querySelector("[data-buscar-columnas]")) || control ||
    (pasos[estado.bancoPasoActual] &&
      pasos[estado.bancoPasoActual].seccion.querySelector(
        "[data-buscar-columnas], input:not([type=hidden]), " +
        "select:not(.oculto-columna), textarea"));
  if (destino && destino.focus) destino.focus({ preventScroll: true });
}
