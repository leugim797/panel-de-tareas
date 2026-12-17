/* =====================================================================
   NOVEDADES EN LAS CARPETAS DEL AULA (Etapa 6d)
   Compara lo que lee fuentes.leerCarpetas con la foto guardada de la
   carpeta y apunta las novedades: nuevo, modificado, renombrado, movido y
   eliminado. Nunca abre ni lee ningún archivo: solo nombre, ruta y fecha.

   Cómo se lee:
   - Cada vez: solo lo cambiado desde la última lectura buena, menos un
     margen (el índice de búsqueda tarda en enterarse de los cambios). Lo
     que vuelve a salir con la misma fecha no es novedad: el margen no cuesta.
   - Revisión completa: la primera de cada día (hora de Madrid) y con el
     botón «Revisión completa». Lee todo y así ve también lo ELIMINADO.
   - La primera vez (sin foto, o con la foto vacía, o con otra carpeta en
     Ajustes) solo hace la foto: nada sale como nuevo. Solo lo modificado en
     los últimos 7 días queda por revisar (39b-carpetas-pendientes.js).
   - Una revisión completa que no trae ningún archivo no vale: casi siempre
     es que el nombre de la carpeta no casa (I-19).
   - Si la lectura falla, no cambia nada (ni la foto ni las fechas).
   - «Eliminado» (I-22): la búsqueda de Microsoft deja fuera archivos al
     azar, así que no basta con que falte. Tiene que faltar en revisiones
     completas de dos días distintos Y no estar en el listado de su carpeta
     (fuentes.comprobarEnCarpeta, que no usa el índice). Si el listado
     falla, no se decide nada hasta la siguiente revisión completa.
   - Un archivo dado por eliminado que vuelve (llega en una lectura o está
     en el listado de su carpeta) recupera su sitio en la foto sin salir
     como nuevo, y su novedad «eliminado» se quita.

   Renombrado y movido se distinguen de «eliminado + nuevo» por el id del
   archivo, que se conserva al renombrar y al mover.

   Datos (ver MODELO_DATOS.md):
   - snapshotCarpetas: la foto, un documento por asignatura (primera carpeta
     de la ruta): { id: asignatura, archivos: { idArchivo: { nombre, ruta, modificado } } }.
   - novedadesCarpetas: una novedad por documento, con id determinista (dos
     lecturas a la vez escriben la misma y no se duplica). Se escriben con
     update y sin el campo «visto»: una lectura que llega tarde no deshace el
     «Marcar como visto» de otro dispositivo.
   Este fichero debe ir después de 30-pagina-estudios-fuentes.js y de
   38-barra-sincronizacion.js.
   ===================================================================== */

const COLECCION_FOTO_CARPETAS = 'snapshotCarpetas';
const COLECCION_NOVEDADES_CARPETAS = 'novedadesCarpetas';
const MARGEN_CARPETAS_MS = 2 * 60 * 60 * 1000;    // 2 h: se vuelve a mirar desde un poco antes de la última lectura
const DIAS_GUARDAR_NOVEDADES_VISTAS = 30;         // Las vistas más antiguas se borran en la revisión completa
const CARPETA_RAIZ_DEL_AULA = '(raíz)';           // Asignatura de los archivos sueltos en la carpeta del aula
const AJUSTE_CARPETAS_REVISADAS = 'carpetasRevisadasEl';
const AJUSTE_CARPETAS_REVISION_COMPLETA = 'carpetasRevisionCompletaEl';
const AJUSTE_AVISO_CARPETAS = 'avisoCarpetas';
const AJUSTE_CARPETAS_SIN_RUTA = 'carpetasSinRuta';
const AJUSTE_CARPETAS_FOTO_INICIAL = 'carpetasFotoInicialEl';   // Cuándo se hizo la primera foto (para decirlo en la tarjeta)
const AJUSTE_AVISO_RECUENTO_CARPETAS = 'avisoRecuentoCarpetas';   // El total de la búsqueda se alejó de lo leído (no es un fallo)
const AJUSTE_CARPETAS_FOTO_DE = 'carpetasFotoDe';
// I-22: lo que dijo la última comprobación de carpetas (cuántas se listaron y cuántas no, con el motivo) y si algo falló.
// Sin esto, un listado que no funcionaba no se veía en ningún sitio (14 nov: ningún eliminado se recuperó por el listado).
const AJUSTE_COMPROBACION_CARPETAS = 'comprobacionCarpetas';
const AJUSTE_COMPROBACION_CARPETAS_FALLA = 'comprobacionCarpetasFalla';   // De qué carpeta es la foto (nombre normalizado): si cambia, foto inicial nueva
// En una revisión completa, si llega menos del 90 % de lo que había en la foto, la lista se da por incompleta: sin
// esto, cada archivo que faltara saldría como «eliminado» (ver REGISTRO_INCIDENCIAS.md · I-11)
const PROPORCION_MINIMA_REVISION_COMPLETA = 0.9;
const MOTIVO_LISTA_INCOMPLETA_CARPETAS = 'La lista llegó incompleta; no se ha cambiado nada.';
// La búsqueda sin fecha, página a página, a veces no devuelve archivos que sí salen pidiendo solo lo reciente (I-19:
// dos .txt de la raíz). Por eso la revisión completa hace además una pasada con afterDateTime de hace estos días y
// junta las dos por id. El lector lo redondea a medianoche UTC (afterDateTimeAMedianoche): 15 días, con uno de margen.
const DIAS_PASADA_RECIENTES_CARPETAS = 15;
// En la revisión completa se vuelven a comprobar, con el listado de su carpeta, las novedades «eliminado» de estos
// últimos días: si el archivo sigue ahí, la búsqueda lo había perdido y se recupera (I-22). Las vistas más antiguas ya
// se borran solas (DIAS_GUARDAR_NOVEDADES_VISTAS).
const DIAS_COMPROBAR_ELIMINADOS = 30;
const MOTIVO_RAIZ_SIN_LISTAR = 'No se ha podido listar la carpeta del aula para confirmar las carpetas que ya no existen.';
const MOTIVO_LISTADO_SIN_MOTIVO = 'Sin motivo.';   // Si el lector no da motivo (no debería pasar)
const MOTIVO_LISTADO_SIN_TESTIGOS = 'El listado no trae todo lo que hay en la carpeta.';
const MOTIVO_NO_EXISTE_CON_TESTIGOS = 'La carpeta dice no existir, pero la búsqueda acaba de traer archivos de ella.';
const NOTA_REVISION_COMPLETA = 'Cada sincronización solo trae lo modificado desde la anterior: un archivo nuevo con fecha antigua llega con la revisión completa.';
const AYUDA_REVISION_COMPLETA = 'Lee todas las carpetas y detecta archivos renombrados, movidos o eliminados. Se hace sola una vez al día.';
const TIPOS_NOVEDAD_CARPETAS = { nuevo: 'nuevo', modificado: 'modificado', renombrado: 'renombrado', movido: 'movido', eliminado: 'eliminado' };

/* ----- Rutas y fechas ----- */

// Recibe una ruta relativa («Asignatura/Unidad/fichero.pdf»); devuelve su asignatura (la primera carpeta).
function asignaturaDeRuta(ruta) {
  const partes = String(ruta).split('/');
  return partes.length > 1 ? partes[0] : CARPETA_RAIZ_DEL_AULA;
}

// Recibe una ruta relativa; devuelve la carpeta donde está el archivo (sin su nombre; '' si está en la raíz).
function carpetaDeRuta(ruta) {
  return String(ruta).split('/').slice(0, -1).join('/');
}

// Recibe un texto; devuelve un resumen corto y siempre igual para el mismo texto (FNV-1a de 32 bits, dos veces con
// semillas distintas). Sirve para que el id de una novedad sea el mismo en todos los dispositivos sin depender de lo
// larga que sea la ruta (la base solo admite ids de hasta 200 caracteres).
function resumirTexto(texto) {
  const pasada = (semilla) => {
    let valor = semilla;
    for (const caracter of String(texto)) {
      valor ^= caracter.codePointAt(0);
      valor = Math.imul(valor, 16777619) >>> 0;   // Math.imul: multiplicación de enteros de 32 bits
    }
    return valor.toString(16).padStart(8, '0');
  };
  return pasada(2166136261) + pasada(374761393);
}

/* ----- Comparar ----- */

// Recibe el tipo, el archivo como está ahora (o como estaba, si se ha eliminado) y cómo estaba antes (o null);
// devuelve la novedad. Su id depende solo de qué ha pasado: el tipo, el archivo y su fecha (o su ruta, si se ha
// renombrado, movido o eliminado), así dos lecturas que ven lo mismo escriben el mismo documento.
function crearNovedadCarpetas(tipo, archivo, anterior, detectadaEl) {
  const deRuta = [TIPOS_NOVEDAD_CARPETAS.renombrado, TIPOS_NOVEDAD_CARPETAS.movido, TIPOS_NOVEDAD_CARPETAS.eliminado].includes(tipo);
  const novedad = {
    id: `${tipo}-${resumirTexto(`${tipo}|${archivo.id}|${deRuta ? archivo.ruta : archivo.modificado}`)}`,
    tipo, idArchivo: archivo.id, nombre: archivo.nombre, ruta: archivo.ruta, asignatura: asignaturaDeRuta(archivo.ruta),
    modificado: archivo.modificado || null, detectadaEl
  };
  if (anterior && anterior.ruta !== archivo.ruta) novedad.rutaAnterior = anterior.ruta;
  if (anterior && anterior.nombre !== archivo.nombre) novedad.nombreAnterior = anterior.nombre;
  return novedad;
}

// Recibe un archivo de la foto y el momento de esta revisión; devuelve si ya faltó en una revisión completa de OTRO día
// (hora de Madrid). Dos revisiones el mismo día (la de la sincronización y el botón, minutos después) ven el mismo
// índice de búsqueda: no cuentan como dos (I-22).
function faltaDesdeOtroDia(anterior, detectadaEl) {
  return Boolean(anterior.faltaDesde) && anterior.faltaDesde < detectadaEl && diaEnMadrid(anterior.faltaDesde) !== diaEnMadrid(detectadaEl);
}

// Recibe un archivo de la foto y el momento de esta revisión; devuelve si ya se vio en su carpeta HOY (hora de Madrid).
// Una segunda revisión completa el mismo día no lo comprueba otra vez (no tiene faltaDesde) ni debe contarlo como «no ha
// llegado»: el recuento tiene que ser el mismo en las dos (I-24).
function vistoEnCarpetaHoy(anterior, detectadaEl) {
  return Boolean(anterior.vistoEnCarpeta) && diaEnMadrid(anterior.vistoEnCarpeta) === diaEnMadrid(detectadaEl);
}

// Recibe la foto ({ idArchivo: { id, nombre, ruta, modificado, faltaDesde?, vistoEnCarpeta? } }), lo leído y { completa, detectadaEl,
// enCarpeta, fueraDeCarpeta } (Sets de ids: lo que el listado de su carpeta ha visto o no ha visto, I-22); devuelve
// { novedades, fotoNueva, sinLlegar }. Con el mismo id: otra carpeta = movido; mismo sitio y otro nombre = renombrado;
// solo otra fecha = modificado. Id que no estaba = nuevo. Solo en una lectura completa, lo que no llega:
// - si está en el listado de su carpeta, se queda en la foto sin faltaDesde y con vistoEnCarpeta (la búsqueda lo había
//   perdido); el mismo día no vuelve a contar en sinLlegar (I-24);
// - si ya faltaba desde otro día (faltaDesdeOtroDia) y el listado dice que no está, sale «eliminado»;
// - si no, se queda en la foto con faltaDesde (el de antes o el momento de esta revisión) y cuenta en sinLlegar.
// Lo que llega (en cualquier lectura) pierde faltaDesde. La búsqueda de Microsoft pierde archivos al azar y su total
// cambia entre páginas: que falte no basta para dar algo por borrado (I-19, 11 nov; I-22, 14 nov).
function compararCarpetas(foto, leidos, { completa, detectadaEl, enCarpeta = new Set(), fueraDeCarpeta = new Set() }) {
  const novedades = [];
  let sinLlegar = 0;
  const fotoNueva = completa ? {} : { ...foto };
  for (const archivo of leidos) {
    const anterior = foto[archivo.id];
    fotoNueva[archivo.id] = { id: archivo.id, nombre: archivo.nombre, ruta: archivo.ruta, modificado: archivo.modificado };
    let tipo = null;
    if (!anterior) tipo = TIPOS_NOVEDAD_CARPETAS.nuevo;
    else if (carpetaDeRuta(anterior.ruta) !== carpetaDeRuta(archivo.ruta)) tipo = TIPOS_NOVEDAD_CARPETAS.movido;
    else if (anterior.nombre !== archivo.nombre) tipo = TIPOS_NOVEDAD_CARPETAS.renombrado;
    else if (anterior.modificado !== archivo.modificado) tipo = TIPOS_NOVEDAD_CARPETAS.modificado;
    if (tipo) novedades.push(crearNovedadCarpetas(tipo, archivo, anterior, detectadaEl));
  }
  if (completa) {
    const leidosPorId = new Set(leidos.map((archivo) => archivo.id));
    for (const anterior of Object.values(foto)) {
      if (leidosPorId.has(anterior.id)) continue;
      if (enCarpeta.has(anterior.id)) {
        const { faltaDesde, ...sinFalta } = anterior;
        fotoNueva[anterior.id] = { ...sinFalta, vistoEnCarpeta: detectadaEl };
      } else if (vistoEnCarpetaHoy(anterior, detectadaEl)) {
        fotoNueva[anterior.id] = anterior;
      } else if (faltaDesdeOtroDia(anterior, detectadaEl) && fueraDeCarpeta.has(anterior.id)) {
        novedades.push(crearNovedadCarpetas(TIPOS_NOVEDAD_CARPETAS.eliminado, anterior, null, detectadaEl));
      } else {
        const { vistoEnCarpeta, ...sinVisto } = anterior;   // Un visto de otro día ya no vale
        fotoNueva[anterior.id] = { ...sinVisto, faltaDesde: anterior.faltaDesde || detectadaEl };
        sinLlegar++;
      }
    }
  }
  return { novedades, fotoNueva, sinLlegar };
}

/* ----- Comprobar en el listado de su carpeta lo que falta (I-22) ----- */

// Recibe la foto, lo leído, las novedades «eliminado» guardadas y ahora; devuelve los archivos [{ id, ruta }] que hay
// que buscar en el listado de su carpeta antes de decidir:
// - los de la foto que no han llegado y ya faltaban desde otro día (si no, aún no se daría nada por eliminado);
// - los que se dieron por eliminados en los últimos DIAS_COMPROBAR_ELIMINADOS días y no han vuelto.
function archivosPorComprobarEnCarpeta(foto, leidos, eliminadas, ahora) {
  const leidosPorId = new Set(leidos.map((archivo) => archivo.id));
  const desde = diasAntesDe(ahora, DIAS_COMPROBAR_ELIMINADOS);
  const deLaFoto = Object.values(foto).filter((archivo) => !leidosPorId.has(archivo.id) && faltaDesdeOtroDia(archivo, ahora));
  const yaEliminados = eliminadas.filter((novedad) => novedad.detectadaEl >= desde && !foto[novedad.idArchivo] && !leidosPorId.has(novedad.idArchivo))
    .map((novedad) => ({ id: novedad.idArchivo, ruta: novedad.ruta }));
  return [...new Map([...deLaFoto, ...yaEliminados].map(({ id, ruta }) => [id, { id, ruta }])).values()];
}

// Recibe los archivos por comprobar, dónde está la carpeta del aula y lo leído en la búsqueda de esta revisión; agrupa
// los archivos por carpeta y lista cada una UNA vez. Devuelve { enCarpeta, fueraDeCarpeta, resumen }: los Sets de ids y
// lo que hay que contar (ver describirComprobacionCarpetas). Lo que no se ha podido comprobar no va en ninguno de los
// dos Sets: no se decide nada hasta la siguiente revisión completa, pero se cuenta.
// Comprobación de cordura (I-22, v34): a cada listado se le piden también los «testigos», los archivos de esa carpeta
// que SÍ han llegado en la búsqueda. Un listado sin alguno de ellos está incompleto y no decide nada; un NOT_FOUND de una
// carpeta con testigos es falso. En una carpeta sin testigos (de la que la búsqueda no ha traído nada) el listado puede
// recuperar (si ve el id), pero nunca eliminar: no hay con qué saber si ha llegado entero.
// Una carpeta que no existe (NOT_FOUND, sin testigos) solo cuenta si la carpeta del aula sí se puede listar: si no, la
// dirección estaría mal y se darían por eliminados archivos que siguen ahí.
async function comprobarEnSusCarpetas(porComprobar, ubicacion, leidos = []) {
  const enCarpeta = new Set();
  const fueraDeCarpeta = new Set();
  const resumen = { carpetas: 0, elementos: 0, buscados: porComprobar.length, encontrados: 0, sinReferencia: 0, fallidas: [], sinUbicacion: 0 };
  if (porComprobar.length === 0) return { enCarpeta, fueraDeCarpeta, resumen };
  if (!ubicacion) {
    resumen.sinUbicacion = porComprobar.length;
    return { enCarpeta, fueraDeCarpeta, resumen };
  }
  const porCarpeta = new Map();
  for (const { id, ruta } of porComprobar) {
    const carpeta = carpetaDeRuta(ruta);
    porCarpeta.set(carpeta, [...(porCarpeta.get(carpeta) || []), id]);
  }
  const carpetasQueNoExisten = [];
  for (const [carpeta, ids] of porCarpeta) {
    resumen.carpetas++;
    const testigos = leidos.filter((archivo) => carpetaDeRuta(archivo.ruta) === carpeta).map((archivo) => archivo.id);
    const listado = await fuentes.comprobarEnCarpeta({ ubicacion, carpeta, ids: [...ids, ...testigos] });
    resumen.elementos += listado.elementos || 0;
    const fallida = (motivo, codigo = null) => resumen.fallidas.push({ motivo, codigo });
    if (!listado.ok) { fallida(listado.motivo, listado.codigo || null); continue; }
    if (listado.existe === false) {
      if (testigos.length > 0) fallida(MOTIVO_NO_EXISTE_CON_TESTIGOS);
      else carpetasQueNoExisten.push(ids);
      continue;
    }
    const presentes = new Set(listado.presentes);
    if (testigos.some((id) => !presentes.has(id))) { fallida(MOTIVO_LISTADO_SIN_TESTIGOS); continue; }
    for (const id of ids) {
      if (presentes.has(id)) { enCarpeta.add(id); resumen.encontrados++; }
      else if (testigos.length > 0) fueraDeCarpeta.add(id);
      else resumen.sinReferencia++;
    }
  }
  if (carpetasQueNoExisten.length > 0) {
    const raiz = await fuentes.comprobarEnCarpeta({ ubicacion, carpeta: '', ids: [] });
    if (raiz.ok && raiz.existe !== false) carpetasQueNoExisten.flat().forEach((id) => fueraDeCarpeta.add(id));
    else resumen.fallidas.push({ motivo: `${MOTIVO_RAIZ_SIN_LISTAR} ${raiz.motivo || ''}`.trim(), codigo: raiz.codigo || null });
  }
  return { enCarpeta, fueraDeCarpeta, resumen };
}

// Recibe el resumen de comprobarEnSusCarpetas; devuelve { texto, falla }: el texto para el aviso de la revisión y para
// Estado de las fuentes («Comprobadas 11 carpetas: 140 elementos leídos; encontrados 2 de 14; 1 sin comprobar: carpeta
// sin archivos de referencia; 3 no se han podido listar: … (código X).»), o texto null si no se ha comprobado nada.
// «falla» dice si algo no se ha podido listar o falta la ubicación (va en naranja). Sin nombres ni ids.
function describirComprobacionCarpetas(resumen) {
  if (resumen.sinUbicacion > 0) {
    const n = resumen.sinUbicacion;
    return { texto: `No se ${n === 1 ? 'ha' : 'han'} podido comprobar ${contarConPalabra(n, 'archivo', 'archivos')} en su carpeta: no se sabe dónde está la carpeta del aula.`, falla: true };
  }
  if (resumen.carpetas === 0) return { texto: null, falla: false };
  const partes = [`encontrados ${resumen.encontrados} de ${resumen.buscados}`];
  if (resumen.sinReferencia > 0) partes.push(`${resumen.sinReferencia} sin comprobar: carpeta sin archivos de referencia`);
  if (resumen.fallidas.length > 0) {
    const motivos = [...new Set(resumen.fallidas.map(({ motivo, codigo }) =>
      `${String(motivo || MOTIVO_LISTADO_SIN_MOTIVO).replace(/\.$/, '')}${codigo ? ` (código ${codigo})` : ''}`))];
    const n = resumen.fallidas.length;
    partes.push(`${n} no se ${n === 1 ? 'ha' : 'han'} podido listar: ${motivos.join(' · ')}`);
  }
  const leidos = contarConPalabra(resumen.elementos, 'elemento leído', 'elementos leídos');
  const texto = `Comprobadas ${contarConPalabra(resumen.carpetas, 'carpeta', 'carpetas')}: ${leidos}; ${partes.join('; ')}.`;
  return { texto, falla: resumen.fallidas.length > 0 };
}

// Recibe la foto, lo leído, las novedades «eliminado» y los ids que el listado ha visto en su carpeta; devuelve la foto
// con los archivos dados por eliminados que han vuelto (llegan en esta lectura o están en su carpeta), tal como los
// guardó su novedad. Así se comparan como lo que eran (sin salir como nuevos) y vuelven a la foto.
function fotoConEliminadosQueVuelven(foto, leidos, eliminadas, enCarpeta) {
  const leidosPorId = new Set(leidos.map((archivo) => archivo.id));
  const ampliada = { ...foto };
  for (const novedad of eliminadas) {
    const id = novedad.idArchivo;
    if (ampliada[id] || !(leidosPorId.has(id) || enCarpeta.has(id))) continue;
    ampliada[id] = { id, nombre: novedad.nombre, ruta: novedad.ruta, modificado: novedad.modificado || null };
  }
  return ampliada;
}

// Recibe las novedades «eliminado» guardadas, la foto nueva y las novedades de esta revisión; devuelve las que sobran:
// su archivo está en la foto (ha vuelto, o ya estaba de antes y la novedad se había quedado) y esta revisión no lo
// vuelve a dar por eliminado (el id de la novedad es determinista: sería el mismo documento).
function novedadesEliminadoQueSobran(eliminadas, fotoNueva, novedades) {
  const deEstaRevision = new Set(novedades.map((novedad) => novedad.id));
  return eliminadas.filter((novedad) => fotoNueva[novedad.idArchivo] && !deEstaRevision.has(novedad.id));
}

/* ----- Datos: la foto y las novedades ----- */

// Recibe los documentos de la foto (uno por asignatura); devuelve la foto como { idArchivo: { id, nombre, ruta,
// modificado, faltaDesde? } }. La usa también el pintado, que ya tiene los documentos (las parejas, 39c).
function fotoDesdeDocumentos(documentos) {
  const foto = {};
  for (const documento of documentos || []) {
    for (const [id, archivo] of Object.entries(documento.archivos || {})) foto[id] = { id, ...archivo };
  }
  return foto;
}

// Devuelve la foto guardada como { idArchivo: { id, nombre, ruta, modificado } } ({} si aún no hay).
async function leerFotoCarpetas() {
  return fotoDesdeDocumentos(await store.list(COLECCION_FOTO_CARPETAS));
}

// Recibe la foto nueva; guarda solo las asignaturas que han cambiado (un documento por asignatura) y quita las que
// se han quedado sin archivos.
async function guardarFotoCarpetas(fotoNueva) {
  const porAsignatura = {};
  for (const { id, nombre, ruta, modificado, faltaDesde, vistoEnCarpeta } of Object.values(fotoNueva)) {
    const asignatura = asignaturaDeRuta(ruta);
    (porAsignatura[asignatura] = porAsignatura[asignatura] || {})[id] = { nombre, ruta, modificado, ...(faltaDesde ? { faltaDesde } : {}), ...(vistoEnCarpeta ? { vistoEnCarpeta } : {}) };
  }
  const guardadas = await store.list(COLECCION_FOTO_CARPETAS);
  for (const [asignatura, archivos] of Object.entries(porAsignatura)) {
    const antes = guardadas.find((documento) => documento.id === asignatura);
    if (!antes || textoCanonico(antes.archivos) !== textoCanonico(archivos)) {
      await store.set(COLECCION_FOTO_CARPETAS, asignatura, { id: asignatura, archivos });
    }
  }
  for (const documento of guardadas) {
    if (!porAsignatura[documento.id]) await store.remove(COLECCION_FOTO_CARPETAS, documento.id);
  }
}

// Devuelve las novedades «eliminado» guardadas.
async function leerNovedadesEliminado() {
  return (await store.list(COLECCION_NOVEDADES_CARPETAS)).filter((novedad) => novedad.tipo === TIPOS_NOVEDAD_CARPETAS.eliminado);
}

// Recibe las novedades y las guarda con update (sin el campo «visto»): si ya existían y alguien las marcó vistas,
// siguen vistas.
async function guardarNovedadesCarpetas(novedades) {
  for (const { id, ...campos } of novedades) await store.update(COLECCION_NOVEDADES_CARPETAS, id, campos);
}

// Recibe hoy (momento ISO); borra las novedades vistas detectadas hace más de DIAS_GUARDAR_NOVEDADES_VISTAS días
// (así la colección no crece sin fin).
async function podarNovedadesCarpetas(ahora) {
  const limite = new Date(Date.parse(ahora) - DIAS_GUARDAR_NOVEDADES_VISTAS * 24 * 60 * 60 * 1000).toISOString();
  for (const novedad of await store.list(COLECCION_NOVEDADES_CARPETAS)) {
    if (novedad.visto && novedad.detectadaEl < limite) await store.remove(COLECCION_NOVEDADES_CARPETAS, novedad.id);
  }
}

/* ----- Revisar ----- */

// Recibe los ajustes y ahora; devuelve si toca revisión completa: no hay foto todavía o hoy (hora de Madrid) aún no
// se ha hecho ninguna.
function tocaRevisionCompleta(ajustes, ahora, hayFoto) {
  return !hayFoto || !ajustes[AJUSTE_CARPETAS_REVISADAS] || diaEnMadrid(ajustes[AJUSTE_CARPETAS_REVISION_COMPLETA]) !== diaEnMadrid(ahora);
}

// Recibe el nombre de la carpeta; devuelve el aviso de una revisión completa que no trae ningún archivo.
function motivoCarpetaSinArchivos(carpetaAula) {
  return `La búsqueda no ha encontrado ningún archivo en «${carpetaAula}». Escribe el nombre de la carpeta tal como está en el OneDrive del profesor.`;
}

// Recibe los ajustes y si hay foto; devuelve si la siguiente revisión debe ser una foto inicial: no hay foto (o está
// vacía: una búsqueda sin resultados no guarda ningún documento), o la foto es de otra carpeta. Ya no basta con que
// falte el ajuste de la última revisión: con la foto vacía y el ajuste puesto, todo saldría como nuevo de golpe (I-19).
// Una foto anterior a I-19 no dice de qué carpeta es: se da por buena.
function tocaFotoInicial(ajustes, hayFoto) {
  if (!hayFoto) return true;
  const fotoDe = ajustes[AJUSTE_CARPETAS_FOTO_DE];
  return Boolean(fotoDe) && fotoDe !== normalizarNombre(ajustes.carpetaAula || '');
}

// Recibe la lectura sin fecha y la de los recientes; devuelve una sola lectura con los archivos de las dos (por id; si
// sale en las dos, cuenta la de los recientes) y, si en cualquiera de ellas pueden faltar archivos, faltanArchivos y
// su aviso.
function juntarLecturasDeCarpetas(completa, recientes) {
  const porId = new Map([...completa.archivos, ...recientes.archivos].map((archivo) => [archivo.id, archivo]));
  return {
    ...completa, archivos: [...porId.values()], ubicacion: completa.ubicacion || recientes.ubicacion || null,
    faltanArchivos: Boolean(completa.faltanArchivos || recientes.faltanArchivos),
    aviso: completa.aviso || recientes.aviso || null
  };
}

// Recibe ahora; hace la lectura de una revisión completa: la de siempre (sin fecha) y la de lo modificado en los
// últimos DIAS_PASADA_RECIENTES_CARPETAS días, juntas. Si falla cualquiera de las dos, devuelve ese fallo.
async function leerCarpetasCompletas(ahora) {
  const completa = await fuentes.leerCarpetas({ desde: null });
  if (!completa.ok) return completa;
  const recientes = await fuentes.leerCarpetas({ desde: diasAntesDe(ahora, DIAS_PASADA_RECIENTES_CARPETAS) });
  if (!recientes.ok) return recientes;
  return juntarLecturasDeCarpetas(completa, recientes);
}

// Recibe { completa: true para forzar la revisión completa, ahora }; lee las carpetas del aula y apunta las novedades
// y los archivos por revisar. Devuelve { ok, motivo?, primeraVez, completa, cuantas: { tipo: N }, porRevisar, sinRuta,
// aviso }. Si la lectura falla, si una revisión completa no trae ningún archivo o si trae menos del 90 % de la foto, no
// cambia nada salvo el aviso (el motivo, para Estado de las fuentes): así no se marcan eliminados en bloque archivos
// que solo faltaban en la lista, ni se da por buena una carpeta vacía porque el nombre no casa.
// La revisión completa junta la lectura sin fecha y la de los recientes (leerCarpetasCompletas); lo que no llega solo
// se da por eliminado si ya faltaba desde otro día y no está en el listado de su carpeta (I-22, ver compararCarpetas y
// comprobarEnSusCarpetas). Los dados por eliminados que vuelven recuperan su sitio y pierden la novedad «eliminado»
// («recuperados» en lo que devuelve).
// En una foto inicial (ver tocaFotoInicial) se compara con una foto vacía y no se apunta ninguna novedad: si la foto
// anterior era de otra carpeta, nada sale como eliminado y los archivos por revisar que hubiera se quedan.
async function revisarCarpetas({ completa: forzarCompleta = false, ahora = obtenerMomentoActual() } = {}) {
  const ajustes = await leerAjustes();
  const fotoGuardada = await leerFotoCarpetas();
  const hayFoto = Object.keys(fotoGuardada).length > 0;
  const primeraVez = tocaFotoInicial(ajustes, hayFoto);
  const foto = primeraVez ? {} : fotoGuardada;
  const completa = primeraVez || forzarCompleta || tocaRevisionCompleta(ajustes, ahora, hayFoto);
  const desde = completa ? null : new Date(Date.parse(ajustes[AJUSTE_CARPETAS_REVISADAS]) - MARGEN_CARPETAS_MS).toISOString();
  const leido = completa ? await leerCarpetasCompletas(ahora) : await fuentes.leerCarpetas({ desde });
  if (!leido.ok) {
    await guardarAjuste({ [AJUSTE_AVISO_CARPETAS]: leido.motivo });
    return { ok: false, motivo: leido.motivo };
  }
  const sinArchivos = completa && leido.archivos.length === 0;
  const incompleta = completa && !primeraVez && leido.archivos.length < Object.keys(foto).length * PROPORCION_MINIMA_REVISION_COMPLETA;
  if (sinArchivos || incompleta) {
    const motivo = sinArchivos ? motivoCarpetaSinArchivos(String(ajustes.carpetaAula || '').trim()) : MOTIVO_LISTA_INCOMPLETA_CARPETAS;
    await guardarAjuste({ [AJUSTE_AVISO_CARPETAS]: motivo });
    return { ok: false, motivo };
  }
  const eliminadas = primeraVez ? [] : await leerNovedadesEliminado();
  const { enCarpeta, fueraDeCarpeta, resumen } = completa && !primeraVez
    ? await comprobarEnSusCarpetas(archivosPorComprobarEnCarpeta(foto, leido.archivos, eliminadas, ahora), leido.ubicacion, leido.archivos)
    : { enCarpeta: new Set(), fueraDeCarpeta: new Set(), resumen: null };
  const comprobacion = resumen ? describirComprobacionCarpetas(resumen) : null;
  const fotoBase = fotoConEliminadosQueVuelven(foto, leido.archivos, eliminadas, enCarpeta);
  const { novedades, fotoNueva, sinLlegar } = compararCarpetas(fotoBase, leido.archivos, { completa, detectadaEl: ahora, enCarpeta, fueraDeCarpeta });
  const sobran = novedadesEliminadoQueSobran(eliminadas, fotoNueva, novedades);
  let porRevisar = 0;
  await ejecutarEnLote(async () => {
    if (!primeraVez) await guardarNovedadesCarpetas(novedades);
    for (const novedad of sobran) await store.remove(COLECCION_NOVEDADES_CARPETAS, novedad.id);
    porRevisar = await actualizarPendientesCarpetas({
      primeraVez, completa, leidos: leido.archivos, novedades, ahora, recuperados: sobran.map((novedad) => novedad.idArchivo)
    });
    await guardarFotoCarpetas(fotoNueva);
    if (completa) await podarNovedadesCarpetas(ahora);
    await guardarAjuste({
      [AJUSTE_CARPETAS_REVISADAS]: ahora, [AJUSTE_AVISO_CARPETAS]: null, [AJUSTE_CARPETAS_SIN_RUTA]: leido.sinRuta || 0,
      [AJUSTE_AVISO_RECUENTO_CARPETAS]: leido.aviso || null, [AJUSTE_CARPETAS_FOTO_DE]: normalizarNombre(ajustes.carpetaAula || ''),
      ...(completa ? { [AJUSTE_CARPETAS_REVISION_COMPLETA]: ahora } : {}),
      // Solo si se ha comprobado algo: si no, se queda la última (un fallo no desaparece porque un día no haya nada que mirar)
      ...(comprobacion && comprobacion.texto ? { [AJUSTE_COMPROBACION_CARPETAS]: comprobacion.texto, [AJUSTE_COMPROBACION_CARPETAS_FALLA]: comprobacion.falla || null } : {}),
      ...(primeraVez ? { [AJUSTE_CARPETAS_FOTO_INICIAL]: ahora } : {})
    });
  });
  const cuantas = {};
  if (!primeraVez) for (const { tipo } of novedades) cuantas[tipo] = (cuantas[tipo] || 0) + 1;
  return {
    ok: true, primeraVez, completa, cuantas, porRevisar, sinLlegar, recuperados: sobran.length, sinRuta: leido.sinRuta || 0, aviso: leido.aviso || null,
    comprobacion: comprobacion ? comprobacion.texto : null
  };
}

// Recibe el resultado de revisarCarpetas; devuelve su texto para el aviso («Carpetas: 2 nuevos, 1 modificado.»).
function describirRevisionCarpetas(resultado) {
  if (!resultado.ok) return `Carpetas: ${resultado.motivo}`;
  if (resultado.primeraVez) {
    const recientes = resultado.porRevisar ? ` ${resultado.porRevisar} ${resultado.porRevisar === 1 ? 'archivo reciente queda' : 'archivos recientes quedan'} por revisar.` : '';
    return `Carpetas: primera revisión hecha (desde ahora se avisará de lo que cambie).${recientes}`;
  }
  const partes = Object.entries(resultado.cuantas).map(([tipo, cuantos]) => `${cuantos} ${tipo}${cuantos === 1 ? '' : 's'}`);
  const aviso = resultado.aviso ? ` ${resultado.aviso}` : '';
  const sinLlegar = resultado.sinLlegar ? ` ${describirArchivosSinLlegar(resultado.sinLlegar)}` : '';
  const recuperados = resultado.recuperados ? ` ${describirArchivosRecuperados(resultado.recuperados)}` : '';
  const comprobacion = resultado.comprobacion ? ` ${resultado.comprobacion}` : '';
  return `Carpetas: ${partes.length ? partes.join(', ') : 'sin novedades'}${resultado.completa ? ' (revisión completa)' : ''}.${aviso}${sinLlegar}${recuperados}${comprobacion}`;
}

// Recibe cuántos archivos de la foto no han llegado en esta revisión completa (y siguen en la foto); devuelve la frase.
function describirArchivosSinLlegar(cuantos) {
  const n = cuantos === 1 ? '' : 'n';
  return `${cuantos} ${cuantos === 1 ? 'archivo no ha llegado' : 'archivos no han llegado'}; si otro día sigue${n} sin llegar y no está${n} en su carpeta, se dará${n} por eliminado${cuantos === 1 ? '' : 's'}.`;
}

// Recibe cuántos archivos dados por eliminados han vuelto en esta revisión (por la búsqueda o por el listado de su
// carpeta); devuelve la frase. No dice «en su carpeta»: los que vuelven por la búsqueda no se han visto en ella.
function describirArchivosRecuperados(cuantos) {
  return cuantos === 1 ? '1 archivo que se había dado por eliminado sigue ahí.'
    : `${cuantos} archivos que se habían dado por eliminados siguen ahí.`;
}

/* ----- Ver y marcar como visto ----- */

// Recibe las novedades guardadas; devuelve las que se enseñan: sin ver y, de cada archivo y tipo, solo la más
// reciente (un archivo modificado tres veces sale una vez). Ordenadas por asignatura y, dentro, de la más nueva a la más vieja.
function novedadesCarpetasParaEnsenar(novedades) {
  const masRecientes = new Map();
  for (const novedad of novedades.filter((candidata) => !candidata.visto)) {
    const clave = `${novedad.idArchivo}|${novedad.tipo}`;
    const ya = masRecientes.get(clave);
    if (!ya || (novedad.modificado || novedad.detectadaEl) > (ya.modificado || ya.detectadaEl)) masRecientes.set(clave, novedad);
  }
  return [...masRecientes.values()].sort((a, b) => a.asignatura.localeCompare(b.asignatura, 'es')
    || (b.modificado || b.detectadaEl).localeCompare(a.modificado || a.detectadaEl));
}

// Marca como vistas todas las novedades sin ver (campo a campo: la foto no se toca). Devuelve cuántas.
async function marcarNovedadesCarpetasVistas(ahora = obtenerMomentoActual()) {
  const sinVer = (await store.list(COLECCION_NOVEDADES_CARPETAS)).filter((novedad) => !novedad.visto);
  await ejecutarEnLote(async () => {
    for (const novedad of sinVer) await store.update(COLECCION_NOVEDADES_CARPETAS, novedad.id, { visto: true, vistaEl: ahora });
  });
  return sinVer.length;
}

/* ----- Carpeta renombrada o movida ----- */

const MINIMO_ARCHIVOS_CARPETA_MOVIDA = 3;   // Con 3 o más archivos con el mismo cambio de ruta, se enseña una sola línea

// Recibe la ruta anterior y la nueva de un archivo; devuelve el cambio de prefijo { de, a } quitando lo que acaban
// igual («A/B/x.pdf» → «A/C/x.pdf» da { de: «A/B», a: «A/C» }), o null si no hay prefijo que comparar.
function cambioDePrefijo(rutaAnterior, ruta) {
  const antes = String(rutaAnterior).split('/');
  const ahora = String(ruta).split('/');
  while (antes.length > 1 && ahora.length > 1 && antes[antes.length - 1] === ahora[ahora.length - 1]) {
    antes.pop();
    ahora.pop();
  }
  // Si lo que queda incluye el nombre del archivo, es que también cambió el nombre: no es un cambio de carpeta
  if (antes.length === String(rutaAnterior).split('/').length) return null;
  return { de: antes.join('/'), a: ahora.join('/') };
}

// Recibe las novedades que se enseñan; devuelve las líneas de la tarjeta: los «movido» que comparten el mismo cambio
// de prefijo, si son MINIMO_ARCHIVOS_CARPETA_MOVIDA o más, se juntan en una línea { tipo: 'carpeta', de, a, archivos };
// el resto queda igual.
function agruparCarpetasMovidas(novedades) {
  const grupos = new Map();
  for (const novedad of novedades) {
    if (novedad.tipo !== TIPOS_NOVEDAD_CARPETAS.movido || !novedad.rutaAnterior) continue;
    const cambio = cambioDePrefijo(novedad.rutaAnterior, novedad.ruta);
    if (!cambio) continue;
    const clave = `${cambio.de}→${cambio.a}`;
    if (!grupos.has(clave)) grupos.set(clave, { ...cambio, novedades: [] });
    grupos.get(clave).novedades.push(novedad);
  }
  const juntadas = new Set();
  const lineas = [];
  for (const grupo of grupos.values()) {
    if (grupo.novedades.length < MINIMO_ARCHIVOS_CARPETA_MOVIDA) continue;
    grupo.novedades.forEach((novedad) => juntadas.add(novedad.id));
    lineas.push({ tipo: 'carpeta', de: grupo.de, a: grupo.a, archivos: grupo.novedades.length, asignatura: asignaturaDeRuta(`${grupo.a}/x`),
      fecha: grupo.novedades.map((novedad) => novedad.modificado || novedad.detectadaEl).sort().pop(),
      idsArchivo: grupo.novedades.map((novedad) => novedad.idArchivo) });   // Sus archivos no llevan pareja (39c)
  }
  return [...lineas, ...novedades.filter((novedad) => !juntadas.has(novedad.id))];
}

/* ----- Interfaz: Estado de las fuentes (las dos tarjetas están en 39c-carpetas-interfaz.js) ----- */

const AVISO_PLEGADA_RECUENTO_CARPETAS = 'Recuento de carpetas';   // En azul, en la cabecera plegada de Estado de las fuentes

// Recibe los ajustes; devuelve la línea de «Carpetas del aula» para Estado de las fuentes (con el último fallo en naranja).
function htmlEstadoCarpetas(ajustes) {
  const carpetaAula = String(ajustes.carpetaAula || '').trim();
  const revisadas = ajustes[AJUSTE_CARPETAS_REVISADAS];
  const texto = !carpetaAula ? escaparHTML(MOTIVO_SIN_CARPETA_AULA)
    : revisadas ? `Revisadas ${htmlMomentoRelativo(revisadas)}.` : 'Sin revisar nunca (se revisan con «Sincronizar ahora» y el conector).';
  const aviso = ajustes[AJUSTE_AVISO_CARPETAS]
    ? `<p class="estado-carpetas-aviso" id="estado-carpetas-fuentes">${ICONO_AVISO}${escaparHTML(`Carpetas, último aviso: ${ajustes[AJUSTE_AVISO_CARPETAS]}`)}</p>` : '';
  // El recuento que no cuadra no es un fallo (la revisión vale): es información, en azul y con la «i» (M-07)
  const recuento = ajustes[AJUSTE_AVISO_RECUENTO_CARPETAS]
    ? `<p class="estado-carpetas-info" id="recuento-carpetas-fuentes">${ICONO_INFO}${escaparHTML(`Carpetas, recuento: ${ajustes[AJUSTE_AVISO_RECUENTO_CARPETAS]}`)}</p>` : '';
  // La última comprobación en el listado de las carpetas (I-22): naranja si alguna no se pudo listar; si no, azul
  const textoComprobacion = ajustes[AJUSTE_COMPROBACION_CARPETAS];
  const comprobacion = !textoComprobacion ? '' : ajustes[AJUSTE_COMPROBACION_CARPETAS_FALLA]
    ? `<p class="estado-carpetas-aviso" id="comprobacion-carpetas-fuentes">${ICONO_AVISO}${escaparHTML(`Carpetas, comprobación: ${textoComprobacion}`)}</p>`
    : `<p class="estado-carpetas-info" id="comprobacion-carpetas-fuentes">${ICONO_INFO}${escaparHTML(`Carpetas, comprobación: ${textoComprobacion}`)}</p>`;
  return `
      <div class="fuente">
        <div><strong>Carpetas del aula</strong><span class="apagado" id="texto-estado-carpetas">${texto}</span>${aviso}${recuento}${comprobacion}</div>
      </div>`;
}

/* ----- Acciones ----- */

// «Marcar como visto»: marca todas las novedades sin ver (la foto se queda).
async function marcarCarpetasVistasDesdeBoton() {
  claveFocoPendiente = 'revision-completa-carpetas';
  const cuantas = await marcarNovedadesCarpetasVistas();
  mostrarNotificacion(`${cuantas} ${cuantas === 1 ? 'novedad marcada' : 'novedades marcadas'} como vistas.`);
}

// «Revisión completa»: lee todas las carpetas (también ve lo eliminado), con la barra de progreso.
async function revisionCompletaDesdeBoton() {
  if (hayLecturaEnCurso()) return;
  claveFocoPendiente = 'revision-completa-carpetas';
  const resultado = await conBarraSincronizacion(['carpetas'], () => revisarCarpetasConFase({ completa: true }));
  if (resultado) mostrarNotificacion(describirRevisionCarpetas(resultado));
  programarRepintado();
}

// Recibe las opciones de revisarCarpetas; la hace como fase «carpetas» de la barra de progreso.
async function revisarCarpetasConFase(opciones = {}) {
  empezarFaseSincronizacion('carpetas');
  const resultado = await revisarCarpetas(opciones);
  terminarFaseSincronizacion('carpetas', resultado.ok);
  return resultado;
}

registrarAcciones({
  'marcar-carpetas-vistas': () => marcarCarpetasVistasDesdeBoton(),
  'revision-completa-carpetas': () => revisionCompletaDesdeBoton()
});
