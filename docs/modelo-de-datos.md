# Modelo de datos

Cómo guardo la información por dentro. La base de datos es SQLite por defecto, un archivo local, y puede ser PostgreSQL con la variable `ETLMASTER_DATABASE_URL`; las tablas son las mismas en ambos casos.

Dos ideas mandan en el diseño:

- **El flujo se guarda en tablas normalizadas**, una fila por nodo y una por conexión, nunca como un único documento JSON. Así cada pieza se puede consultar, validar y migrar por separado.
- **JSON solo donde el contenido es libre por naturaleza**: los parámetros de un nodo, porque cada acción pide los suyos; el esquema de una salida; las columnas detectadas de una fuente; y los datos de cada fila cargada, cuyas columnas dependen del archivo que subiste.

Las fechas se guardan como texto ISO en UTC y se muestran en hora de negocio, Europe/Madrid. Los identificadores son texto único generado por la aplicación, salvo donde se indica autoincremental.

## Tablas

### proyectos

Cada proyecto es un espacio de trabajo independiente: sus fuentes, su lienzo, sus salidas y sus informes no se mezclan con los de otro.

| Columna | Tipo | Qué es |
| --- | --- | --- |
| id | texto, clave primaria | Identificador del proyecto. |
| nombre | texto | Nombre visible, por ejemplo «Cierre mensual». |
| creado_en | texto ISO UTC | Cuándo se creó. |

### fuentes

Una fuente es un archivo que trajiste a un proyecto. Guarda su identidad y el esquema detectado, pero no las filas: esas viven en las cargas.

| Columna | Tipo | Qué es |
| --- | --- | --- |
| id | texto, clave primaria | Identificador de la fuente. |
| proyecto_id | texto, clave ajena | Proyecto al que pertenece. |
| nombre | texto | Nombre del archivo, por ejemplo clientes.csv. Único dentro del proyecto. |
| tipo_archivo | texto | Formato de la fuente. |
| huella_sha256 | texto | Huella del contenido; detecta el mismo archivo subido con otro nombre. |
| columnas_json | JSON | Columnas detectadas: nombre y tipo de cada una. |
| creado_en | texto ISO UTC | Cuándo se subió por primera vez. |

### cargas

Cada vez que una fuente se carga, la primera subida y cada recarga, queda una carga en su historial. La carga vigente es la más reciente; las anteriores se conservan y no se borran al recargar.

| Columna | Tipo | Qué es |
| --- | --- | --- |
| id | texto, clave primaria | Identificador de la carga. |
| fuente_id | texto, clave ajena | Fuente cargada. |
| fecha | texto ISO UTC | Cuándo se hizo esta carga. |
| num_filas | entero | Filas que trajo el archivo. |
| aviso_total | entero | Valores que no encajan con el tipo detectado de su columna. Es un aviso, no un error: las filas se guardan igual, en bruto. |

### filas_cargadas

Las filas de cada carga, tal cual llegaron: sin recortar espacios, sin convertir tipos y sin descartar ninguna. La corrección ocurre después, en el lienzo.

| Columna | Tipo | Qué es |
| --- | --- | --- |
| id | entero autoincremental, clave primaria | Identificador de la fila guardada. |
| carga_id | texto, clave ajena | Carga a la que pertenece. |
| orden | entero | Posición de la fila en el archivo original. |
| datos_json | JSON | La fila como objeto columna y valor en bruto. |

### nodos

Los nodos del lienzo de un proyecto. Hay tres tipos: fuente, que trae los datos de una fuente; acción, limpieza, unión u operación; y salida, la tabla resultado. Si pones nombre a un nodo, la tarjeta del lienzo enseña el tuyo.

| Columna | Tipo | Qué es |
| --- | --- | --- |
| id | texto, clave primaria | Identificador del nodo. |
| proyecto_id | texto, clave ajena | Proyecto del lienzo. |
| tipo | texto | fuente, acción o salida. |
| accion | texto, puede ser nulo | Acción del catálogo si el tipo es acción; nulo en los demás. |
| fuente_id | texto, clave ajena, puede ser nulo | Fuente que alimenta el nodo si el tipo es fuente; nulo en los demás. |
| nombre | texto | Nombre visible en el lienzo. En las salidas es único dentro del proyecto. |
| parametros_json | JSON | Parámetros de la acción, según su esquema. |
| x, y | número | Posición del nodo en el lienzo. |

### conexiones

Las flechas del lienzo. Cada conexión lleva la salida correcta, las filas buenas, o la salida de error, las filas que no pasan filtros o validaciones, de un nodo a una entrada de otro. Al conectar un mismo nodo a dos salidas distintas eliges si duplica o reparte; por defecto, copia. Repartir va por turnos: fila 1 a la primera salida, fila 2 a la segunda, fila 3 a la primera. Las acciones de unión tienen dos entradas: la principal y la secundaria.

| Columna | Tipo | Qué es |
| --- | --- | --- |
| id | texto, clave primaria | Identificador de la conexión. |
| proyecto_id | texto, clave ajena | Proyecto del lienzo. |
| origen_id | texto, clave ajena | Nodo del que sale. |
| destino_id | texto, clave ajena | Nodo al que entra. |
| salida | texto | correcta o error. |
| puerto | entero | Entrada del destino: principal o secundaria. |

### salidas

La tabla resultado de cada nodo de salida, con su esquema guardado para poder mostrarlo y usarlo sin ejecutar el flujo. Las filas resultado no se guardan: se calculan ejecutando el flujo, así siempre reflejan los datos y las acciones actuales.

| Columna | Tipo | Qué es |
| --- | --- | --- |
| id | texto, clave primaria | Identificador de la salida. |
| proyecto_id | texto, clave ajena | Proyecto al que pertenece. |
| nodo_id | texto | Nodo de salida del lienzo que la produce. |
| nombre | texto | Nombre visible de la tabla resultado. |
| esquema_json | JSON | Columnas y tipos resultantes. Se refresca al guardar el flujo. |

### informes

Un elemento del Dashboard sobre una salida. No guarda su tabla: se calcula al momento cada vez que se ve el Dashboard, para que siempre esté al día. El esquema se versiona con migraciones: la aplicación migra al arrancar conservando los datos.

| Columna | Tipo | Qué es |
| --- | --- | --- |
| id | texto, clave primaria | Identificador del informe. |
| proyecto_id | texto, clave ajena | Proyecto del Dashboard. |
| salida_id | texto, clave ajena | Salida sobre la que se calcula. |
| nombre | texto | Nombre visible en el Dashboard. |
| agrupar_json | JSON | Campos de agrupación. |
| medida | texto | Medida calculada. |
| campo_medida | texto, puede ser nulo | Campo medido; nulo solo si la medida es contar. |
| creado_en | texto ISO UTC | Cuándo se añadió al Dashboard. |
| tipo | texto | Tipo de elemento. |
| parametros_json | JSON | Parámetros extra del elemento. |

### copias_informe

Al exportar un informe, su tabla se congela en una copia con fecha y destino: es la constancia de lo que se entregó, aunque después cambien los datos o el flujo.

| Columna | Tipo | Qué es |
| --- | --- | --- |
| id | texto, clave primaria | Identificador de la copia. |
| informe_id | texto, clave ajena | Informe exportado. |
| fecha | texto ISO UTC | Cuándo se exportó. |
| destino | texto | A dónde fue, por ejemplo «archivo CSV». |
| formato | texto | Formato de la copia o base de datos. |
| datos_json | JSON | La tabla del informe tal como se exportó. |

### actividad

Registro breve de lo que ha pasado en el proyecto, para mostrar la actividad reciente.

| Columna | Tipo | Qué es |
| --- | --- | --- |
| id | entero autoincremental, clave primaria | Identificador del apunte. |
| proyecto_id | texto, clave ajena | Proyecto del apunte. |
| fecha | texto ISO UTC | Cuándo ocurrió. |
| texto | texto | Qué ocurrió, en claro. |

## Relaciones

```text
proyectos 1 ──< fuentes 1 ──< cargas 1 ──< filas_cargadas
proyectos 1 ──< nodos ──< conexiones >── nodos
fuentes   1 ──< nodos
proyectos 1 ──< salidas
proyectos 1 ──< informes >── 1 salidas
informes  1 ──< copias_informe
proyectos 1 ──< actividad
```

Borrar un proyecto borra todo lo suyo en una sola transacción. Borrar una fuente borra sus cargas y filas, y también su nodo del lienzo con las conexiones que lo tocaban. Las claves ajenas llevan borrado en cascada donde aplica, para que no queden filas huérfanas.

## Ejemplo concreto

Proyecto «Cierre mensual». Subes clientes.csv con 5 clientes y, una semana después, recargas la misma fuente con el archivo actualizado, 6 clientes. Esto es lo que queda guardado:

- proyectos: una fila, «Cierre mensual».
- fuentes: una fila, clientes.csv, con su huella y las columnas detectadas.
- cargas: dos filas para esa fuente, el historial completo. La primera con 5 filas y la segunda con 6; la vigente es la segunda. Recargar exactamente el mismo archivo que la última carga se rechaza por idéntico, y subir clientes.csv como fuente nueva se rechaza por nombre duplicado.
- filas_cargadas: 5 filas colgando de la primera carga y 6 de la segunda, cada una en bruto y en su orden original. Nada se ha limpiado al cargar.
- nodos: un nodo de tipo fuente apuntando a clientes.csv, creado al subirla, más la acción, el nodo de salida y las conexiones que añadas.
- salidas: una fila con el esquema resultante guardado. Sus filas no se almacenan: se calculan al ejecutar el flujo sobre la carga vigente.
- informes: la pieza que añadas al Dashboard se calcula al momento; al exportarla queda una fila en copias_informe con la fecha, el destino y la tabla congelada.
- actividad: apuntes como «Se ha subido la fuente clientes.csv», con sus fechas.
