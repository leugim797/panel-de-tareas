/* =====================================================================
   HOY: Para hoy, Próximas tareas y tareas hechas por día
   ===================================================================== */

/* =====================================================================
   PARA HOY
   Solo sale lo que eliges en «Próximas tareas». Cada elegido es un documento de la colección paraHoy:
   { id: '<tipo>-<refId>', tipo: 'tarea' | 'paso', refId, dia }. El id es fijo: elegir lo mismo en dos
   dispositivos deja un solo documento. «De ayer» no se guarda: se calcula comparando dia con hoy.
   ===================================================================== */

// Recibe un elemento (tarea o paso) y hoy; devuelve el documento paraHoy que lo elige para hoy.
function crearDocumentoParaHoy(elemento, hoy) {
  const tipo = elemento.casilla ? TIPO_PARA_HOY_PASO : TIPO_PARA_HOY_TAREA;
  return { id: `${tipo}-${elemento.id}`, tipo, refId: elemento.id, dia: hoy };
}

// Recibe un documento paraHoy y todos los elementos; devuelve los que son suyos: el propio y, si se repite, sus
// copias «hechas» (serieId). Si el propio ya no existe (borrado, descartado), devuelve [].
function elementosDeParaHoy(documento, elementos) {
  const suyos = elementos.filter((elemento) => elemento.id === documento.refId || elemento.serieId === documento.refId);
  return suyos.some((elemento) => elemento.id === documento.refId) ? suyos : [];
}

// Recibe un documento paraHoy y sus elementos; devuelve los que se hicieron desde el día en que se eligió
// (una copia hecha antes de elegirlo es de otra vez que tocó).
function hechosDesdeElDia(documento, suyos) {
  return suyos.filter((elemento) => elemento.hecha && (elemento.id === documento.refId || elemento.fechaHecha >= documento.dia));
}

// Recibe un documento paraHoy, todos los elementos y hoy; devuelve { documento, elemento, hecha } con lo que hay que
// enseñar, o null si no sale: ya no existe, se hizo en un día anterior (sale de Para hoy y se limpia) o es una por
// confirmar (se responde en su tarjeta).
function filaDeParaHoy(documento, elementos, hoy) {
  const suyos = elementosDeParaHoy(documento, elementos);
  if (suyos.length === 0) return null;
  if (estaHechaEnFecha(documento.refId, elementos, hoy)) {
    const hechoHoy = suyos.find((elemento) => elemento.hecha && elemento.fechaHecha === hoy);
    const propio = suyos.find((elemento) => elemento.id === documento.refId);
    return { documento, elemento: hechoHoy || propio, hecha: true };
  }
  if (hechosDesdeElDia(documento, suyos).length > 0) return null;
  const propio = suyos.find((elemento) => elemento.id === documento.refId);
  if (estaPorConfirmar(propio, hoy)) return null;
  return { documento, elemento: propio, hecha: false };
}

// Recibe los elementos (tareas y pasos), los documentos de paraHoy y hoy; devuelve las filas de «Para hoy»:
// primero las pendientes (las de días anteriores delante, luego por fecha) y al final las hechas hoy.
function calcularParaHoy(elementos, documentos, hoy) {
  const claveFecha = (fila) => fila.elemento.fecha || FECHA_SIN_FECHA;
  return documentos
    .map((documento) => filaDeParaHoy(documento, elementos, hoy))
    .filter(Boolean)
    .sort((a, b) => Number(a.hecha) - Number(b.hecha) || a.documento.dia.localeCompare(b.documento.dia)
      || claveFecha(a).localeCompare(claveFecha(b)) || a.elemento.titulo.localeCompare(b.elemento.titulo, 'es'));
}

// Recibe el documento de una fila de Para hoy y hoy; devuelve «de ayer» o «del 15 nov» si se eligió otro día, o ''.
function describirDiaEnParaHoy(dia, hoy) {
  if (dia >= hoy) return '';
  return dia === sumarDias(hoy, -1) ? 'de ayer' : `del ${formatearDiaYMes(dia)}`;
}

// Recibe los documentos de paraHoy, todos los elementos y hoy; devuelve los que ya no valen porque lo elegido se hizo en
// un día anterior (lo hecho hoy se queda hasta mañana). Lo descartado no se toca; lo borrado ya se llevó su
// documento (borrarTareaPropia) y «Deshacer» se lo devuelve.
function documentosCaducadosDeParaHoy(documentos, elementos, hoy) {
  return documentos.filter((documento) => {
    const suyos = elementosDeParaHoy(documento, elementos);
    return hechosDesdeElDia(documento, suyos).some((elemento) => elemento.fechaHecha < hoy);
  });
}

// Recibe el elemento elegido y hoy; lo copia a «Para hoy». Elegirlo otra vez reescribe el mismo documento.
async function copiarAParaHoy(elemento, hoy = obtenerHoy()) {
  const documento = crearDocumentoParaHoy(elemento, hoy);
  await store.set(COLECCION_PARA_HOY, documento.id, documento);
  return documento;
}

// Recibe el id de un documento de paraHoy y lo quita de «Para hoy».
async function quitarDeParaHoy(documentoId) {
  await store.remove(COLECCION_PARA_HOY, documentoId);
}

// Recibe los documentos de paraHoy, todos los elementos y hoy; borra los caducados y devuelve los que quedan.
async function limpiarParaHoy(documentos, elementos, hoy) {
  const caducados = new Set(documentosCaducadosDeParaHoy(documentos, elementos, hoy).map((documento) => documento.id));
  for (const id of caducados) await store.remove(COLECCION_PARA_HOY, id);
  return documentos.filter((documento) => !caducados.has(documento.id));
}

// Recibe las tareas y la fecha de hoy; devuelve las que esperan tu respuesta «¿La hiciste?» (ver estaPorConfirmar),
// la más antigua primero.
function calcularPorConfirmar(tareas, hoy) {
  return ordenarPendientes(tareas).filter((tarea) => estaPorConfirmar(tarea, hoy));
}

// Recibe los elementos, hoy y cuántos días mirar después de hoy; devuelve { vencidas, dias }: las pendientes vencidas
// (la más antigua primero) y una lista [{ fecha, tareas }] de hoy a hoy + N. Las por confirmar no salen: tienen su tarjeta.
function calcularProximosDias(elementos, hoy, numeroDeDias = valorAjuste('diasProximosHoy')) {
  const pendientes = ordenarPendientes(elementos).filter((tarea) => tarea.fecha && !estaPorConfirmar(tarea, hoy));
  return {
    vencidas: pendientes.filter((tarea) => estaVencida(tarea, hoy)),
    dias: Array.from({ length: numeroDeDias + 1 }, (_, indice) => {
      const fecha = sumarDias(hoy, indice);
      return { fecha, tareas: pendientes.filter((tarea) => tarea.fecha === fecha) };
    })
  };
}

// Estado de una tarea en el tablero semanal (de lo más urgente a lo ya hecho: es también su orden dentro del día).
const ESTADO_TABLERO_VENCIDA = 'vencida';
const ESTADO_TABLERO_POR_CONFIRMAR = 'por-confirmar';
const ESTADO_TABLERO_PENDIENTE = 'pendiente';
const ESTADO_TABLERO_HECHA = 'hecha';
const ORDEN_ESTADOS_TABLERO = [ESTADO_TABLERO_VENCIDA, ESTADO_TABLERO_POR_CONFIRMAR, ESTADO_TABLERO_PENDIENTE, ESTADO_TABLERO_HECHA];

// Recibe un elemento y hoy; devuelve su estado en el tablero (hecha, por confirmar, vencida o pendiente).
function estadoEnTablero(elemento, hoy) {
  if (elemento.hecha) return ESTADO_TABLERO_HECHA;
  if (estaPorConfirmar(elemento, hoy)) return ESTADO_TABLERO_POR_CONFIRMAR;
  return estaVencida(elemento, hoy) ? ESTADO_TABLERO_VENCIDA : ESTADO_TABLERO_PENDIENTE;
}

// Recibe un elemento, las 7 fechas mostradas y hoy; devuelve la fecha de la columna donde sale, o null si no sale.
// Una hecha sale el día en que se hizo; una pendiente, el de su fecha. Las pendientes con fecha pasada anterior a la
// semana mostrada (vencidas o por confirmar) se agrupan en el primer día, para que no desaparezcan; pero solo si la
// semana mostrada no ha pasado ya (en una semana pasada no pintan nada).
function fechaDeColumnaEnTablero(elemento, semana, hoy) {
  const fecha = elemento.hecha ? (elemento.fechaHecha || elemento.fecha) : elemento.fecha;   // Sin fechaHecha, sale en su fecha
  if (!fecha) return null;
  if (semana.includes(fecha)) return fecha;
  const esAtrasada = !elemento.hecha && fecha < semana[0] && fecha < hoy;
  return esAtrasada && semana[DIAS_POR_SEMANA - 1] >= hoy ? semana[0] : null;
}

// Recibe los elementos (tareas y pasos), las filas de «Para hoy», hoy y cuántas semanas se aparta la mostrada de la
// actual (0 = esta, -1 = la anterior…); devuelve { semana, dias }: las 7 fechas y, por día, { fecha, esHoy, tareas }, con
// tareas = [{ elemento, estado, documentoParaHoyId }] ordenadas por estado, fecha y título. documentoParaHoyId es el
// documento de «Para hoy» de esa tarea (null si no está) y sirve para «Quitar de hoy».
function calcularTableroSemana(elementos, filasParaHoy, hoy, desplazamientoSemanas = 0) {
  const semana = calcularSemana(sumarDias(hoy, desplazamientoSemanas * DIAS_POR_SEMANA));
  const documentoPorElemento = new Map(filasParaHoy.filter((fila) => !fila.hecha).map((fila) => [fila.documento.refId, fila.documento.id]));
  const dias = semana.map((fecha) => ({ fecha, esHoy: fecha === hoy, tareas: [] }));
  for (const elemento of elementos) {
    const columna = dias.find((dia) => dia.fecha === fechaDeColumnaEnTablero(elemento, semana, hoy));
    if (!columna) continue;
    columna.tareas.push({ elemento, estado: estadoEnTablero(elemento, hoy), documentoParaHoyId: documentoPorElemento.get(elemento.id) || null });
  }
  for (const dia of dias) {
    dia.tareas.sort((a, b) => ORDEN_ESTADOS_TABLERO.indexOf(a.estado) - ORDEN_ESTADOS_TABLERO.indexOf(b.estado)
      || (a.elemento.fecha || '').localeCompare(b.elemento.fecha || '') || a.elemento.titulo.localeCompare(b.elemento.titulo, 'es'));
  }
  return { semana, dias };
}

// Recibe las tareas, las 7 fechas de la semana y hoy; devuelve cuántas tareas se hicieron cada día.
// Los días que aún no han llegado valen null (en la gráfica salen con un guion, no con 0).
// Cuentan también las copias «hechas» de las tareas repetidas.
function contarHechasPorDia(tareas, semana, hoy) {
  return semana.map((fecha) => {
    if (fecha > hoy) return null;
    return tareas.filter((tarea) => tarea.hecha && tarea.fechaHecha === fecha).length;
  });
}

// Recibe los conteos por día (con null en los días que no han llegado);
// devuelve { total, posicionMejorDia } (posicionMejorDia es null si no se hizo ninguna).
function resumirSemana(conteos) {
  let total = 0;
  let posicionMejorDia = null;
  conteos.forEach((cantidad, posicion) => {
    if (cantidad === null) return;
    total += cantidad;
    // Con empate gana el primer día, por eso «>» y no «>=»
    if (cantidad > 0 && (posicionMejorDia === null || cantidad > conteos[posicionMejorDia])) posicionMejorDia = posicion;
  });
  return { total, posicionMejorDia };
}

/* =====================================================================
   FOCO DEL DÍA
   Propuesta: la tarea vencida más antigua; si no hay, la de fecha más cercana;
   si no hay ninguna con fecha, no se propone nada. El documento del día
   (colección foco, id = fecha) solo se guarda al confirmar o elegir otra:
   así cada día empieza de cero y queda el historial de lo que se eligió.
   ===================================================================== */

// Recibe las tareas y hoy; devuelve la tarea propuesta como foco, o null si no hay ninguna con fecha.
// Una por confirmar no se propone: antes hay que saber si la hiciste.
function calcularFocoPropuesto(tareas, hoy = obtenerHoy()) {
  // ordenarPendientes deja primero la vencida más antigua y luego la fecha más cercana
  return ordenarPendientes(tareas).find((tarea) => tarea.fecha && !estaPorConfirmar(tarea, hoy)) || null;
}

// Recibe el id de una tarea, todas las tareas y una fecha; devuelve true si esa tarea
// (o, si se repite, una de sus copias hechas) se completó ese día.
function estaHechaEnFecha(tareaId, tareas, fecha) {
  return tareas.some((tarea) =>
    (tarea.id === tareaId || tarea.serieId === tareaId) && tarea.hecha && tarea.fechaHecha === fecha);
}

// Recibe las tareas, el documento de foco de hoy (o null) y hoy; devuelve
// { tarea, confirmado, cumplido }: qué tarea enseñar y en qué estado.
// Mientras no se confirma, la propuesta se recalcula (si haces la propuesta, sale la siguiente).
function calcularEstadoFoco(tareas, documentoFoco, hoy) {
  if (documentoFoco && documentoFoco.confirmado) {
    const elegida = tareas.find((tarea) => tarea.id === documentoFoco.tareaElegidaId);
    if (elegida) {
      return { tarea: elegida, confirmado: true, cumplido: estaHechaEnFecha(elegida.id, tareas, hoy) };
    }
  }
  return { tarea: calcularFocoPropuesto(tareas, hoy), confirmado: false, cumplido: false };
}

// Recibe la tarea de foco y hoy; devuelve por qué se propone («lleva 2 días de retraso», «es para hoy»…).
function explicarFoco(tarea, hoy) {
  if (!tarea.fecha) return 'La has elegido tú.';
  const diasDeRetraso = contarDiasEntre(tarea.fecha, hoy);
  if (diasDeRetraso > 0) return `Es la más urgente: lleva ${diasDeRetraso} ${diasDeRetraso === 1 ? 'día' : 'días'} de retraso.`;
  if (diasDeRetraso === 0) return 'Es la más urgente: es para hoy.';
  const diasQueFaltan = -diasDeRetraso;
  return `Es la siguiente con fecha: ${diasQueFaltan === 1 ? 'falta 1 día' : `faltan ${diasQueFaltan} días`}.`;
}

// Recibe el id de la tarea elegida y hoy; guarda el foco del día como confirmado.
async function guardarFocoDelDia(tareaElegidaId, hoy = obtenerHoy()) {
  const propuesta = calcularFocoPropuesto(await leerTareasYPasos(), hoy);
  await store.set(COLECCION_FOCO, hoy, {
    fecha: hoy,
    tareaPropuestaId: propuesta ? propuesta.id : null,
    tareaElegidaId,
    confirmado: true
  });
}

/* =====================================================================
   BANDEJA DE ENTRADA
   Notas rápidas (sobre todo desde el móvil). Al clasificar una, su texto pasa
   al formulario «Nueva tarea»; la nota solo sale de la bandeja al guardar la tarea.
   ===================================================================== */

// Recibe el texto de la nota, su origen ('movil' | 'pc') y hoy; la guarda. Devuelve la nota o null si está vacía.
async function crearNotaBandeja(texto, origen, hoy = obtenerHoy()) {
  const limpio = texto.trim();
  if (!limpio) return null;
  const nota = { id: crearIdUnico(), texto: limpio, creada: hoy, origen };
  await store.set(COLECCION_BANDEJA, nota.id, nota);
  return nota;
}

// Recibe la lista de notas y la devuelve ordenada de la más antigua a la más reciente (la primera, la que más espera).
function ordenarNotas(notas) {
  return [...notas].sort((a, b) => a.creada.localeCompare(b.creada) || a.texto.localeCompare(b.texto, 'es'));
}

/* =====================================================================
   HÁBITOS
   Cada vez que se cumple un hábito se guarda una «marca» { habitoId, fecha }.
   ===================================================================== */

// Recibe los hábitos guardados y devuelve la lista a mostrar: los predeterminados más los guardados,
// sin repetir ninguno (se comparan por id; si está guardado, manda el guardado).
function listarHabitos(habitosGuardados) {
  const porId = new Map(HABITOS_PREDETERMINADOS.map((habito) => [habito.id, habito]));
  for (const habito of habitosGuardados) porId.set(habito.id, habito);
  return [...porId.values()];
}

// Recibe el id de un hábito y todas las marcas; devuelve un Set (conjunto sin repetidos) con sus fechas.
function fechasMarcadasDe(habitoId, marcas) {
  return new Set(marcas.filter((marca) => marca.habitoId === habitoId).map((marca) => marca.fecha));
}

// Recibe las fechas marcadas de un hábito y hoy; devuelve los días seguidos cumplidos.
// La racha acaba hoy o, si hoy aún no está marcado, ayer: así no se rompe por la mañana.
function calcularRacha(fechasMarcadas, hoy) {
  let dia = fechasMarcadas.has(hoy) ? hoy : sumarDias(hoy, -1);
  let racha = 0;
  while (fechasMarcadas.has(dia)) {
    racha++;
    dia = sumarDias(dia, -1);
  }
  return racha;
}

// Recibe las fechas marcadas, las fechas de la semana y hoy; devuelve { cumplidos, transcurridos }
// para el texto «4 de 7 esta semana» (solo cuentan los días hasta hoy).
function contarSemanaHabito(fechasMarcadas, semana, hoy) {
  const transcurridos = semana.filter((fecha) => fecha <= hoy);
  return {
    cumplidos: transcurridos.filter((fecha) => fechasMarcadas.has(fecha)).length,
    transcurridos: transcurridos.length
  };
}

// Recibe un hábito, una fecha y hoy; marca ese día si no lo estaba y lo desmarca si lo estaba.
// No deja tocar días futuros. Devuelve true si el día queda marcado.
async function alternarMarcaHabito(habitoId, fecha, hoy = obtenerHoy()) {
  if (fecha > hoy) return false;
  const marcas = await store.list(COLECCION_MARCAS_HABITOS);
  const existente = marcas.find((marca) => marca.habitoId === habitoId && marca.fecha === fecha);
  if (existente) {
    await store.remove(COLECCION_MARCAS_HABITOS, existente.id);
    return false;
  }
  const marca = { id: crearIdUnico(), habitoId, fecha };
  await store.set(COLECCION_MARCAS_HABITOS, marca.id, marca);
  return true;
}

