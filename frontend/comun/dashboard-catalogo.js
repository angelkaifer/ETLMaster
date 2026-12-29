"use strict";
/* ---------- Catálogo emergente por tareas ---------- */
function huecoLibre(ancho, alto) {
  // Primer hueco libre de la rejilla (lectura): una propuesta
  // aceptada nace en pantalla compactando, no debajo del mapa.
  const ocupadas = piezas().map((p) => p.posicion);
  const libre = (x, y) => !ocupadas.some((o) =>
    x < o.x + o.ancho && o.x < x + ancho && y < o.y + o.alto && o.y < y + alto);
  const fondo = ocupadas.reduce((max, o) => Math.max(max, o.y + o.alto), 0);
  for (let y = 0; y <= fondo; y += 1) {
    for (let x = 0; x + ancho <= 12; x += 1) {
      if (libre(x, y)) return { x, y, ancho, alto };
    }
  }
  return { x: 0, y: fondo, ancho, alto };
}
/* La pieza añadida nacía bajo el pliegue
   y no se veía al añadirla. Se lleva la vista a ella y se
   marca; sigue sin guardar, como anuncia la barra. */
function mostrarPiezaNueva(id) {
  PD.seleccionada = id;
  const llevar = () => {
    const tarjeta = document.querySelector(
      '[data-pieza="' + CSS.escape(id) + '"]');
    if (!tarjeta) return;
    tarjeta.scrollIntoView({ block: "center", behavior: "auto" });
    /* Foco en la pieza nueva:
       llevar la vista sin enfocar dejaba el foco en BODY
       al morir el botón de la propuesta; duplicar ya
       enfoca su copia. La segunda pasada solo repone si
       el foco sigue en BODY o en ella, sin robarlo. */
    if (!document.activeElement ||
        document.activeElement === document.body ||
        document.activeElement === tarjeta) {
      tarjeta.focus({ preventScroll: true });
    }
    tarjeta.classList.add("guia-destacada");
    setTimeout(() => tarjeta.classList.remove("guia-destacada"), 2400);
  };
  requestAnimationFrame(llevar);
  setTimeout(llevar, 350);
}
function mensajeFalloLimite(texto) {
  /* Un aviso de límite que menciona la
     casa la enlaza en el propio mensaje, no manda a buscarla
     en Ajustes y ayuda. Sin mención, el mensaje de siempre. */
  if (String(texto).includes("«Qué promete ETLMaster»") &&
      typeof mensajeConAccion === "function") {
    mensajeConAccion("mensaje-informes", texto, "fallo",
      "Qué promete ETLMaster", abrirQuePromete);
  } else {
    mensaje("mensaje-informes", texto, "fallo");
  }
}
function rechazoPieza61() {
  /* La pieza 61 se rechaza al añadirla en sesión, no al
     guardar; mismo texto en llano que el servidor, sin añadir
     nada ni marcar cambios sin guardar. */
  const maximo = Number(limitesPanel().piezas_por_panel) || 60;
  if (piezas().length < maximo) return false;
  const texto = "Un panel resumen admite hasta " + maximo +
    " piezas en una pantalla; quita una o parte el panel en " +
    "otro panel nuevo. El detalle vive fuera, en su tabla. " +
    "El porqué está en «Qué promete ETLMaster», en Ajustes " +
    "y ayuda. No se ha añadido nada.";
  mensajeFalloLimite(texto);
  anunciar(texto);
  return true;
}
function anadirPieza(pieza) {
  if (rechazoPieza61()) return false;
  cambiar((def) => { def.piezas.push(pieza); }, "Añadir pieza");
  PD.seleccionada = pieza.id;
  anunciar("Pieza «" + pieza.titulo + "» añadida al panel: " +
    "te llevo a ella. Cambios sin guardar en esta sesión.");
  mostrarPiezaNueva(pieza.id);
  return true;
}
function idNuevo(prefijo) {
  return prefijo + "-" + Math.random().toString(36).slice(2, 10);
}
function idPiezaInforme(informeId) {
  const base = "informe-" + String(informeId).replace(/[^A-Za-z0-9_-]/g, "-").slice(0, 70);
  const usados = new Set(piezas().map((p) => p.id));
  let id = base;
  let sufijo = 2;
  while (usados.has(id)) { id = base.slice(0, 76) + "-" + sufijo; sufijo += 1; }
  return id;
}
function abrirCatalogo() {
  const dialogo = $("dialogo-catalogo-dashboard");
  const informes = (estado.dashboard && estado.dashboard.informes) || [];
  /* Paso 1 resultado de lo mandado desde Salida
     (también los que ya están en el panel: el mismo resultado
     puede verse en varios tipos a la vez), paso 2 «¿Cómo la
     quieres ver?» con previa en vivo; nada se añade ni se
     guarda hasta pulsar «Añadir pieza».*/
  const enPanel = new Set(piezas().map((p) => p.informe_id)
    .filter(Boolean));
  const seleccion = { informeId: informes.length ? informes[0].id : null,
    vista: "grafico" };
  const informeElegido = () =>
    informes.find((i) => i.id === seleccion.informeId) || null;
  const pintarCatalogoVista = () => {
    const zonaResultados = $("catalogo-dashboard-informes");
    zonaResultados.innerHTML = informes.length
      ? informes.map((informe) =>
          '<button type="button" class="boton secundario vista-resultado" ' +
          'data-vista-resultado="' + escapar(informe.id) +
          '" aria-pressed="' +
          String(informe.id === seleccion.informeId) + '">' +
          escapar(informe.nombre) +
          (enPanel.has(informe.id)
            ? ' <span class="suave">(ya está en el panel: puedes ' +
              "añadir otra vista)</span>" : "") + "</button>").join("")
      : '<p class="suave">Todavía no hay ningún resultado: ' +
        "conecta una pieza a la Salida en 4 · Salida, pulsa " +
        "«▶ Ejecutar banco» y podrás elegir aquí cómo verlo.</p>";
    zonaResultados.querySelectorAll("[data-vista-resultado]")
      .forEach((boton) => boton.addEventListener("click", () => {
        seleccion.informeId = boton.dataset.vistaResultado;
        pintarCatalogoVista();
      }));
    const informe = informeElegido();
    const compat = informe ? analisisVista(informe).compat : {};
    if (informe && compat[seleccion.vista] &&
        !compat[seleccion.vista].compatible) {
      const primera = VISTAS_ENVIADO.find((v) =>
        compat[v.vista] && compat[v.vista].compatible);
      if (primera) seleccion.vista = primera.vista;
    }
    $("catalogo-vista-tipos").innerHTML = VISTAS_ENVIADO.map((vista) => {
      const estadoVista = compat[vista.vista] ||
        { compatible: false, motivo: "Elige primero un resultado." };
      return '<button type="button" class="vista-tipo-opcion" ' +
        'data-vista-tipo="' + vista.vista + '" aria-pressed="' +
        String(seleccion.vista === vista.vista) + '"' +
        (estadoVista.compatible ? "" : " disabled") + ">" +
        "<strong>" + escapar(vista.nombre) + "</strong>" +
        "<span>" + escapar(vista.que) + "</span>" +
        (estadoVista.compatible ? ""
          : '<span class="vista-tipo-motivo">' +
            escapar(estadoVista.motivo) + "</span>") + "</button>";
    }).join("");
    $("catalogo-vista-tipos").querySelectorAll("[data-vista-tipo]")
      .forEach((boton) => boton.addEventListener("click", () => {
        seleccion.vista = boton.dataset.vistaTipo;
        pintarCatalogoVista();
      }));
    const receta = informe && compat[seleccion.vista] &&
      compat[seleccion.vista].receta;
    const previa = $("catalogo-vista-previa");
    if (informe && receta) {
      const piezaPrevia = {
        id: "previa-vista",
        tipo: VISTAS_ENVIADO.find((v) => v.vista === seleccion.vista).tipo,
        titulo: tituloVistaVista(informe, receta),
        posicion: { x: 0, y: 0, ancho: 6, alto: 4 },
        bloqueada: false, informe_id: informe.id, datos: {},
        opciones: { vista: receta },
      };
      previa.innerHTML = '<article class="tarjeta pieza-dashboard ' +
        'vista-previa-tarjeta"><div class="pieza-cabecera"><h3>' +
        escapar(piezaPrevia.titulo) + ' <span class="vista-tipo">' +
        escapar(nombreTipoPieza(piezaPrevia)) + "</span></h3></div>" +
        '<div class="pieza-cuerpo">' +
        contenidoVista(piezaPrevia, informe, true) + "</div></article>" +
        '<p class="suave">Previa con las cifras reales de «' +
        escapar(informe.nombre) + "»" +
        (receta.grande
          ? "; esta pieza ocupa dos huecos de la rejilla ordenada."
          : "; nace en un hueco de la rejilla ordenada.") + "</p>";
    } else {
      previa.innerHTML = '<p class="suave">Elige un resultado y un ' +
        "tipo que encaje para ver aquí cómo quedará.</p>";
    }
    const botonAnadir = $("catalogo-vista-anadir");
    botonAnadir.disabled = !(informe && receta);
    botonAnadir.onclick = () => {
      if (!informe || !receta) return;
      if (!PD.editando) entrarEdicion();
      const piezaNueva = {
        id: idPiezaInforme(informe.id),
        tipo: VISTAS_ENVIADO.find((v) => v.vista === seleccion.vista).tipo,
        titulo: tituloVistaVista(informe, receta),
        posicion: huecoRejillaVista(receta.grande),
        bloqueada: false, informe_id: informe.id, datos: {},
        opciones: { vista: receta },
      };
      if (anadirPieza(piezaNueva)) dialogo.close();
    };
  };
  $("catalogo-vista-cancelar").onclick = () => dialogo.close();
  pintarCatalogoVista();
  /* Catálogo cerrado desde columnas compatibles:
     cada subtipo con su receta recalculable o explicación. */
  const arranqueCat = arranqueActual() || {};
  /* Los gráficos desde columnas salen de la salida final del
     proyecto aunque el panel traiga piezas del banco: sin este
     respaldo salían todos deshabilitados con motivo falso. */
  const perfilCat = arranqueCat.perfil ||
    ((estado.dashboard && estado.dashboard.arranque) || {}).perfil || {};
  const columnasCat = perfilCat.columnas || [];
  const medidaCat = perfilCat.medida_principal || perfilCat.medida_media;
  const dimensionesCat = columnasCat.filter((c) => (c.utilizable ?? c.sana) &&
    ["categorica", "geografica", "booleana"].includes(c.rol));
  const geoCat = columnasCat.find((c) => (c.utilizable ?? c.sana) && c.rol === "geografica");
  const numericasCat = columnasCat.filter((c) => (c.utilizable ?? c.sana) &&
    c.rol === "numerica" && c.agregacion === "suma");
  const anilloCat = dimensionesCat.find((c) =>
    c.cardinalidad >= 2 && c.cardinalidad <= 6);
  const compatCat = {
    linea: perfilCat.temporal && medidaCat ? null
      : "Línea necesita una columna de fecha sana y una cifra.",
    barras: dimensionesCat.length && medidaCat ? null
      : "Barras necesita una categoría y una cifra.",
    anillo: anilloCat && medidaCat ? null
      : "Anillo necesita una categoría de 2 a 6 valores y una cifra.",
    barras_apiladas: dimensionesCat.length >= 2 && medidaCat ? null
      : "Apiladas necesita dos categorías y una cifra.",
    dispersion: numericasCat.length >= 2 ? null
      : "Dispersión necesita dos cifras distintas.",
    mapa: geoCat && medidaCat ? null
      : "Mapa necesita una columna geográfica (provincia, ciudad, municipio…) y una cifra.",
    mapa_calor: dimensionesCat.length >= 2 && medidaCat ? null
      : "Mapa de calor necesita dos categorías y una cifra.",
  };
  const motivosCat = [];
  dialogo.querySelectorAll("[data-anadir-grafico]").forEach((boton) => {
    const subtipo = boton.dataset.anadirGrafico;
    const motivo = compatCat[subtipo];
    boton.disabled = Boolean(motivo);
    boton.title = motivo || "Se calcula desde tu salida final";
    const baseBoton = boton.dataset.etiquetaBase ||
      (boton.dataset.etiquetaBase = boton.textContent.trim());
    boton.textContent = motivo
      ? baseBoton + " — " + motivo : baseBoton;
    if (motivo) motivosCat.push(motivo);
    boton.onclick = () => {
      if (motivo) return;
      const dimension = perfilCat.dimension_explica ||
        (dimensionesCat[0] && dimensionesCat[0].nombre);
      const segunda = dimensionesCat.find((c) =>
        c.nombre !== dimension);
      const receta = {
        rol: "grafico_manual", subtipo,
        salida_id: perfilCat.salida_id, medida: medidaCat,
        agregacion: (columnasCat.find((c) => c.nombre === medidaCat) || {})
          .agregacion || "suma",
      };
      const llano = (nombre) => String(nombre || "").replaceAll("_", " ");
      let titulo = "¿Qué dice el gráfico?";
      if (subtipo === "linea") {
        titulo = "¿Cómo va " + llano(medidaCat) + " en el tiempo?";
      } else if (subtipo === "dispersion") {
        receta.medida = numericasCat[0].nombre;
        receta.columna = numericasCat[1].nombre;
        titulo = "¿" + llano(numericasCat[0].nombre) + " frente a " +
          llano(numericasCat[1].nombre) + "?";
      } else if (subtipo === "mapa") {
        receta.columna = geoCat.nombre;
        titulo = "¿Dónde pasa? Mapa por comunidades";
      } else if (subtipo === "anillo") {
        receta.columna = anilloCat.nombre;
        titulo = "¿Parte del todo por " + llano(anilloCat.nombre) + "?";
      } else {
        receta.columna = dimension;
        titulo = "¿Cómo se reparte por " + llano(dimension) + "?";
        if (["barras_apiladas", "mapa_calor"].includes(subtipo)) {
          receta.columna2 = segunda.nombre;
          titulo = subtipo === "mapa_calor"
            ? "¿Cómo cruzan " + llano(dimension) + " y " +
              llano(segunda.nombre) + "?"
            : "¿Cómo se compone " + llano(dimension) + " por " +
              llano(segunda.nombre) + "?";
        }
      }
      if (!PD.editando) entrarEdicion();
      const piezaNueva = {
        id: idNuevo("grafico-" + subtipo), tipo: "grafico",
        titulo, posicion: huecoRejillaVista(false), bloqueada: false,
        informe_id: null, datos: {},
        opciones: { arranque: receta,
          procedencia: "Sale de tu salida final. Cálculo: gráfico " +
            subtipo.replaceAll("_", " ") + " desde las columnas " +
            [receta.columna, receta.columna2, receta.medida]
              .filter(Boolean).join(", ") + "." },
      };
      anadirPieza(piezaNueva);
      dialogo.close();
      recalcularAfectadas([piezaNueva.id],
        "Gráfico añadido desde tus columnas");
    };
  });
  const zonaMotivos = $("catalogo-dashboard-graficos-motivos");
  if (zonaMotivos) zonaMotivos.textContent = motivosCat.join(" ");
  /* Pieza en espera de R: con R listo no se añade un aviso
     que diría «falta R» mintiendo; se dice el camino real. */
  const botonR = dialogo.querySelector(
    '[data-anadir-propia="espera_r"]');
  const notaR = $("catalogo-dashboard-r-nota");
  const estadoR = estadoRDashboard();
  const rListo = estadoR && estadoR.disponible &&
    estadoR.estado === "listo";
  if (botonR) {
    botonR.disabled = Boolean(rListo);
    botonR.title = rListo
      ? "R listo: construye el contraste en el banco y envíalo aquí"
      : "Añade la pieza en espera ámbar, sin cifra inventada";
  }
  if (notaR) {
    notaR.textContent = rListo
      ? "R listo en este equipo: construye el contraste en " +
        "el banco de «4 · Salida e informes» y envíalo a este panel."
      : "El contraste se construye en el banco de «4 · " +
        "Salida e informes» y se envía aquí. Sin R, su pieza " +
        "queda en espera en ámbar, sin cifra inventada; " +
        "puedes añadirla ya desde aquí.";
  }
  if (!estadoR && typeof comprobarAvisoPermanenteR === "function") {
    comprobarAvisoPermanenteR().then(() => {
      pintarBandaR();
      if (dialogo.open) abrirCatalogo();
    }).catch(() => {});
  }
  abrirDialogoDashboard(dialogo);
}
function anadirPropia(clave) {
  const plantillas = {
    indicador: { tipo: "indicador", titulo: "Cifra importante",
      // 4×3: cifra, etiqueta y comparación visibles sin scroll
      // interno, también con la barra de edición encima.
      posicion: huecoRejillaVista(false),
      datos: { valor: 0, valor_anterior: 0, formato: "numero",
        etiqueta: "Edítala en «Editar pieza»" } },
    grafico: { tipo: "grafico", titulo: "Cómo va en el tiempo",
      posicion: huecoRejillaVista(false),
      datos: { avisos: [], supuestos: [], resumen: null, cuentas: null,
        cifra: null, tipo_grafico: "linea", columna_x: "Periodo",
        columna_y: "Valor", columna_grupo: null, extras: {},
        tabla_exacta: null,
        puntos: [{ x: "Ene", y: 0, serie: null, extras: {} },
                 { x: "Feb", y: 0, serie: null, extras: {} }] } },
    tabla: { tipo: "tabla", titulo: "Detalle", posicion: huecoRejillaVista(false),
      datos: { avisos: [], supuestos: [], resumen: null, cuentas: null,
        cifra: null, columnas: [{ nombre: "Concepto", tipo: "texto" },
          { nombre: "Valor", tipo: "numero" }],
        filas: [{ Concepto: "Ejemplo", Valor: 0 }] } },
    alerta: { tipo: "alerta", titulo: "Que me avise", posicion: huecoRejillaVista(false),
      datos: { nivel: "ambar", mensaje: "Escribe qué hay que mirar",
        detalle: "El semáforo avisa con icono, palabra y color." } },
    texto: { tipo: "texto", titulo: "Conclusión", posicion: huecoRejillaVista(true),
      datos: { texto: "Escribe la conclusión en lenguaje de negocio." } },
    /* Pieza en espera de R alcanzable desde el catálogo
aviso ámbar guardable, sin cifra
       inventada; el contraste se construye en el banco. */
    espera_r: { tipo: "texto",
      titulo: "Contraste estadístico (en espera de R)",
      posicion: huecoRejillaVista(false),
      datos: { avisos: [], supuestos: [], resumen: null,
        cuentas: null, cifra: null,
        texto: "En espera: falta R. El contraste estadístico " +
          "se construye en el banco de «4 · Salida e informes» " +
          "y se envía a este panel; sin R esta pieza espera " +
          "en ámbar, sin cifra inventada. El resto del panel " +
          "funciona perfecto sin R.",
        aviso: true, motivo: "espera_r", nivel: "ambar" } },
  };
  if (clave === "filtro") {
    cambiar((def) => {
      def.filtros = def.filtros || [];
      def.filtros.push({
        id: idNuevo("filtro"), tipo: "filtro", titulo: "Periodo",
        posicion: { x: 0, y: 0, ancho: 3, alto: 2 }, bloqueada: false,
        informe_id: null,
        datos: { tipo_filtro: "periodo", seleccion: null, afectadas: [],
          opciones: [{ valor: "30d", etiqueta: "Últimos 30 días" },
                     { valor: "mes", etiqueta: "Este mes" },
                     { valor: "trimestre", etiqueta: "Este trimestre" }] },
        opciones: {},
      });
    }, "Añadir filtro");
    return;
  }
  const base = plantillas[clave];
  if (base) anadirPieza({ ...base, id: idNuevo(clave), bloqueada: false,
    informe_id: null, opciones: {} });
}

/* ---------- Modificar pieza: cifras desde la edición ---------- */
function esArranque(pieza) {
  return Boolean(pieza.opciones && pieza.opciones.arranque &&
    pieza.opciones.arranque.rol);
}
/*Inspector flotante opaco adaptativo. Todo
   Modificar en un sitio —medida, agregación, formato,
   comparación, título automático/manual y procedencia— sin
   reflujo del lienzo; aplicar recalcula solo la pieza y queda
   como cambio sin guardar de la sesión (sin autosave).*/
let focoAntesInspector = null;
let selectorFocoInspector = null;
let inspectorSucio = false;
async function cerrarInspector(forzar) {
  /* Inspector flotante: cerrar con cambios sin aplicar
     pregunta encima con la segura mandando; aplicar,
     deshacer la sesion o navegar a otra accion ya declarada
     fuerzan el cierre sin preguntar dos veces. */
  const dialogo = $("dialogo-modificar-pieza");
  if (!forzar && inspectorSucio && dialogo && dialogo.open) {
    const cerrar = await confirmarDashboard(
      "¿Cerrar sin aplicar?",
      "Tienes cambios sin aplicar en esta pieza. Si cierras " +
      "ahora, se tiran y la pieza queda como estaba.",
      "Cerrar sin aplicar", "Seguir editando", "neutro");
    if (!cerrar) return false;
  }
  inspectorSucio = false;
  if (dialogo && dialogo.open) dialogo.close();
  devolverFocoSinCaerEnBody(focoAntesInspector,
    selectorFocoInspector);
  focoAntesInspector = null;
  selectorFocoInspector = null;
  return true;
}
function camposTituloInspector(pieza) {
  const receta = (pieza.opciones && pieza.opciones.arranque) || {};
  const manual = Boolean(receta.titulo_manual ||
    (pieza.opciones && pieza.opciones.titulo_manual));
  const automatico = (pieza.datos && pieza.datos.extras &&
    pieza.datos.extras.titulo_automatico) || "";
  return '<label>Título<input id="modificar-titulo" maxlength="200" value="' +
    escapar(pieza.titulo) + '"></label>' +
    '<label class="casilla"><input type="checkbox" ' +
    'id="modificar-titulo-automatico"' + (manual ? "" : " checked") +
    (automatico ? "" : " disabled") +
    '> Título automático' +
    (automatico
      ? " (dice lo que calcula: «" + escapar(automatico) + "»)"
      : " (esta pieza no tiene título automático)") +
    "</label>" +
    '<p class="suave">Si escribes el título a mano, se respeta ' +
    "aunque cambies la medida; con el automático, se actualiza " +
    "con la cifra.</p>";
}
function vistaActualVista(pieza) {
  const vista = recetaVista(pieza);
  if (vista) return vista.vista;
  const enviado = recetaEnviado(pieza);
  if (enviado) {
    return { cifra: "indicador", reparto: "grafico", serie: "grafico",
      tabla: "tabla" }[enviado.rol] || null;
  }
  return null;
}
function camposTipoVista(pieza, informe) {
  /* Cambio de tipo en Editar: conserva resultado, título,
     sitio y huecos; si el nuevo tipo no encaja se dice por qué
     y no se convierte a medias; bloqueada no cambia.*/
  if (!informe) return "";
  const actual = vistaActualVista(pieza);
  const compat = analisisVista(informe).compat;
  return '<fieldset class="vista-cambiar-tipo"><legend>Tipo de pieza</legend>' +
    '<p class="suave">Cambia cómo se ve este resultado sin rehacer ' +
    "el Dashboard: conserva resultado, título, sitio y huecos. " +
    "Deshacer de la sesión lo revierte.</p>" +
    (pieza.bloqueada
      ? '<p class="suave">Pieza bloqueada: no cambia de tipo hasta ' +
        "desbloquearla.</p>" : "") +
    '<div class="vista-tipos">' + VISTAS_ENVIADO.map((vista) => {
      const estadoVista = compat[vista.vista];
      const deshabilitado = pieza.bloqueada ||
        !estadoVista.compatible;
      return '<button type="button" class="vista-tipo-opcion" ' +
        'data-cambiar-tipo-vista="' + vista.vista + '" aria-pressed="' +
        String(actual === vista.vista) + '"' +
        (deshabilitado ? " disabled" : "") + ">" +
        "<strong>" + escapar(vista.nombre) + "</strong>" +
        "<span>" + escapar(vista.que) + "</span>" +
        (!estadoVista.compatible
          ? '<span class="vista-tipo-motivo">' +
            escapar(estadoVista.motivo) + "</span>" : "") +
        "</button>";
    }).join("") + "</div></fieldset>";
}
/* ----------: editar sobre el lienzo ---------- */
const FORMAS_GRAFICO = [
  { forma: "barras", nombre: "Barras",
    mini: '<span class="edicion-mini-barras" aria-hidden="true"><i style="width:90%"></i><i style="width:60%"></i><i style="width:35%"></i></span>' },
  { forma: "columnas", nombre: "Columnas",
    mini: '<span class="edicion-mini-columnas" aria-hidden="true"><i style="height:90%"></i><i style="height:60%"></i><i style="height:35%"></i></span>' },
  { forma: "linea", nombre: "Línea",
    mini: '<svg class="edicion-mini-linea" viewBox="0 0 40 24" aria-hidden="true"><polyline points="2,20 14,8 26,14 38,3" fill="none" stroke="currentColor" stroke-width="2.5"/></svg>' },
  { forma: "tarta", nombre: "Tarta",
    mini: '<svg class="edicion-mini-reparto" viewBox="0 0 24 24" aria-hidden="true"><path d="M12,12 L12,2 A10,10 0 0 1 21,17 Z" fill="#007A8C"/><path d="M12,12 L21,17 A10,10 0 0 1 5,20 Z" fill="#E69F00"/><path d="M12,12 L5,20 A10,10 0 0 1 12,2 Z" fill="#087F5B"/></svg>' },
  { forma: "rosquilla", nombre: "Rosquilla",
    mini: '<svg class="edicion-mini-reparto" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8" fill="none" stroke="#007A8C" stroke-width="5" stroke-dasharray="22 28"/><circle cx="12" cy="12" r="8" fill="none" stroke="#E69F00" stroke-width="5" stroke-dasharray="16 34" stroke-dashoffset="-22"/></svg>' },
  { forma: "reparto", nombre: "Reparto",
    mini: '<svg class="edicion-mini-reparto" viewBox="0 0 24 24" aria-hidden="true"><path d="M12,12 L12,2 A10,10 0 0 1 21,17 Z" fill="#007A8C"/><path d="M12,12 L21,17 A10,10 0 0 1 5,20 Z" fill="#E69F00"/><path d="M12,12 L5,20 A10,10 0 0 1 12,2 Z" fill="#087F5B"/></svg>' },
];
/* Mapa de tamaños sobre la rejilla de 12:
   pequeña 3×4, mediana 6×4, grande 12×4
. Un tamaño libre heredado no se finge
   preset: ningún botón marcado y se dice su medida. */
const TAMANOS_PIEZA = [
  { nombre: "Pequeña", ancho: 3, alto: 4 },
  { nombre: "Mediana", ancho: 6, alto: 4 },
  { nombre: "Grande", ancho: 12, alto: 4 },
];
function formaActualEdicion(pieza) {
  const receta = recetaVista(pieza);
  if (receta && receta.vista === "grafico") {
    return receta.forma || "barras";
  }
  const receta61 = recetaEnviado(pieza);
  if (receta61 && receta61.rol === "reparto") {
    return receta61.forma || "barras";
  }
  if (receta61 && receta61.rol === "serie") {
    return receta61.forma || "linea";
  }
  if (!pieza.informe_id && pieza.tipo === "grafico" &&
      !esArranque(pieza)) {
    return { barras: "barras", linea: "linea",
      anillo: "reparto" }[(pieza.datos || {}).tipo_grafico] || null;
  }
  return null;
}
function motivoFormaEdicion(pieza, forma) {
  if (pieza.bloqueada) {
    return "Pieza bloqueada: no cambia de gráfico hasta desbloquearla.";
  }
  const receta = recetaVista(pieza);
  const receta61 = recetaEnviado(pieza);
  if ((receta && receta.vista === "grafico") ||
      (receta61 && ["reparto", "serie"].includes(receta61.rol))) {
    const informe = informeDe(pieza);
    const pares = !informe ? []
      : receta ? vistaDatosVista(informe, receta).pares || []
      : ((informe.tabla || {}).filas || []).map((fila) => ({
          valor: fila[receta61.columna_valor] }));
    if (forma === "linea" && pares.length < 2) {
      return "La línea necesita al menos dos grupos que unir.";
    }
    if (["reparto", "tarta", "rosquilla"].includes(forma) &&
        pares.some((par) => (Number(par.valor) || 0) < 0)) {
      return "La tarta no puede enseñar valores negativos: " +
        "una porción no puede ser menos que nada; míralo en " +
        "barras, columnas o línea.";
    }
    return null;
  }
  if (forma === "columnas") {
    return "En esta pieza manual las columnas no están: " +
      "barras, línea, tarta o reparto sí.";
  }
  return null;
}
function camposEdicion(pieza) {
  const forma = formaActualEdicion(pieza);
  const esGrafico = forma !== null;
  const graficoHtml = esGrafico
    ? '<fieldset class="edicion-cambiar-grafico"><legend>' +
      "Cambiar el gráfico</legend>" +
      '<p class="suave">Editar es enseñar distinto, nunca ' +
      "tocar el dato. Toca y cambia: misma cifra exacta, " +
      "mismo formato.</p>" +
      '<div class="edicion-formas">' + FORMAS_GRAFICO.map((opcion) => {
        const motivo = motivoFormaEdicion(pieza, opcion.forma);
        const actual = forma === opcion.forma;
        return '<button type="button" class="edicion-forma" ' +
          'data-edicion-forma="' + opcion.forma + '" aria-pressed="' +
          String(actual) + '"' + (motivo ? " disabled" : "") + ">" +
          opcion.mini + "<strong>" + opcion.nombre +
          (actual ? " · ahora" : "") + "</strong>" +
          (motivo ? '<span class="vista-tipo-motivo">' +
            escapar(motivo) + "</span>" : "") + "</button>";
      }).join("") + "</div></fieldset>"
    : "";
  const preset = TAMANOS_PIEZA.find((t) =>
    t.ancho === pieza.posicion.ancho &&
    t.alto === pieza.posicion.alto);
  const tamanoHtml =
    '<fieldset class="edicion-tamano"><legend>Tamaño</legend>' +
    '<p class="suave">3×4 · 6×4 (un hueco) · 12×4 (dos ' +
    "huecos)." +
    (pieza.bloqueada
      ? " Pieza bloqueada: no cambia de tamaño hasta " +
        "desbloquearla." : "") +
    (preset ? "" : " Tamaño libre heredado (ancho " +
      pieza.posicion.ancho + ", alto " + pieza.posicion.alto +
      "), sin marcar.") + "</p>" +
    '<div class="edicion-tamanos">' + TAMANOS_PIEZA.map((t) =>
      '<button type="button" class="boton secundario" ' +
      'data-edicion-tamano="' + t.ancho + "x" + t.alto +
      '" aria-pressed="' + String(preset === t) + '"' +
      (pieza.bloqueada ? " disabled" : "") + ">" + t.nombre +
      (preset === t ? " · ahora" : "") + "</button>").join("") +
    "</div></fieldset>";
  return '<div class="edicion-editar-pieza">' +
    graficoHtml + tamanoHtml +
    '<div class="edicion-fila-compartir-quitar">' +
    '<fieldset class="edicion-compartir"><legend>Compartir · ' +
    "Exportar</legend>" +
    '<p class="suave">Solo este resultado, sin fila ' +
    "añadida. Nada sale solo.</p>" +
    '<button type="button" class="boton secundario" ' +
    'data-edicion-compartir="' + escapar(pieza.id) +
    '" aria-haspopup="dialog">Compartir · Exportar</button>' +
    "</fieldset>" +
    '<fieldset class="edicion-quitar"><legend>Quitar</legend>' +
    (pieza.bloqueada
      ? '<p class="suave">Pieza bloqueada: no se quita hasta ' +
        "desbloquearla.</p>" : "") +
    '<button type="button" class="boton peligro" ' +
    'data-edicion-quitar="' + escapar(pieza.id) + '"' +
    (pieza.bloqueada ? " disabled" : "") +
    ">Quitar esta pieza</button>" +
    '<p class="suave">Se quita del Dashboard, no de tus ' +
    "datos; Deshacer la trae de vuelta.</p></fieldset>" +
    "</div></div>";
}
function aplicarTamanoEdicion(piezaId, ancho, alto) {
  const pieza = piezaPorId(piezaId);
  if (!pieza || pieza.bloqueada) return;
  if (pieza.posicion.ancho === ancho &&
      pieza.posicion.alto === alto) return;
  const antes = JSON.stringify(
    piezas().map((p) => p.posicion));
  fotoParaDeshacer();
  pieza.posicion.ancho = ancho;
  pieza.posicion.alto = alto;
  pieza.posicion.x = Math.min(pieza.posicion.x, 12 - ancho);
  pintarLienzoPanel();
  /* Si al crecer corría vecinas, la rejilla viva ya las ha
     corrido: se lee su sitio real y se declara. */
  document.querySelectorAll("#dashboard-rejilla .grid-stack-item")
    .forEach((elemento) => {
      const otra = piezaPorId(elemento.getAttribute("gs-id"));
      const nodo = elemento.gridstackNode || {};
      if (otra && !otra.bloqueada && Number.isFinite(nodo.x)) {
        otra.posicion = { x: nodo.x, y: nodo.y,
          ancho: nodo.w, alto: nodo.h };
      }
    });
  const corridas = piezas().filter((p, indice) =>
    p.id !== piezaId &&
    JSON.stringify(p.posicion) !==
      JSON.stringify(JSON.parse(antes)[indice])).length;
  marcarSucioSesion();
  anunciar("«" + pieza.titulo + "» ahora mide " + ancho + "×" +
    alto + "." + (corridas
      ? " " + corridas + (corridas === 1
          ? " pieza que estorbaba se ha corrido"
          : " piezas que estorbaban se han corrido") +
        "; deshacer lo devuelve todo."
      : "") + " Cambios sin guardar en esta sesión.");
  abrirModificar(piezaId);
  const boton = document.querySelector(
    '[data-edicion-tamano="' + ancho + "x" + alto + '"]');
  if (boton) boton.focus({ preventScroll: true });
}
function aplicarFormaEdicion(piezaId, forma) {
  const pieza = piezaPorId(piezaId);
  if (!pieza || pieza.bloqueada ||
      formaActualEdicion(pieza) === forma ||
      motivoFormaEdicion(pieza, forma)) return;
  fotoParaDeshacer();
  const receta = recetaVista(pieza);
  const receta61 = recetaEnviado(pieza);
  if (receta && receta.vista === "grafico") {
    receta.forma = forma;
  } else if (receta61 &&
      ["reparto", "serie"].includes(receta61.rol)) {
    receta61.forma = forma;
  } else {
    pieza.datos = { ...pieza.datos,
      tipo_grafico: { barras: "barras", linea: "linea",
        reparto: "anillo", tarta: "tarta", rosquilla: "rosquilla" }[forma] };
  }
  marcarSucioSesion();
  repintarPieza(pieza);
  const nombre = FORMAS_GRAFICO.find((f) => f.forma === forma).nombre;
  anunciar("Gráfico en " + nombre.toLowerCase() +
    ": misma cifra exacta, solo cambia cómo se enseña. " +
    "Cambios sin guardar en esta sesión.");
  abrirModificar(piezaId);
  const boton = document.querySelector(
    '[data-edicion-forma="' + forma + '"]');
  if (boton) boton.focus({ preventScroll: true });
}
function abrirModificar(piezaId) {
  const pieza = piezaPorId(piezaId);
  if (!pieza) return;
  if (!PD.editando) entrarEdicion();
  PD.seleccionada = piezaId;
  document.querySelectorAll("[data-pieza]").forEach((otra) =>
    otra.classList.toggle("seleccionada",
      otra.dataset.pieza === piezaId));
  selectorFocoInspector =
    '[data-modificar="' + CSS.escape(piezaId) + '"]';
  focoAntesInspector = document.querySelector(
    selectorFocoInspector) || document.activeElement;
  const dialogo = $("dialogo-modificar-pieza");
  const datos = pieza.datos || {};
  let campos = "";
  if (pieza.informe_id) {
    /* Modificar desde su productor: la cifra no se teclea aquí;
       se va a la pieza del banco que la produce o se actualiza
       la tarjeta desde esa pieza. */
    const informe = informeDe(pieza);
    campos = '<p class="suave">La cifra la calcula su pieza del ' +
      "banco (su productor): aquí cambias su título, su sitio y su " +
      "tamaño; la cifra se cambia en el banco.</p>" +
      (informe && informe.pieza_id
        ? '<span class="fila-botones">' +
          '<button type="button" class="boton secundario" ' +
          'data-productor-banco="' + escapar(informe.pieza_id) +
          '">Editar en el banco</button>' +
          '<button type="button" class="boton secundario" ' +
          'data-productor-actualizar="' + escapar(informe.pieza_id) +
          '">Actualizar desde el banco</button></span>'
        : '<p class="suave">Este resultado no viene de una pieza ' +
          "del banco: se edita en su informe.</p>") +
      camposTituloInspector(pieza) + camposTipoVista(pieza, informe);
  } else if (esArranque(pieza)) {
    /* Pieza de la salida: medida, columna, agregación, formato y
       comparación viven en su receta y el servidor recalcula de
       verdad al aplicar (nunca se teclea una cifra sobre datos
       reales). Solo se ofrece lo que el productor sabe calcular
       con estas columnas. */
    const receta = pieza.opciones.arranque;
    const rol = receta.rol === "grafico_manual"
      ? { linea: "tendencia", barras: "desglose", anillo: "desglose",
          mapa: "geo", dispersion: "dispersion",
          barras_apiladas: "barras_apiladas",
          mapa_calor: "mapa_calor" }[receta.subtipo] || "desglose"
      : receta.rol;
    const perfil = (arranqueActual() || {}).perfil || {};
    const columnas = perfil.columnas || [];
    /* Solo columnas sanas elegibles: la rota (80% huecos) no
       se ofrece como medida ni dimensión.
       Si la actual ya es la rota, se enseña marcada para que
       se vea qué hay, sin ofrecer otras rotas. */
    const medidaActualPrevia = receta.medida ||
      perfil.medida_principal || perfil.medida_media;
    const medidas = columnas.filter((c) =>
      c.rol === "numerica" && ["suma", "media", "porcentaje"]
        .includes(c.agregacion || "suma") &&
      ((c.utilizable ?? c.sana) || c.nombre === medidaActualPrevia));
    const dimensiones = columnas.filter((c) =>
      ["categorica", "geografica", "booleana", "identificador"]
        .includes(c.rol) &&
      ((c.utilizable ?? c.sana) || c.nombre === receta.columna ||
        c.nombre === receta.columna2));
    const opciones = (lista, elegida) => lista.map((c) =>
      '<option value="' + escapar(c.nombre) + '"' +
      ' data-es-dinero="' + String(Boolean(c.es_dinero)) + '"' +
      ' data-tipo="' + escapar(c.tipo || "") + '"' +
      (c.nombre === elegida ? " selected" : "") + ">" +
      escapar(c.nombre_llano || c.nombre.replaceAll("_", " ")) +
      (c.descartadas
        ? " (con " + c.descartadas + " filas descartadas)"
        : c.sana ? "" : " (rota: " +
          Math.round(c.pct_vacios || 0) + " % vacía)") +
      "</option>").join("");
    const conAgregacion = ["indicador_medida", "indicador_media",
      "indicador_maximo", "tendencia", "desglose",
      "segunda_dimension", "geo", "booleana_grafico",
      "barras_apiladas", "mapa_calor"].includes(rol);
    const esIndicador = rol.startsWith("indicador");
    const medidaActual = receta.medida || perfil.medida_principal ||
      perfil.medida_media;
    const columnaMedida = columnas.find((c) => c.nombre === medidaActual) || {};
    const agregacionActual = receta.agregacion ||
      (rol === "indicador_media" ? "media"
        : rol === "indicador_maximo" ? "maximo"
        : columnaMedida.agregacion || "suma");
    const esNotaOPorcentaje = ["media", "porcentaje"]
      .includes(columnaMedida.agregacion);
    const agregaciones = [
      ["suma", "Suma"], ["media", "Media por fila"],
      ["conteo", "Conteo de filas con valor"],
      ["maximo", "Mayor valor"], ["minimo", "Menor valor"],
    ].filter(([valor]) => !(valor === "suma" && esNotaOPorcentaje));
    const formatoActual = receta.formato ||
      (agregacionActual === "porcentaje" ||
        columnaMedida.tipo === "porcentaje" ? "porcentaje"
        : columnaMedida.es_dinero ? "moneda" : "numero");
    const compReceta = receta.comparacion || {};
    campos = '<p class="suave">Esta cifra sale de tu salida final. ' +
      "Cambia lo que quieras y se recalcula de verdad al aplicar; " +
      "queda como cambio sin guardar de esta sesión" +
      (PD.sucioSesion
        ? " (ya tienes otros cambios sin guardar y siguen así)"
        : "") + ".</p>" +
      camposTituloInspector(pieza) +
      (conAgregacion && medidas.length
        ? '<label>Medida<select id="modificar-medida"' +
          (medidas.length === 1 ? " disabled" : "") + ">" +
          opciones(medidas, medidaActual) + "</select></label>" +
          (medidas.length === 1
            ? '<p class="suave">Solo hay una cifra que se puede ' +
              "agregar en tu salida: no hay otra medida que elegir.</p>"
            : "")
        : "") +
      (receta.columna !== undefined && dimensiones.length &&
        rol !== "dispersion"
        ? '<label>Columna<select id="modificar-columna">' +
          opciones(dimensiones, receta.columna) + "</select></label>"
        : "") +
      (receta.columna2 !== undefined && dimensiones.length
        ? '<label>Segunda columna<select id="modificar-columna2">' +
          opciones(dimensiones, receta.columna2) + "</select></label>"
        : "") +
      (rol === "dispersion" && medidas.length > 1
        ? '<label>Medida (eje vertical)<select id="modificar-medida">' +
          opciones(medidas, medidaActual) + "</select></label>" +
          '<label>Otra cifra (eje horizontal)' +
          '<select id="modificar-columna">' +
          opciones(medidas, receta.columna) + "</select></label>"
        : "") +
      (conAgregacion
        ? '<label>Agregación<select id="modificar-agregacion">' +
          agregaciones.map(([valor, etiqueta]) =>
            '<option value="' + valor + '"' +
            (agregacionActual === valor ||
              (valor === "media" && agregacionActual === "porcentaje")
              ? " selected" : "") + ">" + etiqueta + "</option>").join("") +
          "</select></label>" +
          (esNotaOPorcentaje
            ? '<p class="suave">Es una nota o un porcentaje: no se ' +
              "suma, se promedia o se cuenta.</p>" : "") +
          '<p class="suave" id="modificar-formato-aviso" ' +
          'role="status" hidden></p>' +
          '<label>Formato<select id="modificar-formato">' +
          [["numero", "Número"], ["moneda", "Moneda €"],
           ["porcentaje", "Porcentaje %"]]
            .filter(([valor]) => valor !== "porcentaje" ||
              columnaMedida.tipo === "porcentaje" ||
              agregacionActual === "porcentaje")
            .map(([valor, etiqueta]) =>
              '<option value="' + valor + '"' +
              (formatoActual === valor ? " selected" : "") + ">" +
              etiqueta + "</option>").join("") +
          "</select></label>"
        : '<p class="suave">Esta pieza no agrega una medida: ' +
          "enseña lo que dice su procedencia.</p>") +
      (esIndicador
        ? '<label>Comparación<select id="modificar-comparacion">' +
          [["periodo_anterior", "Periodo anterior"],
           ["objetivo", "Frente a un objetivo"],
           ["ninguna", "Sin comparación"]]
            .map(([valor, etiqueta]) =>
              '<option value="' + valor + '"' +
              ((compReceta.modo || "periodo_anterior") === valor
                ? " selected" : "") + ">" + etiqueta + "</option>").join("") +
          "</select></label>" +
          '<label>Objetivo<input id="modificar-objetivo" type="number" ' +
          'step="any" value="' +
          escapar(String(compReceta.objetivo ?? "")) +
          '" placeholder="Cifra del objetivo"></label>' +
          '<p class="suave">La comparación de esta pieza manda ' +
          "sobre la comparación general del panel.</p>"
        : "");
  } else if (pieza.tipo === "texto") {
    campos = camposTituloInspector(pieza) +
      '<label>Texto<textarea id="modificar-texto" rows="4">' +
      escapar(datos.texto || "") + "</textarea></label>";
  } else if (pieza.tipo === "alerta") {
    campos = camposTituloInspector(pieza) +
      '<label>Nivel<select id="modificar-nivel">' +
      ["verde", "ambar", "rojo"].map((nivel) =>
        '<option value="' + nivel + '"' +
        (datos.nivel === nivel ? " selected" : "") + ">" + nivel + "</option>").join("") +
      '</select></label><label>Mensaje<input id="modificar-mensaje" value="' +
      escapar(datos.mensaje || "") + '"></label>' +
      '<label>Detalle<input id="modificar-detalle" value="' +
      escapar(datos.detalle || "") + '"></label>';
  } else if (pieza.tipo === "indicador") {
    const modoManual = pieza.opciones &&
      pieza.opciones.ocultar_comparacion ? "ninguna"
      : /objetivo/.test((datos.comparacion || {}).etiqueta || "")
        ? "objetivo" : "periodo_anterior";
    campos = camposTituloInspector(pieza) +
      '<label>Valor<input id="modificar-valor" type="number" step="any" value="' +
      escapar(String(datos.valor ?? 0)) + '"></label>' +
      '<label>Comparación<select id="modificar-comparacion">' +
      [["periodo_anterior", "Periodo anterior"],
       ["objetivo", "Frente a un objetivo"],
       ["ninguna", "Sin comparación"]]
        .map(([valor, etiqueta]) =>
          '<option value="' + valor + '"' +
          (modoManual === valor ? " selected" : "") + ">" +
          etiqueta + "</option>").join("") +
      "</select></label>" +
      '<label>Valor anterior u objetivo<input id="modificar-anterior" ' +
      'type="number" step="any" value="' +
      escapar(String((datos.comparacion || {}).valor_anterior ?? 0)) + '"></label>' +
      '<label>Etiqueta<input id="modificar-etiqueta" value="' +
      escapar(datos.etiqueta || "") + '"></label>' +
      '<label>Formato<select id="modificar-formato">' +
      [["numero", "Número"], ["moneda", "Moneda €"],
       ["porcentaje", "Porcentaje %"]].map(([valor, etiqueta]) =>
        '<option value="' + valor + '"' +
        (datos.formato === valor ? " selected" : "") + ">" + etiqueta +
        "</option>").join("") + "</select></label>";
  } else if (pieza.tipo === "grafico") {
    const puntos = datos.puntos || [];
    campos = camposTituloInspector(pieza) +
      '<label>Tipo de gráfico<select id="modificar-tipo-grafico">' +
      [["linea", "Línea"], ["barras", "Barras"],
       ["barras_apiladas", "Barras apiladas"], ["anillo", "Anillo"]]
        .map(([valor, etiqueta]) =>
          '<option value="' + valor + '"' +
          (datos.tipo_grafico === valor ? " selected" : "") + ">" +
          etiqueta + "</option>").join("") + "</select></label>" +
      '<p class="suave">Cifras del gráfico: cambia cada valor.</p>' +
      puntos.map((punto, indice) =>
        "<label>" + escapar(String(punto.x)) +
        '<input type="number" step="any" data-modificar-punto="' +
        indice + '" value="' + escapar(String(punto.y ?? 0)) +
        '"></label>').join("");
  } else if (pieza.tipo === "tabla") {
    const columnas = (datos.columnas || []).map((c) =>
      typeof c === "string" ? { nombre: c } : c);
    const filas = datos.filas || [];
    campos = camposTituloInspector(pieza) +
      '<p class="suave">Cifras de la tabla: cambia cada celda.</p>' +
      filas.map((fila, indiceFila) =>
        columnas.map((columna) =>
          "<label>" + escapar(columna.nombre) + " · fila " +
          (indiceFila + 1) + '<input data-modificar-celda="' +
          indiceFila + "|" + escapar(columna.nombre) + '" value="' +
          escapar(String(fila[columna.nombre] ?? "")) + '"></label>'
        ).join("")).join("");
  } else {
    campos = camposTituloInspector(pieza) +
      '<p class="suave">Esta pieza se compone moviéndola, ' +
      "redimensionándola, bloqueándola y renombrándola.</p>";
  }
  /* Lo de editar sobre el lienzo primero y a la
     vista (cambiar gráfico, tamaño, compartir, quitar); el
     resto de Modificar en una sección plegada cuyo título se
     ve sin desplazar la ventana. Un solo flotante. */
  campos = camposEdicion(pieza) +
    '<details class="edicion-seccion"><summary>Tipo de pieza, ' +
    "título, cifras y de dónde sale</summary>" + campos +
    '<div id="modificar-pieza-procedencia-seccion"></div>' +
    "</details>";
  $("modificar-pieza-campos").innerHTML = campos;
  $("modificar-pieza-campos").querySelectorAll("[data-edicion-forma]")
    .forEach((boton) => boton.addEventListener("click", () =>
      aplicarFormaEdicion(piezaId, boton.dataset.edicionForma)));
  $("modificar-pieza-campos").querySelectorAll("[data-edicion-tamano]")
    .forEach((boton) => boton.addEventListener("click", () => {
      const [ancho, alto] = boton.dataset.edicionTamano.split("x")
        .map(Number);
      aplicarTamanoEdicion(piezaId, ancho, alto);
    }));
  const botonCompartirEdicion = $("modificar-pieza-campos")
    .querySelector("[data-edicion-compartir]");
  if (botonCompartirEdicion) {
    botonCompartirEdicion.addEventListener("click", () => {
      cerrarInspector(true);
      abrirExportarPanel(piezaId);
    });
  }
  const botonQuitarEdicion = $("modificar-pieza-campos")
    .querySelector("[data-edicion-quitar]");
  if (botonQuitarEdicion) {
    botonQuitarEdicion.addEventListener("click", () => {
      const titulo = pieza.titulo;
      cerrarInspector(true);
      quitarPieza(piezaId);
      anunciar("«" + titulo + "» quitada del Dashboard, no de " +
        "tus datos. Deshacer la trae de vuelta en su sitio.");
    });
  }
  dialogo.dataset.vistaElegida = vistaActualVista(pieza) || "";
  dialogo.querySelectorAll("[data-cambiar-tipo-vista]")
    .forEach((boton) => boton.addEventListener("click", () => {
      dialogo.dataset.vistaElegida = boton.dataset.cambiarTipoVista;
      dialogo.querySelectorAll("[data-cambiar-tipo-vista]")
        .forEach((otro) => otro.setAttribute("aria-pressed",
          String(otro === boton)));
    }));
  const informeOrigen = pieza.informe_id ? informeDe(pieza) : null;
  const detalleOrigen = (informeOrigen &&
      informeOrigen.procedencia_detalle) || [];
  $("modificar-pieza-procedencia-seccion").innerHTML =
    "<h3>Origen</h3><p>" + escapar(lineaOrigen(pieza)) + "</p>" +
    detalleOrigen.map((linea) =>
      "<p>" + escapar(linea) + "</p>").join("");
  const campoTitulo = $("modificar-titulo");
  const casillaAuto = $("modificar-titulo-automatico");
  if (campoTitulo && casillaAuto) {
    campoTitulo.addEventListener("input", () => {
      if (campoTitulo.value.trim() !== pieza.titulo) {
        casillaAuto.checked = false;
      }
    });
  }
  /* Formato coherente al cambiar medida o agregación: unidades no heredan el € de importe en silencio. Se
     ajusta y se avisa; después se puede re-elegir a mano. */
  const selMedida = $("modificar-medida");
  const selAgregacion = $("modificar-agregacion");
  const selFormato = $("modificar-formato");
  const avisoFormato = $("modificar-formato-aviso");
  if (selMedida && selFormato && avisoFormato) {
    const ajustarFormato = () => {
      const opcion = selMedida.selectedOptions[0];
      if (!opcion) return;
      const coherente =
        (selAgregacion && selAgregacion.value === "conteo")
          ? "numero"
          : opcion.dataset.tipo === "porcentaje" ? "porcentaje"
          : opcion.dataset.esDinero === "true" ? "moneda" : "numero";
      if (![...selFormato.options].some((o) => o.value === coherente)) {
        const nueva = document.createElement("option");
        nueva.value = coherente;
        nueva.textContent = coherente === "porcentaje"
          ? "Porcentaje %" : coherente === "moneda" ? "Moneda €" : "Número";
        selFormato.appendChild(nueva);
      }
      if (selFormato.value !== coherente) {
        selFormato.value = coherente;
        avisoFormato.textContent = "Formato ajustado a «" +
          selFormato.selectedOptions[0].textContent + "» para «" +
          opcion.textContent.trim() + "»: no hereda el formato de " +
          "la medida anterior. Puedes cambiarlo aquí mismo.";
        avisoFormato.hidden = false;
      }
    };
    selMedida.addEventListener("change", ajustarFormato);
    if (selAgregacion) {
      selAgregacion.addEventListener("change", ajustarFormato);
    }
    selFormato.addEventListener("change", () => {
      avisoFormato.hidden = true;
    });
  }
  const botonBanco = dialogo.querySelector("[data-productor-banco]");
  if (botonBanco) botonBanco.addEventListener("click", () => {
    cerrarInspector(true);
    estado.bancoPiezaPendiente = botonBanco.dataset.productorBanco;
    mostrarEtapa("salida");
    anunciar("Estás en el banco, en la pieza que produce esta " +
      "cifra. Al cambiarla, vuelve al Dashboard y pulsa " +
      "«Actualizar desde el banco» en «Editar pieza».");
  });
  const botonActualizar = dialogo.querySelector(
    "[data-productor-actualizar]");
  if (botonActualizar) botonActualizar.addEventListener(
    "click", async () => {
      /* Aria-disabled y no
         disabled, patrón «Actualizar ahora»: deshabilitar el
         botón enfocado echaba el foco a BODY durante la espera. */
      if (botonActualizar.getAttribute("aria-disabled") ===
          "true") return;
      botonActualizar.setAttribute("aria-disabled", "true");
      botonActualizar.textContent = "Actualizando desde el banco…";
      try {
        const respuesta = await apiJson(
          "/api/proyectos/" + encodeURIComponent(estado.proyectoId) +
            "/banco/piezas/" +
            encodeURIComponent(botonActualizar.dataset.productorActualizar) +
            "/enviar-dashboard",
          "POST", {});
        cerrarInspector(true);
        anunciar(respuesta.mensaje ||
          "Tarjeta actualizada desde su pieza del banco.");
        await cargarInformes();
      } catch (error) {
        botonActualizar.removeAttribute("aria-disabled");
        botonActualizar.textContent = "Actualizar desde el banco";
        mensaje("mensaje-informes",
          "No se ha podido actualizar desde el banco: " +
          error.message, "fallo");
      }
    });
  $("modificar-pieza-titulo").textContent =
    "Editar pieza · «" + pieza.titulo + "»";
  dialogo.dataset.pieza = piezaId;
  cerrarMenus();
  cerrarProcedencia();
  cerrarDetalleInferiorVista();
  inspectorSucio = false;
  if (!dialogo.open) dialogo.show();
  dialogo.scrollTop = 0;
  const tarjeta = document.querySelector(
    '[data-pieza="' + CSS.escape(piezaId) + '"]');
  posicionarFlotante(dialogo, tarjeta);
  const primero = dialogo.querySelector(
    '[data-edicion-forma][aria-pressed="true"], [data-edicion-forma], ' +
    "#modificar-pieza-cerrar");
  if (primero) primero.focus({ preventScroll: true });
}
function aplicarTituloInspector(destino) {
  const titulo = $("modificar-titulo");
  const automatico = $("modificar-titulo-automatico");
  if (!titulo) return;
  destino.opciones = destino.opciones || {};
  const esAuto = Boolean(automatico && automatico.checked &&
    !automatico.disabled);
  if (destino.opciones.arranque) {
    destino.opciones.arranque.titulo_manual = !esAuto;
  } else {
    destino.opciones.titulo_manual = !esAuto;
  }
  if (!esAuto && titulo.value.trim()) destino.titulo = titulo.value.trim();
}
