/* =====================================================================
   CALENDARIO «PANEL DE TAREAS»: INTERFAZ (Etapa 6d, parte 2)
   - Fase «Enviando al calendario…» al final de «Sincronizar ahora» y su
     parte del aviso («Calendario: 2 creados, 1 actualizado, 0 borrados.»).
   - Fila «Calendario Panel de tareas» en Estado de las fuentes: cuándo se
     actualizó, cuántos cambios faltan y el último fallo en naranja.
   - «Borrar de todas formas (N eventos)»: solo si la protección retuvo
     borrados. Pide confirmación con el diálogo propio de la página (no
     window.confirm, que en un Artifact no se ve y devuelve false) y guarda
     el permiso con el número de eventos y la fecha: un permiso de otro
     día, o para menos eventos, no sirve para un lote distinto.
   Este fichero debe ir después de 30-pagina-estudios-fuentes.js,
   38-barra-sincronizacion.js y 40-calendario.js.
   ===================================================================== */

const FASE_CALENDARIO = 'calendario';
const ID_FILA_CALENDARIO = 'estado-calendario-panel';
const AVISO_PLEGADA_CALENDARIO = 'Falló el calendario';

// Recibe cuántos cambios faltan; devuelve «Faltan 5 cambios; se enviarán en la próxima sincronización.».
function textoCambiosPorEnviar(cuantos) {
  return cuantos === 1
    ? 'Falta 1 cambio; se enviará en la próxima sincronización.'
    : `Faltan ${cuantos} cambios; se enviarán en la próxima sincronización.`;
}

// Recibe cuántas tareas no se envían porque su entrega ya está en Canvas; devuelve la frase para Estado de las fuentes.
function textoYaEnCanvas(cuantas) {
  return cuantas === 1
    ? '1 no se envía porque ya está en tu calendario de Canvas.'
    : `${cuantas} no se envían porque ya están en tu calendario de Canvas.`;
}

// Recibe el resultado de actualizarCalendarioDelPanel; devuelve su parte del aviso de «Sincronizar ahora».
function describirResultadoCalendario(resultado) {
  if (!resultado.ok) return `Calendario: ${resultado.motivo}`;
  const partes = [
    contarConPalabra(resultado.creados || 0, 'creado', 'creados'),
    contarConPalabra(resultado.actualizados || 0, 'actualizado', 'actualizados'),
    contarConPalabra(resultado.borrados || 0, 'borrado', 'borrados')
  ];
  const faltan = resultado.porEnviar > 0 ? ` ${textoCambiosPorEnviar(resultado.porEnviar)}` : '';
  const aviso = resultado.aviso ? ` ${resultado.aviso}` : '';
  return `Calendario: ${partes.join(', ')}.${faltan}${aviso}`;
}

// Actualiza el calendario como fase «calendario» de la barra de progreso; devuelve su parte del aviso. «Otro
// dispositivo está en ello» no es un fallo (lo hará él). Si algo se corta de verdad, la barra se queda parada.
async function textoDelCalendarioDesdeCabecera() {
  empezarFaseSincronizacion(FASE_CALENDARIO);
  try {
    const resultado = await actualizarCalendarioDelPanel();
    // «Otro dispositivo está en ello» cuenta como bien, pero no se mide: no ha escrito nada
    terminarFaseSincronizacion(FASE_CALENDARIO, resultado.ok || Boolean(resultado.ocupado), { medir: resultado.ok });
    return describirResultadoCalendario(resultado);
  } catch (error) {
    console.error('No se ha podido actualizar el calendario Panel de tareas.', error);
    cortarBarraSincronizacion();
    return 'Calendario: no se ha podido actualizar. Vuelve a probar en un momento.';
  }
}

/* ----- Estado de las fuentes ----- */

// Recibe los ajustes; devuelve el aviso naranja con el último fallo del calendario (o '').
function htmlAvisoCalendarioPanel(ajustes) {
  if (!ajustes[AJUSTE_AVISO_CALENDARIO_PANEL]) return '';
  return `<p class="estado-calendario-aviso" id="estado-calendario-fuentes">${ICONO_AVISO}${escaparHTML(`Calendario, último aviso: ${ajustes[AJUSTE_AVISO_CALENDARIO_PANEL]}`)}</p>`;
}

// Recibe los ajustes; devuelve la fila «Calendario Panel de tareas» de Estado de las fuentes. Fuera de claude.ai dice
// que solo funciona con el conector.
function htmlEstadoCalendarioPanel(ajustes) {
  if (!hayCapacidadesDeClaude()) {
    return `
      <div class="fuente" id="${ID_FILA_CALENDARIO}">
        <div><strong>Calendario Panel de tareas</strong><span class="apagado" id="texto-estado-calendario">${escaparHTML(MOTIVO_CALENDARIO_SOLO_CON_CONECTOR)} Envía lo pendiente con fecha (sin Canvas) a tu calendario «Panel de tareas».</span></div>
      </div>`;
  }
  const actualizado = ajustes[AJUSTE_CALENDARIO_PANEL_EL];
  // HTML: el «hace N min» va en su etiqueta para que se ponga al día cada minuto
  const texto = actualizado
    ? `Actualizado ${htmlMomentoRelativo(actualizado)}. Se actualiza con «Sincronizar ahora»: lo pendiente con fecha, sin Canvas.`
    : 'Sin actualizar nunca: se actualiza con «Sincronizar ahora» (lo pendiente con fecha, sin Canvas).';
  const porEnviar = ajustes[AJUSTE_CALENDARIO_PANEL_POR_ENVIAR] > 0
    ? `<span class="apagado" id="calendario-por-enviar">${escaparHTML(textoCambiosPorEnviar(ajustes[AJUSTE_CALENDARIO_PANEL_POR_ENVIAR]))}</span>` : '';
  const yaEnCanvas = ajustes[AJUSTE_CALENDARIO_PANEL_YA_EN_CANVAS] > 0
    ? `<span class="apagado" id="calendario-ya-en-canvas">${escaparHTML(textoYaEnCanvas(ajustes[AJUSTE_CALENDARIO_PANEL_YA_EN_CANVAS]))}</span>` : '';
  const retenidos = ajustes[AJUSTE_CALENDARIO_PANEL_RETENIDOS];
  const boton = retenidos > 0 ? `
        <div class="botones">
          <button type="button" class="boton" data-accion="borrar-calendario-de-todas-formas" data-eventos="${retenidos}"
            data-clave-foco="borrar-calendario-de-todas-formas"${atributoBotonDeLectura()}>Borrar de todas formas (${retenidos} eventos)</button>
        </div>` : '';
  return `
      <div class="fuente" id="${ID_FILA_CALENDARIO}">
        <div><strong tabindex="-1" data-clave-foco="${ID_FILA_CALENDARIO}">Calendario Panel de tareas</strong><span class="apagado" id="texto-estado-calendario">${texto}</span>${porEnviar}${yaEnCanvas}${htmlAvisoCalendarioPanel(ajustes)}</div>${boton}
      </div>`;
}

/* ----- «Borrar de todas formas» ----- */

// Recibe el botón (con data-eventos = cuántos borrados se retuvieron). Pide confirmación en la página; con «Cancelar»
// no cambia nada. Si se acepta, guarda el permiso { eventos, fecha } y actualiza el calendario en ese momento.
async function borrarCalendarioDeTodasFormasDesdeBoton(boton) {
  if (hayLecturaEnCurso()) return;
  const eventos = Number(boton.dataset.eventos);
  if (!Number.isInteger(eventos) || eventos <= 0) return;
  const aceptado = await pedirConfirmacion({
    titulo: 'Borrar eventos del calendario',
    texto: `Se borrarán ${eventos} eventos del calendario Panel de tareas: los de tareas que ya no están pendientes. Los eventos que no ha creado el panel no se tocan.`,
    aceptar: `Borrar ${eventos} eventos`
  });
  if (!aceptado) return;   // «Cancelar» (o Escape): no se guarda nada ni se toca el calendario
  claveFocoPendiente = ID_FILA_CALENDARIO;   // El botón desaparece al borrar: el foco vuelve a la fila
  await guardarAjuste({ [AJUSTE_CALENDARIO_PANEL_PERMISO]: { eventos, fecha: obtenerHoy() } });
  const texto = await conBarraSincronizacion([FASE_CALENDARIO], () => textoDelCalendarioDesdeCabecera());
  if (texto) mostrarNotificacion(texto);
  programarRepintado();
}

registrarAcciones({
  'borrar-calendario-de-todas-formas': (boton) => borrarCalendarioDeTodasFormasDesdeBoton(boton)
});
