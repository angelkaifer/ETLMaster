"use strict";
function filasFiltroArriba(filas, columnas) {
  /* Filtro de arriba sobre lo ya calculado: solo filtra la
     pieza cuya tabla trae la columna; la que no la trae se
     queda igual, sin avisos de más. Si ningún valor elegido
     viene ya en este resultado, se enseña todo lo suyo. */
  const nombres = new Set((columnas || []).map((c) => c.nombre));
  let resultado = filas || [];
  for (const filtro of definicion().filtros || []) {
    const receta = (filtro.opciones && filtro.opciones.arranque) || {};
    if (receta.rol !== "filtro_categoria" || receta.salida_id) continue;
    const columna = receta.columna;
    const seleccion = filtro.datos && filtro.datos.seleccion;
    if (!columna || !nombres.has(columna) ||
        !Array.isArray(seleccion) || !seleccion.length) continue;
    const elegidos = new Set(seleccion.map(String));
    const presentes = new Set(resultado
      .map((fila) => fila[columna])
      .filter((valor) => valor !== null && valor !== undefined &&
        valor !== "")
      .map(String));
    if (![...elegidos].some((valor) => presentes.has(valor))) continue;
    resultado = resultado.filter((fila) =>
      elegidos.has(String(fila[columna])));
  }
  return resultado;
}
function afectadasFiltro(filtro) {
  /* Toda pieza de arranque presente sigue el filtro, también
     propuestas aceptadas y catálogo creadas después de componer:
     la lista guardada al nacer no las conocía. */
  if (!filtro) {
    return [...new Set([...afectadasArranque(null),
      ...piezas().filter((pieza) => pieza.opciones &&
        (pieza.opciones.enviado || pieza.opciones.vista))
        .map((pieza) => pieza.id)])];
  }
  return piezas().filter((pieza) => {
    /* La enviada del banco sigue el filtro de arriba en su
       visualización, sin recalcular: se repinta en el sitio
       y la que no trae la columna se queda igual. */
    if (pieza.opciones &&
        (pieza.opciones.enviado || pieza.opciones.vista)) return true;
    const receta = (pieza.opciones && pieza.opciones.arranque) || {};
    if (!receta.rol) return false;
    /* Todas miran el mismo subconjunto y la
       tendencia se recalcula al cambiar periodo para que su
       procedencia y resumen no queden con el estado viejo
aunque su línea enseñe todo el rango. */
    return true;
  }).map((pieza) => pieza.id);
}
function repintarPieza(pieza) {
  /* Solo esta tarjeta se sustituye: el resto del lienzo ni se
     toca ni parpadea. */
  const vieja = document.querySelector(
    '[data-pieza="' + CSS.escape(pieza.id) + '"]');
  if (!vieja) return;
  const focoCapturado = capturarFoco(vieja);
  const plantilla = document.createElement("template");
  plantilla.innerHTML = htmlPieza(pieza).trim();
  const nueva = plantilla.content.firstElementChild;
  /* La tarjeta emparejada en móvil conserva su clase al
     repintarse tras recalcular: sin ella volvía la cabecera
     entera a media anchura y la pieza crecía sin fin. */
  if (vieja.classList.contains("pieza-cifra-movil-par")) {
    nueva.classList.add("pieza-cifra-movil-par");
  }
  vieja.replaceWith(nueva);
  nueva.addEventListener("click", () => {
    PD.seleccionada = pieza.id;
    document.querySelectorAll("[data-pieza]").forEach((otra) =>
      otra.classList.toggle("seleccionada", otra === nueva));
    pintarInspector();
  });
  enlazarPiezas(nueva);
  /* El arrastre se engancha al asa que existía al nacer la
     rejilla: al sustituir la
     tarjeta, la asa nueva no estaba en dragEls y la pieza
     recién añadida/recalculada no se dejaba arrastrar
     (seleccionaba texto). Se re-engancha la asa nueva
     conservando los callbacks del gesto. */
  if (PD.editando && !pieza.bloqueada) {
    const item = nueva.closest(".grid-stack-item");
    const arrastre = item && item.ddElement &&
      item.ddElement.ddDraggable;
    const asaNueva = nueva.querySelector("[data-asa-pieza]");
    if (arrastre && asaNueva &&
        !arrastre.dragEls.includes(asaNueva)) {
      arrastre.disable(true);
      arrastre.dragEls = [asaNueva];
      arrastre.enable();
    }
  }
  restaurarFoco(nueva, focoCapturado);
  const estadoDetalle = PD.detalleEstado.get(pieza.id);
  if (pieza.tipo === "tabla" && estadoDetalle &&
      (estadoDetalle.buscado || estadoDetalle.orden)) {
    refrescarDetalle(pieza);
  }
  pintarGraficos([pieza.id]);
  requestAnimationFrame(ajustarTotalesVisibles);
  /* La cifra recién llegada puede no caber en el alto
     guardado: la pieza crece en la vista, sin scroll. Se
     espera a que el repintado asiente (celda y vecinas):
     crecer en plena transición sumaba filas sin fin. */
  clearTimeout(PD.bandaExpandirTimer);
  PD.bandaExpandirTimer = setTimeout(
    () => expandirEnviadoMovil($("dashboard-lienzo")), 900);
}
async function recalcularAfectadas(ids, motivo, opciones) {
  /* Cada interacción responde en el momento o dice que está
     trabajando: las afectadas se marcan «Actualizando…» con
     aria-busy hasta que el productor devuelve sus cifras. */
  const unicas = [...new Set(ids || [])].filter((id) => piezaPorId(id));
  if (!unicas.length) {
    anunciar("Ninguna pieza se recalcula con este filtro: no está " +
      "conectado a una salida final.");
    return false;
  }
  /* Filtrar dos veces seguidas: solo la última respuesta manda.
     Sin secuencia, la primera (lenta) llegaba después y pisaba
     las cifras del filtro ya puesto (2 provincias
     elegidas enseñando las cifras de 1). */
  const secuencia = ++PD.recalculoSeq;
  /* Abrir un panel aborta la carga de
     primera pintura del anterior, ya superada, para que sus
     peticiones no ocupen las conexiones del panel que se
     mira. Solo quien carga un panel lo pide: el reintento de
     una pieza no aborta a las demás. */
  if (opciones && opciones.abortarAnterior &&
      PD.controlRecalculo) {
    PD.controlRecalculo.abort();
  }
  const control = new AbortController();
  PD.controlRecalculo = control;
  const desmarcar = (id) => {
    /* Solo desmarca quien marcó: una respuesta superada no quita
       la marca que puso el recálculo que la superó. */
    if (PD.actualizando.get(id) !== secuencia &&
        PD.actualizando.get(id) > secuencia) return;
    PD.actualizando.delete(id);
    const tarjeta = document.querySelector(
      '[data-pieza="' + CSS.escape(id) + '"]');
    if (!tarjeta) return;
    tarjeta.classList.remove("actualizando");
    tarjeta.removeAttribute("aria-busy");
    tarjeta.querySelectorAll(".marca-actualizando")
      .forEach((marca) => marca.remove());
  };
  /* Marcas de secuencias anteriores ya superadas: su respuesta se
     ignorará, así que no quedan «Actualizando…» para siempre. */
  for (const [id, seq] of [...PD.actualizando]) {
    if (seq < secuencia && !unicas.includes(id)) desmarcar(id);
  }
  for (const id of unicas) {
    PD.actualizando.set(id, secuencia);
    const tarjeta = document.querySelector(
      '[data-pieza="' + CSS.escape(id) + '"]');
    if (tarjeta) {
      tarjeta.classList.add("actualizando");
      tarjeta.setAttribute("aria-busy", "true");
      /* Primera pintura: la pieza
         calculando ya dice que trabaja con su esqueleto en su
         hueco; la marca flotante tapaba el título y «De dónde
         sale». La marca es del recálculo, sobre la cifra
         anterior que sigue visible. */
      const piezaMarca = piezaPorId(id);
      if (piezaMarca && piezaMarca.datos &&
          piezaMarca.datos.calculando) {
        tarjeta.querySelectorAll(".marca-actualizando")
          .forEach((marca) => marca.remove());
      } else if (!tarjeta.querySelector(".marca-actualizando")) {
        const marca = document.createElement("span");
        marca.className = "marca-actualizando";
        marca.textContent = "Actualizando…";
        const filasMarca = filasConocidasPanel();
        if (filasMarca) {
          marca.title = textoCalculandoFilas(filasMarca) + " " +
            textoRestoPanel(id);
        }
        tarjeta.appendChild(marca);
      }
    }
  }
  /* Política de anuncios: un cambio
     anuncia una vez lo útil, el resultado. El «Actualizando…»
     vive visible en cada pieza con aria-busy; si la espera se
     hace larga, el aviso en su hueco sí anuncia. */
  /* Una petición por pieza. Cada una
     llega en su hueco en cualquier orden, el resto sigue vivo,
     y el error o la espera larga de una pieza se dicen en su
     hueco sin tumbar ni congelar a las demás. Sin botón de
     cancelar: abortar aquí no para el cálculo del servidor.
     con más de 12 piezas (panel de 60)
     una petición por pieza encola 60 tras las del panel
     anterior con ~6 conexiones y cada una recalcula sobre
     100.000 filas sin compartir piezas idénticas entre
     peticiones: primera cifra a ~3,4 s. En tandas de 10 el
     servidor comparte el cálculo idéntico dentro de la tanda
     y el aterrizaje sigue siendo progresivo, tanda a tanda,
     con error y aviso de espera por pieza. */
  const definicionFoto = definicion();
  let recalculadas = 0;
  let noRecalculables = [];
  let sinDatos = false;
  let fallidas = 0;
  const tandas = [];
  if (unicas.length > 12) {
    for (let i = 0; i < unicas.length; i += 10) {
      tandas.push(unicas.slice(i, i + 10));
    }
  } else {
    unicas.forEach((id) => tandas.push([id]));
  }
  const pedirTanda = async (tanda) => {
    const eraCalculando = new Map(tanda.map((id) => {
      const pieza = piezaPorId(id);
      return [id, Boolean(pieza && pieza.datos &&
        pieza.datos.calculando)];
    }));
    const temporizadores = tanda.map((id) => setTimeout(() => {
      if (secuencia !== PD.recalculoSeq) return;
      if (PD.actualizando.get(id) !== secuencia) return;
      avisoEsperaPieza(id, eraCalculando.get(id), () =>
        recalcularAfectadas([id], "Reintento"));
    }, ESPERA_LARGA_MS));
    try {
      const respuesta = await api(
        "/api/proyectos/" + encodeURIComponent(estado.proyectoId) +
          "/dashboard/recalcular",
        { method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(
            { definicion: definicionFoto, afectadas: tanda }),
          signal: control.signal });
      temporizadores.forEach(clearTimeout);
      if (secuencia !== PD.recalculoSeq) return "superada";
      noRecalculables = noRecalculables.concat(
        respuesta.no_recalculables || []);
      const recibidas = new Set();
      for (const recalculada of respuesta.piezas || []) {
        recibidas.add(recalculada.id);
        const destino = piezaPorId(recalculada.id);
        if (!destino) continue;
        destino.datos = recalculada.datos;
        if (recalculada.titulo) destino.titulo = recalculada.titulo;
        if (PD.actualizando.get(destino.id) === secuencia) {
          PD.actualizando.delete(destino.id);
        }
        repintarPieza(destino);
        recalculadas += 1;
        const receta = (destino.opciones &&
          destino.opciones.arranque) || {};
        if (receta.rol === "indicador_registros" &&
            recalculada.datos && recalculada.datos.valor === 0) {
          sinDatos = true;
        }
      }
      tanda.filter((id) => !recibidas.has(id))
        .forEach((id) => desmarcar(id));
    } catch (error) {
      temporizadores.forEach(clearTimeout);
      if (secuencia !== PD.recalculoSeq) return "superada";
      /* Error en su hueco, en llano y sin detalle crudo:
         en primera pintura la pieza se pinta como aviso con
         reintentar; en recálculo la cifra anterior se conserva
         y el aviso vive dentro de su tarjeta. */
      const detalleLlano = error && error.estadoHttp &&
          error.estadoHttp < 500
        ? error.message
        : "la aplicación no ha respondido. Comprueba que sigue " +
          "en marcha en este equipo y vuelve a intentarlo.";
      for (const id of tanda) {
        fallidas += 1;
        desmarcar(id);
        const destino = piezaPorId(id);
        if (destino && eraCalculando.get(id)) {
          destino.datos = { error_calculo: true,
            texto: detalleLlano };
          repintarPieza(destino);
        } else if (destino) {
          avisoErrorPieza(id, detalleLlano, () =>
            recalcularAfectadas([id], "Reintento"));
        }
      }
    }
  };
  const resultados = await Promise.all(tandas.map(pedirTanda));
  if (secuencia !== PD.recalculoSeq ||
      resultados.includes("superada")) return "superada";
  pintarContexto();
  const cajaMensaje = $("mensaje-informes");
  if (cajaMensaje && /^No se ha podido recalcular/.test(
      cajaMensaje.textContent || "")) {
    mensaje("mensaje-informes", "", "exito");
  }
  if (fallidas && !recalculadas) {
    anunciar("No se ha podido recalcular: el aviso está en el " +
      "hueco de la pieza y el resto del panel sigue igual.");
    return false;
  }
  anunciar(String(motivo || "Filtro aplicado")
    .replace(/\.+\s*$/, "") + ": " +
    recalculadas +
    (recalculadas === 1
      ? " pieza recalculada" : " piezas recalculadas") +
    (fallidas
      ? "; " + fallidas + (fallidas === 1
        ? " pieza no se ha podido calcular y lo dice en su hueco"
        : " piezas no se han podido calcular y lo dicen en su hueco")
      : "") +
    (noRecalculables.length
      ? "; " + noRecalculables.length +
        (noRecalculables.length === 1
          ? " no se recorta porque su cifra la calcula su productor"
          : " no se recortan porque su cifra la calcula su productor")
      : "") + (sinDatos
      ? ". Sin datos con los filtros puestos: 0 filas."
      : ". El resto no se ha movido."));
  /* La fuente tarde se anuncia en
     su región propia, una vez; este anuncio ya no la pisa
     ni la lleva pegada. */
  anunciarFuenteTardePendiente();
  return true;
}
function avisoEnHuecoPieza(id, html) {
  const tarjeta = document.querySelector(
    '[data-pieza="' + CSS.escape(id) + '"]');
  if (!tarjeta || tarjeta.querySelector("[data-aviso-hueco]")) {
    return null;
  }
  const aviso = document.createElement("div");
  aviso.className = "aviso-caja aviso-hueco";
  aviso.setAttribute("data-aviso-hueco", "1");
  aviso.setAttribute("role", "alert");
  aviso.innerHTML = html;
  const cuerpo = tarjeta.querySelector(".pieza-cuerpo") || tarjeta;
  cuerpo.appendChild(aviso);
  return aviso;
}
function avisoErrorPieza(id, detalle, alReintentar) {
  const aviso = avisoEnHuecoPieza(id,
    "<p><strong>No se ha podido recalcular esta pieza.</strong> " +
    escapar(detalle) + " El filtro no se ha aplicado a esta " +
    "pieza: la cifra que ves es la anterior.</p>" +
    '<span class="fila-botones"><button type="button" ' +
    'class="boton" data-aviso-reintentar="1">Reintentar esta ' +
    "pieza</button></span>");
  if (!aviso) return;
  aviso.querySelector("[data-aviso-reintentar]")
    .addEventListener("click", (evento) => {
      evento.stopPropagation();
      aviso.remove();
      alReintentar();
    });
  anunciar("Una pieza no se ha podido recalcular: su cifra " +
    "anterior sigue visible y el aviso está en su hueco.");
}
function avisoEsperaPieza(id, eraCalculando, alReintentar) {
  /* Tiempo límite con salida en su hueco: qué ha pasado, última cifra buena si la hay, seguir
     esperando, reintentar, trabajar con muestra declarada
     (cálculo real sobre la muestra, no fingida) o quitar. */
  const aviso = avisoEnHuecoPieza(id,
    "<p><strong>Está tardando más de lo normal.</strong> " +
    (eraCalculando
      ? "Sigue calculando y aún no hay cifra anterior suya. "
      : "La última cifra buena de esta pieza sigue visible " +
        "marcada «Actualizando…». ") +
    (eraCalculando
      ? "No se ha perdido nada.</p>"
      : "No se ha perdido nada y el resto del panel sigue " +
        "vivo.</p>") +
    '<span class="fila-botones">' +
    '<button type="button" class="boton" ' +
    'data-aviso-seguir="1">Seguir esperando</button>' +
    '<button type="button" class="boton secundario" ' +
    'data-aviso-reintentar="1">Reintentar</button>' +
    '<button type="button" class="boton secundario" ' +
    'data-aviso-muestra="1">Trabajar con muestra declarada' +
    "</button>" +
    '<button type="button" class="boton secundario" ' +
    'data-aviso-quitar="1">Quitar la pieza</button></span>');
  if (!aviso) return;
  aviso.querySelector("[data-aviso-seguir]")
    .addEventListener("click", (evento) => {
      evento.stopPropagation();
      aviso.remove();
      anunciar("Sigues esperando: la pieza aparecerá en su " +
        "hueco en cuanto esté calculada.");
    });
  aviso.querySelector("[data-aviso-reintentar]")
    .addEventListener("click", (evento) => {
      evento.stopPropagation();
      aviso.remove();
      alReintentar();
    });
  aviso.querySelector("[data-aviso-muestra]")
    .addEventListener("click", (evento) => {
      evento.stopPropagation();
      aviso.remove();
      elegirSalidaLimite("muestra", "espera");
    });
  aviso.querySelector("[data-aviso-quitar]")
    .addEventListener("click", (evento) => {
      evento.stopPropagation();
      quitarPieza(id);
    });
  anunciar("Una pieza está tardando más de lo normal: el aviso " +
    "con las salidas está en su hueco y el resto sigue vivo.");
}
function aplicarInteraccion(mutacion, afectadas, motivo) {
  /* Memoria: periodo, filtros y
     objetivo se recuerdan al ir a Proyectos y volver. Fuera de
     edición se guarda tras la acción de la persona; editando,
     queda como cambio de la sesión hasta «Guardar». */
  fotoParaDeshacer();
  PD.avisoFiltrosSuprimir = true;
  /* Estado anterior de filtros/cruce/comparación: si el
     recálculo falla, el estado vuelve a él. Antes el filtro
     quedaba puesto (y guardado) con las cifras viejas y al
     recargar aparecían otras sin haber tocado nada. */
  const antes = JSON.parse(JSON.stringify({
    filtros: definicion().filtros || [],
    interaccion: (definicion().arranque || {}).interaccion || null,
  }));
  /* Foco: si la pieza pulsada se repinta (tendencia al
     cambiar periodo), el foco caía a BODY y el teclado perdía
     su sitio. Se guarda qué botón era y se devuelve al nuevo. */
  const focoAntes = (() => {
    const el = document.activeElement;
    if (!el || el === document.body || !el.dataset) return null;
    const pieza = el.closest ? el.closest("[data-pieza]") : null;
    return {
      pieza: pieza ? pieza.dataset.pieza : null,
      crucePeriodo: el.dataset.crucePeriodo || null,
      cruceValor: el.dataset.cruceValor || null,
      detallePeriodo: el.dataset.detallePeriodo || null,
      detalleEtiqueta: el.dataset.detalleEtiqueta || null,
    };
  })();
  mutacion(definicion());
  if (PD.editando) marcarSucioSesion();
  else programarGuardado("Recordar periodo, filtros y objetivo");
  pintarFiltros();
  /* Deshacer vista: fuera de edición, la vista
     anterior queda deshacible con su etiqueta en llano. Solo
     si de verdad cambió y no estamos deshaciendo. */
  let entradaVista = null;
  if (!PD.editando && !PD.deshaciendoVista && PD.panel) {
    const despues = JSON.stringify({
      filtros: definicion().filtros || [],
      interaccion: (definicion().arranque || {}).interaccion || null,
    });
    if (despues !== JSON.stringify(antes)) {
      entradaVista = {
        proyectoId: estado.proyectoId,
        panelId: PD.panel.id,
        filtros: antes.filtros,
        interaccion: antes.interaccion,
        etiqueta: descripcionVista(antes.filtros, antes.interaccion),
      };
      PD.historialVista.push(entradaVista);
      if (PD.historialVista.length > 50) {
        PD.historialVista.shift();
      }
      actualizarDeshacer();
    }
  }
  /* Las enviadas se repintan aquí mismo con lo ya calculado;
     solo las de arranque recalculan en servidor. */
  const locales = (afectadas || []).filter((id) => {
    const pieza = piezaPorId(id);
    return pieza && pieza.opciones &&
      (pieza.opciones.enviado || pieza.opciones.vista);
  });
  for (const id of locales) repintarPieza(piezaPorId(id));
  const deServidor = (afectadas || []).filter(
    (id) => !locales.includes(id));
  const promesa = deServidor.length
    ? recalcularAfectadas(deServidor, motivo)
    : Promise.resolve(true).then(() => {
        if (locales.length) {
          anunciar(String(motivo || "Filtro aplicado")
            .replace(/\.+\s*$/, "") +
            ": las piezas enseñan lo ya calculado con ese filtro.");
        }
        return true;
      });
  return promesa.then((resultado) => {
    if (resultado === false) {
      if (entradaVista) {
        PD.historialVista = PD.historialVista.filter(
          (entrada) => entrada !== entradaVista);
        actualizarDeshacer();
      }
      definicion().filtros = antes.filtros;
      definicion().arranque = definicion().arranque || {};
      if (antes.interaccion) {
        definicion().arranque.interaccion = antes.interaccion;
      } else {
        delete definicion().arranque.interaccion;
      }
      if (!PD.editando) {
        programarGuardado("Recordar periodo, filtros y objetivo");
      }
      /* Revertir no es «volver de la vez anterior»: sin suprimir,
         la banda de persistencia reaparecía, empujaba el lienzo
         62 px y su anuncio pisaba el del error. El error se re-anuncia tras pintar
         la barra, para que el lector lo oiga el último. */
      PD.avisoFiltrosSuprimir = true;
      pintarFiltros();
      /* La selección marcada localmente también revierte:
         sin esto la pieza pulsada quedaba resaltada con el
         filtro ya deshecho. */
      if (PD.ultimaPiezaCruce) {
        const piezaCruce = piezaPorId(PD.ultimaPiezaCruce);
        if (piezaCruce) repintarPieza(piezaCruce);
      }
      anunciar("No se ha podido recalcular. El filtro no se ha " +
        "aplicado: cifras y filtros son los de antes. Si es el " +
        "periodo, puede que tu salida no traiga columna de fecha " +
        "o que las piezas del banco no sigan el periodo.");
    }
    if (focoAntes && focoAntes.pieza &&
        (!document.activeElement ||
         document.activeElement === document.body)) {
      const zona = document.querySelector(
        '[data-pieza="' + CSS.escape(focoAntes.pieza) + '"]');
      if (zona) {
        const candidatos = [...zona.querySelectorAll(
          "[data-cruce-periodo],[data-cruce-valor]," +
          "[data-detalle-contexto]")];
        const destino = candidatos.find((b) =>
          (focoAntes.crucePeriodo &&
           b.dataset.crucePeriodo === focoAntes.crucePeriodo) ||
          (focoAntes.cruceValor &&
           b.dataset.cruceValor === focoAntes.cruceValor &&
           !b.dataset.detalleContexto) ||
          (focoAntes.detallePeriodo &&
           b.dataset.detallePeriodo === focoAntes.detallePeriodo) ||
          (focoAntes.detalleEtiqueta &&
           b.dataset.detalleEtiqueta === focoAntes.detalleEtiqueta));
        if (destino) enfocarVisible(destino);
      }
    }
    return resultado;
  });
}
function motivoQuitarCruce() {
  /* Anuncio veraz al quitar el cruce: con el periodo de febrero puesto se anunciaba «todo
     el dashboard» cuando quedaban 430 € de febrero. Solo es
     «todo» si no queda nada puesto en la barra ni comparación;
     si queda algo, se dice qué sigue puesto. */
  const puestos = [];
  for (const filtro of definicion().filtros || []) {
    const datos = filtro.datos || {};
    if (datos.tipo_filtro === "periodo") {
      if (!datos.seleccion || datos.seleccion === "todo") continue;
      const opcion = (datos.opciones || []).find((o) =>
        String(o.valor) === String(datos.seleccion));
      puestos.push("periodo " + (datos.seleccion === "ultimo"
        ? "último" : opcion ? opcion.etiqueta : datos.seleccion));
    } else if (datos.tipo_filtro === "categoria" &&
        Array.isArray(datos.seleccion) && datos.seleccion.length) {
      puestos.push(filtro.titulo.toLowerCase() + " = " +
        datos.seleccion.join(", "));
    } else if (datos.tipo_filtro === "rango" && datos.seleccion &&
        (datos.seleccion.desde !== null &&
          datos.seleccion.desde !== undefined ||
         datos.seleccion.hasta !== null &&
          datos.seleccion.hasta !== undefined)) {
      puestos.push(filtro.titulo.toLowerCase() + " " +
        (datos.seleccion.desde !== null &&
          datos.seleccion.desde !== undefined
          ? "desde " + formatoNumeroEspanol(datos.seleccion.desde)
          : "") +
        (datos.seleccion.hasta !== null &&
          datos.seleccion.hasta !== undefined
          ? " hasta " + formatoNumeroEspanol(datos.seleccion.hasta)
          : ""));
    }
  }
  const comparacion = interaccionActual().comparacion || {};
  if (comparacion.modo === "objetivo" &&
      comparacion.objetivo !== null &&
      comparacion.objetivo !== undefined) {
    puestos.push("comparar contra el objetivo " +
      formatoNumeroEspanol(comparacion.objetivo));
  } else if (comparacion.modo === "categoria" && comparacion.valor) {
    puestos.push("comparar " +
      ladoComparacionAplicada(
        comparacion, definicion().filtros || []) +
      " frente a " + comparacion.valor);
  }
  return puestos.length
    ? "Filtro quitado. Sigue puesto: " + puestos.join("; ")
    : "Filtro quitado: todo el dashboard";
}
function destinoChipCruce(cruce) {
  /* El control que puso el cruce, o
     su equivalente tras repintar, dentro de su pieza y
     visible. Sin origen guardado (cruce de otra sesión) se
     busca por el valor cruzado; si no existe, null y quien
     llama respalda visible, nunca BODY. */
  if (!cruce) return null;
  const origen = PD.cruceOrigen || {};
  const piezaId = cruce.pieza_id || origen.piezaId;
  if (!piezaId) return null;
  const tarjeta = document.querySelector(
    '[data-pieza="' + CSS.escape(piezaId) + '"]');
  if (!tarjeta) return null;
  const candidatos = [...tarjeta.querySelectorAll(
    "button:not([disabled]), [tabindex]")]
    .filter((nodo) => nodo.getClientRects().length &&
      !nodo.closest("[hidden]"));
  const valor = String(cruce.etiqueta || cruce.valor || "");
  return candidatos.find((nodo) =>
      origen.etiqueta &&
      nodo.getAttribute("aria-label") === origen.etiqueta) ||
    candidatos.find((nodo) =>
      nodo.dataset.cruceValor === valor ||
      nodo.dataset.cruceValor === String(cruce.valor)) ||
    candidatos.find((nodo) => {
      const nombre = nodo.getAttribute("aria-label") || "";
      return valor && (nombre.includes("= " + valor) ||
        nombre.startsWith("Filtrar por " + valor));
    }) || null;
}
function ponerCruce(columna, valor, piezaId, valores, etiqueta,
                    excluir) {
  /* Pulsar una barra, un tramo o un punto filtra el resto.
     Pulsar lo mismo otra vez lo quita. Editando, ningún
     gesto de gráfico pone ni quita el cruce: componer no cambia el estado que se ve;
     el chip y los filtros de la barra siguen a mano. */
  if (PD.editando) {
    anunciar("Editando, pulsar un gráfico no cambia el filtro " +
      "puesto: guarda y sal de la edición para filtrar " +
      "desde el gráfico.");
    return Promise.resolve(false);
  }
  const actual = interaccionActual().cruce;
  const quitar = actual && actual.columna === columna &&
    String(actual.etiqueta || actual.valor) === String(etiqueta || valor);
  const piezaCruce = piezaPorId(piezaId);
  const recetaCruce = (piezaCruce && piezaCruce.opciones &&
    piezaCruce.opciones.arranque) || {};
  /* Cambio de cruce desde otra pieza: la pieza pulsada nueva traía sus
     cifras recortadas por el cruce anterior, así que excluirla
     la dejaba enseñando el reparto viejo (barras dentro de
     Online con el chip ya en zona, y simétrico en el anillo).
     Al cambiar, también se recalcula: el servidor no le aplica
     su propio cruce (pieza_origen) y devuelve su reparto
     completo con los demás filtros, como al pulsar sola.
     Sin cruce previo, o cambiando dentro de la misma pieza,
     la pulsada ya enseña su reparto y no se recalcula. */
  const cambioDeCruce = !quitar && actual && actual.pieza_id &&
    actual.pieza_id !== piezaId;
  const afectadas = quitar || cambioDeCruce ||
      recetaCruce.rol === "geo" || recetaCruce.subtipo === "mapa"
    ? afectadasArranque(null) : afectadasArranque(piezaId);
  PD.ultimaPiezaCruce = piezaId;
  /* Quién puso el cruce, para que
     quitarlo desde el chip devuelva el foco a ese control y
     no al primer filtro de la barra. Solo en memoria, nunca
     en la definición guardada; con ratón en el canvas no hay
     control enfocado y el destino se busca por valor. */
  if (quitar) {
    PD.cruceOrigen = null;
  } else {
    const activo = document.activeElement;
    const tarjetaActiva = activo && activo.closest
      ? activo.closest("[data-pieza]") : null;
    PD.cruceOrigen = {
      piezaId,
      valor: String(etiqueta ?? valor),
      etiqueta: activo && activo !== document.body &&
          tarjetaActiva &&
          tarjetaActiva.dataset.pieza === piezaId
        ? activo.getAttribute("aria-label") : null,
    };
  }
  const promesa = aplicarInteraccion((def) => {
    def.arranque = def.arranque || {};
    def.arranque.interaccion = def.arranque.interaccion || {};
    if (quitar) delete def.arranque.interaccion.cruce;
    else def.arranque.interaccion.cruce = {
      columna, valor, valores: valores || [valor],
      /* La etiqueta es texto siempre:
         en dispersión el valor es número (unidades = 3) y
         viajar numérica hacía que el servidor rechazara el
         recálculo con 400; por teclado ya viajaba texto. */
      etiqueta: String(etiqueta ?? valor), pieza_id: piezaId,
      ...(excluir ? { excluir: true } : {}) };
  }, afectadas, quitar
    ? motivoQuitarCruce()
    /* Geo: se anuncia lo pulsado (Andalucía), no el primer
       valor original que lo compone (Sevilla). */
    : "Solo " + String(columna).replaceAll("_", " ") + " = " +
      (etiqueta || valor));
  /* La pulsada no se recalcula, pero se repinta con sus
     mismos datos para marcar elegido/atenuado al momento.
     Geo sí recalcula y su repintado llega con la respuesta. */
  if (piezaCruce && recetaCruce.rol !== "geo" &&
      recetaCruce.subtipo !== "mapa") {
    repintarPieza(piezaCruce);
  }
  return promesa;
}
function filtrosQueRecortanDetalle(pieza, contexto) {
  /* Los filtros vigentes que de verdad recortan estas filas
espejo del servidor: periodo,
     categoría y rango de la barra más el cruce, salvo el cruce
     nacido en esta misma pieza (el servidor no se lo aplica a
     su pieza origen, geo/mapa aparte) y salvo el periodo de
     la barra cuando la cifra pulsada trae el suyo (punto de
     tendencia: manda el periodo del punto, no el del filtro).
     Declarar un filtro que no recorta sería mentir igual que
     callar uno que sí recorta. */
  const puestos = [];
  for (const filtro of definicion().filtros || []) {
    const datos = filtro.datos || {};
    if (datos.tipo_filtro === "periodo") {
      if (contexto && contexto.periodo) continue;
      const seleccion = datos.seleccion;
      if (!seleccion || seleccion === "todo") continue;
      const opcion = (datos.opciones || []).find((o) =>
        String(o.valor) === String(seleccion));
      puestos.push("periodo: " + (seleccion === "ultimo"
        ? "último"
        : opcion ? opcion.etiqueta : seleccion));
    } else if (datos.tipo_filtro === "categoria" &&
        Array.isArray(datos.seleccion) && datos.seleccion.length) {
      puestos.push(filtro.titulo.toLowerCase() + " = " +
        datos.seleccion.join(", "));
    } else if (datos.tipo_filtro === "rango" && datos.seleccion &&
        (datos.seleccion.desde !== null &&
          datos.seleccion.desde !== undefined ||
         datos.seleccion.hasta !== null &&
          datos.seleccion.hasta !== undefined)) {
      const partes = [];
      if (datos.seleccion.desde !== null &&
          datos.seleccion.desde !== undefined) {
        partes.push("desde " +
          formatoNumeroEspanol(datos.seleccion.desde));
      }
      if (datos.seleccion.hasta !== null &&
          datos.seleccion.hasta !== undefined) {
        partes.push("hasta " +
          formatoNumeroEspanol(datos.seleccion.hasta));
      }
      puestos.push(filtro.titulo.toLowerCase() + " " +
        partes.join(" "));
    }
  }
  const cruce = interaccionActual().cruce;
  const receta = (pieza.opciones && pieza.opciones.arranque) || {};
  /* Solo se excluye si la pieza sigue desglosando por la
     columna del cruce: si la
     origen cambió de columna, el cruce le aplica como a
     las demás y el detalle lo declara, espejo del
     servidor (filtros_para_pieza). */
  const cruceExcluido = cruce && cruce.pieza_id === pieza.id &&
    (!receta.columna || receta.columna === cruce.columna) &&
    receta.rol !== "geo" && receta.subtipo !== "mapa";
  if (cruce && !cruceExcluido) {
    puestos.push(String(cruce.columna).replaceAll("_", " ") +
      " = " + (cruce.etiqueta || cruce.valor));
  }
  /* Comparación con otra categoría: sin contexto de
     cifra concreta, el detalle de indicador/detalle mira el
     resto o la elegida y el diálogo lo declara, espejo del
     servidor. */
  const comparacionDetalle = interaccionActual().comparacion || {};
  if (comparacionDetalle.modo === "categoria" &&
      !(contexto && contexto.columna) &&
      receta.rol &&
      (receta.rol.startsWith("indicador") ||
        receta.rol === "detalle")) {
    puestos.push("comparación: " +
      textoComparacionCategoria(
        definicion().filtros || [], comparacionDetalle.columna,
        comparacionDetalle.valor,
        comparacionDetalle.elegida !== undefined &&
          comparacionDetalle.elegida !== null
          ? String(comparacionDetalle.elegida) : undefined)
        .replace(/\.$/, "").toLowerCase());
  }
  return puestos;
}
async function bajarAlDetalle(piezaId, contexto, etiqueta, cifraTexto) {
  /* Ventana flotante opaca grande con
     título de cifra y alcance, buscador/orden sobre todas las
     filas filtradas y vuelta sin perder filtros ni scroll: el
     foco regresa al botón que la abrió. Desde cualquier cifra
     (indicador, barra, tramo, punto, alerta, territorio) con
     su contexto, para que el total cuadre con esa cifra. */
  const pieza = piezaPorId(piezaId);
  const dialogo = $("dialogo-detalle-cifra");
  if (!pieza || !dialogo) return;
  const origenFoco = document.activeElement &&
    document.activeElement !== document.body
    ? document.activeElement : null;
  const alcanceSinCifra = "«" + (etiqueta || pieza.titulo) + "»";
  /* Alcance vigente: al abrir lleva la cifra pulsada; si
     «Actualizar ahora» termina con el diálogo abierto y se
     repinta, la cifra vieja sale del título y manda la
     suma nueva del cuerpo, sin dos verdades en la ventana. */
  let alcance = etiqueta
    ? alcanceSinCifra + (cifraTexto ? " · " + cifraTexto : "")
    : alcanceSinCifra;
  $("detalle-cifra-titulo").textContent =
    "Filas detrás de " + alcance;
  /* El diálogo declara los filtros vigentes que recortan
     estas filas, también mientras busca o si
     falla: la declaración no depende de la respuesta. */
  const declararFiltros = () => {
    const piezaActual = piezaPorId(piezaId) || pieza;
    const filtrosDetalle =
      filtrosQueRecortanDetalle(piezaActual, contexto);
    const texto = filtrosDetalle.length
      ? "Con los filtros puestos: " + filtrosDetalle.join(" · ") + "."
      : "Sin filtros puestos en la barra.";
    const zonaFiltros = $("detalle-cifra-filtros");
    if (zonaFiltros) zonaFiltros.textContent = texto;
    return texto;
  };
  let textoFiltrosDetalle = declararFiltros();
  const estadoDetalle = { buscar: "", ordenColumna: null,
    ordenDireccion: null, secuencia: 0 };
  const pintar = async (opciones) => {
    const trasActualizar = Boolean(opciones &&
      opciones.trasActualizar);
    const secuencia = ++estadoDetalle.secuencia;
    const cuerpo = $("detalle-cifra-cuerpo");
    const buscadorPrevio = cuerpo.querySelector(
      "[data-buscador-dialogo]");
    const focoEnBuscador = buscadorPrevio &&
      document.activeElement === buscadorPrevio;
    const cursor = focoEnBuscador
      ? buscadorPrevio.selectionStart : null;
    /* Repintar tras actualizar no roba el sitio: foco en
       un botón de orden o en la tabla y scroll de la tabla se
       reponen a su equivalente; el buscador ya se conservaba. */
    const activoPrevio = document.activeElement;
    const focoOrdenPrevio = trasActualizar && activoPrevio &&
        cuerpo.contains(activoPrevio) && activoPrevio.dataset
      ? activoPrevio.dataset.ordenColumna || null : null;
    const envolturaPrevia = cuerpo.querySelector(".tabla-envoltura");
    const focoTablaPrevio = trasActualizar && envolturaPrevia &&
      activoPrevio === envolturaPrevia;
    const scrollTablaPrevio = trasActualizar && envolturaPrevia
      ? { arriba: envolturaPrevia.scrollTop,
          izquierda: envolturaPrevia.scrollLeft } : null;
    try {
      const detalle = await apiJson(
        "/api/proyectos/" + encodeURIComponent(estado.proyectoId) +
          "/dashboard/detalle",
        "POST", { definicion: definicion(), pieza_id: piezaId,
          contexto: contexto || null,
          buscar: estadoDetalle.buscar || null,
          orden_columna: estadoDetalle.ordenColumna,
          orden_direccion: estadoDetalle.ordenDireccion });
      if (secuencia !== estadoDetalle.secuencia || !dialogo.open) {
        return null;
      }
      if (trasActualizar) {
        /* La cifra del título era la de antes de actualizar:
           fuera, y filtros declarados con los vigentes. */
        alcance = alcanceSinCifra;
        PD.detalleAlcance = alcance;
        $("detalle-cifra-titulo").textContent =
          "Filas detrás de " + alcance;
        textoFiltrosDetalle = declararFiltros();
      }
      const suma = detalle.suma_medida === null ||
          detalle.suma_medida === undefined
        ? "sin valores de la medida"
        : formatearCifraUnica(detalle.suma_medida, detalle.formato);
      const buscando = Boolean(estadoDetalle.buscar);
      cuerpo.innerHTML =
        '<div class="detalle-herramientas">' +
        '<label class="buscador-detalle"><span class="solo-lector">' +
        "Buscar en estas filas</span>" +
        '<input type="search" data-buscador-dialogo ' +
        'placeholder="Buscar…" aria-label="Buscar en estas filas" ' +
        'value="' + escapar(estadoDetalle.buscar) + '"></label>' +
        '<span class="total-visible">' +
        (buscando
          ? detalle.total_filas + " de " + detalle.total_sin_buscar +
            " filas coinciden"
          : detalle.total_filas + " filas") +
        "</span></div>" +
        '<p><strong>' + detalle.total_filas + " filas</strong>" +
        (buscando
          ? " que coinciden (de " + detalle.total_sin_buscar +
            " detrás de la cifra)"
          : "") +
        (detalle.medida
          ? " · " + (detalle.agregacion === "media" ||
              detalle.agregacion === "porcentaje"
              ? "media de " : "suma de ") +
            escapar(detalle.medida_llana || detalle.medida) +
            ": <strong>" + suma + "</strong> (" +
            detalle.filas_con_valor + " filas con valor)"
          : "") +
        (detalle.mostradas < detalle.total_filas
          ? " · se enseñan las primeras " + detalle.mostradas +
            " de " + detalle.total_filas +
            " (muestra declarada, el total es el real)"
          : "") +
        (detalle.completo ? "" :
          " · solo se guarda una muestra de la salida") +
        ((detalle.columnas_vacias || []).length
          ? " · " + detalle.columnas_vacias.map((vacia) =>
              "«" + escapar(vacia.nombre) + "»: vacía en las " +
              Number(vacia.filas).toLocaleString("es-ES") +
              " filas que miras").join(" · ")
          : "") + "</p>" +
        '<div class="tabla-envoltura" tabindex="0" role="region" ' +
        'aria-label="Filas detrás de la cifra">' +
        tablaHtmlDetalle(detalle.columnas, detalle.filas,
          detalle.columnas_semantica,
          { piezaId: "__dialogo__",
            orden: detalle.orden || null }) + "</div>";
      const buscador = cuerpo.querySelector("[data-buscador-dialogo]");
      let temporizador = null;
      buscador.addEventListener("input", () => {
        clearTimeout(temporizador);
        temporizador = setTimeout(() => {
          estadoDetalle.buscar = buscador.value.trim();
          pintar();
        }, 250);
      });
      buscador.addEventListener("search", () => {
        if (buscador.value === "") {
          estadoDetalle.buscar = "";
          pintar();
        }
      });
      cuerpo.querySelectorAll("[data-orden-detalle]").forEach(
        (boton) => boton.addEventListener("click", () => {
          const columna = boton.dataset.ordenColumna;
          estadoDetalle.ordenDireccion =
            estadoDetalle.ordenColumna === columna &&
            estadoDetalle.ordenDireccion === "asc" ? "desc" : "asc";
          estadoDetalle.ordenColumna = columna;
          pintar().then(() => {
            const nuevo = cuerpo.querySelector(
              '[data-orden-columna="' + CSS.escape(columna) + '"]');
            if (nuevo && document.activeElement === document.body) {
              nuevo.focus({ preventScroll: true });
            }
          });
        }));
      if (focoEnBuscador) {
        buscador.focus({ preventScroll: true });
        if (cursor !== null && buscador.setSelectionRange) {
          try { buscador.setSelectionRange(cursor, cursor); }
          catch (e) { /* foco basta */ }
        }
      } else if (focoOrdenPrevio) {
        const nuevoOrden = cuerpo.querySelector(
          '[data-orden-columna="' +
          CSS.escape(focoOrdenPrevio) + '"]');
        if (nuevoOrden) nuevoOrden.focus({ preventScroll: true });
      } else if (focoTablaPrevio) {
        const envoltura = cuerpo.querySelector(".tabla-envoltura");
        if (envoltura) envoltura.focus({ preventScroll: true });
      }
      if (scrollTablaPrevio) {
        const envoltura = cuerpo.querySelector(".tabla-envoltura");
        if (envoltura) {
          envoltura.scrollTop = scrollTablaPrevio.arriba;
          envoltura.scrollLeft = scrollTablaPrevio.izquierda;
        }
      }
      const textoAnuncio = detalle.total_filas +
        " filas detrás de " + alcance +
        (detalle.medida ? "; " + suma + " de " +
          (detalle.medida_llana || detalle.medida) : "") + ". " +
        textoFiltrosDetalle;
      /* Tras actualizar el anuncio lo compone
         terminarActualizacion con el resumen (un solo anuncio,
         ninguno tapa al otro); en el resto se anuncia aquí. */
      if (!trasActualizar) anunciar(textoAnuncio);
      return { texto: textoAnuncio };
    } catch (error) {
      if (secuencia !== estadoDetalle.secuencia) return null;
      /* Error en llano, sin texto técnico crudo: «Failed to fetch» sin red y el detail
         de un 500 no le dicen nada a nadie. Solo se enseña
         el detalle llano de un rechazo del servidor (4xx,
         redactado para la persona); sin respuesta o con
         fallo del servidor se dice en llano qué comprobar.
         Y reintento dentro del diálogo, sin cerrar y reabrir:
         conserva buscador y orden pedidos. */
      const detalleLlano = error && error.estadoHttp &&
          error.estadoHttp < 500
        ? error.message
        : "la aplicación no ha respondido. Comprueba que sigue " +
          "en marcha en este equipo y vuelve a intentarlo.";
      if (trasActualizar) {
        /* Ni en el error queda la cifra vieja en el título:
           las filas de antes ya no se enseñan como nuevas. */
        alcance = alcanceSinCifra;
        PD.detalleAlcance = alcance;
        $("detalle-cifra-titulo").textContent =
          "Filas detrás de " + alcance;
        textoFiltrosDetalle = declararFiltros();
      }
      cuerpo.innerHTML =
        '<p role="alert">No se ha podido bajar al detalle: ' +
        escapar(detalleLlano) + "</p>" +
        '<p><button type="button" class="boton secundario" ' +
        'data-reintentar-detalle>Volver a intentarlo</button></p>';
      if (!trasActualizar) {
        anunciar("No se ha podido bajar al detalle: " +
          detalleLlano);
      }
      const botonReintento = cuerpo.querySelector(
        "[data-reintentar-detalle]");
      if (botonReintento) {
        botonReintento.addEventListener("click", async () => {
          cuerpo.innerHTML =
            '<p class="suave" role="status">Buscando las filas…</p>';
          await pintar();
          const buscador = cuerpo.querySelector(
            "[data-buscador-dialogo]");
          if (buscador && dialogo.open) {
            buscador.focus({ preventScroll: true });
          }
        });
        botonReintento.focus({ preventScroll: true });
      }
      return { error: detalleLlano };
    }
  };
  $("detalle-cifra-cuerpo").innerHTML =
    '<p class="suave" role="status">Buscando las filas…</p>';
  abrirDialogoDashboard(dialogo);
  if (!dialogo.dataset.focoVueltaEnlazado) {
    dialogo.dataset.focoVueltaEnlazado = "1";
    dialogo.addEventListener("close", () => {
      detalleCifraAbierto = null;
      const destino = PD.detalleOrigenFoco;
      PD.detalleOrigenFoco = null;
      if (destino && document.body.contains(destino)) {
        /* Retorno exacto y a la vista
           (quedaba en y=933 con viewport 443 hasta el
           siguiente Tab). */
        enfocarVisible(destino);
      }
      /* Cerrar también se anuncia:
         el anuncio se quedaba en el de apertura y el lector
         no sabía que el detalle se había cerrado. Escape,
         «Cerrar» y clic fuera pasan por este mismo cierre. */
      anunciar("Detalle cerrado" +
        (PD.detalleAlcance
          ? ": filas detrás de " + PD.detalleAlcance : "") +
        ". Vuelves a la cifra que lo abrió, con los filtros " +
        "como estaban.");
      PD.detalleAlcance = null;
    });
    /* Clic fuera cierra, igual que
       Escape y con la misma vuelta de foco. Solo si la
       pulsación empieza y termina fuera: seleccionar texto
       dentro y soltar fuera no cierra la ventana. */
    const fueraDeDialogo = (evento) => {
      const rect = dialogo.getBoundingClientRect();
      return evento.clientX < rect.left ||
        evento.clientX > rect.right ||
        evento.clientY < rect.top ||
        evento.clientY > rect.bottom;
    };
    let pulsacionFuera = false;
    dialogo.addEventListener("pointerdown", (evento) => {
      pulsacionFuera = fueraDeDialogo(evento);
    });
    dialogo.addEventListener("click", (evento) => {
      if (pulsacionFuera && fueraDeDialogo(evento) && dialogo.open) {
        dialogo.close();
      }
      pulsacionFuera = false;
    });
    /* Foco atrapado con Tab: el modal nativo dejaba
       escapar el foco a «Saltar al contenido» en cada ciclo.
       La trampa vive en el documento, no en el diálogo: si
       el foco ya está fuera, el keydown no llega al diálogo.
       Shift+Tab desde el primero va al último y Tab desde
       el último (o desde fuera) vuelve al primero. */
    const enfocablesDialogo = () =>
      [...dialogo.querySelectorAll(
        'a[href], button:not([disabled]), ' +
        'input:not([disabled]), select:not([disabled]), ' +
        'textarea:not([disabled]), ' +
        '[tabindex]:not([tabindex="-1"])')]
        .filter((el) => el.offsetParent !== null);
    dialogo.ownerDocument.addEventListener("keydown", (evento) => {
      if (evento.key !== "Tab" || !dialogo.open) return;
      const enfocables = enfocablesDialogo();
      if (!enfocables.length) return;
      const primero = enfocables[0];
      const ultimo = enfocables[enfocables.length - 1];
      const dentro = enfocables.includes(document.activeElement);
      if (evento.shiftKey &&
          (!dentro || document.activeElement === primero)) {
        evento.preventDefault();
        enfocarVisible(ultimo);
      } else if (!evento.shiftKey &&
          (!dentro || document.activeElement === ultimo)) {
        evento.preventDefault();
        enfocarVisible(primero);
      }
    }, true);
    dialogo.ownerDocument.addEventListener("focusin", (evento) => {
      /* Ningún foco fuera mientras la ventana está abierta:
         si algo lo mueve fuera, vuelve al buscador (o al
         primer enfocable). Al cerrar, dialogo.open ya es
         falso y la vuelta al botón origen no se toca. */
      if (!dialogo.open || dialogo.contains(evento.target)) return;
      const destino = dialogo.querySelector(
        "[data-buscador-dialogo]") || enfocablesDialogo()[0];
      if (destino) destino.focus({ preventScroll: true });
    }, true);
  }
  PD.detalleOrigenFoco = origenFoco;
  PD.detalleAlcance = alcance;
  /* Vía de repintado si «Actualizar ahora» termina con el
     diálogo abierto: mismo contexto, buscador y orden. */
  detalleCifraAbierto = { piezaId,
    repintar: () => pintar({ trasActualizar: true }) };
  await pintar();
  const buscador = $("detalle-cifra-cuerpo").querySelector(
    "[data-buscador-dialogo]");
  if (buscador && dialogo.open &&
      document.activeElement !== buscador) {
    buscador.focus({ preventScroll: true });
  }
}
async function repintarDetalleCifraAbierto() {
  /* Solo si sigue abierto y su pieza sigue en el panel que se
     mira: repintar el detalle de otro panel sería cambiar el
     sujeto en silencio. Devuelve {texto} o {error} para el
     anuncio compuesto de terminarActualizacion, o null. */
  const dialogo = $("dialogo-detalle-cifra");
  if (!dialogo || !dialogo.open || !detalleCifraAbierto) {
    return null;
  }
  if (!piezaPorId(detalleCifraAbierto.piezaId)) return null;
  return detalleCifraAbierto.repintar();
}

function columnasComparables(filtros) {
  /* Columnas que la ventana Comparar puede ofrecer:
     toda categórica/geográfica/booleana utilizable con
     2-20 valores, no solo la principal compuesta (con
     cliente principal, Sevilla frente a Cádiz no era
     alcanzable). Las trae el perfil del servidor; sin perfil
     (panel viejo) se cae al filtro de categoría de siempre.
     La columna ya aplicada sigue presente aunque los datos
     de hoy ya no la traigan: la ventana no finge otra. */
  const perfil = (arranqueActual() || {}).perfil || {};
  let comparables = Array.isArray(perfil.categorias_comparables)
    ? perfil.categorias_comparables.filter((c) =>
        c && c.columna && Array.isArray(c.valores) &&
        c.valores.length >= 2)
    : [];
  if (!comparables.length) {
    const filtroCategoria = (filtros || []).find((f) =>
      f.opciones && f.opciones.arranque &&
      f.opciones.arranque.rol === "filtro_categoria");
    if (filtroCategoria) {
      comparables = [{
        columna: filtroCategoria.opciones.arranque.columna,
        titulo: filtroCategoria.titulo,
        valores: (filtroCategoria.datos.opciones || [])
          .map((opcion) => String(opcion.valor)),
      }];
    }
  }
  const aplicada = interaccionActual().comparacion || {};
  if (aplicada.modo === "categoria" && aplicada.columna &&
      !comparables.some((c) => c.columna === aplicada.columna)) {
    comparables = [...comparables, {
      columna: aplicada.columna,
      titulo: String(aplicada.columna).replaceAll("_", " "),
      valores: [...new Set(
        [aplicada.elegida, aplicada.valor]
          .filter((v) => v !== undefined && v !== null)
          .map(String))],
    }];
  }
  return comparables;
}
