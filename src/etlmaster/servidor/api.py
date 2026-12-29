"""Transporte HTTP de ETLMaster: API FastAPI fina sobre el servicio de aplicación.

La API no contiene reglas de negocio: valida la forma de la petición, llama al
servicio inyectado y traduce sus errores (ValueError con texto llano) a códigos
HTTP. Las respuestas del servicio pueden venir como dicts ya listos o como
objetos del dominio; aquí se serializan a JSON de forma uniforme.

Las rutas viven por oficio en ``api_rutas_*``; los cuerpos de
petición en ``api_modelos``, las piezas compartidas en
``api_comun`` y la guardia de acceso en ``api_guardia``. La
página principal es ``frontend/index.html``, el resto de páginas
se sirve bajo ``/frontend/`` y los activos bajo ``/activos/``,
desde la raíz del proyecto o desde dentro del paquete instalado.
"""

from typing import Any

from fastapi import FastAPI

from etlmaster import __version__

from .api_comun import (  # noqa: F401
    _servicio_por_defecto,
    _ServicioPorPeticion,
)
from .api_guardia import (  # noqa: F401
    _instalar_guardia_local,
)
from .api_modelos import (  # noqa: F401
    ActivarProgramacionEntrada,
    ActualizarAhoraEntrada,
    AdminAccionEntrada,
    AdminCuentaEntrada,
    AdminRestablecerEntrada,
    ApiWebEntrada,
    ArchivarProyectoEntrada,
    ArranqueDashboardEntrada,
    AsistenteProteccionEntrada,
    BancoEntrada,
    BaseDatosEntrada,
    CadenciaFuenteEntrada,
    CambioContrasenaEntrada,
    ComponenteBancoEntrada,
    ContrasenaFuenteEntrada,
    CopiaEntrada,
    CopiarPanelEntrada,
    CuentaEntrada,
    DeducirEjemplosEntrada,
    DestinoCarpetaEntrada,
    DuplicarProyectoEntrada,
    EjecutarBancoEntrada,
    EjecutarEntrada,
    EnviarDashboardEntrada,
    ExportarBdEntrada,
    ExportarDatosEntrada,
    ExportarDocumentoEntrada,
    ExportarPdfEntrada,
    FlujoEntrada,
    FotoEntrada,
    FotoExportacionEntrada,
    ImagenGraficoEntrada,
    InformeEntrada,
    InstalarREntrada,
    InteraccionDashboardEntrada,
    LlaveFuenteEntrada,
    MarcaPersonalEntrada,
    MarcasPersonalesEntrada,
    NombrePrevistoExportacionEntrada,
    PanelDashboardEntrada,
    PlantillaEntrada,
    PreguntaBancoEntrada,
    PreviaBancoEntrada,
    PreviaImpactoEntrada,
    ProgramacionEntrada,
    PropuestaAvisoEntrada,
    ProyectoEntrada,
    ReglaAvisoEntrada,
    SheetsEntrada,
    UrlEntrada,
    VistaPreviaAvisoEntrada,
)
from .api_rutas_banco import (  # noqa: F401
    _registrar_rutas_banco,
)
from .api_rutas_cuenta import (  # noqa: F401
    _registrar_rutas_cuenta,
)
from .api_rutas_dashboard import (  # noqa: F401
    _registrar_rutas_dashboard,
)
from .api_rutas_exportacion import (  # noqa: F401
    _registrar_rutas_exportacion,
)
from .api_rutas_informes import (  # noqa: F401
    _registrar_rutas_informes,
)
from .api_rutas_proyectos import (  # noqa: F401
    _registrar_rutas_proyectos,
)
from .api_rutas_trabajo import (  # noqa: F401
    _registrar_rutas_trabajo,
)


def crear_app(servicio: Any = None, servidor: Any = None) -> FastAPI:
    """Crea la aplicación FastAPI de ETLMaster.

    Args:
        servicio: servicio de aplicación inyectado (modo local); si es
            None y no hay modo servidor, se crea el real desde la
            configuración.
        servidor: gestor de cuentas del modo servidor multi-cliente.
            Si es None y el entorno activa
            ``ETLMASTER_MODO_SERVIDOR=1`` sin servicio inyectado, se
            crea desde la configuración y se arrancan los
            programadores de todas las cuentas.

    Returns:
        Aplicación FastAPI con la interfaz y las rutas /api del contrato.
    """
    gestor = servidor
    if gestor is None and servicio is None:
        from etlmaster.servidor.servidor import (
            gestor_desde_config,
            modo_servidor_activado,
        )

        if modo_servidor_activado():
            gestor = gestor_desde_config()
            gestor.iniciar_todos_los_programadores()
    if gestor is not None:
        # Cada petición habla con el servicio de su cuenta (proxy).
        servicio = _ServicioPorPeticion()
    elif servicio is None:
        servicio = _servicio_por_defecto()
    # Sin /docs ni /openapi.json: la interfaz es la única puerta y el
    # mapa de rutas no se publica.
    app = FastAPI(
        title="ETLMaster", version=__version__, docs_url=None, redoc_url=None, openapi_url=None
    )
    _instalar_guardia_local(app, gestor)
    from starlette.middleware.gzip import GZipMiddleware

    app.add_middleware(GZipMiddleware, minimum_size=1024)
    _registrar_rutas_cuenta(app, servicio, gestor)
    _registrar_rutas_proyectos(app, servicio, gestor)
    _registrar_rutas_trabajo(app, servicio, gestor)
    _registrar_rutas_banco(app, servicio, gestor)
    _registrar_rutas_dashboard(app, servicio, gestor)
    _registrar_rutas_exportacion(app, servicio, gestor)
    _registrar_rutas_informes(app, servicio, gestor)
    return app


__all__ = [
    "crear_app",
    "ProyectoEntrada",
    "PlantillaEntrada",
    "DuplicarProyectoEntrada",
    "ArchivarProyectoEntrada",
    "FlujoEntrada",
    "InformeEntrada",
    "PanelDashboardEntrada",
    "ArranqueDashboardEntrada",
    "InteraccionDashboardEntrada",
    "FotoExportacionEntrada",
    "ImagenGraficoEntrada",
    "ExportarDocumentoEntrada",
    "ExportarPdfEntrada",
    "ExportarDatosEntrada",
    "NombrePrevistoExportacionEntrada",
    "MarcasPersonalesEntrada",
    "MarcaPersonalEntrada",
    "AsistenteProteccionEntrada",
    "CadenciaFuenteEntrada",
    "ContrasenaFuenteEntrada",
    "LlaveFuenteEntrada",
    "ActualizarAhoraEntrada",
    "ReglaAvisoEntrada",
    "PropuestaAvisoEntrada",
    "VistaPreviaAvisoEntrada",
    "CopiarPanelEntrada",
    "DestinoCarpetaEntrada",
    "ProgramacionEntrada",
    "ActivarProgramacionEntrada",
    "InstalarREntrada",
    "BaseDatosEntrada",
    "ExportarBdEntrada",
    "ApiWebEntrada",
    "UrlEntrada",
    "SheetsEntrada",
    "PreviaImpactoEntrada",
    "EjecutarEntrada",
    "DeducirEjemplosEntrada",
    "FotoEntrada",
    "BancoEntrada",
    "PreviaBancoEntrada",
    "EjecutarBancoEntrada",
    "EnviarDashboardEntrada",
    "PreguntaBancoEntrada",
    "ComponenteBancoEntrada",
    "CopiaEntrada",
    "CuentaEntrada",
    "AdminCuentaEntrada",
    "AdminAccionEntrada",
    "AdminRestablecerEntrada",
    "CambioContrasenaEntrada",
]
