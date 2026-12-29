"use strict";
let subiendoArchivo = false;
async function subirArchivo(archivo, enLote) {
  if (!archivo || subiendoArchivo)
    return { ok: false, tipo: "ocupado", mensaje: "ya se está cargando" };
  if (!extensionAdmitida(archivo.name)) {
    registrarErrorFuente(archivo.name,
      "su formato no está entre los admitidos", !enLote);
    if (!enLote) mensaje("mensaje-subida",
      "Ese archivo no se puede cargar: su formato no está entre los " +
      "admitidos. " + TEXTO_FORMATOS_ADMITIDOS +
      " Prueba con otro archivo; no se ha cargado nada.", "fallo");
    return { ok: false, tipo: "fallo",
      mensaje: "su formato no está entre los admitidos" };
  }
  /* Si la plantilla espera archivos en huecos, preguntar destino:
     soltar en la mesa no debe crear una fuente desconectada ni
     emparejar en silencio por nombre. */
  const huecos = ((estado.proyecto && estado.proyecto.fuentes) || [])
    .filter((f) => f.sin_cargar);
  let destinoHueco = null;
  if (huecos.length) {
    const opciones = huecos.map((f, i) => (i + 1) + ". " + f.nombre).join("\n");
    /* Preseleccionado solo el hueco cuyo nombre coincide con el
       fichero (sin acentos ni mayusculas, con o sin extension):
       aceptar el valor puesto nunca carga en el hueco equivocado.
       Si ninguno coincide, sin preseleccion: hay que escribirlo. */
    const claveNombre = (nombre) => sinAcentos(String(nombre || ""))
      .trim().toLowerCase();
    const claveSinExtension = (nombre) =>
      claveNombre(nombre).replace(/\.[a-z0-9]+$/, "");
    const indiceCoincide = huecos.findIndex((f) =>
      claveNombre(f.nombre) === claveNombre(archivo.name) ||
      claveSinExtension(f.nombre) === claveSinExtension(archivo.name));
    const eleccion = await pedirTextoCapa({
      titulo: "¿En qué hueco va «" + archivo.name + "»?",
      texto: "Este proyecto espera archivos en estos huecos: " +
        opciones.replace(/\n/g, " · ") + ". " +
        (indiceCoincide >= 0
          ? "Viene preseleccionado el " + (indiceCoincide + 1) +
            " porque su nombre coincide con tu fichero; cámbialo " +
            "si va en otro. "
          : "Ningún hueco se llama como tu fichero: escribe el " +
            "número del hueco que le toca. ") +
        "Escribe el número del hueco, o 0 para cargarlo como " +
        "fuente nueva. Cancelar no carga nada.",
      valor: indiceCoincide >= 0 ? String(indiceCoincide + 1) : "",
      aceptar: "Cargar ahí" });
    if (eleccion === null)
      return { ok: false, tipo: "cancelado", mensaje: "carga cancelada" };
    const numero = Number(eleccion);
    if (numero >= 1 && numero <= huecos.length) destinoHueco = huecos[numero - 1];
    else if (numero !== 0) {
      if (!enLote) mensaje("mensaje-subida",
        "Esa elección no vale: no se ha cargado nada.", "fallo");
      return { ok: false, tipo: "fallo", mensaje: "esa elección no vale" };
    }
  }
  /* Duplicado avisar y preguntar antes de tocar nada. */
  let rutaSubida = "/api/proyectos/" +
    encodeURIComponent(estado.proyectoId) + "/fuentes" +
    (destinoHueco ? "/" + encodeURIComponent(destinoHueco.id) + "/recargar" : "");
  let archivoEnviar = archivo;
  let opcionesSubida = null;
  let modoDuplicado = "";
  if (!destinoHueco) {
    const duplicado = await fuenteDuplicada(archivo);
    if (duplicado) {
      const nombreLibre = nombreLibreFuente(archivo.name,
        (estado.proyecto && estado.proyecto.fuentes) || []);
      const eleccion = await pedirDuplicadoFuente(
        duplicado.fuente, archivo, duplicado.identico, nombreLibre,
        duplicado.otraIdentica);
      if (eleccion === "cancelar") {
        if (!enLote) mensaje("mensaje-subida",
          "Duplicado cancelado: no ha entrado nada y la mesa " +
          "queda como estaba.", "aviso-msg");
        return { ok: false, tipo: "cancelado",
          mensaje: "duplicado cancelado" };
      }
      modoDuplicado = eleccion;
      if (eleccion === "sustituir") {
        rutaSubida = "/api/proyectos/" +
          encodeURIComponent(estado.proyectoId) + "/fuentes/" +
          encodeURIComponent(duplicado.fuente.id) + "/recargar";
        /* Elección expresa ya avisada: el servidor honra la
           sustitución aunque el contenido también esté en otra
           celda, igual que Mantener honra el «(2)». */
        opcionesSubida = { mantener_duplicado: true };
      } else {
        archivoEnviar = new File([archivo], nombreLibre,
          { type: archivo.type, lastModified: archivo.lastModified });
        opcionesSubida = { mantener_duplicado: true };
      }
    }
  }
  subiendoArchivo = true;
  mostrarEstadoCarga(archivoEnviar);
  mensaje("mensaje-subida", "", "exito");
  try {
    /* Los errores del servidor se enseñan tal cual vienen (p. ej. Parquet
       sin el extra instalado o un ZIP demasiado grande al descomprimir):
       son más precisos que cualquier texto genérico de la interfaz. */
    const subida = await enviarArchivoConEleccion(
      rutaSubida, archivoEnviar, opcionesSubida,
      !destinoHueco && modoDuplicado !== "sustituir");
    if (!subida) {
      if (!enLote) mensaje("mensaje-subida",
        "Carga cancelada: no se ha cargado nada.", "aviso-msg");
      return { ok: false, tipo: "cancelado", mensaje: "carga cancelada" };
    }
    olvidarErrorFuente(archivo.name);
    olvidarErrorFuente(archivoEnviar.name);
    await cargarLlegada();
    const avisos = (subida.avisos_archivo || []).join(" ");
    const totalAviso = subida.aviso && subida.aviso.total ? subida.aviso.total : 0;
    const estadoTexto = totalAviso
      ? "⚠ " + totalAviso + (totalAviso === 1 ? " valor no encaja" :
          " valores no encajan") + " con el tipo de su columna, míralos en Trabajo."
      : "";
    if (!enLote && subida.varias && subida.no_cargadas.length) {
      mensajeConTitular("mensaje-subida",
        "Han entrado " + subida.fuentes_cargadas.length + " de " +
          (subida.fuentes_cargadas.length + subida.no_cargadas.length) +
          " fuentes de «" + archivo.name + "»",
        resumenFuentesCargadas(subida, archivo.name, true) +
          (estadoTexto ? " " + estadoTexto : "") +
          (avisos ? " " + avisos : ""), "aviso-msg");
    } else if (!enLote) mensajeConIrA("mensaje-subida",
      subida.varias
        ? resumenFuentesCargadas(subida, archivo.name) +
          (estadoTexto ? " " + estadoTexto : "") +
          (avisos ? " " + avisos : "")
        : (modoDuplicado === "sustituir"
          ? "Fuente sustituida: "
          : modoDuplicado === "mantener"
            ? "Archivo cargado como «" + archivoEnviar.name + "»: "
            : "Archivo cargado: ") +
          subida.num_filas + (subida.num_filas === 1 ? " fila." : " filas.") +
          (estadoTexto ? " " + estadoTexto : "") +
          (avisos ? " " + avisos : ""), "trabajo");
    return { ok: true, subida, estadoTexto,
      avisos: avisos || "" };
  } catch (error) {
    registrarErrorFuente(archivo.name, error.message, !enLote);
    if (!enLote) mensaje("mensaje-subida", "", "exito");
    return { ok: false, tipo: "fallo", mensaje: error.message };
  }
  finally {
    subiendoArchivo = false;
    ocultarEstadoCarga();
    $("archivo-subida").value = "";
  }
}
/* Varios a la vez se cargan en serie por el mismo camino;
   cada uno con su elección y su hueco, y resumen veraz al final.
   Uno solo conserva su mensaje de siempre. */
let subiendoLote = false;
async function subirArchivos(archivos) {
  const lista = [...archivos];
  if (!lista.length || subiendoLote) return;
  if (lista.length === 1) {
    const resultado = await subirArchivo(lista[0]);
    ultimaTandaFuentes = { proyectoId: estado.proyectoId, soltados: 1,
      entraron: resultado.ok ? 1 : 0,
      noEntraron: !resultado.ok && resultado.tipo === "fallo" ? 1 : 0,
      cancelados: !resultado.ok && resultado.tipo === "cancelado" ? 1 : 0 };
    pintarFuentes();
    if (!resultado.ok && resultado.tipo === "fallo") mostrarErrorFuentes();
    return;
  }
  subiendoLote = true;
  const cargados = [];
  const noCargados = [];
  try {
    for (const archivo of lista) {
      const resultado = await subirArchivo(archivo, true);
      if (resultado.ok) cargados.push({ archivo, resultado });
      else noCargados.push({ archivo, resultado });
    }
  } finally { subiendoLote = false; }
  const fallos = noCargados.filter(
    (n) => n.resultado.tipo === "fallo");
  ultimaTandaFuentes = { proyectoId: estado.proyectoId,
    soltados: lista.length, entraron: cargados.length,
    noEntraron: fallos.length,
    cancelados: noCargados.length - fallos.length };
  const filas = cargados.reduce(
    (total, c) => total + (c.resultado.subida.num_filas || 0), 0);
  const conAvisos = cargados.filter(
    (c) => c.resultado.subida.aviso && c.resultado.subida.aviso.total);
  const avisoTipos = conAvisos.length
    ? " ⚠ " + conAvisos.length + (conAvisos.length === 1
        ? " trae valores que no encajan" : " traen valores que no encajan") +
      ", míralos en Trabajo."
    : "";
  /* Una elegida que no entra dentro de un archivo del lote también
     se dice, con su porqué: el lote no se da por bueno entero si
     algo quedó fuera. */
  const noEntraron = [];
  for (const n of noCargados) noEntraron.push(
    "No se cargó «" + n.archivo.name + "»: " +
    motivoCorto(n.resultado.mensaje));
  for (const c of cargados) {
    for (const fallo of c.resultado.subida.no_cargadas || [])
      noEntraron.push("De «" + c.archivo.name + "» no entró «" +
        fallo.nombre + "»: " + motivoCorto(fallo.mensaje));
  }
  pintarFuentes();
  if (cargados.length && noEntraron.length) {
    mensajeConTitular("mensaje-subida",
      "Han entrado " + cargados.length + " de " + lista.length +
        " archivos, pero no todo entró",
      filas + (filas === 1 ? " fila en total. " : " filas en total. ") +
        noEntraron.join(" ") + avisoTipos, "aviso-msg");
  } else if (cargados.length) {
    mensajeConIrA("mensaje-subida",
      cargados.length + " de " + lista.length +
        " archivos cargados: " + filas + " filas." + avisoTipos,
      "trabajo");
  } else {
    mensaje("mensaje-subida",
      "No se ha cargado ningún archivo de los " + lista.length + ". " +
        noEntraron.join(" "), "fallo");
  }
  /* Con error, manda la banda clara de arriba de la rejilla. */
  if (fallos.length) mostrarErrorFuentes();
  else $("mensaje-subida").focus();
}
$("boton-seleccionar-archivo").addEventListener("click", () =>
  $("archivo-subida").click());
/* La zona entera se toca en movil; el boton dicho en
   palabra sigue para lector y teclado, sin doble apertura. */
$("formulario-subida").addEventListener("click", (evento) => {
  if (!esMovilG82()) return;
  if (evento.target.closest("button,input,a,details,summary,label"))
    return;
  $("archivo-subida").click();
});
$("archivo-subida").addEventListener("change", (evento) => {
  if (evento.target.files.length) subirArchivos(evento.target.files);
});
$("formulario-subida").addEventListener("submit", (evento) => {
  evento.preventDefault();
  const entrada = $("archivo-subida");
  if (entrada.files.length) subirArchivos(entrada.files);
});
/* Desplegable de formatos; abrir no roba el foco ni mueve
   la mesa, y el estado se dice con palabra, chevron y borde. */
$("boton-formatos-admitidos").addEventListener("click", () => {
  const boton = $("boton-formatos-admitidos");
  const abierto = boton.getAttribute("aria-expanded") !== "true";
  boton.setAttribute("aria-expanded", String(abierto));
  $("lista-formatos-admitidos").hidden = !abierto;
  $("nota-formatos").hidden = !abierto;
  $("formatos-cerrado-ayuda").hidden = abierto;
  $("anticipo-formatos").textContent = abierto
    ? "Los 20, sin salir del panel" : "Excel, CSV, JSON y 17 más";
  $("accion-formatos").textContent = abierto ? "Ocultar lista" : "Ver lista";
});
const zonaCarga = $("formulario-subida");
let arrastreDentro = 0;
function pintarArrastre(activo) {
  zonaCarga.classList.toggle("activa", activo);
  const titulo = $("titulo-zona-carga");
  if (activo) titulo.textContent = "Suelta los archivos para cargarlos";
  else titulo.innerHTML = '<span class="texto-pc">Suelta aquí uno o ' +
    'varios archivos</span><span class="texto-movil">Toca para elegir ' +
    "archivos</span>";
}
zonaCarga.addEventListener("dragenter", (evento) => {
  evento.preventDefault();
  arrastreDentro += 1;
  pintarArrastre(true);
});
zonaCarga.addEventListener("dragover", (evento) => {
  evento.preventDefault();
  if (evento.dataTransfer) evento.dataTransfer.dropEffect = "copy";
  pintarArrastre(true);
});
zonaCarga.addEventListener("dragleave", () => {
  arrastreDentro = Math.max(0, arrastreDentro - 1);
  if (!arrastreDentro) pintarArrastre(false);
});
zonaCarga.addEventListener("drop", (evento) => {
  evento.preventDefault();
  arrastreDentro = 0;
  pintarArrastre(false);
  const archivos = evento.dataTransfer ? evento.dataTransfer.files : null;
  if (!archivos || !archivos.length) return;
  subirArchivos(archivos);
});
/* Soltar fuera de la zona nunca abre el archivo en el navegador. */
document.addEventListener("dragover", (evento) => evento.preventDefault());
document.addEventListener("drop", (evento) => evento.preventDefault());
/* ---------- 2 · Llegada: base de datos ---------- */
function tipoBaseDatosElegido() {
  const valor = $("bd-tipo").value;
  return estado.tiposBaseDatos.find((t) => String(t.id) === valor) || null;
}
function invalidarPruebaBaseDatos() {
  if (estado.baseDatosProbada) mensaje("mensaje-base-datos", "", "exito");
  estado.baseDatosProbada = false;
  const tablas = $("bd-tabla");
  tablas.innerHTML = '<option value="">Primero prueba la conexión</option>';
  tablas.disabled = true;
  $("bd-cargar").disabled = true;
}
function pintarTiposBaseDatos() {
  // El mismo desplegable en la llegada (bd-tipo) y en la salida (expbd-tipo),
  // conservando lo que ya esté elegido en cada uno.
  for (const id of ["bd-tipo", "expbd-tipo", "copia-bd-tipo"]) {
    const selector = $(id);
    if (!selector) continue;
    const anterior = selector.value;
    selector.innerHTML = '<option value="">Elige el tipo de base de datos…</option>' +
      estado.tiposBaseDatos.map((t) => '<option value="' + escapar(t.id) + '">' +
        escapar(t.nombre) + "</option>").join("");
    if (estado.tiposBaseDatos.some((t) => String(t.id) === anterior)) {
      selector.value = anterior;
    }
  }
}
async function cargarTiposBaseDatos(mensajeId) {
  if (estado.tiposBaseDatosCargados) { pintarTiposBaseDatos(); return; }
  try {
    const datos = await api("/api/bases-datos/tipos");
    estado.tiposBaseDatos = datos.tipos || [];
    estado.tiposBaseDatosCargados = true;
    pintarTiposBaseDatos();
  } catch (error) { mensaje(mensajeId || "mensaje-base-datos", error.message, "fallo"); }
}
$("tarjeta-base-datos").addEventListener("toggle", (evento) => {
  if (evento.target.open) cargarTiposBaseDatos();
});
$("bd-tipo").addEventListener("change", () => {
  const tipo = tipoBaseDatosElegido();
  invalidarPruebaBaseDatos();
  $("bd-campos").hidden = !tipo;
  if (!tipo) return;
  const esArchivo = Boolean(tipo.archivo);
  $("bd-archivo-envoltura").hidden = !esArchivo;
  $("bd-archivo-contrasena-envoltura").hidden = tipo.id !== "access";
  $("bd-servidor-envoltura").hidden = esArchivo;
  if (!esArchivo) $("bd-puerto").value = tipo.puerto || "";
  const guia = tipo.guia_solo_lectura || null;
  $("bd-guia-solo-lectura").hidden = !guia;
  if (guia) {
    $("bd-guia-texto").textContent = guia.texto || "";
    $("bd-guia-sql").textContent = guia.sql || "";
    $("bd-guia-sql").hidden = !guia.sql;
    $("bd-guia-refuerzo").textContent =
      "Refuerzo al leer: " + (guia.refuerzo || "") + ".";
  }
});
for (const id of ["bd-archivo", "bd-archivo-contrasena", "bd-servidor",
  "bd-puerto", "bd-nombre", "bd-usuario", "bd-contrasena"]) {
  $(id).addEventListener("input", invalidarPruebaBaseDatos);
}
function datosConexionBaseDatos() {
  const tipo = tipoBaseDatosElegido();
  if (!tipo) {
    errorEnCampo("mensaje-base-datos", "bd-tipo",
      "Elige primero el tipo de base de datos: es el desplegable de arriba.");
    return null;
  }
  if (tipo.archivo) {
    const ruta = $("bd-archivo").value.trim();
    if (!ruta) {
      errorEnCampo("mensaje-base-datos", "bd-archivo",
        "Escribe la ruta del archivo de la base de datos, por ejemplo C:\\datos\\ventas.db.");
      return null;
    }
    return { tipo: tipo.id, servidor: "", puerto: tipo.puerto || null,
      base_datos: ruta, usuario: "",
      contrasena: tipo.id === "access"
        ? $("bd-archivo-contrasena").value : "" };
  }
  const servidor = $("bd-servidor").value.trim();
  const nombre = $("bd-nombre").value.trim();
  if (!servidor || !nombre) {
    errorEnCampo("mensaje-base-datos", servidor ? "bd-nombre" : "bd-servidor",
      servidor
        ? "Falta el nombre de la base de datos: escríbelo en su campo."
        : "Falta el servidor: escribe dónde está la base de datos, por ejemplo localhost.");
    return null;
  }
  const puerto = parseInt($("bd-puerto").value, 10) || tipo.puerto || null;
  if (puerto !== null && (puerto < 1 || puerto > 65535)) {
    errorEnCampo("mensaje-base-datos", "bd-puerto",
      "El puerto debe ser un número entre 1 y 65535: revisa ese campo.");
    return null;
  }
  return { tipo: tipo.id, servidor, puerto, base_datos: nombre,
    usuario: $("bd-usuario").value.trim(), contrasena: $("bd-contrasena").value };
}
$("bd-probar").addEventListener("click", async () => {
  const datos = datosConexionBaseDatos();
  if (!datos) return;
  if (datos.servidor && !esEsteEquipo(datos.servidor) &&
      !await pedirPermisoSalida("bd", "el servidor «" + datos.servidor + "»",
        "mensaje-base-datos")) return;
  const boton = $("bd-probar");
  boton.disabled = true;
  try {
    const resultado = await apiJson("/api/proyectos/" +
      encodeURIComponent(estado.proyectoId) + "/fuentes/base-datos/probar", "POST", datos);
    if (!resultado.ok) {
      invalidarPruebaBaseDatos();
      mensaje("mensaje-base-datos",
        resultado.mensaje || "No se ha podido conectar con la base de datos.", "fallo");
      return;
    }
    const tablas = (resultado.tablas || []).map((t) =>
      typeof t === "object" && t !== null ? (t.nombre || "") : String(t)).filter(Boolean);
    estado.baseDatosProbada = true;
    const selector = $("bd-tabla");
    if (!tablas.length) {
      selector.innerHTML = '<option value="">No se ha encontrado ninguna tabla</option>';
      selector.disabled = true;
      $("bd-cargar").disabled = true;
      mensaje("mensaje-base-datos", (resultado.mensaje ? resultado.mensaje + " " : "") +
        "Pero no se ha encontrado ninguna tabla que cargar.", "aviso-msg");
      return;
    }
    selector.innerHTML = '<option value="">Elige la tabla…</option>' + tablas.map((t) =>
      '<option value="' + escapar(t) + '">' + escapar(t) + "</option>").join("");
    selector.disabled = false;
    if (tablas.length === 1) selector.value = tablas[0];
    $("bd-cargar").disabled = !selector.value;
    mensaje("mensaje-base-datos",
      resultado.mensaje || "Conexión correcta.", "exito");
  } catch (error) {
    invalidarPruebaBaseDatos();
    mensaje("mensaje-base-datos", error.message, "fallo");
  } finally { boton.disabled = false; }
});
$("bd-tabla").addEventListener("change", () => {
  $("bd-cargar").disabled = !(estado.baseDatosProbada && $("bd-tabla").value);
});
$("formulario-base-datos").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const tabla = $("bd-tabla").value;
  if (!estado.baseDatosProbada || !tabla) {
    mensaje("mensaje-base-datos",
      "Prueba primero la conexión y elige una tabla.", "fallo");
    return;
  }
  const datos = datosConexionBaseDatos();
  if (!datos) return;
  if (datos.servidor && !esEsteEquipo(datos.servidor) &&
      !await pedirPermisoSalida("bd", "el servidor «" + datos.servidor + "»",
        "mensaje-base-datos")) return;
  const boton = $("bd-cargar");
  boton.disabled = true;
  try {
    const cargadaBd = await apiJson("/api/proyectos/" +
      encodeURIComponent(estado.proyectoId) +
      "/fuentes/base-datos", "POST", Object.assign({}, datos,
        { tabla, guardar_llave: $("bd-guardar-llave").checked }));
    await cargarLlegada();
    mensaje("mensaje-base-datos",
      "Tabla «" + tabla + "» cargada." +
      (cargadaBd.aviso_llave ? " " + cargadaBd.aviso_llave : ""),
      cargadaBd.aviso_llave ? "fallo" : "exito");
  } catch (error) { mensaje("mensaje-base-datos", error.message, "fallo"); }
  finally {
    $("bd-contrasena").value = "";
    $("bd-archivo-contrasena").value = "";
    boton.disabled = !(estado.baseDatosProbada && $("bd-tabla").value);
  }
});

/* ---------- 2 · Llegada: API web ---------- */
$("api-pide-clave").addEventListener("change", (evento) => {
  $("api-nota-clave-ayuda").hidden = !evento.target.checked;
  $("api-clave-envoltura").hidden = !evento.target.checked;
  if (!evento.target.checked) $("api-clave").value = "";
});
function datosApi() {
  const entrada = $("api-direccion");
  if (!entrada.value.trim() || !entrada.checkValidity()) {
    errorEnCampo("mensaje-api", "api-direccion",
      "Escribe la dirección completa del servicio, empezando por https://.");
    return null;
  }
  return { direccion: entrada.value.trim(),
    pide_clave: $("api-pide-clave").checked,
    clave: $("api-pide-clave").checked ? $("api-clave").value : "",
    guardar_llave: $("api-guardar-llave").checked };
}
$("api-vista-previa").addEventListener("click", async () => {
  const datos = datosApi();
  if (!datos) return;
  if (!await pedirPermisoSalida("api", "«" + datos.direccion + "»",
      "mensaje-api")) return;
  const boton = $("api-vista-previa");
  boton.disabled = true;
  try {
    const previa = await apiJson("/api/proyectos/" +
      encodeURIComponent(estado.proyectoId) + "/fuentes/api/vista-previa", "POST", datos);
    const nota = $("api-nota-clave");
    nota.hidden = !previa.nota_clave;
    nota.textContent = previa.nota_clave || "";
    const filas = previa.filas || [];
    const total = previa.total === undefined || previa.total === null
      ? filas.length : previa.total;
    $("api-previa").innerHTML = '<p class="suave">Primeras ' +
      Math.min(filas.length, 5) + " filas de " + total + " en total:</p>" +
      '<div class="tabla-envoltura tabla-pequena" tabindex="0" role="region" aria-label="Tabla de datos">' +
      tablaHtml(previa.columnas || [], filas.slice(0, 5)) + "</div>";
    mensaje("mensaje-api",
      "Vista previa lista.", "exito");
  } catch (error) { mensaje("mensaje-api", error.message, "fallo"); }
  finally { boton.disabled = false; }
});
$("formulario-api").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const datos = datosApi();
  if (!datos) return;
  if (!await pedirPermisoSalida("api", "«" + datos.direccion + "»",
      "mensaje-api")) return;
  try {
    const cargadaApi = await apiJson("/api/proyectos/" +
      encodeURIComponent(estado.proyectoId) +
      "/fuentes/api", "POST", datos);
    await cargarLlegada();
    mensaje("mensaje-api",
      "API web cargada." +
      (cargadaApi.aviso_llave ? " " + cargadaApi.aviso_llave : ""),
      cargadaApi.aviso_llave ? "fallo" : "exito");
  } catch (error) { mensaje("mensaje-api", error.message, "fallo"); }
  finally { $("api-clave").value = ""; }
});

/* ---------- 2 · Llegada: dirección web de un archivo ---------- */
$("formulario-url").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const direccion = $("url-direccion").value.trim();
  if (!direccion || !$("url-direccion").checkValidity()) {
    errorEnCampo("mensaje-url", "url-direccion",
      "Pega la dirección completa del archivo, empezando por https://.");
    return;
  }
  if (!await pedirPermisoSalida("url", "«" + direccion + "»",
      "mensaje-url")) return;
  try {
    await apiJson("/api/proyectos/" + encodeURIComponent(estado.proyectoId) +
      "/fuentes/url", "POST", { direccion });
    await cargarLlegada();
    mensaje("mensaje-url",
      "Archivo cargado.", "exito");
  } catch (error) { mensaje("mensaje-url", error.message, "fallo"); }
});

/* ---------- 2 · Llegada: Google Sheets ---------- */
/* Muestra A: botón principal que abre el selector oficial de Google y
   enlace debajo como vía secundaria. La hoja elegida vive en memoria de
   la página; cancelar o pegar un enlace malo no la pierde. */
function reiniciarPestanasSheets(texto) {
  const selector = $("sheets-pestana");
  selector.innerHTML = '<option value="">' + escapar(texto || "Primero elige una hoja") +
    "</option>";
  selector.disabled = true;
  $("sheets-cargar").disabled = true;
}
function mostrarHojaElegidaSheets() {
  const hoja = estado.hojaSheets;
  $("sheets-elegir").hidden = Boolean(hoja);
  $("sheets-elegida").hidden = !hoja;
  if (hoja) {
    $("sheets-nombre-hoja").textContent = hoja.nombre;
    $("sheets-origen-hoja").textContent = hoja.via === "enlace"
      ? "Hoja del enlace pegado" : "Hoja elegida en la ventana de Google";
  }
}
async function cargarPestanasSheets(hojaId, nombreSugerido, via) {
  const anterior = estado.hojaSheets;
  try {
    const datos = await api("/api/google/hojas/" + encodeURIComponent(hojaId) + "/pestanas");
    const pestanas = (datos.pestanas || []).map((p) =>
      typeof p === "object" && p !== null ? (p.nombre || p.titulo || "") : String(p))
      .filter(Boolean);
    if (!pestanas.length) {
      mensaje("mensaje-sheets",
        "La hoja elegida no tiene pestañas que cargar." +
        (anterior ? " Sigue elegida «" + anterior.nombre + "»." : ""), "fallo");
      return false;
    }
    estado.hojaSheets = {
      id: hojaId,
      nombre: datos.titulo || nombreSugerido || "Hoja de Google",
      via: via || "selector",
    };
    mostrarHojaElegidaSheets();
    const selector = $("sheets-pestana");
    selector.innerHTML = '<option value="">Elige la pestaña…</option>' + pestanas.map((p) =>
      '<option value="' + escapar(p) + '">' + escapar(p) + "</option>").join("");
    selector.disabled = false;
    if (pestanas.length === 1) selector.value = pestanas[0];
    else if (anterior && anterior.id === hojaId && pestanas.includes(anterior.pestana))
      selector.value = anterior.pestana;
    estado.hojaSheets.pestana = selector.value;
    $("sheets-cargar").disabled = !selector.value;
    mensaje("mensaje-sheets", "Hoja elegida: " + estado.hojaSheets.nombre +
      ". Elige la pestaña y carga los datos.", "exito");
    return true;
  } catch (error) {
    mensaje("mensaje-sheets", error.message +
      (anterior ? " Sigue elegida «" + anterior.nombre + "»." : ""), "fallo");
    return false;
  }
}
function avisoCancelarSelectorSheets() {
  const hoja = estado.hojaSheets;
  mensaje("mensaje-sheets", hoja
    ? "No has cambiado de hoja: sigue elegida «" + hoja.nombre + "»."
    : "No has elegido ninguna hoja. Puedes intentarlo de nuevo o pegar el enlace de la hoja.",
    "aviso-msg");
}
let cargandoSelectorGoogle = null;
function cargarSelectorGoogle() {
  if (window.google && window.google.picker) return Promise.resolve();
  if (cargandoSelectorGoogle) return cargandoSelectorGoogle;
  cargandoSelectorGoogle = new Promise((resolver, rechazar) => {
    const guion = document.createElement("script");
    guion.src = "https://apis.google.com/js/api.js";
    guion.onload = () => {
      if (window.gapi && window.gapi.load)
        window.gapi.load("picker", { callback: resolver, onerror: rechazar });
      else rechazar(new Error("sin selector"));
    };
    guion.onerror = rechazar;
    document.head.appendChild(guion);
  }).catch((error) => { cargandoSelectorGoogle = null; throw error; });
  return cargandoSelectorGoogle;
}
async function abrirSelectorSheets() {
  /* Un solo permiso de salida para todo el camino: elegir en la
     ventana de Google, traer las pestañas de la hoja elegida y
     cargarla. Al elegir no se vuelve a preguntar. */
  if (!await pedirPermisoSalida("sheets-selector",
      "Google, para elegir tu hoja en su ventana, traer sus pestañas " +
      "y cargar la que elijas; solo se abrirá esa hoja",
      "mensaje-sheets")) return;
  const botones = [$("sheets-elegir-hoja"), $("sheets-cambiar-hoja")];
  botones.forEach((b) => { b.disabled = true; });
  try {
    const datos = await api("/api/google/selector", { method: "POST" });
    await cargarSelectorGoogle();
    const vista = new google.picker.DocsView(google.picker.ViewId.SPREADSHEETS)
      .setMimeTypes("application/vnd.google-apps.spreadsheet")
      .setSelectFolderEnabled(false)
      .setIncludeFolders(false);
    const selector = new google.picker.PickerBuilder()
      .addView(vista)
      .setAppId(datos.numero_proyecto)
      .setDeveloperKey(datos.clave_api)
      .setOAuthToken(datos.token)
      .setOrigin(window.location.protocol + "//" + window.location.host)
      .setTitle("Elige una hoja de cálculo")
      .setCallback(async (respuesta) => {
        const accion = respuesta[google.picker.Response.ACTION];
        if (accion === google.picker.Action.CANCEL) {
          avisoCancelarSelectorSheets();
          return;
        }
        if (accion !== google.picker.Action.PICKED) return;
        const documento = (respuesta[google.picker.Response.DOCUMENTS] || [])[0];
        if (!documento || !documento.id) { avisoCancelarSelectorSheets(); return; }
        await cargarPestanasSheets(documento.id, documento.name || "", "selector");
      })
      .build();
    selector.setVisible(true);
  } catch (error) {
    mensaje("mensaje-sheets",
      error && error.estadoHttp ? error.message
        : "No se ha podido abrir el selector de Google. Comprueba tu " +
          "conexión a internet e inténtalo de nuevo; también puedes " +
          "pegar el enlace de una hoja ya elegida antes.",
      "fallo");
  } finally {
    botones.forEach((b) => { b.disabled = Boolean(estado.selectorSheetsSinUso); });
  }
}
function pintarFaltaSheets(idLista, falta) {
  const lista = $(idLista);
  lista.innerHTML = "";
  (falta || []).forEach((itemOriginal) => {
    /* Etiqueta corta en pantalla para que cada dato quepa en su
       línea también en móvil; el dato entero consta en el estado. */
    const item = itemOriginal
      .replace("clave del navegador:", "clave navegador:")
      .replace("número de proyecto:", "número proyecto:")
      .replace("dirección de vuelta:", "dirección vuelta:");
    const linea = document.createElement("li");
    const corte = item.indexOf(": ");
    if (corte > 0) {
      linea.appendChild(document.createTextNode(item.slice(0, corte + 2)));
      const variable = document.createElement("code");
      variable.textContent = item.slice(corte + 2);
      linea.appendChild(variable);
    } else {
      linea.textContent = item;
    }
    lista.appendChild(linea);
  });
  lista.hidden = !(falta || []).length;
}
async function cargarEstadoGoogle(forzar) {
  if (estado.googleEstadoCargado && !forzar) return true;
  try {
    const datos = await api("/auth/google/estado");
    estado.googleEstadoCargado = true;
    $("sheets-comprobando").hidden = true;
    $("sheets-sin-configurar").hidden = Boolean(datos.conectado) || datos.configurado !== false;
    $("sheets-sin-conectar").hidden = Boolean(datos.conectado) || datos.configurado === false;
    $("sheets-conectado").hidden = !datos.conectado;
    /* Qué falta se avisa antes de conectar, no solo después: sin
       nada configurado se nombra todo y sin conectar se nombra lo
       del selector, cada dato en su línea corta con su variable. */
    pintarFaltaSheets("sheets-falta-configuracion",
      datos.falta_configuracion || datos.falta_selector);
    const avisoSinConectar = $("sheets-aviso-sin-conectar");
    avisoSinConectar.hidden = datos.selector_preparado !== false;
    pintarFaltaSheets("sheets-falta-sin-conectar", datos.falta_selector);
    if (datos.conectado) {
      const correo = datos.correo || "tu cuenta de Google";
      $("sheets-correo").textContent = correo;
      $("sheets-correo").title = correo;
      const aviso = $("sheets-aviso-selector");
      const sinUso = Boolean(datos.reconectar) || datos.selector_preparado === false;
      estado.selectorSheetsSinUso = sinUso;
      $("sheets-elegir-hoja").disabled = sinUso;
      $("sheets-cambiar-hoja").disabled = sinUso;
      $("sheets-reconectar").hidden = !datos.reconectar;
      if (datos.reconectar) {
        $("sheets-aviso-selector-titulo").textContent =
          "Tu conexión con Google es de antes.";
        $("sheets-aviso-selector-texto").textContent =
          "Conecta de nuevo una vez para elegir hojas.";
        pintarFaltaSheets("sheets-falta-selector", []);
        aviso.hidden = false;
      } else if (datos.selector_preparado === false) {
        $("sheets-aviso-selector-titulo").textContent =
          "Falta preparar el selector en .env:";
        $("sheets-aviso-selector-texto").textContent = "";
        pintarFaltaSheets("sheets-falta-selector", datos.falta_selector);
        aviso.hidden = false;
      } else {
        aviso.hidden = true;
      }
      mostrarHojaElegidaSheets();
    }
    return true;
  } catch (error) {
    estado.googleEstadoCargado = false;
    $("sheets-comprobando").hidden = true;
    mensaje("mensaje-sheets", error.message, "fallo");
    return false;
  }
}
$("tarjeta-sheets").addEventListener("toggle", (evento) => {
  if (evento.target.open) cargarEstadoGoogle(false);
});
document.querySelectorAll('a[href="/auth/google/login"]').forEach((enlace) =>
  enlace.addEventListener("click", async (evento) => {
    evento.preventDefault();
    if (await pedirPermisoSalida("sheets-conectar",
        "Google, para conectar tu cuenta y poder elegir tus hojas",
        "mensaje-sheets")) location.href = enlace.href;
  }));
$("sheets-desconectar").addEventListener("click", async () => {
  try {
    await api("/auth/google/desconectar", { method: "POST" });
    estado.hojaSheets = null;
    $("sheets-direccion").value = "";
    reiniciarPestanasSheets();
    mostrarHojaElegidaSheets();
    if (await cargarEstadoGoogle(true)) {
      mensaje("mensaje-sheets", "Cuenta de Google desconectada correctamente.", "exito");
    }
  } catch (error) { mensaje("mensaje-sheets", error.message, "fallo"); }
});
$("sheets-elegir-hoja").addEventListener("click", abrirSelectorSheets);
$("sheets-cambiar-hoja").addEventListener("click", abrirSelectorSheets);
async function usarEnlaceSheets() {
  const direccion = $("sheets-direccion").value.trim();
  const coincidencia = direccion.match(
    /^https?:\/\/[^/]*\.google\.com\/(?:spreadsheets\/d|file\/d)\/([a-zA-Z0-9-_]+)/);
  if (!coincidencia) {
    errorEnCampo("mensaje-sheets", "sheets-direccion",
      "Este enlace no parece de una hoja de Google. Abre la hoja en el " +
      "navegador, copia el enlace de la barra de arriba y pégalo entero aquí." +
      (estado.hojaSheets
        ? " Sigue elegida «" + estado.hojaSheets.nombre + "»." : ""));
    return;
  }
  if (!await pedirPermisoSalida("sheets", "Google Sheets, para traer las " +
      "pestañas de la hoja del enlace", "mensaje-sheets")) return;
  await cargarPestanasSheets(coincidencia[1], "", "enlace");
}
$("sheets-usar-enlace").addEventListener("click", usarEnlaceSheets);
$("sheets-direccion").addEventListener("keydown", (evento) => {
  if (evento.key === "Enter") { evento.preventDefault(); usarEnlaceSheets(); }
});
$("sheets-pestana").addEventListener("change", () => {
  if (estado.hojaSheets) estado.hojaSheets.pestana = $("sheets-pestana").value;
  $("sheets-cargar").disabled = !$("sheets-pestana").value;
});
$("formulario-sheets").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const pestana = $("sheets-pestana").value;
  const hoja = estado.hojaSheets;
  if (!pestana || !hoja) {
    mensaje("mensaje-sheets", "Elige primero una hoja y una pestaña.", "fallo");
    return;
  }
  try {
    await apiJson("/api/proyectos/" + encodeURIComponent(estado.proyectoId) +
      "/fuentes/sheets", "POST", { hoja_id: hoja.id, pestana });
    await cargarLlegada();
    mensaje("mensaje-sheets",
      "Datos cargados en Trabajo: «" + hoja.nombre + "» · " + pestana + ".", "exito");
  } catch (error) { mensaje("mensaje-sheets", error.message, "fallo"); }
});

/* ---------- 3 · Trabajo: lienzo ---------- */
const accionDe = (id) => {
  for (const grupo of estado.menu) {
    for (const accion of grupo.acciones) if (accion.id === id) return accion;
  }
  return null;
};
const nodoDe = (id) => estado.flujo.nodos.find((n) => n.id === id) || null;
const entradasDe = (nodo) => nodo.tipo === "accion" || nodo.tipo === "repetir"
  ? ((accionDe(nodo.accion) || {}).max_entradas ??
     (accionDe(nodo.accion) || {}).num_entradas ?? 1)
  : (nodo.tipo === "salida" ? 1 : 0);
const hijosDe = (caja) => estado.flujo.nodos.filter((n) => n.padre_id === caja.id);
const esPuertoCaja = (c) => String(c.salida || "").startsWith("entrada_") ||
  c.salida === "salida_caja";
const cajaAbiertaNodo = () => estado.cajaAbierta
  ? nodoDe(estado.cajaAbierta) : null;

async function cargarTrabajo() {
  try {
    if (!estado.menu.length) {
      const menu = await api("/api/menu");
      estado.menu = menu.grupos || [];
      pintarCintaPasos();
    }
    await refrescarProyecto();
    /* Recargar la mesa del proyecto activo (también al reabrirlo)
       conserva su selección: solo cambiar de proyecto la limpia. */
    const seleccionPrevia = estado.nodosSeleccionados;
    estado.flujo = await api("/api/proyectos/" +
      encodeURIComponent(estado.proyectoId) + "/flujo");
    estado.conexionSeleccionada = null;
    reiniciarHistorial();
    estado.nodosSeleccionados = seleccionPrevia.filter((id) => nodoDe(id));
    pintarLienzo();
    pintarAvisosMigracion(estado.flujo.avisos_migracion);
    if (estado.flujo.ejecucion) aplicarEjecucion(estado.flujo.ejecucion, false);
    validarSeleccionPanel();
    pintarPanelDatos();
    if (listaPasosVisible) pintarListaPasos();
  } catch (error) { mensaje("mensaje-lienzo", error.message, "fallo"); }
}
/* Panel superior de pasos: cinta
   recogida por grupos que se despliega superpuesta sin mover el lienzo,
   buscador con sinónimos y «Fijar abierto» como bandeja que empuja.
   Grupos y contadores salen del menú (Limpiar 12, Unir tablas 4,
   Operaciones 17); nada aquí fija cifras ni nombres viejos. */
const ETIQUETAS_GRUPO = {
  "Limpiar": "Limpiar", "Unir tablas": "Unir tablas",
  "Operaciones": "Operaciones",
  /* Nombres anteriores, por si un menú viejo aún los trae. */
  "Limpieza": "Limpiar", "Uniones": "Unir tablas",
};
const etiquetaGrupo = (grupo) => ETIQUETAS_GRUPO[grupo] || grupo;
/* La familia de color es interna: Limpiar y Unir tablas reutilizan los
   tonos ya calculados para claro y oscuro. */
const FAMILIAS_GRUPO = {
  "Limpiar": "familia-limpieza", "Limpieza": "familia-limpieza",
  "Unir tablas": "familia-uniones", "Uniones": "familia-uniones",
  "Operaciones": "familia-operaciones",
};
const familiaGrupo = (grupo) => FAMILIAS_GRUPO[grupo] ||
  "familia-" + sinAcentos(grupo).replace(/[^a-z]+/g, "-");
estado.panelPasos = { grupo: null, buscando: false, fijado: false };
/*El contenido movil corta en 760. Redimensionar cruzando el corte no cambia la
   vista a traicion: solo entrar en Trabajo nace en lista. */
const esMovilG82 = () =>
  window.matchMedia("(max-width: 760px)").matches;

/* Repintar la cinta recrea los chips; si el
   foco estaba en uno, pasa a su equivalente vivo (misma familia
   o Avanzada) en vez de caer a BODY. */
function claveChipPasos(elemento) {
  if (!elemento || !elemento.dataset) return null;
  if (elemento.dataset.grupoPasos)
    return '[data-grupo-pasos="' +
      CSS.escape(elemento.dataset.grupoPasos) + '"]';
  if (elemento.dataset.zonaAvanzada) return "[data-zona-avanzada]";
  return null;
}
function controlVivoPasos(elemento) {
  if (!elemento) return null;
  if (elemento.isConnected) return elemento;
  const selector = claveChipPasos(elemento);
  if (selector) return document.querySelector(selector);
  if (elemento.id) return document.getElementById(elemento.id);
  return null;
}
function pintarCintaPasos() {
  const activo = document.activeElement;
  const selectorFoco = activo && $("grupos-pasos").contains(activo)
    ? claveChipPasos(activo) : null;
  const buscador = $("buscador-acciones");
  if (buscador) buscador.setAttribute("aria-expanded",
    String(Boolean(estado.panelPasos.buscando)));
  $("grupos-pasos").innerHTML = estado.menu.map((grupo) => {
    const abierto = estado.panelPasos.grupo === grupo.grupo &&
      !estado.panelPasos.buscando;
    return '<button type="button" class="chip-grupo ' + familiaGrupo(grupo.grupo) +
      '" data-grupo-pasos="' + escapar(grupo.grupo) + '" aria-expanded="' +
      String(abierto) + '" aria-controls="panel-pasos">' +
      '<span class="punto-familia" aria-hidden="true"></span>' +
      escapar(etiquetaGrupo(grupo.grupo)) +
      '<span class="contador-grupo"> (' + grupo.acciones.length + ")</span>" +
      '<span aria-hidden="true">' + (abierto ? "▴" : "▾") + "</span></button>";
  }).join("");
  /* La zona avanzada va senalada en la barra, junto a las
     familias y Salida; solo se abre si se pide. */
  const avanzadaAbierta = estado.panelPasos.grupo === "__avanzada" &&
    !estado.panelPasos.buscando;
  $("grupos-pasos").innerHTML +=
    '<button type="button" class="chip-grupo chip-avanzada" ' +
    'data-zona-avanzada="1" aria-expanded="' + String(avanzadaAbierta) +
    '" aria-controls="panel-pasos">' +
    '<span class="punto-familia" aria-hidden="true"></span>Avanzada' +
    '<span aria-hidden="true">' + (avanzadaAbierta ? "▴" : "▾") +
    "</span></button>";
  const chipAvanzada = $("grupos-pasos").querySelector("[data-zona-avanzada]");
  chipAvanzada.addEventListener("click", () => {
    if (esMovilG82()) { abrirAnadirMovil("__avanzada", "", chipAvanzada); return; }
    if (estado.panelPasos.grupo === "__avanzada" &&
        !estado.panelPasos.buscando) cerrarPanelPasos(chipAvanzada);
    else abrirZonaAvanzada(false);
  });
  chipAvanzada.addEventListener("keydown", (evento) => {
    if (evento.key === "ArrowDown") {
      evento.preventDefault();
      abrirZonaAvanzada(true);
    }
  });
  $("grupos-pasos").querySelectorAll("[data-grupo-pasos]").forEach((chip) => {
    chip.addEventListener("click", () => {
      if (esMovilG82()) {
        abrirAnadirMovil(chip.dataset.grupoPasos, "", chip); return;
      }
      if (estado.panelPasos.grupo === chip.dataset.grupoPasos &&
          !estado.panelPasos.buscando) cerrarPanelPasos(chip);
      else abrirGrupoPasos(chip.dataset.grupoPasos, false);
    });
    chip.addEventListener("keydown", (evento) => {
      if (evento.key === "ArrowDown") {
        evento.preventDefault();
        abrirGrupoPasos(chip.dataset.grupoPasos, true);
      }
    });
  });
  if (selectorFoco) {
    const vivo = document.querySelector(selectorFoco);
    if (vivo) vivo.focus();
  }
}

/* Trazo medio: todo icono de familia/nodo/formato es SVG de
   trazo 1.8 (viewBox 24), no glifo de texto suelto. Cada glifo del
   catalogo (tambien </>, {}, Aa, á, Σ, Py…) tiene su dibujo de
   trazo; el desconocido cae a un rombo de trazo, nunca a texto. */
function iconoTrazoMedio(glifo) {
  const trazos = {
    "▦": '<rect x="4" y="4" width="16" height="16" rx="2"/><path d="M4 10h16M4 15h16M10 4v16M15 4v16"/>',
    "▤": '<rect x="4" y="4" width="16" height="16" rx="2"/><path d="M4 9h16M8 13h8M8 17h5"/>',
    "▣": '<rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/>',
    "▥": '<rect x="4" y="4" width="16" height="16" rx="2"/><path d="M9 4v16M15 4v16"/>',
    "◆": '<path d="M12 3l7 9-7 9-7-9z"/>',
    "●": '<circle cx="12" cy="12" r="7"/>',
    "→": '<path d="M4 12h15m0 0-6-6m6 6-6 6"/>',
    "↻": '<path d="M20 12a8 8 0 1 1-2.3-5.6M20 3v5h-5"/>',
    "⇄": '<path d="M4 8h13m0 0-4-4m4 4-4 4M20 16H7m0 0 4-4m-4 4 4 4"/>',
    "⇋": '<path d="M4 8h13m0 0-4-4m4 4-4 4M20 16H7m0 0 4-4m-4 4 4 4"/>',
    "⇅": '<path d="M8 4v13m0 0-4-4m4 4 4-4M16 20V7m0 0-4 4m4-4 4 4"/>',
    "⇵": '<path d="M8 4v13m0 0-4-4m4 4 4-4M16 20V7m0 0-4 4m4-4 4 4"/>',
    "⧉": '<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/>',
    "✎": '<path d="M4 20l1-4L16.5 4.5a2.1 2.1 0 0 1 3 3L8 19z"/><path d="M14.5 6.5l3 3"/>',
    "✎±": '<path d="M4 20l1-4L16.5 4.5a2.1 2.1 0 0 1 3 3L8 19z"/><path d="M14.5 6.5l3 3"/>',
    "✂": '<circle cx="6" cy="7" r="3"/><circle cx="6" cy="17" r="3"/><path d="M8.5 9.5 20 19M8.5 14.5 20 5"/>',
    "⌫": '<path d="M9 5h11v14H9l-6-7z"/><path d="M12 9.5l5 5m0-5-5 5"/>',
    "⌕": '<circle cx="11" cy="11" r="7"/><path d="M16.5 16.5 21 21"/>',
    "✕": '<path d="M6 6l12 12M18 6L6 18"/>',
    "☑": '<rect x="4" y="4" width="16" height="16" rx="3"/><path d="M8 12.5l2.5 2.5L16 9"/>',
    "✓": '<path d="M4 12.5l5 5L20 6.5"/>',
    "⚠": '<path d="M12 4 2.5 20h19z"/><path d="M12 10v4m0 3v.5"/>',
    "∅": '<circle cx="12" cy="12" r="8"/><path d="M6 6l12 12"/>',
    "≈": '<path d="M3 9c3-3 6 3 9 0s6 3 9 0M3 15c3-3 6 3 9 0s6 3 9 0"/>',
    "≋": '<path d="M3 8c3-3 6 3 9 0s6 3 9 0M3 13c3-3 6 3 9 0s6 3 9 0M3 18c3-3 6 3 9 0s6 3 9 0"/>',
    "∿": '<path d="M3 12c3-6 6-6 9 0s6 6 9 0"/>',
    "🗓": '<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M4 10h16M8 3v4M16 3v4"/>',
    "📅": '<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M4 10h16M8 3v4M16 3v4"/>',
    "⏰": '<circle cx="12" cy="13" r="7"/><path d="M12 9v4l3 2M5 3 3 5m16-2 2 2"/>',
    "◷": '<circle cx="12" cy="12" r="8"/><path d="M12 7v5l3.5 2"/>',
    "⧗": '<path d="M6 3h12M6 21h12M7 3c0 6 10 6 10 9S7 15 7 21M17 3c0 6-10 6-10 9s10 3 10 9"/>',
    "◐": '<circle cx="12" cy="12" r="8"/><path d="M12 4a8 8 0 0 1 0 16z" fill="currentColor" stroke="none"/>',
    "☰": '<path d="M4 7h16M4 12h16M4 17h16"/>',
    "≡": '<path d="M4 7h16M4 12h16M4 17h16"/>',
    "＋": '<path d="M12 5v14M5 12h14"/>',
    "÷": '<path d="M5 12h14"/><circle cx="12" cy="6.5" r="1" fill="currentColor"/><circle cx="12" cy="17.5" r="1" fill="currentColor"/>',
    "⤓": '<path d="M12 4v11m0 0 5-5m-5 5-5-5M4 20h16"/>',
    "⏷": '<path d="M5 8l7 8 7-8"/>',
    "🔌": '<path d="M9 3v6M15 3v6M6 9h12v3a6 6 0 0 1-12 0zM12 18v3"/>',
    "␣": '<path d="M4 15v4h16v-4"/>',
    "</>": '<path d="M8 7 4 12l4 5M16 7l4 5-4 5M13.5 4l-3 16"/>',
    "{}": '<path d="M10 4c-3 0-3 2-3 4v2c0 1.5-1 2-2 2 1 0 2 .5 2 2v2c0 2 0 4 3 4M14 4c3 0 3 2 3 4v2c0 1.5 1 2 2 2-1 0-2 .5-2 2v2c0 2 0 4-3 4"/>',
    "Aa": '<path d="M3.5 19 7.5 6l4 13M5.4 14h4.2"/><circle cx="16.5" cy="15.5" r="3"/><path d="M19.5 12.5v7"/>',
    "á": '<circle cx="11" cy="14.5" r="4.5"/><path d="M15.5 10v9M9.5 6.5 13 4"/>',
    "#": '<path d="M9.5 4 7.5 20M16.5 4l-2 16M4 9h17M3 15h17"/>',
    "A+B": '<path d="M3 18 6.5 7 10 18M4.7 14h3.6M16.5 8v8M12.5 12h8"/>',
    "A|B": '<path d="M2.5 18 5.5 7l3 11M3.9 14h3.2M11.5 6v12M15 6v12M15 6h2.8a3 3 0 0 1 0 6H15M15 12h3.2a3 3 0 0 1 0 6H15"/>',
    "Py": '<path d="M4 19V6h4a3.5 3.5 0 0 1 0 7H4M13 10l3.5 5L20 10M16.5 15v4c0 1.2-1 2-2.5 2"/>',
    "SI": '<path d="M10 8c-.8-1.5-5-1.8-5 1 0 4 6 2.5 6 5.5 0 3-5.5 2.8-6.5.5M17 6v12M14.5 6h5M14.5 18h5"/>',
    "ƒx": '<path d="M13 4c-2.5 0-4 1.8-4 4.5V19M6 10h6M14 11l6 7M20 11l-6 7"/>',
    "Σ": '<path d="M17 5H8l6 7-6 7h9"/>',
    "🌳": '<circle cx="12" cy="9" r="5.5"/><path d="M12 14.5V20M8 20h8M12 13l-3-3M12 12l3-3"/>',
    "🍳": '<circle cx="10" cy="13.5" r="6.5"/><circle cx="10" cy="13.5" r="2.2"/><path d="M15 9l6-5"/>',
    "🏭": '<path d="M3 20h18M5 20V11l5 3.5V11l5 3.5V20M17.5 20V7h3v13"/>'
  };
  const g = String(glifo || "·");
  /* Sin fallback de glifo: un icono desconocido se dibuja como
     rombo de trazo, nunca como texto suelto. */
  const cuerpo = trazos[g] ||
    '<path d="M12 3l7 9-7 9-7-9z"/>' +
    '<circle cx="12" cy="12" r="1.6" fill="currentColor" stroke="none"/>';
  return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" ' +
    'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" ' +
    'aria-hidden="true" focusable="false">' + cuerpo + "</svg>";
}
/* Descripcion corta de la pieza en el banco: una frase o
   clausula completa y llana, sin truncar el nombre. La
   informacion completa vive en el boton de info.
   el corte por clausula mutilaba al menos 6
   («…por ejemplo.», parentesis abierto, «…se cumple y.», gerundio
   colgante). Ahora un corte solo vale si la clausula queda
   parentesis y comillas cerrados, sin raya abierta, sin
   acabar en palabra colgante ni en gerundio, sin lista de
   ejemplos tras los dos puntos y sin condicion «si…» a medias.
   Si el catalogo no da clausula limpia, la corta se acorta con
   criterio gramatical en el mapa de abajo, sin inventar datos:
   dice lo mismo que su descripcion, con menos detalle. */
const DESCRIPCION_CORTA_PIEZA = {
  agrupar_resumir: "Agrupa las filas por una o varias columnas " +
    "y resume cada grupo.",
  consumo_entre_lecturas: "Ordena las lecturas de cada contador " +
    "por fecha y añade el consumo del periodo, sus días y el " +
    "consumo por día.",
  columnas_a_filas: "Convierte varias columnas en filas: cada " +
    "columna marcada se vuelve una fila con su nombre y su valor.",
  mapear: "Vuelca una tabla en otra: la de destino conserva sus " +
    "filas y recibe debajo las filas de la de origen.",
};
function clausulaCortaLimpia(texto, separador) {
  if (texto.length < 35) return false;
  const cuenta = (caracter) => texto.split(caracter).length - 1;
  if (cuenta("(") !== cuenta(")")) return false;
  if (cuenta("«") !== cuenta("»")) return false;
  if (cuenta("—") % 2) return false;
  const palabras = texto.toLowerCase().split(/\s+/);
  const ultima = palabras[palabras.length - 1].replace(/[.,;:»)]+$/, "");
  const colgantes = ["y", "o", "e", "u", "de", "del", "la", "el",
    "los", "las", "un", "una", "unos", "unas", "con", "sin", "por",
    "para", "que", "como", "ejemplo", "si", "cuando", "donde",
    "según", "entre", "hasta", "desde", "al", "a", "en", "su",
    "sus", "tu", "tus", "lo", "se", "es", "son"];
  if (colgantes.includes(ultima)) return false;
  if (/(ando|iendo)$/.test(ultima)) return false;
  if (/\w+(ando|iendo),/.test(texto)) return false;
  if (/,\s+si\s+[^,]*$/.test(texto)) return false;
  if (texto.includes(": por ejemplo")) return false;
  /* Tras los dos puntos, una lista de ejemplos no es la clausula:
     «de la misma familia: gramos a kilos, litros a…» se corta
     antes de los dos puntos, no dentro de la lista. */
  const trasDosPuntos = texto.split(": ").slice(1).join(": ");
  if (trasDosPuntos.includes(", ")) return false;
  if (separador === ", " && trasDosPuntos &&
      trasDosPuntos.split(/\s+/).length <= 4) return false;
  /* «Para contadores…:» es el tema, no la frase: no se corta ahi. */
  if (separador === ": " && texto.startsWith("Para ")) return false;
  return true;
}
function descripcionCortaPieza(accion) {
  if (DESCRIPCION_CORTA_PIEZA[accion.id])
    return DESCRIPCION_CORTA_PIEZA[accion.id];
  const texto = String(accion.descripcion || "").trim();
  const corte = texto.indexOf(". ");
  const frase = corte > 0 ? texto.slice(0, corte + 1) : texto;
  if (frase.length <= 115) return frase;
  const candidatos = [];
  for (const separador of [": ", " (", ", ", " —", "; "]) {
    let indice = frase.indexOf(separador);
    while (indice >= 0) {
      const clausula = frase.slice(0, indice);
      if (clausulaCortaLimpia(clausula, separador))
        candidatos.push(clausula);
      indice = frase.indexOf(separador, indice + 1);
    }
  }
  candidatos.sort((a, b) => a.length - b.length);
  const enRango = candidatos.find((c) => c.length >= 70 &&
    c.length <= 125);
  if (enRango) return enRango + ".";
  if (candidatos.length) return candidatos[0] + ".";
  return frase;
}
function filaAccionPaso(accion, grupo, motivo) {
  return '<li class="fila-accion-paso ' + familiaGrupo(grupo) + '">' +
    '<button type="button" class="accion-paso" draggable="true" data-accion="' +
    escapar(accion.id) + '" title="Pulsa para añadirlo al lienzo pegado a la pieza seleccionada o a la última usada, o arrástralo hasta donde quieras">' +
    '<span class="icono" aria-hidden="true">' + iconoTrazoMedio(accion.icono || "·") +
    '</span><span class="texto-accion"><span class="nombre-accion">' +
    escapar(accion.nombre) +
    (accion.avanzado ? ' <span class="grupo-resultado">· paso avanzado</span>' : "") +
    (motivo !== null ? ' <span class="grupo-resultado">' +
      escapar(etiquetaGrupo(grupo)) + "</span>" : "") +
    '</span><span class="ayuda-accion">' +
    escapar(descripcionCortaPieza(accion)) +
    "</span>" +
    (motivo ? '<span class="motivo-accion">' + escapar(motivo) +
      "</span>" : "") +
    '</span></button>' +
    '<button type="button" class="ayuda-paso" data-ayuda-accion="' +
    escapar(accion.id) + '" aria-label="Información completa de ' +
    escapar(accion.nombre) + ', antes de añadirla' +
    '" title="Información completa de ' + escapar(accion.nombre) +
    '">ⓘ Ayuda</button></li>';
}
function cabeceraPanelPasos(titulo) {
  return '<div class="panel-pasos-cabecera"><h2>' + escapar(titulo) + "</h2>" +
    '<p class="pista-panel-pasos">Toca una pieza para añadirla pegada ' +
    'a la seleccionada o a la última usada, sin conectar sola: ' +
    'queda seleccionada para seguir en cadena. ⓘ es su información ' +
    'completa, antes de añadirla.</p>' +
    '<button type="button" class="boton secundario" id="fijar-panel-pasos" ' +
    'aria-pressed="' + String(estado.panelPasos.fijado) + '">' +
    (estado.panelPasos.fijado ? "Desfijar" : "Fijar abierto") + "</button></div>";
}
function enlazarPanelPasos() {
  const panel = $("panel-pasos");
  panel.querySelectorAll("[data-accion]").forEach((boton) => {
    boton.addEventListener("click", () => anadirDesdePanel(boton.dataset.accion));
    boton.addEventListener("contextmenu", (evento) => {
      evento.preventDefault();
      abrirAyudaAccion(accionDe(boton.dataset.accion), boton);
    });
    boton.addEventListener("dragstart", (evento) => {
      evento.dataTransfer.setData("text/plain", boton.dataset.accion);
      evento.dataTransfer.effectAllowed = "copy";
    });
  });
  panel.querySelectorAll("[data-ayuda-accion]").forEach((boton) =>
    boton.addEventListener("click", () =>
      abrirAyudaAccion(accionDe(boton.dataset.ayudaAccion), boton)));
  const fijar = $("fijar-panel-pasos");
  if (fijar) fijar.addEventListener("click", () => {
    estado.panelPasos.fijado = !estado.panelPasos.fijado;
    panel.classList.toggle("fijado", estado.panelPasos.fijado);
    fijar.setAttribute("aria-pressed", String(estado.panelPasos.fijado));
    fijar.textContent = estado.panelPasos.fijado ? "Desfijar" : "Fijar abierto";
    anunciar(estado.panelPasos.fijado
      ? "Panel de pasos fijado abierto: empuja el lienzo y no se cierra al añadir."
      : "Panel de pasos desfijado: vuelve a desplegarse por encima del lienzo.");
  });
}
function abrirGrupoPasos(grupo, enfocarPrimera) {
  const datos = estado.menu.find((g) => g.grupo === grupo);
  if (!datos) return;
  estado.panelPasos.grupo = grupo;
  estado.panelPasos.buscando = false;
  const ORDEN_SUBGRUPOS = ["Filas", "Valores", "Texto", "Tablas",
    "Crear columnas", "Dar forma", "Resumir", "Recetas y jerarquías",
    "Avanzado"];
  const subgrupos = [];
  for (const accion of datos.acciones) {
    const nombre = accion.subgrupo || "";
    if (!subgrupos.includes(nombre)) subgrupos.push(nombre);
  }
  const rangoSubgrupo = (nombre) => {
    const indice = ORDEN_SUBGRUPOS.indexOf(nombre);
    return indice < 0 ? ORDEN_SUBGRUPOS.length : indice;
  };
  subgrupos.sort((a, b) => rangoSubgrupo(a) - rangoSubgrupo(b));
  const panel = $("panel-pasos");
  panel.innerHTML = cabeceraPanelPasos(etiquetaGrupo(grupo) + " · " +
      plural(datos.acciones.length, "pieza", "piezas")) +
    '<div class="columnas-pasos">' + subgrupos.map((subgrupo) =>
      '<div class="subgrupo-pasos' +
      (subgrupo === "Avanzado" ? " zona-avanzada" : "") + '">' +
      (subgrupo ? "<h3>" + escapar(subgrupo === "Avanzado"
        ? "Zona avanzada — solo si la pides" : subgrupo) + "</h3>" : "") +
      (subgrupo === "Avanzado"
        ? '<p class="pista-panel-pasos">Python con pandas controlado ' +
          'tabla a tabla, sin archivos, red ni sistema.</p>' : "") +
      "<ul>" +
      datos.acciones.filter((a) => (a.subgrupo || "") === subgrupo)
        .map((a) => filaAccionPaso(a, grupo, null)).join("") +
      "</ul></div>").join("") + "</div>";
  panel.hidden = false;
  panel.classList.toggle("fijado", estado.panelPasos.fijado);
  pintarCintaPasos();
  enlazarPanelPasos();
  if (enfocarPrimera) {
    const primera = panel.querySelector("[data-accion]");
    if (primera) primera.focus();
  }
}
/* Zona avanzada senalada: Mi codigo Python es pieza de
   Trabajo y se anade desde aqui; Mi codigo R vive en el banco de
   Salida (etapa 4) con R externo guiado, y se dice en llano sin
   inventar un paso R en Trabajo. */
function abrirZonaAvanzada(enfocarPrimera) {
  estado.panelPasos.grupo = "__avanzada";
  estado.panelPasos.buscando = false;
  const python = accionDe("mi_codigo_python");
  const panel = $("panel-pasos");
  panel.innerHTML = cabeceraPanelPasos("Zona avanzada — solo si la pides") +
    '<div class="zona-avanzada-panel">' +
    "<p><strong>Mi código Python</strong> es un paso de Trabajo: " +
    "escribes tu transformación con pandas, tabla a tabla, sin " +
    "archivos, red ni sistema.</p>" +
    (python ? "<ul>" + filaAccionPaso(python, "Operaciones", null) +
      "</ul>" : "") +
    "<p><strong>Mi código R</strong> vive en el banco de Salida " +
    "(etapa 4), con R externo guiado: enlace oficial y «Comprobar " +
    "R» donde toca. Aquí no se instala nada solo.</p></div>";
  panel.hidden = false;
  panel.classList.toggle("fijado", estado.panelPasos.fijado);
  pintarCintaPasos();
  enlazarPanelPasos();
  if (enfocarPrimera) {
    const primera = panel.querySelector("[data-accion]");
    if (primera) primera.focus();
  }
}

/*Anadir paso en pantalla entera en <=760. Reutiliza
   catalogo, buscador con porque, fila con descripcion e info y
   anadirDesdePanel (pegada a la seleccionada o ultima usada,
   sin conectar sola). «Fijar abierto» no vive aqui: declarado
   fuera en estrecho. Muestra se mueve dentro y vuelve a la
   cinta al cerrar, con su valor y su escucha intactos. */
function cuerpoFamiliaG82(grupo) {
  const datos = estado.menu.find((g) => g.grupo === grupo);
  if (!datos) return "";
  const subgrupos = [];
  for (const accion of datos.acciones) {
    const nombre = accion.subgrupo || "";
    if (!subgrupos.includes(nombre)) subgrupos.push(nombre);
  }
  return subgrupos.map((subgrupo) =>
    (subgrupo ? "<h3>" + escapar(subgrupo === "Avanzado"
      ? "Zona avanzada — solo si la pides" : subgrupo) + "</h3>" : "") +
    "<ul>" + datos.acciones
      .filter((a) => (a.subgrupo || "") === subgrupo)
      .map((a) => filaAccionPaso(a, grupo, null)).join("") +
    "</ul>").join("");
}
function pintarAnadirMovil() {
  const panel = $("panel-pasos");
  /* Repintar por tecla no destruye Muestra: se rescata a la
     cinta antes de vaciar y se recoloca en su hueco. */
  const muestraPrevia = panel.querySelector(".selector-muestra");
  if (muestraPrevia) $("cinta-pasos").appendChild(muestraPrevia);
  const texto = estado.anadirMovil.texto || "";
  const abierta = estado.anadirMovil.familia;
  let cuerpo = "";
  if (texto.trim()) {
    buscarDestinoIntencionTrabajo(texto, () => {
      if (!estado.anadirMovil || estado.anadirMovil.texto !== texto)
        return;
      const vivo = $("buscador-acciones-movil");
      const enfocado = vivo && document.activeElement === vivo;
      const posicion = enfocado ? vivo.selectionStart : null;
      pintarAnadirMovil();
      if (enfocado) {
        const nuevo = $("buscador-acciones-movil");
        nuevo.focus();
        try { nuevo.setSelectionRange(posicion, posicion); }
        catch (e) {}
      }
    });
    const conDestino = resultadosConDestinoTrabajo(
      texto, buscarPasos(texto));
    const resultados = conDestino.resultados;
    cuerpo = '<p class="pista-panel-pasos">Nada se añade solo: el ' +
      'buscador sugiere y dice por qué; tú eliges.</p>' +
      conDestino.banner +
      (resultados.length
        ? '<ul class="resultados-pasos">' + resultados.map((r) =>
            filaAccionPaso(r.accion, r.grupo, r.motivo)).join("") + "</ul>"
        : conDestino.banner ? ""
        : '<p class="sin-resultados-pasos">Ningún paso coincide con «' +
          escapar(texto.trim()) + '». Prueba con «quitar», «unir» o ' +
          '«calcular», o vuelve a las familias borrando la búsqueda.</p>');
    $("anuncio-pasos").textContent = resultados.length
      ? plural(resultados.length, "paso coincide", "pasos coinciden") +
        " con «" + texto.trim() + "». Nada se añade solo."
      : "Ningún paso coincide con «" + texto.trim() + "».";
  } else {
    cuerpo = estado.menu.map((grupo) => {
      const esAbierta = abierta === grupo.grupo;
      return '<section class="familia-movil"><button type="button" ' +
        'data-familia-movil="' + escapar(grupo.grupo) + '" aria-expanded="' +
        String(esAbierta) + '"><span>' +
        escapar(etiquetaGrupo(grupo.grupo)) + '</span>' +
        '<span class="cuenta">' + grupo.acciones.length + " piezas " +
        (esAbierta ? "▴" : "▾") + "</span></button>" +
        (esAbierta ? '<div class="cuerpo-familia-movil">' +
          cuerpoFamiliaG82(grupo.grupo) + "</div>" : "") + "</section>";
    }).join("");
    const salidaAbierta = abierta === "__salida";
    cuerpo += '<section class="familia-movil"><button type="button" ' +
      'data-familia-movil="__salida" aria-expanded="' +
      String(salidaAbierta) + '"><span>Salida de datos</span>' +
      '<span class="cuenta">1 pieza ' + (salidaAbierta ? "▴" : "▾") +
      "</span></button>" + (salidaAbierta
        ? '<div class="cuerpo-familia-movil"><p>La pieza Salida cierra ' +
          'tu flujo: se conecta el último paso a ella y en «4 · Salida» ' +
          'exportas su resultado.</p><button type="button" ' +
          'class="boton verde" id="anadir-salida-movil">＋ Salida</button></div>'
        : "") + "</section>";
    const avanzadaAbierta = abierta === "__avanzada";
    const python = accionDe("mi_codigo_python");
    cuerpo += '<section class="familia-movil"><button type="button" ' +
      'data-familia-movil="__avanzada" aria-expanded="' +
      String(avanzadaAbierta) + '"><span>Avanzada · R y Python — ' +
      'solo si lo pides</span><span class="cuenta">' +
      (avanzadaAbierta ? "▴" : "▾") + "</span></button>" +
      (avanzadaAbierta
        ? '<div class="cuerpo-familia-movil"><p><strong>Mi código ' +
          'Python</strong> es un paso de Trabajo, tabla a tabla y sin ' +
          'archivos, red ni sistema.</p>' +
          (python ? "<ul>" + filaAccionPaso(python, "Operaciones", null) +
            "</ul>" : "") +
          '<p><strong>Mi código R</strong> vive en el banco de Salida ' +
          '(etapa 4), con R externo guiado. Aquí no se instala nada ' +
          'solo.</p></div>' : "") + "</section>";
  }
  panel.innerHTML =
    '<div class="anadir-movil-cabecera">' +
    '<button type="button" class="boton secundario anadir-movil-volver" ' +
    'id="volver-lista-movil">‹ Volver a la lista</button>' +
    "<h2>¿Qué quieres hacer?</h2>" +
    '<label class="solo-lectores" for="buscador-acciones-movil">' +
    'Buscar un paso por tarea o por nombre</label>' +
    '<input type="search" class="anadir-movil-buscador" ' +
    'id="buscador-acciones-movil" autocomplete="off" ' +
    'placeholder="Busca por tarea o nombre…" value="' +
    escapar(texto) + '" aria-describedby="ayuda-buscador-pasos">' +
    '<div class="anadir-movil-muestra" id="anadir-movil-muestra">' +
    '<span>Muestra para preparar:</span></div></div>' + cuerpo;
  panel.hidden = false;
  panel.classList.add("pantalla-movil");
  panel.classList.remove("fijado");
  document.body.classList.add("anadir-pantalla-movil");
  const huecoMuestra = $("anadir-movil-muestra");
  const selectorMuestra = document.querySelector(".selector-muestra");
  if (huecoMuestra && selectorMuestra)
    huecoMuestra.appendChild(selectorMuestra);
  enlazarPanelPasos();
  enlazarDestinoTrabajo();
  $("volver-lista-movil").addEventListener("click", () =>
    cerrarPanelPasos(estado.anadirMovil.origen));
  const buscadorMovil = $("buscador-acciones-movil");
  buscadorMovil.addEventListener("input", () => {
    estado.anadirMovil.texto = buscadorMovil.value;
    $("buscador-acciones").value = buscadorMovil.value;
    const posicion = buscadorMovil.selectionStart;
    pintarAnadirMovil();
    const vivo = $("buscador-acciones-movil");
    vivo.focus();
    try { vivo.setSelectionRange(posicion, posicion); } catch (e) {}
  });
  panel.querySelectorAll("[data-familia-movil]").forEach((boton) =>
    boton.addEventListener("click", () => {
      const familia = boton.dataset.familiaG82;
      estado.anadirMovil.familia =
        estado.anadirMovil.familia === familia ? null : familia;
      pintarAnadirMovil();
      const vivo = panel.querySelector(
        '[data-familia-movil="' + CSS.escape(familia) + '"]');
      if (vivo) vivo.focus();
    }));
  const salida = $("anadir-salida-movil");
  if (salida) salida.addEventListener("click", async () => {
    cerrarPanelPasos(null);
    await anadirNodoSalida();
    aterrizarPiezaNuevaMovil();
  });
}
