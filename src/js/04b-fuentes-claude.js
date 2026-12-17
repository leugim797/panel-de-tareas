/* =====================================================================
   FUENTES DESDE CLAUDE.AI (Etapas 6b y 6c): el Excel de la clase y Canvas, solo lectura
   Adaptador de la interfaz Fuentes (ver 04-fuentes.js) que lee la hoja Agenda
   con el conector de Microsoft 365. Solo usa dos herramientas de lectura
   (sharepoint_search y read_resource): no puede escribir en el Excel.
   Canvas se lee del calendario de Canvas suscrito en Google Calendar, con el
   conector de Google Calendar (list_calendars y list_events): ver más abajo.
   Lo pendiente se escribe en el calendario «Panel de tareas» (Etapa 6d,
   parte 2) con create_event, update_event y delete_event, SIEMPRE a través
   de una única función que comprueba el calendario: ver más abajo.
   Fuera de claude.ai, o sin el conector, se sigue usando el adaptador manual.
   El nombre del fichero vive en ajustes.nombreExcel y tu nombre en el Excel en ajustes.nombreAlumnoExcel, nunca en el código.
   Este fichero debe ir después de 04-fuentes.js.
   ===================================================================== */
const SERVIDOR_EXCEL = 'Microsoft 365';           // Nombre del conector tal como sale en claude.ai
const HERRAMIENTA_BUSCAR_FICHERO = 'sharepoint_search';
const HERRAMIENTA_LEER_FICHERO = 'read_resource';
const NUMERO_HOJA_AGENDA = 2;                      // Posición de la hoja en el libro (1 = primera)
const NOMBRE_HOJA_AGENDA = 'agenda';
const PREFIJO_URI_FICHERO = 'file:///';
const PATRON_URI_FICHERO = /file:\/\/\/[^\s"'<>\\]+/g;
const PATRON_CABECERA_HOJA = /^##\s*Sheet:\s*(.+?)(?:\s+[—–-]\s+\d+\s+rows.*)?$/i;
const PATRON_FIN_DE_FILAS = /^(Formulas:|##\s*Sheet:)/i;   // Tras las filas el conector añade las fórmulas
const ESPERA_REINTENTO_FUENTE_MS = 1500;
const MOTIVO_SIN_NOMBRE_EXCEL = 'Falta el nombre del fichero del Excel: escríbelo en Ajustes › Fuentes y copias.';
const MOTIVO_HOJA_DISTINTA = 'La hoja que ha llegado no es «Agenda». ¿Ha cambiado el orden de las hojas del Excel?';
const MOTIVO_FICHERO_NO_ENCONTRADO = 'No he encontrado ese fichero en tu OneDrive o SharePoint. Revisa el nombre en Ajustes › Fuentes y copias.';
const MOTIVOS_ERROR_CONECTOR = {
  needs_reauth: 'Hay que volver a conectar Microsoft 365 en claude.ai (Ajustes › Conectores).',
  server_not_connected: 'Falta el conector de Microsoft 365 en claude.ai (Ajustes › Conectores).',
  selection_required: 'Tienes dos conectores de Microsoft 365: elige uno cuando claude.ai te lo pida.',
  not_in_manifest: 'No has permitido que esta página use Microsoft 365.',
  consent_required: 'No has permitido que esta página use Microsoft 365.',
  not_granted: 'No has permitido que esta página use Microsoft 365.',
  blocked_by_policy: 'Tu organización no permite usar Microsoft 365 desde esta página.',
  approval_required: 'Tu organización pide aprobar cada lectura de Microsoft 365, y eso aún no funciona en páginas.'
};
const ERRORES_PASAJEROS = ['server_unavailable', 'rate_limited', 'upstream_error'];

/* ----- Piezas puras (se prueban sin conector) ----- */

// Recibe un bloque del resultado de una llamada al conector; devuelve su texto, o null si no lo tiene. Además de los
// bloques de texto, lee los «resource» ({ type: 'resource', resource: { text } }): es la forma normal de MCP para el
// resultado de read_resource (I-22, 14 nov).
function textoDeBloqueConector(bloque) {
  if (!bloque) return null;
  if (bloque.type === 'text' && typeof bloque.text === 'string') return bloque.text;
  if (bloque.type === 'resource' && bloque.resource && typeof bloque.resource.text === 'string') return bloque.resource.text;
  return null;
}

// Recibe el resultado de una llamada al conector y devuelve su texto ENTERO: todos sus bloques juntos y, si el payload
// es texto, también el payload cuando no está ya dentro (o el payload solo, si es él el que lo contiene todo). Hasta el
// 14 nov se usaba solo el payload si era texto: si el puente pone ahí solo el primer bloque y el conector manda un
// bloque por elemento (el listado de una carpeta), se perdía el resto (I-22, v34). Con la búsqueda y el Excel, payload
// y bloques traen el mismo texto: sale igual que antes.
function textoDeResultadoConector(resultado) {
  if (!resultado) return '';
  const juntos = (resultado.content || []).map(textoDeBloqueConector).filter((texto) => texto !== null).join('\n');
  if (typeof resultado.payload === 'string') {
    const payload = resultado.payload;
    if (!juntos || payload.includes(juntos)) return payload;
    return juntos.includes(payload) ? juntos : `${juntos}\n${payload}`;
  }
  if (juntos) return juntos;
  return resultado.payload === undefined ? '' : JSON.stringify(resultado.payload);
}

// Recibe el texto de una búsqueda y el nombre del fichero; devuelve la dirección «file:///…» del que
// mejor encaja o null. Sirve tanto si el conector devuelve JSON como texto: a cada dirección le toca el trozo
// de texto que hay hasta la mitad del camino con la dirección anterior y la siguiente, y se busca el nombre ahí.
function elegirDireccionDeFichero(texto, nombre) {
  const completo = String(texto);
  const buscado = normalizarNombre(nombre);
  const coincidencias = [...completo.matchAll(PATRON_URI_FICHERO)];
  if (coincidencias.length === 0) return null;
  const conNombre = coincidencias.find((coincidencia, posicion) => {
    const anterior = coincidencias[posicion - 1];
    const siguiente = coincidencias[posicion + 1];
    const desde = anterior ? Math.floor((anterior.index + anterior[0].length + coincidencia.index) / 2) : 0;
    const hasta = siguiente ? Math.floor((coincidencia.index + coincidencia[0].length + siguiente.index) / 2) : completo.length;
    return normalizarNombre(completo.slice(desde, hasta)).includes(buscado);
  });
  return (conNombre || coincidencias[0])[0];
}

// Recibe un texto y devuelve los valores JSON que hay en él, uno detrás de otro ({…} o […]), aunque vengan pegados o
// separados por saltos de línea. Lo que no es JSON se salta. Recorre el texto contando llaves y corchetes (fuera de
// las comillas) para saber dónde acaba cada uno.
function extraerValoresJSON(texto) {
  const completo = String(texto);
  const valores = [];
  let inicio = -1;
  let profundidad = 0;
  let enTexto = false;
  for (let posicion = 0; posicion < completo.length; posicion++) {
    const caracter = completo[posicion];
    if (enTexto) {
      if (caracter === '\\') posicion++;             // Se salta el carácter escapado (\" no cierra el texto)
      else if (caracter === '"') enTexto = false;
      continue;
    }
    if (caracter === '"' && profundidad > 0) enTexto = true;
    else if (caracter === '{' || caracter === '[') {
      if (profundidad === 0) inicio = posicion;
      profundidad++;
    } else if ((caracter === '}' || caracter === ']') && profundidad > 0) {
      profundidad--;
      if (profundidad === 0) {
        try { valores.push(JSON.parse(completo.slice(inicio, posicion + 1))); } catch { /* no era JSON: se salta */ }
      }
    }
  }
  return valores;
}

// Recibe una dirección «file:///<unidad>/<fichero>» y devuelve el id del fichero (su último trozo).
function idDeDireccion(direccion) {
  return String(direccion || '').split('/').filter(Boolean).pop() || '';
}

// Recibe el texto de sharepoint_search (un objeto JSON por fichero y, al final, { "totalResultCount": N }) y
// devuelve los ficheros [{ direccion, id, nombre, guardadoEl }]. guardadoEl es su lastModifiedDateTime (ISO, en UTC)
// o null. Solo se quedan esos cuatro datos: el resto de la respuesta (contenido, resumen, enlaces) no se usa.
function interpretarBusquedaDeFicheros(texto) {
  return extraerValoresJSON(texto).flatMap((valor) => (Array.isArray(valor) ? valor : [valor]))
    .filter((fichero) => fichero && typeof fichero.uri === 'string' && fichero.uri.startsWith(PREFIJO_URI_FICHERO))
    .map((fichero) => ({
      direccion: fichero.uri,
      id: String(fichero.id || idDeDireccion(fichero.uri)),
      nombre: String(fichero.name || ''),
      guardadoEl: typeof fichero.lastModifiedDateTime === 'string' ? fichero.lastModifiedDateTime : null
    }));
}

// Recibe los ficheros de una búsqueda y { id, nombre }; devuelve el que es (o null). Primero por id (el último trozo
// de la dirección que ya se conocía) y, si no, por nombre: igual (con o sin «.xlsx») mejor que solo contenido.
function elegirFichero(ficheros, { id = '', nombre = '' }) {
  const porId = id && ficheros.find((fichero) => fichero.id === id || idDeDireccion(fichero.direccion) === id);
  if (porId) return porId;
  const buscado = normalizarNombre(nombre).replace(/\.xlsx$/, '');
  if (!buscado) return null;
  const sinExtension = (fichero) => normalizarNombre(fichero.nombre).replace(/\.xlsx$/, '');
  return ficheros.find((fichero) => sinExtension(fichero) === buscado)
    || ficheros.find((fichero) => sinExtension(fichero).includes(buscado)) || null;
}

// Recibe el texto que devuelve read_resource para una hoja y devuelve { hoja, filas: tabla de celdas }.
// Quita lo que añade el conector (resumen del libro, cabecera de la hoja y lista de fórmulas).
function extraerHojaDelTexto(texto) {
  const lineas = String(texto).replace(/\r\n?/g, '\n').split('\n');
  const inicio = lineas.findIndex((linea) => PATRON_CABECERA_HOJA.test(linea.trim()));
  if (inicio < 0) return { hoja: null, filas: [] };
  const hoja = lineas[inicio].trim().match(PATRON_CABECERA_HOJA)[1].trim();
  const cuerpo = [];
  for (const linea of lineas.slice(inicio + 1)) {
    if (PATRON_FIN_DE_FILAS.test(linea.trim())) break;
    if (linea.trim().startsWith('[')) continue;      // Avisos del conector, como «[truncated…]»
    cuerpo.push(linea);
  }
  const hayTexto = cuerpo.some((linea) => linea.trim());
  return { hoja, filas: hayTexto ? separarCeldasPegadas(cuerpo.join('\n')) : [] };
}

// Recibe un error del conector y qué se estaba leyendo («el Excel», «las carpetas del aula»); devuelve la frase que
// se le enseña al usuario (según su código, no su texto).
function describirErrorDeConector(error, queSeLee = 'el Excel') {
  const codigo = error && error.code;
  if (MOTIVOS_ERROR_CONECTOR[codigo]) return MOTIVOS_ERROR_CONECTOR[codigo];
  if (codigo === 'tool_error') return `Microsoft 365 no ha podido leer ${queSeLee}${error.message ? `: ${error.message}` : '.'}`;
  if (ERRORES_PASAJEROS.includes(codigo)) return 'Microsoft 365 no responde ahora mismo. Vuelve a probar en un momento.';
  return `No se ha podido leer ${queSeLee} con Microsoft 365.`;
}

/* ----- Hojas de prácticas: solo la fila del usuario ----- */
// Cada hoja tiene una fila de cabeceras («Práctica 01_01_01 - 07/10/2026», «Revisado por», …) y una fila por alumno.
// Aquí solo se conserva la fila del usuario: ningún otro nombre sale de esta función ni se guarda.
const HOJAS_PRACTICAS = [
  { pagina: 3, asignatura: 'Lengua y Literatura' },
  { pagina: 4, asignatura: 'Matemáticas' }
];
const PREFIJO_HOJA_PRACTICAS = 'practicas';        // «Prácticas LYL», «Prácticas Matemáticas»
const COLUMNA_ALUMNO_PRACTICAS = 2;                // Tercera columna: «Alumnos»
const PRIMERA_COLUMNA_PRACTICAS = 3;               // Las anteriores son número y puntos
const PATRON_CABECERA_PRACTICA = /^(.*?)\s*-\s*(\d{1,2}\/\d{1,2}\/\d{4})\s*$/;   // «Práctica 01_01_01 - 07/10/2026»
const PATRON_CODIGO_PRACTICA = /\d{2}_\d{2}_\d{2}/;
const TEXTO_CABECERA_REVISOR = 'revisado por';
const TEXTO_PRACTICA_HECHA = 'la he terminado';
const DIAS_FECHA_LEJANA = 400;                     // Columnas de relleno con fechas de 2033 o 2034 no son prácticas
const MOTIVO_SIN_NOMBRE_ALUMNO = 'Falta tu nombre en el Excel: escríbelo en Ajustes › Fuentes y copias.';

// Recibe un texto y lo devuelve sin tildes, en minúsculas, sin signos y con las palabras ordenadas:
// «López Alguacil, Javier » y «Javier López Alguacil» dan la misma clave. Solo sirve para comparar nombres.
function claveDeNombrePersona(nombre) {
  return String(nombre ?? '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase()
    .replace(/[^a-z0-9 ]/g, ' ').split(/\s+/).filter(Boolean).sort().join(' ');
}

// Recibe el texto que devuelve read_resource para una hoja de prácticas, el nombre del usuario, la asignatura de la hoja
// y hoy; devuelve { ok, motivo?, practicas: [{ asignatura, codigo, titulo, fecha, texto, hecha, corregida }] } con SOLO la fila del usuario.
// «hecha» es que la celda dice «La he terminado»; «corregida», que la celda de «Revisado por» tiene algo (no se guarda quién).
function extraerPracticasDeHoja(texto, nombreAlumno, asignatura, hoy) {
  const { hoja, filas } = extraerHojaDelTexto(texto);
  const sinTildes = (valor) => String(valor ?? '').normalize('NFD').replace(/[̀-ͯ]/g, '').trim().toLowerCase();
  if (!hoja || !sinTildes(hoja).startsWith(PREFIJO_HOJA_PRACTICAS)) {
    return { ok: false, motivo: 'La hoja que ha llegado no es de prácticas. ¿Ha cambiado el orden de las hojas del Excel?', practicas: [] };
  }
  const cabecera = filas[0] || [];
  const miClave = claveDeNombrePersona(nombreAlumno);
  const fila = miClave && filas.slice(1).find((candidata) => claveDeNombrePersona(candidata[COLUMNA_ALUMNO_PRACTICAS]) === miClave);
  if (!fila) return { ok: false, motivo: `No encuentro tu nombre en la hoja de ${asignatura}. Revisa «Tu nombre en el Excel» en Ajustes.`, practicas: [] };
  const limite = sumarDias(hoy, DIAS_FECHA_LEJANA);
  const practicas = [];
  for (let columna = PRIMERA_COLUMNA_PRACTICAS; columna < cabecera.length; columna++) {
    const partes = String(cabecera[columna] ?? '').trim().match(PATRON_CABECERA_PRACTICA);
    if (!partes) continue;
    const fecha = leerFechaExcel(partes[2]);
    if (!fecha || fecha > limite) continue;
    const hayRevisor = sinTildes(cabecera[columna + 1]) === TEXTO_CABECERA_REVISOR;
    const textoCelda = String(fila[columna] ?? '').trim();
    const titulo = partes[1].trim();
    practicas.push({
      asignatura, codigo: (titulo.match(PATRON_CODIGO_PRACTICA) || [null])[0], titulo, fecha, texto: textoCelda,
      hecha: sinTildes(textoCelda) === TEXTO_PRACTICA_HECHA,
      corregida: hayRevisor && String(fila[columna + 1] ?? '').trim() !== ''
    });
  }
  return { ok: true, practicas };
}

/* ----- Carpetas del aula (Etapa 6d): qué archivos hay y cuándo cambiaron, solo lectura ----- */

// La carpeta del aula (compartida, en el OneDrive de otra persona) se busca por su nombre con sharepoint_search y
// folderName, que mira también dentro de las subcarpetas. Nunca se abre ni se descarga ningún archivo. La respuesta
// trae datos personales (webUrl lleva un nombre de usuario; content y summary, texto de los archivos): de cada
// archivo solo se conservan id, nombre, ruta RELATIVA a la carpeta del aula y fecha de modificación.
// El nombre de la carpeta vive en ajustes.carpetaAula, nunca en el código.
const CONSULTA_TODOS_LOS_ARCHIVOS = '*';
const ARCHIVOS_POR_PAGINA_CARPETAS = 50;      // El máximo que admite la búsqueda
// Las páginas pueden traer MENOS archivos que el limit (incluso ninguno, con más detrás): por eso el máximo de páginas
// es holgado y se avanza siempre con el nextOffset de la respuesta (ver REGISTRO_INCIDENCIAS.md · I-11)
const PAGINAS_MAXIMAS_CARPETAS = 60;
// totalResultCount cambia mientras se pagina (el 10 nov: 321, 307, 292, 277, 294, 279, 295 y 288): no decide si la
// lectura vale. Si el último es MAYOR que los archivos distintos que llegaron, puede faltar alguno: se avisa (lo que
// falta solo se da por eliminado si falta otro día y no está en su carpeta, I-19 e I-22). Si es menor, no se avisa.
const QUE_SE_LEE_CARPETAS = 'las carpetas del aula';
// afterDateTime con hora y milisegundos («2026-10-27T18:53:59.022Z») hace que la búsqueda devuelva un conjunto reducido
// y distinto cada vez (10 nov: 19 y 26 resultados en vez de 27, sin dos .txt de la raíz); a medianoche UTC es estable.
const HORA_MEDIANOCHE_AFTER_DATE_TIME = 'T00:00:00Z';
const MOTIVO_SIN_CARPETA_AULA = 'Escribe el nombre de la carpeta del aula en Ajustes.';
const MOTIVO_CARPETAS_INCOMPLETAS = 'La lista de archivos de las carpetas no ha llegado entera; no se ha cambiado nada.';

// Recibe un momento ISO; devuelve el afterDateTime que se manda a la búsqueda: el MISMO día a medianoche UTC
// («2026-10-27T00:00:00Z»), es decir, un poco antes o igual. Leer de más no cambia nada (lo que ya está en la foto
// igual no es novedad); leer de menos pierde archivos (REGISTRO_INCIDENCIAS.md · I-19, 11 nov).
function afterDateTimeAMedianoche(momento) {
  return new Date(momento).toISOString().slice(0, 10) + HORA_MEDIANOCHE_AFTER_DATE_TIME;
}

// Recibe el webUrl de un archivo y el nombre de la carpeta del aula; devuelve { segmentos, posicion }: los trozos de la
// dirección (sin lo de después de «?») y dónde está la carpeta del aula (-1 si no pasa por ella).
function situarCarpetaEnDireccion(webUrl, carpetaAula) {
  const buscada = normalizarNombre(carpetaAula);
  if (!buscada || typeof webUrl !== 'string') return { segmentos: [], posicion: -1 };
  const segmentos = webUrl.split(/[?#]/)[0].split('/').map((segmento) => {
    try { return decodeURIComponent(segmento); } catch { return segmento; }
  });
  return { segmentos, posicion: segmentos.findIndex((segmento) => normalizarNombre(segmento) === buscada) };
}

// Recibe el webUrl de un archivo y el nombre de la carpeta del aula; devuelve la ruta relativa a esa carpeta
// («Asignatura/Unidad 1/fichero.pdf») o null si la dirección no pasa por ella. Lo de antes de la carpeta (el servidor
// y el usuario) y lo de después de «?» se tiran: no se guarda nunca.
function rutaRelativaDeCarpeta(webUrl, carpetaAula) {
  const { segmentos, posicion } = situarCarpetaEnDireccion(webUrl, carpetaAula);
  if (posicion < 0) return null;
  const resto = segmentos.slice(posicion + 1).filter(Boolean);
  return resto.length > 0 ? resto.join('/') : null;
}

// Recibe un archivo de la búsqueda ({ uri, webUrl }) y el nombre de la carpeta del aula; devuelve dónde está la carpeta
// del aula, { unidad, raiz }, o null. «unidad» es el driveId (lo de entre «file:///» y el id del archivo) y «raiz», el
// nombre EXACTO de la carpeta tal como sale en la dirección (el de Ajustes se compara sin tildes ni mayúsculas, y para
// listar hace falta el de verdad). Solo vive en memoria durante la revisión: no se guarda (I-22).
function ubicacionDeCarpetaAula(archivo, carpetaAula) {
  const { segmentos, posicion } = situarCarpetaEnDireccion(archivo.webUrl, carpetaAula);
  if (posicion < 0 || typeof archivo.uri !== 'string' || !archivo.uri.startsWith(PREFIJO_URI_FICHERO)) return null;
  const partes = archivo.uri.slice(PREFIJO_URI_FICHERO.length).split('/');
  return partes.length >= 2 && partes[0] ? { unidad: partes[0], raiz: segmentos[posicion] } : null;
}

// Recibe el webUrl de un archivo; devuelve si es una dirección sin carpeta (la de un visor de Office, «…/_layouts/…
// Doc.aspx?…», o ninguna): de esas no se sabe dónde está el archivo y se cuentan como «no se han podido situar».
function esDireccionSinCarpeta(webUrl) {
  return typeof webUrl !== 'string' || /\/_layouts\//i.test(webUrl.split(/[?#]/)[0]);
}

// Recibe el texto de una página de sharepoint_search y el nombre de la carpeta del aula; devuelve
// { idsEntradas, idsSinCarpeta, archivos: [{ id, nombre, ruta, modificado }], ubicacion, masResultados, siguiente, total }
// («ubicacion»: ver ubicacionDeCarpetaAula; la del primer archivo que es de la carpeta del aula, o null).
// «idsEntradas» son los ids de todos los archivos que trae la página (también los que se ignoran: de ellos no se guarda
// nada más), para contarlos una sola vez aunque el índice repita alguno entre páginas. Se ignoran dos clases:
// - Sin carpeta en la dirección (Doc.aspx): van también en «idsSinCarpeta», para el aviso «no se han podido situar».
// - De OTRA carpeta: folderName busca por «contiene el texto» (con «Clase 2030» trae también «Compartida Clase 2030»), y
//   la ruta exige un segmento exactamente igual. Se descartan aquí, antes de guardar nada, y no se cuentan en ningún
//   aviso: pueden ser archivos de otras personas (I-19).
function interpretarPaginaDeCarpetas(texto, carpetaAula) {
  const valores = extraerValoresJSON(texto).flatMap((valor) => (Array.isArray(valor) ? valor : [valor])).filter(Boolean);
  const deArchivo = valores.filter((valor) => typeof valor.id === 'string' && typeof valor.name === 'string');
  const resumen = valores.find((valor) => 'totalResultCount' in valor || 'moreResults' in valor) || {};
  const archivos = deArchivo.map((archivo) => ({
    id: archivo.id,
    nombre: archivo.name,
    ruta: rutaRelativaDeCarpeta(archivo.webUrl, carpetaAula),
    modificado: typeof archivo.lastModifiedDateTime === 'string' ? archivo.lastModifiedDateTime : null
  })).filter((archivo) => archivo.ruta);
  return {
    idsEntradas: deArchivo.map((archivo) => archivo.id),
    idsSinCarpeta: deArchivo.filter((archivo) => esDireccionSinCarpeta(archivo.webUrl)).map((archivo) => archivo.id),
    archivos, masResultados: resumen.moreResults === true,
    ubicacion: deArchivo.map((archivo) => ubicacionDeCarpetaAula(archivo, carpetaAula)).find(Boolean) || null,
    siguiente: Number.isInteger(resumen.nextOffset) ? resumen.nextOffset : null,
    total: Number.isInteger(resumen.totalResultCount) ? resumen.totalResultCount : null
  };
}

// Recibe los archivos de todas las páginas; devuelve cada id una sola vez (si el índice lo repite, cuenta el último).
function quitarArchivosRepetidos(archivos) {
  return [...new Map(archivos.map((archivo) => [archivo.id, archivo])).values()];
}

// Recibe cuántos archivos distintos llegaron y el último totalResultCount (o null); devuelve si pueden faltar archivos
// (la búsqueda dijo que había más de los que llegaron).
function faltanArchivosDeCarpetas(entradas, total) {
  return total !== null && total > entradas;
}

// Recibe cuántos archivos distintos llegaron y el último totalResultCount (o null); devuelve el aviso si pueden faltar
// archivos (o null). La lectura vale igual: el total cambia mientras se pagina.
function avisoDelTotalDeCarpetas(entradas, total) {
  if (!faltanArchivosDeCarpetas(entradas, total)) return null;
  return `Llegaron ${entradas} archivos y la búsqueda decía ${total}; puede faltar alguno (solo se da por eliminado lo que falta otro día y no está en su carpeta).`;
}

/* ----- Listado de una carpeta del aula (I-22): solo lectura, sin el índice de búsqueda ----- */

// La búsqueda de Microsoft deja fuera archivos al azar (también buscando por su nombre), así que no sirve para decidir
// que algo se ha borrado. read_resource sobre una CARPETA devuelve su listado completo sin pasar por el índice: por cada
// elemento, «nombre (file|folder, N bytes) file:///{unidad}/{id}». No trae fechas y nunca abre ningún archivo.
// Llega en páginas de 200 elementos: si hay más, una línea final «Note: …» pide volver a llamar con startPage.
// A veces llega como un solo texto seguido (el id va pegado al nombre del siguiente elemento) y a veces un bloque por
// elemento: por eso no se trocea el texto, sino que se mira si contiene «file:///<una unidad>/<id buscado>» (los ids de
// OneDrive tienen longitud fija, así que uno nunca es el principio de otro). La unidad no se compara: si el listado la
// escribiera de otra forma que la búsqueda, no se encontraría nada y se daría por eliminado lo que sigue ahí.
// Un listado sin ningún elemento reconocible no vale (no decide nada): podría ser una respuesta con otra forma. Un
// elemento es «(file, …)» o «(folder, …)» seguido de su dirección: así no cuenta la uri pedida si la respuesta la repite.
const PAGINAS_MAXIMAS_LISTADO_CARPETA = 20;            // 20 × 200 = 4000 elementos en una sola carpeta: de sobra
const PATRON_NOTA_MAS_PAGINAS = /Note:[^\n]*startPage/i;
const PATRON_NUMERO_DE_PAGINA = /startPage\D{0,20}(\d+)/i;
const CODIGO_NO_ENCONTRADO = 'NOT_FOUND';              // El único error que significa «esa carpeta ya no existe»
const MOTIVO_LISTADO_INCOMPLETO = 'El listado de la carpeta no ha llegado entero.';
const MOTIVO_SIN_UBICACION = 'No se sabe dónde está la carpeta del aula.';
const MOTIVO_LISTADO_ILEGIBLE = 'El listado de la carpeta no trae ningún elemento reconocible.';
const PATRON_ELEMENTO_DE_LISTADO = /\((?:file|folder)\b[^)]*\)\s*file:\/\/\//gi;   // «(file, N bytes) file:///…»

// Recibe { unidad, raiz } y la carpeta relativa a la del aula ('' = la propia carpeta del aula); devuelve la uri que
// se le pide a read_resource: «file:///{unidad}/{carpeta del aula}/{resto}». Cada trozo de la ruta va codificado
// (encodeURIComponent: «Línea 2» → «L%C3%ADnea%202»); la unidad y las barras entre trozos, tal cual. El conector acepta
// las dos formas, pero el puente del Artifact podría no aceptar espacios ni tildes en una uri (I-22, 14 nov).
function uriDeCarpetaDelAula(ubicacion, carpeta) {
  const trozos = [ubicacion.raiz, ...String(carpeta || '').split('/')].filter(Boolean).map(encodeURIComponent);
  return `${PREFIJO_URI_FICHERO}${ubicacion.unidad}/${trozos.join('/')}`;
}

// Recibe un texto; lo devuelve con los caracteres especiales de las expresiones regulares escapados, para buscarlo tal
// cual dentro de una RegExp (un id con «.» o «+» no debe valer como comodín).
function escaparParaRegExp(texto) {
  return String(texto).replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

// Recibe el texto de una página del listado y los ids buscados; devuelve los que están en esa página, con cualquier
// unidad delante («file:///<unidad>/<id>»).
function idsEnListadoDeCarpeta(texto, ids) {
  const completo = String(texto);
  return ids.filter((id) => new RegExp(`file:///[^/\\s]+/${escaparParaRegExp(id)}`).test(completo));
}

// Recibe el texto de una página del listado; devuelve cuántos elementos (archivos o carpetas) trae.
function contarElementosDeListado(texto) {
  return (String(texto).match(PATRON_ELEMENTO_DE_LISTADO) || []).length;
}

// Recibe el texto de una página del listado y el número de la página pedida; devuelve el startPage de la siguiente, o
// null si es la última (no hay «Note:» que pida seguir). Si la nota no dice el número, la siguiente es la de después.
function siguientePaginaDeListado(texto, paginaActual) {
  const completo = String(texto);
  if (!PATRON_NOTA_MAS_PAGINAS.test(completo)) return null;
  const numero = Number((completo.match(PATRON_NUMERO_DE_PAGINA) || [])[1]);
  return Number.isInteger(numero) && numero > paginaActual ? numero : paginaActual + 1;
}

// Recibe un error del conector (o el texto de un resultado marcado como error); devuelve si dice que la carpeta no
// existe. Solo NOT_FOUND: cualquier otro error es un fallo y no decide nada.
function esCarpetaNoEncontrada(error) {
  if (!error) return false;
  if (typeof error === 'string') return error.includes(CODIGO_NO_ENCONTRADO);
  return error.code === CODIGO_NO_ENCONTRADO || String(error.message || '').includes(CODIGO_NO_ENCONTRADO);
}

/* ----- Canvas desde Google Calendar (Etapa 6c): solo lectura ----- */

// El calendario de Canvas se suscribe en Google Calendar (por su enlace .ics) y de ahí lo lee el conector.
// Solo se usan dos herramientas de lectura. Del evento solo se miran el título, la fecha de inicio y el estado:
// la descripción puede traer datos de otras personas y no se lee nunca. El id del calendario no va en el código.
const SERVIDOR_CALENDARIO = 'Google Calendar';           // Nombre del conector tal como sale en claude.ai
const HERRAMIENTA_LISTAR_CALENDARIOS = 'list_calendars';
const HERRAMIENTA_LISTAR_EVENTOS = 'list_events';
const PALABRA_CALENDARIO_CANVAS = 'canvas';
const HORA_FIN_DE_MADRUGADA = 8;   // Una entrega antes de las 8:00 locales es la del final del día anterior (nadie entrega a las 2 de la madrugada)
const DIAS_ATRAS_CANVAS = 200;
const DIAS_ADELANTE_CANVAS = 200;
const EVENTOS_POR_PAGINA_CANVAS = 50;
const PAGINAS_MAXIMAS_CANVAS = 20;
const MOTIVO_SIN_CALENDARIO_CANVAS = 'No encuentro en Google Calendar el calendario de Canvas (su nombre tiene que llevar «Canvas»). Escribe su nombre en Ajustes › Fuentes y copias.';
const MOTIVO_VARIOS_CALENDARIOS_CANVAS = 'Hay varios calendarios de Canvas en Google Calendar. Escribe cuál usar en Ajustes › Fuentes y copias.';
const MOTIVO_CALENDARIO_ELEGIDO_NO_EXISTE = 'No encuentro en Google Calendar el calendario que has puesto en Ajustes › Fuentes y copias.';
const MOTIVO_DEMASIADOS_EVENTOS_CANVAS = 'El calendario de Canvas tiene demasiados eventos para leerlo entero; no se ha cambiado nada.';
// El calendario «Panel de tareas» lo escribe el propio panel: leerlo como Canvas devolvería sus eventos como tareas nuevas
const MOTIVO_CANVAS_ES_EL_PANEL = 'El calendario de Canvas elegido en Ajustes es «Panel de tareas», el que escribe el panel: no se lee. Deja vacío «Calendario de Canvas» en Ajustes › Fuentes y copias o pon el nombre de tu calendario de Canvas.';
// Marca que el panel pone en la descripción de sus eventos (ver 40-calendario.js). Un evento con ella nunca es de Canvas
const PREFIJO_MARCA_DEL_PANEL = 'panel-tareas:';
const MOTIVOS_ERROR_GOOGLE = {
  needs_reauth: 'Hay que volver a conectar Google Calendar en claude.ai (Ajustes › Conectores).',
  server_not_connected: 'Falta el conector de Google Calendar en claude.ai (Ajustes › Conectores).',
  selection_required: 'Tienes dos conectores de Google Calendar: elige uno cuando claude.ai te lo pida.',
  not_in_manifest: 'No has permitido que esta página use Google Calendar.',
  consent_required: 'No has permitido que esta página use Google Calendar.',
  not_granted: 'No has permitido que esta página use Google Calendar.',
  blocked_by_policy: 'Tu organización no permite usar Google Calendar desde esta página.',
  approval_required: 'Tu organización pide aprobar cada lectura de Google Calendar, y eso aún no funciona en páginas.'
};

// Recibe el resultado de una llamada al conector y devuelve su contenido como objeto ({} si no se entiende).
function objetoDeResultadoConector(resultado) {
  if (!resultado) return {};
  if (resultado.payload && typeof resultado.payload === 'object') return resultado.payload;
  try {
    const objeto = JSON.parse(textoDeResultadoConector(resultado));
    return objeto && typeof objeto === 'object' ? objeto : {};
  } catch (error) {
    return {};
  }
}

// Recibe un error del conector de Google Calendar y devuelve la frase que se le enseña al usuario (según su código).
function describirErrorDeGoogle(error) {
  const codigo = error && error.code;
  if (MOTIVOS_ERROR_GOOGLE[codigo]) return MOTIVOS_ERROR_GOOGLE[codigo];
  if (ERRORES_PASAJEROS.includes(codigo)) return 'Google Calendar no responde ahora mismo. Vuelve a probar en un momento.';
  return 'No se ha podido leer Canvas con Google Calendar.';
}

// Recibe la lista de calendarios de Google y el nombre o id que haya puesto el usuario (o ''); devuelve { id } con el
// calendario de Canvas o { id: null, motivo }. Sin nada puesto, vale el único cuyo nombre lleva «Canvas».
// Nunca devuelve el calendario «Panel de tareas» (aunque se elija en Ajustes): lo escribe el panel.
function elegirCalendarioDeCanvas(calendarios, preferido = '') {
  const lista = Array.isArray(calendarios) ? calendarios.filter((calendario) => calendario && calendario.id) : [];
  const esElDelPanel = (calendario) => normalizarNombre(calendario.summary || '') === normalizarNombre(NOMBRE_CALENDARIO_PANEL);
  const buscado = normalizarNombre(preferido);
  if (buscado) {
    const elegido = lista.find((c) => normalizarNombre(c.id) === buscado || normalizarNombre(c.summary || '') === buscado);
    if (elegido && esElDelPanel(elegido)) return { id: null, motivo: MOTIVO_CANVAS_ES_EL_PANEL };
    return elegido ? { id: elegido.id } : { id: null, motivo: MOTIVO_CALENDARIO_ELEGIDO_NO_EXISTE };
  }
  const candidatos = lista.filter((c) => !esElDelPanel(c) && normalizarNombre(c.summary || '').includes(PALABRA_CALENDARIO_CANVAS));
  if (candidatos.length === 1) return { id: candidatos[0].id };
  return { id: null, motivo: candidatos.length === 0 ? MOTIVO_SIN_CALENDARIO_CANVAS : MOTIVO_VARIOS_CALENDARIOS_CANVAS };
}

// Recibe el inicio de un evento de Google ({ date } o { dateTime }) y devuelve su fecha límite «AAAA-MM-DD» (o null).
// Un evento de día completo ya trae la fecha. Uno con hora viene en UTC y se pasa a hora local; si cae de madrugada
// (antes de las 8:00) la entrega real es a última hora del día anterior, así que su fecha es la del día anterior.
function fechaDeEventoGoogle(inicio) {
  return fechasDeEventoGoogle(inicio).fecha;
}

// Igual que fechaDeEventoGoogle, pero devuelve { fecha, fechaSinCorregir? }: fechaSinCorregir (el día de la hora local,
// sin la regla de la madrugada) solo sale si la regla movió la fecha. Sirve para unir una entrega de Canvas con su fila
// del Excel, que a veces tiene ese otro día (ver 43-union-canvas.js); para mostrar manda la fecha corregida.
function fechasDeEventoGoogle(inicio) {
  if (!inicio) return { fecha: null };
  if (inicio.date) return { fecha: /^\d{4}-\d{2}-\d{2}$/.test(inicio.date) ? inicio.date : null };
  const momento = new Date(inicio.dateTime);
  if (Number.isNaN(momento.getTime())) return { fecha: null };
  const fecha = fechaAISO(momento);
  return momento.getHours() < HORA_FIN_DE_MADRUGADA ? { fecha: sumarDias(fecha, -1), fechaSinCorregir: fecha } : { fecha };
}

// Recibe un evento de Google; devuelve true si lleva la marca del panel en la descripción (lo escribió el panel).
// De la descripción solo se mira si está la marca: no se guarda ni se usa nada más de ella.
function esEventoDelPanel(evento) {
  return typeof evento.description === 'string' && evento.description.includes(PREFIJO_MARCA_DEL_PANEL);
}

// Recibe los eventos de Google y devuelve los elementos de Canvas [{ idFuente, curso, titulo, fecha }].
// Canvas pone el curso entre corchetes al final del título: «Práctica 3 [1-GRUPO10AB26 - 02 Música]».
// Los eventos con la marca del panel se ignoran, vengan del calendario que vengan: lo que escribe el panel nunca
// vuelve como tarea.
function elementosDeCanvasDeEventos(eventos) {
  return (Array.isArray(eventos) ? eventos : [])
    .filter((evento) => evento && evento.status !== 'cancelled' && typeof evento.summary === 'string' && evento.summary.trim())
    .filter((evento) => !esEventoDelPanel(evento))
    .map((evento) => {
      const resumen = evento.summary.trim();
      const curso = resumen.match(PATRON_CURSO_FINAL);
      const { fecha, fechaSinCorregir } = fechasDeEventoGoogle(evento.start);
      return {
        idFuente: evento.id || null,
        curso: curso ? curso[1].trim() : '',
        titulo: curso ? resumen.slice(0, curso.index).trim() : resumen,
        fecha,
        ...(fechaSinCorregir ? { fechaSinCorregir } : {})
      };
    });
}

// Recibe hoy («AAAA-MM-DD»); devuelve el intervalo que se lee, en la hora local sin zona, como pide el conector.
function intervaloDeLecturaDeCanvas(hoy) {
  return { desde: `${sumarDias(hoy, -DIAS_ATRAS_CANVAS)}T00:00:00`, hasta: `${sumarDias(hoy, DIAS_ADELANTE_CANVAS)}T00:00:00` };
}

/* ----- Calendario «Panel de tareas» (Etapa 6d, parte 2): la única puerta de escritura -----
   El panel solo escribe en el calendario «Panel de tareas» (DECISIONES.md). Las tres herramientas de escritura se
   llaman únicamente desde escribirEnCalendario (dentro de crearEscritorDelCalendario), que rechaza, sin llamar al
   conector, cualquier llamada:
   - sin calendarId, o con otro distinto del encontrado por nombre en ESTA sincronización (sin calendarId, el
     conector escribiría en el calendario principal);
   - de actualizar o borrar con un id de evento que no acaba de salir de list_events de ese calendario con la marca
     (nunca un id guardado de otra sesión ni de otro calendario). */
const HERRAMIENTA_CREAR_EVENTO = 'create_event';
const HERRAMIENTA_ACTUALIZAR_EVENTO = 'update_event';
const HERRAMIENTA_BORRAR_EVENTO = 'delete_event';
const HERRAMIENTAS_ESCRITURA_CALENDARIO = [HERRAMIENTA_CREAR_EVENTO, HERRAMIENTA_ACTUALIZAR_EVENTO, HERRAMIENTA_BORRAR_EVENTO];
const EVENTOS_POR_PAGINA_PANEL = 250;            // El máximo del conector: menos llamadas
const PAGINAS_MAXIMAS_PANEL = 20;                 // 5.000 eventos: mucho más de lo que puede haber
const CODIGO_ESCRITURA_RECHAZADA = 'escritura_rechazada';
const CODIGO_DEMASIADOS_EVENTOS_PANEL = 'demasiados_eventos';
const CODIGOS_SIN_PERMISO = ['not_in_manifest', 'consent_required', 'not_granted'];
const MOTIVO_ESCRITURA_RECHAZADA = 'Se ha bloqueado una escritura fuera del calendario Panel de tareas; no se ha escrito nada más.';
const MOTIVO_SIN_PERMISO_ESCRITURA = 'Falta el permiso para escribir en Google Calendar: vuelve a publicar la página y acepta el permiso nuevo.';
const MOTIVO_DEMASIADOS_EVENTOS_PANEL = 'El calendario Panel de tareas tiene demasiados eventos para leerlo entero; no se ha cambiado nada.';
const MOTIVO_FALLO_CALENDARIO_PANEL = 'No se ha podido actualizar el calendario Panel de tareas.';
const DIAS_ALREDEDOR_BORRAR_EVENTO = 1;          // M-08: se lee del día anterior al siguiente (por la zona horaria)
const CODIGO_EVENTO_NO_EXISTE = 'not_found';     // Borrar un evento que ya no está: otro dispositivo se adelantó
const OPCIONES_EVENTO_DEL_PANEL = {
  allDay: true,
  useDefaultReminders: false,          // Sin recordatorios (decidido el 6 nov)
  notificationLevel: 'NONE',           // Sin correos
  availability: 'AVAILABILITY_FREE'    // No ocupa tu tiempo
};

// Recibe la herramienta, su entrada, el id del calendario encontrado y el conjunto de ids de eventos nuestros que
// acaban de salir de list_events; devuelve por qué no se puede hacer esa escritura, o null si se puede.
function motivoParaRechazarEscritura(herramienta, entrada, calendarioId, idsPermitidos) {
  if (!HERRAMIENTAS_ESCRITURA_CALENDARIO.includes(herramienta)) return `«${herramienta}» no es una escritura de calendario permitida`;
  if (typeof calendarioId !== 'string' || !calendarioId) return 'no hay calendario «Panel de tareas» encontrado en esta sincronización';
  if (!entrada || typeof entrada.calendarId !== 'string' || !entrada.calendarId) return 'la llamada no lleva calendarId';
  if (entrada.calendarId !== calendarioId) return 'el calendarId no es el de «Panel de tareas»';
  if (herramienta !== HERRAMIENTA_CREAR_EVENTO && !idsPermitidos.has(entrada.eventId)) {
    return 'el evento no ha salido de la lectura de «Panel de tareas» con la marca';
  }
  return null;
}

// Recibe el espacio de nombres «mcp», el id del calendario encontrado por nombre y los ids de nuestros eventos recién
// leídos; devuelve escribirEnCalendario(herramienta, entrada), la única función que escribe en Google Calendar.
// Si la llamada no cumple las reglas, lanza un error (code «escritura_rechazada») sin llamar al conector.
function crearEscritorDelCalendario(mcp, calendarioId, idsListados) {
  const idsPermitidos = new Set(idsListados);   // Set: conjunto para buscar rápido
  return async function escribirEnCalendario(herramienta, entrada) {
    const motivo = motivoParaRechazarEscritura(herramienta, entrada, calendarioId, idsPermitidos);
    if (motivo) {
      console.error(`Escritura en el calendario rechazada: ${motivo}.`);
      const error = new Error(motivo);
      error.code = CODIGO_ESCRITURA_RECHAZADA;
      throw error;
    }
    return mcp.callTool(SERVIDOR_CALENDARIO, herramienta, entrada);
  };
}

// Recibe la función de escritura, el id del calendario y una operación de planificarCalendario; la hace.
// Crear NO se reintenta nunca: si la respuesta se pierde, el evento puede existir ya, y repetir lo duplicaría (la
// siguiente sincronización lo encuentra por su marca). Actualizar y borrar dan lo mismo dos veces: un reintento.
async function hacerOperacionDelCalendario(escribirEnCalendario, calendarId, operacion) {
  if (operacion.accion === ACCION_CREAR) {
    return escribirEnCalendario(HERRAMIENTA_CREAR_EVENTO, { calendarId, summary: operacion.titulo,
      description: operacion.descripcion, ...horasDeDiaCompleto(operacion.fecha), ...OPCIONES_EVENTO_DEL_PANEL });
  }
  if (operacion.accion === ACCION_ACTUALIZAR) {
    // Con allDay hay que mandar también las dos horas (lo pide el conector)
    return leerConUnReintento(() => escribirEnCalendario(HERRAMIENTA_ACTUALIZAR_EVENTO, { calendarId, eventId: operacion.eventoId,
      summary: operacion.titulo, ...horasDeDiaCompleto(operacion.fecha), allDay: true, notificationLevel: 'NONE' }));
  }
  return leerConUnReintento(() => escribirEnCalendario(HERRAMIENTA_BORRAR_EVENTO, { calendarId, eventId: operacion.eventoId, notificationLevel: 'NONE' }));
}

// Recibe un error y si pasó al escribir; devuelve la frase para el usuario.
function describirErrorDelCalendarioPanel(error, alEscribir) {
  const codigo = error && error.code;
  if (codigo === CODIGO_ESCRITURA_RECHAZADA) return MOTIVO_ESCRITURA_RECHAZADA;
  if (codigo === CODIGO_DEMASIADOS_EVENTOS_PANEL) return MOTIVO_DEMASIADOS_EVENTOS_PANEL;
  // Leer ya estaba permitido desde la 6c: sin permiso al escribir es que falta republicar con las escrituras
  if (alEscribir && CODIGOS_SIN_PERMISO.includes(codigo)) return MOTIVO_SIN_PERMISO_ESCRITURA;
  if (MOTIVOS_ERROR_GOOGLE[codigo]) return MOTIVOS_ERROR_GOOGLE[codigo];
  if (ERRORES_PASAJEROS.includes(codigo)) return 'Google Calendar no responde ahora mismo. Vuelve a probar en un momento.';
  return MOTIVO_FALLO_CALENDARIO_PANEL;
}

/* ----- Adaptador ----- */

// Recibe la herramienta del conector (callTool) y una operación de solo lectura; la repite UNA vez si el fallo es pasajero.
async function leerConUnReintento(operacion) {
  try {
    return await operacion();
  } catch (error) {
    if (!(error && error.retryable)) throw error;
    await esperar(Math.min(error.retryAfterMs || ESPERA_REINTENTO_FUENTE_MS, 10000) * (0.75 + Math.random() / 2));
    return operacion();
  }
}

// Recibe el espacio de nombres «mcp» de claude.ai; devuelve un adaptador de Fuentes para el Excel.
// Canvas se lee de Google Calendar (6c) y lo pendiente se escribe en el calendario «Panel de tareas» (6d).
function crearFuentesClaude(mcp) {
  let direccionGuardada = null;   // { nombre, direccion }: la dirección se recuerda; la fecha de guardado, no

  async function leerNombreDelExcel() {
    return String((await leerAjustes()).nombreExcel || '').trim();
  }

  // Recibe el nombre del fichero (o su dirección «file:///…»); devuelve { direccion, guardadoEl }: la dirección
  // (o null si no está) y cuándo se guardó en OneDrive (ISO, o null si no se sabe). Busca en cada sincronización:
  // la fecha cambia cada vez que se guarda el Excel. Si se ha pegado la dirección, no hay nombre que buscar y no
  // se sabe cuándo se guardó. La dirección ya conocida sirve para elegir el fichero por su id.
  async function buscarFichero(nombre) {
    if (nombre.startsWith(PREFIJO_URI_FICHERO)) return { direccion: nombre, guardadoEl: null };
    const recordada = direccionGuardada && direccionGuardada.nombre === nombre ? direccionGuardada.direccion : null;
    const texto = textoDeResultadoConector(await leerConUnReintento(() =>
      mcp.callTool(SERVIDOR_EXCEL, HERRAMIENTA_BUSCAR_FICHERO, { query: nombre, fileType: 'xlsx', limit: 5 })));
    const elegido = elegirFichero(interpretarBusquedaDeFicheros(texto), { id: idDeDireccion(recordada), nombre });
    // Si la respuesta no trae los ficheros como JSON, se busca la dirección en el texto (como antes)
    const direccion = elegido ? elegido.direccion : elegirDireccionDeFichero(texto, nombre);
    if (direccion) direccionGuardada = { nombre, direccion };
    return { direccion, guardadoEl: elegido ? elegido.guardadoEl : null };
  }

  // Recibe el nombre del fichero; devuelve su dirección, la recordada si ya se buscó (las prácticas se leen justo
  // después de la Agenda, en la misma sincronización: no hace falta volver a buscar).
  async function direccionParaLeer(nombre) {
    if (nombre.startsWith(PREFIJO_URI_FICHERO)) return nombre;
    if (direccionGuardada && direccionGuardada.nombre === nombre) return direccionGuardada.direccion;
    return (await buscarFichero(nombre)).direccion;
  }

  async function leerAgendaDelExcel() {
    const nombre = await leerNombreDelExcel();
    if (!nombre) return { ok: false, motivo: MOTIVO_SIN_NOMBRE_EXCEL, filas: [] };
    let guardadoEl = null;
    try {
      const fichero = await buscarFichero(nombre);
      guardadoEl = fichero.guardadoEl;
      if (!fichero.direccion) return { ok: false, motivo: MOTIVO_FICHERO_NO_ENCONTRADO, filas: [], guardadoEl };
      // Solo se pide la hoja Agenda (startPage = endPage): las demás hojas no se leen nunca
      const resultado = await leerConUnReintento(() => mcp.callTool(SERVIDOR_EXCEL, HERRAMIENTA_LEER_FICHERO,
        { uri: fichero.direccion, startPage: NUMERO_HOJA_AGENDA, endPage: NUMERO_HOJA_AGENDA }));
      const { hoja, filas } = extraerHojaDelTexto(textoDeResultadoConector(resultado));
      if (!hoja || normalizarNombre(hoja) !== NOMBRE_HOJA_AGENDA) return { ok: false, motivo: MOTIVO_HOJA_DISTINTA, filas: [], guardadoEl };
      return { ok: true, filas: interpretarFilasAgenda(filas), guardadoEl };
    } catch (error) {
      direccionGuardada = null;   // Por si el fichero se ha movido o renombrado
      console.error('No se ha podido leer el Excel con el conector.', error);
      return { ok: false, motivo: describirErrorDeConector(error), filas: [], guardadoEl };
    }
  }


  // Lee las hojas de prácticas y devuelve solo la fila del usuario (ver extraerPracticasDeHoja)
  async function leerPracticasDelExcel() {
    const ajustes = await leerAjustes();
    const nombre = String(ajustes.nombreExcel || '').trim();
    const alumno = String(ajustes.nombreAlumnoExcel || '').trim();
    if (!nombre) return { ok: false, motivo: MOTIVO_SIN_NOMBRE_EXCEL, practicas: [] };
    if (!alumno) return { ok: false, motivo: MOTIVO_SIN_NOMBRE_ALUMNO, practicas: [] };
    try {
      const direccion = await direccionParaLeer(nombre);
      if (!direccion) return { ok: false, motivo: MOTIVO_FICHERO_NO_ENCONTRADO, practicas: [] };
      const practicas = [];
      const avisos = [];
      for (const hoja of HOJAS_PRACTICAS) {
        // Solo se piden las hojas de prácticas (una a una); el texto completo no se guarda ni se escribe en la consola
        const resultado = await leerConUnReintento(() => mcp.callTool(SERVIDOR_EXCEL, HERRAMIENTA_LEER_FICHERO,
          { uri: direccion, startPage: hoja.pagina, endPage: hoja.pagina }));
        const leida = extraerPracticasDeHoja(textoDeResultadoConector(resultado), alumno, hoja.asignatura, obtenerHoy());
        if (leida.ok) practicas.push(...leida.practicas);
        else avisos.push(leida.motivo);
      }
      if (practicas.length === 0 && avisos.length > 0) return { ok: false, motivo: avisos.join(' '), practicas: [] };
      return { ok: true, practicas, avisos };
    } catch (error) {
      direccionGuardada = null;
      console.error('No se han podido leer las prácticas con el conector.', error && error.code);
      return { ok: false, motivo: describirErrorDeConector(error), practicas: [] };
    }
  }

  // Lee el calendario de Canvas que hay en Google Calendar. Si no se puede leer entero devuelve ok false: así la
  // sincronización no da por desaparecidas tareas que solo faltan porque la lectura quedó a medias.
  async function leerCanvasDeGoogle() {
    try {
      const ajustes = await leerAjustes();
      const calendarios = objetoDeResultadoConector(await leerConUnReintento(() =>
        mcp.callTool(SERVIDOR_CALENDARIO, HERRAMIENTA_LISTAR_CALENDARIOS, {}))).calendars;
      const elegido = elegirCalendarioDeCanvas(calendarios, String(ajustes.calendarioCanvas || '').trim());
      if (!elegido.id) return { ok: false, motivo: elegido.motivo, elementos: [] };
      const { desde, hasta } = intervaloDeLecturaDeCanvas(obtenerHoy());
      const eventos = [];
      let pagina = null;
      for (let leidas = 0; leidas < PAGINAS_MAXIMAS_CANVAS; leidas++) {
        const entrada = { calendarId: elegido.id, startTime: desde, endTime: hasta, pageSize: EVENTOS_POR_PAGINA_CANVAS, orderBy: 'startTime' };
        if (pagina) entrada.pageToken = pagina;
        const datos = objetoDeResultadoConector(await leerConUnReintento(() =>
          mcp.callTool(SERVIDOR_CALENDARIO, HERRAMIENTA_LISTAR_EVENTOS, entrada)));
        eventos.push(...(Array.isArray(datos.events) ? datos.events : []));
        pagina = datos.nextPageToken || null;
        if (!pagina) return { ok: true, elementos: elementosDeCanvasDeEventos(eventos) };
      }
      return { ok: false, motivo: MOTIVO_DEMASIADOS_EVENTOS_CANVAS, elementos: [] };
    } catch (error) {
      console.error('No se ha podido leer Canvas con el conector.', error && error.code);
      return { ok: false, motivo: describirErrorDeGoogle(error), elementos: [] };
    }
  }

  // Recibe el id del calendario y hoy; devuelve todos sus eventos del intervalo (lista completa o error: con una
  // lista a medias se podría duplicar lo que no se ha visto).
  async function leerEventosDelPanel(calendarId, hoy) {
    const { desde, hasta } = intervaloDeLecturaDelPanel(hoy);
    const eventos = [];
    let pagina = null;
    for (let leidas = 0; leidas < PAGINAS_MAXIMAS_PANEL; leidas++) {
      const entrada = { calendarId, startTime: desde, endTime: hasta, pageSize: EVENTOS_POR_PAGINA_PANEL };
      if (pagina) entrada.pageToken = pagina;
      const datos = objetoDeResultadoConector(await leerConUnReintento(() =>
        mcp.callTool(SERVIDOR_CALENDARIO, HERRAMIENTA_LISTAR_EVENTOS, entrada)));
      // Con el calendario vacío, la respuesta no trae «events» (comprobado en el calendario real)
      eventos.push(...(Array.isArray(datos.events) ? datos.events : []));
      pagina = datos.nextPageToken || null;
      if (!pagina) return eventos;
    }
    const error = new Error(MOTIVO_DEMASIADOS_EVENTOS_PANEL);
    error.code = CODIGO_DEMASIADOS_EVENTOS_PANEL;
    throw error;
  }

  // Recibe { deseados, tareasLeidas, hoy, borradosPermitidos } (ver planificarCalendario); deja el calendario «Panel de tareas» como lo
  // pendiente del panel. Devuelve { ok, motivo?, creados, actualizados, borrados, porEnviar, borradosRetenidos, aviso }.
  // Si una escritura falla, para ahí: lo hecho, hecho está, y la siguiente sincronización sigue sin duplicar.
  async function enviarAlCalendarioDelPanel({ deseados, tareasLeidas, hoy, borradosPermitidos = 0 }) {
    const cuenta = { creados: 0, actualizados: 0, borrados: 0 };
    let pendientes = 0;
    let alEscribir = false;
    try {
      const calendarios = objetoDeResultadoConector(await leerConUnReintento(() =>
        mcp.callTool(SERVIDOR_CALENDARIO, HERRAMIENTA_LISTAR_CALENDARIOS, { pageSize: EVENTOS_POR_PAGINA_PANEL }))).calendars;
      const elegido = elegirCalendarioDelPanel(calendarios);
      if (!elegido.id) return { ok: false, motivo: elegido.motivo, ...cuenta };
      const existentes = (await leerEventosDelPanel(elegido.id, hoy)).map(eventoDelPanel).filter(Boolean);
      const plan = planificarCalendario({ deseados, existentes, tareasLeidas, hoy, borradosPermitidos });
      // Solo los nuestros recién leídos se pueden actualizar o borrar; los ajenos, nunca
      const escribirEnCalendario = crearEscritorDelCalendario(mcp, elegido.id,
        existentes.filter((evento) => evento.clave).map((evento) => evento.eventoId));
      pendientes = plan.operaciones.length + plan.porEnviar;
      alEscribir = true;
      for (const operacion of plan.operaciones) {
        await hacerOperacionDelCalendario(escribirEnCalendario, elegido.id, operacion);
        const campo = { [ACCION_CREAR]: 'creados', [ACCION_ACTUALIZAR]: 'actualizados', [ACCION_BORRAR]: 'borrados' }[operacion.accion];
        cuenta[campo]++;
        pendientes--;
      }
      // Los ids de los eventos con la marca del panel (solo los ids): sirven para encontrar las tareas «fantasma» de Canvas
      const idsConMarca = existentes.filter((evento) => evento.clave).map((evento) => evento.eventoId);
      return { ok: true, ...cuenta, porEnviar: plan.porEnviar, borradosRetenidos: plan.borradosRetenidos, aviso: plan.aviso, yaEnCanvas: plan.yaEnCanvas, idsConMarca };
    } catch (error) {
      if (!(error && error.code === CODIGO_ESCRITURA_RECHAZADA)) console.error('No se ha podido actualizar el calendario Panel de tareas.', error && error.code);
      return { ok: false, motivo: describirErrorDelCalendarioPanel(error, alEscribir), ...cuenta, porEnviar: pendientes };
    }
  }

  // Recibe { marca, fecha } (M-08): la marca exacta de un evento nuestro («panel-tareas:paso:<id>») y su fecha
  // «AAAA-MM-DD». Borra de «Panel de tareas» los eventos con ESA marca (ni otra marca ni los ajenos), leyendo solo
  // unos días alrededor de la fecha. Pasa por la misma única puerta de escritura que la sincronización: solo ese
  // calendario y solo ids que acaban de salir de esta lectura con esa marca. Devuelve { ok, motivo?, borrados }.
  // Si el evento ya no está (lo borró otro dispositivo), no es un fallo.
  async function borrarEventoDelPanel({ marca, fecha }) {
    let borrados = 0;
    try {
      const clave = claveDeMarca(marca);
      if (!clave || !PATRON_FECHA_ISO.test(String(fecha || ''))) return { ok: false, motivo: 'Falta la marca o la fecha.', borrados };
      const calendarios = objetoDeResultadoConector(await leerConUnReintento(() =>
        mcp.callTool(SERVIDOR_CALENDARIO, HERRAMIENTA_LISTAR_CALENDARIOS, { pageSize: EVENTOS_POR_PAGINA_PANEL }))).calendars;
      const elegido = elegirCalendarioDelPanel(calendarios);
      if (!elegido.id) return { ok: false, motivo: elegido.motivo, borrados };
      const datos = objetoDeResultadoConector(await leerConUnReintento(() => mcp.callTool(SERVIDOR_CALENDARIO, HERRAMIENTA_LISTAR_EVENTOS, {
        calendarId: elegido.id, startTime: `${sumarDias(fecha, -DIAS_ALREDEDOR_BORRAR_EVENTO)}T00:00:00`,
        endTime: `${sumarDias(fecha, DIAS_ALREDEDOR_BORRAR_EVENTO + 1)}T00:00:00`, pageSize: EVENTOS_POR_PAGINA_PANEL })));
      const suyos = (Array.isArray(datos.events) ? datos.events : []).map(eventoDelPanel)
        .filter((evento) => evento && evento.clave === clave).map((evento) => evento.eventoId);
      const escribirEnCalendario = crearEscritorDelCalendario(mcp, elegido.id, suyos);
      for (const eventoId of suyos) {
        try {
          await hacerOperacionDelCalendario(escribirEnCalendario, elegido.id, { accion: ACCION_BORRAR, eventoId });
        } catch (error) {
          if (!(error && error.code === CODIGO_EVENTO_NO_EXISTE)) throw error;
        }
        borrados++;
      }
      return { ok: true, borrados };
    } catch (error) {
      return { ok: false, motivo: describirErrorDelCalendarioPanel(error, true), codigo: (error && error.code) || null, borrados };
    }
  }

  // Recibe { desde } (momento ISO; null = lectura completa) y lee las carpetas del aula página a página. Si falla una
  // página, devuelve ok false y nada (así no se dan por borrados archivos que solo faltaban en la lectura). La lectura es completa cuando llega una página sin moreResults, sin
  // que haya fallado ninguna y sin pasar de PAGINAS_MAXIMAS_CARPETAS. Se avanza SIEMPRE con el nextOffset de la
  // respuesta (es un índice en bruto: nunca offset + limit ni el número de archivos que llegaron).
  async function leerCarpetasDelAula({ desde = null } = {}) {
    const carpetaAula = String((await leerAjustes()).carpetaAula || '').trim();
    if (!carpetaAula) return { ok: false, motivo: MOTIVO_SIN_CARPETA_AULA, archivos: [] };
    const incompleta = { ok: false, motivo: MOTIVO_CARPETAS_INCOMPLETAS, archivos: [] };
    try {
      const archivos = [];
      const idsEntradas = new Set();   // Set: cada id cuenta una vez aunque salga en dos páginas
      const idsSinCarpeta = new Set();
      let total = null;
      let ubicacion = null;
      let desplazamiento = 0;
      for (let pagina = 0; pagina < PAGINAS_MAXIMAS_CARPETAS; pagina++) {
        const entrada = { query: CONSULTA_TODOS_LOS_ARCHIVOS, folderName: carpetaAula, limit: ARCHIVOS_POR_PAGINA_CARPETAS, offset: desplazamiento };
        if (desde) entrada.afterDateTime = afterDateTimeAMedianoche(desde);
        const leida = interpretarPaginaDeCarpetas(textoDeResultadoConector(await leerConUnReintento(() =>
          mcp.callTool(SERVIDOR_EXCEL, HERRAMIENTA_BUSCAR_FICHERO, entrada))), carpetaAula);
        leida.idsEntradas.forEach((id) => idsEntradas.add(id));
        leida.idsSinCarpeta.forEach((id) => idsSinCarpeta.add(id));
        archivos.push(...leida.archivos);
        if (leida.total !== null) total = leida.total;
        if (!ubicacion) ubicacion = leida.ubicacion;
        if (!leida.masResultados) {
          const unicos = quitarArchivosRepetidos(archivos);
          return {
            ok: true, completa: !desde, sinRuta: idsSinCarpeta.size, archivos: unicos, entradas: idsEntradas.size, total, ubicacion,
            faltanArchivos: faltanArchivosDeCarpetas(idsEntradas.size, total), aviso: avisoDelTotalDeCarpetas(idsEntradas.size, total)
          };
        }
        // Dice que hay más: sin un nextOffset que avance no se puede seguir sin repetir o saltarse archivos
        if (leida.siguiente === null || leida.siguiente <= desplazamiento) return incompleta;
        desplazamiento = leida.siguiente;
      }
      return incompleta;
    } catch (error) {
      console.error('No se han podido leer las carpetas del aula con el conector.', error && error.code);
      return { ok: false, motivo: describirErrorDeConector(error, QUE_SE_LEE_CARPETAS), archivos: [] };
    }
  }

  // Recibe { ubicacion, carpeta, ids }: dónde está la carpeta del aula (de la lectura de esta misma revisión), una
  // carpeta relativa a ella y los ids que se quieren encontrar. Lista esa carpeta con read_resource, página a página,
  // hasta encontrarlos todos o llegar al final. Devuelve { ok, existe, presentes, elementos } («elementos»: cuántos ha
  // leído, para contarlo): si NOT_FOUND, { ok: true, existe: false }; cualquier otro fallo (un error, un listado
  // ilegible o que no acaba), { ok: false, motivo, codigo }, y quien llama no decide nada y lo cuenta (I-22).
  async function comprobarEnCarpetaDelAula({ ubicacion, carpeta = '', ids = [] } = {}) {
    let elementos = 0;
    const fallo = (motivo, codigo = null) => ({ ok: false, motivo, codigo, presentes: [], elementos });
    if (!ubicacion || !ubicacion.unidad || !ubicacion.raiz) return fallo(MOTIVO_SIN_UBICACION);
    const uri = uriDeCarpetaDelAula(ubicacion, carpeta);
    const presentes = new Set();
    try {
      let pagina = null;   // null = la primera llamada, sin startPage
      for (let vuelta = 0; vuelta < PAGINAS_MAXIMAS_LISTADO_CARPETA; vuelta++) {
        const entrada = pagina === null ? { uri } : { uri, startPage: pagina };
        const resultado = await leerConUnReintento(() => mcp.callTool(SERVIDOR_EXCEL, HERRAMIENTA_LEER_FICHERO, entrada));
        const texto = textoDeResultadoConector(resultado);
        if (resultado && resultado.isError) {
          return esCarpetaNoEncontrada(texto) ? { ok: true, existe: false, presentes: [], elementos } : fallo(MOTIVO_LISTADO_INCOMPLETO, 'isError');
        }
        const enEstaPagina = contarElementosDeListado(texto);
        if (enEstaPagina === 0) return fallo(MOTIVO_LISTADO_ILEGIBLE);
        elementos += enEstaPagina;
        idsEnListadoDeCarpeta(texto, ids).forEach((id) => presentes.add(id));
        const siguiente = siguientePaginaDeListado(texto, pagina === null ? 1 : pagina);
        if (presentes.size === ids.length || siguiente === null) return { ok: true, existe: true, presentes: [...presentes], elementos };
        pagina = siguiente;
      }
      return fallo(MOTIVO_LISTADO_INCOMPLETO);
    } catch (error) {
      if (esCarpetaNoEncontrada(error)) return { ok: true, existe: false, presentes: [], elementos };
      console.error('No se ha podido listar una carpeta del aula con el conector.', error && error.code);
      return fallo(describirErrorDeConector(error, QUE_SE_LEE_CARPETAS), (error && error.code) || null);
    }
  }

  return {
    async estado() {
      const manual = await fuentesManuales.estado();
      const nombre = await leerNombreDelExcel();
      const carpetaAula = String((await leerAjustes()).carpetaAula || '').trim();
      return {
        ...manual,
        canvas: { disponible: true, manual: true },
        calendario: { disponible: true, manual: false },   // Calendario «Panel de tareas» (Etapa 6d, parte 2)
        // Las carpetas solo dependen del conector de Microsoft 365 y del nombre de la carpeta (no del Excel)
        carpetas: carpetaAula ? { disponible: true, manual: false } : { disponible: false, manual: false, motivo: MOTIVO_SIN_CARPETA_AULA },
        excel: nombre ? { disponible: true, manual: true } : { disponible: false, manual: true, motivo: MOTIVO_SIN_NOMBRE_EXCEL }
      };
    },
    // Si llega { texto } (algo pegado a mano) se lee ese texto; si no, se lee el Excel con el conector
    async leerExcel(entrada = {}) {
      return entrada.texto ? fuentesManuales.leerExcel(entrada) : leerAgendaDelExcel();
    },
    leerPracticas: leerPracticasDelExcel,
    // Si llega { texto } (un .ics subido a mano) se lee ese texto; si no, se lee el calendario de Canvas de Google Calendar
    async leerCanvas(entrada = {}) {
      return entrada.texto ? fuentesManuales.leerCanvas(entrada) : leerCanvasDeGoogle();
    },
    leerCarpetas: leerCarpetasDelAula,
    comprobarEnCarpeta: comprobarEnCarpetaDelAula,
    enviarACalendario: enviarAlCalendarioDelPanel,
    borrarDelCalendario: borrarEventoDelPanel
  };
}

/* ----- Elección del adaptador ----- */

// Devuelve unas Fuentes que se pueden usar ya (con el adaptador manual) y cambian de adaptador cuando llega el bueno.
function crearFuentesCambiables(inicial) {
  let actual = inicial;
  return {
    poner(nuevo) { actual = nuevo; },
    estado: (...argumentos) => actual.estado(...argumentos),
    leerExcel: (...argumentos) => actual.leerExcel(...argumentos),
    leerPracticas: (...argumentos) => actual.leerPracticas(...argumentos),
    leerCanvas: (...argumentos) => actual.leerCanvas(...argumentos),
    leerCarpetas: (...argumentos) => actual.leerCarpetas(...argumentos),
    comprobarEnCarpeta: (...argumentos) => actual.comprobarEnCarpeta(...argumentos),
    enviarACalendario: (...argumentos) => actual.enviarACalendario(...argumentos),
    borrarDelCalendario: (...argumentos) => actual.borrarDelCalendario(...argumentos)
  };
}

// Dentro de claude.ai pide el conector y, si lo hay, cambia a las Fuentes de Claude y repinta la cabecera.
async function elegirFuentesDeClaude() {
  if (!hayCapacidadesDeClaude()) return;
  try {
    const mcp = await window.claude.use('mcp');
    if (!mcp) return;
    fuentes.poner(crearFuentesClaude(mcp));
    if (typeof programarRepintado === 'function') programarRepintado();
  } catch (error) {
    console.error('No se ha podido preparar el conector del Excel.', error);
  }
}

fuentes = crearFuentesCambiables(fuentesManuales);
elegirFuentesDeClaude();
