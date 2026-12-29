"use strict";
/* Clave de igualdad para la muestra de «Comprobar calidad»:
   vive aparte para que el editor no pase de tamaño. Se carga
   antes que editor-calidad.js, que es quien la usa. */
/* Clave de igualdad de la muestra, la misma vara que al ejecutar
   (_clave_calidad): en texto, correo y dirección web manda la
   escritura (tal cual si la casilla está marcada; sin distinguir
   mayúsculas ni espacios extremos si no); en lo demás manda el
   valor, marcada o no: 01 y 1 son el mismo número, «05/02/2026» y
   «2026-02-05» la misma fecha y «7:30» y 450 la misma duración. Un
   valor que no encaja con el tipo de su columna se queda como texto
   recortado en minúsculas, igual que al ejecutar. */
const TIPOS_TEXTO_MUESTRA = ["texto", "email", "url"];
function tipoColumnaMuestra(nombre) {
  const columna = (estado.columnasEntrada[0] || [])
    .find((c) => c.nombre === nombre);
  return columna ? columna.tipo : null;
}
function claveDecimalMuestra(signo, digitos, exponente) {
  /* Cifras sin ceros de sobra por un exponente de diez: dos
     escrituras del mismo número dan la misma clave y un entero
     grande no se funde con su vecino al pasar por un float. */
  let cifras = digitos.replace(/^0+/, "");
  if (!cifras) return "numero:0";
  let exp = exponente;
  while (cifras.endsWith("0")) { cifras = cifras.slice(0, -1); exp++; }
  return "numero:" + (signo < 0 ? "-" : "") + cifras + "e" + exp;
}
function claveNumeroJsMuestra(numero) {
  if (!Number.isFinite(numero)) return null;
  if (numero === 0) return "numero:0";
  const coincidencia = /^([+-]?)(\d+)(?:\.(\d+))?(?:e([+-]?\d+))?$/
    .exec(String(numero));
  if (!coincidencia) return null;
  const fraccion = coincidencia[3] || "";
  return claveDecimalMuestra(coincidencia[1] === "-" ? -1 : 1,
    coincidencia[2] + fraccion,
    Number(coincidencia[4] || 0) - fraccion.length);
}
const SIMBOLOS_MONEDA_MUESTRA = "€$£¥₹₽";
const CODIGOS_MONEDA_MUESTRA = new Set(["EUR", "USD", "GBP", "JPY",
  "CHF", "MXN", "ARS", "COP", "CLP", "PEN", "BRL", "CAD", "AUD",
  "CNY", "INR", "RUB", "KRW", "TRY", "ZAR", "PLN", "SEK", "NOK",
  "DKK", "CZK", "HUF", "RON", "BGN", "ILS", "AED", "SAR", "QAR",
  "KWD"]);
function sinMonedaMuestra(texto) {
  const limpio = texto.trim();
  if (SIMBOLOS_MONEDA_MUESTRA.includes(limpio[0]))
    return limpio.slice(1).trim();
  if (SIMBOLOS_MONEDA_MUESTRA.includes(limpio[limpio.length - 1]))
    return limpio.slice(0, -1).trim();
  if (limpio.length > 3 &&
      CODIGOS_MONEDA_MUESTRA.has(limpio.slice(0, 3).toUpperCase()) &&
      " \t ".includes(limpio[3]))
    return limpio.slice(3).trim();
  if (limpio.length > 3 &&
      CODIGOS_MONEDA_MUESTRA.has(limpio.slice(-3).toUpperCase()) &&
      " \t ".includes(limpio[limpio.length - 4]))
    return limpio.slice(0, -3).trim();
  return limpio;
}
function gruposMilesMuestra(parteEntera, separador) {
  const grupos = parteEntera.split(separador);
  if (!/^\d+$/.test(grupos[0]) || grupos[0].length > 3) return null;
  if (grupos.slice(1).some((grupo) => !/^\d{3}$/.test(grupo)))
    return null;
  return grupos.join("");
}
/* Número escrito en cualquier estilo habitual, como clave, o null si
   no es un número: coma o punto decimal (manda el último signo si
   van los dos), miles con el otro signo o con espacio, moneda en un
   extremo, contable entre paréntesis y exponente. «1.234» con un
   solo signo es decimal, como al ejecutar. */
function claveNumeroTextoMuestra(textoCrudo) {
  let limpio = sinMonedaMuestra(String(textoCrudo).trim());
  if (!limpio) return null;
  let negativo = false;
  if (limpio.startsWith("(") && limpio.endsWith(")")) {
    negativo = true;
    limpio = sinMonedaMuestra(limpio.slice(1, -1).trim());
    if ("+-".includes(limpio[0])) return null;
  }
  if ("+-".includes(limpio[0])) {
    negativo = limpio[0] === "-";
    limpio = limpio.slice(1).trim();
  }
  if (!limpio || /[^\d\s.,eE]/.test(limpio.replace(/[\u00a0\u202f\u2009]/g, " ")))
    return null;
  let exponente = 0;
  const conExponente = /^(.+?)[eE]([+-]?\d+)$/.exec(limpio);
  if (conExponente && /\d$/.test(conExponente[1])) {
    limpio = conExponente[1];
    exponente = Number(conExponente[2]);
  }
  limpio = limpio.replace(/[\u00a0\u202f\u2009]/g, " ");
  let digitos = null, decimales = "";
  if (limpio.includes(" ")) {
    const coincidencia = /^(\d{1,3}(?: \d{3})+)(?:([.,])(\d*))?$/
      .exec(limpio);
    if (!coincidencia) return null;
    digitos = coincidencia[1].replace(/ /g, "");
    decimales = coincidencia[3] || "";
    if (coincidencia[2] && !decimales) decimales = "0";
  } else if (limpio.includes(".") && limpio.includes(",")) {
    const decimal = limpio.lastIndexOf(".") > limpio.lastIndexOf(",")
      ? "." : ",";
    const miles = decimal === "." ? "," : ".";
    const corte = limpio.lastIndexOf(decimal);
    digitos = gruposMilesMuestra(limpio.slice(0, corte), miles);
    decimales = limpio.slice(corte + 1);
    if (digitos === null || !/^\d+$/.test(decimales)) return null;
  } else if (limpio.includes(".") || limpio.includes(",")) {
    const separador = limpio.includes(".") ? "." : ",";
    if (limpio.split(separador).length > 2) {
      digitos = gruposMilesMuestra(limpio, separador);
      if (digitos === null) return null;
    } else {
      const [parteEntera, parteDecimal] = limpio.split(separador);
      if (parteEntera && !/^\d+$/.test(parteEntera)) return null;
      if (parteDecimal && !/^\d+$/.test(parteDecimal)) return null;
      if (!parteEntera && !parteDecimal) return null;
      digitos = parteEntera || "0";
      decimales = parteDecimal || "0";
    }
  } else if (/^\d+$/.test(limpio)) {
    digitos = limpio;
  } else {
    return null;
  }
  /* Con decimales o exponente escritos, al ejecutar manda el float:
     «1e309» no cabe y no encaja, y «1e-400» vale cero. Sin ellos es
     un entero exacto, por grande que sea. */
  if (decimales || exponente) {
    const numero = Number((negativo ? "-" : "") + digitos + "." +
      (decimales || "0") + "e" + exponente);
    return claveNumeroJsMuestra(numero);
  }
  return claveDecimalMuestra(negativo ? -1 : 1, digitos, 0);
}
function claveNumeroMuestra(tipo, valor) {
  if (typeof valor === "boolean") return null;
  if (typeof valor === "number") return claveNumeroJsMuestra(valor);
  if (typeof valor !== "string") return null;
  let texto = valor.trim();
  if (tipo === "porcentaje" && texto.endsWith("%"))
    texto = texto.slice(0, -1).trim();
  const clave = claveNumeroTextoMuestra(texto);
  if (clave === null || tipo !== "entero") return clave;
  /* En número sin decimales, 1,0 encaja y 1,5 no. */
  const coincidencia = /^numero:(-?\d+)e(-?\d+)$/.exec(clave);
  return clave === "numero:0" ||
    (coincidencia && Number(coincidencia[2]) >= 0) ? clave : null;
}
function claveDuracionMuestra(valor) {
  if (typeof valor === "boolean") return null;
  if (typeof valor === "number") return claveNumeroJsMuestra(valor);
  if (typeof valor !== "string") return null;
  const texto = valor.trim();
  const conDosPuntos = /^([+-]?)(\d+):([0-5]\d)(?::([0-5]\d)(?:[.,](\d+))?)?$/
    .exec(texto);
  if (conDosPuntos) {
    const [, signo, horas, minutos, segundos, fraccion] = conDosPuntos;
    if (!fraccion) {
      const totalSegundos = BigInt(horas) * 3600n +
        BigInt(minutos) * 60n + BigInt(segundos || 0);
      if (totalSegundos % 60n === 0n)
        return claveDecimalMuestra(signo === "-" ? -1 : 1,
          String(totalSegundos / 60n), 0);
      if (totalSegundos > 9007199254740992n) return null;
      return claveNumeroJsMuestra(
        (signo === "-" ? -1 : 1) * Number(totalSegundos) / 60);
    }
    if (horas.replace(/^0+/, "").length > 15) return null;
    const total = Number(horas) * 60 + Number(minutos) +
      (Number(segundos || 0) + Number("0." + fraccion)) / 60;
    return claveNumeroJsMuestra(signo === "-" ? -total : total);
  }
  const conUnidades = /^([+-]?)\s*(?:(\d+(?:[.,]\d+)?)\s*h(?:oras?)?)?\s*(?:(\d+(?:[.,]\d+)?)\s*(?:min(?:utos?)?|m))?\s*(?:(\d+(?:[.,]\d+)?)\s*s(?:eg(?:undos?)?)?)?$/i
    .exec(texto);
  if (!conUnidades ||
      !(conUnidades[2] || conUnidades[3] || conUnidades[4]))
    return null;
  const partes = [conUnidades[2] || "0", conUnidades[3] || "0",
    conUnidades[4] || "0"];
  if (partes.every((parte) => /^\d+$/.test(parte))) {
    const totalSegundos = BigInt(partes[0]) * 3600n +
      BigInt(partes[1]) * 60n + BigInt(partes[2]);
    if (totalSegundos % 60n === 0n)
      return claveDecimalMuestra(conUnidades[1] === "-" ? -1 : 1,
        String(totalSegundos / 60n), 0);
    if (totalSegundos > 9007199254740992n) return null;
    return claveNumeroJsMuestra(
      (conUnidades[1] === "-" ? -1 : 1) * Number(totalSegundos) / 60);
  }
  const total = Number(partes[0].replace(",", ".")) * 60 +
    Number(partes[1].replace(",", ".")) +
    Number(partes[2].replace(",", ".")) / 60;
  return claveNumeroJsMuestra(conUnidades[1] === "-" ? -total : total);
}
const MESES_MUESTRA = { enero: 1, ene: 1, febrero: 2, feb: 2,
  marzo: 3, mar: 3, abril: 4, abr: 4, mayo: 5, may: 5, junio: 6,
  jun: 6, julio: 7, jul: 7, agosto: 8, ago: 8, septiembre: 9,
  setiembre: 9, sep: 9, sept: 9, octubre: 10, oct: 10,
  noviembre: 11, nov: 11, diciembre: 12, dic: 12 };
function sinAcentosMuestra(texto) {
  return texto.toLowerCase().normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "");
}
function fechaIsoMuestra(anioTexto, mes, dia) {
  let anio;
  if (anioTexto === undefined || anioTexto === null || anioTexto === "") {
    anio = Number(new Intl.DateTimeFormat("en",
      { timeZone: "Europe/Madrid", year: "numeric" })
      .format(new Date()));
  } else if (String(anioTexto).length === 2) {
    const corto = Number(anioTexto);
    anio = corto <= 49 ? 2000 + corto : 1900 + corto;
  } else {
    anio = Number(anioTexto);
  }
  const bisiesto = anio % 4 === 0 && (anio % 100 !== 0 || anio % 400 === 0);
  const diasMes = [31, bisiesto ? 29 : 28, 31, 30, 31, 30, 31, 31, 30,
    31, 30, 31][mes - 1];
  if (!diasMes || dia < 1 || dia > diasMes) return null;
  return String(anio).padStart(4, "0") + "-" +
    String(mes).padStart(2, "0") + "-" + String(dia).padStart(2, "0");
}
function interpretarFechaMuestra(textoCrudo) {
  const limpio = sinAcentosMuestra(String(textoCrudo).trim())
    .split(/\s+/).join(" ")
    .replace(/^(?:lunes|martes|miercoles|jueves|viernes|sabado|domingo)\.?\s*,?\s+|^(?:lun|mar|mie|jue|vie|sab|dom)(?:\.|,)\s+/, "");
  let coincidencia = /^(\d{4})([-/.])(\d{1,2})\2(\d{1,2})$/.exec(limpio);
  if (coincidencia)
    return fechaIsoMuestra(coincidencia[1], Number(coincidencia[3]),
      Number(coincidencia[4]));
  coincidencia = /^(\d{1,2})([-/.])(\d{1,2})(?:\2(\d{2}|\d{4}))?$/
    .exec(limpio);
  if (coincidencia)
    return fechaIsoMuestra(coincidencia[4], Number(coincidencia[3]),
      Number(coincidencia[1]));
  const conEspacios = limpio.replace(/[-/,]/g, " ")
    .split(/\s+/).filter(Boolean).join(" ");
  coincidencia = /^(\d{1,2})(?: de)? ([a-z]+)\.?(?: de)?(?: (\d{2}|\d{4}))?$/
    .exec(conEspacios);
  if (coincidencia)
    return MESES_MUESTRA[coincidencia[2]]
      ? fechaIsoMuestra(coincidencia[3], MESES_MUESTRA[coincidencia[2]],
          Number(coincidencia[1]))
      : null;
  coincidencia = /^([a-z]+)\.? (\d{1,2})(?: (\d{2}|\d{4}))?$/
    .exec(conEspacios);
  if (coincidencia)
    return MESES_MUESTRA[coincidencia[1]]
      ? fechaIsoMuestra(coincidencia[3], MESES_MUESTRA[coincidencia[1]],
          Number(coincidencia[2]))
      : null;
  return null;
}
function horaPartesMuestra(hora, minuto, segundo, fraccion, amPm) {
  let valorHora = Number(hora);
  if (amPm) {
    if (valorHora < 1 || valorHora > 12) return null;
    const esPm = amPm.toLowerCase().replace(/[.\s]/g, "").startsWith("p");
    valorHora = valorHora % 12 + (esPm ? 12 : 0);
  }
  if (valorHora > 23 || Number(minuto) > 59 ||
      Number(segundo || 0) > 59)
    return null;
  return { hora: valorHora, minuto: Number(minuto),
    segundo: Number(segundo || 0),
    micro: Number(((fraccion || "0") + "000000").slice(0, 6)) };
}
function horaIsoMuestra(hora) {
  const base = String(hora.hora).padStart(2, "0") + ":" +
    String(hora.minuto).padStart(2, "0");
  if (hora.micro)
    return base + ":" + String(hora.segundo).padStart(2, "0") + "." +
      String(hora.micro).padStart(6, "0");
  return hora.segundo
    ? base + ":" + String(hora.segundo).padStart(2, "0") : base;
}
function zonaIsoMuestra(zona) {
  if (!zona) return "";
  if (zona === "Z" || zona === "z") return "+00:00";
  const digitos = zona.slice(1).replace(":", "");
  const horas = Number(digitos.slice(0, 2));
  const minutos = Number(digitos.slice(2));
  if (minutos > 59 || horas > 14 || (horas === 14 && minutos))
    return null;
  return zona[0] + String(horas).padStart(2, "0") + ":" +
    String(minutos).padStart(2, "0");
}
function interpretarMomentoMuestra(textoCrudo) {
  const limpio = String(textoCrudo).trim();
  let coincidencia =
    /^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})(?::(\d{2})(?:\.(\d+))?)?(Z|[+-]\d{2}:?\d{2})?$/i
      .exec(limpio);
  if (coincidencia) {
    const fecha = fechaIsoMuestra(coincidencia[1],
      Number(coincidencia[2]), Number(coincidencia[3]));
    const hora = horaPartesMuestra(coincidencia[4], coincidencia[5],
      coincidencia[6], coincidencia[7], null);
    const zona = zonaIsoMuestra(coincidencia[8]);
    if (!fecha || !hora || zona === null) return null;
    return { fecha, hora,
      iso: fecha + "T" + String(hora.hora).padStart(2, "0") + ":" +
        String(hora.minuto).padStart(2, "0") + ":" +
        String(hora.segundo).padStart(2, "0") +
        (hora.micro ? "." + String(hora.micro).padStart(6, "0") : "") +
        zona };
  }
  coincidencia =
    /^(.+?)[T ]+(\d{1,2}):(\d{2})(?::(\d{2})(?:\.(\d{1,6}))?)?\s*(a\.?\s?m\.?|p\.?\s?m\.?|am|pm)?\s*(Z|[+-]\d{2}:?\d{2})?$/i
      .exec(limpio);
  if (!coincidencia) return null;
  const fecha = interpretarFechaMuestra(coincidencia[1]);
  const hora = horaPartesMuestra(coincidencia[2], coincidencia[3],
    coincidencia[4], coincidencia[5], coincidencia[6]);
  const zona = zonaIsoMuestra(coincidencia[7]);
  if (!fecha || !hora || zona === null) return null;
  return { fecha, hora,
    iso: fecha + "T" + String(hora.hora).padStart(2, "0") + ":" +
      String(hora.minuto).padStart(2, "0") + ":" +
      String(hora.segundo).padStart(2, "0") +
      (hora.micro ? "." + String(hora.micro).padStart(6, "0") : "") +
      zona };
}
function claveFechaMuestra(tipo, valor) {
  if (typeof valor !== "string") return null;
  const texto = valor.trim();
  const fecha = interpretarFechaMuestra(texto);
  const momento = interpretarMomentoMuestra(texto);
  if (tipo === "fecha") {
    const iso = fecha || (momento && momento.fecha);
    return iso ? "valor:" + iso : null;
  }
  if (tipo === "fecha_hora") {
    const iso = momento ? momento.iso
      : fecha ? fecha + "T" + "00:00:00" : null;
    return iso ? "valor:" + iso : null;
  }
  const coincidencia =
    /^(\d{1,2}):(\d{2})(?::(\d{2})(?:\.(\d{1,6}))?)?\s*(a\.?\s?m\.?|p\.?\s?m\.?|am|pm)?$/i
      .exec(texto);
  const hora = coincidencia
    ? horaPartesMuestra(coincidencia[1], coincidencia[2],
        coincidencia[3], coincidencia[4], coincidencia[5])
    : momento && momento.hora;
  return hora ? "valor:" + horaIsoMuestra(hora) : null;
}
function claveCalidadMuestra(tipo, valor, talCual) {
  if (talCual && TIPOS_TEXTO_MUESTRA.includes(tipo))
    return "texto-exacto:" +
      (typeof valor === "boolean" ? (valor ? "True" : "False")
        : String(valor));
  let clave = null;
  if (tipo === "texto") {
    clave = "valor:" + (typeof valor === "boolean"
      ? (valor ? "sí" : "no")
      : typeof valor === "number" && Number.isInteger(valor)
        ? String(BigInt(valor))
        : String(valor)).trim().toLowerCase();
  } else if (tipo === "email") {
    const texto = typeof valor === "string" ? valor.trim() : "";
    if (/^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$/
        .test(texto))
      clave = "valor:" + texto.toLowerCase();
  } else if (tipo === "url") {
    const texto = typeof valor === "string" ? valor.trim() : "";
    const anfitrion = /^https?:\/\/([^\s/$.?#][^\s]*)$/i.test(texto)
      ? texto.split("://")[1].split("/")[0].split(":")[0] : "";
    if (anfitrion.includes(".") ||
        anfitrion.toLowerCase() === "localhost")
      clave = "valor:" + texto.toLowerCase();
  } else if (["entero", "numero", "porcentaje"].includes(tipo)) {
    clave = claveNumeroMuestra(tipo, valor);
  } else if (tipo === "duracion") {
    clave = claveDuracionMuestra(valor);
  } else if (tipo === "si_no") {
    if (typeof valor === "boolean") clave = "si_no:" + (valor ? "sí" : "no");
    else if (valor === 0 || valor === 1)
      clave = "si_no:" + (valor ? "sí" : "no");
    else if (typeof valor === "string" &&
        ["sí", "si", "true"].includes(valor.trim().toLowerCase()))
      clave = "si_no:sí";
    else if (typeof valor === "string" &&
        ["no", "false"].includes(valor.trim().toLowerCase()))
      clave = "si_no:no";
  } else if (["fecha", "fecha_hora", "hora"].includes(tipo)) {
    clave = claveFechaMuestra(tipo, valor);
  }
  return clave !== null ? clave
    : "texto:" + String(valor).trim().toLowerCase();
}
