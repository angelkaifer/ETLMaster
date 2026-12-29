"""Cuerpos de petición de la API: forma validada en el borde.

Cada modelo declara qué campos acepta una ruta y con qué tipo; las
reglas de negocio viven en el servicio de aplicación, no aquí.
"""

from typing import Any

from pydantic import BaseModel, Field


class ProyectoEntrada(BaseModel):
    """Cuerpo de creación o renombrado de proyecto."""

    nombre: str = Field(min_length=1)
    descripcion: str = Field(default="", max_length=2000)


class PlantillaEntrada(BaseModel):
    """Cuerpo de creación de proyecto desde una plantilla."""

    plantilla_id: str
    variante_id: str = ""
    ajuste_columnas: Any = None
    con_ejemplo: bool = False
    # Respuestas a las preguntas simples de una contextualizada;
    # vacío o ausente = saltarlas y crear igual.
    respuestas: dict[str, Any] | None = None


class DuplicarProyectoEntrada(BaseModel):
    """Cuerpo de duplicado de proyecto."""

    con_datos: bool = True


class ArchivarProyectoEntrada(BaseModel):
    """Cuerpo de archivado de proyecto."""

    archivado: bool


class FlujoEntrada(BaseModel):
    """Cuerpo de guardado del flujo del lienzo."""

    nodos: list[dict[str, Any]] = Field(max_length=2000)
    conexiones: list[dict[str, Any]] = Field(max_length=4000)


class InformeEntrada(BaseModel):
    """Cuerpo de creación o edición de un elemento del dashboard.

    Exactamente una fuente: ``salida_id`` en informe, estadística y R;
    en una tarjeta del banco no viaja salida y la edición solo cambia
    el título (la tarjeta se crea enviando la pieza desde el banco).
    """

    nombre: str = Field(min_length=1)
    salida_id: str | None = None
    agrupar: list[str] = Field(default_factory=list)
    medida: str = "contar"
    campo_medida: str | None = None
    tipo: str = "informe"
    campo_base: str | None = None


class PanelDashboardEntrada(BaseModel):
    """Cuerpo de crear/guardar un panel del Dashboard."""

    nombre: str | None = Field(default=None, max_length=120)
    plantilla: str | None = None
    definicion: dict[str, Any] | None = None
    motivo: str = Field(default="Guardado", max_length=200)


class ArranqueDashboardEntrada(BaseModel):
    """Cuerpo opcional de componer desde una salida elegida."""

    salida_id: str | None = None


class InteraccionDashboardEntrada(BaseModel):
    """Cuerpo de recalcular/detalle: definición tal como se ve."""

    definicion: dict[str, Any]
    afectadas: list[str] | None = None
    pieza_id: str | None = None
    # Buscador y orden de la tabla de detalle: el productor
    # busca/ordena sobre todas las filas filtradas, no la muestra.
    buscar: str | None = None
    orden_columna: str | None = None
    orden_direccion: str | None = None
    # Contexto de la cifra pulsada: barra/tramo/territorio
    # (columna + valores) o punto de tendencia (periodo). Se valida
    # en el servicio contra el perfil; nunca se ignora en silencio.
    contexto: dict[str, Any] | None = None


class FotoExportacionEntrada(BaseModel):
    """Cuerpo de componer la foto de exportación.

    La definición viaja tal como se está viendo (periodo, filtros,
    cruce y comparación puestos sin guardar), como en recalcular/
    detalle. Confirmar datos viejos e incluir personales
     son sí/no explícitos; por defecto, no y no.
    """

    definicion: dict[str, Any] | None = None
    confirmar_datos_viejos: bool = False
    incluir_personales: bool = False
    # Marcado se rechaza en llano: exportar no guarda llaves.
    guardar_llave: bool = False
    foto_comparada_id: str | None = None
    # Nivel del mapa mirado por pieza (
    # ): nivel y códigos; el servicio los valida contra
    # los territorios reales y deriva los nombres.
    niveles_mapa: list[dict[str, Any]] = Field(
        default_factory=list, max_length=60)


class ImagenGraficoEntrada(BaseModel):
    """Imagen PNG de un gráfico ECharts, tal como se ve."""

    pieza_id: str = Field(min_length=1, max_length=200)
    png_base64: str = Field(max_length=3_400_000)


class ExportarDocumentoEntrada(FotoExportacionEntrada):
    """Cuerpo de exportar el panel a documento.

    Título del documento e imágenes de los gráficos del cliente;
    las confirmaciones /personales viajan como sí/no explícitos
    y el servidor las exige igual que la foto.
    """

    titulo: str = Field(default="", max_length=200)
    imagenes: list[ImagenGraficoEntrada] = Field(
        default_factory=list, max_length=24)


# Nombre anterior, conservado como alias del documento genérico.
ExportarPdfEntrada = ExportarDocumentoEntrada


class ExportarDatosEntrada(FotoExportacionEntrada):
    """Cuerpo de exportar los datos del detalle visible.

    Título y formato de datos cerrado (CSV o Excel); sin imágenes
    de gráficos, que no viajan en los datos. Las confirmaciones
    /personales viajan como sí/no explícitos y el servidor las
    exige igual que la foto.
    """

    titulo: str = Field(default="", max_length=200)
    formato_datos: str = Field(
        default="csv", pattern="^(csv|xlsx)$")


class NombrePrevistoExportacionEntrada(FotoExportacionEntrada):
    """Cuerpo del nombre previsto fiel de compartir.

    Título tecleado, formato cerrado e incluir personales sí/no:
    el servidor compone el mismo nombre que llevará el archivo
    real, sin registrar nada.
    """

    titulo: str = Field(default="", max_length=200)
    formato: str = Field(
        default="pdf", pattern="^(pdf|png|html|csv|xlsx)$")


class MarcasPersonalesEntrada(BaseModel):
    """Cuerpo de confirmar marcas de personales en lote.

    Cada marca dice columna, estado (personal/se_puede_ensenar) y
    origen; destapar lo que hoy se oculta exige
    ``confirmar_ensenar`` expreso y el servidor lo exige igual.
    """

    marcas: list[dict[str, Any]]
    confirmar_ensenar: bool = False


class MarcaPersonalEntrada(BaseModel):
    """Cuerpo de cambiar una sola marca de personal."""

    columna: str = Field(min_length=1, max_length=200)
    estado: str = Field(min_length=1, max_length=50)
    origen: str = "puesta_a_mano"
    confirmar_ensenar: bool = False


class AsistenteProteccionEntrada(BaseModel):
    """Cuerpo de terminar/saltar el asistente.

    Resultado cerrado y pasos saltados cerrados; saltar no
    confirma nada y queda declarado en la tarjeta de Ajustes.
    """

    resultado: str = Field(min_length=1, max_length=50)
    pasos_saltados: list[str] = []


class CadenciaFuenteEntrada(BaseModel):
    """Cuerpo de declarar la cadencia de una fuente.

    Se resuelve por salida y nombre visible: el id técnico de la
    fuente no viaja en el payload del Dashboard.
    ``cadencia_dias`` nulo quita la cadencia declarada.
    """

    salida_id: str = Field(min_length=1)
    nombre_fuente: str = Field(min_length=1, max_length=500)
    cadencia_dias: int | None = None


class ContrasenaFuenteEntrada(BaseModel):
    """Contraseña de una BD, pedida en el momento al actualizar.

    Viaja solo en el cuerpo de la petición inicial, asociada por
    nombre visible y tabla (el id técnico no viaja); la tecleada
    no se guarda, no se devuelve y no queda en registros. Sin
    teclear, se usa la llave ya guardada de la fuente si la tiene
    (llavero en local, cifrada por cuenta en servidor).
    ``contrasena`` nula o ausente y sin llave guardada deja esa
    fuente sin tocar y declarada. ``guardar_llave`` marcado se
    rechaza en llano: al actualizar la tecleada no se guarda;
    solo al cargar con su casilla o en Ajustes, «Llaves de
    fuentes».
    """

    nombre: str = Field(min_length=1, max_length=500)
    tabla: str = Field(default="", max_length=500)
    contrasena: str | None = Field(default=None, max_length=2000)
    guardar_llave: bool = False


class LlaveFuenteEntrada(BaseModel):
    """Llave de una fuente para guardarla desatendida.

    Viaja solo en el cuerpo de esta petición: el valor no se
    devuelve nunca, ni queda en registros; en local vive en el
    llavero del sistema y en servidor cifrado por cuenta.
    """

    llave: str = Field(min_length=1, max_length=2000)


class ActualizarAhoraEntrada(BaseModel):
    """Cuerpo de «Actualizar ahora».

    Nombra la salida que se mira; el servidor resuelve sus
    alimentadoras. ``solo_recalcular`` es la elección declarada de
    no traer nada cuando ninguna fuente se puede traer desde aquí.
    """

    salida_id: str = Field(min_length=1)
    contrasenas: list[ContrasenaFuenteEntrada] = Field(
        default_factory=list, max_length=50)
    solo_recalcular: bool = False
    # Marcado se rechaza en llano, nunca se ignora.
    guardar_llave: bool = False


class ReglaAvisoEntrada(BaseModel):
    """Cuerpo de crear/editar una regla de aviso.

    La regla viaja como documento y la valida el servicio en el
    borde con errores en llano; aquí solo se exige su forma general.
    """

    regla: dict[str, Any]
    confirmar_duplicada: bool = False


class PropuestaAvisoEntrada(BaseModel):
    """Cuerpo de pedir propuesta de umbral/importancia (no guarda)."""

    datos: dict[str, Any]


class VistaPreviaAvisoEntrada(BaseModel):
    """Cuerpo de vista previa: regla sin guardar o una guardada."""

    regla: dict[str, Any] | None = None
    regla_id: str | None = None


class CopiarPanelEntrada(BaseModel):
    """Cuerpo de copiar un panel a otro proyecto."""

    proyecto_destino_id: str


class DestinoCarpetaEntrada(BaseModel):
    """Destino carpeta declarado por programación.

    Carpeta completa (en servidor, del servidor y contenida en la
    cuenta), salida del proyecto y formato de (CSV, Excel o
    HTML congelado). Personales ocultos por defecto; incluirlos
    solo con sí expreso. El servicio lo valida en llano.
    """

    carpeta: str = Field(min_length=1, max_length=1000)
    salida_id: str = Field(min_length=1, max_length=200)
    formato: str = Field(default="csv", max_length=20)
    incluir_personales: bool = False


class ProgramacionEntrada(BaseModel):
    """Cuerpo de creación o edición de una programación.

    La hora viaja como «HH:MM» de pared en hora del sistema del
    equipo donde corre ETLMaster, tal cual la
    eligió la persona; el servicio la valida en llano.
    """

    nombre: str = Field(min_length=1, max_length=200)
    frecuencia: str
    hora: str
    # Varias horas el mismo día («HH:MM»); si viene, manda
    # sobre «hora» (que sigue viajando como la primera, compatibilidad
    # con clientes anteriores que solo mandan una).
    horas: list[str] | None = None
    dia_semana: int | None = None
    dia_mes: int | None = None
    # Destino carpeta; nulo expreso lo quita y ausente (un
    # cliente anterior) no toca el destino ya declarado al editar.
    destino: DestinoCarpetaEntrada | None = None


class ActivarProgramacionEntrada(BaseModel):
    """Cuerpo de activar o pausar una programación."""

    activa: bool


class InstalarREntrada(BaseModel):
    """Cuerpo de instalación guiada de R: exige consentimiento expreso."""

    consentimiento: bool = False


class BaseDatosEntrada(BaseModel):
    """Cuerpo de conexión a una base de datos.

    La contraseña tecleada no se guarda salvo que se marque
    ``guardar_llave`` al cargar: entonces vive en el llavero
    del sistema en local o cifrada por cuenta en servidor, nunca
    en la base ni en el proyecto. Al probar o al escribir,
    ``guardar_llave`` se rechaza en llano: probar no guarda y la
    contraseña de escritura no se guarda ni reutiliza la llave
    de leer.
    """

    tipo: str
    servidor: str | None = None
    puerto: int | None = None
    base_datos: str | None = None
    usuario: str | None = None
    contrasena: str | None = Field(default=None, max_length=2000)
    tabla: str | None = None
    guardar_llave: bool = False


class ExportarBdEntrada(BaseDatosEntrada):
    """Cuerpo de exportación de una salida a base de datos.

    Escritura separada de traer datos: su contraseña se pide otra
    vez, no se guarda y no reutiliza la llave guardada para leer;
    ``guardar_llave`` heredado se rechaza si viene marcado.
    """

    tabla_destino: str = ""
    modo: str = "insertar"
    clave: list[str] = Field(default_factory=list)
    # Confirmación expresa de escritura: sin ella no se
    # escribe; la previa y probar conexión no la necesitan.
    confirmado: bool = False


class ApiWebEntrada(BaseModel):
    """Cuerpo de carga desde una API web.

    ``clave`` tecleada solo viaja en esta petición y no se guarda
    salvo que se marque ``guardar_llave`` al cargar: entonces
    queda como llave de la fuente en el llavero del sistema en
    local o cifrada por cuenta en servidor, nunca en la base ni
    en el proyecto, para la pasada automática. Nunca se
    devuelve. En la vista previa la casilla ya marcada no se
    ignora: no se guarda todavía y la nota declara que surtirá
    al cargar.
    """

    direccion: str
    pide_clave: bool = False
    clave: str | None = Field(default=None, max_length=2000)
    guardar_llave: bool = False


class UrlEntrada(BaseModel):
    """Cuerpo de carga desde la dirección web de un archivo.

    Sin credencial que guardar: ``guardar_llave`` marcado se
    rechaza en llano, nunca se ignora.
    """

    direccion: str
    guardar_llave: bool = False


class SheetsEntrada(BaseModel):
    """Cuerpo de carga de una pestaña de Google Sheets.

    Entra con OAuth, sin llave de fuente: ``guardar_llave``
    marcado se rechaza en llano, nunca se ignora.
    """

    hoja_id: str = ""
    direccion: str = ""
    pestana: str = ""
    guardar_llave: bool = False


class PreviaImpactoEntrada(BaseModel):
    """Cuerpo de la previa de impacto de un paso sin guardar.

    ``guardar_llave`` marcado, arriba o dentro de ``parametros``,
    se rechaza en llano: la previa no guarda ninguna llave.
    """

    accion: str
    parametros: dict[str, Any] = {}
    entradas: list[str] = []
    tamano_muestra: int = 1000
    nodo_id: str | None = None
    guardar_llave: bool = False


class EjecutarEntrada(BaseModel):
    """Cuerpo opcional de ejecutar: alcance parcial o completa.

    Sin cuerpo, con ``{}`` o con los dos campos a ``None`` es la
    transformación completa, como siempre. Con ``hasta_nodo_id`` es la
    parcial hasta ese paso y sus ancestros; con ``desde_nodo_id``, la
    parcial desde ese paso y sus descendientes; con ``solo_nodo_id``,
    solo ese paso sobre sus entradas guardadas y al día. Más de un
    alcance a la vez lo rechaza el servicio en lenguaje llano.
    """

    hasta_nodo_id: str | None = None
    desde_nodo_id: str | None = None
    solo_nodo_id: str | None = None


class DeducirEjemplosEntrada(BaseModel):
    """Cuerpo para deducir una columna desde ejemplos."""

    entrada_nodo_id: str
    ejemplos: list[dict[str, Any]]
    nueva_columna: str


class FotoEntrada(BaseModel):
    """Cuerpo para guardar una foto congelada de una salida.

    ``guardar_llave`` marcado se rechaza en llano: guardar la
    foto no guarda ninguna llave de fuente.
    """

    nombre: str = ""
    fecha_foto: str = ""
    confirmar_antiguo: bool = False
    guardar_llave: bool = False


class BancoEntrada(BaseModel):
    """Cuerpo de guardado del banco de construcción de resultados."""

    piezas: list[dict[str, Any]] = Field(max_length=500)
    cables: list[dict[str, Any]] = Field(max_length=1000)


class PreviaBancoEntrada(BaseModel):
    """Borrador de una pieza para su previa al pie, sin guardar."""

    pieza: dict[str, Any]
    probar_codigo: bool = False


class EjecutarBancoEntrada(BaseModel):
    """Cuerpo opcional de ejecutar el banco: todo o hasta una pieza."""

    hasta_pieza_id: str | None = None


class EnviarDashboardEntrada(BaseModel):
    """Cuerpo opcional de enviar una pieza al dashboard: su título."""

    nombre: str | None = Field(default=None, max_length=200)


class PreguntaBancoEntrada(BaseModel):
    """Cuerpo de crear piezas desde una pregunta guiada."""

    pregunta_id: str
    salida_id: str = ""


class ComponenteBancoEntrada(BaseModel):
    """Cuerpo de guardar un componente propio del banco."""

    nombre: str = Field(min_length=1, max_length=200)
    hasta_pieza_id: str | None = None


class CopiaEntrada(BaseModel):
    """Cuerpo de exportación de copia congelada de informe.

    ``guardar_llave`` marcado se rechaza en llano: exportar la
    copia no guarda ninguna llave.
    """

    formato: str
    confirmar_antiguo: bool = False
    guardar_llave: bool = False


class CuentaEntrada(BaseModel):
    """Cuerpo de registro o inicio de sesión (modo servidor)."""

    correo: str = Field(max_length=320)
    contrasena: str = Field(max_length=256)


class AdminCuentaEntrada(BaseModel):
    """Alta de cuenta desde el panel de administración."""

    correo: str = Field(max_length=320)
    contrasena: str = Field(max_length=256)
    rol: str = Field(default="usuario", max_length=20)


class AdminAccionEntrada(BaseModel):
    """Acción del panel sobre una cuenta (rol, activa, cuota, borrar)."""

    correo: str = Field(max_length=320)
    rol: str = Field(default="", max_length=20)
    activa: bool | None = None
    cuota_mb: int | None = Field(default=None, ge=0, le=1_000_000)


class AdminRestablecerEntrada(BaseModel):
    """Restablecer la contraseña de una cuenta."""

    correo: str = Field(max_length=320)
    contrasena: str = Field(max_length=256)


class CambioContrasenaEntrada(BaseModel):
    """Cuerpo de cambio de contraseña de la propia cuenta."""

    actual: str = Field(max_length=256)
    nueva: str = Field(max_length=256)
