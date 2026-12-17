/* =====================================================================
   PRÁCTICAS DEL EXCEL (hojas 3 y 4: solo tu fila)
   Cada práctica es una tarea de Estudios del Excel con hojaOrigen = 'practicas', para no mezclarla con las filas
   de la Agenda: la lectura de la Agenda no las toca ni las marca «ya no está», y esta tiene sus propias reglas
   (DISENO_FUENTES_FECHAS_Y_PRACTICAS.md, sección 3):
   - El panel guarda lo que decía el Excel en la última lectura (estadoEnExcel: hecha, texto, corregida).
   - Si el Excel cambia (terminada ↔ sin terminar), gana el Excel. Si no cambia, se queda lo que marcaste.
   - «Corregida» y el progreso («La estoy terminando») salen siempre del Excel; nunca se guarda quién corrigió.
   - Una práctica que desaparece del Excel no se toca. Las descartadas no se vuelven a crear.
   - Nunca se completan solas por su fecha (eso es solo de la Agenda).
   ===================================================================== */

// HOJA_PRACTICAS y los tipos de cambio de las prácticas están en 29-sincronizacion.js (los usa también 30-…)
const AJUSTE_ULTIMA_LECTURA_PRACTICAS = 'ultimaLecturaPracticas';
const AJUSTE_AVISO_PRACTICAS = 'avisoPracticas';   // Motivo de la última lectura que falló (o aviso de una hoja); null si fue bien
const PATRON_CODIGOS_PRACTICA = /\d{2}_\d{2}_\d{2}/g;   // «01_01_03»: el código de una práctica dentro de un título
// Palabras que acompañan a los códigos en una fila de la Agenda que solo nombra prácticas («Practicas Unidad 01_01_01, 01_01_02»)
const PALABRAS_FILA_DE_PRACTICAS = ['practica', 'practicas', 'unidad', 'unidades', 'y', 'de'];

/* ----- Datos ----- */

// Recibe una tarea y devuelve true si es una práctica del Excel (no una fila de la Agenda).
function esPractica(tarea) {
  return tarea.origen === FUENTE_EXCEL && tarea.hojaOrigen === HOJA_PRACTICAS;
}

// Recibe una práctica leída; devuelve lo que dice el Excel de ella { hecha, texto, corregida }.
function estadoDePracticaEnExcel(practica) {
  return { hecha: Boolean(practica.hecha), texto: practica.texto || '', corregida: Boolean(practica.corregida) };
}

// Recibe las prácticas leídas y las asignaturas; devuelve los elementos listos para comparar
// [{ clave, asignatura, nombreAsignatura, titulo, codigo, fecha, tipo, evaluable, excel }].
// La clave es la asignatura y el código («01_01_03»), o el título si no tiene: así un cambio de fecha en la
// cabecera es la misma práctica. Si una hoja repite una práctica, cuenta la primera.
function prepararPracticas(leidas, asignaturas) {
  const vistas = new Set();
  const preparadas = [];
  for (const leida of leidas) {
    const asignatura = asignaturaDeFuente(leida.asignatura || '', FUENTE_EXCEL, asignaturas);
    const clave = calcularClaveFuente(asignatura || leida.asignatura, leida.codigo || leida.titulo);
    if (vistas.has(clave)) continue;
    vistas.add(clave);
    preparadas.push({
      clave, asignatura, nombreAsignatura: leida.asignatura || '', titulo: leida.titulo, codigo: leida.codigo || null,
      fecha: leida.fecha || null, excel: estadoDePracticaEnExcel(leida), ...deducirTipoYEvaluable(leida.titulo, FUENTE_EXCEL)
    });
  }
  return preparadas;
}

// Recibe una práctica (preparada, o su tarea) y devuelve con qué se compara su asignatura: el id si se reconoció o,
// si no, el nombre tal como venía.
function asignaturaParaComparar(elemento) {
  return elemento.asignatura || normalizarNombre(elemento.nombreAsignatura || elemento.asignaturaEnFuente || '');
}

// Recibe una práctica preparada y las filas de la Agenda preparadas; devuelve true si ya figura en la Agenda: una fila
// de la misma asignatura cuyo título contiene su código (la Agenda agrupa: «Practicas Unidad 01_01_01, 01_01_02»)
// o, si no tiene código, de la misma asignatura y la misma fecha.
function figuraEnAgenda(practica, filasAgenda) {
  const asignatura = asignaturaParaComparar(practica);
  return filasAgenda.some((fila) => asignaturaParaComparar(fila) === asignatura
    && (practica.codigo ? fila.titulo.includes(practica.codigo) : Boolean(practica.fecha) && fila.fecha === practica.fecha));
}

// Recibe una tarea; devuelve true si es una práctica pendiente de apuntar en la Agenda (hecha o no, con cualquier fecha:
// en la Agenda, una fila con fecha pasada ya cuenta como hecha).
function esPracticaPendienteEnAgenda(tarea) {
  return esPractica(tarea) && Boolean(tarea.pendienteEnAgenda) && !tarea.descartada;
}

// Recibe una práctica (su tarea, ya copiada para guardarla) y si figura en la Agenda leída; le pone o quita la marca
// de pendiente de apuntar. Si figura, deja de estar pendiente (y en espera). Si no, queda pendiente, salvo que dijeras
// que está con otro nombre; si ya la apuntaste, sigue en espera.
// Devuelve true si acaba de quedar pendiente (para el resumen).
function ponerMarcaDeAgenda(tarea, enAgenda) {
  if (enAgenda) {
    delete tarea.pendienteEnAgenda;
    delete tarea.apuntadaEl;
    return false;
  }
  if (tarea.enAgendaConOtroNombre || tarea.pendienteEnAgenda) return false;
  tarea.pendienteEnAgenda = true;
  return true;
}

// Recibe las prácticas guardadas y las preparadas en esta lectura; devuelve los códigos conocidos por asignatura
// (Map: asignatura para comparar → Set de códigos).
function codigosDePracticasConocidas(tareas, preparadas) {
  const codigos = new Map();
  const anotar = (asignatura, codigo) => {
    if (!codigo) return;
    if (!codigos.has(asignatura)) codigos.set(asignatura, new Set());
    codigos.get(asignatura).add(codigo);
  };
  tareas.filter(esPractica).forEach((tarea) => anotar(asignaturaParaComparar(tarea), tarea.codigoPractica));
  preparadas.forEach((practica) => anotar(asignaturaParaComparar(practica), practica.codigo));
  return codigos;
}

// Recibe una fila de la Agenda preparada y los códigos conocidos; devuelve true si la fila solo nombra prácticas que
// el panel ya tiene de esa asignatura («Practicas Unidad 01_01_01, 01_01_02»). Esa fila no crea otra tarea: la
// práctica ya la representa. Si mezcla códigos que no se conocen, o lleva otro texto, es una tarea normal.
function esFilaDePracticasConocidas(fila, codigosConocidos) {
  const codigos = fila.titulo.match(PATRON_CODIGOS_PRACTICA) || [];
  const conocidos = codigosConocidos.get(asignaturaParaComparar(fila));
  if (codigos.length === 0 || !conocidos || !codigos.every((codigo) => conocidos.has(codigo))) return false;
  const resto = fila.titulo.replace(PATRON_CODIGOS_PRACTICA, ' ').normalize('NFD').replace(/[\u0300-\u036f]/g, '')
    .toLowerCase().split(/[^a-z0-9]+/).filter(Boolean);
  return resto.every((palabra) => PALABRAS_FILA_DE_PRACTICAS.includes(palabra));
}

// Recibe una tarea y lo que dice el Excel; pone o quita el progreso (el texto de la celda mientras no está terminada).
function ponerProgreso(tarea, excel) {
  if (!excel.hecha && excel.texto) tarea.progreso = excel.texto;
  else delete tarea.progreso;
}

// Recibe la fecha de la práctica, hoy y si es la carga inicial; devuelve los campos de una práctica terminada en el Excel.
// En la carga inicial no se sabe cuándo se terminó: se toma su fecha (o hoy, si es futura o no tiene), así cuenta
// a tiempo y no se juntan todas en el día de la primera lectura. Después, el día de la lectura que lo detecta.
function datosDePracticaTerminada(fecha, hoy, primeraLectura) {
  const fechaHecha = primeraLectura && fecha && fecha < hoy ? fecha : hoy;
  return { hecha: true, fechaHecha, aTiempo: calcularATiempo(fecha, fechaHecha) };
}

// Recibe una práctica nueva (preparada), hoy, si es la carga inicial y si hay que apuntarla en la Agenda; crea su
// tarea en Estudios y la devuelve. Si el Excel dice «La he terminado», entra hecha; si no, pendiente (aunque su fecha
// ya haya pasado).
async function crearTareaDePractica(elemento, hoy, primeraLectura, paraApuntar) {
  const tarea = {
    id: crearIdUnico(), titulo: elemento.titulo, categoria: CATEGORIA_ESTUDIOS, origen: FUENTE_EXCEL, hojaOrigen: HOJA_PRACTICAS,
    tipo: elemento.tipo, evaluable: elemento.evaluable, hecha: false, pendienteDeApuntar: false,
    claveFuente: elemento.clave, creada: hoy, estadoEnExcel: elemento.excel, corregida: elemento.excel.corregida
  };
  if (elemento.codigo) tarea.codigoPractica = elemento.codigo;
  if (elemento.asignatura) tarea.asignatura = elemento.asignatura;
  Object.assign(tarea, nombreEnFuente(elemento));
  if (elemento.fecha) tarea.fecha = elemento.fecha;
  ponerProgreso(tarea, elemento.excel);
  if (paraApuntar) tarea.pendienteEnAgenda = true;
  if (elemento.excel.hecha) Object.assign(tarea, datosDePracticaTerminada(elemento.fecha, hoy, primeraLectura));
  await store.set(COLECCION_TAREAS, tarea.id, tarea);
  return tarea;
}

// Recibe lo que decía el Excel antes y ahora ({ texto }); devuelve el estado anterior y el nuevo para «Cambios desde la
// última lectura» ({ estadoAntes, estadoDespues }). Es el texto de la celda de tu fila, que ya se guarda en estadoEnExcel:
// nunca quién corrige ni nada de otras filas.
function estadoAntesYDespues(antes, ahora) {
  return { estadoAntes: String(antes.texto || ''), estadoDespues: String(ahora.texto || '') };
}

// Recibe una práctica ya conocida, lo leído, si se apuntan cambios, hoy, si se leyó la Agenda y si ya figura en ella;
// la actualiza con las reglas de arriba y, si se leyó la Agenda, le pone o quita la marca de pendiente de apuntar.
// Devuelve { cambiada, corregida, paraApuntar }: si cambió su fecha o su estado por el Excel, si acaba de pasar a
// corregida y si acaba de quedar pendiente de apuntar en la Agenda.
async function actualizarPractica(tarea, elemento, apuntar, hoy, agendaLeida, enAgenda) {
  const antes = tarea.estadoEnExcel || {};
  const ahora = elemento.excel;
  const actualizada = {
    ...tarea, claveFuente: elemento.clave, ...nombreEnFuente(elemento), estadoEnExcel: ahora, corregida: ahora.corregida
  };
  if (elemento.codigo) actualizada.codigoPractica = elemento.codigo;
  ponerProgreso(actualizada, ahora);
  const paraApuntar = agendaLeida && ponerMarcaDeAgenda(actualizada, enAgenda);
  const cambios = [];
  // La fecha siempre la manda el Excel
  if ((tarea.fecha || null) !== elemento.fecha) {
    if (elemento.fecha) actualizada.fecha = elemento.fecha;
    else delete actualizada.fecha;
    cambios.push([TIPO_CAMBIO_FECHA, { antes: tarea.fecha || null, despues: elemento.fecha }]);
  }
  // El Excel solo gana si cambió desde la última lectura; si no, se queda lo que marcaste
  if (Boolean(antes.hecha) !== ahora.hecha) {
    if (ahora.hecha && !tarea.hecha) {
      Object.assign(actualizada, datosDePracticaTerminada(elemento.fecha, hoy, false));
      cambios.push([TIPO_CAMBIO_HECHA_EN_EXCEL, { despues: elemento.fecha, ...estadoAntesYDespues(antes, ahora) }]);
    } else if (!ahora.hecha && tarea.hecha) {
      // Sin ningún resto de «hecha» (autoCompletada no la lleva una práctica, pero si la hubiera, se quita)
      actualizada.hecha = false;
      delete actualizada.fechaHecha;
      delete actualizada.aTiempo;
      delete actualizada.autoCompletada;
      cambios.push([TIPO_CAMBIO_PENDIENTE_EN_EXCEL, { despues: elemento.fecha, ...estadoAntesYDespues(antes, ahora) }]);
    }
  } else if (tarea.estadoEnExcel && !ahora.hecha && String(antes.texto || '') !== String(ahora.texto || '')) {
    // Sigue sin terminar, pero la celda dice otra cosa: «Estado cambiado» (sin estadoEnExcel de antes no se sabe qué decía)
    cambios.push([TIPO_CAMBIO_ESTADO, { despues: elemento.fecha, ...estadoAntesYDespues(antes, ahora) }]);
  }
  const corregida = ahora.corregida && !antes.corregida;
  if (corregida) cambios.push([TIPO_CAMBIO_CORREGIDA, { despues: elemento.fecha }]);
  await store.set(COLECCION_TAREAS, tarea.id, actualizada);
  if (apuntar) {
    for (const [tipo, detalle] of cambios) await apuntarCambioFuente(FUENTE_EXCEL, tipo, actualizada, detalle, hoy);
  }
  return { cambiada: cambios.some(([tipo]) => tipo !== TIPO_CAMBIO_CORREGIDA), corregida, paraApuntar };
}

// Recibe las prácticas leídas (solo de las hojas que se pudieron leer), hoy y las filas de la Agenda de esa misma
// lectura (null si no se pudo leer); sincroniza sus tareas. La primera lectura es una carga inicial: no apunta cambios.
// Lo que no viene (una práctica que desaparece o una hoja que falló) no se toca. Toda práctica leída (nueva o no,
// hecha o no, con cualquier fecha) que no figura en la Agenda queda pendiente de apuntar allí; la que figura deja de
// estarlo. Sin la Agenda de esta lectura no se puede saber: no se cambia ninguna marca.
// Devuelve { primeraLectura, importadas, nuevas, cambiadas, corregidas, paraApuntar }.
async function sincronizarPracticas(leidas, hoy = obtenerHoy(), filasAgenda = null) {
  const ajustes = await leerAjustes();
  const primeraLectura = !ajustes[AJUSTE_ULTIMA_LECTURA_PRACTICAS];
  const apuntar = !primeraLectura;
  const asignaturas = await store.list(COLECCION_ASIGNATURAS);
  const elementos = prepararPracticas(leidas, asignaturas);
  const agenda = filasAgenda ? prepararElementosFuente(FUENTE_EXCEL, filasAgenda, asignaturas) : null;
  const conocidas = (await store.list(COLECCION_TAREAS)).filter(esPractica);
  const resumen = { primeraLectura, importadas: 0, nuevas: 0, cambiadas: 0, corregidas: 0, paraApuntar: 0 };

  for (const elemento of elementos) {
    const conocida = conocidas.find((tarea) => claveDeTarea(tarea) === elemento.clave);
    // Una descartada se reconoce (así no se vuelve a crear) pero no se toca ni se cuenta
    if (conocida && conocida.descartada) continue;
    const enAgenda = Boolean(agenda) && figuraEnAgenda(elemento, agenda);
    if (conocida) {
      const { cambiada, corregida, paraApuntar } = await actualizarPractica(conocida, elemento, apuntar, hoy, Boolean(agenda), enAgenda);
      if (cambiada) resumen.cambiadas++;
      if (corregida) resumen.corregidas++;
      if (paraApuntar) resumen.paraApuntar++;
      continue;
    }
    const paraApuntar = Boolean(agenda) && !enAgenda;
    const nueva = await crearTareaDePractica(elemento, hoy, primeraLectura, paraApuntar);
    resumen.importadas++;
    if (paraApuntar) resumen.paraApuntar++;
    if (!apuntar) continue;
    resumen.nuevas++;
    await apuntarCambioFuente(FUENTE_EXCEL, TIPO_CAMBIO_NUEVA, nueva, { despues: nueva.fecha || null }, hoy);
  }
  await guardarAjuste({ [AJUSTE_ULTIMA_LECTURA_PRACTICAS]: obtenerMomentoActual() });
  return resumen;
}

// Recibe el resumen de una lectura de prácticas; devuelve el texto para el usuario.
function describirResumenPracticas(resumen) {
  const apuntar = resumen.paraApuntar ? ` ${resumen.paraApuntar} por apuntar en la Agenda.` : '';
  if (resumen.primeraLectura) return `Prácticas: ${resumen.importadas} ${resumen.importadas === 1 ? 'importada' : 'importadas'} (carga inicial).${apuntar}`;
  return `Prácticas: ${resumen.nuevas} nuevas, ${resumen.cambiadas} cambiadas, ${resumen.corregidas} corregidas.${apuntar}`;
}

/* ----- Leer y sincronizar ----- */

// Lee las prácticas con el conector, solo si están el nombre del fichero y tu nombre en el Excel. Devuelve lo leído
// ({ ok, motivo?, practicas, avisos? }) o null si no se leen. Se lee ANTES de sincronizar la Agenda: así una fila
// de la Agenda que nombra una práctica de esta misma lectura no crea otra tarea (ver esFilaDePracticasConocidas).
async function leerPracticasParaSincronizar() {
  const ajustes = await leerAjustes();
  if (!String(ajustes.nombreExcel || '').trim() || !String(ajustes.nombreAlumnoExcel || '').trim()) return null;
  try {
    return await fuentes.leerPracticas();
  } catch (error) {
    return { ok: false, motivo: 'No se han podido leer las prácticas.', practicas: [] };
  }
}

// Recibe lo leído (o null) y las filas de la Agenda de esa lectura (null si no se pudo); sincroniza las prácticas.
// Devuelve el texto para la notificación ('' si no se leyeron). Si fallaron, se guarda el motivo (se ve en Estudios
// y en Ajustes) y no se toca nada.
async function sincronizarPracticasLeidas(resultado, filasAgenda) {
  if (!resultado) return '';
  if (!resultado.ok) {
    await guardarAjuste({ [AJUSTE_AVISO_PRACTICAS]: resultado.motivo });
    return `Prácticas: ${resultado.motivo}`;
  }
  const resumen = await sincronizarPracticas(resultado.practicas, obtenerHoy(), filasAgenda);
  // Si una hoja falló, la otra se ha leído igual; el aviso dice cuál
  const aviso = (resultado.avisos || []).join(' ') || null;
  await guardarAjuste({ [AJUSTE_AVISO_PRACTICAS]: aviso });
  return [describirResumenPracticas(resumen), aviso].filter(Boolean).join(' ');
}

/* ----- Interfaz ----- */

// Recibe las tareas; devuelve las prácticas cuya marca en el panel no coincide con lo que dice el Excel (se calcula
// al pintar: sale en cuanto marcas o desmarcas y desaparece cuando vuelven a coincidir).
// No usa ordenarPendientes: esa quita las hechas, y aquí hacen falta (hecha aquí y sin terminar en el Excel).
function listarDiferenciasConElExcel(tareas) {
  const claveFecha = (tarea) => tarea.fecha || FECHA_SIN_FECHA;
  return tareasDeEstudios(tareas)
    .filter((tarea) => esPractica(tarea) && !tarea.descartada && tarea.estadoEnExcel && Boolean(tarea.hecha) !== Boolean(tarea.estadoEnExcel.hecha))
    .sort((a, b) => claveFecha(a).localeCompare(claveFecha(b)) || a.titulo.localeCompare(b.titulo, 'es'));
}

// Recibe una práctica que no coincide con el Excel y las asignaturas; devuelve qué hay que hacer y dónde.
function textoDiferenciaConElExcel(tarea, asignaturas) {
  const donde = [tarea.titulo, etiquetaAsignatura(asignaturas, tarea)].filter(Boolean).join(', ');
  return tarea.hecha ? `Marca "La he terminado" en ${donde}` : `Aquí está pendiente; en el Excel, terminada: ${donde}`;
}

// Recibe una práctica; devuelve sus detalles para la fila de la lista: «Corregida» (solo lectura, sale del Excel)
// y su progreso mientras no está terminada («La estoy terminando»).
function htmlDetallesPractica(tarea) {
  if (!esPractica(tarea)) return '';
  const corregida = tarea.corregida ? '<span class="chip">Corregida</span>' : '';
  const progreso = !tarea.hecha && tarea.progreso ? `<span class="progreso-practica">${escaparHTML(tarea.progreso)}</span>` : '';
  return corregida + progreso;
}

// Recibe los ajustes; devuelve cómo está la lectura de tus prácticas { texto, aviso } (aviso = naranja: hay algo
// que arreglar), y si fue bien, también { leidasEl } para decir cuánto hace (htmlEstadoPracticas).
// Sale en Estado de las fuentes (Estudios) y en Ajustes › Fuentes y copias.
function describirEstadoPracticas(ajustes) {
  if (!String(ajustes.nombreAlumnoExcel || '').trim()) {
    return { texto: 'Prácticas: no se leen hasta que escribas tu nombre en el Excel en Ajustes › Fuentes y copias.', aviso: false };
  }
  if (ajustes[AJUSTE_AVISO_PRACTICAS]) return { texto: `Prácticas, último aviso: ${ajustes[AJUSTE_AVISO_PRACTICAS]}`, aviso: true };
  const momento = ajustes[AJUSTE_ULTIMA_LECTURA_PRACTICAS];
  if (!momento) return { texto: 'Prácticas: sin leer nunca (se leen con «Sincronizar ahora» y el conector).', aviso: false };
  return { texto: `Prácticas: leídas ${describirMomentoRelativo(momento)}.`, aviso: false, leidasEl: momento };
}

// Recibe los ajustes; devuelve el estado de la lectura de tus prácticas como un párrafo (con icono si hay aviso).
function htmlEstadoPracticas(ajustes, id) {
  const { texto, aviso, leidasEl } = describirEstadoPracticas(ajustes);
  // Si fue bien, «hace N min» va en su etiqueta para que se ponga al día cada minuto
  const contenido = leidasEl ? `Prácticas: leídas ${htmlMomentoRelativo(leidasEl)}.` : escaparHTML(texto);
  return `<p class="${aviso ? 'estado-practicas-aviso' : 'apagado'}" id="${id}">${aviso ? ICONO_AVISO : ''}${contenido}</p>`;
}

/* ----- Decisiones del usuario ----- */

// Recibe el id de una práctica pendiente de apuntar en la Agenda: «Ya está en la Agenda con otro nombre».
// Se recuerda (enAgendaConOtroNombre) y no se vuelve a proponer.
async function marcarEnAgendaConOtroNombre(tareaId) {
  const tarea = await store.get(COLECCION_TAREAS, tareaId);
  if (!tarea) return null;
  const recordada = { ...tarea, enAgendaConOtroNombre: true };
  delete recordada.pendienteEnAgenda;
  delete recordada.apuntadaEl;
  await store.set(COLECCION_TAREAS, tareaId, recordada);
  return recordada;
}

// Recibe las prácticas pendientes de apuntar y hoy; las deja todas «Apuntada, en espera» (las que ya lo estaban, igual).
// Devuelve cuántas ha marcado.
async function marcarPracticasApuntadas(tareas, hoy = obtenerHoy()) {
  const sinApuntar = tareas.filter((tarea) => esPracticaPendienteEnAgenda(tarea) && !tarea.apuntadaEl);
  for (const tarea of sinApuntar) await store.set(COLECCION_TAREAS, tarea.id, { ...tarea, apuntadaEl: hoy });
  return sinApuntar.length;
}

// Marca como ya apuntadas todas las prácticas pendientes de la lista (con el filtro de asignatura que haya).
async function marcarPracticasApuntadasDesdeBoton() {
  claveFocoPendiente = 'copiar-todas';
  const tareas = filtrarPorAsignatura(await store.list(COLECCION_TAREAS), estadoEstudios.asignatura);
  const cuantas = await marcarPracticasApuntadas(tareas);
  mostrarNotificacion(cuantas === 1 ? 'Apuntada 1 práctica: queda en espera hasta que una lectura la encuentre en la Agenda.'
    : `Apuntadas ${cuantas} prácticas: quedan en espera hasta que una lectura las encuentre en la Agenda.`);
}

// Recibe el botón «Ya está en la Agenda con otro nombre» y lo apunta.
async function marcarEnAgendaDesdeBoton(boton) {
  claveFocoPendiente = 'copiar-todas';
  const tarea = await marcarEnAgendaConOtroNombre(boton.dataset.tarea);
  if (tarea) mostrarNotificacion(`Entendido: «${tarea.titulo}» ya está en la Agenda. No se vuelve a proponer.`);
}

registrarAcciones({
  'en-agenda-con-otro-nombre': marcarEnAgendaDesdeBoton,
  'marcar-practicas-apuntadas': marcarPracticasApuntadasDesdeBoton
});
