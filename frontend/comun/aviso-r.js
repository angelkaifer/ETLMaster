"use strict";
let comprobacionREnCurso = null;
async function comprobarAvisoPermanenteR() {
  if (!ultimoEstadoR) pintarAvisoPermanenteR(null);
  if (comprobacionREnCurso) return comprobacionREnCurso;
  comprobacionREnCurso = (async () => {
  const turno = ++secuenciaComprobacionR;
  try {
    const estadoR = await api("/api/r/estado", { timeout_ms: 25000 });
    if (turno !== secuenciaComprobacionR) return ultimoEstadoR;
    ultimoEstadoR = estadoR;
    pintarAvisoPermanenteR(estadoR);
    return estadoR;
  } catch (error) {
    if (turno !== secuenciaComprobacionR) return ultimoEstadoR;
    pintarAvisoPermanenteR(null, error);
    return null;
  }
  })();
  try { return await comprobacionREnCurso; }
  finally { comprobacionREnCurso = null; }
}
function deshabilitarBotonesPaquetesR(deshabilitar) {
  const boton = $("instalar-paquetes-r");
  if (boton) boton.disabled = deshabilitar;
}
async function refrescarTrasComprobarR() {
  estado.bancoEsperaOculta.clear();
  pintarAvisoPermanenteR(ultimoEstadoR);
  if (!estado.proyectoId) return;
  /* Banco e Informes se repintan con R ya presente para que los
     avisos de falta de R desaparezcan sin recargar la página. */
  await cargarBanco().catch(() => {});
  await cargarInformes().catch(() => {});
}
/* Tarjeta R de Ayuda por modo: en servidor R vive
   en el servidor y los enlaces locales de descarga CRAN/Windows y
   la guia de instalar en tu equipo no se muestran nunca, sin
   esperar a que responda la comprobacion de R ni depender de que
   responda: manda el modo. Queda donde vive R, a quien pedirlo
   (nota «donde-r») y «Comprobar R». En local la guia se conserva
   mientras R no este disponible. */
function aplicarTarjetaRPorModo() {
  const enServidor = modoUso === "servidor";
  const guiaLocalNoVale = enServidor ||
    Boolean(ultimoEstadoR && ultimoEstadoR.disponible);
  for (const id of ["guia-r-manual", "verificacion-r", "enlace-r",
                    "explicacion-r", "detalle-instala-r",
                    "explicacion-descarga-aparte-r"]) {
    const caja = $(id);
    if (caja) caja.hidden = guiaLocalNoVale;
  }
  if (enServidor) $("instalar-paquetes-r").hidden = true;
}
function pintarEstadoR(estadoR) {
  ultimoEstadoR = estadoR;
  const caja = $("estado-r");
  /* «R version 4.3.3 (2024-02-29)» se enseña como «(4.3.3)». */
  const numeroVersion = String(estadoR.version || "").match(/\d+\.\d+\.\d+/);
  const version = numeroVersion ? " (" + numeroVersion[0] + ")"
    : estadoR.version ? " (" + estadoR.version + ")" : "";
  if (estadoR.disponible && estadoR.estado === "listo") {
    /* Listo con versión y origen reales, nunca inventados. */
    caja.className = "estado-espera";
    caja.style.background = "var(--ok-fondo)";
    caja.style.color = "var(--ok)";
    caja.style.borderColor = "var(--ok)";
    /* Breve y coherente: listo es listo, sin el texto de falta. */
    caja.textContent = "✓ R listo" + version +
      (estadoR.origen ? " · origen: " + estadoR.origen : "") +
      ". Las piezas del banco pueden contrastar y ejecutar tu código R.";
  } else if (estadoR.disponible) {
    caja.className = "estado-espera";
    caja.style.background = ""; caja.style.color = ""; caja.style.borderColor = "";
    caja.textContent = "⚠ " + estadoR.mensaje + version +
      (estadoR.origen ? " Origen: " + estadoR.origen + "." : "") +
      (estadoR.ruta ? " Está en «" + estadoR.ruta + "»." : "");
  } else if (estadoR.estado === "sin_comprobar") {
    /* R presente que no responde: no se afirma que no este
       instalado ni se pone el gris por no poder comprobarlo. */
    caja.className = "estado-espera";
    caja.style.background = ""; caja.style.color = ""; caja.style.borderColor = "";
    caja.textContent = "⚠ No se ha podido comprobar si R está " +
      (modoUso === "servidor" ? "en el servidor" : "en este equipo") +
      ": " + (estadoR.mensaje || "") +
      " No se afirma que falte; pulsa «Comprobar R» otra vez.";
  } else {
    /* Falta R confirmado, en corto: el detalle (ruta configurada,
       Docker) se añade solo cuando el mensaje lo trae; la guia y
       la explicacion de abajo ya dicen el camino. */
    caja.className = "estado-espera";
    caja.style.background = ""; caja.style.color = ""; caja.style.borderColor = "";
    const detalle = /ETLMASTER_RSCRIPT|Docker|contenedor/.test(
      estadoR.mensaje || "")
      ? " " + String(estadoR.mensaje).split(/(?<=[.:])\s+/)
          .filter((frase) => /ETLMASTER_RSCRIPT|Corrígela|quita la variable|Docker|contenedor/.test(frase))
          .join(" ")
      : "";
    caja.textContent = "⏳ En espera: falta R: el banco queda en gris y no deja hacer nada dentro; el resto funciona perfecto." +
      detalle;
  }
  /* En servidor los paquetes tambien los instala quien
     administra: sin boton local de instalar paquetes. */
  $("instalar-paquetes-r").hidden =
    estadoR.arreglo !== "instalar_paquetes" ||
    modoUso === "servidor";
  aplicarTarjetaRPorModo();
  if (estadoR.enlace_oficial) $("enlace-r").href = String(estadoR.enlace_oficial || "").startsWith("https://")
      ? estadoR.enlace_oficial : "https://cran.r-project.org/";
  const verificacion = estadoR.verificacion_descarga;
  if (verificacion) {
    $("verificacion-r").innerHTML =
      "<p><strong>Descarga oficial de R:</strong> última versión " +
      "desde CRAN, instalar y pulsar «Comprobar R». ETLMaster no " +
      "instala R automáticamente.</p>" +
      "<p><strong>Opciones guiadas</strong></p><ul>" +
      (verificacion.opciones_guiadas || []).map((linea) =>
        "<li>" + escapar(linea) + "</li>").join("") + "</ul>";
  }
  const pasos = estadoR.pasos || [];
  if (pasos.length) {
    caja.textContent += " " + pasos.join(" ");
  }
  pintarAvisoPermanenteR(estadoR);
  resumenROverride = null;
  actualizarChecklistR();
  pintarResumenDependencias();
}
async function cargarEstadoR() {
  const boton = $("comprobar-r");
  // Respuesta visible siempre: primero «comprobando», después el estado
  // o el motivo llano si tarda demasiado o falla.
  $("estado-r").textContent = modoUso === "servidor"
    ? "Comprobando si R está en el servidor…"
    : "Comprobando si R está en este equipo…";
  mensaje("mensaje-r", "", "exito");
  const teniaFoco = boton && document.activeElement === boton;
  if (boton) boton.disabled = true;
  const turno = ++secuenciaComprobacionR;
  try {
    const estadoR = await api("/api/r/estado", { timeout_ms: 25000 });
    if (turno === secuenciaComprobacionR) pintarEstadoR(estadoR);
  } catch (error) {
    if (turno !== secuenciaComprobacionR) return;
    $("estado-r").className = "estado-espera";
    $("estado-r").textContent =
      "⚠ No se ha podido comprobar si R está " +
      (modoUso === "servidor" ? "en el servidor" : "en este equipo") +
      ": " + error.message +
      " No se afirma que falte ni que no esté instalado; " +
      "pulsa «Comprobar R» otra vez.";
    aplicarTarjetaRPorModo();
    resumenROverride = "⚠ R sin comprobar";
    actualizarChecklistR();
    pintarResumenDependencias();
    pintarAvisoPermanenteR(null, error);
  } finally {
    if (boton) {
      boton.disabled = false;
      if (teniaFoco) boton.focus({ preventScroll: true });
    }
  }
}

async function cargarRedLocal() {
  const caja = $("estado-red-local");
  if (!caja) return;
  try {
    const estado = await api("/api/red-local", { timeout_ms: 10000 });
    const resumenRed = $("resumen-red");
    const cortoRed = $("resumen-corto-red-local");
    if (estado.modo_servidor) {
      if (cortoRed) cortoRed.textContent =
        "En servidor manda tu cuenta.";
      if (resumenRed) resumenRed.textContent =
        "en servidor manda tu cuenta, sin código de red local.";
      /* En servidor manda la cuenta, no el código: nunca
         «solo este equipo puede abrir», que sería falso. */
      caja.className = "";
      cortoExtrasRed = "en servidor manda tu cuenta";
      caja.textContent = "Sin código de red local: en servidor " +
        "se entra con cuenta y cada cuenta ve solo lo suyo.";
    } else if (estado.activada && estado.urls && estado.urls.length) {
      /* El resumen dice que esta expuesto sin enseñar el codigo ni
         las direcciones: eso vive en su tarjeta, a peticion. */
      if (resumenRed) resumenRed.textContent =
        "activado en tu wifi, con código de sesión.";
      if (cortoRed) cortoRed.textContent =
        "✓ Activado en tu wifi, con código.";
      cortoExtrasRed = "✓ red local activada en tu wifi";
      caja.className = "estado-espera";
      caja.textContent = "✓ Acceso desde la red local activado. En el móvil, " +
        "conectado a tu wifi, abre: " + estado.urls.join("  ·  ") +
        " (código de sesión: " + estado.codigo + "). Quien tenga el " +
        "código y esté en tu wifi puede usar la app; apágalo quitando " +
        "ETLMASTER_RED_LOCAL del .env y reiniciando.";
    } else {
      caja.className = "";
      caja.textContent = "Apagado: solo este equipo puede abrir ETLMaster.";
      if (resumenRed) resumenRed.textContent =
        "apagado: solo este equipo.";
      if (cortoRed) cortoRed.textContent =
        "Apagado: solo este equipo.";
      cortoExtrasRed = "red local apagada";
    }
    pintarResumenExtras();
  } catch (error) {
    caja.textContent = "No se ha podido comprobar el acceso desde la red local: " + error.message;
    const resumenRed = $("resumen-red");
    if (resumenRed) resumenRed.textContent =
      "no se ha podido comprobar el acceso.";
    const cortoRed = $("resumen-corto-red-local");
    if (cortoRed) cortoRed.textContent =
      "⚠ No se ha podido comprobar.";
    cortoExtrasRed = "⚠ red local sin comprobar";
    pintarResumenExtras();
  }
}
document.querySelectorAll("[data-paso-r]").forEach((casilla) => {
  /* Solo las casillas 1-2 son manuales; la 3 la deriva el estado
     real en actualizarChecklistR. */
  casilla.addEventListener("change", () => {
    casilla.closest("li").classList.toggle("hecho", casilla.checked);
    actualizarChecklistR();
  });
});
$("comprobar-r").addEventListener("click", cargarEstadoR);
/* Paquetes de R: solo con consentimiento expreso, en la
   biblioteca propia de la app. R en sí se descarga desde el enlace
   oficial de CRAN y se comprueba con «Comprobar R». */
async function instalarPaquetesR() {
  if (!await confirmarCapa({ titulo: "¿Instalar los paquetes de R?",
      texto: "Se instalarán los paquetes de R que faltan, en su " +
        "versión fijada, en la biblioteca propia de ETLMaster, sin " +
        "tocar el resto de tu R.",
      aceptar: "Instalar ahora", peligro: false })) return;
  deshabilitarBotonesPaquetesR(true);
  try {
    mensaje("mensaje-r", "Instalando los paquetes de R que faltan…", "exito");
    const nuevoEstado = await apiJson("/api/r/paquetes", "POST",
      { consentimiento: true });
    secuenciaComprobacionR += 1;
    pintarEstadoR(nuevoEstado);
    mensaje("mensaje-r", "Paquetes instalados correctamente.", "exito");
    await refrescarTrasComprobarR();
  } catch (error) {
    mensaje("mensaje-r", error.message, "fallo");
  } finally {
    deshabilitarBotonesPaquetesR(false);
  }
}
/* Feedback de «Comprobar R» junto al botón pulsado: primero
   «Comprobando…» y después el resultado, sin tener que buscar el
   mensaje de la etapa ni hacer scroll. Si al estar R listo el aviso
   que llevaba el botón se recoge (Salida o cabecera), el resultado
   se deja donde estaba el aviso, visible igual. */
function feedbackComprobarR(boton, texto) {
  let aviso = boton && boton.parentElement
    ? boton.parentElement.querySelector(":scope > .estado-comprobar-r")
    : null;
  if (!aviso) {
    aviso = document.createElement("span");
    aviso.className = "estado-comprobar-r";
    aviso.setAttribute("role", "status");
  }
  aviso.textContent = texto;
  const juntoAlBoton = boton && boton.isConnected &&
    boton.offsetParent !== null;
  if (juntoAlBoton) {
    /* En la banda del Dashboard el aviso largo la hacía crecer
       y rompía una pantalla: ahí, corto y en la misma línea;
       el texto completo va en title y role=status lo anuncia. */
    if (boton.closest("#dashboard-banda-r")) {
      aviso.title = texto;
      aviso.textContent = texto.startsWith("Comprobando")
        ? "Comprobando R…"
        : texto.startsWith("✓") ? "✓ R listo"
        : texto.startsWith("⏳") ? "⏳ Todavía falta R"
        : "No se ha podido comprobar R";
    }
    if (aviso.parentElement !== boton.parentElement)
      boton.after(aviso);
    return aviso;
  }
  const zonaSalida = $("descubrimiento-r");
  if (estado.etapa === "salida" && zonaSalida) {
    zonaSalida.after(aviso);
    return aviso;
  }
  const franja = $("franja-estado");
  if (franja) franja.append(aviso);
  return aviso;
}
async function comprobarRDesdeAviso(boton) {
  if (boton) boton.disabled = true;
  feedbackComprobarR(boton, modoUso === "servidor"
    ? "Comprobando si R está en el servidor…"
    : "Comprobando si R está en este equipo…");
  let textoFinal = "";
  let listo = false;
  const turno = ++secuenciaComprobacionR;
  try {
    const estadoR = await api("/api/r/estado", { timeout_ms: 25000 });
    if (turno !== secuenciaComprobacionR) return;
    ultimoEstadoR = estadoR;
    pintarAvisoPermanenteR(estadoR);
    if (estado.etapa === "herramientas") pintarEstadoR(estadoR);
    listo = estadoR.disponible && estadoR.estado === "listo";
    textoFinal = listo
      ? (modoUso === "servidor"
          ? "✓ R listo en el servidor: el gris del banco se levanta " +
            "y ya puedes trabajar en él."
          : "✓ R listo en este equipo: el gris del banco se levanta " +
            "y ya puedes trabajar en él.")
      : (modoUso === "servidor"
          ? "⏳ Todavía falta R en el servidor: el banco sigue en " +
            "gris; pide a quien administra que lo instale allí. " +
            "El resto funciona perfecto sin R."
          : "⏳ Todavía falta R: el banco sigue en gris y no deja " +
            "hacer nada dentro. El botón «Instalar R» lleva a Ayuda " +
            "con la guía paso a paso. El resto funciona perfecto sin R.");
    /* Un solo aviso. El feedback junto al botón ya lo dice;
       el mensaje de etapa lo duplicaba y la banda crecía hasta
       romper una pantalla. */
    if (listo) await refrescarTrasComprobarR();
  } catch (error) {
    if (turno !== secuenciaComprobacionR) return;
    pintarAvisoPermanenteR(null, error);
    textoFinal = "No se ha podido comprobar R: " + error.message +
      (modoUso === "servidor"
        ? " R vive en el servidor: pide a quien administra que " +
          "lo instale allí."
        : " Descarga la última versión desde el enlace oficial de CRAN " +
          "y pulsa «Comprobar R».");
    /* Sin duplicado en el mensaje de etapa. */
  } finally {
    if (boton && boton.isConnected) boton.disabled = false;
    if (textoFinal) feedbackComprobarR(boton, textoFinal);
  }
}
document.addEventListener("click", (evento) => {
  const boton = evento.target.closest("[data-comprobar-r]");
  if (!boton || boton.disabled) return;
  evento.preventDefault();
  evento.stopPropagation();
  comprobarRDesdeAviso(boton);
}, true);
$("instalar-paquetes-r").addEventListener("click", instalarPaquetesR);

/* ---------- Ajustes y ayuda: extra opcional Parquet ----------
   Como R: detección en llano, consentimiento expreso, progreso,
   error con motivo y reintento que limpia parciales. En Docker no
   hay botón: el estado dice el camino correcto. */
let ultimoEstadoParquet = null;
let siguiendoInstalacionParquet = false;
function pintarEstadoParquet(estadoParquet) {
  ultimoEstadoParquet = estadoParquet;
  const caja = $("estado-parquet");
  const version = estadoParquet.version ? " (pyarrow " + estadoParquet.version + ")" : "";
  if (estadoParquet.disponible) {
    caja.className = "estado-espera";
    caja.style.background = "var(--ok-fondo)";
    caja.style.color = "var(--ok)";
    caja.style.borderColor = "var(--ok)";
    caja.textContent = "✓ Parquet listo" + version + ". " + estadoParquet.mensaje;
  } else {
    /* En espera en ámbar, con palabras: no es un error. */
    caja.className = "estado-espera";
    caja.style.background = ""; caja.style.color = ""; caja.style.borderColor = "";
    caja.textContent = "⏳ En espera: falta el extra Parquet. " +
      estadoParquet.mensaje;
  }
  $("instalar-parquet").hidden = estadoParquet.arreglo !== "instalar_parquet";
  if (estadoParquet.enlace_oficial) {
    $("enlace-parquet").href = String(estadoParquet.enlace_oficial).startsWith("https://")
      ? estadoParquet.enlace_oficial : "https://pypi.org/project/pyarrow/";
  }
  resumenParquetOverride = null;
  pintarResumenDependencias();
  const instalacion = estadoParquet.instalacion;
  if (instalacion && instalacion.en_curso) seguirInstalacionParquet();
  else if (instalacion && instalacion.error && !estadoParquet.disponible) {
    mensaje("mensaje-parquet", instalacion.error, "fallo");
    $("instalar-parquet").textContent = "Reintentar: instalar el extra Parquet";
  }
}
function pintarProgresoParquet(progreso) {
  const caja = $("progreso-parquet");
  const barra = $("barra-parquet");
  caja.hidden = false;
  const segundos = progreso.segundos != null && progreso.segundos > 2
    ? " (" + progreso.segundos + " s)" : "";
  caja.textContent = progreso.mensaje + segundos;
  barra.hidden = false;
  if (progreso.porcentaje != null) barra.value = progreso.porcentaje;
  else barra.removeAttribute("value");
}
async function seguirInstalacionParquet() {
  if (siguiendoInstalacionParquet) return;
  siguiendoInstalacionParquet = true;
  const boton = $("instalar-parquet");
  boton.disabled = true;
  try {
    for (;;) {
      const progreso = await api("/api/parquet/instalacion", { timeout_ms: 15000 });
      pintarProgresoParquet(progreso);
      if (progreso.en_curso) {
        await new Promise((resolver) => setTimeout(resolver, 1000));
        continue;
      }
      $("progreso-parquet").hidden = true;
      $("barra-parquet").hidden = true;
      if (progreso.error) {
        await cargarEstadoParquet();
        mensaje("mensaje-parquet", progreso.error, "fallo");
        boton.textContent = "Reintentar: instalar el extra Parquet";
      } else if (progreso.resultado) {
        pintarEstadoParquet(progreso.resultado);
        mensaje("mensaje-parquet",
          "Extra Parquet instalado.", "exito");
      }
      break;
    }
  } catch (error) {
    mensaje("mensaje-parquet",
      "No se ha podido seguir la instalación del extra Parquet: " +
      error.message + " Pulsa «Comprobar de nuevo» para ver cómo va.", "fallo");
  } finally {
    siguiendoInstalacionParquet = false;
    boton.disabled = false;
  }
}
async function cargarEstadoParquet() {
  const boton = $("comprobar-parquet");
  $("estado-parquet").textContent =
    "Comprobando si el extra Parquet está en este equipo…";
  mensaje("mensaje-parquet", "", "exito");
  const teniaFoco = boton && document.activeElement === boton;
  if (boton) boton.disabled = true;
  try {
    pintarEstadoParquet(await api("/api/parquet/estado", { timeout_ms: 25000 }));
  } catch (error) {
    /* Sin poder comprobar no se afirma que falte: «En espera»
       solo cuando falta de verdad. */
    $("estado-parquet").className = "estado-espera";
    $("estado-parquet").textContent =
      "⚠ No se ha podido comprobar si el extra Parquet está en " +
      "este equipo: " + error.message +
      " No se afirma que falte; pulsa «Comprobar de nuevo». " +
      "El resto funciona perfecto sin él.";
    $("instalar-parquet").hidden = true;
    resumenParquetOverride = "⚠ Parquet sin comprobar";
    pintarResumenDependencias();
  } finally {
    if (boton) {
      boton.disabled = false;
      if (teniaFoco) boton.focus({ preventScroll: true });
    }
  }
}
$("comprobar-parquet").addEventListener("click", cargarEstadoParquet);
$("instalar-parquet").addEventListener("click", async () => {
  const consentimiento =
    "Se descargará pyarrow desde PyPI (sitio oficial, gratuito, " +
    "unos 40-60 MB) y se instalará en la carpeta de datos de " +
    "ETLMaster, sin permisos de administrador. Antes de darlo por " +
    "instalado se comprobarán su huella fijada y que escribe y lee " +
    "un Parquet de verdad. ¿Quieres hacerlo ahora?";
  if (!await confirmarCapa({ titulo: "¿Instalar el extra Parquet?",
      texto: consentimiento, aceptar: "Instalar ahora",
      peligro: false })) return;
  const boton = $("instalar-parquet");
  boton.disabled = true;
  mensaje("mensaje-parquet", "", "exito");
  try {
    const progreso = await apiJson("/api/parquet/instalar", "POST",
      { consentimiento: true });
    pintarProgresoParquet(progreso);
    boton.disabled = false;
    await seguirInstalacionParquet();
  } catch (error) {
    mensaje("mensaje-parquet", error.message, "fallo");
    boton.disabled = false;
  }
});

/* ---------- Cuenta del modo servidor ---------- */
let registroEnAcceso = false;
function textoRegistroAcceso(estadoServidor) {
  if (estadoServidor.primera_cuenta_pendiente &&
      estadoServidor.registro_abierto) {
    return "Todavía no hay ninguna cuenta: crea la primera y será " +
      "la administradora. Después el registro se cierra y las " +
      "demás cuentas las crea administración.";
  }
  if (estadoServidor.registro_abierto) {
    return "El registro está abierto porque quien administra lo " +
      "activó expresamente: puedes crear tu cuenta.";
  }
  return "El registro de cuentas nuevas está cerrado: pide a " +
    "quien administra que te cree una cuenta.";
}
/* ---------- Ayuda verdadera por modo ----------
   Una sola fuente: los textos genéricos de Ajustes y ayuda (y la
   promesa de entrada) dicen dónde viven los datos según el modo
   que declara /api/servidor/estado. El HTML estático es el texto
   del local sin cuentas; aquí se repinta para red local y
   servidor, donde «todo en tu equipo» sería falso. */
const TEXTOS_POR_MODO = {
  este_equipo: {
    subtitulo: "Abre un tema cada vez. Nada se guarda hasta pulsar «Guardar cambios».",
    queEs: "Trae tus datos, los trabajas en un lienzo y exportas el resultado, en español llano.",
    queViene: "Programación automática: ya está en «6 · Programar».",
    guardado: "Guardado automáticamente en tu equipo: cada " +
      "cambio se guarda solo y un aviso corto lo confirma con la " +
      "hora. Tu trabajo queda en este equipo y puedes cerrar y " +
      "seguir mañana.",
    faltaR: null,  // el HTML estático ya dice la verdad en local
    tituloRedLocal: "Probar en el móvil (red local)",
    textoRedLocal: null,
    ayudaRedLocal: null,
    dondeR: "",
    dondeParquet: "",
    promesa: "Abre uno o empieza algo nuevo. Tus datos se " +
      "quedan en este equipo.",
    confianza: "Sin cuentas y sin registro.",
  },
  red_local: {
    subtitulo: "Abre un tema cada vez. Nada se guarda hasta pulsar «Guardar cambios».",
    queEs: "Trae tus datos, los trabajas en un lienzo y exportas el resultado, en español llano.",
    queViene: "Programación automática: ya está en «6 · Programar».",
    guardado: "Guardado automáticamente en el equipo de casa: " +
      "cada cambio se guarda solo y un aviso corto lo confirma " +
      "con la hora. Tu trabajo queda en el equipo donde está " +
      "abierto ETLMaster y puedes cerrar y seguir mañana.",
    faltaR: "⏳ En espera: falta R: el banco queda en gris y no " +
      "deja hacer nada dentro; el resto funciona perfecto sin él " +
      "y no se inventa ningún " +
      "valor. R se instala en el equipo donde está abierto " +
      "ETLMaster, desde el enlace oficial de CRAN, y allí se " +
      "pulsa «Comprobar R».",
    tituloRedLocal: "Probar en el móvil (red local)",
    textoRedLocal: "Entras por tu wifi de casa, sin cifrar: nunca en una wifi pública.",
    ayudaRedLocal: null,
    dondeR: "R vive en el equipo donde está abierto ETLMaster, no en el móvil.",
    dondeParquet: "El extra Parquet vive en ese equipo, no en el móvil.",
    promesa: "Abre uno o empieza algo nuevo. Tus datos quedan " +
      "en el equipo donde está abierto ETLMaster.",
    confianza: "Sin cuentas y sin registro. Por tu wifi viajan " +
      "sin cifrar.",
  },
  servidor: {
    subtitulo: "Abre un tema cada vez. Nada se guarda hasta pulsar «Guardar cambios».",
    queEs: "Trae tus datos, los trabajas en un lienzo y exportas el resultado, en español llano.",
    queViene: "Programación automática: ya está en «6 · Programar».",
    guardado: "Guardado automáticamente en tu cuenta: cada " +
      "cambio se guarda solo y un aviso corto lo confirma con la " +
      "hora. Tu trabajo queda en el servidor, dentro de tu " +
      "cuenta, y puedes cerrar y seguir mañana.",
    faltaR: "⏳ En espera: falta R: el banco queda en gris y no " +
      "deja hacer nada dentro; el resto funciona perfecto sin él " +
      "y no se inventa ningún " +
      "valor. R vive en el servidor, no en tu equipo: si falta, " +
      "pide a quien administra que lo instale allí y pulsa " +
      "«Comprobar R» para comprobar el R del servidor.",
    tituloRedLocal: "Acceso: manda tu cuenta",
    textoRedLocal: "Entras con tu cuenta y cada cuenta ve solo lo suyo. Sin HTTPS delante, no salgas de casa.",
    ayudaRedLocal: "",
    dondeR: "R vive en el servidor: si falta, pide a quien administra que lo instale allí.",
    dondeParquet: "El extra Parquet vive en el servidor, no en tu equipo.",
    promesa: "Abre uno o empieza algo nuevo. Tus datos quedan " +
      "en tu cuenta.",
    confianza: "Tu espacio es solo de tu cuenta: ninguna otra " +
      "cuenta ve tus proyectos.",
  },
};
function pintarTextosPorModo(modo) {
  modoUso = TEXTOS_POR_MODO[modo] ? modo : "este_equipo";
  window.modoUsoETLMaster = modoUso;
  const textos = TEXTOS_POR_MODO[modoUso];
  const poner = (id, texto) => {
    const caja = $(id);
    if (caja && texto !== null && texto !== undefined)
      caja.textContent = texto;
  };
  poner("subtitulo-ajustes", textos.subtitulo);
  poner("texto-que-es", textos.queEs);
  poner("texto-que-viene-despues", textos.queViene);
  poner("aviso-guardado-ayuda", textos.guardado);
  poner("aviso-falta-r-ayuda", textos.faltaR);
  poner("titulo-red-local", textos.tituloRedLocal);
  poner("texto-red-local", textos.textoRedLocal);
  const ayudaRed = $("ayuda-red-local");
  if (ayudaRed && textos.ayudaRedLocal !== null)
    ayudaRed.hidden = textos.ayudaRedLocal === "";
  for (const [id, texto] of [["donde-r", textos.dondeR],
                             ["donde-parquet", textos.dondeParquet]]) {
    const nota = $(id);
    if (nota) { nota.textContent = texto; nota.hidden = !texto; }
  }
  const promesa = document.querySelector(".promesa-entrada");
  if (promesa) promesa.textContent = textos.promesa;
  const confianza = document.querySelector(".confianza-entrada");
  if (confianza) confianza.textContent = textos.confianza;
  /* El modo manda en la tarjeta R desde el arranque, antes de
     saber si R responde: en servidor ningun enlace local. */
  aplicarTarjetaRPorModo();
  pintarFranja();
}
function pintarDeclaracionModo(estadoServidor) {
  /* La tarjeta Acceso compone de esta misma verdad. */
  if (typeof pintarTarjetaAcceso === "function") {
    pintarTarjetaAcceso(estadoServidor);
  }
  const caja = $("declaracion-modo");
  if (caja && estadoServidor && estadoServidor.declaracion) {
    caja.textContent = estadoServidor.declaracion;
  }
  if (estadoServidor && estadoServidor.modo)
    pintarTextosPorModo(estadoServidor.modo);
  const admin = $("admin-registro-estado");
  if (admin && estadoServidor && estadoServidor.modo_servidor) {
    admin.textContent = textoRegistroAcceso(estadoServidor);
  }
}
function cerrarDialogosParaAcceso() {
  /* Un diálogo modal vive en la capa superior del navegador, por
     encima de cualquier z-index: si la sesión caduca con uno
     abierto, taparía el acceso y atraparía el foco. Se cierra
     como en el cambio de etapa; sus campos quedan en el DOM y
     lo no guardado se declara sin guardar, nunca fingido. */
  document.querySelectorAll("dialog[open]")
    .forEach((dialogo) => dialogo.close());
}
function pintarAccesoServidor(estadoServidor) {
  cerrarDialogosParaAcceso();
  $("acceso-servidor").hidden = false;
  $("acceso-alternar").hidden = !estadoServidor.registro_abierto;
  if (registroEnAcceso && !estadoServidor.registro_abierto) {
    registroEnAcceso = false;
    $("acceso-titulo").textContent = "Inicia sesión";
    $("acceso-enviar").textContent = "Iniciar sesión";
    $("acceso-ayuda").hidden = true;
  }
  $("acceso-modo").textContent = estadoServidor.declaracion || "";
  $("acceso-registro-estado").textContent =
    textoRegistroAcceso(estadoServidor);
  pintarDeclaracionModo(estadoServidor);
  $("acceso-correo").focus();
}
function mostrarAccesoCaducada() {
  if (accesoCaducadoMostrado) return;
  accesoCaducadoMostrado = true;
  ocultarAvisoSesion();
  /* Dónde estaba ya vive en el navegador (proyecto, etapa y
     panel); no se guarda ningún dato del trabajo aquí. */
  api("/api/servidor/estado").then((estadoServidor) => {
    pintarAccesoServidor(estadoServidor);
    if (correoServidor) $("acceso-correo").value = correoServidor;
    mensaje("mensaje-acceso",
      "Tu sesión se ha cerrado por seguridad. Entra de nuevo con " +
      "la misma cuenta y seguirás en el proyecto y el panel donde " +
      "estabas. Lo guardado sigue guardado; lo que no hubieras " +
      "guardado sigue sin guardar hasta que pulses «Guardar».",
      "fallo");
  }).catch(() => {
    cerrarDialogosParaAcceso();
    $("acceso-servidor").hidden = false;
  });
}
function ocultarAvisoSesion() {
  const aviso = $("aviso-sesion");
  if (aviso) aviso.hidden = true;
  if (cuentaAtrasSesion) clearInterval(cuentaAtrasSesion);
  cuentaAtrasSesion = null;
}
function programarAvisoSesion(info) {
  if (!info) return;
  sesionServidor = info;
  if (temporizadorAvisoSesion) clearTimeout(temporizadorAvisoSesion);
  if (temporizadorCierreSesion) clearTimeout(temporizadorCierreSesion);
  ocultarAvisoSesion();
  /* El reloj del servidor manda: se corrige el del navegador. */
  const desfase = Date.parse(info.ahora_servidor) - Date.now();
  const avisoEn = Date.parse(info.aviso_en) - desfase;
  const cierreEn = Date.parse(info.cierra_en) - desfase;
  const mostrar = () => {
    const aviso = $("aviso-sesion");
    if (!aviso || accesoCaducadoMostrado) return;
    aviso.hidden = false;
    const pintar = () => {
      const quedan = Math.max(
        0, Math.round((cierreEn - Date.now()) / 1000));
      const texto = quedan >= 90
        ? Math.round(quedan / 60) + " minutos"
        : quedan >= 60 ? "1 minuto"
        : quedan + " segundos";
      $("aviso-sesion-texto").textContent =
        "Tu sesión se cierra en " + texto + " por seguridad. " +
        "Lo guardado sigue guardado; lo que no hayas guardado, " +
        "guárdalo o pulsa «Seguir dentro».";
    };
    pintar();
    if (cuentaAtrasSesion) clearInterval(cuentaAtrasSesion);
    cuentaAtrasSesion = setInterval(pintar, 1000);
  };
  const hastaAviso = avisoEn - Date.now();
  if (hastaAviso <= 0) mostrar();
  else temporizadorAvisoSesion = setTimeout(mostrar, hastaAviso);
  const hastaCierre = Math.max(0, cierreEn - Date.now());
  temporizadorCierreSesion = setTimeout(async () => {
    /* Otra pestaña pudo renovar la misma sesión: se comprueba
       antes de echar a nadie. Comprobar no renueva. */
    const estadoServidor = await api("/api/servidor/estado")
      .catch(() => null);
    if (estadoServidor && estadoServidor.autenticado) {
      programarAvisoSesion(estadoServidor.sesion);
    } else {
      mostrarAccesoCaducada();
    }
  }, hastaCierre + 250);
}
async function renovarSesionUsoReal(forzar) {
  if (!modoServidor || accesoCaducadoMostrado) return;
  const ahora = Date.now();
  if (!forzar && ahora - ultimoUsoSesion < 60000) return;
  ultimoUsoSesion = ahora;
  try {
    const datos = await apiJson(
      "/api/cuenta/sesion/actividad", "POST", {});
    programarAvisoSesion(datos.sesion);
  } catch (error) { /* el 401 ya enseña el acceso; otro fallo, no */ }
}
/* Solo uso real de la persona renueva: tocar o teclear. Las
   peticiones de fondo de la app no cuentan como uso. */
for (const evento of ["pointerdown", "keydown", "touchstart"]) {
  document.addEventListener(evento, () => {
    if ($("acceso-servidor").hidden) renovarSesionUsoReal(false);
  }, { passive: true });
}
$("sesion-seguir-dentro").addEventListener("click", async () => {
  ultimoUsoSesion = 0;
  await renovarSesionUsoReal(true);
  if (!accesoCaducadoMostrado) ocultarAvisoSesion();
});
$("acceso-alternar").addEventListener("click", () => {
  registroEnAcceso = !registroEnAcceso;
  $("acceso-titulo").textContent = registroEnAcceso ? "Crea tu cuenta" : "Inicia sesión";
  $("acceso-enviar").textContent = registroEnAcceso ? "Crear cuenta" : "Iniciar sesión";
  $("acceso-alternar").textContent = registroEnAcceso
    ? "Ya tengo cuenta" : "Crear una cuenta";
  $("acceso-ayuda").hidden = !registroEnAcceso;
  $("acceso-contrasena").autocomplete =
    registroEnAcceso ? "new-password" : "current-password";
  mensaje("mensaje-acceso", "", "exito");
});
$("formulario-acceso").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const boton = $("acceso-enviar");
  boton.disabled = true;
  try {
    const datos = await apiJson(
      registroEnAcceso ? "/api/cuenta/registro" : "/api/cuenta/login",
      "POST", { correo: $("acceso-correo").value.trim(),
        contrasena: $("acceso-contrasena").value });
    $("acceso-contrasena").value = "";
    if (correoServidor && datos.correo === correoServidor) {
      /* Misma cuenta y misma página: se sigue donde se estaba,
         sin recargar y sin fingir guardado lo no guardado. */
      csrfServidor = datos.csrf;
      accesoCaducadoMostrado = false;
      $("acceso-servidor").hidden = true;
      programarAvisoSesion(datos.sesion);
      $("aviso-sesion-texto").textContent =
        "Has vuelto a entrar. Sigues en el proyecto y el panel " +
        "donde estabas; lo que no hubieras guardado sigue sin " +
        "guardar hasta que pulses «Guardar».";
      $("aviso-sesion").hidden = false;
      boton.disabled = false;
    } else {
      location.reload();
    }
  } catch (error) {
    mensaje("mensaje-acceso", error.message, "fallo");
    boton.disabled = false;
  }
});
$("cerrar-sesion").addEventListener("click", async () => {
  if (ajustesSucios()) {
    const eleccion = await preguntarSalirAjustes();
    if (eleccion === "seguir") return;
    if (eleccion === "guardar") guardarAjustes();
    else descartarAjustes();
  }
  try { await api("/api/cuenta/logout", { method: "POST" }); }
  catch (error) { /* la recarga enseña el acceso igualmente */ }
  location.reload();
});

async function pintarAdminCuentas() {
  const zona = $("admin-cuentas");
  try {
    const datos = await api("/api/admin/cuentas");
    zona.innerHTML = "";
    for (const cuenta of datos.cuentas) {
      const fila = document.createElement("div");
      fila.className = "fila-botones";
      const texto = document.createElement("span");
      texto.textContent = cuenta.correo + " · " +
        (cuenta.rol === "admin" ? "administrador" : "usuario") + " · " +
        (cuenta.activa ? "activa" : "desactivada") + " · uso " +
        cuenta.uso_mb + " MB" +
        (cuenta.cuota_mb ? " de " + cuenta.cuota_mb + " MB" : " (sin cuota)") +
        (cuenta.es_tu_cuenta ? " · eres tú" : "");
      fila.appendChild(texto);
      const accion = async (cuerpo, confirmar) => {
        if (confirmar && !await confirmarCapa({
            titulo: "¿Seguir?", texto: confirmar,
            aceptar: "Borrar la cuenta", peligro: true })) return;
        try {
          await apiJson("/api/admin/cuentas/accion", "POST", cuerpo);
          mensaje("mensaje-admin", "Hecho.", "exito");
          pintarAdminCuentas();
        } catch (error) { mensaje("mensaje-admin", error.message, "fallo"); }
      };
      const boton = (etiqueta, fn) => {
        const b = document.createElement("button");
        b.type = "button"; b.className = "boton secundario";
        b.textContent = etiqueta; b.addEventListener("click", fn);
        fila.appendChild(b);
      };
      if (!cuenta.es_tu_cuenta) {
        boton(cuenta.rol === "admin" ? "Quitar admin" : "Hacer admin", () =>
          accion({ correo: cuenta.correo,
            rol: cuenta.rol === "admin" ? "usuario" : "admin" }));
        boton(cuenta.activa ? "Desactivar" : "Reactivar", () =>
          accion({ correo: cuenta.correo, activa: !cuenta.activa }));
        boton("Cuota…", async () => {
          const valor = await pedirTextoCapa({
            titulo: "Cuota para " + cuenta.correo,
            texto: "Cuota en MB (0 = sin límite). Cancelar no " +
              "cambia nada.",
            valor: String(cuenta.cuota_mb || 0),
            aceptar: "Guardar la cuota" });
          if (valor === null) return;
          accion({ correo: cuenta.correo, cuota_mb: Number(valor) });
        });
        boton("Restablecer contraseña…", () => {
          $("admin-restablecer-correo").value = cuenta.correo;
          $("admin-restablecer-contrasena").focus();
          mensaje("mensaje-admin",
            "Escribe la contraseña nueva para " + cuenta.correo + ".",
            "exito");
        });
        boton("Borrar…", () => accion(
          { correo: cuenta.correo, rol: "borrar" },
          "Borrar la cuenta " + cuenta.correo + " y todos sus datos " +
          "para siempre. ¿Seguir?"));
      }
      zona.appendChild(fila);
    }
  } catch (error) { zona.textContent = error.message; }
}
$("admin-crear-cuenta").addEventListener("click", async () => {
  try {
    await apiJson("/api/admin/cuentas", "POST", {
      correo: $("admin-nuevo-correo").value,
      contrasena: $("admin-nueva-contrasena").value,
      rol: $("admin-nuevo-rol").value });
    $("admin-nueva-contrasena").value = "";
    mensaje("mensaje-admin", "Cuenta creada.", "exito");
    pintarAdminCuentas();
  } catch (error) { mensaje("mensaje-admin", error.message, "fallo"); }
});
$("admin-restablecer").addEventListener("click", async () => {
  const boton = $("admin-restablecer");
  boton.disabled = true;
  try {
    const resultado = await apiJson(
      "/api/admin/cuentas/restablecer-contrasena", "POST", {
        correo: $("admin-restablecer-correo").value.trim(),
        contrasena: $("admin-restablecer-contrasena").value });
    $("admin-restablecer-contrasena").value = "";
    mensaje("mensaje-admin",
      resultado.mensaje || "Contraseña restablecida.", "exito");
  } catch (error) {
    mensaje("mensaje-admin", error.message, "fallo");
  } finally {
    boton.disabled = false;
  }
});
/* Copia de seguridad: estado verdadero, aviso sin cifrar
   al descargar, probar sin tocar lo vivo y restaurar enseñando
   antes qué se sustituye y de qué fecha es la copia. */
let estadoCopiaActual = null;
function fechaCopiaTexto(iso) {
  if (!iso) return "todavía ninguna";
  const fecha = new Date(iso);
  if (isNaN(fecha)) return "todavía ninguna";
  return fecha.toLocaleString("es-ES", {
    timeZone: "Europe/Madrid", day: "numeric", month: "long",
    year: "numeric", hour: "2-digit", minute: "2-digit" });
}
function pintarEstadoCopia(estadoCopia) {
  estadoCopiaActual = estadoCopia;
  const bytesCopia = estadoCopia.automaticas_bytes || 0;
  const mb = bytesCopia && bytesCopia < 1024 * 1024
    ? Math.max(1, Math.round(bytesCopia / 1024)) + " KB"
    : (bytesCopia / (1024 * 1024)).toFixed(1).replace(".", ",") + " MB";
  let fallo = "";
  if (estadoCopia.ultimo_fallo_automatica) {
    fallo = "<p><strong>La última copia automática no se pudo " +
      "hacer</strong> (" +
      escapar(fechaCopiaTexto(
        estadoCopia.ultimo_fallo_automatica.fecha)) + "): " +
      escapar(estadoCopia.ultimo_fallo_automatica.motivo) +
      (/[.!?…]$/.test(
          estadoCopia.ultimo_fallo_automatica.motivo.trim())
        ? "" : ".") +
      (estadoCopia.ultima_copia_automatica
        ? " La última buena sigue siendo la de arriba."
        : " Todavía no hay ninguna copia automática buena.") +
      "</p>";
  }
  if (estadoCopia.fallo_estado &&
      !estadoCopia.ultimo_fallo_automatica) {
    fallo += "<p><strong>" + escapar(estadoCopia.fallo_estado) +
      "</strong></p>";
  }
  const html =
    "<ul>" +
    "<li>Última copia descargada a mano: <strong>" +
      escapar(fechaCopiaTexto(estadoCopia.ultima_copia_manual)) +
      "</strong></li>" +
    "<li>Última copia automática: <strong>" +
      escapar(fechaCopiaTexto(estadoCopia.ultima_copia_automatica)) +
      "</strong></li>" +
    "<li>Restauración comprobada: <strong>" +
      escapar(fechaCopiaTexto(
        estadoCopia.ultima_restauracion_probada)) +
      "</strong></li>" +
    "<li>Copias automáticas guardadas: <strong>" +
      estadoCopia.automaticas_guardadas + " (" + mb + ")</strong> " +
      escapar(estadoCopia.automaticas_sitio) + ".</li></ul>" +
    fallo +
    /* Estado malo declarado en llano con siguiente
       paso; nunca «protegido» a secas si algo falta. */
    (!estadoCopia.ultima_copia_manual &&
      !estadoCopia.ultima_copia_automatica
      ? "<p><strong>Sin copia todavía.</strong> Siguiente " +
        "paso: «Descargar mi copia de seguridad».</p>" : "") +
    (!estadoCopia.ultima_restauracion_probada
      ? "<p><strong>Restauración sin comprobar todavía.</" +
        "strong> Siguiente paso: «Probar una copia sin tocar " +
        "lo mío».</p>" : "") +
    '<p class="suave">' + escapar(estadoCopia.retencion) + " " +
      escapar(estadoCopia.automatica_declaracion) + "</p>" +
    '<p class="suave">' + escapar(estadoCopia.sin_cifrar) + " " +
      escapar(estadoCopia.permisos) + "</p>";
  const zona = modoServidor ? $("copia-cuenta-estado")
    : $("copia-local-estado");
  if (zona) zona.innerHTML = html;
  const cortoCopia = estadoCopia.ultimo_fallo_automatica
    ? "⚠ La última copia automática falló."
    : [estadoCopia.ultima_copia_manual,
        estadoCopia.ultima_copia_automatica].filter(Boolean).length
      ? "Última copia: " + fechaCopiaTexto(
          [estadoCopia.ultima_copia_manual,
            estadoCopia.ultima_copia_automatica]
            .filter(Boolean).sort().pop()) + "."
      : "Sin copia todavía.";
  for (const idCorto of ["resumen-corto-copia-local",
                         "resumen-corto-copia-cuenta",
                         "resumen-acordeon-copia"]) {
    const cajaCorta = $(idCorto);
    if (cajaCorta) cajaCorta.textContent = cortoCopia;
  }
  const resumenCopia = $("resumen-copia");
  if (resumenCopia) {
    const fechas = [estadoCopia.ultima_copia_manual,
      estadoCopia.ultima_copia_automatica].filter(Boolean).sort();
    resumenCopia.textContent = fechas.length
      ? "Última copia: " +
        fechaCopiaTexto(fechas[fechas.length - 1]) + "."
      : "Sin copia todavía.";
    if (estadoCopia.ultimo_fallo_automatica) {
      resumenCopia.textContent += " La última copia automática no se " +
        "pudo hacer (" +
        fechaCopiaTexto(estadoCopia.ultimo_fallo_automatica.fecha) +
        "): " + estadoCopia.ultimo_fallo_automatica.motivo;
    }
  }
}
async function cargarEstadoCopia() {
  if (modoServidor && !correoServidor) return null;
  try {
    const estadoCopia = await api(modoServidor
      ? "/api/cuenta/copia/estado" : "/api/copia/estado");
    pintarEstadoCopia(estadoCopia);
    return estadoCopia;
  } catch (error) {
    const zona = modoServidor ? $("copia-cuenta-estado")
      : $("copia-local-estado");
    if (zona) zona.textContent =
      "No se ha podido comprobar el estado de la copia: " +
      error.message;
    const resumenCopia = $("resumen-copia");
    if (resumenCopia) resumenCopia.textContent =
      "No se ha podido comprobar el estado de la copia.";
    for (const idCorto of ["resumen-corto-copia-local",
                           "resumen-corto-copia-cuenta",
                           "resumen-acordeon-copia"]) {
      const cajaCorta = $(idCorto);
      if (cajaCorta) cajaCorta.textContent =
        "⚠ No se ha podido comprobar.";
    }
    return null;
  }
}
function confirmarDescargaCopia(aviso, boton) {
  /* Confirmación en la página: el confirm nativo
     congelaba la pantalla entera y la persona abandonó sin archivo
     ni error. Escape o Cancelar no descarga nada y el foco
     vuelve al botón que lo abrió. */
  const dialogo = $("dialogo-descargar-copia");
  if (!dialogo || typeof dialogo.showModal !== "function") {
    return Promise.resolve(true);
  }
  $("dialogo-descargar-copia-texto").textContent = aviso;
  return new Promise((resolver) => {
    const confirmar = $("dialogo-descargar-copia-confirmar");
    const cancelar = $("dialogo-descargar-copia-cancelar");
    const cerrar = (valor) => {
      confirmar.removeEventListener("click", alConfirmar);
      cancelar.removeEventListener("click", alCancelar);
      dialogo.removeEventListener("cancel", alCancelar);
      if (dialogo.open) dialogo.close();
      if (boton && document.contains(boton)) {
        boton.focus({ preventScroll: true });
      }
      resolver(valor);
    };
    const alConfirmar = () => cerrar(true);
    const alCancelar = (evento) => {
      if (evento) evento.preventDefault();
      cerrar(false);
    };
    confirmar.addEventListener("click", alConfirmar);
    cancelar.addEventListener("click", alCancelar);
    dialogo.addEventListener("cancel", alCancelar);
    dialogo.showModal();
    cancelar.focus({ preventScroll: true });
  });
}
async function descargarCopia(url, boton, mensajeId) {
  const aviso = (estadoCopiaActual && estadoCopiaActual.sin_cifrar) ||
    "La copia no va cifrada: lleva tus proyectos y tus datos, " +
    "incluidas personas si las hay. Guárdala como una llave.";
  if (!await confirmarDescargaCopia(aviso, boton)) {
    mensaje(mensajeId,
      "Descarga cancelada.", "exito");
    return;
  }
  const textoBoton = boton ? boton.textContent : "";
  if (boton) boton.textContent = "Preparando tu copia…";
  mensaje(mensajeId,
    "Preparando tu copia de seguridad… Si hay muchos datos " +
    "puede tardar un poco; no cierres esta ventana.", "exito");
  const nombre = await descargarArchivo(url, boton, mensajeId,
    (error) => mensaje(mensajeId,
      "No se ha podido descargar la copia: " + error.message +
      " No se ha tocado nada de lo tuyo; vuelve a intentarlo " +
      "con «Descargar mi copia de seguridad» y, si se repite, " +
      "revisa que quede espacio en el disco.", "fallo"));
  if (boton) boton.textContent = textoBoton;
  if (nombre) {
    mensaje(mensajeId,
      "Copia descargada: «" + nombre + "».", "exito");
  }
  await cargarEstadoCopia();
  pintarTarjetaProteccion();
}
async function probarCopia(archivo, urlProbar, mensajeId) {
  mensaje(mensajeId,
    "Probando tu copia sin tocar lo tuyo… Si es grande puede " +
    "tardar un poco; no cierres esta ventana.", "exito");
  const datos = new FormData();
  datos.append("archivo", archivo);
  let resultado;
  try {
    resultado = await api(urlProbar,
      { method: "POST", body: datos });
  } catch (error) {
    throw new Error(error.message +
      " No se ha tocado nada de lo tuyo; revisa que el archivo " +
      "es el ZIP de una copia de ETLMaster y vuelve a intentarlo.");
  }
  mensaje(mensajeId,
    "Copia correcta: " + resultado.proyectos + " proyecto(s) y " +
    resultado.paneles + " panel(es), del " +
    fechaCopiaTexto(resultado.creada_en) + ".", "exito");
  await cargarEstadoCopia();
  pintarTarjetaProteccion();
  return resultado;
}
