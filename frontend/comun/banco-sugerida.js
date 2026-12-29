"use strict";
/* Sugerida y porque, en llano: por tarea («que canal vende mas»)
   manda la pregunta guiada que encaja; por nombre («media»)
   manda la pieza. Nada se anade solo: la persona elige. */
function expandirBusquedaBanco(texto) {
  /* Palabras de la persona -> palabras de las preguntas guiadas:
     «que canal vende mas» es total/media por grupo. */
  const sinonimos = {
    canal: "grupo", canales: "grupo", sede: "grupo", tienda: "grupo",
    vende: "total media grupo", ventas: "total media grupo",
    vender: "total media grupo", mas: "mayores total",
    mayor: "mayores", relacion: "relacionan cantidades",
    diferencia: "difieren grupos", difieren: "difieren grupos",
    raro: "raros atipicos", raros: "raros atipicos",
    rarisimo: "raros atipicos", rarisimos: "raros atipicos",
    rarisima: "raros atipicos", rarisimas: "raros atipicos",
    anomalo: "raros atipicos", anomalos: "raros atipicos",
    tiempo: "evoluciona tendencia", futuro: "viene prevision",
    panel: "dashboard", tablero: "dashboard", web: "grupo",
    pinta: "grafico", pintar: "grafico", barras: "grafico barras",
    comprador: "clientes", compradores: "clientes",
    importe: "columna", importes: "columna",
    suma: "total", sumando: "total", vendido: "total",
    vendida: "total", vendi: "total",
    desorbitado: "raros atipicos", desorbitados: "raros atipicos",
    desmesurado: "raros atipicos", desmesurados: "raros atipicos",
    exagerado: "raros atipicos", exagerados: "raros atipicos",
    concentran: "dispersion", concentra: "dispersion",
    varian: "dispersion", repita: "probable", repite: "probable",
    desaparece: "probable", otono: "viene evoluciona",
    verano: "viene evoluciona", invierno: "viene evoluciona",
    primavera: "viene evoluciona",
    componentes: "dimensiones", componente: "dimensiones",
    pca: "dimensiones", cruzada: "categorias dependen",
    cruzado: "categorias dependen",
    asociacion: "dependen categorias",
    asociados: "dependen categorias",
    asociadas: "dependen categorias",
    digitos: "cifras inventadas", digito: "cifras inventadas",
    manipulados: "inventadas", manipuladas: "inventadas",
    maquilladas: "inventadas", maquillados: "inventadas",
    peso: "parte",
    arbol: "reglas clasificar", reglas: "reglas clasificar",
    conteos: "conteos tasas", conteo: "conteos tasas",
    poisson: "conteos tasas", llamadas: "conteos",
    mediacion: "efecto traves", traves: "efecto traves",
    red: "red relaciones", contactos: "red relaciones",
    mapa: "mapa zona", provincia: "zona",
    moderacion: "relacion depende",
    puntuacion: "acierto corte", roc: "acierto corte",
    jueces: "acuerdo mediciones", acuerdo: "acuerdo",
    concuerdan: "concuerdan metodos",
    metodos: "concuerdan metodos",
    intervalo: "intervalo proporcion",
    rango: "intervalo proporcion",
    paciente: "grupos dentro centros",
    alumno: "grupos dentro centros",
    clase: "grupos dentro centros",
    centro: "grupos dentro centros",
  };
  const palabras = sinAcentos(texto || "").match(/[a-z0-9]+/g) || [];
  return palabras.flatMap((palabra) =>
    [palabra, ...(sinonimos[palabra] || "").split(" ").filter(Boolean)]);
}
/* Sugerida coherente o fuera: se deriva del destino
   resuelto para esta misma consulta. Pregunta guiada solo si uno
   de sus destinos es la misma pieza y el mismo banco; nombre
   suelto solo si es la pieza del destino; sin destino, solo
   pieza por nombre o «Nada encaja», nunca una pregunta elegida
   por palabras sueltas que contradiga al destino. Mientras el
   destino no llega, no se ensena sugerida. */
let destinoIntencionBanco = null;
let ultimoCatalogoBancoFiltrado = [];
function destinoBancoPara(texto) {
  return destinoIntencionBanco &&
      destinoIntencionBanco.consulta === (texto || "").trim()
    ? destinoIntencionBanco.destino : undefined;
}
/* Solape de raices entre lo preguntado (con sinonimos de
   negocio) y la pregunta guiada: compartir pieza no basta si la
   pregunta habla de otra cosa («que cambio entre dos meses» no
   sugiere cruzar clientes con pedidos). Una raiz estructural
   suelta tampoco basta: «mas» no sugiere el ranking N al ordenar
   por fecha, ni «cada»+«grupo» la parte del total a una cifra
   central. Las estructurales cuentan en racimo o promovidas por
   su senal literal, y el concepto fuerte de la pregunta (parte
   del total, N mayores) exige su senal en lo preguntado. */
function solapePreguntaConsulta(pregunta, texto) {
  const vacias = new Set(["que", "como", "cual", "cuales", "para",
    "entre", "sobre", "desde", "hasta", "quiero", "hace", "hacen",
    "tiene", "tienen", "esta", "este", "esto", "otro", "otra",
    "otros", "otras", "unos", "unas", "con", "por", "los", "las",
    "del", "una", "uno"]);
  const palabras = sinAcentos(texto || "").match(/[a-z0-9]+/g) || [];
  const dePregunta = sinAcentos(pregunta.pregunta + " " +
    (pregunta.detalle || "") + " " + pregunta.familia)
    .match(/[a-z0-9]+/g) || [];
  const raizEn = (raices, lista) => lista.some((palabra) =>
    raices.some((raiz) => palabra === raiz ||
      (raiz.length >= 4 && palabra.startsWith(raiz))));
  const senalAtipico = raizEn(["rar", "atipic", "disparat",
    "desorbit", "desmesur", "exager", "anomal"], palabras) ||
    (raizEn(["sale", "salen", "fuera"], palabras) &&
      palabras.includes("normal"));
  /* La pregunta de valores raros solo habla si lo preguntado
     trae atipicos: «valor del medio» no sugiere raros por
     compartir «valor/valores». */
  if ((dePregunta.includes("atipicos") ||
        dePregunta.includes("raros")) && !senalAtipico) return 0;
  /* Puertas de concepto: la pregunta habla de parte del total
     solo si lo preguntado trae parte, porcentaje o de cada cien;
     de N mayores solo si trae numero, superlativo de ranking o
     «mas/menos» con medida y sin polos de fecha o edad. */
  if (dePregunta.includes("parte") && dePregunta.includes("total") &&
      !raizEn(["parte", "porcent", "proporc", "fracc", "cien",
        "ciento", "100", "peso"], palabras)) return 0;
  const polosFecha = raizEn(["reciente", "antigu", "viejo",
    "vieja", "nuevo", "nueva"], palabras);
  const senalRanking = palabras.some((palabra) =>
      /^\d+$/.test(palabra) || ["dos", "tres", "cuatro", "cinco",
        "seis", "siete", "ocho", "nueve", "diez", "once", "doce",
        "quince", "veinte", "cincuenta", "cien", "mayor", "menor",
        "mejor", "peor", "primeros", "principales"].includes(palabra)) ||
    ((palabras.includes("mas") || palabras.includes("menos")) &&
      !polosFecha);
  if ((dePregunta.includes("mayores") ||
        dePregunta.includes("menores")) && !senalRanking) return 0;
  /* La pregunta generica de columna no habla de lo concreto:
     atipicos que se salen de lo normal o la cifra del centro
     piden su pregunta o ninguna, nunca «¿Como es esta
     columna?». Si lo preguntado es generico (resumir, como es,
     dispersion), la generica si habla de eso. */
  const preguntaGenericaColumna =
    dePregunta.includes("columna") &&
    dePregunta.includes("dispersion");
  const senalCentral = raizEn(["centro", "medio", "mediana",
    "central", "tipic"], palabras);
  const senalGenerica = raizEn(["resum", "dispersion",
    "cuartil"], palabras) ||
    (palabras.includes("como") && palabras.includes("es"));
  if (preguntaGenericaColumna && !senalGenerica &&
      (senalAtipico || senalCentral)) return 0;
  const estructurales = new Set(["cada", "grupo", "grupos",
    "total", "parte", "media", "sede", "canal", "tienda", "web",
    "segun", "mas", "mayores", "menores"]);
  /* Promocion por senal literal: la media pedida con su nombre,
     la parte pedida, el total pedido y el ranking pedido cuentan
     como contenido; el sinonimo generico, no. */
  const promovidas = new Set();
  if (raizEn(["media", "medio", "mediana", "central"], palabras))
    promovidas.add("media");
  if (raizEn(["parte", "porcent", "proporc", "fracc", "cien",
      "ciento", "100", "peso"], palabras)) { promovidas.add("parte");
    promovidas.add("total"); }
  if (raizEn(["total", "suma", "sumando"], palabras))
    promovidas.add("total");
  if (senalRanking) { promovidas.add("mayores");
    promovidas.add("menores"); }
  const deConsulta = [...new Set(expandirBusquedaBanco(texto))]
    .filter((palabra) => palabra.length >= 3 && !vacias.has(palabra));
  const aciertos = deConsulta.filter((palabra) =>
    dePregunta.some((otra) => palabra === otra ||
      (palabra.length >= 4 && otra.length >= 4 &&
        palabra.slice(0, 4) === otra.slice(0, 4))));
  const fuertes = aciertos.filter((palabra) =>
    !estructurales.has(palabra) || promovidas.has(palabra)).length;
  const enRacimo = aciertos.length - fuertes >= 2 ? 1 : 0;
  return fuertes + enRacimo;
}
/* Lo negado no se nombra: el sintagma tras «no quiero»,
   «nada de», «sin» o «no solo» hasta el contraste
   («quiero», «sino»...) es lo que la persona no quiere.
   Una pregunta guiada cuya redaccion, detalle o familia
   nombra ese concepto, o su sinonimo de medida, no se
   sugiere ni se muestra como que encaja. */
function palabrasNegadasConsulta(texto) {
  const palabras = sinAcentos(texto || "")
    .match(/[a-z0-9]+/g) || [];
  const contraste = new Set(["quiero", "busco", "prefiero",
    "necesito", "sino", "pero", "dejame", "dime",
    "ensename", "muestra"]);
  const vacias = new Set(["quiero", "solo", "sola",
    "solamente", "una", "uno", "unas", "unos", "los",
    "las", "del", "por", "con", "sin", "para", "que",
    "ver", "hacer", "quieres", "nada", "de", "la", "el",
    "en", "a", "y", "o", "se", "me", "mi", "su", "sus",
    "cada", "otro", "otra", "otros", "otras"]);
  const negadas = new Set();
  for (let i = 0; i < palabras.length; i++) {
    const marca = palabras[i];
    if (!["no", "sin", "ni", "nunca", "tampoco",
          "jamas"].includes(marca) &&
        !(marca === "nada" && palabras[i + 1] === "de"))
      continue;
    let desde = i + 1;
    if (marca === "nada") desde = i + 2;
    if (marca === "no" &&
        ["solo", "sola", "solamente"]
          .includes(palabras[desde])) desde++;
    for (let j = desde;
         j < Math.min(palabras.length, desde + 12); j++) {
      if (j > desde && contraste.has(palabras[j])) break;
      if (palabras[j].length >= 4 &&
          !vacias.has(palabras[j]))
        negadas.add(palabras[j]);
    }
  }
  return negadas;
}
function textoNombraLoNegado(textoVisible, texto) {
  const negadas = palabrasNegadasConsulta(texto);
  if (!negadas.size) return false;
  const sinonimos = [
    ["total", "suma", "sumar", "sumando"],
    ["media", "medio", "mediana", "promedio"],
    ["grafico", "barras", "presentar", "presentacion"],
    ["prever", "prevision", "pronostico", "predecir"],
    ["segmentar", "segmentos", "segmento"],
    ["agrupar", "agrupa", "agruparlos"],
    ["repetidos", "repetidas", "duplicados"],
    ["mueven", "mueve", "juntas", "juntos", "mano",
     "relacionan", "relacion"],
  ];
  const buscadas = new Set(negadas);
  for (const grupo of sinonimos)
    if (grupo.some((palabra) => negadas.has(palabra)))
      grupo.forEach((palabra) => buscadas.add(palabra));
  const dePregunta = sinAcentos(textoVisible)
    .match(/[a-z0-9]+/g) || [];
  return dePregunta.some((palabra) =>
    [...buscadas].some((negada) =>
      palabra === negada ||
      (negada.length >= 5 && palabra.length >= 5 &&
        palabra.slice(0, 5) === negada.slice(0, 5))));
}
function preguntaNombraLoNegado(pregunta, texto) {
  return textoNombraLoNegado(
    pregunta.pregunta + " " + (pregunta.detalle || "") +
    " " + pregunta.familia, texto);
}
function preguntaCoherenteConDestino(destino, texto) {
  if (!destino || !catalogoBuscador) return null;
  const candidatas = catalogoBuscador.preguntas_guiadas
    .filter((q) => (q.destinos || []).some((d) =>
      d.pieza_id === destino.pieza_id && d.banco === destino.banco) &&
      !preguntaNombraLoNegado(q, texto))
    .map((q) => ({ q, solape: solapePreguntaConsulta(q, texto) }))
    .filter((candidata) => candidata.solape >= 1)
    .sort((a, b) => b.solape - a.solape);
  return candidatas.length ? candidatas[0].q : null;
}
function pintarSugeridaBanco(banco, catalogoFiltrado) {
  const caja = $("banco-sugerida");
  if (!caja) return;
  const buscado = ($("banco-buscador-piezas").value || "").trim();
  if (!buscado) { caja.hidden = true; caja.textContent = ""; return; }
  const destino = destinoBancoPara(buscado);
  if (destino === undefined || (destino && destino.duda)) {
    /* Ante varias posibles mandan las tarjetas: ninguna
       sugerida empuja a una de ellas. */
    caja.hidden = true; caja.textContent = ""; return;
  }
  const palabras = sinAcentos(buscado).match(/[a-z0-9]+/g) || [];
  const pieza = (catalogoFiltrado || [])[0] || null;
  if (destino) {
    if (palabras.length === 1 && pieza &&
        pieza.id === destino.pieza_id) {
      caja.hidden = false;
      caja.textContent = "Sugerida: " + pieza.titulo +
        ", porque coincide con el nombre que buscas (" +
        pieza.descripcion + "). Nada se añade solo: pulsa la pieza " +
        "para añadirla a la mesa.";
      return;
    }
    const pregunta = preguntaCoherenteConDestino(destino, buscado);
    if (!pregunta) {
      caja.hidden = true; caja.textContent = ""; return;
    }
    caja.hidden = false;
    caja.textContent = "Sugerida: «" + pregunta.pregunta +
      "», porque preguntas por eso y esa pregunta guiada " +
      "es la que encaja. Nada se añade solo: elígela tú abajo.";
    return;
  }
  caja.hidden = false;
  if (pieza) {
    caja.textContent = "Sugerida: " + pieza.titulo +
      ", porque coincide con el nombre que buscas (" +
      pieza.descripcion + "). Nada se añade solo: pulsa la pieza " +
      "para añadirla a la mesa.";
  } else {
    caja.textContent = "Nada encaja con lo que buscas. Prueba " +
      "con otra palabra, por ejemplo «media» o «qué canal vende más».";
  }
}
/* Destino de intención: la tarea contada en llano aterriza
   en su pieza y su banco, según la tabla de traslado. Si es de
   Trabajo lo dice y lleva allí sin añadir nada aquí; si es del banco
   R, pulsar añade la pieza; la calculadora va en Trabajo. Nada se añade solo. */
let tokenIntencionBanco = 0;
/* Vaciar el buscador retira todo lo de la consulta anterior:
   destino, sugerida y preguntas que encajan, ocultos y sin
   texto. Vale se vacie tecleando, con Escape, con el boton de
   limpiar del campo o pulsando una familia. */
function limpiarDestinoIntencionBanco() {
  tokenIntencionBanco++;
  destinoIntencionBanco = null;
  const caja = $("banco-destino-intencion");
  if (caja) { caja.hidden = true; caja.innerHTML = ""; }
  const sugerida = $("banco-sugerida");
  if (sugerida) { sugerida.hidden = true; sugerida.textContent = ""; }
  const zona = $("banco-resultados-preguntas");
  if (zona) zona.hidden = true;
  const encajan = $("banco-preguntas-encajan");
  if (encajan) encajan.innerHTML = "";
}
async function buscarDestinoIntencionBanco() {
  const consulta = ($("banco-buscador-piezas").value || "").trim();
  const caja = $("banco-destino-intencion");
  const token = ++tokenIntencionBanco;
  if (!consulta || !caja) {
    limpiarDestinoIntencionBanco();
    return;
  }
  try {
    const destinos = await api(
      "/api/intencion?texto=" + encodeURIComponent(consulta));
    if (token !== tokenIntencionBanco) return;
    const destino = (destinos || [])[0] || null;
    destinoIntencionBanco = {
      consulta, destino, destinos: destinos || [] };
    /* Un solo aterrizaje: la sugerida se deriva de este destino
       y las preguntas que encajan se filtran igual. */
    pintarSugeridaBanco(estado.banco, ultimoCatalogoBancoFiltrado);
    pintarPreguntasGuiadas();
    if (!destino) { caja.hidden = true; caja.innerHTML = ""; return; }
    caja.hidden = false;
    if ((destinos || []).length > 1) {
      /* Varias posibles: las tarjetas, como en Trabajo.
         Tocar la del banco R anade la pieza a la mesa;
         tocar la de Trabajo lleva a su banco. */
      caja.innerHTML =
        htmlTarjetasIntencion(destinos, "data-tarjeta-duda-banco");
      caja.querySelectorAll("[data-tarjeta-duda-banco]")
        .forEach((tarjeta) =>
          tarjeta.addEventListener("click", () => {
            const elegido =
              destinos[Number(tarjeta.dataset.tarjetaDudaBanco)];
            if (!elegido) return;
            if (elegido.banco === "r") {
              anadirPiezaBanco(elegido.pieza_id);
              if (estado.bancoEnfoque) recogerPaletaBanco(true);
            } else {
              /* Como desde Trabajo a R: la frase viaja
                 al buscador de Trabajo y se re-pregunta
                 alli, no se queda la anterior. */
              mostrarEtapa("trabajo");
              const buscador = $("buscador-acciones");
              if (buscador) {
                buscador.value = consulta;
                pintarResultadosPasos(consulta);
              }
            }
          }));
    } else if (destino.banco === "r") {
      caja.innerHTML = "Eso se hace aquí, en el banco R, con «" +
        escapar(destino.titulo) + "»" +
        (destino.familia ? " (" + escapar(destino.familia) + ")" : "") +
        ". " +
        (destino.porque ? escapar(destino.porque) + " " : "") +
        '<button type="button" class="boton secundario" ' +
        'id="banco-destino-anadir">Añadir «' + escapar(destino.titulo) +
        "» a la mesa</button>";
      $("banco-destino-anadir").addEventListener("click", () => {
        anadirPiezaBanco(destino.pieza_id);
        if (estado.bancoEnfoque) recogerPaletaBanco(true);
      });
    } else if (destino.banco === "trabajo") {
      caja.innerHTML = "Eso se hace en Trabajo con «" +
        escapar(destino.titulo) + "». " +
        (destino.porque ? escapar(destino.porque) + " " : "") +
        '<button type="button" class="boton secundario" ' +
        'id="banco-destino-trabajo">Ir a «3 · Trabajo»</button>';
      $("banco-destino-trabajo").addEventListener("click", () => {
        mostrarEtapa("trabajo");
        const buscador = $("buscador-acciones");
        if (buscador) {
          buscador.value = consulta;
          pintarResultadosPasos(consulta);
        }
      });
    } else {
      caja.innerHTML = "«" + escapar(destino.titulo) + "»: " +
        escapar(destino.porque || "");
    }
  } catch (error) {
    if (token !== tokenIntencionBanco) return;
    destinoIntencionBanco = { consulta, destino: null };
    pintarSugeridaBanco(estado.banco, ultimoCatalogoBancoFiltrado);
    pintarPreguntasGuiadas();
    caja.hidden = true;
  }
}
/* Gris total sin R: envoltura inerte de verdad (sin clic, sin
   arrastre, sin teclado ni Tab hasta dentro), Ejecutar tambien
   gris e inerte, y ningun editor ni menu del banco sobrevive.
   Fuera del gris y en color: pestanas, Exportar, Ver datos, la
   explicacion y «Instalar R». */
function bancoBloqueadoSinR() {
  return Boolean(estado.bancoSinR || estado.bancoComprobandoR);
}
/* Deshabilitado de verdad, no solo gris: todo control de la
   envoltura queda disabled mientras falte R (o se compruebe), y
   al volver R solo se rehabilita lo que el gris deshabilito
   (marca propia), nunca lo deshabilitado por otra razon. Los
   repintados crean controles nuevos por innerHTML: el observador
   de abajo reaplica el gris a cada control recien nacido. */
function aplicarControlesGrisBanco() {
  const envoltura = $("banco-gris-envoltura");
  if (!envoltura) return;
  const bloqueado = bancoBloqueadoSinR();
  envoltura.querySelectorAll("button, input, select, textarea")
    .forEach((control) => {
      if (bloqueado) {
        if (!control.disabled) {
          control.disabled = true;
          control.dataset.grisSinR = "1";
        }
      } else if (control.dataset.grisSinR) {
        control.disabled = false;
        delete control.dataset.grisSinR;
      }
    });
  envoltura.querySelectorAll("[draggable]").forEach((elemento) => {
    if (bloqueado) {
      elemento.setAttribute("draggable", "false");
      elemento.dataset.grisSinRArrastre = "1";
    } else if (elemento.dataset.grisSinRArrastre) {
      elemento.setAttribute("draggable", "true");
      delete elemento.dataset.grisSinRArrastre;
    }
  });
  envoltura.querySelectorAll("[data-banco-pieza]").forEach((tarjeta) => {
    if (bloqueado) {
      tarjeta.setAttribute("tabindex", "-1");
      tarjeta.setAttribute("aria-disabled", "true");
    } else {
      tarjeta.setAttribute("tabindex", "0");
      tarjeta.removeAttribute("aria-disabled");
    }
  });
}
let observadorGrisBanco = null;
function vigilarControlesGrisBanco() {
  const envoltura = $("banco-gris-envoltura");
  if (!envoltura || observadorGrisBanco) return;
  observadorGrisBanco = new MutationObserver(() =>
    aplicarControlesGrisBanco());
  observadorGrisBanco.observe(envoltura,
    { childList: true, subtree: true });
}
function aplicarGrisBanco(sinR, comprobando) {
  /* Comprobando R tampoco parece listo ni se toca: gris e inerte
     con su texto, sin afirmar que falte. */
  const bloqueado = Boolean(sinR || comprobando);
  estado.bancoSinR = Boolean(sinR);
  estado.bancoComprobandoR = Boolean(comprobando);
  const seccion = $("seccion-banco");
  if (seccion) seccion.classList.toggle("sin-r-fondo", bloqueado);
  const envoltura = $("banco-gris-envoltura");
  if (envoltura) {
    envoltura.classList.toggle("sin-r-gris", bloqueado);
    if (bloqueado) envoltura.setAttribute("inert", "");
    else envoltura.removeAttribute("inert");
    envoltura.setAttribute("aria-hidden", String(bloqueado));
  }
  const ejecutar = $("banco-ejecutar-todo");
  if (ejecutar) {
    ejecutar.disabled = bloqueado;
    ejecutar.classList.toggle("sin-r-gris", bloqueado);
    ejecutar.style.filter = bloqueado ? "grayscale(1)" : "";
    ejecutar.title = sinR
      ? "Sin R el banco queda en gris y no deja hacer nada"
      : comprobando
        ? "Comprobando si R está: el banco espera a saberlo"
        : "Recalcula todas las piezas del banco con los datos de ahora y deja en el Dashboard lo conectado a la pieza Salida";
  }
  vigilarControlesGrisBanco();
  aplicarControlesGrisBanco();
  /* La ecuación en llano de una regresión guardada se lee fuera
     del gris sin R; con R vuelve a su previa del editor. */
  if (typeof pintarEcuacionesSinR === "function") pintarEcuacionesSinR();
  if (!bloqueado) return;
  for (const id of ["dialogo-codigo-pieza-banco",
      "dialogo-ayuda-pieza-banco", "dialogo-pieza-banco"]) {
    const dialogo = $(id);
    if (dialogo && dialogo.open) dialogo.close();
  }
  document.querySelectorAll(".menu-contextual").forEach((menu) =>
    menu.remove());
  estado.bancoConectandoDesde = null;
  estado.bancoConectandoLista = null;
  if (envoltura && envoltura.contains(document.activeElement)) {
    const instalar = $("banco-instalar-r");
    if (instalar && !$("descubrimiento-r").hidden) instalar.focus();
    else if (document.activeElement) document.activeElement.blur();
  }
}
$("banco-instalar-r").addEventListener("click", () => {
  /* Lleva a Ayuda y aterriza en la tarjeta R: no instala ni
     descarga nada solo. Volver no pierde pestana ni tabla. */
  mostrarEtapa("herramientas");
  abrirDependencias(true);
  marcarCapitulo("salida-r");
  const aterrizar = () => {
    const tarjeta = $("tarjeta-r-ayuda");
    /* scroll-margin-top de la tarjeta deja el titulo bajo la
       cabecera fija; el foco va al titulo sin mover la vista.
       Se repite tras cargar el estado R, que cambia el alto de
       la tarjeta y puede desplazar el aterrizaje. */
    if (tarjeta) window.scrollTo({ behavior: "instant",
      top: Math.max(0, tarjeta.getBoundingClientRect().top +
        window.scrollY - 152) });
    const titulo = $("titulo-tarjeta-r");
    if (titulo) titulo.focus({ preventScroll: true });
  };
  requestAnimationFrame(aterrizar);
  setTimeout(aterrizar, 400);
});
function pintarBanco() {
  if (!($("banco-buscador-piezas").value || "").trim())
    limpiarDestinoIntencionBanco();
  const banco = estado.banco || { piezas: [], cables: [], salidas: [], catalogo: [] };
  $("banco-sin-salidas").hidden = !banco.sin_salidas;
  $("banco-zona").hidden = Boolean(banco.sin_salidas);
  /* Las familias se pintan siempre, tambien sin salidas y
     tras recargar: el catalogo llega igual y los chips no
     esperan a que se teclee una busqueda. */
  pintarGruposBanco(banco);
  if (banco.sin_salidas) {
    ultimoCatalogoBancoFiltrado = [];
    pintarSugeridaBanco(banco, []);
    return;
  }
  const buscadoBanco = sinAcentos(
    ($("banco-buscador-piezas").value || "")).trim();
  /* Palabra completa, como buscar_piezas_banco del servidor: cada
     palabra buscada tiene que ser una palabra entera del título, la
     descripción, la familia o las palabras clave. Así «roc»
     encuentra «Curva ROC y AUC» y no «Control de proceso», y
     «area» el gráfico de área y no «pareadas». */
  const palabrasPiezaBanco = (texto) =>
    sinAcentos(texto || "").match(/[a-z0-9]+/g) || [];
  const buscadasBanco = palabrasPiezaBanco(buscadoBanco);
  const catalogoBanco = (banco.catalogo || []).filter((pieza) => {
    if (buscadoBanco && !buscadasBanco.length) return false;
    if (buscadasBanco.length) {
      const bolsa = new Set(palabrasPiezaBanco(
        pieza.titulo + " " + pieza.descripcion + " " +
        (pieza.familia || "") + " " + (pieza.palabras_clave || "")));
      return buscadasBanco.every((palabra) => bolsa.has(palabra));
    }
    return !estado.bancoFamiliaPaleta ||
      pieza.familia === estado.bancoFamiliaPaleta;
  });
  if (buscadasBanco.length) {
    /* El título exacto primero al buscar piezas del banco. */
    const tituloExacto = (pieza) => {
      const titulo = palabrasPiezaBanco(pieza.titulo);
      if (titulo.join(" ") === buscadasBanco.join(" ")) return 0;
      if (buscadasBanco.every((palabra, indice) =>
          titulo[indice] === palabra)) return 1;
      return 2;
    };
    catalogoBanco.sort((a, b) => tituloExacto(a) - tituloExacto(b));
  }
  let familiaActual = "";
  $("banco-paleta-piezas").innerHTML = (catalogoBanco.length ? "" :
    '<p class="suave">Ninguna pieza con ese nombre: mira la ' +
    'sugerida y las preguntas que encajan arriba, o prueba con otra ' +
    'palabra, por ejemplo «media» o «qué canal vende más».</p>') +
    catalogoBanco.map((pieza) => {
    const encabezado = !buscadoBanco && pieza.familia && pieza.familia !== familiaActual
      ? '<h4 class="banco-familia">' + escapar(pieza.familia) + "</h4>" : "";
    familiaActual = pieza.familia || familiaActual;
    if (pieza.id === "elegir_tabla") {
      /* La tabla entra por su pieza: pulsar «Elegir tabla»
         despliega aquí mismo qué salida de Trabajo entra, sin
         bloque fijo en la cabecera y sin poner ninguna en
         silencio. */
      const yaEntran = new Set(entradasBanco().map(
        (entrada) => entrada.parametros && entrada.parametros.salida_id));
      const salidas = salidasDelBanco();
      const filasSalidas = salidas.length ? salidas.map((salida) => {
        const yaEsta = yaEntran.has(salida.id);
        const columnas = (salida.esquema || []).length;
        const sinActualizar =
          (salida.estado_datos || {}).codigo !== "actual";
        return '<div class="banco-salida-entra"><span><strong>' +
          escapar(salida.nombre) + "</strong><small>" +
          plural(salida.num_filas || 0, "fila", "filas") +
          (columnas ? " · " + plural(columnas, "columna", "columnas") : "") +
          " · " + escapar(estadoCortoSalida(salida)) + "</small>" +
          (sinActualizar && !yaEsta
            ? "<small>Se puede añadir diciendo su estado; no se " +
              "inventa su resultado.</small>" : "") +
          (yaEsta ? "<small>Ya está en el lienzo.</small>" : "") +
          '</span><button type="button" class="boton' +
          (yaEsta ? " secundario" : "") + '" data-banco-anadir-tabla="' +
          escapar(salida.id) + '"' + (yaEsta ? " disabled" : "") + ">" +
          (yaEsta ? "Ya está en el lienzo" : "Añadir pieza") +
          "</button></div>";
      }).join("")
        : '<p class="suave">Todavía no hay salidas: conecta una pieza ' +
          "<strong>Salida</strong> en «3 · Trabajo», ejecútala y vuelve " +
          "aquí a elegir su tabla.</p>";
      return encabezado +
      '<div class="banco-pieza-fila">' +
      '<button type="button" class="banco-pieza-paleta" ' +
      'data-banco-elegir-tabla aria-expanded="' +
      String(Boolean(estado.bancoSalidasEntranAbiertas)) +
      '" aria-label="Elegir tabla: elige la salida de Trabajo que entra" ' +
      'title="Pulsa y elige la salida de Trabajo que entra como pieza">' +
      bandaYDiscoPiezaBanco(pieza) +
      '<span class="banco-pieza-texto"><strong>' + escapar(pieza.titulo) +
      "</strong><span>" + escapar(pieza.descripcion) + "</span>" +
      '</span></button>' +
      '<button type="button" class="boton secundario banco-info-pieza" ' +
      'data-banco-info-pieza="' + escapar(pieza.id) + '" ' +
      'aria-label="Ayuda: qué hace «' + escapar(pieza.titulo) + '»">ⓘ</button></div>' +
      '<div class="banco-salidas-entran" data-salidas-entran' +
      (estado.bancoSalidasEntranAbiertas ? "" : " hidden") + ">" +
      "<p><strong>¿Qué salida entra?</strong></p>" + filasSalidas + "</div>";
    }
    return encabezado +
    '<div class="banco-pieza-fila">' +
    '<button type="button" class="banco-pieza-paleta" draggable="true" ' +
    'data-banco-anadir="' + escapar(pieza.id) + '" aria-label="Añadir la pieza «' +
    escapar(pieza.titulo) + '» a la mesa" title="Pulsa para añadirla a la mesa, o arrástrala hasta donde quieras">' +
    bandaYDiscoPiezaBanco(pieza) +
    '<span class="banco-pieza-texto"><strong>' + escapar(pieza.titulo) +
    "</strong><span>" + escapar(pieza.descripcion) + "</span>" +
    (pieza.avanzado
      ? '<span class="banco-en-dashboard">Paso avanzado</span>' : "") +
    (pieza.estado_cobertura === "no_disponible_hasta_fijar"
      ? '<span class="banco-cobertura">No disponible hasta fijar ' +
        escapar(pieza.paquete || "el paquete") + ' (binario CRAN con versión y huella)</span>'
      : pieza.estado_cobertura === "comodin_declarado"
        ? '<span class="banco-cobertura">Comodín declarado: caso muy específico, por «Mi código R»</span>'
        : pieza.paquete ? '<span class="banco-cobertura">R: ' + escapar(pieza.paquete) + "</span>" : "") +
    '</span></button>' +
    '<button type="button" class="boton secundario banco-info-pieza" ' +
    'data-banco-info-pieza="' + escapar(pieza.id) + '" ' +
    'aria-label="Ayuda: qué hace «' + escapar(pieza.titulo) + '»">ⓘ</button></div>';
  }).join("");
  $("banco-paleta-piezas").querySelectorAll("[data-banco-elegir-tabla]")
    .forEach((boton) => boton.addEventListener("click", () => {
      estado.bancoSalidasEntranAbiertas =
        !estado.bancoSalidasEntranAbiertas;
      pintarBanco();
      const destino = estado.bancoSalidasEntranAbiertas
        ? $("banco-paleta-piezas").querySelector(
            "[data-banco-anadir-tabla]:not(:disabled)") ||
          $("banco-paleta-piezas").querySelector("[data-banco-elegir-tabla]")
        : $("banco-paleta-piezas").querySelector("[data-banco-elegir-tabla]");
      if (destino) destino.focus();
    }));
  $("banco-paleta-piezas").querySelectorAll("[data-banco-anadir-tabla]")
    .forEach((boton) => boton.addEventListener("click", () => {
      anadirTablaBanco(boton.dataset.bancoAnadirTabla);
    }));
  $("banco-paleta-piezas").querySelectorAll("[data-banco-anadir]").forEach((boton) => {
    boton.addEventListener("click", () => {
      anadirPiezaBanco(boton.dataset.bancoAnadir);
      if (estado.bancoEnfoque) recogerPaletaBanco(true);
    });
    boton.addEventListener("dragstart", (evento) => {
      evento.dataTransfer.setData("text/plain", "banco:" + boton.dataset.bancoAnadir);
      evento.dataTransfer.effectAllowed = "copy";
    });
  });
  /* i de cada nodo: llano primero, lo tecnico despues. */
  $("banco-paleta-piezas").querySelectorAll("[data-banco-info-pieza]")
    .forEach((boton) => boton.addEventListener("click", (evento) => {
      evento.stopPropagation();
      const pieza = bancoCatalogo(boton.dataset.bancoInfoPieza);
      abrirAyudaTexto(pieza.titulo || "Pieza del banco",
        pieza.descripcion || "", "", boton);
      const info = $("dialogo-ayuda-info");
      const recibe = (pieza.entradas || []).map((e) => e.tipo)
        .filter(Boolean).join(" y ");
      const produce = (pieza.salidas || []).map((e) => e.tipo)
        .filter(Boolean).join(" y ");
      info.innerHTML =
        "<div><h3>Qué hace</h3><p>" + escapar(pieza.descripcion || "") +
        ". Familia: " + escapar(pieza.familia || "del banco") +
        (recibe ? ". Recibe: " + escapar(recibe) + "." : "") +
        (produce ? " Produce: " + escapar(produce) + "." : "") +
        (pieza.id === "elegir_tabla"
          ? " Pulsa la pieza y elige la salida de Trabajo que entra: " +
            "queda en el lienzo como pieza, lista para conectarla."
          : " Pulsa la pieza para añadirla pegada a la última sin tapar " +
            "ninguna vecina, o arrástrala hasta donde quieras de la mesa.") +
        "</p></div><div><h3>En técnico</h3><p>" + escapar(pieza.paquete
          ? "Usa el paquete de R «" + pieza.paquete +
            "» en su versión fijada."
          : "Se calcula con el motor del banco y su código R se puede ver" +
            (pieza.codigo_r_editable ? " y tocar." : ".")) +
        " Sin R el banco entero queda en gris y no deja hacer nada " +
        "dentro; tus salidas se siguen exportando y el Dashboard " +
        "sigue perfecto.</p></div>";
      info.hidden = false;
    }));
  $("banco-componentes-zona").hidden = Boolean(
    buscadoBanco || estado.bancoFamiliaPaleta);
  const componentes = banco.componentes || [];
  $("banco-paleta-componentes").innerHTML = componentes.length
    ? componentes.map((componente) =>
      '<div class="banco-componente"><button type="button" class="banco-pieza-paleta" ' +
      'data-banco-componente="' + escapar(componente.id) + '" title="Insertar una copia de tu conjunto de pasos en el lienzo">' +
      "<strong>" + escapar(componente.nombre) + "</strong><span>" +
      plural(componente.num_piezas || 0, "pieza", "piezas") + "</span></button>" +
      '<button type="button" class="boton secundario" data-banco-borrar-componente="' +
      escapar(componente.id) + '" aria-label="Quitar tu conjunto de pasos ' +
      escapar(componente.nombre) + ' de la paleta">Quitar</button></div>').join("")
    : '<p class="suave">Todavía ninguno. Guarda un trozo con nombre y ' +
      "aparecerá aquí para reutilizarlo.</p>";
  $("banco-paleta-componentes").querySelectorAll("[data-banco-componente]")
    .forEach((boton) => boton.addEventListener("click", async () => {
      try {
        const idsAntes = new Set(
          (estado.banco.piezas || []).map((pieza) => pieza.id));
        estado.banco = reinsertarBorradoresBanco(
          await apiJson(bancoUrl() + "/componentes/" +
            encodeURIComponent(boton.dataset.bancoComponente) +
            "/insertar", "POST", {}), borradoresBancoLocales());
        pintarBanco();
        const nueva = (estado.banco.piezas || [])
          .find((pieza) => !idsAntes.has(pieza.id));
        if (nueva) encuadrarPiezaBanco(nueva);
        if (estado.bancoEnfoque) recogerPaletaBanco(true);
        mensaje("mensaje-banco", "Conjunto de pasos insertado.", "exito");
      } catch (error) { mensaje("mensaje-banco", error.message, "fallo"); }
    }));
  $("banco-paleta-componentes").querySelectorAll("[data-banco-borrar-componente]")
    .forEach((boton) => boton.addEventListener("click", async () => {
      try {
        estado.banco = reinsertarBorradoresBanco(
          await api(bancoUrl() + "/componentes/" +
            encodeURIComponent(boton.dataset.bancoBorrarComponente),
            { method: "DELETE" }), borradoresBancoLocales());
        pintarBanco();
      } catch (error) { mensaje("mensaje-banco", error.message, "fallo"); }
    }));
  pintarPiezasBanco();
  pintarConfigBanco();
  pintarListaBanco();
  ultimoCatalogoBancoFiltrado = catalogoBanco;
  pintarSugeridaBanco(banco, catalogoBanco);
  pintarPreguntasGuiadas();
  aplicarControlesGrisBanco();
}
/* Grupos de piezas arriba: familias reales en su orden con
   desplazamiento lateral, como en Trabajo; «Entrada de la mesa»
   primera y en ámbar, «Salida» destacada y «Todas las piezas» al
   final, donde también viven tus conjuntos de pasos. Pulsar una
   familia despliega la paleta superpuesta con ese grupo y pulsar
   la misma la recoge. El buscador filtra igual. */
function pintarGruposBanco(banco) {
  const familias = [];
  for (const pieza of banco.catalogo || [])
    if (pieza.familia && !familias.includes(pieza.familia))
      familias.push(pieza.familia);
  /* Ninguna familia real se pierde por la simplificada;
     la avanzada de R editable va al final, con «Mi codigo R».*/
  const indiceAvanzado = familias.indexOf("Avanzado");
  if (indiceAvanzado >= 0) familias.push(familias.splice(indiceAvanzado, 1)[0]);
  const buscado = ($("banco-buscador-piezas").value || "").trim();
  $("banco-grupos-piezas").innerHTML =
    familias.map((familia) => ({ familia,
        etiqueta: familia === "Avanzado" ? "Avanzada · R editable" : familia }))
      .concat([{ familia: "", etiqueta: "Todas las piezas" }])
      .map((grupo) => {
        const abierto = estado.bancoPaletaAbierta && !buscado &&
          estado.bancoFamiliaPaleta === grupo.familia;
        const cuantas = grupo.familia
          ? (banco.catalogo || []).filter(
              (pieza) => pieza.familia === grupo.familia).length
          : (banco.catalogo || []).length;
        const clase = grupo.familia === "Entrada de la mesa"
          ? " chip-entrada" : grupo.familia === "Salida" ? " chip-salida" : "";
        return '<button type="button" class="chip-grupo' + clase + '" ' +
          'data-banco-grupo="' + escapar(grupo.familia) + '" ' +
          'aria-expanded="' + String(abierto) + '" ' +
          'aria-controls="banco-paleta">' + escapar(grupo.etiqueta) +
          '<span class="contador-grupo"> (' + cuantas + ")</span>" +
          '<span aria-hidden="true">' + (abierto ? "▴" : "▾") +
          "</span></button>";
      }).join("");
  $("banco-grupos-piezas").querySelectorAll("[data-banco-grupo]")
    .forEach((chip) => chip.addEventListener("click", (evento) => {
      /* Sin esto, al repintar los chips el clic llega al cierre por
         clic fuera con el chip ya fuera del documento y la paleta
         se cierra en el mismo clic que la abre. */
      evento.stopPropagation();
      const familia = chip.dataset.bancoGrupo;
      const buscador = $("banco-buscador-piezas");
      if (estado.bancoPaletaAbierta && !buscador.value.trim() &&
          estado.bancoFamiliaPaleta === familia) {
        recogerPaletaBanco(true);
      } else {
        buscador.value = "";
        estado.bancoFamiliaPaleta = familia;
        estado.bancoSalidasEntranAbiertas = false;
        recogerPaletaBanco(false);
        pintarBanco();
      }
      const otra = $("banco-grupos-piezas").querySelector(
        '[data-banco-grupo="' + CSS.escape(familia) + '"]');
      if (otra) otra.focus();
    }));
  $("banco-buscador-piezas").setAttribute(
    "aria-expanded", String(estado.bancoPaletaAbierta));
  aplicarControlesGrisBanco();
}
/* Pedir «Elegir tabla» desde el buscador, una tarjeta o un
   arrastre lleva a su familia con las salidas desplegadas: la
   salida que entra la eliges tú, nunca la primera en silencio. */
function abrirElegirTablaBanco() {
  if (bancoBloqueadoSinR()) return;
  $("banco-buscador-piezas").value = "";
  estado.bancoFamiliaPaleta = "Entrada de la mesa";
  estado.bancoSalidasEntranAbiertas = true;
  recogerPaletaBanco(false);
  pintarBanco();
  const destino = $("banco-paleta-piezas").querySelector(
      "[data-banco-anadir-tabla]:not(:disabled)") ||
    $("banco-paleta-piezas").querySelector("[data-banco-elegir-tabla]");
  if (destino) destino.focus();
  $("seccion-banco").scrollIntoView({ behavior: "smooth", block: "start" });
}
function rectanguloPiezaBanco(pieza) {
  const elemento = $("banco-piezas").querySelector(
    '[data-banco-pieza="' + CSS.escape(String(pieza.id)) + '"]');
  return {
    x: Number(pieza.x) || 0,
    y: Number(pieza.y) || 0,
    ancho: elemento ? elemento.offsetWidth : 205,
    alto: elemento ? elemento.offsetHeight : 86,
  };
}
function pintarCablesBanco() {
  const svg = $("banco-svg-cables");
  if (!svg || !estado.banco) return;
  let html = "";
  for (const cable of estado.banco.cables || []) {
    const origen = bancoPieza(cable.origen_id);
    const destino = bancoPieza(cable.destino_id);
    if (!origen || !destino) continue;
    const geometria = geometriaConexion(
      rectanguloPiezaBanco(origen), rectanguloPiezaBanco(destino));
    const esError = cable.salida === "error";
    const clase = "linea-conexion" + (esError ? " error" : "") +
      (estado.bancoCableSeleccionado === cable.id ? " seleccionada" : "");
    const clasePunta = "punta-conexion" + (esError ? " error" : "");
    html += '<path class="zona-clic" data-banco-cable="' + escapar(cable.id) +
      '" d="' + geometria.d + '"/>' +
      '<path class="' + clase + '" data-banco-cable="' + escapar(cable.id) +
      '" data-salida-cable="' + escapar(cable.salida || "correcta") +
      '" data-modo-cable="' + escapar(cable.modo || "copiar") +
      '" data-lado-origen="' + geometria.ladoOrigen +
      '" data-lado-destino="' + geometria.ladoDestino +
      '" d="' + geometria.d + '"/>' +
      '<polygon class="' + clasePunta + '" data-banco-cable="' +
      escapar(cable.id) + '" points="' + geometria.punta + '"/>';
    if (esError) {
      html += '<text class="marca-error" data-banco-cable="' +
        escapar(cable.id) + '" x="' + numeroSvg(geometria.medio.x + 8) +
        '" y="' + numeroSvg(geometria.medio.y - 6) + '">!</text>';
    }
  }
  svg.innerHTML = html;
  svg.querySelectorAll("[data-banco-cable]").forEach((elemento) => {
    elemento.addEventListener("contextmenu", (evento) => {
      evento.preventDefault();
      evento.stopPropagation();
      const cable = (estado.banco.cables || [])
        .find((item) => item.id === elemento.dataset.bancoCable);
      if (cable) abrirMenuContextualCableBanco(
        cable, evento.clientX, evento.clientY);
    });
    elemento.addEventListener("click", (evento) => {
      evento.stopPropagation();
      estado.bancoCableSeleccionado = elemento.dataset.bancoCable;
      const cable = (estado.banco.cables || [])
        .find((item) => item.id === estado.bancoCableSeleccionado);
      if (cable) estado.bancoSeleccionada = cable.origen_id;
      pintarPiezasBanco(); pintarConfigBanco();
      abrirPanelBanco();
      inspeccionarBanco({ cable_id: estado.bancoCableSeleccionado });
    });
  });
}
/* Modo enfoque y estados en palabras. */
const EXPLICACION_ESTADO_BANCO = {
  al_dia: "Al día: calculado con los datos de ahora.",
  desactualizada: "Desactualizada: cambió algo desde el cálculo. " +
    "Ejecútala para ver cifras nuevas; si no, nada se rompe.",
  sin_configurar: "Sin configurar: termina de elegir sus opciones.",
  error: "Error: impide seguir en esta pieza; revisa el aviso.",
  en_espera_r: "En espera: falta R, el programa estadístico gratuito " +
    "y opcional del banco. Sin R el banco entero queda en gris y no " +
    "deja hacer nada dentro; esta pieza se queda tal cual estaba, " +
    "sin inventar ningún valor, y tus salidas se siguen exportando. " +
    "El botón «Instalar R» de la explicación lleva a Ayuda.",
};
function etiquetaEstadoBanco(pieza) {
  /* En la mesa, lo desactualizado se dice como en la. */
  if ((pieza.estado || {}).codigo === "desactualizada" &&
      !(pieza.estado || {}).espera_r) return "Cambios sin ejecutar";
  return (pieza.estado || {}).etiqueta || "";
}
function claseEstadoBanco(pieza) {
  return pieza.estado && pieza.estado.espera_r
    ? "en_espera_r" : (pieza.estado || {}).codigo;
}
function explicacionEstadoBanco(pieza) {
  return EXPLICACION_ESTADO_BANCO[claseEstadoBanco(pieza)] ||
    (pieza.estado || {}).etiqueta || "";
}
function cuentasBancoTexto(datos) {
  if (!datos || datos.filas_entrada === null ||
      datos.filas_entrada === undefined) return "";
  let texto = "Entraron " + numeroBanco(datos.filas_entrada) +
    (Number(datos.filas_entrada) === 1 ? " fila" : " filas");
  if (datos.filas_usadas !== null && datos.filas_usadas !== undefined)
    texto += " · usadas " + numeroBanco(datos.filas_usadas);
  if (datos.ausentes !== null && datos.ausentes !== undefined)
    texto += " · ausentes " + numeroBanco(datos.ausentes);
  if (datos.filas_salida !== null && datos.filas_salida !== undefined)
    texto += " · salieron " + numeroBanco(datos.filas_salida);
  return texto;
}
function bloqueEsperaRBanco(pieza) {
  if (!pieza.estado || !pieza.estado.espera_r) return "";
  /* Sin R el banco entero esta en gris e inerte; la pieza
     solo dice su estado en palabras. La explicacion y el boton
     «Instalar R» viven fuera del gris, una sola vez. */
  return '<span class="banco-espera-r"><span>⏳ En espera: falta R. ' +
    'Sin R el banco queda en gris y no deja hacer nada; esta pieza ' +
    'se queda tal cual estaba y no se inventa ningún valor.</span></span>';
}
function conectarEsperaRBanco(zona) {
  /* Dentro del gris no hay acciones; la explicacion y
     «Instalar R» viven fuera, una sola vez. Nada que conectar. */
}
/* Recoger la paleta: se cierra entera, contenido
   incluido, y no toca la ventana de datos. Se reabre desde los
   grupos o el buscador de arriba. */
function recogerPaletaBanco(recoger) {
  if (recoger) estado.bancoSalidasEntranAbiertas = false;
  estado.bancoPaletaAbierta = !recoger;
  $("banco-paleta").hidden = recoger;
  $("banco-paleta-cuerpo").hidden = recoger;
  $("banco-plegar-paleta").setAttribute("aria-expanded", String(!recoger));
  $("banco-plegar-paleta").textContent = "Recoger";
  $("banco-plegar-paleta").setAttribute(
    "aria-label", "Recoger la paleta de piezas");
  if (estado.banco) pintarGruposBanco(estado.banco);
}
function pintarPiezasBanco() {
  const zona = $("banco-piezas");
  const piezas = (estado.banco && estado.banco.piezas) || [];
  zona.innerHTML = (piezas.length ? "" :
    '<div class="banco-vacio"><p><strong>La mesa está vacía.</strong> ' +
    "Abre la familia «Entrada de la mesa», pulsa «Elegir tabla» y " +
    "elige la salida que entra; después añade una pieza.</p></div>") +
    piezas.map((pieza) =>
      '<div class="banco-pieza estado-' + escapar(claseEstadoBanco(pieza)) +
      (estado.bancoSeleccionada === pieza.id ? " seleccionada" : "") +
      '" data-banco-pieza="' + escapar(pieza.id) + '" tabindex="0" role="button" ' +
      'aria-label="Pieza ' + escapar(pieza.tipo === "elegir_tabla"
        ? "Elegir tabla, entra " + nombreSalidaBanco(pieza)
        : pieza.nombre + ((pieza.titulo ||
            bancoCatalogo(pieza.tipo).titulo) &&
            pieza.nombre !== (pieza.titulo ||
              bancoCatalogo(pieza.tipo).titulo)
            ? ", " + (pieza.titulo ||
              bancoCatalogo(pieza.tipo).titulo) : "")) + ", " +
      escapar(etiquetaEstadoBanco(pieza)) + '" style="left:' + (Number(pieza.x) || 0) +
      "px;top:" + (Number(pieza.y) || 0) + 'px">' +
      '<span class="nombre">' + escapar(pieza.tipo === "elegir_tabla"
        ? "Elegir tabla" : pieza.nombre) + "</span>" +
      /* Tu nombre manda en la tarjeta; debajo, en pequeno, que
         pieza es. Sin nombre tuyo se ve el de la pieza y no se
         repite debajo. */
      (pieza.tipo !== "elegir_tabla" &&
          (pieza.titulo || bancoCatalogo(pieza.tipo).titulo) &&
          pieza.nombre !== (pieza.titulo ||
            bancoCatalogo(pieza.tipo).titulo)
        ? '<span class="tipo-pieza">' +
          escapar(pieza.titulo || bancoCatalogo(pieza.tipo).titulo) +
          "</span>" : "") +
      '<span class="detalle">' + escapar(pieza.tipo === "elegir_tabla"
        ? "entra «" + nombreSalidaBanco(pieza) + "» · " +
          estadoSalidaBanco(pieza)
        : (pieza.resumen || "")) + "</span>" +
      '<span class="banco-estado estado-' + escapar(claseEstadoBanco(pieza)) + '">' +
      escapar(etiquetaEstadoBanco(pieza)) + "</span>" +
      (cuentasBancoTexto(pieza)
        ? '<span class="banco-cuentas-pieza">' +
          escapar(cuentasBancoTexto(pieza)) + "</span>" : "") +
      bloqueEsperaRBanco(pieza) +
      (pieza.codigo_propio
        ? '<span class="banco-en-dashboard">Mi código R · paso avanzado</span>'
        : pieza.codigo_tocado
          ? '<span class="banco-en-dashboard">Código R tocado</span>' : "") +
      (pieza.dashboard && pieza.dashboard.en_dashboard
        ? '<span class="banco-en-dashboard">En el dashboard</span>' : "") +
      (puertosPiezaBanco(pieza).salidas.length
        ? '<button type="button" class="banco-puerto' +
          (estado.bancoConectandoDesde === pieza.id ? " conectando" : "") +
          '" data-banco-puerto="' + escapar(pieza.id) +
          '" aria-label="Conectar desde «' + escapar(pieza.nombre) +
          '» hasta otra pieza" title="Arrastra hasta otra pieza, o pulsa y luego pulsa el destino">' +
          (estado.bancoConectandoDesde === pieza.id
            ? "→ Pulsa el destino" : "→ Conectar") + "</button>"
        : "") +
      "</div>").join("");
  zona.querySelectorAll("[data-banco-pieza]").forEach((elemento) => {
    const piezaId = elemento.dataset.bancoPieza;
    elemento.addEventListener("click", (evento) => {
      if (evento.target.closest("[data-banco-puerto],[data-comprobar-r],[data-banco-seguir-sin-r]")) return;
      if (estado.bancoConectandoDesde && estado.bancoConectandoDesde !== piezaId) {
        conectarBanco(estado.bancoConectandoDesde, piezaId);
        return;
      }
      /* Como los nodos: primer clic solo selecciona; con la pieza ya
         seleccionada, un clic abre su edición. Arrastrar no abre. */
      if (Date.now() - estado.bancoArrastreMovidoEn < 350) return;
      /* Con la ventana de datos recogida, pulsar la pieza ya
         elegida la reabre; el editor sigue en «Editar pieza» y
         en el clic con la ventana abierta. */
      if (estado.bancoSeleccionada === piezaId && panelBancoAbierto())
        abrirEditorPiezaBanco(piezaId);
      else {
        seleccionarPiezaBanco(piezaId);
        /* El foco entra en la ventana que se abre, a su cabecera;
           Suprimir sigue valiendo desde ahí y Escape devuelve el
           foco a la pista. */
        abrirPanelBanco();
      }
    });
    elemento.addEventListener("keydown", (evento) => {
      if ((evento.key === "Delete" || evento.key === "Backspace") &&
          evento.target === elemento) {
        evento.preventDefault();
        quitarPiezaBanco(piezaId);
        return;
      }
      if (evento.key === "ContextMenu" ||
          (evento.shiftKey && evento.key === "F10")) {
        evento.preventDefault();
        const rect = elemento.getBoundingClientRect();
        seleccionarPiezaBanco(piezaId);
        const pieza = bancoPieza(piezaId);
        if (pieza) abrirMenuContextualBanco(
          pieza, rect.left + 20, rect.top + 20, true);
        return;
      }
      if (evento.key === "Enter" || evento.key === " ") {
        evento.preventDefault();
        if (estado.bancoConectandoDesde && estado.bancoConectandoDesde !== piezaId) {
          conectarBanco(estado.bancoConectandoDesde, piezaId);
        } else if (estado.bancoSeleccionada === piezaId &&
            panelBancoAbierto()) {
          abrirEditorPiezaBanco(piezaId);
        } else { seleccionarPiezaBanco(piezaId); abrirPanelBanco(); }
      }
      if (["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"].includes(evento.key)) {
        evento.preventDefault();
        const pieza = bancoPieza(piezaId);
        if (!pieza) return;
        const paso = evento.shiftKey ? 40 : 10;
        if (evento.key === "ArrowLeft") pieza.x = Math.max(0, pieza.x - paso);
        if (evento.key === "ArrowRight") pieza.x += paso;
        if (evento.key === "ArrowUp") pieza.y = Math.max(0, pieza.y - paso);
        if (evento.key === "ArrowDown") pieza.y += paso;
        pintarPiezasBanco();
        const foco = zona.querySelector('[data-banco-pieza="' + CSS.escape(piezaId) + '"]');
        if (foco) foco.focus();
        programarGuardadoBanco();
      }
    });
    elemento.addEventListener("contextmenu", (evento) => {
      /* Como en Trabajo con los datos. */
      evento.preventDefault();
      seleccionarPiezaBanco(piezaId);
      const pieza = bancoPieza(piezaId);
      if (pieza) abrirMenuContextualBanco(
        pieza, evento.clientX, evento.clientY);
    });
    elemento.addEventListener("pointerdown", (evento) => {
      if (evento.target.closest("[data-comprobar-r],[data-banco-seguir-sin-r]")) return;
      empezarArrastrePiezaBanco(evento, elemento, piezaId);
    });
  });
  conectarEsperaRBanco(zona);
  zona.querySelectorAll("[data-banco-puerto]").forEach((boton) => {
    boton.addEventListener("click", (evento) => {
      evento.stopPropagation();
      const origenId = boton.dataset.bancoPuerto;
      estado.bancoConectandoDesde =
        estado.bancoConectandoDesde === origenId ? null : origenId;
      pintarPiezasBanco();
      /* El modo conectar se dice en llano y a la vista, no solo con
         el botón en color: quien pulsa «→ Conectar» tiene que ver
         que ahora toca pulsar la pieza destino. */
      if (estado.bancoConectandoDesde) {
        const textoConectar = "Conectando desde «" +
          (bancoPieza(origenId) || {}).nombre +
          "»: pulsa la pieza destino para poner el cable, o arrastra " +
          "hasta ella. Escape cancela.";
        mensaje("mensaje-banco", textoConectar, "aviso-msg");
        anunciar(textoConectar);
      } else {
        mensaje("mensaje-banco",
          "Conexión cancelada: no se ha conectado nada.", "aviso-msg");
      }
    });
    boton.addEventListener("pointerdown", (evento) =>
      empezarConexionBanco(evento, boton.dataset.bancoPuerto));
  });
  pintarCablesBanco();
  const haySeleccion = Boolean(estado.bancoSeleccionada && bancoPieza(estado.bancoSeleccionada));
  /* Con un cable elegido la ventana es del cable: solo sus datos
     y «Quitar cable». Editar, ejecutar, código y suprimir son de
     una pieza y salen al pulsar esa pieza, sin adivinar cuál. */
  const hayPieza = haySeleccion && !estado.bancoCableSeleccionado;
  $("banco-editar-pieza").hidden = !hayPieza;
  $("banco-ejecutar-hasta").hidden = !hayPieza;
  /* «Ver código R» en datos que pasan, para toda pieza elegida,
     también «Mi código R»: su código se escribe en su editor,
     pero aquí se ve sin abrirlo. */
  $("banco-ver-codigo-r").hidden = !hayPieza;
  $("banco-quitar-pieza").hidden = !hayPieza;
  $("banco-quitar-cable").hidden = !estado.bancoCableSeleccionado;
  if (estado.bancoCableSeleccionado) $("banco-codigo-zona").hidden = true;
  aplicarControlesGrisBanco();
}
function seleccionarPiezaBanco(piezaId) {
  const piezaSel = bancoPieza(piezaId);
  if (piezaSel && piezaSel.tipo === "elegir_tabla")
  fijarPanelBanco(false);
  estado.bancoSeleccionada = piezaId;
  estado.bancoCableSeleccionado = null;
  $("banco-codigo-zona").hidden = true;
  pintarPiezasBanco();
  pintarConfigBanco();
  pintarListaBanco();
  inspeccionarBanco({ pieza_id: piezaId });
}
/* Lista de pasos del banco: alternativa al lienzo con
   teclado — seleccionar, editar, ejecutar hasta aquí y conectar. */
function ordenPiezasBanco() {
  const piezas = (estado.banco && estado.banco.piezas) || [];
  const cables = (estado.banco && estado.banco.cables) || [];
  const grado = new Map(piezas.map((pieza) => [pieza.id, 0]));
  for (const cable of cables)
    if (grado.has(cable.destino_id)) grado.set(cable.destino_id, grado.get(cable.destino_id) + 1);
  const cola = piezas.filter((pieza) => grado.get(pieza.id) === 0);
  const orden = [];
  while (cola.length) {
    const pieza = cola.shift(); orden.push(pieza);
    for (const cable of cables.filter((c) => c.origen_id === pieza.id)) {
      grado.set(cable.destino_id, grado.get(cable.destino_id) - 1);
      if (grado.get(cable.destino_id) === 0) {
        const destino = bancoPieza(cable.destino_id);
        if (destino) cola.push(destino);
      }
    }
  }
  for (const pieza of piezas) if (!orden.includes(pieza)) orden.push(pieza);
  return orden;
}
function pintarListaBanco() {
  const lista = $("lista-pasos-banco");
  if (!lista) return;
  lista.hidden = !estado.bancoListaVisible;
  if (typeof aplicarVistaBancoG83 === "function")
    aplicarVistaBancoG83();
  const piezas = ordenPiezasBanco();
  $("lista-banco-vacia").hidden = piezas.length > 0;
  const cables = (estado.banco && estado.banco.cables) || [];
  const nombreDe = (id) => (bancoPieza(id) || {}).nombre || id;
  $("filas-lista-banco").innerHTML = piezas.map((pieza, indice) => {
    const detalleCable = (c) => c.puerto_destino !== "tabla" ? ""
      : " (" + (c.salida === "error"
          ? "salida incorrecta" : "salida correcta") +
        (c.modo === "repartir" ? ", repartiendo por turnos" : "") + ")";
    const recibe = cables.filter((c) => c.destino_id === pieza.id)
      .map((c) => nombreDe(c.origen_id) + detalleCable(c));
    const envia = cables.filter((c) => c.origen_id === pieza.id)
      .map((c) => nombreDe(c.destino_id) + detalleCable(c));
    const conectando = estado.bancoConectandoLista;
    return '<li class="fila-lista-paso" data-lista-banco="' + escapar(pieza.id) + '"' +
      (estado.bancoSeleccionada === pieza.id ? ' aria-current="true"' : "") + ">" +
      '<div class="cabecera-lista"><span class="orden-lista">' + (indice + 1) +
      '.</span><span class="nombre-lista">' + escapar(pieza.nombre) + "</span>" +
      ((pieza.titulo || pieza.tipo) &&
          pieza.nombre !== (pieza.titulo || pieza.tipo)
        ? '<span class="suave">' + escapar(pieza.titulo || pieza.tipo) +
          "</span>" : "") +
      '<span class="banco-estado estado-' + escapar(claseEstadoBanco(pieza)) + '">' +
      escapar(etiquetaEstadoBanco(pieza)) + "</span></div>" +
      '<p class="banco-estado-explicado">' + escapar(explicacionEstadoBanco(pieza)) + "</p>" +
      "<p>Recibe de: " + escapar(recibe.join(", ") || "nada todavía") +
      " · Envía a: " + escapar(envia.join(", ") || "nada todavía") + "</p>" +
      (cuentasBancoTexto(pieza)
        ? '<p class="banco-conteos">' + escapar(cuentasBancoTexto(pieza)) + "</p>" : "") +
      bloqueEsperaRBanco(pieza) +
      '<div class="acciones-lista">' +
      '<button type="button" class="boton secundario" data-lista-banco-ver="' +
      escapar(pieza.id) + '">Seleccionar y ver datos</button>' +
      '<button type="button" class="boton secundario" data-lista-banco-editar="' +
      escapar(pieza.id) + '">Editar pieza</button>' +
      '<button type="button" class="boton secundario" data-lista-banco-ejecutar="' +
      escapar(pieza.id) + '">▶ Ejecutar hasta aquí</button>' +
      (conectando && conectando !== pieza.id
        ? '<button type="button" class="boton" data-lista-banco-conectar-aqui="' +
          escapar(pieza.id) + '">Conectar aquí</button>'
        : '<button type="button" class="boton secundario" data-lista-banco-conectar-desde="' +
          escapar(pieza.id) + '" aria-pressed="' +
          String(conectando === pieza.id) + '">Conectar desde aquí</button>') +
      "</div></li>";
  }).join("");
  const zona = $("filas-lista-banco");
  conectarEsperaRBanco(zona);
  zona.querySelectorAll("[data-lista-banco]").forEach((fila) =>
    fila.addEventListener("contextmenu", (evento) => {
      evento.preventDefault();
      const piezaId = fila.dataset.listaBanco;
      seleccionarPiezaBanco(piezaId);
      const pieza = bancoPieza(piezaId);
      if (pieza) abrirMenuContextualBanco(
        pieza, evento.clientX, evento.clientY);
    }));
  zona.querySelectorAll("[data-lista-banco-ver]").forEach((boton) =>
    boton.addEventListener("click", () => {
      seleccionarPiezaBanco(boton.dataset.listaBancoVer);
      $("banco-panel-titulo").focus();
    }));
  zona.querySelectorAll("[data-lista-banco-editar]").forEach((boton) =>
    boton.addEventListener("click", () => {
      abrirEditorPiezaBanco(boton.dataset.listaBancoEditar);
    }));
  zona.querySelectorAll("[data-lista-banco-ejecutar]").forEach((boton) =>
    boton.addEventListener("click", async () => {
      estado.bancoSeleccionada = boton.dataset.listaBancoEjecutar;
      await ejecutarBanco(boton.dataset.listaBancoEjecutar);
      pintarListaBanco();
    }));
  zona.querySelectorAll("[data-lista-banco-conectar-desde]").forEach((boton) =>
    boton.addEventListener("click", () => {
      const id = boton.dataset.listaBancoConectarDesde;
      estado.bancoConectandoLista =
        estado.bancoConectandoLista === id ? null : id;
      pintarListaBanco();
      $("anuncio-lista-banco").textContent = estado.bancoConectandoLista
        ? "Conectando desde «" + nombreDe(id) +
          "»: pulsa «Conectar aquí» en la pieza destino. Escape cancela."
        : "Conexión cancelada.";
      const foco = zona.querySelector('[data-lista-banco="' + CSS.escape(id) + '"] button');
      if (foco) foco.focus();
    }));
  zona.querySelectorAll("[data-lista-banco-conectar-aqui]").forEach((boton) =>
    boton.addEventListener("click", async () => {
      const origen = estado.bancoConectandoLista;
      estado.bancoConectandoLista = null;
      if (origen) await conectarBanco(origen, boton.dataset.listaBancoConectarAqui);
      pintarListaBanco();
    }));
  aplicarControlesGrisBanco();
}
$("banco-modo-enfoque").addEventListener("click", () => {
  estado.bancoEnfoque = !estado.bancoEnfoque;
  $("banco-zona").classList.toggle("enfoque", estado.bancoEnfoque);
  $("banco-modo-enfoque").setAttribute("aria-pressed", String(estado.bancoEnfoque));
  pintarCablesBanco();
});
