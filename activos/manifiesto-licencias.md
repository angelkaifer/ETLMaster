# Manifiesto de licencias de activos

Cada activo versionado (marca, iconos, fuentes, datos semilla) declara aquí su origen y su licencia.
La huella SHA-256 de cada archivo está en `manifiesto-huellas.md`.

## Código y marca propios

- Marca ETLMaster (`etlmaster-*.svg`, `etlmaster-favicon-*.png`): logotipo oficial
  del producto, con la letra en trazos Manrope. Detalle y huellas en
  `MANIFIESTO-MARCA.json`.

## Bibliotecas de terceros

- `echarts.min.js`: Apache ECharts 5.6.0, licencia Apache-2.0
  (`LICENCIA-ECHARTS.txt`, `NOTICE-ECHARTS.txt`); incluye D3, licencia BSD
  (`LICENCIA-D3.txt`). Origen y huella en `MANIFIESTO-VENDOR.json`.
- `gridstack-all.js` y `gridstack.min.css`: GridStack 12.3.3, licencia MIT
  (`LICENCIA-GRIDSTACK.txt`). Origen y huellas en `MANIFIESTO-VENDOR.json`.

## Fuentes

- `inter-variable.woff2`: Inter Variable, subconjunto latino, licencia OFL-1.1
  (`LICENCIA-INTER.txt`).
- `fuente-documento-png.bin`: atlas de glifos derivado de DejaVu Sans y DejaVu
  Sans Bold, licencia Bitstream Vera con los cambios DejaVu en dominio público
  (`LICENCIA-DEJAVU.txt`). Origen y huella en `MANIFIESTO-VENDOR.json`.

## Iconos de formatos

- `iconos-formatos/*.svg`: conjunto vscode-icons 13.0.0, licencia CC BY-SA 4.0,
  sin modificar (`LICENCIA-ICONOS-FORMATOS.txt`). Detalle por archivo en
  `MANIFIESTO-ICONOS-FORMATOS.json`; los iconos de marca se usan solo para
  identificar el formato que la persona carga o descarga.

## Límites administrativos de España

- `geo-espana/`: obra derivada de «AU Unidades administrativas» del Instituto
  Geográfico Nacional (IGN), licencia CC BY 4.0. Atribución obligatoria visible
  junto al mapa: «Obra derivada de AU Unidades administrativas 2026 CC-BY 4.0
  ign.es». Fuente, proceso, conteos y huellas en `geo-espana/manifiesto.json` y
  `geo-espana/README.md`. Geometrías simplificadas: no aptas para medición,
  catastro ni delimitación jurídica.
