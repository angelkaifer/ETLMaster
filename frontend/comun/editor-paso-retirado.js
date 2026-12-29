"use strict";
/* Un paso retirado ya no está en el menú: si el servidor no trae su
   definición, se edita desde los parámetros guardados, sin perder
   ninguno, y la previa se pide igual con su acción. */
function accionRetiradaDe(nodo) {
  const parametros = Object.entries(nodo.parametros || {}).map(([clave, valor]) => {
    let tipo = "texto";
    if (typeof valor === "boolean") tipo = "si_no";
    else if (typeof valor === "number") tipo = "numero";
    else if (Array.isArray(valor) && valor.length &&
        typeof valor[0] === "object" && valor[0] !== null) {
      if ("regla" in valor[0]) tipo = "reglas_calidad";
      else if ("resultado" in valor[0]) tipo = "reglas";
      else if ("operador" in valor[0]) tipo = "condiciones";
      else if ("principal" in valor[0]) tipo = "claves";
      else if ("direccion" in valor[0]) tipo = "orden";
      else tipo = "conservado";
    } else if (Array.isArray(valor)) tipo = "columnas";
    else if (valor && typeof valor === "object") tipo = "conservado";
    const etiqueta = clave.replace(/_/g, " ");
    return { clave, tipo,
      etiqueta: etiqueta.charAt(0).toUpperCase() + etiqueta.slice(1) };
  });
  return {
    id: nodo.accion,
    nombre: nodo.accion_nombre || nodo.nombre,
    descripcion: nodo.descripcion ||
      "Este paso ya no está en el menú, pero sigue funcionando tal cual.",
    ejemplo: nodo.ejemplo || "",
    num_entradas: Math.max(1, entradasConectadas(nodo).length),
    parametros,
  };
}
const accionDeNodo = (nodo) =>
  nodo.tipo !== "accion" && nodo.tipo !== "repetir" ? null
  : (accionDe(nodo.accion) || accionRetiradaDe(nodo));

async function abrirEditor(nodo) {
  /* Doble clic real = clic en seleccionado + dblclick: dos
     aperturas seguidas. Solo la última pinta; la anterior, al
     volver de pedir columnas, no debe repintar encima y destruir
     nombre/frase/quitar ya movidos a Revisar. */
  const tokenEditor = (estado.editorToken || 0) + 1;
  estado.editorToken = tokenEditor;
  estado.nodoEditando = nodo;
  estado.focoAlCerrar = nodo;
  /* Borrador: nada se aplica hasta Guardar; Cancelar no toca el nodo. */
  estado.borradorNodo = JSON.parse(JSON.stringify(nodo));
  const accion = accionDeNodo(nodo);
  estado.accionEditando = accion;
  $("dialogo-nodo-titulo").textContent = nodo.tipo === "salida"
    ? "Salida" : accion.nombre;
  /* Ayuda breve siempre bajo el nombre genérico; la completa
     al pedirla, en capa encima. */
  $("dialogo-nodo-disco").textContent = accion
    ? (accion.icono || "Σ") : "⇥";
  $("dialogo-nodo-ayuda-breve").innerHTML = accion
    ? escapar(descripcionCortaPieza(accion)) +
      '<span class="sufijo-ayuda-breve"> Ayuda breve siempre ' +
      "aquí; la completa, al pedirla.</span>"
    : "Ponle nombre a la salida; si no la renombras, se presenta " +
      "con el nombre de su origen.";
  $("nodo-descripcion-boton").hidden = !accion;
  $("dialogo-nodo-descripcion").hidden = true;
  $("dialogo-nodo-descripcion").textContent = accion
    ? (accion.descripcion || "") +
      (accion.ejemplo ? " Ejemplo: " + accion.ejemplo : "")
    : "Si no la renombras, la salida se presenta con el nombre de su origen sin extensión; si le pones nombre, ese manda en todas partes.";
  /* El ejemplo pedidos+clientes se ve al abrir «Unir dos tablas», sin
     pasar por el ⓘ; en el resto, fuera. */
  $("dialogo-nodo-ejemplo-union").hidden =
    !(accion && accion.id === "unir_tablas");
  const avisoRetirado = $("dialogo-nodo-retirado");
  avisoRetirado.hidden = !nodo.retirada;
  avisoRetirado.textContent = nodo.retirada
    ? "Paso retirado: ya no está en el menú, pero sigue funcionando " +
      "tal cual. Puedes editarlo y guardarlo, o sustituirlo por un " +
      "paso actual cuando quieras."
    : "";
  $("nodo-nombre-etiqueta").textContent = nodo.tipo === "salida"
    ? "Nombre de la salida"
    : nodo.tipo === "repetir" ? "Nombre de la caja" : "Nombre del paso";
  $("nodo-nombre").value = nodo.nombre;
  const ayudaNombre = $("nodo-nombre-ayuda");
  if (nodo.tipo === "salida" && !nodo.nombre_propio) {
    ayudaNombre.hidden = false;
    ayudaNombre.textContent = "Si lo dejas como «" + nodo.nombre +
      "», la salida se presenta con el nombre de su origen" +
      (nodo.nombre_visible && nodo.nombre_visible !== nodo.nombre
        ? ": «" + nodo.nombre_visible + "»." : ".");
  } else ayudaNombre.hidden = true;
  $("nodo-previa").hidden = nodo.tipo !== "accion";
  $("nodo-guardar").textContent = nodo.tipo === "salida"
    ? "Guardar" : "Aplicar paso";
  $("solo-completo-editor").hidden = nodo.tipo === "salida";
  limpiarErroresDialogo();
  mensaje("mensaje-nodo", "", "exito");
  rescatarCamposEditor();
  $("pasos-editor").innerHTML = "";
  $("resumen-error-editor").hidden = true;
  $("nodo-parametros").innerHTML =
    '<p class="suave">Mirando las columnas que llegan…</p>';
  if (!$("dialogo-nodo").open) $("dialogo-nodo").showModal();
  estado.columnasEntrada = nodo.tipo === "accion" || nodo.tipo === "repetir"
    ? await columnasDeEntrada(nodo) : { 0: null, 1: null };
  if (tokenEditor !== estado.editorToken ||
      estado.nodoEditando !== nodo || !$("dialogo-nodo").open) return;
  pintarColumnasEntranEditor();
  pintarParametros(estado.borradorNodo, accion);
  montarPasosEditor(estado.borradorNodo, accion);
  estado.fotoFormularioNodo = fotoFormularioNodo();
  /* Foco inicial en el paso que toca completar (o el primero). */
  mostrarPasoEditor(estado.pasoEditorActual, true);
  if (nodo.tipo === "accion") pedirPreviaImpacto();
}
/* columnas que le entran con tipo en llano, bloque
   propio de la hoja modal en estrecho (oculto en PC, donde ya
   se ven en su selector). */
function pintarColumnasEntranEditor() {
  const zona = $("columnas-entran-editor");
  if (!zona) return;
  /* Todas las entradas conectadas, cada una separada y con su
     tabla nombrada: en Apilar con tres o más tablas las demás
     también salen, no solo la principal y la segunda. */
  const puertos = Object.keys(estado.columnasEntrada || {})
    .map(Number).sort((a, b) => a - b)
    .map((puerto) => [puerto,
      (estado.columnasEntrada[puerto] || []).filter(Boolean)])
    .filter(([, columnas]) => columnas.length);
  if (!puertos.length) { zona.hidden = true; zona.innerHTML = ""; return; }
  zona.hidden = false;
  zona.innerHTML = "<h3>Columnas que le entran</h3>" +
    puertos.map(([puerto, columnas]) =>
      (puertos.length > 1
        ? "<p><strong>" + escapar(etiquetaTablaEntradaEditor(puerto)) +
          "</strong></p>" : "") +
      "<ul>" + columnas.map((columna) =>
        "<li><strong>" + escapar(columna.nombre) + "</strong>" +
        (columna.tipo ? " · " + escapar(nombreTipo(columna.tipo))
          : "") + "</li>").join("") + "</ul>"
    ).join("");
}
function opcionesColumna(columnas, valorActual, incluirTodas, tipos,
    etiquetaVacia) {
  let html = '<option value="">' +
    escapar(etiquetaVacia || "Elige una columna…") + "</option>";
  if (incluirTodas) {
    html += '<option value="todas"' + (valorActual === "todas" ? " selected" : "") +
      ">Todas las columnas</option>";
  }
  for (const columna of columnas || []) {
    if (tipos && tipos.length && !tipos.includes(columna.tipo) &&
      columna.nombre !== valorActual) continue;
    html += '<option value="' + escapar(columna.nombre) + '"' +
      (columna.nombre === valorActual ? " selected" : "") + ">" +
      escapar(columna.nombre) + " (" + escapar(nombreTipo(columna.tipo)) + ")</option>";
  }
  if (valorActual && valorActual !== "todas" &&
    !(columnas || []).some((c) => c.nombre === valorActual)) {
    html += '<option value="' + escapar(valorActual) + '" selected>' +
      escapar(valorActual) + " (guardada)</option>";
  }
  return html;
}
/* Configurar la caja: columna, cada tabla repartida o compartida y a
   qué paso de dentro llega, y de qué paso sale el resultado juntado. */
function pintarEditorCaja(nodo) {
  const zona = $("nodo-parametros");
  const parametros = nodo.parametros || {};
  const hijos = hijosDe(nodo);
  const externas = estado.flujo.conexiones
    .filter((c) => c.destino_id === nodo.id && !esPuertoCaja(c))
    .sort((a, b) => a.puerto - b.puerto);
  const declaradas = Array.isArray(parametros.entradas) ? parametros.entradas : [];
  const puertoActual = (puertoExterno) => {
    const conexion = estado.flujo.conexiones.find((c) =>
      c.origen_id === nodo.id && c.salida === "entrada_" + puertoExterno);
    return conexion || null;
  };
  const salidaActual = estado.flujo.conexiones.find((c) =>
    c.destino_id === nodo.id && c.salida === "salida_caja");
  let html = '<div class="campo" data-param-campo="columna">' +
    '<span class="etiqueta-campo">Repetir por cada valor de…</span>' +
    (estado.columnasEntrada[0]
      ? selectorColumnaUnicaHtml("param-columna",
          estado.columnasEntrada[0], parametros.columna || "", {
            papel: "Repetir por",
            etiqueta: "Repetir por cada valor de",
            atributos: 'data-param="columna" data-tipo="columna"',
          })
      : '<p class="ayuda">Conecta una tabla a la caja para elegir ' +
        "la columna de la lista.</p>" +
        '<select id="param-columna" class="oculto-columna" tabindex="-1" ' +
        'aria-hidden="true" data-param="columna" data-tipo="columna">' +
        '<option value="">Conecta una tabla a la caja</option>' +
        (parametros.columna ? '<option value="' +
          escapar(parametros.columna) + '" selected>' +
          escapar(parametros.columna) + " (guardada)</option>" : "") +
        "</select>") +
    '<div class="ayuda">Los pasos de dentro se hacen una vez por cada ' +
    "valor distinto y los resultados se juntan en una sola tabla.</div>" +
    '<p class="error-campo" role="alert" id="error-param-columna" hidden></p></div>';
  html += '<fieldset class="grupo-param"><legend>Tablas que entran en la caja</legend>';
  if (!externas.length)
    html += '<p class="ayuda">Todavía no hay tablas conectadas a la caja: ' +
      "arrastra el asa de flecha de cada fuente o paso hasta la caja y vuelve aquí.</p>";
  for (const conexion of externas) {
    const origen = nodoDe(conexion.origen_id);
    const decl = declaradas[conexion.puerto] || {};
    const actual = puertoActual(conexion.puerto);
    const columnas = estado.columnasEntrada[conexion.puerto];
    html += '<div class="tarjeta-regla" data-entrada-caja="' + conexion.puerto + '">' +
      "<strong>«" + escapar(origen ? origen.nombre : "?") + "»</strong>" +
      '<div class="subcampo"><label for="caja-modo-' + conexion.puerto +
      '">Cómo entra</label><select id="caja-modo-' + conexion.puerto +
      '" data-caja-modo>' +
      '<option value="repartida"' + (decl.modo !== "compartida" ? " selected" : "") +
      ">repartida: cada valor recibe solo sus filas</option>" +
      '<option value="compartida"' + (decl.modo === "compartida" ? " selected" : "") +
      ">compartida entera: referencia igual para todos</option></select></div>" +
      '<div class="subcampo"><span class="etiqueta-campo">Columna de ' +
      "reparto en esta tabla</span>" +
      (columnas
        ? selectorColumnaUnicaHtml("caja-columna-" + conexion.puerto,
            columnas, decl.columna || "", {
              etiquetaVacia: "La misma de arriba",
              papel: "Repartir por",
              etiqueta: "Columna de reparto en esta tabla",
              atributos: "data-caja-columna",
            })
        : '<p class="ayuda">Conecta esta tabla para elegir la ' +
          "columna de la lista.</p>" +
          '<select id="caja-columna-' + conexion.puerto +
          '" class="oculto-columna" tabindex="-1" aria-hidden="true" ' +
          'data-caja-columna><option value=""></option>' +
          (decl.columna ? '<option value="' + escapar(decl.columna) +
            '" selected>' + escapar(decl.columna) + "</option>" : "") +
          "</select>") +
      "</div>" +
      '<div class="subcampo"><label for="caja-destino-' + conexion.puerto +
      '">Llega al paso de dentro</label><select id="caja-destino-' +
      conexion.puerto + '" data-caja-destino>' +
      '<option value="">Elige un paso de dentro…</option>' +
      hijos.map((hijo) => '<option value="' + escapar(hijo.id) + '"' +
        (actual && actual.destino_id === hijo.id ? " selected" : "") +
        ">" + escapar(hijo.nombre) + "</option>").join("") +
      "</select></div>" +
      '<div class="subcampo"><label for="caja-puerto-' + conexion.puerto +
      '">Por su entrada</label><select id="caja-puerto-' + conexion.puerto +
      '" data-caja-puerto>' +
      [0, 1, 2, 3].map((p) => '<option value="' + p + '"' +
        (actual && actual.puerto === p ? " selected" : "") + ">" +
        (p === 0 ? "principal (1ª)" : "entrada " + (p + 1)) + "</option>").join("") +
      "</select></div></div>";
  }
  if (externas.length && !hijos.length)
    html += '<p class="ayuda">La caja aún no tiene pasos dentro: ábrela ' +
      "con «Abrir caja» y añade pasos desde la cinta de arriba.</p>";
  html += '<p class="error-campo" role="alert" id="error-param-entradas" hidden></p></fieldset>';
  html += '<div class="campo" data-param-campo="salida_desde">' +
    '<label for="param-salida-desde">El resultado de la caja sale de…</label>' +
    '<select id="param-salida-desde" data-caja-salida>' +
    '<option value="">Elige un paso de dentro…</option>' +
    hijos.map((hijo) => '<option value="' + escapar(hijo.id) + '"' +
      (salidaActual && salidaActual.origen_id === hijo.id ? " selected" : "") +
      ">" + escapar(hijo.nombre) + "</option>").join("") +
    "</select>" +
    '<div class="ayuda">Su resultado, juntado valor a valor en orden ' +
    "estable, es la salida de la caja.</div>" +
    '<p class="error-campo" role="alert" id="error-param-salida_desde" hidden></p></div>';
  zona.innerHTML = html;
}
function pintarParametros(nodo, accion) {
  /* Antes de vaciar la zona, rescatar nombre/frase/quitar si una
     apertura anterior los dejó dentro de Revisar. */
  rescatarCamposEditor();
  const zona = $("nodo-parametros");
  if (!accion) { zona.innerHTML = ""; return; }
  if (accion.id === "repetir_por_cada") { pintarEditorCaja(nodo); return; }
  if (accion.id === "mapear") { pintarEditorMapear(nodo); return; }
  if (accion.id === "seleccionar_renombrar") { pintarEditorSeleccionar(nodo); return; }
  const parametros = nodo.parametros || {};
  zona.innerHTML = parametrosVisibles(accion).map((parametro) => {
    const valor = valorSemillaEditor(parametro, parametros);
    const id = "param-" + idSeguro(parametro.clave);
    let control = "";
    if (TIPOS_LISTA_EDITOR.includes(parametro.tipo)) {
      return '<fieldset class="grupo-param" data-editor-clave="' +
        escapar(parametro.clave) + '" data-tipo-editor="' + parametro.tipo +
        '" aria-describedby="ayuda-param-' + idSeguro(parametro.clave) +
        " error-param-" + idSeguro(parametro.clave) + '"><legend>' +
        escapar(parametro.etiqueta) +
        (parametro.opcional ? " (opcional)" : "") + "</legend>" +
        (parametro.ayuda ? '<div class="ayuda" id="ayuda-param-' +
          idSeguro(parametro.clave) + '">' + escapar(parametro.ayuda) +
          "</div>" : "") +
        '<div data-filas-editor>' + filasEditorHtml(parametro, valor) +
        '</div><button type="button" class="boton secundario anadir-fila-editor" ' +
        'data-anadir-fila="' + escapar(parametro.clave) + '">' +
        TEXTO_ANADIR_EDITOR[parametro.tipo] + "</button>" +
        '<p class="error-campo" role="alert" id="error-param-' + idSeguro(parametro.clave) +
        '" hidden></p></fieldset>';
    } else if (parametro.tipo === "celda_destino") {
      const destino = (valor && typeof valor === "object") ? valor : {};
      control = datalistClavesHtml() +
        '<div class="fila-editor fila-operando">' +
        '<div class="subcampo"><label for="' + id + '-clave">' +
        "Valor de la clave de la fila destino</label>" +
        '<input type="text" id="' + id + '-clave" data-destino-clave ' +
        'list="claves-modificar-valor" placeholder="Ej.: TOTAL" value="' +
        escapar(destino.valor_clave === undefined || destino.valor_clave === null
          ? "" : destino.valor_clave) + '"></div>' +
        '<div class="subcampo"><label for="' + id + '-columna-buscar">' +
        "Columna destino existente</label>" +
        controlColumnaEditor(id + "-columna", 0, destino.columna,
          "Columna destino existente", "Destino") +
        "</div></div>" +
        '<p class="ayuda">O deja esto vacío y pon abajo el nombre de ' +
        "una columna nueva: sin fila destino, todas las filas llevan " +
        "el resultado; con fila destino y columna nueva, solo esa fila.</p>";
      return '<fieldset class="campo grupo-param" data-param-campo="' +
        escapar(parametro.clave) + '"><legend>' +
        escapar(parametro.etiqueta) + " (opcional)</legend>" + control +
        '<p class="error-campo" role="alert" id="error-param-' +
        idSeguro(parametro.clave) + '" hidden></p></fieldset>';
    } else if (parametro.tipo === "si_no") {
      return '<div class="campo casilla-si-no" data-param-campo="' +
        escapar(parametro.clave) + '"><label>' +
        '<input type="checkbox" id="' + id + '" data-param="' +
        escapar(parametro.clave) + '" data-tipo="si_no"' +
        (valor ? " checked" : "") + "> " + escapar(parametro.etiqueta) +
        "</label>" +
        (parametro.ayuda ? '<div class="ayuda" id="ayuda-param-' +
          idSeguro(parametro.clave) + '">' + escapar(parametro.ayuda) +
          "</div>" : "") +
        '<p class="error-campo" role="alert" id="error-param-' + idSeguro(parametro.clave) +
        '" hidden></p></div>';
    } else if (parametro.tipo === "conservado") {
      return '<div class="campo"><span class="suave">«' +
        escapar(parametro.etiqueta) +
        "» se conserva tal cual estaba guardado.</span></div>";
    } else if (parametro.tipo === "ejemplos") {
      const filas = estado.filasEntrada[0] || [];
      const columnas = estado.columnasEntrada[0] || [];
      const guardados = Array.isArray(valor) ? valor : [];
      const valorEjemplo = (i) => {
        const e = guardados.find((x) => x && x.fila === i);
        return e ? e.valor : "";
      };
      const resumen = (fila) => columnas.slice(0, 4).map((c) =>
        c.nombre + ": " + valorCelda(fila ? fila[c.nombre] : null)).join(" · ");
      control = '<div data-ejemplos>' + [0, 1, 2].map((i) =>
        '<div class="fila-ejemplo"><span class="resumen">Fila ' + (i + 1) + ": " +
        escapar(filas[i] ? resumen(filas[i]) : "(sin datos de entrada)") +
        '</span><input type="text" data-ejemplo-fila="' + i +
        '" aria-label="Valor que quieres en la fila ' + (i + 1) + '" value="' +
        escapar(valorEjemplo(i)) + '" placeholder="Valor que quieres en esta fila">' +
        "</div>").join("") +
        '<div class="fila-botones"><button type="button" class="boton secundario" ' +
        'id="boton-deducir">Deducir la transformación</button></div>' +
        '<div class="mensaje" id="mensaje-deduccion" role="status"></div></div>';
    } else if (parametro.clave === "medidas") {
      control = '<div data-medidas></div>';
    } else if (parametro.tipo === "columna") {
      const puerto = puertoDeParametroEditor(parametro);
      const columnas = estado.columnasEntrada[puerto];
      /* En un paso de dos entradas la lista nombra su tabla: solo
         trae las columnas de esa entrada, nunca las de la otra. */
      const etiquetaEntrada = (accion.num_entradas > 1 ||
          accion.max_entradas > 1)
        ? '<p class="ayuda">' +
          escapar(etiquetaTablaEntradaEditor(puerto)) + "</p>"
        : "";
      control = etiquetaEntrada + (columnas
        ? selectorColumnaUnicaHtml(id, columnas, valor || "", {
            incluirTodas: accion.id === "recortar_espacios" ||
              valor === "todas",
            tipos: parametro.tipos_columna,
            etiquetaVacia: parametro.opcional
              ? (parametro.etiqueta_vacia || "Sin grupo (todas juntas)")
              : undefined,
            papel: papelColumnaParametro(accion, parametro),
            etiqueta: parametro.etiqueta,
            atributos: 'data-param="' + escapar(parametro.clave) +
              '" data-tipo="columna"',
          })
        : '<div class="selector-columnas" data-selector-columnas>' +
          '<p class="ayuda">Conecta el paso para elegir la columna ' +
          "de la lista.</p>" +
          (valor ? '<div class="lista-columnas">' +
            filaColumnaEditorHtml(valor, "guardada", "radio",
              id + "-radio", true,
              papelColumnaParametro(accion, parametro)) + "</div>" : "") +
          '<select id="' + id + '" class="oculto-columna" tabindex="-1" ' +
          'aria-hidden="true" data-param="' + escapar(parametro.clave) +
          '" data-tipo="columna">' +
          '<option value="">Conecta el paso para elegir la columna</option>' +
          (valor ? '<option value="' + escapar(valor) + '" selected>' +
            escapar(valor) + " (guardada)</option>" : "") +
          "</select></div>");
    } else if (parametro.tipo === "columnas") {
      const puerto = puertoDeParametroEditor(parametro);
      const columnas = estado.columnasEntrada[puerto];
      const etiquetaEntrada = (accion.num_entradas > 1 ||
          accion.max_entradas > 1)
        ? '<p class="ayuda">' +
          escapar(etiquetaTablaEntradaEditor(puerto)) + "</p>"
        : "";
      /* Unión guardada antes de poder elegir columnas: vienen marcadas
         todas, como se añadían, y la persona desmarca lo que no quiera.
         Un paso nuevo trae la lista vacía y elige desde cero. */
      const unionGuardadaAntigua = accion.id === "unir_tablas" &&
        parametro.clave === "columnas_secundaria_a_anadir" &&
        valor === undefined && columnas;
      const elegidas = unionGuardadaAntigua
        ? columnas.map((c) => c.nombre)
        : Array.isArray(valor) ? valor : [];
      const principal = estado.columnasEntrada[0] || [];
      const usadosUnion = new Set(principal.map((c) => c.nombre));
      const clavesIgualdadUnion = new Set(
        (Array.isArray(parametros.claves) && parametros.claves.length
          ? parametros.claves.filter((c) => !c.operador || c.operador === "igual")
              .map((c) => c.secundaria)
          : [parametros.clave_secundaria]).filter(Boolean));
      const notaUnion = (c) => {
        if (accion.id !== "unir_tablas" ||
            parametro.clave !== "columnas_secundaria_a_anadir") return "";
        if (clavesIgualdadUnion.has(c.nombre))
          return ' <span class="suave">(clave de igualdad: no se ' +
            "duplica, ya está representada por la de la principal)</span>";
        if (!usadosUnion.has(c.nombre)) return "";
        let contador = 2;
        while (usadosUnion.has(c.nombre + " (" + contador + ")")) contador++;
        const salida = c.nombre + " (" + contador + ")";
        usadosUnion.add(salida);
        return ' <span class="suave">(ya existe en la principal: se ' +
          "añadirá como «" + escapar(salida) + "»)</span>";
      };
      const papel = papelColumnaParametro(accion, parametro);
      const visibles = columnas ? columnas.filter((c) =>
        !parametro.tipos_columna || parametro.tipos_columna.includes(c.tipo) ||
        elegidas.includes(c.nombre)) : [];
      const guardadasFuera = elegidas.filter((nombre) =>
        !visibles.some((c) => c.nombre === nombre));
      control = etiquetaEntrada + (columnas
        ? '<div class="selector-columnas" data-selector-columnas ' +
          'data-param="' + escapar(parametro.clave) +
          '" data-tipo="columnas">' +
          buscadorColumnasHtml(id, visibles.length + guardadasFuera.length) +
          '<div class="lista-columnas">' +
          visibles.map((c) => filaColumnaEditorHtml(c.nombre,
            nombreTipo(c.tipo), "checkbox", "",
            elegidas.includes(c.nombre), papel, notaUnion(c))).join("") +
          guardadasFuera.map((nombre) => filaColumnaEditorHtml(nombre,
            "guardada", "checkbox", "", true, papel)).join("") +
          '<p class="sin-columnas-busqueda" data-sin-columnas hidden>' +
          "Ninguna columna se llama así. Borra la búsqueda para " +
          "verlas todas.</p></div></div>" +
          (accion.id === "unir_tablas" &&
              parametro.clave === "columnas_secundaria_a_anadir"
            ? '<p class="ayuda">Puedes no marcar ninguna: el resultado ' +
              "es la tabla principal con las filas emparejadas según " +
              "la clave y el tipo de unión, sin columnas añadidas.</p>"
            : "") +
          (unionGuardadaAntigua
            ? '<p class="ayuda">Esta unión se guardó antes de poder ' +
              "elegir columnas: vienen marcadas todas, como se añadían " +
              "hasta ahora. Desmarca las que no quieras añadir.</p>" : "")
        : '<div class="selector-columnas" data-selector-columnas ' +
          'data-param="' + escapar(parametro.clave) +
          '" data-tipo="columnas">' +
          (elegidas.length
            ? buscadorColumnasHtml(id, elegidas.length) +
              '<div class="lista-columnas">' +
              elegidas.map((nombre) => filaColumnaEditorHtml(nombre,
                "guardada", "checkbox", "", true, papel)).join("") +
              '<p class="sin-columnas-busqueda" data-sin-columnas ' +
              'hidden>Ninguna columna se llama así.</p></div>'
            : '<p class="ayuda">Conecta el paso y aquí marcarás ' +
              "las columnas de la tabla.</p>") + "</div>");
    } else if (parametro.tipo === "seleccion") {
      control = '<select id="' + id + '" data-param="' + escapar(parametro.clave) +
        '" data-tipo="seleccion">' + (parametro.opciones || []).map((opcion) => {
          const v = typeof opcion === "object" ? opcion.valor : opcion;
          const etiqueta = typeof opcion === "object"
            ? (opcion.etiqueta || opcion.valor)
            : (parametro.clave === "tipo_nuevo" ? nombreTipo(opcion) : opcion);
          return '<option value="' + escapar(v) + '"' +
            (String(v) === String(valor) ? " selected" : "") + ">" +
            escapar(etiqueta) + "</option>";
        }).join("") + "</select>";
    } else if (parametro.tipo === "origenes") {
      const entradas = entradasConectadas(nodo);
      const guardados = Array.isArray(valor) ? valor : [];
      control = entradas.length
        ? entradas.map((conexion, i) => {
            const tabla = nodoDe(conexion.origen_id);
            const nombreTabla = tabla ? tabla.nombre : "tabla " + (i + 1);
            return '<div class="fila-ejemplo"><label for="' + id + "-" + i +
              '">Tabla ' + (i + 1) + ": «" + escapar(nombreTabla) +
              '»</label><input type="text" id="' + id + "-" + i +
              '" data-origen-entrada="' + i + '" value="' +
              escapar(guardados[i] || nombreTabla) +
              '" aria-label="Nombre de origen de la tabla ' + (i + 1) +
              " (" + escapar(nombreTabla) + ')"></div>';
          }).join("") +
          '<p class="ayuda">Puedes conectar hasta 12 tablas a este paso, ' +
          "una detrás de otra, sin apilar de dos en dos.</p>"
        : '<p class="ayuda">Conecta las tablas a este paso y aquí ' +
          "pondrás el nombre de origen de cada una.</p>";
    } else if (parametro.tipo === "codigo") {
      /* Paso avanzado: editor de código con aviso y
         contrato declarados; la previa solo corre al pulsar
         «Probar», nunca al teclear. */
      control = '<div class="aviso-avanzado" role="note"><strong>Paso ' +
        "avanzado.</strong> Entra una tabla en «datos» y debe salir una " +
        "tabla en «resultado». Sin archivos, red ni sistema operativo: " +
        "el código corre aislado, con límites de tiempo y memoria, y " +
        "si falla, el error queda en este paso.</div>" +
        '<textarea class="codigo-paso" id="' + id + '" data-param="' +
        escapar(parametro.clave) + '" data-tipo="codigo" rows="14" ' +
        'spellcheck="false" aria-describedby="ayuda-param-' +
        idSeguro(parametro.clave) + '">' +
        escapar(valor === undefined ? "" : valor) + "</textarea>";
    } else if (parametro.tipo === "numero") {
      control = '<input type="number" id="' + id + '" data-param="' +
        escapar(parametro.clave) + '" data-tipo="numero" value="' +
        escapar(valor === undefined ? "" : valor) + '">';
    } else {
      control = '<input type="text" id="' + id + '" data-param="' +
        escapar(parametro.clave) + '" data-tipo="texto" value="' +
        escapar(valor === undefined ? "" : valor) + '">';
    }
    const esGrupo = ["columnas", "ejemplos", "origenes"].includes(parametro.tipo) ||
      parametro.clave === "medidas";
    if (esGrupo) {
      return '<fieldset class="campo grupo-param" data-param-campo="' +
        escapar(parametro.clave) + '" aria-describedby="ayuda-param-' +
        idSeguro(parametro.clave) + " error-param-" +
        idSeguro(parametro.clave) + '"><legend>' +
        escapar(parametro.etiqueta) +
        (parametro.opcional ? " (opcional)" : "") + "</legend>" + control +
        (parametro.ayuda ? '<div class="ayuda" id="ayuda-param-' +
          idSeguro(parametro.clave) + '">' + escapar(parametro.ayuda) +
          "</div>" : "") +
        '<p class="error-campo" role="alert" id="error-param-' +
        idSeguro(parametro.clave) + '" hidden></p></fieldset>';
    }
    const etiquetaCampo = parametro.tipo === "columna"
      ? '<span class="etiqueta-campo" id="' + id + '-etiqueta">' +
        escapar(parametro.etiqueta) +
        (parametro.opcional ? " (opcional)" : "") + "</span>"
      : '<label for="' + id + '">' + escapar(parametro.etiqueta) +
        (parametro.opcional ? " (opcional)" : "") + "</label>";
    return '<div class="campo" data-param-campo="' + escapar(parametro.clave) +
      '">' + etiquetaCampo + control +
      (parametro.ayuda ? '<div class="ayuda" id="ayuda-param-' +
        escapar(parametro.clave) + '">' + escapar(parametro.ayuda) + "</div>" : "") +
      '<p class="error-campo" role="alert" id="error-param-' + idSeguro(parametro.clave) +
      '" hidden></p></div>';
  }).join("");
  zona.querySelectorAll("[data-param]").forEach((control) => {
    const clave = control.dataset.param;
    const definicion = parametrosVisibles(accion).find((x) => x.clave === clave);
    if (definicion && !definicion.opcional && control.tagName !== "DIV")
      control.setAttribute("aria-required", "true");
    const referencias = ["ayuda-param-" + idSeguro(clave), "error-param-" + idSeguro(clave)]
      .filter((idRef) => document.getElementById(idRef));
    if (referencias.length)
      control.setAttribute("aria-describedby", referencias.join(" "));
  });
  actualizarVisibilidadParametros();
  actualizarOperacionesModificarValor();
  const zonaMedidas = zona.querySelector("[data-medidas]");
  if (zonaMedidas) pintarEditorMedidas(nodo, zonaMedidas);
  const botonDeducir = zona.querySelector("#boton-deducir");
  if (botonDeducir) botonDeducir.addEventListener("click", deducirEjemplosDialogo);
}
function leerEjemplosDialogo() {
  return Array.from(document.querySelectorAll("[data-ejemplo-fila]"))
    .map((input) => ({ fila: Number(input.dataset.ejemploFila),
      valor: input.value }))
    .filter((ejemplo) => ejemplo.valor.trim() !== "");
}
async function deducirEjemplosDialogo() {
  const nodo = estado.nodoEditando;
  const conexion = estado.flujo.conexiones.find(
    (c) => c.destino_id === nodo.id && c.puerto === 0);
  if (!conexion) {
    mensaje("mensaje-deduccion",
      "Conecta este paso a una tabla para poder deducir desde sus filas.", "fallo");
    return;
  }
  const ejemplos = leerEjemplosDialogo();
  if (ejemplos.length < 2) {
    mensaje("mensaje-deduccion",
      "Escribe al menos 2 ejemplos para deducir la transformación.", "fallo");
    return;
  }
  const campoNombre = document.querySelector('[data-param="nueva_columna"]');
  try {
    const respuesta = await apiJson("/api/proyectos/" +
      encodeURIComponent(estado.proyectoId) + "/deducir-ejemplos", "POST", {
        entrada_nodo_id: conexion.origen_id, ejemplos,
        nueva_columna: campoNombre ? campoNombre.value.trim() : "",
      });
    if (respuesta.deduccion) {
      mensaje("mensaje-deduccion",
        "He deducido: " + respuesta.descripcion + ".",
        "exito");
    } else {
      mensaje("mensaje-deduccion", respuesta.motivo, "fallo");
    }
  } catch (error) { mensaje("mensaje-deduccion", error.message, "fallo"); }
}
function pintarEditorMedidas(nodo, zona) {
  const columnas = estado.columnasEntrada[0] || [];
  const medidas = Array.isArray(nodo.parametros.medidas) && nodo.parametros.medidas.length
    ? nodo.parametros.medidas : [{ campo: "", medida: "", nombre: "" }];
  /* Agrupar clásico de Trabajo: contar, sumar, extremos, distintos,
     primero, último y juntar textos. La media, la mediana, los
     percentiles y los porcentajes viven en el banco R, en «Agrupar y
     resumir con cálculo»; una medida de cálculo guardada de antes se
     sigue enseñando tal cual, marcada, y sigue calculando igual. */
  const tiposMedida = [["contar", "Contar filas"], ["sumar", "Sumar"],
    ["minimo", "Mínimo"], ["maximo", "Máximo"],
    ["distintos", "Valores distintos"],
    ["juntar_textos", "Juntar textos"],
    ["primero", "Primer valor"], ["ultimo", "Último valor"]];
  const medidasCalculoGuardadas = { media: "Media", mediana: "Mediana",
    percentil_25: "Percentil 25", percentil_75: "Percentil 75",
    percentil_90: "Percentil 90",
    media_ponderada: "Media ponderada", porcentaje: "Porcentaje de otra columna",
    porcentaje_total: "Porcentaje del total" };
  /* Opciones por medida, nunca lista compartida: la de cálculo
     guardada solo se enseña marcada en su propio selector, para
     conservarla; un cálculo nuevo y la vecina clásica ofrecen solo
     las 8 clásicas, así no se crea una media nueva en Trabajo. */
  const tiposDeMedida = (medida) => {
    if (!medida.medida ||
        tiposMedida.some(([v]) => v === medida.medida))
      return tiposMedida;
    return [...tiposMedida, [medida.medida,
      (medidasCalculoGuardadas[medida.medida] || medida.medida) +
      " (guardada; ahora vive en el banco R)"]];
  };
  const papelMedida = (medida) => {
    const encontrada = tiposMedida.find(([v]) => v === medida) ||
      (medidasCalculoGuardadas[medida]
        ? [medida, medidasCalculoGuardadas[medida]] : null);
    return encontrada ? encontrada[1].split(" (")[0] : "Calcular";
  };
  zona.innerHTML = medidas.map((medida, indice) =>
    '<div class="tarjeta-regla" data-medida>' +
    '<div class="tarjeta-regla-cabecera"><strong>Cálculo ' +
    (indice + 1) + "</strong>" +
    '<button type="button" class="boton secundario" data-quitar-medida="' +
    indice + '" aria-label="Quitar este cálculo">× Quitar</button></div>' +
    '<div class="subcampo"><label for="medida-tipo-' + indice +
    '">Qué calcular</label><select id="medida-tipo-' + indice +
    '" data-medida-tipo aria-label="Cálculo ' + (indice + 1) + '">' +
    '<option value=""' + (!medida.medida ? " selected" : "") +
    ">Elige qué calcular…</option>" +
    tiposDeMedida(medida).map(([v, etiqueta]) =>
      '<option value="' + v + '"' + (medida.medida === v ? " selected" : "") +
      ">" + etiqueta + "</option>").join("") + "</select></div>" +
    '<div class="subcampo"><span class="etiqueta-campo">Columna</span>' +
    (columnas.length
      ? selectorColumnaUnicaHtml("medida-campo-" + indice, columnas,
          medida.campo || "", {
            papel: papelMedida(medida.medida),
            etiqueta: "Campo del cálculo " + (indice + 1),
            atributos: "data-medida-campo",
          })
      : '<p class="ayuda">Conecta el paso para elegir la columna ' +
        "de la lista.</p>" +
        '<select class="oculto-columna" tabindex="-1" aria-hidden="true" ' +
        'data-medida-campo><option value="">Conecta el paso</option>' +
        (medida.campo ? '<option value="' + escapar(medida.campo) +
          '" selected>' + escapar(medida.campo) + "</option>" : "") +
        "</select>") + "</div>" +
    (["porcentaje", "media_ponderada"].includes(medida.medida)
      ? '<div class="subcampo"><span class="etiqueta-campo">' +
        (medida.medida === "media_ponderada"
          ? "Columna que hace de peso" : "Respecto a") + "</span>" +
        selectorColumnaUnicaHtml("medida-base-" + indice,
          columnas.filter(esColumnaNumerica), medida.campo_base || "", {
            papel: "Respecto a",
            etiqueta: "Columna respecto a la que se calcula " +
              (indice + 1),
            atributos: "data-medida-base",
          }) + "</div>"
      : '<select class="oculto-columna" tabindex="-1" aria-hidden="true" ' +
        'data-medida-base><option value=""></option></select>') +
    '<div class="subcampo"><label for="medida-nombre-' + indice +
    '">Nombre de la columna resultante</label>' +
    '<input type="text" id="medida-nombre-' + indice +
    '" data-medida-nombre aria-label="Nombre del resultado ' +
    (indice + 1) + '" value="' + escapar(medida.nombre || "") +
    '" placeholder="Por ejemplo: importe"></div></div>').join("") +
    '<div class="fila-botones">' +
    '<button type="button" class="boton secundario" id="anadir-medida">＋ Añadir cálculo</button></div>' +
    '<div class="ayuda">Para contar filas no hace falta elegir campo. ' +
    "Sumar, mínimo y máximo piden una columna de números; distintos " +
    "cuenta cuántos valores diferentes hay en cada grupo y juntar " +
    "textos deja los textos del grupo en una sola celda. La media, " +
    "la mediana, los percentiles y los porcentajes viven en el " +
    "banco R, en «Agrupar y resumir con cálculo».</div>";
  zona.querySelectorAll("[data-medida-tipo]").forEach((selector) =>
    selector.addEventListener("change", () => {
      nodo.parametros.medidas = leerMedidas();
      pintarEditorMedidas(nodo, zona);
      actualizarEstadoEditor();
    }));
  $("anadir-medida").addEventListener("click", () => {
    nodo.parametros.medidas = leerMedidas();
    nodo.parametros.medidas.push({ campo: "", medida: "", nombre: "" });
    pintarEditorMedidas(nodo, zona);
    actualizarEstadoEditor();
  });
  zona.querySelectorAll("[data-quitar-medida]").forEach((boton) =>
    boton.addEventListener("click", () => {
      nodo.parametros.medidas = leerMedidas();
      nodo.parametros.medidas.splice(Number(boton.dataset.quitarMedida), 1);
      pintarEditorMedidas(nodo, zona);
      actualizarEstadoEditor();
    }));
}
function leerMedidas() {
  return Array.from(document.querySelectorAll("[data-medida]")).map((fila) => ({
    campo: fila.querySelector("[data-medida-campo]").value || null,
    medida: fila.querySelector("[data-medida-tipo]").value,
    campo_base: ["porcentaje", "media_ponderada"].includes(
      fila.querySelector("[data-medida-tipo]").value)
      ? (fila.querySelector("[data-medida-base]").value || null) : null,
    nombre: fila.querySelector("[data-medida-nombre]").value.trim(),
  }));
}

/* Editor especial: «Volcar en otra tabla» (id interno mapear;
   el mapeo de columnas vive dentro de este paso, sin nodo suelto;
   origen puerto 0 → destino puerto 1). La tabla de destino conserva
   sus filas y se le añaden debajo las importadas de la de origen,
   colocadas según la asignación. Nada se asigna solo por llamarse
   igual: la persona elige dónde va cada columna, la de origen no
   especificada se descarta y la de destino sin asignación queda
   vacía en las filas importadas. */
function pintarEditorMapear(nodo) {
  const zona = $("nodo-parametros");
  const origen = estado.columnasEntrada[0];
  const destino = estado.columnasEntrada[1];
  if (!origen || !destino) {
    zona.innerHTML = '<div class="aviso-caja">Conecta primero las dos ' +
      "entradas: la tabla de origen (la que se vuelca, primera " +
      "entrada) y la tabla de destino (conserva sus filas y recibe " +
      "las volcadas debajo, segunda entrada). Después harás aquí el " +
      "mapeo de columnas: dónde va cada columna.</div>";
    return;
  }
  const guardadas = Array.isArray(nodo.parametros.asignaciones)
    ? nodo.parametros.asignaciones : [];
  zona.innerHTML = "<p><strong>La tabla de destino conserva sus filas</strong> " +
    "y recibe debajo las filas volcadas de la tabla de origen. " +
    "Mapeo de columnas: elige de qué columna de origen sale cada " +
    "columna de destino en las filas volcadas; la de origen que no " +
    "especifiques se " +
    "descarta y la de destino sin asignación queda vacía en las " +
    "importadas. Nada se asigna solo por llamarse igual. Una fila " +
    "importada que no encaje en el tipo de destino no pasa: al " +
    "conectar a Salida o al ejecutar verás el aviso pequeño con " +
    "Deshacer u Omitir, y tras Omitir o cerrarse no queda rastro de " +
    "ella en la salida.</p>" +
    '<table class="asignaciones"><thead><tr><th>Columna de destino ' +
    "(la tabla que conserva sus filas)</th><th>En las filas importadas " +
    "sale de</th><th>Valor</th></tr></thead><tbody>" +
    destino.map((columnaDestino) => {
      const asignacion = guardadas.find(
        (a) => a.campo_receptor === columnaDestino.nombre) ||
        { origen: "vacio", valor: "" };
      return '<tr data-asignacion="' + escapar(columnaDestino.nombre) +
        '"><td><strong>' + escapar(columnaDestino.nombre) +
        '</strong> <span class="suave">(' +
        escapar(nombreTipo(columnaDestino.tipo)) + ')</span></td>' +
        '<td><select data-asig-origen aria-label="De dónde sale ' +
        escapar(columnaDestino.nombre) + '">' +
        [["vacio", "Vacío (no se rellena)"],
         ["campo", "Una columna de origen"],
         ["fijo", "Un valor fijo"]]
          .map(([v, etiqueta]) => '<option value="' + v + '"' +
            (asignacion.origen === v ? " selected" : "") + ">" + etiqueta + "</option>")
          .join("") + "</select></td>" +
        '<td><div data-asig-campo-zona>' +
        selectorColumnaUnicaHtml(
          "asig-campo-" + idSeguro(columnaDestino.nombre), origen,
          asignacion.origen === "campo" ? asignacion.valor : "", {
            papel: "Sale de",
            etiqueta: "Columna de origen para " + columnaDestino.nombre,
            atributos: "data-asig-campo",
          }) +
        '</div><input type="text" data-asig-fijo aria-label="Valor fijo para ' +
        escapar(columnaDestino.nombre) + '" value="' +
        escapar(asignacion.origen === "fijo" ? asignacion.valor : "") +
        '" placeholder="Valor fijo para todas las filas"></td></tr>';
    }).join("") + '</tbody></table><div id="aviso-mapear" role="status"></div>';
  const actualizar = () => {
    zona.querySelectorAll("[data-asignacion]").forEach((fila) => {
      const deDonde = fila.querySelector("[data-asig-origen]").value;
      fila.querySelector("[data-asig-campo-zona]").style.display =
        deDonde === "campo" ? "" : "none";
      fila.querySelector("[data-asig-fijo]").style.display =
        deDonde === "fijo" ? "" : "none";
    });
    const asignaciones = leerAsignaciones();
    const usadas = [...new Set(asignaciones
      .filter((a) => a.origen === "campo" && a.valor).map((a) => a.valor))];
    const descartadas = origen.map((c) => c.nombre)
      .filter((n) => !usadas.includes(n));
    const desdeOrigen = asignaciones.filter((a) => a.origen === "campo").length;
    const conFijo = asignaciones.filter((a) => a.origen === "fijo").length;
    const vacias = destino.length - desdeOrigen - conFijo;
    const filasDestino = estado.totalesEntrada ? estado.totalesEntrada[1] : null;
    const filasOrigen = estado.totalesEntrada ? estado.totalesEntrada[0] : null;
    const cuentaFilas = (typeof filasDestino === "number" &&
        typeof filasOrigen === "number")
      ? "filas de destino antes " + filasDestino +
        " + filas importadas de origen " + filasOrigen + " = " +
        (filasDestino + filasOrigen) + " en el resultado (antes de " +
        "apartar las importadas que no encajen en el tipo de " +
        "destino, que la previa cuenta); "
      : "";
    $("aviso-mapear").innerHTML = '<div class="aviso-caja">Cuentas: ' +
      cuentaFilas +
      "columnas de origen " + usadas.length + " usadas y " +
      descartadas.length + " descartadas por no especificadas, de " +
      origen.length + "; columnas de destino en las filas importadas " +
      desdeOrigen +
      " desde origen, " + conFijo + " con valor fijo y " + vacias +
      " vacías, de " + destino.length + "." +
      (descartadas.length
        ? " Se descartan: " +
          descartadas.map((n) => "«" + escapar(n) + "»").join(", ") + "."
        : "") + "</div>";
  };
  zona.querySelectorAll("select,input").forEach((control) =>
    control.addEventListener("change", actualizar));
  actualizar();
}
function leerAsignaciones() {
  return Array.from(document.querySelectorAll("[data-asignacion]")).map((fila) => {
    const origen = fila.querySelector("[data-asig-origen]").value;
    return {
      campo_receptor: fila.dataset.asignacion,
      origen,
      valor: origen === "campo" ? fila.querySelector("[data-asig-campo]").value
        : origen === "fijo" ? fila.querySelector("[data-asig-fijo]").value : "",
    };
  });
}

/* Editor especial: seleccionar y renombrar columnas */
function pintarEditorSeleccionar(nodo) {
  const zona = $("nodo-parametros");
  const columnas = estado.columnasEntrada[0];
  if (!columnas) {
    zona.innerHTML = '<div class="aviso-caja">Conecta primero la entrada de este paso ' +
      "para elegir qué columnas se quedan y con qué nombre.</div>";
    return;
  }
  const guardadas = Array.isArray(nodo.parametros.columnas) ? nodo.parametros.columnas : [];
  const orden = guardadas.map((c) => c.origen)
    .filter((nombre) => columnas.some((c) => c.nombre === nombre));
  for (const columna of columnas) {
    if (!orden.includes(columna.nombre)) orden.push(columna.nombre);
  }
  const pintar = (lista) => {
    zona.innerHTML = "<p>Marca las columnas que se quedan, ponles el nombre nuevo " +
      "si quieres y ordénalas con ↑ ↓:</p>" +
      '<div class="selector-columnas" data-selector-columnas>' +
      buscadorColumnasHtml("seleccionar-columnas", lista.length) +
      '<div class="lista-columnas-seleccionar">' +
      lista.map((nombre, indice) => {
        const guardada = guardadas.find((c) => c.origen === nombre);
        const marcada = !guardadas.length || Boolean(guardada);
        const columna = columnas.find((c) => c.nombre === nombre);
        return '<div class="fila-orden fila-columna-editor' +
          (marcada ? " elegida" : "") + '" data-fila-columna="' +
          escapar(nombre) + '" data-fila-columna-buscar ' +
          'data-nombre-columna="' + escapar(nombre.toLowerCase()) + '">' +
          '<label><input type="checkbox" data-col-marcada data-casilla-columna' +
          (marcada ? " checked" : "") +
          ' aria-label="Quedarse con ' + escapar(nombre) + '"></label>' +
          '<span class="textos-columna"><span class="nombre-columna">' +
          escapar(nombre) + '</span><span class="tipo-columna">' +
          escapar(columna ? nombreTipo(columna.tipo) : "") +
          "</span></span>" +
          '<span class="papel-columna" data-papel-columna' +
          (marcada ? "" : " hidden") + ">Se queda</span>" +
          '<input type="text" data-col-destino value="' +
          escapar(guardada ? guardada.destino : nombre) +
          '" aria-label="Nombre nuevo de ' + escapar(nombre) + '">' +
          '<button type="button" class="boton secundario" data-subir="' + indice +
          '" aria-label="Subir ' + escapar(nombre) + '">↑ Subir</button>' +
          '<button type="button" class="boton secundario" data-bajar="' + indice +
          '" aria-label="Bajar ' + escapar(nombre) + '">↓ Bajar</button></div>';
      }).join("") +
      '<p class="sin-columnas-busqueda" data-sin-columnas hidden>' +
      "Ninguna columna se llama así. Borra la búsqueda para verlas " +
      'todas.</p></div></div><div id="aviso-seleccionar"></div>';
    const actualizarAviso = () => {
      const perdidas = lista.filter((nombre) => {
        const fila = zona.querySelector('[data-fila-columna="' + CSS.escape(nombre) + '"]');
        return fila && !fila.querySelector("[data-col-marcada]").checked;
      });
      $("aviso-seleccionar").innerHTML = perdidas.length
        ? '<div class="aviso-caja">Estas columnas se perderán: ' +
          perdidas.map((n) => "«" + escapar(n) + "»").join(", ") + ".</div>" : "";
    };
    zona.querySelectorAll("[data-col-marcada]").forEach((casilla) =>
      casilla.addEventListener("change", actualizarAviso));
    const mover = (indice, direccion) => {
      const destino = indice + direccion;
      if (destino < 0 || destino >= lista.length) return;
      const actuales = leerSeleccionColumnas(true);
      nodo.parametros.columnas = actuales;
      const copia = lista.slice();
      [copia[indice], copia[destino]] = [copia[destino], copia[indice]];
      guardadas.length = 0;
      guardadas.push(...actuales);
      pintar(copia);
    };
    zona.querySelectorAll("[data-subir]").forEach((boton) =>
      boton.addEventListener("click", () => mover(Number(boton.dataset.subir), -1)));
    zona.querySelectorAll("[data-bajar]").forEach((boton) =>
      boton.addEventListener("click", () => mover(Number(boton.dataset.bajar), 1)));
    actualizarAviso();
  };
  pintar(orden);
}
function leerSeleccionColumnas(soloMarcadas) {
  return Array.from(document.querySelectorAll("[data-fila-columna]"))
    .filter((fila) => !soloMarcadas || fila.querySelector("[data-col-marcada]").checked)
    .map((fila) => ({
      origen: fila.dataset.filaColumna,
      destino: fila.querySelector("[data-col-destino]").value.trim(),
    }));
}

function leerParametros(nodo) {
  const accion = estado.accionEditando && estado.nodoEditando &&
      estado.nodoEditando.id === nodo.id
    ? estado.accionEditando : accionDeNodo(nodo);
  if (!accion) return {};
  /* Se parte de lo guardado: ningún ajuste se pierde por no tener
     editor en este diálogo (pasos retirados incluidos). */
  const parametros = Object.assign({}, nodo.parametros || {});
  if (accion.id === "repetir_por_cada") {
    const controlColumna = document.querySelector('[data-param="columna"]');
    if (controlColumna) parametros.columna = controlColumna.value.trim();
    const entradas = [];
    const puertos = [];
    document.querySelectorAll("[data-entrada-caja]").forEach((bloque) => {
      const puertoExterno = Number(bloque.dataset.entradaCaja);
      entradas[puertoExterno] = {
        modo: bloque.querySelector("[data-caja-modo]").value,
        columna: bloque.querySelector("[data-caja-columna]").value.trim(),
      };
      const destinoId = bloque.querySelector("[data-caja-destino]").value;
      if (destinoId) puertos.push({
        puertoExterno, destinoId,
        puerto: Number(bloque.querySelector("[data-caja-puerto]").value),
      });
    });
    if (entradas.length) parametros.entradas = entradas;
    const salida = document.querySelector("[data-caja-salida]");
    estado.borradorPuertosCaja = {
      entradas: puertos,
      salidaDesde: salida ? salida.value : "",
    };
    return parametros;
  }
  if (accion.id === "mapear" && document.querySelector("[data-asignacion]")) {
    parametros.asignaciones = leerAsignaciones();
    return parametros;
  }
  if (accion.id === "seleccionar_renombrar" &&
      document.querySelector("[data-fila-columna]")) {
    parametros.columnas = leerSeleccionColumnas(true);
    return parametros;
  }
  const controlesOrigen = document.querySelectorAll("[data-origen-entrada]");
  if (controlesOrigen.length) {
    parametros.origenes = Array.from(controlesOrigen)
      .sort((a, b) => Number(a.dataset.origenEntrada) -
        Number(b.dataset.origenEntrada))
      .map((control) => control.value.trim());
  }
  for (const control of document.querySelectorAll("#nodo-parametros [data-param]")) {
    const clave = control.dataset.param;
    if (control.dataset.tipo === "columnas") {
      parametros[clave] = Array.from(control.querySelectorAll("input:checked"))
        .map((casilla) => casilla.value);
    } else if (control.dataset.tipo === "numero") {
      parametros[clave] = control.value === "" ? "" : Number(control.value);
    } else if (control.dataset.tipo === "si_no") {
      parametros[clave] = control.checked;
    } else {
      parametros[clave] = control.value;
    }
  }
  for (const parametro of accion.parametros || []) {
    if (!TIPOS_LISTA_EDITOR.includes(parametro.tipo)) continue;
    const filas = leerEditorLista(parametro.clave, parametro.tipo);
    if (filas !== null) parametros[parametro.clave] = filas;
    if (parametro.tipo === "reglas") {
      const defecto = document.querySelector(
        '[data-editor-clave="' + CSS.escape(parametro.clave) +
        '"] [data-regla-defecto]');
      if (defecto) parametros[parametro.clave + "_defecto"] = defecto.value;
    }
  }
  /* Los parámetros antiguos equivalentes quedan al día con el editor
     nuevo, para que cualquier camino de ejecución vea lo mismo. */
  const tiposAccion = new Set((accion.parametros || []).map((x) => x.tipo));
  if (tiposAccion.has("condiciones")) {
    const primera = (parametros.condiciones || [])[0] || {};
    parametros.columna = primera.columna || "";
    parametros.operador = primera.operador || "igual";
    parametros.valor = primera.valor || "";
  }
  if (tiposAccion.has("claves")) {
    const primera = (parametros.claves || [])[0] || {};
    parametros.clave_principal = primera.principal || "";
    parametros.clave_secundaria = primera.secundaria || "";
  }
  if (tiposAccion.has("orden")) {
    const primero = (parametros.orden || [])[0] || {};
    parametros.columna = primero.columna || "";
    parametros.direccion = primero.direccion || "ascendente";
  }
  if (Array.isArray(parametros.columnas) &&
      (accion.parametros || []).some((x) => x.clave === "columna" &&
        x.tipo === "columna") &&
      (accion.parametros || []).some((x) => x.clave === "columnas" &&
        x.tipo === "columnas")) {
    parametros.columna = parametros.columnas[0] ||
      (accion.id === "recortar_espacios" ? "todas" : "");
  }
  if (accion.id === "modificar_unico_valor" &&
      Array.isArray(parametros.cambios) && parametros.cambios.length) {
    const primero = parametros.cambios[0];
    if ("valor_referencia" in primero) {
      parametros.columna = primero.columna || "";
      parametros.columna_referencia = primero.columna_referencia || "";
      parametros.valor_referencia = primero.valor_referencia || "";
      parametros.valor_nuevo = primero.valor_nuevo || "";
    } else {
      parametros.columna = "";
      parametros.columna_referencia = "";
      parametros.valor_referencia = "";
      parametros.valor_nuevo = "";
    }
  }
  if (accion.id === "comprobar_datos" &&
      Array.isArray(parametros.comprobaciones)) {
    /* La lista manda: el guardado singular antiguo (y su casilla de
       formato concreto) no queda conviviendo con ella. */
    delete parametros.columna;
    delete parametros.comprobacion;
    delete parametros.patron_libre;
    delete parametros.formato_elegido;
    delete parametros.nueva_columna;
  }
  const destinoClave = document.querySelector("[data-destino-clave]");
  if (destinoClave) {
    const columnaDestino = document.querySelector(
      '[data-param-campo="destino"] [data-columna-editor]');
    const claveDestino = destinoClave.value.trim();
    parametros.destino = claveDestino
      ? { valor_clave: claveDestino,
          columna: columnaDestino ? columnaDestino.value.trim() : "" }
      : null;
  }
  if (document.querySelector("[data-medidas]")) parametros.medidas = leerMedidas();
  if (document.querySelector("[data-ejemplos]"))
    parametros.ejemplos = leerEjemplosDialogo();
  return parametros;
}
/* Guardar nunca desactivado en silencio: si falta algo se explica junto
   al campo y el foco va al primer error. Solo aquí se toca el nodo. */
async function guardarDialogoNodo() {
  const nodo = estado.nodoEditando;
  if (!nodo) return;
  limpiarErroresDialogo();
  const parametros = nodo.tipo === "accion" || nodo.tipo === "repetir"
    ? leerParametros(estado.borradorNodo || nodo) : {};
  const errores = validarDialogo(nodo, estado.accionEditando, parametros);
  if (!errores.length && estado.accionEditando &&
      estado.accionEditando.id === "mi_codigo_python" &&
      estado.errorCodigoPythonEditor &&
      estado.errorCodigoPythonEditor.nodoId === nodo.id &&
      estado.errorCodigoPythonEditor.codigo ===
        String(parametros.codigo || "")) {
    actualizarEstadoEditor();
    mensaje("mensaje-nodo",
      "Tu código ha fallado en la prueba: corrige el error de la " +
      "previa y vuelve a probarlo antes de aplicar. " +
      "No se ha aplicado nada.", "fallo");
    return;
  }
  if (errores.length) {
    /* Solo completo: resumen arriba y foco a la primera falta. */
    actualizarEstadoEditor();
    mensaje("mensaje-nodo",
      "Falta completar el paso: mira el resumen de arriba. " +
      "No se ha aplicado nada.", "fallo");
    irAFaltaEditor(errores[0]);
    return;
  }
  const nombre = ($("nodo-nombre") ? $("nodo-nombre").value : "").trim();
  const anterior = { nombre: nodo.nombre, nombre_propio: nodo.nombre_propio,
    nombre_visible: nodo.nombre_visible, parametros: nodo.parametros,
    conexiones: JSON.parse(JSON.stringify(estado.flujo.conexiones)) };
  if (nodo.tipo === "salida" && nombre !== nodo.nombre) {
    nodo.nombre_propio = true;
    nodo.nombre_visible = nombre;
  }
  nodo.nombre = nodo.tipo === "repetir" && parametros.columna &&
      /^Repetir por cada /.test(nombre)
    ? "Repetir por cada " + parametros.columna : nombre;
  if (nodo.tipo === "accion" || nodo.tipo === "repetir")
    nodo.parametros = parametros;
  if (nodo.tipo === "repetir" && estado.borradorPuertosCaja) {
    /* Puertos declarados: se reconstruyen desde el diálogo. */
    estado.flujo.conexiones = estado.flujo.conexiones.filter((c) =>
      !((c.origen_id === nodo.id || c.destino_id === nodo.id) && esPuertoCaja(c)));
    for (const puerto of estado.borradorPuertosCaja.entradas) {
      estado.flujo.conexiones.push({
        id: nuevoId(), origen_id: nodo.id, destino_id: puerto.destinoId,
        salida: "entrada_" + puerto.puertoExterno, puerto: puerto.puerto,
      });
    }
    if (estado.borradorPuertosCaja.salidaDesde) {
      estado.flujo.conexiones.push({
        id: nuevoId(),
        origen_id: estado.borradorPuertosCaja.salidaDesde,
        destino_id: nodo.id, salida: "salida_caja", puerto: 0,
      });
    }
  }
  pintarLienzo();
  const guardado = await guardarFlujo(
    (nodo.tipo === "salida" ? "Salida"
      : nodo.tipo === "repetir" ? "Caja" : "Paso") + " «" + nombre +
    (nodo.tipo === "accion" ? "» guardado correctamente."
      : "» guardada correctamente."));
  if (guardado) {
    $("dialogo-nodo").close();
    refrescarPanelSiEs("nodo", nodo.id, nombre);
  } else {
    nodo.nombre = anterior.nombre;
    nodo.nombre_propio = anterior.nombre_propio;
    nodo.nombre_visible = anterior.nombre_visible;
    nodo.parametros = anterior.parametros;
    estado.flujo.conexiones = anterior.conexiones;
    pintarLienzo();
    mensaje("mensaje-nodo",
      "No se ha podido guardar; mira el mensaje del lienzo.", "fallo");
  }
}
$("formulario-nodo").addEventListener("submit", (evento) => {
  evento.preventDefault();
  guardarDialogoNodo();
});
$("nodo-ver-datos").addEventListener("click", () => {
  const nodo = estado.nodoEditando;
  estado.focoAlCerrar = null;
  $("dialogo-nodo").close();
  if (nodo) abrirPanel(nodo, "amplio", null, true);
});
$("nodo-descripcion-boton").addEventListener("click", () => {
  /* Ayuda completa encima del editor: qué hace, qué necesitas y
     qué obtienes; al cerrarla, el foco vuelve aquí. */
  abrirAyudaAccion(estado.accionEditando,
    $("nodo-descripcion-boton"), null);
});
$("nodo-quitar").addEventListener("click", async () => {
  const nodo = estado.nodoEditando;
  estado.focoAlCerrar = null;
  $("dialogo-nodo").close();
  if (nodo) await quitarNodo(nodo);
});
