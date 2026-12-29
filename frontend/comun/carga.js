"use strict";
/* Arma la página: cabecera, las etapas y los diálogos viven en
   archivos por pantalla; aquí se juntan en el orden de siempre y
   después se cargan los programas en su orden. */
(async () => {
  const pantalla = document.documentElement.dataset.pantalla || "";
  if (pantalla) {
    try { localStorage.setItem("etlmaster-etapa", pantalla); } catch (error) {}
  }
  const traer = async (ruta) => {
    const respuesta = await fetch(ruta);
    if (!respuesta.ok) throw new Error(ruta);
    return respuesta.text();
  };
  const cabecera = await traer("/frontend/comun/cabecera.html");
  document.getElementById("cabecera").outerHTML = cabecera;
  const etapas = ["proyectos", "llegada", "trabajo", "salida",
    "dashboard", "programar", "ajustes"];
  const principal = document.getElementById("contenido");
  const propia = principal.querySelector(".etapa");
  for (const nombre of etapas) {
    const id = nombre === "dashboard" ? "etapa-informes"
      : nombre === "ajustes" ? "etapa-herramientas" : "etapa-" + nombre;
    if (propia && propia.id === id) { principal.appendChild(propia); continue; }
    const html = await traer("/frontend/" + nombre + ".html");
    const doc = new DOMParser().parseFromString(html, "text/html");
    const seccion = doc.getElementById(id);
    if (seccion) principal.appendChild(document.importNode(seccion, true));
  }
  const dialogos = await traer("/frontend/comun/dialogos.html");
  document.getElementById("dialogos").outerHTML = dialogos;
  const programas = ["/frontend/comun/ajustes-tema.js", "/frontend/comun/api-y-menu.js", "/frontend/comun/navegacion-etapas.js", "/frontend/comun/proyectos-lista.js", "/frontend/comun/buscador-intencion.js", "/frontend/comun/fuentes-origen.js", "/frontend/comun/llegada-subida.js", "/frontend/comun/trabajo-anadir-movil.js", "/frontend/comun/trabajo-historial-gestos.js", "/frontend/comun/trabajo-lista-controles.js", "/frontend/comun/trabajo-lienzo-clic.js", "/frontend/comun/trabajo-avisos-no-encajan.js", "/frontend/comun/editor-calidad-clave.js", "/frontend/comun/editor-calidad.js", "/frontend/comun/editor-parametros.js", "/frontend/comun/editor-paso-retirado.js", "/frontend/comun/editor-cierre.js", "/frontend/comun/panel-estado.js", "/frontend/comun/salida-errores.js", "/frontend/comun/banco-iconos.js", "/frontend/comun/banco-sugerida.js", "/frontend/comun/salida-lista-estrecho.js", "/frontend/comun/banco-inspeccion.js", "/frontend/comun/banco-previa.js", "/frontend/comun/banco-columnas.js", "/frontend/comun/exportar-salida.js", "/frontend/comun/aviso-r.js", "/frontend/comun/copia-restaurar.js"].concat(
    ["/activos/echarts.min.js", "/activos/gridstack-all.js"],
    ["/frontend/comun/dashboard-modos.js", "/frontend/comun/dashboard-geo.js", "/frontend/comun/dashboard-tabla.js", "/frontend/comun/dashboard-edicion.js", "/frontend/comun/dashboard-lienzo.js", "/frontend/comun/dashboard-filtro.js", "/frontend/comun/dashboard-cifra.js", "/frontend/comun/dashboard-pantalla.js", "/frontend/comun/dashboard-catalogo.js", "/frontend/comun/dashboard-modificar.js", "/frontend/comun/dashboard-fuentes.js", "/frontend/comun/dashboard-actualizacion.js", "/frontend/comun/dashboard-pintado.js", "/frontend/comun/dashboard-editor-avisos.js", "/frontend/comun/dashboard-avisos-centro.js", "/frontend/comun/dashboard-exportar-rutas.js", "/frontend/comun/dashboard-exportar-documentos.js"], ["/frontend/comun/atajos.js", "/frontend/comun/visita-guiada.js"]);
  for (const ruta of programas) {
    await new Promise((resolver, rechazar) => {
      const guion = document.createElement("script");
      guion.src = ruta;
      guion.onload = resolver;
      guion.onerror = rechazar;
      document.body.appendChild(guion);
    });
  }
  if (document.documentElement.dataset.ayuda === "abierta") {
    /* Ayuda vive como acordeón dentro de Ajustes: esta página
       abre esa etapa con el acordeón desplegado. */
    let veces = 0;
    const esperar = setInterval(() => {
      const boton = document.getElementById("boton-acordeon-ayuda");
      if (!boton) return;
      if (typeof mostrarEtapa === "function"
          && !(typeof visitaGuiadaAbierta === "function" &&
               visitaGuiadaAbierta())
          && document.body.dataset.etapa !== "herramientas") {
        mostrarEtapa("herramientas");
      }
      if (boton.getAttribute("aria-expanded") !== "true" &&
          !(typeof visitaGuiadaAbierta === "function" &&
            visitaGuiadaAbierta())) boton.click();
      if (++veces >= 30) clearInterval(esperar);
    }, 100);
    setTimeout(() => clearInterval(esperar), 10000);
  }
  if (pantalla === "proyectos") {
    /* Al abrir con proyecto guardado se entra en Llegada; esta
       pantalla pide Proyectos y se respeta en cuanto arranca. */
    let veces = 0;
    const esperar = setInterval(() => {
      if (typeof mostrarEtapa !== "function") return;
      if (typeof visitaGuiadaAbierta === "function" &&
          visitaGuiadaAbierta()) {
        /* La visita manda sobre las etapas mientras dura. */
      } else if (document.body.dataset.etapa !== "proyectos") {
        mostrarEtapa("proyectos");
      } else if (++veces >= 30) {
        clearInterval(esperar);
      }
    }, 100);
    setTimeout(() => clearInterval(esperar), 10000);
  }
})();
