"use strict";
function criterioCalidadTexto(regla) {
  const columnas = estado.columnasEntrada[0] || [];
  const columna = columnas.find((c) => c.nombre === regla.columna);
  const tipoColumna = columna ? nombreTipo(columna.tipo)
    : (regla.columna && columnas.length ? "ya no llega: estaba guardada"
      : "sin conectar todavía");
  const entrada = REGLAS_CALIDAD.find(([v]) => v === regla.regla);
  const etiqueta = entrada ? entrada[1] : (regla.regla || "obligatorio");
  const permitidas = columna && REGLAS_POR_TIPO[columna.tipo];
  if (permitidas && !permitidas.includes(regla.regla))
    return "Tipo de columna: " + (regla.columna || "sin elegir") +
      " (" + tipoColumna + "). Formato exigido: no aplica. " +
      "Criterio aplicado: esta regla no vale para columnas de tipo " +
      tipoColumna + "; elige otra regla para esta columna.";
  let formato;
  if (regla.regla === "obligatorio") {
    formato = "sin formato: solo que no esté vacía";
  } else if (regla.regla in FORMATOS_CALIDAD) {
    const opcion = (FORMATOS_CALIDAD[regla.regla] || [])
      .find(([v]) => v === regla.valor) || (FORMATOS_CALIDAD[regla.regla] || [])[0];
    formato = opcion ? opcion[1] : "el elegido en «Formato»";
  } else if (regla.regla === "rango" || regla.regla === "longitud") {
    formato = "entre " + (regla.valor || "sin mínimo") + " y " +
      (regla.valor2 || "sin máximo") +
      (regla.regla === "longitud" ? " caracteres" : "");
  } else if (regla.regla === "lista") {
    formato = "uno de: " + (regla.valor || "escribe los valores permitidos");
  } else if (regla.regla === "patron") {
    formato = "patrón completo " + (regla.valor || "escribe el patrón");
  } else if (regla.regla === "decimales") {
    formato = "como máximo " + (regla.valor || "?") + " decimales";
  } else if (regla.regla === "comparar_columna") {
    formato = "frente a la otra columna elegida, como se indica abajo";
  } else if (regla.regla === "obligatorio_si") {
    formato = "obligatoria solo cuando la otra columna lo dispara";
  } else if (DOCUMENTOS_CALIDAD.includes(regla.regla)) {
    formato = (EJEMPLO_DOCUMENTO[regla.regla] || etiqueta) +
      (DOCUMENTOS_CON_CONTROL.includes(regla.regla)
        ? ", con su dígito/letra de control, sin consultar ningún registro oficial"
        : ", sin consultar ningún registro oficial");
  } else {
    formato = "el propio del tipo " + tipoColumna;
  }
  const criterio = EXPLICACION_REGLA[regla.regla] ||
    "Se comprueba el formato y su dígito/letra de control cuando lo tiene.";
  return "Tipo de columna: " + (regla.columna || "sin elegir") +
    " (" + tipoColumna + "). Formato exigido: " + formato +
    ". Criterio aplicado: debe cumplir «" + etiqueta + "». " + criterio +
    (regla.regla === "obligatorio" ? ""
      : " Una celda vacía solo incumple la regla de obligatoria.");
}
/* Resultado real de la regla sobre la muestra que llega al paso:
   cuántas filas incumplen y ejemplos de valores que no pasan. Es la
   misma vara que al ejecutar para las reglas de forma; la muestra
   puede ser parcial y se dice. */
function numeroDeValor(valor) {
  const texto = String(valor).trim().replace(/[%€\s]/g, "");
  const limpio = texto.includes(",")
    ? texto.replace(/\./g, "").replace(",", ".") : texto;
  const numero = Number(limpio);
  return Number.isFinite(numero) ? numero : null;
}
function documentoValido(regla, texto) {
  /* Misma vara que la ejecución (_FORMATOS_CALIDAD en nodos.py): si la
     muestra juzga distinto que el paso, las cuentas no cuadran a la
     vista («incumplen 2» frente a «1 fila a error»). */
  const limpio = texto.replace(/[\s.-]/g, "").toUpperCase();
  const cifValido = () => {
    if (!/^[ABCDEFGHJKLMNPQRSUVW]\d{7}[0-9A-Z]$/.test(limpio)) return false;
    const digitos = limpio.slice(1, 8);
    let suma = 0;
    for (const i of [1, 3, 5]) suma += Number(digitos[i]);
    for (const i of [0, 2, 4, 6]) {
      const doble = Number(digitos[i]) * 2;
      suma += Math.floor(doble / 10) + doble % 10;
    }
    const control = (10 - suma % 10) % 10;
    const letra = "JABCDEFGHI"[control];
    if ("KPQRSW".includes(limpio[0])) return limpio[8] === letra;
    if ("ABEH".includes(limpio[0])) return limpio[8] === String(control);
    return limpio[8] === String(control) || limpio[8] === letra;
  };
  if (regla === "dni") {
    return /^\d{8}[A-Z]$/.test(limpio) &&
      "TRWAGMYFPDXBNJZSQVHLCKE"[Number(limpio.slice(0, 8)) % 23] ===
        limpio[8];
  }
  if (regla === "telefono_es") {
    const sinAdornos = texto.trim().replace(/[\s.()-]/g, "")
      .replace(/^\+34/, "").replace(/^0034/, "");
    return /^[6789]\d{8}$/.test(sinAdornos);
  }
  if (regla === "nif") {
    if (/^\d{8}[A-Z]$/.test(limpio))
      return "TRWAGMYFPDXBNJZSQVHLCKE"[Number(limpio.slice(0, 8)) % 23] ===
        limpio[8];
    return cifValido();
  }
  if (regla === "nie") {
    if (!/^[XYZ]\d{7}[A-Z]$/.test(limpio)) return false;
    const numero = Number("XYZ".indexOf(limpio[0]) + limpio.slice(1, 8));
    return "TRWAGMYFPDXBNJZSQVHLCKE"[numero % 23] === limpio[8];
  }
  if (regla === "cif") return cifValido();
  if (regla === "iban") {
    const sinEspacios = texto.replace(/\s/g, "").toUpperCase();
    if (!/^[A-Z]{2}\d{2}[A-Z0-9]{11,30}$/.test(sinEspacios)) return false;
    if (sinEspacios.startsWith("ES") && sinEspacios.length !== 24)
      return false;
    const reordenado = sinEspacios.slice(4) + sinEspacios.slice(0, 4);
    let resto = 0;
    for (const c of reordenado)
      resto = (resto * (c >= "A" ? 100 : 10) +
        (c >= "A" ? c.charCodeAt(0) - 55 : Number(c))) % 97;
    return resto === 1;
  }
  if (regla === "ean13" || regla === "isbn13") {
    if (regla === "isbn13" && !/^97[89]/.test(limpio)) return false;
    if (!/^\d{13}$/.test(limpio)) return false;
    let suma = 0;
    for (let i = 0; i < 12; i++)
      suma += Number(limpio[i]) * (i % 2 ? 3 : 1);
    return (10 - suma % 10) % 10 === Number(limpio[12]);
  }
  if (regla === "telefono") {
    const sinAdornos = texto.trim().replace(/[\s.()-]/g, "");
    if (sinAdornos.startsWith("+"))
      return /^\+[1-9]\d{6,14}$/.test(sinAdornos);
    if (sinAdornos.startsWith("00"))
      return /^00[1-9]\d{6,14}$/.test(sinAdornos);
    return /^[6789]\d{8}$/.test(sinAdornos);
  }
  if (regla === "ip") {
    const t = texto.trim();
    if (/^(\d{1,3}\.){3}\d{1,3}$/.test(t))
      return t.split(".").every((o) => Number(o) <= 255);
    try { new URL("http://[" + t + "]"); return t.includes(":"); }
    catch (e) { return false; }
  }
  const patrones = {
    correo: /^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$/,
    codigo_postal: /^(0[1-9]|[1-4]\d|5[0-2])\d{3}$/,
    matricula: /^\d{4}[BCDFGHJKLMNPRSTVWXYZ]{3}$/,
    uuid: /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i,
    url: /^https?:\/\/[^\s/$.?#][^\s]*$/i,
  };
  if (regla === "matricula") return patrones.matricula.test(limpio);
  return patrones[regla] ? patrones[regla].test(texto.trim()) : null;
}
function incumpleEnMuestra(regla, valor, conteos, fila) {
  const vacio = valor === null || valor === undefined ||
    String(valor).trim() === "";
  if (regla.regla === "obligatorio_si") {
    /* Dispara por el valor de la otra columna, con su tipo: en
       número «01» dispara si se escribió «1», marcada o no. */
    const tipoOtra = tipoColumnaMuestra(regla.valor);
    if (!fila || !regla.valor || tipoOtra === null) return null;
    const talCual = esTalCualGuardado(regla.comparar_tal_cual);
    const escrito = String(regla.valor2 || "");
    const esperado = talCual ? escrito : escrito.trim();
    const disparador = fila[regla.valor];
    const activa = !esperado
      ? !(disparador === null || disparador === undefined ||
          String(disparador).trim() === "")
      : claveCalidadMuestra(tipoOtra, disparador, talCual) ===
          claveCalidadMuestra(tipoOtra, esperado, talCual);
    return activa && vacio;
  }
  if (vacio) return regla.regla === "obligatorio";
  if (regla.regla === "obligatorio") return false;
  const texto = String(valor).trim();
  if (DOCUMENTOS_CALIDAD.includes(regla.regla)) {
    const valido = documentoValido(regla.regla, texto);
    return valido === null ? null : !valido;
  }
  if (regla.regla === "unico")
    return (conteos.get(claveCalidadMuestra(
      tipoColumnaMuestra(regla.columna) || "texto", valor,
      esTalCualGuardado(regla.comparar_tal_cual))) || 0) > 1;
  if (regla.regla === "lista") {
    /* Misma vara que al ejecutar: los espacios junto al «;» son el
       separador; en texto con «Comparar tal cual» cuentan los de la
       fila y en lo demás manda el valor, marcada o no. */
    const talCual = esTalCualGuardado(regla.comparar_tal_cual);
    const tipo = tipoColumnaMuestra(regla.columna) || "texto";
    const permitidos = String(regla.valor || "").split(/[;\n]/)
      .map((v) => v.trim()).filter(Boolean)
      .map((v) => claveCalidadMuestra(tipo, v, talCual));
    return permitidos.length
      ? !permitidos.includes(claveCalidadMuestra(tipo, valor, talCual))
      : null;
  }
  if (regla.regla === "patron") {
    try {
      return !new RegExp("^(?:" + regla.valor + ")$").test(texto);
    } catch (e) { return null; }
  }
  if (regla.regla === "longitud") {
    const min = Number(regla.valor), max = Number(regla.valor2);
    return (regla.valor !== "" && texto.length < min) ||
      (regla.valor2 !== "" && texto.length > max);
  }
  if (["positivo", "no_negativo", "distinto_cero"].includes(regla.regla)) {
    const n = numeroDeValor(texto);
    if (n === null) return true;
    return regla.regla === "positivo" ? n <= 0
      : regla.regla === "no_negativo" ? n < 0 : n === 0;
  }
  if (regla.regla === "rango") {
    const n = numeroDeValor(texto);
    const min = numeroDeValor(regla.valor || "");
    const max = numeroDeValor(regla.valor2 || "");
    if (n === null) return texto < (regla.valor || "") ||
      (regla.valor2 && texto > regla.valor2);
    return (min !== null && n < min) || (max !== null && n > max);
  }
  if (regla.regla === "decimales") {
    const parte = texto.replace(/[%€\s]/g, "").split(/[,.]/).pop();
    return /^\d+$/.test(parte) && parte.length > Number(regla.valor || 0) &&
      /[,.]/.test(texto);
  }
  if (regla.regla in FORMATOS_CALIDAD) {
    const opcion = (FORMATOS_CALIDAD[regla.regla] || [])
      .find(([v]) => v === regla.valor);
    if (!opcion) return null;
    const patrones = {
      "hh:mm": /^([01]\d|2[0-3]):[0-5]\d$/,
      "h:mm": /^([0-9]|1\d|2[0-3]):[0-5]\d$/,
      "hh:mm:ss": /^([01]\d|2[0-3]):[0-5]\d:[0-5]\d$/,
      "dd/mm/aaaa": /^\d{1,2}\/\d{1,2}\/\d{4}$/,
      "dd-mm-aaaa": /^\d{1,2}-\d{1,2}-\d{4}$/,
      "aaaa-mm-dd": /^\d{4}-\d{1,2}-\d{1,2}$/,
      "dd.mm.aaaa": /^\d{1,2}\.\d{1,2}\.\d{4}$/,
      "dd/mm/aa": /^\d{1,2}\/\d{1,2}\/\d{2}$/,
      con_hora: /^\d{1,2}\/\d{1,2}\/\d{4} \d{1,2}:\d{2}$/,
      iso_hora: /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$/,
      es: /^[+-]?(\d{1,3}(\.\d{3})*|\d+)(,\d+)?$/,
      en: /^[+-]?(\d{1,3}(,\d{3})*|\d+)(\.\d+)?$/,
      entero: /^[+-]?\d+$/,
      porcentaje: /^[+-]?(\d{1,3}(\.\d{3})*|\d+)(,\d+)?\s*%$/,
      moneda: /^[+-]?(\d{1,3}(\.\d{3})*|\d+)(,\d{1,2})?\s*€$/,
      mayusculas: null, minusculas: null, titulo: null,
      sin_espacios_extremos: null, solo_letras: /^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ ]+$/,
      alfanumerico: /^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9 ]+$/,
      si_no: /^(sí|si|no)$/i, true_false: /^(true|false)$/i,
      "1_0": /^[10]$/, s_n: /^[sn]$/i,
    };
    if (regla.valor === "mayusculas") return texto !== texto.toUpperCase();
    if (regla.valor === "minusculas") return texto !== texto.toLowerCase();
    if (regla.valor === "sin_espacios_extremos")
      return String(valor) !== texto;
    const patron = patrones[regla.valor];
    return patron ? !patron.test(texto) : null;
  }
  return null;
}
function resultadoRealCalidad(regla) {
  const filas = estado.filasEntrada[0] || [];
  if (!regla.columna || !filas.length)
    return "En la muestra que llega: conecta el paso para ver cuántas " +
      "filas incumplirían esta regla.";
  const conteos = new Map();
  const talCual = esTalCualGuardado(regla.comparar_tal_cual);
  const tipo = tipoColumnaMuestra(regla.columna) || "texto";
  for (const fila of filas) {
    const crudo = fila[regla.columna];
    if (crudo === null || crudo === undefined ||
        String(crudo).trim() === "") continue;
    const clave = claveCalidadMuestra(tipo, crudo, talCual);
    conteos.set(clave, (conteos.get(clave) || 0) + 1);
  }
  let incumplen = 0, sinJuzgar = 0;
  const ejemplos = [];
  for (const fila of filas) {
    const resultado = incumpleEnMuestra(
      regla, fila[regla.columna], conteos, fila);
    if (resultado === null) { sinJuzgar++; continue; }
    if (resultado) {
      incumplen++;
      const valor = fila[regla.columna];
      if (ejemplos.length < 3 &&
          !ejemplos.includes(String(valor ?? "(vacía)")))
        ejemplos.push(String(valor ?? "(vacía)"));
    }
  }
  const total = estado.totalesEntrada[0];
  const parcial = typeof total === "number" && total > filas.length
    ? " de " + total + " en total" : "";
  if (sinJuzgar === filas.length)
    return "En la muestra que llega (" + filas.length + " filas" +
      parcial + "): esta regla se juzga al ejecutar el paso.";
  return "En la muestra que llega (" + filas.length + " filas" + parcial +
    "): incumplen " + incumplen + " y cumplen " +
    (filas.length - incumplen - sinJuzgar) +
    (ejemplos.length
      ? ". Ejemplos que no pasan: " +
        ejemplos.map((e) => "«" + e + "»").join(", ") + "."
      : ".");
}
/* Guardados con la antigua casilla «elegir formato concreto»: cada
   valor pasa a su comprobación exacta del cajón de su tipo, que
   juzga igual que juzgaba la casilla. */
const MIGRACION_FORMATO_ELEGIDO = {
  "fecha_dd/mm/aaaa": "fecha_dd_mm_aaaa",
  "fecha_aaaa-mm-dd": "fecha_aaaa_mm_dd",
  "fecha_con_hora": "fecha_con_hora",
  "numero_es": "numero_es", "numero_en": "numero_en",
  "numero_porcentaje": "numero_porcentaje",
  "numero_moneda": "numero_moneda",
  "texto_mayusculas": "texto_mayusculas",
  "texto_minusculas": "texto_minusculas",
  "texto_titulo": "texto_titulo",
  "hora_hh:mm": "hora_hh_mm", "hora_hh:mm:ss": "hora_hh_mm_ss",
  "bool_si_no": "bool_si_no", "bool_true_false": "bool_true_false",
  "bool_1_0": "bool_1_0",
};
function comprobacionDatosNormalizada(fila) {
  const normalizada = Object.assign({}, fila || {});
  if (normalizada.comprobacion === "formato_concreto")
    normalizada.comprobacion =
      MIGRACION_FORMATO_ELEGIDO[normalizada.formato_elegido] ||
      "fecha_dd_mm_aaaa";
  delete normalizada.formato_elegido;
  return normalizada;
}
function opcionesComprobacionDatos(parametro, columna, actual) {
  const datos = (estado.columnasEntrada[0] || [])
    .find((c) => c.nombre === columna);
  const permitidas = datos ? COMPROBACIONES_POR_TIPO[datos.tipo] : null;
  return (parametro.opciones || []).filter((opcion) =>
    !permitidas || permitidas.includes(opcion.valor) ||
    opcion.valor === actual);
}
function filaComprobacionDatosHtml(parametro, indice, cruda) {
  const fila = comprobacionDatosNormalizada(cruda);
  const idBase = "param-" + idSeguro(parametro.clave) + "-" + indice;
  const actual = fila.comprobacion || "dni";
  const esLibre = actual === "formato_libre";
  return '<div class="fila-editor fila-comprobacion-datos" ' +
    'data-fila-editor="' + indice + '">' +
    '<div class="subcampo"><label for="' + idBase +
    '-columna-buscar">Columna a comprobar</label>' +
    controlColumnaEditor(idBase + "-columna", 0, fila.columna,
      "Columna a comprobar", "Comprobar") +
    '</div><div class="subcampo"><label for="' + idBase +
    '-comprobacion">Qué comprobar</label><select id="' + idBase +
    '-comprobacion" data-comprobacion-datos>' +
    opcionesComprobacionDatos(parametro, fila.columna, actual)
      .map((opcion) => '<option value="' + escapar(opcion.valor) + '"' +
        (opcion.valor === actual ? " selected" : "") + ">" +
        escapar(opcion.etiqueta) + "</option>").join("") +
    "</select></div>" +
    '<div class="subcampo" data-patron-libre-envoltura' +
    (esLibre ? "" : " hidden") + '><label for="' + idBase +
    '-patron">Patrón del formato libre (expresión regular)</label>' +
    '<input type="text" id="' + idBase + '-patron" data-patron-libre ' +
    'value="' + escapar(fila.patron_libre || "") + '">' +
    '<p class="ayuda">Se escribe como expresión regular y debe ' +
    "describir el valor completo: \\d es una cifra, {5} repite " +
    "cinco veces y [A-Z] es una letra mayúscula; por ejemplo " +
    "\\d{5} acepta «41001» y rechaza «4100». En Ajustes y ayuda, " +
    "«Cómo se anota un formato libre», tienes la guía completa " +
    "con símbolos y ejemplos.</p></div>" +
    '<div class="subcampo"><label for="' + idBase +
    '-marca">Nombre de la columna de marca (solo al marcar)</label>' +
    '<input type="text" id="' + idBase + '-marca" data-marca-datos ' +
    'placeholder="Vacío: «' + escapar(fila.columna || "columna") +
    ' es válido»" value="' + escapar(fila.nueva_columna || "") +
    '"></div>' +
    '<button type="button" class="boton secundario boton-icono-editor" ' +
    'data-quitar-fila="' + indice + '" aria-label="Quitar la ' +
    "comprobación " + (indice + 1) + '">× Quitar</button></div>';
}
function filaCalidadHtml(parametro, indice, regla) {
  const idBase = "param-" + idSeguro(parametro.clave) + "-" + indice;
  const tipo = regla.regla || "obligatorio";
  const conValor = ["lista", "patron", "decimales"].includes(tipo);
  const esFormato = tipo in FORMATOS_CALIDAD;
  const esRango = tipo === "rango" || tipo === "longitud";
  const etiquetaValor = tipo === "lista"
    ? "Valores permitidos (separados con ;)"
    : tipo === "decimales" ? "Decimales como máximo" : "Patrón";
  return '<div class="fila-editor fila-calidad" data-fila-editor="' +
    indice + '">' +
    '<div class="subcampo"><label for="' + idBase + '-columna-buscar">Columna</label>' +
    controlColumnaEditor(idBase + "-columna", 0, regla.columna,
      "Columna de la regla", "Comprobar") +
    '</div><div class="subcampo"><label for="' + idBase +
    '-regla">Debe cumplir</label><select id="' + idBase +
    '-regla" data-calidad-regla>' +
    reglasCalidadParaColumna(regla.columna, tipo)
      .map(([valor, etiqueta]) =>
      '<option value="' + valor + '"' +
      (valor === tipo ? " selected" : "") + ">" + etiqueta +
      "</option>").join("") + "</select></div>" +
    '<div class="subcampo" data-calidad-formato-envoltura' +
    (esFormato ? "" : " hidden") + '><label for="' + idBase +
    '-formato">Formato</label><select id="' + idBase +
    '-formato" data-calidad-formato>' +
    (FORMATOS_CALIDAD[tipo] || []).map(([valor, etiqueta]) =>
      '<option value="' + valor + '"' +
      (valor === regla.valor ? " selected" : "") + ">" + etiqueta +
      "</option>").join("") + "</select></div>" +
    '<p class="ayuda" data-calidad-explicacion>' +
    escapar(EXPLICACION_REGLA[tipo] ||
      "Se comprueba el formato y su dígito/letra de control cuando lo tiene; no se consulta ningún registro oficial.") +
    "</p>" +
    '<p class="criterio-visible" data-criterio-calidad role="status">' +
    escapar(criterioCalidadTexto(regla)) + "</p>" +
    '<p class="criterio-visible" data-resultado-calidad role="status">' +
    escapar(resultadoRealCalidad(regla)) + "</p>" +
    '<div class="subcampo" data-calidad-valor-envoltura' +
    (conValor ? "" : " hidden") + '><label for="' + idBase + '-valor">' +
    etiquetaValor + '</label><input type="text" id="' + idBase +
    '-valor" data-calidad-valor value="' +
    escapar(regla.valor === undefined || regla.valor === null
      ? "" : regla.valor) + '"></div>' +
    '<div class="subcampo" data-calidad-min-envoltura' +
    (esRango ? "" : " hidden") + '><label for="' + idBase +
    '-min">' + (tipo === "longitud" ? "Caracteres como mínimo" : "Como mínimo") + '</label><input type="text" id="' + idBase +
    '-min" data-calidad-valor value="' +
    escapar(regla.valor === undefined || regla.valor === null
      ? "" : regla.valor) + '"></div>' +
    '<div class="subcampo" data-calidad-otra-envoltura' +
    (["comparar_columna", "obligatorio_si"].includes(tipo) ? "" : " hidden") +
    '><label for="' + idBase + '-otra-buscar">Otra columna</label>' +
    controlColumnaEditor(idBase + "-otra", 0, regla.valor,
      "Otra columna", "Comparar con") +
    '</div><div class="subcampo" data-calidad-operador-envoltura' +
    (tipo === "comparar_columna" ? "" : " hidden") +
    '><label for="' + idBase + '-operador">Debe quedar</label>' +
    '<select id="' + idBase + '-operador" data-calidad-valor2>' +
    [["menor", "menor que la otra"], ["menor_igual", "menor o igual que la otra"],
     ["igual", "igual que la otra"], ["distinto", "distinto de la otra"],
     ["mayor_igual", "mayor o igual que la otra"], ["mayor", "mayor que la otra"]]
      .map(([valor, etiqueta]) => '<option value="' + valor + '"' +
        (valor === (regla.valor2 || "menor_igual") ? " selected" : "") +
        ">" + etiqueta + "</option>").join("") + "</select></div>" +
    '<div class="subcampo" data-calidad-disparador-envoltura' +
    (tipo === "obligatorio_si" ? "" : " hidden") +
    '><label for="' + idBase + '-disparador">Cuando la otra vale ' +
    '(vacío: cuando viene rellena)</label><input type="text" id="' +
    idBase + '-disparador" data-calidad-valor2 value="' +
    escapar(tipo === "obligatorio_si" ? (regla.valor2 || "") : "") +
    '"></div><div class="subcampo"><label for="' + idBase +
    '-severidad">Si incumple</label><select id="' + idBase +
    '-severidad" data-calidad-severidad>' +
    '<option value="error"' +
    ((regla.severidad || "error") === "error" ? " selected" : "") +
    '>apartar la fila</option><option value="aviso"' +
    (regla.severidad === "aviso" ? " selected" : "") +
    ">solo avisar</option></select></div>" +
    casillaComparacionHtml(idBase,
      esTalCualGuardado(regla.comparar_tal_cual),
      !["lista", "obligatorio_si", "unico"].includes(tipo)) +
    '<div class="subcampo" data-calidad-max-envoltura' +
    (esRango ? "" : " hidden") + '><label for="' + idBase +
    '-max">' + (tipo === "longitud" ? "Caracteres como máximo" : "Como máximo") + '</label><input type="text" id="' + idBase +
    '-max" data-calidad-valor2 value="' +
    escapar(regla.valor2 === undefined || regla.valor2 === null
      ? "" : regla.valor2) + '"></div>' +
    '<button type="button" class="boton secundario boton-icono-editor" ' +
    'data-quitar-fila="' + indice + '" aria-label="Quitar la regla ' +
    (indice + 1) + '">× Quitar</button></div>';
}

/* «Cambiar valores»: la tabla que llega, con cada celda pulsable.
   Pulsar una celda rellena el cambio que se está editando (columna,
   fila y valor que tenía); el valor nuevo se escribe en su tarjeta.
   Se enseñan las primeras 15 filas y la lista de filas llega a 100. */
function tablaCambiosHtml(cambios) {
  const columnas = estado.columnasEntrada[0] || [];
  const filas = estado.filasEntrada[0] || [];
  const total = estado.totalesEntrada[0];
  if (!columnas.length || !filas.length)
    return '<p class="ayuda">Conecta este paso a una tabla para ver ' +
      "sus filas aquí y pulsar la celda que quieres cambiar.</p>";
  const elegidas = new Set((cambios || []).filter((c) => c && c.fila && c.columna)
    .map((c) => c.fila + ":" + c.columna));
  const visibles = filas.slice(0, 15);
  let html = '<p class="ayuda">Pulsa la celda que quieres cambiar. ' +
    "Se enseñan las primeras " + visibles.length + " filas" +
    (typeof total === "number" && total > visibles.length
      ? " de " + numeroAgrupado(total) + " que llegan; en la lista de " +
        "filas de cada cambio puedes elegir hasta la 100"
      : " que llegan") + ".</p>";
  html += '<div class="tabla-cambios-envoltura"><table class="tabla-cambios">' +
    '<caption class="solo-lectores">Filas que llegan a este paso; ' +
    "pulsa una celda para cambiarla</caption><thead><tr>" +
    '<th scope="col">Fila</th>' +
    columnas.map((c) => '<th scope="col">' + escapar(c.nombre) + "</th>").join("") +
    "</tr></thead><tbody>";
  visibles.forEach((fila, indice) => {
    html += '<tr><td class="numero-fila">' + (indice + 1) + "</td>" +
      columnas.map((c) => {
        const elegida = elegidas.has((indice + 1) + ":" + c.nombre);
        return '<td><button type="button" class="celda-cambio' +
          (elegida ? " elegida" : "") + '" data-celda-cambio data-fila="' +
          (indice + 1) + '" data-columna="' + escapar(c.nombre) +
          '" aria-label="Cambiar «' + escapar(c.nombre) + "» de la fila " +
          (indice + 1) + ", ahora vale " + escapar(valorCelda(fila[c.nombre])) +
          '">' + escapar(valorCelda(fila[c.nombre])) + "</button></td>";
      }).join("") + "</tr>";
  });
  return html + "</tbody></table></div>";
}
function resumenFilaCambio(fila) {
  const columnas = (estado.columnasEntrada[0] || []).slice(0, 3);
  return columnas.map((c) => c.nombre + ": " + valorCelda(fila[c.nombre]))
    .join(" · ");
}
function filaCambioHtml(parametro, indice, cambio) {
  const idBase = "param-" + idSeguro(parametro.clave) + "-" + indice;
  const filas = estado.filasEntrada[0] || [];
  const esReferencia = !cambio.fila &&
    ("valor_referencia" in cambio || cambio.columna_referencia);
  let opcionesFila = '<option value="">Elige la fila…</option>' +
    filas.map((fila, i) => '<option value="' + (i + 1) + '"' +
      (Number(cambio.fila) === i + 1 ? " selected" : "") + ">Fila " +
      (i + 1) + ": " + escapar(resumenFilaCambio(fila)) + "</option>").join("");
  if (cambio.fila && Number(cambio.fila) > filas.length)
    opcionesFila += '<option value="' + escapar(cambio.fila) + '" selected>Fila ' +
      escapar(cambio.fila) + " (guardada)</option>";
  const actual = cambio.fila && filas[Number(cambio.fila) - 1] && cambio.columna
    ? filas[Number(cambio.fila) - 1][cambio.columna]
    : cambio.valor_actual;
  return '<div class="tarjeta-regla" data-fila-editor="' + indice + '">' +
    '<div class="tarjeta-regla-cabecera"><strong>Cambio ' + (indice + 1) +
    '</strong><button type="button" class="boton secundario boton-icono-editor" ' +
    'data-quitar-fila="' + indice + '" aria-label="Quitar el cambio ' +
    (indice + 1) + '">× Quitar</button></div>' +
    (esReferencia
      ? '<p class="ayuda">Guardado del antiguo «Modificar un único ' +
        "valor»: la fila donde «" +
        escapar(cambio.columna_referencia || cambio.columna || "") + "» es «" +
        escapar(cambio.valor_referencia || "") +
        "». Sigue funcionando igual; elige una fila de la lista solo " +
        "si quieres pasarlo a celda concreta.</p>"
      : "") +
    '<div class="fila-editor fila-cambio">' +
    '<div class="subcampo"><label for="' + idBase + '-columna-buscar">Columna</label>' +
    controlColumnaEditor(idBase + "-columna", 0, cambio.columna,
      "Columna del cambio", "Cambiar") +
    '</div><div class="subcampo"><label for="' + idBase + '-fila">Fila</label>' +
    '<select id="' + idBase + '-fila" data-cambio-fila>' + opcionesFila +
    '</select></div>' +
    '<div class="subcampo"><label>Valor actual</label>' +
    '<span data-cambio-actual>' +
    escapar(cambio.fila || esReferencia ? valorCelda(actual) : "elige la celda") +
    '</span><input type="hidden" data-cambio-valor-actual value="' +
    escapar(JSON.stringify(actual === undefined ? null : actual)) + '">' +
    (esReferencia
      ? '<input type="hidden" data-cambio-ref-columna value="' +
        escapar(cambio.columna_referencia || "") + '">' +
        '<input type="hidden" data-cambio-ref-valor value="' +
        escapar(cambio.valor_referencia || "") + '">'
      : "") +
    '</div><div class="subcampo"><label for="' + idBase +
    '-valor-nuevo">Valor nuevo</label>' +
    '<input type="text" id="' + idBase + '-valor-nuevo" data-cambio-valor-nuevo value="' +
    escapar(cambio.valor_nuevo === undefined || cambio.valor_nuevo === null
      ? "" : cambio.valor_nuevo) +
    '" placeholder="Vacío deja la celda vacía"></div></div></div>';
}

function valoresClaveModificarValor() {
  const control = document.querySelector('[data-param="columna_clave"]');
  const columnaClave = control ? control.value
    : (estado.borradorNodo && estado.borradorNodo.parametros
        ? estado.borradorNodo.parametros.columna_clave : "");
  if (!columnaClave) return [];
  const vistos = new Set(); const valores = [];
  for (const fila of estado.filasEntrada[0] || []) {
    const valor = fila[columnaClave];
    if (valor === null || valor === undefined || valor === "") continue;
    const texto = String(valor);
    if (!vistos.has(texto)) { vistos.add(texto); valores.push(texto); }
    if (valores.length >= 100) break;
  }
  return valores;
}
function datalistClavesHtml() {
  const valores = valoresClaveModificarValor();
  return '<datalist id="claves-modificar-valor">' + valores.map((v) =>
    '<option value="' + escapar(v) + '"></option>').join("") + "</datalist>";
}
function filaOperandoHtml(parametro, indice, operando) {
  const idBase = "param-" + idSeguro(parametro.clave) + "-" + indice;
  return '<div class="fila-editor fila-operando" data-fila-editor="' +
    indice + '">' +
    '<div class="subcampo"><label for="' + idBase +
    '-clave">Valor de la clave de su fila</label>' +
    '<input type="text" id="' + idBase + '-clave" data-operando-clave ' +
    'list="claves-modificar-valor" placeholder="Ej.: A-123" value="' +
    escapar(operando.valor_clave === undefined || operando.valor_clave === null
      ? "" : operando.valor_clave) + '"></div>' +
    '<div class="subcampo"><label for="' + idBase +
    '-columna-buscar">Columna del valor</label>' +
    controlColumnaEditor(idBase + "-columna", 0, operando.columna,
      "Columna del valor", "Operar con") +
    '</div><button type="button" class="boton secundario boton-icono-editor" ' +
    'data-quitar-fila="' + indice + '" aria-label="Quitar el valor elegido ' +
    (indice + 1) + '">× Quitar</button></div>';
}
const FILA_VACIA_EDITOR = {
  condiciones: () => ({ columna: "", operador: "igual", valor: "",
    comparar_con: "valor", columna_comparar: "",
    comparar_tal_cual: false }),
  reglas: () => ({ columna: "", operador: "igual", valor: "",
    comparar_con: "valor", columna_comparar: "", resultado: "" }),
  claves: () => ({ principal: "", operador: "igual", secundaria: "" }),
  orden: () => ({ columna: "", direccion: "ascendente" }),
  reglas_calidad: () => ({ columna: "", regla: "obligatorio", valor: "",
    valor2: "", motivo: "", comparar_tal_cual: false }),
  cambios: () => ({ columna: "", fila: "", valor_actual: null, valor_nuevo: "" }),
  operandos: () => ({ valor_clave: "", columna: "" }),
  comprobaciones_datos: () => ({ columna: "", comprobacion: "dni",
    patron_libre: "", nueva_columna: "" }),
};
const TEXTO_ANADIR_EDITOR = {
  condiciones: "＋ Añadir otra condición",
  reglas: "＋ Añadir otra regla",
  claves: "＋ Añadir otra condición",
  orden: "＋ Añadir otra columna al orden",
  reglas_calidad: "＋ Añadir otra regla de calidad",
  cambios: "＋ Añadir otro cambio",
  operandos: "＋ Añadir otro valor",
  comprobaciones_datos: "＋ Añadir otra comprobación",
};
/* ¿El esquema trae fila de defecto para las reglas? Puede venir como
   campo del parámetro («defecto» / «resultado_defecto») o como regla
   marcada «defecto» en los parámetros guardados. */
function defectoDeReglas(parametro, valor) {
  const guardadas = Array.isArray(valor) ? valor : [];
  const marcada = guardadas.find((r) => r && r.defecto);
  if (marcada) return marcada.resultado || "";
  const borrador = estado.borradorNodo;
  const claveDefecto = parametro.clave + "_defecto";
  if (borrador && borrador.parametros &&
      borrador.parametros[claveDefecto] !== undefined)
    return borrador.parametros[claveDefecto];
  if (parametro.defecto !== undefined && parametro.defecto !== true)
    return parametro.defecto;
  if (parametro.resultado_defecto !== undefined)
    return parametro.resultado_defecto;
  return null;
}
function filasEditorHtml(parametro, valor) {
  let filas = Array.isArray(valor) ? valor.slice() : [];
  let defecto = null;
  if (parametro.tipo === "reglas") {
    defecto = defectoDeReglas(parametro, filas);
    filas = filas.filter((r) => !(r && r.defecto));
  }
  if (!filas.length) filas = [FILA_VACIA_EDITOR[parametro.tipo]()];
  let html = parametro.tipo === "cambios" ? tablaCambiosHtml(filas) : "";
  if (parametro.tipo === "operandos") {
    if (filas.length < 2)
      filas = filas.concat(Array.from({ length: 2 - filas.length },
        () => FILA_VACIA_EDITOR.operandos()));
    html += datalistClavesHtml() +
      '<p class="ayuda">Elige dos o más valores por la clave de su fila ' +
      "(nunca por el número de fila): la operación de abajo se ajusta " +
      "a los tipos de las columnas elegidas.</p>";
  }
  html += filas.map((fila, indice) => {
    if (parametro.tipo === "condiciones")
      return filaCondicionHtml(parametro, indice, fila || {});
    if (parametro.tipo === "reglas")
      return tarjetaReglaHtml(parametro, indice, fila || {}, filas.length);
    if (parametro.tipo === "claves")
      return filaClaveHtml(parametro, indice, fila || {});
    if (parametro.tipo === "reglas_calidad")
      return filaCalidadHtml(parametro, indice, fila || {});
    if (parametro.tipo === "comprobaciones_datos")
      return filaComprobacionDatosHtml(parametro, indice, fila || {});
    if (parametro.tipo === "cambios")
      return filaCambioHtml(parametro, indice, fila || {});
    if (parametro.tipo === "operandos")
      return filaOperandoHtml(parametro, indice, fila || {});
    return filaOrdenHtml(parametro, indice, fila || {}, filas.length);
  }).join("");
  if (parametro.tipo === "reglas" && defecto !== null) {
    html += '<div class="fila-defecto"><label for="param-' +
      parametro.clave + '-defecto">En los demás casos</label>' +
      '<input type="text" id="param-' + parametro.clave +
      '-defecto" data-regla-defecto value="' + escapar(defecto) + '"></div>';
  }
  return html;
}
function leerCondicionDeFila(fila) {
  const operador = fila.querySelector("[data-cond-operador]").value;
  const comparar = fila.querySelector("[data-cond-comparar]").value;
  const columnaComparar = fila.querySelector(
    "[data-cond-columna-comparar-envoltura] [data-columna-editor]");
  return {
    columna: fila.querySelector("[data-columna-editor]").value.trim(),
    operador,
    valor: fila.querySelector("[data-cond-valor]").value,
    comparar_con: (operador === "vacio" || operador === "no_vacio")
      ? "vacio" : comparar,
    columna_comparar: columnaComparar ? columnaComparar.value.trim() : "",
    comparar_tal_cual: (() => {
      const casilla = fila.querySelector("[data-comparar-tal-cual]");
      return casilla ? casilla.checked : false;
    })(),
  };
}
const condicionVacia = (c) => !c.columna && !String(c.valor || "").trim() &&
  !c.columna_comparar;
/* Lee un editor de lista desde el DOM. Las filas del todo vacías no
   cuentan: son la fila de arranque, no una condición a medias. */
function leerEditorLista(clave, tipo) {
  const zona = document.querySelector(
    '[data-editor-clave="' + CSS.escape(clave) + '"]');
  if (!zona) return null;
  const filas = Array.from(zona.querySelectorAll("[data-fila-editor]"));
  if (tipo === "condiciones")
    return filas.map(leerCondicionDeFila).filter((c) => !condicionVacia(c));
  if (tipo === "reglas") {
    const reglas = filas.map((fila) => Object.assign(leerCondicionDeFila(fila),
      { resultado: fila.querySelector("[data-regla-resultado]").value }))
      .filter((r) => !condicionVacia(r) || String(r.resultado).trim());
    return reglas;
  }
  if (tipo === "claves") {
    return filas.map((fila) => {
      const controles = fila.querySelectorAll("[data-columna-editor]");
      const operador = fila.querySelector("[data-clave-operador]");
      return { principal: controles[0].value.trim(),
        operador: operador ? operador.value : "igual",
        secundaria: controles[1].value.trim() };
    }).filter((c) => c.principal || c.secundaria);
  }
  if (tipo === "reglas_calidad") {
    return filas.map((fila) => {
      const regla = fila.querySelector("[data-calidad-regla]").value;
      const valores = fila.querySelectorAll("[data-calidad-valor]");
      const formato = fila.querySelector("[data-calidad-formato]");
      const otra = fila.querySelector("[data-calidad-otra-envoltura] [data-columna-editor]");
      const valor2s = fila.querySelectorAll("[data-calidad-valor2]");
      const esEntreColumnas = ["comparar_columna", "obligatorio_si"].includes(regla);
      return { columna: fila.querySelector("[data-columna-editor]").value.trim(),
        regla,
        valor: esEntreColumnas && otra ? otra.value
          : (regla in FORMATOS_CALIDAD) && formato ? formato.value
          : (regla === "rango" || regla === "longitud")
            ? valores[1].value : valores[0].value,
        valor2: esEntreColumnas
          ? (regla === "comparar_columna" ? valor2s[0].value : valor2s[1].value)
          : fila.querySelector("[data-calidad-max-envoltura] [data-calidad-valor2]").value,
        severidad: fila.querySelector("[data-calidad-severidad]").value,
        comparar_tal_cual: (() => {
          const casilla = fila.querySelector("[data-comparar-tal-cual]");
          return casilla ? casilla.checked : false;
        })(),
        motivo: "" };
    }).filter((r) => r.columna);
  }
  if (tipo === "comprobaciones_datos") {
    return filas.map((fila) => {
      const comprobacion =
        fila.querySelector("[data-comprobacion-datos]").value;
      return {
        columna: fila.querySelector("[data-columna-editor]").value.trim(),
        comprobacion,
        patron_libre: comprobacion === "formato_libre"
          ? fila.querySelector("[data-patron-libre]").value : "",
        nueva_columna: fila.querySelector("[data-marca-datos]").value.trim(),
      };
    }).filter((c) => c.columna || c.patron_libre.trim() ||
      c.nueva_columna);
  }
  if (tipo === "operandos") {
    return filas.map((fila) => ({
      valor_clave: fila.querySelector("[data-operando-clave]").value.trim(),
      columna: fila.querySelector("[data-columna-editor]").value.trim(),
    })).filter((o) => o.valor_clave || o.columna);
  }
  if (tipo === "cambios") {
    return filas.map((fila) => {
      const columna = fila.querySelector("[data-columna-editor]").value.trim();
      const filaElegida = fila.querySelector("[data-cambio-fila]").value;
      const valorNuevo = fila.querySelector("[data-cambio-valor-nuevo]").value;
      if (filaElegida) {
        let valorActual = null;
        try {
          valorActual = JSON.parse(
            fila.querySelector("[data-cambio-valor-actual]").value);
        } catch (error) { valorActual = null; }
        const filasDatos = estado.filasEntrada[0] || [];
        const filaDatos = filasDatos[Number(filaElegida) - 1];
        if (filaDatos && columna in filaDatos) valorActual = filaDatos[columna];
        return { columna, fila: Number(filaElegida),
          valor_actual: valorActual === undefined ? null : valorActual,
          valor_nuevo: valorNuevo };
      }
      const refColumna = fila.querySelector("[data-cambio-ref-columna]");
      if (refColumna) {
        return { columna,
          columna_referencia: refColumna.value,
          valor_referencia: fila.querySelector("[data-cambio-ref-valor]").value,
          valor_nuevo: valorNuevo };
      }
      return { columna, fila: "", valor_actual: null, valor_nuevo: valorNuevo };
    }).filter((c) => c.columna || c.fila || String(c.valor_nuevo).trim());
  }
  return filas.map((fila) => ({
    columna: fila.querySelector("[data-columna-editor]").value.trim(),
    direccion: fila.querySelector("[data-orden-direccion]").value,
  })).filter((o) => o.columna);
}
function repintarEditorLista(clave, tipo, filas, foco) {
  const zona = document.querySelector(
    '[data-editor-clave="' + CSS.escape(clave) + '"] [data-filas-editor]');
  if (!zona) return;
  const parametro = (estado.accionEditando.parametros || [])
    .find((p) => p.clave === clave) || { clave, tipo };
  zona.innerHTML = filasEditorHtml(parametro, filas);
  if (foco) {
    let destino = zona.querySelector(foco) ||
      document.querySelector('[data-anadir-fila="' + CSS.escape(clave) + '"]');
    if (destino && destino.classList.contains("oculto-columna")) {
      const selector = destino.closest("[data-selector-columnas]");
      destino = (selector &&
        selector.querySelector("[data-buscar-columnas]")) || destino;
    }
    if (destino) destino.focus();
  }
  actualizarEstadoEditor();
}
/* Al cambiar operador o «comparar con», solo se enseña el campo que toca. */
function actualizarCamposCondicion(fila) {
  const operador = fila.querySelector("[data-cond-operador]").value;
  const comparar = fila.querySelector("[data-cond-comparar]").value;
  const sinComparacion = operador === "vacio" || operador === "no_vacio";
  fila.querySelector("[data-cond-comparar-envoltura]").hidden = sinComparacion;
  fila.querySelector("[data-cond-valor-envoltura]").hidden =
    sinComparacion || comparar !== "valor";
  fila.querySelector("[data-cond-columna-comparar-envoltura]").hidden =
    sinComparacion || comparar !== "columna";
}

/* Al cambiar la regla de calidad, solo se enseña el valor que toca. */
function actualizarCamposCalidad(fila) {
  const selectorRegla = fila.querySelector("[data-calidad-regla]");
  const columna = fila.querySelector("[data-columna-editor]").value;
  const columnaDatos = (estado.columnasEntrada[0] || [])
    .find((c) => c.nombre === columna);
  const permitidasTipo = columnaDatos && REGLAS_POR_TIPO[columnaDatos.tipo];
  if (permitidasTipo && !permitidasTipo.includes(selectorRegla.value))
    selectorRegla.value = "obligatorio";
  const opciones = reglasCalidadParaColumna(columna, selectorRegla.value);
  const permitidas = opciones.map(([valor]) => valor);
  if (!permitidas.includes(selectorRegla.value))
    selectorRegla.value = permitidas[0] || "obligatorio";
  /* Al cambiar de regla, el valor de la anterior no se hereda en
     silencio (una lista no nace como mínimo de un rango). */
  const anterior = fila.dataset.calidadReglaAnterior;
  if (anterior && anterior !== selectorRegla.value) {
    const mismaFamilia = ["rango", "longitud"].includes(anterior) &&
      ["rango", "longitud"].includes(selectorRegla.value);
    if (!mismaFamilia) {
      fila.querySelectorAll("[data-calidad-valor], [data-calidad-valor2]")
        .forEach((campo) => { campo.value = ""; });
    }
  }
  fila.dataset.calidadReglaAnterior = selectorRegla.value;
  selectorRegla.innerHTML = opciones.map(([valor, etiqueta]) =>
    '<option value="' + valor + '"' +
    (valor === selectorRegla.value ? " selected" : "") + ">" +
    etiqueta + "</option>").join("");
  const tipo = selectorRegla.value;
  fila.querySelector("[data-calidad-valor-envoltura]").hidden =
    !["lista", "patron", "decimales"].includes(tipo);
  const envolturaFormato = fila.querySelector(
    "[data-calidad-formato-envoltura]");
  if (envolturaFormato) {
    envolturaFormato.hidden = !(tipo in FORMATOS_CALIDAD);
    const selectorFormato = fila.querySelector("[data-calidad-formato]");
    if (tipo in FORMATOS_CALIDAD) {
      const actual = selectorFormato.value;
      selectorFormato.innerHTML = FORMATOS_CALIDAD[tipo]
        .map(([valor, etiqueta]) => '<option value="' + valor + '"' +
          (valor === actual ? " selected" : "") + ">" + etiqueta +
          "</option>").join("");
    }
  }
  const entreColumnas = ["comparar_columna", "obligatorio_si"].includes(tipo);
  const envOtra = fila.querySelector("[data-calidad-otra-envoltura]");
  if (envOtra) envOtra.hidden = !entreColumnas;
  const envOperador = fila.querySelector("[data-calidad-operador-envoltura]");
  if (envOperador) envOperador.hidden = tipo !== "comparar_columna";
  const envDisparador = fila.querySelector("[data-calidad-disparador-envoltura]");
  if (envDisparador) envDisparador.hidden = tipo !== "obligatorio_si";
  const conMinMax = tipo === "rango" || tipo === "longitud";
  fila.querySelector("[data-calidad-min-envoltura]").hidden = !conMinMax;
  fila.querySelector("[data-calidad-max-envoltura]").hidden = !conMinMax;
  const etiquetaMin = fila.querySelector(
    "[data-calidad-min-envoltura] label");
  const etiquetaMax = fila.querySelector(
    "[data-calidad-max-envoltura] label");
  if (etiquetaMin) etiquetaMin.textContent = tipo === "longitud"
    ? "Caracteres como mínimo" : "Como mínimo";
  if (etiquetaMax) etiquetaMax.textContent = tipo === "longitud"
    ? "Caracteres como máximo" : "Como máximo";
  const envComparacion = fila.querySelector(
    "[data-comparacion-envoltura]");
  const casillaTalCual = fila.querySelector("[data-comparar-tal-cual]");
  if (envComparacion)
    envComparacion.hidden =
      !["lista", "obligatorio_si", "unico"].includes(tipo);
  const avisoComparacion = fila.querySelector("[data-aviso-comparacion]");
  if (avisoComparacion && casillaTalCual)
    avisoComparacion.textContent =
      textoAvisoComparacion(casillaTalCual.checked);
  const etiqueta = fila.querySelector(
    "[data-calidad-valor-envoltura] label");
  if (etiqueta) etiqueta.textContent = tipo === "lista"
    ? "Valores permitidos (separados con ;)"
    : tipo === "decimales" ? "Decimales como máximo" : "Patrón";
  const explicacion = fila.querySelector("[data-calidad-explicacion]");
  if (explicacion) explicacion.textContent = EXPLICACION_REGLA[tipo] ||
    "Se comprueba el formato y su dígito/letra de control cuando lo " +
    "tiene; no se consulta ningún registro oficial.";
  const criterio = fila.querySelector("[data-criterio-calidad]");
  if (criterio) {
    const valores = fila.querySelectorAll("[data-calidad-valor]");
    const selectorFormato = fila.querySelector("[data-calidad-formato]");
    /* Entre columnas, «valor» es la otra columna y «valor2» el
       operador o el valor que dispara, cada uno en su campo: la
       muestra de obligatoria según otra juzga con esos dos. */
    const otraColumna = fila.querySelector(
      "[data-calidad-otra-envoltura] [data-columna-editor]");
    const valorRegla = entreColumnas && otraColumna
      ? otraColumna.value
      : (tipo in FORMATOS_CALIDAD) && selectorFormato
        ? selectorFormato.value
        : (tipo === "rango" || tipo === "longitud")
          ? valores[1].value : valores[0].value;
    const campoValor2 = fila.querySelector(
      (tipo === "comparar_columna"
        ? "[data-calidad-operador-envoltura]"
        : tipo === "obligatorio_si"
          ? "[data-calidad-disparador-envoltura]"
          : "[data-calidad-max-envoltura]") + " [data-calidad-valor2]");
    const valor2Regla = campoValor2 ? campoValor2.value : "";
    criterio.textContent = criterioCalidadTexto({
      columna, regla: tipo, valor: valorRegla, valor2: valor2Regla,
      comparar_tal_cual: casillaTalCual ? casillaTalCual.checked : false,
    });
    const resultado = fila.querySelector("[data-resultado-calidad]");
    if (resultado) resultado.textContent = resultadoRealCalidad({
      columna, regla: tipo, valor: valorRegla, valor2: valor2Regla,
      comparar_tal_cual: casillaTalCual ? casillaTalCual.checked : false,
    });
  }
}

/* El esquema trae también los parámetros antiguos equivalentes
   (columna/operador/valor junto a condiciones, clave_principal junto
   a claves…): en el diálogo manda el editor nuevo y el antiguo se
   siembra en él, para no enseñar dos veces lo mismo. */
function parametrosVisibles(accion) {
  const parametros = accion.parametros || [];
  const claves = new Set(parametros.map((p) => p.clave));
  const tipos = new Set(parametros.map((p) => p.tipo));
  return parametros.filter((parametro) => {
    if (tipos.has("condiciones") &&
        ["columna", "operador", "valor"].includes(parametro.clave))
      return false;
    if (tipos.has("claves") &&
        ["clave_principal", "clave_secundaria"].includes(parametro.clave))
      return false;
    if (tipos.has("orden") &&
        ["columna", "direccion"].includes(parametro.clave)) return false;
    if (parametro.clave === "columna" &&
        parametros.some((p) => p.clave === "columnas" &&
          p.tipo === "columnas")) return false;
    if (tipos.has("cambios") &&
        ["columna", "columna_referencia", "valor_referencia", "valor_nuevo"]
          .includes(parametro.clave)) return false;
    return true;
  });
}
function valorSemillaEditor(parametro, parametros) {
  const valor = parametros[parametro.clave];
  if (Array.isArray(valor) && valor.length) return valor;
  if (parametro.tipo === "condiciones" && parametros.columna)
    return [{ columna: parametros.columna,
      operador: parametros.operador || "igual",
      valor: parametros.valor || "", comparar_con: "valor",
      columna_comparar: "",
      comparar_tal_cual: esTalCualGuardado(parametros.comparar_tal_cual) }];
  if (parametro.tipo === "claves" &&
      (parametros.clave_principal || parametros.clave_secundaria))
    return [{ principal: parametros.clave_principal || "",
      secundaria: parametros.clave_secundaria || "" }];
  if (parametro.tipo === "orden" && parametros.columna)
    return [{ columna: parametros.columna,
      direccion: parametros.direccion || "ascendente" }];
  if (parametro.tipo === "cambios" && parametros.columna)
    return [{ columna: parametros.columna,
      columna_referencia: parametros.columna_referencia || "",
      valor_referencia: parametros.valor_referencia || "",
      valor_nuevo: parametros.valor_nuevo || "" }];
  if (parametro.tipo === "comprobaciones_datos") {
    if (Array.isArray(valor) && valor.length)
      return valor.map(comprobacionDatosNormalizada);
    if (parametros.columna)
      return [comprobacionDatosNormalizada({
        columna: parametros.columna,
        comprobacion: parametros.comprobacion || "dni",
        formato_elegido: parametros.formato_elegido,
        patron_libre: parametros.patron_libre || "",
        nueva_columna: parametros.nueva_columna || "",
      })];
    return valor;
  }
  if (parametro.tipo === "columnas" && parametros.columna &&
      parametros.columna !== "todas")
    return [parametros.columna];
  if (valor === undefined && parametro.por_defecto !== undefined)
    return parametro.por_defecto;
  return valor;
}
/* Campos que solo tocan según otro campo: se enseñan solo entonces. */
const VISIBILIDAD_PARAMETRO = {
  comprobar_datos: {},
  unir_tablas: {
    columnas_secundaria_a_anadir: ["conciliar", false],
    columna_importe_principal: ["conciliar", true],
    columna_importe_secundaria: ["conciliar", true],
    reparto: ["conciliar", true],
    signo_importes: ["conciliar", true],
    columna_signo_principal: [["conciliar", true],
      ["signo_importes", ["segun_valor"]]],
    valor_signo_cambiado: [["conciliar", true],
      ["signo_importes", ["segun_valor"]]],
    columna_fecha_principal: ["conciliar", true],
    columna_fecha_secundaria: ["conciliar", true],
    columna_grupo_principal: ["conciliar", true],
    columna_grupo_secundaria: ["conciliar", true],
    tolerancia_dias: ["conciliar", true],
    tolerancia_centimos: ["conciliar", true],
    etiqueta_principal: ["conciliar", true],
    etiqueta_secundaria: ["conciliar", true],
    etiqueta_ambas: ["conciliar", true],
  },
  calcular_fechas: {
    columna_hasta: ["operacion", ["dias_entre"]],
    cantidad: ["operacion", ["sumar_dias", "restar_dias"]],
  },
  parte_texto: {
    separador: ["modo", ["antes_de", "despues_de", "entre"]],
    separador2: ["modo", ["entre"]],
    cantidad: ["modo", ["primeros", "ultimos"]],
  },
  rellenar_vacios: { valor: ["modo", ["valor_fijo"]] },
  comprobar_calidad: { nueva_columna: ["modo", ["marcar"]] },
  modificar_valor: { separador: ["operacion", ["unir"]] },
  apilar: {
    origenes: ["columna_origen", true],
    nombre_columna_origen: ["columna_origen", true],
  },
};
const OPERACIONES_POR_TIPO = {
  entero: ["sumar", "restar", "multiplicar", "dividir",
    "porcentaje_cambio", "media", "minimo", "maximo"],
  numero: ["sumar", "restar", "multiplicar", "dividir",
    "porcentaje_cambio", "media", "minimo", "maximo"],
  porcentaje: ["sumar", "restar", "multiplicar", "dividir",
    "porcentaje_cambio", "media", "minimo", "maximo"],
  duracion: ["sumar", "restar", "media", "minimo", "maximo"],
  fecha: ["dias_entre", "sumar_dias"],
  fecha_hora: ["dias_entre", "sumar_dias"],
  texto: ["unir"], email: ["unir"], url: ["unir"],
  si_no: ["y", "o"],
};
/* La operación se ajusta a los tipos de las columnas elegidas: con
   números no se ofrece «unir textos», con fechas solo días, etc. */
function actualizarOperacionesModificarValor() {
  const accion = estado.accionEditando;
  if (!accion || accion.id !== "modificar_valor") return;
  const selector = document.querySelector('[data-param="operacion"]');
  if (!selector) return;
  const columnas = estado.columnasEntrada[0] || [];
  const elegidas = Array.from(document.querySelectorAll(
    '[data-editor-clave="operandos"] [data-columna-editor]'))
    .map((c) => c.value).filter(Boolean);
  let permitidas = null;
  for (const nombre of elegidas) {
    const columna = columnas.find((c) => c.nombre === nombre);
    if (!columna) continue;
    const ops = OPERACIONES_POR_TIPO[columna.tipo] || [];
    permitidas = permitidas === null ? new Set(ops)
      : new Set([...permitidas].filter((op) => ops.includes(op)));
  }
  /* Fecha + número (sumar días) es la mezcla válida declarada. */
  const tipos = new Set(elegidas.map((nombre) => {
    const columna = columnas.find((c) => c.nombre === nombre);
    return columna ? columna.tipo : "";
  }));
  if ((tipos.has("fecha") || tipos.has("fecha_hora")) &&
      [...tipos].some((t) => ["entero", "numero"].includes(t)))
    permitidas = new Set(["sumar_dias"]);
  for (const opcion of selector.options)
    opcion.hidden = Boolean(permitidas && permitidas.size &&
      !permitidas.has(opcion.value));
  if (permitidas && permitidas.size && !permitidas.has(selector.value))
    selector.value = [...permitidas][0];
}

/* «Comprobar datos» se ajusta al tipo de la columna elegida: con una
   columna de fecha no se ofrecen DNI ni teléfono; con texto, todo. */
const COMPROBACIONES_POR_TIPO = {
  entero: ["entero", "numero", "numero_es", "numero_en", "formato_libre"],
  numero: ["numero", "entero", "numero_es", "numero_en", "porcentaje",
    "numero_porcentaje", "numero_moneda", "formato_libre"],
  porcentaje: ["porcentaje", "numero_porcentaje", "numero",
    "numero_es", "numero_en", "formato_libre"],
  fecha: ["fecha", "fecha_dd_mm_aaaa", "fecha_aaaa_mm_dd", "fecha_hora",
    "fecha_con_hora", "formato_libre"],
  fecha_hora: ["fecha_hora", "fecha_con_hora", "fecha",
    "fecha_dd_mm_aaaa", "fecha_aaaa_mm_dd", "formato_libre"],
  hora: ["hora", "hora_hh_mm", "hora_hh_mm_ss", "duracion",
    "formato_libre"],
  duracion: ["duracion", "hora", "hora_hh_mm", "hora_hh_mm_ss",
    "formato_libre"],
  si_no: ["si_no", "bool_si_no", "bool_true_false", "bool_1_0",
    "formato_libre"],
  email: ["correo", "texto", "texto_mayusculas", "texto_minusculas",
    "formato_libre"],
  url: ["url", "texto", "texto_mayusculas", "texto_minusculas",
    "formato_libre"],
};
function actualizarComprobacionesDatos() {
  const accion = estado.accionEditando;
  if (!accion || accion.id !== "comprobar_datos") return;
  const parametro = (accion.parametros || [])
    .find((p) => p.clave === "comprobaciones") || {};
  document.querySelectorAll(
    '[data-editor-clave="comprobaciones"] [data-fila-editor]'
  ).forEach((fila) => {
    const selector = fila.querySelector("[data-comprobacion-datos]");
    const selectorColumna = fila.querySelector("[data-columna-editor]");
    if (!selector || !selectorColumna) return;
    const columnas = estado.columnasEntrada[0] || [];
    const columna = columnas.find((c) => c.nombre === selectorColumna.value);
    const permitidas = columna
      ? COMPROBACIONES_POR_TIPO[columna.tipo] : null;
    if (permitidas && !permitidas.includes(selector.value))
      selector.value = permitidas[0];
    const actual = selector.value;
    selector.innerHTML = opcionesComprobacionDatos(
      parametro, selectorColumna.value, actual)
      .map((opcion) => '<option value="' + escapar(opcion.valor) + '"' +
        (opcion.valor === actual ? " selected" : "") + ">" +
        escapar(opcion.etiqueta) + "</option>").join("");
    const envoltura = fila.querySelector("[data-patron-libre-envoltura]");
    if (envoltura) envoltura.hidden = actual !== "formato_libre";
  });
}
