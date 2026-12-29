"use strict";
function tablaPreviaBancoHtml(tabla, total) {
  const filas = (tabla.filas || []).slice(0, 8);
  let html = '<div class="tabla-resultante-envoltura" tabindex="0" ' +
    'role="region" aria-label="Tabla resultante de la previa">' +
    '<table class="tabla-resultante"><thead><tr>' +
    tabla.columnas.map((columna) => '<th scope="col">' +
      escapar(columna.nombre) +
      (columna.tipo ? ' <span class="tipo-columna">' +
        escapar(nombreTipo(columna.tipo)) + "</span>" : "") +
      "</th>").join("") + "</tr></thead><tbody>" +
    filas.map((fila) => "<tr>" + tabla.columnas.map((columna) => {
      const valor = fila[columna.nombre];
      const numero = typeof valor === "number" && Number.isFinite(valor);
      /* La fecha se ve como fecha (01/01/2023), como en el panel,
         no el texto ISO que guarda la tabla. */
      const fecha = columna.tipo === "fecha" || columna.tipo === "fecha_hora";
      return '<td' + (numero ? ' class="numero"' : "") + ">" +
        escapar(numero
          ? valor.toLocaleString("es-ES", { maximumFractionDigits: 4, useGrouping: "always" })
          : fecha ? formatearValorPanel(valor, columna, false)
          : valorCelda(valor)) + "</td>";
    }).join("") + "</tr>").join("") +
    "</tbody></table></div>";
  if (total > filas.length)
    html += '<p class="nota-mas-filas">Muestra etiquetada: ' +
      filas.length + " de " + total + " filas; al aplicar quedan " +
      "las " + total + ".</p>";
  return html;
}
function ecuacionPreviaBancoHtml(ecuacion) {
  if (!ecuacion || !(ecuacion.lineas || []).length) return "";
  return '<div class="banco-texto-resultado"><h4>' +
    escapar(ecuacion.titulo || "La ecuación en llano") + "</h4>" +
    ecuacion.lineas.map((linea) => "<p>" + escapar(linea) + "</p>").join("") +
    "</div>";
}
/* Sin R el banco queda en gris inerte y el editor no se abre, así
   que la previa en espera no se podría ver justo en el caso que
   describe. La ecuación en llano no necesita R: la de cada
   regresión ya guardada se lee en la zona de explicación sin R,
   fuera del gris y solo en lectura, con el motivo de la espera y
   sin contraste inventado. Se pide a la misma previa del editor,
   con los cables guardados; el gris no se levanta ni se habilita
   editar o ejecutar. */
let tokenEcuacionesSinR = 0;
let firmaEcuacionesSinREnCurso = "";
async function pintarEcuacionesSinR() {
  const zona = $("ecuaciones-sin-r");
  if (!zona) return;
  const regresiones = estado.bancoSinR && estado.proyectoId && estado.banco
    ? (estado.banco.piezas || []).filter((pieza) =>
        pieza.tipo === "regresion" && !pieza.sin_guardar)
    : [];
  if (!regresiones.length) {
    tokenEcuacionesSinR += 1;
    firmaEcuacionesSinREnCurso = "";
    zona.hidden = true;
    zona.innerHTML = "";
    return;
  }
  const firma = estado.proyectoId + "|" + regresiones.map((pieza) =>
    pieza.id + JSON.stringify(pieza.parametros || {})).join("|");
  if (firma === firmaEcuacionesSinREnCurso) return;
  firmaEcuacionesSinREnCurso = firma;
  const token = ++tokenEcuacionesSinR;
  const proyectoId = estado.proyectoId;
  const bloques = [];
  for (const pieza of regresiones) {
    let datos = null;
    try {
      datos = await apiJson(bancoUrl() + "/previa", "POST", {
        pieza: { id: pieza.id, tipo: pieza.tipo, nombre: pieza.nombre,
          parametros: pieza.parametros || {}, x: pieza.x, y: pieza.y,
          cables: ((estado.banco && estado.banco.cables) || [])
            .filter((cable) => cable.destino_id === pieza.id)
            .map((cable) => ({ id: cable.id,
              origen_id: cable.origen_id,
              puerto_origen: cable.puerto_origen,
              puerto_destino: cable.puerto_destino,
              salida: cable.salida || "correcta",
              modo: cable.modo || "copiar" })) },
      });
    } catch (error) {
      datos = { motivo: "La ecuación no se ha podido rehacer: " +
        error.message };
    }
    if (token !== tokenEcuacionesSinR || !estado.bancoSinR ||
        estado.proyectoId !== proyectoId) return;
    if (datos && datos.ecuacion) {
      bloques.push("<p><strong>«" + escapar(pieza.nombre) +
        "»</strong></p>" + ecuacionPreviaBancoHtml(datos.ecuacion) +
        (datos.motivo ? "<p>" + escapar(datos.motivo) + "</p>" : ""));
    } else if (datos && datos.motivo) {
      bloques.push("<p><strong>«" + escapar(pieza.nombre) +
        "»</strong>: " + escapar(datos.motivo) + "</p>");
    }
  }
  if (token !== tokenEcuacionesSinR) return;
  firmaEcuacionesSinREnCurso = "";
  zona.innerHTML = bloques.join("");
  zona.hidden = !bloques.length;
}
function pintarPreviaPiezaBanco(datos) {
  const seccion = $("previa-pieza-banco");
  const titulo = seccion.querySelector("h3");
  const resumen = $("previa-pieza-banco-resumen");
  const detalle = $("previa-pieza-banco-detalle");
  const aviso = $("previa-pieza-banco-aviso");
  titulo.textContent = datos && datos.grafico
    ? "Previa al pie — gráfico y su tabla exacta"
    : datos && datos.tabla
      ? "Previa al pie — tabla resultante"
      : "Previa al pie — resultado tal cual quedará";
  resumen.innerHTML = "<p><span class=\"todavia-previa\">" +
    "Todavía no se ha aplicado nada. Tu tabla no se toca; esto solo la lee.</span>" +
    (datos && datos.estado === "ok" && datos.tabla
      ? ' <span class="nota-sin-total">Sin total añadido por ' +
        "nosotros.</span>" : "") + "</p>";
  aviso.innerHTML = datos && datos.aviso_faltantes
    ? '<div class="aviso-previa-editor" role="note"><span ' +
      'aria-hidden="true">⚠</span><p>' +
      escapar(datos.aviso_faltantes) + "</p></div>" : "";
  if (!datos) { detalle.innerHTML = ""; return; }
  if (datos.estado !== "ok") {
    detalle.innerHTML = ecuacionPreviaBancoHtml(datos.ecuacion) +
      "<p>" + escapar(datos.motivo ||
      "La previa todavía no puede enseñar un resultado.") + "</p>";
    return;
  }
  let html = "";
  if (datos.texto)
    html += '<div class="banco-texto-resultado">' +
      textoResultadoHtml(datos.texto) + "</div>";
  html += ecuacionPreviaBancoHtml(datos.ecuacion);
  if (datos.grafico) html += graficoBancoHtml(datos.grafico);
  if (datos.tabla && (datos.tabla.columnas || []).length)
    html += (datos.grafico ? "<h4>Tabla exacta del gráfico</h4>" : "") +
      tablaPreviaBancoHtml(datos.tabla, datos.total_filas_tabla || 0);
  else if (datos.cifra && Object.keys(datos.cifra).length)
    html += '<dl class="banco-cifras">' +
      Object.entries(datos.cifra)
        .filter(([, valor]) => valor !== null && valor !== undefined)
        .map(([campo, valor]) => "<dt>" +
          escapar(etiquetaCifraBanco(campo)) + "</dt><dd>" +
          escapar(numeroBanco(valor, campo)) + "</dd>").join("") + "</dl>";
  detalle.innerHTML = html ||
    "<p>El resultado no trae tabla, cifra, gráfico ni texto que enseñar.</p>";
}
function programarPreviaPiezaBanco(probarCodigo) {
  const pieza = estado.bancoBorrador;
  if (!pieza || !$("dialogo-pieza-banco").open)
    return Promise.resolve(null);
  clearTimeout(estado.bancoPreviaTemporizador);
  const token = ++estado.bancoPreviaToken;
  const pedir = async () => {
    if (token !== estado.bancoPreviaToken || !estado.bancoBorrador)
      return null;
    const borrador = estado.bancoBorrador;
    try {
      const datos = await apiJson(bancoUrl() + "/previa", "POST", {
        pieza: { id: borrador.id, tipo: borrador.tipo,
          nombre: borrador.nombre, parametros: borrador.parametros || {},
          x: borrador.x, y: borrador.y,
          cables: ((estado.banco && estado.banco.cables) || [])
            .filter((cable) => cable.destino_id === borrador.id)
            .map((cable) => ({ id: cable.id,
              origen_id: cable.origen_id,
              puerto_origen: cable.puerto_origen,
              puerto_destino: cable.puerto_destino,
              salida: cable.salida || "correcta",
              modo: cable.modo || "copiar" })) },
        probar_codigo: Boolean(probarCodigo),
      });
      if (token !== estado.bancoPreviaToken ||
          !estado.bancoBorrador || estado.bancoBorrador.id !== borrador.id)
        return null;
      estado.bancoPreviaDatos = datos;
      /* Código probado y con error: ese código exacto no se aplica
         como si nada; al cambiarlo, el freno cae. Sin probar no hay
         freno: aplicar sin probar sigue siendo el flujo normal. */
      if (probarCodigo &&
          (borrador.tipo === "mi_codigo_r" ||
            codigoTocadoBorradorBanco(borrador))) {
        if (datos.estado === "error")
          estado.errorCodigoRBanco = {
            piezaId: borrador.id,
            codigo: String(
              (borrador.parametros || {}).codigo_r_editado || ""),
          };
        else if (datos.estado === "ok")
          estado.errorCodigoRBanco = null;
      }
      if (Array.isArray(datos.columnas_entrada))
        borrador.columnas_entrada = datos.columnas_entrada;
      if (Array.isArray(datos.entradas_tabla))
        borrador.entradas_tabla = datos.entradas_tabla;
      if (Array.isArray(datos.campos_cifra))
        borrador.campos_cifra = datos.campos_cifra;
      pintarPreviaPiezaBanco(datos);
      actualizarEditorPiezaBanco();
      if (datos.critico) {
        const firma = borrador.id + "|" + datos.columna_que_falta;
        if (estado.bancoCriticoMostrado !== firma) {
          estado.bancoCriticoMostrado = firma;
          interrumpirCritico({
            titulo: "✕ Esto rompe la lógica de esta pieza",
            roto: datos.motivo,
            noHecho: "No se ha aplicado nada y la mesa queda como " +
              "estaba, sin resultado a medias.",
            salir: "Vuelve y revisa: elige otra columna de la lista " +
              "o conecta en la mesa la tabla que la trae.",
            volverTexto: "Volver y revisar",
            focoRetorno: document.querySelector(
              "#pasos-pieza-banco .paso-editor-boton.ahora") ||
              $("cancelar-pieza-banco"),
          });
        }
      } else estado.bancoCriticoMostrado = "";
      return datos;
    } catch (error) {
      if (token !== estado.bancoPreviaToken) return null;
      pintarPreviaPiezaBanco({ estado: "error",
        motivo: "La previa no se ha podido rehacer: " + error.message });
      return null;
    }
  };
  if (probarCodigo) return pedir();
  return new Promise((resolver) => {
    estado.bancoPreviaTemporizador = setTimeout(
      () => resolver(pedir()), 350);
  });
}
function trasCambiarEditorPiezaBanco() {
  estado.bancoEditorTocado = true;
  actualizarEditorPiezaBanco();
  programarPreviaPiezaBanco(false);
}
async function abrirCodigoPiezaBanco() {
  const pieza = estado.bancoBorrador;
  if (!pieza) return;
  if (!estado.bancoPreviaDatos ||
      estado.bancoPreviaDatos.pieza_id !== pieza.id)
    await programarPreviaPiezaBanco(false);
  const datos = estado.bancoPreviaDatos &&
      estado.bancoPreviaDatos.pieza_id === pieza.id
    ? estado.bancoPreviaDatos.codigo_r : null;
  const texto = $("codigo-pieza-banco-texto");
  const editable = datos ? datos.editable
    : Boolean(bancoCatalogo(pieza.tipo).codigo_r_editable);
  texto.value = datos ? datos.codigo : "Cargando el código del borrador…";
  texto.readOnly = !editable;
  estado.bancoCodigoAlAbrir = texto.value;
  const enCuarentena = pieza.cuarentena &&
    !pieza.cuarentena.puede_ejecutar;
  $("dialogo-codigo-pieza-banco-estado").textContent = enCuarentena
    ? "Código importado en cuarentena: revísalo aquí y aprueba su " +
      "huella en el editor; no se ejecuta en previa, ni siquiera al " +
      "probarlo, hasta aplicar la aprobación."
    : datos
    ? (datos.tocado
        ? "Código tocado por ti, del borrador sin aplicar. Solo se " +
          "ejecuta al probarlo o al ejecutar la pieza."
        : "Código generado desde el borrador, sin aplicar nada. " +
          (editable
            ? "Si lo tocas y lo guardas aquí, queda como código tocado al aplicar el paso."
            : "Esta pieza lo enseña de solo lectura: no se edita aquí."))
    : "Pidiendo el código del borrador…";
  $("dialogo-codigo-pieza-banco-limites").textContent = editable
    ? "Entra una tabla en «datos» y sale «resultado», sin archivos, " +
      "red ni sistema. Tocar el código no lo ejecuta: la previa de " +
      "código tocado solo corre al probarla."
    : "Solo lectura declarado: esta pieza enseña su código R, pero " +
      "no se edita aquí porque su salida no es una tabla o cifra " +
      "del banco. Puedes copiarlo.";
  $("codigo-pieza-banco-guardar").hidden = !editable;
  $("codigo-pieza-banco-deshacer").hidden = !editable;
  $("codigo-pieza-banco-generado").hidden = !editable;
  const dialogo = $("dialogo-codigo-pieza-banco");
  if (!dialogo.open) dialogo.showModal();
  texto.focus({ preventScroll: true });
  texto.scrollTop = 0;
}
function cerrarCapaEditorBanco(idDialogo, idBoton) {
  const dialogo = $(idDialogo);
  if (dialogo.open) dialogo.close();
  const boton = $(idBoton);
  if (boton && !boton.hidden) boton.focus({ preventScroll: true });
}
function abrirAyudaPiezaBanco() {
  const pieza = estado.bancoBorrador;
  if (!pieza) return;
  const catalogo = bancoCatalogo(pieza.tipo);
  $("dialogo-ayuda-pieza-banco-titulo").textContent =
    "Ayuda completa · " + (catalogo.titulo || pieza.titulo || pieza.nombre);
  const salidas = (catalogo.salidas || [])
    .map((salida) => salida.tipo).join(", ");
  const criterio = criterioPiezaBancoHtml(pieza, catalogo);
  $("dialogo-ayuda-pieza-banco-cuerpo").innerHTML =
    "<h3>Qué hace</h3><p>" +
    escapar((catalogo.titulo || pieza.nombre) +
      (catalogo.descripcion ? ": " + catalogo.descripcion : "")) + ".</p>" +
    "<h3>Qué necesitas</h3>" +
    (criterio || "<p>La tabla que le entra por su cable en la mesa.</p>") +
    "<h3>Qué obtienes</h3><p>El resultado tal cual enseña la previa " +
    "del pie" + (salidas ? " (" + escapar(salidas) + ")" : "") +
    ", sin frase redactada ni total añadido: la frase vive en el " +
    "Dashboard y solo llega allí lo que envíes desde la mesa.</p>" +
    ((catalogo.avisos_interpretacion || []).length
      ? "<h3>Cómo leerlo</h3><ul>" +
        catalogo.avisos_interpretacion.map((aviso) =>
          "<li>" + escapar(aviso) + "</li>").join("") + "</ul>"
      : "");
  const dialogo = $("dialogo-ayuda-pieza-banco");
  if (!dialogo.open) dialogo.showModal();
  $("ayuda-pieza-banco-cerrar").focus({ preventScroll: true });
}
function pintarConfigBanco() {
  const zona = $("banco-config");
  const pieza = estado.bancoBorrador;
  if (!pieza) { zona.innerHTML = ""; return; }
  const parametros = pieza.parametros || {};
  let html = "" +
    campoBanco("Nombre en la tarjeta",
      '<input type="text" data-banco-param="__nombre" value="' +
      escapar(pieza.nombre) + '" maxlength="200">',
      "Tu nombre manda en la tarjeta; debajo se ve qué pieza es. " +
      "Sin tu nombre, se ve el de la pieza.");
  /* El criterio/método vive en «Ver ayuda completa», no
     duplicado en los parámetros; y sin R el editor ni se abre
así que aquí no va aviso de falta de R. */
  const catalogoPieza = bancoCatalogo(pieza.tipo);
  if (pieza.cuarentena && !pieza.cuarentena.puede_ejecutar) {
    html += '<div class="aviso-caja" role="alert"><strong>Código importado en cuarentena.</strong> ' +
      escapar(pieza.cuarentena.motivo || "") + " Huella SHA-256: <code>" +
      escapar(pieza.cuarentena.huella || "") + '</code><span class="fila-botones">' +
      '<button type="button" class="boton secundario" id="banco-aprobar-cuarentena">' +
      "He revisado este código: aprobar su huella</button></span>" +
      '<p class="ayuda">Al aprobar y guardar, solo esa huella exacta podrá ejecutarse. ' +
      "Si el código cambia, vuelve a cuarentena.</p></div>";
  }
  if (pieza.tipo === "elegir_tabla") {
    /* La tabla que entra se elige aquí, en su propia pieza:
       una salida de Trabajo, ya ejecutada, nunca una muestra. */
    const salidas = estado.banco.salidas || [];
    html += '<div class="campo" data-banco-info-tabla>' +
      '<span style="font-weight:600">¿Qué salida entra?</span>' +
      (salidas.length
        ? '<div class="lista-casillas">' + salidas.map((salida) =>
            '<label><input type="radio" name="banco-salida-entra" ' +
            'data-banco-param="salida_id" value="' + escapar(salida.id) +
            '"' + (parametros.salida_id === salida.id ? " checked" : "") +
            "> <span><strong>" + escapar(salida.nombre) + "</strong> · " +
            plural(salida.num_filas || 0, "fila", "filas") + " · " +
            escapar(estadoCortoSalida(salida)) + "</span></label>"
          ).join("") + "</div>"
        : '<p class="suave">Todavía no hay salidas: conecta una pieza ' +
          "<strong>Salida</strong> en «3 · Trabajo», ejecútala y vuelve " +
          "aquí a elegir su tabla.</p>") +
      '<p class="ayuda">Entra la tabla limpia ya ejecutada de esa ' +
      "salida; nunca una muestra. Al aplicar el paso, la pieza " +
      "pasa a llamarse como la salida elegida.</p></div>";
  } else if (pieza.tipo === "filtrar") {
    const operadores = [
      ["igual", "es igual a"], ["distinto", "es distinto de"],
      ["mayor", "es mayor que"], ["mayor_igual", "es mayor o igual que"],
      ["menor", "es menor que"], ["menor_igual", "es menor o igual que"],
      ["contiene", "contiene"], ["vacio", "está vacío"], ["no_vacio", "no está vacío"],
    ];
    html += campoBanco("Columna",
        '<select data-banco-param="columna">' + opcionesColumnasBanco(pieza, "columna") + "</select>") +
      campoBanco("Comparación",
        '<select data-banco-param="operador">' + operadores.map(([valor, texto]) =>
          '<option value="' + valor + '"' +
          ((parametros.operador || "igual") === valor ? " selected" : "") + ">" +
          texto + "</option>").join("") + "</select>") +
      campoBanco("Valor",
        '<input type="text" data-banco-param="valor" value="' +
        escapar(parametros.valor || "") + '" placeholder="Por ejemplo: 2026">');
  } else if (pieza.tipo === "agrupar_resumir") {
    /* Las medidas del antiguo formulario de informes, ahora pieza
       del banco: contar filas, máximo, mediana
       y demás, agrupando por uno o más campos. */
    /* Agrupar con cálculo en R: media, mediana, percentiles, media
       ponderada y porcentajes. Contar, sumar, mínimo, máximo,
       distintos, primero y último viven en Trabajo, en «Agrupar»;
       una medida clásica guardada de antes se sigue enseñando tal
       cual, marcada, y sigue calculando igual. */
    const medidas = [
      ["media", "Media"], ["mediana", "Mediana"],
      ["percentil_25", "Percentil 25 (valor bajo típico)"],
      ["percentil_75", "Percentil 75 (valor alto típico)"],
      ["percentil_90", "Percentil 90 (casi el máximo)"],
      ["media_ponderada", "Media ponderada (según otra columna)"],
      ["porcentaje", "Porcentaje de otra columna"],
      ["porcentaje_total", "Porcentaje del total"],
    ];
    const parametrosAgrupar = parametrosAgruparBanco(parametros);
    const medidaActual =
      { total: "sumar", cuenta: "contar" }[parametrosAgrupar.medida] ||
      parametrosAgrupar.medida || "media";
    if (!medidas.some(([v]) => v === medidaActual))
      medidas.push([medidaActual,
        ({ contar: "Contar filas", sumar: "Sumar", minimo: "Mínimo",
           maximo: "Máximo", distintos: "Contar valores distintos",
           primero: "Primer valor", ultimo: "Último valor" }[medidaActual] ||
          medidaActual) + " (guardada; ahora vive en Trabajo)"]);
    const camposActuales = Array.isArray(parametros.agrupar_campos) &&
        parametros.agrupar_campos.length
      ? parametros.agrupar_campos
      : (parametros.agrupar ? [parametros.agrupar] : []);
    const columnas = pieza.columnas_entrada || [];
    html += '<div class="campo"><span style="font-weight:600">' +
        "Agrupar por (uno o más campos, sin máximo)</span>" +
        '<div class="lista-casillas" id="banco-agrupar-campos">' +
        (columnas.length ? columnas.map((columna) =>
          '<label><input type="checkbox" data-banco-agrupar-campo value="' +
          escapar(columna.nombre) + '"' +
          (camposActuales.includes(columna.nombre) ? " checked" : "") + "> " +
          escapar(columna.nombre) + ' <span class="suave">(' +
          escapar(nombreTipo(columna.tipo)) + ")</span></label>").join("")
          : '<span class="suave">Conecta primero una tabla de entrada ' +
            "y aquí elegirás por qué columnas agrupar.</span>") +
        "</div></div>" +
      campoBanco("Qué quieres calcular",
        '<select data-banco-param="medida">' + medidas.map(([valor, texto]) =>
          '<option value="' + valor + '"' +
          (medidaActual === valor ? " selected" : "") + ">" +
          texto + "</option>").join("") + "</select>",
        "Media, mediana, percentiles, media ponderada y porcentaje " +
        "solo admiten columnas numéricas. Contar, sumar, mínimo, " +
        "máximo, distintos, primero y último están en Trabajo, en «Agrupar».") +
      campoBanco("Columna que quieres medir",
        '<select data-banco-param="campo_medida">' +
        opcionesColumnasBanco(pieza, "campo_medida") + "</select>",
        "La columna numérica de la que se calcula la media, la mediana o el percentil.") +
      campoBanco(medidaActual === "media_ponderada"
          ? "Columna que hace de peso" : "Respecto a qué columna",
        '<select data-banco-param="campo_base">' +
        opcionesColumnasBanco(pieza, "campo_base") + "</select>",
        "Solo para porcentaje de otra columna (coste respecto a " +
        "ventas) y media ponderada (precio medio según unidades).");
  } else if (pieza.tipo === "comparar_grupos") {
    html += campoBanco("Columna que separa los grupos",
        '<select data-banco-param="columna_grupo">' +
        opcionesColumnasBanco(pieza, "columna_grupo") + "</select>") +
      campoBanco("Columna numérica a comparar",
        '<select data-banco-param="columna_valor">' +
        opcionesColumnasBanco(pieza, "columna_valor") + "</select>") +
      campoBanco("Primer grupo (referencia)",
        '<input type="text" data-banco-param="grupo_a" list="banco-valores-grupo" value="' +
        escapar(parametros.grupo_a || "") + '" placeholder="Por ejemplo: Tienda">') +
      campoBanco("Segundo grupo",
        '<input type="text" data-banco-param="grupo_b" list="banco-valores-grupo" value="' +
        escapar(parametros.grupo_b || "") + '" placeholder="Por ejemplo: Online">') +
      '<datalist id="banco-valores-grupo">' +
      (pieza.valores_grupo || []).map((valor) =>
        '<option value="' + escapar(valor) + '">').join("") + "</datalist>" +
      campoBanco("Semilla (para tu código R si lo tocas)",
        '<input type="number" data-banco-param="semilla" min="0" ' +
        'max="2147483647" step="1" value="' +
        escapar(parametros.semilla ?? "20261213") + '">',
        "Visible y reproducible: misma semilla y mismos datos, mismo resultado.") +
      '<p class="suave">La diferencia es el segundo grupo menos el primero, ' +
      "con su tamaño del efecto (d de Cohen y g de Hedges). Se ejecuta " +
      "con R al pulsar «Ejecutar hasta aquí»; los supuestos se " +
      "comprueban antes y el valor p nunca es un veredicto.</p>";
  } else if (pieza.tipo === "descriptivos") {
    html += campoBanco("Columna numérica a describir",
        '<select data-banco-param="columna_valor">' +
        opcionesColumnasBanco(pieza, "columna_valor") + "</select>") +
      campoBanco("Separar por grupo (opcional)",
        '<select data-banco-param="columna_grupo">' +
        '<option value="">Sin separar: toda la tabla</option>' +
        opcionesColumnasBanco(pieza, "columna_grupo") + "</select>",
        "Media, mediana, desviación, cuartiles, atípicos contados y " +
        "asimetría, con ausentes reconciliados. Calcula en vivo en el " +
        "banco; sin R el banco queda en gris y no deja hacer nada.") +
      '<p class="suave">Su código R se puede tocar desde «Ver código R ' +
      'de esta pieza»: entra «datos» y sale «resultado».</p>';
  } else if (pieza.tipo === "frecuencias") {
    html += campoBanco("Columna de la que contar valores",
        '<select data-banco-param="columna">' +
        opcionesColumnasBanco(pieza, "columna") + "</select>",
        "Cuántas veces sale cada valor y qué proporción es, con los " +
        "ausentes contados como «sin valor». Calcula en vivo en el " +
        "banco; sin R el banco queda en gris y no deja hacer nada.");
  } else if (pieza.tipo === "contingencia") {
    const metodos = [
      ["auto", "Automático (recomendado)"],
      ["chi_cuadrado", "Chi-cuadrado"],
      ["fisher", "Fisher"],
    ];
    html += campoBanco("Columna de las filas",
        '<select data-banco-param="columna_filas">' +
        opcionesColumnasBanco(pieza, "columna_filas") + "</select>") +
      campoBanco("Columna de las columnas",
        '<select data-banco-param="columna_columnas">' +
        opcionesColumnasBanco(pieza, "columna_columnas") + "</select>") +
      campoBanco("Contraste",
        '<select data-banco-param="metodo">' + metodos.map(([valor, texto]) =>
          '<option value="' + valor + '"' +
          ((parametros.metodo || "auto") === valor ? " selected" : "") + ">" +
          texto + "</option>").join("") + "</select>",
        "Automático: Fisher en cruces 2x2 con esperado pequeño; si no, " +
        "chi-cuadrado. Los supuestos se comprueban antes y el valor p " +
        "nunca es un veredicto.") +
      campoBanco("Semilla (para el valor p simulado)",
        '<input type="number" data-banco-param="semilla" min="0" ' +
        'max="2147483647" step="1" value="' +
        escapar(parametros.semilla ?? "20261213") + '">',
        "Visible y reproducible: misma semilla y mismos datos, mismo p. " +
        "Se ejecuta con R al pulsar «Ejecutar hasta aquí»; sin R, el " +
        "banco queda en gris y no deja hacer nada, sin p inventado.");
  } else if (pieza.tipo === "correlacion") {
    const metodosCorr = [
      ["ambos", "Los dos (Pearson y Spearman)"],
      ["pearson", "Pearson (relación en línea recta)"],
      ["spearman", "Spearman (por rangos, extremos pesan menos)"],
    ];
    html += campoBanco("Primera columna numérica",
        '<select data-banco-param="columna_x">' +
        opcionesColumnasBanco(pieza, "columna_x") + "</select>") +
      campoBanco("Segunda columna numérica",
        '<select data-banco-param="columna_y">' +
        opcionesColumnasBanco(pieza, "columna_y") + "</select>") +
      campoBanco("Método",
        '<select data-banco-param="metodo">' + metodosCorr.map(([valor, texto]) =>
          '<option value="' + valor + '"' +
          ((parametros.metodo || "ambos") === valor ? " selected" : "") + ">" +
          texto + "</option>").join("") + "</select>",
        "El coeficiente y el n usado se calculan en la pieza; el " +
        "intervalo (Pearson) y el valor p los da R al ejecutar. Sin R " +
        "el banco queda en gris y no deja hacer nada, sin contraste inventado. " +
        "Correlación no es causa.") +
      campoBanco("Semilla (para tu código R si lo tocas)",
        '<input type="number" data-banco-param="semilla" min="0" ' +
        'max="2147483647" step="1" value="' +
        escapar(parametros.semilla ?? "20261213") + '">',
        "Visible y reproducible: misma semilla y mismos datos, mismo resultado.");
  } else if (pieza.tipo === "regresion") {
    const predictorasActuales = Array.isArray(parametros.columnas_predictoras)
      ? parametros.columnas_predictoras : [];
    const columnasReg = pieza.columnas_entrada || [];
    html += campoBanco("Columna que quieres explicar",
        '<select data-banco-param="columna_respuesta">' +
        opcionesColumnasBanco(pieza, "columna_respuesta") + "</select>") +
      '<div class="campo"><span style="font-weight:600">' +
        "Columnas que explican (una: simple; varias: múltiple)</span>" +
        '<div class="lista-casillas" id="banco-predictoras">' +
        (columnasReg.length ? columnasReg.map((columna) =>
          '<label><input type="checkbox" data-banco-predictora value="' +
          escapar(columna.nombre) + '"' +
          (predictorasActuales.includes(columna.nombre) ? " checked" : "") + "> " +
          escapar(columna.nombre) + ' <span class="suave">(' +
          escapar(nombreTipo(columna.tipo)) + ")</span></label>").join("")
          : '<span class="suave">Conecta primero una tabla de entrada ' +
            "y aquí elegirás qué columnas explican.</span>") +
        "</div></div>" +
      campoBanco("Semilla (para tu código R si lo tocas)",
        '<input type="number" data-banco-param="semilla" min="0" ' +
        'max="2147483647" step="1" value="' +
        escapar(parametros.semilla ?? "20261213") + '">',
        "Coeficientes, R² y residuos fila a fila se calculan en la " +
        "pieza; errores estándar y valores p los da R al ejecutar. " +
        "Sin R el banco queda en gris y no deja hacer nada. " +
        "Regresión no es causa.");
  } else if (pieza.tipo === "serie_temporal") {
    html += campoBanco("Columna del tiempo",
        '<select data-banco-param="columna_tiempo">' +
        opcionesColumnasBanco(pieza, "columna_tiempo") + "</select>",
        "Fecha o número que ordena; un valor por paso.") +
      campoBanco("Columna numérica de la serie",
        '<select data-banco-param="columna_valor">' +
        opcionesColumnasBanco(pieza, "columna_valor") + "</select>") +
      campoBanco("Periodo estacional",
        '<input type="number" data-banco-param="periodo_estacional" min="0" ' +
        'max="52" step="1" value="' +
        escapar(parametros.periodo_estacional ?? "12") + '">',
        "12 si tus pasos son meses, 7 si son días con patrón semanal, " +
        "0 si no hay estacionalidad. Hacen falta dos vueltas completas " +
        "para estimarla; si no, solo tendencia, declarado.") +
      campoBanco("Pasos de previsión",
        '<input type="number" data-banco-param="pasos_prevision" min="1" ' +
        'max="24" step="1" value="' +
        escapar(parametros.pasos_prevision ?? "3") + '">',
        "Previsión sencilla: tendencia y patrón estacional suponiendo " +
        "que siguen igual. No promete acierto.") +
      campoBanco("Ventana de la media móvil (0 = automática)",
        '<input type="number" data-banco-param="ventana_media_movil" min="0" ' +
        'max="51" step="1" value="' +
        escapar(parametros.ventana_media_movil ?? "0") + '">',
        "Media móvil centrada; los bordes quedan sin valor, declarado.") +
      campoBanco("Semilla (para tu código R si lo tocas)",
        '<input type="number" data-banco-param="semilla" min="0" ' +
        'max="2147483647" step="1" value="' +
        escapar(parametros.semilla ?? "20261213") + '">',
        "El intervalo de predicción lo da R al ejecutar; sin R, la " +
        "banco queda en gris y no deja hacer nada, sin intervalo inventado.");
  } else if (pieza.tipo === "grafico_investigacion") {
    const tiposInv = [
      ["dispersion_recta", "Dispersión con recta"],
      ["residuos", "Residuos (tras una regresión)"],
      ["histograma", "Histograma"],
      ["densidad", "Densidad (curva suavizada)"],
      ["caja_grupo", "Caja por grupo"],
      ["violin", "Violín por grupo (forma y caja dentro)"],
      ["serie_prevision", "Serie con previsión (tras «Prever una serie en el tiempo»)"],
    ];
    const tipoInv = parametros.tipo_investigacion || "dispersion_recta";
    html += campoBanco("Tipo de gráfico de investigación",
        '<select data-banco-param="tipo_investigacion">' + tiposInv.map(([valor, texto]) =>
          '<option value="' + valor + '"' +
          (tipoInv === valor ? " selected" : "") + ">" +
          texto + "</option>").join("") + "</select>",
        "Calcula en vivo en el banco, y su tabla exacta va siempre " +
        "junto al gráfico.") +
      campoBanco("Eje horizontal / tiempo / grupo",
        '<select data-banco-param="columna_x">' +
        opcionesColumnasBanco(pieza, "columna_x") + "</select>",
        "En residuos suele ser «ajustado»; en serie, la columna del tiempo.") +
      campoBanco("Eje vertical (número)",
        '<select data-banco-param="columna_y">' +
        opcionesColumnasBanco(pieza, "columna_y") + "</select>",
        "En histograma y densidad es la columna que quieres mirar; " +
        "en residuos, «residuo».") +
      campoBanco("Columna que separa los grupos (caja y violín por grupo)",
        '<select data-banco-param="columna_grupo">' +
        '<option value="">Sin separar</option>' +
        opcionesColumnasBanco(pieza, "columna_grupo") + "</select>") +
      campoBanco("Ancho del violín (solo violín por grupo)",
        '<select data-banco-param="ancho_violin">' +
        [["igual", "Igual para todos los grupos"],
         ["proporcional_n", "Proporcional a cuántas filas tiene cada grupo"]]
          .map(([valor, texto]) =>
            '<option value="' + valor + '"' +
            ((parametros.ancho_violin || "igual") === valor ? " selected" : "") +
            ">" + texto + "</option>").join("") + "</select>",
        "Con ancho igual se comparan las formas; proporcional enseña " +
        "también qué grupo pesa más en filas.") +
      campoBanco("Columna de previsión (serie con previsión)",
        '<select data-banco-param="columna_prevision">' +
        '<option value="">Sin previsión</option>' +
        opcionesColumnasBanco(pieza, "columna_prevision") + "</select>",
        "Tras «Prever una serie en el tiempo» suele ser «previsión», con su banda " +
        "«intervalo mínimo» y «intervalo máximo».") +
      campoBanco("Intervalo mínimo (opcional)",
        '<select data-banco-param="columna_intervalo_min">' +
        '<option value="">Sin banda</option>' +
        opcionesColumnasBanco(pieza, "columna_intervalo_min") + "</select>") +
      campoBanco("Intervalo máximo (opcional)",
        '<select data-banco-param="columna_intervalo_max">' +
        '<option value="">Sin banda</option>' +
        opcionesColumnasBanco(pieza, "columna_intervalo_max") + "</select>") +
      campoBanco("Intervalos del histograma (0 = automáticos)",
        '<input type="number" data-banco-param="intervalos" min="0" ' +
        'max="50" step="1" value="' +
        escapar(parametros.intervalos ?? "0") + '">');
  } else if (pieza.tipo === "mi_codigo_r") {
    /* Como «Mi código Python»: el código se
       escribe aquí, en su ventana de edición, al crear o editar la
       pieza, sin tener que conectarla primero ni ir a otro apartado.
       La plantilla llega del servidor (misma que ejecuta el banco);
       guardar la plantilla tal cual deja la pieza con la plantilla. */
    const plantillaR = estado.bancoPlantillaCodigoR &&
        estado.bancoPlantillaCodigoR.pieza_id === pieza.id
      ? estado.bancoPlantillaCodigoR : null;
    const codigoGuardado = parametros.codigo_r_editado || "";
    const codigoEditor = codigoGuardado ||
      (plantillaR ? plantillaR.codigo : "");
    const esPlantilla = !codigoGuardado ||
      (plantillaR && codigoGuardado.trim() === plantillaR.codigo.trim());
    html += '<div class="aviso-avanzado" role="note"><strong>Paso ' +
      "avanzado · Mi código R.</strong> Es tu código R desde cero: " +
      "entra una tabla en «datos» y debe salir «resultado» (tabla o " +
      "cifra). Sin archivos, red ni sistema; solo se ejecuta cuando " +
      "pulsas ejecutar.</div>" +
      campoBanco("Tu código R",
        '<textarea class="banco-codigo" id="banco-editor-codigo-r" ' +
        'data-banco-param="codigo_r_editado" rows="12" spellcheck="false" ' +
        'aria-describedby="banco-editor-codigo-estado">' +
        escapar(codigoEditor) + "</textarea>",
        "Escríbelo aquí mismo, antes o después de conectar una tabla " +
        "de entrada. Al guardar queda en la pieza; solo se ejecuta " +
        "cuando pulsas ejecutar.") +
      '<p class="suave" id="banco-editor-codigo-estado" role="status">' +
      (esPlantilla
        ? "Estás viendo la plantilla: tal cual devuelve la tabla sin " +
          "tocar. Escribe tu código encima y guarda."
        : "Estás viendo tu código guardado. «Deshacer» vuelve a él " +
          "si cambias algo en esta ventana, y «Volver a la plantilla» " +
          "lo sustituye por la plantilla.") + "</p>" +
      '<div class="fila-botones">' +
      '<button type="button" class="boton secundario" ' +
      'id="banco-editor-deshacer-codigo">Deshacer</button>' +
      '<button type="button" class="boton secundario" ' +
      'id="banco-editor-plantilla-codigo">Volver a la plantilla</button>' +
      '<button type="button" class="boton secundario" ' +
      'id="banco-editor-copiar-codigo">Copiar código R</button></div>' +
      (plantillaR && plantillaR.limites
        ? '<p class="suave">' + escapar(plantillaR.limites) + "</p>" : "") +
      campoBanco("Semilla (para tu código R)",
        '<input type="number" data-banco-param="semilla" min="0" ' +
        'max="2147483647" step="1" value="' +
        escapar(parametros.semilla ?? "20261213") + '">',
        "Visible y reproducible: misma semilla y mismos datos, mismo resultado.") +
      '<p class="suave">La tabla de entrada se conecta con un cable ' +
      "en la mesa, fuera de esta ventana.</p>";
  } else if ((catalogoPieza.campos || []).length) {
    if (catalogoPieza.estado_cobertura === "no_disponible_hasta_fijar") {
      html += '<div class="aviso-caja" role="note">No disponible hasta fijar el paquete ' +
        escapar(catalogoPieza.paquete || "") + ' como binario oficial CRAN con versión ' +
        "y huella SHA-256 en el catálogo cerrado. No se compila en tu equipo ni se " +
        "finge el cálculo; el código R ya se puede ver.</div>";
    }
    if (catalogoPieza.estado_cobertura === "comodin_declarado") {
      html += '<div class="aviso-caja" role="note">Comodín declarado: caso muy ' +
        "específico sin cobertura guiada. Se abre por «Mi código R» con el ejemplo " +
        "comentado de esta entrada.</div>";
    }
    for (const campo of catalogoPieza.campos) {
      const actual = parametros[campo.clave] ?? campo.defecto ?? "";
      if (campo.tipo === "columna") {
        html += campoBanco(campo.etiqueta,
          '<select data-banco-param="' + escapar(campo.clave) + '">' +
          (campo.requerido ? "" : '<option value="">Sin elegir (opcional)</option>') +
          opcionesColumnasBanco(pieza, campo.clave) + "</select>", campo.ayuda);
      } else if (campo.tipo === "columnas") {
        const elegidas = Array.isArray(actual) ? actual : [];
        /* Solo las columnas de la entrada de este campo; la elegida
           que ya no está en su entrada sigue marcada como guardada. */
        const columnasCampo = columnasDeCampoBanco(pieza, campo.clave).columnas;
        const guardadasFuera = elegidas.filter((nombre) =>
          !columnasCampo.some((columna) => columna.nombre === nombre));
        html += '<div class="campo"><span style="font-weight:600">' +
          escapar(campo.etiqueta) + '</span><div class="lista-casillas">' +
          (columnasCampo.length || guardadasFuera.length
            ? columnasCampo.map((columna) =>
              '<label><input type="checkbox" data-banco-campo-columnas="' +
              escapar(campo.clave) + '" value="' + escapar(columna.nombre) + '"' +
              (elegidas.includes(columna.nombre) ? " checked" : "") + "> " +
              escapar(columna.nombre) + "</label>").join("") +
              guardadasFuera.map((nombre) =>
              '<label><input type="checkbox" data-banco-campo-columnas="' +
              escapar(campo.clave) + '" value="' + escapar(nombre) +
              '" checked> ' + escapar(nombre) + " (guardada)</label>").join("")
            : '<span class="suave">Conecta primero una tabla de entrada.</span>') +
          '</div><p class="ayuda">' + escapar(campo.ayuda || "") + "</p></div>";
      } else if (campo.tipo === "seleccion") {
        html += campoBanco(campo.etiqueta,
          '<select data-banco-param="' + escapar(campo.clave) + '">' +
          (campo.opciones || []).map((opcion) => {
            const valor = typeof opcion === "object" ? opcion.valor : opcion;
            const texto = typeof opcion === "object" ? (opcion.etiqueta || opcion.valor) : opcion;
            return '<option value="' + escapar(valor) + '"' +
              (String(actual) === String(valor) ? " selected" : "") + ">" +
              escapar(texto) + "</option>";
          }).join("") + "</select>", campo.ayuda);
      } else {
        html += campoBanco(campo.etiqueta,
          '<input type="' + (campo.tipo === "numero" ? "number" : "text") +
          '" data-banco-param="' + escapar(campo.clave) + '" value="' +
          escapar(actual) + '">', campo.ayuda);
      }
    }
    /* Cómo leerlo vive en «Ver ayuda completa», sin duplicar. */
    html += campoBanco("Semilla (para tu código R si lo tocas)",
      '<input type="number" data-banco-param="semilla" min="0" max="2147483647" step="1" value="' +
      escapar(parametros.semilla ?? "20261213") + '">',
      pieza.tipo === "palabras_repetidas"
        ? "Visible y reproducible. Esta pieza calcula en vivo en el " +
          "banco; sin R el banco queda en gris y no deja hacer nada, " +
          "y su código R solo se ejecuta si lo tocas."
        : "Visible y reproducible. Se ejecuta con R al pulsar ejecutar; sin R queda en espera, con el enlace oficial de la última versión de R y «Comprobar R».");
  } else if (pieza.tipo === "grafico") {
    const tipos = [
      ["barras", "Barras"],
      ["barras_horizontales", "Barras horizontales"],
      ["barras_apiladas", "Barras apiladas (con grupo)"],
      ["barras_agrupadas", "Barras agrupadas (con grupo)"],
      ["linea", "Línea"],
      ["area", "Área"],
      ["dispersion", "Dispersión"],
      ["tarta", "Tarta (porciones)"],
      ["rosquilla", "Rosquilla (porciones con hueco)"],
      ["piramide", "Pirámide (dos grupos por tramo)"],
      ["embudo", "Embudo (pasos y conversión)"],
      ["cascada", "Cascada (subidas, bajadas y acumulado)"],
      ["mapa_calor", "Mapa de calor (categoría × grupo)"],
    ];
    const tipoGrafico = parametros.tipo_grafico || "barras";
    html += campoBanco("Tipo de gráfico",
        '<select data-banco-param="tipo_grafico">' + tipos.map(([valor, texto]) =>
          '<option value="' + valor + '"' +
          (tipoGrafico === valor ? " selected" : "") + ">" +
          texto + "</option>").join("") + "</select>",
        "Calcula en vivo en el banco, y su tabla exacta va siempre " +
        "junto al gráfico.") +
      campoBanco("Categoría / eje horizontal / tramo",
        '<select data-banco-param="columna_x">' + opcionesColumnasBanco(pieza, "columna_x") + "</select>",
        "En dispersión debe ser número; en pirámide son los tramos " +
        "(por ejemplo, tramos de edad); en embudo y cascada, los pasos " +
        "en el orden que llegan.") +
      campoBanco("Valor (eje vertical, número)",
        '<select data-banco-param="columna_y">' + opcionesColumnasBanco(pieza, "columna_y") + "</select>",
        "La tabla exacta va siempre junto al gráfico.") +
      campoBanco("Columna que separa los grupos (pirámide, mapa de calor, apiladas y agrupadas)",
        '<select data-banco-param="columna_grupo">' +
        '<option value="">Sin separar</option>' +
        opcionesColumnasBanco(pieza, "columna_grupo") + "</select>",
        "La pirámide enfrenta exactamente dos grupos; el mapa de " +
        "calor y las barras apiladas/agrupadas cruzan categoría con grupo.") +
      campoBanco("Corte de «Otras» en % (tarta y rosquilla)",
        '<input type="text" inputmode="decimal" data-banco-param="umbral_otras_pct" value="' +
        escapar(parametros.umbral_otras_pct ?? "") + '" placeholder="0">',
        "Las porciones por debajo de este porcentaje se juntan en " +
        "«Otras». Vacío o 0 = sin juntar ninguna.") +
      campoBanco("Pirámide en (solo pirámide)",
        '<select data-banco-param="piramide_en">' +
        [["conteo", "Conteo (cuántos hay en cada tramo)"],
         ["porcentaje", "Porcentaje del total"]].map(([valor, texto]) =>
          '<option value="' + valor + '"' +
          ((parametros.piramide_en || "conteo") === valor ? " selected" : "") +
          ">" + texto + "</option>").join("") + "</select>") +
      campoBanco("Orden de los tramos (solo pirámide)",
        '<select data-banco-param="orden_tramos">' +
        [["como_llegan", "Como llegan en la tabla"],
         ["de_menor_a_mayor", "De menor a mayor"]].map(([valor, texto]) =>
          '<option value="' + valor + '"' +
          ((parametros.orden_tramos || "como_llegan") === valor ? " selected" : "") +
          ">" + texto + "</option>").join("") + "</select>");
  } else if (pieza.tipo === "texto_huecos") {
    html += campoBanco("Texto con huecos",
      '<textarea data-banco-param="plantilla" rows="3">' +
      escapar(parametros.plantilla || "") + "</textarea>",
      "Escribe huecos entre llaves, por ejemplo «subió un {x} %», y di abajo qué cifra va en cada uno.");
    const huecos = [...String(parametros.plantilla || "")
      .matchAll(/\{([A-Za-z_][A-Za-z0-9_]*)\}/g)].map((m) => m[1]);
    const asignados = {};
    for (const hueco of parametros.huecos || []) asignados[hueco.nombre] = hueco;
    for (const nombre of [...new Set(huecos)]) {
      const asignado = asignados[nombre] || {};
      const opciones = (pieza.campos_cifra || []).flatMap((origen) =>
        (origen.campos || []).map((campo) => ({
          valor: origen.origen_id + "|" + campo,
          texto: origen.nombre + " · " + campo,
        })));
      html += campoBanco("Cifra para {" + nombre + "}",
        '<select data-banco-hueco="' + escapar(nombre) + '">' +
        '<option value="">Elige una cifra conectada…</option>' +
        opciones.map((opcion) =>
          '<option value="' + escapar(opcion.valor) + '"' +
          (opcion.valor === (asignado.origen_id + "|" + asignado.campo)
            ? " selected" : "") + ">" + escapar(opcion.texto) + "</option>").join("") +
        "</select>");
    }
  }
  /* Sin salida en la ventana: conectar sigue en la mesa
     (arrastre, pastilla «→ Conectar», lista accesible y menú). */
  zona.innerHTML = html;
  montarEditorPiezaBanco(zona, pieza);
  validarCamposBanco(zona, pieza);
  const editorCodigoR = zona.querySelector("#banco-editor-codigo-r");
  if (editorCodigoR) {
    const plantillaR = estado.bancoPlantillaCodigoR &&
        estado.bancoPlantillaCodigoR.pieza_id === pieza.id
      ? estado.bancoPlantillaCodigoR : null;
    const sincronizarCodigoR = () => {
      const valor = editorCodigoR.value;
      pieza.parametros = { ...(pieza.parametros || {}),
        codigo_r_editado: plantillaR &&
            valor.trim() === plantillaR.codigo.trim() ? "" : valor };
    };
    editorCodigoR.addEventListener("input", () => {
      sincronizarCodigoR();
      trasCambiarEditorPiezaBanco();
    });
    const deshacerCodigo = zona.querySelector("#banco-editor-deshacer-codigo");
    if (deshacerCodigo) deshacerCodigo.addEventListener("click", () => {
      const original = bancoPieza(pieza.id);
      const guardado = original
        ? (original.parametros || {}).codigo_r_editado || "" : "";
      editorCodigoR.value = guardado || (plantillaR ? plantillaR.codigo : "");
      sincronizarCodigoR();
      trasCambiarEditorPiezaBanco();
      editorCodigoR.focus();
      anunciar("Cambios de código de esta ventana deshechos.");
    });
    const volverPlantilla = zona.querySelector("#banco-editor-plantilla-codigo");
    if (volverPlantilla) volverPlantilla.addEventListener("click", () => {
      if (plantillaR) editorCodigoR.value = plantillaR.codigo;
      sincronizarCodigoR();
      trasCambiarEditorPiezaBanco();
      editorCodigoR.focus();
      anunciar("De vuelta a la plantilla de tu código R. Aplica el paso para quedártela.");
    });
    const copiarCodigo = zona.querySelector("#banco-editor-copiar-codigo");
    if (copiarCodigo) copiarCodigo.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(editorCodigoR.value);
        mensaje("mensaje-pieza-banco", "Código R copiado.", "exito");
      } catch (error) {
        editorCodigoR.select();
        mensaje("mensaje-pieza-banco",
          "Código R seleccionado: cópialo con Ctrl+C.", "aviso-msg");
      }
    });
  }
  zona.querySelectorAll("[data-banco-param]").forEach((control) =>
    control.addEventListener("input", () => {
      const clave = control.dataset.bancoParam;
      if (clave === "__nombre") pieza.nombre = control.value;
      else if (clave !== "codigo_r_editado") {
        pieza.parametros = { ...(pieza.parametros || {}), [clave]: control.value };
        sincronizarPrimeraMedidaBanco(pieza, clave, control.value);
      }
      trasCambiarEditorPiezaBanco();
    }));
  zona.querySelectorAll("[data-banco-param]").forEach((control) =>
    control.addEventListener("change", () => {
      control.dataset.tocado = "1";
      const clave = control.dataset.bancoParam;
      if (clave === "__nombre") pieza.nombre = control.value;
      else if (clave === "codigo_r_editado") {
        const plantillaR = estado.bancoPlantillaCodigoR &&
            estado.bancoPlantillaCodigoR.pieza_id === pieza.id
          ? estado.bancoPlantillaCodigoR : null;
        pieza.parametros = { ...(pieza.parametros || {}),
          codigo_r_editado: plantillaR &&
              control.value.trim() === plantillaR.codigo.trim()
            ? "" : control.value };
      }
      else {
        pieza.parametros = { ...(pieza.parametros || {}), [clave]: control.value };
        sincronizarPrimeraMedidaBanco(pieza, clave, control.value);
      }
      if (clave === "medida") {
        /* Repinta para la etiqueta de la columna base, conservando
           lo tocado y el foco en el selector de medida. */
        pintarConfigBanco();
        const selector = zona.querySelector('[data-banco-param="medida"]');
        if (selector) { selector.dataset.tocado = "1"; selector.focus(); }
        /* Y la previa se rehace con la medida nueva: al pasar a
           contar no sigue enseñando «total de importe». */
        trasCambiarEditorPiezaBanco();
        return;
      }
      trasCambiarEditorPiezaBanco();
    }));
  zona.querySelectorAll("[data-banco-agrupar-campo]").forEach((control) =>
    control.addEventListener("change", () => {
      const campos = Array.from(
        zona.querySelectorAll("[data-banco-agrupar-campo]:checked"))
        .map((casilla) => casilla.value);
      pieza.parametros = { ...(pieza.parametros || {}),
        agrupar_campos: campos, agrupar: campos[0] || "" };
      trasCambiarEditorPiezaBanco();
    }));
  zona.querySelectorAll("[data-banco-predictora]").forEach((control) =>
    control.addEventListener("change", () => {
      const campos = Array.from(
        zona.querySelectorAll("[data-banco-predictora]:checked"))
        .map((casilla) => casilla.value);
      pieza.parametros = { ...(pieza.parametros || {}),
        columnas_predictoras: campos };
      trasCambiarEditorPiezaBanco();
    }));
  zona.querySelectorAll("[data-banco-campo-columnas]").forEach((control) =>
    control.addEventListener("change", () => {
      const clave = control.dataset.bancoCampoColumnas;
      const campos = Array.from(zona.querySelectorAll(
        '[data-banco-campo-columnas="' + CSS.escape(clave) + '"]:checked'))
        .map((casilla) => casilla.value);
      pieza.parametros = { ...(pieza.parametros || {}), [clave]: campos };
      trasCambiarEditorPiezaBanco();
    }));
  const botonCuarentena = zona.querySelector("#banco-aprobar-cuarentena");
  if (botonCuarentena) botonCuarentena.addEventListener("click", () => {
    pieza.parametros = { ...(pieza.parametros || {}),
      aprobar_codigo_huella: pieza.cuarentena.huella };
    botonCuarentena.textContent = "Huella aprobada: aplica el paso para quedártela";
    botonCuarentena.disabled = true;
    trasCambiarEditorPiezaBanco();
  });
  zona.querySelectorAll("[data-banco-hueco]").forEach((control) =>
    control.addEventListener("change", () => {
      const [origenId, campo] = String(control.value).split("|");
      const huecos = (pieza.parametros.huecos || [])
        .filter((hueco) => hueco.nombre !== control.dataset.bancoHueco);
      if (origenId && campo) {
        huecos.push({ nombre: control.dataset.bancoHueco, campo, origen_id: origenId });
      }
      pieza.parametros = { ...(pieza.parametros || {}), huecos };
      trasCambiarEditorPiezaBanco();
    }));
}
/* Ventana «Editar pieza» como «Editar paso»:
   borrador hasta Guardar, clic fuera cierra, Escape y Cancelar
   igual, y con cambios sin guardar se pregunta antes de tirarlos.
   Solo se guarda completo: la pieza queda «Sin
   configurar», neutra y con palabras, hasta terminarla. */
function fotoFormularioPiezaBanco() {
  return [...$("dialogo-pieza-banco")
    .querySelectorAll("input:not([data-buscar-columnas]),select,textarea")]
    .map((campo) =>
      campo.type === "checkbox" || campo.type === "radio"
        ? (campo.checked ? "1" : "0")
        : campo.value).join("\u0001");
}
function codigoBorradorDifiereBanco() {
  /* El código tocado guardado en el borrador desde «Ver código R»
     no vive en ningún campo del formulario: sin esta comparación,
     cancelar lo tiraba en silencio. */
  const borrador = estado.bancoBorrador;
  if (!borrador) return false;
  const original = bancoPieza(borrador.id);
  const antes = original
    ? String((original.parametros || {}).codigo_r_editado || "") : "";
  const ahora = String((borrador.parametros || {}).codigo_r_editado || "");
  return ahora !== antes;
}
function codigoTocadoEnBorradorBanco() {
  const borrador = estado.bancoBorrador;
  if (!borrador) return false;
  const original = bancoPieza(borrador.id);
  const antes = original
    ? String((original.parametros || {}).codigo_r_editado || "") : "";
  const ahora = String((borrador.parametros || {}).codigo_r_editado || "");
  return Boolean(ahora) && ahora !== antes;
}
function hayCambiosSinGuardarPiezaBanco() {
  return estado.bancoFotoFormulario !== null &&
    (fotoFormularioPiezaBanco() !== estado.bancoFotoFormulario ||
      codigoBorradorDifiereBanco());
}
async function abrirEditorPiezaBanco(piezaId) {
  if (bancoBloqueadoSinR()) return;
  const pieza = bancoPieza(piezaId);
  if (!pieza) return;
  seleccionarPiezaBanco(piezaId);
  estado.bancoBorrador = JSON.parse(JSON.stringify(pieza));
  estado.errorCodigoRBanco = null;
  estado.bancoEditorTocado = false;
  estado.bancoPreviaDatos = null;
  estado.bancoCriticoMostrado = "";
  estado.bancoPasoActual = 0;
  if (pieza.tipo === "mi_codigo_r" && pieza.sin_guardar) {
    estado.bancoPlantillaCodigoR = { pieza_id: piezaId,
      codigo: "# Paso avanzado · Mi código R\n" +
        "# Entra una tabla en «datos» y debe salir «resultado».\n" +
        "resultado <- datos\n", limites: "" };
  } else if (pieza.tipo === "mi_codigo_r") {
    /* La plantilla se pide antes de pintar: el editor nace con el
       código dentro, sin conectar nada primero. */
    try {
      const datos = await api(bancoUrl() + "/piezas/" +
        encodeURIComponent(piezaId) + "/codigo-r");
      estado.bancoPlantillaCodigoR = { pieza_id: piezaId,
        codigo: datos.codigo_generado || datos.codigo || "",
        limites: datos.limites || "" };
    } catch (error) {
      estado.bancoPlantillaCodigoR = { pieza_id: piezaId,
        codigo: "# Paso avanzado · Mi código R\n" +
          "# Entra una tabla en «datos» y debe salir «resultado».\n" +
          "resultado <- datos\n", limites: "" };
    }
    if (!estado.bancoBorrador || estado.bancoBorrador.id !== piezaId) return;
  }
  if (pieza.sin_guardar) {
    /* Columnas que le entran por su cable local, desde la previa
       del borrador sin guardar nada en el proyecto. */
    try {
      const datos = await apiJson(bancoUrl() + "/previa", "POST", {
        pieza: { id: pieza.id, tipo: pieza.tipo, nombre: pieza.nombre,
          parametros: pieza.parametros || {}, x: pieza.x, y: pieza.y,
          cables: ((estado.banco && estado.banco.cables) || [])
            .filter((cable) => cable.destino_id === pieza.id)
            .map((cable) => ({ id: cable.id,
              origen_id: cable.origen_id,
              puerto_origen: cable.puerto_origen,
              puerto_destino: cable.puerto_destino,
              salida: cable.salida || "correcta",
              modo: cable.modo || "copiar" })) },
        probar_codigo: false,
      });
      if (!estado.bancoBorrador || estado.bancoBorrador.id !== piezaId)
        return;
      estado.bancoBorrador.columnas_entrada =
        datos.columnas_entrada || [];
      estado.bancoBorrador.entradas_tabla =
        datos.entradas_tabla || [];
      estado.bancoBorrador.campos_cifra = datos.campos_cifra || [];
      estado.bancoPreviaDatos = datos;
    } catch (error) { /* la previa del pie lo dira en llano */ }
  }
  pintarConfigBanco();
  const catalogo = bancoCatalogo(pieza.tipo);
  $("dialogo-pieza-banco-titulo").textContent =
    catalogo.titulo || pieza.titulo || pieza.nombre;
  $("dialogo-pieza-banco-ayuda-breve").textContent =
    pieza.tipo === "agrupar_resumir"
      ? "Junta las filas por las columnas que elijas y calcula la " +
        "medida. Ayuda breve siempre; la completa, al pedirla."
      : ((catalogo.descripcion || "").replace(/\.+\s*$/, "") +
         ". Ayuda breve siempre; la completa, al pedirla.");
  const cablesEntrada = ((estado.banco && estado.banco.cables) || [])
    .filter((cable) => cable.destino_id === pieza.id);
  const origenes = cablesEntrada.map((cable) => {
    const origen = bancoPieza(cable.origen_id);
    return origen ? "«" + origen.nombre + "»" : "";
  }).filter(Boolean);
  $("dialogo-pieza-banco-estado").textContent = pieza.sin_guardar
    ? "Pieza nueva sin guardar todavía: solo se guarda en el " +
      "proyecto al aplicar el paso completo; si cancelas, sigue en " +
      "la mesa sin guardar y no queda nada a medias."
    : pieza.tipo === "elegir_tabla"
      ? "Elige qué salida de Trabajo entra por esta pieza."
      : origenes.length
        ? "Entra de " + origenes.join(", ") +
          ". Conectar se hace en la mesa, fuera de esta ventana."
        : "Sin entrada conectada todavía: se conecta en la mesa, " +
          "fuera de esta ventana.";
  mensaje("mensaje-pieza-banco", "", "exito");
  pintarPreviaPiezaBanco({ estado: "cargando",
    motivo: "Rehaciendo la previa con el borrador…" });
  estado.bancoFotoFormulario = fotoFormularioPiezaBanco();
  const dialogo = $("dialogo-pieza-banco");
  if (!dialogo.open) dialogo.showModal();
  const faltas = faltasPiezaBanco(estado.bancoBorrador);
  const primera = (estado.bancoPasosEditor || []).findIndex((paso) =>
    faltas.some((falta) => falta.clave === paso.clave));
  mostrarPasoPiezaBanco(primera >= 0 ? primera : 0, false);
  actualizarEditorPiezaBanco();
  programarPreviaPiezaBanco(false);
  const seccion = (estado.bancoPasosEditor[estado.bancoPasoActual] || {})
    .seccion;
  const campo = pieza.tipo === "mi_codigo_r"
    ? $("banco-config").querySelector("#banco-editor-codigo-r")
    : seccion && seccion.querySelector(
        "[data-buscar-columnas], select:not(.oculto-columna), " +
        "textarea, input:not([type=hidden])");
  if (campo) campo.focus({ preventScroll: true });
}
function cerrarEditorPiezaBancoSinAviso() {
  estado.bancoFotoFormulario = null;
  estado.bancoBorrador = null;
  estado.bancoPreviaToken += 1;
  clearTimeout(estado.bancoPreviaTemporizador);
  if ($("dialogo-pieza-banco").open) $("dialogo-pieza-banco").close();
}
async function intentarCerrarEditorPiezaBanco() {
  const pieza = estado.bancoBorrador;
  const esNueva = Boolean(pieza && pieza.sin_guardar);
  if (hayCambiosSinGuardarPiezaBanco()) {
    if (!await confirmarCapa({
        titulo: "¿Cerrar sin guardar?",
        texto: (codigoTocadoEnBorradorBanco()
          ? "Tienes código tocado sin guardar en el borrador de «"
          : "Tienes cambios sin guardar en «") +
          (pieza ? pieza.nombre : "esta pieza") + "». Si cierras " +
          (esNueva
            ? "ahora, los cambios de esta ventana se tiran y la pieza " +
              "nueva sigue en la mesa, sin guardar todavía."
            : "ahora, se tiran y queda como estaba."),
        aceptar: "Cerrar sin guardar", neutro: true,
        cancelar: "Seguir editando",
        focoRetorno: $("cancelar-pieza-banco") })) return false;
  }
  cerrarEditorPiezaBancoSinAviso();
  if (esNueva) {
    /* Cancelar no retira la pieza: queda en la mesa como borrador
       sin guardar, lista para conectarla con un cable y aplicar su
       paso cuando toque. Quitarla es «Quitar pieza» o Suprimir. */
    pintarBanco();
    mensaje("mensaje-banco",
      "La pieza nueva sigue en la mesa, sin guardar todavía: " +
      "conéctala con un cable, ábrela y aplica el paso completo " +
      "cuando quieras.", "aviso-msg");
  }
  return true;
}
function aplicarBorradorPiezaBanco() {
  const borrador = estado.bancoBorrador;
  if (!borrador) return null;
  const editorCodigoR = $("banco-config")
    .querySelector("#banco-editor-codigo-r");
  if (editorCodigoR && borrador.tipo === "mi_codigo_r") {
    const plantillaR = estado.bancoPlantillaCodigoR &&
        estado.bancoPlantillaCodigoR.pieza_id === borrador.id
      ? estado.bancoPlantillaCodigoR : null;
    borrador.parametros = { ...(borrador.parametros || {}),
      codigo_r_editado: plantillaR &&
          editorCodigoR.value.trim() === plantillaR.codigo.trim()
        ? "" : editorCodigoR.value };
  }
  const pieza = bancoPieza(borrador.id);
  if (!pieza) return null;
  pieza.nombre = nombreAlAplicarBanco(pieza, borrador.nombre);
  pieza.parametros = borrador.parametros || {};
  return pieza;
}
async function guardarEditorPiezaBanco() {
  const borrador = estado.bancoBorrador;
  if (!borrador) return;
  /* Solo completo: a medias no se aplica ni se guarda. */
  const faltas = faltasPiezaBanco(borrador);
  if (faltas.length) {
    estado.bancoEditorTocado = true;
    actualizarEditorPiezaBanco();
    mensaje("mensaje-pieza-banco",
      "Falta completar el paso: " + faltas[0].texto, "fallo");
    irAFaltaPiezaBanco(faltas[0]);
    return;
  }
  if (estado.errorCodigoRBanco &&
      estado.errorCodigoRBanco.piezaId === borrador.id &&
      estado.errorCodigoRBanco.codigo ===
        String((borrador.parametros || {}).codigo_r_editado || "")) {
    actualizarEditorPiezaBanco();
    mensaje("mensaje-pieza-banco",
      "Tu código ha fallado en la prueba: corrige el error de la " +
      "previa y vuelve a probarlo antes de aplicar. " +
      "No se ha aplicado nada.", "fallo");
    return;
  }
  const pieza = aplicarBorradorPiezaBanco();
  if (!pieza) { cerrarEditorPiezaBancoSinAviso(); return; }
  const eraNueva = Boolean(pieza.sin_guardar);
  if (eraNueva) delete pieza.sin_guardar;
  const guardado = await guardarBanco();
  if (!guardado) {
    if (eraNueva && bancoPieza(pieza.id))
      bancoPieza(pieza.id).sin_guardar = true;
    mensaje("mensaje-pieza-banco",
      "No se ha podido aplicar; mira el mensaje del banco.", "fallo");
    return;
  }
  limpiarAnuncioConexionBanco();
  cerrarEditorPiezaBancoSinAviso();
  seleccionarPiezaBanco(pieza.id);
  const guardada = bancoPieza(pieza.id);
  mensaje("mensaje-banco",
    guardada && guardada.estado.codigo === "sin_configurar"
      ? "Paso aplicado y guardado automáticamente; la pieza espera: " +
        (guardada.estado.motivo || "revisa su entrada en la mesa.")
      : "Paso correcto y guardado automáticamente: «" +
        pieza.nombre + "».",
    "exito");
}
$("formulario-pieza-banco").addEventListener("submit", (evento) => {
  evento.preventDefault();
  guardarEditorPiezaBanco();
});
$("cancelar-pieza-banco").addEventListener("click",
  intentarCerrarEditorPiezaBanco);
$("dialogo-pieza-banco").addEventListener("click", (evento) => {
  if (clicFueraDeDialogo($("dialogo-pieza-banco"), evento))
    intentarCerrarEditorPiezaBanco();
});
$("dialogo-pieza-banco").addEventListener("cancel", (evento) => {
  evento.preventDefault();
  intentarCerrarEditorPiezaBanco();
});
$("dialogo-pieza-banco").addEventListener("close", () => {
  estado.bancoBorrador = null;
  estado.bancoFotoFormulario = null;
  estado.bancoPreviaToken += 1;
  clearTimeout(estado.bancoPreviaTemporizador);
  $("pasos-pieza-banco").innerHTML = "";
  $("banco-config").innerHTML = "";
  $("resumen-error-pieza-banco").hidden = true;
  pintarPreviaPiezaBanco(null);
});
$("banco-editar-pieza").addEventListener("click", () => {
  if (estado.bancoSeleccionada) abrirEditorPiezaBanco(estado.bancoSeleccionada);
});
$("pieza-banco-ver-codigo").addEventListener("click", abrirCodigoPiezaBanco);
$("pieza-banco-ver-ayuda").addEventListener("click", abrirAyudaPiezaBanco);
$("pieza-banco-probar-codigo").addEventListener("click", () =>
  programarPreviaPiezaBanco(true));
$("codigo-pieza-banco-cerrar").addEventListener("click", () =>
  cerrarCapaEditorBanco("dialogo-codigo-pieza-banco",
    "pieza-banco-ver-codigo"));
$("ayuda-pieza-banco-cerrar").addEventListener("click", () =>
  cerrarCapaEditorBanco("dialogo-ayuda-pieza-banco",
    "pieza-banco-ver-ayuda"));
for (const [idDialogo, idBoton] of [
    ["dialogo-codigo-pieza-banco", "pieza-banco-ver-codigo"],
    ["dialogo-ayuda-pieza-banco", "pieza-banco-ver-ayuda"]]) {
  $(idDialogo).addEventListener("cancel", (evento) => {
    evento.preventDefault();
    cerrarCapaEditorBanco(idDialogo, idBoton);
  });
  $(idDialogo).addEventListener("click", (evento) => {
    if (clicFueraDeDialogo($(idDialogo), evento))
      cerrarCapaEditorBanco(idDialogo, idBoton);
  });
}
$("codigo-pieza-banco-guardar").addEventListener("click", () => {
  const pieza = estado.bancoBorrador;
  if (!pieza) return;
  const datosCodigo = estado.bancoPreviaDatos &&
    estado.bancoPreviaDatos.codigo_r;
  if (datosCodigo && !datosCodigo.editable) return;
  const texto = $("codigo-pieza-banco-texto").value;
  const generado = estado.bancoPreviaDatos &&
      estado.bancoPreviaDatos.codigo_r
    ? estado.bancoPreviaDatos.codigo_r.codigo_generado : "";
  pieza.parametros = { ...(pieza.parametros || {}),
    codigo_r_editado: generado && texto.trim() === generado.trim()
      ? "" : texto };
  cerrarCapaEditorBanco("dialogo-codigo-pieza-banco",
    "pieza-banco-ver-codigo");
  trasCambiarEditorPiezaBanco();
  mensaje("mensaje-pieza-banco",
    pieza.parametros.codigo_r_editado
      ? "Código tocado en el borrador."
      : "De vuelta al código generado.", "exito");
});
$("codigo-pieza-banco-deshacer").addEventListener("click", () => {
  $("codigo-pieza-banco-texto").value = estado.bancoCodigoAlAbrir;
  $("codigo-pieza-banco-texto").focus({ preventScroll: true });
});
$("codigo-pieza-banco-generado").addEventListener("click", () => {
  const generado = estado.bancoPreviaDatos &&
      estado.bancoPreviaDatos.codigo_r
    ? estado.bancoPreviaDatos.codigo_r.codigo_generado : "";
  if (generado) $("codigo-pieza-banco-texto").value = generado;
  $("codigo-pieza-banco-texto").focus({ preventScroll: true });
});
$("codigo-pieza-banco-copiar").addEventListener("click", async () => {
  const texto = $("codigo-pieza-banco-texto");
  try {
    await navigator.clipboard.writeText(texto.value);
    $("dialogo-codigo-pieza-banco-estado").textContent = "Código R copiado.";
  } catch (error) {
    texto.select();
    $("dialogo-codigo-pieza-banco-estado").textContent =
      "Código R seleccionado: cópialo con Ctrl+C.";
  }
});
