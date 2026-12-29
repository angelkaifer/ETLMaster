"use strict";
function elegidasDeColumna(filtros, columna) {
  /* Lado de la cifra que ya viene elegido por filtro o cruce
     de esa columna, espejo del servidor: un cruce «Otros»
     que excluye no elige lado. */
  const filtroCategoria = (filtros || []).find((f) =>
    f.opciones && f.opciones.arranque &&
    f.opciones.arranque.rol === "filtro_categoria" &&
    f.opciones.arranque.columna === columna);
  if (filtroCategoria &&
      Array.isArray(filtroCategoria.datos.seleccion) &&
      filtroCategoria.datos.seleccion.length) {
    return filtroCategoria.datos.seleccion.map(String);
  }
  const cruce = interaccionActual().cruce;
  if (cruce && cruce.columna === columna && !cruce.excluir) {
    return (cruce.valores || [cruce.valor]).map(String);
  }
  return [];
}
function ladoComparacionAplicada(comparacion, filtros) {
  /* De quién es la cifra con la comparación ya aplicada:
     elegida guardada en la ventana, resto elegido a propósito
     ("") o, sin guardar, las propias de filtro/cruce de esa
     columna (chip Sevilla: la cifra es de Sevilla aunque la
     elegida no se guarde). Una sola derivación para el
     resumen de barra y el aviso de reentrada: decir «resto»
     en el aviso mientras resumen y cifra dicen Sevilla era
     el fallo que se veía al lado. */
  if (comparacion.elegida) return String(comparacion.elegida);
  if (comparacion.elegida === "") return "resto";
  const propias = elegidasDeColumna(filtros, comparacion.columna)
    .filter((v) => v !== String(comparacion.valor));
  return propias.length ? propias.join(", ") : "resto";
}
function textoComparacionCategoria(filtros, columna, valorComp,
    elegidaPendiente) {
  /* Semántica en llano, la misma que calcula el productor:
     elegida de la ventana (Sevilla) frente a otra (Cádiz);
     sin elegida en la ventana, elegidas de filtro/cruce; sin
     ninguna, resto frente a esa categoría. Nunca el total
     que la incluye frente a ella. elegidaPendiente: undefined
     = lo que venga de filtro/cruce, "" = resto elegido,
     texto = elegida elegida. */
  if (!columna || valorComp === undefined || valorComp === null) {
    return "";
  }
  if (elegidaPendiente !== undefined && elegidaPendiente !== "") {
    return String(elegidaPendiente) === String(valorComp)
      ? "La categoría elegida ya es «" + valorComp +
        "»: elige otra para comparar."
      : elegidaPendiente + " frente a " + valorComp + ".";
  }
  if (elegidaPendiente === "") {
    return "Resto frente a " + valorComp + ".";
  }
  const elegidas = elegidasDeColumna(filtros, columna);
  const propias = elegidas.filter((v) => v !== String(valorComp));
  if (elegidas.length && !propias.length) {
    return "La categoría elegida ya es «" + valorComp +
      "»: elige otra para comparar.";
  }
  if (propias.length) {
    return propias.join(", ") + " frente a " + valorComp + ".";
  }
  return "Resto frente a " + valorComp + ".";
}
function textoComparacionObjetivo() {
  /* Alcance declarado: el objetivo compara
     el indicador de la medida principal; el resto sigue
     frente al periodo anterior, no se queda sin decir. */
  const principal = piezas().find((pieza) =>
    pieza.tipo === "indicador" && pieza.opciones &&
    pieza.opciones.arranque &&
    pieza.opciones.arranque.rol === "indicador_medida");
  return principal
    ? "Solo «" + principal.titulo + "»."
    : "Sin indicador de medida principal al que aplicar el objetivo.";
}
function htmlCruceYComparar(filtros) {
  /* Cruce puesto al pulsar y comparación en un gesto:
     periodo contra periodo, tienda contra tienda o real contra
     objetivo, sin informe nuevo. */
  const interaccion = interaccionActual();
  let html = "";
  if (interaccion.cruce) {
    /* Chip ámbar en la
       barra de filtros, «Filtro activo: … ×», quitar en un
       gesto. No solo color: el texto lo dice (WCAG 1.4.1). */
    const columnaLlana = String(interaccion.cruce.columna)
      .replaceAll("_", " ");
    const valorCruce = String(interaccion.cruce.etiqueta ||
      interaccion.cruce.valor);
    html += '<span class="chip-cruce">Filtro activo: ' +
      escapar(columnaLlana) + " = <strong>" +
      escapar(valorCruce) + "</strong> " +
      '<button type="button" class="chip-cruce-quitar" ' +
      'data-quitar-cruce aria-label="Quitar filtro activo: ' +
      escapar(columnaLlana) + " = " + escapar(valorCruce) +
      '" title="Quitar este filtro">×</button></span>';
  }
  const hayArranque = piezas().some((pieza) =>
    pieza.opciones && pieza.opciones.arranque &&
    pieza.opciones.arranque.rol);
  if (!hayArranque) return html;
  /* Modo elegido sin aplicar vive solo en pantalla: guardarlo
     en la definición sin cifra/columna envenenaba el autosave
     y cada guardado fallaba. */
  const comparacion = PD.compararModoPendiente
    ? { modo: PD.compararModoPendiente,
        objetivo: PD.compararErrorObjetivo
          ? PD.objetivoSinAplicar
          : PD.objetivoSinAplicar !== undefined &&
            PD.objetivoSinAplicar !== ""
            ? PD.objetivoSinAplicar
            : (interaccion.comparacion || {}).objetivo,
        columna: PD.columnaSinAplicar ??
          (interaccion.comparacion || {}).columna,
        valor: PD.categoriaSinAplicar ??
          (interaccion.comparacion || {}).valor,
        elegida: PD.elegidaSinAplicar !== undefined
          ? PD.elegidaSinAplicar
          : (interaccion.comparacion || {}).elegida }
    : interaccion.comparacion || { modo: "periodo" };
  const filtroCategoria = filtros.find((f) =>
    f.opciones && f.opciones.arranque &&
    f.opciones.arranque.rol === "filtro_categoria");
  /* Otra categoría elige columna y valor, no solo la
     principal compuesta: provincia/canal/cliente…*/
  const comparables = columnasComparables(filtros);
  const columnaComparable = comparables.find((c) =>
    c.columna === comparacion.columna) ||
    comparables.find((c) => filtroCategoria &&
      c.columna === filtroCategoria.opciones.arranque.columna) ||
    comparables[0] || null;
  const valoresComparables = columnaComparable
    ? columnaComparable.valores.map(String) : [];
  const valorComparable = valoresComparables.includes(
      String(comparacion.valor))
    ? String(comparacion.valor)
    : valoresComparables[0];
  /* Cifra de: elegida pendiente o aplicada; si nadie la ha
     tocado y filtro/cruce ya elige una sola, esa; si no, el
     resto. Con varias elegidas de filtro, el select enseña
     resto pero la nota dice las elegidas y aplicar sin
     tocar cifra conserva la regla del filtro. */
  const elegidasVentana = columnaComparable
    ? elegidasDeColumna(filtros, columnaComparable.columna)
      .filter((v) => v !== valorComparable)
    : [];
  const elegidaAplicada = (interaccion.comparacion || {}).elegida;
  const elegidaNota = PD.elegidaSinAplicar !== undefined
    ? PD.elegidaSinAplicar
    : elegidaAplicada !== undefined && elegidaAplicada !== null &&
        (interaccion.comparacion || {}).columna ===
          (columnaComparable || {}).columna
      ? String(elegidaAplicada)
      : undefined;
  const elegidaVentana = elegidaNota !== undefined &&
      valoresComparables.includes(String(elegidaNota))
    ? String(elegidaNota)
    : elegidaNota === "" ? ""
      : elegidasVentana.length === 1 ? elegidasVentana[0] : "";
  /* Sin columna temporal no hay periodo anterior que ofrecer
comparar sigue siendo objetivo u
     otra categoría, y un modo guardado «periodo» se lee como
     la primera comparación posible sin aplicar nada solo. */
  const perfilComparar = (arranqueActual() || {}).perfil || {};
  const hayTemporalComparar = Boolean(perfilComparar.temporal) ||
    filtros.some((f) => f.opciones && f.opciones.arranque &&
      f.opciones.arranque.rol === "filtro_periodo");
  if (!hayTemporalComparar && comparacion.modo === "periodo") {
    comparacion.modo = comparables.length ? "categoria" : "objetivo";
  }
  const modosComparar = hayTemporalComparar
    ? [["periodo", "periodo anterior"],
       ["objetivo", "un objetivo"],
       ["categoria", "otra categoría"]]
    : [["objetivo", "un objetivo"],
       ["categoria", "otra categoría"]];
  /* Opción elegida: la barra guarda el resumen
     veraz en una fila y el detalle editable vive en ventana
     flotante opaca. Con chip + objetivo/categoría la barra ya
     no envuelve a dos filas ni baja el lienzo.
     El resumen dice lo aplicado; lo pendiente de la ventana no
     lo cambia hasta Aplicar. */
  const aplicada = interaccion.comparacion || { modo: "periodo" };
  const principalComparar = piezas().find((pieza) =>
    pieza.tipo === "indicador" && pieza.opciones &&
    pieza.opciones.arranque &&
    pieza.opciones.arranque.rol === "indicador_medida");
  const esMoneda = principalComparar && principalComparar.datos &&
    principalComparar.datos.formato === "moneda";
  /* Resumen veraz de otra categoría: de quién es la cifra
     (elegida o resto) frente a quién, no solo el frente a. */
  const ladoAplicado = aplicada.modo === "categoria"
    ? ladoComparacionAplicada(aplicada, filtros)
    : "";
  const resumenComparar = aplicada.modo === "objetivo"
    ? "Comparar: objetivo " +
      formatoNumeroEspanol(aplicada.objetivo) + (esMoneda ? " €" : "")
    : aplicada.modo === "categoria"
      ? "Comparar: " + ladoAplicado + " frente a " +
        String(aplicada.valor ?? "")
      : "Comparar: periodo anterior";
  const notaComparar = comparacion.modo === "categoria"
    ? columnaComparable
      ? textoComparacionCategoria(
          filtros, columnaComparable.columna, valorComparable,
          elegidaNota)
      : "No hay una categoría con la que comparar en este panel."
    : comparacion.modo === "objetivo"
      ? textoComparacionObjetivo() +
        " Se compara con el objetivo; el resto sigue frente " +
        "al periodo anterior."
      : "Frente al periodo anterior.";
  html += '<span class="comparar-dashboard">' +
    '<button type="button" class="boton secundario comparar-resumen" ' +
    'data-comparar-resumen aria-haspopup="dialog" aria-expanded="' +
    (PD.compararAbierta ? "true" : "false") + '">' +
    escapar(resumenComparar) +
    ' <span aria-hidden="true">▾</span></button>' +
    '<span class="comparar-ventana" role="dialog" ' +
    'aria-label="Comparar" data-comparar-ventana' +
    (PD.compararAbierta ? "" : " hidden") + ">" +
    '<strong class="comparar-ventana-titulo">Comparar</strong>' +
    '<span class="suave">La barra guarda el resumen; aquí se ' +
    "edita el detalle.</span>" +
    '<label>Comparar contra ' +
    '<select data-comparar-modo aria-label="Comparar contra">' +
    modosComparar.map(([valor, etiqueta]) =>
      '<option value="' + valor + '"' +
      (comparacion.modo === valor ? " selected" : "") + ">" +
      etiqueta + "</option>").join("") + "</select></label>" +
    (comparacion.modo === "objetivo"
      ? '<label>Objetivo' + (esMoneda ? " (€)" : "") +
        ' <input type="text" inputmode="decimal" ' +
        'data-comparar-objetivo aria-label="Objetivo de comparación" value="' +
        escapar(String(comparacion.objetivo ?? "")) + '"' +
        (PD.compararErrorObjetivo
          ? ' aria-invalid="true" ' +
            'aria-describedby="error-comparar-objetivo"'
          : "") + '></label>' +
        /* Objetivo inválido en llano dentro de la ventana
antes solo borde
           marcado y anuncio para lector de pantalla. */
        (PD.compararErrorObjetivo
          ? '<span class="comparar-error" role="alert" ' +
            'id="error-comparar-objetivo">' +
            escapar(PD.compararErrorObjetivo) + "</span>"
          : "")
      : "") +
    (comparacion.modo === "categoria" && columnaComparable
      ? '<label>Columna ' +
        '<select data-comparar-columna aria-label="Columna de la categoría con la que comparar">' +
        comparables.map((comparable) =>
          '<option value="' + escapar(comparable.columna) + '"' +
          (comparable.columna === columnaComparable.columna
            ? " selected" : "") + ">" +
          escapar(comparable.titulo) + "</option>").join("") +
        "</select></label>" +
        '<label>Cifra de ' +
        '<select data-comparar-elegida aria-label="Cifra de qué categoría">' +
        '<option value=""' +
        (elegidaVentana === "" ? " selected" : "") +
        ">El resto</option>" +
        valoresComparables.map((valor) =>
          '<option value="' + escapar(valor) + '"' +
          (elegidaVentana === valor ? " selected" : "") + ">" +
          escapar(valor) + "</option>").join("") +
        "</select></label>" +
        '<label>Frente a ' +
        '<select data-comparar-categoria aria-label="Categoría con la que comparar">' +
        valoresComparables.map((valor) =>
          '<option value="' + escapar(valor) + '"' +
          (valorComparable === valor ? " selected" : "") + ">" +
          escapar(valor) + "</option>").join("") +
        "</select></label>"
      : "") +
    '<span class="suave comparar-ayuda">' +
    escapar(notaComparar) + "</span>" +
    '<span class="comparar-ventana-botones">' +
    '<button type="button" class="boton secundario" ' +
    'data-comparar-cancelar>Cancelar</button>' +
    '<button type="button" class="boton" ' +
    'data-comparar-aplicar aria-label="Aplicar comparación">' +
    "Aplicar</button></span></span></span>";
  return html;
}

function parseNumeroEspanol(texto) {
  /* «1.234,56», «100,5», «100.5» y «1.234» (miles) valen; el
     input type=number perdía la coma española en silencio
. Vacío = sin lado; basura = NaN. */
  const limpio = String(texto ?? "").trim().replace(/\s/g, "")
    .replace(/€$/, "");
  if (!limpio) return null;
  let normalizado;
  if (/^-?\d{1,3}(\.\d{3})+(,\d+)?$/.test(limpio)) {
    normalizado = limpio.replaceAll(".", "").replace(",", ".");
  } else if (/^-?\d+,\d+$/.test(limpio)) {
    normalizado = limpio.replace(",", ".");
  } else if (/^-?\d+(\.\d+)?$/.test(limpio)) {
    normalizado = limpio;
  } else {
    return NaN;
  }
  const numero = Number(normalizado);
  return Number.isFinite(numero) ? numero : NaN;
}
function formatoNumeroEspanol(valor) {
  if (valor === null || valor === undefined || valor === "") return "";
  return Number(valor).toLocaleString("es-ES", {
    minimumFractionDigits: 0, maximumFractionDigits: 2,
    useGrouping: "always" });
}
function filtrosPuestos() {
  /* Lo que sigue puesto al volver: categoría, rango, cruce,
     comparación y periodo concreto. «Último»/«Todo» son el
     arranque, no un filtro heredado. */
  const puestos = [];
  for (const filtro of definicion().filtros || []) {
    const datos = filtro.datos || {};
    if (datos.tipo_filtro === "categoria" &&
        Array.isArray(datos.seleccion) && datos.seleccion.length) {
      puestos.push(filtro.titulo.toLowerCase() + " = " +
        datos.seleccion.join(", "));
    } else if (datos.tipo_filtro === "rango" && datos.seleccion &&
        (datos.seleccion.desde !== null && datos.seleccion.desde !== undefined ||
         datos.seleccion.hasta !== null && datos.seleccion.hasta !== undefined)) {
      puestos.push(filtro.titulo.toLowerCase() + " " +
        (datos.seleccion.desde !== null && datos.seleccion.desde !== undefined
          ? "desde " + formatoNumeroEspanol(datos.seleccion.desde) : "") +
        (datos.seleccion.hasta !== null && datos.seleccion.hasta !== undefined
          ? " hasta " + formatoNumeroEspanol(datos.seleccion.hasta) : ""));
    } else if (datos.tipo_filtro === "periodo" && datos.seleccion &&
        String(datos.seleccion) !==
          String(datos.seleccion_inicial || "ultimo")) {
      const opcion = (datos.opciones || []).find((o) =>
        String(o.valor) === String(datos.seleccion));
      puestos.push("periodo " + (opcion ? opcion.etiqueta : datos.seleccion));
    }
  }
  const interaccion = interaccionActual();
  if (interaccion.cruce) {
    puestos.push(String(interaccion.cruce.columna).replaceAll("_", " ") +
      " = " + (interaccion.cruce.etiqueta || interaccion.cruce.valor));
  }
  for (const estadoDetalle of PD.detalleEstado.values()) {
    if (estadoDetalle.buscado) {
      puestos.push("buscador del detalle «" + estadoDetalle.buscado + "»");
    }
    if (estadoDetalle.orden) {
      puestos.push("detalle ordenado por " +
        nombreOrdenLlano(estadoDetalle.orden.columna));
    }
  }
  const comparacion = interaccion.comparacion || {};
  if (comparacion.modo === "objetivo" &&
      comparacion.objetivo !== null && comparacion.objetivo !== undefined) {
    puestos.push("objetivo " + formatoNumeroEspanol(comparacion.objetivo));
  } else if (comparacion.modo === "categoria" && comparacion.valor) {
    puestos.push("comparar " +
      ladoComparacionAplicada(
        comparacion, definicion().filtros || []) +
      " frente a " + comparacion.valor +
      (comparacion.columna
        ? " (" + String(comparacion.columna)
            .replaceAll("_", " ") + ")"
        : ""));
  }
  return puestos;
}
function pintarFiltros() {
  const barra = $("dashboard-filtros");
  if (!barra) return;
  const focoCapturado = capturarFoco(barra);
  const focoPrevio = barra.contains(document.activeElement)
    ? document.activeElement : null;
  const claveFoco = focoPrevio
    ? (focoPrevio.dataset.compararObjetivo !== undefined ? "objetivo"
      : focoPrevio.dataset.filtroPanel ? "periodo"
      : focoPrevio.dataset.compararModo !== undefined ? "modo" : null)
    : null;
  const valorFoco = focoPrevio ? focoPrevio.value : null;
  const filtros = definicion().filtros || [];
  /* Nombres duplicados con contexto: dos
     «Periodo» se distinguen por su columna/rol en el nombre
     accesible, sin cambiar el texto visible. */
  const titulosFiltro = filtros.map((f) => f.titulo);
  const nombreFiltro = (filtro) => {
    if (titulosFiltro.filter((t) => t === filtro.titulo).length < 2) {
      return filtro.titulo;
    }
    const recetaF = (filtro.opciones && filtro.opciones.arranque) || {};
    const contexto = recetaF.columna
      ? nombreLegible(recetaF.columna)
      : recetaF.rol === "filtro_periodo" ? "del panel"
      : "añadido por ti";
    return filtro.titulo + " (" + contexto + ")";
  };
  barra.hidden = !filtros.length && !interaccionActual().cruce;
  barra.classList.toggle("con-chip",
    Boolean(interaccionActual().cruce));
  const quitar = (filtro) => PD.editando
    ? '<button type="button" class="boton secundario" data-quitar-filtro="' +
      escapar(filtro.id) + '" aria-label="Quitar el filtro «' +
      escapar(nombreFiltro(filtro)) + '»">Quitar filtro</button>' : "";
  const puestos = filtrosPuestos();
  const clavePuestos = (PD.panel ? PD.panel.id : "") + "|" + puestos.join("|");
  if (PD.avisoFiltrosSuprimir) {
    PD.avisoFiltrosVisto = clavePuestos;
    PD.avisoFiltrosSuprimir = false;
  }
  const mostrarAvisoPuestos = puestos.length &&
    PD.avisoFiltrosVisto !== clavePuestos;
  /* Barra de altura estable:
     con chip, aviso o comparar con campo extra la barra se
     compacta para seguir en una fila; el aviso flota fuera
     del flujo (CSS) y no empuja el lienzo al recargar. */
  const modoCompararEfectivo = PD.compararModoPendiente ||
    (interaccionActual().comparacion || {}).modo || "periodo";
  barra.classList.toggle("con-aviso", Boolean(mostrarAvisoPuestos));
  barra.classList.toggle("con-comparar-extra",
    modoCompararEfectivo === "objetivo" ||
    modoCompararEfectivo === "categoria");
  if (mostrarAvisoPuestos && PD.avisoFiltrosAnunciado !== clavePuestos) {
    PD.avisoFiltrosAnunciado = clavePuestos;
    anunciar("Sigues con los filtros de la vez anterior: " +
      puestos.join("; ") + ". Puedes quitarlos en la barra de filtros.");
  }
  const avisoPuestosHtml = mostrarAvisoPuestos
    ? '<span class="aviso-filtros-persistidos">' +
      /* Texto en su propio span flexible: como texto suelto
         en el flex, una banda larga envolvía «Entendido» a
         una segunda fila de botones y robaba ~28 px al
         lienzo hasta recortar el% pagado. Ahora el texto envuelve dentro de
         su hueco y los botones no bajan de fila. */
      '<span class="aviso-filtros-texto">' +
      "De la vez anterior (guardado automático): " +
      escapar(puestos.join("; ")) + "</span>" +
      ' <button type="button" class="boton secundario" ' +
      'data-quitar-filtros>Quitar filtros</button>' +
      ' <button type="button" class="boton secundario" ' +
      'data-entendido-filtros>Entendido</button></span>'
    : "";
  /* La banda de persistencia va tras los filtros, en su propia
     fila a todo ancho: delante envolvía a dos filas con sus
     botones y robaba alto al lienzo hasta cortar la nota del
     indicador. Sigue visible
     con Quitar/Entendido y se anuncia igual (role=status). */
  barra.innerHTML = "<strong>Filtros</strong>" +
    filtros.map((filtro) => {
    const datos = filtro.datos || {};
    // Filtro roto (p. ej. afectada inexistente): su aviso se ve
    // en la barra, nunca un «Sin filtrar» en silencio.
    if (datos.aviso) {
      return '<span class="filtro-aviso" role="alert">⚠ ' +
        escapar(filtro.titulo) + ": " + escapar(datos.texto || "") +
        "</span>" + quitar(filtro);
    }
    if (datos.tipo_filtro === "rango") {
      const limites = datos.limites || {};
      if (datos.constante || limites.minimo === limites.maximo) {
        /* Constante presente y explicado, no desaparece. */
        return '<span class="filtro-rango filtro-constante"><strong>' +
          escapar(filtro.titulo) + "</strong> siempre " +
          escapar(Number(limites.minimo).toLocaleString("es-ES")) +
          ": sin rango que filtrar</span>" + quitar(filtro);
      }
      const sel = datos.seleccion || {};
      const sinAplicar = PD.rangoSinAplicar.get(filtro.id) || {};
      const valorDesde = sinAplicar.desde !== undefined
        ? sinAplicar.desde : formatoNumeroEspanol(sel.desde);
      const valorHasta = sinAplicar.hasta !== undefined
        ? sinAplicar.hasta : formatoNumeroEspanol(sel.hasta);
      const errorRango = sinAplicar.error || "";
      const idError = "error-rango-" + filtro.id;
      return '<span class="filtro-rango" role="group" aria-label="Filtro por ' +
        escapar(filtro.titulo) + '" title="En los datos, ' +
        escapar(filtro.titulo.toLowerCase()) + " va de " +
        escapar(formatoNumeroEspanol(limites.minimo)) + " a " +
        escapar(formatoNumeroEspanol(limites.maximo)) +
        '. Puedes poner un solo lado."><strong>' +
        escapar(filtro.titulo) + "</strong>" +
        ' <label><span class="solo-lector">' + escapar(filtro.titulo) +
        ' </span>desde <input type="text" inputmode="decimal" ' +
        'data-filtro-rango-desde="' + escapar(filtro.id) +
        '" aria-label="' + escapar(nombreFiltro(filtro)) + ' desde" value="' +
        escapar(valorDesde) + '"' +
        (errorRango ? ' aria-invalid="true" aria-describedby="' +
          escapar(idError) + '"' : "") + '></label>' +
        ' <label><span class="solo-lector">' + escapar(filtro.titulo) +
        ' </span>hasta <input type="text" inputmode="decimal" ' +
        'data-filtro-rango-hasta="' + escapar(filtro.id) +
        '" aria-label="' + escapar(nombreFiltro(filtro)) + ' hasta" value="' +
        escapar(valorHasta) + '"' +
        (errorRango ? ' aria-invalid="true" aria-describedby="' +
          escapar(idError) + '"' : "") + '></label>' +
        (datos.seleccion || valorDesde || valorHasta
          ? ' <button type="button" class="boton secundario" ' +
            'data-filtro-limpiar="' + escapar(filtro.id) +
            '">Sin filtrar</button>' : "") +
        (errorRango
          ? ' <span class="filtro-rango-error" role="alert" tabindex="-1" id="' +
            escapar(idError) + '">' + escapar(errorRango) + "</span>"
          : "") + "</span>" + quitar(filtro);
    }
    if (datos.tipo_filtro === "categoria") {
      const elegidas = Array.isArray(datos.seleccion)
        ? datos.seleccion.map(String) : [];
      /* Categorías en desplegable flotante: 20 nombres largos no
         empujan Comparar fuera ni crean scroll horizontal. */
      const resumenCategoria = elegidas.length
        ? elegidas.length + (elegidas.length === 1 ? " elegida" : " elegidas")
        : "todas";
      const abierto = PD.filtrosAbiertos.has(filtro.id);
      const idPanel = "panel-categoria-" + filtro.id;
      /* Botón con aria-expanded, no <details>: abre con ratón,
         Enter y Espacio de verdad y no se cierra al recalcular
         tras marcar una categoría. */
      return '<span class="filtro-categoria">' +
        '<button type="button" class="filtro-categoria-boton" ' +
        'data-filtro-categoria-boton="' + escapar(filtro.id) +
        '" aria-label="' + escapar(nombreFiltro(filtro)) + ": " +
        escapar(resumenCategoria) +
        '" aria-expanded="' + (abierto ? "true" : "false") +
        '" aria-haspopup="true" aria-controls="' + escapar(idPanel) + '">' +
        escapar(filtro.titulo) + ": " + resumenCategoria +
        ' <span aria-hidden="true">▾</span></button>' +
        '<span class="filtro-categoria-panel" id="' + escapar(idPanel) +
        '" role="group" aria-label="' + escapar(filtro.titulo) + '"' +
        (abierto ? "" : " hidden") + ">" +
        (datos.opciones || []).map((opcion) =>
          '<label><input type="checkbox" data-filtro-categoria="' +
          escapar(filtro.id) + '" value="' + escapar(String(opcion.valor)) +
          '"' + (elegidas.includes(String(opcion.valor)) ? " checked" : "") +
          "> <span>" + escapar(opcion.etiqueta) + "</span></label>").join("") +
        "</span></span>" + quitar(filtro);
    }
    const listaOpciones = datos.opciones || [];
    const hayTodo = listaOpciones.some((opcion) =>
      String(opcion.valor) === "todo");
    // Sin selección guardada, «Todo» es lo que se enseña: se
    // marca esa opción, sin un «Sin filtrar» que la duplique.
    const seleccionEfectiva = datos.seleccion === null ||
      datos.seleccion === undefined || datos.seleccion === ""
      ? (hayTodo ? "todo" : "") : String(datos.seleccion);
    const caducada = seleccionEfectiva &&
      !listaOpciones.some((opcion) =>
        String(opcion.valor) === seleccionEfectiva);
    const opciones = (caducada
      ? '<option value="' + escapar(seleccionEfectiva) + '" selected>' +
        "El periodo elegido («" + escapar(seleccionEfectiva) +
        "») ya no existe: se enseña todo</option>" : "") +
      listaOpciones.map((opcion) =>
        '<option value="' + escapar(String(opcion.valor)) + '"' +
        (seleccionEfectiva === String(opcion.valor) ? " selected" : "") +
        ">" + escapar(opcion.etiqueta) + "</option>").join("");
    const opcionElegida = listaOpciones.find((opcion) =>
      String(opcion.valor) === seleccionEfectiva);
    const esCaducada = caducada || Boolean(opcionElegida &&
      String(opcionElegida.etiqueta).includes("(caducado)"));
    const avisoFiltro = (datos.avisos || [])[0] || "";
    return "<label>" + escapar(filtro.titulo) +
      ' <select data-filtro-panel="' + escapar(filtro.id) +
      '" aria-label="' + escapar(nombreFiltro(filtro)) + '"' +
      (esCaducada ? ' class="filtro-caducado"' : "") +
      (avisoFiltro ? ' title="' + escapar(avisoFiltro) + '"' : "") + ">" +
      (hayTodo ? "" : '<option value="">Sin filtrar</option>') +
      opciones + "</select></label>" +
      quitar(filtro);
  }).join("") + htmlCruceYComparar(filtros) + avisoPuestosHtml;
  barra.querySelectorAll("[data-filtro-panel]").forEach((selector) =>
    selector.addEventListener("change", () => {
      const filtroActual = definicion().filtros.find(
        (f) => f.id === selector.dataset.filtroPanel);
      const afectadas = afectadasFiltro(filtroActual);
      aplicarInteraccion((def) => {
        const filtro = def.filtros.find((f) => f.id === selector.dataset.filtroPanel);
        if (filtro) filtro.datos.seleccion = selector.value || null;
      }, afectadas, selector.value && selector.value !== "todo" &&
        !((arranqueActual() || {}).perfil || {}).temporal
        ? "Periodo sin efecto: tu salida no trae columna de " +
          "fecha, así que las piezas no se recortan por periodo"
        : "Cambiar periodo");
    }));
  barra.querySelectorAll("[data-filtro-categoria-boton]").forEach((boton) => {
    const alternar = () => {
      const id = boton.dataset.filtroCategoriaBoton;
      if (PD.filtrosAbiertos.has(id)) PD.filtrosAbiertos.delete(id);
      else {
        /* Una sola capa desplegable. */
        cerrarMenus();
        PD.filtrosAbiertos.add(id);
      }
      pintarFiltros();
      /* Panel acotado a la ventana también a 1024. */
      const panelAbierto = barra.querySelector(
        ".filtro-categoria-panel:not([hidden])");
      if (panelAbierto) {
        const caja = panelAbierto.getBoundingClientRect();
        const desborde = caja.right - (window.innerWidth - 8);
        if (desborde > 0) {
          panelAbierto.style.left =
            Math.max(8 - caja.left, -desborde) + "px";
        }
      }
      const nuevo = barra.querySelector(
        '[data-filtro-categoria-boton="' + CSS.escape(id) + '"]');
      if (nuevo) nuevo.focus({ preventScroll: true });
    };
    boton.addEventListener("click", (evento) => {
      /* El clic de teclado (detail 0) ya lo alterna keydown:
         sin esto Enter abría y cerraba en el mismo gesto. */
      if (evento.detail === 0) return;
      alternar();
    });
    boton.addEventListener("keydown", (evento) => {
      if (evento.key === "Enter" || evento.key === " ") {
        evento.preventDefault();
        alternar();
      } else if (evento.key === "Escape" &&
          PD.filtrosAbiertos.has(boton.dataset.filtroCategoriaBoton)) {
        evento.preventDefault();
        alternar();
      }
    });
  });
  if (!barra.dataset.cierreCategoriaEnlazado) {
    barra.dataset.cierreCategoriaEnlazado = "1";
    document.addEventListener("click", (evento) => {
      if (!PD.filtrosAbiertos.size) return;
      if (evento.target.closest(".filtro-categoria")) return;
      PD.filtrosAbiertos.clear();
      if (barra.isConnected) pintarFiltros();
    });
    barra.addEventListener("keydown", (evento) => {
      if (evento.key !== "Escape" || !PD.filtrosAbiertos.size) return;
      if (!evento.target.closest || !evento.target.closest(".filtro-categoria")) return;
      const id = [...PD.filtrosAbiertos][0];
      PD.filtrosAbiertos.clear();
      if (barra.isConnected) {
        pintarFiltros();
        const boton = barra.querySelector(
          '[data-filtro-categoria-boton="' + CSS.escape(id) + '"]');
        if (boton) boton.focus({ preventScroll: true });
      }
    });
  }
  barra.querySelectorAll("[data-filtro-categoria]").forEach((casilla) =>
    casilla.addEventListener("change", () => {
      const marcadas = [...barra.querySelectorAll(
        '[data-filtro-categoria="' + CSS.escape(casilla.dataset.filtroCategoria) +
        '"]:checked')].map((c) => {
          const filtro = definicion().filtros.find(
            (f) => f.id === casilla.dataset.filtroCategoria);
          const opcion = ((filtro && filtro.datos.opciones) || [])
            .find((o) => String(o.valor) === c.value);
          return opcion ? opcion.valor : c.value;
        });
      const filtroCat = definicion().filtros.find(
        (f) => f.id === casilla.dataset.filtroCategoria);
      aplicarInteraccion((def) => {
        const filtro = def.filtros.find(
          (f) => f.id === casilla.dataset.filtroCategoria);
        if (filtro) filtro.datos.seleccion = marcadas.length ? marcadas : null;
      }, afectadasFiltro(filtroCat),
      marcadas.length
        ? "Solo " + (filtroCat ? filtroCat.titulo : "") + ": " +
          marcadas.join(", ")
        : "Todas las categorías");
    }));
  /* Destino del clic al salir del rango: el
     pointerdown llega antes que el «change» que repinta la
     barra y destruye el control pulsado («hasta»); sin
     recordar el destino, el primer clic se perdía y el foco
     caía en BODY. Se guarda su selector y guardarRango enfoca
     el equivalente ya repintado, también si el rango es
     inválido: el error se anuncia y se marca, pero no atrapa
     a la persona en «desde» cuando va a «hasta» a corregirlo. */
  const selectorDestinoBarra = (nodo) => {
    if (!nodo || !nodo.dataset) return null;
    const datos = nodo.dataset;
    const pares = [
      ["filtroRangoDesde", "data-filtro-rango-desde"],
      ["filtroRangoHasta", "data-filtro-rango-hasta"],
      ["filtroPanel", "data-filtro-panel"],
      ["filtroCategoriaBoton", "data-filtro-categoria-boton"],
      ["filtroLimpiar", "data-filtro-limpiar"],
      ["quitarFiltro", "data-quitar-filtro"],
    ];
    for (const [clave, atributo] of pares) {
      if (datos[clave]) {
        return "[" + atributo + "=\"" + CSS.escape(datos[clave]) + "\"]";
      }
    }
    if (datos.filtroCategoria) {
      /* Casillas del panel: el id del filtro no basta, comparten
         dataset; el value distingue cada categoría. */
      return '[data-filtro-categoria="' +
        CSS.escape(datos.filtroCategoria) + '"][value="' +
        CSS.escape(nodo.value) + '"]';
    }
    /* Inventario entero de la barra: faltaban el resumen de comparar —siguiente tras
       «hasta» con el rango vacío, sin «Sin filtrar» en el DOM—,
       su cancelar y los botones del aviso. Sin selector, el
       Tab con preventDefault no enfocaba a nadie y el foco
       quedaba atrapado en «hasta» para siempre; con valor
       tecleado aplicaba y se quedaba, y solo el segundo Tab
       (ya con «Sin filtrar» repintado) avanzaba. */
    if (datos.compararResumen !== undefined) {
      return "[data-comparar-resumen]";
    }
    if (datos.compararModo !== undefined) return "[data-comparar-modo]";
    if (datos.compararObjetivo !== undefined) {
      return "[data-comparar-objetivo]";
    }
    if (datos.compararColumna !== undefined) {
      return "[data-comparar-columna]";
    }
    if (datos.compararElegida !== undefined) {
      return "[data-comparar-elegida]";
    }
    if (datos.compararCategoria !== undefined) {
      return "[data-comparar-categoria]";
    }
    if (datos.compararCancelar !== undefined) {
      return "[data-comparar-cancelar]";
    }
    if (datos.compararAplicar !== undefined) {
      return "[data-comparar-aplicar]";
    }
    if (datos.quitarFiltros !== undefined) {
      return "[data-quitar-filtros]";
    }
    if (datos.entendidoFiltros !== undefined) {
      return "[data-entendido-filtros]";
    }
    if (datos.quitarCruce !== undefined) return "[data-quitar-cruce]";
    return nodo.id ? "#" + CSS.escape(nodo.id) : null;
  };
  if (!barra.dataset.destinoRangoEnlazado) {
    barra.dataset.destinoRangoEnlazado = "1";
    barra.addEventListener("pointerdown", (evento) => {
      let nodo = evento.target.closest(
        "button,input,select,[tabindex]");
      if (!nodo) {
        const etiqueta = evento.target.closest("label");
        nodo = etiqueta
          ? etiqueta.querySelector("input,select,button") : null;
      }
      const selector = selectorDestinoBarra(nodo);
      PD.rangoDestinoFoco = selector
        ? { selector, cuando: Date.now() } : null;
    }, true);
  }
  const enfocarDestinoRango = (selector) => {
    if (!selector) return false;
    const destino = barra.querySelector(selector);
    if (!destino) return false;
    destino.focus({ preventScroll: true });
    return document.activeElement === destino;
  };
  const guardarRango = (idFiltro, destinoFoco, origen, enfocarOrigen) => {
    const desde = barra.querySelector(
      '[data-filtro-rango-desde="' + CSS.escape(idFiltro) + '"]');
    const hasta = barra.querySelector(
      '[data-filtro-rango-hasta="' + CSS.escape(idFiltro) + '"]');
    if (!desde || !hasta) return false;
    const filtroRango = definicion().filtros.find((f) => f.id === idFiltro);
    const titulo = filtroRango ? filtroRango.titulo : "El rango";
    const valorDesde = parseNumeroEspanol(desde.value);
    const valorHasta = parseNumeroEspanol(hasta.value);
    const campoOrigen = () => barra.querySelector(
      origen === "hasta"
        ? '[data-filtro-rango-hasta="' + CSS.escape(idFiltro) + '"]'
        : '[data-filtro-rango-desde="' + CSS.escape(idFiltro) + '"]');
    const enfocar = () => {
      /* Destino elegido manda; sin destino, el campo desde el que
         se confirmó (Enter/Tab). Nunca salta al otro campo ni a
         BODY (de «hasta» saltaba a «desde»). */
      if (enfocarDestinoRango(destinoFoco)) return;
      if (enfocarOrigen) {
        const destino = campoOrigen();
        if (destino) destino.focus({ preventScroll: true });
      }
    };
    const textoSiguePuesto = () => {
      const sel = filtroRango && filtroRango.datos
        ? filtroRango.datos.seleccion : null;
      if (!sel || (sel.desde === null || sel.desde === undefined) &&
          (sel.hasta === null || sel.hasta === undefined)) {
        return "Sigue sin filtrar por " + titulo.toLowerCase() +
          ": las cifras que ves son las de antes de este intento.";
      }
      return "Sigue puesto el filtro anterior: " +
        titulo.toLowerCase() +
        (sel.desde !== null && sel.desde !== undefined
          ? " desde " + formatoNumeroEspanol(sel.desde) : "") +
        (sel.hasta !== null && sel.hasta !== undefined
          ? " hasta " + formatoNumeroEspanol(sel.hasta) : "") +
        "; las cifras que ves son con ese filtro.";
    };
    /* El error se compone una vez y
       vive en una sola región (role=alert asociado a ambos
       campos); «abc» ya se ve al pasar al otro campo, sin
       esperar a salir del grupo ni cambiar cifras en silencio. */
    const mensajeErrorRango = () => {
      if (Number.isNaN(valorDesde)) {
        return titulo + " desde: «" + desde.value +
          "» no es una cifra. Escribe por ejemplo 100 o 100,50. " +
          textoSiguePuesto();
      }
      if (Number.isNaN(valorHasta)) {
        return titulo + " hasta: «" + hasta.value +
          "» no es una cifra. Escribe por ejemplo 200 o 200,50. " +
          textoSiguePuesto();
      }
      if (valorDesde !== null && valorHasta !== null &&
          valorDesde > valorHasta) {
        return titulo + ": «desde» (" +
          formatoNumeroEspanol(valorDesde) +
          ") es mayor que «hasta» (" +
          formatoNumeroEspanol(valorHasta) +
          "). Corrige uno de los dos; no se ha filtrado. " +
          textoSiguePuesto();
      }
      return "";
    };
    /* Moverse entre «desde» y «hasta» es el mismo gesto: no se
       aplica a medias con el otro lado anterior. Lo tecleado se conserva y se aplica al salir del
       grupo o con Enter; el error ya se enseña asociado. */
    const destinoMismoGrupo = destinoFoco &&
      (destinoFoco.includes("data-filtro-rango-desde") ||
       destinoFoco.includes("data-filtro-rango-hasta")) &&
      destinoFoco.includes('"' + idFiltro + '"');
    if (destinoMismoGrupo && !enfocarOrigen) {
      const previo = PD.rangoSinAplicar.get(idFiltro) || {};
      const errorAhora = mensajeErrorRango();
      PD.rangoSinAplicar.set(idFiltro, {
        desde: desde.value, hasta: hasta.value,
        error: errorAhora });
      PD.rangoCambioConsumir = { id: idFiltro, campo: origen,
        cuando: Date.now() };
      if ((previo.error || "") !== errorAhora) pintarFiltros();
      /* Error nuevo al pasar al otro campo («abc» en desde y
         Tab a hasta): el foco va al resumen de error en flujo
no se queda en «hasta» sin
         decir nada. Si el error ya estaba, tabular entre
         campos para corregirlo no roba el foco. */
      if (errorAhora && (previo.error || "") !== errorAhora) {
        const cajaError = barra.querySelector(
          "#error-rango-" + CSS.escape(idFiltro));
        if (cajaError) {
          enfocarVisible(cajaError);
          return true;
        }
      }
      enfocarDestinoRango(destinoFoco);
      return true;
    }
    const fallar = () => {
      /* Inválido explicado y valor conservado; el foco va al
         resumen de error y el anuncio es solo el
         role=alert del propio error, sin duplicarlo en la
         región viva general. */
      PD.rangoSinAplicar.set(idFiltro, {
        desde: desde.value, hasta: hasta.value,
        error: mensajeErrorRango() });
      pintarFiltros();
      const cajaError = barra.querySelector(
        "#error-rango-" + CSS.escape(idFiltro));
      if (cajaError) {
        enfocarVisible(cajaError);
      } else {
        enfocar();
      }
    };
    if (mensajeErrorRango()) {
      fallar();
      return false;
    }
    /* Lo tecleado ya es lo puesto (salir del campo tras Enter, o
       change + focusout del mismo gesto): no se recalcula otra
       vez ni se re-anuncia lo mismo. */
    const selVigente = filtroRango && filtroRango.datos
      ? filtroRango.datos.seleccion : null;
    const vigenteDesde = selVigente ? (selVigente.desde ?? null) : null;
    const vigenteHasta = selVigente ? (selVigente.hasta ?? null) : null;
    const habiaError = Boolean(
      (PD.rangoSinAplicar.get(idFiltro) || {}).error);
    PD.rangoSinAplicar.delete(idFiltro);
    if (valorDesde === vigenteDesde && valorHasta === vigenteHasta) {
      if (habiaError) pintarFiltros();
      enfocar();
      return true;
    }
    if (valorDesde === null && valorHasta === null) {
      aplicarInteraccion((def) => {
        const filtro = def.filtros.find((f) => f.id === idFiltro);
        if (filtro) filtro.datos.seleccion = null;
      }, afectadasFiltro(filtroRango),
      "Sin filtrar por " + titulo.toLowerCase());
      enfocar();
      return true;
    }
    aplicarInteraccion((def) => {
      const filtro = def.filtros.find((f) => f.id === idFiltro);
      if (filtro) filtro.datos.seleccion = {
        desde: valorDesde, hasta: valorHasta };
    }, afectadasFiltro(filtroRango),
    titulo + " " +
      (valorDesde !== null ? "desde " + formatoNumeroEspanol(valorDesde) : "") +
      (valorDesde !== null && valorHasta !== null ? " " : "") +
      (valorHasta !== null ? "hasta " + formatoNumeroEspanol(valorHasta) : ""));
    enfocar();
    return true;
  };
  barra.querySelectorAll("[data-filtro-rango-desde],[data-filtro-rango-hasta]")
    .forEach((entrada) => {
      entrada.addEventListener("input", () => {
        /* Lo tecleado sin aplicar sobrevive a cualquier repintado. */
        const id = entrada.dataset.filtroRangoDesde ||
          entrada.dataset.filtroRangoHasta;
        const previo = PD.rangoSinAplicar.get(id) || {};
        if (entrada.dataset.filtroRangoDesde) previo.desde = entrada.value;
        else previo.hasta = entrada.value;
        const otro = barra.querySelector(
          entrada.dataset.filtroRangoDesde
            ? '[data-filtro-rango-hasta="' + CSS.escape(id) + '"]'
            : '[data-filtro-rango-desde="' + CSS.escape(id) + '"]');
        if (otro) {
          if (entrada.dataset.filtroRangoDesde) previo.hasta = otro.value;
          else previo.desde = otro.value;
        }
        PD.rangoSinAplicar.set(id, previo);
      });
      entrada.addEventListener("change", () => {
        const consumir = PD.rangoCambioConsumir;
        if (consumir && consumir.id ===
              (entrada.dataset.filtroRangoDesde ||
               entrada.dataset.filtroRangoHasta) &&
            consumir.campo ===
              (entrada.dataset.filtroRangoDesde ? "desde" : "hasta") &&
            Date.now() - consumir.cuando < 1000) {
          PD.rangoCambioConsumir = null;
          return;
        }
        const destino = PD.rangoDestinoFoco;
        PD.rangoDestinoFoco = null;
        guardarRango(entrada.dataset.filtroRangoDesde ||
          entrada.dataset.filtroRangoHasta,
        destino && Date.now() - destino.cuando < 1000
          ? destino.selector : null,
        entrada.dataset.filtroRangoDesde ? "desde" : "hasta", false);
      });
      entrada.addEventListener("focusout", () => {
        /* Salir del grupo aplica el gesto entero aunque el segundo
           campo no haya cambiado (sin change que lo dispare); ir
           al otro campo o a «Sin filtrar» no aplica a medias. Se
           decide un tick después con el foco real: al enfocar el
           destino desde el change, el navegador dispara un
           focusout sin relatedTarget que aplicaba a medias. */
        const id = entrada.dataset.filtroRangoDesde ||
          entrada.dataset.filtroRangoHasta;
        const origen = entrada.dataset.filtroRangoDesde
          ? "desde" : "hasta";
        setTimeout(() => {
          const activo = document.activeElement;
          const campo = barra.querySelector(
            '[data-filtro-rango-desde="' + CSS.escape(id) + '"]');
          const grupo = campo ? campo.closest(".filtro-rango") : null;
          if (activo && grupo && grupo.contains(activo)) return;
          if (activo && activo.dataset &&
              activo.dataset.filtroLimpiar) return;
          if (!PD.rangoSinAplicar.has(id)) return;
          guardarRango(id, selectorDestinoBarra(activo), origen, false);
        }, 0);
      });
      entrada.addEventListener("keydown", (evento) => {
        const id = entrada.dataset.filtroRangoDesde ||
          entrada.dataset.filtroRangoHasta;
        if (evento.key === "Enter") {
          evento.preventDefault();
          guardarRango(id, null,
            entrada.dataset.filtroRangoDesde ? "desde" : "hasta", true);
        } else if (evento.key === "Tab") {
          /* Salir con Tab: el «change» repintaría la barra
             antes de que el navegador mueva el foco y el
             destino desaparecería (foco en BODY). Se calcula
             el destino antes de guardar y guardarRango enfoca
             su equivalente ya repintado; con rango invertido
             Tab desde «desde» llega a «hasta» para corregirlo
             en vez de quedar atrapado en el error. */
          evento.preventDefault();
          const selectorEnfocables =
            "button:not([disabled]), input:not([disabled]), " +
            "select:not([disabled]), [tabindex]:not([tabindex='-1'])";
          const enfocables = [...barra.querySelectorAll(
            selectorEnfocables)]
            .filter((nodo) => !nodo.hidden &&
              !nodo.closest("[hidden]") && nodo.offsetParent !== null);
          let destino = enfocables[
            enfocables.indexOf(entrada) + (evento.shiftKey ? -1 : 1)];
          if (!destino) {
            /* Rango último/primer control de la barra (sin
               comparar tras él): el Tab sigue fuera de la barra
               —guía, piezas— como haría el navegador; sin esto
               el preventDefault lo atrapaba igual. Sin tabindex positivos en la app,
               el orden del documento es el orden Tab; la guía
               flotante es fija (offsetParent nulo), así que la
               visibilidad se mide con checkVisibility. */
            const delDocumento = [...document.querySelectorAll(
              selectorEnfocables + ", a[href]")]
              .filter((nodo) => !nodo.hidden &&
                !nodo.closest("[hidden]") &&
                (nodo.checkVisibility
                  ? nodo.checkVisibility({ checkOpacity: true,
                      checkVisibilityCSS: true })
                  : nodo.offsetParent !== null));
            destino = delDocumento[
              delDocumento.indexOf(entrada) +
              (evento.shiftKey ? -1 : 1)];
          }
          /* Tab al otro campo del grupo tampoco aplica a medias:
             destinoMismoGrupo lo difiere; Tab fuera aplica el
             gesto entero y el foco va al destino calculado. */
          guardarRango(id, selectorDestinoBarra(destino || entrada),
            entrada.dataset.filtroRangoDesde ? "desde" : "hasta",
            !destino);
          /* Red de seguridad: si guardarRango no movió el foco
             (destino fuera de la barra, sin selector, o control
             nuevo sin inventariar) y el destino sigue en el DOM,
             se enfoca tal cual. Tab avanza siempre; si el
             repintado ya enfocó su equivalente, el destino
             original no está conectado y esto no toca nada. */
          const activo = document.activeElement;
          const claveOrigen = entrada.dataset.filtroRangoDesde
            ? "filtroRangoDesde" : "filtroRangoHasta";
          /* Sigue en el campo si es el nodo original o su
             equivalente repintado (aplicar/inválido repintan la
             barra y restaurarFoco devuelve el foco al campo). */
          const sigueEnCampo = !activo || activo === document.body ||
            activo === entrada ||
            (activo.dataset && activo.dataset[claveOrigen] === id);
          if (destino && destino.isConnected &&
              activo !== destino && sigueEnCampo) {
            destino.focus({ preventScroll: true });
          }
        }
      });
    });
  barra.querySelectorAll("[data-filtro-limpiar]").forEach((boton) =>
    /* Enter, Espacio y ratón activan igual, una sola vez, como
       quitar chip/Entendido/Aplicar: con solo «click», Enter no
       hacía nada. */
    enlazarActivacion(boton, () => {
      PD.rangoSinAplicar.delete(boton.dataset.filtroLimpiar);
      const filtroLimpiar = definicion().filtros.find(
        (f) => f.id === boton.dataset.filtroLimpiar);
      aplicarInteraccion((def) => {
        const filtro = def.filtros.find(
          (f) => f.id === boton.dataset.filtroLimpiar);
        if (filtro) filtro.datos.seleccion = null;
      }, afectadasFiltro(filtroLimpiar),
      "Sin filtrar por " +
        (filtroLimpiar ? filtroLimpiar.titulo.toLowerCase() : "rango"));
      /* El botón desaparece al repintar: el foco va al «desde»
         del mismo grupo, nunca a BODY. */
      const desde = barra.querySelector(
        '[data-filtro-rango-desde="' +
        CSS.escape(boton.dataset.filtroLimpiar) + '"]');
      if (desde) desde.focus({ preventScroll: true });
    }));
  const quitarCruce = barra.querySelector("[data-quitar-cruce]");
  if (quitarCruce) {
    const quitarCruceAccion = () => {
    const cruceAntes = interaccionActual().cruce;
    const promesa = aplicarInteraccion((def) => {
      if (def.arranque && def.arranque.interaccion) {
        delete def.arranque.interaccion.cruce;
      }
    }, afectadasArranque(null), motivoQuitarCruce());
    /* El chip desaparece con su botón: el foco vuelve al
       control que cruzó (antes caía
       al primer filtro, Periodo), visible y nunca a BODY.
       El recálculo repinta la pieza después: asentado, si el
       foco quedó en BODY o en el nodo sustituido, va al
       equivalente nuevo sin robarlo si ya se movió. */
    const respaldo = barra.querySelector("[data-filtro-panel]") ||
      barra.querySelector("[data-filtro-categoria-boton]") ||
      barra.querySelector("button,input,select");
    const destino = destinoChipCruce(cruceAntes) || respaldo;
    if (destino) enfocarVisible(destino);
    if (promesa && promesa.then) promesa.then(() => {
      if (document.activeElement !== document.body &&
          document.activeElement !== destino) return;
      const asentado = destinoChipCruce(cruceAntes);
      if (asentado && asentado !== document.activeElement) {
        enfocarVisible(asentado);
      } else if (!asentado &&
          document.activeElement === document.body && respaldo &&
          respaldo.isConnected) {
        enfocarVisible(respaldo);
      }
      PD.cruceOrigen = null;
    });
    };
    /* Enter/Espacio de verdad, sin depender del clic sintético
       (Enter sobre la × no quitaba el chip). */
    enlazarActivacion(quitarCruce, quitarCruceAccion);
  }
  /* Ventana flotante de comparar (opción elegida): abrir pone el foco
     dentro; Escape, Cancelar y clic fuera cierran sin aplicar a
     medias y devuelven el foco al botón-resumen. */
  const cerrarVentanaComparar = () => {
    if (!PD.compararAbierta) return;
    PD.compararAbierta = false;
    PD.compararModoPendiente = null;
    PD.objetivoSinAplicar = undefined;
    PD.categoriaSinAplicar = undefined;
    PD.columnaSinAplicar = undefined;
    PD.elegidaSinAplicar = undefined;
    PD.compararErrorObjetivo = "";
    pintarFiltros();
    const resumen = barra.querySelector("[data-comparar-resumen]");
    if (resumen) resumen.focus({ preventScroll: true });
  };
  PD.cerrarComparar = cerrarVentanaComparar;
  if (!barra.dataset.compararVentanaEnlazada) {
    barra.dataset.compararVentanaEnlazada = "1";
    document.addEventListener("click", (evento) => {
      if (!PD.compararAbierta) return;
      if (evento.target.closest &&
          evento.target.closest(".comparar-dashboard")) return;
      if (PD.cerrarComparar) PD.cerrarComparar();
    });
  }
  const botonResumenComparar =
    barra.querySelector("[data-comparar-resumen]");
  if (botonResumenComparar) {
    enlazarActivacion(botonResumenComparar, () => {
      if (PD.compararAbierta) {
        cerrarVentanaComparar();
        return;
      }
      PD.compararAbierta = true;
      pintarFiltros();
      const primero = barra.querySelector("[data-comparar-modo]");
      if (primero) primero.focus({ preventScroll: true });
    });
  }
  const ventanaComparar = barra.querySelector("[data-comparar-ventana]");
  if (ventanaComparar && PD.compararAbierta) {
    ventanaComparar.addEventListener("keydown", (evento) => {
      if (evento.key === "Escape") {
        evento.preventDefault();
        evento.stopPropagation();
        cerrarVentanaComparar();
        return;
      }
      if (evento.key !== "Tab") return;
      /* Foco atrapado en la ventana mientras se edita. */
      const enfocables = [...ventanaComparar.querySelectorAll(
        "button:not([disabled]), input:not([disabled]), " +
        "select:not([disabled])")]
        .filter((nodo) => nodo.offsetParent !== null);
      if (!enfocables.length) return;
      const indice = enfocables.indexOf(document.activeElement);
      const destino = enfocables[
        (indice + (evento.shiftKey ? -1 : 1) + enfocables.length) %
        enfocables.length];
      evento.preventDefault();
      destino.focus({ preventScroll: true });
    });
    const cancelarComparar =
      ventanaComparar.querySelector("[data-comparar-cancelar]");
    if (cancelarComparar) {
      enlazarActivacion(cancelarComparar, cerrarVentanaComparar);
    }
  }
  const modoComparar = barra.querySelector("[data-comparar-modo]");
  if (modoComparar) modoComparar.addEventListener("change", () => {
    /* Cambiar el modo enseña su campo (objetivo o categoría) sin
       recalcular ni guardar todavía: se aplica con su botón. */
    PD.compararModoPendiente = modoComparar.value;
    PD.compararErrorObjetivo = "";
    pintarFiltros();
    const entradaObjetivo = barra.querySelector("[data-comparar-objetivo]");
    const selectorColumna =
      barra.querySelector("[data-comparar-columna]");
    if (entradaObjetivo) entradaObjetivo.focus();
    else if (selectorColumna) selectorColumna.focus();
  });
  const entradaObjetivo = barra.querySelector("[data-comparar-objetivo]");
  if (entradaObjetivo) entradaObjetivo.addEventListener("input", () => {
    /* Lo tecleado sin aplicar no se pierde al repintar. */
    PD.objetivoSinAplicar = entradaObjetivo.value;
    if (PD.compararErrorObjetivo) {
      PD.compararErrorObjetivo = "";
      entradaObjetivo.removeAttribute("aria-invalid");
      entradaObjetivo.removeAttribute("aria-describedby");
      const error = barra.querySelector("#error-comparar-objetivo");
      if (error) error.remove();
    }
  });
  const selectorCategoriaComparar =
    barra.querySelector("[data-comparar-categoria]");
  if (selectorCategoriaComparar) {
    selectorCategoriaComparar.addEventListener("change", () => {
      PD.compararModoPendiente = "categoria";
      PD.categoriaSinAplicar = selectorCategoriaComparar.value;
      pintarFiltros();
      const nuevo = barra.querySelector("[data-comparar-categoria]");
      if (nuevo) nuevo.focus({ preventScroll: true });
    });
  }
  /* Columna y cifra de otra categoría: cambiar de
     columna reinicia valor y cifra a los de esa columna, sin
     aplicar ni guardar hasta Aplicar; Cancelar/Escape lo
     descarta todo como el resto de la ventana. */
  const selectorColumnaComparar =
    barra.querySelector("[data-comparar-columna]");
  if (selectorColumnaComparar) {
    selectorColumnaComparar.addEventListener("change", () => {
      PD.compararModoPendiente = "categoria";
      PD.columnaSinAplicar = selectorColumnaComparar.value;
      PD.categoriaSinAplicar = undefined;
      PD.elegidaSinAplicar = undefined;
      pintarFiltros();
      const nuevo = barra.querySelector("[data-comparar-columna]");
      if (nuevo) nuevo.focus({ preventScroll: true });
    });
  }
  const selectorElegidaComparar =
    barra.querySelector("[data-comparar-elegida]");
  if (selectorElegidaComparar) {
    selectorElegidaComparar.addEventListener("change", () => {
      PD.compararModoPendiente = "categoria";
      PD.elegidaSinAplicar = selectorElegidaComparar.value;
      pintarFiltros();
      const nuevo = barra.querySelector("[data-comparar-elegida]");
      if (nuevo) nuevo.focus({ preventScroll: true });
    });
  }
  const aplicarComparar = barra.querySelector("[data-comparar-aplicar]");
  if (aplicarComparar) enlazarActivacion(aplicarComparar, () => {
    const modo = modoComparar ? modoComparar.value : "periodo";
    const indicadores = piezas()
      .filter((pieza) => pieza.tipo === "indicador" &&
        pieza.opciones && pieza.opciones.arranque &&
        pieza.opciones.arranque.rol &&
        (modo !== "objetivo" ||
          pieza.opciones.arranque.rol === "indicador_medida"))
      .map((pieza) => pieza.id);
    let comparacion = null;
    /* Con «Todo (sin comparación)» puesto
       no se anuncia una comparación que no ocurre. */
    const filtroPeriodoActual = (definicion().filtros || []).find((f) =>
      f.opciones && f.opciones.arranque &&
      f.opciones.arranque.rol === "filtro_periodo");
    const seleccionPeriodoActual = filtroPeriodoActual &&
      filtroPeriodoActual.datos
      ? filtroPeriodoActual.datos.seleccion : null;
    let motivo = !filtroPeriodoActual ||
        !seleccionPeriodoActual || seleccionPeriodoActual === "todo"
      ? "Sin comparación: miras todo el periodo"
      : "Comparando contra el periodo anterior";
    if (modo === "objetivo") {
      const entrada = barra.querySelector("[data-comparar-objetivo]");
      const textoObjetivo = entrada ? entrada.value.trim() : "";
      /* Vacío no es cero: Number("") === 0 aplicaba objetivo 0. */
      const objetivo = textoObjetivo === "" ? NaN
        : parseNumeroEspanol(textoObjetivo);
      if (!Number.isFinite(objetivo)) {
        /* En llano dentro de la ventana además del anuncio
no aplica, no
           cierra y lo escrito se queda en el campo. */
        PD.objetivoSinAplicar = entrada ? entrada.value : "";
        PD.compararErrorObjetivo = textoObjetivo === ""
          ? "Pon la cifra del objetivo para comparar contra " +
            "él: el campo está vacío."
          : "«" + textoObjetivo + "» no es una cifra: pon el " +
            "objetivo en números, por ejemplo 700.";
        anunciar(PD.compararErrorObjetivo);
        pintarFiltros();
        const nueva = barra.querySelector(
          "[data-comparar-objetivo]");
        if (nueva) { nueva.focus(); nueva.select(); }
        return;
      }
      if (!indicadores.length) {
        anunciar(textoComparacionObjetivo() +
          " Añade el indicador de la medida o compara contra " +
          "el periodo anterior.");
        return;
      }
      comparacion = { modo: "objetivo", objetivo };
      PD.objetivoSinAplicar = String(objetivo);
      motivo = "Comparando contra el objetivo " +
        objetivo.toLocaleString("es-ES") + ". " +
        textoComparacionObjetivo();
    } else if (modo === "categoria") {
      const selectorColumna =
        barra.querySelector("[data-comparar-columna]");
      const selector = barra.querySelector("[data-comparar-categoria]");
      if (!selectorColumna || !selector) {
        anunciar("No hay una categoría con la que comparar en este panel.");
        return;
      }
      /* Elegida guardada solo si la cifra se tocó en la
         ventana o ya venía guardada en esta columna: sin
         tocarla manda filtro/cruce como siempre. "" es resto
         elegido a propósito y también gana al filtro. */
      const aplicadaComp = interaccionActual().comparacion || {};
      const elegidaGuardar = PD.elegidaSinAplicar !== undefined
        ? PD.elegidaSinAplicar
        : aplicadaComp.modo === "categoria" &&
            aplicadaComp.columna === selectorColumna.value &&
            aplicadaComp.elegida !== undefined &&
            aplicadaComp.elegida !== null
          ? String(aplicadaComp.elegida)
          : undefined;
      comparacion = {
        modo: "categoria",
        columna: selectorColumna.value,
        valor: selector.value,
        ...(elegidaGuardar !== undefined
          ? { elegida: elegidaGuardar } : {}),
      };
      motivo = textoComparacionCategoria(
        definicion().filtros || [], selectorColumna.value,
        selector.value, elegidaGuardar);
    }
    PD.compararModoPendiente = null;
    PD.categoriaSinAplicar = undefined;
    PD.columnaSinAplicar = undefined;
    PD.elegidaSinAplicar = undefined;
    PD.compararErrorObjetivo = "";
    /* Aplicar con Enter no pasa por el clic de documento que
       cierra el desplegable de categoría: sin esto quedaba
       abierto tapando la primera pieza. */
    PD.filtrosAbiertos.clear();
    /* «otra categoría» también recorta el
       detalle y la procedencia del resto de piezas; recalcular
       solo indicadores dejaba el detalle en 22 filas/2.894 €
       frente al indicador de 20/3.713 € hasta recargar. */
    const afectadas = piezas()
      .filter((pieza) => pieza.opciones && pieza.opciones.arranque &&
        pieza.opciones.arranque.rol)
      .map((pieza) => pieza.id);
    PD.compararAbierta = false;
    aplicarInteraccion((def) => {
      def.arranque = def.arranque || {};
      def.arranque.interaccion = def.arranque.interaccion || {};
      if (comparacion) def.arranque.interaccion.comparacion = comparacion;
      else delete def.arranque.interaccion.comparacion;
    }, afectadas.length ? afectadas : indicadores, motivo);
    const resumen = barra.querySelector("[data-comparar-resumen]");
    if (resumen) resumen.focus({ preventScroll: true });
  });
  barra.querySelectorAll("[data-quitar-filtro]").forEach((boton) =>
    boton.addEventListener("click", () => {
      cambiar((def) => {
        const quitado = def.filtros.find(
          (f) => f.id === boton.dataset.quitarFiltro);
        const receta = quitado && quitado.opciones &&
          quitado.opciones.arranque;
        if (receta && receta.rol === "filtro_categoria" &&
            !receta.salida_id && receta.columna) {
          /* El filtro nacido de lo enviado que se quita no
             resucita al reabrir el panel. */
          def.arranque = def.arranque || {
            salida_id: null, primera_visita_hecha: true,
            descartadas: [] };
          def.arranque.descartadas =
            def.arranque.descartadas || [];
          const marca = "filtro-enviado:" + receta.columna;
          if (!def.arranque.descartadas.includes(marca)) {
            def.arranque.descartadas.push(marca);
          }
        }
        def.filtros = def.filtros.filter((f) => f.id !== boton.dataset.quitarFiltro);
      }, "Quitar filtro");
    }));
  /* El foco de los filtros nunca queda fuera de pantalla ni se
     pierde al repintar. */
  if (claveFoco) {
    const destino = claveFoco === "objetivo"
      ? barra.querySelector("[data-comparar-objetivo]")
      : claveFoco === "periodo"
        ? barra.querySelector("[data-filtro-panel]")
        : barra.querySelector("[data-comparar-modo]");
    if (destino) {
      if (claveFoco === "objetivo" && valorFoco !== null &&
          destino.value !== valorFoco) destino.value = valorFoco;
      destino.focus({ preventScroll: true });
      destino.scrollIntoView({ block: "nearest", inline: "nearest" });
    }
  }
  const botonQuitarFiltros = barra.querySelector("[data-quitar-filtros]");
  if (botonQuitarFiltros) enlazarActivacion(botonQuitarFiltros, () => {
    /* Buscador y orden del detalle también se quitan, antes de
       recalcular para que la tabla nazca ya sin ellos. */
    for (const estadoDetalle of PD.detalleEstado.values()) {
      estadoDetalle.buscado = "";
      estadoDetalle.orden = null;
      estadoDetalle.coincidencias = undefined;
      estadoDetalle.totalesBusqueda = undefined;
    }
    aplicarInteraccion((def) => {
      for (const filtro of def.filtros || []) {
        const datos = filtro.datos || {};
        if (datos.tipo_filtro === "periodo") {
          const inicial = datos.seleccion_inicial || "ultimo";
          datos.seleccion = (datos.opciones || []).some((o) =>
            String(o.valor) === String(inicial)) ? inicial : null;
        } else {
          datos.seleccion = null;
        }
      }
      if (def.arranque && def.arranque.interaccion) {
        delete def.arranque.interaccion.cruce;
        delete def.arranque.interaccion.comparacion;
      }
    }, afectadasFiltro(null), "Filtros quitados: todo el dashboard");
    const periodo = barra.querySelector("[data-filtro-panel]");
    if (periodo) periodo.focus({ preventScroll: true });
  });
  const botonEntendido = barra.querySelector("[data-entendido-filtros]");
  /* Enter y Espacio cierran de verdad, no solo el clic
     sintético del navegador («Entendido» enfocado + Enter no cerraba el aviso). */
  if (botonEntendido) enlazarActivacion(botonEntendido, () => {
    PD.avisoFiltrosVisto = clavePuestos;
    PD.avisoFiltrosAnunciado = clavePuestos;
    pintarFiltros();
    const periodo = barra.querySelector("[data-filtro-panel]");
    if (periodo) periodo.focus({ preventScroll: true });
  });
  /* Objetivo y rangos seleccionan su contenido al enfocar: el
     valor persistido no se concatena con lo tecleado. */
  barra.querySelectorAll(
    "[data-comparar-objetivo],[data-filtro-rango-desde]," +
    "[data-filtro-rango-hasta]").forEach((entrada) =>
    entrada.addEventListener("focus", () => entrada.select()));
  restaurarFoco(barra, focoCapturado);
  /* Al envolver a dos filas (objetivo, aviso de persistencia)
     el lienzo baja: la celda se recalcula y el panel sigue
     en una pantalla en vez de crecer por abajo (Extra). */
  const altoBarra = barra.getBoundingClientRect().height;
  if (PD.filtrosAltoPrevio !== undefined &&
      Math.abs(altoBarra - PD.filtrosAltoPrevio) >= 4) {
    requestAnimationFrame(() =>
      ajustarCeldaLienzo($("dashboard-lienzo")));
  }
  PD.filtrosAltoPrevio = altoBarra;
}
