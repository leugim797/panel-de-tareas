/* =====================================================================
   LECTORES DE LAS FUENTES (Agenda del Excel y calendario .ics de Canvas)
   No saben de dónde viene el dato: hoy, de lo que se pega o se sube;
   en la Etapa 6, de lo que entregue el conector. Así no se rehacen.
   Son parte de la capa de Fuentes (núcleo): los usan los adaptadores de
   04-fuentes.js y 04b-fuentes-claude.js, y Estudios solo los resultados.
   ===================================================================== */
const SEPARADOR_TABULADOR = '\t';
const SEPARADORES_CSV = [';', ','];        // Excel en español guarda los .csv con «;»
const COLUMNA_ASIGNATURA = 0;              // Hoja Agenda: A Asignatura, B Asunto, C Fecha (D se ignora)
const COLUMNA_ASUNTO = 1;
const COLUMNA_FECHA = 2;
const TEXTO_CABECERA_AGENDA = 'asignatura';
// Fechas como número de serie de Excel: días desde el 30 de diciembre de 1899 (válido desde marzo de 1900)
const ORIGEN_SERIE_EXCEL = '1899-12-30';
const SERIE_EXCEL_MINIMA = 61;
const PATRON_FECHA_DMA = /^(\d{1,2})\/(\d{1,2})\/(\d{4})$/;   // 6/11/2026 o 06/11/2026
const PATRON_SERIE_EXCEL = /^\d{2,6}(\.\d+)?$/;               // 45962 (o 45962.5 si lleva hora)
// .ics: «DTSTART;VALUE=DATE:20261106» o «DTSTART:20261106T225900Z»
const PATRON_FECHA_ICS = /^(\d{4})(\d{2})(\d{2})(?:T(\d{2})(\d{2})(\d{2})(Z)?)?$/;
const PATRON_CURSO_FINAL = /\s*\[([^\]]+)\]\s*$/;              // «Entregable 2 [Curso de Fotografía]»

/* ----- Texto pegado o .csv → tabla de celdas ----- */

// Recibe una línea de .csv y su separador; devuelve sus celdas (respeta las comillas: "a; b" es una sola celda).
function separarLineaCSV(linea, separador) {
  const celdas = [];
  let actual = '';
  let entreComillas = false;
  for (let posicion = 0; posicion < linea.length; posicion++) {
    const caracter = linea[posicion];
    if (caracter === '"' && entreComillas && linea[posicion + 1] === '"') {
      actual += '"';      // «""» dentro de comillas es una comilla escrita
      posicion++;
    } else if (caracter === '"') {
      entreComillas = !entreComillas;
    } else if (caracter === separador && !entreComillas) {
      celdas.push(actual);
      actual = '';
    } else {
      actual += caracter;
    }
  }
  celdas.push(actual);
  return celdas;
}

// Recibe el texto pegado del Excel (columnas separadas por tabuladores) o un .csv;
// devuelve una tabla de celdas: una lista de filas, cada una con sus celdas de texto.
function separarCeldasPegadas(texto) {
  const lineas = String(texto).replace(/\r\n?/g, '\n').split('\n').filter((linea) => linea.trim());
  if (lineas.some((linea) => linea.includes(SEPARADOR_TABULADOR))) {
    return lineas.map((linea) => linea.split(SEPARADOR_TABULADOR));
  }
  // Sin tabuladores es un .csv: se usa el separador que más aparezca en la primera línea
  const separador = SEPARADORES_CSV.reduce((elegido, candidato) =>
    lineas[0].split(candidato).length > lineas[0].split(elegido).length ? candidato : elegido);
  return lineas.map((linea) => separarLineaCSV(linea, separador));
}

/* ----- Agenda del Excel ----- */

// Recibe tres números (año, mes, día) y devuelve «AAAA-MM-DD» si la fecha existe (31/02 no), o null.
function fechaSiExiste(anio, mes, dia) {
  const fecha = `${anio}-${conDosCifras(mes)}-${conDosCifras(dia)}`;
  if (mes < 1 || mes > 12 || dia < 1) return null;
  return dia <= contarDiasDelMes(fecha.slice(0, 7)) ? fecha : null;
}

// Recibe el valor de la celda de fecha (texto «dd/mm/aaaa», «AAAA-MM-DD» o número de serie de Excel)
// y devuelve «AAAA-MM-DD», o null si está vacía o no se entiende (la fila no se pierde).
function leerFechaExcel(valor) {
  if (valor === null || valor === undefined) return null;
  const texto = String(valor).trim();
  if (!texto) return null;
  const dma = texto.match(PATRON_FECHA_DMA);
  if (dma) return fechaSiExiste(Number(dma[3]), Number(dma[2]), Number(dma[1]));
  if (PATRON_FECHA.test(texto)) return fechaSiExiste(...texto.split('-').map(Number));
  if (PATRON_SERIE_EXCEL.test(texto)) {
    const dias = Math.floor(Number(texto));  // La parte decimal sería la hora
    return dias >= SERIE_EXCEL_MINIMA ? sumarDias(ORIGEN_SERIE_EXCEL, dias) : null;
  }
  return null;
}

// Recibe la tabla de celdas de la hoja Agenda y devuelve las filas válidas [{ asignatura, titulo, fecha }].
// Se saltan la cabecera, las filas vacías (las que solo dicen «Ya pasó») y las que no tienen asignatura o asunto.
// La columna «Días que faltan» se ignora: el panel lo calcula.
function interpretarFilasAgenda(celdas) {
  const filas = [];
  for (const fila of celdas) {
    const asignatura = String(fila[COLUMNA_ASIGNATURA] ?? '').trim();
    const titulo = String(fila[COLUMNA_ASUNTO] ?? '').trim();
    if (!asignatura || !titulo) continue;
    if (normalizarNombre(asignatura) === TEXTO_CABECERA_AGENDA) continue;
    filas.push({ asignatura, titulo, fecha: leerFechaExcel(fila[COLUMNA_FECHA]) });
  }
  return filas;
}

/* ----- Calendario .ics de Canvas ----- */

// Recibe el texto de un .ics y devuelve sus líneas «desplegadas»: en un .ics, una línea que empieza
// por espacio continúa la anterior.
function desplegarLineasICS(texto) {
  const lineas = [];
  for (const linea of String(texto).replace(/\r\n?/g, '\n').split('\n')) {
    if ((linea.startsWith(' ') || linea.startsWith('\t')) && lineas.length > 0) lineas[lineas.length - 1] += linea.slice(1);
    else lineas.push(linea);
  }
  return lineas;
}

// Recibe un texto de .ics y le quita las barras de escape: «\,» → «,», «\;» → «;», «\n» → salto.
function quitarEscapesICS(valor) {
  return valor.replace(/\\n/gi, '\n').replace(/\\([,;\\])/g, '$1');
}

// Recibe el valor de DTSTART (fecha o fecha y hora) y devuelve { fecha, fechaSinCorregir? }: la fecha límite
// «AAAA-MM-DD» y, si se ha corregido, la del día sin corregir (ver fechasDeEventoGoogle).
// Canvas guarda la hora en UTC: se decide igual que lo leído de Google Calendar (fechaDeEventoGoogle, en
// 04b-fuentes-claude.js), con la hora local y la regla de la madrugada, para que el mismo evento dé la misma fecha
// por los dos caminos.
function leerFechasICS(valor) {
  const partes = String(valor).trim().match(PATRON_FECHA_ICS);
  if (!partes) return { fecha: null };
  const [, anio, mes, dia, hora, minuto, segundo, enUTC] = partes;
  if (!hora || !enUTC) return { fecha: fechaSiExiste(Number(anio), Number(mes), Number(dia)) };
  const momento = new Date(Date.UTC(Number(anio), Number(mes) - 1, Number(dia), Number(hora), Number(minuto), Number(segundo)));
  return fechasDeEventoGoogle({ dateTime: momento.toISOString() });
}

// Recibe el texto de un .ics de Canvas y devuelve sus eventos [{ idFuente, curso, titulo, fecha }].
// Canvas pone el curso entre corchetes al final del título: «Entregable 2 [Curso de Fotografía]».
// No se guarda ningún enlace del fichero (el del calendario lleva un código personal).
function leerCalendarioICS(texto) {
  const eventos = [];
  let actual = null;
  for (const linea of desplegarLineasICS(texto)) {
    if (linea === 'BEGIN:VEVENT') {
      actual = {};
    } else if (linea === 'END:VEVENT' && actual) {
      if (actual.resumen) eventos.push(actual);
      actual = null;
    } else if (actual) {
      const separador = linea.indexOf(':');
      if (separador < 0) continue;
      const nombre = linea.slice(0, separador).split(';')[0].toUpperCase();  // «DTSTART;VALUE=DATE» → «DTSTART»
      const valor = linea.slice(separador + 1);
      if (nombre === 'UID') actual.uid = valor.trim();
      if (nombre === 'SUMMARY') actual.resumen = quitarEscapesICS(valor).trim();
      if (nombre === 'DTSTART') Object.assign(actual, leerFechasICS(valor));
      // Un evento que escribió el panel (lleva su marca) no es de Canvas: se ignora. De la descripción no se guarda nada
      if (nombre === 'DESCRIPTION' && valor.includes(PREFIJO_MARCA_DEL_PANEL)) actual.delPanel = true;
    }
  }
  return eventos.filter((evento) => !evento.delPanel).map(({ uid, resumen, fecha, fechaSinCorregir }) => {
    const curso = resumen.match(PATRON_CURSO_FINAL);
    return {
      idFuente: uid || null,
      curso: curso ? curso[1].trim() : '',
      titulo: curso ? resumen.slice(0, curso.index).trim() : resumen,
      fecha: fecha || null,
      ...(fechaSinCorregir ? { fechaSinCorregir } : {})
    };
  });
}
