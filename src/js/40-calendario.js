/* =====================================================================
   CALENDARIO «PANEL DE TAREAS» EN GOOGLE CALENDAR (Etapa 6d, parte 2)
   Casi todo es lógica pura: qué debería haber en el calendario y qué hay
   que hacer para que lo haya, sin conector ni Store, así se prueba sin
   claude.ai. Solo la última sección lee el Store y guarda los ajustes.

   Reglas (ver DECISIONES.md · «Etapa 6d, parte 2»):
   - Un solo sentido, panel → calendario. El calendario muestra solo lo
     PENDIENTE: tareas sin hacer con fecha (menos las de Canvas, que ya
     llegan por su calendario) y pasos sin hacer con fecha de proyectos En
     curso. Nunca hechas, descartadas ni sin fecha. Las atrasadas sí, hasta
     DIAS_ATRAS_CALENDARIO días.
   - El calendario es la fuente de verdad: cada evento nuestro lleva en la
     descripción una marca neutra «panel-tareas:tarea:<id>» o
     «panel-tareas:paso:<id>» (sin datos personales). Lo que no lleva marca
     es ajeno y no se toca nunca.
   - Protección contra borrados masivos: sin tareas confirmadas como
     leídas del todo no se planifica nada, y un lote de borrados grande se
     retiene con un aviso. Con las tareas leídas y nada pendiente, los
     borrados normales se hacen: el calendario se vacía solo.
   La parte que escribe en Google está en 04b-fuentes-claude.js
   (fuentes.enviarACalendario), detrás de una única función que comprueba
   el calendario; aquí, al final, se leen las tareas y se apunta el
   resultado en los ajustes.
   Este fichero debe ir después de 02-fechas.js, 03b-store-claude.js y
   06-ajustes.js. Lo propio de cada sección llega por el registro
   (calendario: los pasos de Proyectos; el título con la asignatura, la
   pareja en Canvas y las tareas fantasma, de Estudios).
   ===================================================================== */

/* ----- Constantes ----- */

const NOMBRE_CALENDARIO_PANEL = 'Panel de tareas';   // Nombre exacto del calendario que crea el usuario a mano
const PREFIJO_MARCA_CALENDARIO = 'panel-tareas';
const TIPO_MARCA_TAREA = 'tarea';
const TIPO_MARCA_PASO = 'paso';
// La marca puede ir en cualquier sitio de la descripción; \S+ = el id, hasta el primer espacio
const PATRON_MARCA_CALENDARIO = /panel-tareas:(tarea|paso):(\S+)/;
const PATRON_FECHA_ISO = /^\d{4}-\d{2}-\d{2}$/;
const TOPE_ESCRITURAS_CALENDARIO = 40;         // Crear + actualizar + borrar, por sincronización (cada llamada tarda 1–2 s)
const DIAS_ATRAS_CALENDARIO = 60;              // Una tarea vencida hace más de 2 meses ya no se envía
const DIAS_ADELANTE_CALENDARIO = 365;
const MARGEN_LECTURA_CALENDARIO_DIAS = 30;     // Se lee un poco más que lo que se envía, para encontrar lo que se ha salido
const MINIMO_BORRADOS_MASIVOS = 20;            // Más de 20 borrados…
const PROPORCION_BORRADOS_MASIVOS = 0.5;       // …y más de la mitad de nuestros eventos: se retienen
const ACCION_CREAR = 'crear';
const ACCION_ACTUALIZAR = 'actualizar';
const ACCION_BORRAR = 'borrar';
const MOTIVO_SIN_CALENDARIO_PANEL = `Crea un calendario llamado ${NOMBRE_CALENDARIO_PANEL} en Google Calendar.`;
const MOTIVO_VARIOS_CALENDARIOS_PANEL = `Hay varios calendarios llamados ${NOMBRE_CALENDARIO_PANEL} en Google Calendar: deja solo uno. No se ha escrito nada.`;
const AVISO_CALENDARIO_SIN_TAREAS = 'No se han tocado los eventos porque no se pudieron leer las tareas.';

/* ----- Calendario de destino ----- */

// Recibe la lista de calendarios de list_calendars; devuelve { id } del único llamado exactamente «Panel de tareas»
// o { id: null, motivo } si no hay ninguno o hay varios (entonces no se escribe nada).
function elegirCalendarioDelPanel(calendarios) {
  const lista = Array.isArray(calendarios) ? calendarios : [];
  const candidatos = lista.filter((calendario) => calendario && calendario.id
    && String(calendario.summary || '').trim() === NOMBRE_CALENDARIO_PANEL);
  if (candidatos.length === 1) return { id: candidatos[0].id };
  return { id: null, motivo: candidatos.length === 0 ? MOTIVO_SIN_CALENDARIO_PANEL : MOTIVO_VARIOS_CALENDARIOS_PANEL };
}

/* ----- Marca y fechas ----- */

// Recibe el tipo («tarea» o «paso») y el id; devuelve la marca que va en la descripción del evento.
function marcaDeEvento(tipo, id) {
  return `${PREFIJO_MARCA_CALENDARIO}:${tipo}:${id}`;
}

// Recibe la descripción de un evento; devuelve su clave «tipo:id» si lleva nuestra marca, o null si es ajeno.
function claveDeMarca(descripcion) {
  const marca = String(descripcion || '').match(PATRON_MARCA_CALENDARIO);
  return marca ? `${marca[1]}:${marca[2]}` : null;
}

// Recibe una fecha «AAAA-MM-DD»; devuelve { startTime, endTime } de un evento de día completo para el conector.
// El final es exclusivo (el día siguiente): comprobado en el calendario real el 6 nov, un evento del 20 con fin el
// 21 a medianoche llega como start.date = 20 y end.date = 21, y Google lo enseña solo el día 20.
function horasDeDiaCompleto(fecha) {
  return { startTime: `${fecha}T00:00:00`, endTime: `${sumarDias(fecha, 1)}T00:00:00` };
}

// Recibe hoy; devuelve el intervalo de list_events (hora local sin zona, como pide el conector): lo que se envía
// más un margen, para encontrar y borrar los eventos que se han quedado fuera.
function intervaloDeLecturaDelPanel(hoy) {
  return {
    desde: `${sumarDias(hoy, -(DIAS_ATRAS_CALENDARIO + MARGEN_LECTURA_CALENDARIO_DIAS))}T00:00:00`,
    hasta: `${sumarDias(hoy, DIAS_ADELANTE_CALENDARIO + MARGEN_LECTURA_CALENDARIO_DIAS)}T00:00:00`
  };
}

/* ----- Lo que debería haber ----- */

// Recibe una fecha y hoy; devuelve true si cae en lo que se envía (de hoy − 60 días a hoy + 365).
function fechaEnRangoDelCalendario(fecha, hoy) {
  if (!PATRON_FECHA_ISO.test(String(fecha || ''))) return false;
  const dias = contarDiasEntre(hoy, fecha);
  return dias >= -DIAS_ATRAS_CALENDARIO && dias <= DIAS_ADELANTE_CALENDARIO;
}

// Recibe una tarea y los datos; devuelve su título en el calendario: el que dé una sección (Estudios: «Asignatura:
// asunto») o, si ninguna da uno, solo el asunto.
function tituloDeTareaEnCalendario(tarea, datos) {
  for (const seccion of seccionesEnOrden()) {
    const titulo = seccion.calendario.tituloDeTarea?.(tarea, datos);
    if (titulo) return titulo;
  }
  return String(tarea.titulo || '').trim();
}

// Recibe una tarea y hoy; devuelve true si debe estar en el calendario.
function tareaVaAlCalendario(tarea, hoy) {
  return Boolean(tarea) && !tarea.hecha && !tarea.descartada && tarea.origen !== FUENTE_CANVAS
    && fechaEnRangoDelCalendario(tarea.fecha, hoy);
}

// Recibe { tasks y las colecciones que piden las secciones } y hoy; devuelve los eventos que debería
// haber: [{ clave, descripcion, titulo, fecha }], con clave «tarea:<id>» o la que dé la sección («paso:<id>»).
// Primero las tareas y después lo de cada sección (calendario.eventos), en el orden del menú.
function eventosDeseadosDelCalendario(datos, hoy) {
  const { tasks = [] } = datos;
  // Campos que las secciones añaden al evento de una tarea (Estudios: su pareja en Canvas)
  const extras = seccionesEnOrden().filter((seccion) => seccion.calendario.extrasDeTareas)
    .map((seccion) => seccion.calendario.extrasDeTareas(datos));
  const deTareas = tasks.filter((tarea) => tareaVaAlCalendario(tarea, hoy)).map((tarea) => ({
    clave: `${TIPO_MARCA_TAREA}:${tarea.id}`,
    descripcion: marcaDeEvento(TIPO_MARCA_TAREA, tarea.id),
    titulo: tituloDeTareaEnCalendario(tarea, datos),
    fecha: tarea.fecha,
    ...Object.assign({}, ...extras.map((extrasDeTareas) => extrasDeTareas.get(tarea.id) || {}))
  }));
  return seccionesEnOrden()
    .filter((seccion) => seccion.calendario.eventos)
    .reduce((eventos, seccion) => eventos.concat(seccion.calendario.eventos(datos, hoy)), deTareas);
}

/* ----- Lo que hay ----- */

// Recibe un evento tal como llega de list_events; devuelve { eventoId, clave, titulo, fecha, diaCompleto, creado }
// (clave null si no lleva nuestra marca) o null si está cancelado o no trae id.
function eventoDelPanel(evento) {
  if (!evento || !evento.id || evento.status === 'cancelled') return null;
  const inicio = evento.start || {};
  let fecha = PATRON_FECHA_ISO.test(String(inicio.date || '')) ? inicio.date : null;
  // Si alguien le ha puesto hora a mano, se mira el día local; el plan lo devolverá a día completo
  if (!fecha && inicio.dateTime && !Number.isNaN(new Date(inicio.dateTime).getTime())) fecha = fechaAISO(new Date(inicio.dateTime));
  return {
    eventoId: evento.id,
    clave: claveDeMarca(evento.description),
    titulo: String(evento.summary || ''),
    fecha,
    diaCompleto: Boolean(inicio.date),
    creado: String(evento.created || '')
  };
}

/* ----- El plan ----- */

// Recibe dos eventos nuestros con la misma clave; ordena el que se conserva primero: el más antiguo y, si empatan,
// el de id menor. Así dos dispositivos que ven el mismo duplicado borran el mismo.
function compararParaConservar(a, b) {
  return a.creado.localeCompare(b.creado) || a.eventoId.localeCompare(b.eventoId);
}

// Recibe una operación y hoy; devuelve su prioridad para el tope (menor = antes): los borrados primero (el calendario
// no debe enseñar lo que ya no está pendiente), luego de hoy en adelante por fecha y al final las atrasadas, de la
// más reciente a la más antigua.
function prioridadDeOperacion(operacion, hoy) {
  if (operacion.accion === ACCION_BORRAR) return [0, 0];
  const dias = contarDiasEntre(hoy, operacion.fecha);
  return dias >= 0 ? [1, dias] : [2, -dias];
}

// Recibe { deseados, existentes, tareasLeidas, hoy, tope, borradosPermitidos }:
// - deseados: lo de eventosDeseadosDelCalendario;
// - existentes: los eventos del calendario pasados por eventoDelPanel (con y sin marca);
// - tareasLeidas: true solo si las tareas están confirmadas como cargadas del todo; si no, no se toca nada;
// - borradosPermitidos: cuántos borrados de golpe ha permitido el usuario con «Borrar de todas formas» (0 = ninguno).
// Devuelve { operaciones, porEnviar, borradosRetenidos, aviso }:
// - operaciones: [{ accion: 'crear', clave, descripcion, titulo, fecha } | { accion: 'actualizar', eventoId, clave,
//   titulo, fecha } | { accion: 'borrar', eventoId, clave }], como mucho «tope», en el orden en que se hacen;
// - porEnviar: las que quedan para la siguiente sincronización por el tope;
// - borradosRetenidos: los borrados que no se hacen por la protección (0 si ninguno);
// - aviso: texto para el usuario o null.
function planificarCalendario({ deseados, existentes, tareasLeidas, hoy, tope = TOPE_ESCRITURAS_CALENDARIO, borradosPermitidos = 0 }) {
  const nuestros = (existentes || []).filter((evento) => evento && evento.clave);   // Los ajenos no entran nunca en el plan
  // Una tarea del Excel unida a una entrega de Canvas real no se envía: ya está en tu calendario de Canvas. Si su
  // «pareja» es en realidad un evento de este calendario (una tarea fantasma, I-13), no es de Canvas: se envía igual.
  // Su evento, si ya existía, deja de estar deseado y se borra con el mecanismo normal.
  const delPanel = new Set(nuestros.map((evento) => evento.eventoId));
  const yaEnCanvas = (Array.isArray(deseados) ? deseados : []).filter((deseado) => deseado.parejaEnCanvas && !delPanel.has(deseado.parejaEnCanvas));
  const listaDeseados = (Array.isArray(deseados) ? deseados : []).filter((deseado) => !yaEnCanvas.includes(deseado));
  // Sin las tareas confirmadas como leídas del todo, lo que falta podría ser un fallo al leer: no se toca nada (ni
  // siquiera se crea) y se avisa. Con las tareas leídas, una lista vacía es de verdad «nada pendiente».
  if (!tareasLeidas) {
    return { operaciones: [], porEnviar: 0, borradosRetenidos: 0, aviso: AVISO_CALENDARIO_SIN_TAREAS, yaEnCanvas: 0 };
  }

  const porClave = new Map();   // clave → eventos nuestros con esa marca
  for (const evento of nuestros) {
    if (!porClave.has(evento.clave)) porClave.set(evento.clave, []);
    porClave.get(evento.clave).push(evento);
  }

  const escrituras = [];
  const borrados = [];
  for (const deseado of listaDeseados) {
    const suyos = (porClave.get(deseado.clave) || []).slice().sort(compararParaConservar);
    porClave.delete(deseado.clave);
    if (suyos.length === 0) {
      escrituras.push({ accion: ACCION_CREAR, clave: deseado.clave, descripcion: deseado.descripcion, titulo: deseado.titulo, fecha: deseado.fecha });
      continue;
    }
    const [conservado, ...repetidos] = suyos;
    repetidos.forEach((evento) => borrados.push({ accion: ACCION_BORRAR, eventoId: evento.eventoId, clave: evento.clave }));
    // Lo que se haya cambiado a mano en Google se sobrescribe
    if (conservado.titulo !== deseado.titulo || conservado.fecha !== deseado.fecha || !conservado.diaCompleto) {
      escrituras.push({ accion: ACCION_ACTUALIZAR, eventoId: conservado.eventoId, clave: deseado.clave, titulo: deseado.titulo, fecha: deseado.fecha });
    }
  }
  // Lo que queda en porClave ya no debe estar: hecho, descartado, borrado, sin fecha, de Canvas o fuera del rango
  for (const eventos of porClave.values()) {
    eventos.forEach((evento) => borrados.push({ accion: ACCION_BORRAR, eventoId: evento.eventoId, clave: evento.clave }));
  }

  // Protección: muchos borrados de golpe (más de 20 y más de la mitad de los nuestros) se retienen y se avisa, salvo
  // que el usuario haya permitido al menos esos («Borrar de todas formas»): un lote mayor vuelve a preguntar
  const masivo = borrados.length > MINIMO_BORRADOS_MASIVOS && borrados.length > nuestros.length * PROPORCION_BORRADOS_MASIVOS
    && borrados.length > borradosPermitidos;
  const todas = (masivo ? escrituras : borrados.concat(escrituras)).sort((a, b) => {
    const [grupoA, valorA] = prioridadDeOperacion(a, hoy);
    const [grupoB, valorB] = prioridadDeOperacion(b, hoy);
    return grupoA - grupoB || valorA - valorB;
  });
  return {
    operaciones: todas.slice(0, tope),
    porEnviar: Math.max(0, todas.length - tope),
    borradosRetenidos: masivo ? borrados.length : 0,
    aviso: masivo ? `Se iban a borrar ${borrados.length} eventos. Revisa antes de continuar.` : null,
    yaEnCanvas: yaEnCanvas.length
  };
}

/* ----- Sincronizar con el calendario (lee el Store y llama a fuentes.enviarACalendario) ----- */

const MS_CALENDARIO_OCUPADO = 2 * 60 * 1000;   // Mientras un dispositivo escribe, el otro se salta el calendario
const MOTIVO_CALENDARIO_OCUPADO = 'Otro dispositivo está actualizando el calendario ahora mismo; se hará en la próxima sincronización.';
const AJUSTE_CALENDARIO_PANEL_EL = 'calendarioPanelEl';
const AJUSTE_AVISO_CALENDARIO_PANEL = 'avisoCalendarioPanel';
const AJUSTE_CALENDARIO_PANEL_POR_ENVIAR = 'calendarioPanelPorEnviar';
const AJUSTE_CALENDARIO_PANEL_OCUPADO = 'calendarioPanelOcupadoHasta';
const AJUSTE_CALENDARIO_PANEL_RETENIDOS = 'calendarioPanelBorradosRetenidos';   // Cuántos borrados se retuvieron (para el botón)
const AJUSTE_CALENDARIO_PANEL_YA_EN_CANVAS = 'calendarioPanelYaEnCanvas';      // Cuántas no se envían: ya están en Canvas
const AJUSTE_CALENDARIO_PANEL_PERMISO = 'calendarioPanelPermisoBorrar';        // { eventos, fecha }: «Borrar de todas formas»

// Recibe los ajustes y hoy; devuelve cuántos borrados de golpe están permitidos: los del permiso de «Borrar de todas
// formas» si es de hoy, o 0. Un permiso de otro día no sirve: el lote ya no es el mismo.
function borradosPermitidosHoy(ajustes, hoy) {
  const permiso = ajustes[AJUSTE_CALENDARIO_PANEL_PERMISO];
  return permiso && permiso.fecha === hoy && Number.isInteger(permiso.eventos) && permiso.eventos > 0 ? permiso.eventos : 0;
}

// Devuelve true si los datos que se acaban de leer son los de verdad y están enteros. En claude.ai, el Store
// compartido solo existe cuando TODAS las colecciones han confirmado su primera lectura (I-06); si no se pudo, la
// página trabaja con el navegador, que no son los datos compartidos: entonces no se fía (podría borrarlo todo).
function datosConfirmadosDelTodo() {
  return hayCapacidadesDeClaude() ? origenDatos === ORIGEN_CLAUDE_DB : origenDatos === ORIGEN_NAVEGADOR;
}

// Devuelve { datos: { tasks y las colecciones que piden las secciones }, tareasLeidas }: si algo falla al
// leer, tareasLeidas = false.
async function leerDatosParaElCalendario() {
  try {
    const nombres = [COLECCION_TAREAS, ...seccionesEnOrden().flatMap((seccion) => seccion.calendario.colecciones || [])];
    const listas = await Promise.all(nombres.map((coleccion) => store.list(coleccion)));
    const datos = Object.fromEntries(nombres.map((coleccion, posicion) => [coleccion, listas[posicion]]));
    // origenDatos se mira DESPUÉS de leer: en claude.ai, store.list espera a que se decida dónde están los datos
    return { datos, tareasLeidas: datosConfirmadosDelTodo() };
  } catch (error) {
    console.error('No se han podido leer las tareas para el calendario.', error);
    return { datos: {}, tareasLeidas: false };
  }
}

// Recibe los ajustes y el momento ISO de ahora; devuelve true si otro dispositivo está escribiendo en el calendario.
function calendarioOcupadoPorOtro(ajustes, ahora) {
  const hasta = Date.parse(ajustes[AJUSTE_CALENDARIO_PANEL_OCUPADO] || '');
  return Number.isFinite(hasta) && hasta > Date.parse(ahora);
}

// Recibe el resultado de fuentes.enviarACalendario y el momento ISO; lo apunta en los ajustes, campo a campo.
// Si fue bien, también cuántos borrados quedaron retenidos y, si ya no queda nada retenido ni por enviar, quita el
// permiso de «Borrar de todas formas» (ya se usó).
async function guardarResultadoDelCalendario(resultado, ahora) {
  const cambios = {
    [AJUSTE_AVISO_CALENDARIO_PANEL]: resultado.ok ? (resultado.aviso || null) : resultado.motivo,
    [AJUSTE_CALENDARIO_PANEL_POR_ENVIAR]: resultado.porEnviar > 0 ? resultado.porEnviar : null
  };
  if (resultado.ok) {
    cambios[AJUSTE_CALENDARIO_PANEL_EL] = ahora;
    cambios[AJUSTE_CALENDARIO_PANEL_RETENIDOS] = resultado.borradosRetenidos > 0 ? resultado.borradosRetenidos : null;
    cambios[AJUSTE_CALENDARIO_PANEL_YA_EN_CANVAS] = resultado.yaEnCanvas > 0 ? resultado.yaEnCanvas : null;
    if (!(resultado.borradosRetenidos > 0) && !(resultado.porEnviar > 0)) cambios[AJUSTE_CALENDARIO_PANEL_PERMISO] = null;
  }
  await guardarAjuste(cambios);
}

// Recibe { ahora, hoy } (para las pruebas; por defecto, los de verdad). Deja el calendario «Panel de tareas» como lo
// pendiente del panel y apunta el resultado en los ajustes. Devuelve lo de fuentes.enviarACalendario o, si otro
// dispositivo está en ello, { ok: false, ocupado: true, motivo } sin tocar nada.
async function actualizarCalendarioDelPanel({ ahora = new Date().toISOString(), hoy = obtenerHoy() } = {}) {
  const ajustes = await leerAjustes();
  if (calendarioOcupadoPorOtro(ajustes, ahora)) return { ok: false, ocupado: true, motivo: MOTIVO_CALENDARIO_OCUPADO };
  await guardarAjuste({ [AJUSTE_CALENDARIO_PANEL_OCUPADO]: new Date(Date.parse(ahora) + MS_CALENDARIO_OCUPADO).toISOString() });
  try {
    const { datos, tareasLeidas } = await leerDatosParaElCalendario();
    // Sin las tareas confirmadas no se llama siquiera al conector (planificarCalendario tampoco tocaría nada)
    const resultado = tareasLeidas
      ? await fuentes.enviarACalendario({ deseados: eventosDeseadosDelCalendario(datos, hoy), tareasLeidas, hoy,
        borradosPermitidos: borradosPermitidosHoy(ajustes, hoy) })
      : { ok: false, motivo: AVISO_CALENDARIO_SIN_TAREAS, creados: 0, actualizados: 0, borrados: 0 };
    await guardarResultadoDelCalendario(resultado, ahora);
    // Lo que las secciones hacen después de cada envío (Estudios: apuntar las tareas fantasma de Canvas)
    for (const seccion of seccionesEnOrden()) {
      if (seccion.calendario.alTerminarEnvio) await seccion.calendario.alTerminarEnvio(resultado, datos);
    }
    return resultado;
  } finally {
    await guardarAjuste({ [AJUSTE_CALENDARIO_PANEL_OCUPADO]: null });
  }
}

/* ----- Borrar un solo evento al momento (M-08) -----
   Al completar un paso con fecha, su evento se borra en cuanto ya no se puede deshacer, sin esperar a «Sincronizar
   ahora». Si no se puede (sin conector, otro dispositivo sincronizando, Google falla), no se insiste ni se avisa: lo
   borra la sincronización de siempre. El resultado no cambia Estado de las fuentes (sigue diciendo lo de la última
   sincronización). */

// Recibe el tipo de marca («paso»), el id y la fecha «AAAA-MM-DD» del evento, y { ahora } (para las pruebas). Borra de
// «Panel de tareas» el evento con la marca exacta «panel-tareas:<tipo>:<id>». Mientras borra, pone la misma marca de
// «ocupado» que la sincronización. Devuelve { ok, motivo?, borrados } y nunca lanza: un fallo solo va a la consola.
async function borrarEventoDelCalendarioPanel(tipo, id, fecha, { ahora = new Date().toISOString() } = {}) {
  try {
    const estado = await fuentes.estado();
    if (!(estado.calendario && estado.calendario.disponible)) return { ok: false, motivo: MOTIVO_CALENDARIO_SOLO_CON_CONECTOR, borrados: 0 };
    if (calendarioOcupadoPorOtro(await leerAjustes(), ahora)) return { ok: false, ocupado: true, motivo: MOTIVO_CALENDARIO_OCUPADO, borrados: 0 };
    await guardarAjuste({ [AJUSTE_CALENDARIO_PANEL_OCUPADO]: new Date(Date.parse(ahora) + MS_CALENDARIO_OCUPADO).toISOString() });
    try {
      const resultado = await fuentes.borrarDelCalendario({ marca: marcaDeEvento(tipo, id), fecha });
      if (!resultado.ok) console.warn(`No se ha borrado el evento del calendario (lo hará la próxima sincronización): ${resultado.motivo}`);
      return resultado;
    } finally {
      await guardarAjuste({ [AJUSTE_CALENDARIO_PANEL_OCUPADO]: null });
    }
  } catch (error) {
    console.warn('No se ha borrado el evento del calendario (lo hará la próxima sincronización).', error && error.code);
    return { ok: false, motivo: MOTIVO_FALLO_CALENDARIO_PANEL, borrados: 0 };
  }
}
