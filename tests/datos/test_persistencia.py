"""Pruebas de persistencia sobre SQLite temporal.

Cubren el proyecto completo (fuente + cargas + filas en bruto, flujo de
nodos y conexiones, salida con su esquema guardado, informe y copia
congelada) y el borrado en cascada.
"""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from etlmaster.datos.persistencia import RepositorioSql, crear_repositorio
from etlmaster.dominio.dominio import (
    Carga,
    Columna,
    Conexion,
    CopiaInforme,
    Fuente,
    Informe,
    Nodo,
    Proyecto,
    Salida,
)

AHORA = datetime(2026, 12, 11, 10, 0, tzinfo=UTC)


@pytest.fixture
def repo(tmp_path: Path) -> RepositorioSql:
    """Repositorio SQLite en un archivo temporal."""
    repositorio = crear_repositorio(f"sqlite:///{tmp_path / 'prueba.db'}")
    yield repositorio
    repositorio.cerrar()


def _proyecto_completo(repo: RepositorioSql) -> dict[str, str]:
    """Guarda un proyecto con fuente, dos cargas, flujo, salida e informe.

    Returns:
        Dict con los ids creados.
    """
    repo.guardar_proyecto(Proyecto(id="p1", nombre="Ventas", creado_en=AHORA))
    repo.guardar_fuente(
        Fuente(
            id="f1",
            proyecto_id="p1",
            nombre="ventas.csv",
            tipo_archivo="csv",
            huella_sha256="abc123",
            columnas=(
                Columna(nombre="cliente", tipo="texto"),
                Columna(nombre="importe", tipo="numero"),
            ),
            creado_en=AHORA,
        )
    )
    repo.guardar_carga(
        Carga(id="c1", fuente_id="f1", fecha=AHORA, num_filas=1, aviso_total=1),
        [{"cliente": "Ana", "importe": "NO ES UN NÚMERO"}],
    )
    repo.guardar_carga(
        Carga(id="c2", fuente_id="f1", fecha=AHORA, num_filas=2, aviso_total=0),
        [
            {"cliente": "Ana", "importe": "10.50"},
            {"cliente": "Luis", "importe": None},
        ],
    )
    repo.guardar_flujo(
        "p1",
        [
            Nodo(
                id="n1",
                proyecto_id="p1",
                tipo="fuente",
                accion=None,
                fuente_id="f1",
                nombre="ventas.csv",
                parametros={},
                x=40.0,
                y=40.0,
            ),
            Nodo(
                id="n2",
                proyecto_id="p1",
                tipo="accion",
                accion="ordenar",
                fuente_id=None,
                nombre="Ordenar",
                parametros={"columna": "cliente", "direccion": "ascendente"},
                x=340.0,
                y=40.0,
            ),
            Nodo(
                id="n3",
                proyecto_id="p1",
                tipo="salida",
                accion=None,
                fuente_id=None,
                nombre="Ventas limpias",
                parametros={},
                x=640.0,
                y=40.0,
            ),
        ],
        [
            Conexion(
                id="x1",
                proyecto_id="p1",
                origen_id="n1",
                destino_id="n2",
                salida="correcta",
                puerto=0,
            ),
            Conexion(
                id="x2",
                proyecto_id="p1",
                origen_id="n2",
                destino_id="n3",
                salida="correcta",
                puerto=0,
            ),
        ],
    )
    repo.guardar_salidas(
        "p1",
        [
            Salida(
                id="s1",
                proyecto_id="p1",
                nodo_id="n3",
                nombre="Ventas limpias",
                esquema=(
                    Columna(nombre="cliente", tipo="texto"),
                    Columna(nombre="importe", tipo="numero"),
                ),
            )
        ],
    )
    repo.guardar_informe(
        Informe(
            id="i1",
            proyecto_id="p1",
            salida_id="s1",
            nombre="Importe por cliente",
            agrupar=("cliente",),
            medida="sumar",
            campo_medida="importe",
            creado_en=AHORA,
        )
    )
    repo.guardar_copia(
        CopiaInforme(
            id="copia1",
            informe_id="i1",
            fecha=AHORA,
            destino="archivo CSV",
            formato="csv",
            proyecto_id="p1",
            informe_nombre="Importe por cliente",
        ),
        [{"cliente": "Ana", "total de importe": 10.5}],
    )
    repo.registrar_actividad("p1", "Fuente «ventas.csv» subida.", AHORA)
    return {"proyecto": "p1", "fuente": "f1", "salida": "s1", "informe": "i1"}


def test_guardar_y_cargar_proyecto_completo(repo: RepositorioSql) -> None:
    ids = _proyecto_completo(repo)

    proyecto = repo.obtener_proyecto(ids["proyecto"])
    assert proyecto is not None
    assert proyecto.nombre == "Ventas"
    assert proyecto.creado_en == AHORA

    fuentes = repo.listar_fuentes("p1")
    assert [fuente.nombre for fuente in fuentes] == ["ventas.csv"]
    assert fuentes[0].columnas == (
        Columna(nombre="cliente", tipo="texto"),
        Columna(nombre="importe", tipo="numero"),
    )

    # Historial conservado: dos cargas, la última es la segunda aunque
    # compartan fecha, y las filas vuelven en bruto y en orden.
    cargas = repo.listar_cargas("f1")
    assert [carga.id for carga in cargas] == ["c1", "c2"]
    ultima = repo.ultima_carga("f1")
    assert ultima is not None
    assert ultima.id == "c2"
    assert repo.filas_de_carga("c1") == [{"cliente": "Ana", "importe": "NO ES UN NÚMERO"}]
    assert repo.filas_de_carga("c2") == [
        {"cliente": "Ana", "importe": "10.50"},
        {"cliente": "Luis", "importe": None},
    ]

    nodos, conexiones = repo.cargar_flujo("p1")
    assert [nodo.id for nodo in nodos] == ["n1", "n2", "n3"]
    assert nodos[0].fuente_id == "f1"
    assert nodos[1].accion == "ordenar"
    assert nodos[1].parametros == {"columna": "cliente", "direccion": "ascendente"}
    assert nodos[1].x == 340.0
    assert [(c.origen_id, c.destino_id, c.salida, c.puerto) for c in conexiones] == [
        ("n1", "n2", "correcta", 0),
        ("n2", "n3", "correcta", 0),
    ]

    salida = repo.obtener_salida("s1")
    assert salida is not None
    assert salida.esquema == (
        Columna(nombre="cliente", tipo="texto"),
        Columna(nombre="importe", tipo="numero"),
    )

    informes = repo.listar_informes("p1")
    assert len(informes) == 1
    assert informes[0].agrupar == ("cliente",)
    assert informes[0].medida == "sumar"
    copias = repo.listar_copias("i1")
    assert len(copias) == 1
    assert copias[0].destino == "archivo CSV"
    assert copias[0].fecha == AHORA

    actividad = repo.listar_actividad("p1")
    assert actividad[0]["texto"] == "Fuente «ventas.csv» subida."
    assert actividad[0]["fecha"] == AHORA


def test_guardar_flujo_y_salidas_sustituye_sin_borrar_informes(
    repo: RepositorioSql,
) -> None:
    _proyecto_completo(repo)

    # Guardar el flujo otra vez (mover un nodo) no rompe la salida.
    nodos, conexiones = repo.cargar_flujo("p1")
    repo.guardar_flujo("p1", nodos, conexiones)
    assert repo.obtener_salida("s1") is not None

    # Refrescar el esquema de la misma salida conserva su informe y copia.
    repo.guardar_salidas(
        "p1",
        [
            Salida(
                id="s1",
                proyecto_id="p1",
                nodo_id="n3",
                nombre="Ventas limpias",
                esquema=(Columna(nombre="cliente", tipo="texto"),),
            )
        ],
    )
    salida = repo.obtener_salida("s1")
    assert salida is not None
    assert salida.esquema == (Columna(nombre="cliente", tipo="texto"),)
    assert len(repo.listar_informes("p1")) == 1
    assert len(repo.listar_copias("i1")) == 1

    # Quitar la salida borra su informe, pero el registro de la copia
    # congelada se conserva en el proyecto (fecha y destino).
    repo.guardar_salidas("p1", [])
    assert repo.listar_salidas("p1") == []
    assert repo.listar_informes("p1") == []
    assert repo.listar_copias("i1") == []
    conservadas = repo.listar_copias_conservadas("p1")
    assert len(conservadas) == 1
    assert conservadas[0].destino == "archivo CSV"


def test_borrar_proyecto_borra_todo_en_cascada(repo: RepositorioSql) -> None:
    _proyecto_completo(repo)
    repo.guardar_proyecto(Proyecto(id="p2", nombre="Otro", creado_en=AHORA))

    repo.borrar_proyecto("p1")

    assert repo.obtener_proyecto("p1") is None
    assert [proyecto.id for proyecto in repo.listar_proyectos()] == ["p2"]
    assert repo.listar_fuentes("p1") == []
    assert repo.listar_cargas("f1") == []
    assert repo.filas_de_carga("c2") == []
    assert repo.cargar_flujo("p1") == ([], [])
    assert repo.listar_salidas("p1") == []
    assert repo.listar_informes("p1") == []
    assert repo.listar_copias("i1") == []
    assert repo.listar_actividad("p1") == []


def test_borrar_fuente_borra_cargas_y_su_nodo(repo: RepositorioSql) -> None:
    _proyecto_completo(repo)

    repo.borrar_fuente("f1")

    assert repo.obtener_fuente("f1") is None
    assert repo.listar_cargas("f1") == []
    nodos, conexiones = repo.cargar_flujo("p1")
    assert [nodo.id for nodo in nodos] == ["n2", "n3"]
    assert [conexion.id for conexion in conexiones] == ["x2"]


# -- Servicio: duplicados, historial, esquema de salida y copia ------------
