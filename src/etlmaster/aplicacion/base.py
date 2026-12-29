"""Arranque del servicio y vigencia de lo ejecutado.

Dependencias inyectadas (repositorio y reloj), cierre de lo que
quedó interrumpido y la cuenta de qué pasos siguen al día por
huella encadenada. También el estado de R y del extra Parquet.
"""

import contextlib
import math
import threading
import time
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from etlmaster.dashboard.ejecucion import (
    FILAS_MUESTRA_PREPARAR,
    componentes_y_huellas,
    motivo_cambio,
    validar_tamano_muestra_preparar,
)
from etlmaster.datos.registro import ActorRegistro
from etlmaster.dominio.constantes import TIPOS_ARCHIVO
from etlmaster.dominio.dominio import Carga, Fuente, Nodo, Proyecto, Salida
from etlmaster.dominio.informes import Informe, ResultadoPaso
from etlmaster.dominio.tipos import Tabla, aviso_tipos
from etlmaster.trabajo.flujo_ejecucion import ejecutar_flujo
from etlmaster.trabajo.panel_datos import DatosPanel, preparar_fuente

from .comun import (
    DURACION_MAXIMA_PASADA_SEGUNDOS,
    ESPERA_REINTENTO_PASADA_SEGUNDOS,
    _columnas_a_dicts,
    _etiqueta_ejecucion,
)
from .resumenes import _alcance_completa, _alcance_de_resumen, _estado_datos
from .secretos import _sin_secretos


class _Base:
    def __init__(
        self,
        repo: Any,
        reloj: Callable[[], datetime] | None = None,
        retencion_cargas: int | None = None,
        motor_r: Any = None,
        extra_parquet: Any = None,
        zona_programar: Any = None,
        datos_dir: str | Path | None = None,
        modo_servidor: bool = False,
        programador_externo: bool = False,
        notificador: Callable[[str, str], dict] | None = None,
        espera_reintento_pasada_segundos: float = (
            ESPERA_REINTENTO_PASADA_SEGUNDOS),
        duracion_maxima_pasada_segundos: float = (
            DURACION_MAXIMA_PASADA_SEGUNDOS),
        dormir_pasada: Callable[[float], None] | None = None,
        reloj_monotonico: Callable[[], float] | None = None,
        llavero: Any = None,
        llave_maestra: str | None = None,
        cuenta_id: str | None = None,
    ) -> None:
        """Guarda las dependencias inyectadas.

        Args:
            repo: repositorio que implementa el puerto ``Repositorio``.
            reloj: función que da la fecha y hora actual consciente de zona;
                por defecto, la hora UTC del servidor.
            retencion_cargas: cargas que se conservan por fuente; 0 conserva
                todas. Si no se pasa, se lee de la configuración.
            motor_r: motor que implementa el puerto ``MotorR``; si no se
                pasa, el real por ``Rscript`` con la configuración del
                entorno. El dashboard funciona perfecto sin R: solo las
                piezas del banco que contrastan con R lo necesitan.
            extra_parquet: extra opcional Parquet (detección e
                instalación guiada como R); si no se pasa, el real
                con la carpeta de datos de la configuración.
            zona_programar: zona horaria de «6 · Programar»; si no se
                pasa, la del sistema operativo del equipo donde
                corre ETLMaster, detectada en cada uso.
                Solo Programar: las fechas de negocio siguen en
                Europe/Madrid.
            datos_dir: carpeta de datos propia de este servicio. En
                modo servidor es la de la cuenta: token de Google,
                biblioteca de paquetes de R y temporales de R viven
                ahí y no se comparten con otras cuentas. Sin pasarla,
                la de la configuración como siempre.
            modo_servidor: True en el servicio multi-cliente; la
                instalación automática de R y de Parquet queda
                desactivada (solo quien administra el servidor puede
                instalarlos fuera de la aplicación).
            programador_externo: True en local cuando el programador
                de pasadas ya corre en otro proceso sobre esta misma
                base: este servicio no arranca
                otro ni cierra como interrumpido lo que ese proceso
                vivo tenga en curso. El CLI lo pone según el cerrojo
                de instancia única y lo quita si toma el relevo.
            notificador: aviso del sistema inyectable para la
                pasada programada que no se ejecuta; por
                defecto, la notificación del sistema operativo en
                local y declarada no disponible en servidor. Nunca
                correo.
            espera_reintento_pasada_segundos: espera declarada antes
                del único reintento al traer.
            duracion_maxima_pasada_segundos: tope declarado de la
                pasada; al alcanzarlo se detiene entre pasos.
            dormir_pasada: cómo esperar el reintento; inyectable
                para tests sin esperas reales.
            reloj_monotonico: reloj del tope; inyectable en tests.
            llavero: backend de llaves guardadas inyectable;
                en local, por defecto el llavero del sistema
                operativo. En servidor manda el cifrado por cuenta
                y este parámetro no se usa.
            llave_maestra: maestra del servidor para cifrar llaves
                por cuenta; si no se pasa, la de
                ``ETLMASTER_LLAVE_MAESTRA``. Solo servidor.
            cuenta_id: cuenta dueña en modo servidor, para derivar
                su clave de llaves; la deja el gestor. Solo servidor.

        Raises:
            ValueError: si la retención es negativa.
        """
        self.repo = repo
        self.reloj = reloj or (lambda: datetime.now(UTC))
        self._zona_programar_inyectada = zona_programar
        self.datos_dir = Path(datos_dir).expanduser() if datos_dir else None
        self.modo_servidor = modo_servidor
        self.programador_externo = programador_externo
        self._notificador = notificador
        # NaN/infinito no son una espera ni un tope: NaN pasaba
        # las comparaciones y rompía al listar programaciones.
        if isinstance(espera_reintento_pasada_segundos, bool) or \
                not isinstance(
                    espera_reintento_pasada_segundos, (int, float)) or \
                not math.isfinite(espera_reintento_pasada_segundos) or \
                espera_reintento_pasada_segundos < 0:
            raise ValueError(
                "La espera del reintento de la pasada tiene que ser "
                "un número finito no negativo.")
        if isinstance(duracion_maxima_pasada_segundos, bool) or \
                not isinstance(
                    duracion_maxima_pasada_segundos, (int, float)) or \
                not math.isfinite(duracion_maxima_pasada_segundos) or \
                duracion_maxima_pasada_segundos <= 0:
            raise ValueError(
                "El tope de duración de la pasada tiene que ser un "
                "número finito mayor que cero.")
        self.espera_reintento_pasada_segundos = float(
            espera_reintento_pasada_segundos)
        self.duracion_maxima_pasada_segundos = float(
            duracion_maxima_pasada_segundos)
        self._dormir_pasada = dormir_pasada or time.sleep
        self._reloj_monotonico = reloj_monotonico or time.monotonic
        # llaves guardadas: backend inyectable en local; en
        # servidor se construye por cuenta al primer uso.
        self._llavero_inyectado = llavero
        self._llave_maestra_inyectada = llave_maestra
        self.cuenta_id = cuenta_id
        self._backend_llaves_cache: Any = None
        self.comprobar_cuota_carga = None
        # En modo servidor, el gestor deja aquí cómo revalidar en la
        # base de cuentas que la cuenta sigue activa. El programador
        # lo consulta antes de ejecutar: desactivar la cuenta desde
        # otro proceso (la CLI) no puede parar este hilo, así que sin
        # revalidar seguiría ejecutando sus programaciones.
        self.comprobar_cuenta_activa = None
        # servidor: cuota con mensaje según el momento (pasada
        # o archivo destino) y turno compartido entre cuentas. Los
        # deja el gestor; en local quedan a None y nada cambia. El
        # máximo declarado se enseña en «6 · Programar» tal cual.
        self.comprobar_cuota_pasada = None
        self.turno_pasada_servidor = None
        self.max_pasadas_simultaneas_servidor = 2
        # Una pasada a la vez por cuenta en servidor: dos proyectos
        # de la misma cuenta a la misma hora esperan turno en vez
        # de picar a la vez sobre la misma base y la misma cuota.
        self._cerrojo_pasada_cuenta = threading.Lock()
        # Cuenta dueña de este servicio en modo servidor
        # (la deja el gestor); firma los hechos sin petición en
        # curso, como los del programador. En local no hay cuenta:
        # firma «este equipo» y nunca se inventa un nombre.
        self.cuenta_duena: ActorRegistro | None = None
        # Fallo de registro declarado sin perder lo ya hecho
        # Se enseña al listar el registro.
        self._fallo_registro_declaracion: str | None = None
        if motor_r is None:
            from etlmaster.banco_r.r_externo import MotorRscript
            from etlmaster.servidor.config import obtener_config

            config_r = obtener_config()
            motor_r = MotorRscript(
                rscript_path=config_r.rscript,
                datos_dir=self.datos_dir or config_r.datos_dir or None,
                modo_servidor=modo_servidor,
            )
        self.motor_r = motor_r
        if extra_parquet is None:
            from etlmaster.entrada.parquet_opcional import ExtraParquet
            from etlmaster.servidor.config import obtener_config

            extra_parquet = ExtraParquet(
                datos_dir=self.datos_dir or obtener_config().datos_dir or None
            )
        self.extra_parquet = extra_parquet
        if retencion_cargas is None:
            from etlmaster.servidor.config import obtener_config

            retencion_cargas = obtener_config().retencion_cargas
        if retencion_cargas < 0:
            raise ValueError(
                "La retención de cargas no puede ser negativa: "
                "0 conserva todas y N conserva las N más recientes."
            )
        self.retencion_cargas = retencion_cargas
        # Caché por carga: una carga es inmutable (recargar crea otra), así
        # que su tabla en bruto y su aviso de tipos se calculan una vez y
        # se reutilizan en cada ejecución, vista previa y dashboard.
        self._cache_cargas: dict[str, tuple[Tabla, dict]] = {}
        # Sugerencia «Repetir por sede» por (carga, columna): la
        # carga es inmutable y contar sus valores distintos
        # cargaba las 500.000 filas en cada lectura del flujo
        # (abrir Trabajo, guardar al conectar), compitiendo por
        # la CPU con la ejecución y su sondeo de estado.
        self._cache_sugerencia_repetir: dict[
            tuple[str, str], tuple[int, list[str]]] = {}
        # Caché del panel por carga: las filas preparadas (error, búsqueda,
        # claves de orden) de una carga inmutable se calculan una vez; se
        # calienta al detallar la fuente, que es lo que la interfaz carga
        # antes de que se pidan los datos. Acotada por filas preparadas.
        self._cache_panel: dict[tuple, DatosPanel] = {}
        # Filas y
        # perfil de una salida final se reutilizan entre peticiones
        # del Dashboard solo si la huella del resultado guardado es
        # la misma; huella distinta recarga y reperfila, ninguna
        # cifra vieja sobrevive. Acotada para no
        # agravar la memoria: como mucho 4 salidas y 500.000
        # filas cacheadas en total (el límite de Llegada: una
        # salida dentro del límite cabe entera y es la única
        # grande; con el tope anterior de 250.000 nunca entraba
        # y cada petición de pieza recargaba y reperfilaba las
        # 500.000, en paralelo, hasta no responder). Solo memoria
        # de este servicio (en modo servidor, de esta cuenta: no
        # cruza cuentas ni se guarda en disco).
        self._cache_salidas_dashboard: dict[tuple[str, str, str], dict] = {}
        self._cerrojo_cache_dashboard = threading.Lock()
        # Vuelo único de carga: las peticiones de piezas llegan en
        # paralelo y comparten una sola carga de la salida; sin
        # esto cada una cargaba las 500.000 filas a la vez.
        self._cargas_dashboard: dict[tuple[str, str, str],
                                     threading.Lock] = {}
        # El agregado de
        # una salida que supera el tope seguro se calcula en UNA
        # pasada en flujo por resultado guardado y lo comparten las
        # piezas y las recargas; antes cada pieza recorría el
        # millón entero y agregar no aterrizaba. Clave por id de
        # resultado (ejecución nueva = resultado nuevo, ninguna
        # cifra vieja) y firma de claves/medidas; acotada a 4.
        self._cache_agregado_limite: dict[tuple, tuple] = {}
        self._cerrojo_agregado_limite = threading.Lock()
        # El cálculo de una pieza
        # idéntica se comparte entre peticiones/tandas con clave
        # por id de resultado guardado (ejecución nueva =
        # resultado nuevo, ninguna cifra vieja). Sin
        # resultado guardado no se comparte entre peticiones.
        # Acotada: al llenarse se vacía, sin crecer sin límite.
        self._cache_piezas_dashboard: dict[tuple, dict] = {}
        self._piezas_en_calculo: dict[tuple, threading.Event] = {}
        self._cerrojo = threading.RLock()
        # Ejecución en curso por proyecto: progreso y señal de detención.
        # La operación de ejecutar no depende de la interfaz (costura de
        # la programación automática futura); esto solo la observa.
        self._ejecuciones_en_curso: dict[str, dict] = {}
        # relevo: ejecuciones y veces programadas concretas
        # (por su id, nunca por proyecto) que está ejecutando este
        # mismo proceso ahora: manual, «Actualizar ahora», pasada
        # programada y prueba de programación. Al tomar el relevo
        # solo se excluyen esos ids vivos; cualquier otra fila
        # «ejecutando» o «en_curso» es ajena o huérfana y se cierra
        # aunque sea del mismo proyecto que una propia en curso,
        # porque si no el historial mentiría «ejecutando» esa
        # sesión. Cada id se da de alta al arrancar su ejecución y
        # de baja al terminar, también con excepción.
        self._ejecuciones_propias_en_curso: set[str] = set()
        self._veces_en_curso_propias: set[str] = set()
        self._cerrojo_propias = threading.Lock()
        # Último fallo en llano de una ejecución en segundo plano (p. ej.
        # disco lleno al guardar): sin esto el hilo moría y la interfaz
        # enseñaba el resumen anterior como si nada.
        self._errores_ejecucion: dict[str, str] = {}
        # Deshacer el borrado de un aviso desde el editor.
        # La regla borrada queda solo en memoria de esta sesión del
        # servicio (nunca viaja al cliente: puede llevar un recorte
        # personal) hasta que se deshace o se borra otro aviso
        # del mismo proyecto; deshacer recrea la vigilancia y la
        # reevalúa, no resucita los episodios ya borrados.
        self._avisos_borrados_deshacer: dict[str, dict] = {}
        # Deshacer el borrado de una programación. La foto
        # (programación e historial entero) queda solo en memoria
        # de esta sesión del servicio, una por proyecto (la última
        # borrada), sin migración ni viajar al cliente; si el
        # servicio se reinicia, ya no se puede deshacer y se dice.
        self._programaciones_borradas_deshacer: dict[str, dict] = {}
        self._cerrojo_ejecucion = threading.Lock()
        # «Actualizar ahora» en curso por proyecto y
        # último resumen terminado, para que el sondeo del Dashboard
        # lea el final aunque el hilo ya haya acabado. La operación
        # también consta en _ejecuciones_en_curso desde el principio
        # (mismo registro y mismo Detener): así Ejecutar, Programar y
        # las mutaciones de fuentes la respetan sin tocar Programar.
        self._actualizaciones_en_curso: dict[str, dict] = {}
        self._ultima_actualizacion: dict[str, dict] = {}
        # Evaluación de avisos serializada por proyecto; dos
        # pasadas solapadas (abrir el Dashboard mientras termina
        # «Actualizar ahora») no duplican episodios.
        self._cerrojos_avisos: dict[str, threading.RLock] = {}
        self._cerrojo_cerrojos_avisos = threading.Lock()
        # Con el programador en otro proceso (segundo plano)
        # no se cierra nada como interrumpido: lo que conste «en
        # curso» lo está ejecutando ese proceso vivo.
        if not programador_externo:
            self.cerrar_interrumpidas()
        # Programador: hilo que revisa si toca alguna programación.
        # Corre en un solo proceso por base: en esta aplicación
        # abierta o en el proceso en segundo plano sin ventana, quien
        # tenga el cerrojo de instancia única; lo arranca el CLI.
        self.suspendido = False
        self._programador_revisando = False
        # Señala que no hay revisión en marcha: desactivar espera a
        # que acabe una revisión sin ejecución en vez de rechazar
        # con 409 por el mero hecho de estar revisando.
        self._revision_terminada = threading.Event()
        self._revision_terminada.set()
        self._cerrojo_estado_programador = threading.Lock()
        self._hilo_programador: threading.Thread | None = None
        self._detener_programador = threading.Event()
        self._cerrojo_programador = threading.Lock()

    def cerrar_interrumpidas(self) -> None:
        """Cierra en llano lo que quedó a medias al pararse ETLMaster.

        Lo llama el arranque cuando este proceso es el dueño del
        programador: si el programador vive en otro proceso
        (segundo plano), lo «en curso» es suyo y está vivo, y
        marcarlo interrumpido sería mentir. También lo llama la
        aplicación al tomar el relevo si ese proceso murió: ahí solo
        se excluyen las ejecuciones y veces concretas (por su id)
        que este mismo proceso está ejecutando ahora —manual,
        «Actualizar ahora», pasada o prueba—, que están vivas y
        marcarlas detenidas sería mentir en el historial. Todo lo
        demás «ejecutando» o «en_curso» es ajeno o huérfano y se
        cierra, también si es del mismo proyecto que una propia en
        curso: la exclusión nunca es por proyecto.
        """
        with self._cerrojo_propias:
            ejecuciones_propias = tuple(
                self._ejecuciones_propias_en_curso)
            veces_propias = tuple(self._veces_en_curso_propias)
        # Si la aplicación se cerró ejecutando, no finge seguir: las
        # ejecuciones «ejecutando» quedan detenidas y etiquetadas.
        if hasattr(self.repo, "cerrar_ejecuciones_interrumpidas"):
            self.repo.cerrar_ejecuciones_interrumpidas(
                self._ahora(), excluir_ids=ejecuciones_propias)
        # Igual con la programación automática: una vez que
        # quedó «en curso» al cerrar se cierra en llano, sin fingir.
        # Esa vez también deja su línea de registro firmada
        # por la programación, como cualquier pasada.
        if hasattr(self.repo, "cerrar_ejecuciones_programadas_interrumpidas"):
            interrumpidas = []
            with contextlib.suppress(Exception):
                for proyecto in self.repo.listar_proyectos():
                    for programacion in self.repo.listar_programaciones(
                            proyecto.id):
                        for vez in self.repo.listar_ejecuciones_programadas(
                                programacion.id, limite=500):
                            if vez.estado == "en_curso" and \
                                    vez.id not in veces_propias:
                                interrumpidas.append((programacion, vez))
            self.repo.cerrar_ejecuciones_programadas_interrumpidas(
                self._ahora(), excluir_ids=veces_propias)
            for programacion, vez in interrumpidas:
                self._registrar_pasada_en_registro(
                    programacion,
                    replace(vez, estado="con_error",
                            terminada_en=self._ahora()),
                    "Pasada programada interrumpida: "
                    + ("el servidor se paró mientras estaba en "
                       "marcha"
                       if self.modo_servidor else
                       "ETLMaster se paró mientras estaba en "
                       "marcha")
                    + " y no se sabe si llegó a terminar.")

    def _alta_ejecucion_propia(self, registro: dict) -> None:
        """Da de alta el id de una ejecución propia que arranca.

        Lo llama ``_registro_en_curso``, el único sitio donde nace
        el registro vivo de una ejecución (manual, «Actualizar
        ahora», pasada programada o prueba): así el alta por id es
        completa en todos los caminos. La baja va en el ``finally``
        de cada camino que retira ese registro.
        """
        with self._cerrojo_propias:
            self._ejecuciones_propias_en_curso.add(
                registro["ejecucion_id"])

    def _baja_ejecucion_propia(self, registro: dict | None) -> None:
        """Da de baja el id de una ejecución propia que terminó.

        Idempotente: varios caminos pueden retirar el mismo
        registro (p. ej. la pasada y ``ejecutar_transformacion``)
        y solo la primera baja cuenta; las demás no hacen nada.
        """
        if not registro:
            return
        ejecucion_id = registro.get("ejecucion_id")
        if ejecucion_id:
            with self._cerrojo_propias:
                self._ejecuciones_propias_en_curso.discard(ejecucion_id)

    def _alta_vez_propia(self, vez_id: str) -> None:
        """Da de alta el id de una vez programada propia en curso."""
        with self._cerrojo_propias:
            self._veces_en_curso_propias.add(vez_id)

    def _baja_vez_propia(self, vez_id: str | None) -> None:
        """Da de baja el id de una vez propia que terminó (idempotente)."""
        if vez_id:
            with self._cerrojo_propias:
                self._veces_en_curso_propias.discard(vez_id)

    def _purgar_cargas_antiguas(self, fuente_id: str) -> None:
        """Purga las cargas que excedan la retención configurada.

        Con retención 0 (por defecto) se conservan todas; con N se quedan
        las N más recientes y las antiguas se borran con sus filas.

        Args:
            fuente_id: id de la fuente cuyo historial se revisa.
        """
        if self.retencion_cargas <= 0:
            return
        cargas = self.repo.listar_cargas(fuente_id)
        excedentes = cargas[: -self.retencion_cargas] if len(cargas) > self.retencion_cargas else []
        for carga in excedentes:
            self.repo.borrar_carga(carga.id)

    def _ahora(self) -> datetime:
        """Devuelve el instante actual según el reloj inyectado.

        Returns:
            Datetime consciente de zona en UTC.
        """
        ahora = self.reloj()
        if ahora.tzinfo is None:
            ahora = ahora.replace(tzinfo=UTC)
        return ahora.astimezone(UTC)

    def _proyecto_o_error(self, proyecto_id: str) -> Proyecto:
        """Obtiene un proyecto o falla con texto llano.

        Args:
            proyecto_id: id del proyecto.

        Returns:
            El proyecto.

        Raises:
            ValueError: si el proyecto no existe.
        """
        proyecto = self.repo.obtener_proyecto(proyecto_id)
        if proyecto is None:
            raise ValueError("Ese proyecto no existe. Vuelve a la lista de proyectos.")
        if proyecto.eliminado_en is not None:
            raise ValueError(
                "Ese proyecto está en la papelera. Restáuralo desde "
                "«1 · Proyectos» para seguir trabajando con él."
            )
        return proyecto

    def _fuente_o_error(self, proyecto_id: str, fuente_id: str) -> Fuente:
        """Obtiene una fuente del proyecto o falla con texto llano.

        Args:
            proyecto_id: id del proyecto dueño.
            fuente_id: id de la fuente.

        Returns:
            La fuente.

        Raises:
            ValueError: si la fuente no existe en ese proyecto.
        """
        fuente = self.repo.obtener_fuente(fuente_id)
        if fuente is None or fuente.proyecto_id != proyecto_id:
            raise ValueError("Esa fuente no existe en este proyecto.")
        return fuente

    def _salida_o_error(self, proyecto_id: str, salida_id: str) -> Salida:
        """Obtiene una salida del proyecto o falla con texto llano.

        Args:
            proyecto_id: id del proyecto dueño.
            salida_id: id de la salida.

        Returns:
            La salida, con su esquema guardado.

        Raises:
            ValueError: si la salida no existe en ese proyecto.
        """
        salida = self.repo.obtener_salida(salida_id)
        if salida is None or salida.proyecto_id != proyecto_id:
            raise ValueError("Esa salida no existe en este proyecto.")
        return salida

    def _informe_o_error(self, proyecto_id: str, informe_id: str) -> Informe:
        """Obtiene un informe del proyecto o falla con texto llano.

        Args:
            proyecto_id: id del proyecto dueño.
            informe_id: id del informe.

        Returns:
            El informe.

        Raises:
            ValueError: si el informe no existe en ese proyecto.
        """
        for informe in self.repo.listar_informes(proyecto_id):
            if informe.id == informe_id:
                return informe
        raise ValueError("Ese informe no existe en este proyecto.")

    @staticmethod
    def _nombre_origen_fuente(nombre: str) -> str:
        """Nombre de una fuente sin su extensión de archivo conocida.

        Args:
            nombre: nombre visible de la fuente (archivo, tabla, hoja…).

        Returns:
            El nombre sin carpeta ni extensión conocida; tal cual si no
            lleva ninguna (una tabla «clientes» o una hoja «Ventas»).
        """
        limpio = Path(str(nombre or "")).name.strip()
        minusculas = limpio.casefold()
        for extension in sorted(TIPOS_ARCHIVO, key=len, reverse=True):
            sufijo = "." + extension
            if minusculas.endswith(sufijo) and len(limpio) > len(sufijo):
                return limpio[: -len(sufijo)].strip() or limpio
        return limpio

    def _origenes_de_nodo(
        self, nodo_id: str, nodos: list, conexiones: list, fuentes: dict
    ) -> list[str]:
        """Nombres de origen que alimentan un nodo, en orden de llegada.

        Recorre el flujo hacia atrás siguiendo las entradas por su puerto
        (la principal primero, luego la secundaria de una unión y las
        siguientes al apilar), así el orden es el de llegada al flujo.

        Args:
            nodo_id: nodo del que se buscan los orígenes.
            nodos: nodos del lienzo.
            conexiones: conexiones del lienzo.
            fuentes: fuentes del proyecto por id.

        Returns:
            Nombres de origen sin extensión, sin duplicados.
        """
        por_id = {nodo.id: nodo for nodo in nodos}
        entradas: dict[str, list] = {}
        for orden, conexion in enumerate(conexiones):
            entradas.setdefault(conexion.destino_id, []).append((conexion.puerto, orden, conexion))
        for lista in entradas.values():
            lista.sort(key=lambda trio: (trio[0], trio[1]))
        nombres: list[str] = []
        vistos_nodo: set[str] = set()
        vistos_nombre: set[str] = set()

        def visitar(actual_id: str) -> None:
            if actual_id in vistos_nodo:
                return
            vistos_nodo.add(actual_id)
            nodo = por_id.get(actual_id)
            if nodo is None:
                return
            if nodo.tipo == "fuente":
                fuente = fuentes.get(nodo.fuente_id or "")
                crudo = fuente.nombre if fuente is not None else nodo.nombre
                nombre = self._nombre_origen_fuente(crudo)
                if nombre and nombre.casefold() not in vistos_nombre:
                    vistos_nombre.add(nombre.casefold())
                    nombres.append(nombre)
                return
            for _puerto, _orden, conexion in entradas.get(actual_id, []):
                visitar(conexion.origen_id)

        visitar(nodo_id)
        return nombres

    def _nombre_visible_nodo(self, nodo: Nodo, nodos: list, conexiones: list, fuentes: dict) -> str:
        """Nombre con el que se presenta un nodo salida en todas partes.

        Args:
            nodo: nodo salida.
            nodos: nodos del lienzo.
            conexiones: conexiones del lienzo.
            fuentes: fuentes del proyecto por id.

        Returns:
            El nombre puesto por la persona, o el de su origen (unido
            con « / » si son varios), o «Salida N» sin origen conocido.
        """
        if nodo.nombre_propio:
            return nodo.nombre
        origenes = self._origenes_de_nodo(nodo.id, nodos, conexiones, fuentes)
        return " / ".join(origenes) if origenes else nodo.nombre

    def _nombre_visible_salida(
        self,
        proyecto_id: str,
        salida: Salida,
        nodos: list | None = None,
        conexiones: list | None = None,
        fuentes: dict | None = None,
    ) -> str:
        """Nombre con el que se presenta una salida en todas partes.

        Args:
            proyecto_id: id del proyecto.
            salida: salida a nombrar.
            nodos: nodos ya cargados, si se tienen a mano.
            conexiones: conexiones ya cargadas, si se tienen a mano.
            fuentes: fuentes por id ya cargadas, si se tienen a mano.

        Returns:
            El nombre propio si la persona renombró la salida; si no, el
            de su origen sin extensión («nombre1 / nombre2» en una
            unión, sin duplicados); «Salida N» solo sin origen conocido.
        """
        if salida.nombre_propio:
            return salida.nombre
        if nodos is None or conexiones is None:
            nodos, conexiones = self.repo.cargar_flujo(proyecto_id)
        if fuentes is None:
            fuentes = {f.id: f for f in self.repo.listar_fuentes(proyecto_id)}
        origenes = self._origenes_de_nodo(salida.nodo_id, nodos, conexiones, fuentes)
        return " / ".join(origenes) if origenes else salida.nombre

    def _nombres_visibles_salidas(
        self, proyecto_id: str, salidas: list, nodos: list, conexiones: list
    ) -> dict[str, str]:
        """Nombres visibles de varias salidas cargando las fuentes una vez.

        Args:
            proyecto_id: id del proyecto.
            salidas: salidas a nombrar.
            nodos: nodos del lienzo.
            conexiones: conexiones del lienzo.

        Returns:
            Dict id de salida -> nombre visible.
        """
        fuentes = {f.id: f for f in self.repo.listar_fuentes(proyecto_id)}
        nombres = {
            salida.id: self._nombre_visible_salida(proyecto_id, salida, nodos, conexiones, fuentes)
            for salida in salidas
        }
        # Dos salidas del mismo origen no se llaman igual en las
        # pestañas: se distingue con el nombre de su nodo.
        nodo_por_id = {nodo.id: nodo for nodo in nodos}
        repetidos = {nombre for nombre in nombres.values()
                     if list(nombres.values()).count(nombre) > 1}
        for salida in salidas:
            if nombres[salida.id] in repetidos and not salida.nombre_propio:
                nodo = nodo_por_id.get(salida.nodo_id)
                if nodo is not None:
                    nombres[salida.id] = f"{nombres[salida.id]} ({nodo.nombre})"
        return nombres

    def _detalle_fuente(self, fuente: Fuente) -> dict:
        """Construye el detalle visible de una fuente con su historial.

        Args:
            fuente: fuente a detallar.

        Returns:
            Dict con columnas, filas de la última carga, aviso de tipos y
            cargas de la más reciente a la más antigua.
        """
        cargas = self.repo.listar_cargas(fuente.id)
        ultima = cargas[-1] if cargas else None
        aviso: dict = {"total": 0, "detalle": [], "columnas": []}
        if ultima is not None:
            tabla, aviso = self._tabla_y_aviso_carga(fuente, ultima)
            # Calentar el panel: la interfaz ya ha cargado el proyecto
            # cuando se piden los datos, y así verlos va en centésimas.
            self._panel_fuente(fuente, ultima, tabla)
        return {
            "id": fuente.id,
            "nombre": fuente.nombre,
            "origen": fuente.origen,
            # Sin secretos aunque un detalle antiguo o importado
            # trajera una credencial: nunca sale por la API.
            "detalle": _sin_secretos(dict(fuente.detalle or {})),
            # Ruta vigilada declarada de una fuente archivo,
            # para que Llegada/Programar la enseñen tal cual; en
            # servidor es una ruta del servidor, no de tu disco.
            "ruta_vigilada": self._ruta_vigilada(fuente),
            "ruta_vigilada_texto": self._texto_ruta_vigilada(fuente),
            "tipo_archivo": fuente.tipo_archivo,
            "huella_sha256": fuente.huella_sha256,
            "columnas": _columnas_a_dicts(fuente.columnas),
            "num_filas": ultima.num_filas if ultima else 0,
            # Hueco de plantilla aún sin archivo: Llegada lo dice en
            # llano («Te falta 1 archivo: X») con este dato real.
            "sin_cargar": ultima is None,
            "aviso": aviso,
            "cargas": [
                {
                    "id": carga.id,
                    "fecha": carga.fecha.isoformat(),
                    "num_filas": carga.num_filas,
                    "aviso_total": carga.aviso_total,
                }
                for carga in reversed(cargas)
            ],
        }

    def _tablas_fuente(
        self,
        proyecto_id: str,
        *,
        limite_muestra: int | None = None,
        solo_fuentes: set[str] | None = None,
    ) -> dict[str, Tabla]:
        """Carga la tabla en bruto de la última carga de cada fuente.

        Args:
            proyecto_id: id del proyecto.
            limite_muestra: si se da, solo las primeras filas de cada
                fuente (muestra para preparar el flujo).
            solo_fuentes: si se da, solo esas fuentes (ejecutar
                no lee 100.000 filas de una fuente cuyo paso ya está
                reutilizado y nadie va a recalcular).

        Returns:
            Dict fuente_id → Tabla con las columnas detectadas y las filas
            tal cual llegaron.
        """
        tablas: dict[str, Tabla] = {}
        for fuente in self.repo.listar_fuentes(proyecto_id):
            if solo_fuentes is not None and fuente.id not in solo_fuentes:
                continue
            ultima = self.repo.ultima_carga(fuente.id)
            if ultima is None:
                tablas[fuente.id] = Tabla(columnas=tuple(fuente.columnas), filas=())
            else:
                tabla = self._tabla_y_aviso_carga(fuente, ultima)[0]
                if limite_muestra is not None:
                    tabla = Tabla(tabla.columnas, tabla.filas[:limite_muestra])
                tablas[fuente.id] = tabla
        return tablas

    def _tabla_y_aviso_carga(self, fuente: Fuente, carga: Carga) -> tuple[Tabla, dict]:
        """Tabla en bruto y aviso de tipos de una carga, con caché.

        La carga es inmutable: recargar una fuente crea una carga nueva con
        otro id, así que la caché nunca sirve datos rancios. Se guardan las
        8 cargas más recientes como máximo.

        Args:
            fuente: fuente dueña de la carga (da las columnas detectadas).
            carga: carga cuyas filas se piden.

        Returns:
            Par (tabla en bruto con todas las columnas, aviso de tipos).
        """
        guardado = self._cache_cargas.get(carga.id)
        if guardado is not None:
            return guardado
        filas = self.repo.filas_de_carga(carga.id)
        nombres = [columna.nombre for columna in fuente.columnas]
        completas = tuple({nombre: fila.get(nombre) for nombre in nombres} for fila in filas)
        tabla = Tabla(columnas=tuple(fuente.columnas), filas=completas)
        aviso = aviso_tipos(nombres, filas)
        if len(self._cache_cargas) >= 8:
            self._cache_cargas.pop(next(iter(self._cache_cargas)))
        self._cache_cargas[carga.id] = (tabla, aviso)
        return tabla, aviso

    def _panel_fuente(self, fuente: Fuente, carga: Carga, tabla: Tabla) -> DatosPanel:
        """Filas del panel de una carga, preparadas una vez y cacheadas.

        La carga es inmutable y la clave lleva también las columnas con su
        tipo, así que la caché nunca sirve datos rancios tras recargar. Se
        conservan como mucho unas 300.000 filas preparadas entre todas las
        cargas, desalojando la más antigua; una sola carga mayor se queda
        igualmente, porque es la que se está mirando.

        Args:
            fuente: fuente dueña de la carga (da las columnas detectadas).
            carga: carga cuyas filas se preparan.
            tabla: tabla en bruto de la carga, de la caché de cargas.

        Returns:
            Conjunto del panel listo para consultar.
        """
        clave = (carga.id, tuple((c.nombre, c.tipo) for c in fuente.columnas))
        guardado = self._cache_panel.get(clave)
        if guardado is not None:
            return guardado
        datos = preparar_fuente(tuple(fuente.columnas), list(tabla.filas))
        with self._cerrojo:
            self._cache_panel[clave] = datos
            while (
                len(self._cache_panel) > 1
                and sum(len(conjunto.filas) for conjunto in self._cache_panel.values()) > 300_000
            ):
                self._cache_panel.pop(next(iter(self._cache_panel)))
        return datos

    def _ejecutar_muestra(
        self,
        proyecto_id: str,
        hasta_nodo_id: str | None = None,
        tamano_muestra: int = FILAS_MUESTRA_PREPARAR,
    ) -> dict:
        """Ejecuta con muestra para preparar: nunca es el resultado oficial.

        Args:
            proyecto_id: id del proyecto.
            hasta_nodo_id: si se da, ejecuta solo hasta ese nodo.
            tamano_muestra: primeras filas de cada fuente.

        Returns:
            Dict nodo_id → resultado sobre las primeras filas de cada
            fuente. No se guarda ni marca nada como ejecutado.

        Raises:
            ValueError: en llano si el tamaño de muestra no es válido.
        """
        tamano = validar_tamano_muestra_preparar(tamano_muestra)
        nodos, conexiones = self.repo.cargar_flujo(proyecto_id)
        return ejecutar_flujo(
            nodos,
            conexiones,
            self._tablas_fuente(proyecto_id, limite_muestra=tamano),
            hasta_nodo_id,
        )

    def _fecha_negocio(self) -> Any:
        """Fecha de hoy en Europe/Madrid para huellas que dependan de «hoy».

        Returns:
            Fecha de negocio actual según el reloj inyectado.
        """
        return self._ahora().astimezone(ZoneInfo("Europe/Madrid")).date()

    def _huellas_actuales(
        self, proyecto_id: str, nodos: list, conexiones: list
    ) -> dict[str, tuple[dict, str]]:
        """Componentes y huella actual de cada nodo del lienzo.

        Args:
            proyecto_id: id del proyecto.
            nodos: nodos del lienzo.
            conexiones: conexiones del lienzo.

        Returns:
            Dict nodo_id → (componentes, huella).
        """
        fuentes = {fuente.id: fuente for fuente in self.repo.listar_fuentes(proyecto_id)}
        cargas = {fuente_id: self.repo.ultima_carga(fuente_id) for fuente_id in fuentes}
        return componentes_y_huellas(nodos, conexiones, fuentes, cargas, self._fecha_negocio())

    @staticmethod
    def _ultimo_por_nodo(
        resultados: list[ResultadoPaso],
    ) -> tuple[dict[str, ResultadoPaso], dict[str, ResultadoPaso]]:
        """Último resultado completado y último intento por nodo.

        Args:
            resultados: resultados guardados, del más reciente al antiguo.

        Returns:
            Par (completados por nodo, intentos no completados por nodo).
        """
        completados: dict[str, ResultadoPaso] = {}
        intentos: dict[str, ResultadoPaso] = {}
        for resultado in resultados:
            if resultado.estado in ("completado", "parcial"):
                completados.setdefault(resultado.nodo_id, resultado)
            else:
                intentos.setdefault(resultado.nodo_id, resultado)
        return completados, intentos

    def _completados_vigentes(
        self,
        proyecto_id: str,
        nodos: list,
        conexiones: list,
        resultados: list[ResultadoPaso],
        huellas: dict | None = None,
    ) -> tuple[dict[str, ResultadoPaso], dict[str, ResultadoPaso]]:
        """Completados por nodo prefiriendo el de la huella vigente.

        Si el flujo vuelve a un estado ya ejecutado (quitar un paso que
        se había añadido), el resultado guardado de esa huella exacta
        es el vigente aunque otro posterior sea más reciente: es el
        mismo que la ejecución reutilizaría sin recalcular. Sin
        resultado de la huella actual, manda el último completado,
        que es el resultado anterior que se enseña como antiguo.

        Args:
            proyecto_id: id del proyecto.
            nodos: nodos del lienzo.
            conexiones: conexiones del lienzo.
            resultados: resultados guardados, del más reciente al antiguo.
            huellas: huellas actuales ya calculadas, si se tienen.

        Returns:
            Par (completados por nodo, intentos no completados por nodo).
        """
        completados, intentos = self._ultimo_por_nodo(resultados)
        if huellas is None:
            huellas = self._huellas_actuales(proyecto_id, nodos, conexiones)
        por_huella: dict[tuple[str, str], ResultadoPaso] = {}
        for resultado in resultados:
            if resultado.estado in ("completado", "parcial"):
                por_huella.setdefault((resultado.nodo_id, resultado.huella), resultado)
        for nodo in nodos:
            vigente = por_huella.get((nodo.id, huellas[nodo.id][1]))
            if vigente is not None:
                completados[nodo.id] = vigente
        return completados, intentos

    def _vigencia_nodos(
        self,
        proyecto_id: str,
        nodos: list,
        conexiones: list,
        resultados: list[ResultadoPaso] | None = None,
    ) -> dict[str, dict]:
        """Estado de vigencia de cada nodo frente a su resultado guardado.

        Args:
            proyecto_id: id del proyecto.
            nodos: nodos del lienzo.
            conexiones: conexiones del lienzo.
            resultados: resultados guardados ya cargados, si se tienen.

        Returns:
            Dict nodo_id → {codigo, etiqueta, ejecutado_en, motivo,
            filas_entrada, filas_salida, filas_error, completo} con los
            cinco estados: sin_ejecutar, ejecutando, actual,
            cambios_sin_ejecutar o error.
        """
        if resultados is None:
            resultados = self.repo.listar_resultados_paso(proyecto_id)
        huellas = self._huellas_actuales(proyecto_id, nodos, conexiones)
        completados, intentos = self._completados_vigentes(
            proyecto_id, nodos, conexiones, resultados, huellas
        )
        en_curso = self._ejecuciones_en_curso.get(proyecto_id)
        nodos_en_curso = set()
        if en_curso:
            nodos_en_curso = {
                paso["nodo_id"] for paso in en_curso["registro"] if paso["estado"] == "ejecutando"
            }
        vigencia: dict[str, dict] = {}
        for nodo in nodos:
            componentes, huella = huellas[nodo.id]
            guardado = completados.get(nodo.id)
            intento = intentos.get(nodo.id)
            base = {
                "filas_entrada": guardado.filas_entrada if guardado else None,
                "filas_salida": guardado.filas_salida if guardado else None,
                # El nodo Salida no menciona las que no pasaron;
                # en Trabajo los pasos sí enseñan sus errores.
                "filas_error": (
                    0 if nodo.tipo == "salida" else guardado.total_filas_error if guardado else None
                ),
                "completo": guardado.completo if guardado else None,
                # cuentas: apartadas = con error + descartadas a
                # proposito (duplicadas, filtradas), con su motivo en
                # los avisos guardados. La salida no aparta nada: las
                # descartadas heredadas del paso anterior ya cuentan
                # en ese paso y su entrada es solo la fila buena que
                # llegó (entraron = usadas + 0, salieron las mismas);
                # contarlas aquí dejaba «usadas 0, apartadas 7,
                # salieron 7», que no cuadra en su propia forma.
                "descartadas": (
                    0
                    if nodo.tipo == "salida"
                    else guardado.descartadas
                    if guardado
                    else None
                ),
            }
            if nodo.id in nodos_en_curso:
                estado = _estado_datos("ejecutando")
            elif guardado is not None and guardado.huella == huella:
                if guardado.estado == "parcial":
                    motivo_parcial = next(
                        (aviso for aviso in guardado.avisos if aviso.startswith("Completado para")),
                        "La repetición no se completó para todos los valores.",
                    )
                    estado = _estado_datos(
                        "parcial",
                        ejecutado_en=guardado.creado_en,
                        motivo=motivo_parcial,
                    )
                else:
                    estado = _estado_datos("actual", ejecutado_en=guardado.creado_en)
            elif (
                intento is not None
                and intento.huella == huella
                and (guardado is None or intento.creado_en >= guardado.creado_en)
            ):
                motivo = intento.avisos[0] if intento.avisos else "Este paso falló."
                if intento.estado == "error":
                    estado = _estado_datos(
                        "error",
                        ejecutado_en=guardado.creado_en if guardado else intento.creado_en,
                        motivo=motivo,
                    )
                    if guardado is not None:
                        estado["motivo"] = (
                            f"{motivo} Se enseña el resultado anterior, de antes del fallo."
                        )
                elif guardado is not None:
                    # Omitido (detención o rama anterior) o sin conectar:
                    # no es un error del paso; su resultado anterior
                    # quedó antiguo y se etiqueta como tal.
                    estado = _estado_datos(
                        "cambios_sin_ejecutar",
                        ejecutado_en=guardado.creado_en,
                        motivo=motivo,
                    )
                else:
                    estado = _estado_datos("sin_ejecutar", motivo=motivo)
            elif guardado is not None:
                estado = _estado_datos(
                    "cambios_sin_ejecutar",
                    ejecutado_en=guardado.creado_en,
                    motivo=motivo_cambio(guardado.componentes, componentes),
                )
            elif intento is not None and intento.huella == huella:
                motivo = intento.avisos[0] if intento.avisos else "Este paso falló."
                if intento.estado == "error":
                    estado = _estado_datos("error", ejecutado_en=intento.creado_en, motivo=motivo)
                else:
                    estado = _estado_datos("sin_ejecutar", motivo=motivo)
            else:
                estado = _estado_datos("sin_ejecutar")
            vigencia[nodo.id] = {**estado, **base}
        # Los pasos de dentro no guardan resultado propio: su vigencia
        # es la de su caja y sus cuentas son las que la caja guardó de
        # ellos al ejecutar (sumadas valor a valor). Sin cuentas
        # guardadas —ejecución de antes de guardarlas— no se fingen
        # filas propias: quedan a None y el panel lo dice sin
        # contradecir el estado.
        def _cuenta(cuentas: dict, clave: str) -> int | None:
            valor = cuentas.get(clave)
            return valor if isinstance(valor, int) and not isinstance(valor, bool) else None

        for nodo in nodos:
            if nodo.padre_id is not None and nodo.padre_id in vigencia:
                de_caja = vigencia[nodo.padre_id]
                guardado_caja = completados.get(nodo.padre_id)
                cuentas = (
                    (guardado_caja.componentes.get("cuentas_dentro") or {}).get(nodo.id)
                    if guardado_caja is not None
                    else None
                )
                if not isinstance(cuentas, dict):
                    cuentas = {}
                vigencia[nodo.id] = {
                    **de_caja,
                    "filas_entrada": _cuenta(cuentas, "filas_entrada"),
                    "filas_salida": _cuenta(cuentas, "filas_salida"),
                    "filas_error": _cuenta(cuentas, "filas_error"),
                    "descartadas": _cuenta(cuentas, "descartadas"),
                    "completo": None,
                }
        # El código Python importado sin aprobar se declara en la
        # tarjeta antes de ejecutar y tras el fallo, no solo en el
        # editor: etiqueta y motivo dicen la cuarentena y la marca
        # deja que Lista y panel la respeten. El código de estado no
        # cambia; al día o ejecutando manda ese estado.
        for nodo in nodos:
            if nodo.accion != "mi_codigo_python":
                continue
            if not (nodo.parametros or {}).get("codigo_importado_sin_aprobar"):
                continue
            estado = vigencia.get(nodo.id)
            if estado is None or estado["codigo"] in ("actual", "ejecutando"):
                continue
            estado["cuarentena"] = True
            estado["etiqueta"] = "⚠ Código importado en cuarentena"
            if "cuarentena" not in str(estado.get("motivo") or "").lower():
                estado["motivo"] = (
                    "Código Python importado en cuarentena: revísalo en "
                    "Trabajo y aprueba su huella para poder ejecutarlo."
                )
        return vigencia

    def _ultima_ejecucion_dict(self, proyecto_id: str) -> dict | None:
        """Última ejecución en dict para tarjeta y resumen, o ``None``.

        Args:
            proyecto_id: id del proyecto.

        Returns:
            Dict con fecha, estado, etiqueta, duración, filas y errores
            de las salidas y alcance (completa o parcial), o ``None`` si
            nunca se ejecutó.
        """
        en_curso = self._ejecuciones_en_curso.get(proyecto_id)
        if en_curso:
            alcance = en_curso.get("alcance") or _alcance_completa()
            resumen = self._resumen_registro_en_curso(alcance)
            return {
                "fecha": en_curso["iniciada_en"],
                "estado": "ejecutando",
                "etiqueta": "◐ Ejecutando…",
                "duracion_ms": None,
                "filas_salida": None,
                "filas_error": None,
                "resumen": resumen,
                "alcance": alcance,
            }
        ejecucion = self.repo.ultima_ejecucion(proyecto_id)
        if ejecucion is None:
            return None
        return {
            "fecha": (ejecucion.terminada_en or ejecucion.iniciada_en).isoformat(),
            "estado": ejecucion.estado,
            "etiqueta": _etiqueta_ejecucion(ejecucion.estado),
            "duracion_ms": ejecucion.duracion_ms,
            "filas_salida": ejecucion.resumen.get("filas_salida"),
            "filas_error": ejecucion.resumen.get("filas_error"),
            "resumen": ejecucion.resumen.get("texto", ""),
            "alcance": _alcance_de_resumen(ejecucion.resumen),
        }

    def estado_ejecucion(self, proyecto_id: str) -> dict:
        """Estado de ejecución del proyecto para la interfaz.

        Args:
            proyecto_id: id del proyecto.

        Returns:
            Dict con si está ejecutando, progreso por paso (el total es
            el tamaño del alcance en una parcial), resumen en una línea,
            registro en llano, vigencia por nodo, alcance y última
            ejecución.
        """
        self._proyecto_o_error(proyecto_id)
        nodos, conexiones = self.repo.cargar_flujo(proyecto_id)
        en_curso = self._ejecuciones_en_curso.get(proyecto_id)
        if en_curso:
            return {
                "ejecutando": True,
                "paso_actual": en_curso["paso_actual"],
                "pasos_total": en_curso["pasos_total"],
                "paso_nombre": en_curso["paso_nombre"],
                "resumen": en_curso["resumen"],
                "registro": list(en_curso["registro"]),
                "nodos": self._vigencia_nodos(proyecto_id, nodos, conexiones),
                "alcance": en_curso.get("alcance") or _alcance_completa(),
                "ultima_ejecucion": self._ultima_ejecucion_dict(proyecto_id),
            }
        ejecucion = self.repo.ultima_ejecucion(proyecto_id)
        fallo = self._errores_ejecucion.get(proyecto_id)
        return {
            "ejecutando": False,
            "paso_actual": 0,
            "pasos_total": 0,
            "paso_nombre": "",
            "resumen": fallo or (ejecucion.resumen.get("texto", "") if ejecucion else ""),
            "error": fallo,
            "registro": list(ejecucion.registro) if ejecucion else [],
            "nodos": self._vigencia_nodos(proyecto_id, nodos, conexiones),
            "alcance": (
                _alcance_de_resumen(ejecucion.resumen) if ejecucion else _alcance_completa()
            ),
            "ultima_ejecucion": self._ultima_ejecucion_dict(proyecto_id),
        }

    def _sin_instalacion_automatica(self, que: str) -> None:
        """En servidor nadie instala desde la web: lo hace administración."""
        if self.modo_servidor:
            raise ValueError(
                f"En el servicio web la instalación automática de {que} está "
                "desactivada: solo quien administra el servidor puede "
                f"instalarlo fuera de la aplicación. El resto funciona sin {que}."
            )

    def estado_r(self) -> dict:
        """Salud de R en lenguaje llano, con el arreglo si falta algo.

        Returns:
            Dict del puerto ``MotorR`` (listo / no encontrado / faltan
            paquetes), para la tarjeta de Ajustes y ayuda.
        """
        estado = {
            **self.motor_r.estado(),
            "instalacion_automatica": False,
            "instalacion_guiada_posible": False,
        }
        if self.modo_servidor:
            estado = {
                **estado,
                "modo_servidor": True,
                "instalacion_automatica": False,
                "instalacion_guiada_posible": False,
                "arreglo": None,
            }
            if not estado.get("disponible"):
                if estado.get("estado") == "sin_comprobar":
                    estado["mensaje"] = (
                        "No se ha podido comprobar si R está en el "
                        "servidor: no se afirma que falte ni que no "
                        "esté instalado. R vive en el servidor, no en "
                        "tu equipo; pulsa «Comprobar R» otra vez y, si "
                        "sigue sin responder, pide a quien administra "
                        "que lo revise allí. El dashboard funciona "
                        "perfecto y tus salidas se exportan."
                    )
                else:
                    estado["mensaje"] = (
                        "R no está instalado en el servidor. Es un "
                        "programa aparte y no viene dentro de "
                        "ETLMaster, y en el servicio web solo quien "
                        "lo administra puede instalarlo fuera de la "
                        "aplicación. Sin R, el banco de trabajo queda "
                        "en gris y no deja hacer nada dentro; el "
                        "dashboard funciona perfecto y tus salidas se "
                        "exportan y se ven sin problema."
                    )
        return estado

    def instalar_paquetes_r(self, consentimiento: bool = False) -> dict:
        """Instala los paquetes de R que falten, con versiones fijadas.

        Instalar un paquete ejecuta su código: exige el mismo
        consentimiento expreso que instalar R.

        Returns:
            Estado de R tras instalar.

        Raises:
            ValueError: sin consentimiento, si R no está disponible o
                un paquete no se puede instalar, en lenguaje llano.
        """
        self._sin_instalacion_automatica("R")
        if not consentimiento:
            raise ValueError(
                "Instalar paquetes de R descarga y ejecuta código de CRAN "
                "en este equipo: confírmalo en el aviso para seguir."
            )
        return self.motor_r.instalar_paquetes()

    def estado_parquet(self) -> dict:
        """Salud del extra Parquet en llano, para Ajustes y ayuda.

        Returns:
            Dict de ``ExtraParquet.estado`` (listo / no instalado,
            con el arreglo o el camino correcto en Docker).
        """
        estado = self.extra_parquet.estado()
        if self.modo_servidor:
            estado = {
                **estado,
                "modo_servidor": True,
                "instalacion_automatica": False,
                "arreglo": None,
            }
        return estado

    def iniciar_instalacion_parquet(self, consentimiento: bool) -> dict:
        """Arranca la instalación del extra Parquet y da el progreso.

        Args:
            consentimiento: True solo si la persona lo ha pedido.

        Returns:
            Progreso (fase, mensaje, porcentaje y, al terminar,
            resultado o error en llano).

        Raises:
            ValueError: sin consentimiento o en Docker.
        """
        self._sin_instalacion_automatica("Parquet")
        return self.extra_parquet.iniciar_instalacion(consentimiento)

    def progreso_instalacion_parquet(self) -> dict:
        """Progreso vivo de la instalación de Parquet, al instante."""
        return self.extra_parquet.progreso_instalacion()
