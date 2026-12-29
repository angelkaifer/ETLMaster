"""Análisis con R: resumen, comparación, contingencia, correlación y serie."""

import csv
from pathlib import Path

from etlmaster.dominio.tipos import (
    Columna,
    Tabla,
    Valor,
    clave_canonica,
    convertir,
    error_valores_que_no_encajan,
    es_vacio,
    etiqueta_canonica,
    etiqueta_grupo,
)

from .motor_codigo import _es_finito, _formatear_atipico, _numero
from .r_enlaces import (
    _PLANTILLA_ANALISIS,
    _PLANTILLA_COMPARAR_GRUPOS,
    _PLANTILLA_RESUMEN_COLUMNA,
    CONCEPTOS_RESUMEN,
    MAX_FILAS_ANALISIS_R,
    _tipo_numerico_r,
)
from .r_plantillas import (
    _PLANTILLA_CONTINGENCIA,
    _PLANTILLA_CORRELACION,
    _PLANTILLA_REGRESION,
    _PLANTILLA_SERIE_TEMPORAL,
)


class _AnalisisR:
    def analizar(
        self, tabla: Tabla, campo_grupo: str, campo_medida: str
    ) -> tuple[Tabla, tuple[str, ...]]:
        """Mediana por grupo y atípicos de una columna, calculados con R.

        Args:
            tabla: resultado actual de la salida.
            campo_grupo: columna por la que se agrupa.
            campo_medida: columna numérica que se resume por grupo.

        Returns:
            Tupla ``(tabla_resultado, avisos)`` con una fila por grupo:
            el grupo, la mediana de la columna, cuántas filas numéricas
            entraron y cuántos valores atípicos hay en el grupo. Los
            avisos cuentan los valores vacíos dejados fuera, sin tocar
            ninguno.

        Raises:
            ValueError: si un campo no está en la salida, algún valor no
                vacío no es número (sin cifra), R no está disponible o
                el análisis falla, en lenguaje llano.
        """
        if len(tabla.filas) > MAX_FILAS_ANALISIS_R:
            raise ValueError(
                f"Este elemento con R admite hasta {MAX_FILAS_ANALISIS_R:,} filas "
                "y la salida tiene más. Agrupa o filtra antes de analizar; "
                "el resto del dashboard sigue igual."
            )
        for campo in (campo_grupo, campo_medida):
            if tabla.columna(campo) is None:
                raise ValueError(f"El campo «{campo}» no está en la salida.")
        vacios = 0
        malos: list[Valor] = []
        filas_csv: list[dict[str, str]] = []
        for fila in tabla.filas:
            valor = fila.get(campo_medida)
            if es_vacio(valor):
                vacios += 1
                continue
            try:
                convertido = convertir(valor, _tipo_numerico_r(tabla, campo_medida))
            except ValueError:
                malos.append(valor)
                continue
            grupo = fila.get(campo_grupo)
            filas_csv.append(
                {
                    "grupo": "" if es_vacio(grupo) else etiqueta_grupo(grupo),
                    "valor": repr(float(convertido)),  # type: ignore[arg-type]
                }
            )
        if malos:
            raise error_valores_que_no_encajan(
                campo_medida, malos, _tipo_numerico_r(tabla, campo_medida)
            )
        candidatos = self.candidatos_rscript()
        if not candidatos:
            raise ValueError(
                "R no encontrado en este equipo, así que este elemento no "
                "se puede calcular. El resto del dashboard sigue igual. "
                "Descarga la última versión de R desde el enlace oficial de "
                "CRAN de este aviso, instálala y pulsa «Comprobar R»."
            )
        avisos: list[str] = []
        if vacios:
            avisos.append(
                f"Se {'ha dejado' if vacios == 1 else 'han dejado'} fuera "
                f"{vacios} {'valor vacío' if vacios == 1 else 'valores vacíos'} "
                f"de «{campo_medida}» al analizar con R."
            )
        columnas = (
            Columna(campo_grupo, "texto"),
            Columna(f"mediana de {campo_medida}", "numero"),
            Columna("filas", "entero"),
            Columna("valores atípicos", "entero"),
        )
        if not filas_csv:
            avisos.append(
                f"«{campo_medida}» no tiene valores numéricos que analizar con R. "
                "Revisa la salida o elige otra columna."
            )
            return Tabla(columnas, []), tuple(avisos)
        with self._temporal("etlmaster-r-datos-") as carpeta:
            entrada = Path(carpeta) / "datos.csv"
            salida = Path(carpeta) / "resultado.csv"
            with entrada.open("w", newline="", encoding="utf-8") as archivo:
                escritor = csv.DictWriter(archivo, fieldnames=["grupo", "valor"])
                escritor.writeheader()
                escritor.writerows(filas_csv)
            proceso = None
            for _origen, rscript in candidatos:
                salida.unlink(missing_ok=True)
                try:
                    proceso = self._ejecutar(
                        rscript,
                        _PLANTILLA_ANALISIS,
                        [str(entrada), str(salida)],
                        self.tiempo_limite,
                    )
                except ValueError:
                    if _origen == candidatos[-1][0]:
                        raise
                    continue
                if proceso.returncode == 0 and salida.is_file():
                    break
            if proceso is None or proceso.returncode != 0 or not salida.is_file():
                raise ValueError(
                    "El análisis con R ha fallado y este elemento no se ha "
                    "calculado. El resto del dashboard sigue igual. "
                    "Revisa el estado de R en Ajustes y ayuda."
                )
            with salida.open(newline="", encoding="utf-8") as archivo:
                filas_r = list(csv.DictReader(archivo))
        filas = [
            {
                campo_grupo: "sin valor" if fila["grupo"] == "\x01sin valor" else fila["grupo"],
                f"mediana de {campo_medida}": _numero(fila["mediana"]),
                "filas": int(float(fila["filas"])),
                "valores atípicos": int(float(fila["atipicos"])),
            }
            for fila in filas_r
        ]
        filas.sort(
            key=lambda fila: (
                fila[campo_grupo] == "sin valor",
                str(fila[campo_grupo]).casefold(),
            )
        )
        return Tabla(columnas, filas), tuple(avisos)

    def resumen_columna(
        self, tabla: Tabla, campo: str
    ) -> tuple[Tabla, tuple[str, ...]]:
        """Resumen estadístico de una columna, calculado con R.

        Es el cálculo del elemento «Resumen estadístico» del
        Dashboard: todo cálculo vive en R, así que sin R este
        elemento no inventa cifras y avisa en llano, como el
        elemento de análisis con R. El núcleo es el mismo que el
        código R generado de «Resumir una columna» (descriptivos):
        media, mediana, desviación típica, cuartiles y atípicos a
        1,5×IQR contados y nombrados, nunca quitados.

        Args:
            tabla: resultado actual de la salida.
            campo: columna numérica a resumir.

        Returns:
            Tupla ``(tabla_resumen, avisos)``. La tabla lleva una
            fila por concepto (``concepto`` texto, ``valor`` número;
            ``None`` cuando el concepto no se puede calcular, por
            ejemplo la desviación con un solo valor). Los avisos
            cuentan en lenguaje llano los valores vacíos dejados
            fuera y nombran los atípicos.

        Raises:
            ValueError: si el campo no está en la salida, algún
                valor no vacío no es número (sin cifra), R no está
                disponible o el cálculo falla, en lenguaje llano.
        """
        if len(tabla.filas) > MAX_FILAS_ANALISIS_R:
            raise ValueError(
                f"Este elemento con R admite hasta {MAX_FILAS_ANALISIS_R:,} filas "
                "y la salida tiene más. Agrupa o filtra antes de resumir; "
                "el resto del dashboard sigue igual."
            )
        columna = tabla.columna(campo)
        if columna is None:
            raise ValueError(f"El campo «{campo}» no está en la salida.")
        # El resumen respeta el tipo: «28,5 %» en porcentaje y «7:30»
        # en duración (minutos) son valores, no errores.
        tipo = columna.tipo if columna.tipo in ("porcentaje", "duracion") else "numero"
        valores_csv: list[str] = []
        vacios = 0
        malos: list[Valor] = []
        for fila in tabla.filas:
            valor = fila.get(campo)
            if es_vacio(valor):
                vacios += 1
                continue
            try:
                convertido = convertir(valor, tipo)
            except ValueError:
                malos.append(valor)
                continue
            assert isinstance(convertido, int | float)
            if isinstance(convertido, float) and not _es_finito(convertido):
                malos.append(valor)
            else:
                valores_csv.append(repr(float(convertido)))
        if malos:
            raise error_valores_que_no_encajan(campo, malos, tipo)
        candidatos = self.candidatos_rscript()
        if not candidatos:
            raise ValueError(
                "R no encontrado en este equipo, así que este elemento no "
                "se puede calcular. El resto del dashboard sigue igual. "
                "Descarga la última versión de R desde el enlace oficial de "
                "CRAN de este aviso, instálala y pulsa «Comprobar R»."
            )
        avisos: list[str] = []
        if vacios:
            avisos.append(
                f"Se {'ha dejado' if vacios == 1 else 'han dejado'} fuera "
                f"{vacios} {'valor vacío' if vacios == 1 else 'valores vacíos'} "
                f"de «{campo}» al resumir."
            )
        columnas = (Columna("concepto", "texto"), Columna("valor", "numero"))
        if not valores_csv:
            avisos.append(
                f"«{campo}» no tiene valores numéricos que resumir. "
                "Revisa la salida o elige otra columna."
            )
            filas = [
                {"concepto": concepto, "valor": None}
                for concepto in CONCEPTOS_RESUMEN
            ]
            return Tabla(columnas, filas), tuple(avisos)
        with self._temporal("etlmaster-r-datos-") as carpeta:
            entrada = Path(carpeta) / "datos.csv"
            salida = Path(carpeta) / "resultado.txt"
            with entrada.open("w", newline="", encoding="utf-8") as archivo:
                escritor = csv.writer(archivo)
                escritor.writerow(["valor"])
                escritor.writerows([valor] for valor in valores_csv)
            proceso = None
            for _origen, rscript in candidatos:
                salida.unlink(missing_ok=True)
                try:
                    proceso = self._ejecutar(
                        rscript,
                        _PLANTILLA_RESUMEN_COLUMNA,
                        [str(entrada), str(salida)],
                        self.tiempo_limite,
                    )
                except ValueError:
                    if _origen == candidatos[-1][0]:
                        raise
                    continue
                if proceso.returncode == 0 and salida.is_file():
                    break
            if proceso is None or proceso.returncode != 0 or not salida.is_file():
                raise ValueError(
                    "El resumen con R ha fallado y este elemento no se ha "
                    "calculado. El resto del dashboard sigue igual. "
                    "Revisa el estado de R en Ajustes y ayuda."
                )
            lineas = salida.read_text(encoding="utf-8").splitlines()
        crudos: dict[str, str] = {}
        for linea in lineas:
            clave, separador, resto = linea.partition("=")
            if separador:
                crudos[clave.strip()] = resto.strip()
        claves = (
            ("Valores", "valores"),
            ("Media", "media"),
            ("Mediana", "mediana"),
            ("Desviación típica", "desviacion"),
            ("Mínimo", "minimo"),
            ("Cuartil 1 (25 %)", "cuartil_1"),
            ("Cuartil 3 (75 %)", "cuartil_3"),
            ("Máximo", "maximo"),
            ("Valores atípicos", "atipicos"),
        )
        valores: dict[str, int | float | None] = {}
        no_cabe = False
        for concepto, clave in claves:
            texto = crudos.get(clave, "")
            try:
                numero = float(texto)
            except ValueError:
                numero = float("nan")
            if not _es_finito(numero):
                # La desviación de un solo valor es NA en R: queda
                # vacía sin aviso. Otro concepto que no cabe en un
                # número usable (p. ej. desviación desbordada) queda
                # vacío y se avisa; nunca un infinito disfrazado.
                valores[concepto] = None
                if concepto != "Desviación típica" or len(valores_csv) > 1:
                    no_cabe = True
                continue
            # Fuera el ruido binario redondeando a diez decimales,
            # sin convertir en cero un valor diminuto: por debajo de
            # una millonésima mandan doce cifras significativas.
            redondeado = (
                round(numero, 10)
                if abs(numero) >= 1e-6
                else float(f"{numero:.12g}")
            )
            valores[concepto] = (
                int(redondeado) if float(redondeado).is_integer() else redondeado
            )
        if no_cabe:
            avisos.append(
                f"Algún valor del resumen de «{campo}» es tan grande o tan "
                "pequeño que no cabe en un número usable y queda vacío; "
                "el resto del resumen sí es correcto."
            )
        lista_atipicos = [
            _formatear_atipico(trozo)
            for trozo in crudos.get("atipicos_lista", "").split(",")
            if trozo.strip()
        ]
        if lista_atipicos:
            lista = "; ".join(lista_atipicos[:10])
            if len(lista_atipicos) > 10:
                lista += ", …"
            avisos.append(
                f"Valores atípicos en «{campo}» (muy alejados del resto): {lista}. "
                "No se ha tocado ninguno; se corrigen en el lienzo si son errores."
            )
        filas = [
            {"concepto": concepto, "valor": valores[concepto]}
            for concepto in CONCEPTOS_RESUMEN
        ]
        return Tabla(columnas, filas), tuple(avisos)

    def comparar_grupos(
        self,
        tabla: Tabla,
        columna_grupo: str,
        columna_valor: str,
        grupo_a: str,
        grupo_b: str,
    ) -> dict:
        """Contrasta dos grupos con R base vía Rscript.

        Welch (no exige varianzas iguales), Mann-Whitney como alternativa
        sin suponer campana y Shapiro-Wilk por grupo para el supuesto de
        forma. Los datos viajan por CSV temporal con columnas renombradas
        (``grupo``/``valor``); el proceso corre sin shell, con tiempo
        límite y entorno mínimo, igual que el análisis del dashboard.

        Args:
            tabla: tabla que llega a la pieza.
            columna_grupo: columna que separa los grupos.
            columna_valor: columna numérica comparada.
            grupo_a: primer grupo (referencia).
            grupo_b: segundo grupo; la diferencia es B menos A.

        Returns:
            Dict con ``intervalo_min``, ``intervalo_max``, ``p_valor``,
            ``p_valor_mann_whitney``, ``shapiro_a`` y ``shapiro_b``
            (estos dos últimos pueden faltar si el grupo es muy pequeño
            o muy grande para Shapiro).

        Raises:
            ValueError: si R no está disponible o el contraste falla,
                con el motivo en lenguaje llano. El fallo queda aislado
                a esta pieza: el resto del banco sigue igual.
        """
        if len(tabla.filas) > MAX_FILAS_ANALISIS_R:
            raise ValueError(
                f"Comparar grupos admite hasta {MAX_FILAS_ANALISIS_R:,} filas "
                "y la tabla que llega tiene más. Filtra o agrupa antes de comparar."
            )
        for campo in (columna_grupo, columna_valor):
            if tabla.columna(campo) is None:
                raise ValueError(f"El campo «{campo}» no está en la tabla que llega.")
        filas_csv: list[dict[str, str]] = []
        malos: list[Valor] = []
        tipo_grupo = tabla.columna(columna_grupo).tipo  # type: ignore[union-attr]
        registro_grupos: dict = {}
        # Grupo elegido con otra escritura = mismo grupo según tipo.
        claves_elegidas = {
            clave_canonica(grupo_a, tipo_grupo),
            clave_canonica(grupo_b, tipo_grupo),
        }
        for fila in tabla.filas:
            grupo = fila.get(columna_grupo)
            valor = fila.get(columna_valor)
            if es_vacio(grupo) or es_vacio(valor):
                continue
            try:
                convertido = convertir(valor, _tipo_numerico_r(tabla, columna_valor))
            except ValueError:
                malos.append(valor)
                continue
            # La misma etiqueta canónica que enseña la pieza: la
            # misma fecha/número escrito de otra manera es un grupo,
            # y «sin valor» escrito se distingue del hueco vacío.
            etiqueta = etiqueta_canonica(grupo, tipo_grupo, registro_grupos)
            if (
                etiqueta not in (grupo_a, grupo_b)
                and clave_canonica(grupo, tipo_grupo) not in claves_elegidas
            ):
                continue
            # A R viaja la etiqueta elegida, para que su a/b sean los
            # de la pieza aunque la primera escritura fuera otra.
            if clave_canonica(grupo, tipo_grupo) == clave_canonica(grupo_a, tipo_grupo):
                etiqueta = grupo_a
            elif clave_canonica(grupo, tipo_grupo) == clave_canonica(grupo_b, tipo_grupo):
                etiqueta = grupo_b
            filas_csv.append(
                {"grupo": etiqueta, "valor": repr(float(convertido))}  # type: ignore[arg-type]
            )
        if malos:
            raise error_valores_que_no_encajan(
                columna_valor, malos, _tipo_numerico_r(tabla, columna_valor)
            )
        # Grupo pequeño o constante en los dos: error en llano aquí,
        # no el fallo genérico de R («essentially constant» en inglés
        # tras el proceso). Un solo grupo constante sí se contrasta.
        if grupo_a == grupo_b:
            raise ValueError(
                f"Elige dos grupos distintos para comparar: «{grupo_a}» "
                "contra sí mismo no es una comparación."
            )
        valores_por_grupo = {
            grupo: [float(fila["valor"]) for fila in filas_csv if fila["grupo"] == grupo]
            for grupo in (grupo_a, grupo_b)
        }
        if any(len(valores) < 2 for valores in valores_por_grupo.values()):
            raise ValueError(
                "No se puede contrastar: un grupo tiene menos de 2 filas "
                f"usadas («{grupo_a}»: {len(valores_por_grupo[grupo_a])}, "
                f"«{grupo_b}»: {len(valores_por_grupo[grupo_b])}). "
                "Añade filas o elige otros grupos."
            )
        if all(len(set(valores)) < 2 for valores in valores_por_grupo.values()):
            raise ValueError(
                "No se puede contrastar: en los dos grupos todos los "
                "valores son iguales, así que no hay variación que comparar."
            )
        candidatos = self.candidatos_rscript()
        if not candidatos:
            raise ValueError(
                "R no encontrado en este equipo, así que esta pieza no se "
                "puede contrastar. El resto del banco y el dashboard "
                "funcionan perfectos sin R. Pulsa «Instalación "
                "automática de R» en este aviso para instalarlo con "
                "tu permiso."
            )
        with self._temporal("etlmaster-r-comparar-") as carpeta:
            entrada = Path(carpeta) / "datos.csv"
            salida = Path(carpeta) / "resultado.txt"
            with entrada.open("w", newline="", encoding="utf-8") as archivo:
                escritor = csv.DictWriter(archivo, fieldnames=["grupo", "valor"])
                escritor.writeheader()
                escritor.writerows(filas_csv)
            proceso = None
            for _origen, rscript in candidatos:
                salida.unlink(missing_ok=True)
                try:
                    proceso = self._ejecutar(
                        rscript,
                        _PLANTILLA_COMPARAR_GRUPOS,
                        [str(entrada), str(salida), grupo_a, grupo_b],
                        self.tiempo_limite,
                    )
                except ValueError:
                    if _origen == candidatos[-1][0]:
                        raise
                    continue
                if proceso.returncode == 0 and salida.is_file():
                    break
            if proceso is None or proceso.returncode != 0 or not salida.is_file():
                raise ValueError(
                    "El contraste con R ha fallado y esta pieza no se ha "
                    "calculado. Revisa el estado de R en Ajustes y ayuda."
                )
            texto = salida.read_text(encoding="utf-8", errors="replace")
        contraste: dict[str, float] = {}
        for linea in texto.splitlines():
            clave, separador, valor = linea.partition("=")
            if not separador:
                continue
            try:
                numero = float(valor.strip())
            except ValueError:
                continue
            if numero == numero:  # NA de R llega como NaN: no se enseña
                contraste[clave.strip()] = numero
        if "p_valor" not in contraste:
            raise ValueError(
                "El contraste con R no ha devuelto un resultado que se "
                "entienda y esta pieza no se ha calculado."
            )
        return contraste

    def contingencia(
        self,
        tabla: Tabla,
        columna_filas: str,
        columna_columnas: str,
        metodo: str,
        simular: bool,
        semilla: int,
    ) -> dict:
        """Valor p del cruce de dos columnas con R base.

        Chi-cuadrado sin corrección de Yates o Fisher; con p simulado
        y semilla visible cuando los esperados son pequeños o Fisher
        cruza más de 2x2. Los conteos y supuestos ya los calculó la
        pieza; aquí solo viaja el contraste.

        Args:
            tabla: tabla que llega a la pieza.
            columna_filas: columna de las filas del cruce.
            columna_columnas: columna de las columnas del cruce.
            metodo: ``chi_cuadrado`` o ``fisher`` (ya decidido).
            simular: True si el p se simula.
            semilla: semilla visible de la simulación.

        Returns:
            Dict con ``p_valor``.

        Raises:
            ValueError: si R falta o el contraste falla, en llano y
                aislado a esta pieza.
        """
        if len(tabla.filas) > MAX_FILAS_ANALISIS_R:
            raise ValueError(
                f"La tabla de contingencia admite hasta {MAX_FILAS_ANALISIS_R:,} "
                "filas y la tabla que llega tiene más. Filtra o agrupa antes."
            )
        for campo in (columna_filas, columna_columnas):
            if tabla.columna(campo) is None:
                raise ValueError(f"El campo «{campo}» no está en la tabla que llega.")
        filas_csv: list[dict[str, str]] = []
        registro_filas: dict = {}
        registro_columnas: dict = {}
        tipo_filas = tabla.columna(columna_filas).tipo  # type: ignore[union-attr]
        tipo_columnas = tabla.columna(columna_columnas).tipo  # type: ignore[union-attr]
        for fila in tabla.filas:
            valor_fila = fila.get(columna_filas)
            valor_columna = fila.get(columna_columnas)
            if es_vacio(valor_fila) or es_vacio(valor_columna):
                continue
            # Misma categoría escrita de otra manera según su tipo
            # (fecha, número): un solo nivel en el cruce de R, como
            # en los conteos de la pieza.
            filas_csv.append(
                {
                    "en_filas": etiqueta_canonica(valor_fila, tipo_filas, registro_filas),
                    "en_columnas": etiqueta_canonica(
                        valor_columna, tipo_columnas, registro_columnas
                    ),
                }
            )
        candidatos = self.candidatos_rscript()
        if not candidatos:
            raise ValueError(
                "R no encontrado en este equipo, así que esta pieza no se "
                "puede contrastar. El resto del banco y el dashboard "
                "funcionan perfectos sin R. Pulsa «Instalación "
                "automática de R» en este aviso para instalarlo con "
                "tu permiso."
            )
        with self._temporal("etlmaster-r-contingencia-") as carpeta:
            entrada = Path(carpeta) / "datos.csv"
            salida = Path(carpeta) / "resultado.txt"
            with entrada.open("w", newline="", encoding="utf-8") as archivo:
                escritor = csv.DictWriter(archivo, fieldnames=["en_filas", "en_columnas"])
                escritor.writeheader()
                escritor.writerows(filas_csv)
            proceso = None
            for _origen, rscript in candidatos:
                salida.unlink(missing_ok=True)
                try:
                    proceso = self._ejecutar(
                        rscript,
                        _PLANTILLA_CONTINGENCIA,
                        [
                            str(entrada),
                            str(salida),
                            "fisher" if metodo == "fisher" else "chi",
                            "1" if simular else "0",
                            str(semilla),
                        ],
                        self.tiempo_limite,
                    )
                except ValueError:
                    if _origen == candidatos[-1][0]:
                        raise
                    continue
                if proceso.returncode == 0 and salida.is_file():
                    break
            if proceso is None or proceso.returncode != 0 or not salida.is_file():
                raise ValueError(
                    "El contraste con R ha fallado y esta pieza no se ha "
                    "calculado. Revisa el estado de R en Ajustes y ayuda."
                )
            texto = salida.read_text(encoding="utf-8", errors="replace")
        for linea in texto.splitlines():
            clave, separador, valor = linea.partition("=")
            if separador and clave.strip() == "p_valor":
                try:
                    numero = float(valor.strip())
                except ValueError:
                    break
                if numero == numero:
                    return {"p_valor": numero}
        raise ValueError(
            "El contraste con R no ha devuelto un resultado que se "
            "entienda y esta pieza no se ha calculado."
        )

    def _contraste_clave_valor(
        self,
        plantilla: str,
        campos: list[str],
        filas_csv: list[dict[str, str]],
        argumentos: list[str],
        prefijo: str,
        que: str,
    ) -> dict[str, float]:
        """Ejecuta una plantilla cerrada que devuelve clave=valor.

        Mismo control que comparar/contingencia: CSV temporal, proceso
        sin shell con tiempo límite y entorno mínimo, candidatos de
        Rscript en orden y fallo en llano aislado a la pieza.
        """
        candidatos = self.candidatos_rscript()
        if not candidatos:
            raise ValueError(
                "R no encontrado en este equipo, así que esta pieza no se "
                "puede contrastar. El resto del banco y el dashboard "
                "funcionan perfectos sin R. Pulsa «Instalación "
                "automática de R» en este aviso para instalarlo con "
                "tu permiso."
            )
        with self._temporal(prefijo) as carpeta:
            entrada = Path(carpeta) / "datos.csv"
            salida = Path(carpeta) / "resultado.txt"
            with entrada.open("w", newline="", encoding="utf-8") as archivo:
                escritor = csv.DictWriter(archivo, fieldnames=campos)
                escritor.writeheader()
                escritor.writerows(filas_csv)
            proceso = None
            for _origen, rscript in candidatos:
                salida.unlink(missing_ok=True)
                try:
                    proceso = self._ejecutar(
                        rscript,
                        plantilla,
                        [str(entrada), str(salida), *argumentos],
                        self.tiempo_limite,
                    )
                except ValueError:
                    if _origen == candidatos[-1][0]:
                        raise
                    continue
                if proceso.returncode == 0 and salida.is_file():
                    break
            if proceso is None or proceso.returncode != 0 or not salida.is_file():
                raise ValueError(
                    f"{que} con R ha fallado y esta pieza no se ha "
                    "contrastado. Revisa el estado de R en Ajustes y ayuda."
                )
            texto = salida.read_text(encoding="utf-8", errors="replace")
        contraste: dict[str, float] = {}
        for linea in texto.splitlines():
            clave, separador, valor = linea.partition("=")
            if not separador:
                continue
            try:
                numero = float(valor.strip())
            except ValueError:
                continue
            if numero == numero:  # NA de R llega como NaN: no se enseña
                contraste[clave.strip()] = numero
        if not contraste:
            raise ValueError(
                f"{que} con R no ha devuelto un resultado que se "
                "entienda y esta pieza no se ha contrastado."
            )
        return contraste

    def _filas_numericas_csv(
        self, tabla: Tabla, columnas: list[tuple[str, str]]
    ) -> list[dict[str, str]]:
        """Filas completas de columnas numéricas, renombradas para R."""
        for _renombrada, campo in columnas:
            if tabla.columna(campo) is None:
                raise ValueError(f"El campo «{campo}» no está en la tabla que llega.")
        filas_csv: list[dict[str, str]] = []
        malos: dict[str, list[Valor]] = {campo: [] for _, campo in columnas}
        for fila in tabla.filas:
            registro: dict[str, str] = {}
            completa = True
            for renombrada, campo in columnas:
                valor = fila.get(campo)
                if es_vacio(valor):
                    completa = False
                    continue
                try:
                    convertido = convertir(valor, _tipo_numerico_r(tabla, campo))
                except ValueError:
                    malos[campo].append(valor)
                    completa = False
                    continue
                registro[renombrada] = repr(float(convertido))  # type: ignore[arg-type]
            if completa:
                filas_csv.append(registro)
        for _renombrada, campo in columnas:
            if malos[campo]:
                raise error_valores_que_no_encajan(
                    campo, malos[campo], _tipo_numerico_r(tabla, campo)
                )
        return filas_csv

    def correlacion(self, tabla: Tabla, columna_x: str, columna_y: str, metodo: str) -> dict:
        """Intervalo y valor p de la correlación con R base.

        Pearson con su intervalo del 95 %; Spearman solo con valor p
        (R no da intervalo aquí y no se inventa). El coeficiente ya lo
        calculó la pieza.

        Raises:
            ValueError: si R falta o el contraste falla, en llano y
                aislado a esta pieza.
        """
        if len(tabla.filas) > MAX_FILAS_ANALISIS_R:
            raise ValueError(
                f"La correlación admite hasta {MAX_FILAS_ANALISIS_R:,} filas "
                "y la tabla que llega tiene más. Filtra o agrupa antes."
            )
        filas_csv = self._filas_numericas_csv(tabla, [("x", columna_x), ("y", columna_y)])
        return self._contraste_clave_valor(
            _PLANTILLA_CORRELACION,
            ["x", "y"],
            filas_csv,
            [metodo],
            "etlmaster-r-correlacion-",
            "La correlación",
        )

    def regresion(
        self, tabla: Tabla, columna_respuesta: str, columnas_predictoras: list[str]
    ) -> dict:
        """Errores estándar, t y valores p de la regresión con ``lm``.

        Coeficientes, R² y residuos ya los calculó la pieza; aquí
        viaja el contraste de cada término y el del modelo.

        Raises:
            ValueError: si R falta o el contraste falla, en llano.
        """
        if len(tabla.filas) > MAX_FILAS_ANALISIS_R:
            raise ValueError(
                f"La regresión admite hasta {MAX_FILAS_ANALISIS_R:,} filas "
                "y la tabla que llega tiene más. Filtra o agrupa antes."
            )
        columnas = [("y", columna_respuesta)] + [
            (f"x{i}", nombre) for i, nombre in enumerate(columnas_predictoras, start=1)
        ]
        filas_csv = self._filas_numericas_csv(tabla, columnas)
        return self._contraste_clave_valor(
            _PLANTILLA_REGRESION,
            [renombrada for renombrada, _ in columnas],
            filas_csv,
            [],
            "etlmaster-r-regresion-",
            "La regresión",
        )

    def serie_temporal(self, valores: list[float], periodo: int, pasos: int) -> dict:
        """Intervalo de predicción de la serie con ``predict.lm``.

        Mismo modelo aditivo declarado de la pieza (tendencia recta
        más estacional por posición si el periodo se pudo estimar);
        la previsión puntual ya la calculó la pieza y aquí viaja su
        intervalo del 95 %, que incluye el ruido de cada paso.

        Raises:
            ValueError: si R falta o el contraste falla, en llano.
        """
        if len(valores) > MAX_FILAS_ANALISIS_R:
            raise ValueError(
                f"La serie admite hasta {MAX_FILAS_ANALISIS_R:,} pasos "
                "y la tabla que llega tiene más. Agrupa antes a pasos más grandes."
            )
        filas_csv = [{"valor": repr(float(valor))} for valor in valores]
        return self._contraste_clave_valor(
            _PLANTILLA_SERIE_TEMPORAL,
            ["valor"],
            filas_csv,
            [str(periodo), str(pasos)],
            "etlmaster-r-serie-",
            "La serie temporal",
        )

