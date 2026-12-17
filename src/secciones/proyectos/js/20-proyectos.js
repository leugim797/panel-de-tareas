/* =====================================================================
   PROYECTOS: proyectos, pasos de la hoja de ruta y diario
   Aquí no hay nada de interfaz: solo reglas sobre los datos.
   Avance = pasos hechos / pasos vigentes (los descartados no cuentan).
   ===================================================================== */
const COLECCION_PROYECTOS = 'proyectos';
const COLECCION_PASOS = 'pasos';
const COLECCION_DIARIO = 'diario';
const ESTADO_EN_CURSO = 'en-curso';
const ESTADO_EN_PAUSA = 'en-pausa';
const ESTADO_TERMINADO = 'terminado';
// Estados en el orden del tablero; «columna» es el título de cada columna
const ESTADOS_PROYECTO = [
  { id: ESTADO_EN_CURSO, nombre: 'En curso', columna: 'En curso' },
  { id: ESTADO_EN_PAUSA, nombre: 'En pausa', columna: 'En pausa' },
  { id: ESTADO_TERMINADO, nombre: 'Terminado', columna: 'Terminados' }
];
// Enlaces de cada proyecto (solo direcciones http/https)
const ENLACES_PROYECTO = [
  { id: 'repositorio', nombre: 'Repositorio' },
  { id: 'carpeta', nombre: 'Carpeta del proyecto' },
  { id: 'publicada', nombre: 'Página publicada' }
];
const CATEGORIA_PROYECTOS = 'proyectos';
// Los pasos se mezclan con las tareas en Hoy y en el cajón; su id lleva este prefijo para no confundirse
const PREFIJO_ID_PASO = 'paso:';

// Recibe un proyecto y devuelve sus enlaces como objeto (las copias antiguas los tenían como lista vacía).
function enlacesDeProyecto(proyecto) {
  return proyecto.enlaces && !Array.isArray(proyecto.enlaces) ? proyecto.enlaces : {};
}

// Recibe todos los pasos y el id de un proyecto; devuelve los de ese proyecto ordenados por «orden».
function pasosDelProyecto(pasos, proyectoId) {
  return pasos.filter((paso) => paso.proyectoId === proyectoId).sort((a, b) => a.orden - b.orden);
}

// Recibe pasos y devuelve solo los vigentes (no descartados), en el mismo orden.
function pasosVigentes(pasos) {
  return pasos.filter((paso) => !paso.descartado);
}

// Recibe los pasos de un proyecto y devuelve { hechos, total, porcentaje }.
// Sin pasos vigentes el avance es 0 % (y no se divide entre cero).
function calcularAvance(pasos) {
  const vigentes = pasosVigentes(pasos);
  const hechos = vigentes.filter((paso) => paso.hecho).length;
  const total = vigentes.length;
  return { hechos, total, porcentaje: total === 0 ? 0 : Math.round((hechos / total) * PORCENTAJE_COMPLETO) };
}

// Recibe los pasos de un proyecto (ordenados) y devuelve el primero vigente sin hacer, o null.
function siguientePaso(pasos) {
  return pasosVigentes(pasos).find((paso) => !paso.hecho) || null;
}

// Recibe el nombre y la descripción de un proyecto nuevo y hoy; lo guarda En curso y lo devuelve.
async function crearProyecto({ nombre, descripcion = '' }, hoy = obtenerHoy()) {
  const limpio = String(nombre).trim();
  if (!limpio) throw new Error('Escribe el nombre del proyecto.');
  const proyecto = {
    id: crearIdUnico(), nombre: limpio, estado: ESTADO_EN_CURSO, enlaces: {},
    creado: hoy, ultimaActividad: hoy
  };
  if (descripcion.trim()) proyecto.descripcion = descripcion.trim();
  await store.set(COLECCION_PROYECTOS, proyecto.id, proyecto);
  return proyecto;
}

// Recibe el id de un proyecto y los cambios (nombre, descripcion, tareaEstudiosId, enlaces); los guarda.
async function editarProyecto(proyectoId, cambios) {
  const proyecto = await store.get(COLECCION_PROYECTOS, proyectoId);
  if (!proyecto) return null;
  const editado = { ...proyecto, ...cambios };
  if ('nombre' in cambios && !String(cambios.nombre).trim()) throw new Error('El proyecto necesita un nombre.');
  // Los campos opcionales vacíos se quitan para no guardar textos vacíos
  for (const campo of ['descripcion', 'tareaEstudiosId', 'todaviaNoTerminarConPaso']) {
    if (campo in cambios && !cambios[campo]) delete editado[campo];
  }
  await store.set(COLECCION_PROYECTOS, proyectoId, editado);
  return editado;
}

// Recibe el id de un proyecto, el estado nuevo y hoy; lo cambia (al terminarlo se apunta la fecha).
async function cambiarEstadoProyecto(proyectoId, estado, hoy = obtenerHoy()) {
  const proyecto = await store.get(COLECCION_PROYECTOS, proyectoId);
  if (!proyecto || !ESTADOS_PROYECTO.some((opcion) => opcion.id === estado)) return null;
  const actualizado = { ...proyecto, estado };
  if (estado === ESTADO_TERMINADO) {
    actualizado.terminadoEl = hoy;
    delete actualizado.todaviaNoTerminarConPaso;  // Ya no hace falta recordar el «Todavía no»
  } else {
    delete actualizado.terminadoEl;
  }
  await store.set(COLECCION_PROYECTOS, proyectoId, actualizado);
  return actualizado;
}

// Recibe el id de un proyecto y hoy; apunta que hoy ha habido actividad (para el aviso de inactividad).
// Con update, solo cambia ultimaActividad: lo que otro dispositivo haya cambiado a la vez (el estado, el nombre…) se
// queda (M-06, paso a).
async function apuntarActividad(proyectoId, hoy = obtenerHoy()) {
  const proyecto = await store.get(COLECCION_PROYECTOS, proyectoId);
  if (proyecto) await store.update(COLECCION_PROYECTOS, proyectoId, { ultimaActividad: hoy });
}

// Recibe el id de un proyecto, { texto, fecha? } y hoy; añade el paso al final de la hoja de ruta.
// Si el proyecto se creó otro día, el paso lleva «añadidoEl» (se añadió durante el proyecto).
async function anadirPaso(proyectoId, { texto, fecha = null, hecho = false, fechaHecho = null }, hoy = obtenerHoy()) {
  const limpio = String(texto).trim();
  if (!limpio) throw new Error('Escribe el paso.');
  const proyecto = await store.get(COLECCION_PROYECTOS, proyectoId);
  const pasos = pasosDelProyecto(await store.list(COLECCION_PASOS), proyectoId);
  const orden = pasos.reduce((maximo, paso) => Math.max(maximo, paso.orden), 0) + 1;
  const paso = { id: crearIdUnico(), proyectoId, texto: limpio, orden, hecho: Boolean(hecho), descartado: false };
  if (fecha) paso.fecha = fecha;
  if (paso.hecho) paso.fechaHecho = fechaHecho || hoy;
  if (proyecto && proyecto.creado && hoy > proyecto.creado) paso.añadidoEl = hoy;
  await store.set(COLECCION_PASOS, paso.id, paso);
  return paso;
}

// Recibe el id de un paso y { texto, fecha }; guarda los cambios (fecha null = sin fecha).
async function editarPaso(pasoId, { texto, fecha }) {
  const paso = await store.get(COLECCION_PASOS, pasoId);
  const limpio = String(texto).trim();
  if (!paso) return null;
  if (!limpio) throw new Error('El paso no puede quedar vacío.');
  const editado = { ...paso, texto: limpio };
  if (fecha) editado.fecha = fecha;
  else delete editado.fecha;
  await store.set(COLECCION_PASOS, pasoId, editado);
  return editado;
}

// Recibe el id de un paso, si queda hecho o no y hoy; lo marca o desmarca.
// Completar un paso cuenta como actividad del proyecto.
// Con update, solo cambian hecho y fechaHecho (null = quitarla): si en otro dispositivo se ha editado el texto o la
// fecha del paso a la vez, no se pisa (M-06, paso a; con set se guardaba el paso entero tal como se leyó).
async function marcarPaso(pasoId, hecho, hoy = obtenerHoy(), fechaHecho = null) {
  const paso = await store.get(COLECCION_PASOS, pasoId);
  if (!paso) return null;
  await store.update(COLECCION_PASOS, pasoId, { hecho, fechaHecho: hecho ? (fechaHecho || hoy) : null });
  if (hecho) await apuntarActividad(paso.proyectoId, hoy);
  return store.get(COLECCION_PASOS, pasoId);
}

// Recibe los pasos de un proyecto y devuelve true si hay al menos uno vigente y todos los vigentes están hechos.
function estanTodosLosPasosHechos(pasos) {
  const vigentes = pasosVigentes(pasos);
  return vigentes.length > 0 && vigentes.every((paso) => paso.hecho);
}

// Recibe el id de un proyecto y el del paso que se acaba de completar; devuelve true si hay que
// preguntar si se termina el proyecto: era el último paso vigente, el proyecto no está terminado y
// no se contestó ya «Todavía no» al completar este mismo paso (solo se vuelve a avisar con otro paso).
async function hayQuePreguntarTerminar(proyectoId, pasoId) {
  const proyecto = await store.get(COLECCION_PROYECTOS, proyectoId);
  if (!proyecto || proyecto.estado === ESTADO_TERMINADO) return false;
  if (proyecto.todaviaNoTerminarConPaso === pasoId) return false;
  return estanTodosLosPasosHechos(pasosDelProyecto(await store.list(COLECCION_PASOS), proyectoId));
}

// Recibe el id de un proyecto y el del paso; apunta que se contestó «Todavía no» al completarlo.
async function apuntarTodaviaNoTerminar(proyectoId, pasoId) {
  await editarProyecto(proyectoId, { todaviaNoTerminarConPaso: pasoId });
}

// Recibe el id de un paso y la posición nueva entre los pasos vigentes (0 = el primero).
// Los pasos vigentes se reparten los mismos números de «orden» que ya tenían; los descartados
// no se tocan, así al restaurarlos vuelven a su sitio.
async function reordenarPaso(pasoId, posicionNueva) {
  const paso = await store.get(COLECCION_PASOS, pasoId);
  if (!paso) return;
  const vigentes = pasosVigentes(pasosDelProyecto(await store.list(COLECCION_PASOS), paso.proyectoId));
  const numerosDeOrden = vigentes.map((vigente) => vigente.orden);  // Ya están de menor a mayor
  const sinElPaso = vigentes.filter((vigente) => vigente.id !== pasoId);
  const destino = Math.max(0, Math.min(posicionNueva, sinElPaso.length));
  sinElPaso.splice(destino, 0, vigentes.find((vigente) => vigente.id === pasoId));
  for (let posicion = 0; posicion < sinElPaso.length; posicion++) {
    if (sinElPaso[posicion].orden !== numerosDeOrden[posicion]) {
      await store.set(COLECCION_PASOS, sinElPaso[posicion].id, { ...sinElPaso[posicion], orden: numerosDeOrden[posicion] });
    }
  }
}

// Recibe el id de un paso, el motivo (opcional) y hoy; lo descarta. No se borra: conserva fecha y orden.
async function descartarPaso(pasoId, motivo = '', hoy = obtenerHoy()) {
  const paso = await store.get(COLECCION_PASOS, pasoId);
  if (!paso) return;
  const descartado = { ...paso, descartado: true, descartadoEl: hoy };
  if (String(motivo).trim()) descartado.motivo = String(motivo).trim();
  else delete descartado.motivo;
  await store.set(COLECCION_PASOS, pasoId, descartado);
}

// Recibe el id de un paso descartado y lo devuelve a la hoja de ruta (con su fecha y su orden de siempre).
async function restaurarPaso(pasoId) {
  const paso = await store.get(COLECCION_PASOS, pasoId);
  if (!paso) return;
  const restaurado = { ...paso, descartado: false };
  delete restaurado.descartadoEl;
  delete restaurado.motivo;
  await store.set(COLECCION_PASOS, pasoId, restaurado);
}

// Recibe el id del proyecto (o null para el diario general), el texto, la fecha y hoy; guarda la entrada.
// Escribir en el diario de un proyecto cuenta como actividad.
async function anadirEntradaDiario(proyectoId, texto, fecha, hoy = obtenerHoy()) {
  const limpio = String(texto).trim();
  if (!limpio) throw new Error('Escribe algo en la entrada.');
  const entrada = { id: crearIdUnico(), proyectoId: proyectoId || null, fecha: fecha || hoy, texto: limpio };
  await store.set(COLECCION_DIARIO, entrada.id, entrada);
  if (proyectoId) await apuntarActividad(proyectoId, hoy);
  return entrada;
}

// Recibe todas las entradas y el id de un proyecto; devuelve las suyas, de la más reciente a la más antigua.
function entradasDelDiario(entradas, proyectoId) {
  return entradas
    .filter((entrada) => entrada.proyectoId === proyectoId)
    .sort((a, b) => b.fecha.localeCompare(a.fecha));
}

// Recibe un paso y devuelve la línea que se propone para el diario al marcarlo.
function proponerLineaDiario(paso) {
  return `Hecho: ${paso.texto}.`;
}

/* ----- Pasos con fecha en Hoy y en el cajón -----
   Los pasos se convierten en «elementos» con la misma forma que una tarea
   (titulo, fecha, hecha…), así Para hoy, Próximos días, el calendario, el
   contador, el foco y la gráfica los tratan igual que a las tareas. */

// Recibe un paso y su proyecto; devuelve el paso con forma de tarea.
function pasoComoTarea(paso, proyecto) {
  const elemento = {
    id: PREFIJO_ID_PASO + paso.id,
    pasoId: paso.id,
    esPaso: true,
    titulo: paso.texto,
    categoria: CATEGORIA_PROYECTOS,
    nombreProyecto: proyecto ? proyecto.nombre : '',
    hecha: Boolean(paso.hecho),
    casilla: { atributo: 'data-paso-id', valor: paso.id },
    etiqueta: `${nombreCategoria(CATEGORIA_PROYECTOS)} · ${proyecto ? proyecto.nombre : ''}`
  };
  if (paso.fecha) elemento.fecha = paso.fecha;
  if (paso.fechaHecho) elemento.fechaHecha = paso.fechaHecho;
  return elemento;
}

// Recibe { pasos, proyectos } y devuelve los pasos que deben salir con las tareas en Hoy y el cajón (paraHoy):
// - pendientes con fecha de proyectos En curso (para Para hoy, Próximos días, calendario, contador y foco);
// - hechos, de cualquier proyecto (cuentan en la gráfica semanal).
function elementosConFechaDeProyectos({ pasos = [], proyectos = [] }) {
  const proyectosPorId = Object.fromEntries(proyectos.map((proyecto) => [proyecto.id, proyecto]));  // id → proyecto
  return pasos
    .filter((paso) => !paso.descartado)
    .filter((paso) => {
      const proyecto = proyectosPorId[paso.proyectoId];
      if (paso.hecho) return Boolean(paso.fechaHecho);
      return Boolean(paso.fecha) && proyecto && proyecto.estado === ESTADO_EN_CURSO;
    })
    .map((paso) => pasoComoTarea(paso, proyectosPorId[paso.proyectoId]));
}

/* ----- Pasos en el calendario «Panel de tareas» (calendario.eventos del registro) ----- */

// Recibe un paso y su proyecto; devuelve su título en el calendario: «Proyecto: paso».
function tituloDePasoEnCalendario(paso, proyecto) {
  const nombre = String((proyecto && proyecto.nombre) || '').trim();
  const texto = String(paso.texto || '').trim();
  return nombre ? `${nombre}: ${texto}` : texto;
}

// Recibe un paso, su proyecto y hoy; devuelve true si debe estar en el calendario (como en Hoy y el cajón: solo los
// de proyectos En curso).
function pasoVaAlCalendario(paso, proyecto, hoy) {
  return Boolean(paso) && !paso.hecho && !paso.descartado && Boolean(proyecto) && proyecto.estado === ESTADO_EN_CURSO
    && fechaEnRangoDelCalendario(paso.fecha, hoy);
}

// Recibe { pasos, proyectos } y hoy; devuelve los eventos de los pasos que deben estar en el calendario,
// con clave «paso:<id>» (ver 40-calendario.js).
function eventosDeCalendarioDeProyectos({ pasos = [], proyectos = [] }, hoy) {
  const proyectosPorId = new Map(proyectos.map((proyecto) => [proyecto.id, proyecto]));   // Map: id → proyecto
  return pasos.filter((paso) => pasoVaAlCalendario(paso, proyectosPorId.get(paso.proyectoId), hoy)).map((paso) => ({
    clave: `${TIPO_MARCA_PASO}:${paso.id}`,
    descripcion: marcaDeEvento(TIPO_MARCA_PASO, paso.id),
    titulo: tituloDePasoEnCalendario(paso, proyectosPorId.get(paso.proyectoId)),
    fecha: paso.fecha
  }));
}

// Recibe el id de un paso recién completado y { terminadoEnElClic } (el mismo clic dio el proyecto por terminado).
// M-08: borra su evento del calendario «Panel de tareas» (solo el de la marca «panel-tareas:paso:<id>»). Antes vuelve
// a leer el paso: si se ha desmarcado (por ejemplo, en otro dispositivo), si no tiene fecha o si su proyecto no estaba
// En curso (los únicos pasos con evento), no hace nada. Devuelve lo de borrarEventoDelCalendarioPanel, o null si no
// había nada que borrar. Nunca lanza.
async function borrarPasoDelCalendario(pasoId, { terminadoEnElClic = false } = {}) {
  try {
    const paso = await store.get(COLECCION_PASOS, pasoId);
    if (!paso || !paso.hecho || paso.descartado || !PATRON_FECHA_ISO.test(String(paso.fecha || ''))) return null;
    const proyecto = await store.get(COLECCION_PROYECTOS, paso.proyectoId);
    const teniaEvento = proyecto && (proyecto.estado === ESTADO_EN_CURSO || (terminadoEnElClic && proyecto.estado === ESTADO_TERMINADO));
    if (!teniaEvento) return null;
    return await borrarEventoDelCalendarioPanel(TIPO_MARCA_PASO, paso.id, paso.fecha);
  } catch (error) {
    console.warn('No se ha podido mirar el paso para borrar su evento del calendario.', error);
    return null;
  }
}

/* ----- Al borrar una tarea tuya (enganche limpiarAlBorrarTarea) ----- */

// Recibe el id de la tarea que se borra y la función cambiar de borrarTareaPropia; quita el vínculo de los proyectos
// que apuntaban a ella (tareaEstudiosId). «Deshacer» lo devuelve.
async function quitarVinculoDeProyectos(tareaId, cambiar) {
  for (const proyecto of await store.list(COLECCION_PROYECTOS)) {
    if (proyecto.tareaEstudiosId !== tareaId) continue;
    const sinTarea = { ...proyecto };
    delete sinTarea.tareaEstudiosId;
    await cambiar(COLECCION_PROYECTOS, proyecto, sinTarea);
  }
}
