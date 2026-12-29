"use strict";
/* Visita guiada general de primera vez: empieza con una
   bienvenida en un cuadrado centrado («Ahora no» lleva al
   mensaje final sin crear el ejemplo; «Empezar la visita» sigue
   al paso 1.1) y el fondo es ETLMaster de verdad. La visita
   recorre las etapas reales del programa con
   mostrarEtapa y resalta elementos reales de la pantalla con un
   anillo y la tarjeta anclada; el resto queda atenuado. Si no hay
   proyecto activo se crea y se abre el de ejemplo para que cada
   etapa enseñe datos; si ya hay uno, se usa ese sin tocarlo. El
   ejemplo creado por la visita se borra al cerrarla: no queda
   ninguno. Se
   enseña una sola vez; desde Ayuda se repite cuando quieras.
   Saltar, terminar o ver Programar desembocan siempre en el
   mensaje final, que no se puede cerrar hasta pasados diez
   segundos, ya sobre Proyectos: al cerrarlo se queda ahí, como
   en la primera apertura. Todo el recorrido habla de tú. Que
   ya se vio lo guarda la instalación en su carpeta de datos,
   no el navegador: con datos nuevos la bienvenida salta aunque
   el navegador conserve la clave antigua, y borrar los datos
   del navegador no la repite en una instalación que ya la
   vio. */
(function () {
  const CLAVE_VISTA_ANTIGUA = "etlmaster-visita-guiada-vista";
  const SEGUNDOS_MENSAJE = 10;
  const PASOS = [
    {id:"1.1", sec:"1 · Proyectos", etapa:"proyectos", zonas:[".tarjeta-proyecto.activa","#lista-proyectos","#bloque-tus-proyectos"], title:"Aquí viven tus trabajos",
     text:"Cada proyecto guarda tus datos, tus pasos y tu cuadro de mando. Desde aquí puedes abrir el que necesites y seguir donde lo dejaste."},
    {id:"1.2", sec:"1 · Proyectos", etapa:"proyectos", zonas:[".caminos-inicio","#bloque-empezar-nuevo"], unionMovil:[".caminos-inicio .puerta","#zona-soltar-entrada"], title:"Empieza a tu manera",
     text:"Crea un proyecto desde cero o parte de una de las más de 350 plantillas. La plantilla te da el camino hecho; los datos y las decisiones siguen siendo tuyos."},
    {id:"2.1", sec:"2 · Llegada", etapa:"llegada", zonas:[".mesa-llegada","#formulario-subida"], title:"Trae tus datos tal como están",
     text:"Puedes cargar Excel, CSV, bases de datos o Google Sheets. ETLMaster trabaja sobre una copia: tu archivo original queda intacto."},
    {id:"2.2", sec:"2 · Llegada", etapa:"llegada", zonas:["#lista-fuentes","#resumen-fuentes"], zonasMovil:["#lista-fuentes .fuente-cargada","#lista-fuentes","#resumen-fuentes"], title:"Comprueba lo que ha llegado",
     text:"Pulsa una tabla para ver sus datos tal como han entrado. Así confirmas que es el archivo correcto antes de trabajar con él."},
    {id:"3.1", sec:"3 · Trabajo", etapa:"trabajo", zonas:["#lienzo-envoltura","#lienzo-zona-trabajo","#lista-pasos-trabajo"], title:"Aquí preparas tus datos",
     text:"Al importarlos, aparecen directamente en el lienzo. Limpia, filtra, ordena y agrupa con nodos claros, sin escribir código."},
    {id:"3.2", sec:"3 · Trabajo", etapa:"trabajo", zonas:["#grupos-pasos","#cinta-pasos"], title:"Cada familia hace una tarea",
     text:"Limpieza corrige, Validación comprueba, Filtro elige filas y Agrupación resume. Busca por lo que quieres conseguir y añade solo la pieza que necesitas."},
    {id:"3.3", sec:"3 · Trabajo", etapa:"trabajo", zonas:["#lienzo .nodo.accion","#lienzo","#lista-pasos-trabajo"], title:"Conecta y comprueba el resultado",
     text:"Une la salida de un nodo con el siguiente para que los datos sigan su camino. Lo correcto continúa; lo que no encaja queda apartado y visible, sin perderse."},
    {id:"3.4", sec:"3 · Trabajo", etapa:"trabajo", zonas:["#lienzo .nodo.accion","#lienzo .nodo","#lista-pasos-trabajo"], title:"Mira qué pasa en cada paso",
     text:"Pulsa un nodo para ver cómo quedan los datos justo ahí. Si algo no cuadra, sabes en qué paso ha ocurrido y puedes corregirlo."},
    {id:"3.5", sec:"3 · Trabajo", etapa:"trabajo", zonas:["#lienzo .nodo.salida","#boton-anadir-salida","#lista-pasos-trabajo"], title:"Marca el resultado que quieres guardar",
     text:"El nodo Salida envía tu tabla preparada a la pestaña Salida. Desde allí decides si exportarla, calcularla o convertirla en informe."},
    {id:"4.1", sec:"4 · Salida", etapa:"salida", zonas:["#lista-salidas","#seccion-banco"], union:["#lista-salidas",".banco-cabecera-r"], title:"Dos caminos desde tus resultados",
     text:"Arriba tienes las tablas listas para exportar. Abajo, el banco de cálculo sirve para estadística, gráficos y análisis."},
    {id:"4.2", sec:"4 · Salida", etapa:"salida", zonas:["[data-exportar-salida]","#lista-salidas"], title:"Guarda el resultado donde lo necesitas",
     text:"Exporta tus datos como archivo, a una base de datos, a Google Sheets o mediante API. Elige el destino según quién vaya a usarlos después."},
    {id:"5.1", sec:"5 · Banco de cálculo", etapa:"salida", zonas:["#descubrimiento-r",".banco-cabecera-r","#seccion-banco"], title:"El banco de cálculo necesita R",
     text:"R es el motor que hace los cálculos y gráficos de esta mesa; sin él, la verás en gris. En Ajustes tienes la instalación guiada paso a paso, sin hacerlo a escondidas."},
    {id:"5.2", sec:"5 · Banco de cálculo", etapa:"salida", zonas:["[data-banco-grupo=\"Entrada de la mesa\"]","#banco-grupos-piezas","#seccion-banco"], title:"Trae una salida a la mesa",
     text:"La pieza de importar datos toma una de tus salidas y la deja lista para calcular. Tu tabla original no cambia: trabajas sobre los datos que ya preparaste."},
    {id:"5.3", sec:"5 · Banco de cálculo", etapa:"salida", zonas:["#banco-grupos-piezas","#seccion-banco"], title:"Calcula sin programar",
     text:"Puedes resumir, detectar patrones, relacionar datos, prever, comparar y segmentar. También puedes crear gráficos y textos con los resultados."},
    {id:"5.4", sec:"5 · Banco de cálculo", etapa:"salida", zonas:["#banco-zona","#lista-pasos-banco","#seccion-banco"], title:"Conecta piezas y revisa cada resultado",
     text:"Une las piezas como en Trabajo y pulsa cualquiera para ver qué ha calculado. Cada paso queda visible, así puedes comprobar el análisis antes de presentarlo."},
    {id:"5.5", sec:"5 · Banco de cálculo", etapa:"salida", zonas:["[data-banco-grupo=\"Salida\"]","#banco-zona","#seccion-banco"], title:"Envía solo lo que quieres mostrar",
     text:"Elige los resultados que deben aparecer en tu cuadro de mando. Lo demás sigue en el banco de cálculo, sin llenar el informe de ruido."},
    {id:"6.1", sec:"6 · Dashboard", etapa:"informes", zonas:["#dashboard-lienzo","#etapa-informes"], zonasMovil:["#dashboard-lienzo .pieza-dashboard","#dashboard-lienzo","#etapa-informes"], title:"Tu cuadro de mando",
     text:"Aquí ves las cifras importantes y sus gráficos de un vistazo. Es el resultado final de todo el trabajo anterior, listo para enseñar."},
    {id:"6.2", sec:"6 · Dashboard", etapa:"informes", zonas:["#dashboard-filtros","#dashboard-contexto","#dashboard-lienzo"], zonasMovil:["#dashboard-filtros","#dashboard-contexto","#dashboard-lienzo .pieza-dashboard","#dashboard-lienzo"], title:"Filtra por tus propias categorías",
     text:"Usa los filtros creados desde tus datos para mirar una parte concreta. El cuadro se ajusta al momento, sin rehacer los cálculos."},
    {id:"6.3", sec:"6 · Dashboard", etapa:"informes", zonas:["#dashboard-exportar","#dashboard-lienzo"], title:"Comparte el informe terminado",
     text:"Puedes exportarlo como HTML, PDF o imagen. Quien lo reciba verá el resultado cerrado, sin entrar en tu proyecto."},
    {id:"7.1", sec:"7 · Programar (extra opcional)", etapa:"programar", zonas:["#lista-programaciones","#crear-programacion"], title:"Deja el trabajo programado",
     text:"Elige cuándo debe ejecutarse un proyecto o cargarse un archivo nuevo. Si una pasada falla, recibirás un aviso y el trabajo no quedará a medias.", extra:true},
    {id:"7.2", sec:"7 · Programar (extra opcional)", etapa:"programar", zonas:["#detalle-fuentes-pasada","#lista-programaciones"], zonasMovil:["#fuentes-pasada","#detalle-fuentes-pasada","#lista-programaciones"], despliega:"#detalle-fuentes-pasada", title:"De dónde recoge los datos",
     text:"Di dónde estará el archivo nuevo y ETLMaster lo recogerá en cada pasada; o programa solo la ejecución, sin cargar nada nuevo.", extra:true},
    {id:"7.3", sec:"7 · Programar (extra opcional)", etapa:"programar", zonas:["#detalle-cuando-programar","#lista-programaciones"], despliega:"#detalle-cuando-programar", title:"El ritmo que elijas",
     text:"Elige el ritmo: cada mañana, cada lunes o al llegar el archivo. El proyecto se ejecuta entero, sin abrir ETLMaster.", extra:true},
    {id:"7.4", sec:"7 · Programar (extra opcional)", etapa:"programar", zonas:["#aviso-ultima-pasada","#detalle-cuando-programar",".limite-programar"], despliega:"#detalle-cuando-programar", title:"Si una pasada falla",
     text:"Si una pasada no sale, no deja el trabajo a medias: te avisa de qué ha fallado y conserva lo último que salió bien.", extra:true},
    {id:"Ayuda", sec:"Para terminar", etapa:"herramientas", zonas:["#tarjeta-ayuda","#etapa-herramientas"], title:"Si te pierdes, vuelve aquí",
     text:"En Ayuda tienes la guía y esta visita para repetirla cuando quieras. En Ajustes puedes cambiar el tema claro u oscuro e instalar R con ayuda guiada.", extra:true}
  ];
  const PRINCIPALES = 19;
  const ULTIMO_PRINCIPAL = 18;
  const PRIMERO_PROGRAMAR = 19;
  const PASO_AYUDA = 23;

  let raiz = null;
  let estadoVisita = null;
  let temporizador = null;
  let quienAbrio = null;
  let zonaActual = null;
  let zonaUnionActual = null;
  let turnoPintado = 0;
  let temporizadoresZona = [];
  /* Lo que la visita despliega o cambia de vista solo mientras
     dura: detalles de Programar abiertos por ella y el lienzo
     de Trabajo en móvil. Al salir se deja como estaba. */
  const detallesAbiertos = new Map();
  let vistaTrabajoPrevia = null;
  let trabajoForzado = false;
  /* Solo el ejemplo creado por esta visita: al cerrarla se
     borra. Un proyecto que ya existiera no se toca. */
  let ejemploCreadoId = null;
  let cerrando = false;

  /* La marca vive en los datos de la instalación: se pide al
     servidor al arrancar y se deja allí al llegar al mensaje
     final («Ahora no», saltar o terminar). La clave antigua
     del navegador ya no decide nada y se retira al marcar. */
  async function visitaVistaEnDatos() {
    const estado = await api("/api/visita-guiada");
    return Boolean(estado && estado.vista);
  }
  function marcarVista() {
    try { localStorage.removeItem(CLAVE_VISTA_ANTIGUA); }
    catch (error) { /* La clave antigua ya no decide nada. */ }
    apiJson("/api/visita-guiada/vista", "POST", {})
      .catch(() => { /* Sin guardar: se enseñará otra vez. */ });
  }
  function visitaGuiadaAbierta() { return Boolean(raiz); }

  function construir() {
    raiz = document.createElement("div");
    raiz.id = "visita-guiada";
    raiz.className = "vg-raiz";
    raiz.setAttribute("role", "dialog");
    raiz.setAttribute("aria-modal", "true");
    raiz.setAttribute("aria-label", "Visita guiada");
    raiz.innerHTML =
      '<div class="vg-bloqueo" aria-hidden="true"></div>' +
      '<div class="vg-ring" id="vg-ring" aria-hidden="true"></div>' +
      '<div class="vg-card" id="vg-card">' +
      '<p class="vg-tour-meta" id="vg-meta"></p>' +
      '<p class="vg-tour-title" id="vg-titulo" tabindex="-1"></p>' +
      '<p class="vg-tour-text" id="vg-texto" aria-live="polite"></p>' +
      '<div class="vg-dots" id="vg-puntos" aria-hidden="true"></div>' +
      '<div class="vg-row">' +
      '<button type="button" class="vg-tour-btn vg-skip" ' +
      'id="vg-saltar">Saltar visita</button>' +
      '<span class="vg-spacer"></span>' +
      '<button type="button" class="vg-tour-btn" ' +
      'id="vg-atras">Atrás</button>' +
      '<button type="button" class="vg-tour-btn vg-primary" ' +
      'id="vg-siguiente">Siguiente</button>' +
      "</div></div>" +
      '<div class="vg-overlay" id="vg-bienvenida" hidden>' +
      '<div class="vg-modal vg-bienvenida" role="dialog" ' +
      'aria-modal="true" ' +
      'aria-labelledby="vg-bienvenida-titulo">' +
      '<h2 id="vg-bienvenida-titulo">Bienvenido a ' +
      "ETLMaster</h2>" +
      "<p>Vamos a hacer una visita guiada para enseñarte el " +
      "programa paso a paso: traer tus datos tal como estén, " +
      "prepararlos sin programar, calcular lo que necesites y " +
      "montar tu cuadro de mando. Verás el flujo completo en " +
      "unos minutos y podrás saltarla cuando quieras con " +
      "«Ahora no».</p>" +
      '<div class="vg-row">' +
      '<button type="button" class="vg-tour-btn" ' +
      'id="vg-ahora-no">Ahora no</button>' +
      '<span class="vg-spacer"></span>' +
      '<button type="button" class="vg-tour-btn vg-primary" ' +
      'id="vg-empezar">Empezar la visita</button>' +
      "</div></div></div>" +
      '<div class="vg-overlay" id="vg-gracias" hidden>' +
      '<div class="vg-modal" role="dialog" aria-modal="true" ' +
      'aria-labelledby="vg-gracias-titulo">' +
      '<h2 id="vg-gracias-titulo">Gracias por recorrer ' +
      "ETLMaster</h2>" +
      "<p>Ya conoces el flujo completo y estás preparado para " +
      "empezar. Además, ETLMaster puede automatizar y programar " +
      "tu trabajo para que se haga solo. ¿Quieres que te lo " +
      "enseñemos ahora?</p>" +
      '<div class="vg-row">' +
      '<button type="button" class="vg-tour-btn" ' +
      'id="vg-terminar">Siguiente</button>' +
      '<button type="button" class="vg-tour-btn vg-primary" ' +
      'id="vg-ver-programar">Ver Programar</button>' +
      "</div></div></div>" +
      '<div class="vg-overlay" id="vg-mensaje" hidden>' +
      '<div class="vg-modal vg-wide" role="dialog" ' +
      'aria-modal="true" aria-labelledby="vg-mensaje-titulo">' +
      '<h2 id="vg-mensaje-titulo">Hecho por mí, todavía en ' +
      "pruebas</h2>" +
      "<p>Hola, soy Angel Kaifer. ETLMaster lo he creado yo " +
      "desde mi casa, como proyecto personal, sin una gran " +
      "empresa detrás, y todavía no se ha probado en entornos " +
      "reales de trabajo.</p>" +
      "<p>Pruébalo con una copia de tus datos y comprueba los " +
      "resultados antes de darlos por buenos. Si le ves " +
      "potencial para tu empresa, escríbeme a " +
      '<a href="mailto:kaifersolutions@gmail.com">' +
      "kaifersolutions@gmail.com</a>: estudiaré tu caso y veré " +
      "cómo adaptar y personalizar ETLMaster a tu forma de " +
      "trabajar.</p>" +
      '<table class="vg-limites">' +
      "<caption>Lo que hoy debes saber</caption>" +
      "<thead><tr>" +
      "<th>Límite actual</th>" +
      "<th>Qué significa para ti</th></tr></thead><tbody>" +
      "<tr><td>Sin probar en trabajo real</td>" +
      "<td>Úsalo primero con copias y revisa los " +
      "resultados.</td></tr>" +
      "<tr><td>Servidor para varias personas</td>" +
      "<td>Todavía no está listo para producción; cada equipo " +
      "usa su instalación y compartir es enviar el informe " +
      "terminado.</td></tr>" +
      "<tr><td>Bases de datos</td>" +
      "<td>Funcionamiento asegurado con PostgreSQL, MySQL, " +
      "MariaDB, SQLite, SQL Server, Oracle y Firebird.</td></tr>" +
      "<tr><td>Google Sheets</td>" +
      "<td>El acceso está en pruebas; escríbeme para incluir " +
      "tu correo entre los autorizados.</td></tr>" +
      "<tr><td>Banco de cálculo</td>" +
      "<td>Necesita R, que no viene incluido; en Ajustes " +
      "tienes la instalación guiada paso a paso.</td></tr>" +
      "<tr><td>Archivos muy grandes</td>" +
      "<td>Límite actual de 500.000 filas por carga; si tu " +
      "caso lo supera, cuéntamelo y lo estudiamos.</td></tr>" +
      "</tbody></table>" +
      '<div class="vg-row vg-fila-final">' +
      '<div class="vg-cuenta">' +
      '<span class="vg-muted" id="vg-cuenta-texto">Podrás ' +
      "empezar en</span>" +
      '<span class="vg-barra" aria-hidden="true">' +
      '<i id="vg-cuenta-barra"></i></span>' +
      '<span class="vg-seg" id="vg-cuenta-seg">' +
      SEGUNDOS_MENSAJE + " s</span></div>" +
      '<span class="vg-spacer"></span>' +
      '<button type="button" class="vg-tour-btn vg-primary" ' +
      'id="vg-cerrar" disabled>Entendido, empezar</button>' +
      "</div></div></div>";
    document.body.appendChild(raiz);
    document.body.classList.add("vg-en-curso");
    enlazar();
  }

  function porId(id) { return raiz.querySelector("#" + id); }

  function enlazar() {
    porId("vg-ahora-no").addEventListener("click", irAlMensaje);
    porId("vg-empezar").addEventListener("click", empezarVisita);
    porId("vg-siguiente").addEventListener("click", siguiente);
    porId("vg-atras").addEventListener("click", atras);
    porId("vg-saltar").addEventListener("click", irAlMensaje);
    porId("vg-terminar").addEventListener("click", () => {
      estadoVisita.viaProgramar = false;
      irAlPaso(PASO_AYUDA);
    });
    porId("vg-ver-programar").addEventListener("click", () => {
      estadoVisita.viaProgramar = true;
      irAlPaso(PRIMERO_PROGRAMAR);
    });
    porId("vg-cerrar").addEventListener("click", cerrarVisita);
    raiz.addEventListener("keydown", alTeclado);
    window.addEventListener("resize", alRedimensionar);
    window.addEventListener("scroll", colocar,
      { passive: true });
  }

  function alTeclado(evento) {
    if (evento.key === "Escape") {
      evento.preventDefault();
      evento.stopPropagation();
      if (estadoVisita.modo === "mensaje") {
        if (!porId("vg-cerrar").disabled) cerrarVisita();
      } else {
        irAlMensaje();
      }
      return;
    }
    if (evento.key === "Tab") {
      /* La visita manda en su Tab: ciclo completo entre sus
         paradas visibles (botones y el enlace del mensaje),
         tambien desde el titulo del paso, sin salir al fondo
         ni quedarse clavado en una parada. */
      const paradas = [...raiz.querySelectorAll(
        "button, a[href]")]
        .filter((parada) => !parada.disabled &&
          parada.offsetParent !== null);
      evento.preventDefault();
      if (!paradas.length) return;
      const i = paradas.indexOf(document.activeElement);
      const destino = i === -1
        ? (evento.shiftKey
          ? paradas[paradas.length - 1] : paradas[0])
        : paradas[(i + (evento.shiftKey ? -1 : 1) +
          paradas.length) % paradas.length];
      destino.focus();
      return;
    }
    if (estadoVisita.modo !== "paso") return;
    if (evento.key === "ArrowRight") siguiente();
    if (evento.key === "ArrowLeft" &&
        !porId("vg-atras").disabled) atras();
  }

  function siguiente() {
    if (estadoVisita.i === ULTIMO_PRINCIPAL) {
      estadoVisita.modo = "gracias";
      pintar();
    } else if (estadoVisita.i === PASO_AYUDA) {
      irAlMensaje();
    } else {
      irAlPaso(estadoVisita.i + 1);
    }
  }
  function atras() {
    if (estadoVisita.i === PRIMERO_PROGRAMAR) {
      estadoVisita.modo = "gracias";
      pintar();
    } else if (estadoVisita.i === PASO_AYUDA &&
        !estadoVisita.viaProgramar) {
      estadoVisita.modo = "gracias";
      pintar();
    } else if (estadoVisita.i > 0) {
      irAlPaso(estadoVisita.i - 1);
    }
  }
  function irAlPaso(i) {
    estadoVisita.modo = "paso";
    estadoVisita.i = i;
    pintar();
  }
  function irAlMensaje() {
    estadoVisita.modo = "mensaje";
    pintar();
  }

  /* Un elemento vale como zona si de verdad se ve: tiene caja,
     no está oculto y vive en la etapa visible (o en la cabecera).
     Así, lo que un proyecto concreto no tenga no rompe la visita:
     se resalta la zona equivalente siguiente de la lista. */
  function seVe(elemento) {
    if (!elemento || !document.contains(elemento)) return false;
    const caja = elemento.getBoundingClientRect();
    if (caja.width < 8 || caja.height < 8) return false;
    const estilo = window.getComputedStyle(elemento);
    return estilo.display !== "none" &&
      estilo.visibility !== "hidden";
  }
  function esMovil() {
    return window.matchMedia("(max-width: 860px)").matches;
  }
  /* En móvil algunas zonas enteras son más altas que el hueco
     libre sobre la tarjeta: se resalta su pieza real principal
     (la primera puerta, la fuente, la primera tarjeta del
     cuadro), que se ve entera sin que la tarjeta la tape. */
  function selectoresPaso(paso) {
    return esMovil() && paso.zonasMovil ? paso.zonasMovil : paso.zonas;
  }
  function unionPaso(paso) {
    return esMovil() && paso.unionMovil ? paso.unionMovil : paso.union;
  }
  function buscarZona(paso) {
    zonaUnionActual = null;
    const union = unionPaso(paso);
    if (union) {
      const elementos = union.map(
        (selector) => document.querySelector(selector));
      if (elementos.every(seVe)) {
        /* Un solo anillo que abarca las dos zonas reales: en
           4.1, las salidas arriba y la cabecera del banco
           debajo, diferenciadas dentro del mismo anillo. */
        zonaUnionActual = elementos;
        return elementos[0];
      }
    }
    for (const selector of selectoresPaso(paso)) {
      const elemento = document.querySelector(selector);
      if (seVe(elemento)) return elemento;
    }
    const seccion = document.querySelector("section.etapa.visible");
    return seVe(seccion) ? seccion : null;
  }
  function cajaZona() {
    const elementos = zonaUnionActual || [zonaActual];
    const cajas = elementos.map(
      (elemento) => elemento.getBoundingClientRect());
    const izquierda = Math.min(...cajas.map((c) => c.left));
    const arriba = Math.min(...cajas.map((c) => c.top));
    const derecha = Math.max(...cajas.map((c) => c.right));
    const abajo = Math.max(...cajas.map((c) => c.bottom));
    return { left: izquierda, top: arriba, right: derecha,
      bottom: abajo, width: derecha - izquierda,
      height: abajo - arriba };
  }

  /* Lo que este paso necesita desplegado o en otra vista, solo
     durante la visita: el detalle de Programar se abre con su
     contenido (no el resumen plegado) y en móvil Trabajo enseña
     el lienzo con sus nodos, no la lista. Al salir del paso o
     cerrar se deja como estaba. */
  function prepararPaso(paso) {
    for (const [detalle, estabaAbierto] of detallesAbiertos) {
      if ("#" + detalle.id !== paso.despliega) {
        if (!estabaAbierto) detalle.open = false;
        detallesAbiertos.delete(detalle);
      }
    }
    if (paso.despliega) {
      const detalle = document.querySelector(paso.despliega);
      if (detalle) {
        if (!detallesAbiertos.has(detalle)) {
          detallesAbiertos.set(detalle, Boolean(detalle.open));
        }
        detalle.open = true;
      }
    }
    if (paso.etapa === "trabajo" && esMovil() &&
        typeof cambiarVistaTrabajo === "function") {
      const botonLista = document.getElementById("boton-ver-lista");
      const enLista = Boolean(botonLista &&
        botonLista.getAttribute("aria-pressed") === "true");
      if (vistaTrabajoPrevia === null) vistaTrabajoPrevia = enLista;
      if (enLista) {
        cambiarVistaTrabajo(false);
        trabajoForzado = true;
      }
    }
  }
  function restaurarDetalles() {
    for (const [detalle, estabaAbierto] of detallesAbiertos) {
      if (!estabaAbierto) detalle.open = false;
    }
    detallesAbiertos.clear();
  }
  function alRedimensionar() {
    if (!raiz || !estadoVisita || estadoVisita.modo !== "paso") {
      colocar();
      return;
    }
    const paso = PASOS[estadoVisita.i];
    prepararPaso(paso);
    zonaActual = buscarZona(paso);
    desplazarAZona();
    colocar();
  }

  function pintar() {
    const turno = ++turnoPintado;
    temporizadoresZona.forEach(clearTimeout);
    temporizadoresZona = [];
    porId("vg-bienvenida").hidden =
      estadoVisita.modo !== "bienvenida";
    porId("vg-gracias").hidden = estadoVisita.modo !== "gracias";
    porId("vg-mensaje").hidden = estadoVisita.modo !== "mensaje";
    detenerCuenta();
    if (estadoVisita.modo === "paso") {
      const paso = PASOS[estadoVisita.i];
      /* La etapa real de este paso, con su carga de siempre.
         Ningún diálogo sobrevive al cambio (mostrarEtapa los
         cierra), y el asistente de protección del Dashboard
         espera a que la visita termine: nunca tapa la visita. */
      if (typeof mostrarEtapa === "function" &&
          estado.etapa !== paso.etapa) {
        mostrarEtapa(paso.etapa);
      }
      prepararPaso(paso);
      porId("vg-ring").hidden = false;
      porId("vg-card").hidden = false;
      porId("vg-meta").textContent = paso.extra
        ? paso.sec + " · Paso " + paso.id
        : paso.sec + " · Paso " + paso.id + " · " +
          (estadoVisita.i + 1) + " de " + PRINCIPALES +
          " principales";
      porId("vg-titulo").textContent = paso.title;
      porId("vg-texto").textContent = paso.text;
      const puntos = porId("vg-puntos");
      puntos.innerHTML = "";
      PASOS.filter((p) => p.sec === paso.sec).forEach((p) => {
        const punto = document.createElement("i");
        if (PASOS.indexOf(p) <= estadoVisita.i) {
          punto.className = "vg-on";
        }
        puntos.appendChild(punto);
      });
      porId("vg-atras").disabled = estadoVisita.i === 0;
      porId("vg-siguiente").textContent =
        estadoVisita.i === PASO_AYUDA ? "Terminar" : "Siguiente";
      porId("vg-titulo").focus({ preventScroll: true });
      esperarZona(paso, turno);
    } else if (estadoVisita.modo === "bienvenida") {
      zonaActual = null;
      zonaUnionActual = null;
      porId("vg-ring").hidden = true;
      porId("vg-card").hidden = true;
      porId("vg-empezar").focus();
    } else if (estadoVisita.modo === "gracias") {
      restaurarDetalles();
      zonaActual = null;
      zonaUnionActual = null;
      porId("vg-ring").hidden = true;
      porId("vg-card").hidden = true;
      porId("vg-ver-programar").focus();
    } else if (estadoVisita.modo === "mensaje") {
      restaurarDetalles();
      /* El mensaje final sale ya sobre Proyectos, como en la
         primera apertura, aunque se haya saltado la visita o
         se haya visto Programar: nunca encima de otra etapa. */
      if (typeof mostrarEtapa === "function" &&
          typeof estado !== "undefined" &&
          estado.etapa !== "proyectos") {
        mostrarEtapa("proyectos");
      }
      window.scrollTo({ top: 0, behavior: "auto" });
      zonaActual = null;
      zonaUnionActual = null;
      porId("vg-ring").hidden = true;
      porId("vg-card").hidden = true;
      marcarVista();
      empezarCuenta();
    }
  }

  /* Las etapas cargan sus datos al entrar: se espera con
     reintento acotado a que la zona principal exista y se vea.
     Si ese proyecto no la tiene, se resalta la zona equivalente
     de la misma etapa sin romper el recorrido. Y se recoloca un
     par de veces por si la pantalla termina de pintarse después. */
  function esperarZona(paso, turno) {
    const selectores = selectoresPaso(paso);
    const union = unionPaso(paso);
    const selectorPrincipal = union ? union[0] : selectores[0];
    const hayEquivalente = selectores.slice(1).some(
      (selector) => seVe(document.querySelector(selector))) ||
      Boolean(union && seVe(document.querySelector(union[1])));
    const limite = Date.now() + (hayEquivalente ? 700 : 2500);
    const intentar = () => {
      if (!raiz || turno !== turnoPintado ||
          estadoVisita.modo !== "paso") return;
      const principal = document.querySelector(selectorPrincipal);
      /* Contenedor presente pero vacío (el aviso de la última
         pasada sin aviso): no hay nada que esperar, se resalta
         ya la zona equivalente con contenido y la recolocación
         posterior cambiaría al aviso si llegara. */
      const principalVacio = Boolean(principal &&
        !seVe(principal) && !principal.textContent.trim() &&
        hayEquivalente);
      if (seVe(principal) || principalVacio ||
          Date.now() >= limite) {
        zonaActual = buscarZona(paso);
        desplazarAZona();
        colocar();
        [500, 1400].forEach((espera) => {
          temporizadoresZona.push(setTimeout(() => {
            if (!raiz || turno !== turnoPintado ||
                estadoVisita.modo !== "paso") return;
            const zona = buscarZona(paso);
            if (zona) {
              zonaActual = zona;
              desplazarAZona();
            }
            colocar();
          }, espera));
        });
        return;
      }
      temporizadoresZona.push(setTimeout(intentar, 120));
    };
    intentar();
  }

  /* Filas con desplazamiento lateral (las familias del banco,
     el lienzo de Trabajo): la zona puede vivir fuera de la
     ventana dentro de su fila; se desplaza la fila hasta ella
     para que el anillo caiga dentro de la pantalla. */
  function desplazarHorizontal(elemento) {
    let contenedor = elemento.parentElement;
    while (contenedor && contenedor !== document.body) {
      if (contenedor.scrollWidth > contenedor.clientWidth + 1) {
        const estilo = window.getComputedStyle(contenedor);
        if (estilo.overflowX === "auto" ||
            estilo.overflowX === "scroll") {
          const cajaContenedor =
            contenedor.getBoundingClientRect();
          const caja = elemento.getBoundingClientRect();
          if (caja.left < cajaContenedor.left + 8) {
            contenedor.scrollLeft -=
              cajaContenedor.left + 8 - caja.left;
          } else if (caja.right > cajaContenedor.right - 8) {
            contenedor.scrollLeft +=
              caja.right - (cajaContenedor.right - 8);
          }
        }
      }
      contenedor = contenedor.parentElement;
    }
  }

  /* La zona enfocada se ve entera: en escritorio centrada si
     cabe; en móvil, por encima de la tarjeta fija de abajo. Si
     la zona es más alta que el hueco libre, se alinea arriba. */
  function desplazarAZona() {
    if (!zonaActual) return;
    for (const elemento of zonaUnionActual || [zonaActual]) {
      desplazarHorizontal(elemento);
    }
    const caja = cajaZona();
    const movil = esMovil();
    const altoTarjeta = movil
      ? porId("vg-card").getBoundingClientRect().height + 24 : 0;
    const libre = window.innerHeight - altoTarjeta;
    const margen = movil ? 8 : 16;
    /* La cabecera del programa queda fija arriba: la zona se
       alinea debajo de ella, no escondida tras ella. */
    const cabecera = document.querySelector("header.barra");
    const techo = (cabecera
      ? Math.max(0, cabecera.getBoundingClientRect().bottom)
      : 0) + margen;
    if (caja.top >= techo && caja.bottom <= libre - margen) {
      return;
    }
    let destino;
    if (caja.height > libre - techo - margen) {
      destino = window.scrollY + caja.top - techo;
    } else {
      destino = window.scrollY + caja.top - techo -
        (libre - techo - caja.height) / 2;
    }
    window.scrollTo({ top: Math.max(0, destino),
      behavior: "auto" });
  }

  function acotar(valor, minimo, maximo) {
    return Math.max(minimo,
      Math.min(valor, Math.max(minimo, maximo)));
  }

  function colocar() {
    if (!raiz || !estadoVisita ||
        estadoVisita.modo !== "paso" || !zonaActual) return;
    if (!document.contains(zonaActual) ||
        (zonaUnionActual && zonaUnionActual.some(
          (elemento) => !document.contains(elemento)))) {
      zonaActual = buscarZona(PASOS[estadoVisita.i]);
      if (!zonaActual) return;
    }
    const anillo = porId("vg-ring");
    const tarjeta = porId("vg-card");
    const caja = cajaZona();
    const aire = 7;
    const x = caja.left - aire;
    const y = caja.top - aire;
    const ancho = caja.width + aire * 2;
    const alto = caja.height + aire * 2;
    anillo.style.left = x + "px";
    anillo.style.top = y + "px";
    anillo.style.width = ancho + "px";
    anillo.style.height = alto + "px";
    if (esMovil()) {
      /* En móvil la tarjeta va fija abajo (CSS) y la zona se
         desplaza para verse por encima de ella. */
      tarjeta.style.left = "";
      tarjeta.style.top = "";
      return;
    }
    const anchoTarjeta = tarjeta.offsetWidth;
    const altoTarjeta = tarjeta.offsetHeight;
    const anchoVentana = window.innerWidth;
    const altoVentana = window.innerHeight;
    const margen = 14;
    const hueco = 20;
    let izquierda;
    let arriba;
    if (x + ancho + hueco + anchoTarjeta <=
        anchoVentana - margen) {
      izquierda = x + ancho + hueco;
      arriba = acotar(y, margen,
        altoVentana - altoTarjeta - margen);
    } else if (x - hueco - anchoTarjeta >= margen) {
      izquierda = x - hueco - anchoTarjeta;
      arriba = acotar(y, margen,
        altoVentana - altoTarjeta - margen);
    } else if (y + alto + hueco + altoTarjeta <=
        altoVentana - margen) {
      izquierda = acotar(x, margen,
        anchoVentana - anchoTarjeta - margen);
      arriba = y + alto + hueco;
    } else if (y - hueco - altoTarjeta >= margen) {
      izquierda = acotar(x, margen,
        anchoVentana - anchoTarjeta - margen);
      arriba = y - hueco - altoTarjeta;
    } else {
      /* Zona grande que ocupa la pantalla: la tarjeta se ancla
         abajo a la derecha, sobre la propia zona. */
      izquierda = anchoVentana - anchoTarjeta - margen;
      arriba = altoVentana - altoTarjeta - margen;
    }
    tarjeta.style.left = izquierda + "px";
    tarjeta.style.top = arriba + "px";
  }

  function empezarCuenta() {
    const boton = porId("vg-cerrar");
    const segundos = porId("vg-cuenta-seg");
    const barra = porId("vg-cuenta-barra");
    const texto = porId("vg-cuenta-texto");
    let quedan = SEGUNDOS_MENSAJE;
    boton.disabled = true;
    texto.textContent = "Podrás empezar en";
    segundos.textContent = quedan + " s";
    barra.style.width = "0%";
    temporizador = setInterval(() => {
      quedan -= 1;
      barra.style.width =
        ((SEGUNDOS_MENSAJE - quedan) / SEGUNDOS_MENSAJE * 100) +
        "%";
      if (quedan <= 0) {
        detenerCuenta();
        segundos.textContent = "0 s";
        texto.textContent = "Ya puedes empezar.";
        boton.disabled = false;
        boton.focus();
      } else {
        segundos.textContent = quedan + " s";
      }
    }, 1000);
  }
  function detenerCuenta() {
    if (temporizador) {
      clearInterval(temporizador);
      temporizador = null;
    }
  }

  /* Borra del todo el ejemplo creado por la visita: ni en la
     papelera. Devuelve si se borró. */
  async function borrarEjemploDelTodo(id) {
    try {
      await api("/api/proyectos/" + encodeURIComponent(id),
        { method: "DELETE" });
      await apiJson("/api/proyectos/" + encodeURIComponent(id) +
        "/purgar", "POST", {});
      return true;
    } catch (error) { return false; }
  }

  /* Sin proyecto activo, la visita crea y abre el de ejemplo
     para que cada etapa enseñe datos de verdad. Con proyecto
     activo no se crea ni se cambia nada: se recorre el suyo. */
  async function prepararProyecto() {
    if (typeof estado === "undefined" || estado.proyectoId) return;
    try {
      const ejemplo = await apiJson(
        "/api/proyectos/ejemplo", "POST", {});
      ejemploCreadoId = ejemplo.id;
      if (!raiz) {
        /* La visita se cerró mientras el ejemplo se creaba:
           se borra del todo, no queda ninguno detrás. */
        await borrarEjemploDelTodo(ejemploCreadoId);
        ejemploCreadoId = null;
        return;
      }
      await abrirProyecto(ejemplo.id);
    } catch (error) {
      /* Sin ejemplo la visita sigue sobre Proyectos y cada paso
         resalta la zona equivalente que exista. */
    }
  }

  /* «Empezar la visita» sigue al paso 1.1. El ejemplo se crea
     ahora, no en la bienvenida: con «Ahora no» no se crea
     ningún proyecto. La tarjeta del 1.1 ya se ve mientras
     el ejemplo se crea y abre; si en esa espera se salta al
     mensaje final, no se repinta el paso ni se reinicia la
     cuenta, y el ejemplo creado se borra al cerrar. */
  async function empezarVisita() {
    estadoVisita.modo = "paso";
    estadoVisita.i = 0;
    porId("vg-bienvenida").hidden = true;
    porId("vg-card").hidden = false;
    porId("vg-meta").textContent = PASOS[0].sec + " · Paso " +
      PASOS[0].id + " · 1 de " + PRINCIPALES + " principales";
    porId("vg-titulo").textContent = PASOS[0].title;
    porId("vg-texto").textContent = PASOS[0].text;
    porId("vg-titulo").focus({ preventScroll: true });
    await prepararProyecto();
    if (!raiz || estadoVisita.modo !== "paso") return;
    pintar();
  }

  function abrirVisitaGuiada(quien) {
    if (raiz) return;
    quienAbrio = quien || document.activeElement;
    estadoVisita = { modo: "bienvenida", i: 0,
      viaProgramar: false };
    construir();
    pintar();
  }

  async function cerrarVisita() {
    if (cerrando) return;
    cerrando = true;
    detenerCuenta();
    /* Ningún ejemplo queda creado: se borra solo el que creó
       esta visita, antes de enseñar Proyectos. Si el borrado
       falla se reintenta una vez; la ventana no se cierra
       dejando el ejemplo detrás. */
    if (ejemploCreadoId) {
      const boton = porId("vg-cerrar");
      if (boton) boton.disabled = true;
      let borrado = false;
      for (let intento = 0; intento < 2 && !borrado; intento++) {
        borrado = await borrarEjemploDelTodo(ejemploCreadoId);
      }
      if (!borrado) {
        cerrando = false;
        if (boton) boton.disabled = false;
        empezarCuenta();
        return;
      }
      if (typeof estado !== "undefined" &&
          estado.proyectoId === ejemploCreadoId &&
          typeof soltarProyectoActivo === "function") {
        soltarProyectoActivo();
      }
      ejemploCreadoId = null;
    }
    turnoPintado += 1;
    temporizadoresZona.forEach(clearTimeout);
    temporizadoresZona = [];
    window.removeEventListener("resize", alRedimensionar);
    window.removeEventListener("scroll", colocar);
    if (raiz) raiz.remove();
    document.body.classList.remove("vg-en-curso");
    raiz = null;
    estadoVisita = null;
    zonaActual = null;
    zonaUnionActual = null;
    /* Lo desplegado o cambiado solo para la visita, como estaba:
       detalles de Programar y vista de Trabajo en móvil. */
    restaurarDetalles();
    if (trabajoForzado && vistaTrabajoPrevia &&
        typeof cambiarVistaTrabajo === "function") {
      cambiarVistaTrabajo(true);
    }
    trabajoForzado = false;
    vistaTrabajoPrevia = null;
    /* Se queda en Proyectos, como en la primera apertura,
       también si se saltó la visita o se vio Programar. El
       ejemplo de la visita ya no existe; un proyecto que ya
       hubiera sigue siendo el mismo. */
    if (typeof mostrarEtapa === "function" &&
        typeof estado !== "undefined" &&
        estado.etapa !== "proyectos") {
      mostrarEtapa("proyectos");
    }
    window.scrollTo({ top: 0, behavior: "auto" });
    if (typeof cargarProyectos === "function") {
      try { await cargarProyectos(); } catch (error) {}
    }
    if (typeof pintarFranja === "function") pintarFranja();
    cerrando = false;
    document.dispatchEvent(
      new CustomEvent("etlmaster-visita-terminada"));
    if (quienAbrio && quienAbrio.focus &&
        document.contains(quienAbrio)) {
      quienAbrio.focus({ preventScroll: true });
    }
    quienAbrio = null;
  }

  window.abrirVisitaGuiada = abrirVisitaGuiada;
  window.visitaGuiadaAbierta = visitaGuiadaAbierta;

  const botonRepetir =
    document.getElementById("repetir-visita-guiada");
  if (botonRepetir) {
    botonRepetir.addEventListener("click", () => {
      abrirVisitaGuiada(botonRepetir);
    });
  }

  /* Primera vez en estos datos: sale sola, pero esperando a
     que el programa termine de arrancar y enseñe su primera
     etapa, para no pelearse con el arranque ni crear el
     ejemplo a medias. Si la consulta falla (sin sesión en
     modo servidor, por ejemplo) no se enseña a ciegas: al
     entrar, la página se recarga y se vuelve a preguntar. */
  visitaVistaEnDatos().then((vista) => {
    if (vista) return;
    let intentos = 0;
    const esperarArranque = setInterval(() => {
      intentos += 1;
      if (document.body.dataset.etapa || intentos >= 50) {
        clearInterval(esperarArranque);
        abrirVisitaGuiada(null);
      }
    }, 200);
  }).catch(() => { /* Sin respuesta no se enseña a ciegas. */ });
})();
