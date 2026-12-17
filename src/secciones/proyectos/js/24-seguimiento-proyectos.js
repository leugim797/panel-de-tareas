/* =====================================================================
   SEGUIMIENTO DE PROYECTOS: inactividad, metas, pasos por semana,
   revisión semanal y editar o borrar entradas del diario.
   Aquí no hay nada de interfaz: solo reglas sobre los datos.
   ===================================================================== */
const COLECCION_METAS = 'metas';
// Días de inactividad, semanas de la gráfica y día de la revisión: en Ajustes (06-ajustes.js)
const TIPO_ENTRADA_REVISION = 'revision';  // Entrada del diario general que guarda una revisión semanal
// Títulos de las tres partes de una revisión semanal (así se guardan en el texto del diario)
const PARTES_REVISION = [
  { campo: 'avanzado', titulo: '¿Qué he avanzado?' },
  { campo: 'bloquea', titulo: '¿Qué me bloquea?' },
  { campo: 'prioridad', titulo: 'Prioridad de la próxima semana' }
];

/* ----- Inactividad ----- */

// Recibe un proyecto y hoy; devuelve cuántos días lleva sin actividad.
function diasSinActividad(proyecto, hoy) {
  return contarDiasEntre(proyecto.ultimaActividad || proyecto.creado || hoy, hoy);
}

// Recibe un proyecto y hoy; devuelve true si está En curso y lleva N días o más sin actividad (14 por defecto, en Ajustes).
function estaInactivo(proyecto, hoy) {
  return proyecto.estado === ESTADO_EN_CURSO && diasSinActividad(proyecto, hoy) >= valorAjuste('diasInactividad');
}

// Recibe los proyectos y hoy; devuelve los inactivos, del que lleva más tiempo parado al que menos.
function listarProyectosInactivos(proyectos, hoy) {
  return proyectos
    .filter((proyecto) => estaInactivo(proyecto, hoy))
    .sort((a, b) => diasSinActividad(b, hoy) - diasSinActividad(a, hoy));
}

// Recibe el id de un proyecto y hoy; «Retomar» cuenta como actividad (el aviso desaparece 14 días).
// Devuelve el siguiente paso pendiente, para llevar allí el foco (o null).
async function retomarProyecto(proyectoId, hoy = obtenerHoy()) {
  await apuntarActividad(proyectoId, hoy);
  return siguientePaso(pasosDelProyecto(await store.list(COLECCION_PASOS), proyectoId));
}

/* ----- Metas ----- */

// Recibe { texto, proyectoIds, pasoIds } y devuelve la lista de errores (vacía si todo está bien).
function validarMeta({ texto }) {
  return String(texto || '').trim() ? [] : [{ campo: 'texto', mensaje: 'Escribe la meta.' }];
}

// Recibe { texto, proyectoIds, pasoIds }; guarda una meta nueva y la devuelve.
async function crearMeta(datos) {
  const errores = validarMeta(datos);
  if (errores.length > 0) throw crearErrorDeValidacion(errores);
  const meta = { id: crearIdUnico(), texto: datos.texto.trim(), proyectoIds: datos.proyectoIds || [], pasoIds: datos.pasoIds || [] };
  await store.set(COLECCION_METAS, meta.id, meta);
  return meta;
}

// Recibe el id de una meta y { texto, proyectoIds, pasoIds }; guarda los cambios.
async function editarMeta(metaId, datos) {
  const meta = await store.get(COLECCION_METAS, metaId);
  if (!meta) return null;
  const errores = validarMeta(datos);
  if (errores.length > 0) throw crearErrorDeValidacion(errores);
  const editada = { ...meta, texto: datos.texto.trim(), proyectoIds: datos.proyectoIds || [], pasoIds: datos.pasoIds || [] };
  await store.set(COLECCION_METAS, metaId, editada);
  return editada;
}

// Recibe una meta, los proyectos y los pasos; devuelve su avance calculado solo:
// { porcentaje, texto, detalle }. Manda lo más concreto: pasos vinculados, luego un proyecto,
// luego varios proyectos (cuántos terminados y cuál va más avanzado).
function calcularAvanceMeta(meta, proyectos, pasos) {
  const pasoIds = meta.pasoIds || [];
  const proyectoIds = meta.proyectoIds || [];
  // Los pasos descartados (o borrados) no cuentan
  const pasosVinculados = pasos.filter((paso) => pasoIds.includes(paso.id) && !paso.descartado);
  const proyectosVinculados = proyectos.filter((proyecto) => proyectoIds.includes(proyecto.id));
  if (pasosVinculados.length > 0) {
    const avance = calcularAvance(pasosVinculados);
    const detalle = pasosVinculados.length === 1 ? `Paso «${pasosVinculados[0].texto}»` : `${pasosVinculados.length} pasos vinculados`;
    return { porcentaje: avance.porcentaje, texto: `${avance.hechos} de ${avance.total} ${avance.total === 1 ? 'paso' : 'pasos'}`, detalle };
  }
  if (proyectosVinculados.length === 1) {
    const proyecto = proyectosVinculados[0];
    const avance = calcularAvance(pasosDelProyecto(pasos, proyecto.id));
    return { porcentaje: avance.porcentaje, texto: `${avance.porcentaje} %`, detalle: `Avance del proyecto «${proyecto.nombre}»` };
  }
  if (proyectosVinculados.length > 1) {
    const terminados = proyectosVinculados.filter((proyecto) => proyecto.estado === ESTADO_TERMINADO).length;
    const conAvance = proyectosVinculados.map((proyecto) => ({ proyecto, avance: calcularAvance(pasosDelProyecto(pasos, proyecto.id)) }));
    const masAvanzado = conAvance.sort((a, b) => b.avance.porcentaje - a.avance.porcentaje)[0];
    return {
      porcentaje: Math.round((terminados / proyectosVinculados.length) * PORCENTAJE_COMPLETO),
      texto: `${terminados} de ${proyectosVinculados.length} terminados`,
      detalle: `El más avanzado: «${masAvanzado.proyecto.nombre}» (${masAvanzado.avance.porcentaje} %)`
    };
  }
  return { porcentaje: 0, texto: 'Sin vincular', detalle: 'Vincúlala a un proyecto o a unos pasos para que calcule su avance.' };
}

/* ----- Pasos completados por semana ----- */

// Recibe los pasos, hoy, cuántas semanas y un proyecto (o null para todos); devuelve
// [{ lunes, cantidad }] de la más antigua a la actual, con los pasos hechos cada semana.
// Los pasos descartados no cuentan.
function contarPasosPorSemana(pasos, hoy, numeroDeSemanas = valorAjuste('semanasGraficaPasos'), proyectoId = null) {
  const lunesActual = calcularSemana(hoy)[0];
  const hechos = pasos.filter((paso) => paso.hecho && paso.fechaHecho && !paso.descartado
    && (!proyectoId || paso.proyectoId === proyectoId));
  return Array.from({ length: numeroDeSemanas }, (_, indice) => {
    const lunes = sumarDias(lunesActual, -DIAS_POR_SEMANA * (numeroDeSemanas - 1 - indice));
    const domingo = sumarDias(lunes, DIAS_POR_SEMANA - 1);
    return { lunes, cantidad: hechos.filter((paso) => paso.fechaHecho >= lunes && paso.fechaHecho <= domingo).length };
  });
}

/* ----- Revisión semanal ----- */

// Recibe los pasos, los proyectos y una semana (7 fechas); devuelve los pasos hechos esa semana
// agrupados por proyecto: [{ proyecto, pasos }].
function pasosHechosEnSemana(pasos, proyectos, semana) {
  const [lunes, domingo] = [semana[0], semana[POSICION_DOMINGO]];
  const hechos = pasos.filter((paso) => paso.hecho && !paso.descartado && paso.fechaHecho >= lunes && paso.fechaHecho <= domingo);
  return ordenarPorNombre(proyectos)
    .map((proyecto) => ({ proyecto, pasos: hechos.filter((paso) => paso.proyectoId === proyecto.id) }))
    .filter((grupo) => grupo.pasos.length > 0);
}

// Recibe los pasos hechos agrupados por proyecto; devuelve el borrador de «¿Qué he avanzado?»
// («Panel de tareas: diseñar Hoy; diseñar Estudios.»), una línea por proyecto.
function generarBorradorRevision(grupos) {
  if (grupos.length === 0) return '';
  return grupos.map(({ proyecto, pasos }) => `${proyecto.nombre}: ${pasos.map((paso) => paso.texto).join('; ')}.`).join('\n');
}

// Recibe los pasos hechos agrupados; devuelve el resumen «Esta semana: 3 pasos completados en 2 proyectos.»
function resumirSemanaDeProyectos(grupos) {
  const pasos = grupos.reduce((total, grupo) => total + grupo.pasos.length, 0);
  if (pasos === 0) return 'Esta semana aún no has completado pasos.';
  return `Esta semana: ${pasos} ${pasos === 1 ? 'paso completado' : 'pasos completados'} en ${grupos.length} ${grupos.length === 1 ? 'proyecto' : 'proyectos'}.`;
}

// Recibe { avanzado, bloquea, prioridad } y devuelve el texto de la entrada del diario general.
// Las partes vacías no se escriben.
function componerTextoRevision(respuestas) {
  return PARTES_REVISION
    .filter(({ campo }) => String(respuestas[campo] || '').trim())
    .map(({ campo, titulo }) => `${titulo}\n${String(respuestas[campo]).trim()}`)
    .join('\n\n');
}

// Recibe las entradas del diario y una semana; devuelve la revisión guardada esa semana (o null).
function revisionDeLaSemana(entradas, semana) {
  return entradas.find((entrada) => entrada.tipo === TIPO_ENTRADA_REVISION
    && entrada.fecha >= semana[0] && entrada.fecha <= semana[POSICION_DOMINGO]) || null;
}

// Recibe todas las entradas y devuelve las revisiones semanales, de la más reciente a la más antigua.
function listarRevisiones(entradas) {
  return entradas.filter((entrada) => entrada.tipo === TIPO_ENTRADA_REVISION).sort((a, b) => b.fecha.localeCompare(a.fecha));
}

// Recibe las respuestas { avanzado, bloquea, prioridad } y hoy; guarda la revisión en el diario general.
async function guardarRevisionSemanal(respuestas, hoy = obtenerHoy()) {
  const texto = componerTextoRevision(respuestas);
  if (!texto) throw new Error('Escribe al menos una de las tres partes.');
  const entrada = { id: crearIdUnico(), proyectoId: null, fecha: hoy, texto, tipo: TIPO_ENTRADA_REVISION };
  await store.set(COLECCION_DIARIO, entrada.id, entrada);
  return entrada;
}

/* ----- Diario: editar y borrar entradas ----- */

// Recibe el id de una entrada y { texto, fecha }; guarda los cambios (conserva proyecto y tipo).
async function editarEntradaDiario(entradaId, { texto, fecha }) {
  const entrada = await store.get(COLECCION_DIARIO, entradaId);
  const limpio = String(texto).trim();
  if (!entrada) return null;
  if (!limpio) throw crearErrorDeValidacion([{ campo: 'texto', mensaje: 'La entrada no puede quedar vacía.' }]);
  const editada = { ...entrada, texto: limpio, fecha: fecha || entrada.fecha };
  await store.set(COLECCION_DIARIO, entradaId, editada);
  return editada;
}

// Recibe el id de una entrada y la borra. Devuelve la entrada borrada, para poder deshacerlo.
async function borrarEntradaDiario(entradaId) {
  const entrada = await store.get(COLECCION_DIARIO, entradaId);
  if (entrada) await store.remove(COLECCION_DIARIO, entradaId);
  return entrada;
}

// Recibe una entrada borrada y la vuelve a guardar tal cual («Deshacer»).
async function restaurarEntradaDiario(entrada) {
  await store.set(COLECCION_DIARIO, entrada.id, entrada);
}
