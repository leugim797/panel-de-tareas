/* ----- Página Estudios: fuentes (Excel y Canvas, solo lectura) ----- */

// Lo que el usuario está haciendo con las fuentes (no se guarda)
const estadoFuentes = {
  pegandoExcel: false,         // Cuadro para pegar las filas de la Agenda abierto
  asignandoDeCanvas: null      // Id de la tarea de Canvas «sin asignatura» cuyo formulario «Asignar» está abierto
};
// Cómo se llama cada tipo de cambio en cada fuente (en el Excel son filas; en Canvas, tareas)
const NOMBRES_CAMBIO = {
  [FUENTE_EXCEL]: { [TIPO_CAMBIO_NUEVA]: 'Fila nueva', [TIPO_CAMBIO_FECHA]: 'Fecha cambiada', [TIPO_CAMBIO_ELIMINADA]: 'Fila eliminada' },
  [FUENTE_CANVAS]: { [TIPO_CAMBIO_NUEVA]: 'Tarea nueva', [TIPO_CAMBIO_FECHA]: 'Fecha cambiada', [TIPO_CAMBIO_ELIMINADA]: 'Ya no está' }
};
// Los cambios de las prácticas del Excel se nombran aparte (no son filas de la Agenda)
const NOMBRES_CAMBIO_PRACTICAS = {
  [TIPO_CAMBIO_NUEVA]: 'Práctica nueva', [TIPO_CAMBIO_FECHA]: 'Fecha cambiada', [TIPO_CAMBIO_HECHA_EN_EXCEL]: 'Terminada en el Excel',
  [TIPO_CAMBIO_PENDIENTE_EN_EXCEL]: 'Sin terminar en el Excel', [TIPO_CAMBIO_CORREGIDA]: 'Corregida', [TIPO_CAMBIO_ESTADO]: 'Estado cambiado'
};
const NOMBRE_FUENTE_CORTO = { [FUENTE_EXCEL]: 'Excel', [FUENTE_CANVAS]: 'Canvas' };
const TEXTO_SIN_LEER = 'sin leer nunca';
// Aviso corto de «Pendientes de apuntar» plegada (la tarjeta solo sale si hay algo que apuntar o actualizar)
const AVISO_PLEGADA_PENDIENTES = 'Falta pasarlo al Excel';
// Aviso corto de «Estado de las fuentes» plegada cuando la última lectura de prácticas falló (dentro sale el motivo entero)
const AVISO_PLEGADA_PRACTICAS = 'Falló la lectura de prácticas';
// Y cuando la última lectura de Canvas con el conector falló
const AVISO_PLEGADA_CANVAS = 'Falló la lectura de Canvas';
// Motivo de la última lectura de Canvas con el conector que falló (null si fue bien). Ver MODELO_DATOS.md · ajustes
const AJUSTE_AVISO_CANVAS = 'avisoCanvas';
// Ids de las tareas que la última lectura de Canvas trajo sin asignatura conocida. Ver MODELO_DATOS.md · ajustes
const AJUSTE_CANVAS_SIN_ASIGNATURA = 'canvasSinAsignatura';

// Recibe el momento ISO de la última lectura (o nada) y hoy; devuelve los días que han pasado (o null si nunca).
function diasDesdeLectura(momento, hoy) {
  return momento ? contarDiasEntre(fechaAISO(new Date(momento)), hoy) : null;
}

// Recibe el momento ISO de la última lectura (o nada); devuelve en HTML «Leído hoy a las 10:42 (hace 3 h)», «Leído
// ayer a las 22:15», «Leído hace 3 días» o «Sin leer nunca». No dice cómo se leyó: el Excel y Canvas se leen con
// el conector en claude.ai y a mano fuera de él.
function htmlUltimaLectura(momento) {
  const cuando = htmlMomentoRelativo(momento);
  return cuando ? `Leído ${cuando}` : 'Sin leer nunca';
}

// Recibe la fuente, el momento de su última lectura y hoy; devuelve cómo se ve en la línea de estado:
// { largo: «Excel: hace 3 días», corto: «Excel 3 d», aviso, desactualizada } (aviso = naranja: nunca leída o desactualizada).
function describirEstadoFuente(fuente, momento, hoy) {
  const nombre = NOMBRE_FUENTE_CORTO[fuente];
  const dias = diasDesdeLectura(momento, hoy);
  if (dias === null) return { largo: `${nombre}: ${TEXTO_SIN_LEER}`, corto: `${nombre} ${TEXTO_SIN_LEER}`, aviso: true, desactualizada: false };
  const desactualizada = dias >= valorAjuste('diasFuenteDesactualizada');  // A partir de N días (Ajustes)
  // En móvil se acorta: «hoy», «ayer» o «3 d»
  const cuando = dias <= 1 ? describirHaceCuanto(dias) : `${dias} d`;
  return { largo: `${nombre}: ${describirHaceCuanto(dias)}${desactualizada ? ' · desactualizado' : ''}`, corto: `${nombre} ${cuando}`, aviso: desactualizada, desactualizada };
}

// Recibe los estados de las fuentes y añade «desactualizado» al texto corto (el del móvil) una sola vez,
// tras la última fuente desactualizada («Excel 12 d · Canvas 30 d desactualizados»): así cabe en una línea.
function anadirAvisoCorto(estados) {
  const desactualizadas = estados.filter((estado) => estado.desactualizada);
  if (desactualizadas.length === 0) return;
  desactualizadas[desactualizadas.length - 1].corto += desactualizadas.length === 1 ? ' desactualizado' : ' desactualizados';
}

// Recibe los ajustes; devuelve la línea de estado de las fuentes («Excel: hace 3 días · Canvas: hoy»).
// Es un solo botón que lleva al bloque completo; en móvil se ve el texto corto y nunca pasa a dos líneas.
function htmlLineaEstadoFuentes(ajustes) {
  const hoy = obtenerHoy();
  const estados = [FUENTE_EXCEL, FUENTE_CANVAS].map((fuente) => describirEstadoFuente(fuente, ajustes[AJUSTE_ULTIMA_LECTURA[fuente]], hoy));
  anadirAvisoCorto(estados);
  const partes = estados.map((estado) => `
    <span class="estado-fuente${estado.aviso ? ' estado-fuente-aviso' : ''}">${estado.aviso ? ICONO_AVISO : ''}<span class="texto-largo">${escaparHTML(estado.largo)}</span><span class="texto-corto">${escaparHTML(estado.corto)}</span></span>`);
  const resumen = estados.map((estado) => estado.largo).join(' · ');
  return `
    <button type="button" class="linea-estado-fuentes" data-accion="ir-a-fuentes" data-clave-foco="linea-estado-fuentes"
      aria-label="Fuentes: ${escaparHTML(resumen)}. Ir a Estado de las fuentes">${partes.join('<span class="separador-estado" aria-hidden="true"> · </span>')}</button>`;
}

// Recibe los ajustes; devuelve «Estado de las fuentes»: el Excel, Canvas (con el conector o el .ics a mano), las carpetas
// del aula y el calendario «Panel de tareas» de Google Calendar.
// tareas: todas (también descartadas y unidas), para el botón de las fantasma y las uniones ambiguas.
function htmlEstadoFuentes(ajustes, tareas = [], asignaturas = []) {
  const formularioPegar = estadoFuentes.pegandoExcel ? `
    <form class="formulario" id="form-pegar-excel" novalidate>
      <div class="campo">
        <label for="pegar-excel-texto">Filas de la hoja Agenda (Asignatura, Asunto, Fecha)</label>
        <textarea id="pegar-excel-texto" name="texto" rows="6" data-clave-foco="pegar-excel-texto" aria-describedby="pegar-excel-ayuda"></textarea>
        <p class="ayuda" id="pegar-excel-ayuda">Selecciona las filas en el Excel, cópialas y pégalas aquí. La cabecera y las filas vacías se saltan solas.</p>
      </div>
      <div class="botones">
        <button type="submit" class="boton boton-primario"${atributoBotonDeLectura()}>Leer filas</button>
        <button type="button" class="boton" data-accion="cancelar-pegar-excel">Cancelar</button>
      </div>
    </form>` : '';
  return `
    <section class="tarjeta" aria-labelledby="titulo-fuentes" data-plegable="estado-fuentes"${htmlAvisoPlegadaFuentes(ajustes)}>
      <h2 id="titulo-fuentes" tabindex="-1" data-clave-foco="titulo-fuentes">Estado de las fuentes</h2>
      <p class="apagado">De dónde salen las tareas. Solo se leen: el panel nunca escribe en el Excel ni en Canvas.</p>
      <div class="fuente">
        <div><strong>Excel de clase</strong><span class="apagado">${htmlUltimaLectura(ajustes[AJUSTE_ULTIMA_LECTURA[FUENTE_EXCEL]])}. En claude.ai se lee solo con «Sincronizar ahora» (la hoja Agenda y tus prácticas, con el conector de Microsoft 365). A mano: pega las filas de la Agenda o elige un .csv.</span>
          ${htmlExcelGuardado(ajustes)}
          ${htmlEstadoPracticas(ajustes, 'estado-practicas-fuentes')}</div>
        <div class="botones">
          <button type="button" class="boton boton-info" data-accion="pegar-excel" data-clave-foco="pegar-excel" aria-expanded="${estadoFuentes.pegandoExcel}"${atributoBotonDeLectura()}>Pegar filas de la Agenda</button>
          <button type="button" class="boton" data-accion="csv-excel"${atributoBotonDeLectura()}>Elegir un .csv</button>
        </div>
      </div>
      ${formularioPegar}
      <div class="fuente">
        <div><strong>Canvas</strong><span class="apagado">${htmlUltimaLectura(ajustes[AJUSTE_ULTIMA_LECTURA[FUENTE_CANVAS]])}. Se lee de tu calendario de Canvas en Google Calendar; solo entregas con fecha, sin notas. A mano: descarga el .ics desde el calendario de Canvas y súbelo (el enlace no se guarda, solo se lee el fichero).</span>
          ${htmlAvisoCanvas(ajustes)}${htmlAvisoUnionesAmbiguas(tareas, asignaturas, ajustes)}${htmlCanvasSinAsignatura(tareas, asignaturas, ajustes)}</div>
        <div class="botones">
          <button type="button" class="boton boton-info" data-accion="leer-canvas" data-clave-foco="leer-canvas"${atributoBotonDeLectura()}>Leer Canvas ahora</button>
          <button type="button" class="boton" data-accion="subir-ics" data-clave-foco="subir-ics"${atributoBotonDeLectura()}>Subir el .ics de Canvas</button>
          ${htmlBotonLimpiarFantasmas(tareas, ajustes)}
        </div>
      </div>
      ${htmlEstadoCarpetas(ajustes)}
      ${htmlEstadoCalendarioPanel(ajustes)}
    </section>`;
}

// Recibe los ajustes; devuelve los atributos con lo corto de «Estado de las fuentes» plegada (o '' si no hay nada):
// en naranja, la última lectura de prácticas, Canvas, carpetas o calendario que falló; en azul, el recuento de carpetas.
function htmlAvisoPlegadaFuentes(ajustes) {
  const avisos = avisosDeLasFuentes(ajustes);
  // El recuento de carpetas es información, no un fallo: va en azul y no hace que «Sincronizar ahora» espere a la ×
  // (sincronizacionPideAtencion). Sale en casi todas las revisiones (I-19 y M-07, 11 nov)
  return (avisos.length ? ` data-aviso-plegada="${escaparHTML(avisos.join(' · '))}"` : '')
    + (ajustes[AJUSTE_AVISO_RECUENTO_CARPETAS] ? ` data-info-plegada="${escaparHTML(AVISO_PLEGADA_RECUENTO_CARPETAS)}"` : '');
}

// Recibe los ajustes; devuelve los avisos cortos de las fuentes cuya última lectura falló o avisó (lista vacía si nada).
function avisosDeLasFuentes(ajustes) {
  return [
    describirEstadoPracticas(ajustes).aviso ? AVISO_PLEGADA_PRACTICAS : '',
    ajustes[AJUSTE_AVISO_CANVAS] ? AVISO_PLEGADA_CANVAS : '',
    ajustes.avisoCarpetas ? 'Falló la revisión de carpetas' : '',
    ajustes[AJUSTE_AVISO_CALENDARIO_PANEL] ? AVISO_PLEGADA_CALENDARIO : ''
  ].filter(Boolean);
}

// Dice si el resultado de «Sincronizar ahora» pide atención: alguna fase falló o se cortó, o Estado de las fuentes
// tiene un aviso naranja (una lectura que avisó o uniones con Canvas ambiguas). Entonces el aviso espera a la ×.
async function sincronizacionPideAtencion() {
  if (ultimaSincronizacionFallo()) return true;
  const [ajustes, tareas, asignaturas] = await Promise.all([leerAjustes(), store.list(COLECCION_TAREAS), store.list(COLECCION_ASIGNATURAS)]);
  return avisosDeLasFuentes(ajustes).length > 0 || htmlAvisoUnionesAmbiguas(tareas, asignaturas, ajustes) !== '';
}

// Recibe los ajustes; devuelve el motivo de la última lectura de Canvas que falló, en naranja con icono (o '').
function htmlAvisoCanvas(ajustes) {
  if (!ajustes[AJUSTE_AVISO_CANVAS]) return '';
  return `<p class="estado-canvas-aviso" id="estado-canvas-fuentes">${ICONO_AVISO}${escaparHTML(`Canvas, último aviso: ${ajustes[AJUSTE_AVISO_CANVAS]}`)}</p>`;
}

// Recibe un cambio; devuelve qué cambió, con lo de antes y lo de ahora: «Fecha: 12 nov → 15 nov», «Estado: No he
// empezado → La he terminado», «Revisión: sin corregir → corregida». Los cambios apuntados antes del 6 nov no guardan
// el estado anterior: de ellos se enseña la fecha, como entonces.
function describirDetalleDeCambio(cambio) {
  const { antes, despues, estadoAntes, estadoDespues } = cambio.detalle || {};
  const corta = (fecha) => (fecha ? formatearFechaCorta(fecha) : 'sin fecha');
  const estado = (texto) => texto || 'vacío';
  if (cambio.tipo === TIPO_CAMBIO_FECHA) return `Fecha: ${corta(antes)} → ${corta(despues)}`;
  if (cambio.tipo === TIPO_CAMBIO_ELIMINADA) return 'sigue en tu panel; tú decides si se queda';
  if (cambio.tipo === TIPO_CAMBIO_CORREGIDA) return 'Revisión: sin corregir → corregida';
  if (typeof estadoDespues === 'string') return `Estado: ${estado(estadoAntes)} → ${estado(estadoDespues)}`;
  return despues ? `Fecha: ${corta(despues)}` : '';
}

// Recibe un cambio, las tareas y las asignaturas; devuelve su línea («Fecha cambiada · Matemáticas · Fecha: 3 nov → 4 nov»).
function htmlCambioFuente(cambio, tareas, asignaturas) {
  const tarea = tareas.find((candidata) => candidata.id === cambio.tareaId);
  const asignatura = tarea ? etiquetaAsignatura(asignaturas, tarea) : '';
  const detalle = [asignatura, describirDetalleDeCambio(cambio)].filter(Boolean).join(' · ');
  return `
    <li class="cambio-fuente">
      <span class="cambio-tipo">${escaparHTML((cambio.hoja === HOJA_PRACTICAS ? NOMBRES_CAMBIO_PRACTICAS : NOMBRES_CAMBIO[cambio.fuente])[cambio.tipo])}</span>
      <span class="chip">${NOMBRE_FUENTE_CORTO[cambio.fuente]}</span>
      <span class="cambio-titulo">${escaparHTML(cambio.titulo)}</span>
      <span class="apagado">${escaparHTML(detalle)}</span>
    </li>`;
}

// Recibe los cambios, las tareas y las asignaturas; devuelve «Cambios desde la última lectura» (o '' si no hay sin ver).
function htmlCambiosFuentes(cambios, tareas, asignaturas) {
  const sinVer = cambios.filter((cambio) => !cambio.visto).sort((a, b) => b.fecha.localeCompare(a.fecha));
  if (sinVer.length === 0) return '';
  return `
    <section class="tarjeta" aria-labelledby="titulo-cambios-fuentes" data-plegable="cambios-fuentes">
      <div class="tarjeta-cabecera"><h2 id="titulo-cambios-fuentes">Cambios desde la última lectura</h2><span class="apagado">${sinVer.length}</span></div>
      <p class="apagado">Excel y Canvas. Se comparan por asignatura y título.</p>
      <ul class="lista-cambios">${sinVer.map((cambio) => htmlCambioFuente(cambio, tareas, asignaturas)).join('')}</ul>
      <button type="button" class="boton" data-accion="marcar-cambios-vistos">Marcar todo como visto</button>
    </section>`;
}

// Recibe los ajustes; devuelve el enlace «Abrir el Excel» (el de Ajustes) o cómo añadirlo.
function htmlAbrirExcel(ajustes) {
  const direccion = ajustes.enlaces && ajustes.enlaces.excel && validarURL(ajustes.enlaces.excel);
  return direccion
    ? `<a class="boton" href="${escaparHTML(direccion)}" target="_blank" rel="noopener">Abrir el Excel</a>`
    : '<a class="boton" href="#ajustes">Añadir el enlace del Excel</a>';
}

// Recibe una tarea pendiente de apuntar y las asignaturas; devuelve su fila con «Copiar fila» y «Ya la apunté»
// (o, si ya está apuntada, «Apuntada, en espera»). Las tuyas pueden volver a «Mía»; las prácticas no (vienen del
// Excel), pero pueden estar ya en la Agenda con otro nombre.
function htmlFilaPendienteDeApuntar(tarea, asignaturas) {
  const id = escaparHTML(tarea.id);
  const titulo = escaparHTML(tarea.titulo);
  const comoSeCopia = lineasParaElExcel([tarea], asignaturas)[0].split(SEPARADOR_TABULADOR).join(' | ');
  const otra = esPractica(tarea)
    ? `<button type="button" class="boton" data-accion="en-agenda-con-otro-nombre" data-tarea="${id}" aria-label="«${titulo}» ya está en la Agenda con otro nombre">Ya está en la Agenda con otro nombre</button>`
    : `<button type="button" class="boton" data-accion="devolver-a-mia" data-tarea="${id}" aria-label="Devolver «${titulo}» a Mía">Devolver a Mía</button>`;
  const acciones = tarea.apuntadaEl
    ? `<span class="etiqueta-espera">Apuntada, en espera</span>${otra}`
    : `<button type="button" class="boton" data-accion="ya-la-apunte" data-tarea="${id}" data-clave-foco="apuntada-${id}" aria-label="Ya apunté «${titulo}»">Ya la apunté</button>${esPractica(tarea) ? otra : ''}`;
  return `
    <li class="pendiente-apuntar">
      <div class="fila-movimiento-texto">
        <span>${titulo} <span class="chip">${esPractica(tarea) ? 'Práctica' : tarea.evaluable ? 'Evaluable' : 'No evaluable'}</span></span>
        <span class="apagado">Se copia como: ${escaparHTML(comoSeCopia)}</span>
      </div>
      <div class="botones">
        <button type="button" class="boton" data-accion="copiar-fila" data-tarea="${id}" aria-label="Copiar la fila de «${escaparHTML(tarea.titulo)}»">Copiar fila</button>
        ${acciones}
      </div>
    </li>`;
}

// Recibe las pendientes de apuntar en la Agenda, las asignaturas y los ajustes; devuelve el grupo «Hoja Agenda» (o '').
function htmlGrupoHojaAgenda(pendientes, asignaturas, ajustes) {
  if (pendientes.length === 0) return '';
  const hayPracticasSinApuntar = pendientes.some((tarea) => esPractica(tarea) && !tarea.apuntadaEl);
  const marcarTodas = hayPracticasSinApuntar
    ? '<button type="button" class="boton" data-accion="marcar-practicas-apuntadas">Marcar todas como ya apuntadas</button>' : '';
  return `
      <h3 id="titulo-grupo-hoja-agenda">Hoja Agenda</h3>
      <p class="apagado">Tareas de clase que has creado aquí y prácticas que no aparecen en la hoja Agenda (hechas o no; las prácticas, por asignatura y fecha). Se copian con columnas asignatura, tarea y fecha (dd/mm/aaaa), una fila por línea, para pegarlas en el Excel. «Marcar todas como ya apuntadas» solo marca las prácticas.</p>
      <div class="botones"><button type="button" class="boton boton-primario" data-accion="copiar-todas" data-clave-foco="copiar-todas">Copiar todas las filas</button>${marcarTodas}</div>
      <ul class="lista-movimientos" aria-labelledby="titulo-grupo-hoja-agenda">${pendientes.map((tarea) => htmlFilaPendienteDeApuntar(tarea, asignaturas)).join('')}</ul>
      <p class="apagado">«Ya la apunté» la deja en espera hasta que la próxima lectura la encuentre en el Excel.</p>`;
}

// Recibe las prácticas que no coinciden con el Excel y las asignaturas; devuelve el grupo «Hoja de prácticas» (o '').
function htmlGrupoHojaPracticas(diferencias, asignaturas) {
  if (diferencias.length === 0) return '';
  const filas = diferencias.map((tarea) => `<li class="pendiente-apuntar">${escaparHTML(textoDiferenciaConElExcel(tarea, asignaturas))}</li>`).join('');
  return `
      <h3 id="titulo-grupo-hoja-practicas">Hoja de prácticas</h3>
      <p class="apagado">Lo que has marcado aquí no coincide con tu fila de prácticas. El panel nunca escribe en el Excel: cámbialo allí, o cambia aquí la marca. Desaparece cuando coinciden.</p>
      <ul class="lista-movimientos" aria-labelledby="titulo-grupo-hoja-practicas">${filas}</ul>`;
}

// Recibe las tareas filtradas, las asignaturas y los ajustes; devuelve «Pendientes de apuntar o actualizar en el Excel»
// con sus dos grupos, «Hoja Agenda» y «Hoja de prácticas» (o '' si no hay nada en ninguno).
function htmlPendientesDeApuntar(tareas, asignaturas, ajustes) {
  const pendientes = listarPendientesDeApuntar(tareas, asignaturas);
  const diferencias = listarDiferenciasConElExcel(tareas);
  if (pendientes.length === 0 && diferencias.length === 0) return '';
  return `
    <section class="tarjeta" aria-labelledby="titulo-pendientes-apuntar" data-plegable="pendientes-apuntar"
      data-aviso-plegada="${AVISO_PLEGADA_PENDIENTES}">
      <div class="tarjeta-cabecera"><h2 id="titulo-pendientes-apuntar">Pendientes de apuntar o actualizar en el Excel</h2><span class="contador-texto">${pendientes.length + diferencias.length}</span></div>
      <div class="botones">${htmlAbrirExcel(ajustes)}</div>
      ${htmlGrupoHojaAgenda(pendientes, asignaturas, ajustes)}
      ${htmlGrupoHojaPracticas(diferencias, asignaturas)}
    </section>`;
}

// Recibe las tareas; devuelve las parejas [{ deLaFuente, propia }] que el panel cree que son la misma tarea.
function listarParejasMismaTarea(tareas) {
  return tareas
    .filter((tarea) => tarea.posibleMismaQue)
    .map((deLaFuente) => ({ deLaFuente, propia: tareas.find((tarea) => tarea.id === deLaFuente.posibleMismaQue) }))
    .filter(({ propia }) => propia);
}

// Recibe todas las tareas y las asignaturas; devuelve «¿Es la misma tarea?» con cada pareja (o '' si no hay).
function htmlMismaTarea(tareas, asignaturas) {
  const parejas = listarParejasMismaTarea(tareas);
  if (parejas.length === 0) return '';
  const filas = parejas.map(({ deLaFuente, propia }) => {
    const id = escaparHTML(deLaFuente.id);
    const lugar = [etiquetaAsignatura(asignaturas, deLaFuente), deLaFuente.fecha ? formatearFechaCorta(deLaFuente.fecha) : ''].filter(Boolean).join(', ');
    return `
      <li class="misma-tarea">
        <p>Tu tarea «${escaparHTML(propia.titulo)}» se parece a la ${deLaFuente.origen === FUENTE_EXCEL ? 'fila del Excel' : 'tarea de Canvas'} «${escaparHTML(deLaFuente.titulo)}» (${escaparHTML(lugar)}).</p>
        <div class="botones">
          <button type="button" class="boton boton-info" data-accion="enlazar-misma" data-tarea="${id}">Sí, enlazar</button>
          <button type="button" class="boton" data-accion="rechazar-misma" data-tarea="${id}">No, son distintas</button>
        </div>
      </li>`;
  }).join('');
  return `
    <section class="tarjeta" aria-labelledby="titulo-misma-tarea">
      <h2 id="titulo-misma-tarea">¿Es la misma tarea?</h2>
      <p class="apagado">Misma asignatura y misma fecha, pero distinto título. Nada se enlaza solo. Si enlazas, tu tarea se queda con su nota y su plan.</p>
      <ul class="lista-cambios">${filas}</ul>
    </section>`;
}



/* ----- Canvas: tareas sin asignatura conocida ----- */

// Recibe una tarea de Canvas; devuelve en qué estado está, para decir qué es: una tarea de prueba ya limpiada, hecha,
// descartada, ya no está en Canvas, o pendiente (una entrega real que espera asignatura).
function describirEstadoSinAsignatura(tarea) {
  if (tarea.fantasmaDelPanel) return 'tarea de prueba ya limpiada';
  if (tarea.descartada) return 'descartada';
  if (tarea.hecha) return 'hecha';
  if (tarea.yaNoEstaEnFuente) return 'ya no está en Canvas';
  return 'pendiente';
}

// Recibe las tareas (también descartadas y unidas), las asignaturas y los ajustes; devuelve la lista de las tareas que
// la última lectura de Canvas trajo «sin asignatura conocida» y que siguen sin ella: título, fecha, estado y el nombre del
// curso, con «Asignar asignatura» en las que no son de prueba (o '' si no hay ninguna).
function htmlCanvasSinAsignatura(tareas, asignaturas, ajustes) {
  const ids = Array.isArray(ajustes[AJUSTE_CANVAS_SIN_ASIGNATURA]) ? ajustes[AJUSTE_CANVAS_SIN_ASIGNATURA] : [];
  const sinAsignatura = ids.map((id) => tareas.find((tarea) => tarea.id === id)).filter((tarea) => tarea && !tarea.asignatura);
  if (sinAsignatura.length === 0) return '';
  const filas = sinAsignatura.map((tarea) => {
    const id = escaparHTML(tarea.id);
    const detalles = [tarea.fecha ? formatearFechaCorta(tarea.fecha) : 'sin fecha', describirEstadoSinAsignatura(tarea),
      tarea.asignaturaEnFuente ? `en Canvas: «${tarea.asignaturaEnFuente}»` : 'sin curso en Canvas'].join(' · ');
    const abierto = estadoFuentes.asignandoDeCanvas === tarea.id;
    const boton = tarea.fantasmaDelPanel ? '' : `
        <button type="button" class="boton" data-accion="asignar-de-canvas" data-tarea="${id}" data-clave-foco="asignar-de-canvas-${id}"
          aria-expanded="${abierto}" aria-label="Asignar asignatura a «${escaparHTML(tarea.titulo)}»">Asignar asignatura</button>`;
    return `
      <li class="sin-asignatura-canvas">
        <span><span class="fila-tarea-titulo">${escaparHTML(tarea.titulo)}</span>
          <span class="apagado">${escaparHTML(detalles)}</span></span>${boton}
        ${abierto ? htmlAsignarAsignatura(tarea, asignaturas) : ''}
      </li>`;
  }).join('');
  const cuantas = sinAsignatura.length === 1 ? '1 tarea de la última lectura sigue' : `${sinAsignatura.length} tareas de la última lectura siguen`;
  return `
    <div class="canvas-sin-asignatura" id="canvas-sin-asignatura">
      <p class="estado-canvas-aviso">${ICONO_AVISO}${escaparHTML(`Sin asignatura conocida: ${cuantas} sin asignatura. El nombre de su curso no es de ninguna asignatura.`)}</p>
      <ul class="lista-sin-asignatura-canvas">${filas}</ul>
    </div>`;
}

// Recibe el botón «Asignar asignatura» de una tarea de Canvas sin asignatura; abre (o cierra) su formulario.
function alternarAsignarDeCanvas(boton) {
  const tareaId = boton.dataset.tarea;
  estadoFuentes.asignandoDeCanvas = estadoFuentes.asignandoDeCanvas === tareaId ? null : tareaId;
  claveFocoPendiente = estadoFuentes.asignandoDeCanvas ? `asignar-${tareaId}` : boton.dataset.claveFoco;
  programarRepintado();
}

/* ----- Acciones ----- */

// Recibe la fuente y lo que devolvió el adaptador; sincroniza y devuelve { resumen, texto } (resumen null si no se pudo).
async function sincronizarLeido(fuente, resultado, practicasLeidas = [], entrada = {}) {
  const leidos = fuente === FUENTE_EXCEL ? resultado.filas : resultado.elementos;
  if (!resultado.ok) return { resumen: null, texto: resultado.motivo };
  if (leidos.length === 0) return { resumen: null, texto: textoSinNadaLeido(fuente, entrada) };
  const resumen = await sincronizarFuente(fuente, leidos, obtenerHoy(), practicasLeidas);
  return { resumen, texto: describirResumenSincronizacion(fuente, resumen) };
}

// Recibe la fuente y la entrada; devuelve qué decir cuando la lectura fue bien pero no trajo nada.
function textoSinNadaLeido(fuente, entrada) {
  if (fuente === FUENTE_EXCEL) return 'No he encontrado filas con asignatura y asunto. ¿Has copiado las columnas A, B y C de la hoja Agenda?';
  return entrada.texto
    ? 'No he encontrado tareas en el fichero. ¿Es el .ics del calendario de Canvas?'
    : 'Canvas: no hay entregas en tu calendario de Canvas de Google Calendar.';
}

/* ----- Hasta cuándo ha visto el panel el Excel ----- */
const AJUSTE_EXCEL_GUARDADO_EL = 'excelGuardadoEl';

// Recibe un momento ISO en UTC («2026-11-04T17:22:40.000Z»); devuelve «4 nov a las 18:22» en la hora de Madrid
// (con el cambio de hora incluido: Intl lo sabe). Si no es de este año (en Madrid), lleva el año: «26 nov 2025 a las
// 10:30»; sin él, un archivo del curso pasado parecía de este (M-07). Si no es una fecha válida, devuelve ''.
function formatearMomentoEnMadrid(momento) {
  const fecha = new Date(momento);
  if (!momento || Number.isNaN(fecha.getTime())) return '';
  const partes = Object.fromEntries(new Intl.DateTimeFormat('es-ES', {
    timeZone: ZONA_HORARIA_MADRID, year: 'numeric', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit', hourCycle: 'h23'
  }).formatToParts(fecha).map((parte) => [parte.type, parte.value]));
  // obtenerHoyEnMadrid da «AAAA-MM-DD»: sus cuatro primeras cifras son el año de hoy
  const anio = partes.year === obtenerHoyEnMadrid().slice(0, 4) ? '' : ` ${partes.year}`;
  return `${partes.day} ${partes.month.replace('.', '')}${anio} a las ${partes.hour}:${partes.minute}`;
}

// Recibe cuándo se guardó el Excel en OneDrive (ISO o null); devuelve la frase para el usuario. Sirve para saber si
// un cambio que acabas de hacer en el Excel ya ha llegado a OneDrive cuando sincronizas.
function describirExcelGuardado(guardadoEl) {
  const cuando = formatearMomentoEnMadrid(guardadoEl);
  return cuando ? `Excel guardado en OneDrive el ${cuando} (hora de Madrid).` : 'No sé cuándo se guardó el Excel en OneDrive.';
}

// Recibe los ajustes; devuelve la línea de Estado de las fuentes con la última fecha de guardado vista (o '').
function htmlExcelGuardado(ajustes) {
  if (!ajustes[AJUSTE_EXCEL_GUARDADO_EL]) return '';
  return `<p class="apagado" id="excel-guardado-fuentes">${escaparHTML(describirExcelGuardado(ajustes[AJUSTE_EXCEL_GUARDADO_EL]))}</p>`;
}

// Recibe la fuente y la entrada manual ({ texto }); lee con el adaptador, sincroniza y avisa del resultado.
// Devuelve el resumen de la Agenda o Canvas (null si no se pudo).
async function leerYSincronizar(fuente, entrada) {
  const { resumen, texto } = await leerYSincronizarSinAvisar(fuente, entrada);
  mostrarNotificacion(texto);
  return resumen;
}

// Recibe la fuente y la entrada manual ({ texto }); lee con el adaptador y sincroniza, sin avisar. Con el conector
// (Excel sin texto pegado), después de la Agenda se leen también tus prácticas: si fallan, la Agenda ya está
// guardada y el motivo se añade al texto. Devuelve { resumen (null si no se pudo), texto para el aviso }.
async function leerYSincronizarSinAvisar(fuente, entrada) {
  // Cada lectura es una fase de la barra de progreso (solo cuenta si hay una lectura con conector en marcha)
  const fase = fuente === FUENTE_EXCEL ? 'agenda' : 'canvas';
  empezarFaseSincronizacion(fase);
  const resultado = fuente === FUENTE_EXCEL ? await fuentes.leerExcel(entrada) : await fuentes.leerCanvas(entrada);
  terminarFaseSincronizacion(fase, resultado.ok);
  // Las prácticas se leen antes de sincronizar la Agenda y se sincronizan después (con la Agenda ya leída)
  let practicasLeidas = null;
  if (fuente === FUENTE_EXCEL && !entrada.texto) {
    empezarFaseSincronizacion('practicas');
    practicasLeidas = await leerPracticasParaSincronizar();
    if (practicasLeidas) terminarFaseSincronizacion('practicas', practicasLeidas.ok);
  }
  const { resumen, texto } = await sincronizarLeido(fuente, resultado, practicasLeidas && practicasLeidas.ok ? practicasLeidas.practicas : [], entrada);
  // Canvas: se recuerda qué tareas de esta lectura no tienen asignatura conocida, para decir cuáles son (Estado de las fuentes)
  if (fuente === FUENTE_CANVAS && resumen) await guardarAjuste({ [AJUSTE_CANVAS_SIN_ASIGNATURA]: resumen.idsSinAsignatura });
  const practicas = await sincronizarPracticasLeidas(practicasLeidas, resultado.ok ? resultado.filas : null);
  // Después de leer el Excel o Canvas, se recalcula qué entregas de Canvas son la misma que una tarea del Excel (43)
  if (resultado.ok) await guardarUnionesCanvas();
  // Canvas leído con el conector: se recuerda el motivo si falló (o se quita si fue bien), para Estado de las fuentes
  if (fuente === FUENTE_CANVAS && !entrada.texto) await guardarAjuste({ [AJUSTE_AVISO_CANVAS]: resultado.ok ? null : resultado.motivo });
  // Solo el conector sabe cuándo se guardó el Excel: lo pegado a mano no trae ese dato
  let guardado = '';
  if ('guardadoEl' in resultado) {
    await guardarAjuste({ [AJUSTE_EXCEL_GUARDADO_EL]: resultado.guardadoEl || null });
    guardado = describirExcelGuardado(resultado.guardadoEl);
  }
  return { resumen, texto: [texto, practicas, guardado].filter(Boolean).join(' ') };
}

// Abre (o cierra) el cuadro para pegar las filas de la Agenda.
function alternarPegarExcel() {
  if (hayLecturaEnCurso()) return;
  estadoFuentes.pegandoExcel = !estadoFuentes.pegandoExcel;
  claveFocoPendiente = estadoFuentes.pegandoExcel ? 'pegar-excel-texto' : 'pegar-excel';
  programarRepintado();
}

// Recibe el formulario con las filas pegadas y las lee.
async function enviarFilasPegadas(formulario) {
  if (hayLecturaEnCurso()) return;
  const resumen = await leerYSincronizar(FUENTE_EXCEL, { texto: formulario.elements.texto.value });
  if (!resumen) {
    formulario.elements.texto.focus();
    return;
  }
  estadoFuentes.pegandoExcel = false;
  claveFocoPendiente = 'pegar-excel';
  programarRepintado();
}

// Pide un .csv de la Agenda y lo lee.
async function leerCSVExcel() {
  if (hayLecturaEnCurso()) return;
  const fichero = await pedirFicheroTexto('.csv,.txt,text/csv,text/plain');
  if (fichero) await leerYSincronizar(FUENTE_EXCEL, { texto: fichero.texto });
}

// «Leer Canvas ahora»: lee el calendario de Canvas con el conector de Google Calendar. Sin conector, explica por qué
// y recuerda que se puede subir el .ics.
async function leerCanvasDesdeBoton() {
  if (hayLecturaEnCurso()) return;
  const estado = await fuentes.estado();
  if (!estado.canvas.disponible) {
    mostrarNotificacion(`${estado.canvas.motivo} Mientras, sube el .ics de Canvas.`);
    return;
  }
  claveFocoPendiente = 'leer-canvas';
  await conBarraSincronizacion(['canvas'], () => leerYSincronizar(FUENTE_CANVAS, {}));
  programarRepintado();
}

// Pide el .ics de Canvas y lo lee. Solo se lee el fichero: no se guarda ningún enlace.
async function subirICSCanvas() {
  if (hayLecturaEnCurso()) return;
  const fichero = await pedirFicheroTexto('.ics,text/calendar');
  if (fichero) await leerYSincronizar(FUENTE_CANVAS, { texto: fichero.texto });
}

// Recibe el botón «Copiar fila» y copia la tarea con columnas separadas por tabuladores.
async function copiarFilaDesdeBoton(boton) {
  const tarea = await store.get(COLECCION_TAREAS, boton.dataset.tarea);
  const asignaturas = await store.list(COLECCION_ASIGNATURAS);
  await copiarParaElExcel(lineasParaElExcel([tarea], asignaturas).join('\n'), 'Fila copiada: pégala en la hoja Agenda.');
}

// Copia todas las pendientes de apuntar (una por línea).
async function copiarTodasLasPendientes() {
  const asignaturas = await store.list(COLECCION_ASIGNATURAS);
  const tareas = listarPendientesDeApuntar(filtrarPorAsignatura(await store.list(COLECCION_TAREAS), estadoEstudios.asignatura), asignaturas);
  await copiarParaElExcel(lineasParaElExcel(tareas, asignaturas).join('\n'), `${tareas.length === 1 ? 'Copiada 1 fila' : `Copiadas ${tareas.length} filas`}: pégalas en la hoja Agenda.`);
}

// Recibe el texto y el aviso; lo copia al portapapeles o, si el navegador no deja, lo enseña para copiarlo a mano.
async function copiarParaElExcel(texto, aviso) {
  if (await copiarAlPortapapeles(texto)) {
    mostrarNotificacion(aviso);
    return;
  }
  await preguntarOpciones({
    titulo: 'Copiar a mano',
    texto: 'El navegador no dejó copiar solo. Selecciona estas líneas y cópialas:',
    secciones: [{ titulo: 'Para pegar en el Excel', elementos: texto.split('\n').map((linea) => linea.split(SEPARADOR_TABULADOR).join(' | ')) }],
    opciones: [],
    textoCancelar: 'Cerrar'
  });
}

// Recibe el botón «Ya la apunté».
async function marcarApuntadaDesdeBoton(boton) {
  claveFocoPendiente = 'copiar-todas';
  await marcarApuntada(boton.dataset.tarea);
  mostrarNotificacion('Apuntada: queda en espera hasta que la próxima lectura la encuentre en el Excel.');
}

// Recibe el botón «Devolver a Mía».
async function devolverAMiaDesdeBoton(boton) {
  claveFocoPendiente = 'subpestana-fuentes';
  await devolverAMia(boton.dataset.tarea);
  mostrarNotificacion('La tarea vuelve a ser solo tuya («Mía»).');
}

// Recibe el botón «Sí, enlazar».
async function enlazarDesdeBoton(boton) {
  const enlazada = await enlazarMismaTarea(boton.dataset.tarea);
  if (enlazada) mostrarNotificacion(`Enlazada: «${enlazada.titulo}» conserva tu nota y tu plan.`);
}

// Recibe el botón «No, son distintas».
async function rechazarDesdeBoton(boton) {
  await rechazarMismaTarea(boton.dataset.tarea);
  mostrarNotificacion('De acuerdo: no se volverá a preguntar por esta pareja.');
}

// «Sincronizar ahora» de la cabecera: lee con el conector el Excel (Agenda y prácticas), Canvas y las carpetas, cada
// uno si está disponible, y al final actualiza el calendario «Panel de tareas»; avisa una sola vez con todas las partes. Si una falla, su motivo va en el aviso y lo de la otra se
// guarda igual. Sin ninguna fuente con conector, lleva a Estudios para pegar o subir los datos.
async function sincronizarDesdeCabecera() {
  if (hayLecturaEnCurso()) return;
  const estado = await fuentes.estado();
  const calendarioDisponible = Boolean(estado.calendario && estado.calendario.disponible);
  if (estado.excel.disponible || estado.canvas.disponible || estado.carpetas.disponible || calendarioDisponible) {
    const partes = await conBarraSincronizacion(await fasesDeLaSincronizacion(estado), async () => {
      const textos = [];
      for (const fuente of [FUENTE_EXCEL, FUENTE_CANVAS]) {
        textos.push(estado[fuente].disponible ? await textoDeLecturaDesdeCabecera(fuente) : conNombreDeFuente(fuente, estado[fuente].motivo));
      }
      textos.push(estado.carpetas.disponible ? await textoDeCarpetasDesdeCabecera() : `Carpetas: ${estado.carpetas.motivo}`);
      // El calendario, siempre al final: así envía lo que acaban de traer el Excel y Canvas. Si falla, lo de antes ya
      // está guardado y no se toca
      if (calendarioDisponible) textos.push(await textoDelCalendarioDesdeCabecera());
      return textos;
    });
    // El resultado completo está en Estado de las fuentes: el aviso es el mismo resumen de siempre, pero se ve más
    // tiempo (según lo largo que sea) y, si hay fallos o avisos naranja, hasta cerrarlo con la ×
    if (partes) mostrarNotificacion(partes.filter(Boolean).join(' '), null, { atencion: await sincronizacionPideAtencion(), segunLongitud: true });
    return;
  }
  irASubpestana('estudios', 'fuentes', 'pegar-excel');
  programarRepintado();
  mostrarNotificacion(`${estado.excel.motivo} Mientras, pega la Agenda del Excel o sube el .ics de Canvas en «Estado de las fuentes».`);
}

// Recibe el estado de las fuentes; devuelve las fases que va a leer «Sincronizar ahora», en orden: la Agenda y tus
// prácticas (si el Excel está disponible y tienes puesto tu nombre en el Excel), Canvas, las carpetas del aula y, la
// última, el calendario «Panel de tareas» (si están disponibles).
async function fasesDeLaSincronizacion(estado) {
  const { nombreAlumnoExcel } = await leerAjustes();
  return [
    ...(estado.excel.disponible ? ['agenda'] : []),
    ...(estado.excel.disponible && String(nombreAlumnoExcel || '').trim() ? ['practicas'] : []),
    ...(estado.canvas.disponible ? ['canvas'] : []),
    ...(estado.carpetas.disponible ? ['carpetas'] : []),
    ...(estado.calendario && estado.calendario.disponible ? ['calendario'] : [])
  ];
}

// Revisa las carpetas del aula para «Sincronizar ahora»; devuelve su parte del aviso («Carpetas: …»). Si algo se corta
// de verdad, la barra se queda parada y el aviso lo dice.
async function textoDeCarpetasDesdeCabecera() {
  try {
    return describirRevisionCarpetas(await revisarCarpetasConFase());
  } catch (error) {
    console.error('No se han podido revisar las carpetas del aula.', error);
    cortarBarraSincronizacion();
    return 'Carpetas: no se han podido revisar. Vuelve a probar en un momento.';
  }
}

// Recibe la fuente; la lee con el conector y sincroniza. Devuelve su parte del aviso de «Sincronizar ahora» (con el
// motivo si falló: un error de una fuente no impide leer la otra, pero la barra de progreso se queda parada).
async function textoDeLecturaDesdeCabecera(fuente) {
  try {
    const { texto } = await leerYSincronizarSinAvisar(fuente, {});
    return conNombreDeFuente(fuente, texto);
  } catch (error) {
    console.error(`No se ha podido sincronizar ${NOMBRES_FUENTE[fuente]}.`, error);
    cortarBarraSincronizacion();
    return conNombreDeFuente(fuente, 'no se ha podido leer. Vuelve a probar en un momento.');
  }
}

// Recibe la fuente y un texto; lo devuelve empezando por «Excel:» o «Canvas:» (si no empezaba ya así), o '' si no hay texto.
function conNombreDeFuente(fuente, texto) {
  if (!texto) return '';
  const nombre = NOMBRE_FUENTE_CORTO[fuente];
  return texto.startsWith(nombre) ? texto : `${nombre}: ${texto}`;
}

registrarAcciones({
  'ir-a-fuentes': () => irASubpestana('estudios', 'fuentes', 'titulo-fuentes'),
  'pegar-excel': () => alternarPegarExcel(),
  'cancelar-pegar-excel': () => alternarPegarExcel(),
  'csv-excel': () => leerCSVExcel(),
  'leer-canvas': () => leerCanvasDesdeBoton(),
  'subir-ics': () => subirICSCanvas(),
  'marcar-cambios-vistos': () => marcarCambiosVistos().then(() => mostrarNotificacion('Cambios marcados como vistos.')),
  'copiar-fila': copiarFilaDesdeBoton,
  'copiar-todas': () => copiarTodasLasPendientes(),
  'ya-la-apunte': marcarApuntadaDesdeBoton,
  'devolver-a-mia': devolverAMiaDesdeBoton,
  'enlazar-misma': enlazarDesdeBoton,
  'asignar-de-canvas': alternarAsignarDeCanvas,
  'rechazar-misma': rechazarDesdeBoton
});
registrarFormularios({ 'form-pegar-excel': enviarFilasPegadas });
