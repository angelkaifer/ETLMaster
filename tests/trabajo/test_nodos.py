"""Pruebas de las acciones del lienzo: catálogo, limpieza, uniones y operaciones."""

import pytest

from etlmaster.dominio.tipos import Columna, Tabla, ValorQueNoEncajaError
from etlmaster.trabajo.nodos import accion_por_id, catalogo_menu, ejecutar_accion
from fabricas import (
    hacer_tabla,
    tabla_clientes,
    tabla_ejemplo,
    tabla_pedidos,
    tabla_personas,
    tabla_ventas,
)

# --- Catálogo ---


def test_catalogo_acciones_en_3_grupos():
    menu = catalogo_menu()
    assert [grupo["grupo"] for grupo in menu] == [
        "Limpiar",
        "Unir tablas",
        "Operaciones",
    ]
    acciones = [a for grupo in menu for a in grupo["acciones"]]
    assert [len(grupo["acciones"]) for grupo in menu] == [15, 8, 23]
    assert len(acciones) == 46
    for accion in acciones:
        assert accion["descripcion"]
        assert accion["ejemplo"]
    for accion in acciones:
        assert accion["num_entradas"] in (0, 1, 2)
        for parametro in accion["parametros"]:
            assert parametro["tipo"] in (
                "columna",
                "columnas",
                "texto",
                "numero",
                "seleccion",
                "asignaciones",
                "seleccion_columnas",
                "ejemplos",
                "condiciones",
                "reglas",
                "claves",
                "orden",
                "origenes",
                "reglas_calidad",
                "cambios",  # editor visual de «Cambiar valores»
                "operandos",  # editor visual «Modificar valor»
                "comprobaciones_datos",  # editor lista «Comprobar datos»
                "celda_destino",
                "si_no",
                "codigo",
                "entradas_caja",
                "salida_caja",
            )


def test_accion_desconocida():
    with pytest.raises(ValueError, match="no existe"):
        accion_por_id("magia")
    with pytest.raises(ValueError, match="no existe"):
        ejecutar_accion("magia", {}, [tabla_ventas()])


# --- Limpieza ---


def test_recortar_espacios_todas_y_particion():
    resultado = ejecutar_accion("recortar_espacios", {"columna": "todas"}, [tabla_ventas()])
    assert resultado.tabla.filas[0]["cliente"] == "Lucía"
    # La fila con importe malo va a error; la vacía encaja (vacío siempre).
    assert len(resultado.filas_error) == 1
    assert resultado.filas_error[0].columnas_malas == ("importe",)
    assert len(resultado.tabla.filas) + len(resultado.filas_error) + resultado.descartadas == 5


def test_mayusculas_y_minusculas():
    tabla = tabla_ejemplo("ventas_sucias.csv")
    resultado = ejecutar_accion("mayusculas", {"columna": "canal"}, [tabla])
    canales = {fila["canal"] for fila in resultado.tabla.filas}
    # La fila del canal «marketplace» va a error por su email roto.
    assert canales == {"WEB", "TIENDA", "TELEFONO", ""}
    resultado = ejecutar_accion("minusculas", {"columna": "email"}, [tabla])
    correos = {fila["email"] for fila in resultado.tabla.filas}
    assert "juan@ejemplo.com" in correos


def test_quitar_duplicados():
    tabla = tabla_ejemplo("ventas_sucias.csv")
    resultado = ejecutar_accion("quitar_duplicados", {"columnas": []}, [tabla])
    assert resultado.descartadas == 1  # la compra de Lucía repetida
    assert any("repetida" in aviso for aviso in resultado.avisos)


def test_quitar_duplicados_por_columnas():
    resultado = ejecutar_accion("quitar_duplicados", {"columnas": ["canal"]}, [tabla_ventas()])
    # web (primera), tienda y la fila vacía: 2 descartadas.
    assert resultado.descartadas == 2


def test_quitar_filas_vacias():
    resultado = ejecutar_accion("quitar_filas_vacias", {}, [tabla_ventas()])
    assert resultado.descartadas == 1
    assert all(fila["cliente"] is not None for fila in resultado.tabla.filas)


def test_quitar_filas_con_errores_descarta_y_cuenta():
    resultado = ejecutar_accion("quitar_filas_con_errores", {}, [tabla_ventas()])
    assert resultado.filas_error == ()
    assert resultado.descartadas == 1
    assert any("descartado 1" in aviso for aviso in resultado.avisos)
    assert len(resultado.tabla.filas) == 4


def test_cambiar_tipo_con_fila_a_error():
    tabla = hacer_tabla(
        [("fecha_compra", "texto")],
        [
            {"fecha_compra": "05/02/2026"},
            {"fecha_compra": "32/13/2026"},
            {"fecha_compra": None},
        ],
    )
    resultado = ejecutar_accion(
        "cambiar_tipo",
        {"columna": "fecha_compra", "tipo_nuevo": "fecha"},
        [tabla],
    )
    assert resultado.tabla.columnas == (Columna("fecha_compra", "fecha"),)
    assert [f["fecha_compra"] for f in resultado.tabla.filas] == [
        "2026-02-05",
        None,
    ]
    assert len(resultado.filas_error) == 1
    assert resultado.filas_error[0].fila["fecha_compra"] == "32/13/2026"
    assert resultado.filas_error[0].columnas_malas == ("fecha_compra",)


def test_cambiar_tipo_a_numero_convierte_coma():
    resultado = ejecutar_accion(
        "cambiar_tipo",
        {"columna": "importe", "tipo_nuevo": "numero"},
        [tabla_ventas()],
    )
    importes = [fila["importe"] for fila in resultado.tabla.filas]
    assert importes == [120.50, 85, 45.99, None]
    assert len(resultado.filas_error) == 1


@pytest.mark.parametrize(
    ("modo", "esperado"),
    [
        ("valor_fijo", ["web", "sin canal", "tienda"]),
        ("anterior", ["web", "web", "tienda"]),
        ("siguiente", ["web", "tienda", "tienda"]),
    ],
)
def test_rellenar_vacios(modo, esperado):
    tabla = hacer_tabla(
        [("canal", "texto")],
        [{"canal": "web"}, {"canal": None}, {"canal": "tienda"}],
    )
    resultado = ejecutar_accion(
        "rellenar_vacios",
        {"columna": "canal", "modo": modo, "valor": "sin canal"},
        [tabla],
    )
    assert [fila["canal"] for fila in resultado.tabla.filas] == esperado


def test_rellenar_vacios_valor_fijo_se_convierte_al_tipo():
    tabla = hacer_tabla([("importe", "numero")], [{"importe": None}])
    resultado = ejecutar_accion(
        "rellenar_vacios",
        {"columna": "importe", "modo": "valor_fijo", "valor": "0"},
        [tabla],
    )
    assert resultado.tabla.filas[0]["importe"] == 0


# --- Uniones ---


def test_unir_izquierda_con_sin_coincidencia():
    resultado = ejecutar_accion(
        "unir_tablas",
        {
            "clave_principal": "correo_cliente",
            "clave_secundaria": "email",
            "modo": "izquierda",
        },
        [tabla_pedidos(), tabla_clientes()],
    )
    assert resultado.tabla.nombres() == [
        "id_pedido",
        "correo_cliente",
        "importe",
        "nombre",
        "telefono",
    ]
    filas = resultado.tabla.filas
    assert filas[0]["nombre"] == "Lucía Fernández"
    assert filas[2]["nombre"] is None  # nadie@example.com no está en clientes


def test_unir_interior_solo_coincidencias():
    resultado = ejecutar_accion(
        "unir_tablas",
        {
            "clave_principal": "correo_cliente",
            "clave_secundaria": "email",
            "modo": "interior",
        },
        [tabla_pedidos(), tabla_clientes()],
    )
    assert len(resultado.tabla.filas) == 2


def test_unir_sin_coincidencias_avisa_sin_fallar():
    pedidos = hacer_tabla([("correo", "email")], [{"correo": "nadie@example.com"}])
    resultado = ejecutar_accion(
        "unir_tablas",
        {
            "clave_principal": "correo",
            "clave_secundaria": "email",
            "modo": "izquierda",
        },
        [pedidos, tabla_clientes()],
    )
    assert len(resultado.tabla.filas) == 1
    assert any("No hemos encontrado coincidencias" in a for a in resultado.avisos)


def test_unir_colision_de_nombres_sufijo():
    principal = hacer_tabla(
        [("id", "entero"), ("nombre", "texto")], [{"id": 1, "nombre": "Pedido"}]
    )
    secundaria = hacer_tabla(
        [("id", "entero"), ("nombre", "texto")], [{"id": 1, "nombre": "Cliente"}]
    )
    resultado = ejecutar_accion(
        "unir_tablas",
        {"clave_principal": "id", "clave_secundaria": "id", "modo": "izquierda"},
        [principal, secundaria],
    )
    assert resultado.tabla.nombres() == ["id", "nombre", "nombre (2)"]
    assert resultado.tabla.filas[0]["nombre (2)"] == "Cliente"


def test_apilar_esquemas_distintos():
    primera = hacer_tabla(
        [("cliente", "texto"), ("importe", "numero")],
        [{"cliente": "Lucía", "importe": "10.50"}],
    )
    segunda = hacer_tabla(
        [("cliente", "texto"), ("canal", "texto")],
        [{"cliente": "Marcos", "canal": "web"}],
    )
    resultado = ejecutar_accion("apilar", {}, [primera, segunda])
    assert resultado.tabla.nombres() == ["cliente", "importe", "canal"]
    assert resultado.tabla.filas[0]["canal"] is None
    assert resultado.tabla.filas[1]["importe"] is None
    assert len(resultado.tabla.filas) == 2


def test_apilar_tipo_no_texto_gana_y_particiona():
    primera = hacer_tabla([("importe", "numero")], [{"importe": "10.50"}])
    segunda = hacer_tabla([("importe", "texto")], [{"importe": "abc"}])
    resultado = ejecutar_accion("apilar", {}, [primera, segunda])
    assert resultado.tabla.columnas == (Columna("importe", "numero"),)
    assert len(resultado.tabla.filas) == 1
    assert len(resultado.filas_error) == 1


def test_buscar_en_otra_trae_elegidas_y_avisa():
    resultado = ejecutar_accion(
        "buscar_en_otra",
        {
            "clave_principal": "correo_cliente",
            "clave_secundaria": "email",
            "columnas_a_traer": ["telefono"],
        },
        [tabla_pedidos(), tabla_clientes()],
    )
    assert resultado.tabla.nombres() == [
        "id_pedido",
        "correo_cliente",
        "importe",
        "telefono",
    ]
    assert resultado.tabla.filas[0]["telefono"] == "654123456"
    assert resultado.tabla.filas[2]["telefono"] is None
    assert any("1 fila no ha encontrado" in a for a in resultado.avisos)


# --- Operaciones ---


def test_mapear_viajera_a_receptora_con_aviso_de_perdidos():
    viajera = tabla_ejemplo("pedidos_nuevos.csv")
    receptora = tabla_ejemplo("pedidos.json")
    resultado = ejecutar_accion(
        "mapear",
        {
            "asignaciones": [
                {"campo_receptor": "tipo", "origen": "fijo", "valor": "pedido"},
                {"campo_receptor": "id_externo", "origen": "campo", "valor": "id_pedido"},
                {
                    "campo_receptor": "cliente_email",
                    "origen": "campo",
                    "valor": "correo_cliente",
                },
                {"campo_receptor": "fecha", "origen": "campo", "valor": "fecha_pedido"},
                {"campo_receptor": "importe", "origen": "campo", "valor": "precio"},
                {"campo_receptor": "canal", "origen": "campo", "valor": "tienda"},
            ]
        },
        [viajera, receptora],
    )
    assert resultado.tabla.nombres() == receptora.nombres()
    # Destino conserva sus 6 filas y se le añaden las 5 importadas
    # debajo: 6 + 5 = 11.
    assert len(resultado.tabla.filas) == len(receptora.filas) + 5 == 11
    assert resultado.tabla.filas[: len(receptora.filas)] == receptora.filas
    primera = resultado.tabla.filas[len(receptora.filas)]
    assert primera["tipo"] == "pedido"
    assert primera["id_externo"] == "P-101"
    assert primera["cliente_email"] == "lucia.fernandez@example.com"
    # «producto» no se usa: aviso de campo perdido.
    assert any("«producto»" in aviso for aviso in resultado.avisos)


def test_mapear_campo_viajero_inexistente():
    with pytest.raises(ValueError, match="tabla de origen"):
        ejecutar_accion(
            "mapear",
            {"asignaciones": [{"campo_receptor": "email", "origen": "campo", "valor": "no_esta"}]},
            [tabla_pedidos(), tabla_clientes()],
        )


def test_seleccionar_renombrar_ejemplo():
    resultado = ejecutar_accion(
        "seleccionar_renombrar",
        {
            "columnas": [
                {"origen": "edad", "destino": "Años"},
                {"origen": "correo", "destino": "Email"},
                {"origen": "nombre", "destino": "Nombre"},
            ]
        },
        [tabla_personas()],
    )
    assert resultado.tabla.nombres() == ["Años", "Email", "Nombre"]
    assert resultado.tabla.filas[0] == {
        "Años": "34",
        "Email": "lucia@example.com",
        "Nombre": "Lucía",
    }
    assert resultado.avisos == ()


def test_seleccionar_renombrar_perdidas_y_errores():
    resultado = ejecutar_accion(
        "seleccionar_renombrar",
        {"columnas": [{"origen": "nombre", "destino": "Nombre"}]},
        [tabla_personas()],
    )
    assert any("«edad»" in aviso and "«correo»" in aviso for aviso in resultado.avisos)
    with pytest.raises(ValueError, match="repetido"):
        ejecutar_accion(
            "seleccionar_renombrar",
            {
                "columnas": [
                    {"origen": "nombre", "destino": "X"},
                    {"origen": "edad", "destino": "X"},
                ]
            },
            [tabla_personas()],
        )
    with pytest.raises(ValueError, match="al menos una"):
        ejecutar_accion("seleccionar_renombrar", {"columnas": []}, [tabla_personas()])


def test_calculadora_con_columna_entre_corchetes():
    tabla = hacer_tabla(
        [("importe", "numero"), ("unidades", "entero")],
        [
            {"importe": "100.00", "unidades": "2"},
            {"importe": "45,99", "unidades": "1"},
            {"importe": None, "unidades": "3"},
            {"importe": "abc", "unidades": "1"},
        ],
    )
    resultado = ejecutar_accion(
        "calculadora",
        {"nombre_nueva": "total", "expresion": "[importe] * [unidades]"},
        [tabla],
    )
    assert resultado.tabla.columnas[-1] == Columna("total", "numero")
    totales = [fila["total"] for fila in resultado.tabla.filas]
    assert totales == [200, 45.99, None]  # vacío → resultado vacío, no error
    assert len(resultado.filas_error) == 1
    assert resultado.filas_error[0].columnas_malas == ("importe",)


def test_calculadora_division_por_cero_a_error():
    tabla = hacer_tabla([("importe", "numero")], [{"importe": "10"}])
    resultado = ejecutar_accion(
        "calculadora",
        {"nombre_nueva": "mitad", "expresion": "[importe] / ([importe] - [importe])"},
        [tabla],
    )
    assert resultado.tabla.filas == ()
    assert "división por cero" in resultado.filas_error[0].motivo


def test_calculadora_rechaza_codigo():
    tabla = tabla_ventas()
    for expresion in ("__import__('os')", "[importe].real", "[no_esta] * 2"):
        with pytest.raises(ValueError):
            ejecutar_accion(
                "calculadora",
                {"nombre_nueva": "x", "expresion": expresion},
                [tabla],
            )


def test_agrupar_resumir():
    parametros = {
        "agrupar": ["canal"],
        "medidas": [
            {"campo": None, "medida": "contar", "nombre": "filas"},
            {"campo": "importe", "medida": "sumar", "nombre": "total"},
            {"campo": "importe", "medida": "media", "nombre": "media"},
        ],
    }
    # «NO ES UN NÚMERO» bloquea el resumen sin cifra: ningún total parcial.
    with pytest.raises(ValorQueNoEncajaError, match="ninguna cifra"):
        ejecutar_accion("agrupar_resumir", parametros, [tabla_ventas()])
    tabla = tabla_ventas()
    limpia = Tabla(
        tabla.columnas,
        [fila for fila in tabla.filas if fila["importe"] != "NO ES UN NÚMERO"],
    )
    resultado = ejecutar_accion("agrupar_resumir", parametros, [limpia])
    por_canal = {fila["canal"]: fila for fila in resultado.tabla.filas}
    assert por_canal["web"]["filas"] == 2
    # 120.50 + 45,99 = 166.49; la fila vacía forma su propio grupo.
    assert por_canal["web"]["total"] == pytest.approx(166.49)
    assert por_canal["tienda"]["total"] == 85
    assert resultado.filas_error == ()


def test_agrupar_distintos_minimo_maximo():
    parametros = {
        "agrupar": [],
        "medidas": [
            {"campo": "canal", "medida": "distintos", "nombre": "canales"},
            {"campo": "importe", "medida": "minimo", "nombre": "minimo"},
            {"campo": "importe", "medida": "maximo", "nombre": "maximo"},
        ],
    }
    # Mínimo/máximo con «NO ES UN NÚMERO» dentro bloquean sin cifra.
    with pytest.raises(ValorQueNoEncajaError, match="ninguna cifra"):
        ejecutar_accion("agrupar_resumir", parametros, [tabla_ventas()])
    tabla = tabla_ventas()
    limpia = Tabla(
        tabla.columnas,
        [fila for fila in tabla.filas if fila["importe"] != "NO ES UN NÚMERO"],
    )
    resultado = ejecutar_accion("agrupar_resumir", parametros, [limpia])
    fila = resultado.tabla.filas[0]
    assert fila["canales"] == 2
    assert fila["minimo"] == 45.99
    assert fila["maximo"] == 120.50


def test_ordenar_vacios_al_final_siempre():
    tabla = hacer_tabla(
        [("importe", "numero")],
        [{"importe": "30"}, {"importe": None}, {"importe": "10"}],
    )
    ascendente = ejecutar_accion(
        "ordenar", {"columna": "importe", "direccion": "ascendente"}, [tabla]
    )
    assert [f["importe"] for f in ascendente.tabla.filas] == ["10", "30", None]
    descendente = ejecutar_accion(
        "ordenar", {"columna": "importe", "direccion": "descendente"}, [tabla]
    )
    assert [f["importe"] for f in descendente.tabla.filas] == ["30", "10", None]


def test_duplicar_tabla_copia_exacta():
    tabla = tabla_personas()
    resultado = ejecutar_accion("duplicar_tabla", {}, [tabla])
    assert resultado.tabla == tabla


def test_anadir_id_primera_columna():
    resultado = ejecutar_accion("anadir_id", {"nombre": "id"}, [tabla_personas()])
    assert resultado.tabla.nombres() == ["id", "nombre", "edad", "correo"]
    assert resultado.tabla.columnas[0] == Columna("id", "entero")
    assert [fila["id"] for fila in resultado.tabla.filas] == [1, 2]


def test_anadir_id_colision_de_nombre():
    tabla = hacer_tabla([("id", "entero")], [{"id": 7}])
    with pytest.raises(ValueError, match="Ya hay una columna llamada «id»"):
        ejecutar_accion("anadir_id", {"nombre": "id"}, [tabla])


def test_anadir_numero_fila_ultima_columna():
    resultado = ejecutar_accion("anadir_numero_fila", {}, [tabla_personas()])
    assert resultado.tabla.nombres()[-1] == "nº de fila"
    assert [fila["nº de fila"] for fila in resultado.tabla.filas] == [1, 2]


def test_tomar_muestra():
    tabla = tabla_ejemplo("ventas_grandes.csv")
    resultado = ejecutar_accion("tomar_muestra", {"cantidad": 10}, [tabla])
    assert len(resultado.tabla.filas) == 10
    assert resultado.descartadas == 290
    assert any("quedado fuera 290" in aviso for aviso in resultado.avisos)
