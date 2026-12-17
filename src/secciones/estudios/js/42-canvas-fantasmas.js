/* =====================================================================
   TAREAS «FANTASMA» DE CANVAS (revisión de la versión 15, I-13)
   Mientras «Calendario de Canvas» apuntaba a «Panel de tareas», el lector
   de Canvas convirtió en tareas los eventos que escribe el propio panel.
   Desde la parte 1 ya no puede pasar, pero las que se crearon siguen ahí.
   - Qué es una fantasma: una tarea de Canvas (sin descartar) cuyo idFuente
     es un evento con la marca del panel. Se sabe al actualizar el
     calendario «Panel de tareas» (fase «calendario» de «Sincronizar
     ahora»), que lista sus eventos: se guardan los ids de esas tareas en
     ajustes.canvasFantasmas.
   - No se limpia nada sola (no es una migración sobre la base compartida):
     en Estado de las fuentes › Canvas sale «Limpiar N tareas de prueba de
     Canvas» mientras quede alguna. Las descarta en un solo lote (no las
     borra: así la lectura no las vuelve a crear), con «Deshacer».
   Este fichero debe ir después de 30-pagina-estudios-fuentes.js,
   35-borrar-y-descartar.js y 40-calendario.js.
   ===================================================================== */

const AJUSTE_CANVAS_FANTASMAS = 'canvasFantasmas';

// Recibe las tareas y los ids de los eventos con la marca del panel; devuelve los ids de las tareas fantasma (tareas de
// Canvas sin descartar cuyo idFuente es uno de esos eventos).
function idsDeTareasFantasma(tareas, idsEventosConMarca) {
  const marcados = new Set(idsEventosConMarca || []);   // Set: conjunto para buscar rápido
  return tareas.filter((tarea) => tarea.origen === FUENTE_CANVAS && !tarea.descartada && tarea.idFuente && marcados.has(tarea.idFuente))
    .map((tarea) => tarea.id);
}

// Recibe las tareas y los ajustes; devuelve las fantasma que siguen sin limpiar (las apuntadas que aún existen, siguen
// siendo de Canvas y no están descartadas). Así, si otro dispositivo las limpia, el botón desaparece aquí también.
function tareasFantasmaPendientes(tareas, ajustes) {
  const apuntadas = new Set(Array.isArray(ajustes[AJUSTE_CANVAS_FANTASMAS]) ? ajustes[AJUSTE_CANVAS_FANTASMAS] : []);
  return tareas.filter((tarea) => apuntadas.has(tarea.id) && tarea.origen === FUENTE_CANVAS && !tarea.descartada);
}

// Recibe los ids de las tareas fantasma; las descarta todas en un solo lote y las marca fantasmaDelPanel: así, aunque
// dejen de estar en ajustes.canvasFantasmas (solo guarda las que siguen sin descartar) o su evento desaparezca, nunca
// cuentan para unir con una tarea del Excel (43-union-canvas.js). Devuelve los ids que se han descartado.
async function limpiarTareasFantasma(ids, hoy = obtenerHoy()) {
  const descartadas = [];
  await ejecutarEnLote(async () => {
    for (const id of ids) {
      if (!(await descartarTarea(id, hoy))) continue;
      await store.update(COLECCION_TAREAS, id, { fantasmaDelPanel: true });
      descartadas.push(id);
    }
  });
  return descartadas;
}

// Recibe los ids que devolvió limpiarTareasFantasma y las recupera en un solo lote («Deshacer»), sin la marca.
async function deshacerLimpiezaFantasma(ids) {
  await ejecutarEnLote(async () => {
    for (const id of ids) {
      await recuperarTarea(id);
      await store.update(COLECCION_TAREAS, id, { fantasmaDelPanel: null });
    }
  });
}

/* ----- Interfaz ----- */

// Recibe las tareas y los ajustes; devuelve el botón «Limpiar N tareas de prueba de Canvas» (o '' si no queda ninguna).
function htmlBotonLimpiarFantasmas(tareas, ajustes) {
  const pendientes = tareasFantasmaPendientes(tareas, ajustes);
  if (pendientes.length === 0) return '';
  const texto = `Limpiar ${pendientes.length} ${pendientes.length === 1 ? 'tarea de prueba' : 'tareas de prueba'} de Canvas`;
  return `<button type="button" class="boton" data-accion="limpiar-fantasmas-canvas" data-clave-foco="limpiar-fantasmas-canvas"
    aria-describedby="ayuda-fantasmas-canvas">${escaparHTML(texto)}</button>
    <p class="apagado" id="ayuda-fantasmas-canvas">Son copias de tus propios eventos del calendario «Panel de tareas» que se leyeron como si fueran de Canvas. Se descartan (no se borran), con «Deshacer».</p>`;
}

// «Limpiar N tareas de prueba de Canvas»: las descarta en un lote y ofrece «Deshacer». El foco va a «Leer Canvas ahora».
async function limpiarFantasmasDesdeBoton() {
  const [tareas, ajustes] = await Promise.all([store.list(COLECCION_TAREAS), leerAjustes()]);
  const ids = tareasFantasmaPendientes(tareas, ajustes).map((tarea) => tarea.id);
  if (ids.length === 0) return;
  claveFocoPendiente = 'leer-canvas';
  const limpiadas = await limpiarTareasFantasma(ids);
  mostrarNotificacion(`${limpiadas.length} ${limpiadas.length === 1 ? 'tarea de prueba de Canvas descartada' : 'tareas de prueba de Canvas descartadas'}.`, {
    texto: 'Deshacer',
    alPulsar: async () => {
      await deshacerLimpiezaFantasma(limpiadas);
      mostrarNotificacion('Las tareas de prueba de Canvas han vuelto.');
    }
  });
}

registrarAcciones({
  'limpiar-fantasmas-canvas': () => limpiarFantasmasDesdeBoton()
});

// Recibe lo que devolvió el envío al calendario «Panel de tareas» y los datos con que se hizo; apunta las tareas de
// Canvas que son copias de eventos del panel (I-13), para ofrecer limpiarlas.
async function apuntarFantasmasTrasElCalendario(resultado, datos) {
  if (!resultado.ok || !Array.isArray(resultado.idsConMarca)) return;
  const fantasmas = idsDeTareasFantasma(datos.tasks, resultado.idsConMarca);
  await guardarAjuste({ [AJUSTE_CANVAS_FANTASMAS]: fantasmas.length ? fantasmas : null });
}
