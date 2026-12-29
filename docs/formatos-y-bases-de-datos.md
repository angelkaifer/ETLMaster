# Formatos y bases de datos

Todo llega en bruto, tal cual viene. La detección de tipos solo avisa, nunca cambia tus datos. Además de archivos puedes cargar desde una dirección web, una API, Google Sheets y una base de datos.

**Formatos de entrada:** CSV, TSV, texto delimitado y de ancho fijo, JSON y JSON por líneas, XML, Excel y LibreOffice con varias hojas a elegir, YAML, HTML, Avro, SQLite, volcado de MySQL (.sql) eligiendo la tabla si trae varias, BC3 de construcción, EIAC de seguros, SEPA bancario y ZIP eligiendo el archivo de dentro. Parquet, Feather y ORC van con un extra opcional; sin él, la aplicación lo explica en llano y no carga nada a medias.

**Formatos de salida:** CSV, Excel, LibreOffice, JSON, XML, TSV, JSON por líneas, YAML, HTML, SQLite, Avro y, con el extra opcional, Parquet, Feather y ORC. El PDF es la copia congelada del informe, con el origen de las cifras. La salida lleva solo filas buenas; las que no encajan se descargan aparte con su motivo. También puedes exportar a una base de datos, con previa de impacto antes de escribir.

**Bases de datos probadas:** PostgreSQL, MySQL, MariaDB, SQLite, Microsoft SQL Server, Oracle y Firebird, contra servidor o archivo real. Microsoft Access solo funciona en Windows con el motor de Microsoft. La contraseña no se guarda salvo que marques guardarla como llave; entonces vive en el llavero del sistema o cifrada por cuenta, nunca en el proyecto.
