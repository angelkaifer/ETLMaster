# Guía de uso

Esta guía te acompaña en tu primer trabajo completo: traer tus
datos, prepararlos, calcular y montar tu cuadro de mando.
Trabajarás con tus archivos; no necesitas datos de ejemplo ni
saber programar.

## 1. Crea tu proyecto

Desde Proyectos, crea un proyecto desde cero o parte de una de
las más de 350 plantillas. Cada proyecto guarda tus datos, tus
pasos y tu cuadro de mando, y puedes abrirlo cuando quieras y
seguir donde lo dejaste.

La plantilla te da el camino hecho paso a paso hasta el
resultado, con tus archivos. No mete datos de ejemplo en tu
proyecto.

![Proyectos](capturas/proyectos.png)

## 2. Trae tus datos

En Llegada, carga tu archivo Excel o CSV, conecta una base de
datos, elige una hoja de Google Sheets en el selector oficial o
trae datos de una API. Si el archivo trae varias tablas, marcas
las que quieres y entran todas de una vez, cada una como su
propia fuente.

Tu original no se toca: ETLMaster trabaja sobre una copia. Al
cargar, detecta los tipos de cada columna y te avisa de lo que
no cuadra, sin cambiar nada por su cuenta.

Pulsa una tabla para ver sus datos tal como han entrado y
confirmar que es el archivo correcto antes de trabajar con él.

![Llegada](capturas/llegada.png)

## 3. Prepara tus datos en Trabajo

Al importarlos, tus datos aparecen directamente en el lienzo.
Cada familia tiene su oficio: Limpieza deja los datos en orden,
Validación comprueba que cumplen tus reglas, Filtro se queda
con lo que necesitas y Agrupación los resume para contar.

Busca el paso por lo que quieres conseguir, añádelo y
configúralo sin programar. Conecta un nodo con el siguiente y
los datos fluyen solos: la salida correcta sigue el camino y la
incorrecta aparta lo que no cumple, sin perderlo. Cuando un
nodo tiene dos salidas, ETLMaster te pregunta solo si de verdad
hay elección: duplicar las filas o repartirlas.

Pulsa cualquier nodo para ver cómo quedan tus datos justo ahí.
Así compruebas cada paso antes de seguir, sin adivinar. Si algo
no cuadra, sabes en qué paso ha ocurrido y puedes corregirlo.

![Trabajo](capturas/trabajo.png)

## 4. Marca tu resultado y expórtalo

Cuando la tabla esté como la quieres, conéctala al nodo Salida.
En la pestaña Salida viven tus resultados listos para exportar
a archivo, base de datos, Google Sheets o API, en formatos que
puedes seguir editando. En CSV eliges si los decimales van con
punto o con coma.

Nunca se modifica tu tabla original ni se añade un total que no
hayas pedido.

![Salida](capturas/salida.png)

## 5. Calcula en el banco de cálculo

En la misma pestaña Salida está el segundo banco, para
cálculos, estadística y gráficos. La pieza de importar datos
trae una de tus salidas a la mesa y ya puedes calcular sobre
ella.

Las familias resumen, detectan patrones, relacionan datos,
prevén, comparan, segmentan y dibujan gráficos y textos.
Conecta las piezas como en Trabajo y pulsa cualquiera para ver
qué ha calculado: la ecuación explicada, la probabilidad de
cada fila o el grupo de cada dato.

El banco necesita R. Si no lo tienes, la mesa se ve en gris y
en Ajustes está la instalación guiada paso a paso; el resto del
programa funciona igual.

![Banco de cálculo](capturas/banco-calculo.png)

## 6. Monta tu cuadro de mando

Lo que conectes a Salida a Dashboard aparece en tu cuadro de
mando al ejecutar el banco, y solo eso: lo demás sigue en el
banco sin llenar el informe de ruido. Si una pieza falla, su
tarjeta lo dice y las demás se actualizan igual.

Tu cuadro de mando enseña las cifras que importan y sus
gráficos completos, de un vistazo, con su procedencia en una
línea. Los filtros nacen de tus propias categorías —región,
canal, mes— y ajustan todo el cuadro al momento, sin
recalcular nada; la pieza a la que un filtro no le afecta se
queda igual.

Exporta el informe en HTML, PDF o PNG. Quien lo reciba ve el
resultado cerrado, sin entrar en tu proyecto.

![Dashboard](capturas/dashboard.png)

## 7. Programa tu trabajo

Si repites el mismo trabajo cada semana, en Programar eliges
cuándo se ejecuta tu proyecto o se carga un archivo nuevo desde
su ruta, sin abrir ETLMaster. También puedes programar solo la
ejecución, sin cargar nada nuevo.

Cada pasada es completa o no es: si algo falla, recibes un
aviso y se conserva lo último que salió bien, sin dejar el
trabajo a medias.

![Programar](capturas/programar.png)

## Si te pierdes

En Ayuda tienes la guía y la visita guiada para repetirla
cuando quieras. En Ajustes cambias el tema claro u oscuro y
encuentras la instalación guiada de R.
