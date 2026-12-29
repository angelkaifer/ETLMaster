/* Iconos de la paleta del banco: banda tintada de familia y disco
   sólido centrado con icono blanco representativo por pieza, como
   en Trabajo. Sin letras sueltas. */
const COLOR_FAMILIA_BANCO = {
  "Entrada de la mesa": "#0e9594",
  "Resumir": "#1d6fb8",
  "Detectar": "#c77400",
  "Relacionar": "#1a936f",
  "Prever": "#0284c7",
  "Comparar": "#c85a10",
  "Segmentar": "#0f766e",
  "Texto y fechas": "#a16207",
  "Gráficos y texto": "#0891b2",
  "Salida": "#15803d",
  "Avanzado": "#92400e",
};
const ICONO_PIEZA_BANCO = {
  elegir_tabla: '<rect x="3.5" y="5" width="17" height="14" rx="2"/><path d="M3.5 10h17M9.5 10v9M15.5 10v9"/>',
  agrupar_resumir: '<path d="M4 5h16M6 5v5M12 5v5M18 5v5"/><rect x="7" y="13" width="10" height="7" rx="2"/><path d="M10 16.5h4"/>',
  descriptivos: '<path d="M4 20V9M9.5 20V5M15 20v-8M20 20V7"/><path d="M3 20h18"/>',
  frecuencias: '<circle cx="12" cy="12" r="8"/><path d="M12 12V4M12 12l6 4.5"/>',
  repartir_total: '<path d="M12 3.5v17M5 8l7-4.5L19 8M5 8v8M19 8v8M3.5 20.5h17"/>',
  consumo_entre_lecturas: '<path d="M4 19a9 9 0 1 1 16 0"/><path d="M12 15l4.5-5.5"/><circle cx="12" cy="15" r="1.6"/>',
  coste_receta_producto: '<path d="M6 3.5h12l-1 17H7Z"/><path d="M9 8h6M9.5 12h5M10 16h4"/>',
  necesidades_fabricar_comprar: '<path d="M4 20V10l5 3V10l5 3V6h6v14Z"/><path d="M3 20h18"/>',
  organigrama_categorias: '<rect x="9" y="3.5" width="6" height="5" rx="1.5"/><rect x="3" y="15.5" width="6" height="5" rx="1.5"/><rect x="15" y="15.5" width="6" height="5" rx="1.5"/><path d="M12 8.5v3.5M6 15.5v-1.8h12v1.8"/>',
  ranking_top_n: '<path d="M7 4h10v5a5 5 0 0 1-10 0Z"/><path d="M7 5.5H4a3 3 0 0 0 3.2 3.4M17 5.5h3a3 3 0 0 1-3.2 3.4M12 14v3M8.5 20.5h7M12 17v3.5"/>',
  pca: '<path d="M4 20L20 4"/><circle cx="7" cy="15" r="1.6"/><circle cx="11" cy="12" r="1.6"/><circle cx="15" cy="9" r="1.6"/><path d="M7 15l2 2M15 9l-2-2"/>',
  meta_analisis: '<rect x="3.5" y="4" width="7" height="7" rx="1.5"/><rect x="13.5" y="4" width="7" height="7" rx="1.5"/><rect x="8.5" y="14" width="7" height="7" rx="1.5"/><path d="M7 11v1.5h10V11M12 12.5V14"/>',
  variante_binomial: '<circle cx="8" cy="8" r="4.5"/><path d="M5.5 8h5M8 5.5v5"/><path d="M14 16.5h7M17.5 13v7"/>',
  variante_intervalo_proporcion: '<path d="M3.5 12h17M6 8.5v7M18 8.5v7"/><circle cx="12" cy="12" r="2"/>',
  comodin_factorial: '<circle cx="7" cy="7" r="2.6"/><circle cx="17" cy="7" r="2.6"/><circle cx="12" cy="17" r="2.6"/><path d="M9.2 8.8l1.6 5M14.8 8.8l-1.6 5M9.6 7h4.8"/>',
  buscar_parecidos: '<circle cx="10.5" cy="10.5" r="6.5"/><path d="m15.5 15.5 5 5"/><circle cx="8.2" cy="9" r="1.2" fill="currentColor" stroke="none"/><circle cx="12.8" cy="9" r="1.2" fill="currentColor" stroke="none"/><path d="M8.2 13.2a3.4 3.4 0 0 0 4.6 0"/>',
  historico_cambios: '<path d="M4 12a8 8 0 1 1 2.3 5.6"/><path d="M4 20v-4.5h4.5"/><path d="M12 8v4.5l3 2"/>',
  detectar_solapes: '<circle cx="9" cy="12" r="6"/><circle cx="15" cy="12" r="6"/>',
  duplicados_estadisticos: '<rect x="4" y="7" width="12" height="13" rx="2"/><path d="M8 7V5.5A1.5 1.5 0 0 1 9.5 4H19a1.5 1.5 0 0 1 1.5 1.5V17"/>',
  huecos_ausencia: '<rect x="4" y="4" width="16" height="16" rx="2"/><path d="M4 9.3h16M4 14.7h16M9.3 4v16M14.7 4v16" stroke-dasharray="2.2 2.2"/>',
  cambios_bruscos: '<path d="M3.5 16h5l2-9 3.5 11 2.5-6h4"/>',
  control_proceso: '<path d="M3.5 6h17M3.5 18h17" stroke-dasharray="2.6 2.6"/><path d="M3.5 13l4-3 4 4 4-5 5 3"/>',
  benford: '<path d="M4 20V11M8.5 20V7M13 20v-9M17.5 20v-6M21 20v-4"/><path d="M3 20h18"/>',
  muestra_auditoria: '<rect x="5" y="3.5" width="14" height="17" rx="2"/><path d="M9 3.5a3 3 0 0 1 6 0"/><path d="m9 13.5 2.2 2.2L15.5 11"/>',
  contingencia: '<rect x="4" y="4" width="16" height="16" rx="2"/><path d="M4 12h16M12 4v16"/><circle cx="8" cy="8" r="1.3" fill="currentColor" stroke="none"/><circle cx="16" cy="16" r="1.3" fill="currentColor" stroke="none"/>',
  correlacion: '<path d="M3.5 4v16.5h17"/><circle cx="7" cy="16" r="1.5" fill="currentColor" stroke="none"/><circle cx="11" cy="12" r="1.5" fill="currentColor" stroke="none"/><circle cx="15" cy="9" r="1.5" fill="currentColor" stroke="none"/><circle cx="18.5" cy="6.5" r="1.5" fill="currentColor" stroke="none"/>',
  regresion: '<path d="M3.5 4v16.5h17"/><path d="M5 17.5 19 6"/><circle cx="8" cy="13" r="1.4" fill="currentColor" stroke="none"/><circle cx="13" cy="12.5" r="1.4" fill="currentColor" stroke="none"/><circle cx="16.5" cy="8" r="1.4" fill="currentColor" stroke="none"/>',
  mediacion: '<circle cx="5" cy="12" r="3"/><circle cx="12" cy="6" r="3"/><circle cx="19" cy="12" r="3"/><path d="M7.2 9.8 9.8 7.6M14.2 7.6l2.6 2.2M8 12h8"/>',
  red_relaciones: '<circle cx="6" cy="6" r="2.6"/><circle cx="18" cy="7" r="2.6"/><circle cx="9" cy="17" r="2.6"/><circle cx="18" cy="17.5" r="2.6"/><path d="M8.4 7l7 .4M7.2 8.4 8.4 14.6M11.6 16.4l3.9.8M17 9.6l.7 5.3M8.2 7.8l7.6 7.4"/>',
  variante_logistica: '<path d="M3.5 19.5c6 0 5-15 9-15 3.4 0 2.6 6.5 8 6.5"/><path d="M3.5 20.5h17M3.5 4.5h17" stroke-dasharray="2.4 2.4"/>',
  variante_poisson: '<path d="M4 20V14M8 20V8M12 20V5.5M16 20V9.5M20 20v-5"/><path d="M3 20h18"/>',
  variante_moderacion: '<path d="M4 19 11 6M13 19l7-13"/><path d="M3 20.5h18"/>',
  curva_roc: '<path d="M4 4v16h16"/><path d="M4 20 20 4" stroke-dasharray="2.6 2.6"/><path d="M4 20c1-9 6-15 16-16"/>',
  serie_temporal: '<path d="M3.5 18.5 8 12l4 3 4.5-7"/><path d="M14 8h2.8v2.8" stroke-dasharray="0"/><path d="M17.5 5.5l3 3M20.5 5.5v3h-3"/>',
  acumulado_media_movil: '<path d="M3.5 19c4 0 5-3 8-3s4-5 9-5"/><path d="M3.5 14.5c4.5 1.5 12.5 1.5 17-1.5" stroke-dasharray="2.6 2.6"/>',
  arbol_decision: '<rect x="9" y="3.5" width="6" height="5" rx="1.5"/><rect x="3" y="15.5" width="6" height="5" rx="1.5"/><rect x="15" y="15.5" width="6" height="5" rx="1.5"/><path d="M12 8.5V12M6 15.5V12h12v3.5"/><path d="m10.8 5.2 1.2 1.2 1.2-1.2"/>',
  supervivencia: '<path d="M3.5 5.5h6v5h5v5h6"/><path d="M3.5 20.5h17"/>',
  variante_random_forest: '<path d="M7 20v-6M7 14 4.5 9.5M7 14l2.5-4.5M7 9.5 5 5.5M7 9.5l2-4"/><path d="M16.5 20v-7M16.5 13l-3-5M16.5 13l3-5M16.5 8l-2-4M16.5 8l2-4"/>',
  variante_arima: '<path d="M3.5 15c2.5-6 5 3 7.5-3s4.5 2 6.5-1"/><path d="M17.5 11l3-3.5M20.5 7.5v3h-3"/>',
  comparar_grupos: '<path d="M12 4v13"/><path d="M5 6.5h14"/><path d="M5.5 6.5 3 11.5M5.5 6.5 8 11.5"/><path d="M2.8 11.5a2.9 2.9 0 0 0 5.4 0"/><path d="M18.5 6.5 16 11.5M18.5 6.5 21 11.5"/><path d="M15.8 11.5a2.9 2.9 0 0 0 5.4 0"/><path d="M8 20.5h8"/><circle cx="12" cy="4" r="1.4" fill="currentColor" stroke="none"/>',
  comparar_cantidades: '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="4.8"/><circle cx="12" cy="12" r="1.7" fill="currentColor" stroke="none"/>',
  mixtos: '<rect x="3" y="4.5" width="18" height="15" rx="2.5"/><rect x="6" y="8" width="7" height="8" rx="1.8"/><rect x="15" y="8" width="3.6" height="8" rx="1.4"/>',
  mide_bien: '<path d="M4 6.5l1.8 1.8L9.5 4.6"/><path d="M12.5 6.5H20"/><path d="M4 13.5l1.8 1.8 3.7-3.7"/><path d="M12.5 13.5H20"/><path d="M4 20l1.8 1.8 3.7-3.7"/><path d="M12.5 20H20"/>',
  variante_anova: '<path d="M3.5 4v16.5h17"/><path d="M7 20.5v-6M11.5 20.5V9M16 20.5v-9.5M20 20.5V6.5"/>',
  variante_pareadas: '<circle cx="6" cy="16.5" r="3.2"/><circle cx="18" cy="7.5" r="3.2"/><path d="M8.6 13.8Q14 8.6 15.4 9.2"/><path d="M13.2 8.6l2.4.5-.7 2.3"/>',
  variante_una_muestra: '<path d="M7 21V4"/><path d="M7 4.5h9.5l-2.6 3.4 2.6 3.4H7"/><path d="M3 21h18" stroke-dasharray="2.6 2.6"/>',
  variante_tost: '<path d="M7 3.5H4.5v17H7"/><path d="M17 3.5h2.5v17H17"/><path d="M8 9.5c1.6-1.5 3.2 1.5 4.8 0s3-1.2 3.2 0"/><path d="M8 14.5c1.6-1.5 3.2 1.5 4.8 0s3-1.2 3.2 0"/>',
  variante_ancova: '<path d="M3.5 20.5h17"/><path d="M6.5 20.5v-5M11 20.5V11M15.5 20.5v-7M20 20.5V8.5"/><path d="M4.5 13.5 19.5 5"/>',
  variante_manova: '<path d="M12 3.5 20 9l-3 10H7L4 9Z"/><path d="M12 8.2 16.2 11l-1.6 5h-5.2L7.8 11Z"/><circle cx="12" cy="12.8" r="1.4" fill="currentColor" stroke="none"/>',
  variante_icc: '<circle cx="7" cy="8" r="3.2"/><path d="M2.8 20a4.4 4.4 0 0 1 8.4 0"/><circle cx="17" cy="8" r="3.2"/><path d="M12.8 20a4.4 4.4 0 0 1 8.4 0"/>',
  variante_bland_altman: '<path d="M3.5 4v16.5h17"/><path d="M3.5 11h17" stroke-dasharray="2.6 2.6"/><circle cx="7" cy="8" r="1.5" fill="currentColor" stroke="none"/><circle cx="10.5" cy="14" r="1.5" fill="currentColor" stroke="none"/><circle cx="14" cy="9.5" r="1.5" fill="currentColor" stroke="none"/><circle cx="18" cy="13" r="1.5" fill="currentColor" stroke="none"/>',
  variante_ab: '<path d="M3 5h7.5L8 10v5l-2.5 1.8V10Z"/><path d="M13.5 5H21l-2.5 5v5L16 16.8V10Z"/>',
  variante_mcnemar: '<circle cx="10.5" cy="13.5" r="7.5"/><path d="M10.5 13.5V6"/><path d="M10.5 13.5l5.6-4.9"/><path d="M16.8 3.8a7.5 7.5 0 0 1 3.4 3.4l-3.4 2.4Z"/>',
  variante_potencia: '<circle cx="10.5" cy="10.5" r="6.8"/><path d="m15.6 15.6 5 5"/><circle cx="8" cy="9" r="1.3" fill="currentColor" stroke="none"/><circle cx="13" cy="9" r="1.3" fill="currentColor" stroke="none"/><circle cx="10.5" cy="13" r="1.3" fill="currentColor" stroke="none"/>',
  comodin_bayes: '<path d="M3 19.5h18"/><path d="M3.5 19c4.5 0 5-12.5 8.5-12.5S16.5 19 20.5 19"/><path d="M12 6.5v13" stroke-dasharray="2.4 2.4"/>',
  segmentar_por_valor: '<path d="M4 5h16M6.5 10h11M9 15h6M11 20h2"/>',
  segmentar_por_comportamiento: '<path d="M3.5 16c3-7 6 2 9-4 2-4 5-3 8-6"/><circle cx="6" cy="18" r="1.5" fill="currentColor" stroke="none"/><circle cx="12" cy="18" r="1.5" fill="currentColor" stroke="none"/><circle cx="18" cy="18" r="1.5" fill="currentColor" stroke="none"/>',
  clustering: '<circle cx="7" cy="8" r="3.4"/><circle cx="16.5" cy="7" r="2.8"/><circle cx="12" cy="16.5" r="3.6"/><circle cx="7" cy="8" r="1.2" fill="currentColor" stroke="none"/><circle cx="16.5" cy="7" r="1" fill="currentColor" stroke="none"/><circle cx="12" cy="16.5" r="1.2" fill="currentColor" stroke="none"/>',
  palabras_repetidas: '<path d="M4 6h13M4 10.5h9M4 15h13M4 19.5h7"/><path d="M17.5 15.5a2.8 2.8 0 1 1 2.8 2.8"/>',
  calcular_fechas: '<rect x="3.5" y="5" width="17" height="15.5" rx="2"/><path d="M3.5 10h17M8 3v4M16 3v4"/><path d="M8 15h3M13 15h3M8 18h3"/>',
  vencimientos_caducidades: '<circle cx="12" cy="13" r="7.5"/><path d="M12 9.5V13l2.8 2M9.5 3h5M12 3v2.5"/>',
  extraer_patrones: '<path d="M8 4 5 20M16 4l3 16M4.5 9h15M4 15h15"/>',
  grafico_investigacion: '<path d="M3.5 4v16.5h17"/><circle cx="8" cy="9" r="1.5" fill="currentColor" stroke="none"/><circle cx="12" cy="13" r="1.5" fill="currentColor" stroke="none"/><circle cx="17" cy="16.5" r="1.5" fill="currentColor" stroke="none"/><path d="M5 7l13 11" stroke-dasharray="2.6 2.6"/>',
  grafico: '<path d="M3.5 4v16.5h17"/><path d="M7.5 20.5v-7M12.5 20.5V8M17.5 20.5V12"/>',
  texto_huecos: '<path d="M5 4h14v16H5Z"/><path d="M8.5 8.5h7M8.5 12.5h4M8.5 16.5h7"/>',
  comodin_mapa: '<path d="M9 4 3.5 6v14L9 18l6 2 5.5-2V4L15 6Z"/><path d="M9 4v14M15 6v14"/><circle cx="12" cy="11" r="1.8"/>',
  salida_dashboard: '<rect x="3.5" y="4.5" width="17" height="12" rx="2"/><path d="M7 13.5v-3M11 13.5V8M15 13.5v-4.5"/><path d="M9 20.5h6M12 16.5v4"/>',
  mi_codigo_r: '<path d="m8.5 7-4.5 5 4.5 5M15.5 7l4.5 5-4.5 5M13.5 4.5l-3 15"/>',
};
function bandaYDiscoPiezaBanco(pieza) {
  const color = COLOR_FAMILIA_BANCO[pieza.familia] || "#0b6e7a";
  const interior = ICONO_PIEZA_BANCO[pieza.id] ||
    '<circle cx="12" cy="12" r="7.5"/><path d="M12 8v5M12 16.2v.3"/>';
  return '<span class="banco-banda" style="--familia:' + color + '">' +
    '<span class="banco-disco" aria-hidden="true">' +
    '<svg viewBox="0 0 24 24" fill="none" ' +
    'stroke="currentColor" stroke-width="1.9" stroke-linecap="round" ' +
    'stroke-linejoin="round">' + interior + "</svg></span>" +
    '<span class="banco-familia-nombre">' +
    escapar(pieza.familia || "") + "</span></span>";
}
