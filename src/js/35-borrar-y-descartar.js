/* =====================================================================
   BORRAR Y DESCARTAR TAREAS
   - Tus tareas (origen Mía) se borran, con «Deshacer». Lo que apuntaba a
     ellas (su nota, el foco, el proyecto vinculado, «¿Es la misma tarea?»)
     se limpia para no dejar referencias rotas, y «Deshacer» lo devuelve.
   - Las del Excel o Canvas no se borran: la siguiente lectura las volvería
     a crear. Se descartan (descartada: true): no salen en las listas, el
     calendario, el foco ni las estadísticas, y las lecturas las reconocen
     pero no las tocan. Se recuperan en Estudios › Descartadas.
   - Una descartada se puede «Quitar de la lista» (revisión de la versión 14):
     sigue guardada y descartada (así las lecturas siguen sin crearla otra
     vez), con ocultaEnDescartadas: true, y deja de salir en «Descartadas».
     Se ve con «Ver ocultas (N)», desde donde se recupera o vuelve a la lista.
   Mismo criterio que los pasos descartados de los proyectos.
   ===================================================================== */

/* ----- Datos ----- */

// Recibe una tarea y devuelve true si viene de una fuente (Excel o Canvas): esas se descartan, no se borran.
function seDescartaEnVezDeBorrar(tarea) {
  return tarea.origen === FUENTE_EXCEL || tarea.origen === FUENTE_CANVAS;
}

// Recibe el id de una tarea tuya y hoy; la borra y limpia lo que apuntaba a ella:
// - su nota (si tenía);
// - «Para hoy», si estaba elegida;
// - el foco de hoy, si era la elegida (el día vuelve a proponer); en los demás días, el id se vacía;
// - el proyecto vinculado (tareaEstudiosId) y la sugerencia «¿Es la misma tarea?» de las tareas de la fuente.
// Las copias «hechas» de una tarea repetida se quedan: son el historial de lo que hiciste.
// Devuelve el registro para deshacerlo ({ tarea, originales: [{ coleccion, documento }] }) o null.
async function borrarTareaPropia(tareaId, hoy = obtenerHoy()) {
  const tarea = await store.get(COLECCION_TAREAS, tareaId);
  if (!tarea || seDescartaEnVezDeBorrar(tarea)) return null;
  const originales = [];
  // Guarda el documento tal como estaba (para «Deshacer») y lo cambia o, con cambiado = null, lo quita
  const cambiar = async (coleccion, documento, cambiado) => {
    originales.push({ coleccion, documento });
    if (cambiado) await store.set(coleccion, documento.id, cambiado);
    else await store.remove(coleccion, documento.id);
  };
  for (const foco of await store.list(COLECCION_FOCO)) {
    if (foco.id === hoy && foco.tareaElegidaId === tareaId) {
      await cambiar(COLECCION_FOCO, foco, null);
    } else if (foco.tareaElegidaId === tareaId || foco.tareaPropuestaId === tareaId) {
      const limpio = { ...foco };
      if (limpio.tareaElegidaId === tareaId) limpio.tareaElegidaId = null;
      if (limpio.tareaPropuestaId === tareaId) limpio.tareaPropuestaId = null;
      await cambiar(COLECCION_FOCO, foco, limpio);
    }
  }
  // Si estaba elegida para «Para hoy», sale de ahí (y vuelve con «Deshacer»)
  for (const elegido of await store.list(COLECCION_PARA_HOY)) {
    if (elegido.refId === tareaId) await cambiar(COLECCION_PARA_HOY, elegido, null);
  }
  await limpiarSeccionesAlBorrarTarea(tareaId, cambiar);  // Su nota (Estudios), el proyecto vinculado (Proyectos)
  for (const otra of await store.list(COLECCION_TAREAS)) {
    if (otra.posibleMismaQue !== tareaId) continue;
    const sinSugerencia = { ...otra };
    delete sinSugerencia.posibleMismaQue;
    await cambiar(COLECCION_TAREAS, otra, sinSugerencia);
  }
  await store.remove(COLECCION_TAREAS, tareaId);
  return { tarea, originales };
}

// Recibe lo que devolvió borrarTareaPropia y lo deshace: vuelve la tarea y todo lo que se cambió, tal cual estaba.
async function restaurarTareaBorrada({ tarea, originales }) {
  await store.set(COLECCION_TAREAS, tarea.id, tarea);
  for (const { coleccion, documento } of originales) await store.set(coleccion, documento.id, documento);
}

// «Descartar» no borra el documento de paraHoy: la fila sale porque se filtran las descartadas y reaparece al restaurar.
// Recibe el id de una tarea del Excel o de Canvas y hoy; la descarta, y con ella su pareja de Canvas si está unida
// (43-union-canvas.js), en un solo lote. Devuelve la tarea descartada o null.
async function descartarTarea(tareaId, hoy = obtenerHoy()) {
  const tarea = await store.get(COLECCION_TAREAS, tareaId);
  if (!tarea || !seDescartaEnVezDeBorrar(tarea)) return null;
  const descartada = { ...tarea, descartada: true, descartadaEl: hoy };
  await ejecutarEnLote(async () => {
    await store.set(COLECCION_TAREAS, tareaId, descartada);
    for (const pareja of await tareasUnidasA(tareaId)) {
      if (!pareja.descartada) await store.set(COLECCION_TAREAS, pareja.id, { ...pareja, descartada: true, descartadaEl: hoy });
    }
  });
  return descartada;
}

// Recibe el id de una tarea descartada y la recupera: vuelve a las listas y a las estadísticas (también si estaba oculta).
// Su pareja de Canvas, si está unida y descartada, vuelve con ella (en el mismo lote).
async function recuperarTarea(tareaId) {
  const tarea = await store.get(COLECCION_TAREAS, tareaId);
  if (!tarea) return;
  const sinMarcas = (documento) => {
    const recuperada = { ...documento };
    delete recuperada.descartada;
    delete recuperada.descartadaEl;
    delete recuperada.ocultaEnDescartadas;
    return recuperada;
  };
  await ejecutarEnLote(async () => {
    await store.set(COLECCION_TAREAS, tareaId, sinMarcas(tarea));
    for (const pareja of await tareasUnidasA(tareaId)) {
      if (pareja.descartada) await store.set(COLECCION_TAREAS, pareja.id, sinMarcas(pareja));
    }
  });
}

// Recibe el id de una tarea descartada y si se oculta; la quita de «Descartadas» (true) o la devuelve a la lista
// (false). Sigue descartada: las lecturas no la vuelven a crear. Devuelve la tarea cambiada o null.
async function cambiarDescartadaOculta(tareaId, oculta) {
  const tarea = await store.get(COLECCION_TAREAS, tareaId);
  if (!tarea || !tarea.descartada) return null;
  const cambiada = { ...tarea };
  if (oculta) cambiada.ocultaEnDescartadas = true;
  else delete cambiada.ocultaEnDescartadas;
  await store.set(COLECCION_TAREAS, tareaId, cambiada);
  return cambiada;
}

// Recibe los ids de las descartadas que se ven en «Descartadas»; las quita todas de la lista en un solo lote
// (ocultaEnDescartadas, como «Quitar de la lista»). Solo cambia las que siguen descartadas y en la lista: otro
// dispositivo puede haber recuperado o quitado alguna mientras se confirmaba. Se cambia campo a campo (update) para
// no pisar lo que otro dispositivo guarde en la misma tarea. Devuelve los ids cambiados (para «Deshacer»).
async function quitarDescartadasDeLaLista(ids) {
  const cambiadas = [];
  await ejecutarEnLote(async () => {
    for (const id of ids) {
      const tarea = await store.get(COLECCION_TAREAS, id);
      if (!tarea || !tarea.descartada || tarea.ocultaEnDescartadas) continue;
      await store.update(COLECCION_TAREAS, id, { ocultaEnDescartadas: true });
      cambiadas.push(id);
    }
  });
  return cambiadas;
}

// Recibe los ids que quitó quitarDescartadasDeLaLista; las devuelve a «Descartadas» («Deshacer»). Las que entretanto
// se recuperaron o se devolvieron (también desde otro dispositivo) no se tocan. Devuelve cuántas han vuelto.
async function devolverDescartadasALaLista(ids) {
  let devueltas = 0;
  await ejecutarEnLote(async () => {
    for (const id of ids) {
      const tarea = await store.get(COLECCION_TAREAS, id);
      if (!tarea || !tarea.descartada || !tarea.ocultaEnDescartadas) continue;
      await store.update(COLECCION_TAREAS, id, { ocultaEnDescartadas: null });  // null = quitar el campo
      devueltas += 1;
    }
  });
  return devueltas;
}

// Recibe todas las colecciones; devuelve los datos para pintar las páginas: las tareas descartadas salen de
// datos.tasks (y con ellas sus notas y sus cambios de las fuentes) y quedan aparte en datos.tareasDescartadas.
// Así ninguna lista, gráfica ni estadística las cuenta sin tener que acordarse de filtrarlas una a una.
function apartarDescartadas(datos) {
  const descartadas = datos.tasks.filter((tarea) => tarea.descartada);
  const ids = new Set(descartadas.map((tarea) => tarea.id));  // Set: conjunto para buscar rápido
  return {
    ...datos,
    tasks: datos.tasks.filter((tarea) => !tarea.descartada),
    tareasDescartadas: descartadas,
    notas: datos.notas.filter((nota) => !ids.has(nota.tareaId)),
    cambiosFuentes: datos.cambiosFuentes.filter((cambio) => !ids.has(cambio.tareaId))
  };
}

// Recibe todas las colecciones; devuelve los datos tal como los enseñan las páginas: sin las tareas descartadas (ver
// apartarDescartadas) y después de lo que aparta cada sección (prepararDatos; por ejemplo, las de Canvas unidas a una
// del Excel). No cambia las colecciones que recibe.
function prepararColeccionesParaPintar(colecciones) {
  return prepararDatosDeSecciones(apartarDescartadas(colecciones));
}

// Devuelve todas las colecciones listas para pintar (ver prepararColeccionesParaPintar).
async function leerDatosParaPintar() {
  return prepararColeccionesParaPintar(await leerTodasLasColecciones());
}

/* ----- Interfaz ----- */

// Recibe una tarea; devuelve su botón «Borrar» (tuya) o «Descartar» (del Excel o de Canvas).
function htmlBotonBorrarODescartar(tarea) {
  const id = escaparHTML(tarea.id);
  const titulo = escaparHTML(tarea.titulo);
  if (seDescartaEnVezDeBorrar(tarea)) {
    return `<button type="button" class="boton" data-accion="descartar-tarea" data-tarea="${id}" data-clave-foco="descartar-${id}"
      aria-label="Descartar «${titulo}» (viene ${tarea.origen === FUENTE_EXCEL ? 'del Excel' : 'de Canvas'}: se oculta, no se borra)">Descartar</button>`;
  }
  return `<button type="button" class="boton" data-accion="borrar-tarea-propia" data-tarea="${id}" data-clave-foco="borrar-tarea-${id}"
    aria-label="Borrar «${titulo}»">Borrar</button>`;
}

// Recibe el botón pulsado; si está en una fila de una lista, pasa el foco a la casilla de esa fila. Al desaparecer
// la fila, el repintado lo lleva a la casilla que ocupa su sitio (ver recordarFoco), sin mover la página.
function dejarFocoEnLaFila(boton) {
  if (boton.closest('form')) return;  // Desde «Editar», el foco lo decide cerrarEdicionDe
  const casilla = boton.closest('.fila-tarea')?.querySelector('input[type="checkbox"]');
  if (casilla && boton.closest('[data-lista]')) casilla.focus({ preventScroll: true });
}

// Recibe el id de la tarea que desaparece; cada sección (Estudios, Hogar…) cierra su edición si la estaba editando
// (enganche alQuitarTarea).
function cerrarEdicionDe(tareaId) {
  avisarSeccionesAlQuitarTarea(tareaId);
}

// Recibe el botón «Borrar» de una tarea tuya: la borra y ofrece «Deshacer».
async function borrarTareaDesdeBoton(boton) {
  const tareaId = boton.dataset.tarea;
  dejarFocoEnLaFila(boton);
  cerrarEdicionDe(tareaId);
  const registro = await borrarTareaPropia(tareaId);
  if (!registro) return;
  mostrarNotificacion(`Tarea borrada: «${registro.tarea.titulo}».`, {
    texto: 'Deshacer',
    alPulsar: async () => {
      await restaurarTareaBorrada(registro);
      mostrarNotificacion(`«${registro.tarea.titulo}» ha vuelto.`);
    }
  });
}

// Recibe el botón «Descartar» de una tarea del Excel o de Canvas: la oculta y ofrece «Deshacer».
async function descartarTareaDesdeBoton(boton) {
  const tareaId = boton.dataset.tarea;
  dejarFocoEnLaFila(boton);
  cerrarEdicionDe(tareaId);
  const tarea = await descartarTarea(tareaId);
  if (!tarea) return;
  mostrarNotificacion(`Descartada: «${tarea.titulo}». Puedes recuperarla en Estudios › Descartadas.`, {
    texto: 'Deshacer',
    alPulsar: async () => {
      await recuperarTarea(tareaId);
      mostrarNotificacion(`«${tarea.titulo}» ha vuelto.`);
    }
  });
}

// Recibe el botón «Quitar de la lista» de una descartada: la oculta y ofrece «Deshacer». El foco va a «Ver ocultas».
async function quitarDescartadaDesdeBoton(boton) {
  claveFocoPendiente = 'ver-ocultas';
  const tarea = await cambiarDescartadaOculta(boton.dataset.tarea, true);
  if (!tarea) return;
  mostrarNotificacion(`Quitada de Descartadas: «${tarea.titulo}». Sigue sin volver a crearse; está en «Ver ocultas».`, {
    texto: 'Deshacer',
    alPulsar: async () => {
      await cambiarDescartadaOculta(tarea.id, false);
      mostrarNotificacion(`«${tarea.titulo}» ha vuelto a Descartadas.`);
    }
  });
}

// «Quitar todas de la lista»: pide confirmación en la página con cuántas son (las filas que se ven, con sus títulos),
// las quita y ofrece «Deshacer». Con «Cancelar» no cambia nada. El foco va a «Ver ocultas».
async function quitarTodasDescartadasDesdeBoton() {
  const filas = buscarTodos('[data-lista="tareas-descartadas"] [data-accion="quitar-descartada"]');
  const ids = filas.map((boton) => boton.dataset.tarea);
  if (ids.length === 0) return;
  const titulos = filas.map((boton) => boton.closest('.fila-tarea').querySelector('.fila-tarea-titulo').textContent);
  const cuantas = contarConPalabra(ids.length, 'descartada', 'descartadas');
  const aceptado = await pedirConfirmacionConLista({
    titulo: 'Quitar todas de la lista',
    texto: `Se quitarán ${cuantas} de la lista. No se borran: siguen descartadas (las lecturas no las vuelven a crear) y las verás en «Ver ocultas».`,
    aceptar: `Quitar ${ids.length} de la lista`,
    secciones: [{ titulo: 'Se quitan', elementos: titulos }]
  });
  if (!aceptado) return;   // «Cancelar» (o Escape): no se toca nada
  claveFocoPendiente = 'ver-ocultas';
  const cambiadas = await quitarDescartadasDeLaLista(ids);
  if (cambiadas.length === 0) return;
  mostrarNotificacion(`${contarConPalabra(cambiadas.length, 'descartada quitada', 'descartadas quitadas')} de la lista. Siguen sin volver a crearse; están en «Ver ocultas».`, {
    texto: 'Deshacer',
    alPulsar: async () => {
      claveFocoPendiente = 'quitar-todas-descartadas';
      const devueltas = await devolverDescartadasALaLista(cambiadas);
      mostrarNotificacion(`${contarConPalabra(devueltas, 'ha vuelto', 'han vuelto')} a Descartadas.`);
    }
  });
}

// Recibe el botón «Volver a Descartadas» de una oculta y la devuelve a la lista de descartadas.
async function devolverADescartadasDesdeBoton(boton) {
  claveFocoPendiente = 'ver-ocultas';
  const tarea = await cambiarDescartadaOculta(boton.dataset.tarea, false);
  if (tarea) mostrarNotificacion(`«${tarea.titulo}» ha vuelto a Descartadas.`);
}

registrarAcciones({
  'borrar-tarea-propia': borrarTareaDesdeBoton,
  'descartar-tarea': descartarTareaDesdeBoton,
  'quitar-descartada': quitarDescartadaDesdeBoton,
  'quitar-todas-descartadas': () => quitarTodasDescartadasDesdeBoton(),
  'devolver-a-descartadas': devolverADescartadasDesdeBoton
});
