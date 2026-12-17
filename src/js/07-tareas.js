/* =====================================================================
   TAREAS: crear, marcar como hecha, deshacer, repetir y ordenar
   Aquí no hay nada de interfaz: solo reglas sobre los datos, para poder
   usarlas desde cualquier página (y probarlas sin pulsar botones).
   ===================================================================== */

// Origen de una tarea (además de las tuyas, que no lo llevan o llevan otro): las de una fuente no se borran, se
// descartan, y las de Canvas no van al calendario «Panel de tareas» (ya están en el de Canvas).
const FUENTE_EXCEL = 'excel';
const FUENTE_CANVAS = 'canvas';

// Devuelve un identificador único para un documento nuevo.
function crearIdUnico() {
  // crypto.randomUUID existe en navegadores modernos; si no, se combina la hora con un número al azar
  if (window.crypto && crypto.randomUUID) return crypto.randomUUID();
  return `${Date.now().toString(36)}-${Math.random().toString(36).slice(2)}`;
}

// Recibe el id de una categoría y devuelve su nombre para mostrar («hogar» → «Hogar»).
function nombreCategoria(idCategoria) {
  const categoria = CATEGORIAS.find((candidata) => candidata.id === idCategoria);
  return categoria ? categoria.nombre : idCategoria;
}

/* ----- Por confirmar (Etapa 4) -----
   Una entrega o tarea del Excel o de Canvas con la fecha ya pasada no se da por hecha: el panel pregunta «¿La hiciste?».
   «Por confirmar» no se guarda: se calcula al pintar. Solo se guarda la respuesta «No» (campo confirmacion);
   «Sí» usa los campos de hecha de siempre. Los exámenes y los eventos se marcan hechos solos por su fecha. */
const CONFIRMACION_NO = 'no';
const TIPOS_POR_CONFIRMAR = ['entrega', 'tarea'];   // El examen y el evento no se confirman

// Recibe una tarea y hoy; devuelve true si hay que preguntar si la hizo: del Excel o de Canvas (no una práctica, que
// tiene hojaOrigen), de tipo entrega o tarea, pendiente, con fecha anterior a hoy y sin respuesta ni haberse marcado
// sola antes (autoCompletada: las de antes de esta regla se quedan como están).
function estaPorConfirmar(tarea, hoy) {
  return !tarea.hecha && !tarea.descartada && Boolean(tarea.fecha) && tarea.fecha < hoy
    && (tarea.origen === FUENTE_EXCEL || tarea.origen === FUENTE_CANVAS) && !tarea.hojaOrigen
    && TIPOS_POR_CONFIRMAR.includes(tarea.tipo || TIPO_POR_DEFECTO)
    && !tarea.autoCompletada && tarea.confirmacion !== CONFIRMACION_NO;
}

// Recibe una tarea y hoy; devuelve true si sigue sin hacer y su fecha es anterior a hoy. No mira «por confirmar»: cada
// sección decide qué hace con esas (Estudios las aparta; el resto las trata como vencidas).
function estaVencida(tarea, hoy) {
  return !tarea.hecha && Boolean(tarea.fecha) && tarea.fecha < hoy;
}

// Recibe una repetición { cada, unidad } y devuelve un texto como «Cada 3 días» o «Cada semana».
function describirRepeticion(repetir) {
  const nombres = UNIDADES_REPETICION[repetir.unidad];
  return repetir.cada === 1 ? `Cada ${nombres.singular}` : `Cada ${repetir.cada} ${nombres.plural}`;
}

// Recibe una repetición y devuelve true si es válida (unidad conocida y número dentro de los límites).
function esRepeticionValida(repetir) {
  return Boolean(UNIDADES_REPETICION[repetir.unidad])
    && Number.isInteger(repetir.cada)
    && repetir.cada >= REPETICION_MINIMA
    && repetir.cada <= REPETICION_MAXIMA;
}

// Recibe la fecha desde la que se cuenta y una repetición; devuelve la siguiente fecha «AAAA-MM-DD».
function calcularSiguienteFecha(desde, repetir) {
  if (repetir.unidad === 'dias') return sumarDias(desde, repetir.cada);
  if (repetir.unidad === 'semanas') return sumarDias(desde, repetir.cada * DIAS_POR_SEMANA);
  return sumarMesesAFecha(desde, repetir.cada);
}

// Recibe la fecha límite (o nada) y el día en que se hizo; devuelve true si se hizo a tiempo,
// false si se hizo tarde, o null si la tarea no tenía fecha (no cuenta para «a tiempo»).
function calcularATiempo(fechaLimite, fechaHecha) {
  if (!fechaLimite) return null;
  return fechaHecha <= fechaLimite;  // Las fechas «AAAA-MM-DD» se pueden comparar como texto
}

// Recibe los datos de una tarea nueva y devuelve una lista de errores [{ campo, mensaje }] (vacía si todo está bien).
function validarDatosTarea(datos) {
  const errores = [];
  if (!datos.titulo || !datos.titulo.trim()) {
    errores.push({ campo: 'titulo', mensaje: 'Escribe un título para la tarea.' });
  }
  if (!CATEGORIAS.some((categoria) => categoria.id === datos.categoria)) {
    errores.push({ campo: 'categoria', mensaje: 'Elige una categoría.' });
  }
  if (datos.fecha && !PATRON_FECHA.test(datos.fecha)) {
    errores.push({ campo: 'fecha', mensaje: 'La fecha no es válida.' });
  }
  if (datos.repetir && !esRepeticionValida(datos.repetir)) {
    errores.push({ campo: 'repetir', mensaje: `La repetición debe ser un número entero entre ${REPETICION_MINIMA} y ${REPETICION_MAXIMA}.` });
  }
  if (datos.tipo && !TIPOS_TAREA.some((tipo) => tipo.id === datos.tipo)) {
    errores.push({ campo: 'tipo', mensaje: 'Elige un tipo de tarea.' });
  }
  return errores;
}

// Recibe datos ya validados { titulo, categoria, fecha?, repetir?, esDeClase?, asignatura?, tipo?, evaluable? }
// y la fecha de hoy; devuelve el documento de tarea completo, listo para guardar.
function construirTarea(datos, hoy) {
  const tarea = {
    id: crearIdUnico(),
    titulo: datos.titulo.trim(),
    categoria: datos.categoria,
    origen: ORIGEN_PROPIA,
    tipo: datos.tipo || TIPO_POR_DEFECTO,
    evaluable: Boolean(datos.evaluable),
    hecha: false,
    // «Es de clase» solo tiene sentido en Estudios: queda pendiente de apuntar en el Excel
    pendienteDeApuntar: datos.categoria === CATEGORIA_ESTUDIOS && Boolean(datos.esDeClase),
    creada: hoy
  };
  // Una tarea repetida sin fecha empieza hoy, para que salga en la lista desde ya
  const fecha = datos.fecha || (datos.repetir ? hoy : null);
  if (fecha) tarea.fecha = fecha;
  if (datos.repetir) tarea.repetir = { cada: datos.repetir.cada, unidad: datos.repetir.unidad };
  if (datos.asignatura) tarea.asignatura = datos.asignatura;
  return tarea;
}

// Recibe la lista de errores de validación y devuelve un Error que la lleva en «error.errores».
function crearErrorDeValidacion(errores) {
  const error = new Error(errores[0].mensaje);
  error.errores = errores;
  return error;
}

// Recibe el id de una tarea y los cambios { titulo, fecha, repetir }; los valida y los guarda.
// Devuelve la tarea editada (o null si no existe). Si hay errores lanza un Error con «error.errores».
async function editarTarea(tareaId, cambios, hoy = obtenerHoy()) {
  const tarea = await store.get(COLECCION_TAREAS, tareaId);
  if (!tarea) return null;
  const errores = validarDatosTarea({ ...tarea, ...cambios });
  if (errores.length > 0) throw crearErrorDeValidacion(errores);
  const editada = { ...tarea, titulo: cambios.titulo.trim() };
  delete editada.fecha;
  delete editada.repetir;
  // Misma regla que al crear: una tarea repetida sin fecha empieza hoy
  const fecha = cambios.fecha || (cambios.repetir ? hoy : null);
  if (fecha) editada.fecha = fecha;
  if (cambios.repetir) editada.repetir = { cada: cambios.repetir.cada, unidad: cambios.repetir.unidad };
  await store.set(COLECCION_TAREAS, tareaId, editada);
  return editada;
}

// Recibe el id de una tarea y la borra. Las copias «hechas» de una repetida se quedan (son historial).
async function borrarTarea(tareaId) {
  return store.remove(COLECCION_TAREAS, tareaId);
}

// Recibe los datos de una tarea nueva, la valida y la guarda. Devuelve la tarea guardada.
// Si hay errores lanza un Error con la lista en «error.errores».
async function crearTarea(datos, hoy = obtenerHoy()) {
  const errores = validarDatosTarea(datos);
  if (errores.length > 0) throw crearErrorDeValidacion(errores);
  const tarea = construirTarea(datos, hoy);
  await store.set(COLECCION_TAREAS, tarea.id, tarea);
  return tarea;
}

// Recibe el id de una tarea; devuelve las tareas de Canvas unidas a ella (su pareja: ver 43-union-canvas.js), o [].
async function tareasUnidasA(tareaId) {
  return (await store.list(COLECCION_TAREAS)).filter((tarea) => tarea.unidaA === tareaId);
}

// Recibe el id de una tarea y la marca como hecha en la fecha «hoy».
// - Si no se repite: queda hecha.
// - Si se repite: se guarda una copia «hecha» (con serieId = id original) y la original
//   pasa a la siguiente fecha, contada desde hoy.
// - Si tiene pareja de Canvas unida (43-union-canvas.js), la pareja también queda hecha, en el mismo lote.
// Devuelve lo necesario para deshacerlo: { tareaId, copiaHechaId, fechaAnterior, parejasHechas } (o null si no había nada que marcar).
async function marcarTareaHecha(tareaId, hoy = obtenerHoy()) {
  const tarea = await store.get(COLECCION_TAREAS, tareaId);
  if (!tarea || tarea.hecha) return null;
  const datosDeHecha = { hecha: true, fechaHecha: hoy, aTiempo: calcularATiempo(tarea.fecha, hoy) };

  if (!tarea.repetir) {
    const parejasHechas = [];
    await ejecutarEnLote(async () => {
      await store.set(COLECCION_TAREAS, tareaId, { ...tarea, ...datosDeHecha });
      for (const pareja of await tareasUnidasA(tareaId)) {
        if (pareja.hecha) continue;
        await store.set(COLECCION_TAREAS, pareja.id, { ...pareja, hecha: true, fechaHecha: hoy, aTiempo: calcularATiempo(pareja.fecha, hoy) });
        parejasHechas.push(pareja.id);
      }
    });
    return { tareaId, copiaHechaId: null, fechaAnterior: null, parejasHechas };
  }

  // La copia es el registro de lo hecho (para la gráfica semanal): no se repite
  const copiaHecha = { ...tarea, ...datosDeHecha, id: crearIdUnico(), serieId: tarea.id };
  delete copiaHecha.repetir;
  await store.set(COLECCION_TAREAS, copiaHecha.id, copiaHecha);
  await store.set(COLECCION_TAREAS, tareaId, { ...tarea, fecha: calcularSiguienteFecha(hoy, tarea.repetir) });
  return { tareaId, copiaHechaId: copiaHecha.id, fechaAnterior: tarea.fecha || null };
}

// Recibe el id de una tarea por confirmar y responde «Sí, la hice»: queda hecha el día de su fecha, así que cuenta a
// tiempo. Devuelve lo mismo que marcarTareaHecha (para «Deshacer» con deshacerTareaHecha), o null si no hay tarea.
async function confirmarTareaHecha(tareaId) {
  const tarea = await store.get(COLECCION_TAREAS, tareaId);
  if (!tarea || !tarea.fecha) return null;
  return marcarTareaHecha(tareaId, tarea.fecha);
}

// Recibe el id de una tarea por confirmar y responde «No»: sigue pendiente y vencida (si se marca después, cuenta con
// retraso). Devuelve true si la guardó.
async function responderNoLaHice(tareaId) {
  const tarea = await store.get(COLECCION_TAREAS, tareaId);
  if (!tarea) return false;
  await store.set(COLECCION_TAREAS, tareaId, { ...tarea, confirmacion: CONFIRMACION_NO });
  return true;
}

// Recibe el id de una tarea y le quita la respuesta «No» («Deshacer»): vuelve a estar por confirmar.
async function deshacerNoLaHice(tareaId) {
  const tarea = await store.get(COLECCION_TAREAS, tareaId);
  if (!tarea) return;
  const sinRespuesta = { ...tarea };
  delete sinRespuesta.confirmacion;
  await store.set(COLECCION_TAREAS, tareaId, sinRespuesta);
}

// Recibe lo que devolvió marcarTareaHecha y lo deshace:
// en una repetida borra la copia hecha y devuelve la fecha anterior; en otra, la desmarca y también su pareja de
// Canvas: las que se marcaron con ella (parejasHechas) o, si no se sabe (desmarcar desde la lista), las que estén hechas.
async function deshacerTareaHecha({ tareaId, copiaHechaId, fechaAnterior, parejasHechas = null }) {
  const tarea = await store.get(COLECCION_TAREAS, tareaId);
  if (!tarea) return;

  if (copiaHechaId) {
    await store.remove(COLECCION_TAREAS, copiaHechaId);
    const restaurada = { ...tarea, fecha: fechaAnterior };
    if (!fechaAnterior) delete restaurada.fecha;
    await store.set(COLECCION_TAREAS, tareaId, restaurada);
    return;
  }

  const desmarcar = (documento) => {
    const desmarcada = { ...documento, hecha: false };
    delete desmarcada.fechaHecha;
    delete desmarcada.aTiempo;
    return desmarcada;
  };
  await ejecutarEnLote(async () => {
    await store.set(COLECCION_TAREAS, tareaId, desmarcar(tarea));
    for (const pareja of await tareasUnidasA(tareaId)) {
      const tocaDesmarcar = parejasHechas ? parejasHechas.includes(pareja.id) : pareja.hecha;
      if (tocaDesmarcar) await store.set(COLECCION_TAREAS, pareja.id, desmarcar(pareja));
    }
  });
}

// Recibe una lista de tareas y devuelve solo las pendientes, ordenadas:
// primero las vencidas, luego por fecha (la más cercana antes) y al final las que no tienen fecha.
// Con la misma fecha, por orden alfabético del título.
function ordenarPendientes(tareas) {
  // Ordenar por fecha ya pone las vencidas delante, porque son las fechas más antiguas
  const claveFecha = (tarea) => tarea.fecha || FECHA_SIN_FECHA;
  return tareas
    .filter((tarea) => !tarea.hecha)
    .sort((a, b) => claveFecha(a).localeCompare(claveFecha(b)) || a.titulo.localeCompare(b.titulo, 'es'));
}

// Recibe tareas pendientes, un filtro ('todas' | 'con-fecha' | 'sin-fecha') y un día elegido (o null);
// devuelve solo las que pasan el filtro. Si hay día elegido, manda el día.
function filtrarPendientes(pendientes, filtro, diaElegido) {
  if (diaElegido) return pendientes.filter((tarea) => tarea.fecha === diaElegido);
  if (filtro === 'con-fecha') return pendientes.filter((tarea) => tarea.fecha);
  if (filtro === 'sin-fecha') return pendientes.filter((tarea) => !tarea.fecha);
  return pendientes;
}

// Recibe tareas pendientes y devuelve, por cada fecha, cuántos exámenes y cuántas otras tareas hay:
// { '2026-11-03': { examenes: 1, otras: 2 }, ... }
function resumirPendientesPorDia(pendientes) {
  const resumen = {};
  for (const tarea of pendientes) {
    if (!tarea.fecha) continue;
    resumen[tarea.fecha] = resumen[tarea.fecha] || { examenes: 0, otras: 0 };
    if (tarea.tipo === TIPO_EXAMEN) resumen[tarea.fecha].examenes++;
    else resumen[tarea.fecha].otras++;
  }
  return resumen;
}

// Recibe la fecha de una tarea (o nada) y la de hoy; devuelve { texto, vencida }
// con textos como «Vencida · 30 oct», «Hoy», «Mañana», «Mié 4 nov» o «Sin fecha».
function describirFechaTarea(fecha, hoy) {
  if (!fecha) return { texto: 'Sin fecha', vencida: false };
  const diasQueFaltan = contarDiasEntre(hoy, fecha);
  if (diasQueFaltan < 0) return { texto: `Vencida · ${formatearFechaCorta(fecha)}`, vencida: true };
  if (diasQueFaltan === 0) return { texto: 'Hoy', vencida: false };
  if (diasQueFaltan === 1) return { texto: 'Mañana', vencida: false };
  return { texto: formatearFechaCorta(fecha), vencida: false };
}

/* ----- Elementos de las secciones -----
   Hoy (Para hoy, Próximos días, el foco y la gráfica), el cajón y el contador tratan igual las tareas y lo que
   dan las secciones con paraHoy.elementosConFecha (por ejemplo, los pasos de proyecto con fecha): elementos con la
   misma forma que una tarea (id, titulo, fecha, hecha, fechaHecha, categoria). Si no es una tarea, lleva además:
   - casilla: { atributo, valor }, el atributo de su casilla (la sección registra con registrarCambio qué hacer
     al marcarla);
   - etiqueta: el texto de su chip (por ejemplo «Proyectos · Revista»).
   Un elemento así no se borra ni se descarta desde las listas de tareas. */

// Recibe los datos (tasks y las colecciones que piden las secciones) y devuelve las tareas más los elementos que da
// cada sección, en el orden del menú.
function combinarTareasYPasos(datos) {
  return seccionesEnOrden()
    .filter((seccion) => seccion.paraHoy.elementosConFecha)
    .reduce((elementos, seccion) => elementos.concat(seccion.paraHoy.elementosConFecha(datos)), datos.tasks);
}

// Lee del Store las tareas y las colecciones que piden las secciones; devuelve la lista de combinarTareasYPasos
// (sin las tareas descartadas: no salen en el cajón, el calendario, el contador ni el foco).
async function leerTareasYPasos() {
  const datos = { tasks: (await store.list(COLECCION_TAREAS)).filter((tarea) => !tarea.descartada && !tareaOcultaPorSecciones(tarea)) };
  for (const seccion of seccionesEnOrden()) {
    for (const coleccion of seccion.paraHoy.colecciones || []) datos[coleccion] = await store.list(coleccion);
  }
  return combinarTareasYPasos(datos);
}

// Recibe el id de un elemento (tarea o el de una sección, como «paso:…») y devuelve su título, o null si no existe.
async function tituloDeElemento(elementoId) {
  const elemento = (await leerTareasYPasos()).find((candidato) => candidato.id === elementoId);
  return elemento ? elemento.titulo : null;
}
