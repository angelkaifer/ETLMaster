"""Banco de cálculo y salida al Dashboard.

Guardar y ejecutar el banco (ejecutar deja en el Dashboard lo
conectado a la pieza Salida), su previa e inspección y los
componentes reutilizables.
"""

from typing import Any

from .api_comun import _a_jsonable
from .api_modelos import (
    BancoEntrada,
    ComponenteBancoEntrada,
    EjecutarBancoEntrada,
    EnviarDashboardEntrada,
    PreguntaBancoEntrada,
    PreviaBancoEntrada,
)


def _registrar_rutas_banco(app: Any, servicio: Any, gestor: Any) -> None:
    """Registra estas rutas en la aplicación."""
    # Banco de construcción de resultados: justo debajo de las
    # salidas en la etapa Salida. Ejecutar el banco deja en el
    # Dashboard lo conectado a la pieza Salida, una tarjeta por
    # pieza; sin redirección automática.
    @app.get("/api/proyectos/{proyecto_id}/banco")
    def obtener_banco(proyecto_id: str) -> Any:
        """Banco con piezas, cables, estados y salidas disponibles."""
        return _a_jsonable(servicio.obtener_banco(proyecto_id))

    @app.put("/api/proyectos/{proyecto_id}/banco")
    def guardar_banco(proyecto_id: str, entrada: BancoEntrada) -> Any:
        """Guarda el grafo del banco entero, validado en llano."""
        return _a_jsonable(servicio.guardar_banco(proyecto_id, entrada.piezas, entrada.cables))

    @app.post("/api/proyectos/{proyecto_id}/banco/desde-pregunta", status_code=201)
    def crear_desde_pregunta(proyecto_id: str, entrada: PreguntaBancoEntrada) -> Any:
        return _a_jsonable(
            servicio.crear_pieza_desde_pregunta(proyecto_id, entrada.pregunta_id, entrada.salida_id)
        )

    @app.post("/api/proyectos/{proyecto_id}/banco/ejecutar")
    def ejecutar_banco(proyecto_id: str, entrada: EjecutarBancoEntrada | None = None) -> Any:
        """Ejecuta todo el banco o hasta una pieza y sus ancestros.

        Ejecutar todo —o hasta la pieza Salida— deja el Dashboard
        exactamente con lo conectado a la pieza Salida.
        """
        hasta = entrada.hasta_pieza_id if entrada else None
        return _a_jsonable(servicio.ejecutar_banco(proyecto_id, hasta))

    @app.post("/api/proyectos/{proyecto_id}/banco/previa")
    def previa_banco(proyecto_id: str, entrada: PreviaBancoEntrada) -> Any:
        """Previa del borrador de una pieza, sin guardar ni aplicar."""
        return _a_jsonable(
            servicio.previa_pieza_banco(
                proyecto_id, entrada.pieza, probar_codigo=entrada.probar_codigo
            )
        )

    @app.get("/api/proyectos/{proyecto_id}/banco/inspeccion")
    def inspeccionar_banco(
        proyecto_id: str,
        pieza_id: str | None = None,
        cable_id: str | None = None,
        limite: int = 50,
        desde: int = 0,
    ) -> Any:
        """«Datos que pasan aquí» de una pieza o un cable, paginado."""
        return _a_jsonable(
            servicio.inspeccionar_banco(
                proyecto_id,
                pieza_id=pieza_id,
                cable_id=cable_id,
                limite=limite,
                desde=desde,
            )
        )

    @app.post(
        "/api/proyectos/{proyecto_id}/banco/piezas/{pieza_id}/enviar-dashboard",
        status_code=201,
    )
    def enviar_pieza_dashboard(
        proyecto_id: str,
        pieza_id: str,
        entrada: EnviarDashboardEntrada | None = None,
    ) -> Any:
        """Envía el resultado apto de una pieza al dashboard.

        Solo crea tarjeta lo conectado por cable a la pieza «Salida
        a Dashboard», la única salida; sin conectar, esta vía solo
        actualiza una tarjeta ya vinculada («Actualizar desde el
        banco»). Una tarjeta por pieza: ejecutar el banco la crea o
        la actualiza.
        Responde con el aviso en llano y la tarjeta; no redirige.
        """
        return _a_jsonable(
            servicio.enviar_pieza_dashboard(
                proyecto_id, pieza_id, entrada.nombre if entrada else None,
                exigir_salida_o_vinculada=True,
            )
        )

    @app.get("/api/proyectos/{proyecto_id}/banco/piezas/{pieza_id}/codigo-r")
    def codigo_r_banco(proyecto_id: str, pieza_id: str) -> Any:
        """Código R visible y copiable de una pieza."""
        return _a_jsonable(servicio.codigo_r_banco(proyecto_id, pieza_id))

    @app.post("/api/proyectos/{proyecto_id}/banco/componentes", status_code=201)
    def guardar_componente_banco(proyecto_id: str, entrada: ComponenteBancoEntrada) -> Any:
        """Guarda el trozo como componente propio reutilizable."""
        return _a_jsonable(
            servicio.guardar_componente_banco(proyecto_id, entrada.nombre, entrada.hasta_pieza_id)
        )

    @app.post("/api/proyectos/{proyecto_id}/banco/componentes/{componente_id}/insertar")
    def insertar_componente_banco(proyecto_id: str, componente_id: str) -> Any:
        """Inserta una copia del componente en el lienzo del banco."""
        return _a_jsonable(servicio.insertar_componente_banco(proyecto_id, componente_id))

    @app.delete("/api/proyectos/{proyecto_id}/banco/componentes/{componente_id}")
    def borrar_componente_banco(proyecto_id: str, componente_id: str) -> Any:
        """Quita un componente de la paleta del proyecto."""
        return _a_jsonable(servicio.borrar_componente_banco(proyecto_id, componente_id))

    @app.get("/api/proyectos/{proyecto_id}/informes/resumen")
    def resumen_informes(proyecto_id: str) -> Any:
        """Resumen ligero de informes para la sección de Salida."""
        return _a_jsonable(servicio.resumen_informes(proyecto_id))
