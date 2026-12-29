"use strict";
function pintarExportarDesdeSalida(salida) {
  const mismaSalida = estado.exportacionSalidaId === salida.id;
  const claveAnterior = mismaSalida ? claveExportar() : [];
  if (!mismaSalida) {
    estado.exportacionSalidaId = salida.id;
    invalidarPruebaExportar();
    mensaje("mensaje-exportar-bd", "", "exito");
    mensaje("resultado-exportar-bd", "", "exito");
  }
  const esquema = salida.esquema || [];
  $("expbd-clave").innerHTML = esquema.length
    ? esquema.map((c) => '<label><input type="checkbox" value="' +
      escapar(c.nombre) + '"' +
      (claveAnterior.includes(c.nombre) ? " checked" : "") + "> " +
      escapar(c.nombre) + ' <span class="suave">(' + escapar(nombreTipo(c.tipo)) +
      ")</span></label>").join("")
    : '<span class="suave">Esta salida todavía no tiene columnas que mostrar.</span>';
  $("expbd-clave").querySelectorAll("input").forEach((casilla) =>
    casilla.addEventListener("change", () => {
      limpiarPreviaExportar(true);
      actualizarBotonExportar();
    }));
  $("expbd-clave-envoltura").hidden = modoExportar() !== "actualizar";
  actualizarBotonExportar();
}
$("expbd-tipo").addEventListener("change", () => {
  const tipo = tipoExportarElegido();
  invalidarPruebaExportar();
  $("expbd-campos").hidden = !tipo;
  if (!tipo) return;
  const esArchivo = Boolean(tipo.archivo);
  $("expbd-archivo-envoltura").hidden = !esArchivo;
  $("expbd-archivo-contrasena-envoltura").hidden = tipo.id !== "access";
  $("expbd-servidor-envoltura").hidden = esArchivo;
  if (!esArchivo) $("expbd-puerto").value = tipo.puerto || "";
});
for (const id of ["expbd-archivo", "expbd-archivo-contrasena",
  "expbd-servidor", "expbd-puerto", "expbd-nombre",
  "expbd-usuario", "expbd-contrasena"]) {
  $(id).addEventListener("input", invalidarPruebaExportar);
}
$("expbd-tabla").addEventListener("change", () => {
  $("expbd-tabla-nueva-envoltura").hidden = $("expbd-tabla").value !== "__nueva__";
  if ($("expbd-tabla").value === "__nueva__") $("expbd-tabla-nueva").focus();
  limpiarPreviaExportar(true);
  actualizarBotonExportar();
});
$("expbd-tabla-nueva").addEventListener("input", () => {
  limpiarPreviaExportar(true);
  actualizarBotonExportar();
});
for (const id of ["expbd-modo-insertar", "expbd-modo-actualizar"]) {
  $(id).addEventListener("change", () => {
    $("expbd-clave-envoltura").hidden = modoExportar() !== "actualizar";
    estado.previaExportar = null;
    mensaje("previa-exportar-bd", "", "exito");
    actualizarBotonExportar();
  });
}
$("expbd-previa").addEventListener("click", async () => {
  if (!estado.proyectoId || !estado.salidaElegida) {
    falloExportarVisible("previa-exportar-bd", "Elige primero una salida.");
    return;
  }
  const datos = datosConexionExportar();
  if (!datos) return;
  const boton = $("expbd-previa");
  boton.disabled = true;
  try {
    const previa = await apiJson(rutaExportarBd() + "/previa", "POST",
      Object.assign({}, datos, { tabla_destino: tablaDestinoExportar(),
        modo: modoExportar(), clave: claveExportar() }));
    mensaje("resultado-exportar-bd", "", "exito");
    estado.previaExportar = { huella: huellaPreviaExportar(),
      rechazadas: previa.rechazadas || 0,
      insertarian: previa.insertarian || 0,
      actualizarian: previa.actualizarian || 0,
      tablaExiste: Boolean(previa.tabla_existe) };
    mensaje("previa-exportar-bd", previa.mensaje || "Vista previa lista.",
      previa.rechazadas ? "aviso-msg" : "exito");
  } catch (error) {
    estado.previaExportar = null;
    mensaje("resultado-exportar-bd", "", "exito");
    falloExportarVisible("previa-exportar-bd", error.message);
  } finally { actualizarBotonExportar(); }
});
function datosConexionExportar() {
  const tipo = tipoExportarElegido();
  if (!tipo) {
    falloExportarVisible("mensaje-exportar-bd", "Elige primero el tipo de base de datos.");
    $("expbd-tipo").focus();
    return null;
  }
  if (tipo.archivo) {
    const ruta = $("expbd-archivo").value.trim();
    if (!ruta) {
      falloExportarVisible("mensaje-exportar-bd",
        "Escribe la ruta del archivo de la base de datos.");
      $("expbd-archivo").focus();
      return null;
    }
    return { tipo: tipo.id, servidor: "", puerto: tipo.puerto || null,
      base_datos: ruta, usuario: "",
      contrasena: tipo.id === "access"
        ? $("expbd-archivo-contrasena").value : "" };
  }
  const servidor = $("expbd-servidor").value.trim();
  const nombre = $("expbd-nombre").value.trim();
  if (!servidor || !nombre) {
    falloExportarVisible("mensaje-exportar-bd",
      "Escribe el servidor y el nombre de la base de datos.");
    $(servidor ? "expbd-nombre" : "expbd-servidor").focus();
    return null;
  }
  const puerto = parseInt($("expbd-puerto").value, 10) || tipo.puerto || null;
  if (puerto !== null && (puerto < 1 || puerto > 65535)) {
    falloExportarVisible("mensaje-exportar-bd",
      "El puerto debe ser un número entre 1 y 65535.");
    $("expbd-puerto").focus();
    return null;
  }
  return { tipo: tipo.id, servidor, puerto, base_datos: nombre,
    usuario: $("expbd-usuario").value.trim(),
    contrasena: $("expbd-contrasena").value };
}
function rutaExportarBd() {
  return "/api/proyectos/" + encodeURIComponent(estado.proyectoId) +
    "/salidas/" + encodeURIComponent(estado.salidaElegida) + "/exportar-bd";
}
$("expbd-probar").addEventListener("click", async () => {
  if (!estado.proyectoId || !estado.salidaElegida) {
    falloExportarVisible("mensaje-exportar-bd", "Elige primero una salida.");
    return;
  }
  const datos = datosConexionExportar();
  if (!datos) return;
  const boton = $("expbd-probar");
  boton.disabled = true;
  try {
    const resultado = await apiJson(rutaExportarBd() + "/probar", "POST", datos);
    if (!resultado || !resultado.ok) {
      invalidarPruebaExportar();
      falloExportarVisible("mensaje-exportar-bd",
        (resultado && (resultado.mensaje || resultado.detalle)) ||
        "No se ha podido conectar con la base de datos.");
      return;
    }
    const tablas = (resultado.tablas || []).map((t) =>
      typeof t === "object" && t !== null ? (t.nombre || "") : String(t))
      .filter(Boolean);
    limpiarPreviaExportar(true);
    estado.exportacionProbada = true;
    const selector = $("expbd-tabla");
    selector.innerHTML = '<option value="">Elige la tabla destino…</option>' +
      tablas.map((t) => '<option value="' + escapar(t) + '">' +
        escapar(t) + "</option>").join("") +
      '<option value="__nueva__">＋ Crear una tabla nueva…</option>';
    selector.disabled = false;
    $("expbd-tabla-nueva-envoltura").hidden = true;
    actualizarBotonExportar();
    mensaje("mensaje-exportar-bd",
      (resultado.mensaje || "Conexión correcta.") +
      (tablas.length
        ? " Elige la tabla destino."
        : " Todavía no hay tablas: crea una nueva para exportar."),
      tablas.length ? "exito" : "aviso-msg");
  } catch (error) {
    invalidarPruebaExportar();
    falloExportarVisible("mensaje-exportar-bd", error.message);
  } finally { boton.disabled = false; }
});
$("formulario-exportar-bd").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  if (!estado.proyectoId || !estado.salidaElegida) {
    falloExportarVisible("resultado-exportar-bd", "Elige primero una salida.");
    return;
  }
  if (!estado.exportacionProbada) {
    falloExportarVisible("resultado-exportar-bd",
      "Prueba primero la conexión con el botón «Probar conexión».");
    $("expbd-probar").focus();
    return;
  }
  const tablaDestino = tablaDestinoExportar();
  if (!tablaDestino) {
    falloExportarVisible("resultado-exportar-bd",
      $("expbd-tabla").value === "__nueva__"
        ? "Escribe el nombre de la tabla nueva."
        : "Elige la tabla destino.");
    $($("expbd-tabla").value === "__nueva__"
      ? "expbd-tabla-nueva" : "expbd-tabla").focus();
    return;
  }
  const modo = modoExportar();
  const clave = claveExportar();
  if (modo === "actualizar" && !clave.length) {
    falloExportarVisible("resultado-exportar-bd",
      "Marca al menos una columna como clave para actualizar por clave.");
    const primera = $("expbd-clave").querySelector("input");
    if (primera) primera.focus();
    return;
  }
  const datos = datosConexionExportar();
  if (!datos) return;
  const previa = estado.previaExportar || {};
  const queTabla = previa.tablaExiste
    ? "actualizar la tabla existente «" + tablaDestino + "»"
    : "crear la tabla nueva «" + tablaDestino + "»";
  const queFilas = modo === "actualizar"
    ? "insertar " + (previa.insertarian || 0) + " filas y actualizar " +
      (previa.actualizarian || 0) + " por clave"
    : "añadir " + (previa.insertarian || 0) + " filas";
  if (!await confirmarCapa({ titulo: "¿Escribir en esa base de datos?",
      texto: "Confirmación expresa de escritura: vas a " + queTabla +
        " y " + queFilas + " en esa base de datos. Es una acción " +
        "separada de traer datos, que siempre es en solo lectura.",
      aceptar: "Escribir ahora", neutro: true })) {
    mensaje("resultado-exportar-bd",
      "No se ha enviado nada: tus datos siguen en este equipo.", "aviso-msg");
    return;
  }
  const boton = $("expbd-exportar");
  boton.disabled = true;
  $("expbd-probar").disabled = true;
  try {
    const resultado = await apiJson(rutaExportarBd(), "POST",
      Object.assign({}, datos, { tabla_destino: tablaDestino, modo, clave,
        confirmado: true }));
    const texto = (resultado && resultado.mensaje) ||
      "Exportado a la tabla «" +
      ((resultado && resultado.tabla) || tablaDestino) + "».";
    limpiarPreviaExportar(false);
    mensaje("mensaje-exportar-bd", "", "exito");
    mensaje("resultado-exportar-bd", texto, "exito");
    mostrarExitoExportar("✓ " + texto);
  } catch (error) {
    // Sin perder lo escrito: el formulario queda como estaba para corregir.
    falloExportarVisible("resultado-exportar-bd", error.message);
  } finally {
    $("expbd-contrasena").value = "";
    $("expbd-archivo-contrasena").value = "";
    $("expbd-probar").disabled = false;
    actualizarBotonExportar();
  }
});

/* ---------- 5 · Informes ---------- */
function mostrarTrabajandoDashboard() {
  const lienzo = $("dashboard-lienzo");
  if (lienzo) {
    lienzo.setAttribute("aria-busy", "true");
    /* Un solo aviso visible de carga, en el lienzo y con titular;
       la barra ya no lo repite. Si ya hay piezas verdaderas
       pintadas no se pisan: queda el anuncio para lector. */
    if (!lienzo.querySelector("[data-pieza]") &&
        !lienzo.querySelector(".aviso-carga-panel") &&
        window.PanelDashboard &&
        PanelDashboard.avisoCargaPanelHtml) {
      lienzo.innerHTML = PanelDashboard.avisoCargaPanelHtml();
    }
  }
  anunciar("Trabajando: cargando tu dashboard.");
}
function quitarTrabajandoDashboard() {
  const lienzo = $("dashboard-lienzo");
  if (lienzo) lienzo.removeAttribute("aria-busy");
  const guardado = $("dashboard-guardado");
  if (guardado && guardado.textContent.startsWith("Trabajando")) {
    guardado.textContent = "";
  }
  /* El anuncio de espera no queda clavado para el lector cuando
     las cifras ya están: se retira al terminar la carga. */
  const anuncio = $("anuncio");
  if (anuncio && /^(Trabajando|Calculando)/.test(anuncio.textContent)) {
    anuncio.textContent = "Dashboard listo.";
  }
}
let secuenciaCargaDashboard = 0;
let promesaCargaDashboard = null;
async function cargarInformes() {
  /* Promesa compartida: quien necesite el panel ya pintado espera a esta carga en vez de
     competir en fondo con ella. */
  const promesa = cargarInformesReal();
  promesaCargaDashboard = promesa;
  try { await promesa; } finally {
    if (promesaCargaDashboard === promesa) {
      promesaCargaDashboard = null;
    }
  }
}
async function cargarInformesReal() {
  /* Dice que trabaja antes de esperar al servidor: con
     100.000 filas la pantalla anterior no se queda en silencio.
     Foto del proyecto y secuencia: una respuesta vieja nunca
     pinta piezas del proyecto anterior sobre el nuevo. */
  const proyectoId = estado.proyectoId;
  const secuencia = ++secuenciaCargaDashboard;
  if (window.PanelDashboard) PanelDashboard.limpiarParaProyecto(proyectoId);
  /* Umbral desde el inicio de la carga: el esqueleto dentro de cada tarjeta tampoco se enseña
     antes de 400 ms, aunque el armazón llegue a los ~127 ms. */
  if (window.PanelDashboard &&
      PanelDashboard.iniciarUmbralEsqueleto) {
    PanelDashboard.iniciarUmbralEsqueleto();
  }
  mostrarTrabajandoDashboard();
  /* La forma guardada del panel se pide a la
     vez que el dashboard, pero el esqueleto solo se pinta si la
     espera pasa de 400 ms (sin parpadeo en esperas cortas) y nunca
     sobre cifras verdaderas ya pintadas. A los 30 s sin respuesta,
     aviso en el hueco con salida, sin abortar en silencio. */
  let cargaTerminada = false;
  let esqueletoPintado = false;
  const vigente = () => !cargaTerminada &&
    secuencia === secuenciaCargaDashboard &&
    proyectoId === estado.proyectoId;
  const promesaEsqueleto = proyectoId
    ? api("/api/proyectos/" + encodeURIComponent(proyectoId) +
        "/dashboard/esqueleto").catch(() => null)
    : Promise.resolve(null);
  const temporizadorEsqueleto = setTimeout(async () => {
    const datos = await promesaEsqueleto;
    if (vigente() && window.PanelDashboard &&
        PanelDashboard.pintarEsqueleto) {
      esqueletoPintado = PanelDashboard.pintarEsqueleto(datos);
    }
  }, (window.PanelDashboard &&
    PanelDashboard.UMBRAL_ESQUELETO_MS) || 400);
  const temporizadorLimite = setTimeout(() => {
    if (vigente() && window.PanelDashboard &&
        PanelDashboard.marcarEsperaLarga) {
      PanelDashboard.marcarEsperaLarga(() => cargarInformes());
    }
  }, (window.PanelDashboard && PanelDashboard.ESPERA_LARGA_MS) ||
    30000);
  try {
    await refrescarProyecto();
    if (secuencia !== secuenciaCargaDashboard ||
        proyectoId !== estado.proyectoId) return;
    /* Primero el armazón sin cifras
       (cabecera, filtros y cada pieza calculando en su hueco) y
       después cada cifra por su propia petición, en cualquier
       orden, con el resto del panel vivo. */
    const dashboard = await api("/api/proyectos/" +
      encodeURIComponent(proyectoId) + "/dashboard?sin_cifras=1");
    if (secuencia !== secuenciaCargaDashboard ||
        proyectoId !== estado.proyectoId) return;
    estado.dashboard = dashboard;
    const focoAntes = document.activeElement &&
      document.activeElement.id ? document.activeElement.id : null;
    pintarDashboard();
    /* Llegada sin robo de foco: si pintar el armazón tiró
       el foco a BODY, vuelve al control donde estaba. */
    if (focoAntes && document.activeElement === document.body) {
      const destino = document.getElementById(focoAntes);
      if (destino) destino.focus({ preventScroll: true });
    }
    if (window.PanelDashboard &&
        PanelDashboard.cargarPiezasCalculando) {
      await PanelDashboard.cargarPiezasCalculando();
      if (secuencia !== secuenciaCargaDashboard ||
          proyectoId !== estado.proyectoId) return;
    }
    pintarFormularioInforme();
    /* La foto automática de cierre tomada al abrir se
       declara con su fecha real, no nace en silencio. */
    const fotosCreadas = dashboard.fotos_historicas_creadas || [];
    if (fotosCreadas.length) {
      const textoFotos = fotosCreadas.map((foto) => foto.anuncio).join(" ");
      /* Si el anuncio menciona la casa de
         los límites (foto retirada por retención), el mensaje la
         enlaza en vez de mandarla a buscar. */
      if (textoFotos.includes("«Qué promete ETLMaster»") &&
          window.PanelDashboard &&
          PanelDashboard.abrirQuePromete) {
        mensajeConAccion("mensaje-informes", textoFotos, "exito",
          "Qué promete ETLMaster",
          () => PanelDashboard.abrirQuePromete());
      } else {
        mensaje("mensaje-informes", textoFotos, "exito");
      }
      /* La foto automática no pisa el
         anuncio único de fuente tarde al entrar; van juntos en
         la misma región viva, una sola vez. */
      const previo = $("anuncio").textContent || "";
      anunciar(textoFotos + (previo.includes("llega tarde")
        ? " " + previo : ""));
    } else {
      mensaje("mensaje-informes", "", "exito");
    }
  } catch (error) {
    if (secuencia === secuenciaCargaDashboard &&
        proyectoId === estado.proyectoId) {
      /* Error en su hueco SIEMPRE, también
         si llega antes del esqueleto: aviso llano con reintentar,
         nunca pantalla vacía ni detalle crudo del servidor. */
      const detalleLlano = error && error.estadoHttp &&
          error.estadoHttp < 500
        ? error.message
        : "La aplicación no ha respondido al cargar el panel. " +
          "Comprueba que sigue en marcha en este equipo.";
      mensaje("mensaje-informes",
        "No se ha podido cargar el panel. " + detalleLlano, "fallo");
      if (window.PanelDashboard &&
          PanelDashboard.pintarErrorEspera) {
        PanelDashboard.pintarErrorEspera(detalleLlano,
          () => cargarInformes());
      }
      anunciar("No se ha podido cargar el panel: el aviso con " +
        "reintentar está en su hueco.");
    }
  } finally {
    cargaTerminada = true;
    clearTimeout(temporizadorEsqueleto);
    clearTimeout(temporizadorLimite);
    if (secuencia === secuenciaCargaDashboard) quitarTrabajandoDashboard();
  }
}
function tablaInformeHtml(informe, columnas, filas) {
  if (!columnas.length) return tablaHtml(columnas, filas);
  let html = '<table class="datos"><thead><tr>';
  for (const columna of columnas) {
    html += '<th scope="col">' + escapar(columna.nombre) +
      (columna.tipo ? ' <span class="suave">(' + escapar(nombreTipo(columna.tipo)) + ")</span>" : "") +
      "</th>";
  }
  html += "</tr></thead><tbody>";
  for (const fila of filas || []) {
    html += "<tr>" + columnas.map((columna) => {
      /* Estadística: los conteos son enteros, el resto importe con coma. */
      const esConteo = informe.tipo === "estadistica" &&
        ["Valores", "Valores atípicos"].includes(fila.concepto);
      const valor = esConteo && typeof fila[columna.nombre] === "number"
        ? numeroAgrupado(fila[columna.nombre])
        : formatearValorPanel(fila[columna.nombre], columna, false);
      return "<td>" + escapar(valor) + "</td>";
    }).join("") + "</tr>";
  }
  html += "</tbody>";
  if (informe.total !== null && informe.total !== undefined) {
    const campos = Math.max(1, (informe.agrupar || []).length);
    const columnaMedida = columnas[columnas.length - 1];
    html += '<tfoot><tr><td colspan="' + campos + '">Total</td><td>' +
      escapar(formatearValorPanel(informe.total, columnaMedida, false)) +
      "</td></tr></tfoot>";
  }
  return html + "</table>";
}
function graficoInformeHtml(informe, idResumen) {
  const grafico = informe.grafico;
  if (!grafico || !(grafico.datos || []).length) return "";
  const valores = grafico.datos.map((dato) =>
    typeof dato.valor === "number" ? dato.valor : 0);
  const minimo = Math.min(0, ...valores);
  const maximo = Math.max(0, ...valores);
  const rango = maximo - minimo || 1;
  const cero = ((0 - minimo) / rango) * 100;
  /* Paleta distinguible sin depender solo del color:
     cada barra lleva su serie con trama propia, su etiqueta y su
     valor; el resumen textual dice las mismas cifras en palabras. */
  const filas = grafico.datos.map((dato, indice) => {
    const valor = typeof dato.valor === "number" ? dato.valor : 0;
    const extremo = ((valor - minimo) / rango) * 100;
    const izquierda = Math.min(cero, extremo);
    /* Sin valor (p. ej. porcentaje con denominador cero) no hay barra:
       una barrita mínima parecería un valor pequeño. */
    const anchura = dato.valor === null || dato.valor === undefined
      ? 0 : Math.max(0.7, Math.abs(extremo - cero));
    return '<div class="fila-barra"><span class="etiqueta-barra">' + escapar(dato.etiqueta) +
      '</span><span class="pista-barra"><span class="eje-barra" style="left:' + cero +
      '%"></span><span class="barra-informe serie-' + (indice % 6) +
      (valor < 0 ? " negativa" : "") +
      '" style="left:' + izquierda + "%;width:" + anchura + '%"></span></span>' +
      '<span class="valor-barra">' +
      escapar(dato.valor === null || dato.valor === undefined ? "—"
        : formatearNumeroPanel(dato.valor,
            { tipo: grafico.tipo_columna || "numero" })) + "</span></div>";
  }).join("");
  const notaCategorias = grafico.datos.length > 30
    ? '<p class="nota-categorias">Hay ' + grafico.datos.length +
      ' categorías: desplaza la lista para verlas todas; la tabla ' +
      'exacta las lleva enteras.</p>' : "";
  return '<div class="grafico-barras"><h4>Gráfico de barras · ' +
    escapar(grafico.columna) + '</h4><div class="grafico-barras-datos" role="img" ' +
    'aria-label="Gráfico de barras de ' + escapar(grafico.columna) + ". " +
    escapar(informe.resumen_texto || "") +
    '. Los valores exactos están en la tabla."' +
    (idResumen ? ' aria-describedby="' + escapar(idResumen) + '"' : "") +
    ">" + filas + "</div>" +
    notaCategorias + "</div>";
}
function pintarCierreInformes(dashboard) {
  /* Cierre con logro y un solo siguiente paso, con los
     textos de Marketing y cifras reales del proyecto. Sin confeti,
     sin rachas ni presión. No hay mecanismo de aviso mensual: se
     declara en vez de prometerse. */
  const zona = $("cierre-informes");
  const cierre = (dashboard.calidad_proyecto && dashboard.calidad_proyecto.cierre) || {};
  const listos = cierre.informes_listos || 0;
  if (!listos && !cierre.pieza_r_en_espera) { zona.hidden = true; zona.innerHTML = ""; return; }
  zona.hidden = false;
  const filas = cierre.filas_preparadas || 0;
  const textoInformes = listos === 1
    ? "1 informe listo para enseñar"
    : listos + " informes listos para enseñar";
  const logro = cierre.pieza_r_en_espera
    ? "<strong>Casi está.</strong> Tu resultado está listo; solo queda " +
      "en espera la pieza que necesita R, porque falta R, y el resto " +
      "funciona igual sin inventar ningún contraste. Puedes seguir " +
      "sin ella o descargar la última versión de R desde el enlace " +
      "oficial de CRAN de aquí mismo, instalarla y pulsar " +
      "«Comprobar R»."
    : "<strong>Ya está.</strong> Hoy: " +
      (filas ? numeroAgrupado(filas) +
        (filas === 1 ? " fila preparada y " : " filas preparadas y ") : "") +
      textoInformes + ". Nada se ha perdido por el camino: lo apartado " +
      "sigue visible cuando quieras mirarlo.";
  zona.innerHTML = "<h2>Cierre</h2>" +
    '<p class="cierre-logro">' + logro + "</p>" +
    "<p>La próxima vez no empiezas de cero: suelta el archivo nuevo y " +
    "repites este mismo camino.</p>" +
    '<div class="fila-botones">' +
    (cierre.pieza_r_en_espera ? accionesRHtml("") : "") +
    '<button type="button" class="boton" id="cierre-repetir">Repetir con el archivo de ' +
    escapar(cierre.mes_siguiente || "el mes que viene") + "</button>" +
    '<button type="button" class="boton secundario" id="cierre-guardar">Guardar y cerrar</button>' +
    "</div>" +
    '<p class="suave" id="cierre-guardado"></p>' +
    '<p class="suave">De momento no hay avisos automáticos cada mes: ' +
    "cuando llegue el archivo nuevo, repites desde aquí o desde " +
    "«Tu trabajo de este mes» en Proyectos.</p>";
  $("cierre-repetir").addEventListener("click", () => {
    /* Repetir es la acción que dice el botón: se va a Llegada a
       recargar el archivo nuevo sin rehacer los pasos. */
    mostrarEtapa("llegada");
    mensaje("mensaje-subida",
      "Proyecto abierto para repetir.", "exito");
  });
  $("cierre-guardar").addEventListener("click", async () => {
    try {
      const resultado = await apiJson("/api/proyectos/" +
        encodeURIComponent(estado.proyectoId) + "/guardar-cierre", "POST", {});
      estado.guardadoEn = new Date();
      pintarFranja();
      $("cierre-guardado").textContent = resultado.mensaje;
      mensaje("mensaje-informes", resultado.mensaje, "exito");
    } catch (error) { mensaje("mensaje-informes", error.message, "fallo"); }
  });
}
function pintarCalidadProyecto(dashboard) {
  /* Propiedades del proyecto activo: dashboard de calidad de datos
     en Proyectos, nunca en la pestaña Dashboard. */
  const zona = $("calidad-proyecto-activo");
  if (!zona) return;
  zona.hidden = false;
  const nombre = dashboard.proyecto ? dashboard.proyecto.nombre : "";
  $("calidad-proyecto-nombre").textContent =
    "Proyecto activo: «" + nombre + "». Calidad y frescura del " +
    "resultado, filas, fuentes, salidas, avisos y actividad de " +
    "este proyecto, siempre aquí en Proyectos.";
  const resumenActivo = proyectosCache.find((x) => x.id === estado.proyectoId);
  const lineaCalidad = $("calidad-proyecto-estado");
  if (lineaCalidad && resumenActivo && resumenActivo.calidad_resultado) {
    lineaCalidad.textContent = resumenActivo.calidad_resultado.texto;
    lineaCalidad.className = "calidad-resultado calidad-" +
      resumenActivo.calidad_resultado.codigo;
  }
  const elementos = (dashboard.calidad_proyecto &&
    dashboard.calidad_proyecto.elementos) || [];
  $("elementos-dashboard").innerHTML = elementos.map((elemento) => {
    const detalle = elemento.id === "actividad" && elemento.detalle
      ? "<ul>" + String(elemento.detalle).split("\n").map((linea) =>
        "<li>" + escapar(linea) + "</li>").join("") + "</ul>"
      : (elemento.detalle ? '<p class="suave">' + escapar(elemento.detalle) + "</p>" : "");
    return '<div class="tarjeta elemento-defecto"><h3>' + escapar(elemento.titulo) +
      '</h3><div class="elemento-valor">' + escapar(
        typeof elemento.valor === "number"
          ? (Number.isInteger(elemento.valor)
            ? numeroAgrupado(elemento.valor)
            : formatearNumeroPanel(elemento.valor, { tipo: "numero" }))
          : valorCelda(elemento.valor)) + "</div>" + detalle + "</div>";
  }).join("") ||
    '<div class="tarjeta"><p class="suave">Cuando tengas salidas, aquí verás sus totales.</p></div>';
  pintarCierreInformes(dashboard);
}
function pintarDashboard() {
  const dashboard = estado.dashboard || { informes: [], salidas: [] };
  /* Aviso de la pasada fallida al entrar
     en el Dashboard, además de en Programar. */
  /* El aviso de última pasada es proceso y no se pinta en
     el Dashboard; sigue en Programar y en el resumen de Proyectos. */
  $("aviso-ultima-pasada-dashboard").innerHTML = "";
  const piezasPanel = ((dashboard.paneles || [])[0] || {}).definicion;
  $("informes-resumen-hoy").textContent =
    (dashboard.informes || []).length
      ? "Solo llega lo conectado a la pieza Salida a Dashboard en 4 · Salida al ejecutar el banco: " +
        "las cifras exactas mandan, sin piezas de proceso."
      : "Todavía no hay ningún resultado: conecta una pieza a la " +
        "pieza Salida a Dashboard en 4 · Salida, pulsa «▶ Ejecutar banco» y nacerá aquí como tarjeta.";
  const proyectoNombre = dashboard.proyecto ? dashboard.proyecto.nombre : "";
  $("cabecera-impresion-informes").innerHTML =
    "<h1>Dashboard de «" + escapar(proyectoNombre) + "»</h1>" +
    "<p>" + escapar(new Date().toLocaleDateString("es-ES",
      { timeZone: "Europe/Madrid", day: "numeric", month: "long", year: "numeric" })) +
    " · Cifras exactas de lo conectado a la Salida.</p>";
  if (window.PanelDashboard) window.PanelDashboard.pintar(dashboard);
}
async function exportarCopia(informeId, formato, confirmarAntiguo) {
  try {
    const respuesta = await fetch("/api/proyectos/" +
      encodeURIComponent(estado.proyectoId) + "/informes/" +
      encodeURIComponent(informeId) + "/exportar-copia", {
        method: "POST",
        headers: Object.assign({ "Content-Type": "application/json" },
          csrfServidor ? { "X-CSRF-Token": csrfServidor } : {}),
        body: JSON.stringify({ formato, confirmar_antiguo: Boolean(confirmarAntiguo) }),
      });
    if (!respuesta.ok) {
      const datos = await respuesta.json().catch(() => null);
      const texto = datos && (datos.detalle || datos.detail);
      throw new Error(texto && typeof texto === "string" ? texto
        : "Algo ha fallado y no se ha guardado nada. Inténtalo de nuevo.");
    }
    const cabecera = respuesta.headers.get("Content-Disposition") || "";
    const coincidencia = cabecera.match(/filename\*=UTF-8''([^;]+)/) ||
      cabecera.match(/filename="([^"]+)"/);
    const nombre = coincidencia
      ? decodeURIComponent(coincidencia[1]) : "informe." + formato;
    const enlace = document.createElement("a");
    enlace.href = URL.createObjectURL(await respuesta.blob());
    enlace.download = nombre;
    document.body.appendChild(enlace);
    enlace.click();
    enlace.remove();
    URL.revokeObjectURL(enlace.href);
    await cargarInformes();
    mensaje("mensaje-informes", "Copia fija de hoy exportada.", "exito");
  } catch (error) {
    /* Con cambios sin ejecutar se ofrece congelar el resultado anterior
       con su fecha (confirmar_antiguo); el resto de errores, tal cual
       vienen del servidor (p. ej. Parquet sin el extra instalado). */
    if (!confirmarAntiguo && /cambios sin ejecutar/i.test(error.message) &&
        await confirmarCapa({
          titulo: "¿Congelar el resultado anterior?",
          texto: error.message + " Se congelará con su fecha.",
          aceptar: "Congelar el anterior", peligro: false })) {
      exportarCopia(informeId, formato, true);
      return;
    }
    mensaje("mensaje-informes", error.message, "fallo");
  }
}
function pintarFormularioInforme() {
  const salidas = (estado.dashboard && estado.dashboard.salidas) || [];
  const selector = $("informe-salida");
  const anterior = selector.value;
  selector.innerHTML = salidas.length
    ? salidas.map((s) => '<option value="' + escapar(s.id) + '">' +
      escapar(s.nombre) + "</option>").join("")
    : '<option value="">Primero necesitas una salida en la etapa 3</option>';
  if (salidas.some((s) => s.id === anterior)) selector.value = anterior;
  pintarCamposInforme();
}
const AYUDAS_TIPO_INFORME = {
  informe: "Agrupa la salida por uno o más campos y calcula contar, sumar, " +
    "media, mediana y demás medidas.",
  estadistica: "Media, mediana, desviación típica, cuartiles y valores " +
    "atípicos de una columna numérica, calculado con R en tu equipo. " +
    "Si R falta, solo falla este elemento; el resto del dashboard sigue.",
  r: "Mediana por grupo y valores atípicos calculados con R en tu equipo. " +
    "Si R falta, solo falla este elemento; el resto del dashboard sigue.",
};
function pintarCamposInforme(agruparElegidos, campoElegido, baseElegida) {
  const salidas = (estado.dashboard && estado.dashboard.salidas) || [];
  const salida = salidas.find((s) => s.id === $("informe-salida").value);
  const esquema = salida ? (salida.esquema || []) : [];
  const tipo = $("informe-tipo").value;
  $("informe-tipo-ayuda").textContent = AYUDAS_TIPO_INFORME[tipo] || "";
  $("informe-agrupar-envoltura").hidden = tipo === "estadistica";
  $("informe-medida-envoltura").hidden = tipo !== "informe";
  $("informe-agrupar-etiqueta").textContent = tipo === "r"
    ? "Agrupar por (un campo, por ejemplo el canal)"
    : "Agrupar por (uno o más campos, sin máximo)";
  $("informe-campo-etiqueta").textContent = tipo === "informe"
    ? "Campo a medir" : "Columna numérica a resumir";
  const marcados = agruparElegidos || Array.from(
    $("informe-agrupar").querySelectorAll("input:checked")).map((c) => c.value);
  $("informe-agrupar").innerHTML = esquema.length
    ? esquema.map((c) => '<label><input type="checkbox" value="' + escapar(c.nombre) +
      '"' + (marcados.includes(c.nombre) ? " checked" : "") + "> " +
      escapar(c.nombre) + ' <span class="suave">(' + escapar(nombreTipo(c.tipo)) +
      ")</span></label>").join("")
    : '<span class="suave">La salida elegida todavía no tiene columnas que mostrar.</span>';
  const medida = $("informe-medida").value;
  // Estadística y R solo admiten columnas numéricas: se filtra como sumar.
  pintarOpcionesCampoMedida($("informe-campo-medida"), esquema,
    tipo === "informe" ? medida : "sumar",
    campoElegido || $("informe-campo-medida").value);
  $("campo-medida-envoltura").hidden = tipo === "informe" && medida === "contar";
  pintarOpcionesCampoMedida($("informe-campo-base"), esquema, "porcentaje",
    baseElegida || $("informe-campo-base").value);
  $("campo-base-envoltura").hidden =
    !(tipo === "informe" &&
      (medida === "porcentaje" || medida === "media_ponderada"));
  document.querySelector('label[for="informe-campo-base"]').textContent =
    medida === "media_ponderada" ? "Columna que hace de peso"
      : "Respecto a qué columna";
}
function reiniciarFormularioInforme() {
  estado.informeEditando = null;
  $("titulo-formulario-informe").textContent = "Editar informe";
  $("guardar-informe").textContent = "Guardar cambios";
  $("cancelar-edicion-informe").hidden = false;
  $("cancelar-edicion-informe").textContent = "Cancelar edición";
  $("informe-nombre").value = "";
  $("informe-tipo").value = "informe";
  $("informe-medida").value = "contar";
  pintarCamposInforme([], "");
}
function editarInforme(informeId) {
  const informe = ((estado.dashboard && estado.dashboard.informes) || [])
    .find((item) => item.id === informeId);
  if (!informe) return;
  estado.informeEditando = informe.id;
  $("titulo-formulario-informe").textContent = "Editar informe";
  $("guardar-informe").textContent = "Guardar cambios";
  $("cancelar-edicion-informe").hidden = false;
  $("cancelar-edicion-informe").textContent = "Cancelar edición";
  $("tarjeta-formulario-informe").hidden = false;
  $("informe-nombre").value = informe.nombre;
  $("informe-tipo").value = informe.tipo || "informe";
  $("informe-salida").value = informe.salida_id;
  if (informe.tipo === "informe" || !informe.tipo) {
    $("informe-medida").value = informe.medida;
  }
  pintarCamposInforme(informe.agrupar || [], informe.campo_medida || "",
    informe.campo_base || "");
  mensaje("mensaje-formulario-informe",
    "Estás editando «" + informe.nombre + "».",
    "exito");
  desplazarA($("tarjeta-formulario-informe"));
  $("informe-nombre").focus();
}
/* Modo presentación e imprimir: presentación quita los
   controles de edición y de gestión; imprimir o guardar foto usa
   la hoja de impresión, solo con las tarjetas y su procedencia. */
$("modo-presentacion-informes").addEventListener("click", () => {
  const seccion = $("etapa-informes");
  const activar = !seccion.classList.contains("presentacion");
  seccion.classList.toggle("presentacion", activar);
  const boton = $("modo-presentacion-informes");
  boton.setAttribute("aria-pressed", String(activar));
  boton.textContent = activar ? "Salir de presentación" : "Modo presentación";
  anunciar(activar
    ? "Modo presentación: tarjetas limpias, sin controles de edición."
    : "Presentación cerrada: vuelven los controles.");
});
$("imprimir-informes").addEventListener("click", () => window.print());
$("ir-construir-banco").addEventListener("click", () => {
  /* Solo al pulsar: nada de redirecciones automáticas. Los informes
     nuevos nacen como piezas del banco y se envían al dashboard. */
  mostrarEtapa("salida");
  $("seccion-banco").scrollIntoView({ behavior: "smooth", block: "start" });
});
$("cancelar-edicion-informe").addEventListener("click", () => {
  const editando = estado.informeEditando;
  reiniciarFormularioInforme();
  $("tarjeta-formulario-informe").hidden = true;
  mensaje("mensaje-informes", "Edición cancelada.", "exito");
});
$("informe-salida").addEventListener("change", () => pintarCamposInforme([], ""));
$("informe-medida").addEventListener("change", () => pintarCamposInforme());
$("informe-tipo").addEventListener("change", () => pintarCamposInforme());
$("formulario-informe").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const tipo = $("informe-tipo").value;
  const agrupar = Array.from(
    $("informe-agrupar").querySelectorAll("input:checked")).map((c) => c.value);
  if (tipo === "informe" && !agrupar.length) {
    mensaje("mensaje-formulario-informe",
      "Elige al menos un campo para agrupar el informe; puedes elegir dos o más, sin máximo.",
      "fallo");
    return;
  }
  if (tipo === "r" && agrupar.length !== 1) {
    mensaje("mensaje-formulario-informe",
      "Elige el campo por el que quieres agrupar el análisis con R: uno solo, por ejemplo el canal.",
      "fallo");
    return;
  }
  if (!$("informe-nombre").value.trim()) {
    mensaje("mensaje-formulario-informe",
      "Escribe el nombre del informe.", "fallo");
    $("informe-nombre").focus();
    return;
  }
  if (!$("informe-salida").value) {
    mensaje("mensaje-formulario-informe",
      "Elige la salida de la que sale el informe.", "fallo");
    $("informe-salida").focus();
    return;
  }
  const medida = $("informe-medida").value;
  const editando = estado.informeEditando;
  if (!editando) {
    mensaje("mensaje-formulario-informe",
      "Los resultados nuevos se construyen como piezas del banco " +
      "en «4 · Salida»: conéctalos a la pieza Salida a Dashboard " +
      "y pulsa «▶ Ejecutar banco». Este formulario solo edita informes " +
      "guardados de antes.", "fallo");
    return;
  }
  const desbloquear = bloquearDobleEnvio(evento.target);
  if (!desbloquear) return;
  try {
    await apiJson("/api/proyectos/" + encodeURIComponent(estado.proyectoId) + "/informes/" +
      encodeURIComponent(editando), "PUT", {
        nombre: $("informe-nombre").value.trim(),
        salida_id: $("informe-salida").value,
        agrupar: tipo === "estadistica" ? [] : agrupar,
        medida,
        campo_medida: tipo === "informe" && medida === "contar"
          ? null : $("informe-campo-medida").value,
        campo_base: tipo === "informe" &&
          (medida === "porcentaje" || medida === "media_ponderada")
          ? $("informe-campo-base").value : null,
        tipo,
      });
    reiniciarFormularioInforme();
    $("tarjeta-formulario-informe").hidden = true;
    await cargarInformes();
    mensaje("mensaje-informes", "Informe editado correctamente.", "exito");
  } catch (error) { mensaje("mensaje-formulario-informe", error.message, "fallo"); }
  finally { desbloquear(); }
});

/* Copia fija de hoy de un informe a base de datos */
function tipoCopiaBdElegido() {
  const valor = $("copia-bd-tipo").value;
  return estado.tiposBaseDatos.find((t) => String(t.id) === valor) || null;
}
function modoCopiaBd() {
  const elegido = document.querySelector('input[name="copia-bd-modo"]:checked');
  return elegido ? elegido.value : "insertar";
}
function tablaDestinoCopiaBd() {
  return $("copia-bd-tabla-nueva").value.trim() ||
    $("copia-bd-tabla-existente").value;
}
function claveCopiaBd() {
  return Array.from($("copia-bd-clave").querySelectorAll("input:checked"))
    .map((c) => c.value);
}
function actualizarBotonCopiaBd() {
  $("copia-bd-exportar").disabled = !(estado.copiaBdProbada &&
    tablaDestinoCopiaBd() &&
    (modoCopiaBd() !== "actualizar" || claveCopiaBd().length > 0));
}
function invalidarPruebaCopiaBd() {
  if (estado.copiaBdProbada) {
    mensaje("mensaje-copia-bd", "", "exito");
    mensaje("resultado-copia-bd", "", "exito");
  }
  estado.copiaBdProbada = false;
  const tablas = $("copia-bd-tabla-existente");
  tablas.innerHTML = '<option value="">Primero prueba la conexión</option>';
  tablas.disabled = true;
  actualizarBotonCopiaBd();
}
function datosConexionCopiaBd() {
  const tipo = tipoCopiaBdElegido();
  if (!tipo) {
    mensaje("mensaje-copia-bd", "Elige primero el tipo de base de datos.", "fallo");
    $("copia-bd-tipo").focus();
    return null;
  }
  if (tipo.archivo) {
    const archivo = $("copia-bd-archivo").value.trim();
    if (!archivo) {
      mensaje("mensaje-copia-bd", "Escribe la ruta del archivo de la base de datos.", "fallo");
      $("copia-bd-archivo").focus();
      return null;
    }
    return { tipo: tipo.id, servidor: "", puerto: null, base_datos: archivo,
      usuario: "", contrasena: tipo.id === "access"
        ? $("copia-bd-archivo-contrasena").value : "" };
  }
  const servidor = $("copia-bd-servidor").value.trim();
  const baseDatos = $("copia-bd-nombre").value.trim();
  if (!servidor || !baseDatos) {
    mensaje("mensaje-copia-bd",
      "Rellena el servidor y el nombre de la base de datos.", "fallo");
    return null;
  }
  return { tipo: tipo.id, servidor,
    puerto: $("copia-bd-puerto").value ? Number($("copia-bd-puerto").value) : null,
    base_datos: baseDatos, usuario: $("copia-bd-usuario").value.trim(),
    contrasena: $("copia-bd-contrasena").value };
}
function rutaCopiaBd() {
  return "/api/proyectos/" + encodeURIComponent(estado.proyectoId) + "/informes/" +
    encodeURIComponent(estado.copiaInformeId) + "/exportar-copia-bd";
}
function abrirCopiaBd(informeId) {
  const informe = ((estado.dashboard && estado.dashboard.informes) || [])
    .find((item) => item.id === informeId);
  if (!informe) return;
  estado.copiaInformeId = informe.id;
  $("copia-bd-informe-nombre").textContent = informe.nombre;
  const columnas = ((informe.tabla && informe.tabla.columnas) || []).map((c) =>
    typeof c === "string" ? { nombre: c } : c);
  $("copia-bd-clave").innerHTML = columnas.map((c) =>
    '<label><input type="checkbox" value="' + escapar(c.nombre) + '"> ' +
    escapar(c.nombre) + "</label>").join("");
  $("copia-bd-clave").querySelectorAll("input").forEach((casilla) =>
    casilla.addEventListener("change", actualizarBotonCopiaBd));
  $("tarjeta-copia-bd").hidden = false;
  invalidarPruebaCopiaBd();
  cargarTiposBaseDatos("mensaje-copia-bd");
  desplazarA($("tarjeta-copia-bd"));
  $("copia-bd-tipo").focus();
}
function cerrarCopiaBd() {
  estado.copiaInformeId = null;
  estado.copiaBdProbada = false;
  $("tarjeta-copia-bd").hidden = true;
  $("copia-bd-contrasena").value = "";
  $("copia-bd-archivo-contrasena").value = "";
}
$("copia-bd-cancelar").addEventListener("click", cerrarCopiaBd);
$("copia-bd-tipo").addEventListener("change", () => {
  const tipo = tipoCopiaBdElegido();
  invalidarPruebaCopiaBd();
  $("copia-bd-campos").hidden = !tipo;
  if (!tipo) return;
  const esArchivo = Boolean(tipo.archivo);
  $("copia-bd-archivo-envoltura").hidden = !esArchivo;
  $("copia-bd-archivo-contrasena-envoltura").hidden = tipo.id !== "access";
  $("copia-bd-servidor-envoltura").hidden = esArchivo;
  if (!esArchivo) $("copia-bd-puerto").value = tipo.puerto || "";
});
for (const id of ["copia-bd-archivo", "copia-bd-archivo-contrasena",
  "copia-bd-servidor", "copia-bd-puerto",
  "copia-bd-nombre", "copia-bd-usuario", "copia-bd-contrasena"]) {
  $(id).addEventListener("input", invalidarPruebaCopiaBd);
}
for (const id of ["copia-bd-tabla-existente", "copia-bd-tabla-nueva"]) {
  $(id).addEventListener("input", actualizarBotonCopiaBd);
  $(id).addEventListener("change", actualizarBotonCopiaBd);
}
document.querySelectorAll('input[name="copia-bd-modo"]').forEach((radio) =>
  radio.addEventListener("change", () => {
    $("copia-bd-clave-envoltura").hidden = modoCopiaBd() !== "actualizar";
    actualizarBotonCopiaBd();
  }));
$("copia-bd-probar").addEventListener("click", async () => {
  if (!estado.copiaInformeId) return;
  const datos = datosConexionCopiaBd();
  if (!datos) return;
  $("copia-bd-probar").disabled = true;
  try {
    const resultado = await apiJson(rutaCopiaBd() + "/probar", "POST", datos);
    estado.copiaBdProbada = true;
    const tablas = resultado.tablas || [];
    const selector = $("copia-bd-tabla-existente");
    selector.innerHTML = '<option value="">Elige una tabla existente…</option>' +
      tablas.map((tabla) => '<option value="' + escapar(tabla) + '">' +
        escapar(tabla) + "</option>").join("");
    selector.disabled = false;
    mensaje("mensaje-copia-bd",
      resultado.mensaje || "Conexión correcta.", "exito");
    actualizarBotonCopiaBd();
  } catch (error) {
    estado.copiaBdProbada = false;
    mensaje("mensaje-copia-bd", error.message, "fallo");
    actualizarBotonCopiaBd();
  } finally { $("copia-bd-probar").disabled = false; }
});
$("formulario-copia-bd").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  if (!estado.copiaInformeId) return;
  if (!estado.copiaBdProbada) {
    mensaje("resultado-copia-bd",
      "Prueba primero la conexión con el botón «Probar conexión».", "fallo");
    $("copia-bd-probar").focus();
    return;
  }
  const tablaDestino = tablaDestinoCopiaBd();
  if (!tablaDestino) {
    mensaje("resultado-copia-bd",
      "Elige una tabla existente o escribe el nombre de una nueva.", "fallo");
    $("copia-bd-tabla-nueva").focus();
    return;
  }
  const modo = modoCopiaBd();
  const clave = claveCopiaBd();
  if (modo === "actualizar" && !clave.length) {
    mensaje("resultado-copia-bd",
      "Marca al menos una columna como clave para actualizar por clave.", "fallo");
    return;
  }
  const datos = datosConexionCopiaBd();
  if (!datos) return;
  const informeCopia = ((estado.dashboard && estado.dashboard.informes) || [])
    .find((item) => item.id === estado.copiaInformeId);
  const filasCopia = informeCopia && informeCopia.tabla &&
    Array.isArray(informeCopia.tabla.filas) ? informeCopia.tabla.filas.length : null;
  const esNuevaCopia = Boolean($("copia-bd-tabla-nueva").value.trim());
  if (!await confirmarCapa({ titulo: "¿Escribir en esa base de datos?",
      texto: "Confirmación expresa de escritura: vas a " +
        (esNuevaCopia ? "crear la tabla nueva «"
          : "escribir en la tabla existente «") +
        tablaDestino + "» " +
        (modo === "actualizar" ? "actualizando por clave"
          : "añadiendo filas") +
        (filasCopia === null ? "" : " con " + filasCopia + " filas") +
        " en esa base de datos. Es una acción separada de traer " +
        "datos, que siempre es en solo lectura.",
      aceptar: "Escribir ahora", neutro: true })) {
    mensaje("resultado-copia-bd",
      "No se ha escrito nada: la copia sigue solo en este equipo.", "aviso-msg");
    return;
  }
  $("copia-bd-exportar").disabled = true;
  $("copia-bd-probar").disabled = true;
  try {
    const resultado = await apiJson(rutaCopiaBd(), "POST",
      Object.assign({}, datos, { tabla_destino: tablaDestino, modo, clave,
        confirmado: true }));
    const texto = resultado.mensaje || "Copia fija de hoy guardada.";
    await cargarInformes();
    mensaje("resultado-copia-bd", texto, "exito");
    mensaje("mensaje-informes", texto, "exito");
  } catch (error) {
    mensaje("resultado-copia-bd", error.message, "fallo");
  } finally {
    $("copia-bd-contrasena").value = "";
  $("copia-bd-archivo-contrasena").value = "";
    $("copia-bd-probar").disabled = false;
    actualizarBotonCopiaBd();
  }
});

/* ---------- R: programa aparte, no viene dentro ----------
   mi decisión: ETLMaster no instala R
   automáticamente. Mientras falte, el aviso es permanente y todo
   aviso lleva el enlace oficial de CRAN para descargar la última
   versión de R y el botón «Comprobar R». */
let ultimoEstadoR = null;
/* Una sola verdad de R: cada comprobación lleva su turno y una
   respuesta vieja (la del arranque, lenta) nunca pisa a una nueva
   (la de Ajustes): banner y tarjeta dicen lo mismo siempre. */
let secuenciaComprobacionR = 0;
function pintarAvisoPermanenteR(estadoR, error) {
  /* Un «R listo» ya comprobado no se degrada a «Falta R» en la
     cabecera por un timeout de fondo mientras Ajustes dice listo
cabecera y tarjeta dicen lo mismo. */
  const yaListo = ultimoEstadoR && ultimoEstadoR.disponible &&
    ultimoEstadoR.estado === "listo";
  if (error && yaListo) { estadoR = ultimoEstadoR; error = null; }
  estadoRCabecera = error
    ? { disponible: false, estado: "sin_comprobar" } : estadoR;
  if (estadoR && estadoR.enlace_oficial &&
      String(estadoR.enlace_oficial).startsWith("https://cran.r-project.org/")) {
    document.documentElement.dataset.enlaceR = estadoR.enlace_oficial;
    document.querySelectorAll("a[href^='https://cran.r-project.org/']")
      .forEach((enlace) => { enlace.href = estadoR.enlace_oficial; });
  }
  pintarFranja();
  if (window.PanelDashboard && PanelDashboard.pintarBandaR) {
    PanelDashboard.pintarBandaR();
  }
  /* Una sola explicacion donde toca, fuera del gris. Solo
     el «sin R» confirmado (no encontrado) pone el gris total;
     comprobando, paquetes por instalar o error al comprobar no
     fingen ausencia y no bloquean exportar. */
  const zona = $("descubrimiento-r");
  if (!zona) return;
  const texto = $("descubrimiento-r-estado");
  const boton = $("banco-instalar-r");
  const nota = $("banco-instalar-r-nota");
  const listo = estadoR && estadoR.disponible && estadoR.estado === "listo";
  const anunciarSiCambia = (nuevo) => {
    /* Region propia (#anuncio-r), no la compartida, y unica via
       en vivo: el parrafo visible no lleva role=status, asi el
       mismo texto no se anuncia dos veces y
       otro aviso posterior no pisa el estado final de R. */
    if (texto.dataset.anunciado !== nuevo) {
      texto.dataset.anunciado = nuevo;
      const region = $("anuncio-r");
      if (region) region.textContent = nuevo.startsWith("Sin R")
        ? "Sin R: el banco queda en gris. El botón «Instalar R» lleva a Ayuda."
        : nuevo; else anunciar(nuevo);
    }
  };
  if (listo) {
    /* El anuncio en vivo dice el estado final tambien con R
       listo: nunca queda estancado en el «Comprobando…» del
       arranque. */
    texto.textContent = "✓ R listo " +
      (modoUso === "servidor" ? "en el servidor" : "en este equipo") +
      ": el banco ya se puede usar.";
    anunciarSiCambia(texto.textContent);
    zona.hidden = true;
    aplicarGrisBanco(false);
    return;
  }
  zona.hidden = false;
  if (error || (estadoR && estadoR.estado === "sin_comprobar")) {
    /* Error al comprobar (tambien R presente que no responde):
       no se afirma que no este instalado ni se pone el gris. */
    aplicarGrisBanco(false);
    texto.textContent = "No se ha podido comprobar si R está " +
      (modoUso === "servidor" ? "en el servidor" : "en este equipo") +
      (error ? " (" + error.message + ")" :
        estadoR.mensaje ? ": " + estadoR.mensaje : "") +
      " No se afirma que falte ni que no esté instalado: el banco " +
      "no se pone en gris por un fallo al comprobar, y tus salidas " +
      "se siguen exportando y viendo. En Ayuda puedes pulsar " +
      "«Comprobar R» otra vez.";
    boton.textContent = "Ir a Ayuda a comprobar R";
    nota.textContent = "Te lleva a Ayuda, a la tarjeta de R.";
    anunciarSiCambia(texto.textContent);
    return;
  }
  if (!estadoR) {
    /* Comprobando: se anuncia, el banco espera en gris e inerte
       sin parecer listo, y no se afirma que falte. Exportar y
       Ver datos siguen en color, sin bloquear. */
    aplicarGrisBanco(false, true);
    texto.textContent = "Comprobando si R está " +
      (modoUso === "servidor" ? "en el servidor" : "en este equipo") +
      "… El banco espera en gris hasta saberlo; no se afirma que " +
      "falte. Mientras tanto tus salidas se exportan y se ven igual.";
    boton.textContent = "Ver R en Ayuda";
    nota.textContent = "Te lleva a Ayuda, a la tarjeta de R.";
    anunciarSiCambia(texto.textContent);
    return;
  }
  if (estadoR.disponible) {
    /* R presente, faltan paquetes: no es el gris de «no esta
       instalado»; se dice que falta y el camino con
       consentimiento expreso en Ayuda. */
    aplicarGrisBanco(false);
    texto.textContent = "⚠ R está, pero falta algún paquete en su " +
      "versión fijada" +
      ((estadoR.paquetes_faltantes || []).length
        ? ": " + estadoR.paquetes_faltantes.join(", ") : "") +
      ". " + (estadoR.mensaje || "") +
      (modoUso === "servidor"
        ? " R vive en el servidor: pide a quien administra que " +
          "instale lo que falta allí."
        : " En Ayuda instalas lo que falta, solo con tu " +
          "consentimiento expreso; nada se instala solo.") +
      " Tus salidas se siguen exportando y viendo.";
    boton.textContent = "Ver en Ayuda qué paquete falta";
    nota.textContent = "Te lleva a Ayuda, a la tarjeta de R.";
    anunciarSiCambia(texto.textContent);
    return;
  }
  /* Sin R confirmado: gris total inerte + explicacion en llano. */
  texto.textContent = modoUso === "servidor"
    ? "Sin R, este banco queda en gris y no deja hacer nada: " +
      "para hacer estas preguntas hace falta R, y en el servidor " +
      "no está instalado. R vive en el servidor: pide a quien " +
      "administra que lo instale allí. Tus salidas se exportan y " +
      "se ven, y el Dashboard sigue perfecto."
    : "Sin R, este banco queda en gris y no deja hacer nada: " +
      "para hacer estas preguntas hace falta R, y en este equipo no está instalado. " +
      "Tus salidas se exportan y se ven, y el Dashboard sigue " +
      "perfecto. R es un programa aparte y no viene dentro " +
      "de ETLMaster.";
  boton.textContent = "Instalar R";
  nota.textContent = "Te lleva a Ayuda. Nada se instala solo.";
  anunciarSiCambia(texto.textContent);
  aplicarGrisBanco(true);
}
