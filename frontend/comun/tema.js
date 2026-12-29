"use strict";
/* Tema: tres opciones —Automático (sigue a tu
   equipo, prefers-color-scheme), Claro y Oscuro—. El antiguo modo
   por hora ya no existe. Migración sin cambio silencioso: quien
   tenía «sistema» pasa a «automatico» con el mismo aspecto; quien
   tenía «automatico» por hora pasa a seguir a su
   equipo y queda un aviso visible una sola vez
   (etlmaster-aviso-tema-por-hora) que lo declara. Quien tenía
   «automatico» de antes de ya significaba seguir al
   equipo: se queda en «automatico» sin aviso. La preferencia va
   en data-tema y el aspecto resultante en data-tema-efectivo,
   fijados antes del primer pintado, sin parpadeo. */
function migrarTemaGuardado(guardado, marca) {
  /* Devuelve [preferencia nueva, avisar del fin del modo por hora]. */
  if (guardado === "sistema") return ["automatico", false];
  if (guardado === "automatico" && marca === "0.10.65") {
    return ["automatico", true];
  }
  return [guardado, false];
}
function temaEfectivoDe(preferencia, equipoOscuro) {
  if (preferencia === "automatico") return equipoOscuro ? "oscuro" : "claro";
  return preferencia;
}
try {
  const temaGuardado = localStorage.getItem("etlmaster-tema");
  const marcaTema = localStorage.getItem("etlmaster-tema-migrado");
  const migracionTema = migrarTemaGuardado(temaGuardado, marcaTema);
  const temaPreferencia = migracionTema[0];
  if (marcaTema !== "0.11.347") {
    if (temaPreferencia !== temaGuardado && temaPreferencia) {
      localStorage.setItem("etlmaster-tema", temaPreferencia);
    }
    if (migracionTema[1] &&
        localStorage.getItem("etlmaster-aviso-tema-por-hora") !== "visto") {
      localStorage.setItem("etlmaster-aviso-tema-por-hora", "pendiente");
    }
    localStorage.setItem("etlmaster-tema-migrado", "0.11.347");
  }
  if (localStorage.getItem("etlmaster-aviso-tema-por-hora") === "pendiente") {
    document.documentElement.dataset.avisoTemaPorHora = "pendiente";
  }
  if (["claro", "oscuro", "automatico"].includes(temaPreferencia)) {
    document.documentElement.dataset.tema = temaPreferencia;
    document.documentElement.dataset.temaEfectivo = temaEfectivoDe(
      temaPreferencia,
      window.matchMedia("(prefers-color-scheme: dark)").matches);
  }
  const densidadGuardada = localStorage.getItem("etlmaster-densidad");
  if (["comoda", "compacta"].includes(densidadGuardada)) {
    document.documentElement.dataset.densidad = densidadGuardada;
  }
  const letraGuardada = Number(localStorage.getItem("etlmaster-letra"));
  if ([0.9, 1, 1.125, 1.25].includes(letraGuardada)) {
    document.documentElement.style.fontSize = (16 * letraGuardada) + "px";
    document.documentElement.dataset.letra = String(letraGuardada);
  }
} catch (error) { /* Sin almacenamiento, se queda en claro. */ }
