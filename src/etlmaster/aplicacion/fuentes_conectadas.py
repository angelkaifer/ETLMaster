"""Fuentes conectadas: Google Sheets, llaves y recarga.

La llave de una fuente se guarda solo si la persona lo marca
y vive en el llavero del sistema o cifrada por cuenta, nunca
en claro en el proyecto.
"""

import contextlib
import hashlib
import unicodedata
from pathlib import Path
from typing import Any

from etlmaster.dominio.dominio import Carga, Fuente
from etlmaster.dominio.tipos import aviso_tipos, detectar_tipos
from etlmaster.entrada import fuentes_web
from etlmaster.entrada.formatos import leer_archivo_con_avisos
from etlmaster.programacion.llaves import (
    ARCHIVO_LLAVES_SERVIDOR,
    ErrorLlave,
    LlaveroSistema,
    LlavesCifradasServidor,
    referencia_fuente,
)
from etlmaster.trabajo.panel_datos import consultar_panel, preparar_fuente

from .comun import (
    _con_cerrojo,
    _eleccion_multiple,
    _eleccion_multiple_guardada,
    _nuevo_id,
    _plural,
    _tipo_archivo,
)
from .resumenes import _estado_datos


class _FuentesConectadas:
    def _google(self) -> Any:
        """Cliente OAuth de Google según la configuración del entorno.

        Returns:
            Instancia de GoogleOAuth (configurada o no).
        """
        if getattr(self, "_google_cliente", None) is None:
            from pathlib import Path as _Ruta

            from etlmaster.entrada.google_oauth import GoogleOAuth
            from etlmaster.servidor.config import obtener_config

            config = obtener_config()
            # En modo servidor cada cuenta guarda su token en su
            # carpeta; la ruta global del .env no se comparte.
            if self.datos_dir is not None:
                ruta = self.datos_dir / "google_token.json"
            elif config.google_token_path:
                ruta = _Ruta(config.google_token_path).expanduser()
            else:
                ruta = _Ruta.home() / ".etlmaster" / "google_token.json"
            redireccion = config.google_redirect_uri.strip()
            if self.modo_servidor and not redireccion:
                redireccion = ""
            self._google_cliente = GoogleOAuth(
                config.google_client_id,
                config.google_client_secret,
                ruta,
                redirect_uri=redireccion or None,
                exigir_redireccion=self.modo_servidor,
            )
        return self._google_cliente

    def google_estado(self) -> dict:
        """Estado de la conexión con Google para la tarjeta de Sheets.

        Returns:
            Dict {configurado, conectado, correo, reconectar,
            selector_preparado, falta_selector, falta_configuracion}.
            ``falta_selector`` nombra en llano, con su variable del
            archivo .env, lo que falta para abrir el selector oficial
            de hojas (clave del navegador y/o número de proyecto), y
            ``falta_configuracion`` todo lo que falta para preparar
            Google Sheets entero, para que la interfaz lo avise antes
            de conectar y no solo después.
        """
        from etlmaster.servidor.config import obtener_config

        google = self._google()
        estado = google.estado()
        config = obtener_config()
        falta = []
        if not config.google_api_key.strip():
            falta.append("clave del navegador: ETLMASTER_GOOGLE_API_KEY")
        if not config.google_app_id.strip().isdigit():
            falta.append("número de proyecto: ETLMASTER_GOOGLE_APP_ID")
        falta_configuracion = []
        if not config.google_client_id.strip():
            falta_configuracion.append(
                "identificador: ETLMASTER_GOOGLE_CLIENT_ID")
        if not config.google_client_secret.strip():
            falta_configuracion.append(
                "secreto: ETLMASTER_GOOGLE_CLIENT_SECRET")
        if not google.configurado and not falta_configuracion:
            # Hay identificador y secreto, pero la dirección de vuelta
            # falta (modo servidor) o no vale: es lo que hay que tocar.
            falta_configuracion.append(
                "dirección de vuelta: ETLMASTER_GOOGLE_REDIRECT_URI")
        falta_configuracion.extend(falta)
        return {
            "configurado": bool(google.configurado),
            "conectado": bool(estado.get("conectado")),
            "correo": estado.get("correo") or "",
            "reconectar": bool(estado.get("reconectar")),
            "selector_preparado": not falta,
            "falta_selector": falta,
            "falta_configuracion": falta_configuracion,
        }

    def google_selector(self) -> dict:
        """Datos para abrir el selector oficial de hojas en el navegador.

        Returns:
            Dict {clave_api, numero_proyecto, token} de la cuenta
            conectada; el token es el de acceso vigente (renovado solo
            si caducaba), nunca el de refresco ni el secreto.

        Raises:
            ValueError: en llano si falta configuración del selector, no
                hay cuenta conectada o toca reconectar una vez.
        """
        from etlmaster.servidor.config import obtener_config

        config = obtener_config()
        return self._google().datos_selector(
            config.google_api_key, config.google_app_id
        )

    def _backend_llaves(self) -> Any:
        """Backend de llaves según el modo, construido una vez."""
        if self._backend_llaves_cache is not None:
            return self._backend_llaves_cache
        if self.modo_servidor:
            from etlmaster.servidor.config import obtener_config

            maestra = self._llave_maestra_inyectada
            if maestra is None:
                maestra = obtener_config().llave_maestra
            if self.datos_dir is None:
                raise ErrorLlave(
                    "Este servicio de servidor no tiene carpeta de "
                    "cuenta donde guardar llaves cifradas, así que "
                    "no se ha guardado ninguna en claro.",
                    clase="sin_maestra",
                )
            cuenta_id = self.cuenta_id
            if not cuenta_id and self.cuenta_duena is not None:
                cuenta_id = getattr(self.cuenta_duena, "cuenta_id", None)
            backend = LlavesCifradasServidor(
                self.datos_dir / ARCHIVO_LLAVES_SERVIDOR,
                maestra,
                cuenta_id,
            )
        else:
            backend = self._llavero_inyectado or LlaveroSistema()
        self._backend_llaves_cache = backend
        return backend

    @staticmethod
    def _fuente_admite_llave(fuente: Fuente) -> bool:
        """Si la fuente puede tener llave guardada (BD o API)."""
        if fuente.origen == "api":
            return True
        if fuente.origen == "base_datos":
            tipo_id = str((fuente.detalle or {}).get("tipo") or "")
            return bool(tipo_id) and tipo_id != "sqlite"
        return False

    @staticmethod
    def _llave_marcada_guardada(fuente: Fuente) -> bool:
        """Metadato sin valor: la fuente declara llave guardada."""
        return bool((fuente.detalle or {}).get("llave_guardada"))

    def _leer_llave_guardada(self, fuente: Fuente) -> str:
        """Valor de la llave guardada, solo para conectar.

        Raises:
            ErrorLlave: en llano si falta, el llavero está
                bloqueado o el servidor no puede abrirla. Nunca
                lleva el valor.
        """
        referencia = referencia_fuente(fuente.id)
        try:
            valor = self._backend_llaves().leer(referencia)
        except ErrorLlave as error:
            raise ErrorLlave(
                f"«{fuente.nombre}» tiene una llave guardada pero "
                f"no se ha podido usar: {error}",
                clase=error.clase,
            ) from None
        if valor is None:
            donde = (
                "en tu cuenta del servidor"
                if self.modo_servidor else "en el llavero de este equipo")
            raise ErrorLlave(
                f"«{fuente.nombre}» necesita su llave y no consta "
                f"guardada {donde}: puede que se haya borrado o que "
                "esta copia o proyecto venga de otro sitio, porque "
                "las llaves no viajan en copias ni en archivos de "
                "proyecto. Vuelve a guardarla en Ajustes, «Llaves "
                "de fuentes», y la pasada podrá traerla sola.",
                clase="ausente",
            )
        return valor

    def guardar_llave_fuente(
        self, proyecto_id: str, fuente_id: str, valor: Any,
        *, registrar: bool = True,
    ) -> dict:
        """Guarda o cambia la llave de una fuente, sin devolverla.

        Args:
            proyecto_id: proyecto dueño de la fuente.
            fuente_id: fuente BD o API que necesita la llave.
            valor: contraseña o token tecleado; nunca se devuelve,
                ni se registra, ni entra en la base.
            registrar: dejar el hecho «llave_guardada»; al cargar
                con la casilla lo deja el hecho de conectar, con
                la verdad entera en un solo sitio.

        Returns:
            Estado de la llave sin valor: {guardada, guardada_en,
            mensaje}.

        Raises:
            ValueError: en llano si la fuente no admite llave, el
                valor está vacío o no hay dónde guardarla sin
                dejarla en claro.
        """
        self._proyecto_o_error(proyecto_id)
        fuente = self._fuente_o_error(proyecto_id, fuente_id)
        if not self._fuente_admite_llave(fuente):
            raise ValueError(
                f"«{fuente.nombre}» no necesita llave guardada: "
                "solo las fuentes de base de datos (salvo SQLite) "
                "y las de API pueden guardar la suya. No se ha "
                "guardado nada."
            )
        if not isinstance(valor, str) or not valor.strip() or \
                "\x00" in valor or len(valor) > 2000:
            raise ValueError(
                "Escribe la llave de la fuente para guardarla: no "
                "puede estar vacía. No se ha guardado nada."
            )
        if fuente.origen == "api" and \
                not fuentes_web.token_api_enviable(valor):
            # Un token Bearer no ASCII no tiene codificación que
            # el servicio reconozca: se rechaza aquí, nombrando
            # la fuente y sin tocar la llave anterior, en vez de
            # guardarlo inutilizable para la pasada.
            raise ValueError(
                f"La llave de «{fuente.nombre}» lleva caracteres "
                "que no se pueden enviar como token de API "
                "(acentos, eñes, espacios o caracteres de "
                "control): los tokens de API solo admiten letras, "
                "números y signos habituales sin espacios. Revisa "
                "el token en el servicio y vuelve a meterlo tal "
                "cual te lo dieron. No se ha guardado nada y la "
                "llave anterior, si había, sigue como estaba."
            )
        referencia = referencia_fuente(fuente.id)
        # Primero el valor fuera de la base; solo si eso sale se
        # marca la fuente. Si marcar falla, se retira el valor
        # para no dejar una llave huérfana fingiendo que no está.
        self._backend_llaves().guardar(referencia, valor)
        detalle = dict(fuente.detalle or {})
        detalle["llave_guardada"] = True
        detalle["llave_guardada_en"] = self._ahora().isoformat()
        if fuente.origen == "api":
            detalle["pide_clave"] = True
        detalle_antes = fuente.detalle
        fuente.detalle = detalle
        try:
            self.repo.guardar_fuente(fuente)
        except Exception:
            fuente.detalle = detalle_antes
            with contextlib.suppress(Exception):
                self._backend_llaves().borrar(referencia)
            raise
        donde = self._donde_llave_guardada()
        if registrar:
            self._hecho_registro_seguro(
                "llave_guardada",
                f"Llave guardada {donde} para la fuente "
                f"«{fuente.nombre}», sin enseñarla ni guardarla en "
                "el proyecto: la pasada automática podrá traerla "
                "sola.",
                proyecto_id=proyecto_id,
                detalle={"origen": fuente.origen,
                         "fuente": fuente.nombre},
            )
        return {
            "guardada": True,
            "guardada_en": detalle["llave_guardada_en"],
            "mensaje": f"Llave de «{fuente.nombre}» guardada {donde}.",
        }

    def _borrar_llave_backend(self, fuente_id: str) -> bool:
        """Borra la llave de una fuente que desaparece.

        Returns:
            True si se borró o no había; False si el almacén no
            dejó (bloqueado o sin maestra): quien llama lo declara.
        """
        try:
            self._backend_llaves().borrar(referencia_fuente(fuente_id))
            return True
        except Exception:  # noqa: BLE001 - se declara, no se oculta
            return False

    def borrar_llave_fuente(
        self, proyecto_id: str, fuente_id: str
    ) -> dict:
        """Borra la llave guardada de una fuente, sin devolverla.

        Returns:
            Estado sin valor: {guardada: False, mensaje}. La
            pasada posterior avisará de que falta, completa o nada.
        """
        self._proyecto_o_error(proyecto_id)
        fuente = self._fuente_o_error(proyecto_id, fuente_id)
        self._backend_llaves().borrar(referencia_fuente(fuente.id))
        detalle = dict(fuente.detalle or {})
        detalle.pop("llave_guardada", None)
        detalle.pop("llave_guardada_en", None)
        fuente.detalle = detalle
        self.repo.guardar_fuente(fuente)
        self._hecho_registro_seguro(
            "llave_borrada",
            f"Llave guardada borrada para la fuente "
            f"«{fuente.nombre}»: la pasada automática avisará de "
            "que falta hasta que se vuelva a guardar.",
            proyecto_id=proyecto_id,
            detalle={"origen": fuente.origen, "fuente": fuente.nombre},
        )
        return {
            "guardada": False,
            "guardada_en": None,
            "mensaje": f"Llave de «{fuente.nombre}» borrada.",
        }

    def estado_llaves_fuentes(self) -> dict:
        """Estado de las llaves de fuentes, sin enseñar llaves.

        Por fuente que admite llave dice si está guardada (solo
        «guardada» y cuándo, nunca el valor ni su longitud), Google
        conectado o no y la clave API de configuración como
        respaldo. Es el estado de la tarjeta «Llaves de fuentes»
        de Ajustes, donde también se guarda, cambia y borra cada
        llave con su campo tapado.
        """
        from etlmaster.servidor.config import obtener_config

        config = obtener_config()
        google = self.google_estado()
        try:
            descripcion = self._backend_llaves().descripcion()
        except ErrorLlave as error:
            descripcion = str(error)
        fuentes = []
        for proyecto in self.repo.listar_proyectos():
            for fuente in self.repo.listar_fuentes(proyecto.id):
                detalle = fuente.detalle or {}
                if fuente.origen == "sheets":
                    fuentes.append({
                        "proyecto": proyecto.nombre,
                        "proyecto_id": proyecto.id,
                        "fuente": fuente.nombre,
                        "fuente_id": fuente.id,
                        "origen": "sheets",
                        "puede_guardar": False,
                        "guardada": False,
                        "guardada_en": None,
                        "estado": (
                            "Google conectado en solo lectura"
                            if google["conectado"] else
                            "Google sin conectar: vuelve a conectar "
                            "tu cuenta en «2 · Llegada de datos»"),
                    })
                    continue
                if not self._fuente_admite_llave(fuente):
                    if fuente.origen == "base_datos":
                        fuentes.append({
                            "proyecto": proyecto.nombre,
                            "proyecto_id": proyecto.id,
                            "fuente": fuente.nombre,
                            "fuente_id": fuente.id,
                            "origen": "base_datos",
                            "puede_guardar": False,
                            "guardada": False,
                            "guardada_en": None,
                            "estado": (
                                "archivo que se abre en solo "
                                "lectura; no pide contraseña"),
                        })
                    continue
                marcada = self._llave_marcada_guardada(fuente)
                guardada = False
                if marcada:
                    try:
                        guardada = self._backend_llaves().tiene(
                            referencia_fuente(fuente.id))
                    except ErrorLlave as error:
                        # tiene() comprueba apertura de verdad
                        # (descifrado en servidor, lectura en
                        # llavero): si no abre, no se promete que
                        # la pasada la traiga sola.
                        estado = (
                            "consta guardada pero ahora no se puede "
                            "abrir ni usar, así que la pasada "
                            "automática no la traerá sola hasta "
                            f"arreglarlo: {error}")
                        fuentes.append({
                            "proyecto": proyecto.nombre,
                            "proyecto_id": proyecto.id,
                            "fuente": fuente.nombre,
                            "fuente_id": fuente.id,
                            "origen": fuente.origen,
                            "puede_guardar": True,
                            "guardada": False,
                            "guardada_en": detalle.get(
                                "llave_guardada_en"),
                            "estado": estado,
                        })
                        continue
                if marcada and guardada:
                    estado = (
                        "llave guardada "
                        + ("cifrada en tu cuenta del servidor"
                           if self.modo_servidor
                           else "en el llavero de este equipo")
                        + ": la pasada automática la trae sola, sin "
                        "pedirla con una persona delante")
                elif marcada:
                    estado = (
                        "consta como guardada pero la llave no está "
                        + ("en tu cuenta del servidor"
                           if self.modo_servidor
                           else "en el llavero de este equipo")
                        + " (las llaves no viajan en copias ni en "
                        "archivos de proyecto): vuelve a guardarla "
                        "aquí y la pasada avisará hasta entonces")
                elif fuente.origen == "api":
                    estado = (
                        "sin llave propia guardada: "
                        + ("usa la clave de la configuración como "
                           "respaldo"
                           if config.fuente_api_clave else
                           "guarda aquí su token para que la pasada "
                           "la traiga sola")
                        if detalle.get("pide_clave") else
                        "sin llave guardada: si este servicio pide "
                        "token, guárdalo aquí para la pasada")
                elif str(detalle.get("tipo") or "") == "access":
                    estado = (
                        "archivo que se abre en solo lectura; puede "
                        "llevar contraseña: guárdala aquí si la "
                        "lleva y la pasada la traerá sola")
                else:
                    estado = (
                        "sin llave guardada: se pide en el momento "
                        "al cargar o actualizar, y la pasada "
                        "automática no puede traerla sola hasta "
                        "guardarla aquí")
                fuentes.append({
                    "proyecto": proyecto.nombre,
                    "proyecto_id": proyecto.id,
                    "fuente": fuente.nombre,
                    "fuente_id": fuente.id,
                    "origen": fuente.origen,
                    "puede_guardar": True,
                    "guardada": bool(marcada and guardada),
                    "guardada_en": (
                        detalle.get("llave_guardada_en")
                        if marcada else None),
                    "estado": estado,
                })
        return {
            "comprobado_en": self._ahora().isoformat(),
            "declaracion": (
                "Solo lectura al traer datos. " + descripcion + " "
                "Ninguna llave se enseña aquí: solo si está "
                "guardada y cuándo. Guardar una llave es para que "
                "la pasada automática traiga su fuente sola; "
                "escribir en una base de datos sigue siendo otra "
                "acción, separada y confirmada, con su contraseña "
                "pedida otra vez. "
                + (
                    "Cada cuenta usa solo sus llaves."
                    if self.modo_servidor else
                    "Las llaves son de este equipo.")),
            "google": {
                "configurado": google["configurado"],
                "conectado": google["conectado"],
                "estado": (
                    "conectado en solo lectura; su conexión no viaja "
                    "en la copia de seguridad"
                    if google["conectado"] else
                    "sin conectar"),
            },
            "clave_api": {
                "puesta": bool(config.fuente_api_clave),
                "estado": (
                    "puesta en la configuración (variable de entorno) "
                    "como respaldo si una fuente API no tiene llave "
                    "propia guardada; nunca en la base de datos ni "
                    "en la copia"
                    + ("; solo viaja a los destinos autorizados por "
                       "quien administra el servidor"
                       if self.modo_servidor else "")
                    if config.fuente_api_clave else
                    "sin poner en la configuración"),
            },
            "fuentes": fuentes,
        }

    def google_url_login(self) -> str:
        """Dirección de Google para conectar la cuenta.

        Returns:
            URL de autorización OAuth.

        Raises:
            ValueError: si faltan las credenciales en el .env.
        """
        google = self._google()
        if not google.configurado:
            raise ValueError(
                "Google Sheets todavía no está preparado en este equipo: "
                "falta conectar ETLMaster con Google una primera vez. "
                "Quien instaló la aplicación puede prepararlo siguiendo "
                "la guía de instalación (credenciales de Google en el "
                "archivo .env)."
            )
        return google.url_login()

    def google_callback(self, code: str, state: str) -> dict:
        """Completa la conexión con Google tras autorizar en su página.

        Args:
            code: código de autorización de Google.
            state: estado anti-CSRF devuelto por Google.

        Returns:
            Dict {conectado, correo}.

        Raises:
            ValueError: con el detalle llano si Google rechaza.
        """
        correo = self._google().intercambiar_codigo(code, state)
        self._hecho_registro_seguro(
            "google_conectado",
            "Cuenta de Google conectada para leer hojas en solo "
            "lectura; la conexión queda guardada solo en "
            + ("tu cuenta del servidor." if self.modo_servidor
               else "este equipo.")
            + " No viaja en la copia de seguridad.",
            detalle={"origen": "sheets"},
        )
        return {"conectado": True, "correo": correo}

    def google_desconectar(self) -> dict:
        """Desconecta la cuenta de Google y borra el token guardado.

        Returns:
            Dict {conectado: False}.
        """
        self._google().desconectar()
        self._hecho_registro_seguro(
            "google_desconectado",
            "Cuenta de Google desconectada y conexión borrada; "
            "para volver a leer hojas habrá que conectarla otra vez.",
            detalle={"origen": "sheets"},
        )
        return {"conectado": False}

    def google_pestanas(self, hoja_id: str) -> dict:
        """Pestañas de una hoja, con su título real.

        Args:
            hoja_id: id de la hoja o su dirección.

        Returns:
            Dict {titulo, pestanas}.

        Raises:
            ValueError: si no hay cuenta conectada o la hoja no existe.
        """
        from etlmaster.entrada.google_oauth import extraer_id_hoja

        return self._google().pestanas(extraer_id_hoja(hoja_id))

    def cargar_sheets(
        self,
        proyecto_id: str,
        hoja_id: str = "",
        direccion: str = "",
        pestana: str = "",
        guardar_llave: bool = False,
    ) -> dict:
        """Carga una pestaña de Google Sheets en bruto como fuente nueva.

        El nombre guardado es el título real de la hoja.

        Args:
            proyecto_id: id del proyecto.
            hoja_id: id de la hoja elegida en el selector de Google.
            direccion: dirección pegada de la hoja, si no se eligió.
            pestana: pestaña a cargar.

        Returns:
            Detalle de la fuente creada.

        Raises:
            ValueError: si falta hoja o pestaña, o esa hoja y pestaña ya
                están en el proyecto.
        """
        from etlmaster.entrada.google_oauth import extraer_id_hoja

        self._rechazar_guardar_llave_sin_casilla(
            guardar_llave,
            accion="Cargar una hoja de Google Sheets",
            salida="Sheets entra con tu cuenta de Google "
                   "(OAuth), sin llave de fuente que guardar aquí; "
                   "la llave de una fuente BD o API solo se guarda "
                   "marcando su casilla al cargarla o en Ajustes, "
                   "«Llaves de fuentes».")
        if not pestana.strip():
            raise ValueError("Elige primero una pestaña de la hoja para cargarla.")
        id_hoja = extraer_id_hoja(hoja_id or direccion)
        google = self._google()
        info = google.pestanas(id_hoja)
        titulo = info.get("titulo") or "Hoja de Google"
        columnas_nombres, filas = google.leer_hoja(id_hoja, pestana)
        detalle_fuente = self._registrar_fuente(
            proyecto_id,
            titulo,
            "sheets",
            "sheets",
            f"sheets|{id_hoja}|{pestana}",
            {"hoja_id": id_hoja, "titulo": titulo, "pestana": pestana},
            columnas_nombres,
            filas,
            f"Esa hoja y pestaña ya están en este proyecto: «{titulo}» · {pestana}. "
            "No hace falta traerla otra vez: usa la que ya está. No se ha traído nada.",
        )
        self._hecho_registro_seguro(
            "fuente_conectada",
            f"Fuente conectada en solo lectura: la hoja «{titulo}» "
            f"de Sheets, pestaña «{pestana}».",
            proyecto_id=proyecto_id,
            detalle={"origen": "sheets", "fuente": titulo},
        )
        return detalle_fuente

    @_con_cerrojo
    def recargar_fuente(
        self,
        proyecto_id: str,
        fuente_id: str,
        nombre_archivo: str,
        contenido: bytes,
        opciones: dict | None = None,
        guardar_llave: bool = False,
    ) -> dict:
        """Vuelve a cargar una fuente añadiendo una carga a su historial.

        La carga anterior se conserva; la fuente actualiza huella, tipo de
        archivo y columnas detectadas si el archivo nuevo trae otros.

        Args:
            proyecto_id: id del proyecto.
            fuente_id: id de la fuente a recargar.
            nombre_archivo: nombre del archivo nuevo.
            contenido: bytes del archivo tal cual.
            opciones: elección ya hecha si el archivo trae varias tablas
                posibles; ver formatos.leer_archivo_con_avisos.
            guardar_llave: casilla suelta del formulario; marcada se
                rechaza en llano como la de ``opciones``.

        Returns:
            Detalle de la fuente con su historial completo.

        Raises:
            ValueError: si la fuente no existe, el contenido coincide con
                otra fuente o el archivo está corrupto. Si es idéntico a la
                última carga (también renombrado) se carga igual y queda
                constancia en el historial, con aviso de que no ha cambiado.
                Con la elección expresa ``mantener_duplicado`` (la persona ya
                avisada elige Sustituir sabiendo que
                el contenido también está en otra celda) se honra la
                sustitución igual que Mantener los dos honra el «(2)»:
                la huella deja de ser única solo por esa elección.
        """
        self._rechazar_guardar_llave_sin_casilla(
            self._guardar_llave_marcada(guardar_llave)
            or self._guardar_llave_marcada_en_opciones(opciones),
            accion="Volver a cargar un archivo",
            salida="Recargar un archivo no trae contraseña que "
                   "guardar ni cambia la llave ya guardada de la "
                   "fuente; la llave de una fuente BD o API solo "
                   "se guarda marcando su casilla al cargarla o en "
                   "Ajustes, «Llaves de fuentes».")
        self._comprobar_no_ejecutando(proyecto_id)
        fuente = self._fuente_o_error(proyecto_id, fuente_id)
        if fuente.origen == "foto":
            raise ValueError(
                "Una copia fija de hoy no se puede volver a cargar ni cambiar: "
                "es el cierre tal como quedó. Guarda otra foto desde la "
                "salida si quieres una nueva; no se ha cambiado nada."
            )
        nombre = Path(nombre_archivo or fuente.nombre).name.strip() or fuente.nombre
        huella = hashlib.sha256(contenido).hexdigest()
        identico = huella == fuente.huella_sha256
        # Duplicado avisar y preguntar; si la persona ya
        # avisada elige Sustituir aunque el contenido tambien este
        # en otra celda, la eleccion explicita salta solo este
        # rechazo, como Mantener los dos en subir_fuente. Sin la
        # eleccion (Volver a cargar directo, hueco) sigue igual.
        mantener_duplicado = bool(
            isinstance(opciones, dict)
            and opciones.get("mantener_duplicado") is True)
        # Leer antes de juzgar el duplicado, como al subir: la ventana
        # de elección se abre y el choque se juzga sobre lo elegido.
        # Las hermanas del mismo archivo comparten huella y no chocan
        # entre sí; solo choca elegir la tabla de otra tarjeta.
        columnas_nombres, filas, avisos_archivo = leer_archivo_con_avisos(
            nombre, contenido, opciones
        )
        eleccion = _eleccion_multiple(
            self._detalle_con_opciones_lectura({}, opciones).get(
                "opciones_lectura"))
        # Idéntica solo si además es la misma tabla, hoja, archivo o
        # lista: el mismo archivo eligiendo otra cosa cambia los datos.
        identico = identico and eleccion == _eleccion_multiple_guardada(fuente)
        for otra in self.repo.listar_fuentes(proyecto_id):
            if (mantener_duplicado
                    or otra.id == fuente.id
                    or otra.huella_sha256 != huella):
                continue
            eleccion_otra = _eleccion_multiple_guardada(otra)
            if eleccion and eleccion_otra and eleccion != eleccion_otra:
                continue
            if eleccion and eleccion_otra:
                raise ValueError(
                    f"Lo elegido ya está en este proyecto como "
                    f"«{otra.nombre}»: esa tabla, hoja, archivo o lista "
                    "se actualiza desde su tarjeta con «Volver a "
                    "cargar», no desde esta. Elige la de esta tarjeta. "
                    "No se ha cambiado nada."
                )
            raise ValueError(
                "Ese archivo tiene el mismo contenido que la fuente "
                f"«{otra.nombre}» de este proyecto, aunque se llame "
                f"«{nombre}»: renombrarlo no lo convierte en otra fuente. "
                f"Usa «Volver a cargar» en la tarjeta de «{otra.nombre}» "
                "si quieres actualizarla. No se ha cambiado nada."
            )
        columnas = tuple(detectar_tipos(columnas_nombres, filas))
        aviso = aviso_tipos(columnas_nombres, filas)
        ahora = self._ahora()
        excepciones = self._excepciones_mes_nuevo(
            fuente, columnas_nombres, filas, int(aviso["total"])
        )
        actualizada = Fuente(
            id=fuente.id,
            proyecto_id=proyecto_id,
            nombre=fuente.nombre,
            tipo_archivo=_tipo_archivo(nombre),
            huella_sha256=huella,
            columnas=columnas,
            creado_en=fuente.creado_en,
            origen=fuente.origen,
            identidad=fuente.identidad,
            detalle={
                # La elección de esta recarga manda entera para
                # la pasada (ver _detalle_con_opciones_lectura); el
                # resto del detalle (ruta vigilada, cadencia) sigue.
                **self._detalle_con_opciones_lectura(
                    dict(fuente.detalle), opciones),
                # La procedencia declara la recarga
                # idéntica solo mientras sea la última carga.
                **({"recarga_identica_en": ahora.isoformat()} if identico else {}),
            },
        )
        carga = Carga(
            id=_nuevo_id(),
            fuente_id=fuente.id,
            fecha=ahora,
            num_filas=len(filas),
            aviso_total=int(aviso["total"]),
        )
        # Atómica: primero la carga y después la fuente; si algo
        # falla, ni la fuente queda actualizada sin su carga ni la
        # carga queda en el historial sin la fuente que la describe.
        self.repo.guardar_carga(carga, filas)
        try:
            self.repo.guardar_fuente(actualizada)
        except Exception:
            with contextlib.suppress(Exception):
                self.repo.borrar_carga(carga.id)
            raise
        self._purgar_cargas_antiguas(fuente.id)
        self._actividad_segura(
            proyecto_id,
            f"Fuente «{fuente.nombre}» vuelta a cargar con {len(filas)} "
            f"{_plural(len(filas), 'fila', 'filas')}; el historial se conserva.",
            ahora,
        )
        detalle = self._detalle_fuente(actualizada)
        if identico:
            detalle["aviso_recarga"] = (
                "El archivo es idéntico a la última carga de "
                f"«{fuente.nombre}» (aunque se llame «{nombre}»): se ha "
                "vuelto a cargar y queda registrada en el historial, pero "
                "los datos no han cambiado."
            )
        if avisos_archivo:
            detalle["avisos_archivo"] = avisos_archivo
        if excepciones is not None:
            detalle["excepciones_mes_nuevo"] = excepciones
        aviso_esquema = self._aviso_esquema_recarga(
            [columna.nombre for columna in fuente.columnas], columnas_nombres)
        if aviso_esquema:
            detalle["aviso_esquema"] = aviso_esquema
        return detalle

    @classmethod
    def _aviso_esquema_recarga(
        cls, antes: list, columnas_nombres: list
    ) -> str | None:
        """Aviso llano si las columnas cambiaron al recargar, o None.

        Misma vara en Llegada («Volver a cargar») y en «Actualizar
        ahora»: forma del nombre, solo orden, o columnas
        nuevas/ausentes, sin tragar el cambio en silencio.
        """
        misma_forma = cls._columnas_mismo_nombre_otra_forma(
            antes, columnas_nombres)
        solo_forma = bool(misma_forma) and len(misma_forma) == len(
            [c for c in columnas_nombres if c not in antes]
        ) == len([c for c in antes if c not in columnas_nombres])
        if antes != columnas_nombres and solo_forma:
            parejas = ", ".join(
                f"«{par['antes']}» ahora viene como «{par['ahora']}»"
                for par in misma_forma
            )
            return (
                "Solo ha cambiado la forma de los nombres de columna ("
                + parejas
                + "): son las mismas columnas, pero los pasos buscan el "
                "nombre exacto; renómbralas en Trabajo al nombre de "
                "antes o reexporta con las cabeceras de siempre."
            )
        if antes != columnas_nombres and set(antes) == set(columnas_nombres):
            # Solo cambia el orden (típico al reexportar el Excel del
            # mes): las columnas son las mismas y el lienzo trabaja por
            # nombre, así que no hay nada que revisar.
            return (
                "Solo ha cambiado el orden de las columnas (ahora: "
                f"{', '.join(columnas_nombres)}): son las mismas de la "
                "carga anterior y no rompe nada, porque los pasos "
                "trabajan por nombre de columna."
            )
        if antes != columnas_nombres:
            return (
                "Ojo: las columnas han cambiado respecto a la carga "
                f"anterior (antes: {', '.join(antes) or 'ninguna'}; ahora: "
                f"{', '.join(columnas_nombres) or 'ninguna'}). Revisa el "
                "lienzo y los informes que usaban las columnas de antes."
            )
        return None

    @staticmethod
    def _forma_nombre_columna(nombre: str) -> str:
        """Nombre de columna reducido a su forma: sin espacios de los
        extremos ni repetidos, en minúsculas y sin acentos. Sirve
        para reconocer «IMPORTE», « Importe » e «importe» como el
        mismo nombre con otra forma, sin renombrar nada."""
        limpio = " ".join(str(nombre).split()).casefold()
        descompuesto = unicodedata.normalize("NFD", limpio)
        return "".join(c for c in descompuesto if not unicodedata.combining(c))

    @classmethod
    def _columnas_mismo_nombre_otra_forma(cls, antes: list, ahora: list) -> list[dict]:
        """Pares antes/ahora que solo difieren en la forma del nombre."""
        nuevas = [c for c in ahora if c not in antes]
        ausentes = [c for c in antes if c not in ahora]
        pares = []
        usadas = set()
        for ausente in ausentes:
            for nueva in nuevas:
                if nueva in usadas:
                    continue
                if cls._forma_nombre_columna(ausente) == cls._forma_nombre_columna(nueva):
                    pares.append({"antes": ausente, "ahora": nueva})
                    usadas.add(nueva)
                    break
        return pares

    def _excepciones_mes_nuevo(
        self, fuente: Fuente, columnas_nombres: list, filas: list, aviso_total: int
    ) -> dict | None:
        """Lo que trae de nuevo el archivo del mes siguiente, en llano.

        Compara con la carga anterior (que se conserva en el historial,
        intacta): columnas nuevas y ausentes, valores nuevos y valores
        que dejan de venir en columnas de texto con pocos valores
        (sede, estado, canal…; en columnas con muchos valores distintos
        sería ruido), filas antes/ahora y valores que no encajan con
        el tipo de su columna. Que un grupo deje de venir (la sede que
        cierra, el profesional que se va) se avisa igual que uno nuevo:
        en silencio, el resumen del mes parecería una caída sin causa.
        Nada se corrige ni se descarta aquí: la llegada es en bruto y
        cada excepción dice qué hacer en Trabajo. Si no hay carga
        anterior o no hay ninguna excepción, ``None``.

        Returns:
            Dict con columnas_nuevas, columnas_ausentes,
            valores_nuevos, valores_ausentes, filas_antes, filas_ahora,
            valores_no_encajan, que_hacer y resumen, o ``None``.
        """
        ultima = self.repo.ultima_carga(fuente.id)
        if ultima is None:
            return None
        filas_antes = self.repo.filas_de_carga(ultima.id)
        antes = [columna.nombre for columna in fuente.columnas]
        columnas_nuevas = [c for c in columnas_nombres if c not in antes]
        columnas_ausentes = [c for c in antes if c not in columnas_nombres]
        columnas_reordenadas = antes != columnas_nombres and set(antes) == set(columnas_nombres)
        # Mismo nombre con otra forma («IMPORTE», « Importe »): no es
        # una columna nueva ni una que deja de venir, pero los pasos
        # buscan el nombre exacto, así que se avisa aparte y en llano.
        misma_forma = self._columnas_mismo_nombre_otra_forma(antes, columnas_nombres)
        if misma_forma:
            columnas_nuevas = [
                c for c in columnas_nuevas if c not in {p["ahora"] for p in misma_forma}
            ]
            columnas_ausentes = [
                c for c in columnas_ausentes if c not in {p["antes"] for p in misma_forma}
            ]
        tipos_antes = {c.nombre: c.tipo for c in fuente.columnas}
        valores_nuevos = []
        valores_ausentes = []
        for columna in columnas_nombres:
            if columna not in antes or tipos_antes.get(columna) != "texto":
                continue
            previos = {
                str(fila.get(columna)).strip()
                for fila in filas_antes
                if fila.get(columna) is not None and str(fila.get(columna)).strip()
            }
            if not previos or len(previos) > 30:
                continue
            actuales = {
                str(fila.get(columna)).strip()
                for fila in filas
                if fila.get(columna) is not None and str(fila.get(columna)).strip()
            }
            nuevos = sorted(actuales - previos)
            if nuevos:
                valores_nuevos.append(
                    {"columna": columna, "valores": nuevos[:5], "total": len(nuevos)}
                )
            ausentes = sorted(previos - actuales)
            if ausentes:
                valores_ausentes.append(
                    {"columna": columna, "valores": ausentes[:5], "total": len(ausentes)}
                )
        if not (
            columnas_nuevas
            or columnas_ausentes
            or misma_forma
            or columnas_reordenadas
            or valores_nuevos
            or valores_ausentes
            or aviso_total
        ):
            return None
        que_hacer = []
        if columnas_reordenadas:
            que_hacer.append(
                "Solo ha cambiado el orden de las columnas (ahora: "
                + ", ".join(columnas_nombres)
                + "): son las mismas y no rompe nada, porque los pasos "
                "trabajan por nombre de columna."
            )
        if misma_forma:
            parejas = ", ".join(
                f"«{par['antes']}» ahora viene como «{par['ahora']}»" for par in misma_forma
            )
            que_hacer.append(
                "Columnas con el mismo nombre y otra forma ("
                + parejas
                + "): son las mismas columnas, cargadas tal cual, pero "
                "los pasos buscan el nombre exacto, así que renómbralas "
                "en Trabajo al nombre de antes o reexporta el archivo "
                "con las cabeceras de siempre."
            )
        if columnas_nuevas:
            que_hacer.append(
                "Columnas nuevas ("
                + ", ".join(columnas_nuevas)
                + "): ya están cargadas tal cual; úsalas en Trabajo si te sirven "
                "o déjalas, no rompen lo guardado."
            )
        if columnas_ausentes:
            que_hacer.append(
                "Columnas que ya no vienen ("
                + ", ".join(columnas_ausentes)
                + "): revisa en Trabajo los pasos e informes que las usaban; "
                "lo guardado de meses anteriores no se toca."
            )
        for grupo in valores_nuevos:
            que_hacer.append(
                f"Valores nuevos en «{grupo['columna']}»: "
                + ", ".join(grupo["valores"])
                + ("…" if grupo["total"] > len(grupo["valores"]) else "")
                + ". Entran como un grupo más; si es el mismo con otro nombre, "
                "unifícalo en Trabajo con «Buscar y reemplazar»."
            )
        for grupo in valores_ausentes:
            que_hacer.append(
                f"Valores que dejan de venir en «{grupo['columna']}»: "
                + ", ".join(grupo["valores"])
                + ("…" if grupo["total"] > len(grupo["valores"]) else "")
                + ". Este mes no traen filas; si es un cierre o una baja, "
                "no hay nada que corregir, y lo guardado de meses "
                "anteriores no se toca."
            )
        if aviso_total:
            que_hacer.append(
                f"{aviso_total} valor(es) no encajan con el tipo de su columna: "
                "quedan cargados tal cual, con todas sus filas, y se corrigen "
                "en Trabajo. Si una salida con tipos los rechaza, verás el aviso "
                "pequeño con Deshacer u Omitir, y tras Omitir no queda rastro."
            )
        resumen = (
            f"Mes nuevo frente a la carga anterior: {len(filas_antes)} → "
            f"{len(filas)} filas. " + " ".join(que_hacer)
        )
        return {
            "columnas_nuevas": columnas_nuevas,
            "columnas_ausentes": columnas_ausentes,
            "columnas_reordenadas": columnas_reordenadas,
            "columnas_mismo_nombre_otra_forma": misma_forma,
            "valores_nuevos": valores_nuevos,
            "valores_ausentes": valores_ausentes,
            "filas_antes": len(filas_antes),
            "filas_ahora": len(filas),
            "valores_no_encajan": aviso_total,
            "que_hacer": que_hacer,
            "resumen": resumen,
        }

    @_con_cerrojo
    def borrar_fuente(self, proyecto_id: str, fuente_id: str) -> dict:
        """Borra una fuente, su historial y su nodo del lienzo.

        Su llave guardada se borra también del almacén; si no se
        puede, se declara en la respuesta y en la actividad,
        nunca queda huérfana en silencio.

        Args:
            proyecto_id: id del proyecto.
            fuente_id: id de la fuente.

        Returns:
            Dict {borrada, llave_no_borrada, aviso}.

        Raises:
            ValueError: si la fuente no existe en ese proyecto.
        """
        self._comprobar_no_ejecutando(proyecto_id)
        fuente = self._fuente_o_error(proyecto_id, fuente_id)
        nodos, conexiones = self.repo.cargar_flujo(proyecto_id)
        ids_borrados = {nodo.id for nodo in nodos if nodo.fuente_id == fuente_id}
        if ids_borrados:
            nodos_restantes = [nodo for nodo in nodos if nodo.id not in ids_borrados]
            conexiones_restantes = [
                conexion
                for conexion in conexiones
                if conexion.origen_id not in ids_borrados
                and conexion.destino_id not in ids_borrados
            ]
            self.repo.guardar_flujo(proyecto_id, nodos_restantes, conexiones_restantes)
        tenia_llave = bool((fuente.detalle or {}).get("llave_guardada"))
        llave_borrada = (
            self._borrar_llave_backend(fuente_id) if tenia_llave else True)
        self.repo.borrar_fuente(fuente_id)
        aviso = ""
        if tenia_llave and not llave_borrada:
            aviso = (
                f"Fuente «{fuente.nombre}» eliminada, pero ojo: "
                "su llave guardada no se ha podido borrar del "
                "almacén de llaves y queda allí; bórrala en el "
                "almacén si ya no la necesitas.")
        self._registrar_actividad(
            proyecto_id,
            f"Fuente «{fuente.nombre}» eliminada."
            + (" Su llave guardada se ha borrado también."
               if tenia_llave and llave_borrada else
               " Ojo: su llave guardada no se ha podido borrar "
               "del almacén de llaves; bórrala allí si ya no la "
               "necesitas."
               if tenia_llave else ""),
            self._ahora(),
        )
        return {"borrada": True,
                "llave_no_borrada": bool(tenia_llave and not llave_borrada),
                "aviso": aviso}

    def filas_fuente(
        self,
        proyecto_id: str,
        fuente_id: str,
        limite: int = 100,
        desde: int = 0,
        buscar: str = "",
        solo_errores: bool = False,
        ordenar: str = "",
        direccion: str = "asc",
        columna_total: str = "",
    ) -> dict:
        """Panel de datos de una fuente: todas sus filas en bruto.

        Nada se limpia: el conjunto son todas las filas de la última carga
        en orden original, y una fila es de error si algún valor no encaja
        con el tipo detectado de su columna. Buscar, solo_errores, ordenar
        y los totales se resuelven en servidor sobre el conjunto completo
        (ver ``panel_datos.consultar_panel``); las filas preparadas de la
        carga inmutable van cacheadas, así que repetir la consulta con
        100.000 filas va en centésimas.

        Args:
            proyecto_id: id del proyecto.
            fuente_id: id de la fuente.
            limite: máximo de filas de la página.
            desde: primera fila de la página, desde 0.
            buscar: texto a buscar en cualquier columna, sin acentos.
            solo_errores: si solo se enseñan las filas que no encajan.
            ordenar: columna por la que ordenar; vacío, orden original.
            direccion: ``asc`` o ``desc``.
            columna_total: columna de los totales; vacío, sin totales.

        Returns:
            Dict del panel con nombre, origen, estado_datos, columnas con
            con_aviso, filas y filas_panel de la página, totales de filas
            y de errores (tras buscar y generales), desde real, mostrando,
            pagina, paginas, totales, avisos_totales y avisos.

        Raises:
            ValueError: si la fuente no existe o algún parámetro no vale,
                en lenguaje llano.
        """
        fuente = self._fuente_o_error(proyecto_id, fuente_id)
        self._validar_paginacion(limite, desde)
        ultima = self.repo.ultima_carga(fuente_id)
        if ultima is None:
            datos = preparar_fuente(tuple(fuente.columnas), [])
            origen = "Fuente en bruto · todavía sin cargas"
        else:
            tabla = self._tabla_y_aviso_carga(fuente, ultima)[0]
            datos = self._panel_fuente(fuente, ultima, tabla)
            origenes = {
                "archivo": "archivo",
                "base_datos": "base de datos",
                "api": "API web",
                "url": "dirección web",
                "sheets": "Google Sheets",
            }
            origen = (
                f"Fuente en bruto ({origenes.get(fuente.origen, fuente.origen)}) · última carga"
            )
        panel = consultar_panel(
            datos,
            limite=limite,
            desde=desde,
            buscar=buscar,
            solo_errores=solo_errores,
            ordenar=ordenar,
            direccion=direccion,
            columna_total=columna_total,
        )
        return {
            "nombre": fuente.nombre,
            "origen": origen,
            "estado_datos": _estado_datos(etiqueta="✓ Datos en bruto de la última carga"),
            **panel,
            "avisos": [],
        }
