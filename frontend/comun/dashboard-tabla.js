"use strict";
function avisosEnviadoHtml(informe, receta, columnas, filas) {
  /* La tarta imposible ya dice su porqué: no duplicar aviso.
     El de muchas categorías nace en el banco con el total
     enviado; en la tarjeta manda lo visible tras el corte
     puesto: 30 o menos, desaparece; más, dice las visibles.
     Así un panel guardado con el aviso viejo tampoco miente
     sin reejecutar el banco. */
  const corte = corteEnviado(receta, columnas, filas);
  const visiblesAvisos = corte && corte.elegido
    ? (receta.rol === "cifra" ? 1 : filas.filter((fila) =>
        String(fila[corte.columna]) === corte.elegido).length)
    : filas.length;
  return (informe.avisos || [])
    .filter((aviso) => !(["tarta", "rosquilla", "reparto"].includes(receta.forma) &&
      /(tarta|rosquilla)/i.test(aviso) && /(negativ|suma cero)/i.test(aviso)))
    .map((aviso) => {
      if (/^Hay \d+ categorías:/.test(aviso)) {
        if (visiblesAvisos <= 30) return "";
        aviso = aviso.replace(/^Hay \d+/, "Hay " + visiblesAvisos);
      }
      return '<p class="aviso-pieza-enviado">' + escapar(aviso) + "</p>";
    }).join("");
}
function tablaHtmlVista(pieza, datos, previa) {
  const columnas = datos.columnas || [];
  let filas = datos.filas || [];
  const orden = PD.vistaOrdenTabla.get(pieza.id);
  if (orden && datos.columna_valor) {
    filas = [...filas].sort((a, b) =>
      (Number(a[datos.columna_valor]) || 0) -
      (Number(b[datos.columna_valor]) || 0));
    if (orden === "desc") filas.reverse();
  }
  const expandido = PD.vistaExpandido.has(pieza.id + ":tabla");
  const textoCelda = (fila, columna) => {
    const valor = fila[columna.nombre];
    return columna.nombre === datos.columna_valor
      ? formatearCifraUnica(valor, datos.formato)
      : typeof valor === "number"
        ? formatearCifraUnica(valor, "numero")
        : valor === null || valor === undefined || valor === ""
          ? "—" : etiquetaEnviado(valor);
  };
  /* Buscar sobre TODAS las filas de la
     tabla, no solo sobre las 8 enseñadas. El corte de 8 se
     aplica después, sobre las que coinciden; sin coincidencias
     se dice en llano, nunca tabla vacía muda. */
  const buscado = previa ? ""
    : (PD.vistaBuscarTabla.get(pieza.id) || "");
  const busqueda = textoBusquedaLocal(buscado).trim();
  const coincidencias = busqueda
    ? filas.filter((fila) => textoBusquedaLocal(
        columnas.map((columna) => textoCelda(fila, columna))
          .join(" ")).includes(busqueda))
    : filas;
  const visibles = expandido || previa
    ? coincidencias : coincidencias.slice(0, 8);
  const cabecera = columnas.map((columna) =>
    '<th scope="col">' + escapar(columna.nombre) + "</th>").join("");
  const cuerpo = visibles.map((fila) => {
    const indice = (datos.filas || []).indexOf(fila);
    return "<tr>" + columnas.map((columna, indiceCol) => {
      const texto = textoCelda(fila, columna);
      if (indiceCol === 0 && !previa) {
        return '<td><button type="button" class="vista-fila-boton"' +
          attrsDetalleVista(pieza, "fila", String(indice)) +
          ' aria-label="Ver detalle de la fila ' +
          escapar(texto) + '">' + escapar(texto) + "</button></td>";
      }
      return "<td>" + escapar(texto) + "</td>";
    }).join("") + "</tr>";
  }).join("");
  const herramientas = previa ? "" :
    '<div class="vista-tabla-herramientas">' +
    '<label class="buscador-detalle"><span class="solo-lector">' +
    "Buscar en esta tabla</span>" +
    '<input type="search" data-vista-buscar="' + escapar(pieza.id) +
    '" placeholder="Buscar…" value="' + escapar(buscado) +
    '" aria-label="Buscar en la tabla de «' +
    escapar(pieza.titulo) + '»"></label>' +
    (datos.columna_valor
      ? '<button type="button" class="boton secundario" ' +
        'data-vista-ordenar="' + escapar(pieza.id) + '">' +
        (orden === "desc"
          ? "Orden: cifra de mayor a menor"
          : orden === "asc"
            ? "Orden: cifra de menor a mayor"
            : "Ordenar por cifra") + "</button>"
      : "") + "</div>";
  const estadoBusqueda = !previa && busqueda
    ? '<p class="suave enviado-nota vista-busqueda-estado" role="status">' +
      (coincidencias.length === 0
        ? "Ninguna fila de esta tabla coincide con «" +
          escapar(buscado.trim()) + "». La tabla tiene " +
          filas.length + " filas: prueba con otro texto o borra " +
          "la búsqueda para verlas."
        : coincidencias.length === 1
          ? "1 fila coincide con «" + escapar(buscado.trim()) +
            "» de las " + filas.length + " de la tabla."
          : coincidencias.length + " filas coinciden con «" +
            escapar(buscado.trim()) + "» de las " + filas.length +
            " de la tabla.") + "</p>"
    : "";
  const verTodas = !previa && coincidencias.length > 8
    ? '<p class="suave enviado-nota">' +
      (expandido
        ? busqueda
          ? "Todas las filas que coinciden (" +
            coincidencias.length + " de " + filas.length + "). "
          : "Todas las filas (" + filas.length + "). "
        : busqueda
          ? "Se enseñan 8 de " + coincidencias.length +
            " filas que coinciden (de " + filas.length +
            " en la tabla). "
          : "Se enseñan 8 de " + filas.length + " filas. ") +
      '<button type="button" class="boton secundario vista-ver-todos" ' +
      'data-vista-ver-todos="' + escapar(pieza.id) + ':tabla">' +
      (expandido ? "Ver 8 filas"
        : busqueda
          ? "Ver todas las que coinciden (" +
            coincidencias.length + ")"
          : "Ver todas las filas (" + filas.length + ")") +
      "</button></p>"
    : "";
  return herramientas + estadoBusqueda +
    '<div class="tabla-envoltura enviado-tabla-envoltura" tabindex="0" ' +
    'role="region" aria-label="Tabla exacta de «' +
    escapar(pieza.titulo) + '">' +
    '<table class="datos enviado-tabla"><thead><tr>' + cabecera +
    "</tr></thead><tbody>" + cuerpo + "</tbody></table></div>" +
    '<p class="suave enviado-nota">Nada se recalcula aquí: la tabla ' +
    "tal cual salió de Salida, sin fila añadida ni total " +
    "automático.</p>" + verTodas;
}
function flujoHtmlVista(pieza, datos, receta, previa) {
  const nodo = (lado, item) => {
    const interior = '<span class="vista-nodo-etiqueta">' +
      escapar(item.etiqueta) + '</span><span class="vista-nodo-cifra">' +
      escapar(formatearCifraUnica(item.valor, datos.formato)) + "</span>";
    if (previa) return '<div class="vista-nodo">' + interior + "</div>";
    return '<button type="button" class="vista-nodo"' +
      attrsDetalleVista(pieza, lado, item.etiqueta) +
      ' aria-label="Ver detalle del nodo ' + escapar(item.etiqueta) +
      ": " + escapar(formatearCifraUnica(item.valor, datos.formato)) +
      '">' + interior + "</button>";
  };
  const maximo = Math.max(...datos.bandas.map((b) => b.valor), 0) || 1;
  const bandas = datos.bandas.map((banda) => {
    const interior = '<span class="vista-banda-texto">' +
      escapar(banda.origen) + " → " + escapar(banda.destino) +
      " · " + escapar(formatearCifraUnica(banda.valor, datos.formato)) +
      '</span><span class="enviado-barra" aria-hidden="true">' +
      '<span class="enviado-barra-relleno" style="width:' +
      Math.max(2, banda.valor / maximo * 100).toFixed(1) +
      '%"></span></span>';
    if (previa) return '<div class="vista-banda">' + interior + "</div>";
    return '<button type="button" class="vista-banda"' +
      attrsDetalleVista(pieza, "banda",
        banda.origen + "\u0000" + banda.destino) +
      ' aria-label="Ver detalle de la banda de ' +
      escapar(banda.origen) + " a " + escapar(banda.destino) + ": " +
      escapar(formatearCifraUnica(banda.valor, datos.formato)) + '">' +
      interior + "</button>";
  }).join("");
  const bandaMayor = datos.bandas.reduce((mayor, banda) =>
    !mayor || banda.valor > mayor.valor ? banda : mayor, null);
  const resumenFlujo = bandaMayor
    ? "La banda mayor va de " + bandaMayor.origen + " a " +
      bandaMayor.destino + ": " +
      formatearCifraUnica(bandaMayor.valor, datos.formato) +
      ", entre " + datos.bandas.length +
      (datos.bandas.length === 1 ? " banda" : " bandas") + " y " +
      (datos.origenes.length + datos.destinos.length) + " nodos."
    : "";
  return resumenSoloLectorHtml(pieza, resumenFlujo) +
    '<div class="vista-flujo" role="group" aria-label="Mapa de flujo «' +
    escapar(pieza.titulo) + '»" aria-describedby="resumen-grafico-' +
    escapar(pieza.id) + '">' +
    '<div class="vista-flujo-columna"><h4>Sale de ' +
    escapar(String(receta.columna_etiqueta || "").replaceAll("_", " ")) +
    "</h4>" + datos.origenes.map((item) => nodo("origen", item)).join("") +
    '</div><div class="vista-flujo-columna vista-flujo-bandas">' +
    "<h4>Bandas</h4>" + bandas +
    '</div><div class="vista-flujo-columna"><h4>Llega a ' +
    escapar(String(receta.columna_destino || "").replaceAll("_", " ")) +
    "</h4>" + datos.destinos.map((item) => nodo("destino", item)).join("") +
    "</div></div>" +
    '<p class="suave enviado-nota">La cifra va en palabra en cada nodo ' +
    "y cada banda; toca un nodo o una banda para ver de dónde sale.</p>";
}
function indicadorHtmlVista(pieza, datos, receta, previa) {
  const estadoCaliente = PD.vistaCalienteEstado.get(pieza.id);
  const fallo = !previa && estadoCaliente && !estadoCaliente.ok;
  const etiqueta = (nombreMedidaBanda(receta.columna_valor) || "Cifra") +
    (fallo ? " · última cifra conocida" : " · ahora mismo");
  return '<div class="enviado-cifra-unica vista-indicador banda-cifra-sola">' +
    '<span class="enviado-cifra-etiqueta banda-etiqueta">' +
    escapar(etiqueta) + "</span>" +
    '<span class="enviado-cifra-grande">' +
    escapar(formatearCifraUnica(datos.valor, datos.formato)) +
    "</span>" +
    '<span class="banda-contexto">' +
    (fallo
      ? "No se ha podido refrescar: es la última cifra " +
        "conocida. Se seguirá intentando cada minuto."
      : "Indicador en caliente, ahora mismo: se refresca " +
        "solo cada minuto.") +
    "</span></div>";
}
function contenidoVista(pieza, informe, previa) {
  const receta = recetaVista(pieza);
  if (!informe) {
    return '<p class="suave">Esta pieza apuntaba a un resultado que ya no ' +
      "está en el proyecto. Quítala del panel o enlaza otra desde " +
      "«Añade una pieza».</p>";
  }
  const compat = analisisVista(informe).compat[receta.vista];
  if (!compat || !compat.compatible) {
    return '<p class="aviso-pieza-enviado">' +
      escapar((compat && compat.motivo) ||
        "Este tipo no encaja con el resultado conectado.") + "</p>";
  }
  const datos = vistaDatosVista(informe, receta);
  const avisos = (informe.avisos || [])
    .map((aviso) => '<p class="aviso-pieza-enviado">' +
      escapar(aviso) + "</p>").join("");
  if (receta.vista === "tabla") {
    return tablaHtmlVista(pieza, datos, previa) + avisos;
  }
  if (receta.vista === "grafico") {
    return gruposHtmlVista(pieza, datos.pares, datos.formato,
      { previa, orden: datos.orden,
        forma: receta.forma || "barras" }) +
      avisos;
  }
  if (receta.vista === "banda") {
    /* Banda que nace del catálogo: todos los grupos de una
       pasada y, con grupo elegido en el filtro, su cifra
       grande sola con su etiqueta. */
    const filtro = previa ? "" : filtroCorteHtml(pieza, datos.corte);
    if (datos.corte && datos.corte.elegido) {
      const par = datos.pares.find((candidato) =>
        candidato.etiqueta === datos.corte.elegido);
      if (par) {
        const medida = nombreMedidaBanda(receta.columna_valor);
        return filtro +
          '<div class="enviado-cifra-unica banda-cifra-sola kpi-cifra">' +
          '<span class="enviado-cifra-etiqueta banda-etiqueta">' +
          escapar(par.etiqueta + (medida ? " · " + medida : "")) +
          '</span><span class="enviado-cifra-grande">' +
          escapar(formatearCifraEnviado(par.valor, datos.formato)) +
          "</span></div>" + avisos;
      }
    }
    return filtro + bandaCifras(pieza, datos.pares, datos.formato,
      receta) + avisos;
  }
  if (receta.vista === "flujo") {
    return flujoHtmlVista(pieza, datos, receta, previa) + avisos;
  }
  return indicadorHtmlVista(pieza, datos, receta, previa) + avisos;
}
/* Panel inferior único de detalle: tocar barra, fila o
   nodo/banda baja el mismo panel con la misma cifra exacta y de
   dónde sale; sin selección no hay panel; cerrar devuelve el
   foco y la rejilla queda tal cual.*/
let detalleInferiorOrigen = null;
function cerrarDetalleInferiorVista() {
  const panel = $("dashboard-detalle-inferior");
  if (!panel || panel.hidden) return;
  panel.hidden = true;
  if (detalleInferiorOrigen && detalleInferiorOrigen.isConnected) {
    detalleInferiorOrigen.focus({ preventScroll: true });
  }
  detalleInferiorOrigen = null;
}
function abrirDetalleInferiorVista(titulo, cifra, cuerpoHtml, origen) {
  const panel = $("dashboard-detalle-inferior");
  if (!panel) return;
  detalleInferiorOrigen = origen || document.activeElement;
  $("detalle-inferior-titulo").textContent = titulo;
  $("detalle-inferior-cifra").textContent = cifra;
  $("detalle-inferior-cuerpo").innerHTML = cuerpoHtml;
  panel.hidden = false;
  const cerrar = $("detalle-inferior-cerrar");
  cerrar.onclick = cerrarDetalleInferiorVista;
  cerrar.focus({ preventScroll: true });
}
document.addEventListener("keydown", (evento) => {
  if (evento.key !== "Escape") return;
  const panel = $("dashboard-detalle-inferior");
  if (!panel || panel.hidden) return;
  if (document.querySelector("dialog[open]")) return;
  evento.preventDefault();
  evento.stopPropagation();
  cerrarDetalleInferiorVista();
}, true);
function detalleVista(pieza, clase, clave, boton) {
  const informe = informeDe(pieza);
  if (!informe) return;
  const receta = recetaVista(pieza) || (() => {
    const enviado = recetaEnviado(pieza) || {};
    return { vista: enviado.rol === "tabla" ? "tabla" : "grafico",
      columna_etiqueta: enviado.columna_etiqueta,
      columna_destino: null, columna_valor: enviado.columna_valor,
      formato: enviado.formato || "numero" };
  })();
  const { columnas, filas } = analisisVista(informe);
  const formato = receta.formato || "numero";
  const suma = (lista) => lista.reduce((total, fila) => {
    const v = fila[receta.columna_valor];
    return total + (typeof v === "number" && Number.isFinite(v) ? v : 0);
  }, 0);
  const tablaFilas = (lista) => {
    if (!lista.length) return "";
    const cabecera = columnas.map((c) =>
      '<th scope="col">' + escapar(c.nombre) + "</th>").join("");
    const cuerpo = lista.map((fila) => "<tr>" + columnas.map((c) => {
      const valor = fila[c.nombre];
      const texto = c.nombre === receta.columna_valor
        ? formatearCifraUnica(valor, formato)
        : typeof valor === "number"
          ? formatearCifraUnica(valor,
              formatoColumnaVista(c.nombre, columnas))
          : valor === null || valor === undefined || valor === ""
            ? "—" : etiquetaEnviado(valor);
      return "<td>" + escapar(texto) + "</td>";
    }).join("") + "</tr>").join("");
    return '<div class="tabla-envoltura" tabindex="0" role="region" ' +
      'aria-label="Filas detrás de la cifra">' +
      '<table class="datos enviado-tabla"><thead><tr>' + cabecera +
      "</tr></thead><tbody>" + cuerpo + "</tbody></table></div>";
  };
  const sumandos = (valores) => valores.length > 1
    ? "<p>De dónde sale: " + valores.map((v) =>
        escapar(formatearCifraUnica(v, formato))).join(" + ") +
      " = " + escapar(formatearCifraUnica(
        valores.reduce((a, b) => a + b, 0), formato)) + ".</p>"
    : "";
  let titulo = "", cifra = "", cuerpo = "";
  if (clase === "grupo" || clase === "origen" || clase === "destino") {
    const columna = clase === "destino"
      ? receta.columna_destino : receta.columna_etiqueta;
    const lista = filas.filter((fila) =>
      etiquetaValorVista(fila[columna]) === clave);
    titulo = clave;
    cifra = formatearCifraUnica(suma(lista), formato);
    if (clase === "grupo") {
      cuerpo = sumandos(lista.map((f) => f[receta.columna_valor])
        .filter((v) => typeof v === "number")) + tablaFilas(lista);
    } else {
      const otra = clase === "destino"
        ? receta.columna_etiqueta : receta.columna_destino;
      const bandas = new Map();
      lista.forEach((fila) => {
        const nombre = etiquetaValorVista(fila[otra]);
        const v = fila[receta.columna_valor];
        if (typeof v === "number") {
          bandas.set(nombre, (bandas.get(nombre) || 0) + v);
        }
      });
      cuerpo = "<p>De dónde sale: " + [...bandas.entries()]
        .map(([nombre, valor]) => escapar(nombre) + " " +
          escapar(formatearCifraUnica(valor, formato))).join(" + ") +
        " = " + escapar(cifra) + ".</p>" + tablaFilas(lista);
    }
  } else if (clase === "banda") {
    const [origen, destino] = clave.split("\u0000");
    const lista = filas.filter((fila) =>
      etiquetaValorVista(fila[receta.columna_etiqueta]) === origen &&
      etiquetaValorVista(fila[receta.columna_destino]) === destino);
    titulo = origen + " → " + destino;
    cifra = formatearCifraUnica(suma(lista), formato);
    cuerpo = sumandos(lista.map((f) => f[receta.columna_valor])
      .filter((v) => typeof v === "number")) + tablaFilas(lista);
  } else if (clase === "fila") {
    const fila = filas[Number(clave)];
    if (!fila) return;
    titulo = "Fila de «" + pieza.titulo + "»";
    cifra = receta.columna_valor
      ? formatearCifraUnica(fila[receta.columna_valor], formato) : "";
    cuerpo = tablaFilas([fila]) +
      '<p class="suave">La fila tal cual salió de Salida, sin ' +
      "recalcular ni añadir total.</p>";
  } else {
    return;
  }
  abrirDetalleInferiorVista(titulo, cifra, cuerpo, boton);
}
/* Indicador en caliente honesto: un temporizador por panel que
   re-lee el resultado vigente (GET dashboard, sin ejecutar el
   flujo ni traer la fuente); pausa con pestaña oculta o
   editando; si no puede, la última cifra se dice como última. */
function piezasCalientesVista() {
  return piezas().filter((pieza) => {
    const receta = recetaVista(pieza);
    return receta && receta.vista === "indicador";
  });
}
function programarCalienteVista() {
  if (PD.vistaCalienteTemporizador) {
    clearTimeout(PD.vistaCalienteTemporizador);
    PD.vistaCalienteTemporizador = null;
  }
  if (!piezasCalientesVista().length || PD.editando) return;
  const espera = Number(window.__ETLMASTER_VISTA_CALIENTE_MS) || 60000;
  PD.vistaCalienteTemporizador = setTimeout(refrescarCalienteVista, espera);
}
async function refrescarCalienteVista() {
  PD.vistaCalienteTemporizador = null;
  const calientes = piezasCalientesVista();
  if (!calientes.length || PD.editando) return;
  if (document.hidden) { programarCalienteVista(); return; }
  const proyectoId = estado.proyectoId;
  try {
    const respuesta = await apiJson(
      "/api/proyectos/" + encodeURIComponent(proyectoId) + "/dashboard");
    if (proyectoId !== estado.proyectoId || !estado.dashboard) return;
    estado.dashboard.informes = respuesta.informes || [];
    calientes.forEach((pieza) => {
      PD.vistaCalienteEstado.set(pieza.id, { ok: true });
      repintarPieza(pieza);
    });
  } catch (error) {
    calientes.forEach((pieza) => {
      PD.vistaCalienteEstado.set(pieza.id, { ok: false });
      repintarPieza(pieza);
    });
  }
  programarCalienteVista();
}

function contenidoInforme(pieza) {
  if (recetaVista(pieza)) return contenidoVista(pieza, informeDe(pieza));
  if (recetaEnviado(pieza)) return contenidoEnviado(pieza);
  const informe = informeDe(pieza);
  if (!informe) {
    return '<p class="suave">Esta pieza apuntaba a un resultado que ya no ' +
      "está en el proyecto. Quítala del panel o enlaza otra desde " +
      "«Añadir una pieza».</p>";
  }
  const tabla = informe.tabla || { columnas: [], filas: [] };
  const columnas = (tabla.columnas || []).map((c) =>
    typeof c === "string" ? { nombre: c } : c);
  const avisos = (informe.avisos && informe.avisos.length
    ? informe.avisos : (informe.aviso ? [informe.aviso] : []))
    .map(avisoConAccionesRHtml).join("");
  /* Sin línea de procedencia ni distintivo de frescura en
     la superficie; esa verdad vive en Proyectos y en la tarjeta.
     Los avisos sobre la cifra (sin origen, sin contraste) quedan
     en su hueco: sin ellos la cifra mentiría. */
  let html = avisos;
  if (informe.resumen_texto) {
    html += '<p class="resumen-textual">' + escapar(informe.resumen_texto) + "</p>";
  }
  if (informe.texto) {
    html += '<div class="banco-texto-resultado">' + textoResultadoHtml(informe.texto) + "</div>";
  }
  if (informe.grafico_banco || informe.grafico) {
    const idResumen = "resumen-grafico-" + pieza.id;
    html += informe.grafico_banco
      ? graficoBancoHtml(informe.grafico_banco, idResumen)
      : graficoInformeHtml(informe, idResumen);
    html += resumenSoloLectorHtml(pieza,
      informe.resumen_grafico_lector || informe.resumen_texto);
  }
  // Resumen de una pantalla: la tabla exacta completa y la
  // exportación viven plegadas en el detalle, no dentro del resumen.
  const numFilas = (tabla.filas || []).length;
  html += '<details class="pieza-detalle"><summary>Ver el detalle y exportar' +
    (columnas.length ? " · tabla exacta (" + numFilas +
      (numFilas === 1 ? " fila" : " filas") + ")" : "") + "</summary>";
  if (informe.clase_dashboard !== "texto" && columnas.length) {
    html += '<div class="tabla-envoltura" tabindex="0" role="region" ' +
      'aria-label="Tabla exacta del informe «' + escapar(pieza.titulo) + ' (detalle fuera ' +
      'del resumen)">' + tablaInformeHtml(informe, columnas, tabla.filas) + "</div>";
  }
  html += '<div class="fila-botones pieza-acciones-ver">' +
    '<button type="button" class="boton secundario" data-descargar-pdf="' +
    escapar(informe.id) + '">Descargar para enseñar (PDF)</button>' +
    (informe.tipo === "pieza" && informe.pieza_id
      ? '<button type="button" class="boton secundario" data-ver-pieza-banco="' +
        escapar(informe.pieza_id) + '">Ver la pieza en el banco</button>'
      : '<button type="button" class="boton secundario" data-editar-informe="' +
        escapar(informe.id) + '" aria-label="Editar el informe «' +
        escapar(informe.nombre) + '»">Editar informe</button>') +
    (informe.roto && informe.tipo !== "pieza"
      ? '<button type="button" class="boton secundario" data-ir-trabajo="1">' +
        "Corregir en Trabajo</button>" : "") + "</div>" +
    '<div class="fila-botones"><span><strong>Exportar copia fija de hoy (copia congelada):</strong></span>' +
    FORMATOS_DESCARGA.map((formato) =>
      '<button type="button" class="boton secundario" data-exportar-copia="' +
      escapar(informe.id) + '" data-formato="' + formato.id + '">' +
      etiquetaFormato(formato) + "</button>").join("") +
    '<button type="button" class="boton secundario" data-copia-bd="' +
    escapar(informe.id) + '">Base de datos</button></div>' +
    ((informe.copias || []).length
      ? "<h4>Copias fijas de hoy</h4><ul class='limpia'>" +
        informe.copias.map((copia) => "<li>" +
          escapar(fechaLegible(copia.fecha)) + " · " +
          escapar(copia.destino) + "</li>").join("") + "</ul>"
      : "") + "</details>";
  return html;
}
function tablaHtmlDetalle(columnas, filas, semantica, ordenable) {
  /* Detalle con el mismo formato que los indicadores: nota 7,5, porcentaje 25,0%, año 2026 sin
     punto de miles e importe en euros; nunca crudo «7.5». */
  const sem = semantica || {};
  const formatear = (columna, valor) => {
    if (valor === null || valor === undefined || valor === "") return "—";
    const s = sem[columna.nombre] || {};
    const numero = typeof valor === "number" ? valor
      : Number(String(valor).replace(",", "."));
    const esCifra = Number.isFinite(numero) &&
      (s.agregacion || ["entero", "numero", "porcentaje"].includes(columna.tipo));
    if (!esCifra) return valorCelda(valor);
    if (s.agregacion === "anio" || /(^|_)(anio|ano)(_|$)/.test(columna.nombre.toLowerCase())) {
      return String(Math.trunc(numero));
    }
    if (s.agregacion === "porcentaje" || columna.tipo === "porcentaje") {
      const escala = s.escala_porcentaje || 1;
      return (numero * escala).toLocaleString("es-ES", {
        minimumFractionDigits: 1, maximumFractionDigits: 1 }) + " %";
    }
    return numero.toLocaleString("es-ES", {
      minimumFractionDigits: s.es_dinero ? 2 : 0,
      maximumFractionDigits: 2, useGrouping: "always" }) +
      (s.es_dinero ? " €" : "");
  };
  /* Compacta en el lienzo: anchos fijos
     repartidos por rol, con sitio reservado al texto libre,
     para que la nota se lea envuelta sin scroll horizontal.
     La tabla completa y la ampliada siguen a ancho natural. */
  const compacta = Boolean(ordenable && ordenable.compacta);
  let html = '<table class="datos' +
    (compacta ? " detalle-compacta" : "") + '">' +
    (ordenable && ordenable.caption
      ? "<caption>" + escapar(ordenable.caption) + "</caption>"
      : "");
  if (compacta && (columnas || []).length) {
    const peso = (columna) => {
      const s = sem[columna.nombre] || {};
      if (s.vacia_en_detalle) return 1;
      return { texto: 2.6, temporal: 1.3, numerica: 1.2,
        categorica: 1.3, geografica: 1.3, identificador: 1.1,
        booleana: 0.9 }[s.rol] || 1.1;
    };
    const totalPeso = columnas.reduce(
      (suma, columna) => suma + peso(columna), 0) || 1;
    html += "<colgroup>" + columnas.map((columna) =>
      '<col style="width:' +
      (100 * peso(columna) / totalPeso).toFixed(1) + '%">').join("") +
      "</colgroup>";
  }
  const nombreColumna = (columna) => (sem[columna.nombre] &&
      sem[columna.nombre].nombre_llano)
    ? sem[columna.nombre].nombre_llano[0].toUpperCase() +
      sem[columna.nombre].nombre_llano.slice(1)
    : nombreLegible(columna.nombre);
  html += "<thead><tr>";
  for (const columna of columnas || []) {
    const orden = ordenable && ordenable.orden;
    const esOrdenada = orden && orden.columna === columna.nombre;
    const vacia = sem[columna.nombre] &&
      sem[columna.nombre].vacia_en_detalle;
    const nombreCol = nombreColumna(columna);
    const etiquetaCol = '<span title="' + escapar(columna.nombre) +
      '">' + escapar(nombreCol) + "</span>" +
      /* Vacía declarada en la propia cabecera, no solo
         en un title: «vacio · vacía». */
      (vacia ? " · vacía" : "") +
      (columna.tipo ? ' <span class="suave">(' +
        escapar(nombreTipo(columna.tipo)) + ")</span>" : "");
    if (ordenable && ordenable.piezaId) {
      /* Ordenable de verdad: botón
         en la cabecera (ratón, Enter y Espacio), aria-sort en el
         th y flecha visible del sentido puesto. */
      const siguiente = esOrdenada && orden.direccion === "asc"
        ? "descendente" : "ascendente";
      html += '<th scope="col"' + (["entero","numero","porcentaje"].includes(columna.tipo) ? ' class="numerica"' : '') +
        (esOrdenada
          ? ' aria-sort="' + (orden.direccion === "desc"
            ? "descending" : "ascending") + '"'
          : "") + '><button type="button" class="orden-detalle" ' +
        'data-orden-detalle="' + escapar(ordenable.piezaId) +
        '" data-orden-columna="' + escapar(columna.nombre) +
        '" aria-label="Ordenar por ' + escapar(nombreCol) +
        " " + siguiente +
        (ordenable.contexto ? " " + escapar(ordenable.contexto)
          : ordenable.titulo ? " en «" + escapar(ordenable.titulo) + "»" : "") +
        '">' + etiquetaCol +
        (esOrdenada
          ? ' <span aria-hidden="true">' +
            (orden.direccion === "desc" ? "▼" : "▲") + "</span>"
          : "") + "</button></th>";
    } else {
      html += '<th scope="col"' + (["entero","numero","porcentaje"].includes(columna.tipo) ? ' class="numerica"' : '') +
        (esOrdenada
          ? ' aria-sort="' + (orden.direccion === "desc"
            ? "descending" : "ascending") + '"'
          : "") + ">" + etiquetaCol +
        (esOrdenada
          ? ' <span aria-hidden="true">' +
            (orden.direccion === "desc" ? "▼" : "▲") + "</span>"
          : "") + "</th>";
    }
  }
  html += "</tr></thead><tbody>";
  for (const fila of filas || []) {
    html += "<tr>" + (columnas || []).map((columna) => {
      const textoCelda = formatear(columna, fila[columna.nombre]);
      /* Nota larga truncada en la fila con acceso al texto
         completo (title), sin esconderlo. */
      /* En compacto la celda larga se lee en 2 líneas con
         «…» (entera en title y en «Ver todas»): una categoría
         de 6 líneas dejaba 1 sola fila visible. */
      const interiorCelda = compacta
        ? '<span class="celda-detalle">' +
          escapar(nombreDistinguible(textoCelda, 26)) + "</span>"
        : escapar(textoCelda);
      /* data-columna: en móvil cada fila se lee como bloque
         etiqueta/valor sin partir palabras; la etiqueta es el
         mismo nombre llano de la cabecera. */
      return "<td" + (["entero","numero","porcentaje"].includes(columna.tipo) ? ' class="numerica"' : "") +
        ' data-columna="' + escapar(nombreColumna(columna)) + '"' +
        (String(textoCelda).length > 40
        ? ' title="' + escapar(textoCelda) + '"' : "") + ">" +
        interiorCelda + "</td>";
    }).join("") + "</tr>";
  }
  return html + "</tbody></table>";
}
function totalVisibleDetalle(pieza, filasVisibles) {
  /* Total de lo filtrado: sobre
     todas las filas que pasan periodo y filtros, calculado por
     el productor, no sobre las que caben en pantalla. Solo
     medidas sumables: nota,% o año no se suman. */
  const datos = pieza.datos || {};
  const semantica = (datos.extras && datos.extras.columnas_semantica) || {};
  const totales = datos.extras && datos.extras.totales_filtrado;
  const estado = PD.detalleEstado.get(pieza.id);
  const buscando = estado && estado.buscado;
  let numFilas;
  let sumas;
  if (estado && estado.totalesBusqueda) {
    numFilas = estado.totalesBusqueda.filas;
    sumas = estado.totalesBusqueda.sumas || {};
  } else if (buscando && estado.filasCoincidentes) {
    numFilas = estado.filasCoincidentes.length;
    sumas = {};
    for (const columna of datos.columnas || []) {
      const s = semantica[columna.nombre] || {};
      if (s.agregacion !== "suma" || s.es_medida === false) continue;
      const valores = estado.filasCoincidentes
        .map((f) => Number(f[columna.nombre]))
        .filter((v) => Number.isFinite(v));
      if (valores.length) sumas[columna.nombre] = valores.reduce((a, b) => a + b, 0);
    }
  } else if (totales && totales.completo) {
    numFilas = totales.filas;
    sumas = totales.sumas || {};
  } else if (datos.extras && datos.extras.muestra_limite) {
    /* La página (100) no es la muestra
       declarada (1.000); se dicen las dos, como en la banda. */
    const muestra = datos.extras.muestra_limite;
    const fmt = (n) => String(Number(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ".");
    return "En la muestra declarada de " + fmt(muestra.filas_muestra) +
      " filas de " + fmt(muestra.filas_reales) + " reales se " +
      "enseñan " + fmt(muestra.filas_pagina) +
      "; el total real no se presenta desde la muestra";
  } else if (totales && !totales.completo) {
    return "Total de lo visible: muestra guardada de " +
      (datos.filas || []).length + " filas; el total real no se " +
      "presenta desde la muestra";
  } else {
    numFilas = (filasVisibles || datos.filas || []).length;
    sumas = {};
  }
  const partes = [Number(numFilas).toLocaleString("es-ES") +
    (numFilas === 1 ? " fila filtrada" : " filas filtradas")];
  for (const nombre of Object.keys(sumas).slice(0, 3)) {
    const s = semantica[nombre] || {};
    partes.push((s.nombre_llano || nombre) + ": " +
      Number(sumas[nombre]).toLocaleString("es-ES", {
        minimumFractionDigits: s.es_dinero ? 2 : 0,
        maximumFractionDigits: 2, useGrouping: "always" }) +
        (s.es_dinero ? " €" : ""));
  }
  return "Total de lo visible: " + partes.join(" · ");
}
function ajustarTotalesVisibles() {
  /* El total es de lo filtrado entero; el sufijo del buscador
     dice cuántas coincidencias hay y cuántas se enseñan. */
  document.querySelectorAll("[data-total-visible]").forEach((total) => {
    const pieza = piezaPorId(total.dataset.totalVisible);
    if (!pieza) return;
    const estado = PD.detalleEstado.get(pieza.id) || {};
    const sufijo = (estado.buscado
      ? " (buscando «" + estado.buscado + "»" +
        (estado.coincidencias > (estado.filas || []).length
          ? ", se enseñan " + (estado.filas || []).length +
            " de " + Number(estado.coincidencias).toLocaleString("es-ES")
          : "") + ")"
      : "") + (estado.orden
        ? " · ordenado por " + nombreOrdenLlano(estado.orden.columna) + " " +
          (estado.orden.direccion === "desc" ? "de mayor a menor" : "de menor a mayor")
        : (pieza.datos.extras && pieza.datos.extras.orden_defecto
          /* Orden de nacimiento declarado en corto. */
          ? " · por " + nombreOrdenLlano(
            pieza.datos.extras.orden_defecto.columna) + " ↑"
          : ""));
    const texto = totalVisibleDetalle(pieza) + sufijo;
    if (total.textContent !== texto) total.textContent = texto;
  });
}
function avisosRPropiaHtml(datos) {
  /* Sin contraste / en espera de R dentro de la pieza propia:
     ámbar visible con enlace oficial y «Comprobar R», nunca
     solo en datos.avisos sin pintar. */
  return (datos.avisos || [])
    .filter((aviso) => typeof esAvisoFaltaR === "function" && esAvisoFaltaR(aviso))
    .map((aviso) => avisoConAccionesRHtml(aviso)).join("");
}
function miniTendenciaHtml(datos) {
  /* Mini-tendencia del indicador (últimos periodos con
     los mismos filtros). Hueco = corte de línea, nunca cero
     ni puente; las cifras exactas van en el aria-label. */
  const mini = datos.extras && datos.extras.mini_tendencia;
  if (!Array.isArray(mini) || mini.length < 2) return "";
  const valores = mini.map((punto) => punto.valor)
    .filter((valor) => valor !== null && valor !== undefined &&
      Number.isFinite(Number(valor)));
  if (valores.length < 2) return "";
  const min = Math.min(...valores.map(Number));
  const max = Math.max(...valores.map(Number));
  const rango = max - min || 1;
  const ancho = 72, alto = 20, margen = 2;
  const x = (i) => margen + i * (ancho - 2 * margen) / (mini.length - 1);
  const y = (v) => alto - margen -
    (Number(v) - min) / rango * (alto - 2 * margen);
  let trazos = "", tramo = [];
  const cerrar = () => {
    if (tramo.length > 1) {
      trazos += '<polyline points="' + tramo.join(" ") + '"/>';
    } else if (tramo.length === 1) {
      const [cx, cy] = tramo[0].split(",");
      trazos += '<circle cx="' + cx + '" cy="' + cy + '" r="1.8"/>';
    }
    tramo = [];
  };
  mini.forEach((punto, i) => {
    if (punto.valor === null || punto.valor === undefined) cerrar();
    else tramo.push(x(i).toFixed(1) + "," + y(punto.valor).toFixed(1));
  });
  cerrar();
  const cifraMini = (valor) => valor === null || valor === undefined
    ? "sin datos"
    : formatearCifraUnica(valor, datos.formato);
  const etiqueta = "Mini-tendencia: " + mini.map((punto) =>
    punto.etiqueta + " " + cifraMini(punto.valor)).join(", ") + ".";
  return '<span class="mini-tendencia" role="img" aria-label="' +
    escapar(etiqueta) + '" title="' + escapar(etiqueta) + '">' +
    '<svg viewBox="0 0 ' + ancho + " " + alto + '" width="' + ancho +
    '" height="' + alto + '" aria-hidden="true" focusable="false">' +
    trazos + "</svg></span>";
}
function contenidoPropia(pieza) {
  const datos = pieza.datos || {};
  if (datos.calculando) {
    /* Umbral anti-parpadeo también dentro de la tarjeta
antes de 400 ms desde el inicio
       de la carga se reserva el hueco sin forma ni texto; si
       la cifra llega antes, el esqueleto no se enseña nunca. */
    if (Date.now() < PD.umbralEsqueletoHasta) {
      return '<div class="pieza-calculando ' +
        'pieza-calculando-espera" aria-hidden="true"></div>';
    }
    /* Primera pintura por pieza: el
       esqueleto vive dentro de la tarjeta real, en su hueco, y
       la cifra lo sustituye sin mover vecinos. Sin marca
       «Actualizando…» encima: tapaba el título. */
    const receta = (pieza.opciones && pieza.opciones.arranque) || {};
    const filas = filasConocidasPanel();
    return '<div class="pieza-calculando" role="status">' +
      formaEsqueletoHtml(pieza.tipo, receta.subtipo, receta.rol) +
      '<p class="esqueleto-texto">' +
      escapar(textoCalculandoFilas(filas)) + " " +
      escapar(textoRestoPanel(pieza.id)) + "</p></div>";
  }
  if (datos.error_calculo) {
    /* Error en su hueco: aviso llano con
       salida, sin tumbar el panel ni enseñar detalle crudo. */
    return '<div class="aviso-caja pieza-aviso" role="alert">' +
      "<p><strong>Esta pieza no se ha podido calcular.</strong> " +
      escapar(datos.texto || "La aplicación no ha respondido.") +
      " El resto del panel sigue igual y no se ha perdido nada.</p>" +
      '<span class="fila-botones"><button type="button" ' +
      'class="boton" data-reintentar-pieza="' + escapar(pieza.id) +
      '">Reintentar esta pieza</button></span></div>';
  }
  if (datos.aviso) {
    const esperaR = datos.motivo === "espera_r" ||
      (typeof esAvisoFaltaR === "function" && esAvisoFaltaR(datos.texto));
    if (esperaR) {
      const texto = /^en espera: falta R/i.test(datos.texto || "")
        ? datos.texto : "En espera: falta R. " + (datos.texto || "");
      return '<div class="aviso-caja pieza-aviso pieza-espera-r" role="status">' +
        "⏳ " + escapar(texto) +
        '<span class="fila-botones">' + accionesRHtml() + "</span></div>";
    }
    return '<p class="pieza-aviso" role="alert">⚠ ' + escapar(datos.texto || "") + "</p>";
  }
  if (pieza.tipo === "texto") {
    return '<p class="pieza-texto">' + textoResultadoHtml(datos.texto || "") + "</p>";
  }
  if (pieza.tipo === "indicador") {
    const comp = datos.comparacion || {};
    const etiquetaCifra = datos.etiqueta &&
        datos.etiqueta !== pieza.titulo
      ? '<span class="banda-etiqueta">' + escapar(datos.etiqueta) +
        "</span>"
      : "";
    if (datos.sin_datos || datos.valor === null || datos.valor === undefined) {
      // Periodo sin valores: «Sin datos», nunca un cero
      // medido ni una caída del 100 %.
      return '<div class="pieza-indicador banda-cifra-sola">' +
        etiquetaCifra +
        '<span class="indicador-valor">' +
        "Sin datos</span>" +
        '<span class="indicador-comparacion neutra banda-contexto" title="' +
        escapar(comp.etiqueta || datos.resumen || "") + '">— ' +
        escapar(datos.resumen || comp.etiqueta || "sin valores en el periodo") +
        "</span></div>";
    }
    const ocultar = pieza.opciones && pieza.opciones.ocultar_comparacion;
    let comparacion = "";
    if (!ocultar && (comp.valor_anterior === null || comp.valor_anterior === undefined)) {
      // Sin anterior no se inventa: se declara por qué, en neutro.
      const etiquetaComp = comp.etiqueta || "";
      const corta = etiquetaComp.includes("ya no existe")
        ? "periodo caducado: todo, sin comparación"
        : etiquetaComp.startsWith("todo el periodo")
        ? "todo el periodo, sin comparación"
        : etiquetaComp.startsWith("solo hay un")
          /* En llano según el grano: «solo hay un día
             de datos, sin día anterior». */
          ? etiquetaComp.replace(": aún no hay", ", sin")
              .replace(" con el que comparar", "")
          : etiquetaComp.startsWith("es el primer periodo")
            ? "primer periodo, sin anterior"
            : etiquetaComp.includes("muestra")
              ? "muestra guardada, sin comparación"
              : etiquetaComp.includes("rota")
                ? "temporal rota, sin comparación"
                : etiquetaComp.includes("no tiene filas")
                  ? etiquetaComp.replace("el periodo anterior ", "anterior ")
                      .replace(": sin comparación, no se salta al anterior con datos",
                        ", sin comparación")
                : etiquetaComp.includes("no tiene valores")
                  ? "anterior sin valores, sin comparación"
                  : etiquetaComp.startsWith("sin columna temporal")
                    /* Sin columna de fechas no hay comparación
                       que declarar: la jerga no aporta nada
                       bajo la cifra y no se pinta línea. */
                    ? ""
                    : /sin comparación|ya es «/.test(etiquetaComp)
                      ? etiquetaComp
                      : "sin periodo anterior";
      comparacion = corta
        ? '<span class="indicador-comparacion neutra banda-contexto" title="' +
          escapar(comp.etiqueta || "sin periodo anterior con el que comparar") +
          '">— ' + corta + "</span>"
        : "";
    } else if (!ocultar) {
      const variacion = comp.variacion_absoluta || 0;
      const neutra = variacion === 0;
      const sube = variacion > 0;
      /* Palabra además de flecha y color («mejor» cuando
         subir es bueno, «peor» cuando subir es malo) y el
         «Antes …» entero visible, sin truncar. */
      const direccionComp = (datos.extras &&
        datos.extras.direccion_comparacion) ||
        (datos.semaforo && datos.semaforo.direccion) || "mayor_mejor";
      const palabraComp = neutra ? "igual"
        : (sube === (direccionComp !== "menor_mejor")
            ? "mejor" : "peor");
      const antesTexto = comp.valor_anterior === null ||
          comp.valor_anterior === undefined ? ""
        : formatearCifraUnica(comp.valor_anterior, datos.formato);
      comparacion = '<span class="indicador-comparacion banda-contexto' +
        (neutra ? " neutra" : "") + '" title="' +
        escapar((comp.variacion_formateada || "") + " " +
          (comp.etiqueta || "frente al periodo anterior")) + '">' +
        '<span class="banda-delta' +
        (neutra ? " neutra" : palabraComp === "mejor" ? " mejor" : " peor") +
        '">' +
        (neutra ? "●" : sube ? "▲ " : "▼ ") +
        (neutra ? "" : escapar(comp.variacion_formateada || "")) +
        (!neutra && comp.variacion_porcentual !== null && comp.variacion_porcentual !== undefined
          ? " (" + escapar(comp.variacion_porcentual.toLocaleString("es-ES",
              { minimumFractionDigits: 1, maximumFractionDigits: 1,
                useGrouping: "always" })) + " %)"
          : "") + "</span>" + (neutra
          ? " igual " + escapar((comp.etiqueta || "frente al periodo anterior")
              .replace("frente al periodo anterior", "que el anterior")
              .replace(/^.* frente a /, "que ")
              .replace(/^que [^=]+ = /, "que ")
              .replace("frente al objetivo", "que el objetivo")
              .replace(/ \(mismo periodo\)$/, ""))
          /* Otra categoría sin repetir «categoria = Hogar frente
             a categoria = …»: de quién es la cifra lo dice la
             nota («Cifra de categoria = Hogar.») y la frase
             entera sigue en title/procedencia. Repetirlo
             envolvía la comparación a 2 líneas y, con la banda
             de persistencia, la nota se cortaba. */
          : " " + escapar((comp.etiqueta || "frente al periodo anterior")
              .replace("frente al tramo equivalente del periodo anterior",
                "frente al tramo equivalente anterior")
              .replace("frente al periodo anterior", "frente al anterior")
              .replace(/^.* frente a (?:[^=]+ = )?/, "frente a ")
              .replace(/ \(mismo periodo\)$/, ""))) +
        (antesTexto
          ? ' <span class="comparacion-antes">Antes ' +
            escapar(antesTexto) + "</span>"
          : "") +
        (neutra ? ""
          : ' <span class="comparacion-palabra">' + palabraComp +
            "</span>") +
        "</span>";
    }
    const semaforo = datos.semaforo
      ? '<span class="chip-semaforo nivel-' + escapar(datos.semaforo.nivel) +
        '" title="Semáforo: ' +
        (datos.semaforo.direccion === "menor_mejor"
          ? "verde hasta el " + datos.semaforo.umbral_ambar +
            " %, ámbar hasta el " + datos.semaforo.umbral_rojo + " %"
          : "verde desde el " + datos.semaforo.umbral_ambar +
            " %, ámbar desde el " + datos.semaforo.umbral_rojo + " %") +
        '">' +
        (datos.semaforo.nivel === "rojo" ? "⛔ Rojo"
          : datos.semaforo.nivel === "ambar" ? "⚠ Ámbar" : "✓ Verde") +
        "</span>" : "";
    /* Tarjeta de cifra: etiqueta arriba diciendo qué mide,
       cifra grande, contexto debajo (comparación y resumen)
       y la mini-tendencia al cierre, en ese orden de lectura. */
    return '<div class="pieza-indicador banda-cifra-sola">' +
      etiquetaCifra +
      '<span class="indicador-valor">' +
      escapar(datos.valor_formateado || String(datos.valor)) + "</span>" +
      (comparacion || datos.resumen
        ? '<span class="indicador-nota">' + comparacion +
          (datos.resumen
            ? (comparacion ? " " : "") +
              '<span class="indicador-resumen" title="' +
              escapar(datos.resumen) + '">' +
              escapar((datos.extras && datos.extras.resumen_corto) ||
                datos.resumen) + "</span>"
            : "") + "</span>"
        : "") +
      semaforo +
      '<span class="banda-pie-cifra">' + miniTendenciaHtml(datos) +
      (pieza.opciones && pieza.opciones.arranque &&
          pieza.opciones.arranque.rol
        ? '<button type="button" class="boton secundario" ' +
          'data-detalle-cifra="' + escapar(pieza.id) +
          '" aria-label="Ver filas detrás de «' +
          escapar(pieza.titulo) + '»">Ver filas detrás</button>'
        : "") +
      "</span></div>";
  }
  if (pieza.tipo === "alerta") {
    const icono = datos.nivel === "rojo" ? "⛔" : datos.nivel === "ambar" ? "⚠" : "✓";
    const palabra = datos.nivel === "rojo" ? "Rojo" : datos.nivel === "ambar" ? "Ámbar" : "Verde";
    return '<div class="pieza-alerta nivel-' + escapar(datos.nivel || "ambar") +
      '"><strong>' + icono + " " + palabra + " · " + escapar(datos.mensaje || "") +
      "</strong>" + (datos.detalle
        ? '<p title="' + escapar(datos.detalle) + '">' +
          escapar((datos.extras && datos.extras.detalle_corto) ||
            datos.detalle) + "</p>" : "") +
      (pieza.opciones && pieza.opciones.arranque &&
          pieza.opciones.arranque.rol
        ? '<button type="button" class="boton secundario" ' +
          'data-detalle-cifra="' + escapar(pieza.id) +
          '" aria-label="Ver filas detrás de «' +
          escapar(pieza.titulo) + '»">' +
          "Ver filas detrás</button>"
        : "") + "</div>";
  }
  if (pieza.tipo === "grafico") {
    /* La pista del mapa solo nombra
       «Ver» si ese botón existe en el nivel mirado (con
       columna provincia, o ya en el nivel de datos, no hay
       «Ver» que pulsar). */
    const puedeVerMapa = datos.tipo_grafico === "mapa" &&
      datos.extras && datos.extras.geo
      ? (() => {
          const { nivelDatos, estadoGeo, orden } =
            geoAgregacion(pieza);
          return orden[estadoGeo.nivel] < orden[nivelDatos];
        })()
      : false;
    const pistaPulsar = pieza.opciones && pieza.opciones.arranque &&
        !PD.editando &&
        ["barras", "anillo", "mapa", "linea", "dispersion",
         "barras_apiladas", "mapa_calor"].includes(datos.tipo_grafico)
      ? (datos.tipo_grafico === "mapa"
          ? (puedeVerMapa
            ? "Pulsa un territorio para filtrar y ver dentro; «Ver» baja sin filtrar, «Filtrar» filtra sin bajar y «Filas» baja a sus registros. "
            : "Pulsa un territorio para filtrar; «Filtrar» filtra y «Filas» baja a sus registros. ")
          : datos.tipo_grafico === "linea"
            ? "Pulsa un punto para ver ese periodo; otro clic vuelve a todo. Mayús+clic: sus filas. "
            : "Pulsa para filtrar el resto; otro clic lo quita. Mayús+clic: sus filas. ") +
        "Con teclado, Tab llega a la primera opción de la pieza " +
        "y las flechas se mueven entre ellas; Tab otra vez sigue " +
        "a la siguiente pieza. "
      : "";
    const nota = pistaPulsar;
    const puntos = datos.puntos || [];
    const formatoY = (datos.extras && datos.extras.formato_y) || "numero";
    /* Miles con punto también en 1.500/5.500: es-ES a secas solo agrupa desde 10.000 y el
       mapa/resumen decía 5500 frente al 5.500 del resto. */
    const cifra = (valor) => valor === null || valor === undefined
      ? "sin datos"
      : formatearCifraUnica(valor, formatoY);
    const receta = (pieza.opciones && pieza.opciones.arranque) || {};
    const pulsable = receta.columna && !PD.editando;
    /* Desglose legible: con 5+ categorías o nombres largos
       las barras son una lista con nombre entero, barra y cifra,
       desplazable dentro de la pieza. En ECharts a 1366×768 las
       etiquetas se solapaban y no se leía qué barra era qué. */
    const nombreLargo = puntos.some((punto) => String(punto.x).length > 24);
    if (datos.tipo_grafico === "mapa" && datos.extras && datos.extras.geo) {
      return avisosRPropiaHtml(datos) + geoHtml(pieza, pistaPulsar, cifra);
    }
    if ((datos.tipo_grafico === "barras" &&
        (puntos.length >= 5 || nombreLargo)) ||
        (datos.tipo_grafico === "anillo" && nombreLargo)) {
      /* Anillo forzado con nombres largos: lista legible con
         nombre entero, barra, cifra y%; la leyenda del anillo
         se pisaba con el resumen. */
      const totalAnillo = datos.tipo_grafico === "anillo"
        ? puntos.reduce((suma, punto) => suma + (Number(punto.y) || 0), 0)
        : 0;
      /* «Otros» no manda en la escala ni se esconde bajo el
         scroll: con 6.750 € las barras de
         600-825 € se leían como un punto. Las nombradas escalan
         entre ellas y «Otros» va en fila fija visible debajo,
         declarada como suma de las restantes. */
      const otrosPunto = puntos.find((punto) =>
        String(punto.x) === "Otros");
      const nombrados = otrosPunto
        ? puntos.filter((punto) => punto !== otrosPunto) : puntos;
      const mayor = Math.max(0, ...nombrados.map((punto) =>
        Math.abs(Number(punto.y) || 0)));
      const grupoDesglose = pieza.id + "-desglose";
      const paradaDesglose = Math.max(0, nombrados.findIndex(
        (punto) => esCruceElegido(receta.columna, punto.x)));
      const filas = nombrados.map((punto, indiceDesglose) => {
        const valor = Number(punto.y);
        const ancho = mayor && Number.isFinite(valor)
          ? Math.max(1, Math.round(100 * Math.abs(valor) / mayor)) : 0;
        const interior = '<span class="desglose-nombre" title="' +
          escapar(String(punto.x)) + '">' +
          escapar(nombreDistinguible(punto.x, 30)) + '</span>' +
          '<span class="desglose-pista"><span class="desglose-barra' +
          (valor < 0 ? " negativa" : "") + '" style="width:' + ancho +
          '%"></span></span>' +
          '<span class="desglose-valor">' + escapar(cifra(punto.y)) +
          (totalAnillo ? " (" + (100 * (Number(punto.y) || 0) /
            totalAnillo).toLocaleString("es-ES",
            { maximumFractionDigits: 1 }) + " %)" : "") + "</span>";
        const elegida = esCruceElegido(receta.columna, punto.x);
        return pulsable
          ? '<div class="fila-con-filas' +
            claseCruce(receta.columna, punto.x) + '">' +
            '<button type="button" class="desglose-fila" data-cruce-valor="' +
            escapar(String(punto.x)) + '" data-cruce-pieza="' +
            escapar(pieza.id) + '" aria-pressed="' + String(elegida) +
            '" aria-label="Filtrar por ' +
            escapar(String(punto.x)) + ": " + escapar(cifra(punto.y)) +
            '"' + attrsRoving(grupoDesglose,
              indiceDesglose === paradaDesglose) +
            '>' + interior + "</button>" +
            htmlBotonFilas(pieza.id,
              { columna: receta.columna, valores: [punto.x] },
              String(punto.x), cifra(punto.y),
              { grupo: grupoDesglose, parada: false }) + "</div>"
          : '<div class="desglose-fila">' + interior + "</div>";
      }).join("");
      /* «Otros» filtra el resto agrupado y se atenúa/resalta
         como una fila más: antes
         era un div mudo, sin efecto ni anuncio al pulsarlo, y
         quedaba a plena opacidad con otra fila elegida. */
      const interiorOtros = '<span class="desglose-nombre">Otros ' +
        '(suma de las restantes)</span>' +
        '<span class="desglose-pista"><span class="desglose-barra' +
        ' otros" style="width:100%"></span></span>' +
        '<span class="desglose-valor">' +
        escapar(cifra(otrosPunto ? otrosPunto.y : null)) + "</span>";
      const filaOtros = !otrosPunto ? ""
        : pulsable && esOtrosAgrupado(pieza)
          ? '<div class="fila-con-filas desglose-otros-envoltura' +
            claseCruce(receta.columna, "Otros", ETIQUETA_OTROS) + '">' +
            '<button type="button" class="desglose-otros" ' +
            'data-cruce-valor="Otros" data-cruce-pieza="' +
            escapar(pieza.id) + '" aria-pressed="' +
            String(esCruceElegido(receta.columna, "Otros",
              ETIQUETA_OTROS)) +
            '" aria-label="Filtrar por Otros, suma de las ' +
            'categorías que no entran en el top 10: ' +
            escapar(cifra(otrosPunto.y)) + '"' +
            attrsRoving(grupoDesglose, !nombrados.length) +
            '>' + interiorOtros +
            "</button>" +
            htmlBotonFilas(pieza.id,
              { columna: receta.columna,
                valores: nombrados.map((punto) => String(punto.x)),
                excluir: true },
              ETIQUETA_OTROS, cifra(otrosPunto.y),
              { grupo: grupoDesglose, parada: false }) + "</div>"
          : '<div class="desglose-otros' +
            claseCruce(receta.columna, "Otros", ETIQUETA_OTROS) +
            '" title="Suma de las categorías que no entran en ' +
            'el top 10">' + interiorOtros + "</div>";
      return '<div class="desglose-lista' +
        (nombrados.length > 6 ? " dos-columnas" : "") + '"' +
        (pulsable ? "" : ' tabindex="0"') + ' role="region" ' +
        'aria-label="Reparto «' + escapar(pieza.titulo) + "»: " +
        puntos.length + ' categorías' +
        (pulsable
          ? ", una parada Tab y flechas para moverte entre ellas"
          : "") + '" aria-describedby="resumen-grafico-' +
        escapar(pieza.id) + '">' +
        (pulsable ? htmlAyudaRoving(grupoDesglose, puntos.length)
          : "") +
        filas + "</div>" + filaOtros +
        resumenGraficoHtml(pieza, datos, cifra, nota);
    }
    if (datos.tipo_grafico === "anillo") {
      /* Anillo con leyenda en lista: nombre entero, cifra y%,
         sin solapar la leyenda sobre el anillo. */
      const total = puntos.reduce((suma, punto) =>
        suma + (Number(punto.y) || 0), 0);
      const grupoAnillo = pieza.id + "-anillo";
      const paradaAnillo = Math.max(0, puntos.findIndex(
        (punto) => esCruceElegido(receta.columna, punto.x)));
      const leyenda = puntos.map((punto, indice) => {
        const pct = total
          ? (100 * (Number(punto.y) || 0) / total)
              .toLocaleString("es-ES", { maximumFractionDigits: 1 })
          : "0";
        const interior = '<span class="anillo-punto serie-' + (indice % 6) +
          '" aria-hidden="true"></span><span class="desglose-nombre" title="' +
          escapar(String(punto.x)) + '">' +
          escapar(nombreDistinguible(punto.x, 30)) +
          '</span><span class="desglose-valor">' +
          escapar(cifra(punto.y)) + " (" + pct + " %)</span>";
        const elegidaAnillo = esCruceElegido(receta.columna, punto.x);
        return pulsable
          ? '<div class="fila-con-filas' +
            claseCruce(receta.columna, punto.x) + '">' +
            '<button type="button" class="anillo-fila" data-cruce-valor="' +
            escapar(String(punto.x)) + '" data-cruce-pieza="' +
            escapar(pieza.id) + '" aria-pressed="' +
            String(elegidaAnillo) + '" aria-label="Filtrar por ' +
            escapar(String(punto.x)) + ": " + escapar(cifra(punto.y)) +
            " (" + pct + ' %)"' +
            attrsRoving(grupoAnillo, indice === paradaAnillo) +
            '>' + interior + "</button>" +
            htmlBotonFilas(pieza.id,
              { columna: receta.columna, valores: [punto.x] },
              String(punto.x), cifra(punto.y),
              { grupo: grupoAnillo, parada: false }) + "</div>"
          : '<div class="anillo-fila">' + interior + "</div>";
      }).join("");
      return '<div class="anillo-envoltura">' +
        '<div class="pieza-grafico anillo-grafico" data-grafico-pieza="' +
        escapar(pieza.id) + '" role="img" aria-label="' +
        escapar(etiquetaGrafico(pieza, datos, cifra)) +
        ' Los valores exactos también están en su leyenda." ' +
        'aria-describedby="resumen-grafico-' + escapar(pieza.id) +
        '"></div>' +
        '<div class="anillo-leyenda"' +
        (pulsable ? "" : ' tabindex="0"') + ' role="region" ' +
        'aria-label="Leyenda de «' + escapar(pieza.titulo) + '»' +
        (pulsable
          ? ": " + puntos.length + " categorías, una parada Tab " +
            "y flechas para moverte entre ellas" : "") + '">' +
        (pulsable ? htmlAyudaRoving(grupoAnillo, puntos.length)
          : "") +
        leyenda + "</div></div>" +
        resumenGraficoHtml(pieza, datos, cifra, nota);
    }
    const opcionesTeclado = (() => {
      if (PD.editando || !receta.rol) return [];
      if (datos.tipo_grafico === "linea" || receta.rol === "tendencia") {
        const filtroPeriodo = (definicion().filtros || []).find((f) =>
          f.opciones && f.opciones.arranque &&
          f.opciones.arranque.rol === "filtro_periodo");
        if (!filtroPeriodo) return [];
        return puntos.map((punto) => {
          const opcion = (filtroPeriodo.datos.opciones || []).find(
            (o) => o.etiqueta === punto.x);
          return opcion ? {
            periodo: opcion.valor, etiqueta: String(punto.x),
            cifra: cifra(punto.y),
            elegida: String(filtroPeriodo.datos.seleccion) ===
              String(opcion.valor),
            contexto: { periodo: opcion.valor },
          } : null;
        }).filter(Boolean);
      }
      if (!receta.columna) return [];
      /* Dispersión: varios puntos comparten x; la cifra del
         botón es la suma real de ese x en el recorte (extras
         del productor), que es lo que cruzar da; sumar los
         puntos de la muestra enseñada decía 681 € cuando el
         cruce daba 1.400 €. */
      const porX = new Map();
      for (const punto of puntos) {
        const clave = String(punto.x);
        if (clave === "Otros") continue;
        /* Mapa de calor: la cifra vive en
           extras.valor e y es la segunda categoría; sumar y
           anunciaba «0 €» falso habiendo dato. */
        const valorPunto = datos.tipo_grafico === "mapa_calor"
          ? Number(punto.extras && punto.extras.valor) || 0
          : Number(punto.y) || 0;
        const previo = porX.get(clave);
        if (previo) previo.y += valorPunto;
        else porX.set(clave, { x: punto.x, y: valorPunto });
      }
      if (datos.tipo_grafico === "dispersion" &&
          datos.extras && datos.extras.dispersion &&
          Array.isArray(datos.extras.dispersion.por_x)) {
        for (const realX of datos.extras.dispersion.por_x) {
          const opcionX = porX.get(String(realX.x));
          if (opcionX) opcionX.y = Number(realX.suma);
        }
      }
      const opciones = [...porX.values()].map((punto) => ({
        valor: punto.x,
        etiqueta: datos.tipo_grafico === "dispersion"
          ? String(receta.columna).replaceAll("_", " ") + " = " +
            Number(punto.x).toLocaleString("es-ES",
              { maximumFractionDigits: 2 })
          : String(punto.x),
        cifra: cifra(punto.y),
        elegida: esCruceElegido(receta.columna, punto.x),
        contexto: { columna: receta.columna, valores: [punto.x] },
      }));
      /* «Otros» también por teclado: misma exclusión que el clic. */
      const puntoOtros = puntos.find(
        (punto) => String(punto.x) === "Otros");
      if (puntoOtros && esOtrosAgrupado(pieza)) {
        opciones.push({
          valor: "Otros", etiqueta: ETIQUETA_OTROS,
          cifra: cifra(puntoOtros.y),
          elegida: esCruceElegido(receta.columna, "Otros",
            ETIQUETA_OTROS),
          contexto: { columna: receta.columna,
            valores: excluidosOtros(pieza), excluir: true },
        });
      }
      return opciones;
    })();
    /* Leyenda de series de
       apiladas en HTML en flujo (punto de color + nombre
       entero, envuelve en su hueco), como la del anillo; la
       leyenda ECharts sin sitio reservado se pisaba con las
       etiquetas de tramo, también en grises. */
    const seriesLeyenda = datos.tipo_grafico === "barras_apiladas"
      ? [...new Set(puntos.map((p) => p.serie).filter(Boolean))]
      : [];
    const leyendaSeries = seriesLeyenda.length > 1
      ? '<div class="leyenda-series" role="region" ' +
        'aria-label="Leyenda de series de «' +
        escapar(pieza.titulo) + '»">' +
        seriesLeyenda.map((nombre, indice) =>
          '<span class="leyenda-serie">' +
          '<span class="anillo-punto serie-' + (indice % 6) +
          '" aria-hidden="true"></span>' +
          escapar(nombre) + "</span>").join("") + "</div>"
      : "";
    return avisosRPropiaHtml(datos) +
      '<div class="pieza-grafico" data-grafico-pieza="' + escapar(pieza.id) +
      '" role="img" aria-label="' +
      escapar(etiquetaGrafico(pieza, datos, cifra)) +
      '" aria-describedby="resumen-grafico-' + escapar(pieza.id) +
      '"></div>' +
      leyendaSeries +
      htmlCruceTeclado(pieza, opcionesTeclado) +
      resumenGraficoHtml(pieza, datos, cifra, nota);
  }
  if (pieza.tipo === "tabla" && datos.columnas) {
    const filas = datos.filas || [];
    const cuentas = datos.cuentas || {};
    const total = cuentas.filas_entrada;
    const esMuestra = typeof total === "number" && total > filas.length;
    const resumenVisible = (datos.resumen || "")
      .replace(/^Se enseñan ([\d.]+) filas de la muestra declarada de ([\d.]+) de ([\d.]+) reales: no es el total\./,
        "Muestra declarada de $2 de $3 reales: se enseñan $1, no es el total.")
      .replace(/^Muestra de (\d+) de ([\d.]+) filas.*$/,
        "Muestra de $1 de $2: no es el total.")
      .replace(
      /^El periodo elegido \(«[^»]*»\) ya no existe en los datos: se enseña todo el periodo, sin comparación\. /,
      "Periodo caducado: todo. ")
      .replace(/ de todo el periodo \(\d+ en la salida\)/, "");
    const pintadas = filas.slice(0, FILAS_DETALLE_VISIBLES);
    /* Buscador y orden sobreviven al recálculo por filtros: se
       conservan y repintarPieza vuelve a pedirlos al productor
       con el universo nuevo. */
    const previo = PD.detalleEstado.get(pieza.id) || {};
    const estadoDetalle = {
      filas: pintadas, sufijo: "",
      buscado: previo.buscado || "", orden: previo.orden || null,
      // Sin buscador ni orden, los totales de la búsqueda
      // anterior no se heredan: el total es el de las filas.
      coincidencias: (previo.buscado || previo.orden)
        ? previo.coincidencias : undefined,
      totalesBusqueda: (previo.buscado || previo.orden)
        ? previo.totalesBusqueda : undefined,
    };
    PD.detalleEstado.set(pieza.id, estadoDetalle);
    /* Sin orden pedido, el de nacimiento por fecha se declara
       con su flecha: no es orden de llegada disfrazado. */
    const ordenVisible = estadoDetalle.orden ||
      (datos.extras && datos.extras.orden_defecto) || null;
    const ordenable = { piezaId: pieza.id, orden: ordenVisible, titulo: pieza.titulo };
    const semantica = datos.extras && datos.extras.columnas_semantica;
    const columnasVacias = (datos.extras &&
      datos.extras.columnas_vacias) || [];
    const chipVacias = columnasVacias.length
      ? '<span class="chip-columna-vacia" title="' +
        escapar(columnasVacias.map((vacia) =>
          "«" + vacia.nombre + "» viene vacía en las " +
          Number(vacia.filas).toLocaleString("es-ES") +
          " filas que miras: se enseña declarada, no se esconde."
        ).join(" ")) + '">' +
        escapar(columnasVacias.map((vacia) =>
          "«" + vacia.nombre + "»: vacía en las " +
          Number(vacia.filas).toLocaleString("es-ES") +
          " filas que miras").join(" · ")) + "</span>"
      : "";
    const verTodas = (filas.length > FILAS_DETALLE_VISIBLES || esMuestra)
      ? '<details class="pieza-detalle"><summary data-ver-todas="' +
        escapar(pieza.id) + '">' +
        (datos.extras && datos.extras.muestra_limite
          ? "Ver " + filas.length + " filas de la muestra " +
            "declarada de " +
            String(Number(datos.extras.muestra_limite.filas_muestra))
              .replace(/\B(?=(\d{3})+(?!\d))/g, ".") + " (de " +
            String(Number(datos.extras.muestra_limite.filas_reales))
              .replace(/\B(?=(\d{3})+(?!\d))/g, ".") + " reales)"
          : esMuestra
          ? "Ver la muestra guardada (" + filas.length + " de " +
            Number(total).toLocaleString("es-ES") + " filas)"
          : "Ver todas las filas (" + filas.length + ")") +
        '</summary><div class="tabla-envoltura" data-tabla-completa="' +
        escapar(pieza.id) + '" tabindex="0" ' +
        'role="region" aria-label="Tabla completa «' + escapar(pieza.titulo) +
        '">' + tablaHtmlDetalle(datos.columnas, filas, semantica,
          { ...ordenable,
            contexto: "en todas las filas de «" + pieza.titulo + "»" }) +
        "</div></details>"
      : "";
    const recorte = datos.extras && datos.extras.recorte;
    const ensenarResumen = datos.resumen &&
      (/muestra|caducado|pocas filas/i.test(datos.resumen) ||
        (recorte && recorte.deja_fuera > 0 && recorte.filas_salida <= 50));
    /* «Ver todas» vive en la fila de herramientas, en el flujo:
       absoluto abajo tapaba el final de la columna de notas. */
    return '<div class="detalle-herramientas">' +
      '<label class="buscador-detalle"><span class="solo-lector">' +
      "Buscar en el detalle</span>" +
      '<input type="search" data-buscador-detalle="' + escapar(pieza.id) +
      '" placeholder="Buscar…" aria-label="Buscar en el detalle de «' +
      escapar(pieza.titulo) + '»" value="' +
      escapar(estadoDetalle.buscado) + '"></label>' +
      '<span class="total-visible" data-total-visible="' + escapar(pieza.id) +
      '">' + escapar(totalVisibleDetalle(pieza, pintadas)) +
      "</span>" + verTodas + chipVacias +
      (ensenarResumen
        ? '<span class="suave resumen-detalle' +
          /* Nota larga (alcance de otra categoría, ~230
             caracteres): en la fila de herramientas se quedaba
             en una columna de ~153 px y aplastaba la tabla de
             la pieza a ~3 px. Marcada larga, el CSS la baja a su
             propia fila a ancho completo y se lee entera sin
             robar la tabla; la corta queda como cerró. */
          (resumenVisible.length > 90
            ? " resumen-detalle-largo" : "") +
          '" title="' + escapar(datos.resumen) +
          '">' + escapar(resumenVisible) + "</span>" : "") + "</div>" +
      '<div class="tabla-envoltura" tabindex="0" role="region" aria-label="Tabla «' +
      escapar(pieza.titulo) +
      '». Si no cabe, solo esta zona se desplaza en horizontal">' +
      tablaHtmlDetalle(datos.columnas, pintadas, semantica,
        { ...ordenable, compacta: true,
          contexto: "en la vista corta de «" + pieza.titulo + "»" }) +
      "</div>";
  }
  if (pieza.tipo === "filtro") {
    return '<p class="suave">Filtro de ' + escapar(datos.tipo_filtro || "") +
      ": vive en la barra de filtros de arriba.</p>";
  }
  return '<p class="suave">Pieza sin contenido que enseñar todavía.</p>';
}
