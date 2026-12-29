"""Cuentas del modo servidor: registro, sesión y copia propia."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from etlmaster.servidor.api import crear_app
from etlmaster.servidor.servidor import GestorServidor, modo_servidor_activado


@pytest.fixture
def cliente(tmp_path: Path):
    """Aplicación en modo servidor con raíz temporal."""
    gestor = GestorServidor(tmp_path / "servidor", iniciar_programadores=False)
    with TestClient(crear_app(servidor=gestor)) as cliente:
        yield cliente


def test_modo_servidor_apagado_por_defecto(monkeypatch: pytest.MonkeyPatch) -> None:
    """Sin la variable del entorno no hay modo servidor."""
    monkeypatch.delenv("ETLMASTER_MODO_SERVIDOR", raising=False)
    assert modo_servidor_activado() is False
    monkeypatch.setenv("ETLMASTER_MODO_SERVIDOR", "1")
    assert modo_servidor_activado() is True


def test_registro_sesion_y_proyecto(cliente: TestClient) -> None:
    """La primera cuenta administra y trabaja en su espacio."""
    estado = cliente.get("/api/servidor/estado")
    assert estado.status_code == 200
    assert estado.json()["modo_servidor"] is True
    registro = cliente.post(
        "/api/cuenta/registro",
        json={"correo": "ana@example.com", "contrasena": "clave-larga-123"},
    )
    assert registro.status_code == 201
    creada = cliente.post(
        "/api/proyectos",
        json={"nombre": "De Ana"},
        headers={"X-CSRF-Token": registro.json()["csrf"]},
    )
    assert creada.status_code == 201
    assert creada.json()["nombre"] == "De Ana"


def test_sin_sesion_no_hay_api(cliente: TestClient) -> None:
    """Sin sesión, la API de proyectos responde 401 en llano."""
    respuesta = cliente.get("/api/proyectos")
    assert respuesta.status_code == 401
    assert "Inicia sesión" in respuesta.json()["detail"]
