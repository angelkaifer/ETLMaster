"use strict";
function etiquetaOrigen(fuente) {
  if (fuente.origen && ORIGENES_FUENTE[fuente.origen]) return ORIGENES_FUENTE[fuente.origen];
  if (fuente.origen) return String(fuente.origen);
  return fuente.tipo_archivo ? "Archivo" : "Fuente";
}
function textoDetalleFuente(fuente) {
  const detalle = fuente.detalle;
  if (!detalle) return "";
  if (typeof detalle === "string") return detalle;
  if (typeof detalle === "object") {
    const partes = [];
    if (detalle.hueco) return detalle.hueco;
    if (detalle.foto) {
      return "salida «" + (detalle.salida_nombre || "") + "» · fecha " +
        (detalle.fecha_foto || "") + " · no cambia al reejecutar";
    }
    for (const clave of ["tipo_nombre", "tabla", "direccion", "formato", "hoja",
      "pestana", "base_datos", "servidor", "ruta", "nombre"]) {
      if (detalle[clave]) partes.push(String(detalle[clave]));
    }
    return partes.join(" · ");
  }
  return String(detalle);
}

async function corregirDesdeFuente(boton) {
  try {
    if (!estado.menu.length) {
      estado.menu = (await api("/api/menu")).grupos || [];
    }
    estado.flujo = await api("/api/proyectos/" +
      encodeURIComponent(estado.proyectoId) + "/flujo");
    try {
      estado.salidas = await api("/api/proyectos/" +
        encodeURIComponent(estado.proyectoId) + "/salidas");
    } catch (error) { /* el distintivo del nodo es informativo */ }
    reiniciarHistorial();
    const origen = estado.flujo.nodos.find(
      (n) => n.tipo === "fuente" && n.fuente_id === boton.dataset.corregirFuente);
    if (!origen) throw new Error("Esa fuente ya no está en el lienzo.");
    const parametros = boton.dataset.accion === "cambiar_tipo"
      ? { columna: boton.dataset.columna, tipo_nuevo: "texto" } : {};
    /* «Cambiar el tipo» va tras la rama buena: rescata las apartadas
       por esa columna y las deja con las buenas. Quitar las
       filas con errores sí trabaja la salida de error aparte. El paso
       se añade sin salir de Llegada; ir al lienzo es opcional. */
    const resultado = await anadirNodoTras(origen, { accion: boton.dataset.accion,
      parametros,
      salida: boton.dataset.accion === "cambiar_tipo" ? "correcta" : "error" },
      { sinAbrirPanel: true, mensajeId: "mensaje-subida" });
    if (resultado && resultado.guardado) {
      mensajeConIrA("mensaje-subida",
        "Paso «" + resultado.nodo.nombre + "» añadido y conectado en el lienzo.",
        "trabajo");
      $("mensaje-subida").focus();
    }
  } catch (error) { mensaje("mensaje-subida", error.message, "fallo"); }
}
function cerrarMenusFuente() {
  document.querySelectorAll(".menu-fuente .menu-desplegable")
    .forEach((m) => { m.hidden = true; });
  document.querySelectorAll("[data-menu-fuente]").forEach((b) =>
    b.setAttribute("aria-expanded", "false"));
}
function conectarMenusFuente(zona) {
  zona.querySelectorAll("[data-menu-fuente]").forEach((boton) => {
    const menu = boton.parentElement.querySelector(".menu-desplegable");
    boton.addEventListener("click", () => {
      const abierto = !menu.hidden;
      cerrarMenusFuente();
      if (!abierto) {
        menu.hidden = false;
        boton.setAttribute("aria-expanded", "true");
        const primero = menu.querySelector("button, label.opcion-menu");
        if (primero) primero.focus();
      }
    });
    menu.addEventListener("keydown", (evento) => {
      const opciones = [...menu.querySelectorAll("button, label.opcion-menu")];
      const indice = opciones.indexOf(document.activeElement);
      if (evento.key === "Escape") { cerrarMenusFuente(); boton.focus(); }
      else if (evento.key === "ArrowDown") {
        evento.preventDefault();
        opciones[(indice + 1) % opciones.length].focus();
      } else if (evento.key === "ArrowUp") {
        evento.preventDefault();
        opciones[(indice - 1 + opciones.length) % opciones.length].focus();
      } else if (evento.key === "Tab") cerrarMenusFuente();
      else if ((evento.key === "Enter" || evento.key === " ") &&
          document.activeElement.classList.contains("opcion-menu")) {
        evento.preventDefault();
        const entrada = document.activeElement.querySelector("input[type=file]");
        if (entrada) entrada.click();
      }
    });
  });
}
document.addEventListener("click", (evento) => {
  if (evento.target.closest("dialog")) return;
  if (!evento.target.closest(".menu-fuente")) cerrarMenusFuente();
});
function pintarProgresoLlegada(fuentes) {
  /* Progreso hacia el resultado solo con datos reales: huecos de
     plantilla sin cargar (sin_cargar del servidor) y fuentes ya
     cargadas. «Listo» solo si no falta ninguno y hay algo cargado;
     nunca se promete ejecutar: eso depende del lienzo. Sin
     redirección: el botón de ir es opcional y lo pulsa la persona. */
  const zona = $("progreso-llegada");
  if (!zona) return;
  const faltan = fuentes.filter((f) => f.sin_cargar);
  const cargadas = fuentes.filter((f) => !f.sin_cargar);
  if (faltan.length) {
    zona.innerHTML = '<span class="texto-progreso estado-aviso">⚠ ' +
      (faltan.length === 1
        ? "Te falta 1 archivo: " + escapar(faltan[0].nombre)
        : "Te faltan " + faltan.length + " archivos: " +
          faltan.map((f) => escapar(f.nombre)).join(", ")) +
      ". Suéltalo en la mesa de carga o recárgalo desde su tarjeta.</span>";
    return;
  }
  if (cargadas.length) {
    zona.innerHTML = '<span class="texto-progreso estado-ok">✓ Todo cargado: ' +
      cargadas.length + (cargadas.length === 1 ? " fuente" : " fuentes") +
      ".</span>" +
      '<button type="button" class="boton" id="progreso-ir-trabajo">' +
      "Ir a 3 · Trabajo</button>";
    $("progreso-ir-trabajo").addEventListener("click",
      () => mostrarEtapa("trabajo"));
    return;
  }
  zona.innerHTML = '<span class="texto-progreso">Todavía no hay nada ' +
    "cargado: suelta tu primer archivo en la mesa de carga.</span>";
}
/* Error claro arriba, cuenta de la tanda y quitar con
   deshacer temporal viven en la sesion de la interfaz, como el
   aviso temporal de proyectos; nada se inventa al recargar.*/
const erroresFuentesPorProyecto = new Map();
let ultimaTandaFuentes = null;
const quitarFuentesPendientes = new Map();
function erroresFuentesActuales() {
  return erroresFuentesPorProyecto.get(estado.proyectoId) || [];
}
function registrarErrorFuente(nombre, motivo, anunciar) {
  if (!estado.proyectoId) return;
  const errores = erroresFuentesActuales()
    .filter((e) => e.nombre !== nombre);
  errores.push({ nombre: String(nombre || "archivo"),
    motivo: String(motivo || "no se ha podido cargar") });
  erroresFuentesPorProyecto.set(estado.proyectoId, errores);
  if (anunciar) { pintarFuentes(); mostrarErrorFuentes(); }
}
function olvidarErrorFuente(nombre) {
  if (!estado.proyectoId) return;
  erroresFuentesPorProyecto.set(estado.proyectoId,
    erroresFuentesActuales().filter((e) => e.nombre !== nombre));
}
function mostrarErrorFuentes() {
  const banda = $("error-fuentes");
  if (!banda || banda.hidden) return;
  banda.scrollIntoView({ block: "center", behavior: "smooth" });
  banda.focus({ preventScroll: true });
}
function pintarResumenFuentes(fuentes) {
  const zona = $("resumen-fuentes");
  if (!zona) return;
  const cargadas = fuentes.filter((f) => !f.sin_cargar);
  const errores = erroresFuentesActuales();
  const tanda = ultimaTandaFuentes &&
    ultimaTandaFuentes.proyectoId === estado.proyectoId
    ? ultimaTandaFuentes : null;
  if (!fuentes.length && !errores.length && !tanda) {
    zona.innerHTML = "";
    return;
  }
  const filas = cargadas.reduce(
    (total, f) => total + (Number(f.num_filas) || 0), 0);
  const conAviso = cargadas.filter(
    (f) => f.aviso && f.aviso.total > 0).length;
  const cifra = (valor, etiqueta, clase) =>
    '<div class="cifra-fuentes' + (clase ? " " + clase : "") +
    '"><strong>' + valor.toLocaleString("es-ES") + "</strong><span>" +
    etiqueta + "</span></div>";
  zona.innerHTML = '<div class="resumen-fuentes" role="status" ' +
    'aria-label="Resumen de la mesa de fuentes">' +
    cifra(cargadas.length, "en la mesa") +
    cifra(filas, filas === 1 ? "fila en bruto" : "filas en bruto") +
    cifra(conAviso, "con aviso de tipos") +
    cifra(errores.length, errores.length === 1 ? "no entró" : "no entraron",
      errores.length ? "no-entraron" : "") +
    "</div>" +
    (tanda
      ? '<p class="cuenta-tanda">Última tanda: ' + tanda.soltados +
        (tanda.soltados === 1 ? " soltado" : " soltados") + " = " +
        tanda.entraron + (tanda.entraron === 1 ? " entró" : " entraron") +
        " + " + tanda.noEntraron +
        (tanda.noEntraron === 1 ? " no entró" : " no entraron") +
        (tanda.cancelados
          ? " + " + tanda.cancelados +
            (tanda.cancelados === 1 ? " cancelado" : " cancelados")
          : "") + ".</p>"
      : "");
}
function pintarErrorFuentes() {
  const banda = $("error-fuentes");
  if (!banda) return;
  const errores = erroresFuentesActuales();
  if (!errores.length) { banda.hidden = true; banda.innerHTML = ""; return; }
  banda.hidden = false;
  banda.setAttribute("tabindex", "-1");
  banda.innerHTML = '<div class="textos-error-fuentes"><h3>✕ Error: ' +
    errores.length +
    (errores.length === 1
      ? " archivo no ha entrado</h3>"
      : " archivos no han entrado</h3>") +
    errores.map((e) => "<p>«" + escapar(e.nombre) + "»: " +
      escapar(e.motivo) + "</p>").join("") + "</div>" +
    '<button type="button" class="boton secundario" ' +
    'id="error-fuentes-que-hacer">Qué hacer</button>' +
    '<button type="button" class="boton secundario" ' +
    'id="error-fuentes-cerrar">Cerrar aviso</button>';
  $("error-fuentes-que-hacer").addEventListener("click", () => {
    $("formulario-subida").scrollIntoView({ block: "center" });
    $("boton-seleccionar-archivo").focus({ preventScroll: true });
  });
  $("error-fuentes-cerrar").addEventListener("click", () => {
    erroresFuentesPorProyecto.set(estado.proyectoId, []);
    pintarFuentes();
    $("boton-seleccionar-archivo").focus({ preventScroll: true });
  });
}
function pintarDeshacerFuentes() {
  const zona = $("avisos-deshacer-fuentes");
  if (!zona) return;
  const pendientes = [...quitarFuentesPendientes.entries()]
    .filter(([, datos]) => datos.proyectoId === estado.proyectoId);
  zona.innerHTML = pendientes.map(([id, datos]) =>
    '<div class="aviso-deshacer" role="status"><span>' +
    "<strong>✓ Fuente quitada de la mesa: «" + escapar(datos.nombre) +
    "».</strong> Puedes deshacerlo durante 12 segundos; tu archivo " +
    "original no se toca ni se borra del equipo.</span>" +
    '<button type="button" class="boton" data-deshacer-quitar="' +
    escapar(id) + '">Deshacer</button></div>').join("");
  zona.querySelectorAll("[data-deshacer-quitar]").forEach((boton) =>
    boton.addEventListener("click", () =>
      deshacerQuitarFuente(boton.dataset.deshacerQuitar)));
}
function deshacerQuitarFuente(fuenteId) {
  const datos = quitarFuentesPendientes.get(fuenteId);
  if (!datos) return;
  clearTimeout(datos.temporizador);
  quitarFuentesPendientes.delete(fuenteId);
  pintarFuentes();
  mensaje("mensaje-subida", "Fuente «" + datos.nombre +
    "» restaurada.", "exito");
}
async function confirmarQuitarFuentePendiente(fuenteId, mensajeId) {
  const datos = quitarFuentesPendientes.get(fuenteId);
  if (!datos) return;
  clearTimeout(datos.temporizador);
  quitarFuentesPendientes.delete(fuenteId);
  try {
    const resultado = await api(
      "/api/proyectos/" + encodeURIComponent(datos.proyectoId) +
      "/fuentes/" + encodeURIComponent(fuenteId), { method: "DELETE" });
    limpiarSeleccionPanel("fuente", fuenteId);
    if (estado.proyectoId === datos.proyectoId &&
        estado.etapa === "llegada") await cargarLlegada();
    if (resultado && resultado.aviso) {
      mensaje(mensajeId || "mensaje-subida", resultado.aviso, "aviso-msg");
    }
  } catch (error) {
    if (estado.proyectoId === datos.proyectoId &&
        estado.etapa === "llegada") await cargarLlegada();
    mensaje(mensajeId || "mensaje-subida", error.message, "fallo");
  }
}
function confirmarQuitarFuentesPendientes(mensajeId) {
  const ids = [...quitarFuentesPendientes.keys()];
  if (!ids.length) return null;
  return Promise.all(ids.map((id) =>
    confirmarQuitarFuentePendiente(id, mensajeId)));
}
async function quitarFuenteConDeshacer(boton) {
  cerrarMenusFuente();
  const fuenteId = boton.dataset.eliminarFuente;
  const nombre = boton.dataset.nombre;
  let afectados = "";
  try {
    const flujo = estado.flujo || await api("/api/proyectos/" +
      encodeURIComponent(estado.proyectoId) + "/flujo");
    const nodoFuente = (flujo.nodos || []).find(
      (n) => n.tipo === "fuente" && n.fuente_id === fuenteId);
    if (nodoFuente) {
      const porId = new Map((flujo.nodos || []).map((n) => [n.id, n]));
      const vistos = new Set([nodoFuente.id]);
      const cola = [nodoFuente.id];
      const nombres = [];
      while (cola.length) {
        const actual = cola.shift();
        for (const conexion of flujo.conexiones || []) {
          if (conexion.origen_id !== actual ||
              vistos.has(conexion.destino_id)) continue;
          vistos.add(conexion.destino_id);
          cola.push(conexion.destino_id);
          const destino = porId.get(conexion.destino_id);
          if (destino && destino.nombre) nombres.push(destino.nombre);
        }
      }
      if (nombres.length) afectados = " Dejan de recibir sus datos: " +
        nombres.map((n) => "«" + n + "»").join(", ") +
        ", y las piezas del Dashboard nacidas de esta fuente " +
        "quedan sin datos nuevos.";
    }
  } catch (error) { /* el aviso general sigue valiendo */ }
  if (!await confirmarCapa({
      titulo: "¿Quitar «" + nombre + "» de la mesa?",
      texto: "Su celda desaparece y sus pasos dejan de contar " +
        "con ella." + afectados + " Tu archivo original no se toca " +
        "ni se borra del equipo, y podrás deshacerlo durante " +
        "12 segundos.",
      aceptar: "Quitar de la mesa", neutro: true,
      focoRetorno: document.querySelector(
        '[data-menu-fuente="' + CSS.escape(fuenteId) + '"]') })) return;
  const datos = { proyectoId: estado.proyectoId, nombre,
    temporizador: setTimeout(() =>
      confirmarQuitarFuentePendiente(fuenteId), 12000) };
  quitarFuentesPendientes.set(fuenteId, datos);
  pintarFuentes();
  const deshacer = document.querySelector(
    '[data-deshacer-quitar="' + CSS.escape(fuenteId) + '"]');
  if (deshacer) {
    deshacer.scrollIntoView({ block: "center" });
    deshacer.focus({ preventScroll: true });
  }
}
/* Al cerrar la pagina, lo quitado y confirmado se quita de verdad. */
window.addEventListener("pagehide", () => {
  for (const [fuenteId, datos] of quitarFuentesPendientes) {
    fetch("/api/proyectos/" + encodeURIComponent(datos.proyectoId) +
      "/fuentes/" + encodeURIComponent(fuenteId),
      { method: "DELETE", keepalive: true,
        headers: csrfServidor ? { "X-CSRF-Token": csrfServidor } : {} })
      .catch(() => {});
  }
});
function pintarFuentes() {
  const todas = (estado.proyecto && estado.proyecto.fuentes) || [];
  /* Lo quitado con deshacer pendiente ya no esta en la mesa. */
  const fuentes = todas.filter((f) => !quitarFuentesPendientes.has(f.id));
  /* El titular no cambia al traer más archivos. */
  $("titulo-llegada").textContent = "Importa tus datos";
  const tituloYa = document.querySelector(".titulo-ya-cargados " +
    ".texto-movil");
  if (tituloYa) tituloYa.textContent = fuentes.length
    ? "Ya en la mesa · " + plural(fuentes.length, "fuente", "fuentes")
    : "Ya en la mesa";
  const zona = $("lista-fuentes");
  pintarProgresoLlegada(fuentes);
  pintarResumenFuentes(fuentes);
  pintarErrorFuentes();
  pintarDeshacerFuentes();
  if (!fuentes.length) {
    zona.className = "";
    zona.innerHTML = '<div class="tarjeta"><p class="suave">Todavía no hay nada ' +
      (esMovilG82()
        ? "cargado en este proyecto. Toca la zona de arriba para elegir " +
          "archivos, o trae datos desde otra forma de abajo.</p></div>"
        : "cargado en este proyecto. Añade lo primero arriba, arrastrando un archivo " +
          "a la mesa de carga o desde otra fuente.</p></div>");
    return;
  }
  zona.className = "rejilla-fuentes";
  zona.innerHTML = fuentes.map((fuente) => {
    const resumenAviso = (fuente.aviso && fuente.aviso.columnas) || [];
    const aviso = fuente.aviso && fuente.aviso.total > 0
      ? '<div class="aviso-caja">⚠ ' + fuente.aviso.total +
        (fuente.aviso.total === 1 ? " valor no encaja" : " valores no encajan") +
        " con el tipo detectado de su columna. No se ha tocado nada y nada ha quedado fuera: se corrige en el lienzo." +
        (resumenAviso.length
          ? "<ul>" + resumenAviso.map((c) => {
              const ejemplos = (c.ejemplos || []).map((v) =>
                "«" + escapar(recortar(valorCelda(v), 60)) + "»").join(", ");
              let texto = "<li>En la columna «" + escapar(c.columna) + "» (tipo detectado: " +
                escapar(nombreTipo(c.tipo)) + ") no encajan " + c.no_encajan +
                " de " + c.valores + " valores" +
                (ejemplos ? ": " + ejemplos : "") +
                (c.restantes > 0 ? " y " + c.restantes + " más" : "") + ".";
              if (c.columna_entera) {
                texto += " Ningún valor encaja con el tipo detectado, así que " +
                  "probablemente no es el tipo de esta columna: cámbialo en el " +
                  "lienzo con «Cambiar el tipo».";
              } else if (c.no_encajan * 2 > c.valores) {
                texto += " La mayoría no encaja: quizá el tipo detectado no " +
                  "es el de esta columna; revísalo en el lienzo.";
              }
              return texto + "</li>";
            }).join("") + "</ul>"
          : (fuente.aviso.detalle && fuente.aviso.detalle.length
            ? "<ul>" + fuente.aviso.detalle.slice(0, 5).map((d) => "<li>«" +
              escapar(valorCelda(d.valor)) + "» en la columna «" +
              escapar(d.columna) + "»</li>").join("") + "</ul>" : "")) +
        '<div class="fila-botones">' +
        '<button type="button" class="boton secundario" data-corregir-fuente="' +
        escapar(fuente.id) + '" data-accion="quitar_filas_con_errores">' +
        "Quitar las filas con errores</button>" +
        Array.from(new Set(resumenAviso.length
          ? resumenAviso.map((c) => c.columna)
          : (fuente.aviso.detalle || []).map((d) => d.columna)))
          .map((columna) =>
            '<button type="button" class="boton secundario" data-corregir-fuente="' +
            escapar(fuente.id) + '" data-accion="cambiar_tipo" data-columna="' +
            escapar(columna) + '">Cambiar el tipo de «' + escapar(columna) +
            "»</button>").join("") + "</div></div>"
      : "";
    const cargas = (fuente.cargas || []).map((carga) =>
      "<li>" + escapar(fechaLegible(carga.fecha)) + " · " + carga.num_filas +
      " filas" + (carga.aviso_total ? " · ⚠ " + plural(carga.aviso_total, "aviso", "avisos") : "") + "</li>"
    ).join("");
    const origen = etiquetaOrigen(fuente);
    const detalle = textoDetalleFuente(fuente);
    const tipoArchivo = fuente.tipo_archivo ? String(fuente.tipo_archivo) : "";
    const esArchivoEtiqueta = !fuente.origen || fuente.origen === "archivo";
    const etiquetas = esArchivoEtiqueta ? "" :
      ' <span class="etiqueta">' + escapar(origen) + "</span>" +
      (tipoArchivo && tipoArchivo.toLowerCase() !== String(fuente.origen || "").toLowerCase() &&
        tipoArchivo.toLowerCase() !== origen.toLowerCase()
        ? ' <span class="etiqueta">' + escapar(tipoArchivo) + "</span>" : "");
    const lineaOrigen = detalle
      ? '<p class="suave origen-fuente">Origen: <strong>' + escapar(origen) +
        "</strong> · " + escapar(detalle) + "</p>"
      : "";
    const esArchivo = !fuente.origen || fuente.origen === "archivo";
    const seleccionada = estado.panelSeleccion &&
      estado.panelSeleccion.tipo === "fuente" &&
      estado.panelSeleccion.id === fuente.id;
    const ultimaCarga = (fuente.cargas || [])[0];
    /* Estado icono+palabra y aviso de tipos al pie,
       reconciliados con el aviso real del servidor; los tipos
       solo avisan, nada se corrige ni se bloquea al llegar.*/
    const conAviso = Boolean(fuente.aviso && fuente.aviso.total > 0);
    const estadoPastilla = fuente.sin_cargar
      ? '<span class="estado-fuente-pastilla">⚠ Sin archivo todavía</span>'
      : (conAviso
        ? '<span class="estado-fuente-pastilla">⚠ Listo con aviso</span>'
        : '<span class="estado-fuente-pastilla">✓ Listo en bruto</span>');
    const primeraColumnaAviso = resumenAviso[0];
    const columnasRenombradas = (fuente.columnas || [])
      .map((c) => c.nombre || c)
      .filter((nombre) => / \(\d+\)$/.test(String(nombre)));
    const avisoExtraFuente = fuente.sin_cargar ? ""
      : (Number(fuente.num_filas || 0) === 0
        ? '<div class="aviso-tipos-pie">⚠ Este archivo trae la ' +
          "cabecera pero ninguna fila: revisa que sea el archivo " +
          "bueno o vuelve a cargarlo cuando tenga datos.</div>"
        : "")
      + (columnasRenombradas.length
        ? '<div class="aviso-tipos-pie">⚠ Venían columnas con el ' +
          "mismo nombre: para no perder ninguna, la repetida se " +
          "llama «" + escapar(columnasRenombradas.join("», «")) +
          "». Tus datos están intactos.</div>"
        : "");
    const avisoTiposPie = fuente.sin_cargar
      ? '<div class="aviso-tipos-pie">⚠ Todavía sin archivo: suelta ' +
        "aquí «" + escapar(fuente.nombre) + "» para llenar este hueco.</div>"
      : (conAviso
        ? '<div class="aviso-tipos-pie">⚠ Aviso de tipos: ' +
          (primeraColumnaAviso
            ? escapar(primeraColumnaAviso.columna) + " " +
              escapar(nombreTipo(primeraColumnaAviso.tipo)) + " en " +
              (primeraColumnaAviso.valores -
                primeraColumnaAviso.no_encajan) + " de " +
              primeraColumnaAviso.valores +
              (resumenAviso.length > 1
                ? " y " + (resumenAviso.length - 1) +
                  (resumenAviso.length === 2
                    ? " columna más" : " columnas más")
                : "")
            : fuente.aviso.total +
              (fuente.aviso.total === 1
                ? " valor no encaja" : " valores no encajan")) +
          " · solo avisa, se corrige en Trabajo. Todas las filas " +
          "están cargadas tal cual.</div>"
        : '<div class="aviso-tipos-pie">✓ Tipos sin aviso: ' +
          "encaja tal cual</div>");
    /* Icono real del formato del archivo cargado (conjunto
       vscode-icons, CC BY-SA 4.0; manifiesto en activos). Sin icono
       propio usable se enseña el declarado: genérico en BC3, EIAC,
       SEPA, Feather y ORC y el de texto en TSV y ancho fijo. Las
       fuentes que no son archivo conservan su documento de trazo. */
    const ICONO_TIPO_ARCHIVO = {
      csv: "csv", tsv: "texto", txt: "texto", dat: "texto",
      json: "json", jsonl: "json", ndjson: "json", xml: "xml",
      xlsx: "excel", xlsm: "excel", xls: "excel", ods: "ods",
      yaml: "yaml", yml: "yaml", html: "html", htm: "html",
      avro: "avro", bc3: "generico", eiac: "generico",
      sepa: "generico", sqlite: "sqlite", db: "sqlite",
      sqlite3: "sqlite", sql: "sqlite", zip: "zip", gz: "zip",
      parquet: "parquet", feather: "generico", arrow: "generico",
      orc: "generico",
    };
    const tipoIcono = tipoArchivo.toLowerCase();
    const iconoFormatoFuente = esArchivoEtiqueta && tipoIcono
      ? (ICONO_TIPO_ARCHIVO[tipoIcono] ||
         (tipoIcono.endsWith(".gz") ? "zip" : "generico"))
      : "";
    const iconoArchivo = iconoFormatoFuente
      ? '<img src="/activos/iconos-formatos/' + iconoFormatoFuente +
        '.svg" alt="" aria-hidden="true" width="28" height="28">'
      : '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" ' +
        'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">' +
        '<path d="M6 3.5h8L19 8.5v12H6z"/><path d="M13.5 3.5v5.5H19"/></svg>';
    const iconoQuitar = '<svg viewBox="0 0 24 24" fill="none" ' +
      'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" ' +
      'stroke-linejoin="round" aria-hidden="true">' +
      '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v6M14 11v6"/></svg>';
    const botonQuitar = '<button type="button" class="boton-quitar-fuente" ' +
      'data-eliminar-fuente="' + escapar(fuente.id) + '" data-nombre="' +
      escapar(fuente.nombre) + '" aria-label="Quitar la fuente «' +
      escapar(fuente.nombre) + '» de la mesa" title="Quitar de la mesa">' +
      iconoQuitar + "</button>";
    return '<div class="tarjeta fuente-cargada' +
      (conAviso ? " con-aviso" : "") +
      (fuente.sin_cargar ? " sin-cargar" : "") +
      (seleccionada ? " seleccionada-panel" : "") +
      '" data-fuente="' + escapar(fuente.id) + '">' +
      '<span class="lomo-estado" aria-hidden="true"></span>' +
      '<div class="cabecera-fuente">' +
      '<span class="icono-fuente" aria-hidden="true">' + iconoArchivo + "</span>" +
      '<div class="textos-fuente"><h3>' + escapar(fuente.nombre) + etiquetas + "</h3>" +
      '<p class="cuando-fuente">' +
      escapar(esArchivoEtiqueta && tipoArchivo
        ? tipoArchivo.toUpperCase() : origen) +
      (ultimaCarga ? " · " + escapar(fechaLegible(ultimaCarga.fecha)) : "") +
      "</p></div>" + botonQuitar + "</div>" +
      (fuente.sin_cargar
        ? '<p class="filas-fuente"><strong>—</strong> todavía sin ' +
          "filas: espera su archivo</p>"
        : '<p class="filas-fuente"><strong>' +
          Number(fuente.num_filas || 0).toLocaleString("es-ES") +
          "</strong> " + (Number(fuente.num_filas) === 1
            ? "fila en bruto" : "filas en bruto") +
          " · original intacto</p>") +
      estadoPastilla + avisoTiposPie + avisoExtraFuente +
      '<div class="acciones-fuente">' +
      '<button type="button" class="boton secundario" data-ver-fuente="' +
      escapar(fuente.id) + '" data-nombre="' + escapar(fuente.nombre) +
      '" aria-label="Ver datos de la fuente «' + escapar(fuente.nombre) +
      '»">Ver datos</button>' +
      '<div class="menu-fuente">' +
      '<button type="button" class="boton-menu" data-menu-fuente="' +
      escapar(fuente.id) + '" aria-haspopup="menu" aria-expanded="false" ' +
      'aria-label="Acciones de la fuente ' + escapar(fuente.nombre) + '">⋯ Acciones</button>' +
      '<div class="menu-desplegable" role="menu" hidden>' +
      '<button type="button" role="menuitem" data-menu-ver="' + escapar(fuente.id) +
      '" data-nombre="' + escapar(fuente.nombre) +
      '" aria-label="Ver datos de la fuente «' + escapar(fuente.nombre) +
      '»">Ver datos</button>' +
      (esArchivo
        ? '<label class="opcion-menu" role="menuitem" tabindex="-1">Volver a cargar' +
          ' desde el archivo<input type="file" accept=".csv,.tsv,.txt,.json,.jsonl,.ndjson,.xml,.xlsx,.xls,.xlsm,.ods,.yaml,.yml,.html,.htm,.gz,.zip,.avro,.dat,.sqlite,.db,.sqlite3,.sql,.parquet,.feather,.arrow,.orc,.bc3,.eiac,.sepa" ' +
          'class="solo-lector" aria-label="Volver a cargar la fuente «' +
          escapar(fuente.nombre) + '»" data-recargar="' +
          escapar(fuente.id) + '"></label>'
        : "") +
      '<button type="button" role="menuitem" data-menu-historial="' +
      escapar(fuente.id) + '">Historial de cargas</button>' +
      '<button type="button" role="menuitem" class="quitar-fuente-texto" ' +
      'data-eliminar-fuente="' + escapar(fuente.id) + '" data-nombre="' +
      escapar(fuente.nombre) + '" aria-label="Quitar la fuente «' +
      escapar(fuente.nombre) + '» de la mesa">Quitar de la mesa</button>' +
      "</div></div></div>" +
      '<details class="detalle-fuente"><summary>Columnas, origen y ' +
      "aviso completo</summary>" + lineaOrigen + aviso +
      "<p>" + chipsEsquema(fuente.columnas) + "</p></details>" +
      '<div class="historial-fuente" data-historial-fuente="' + escapar(fuente.id) +
      '" hidden><h3 tabindex="-1">Historial de cargas</h3><ul class="limpia">' +
      cargas + "</ul></div>" +
      '<div class="mensaje" data-mensaje-fuente="' + escapar(fuente.id) +
      '" role="status"></div>' +
      "</div>";
  }).join("") +
    '<div class="celda-soltar-mas"><span class="mas-soltar" ' +
    'aria-hidden="true">+</span><h3>Soltar más fuentes</h3>' +
    "<p>Se suman sin rehacer lo cargado</p>" +
    '<button type="button" class="boton secundario" data-soltar-mas>' +
    "Elegir archivos</button></div>";
  zona.querySelector("[data-soltar-mas]").addEventListener("click", () =>
    $("archivo-subida").click());
  zona.querySelectorAll("[data-corregir-fuente]").forEach((boton) =>
    boton.addEventListener("click", () => corregirDesdeFuente(boton)));
  zona.querySelectorAll("[data-ver-fuente]").forEach((boton) =>
    boton.addEventListener("click", () => verDatosFuente(boton.dataset.verFuente,
      boton.dataset.nombre, boton)));
  zona.querySelectorAll("[data-menu-ver]").forEach((boton) =>
    boton.addEventListener("click", () => {
      cerrarMenusFuente();
      verDatosFuente(boton.dataset.menuVer, boton.dataset.nombre, boton);
    }));
  zona.querySelectorAll("[data-menu-historial]").forEach((boton) =>
    boton.addEventListener("click", () => {
      cerrarMenusFuente();
      const historial = zona.querySelector('[data-historial-fuente="' +
        CSS.escape(boton.dataset.menuHistorial) + '"]');
      if (!historial) return;
      historial.hidden = !historial.hidden;
      if (!historial.hidden) historial.querySelector("h3").focus();
    }));
  conectarMenusFuente(zona);
  zona.querySelectorAll("[data-recargar]").forEach((entrada) =>
    entrada.addEventListener("change", async () => {
      if (!entrada.files.length) return;
      cerrarMenusFuente();
      const fuenteId = entrada.dataset.recargar;
      const archivoRecarga = entrada.files[0];
      mostrarEstadoCarga(archivoRecarga);
      try {
        const recargada = await enviarArchivoConEleccion(
          "/api/proyectos/" + encodeURIComponent(estado.proyectoId) +
          "/fuentes/" + encodeURIComponent(fuenteId) + "/recargar",
          archivoRecarga);
        if (!recargada) {
          mensajeFuente(fuenteId,
            "Recarga cancelada: no se ha cargado nada y la fuente queda como estaba.",
            "aviso-msg");
          return;
        }
        await cargarLlegada();
        refrescarPanelSiEs("fuente", fuenteId);
        const excepciones = recargada.excepciones_mes_nuevo;
        const avisosRecarga = [recargada.aviso_recarga,
          excepciones ? excepciones.resumen : recargada.aviso_esquema]
          .concat(recargada.avisos_archivo || []).filter(Boolean).join(" ");
        /* Primera carga en el hueco de una plantilla y recarga de
           una fuente que ya tenía archivo se dicen como lo que son,
           con las filas que entraron, igual que al subir suelto. */
        const primeraCarga = (recargada.cargas || []).length <= 1;
        const filasCargadas = Number(recargada.num_filas) || 0;
        const texto = (primeraCarga
          ? "Archivo cargado: "
          : "Archivo vuelto a cargar: ") +
          filasCargadas + (filasCargadas === 1 ? " fila." : " filas.") +
          (avisosRecarga ? " " + avisosRecarga : "");
        mensajeFuente(fuenteId, texto, avisosRecarga ? "aviso-msg" : "exito");
      } catch (error) {
        registrarErrorFuente(archivoRecarga.name, error.message, true);
        mensajeFuente(fuenteId, error.message, "fallo");
      } finally {
        ocultarEstadoCarga();
        entrada.value = "";
      }
    }));
  zona.querySelectorAll("[data-eliminar-fuente]").forEach((boton) =>
    boton.addEventListener("click", () => quitarFuenteConDeshacer(boton)));
}
/* Mesa de carga: seleccionar y soltar van por el mismo camino y al
   mismo endpoint; la llegada en bruto no cambia, solo la cara. */
function tamanoLegible(bytes) {
  if (!bytes && bytes !== 0) return "";
  if (bytes < 1024) return bytes + " B";
  const unidades = ["KB", "MB", "GB"];
  let valor = bytes / 1024;
  let unidad = unidades[0];
  for (let i = 1; i < unidades.length && valor >= 1024; i++) {
    valor /= 1024;
    unidad = unidades[i];
  }
  return valor.toLocaleString("es-ES", { maximumFractionDigits: 1 }) + " " + unidad;
}
function mostrarEstadoCarga(archivo) {
  const nombre = archivo.name || "";
  const extension = nombre.includes(".")
    ? nombre.split(".").pop().toUpperCase() : "Archivo";
  const nombresFormato = { XLSX: "Excel", XLS: "Excel", XLSM: "Excel",
    ODS: "LibreOffice", TXT: "Texto", DAT: "Ancho fijo" };
  $("estado-carga-formato").textContent = nombresFormato[extension] || extension;
  $("estado-carga-nombre").textContent = nombre;
  $("estado-carga-detalle").textContent =
    tamanoLegible(archivo.size) + " · cargando…";
  $("estado-carga").hidden = false;
}
function ocultarEstadoCarga() { $("estado-carga").hidden = true; }
/* Formatos de entrada admitidos. La lista completa vive en el
   accept de los selectores y en el desplegable «Formatos
   admitidos · 20» del panel lateral. Los formatos
   no admitidos no se anuncian en ningún texto. */
const EXTENSIONES_ENTRADA = ["csv", "tsv", "txt", "json", "jsonl", "ndjson",
  "xml", "xlsx", "xls", "xlsm", "ods", "yaml", "yml", "html", "htm", "gz",
  "zip", "avro", "dat", "sqlite", "db", "sqlite3", "sql", "parquet", "feather",
  "arrow", "orc", "bc3", "eiac", "sepa"];
const TEXTO_FORMATOS_ADMITIDOS =
  "Admitimos Excel, CSV, JSON, LibreOffice, texto y XML, y también YAML, " +
  "HTML con tablas, Avro, BC3 de construcción, EIAC de seguros, SEPA bancario, SQLite, " +
  "volcado de MySQL (.sql), " +
  "archivos comprimidos ZIP y .gz y texto " +
  "de ancho fijo (.dat); Parquet, Feather y ORC necesitan el extra " +
  "opcional «parquet», instalable desde Ajustes y ayuda.";
function extensionAdmitida(nombre) {
  const coincidencia = /\.([^.]+)$/.exec(String(nombre || "").trim());
  return Boolean(coincidencia) &&
    EXTENSIONES_ENTRADA.includes(coincidencia[1].toLowerCase());
}
/* Envío multipart del contrato: «archivo» y, si hace falta elegir,
   «opciones» como JSON. Si el servidor responde 409 con «eleccion», se
   muestra el diálogo y se reenvía el MISMO archivo con las opciones;
   cancelar devuelve null y no se carga nada. Si la elección destapa otra
   (p. ej. un ZIP que contiene una base SQLite), se pregunta otra vez y
   las opciones se acumulan. Al crear fuente se pueden marcar varias
   tablas, hojas, archivos o listas: cada elegida entra en serie con el
   mismo archivo, sin volver a subirlo a mano, y el resultado junta las
   que entraron y las que no y por qué, como el lote de varios archivos.
   Al volver a cargar una fuente o llenar un hueco el destino es una
   sola fuente y la elección sigue siendo única. */
async function enviarArchivo(ruta, archivo, opciones) {
  const datos = new FormData();
  datos.append("archivo", archivo);
  if (opciones && Object.keys(opciones).length) {
    datos.append("opciones", JSON.stringify(opciones));
  }
  return api(ruta, { method: "POST", body: datos });
}
const TIPOS_ELECCION_MULTIPLE = new Set(
  ["zip", "sqlite", "volcado_sql", "clave_json", "hoja"]);
const NOMBRE_ELECCION = {
  zip: ["archivo", "archivos", "un"], sqlite: ["tabla", "tablas", "una"],
  volcado_sql: ["tabla", "tablas", "una"],
  clave_json: ["lista", "listas", "una"],
  hoja: ["hoja", "hojas", "una"],
  separador_csv: ["separador", "separadores", "un"],
};
function etiquetaEleccion(tipo, valor) {
  return valor || (tipo === "clave_json" ? "lista sin nombre" : valor);
}
async function enviarArchivoConEleccion(ruta, archivo, opcionesIniciales,
                                        permitirVarias) {
  let opciones = Object.assign({}, opcionesIniciales || {});
  for (;;) {
    try {
      return await enviarArchivo(ruta, archivo, opciones);
    } catch (error) {
      if (!error.eleccion) throw error;
      const elegidas = await pedirEleccion(error.eleccion, archivo,
        error.message, permitirVarias);
      if (!elegidas) return null;
      if (elegidas.varias) {
        const cargadas = [];
        const noCargadas = [];
        /* Elección dentro de otra (ZIP con un JSON de varias listas):
           sus avisos ya vienen rehechos de ese nivel y se heredan
           tal cual, sin re-sumar los crudos de cada fuente. */
        const avisosHeredados = [];
        const fuentesConAvisosHeredados = new Set();
        for (const valor of elegidas.varias) {
          const nombre = etiquetaEleccion(elegidas.tipo, valor);
          try {
            const subida = await enviarArchivoConEleccion(
              ruta, archivo,
              Object.assign({}, opciones, { [elegidas.clave]: valor }),
              permitirVarias);
            if (!subida) {
              noCargadas.push({ nombre,
                mensaje: "cerraste sin elegir qué cargar de ahí." });
            } else if (subida.varias) {
              cargadas.push(...subida.fuentes_cargadas);
              noCargadas.push(...subida.no_cargadas);
              for (const fuente of subida.fuentes_cargadas)
                fuentesConAvisosHeredados.add(fuente);
              for (const aviso of subida.avisos_archivo || [])
                if (!avisosHeredados.includes(aviso))
                  avisosHeredados.push(aviso);
            } else cargadas.push(subida);
          } catch (errorItem) {
            noCargadas.push({ nombre, mensaje: errorItem.message });
          }
        }
        if (!cargadas.length) {
          throw new Error(
            "No ha entrado ninguna de las elegidas de «" + archivo.name +
            "»: " + noCargadas.map((fallo) =>
              "«" + fallo.nombre + "»: " + motivoCorto(fallo.mensaje))
              .join(" "));
        }
        /* El resumen ya dice qué entró: los avisos por fuente que
           solo repiten «se ha cargado la tabla/hoja/lista…» o
           «se ha cargado «…» de dentro del ZIP» no se suman otra
           vez, o el aviso final se pasa de titular y dos líneas.
           También vale para los heredados de una elección dentro
           de otra (ZIP con un JSON de varias listas): el resumen
           de fuera ya cuenta esas fuentes. Y el «resto de claves»
           de cada lista JSON/YAML se rehace una sola vez sin las
           listas que sí entraron: decir de cada una que la otra
           no se cargó era falso. Los demás avisos (vistas,
           fórmulas, cabecera, resto no cargado, ignorados del
           ZIP…) sí se conservan. */
        const esCargadoYaContado = (aviso) =>
          /^Se ha cargado la (hoja|lista) /.test(aviso) ||
          /^Se ha cargado la tabla «[^»]*» (de la base de datos SQLite|del volcado, con )/
            .test(aviso) ||
          /^Se ha cargado «[^»]*» de dentro del ZIP\.$/.test(aviso);
        const avisos = avisosHeredados.filter(
          (aviso) => !esCargadoYaContado(aviso));
        const restoClaves = [];
        for (const fuente of cargadas) {
          if (fuentesConAvisosHeredados.has(fuente)) continue;
          for (const aviso of fuente.avisos_archivo || []) {
            if (esCargadoYaContado(aviso)) continue;
            if (aviso.startsWith("El resto de claves de la raíz (")) {
              for (const clave of aviso.match(/«[^»]*»/g) || []) {
                const nombre = clave.slice(1, -1);
                if (!restoClaves.includes(nombre)) restoClaves.push(nombre);
              }
              continue;
            }
            if (!avisos.includes(aviso)) avisos.push(aviso);
          }
        }
        const entraron = new Set(elegidas.varias.map((valor) =>
          valor === "" ? "sin nombre" : valor));
        const resto = restoClaves.filter((clave) => !entraron.has(clave));
        if (resto.length) avisos.push(
          "Del archivo no ha entrado el resto («" + resto.join("», «") +
          "»): solo entran las listas de filas que marques.");
        return {
          varias: true,
          fuentes_cargadas: cargadas,
          no_cargadas: noCargadas,
          num_filas: cargadas.reduce(
            (total, fuente) => total + (fuente.num_filas || 0), 0),
          avisos_archivo: avisos,
          aviso: { total: cargadas.reduce(
            (total, fuente) =>
              total + ((fuente.aviso && fuente.aviso.total) || 0), 0) },
        };
      }
      opciones = Object.assign({}, opciones, elegidas);
    }
  }
}
/* Motivo en corto para el aviso final: la primera frase, sin repetir
   el nombre que el aviso ya dice ni el «no se ha subido nada» de
   cierre. El motivo entero sigue en su sitio cuando la carga es de
   una sola cosa y el aviso es solo ese. */
function motivoCorto(mensaje) {
  let texto = String(mensaje || "no se ha podido cargar").trim();
  texto = texto.replace(/^No se ha podido leer el archivo «[^»]*»: /, "");
  texto = texto.replace(/^«[^»]*» /, "");
  const corte = texto.indexOf(". ");
  if (corte > 0) texto = texto.slice(0, corte + 1);
  if (!/[.!?]$/.test(texto)) texto += ".";
  return texto;
}
/* Resumen llano y corto de una carga con varias elegidas: qué entró
   y cuál no entró y por qué, en titular y dos líneas como mucho. Con
   titular, la cuenta ya va en el titular y el cuerpo no la repite. */
function resumenFuentesCargadas(subida, nombreArchivo, conTitular) {
  const cargadas = subida.fuentes_cargadas || [];
  const nombres = cargadas.map((fuente) => "«" + fuente.nombre + "»")
    .join(", ");
  const filas = subida.num_filas +
    (subida.num_filas === 1 ? " fila" : " filas");
  let texto = conTitular
    ? "Entraron " + nombres + " (" + filas + ")."
    : (cargadas.length === 1
      ? "Ha entrado 1 fuente de «" + nombreArchivo + "»: "
      : "Han entrado " + cargadas.length + " fuentes de «" +
        nombreArchivo + "»: ") + nombres + " (" + filas + ").";
  for (const fallo of subida.no_cargadas || []) {
    texto += " No entró «" + fallo.nombre + "»: " +
      motivoCorto(fallo.mensaje);
  }
  return texto;
}
const OPCION_POR_TIPO_ELECCION = {
  zip: "archivo_zip", sqlite: "tabla_sqlite", volcado_sql: "tabla_volcado",
  clave_json: "clave_json", hoja: "hoja_excel",
  separador_csv: "separador_csv",
};
const TITULO_POR_TIPO_ELECCION = {
  zip: "Elige el archivo a cargar",
  sqlite: "Elige la tabla a cargar",
  volcado_sql: "Elige la tabla a cargar",
  clave_json: "Elige la lista a cargar",
  hoja: "Elige la hoja a cargar",
  separador_csv: "Elige qué separa las columnas",
  ancho_fijo: "Define las columnas del archivo",
};
function pedirEleccion(eleccion, archivo, detalle, permitirVarias) {
  const focoPrevio = document.activeElement;
  const promesa = eleccion.tipo === "ancho_fijo"
    ? pedirColumnasAnchoFijo(eleccion, archivo, detalle)
    : pedirOpcionEleccion(eleccion, archivo, detalle, permitirVarias);
  return promesa.finally(() => {
    /* Retorno de foco a quien abrió el diálogo, si sigue en la página. */
    if (focoPrevio && document.contains(focoPrevio) &&
        typeof focoPrevio.focus === "function") focoPrevio.focus();
  });
}
function pedirOpcionEleccion(eleccion, archivo, detalle, permitirVarias) {
  return new Promise((resolver) => {
    const dialogo = $("dialogo-eleccion");
    const multiple = Boolean(permitirVarias) &&
      TIPOS_ELECCION_MULTIPLE.has(eleccion.tipo);
    const [singular, plural, articulo] = NOMBRE_ELECCION[eleccion.tipo] ||
      ["opción", "opciones", "una"];
    /* El título y el detalle llegan en plural; en elección única se
       dicen en singular, que es lo que esa ventana deja hacer. */
    const enSingular = (texto) => multiple
      ? texto : texto.replace("cuáles", "cuál");
    $("dialogo-eleccion-titulo").textContent = enSingular(
      eleccion.titulo || TITULO_POR_TIPO_ELECCION[eleccion.tipo] ||
      "Elige qué cargar");
    $("dialogo-eleccion-texto").textContent = enSingular(detalle ||
      ("Elige qué quieres cargar de «" + (archivo.name || "el archivo") +
       "»; se cargará tal cual, con todas sus filas."));
    const zona = $("eleccion-opciones");
    zona.innerHTML = "";
    const lineaMarcadas = $("eleccion-marcadas");
    const aceptar = $("eleccion-aceptar");
    let resuelto = false;
    const terminar = (valor) => {
      if (resuelto) return;
      resuelto = true;
      dialogo.oncancel = null;
      dialogo.onclick = null;
      aceptar.onclick = null;
      if (dialogo.open) dialogo.close();
      resolver(valor);
    };
    const casillas = [];
    function actualizarMarcadas() {
      const marcadas = casillas.filter((casilla) => casilla.checked).length;
      aceptar.disabled = marcadas === 0;
      lineaMarcadas.textContent = marcadas === 0
        ? "Marca al menos " + articulo + " " + singular +
          " para poder cargar."
        : marcadas === 1
          ? "Va a entrar 1 " + singular + ", como su propia fuente."
          : "Van a entrar " + marcadas + " " + plural +
            ", cada una como su propia fuente.";
    }
    for (const opcion of eleccion.opciones || []) {
      if (multiple) {
        const etiqueta = document.createElement("label");
        etiqueta.className = "opcion-eleccion-casilla";
        const casilla = document.createElement("input");
        casilla.type = "checkbox";
        casilla.value = opcion;
        casilla.addEventListener("change", actualizarMarcadas);
        const texto = document.createElement("span");
        texto.textContent = etiquetaEleccion(eleccion.tipo, opcion);
        etiqueta.append(casilla, texto);
        zona.appendChild(etiqueta);
        casillas.push(casilla);
      } else {
        const boton = document.createElement("button");
        boton.type = "button";
        boton.className = "boton secundario opcion-eleccion";
        boton.textContent = etiquetaEleccion(eleccion.tipo, opcion);
        boton.addEventListener("click", () => {
          const clave = OPCION_POR_TIPO_ELECCION[eleccion.tipo];
          terminar(clave ? { [clave]: opcion } : null);
        });
        zona.appendChild(boton);
      }
    }
    lineaMarcadas.hidden = !multiple;
    aceptar.hidden = !multiple;
    if (multiple) {
      actualizarMarcadas();
      aceptar.onclick = () => {
        const valores = casillas.filter((casilla) => casilla.checked)
          .map((casilla) => casilla.value);
        if (!valores.length) return;
        terminar({ varias: valores, tipo: eleccion.tipo,
          clave: OPCION_POR_TIPO_ELECCION[eleccion.tipo] });
      };
    }
    $("eleccion-cancelar").onclick = () => terminar(null);
    /* Pulsar fuera, Escape o atrás no cierran en silencio: se pregunta
       si seguro que quiere cerrar sin elegir, y seguir eligiendo deja
       la ventana como estaba, con sus marcas. Cancelar es gesto expreso
       y cierra sin preguntar. */
    let confirmandoCierre = false;
    async function pedirConfirmarCierre() {
      if (resuelto || confirmandoCierre) return;
      confirmandoCierre = true;
      const cerrar = await confirmarCapa({
        titulo: "¿Seguro que quieres cerrar sin elegir " + singular + "?",
        texto: "Si cierras ahora no se carga nada de «" +
          (archivo.name || "el archivo") + "». " + (multiple
            ? "Puedes seguir eligiendo y aceptar cuando lo tengas claro."
            : "Puedes seguir eligiendo y pulsar la opción que quieras " +
              "cuando lo tengas claro."),
        aceptar: "Cerrar sin cargar nada",
        cancelar: "Seguir eligiendo",
        neutro: true,
      });
      confirmandoCierre = false;
      if (cerrar) terminar(null);
      else {
        const destino = zona.querySelector("input, button") ||
          $("eleccion-cancelar");
        destino.focus({ preventScroll: true });
      }
    }
    dialogo.oncancel = (evento) => {
      evento.preventDefault();
      pedirConfirmarCierre();
    };
    dialogo.onclick = (evento) => {
      if (clicFueraDeDialogo(dialogo, evento)) pedirConfirmarCierre();
    };
    dialogo.showModal();
    const primera = zona.querySelector("input, button");
    if (primera) primera.focus();
    else $("eleccion-cancelar").focus();
  });
}
/* Ancho fijo: primeras líneas con regla de posiciones, tabla editable de
   columnas (nombre, desde, hasta; 1-based inclusivo), vista previa en
   vivo y validación en llano antes de enviar. */
let contadorFilasAncho = 0;
function columnasSugeridasAncho(lineas) {
  const linea = (lineas || []).find((l) => String(l).trim()) || "";
  const campos = [];
  const patron = /[^ \t]+(?: [^ \t]+)*(?= {2,}|\t|$)/g;
  let coincidencia;
  while ((coincidencia = patron.exec(linea)) && campos.length < 12) {
    campos.push({ nombre: "columna_" + (campos.length + 1),
      desde: coincidencia.index + 1,
      hasta: coincidencia.index + coincidencia[0].length });
    if (!coincidencia[0].length) patron.lastIndex += 1;
  }
  if (campos.length > 1) return campos;
  const longitud = Math.max(1, ...(lineas || []).map((l) => String(l).length));
  return [{ nombre: "columna_1", desde: 1, hasta: longitud }];
}
function pedirColumnasAnchoFijo(eleccion, archivo, detalle) {
  return new Promise((resolver) => {
    const dialogo = $("dialogo-ancho-fijo");
    const lineas = (eleccion.lineas || []).map((l) => String(l));
    $("dialogo-ancho-titulo").textContent = eleccion.titulo ||
      TITULO_POR_TIPO_ELECCION.ancho_fijo;
    $("dialogo-ancho-texto").textContent = detalle ||
      ("«" + (archivo.name || "El archivo") + "» es texto de ancho fijo: " +
       "cada columna ocupa siempre las mismas posiciones. Define dónde " +
       "empieza y termina cada una; la vista previa se actualiza al momento.");
    /* Regla de posiciones (decenas y unidades) sobre las líneas tal cual. */
    const longitud = Math.max(1, ...lineas.map((l) => l.length));
    let decenas = "";
    let unidades = "";
    for (let i = 1; i <= longitud; i++) {
      decenas += i % 10 === 0 ? String(Math.floor(i / 10) % 10) : " ";
      unidades += String(i % 10);
    }
    const pre = $("ancho-lineas");
    pre.innerHTML = "";
    const regla = document.createElement("span");
    regla.className = "regla-posiciones";
    regla.setAttribute("aria-hidden", "true");
    regla.textContent = decenas + "\n" + unidades + "\n";
    pre.appendChild(regla);
    pre.appendChild(document.createTextNode(lineas.join("\n")));
    const cuerpo = $("ancho-columnas");
    cuerpo.innerHTML = "";
    let resuelto = false;
    const terminar = (valor) => {
      if (resuelto) return;
      resuelto = true;
      dialogo.oncancel = null;
      if (dialogo.open) dialogo.close();
      resolver(valor);
    };
    function filas() {
      return Array.from(cuerpo.querySelectorAll("tr")).map((fila) => ({
        nombre: fila.querySelector("[data-ancho-nombre]"),
        desde: fila.querySelector("[data-ancho-desde]"),
        hasta: fila.querySelector("[data-ancho-hasta]"),
      }));
    }
    function renumerar() {
      filas().forEach((fila, indice) => {
        const n = indice + 1;
        fila.nombre.setAttribute("aria-label", "Nombre de la columna " + n);
        fila.desde.setAttribute("aria-label",
          "Posición desde la que empieza la columna " + n);
        fila.hasta.setAttribute("aria-label",
          "Posición hasta la que llega la columna " + n);
        const quitar = fila.nombre.closest("tr")
          .querySelector("[data-ancho-quitar]");
        quitar.setAttribute("aria-label", "Quitar la columna " + n);
      });
    }
    function validar() {
      const lista = filas();
      const errores = [];
      const columnas = [];
      const nombres = new Set();
      if (!lista.length) {
        errores.push({ mensaje: "Añade al menos una columna para poder cargar.",
          campo: $("ancho-anadir") });
      }
      lista.forEach((fila, indice) => {
        const n = indice + 1;
        const nombre = fila.nombre.value.trim();
        const desde = Number(fila.desde.value);
        const hasta = Number(fila.hasta.value);
        if (!nombre) {
          errores.push({ mensaje: "La columna " + n + " no tiene nombre: " +
            "escribe uno, por ejemplo «cliente».", campo: fila.nombre });
        } else if (nombres.has(nombre.toLowerCase())) {
          errores.push({ mensaje: "El nombre «" + nombre + "» está repetido: " +
            "cada columna necesita un nombre distinto.", campo: fila.nombre });
        } else nombres.add(nombre.toLowerCase());
        if (!Number.isInteger(desde) || desde < 1) {
          errores.push({ mensaje: "La columna " + n + " debe empezar en una " +
            "posición de 1 en adelante.", campo: fila.desde });
        }
        if (!Number.isInteger(hasta) || hasta < 1) {
          errores.push({ mensaje: "La columna " + n + " debe terminar en una " +
            "posición de 1 en adelante.", campo: fila.hasta });
        }
        if (Number.isInteger(desde) && Number.isInteger(hasta) &&
            desde >= 1 && hasta >= 1 && desde > hasta) {
          errores.push({ mensaje: "La columna " + n + " empieza en la posición " +
            desde + " y termina en la " + hasta + ": la posición de inicio " +
            "no puede ir después de la de fin.", campo: fila.hasta });
        }
        columnas.push({ nombre, desde, hasta });
      });
      const ordenadas = columnas
        .map((columna, indice) => ({ columna, indice }))
        .filter(({ columna }) => Number.isInteger(columna.desde) &&
          Number.isInteger(columna.hasta) && columna.desde <= columna.hasta)
        .sort((a, b) => a.columna.desde - b.columna.desde);
      for (let i = 1; i < ordenadas.length; i++) {
        const anterior = ordenadas[i - 1].columna;
        const actual = ordenadas[i].columna;
        if (actual.desde <= anterior.hasta) {
          errores.push({ mensaje: "Las columnas «" +
            (anterior.nombre || "sin nombre") + "» y «" +
            (actual.nombre || "sin nombre") + "» se solapan: la segunda " +
            "empieza en la posición " + actual.desde + " y la primera " +
            "llega hasta la " + anterior.hasta + ".",
            campo: lista[ordenadas[i].indice].desde });
        }
      }
      return { columnas, errores };
    }
    function pintarPrevia() {
      const { columnas } = validar();
      const cabecera = columnas.map((c) =>
        '<th scope="col">' + escapar(c.nombre || "(sin nombre)") + "</th>")
        .join("");
      const filasPrevia = lineas.map((linea) => "<tr>" + columnas.map((c) => {
        const valida = Number.isInteger(c.desde) && Number.isInteger(c.hasta) &&
          c.desde >= 1 && c.hasta >= c.desde;
        const valor = valida ? linea.slice(c.desde - 1, c.hasta).trim() : "";
        return "<td>" + escapar(valor || "—") + "</td>";
      }).join("") + "</tr>").join("");
      $("ancho-previa").innerHTML = columnas.length
        ? '<table class="datos"><thead><tr>' + cabecera +
          "</tr></thead><tbody>" + filasPrevia + "</tbody></table>"
        : '<p class="suave">Añade una columna para ver la vista previa.</p>';
    }
    function alCambiar() {
      const { errores } = validar();
      const caja = $("ancho-error");
      caja.hidden = !errores.length;
      caja.textContent = errores.length ? errores[0].mensaje : "";
      $("ancho-cargar").disabled = Boolean(errores.length);
      pintarPrevia();
    }
    function anadirFila(columna) {
      contadorFilasAncho += 1;
      const id = "ancho-columna-" + contadorFilasAncho;
      const fila = document.createElement("tr");
      fila.innerHTML =
        '<td><label class="solo-lector" for="' + id + '-nombre">Nombre</label>' +
        '<input type="text" id="' + id + '-nombre" data-ancho-nombre value="' +
        escapar(columna.nombre) + '"></td>' +
        '<td class="posicion"><label class="solo-lector" for="' + id +
        '-desde">Desde</label><input type="number" id="' + id +
        '-desde" data-ancho-desde min="1" step="1" value="' +
        escapar(columna.desde) + '"></td>' +
        '<td class="posicion"><label class="solo-lector" for="' + id +
        '-hasta">Hasta</label><input type="number" id="' + id +
        '-hasta" data-ancho-hasta min="1" step="1" value="' +
        escapar(columna.hasta) + '"></td>' +
        '<td class="quitar"><button type="button" class="boton secundario" ' +
        'data-ancho-quitar aria-label="Quitar esta columna">✕ Quitar</button></td>';
      cuerpo.appendChild(fila);
      fila.querySelectorAll("input").forEach((campo) =>
        campo.addEventListener("input", alCambiar));
      fila.querySelector("[data-ancho-quitar]")
        .addEventListener("click", () => {
          fila.remove();
          renumerar();
          alCambiar();
          const primera = cuerpo.querySelector("[data-ancho-nombre]");
          (primera || $("ancho-anadir")).focus();
        });
      renumerar();
      return fila;
    }
    for (const columna of columnasSugeridasAncho(lineas)) anadirFila(columna);
    $("ancho-anadir").onclick = () => {
      const { columnas } = validar();
      const desde = columnas.reduce((maximo, c) =>
        Number.isInteger(c.hasta) ? Math.max(maximo, c.hasta + 1) : maximo, 1);
      let n = columnas.length + 1;
      const usados = new Set(columnas.map((c) => c.nombre.toLowerCase()));
      while (usados.has("columna_" + n)) n += 1;
      const fila = anadirFila({ nombre: "columna_" + n, desde,
        hasta: desde + 9 });
      alCambiar();
      fila.querySelector("[data-ancho-nombre]").focus();
      fila.querySelector("[data-ancho-nombre]").select();
    };
    $("ancho-cargar").onclick = () => {
      const { columnas, errores } = validar();
      if (errores.length) {
        alCambiar();
        if (errores[0].campo) errores[0].campo.focus();
        return;
      }
      terminar({ columnas_ancho_fijo: columnas });
    };
    $("ancho-cancelar").onclick = () => terminar(null);
    /* Escape cancela sin cargar nada (evento cancel del diálogo). */
    dialogo.oncancel = () => terminar(null);
    alCambiar();
    dialogo.showModal();
    const primerNombre = cuerpo.querySelector("[data-ancho-nombre]");
    if (primerNombre) primerNombre.focus();
  });
}
/* Duplicado avisar y preguntar. Nombre ya en la mesa
   o contenido identico (huella del navegador cuando esta
   disponible): sustituir, mantener los dos como «(2)» o
   cancelar; nada se sustituye solo. Si el contenido tambien
   esta en otra celda, el dialogo lo avisa y la eleccion
   expresa se honra en el servidor (mantener_duplicado).*/
async function huellaArchivo(archivo) {
  if (!window.crypto || !crypto.subtle || !archivo.arrayBuffer) return "";
  try {
    const resumen = await crypto.subtle.digest(
      "SHA-256", await archivo.arrayBuffer());
    return [...new Uint8Array(resumen)]
      .map((b) => b.toString(16).padStart(2, "0")).join("");
  } catch (error) { return ""; }
}
function nombreLibreFuente(nombre, fuentes) {
  const usados = new Set(fuentes.map((f) => f.nombre.toLowerCase()));
  const punto = nombre.lastIndexOf(".");
  const base = punto > 0 ? nombre.slice(0, punto) : nombre;
  const extension = punto > 0 ? nombre.slice(punto) : "";
  for (let n = 2; ; n++) {
    const candidato = base + " (" + n + ")" + extension;
    if (!usados.has(candidato.toLowerCase())) return candidato;
  }
}
async function fuenteDuplicada(archivo) {
  const fuentes = ((estado.proyecto && estado.proyecto.fuentes) || [])
    .filter((f) => !f.sin_cargar &&
      (!f.origen || f.origen === "archivo") &&
      !quitarFuentesPendientes.has(f.id));
  const porNombre = fuentes.find(
    (f) => f.nombre.toLowerCase() === archivo.name.toLowerCase());
  const huella = await huellaArchivo(archivo);
  const conMismoContenido = huella
    ? fuentes.filter((f) => f.huella_sha256 === huella) : [];
  /* Si ese archivo ya entró por una tabla, hoja, archivo o lista de
     dentro, volver a subirlo es para traer otra: no se pregunta
     sustituir o mantener, se abre la ventana de elección y el
     servidor rechaza solo la que ya está. */
  const entroPorEleccion = (fuente) => {
    const opciones = fuente && fuente.detalle &&
      fuente.detalle.opciones_lectura;
    return Boolean(opciones) && ["tabla_volcado", "tabla_sqlite",
      "hoja_excel", "clave_json", "archivo_zip"]
      .some((clave) => clave in opciones);
  };
  if (conMismoContenido.length &&
      conMismoContenido.every(entroPorEleccion) &&
      (!porNombre || entroPorEleccion(porNombre))) return null;
  if (porNombre) {
    /* Segundo duplicado: el contenido nuevo puede ser idéntico
       al de otra celda distinta de la del nombre; el diálogo lo
       avisa antes de prometer la sustitución. */
    return { fuente: porNombre,
      identico: conMismoContenido.includes(porNombre),
      otraIdentica: conMismoContenido.find(
        (f) => f.id !== porNombre.id) || null };
  }
  if (!huella) return null;
  const porContenido = conMismoContenido[0];
  return porContenido
    ? { fuente: porContenido, identico: true,
        otraIdentica: conMismoContenido.find(
          (f) => f.id !== porContenido.id) || null }
    : null;
}
function pedirDuplicadoFuente(existente, archivo, identico, nombreLibre,
                              otraIdentica) {
  return new Promise((resolver) => {
    const dialogo = $("dialogo-duplicado-fuente");
    const ultimaCarga = (existente.cargas || [])[0];
    const horaNueva = archivo.lastModified
      ? new Date(archivo.lastModified).toLocaleString("es-ES",
          { timeZone: "Europe/Madrid", day: "2-digit", month: "2-digit",
            hour: "2-digit", minute: "2-digit" })
      : "";
    $("duplicado-fuente-texto").textContent =
      "«" + existente.nombre + "» ya está en la mesa" +
      (ultimaCarga
        ? " (llegó el " + fechaLegible(ultimaCarga.fecha) + ")"
        : "") +
      ". El nuevo" + (horaNueva ? " es del " + horaNueva : "") +
      " y pesa " + tamanoLegible(archivo.size) +
      (identico ? ", con el mismo contenido que el que ya está" : "") +
      (otraIdentica
        ? ". Ojo: el contenido nuevo es idéntico al de «" +
          otraIdentica.nombre + "», que ya está en la mesa y seguirá ahí"
        : "") +
      ". Nada se sustituye sin que tú lo digas.";
    $("duplicado-sustituir-nota").textContent =
      "La celda pasa a ser la nueva; el historial se conserva" +
      (otraIdentica
        ? " y quedará con el mismo contenido que «" +
          otraIdentica.nombre + "»"
        : "");
    $("duplicado-mantener-nota").textContent =
      "Entra como «" + nombreLibre + "», celda nueva";
    let resuelto = false;
    const focoPrevio = document.activeElement;
    const terminar = (valor) => {
      if (resuelto) return;
      resuelto = true;
      dialogo.oncancel = null;
      if (dialogo.open) dialogo.close();
      if (focoPrevio && document.contains(focoPrevio) &&
          typeof focoPrevio.focus === "function") focoPrevio.focus();
      resolver(valor);
    };
    $("duplicado-sustituir").onclick = () => terminar("sustituir");
    $("duplicado-mantener").onclick = () => terminar("mantener");
    $("duplicado-cancelar").onclick = () => terminar("cancelar");
    dialogo.oncancel = (evento) => {
      evento.preventDefault();
      terminar("cancelar");
    };
    dialogo.onclick = (evento) => {
      if (clicFueraDeDialogo(dialogo, evento)) terminar("cancelar");
    };
    dialogo.showModal();
    $("duplicado-cancelar").focus({ preventScroll: true });
  });
}
