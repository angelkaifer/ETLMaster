"use strict";
/* en estrecho la lista en columna manda al entrar en
   Salida (orden de flujo numerado, estado en palabra, «Recibe
   de / Envía a» y acciones en la tarjeta) y el lienzo queda a
   un gesto con la misma construccion y la misma seleccionada;
   dentro de la visita el gesto a lienzo se respeta. La paleta
   se recoloca tras las familias en estrecho para desplegarse
   sobre la columna, y vuelve a su sitio en PC. Sin boton
   Comparar inventado: las familias y cuentas son las reales. */
function aplicarVistaBancoG83() {
  const estrecho = esEstrechoG83();
  const seccion = $("seccion-banco");
  if (seccion) seccion.classList.toggle("lista",
    estrecho && estado.bancoListaVisible);
  const botonLista = $("banco-ver-lista");
  if (botonLista) botonLista.setAttribute("aria-pressed",
    String(estado.bancoListaVisible));
  const botonLienzo = $("banco-ver-lienzo");
  if (botonLienzo) botonLienzo.setAttribute("aria-pressed",
    String(!estado.bancoListaVisible));
  const paleta = document.querySelector(".banco-paleta-envoltura");
  const zona = $("banco-zona");
  const lista = $("lista-pasos-banco");
  if (paleta && zona && lista) {
    if (estrecho && paleta.parentElement !== lista.parentElement)
      lista.parentElement.insertBefore(paleta, lista);
    else if (!estrecho && paleta.parentElement !== zona)
      zona.insertBefore(paleta, zona.firstChild);
  }
}
/* Ajustes en estrecho: el acordeon de temas va antes que
   Dependencias y extras/copia en el DOM, no solo en el ojo
   (antes el Tab saltaba de «Hacer copia ahora» de vuelta
   arriba a «Tema» y el lector leia Dependencias antes que
   los temas que se ven primero). En ancho vuelve a su sitio
   de siempre, tras la zona de ayuda: el orden PC no cambia.
   Guardar/Descartar no se mueven de junto al titulo.
   Si el foco estaba dentro de lo movido, se conserva. */
function ordenarAjustesG83() {
  const acordeon = $("acordeon-ajustes");
  const zona = $("lista-ajustes-superior");
  if (!acordeon || !zona || acordeon.parentElement !==
      zona.parentElement) return;
  const hijos = [...zona.parentElement.children];
  const acordeonAntes = hijos.indexOf(acordeon) <
    hijos.indexOf(zona);
  if (esEstrechoG83() === acordeonAntes) return;
  const foco = document.activeElement;
  const focoDentro = foco && acordeon.contains(foco);
  if (esEstrechoG83())
    zona.parentElement.insertBefore(acordeon, zona);
  else
    zona.parentElement.insertBefore(acordeon,
      zona.nextElementSibling);
  if (focoDentro && document.activeElement !== foco)
    foco.focus({ preventScroll: true });
}
ordenarAjustesG83();
function verVistaBanco(lista) {
  estado.bancoListaVisible = lista;
  aplicarVistaBancoG83();
  pintarListaBanco();
  if (!lista) pintarCablesBanco();
}
$("banco-ver-lista").addEventListener("click", () => verVistaBanco(true));
$("banco-ver-lienzo").addEventListener("click", () => verVistaBanco(false));
/* Cruzar el corte en caliente (girar, redimensionar, ventana
   partida): manda la vista del ancho nuevo, una sola. En
   estrecho la lista en columna; en ancho, el lienzo. Antes
   el cruce dejaba lista y lienzo visibles a la vez o el
   lienzo mandando en movil hasta re-entrar en Salida. La
   construccion y la seleccionada se conservan; dentro de la
   visita el gesto a la otra vista se sigue respetando. */
window.matchMedia("(max-width: 760px)")
  .addEventListener("change", () => {
    const estrecho = esEstrechoG83();
    const foco = document.activeElement;
    const focoEnLista = foco && $("lista-pasos-banco") &&
      $("lista-pasos-banco").contains(foco);
    const focoEnLienzo = foco && $("banco-zona") &&
      $("banco-zona").contains(foco);
    estado.bancoListaVisible = estrecho;
    aplicarVistaBancoG83();
    pintarListaBanco();
    if (!estrecho) pintarCablesBanco();
    if (estrecho && focoEnLienzo) {
      const fila = document.querySelector(
        '[data-lista-banco="' +
        CSS.escape(String(estado.bancoSeleccionada || "")) +
        '"] button') ||
        document.querySelector("[data-lista-banco] button");
      if (fila) fila.focus({ preventScroll: true });
    } else if (!estrecho && focoEnLista) {
      $("banco-ver-lista").focus({ preventScroll: true });
    }
    ordenarAjustesG83();
  });
$("banco-plegar-paleta").addEventListener("click", () => {
  recogerPaletaBanco($("banco-plegar-paleta").getAttribute("aria-expanded") === "true");
});
/* Buscador de piezas de arriba: filtra y despliega la paleta;
   Escape limpia y la recoge, sin tocar la ventana de datos. */
$("banco-buscador-piezas").addEventListener("input", () => {
  if ($("banco-buscador-piezas").value.trim()) recogerPaletaBanco(false);
  pintarBanco();
  buscarDestinoIntencionBanco();
});
$("banco-buscador-piezas").addEventListener("search", () => {
  pintarBanco();
  buscarDestinoIntencionBanco();
});
$("banco-buscador-piezas").addEventListener("keydown", (evento) => {
  if (evento.key !== "Escape") return;
  evento.stopPropagation();
  $("banco-buscador-piezas").value = "";
  recogerPaletaBanco(true);
  pintarBanco();
  buscarDestinoIntencionBanco();
});
/* Clic fuera de la paleta desplegada la recoge (como el panel de
   pasos de Trabajo); la ventana de datos no se toca. */
document.addEventListener("keydown", (evento) => {
  if (evento.key !== "Escape" || !estado.bancoPaletaAbierta) return;
  if (!evento.target.closest ||
      !evento.target.closest("#seccion-banco")) return;
  if (document.querySelector("dialog[open]")) return;
  evento.stopPropagation();
  const familia = estado.bancoFamiliaPaleta;
  recogerPaletaBanco(true);
  const chip = $("banco-grupos-piezas").querySelector(
    '[data-banco-grupo="' + CSS.escape(familia || "") + '"]');
  if (chip) chip.focus();
});
document.addEventListener("click", (evento) => {
  if (!estado.bancoPaletaAbierta || !evento.target.isConnected) return;
  if (evento.target.closest(
      "#banco-paleta, #banco-grupos-piezas, #banco-buscador-piezas")) return;
  recogerPaletaBanco(true);
});document.addEventListener("keydown", (evento) => {
  if (evento.key === "Escape" && estado.bancoConectandoLista) {
    estado.bancoConectandoLista = null;
    pintarListaBanco();
    $("anuncio-lista-banco").textContent = "Conexión cancelada.";
    $("banco-ver-lista").focus();
  }
});
/* Colocación pegada con la altura real de cada ficha: una ficha en error o al día lleva nombre,
   subtexto, estado, cuentas y «→ Conectar»
   en su flujo y mide ~300 px, no los 150 de la rejilla vieja, que
   ponía la nueva encima de la vecina y tapaba su «→ Conectar».
   Cada ficha ocupa su rectángulo medido en el DOM y la nueva
   reserva además la altura que tendrá cuando crezca (cuentas +
   Conectar + distintivos), para que ni al ejecutar se
   solape con ninguna vecina ni tape su Conectar. */
const MARGEN_PIEZAS_BANCO = 24;
function altoReservadoPiezaBanco(nombre) {
  /* Nombre y subtexto largos envuelven: cada línea de más suma. */
  const lineas = Math.max(1, Math.ceil(String(nombre || "").length / 20));
  return 340 + (lineas - 1) * 24;
}
function rectangulosBanco() {
  const piezas = (estado.banco && estado.banco.piezas) || [];
  return piezas.map((pieza) => {
    const rect = rectanguloPiezaBanco(pieza);
    return { id: pieza.id, x: rect.x, y: rect.y,
      ancho: Math.max(rect.ancho, 205),
      alto: Math.max(rect.alto,
        altoReservadoPiezaBanco(pieza.nombre)) };
  });
}
function huecoLibreBanco(x, y, ancho, alto, rects) {
  /* Entera dentro del margen: ni pegada al borde derecho ni
     al inferior del lienzo, donde el puerto quedaba fuera. */
  if (x < 0 || y < 0 ||
      x + ancho + MARGEN_PIEZAS_BANCO > 1600 ||
      y + alto + MARGEN_PIEZAS_BANCO > 1000)
    return false;
  return !(rects || rectangulosBanco()).some((rect) =>
    x < rect.x + rect.ancho + MARGEN_PIEZAS_BANCO &&
    x + ancho + MARGEN_PIEZAS_BANCO > rect.x &&
    y < rect.y + rect.alto + MARGEN_PIEZAS_BANCO &&
    y + alto + MARGEN_PIEZAS_BANCO > rect.y);
}
function posicionLibreBanco(ancho, alto, cercaDe) {
  const rects = rectangulosBanco();
  const baseX = rects.length
    ? Math.min(...rects.map((rect) => rect.x)) : 24;
  const baseY = rects.length
    ? Math.min(...rects.map((rect) => rect.y)) : 24;
  const xs = new Set([24, baseX]);
  const ys = new Set([24, baseY]);
  for (const rect of rects) {
    xs.add(rect.x);
    xs.add(rect.x + rect.ancho + MARGEN_PIEZAS_BANCO);
    ys.add(rect.y);
    ys.add(rect.y + rect.alto + MARGEN_PIEZAS_BANCO);
  }
  const candidatos = [];
  for (const x of xs) for (const y of ys) candidatos.push({ x, y });
  const ancla = cercaDe || { x: baseX, y: baseY };
  candidatos.sort((a, b) =>
    (Math.abs(a.y - ancla.y) + Math.abs(a.x - ancla.x)) -
    (Math.abs(b.y - ancla.y) + Math.abs(b.x - ancla.x)));
  for (const candidato of candidatos)
    if (huecoLibreBanco(candidato.x, candidato.y, ancho, alto, rects))
      return candidato;
  /* Barrido fino por si los bordes no dejan hueco: el primero
     libre en orden de lectura, contando alturas reales. */
  for (let y = 24; y + alto <= 1000; y += 20)
    for (let x = 24; x + ancho <= 1600; x += 20)
      if (huecoLibreBanco(x, y, ancho, alto, rects)) return { x, y };
  const paso = rects.length % 8;
  return { x: 24 + paso * 40, y: 24 + paso * 40 };
}
/* La pieza nueva nace pegada a la elegida (o a la última de la
   mesa): a su derecha o debajo contando la altura real de esa
   ficha —error, cuentas, Enviar y Conectar incluidos— y sin
   solapar ninguna otra ni tapar su «→ Conectar». */
function posicionNuevaPiezaBanco(nombre) {
  const piezas = (estado.banco && estado.banco.piezas) || [];
  const ancho = estado.bancoEnfoque ? 225 : 205;
  const alto = altoReservadoPiezaBanco(nombre);
  const elegida = (estado.bancoSeleccionada
    ? bancoPieza(estado.bancoSeleccionada) : null) ||
    piezas[piezas.length - 1] || null;
  if (elegida) {
    const rects = rectangulosBanco();
    const rect = rects.find((item) => item.id === elegida.id) ||
      rectanguloPiezaBanco(elegida);
    const derecha = rect.x + rect.ancho + MARGEN_PIEZAS_BANCO;
    const debajo = rect.y + rect.alto + MARGEN_PIEZAS_BANCO;
    const candidatos = [
      { x: derecha, y: rect.y },
      { x: rect.x, y: debajo },
      { x: derecha, y: debajo },
      { x: rect.x - ancho - MARGEN_PIEZAS_BANCO, y: rect.y },
      { x: rect.x, y: rect.y - alto - MARGEN_PIEZAS_BANCO },
    ];
    for (const candidato of candidatos)
      if (huecoLibreBanco(candidato.x, candidato.y, ancho, alto, rects))
        return candidato;
    return posicionLibreBanco(ancho, alto, rect);
  }
  return posicionLibreBanco(ancho, alto, null);
}
/* Soltar arrastrando: cae donde se suelta salvo que
   ahí tape otra ficha; entonces se aparta al hueco libre más
   cercano, contando alturas reales, sin tapar ningún Conectar. */
function posicionSueltaBanco(posicion, nombre) {
  const ancho = estado.bancoEnfoque ? 225 : 205;
  const alto = altoReservadoPiezaBanco(nombre);
  const x = Math.min(Math.max(0, posicion.x),
    1600 - ancho - MARGEN_PIEZAS_BANCO);
  const y = Math.min(Math.max(0, posicion.y),
    1000 - alto - MARGEN_PIEZAS_BANCO);
  if (huecoLibreBanco(x, y, ancho, alto)) return { x, y };
  return posicionLibreBanco(ancho, alto, { x, y });
}
/* Encuadre de la pieza nueva: si queda fuera de la zona
   visible del lienzo, la vista se desplaza hasta enseñarla entera
   con margen, contando el zoom. Si ya se ve, no se mueve nada. */
function encuadrarPiezaBanco(pieza) {
  /* Con la mesa en columna, la pieza añadida o cargada
     aterriza en su tarjeta de la lista, seleccionada y a la
     vista, en vez de encuadrar un lienzo oculto. */
  if (esEstrechoG83() && estado.bancoListaVisible) {
    /* La paleta se recoge al aterrizar: elegida la pieza, la
       mesa manda y su fila no queda tras la paleta abierta.
       El desplazamiento es instantaneo y se repite tras el
       repintado asincrono (mensaje e inspeccion cambian
       alturas encima): con el suave de la pagina la fila
       nacia seleccionada fuera de pantalla. El foco va a su
       primera accion, sin mover la vista otra vez. */
    recogerPaletaBanco(true);
    pintarListaBanco();
    const aterrizar = () => {
      const fila = document.querySelector(
        '[data-lista-banco="' + CSS.escape(pieza.id) + '"]');
      if (fila) fila.scrollIntoView(
        { block: "center", behavior: "instant" });
      return fila;
    };
    const fila = aterrizar();
    const accion = fila && fila.querySelector("button");
    if (accion) accion.focus({ preventScroll: true });
    requestAnimationFrame(aterrizar);
    setTimeout(() => {
      if (estado.bancoSeleccionada === pieza.id &&
          esEstrechoG83() && estado.bancoListaVisible)
        aterrizar();
    }, 450);
    return;
  }
  const envoltura = $("banco-envoltura");
  const rect = rectanguloPiezaBanco(pieza);
  const zoom = estado.bancoZoom || 1;
  const izquierda = rect.x * zoom, arriba = rect.y * zoom;
  const derecha = (rect.x + rect.ancho) * zoom;
  const abajo = (rect.y + rect.alto) * zoom;
  /* Entera con margen: a la derecha/abajo se desplaza lo
     justo para que quepa la ficha completa, no solo su inicio. */
  if (derecha > envoltura.scrollLeft + envoltura.clientWidth - 16)
    envoltura.scrollLeft = Math.max(0,
      derecha - envoltura.clientWidth + 24);
  else if (izquierda < envoltura.scrollLeft + 16)
    envoltura.scrollLeft = Math.max(0, izquierda - 24);
  if (abajo > envoltura.scrollTop + envoltura.clientHeight - 16)
    envoltura.scrollTop = Math.max(0,
      abajo - envoltura.clientHeight + 24);
  else if (arriba < envoltura.scrollTop + 16)
    envoltura.scrollTop = Math.max(0, arriba - 24);
}
/* Pieza nueva sin guardar: vive en la mesa
   como borrador local, con sus cables locales, y no viaja al
   proyecto hasta aplicar el paso completo en su editor. Cancelar
   el editor la deja en la mesa sin guardar; recargar tampoco la
   deja guardada. Quitarla es «Quitar pieza» o Suprimir. */
function borradoresBancoLocales() {
  const piezas = ((estado.banco && estado.banco.piezas) || [])
    .filter((pieza) => pieza.sin_guardar);
  const ids = new Set(piezas.map((pieza) => pieza.id));
  const cables = ((estado.banco && estado.banco.cables) || [])
    .filter((cable) => ids.has(cable.origen_id) || ids.has(cable.destino_id));
  return { piezas, cables };
}
function reinsertarBorradoresBanco(banco, borradores) {
  if (!banco || !borradores || !borradores.piezas.length) return banco;
  const ids = new Set((banco.piezas || []).map((pieza) => pieza.id));
  banco.piezas = [...(banco.piezas || []),
    ...borradores.piezas.filter((pieza) => !ids.has(pieza.id))];
  const cablesIds = new Set((banco.cables || []).map((cable) => cable.id));
  banco.cables = [...(banco.cables || []),
    ...borradores.cables.filter((cable) => !cablesIds.has(cable.id) &&
      (ids.has(cable.origen_id) ||
        borradores.piezas.some((pieza) => pieza.id === cable.origen_id)) &&
      (ids.has(cable.destino_id) ||
        borradores.piezas.some((pieza) => pieza.id === cable.destino_id)))];
  return banco;
}
function retirarBorradorBanco(piezaId) {
  if (!estado.banco) return;
  estado.banco.piezas = (estado.banco.piezas || [])
    .filter((pieza) => pieza.id !== piezaId);
  estado.banco.cables = (estado.banco.cables || [])
    .filter((cable) => cable.origen_id !== piezaId &&
      cable.destino_id !== piezaId);
  if (estado.bancoSeleccionada === piezaId)
    estado.bancoSeleccionada = null;
  if (estado.bancoConectandoDesde === piezaId)
    estado.bancoConectandoDesde = null;
}
async function anadirPiezaBanco(tipo, posicion) {
  if (!estado.banco || bancoBloqueadoSinR()) return;
  if (tipo === "elegir_tabla") {
    /* La tabla entra eligiendo su salida en la paleta de su
       familia, nunca la primera puesta en silencio. */
    abrirElegirTablaBanco();
    return;
  }
  const catalogo = bancoCatalogo(tipo);
  const parametros = {};
  let nombre = catalogo.titulo || tipo;
  for (const campo of catalogo.campos || []) {
    if (campo.defecto !== null && campo.defecto !== undefined &&
        !(Array.isArray(campo.defecto) && !campo.defecto.length))
      parametros[campo.clave] = campo.defecto;
  }
  if (tipo === "filtrar") parametros.operador = "igual";
  if (tipo === "agrupar_resumir") parametros.medida = "media";
  if (tipo === "grafico") {
    parametros.tipo_grafico = "barras";
    parametros.piramide_en = "conteo";
    parametros.orden_tramos = "como_llegan";
  }
  if (tipo === "texto_huecos") parametros.plantilla = "subió un {x} %";
  if (tipo === "contingencia") { parametros.metodo = "auto"; parametros.semilla = "20261213"; }
  if (tipo === "comparar_grupos") parametros.semilla = "20261213";
  if (tipo === "correlacion") { parametros.metodo = "ambos"; parametros.semilla = "20261213"; }
  if (tipo === "regresion") { parametros.columnas_predictoras = []; parametros.semilla = "20261213"; }
  if (tipo === "serie_temporal") {
    parametros.periodo_estacional = "12"; parametros.pasos_prevision = "3";
    parametros.ventana_media_movil = "0"; parametros.semilla = "20261213";
  }
  if (tipo === "mi_codigo_r") parametros.semilla = "20261213";
  if (tipo === "grafico_investigacion") {
    parametros.tipo_investigacion = "dispersion_recta"; parametros.intervalos = "0";
    parametros.ancho_violin = "igual";
  }
  const donde = posicion
    ? posicionSueltaBanco(posicion, nombre)
    : posicionNuevaPiezaBanco(nombre);
  const pieza = {
    id: nuevoId(), tipo, nombre, parametros,
    x: donde.x, y: donde.y,
    sin_guardar: true,
    titulo: catalogo.titulo || tipo,
    resumen: catalogo.descripcion || "",
    columnas_entrada: [],
    campos_cifra: [],
    codigo_propio: tipo === "mi_codigo_r",
    codigo_tocado: false,
    cuarentena: null,
    dashboard: null,
    estado: { codigo: "sin_configurar", etiqueta: "Sin guardar todavía",
      motivo: "Pieza nueva en la mesa, sin guardar en el proyecto: " +
        "conéctala con un cable, ábrela y aplica el paso completo." },
  };
  estado.banco.piezas = [...(estado.banco.piezas || []), pieza];
  estado.bancoSeleccionada = pieza.id;
  pintarBanco();
  seleccionarPiezaBanco(pieza.id);
  encuadrarPiezaBanco(pieza);
  /* Soltar o añadir una pieza no dispara ningún aviso: queda en la
     mesa, elegida, y su ficha dice su estado. */
}
function puertoCompatibleBanco(origen, destino) {
  const salidas = puertosPiezaBanco(origen).salidas;
  const entradas = puertosPiezaBanco(destino).entradas;
  for (const salida of salidas) {
    const entrada = entradas.find((item) => item.tipo === salida.tipo);
    if (entrada) return { puerto_origen: salida.puerto, puerto_destino: entrada.puerto };
  }
  return null;
}
async function conectarBanco(origenId, destinoId) {
  if (bancoBloqueadoSinR()) return;
  const origen = bancoPieza(origenId);
  const destino = bancoPieza(destinoId);
  estado.bancoConectandoDesde = null;
  estado.bancoConectandoLista = null;
  limpiarAnuncioConexionBanco();
  if (!origen || !destino) { pintarPiezasBanco(); return; }
  if (conexionCreaCiclo(estado.banco.cables, origenId, destinoId)) {
    interrumpirCritico({
      titulo: "✕ Este cable haría un ciclo",
      roto: origenId === destinoId
        ? "«" + origen.nombre + "» se recibiría de sí misma y " +
          "nunca saldría un resultado."
        : "«" + destino.nombre + "» ya llega, pieza a pieza, " +
          "hasta «" + origen.nombre + "»: los datos darían " +
          "vueltas y nunca saldría un resultado.",
      noHecho: "No se ha conectado nada: el banco está como " +
        "estaba y no hay ningún resultado a medias.",
      salir: "Vuelve y conecta «" + origen.nombre + "» a otra " +
        "pieza, o quita antes el cable que cierra el ciclo.",
      focoRetorno: document.querySelector(
        '[data-banco-pieza="' + CSS.escape(String(origenId)) + '"]'),
    });
    pintarPiezasBanco();
    return;
  }
  const puertos = puertoCompatibleBanco(origen, destino);
  if (!puertos) {
    mensaje("mensaje-banco",
      "«" + origen.nombre + "» no produce nada que «" + destino.nombre +
      "» reciba: ese cable no encaja.", "fallo");
    pintarPiezasBanco();
    return;
  }
  /* Como en Trabajo: un cable de tabla pregunta salida correcta o
     incorrecta, y a segundo destino de la misma salida, duplicar
     (copiar, por defecto) o repartir por turnos. Los mismos
     diálogos de Trabajo; cancelar no conecta nada. Cifra, gráfico
     y texto se conectan tal cual, sin pregunta. */
  let salidaCable = "correcta";
  let modoCable = "copiar";
  if (puertos.puerto_destino === "tabla") {
    salidaCable = await new Promise((resolver) => {
      mostrarSelectorSalida(origen, destino,
        window.innerWidth / 2 - 160, window.innerHeight / 2 - 140,
        false, resolver,
        "las filas que la pieza dejó fuera, con su motivo");
    });
    if (!salidaCable) {
      mensaje("mensaje-banco",
        "Conexión cancelada: no se ha conectado nada.", "aviso-msg");
      pintarPiezasBanco();
      return;
    }
    const yaExiste = (estado.banco.cables || []).some((cable) =>
      cable.origen_id === origenId && cable.destino_id === destinoId &&
      cable.puerto_destino === puertos.puerto_destino &&
      (cable.salida || "correcta") === salidaCable);
    if (yaExiste) {
      mensaje("mensaje-banco",
        "Ese cable ya existe entre las dos piezas.", "fallo");
      pintarPiezasBanco();
      return;
    }
    const hermanas = (estado.banco.cables || []).filter((cable) =>
      cable.origen_id === origenId &&
      (cable.salida || "correcta") === salidaCable &&
      cable.puerto_destino === "tabla" &&
      cable.destino_id !== destinoId);
    if (hermanas.length) {
      modoCable = await preguntarDuplicarRepartir(origen, destino);
      if (!modoCable) {
        mensaje("mensaje-banco",
          "Conexión cancelada: no se ha conectado nada.", "aviso-msg");
        pintarPiezasBanco();
        return;
      }
      if (modoCable === "repartir")
        hermanas.forEach((cable) => { cable.modo = "repartir"; });
    }
  }
  estado.banco.cables = [...(estado.banco.cables || []), {
    id: nuevoId(), origen_id: origenId, destino_id: destinoId, ...puertos,
    salida: salidaCable, modo: modoCable,
  }];
  estado.bancoSeleccionada = destinoId;
  if (origen.sin_guardar || destino.sin_guardar) {
    /* Cable local de la pieza nueva: no se guarda nada hasta
       aplicar su paso completo en el editor. */
    pintarBanco();
    seleccionarPiezaBanco(destinoId);
    mensaje("mensaje-banco",
      "Cable puesto en la mesa, sin guardar todavía: abre la pieza " +
      "nueva, complétala y aplica el paso para guardarla con su cable.",
      "aviso-msg");
    return;
  }
  await guardarBanco("Cable conectado (" +
    (salidaCable === "error"
      ? "salida incorrecta, las filas que dejó fuera"
      : "salida correcta, las filas que pasan") +
    (modoCable === "repartir" ? ", repartiendo por turnos" : "") +
    "): los datos que pasan se ven en la ventana de la derecha.");
  seleccionarPiezaBanco(destinoId);
}
async function guardarBanco(mensajeExito, automatico) {
  if (!estado.banco || !estado.proyectoId) return false;
  const borradores = borradoresBancoLocales();
  const idsBorrador = new Set(borradores.piezas.map((pieza) => pieza.id));
  try {
    estado.banco = reinsertarBorradoresBanco(
      await apiJson(bancoUrl(), "PUT", {
        piezas: (estado.banco.piezas || [])
          .filter((pieza) => !pieza.sin_guardar)
          .map((pieza) => ({
            id: pieza.id, tipo: pieza.tipo, nombre: pieza.nombre,
            parametros: pieza.parametros || {}, x: pieza.x, y: pieza.y,
          })),
        cables: (estado.banco.cables || []).filter((cable) =>
          !idsBorrador.has(cable.origen_id) &&
          !idsBorrador.has(cable.destino_id)),
      }), borradores);
    estado.guardadoEn = new Date();
    pintarFranja();
    pintarBanco();
    const avisos = estado.banco.avisos || [];
    if (avisos.length) {
      mensaje("mensaje-banco", avisos.join(" "), "aviso-msg");
      } else if (mensajeExito) mensaje("mensaje-banco", mensajeExito, "exito");
    else if (automatico) avisoGuardadoAutomatico("mensaje-banco");
    /* El panel dice el estado de ahora: tras guardar (añadir tabla,
       aplicar, conectar) se reinspeciona lo seleccionado; si ya no
       esta, el panel vuelve a su texto neutro, sin datos viejos. */
    if (estado.bancoSeleccionada && bancoPieza(estado.bancoSeleccionada)) {
      inspeccionarBanco({ pieza_id: estado.bancoSeleccionada });
    } else if (estado.bancoCableSeleccionado &&
        (estado.banco.cables || []).some(
          (cable) => cable.id === estado.bancoCableSeleccionado)) {
      inspeccionarBanco({ cable_id: estado.bancoCableSeleccionado });
    } else if (estado.bancoSeleccionada || estado.bancoCableSeleccionado) {
      estado.bancoSeleccionada = null;
      estado.bancoCableSeleccionado = null;
      limpiarPanelBanco();
    }
    return true;
  } catch (error) {
    mensaje("mensaje-banco", error.message, "fallo");
    await cargarBanco();
    return false;
  }
}
function programarGuardadoBanco() {
  clearTimeout(bancoGuardadoTemporizador);
  bancoGuardadoTemporizador = setTimeout(async () => {
    const seleccionada = estado.bancoSeleccionada;
    /* Como en Trabajo: repintar la mesa recrea la pieza y el foco
       caía a BODY tras moverla con flechas; se devuelve solo si se
       perdió, nunca se roba a otro control. */
    const focoPiezaId = document.activeElement &&
      document.activeElement.dataset
      ? document.activeElement.dataset.bancoPieza : null;
    if (await guardarBanco(null, true)) {
      if (seleccionada && bancoPieza(seleccionada)) {
        estado.bancoSeleccionada = seleccionada;
        pintarPiezasBanco(); pintarConfigBanco();
        inspeccionarBanco({ pieza_id: seleccionada });
      }
      if (focoPiezaId && document.activeElement === document.body) {
        const piezaFoco = document.querySelector(
          '[data-banco-pieza="' + CSS.escape(String(focoPiezaId)) + '"]');
        if (piezaFoco) piezaFoco.focus({ preventScroll: true });
      }
    }
  }, 450);
}
function empezarArrastrePiezaBanco(evento, elemento, piezaId) {
  if (evento.button !== 0 || evento.target.closest("[data-banco-puerto]")) return;
  /* En modo conectar, pulsar la pieza destino pone el cable: no se
     empieza a arrastrarla ni se abre su editor. */
  if (estado.bancoConectandoDesde &&
      estado.bancoConectandoDesde !== piezaId) return;
  const pieza = bancoPieza(piezaId);
  if (!pieza) return;
  const envoltura = $("banco-envoltura");
  const inicioX = evento.clientX, inicioY = evento.clientY;
  const scrollInicioX = envoltura.scrollLeft;
  const scrollInicioY = envoltura.scrollTop;
  const origenX = Number(pieza.x) || 0, origenY = Number(pieza.y) || 0;
  let movido = false;
  let ultimo = { clientX: inicioX, clientY: inicioY };
  const aplicar = () => {
    /* Lo desplazado por el auto-pan suma al arrastre: la pieza se
       queda bajo el puntero aunque la vista se mueva sola, y la
       vista sube arrastrando al borde. */
    const dx = (ultimo.clientX - inicioX +
      (envoltura.scrollLeft - scrollInicioX)) / estado.bancoZoom;
    const dy = (ultimo.clientY - inicioY +
      (envoltura.scrollTop - scrollInicioY)) / estado.bancoZoom;
    if (Math.abs(dx) + Math.abs(dy) > 4) movido = true;
    if (!movido) return;
    /* Entera dentro del margen también arrastrando: se clava
       contra el borde derecho/inferior del lienzo con el tamaño
       real de la ficha, no con una constante que dejaba el pie
       —y su «→ Conectar»— fuera del lienzo abajo. */
    pieza.x = Math.min(
      1600 - elemento.offsetWidth - MARGEN_PIEZAS_BANCO,
      Math.max(0, origenX + dx));
    pieza.y = Math.min(
      1000 - elemento.offsetHeight - MARGEN_PIEZAS_BANCO,
      Math.max(0, origenY + dy));
    elemento.style.left = pieza.x + "px";
    elemento.style.top = pieza.y + "px";
    pintarCablesBanco();
  };
  const autoPan = crearAutoPan(
    (punto) => { ultimo = punto; aplicar(); }, "banco-envoltura");
  const mover = (ev) => {
    ultimo = { clientX: ev.clientX, clientY: ev.clientY };
    aplicar();
    if (movido) autoPan.actualizar(ev.clientX, ev.clientY);
  };
  const soltar = () => {
    autoPan.parar();
    document.removeEventListener("pointermove", mover);
    document.removeEventListener("pointerup", soltar);
    document.removeEventListener("pointercancel", soltar);
    if (movido) {
      estado.bancoArrastreMovidoEn = Date.now();
      /* Al soltar cerca del borde visible, la vista encuadra la
         ficha entera con margen: no queda cortada por ese borde
         aunque no haya llegado al fondo del lienzo. */
      encuadrarPiezaBanco(pieza);
      programarGuardadoBanco();
    }
  };
  document.addEventListener("pointermove", mover);
  document.addEventListener("pointerup", soltar);
  document.addEventListener("pointercancel", soltar);
}
function empezarConexionBanco(evento, origenId) {
  if (evento.button !== 0) return;
  evento.stopPropagation();
  const inicioX = evento.clientX, inicioY = evento.clientY;
  let arrastrando = false;
  const autoPan = crearAutoPan(() => {}, "banco-envoltura");
  const mover = (ev) => {
    if (Math.hypot(ev.clientX - inicioX, ev.clientY - inicioY) > 8) {
      arrastrando = true;
      autoPan.actualizar(ev.clientX, ev.clientY);
    }
  };
  const soltar = (ev) => {
    autoPan.parar();
    document.removeEventListener("pointermove", mover);
    document.removeEventListener("pointerup", soltar);
    if (!arrastrando) return;
    const destino = document.elementFromPoint(ev.clientX, ev.clientY);
    const tarjeta = destino && destino.closest
      ? destino.closest("[data-banco-pieza]") : null;
    if (tarjeta && tarjeta.dataset.bancoPieza !== origenId) {
      conectarBanco(origenId, tarjeta.dataset.bancoPieza);
    }
  };
  document.addEventListener("pointermove", mover);
  document.addEventListener("pointerup", soltar);
}
async function inspeccionarBanco(consulta, desde) {
  if (!estado.proyectoId) return;
  const tokenInspeccion = ++estado.bancoInspeccionToken;
  const proyectoInspeccion = estado.proyectoId;
  const piezaConsulta = consulta.pieza_id
    ? bancoPieza(consulta.pieza_id) : null;
  if (piezaConsulta && piezaConsulta.sin_guardar) {
    estado.bancoInspeccion = null;
    /* Sin tabla no hay señal de desplazamiento: la de la tabla
       ancha anterior no se queda sobre el aviso sin guardar. */
    $("banco-senal-tabla").hidden = true;
    $("banco-panel-titulo").textContent = "Datos que pasan aquí";
    $("banco-inspeccion").innerHTML =
      '<p class="suave">Pieza nueva sin guardar todavía: no tiene ' +
      "resultado en el proyecto. Conéctala con un cable, ábrela y " +
      "aplica el paso completo para guardarla.</p>";
    return;
  }
  if (consulta.cable_id) {
    const cable = ((estado.banco && estado.banco.cables) || [])
      .find((item) => item.id === consulta.cable_id);
    const origen = cable ? bancoPieza(cable.origen_id) : null;
    const destino = cable ? bancoPieza(cable.destino_id) : null;
    if ((origen && origen.sin_guardar) || (destino && destino.sin_guardar)) {
      estado.bancoInspeccion = null;
      $("banco-senal-tabla").hidden = true;
      $("banco-panel-titulo").textContent = "Datos que pasan aquí";
      $("banco-inspeccion").innerHTML =
        '<p class="suave">Cable de la pieza nueva, sin guardar ' +
        "todavía: los datos se verán al aplicar su paso completo.</p>";
      return;
    }
  }
  const parametros = new URLSearchParams();
  if (consulta.pieza_id) parametros.set("pieza_id", consulta.pieza_id);
  if (consulta.cable_id) parametros.set("cable_id", consulta.cable_id);
  parametros.set("limite", "50");
  parametros.set("desde", String(desde || 0));
  try {
    const datosInspeccion = await api(
      bancoUrl() + "/inspeccion?" + parametros);
    /* Una respuesta de otro momento/proyecto no pinta el panel. */
    if (tokenInspeccion !== estado.bancoInspeccionToken ||
        proyectoInspeccion !== estado.proyectoId) return;
    estado.bancoInspeccion = datosInspeccion;
    pintarInspeccionBanco(consulta);
  } catch (error) {
    if (tokenInspeccion === estado.bancoInspeccionToken &&
        proyectoInspeccion === estado.proyectoId)
      mensaje("mensaje-banco", error.message, "fallo");
  }
}
function etiquetaCifraBanco(campo) {
  const etiquetas = {
    suma_resultados: "Suma de los resultados", grupos: "Grupos",
    ruido: "Filas de ruido", proporcion_ruido: "Proporción de ruido",
    hojas: "Hojas del árbol", divisiones: "Preguntas del árbol",
    acierto_fuera_muestra: "Acierto en filas guardadas",
    rmse_fuera_muestra: "Error típico en filas guardadas",
    filas_usadas: "Filas usadas", diferencia: "Diferencia de medias",
    diferencia_porcentual: "Diferencia (%)", intervalo_min: "Intervalo, mínimo",
    intervalo_max: "Intervalo, máximo", p_valor: "Valor p",
    p_valor_mann_whitney: "Valor p (Mann-Whitney)",
    shapiro_a: "Shapiro, primer grupo", shapiro_b: "Shapiro, segundo grupo",
    diferencia_medianas: "Diferencia de medianas",
    tamano_efecto_d: "Tamaño del efecto (d de Cohen)",
    tamano_efecto_g: "Tamaño del efecto (g de Hedges)",
    media: "Media", mediana: "Mediana", desviacion: "Desviación",
    categorias: "Valores distintos", porcentaje_mayor: "Porcentaje mayor (%)",
    chi_cuadrado: "Chi-cuadrado", grados_libertad: "Grados de libertad",
    cramer_v: "V de Cramér", esperado_minimo: "Esperado mínimo",
    celdas_esperado_menor_5: "Celdas con esperado menor que 5",
    semilla: "Semilla (reproducible)",
    pearson_r: "Correlación de Pearson (r)", spearman_rho: "Correlación de Spearman (rho)",
    p_valor_pearson: "Valor p (Pearson)", p_valor_spearman: "Valor p (Spearman)",
    r2: "R² (variación explicada)", r2_ajustado: "R² ajustado",
    sigma_residuos: "Dispersión típica del residuo", constante: "Constante",
    p_valor_modelo: "Valor p del modelo",
    pendiente_por_paso: "Tendencia por paso",
    prevision_siguiente: "Previsión del paso siguiente",
    periodo_estacional: "Periodo estacional usado",
  };
  if (etiquetas[campo]) return etiquetas[campo];
  if (campo.startsWith("media_")) return "Media de " + campo.slice(6);
  if (campo.startsWith("filas_")) return "Filas de " + campo.slice(6);
  return campo.replaceAll("_", " ");
}
function numeroBanco(valor, campo) {
  if (valor === null || valor === undefined) return "—";
  if (typeof valor === "number") {
    /* Un valor p nunca es exactamente cero: por debajo de 0,001 se
       enseña «< 0,001», igual que en los supuestos del banco. */
    if (campo && (campo.startsWith("p_valor") || campo.startsWith("shapiro")) &&
        valor >= 0 && valor < 0.001) return "< 0,001";
    /* R² cercano a 1: decimales hasta no leerse «1» sin ser perfecto. */
    if (campo && campo.startsWith("r2") && valor > 0 && valor < 1) {
      for (let d = 4; d <= 10; d += 1) { const texto = valor.toLocaleString("es-ES", { maximumFractionDigits: d }); if (texto !== "1" && texto !== "0") return texto; }
      return "<1";
    }
    return valor.toLocaleString("es-ES", { maximumFractionDigits: 4 });
  }
  return String(valor);
}
function graficoBancoHtml(grafico, idResumen) {
  if (!grafico || !(grafico.puntos || []).length) return "";
  const puntos = grafico.puntos;
  const tipo = grafico.tipo;
  const banda = grafico.banda || [];
  const cajas = grafico.cajas || [];
  const violines = grafico.violines || [];
  const celdas = grafico.celdas || [];
  const categorias = grafico.categorias ||
    [...new Set(puntos.map((punto) => String(punto.x)))];
  const series = grafico.series || [];
  const grupos = grafico.grupos || [];
  const tramos = grafico.tramos || [];
  const colorSerie = (indice) => "var(--serie-" + (indice % 6) + ")";
  const textoSvg = (x, y, contenido, extra) =>
    '<text x="' + x + '" y="' + y + '" font-size="11" fill="var(--tinta)"' +
    (extra || "") + ">" + escapar(contenido) + "</text>";
  /* Valores del eje vertical según el tipo: en cascada manda el
     acumulado (desde/hasta), en apiladas el total apilado por
     categoría y en violín la curva entera; el mapa de calor no
     tiene eje vertical numérico (su y es el grupo). */
  const valoresY = [];
  if (tipo !== "mapa_calor") {
    for (const punto of puntos) {
      const valor = Number(punto.y);
      if (Number.isFinite(valor)) valoresY.push(valor);
    }
  }
  if (tipo === "cascada")
    for (const punto of puntos)
      valoresY.push(Number(punto.desde) || 0, Number(punto.hasta) || 0);
  if (tipo === "barras_apiladas")
    for (const categoria of categorias) {
      let positivo = 0, negativo = 0;
      for (const punto of puntos)
        if (String(punto.x) === categoria) {
          if (Number(punto.y) >= 0) positivo += Number(punto.y) || 0;
          else negativo += Number(punto.y) || 0;
        }
      valoresY.push(positivo, negativo);
    }
  for (const tramo of banda) valoresY.push(Number(tramo.min) || 0, Number(tramo.max) || 0);
  for (const caja of cajas)
    valoresY.push(caja.minimo, caja.maximo, ...(caja.atipicos || []));
  for (const violin of violines) {
    valoresY.push(violin.minimo, violin.maximo);
    for (const pasoCurva of violin.curva || [])
      valoresY.push(Number(pasoCurva.valor) || 0);
  }
  if (grafico.recta) valoresY.push(grafico.recta.y_min, grafico.recta.y_max);
  /* El violín y la curva ROC no fuerzan el cero: el violín enseña
     su rango real y la ROC va de 0 a 1 en los dos ejes. */
  const minY = tipo === "curva_roc" ? 0
    : tipo === "violin" && valoresY.length ? Math.min(...valoresY)
    : Math.min(0, ...valoresY);
  const maxY = tipo === "curva_roc" ? 1
    : tipo === "violin" && valoresY.length ? Math.max(...valoresY)
    : Math.max(0, ...valoresY);
  const rangoY = (maxY - minY) || 1;
  /* Con muchas categorías el lienzo crece a lo ancho y el contenedor
     se desplaza: antes cada barra medía 4 px y las etiquetas se
     pisaban en los 320 px fijos. Los tipos por filas (horizontales,
     embudo, pirámide, mapa) crecen a lo alto. */
  let porCategoria = 0;
  if (["barras", "histograma", "cascada"].includes(tipo))
    porCategoria = puntos.length;
  else if (tipo === "caja_grupo")
    porCategoria = Math.max(puntos.length, cajas.length);
  else if (tipo === "violin") porCategoria = violines.length;
  else if (tipo === "barras_apiladas") porCategoria = categorias.length;
  else if (tipo === "barras_agrupadas")
    porCategoria = categorias.length * Math.max(1, series.length);
  else if (tipo === "mapa_calor") porCategoria = categorias.length;
  const margen = tipo === "violin" ? 56 : 34;
  let ancho = Math.max(320, porCategoria * 38 + 46);
  let alto = porCategoria > 12 ? 235 : 190;
  if (tipo === "tarta" || tipo === "rosquilla") {
    ancho = 440;
    alto = Math.max(230, puntos.length * 22 + 44);
  } else if (tipo === "barras_horizontales") {
    ancho = 460;
    alto = Math.max(190, puntos.length * 30 + 44);
  } else if (tipo === "embudo") {
    ancho = 460;
    alto = Math.max(190, puntos.length * 42 + 32);
  } else if (tipo === "piramide") {
    ancho = 480;
    alto = Math.max(190, tramos.length * 34 + 58);
  } else if (tipo === "mapa_calor") {
    ancho = Math.max(380, 116 + categorias.length * 54);
    alto = Math.max(200, 84 + grupos.length * 40);
  }
  /* Leyenda de series arriba en apiladas/agrupadas: el techo del
     área de dibujo baja lo que ocupe la leyenda. */
  let techo = margen;
  if (["barras_apiladas", "barras_agrupadas"].includes(tipo) && series.length) {
    /* La leyenda va en filas de 3: el lienzo ha de caberla entera,
       no cortar la última serie por la derecha. */
    ancho = Math.max(ancho, Math.min(series.length, 3) * 138 + 46);
    const filasLeyenda = Math.ceil(series.length / 3);
    techo = margen + filasLeyenda * 18;
    alto += filasLeyenda * 18;
  }
  const yDe = (valor) =>
    alto - margen - ((valor - minY) / rangoY) * (alto - margen - techo);
  const ejeCero = () => '<line x1="' + margen + '" y1="' + yDe(0) +
    '" x2="' + (ancho - 8) + '" y2="' + yDe(0) +
    '" stroke="var(--eje)" stroke-width="1"/>';
  const etiquetaCategoria = (centro, etiqueta, cuantas) => cuantas > 12
    ? '<text x="' + centro + '" y="' + (alto - 34) +
      '" text-anchor="end" font-size="11" fill="var(--tinta)" transform="rotate(-35 ' +
      centro + " " + (alto - 34) + ')">' +
      escapar(recortar(String(etiqueta), 14)) + "</text>"
    : textoSvg(centro, alto - 12, recortar(String(etiqueta), 14),
        ' text-anchor="middle"');
  const leyendaSeries = () => series.map((nombre, indice) => {
    const x = margen + (indice % 3) * 138;
    const y = 14 + Math.floor(indice / 3) * 18;
    return '<rect x="' + x + '" y="' + (y - 10) + '" width="12" height="12" ' +
      'fill="' + colorSerie(indice) + '" rx="2"/>' +
      textoSvg(x + 17, y, recortar(String(nombre), 16));
  }).join("");
  let interior = "";
  const esNumericoX = ["dispersion", "dispersion_recta", "residuos", "histograma",
    "densidad", "curva_roc"].includes(tipo);
  let xDe = null;
  if (esNumericoX) {
    const valoresX = puntos.map((punto) => Number(punto.x) || 0);
    if (grafico.recta) valoresX.push(grafico.recta.x_min, grafico.recta.x_max);
    const minX = tipo === "curva_roc" ? 0 : Math.min(...valoresX);
    const maxX = tipo === "curva_roc" ? 1 : Math.max(...valoresX);
    const rangoX = (maxX - minX) || 1;
    xDe = (valor) => margen + 6 + ((Number(valor) - minX) / rangoX) * (ancho - margen - 18);
    interior += textoSvg(margen, alto - 12, numeroBanco(minX)) +
      textoSvg(ancho - 8, alto - 12, numeroBanco(maxX), ' text-anchor="end"');
  }
  if (tipo === "tarta" || tipo === "rosquilla") {
    /* Porciones con sus ángulos preparados (desde/hasta en grados,
       0 arriba y en sentido horario); la rosquilla deja el hueco
       central que trae el gráfico. Leyenda con etiqueta y valor. */
    const porciones = grafico.porciones || puntos;
    const cx = 112, cy = alto / 2;
    const radio = Math.min(94, alto / 2 - 16);
    const hueco = Math.max(0, Math.min(0.9, Number(grafico.hueco_central) || 0));
    const radioInterior = radio * hueco;
    const enArco = (angulo, r) => {
      const radianes = (angulo - 90) * Math.PI / 180;
      return [cx + r * Math.cos(radianes), cy + r * Math.sin(radianes)];
    };
    interior += porciones.map((porcion, indice) => {
      const desde = Number(porcion.angulo_desde) || 0;
      const hasta = Number(porcion.angulo_hasta) || 0;
      const amplitud = hasta - desde;
      if (amplitud <= 0) return "";
      let d;
      if (amplitud >= 359.999) {
        d = "M " + (cx - radio) + " " + cy + " A " + radio + " " + radio +
          " 0 1 0 " + (cx + radio) + " " + cy + " A " + radio + " " + radio +
          " 0 1 0 " + (cx - radio) + " " + cy + " Z";
        if (radioInterior > 0)
          d += " M " + (cx - radioInterior) + " " + cy + " A " + radioInterior +
            " " + radioInterior + " 0 1 1 " + (cx + radioInterior) + " " + cy +
            " A " + radioInterior + " " + radioInterior + " 0 1 1 " +
            (cx - radioInterior) + " " + cy + " Z";
      } else {
        const [x1, y1] = enArco(desde, radio);
        const [x2, y2] = enArco(hasta, radio);
        const arcoGrande = amplitud > 180 ? 1 : 0;
        d = "M " + x1 + " " + y1 + " A " + radio + " " + radio + " 0 " +
          arcoGrande + " 1 " + x2 + " " + y2;
        if (radioInterior > 0) {
          const [x3, y3] = enArco(hasta, radioInterior);
          const [x4, y4] = enArco(desde, radioInterior);
          d += " L " + x3 + " " + y3 + " A " + radioInterior + " " +
            radioInterior + " 0 " + arcoGrande + " 0 " + x4 + " " + y4 + " Z";
        } else {
          d += " L " + cx + " " + cy + " Z";
        }
      }
      return '<path d="' + d + '" fill="' + colorSerie(indice) +
        '" fill-rule="evenodd" stroke="var(--grafico-fondo)" stroke-width="1.5">' +
        "<title>" + escapar(porcion.etiqueta || porcion.x) + " · " +
        escapar(numeroBanco(porcion.y)) + "</title></path>";
    }).join("");
    if (tipo === "rosquilla" && grafico.total !== undefined)
      interior += textoSvg(cx, cy + 4, numeroBanco(grafico.total),
        ' text-anchor="middle" font-weight="600"');
    const yLeyenda = Math.max(26, alto / 2 - porciones.length * 11 + 8);
    interior += porciones.map((porcion, indice) => {
      const y = yLeyenda + indice * 22;
      return '<rect x="232" y="' + (y - 11) + '" width="12" height="12" fill="' +
        colorSerie(indice) + '" rx="2"/>' +
        textoSvg(250, y, recortar(String(porcion.etiqueta || porcion.x), 24) +
          " (" + numeroBanco(porcion.y) + ")");
    }).join("");
  } else if (tipo === "piramide") {
    /* Dos grupos enfrentados por tramo: el primero a la izquierda
       (su y llega con signo solo para dibujar) y el segundo a la
       derecha; la etiqueta enseña el valor, y el porcentaje si la
       pirámide va en porcentaje. */
    const centro = ancho / 2, mediaEtiqueta = 48;
    const anchoUtil = centro - mediaEtiqueta - 62;
    const maximo = Math.max(1, ...puntos.map((punto) => Math.abs(Number(punto.y) || 0)));
    interior += textoSvg(centro - mediaEtiqueta, 20,
        recortar(String(grupos[0] || ""), 20), ' text-anchor="end" font-weight="600"') +
      textoSvg(centro + mediaEtiqueta, 20,
        recortar(String(grupos[1] || ""), 20), ' font-weight="600"') +
      '<line x1="' + (centro - mediaEtiqueta) + '" y1="28" x2="' +
      (centro - mediaEtiqueta) + '" y2="' + (alto - 14) +
      '" stroke="var(--eje)" stroke-width="1"/>' +
      '<line x1="' + (centro + mediaEtiqueta) + '" y1="28" x2="' +
      (centro + mediaEtiqueta) + '" y2="' + (alto - 14) +
      '" stroke="var(--eje)" stroke-width="1"/>';
    interior += tramos.map((tramo, indiceTramo) => {
      const y = 38 + indiceTramo * 34;
      let fila = textoSvg(centro, y + 15, recortar(String(tramo), 12),
        ' text-anchor="middle"');
      grupos.forEach((grupo, indiceGrupo) => {
        const punto = puntos.find((item) =>
          String(item.x) === String(tramo) && String(item.grupo) === String(grupo));
        if (!punto) return;
        const longitud = Math.abs(Number(punto.y) || 0) / maximo * anchoUtil;
        const x = indiceGrupo === 0
          ? centro - mediaEtiqueta - longitud : centro + mediaEtiqueta;
        const etiqueta = grafico.en === "porcentaje"
          ? numeroBanco(Math.abs(Number(punto.y) || 0)) + " %"
          : numeroBanco(punto.valor);
        fila += '<rect x="' + x + '" y="' + y + '" width="' +
          Math.max(1, longitud) + '" height="20" fill="' +
          colorSerie(indiceGrupo) + '" rx="3"><title>' +
          escapar(tramo) + " · " + escapar(grupo) + ": " +
          escapar(numeroBanco(punto.valor)) + " (" +
          escapar(numeroBanco(punto.porcentaje)) + " %)</title></rect>" +
          textoSvg(indiceGrupo === 0 ? x - 5 : x + longitud + 5, y + 15,
            etiqueta, indiceGrupo === 0 ? ' text-anchor="end"' : "");
      });
      return fila;
    }).join("");
  } else if (tipo === "embudo") {
    /* Pasos en orden, barra proporcional al valor y etiqueta con
       el porcentaje del primer paso y la conversión desde el
       anterior, tal como vienen preparados. */
    const pasos = grafico.pasos || puntos;
    const maximo = Math.max(1, ...pasos.map((paso) => Math.abs(Number(paso.y) || 0)));
    interior += pasos.map((paso, indice) => {
      const y = 16 + indice * 42;
      const longitud = Math.abs(Number(paso.y) || 0) / maximo * (ancho - 2 * margen);
      const conversion = paso.conversion_anterior === null ||
          paso.conversion_anterior === undefined ? ""
        : " · conversión " + numeroBanco(paso.conversion_anterior) + " %";
      return textoSvg(margen, y + 12, recortar(String(paso.x), 22) + " · " +
          numeroBanco(paso.y) + " (" +
          numeroBanco(paso.porcentaje_del_primero) + " % del primer paso" +
          conversion + ")") +
        '<rect x="' + margen + '" y="' + (y + 17) + '" width="' +
        Math.max(2, longitud) + '" height="16" fill="' + colorSerie(indice) +
        '" rx="3"><title>' + escapar(paso.x) + ": " +
        escapar(numeroBanco(paso.y)) + "</title></rect>";
    }).join("");
  } else if (tipo === "mapa_calor") {
    /* Celdas categoría × grupo con su intensidad preparada; la
       combinación que no llega sale vacía con guion, no a cero. */
    const margenIzquierda = 112, techoMapa = 34;
    const celdaAncho = (ancho - margenIzquierda - 12) / Math.max(1, categorias.length);
    const celdaAlto = 40;
    const porCelda = new Map(celdas.map((celda) =>
      [String(celda.x) + "\u0000" + String(celda.y), celda]));
    interior += textoSvg(margenIzquierda, 20,
      "De " + numeroBanco(grafico.minimo) + " (claro) a " +
      numeroBanco(grafico.maximo) + " (oscuro); — = sin valor");
    interior += grupos.map((grupo, indiceGrupo) => {
      const y = techoMapa + indiceGrupo * celdaAlto;
      let fila = textoSvg(margenIzquierda - 8, y + celdaAlto / 2 + 4,
        recortar(String(grupo), 16), ' text-anchor="end"');
      fila += categorias.map((categoria, indiceCategoria) => {
        const x = margenIzquierda + indiceCategoria * celdaAncho;
        const celda = porCelda.get(categoria + "\u0000" + grupo);
        if (!celda)
          return '<rect x="' + (x + 2) + '" y="' + (y + 2) + '" width="' +
            (celdaAncho - 4) + '" height="' + (celdaAlto - 4) +
            '" fill="none" stroke="var(--eje)" stroke-dasharray="4 3" rx="3">' +
            "<title>" + escapar(categoria) + " · " + escapar(grupo) +
            ": sin valor</title></rect>" +
            textoSvg(x + celdaAncho / 2, y + celdaAlto / 2 + 4, "—",
              ' text-anchor="middle"');
        const intensidad = Math.max(0, Math.min(1, Number(celda.intensidad) || 0));
        return '<rect x="' + (x + 2) + '" y="' + (y + 2) + '" width="' +
          (celdaAncho - 4) + '" height="' + (celdaAlto - 4) +
          '" fill="var(--serie-0)" fill-opacity="' + (0.12 + 0.88 * intensidad) +
          '" rx="3"><title>' + escapar(categoria) + " · " + escapar(grupo) +
          ": " + escapar(numeroBanco(celda.valor)) + "</title></rect>" +
          '<text x="' + (x + celdaAncho / 2) + '" y="' + (y + celdaAlto / 2 + 4) +
          '" text-anchor="middle" font-size="11" fill="' +
          (intensidad > 0.55 ? "var(--grafico-fondo)" : "var(--tinta)") + '">' +
          escapar(numeroBanco(celda.valor)) + "</text>";
      }).join("");
      return fila;
    }).join("");
    interior += categorias.map((categoria, indiceCategoria) => {
      const centro = margenIzquierda + indiceCategoria * celdaAncho + celdaAncho / 2;
      const yEtiqueta = techoMapa + grupos.length * celdaAlto + 18;
      return categorias.length > 6
        ? '<text x="' + centro + '" y="' + yEtiqueta +
          '" text-anchor="end" font-size="11" fill="var(--tinta)" transform="rotate(-35 ' +
          centro + " " + yEtiqueta + ')">' +
          escapar(recortar(categoria, 14)) + "</text>"
        : textoSvg(centro, yEtiqueta, recortar(categoria, 12),
            ' text-anchor="middle"');
    }).join("");
  } else if (tipo === "barras_horizontales") {
    /* Orientación horizontal: categorías a la izquierda, en el
       orden que llegan, con el signo si lo hay. */
    const margenIzquierda = 124, margenDerecha = 58;
    const xDeH = (valor) => margenIzquierda +
      ((valor - minY) / rangoY) * (ancho - margenIzquierda - margenDerecha);
    interior += '<line x1="' + xDeH(0) + '" y1="10" x2="' + xDeH(0) +
      '" y2="' + (alto - 16) + '" stroke="var(--eje)" stroke-width="1"/>';
    interior += puntos.map((punto, indice) => {
      const y = 14 + indice * 30;
      const valor = Number(punto.y) || 0;
      const x = xDeH(Math.min(0, valor));
      const longitud = Math.abs(xDeH(valor) - xDeH(0));
      return textoSvg(margenIzquierda - 8, y + 14,
          recortar(String(punto.x), 17), ' text-anchor="end"') +
        '<rect x="' + x + '" y="' + y + '" width="' + Math.max(1, longitud) +
        '" height="18" fill="' + colorSerie(indice) + '" rx="3"><title>' +
        escapar(punto.x) + ": " + escapar(numeroBanco(punto.y)) +
        "</title></rect>" +
        textoSvg(valor >= 0 ? x + longitud + 5 : x - 5, y + 14,
          numeroBanco(punto.y), valor >= 0 ? "" : ' text-anchor="end"');
    }).join("");
  } else if (tipo === "barras_apiladas" || tipo === "barras_agrupadas") {
    /* Una barra por categoría y serie: apiladas suman en la misma
       barra (positivos hacia arriba, negativos hacia abajo) y
       agrupadas van lado a lado, con leyenda de series. */
    interior += leyendaSeries() + ejeCero();
    const paso = (ancho - margen - 12) / Math.max(1, categorias.length);
    interior += categorias.map((categoria, indiceCategoria) => {
      const xBase = margen + 4 + indiceCategoria * paso;
      const centro = xBase + paso / 2 - 4;
      let dibujo = etiquetaCategoria(centro, categoria, categorias.length);
      if (tipo === "barras_apiladas") {
        let positivo = 0, negativo = 0, total = 0;
        series.forEach((serie, indiceSerie) => {
          const punto = puntos.find((item) =>
            String(item.x) === categoria && String(item.serie) === String(serie));
          const valor = punto ? Number(punto.y) || 0 : 0;
          total += valor;
          const desde = valor >= 0 ? positivo : negativo;
          const hasta = desde + valor;
          if (valor >= 0) positivo = hasta; else negativo = hasta;
          if (valor === 0) return;
          dibujo += '<rect x="' + (xBase + 3) + '" y="' +
            yDe(Math.max(desde, hasta)) + '" width="' + Math.max(6, paso - 14) +
            '" height="' + Math.max(1, Math.abs(yDe(hasta) - yDe(desde))) +
            '" fill="' + colorSerie(indiceSerie) + '"><title>' +
            escapar(categoria) + " · " + escapar(serie) + ": " +
            escapar(numeroBanco(valor)) + "</title></rect>";
        });
        dibujo += textoSvg(centro, yDe(Math.max(positivo, 0)) - 5,
          numeroBanco(total), ' text-anchor="middle"');
      } else {
        const subPaso = (paso - 8) / Math.max(1, series.length);
        series.forEach((serie, indiceSerie) => {
          const punto = puntos.find((item) =>
            String(item.x) === categoria && String(item.serie) === String(serie));
          const valor = punto ? Number(punto.y) || 0 : 0;
          const x = xBase + indiceSerie * subPaso;
          const y = yDe(Math.max(0, valor));
          dibujo += '<rect x="' + x + '" y="' + y + '" width="' +
            Math.max(3, subPaso - 3) + '" height="' +
            Math.max(1, Math.abs(yDe(valor) - yDe(0))) + '" fill="' +
            colorSerie(indiceSerie) + '" rx="2"><title>' +
            escapar(categoria) + " · " + escapar(serie) + ": " +
            escapar(numeroBanco(valor)) + "</title></rect>" +
            (categorias.length * series.length <= 24
              ? textoSvg(x + subPaso / 2 - 1, y - 4, numeroBanco(valor),
                  ' text-anchor="middle"')
              : "");
        });
      }
      return dibujo;
    }).join("");
  } else if (tipo === "cascada") {
    /* Cada paso flota entre su desde y su hasta preparados, con el
       conector al acumulado siguiente; subidas y bajadas se
       distinguen también por la etiqueta con signo. */
    interior += ejeCero();
    const paso = (ancho - margen - 12) / puntos.length;
    interior += puntos.map((punto, indice) => {
      const x = margen + 4 + indice * paso;
      const anchoBarra = Math.max(6, paso - 14);
      const desde = Number(punto.desde) || 0;
      const hasta = Number(punto.hasta) || 0;
      const y = yDe(Math.max(desde, hasta));
      const conector = indice < puntos.length - 1
        ? '<line x1="' + (x + anchoBarra) + '" y1="' + yDe(hasta) +
          '" x2="' + (x + paso) + '" y2="' + yDe(hasta) +
          '" stroke="var(--eje)" stroke-width="1" stroke-dasharray="4 3"/>'
        : "";
      return conector +
        '<rect x="' + x + '" y="' + y + '" width="' + anchoBarra +
        '" height="' + Math.max(2, Math.abs(yDe(hasta) - yDe(desde))) +
        '" fill="' + (hasta >= desde ? "var(--serie-2)" : "var(--serie-1)") +
        '" rx="3"><title>' + escapar(punto.x) + ": " +
        escapar(numeroBanco(punto.y)) + " · acumulado " +
        escapar(numeroBanco(punto.acumulado)) + "</title></rect>" +
        textoSvg(x + anchoBarra / 2, y - 5, numeroBanco(punto.y),
          ' text-anchor="middle"') +
        etiquetaCategoria(x + anchoBarra / 2, punto.x, puntos.length);
    }).join("");
  } else if (tipo === "violin") {
    /* Curva de densidad preparada (valor/semiancho) a los dos lados
       del grupo, con la caja dentro: cuartiles, mediana y rango. */
    const numeroEje = (valor) => Number(valor).toLocaleString("es-ES",
      { maximumFractionDigits: 2 });
    interior += textoSvg(margen - 5, yDe(maxY) + 4, numeroEje(maxY),
        ' text-anchor="end"') +
      textoSvg(margen - 5, yDe(minY) + 4, numeroEje(minY),
        ' text-anchor="end"');
    const paso = (ancho - margen - 12) / Math.max(1, violines.length);
    interior += violines.map((violin, indice) => {
      const centro = margen + 4 + indice * paso + paso / 2 - 4;
      const semianchoMax = Math.max(12, paso / 2 - 14);
      const curva = violin.curva || [];
      const derecha = curva.map((pasoCurva) =>
        (centro + (Number(pasoCurva.semiancho) || 0) * semianchoMax) + "," +
        yDe(Number(pasoCurva.valor) || 0));
      const izquierda = curva.slice().reverse().map((pasoCurva) =>
        (centro - (Number(pasoCurva.semiancho) || 0) * semianchoMax) + "," +
        yDe(Number(pasoCurva.valor) || 0));
      return (curva.length > 1
          ? '<polygon points="' + derecha.concat(izquierda).join(" ") +
            '" fill="' + colorSerie(indice) + '" fill-opacity="0.45" ' +
            'stroke="var(--flujo-oscuro)" stroke-width="1.5"><title>' +
            escapar(violin.grupo) + ": mediana " +
            escapar(numeroBanco(violin.mediana)) + "</title></polygon>"
          : "") +
        '<line x1="' + centro + '" y1="' + yDe(violin.maximo) + '" x2="' +
        centro + '" y2="' + yDe(violin.minimo) +
        '" stroke="var(--flujo-oscuro)" stroke-width="2"/>' +
        '<rect x="' + (centro - 5) + '" y="' + yDe(violin.cuartil_3) +
        '" width="10" height="' +
        Math.max(2, yDe(violin.cuartil_1) - yDe(violin.cuartil_3)) +
        '" fill="var(--grafico-fondo)" fill-opacity="0.85" ' +
        'stroke="var(--flujo-oscuro)"/>' +
        '<line x1="' + (centro - 8) + '" y1="' + yDe(violin.mediana) +
        '" x2="' + (centro + 8) + '" y2="' + yDe(violin.mediana) +
        '" stroke="var(--serie-1)" stroke-width="2.5"/>' +
        textoSvg(centro, yDe(violin.mediana) - 7, numeroBanco(violin.mediana),
          ' text-anchor="middle"') +
        etiquetaCategoria(centro, violin.grupo, violines.length);
    }).join("");
  } else if (tipo === "curva_roc") {
    /* Curva preparada punto a punto con la diagonal del azar: por
       encima de ella separa mejor que tirar una moneda. */
    interior += ejeCero() +
      textoSvg(margen - 5, yDe(1) + 4, "1", ' text-anchor="end"') +
      textoSvg(margen - 5, yDe(0) + 4, "0", ' text-anchor="end"');
    if (grafico.diagonal_azar)
      interior += '<line x1="' + xDe(0) + '" y1="' + yDe(0) + '" x2="' +
        xDe(1) + '" y2="' + yDe(1) +
        '" stroke="var(--eje)" stroke-width="1.5" stroke-dasharray="5 4"/>' +
        textoSvg(xDe(0.62), yDe(0.55), "azar");
    interior += '<polyline points="' + puntos.map((punto) =>
        xDe(punto.x) + "," + yDe(Number(punto.y) || 0)).join(" ") +
      '" fill="none" stroke="var(--flujo-oscuro)" stroke-width="2.5"/>' +
      puntos.map((punto) =>
        '<circle cx="' + xDe(punto.x) + '" cy="' + yDe(Number(punto.y) || 0) +
        '" r="3" fill="var(--serie-0)"/>').join("");
    const puntoUmbral = grafico.umbral === undefined ? null
      : puntos.find((punto) => Number(punto.umbral) === Number(grafico.umbral));
    if (puntoUmbral) {
      const xu = xDe(puntoUmbral.x), yu = yDe(Number(puntoUmbral.y) || 0);
      const aLaDerecha = xu > ancho - 110;
      interior += '<circle cx="' + xu + '" cy="' + yu +
        '" r="7" fill="none" stroke="var(--serie-1)" stroke-width="2.5"/>' +
        textoSvg(aLaDerecha ? xu - 10 : xu + 10,
          yu < techo + 26 ? yu + 20 : yu - 8,
          "umbral " + numeroBanco(grafico.umbral),
          aLaDerecha ? ' text-anchor="end"' : "");
    }
    if (grafico.auc !== undefined && grafico.auc !== null)
      interior += textoSvg(ancho - 8, alto - margen - 8,
        "AUC " + numeroBanco(grafico.auc),
        ' text-anchor="end" font-weight="600"');
  } else if (tipo === "barras" || tipo === "histograma") {
    interior += ejeCero();
    const paso = (ancho - margen - 12) / puntos.length;
    interior += puntos.map((punto, indice) => {
      const x = margen + 4 + indice * paso;
      const y = yDe(Math.max(0, Number(punto.y) || 0));
      const altoBarra = Math.max(1, Math.abs(yDe(Number(punto.y) || 0) - yDe(0)));
      const etiqueta = tipo === "histograma"
        ? numeroBanco(punto.desde) + "–" + numeroBanco(punto.hasta)
        : recortar(String(punto.x), 14);
      const centro = x + paso / 2 - 4;
      const etiquetaSvg = puntos.length > 12
        ? '<text x="' + centro + '" y="' + (alto - 34) +
          '" text-anchor="end" font-size="11" fill="var(--tinta)" transform="rotate(-35 ' +
          centro + " " + (alto - 34) + ')">' + escapar(etiqueta) + "</text>"
        : textoSvg(centro, alto - 12, etiqueta, ' text-anchor="middle"');
      return '<rect x="' + x + '" y="' + y + '" width="' + Math.max(4, paso - 8) +
        '" height="' + altoBarra + '" fill="' + colorSerie(indice) +
        '" rx="3"/>' + etiquetaSvg +
        textoSvg(x + paso / 2 - 4, y - 4, numeroBanco(punto.y),
          ' text-anchor="middle"');
    }).join("");
  } else if (tipo === "linea" || tipo === "area" || tipo === "serie_prevision") {
    interior += ejeCero();
    /* Reserva a cada lado para media etiqueta del primer y último
       punto (valor y eje x): centrada sobre el punto, la última
       previsión salía del lienzo y se cortaba a la derecha. Solo se
       estrecha el reparto horizontal; banda y cifras no cambian. */
    const anchoEtiqueta = (texto) => [...String(texto)].reduce(
      (suma, caracter) => suma + (caracter === "," || caracter === "."
        ? 3.4 : caracter === "-" ? 4 : 6.2), 2);
    const mediaEtiqueta = (indice) => Math.max(
      anchoEtiqueta(numeroBanco(puntos[indice].y)),
      anchoEtiqueta(recortar(String(puntos[indice].x), 7))) / 2 + 4;
    const xInicio = Math.max(margen + 6, mediaEtiqueta(0));
    const xFin = Math.max(xInicio + 40, ancho - mediaEtiqueta(puntos.length - 1));
    const paso = puntos.length > 1 ? (xFin - xInicio) / (puntos.length - 1) : 0;
    const xIndice = (indice) => puntos.length > 1
      ? xInicio + indice * paso : (xInicio + xFin) / 2;
    if (tipo === "area" && grafico.relleno && puntos.length > 1) {
      /* Área: el relleno bajo la línea hasta el cero, con los
         mismos puntos preparados que la línea. */
      interior += '<polygon points="' + puntos.map((punto, indice) =>
          xIndice(indice) + "," + yDe(Number(punto.y) || 0)).join(" ") +
        " " + xIndice(puntos.length - 1) + "," + yDe(0) +
        " " + xIndice(0) + "," + yDe(0) +
        '" fill="var(--serie-0)" fill-opacity="0.25"/>';
    }
    if (banda.length) {
      const indicesBanda = puntos.map((punto, indice) => [punto, indice])
        .filter(([punto]) => banda.some((tramo) => String(tramo.x) === String(punto.x)));
      const arriba = indicesBanda.map(([, indice]) => {
        const tramo = banda.find((item) =>
          String(item.x) === String(puntos[indice].x));
        return xIndice(indice) + "," + yDe(Number(tramo.max) || 0);
      });
      const abajo = indicesBanda.slice().reverse().map(([, indice]) => {
        const tramo = banda.find((item) =>
          String(item.x) === String(puntos[indice].x));
        return xIndice(indice) + "," + yDe(Number(tramo.min) || 0);
      });
      if (arriba.length > 1) {
        interior += '<polygon points="' + arriba.concat(abajo).join(" ") +
          '" fill="var(--serie-0)" fill-opacity="0.18"/>';
      } else if (arriba.length === 1) {
        /* Un solo paso previsto: la banda es el segmento vertical
           min-max de ese paso, con el mismo color de la banda. */
        const xBanda = arriba[0].split(",")[0];
        interior += '<line x1="' + xBanda + '" y1="' +
          arriba[0].split(",")[1] + '" x2="' + xBanda + '" y2="' +
          abajo[0].split(",")[1] +
          '" stroke="var(--serie-0)" stroke-width="5" stroke-opacity="0.45"/>';
      }
    }
    const historicos = puntos.map((punto, indice) => [punto, indice])
      .filter(([punto]) => punto.serie !== "previsión");
    const previsiones = puntos.map((punto, indice) => [punto, indice])
      .filter(([punto]) => punto.serie === "previsión");
    const lineaDe = (lista, guiones) => lista.length > 1
      ? '<polyline points="' + lista.map(([, indice]) =>
          xIndice(indice) + "," + yDe(Number(puntos[indice].y) || 0)).join(" ") +
        '" fill="none" stroke="var(--flujo-oscuro)" stroke-width="2.5"' +
        (guiones ? ' stroke-dasharray="5 4"' : "") + "/>"
      : "";
    interior += lineaDe(historicos, false);
    if (previsiones.length && historicos.length) {
      interior += lineaDe([historicos[historicos.length - 1], ...previsiones], true);
    } else {
      interior += lineaDe(previsiones, true);
    }
    /* Etiqueta de valor sobre su punto; si pisa la anterior ya
       colocada (o la leyenda de arriba a la derecha), baja bajo el
       punto o sube una fila, sin salir del lienzo: en series de 14
       puntos las dos últimas previsiones se solapaban. */
    const etiquetasPuestas = [];
    if (previsiones.length) {
      const leyenda = "- - previsión" + (banda.length ? " · banda: intervalo" : "");
      etiquetasPuestas.push({ x1: ancho - 8 - anchoEtiqueta(leyenda),
        x2: ancho - 8, y1: 5, y2: 19 });
    }
    const etiquetaValor = (punto, indice) => {
      if (puntos.length > 14) return "";
      const texto = numeroBanco(punto.y);
      const mitad = anchoEtiqueta(texto) / 2;
      const centro = Math.min(Math.max(xIndice(indice), mitad + 2),
        ancho - mitad - 2);
      const yPunto = yDe(Number(punto.y) || 0);
      let base = yPunto - 7;
      for (const desplazamiento of [-7, 16, -20, 29]) {
        const candidata = yPunto + desplazamiento;
        if (candidata < 12 || candidata > alto - 26) continue;
        const caja = { x1: centro - mitad, x2: centro + mitad,
          y1: candidata - 11, y2: candidata + 3 };
        if (etiquetasPuestas.some((puesta) =>
          caja.x1 < puesta.x2 + 2 && puesta.x1 < caja.x2 + 2 &&
          caja.y1 < puesta.y2 + 1 && puesta.y1 < caja.y2 + 1)) continue;
        base = candidata;
        etiquetasPuestas.push(caja);
        break;
      }
      return textoSvg(centro, base, texto, ' text-anchor="middle"');
    };
    interior += puntos.map((punto, indice) =>
      '<circle cx="' + xIndice(indice) + '" cy="' + yDe(Number(punto.y) || 0) +
      '" r="3.5" fill="' + (punto.serie === "previsión"
        ? "var(--serie-1)" : "var(--serie-0)") + '"/>' +
      etiquetaValor(punto, indice) +
      /* Etiquetas x espaciadas: todas se solapan en series largas. */
      (indice % Math.ceil(puntos.length / 5) === 0 || indice === puntos.length - 1
        ? textoSvg(xIndice(indice), alto - 12,
            recortar(String(punto.x), 7), ' text-anchor="middle"')
        : "")).join("");
    if (previsiones.length) {
      interior += textoSvg(ancho - 8, 16,
        "- - previsión" + (banda.length ? " · banda: intervalo" : ""),
        ' text-anchor="end"');
    }
  } else if (tipo === "densidad") {
    interior += ejeCero() +
      '<polyline points="' + puntos.map((punto) =>
        xDe(punto.x) + "," + yDe(Number(punto.y) || 0)).join(" ") +
      '" fill="none" stroke="var(--flujo-oscuro)" stroke-width="2.5"/>';
  } else if (tipo === "caja_grupo") {
    interior += ejeCero();
    const paso = (ancho - margen - 12) / Math.max(1, cajas.length);
    interior += cajas.map((caja, indice) => {
      const centro = margen + 4 + indice * paso + paso / 2 - 4;
      const anchoCaja = Math.max(14, paso - 26);
      return '<line x1="' + centro + '" y1="' + yDe(caja.maximo) + '" x2="' + centro +
        '" y2="' + yDe(caja.minimo) + '" stroke="var(--flujo-oscuro)" stroke-width="2"/>' +
        '<rect x="' + (centro - anchoCaja / 2) + '" y="' + yDe(caja.cuartil_3) +
        '" width="' + anchoCaja + '" height="' +
        Math.max(2, yDe(caja.cuartil_1) - yDe(caja.cuartil_3)) +
        '" fill="' + colorSerie(indice) + '" fill-opacity="0.55" ' +
        'stroke="var(--flujo-oscuro)"/>' +
        '<line x1="' + (centro - anchoCaja / 2) + '" y1="' + yDe(caja.mediana) +
        '" x2="' + (centro + anchoCaja / 2) + '" y2="' + yDe(caja.mediana) +
        '" stroke="var(--flujo-oscuro)" stroke-width="2.5"/>' +
        (caja.atipicos || []).map((valor) =>
          '<circle cx="' + centro + '" cy="' + yDe(valor) +
          '" r="3" fill="none" stroke="var(--flujo-oscuro)"/>').join("") +
        etiquetaCategoria(centro, caja.grupo, cajas.length) +
        textoSvg(centro, yDe(caja.mediana) - 6, numeroBanco(caja.mediana),
          ' text-anchor="middle"');
    }).join("");
  } else {
    /* dispersión, dispersión con recta y residuos */
    interior += ejeCero();
    if (grafico.recta) {
      interior += '<line x1="' + xDe(grafico.recta.x_min) + '" y1="' +
        yDe(grafico.recta.y_min) + '" x2="' + xDe(grafico.recta.x_max) +
        '" y2="' + yDe(grafico.recta.y_max) +
        '" stroke="var(--serie-1)" stroke-width="2.5"/>';
    }
    if (grafico.linea_cero) {
      interior += '<line x1="' + margen + '" y1="' + yDe(0) + '" x2="' + (ancho - 8) +
        '" y2="' + yDe(0) + '" stroke="var(--serie-1)" stroke-width="1.5" ' +
        'stroke-dasharray="5 4"/>';
    }
    interior += puntos.map((punto) =>
      '<circle cx="' + xDe(punto.x) + '" cy="' + yDe(Number(punto.y) || 0) +
      '" r="4" fill="var(--flujo-oscuro)" fill-opacity="0.75"/>').join("");
  }
  const nombres = { barras: "barras", barras_horizontales: "barras horizontales",
    barras_apiladas: "barras apiladas", barras_agrupadas: "barras agrupadas",
    linea: "línea", area: "área", dispersion: "dispersión",
    tarta: "tarta", rosquilla: "rosquilla", piramide: "pirámide",
    embudo: "embudo", cascada: "cascada", mapa_calor: "mapa de calor",
    dispersion_recta: "dispersión con recta", residuos: "residuos",
    histograma: "histograma", densidad: "densidad", caja_grupo: "caja por grupo",
    violin: "violín por grupo", curva_roc: "curva ROC",
    serie_prevision: "serie con previsión" };
  const conteo = tipo === "tarta" || tipo === "rosquilla"
      ? puntos.length + " porciones"
    : tipo === "mapa_calor" ? celdas.length + " celdas con valor"
    : tipo === "violin" ? violines.length + " violines"
    : tipo === "piramide" ? tramos.length + " tramos"
    : tipo === "embudo" || tipo === "cascada" ? puntos.length + " pasos"
    : puntos.length + " puntos";
  const notaCategorias = porCategoria > 30
    ? '<p class="nota-categorias">Hay ' + porCategoria +
      ' categorías: desplaza el gráfico a lo ancho para verlas todas; ' +
      'la tabla exacta de al lado las lleva enteras.</p>' : "";
  return '<div class="banco-grafico"><h4>Gráfico de ' +
    escapar(nombres[tipo] || tipo) + " · " +
    escapar(grafico.columna_y) + " por " + escapar(grafico.columna_x) +
    (grafico.columna_grupo
      ? " · grupo: " + escapar(grafico.columna_grupo) : "") +
    '</h4><svg viewBox="0 0 ' + ancho + " " + alto + '" style="min-width:' +
    /* Línea/área/serie encogen con la tarjeta: forzar el ancho del
       lienzo dejaba leyenda y previsión fuera a primera vista en
       móvil. Los demás tipos conservan su desplazamiento lateral. */
    (["linea", "area", "serie_prevision"].includes(tipo) ? 0 : ancho) +
    'px" role="img" aria-label="Gráfico de ' +
    escapar(nombres[tipo] || tipo) + " con " + conteo +
    '. Los valores exactos están en la tabla de al lado."' +
    (idResumen ? ' aria-describedby="' + escapar(idResumen) + '"' : "") +
    ">" +
    interior + "</svg>" + notaCategorias + "</div>";
}
