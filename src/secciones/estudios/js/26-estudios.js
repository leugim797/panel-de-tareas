/* =====================================================================
   ESTUDIOS: asignaturas, notas, planes de repaso, «Cumplir a tiempo»
   y resúmenes. Aquí no hay nada de interfaz: solo reglas sobre los datos.
   Las tareas de Estudios son las del almacén único con categoría «estudios».
   ===================================================================== */
const COLECCION_ASIGNATURAS = 'asignaturas';
const COLECCION_NOTAS = 'notas';
// Las notas se guardan en décimas; DECIMAS_POR_PUNTO, leerNota y formatearNota están en el núcleo (06-ajustes.js)
const TIPO_ENTREGA = 'entrega';
// Nota de aprobado, próximos días, exámenes, examen cerca y semanas de «Cumplir a tiempo»: en Ajustes (06-ajustes.js)
const TIPOS_EN_ENTREGAS = [TIPO_POR_DEFECTO, TIPO_ENTREGA, TIPO_EXAMEN];  // «Entregas por semana»: el evento no entra
const SEMANAS_ENTREGAS_ANTES = 2;          // «Entregas por semana»: 2 semanas antes…
const SEMANAS_ENTREGAS_DESPUES = 2;        // …la actual y 2 después
// Filtros de la lista de tareas de Estudios
const FILTROS_TAREAS_ESTUDIOS = [
  { id: 'pendientes', nombre: 'Pendientes' },
  { id: 'vencidas', nombre: 'Vencidas' },
  { id: 'evaluables', nombre: 'Solo evaluables' }
];
const FILTRO_ESTUDIOS_INICIAL = 'pendientes';
// Tarjeta «Hechas»: cómo se ordena. El elegido se recuerda en este dispositivo (leerPreferenciaDeDispositivo)
const ORDENES_HECHAS = [
  { id: 'asignatura', nombre: 'Por asignatura' },
  { id: 'fecha', nombre: 'Por fecha' }
];
const ORDEN_HECHAS_INICIAL = 'asignatura';
const PREFERENCIA_ORDEN_HECHAS = 'ordenHechas';
// Origen de una tarea para enseñar en su fila (no depende solo del color: es un texto)
const ORIGENES_TAREA = { mia: 'Mía', excel: 'Excel', canvas: 'Canvas' };
const NOMBRES_FUENTE = { excel: 'el Excel', canvas: 'Canvas' };

/* ----- Tareas de Estudios ----- */

// Recibe todas las tareas y devuelve solo las de Estudios.
function tareasDeEstudios(tareas) {
  return tareas.filter((tarea) => tarea.categoria === CATEGORIA_ESTUDIOS);
}

// Recibe tareas y el id de una asignatura (o null); devuelve solo las de esa asignatura (o todas).
function filtrarPorAsignatura(tareas, asignaturaId) {
  return asignaturaId ? tareas.filter((tarea) => tarea.asignatura === asignaturaId) : tareas;
}

// Recibe una tarea y hoy; devuelve true si tiene fecha pasada y sigue sin hacer. Una por confirmar no: aún no se sabe
// si la hiciste (si respondes «No», sí queda vencida).
function estaVencidaSinPorConfirmar(tarea, hoy) {
  return estaVencida(tarea, hoy) && !estaPorConfirmar(tarea, hoy);
}

// Recibe tareas de Estudios y devuelve solo las hechas, la más reciente primero (las sin fecha de hecha, al final).
function ordenarHechasPorFecha(tareas) {
  return tareas.filter((tarea) => tarea.hecha).sort((a, b) => (b.fechaHecha || '').localeCompare(a.fechaHecha || ''));
}

// Recibe tareas de Estudios y las asignaturas; devuelve las hechas en grupos [{ nombre, tareas }]: uno por asignatura,
// en el orden de las asignaturas, y al final «Sin asignatura». Dentro de cada grupo, la más reciente primero.
function agruparHechasPorAsignatura(tareas, asignaturas) {
  const hechas = ordenarHechasPorFecha(tareas);
  const grupos = asignaturas.map((asignatura) => ({ nombre: asignatura.nombre, tareas: hechas.filter((tarea) => tarea.asignatura === asignatura.id) }));
  const conocidas = new Set(asignaturas.map((asignatura) => asignatura.id));
  grupos.push({ nombre: 'Sin asignatura', tareas: hechas.filter((tarea) => !conocidas.has(tarea.asignatura)) });
  return grupos.filter((grupo) => grupo.tareas.length > 0);
}

// Recibe tareas de Estudios, un filtro ('pendientes' | 'vencidas' | 'evaluables') y hoy;
// devuelve las que pasan el filtro, ordenadas por fecha (las hechas no están: van en su tarjeta «Hechas»).
function filtrarTareasEstudios(tareas, filtro, hoy) {
  const pendientes = ordenarPendientes(tareas);
  if (filtro === 'vencidas') return pendientes.filter((tarea) => estaVencidaSinPorConfirmar(tarea, hoy));
  if (filtro === 'evaluables') return pendientes.filter((tarea) => tarea.evaluable);
  return pendientes;
}

// Recibe una tarea y devuelve el texto de su origen: «Mía», «Excel», «Prácticas del Excel», «Canvas»,
// «Pendiente de apuntar», «Apuntada, en espera» o «Ya no está en el Excel / en Canvas».
function describirOrigen(tarea) {
  if (tarea.yaNoEstaEnFuente) return `Ya no está en ${NOMBRES_FUENTE[tarea.origen] || 'la fuente'}`;
  if (esPractica(tarea)) return 'Prácticas del Excel';
  if (tarea.origen === ORIGEN_PROPIA && tarea.apuntadaEl) return 'Apuntada, en espera';
  if (tarea.origen === ORIGEN_PROPIA && tarea.pendienteDeApuntar) return 'Pendiente de apuntar';
  return ORIGENES_TAREA[tarea.origen] || ORIGENES_TAREA.mia;
}

// Recibe el id de una tarea y los cambios de Estudios { titulo, asignatura, tipo, fecha, evaluable };
// los valida y los guarda. Devuelve la tarea editada (o lanza un Error con «error.errores»).
async function editarTareaEstudios(tareaId, cambios) {
  const tarea = await store.get(COLECCION_TAREAS, tareaId);
  if (!tarea) return null;
  const errores = validarDatosTarea({ ...tarea, ...cambios });
  if (errores.length > 0) throw crearErrorDeValidacion(errores);
  const editada = { ...tarea, titulo: cambios.titulo.trim(), tipo: cambios.tipo, evaluable: Boolean(cambios.evaluable) };
  if (cambios.asignatura) editada.asignatura = cambios.asignatura;
  else delete editada.asignatura;
  if (cambios.fecha) editada.fecha = cambios.fecha;
  else delete editada.fecha;
  await store.set(COLECCION_TAREAS, tareaId, editada);
  return editada;
}

/* ----- Asignaturas ----- */

// Recibe las asignaturas y un id; devuelve su nombre corto (o '' si no hay asignatura).
function nombreAsignatura(asignaturas, asignaturaId) {
  const asignatura = asignaturas.find((candidata) => candidata.id === asignaturaId);
  return asignatura ? asignatura.nombre : '';
}

// Recibe las asignaturas y una tarea; devuelve la etiqueta de asignatura que se enseña: su nombre o, mientras no tenga
// asignatura, el nombre con que vino del Excel o de Canvas (asignaturaEnFuente), o ''. Solo es lo que se ve: la
// asignatura guardada no cambia (la tarea sigue «sin asignatura» hasta que se asigne).
function etiquetaAsignatura(asignaturas, tarea) {
  return nombreAsignatura(asignaturas, tarea.asignatura) || tarea.asignaturaEnFuente || '';
}

// Recibe una asignatura, sus tareas de Estudios, sus notas y hoy; devuelve el resumen de su tarjeta:
// { hechas, total, pendientes, porcentaje, proxima (tarea o null), media (décimas o null) }.
// Las «por confirmar» no son pendientes: aún no se sabe si las hiciste (se responden en Hoy).
function resumirAsignatura(tareas, notas, hoy) {
  const hechas = tareas.filter((tarea) => tarea.hecha).length;
  const pendientes = ordenarPendientes(tareas).filter((tarea) => !estaPorConfirmar(tarea, hoy));
  return {
    hechas,
    total: tareas.length,
    pendientes: pendientes.length,
    porcentaje: tareas.length ? Math.round((hechas / tareas.length) * PORCENTAJE_COMPLETO) : 0,
    // La próxima: la primera pendiente con fecha (si hay vencidas, la vencida más antigua)
    proxima: pendientes.find((tarea) => tarea.fecha) || null,
    media: calcularMedia(notas)
  };
}

/* ----- Notas (en décimas: 75 = 7,5) ----- */

// Recibe notas y devuelve la media en décimas (redondeada), o null si no hay ninguna. Sin pesos.
function calcularMedia(notas) {
  if (notas.length === 0) return null;
  const suma = notas.reduce((total, nota) => total + nota.notaDecimas, 0);
  return Math.round(suma / notas.length);
}

// Recibe décimas y devuelve true si la nota está por debajo de la de aprobado (5,0 por defecto; se cambia en Ajustes).
function estaPorDebajoDelAprobado(decimas) {
  return decimas < valorAjuste('notaAprobado');
}

// Recibe el id de una tarea evaluable, la nota en décimas y hoy; la guarda (una sola nota por tarea).
async function guardarNotaDeTarea(tareaId, decimas, hoy = obtenerHoy()) {
  const tarea = await store.get(COLECCION_TAREAS, tareaId);
  if (!tarea || !tarea.evaluable) throw new Error('Solo las tareas evaluables llevan nota.');
  if (!Number.isInteger(decimas) || decimas < 0 || decimas > NOTA_MAXIMA_DECIMAS) throw new Error('La nota va de 0 a 10.');
  const existente = (await store.list(COLECCION_NOTAS)).find((nota) => nota.tareaId === tareaId);
  const nota = { id: existente ? existente.id : crearIdUnico(), tareaId, asignaturaId: tarea.asignatura || null, notaDecimas: decimas, fecha: existente ? existente.fecha : hoy };
  await store.set(COLECCION_NOTAS, nota.id, nota);
  return nota;
}

// Recibe el id de una tarea y le quita la nota (si tenía).
async function quitarNota(tareaId) {
  const existente = (await store.list(COLECCION_NOTAS)).find((nota) => nota.tareaId === tareaId);
  if (existente) await store.remove(COLECCION_NOTAS, existente.id);
}

// Recibe tareas de Estudios, todas las notas y hoy; devuelve las filas del registro de notas:
// las tareas evaluables que ya tienen nota o que ya podrían tenerla (hechas o con la fecha pasada),
// de la más reciente a la más antigua: [{ tarea, nota (o null) }].
function filasRegistroNotas(tareas, notas, hoy) {
  const notaPorTarea = Object.fromEntries(notas.map((nota) => [nota.tareaId, nota]));  // tareaId → nota
  return tareas
    .filter((tarea) => tarea.evaluable && !tarea.serieId)
    .filter((tarea) => notaPorTarea[tarea.id] || tarea.hecha || (tarea.fecha && tarea.fecha <= hoy))
    .sort((a, b) => (b.fecha || '').localeCompare(a.fecha || ''))
    .map((tarea) => ({ tarea, nota: notaPorTarea[tarea.id] || null }));
}

/* ----- Exámenes y plan de repaso ----- */

// Recibe tareas de Estudios y hoy; devuelve los exámenes pendientes de hoy a dentro de N días (Ajustes), por fecha.
function examenesProximos(tareas, hoy, dias = valorAjuste('diasExamenes')) {
  const limite = sumarDias(hoy, dias);
  return ordenarPendientes(tareas).filter((tarea) => tarea.tipo === TIPO_EXAMEN && tarea.fecha && tarea.fecha >= hoy && tarea.fecha <= limite);
}

// Recibe un examen y hoy; devuelve true si faltan «diasExamenCerca» días o menos (se marca en naranja).
function estaCercaElExamen(examen, hoy) {
  return contarDiasEntre(hoy, examen.fecha) <= valorAjuste('diasExamenCerca');
}

// Recibe una tarea y una función que cambia su plan de repaso; guarda el resultado.
async function cambiarPlanRepaso(tareaId, cambiar) {
  const tarea = await store.get(COLECCION_TAREAS, tareaId);
  if (!tarea) return null;
  const actualizada = { ...tarea, planRepaso: cambiar(tarea.planRepaso || []) };
  await store.set(COLECCION_TAREAS, tareaId, actualizada);
  return actualizada;
}

// Recibe el id de un examen y le crea un plan de repaso vacío (si no lo tenía).
async function crearPlanRepaso(tareaId) {
  return cambiarPlanRepaso(tareaId, (plan) => plan);
}

// Recibe el id de un examen y el texto de un tema; lo añade a su plan de repaso.
async function anadirTemaRepaso(tareaId, texto) {
  const limpio = String(texto).trim();
  if (!limpio) throw new Error('Escribe el tema.');
  return cambiarPlanRepaso(tareaId, (plan) => [...plan, { id: crearIdUnico(), texto: limpio, hecho: false }]);
}

// Recibe el id de un examen y el de un tema; lo marca o desmarca.
async function alternarTemaRepaso(tareaId, temaId) {
  return cambiarPlanRepaso(tareaId, (plan) => plan.map((tema) => (tema.id === temaId ? { ...tema, hecho: !tema.hecho } : tema)));
}

// Recibe el id de un examen y el de un tema; lo quita del plan.
async function quitarTemaRepaso(tareaId, temaId) {
  return cambiarPlanRepaso(tareaId, (plan) => plan.filter((tema) => tema.id !== temaId));
}

/* ----- Próximos días ----- */

// Recibe tareas de Estudios y hoy; devuelve los N días (Ajustes) desde hoy con sus pendientes: [{ fecha, tareas }].
function calcularDiasEstudios(tareas, hoy, numeroDeDias = valorAjuste('diasProximosEstudios')) {
  const pendientes = ordenarPendientes(tareas);
  return Array.from({ length: numeroDeDias }, (_, indice) => {
    const fecha = sumarDias(hoy, indice);
    return { fecha, tareas: pendientes.filter((tarea) => tarea.fecha === fecha) };
  });
}

/* ----- Cumplir a tiempo (solo evaluables de Estudios con fecha) ----- */

// Recibe una tarea; devuelve true si es evaluable, con fecha y está hecha pero sin fecha de hecha (I-18): no se puede
// saber si fue a tiempo, así que no cuenta en «Cumplir a tiempo».
function esHechaSinFechaDeHecha(tarea) {
  return Boolean(tarea.evaluable && tarea.fecha && tarea.hecha && !tarea.fechaHecha);
}

// Recibe una tarea y hoy; devuelve 'a-tiempo', 'con-retraso', 'vencida' o null (aún no cuenta, o no se sabe).
// Una por confirmar no cuenta hasta que respondas: «Sí» la deja a tiempo; «No», vencida.
function estadoCumplimiento(tarea, hoy) {
  if (!tarea.evaluable || !tarea.fecha || estaPorConfirmar(tarea, hoy)) return null;
  if (tarea.hecha) {
    if (!tarea.fechaHecha) return null;  // Sin fecha de hecha no se sabe si fue a tiempo: no cuenta
    return tarea.fechaHecha <= tarea.fecha ? 'a-tiempo' : 'con-retraso';
  }
  return tarea.fecha < hoy ? 'vencida' : null;  // Las que aún no han llegado no cuentan
}

// Recibe tareas de Estudios y hoy; devuelve { aTiempo, conRetraso, vencidas, total, porcentaje }.
// porcentaje es null si aún no hay ninguna que cuente.
function calcularCumplirATiempo(tareas, hoy) {
  const estados = tareas.map((tarea) => estadoCumplimiento(tarea, hoy)).filter(Boolean);
  const contar = (estado) => estados.filter((candidato) => candidato === estado).length;
  const aTiempo = contar('a-tiempo');
  return {
    aTiempo,
    conRetraso: contar('con-retraso'),
    vencidas: contar('vencida'),
    total: estados.length,
    porcentaje: estados.length ? Math.round((aTiempo / estados.length) * PORCENTAJE_COMPLETO) : null
  };
}

// Recibe tareas de Estudios, hoy y cuántas semanas; devuelve lo mismo que calcularCumplirATiempo pero solo con las
// tareas cuya fecha cae en las semanas de la gráfica (del lunes de la primera al domingo de la actual): la cifra
// grande y la gráfica hablan del mismo periodo.
function calcularCumplirDeLasSemanas(tareas, hoy, numeroDeSemanas = valorAjuste('semanasCumplirATiempo')) {
  const lunes = lunesDeCumplir(hoy, numeroDeSemanas);
  const enLaVentana = tareas.filter((tarea) => lunes.some((lunesDeSemana) => estaEnLaSemana(tarea.fecha, lunesDeSemana)));
  return calcularCumplirATiempo(enLaVentana, hoy);
}

// Recibe una fecha (o nada) y el lunes de una semana; devuelve true si la fecha cae en esa semana (de lunes a domingo).
function estaEnLaSemana(fecha, lunes) {
  return Boolean(fecha) && fecha >= lunes && fecha <= sumarDias(lunes, POSICION_DOMINGO);
}

// Recibe hoy y cuántas semanas; devuelve los lunes de «Cumplir a tiempo», de la más antigua a la actual.
function lunesDeCumplir(hoy, numeroDeSemanas = valorAjuste('semanasCumplirATiempo')) {
  const lunesActual = calcularSemana(hoy)[0];
  return Array.from({ length: numeroDeSemanas }, (_, indice) => sumarDias(lunesActual, -DIAS_POR_SEMANA * (numeroDeSemanas - 1 - indice)));
}

// Recibe tareas de Estudios, hoy y cuántas semanas; devuelve [{ lunes, porcentaje }] de la más antigua a la
// actual, agrupando por la semana de la fecha límite (porcentaje null si esa semana no tiene ninguna que cuente).
function calcularCumplirPorSemana(tareas, hoy, numeroDeSemanas = valorAjuste('semanasCumplirATiempo')) {
  return lunesDeCumplir(hoy, numeroDeSemanas).map((lunes) => ({
    lunes, porcentaje: calcularCumplirATiempo(tareas.filter((tarea) => estaEnLaSemana(tarea.fecha, lunes)), hoy).porcentaje
  }));
}

// Recibe tareas de Estudios, el lunes de una semana y hoy; devuelve qué cuenta su barra de «Cumplir a tiempo» (M-09):
// { porcentaje, porEstado: { 'a-tiempo': [], 'con-retraso': [], vencida: [], 'aun-no-cuenta': [] }, sinFechaDeHecha: [], porConfirmar: [], noEvaluables }.
// Usa las mismas reglas que la barra (estadoCumplimiento): las evaluables con fecha esa semana, por su estado;
// 'aun-no-cuenta' son las que aún no han llegado; sinFechaDeHecha, las hechas sin fecha de hecha, y porConfirmar, las que esperan tu respuesta en Hoy (no cuentan). noEvaluables: cuántas no evaluables tienen fecha esa semana.
function detalleCumplirDeLaSemana(tareas, lunes, hoy) {
  const deLaSemana = tareas.filter((tarea) => estaEnLaSemana(tarea.fecha, lunes));
  const porEstado = { 'a-tiempo': [], 'con-retraso': [], vencida: [], 'aun-no-cuenta': [] };
  const sinFechaDeHecha = [];
  const porConfirmar = [];
  for (const tarea of ordenarPorFechaYTitulo(deLaSemana.filter((candidata) => candidata.evaluable))) {
    if (estaPorConfirmar(tarea, hoy)) porConfirmar.push(tarea);
    else if (esHechaSinFechaDeHecha(tarea)) sinFechaDeHecha.push(tarea);
    else porEstado[estadoCumplimiento(tarea, hoy) || 'aun-no-cuenta'].push(tarea);
  }
  return { porcentaje: calcularCumplirATiempo(deLaSemana, hoy).porcentaje, porEstado, sinFechaDeHecha, porConfirmar, noEvaluables: deLaSemana.filter((tarea) => !tarea.evaluable).length };
}

// Recibe el id de un tipo de tarea; devuelve su nombre para mostrar (el del primer tipo si no lo conoce).
function nombreDeTipo(idTipo) {
  return (TIPOS_TAREA.find((candidato) => candidato.id === idTipo) || TIPOS_TAREA[0]).nombre;
}

// Recibe una tarea; devuelve true si es de un tipo que entra en «Entregas por semana»: tarea, entrega o examen
// (el evento no). Con o sin fecha: la fecha la miran quienes llaman.
function esDeTipoDeEntregas(tarea) {
  return TIPOS_EN_ENTREGAS.includes(tarea.tipo || TIPO_POR_DEFECTO);
}

// Recibe una tarea; devuelve true si cuenta en «Entregas por semana»: de tipo tarea, entrega o examen y con fecha.
function cuentaEnEntregas(tarea) {
  return Boolean(tarea.fecha) && esDeTipoDeEntregas(tarea);
}

// Recibe hoy; devuelve los lunes de «Entregas por semana»: 2 antes, la actual y 2 después.
function lunesDeEntregas(hoy) {
  const lunesActual = calcularSemana(hoy)[0];
  return Array.from({ length: SEMANAS_ENTREGAS_ANTES + 1 + SEMANAS_ENTREGAS_DESPUES },
    (_, indice) => sumarDias(lunesActual, (indice - SEMANAS_ENTREGAS_ANTES) * DIAS_POR_SEMANA));
}

// Recibe tareas de Estudios y el lunes de una semana; devuelve qué cuenta su barra de «Entregas por semana» (M-09):
// { hechas: [], pendientes: [], noEntranPorTipo: { tarea: 2, evento: 1 } }. Lo que no entra son las tareas con fecha esa
// semana que no entran (los eventos). La barra se cuenta con esto mismo (calcularEntregasPorSemana).
function detalleEntregasDeLaSemana(tareas, lunes) {
  const deLaSemana = ordenarPorFechaYTitulo(tareas.filter((tarea) => estaEnLaSemana(tarea.fecha, lunes)));
  const entran = deLaSemana.filter(cuentaEnEntregas);
  const noEntranPorTipo = {};
  for (const tarea of deLaSemana.filter((candidata) => !cuentaEnEntregas(candidata))) {
    const tipo = tarea.tipo || TIPO_POR_DEFECTO;
    noEntranPorTipo[tipo] = (noEntranPorTipo[tipo] || 0) + 1;
  }
  return { hechas: entran.filter((tarea) => tarea.hecha), pendientes: entran.filter((tarea) => !tarea.hecha), noEntranPorTipo };
}

// Recibe tareas de Estudios; devuelve cuántas tareas, entregas y exámenes no tienen fecha (no salen en ninguna semana).
function contarEntregasSinFecha(tareas) {
  return tareas.filter((tarea) => !tarea.fecha && esDeTipoDeEntregas(tarea)).length;
}

// Recibe tareas de Estudios y hoy; devuelve las entregas y exámenes por semana (2 antes, la actual, 2 después):
// [{ lunes, hechas, pendientes }].
function calcularEntregasPorSemana(tareas, hoy) {
  return lunesDeEntregas(hoy).map((lunes) => {
    const { hechas, pendientes } = detalleEntregasDeLaSemana(tareas, lunes);
    return { lunes, hechas: hechas.length, pendientes: pendientes.length };
  });
}

// Recibe tareas; devuelve una copia ordenada por fecha y, con la misma fecha, por título.
function ordenarPorFechaYTitulo(tareas) {
  return [...tareas].sort((a, b) => (a.fecha || '').localeCompare(b.fecha || '') || String(a.titulo || '').localeCompare(String(b.titulo || ''), 'es'));
}

/* ----- Lo que Estudios da al núcleo (registrarSeccion, en 27-pagina-estudios.js) ----- */

// Recibe el id de la tarea tuya que se borra y la función cambiar de borrarTareaPropia; quita su nota (si tenía).
// «Deshacer» la devuelve.
async function quitarNotaDeTareaBorrada(tareaId, cambiar) {
  for (const nota of await store.list(COLECCION_NOTAS)) {
    if (nota.tareaId === tareaId) await cambiar(COLECCION_NOTAS, nota, null);
  }
}

// Recibe una tarea y los datos (con las asignaturas); devuelve su título en el calendario «Asignatura: asunto», con
// el nombre que trae el Excel si la asignatura no se reconoció, o null si no tiene asignatura (entonces, solo el asunto).
function tituloDeTareaConAsignatura(tarea, datos) {
  const asignatura = etiquetaAsignatura(datos.asignaturas || [], tarea);
  return asignatura ? `${asignatura}: ${String(tarea.titulo || '').trim()}` : null;
}

// Recibe una nota antigua (con «nota» en número con decimales) y la devuelve en décimas.
// Si ya está en décimas la deja igual (convertir dos veces no estropea nada).
function convertirNotaAntigua(nota) {
  if (typeof nota.nota !== 'number' || 'notaDecimas' in nota) return nota;
  const { nota: valor, ...resto } = nota;
  return { ...resto, notaDecimas: Math.round(valor * DECIMAS_POR_PUNTO) };
}

// Versión 2 → 3: las notas pasan a guardarse como entero en décimas (7,5 → 75).
function convertirDeVersion2A3(convertidas) {
  convertidas[COLECCION_NOTAS] = (convertidas[COLECCION_NOTAS] || []).map(convertirNotaAntigua);
  return convertidas;
}

// Recibe las colecciones de una copia y la versión de la que se parte (un paso: de «version» a «version» + 1);
// devuelve las colecciones con lo de Estudios convertido en ese paso.
function convertirCopiaAntiguaDeEstudios(convertidas, version) {
  return version === 2 ? convertirDeVersion2A3(convertidas) : convertidas;
}
