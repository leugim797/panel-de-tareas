/* =====================================================================
   SINCRONIZACIÓN CON LAS FUENTES (Excel y Canvas)
   Recibe lo que han leído los adaptadores (filas del Excel o eventos de
   Canvas) y lo compara con las tareas del panel. Es la misma lógica con
   datos pegados a mano (Etapa 5) o leídos por el conector (Etapa 6).
   Nunca escribe en el Excel ni en Canvas. Nunca toca tareas hechas,
   notas ni planes de repaso, ni el tipo o evaluable cambiados a mano.
   Una fila de la Agenda o una entrega de Canvas con fecha anterior a hoy
   ya ocurrió: si es un examen o un evento, su tarea se marca hecha sola (autoCompletada), una sola vez. Una entrega
   o tarea no se da por hecha: queda «por confirmar» (estaPorConfirmar, en el núcleo) y Hoy pregunta si la hiciste.
   Las tareas
   descartadas se reconocen (no se vuelven a crear) pero no se tocan.
   ===================================================================== */
const COLECCION_CAMBIOS_FUENTES = 'cambiosFuentes';
// Dónde se apunta la última lectura de cada fuente (ver MODELO_DATOS.md · ajustes)
const AJUSTE_ULTIMA_LECTURA = { [FUENTE_EXCEL]: 'ultimaLecturaExcel', [FUENTE_CANVAS]: 'ultimaSyncCanvas' };
// Dónde busca cada fuente el nombre de la asignatura (además del nombre y el nombre completo)
const ALIAS_DE_FUENTE = { [FUENTE_EXCEL]: 'aliasExcel', [FUENTE_CANVAS]: 'aliasCanvas' };
const TIPO_CAMBIO_NUEVA = 'nueva';
const TIPO_CAMBIO_FECHA = 'fecha-cambiada';
const TIPO_CAMBIO_ELIMINADA = 'eliminada';
// Prácticas del Excel (36-practicas.js): su hoja de origen y sus tipos de cambio propios
const HOJA_PRACTICAS = 'practicas';
const TIPO_CAMBIO_HECHA_EN_EXCEL = 'hecha-en-excel';
const TIPO_CAMBIO_PENDIENTE_EN_EXCEL = 'pendiente-en-excel';
const TIPO_CAMBIO_CORREGIDA = 'corregida';
const TIPO_CAMBIO_ESTADO = 'estado-cambiado';   // Sigue sin terminar, pero cambió el texto («No he empezado» → «La estoy haciendo»)
// Las reglas para deducir tipo y evaluable están en Ajustes (06-ajustes.js · REGLAS_TIPO_POR_DEFECTO)
const TIPO_SIN_REGLA = { [FUENTE_EXCEL]: TIPO_POR_DEFECTO, [FUENTE_CANVAS]: TIPO_ENTREGA };
const SEPARADOR_PALABRAS = /[^\p{L}\p{N}]+/u;  // Todo lo que no es letra ni número separa palabras

/* ----- Preparar lo que llega ----- */

// Recibe el nombre de una asignatura tal como viene de una fuente, la fuente y las asignaturas;
// devuelve el id de la asignatura (por su nombre, su nombre completo o sus alias), o null si no se conoce.
function asignaturaDeFuente(nombreEnFuente, fuente, asignaturas) {
  const buscado = normalizarNombre(nombreEnFuente);
  const encontrada = asignaturas.find((asignatura) =>
    [asignatura.nombre, asignatura.nombreCompleto, ...(asignatura[ALIAS_DE_FUENTE[fuente]] || [])]
      .filter(Boolean).some((nombre) => normalizarNombre(nombre) === buscado));
  return encontrada ? encontrada.id : null;
}

// Recibe un texto y devuelve sus palabras en minúscula y sin tildes («Test Tema 2.1 Final» → test, unidad, 2, 1, final).
// normalize('NFD') separa cada letra de su tilde y el replace quita las tildes sueltas.
function palabrasSinTildes(texto) {
  return String(texto).toLocaleLowerCase('es').normalize('NFD').replace(/[\u0300-\u036f]/g, '')
    .split(SEPARADOR_PALABRAS).filter(Boolean);
}

// Recibe un título y las palabras de una regla; devuelve true si el título las contiene enteras y en ese orden
// (no hace falta que vayan seguidas: «test final» encaja con «Test Tema 2 Final»).
function tituloEncajaConPalabras(titulo, palabras) {
  const delTitulo = palabrasSinTildes(titulo);
  let posicion = 0;
  for (const palabra of palabras.flatMap(palabrasSinTildes)) {
    posicion = delTitulo.indexOf(palabra, posicion);
    if (posicion === -1) return false;
    posicion++;
  }
  return true;
}

// Recibe el título, la fuente, las reglas y si todo lo de Canvas es evaluable; devuelve
// { tipo, evaluable, indiceRegla } (indiceRegla = posición de la regla que encajó, o -1 si ninguna). Gana la primera.
function aplicarReglasTipo(titulo, fuente, reglas, canvasEvaluable) {
  // Una fila sin palabras (a medio escribir en Ajustes) no encaja con nada
  const indiceRegla = reglas.findIndex((regla) => regla.palabras.length > 0 && tituloEncajaConPalabras(titulo, regla.palabras));
  const regla = reglas[indiceRegla];
  const tipo = regla ? regla.tipo : TIPO_SIN_REGLA[fuente];
  const evaluable = (regla ? regla.evaluable : false) || (fuente === FUENTE_CANVAS && canvasEvaluable);
  return { tipo, evaluable, indiceRegla };
}

// Recibe el título y la fuente; devuelve { tipo, evaluable } según las reglas de Ajustes.
function deducirTipoYEvaluable(titulo, fuente) {
  const { tipo, evaluable } = aplicarReglasTipo(titulo, fuente, reglasTipoActuales(), canvasEsEvaluable());
  return { tipo, evaluable };
}

// Recibe el id (o el texto) de la asignatura y el título; devuelve la clave para emparejar: asignatura + título,
// sin la fecha (así un cambio de fecha se reconoce como la misma tarea).
function calcularClaveFuente(asignatura, titulo) {
  return `${normalizarNombre(asignatura || '')}|${normalizarNombre(titulo).replace(/\s+/g, ' ')}`;
}

// Recibe una tarea y devuelve el texto que va en su clave junto a la asignatura: el título o, en una práctica
// con código, el código (así un cambio en la cabecera de la práctica no la duplica).
function textoDeClave(tarea) {
  return tarea.codigoPractica || tarea.titulo;
}

// Recibe una tarea y devuelve su clave (la guardada o, en tareas antiguas, la calculada).
function claveDeTarea(tarea) {
  return tarea.claveFuente || calcularClaveFuente(tarea.asignatura, textoDeClave(tarea));
}

// Recibe la fuente, lo leído y las asignaturas; devuelve los elementos listos para comparar
// [{ clave, asignatura, nombreAsignatura, titulo, fecha, tipo, evaluable, idFuente }].
// Si la fuente repite una fila (misma asignatura y título), cuenta la primera.
function prepararElementosFuente(fuente, leidos, asignaturas) {
  const vistos = new Set();
  const preparados = [];
  for (const leido of leidos) {
    const nombre = fuente === FUENTE_CANVAS ? leido.curso : leido.asignatura;
    const asignatura = asignaturaDeFuente(nombre || '', fuente, asignaturas);
    const clave = calcularClaveFuente(asignatura || nombre, leido.titulo);
    if (vistos.has(clave)) continue;
    vistos.add(clave);
    preparados.push({
      clave, asignatura, nombreAsignatura: nombre || '', titulo: leido.titulo, fecha: leido.fecha || null,
      fechaSinCorregir: leido.fechaSinCorregir || null, idFuente: leido.idFuente || null, ...deducirTipoYEvaluable(leido.titulo, fuente)
    });
  }
  return preparados;
}

/* ----- Comparar y aplicar ----- */

// Recibe la fuente, una tarea y hoy; apunta un cambio para «Cambios desde la última lectura».
async function apuntarCambioFuente(fuente, tipo, tarea, detalle, hoy) {
  const cambio = { id: crearIdUnico(), fuente, tipo, tareaId: tarea.id, titulo: tarea.titulo, detalle, fecha: hoy, visto: false };
  if (tarea.hojaOrigen) cambio.hoja = tarea.hojaOrigen;  // Las prácticas se nombran distinto que las filas de la Agenda
  await store.set(COLECCION_CAMBIOS_FUENTES, cambio.id, cambio);
}

// Recibe una tarea nueva de la fuente y tus tareas; devuelve tu tarea que parece la misma
// (misma asignatura y fecha, distinto título, sin rechazar antes), o null. Nunca se enlaza sola.
function buscarPosibleMisma(nueva, propias) {
  if (!nueva.asignatura || !nueva.fecha) return null;
  return propias.find((propia) => !propia.hecha && propia.asignatura === nueva.asignatura && propia.fecha === nueva.fecha
    && claveDeTarea(propia) !== nueva.claveFuente && !(propia.noEsLaMismaQue || []).includes(nueva.id)) || null;
}

// Recibe la fuente, lo leído, hoy y la tarea ya conocida (o null si es nueva); devuelve true si la tarea se marca
// hecha sola por su fecha: un examen o un evento (en la Agenda, una fecha pasada es algo que ya ocurrió; en Canvas,
// su fecha límite ya pasó) con fecha anterior a hoy y si nunca se completó así (si la reabriste, se respeta), en cada
// lectura y no solo en la primera. Las entregas y tareas no: no se sabe si las hiciste, y se te pregunta
// (estaPorConfirmar, en 07-tareas.js). El tipo guardado en la tarea manda sobre el leído (se puede cambiar a mano).
function debeCompletarsePorFecha(fuente, elemento, hoy, tarea = null) {
  const tipo = (tarea && tarea.tipo) || elemento.tipo || TIPO_POR_DEFECTO;
  return [FUENTE_EXCEL, FUENTE_CANVAS].includes(fuente) && Boolean(elemento.fecha) && elemento.fecha < hoy
    && !TIPOS_POR_CONFIRMAR.includes(tipo) && !(tarea && tarea.autoCompletada);
}

// Recibe la fecha de la fila; devuelve los campos de una tarea completada sola: hecha el mismo día de su fecha
// (así cuenta «a tiempo» y en la gráfica de hechas cae en su día) y marcada para no volver a completarla.
function datosDeCompletadaPorFecha(fecha) {
  return { hecha: true, fechaHecha: fecha, aTiempo: calcularATiempo(fecha, fecha), autoCompletada: true };
}

// Recibe una tarea tuya pendiente de apuntar (o apuntada) que ya aparece en el Excel y lo leído;
// la pasa a origen Excel con la fecha del Excel.
async function resolverPendienteDeApuntar(tarea, elemento) {
  const resuelta = { ...tarea, origen: FUENTE_EXCEL, pendienteDeApuntar: false, claveFuente: elemento.clave, ...nombreEnFuente(elemento) };
  delete resuelta.apuntadaEl;
  if (elemento.fecha && !tarea.hecha) resuelta.fecha = elemento.fecha;
  await store.set(COLECCION_TAREAS, tarea.id, resuelta);
}

// Recibe una tarea ya conocida de la fuente, lo leído y si hay que apuntar cambios; actualiza la fecha
// si cambió, quita «ya no está» si había desaparecido y la marca hecha si su fecha ya pasó.
// Devuelve { fechaCambiada, completada }. Una completada por su fecha no apunta cambios.
async function actualizarDesdeFuente(fuente, tarea, elemento, apuntar, hoy) {
  if (tarea.hecha) {
    // Las hechas no se tocan, salvo el día de Canvas sin corregir, que solo sirve para unirla con su fila del Excel
    if ((tarea.fechaSinCorregir || null) !== (elemento.fechaSinCorregir || null)) {
      await store.update(COLECCION_TAREAS, tarea.id, { fechaSinCorregir: elemento.fechaSinCorregir || null });
    }
    return { fechaCambiada: false, completada: false };
  }
  const actualizada = { ...tarea, claveFuente: elemento.clave, ...nombreEnFuente(elemento) };
  delete actualizada.yaNoEstaEnFuente;
  if (elemento.fechaSinCorregir) actualizada.fechaSinCorregir = elemento.fechaSinCorregir;
  else delete actualizada.fechaSinCorregir;
  const fechaCambiada = (tarea.fecha || null) !== elemento.fecha;
  if (fechaCambiada) {
    if (elemento.fecha) actualizada.fecha = elemento.fecha;
    else delete actualizada.fecha;
    delete actualizada.confirmacion;  // Con otra fecha, la respuesta «No» ya no vale: se vuelve a preguntar
  }
  if (debeCompletarsePorFecha(fuente, elemento, hoy, tarea)) {
    await store.set(COLECCION_TAREAS, tarea.id, { ...actualizada, ...datosDeCompletadaPorFecha(elemento.fecha) });
    return { fechaCambiada: false, completada: true };
  }
  await store.set(COLECCION_TAREAS, tarea.id, actualizada);
  if (fechaCambiada && apuntar) await apuntarCambioFuente(fuente, TIPO_CAMBIO_FECHA, actualizada, { antes: tarea.fecha || null, despues: elemento.fecha }, hoy);
  return { fechaCambiada, completada: false };
}

// Recibe un elemento leído; devuelve { asignaturaEnFuente } con el nombre de asignatura tal como venía (o {} si no traía).
// Sirve para asignar después las que no se reconocieron y para saber qué tareas usan cada alias.
function nombreEnFuente(elemento) {
  return elemento.nombreAsignatura ? { asignaturaEnFuente: elemento.nombreAsignatura } : {};
}

// Recibe la fuente, un elemento nuevo y hoy; crea su tarea en Estudios (ya hecha si su fecha pasó).
// Devuelve la tarea.
async function crearTareaDeFuente(fuente, elemento, hoy) {
  const tarea = {
    id: crearIdUnico(), titulo: elemento.titulo, categoria: CATEGORIA_ESTUDIOS, origen: fuente,
    tipo: elemento.tipo, evaluable: elemento.evaluable, hecha: false, pendienteDeApuntar: false,
    claveFuente: elemento.clave, creada: hoy
  };
  if (elemento.asignatura) tarea.asignatura = elemento.asignatura;
  Object.assign(tarea, nombreEnFuente(elemento));
  if (elemento.fecha) tarea.fecha = elemento.fecha;
  if (elemento.idFuente) tarea.idFuente = elemento.idFuente;
  if (elemento.fechaSinCorregir) tarea.fechaSinCorregir = elemento.fechaSinCorregir;
  if (debeCompletarsePorFecha(fuente, elemento, hoy)) Object.assign(tarea, datosDeCompletadaPorFecha(elemento.fecha));
  await store.set(COLECCION_TAREAS, tarea.id, tarea);
  return tarea;
}

// Recibe la fuente ('excel' | 'canvas'), lo leído por el adaptador, hoy y las prácticas leídas en esta misma
// sincronización (aún sin guardar); sincroniza las tareas de Estudios. Una fila de la Agenda que solo nombra
// prácticas que el panel ya tiene no crea tarea (esFilaDePracticasConocidas, en 36-practicas.js).
// La primera lectura de una fuente es una carga inicial: no apunta cambios. Devuelve un resumen:
// { primeraLectura, importadas, nuevas, fechasCambiadas, yaNoEstan, resueltas, sugerencias, sinAsignatura, completadasPorFecha,
//   idsSinAsignatura } (idsSinAsignatura: las tareas de lo leído sin asignatura conocida, para decir cuáles son).
async function sincronizarFuente(fuente, leidos, hoy = obtenerHoy(), practicasLeidas = []) {
  const ajustes = await leerAjustes();
  const primeraLectura = !ajustes[AJUSTE_ULTIMA_LECTURA[fuente]];
  const apuntar = !primeraLectura;
  const asignaturas = await store.list(COLECCION_ASIGNATURAS);
  const elementos = prepararElementosFuente(fuente, leidos, asignaturas);
  const tareas = tareasDeEstudios(await store.list(COLECCION_TAREAS));
  const codigosDePracticas = fuente === FUENTE_EXCEL ? codigosDePracticasConocidas(tareas, prepararPracticas(practicasLeidas, asignaturas)) : new Map();
  // Las prácticas tienen su propia lectura (36-practicas.js): la Agenda no las empareja ni las marca «ya no está»
  const deLaFuente = tareas.filter((tarea) => tarea.origen === fuente && !tarea.hojaOrigen);
  const propias = tareas.filter((tarea) => tarea.origen === ORIGEN_PROPIA);
  const resumen = { primeraLectura, importadas: 0, nuevas: 0, fechasCambiadas: 0, yaNoEstan: 0, resueltas: 0, sugerencias: 0, sinAsignatura: 0, completadasPorFecha: 0, idsSinAsignatura: [] };
  const clavesLeidas = new Set();

  for (const elemento of elementos) {
    clavesLeidas.add(elemento.clave);
    // Fila que es una práctica que ya está en el panel: no se crea otra tarea (y, si ya la había, no se toca)
    if (esFilaDePracticasConocidas(elemento, codigosDePracticas)) continue;
    if (!elemento.asignatura) resumen.sinAsignatura++;
    const conocida = deLaFuente.find((tarea) => claveDeTarea(tarea) === elemento.clave);
    if (!elemento.asignatura && conocida) resumen.idsSinAsignatura.push(conocida.id);
    // Una descartada se reconoce (así no se vuelve a crear) pero no se toca ni se cuenta
    if (conocida && conocida.descartada) continue;
    if (conocida) {
      const { fechaCambiada, completada } = await actualizarDesdeFuente(fuente, conocida, elemento, apuntar, hoy);
      if (fechaCambiada) resumen.fechasCambiadas++;
      if (completada) resumen.completadasPorFecha++;
      continue;
    }
    // Una tarea de clase que esperaba a estar en el Excel: ya está
    const pendiente = fuente === FUENTE_EXCEL && propias.find((tarea) => tarea.pendienteDeApuntar && claveDeTarea(tarea) === elemento.clave);
    if (pendiente) {
      await resolverPendienteDeApuntar(pendiente, elemento);
      resumen.resueltas++;
      continue;
    }
    const nueva = await crearTareaDeFuente(fuente, elemento, hoy);
    resumen.importadas++;
    if (!elemento.asignatura) resumen.idsSinAsignatura.push(nueva.id);
    // Ya ocurrió: entra hecha, sin apuntarla en «Cambios» ni buscar si es la misma que una tuya
    if (nueva.autoCompletada) {
      resumen.completadasPorFecha++;
      continue;
    }
    if (!apuntar) continue;
    resumen.nuevas++;
    await apuntarCambioFuente(fuente, TIPO_CAMBIO_NUEVA, nueva, { despues: nueva.fecha || null }, hoy);
    const posible = buscarPosibleMisma(nueva, propias);
    if (posible) {
      await store.set(COLECCION_TAREAS, nueva.id, { ...nueva, posibleMismaQue: posible.id });
      resumen.sugerencias++;
    }
  }

  // Lo que ya no viene: se marca, nunca se borra (las hechas no se tocan)
  for (const tarea of deLaFuente) {
    if (tarea.hecha || tarea.descartada || tarea.yaNoEstaEnFuente || clavesLeidas.has(claveDeTarea(tarea))) continue;
    await store.set(COLECCION_TAREAS, tarea.id, { ...tarea, yaNoEstaEnFuente: true });
    resumen.yaNoEstan++;
    if (apuntar) await apuntarCambioFuente(fuente, TIPO_CAMBIO_ELIMINADA, tarea, { antes: tarea.fecha || null }, hoy);
  }
  await guardarAjuste({ [AJUSTE_ULTIMA_LECTURA[fuente]]: obtenerMomentoActual() });
  return resumen;
}

// Recibe la fuente y el resumen de una lectura; devuelve el texto para el usuario.
function describirResumenSincronizacion(fuente, resumen) {
  const nombre = fuente === FUENTE_EXCEL ? 'Excel' : 'Canvas';
  const extra = [
    resumen.resueltas ? `${resumen.resueltas} pendientes de apuntar ya están en el Excel` : '',
    resumen.completadasPorFecha ? `${resumen.completadasPorFecha} ${resumen.completadasPorFecha === 1 ? 'marcada como hecha' : 'marcadas como hechas'} por su fecha` : '',
    resumen.sinAsignatura ? `${resumen.sinAsignatura} sin asignatura conocida` : ''
  ].filter(Boolean).join('; ');
  const cola = extra ? ` (${extra}).` : '.';
  if (resumen.primeraLectura) return `${nombre}: ${resumen.importadas} ${resumen.importadas === 1 ? 'tarea importada' : 'tareas importadas'} (carga inicial)${cola}`;
  const partes = [`${resumen.nuevas} nuevas`, `${resumen.fechasCambiadas} con la fecha cambiada`, `${resumen.yaNoEstan} que ya no están`];
  if (resumen.sugerencias) partes.push(`${resumen.sugerencias} por revisar en «¿Es la misma tarea?»`);
  return `${nombre}: ${partes.join(', ')}${cola}`;
}

/* ----- Decisiones del usuario ----- */

// Recibe el id de la tarea nueva de la fuente: «Sí, enlazar». Tu tarea pasa a la fuente (con su título,
// fecha y clave) y conserva su nota y su plan; la duplicada se quita.
async function enlazarMismaTarea(tareaFuenteId) {
  const deLaFuente = await store.get(COLECCION_TAREAS, tareaFuenteId);
  const propia = deLaFuente && await store.get(COLECCION_TAREAS, deLaFuente.posibleMismaQue);
  if (!deLaFuente || !propia) return null;
  const enlazada = {
    ...propia, origen: deLaFuente.origen, titulo: deLaFuente.titulo, claveFuente: deLaFuente.claveFuente, pendienteDeApuntar: false
  };
  delete enlazada.apuntadaEl;
  if (deLaFuente.fecha) enlazada.fecha = deLaFuente.fecha;
  if (deLaFuente.idFuente) enlazada.idFuente = deLaFuente.idFuente;
  if (deLaFuente.asignaturaEnFuente) enlazada.asignaturaEnFuente = deLaFuente.asignaturaEnFuente;
  await store.set(COLECCION_TAREAS, propia.id, enlazada);
  await store.remove(COLECCION_TAREAS, deLaFuente.id);
  // Los cambios que apuntaban a la duplicada pasan a tu tarea
  for (const cambio of (await store.list(COLECCION_CAMBIOS_FUENTES)).filter((candidato) => candidato.tareaId === deLaFuente.id)) {
    await store.set(COLECCION_CAMBIOS_FUENTES, cambio.id, { ...cambio, tareaId: propia.id });
  }
  return enlazada;
}

// Recibe el id de la tarea nueva de la fuente: «No, son distintas». No se vuelve a preguntar por esa pareja.
async function rechazarMismaTarea(tareaFuenteId) {
  const deLaFuente = await store.get(COLECCION_TAREAS, tareaFuenteId);
  if (!deLaFuente) return;
  const propia = await store.get(COLECCION_TAREAS, deLaFuente.posibleMismaQue);
  if (propia) await store.set(COLECCION_TAREAS, propia.id, { ...propia, noEsLaMismaQue: [...(propia.noEsLaMismaQue || []), deLaFuente.id] });
  const sinSugerencia = { ...deLaFuente };
  delete sinSugerencia.posibleMismaQue;
  await store.set(COLECCION_TAREAS, deLaFuente.id, sinSugerencia);
}

// Recibe el id de una tarea pendiente de apuntar y hoy: «Ya la apunté» (queda en espera hasta que se lea).
async function marcarApuntada(tareaId, hoy = obtenerHoy()) {
  const tarea = await store.get(COLECCION_TAREAS, tareaId);
  if (tarea) await store.set(COLECCION_TAREAS, tareaId, { ...tarea, apuntadaEl: hoy });
}

// Recibe el id de una tarea apuntada o pendiente de apuntar y la devuelve a «Mía» (ya no es de clase).
async function devolverAMia(tareaId) {
  const tarea = await store.get(COLECCION_TAREAS, tareaId);
  if (!tarea) return;
  const mia = { ...tarea, origen: ORIGEN_PROPIA, pendienteDeApuntar: false };
  delete mia.apuntadaEl;
  await store.set(COLECCION_TAREAS, tareaId, mia);
}

// Recibe tareas y las asignaturas; devuelve las líneas para pegar en el Excel, separadas por tabuladores
// (así cada dato cae en su columna): asignatura (o el nombre que traía la práctica, si no se reconoció), tarea y
// fecha dd/mm/aaaa.
function lineasParaElExcel(tareas, asignaturas) {
  return tareas.map((tarea) => [
    etiquetaAsignatura(asignaturas, tarea),
    tarea.titulo,
    tarea.fecha ? `${tarea.fecha.slice(8, 10)}/${tarea.fecha.slice(5, 7)}/${tarea.fecha.slice(0, 4)}` : ''
  ].join(SEPARADOR_TABULADOR));
}

// Recibe las tareas y las asignaturas; devuelve las pendientes de apuntar en la hoja Agenda (también las apuntadas,
// en espera): primero tus tareas de clase sin hacer, por fecha; después las prácticas que no figuran en la Agenda,
// hechas o no, por asignatura y fecha (ver 36-practicas.js). Las prácticas no pasan por ordenarPendientes, que quita
// las hechas: por eso no salía una práctica hecha pendiente de apuntar (REGISTRO_INCIDENCIAS.md · I-08).
function listarPendientesDeApuntar(tareas, asignaturas = []) {
  const deEstudios = tareasDeEstudios(tareas);
  const propias = ordenarPendientes(deEstudios).filter((tarea) => tarea.origen === ORIGEN_PROPIA && tarea.pendienteDeApuntar);
  const asignatura = (tarea) => etiquetaAsignatura(asignaturas, tarea);
  const practicas = deEstudios.filter(esPracticaPendienteEnAgenda).sort((a, b) => asignatura(a).localeCompare(asignatura(b), 'es')
    || (a.fecha || FECHA_SIN_FECHA).localeCompare(b.fecha || FECHA_SIN_FECHA) || a.titulo.localeCompare(b.titulo, 'es'));
  return [...propias, ...practicas];
}

// Marca como vistos todos los cambios de las fuentes.
async function marcarCambiosVistos() {
  for (const cambio of await store.list(COLECCION_CAMBIOS_FUENTES)) {
    if (!cambio.visto) await store.set(COLECCION_CAMBIOS_FUENTES, cambio.id, { ...cambio, visto: true });
  }
}

/* ----- Alias de asignaturas ----- */

// Recibe una asignatura y devuelve todos los nombres por los que se la reconoce (nombre, completo y alias de las dos fuentes).
function nombresDeAsignatura(asignatura) {
  return [asignatura.nombre, asignatura.nombreCompleto, ...(asignatura.aliasExcel || []), ...(asignatura.aliasCanvas || [])].filter(Boolean);
}

// Recibe el id de la asignatura que se edita (o null si es nueva), una lista de nombres y todas las asignaturas;
// devuelve el primer choque { alias, otra } (un nombre que ya es nombre o alias de otra asignatura) o null si no hay.
function buscarChoqueDeNombres(asignaturaId, nombres, asignaturas) {
  for (const nombre of nombres) {
    const otra = asignaturas.find((candidata) => candidata.id !== asignaturaId
      && nombresDeAsignatura(candidata).some((suyo) => normalizarNombre(suyo) === normalizarNombre(nombre)));
    if (otra) return { alias: nombre, otra };
  }
  return null;
}

// Recibe el id de la asignatura que se edita, sus alias nuevos ({ aliasExcel, aliasCanvas }) y todas las asignaturas;
// devuelve el primer choque { alias, otra } (un alias que ya es nombre o alias de otra asignatura) o null si no hay.
function buscarChoqueDeAlias(asignaturaId, alias, asignaturas) {
  return buscarChoqueDeNombres(asignaturaId, [...alias.aliasExcel, ...alias.aliasCanvas], asignaturas);
}

// Recibe una asignatura (ya con sus alias guardados); asigna las tareas de las fuentes que llegaron «sin asignatura»
// con un nombre que ahora la reconoce. Recalcula su clave para que la siguiente lectura no las duplique.
// Devuelve cuántas tareas ha asignado.
async function asignarTareasConAlias(asignatura) {
  let asignadas = 0;
  for (const tarea of await store.list(COLECCION_TAREAS)) {
    if (tarea.asignatura || !tarea.asignaturaEnFuente || !ALIAS_DE_FUENTE[tarea.origen]) continue;
    if (asignaturaDeFuente(tarea.asignaturaEnFuente, tarea.origen, [asignatura]) !== asignatura.id) continue;
    const asignada = { ...tarea, asignatura: asignatura.id, claveFuente: calcularClaveFuente(asignatura.id, textoDeClave(tarea)) };
    await store.set(COLECCION_TAREAS, tarea.id, asignada);
    asignadas++;
  }
  return asignadas;
}

// Recibe la asignatura tal como quedaría con sus alias nuevos y todas las tareas; devuelve el primer alias quitado
// que todavía usan tareas { alias, tareas: N, lista: [tareas] } (o null). Una tarea lo usa si vino de la fuente con
// ese nombre, su clave se calculó con esta asignatura y, sin el alias, ya no se reconocería: la siguiente lectura la
// duplicaría. Cuenta también la que después pusiste a mano en otra asignatura: editarla no cambia su clave.
function buscarAliasEnUso(actualizada, tareas) {
  const usan = new Map();  // nombre en la fuente → tareas que lo usan
  for (const tarea of tareas) {
    if (!tarea.asignaturaEnFuente || !ALIAS_DE_FUENTE[tarea.origen]) continue;
    if (asignaturaDeFuente(tarea.asignaturaEnFuente, tarea.origen, [actualizada]) === actualizada.id) continue;
    // Las asignadas «sin guardar alias» nunca dependieron de un alias: su clave sigue siendo el nombre de la fuente
    if (tarea.claveFuente !== calcularClaveFuente(actualizada.id, textoDeClave(tarea))) continue;
    usan.set(tarea.asignaturaEnFuente, [...(usan.get(tarea.asignaturaEnFuente) || []), tarea]);
  }
  const [alias, lista] = [...usan.entries()][0] || [];
  return alias ? { alias, tareas: lista.length, lista } : null;
}

// Recibe el id de una asignatura y sus alias ({ aliasExcel: [], aliasCanvas: [] }); los guarda si no chocan con otra
// asignatura ni se quita uno que usan tareas, y asigna las tareas «sin asignatura» que ahora se reconocen.
// Devuelve { ok: true, asignadas } o { ok: false, choque } o { ok: false, enUso }.
async function guardarAliasAsignatura(asignaturaId, alias) {
  const asignaturas = await store.list(COLECCION_ASIGNATURAS);
  const asignatura = asignaturas.find((candidata) => candidata.id === asignaturaId);
  if (!asignatura) return { ok: false, choque: null };
  const choque = buscarChoqueDeAlias(asignaturaId, alias, asignaturas);
  if (choque) return { ok: false, choque };
  return guardarAsignaturaComprobada({ ...asignatura, aliasExcel: alias.aliasExcel, aliasCanvas: alias.aliasCanvas });
}

// Recibe una asignatura tal como quedará (sus nombres ya no chocan con otra); la guarda si no se quita un nombre que
// usan tareas y asigna las tareas «sin asignatura» que ahora la nombran.
// Devuelve { ok: true, asignatura, asignadas } o { ok: false, enUso }.
async function guardarAsignaturaComprobada(asignatura) {
  const enUso = buscarAliasEnUso(asignatura, await store.list(COLECCION_TAREAS));
  if (enUso) return { ok: false, enUso };
  await store.set(COLECCION_ASIGNATURAS, asignatura.id, asignatura);
  return { ok: true, asignatura, asignadas: await asignarTareasConAlias(asignatura) };
}

// Recibe el id de una tarea «sin asignatura» de una fuente, la asignatura elegida y si se guarda su nombre como alias.
// Con alias: se asignan todas las tareas de esa fuente con el mismo nombre. Sin alias: solo esta, y se deja su clave
// como estaba (la fuente sigue sin reconocer el nombre, así la siguiente lectura la sigue encontrando).
// Devuelve { ok: true, asignadas } o { ok: false, choque }.
async function asignarAsignaturaDeFuente(tareaId, asignaturaId, guardarComoAlias) {
  const tarea = await store.get(COLECCION_TAREAS, tareaId);
  const asignatura = await store.get(COLECCION_ASIGNATURAS, asignaturaId);
  if (!tarea || !asignatura) return { ok: false, choque: null };
  const campoAlias = ALIAS_DE_FUENTE[tarea.origen];
  if (guardarComoAlias && tarea.asignaturaEnFuente && campoAlias) {
    const alias = { aliasExcel: asignatura.aliasExcel || [], aliasCanvas: asignatura.aliasCanvas || [] };
    alias[campoAlias] = separarPorComas([...alias[campoAlias], tarea.asignaturaEnFuente].join(','));
    return guardarAliasAsignatura(asignaturaId, alias);
  }
  // Sin alias, la clave se queda con el nombre de la fuente (por eso la siguiente lectura la sigue encontrando)
  await store.set(COLECCION_TAREAS, tareaId, { ...tarea, asignatura: asignaturaId });
  return { ok: true, asignadas: 1 };
}

// Recibe el nombre de una asignatura tal como viene de una fuente («filosofía»); devuelve el nombre para una
// asignatura nueva: el mismo, sin espacios de sobra y con la primera letra en mayúscula («Filosofía»).
function nombreParaAsignaturaNueva(nombreEnFuente) {
  const nombre = String(nombreEnFuente || '').trim();
  return nombre.charAt(0).toLocaleUpperCase('es') + nombre.slice(1);
}

// Recibe el id de una tarea «sin asignatura» que trae un nombre de asignatura que no está registrado; crea esa
// asignatura con ese nombre y lo guarda como alias de su fuente (así las próximas lecturas la reconocen). Las tareas
// sin asignatura que la nombran se asignan solas (ver guardarAsignatura). Devuelve lo mismo que guardarAsignatura.
async function crearAsignaturaDeFuente(tareaId) {
  const tarea = await store.get(COLECCION_TAREAS, tareaId);
  const campoAlias = tarea && ALIAS_DE_FUENTE[tarea.origen];
  if (!tarea || !String(tarea.asignaturaEnFuente || '').trim() || !campoAlias) return { ok: false, errores: [] };
  const nombre = nombreParaAsignaturaNueva(tarea.asignaturaEnFuente);
  const datos = { nombre, nombreCompleto: nombre, aliasExcel: [], aliasCanvas: [] };
  datos[campoAlias] = [tarea.asignaturaEnFuente.trim()];
  return guardarAsignatura(null, datos);
}

/* ----- Asignaturas: crear, editar y quitar (Ajustes › Estudios) ----- */

// Recibe los datos del formulario { nombre, nombreCompleto, aliasExcel, aliasCanvas };
// devuelve la lista de errores [{ campo, mensaje }] (vacía si todo está bien).
function validarDatosAsignatura(datos) {
  return String(datos.nombre || '').trim() ? [] : [{ campo: 'nombre', mensaje: 'Escribe el nombre de la asignatura.' }];
}

// Recibe el id de la asignatura (null = nueva) y los datos { nombre, nombreCompleto, aliasExcel: [], aliasCanvas: [] };
// la crea o la edita si su nombre, su nombre completo y sus alias no son ya de otra asignatura ni se quita un nombre
// que usan tareas. Después asigna las tareas «sin asignatura» que ya la nombran (con su clave nueva: no se duplican).
// Devuelve { ok: true, asignatura, asignadas } o { ok: false, errores | choque | enUso }.
async function guardarAsignatura(asignaturaId, datos) {
  const errores = validarDatosAsignatura(datos);
  if (errores.length > 0) return { ok: false, errores };
  const asignaturas = await store.list(COLECCION_ASIGNATURAS);
  const anterior = asignaturaId ? asignaturas.find((candidata) => candidata.id === asignaturaId) : null;
  if (asignaturaId && !anterior) return { ok: false, errores: [] };
  const asignatura = {
    ...(anterior || { id: crearIdUnico() }),
    nombre: datos.nombre.trim(), nombreCompleto: String(datos.nombreCompleto || '').trim(),
    aliasExcel: datos.aliasExcel, aliasCanvas: datos.aliasCanvas
  };
  const choque = buscarChoqueDeNombres(asignatura.id, nombresDeAsignatura(asignatura), asignaturas);
  if (choque) return { ok: false, choque };
  return guardarAsignaturaComprobada(asignatura);
}

// Recibe el id de una asignatura y las tareas; devuelve cuántas tareas la tienen.
function contarTareasDeAsignatura(asignaturaId, tareas) {
  return tareas.filter((tarea) => tarea.asignatura === asignaturaId).length;
}

// Recibe una asignatura y una fuente; devuelve el nombre con que esa fuente la nombra con más probabilidad:
// su primer alias de esa fuente o, si no tiene, su nombre (Excel) o su nombre completo (Canvas).
function nombreProbableEnFuente(asignatura, fuente) {
  const alias = asignatura[ALIAS_DE_FUENTE[fuente]] || [];
  return alias[0] || (fuente === FUENTE_CANVAS && asignatura.nombreCompleto) || asignatura.nombre;
}

// Recibe el id de una asignatura y la quita. Sus tareas no se rompen: quedan «sin asignatura» y conservan el nombre
// con que vinieron del Excel o de Canvas (asignaturaEnFuente). Su clave vuelve a ser ese nombre, que es la que
// calculará la siguiente lectura (así no se duplican). Las tareas de una fuente que no guardaban ese nombre (las hechas
// o anteriores a guardarlo: una lectura no toca las hechas) se quedan con el más probable. Las notas de la asignatura
// quedan sin asignatura. Devuelve { tareas, notas }: cuántas quedaron sin asignatura.
async function quitarAsignatura(asignaturaId) {
  const asignatura = await store.get(COLECCION_ASIGNATURAS, asignaturaId);
  if (!asignatura) return { tareas: 0, notas: 0 };
  const resultado = { tareas: 0, notas: 0 };
  for (const tarea of await store.list(COLECCION_TAREAS)) {
    if (tarea.asignatura !== asignaturaId) continue;
    const sinAsignatura = { ...tarea };
    delete sinAsignatura.asignatura;
    if (ALIAS_DE_FUENTE[tarea.origen]) {
      sinAsignatura.asignaturaEnFuente = tarea.asignaturaEnFuente || nombreProbableEnFuente(asignatura, tarea.origen);
      sinAsignatura.claveFuente = calcularClaveFuente(sinAsignatura.asignaturaEnFuente, textoDeClave(tarea));
    }
    await store.set(COLECCION_TAREAS, tarea.id, sinAsignatura);
    resultado.tareas++;
  }
  for (const nota of await store.list(COLECCION_NOTAS)) {
    if (nota.asignaturaId !== asignaturaId) continue;
    await store.set(COLECCION_NOTAS, nota.id, { ...nota, asignaturaId: null });
    resultado.notas++;
  }
  await store.remove(COLECCION_ASIGNATURAS, asignaturaId);
  return resultado;
}
