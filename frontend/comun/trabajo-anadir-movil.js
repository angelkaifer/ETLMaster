"use strict";
function abrirAnadirMovil(familia, texto, origen) {
  estado.anadirMovil = {
    origen: origen || document.activeElement,
    scroll: window.scrollY,
    familia: familia || (estado.menu[0] && estado.menu[0].grupo) || null,
    texto: texto || "",
  };
  estado.panelPasos.grupo = null;
  estado.panelPasos.buscando = Boolean(texto && texto.trim());
  estado.panelPasos.fijado = false;
  pintarAnadirMovil();
  pintarCintaPasos();
  const buscadorMovil = $("buscador-acciones-movil");
  if (texto) {
    buscadorMovil.focus();
    const fin = buscadorMovil.value.length;
    try { buscadorMovil.setSelectionRange(fin, fin); } catch (e) {}
  } else {
    const volver = $("volver-lista-movil");
    if (volver) volver.focus();
  }
  anunciar("Añadir un paso, pantalla entera. Busca por tarea o por " +
    "nombre, o despliega una familia. Nada se añade solo.");
}
function aterrizarPiezaNuevaMovil() {
  if (!esMovilG82()) return;
  cambiarVistaTrabajo(true);
  const id = estado.ultimoNodoUsadoId;
  if (id) {
    listaDetalleId = id;
    /* La seleccion del panel manda en la lista: la pieza nueva
       tambien es la del panel recogido, no la anterior. */
    const nodo = nodoDe(id);
    if (nodo) abrirPanel(nodo, estado.panelEstado || "recogido", null);
    pintarListaPasos();
    enfocarTarjetaLista(id);
  }
}
/* Porque por nombre o sinonimo.
   No repite la descripcion corta que ya se lee encima: dice en
   negocio para que caso sirve la pieza, desde su ejemplo y su
   uso reales del catalogo, sin inventar capacidades. Si una
   pieza futura no esta en el mapa, el porque sale de su ejemplo
   del catalogo; y si tampoco lo trae, de su familia. */
const PORQUE_NOMBRE_PIEZA = {
  filtrar: "te sirve cuando solo quieres trabajar con una parte, " +
    "por ejemplo las facturas vencidas y sin cobrar, y dejar fuera el resto",
  quitar_duplicados: "te sirve cuando la misma compra o el mismo cliente " +
    "viene dos veces y quieres contarlo una sola vez",
  quitar_filas_vacias: "te sirve cuando el archivo trae líneas en blanco que " +
    "estorban al contar o al exportar",
  quitar_filas_con_celdas_vacias: "te sirve cuando una fila sin teléfono o sin importe no " +
    "te vale y prefieres apartarla antes de seguir",
  cambiar_tipo: "te sirve cuando una fecha o un importe llega como " +
    "texto y necesitas que cuente como fecha o número para operar con él",
  recortar_espacios: "te sirve cuando un nombre con espacios de más no cruza " +
    "con el de la otra tabla o sale feo en el listado",
  buscar_reemplazar: "te sirve cuando un mismo texto viene escrito de dos " +
    "maneras, como «S.A.» y «SL», y quieres dejarlo uniforme",
  modificar_unico_valor: "te sirve para corregir a mano un precio o un dato " +
    "suelto que sabes que está mal, sin tocar el resto de la tabla",
  rellenar_vacios: "te sirve cuando un hueco debe decir algo, como «sin " +
    "teléfono», en vez de quedar en blanco",
  mayusculas: "te sirve cuando los nombres vienen en mayúsculas o " +
    "mezclados y quieres un listado uniforme",
  quitar_acentos: "te sirve cuando cruzas dos listas y «José» no empareja " +
    "con «Jose» por la tilde",
  quitar_filas_con_errores: "te sirve cuando prefieres seguir con las filas buenas " +
    "y dejar fuera las que traen un dato imposible",
  ver_filas_con_errores: "te sirve cuando quieres mirar qué filas se apartaron y " +
    "por qué, para corregirlas en origen o exportarlas",
  comprobar_datos: "te sirve cuando quieres saber si un DNI, un correo o " +
    "un teléfono tienen la forma que deben antes de usarlos",
  comprobar_calidad: "te sirve cuando tus reglas mandan, por ejemplo que una " +
    "factura pagada tenga fecha de pago, y quieres cazar lo que las incumple",
  unir_tablas: "te sirve cuando a tus pedidos les falta el nombre o el " +
    "teléfono que ya tienes en tu lista de clientes, o para cuadrar el banco con tu contabilidad",
  buscar_en_otra: "te sirve cuando quieres traer un dato suelto de otra " +
    "lista, como el teléfono del cliente, sin que se te multipliquen las filas",
  buscar_parecidos: "te sirve cuando el mismo cliente viene escrito " +
    "parecido pero no igual en dos listas y quieres propuestas para decidir tú",
  valor_vigente_fecha: "te sirve cuando el precio cambió a mitad de mes y cada " +
    "pedido debe llevar el que valía el día del pedido",
  filas_sin_pareja: "te sirve para cazar lo que falta: clientes sin pago " +
    "este mes o pedidos sin factura",
  generar_esperadas: "te sirve para preparar la lista de lo que debería " +
    "llegar, por ejemplo cada cliente en cada mes, y luego ver qué falta",
  apilar: "te sirve cuando tienes las ventas de enero, febrero y " +
    "marzo en archivos sueltos y quieres una sola tabla",
  mapear: "te sirve cuando los pedidos nuevos deben entrar debajo " +
    "de tu tabla de siempre, cada dato en su columna de destino",
  aplicar_calendario: "te sirve cuando necesitas saber si un vencimiento cae " +
    "en festivo o cuántos días laborables hay entre dos fechas",
  calculadora: "te sirve cuando necesitas una cifra nueva a partir de " +
    "otras, como el importe con IVA",
  columna_segun_condicion: "te sirve cuando quieres etiquetar cada fila, por " +
    "ejemplo «vencida», «por vencer» o «al día», según su fecha",
  columna_valor_fijo: "te sirve cuando todas las filas de un archivo son del " +
    "mismo mes y quieres dejarlo escrito en una columna",
  unir_columnas: "te sirve cuando nombre y apellidos vienen separados y " +
    "quieres el nombre completo en una sola columna",
  dividir_columna: "te sirve cuando nombre y apellidos vienen juntos y los " +
    "necesitas por separado",
  parte_texto: "te sirve cuando solo te interesa un trozo del texto, " +
    "como la serie de «F-2026/001» o el dominio de un correo",
  sacar_parte_fecha: "te sirve cuando quieres resumir por mes o por " +
    "trimestre, por ejemplo para el modelo 303",
  calcular_fechas: "te sirve cuando el vencimiento es la fecha de la " +
    "factura más 30 días o quieres saber cuántos días lleva vencida",
  modificar_valor: "te sirve cuando un resultado sale de operar dos " +
    "celdas concretas, como sumar dos importes o unir dos textos, y " +
    "dejarlo en la celda destino",
  redondear: "te sirve cuando los importes traen muchos decimales y " +
    "la factura o el listado piden céntimos",
  numerar_filas: "te sirve cuando cada fila necesita su número único " +
    "para identificarla o para no perder su orden",
  convertir_unidades: "te sirve cuando cada proveedor manda en su unidad, " +
    "gramos unos y kilos otros, y quieres todo en la misma para sumar",
  seleccionar_renombrar: "te sirve cuando solo quieres quedarte con unas " +
    "columnas, en otro orden y con nombres claros: ordena las columnas, no las filas",
  eliminar_columna: "te sirve cuando sobran columnas como «notas» y quieres " +
    "la tabla limpia sin perder ninguna fila; no ordena nada",
  ordenar: "te sirve cuando quieres ver primero lo más reciente o " +
    "lo más caro, como las ventas de la última a la primera",
  columnas_a_filas: "te sirve cuando los meses vienen como columnas «ene» a " +
    "«dic» y los necesitas como filas para resumir",
  filas_a_columnas: "te sirve cuando quieres un resumen con un mes por fila " +
    "y un canal de venta por columna",
  tomar_muestra: "te sirve para probar el flujo con las primeras filas " +
    "de un archivo grande antes de ejecutarlo entero",
  duplicar_tabla: "te sirve cuando quieres dos caminos desde la misma " +
    "tabla, uno para exportar y otro para seguir limpiando",
  agrupar_resumir: "te sirve cuando quieres el total, la cuenta, el mínimo " +
    "o el máximo por cliente, por mes o por canal, en vez de fila a fila",
  historico_cambios: "te sirve cuando guardas la foto de tus clientes cada " +
    "mes y quieres saber qué cambió y desde cuándo",
  detectar_solapes: "te sirve cuando dos turnos de la misma persona o dos " +
    "reservas de la misma sala se pisan en el tiempo",
  repartir_total: "te sirve cuando un coste común del mes hay que " +
    "repartirlo entre centros según su tamaño, cuadrando al céntimo",
  acumulado_media_movil: "te sirve cuando miras las ventas mes a mes y quieres " +
    "el acumulado del año y la media de los últimos meses",
  ultima_fila_grupo: "te sirve cuando solo te interesa el último pedido de " +
    "cada cliente o su foto más reciente",
  comparar_cantidades: "te sirve para el arqueo: la caja que debería haber " +
    "contra la contada, con su diferencia dicha en llano",
  vencimientos_caducidades: "te sirve cuando quieres la lista de seguros o " +
    "contratos ordenada por urgencia para renovar a tiempo",
  consumo_entre_lecturas: "te sirve cuando el contador solo da la lectura " +
    "acumulada y necesitas el consumo de cada periodo",
  repetir_por_cada: "te sirve cuando el mismo trabajo se repite por cada " +
    "cliente o portal y no quieres copiar los pasos 24 veces",
  crear_calendario: "te sirve cuando necesitas tu tabla de días con " +
    "festivos y laborables para cruzarla después con tus datos",
  coste_receta_producto: "te sirve cuando quieres saber cuánto cuesta un plato " +
    "sumando sus ingredientes y sus salsas",
  necesidades_fabricar_comprar: "te sirve cuando un pedido se descompone en piezas y " +
    "quieres saber qué hay que comprar y qué ya hay en almacén",
  organigrama_categorias: "te sirve cuando quieres ver de quién depende cada " +
    "persona y cuánto cuesta cada equipo completo",
  mi_codigo_python: "te sirve solo si sabes Python y ninguna pieza del " +
    "banco hace justo la transformación que necesitas",
};
function porqueNombrePieza(accion) {
  if (PORQUE_NOMBRE_PIEZA[accion.id])
    return PORQUE_NOMBRE_PIEZA[accion.id];
  const ejemplo = String(accion.ejemplo || "").trim()
    .replace(/\.$/, "");
  if (ejemplo)
    return "te sirve en un caso como el de su ejemplo: " +
      ejemplo.charAt(0).toLowerCase() + ejemplo.slice(1);
  return "es la pieza de " + (accion.subgrupo || accion.grupo ||
    "este banco") + " para ese trabajo; su información completa " +
    "cuenta qué necesitas y qué obtienes";
}
/* Buscador por tarea de negocio: tarea en llano -> pieza y
   porque encaja. Es presentacion sobre el menu vivo: si la pieza
   no esta en el catalogo, no se sugiere. */
const TAREAS_NEGOCIO_PASOS = [
  { claves: ["cuadrar", "conciliar", "facturas con el banco",
      "con el banco", "cotejar"],
    accion: "unir_tablas",
    porque: "te sirve para emparejar facturas y banco por importe " +
      "y fecha, o completar una tabla con datos de otra" },
  { claves: ["cuadrar", "conciliar", "quien no ha pagado",
      "sin pagar", "lo que falta"],
    accion: "filas_sin_pareja",
    porque: "te sirve para quedarte con lo que no ha encontrado " +
      "pareja: lo que falta por cuadrar o por cobrar" },
  { claves: ["duplicados", "repetidos", "dos veces"],
    accion: "quitar_duplicados",
    porque: "te sirve cuando la misma compra o el mismo cliente " +
      "viene dos veces y quieres contarlo una sola vez" },
  { claves: ["total por", "sumar por", "resumen por", "por cliente",
      "por mes"],
    accion: "agrupar_resumir",
    porque: "te sirve cuando quieres el total, la cuenta, el " +
      "mínimo o el máximo por cliente, por mes o por canal" },
  { claves: ["iva", "porcentaje", "calcular una columna"],
    accion: "calculadora",
    porque: "te sirve cuando necesitas una cifra nueva, como el " +
      "importe con IVA o un porcentaje" },
  { claves: ["buscarv", "vlookup", "traer el precio",
      "traer datos de otra"],
    accion: "buscar_en_otra",
    porque: "te sirve cuando quieres traer un dato de otra lista, " +
      "como el precio, sin multiplicar filas" },
  { claves: ["juntar meses", "una debajo de otra", "apilar"],
    accion: "apilar",
    porque: "te sirve cuando tienes meses o portales en archivos " +
      "sueltos y quieres una sola tabla" },
  { claves: ["vencidas", "vencimiento", "caducadas", "por cobrar"],
    accion: "filtrar",
    porque: "te sirve cuando solo quieres una parte, por ejemplo " +
      "las vencidas y sin cobrar, y dejar fuera el resto" },
];
function buscarPasos(texto) {
  const buscado = sinAcentos(texto || "").trim();
  if (!buscado) return [];
  const palabras = buscado.split(/\s+/);
  const resultados = [];
  const vistos = new Set();
  const anadir = (accion, grupo, rango, motivo) => {
    if (!accion || vistos.has(accion.id)) return;
    vistos.add(accion.id);
    resultados.push({ accion, grupo, rango, motivo });
  };
  /* Por tarea de negocio primero cuando la tarea se reconoce,
     con el porque en llano; el nombre exacto sigue mandando. */
  for (const tarea of TAREAS_NEGOCIO_PASOS) {
    const clave = tarea.claves.find((c) => buscado.includes(sinAcentos(c)));
    if (!clave) continue;
    for (const grupo of estado.menu) {
      const accion = grupo.acciones.find((a) => a.id === tarea.accion);
      if (accion) anadir(accion, grupo.grupo, 1.5,
        "Porque buscas «" + clave + "»: " + tarea.porque + ".");
    }
  }
  for (const grupo of estado.menu) {
    for (const accion of grupo.acciones) {
      const nombre = sinAcentos(accion.nombre);
      const sinonimos = (accion.sinonimos || []).map((x) => sinAcentos(x));
      const descripcion = sinAcentos(accion.descripcion || "");
      const bolsa = nombre + " " + sinonimos.join(" ") + " " + descripcion;
      if (!palabras.every((palabra) => bolsa.includes(palabra))) continue;
      let rango = 3;
      let motivo = "";
      /* El nombre exacto primero: buscar «Filtrar filas» no puede
         dejar ese paso detras de otro que empieza igual. */
      if (nombre === buscado) rango = -1;
      else if (nombre.startsWith(buscado)) rango = 0;
      else if (nombre.includes(buscado)) rango = 1;
      else {
        const indice = sinonimos.findIndex((x) =>
          x.includes(buscado) || buscado.includes(x));
        if (indice >= 0) rango = 2;
      }
      /* Por nombre o sinonimo el porque dice
         en negocio para que caso sirve la pieza, distinto de la
         descripcion corta visible encima; nunca la repite. */
      if (rango <= 2)
        motivo = "Porque buscas «" + texto.trim() + "»: " +
          porqueNombrePieza(accion) + ".";
      else
        motivo = "Porque su descripción habla de «" + texto.trim() +
          "»: " + porqueNombrePieza(accion) + ".";
      anadir(accion, grupo.grupo, rango, motivo);
    }
  }
  /* Orden fijo dentro de cada rango: el del catalogo, para memoria muscular. */
  return resultados.sort((a, b) => a.rango - b.rango);
}
/* Mismo resolver de intencion que el banco R: la tarea
   contada en llano aterriza igual se pregunte donde se pregunte.
   Si es de Trabajo, su pieza va primera con el porque del
   destino; si es del banco R, se ensena el destino y su banco
   sin inventar un paso aqui. Nada se anade solo. */
let destinoIntencionTrabajo = null;
let tokenIntencionTrabajo = 0;
function destinoTrabajoPara(texto) {
  return destinoIntencionTrabajo &&
      destinoIntencionTrabajo.consulta === (texto || "").trim()
    ? destinoIntencionTrabajo.destino : undefined;
}
function destinosTrabajoPara(texto) {
  return destinoIntencionTrabajo &&
      destinoIntencionTrabajo.consulta === (texto || "").trim()
    ? destinoIntencionTrabajo.destinos : undefined;
}
/* N tarjetas ordenadas por probabilidad: la primera es la
   mas probable y va destacada; las demas posibles quedan
   visibles debajo. Cada una dice el oficio en llano, la
   pieza y que pasara si la eliges. Con una sola probable
   no se pinta esto: una sola propuesta, como siempre. */
function htmlTarjetasIntencion(destinos, atributo) {
  return '<div class="duda-intencion">' +
    '<p class="duda-titulo">La más probable va destacada. ' +
    '¿Cuál quieres?</p>' +
    '<div class="tarjetas-intencion">' + destinos
      .map((d, i) =>
      '<button type="button" class="tarjeta-duda oficio-' +
      escapar(d.banco) + (d.destacada ? " destacada" : "") +
      '" ' + atributo + '="' + i + '">' +
      '<span class="oficio">' + escapar(d.oficio || "") +
      '</span><span class="probabilidad">' +
      (d.destacada ? "La más probable · " : "También encaja · ") +
      Math.round((d.probabilidad || 0) * 100) + ' %</span>' +
      '<span class="pieza-duda">' + escapar(d.titulo) +
      '</span><span class="que-pasara">' +
      escapar(d.que_pasara || "") + '</span>' +
      '<span class="esto-quiero">Esto es lo que quiero →</span>' +
      "</button>").join("") + "</div></div>";
}
async function buscarDestinoIntencionTrabajo(texto, repintar) {
  const consulta = (texto || "").trim();
  if (!consulta || destinoTrabajoPara(consulta) !== undefined) return;
  const token = ++tokenIntencionTrabajo;
  try {
    const destinos = await api(
      "/api/intencion?texto=" + encodeURIComponent(consulta));
    if (token !== tokenIntencionTrabajo) return;
    destinoIntencionTrabajo = {
      consulta, destino: (destinos || [])[0] || null,
      destinos: destinos || [] };
  } catch (error) {
    if (token !== tokenIntencionTrabajo) return;
    destinoIntencionTrabajo = {
      consulta, destino: null, destinos: [] };
  }
  repintar();
}
function resultadosConDestinoTrabajo(texto, resultados) {
  const destino = destinoTrabajoPara(texto);
  if (!destino) return { resultados, banner: "", destino: null };
  const destinos = destinosTrabajoPara(texto) || [destino];
  if (destinos.length > 1) {
    /* Varias posibles: las tarjetas mandan y la lista de
       pasos no repite ninguna ni nombra lo negado. */
    resultados = resultados.filter((r) =>
      !destinos.some((d) => d.pieza_id === r.accion.id) &&
      !textoNombraLoNegado(
        r.accion.nombre + " " + (r.accion.descripcion || "") +
        " " + (r.motivo || ""), texto));
    return { resultados, destino,
      banner: htmlTarjetasIntencion(destinos, "data-tarjeta-duda") };
  }
  if (destino.banco === "r") {
    /* La pieza destino vive en el banco R: no se sugiere
       como paso de Trabajo aunque comparta id con una de
       aqui (la media por grupo es Agrupar y resumir con
       calculo en R, no Agrupar de Trabajo, aunque su
       descripcion nombre la media para decir donde vive). */
    resultados = resultados.filter((r) =>
      r.accion.id !== destino.pieza_id &&
      !textoNombraLoNegado(
        r.accion.nombre + " " + (r.accion.descripcion || "") +
        " " + (r.motivo || ""), texto));
    return { resultados, destino, banner:
      '<p class="sin-resultados-pasos destino-intencion-trabajo">' +
      "Eso se hace en el banco R, en «4 · Salida», con «" +
      escapar(destino.titulo) + "»" +
      (destino.familia ? " (" + escapar(destino.familia) + ")" : "") +
      ". " + (destino.porque ? escapar(destino.porque) + " " : "") +
      '<button type="button" class="boton secundario" ' +
      'id="trabajo-destino-salida">Ir a «4 · Salida»</button></p>' };
  }
  const motivo = "Eso se hace aquí, en Trabajo, con «" +
    destino.titulo + "»." +
    (destino.porque ? " " + destino.porque : "");
  for (const grupo of estado.menu) {
    const accion = grupo.acciones.find((a) => a.id === destino.pieza_id);
    if (accion) {
      const resto = resultados.filter((r) =>
        r.accion.id !== accion.id &&
        !textoNombraLoNegado(
          r.accion.nombre + " " +
          (r.accion.descripcion || "") + " " +
          (r.motivo || ""), texto));
      return { destino, banner: "", resultados: [
        { accion, grupo: grupo.grupo, rango: -2, motivo }, ...resto] };
    }
  }
  return { resultados, destino, banner:
    '<p class="sin-resultados-pasos destino-intencion-trabajo">' +
    escapar(motivo) + "</p>" };
}
function enlazarDestinoTrabajo() {
  const boton = $("trabajo-destino-salida");
  if (boton)
    boton.addEventListener("click", () => {
      /* Concordancia de ambos buscadores: llevar al
         otro banco arrastra tu frase y se re-pregunta
         alli, en tarjeta y en banner, en ambos
         sentidos. */
      mostrarEtapa("salida");
      const buscador = $("banco-buscador-piezas");
      if (buscador && destinoIntencionTrabajo) {
        buscador.value = destinoIntencionTrabajo.consulta;
        buscarDestinoIntencionBanco();
      }
    });
  /* Tocar una tarjeta hace lo mismo que hoy la propuesta
     unica: la de Trabajo anade el paso aqui; la del
     banco R lleva a «4 · Salida» con tu frase puesta en
     su buscador, para anadirla alli. */
  document.querySelectorAll("[data-tarjeta-duda]")
    .forEach((tarjeta) => tarjeta.addEventListener("click", () => {
      const destinos = destinoIntencionTrabajo &&
        destinoIntencionTrabajo.destinos;
      const elegido = destinos &&
        destinos[Number(tarjeta.dataset.tarjetaDuda)];
      if (!elegido) return;
      if (elegido.banco === "trabajo") {
        anadirDesdePanel(elegido.pieza_id);
      } else {
        mostrarEtapa("salida");
        const buscador = $("banco-buscador-piezas");
        if (buscador && destinoIntencionTrabajo) {
          buscador.value = destinoIntencionTrabajo.consulta;
          buscarDestinoIntencionBanco();
        }
      }
    }));
}
function pintarResultadosPasos(texto) {
  const panel = $("panel-pasos");
  if (!sinAcentos(texto || "").trim()) {
    if (estado.panelPasos.buscando) cerrarPanelPasos(null);
    return;
  }
  estado.panelPasos.buscando = true;
  estado.panelPasos.grupo = null;
  buscarDestinoIntencionTrabajo(texto, () => {
    if (($("buscador-acciones").value || "") === texto)
      pintarResultadosPasos(texto);
  });
  const conDestino = resultadosConDestinoTrabajo(
    texto, buscarPasos(texto));
  const resultados = conDestino.resultados;
  panel.innerHTML = cabeceraPanelPasos("Pasos que coinciden") +
    '<p class="pista-panel-pasos">Nada se añade solo: el buscador ' +
    'sugiere y dice por qué; tú eliges.</p>' + conDestino.banner +
    (resultados.length
      ? '<ul class="resultados-pasos">' + resultados.map((r) =>
          filaAccionPaso(r.accion, r.grupo, r.motivo)).join("") + "</ul>"
      : conDestino.banner ? ""
      : '<p class="sin-resultados-pasos">Ningún paso coincide con «' +
        escapar(texto.trim()) + '». Prueba con ' +
        ["quitar", "unir", "calcular"].map((palabra) =>
          '<button type="button" class="palabra-sugerida" data-palabra="' +
          palabra + '">«' + palabra + "»</button>").join(", ") + ".</p>");
  panel.hidden = false;
  panel.classList.toggle("fijado", estado.panelPasos.fijado);
  pintarCintaPasos();
  enlazarPanelPasos();
  enlazarDestinoTrabajo();
  panel.querySelectorAll("[data-palabra]").forEach((boton) =>
    boton.addEventListener("click", () => {
      $("buscador-acciones").value = boton.dataset.palabra;
      pintarResultadosPasos(boton.dataset.palabra);
      $("buscador-acciones").focus();
    }));
  $("anuncio-pasos").textContent = conDestino.destino &&
      conDestino.destino.duda
    ? "La más probable va destacada. Elige una tarjeta."
    : conDestino.destino && conDestino.destino.banco === "r"
    ? "Eso se hace en el banco R con «" +
      conDestino.destino.titulo + "»."
    : resultados.length
    ? plural(resultados.length, "paso coincide", "pasos coinciden") +
      " con «" + texto.trim() + "». Flecha abajo para elegir y Enter para añadir."
    : "Ningún paso coincide con «" + texto.trim() + "».";
}
function cerrarPanelPasos(elementoFoco) {
  const panel = $("panel-pasos");
  const eraPantalla = panel.classList.contains("pantalla-movil");
  const origenPantalla = eraPantalla && estado.anadirMovil
    ? estado.anadirMovil.origen : null;
  const scrollPantalla = eraPantalla && estado.anadirMovil
    ? estado.anadirMovil.scroll : null;
  if (eraPantalla) {
    /* Muestra vuelve a su sitio de la fila de arriba, antes
       de Ejecutar, antes de vaciar el panel. */
    const selectorMuestra = document.querySelector(".selector-muestra");
    if (selectorMuestra)
      document.querySelector(".fila-buscar")
        .insertBefore(selectorMuestra, $("pastilla-ejecutar"));
    panel.classList.remove("pantalla-movil");
    document.body.classList.remove("anadir-pantalla-movil");
    estado.anadirMovil = null;
  }
  panel.hidden = true;
  panel.innerHTML = "";
  estado.panelPasos.grupo = null;
  estado.panelPasos.buscando = false;
  estado.panelPasos.fijado = false;
  panel.classList.remove("fijado");
  pintarCintaPasos();
  /* El chip que abrio puede haber quedado desconectado al
     repintar la cinta: el foco va a su equivalente vivo. */
  const vivo = controlVivoPasos(elementoFoco || origenPantalla);
  if (eraPantalla && elementoFoco && scrollPantalla !== null)
    window.scrollTo(0, scrollPantalla);
  if (vivo && elementoFoco) vivo.focus();
}
async function anadirDesdePanel(accionId, posicion) {
  if (!estado.panelPasos.fijado) cerrarPanelPasos(null);
  await anadirNodoAccion(accionId, posicion);
  aterrizarPiezaNuevaMovil();
}
$("buscador-acciones").addEventListener("input", (evento) => {
  if (esMovilG82() &&
      !$("panel-pasos").classList.contains("pantalla-movil")) {
    abrirAnadirMovil(null, evento.target.value, $("buscador-acciones"));
    return;
  }
  pintarResultadosPasos(evento.target.value);
});
for (const idAnadir of ["boton-anadir-paso-movil",
    "boton-anadir-paso-final"]) {
  const botonAnadir = $(idAnadir);
  if (botonAnadir) botonAnadir.addEventListener("click", () =>
    abrirAnadirMovil(null, "", botonAnadir));
}
$("boton-ver-pasos").addEventListener("click", (evento) => {
  /* Sin esto, el clic-fuera que cierra el panel lo cerraría
     en el mismo gesto que lo abre. */
  evento.stopPropagation();
  if (esMovilG82()) {
    abrirAnadirMovil(null, "", evento.currentTarget);
    return;
  }
  const primerGrupo = estado.menu && estado.menu[0];
  if (primerGrupo) abrirGrupoPasos(primerGrupo.grupo, true);
  else $("buscador-acciones").focus();
});
$("buscador-acciones").addEventListener("keydown", (evento) => {
  const panel = $("panel-pasos");
  if (evento.key === "ArrowDown" && !panel.hidden) {
    const primera = panel.querySelector("[data-accion]");
    if (primera) { evento.preventDefault(); primera.focus(); }
  } else if (evento.key === "Enter" && !panel.hidden) {
    const botones = panel.querySelectorAll("[data-accion]");
    if (botones.length === 1) {
      evento.preventDefault();
      anadirDesdePanel(botones[0].dataset.accion);
    } else if (botones.length > 1) {
      evento.preventDefault();
      anunciar("Hay varios pasos que coinciden: elige uno con la flecha abajo.");
      botones[0].focus();
    }
  } else if (evento.key === "Escape" && !panel.hidden) {
    evento.preventDefault();
    evento.stopPropagation();
    cerrarPanelPasos($("buscador-acciones"));
  }
});
$("panel-pasos").addEventListener("keydown", (evento) => {
  const panel = $("panel-pasos");
  if (evento.key === "Escape") {
    evento.preventDefault();
    evento.stopPropagation();
    if (panel.classList.contains("pantalla-movil")) {
      cerrarPanelPasos(estado.anadirMovil &&
        estado.anadirMovil.origen);
      return;
    }
    const chip = estado.panelPasos.grupo === "__avanzada"
      ? document.querySelector("[data-zona-avanzada]")
      : estado.panelPasos.grupo
        ? document.querySelector('[data-grupo-pasos="' +
            estado.panelPasos.grupo + '"]')
        : $("buscador-acciones");
    cerrarPanelPasos(chip);
    return;
  }
  if (!["ArrowDown", "ArrowUp", "ArrowRight", "ArrowLeft", "Home", "End"]
      .includes(evento.key)) return;
  const botones = [...panel.querySelectorAll("[data-accion]")];
  const indice = botones.indexOf(document.activeElement);
  if (indice < 0) return;
  evento.preventDefault();
  let destino = indice;
  if (evento.key === "ArrowDown" || evento.key === "ArrowRight")
    destino = Math.min(botones.length - 1, indice + 1);
  else if (evento.key === "ArrowUp" || evento.key === "ArrowLeft")
    destino = Math.max(0, indice - 1);
  else if (evento.key === "Home") destino = 0;
  else if (evento.key === "End") destino = botones.length - 1;
  botones[destino].focus();
});
document.addEventListener("click", (evento) => {
  const panel = $("panel-pasos");
  if (panel.hidden || estado.panelPasos.fijado) return;
  /* La info de un paso se abre encima de la paleta: sus clics (también
     Cerrar y el clic fuera) no cierran la paleta que queda detrás. */
  if (evento.target.closest("dialog")) return;
  /* Al abrir un grupo la cinta se repinta y el chip pulsado queda
     desconectado: ese clic no es «fuera». */
  if (!evento.target.isConnected) return;
  if (panel.contains(evento.target) || $("cinta-pasos").contains(evento.target))
    return;
  /* Abrir la pantalla entera desde «+ Añadir un paso»
     (fuera de la cinta) no es un clic fuera que la cierre. */
  if (panel.classList.contains("pantalla-movil")) return;
  cerrarPanelPasos(null);
});
document.addEventListener("keydown", (evento) => {
  if ((evento.ctrlKey || evento.metaKey) && !evento.altKey &&
      evento.key.toLowerCase() === "k" && estado.etapa === "trabajo" &&
      !document.querySelector("dialog[open]")) {
    evento.preventDefault();
    if (esMovilG82()) {
      abrirAnadirMovil(null, $("buscador-acciones").value,
        $("boton-anadir-paso-movil"));
      return;
    }
    const buscador = $("buscador-acciones");
    buscador.focus();
    buscador.select();
  }
});
$("lienzo-envoltura").addEventListener("dragover", (evento) => {
  evento.preventDefault();
  evento.dataTransfer.dropEffect = "copy";
});
$("lienzo-envoltura").addEventListener("drop", (evento) => {
  evento.preventDefault();
  const accionId = evento.dataTransfer.getData("text/plain");
  if (accionId !== "salida" && !accionDe(accionId)) return;
  const envoltura = $("lienzo-envoltura");
  const rect = envoltura.getBoundingClientRect();
  const zoom = estado.lienzoZoom || 1;
  const x = Math.max(0,
    (evento.clientX - rect.left + envoltura.scrollLeft) / zoom - 110);
  const y = Math.max(0,
    (evento.clientY - rect.top + envoltura.scrollTop) / zoom - 60);
  if (accionId === "salida") anadirNodoSalida({ x, y });
  else anadirDesdePanel(accionId, { x, y });
});

/* Colocación sin tapar: rejilla anclada al flujo, no al
   desplazamiento actual; hueco de 290×265 por ficha vertical
    y dentro del lienzo de 2600×1800. Si todo está lleno,
   cascada predecible. */
function posicionLibre() {
  const nodos = estado.flujo.nodos;
  const baseX = nodos.length ? Math.min(...nodos.map((n) => n.x || 24)) : 24;
  const baseY = nodos.length ? Math.min(...nodos.map((n) => n.y || 24)) : 24;
  const choca = (x, y) => nodos.some((n) =>
    Math.abs((n.x || 0) - x) < 290 && Math.abs((n.y || 0) - y) < 265);
  for (let fila = 0; fila < 8; fila++) {
    for (let columna = 0; columna < 9; columna++) {
      const x = Math.min(baseX + columna * 290, 2600 - 244);
      const y = Math.min(baseY + fila * 265, 1800 - 240);
      if (!choca(x, y)) return { x, y };
    }
  }
  const paso = nodos.length % 8;
  return { x: 24 + paso * 40, y: 24 + paso * 40 };
}
/* La pieza nueva nace pegada a la seleccionada o, sin
   seleccion unica, a la ultima usada; hueco libre alrededor sin
   tapar otra pieza y dentro del lienzo. Sin ancla o sin hueco,
   la rejilla libre de siempre. Nunca se conecta sola.
   la colocacion dice su ancla real y si nacio
   pegada de verdad, para que el mensaje no mienta («pegado a la
   seleccionada» tambien sin seleccion); y la pieza nueva queda
   seleccionada y ultima usada de verdad, asi el siguiente
   anadido ancla en cadena tras ella y no tras la seleccion
   vieja, sin doble marca. */
function anclaNuevaPieza() {
  const seleccionados = (estado.nodosSeleccionados || [])
    .map((id) => nodoDe(id)).filter(Boolean);
  if (seleccionados.length === 1)
    return { nodo: seleccionados[0], origen: "la pieza seleccionada" };
  const activo = typeof document !== "undefined"
    ? document.activeElement : null;
  const enfocado = activo && activo.dataset && activo.dataset.nodo
    ? nodoDe(activo.dataset.nodo) : null;
  if (enfocado)
    return { nodo: enfocado, origen: "la pieza que tenías enfocada" };
  if (estado.panelSeleccion && estado.panelSeleccion.tipo === "nodo") {
    const delPanel = nodoDe(estado.panelSeleccion.id);
    if (delPanel)
      return { nodo: delPanel, origen: "la pieza que estabas mirando" };
  }
  if (estado.ultimoNodoUsadoId) {
    const ultimo = nodoDe(estado.ultimoNodoUsadoId);
    if (ultimo) return { nodo: ultimo, origen: "la última usada" };
  }
  const visibles = estado.flujo.nodos.filter((n) => !n.padre_id);
  return visibles.length
    ? { nodo: visibles[visibles.length - 1],
        origen: "la última pieza del lienzo" }
    : null;
}
function nodoAnclaNuevaPieza() {
  const ancla = anclaNuevaPieza();
  return ancla ? ancla.nodo : null;
}
function colocacionNuevaPieza(posicionDada) {
  if (posicionDada)
    return { x: posicionDada.x, y: posicionDada.y, ancla: null,
      pegada: false, marcada: true };
  const ancla = anclaNuevaPieza();
  if (!ancla) {
    const libre = posicionLibre();
    return { x: libre.x, y: libre.y, ancla: null, pegada: false,
      marcada: false };
  }
  const nodos = estado.flujo.nodos.filter((n) => !n.padre_id);
  const choca = (x, y) => nodos.some((n) =>
    Math.abs((n.x || 0) - x) < 290 && Math.abs((n.y || 0) - y) < 265);
  const ax = ancla.nodo.x || 24, ay = ancla.nodo.y || 24;
  const candidatos = [
    [ax + 290, ay], [ax, ay + 265], [ax + 290, ay + 265],
    [ax + 580, ay], [ax - 290, ay], [ax, ay - 265],
    [ax + 580, ay + 265], [ax + 290, ay - 265], [ax - 290, ay + 265],
  ];
  for (const [x, y] of candidatos) {
    if (x < 0 || y < 0 || x > 2600 - 244 || y > 1800 - 240) continue;
    if (!choca(x, y))
      return { x, y, ancla, pegada: true, marcada: false };
  }
  const libre = posicionLibre();
  return { x: libre.x, y: libre.y, ancla, pegada: false,
    marcada: false };
}
function posicionPegada() {
  const colocacion = colocacionNuevaPieza(null);
  return { x: colocacion.x, y: colocacion.y };
}
/* Texto veraz de donde nacio: pegada a su ancla real con nombre,
   en el hueco que marco la persona al arrastrar, o en un hueco
   libre cuando no habia ancla o hueco pegado. */
function textoColocacionNueva(colocacion, pegadaPalabra) {
  if (colocacion.marcada) return "en el hueco que marcaste";
  if (colocacion.pegada && colocacion.ancla)
    return pegadaPalabra + " a «" +
      nombreNodoVisible(colocacion.ancla.nodo) + "», " +
      colocacion.ancla.origen;
  return "en un hueco libre";
}
/* La nueva es la seleccion y la ultima usada de verdad: una sola
   marca y el siguiente anadido ancla tras ella, en cadena. */
function seleccionarNodoNuevo(nodo) {
  estado.ultimoNodoUsadoId = nodo.id;
  fijarSeleccionNodos([nodo.id]);
  const elemento = document.querySelector(
    '[data-nodo="' + CSS.escape(String(nodo.id)) + '"]');
  if (elemento) elemento.focus();
}
function reenfocarNodoNuevo(nodo) {
  /* Guardar puede repintar el lienzo y tirar el foco a BODY. */
  if (document.activeElement === document.body)
    seleccionarNodoNuevo(nodo);
}
function mostrarNodoNuevo(nodo) {
  const envoltura = $("lienzo-envoltura");
  const zoom = estado.lienzoZoom || 1;
  const x = nodo.x * zoom, y = nodo.y * zoom;
  const visibleX = x >= envoltura.scrollLeft &&
    x + 220 * zoom <= envoltura.scrollLeft + envoltura.clientWidth;
  const visibleY = y >= envoltura.scrollTop &&
    y + 220 * zoom <= envoltura.scrollTop + envoltura.clientHeight;
  if (!visibleX) envoltura.scrollLeft = Math.max(0, x - 24);
  if (!visibleY) envoltura.scrollTop = Math.max(0, y - 24);
}
function parametrosPorDefecto(accion) {
  const parametros = {};
  for (const parametro of accion.parametros || []) {
    if (parametro.por_defecto !== undefined) parametros[parametro.clave] = parametro.por_defecto;
    else if (["columnas", "asignaciones", "seleccion_columnas", "ejemplos",
      "condiciones", "reglas", "claves", "orden", "origenes",
      "reglas_calidad", "cambios", "comprobaciones_datos"]
        .includes(parametro.tipo))
      parametros[parametro.clave] = [];
    else if (parametro.tipo === "si_no") parametros[parametro.clave] = false;
    else if (parametro.tipo === "seleccion" && parametro.opciones &&
      parametro.opciones.length) {
      const primera = parametro.opciones[0];
      parametros[parametro.clave] = typeof primera === "object" ? primera.valor : primera;
    } else parametros[parametro.clave] = "";
  }
  return parametros;
}
async function anadirNodoAccion(accionId, posicionDada) {
  const accion = accionDe(accionId);
  if (!accion) return;
  const caja = cajaAbiertaNodo();
  if (accionId === "repetir_por_cada" && caja) {
    mensaje("mensaje-lienzo",
      "De momento no se puede repetir dentro de otra repetición: " +
      "vuelve al lienzo principal para crear otra caja.", "fallo");
    return;
  }
  if (accionId === "repetir_por_cada") {
    const posicion = colocacionNuevaPieza(posicionDada);
    const nodoCaja = {
      id: nuevoId(), tipo: "repetir", accion: accionId, fuente_id: null,
      nombre: "Repetir por cada cliente",
      parametros: { columna: "", entradas: [{ modo: "repartida", columna: "" }],
        recogida: false, ancho: 640, alto: 380 },
      x: posicion.x, y: posicion.y, padre_id: null,
    };
    estado.flujo.nodos.push(nodoCaja);
    pintarLienzo();
    mostrarNodoNuevo(nodoCaja);
    seleccionarNodoNuevo(nodoCaja);
    await guardarFlujo("Caja «Repetir por cada cliente» creada.");
    reenfocarNodoNuevo(nodoCaja);
    return;
  }
  let posicion = colocacionNuevaPieza(posicionDada);
  if (caja && !posicionDada) {
    const dentro = hijosDe(caja).length;
    posicion = { x: (caja.x || 0) + 28 + (dentro % 2) * 240,
      y: (caja.y || 0) + 96 + Math.floor(dentro / 2) * 150 };
  }
  const nodo = {
    id: nuevoId(), tipo: "accion", accion: accionId, fuente_id: null,
    nombre: accion.nombre, parametros: parametrosPorDefecto(accion),
    x: posicion.x, y: posicion.y, padre_id: caja ? caja.id : null,
  };
  estado.flujo.nodos.push(nodo);
  pintarLienzo();
  mostrarNodoNuevo(nodo);
  seleccionarNodoNuevo(nodo);
  await guardarFlujo(caja
    ? "Paso «" + accion.nombre + "» añadido dentro de «" + caja.nombre + "»."
    : "Paso «" + accion.nombre + "» añadido.");
  reenfocarNodoNuevo(nodo);
}
/* Salida como los demás nodos: clic en la cinta o
   arrastrarla al lienzo crean la misma salida normal, conectable y
   visible en la etapa Salida; una sola creación para las dos vías. */
async function anadirNodoSalida(posicionDada) {
  const posicion = colocacionNuevaPieza(posicionDada);
  const nodoSalida = {
    id: nuevoId(), tipo: "salida", accion: null, fuente_id: null,
    nombre: nombreSalidaLibre(), nombre_propio: false,
    nombre_visible: nombreSalidaLibre(), parametros: {},
    x: posicion.x, y: posicion.y,
  };
  estado.flujo.nodos.push(nodoSalida);
  pintarLienzo();
  mostrarNodoNuevo(nodoSalida);
  seleccionarNodoNuevo(nodoSalida);
  await guardarFlujo("Salida añadida.");
  reenfocarNodoNuevo(nodoSalida);
}
$("boton-anadir-salida").addEventListener("click", () => anadirNodoSalida());
$("boton-anadir-salida").addEventListener("dragstart", (evento) => {
  evento.dataTransfer.setData("text/plain", "salida");
  evento.dataTransfer.effectAllowed = "copy";
});

function clonFlujo() { return JSON.parse(JSON.stringify(estado.flujo)); }
function actualizarBotonesHistorial() {
  const deshacer = $("boton-deshacer");
  const rehacer = $("boton-rehacer");
  const enfocado = document.activeElement;
  deshacer.disabled = estado.indiceHistorial <= 0;
  rehacer.disabled =
    estado.indiceHistorial >= estado.historialFlujo.length - 1;
  // Deshabilitar el botón enfocado manda el foco a BODY: se pasa al
  // otro, o a Historial si los dos se apagan.
  if (enfocado === deshacer && deshacer.disabled)
    (rehacer.disabled ? $("boton-historial-gestos") : rehacer).focus();
  if (enfocado === rehacer && rehacer.disabled)
    (deshacer.disabled ? $("boton-historial-gestos") : deshacer).focus();
}
function reiniciarHistorial() {
  estado.nodosSeleccionados = [];
  estado.historialFlujo = [clonFlujo()];
  estado.etiquetasHistorial = [{ texto: "Como estaba al abrir la mesa",
    nodos: [] }];
  estado.indiceHistorial = 0;
  actualizarBotonesHistorial();
}
/* Nombre del gesto derivado al registrar, comparando la foto
   anterior con la nueva (anadir/conectar/editar/quitar/mover), nunca
   inventado al pintar el historial. */
function etiquetaGesto(anterior, actual, textoExito) {
  const antes = new Map((anterior.nodos || []).map((n) => [n.id, n]));
  const ahora = new Map((actual.nodos || []).map((n) => [n.id, n]));
  const nombre = (nodo) => "«" + (nodo.nombre_visible || nodo.nombre) + "»";
  const partes = [];
  const tocados = [];
  for (const nodo of actual.nodos || []) {
    if (!antes.has(nodo.id)) {
      partes.push("Añadiste " + nombre(nodo)); tocados.push(nodo.id);
    }
  }
  for (const nodo of anterior.nodos || []) {
    if (!ahora.has(nodo.id)) {
      partes.push("Quitaste " + nombre(nodo)); tocados.push(nodo.id);
    }
  }
  const claveConexion = (c) => [c.origen_id, c.destino_id, c.salida,
    c.puerto].join("|");
  const conexionesAntes = new Map((anterior.conexiones || [])
    .map((c) => [claveConexion(c), c]));
  const conexionesAhora = new Map((actual.conexiones || [])
    .map((c) => [claveConexion(c), c]));
  const nombreId = (id) => {
    const nodo = ahora.get(id) || antes.get(id);
    return nodo ? nombre(nodo) : "una pieza";
  };
  for (const [clave, conexion] of conexionesAhora) {
    if (!conexionesAntes.has(clave)) {
      partes.push("Conectaste " + nombreId(conexion.origen_id) + " con " +
        nombreId(conexion.destino_id) +
        (conexion.salida === "error" ? " por la salida de error" : ""));
      tocados.push(conexion.origen_id, conexion.destino_id);
    }
  }
  for (const [clave, conexion] of conexionesAntes) {
    if (!conexionesAhora.has(clave)) {
      partes.push("Quitaste la conexión de " +
        nombreId(conexion.origen_id) + " a " +
        nombreId(conexion.destino_id));
      tocados.push(conexion.origen_id, conexion.destino_id);
    }
  }
  for (const nodo of actual.nodos || []) {
    const previo = antes.get(nodo.id);
    if (!previo) continue;
    const sinPosicion = (n) => {
      const copia = { ...n }; delete copia.x; delete copia.y;
      return JSON.stringify(copia);
    };
    if (sinPosicion(previo) !== sinPosicion(nodo)) {
      if (!partes.some((parte) => parte.includes(nombre(nodo)))) {
        partes.push("Cambiaste " + nombre(nodo)); tocados.push(nodo.id);
      }
    } else if (previo.x !== nodo.x || previo.y !== nodo.y) {
      partes.push("Moviste " + nombre(nodo)); tocados.push(nodo.id);
    }
  }
  if (!partes.length) {
    const pista = primeraFrase(textoExito);
    partes.push(pista || "Cambio en la mesa");
  }
  return { texto: partes.join("; ") + ".",
    nodos: [...new Set(tocados)] };
}
function empujarHistorial(textoExito) {
  const actual = clonFlujo();
  const ultimo = estado.historialFlujo[estado.indiceHistorial];
  if (ultimo && JSON.stringify(ultimo) === JSON.stringify(actual)) return;
  const etiqueta = etiquetaGesto(ultimo || { nodos: [], conexiones: [] },
    actual, textoExito);
  estado.historialFlujo = estado.historialFlujo.slice(0, estado.indiceHistorial + 1);
  estado.etiquetasHistorial =
    estado.etiquetasHistorial.slice(0, estado.indiceHistorial + 1);
  estado.historialFlujo.push(actual);
  estado.etiquetasHistorial.push(etiqueta);
  if (estado.historialFlujo.length > 50) {
    estado.historialFlujo.shift();
    estado.etiquetasHistorial.shift();
  }
  estado.indiceHistorial = estado.historialFlujo.length - 1;
  actualizarBotonesHistorial();
}
async function guardarFlujo(textoExito, registrar, mensajeId, automatico) {
  const destinoMensaje = mensajeId || "mensaje-lienzo";
  /* Guardado automático (arrastrar o flechas): repintar el lienzo
     recrea el nodo y el foco caía a BODY; se recuerda dónde estaba
     para devolverlo solo si se perdió, nunca robarlo a otro
     control al que la persona ya se hubiera ido. */
  const focoNodoId = automatico && document.activeElement &&
    document.activeElement.dataset
    ? document.activeElement.dataset.nodo : null;
  try {
    const respuesta = await apiJson("/api/proyectos/" +
      encodeURIComponent(estado.proyectoId) + "/flujo",
      "PUT", { nodos: estado.flujo.nodos, conexiones: estado.flujo.conexiones });
    if (respuesta && respuesta.avisos_migracion)
      pintarAvisosMigracion(respuesta.avisos_migracion);
    if (respuesta && "sugerencia_repetir" in respuesta)
      estado.flujo.sugerencia_repetir = respuesta.sugerencia_repetir;
    if (respuesta && respuesta.ejecucion) aplicarEjecucion(respuesta.ejecucion, false);
    if (respuesta && Array.isArray(respuesta.nodos)) {
      const frescos = new Map(respuesta.nodos.map((n) => [n.id, n]));
      for (const nodo of estado.flujo.nodos) {
        const fresco = frescos.get(nodo.id);
        if (fresco) {
          nodo.nombre_propio = fresco.nombre_propio;
          nodo.nombre_visible = fresco.nombre_visible;
          /* La cuarentena la resuelve el servidor al guardar
             (aprobar la huella la levanta): la vista local se pone
             al día con lo guardado, o al reabrir el editor el aviso
             viejo volvía aunque ya estuviera aprobado. */
          if (nodo.accion === "mi_codigo_python" && fresco.parametros) {
            nodo.parametros = nodo.parametros || {};
            nodo.parametros.codigo_importado_sin_aprobar =
              Boolean(fresco.parametros.codigo_importado_sin_aprobar);
            nodo.parametros.huella_codigo_importado =
              fresco.parametros.huella_codigo_importado;
            nodo.parametros.huellas_codigo_aprobadas =
              fresco.parametros.huellas_codigo_aprobadas || [];
            delete nodo.parametros.aprobar_codigo_huella;
          }
        }
      }
      if (estado.etapa === "trabajo") pintarLienzo();
    }
    estado.guardadoEn = new Date();
    if (registrar !== false) empujarHistorial(textoExito);
    pintarFranja();
    if (textoExito) mensaje(destinoMensaje, textoExito, "exito");
    else if (automatico) avisoGuardadoAutomatico(destinoMensaje);
    if (focoNodoId && document.activeElement === document.body) {
      const nodoFoco = document.querySelector(
        '[data-nodo="' + CSS.escape(String(focoNodoId)) + '"]');
      if (nodoFoco) nodoFoco.focus({ preventScroll: true });
    }
    return true;
  } catch (error) {
    mensaje(destinoMensaje, error.message + " Se ha recargado el flujo guardado.", "fallo");
    try {
      estado.flujo = await api("/api/proyectos/" +
        encodeURIComponent(estado.proyectoId) + "/flujo");
      reiniciarHistorial();
      pintarLienzo();
    } catch (segundo) { /* el mensaje ya explica el fallo */ }
    return false;
  }
}
/* Tras deshacer/rehacer/volver,
   el foco queda vivo. Repintar recrea nodos y tarjetas: si el
   control enfocado desaparecio (o quedo oculto con el panel), el
   foco vuelve al mismo nodo si sigue en la mesa o a la pastilla
   (Deshacer/Rehacer/Historial), nunca a BODY. Con una capa modal
   abierta (historial de gestos) manda la capa, no se roba. */
function rescatarFocoTrasHistorial(focoNodoId) {
  if (document.querySelector("dialog:modal")) return;
  const activo = document.activeElement;
  if (activo && activo !== document.body && activo.isConnected &&
      !activo.disabled && activo.getClientRects().length) return;
  if (focoNodoId && nodoDe(focoNodoId)) {
    const elemento = document.querySelector(
      '[data-nodo="' + CSS.escape(String(focoNodoId)) + '"]');
    if (elemento && elemento.getClientRects().length) {
      elemento.focus({ preventScroll: true });
      return;
    }
  }
  const destino = [$("boton-deshacer"), $("boton-rehacer"),
    $("boton-historial-gestos"), $("boton-ejecutar")]
    .find((boton) => boton && !boton.disabled &&
      boton.getClientRects().length);
  if (destino) destino.focus({ preventScroll: true });
}
async function viajarHistorialA(destino, texto) {
  if (destino < 0 || destino >= estado.historialFlujo.length ||
      destino === estado.indiceHistorial) return false;
  const flujoAnterior = estado.flujo;
  const activo = document.activeElement;
  const focoNodoId = activo && activo.dataset && activo.dataset.nodo
    ? activo.dataset.nodo : null;
  estado.indiceHistorial = destino;
  estado.flujo = JSON.parse(JSON.stringify(estado.historialFlujo[destino]));
  estado.conexionSeleccionada = null;
  estado.nodosSeleccionados = [];
  /* Un menu abierto de un paso que ya no esta no queda fantasma. */
  if (typeof cerrarMenuContextual === "function") cerrarMenuContextual();
  actualizarBotonesHistorial();
  /* Antes de guardar y repintar: si el paso del panel desaparecio
     en este viaje, la seleccion pasa a uno existente (o a sin
     seleccion) y el panel se repinta ya, sin barra fantasma ni
     distintivo contradictorio mientras se guarda. */
  sanearSeleccionPanelTrasFlujo(flujoAnterior);
  pintarLienzo();
  pintarEstadoPastilla();
  rescatarFocoTrasHistorial(focoNodoId);
  if (await guardarFlujo(texto, false)) invalidarPanelTrasFlujo();
  else {
    /* Guardar fallo y el flujo se recargo del servidor: la
       seleccion se sanea contra ese flujo y el panel carga lo
       que ensena, sin quedarse cargando para siempre. */
    sanearSeleccionPanelTrasFlujo(flujoAnterior);
    pintarLienzo();
    if (estado.panelSeleccion && estado.panelSeleccion.tipo === "nodo")
      cargarDatosPanel({ conservarConsulta: true }).catch(() => {});
  }
  pintarEstadoPastilla();
  rescatarFocoTrasHistorial(focoNodoId);
  return true;
}
async function viajarHistorial(delta) {
  await viajarHistorialA(estado.indiceHistorial + delta,
    delta < 0 ? "Deshecho." : "Rehecho.");
}
/* Historial de gestos: ahora/antes/despues en llano, vuelta
   a un punto que se aplica y se puede rehacer. Distinto del
   historial del proyecto, que no se toca. */
let focoRetornoHistorialGestos = null;
let nodoSenaladoHistorial = null;
function pintarHistorialGestos() {
  const lista = $("lista-gestos");
  const senalado = nodoSenaladoHistorial;
  let haySenalado = false;
  const filas = [];
  for (let indice = estado.historialFlujo.length - 1; indice >= 0;
       indice -= 1) {
    const etiqueta = estado.etiquetasHistorial[indice] ||
      { texto: "Cambio en la mesa.", nodos: [] };
    const esAhora = indice === estado.indiceHistorial;
    const cuando = esAhora ? "Ahora"
      : indice < estado.indiceHistorial ? "Antes" : "Después";
    const toca = senalado && (etiqueta.nodos || []).includes(senalado.id);
    if (toca) haySenalado = true;
    filas.push('<li class="' + (esAhora ? "ahora" : "") +
      (toca ? " senalado" : "") + '" tabindex="-1" data-gesto="' +
      indice + '"><span class="cuando-gesto">' + cuando + "</span>" +
      '<span class="texto-gesto">' + escapar(etiqueta.texto) +
      (toca ? " (toca «" + escapar(senalado.nombre) + "»)" : "") +
      "</span>" +
      (esAhora
        ? '<button type="button" class="boton secundario" disabled>Estás aquí</button>'
        : '<button type="button" class="boton secundario" ' +
          'data-volver-gesto="' + indice + '">Volver aquí</button>') +
      "</li>");
  }
  lista.innerHTML = filas.join("");
  const nota = $("historial-gestos-senalado");
  if (senalado && !haySenalado) {
    nota.textContent = "Todavía no hay gestos de «" + senalado.nombre +
      "» en esta sesión: el historial de gestos empieza al abrir la mesa.";
    nota.hidden = false;
  } else if (senalado) {
    nota.textContent = "Señalados los gestos que tocan «" +
      senalado.nombre + "».";
    nota.hidden = false;
  } else nota.hidden = true;
  lista.querySelectorAll("[data-volver-gesto]").forEach((boton) =>
    boton.addEventListener("click", async () => {
      const destino = Number(boton.dataset.volverGesto);
      const etiqueta = estado.etiquetasHistorial[destino];
      if (await viajarHistorialA(destino,
          "Has vuelto a: " + (etiqueta ? etiqueta.texto : "ese punto") +
          " Puedes rehacer el camino con Rehacer o desde este historial.")) {
        pintarHistorialGestos();
        const ahora = lista.querySelector("li.ahora");
        if (ahora) ahora.focus({ preventScroll: true });
      }
    }));
}
