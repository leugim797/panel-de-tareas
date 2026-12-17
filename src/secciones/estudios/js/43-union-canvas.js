/* =====================================================================
   UNA TAREA DEL EXCEL Y SU ENTREGA DE CANVAS: UNIDAS (revisión versión 15)
   Muchas entregas están a la vez en la Agenda del Excel y en Canvas. Para
   ver UNA donde había dos, la de Canvas se une a la del Excel:
   - Regla (las tres condiciones, siempre): misma asignatura + misma fecha
     + título equivalente. Nunca asignatura y fecha solas: dos tareas
     distintas de la misma asignatura el mismo día no se unen.
     · Fecha: la de la tarea de Canvas o, si su evento era de madrugada
       (antes de las 8:00), también el día sin corregir (fechaSinCorregir).
       Solo para unir: no es un margen general.
     · Título equivalente (titulosEquivalentes): iguales tras normalizar,
       uno contiene al otro (con 8 letras o más) o la misma práctica (mismo
       número) con alguna palabra con significado en común.
     · Si una casa con más de una (en cualquier sentido), no se une: es un
       caso ambiguo y Estado de las fuentes lo cuenta en naranja.
     · En caso de duda, no unir: un duplicado es inofensivo; una tarea
       perdida, no.
   - Se guarda como dato, en la tarea de Canvas: unidaA = id de la del
     Excel (así todos los dispositivos ven lo mismo). Se recalcula después
     de cada lectura del Excel o de Canvas: si la del Excel desaparece o ya
     no casa, la unión caduca y la de Canvas vuelve a verse sola.
   - «Separar» quita la unión y apunta noUnirCon: [id del Excel] en la de
     Canvas, para no volver a unirlas en ninguna lectura ni dispositivo.
   - Se ve la del Excel (manda su fecha y su título), con el chip «También
     en Canvas»; la de Canvas se aparta como una descartada. Marcar hecha o
     descartar la del Excel hace lo mismo con su pareja (07 y 35).
   Este fichero debe ir después de 29-sincronizacion.js, 35-borrar-y-descartar.js
   y 42-canvas-fantasmas.js.
   ===================================================================== */

const LONGITUD_MINIMA_TITULO_CONTENIDO = 8;   // «Test» no puede unirse con todo lo que contenga «test»
const PATRON_NUMERO_PRACTICA = /\bpractica (\d+)\b/;
// Palabras que no distinguen una tarea de otra: con ellas solas no basta para decir que dos títulos son la misma
const PALABRAS_SIN_SIGNIFICADO = new Set(['practica', 'practicas', 'tarea', 'entrega', 'entregable', 'trabajo', 'ejercicio', 'ejercicios', 'examen',
  'test', 'tema', 'unidad', 'final', 'parte', 'sesion', 'del', 'las', 'los', 'una', 'con', 'para', 'por']);
const LONGITUD_MINIMA_PALABRA = 3;
const TEXTO_TAMBIEN_EN_CANVAS = 'También en Canvas';   // Marca de la del Excel que tiene pareja en Canvas (lista y resumen .md)

/* ----- La regla (sin datos guardados) ----- */

// Recibe un título; devuelve sus palabras en minúsculas, sin tildes ni puntuación, separadas por un espacio.
function normalizarTituloParaUnir(titulo) {
  return palabrasSinTildes(titulo).join(' ');
}

// Recibe el título de una tarea de Canvas y su asignatura (o null); quita el prefijo «Asignatura: » si es el nombre
// (o un alias) de esa asignatura. «Tema 3: Arrays» no se toca: «Tema 3» no es una asignatura.
function quitarPrefijoDeAsignatura(titulo, asignatura) {
  const dosPuntos = String(titulo).indexOf(':');
  if (dosPuntos < 0 || !asignatura) return String(titulo);
  const prefijo = normalizarTituloParaUnir(titulo.slice(0, dosPuntos));
  const nombres = [...nombresDeAsignatura(asignatura), asignatura.nombreCorto].filter(Boolean).map(normalizarTituloParaUnir);
  return nombres.includes(prefijo) ? titulo.slice(dosPuntos + 1).trim() : String(titulo);
}

// Recibe un título normalizado; devuelve sus palabras con significado (3 letras o más, sin las genéricas ni números).
function palabrasConSignificado(normalizado) {
  return normalizado.split(' ').filter((palabra) => palabra.length >= LONGITUD_MINIMA_PALABRA
    && !PALABRAS_SIN_SIGNIFICADO.has(palabra) && !/^\d+$/.test(palabra));
}

// Recibe dos títulos; devuelve true si son el mismo título dicho de dos maneras:
// - iguales tras normalizar («Práctica 5- Pygame» y «Práctica 5 - Pygame»);
// - uno contiene al otro, palabra a palabra, y el corto tiene 8 letras o más;
// - la misma práctica (mismo número) y alguna palabra con significado en común.
function titulosEquivalentes(uno, otro) {
  const a = normalizarTituloParaUnir(uno);
  const b = normalizarTituloParaUnir(otro);
  if (!a || !b) return false;
  if (a === b) return true;
  const [corto, largo] = a.length <= b.length ? [a, b] : [b, a];
  if (corto.length >= LONGITUD_MINIMA_TITULO_CONTENIDO && ` ${largo} `.includes(` ${corto} `)) return true;
  const practicaA = a.match(PATRON_NUMERO_PRACTICA);
  const practicaB = b.match(PATRON_NUMERO_PRACTICA);
  if (!practicaA || !practicaB || practicaA[1] !== practicaB[1]) return false;
  const deB = new Set(palabrasConSignificado(b));
  return palabrasConSignificado(a).some((palabra) => deB.has(palabra));
}

// Recibe una tarea de Canvas; devuelve las fechas con las que se puede unir: la suya y, si su evento era de
// madrugada, también el día sin corregir.
function fechasParaUnir(tareaCanvas) {
  return [tareaCanvas.fecha, tareaCanvas.fechaSinCorregir].filter(Boolean);
}

// Recibe las tareas, las asignaturas y los ids que no cuentan (las fantasma aún sin limpiar; las ya limpiadas llevan
// fantasmaDelPanel y tampoco cuentan); devuelve { uniones: Map(id de Canvas →
// id del Excel), ambiguas: cuántas tareas de Canvas casan pero no se unen porque hay más de una posible }.
// No entran las que ya no están en su fuente (su pareja ya no existe ahí).
function calcularUnionesCanvas(tareas, asignaturas, idsQueNoCuentan = new Set()) {
  const porId = new Map(asignaturas.map((asignatura) => [asignatura.id, asignatura]));
  const delExcel = tareas.filter((tarea) => tarea.origen === FUENTE_EXCEL && tarea.asignatura && tarea.fecha && !tarea.yaNoEstaEnFuente);
  const deCanvas = tareas.filter((tarea) => tarea.origen === FUENTE_CANVAS && tarea.asignatura && tarea.fecha && !tarea.yaNoEstaEnFuente
    && !tarea.fantasmaDelPanel && !idsQueNoCuentan.has(tarea.id));
  const candidatos = new Map();          // id de Canvas → ids del Excel que casan
  const canvasPorExcel = new Map();      // id del Excel → ids de Canvas que casan con ella
  for (const canvas of deCanvas) {
    const fechas = fechasParaUnir(canvas);
    const titulo = quitarPrefijoDeAsignatura(canvas.titulo, porId.get(canvas.asignatura) || null);
    const separadas = new Set(canvas.noUnirCon || []);
    const casan = delExcel.filter((excel) => excel.asignatura === canvas.asignatura && fechas.includes(excel.fecha)
      && !separadas.has(excel.id) && titulosEquivalentes(titulo, excel.titulo)).map((excel) => excel.id);
    candidatos.set(canvas.id, casan);
    for (const id of casan) canvasPorExcel.set(id, [...(canvasPorExcel.get(id) || []), canvas.id]);
  }
  const uniones = new Map();
  let ambiguas = 0;
  for (const [canvasId, casan] of candidatos) {
    if (casan.length === 0) continue;
    if (casan.length === 1 && canvasPorExcel.get(casan[0]).length === 1) uniones.set(canvasId, casan[0]);
    else ambiguas++;
  }
  return { uniones, ambiguas };
}

// Recibe una tarea; devuelve true si es una de Canvas unida a una del Excel (no se enseña sola).
function estaUnidaAlExcel(tarea) {
  return tarea.origen === FUENTE_CANVAS && Boolean(tarea.unidaA);
}

/* ----- Guardar las uniones ----- */

// Recalcula las uniones con los datos guardados y apunta en cada tarea de Canvas su unidaA (o lo quita), campo a
// campo y solo si cambia: dos dispositivos calculan lo mismo y escriben lo mismo. Devuelve cuántas uniones hay.
async function guardarUnionesCanvas() {
  const [tareas, asignaturas, ajustes] = await Promise.all([store.list(COLECCION_TAREAS), store.list(COLECCION_ASIGNATURAS), leerAjustes()]);
  const fantasmas = new Set(Array.isArray(ajustes[AJUSTE_CANVAS_FANTASMAS]) ? ajustes[AJUSTE_CANVAS_FANTASMAS] : []);
  const { uniones } = calcularUnionesCanvas(tareas, asignaturas, fantasmas);
  await ejecutarEnLote(async () => {
    for (const tarea of tareas.filter((candidata) => candidata.origen === FUENTE_CANVAS)) {
      const unidaA = uniones.get(tarea.id) || null;
      if ((tarea.unidaA || null) !== unidaA) await store.update(COLECCION_TAREAS, tarea.id, { unidaA });
    }
  });
  return uniones.size;
}

// Recibe el id de una tarea del Excel; la separa de su pareja de Canvas (y apunta que no se vuelvan a unir).
// Devuelve lo necesario para deshacerlo ([{ id, noUnirCon }] con lo que tenía antes) o [] si no estaba unida.
async function separarDeCanvas(excelId) {
  const unidas = await tareasUnidasA(excelId);
  await ejecutarEnLote(async () => {
    for (const canvas of unidas) {
      await store.update(COLECCION_TAREAS, canvas.id, { unidaA: null, noUnirCon: [...new Set([...(canvas.noUnirCon || []), excelId])] });
    }
  });
  return unidas.map((canvas) => ({ id: canvas.id, noUnirCon: canvas.noUnirCon || null }));
}

// Recibe el id de la del Excel y lo que devolvió separarDeCanvas; las vuelve a unir como estaban.
async function deshacerSepararDeCanvas(excelId, registro) {
  await ejecutarEnLote(async () => {
    for (const { id, noUnirCon } of registro) await store.update(COLECCION_TAREAS, id, { unidaA: excelId, noUnirCon });
  });
}

/* ----- Interfaz ----- */

// Ids de las tareas del Excel que tienen pareja en Canvas (se rellena al leer los datos para pintar; solo para el chip)
let idsConParejaEnCanvas = new Set();

// Recibe los datos para pintar (ya sin las descartadas); aparta las tareas de Canvas unidas a una del Excel, como las
// descartadas: no salen en listas, foco, calendario ni estadísticas. Quedan en datos.tareasUnidas.
function apartarUnidas(datos) {
  const unidas = datos.tasks.filter(estaUnidaAlExcel);
  const ids = new Set(unidas.map((tarea) => tarea.id));
  idsConParejaEnCanvas = new Set(unidas.map((tarea) => tarea.unidaA));
  return {
    ...datos,
    tasks: datos.tasks.filter((tarea) => !ids.has(tarea.id)),
    tareasUnidas: unidas,
    notas: datos.notas.filter((nota) => !ids.has(nota.tareaId)),
    cambiosFuentes: datos.cambiosFuentes.filter((cambio) => !ids.has(cambio.tareaId))
  };
}

// Recibe una tarea; devuelve el chip «También en Canvas» y «Separar» si tiene pareja en Canvas (o '').
function htmlParejaEnCanvas(tarea) {
  if (!idsConParejaEnCanvas.has(tarea.id)) return '';
  return `<span class="chip">${TEXTO_TAMBIEN_EN_CANVAS}</span>`;
}

// Recibe una tarea y los datos ya preparados (con datos.tareasUnidas, de apartarUnidas); devuelve sus marcas en el
// resumen .md: «También en Canvas» si tiene pareja en Canvas, como en la lista (o []).
function marcasDeEstudiosEnResumen(tarea, datos) {
  return (datos.tareasUnidas || []).some((unida) => unida.unidaA === tarea.id) ? [TEXTO_TAMBIEN_EN_CANVAS] : [];
}

// Recibe una tarea; devuelve el botón «Separar de Canvas» si tiene pareja en Canvas (o '').
function htmlBotonSepararDeCanvas(tarea) {
  if (!idsConParejaEnCanvas.has(tarea.id)) return '';
  const titulo = escaparHTML(tarea.titulo);
  return `<button type="button" class="boton" data-accion="separar-de-canvas" data-tarea="${escaparHTML(tarea.id)}"
    aria-label="Separar «${titulo}» de su entrega de Canvas (no son la misma)">Separar de Canvas</button>`;
}

// Recibe las tareas (todas, también descartadas y unidas), las asignaturas y los ajustes; devuelve la línea naranja
// «N entregas de Canvas podrían ser la misma que más de una del Excel: no se han unido» (o '').
function htmlAvisoUnionesAmbiguas(tareas, asignaturas, ajustes) {
  const fantasmas = new Set(Array.isArray(ajustes[AJUSTE_CANVAS_FANTASMAS]) ? ajustes[AJUSTE_CANVAS_FANTASMAS] : []);
  const { ambiguas } = calcularUnionesCanvas(tareas, asignaturas, fantasmas);
  if (ambiguas === 0) return '';
  const texto = ambiguas === 1
    ? '1 entrega de Canvas podría ser la misma que más de una tarea del Excel (o al revés): no se ha unido.'
    : `${ambiguas} entregas de Canvas podrían ser la misma que más de una tarea del Excel (o al revés): no se han unido.`;
  return `<p class="estado-canvas-aviso" id="uniones-ambiguas">${ICONO_AVISO}${escaparHTML(texto)}</p>`;
}

// «Separar de Canvas»: la separa al momento y ofrece «Deshacer».
async function separarDeCanvasDesdeBoton(boton) {
  const excelId = boton.dataset.tarea;
  const registro = await separarDeCanvas(excelId);
  if (registro.length === 0) return;
  mostrarNotificacion('Separada de su entrega de Canvas: ahora se ven las dos y no se volverán a unir.', {
    texto: 'Deshacer',
    alPulsar: async () => {
      await deshacerSepararDeCanvas(excelId, registro);
      mostrarNotificacion('Vuelven a verse como una sola.');
    }
  });
}

registrarAcciones({
  'separar-de-canvas': separarDeCanvasDesdeBoton
});

// Recibe los datos (con las tareas); devuelve Map id de la tarea del Excel → { parejaEnCanvas } para su evento en el
// calendario «Panel de tareas». Si su pareja sigue en Canvas, su evento ya está en tu calendario de Canvas. Cuentan
// también las hechas o descartadas (el calendario de Canvas las sigue enseñando).
function parejasEnCanvasParaElCalendario({ tasks = [] }) {
  return new Map(tasks.filter((tarea) => estaUnidaAlExcel(tarea) && !tarea.yaNoEstaEnFuente)
    .map((tarea) => [tarea.unidaA, { parejaEnCanvas: tarea.idFuente || tarea.id }]));
}
