"use strict";
async function restaurarCopia(archivo, urlProbar, urlRestaurar,
    mensajeId) {
  /* Primero se prueba entera sin tocar lo vivo y se enseña qué
     se va a sustituir; cancelar no toca nada. */
  let prueba;
  try {
    prueba = await probarCopia(archivo, urlProbar, mensajeId);
  } catch (error) {
    mensaje(mensajeId, error.message, "fallo");
    return;
  }
  const ultimaPropia = estadoCopiaActual
    ? fechaCopiaTexto(estadoCopiaActual.ultima_copia_manual)
    : "todavía ninguna";
  if (!await confirmarCapa({ titulo: "¿Restaurar esta copia?",
      texto: "La copia del " + fechaCopiaTexto(prueba.creada_en) +
        " sustituye tus proyectos y datos actuales por los de la " +
        "copia (" + prueba.proyectos + " proyecto(s), " +
        prueba.paneles + " panel(es)). Lo actual se pierde si no " +
        "tienes una copia suya: tu última copia descargada a mano " +
        "es de " + ultimaPropia + ".",
      aceptar: "Restaurar la copia", peligro: true })) {
    mensaje(mensajeId,
      "Restauración cancelada.", "exito");
    return;
  }
  const datos = new FormData();
  datos.append("archivo", archivo);
  try {
    const resultado = await api(urlRestaurar,
      { method: "POST", body: datos });
    mensaje(mensajeId,
      (resultado.mensaje || "Copia restaurada.") +
      " Recargando…", "exito");
    setTimeout(() => location.reload(), 900);
  } catch (error) { mensaje(mensajeId, error.message, "fallo"); }
}
$("descargar-copia-local").addEventListener("click", () =>
  descargarCopia("/api/copia", $("descargar-copia-local"),
    "mensaje-copia-local"));
$("probar-copia-local").addEventListener("change", async (evento) => {
  const archivo = evento.target.files[0];
  evento.target.value = "";
  if (!archivo) return;
  try {
    await probarCopia(archivo, "/api/copia/probar",
      "mensaje-copia-local");
  } catch (error) {
    mensaje("mensaje-copia-local", error.message, "fallo");
  }
});
$("restaurar-copia-local").addEventListener("change", (evento) => {
  const archivo = evento.target.files[0];
  evento.target.value = "";
  if (!archivo) return;
  restaurarCopia(archivo, "/api/copia/probar", "/api/copia/restaurar",
    "mensaje-copia-local");
});
$("descargar-copia-cuenta").addEventListener("click", () =>
  descargarCopia("/api/cuenta/copia", $("descargar-copia-cuenta"),
    "mensaje-cuenta"));
$("probar-copia-cuenta").addEventListener("change", async (evento) => {
  const archivo = evento.target.files[0];
  evento.target.value = "";
  if (!archivo) return;
  try {
    await probarCopia(archivo, "/api/cuenta/copia/probar",
      "mensaje-cuenta");
  } catch (error) { mensaje("mensaje-cuenta", error.message, "fallo"); }
});
$("cambiar-contrasena").addEventListener("click", async () => {
  const boton = $("cambiar-contrasena");
  boton.disabled = true;
  try {
    const resultado = await apiJson("/api/cuenta/contrasena", "POST", {
      actual: $("contrasena-actual").value,
      nueva: $("contrasena-nueva").value,
    });
    $("contrasena-actual").value = "";
    $("contrasena-nueva").value = "";
    mensaje("mensaje-cuenta", resultado.mensaje || "Contraseña cambiada.", "exito");
  } catch (error) {
    mensaje("mensaje-cuenta", error.message, "fallo");
  } finally {
    boton.disabled = false;
  }
});
$("restaurar-copia-cuenta").addEventListener("change", (evento) => {
  const archivo = evento.target.files[0];
  evento.target.value = "";
  if (!archivo) return;
  restaurarCopia(archivo, "/api/cuenta/copia/probar",
    "/api/cuenta/restaurar", "mensaje-cuenta");
});

/* ---------- Protección: asistente B + tarjetas A ----------
   Asistente «Proteger tu panel, paso a paso» la primera vez que
   se abre el Dashboard de cada proyecto, saltable paso a
   paso y entero sin castigo, repetible desde Ajustes. Tarjetas
   de estado en Ajustes como casa permanente: cada texto sale de
   su fuente real; si algo falta se dice en llano con el siguiente
   paso, nunca «protegido» a secas. Sin valores personales: los
   ejemplos van tapados genéricos. Secuencia con la primera
   visita guiada general: nunca dos oclusiones a la vez; si la
   visita está en pantalla, el asistente espera a que la persona
   la termine y solo entonces salta. */
let proteccionActual = null;
let estadoServidorActual = null;
const NOMBRES_PASO_PROTECCION = {
  acceso: "Acceso", personales: "Datos personales",
  copia: "Copia de seguridad",
};
function fechaProteccionTexto(iso) {
  return fechaCopiaTexto(iso);
}
function pendientesProteccion() {
  /* Pendientes reales compuestos de las fuentes de cada tarjeta:
     personales sin confirmar, copia/prueba, registro
     de cuentas abierto y pasos saltados declarados. */
  const pendientes = [];
  const proteccion = proteccionActual;
  if (proteccion && proteccion.personales.pendiente) {
    pendientes.push(proteccion.personales.pendiente);
  }
  const copia = estadoCopiaActual;
  if (proteccion && proteccion.asistente.pasos_saltados.length) {
    /* Solo pasos que de verdad siguen sin revisar: personales
       confirmadas y copia hecha/probada no se repiten como
       falta aunque una pasada anterior los saltara. */
    const sinRevisar = proteccion.asistente.pasos_saltados
      .filter((paso) => {
        if (paso === "personales") {
          return proteccion.personales.sin_confirmar > 0;
        }
        if (paso === "copia") {
          return !copia || !copia.ultima_copia_manual ||
            !copia.ultima_restauracion_probada;
        }
        return true;
      });
    if (sinRevisar.length) {
      pendientes.push("Del asistente quedaron sin revisar: " +
        sinRevisar.map((paso) =>
          NOMBRES_PASO_PROTECCION[paso] || paso).join(", ") +
        ". Siguiente paso: «Revisar la protección».");
    }
  }
  if (copia) {
    if (!copia.ultima_copia_manual &&
        !copia.ultima_copia_automatica) {
      pendientes.push("Sin copia todavía: descarga una en su tarjeta.");
    } else if (!copia.ultima_copia_manual) {
      pendientes.push("Sin copia descargada a mano: descarga una y guárdala como una llave.");
    }
    if (!copia.ultima_restauracion_probada) {
      pendientes.push("Restauración sin comprobar: prueba una copia en su tarjeta.");
    }
    if (copia.ultimo_fallo_automatica) {
      pendientes.push("La última copia automática no se pudo " +
        "hacer: " + copia.ultimo_fallo_automatica.motivo);
    }
  }
  if (estadoServidorActual && estadoServidorActual.modo_servidor &&
      estadoServidorActual.registro_abierto &&
      !estadoServidorActual.primera_cuenta_pendiente) {
    pendientes.push("El registro de cuentas nuevas está abierto: cualquiera puede crear su cuenta.");
  }
  return pendientes;
}
function pintarTarjetaProteccion() {
  const zona = $("proteccion-estado");
  if (!zona) return;
  const cortoProteccion = $("resumen-corto-proteccion");
  if (!estado.proyectoId) {
    zona.innerHTML = "<p>Abre un proyecto para revisar su protección.</p>";
    if (cortoProteccion) cortoProteccion.textContent =
      "Abre un proyecto para revisarla.";
    return;
  }
  if (!proteccionActual) {
    zona.textContent = "Comprobando la protección del proyecto…";
    if (cortoProteccion) cortoProteccion.textContent =
      "Comprobando la protección…";
    return;
  }
  const proteccion = proteccionActual;
  const pendientes = pendientesProteccion();
  if (cortoProteccion) cortoProteccion.textContent = pendientes.length
    ? "Falta: " + pendientes.length +
      (pendientes.length === 1 ? " pendiente" : " pendientes") +
      " por revisar."
    : "✓ Sin pendientes de esta lista.";
  zona.innerHTML =
    "<p>Proyecto activo: <strong>" +
      escapar(proteccion.proyecto) + "</strong></p>" +
    "<p>" + escapar(proteccion.asistente.declaracion) + "</p>" +
    "<p>Datos personales: <strong>" +
      proteccion.personales.confirmadas +
      " columna(s) confirmada(s)</strong>" +
      (proteccion.personales.sin_confirmar
        ? ", <strong>" + proteccion.personales.sin_confirmar +
          " sin confirmar</strong> (revisa cuáles se ocultan " +
          "y cuáles todavía se pueden enseñar)"
        : proteccion.personales.columnas.length
          ? ", ninguna sin confirmar"
          : ": ninguna columna personal detectada") + ".</p>" +
    (pendientes.length
      ? "<p class=\"pendiente\">Falta esto, en llano:</p><ul>" +
        pendientes.map((pendiente) =>
          "<li>" + escapar(pendiente) + "</li>").join("") + "</ul>"
      : "<p>Sin pendientes de esta lista: acceso revisado, " +
        "personales confirmados y copia hecha y probada. " +
        "Sigue sin ser un servicio público de internet: " +
        "faltan el cifrado con dominio propio y el correo " +
        "de recuperación.</p>");
}
function textoIntentosAcceso(estadoActual) {
  const intentos = estadoActual.intentos;
  if (!intentos) {
    return "Los intentos repetidos de entrar se frenan: " +
      "tras varios fallos hay que esperar.";
  }
  if (!intentos.fallos_recientes) {
    return "Sin intentos fallidos de entrar en tu cuenta en " +
      "los últimos " + intentos.ventana_minutos + " minutos " +
      "(comprobado el " +
      fechaCopiaTexto(intentos.comprobado_en) + "). Los " +
      "intentos repetidos se frenan.";
  }
  return "Intentos fallidos de entrar en tu cuenta: " +
    intentos.fallos_recientes + " en los últimos " +
    intentos.ventana_minutos + " minutos, el último el " +
    fechaCopiaTexto(intentos.ultimo_fallo_en) +
    ". Los intentos repetidos se frenan: tras varios fallos " +
    "hay que esperar. Si no fuiste tú, cambia tu contraseña.";
}
function pintarTarjetaAcceso(estadoServidor) {
  if (estadoServidor) estadoServidorActual = estadoServidor;
  const detalle = $("acceso-estado-detalle");
  const boton = $("ir-cambiar-contrasena");
  if (!detalle || !estadoServidorActual) return;
  const estadoActual = estadoServidorActual;
  if (boton) boton.hidden = !estadoActual.modo_servidor;
  const cortoAcceso = $("resumen-corto-acceso");
  if (cortoAcceso) cortoAcceso.textContent = estadoActual.modo_servidor
    ? "Con cuenta: cada cuenta ve lo suyo."
    : estadoActual.modo === "red_local"
      ? "Red local con código, sin cifrar."
      : "Solo este equipo, sin cuentas.";
  if (estadoActual.modo_servidor) {
    detalle.innerHTML = "<ul>" +
      "<li>Cuenta: <strong>" +
        escapar(estadoActual.correo || "sin sesión") +
        "</strong>; cada cuenta ve solo lo suyo.</li>" +
      "<li>La sesión se cierra sola a los <strong>30 minutos " +
        "sin uso</strong>, con aviso 2 minutos antes; como " +
        "máximo dura 24 horas.</li>" +
      "<li>" + escapar(textoIntentosAcceso(estadoActual)) +
        "</li>" +
      "<li>" + escapar(textoRegistroAcceso(estadoActual)) +
        "</li>" +
      "<li>Si olvidas tu contraseña no hay correo de " +
        "recuperación: pide a quien administra que te la " +
        "restablezca.</li></ul>";
  } else if (estadoActual.modo === "red_local") {
    detalle.innerHTML = "<ul>" +
      "<li>Red local con código: solo tu wifi de casa, nunca " +
        "internet ni una wifi pública.</li>" +
      "<li>Viaja sin cifrar por tu wifi; quien tenga el " +
        "código y esté en tu wifi puede usar la app.</li>" +
      "<li>Sin cuentas: no hay contraseña que cambiar ni " +
        "sesión que caduque.</li></ul>";
  } else {
    detalle.innerHTML = "<ul>" +
      "<li>Sin cuenta ni contraseña que cambiar: manda " +
        "quien abre el programa en este equipo.</li>" +
      "<li>Si el equipo se comparte, protege tu usuario " +
        "del equipo o usa cuentas en servidor.</li>" +
      "<li>No está abierto a tu red ni a internet.</li></ul>";
  }
  if (estadoActual.comprobado_en) {
    detalle.innerHTML += "<p class=\"suave\">Estado comprobado " +
      "el " + escapar(fechaCopiaTexto(
        estadoActual.comprobado_en)) + ".</p>";
  }
  pintarTarjetaProteccion();
}
async function cargarProteccionProyecto() {
  if (!estado.proyectoId) {
    proteccionActual = null;
    pintarTarjetaProteccion();
    return null;
  }
  try {
    proteccionActual = await api("/api/proyectos/" +
      encodeURIComponent(estado.proyectoId) + "/proteccion");
  } catch (error) {
    proteccionActual = null;
    const zona = $("proteccion-estado");
    if (zona) zona.textContent =
      "No se ha podido comprobar la protección: " + error.message;
    const cortoProteccion = $("resumen-corto-proteccion");
    if (cortoProteccion) cortoProteccion.textContent =
      "⚠ No se ha podido comprobar.";
    return null;
  }
  pintarTarjetaProteccion();
  return proteccionActual;
}
function lineaHechoRegistro(hecho) {
  const fecha = hecho.fecha
    ? fechaProteccionTexto(hecho.fecha) : "sin fecha";
  return "<li><strong>" + escapar(fecha) + "</strong> · " +
    escapar(hecho.quien || "este equipo") + ": " +
    escapar(hecho.texto || "") + "</li>";
}
async function cargarTarjetaRegistro(entero) {
  const zona = $("registro-resumen");
  if (!zona) return;
  if (modoServidor && !correoServidor) return;
  try {
    const datos = await api("/api/registro?limite=" +
      (entero ? 200 : 5));
    const hechos = datos.hechos || [];
    const cortoRegistro = $("resumen-corto-registro");
    if (cortoRegistro) cortoRegistro.textContent = datos.fallo_registro
      ? "⚠ El registro tiene un fallo."
      : (datos.total || 0) +
        ((datos.total || 0) === 1
          ? " hecho apuntado" : " hechos apuntados") +
        ", 12 meses.";
    zona.innerHTML =
      "<p>" + escapar(datos.declaracion || "") + "</p>" +
      (datos.fallo_registro
        ? "<p class=\"pendiente\">" +
          escapar(datos.fallo_registro) + "</p>" : "") +
      (hechos.length
        ? "<p>Lo último, con quién y cuándo:</p><ul>" +
          hechos.slice(0, 5).map(lineaHechoRegistro).join("") +
          "</ul>"
        : "<p>Todavía no hay hechos en el registro.</p>") +
      "<p class=\"suave\">" + escapar(datos.orden_declarado || "") +
      "</p>";
    if (entero) {
      const caja = $("registro-entero");
      caja.hidden = false;
      caja.innerHTML = "<p>Registro entero: se enseñan " +
        datos.ensenados + " de " + datos.total + " hechos" +
        (datos.hay_mas
          ? " (hay más antiguos; se leen por páginas en la API)"
          : "") + ".</p><ul>" +
        hechos.map(lineaHechoRegistro).join("") + "</ul>";
    }
  } catch (error) {
    zona.textContent =
      "No se ha podido leer el registro: " + error.message;
    const cortoRegistro = $("resumen-corto-registro");
    if (cortoRegistro) cortoRegistro.textContent =
      "⚠ No se ha podido leer.";
  }
}
async function cargarTarjetasProteccion() {
  const estadoServidor = await api("/api/servidor/estado")
    .catch(() => null);
  if (estadoServidor) {
    pintarDeclaracionModo(estadoServidor);
    pintarTarjetaAcceso(estadoServidor);
  }
  await Promise.all([
    cargarProteccionProyecto(),
    cargarTarjetaRegistro(false),
  ]);
  pintarTarjetaProteccion();
}
/* --- Asistente --- */
let asistenteProteccion = null;
function pasoAsistenteHtml() {
  const asistente = asistenteProteccion;
  const paso = asistente.pasos[asistente.indice];
  const proteccion = asistente.proteccion;
  let cuerpo = "";
  if (paso === "acceso") {
    const estadoActual = estadoServidorActual || {};
    cuerpo = "<p>" + escapar(estadoActual.declaracion || "") +
      "</p>";
    if (estadoActual.modo_servidor) {
      cuerpo += "<p>Tu cuenta es <strong>" +
        escapar(estadoActual.correo || "") + "</strong>. La " +
        "sesión se cierra sola a los 30 minutos sin uso, con " +
        "aviso 2 minutos antes. " +
        escapar(textoIntentosAcceso(estadoActual)) +
        " Si olvidas tu contraseña no hay " +
        "correo de recuperación: pide a quien administra que " +
        "te la restablezca.</p><p>" +
        escapar(textoRegistroAcceso(estadoActual)) + "</p>";
    } else if (estadoActual.modo === "red_local") {
      cuerpo += "<p>Estás en red local con código: solo tu " +
        "wifi de casa, nunca internet. Viaja sin cifrar por " +
        "tu wifi, así que no lo uses en una wifi pública.</p>";
    } else {
      cuerpo += "<p>Si el equipo se comparte, protege tu " +
        "usuario del equipo o usa cuentas en servidor: " +
        "aquí no hay contraseña que te separe de quien " +
        "abra el programa.</p>";
    }
    if (proteccion.llaves.hay_llaves) {
      cuerpo += "<p>Fuentes con llave de este proyecto " +
        "(solo lectura; la contraseña o el token tecleado al " +
        "cargar no se guarda salvo que marques su casilla de " +
        "guardar llave en ese formulario o guardes la llave en " +
        "Ajustes, «Llaves de fuentes», en el llavero o cifrada " +
        "en tu cuenta; la tecleada al actualizar no se " +
        "guarda):</p><ul>" +
        proteccion.llaves.fuentes.map((fuente) =>
          "<li>«" + escapar(fuente.fuente) + "»: " +
          escapar(fuente.estado) + "</li>").join("") + "</ul>";
    }
  } else if (paso === "personales") {
    cuerpo = "<p>Estas columnas pueden identificar a " +
      "personas, incluidas las candidatas por su nombre o por " +
      "la forma de sus valores, y alguna de negocio que se " +
      "propone enseñar. ETLMaster propone y tú confirmas: lo " +
      "confirmado manda al exportar y compartir. Los " +
      "ejemplos van tapados, sin enseñar valores: así se " +
      "vería una celda oculta, <strong>••••••••</strong>.</p>" +
      proteccion.personales.columnas.map((columna, indice) =>
        "<fieldset><legend>«" + escapar(columna.columna) +
        "»</legend><p>" + escapar(columna.declaracion || "") +
        "</p>" +
        "<label><input type=\"radio\" name=\"personal-" +
        indice + "\" value=\"personal\"" +
        ((columna.estado_propuesto ||
          columna.estado_actual) === "personal"
          ? " checked" : "") +
        "> Oculto al compartir (es personal)</label>" +
        "<label><input type=\"radio\" name=\"personal-" +
        indice + "\" value=\"se_puede_ensenar\"" +
        ((columna.estado_propuesto ||
          columna.estado_actual) === "se_puede_ensenar"
          ? " checked" : "") +
        "> Se puede enseñar al compartir</label></fieldset>"
      ).join("") +
      "<label id=\"confirmar-ensenar-fila\" hidden>" +
      "<input type=\"checkbox\" id=\"confirmar-ensenar\"> " +
      "Confirmo expresamente que las columnas marcadas «se " +
      "puede enseñar» no identifican a personas y se verán " +
      "con sus valores al compartir.</label>" +
      "<div class=\"mensaje\" id=\"mensaje-asistente-personales\" " +
      "role=\"status\"></div>";
  } else if (paso === "copia") {
    const copia = estadoCopiaActual;
    if (copia && (copia.ultima_copia_manual ||
        copia.ultima_copia_automatica)) {
      const partesCopia = [];
      if (copia.ultima_copia_manual) {
        partesCopia.push("la última descargada a mano es del " +
          fechaProteccionTexto(copia.ultima_copia_manual));
      } else {
        partesCopia.push(
          "sin copia descargada a mano todavía");
      }
      if (copia.ultima_copia_automatica) {
        partesCopia.push("la automática es del " +
          fechaProteccionTexto(copia.ultima_copia_automatica));
      } else {
        partesCopia.push("sin copia automática todavía");
      }
      cuerpo = "<p>Ya hay copia: " +
        escapar(partesCopia.join(" y ")) + ". " +
        (copia.ultima_restauracion_probada
          ? "Restauración comprobada el " +
            escapar(fechaProteccionTexto(
              copia.ultima_restauracion_probada)) + "."
          : "<strong>Restauración sin comprobar todavía.</" +
            "strong>") + "</p>";
    } else {
      cuerpo = "<p><strong>Sin copia todavía.</strong> Si " +
        "este equipo se rompe, tus proyectos se pierden. " +
        "Haz tu primera copia ahora o sáltalo y quedará " +
        "declarado «sin copia todavía» en la tarjeta de " +
        "Ajustes; nunca se dirá hecha sin estarlo.</p>";
    }
    cuerpo += "<p class=\"suave\">La copia no va cifrada: " +
      "lleva tus proyectos y tus datos, incluidas personas " +
      "si las hay. Guárdala como una llave.</p>" +
      "<div class=\"fila-botones\">" +
      "<button type=\"button\" class=\"boton\" " +
      "id=\"asistente-hacer-copia\">" +
      (copia && (copia.ultima_copia_manual ||
        copia.ultima_copia_automatica)
        ? "Descargar otra copia ahora"
        : "Hacer mi primera copia ahora") +
      "</button></div>" +
      "<div class=\"mensaje\" id=\"mensaje-asistente-copia\" " +
      "role=\"status\"></div>";
  }
  const ultimo = asistente.indice === asistente.pasos.length - 1;
  return "<p class=\"suave\">Proteger tu panel, paso a paso · " +
    "Paso " + (asistente.indice + 1) + " de " +
    asistente.pasos.length + ": " +
    escapar(NOMBRES_PASO_PROTECCION[paso]) + "</p>" +
    "<h2 id=\"asistente-proteccion-titulo\" tabindex=\"-1\">" +
    escapar(NOMBRES_PASO_PROTECCION[paso]) + "</h2>" +
    (asistente.proteccion.declaracion_corto &&
      asistente.indice === 0
      ? "<p>" + escapar(
          asistente.proteccion.declaracion_corto) + "</p>" : "") +
    cuerpo +
    "<div class=\"fila-botones\">" +
    (asistente.indice > 0
      ? "<button type=\"button\" class=\"boton secundario\" " +
        "id=\"asistente-anterior\">Anterior</button>" : "") +
    (paso === "personales"
      ? "<button type=\"button\" class=\"boton\" " +
        "id=\"asistente-confirmar-personales\">Confirmar " +
        "estas marcas</button>" : "") +
    (ultimo
      ? "<button type=\"button\" class=\"boton\" " +
        "id=\"asistente-terminar\">Terminar</button>"
      : "<button type=\"button\" class=\"boton\" " +
        "id=\"asistente-siguiente\">Siguiente</button>") +
    "<button type=\"button\" class=\"boton secundario\" " +
    "id=\"asistente-saltar-paso\">Ahora no (saltar este paso)</button>" +
    "<button type=\"button\" class=\"boton secundario\" " +
    "id=\"asistente-saltar-todo\">Ahora no, seguir trabajando</button></div>" +
    "<p class=\"suave\">Saltar no marca nada como confirmado " +
    "ni bloquea tu panel: quedará declarado en Ajustes qué " +
    "quedó sin revisar, y puedes repetirlo allí con " +
    "«Revisar la protección».</p>";
}
function atraparTabProteccion(evento) {
  /* Trampa sin parada BODY: el diálogo
     modal nativo dejaba pasar el ciclo Tab por BODY sin
     contorno. Cicla solo entre controles visibles reales; los
     radios son una parada por grupo y el título/BODY entran al
     primero o al último según el sentido. */
  if (evento.key !== "Tab") return;
  const dialogo = $("asistente-proteccion");
  if (!dialogo || !dialogo.open) return;
  let enfocables = [...dialogo.querySelectorAll(
    "button:not([disabled]), a[href], input:not([disabled]), " +
    "select:not([disabled]), textarea:not([disabled]), summary, " +
    "[tabindex]:not([tabindex=\"-1\"])")]
    .filter((el) => !el.closest("[hidden]") &&
      el.getClientRects().length);
  const radios = enfocables.filter((el) =>
    el.tagName === "INPUT" && el.type === "radio");
  if (radios.length) {
    const grupos = new Map();
    for (const radio of radios) {
      if (!grupos.has(radio.name)) grupos.set(radio.name, radio);
      if (radio.checked) grupos.set(radio.name, radio);
    }
    const elegidas = new Set(grupos.values());
    enfocables = enfocables.filter((el) =>
      !(el.tagName === "INPUT" && el.type === "radio") ||
      elegidas.has(el));
  }
  if (!enfocables.length) { evento.preventDefault(); return; }
  const primero = enfocables[0];
  const ultimo = enfocables[enfocables.length - 1];
  const activo = document.activeElement;
  const enfocar = (el) => {
    el.focus({ preventScroll: true });
    el.scrollIntoView({ block: "nearest" });
  };
  if (evento.shiftKey && (activo === primero ||
      !enfocables.includes(activo))) {
    evento.preventDefault(); enfocar(ultimo);
  } else if (!evento.shiftKey && (activo === ultimo ||
      !enfocables.includes(activo))) {
    evento.preventDefault(); enfocar(primero);
  }
}
function pintarPasoAsistente() {
  const contenido = $("asistente-proteccion-contenido");
  contenido.innerHTML = pasoAsistenteHtml();
  const titulo = $("asistente-proteccion-titulo");
  if (titulo) {
    titulo.focus({ preventScroll: true });
    titulo.scrollIntoView({ block: "nearest" });
  }
  const alPulsar = (id, accion) => {
    const boton = $(id);
    if (boton) boton.addEventListener("click", accion);
  };
  alPulsar("asistente-anterior", () => {
    asistenteProteccion.indice -= 1;
    pintarPasoAsistente();
  });
  alPulsar("asistente-siguiente", () => {
    asistenteProteccion.indice += 1;
    pintarPasoAsistente();
  });
  alPulsar("asistente-saltar-paso", () => {
    const paso = asistenteProteccion.pasos[
      asistenteProteccion.indice];
    if (!asistenteProteccion.saltados.includes(paso)) {
      asistenteProteccion.saltados.push(paso);
    }
    if (asistenteProteccion.indice >=
        asistenteProteccion.pasos.length - 1) {
      cerrarAsistenteProteccion("completado");
    } else {
      asistenteProteccion.indice += 1;
      pintarPasoAsistente();
    }
  });
  alPulsar("asistente-saltar-todo", () =>
    cerrarAsistenteProteccion("saltado"));
  alPulsar("asistente-terminar", () =>
    cerrarAsistenteProteccion("completado"));
  alPulsar("asistente-confirmar-personales",
    confirmarPersonalesAsistente);
  alPulsar("asistente-hacer-copia", async () => {
    const boton = $("asistente-hacer-copia");
    await descargarCopia(
      modoServidor ? "/api/cuenta/copia" : "/api/copia",
      boton, "mensaje-asistente-copia");
    await cargarEstadoCopia();
    pintarTarjetaProteccion();
    if (asistenteProteccion) pintarPasoAsistente();
  });
  const radios = contenido.querySelectorAll(
    "input[type=radio][name^=personal-]");
  const revisarDestape = () => {
    const columnas = asistenteProteccion.proteccion
      .personales.columnas;
    const destapa = columnas.some((columna, indice) => {
      const elegido = contenido.querySelector(
        "input[name=personal-" + indice + "]:checked");
      return elegido && elegido.value === "se_puede_ensenar" &&
        columna.estado_actual === "personal";
    });
    const fila = $("confirmar-ensenar-fila");
    if (fila) fila.hidden = !destapa;
  };
  radios.forEach((radio) =>
    radio.addEventListener("change", revisarDestape));
  revisarDestape();
}
async function confirmarPersonalesAsistente() {
  const contenido = $("asistente-proteccion-contenido");
  const columnas = asistenteProteccion.proteccion
    .personales.columnas;
  const marcas = columnas.map((columna, indice) => {
    const elegido = contenido.querySelector(
      "input[name=personal-" + indice + "]:checked");
    return {
      columna: columna.columna,
      estado: elegido ? elegido.value : columna.estado_actual,
      origen: "propuesta_confirmada",
    };
  });
  const confirmar = $("confirmar-ensenar");
  try {
    await apiJson("/api/proyectos/" +
      encodeURIComponent(estado.proyectoId) +
      "/dashboard/personales/marcas/confirmar", "POST", {
        marcas,
        confirmar_ensenar: Boolean(confirmar && confirmar.checked),
      });
    mensaje("mensaje-asistente-personales",
      "Marcas confirmadas para todo el proyecto.", "exito");
    await cargarProteccionProyecto();
    asistenteProteccion.proteccion = proteccionActual;
    asistenteProteccion.saltados = asistenteProteccion.saltados
      .filter((paso) => paso !== "personales");
    if (asistenteProteccion.indice >=
        asistenteProteccion.pasos.length - 1) {
      cerrarAsistenteProteccion("completado");
    } else {
      asistenteProteccion.indice += 1;
      pintarPasoAsistente();
    }
  } catch (error) {
    mensaje("mensaje-asistente-personales", error.message, "fallo");
  }
}
async function cerrarAsistenteProteccion(resultado) {
  const asistente = asistenteProteccion;
  const dialogo = $("asistente-proteccion");
  asistenteProteccion = null;
  if (dialogo.open) dialogo.close();
  const focoPrevio = asistente && asistente.focoPrevio;
  if (focoPrevio && focoPrevio !== document.body &&
      document.contains(focoPrevio) &&
      focoPrevio.getClientRects().length &&
      typeof focoPrevio.focus === "function") {
    focoPrevio.focus({ preventScroll: true });
    focoPrevio.scrollIntoView({ block: "nearest",
      behavior: "instant" });
  } else {
    /* Primera vez desde el Dashboard: el foco vuelve a un
       control de la etapa, nunca queda en el cuerpo. */
    if (estado.etapa === "herramientas")
      abrirDetalleEstado("detalle-proteccion");
    const destino = estado.etapa === "herramientas"
      ? $("revisar-proteccion")
      : document.querySelector(
          'nav.etapas button[data-etapa="informes"]');
    if (destino) {
      destino.focus({ preventScroll: true });
      destino.scrollIntoView({ block: "nearest",
        behavior: "instant" });
    }
  }
  if (!asistente) return;
  const saltados = resultado === "saltado"
    ? asistente.pasos.filter((paso, indice) =>
        indice >= asistente.indice ||
        asistente.saltados.includes(paso))
    : asistente.saltados;
  try {
    await apiJson("/api/proyectos/" +
      encodeURIComponent(asistente.proyectoId) +
      "/proteccion/asistente", "POST", {
        resultado, pasos_saltados: saltados,
        pasos_revisados: asistente.pasos.filter(
          (paso, indice) =>
            (indice < asistente.indice ||
              (resultado === "completado" &&
                indice === asistente.indice)) &&
            !saltados.includes(paso)),
      });
  } catch (error) {
    abrirDetalleEstado("detalle-proteccion");
    mensaje("mensaje-proteccion",
      "No se ha podido guardar la revisión: " + error.message +
      " El asistente seguirá pendiente.", "fallo");
  }
  await cargarProteccionProyecto();
  cargarTarjetaRegistro(false);
}
async function abrirAsistenteProteccion(pasoInicial, botonAbridor) {
  /* Botón exacto que abre, capturado antes de esperar
capturar activeElement tras los
     await devolvía el foco a «Ajustes y ayuda» en vez de a
     «Revisar la protección». */
  const abridorExacto = botonAbridor ||
    (document.activeElement &&
     document.activeElement !== document.body
      ? document.activeElement : null);
  if (!estado.proyectoId) {
    mensaje("mensaje-proteccion",
      "Abre primero un proyecto: la protección es de cada " +
      "proyecto.", "fallo");
    mostrarEtapa("proyectos");
    return;
  }
  const proteccion = await cargarProteccionProyecto();
  if (!proteccion) return;
  if (!estadoServidorActual) {
    const estadoServidor = await api("/api/servidor/estado")
      .catch(() => null);
    if (estadoServidor) pintarTarjetaAcceso(estadoServidor);
  }
  await cargarEstadoCopia();
  const pasos = proteccion.pasos_aplicables.slice();
  let indice = pasoInicial ? pasos.indexOf(pasoInicial) : 0;
  if (indice < 0) {
    mensaje("mensaje-proteccion",
      "Sin columnas personales que revisar en ese paso.",
      "exito");
    indice = 0;
  }
  asistenteProteccion = {
    proyectoId: estado.proyectoId,
    proteccion, pasos, indice, saltados: [],
    focoPrevio: abridorExacto,
  };
  const dialogo = $("asistente-proteccion");
  if (!dialogo.dataset.trampaTab) {
    dialogo.dataset.trampaTab = "1";
    dialogo.addEventListener("keydown", atraparTabProteccion);
    /* Escape nativo cierra el diálogo: el retorno de foco al
       botón exacto también pasa por cerrar. Si el cierre
       ya lo hizo cerrarAsistenteProteccion, no hay asistente. */
    dialogo.addEventListener("close", () => {
      if (asistenteProteccion) {
        cerrarAsistenteProteccion("saltado");
      }
    });
  }
  pintarPasoAsistente();
  if (!dialogo.open) dialogo.showModal();
  dialogo.scrollTop = 0;
  const titulo = $("asistente-proteccion-titulo");
  if (titulo) {
    titulo.focus({ preventScroll: true });
    titulo.scrollIntoView({ block: "nearest" });
  }
}
let asistentePendienteTrasVisita = false;
async function quizaAsistenteProteccion() {
  /* Primera vez por proyecto: solo salta solo si aun no
     se termino ni se salto; otro proyecto tiene su primera vez.
     El panel ya esta pintado detras: abrirlo no recarga datos
     ni cambia ninguna cifra. */
  if (!estado.proyectoId || asistenteProteccion) return;
  if (estado.etapa !== "informes") return;
  /* /proteccion no compite en fondo con la primera pintura
     (tardaba más que el propio dashboard con
     100.000 filas). El asistente va con el panel ya pintado
     detrás, como manda su diseño; se espera a la carga en curso. */
  if (promesaCargaDashboard) {
    try { await promesaCargaDashboard; } catch (error) { /* la carga ya dijo su error */ }
  }
  if (!estado.proyectoId || asistenteProteccion) return;
  if (estado.etapa !== "informes") return;
  /* Nunca modal sobre el error del panel,
     ni mientras las piezas calculan, ni robando el foco a quien
     está en un control (p. ej. «Exportar» durante la espera). */
  const lienzo = $("dashboard-lienzo");
  if (lienzo && lienzo.querySelector("[data-error-panel]")) return;
  if (window.PanelDashboard &&
      PanelDashboard.hayPiezasCalculando &&
      PanelDashboard.hayPiezasCalculando()) return;
  const activo = document.activeElement;
  if (activo && activo !== document.body &&
      /^(BUTTON|INPUT|SELECT|TEXTAREA|A)$/.test(activo.tagName)) {
    return;
  }
  const proteccion = await cargarProteccionProyecto();
  if (!proteccion || proteccion.asistente.visto) return;
  if (estado.etapa !== "informes" ||
      proteccion.proyecto_id !== estado.proyectoId) return;
  if (typeof visitaGuiadaAbierta === "function" &&
      visitaGuiadaAbierta()) {
    /* Nunca dos oclusiones a la vez: espera a que la persona
       termine la visita guiada. */
    asistentePendienteTrasVisita = true;
    return;
  }
  abrirAsistenteProteccion();
}
document.addEventListener("etlmaster-visita-terminada", () => {
  if (asistentePendienteTrasVisita) {
    asistentePendienteTrasVisita = false;
    quizaAsistenteProteccion();
  }
});
$("asistente-proteccion").addEventListener("cancel", (evento) => {
  /* Escape cierra el asistente saltándolo y declarándolo, con
     el foco devuelto a donde estaba. */
  evento.preventDefault();
  cerrarAsistenteProteccion("saltado");
});
$("revisar-proteccion").addEventListener("click", (evento) =>
  abrirAsistenteProteccion(undefined, evento.currentTarget));
$("revisar-personales").addEventListener("click", (evento) =>
  abrirAsistenteProteccion("personales", evento.currentTarget));
$("ver-registro-entero").addEventListener("click", async () => {
  const boton = $("ver-registro-entero");
  const caja = $("registro-entero");
  if (!caja.hidden) {
    caja.hidden = true;
    boton.setAttribute("aria-expanded", "false");
    boton.textContent = "Ver el registro entero";
    return;
  }
  boton.setAttribute("aria-expanded", "true");
  boton.textContent = "Ocultar el registro entero";
  await cargarTarjetaRegistro(true);
});
$("ir-cambiar-contrasena").addEventListener("click", () => {
  const tarjeta = $("tarjeta-cuenta-servidor");
  if (tarjeta) {
    abrirDetalleEstado("detalle-copia-cuenta");
    tarjeta.scrollIntoView({ block: "center" });
    const campo = $("contrasena-actual");
    if (campo) campo.focus({ preventScroll: true });
  }
});

/* ---------- Arranque ---------- */
(async function arrancar() {
  try {
    const estadoServidor = await api("/api/servidor/estado").catch(() => null);
    if (estadoServidor) pintarDeclaracionModo(estadoServidor);
    if (estadoServidor && estadoServidor.modo_servidor) {
      modoServidor = true;
      if (!estadoServidor.autenticado) {
        pintarAccesoServidor(estadoServidor);
        return;
      }
      csrfServidor = estadoServidor.csrf;
      correoServidor = estadoServidor.correo;
      programarAvisoSesion(estadoServidor.sesion);
      $("cuenta-servidor").hidden = false;
      $("cuenta-correo").textContent = estadoServidor.correo;
      $("tarjeta-cuenta-servidor").hidden = false;
      $("tarjeta-copia-local").hidden = true;
      $("cuenta-correo-ajustes").textContent = estadoServidor.correo;
      if (estadoServidor.es_admin) {
        $("tarjeta-admin-servidor").hidden = false;
        pintarAdminCuentas();
      }
    }
    /* Copia automática perezosa al abrir: se pide el
       estado sin esperarlo; si toca, se hace en segundo plano
       y la tarjeta de Ajustes enseñará su fecha verdadera. */
    cargarEstadoCopia();
    const salud = await api("/api/salud");
    $("version-herramientas").textContent = salud.version || "0.7.0";
    const configuracion = await api("/api/configuracion").catch(() => null);
    if (configuracion) {
      $("version-herramientas").textContent = configuracion.version || salud.version;
      $("retencion-herramientas").textContent = configuracion.retencion_cargas > 0
        ? "Historial de cargas: se conservan las " + configuracion.retencion_cargas +
          " cargas más recientes por fuente."
        : "Historial de cargas: se conservan todas.";
    }
    comprobarAvisoPermanenteR();  // aviso R en cabecera desde el arranque
    const proyectos = await cargarProyectos();
    const activoValido = estado.proyectoId && proyectos.some(
      (p) => p.id === estado.proyectoId && !p.eliminado_en && !p.archivado);
    if (activoValido) {
      await refrescarProyecto();
      const etapaGuardada = localStorage.getItem("etlmaster-etapa");
      mostrarEtapa(["llegada", "trabajo", "salida", "informes", "programar",
        "herramientas"]
        .includes(etapaGuardada) ? etapaGuardada : "llegada");
    } else {
      estado.proyectoId = null;
      localStorage.removeItem("etlmaster-proyecto");
      mostrarEtapa("proyectos");
    }
  } catch (error) {
    mostrarEtapa("proyectos");
    mensaje("mensaje-proyecto", "No se ha podido hablar con el servidor: " +
      error.message, "fallo");
  }
})();
