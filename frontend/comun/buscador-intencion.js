"use strict";
const CONCEPTOS_BUSQUEDA = (() => {
  const mapa = new Map();
  GRUPOS_SINONIMOS_BUSQUEDA.forEach((grupo, indice) => {
    for (const palabra of grupo) {
      for (const clave of [palabra, raizPalabra(palabra)]) {
        if (!mapa.has(clave)) mapa.set(clave, new Set());
        mapa.get(clave).add(indice);
      }
    }
  });
  return mapa;
})();
function conceptosToken(token) {
  const salida = new Set();
  for (const clave of [token, raizPalabra(token)])
    for (const indice of CONCEPTOS_BUSQUEDA.get(clave) || [])
      salida.add(indice);
  return salida;
}
function fraseEnTexto(frase, textoNormalizado) {
  return Boolean(frase) && (" " + textoNormalizado + " ")
    .includes(" " + frase + " ");
}
function puntuarPlantilla(plantilla, texto, sector, ritmo) {
  const frase = normalizarBusqueda(texto);
  const tokens = [...new Set(frase.split(" ").filter((w) =>
    w.length >= 2 && !PALABRAS_VACIAS_BUSQUEDA.has(w)))].slice(0, 24);
  const campos = [
    ["nombre", 10, [plantilla.nombre]],
    ["palabras", 9, plantilla.palabras_clave || []],
    ["sector", 4, [plantilla.sector, ...(plantilla.tipos_negocio || [])]],
    ["base", 4, [plantilla.base_nombre || ""]],
    ["descripcion", 3, [plantilla.descripcion || ""]],
    ["descripcion", 2.5, [plantilla.tarea_llano || "",
      plantilla.para_quien || "", plantilla.necesitas || "",
      plantilla.obtienes || ""]],
    ["variantes", 5, (plantilla.variantes || []).flatMap((v) =>
      [v.nombre, ...(v.palabras || [])])],
    ["descripcion", 2, (plantilla.variantes || []).map((v) =>
      v.explicacion || "")],
  ].map(([etiqueta, peso, textos]) => {
    const limpios = textos.filter(Boolean);
    const bolsa = new Set();
    const raices = new Set();
    const conceptos = new Set();
    for (const t of limpios)
      for (const w of normalizarBusqueda(t).split(" ")) {
        if (!w || PALABRAS_VACIAS_BUSQUEDA.has(w)) continue;
        bolsa.add(w);
        raices.add(raizPalabra(w));
        for (const c of conceptosToken(w)) conceptos.add(c);
      }
    return { etiqueta, peso, normalizados: limpios.map(normalizarBusqueda),
      bolsa, raices, conceptos };
  });
  let puntos = 0;
  const acertados = new Set();
  for (const token of tokens) {
    const raiz = raizPalabra(token);
    const conceptos = conceptosToken(token);
    const contribuciones = [];
    for (const campo of campos) {
      let calidad = 0;
      if (campo.bolsa.has(token)) calidad = 1;
      else if (campo.raices.has(raiz)) calidad = 0.92;
      else if ([...conceptos].some((c) => campo.conceptos.has(c)))
        calidad = 0.68;
      if (calidad) contribuciones.push([campo.peso * calidad, campo.etiqueta]);
    }
    if (!contribuciones.length) continue;
    acertados.add(token);
    contribuciones.sort((a, b) => b[0] - a[0]);
    let suma = contribuciones[0][0] +
      0.2 * contribuciones.slice(1).reduce((s, c) => s + c[0], 0);
    if (contribuciones.every((c) => c[1] === "descripcion")) suma *= 0.45;
    puntos += Math.min(suma, 14) * 2.2;
  }
  if (tokens.length && acertados.size)
    puntos *= 0.55 + 0.45 * (acertados.size / tokens.length);
  const nombreNorm = normalizarBusqueda(plantilla.nombre);
  if (frase && frase === nombreNorm) puntos += 1000;
  else if (frase) {
    const una = frase.split(" ").length === 1;
    let bonus = fraseEnTexto(frase, nombreNorm) ? (una ? 55 : 90) : 0;
    for (const campo of campos)
      if (campo.normalizados.some((t) => fraseEnTexto(frase, t)))
        bonus = Math.max(bonus, campo.etiqueta === "nombre"
          ? (una ? 55 : 90)
          : campo.etiqueta === "palabras" ? (una ? 55 : 70) : 15);
    puntos += bonus;
    if (tokens.length === 1 &&
        plantilla.tipo_catalogo !== "sector_contextualizada")
      puntos += 20;
  }
  let varianteId = plantilla.variante_preseleccionada || "";
  const motivos = acertados.size
    ? ["Coincide con «" + [...acertados].sort().join(", ") + "»"] : [];
  if (frase && frase !== nombreNorm) {
    for (const variante of plantilla.variantes || []) {
      if (variante.id === varianteId) continue;
      const propias = [variante.nombre, ...(variante.palabras || [])]
        .map((x) => normalizarBusqueda(x));
      if (propias.some((x) => x && fraseEnTexto(x, frase))) {
        varianteId = variante.id;
        puntos += 120;
        motivos.push("la variante «" + variante.nombre + "»");
        break;
      }
    }
  }
  /* Sector impulso, no filtro: lo de tu sector sube y lo demás
     sigue saliendo si encaja mejor. */
  if (sector && sector !== "General" && sector !== "Todos" &&
      (plantilla.categorias || [plantilla.sector]).includes(sector) &&
      puntos > 0) {
    puntos = puntos * 1.45 + 18;
    motivos.push("es de tu sector (" + sector + ")");
  }
  if (ritmo && plantilla.ritmo === ritmo) puntos += 2;
  return { puntos: Math.round(puntos), motivo: motivos.join(" y "), varianteId };
}
function marcarCategoriaPlantillas(categoria) {
  document.querySelectorAll("[data-categoria-plantilla]").forEach((boton) => {
    const activa = boton.dataset.categoriaPlantilla === (categoria || "");
    boton.classList.toggle("activa", activa);
    boton.setAttribute("aria-pressed", String(activa));
  });
}
let busquedaPlantillasToken = 0;
let resultadosBusquedaPlantillas = [];
let mostrarBusquedaPlantillas = 10;
function pintarPreguntaPlantillas(texto, resultados) {
  /* Duda o cero no es un callejón: pregunta guiada con chips.
     Misma regla que pregunta_busqueda del backend. */
  const caja = $("pregunta-plantillas");
  let pregunta = "";
  let chips = [];
  if (!resultados.length) {
    pregunta = "¿Qué quieres conseguir con tus datos?";
    chips = ["quién no ha pagado", "qué vence pronto",
      "quitar repetidos", "juntar dos archivos", "resumen por grupo",
      "qué falta"];
  } else if (resultados.length >= 2 && resultados[0].puntos > 0 &&
      resultados[1].puntos >= 0.88 * resultados[0].puntos &&
      normalizarBusqueda(texto) !==
        normalizarBusqueda(resultados[0].plantilla.nombre)) {
    pregunta = "¿Cuál se parece más a lo tuyo?";
    chips = resultados.slice(0, 3).map((x) => x.plantilla.nombre);
  }
  if (!pregunta) {
    caja.hidden = true;
    caja.innerHTML = "";
    return;
  }
  caja.hidden = false;
  caja.innerHTML = "<p>" + escapar(pregunta) + '</p>' +
    '<div class="chips-plantillas">' + chips.map((chip) =>
      '<button type="button" data-chip-plantilla="' + escapar(chip) +
      '">' + escapar(chip) + "</button>").join("") + "</div>";
  caja.querySelectorAll("[data-chip-plantilla]").forEach((boton) =>
    boton.addEventListener("click", () => {
      $("buscar-plantilla").value = boton.dataset.chipPlantilla;
      pintarAsistentePlantillas();
    }));
}
function pintarResultadosBusqueda(resultados, texto) {
  /* Una sola lista en el orden del backend, cortada a 10 tarjetas
     con «ver más»: antes se pintaban hasta 163 de golpe. */
  resultadosBusquedaPlantillas = resultados;
  mostrarBusquedaPlantillas = 10;
  const pintar = () => {
    $("titulo-recomendadas").hidden = false;
    $("titulo-recomendadas").textContent =
      "⭐ Encaja con lo que buscas" +
      (resultados.length ? " (" + resultados.length + ")" : "");
    $("plantillas-recomendadas").innerHTML = resultados.length
      ? resultados.slice(0, mostrarBusquedaPlantillas)
          .map((x) => tarjetaPlantilla(x.plantilla, x.motivo, x.varianteId))
          .join("")
      : '<p class="suave">Ninguna plantilla encaja con eso todavía. ' +
        "Cuéntame qué quieres conseguir:</p>";
    const quedan = resultados.length - mostrarBusquedaPlantillas;
    $("ver-mas-plantillas").innerHTML = quedan > 0
      ? '<button type="button" class="boton secundario" ' +
        'id="ver-mas-busqueda-plantillas">Ver más (' + quedan +
        " más)</button>"
      : "";
    const verMas = $("ver-mas-busqueda-plantillas");
    if (verMas) verMas.addEventListener("click", () => {
      mostrarBusquedaPlantillas += 10;
      pintar();
    });
    $("titulo-todas-plantillas").hidden = true;
    $("chips-sector-plantillas").hidden = true;
    $("plantillas-dialogo").innerHTML = "";
    conectarTarjetasPlantilla();
  };
  pintarPreguntaPlantillas(texto || "", resultados);
  pintar();
}
async function pintarAsistentePlantillas() {
  $("plantilla-detalle").hidden = true;
  const token = ++busquedaPlantillasToken;
  const texto = $("buscar-plantilla").value.trim();
  const sector = $("sector-plantilla").value;
  const ritmo = $("ritmo-plantilla").value;
  if (texto) {
    /* Al buscar con tus palabras manda el backend en todo el
       catálogo: el sector elegido va como impulso, no como filtro
       (no esconde la plantilla de otro sector que encaja mejor) y
       el orden es el mismo que en la API. El ritmo se sigue
       aplicando aquí, sobre lo que devuelve el backend. */
    try {
      const encontrados = await api(
        "/api/plantillas/buscar?texto=" + encodeURIComponent(texto) +
        "&sector=" + encodeURIComponent(sector));
      if (token !== busquedaPlantillasToken) return;
      const porId = new Map(catalogoPlantillas.map((p) => [p.id, p]));
      let resultados = (encontrados || [])
        .filter((r) => porId.has(r.plantilla_id))
        .map((r) => ({
          plantilla: porId.get(r.plantilla_id),
          motivo: r.motivo || "",
          puntos: r.puntos || 0,
          varianteId: r.variante_id || "",
        }));
      if (ritmo) resultados = resultados.filter((x) => x.plantilla.ritmo === ritmo);
      pintarResultadosBusqueda(resultados, texto);
      return;
    } catch (error) {
      if (token !== busquedaPlantillasToken) return;
      /* Sin backend, repuesto local con las mismas reglas. */
      const frase = normalizarBusqueda(texto);
      let puntuadas = catalogoPlantillas.map((plantilla, orden) => ({
        plantilla, orden, ...puntuarPlantilla(plantilla, texto, sector, ritmo),
      })).filter((x) => x.puntos > 0);
      if (ritmo) puntuadas = puntuadas.filter((x) => x.plantilla.ritmo === ritmo);
      /* Como el backend: exacta, puntos, General desempata. */
      puntuadas.sort((a, b) =>
        (normalizarBusqueda(a.plantilla.nombre) === frase ? 0 : 1) -
        (normalizarBusqueda(b.plantilla.nombre) === frase ? 0 : 1) ||
        b.puntos - a.puntos ||
        (a.plantilla.sector === "General" ? 0 : 1) -
        (b.plantilla.sector === "General" ? 0 : 1) ||
        a.orden - b.orden);
      pintarResultadosBusqueda(puntuadas, texto);
      return;
    }
  }
  let puntuadas = catalogoPlantillas.map((plantilla, orden) => ({
    plantilla, orden, ...puntuarPlantilla(plantilla, texto, sector, ritmo),
  }));
  /* Sin búsqueda: «Todos» enseña las 64 de siempre, sin inflar con
     las contextualizadas; en su sector sí salen, junto a la
     sectorial antigua de ese sector (categorías ya fusionadas:
     «Academia y clínica» aparece en Academia y en Clínica). Al
     buscar con texto, arriba, las contextualizadas también salen. */
  if (sector === "General") puntuadas = puntuadas.filter((x) => x.plantilla.sector === "General");
  else if (sector) puntuadas = puntuadas.filter((x) =>
    (x.plantilla.categorias || [x.plantilla.sector]).includes(sector));
  else puntuadas = puntuadas.filter((x) =>
    x.plantilla.tipo_catalogo !== "sector_contextualizada");
  if (ritmo) puntuadas = puntuadas.filter((x) => x.plantilla.ritmo === ritmo);
  puntuadas.sort((a, b) =>
    (a.plantilla.sector === "General" ? 0 : 1) - (b.plantilla.sector === "General" ? 0 : 1) ||
    b.puntos - a.puntos || a.orden - b.orden);
  $("pregunta-plantillas").hidden = true;
  $("pregunta-plantillas").innerHTML = "";
  $("ver-mas-plantillas").innerHTML = "";
  const generales = puntuadas.filter((x) => x.plantilla.sector === "General");
  const sectoriales = puntuadas.filter((x) => x.plantilla.sector !== "General");
  $("titulo-recomendadas").hidden = !generales.length;
  $("titulo-recomendadas").textContent =
    "1 · Generales — para cualquier negocio (" + generales.length + ")";
  $("plantillas-recomendadas").innerHTML = generales.length
    ? generales.map((x) => tarjetaPlantilla(x.plantilla, x.motivo, x.varianteId)).join("")
    : (sector && sector !== "General" ? "" :
      '<p class="suave">Ninguna plantilla general encaja con eso todavía. Prueba con otra palabra.</p>');
  /* 1 generales primero y 2 por sector despues, tambien
     al abrir en General: la banda por sector va debajo. */
  $("titulo-todas-plantillas").hidden =
    !(sectoriales.length || sector === "General");
  $("titulo-todas-plantillas").textContent = sector === "General"
    ? "2 · Por sector — cuando lo general no basta"
    : sector
      ? "2 · Por sector — " + sector + " (" + sectoriales.length + ")"
      : "2 · Por sector — con el nombre de tu sector (" +
        sectoriales.length + ")";
  $("chips-sector-plantillas").hidden = false;
  $("plantillas-dialogo").innerHTML = sectoriales.map((x) =>
    tarjetaPlantilla(x.plantilla, x.motivo, x.varianteId)).join("");
  conectarTarjetasPlantilla();
}
function conectarTarjetasPlantilla() {
  document.querySelectorAll("#dialogo-plantillas [data-plantilla]").forEach((boton) =>
    boton.addEventListener("click", () => crearDesdePlantilla(boton)));
  document.querySelectorAll("#dialogo-plantillas [data-plantilla-info]").forEach((boton) =>
    boton.addEventListener("click", () =>
      pintarDetallePlantilla(boton.dataset.plantillaInfo, boton.dataset.variante)));
}
function pintarDetallePlantilla(plantillaId, varianteId) {
  const plantilla = catalogoPlantillas.find((p) => p.id === plantillaId);
  if (!plantilla) return;
  const elegida = varianteId || plantilla.variante_preseleccionada;
  $("plantillas-recomendadas").innerHTML = "";
  $("plantillas-dialogo").innerHTML = "";
  $("pregunta-plantillas").hidden = true;
  $("ver-mas-plantillas").innerHTML = "";
  $("titulo-recomendadas").hidden = true;
  $("titulo-todas-plantillas").hidden = true;
  $("chips-sector-plantillas").hidden = true;
  const detalle = $("plantilla-detalle");
  detalle.hidden = false;
  detalle.innerHTML = '<div class="plantilla"><p class="sector-plantilla">' +
    escapar(plantilla.sector) + '</p><h3>' + escapar(plantilla.nombre) + "</h3>" +
    (plantilla.declaracion_base ? "<p>" + escapar(plantilla.declaracion_base) + "</p>" : "") +
    "<p>" + escapar(plantilla.descripcion || "") + "</p>" +
    "<p><strong>Necesitas:</strong> " + escapar(plantilla.necesitas || "") + "</p>" +
    "<p><strong>Obtienes:</strong> " + escapar(plantilla.obtienes || "") + "</p>" +
    "<p><strong>Pasos:</strong> " + escapar((plantilla.pasos || []).join(" → ")) + "</p>" +
    (plantilla.ejemplo_guiado ? "<p><strong>Ejemplo ficticio:</strong> entra " +
      escapar(plantilla.ejemplo_guiado.entrada) + "; sale " +
      escapar(plantilla.ejemplo_guiado.salida) + ".</p>" : "") +
    '<fieldset class="variantes-plantilla"><legend>Elige la variante</legend>' +
    (plantilla.variantes || []).map((variante) =>
      '<label class="variante-plantilla"><input type="radio" name="variante-plantilla" value="' +
      escapar(variante.id) + '"' + (variante.id === elegida ? " checked" : "") +
      '><span><strong>' + escapar(variante.nombre) + "</strong><br>" +
      escapar(variante.explicacion) + "</span></label>").join("") + "</fieldset>" +
    (plantilla.ajuste_columnas
      ? '<div class="campo"><label><input type="checkbox" id="ajuste-columnas-plantilla"> ' +
        "<strong>Elegir columnas finales</strong> (ajuste aparte, compatible con " +
        'cualquier variante)</label><label>Columnas que se quedan, separadas por comas' +
        '<input type="text" id="columnas-finales-plantilla" placeholder="entidad, importe"></label>' +
        '<p class="ayuda">Cambiar la variante o las columnas cambia las cuentas: ' +
        "al ejecutar verás entraron/usadas/ausentes reconciliadas y puedes deshacer " +
        "el paso en Trabajo.</p></div>" : "") +
    '<div class="fila-botones"><button type="button" class="boton" id="usar-detalle-plantilla">Usar esta plantilla</button>' +
    '<button type="button" class="boton secundario" id="volver-plantillas">Volver a la lista</button></div></div>';
  $("volver-plantillas").addEventListener("click", pintarAsistentePlantillas);
  $("usar-detalle-plantilla").addEventListener("click", (evento) => {
    const radio = detalle.querySelector('[name="variante-plantilla"]:checked');
    const ajuste = $("ajuste-columnas-plantilla");
    const columnas = ajuste && ajuste.checked
      ? $("columnas-finales-plantilla").value.split(",").map((x) => x.trim()).filter(Boolean)
      : null;
    const varianteElegida = radio ? radio.value : elegida;
    if ((plantilla.preguntas || []).length) {
      pintarPreguntasPlantilla(plantilla, varianteElegida, columnas);
    } else {
      crearProyectoDesdePlantilla(plantilla.id, evento.currentTarget,
        varianteElegida, columnas);
    }
  });
  detalle.scrollIntoView({ block: "start" });
}
let creandoDesdePlantilla = false;
async function crearProyectoDesdePlantilla(plantillaId, boton, varianteId, ajusteColumnas, conEjemplo, respuestas, desdePreguntas) {
  if (creandoDesdePlantilla) return;
  creandoDesdePlantilla = true;
  if (boton) boton.disabled = true;
  /* Sin preguntas, el modal se cierra al elegir, antes de crear:
     nunca queda superpuesto mientras se crea ni al cambiar de
     pestaña. Desde el asistente de preguntas NO se cierra hasta
     que el proyecto existe: si una respuesta no se puede aplicar,
     el diálogo y lo escrito se quedan para corregirlo. */
  let proyectoCreado = false;
  if (desdePreguntas) {
    mensaje("error-preguntas-plantilla", "", "exito");
  } else {
    focoRetornoDialogo = null;
    if ($("dialogo-plantillas").open) $("dialogo-plantillas").close();
    mensaje("mensaje-proyecto", "Creando el proyecto desde la plantilla…", "exito");
    $("mensaje-proyecto").focus();
  }
  try {
    const proyecto = await apiJson("/api/proyectos/desde-plantilla", "POST",
      { plantilla_id: plantillaId, variante_id: varianteId || "", ajuste_columnas: ajusteColumnas || null, con_ejemplo: !!conEjemplo, respuestas: respuestas || null });
    proyectoCreado = true;
    if (desdePreguntas && $("dialogo-plantillas").open) {
      focoRetornoDialogo = null;
      $("dialogo-plantillas").close();
    }
    estado.guiaPlantilla = {
      proyectoId: proyecto.id, pasos: proyecto.guia_plantilla || [],
    };
    await abrirProyecto(proyecto.id);
    pintarGuiaPlantilla();
    ensenarProyectoEnLista(proyecto.id);
    mensajeConIrA("mensaje-proyecto",
      "Proyecto «" + proyecto.nombre + "» creado desde la plantilla" +
      (conEjemplo ? " con datos ficticios de ejemplo" : "") + " y activo.",
      "llegada");
    $("mensaje-proyecto").focus();
    $("mensaje-proyecto").scrollIntoView({ block: "nearest" });
  } catch (error) {
    if (desdePreguntas && !proyectoCreado &&
        $("dialogo-plantillas").open && $("error-preguntas-plantilla")) {
      /* Error de las respuestas: diálogo abierto, campos intactos
         y error en llano junto a ellos, sin perder lo escrito. */
      mensaje("error-preguntas-plantilla",
        "No se ha podido crear con esas respuestas: " + error.message +
        " Corrige la respuesta y vuelve a intentarlo; " +
        "tus respuestas siguen aquí, tal como las escribiste.", "fallo");
      $("error-preguntas-plantilla").focus();
      $("error-preguntas-plantilla").scrollIntoView({ block: "nearest" });
    } else {
      if ($("dialogo-plantillas").open) {
        focoRetornoDialogo = null;
        $("dialogo-plantillas").close();
      }
      mensaje("mensaje-proyecto",
        "No se ha podido crear el proyecto desde la plantilla: " + error.message +
        " Puedes intentarlo otra vez desde los caminos o las plantillas.", "fallo");
      $("mensaje-proyecto").focus();
    }
  } finally {
    creandoDesdePlantilla = false;
    if (boton) boton.disabled = false;
  }
}
function crearDesdePlantilla(boton) {
  const plantilla = catalogoPlantillas.find((p) => p.id === boton.dataset.plantilla);
  if (plantilla && (plantilla.preguntas || []).length) {
    pintarPreguntasPlantilla(plantilla, boton.dataset.variante, null);
    return;
  }
  return crearProyectoDesdePlantilla(boton.dataset.plantilla, boton, boton.dataset.variante, null);
}
/* Asistente de preguntas simples de una contextualizada (máx. 5):
   cada respuesta se aplica al crear (archivo anotado en su hueco,
   columnas renombradas, número en su paso, periodo anotado, apartar
   o marcar). Saltarlas crea el proyecto igual, sin castigo. */
function pintarPreguntasPlantilla(plantilla, varianteId, ajusteColumnas) {
  $("plantillas-recomendadas").innerHTML = "";
  $("plantillas-dialogo").innerHTML = "";
  $("titulo-recomendadas").hidden = true;
  $("titulo-todas-plantillas").hidden = true;
  const detalle = $("plantilla-detalle");
  detalle.hidden = false;
  const campoPregunta = (pregunta) => {
    const id = "pregunta-plantilla-" + pregunta.id;
    let control;
    if (pregunta.tipo === "opcion") {
      control = '<select id="' + id + '" data-pregunta-plantilla="' +
        escapar(pregunta.id) + '"><option value="">Sin responder (saltar)</option>' +
        (pregunta.opciones || []).map((opcion) =>
          '<option value="' + escapar(opcion) + '">' + escapar(opcion) +
          "</option>").join("") + "</select>";
    } else if (pregunta.tipo === "numero") {
      control = '<input type="number" min="1" id="' + id +
        '" data-pregunta-plantilla="' + escapar(pregunta.id) +
        '" placeholder="Sin responder (saltar)">';
    } else {
      const ejemplo = pregunta.tipo === "archivo"
        ? "Ej.: mis-datos.xlsx"
        : pregunta.texto.includes("separadas por comas")
          ? "Ej.: enero, febrero, marzo"
          : "Nombre de la columna, tal cual viene en tu archivo";
      control = '<input type="text" id="' + id +
        '" data-pregunta-plantilla="' + escapar(pregunta.id) +
        '" placeholder="' + escapar(ejemplo) + '">';
    }
    return '<div class="campo"><label for="' + id + '">' +
      escapar(pregunta.texto) + "</label>" + control + "</div>";
  };
  detalle.innerHTML = '<div class="plantilla"><p class="sector-plantilla">' +
    escapar(plantilla.sector) + '</p><h3>' + escapar(plantilla.nombre) + "</h3>" +
    (plantilla.declaracion_base ? "<p>" + escapar(plantilla.declaracion_base) + "</p>" : "") +
    '<p class="suave">Unas preguntas simples para dejarla con tus nombres, ' +
    "en segundos. Puedes saltarlas todas: el proyecto se crea igual y " +
    "todo se puede cambiar después en el lienzo.</p>" +
    (plantilla.preguntas || []).map(campoPregunta).join("") +
    '<div class="mensaje" id="error-preguntas-plantilla" role="alert" tabindex="-1"></div>' +
    '<div class="fila-botones">' +
    '<button type="button" class="boton" id="crear-con-respuestas-plantilla">Crear proyecto con estas respuestas</button>' +
    '<button type="button" class="boton secundario" id="saltar-preguntas-plantilla">Saltar preguntas y crear igual</button>' +
    '<button type="button" class="boton secundario" id="volver-plantillas-preguntas">Volver a la lista</button>' +
    "</div></div>";
  $("volver-plantillas-preguntas").addEventListener("click", () => {
    if (!creandoDesdePlantilla) pintarAsistentePlantillas();
  });
  $("saltar-preguntas-plantilla").addEventListener("click", (evento) =>
    crearProyectoDesdePlantilla(plantilla.id, evento.currentTarget,
      varianteId, ajusteColumnas, false, null, true));
  $("crear-con-respuestas-plantilla").addEventListener("click", (evento) => {
    const respuestas = {};
    detalle.querySelectorAll("[data-pregunta-plantilla]").forEach((control) => {
      const valor = control.value.trim();
      if (!valor) return;
      respuestas[control.dataset.preguntaPlantilla] =
        control.type === "number" ? Number(valor) : valor;
    });
    crearProyectoDesdePlantilla(plantilla.id, evento.currentTarget,
      varianteId, ajusteColumnas, false, respuestas, true);
  });
  detalle.scrollIntoView({ block: "start" });
  const primero = detalle.querySelector("[data-pregunta-plantilla]");
  if (primero) primero.focus();
}
let plantillasDialogoToken = 0;
$("boton-plantillas").addEventListener("click", async (evento) => {
  const token = ++plantillasDialogoToken;
  mensaje("mensaje-plantillas", "", "exito");
  $("plantillas-recomendadas").innerHTML =
    '<p class="suave">Cargando las plantillas…</p>';
  $("plantillas-dialogo").innerHTML = "";
  $("buscar-plantilla").value = "";
  $("ritmo-plantilla").value = "";
  $("sector-plantilla").value = "General";
  abrirDialogoProyecto("dialogo-plantillas", evento.currentTarget);
  $("buscar-plantilla").focus();
  try {
    catalogoPlantillas = await api("/api/plantillas");
    if (token !== plantillasDialogoToken || !$("dialogo-plantillas").open) return;
    /* Categorías ya fusionadas desde el backend, en orden:
       General primero, cada sector con su cuenta despues y
       «Ver todas» (las 64 de siempre) al final. */
    const cuentaCategoria = (categoria) => categoria === ""
      ? catalogoPlantillas.filter((p) =>
          p.tipo_catalogo !== "sector_contextualizada").length
      : catalogoPlantillas.filter((p) =>
          (p.categorias || [p.sector]).includes(categoria)).length;
    const sectores = [...new Set(catalogoPlantillas.flatMap((p) =>
      p.categorias || [p.sector]))]
      .filter((x) => x !== "General").sort((a, b) => a.localeCompare(b, "es"));
    const ritmos = [...new Set(catalogoPlantillas.map((p) => p.ritmo))];
    $("sector-plantilla").innerHTML =
      '<option value="General">General</option>' +
      sectores.map((x) => '<option value="' + escapar(x) + '">' +
        escapar(x) + "</option>").join("") +
      '<option value="">Ver todas</option>';
    $("menu-categorias-plantillas").innerHTML =
      "<h3>Tipo de negocio</h3>" +
      '<button type="button" data-categoria-plantilla="General" ' +
      'class="categoria-general">⭐ General (' + cuentaCategoria("General") +
      ")</button>" +
      sectores.map((x) => '<button type="button" data-categoria-plantilla="' +
        escapar(x) + '">' + escapar(x) + " (" + cuentaCategoria(x) +
        ")</button>").join("") +
      '<button type="button" data-categoria-plantilla="">Ver todas (' +
      cuentaCategoria("") + ")</button>";
    /* Banda 2 por sector bajo las generales, con sus chips. */
    $("chips-sector-plantillas").innerHTML =
      sectores.map((x) => '<button type="button" ' +
        'data-chip-sector-plantilla="' + escapar(x) + '">' +
        escapar(x) + " (" + cuentaCategoria(x) + ")</button>").join("") +
      '<button type="button" data-chip-sector-plantilla="">Ver todas (' +
      cuentaCategoria("") + ")</button>";
    $("chips-sector-plantillas")
      .querySelectorAll("[data-chip-sector-plantilla]").forEach((boton) =>
        boton.addEventListener("click", () => {
          $("sector-plantilla").value = boton.dataset.chipSectorPlantilla;
          marcarCategoriaPlantillas(boton.dataset.chipSectorPlantilla);
          pintarAsistentePlantillas();
        }));
    $("sector-plantilla").value = "General";
    marcarCategoriaPlantillas("General");
    $("menu-categorias-plantillas")
      .querySelectorAll("[data-categoria-plantilla]").forEach((boton) =>
        boton.addEventListener("click", () => {
          $("sector-plantilla").value = boton.dataset.categoriaPlantilla;
          marcarCategoriaPlantillas(boton.dataset.categoriaPlantilla);
          pintarAsistentePlantillas();
        }));
    $("ritmo-plantilla").innerHTML = '<option value="">Da igual</option>' +
      ritmos.map((x) => '<option value="' + escapar(x) + '">' +
        escapar(x) + "</option>").join("");
    pintarAsistentePlantillas();
    /* Foco inicial visible en la primera plantilla
       (si la persona aun no ha empezado a buscar).*/
    if (window.innerWidth > 760 &&
        document.activeElement === $("buscar-plantilla") &&
        !$("buscar-plantilla").value) {
      const primera = $("plantillas-recomendadas")
        .querySelector("[data-plantilla]");
      if (primera) primera.focus({ preventScroll: true });
    }
  } catch (error) {
    if (token !== plantillasDialogoToken || !$("dialogo-plantillas").open) return;
    $("plantillas-recomendadas").innerHTML = "";
    mensaje("mensaje-plantillas",
      "No se han podido cargar las plantillas: " + error.message, "fallo");
  }
});
for (const id of ["buscar-plantilla", "sector-plantilla", "ritmo-plantilla"]) {
  $(id).addEventListener("input", pintarAsistentePlantillas);
  $(id).addEventListener("change", pintarAsistentePlantillas);
}
/* Cerrar plantillas: el botón Cerrar de la cabecera y Escape
   (Escape cierra la capa superior igual
   que Cancelar/Cerrar en todo el inventario) cierran directo,
   sin aviso. El clic fuera puede ser un descuido: pide
   confirmación, con opción de no volver a mostrar el aviso
   (preferencia guardada en este equipo). Al cerrar, la persona
   se queda en Proyectos y el foco vuelve al botón que abrió el
   cuadro. */
let retornoCierrePlantillas = null;
let cierrePlantillasConfirmado = false;
function intentarCerrarPlantillas() {
  let sinAviso = false;
  try {
    sinAviso = localStorage.getItem(
      "etlmaster-aviso-cierre-plantillas") === "no-mostrar";
  } catch (error) { /* Sin almacenamiento, se avisa siempre. */ }
  if (sinAviso) { $("dialogo-plantillas").close(); return; }
  retornoCierrePlantillas = {
    /* El clic en el margen enfoca el propio dialogo: la
       vuelta es a la primera plantilla, no al cuadro. */
    elemento: document.activeElement &&
        document.activeElement !== $("dialogo-plantillas") &&
        $("dialogo-plantillas").contains(document.activeElement)
      ? document.activeElement
      : $("plantillas-recomendadas").querySelector("[data-plantilla]"),
    desplazamiento: $("dialogo-plantillas").scrollTop,
  };
  cierrePlantillasConfirmado = false;
  $("plantillas-no-volver-avisar").checked = false;
  $("dialogo-confirmar-cierre-plantillas").showModal();
  $("plantillas-cancelar-cierre").focus();
}
$("plantillas-cerrar").addEventListener("click", () =>
  $("dialogo-plantillas").close());
$("dialogo-plantillas").addEventListener("click", (evento) => {
  if (clicFueraDeDialogo($("dialogo-plantillas"), evento))
    intentarCerrarPlantillas();
});
$("dialogo-plantillas").addEventListener("cancel", (evento) => {
  /* Escape cierra directo, igual que el botón Cerrar; la
     confirmación anti-descuido queda para el clic fuera. */
  evento.preventDefault();
  $("dialogo-plantillas").close();
});
$("plantillas-confirmar-cierre").addEventListener("click", () => {
  if ($("plantillas-no-volver-avisar").checked) {
    try {
      localStorage.setItem("etlmaster-aviso-cierre-plantillas", "no-mostrar");
    } catch (error) { /* Sin guardar: el aviso volverá la próxima vez. */ }
  }
  cierrePlantillasConfirmado = true;
  $("dialogo-confirmar-cierre-plantillas").close();
  $("dialogo-plantillas").close();
});
$("plantillas-cancelar-cierre").addEventListener("click", () =>
  $("dialogo-confirmar-cierre-plantillas").close());
$("dialogo-confirmar-cierre-plantillas").addEventListener("click", (evento) => {
  /* Clic fuera del aviso = seguir aquí: solo se cierra el aviso. */
  if (clicFueraDeDialogo($("dialogo-confirmar-cierre-plantillas"), evento))
    $("dialogo-confirmar-cierre-plantillas").close();
});
$("dialogo-confirmar-cierre-plantillas").addEventListener("close", () => {
  const retorno = retornoCierrePlantillas;
  retornoCierrePlantillas = null;
  if (cierrePlantillasConfirmado || !$("dialogo-plantillas").open) return;
  /* Cancelar el aviso (botón, clic fuera o Escape): se sigue en el
     cuadro de plantillas donde estaba, desplazamiento incluido. */
  $("dialogo-plantillas").scrollTop = retorno ? retorno.desplazamiento : 0;
  const elemento = retorno && retorno.elemento;
  if (elemento && elemento.isConnected &&
      $("dialogo-plantillas").contains(elemento))
    elemento.focus({ preventScroll: true });
  else $("buscar-plantilla").focus({ preventScroll: true });
  $("dialogo-plantillas").scrollTop = retorno ? retorno.desplazamiento : 0;
});

/* Importar: revisar primero (no crea nada), importar solo al confirmar. */
let archivoImportando = null;
$("boton-importar").addEventListener("click", () => $("archivo-importar").click());
$("archivo-importar").addEventListener("change", async (evento) => {
  const archivo = evento.target.files && evento.target.files[0];
  evento.target.value = ""; /* Permite volver a elegir el mismo archivo. */
  if (!archivo) return;
  if (!/\.etlmaster$/i.test(archivo.name)) {
    mensaje("mensaje-proyecto", "Ese archivo no parece un proyecto de " +
      "ETLMaster: elige un archivo .etlmaster exportado desde Proyectos.", "fallo");
    return;
  }
  const boton = $("boton-importar");
  boton.disabled = true;
  try {
    const datos = new FormData();
    datos.append("archivo", archivo);
    const revision = await api("/api/proyectos/importar/revisar",
      { method: "POST", body: datos });
    archivoImportando = archivo;
    pintarRevisionImportar(revision);
    mensaje("mensaje-importar", "", "exito");
    abrirDialogoProyecto("dialogo-importar", boton);
    $("importar-confirmar").focus();
  } catch (error) {
    archivoImportando = null;
    mensaje("mensaje-proyecto",
      "No se ha podido revisar el archivo: " + error.message, "fallo");
  } finally { boton.disabled = false; }
});
function pintarRevisionImportar(revision) {
  const fuentes = (revision.fuentes || []).map((nombre) =>
    '<span class="chip">' + escapar(nombre) + "</span>").join("");
  let html = "<p><strong>" + escapar(revision.nombre) + "</strong></p>";
  if (revision.descripcion)
    html += '<p class="suave">' + escapar(revision.descripcion) + "</p>";
  html += '<ul class="resumen-revision">' +
    "<li>" + pluralNumero(revision.num_fuentes || 0, "fuente", "fuentes") +
      (fuentes ? ": " + fuentes : "") + "</li>" +
    "<li>" + pluralNumero(revision.num_pasos || 0, "paso", "pasos") +
      " en el lienzo</li>" +
    "<li>" + pluralNumero(revision.num_salidas || 0, "salida", "salidas") + "</li>" +
    "<li>" + pluralNumero(revision.num_informes || 0, "informe", "informes") + "</li>" +
    "<li>" + (revision.con_datos
      ? "Lleva los datos cargados: " +
        pluralNumero(revision.filas_vigentes ?? revision.total_filas ?? 0,
          "fila vigente", "filas vigentes") +
        (revision.filas_historicas
          ? " y " + pluralNumero(revision.filas_historicas, "fila", "filas") +
            " de cargas anteriores en el historial."
          : ".")
      : "No lleva filas: solo los pasos. Cada fuente se recargará cuando toque.") +
    "</li></ul>";
  const avisos = (revision.avisos || []).filter(Boolean);
  if (avisos.length) {
    html += '<div class="aviso-caja"><strong>Avisos:</strong><ul class="resumen-revision">' +
      avisos.map((aviso) => "<li>" + escapar(aviso) + "</li>").join("") +
      "</ul></div>";
  }
  $("revision-importar").innerHTML = html;
}
$("importar-cancelar").addEventListener("click", () => {
  archivoImportando = null;
  $("dialogo-importar").close();
});
$("dialogo-importar").addEventListener("close", () => { archivoImportando = null; });
$("importar-confirmar").addEventListener("click", async (evento) => {
  if (!archivoImportando) return;
  evento.currentTarget.disabled = true;
  try {
    const datos = new FormData();
    datos.append("archivo", archivoImportando);
    const proyecto = await api("/api/proyectos/importar",
      { method: "POST", body: datos });
    focoRetornoDialogo = null; /* El foco va al mensaje junto a la lista. */
    $("dialogo-importar").close();
    $("buscar-proyecto").value = ""; /* Que la tarjeta nueva se vea. */
    await cargarProyectos();
    ensenarProyectoEnLista(proyecto.id);
    mensajeConAccion("mensaje-lista-proyectos",
      "Proyecto importado correctamente: «" + proyecto.nombre +
      "»; su tarjeta está en la lista.",
      "exito", "Abrir aquí", async () => {
        await abrirProyecto(proyecto.id);
        ensenarProyectoEnLista(proyecto.id);
        mensajeConIrA("mensaje-lista-proyectos",
          "Proyecto «" + proyecto.nombre + "» activo.",
          "llegada");
        $("mensaje-lista-proyectos").focus();
      });
    desplazarA($("mensaje-lista-proyectos"));
    $("mensaje-lista-proyectos").focus();
  } catch (error) {
    mensaje("mensaje-importar",
      "No se ha podido importar: " + error.message, "fallo");
  } finally { evento.currentTarget.disabled = false; }
});

/* Exportar: descarga .etlmaster, solo pasos por defecto. */
document.querySelectorAll('input[name="exportar-modo"]').forEach((radio) =>
  radio.addEventListener("change", () => {
    $("exportar-aviso-datos").hidden =
      !document.querySelector('input[name="exportar-modo"][value="con-datos"]').checked;
  }));
$("exportar-proyecto-cancelar").addEventListener("click", () =>
  cancelarDialogoCapa($("dialogo-exportar-proyecto")));
$("formulario-exportar-proyecto").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  if (!proyectoEnMenu) return;
  const conDatos = document.querySelector(
    'input[name="exportar-modo"][value="con-datos"]').checked;
  const boton = $("exportar-descargar");
  boton.disabled = true;
  try {
    const respuesta = await fetch("/api/proyectos/" +
      encodeURIComponent(proyectoEnMenu.id) +
      "/exportar?con_datos=" + (conDatos ? "true" : "false"));
    if (!respuesta.ok) {
      const datos = await respuesta.json().catch(() => null);
      const texto = datos && (datos.detalle || datos.detail);
      throw new Error(texto && typeof texto === "string" ? texto
        : "Algo ha fallado y no se ha descargado nada. Inténtalo de nuevo.");
    }
    const cabecera = respuesta.headers.get("Content-Disposition") || "";
    const coincidencia = cabecera.match(/filename\*=UTF-8''([^;]+)/i) ||
      cabecera.match(/filename="([^"]+)"/);
    const nombre = coincidencia ? decodeURIComponent(coincidencia[1])
      : proyectoEnMenu.nombre.replace(/[\\/:*?"<>|]+/g, "-") + ".etlmaster";
    const enlace = document.createElement("a");
    enlace.href = URL.createObjectURL(await respuesta.blob());
    enlace.download = nombre;
    document.body.appendChild(enlace);
    enlace.click();
    enlace.remove();
    setTimeout(() => URL.revokeObjectURL(enlace.href), 1000);
    $("dialogo-exportar-proyecto").close();
    mensaje("mensaje-proyecto", "Proyecto exportado: «" + nombre + "».", "exito");
  } catch (error) {
    mensaje("mensaje-exportar-proyecto",
      "No se ha podido exportar: " + error.message, "fallo");
  } finally { boton.disabled = false; }
});

/* Historial: ejecuciones, cargas y actividad en una línea de tiempo. */
let historialToken = 0;
async function abrirHistorial(p, botonMenu) {
  const token = ++historialToken;
  $("dialogo-historial-titulo").textContent = "Historial de «" + p.nombre + "»";
  $("contenido-historial").innerHTML =
    '<p class="suave">Cargando el historial…</p>';
  mensaje("mensaje-historial", "", "exito");
  abrirDialogoProyecto("dialogo-historial", botonMenu);
  $("historial-cerrar").focus();
  try {
    const historial = await api("/api/proyectos/" +
      encodeURIComponent(p.id) + "/historial");
    if (token !== historialToken || !$("dialogo-historial").open) return;
    pintarHistorial(historial);
  } catch (error) {
    if (token !== historialToken || !$("dialogo-historial").open) return;
    $("contenido-historial").innerHTML = "";
    mensaje("mensaje-historial",
      "No se ha podido cargar el historial: " + error.message, "fallo");
  }
}
$("historial-cerrar").addEventListener("click", () =>
  $("dialogo-historial").close());
function pintarHistorial(historial) {
  const entradas = [];
  for (const ejecucion of historial.ejecuciones || [])
    entradas.push({ tipo: "ejecucion", fecha: ejecucion.fecha, datos: ejecucion });
  for (const carga of historial.cargas || [])
    entradas.push({ tipo: "carga", fecha: carga.fecha, datos: carga });
  for (const actividad of historial.actividad || [])
    entradas.push({ tipo: "actividad", fecha: actividad.fecha, datos: actividad });
  if (!entradas.length) {
    $("contenido-historial").innerHTML = "<p>Todavía no hay historial: " +
      "ejecuta la transformación o carga datos y quedará registrado aquí.</p>";
    return;
  }
  const instante = (fecha) => {
    const valor = new Date(fecha).getTime();
    return isNaN(valor) ? -Infinity : valor;
  };
  entradas.sort((a, b) => instante(b.fecha) - instante(a.fecha));
  $("contenido-historial").innerHTML =
    '<p class="suave">Lo más reciente primero.</p><ol class="lista-historial">' +
    entradas.map((entrada) => {
      const d = entrada.datos;
      let distintivo = "Actividad";
      let titulo = "";
      let detalle = "";
      if (entrada.tipo === "ejecucion") {
        distintivo = "Ejecución";
        titulo = d.etiqueta || d.estado || "Ejecución";
        const partes = [];
        if (d.estado && d.etiqueta && d.estado !== d.etiqueta) {
          const estadoTexto = String(d.estado).replace(/_/g, " ");
          partes.push(estadoTexto.charAt(0).toUpperCase() + estadoTexto.slice(1));
        }
        if (d.alcance) partes.push(alcanceLegible(d.alcance));
        if (d.filas_salida !== null && d.filas_salida !== undefined)
          partes.push(pluralNumero(d.filas_salida, "fila de salida",
            "filas de salida"));
        if (d.duracion_ms !== null && d.duracion_ms !== undefined &&
            duracionLegible(d.duracion_ms))
          partes.push("tardó " + duracionLegible(d.duracion_ms));
        /* La ejecución va una sola vez y firmada; lo
           anterior a se enseña «sin registrar quién». */
        if (d.quien) partes.push("Quién: " + d.quien);
        detalle = partes.join(" · ");
        if (d.resumen) detalle = d.resumen + (detalle ? " " + detalle + "." : "");
      } else if (entrada.tipo === "carga") {
        distintivo = "Carga de datos";
        titulo = d.fuente ? "Datos cargados de «" + d.fuente + "»"
          : "Datos cargados";
        const partes = [];
        if (d.num_filas !== null && d.num_filas !== undefined)
          partes.push(pluralNumero(d.num_filas, "fila", "filas") + " tal cual");
        if (d.aviso_total)
          partes.push(pluralNumero(d.aviso_total, "aviso", "avisos"));
        else if (d.aviso_total === 0) partes.push("sin avisos");
        /* La carga va una sola vez y firmada; lo anterior
           a se enseña «sin registrar quién». */
        if (d.quien) partes.push("Quién: " + d.quien);
        detalle = partes.join(" · ");
      } else {
        titulo = d.texto || "Actividad";
        /* La actividad va firmada; lo anterior a se
           enseña «sin registrar quién», sin inventar firma. */
        if (d.quien) detalle = "Quién: " + d.quien + ".";
      }
      return '<li class="historial-' + escapar(entrada.tipo) + '">' +
        '<div class="historial-cabecera"><span class="distintivo">' +
        escapar(distintivo) + "</span><strong>" + escapar(titulo) + "</strong>" +
        (entrada.fecha
          ? '<span class="historial-fecha">' +
            escapar(fechaLegible(entrada.fecha)) + "</span>" : "") +
        "</div>" +
        (detalle ? '<p class="historial-detalle">' + escapar(detalle) + "</p>" : "") +
        "</li>";
    }).join("") + "</ol>";
}
$("selector-proyecto").addEventListener("change", async (evento) => {
  if (!evento.target.value) return;
  await abrirProyecto(evento.target.value);
  anunciar("Proyecto «" + (estado.proyecto ? estado.proyecto.nombre : "") +
    "» activo.");
});
$("formulario-proyecto").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const nombre = $("nombre-proyecto").value.trim() || "Proyecto nuevo";
  const desbloquear = bloquearDobleEnvio(evento.target);
  if (!desbloquear) return;
  try {
    const proyecto = await apiJson("/api/proyectos", "POST", {
      nombre, descripcion: $("descripcion-proyecto").value.trim(),
    });
    $("nombre-proyecto").value = "";
    $("descripcion-proyecto").value = "";
    await abrirProyecto(proyecto.id);
    ensenarProyectoEnLista(proyecto.id);
    mensajeConIrA("mensaje-proyecto",
      "Proyecto «" + proyecto.nombre + "» creado y activo.", "llegada");
  } catch (error) { mensaje("mensaje-proyecto", error.message, "fallo"); }
  finally { desbloquear(); }
});
/* Al cambiar de proyecto, nada del anterior queda a la vista en el
   nuevo: ni mensajes («Conectando desde…» y demás avisos de cada
   etapa), ni anuncios para el lector, ni la selección de Trabajo, la
   Lista o el banco R, ni las búsquedas escritas en Trabajo o en el
   banco. Cada proyecto se abre limpio, también al volver a uno ya
   visitado. Lo que no es del proyecto activo no se toca: la búsqueda
   de la lista de proyectos, la de Ayuda y la vista elegida se quedan.
   Quien abre o suelta el proyecto pone su mensaje después de esta
   limpieza, así que el aviso del proyecto nuevo nunca se pierde. */
function limpiarResiduosProyectoAnterior() {
  limpiarMensajes();
  colaAnuncios.length = 0;
  clearTimeout(temporizadorAnuncios);
  temporizadorAnuncios = null;
  ultimoAnuncio = { texto: "", cuando: 0 };
  for (const idAnuncio of ["anuncio", "anuncio-pasos",
      "anuncio-lista-pasos", "anuncio-lista-banco", "anuncio-r",
      "anuncio-fuente-tarde"]) {
    const zonaAnuncio = $(idAnuncio);
    if (zonaAnuncio) zonaAnuncio.textContent = "";
  }
  /* Trabajo: selección del lienzo y de la Lista, conexión a medias y
     caja abierta son del proyecto que se deja. */
  estado.nodosSeleccionados = [];
  estado.ultimoNodoUsadoId = null;
  estado.conexionSeleccionada = null;
  estado.conexionTeclado = null;
  estado.cajaAbierta = null;
  listaDetalleId = null;
  listaPregunta = null;
  listaPreguntaOculta = null;
  listaDetalleVisibleId = null;
  listaAvisoCiclo = null;
  /* Trabajo: la búsqueda escrita y su panel de resultados también. */
  const buscadorPasos = $("buscador-acciones");
  if (buscadorPasos) buscadorPasos.value = "";
  const buscadorPasosMovil = $("buscador-acciones-movil");
  if (buscadorPasosMovil) buscadorPasosMovil.value = "";
  if (estado.anadirMovil) estado.anadirMovil.texto = "";
  const panelPasos = $("panel-pasos");
  if (panelPasos && (!panelPasos.hidden ||
      (estado.panelPasos && estado.panelPasos.buscando)))
    cerrarPanelPasos(null);
  /* Salida y banco R: salida activa, pieza seleccionada o conectando,
     búsqueda y familia de preguntas son del proyecto que se deja. Las
     preguntas se repintan sin filtrar al entrar en Salida, porque el
     buscador ya va vacío. */
  estado.salidaElegida = null;
  estado.bancoSeleccionada = null;
  estado.bancoCableSeleccionado = null;
  estado.bancoConectandoDesde = null;
  estado.bancoConectandoLista = null;
  estado.bancoPiezaPendiente = null;
  estado.bancoFamiliaPaleta = "";
  if (estado.bancoEsperaOculta) estado.bancoEsperaOculta.clear();
  const buscadorBanco = $("banco-buscador-piezas");
  if (buscadorBanco) buscadorBanco.value = "";
  const resultadosPreguntas = $("banco-resultados-preguntas");
  if (resultadosPreguntas) resultadosPreguntas.hidden = true;
  recogerPaletaBanco(true);
  limpiarPanelBanco();
  /* Panel de datos: su consulta ya se reinicia al abrir el proyecto;
     el campo de búsqueda se vacía también, tenga o no el foco. */
  const buscadorPanel = $("panel-datos-buscar");
  if (buscadorPanel) buscadorPanel.value = "";
}
async function abrirProyecto(id) {
  const p = proyectosCache.find((x) => x.id === id);
  if (p && p.archivado) {
    await apiJson("/api/proyectos/" + encodeURIComponent(id) + "/archivar", "POST",
      { archivado: false });
    await cargarProyectos();
  }
  cerrarAvisoNoEncajan();
  if (id !== estado.proyectoId) {
    limpiarEstadoEditorNodo();
    limpiarResiduosProyectoAnterior();
  }
  estado.proyectoId = id; estado.guardadoEn = null;
  estado.dashboard = null;
  estado.programacionesResumen = null;
  if (window.PanelDashboard) PanelDashboard.limpiarParaProyecto(id);
  /* Abrir un proyecto grande dice que trabaja en el momento, sin
     dejar la pantalla anterior como si fuera la suya. */
  if (estado.etapa === "informes") mostrarTrabajandoDashboard();
  if (estado.guiaPlantilla && estado.guiaPlantilla.proyectoId !== id)
    estado.guiaPlantilla = null;
  reiniciarEjecucion(); pintarEjecucion();
  reiniciarPanelDatos();
  localStorage.setItem("etlmaster-proyecto", id);
  $("selector-proyecto").value = id;
  await refrescarProyecto();
  /* Activar un proyecto no cambia de pestaña: se refresca la etapa
     en la que ya está la persona. Ir a otra es siempre su elección. */
  await refrescarEtapaActual();
  /* La calidad de Proyectos es del proyecto activo: al cambiar
     de proyecto se recarga, o seguía diciendo el anterior. */
  if (estado.etapa === "proyectos" && window.PanelDashboard)
    window.PanelDashboard.cargarCalidad();
}
function actualizarTituloDocumento() {
  document.title = NOMBRES_ETAPA[estado.etapa] +
    (estado.proyecto ? " · " + estado.proyecto.nombre : "") + " · ETLMaster";
}
async function refrescarProyecto() {
  const proyectoId = estado.proyectoId;
  if (!proyectoId) {
    estado.proyecto = null; pintarFranja(); actualizarTituloDocumento();
    return;
  }
  const proyecto = await api("/api/proyectos/" + encodeURIComponent(proyectoId));
  if (proyectoId !== estado.proyectoId) return;
  estado.proyecto = proyecto;
  pintarFranja();
  pintarGuiaPlantilla();
  /* Cambiar de proyecto sin cambiar de etapa también renombra la
     pestaña: no queda el nombre del proyecto anterior. */
  actualizarTituloDocumento();
}

/* ---------- 2 · Llegada ---------- */
/* Confianza en el momento de la duda: antes de que cualquier petición
   salga de este equipo (Sheets, API/web, servidor de BD que no es este
   equipo) se pide permiso explícito diciendo hacia dónde va. Sin
   permiso no se envía nada. El permiso vale para ese destino en esta
   sesión; cambiar de destino vuelve a preguntar. */
const permisosSalida = {};
async function pedirPermisoSalida(clave, destino, mensajeId) {
  if (permisosSalida[clave] === destino) return true;
  const ok = await confirmarCapa({ titulo: "Esto va a salir de tu equipo",
    texto: "Va hacia " + destino + ". Tus datos cargados no viajan " +
      "con la petición; solo se pide lo que has escrito aquí. " +
      "¿Seguimos?",
    aceptar: "Seguir", peligro: false });
  if (!ok) {
    mensaje(mensajeId, "Sin permiso no se ha enviado nada. " +
      "Cuando quieras, vuelve a pulsar el botón.", "aviso-msg");
    return false;
  }
  permisosSalida[clave] = destino;
  return true;
}
function esEsteEquipo(servidor) {
  return ["localhost", "127.0.0.1", "::1", "[::1]"].includes(
    String(servidor || "").trim().toLowerCase());
}
/* Error junto al campo y en llano, nunca solo color: mensaje en la caja
   del formulario, campo marcado y foco en él para corregirlo. */
function errorEnCampo(mensajeId, campoId, texto) {
  mensaje(mensajeId, texto, "fallo");
  const campo = $(campoId);
  if (campo) {
    campo.setAttribute("aria-invalid", "true");
    campo.focus();
    campo.addEventListener("input",
      () => campo.removeAttribute("aria-invalid"), { once: true });
  }
}
async function cargarLlegada() {
  try {
    await refrescarProyecto();
    pintarFuentes();
    validarSeleccionPanel();
    pintarPanelDatos();
  } catch (error) { mensaje("mensaje-subida", error.message, "fallo"); }
}
const ORIGENES_FUENTE = {
  archivo: "Archivo", base_datos: "Base de datos", api: "API web",
  url: "Dirección web", sheets: "Google Sheets", foto: "Copia fija de hoy",
};
