"""Pruebas del volcado de MySQL (.sql) en Llegada.

Se lee la definición y las filas escritas tal cual, sin ejecutar nada
del archivo: lo generado con fórmulas y lo que no son filas se declara
en llano, y ninguna tabla llega a medias en silencio.
"""

import gzip
import io
import zipfile
from pathlib import Path

import pytest

from etlmaster.aplicacion import Servicio
from etlmaster.datos.persistencia import crear_repositorio
from etlmaster.entrada.formatos import (
    EleccionNecesariaError,
    leer_archivo_con_avisos,
    validar_opciones_lectura,
)

VOLCADO = """-- Volcado de prueba
/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
CREATE DATABASE IF NOT EXISTS `tienda`;
USE `tienda`;
DROP TABLE IF EXISTS `productos`;
CREATE TABLE `productos` (
  `id` int NOT NULL AUTO_INCREMENT,
  `nombre` varchar(60) NOT NULL,
  `precio` decimal(8,2) NOT NULL DEFAULT 0.00,
  `alta` date DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `idx_nombre` (`nombre`)
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4;
LOCK TABLES `productos` WRITE;
/*!40000 ALTER TABLE `productos` DISABLE KEYS */;
INSERT INTO `productos` VALUES
(1,'Portátil Lenovo',899.99,'2025-11-24'),
(2,'Monitor 24"',159.99,NULL);
/*!40000 ALTER TABLE `productos` ENABLE KEYS */;
UNLOCK TABLES;
"""


def test_una_tabla_se_carga_directa_en_bruto() -> None:
    columnas, filas, avisos = leer_archivo_con_avisos(
        "tienda.sql", VOLCADO.encode())
    assert columnas == ["id", "nombre", "precio", "alta"]
    assert filas == [
        {"id": 1, "nombre": "Portátil Lenovo", "precio": 899.99,
         "alta": "2025-11-24"},
        {"id": 2, "nombre": 'Monitor 24"', "precio": 159.99, "alta": None},
    ]
    assert any("tabla «productos» del volcado, con 2 filas" in a for a in avisos)


def test_varias_tablas_pide_elegir_y_carga_solo_la_elegida() -> None:
    sql = VOLCADO + """
CREATE TABLE `clientes` (`id` int, `nombre` varchar(45));
INSERT INTO `clientes` VALUES (1,'Carmen'),(2,'Elena'),(3,'Javier');
CREATE TABLE `errores` (`id` int, `motivo` varchar(100));
"""
    with pytest.raises(EleccionNecesariaError) as error:
        leer_archivo_con_avisos("tienda.sql", sql.encode())
    eleccion = error.value.eleccion
    assert eleccion["tipo"] == "volcado_sql"
    assert eleccion["titulo"] == "El volcado trae varias tablas: elige cuáles cargar"
    assert eleccion["opciones"] == ["productos", "clientes", "errores"]
    assert "«clientes», 3 filas" in str(error.value)
    assert "«errores», sin filas" in str(error.value)

    columnas, filas, _avisos = leer_archivo_con_avisos(
        "tienda.sql", sql.encode(), {"tabla_volcado": "clientes"})
    assert columnas == ["id", "nombre"]
    assert [fila["nombre"] for fila in filas] == ["Carmen", "Elena", "Javier"]

    columnas, filas, avisos = leer_archivo_con_avisos(
        "tienda.sql", sql.encode(), {"tabla_volcado": "errores"})
    assert columnas == ["id", "motivo"]
    assert filas == []
    assert any("venía sin filas" in aviso for aviso in avisos)


def test_tabla_elegida_que_ya_no_esta_es_error_llano() -> None:
    with pytest.raises(ValueError, match="no trae una tabla llamada «ventas»"):
        leer_archivo_con_avisos(
            "tienda.sql", VOLCADO.encode(), {"tabla_volcado": "ventas"})


def test_misma_tabla_en_dos_bases_se_distingue() -> None:
    sql = """
USE `una`;
CREATE TABLE `productos` (`id` int);
INSERT INTO `productos` VALUES (1);
USE `otra`;
CREATE TABLE `productos` (`id` int);
INSERT INTO `productos` VALUES (2),(3);
"""
    with pytest.raises(EleccionNecesariaError) as error:
        leer_archivo_con_avisos("dos.sql", sql.encode())
    assert error.value.eleccion["opciones"] == ["una.productos", "otra.productos"]
    _columnas, filas, _avisos = leer_archivo_con_avisos(
        "dos.sql", sql.encode(), {"tabla_volcado": "una.productos"})
    assert filas == [{"id": 1}]


def test_textos_con_escapes_acentos_y_saltos_tal_cual() -> None:
    sql = r"""
CREATE TABLE notas (id int, texto text);
INSERT INTO notas VALUES
(1,'O\'Brien, Cádiz'),
(2,'comilla ''doble'' y barra \\'),
(3,'primera línea\nsegunda\tcon tabulador'),
(4,'salto
literal y espacios  '),
(5,_utf8mb4'con eñe y €'),
(6,'a' 'b'),
(7,"dobles \"dentro\"");
"""
    _columnas, filas, _avisos = leer_archivo_con_avisos("notas.sql", sql.encode())
    assert [fila["texto"] for fila in filas] == [
        "O'Brien, Cádiz",
        "comilla 'doble' y barra \\",
        "primera línea\nsegunda\tcon tabulador",
        "salto\nliteral y espacios  ",
        "con eñe y €",
        "ab",
        'dobles "dentro"',
    ]


def test_nulos_vacios_sino_y_numeros() -> None:
    sql = """
CREATE TABLE medidas (id int, valor decimal(20,10), activo tinyint(1), nota varchar(20));
INSERT INTO medidas VALUES
(1,59.99,TRUE,''),
(2,-0.5,FALSE,NULL),
(3,1.25e3,1,'x'),
(4,0.123456789012345678,0,'preciso');
"""
    _columnas, filas, avisos = leer_archivo_con_avisos("m.sql", sql.encode())
    assert filas[0] == {"id": 1, "valor": 59.99, "activo": True, "nota": ""}
    assert filas[1]["valor"] == -0.5
    assert filas[1]["activo"] is False
    assert filas[1]["nota"] is None
    assert filas[2]["valor"] == 1250.0
    assert filas[3]["valor"] == "0.123456789012345678"
    assert any("más precisión" in aviso for aviso in avisos)


def test_fecha_cero_llega_como_texto_y_se_avisa() -> None:
    sql = """
CREATE TABLE ventas (id int, fecha datetime);
INSERT INTO ventas VALUES (1,'0000-00-00 00:00:00'),(2,'2025-11-24 10:30:00');
"""
    _columnas, filas, avisos = leer_archivo_con_avisos("v.sql", sql.encode())
    assert filas[0]["fecha"] == "0000-00-00 00:00:00"
    assert filas[1]["fecha"] == "2025-11-24 10:30:00"
    assert any("fecha a cero" in aviso for aviso in avisos)


def test_binarios_como_texto_o_hexadecimal_avisado() -> None:
    sql = """
CREATE TABLE adjuntos (id int, contenido blob, bits bit(8));
INSERT INTO adjuntos VALUES (1,X'686f6c61',b'101'),(2,0x00ff,b'0');
"""
    _columnas, filas, avisos = leer_archivo_con_avisos("a.sql", sql.encode())
    assert filas[0]["contenido"] == "hola"
    assert filas[0]["bits"] == 5
    assert filas[1]["contenido"] == "0x00ff"
    assert any("binario que era texto" in aviso for aviso in avisos)
    assert any("binario que no es texto" in aviso for aviso in avisos)


def test_defecto_automatico_y_columna_no_nombrada() -> None:
    sql = """
CREATE TABLE productos (
  id_producto int AUTO_INCREMENT PRIMARY KEY,
  nombre varchar(50) NOT NULL,
  precio decimal(10,2) NOT NULL DEFAULT 9.99,
  creado timestamp DEFAULT CURRENT_TIMESTAMP,
  doble int GENERATED ALWAYS AS (id_producto * 2)
) ENGINE=InnoDB;
INSERT INTO productos (nombre, precio) VALUES ('Uno', 1.50), ('Dos', DEFAULT);
INSERT INTO productos (id_producto, nombre) VALUES (10, 'Diez');
INSERT INTO productos (nombre) VALUES ('Once');
"""
    _columnas, filas, avisos = leer_archivo_con_avisos("p.sql", sql.encode())
    assert [fila["id_producto"] for fila in filas] == [1, 2, 10, 11]
    assert filas[1]["precio"] == 9.99
    assert filas[2]["precio"] == 9.99
    assert all(fila["creado"] is None for fila in filas)
    assert all(fila["doble"] is None for fila in filas)
    assert any("momento de cargarlas" in aviso for aviso in avisos)
    assert any("calcula con una fórmula" in aviso for aviso in avisos)


def test_filas_sin_definicion_con_columnas_y_sin_ellas() -> None:
    columnas, filas, _avisos = leer_archivo_con_avisos(
        "suelto.sql",
        b"INSERT INTO clientes (id, nombre) VALUES (1,'Carmen');")
    assert columnas == ["id", "nombre"]
    assert filas == [{"id": 1, "nombre": "Carmen"}]
    with pytest.raises(ValueError, match="no se carga media tabla"):
        leer_archivo_con_avisos(
            "suelto.sql", b"INSERT INTO clientes VALUES (1,'Carmen');")


def test_varias_ordenes_drop_y_truncate_mandan_en_orden() -> None:
    sql = """
CREATE TABLE t (id int);
INSERT INTO t VALUES (1),(2);
INSERT INTO t SET id = 3;
TRUNCATE TABLE t;
INSERT INTO t VALUES (4);
CREATE TABLE u (id int);
INSERT INTO u VALUES (9);
DROP TABLE u;
"""
    _columnas, filas, _avisos = leer_archivo_con_avisos("t.sql", sql.encode())
    assert filas == [{"id": 4}]


def test_columna_nueva_en_las_filas_se_anade_y_se_avisa() -> None:
    sql = """
CREATE TABLE t (id int, nombre varchar(20), nombre2 varchar(20));
INSERT INTO t (id, nombre, extra) VALUES (1,'Ana','x');
"""
    columnas, filas, avisos = leer_archivo_con_avisos("t.sql", sql.encode())
    assert columnas == ["id", "nombre", "nombre2", "extra"]
    assert filas[0]["extra"] == "x"
    assert any("se ha añadido al final" in aviso for aviso in avisos)


def test_filas_generadas_con_formulas_no_se_traen_ni_se_ejecutan() -> None:
    sql = """
CREATE TABLE productos (id int, nombre varchar(20));
INSERT INTO productos VALUES (1,'Uno');
CREATE TABLE ventas (id int, unidades int);
INSERT INTO ventas (id, unidades)
WITH RECURSIVE seq (n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM seq WHERE n < 10)
SELECT n, MOD(n, 5) + 1 FROM seq;
"""
    with pytest.raises(EleccionNecesariaError):
        leer_archivo_con_avisos("g.sql", sql.encode())
    _columnas, filas, avisos = leer_archivo_con_avisos(
        "g.sql", sql.encode(), {"tabla_volcado": "productos"})
    assert filas == [{"id": 1, "nombre": "Uno"}]
    assert any(
        "«ventas» no se ha traído" in aviso and "fórmulas" in aviso
        for aviso in avisos)
    with pytest.raises(ValueError, match="no se ha traído"):
        leer_archivo_con_avisos(
            "g.sql", sql.encode(), {"tabla_volcado": "ventas"})


def test_valor_con_formula_o_fila_que_no_encaja_no_llega_a_medias() -> None:
    with pytest.raises(ValueError, match="no se carga media tabla"):
        leer_archivo_con_avisos(
            "f.sql",
            b"CREATE TABLE t (id int, creado datetime);"
            b"INSERT INTO t VALUES (1, NOW()), (2, '2025-01-01');")
    with pytest.raises(ValueError, match="no se carga media tabla"):
        leer_archivo_con_avisos(
            "f.sql",
            b"CREATE TABLE t (id int, nombre varchar(20));"
            b"INSERT INTO t (id, nombre) VALUES (1), (2, 'Ana');")
    # Sin lista de columnas, una fila corta no encaja igual: en MySQL
    # es error de número de columnas, así que la tabla entera queda
    # no traída; no se rellena el hueco con vacío ni con el valor por
    # defecto en silencio, aunque las filas anteriores encajaran.
    for sql in (
        b"CREATE TABLE t (a int, b int); INSERT INTO t VALUES (1);",
        b"CREATE TABLE t (a int, b int DEFAULT 9);"
        b"INSERT INTO t VALUES (1);",
        b"CREATE TABLE t (a int, b int);"
        b"INSERT INTO t VALUES (1, 2), (3);",
        b"CREATE TABLE t (a int, b int); INSERT INTO t VALUES ();",
    ):
        with pytest.raises(ValueError, match="no se carga media tabla"):
            leer_archivo_con_avisos("f.sql", sql)
    with pytest.raises(ValueError) as error:
        leer_archivo_con_avisos(
            "f.sql",
            b"CREATE TABLE t (a int, b int); INSERT INTO t VALUES (1);")
    assert "una fila trae 1 valor y la tabla tiene 2 columnas" \
        in str(error.value)
    # La fila larga sin lista sigue sin encajar, y la fila completa
    # sin lista llega tal cual: DEFAULT escrito vale como no nombrar
    # la columna, que no es lo mismo que una fila corta.
    with pytest.raises(ValueError, match="no se carga media tabla"):
        leer_archivo_con_avisos(
            "f.sql",
            b"CREATE TABLE t (a int, b int);"
            b"INSERT INTO t VALUES (1, 2, 3);")
    _columnas, filas, _avisos = leer_archivo_con_avisos(
        "f.sql",
        b"CREATE TABLE t (a int, b int DEFAULT 9);"
        b"INSERT INTO t VALUES (1, DEFAULT), (2, 5);")
    assert filas == [{"a": 1, "b": 9}, {"a": 2, "b": 5}]


def test_fila_corta_sin_lista_se_declara_al_cargar_otra_tabla() -> None:
    sql = """
CREATE TABLE productos (id int, nombre varchar(20));
INSERT INTO productos VALUES (1, 'Uno');
CREATE TABLE rota (a int, b int DEFAULT 9);
INSERT INTO rota VALUES (1);
"""
    _columnas, filas, avisos = leer_archivo_con_avisos(
        "f.sql", sql.encode(), {"tabla_volcado": "productos"})
    assert filas == [{"id": 1, "nombre": "Uno"}]
    assert any(
        "«rota» no se ha traído entera" in aviso
        and "no se carga media tabla en silencio" in aviso
        for aviso in avisos)


def test_partes_que_no_son_filas_se_nombran_y_no_se_ejecutan() -> None:
    sql = VOLCADO + """
CREATE VIEW vista_productos AS SELECT * FROM productos;
DELIMITER ;;
CREATE TRIGGER aviso AFTER INSERT ON productos FOR EACH ROW BEGIN SET @x = 1; END;;
DELIMITER ;
UPDATE productos SET precio = 0;
DELETE FROM productos;
CREATE USER 'invitado'@'localhost';
GRANT SELECT ON tienda.* TO 'invitado'@'localhost';
CALL rehacer_todo();
"""
    _columnas, filas, avisos = leer_archivo_con_avisos("t.sql", sql.encode())
    assert len(filas) == 2
    texto = " ".join(avisos)
    assert "una vista «vista_productos»" in texto
    assert "un disparador «aviso»" in texto
    assert "cambiar o borrar filas" in texto
    assert "usuarios y permisos" in texto
    assert "llamada a un procedimiento" in texto
    # El DELIMITER estándar tras la orden anterior se entiende: no se
    # inventan partes «DELIMITER…» ni «END…» en el aviso.
    assert "DELIMITER" not in texto
    assert "«END" not in texto


def test_delimiter_tras_orden_anterior_nombra_sin_inventar() -> None:
    # La posición normal en un volcado real: DELIMITER llega después
    # de las órdenes de la tabla, no al abrir el archivo.
    sql = VOLCADO + """
INSERT INTO productos VALUES (4,'primera
DELIMITER $$
segunda',1.00,NULL);
DELIMITER ;;
CREATE TRIGGER aviso AFTER INSERT ON productos FOR EACH ROW
BEGIN SET @x = 1; SET @y = 2; END ;;
CREATE FUNCTION doble(x int) RETURNS int BEGIN RETURN x * 2; END ;;
CREATE EVENT limpieza ON SCHEDULE EVERY 1 DAY DO DELETE FROM productos;;
DELIMITER ;
DELIMITER $$
CREATE DEFINER=`root`@`localhost` PROCEDURE rehacer()
BEGIN SELECT 1; SELECT 2; END$$
DELIMITER ;
INSERT INTO productos VALUES (3,'Ratón',19.99,NULL);
"""
    _columnas, filas, avisos = leer_archivo_con_avisos("t.sql", sql.encode())
    # Las filas de antes y de después del DELIMITER llegan enteras, y
    # un DELIMITER dentro de un texto es texto, no una orden.
    assert [fila["id"] for fila in filas] == [1, 2, 4, 3]
    assert filas[2]["nombre"] == "primera\nDELIMITER $$\nsegunda"
    texto = " ".join(avisos)
    assert "un disparador «aviso»" in texto
    assert "una función «doble»" in texto
    assert "un evento programado «limpieza»" in texto
    assert "un procedimiento «rehacer»" in texto
    assert "DELIMITER" not in texto
    assert "«END" not in texto
    assert "no se entiende" not in texto


def test_delimiter_de_mysqldump_con_comentarios_condicionales() -> None:
    sql = VOLCADO + """/*!50003 SET @OLD_SQL_MODE=@@SQL_MODE */;;
DELIMITER ;;
/*!50003 CREATE*/ /*!50017 DEFINER=`root`@`localhost`*/
/*!50003 TRIGGER `aviso` AFTER INSERT ON `productos` FOR EACH ROW
BEGIN SET @x = 1; END */;;
DELIMITER ;
"""
    _columnas, filas, avisos = leer_archivo_con_avisos("t.sql", sql.encode())
    assert len(filas) == 2
    texto = " ".join(avisos)
    assert "un disparador «aviso»" in texto
    assert "DELIMITER" not in texto
    assert "no se entiende" not in texto


def test_sql_que_no_es_volcado_se_rechaza_en_llano() -> None:
    for contenido in (
        b"SELECT * FROM productos;",
        b"GRANT SELECT ON tienda.* TO 'invitado'@'localhost';",
        b"",
        b"   \n-- solo un comentario\n",
    ):
        with pytest.raises(ValueError, match="ninguna tabla"):
            leer_archivo_con_avisos("consulta.sql", contenido)


def test_corrupto_es_error_llano_sin_cargar_nada() -> None:
    with pytest.raises(ValueError, match="texto sin cerrar"):
        leer_archivo_con_avisos(
            "malo.sql", b"INSERT INTO t (nombre) VALUES ('Ana);")
    # Un binario renombrado a .sql: el rechazo dice que no se ha
    # cargado nada y el motivo no engaña con la codificación, porque
    # una imagen no se arregla guardándola en UTF-8.
    with pytest.raises(ValueError) as error:
        leer_archivo_con_avisos(
            "malo.sql", b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")
    mensaje = str(error.value)
    assert "No se ha cargado nada" in mensaje
    assert "binario" in mensaje
    assert "renombrado a .sql" in mensaje
    assert "UTF-8" not in mensaje
    with pytest.raises(ValueError, match="no se carga media tabla"):
        leer_archivo_con_avisos(
            "malo.sql",
            b"CREATE TABLE t (id int); INSERT INTO t VALUES (1), (")


def test_ignore_replace_y_duplicada_avisan_sin_descartar() -> None:
    sql = """
CREATE TABLE t (id int PRIMARY KEY, nombre varchar(20));
INSERT IGNORE INTO t VALUES (1,'Ana'),(1,'Ana otra vez');
REPLACE INTO t VALUES (2,'Luis');
INSERT INTO t VALUES (3,'Elena') ON DUPLICATE KEY UPDATE nombre = 'Elena';
"""
    _columnas, filas, avisos = leer_archivo_con_avisos("t.sql", sql.encode())
    assert [fila["id"] for fila in filas] == [1, 1, 2, 3]
    assert any("sin descartar ni sustituir ninguna" in a for a in avisos)


def test_codificacion_antigua_de_windows_con_acentos() -> None:
    sql = "CREATE TABLE t (nombre varchar(20)); INSERT INTO t VALUES ('Lucía, Cádiz €');"
    _columnas, filas, avisos = leer_archivo_con_avisos(
        "viejo.sql", sql.encode("cp1252"))
    assert filas == [{"nombre": "Lucía, Cádiz €"}]
    assert any("codificación antigua de Windows" in aviso for aviso in avisos)


def test_tope_de_500000_filas_y_de_columnas() -> None:
    filas_sql = ",".join(f"({i})" for i in range(1, 500_002))
    sql = f"CREATE TABLE grande (id int); INSERT INTO grande VALUES {filas_sql};"
    with pytest.raises(ValueError, match="más de 500.000 filas"):
        leer_archivo_con_avisos("grande.sql", sql.encode())
    columnas_sql = ", ".join(f"c{i} int" for i in range(1001))
    with pytest.raises(ValueError, match="1000"):
        leer_archivo_con_avisos(
            "ancha.sql", f"CREATE TABLE ancha ({columnas_sql});".encode())


def test_500000_filas_justas_entran() -> None:
    filas_sql = ",".join(f"({i})" for i in range(1, 500_001))
    sql = f"CREATE TABLE grande (id int); INSERT INTO grande VALUES {filas_sql};"
    _columnas, filas, _avisos = leer_archivo_con_avisos(
        "grande.sql", sql.encode())
    assert len(filas) == 500_000
    assert filas[0] == {"id": 1}
    assert filas[-1] == {"id": 500_000}


def test_sql_dentro_de_zip_y_en_gz_con_eleccion() -> None:
    sql = VOLCADO + """
CREATE TABLE clientes (id int, nombre varchar(45));
INSERT INTO clientes VALUES (1,'Carmen');
"""
    paquete = io.BytesIO()
    with zipfile.ZipFile(paquete, "w") as z:
        z.writestr("tienda.sql", sql)
    with pytest.raises(EleccionNecesariaError) as error:
        leer_archivo_con_avisos("copia.zip", paquete.getvalue())
    assert error.value.eleccion["tipo"] == "volcado_sql"
    _columnas, filas, avisos = leer_archivo_con_avisos(
        "copia.zip", paquete.getvalue(),
        {"archivo_zip": "tienda.sql", "tabla_volcado": "clientes"})
    assert filas == [{"id": 1, "nombre": "Carmen"}]
    assert any("de dentro del ZIP" in aviso for aviso in avisos)

    _columnas, filas, _avisos = leer_archivo_con_avisos(
        "tienda.sql.gz", gzip.compress(sql.encode()),
        {"tabla_volcado": "productos"})
    assert len(filas) == 2


def test_eleccion_guardada_que_no_vale_no_se_descarta() -> None:
    with pytest.raises(ValueError, match="la tabla elegida no vale"):
        validar_opciones_lectura({"tabla_volcado": 123})
    assert validar_opciones_lectura({"tabla_volcado": "clientes"}) == {
        "tabla_volcado": "clientes"}


def test_programar_retrae_el_volcado_de_su_ruta_con_la_tabla_elegida(
    tmp_path: Path,
) -> None:
    """La pasada relee el archivo renovado trayendo la misma tabla."""
    repo = crear_repositorio(f"sqlite:///{tmp_path}/etlmaster.db")
    servicio = Servicio(repo)
    try:
        proyecto = servicio.crear_proyecto("Tienda", "")
        sql = VOLCADO + """
CREATE TABLE clientes (id int, nombre varchar(45));
INSERT INTO clientes VALUES (1,'Carmen');
"""
        fuente = servicio.subir_fuente(
            proyecto["id"], "tienda.sql", sql.encode(),
            {"tabla_volcado": "clientes"})
        sitio = tmp_path / "tienda.sql"
        sitio.write_bytes(sql.encode())
        servicio.declarar_ruta_vigilada(
            proyecto["id"], fuente["id"], str(sitio))
        # El volcado renovado trae una clienta más: entra la nueva.
        renovado = sql.replace(
            "(1,'Carmen')", "(1,'Carmen'),(2,'Elena')")
        sitio.write_bytes(renovado.encode())
        guardada = servicio.repo.listar_fuentes(proyecto["id"])[0]
        columnas, filas, _detalle = servicio._leer_ruta_vigilada(guardada)
        assert columnas == ["id", "nombre"]
        assert [fila["nombre"] for fila in filas] == ["Carmen", "Elena"]
        # Si la tabla elegida desaparece, avisa y no importa otra.
        sitio.write_bytes(VOLCADO.encode())
        with pytest.raises(ValueError, match="ya no está"):
            servicio._leer_ruta_vigilada(guardada)
    finally:
        servicio.detener_programador()
        repo.cerrar()
