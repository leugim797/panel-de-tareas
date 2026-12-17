/* ----- Página Hoy ----- */

// Lo que el usuario está haciendo en Hoy (no se guarda)
const estadoHoy = {
  eligiendoFoco: false,         // true mientras se ve el desplegable «Elegir otra»
  desplazamientoSemanas: 0,     // Semanas que el tablero se aparta de la actual (no se guarda: al recargar, 0)
  tableroVisible: false         // true si el último pintado llevaba el tablero (para saltar a hoy solo al entrar)
};

// Letras de cada día en la cabecera de su columna («Lun», «Mié»…)
const LETRAS_NOMBRE_DIA_TABLERO = 3;

// Recibe las tareas pendientes y el id elegido; devuelve el formulario «Elegir otra» del foco.
function htmlFormularioFoco(pendientes, idActual) {
  const opciones = pendientes.map((tarea) => {
    const fecha = tarea.fecha ? ` (${formatearFechaCorta(tarea.fecha)})` : '';
    const elegida = tarea.id === idActual ? ' selected' : '';
    return `<option value="${escaparHTML(tarea.id)}"${elegida}>${escaparHTML(tarea.titulo + fecha)}</option>`;
  }).join('');
  return `
    <form class="formulario" id="form-foco">
      <div class="campo">
        <label for="foco-elegida">Tarea de foco para hoy</label>
        <select id="foco-elegida" name="tareaId" data-clave-foco="foco-elegida">${opciones}</select>
      </div>
      <div class="botones">
        <button type="submit" class="boton boton-primario">Usar esta</button>
        <button type="button" class="boton" data-accion="cancelar-elegir-foco">Cancelar</button>
      </div>
    </form>`;
}

// Recibe el estado del foco ({ tarea, confirmado, cumplido }), las pendientes y hoy; devuelve el bloque «Foco de hoy».
function htmlBloqueFoco(estado, pendientes, hoy) {
  const { tarea, confirmado, cumplido } = estado;
  const titulo = confirmado ? 'Foco de hoy' : 'Foco de hoy · propuesta';
  let contenido;
  if (cumplido) {
    contenido = `
      <p class="foco-titulo">${escaparHTML(tarea.titulo)}</p>
      <p class="foco-cumplido">${ICONO_HECHO}Foco cumplido</p>`;
  } else if (tarea) {
    const fecha = describirFechaTarea(tarea.fecha, hoy);
    contenido = `
      <p class="foco-titulo">${escaparHTML(tarea.titulo)}</p>
      <p class="${fecha.vencida ? 'fecha-vencida' : 'fecha-tarea'}">${fecha.vencida ? ICONO_AVISO : ''}${escaparHTML(fecha.texto)}</p>
      <p class="apagado">${escaparHTML(explicarFoco(tarea, hoy))}</p>`;
  } else {
    contenido = '<p class="apagado">No hay ninguna tarea con fecha pendiente, así que no hay propuesta. Puedes elegir una tú.</p>';
  }

  const puedeElegir = pendientes.length > 0;
  let botones = '';
  if (estadoHoy.eligiendoFoco && puedeElegir) {
    botones = htmlFormularioFoco(pendientes, tarea && tarea.id);
  } else if (!cumplido) {
    botones = `
      <div class="botones">
        ${tarea && !confirmado ? '<button type="button" class="boton boton-primario" data-accion="confirmar-foco" data-clave-foco="confirmar-foco">Confirmar foco</button>' : ''}
        ${puedeElegir ? '<button type="button" class="boton" data-accion="elegir-otro-foco" data-clave-foco="elegir-otro-foco">Elegir otra</button>' : ''}
      </div>`;
  }
  return `
    <section class="tarjeta tarjeta-foco${cumplido ? ' foco-hecho' : ''}" aria-labelledby="titulo-foco">
      <h2 id="titulo-foco" class="titulo-seccion-pequeno">${titulo}</h2>
      ${contenido}
      ${botones}
    </section>`;
}

// Recibe las tareas por confirmar, los datos y hoy; devuelve la tarjeta «Por confirmar (N)» con «Sí, la hice» y «No»
// en cada una, o '' si no hay ninguna (la tarjeta solo sale cuando hay algo que preguntar).
function htmlBloquePorConfirmar(tareas, datos, hoy) {
  if (tareas.length === 0) return '';
  const filas = tareas.map((tarea) => {
    const id = escaparHTML(tarea.id);
    const titulo = escaparHTML(tituloDeTareaEnCalendario(tarea, datos));  // «Asignatura: asunto»
    return `
      <li class="fila-por-confirmar">
        <span class="fila-tarea-titulo">${titulo}</span>
        <span class="fecha-atencion">${ICONO_AVISO}¿La hiciste? Era para el ${escaparHTML(formatearFechaCorta(tarea.fecha).toLowerCase())}</span>
        <div class="botones">
          <button type="button" class="boton boton-primario" data-accion="confirmar-hecha" data-tarea="${id}"
            data-clave-foco="confirmar-si-${id}" aria-label="Sí, la hice: ${titulo}">Sí, la hice</button>
          <button type="button" class="boton" data-accion="confirmar-no" data-tarea="${id}"
            data-clave-foco="confirmar-no-${id}" aria-label="No la hice: ${titulo}">No</button>
        </div>
      </li>`;
  }).join('');
  return `
    <section class="tarjeta tarjeta-por-confirmar" aria-labelledby="titulo-por-confirmar">
      <div class="tarjeta-cabecera">
        <h2 id="titulo-por-confirmar">Por confirmar (${tareas.length})</h2>
      </div>
      <p class="apagado">Su fecha ya pasó y no sé si las hiciste. «Sí» la deja hecha a tiempo; «No» la deja vencida.</p>
      <ul class="lista-tareas" data-lista="por-confirmar">${filas}</ul>
    </section>`;
}

// Recibe las notas de la bandeja (ya ordenadas) y devuelve el bloque «Bandeja de entrada».
function htmlBloqueBandeja(notas) {
  const lista = notas.length
    ? `<ul class="lista-notas">${notas.map((nota) => `
        <li class="nota-bandeja">
          <div>
            <span class="nota-texto">${escaparHTML(nota.texto)}</span>
            <span class="apagado">${escaparHTML(ORIGENES_NOTA[nota.origen] || ORIGENES_NOTA.pc)} · ${escaparHTML(formatearFechaCorta(nota.creada))} · sin clasificar</span>
          </div>
          <div class="acciones-nota">
            <button type="button" class="boton" data-accion="clasificar-nota" data-nota-id="${escaparHTML(nota.id)}"
              data-clave-foco="clasificar-${escaparHTML(nota.id)}" aria-label="Clasificar «${escaparHTML(nota.texto)}»">Clasificar</button>
            <button type="button" class="boton" data-accion="borrar-nota" data-nota-id="${escaparHTML(nota.id)}"
              data-clave-foco="borrar-${escaparHTML(nota.id)}" aria-label="Borrar «${escaparHTML(nota.texto)}»">Borrar</button>
          </div>
        </li>`).join('')}</ul>`
    : '<p class="apagado">No hay notas sin clasificar.</p>';
  return `
    <section class="tarjeta" aria-labelledby="titulo-bandeja">
      <div class="tarjeta-cabecera">
        <h2 id="titulo-bandeja">Bandeja de entrada</h2>
        <span class="apagado">${notas.length}</span>
      </div>
      <p class="apagado">Apunta desde el móvil y clasifica cuando estés en el ordenador.</p>
      <form class="formulario-en-linea" id="form-bandeja" novalidate>
        <div class="campo">
          <label for="bandeja-texto">Nueva nota</label>
          <input type="text" id="bandeja-texto" name="texto" autocomplete="off" data-clave-foco="bandeja-texto" aria-describedby="error-bandeja">
        </div>
        <button type="submit" class="boton">Guardar</button>
      </form>
      <p class="error-campo" id="error-bandeja" hidden>Escribe algo antes de guardar.</p>
      ${lista}
    </section>`;
}

// Recibe una fila de «Para hoy» ({ documento, elemento, hecha }) y hoy; devuelve su línea: la casilla de siempre, «de ayer»
// si se eligió otro día y «Quitar».
function htmlFilaParaHoy({ documento, elemento, hecha }, hoy) {
  const dia = describirDiaEnParaHoy(documento.dia, hoy);
  const id = escaparHTML(documento.id);
  const quitar = `<button type="button" class="boton" data-accion="quitar-para-hoy" data-documento="${id}"
    data-clave-foco="quitar-para-hoy-${id}" aria-label="Quitar «${escaparHTML(elemento.titulo)}» de Para hoy">Quitar</button>`;
  return htmlFilaTarea(elemento, hoy, {
    hecha,
    detalleExtra: dia ? `<span class="chip chip-de-ayer">${escaparHTML(dia)}</span>` : '',
    accionesExtra: quitar
  });
}

// Recibe las filas de «Para hoy» y hoy; devuelve el bloque con casillas para marcarlas hechas.
function htmlBloqueParaHoy(filas, hoy) {
  const lista = filas.length
    ? filas.map((fila) => htmlFilaParaHoy(fila, hoy)).join('')
    : '<li class="lista-vacia">Nada elegido. Elige en «Próximas tareas» con el botón «Para hoy».</li>';
  return `
    <section class="tarjeta" aria-labelledby="titulo-para-hoy">
      <div class="tarjeta-cabecera">
        <h2 id="titulo-para-hoy">Para hoy</h2>
        <span class="apagado">${filas.length}</span>
      </div>
      <ul class="lista-tareas" data-lista="para-hoy">${lista}</ul>
    </section>`;
}

// Recibe una tarea de «Próximas tareas», si ya está en «Para hoy» y si lleva su fecha delante (las vencidas);
// devuelve su línea con el botón «Para hoy» (los exámenes llevan icono y la palabra «Examen»).
function htmlTareaProxima(tarea, enParaHoy, conFecha) {
  const examen = tarea.tipo === TIPO_EXAMEN
    ? `<span class="fecha-atencion">${ICONO_AVISO}Examen:</span> `
    : '';
  const fecha = conFecha ? ` <span class="apagado">${escaparHTML(formatearFechaCorta(tarea.fecha))}</span>` : '';
  const id = escaparHTML(tarea.id);
  const titulo = escaparHTML(tarea.titulo);
  // Ya copiada: el botón sigue ahí (con aria-disabled, no disabled, para no perder el foco) pero no hace nada
  const boton = enParaHoy
    ? `<button type="button" class="boton boton-info" aria-disabled="true" data-clave-foco="para-hoy-${id}"
        aria-label="«${titulo}» ya está en Para hoy">${ICONO_HECHO}En Para hoy</button>`
    : `<button type="button" class="boton" data-accion="copiar-para-hoy" data-elemento="${id}"
        data-clave-foco="para-hoy-${id}" aria-label="Pasar «${titulo}» a Para hoy">Para hoy</button>`;
  return `<li class="fila-proxima"><span class="fila-proxima-texto">${examen}${titulo} <span class="chip">${escaparHTML(tarea.etiqueta || nombreCategoria(tarea.categoria))}</span>${fecha}</span>${boton}</li>`;
}

// Recibe los días mostrados por el selector y devuelve su <select> (con el valor actual aunque no sea de la lista).
function htmlSelectorDiasProximos() {
  const actual = valorAjuste('diasProximosHoy');
  const opciones = [...new Set([...OPCIONES_DIAS_PROXIMOS_HOY, actual])].sort((a, b) => a - b)
    .map((dias) => `<option value="${dias}"${dias === actual ? ' selected' : ''}>${dias} días</option>`).join('');
  return `
    <div class="campo campo-en-linea">
      <label for="dias-proximos">Ver hasta dentro de</label>
      <select id="dias-proximos" data-dias-proximos data-clave-foco="dias-proximos">${opciones}</select>
    </div>`;
}

// Recibe { vencidas, dias } (ver calcularProximosDias), los ids que ya están en «Para hoy» y hoy;
// devuelve el bloque «Próximas tareas»: primero «Vencidas» (rojo) y después hoy y los días siguientes.
function htmlBloqueProximasTareas({ vencidas, dias }, idsEnParaHoy, hoy) {
  const lineas = (tareas, conFecha) => `<ul class="tareas-dia">${tareas.map((tarea) => htmlTareaProxima(tarea, idsEnParaHoy.has(tarea.id), conFecha)).join('')}</ul>`;
  const grupoVencidas = vencidas.length ? `
    <li class="dia-proximo dia-vencidas">
      <span class="dia-proximo-nombre fecha-vencida">${ICONO_AVISO}Vencidas (${vencidas.length})</span>
      ${lineas(vencidas, true)}
    </li>` : '';
  const filas = dias.map(({ fecha, tareas }) => `
    <li class="dia-proximo${tareas.some((tarea) => tarea.tipo === TIPO_EXAMEN) ? ' con-examen' : ''}">
      <span class="dia-proximo-nombre">${fecha === hoy ? 'Hoy · ' : ''}${escaparHTML(formatearFechaCorta(fecha))}</span>
      ${tareas.length ? lineas(tareas, false) : '<span class="apagado">Nada con fecha</span>'}
    </li>`).join('');
  return `
    <section class="tarjeta" aria-labelledby="titulo-proximos">
      <div class="tarjeta-cabecera">
        <h2 id="titulo-proximos">Próximas tareas</h2>
        ${htmlSelectorDiasProximos()}
      </div>
      <ol class="lista-dias">${grupoVencidas}${filas}</ol>
    </section>`;
}

// Recibe una tarea del tablero ({ elemento, estado, documentoParaHoyId }) y hoy; devuelve su línea: la de siempre
// (casilla, fecha y chip; las hechas, marcadas y tachadas por CSS) más «Para hoy» o «Quitar de hoy» si está pendiente.
function htmlTareaTablero({ elemento, estado, documentoParaHoyId }, hoy) {
  const id = escaparHTML(elemento.id);
  const titulo = escaparHTML(elemento.titulo);
  let accion = '';
  if (estado === ESTADO_TABLERO_PENDIENTE || estado === ESTADO_TABLERO_VENCIDA) {
    // La misma clave de foco en los dos botones: al pulsar uno, el foco pasa al otro tras repintar
    accion = documentoParaHoyId
      ? `<button type="button" class="boton" data-accion="quitar-para-hoy" data-documento="${escaparHTML(documentoParaHoyId)}"
          data-clave-foco="tablero-para-hoy-${id}" aria-label="Quitar «${titulo}» de Para hoy">Quitar de hoy</button>`
      : `<button type="button" class="boton" data-accion="copiar-para-hoy" data-elemento="${id}"
          data-clave-foco="tablero-para-hoy-${id}" aria-label="Pasar «${titulo}» a Para hoy">Para hoy</button>`;
  }
  return htmlFilaTarea(elemento, hoy, { hecha: estado === ESTADO_TABLERO_HECHA, accionesExtra: accion });
}

// Recibe un día del tablero ({ fecha, esHoy, tareas }) y hoy; devuelve su columna.
function htmlDiaTablero({ fecha, esHoy, tareas }, hoy) {
  const posicion = posicionEnSemana(fecha);
  const nombre = NOMBRES_DIAS_SEMANA[posicion];
  const lista = tareas.length
    ? `<ul class="lista-tareas" data-lista="tablero-${fecha}">${tareas.map((tarea) => htmlTareaTablero(tarea, hoy)).join('')}</ul>`
    : '<p class="apagado">Nada con fecha</p>';
  return `
    <section class="dia-tablero${esHoy ? ' es-hoy' : ''}" aria-label="${escaparHTML(formatearFechaLarga(fecha))}${esHoy ? ', hoy' : ''}">
      <h3 class="dia-tablero-cabecera"${esHoy ? ' aria-current="date"' : ''}>
        <span class="dia-tablero-nombre">${escaparHTML(capitalizar(nombre).slice(0, LETRAS_NOMBRE_DIA_TABLERO))}</span>
        <b class="dia-tablero-numero">${Number(fecha.slice(8, 10))}</b>${esHoy ? '<span class="chip">Hoy</span>' : ''}
      </h3>
      ${lista}
    </section>`;
}

// Recibe el tablero (ver calcularTableroSemana) y hoy; devuelve la tarjeta «Semana» con sus flechas, el rango y los 7 días.
function htmlBloqueTablero({ semana, dias }, hoy) {
  const rango = `${formatearDiaYMes(semana[0])} – ${formatearDiaYMes(semana[DIAS_POR_SEMANA - 1])} ${semana[0].slice(0, 4)}`;
  return `
    <section class="tarjeta tarjeta-tablero" aria-labelledby="titulo-tablero">
      <div class="tarjeta-cabecera cabecera-tablero">
        <h2 id="titulo-tablero">Semana</h2>
        <div class="navegacion-tablero">
          <button type="button" class="boton" data-accion="cambiar-semana" data-pasos="-1" data-clave-foco="semana-anterior" aria-keyshortcuts="ArrowLeft" title="Semana anterior (flecha izquierda)">‹ Semana anterior</button>
          <span class="rango-tablero" aria-live="polite">${escaparHTML(rango)}</span>
          <button type="button" class="boton" data-accion="cambiar-semana" data-pasos="1" data-clave-foco="semana-siguiente" aria-keyshortcuts="ArrowRight" title="Semana siguiente (flecha derecha)">Semana siguiente ›</button>
        </div>
      </div>
      <div class="contenedor-tablero"><div class="tablero-semana">${dias.map((dia) => htmlDiaTablero(dia, hoy)).join('')}</div></div>
    </section>`;
}


// Recibe un hábito, sus fechas marcadas, la semana y hoy; devuelve su fila con los 7 días y «Marcar hoy».
function htmlHabito(habito, fechasMarcadas, semana, hoy) {
  const racha = calcularRacha(fechasMarcadas, hoy);
  const { cumplidos, transcurridos } = contarSemanaHabito(fechasMarcadas, semana, hoy);
  const dias = semana.map((fecha, posicion) => {
    const marcado = fechasMarcadas.has(fecha);
    const futuro = fecha > hoy;
    const estado = futuro ? 'aún no ha llegado' : marcado ? 'hecho' : 'sin hacer';
    return `
      <button type="button" class="dia-habito${fecha === hoy ? ' es-hoy' : ''}" data-accion="alternar-habito"
        data-habito="${escaparHTML(habito.id)}" data-dia="${fecha}" data-clave-foco="habito-${escaparHTML(habito.id)}-${fecha}"
        aria-pressed="${marcado}" aria-label="${escaparHTML(`${habito.nombre}, ${formatearFechaLarga(fecha).toLowerCase()}: ${estado}`)}"
        ${futuro ? 'disabled' : ''}>
        <span aria-hidden="true">${LETRAS_DIAS_SEMANA[posicion]}</span>
        ${marcado ? ICONO_HECHO : ''}
      </button>`;
  }).join('');
  const marcadoHoy = fechasMarcadas.has(hoy);
  return `
    <div class="habito">
      <div class="habito-cabecera">
        <h3>${escaparHTML(habito.nombre)}</h3>
        <span class="apagado">Racha: ${racha} ${racha === 1 ? 'día' : 'días'} · ${cumplidos} de ${transcurridos} esta semana</span>
      </div>
      <div class="semana-habito" role="group" aria-label="${escaparHTML(habito.nombre)} esta semana">${dias}</div>
      <button type="button" class="boton" data-accion="alternar-habito" data-habito="${escaparHTML(habito.id)}" data-dia="${hoy}"
        data-clave-foco="marcar-hoy-${escaparHTML(habito.id)}">${marcadoHoy ? 'Desmarcar hoy' : 'Marcar hoy'}</button>
    </div>`;
}

// Recibe los hábitos, todas las marcas y hoy; devuelve el bloque «Hábitos».
function htmlBloqueHabitos(habitos, marcas, hoy) {
  const semana = calcularSemana(hoy);
  return `
    <section class="tarjeta" aria-labelledby="titulo-habitos">
      <h2 id="titulo-habitos">Hábitos</h2>
      ${habitos.map((habito) => htmlHabito(habito, fechasMarcadasDe(habito.id, marcas), semana, hoy)).join('')}
    </section>`;
}

// Recibe los conteos por día (null = día que no ha llegado); devuelve el dibujo de barras de lunes a domingo.
function htmlBarrasSemana(conteos) {
  return htmlGraficaBarras(conteos, LETRAS_DIAS_SEMANA);
}

// Recibe las tareas y hoy; devuelve el bloque «Tareas completadas esta semana» con su gráfica.
function htmlBloqueGrafica(tareas, hoy) {
  const semana = calcularSemana(hoy);
  const conteos = contarHechasPorDia(tareas, semana, hoy);
  const { total, posicionMejorDia } = resumirSemana(conteos);
  const resumen = posicionMejorDia === null
    ? 'Aún no has completado tareas esta semana.'
    : `${total} en total · el mejor día fue el ${NOMBRES_DIAS_SEMANA[posicionMejorDia]} con ${conteos[posicionMejorDia]}.`;
  const filasTabla = semana.map((fecha, posicion) =>
    `<tr><th scope="row">${escaparHTML(formatearFechaLarga(fecha))}</th><td>${conteos[posicion] === null ? 'aún no ha llegado' : conteos[posicion]}</td></tr>`
  ).join('');
  return `
    <section class="tarjeta" aria-labelledby="titulo-grafica">
      <h2 id="titulo-grafica">Tareas completadas esta semana</h2>
      <p class="apagado">${escaparHTML(resumen)}</p>
      ${htmlBarrasSemana(conteos)}
      <div class="solo-lector"><table>
        <caption>Tareas completadas cada día de esta semana</caption>
        <tbody>${filasTabla}</tbody>
      </table></div>
    </section>`;
}

// Recibe los datos y hoy; devuelve los resúmenes que dan las secciones (Estudios, Proyectos, Hogar),
// en el orden del menú, sueltos: se reparten en la rejilla de la subpestaña «Semana».
function htmlResumenesPorArea(datos, hoy) {
  const resumenes = resumenesDeSecciones(datos, hoy);
  return resumenes.join('\n      ');
}

/* ----- Página Hoy: acciones de los botones ----- */

// Confirma como foco del día la tarea propuesta.
async function confirmarFoco() {
  // Los pasos de proyectos con fecha también pueden ser el foco
  const propuesta = calcularFocoPropuesto(await leerTareasYPasos(), obtenerHoy());
  if (!propuesta) return;
  claveFocoPendiente = 'elegir-otro-foco';
  await guardarFocoDelDia(propuesta.id);
  mostrarNotificacion(`Foco de hoy: «${propuesta.titulo}».`);
}

// Enseña el desplegable para elegir otra tarea de foco.
function empezarElegirFoco() {
  estadoHoy.eligiendoFoco = true;
  claveFocoPendiente = 'foco-elegida';
  programarRepintado();
}

// Cierra el desplegable sin cambiar nada.
function cancelarElegirFoco() {
  estadoHoy.eligiendoFoco = false;
  claveFocoPendiente = 'elegir-otro-foco';
  programarRepintado();
}

// Recibe el formulario «Elegir otra» y guarda la tarea elegida como foco confirmado del día.
async function guardarFocoElegido(formulario) {
  const tareaId = formulario.elements.tareaId.value;
  const titulo = await tituloDeElemento(tareaId);  // Puede ser una tarea o un paso de proyecto
  if (!titulo) return;
  estadoHoy.eligiendoFoco = false;
  claveFocoPendiente = 'elegir-otro-foco';
  await guardarFocoDelDia(tareaId);
  mostrarNotificacion(`Foco de hoy: «${titulo}».`);
}

// Recibe el botón de una respuesta de «Por confirmar»; deja el foco en la siguiente pregunta (la fila desaparece al
// repintar) y devuelve el id de la tarea. Si era la última, la tarjeta entera desaparece: el foco va al título de la página.
function prepararRespuestaPorConfirmar(boton) {
  const fila = boton.closest('li');
  const vecina = fila.nextElementSibling || fila.previousElementSibling;
  const siguiente = vecina && vecina.querySelector('[data-accion="confirmar-hecha"]');
  claveFocoPendiente = siguiente ? siguiente.dataset.claveFoco : 'titulo-hoy';
  return boton.dataset.tarea;
}

// «Sí, la hice»: queda hecha el día de su fecha (a tiempo) y ofrece «Deshacer».
async function responderSiLaHice(boton) {
  const tareaId = prepararRespuestaPorConfirmar(boton);
  const titulo = await tituloDeElemento(tareaId);
  const registro = await confirmarTareaHecha(tareaId);
  if (!registro) return;
  mostrarNotificacion(`«${titulo}» marcada como hecha.`, {
    texto: 'Deshacer',
    alPulsar: async () => {
      await deshacerTareaHecha(registro);
      mostrarNotificacion(`«${titulo}» vuelve a estar por confirmar.`);
    }
  });
}

// «No»: sigue pendiente y vencida, y ofrece «Deshacer».
async function responderNoLaHiceDesdeBoton(boton) {
  const tareaId = prepararRespuestaPorConfirmar(boton);
  const titulo = await tituloDeElemento(tareaId);
  if (!await responderNoLaHice(tareaId)) return;
  mostrarNotificacion(`«${titulo}» sigue pendiente (vencida).`, {
    texto: 'Deshacer',
    alPulsar: async () => {
      await deshacerNoLaHice(tareaId);
      mostrarNotificacion(`«${titulo}» vuelve a estar por confirmar.`);
    }
  });
}

// Recibe el botón «Para hoy» de una fila de «Próximas tareas»; copia ese elemento a «Para hoy».
async function copiarAParaHoyDesdeBoton(boton) {
  const elemento = (await leerTareasYPasos()).find((candidato) => candidato.id === boton.dataset.elemento);
  if (!elemento) return;
  await copiarAParaHoy(elemento);
  mostrarNotificacion(`«${elemento.titulo}» está en Para hoy.`);
}

// Recibe el botón «Quitar» de una fila de «Para hoy»; la quita (la tarea sigue donde estaba).
async function quitarDeParaHoyDesdeBoton(boton) {
  dejarFocoEnLaFila(boton);
  await quitarDeParaHoy(boton.dataset.documento);
}

// Recibe el botón de una flecha del tablero y mueve la semana mostrada (el foco se queda en la flecha).
function cambiarSemanaTablero(boton) {
  estadoHoy.desplazamientoSemanas += Number(boton.dataset.pasos);
  claveFocoPendiente = boton.dataset.claveFoco;
  programarRepintado();
}

// Atajo ← / →: con el foco dentro del tablero cambia de semana, igual que las flechas (que reciben el foco al repintar).
function pasarSemanaConTeclado(pasos) {
  cambiarSemanaTablero(buscar(`[data-accion="cambiar-semana"][data-pasos="${pasos}"]`));
}
registrarAtajoPeriodo('.tarjeta-tablero', () => pasarSemanaConTeclado(-1), () => pasarSemanaConTeclado(1));

// Recibe el contenido recién pintado. Si el tablero acaba de aparecer (no si solo se repinta) y la pantalla es de móvil,
// que está en una sola columna, lleva el día de hoy a la vista; así no hay que bajar hasta él.
function alPintarTablero(contenido) {
  const hayTablero = Boolean(buscar('.tablero-semana', contenido));
  const diaDeHoy = buscar('.dia-tablero.es-hoy', contenido);
  if (hayTablero && !estadoHoy.tableroVisible && esMovil() && diaDeHoy) diaDeHoy.scrollIntoView({ block: 'start' });
  estadoHoy.tableroVisible = hayTablero;
}

// Recibe el selector de días de «Próximas tareas» y guarda su valor en el ajuste.
async function cambiarDiasProximos(selector) {
  await guardarValoresAjustes({ diasProximosHoy: Number(selector.value) });
}

// Recibe el formulario de la bandeja y guarda la nota (el origen sale del ancho de la pantalla).
async function guardarNotaBandeja(formulario) {
  const campo = formulario.elements.texto;
  const nota = await crearNotaBandeja(campo.value, esMovil() ? 'movil' : 'pc');
  const vacia = nota === null;
  campo.setAttribute('aria-invalid', String(vacia));
  buscar('#error-bandeja').hidden = !vacia;
  if (vacia) {
    campo.focus();
    return;
  }
  claveFocoPendiente = 'bandeja-texto';  // Para apuntar otra nota seguida
  mostrarNotificacion('Nota guardada en la bandeja.');
}

// Recibe el botón de un día (o «Marcar hoy») de un hábito y lo marca o desmarca.
async function alternarHabitoDesdeBoton(boton) {
  await alternarMarcaHabito(boton.dataset.habito, boton.dataset.dia);
}

// Partes de Hoy (ver 36-subpestanas.js): lo de ahora, lo que viene y el repaso de la semana.
const SUBPESTANAS_HOY = [
  // Avisos: lo que ya cuentan sus bloques: «Por confirmar» en Ahora y las vencidas de «Próximas tareas»
  { id: 'ahora', titulo: 'Ahora', avisos: (datos, hoy) => calcularPorConfirmar(combinarTareasYPasos(datos), hoy).length },
  { id: 'proximas', titulo: 'Próximas', avisos: (datos, hoy) => calcularProximosDias(combinarTareasYPasos(datos), hoy).vencidas.length },
  { id: 'semana', titulo: 'Semana', cajonCerrado: true }   // Con el cajón abierto no caben las 7 columnas
];

// Recibe los datos y la subpestaña abierta; devuelve la página Hoy ({ cabecera, acciones, cuerpo }).
async function vistaHoy(datos, id, subpestana) {
  const hoy = obtenerHoy();
  if (await prepararSeccionesParaHoy()) datos = await leerDatosParaPintar();  // Por ejemplo, Hogar copia los fijos del mes
  // Tareas y pasos de proyectos con fecha, todo junto
  const elementos = combinarTareasYPasos(datos);
  // Lo hecho en días anteriores sale de Para hoy y se limpia aquí, al cargar
  const documentosParaHoy = await limpiarParaHoy(datos.paraHoy, elementos, hoy);
  const filasParaHoy = calcularParaHoy(elementos, documentosParaHoy, hoy);
  // Las por confirmar no se ofrecen como foco: primero hay que saber si la hiciste
  const pendientes = ordenarPendientes(elementos).filter((tarea) => !estaPorConfirmar(tarea, hoy));
  // Cada subpestaña reparte sus bloques (los de DECISIONES.md · Página Hoy); el aviso de revisión va siempre arriba
  const bloquesPorSubpestana = {
    ahora: () => [
      htmlBloqueFoco(calcularEstadoFoco(elementos, datos.foco.find((doc) => doc.id === hoy), hoy), pendientes, hoy),
      htmlBloquePorConfirmar(calcularPorConfirmar(elementos, hoy), datos, hoy),
      htmlBloqueParaHoy(filasParaHoy, hoy)
    ],
    proximas: () => [
      htmlBloqueProximasTareas(calcularProximosDias(elementos, hoy), new Set(filasParaHoy.map((fila) => fila.documento.refId)), hoy),
      htmlBloqueBandeja(ordenarNotas(datos.bandeja))
    ],
    semana: () => [
      htmlBloqueTablero(calcularTableroSemana(elementos, filasParaHoy, hoy, estadoHoy.desplazamientoSemanas), hoy),
      htmlBloqueHabitos(listarHabitos(datos.habitos), datos.habitosMarcas, hoy),
      htmlBloqueGrafica(elementos, hoy),
      htmlResumenesPorArea(datos, hoy)
    ]
  };
  return {
    cabecera: `<h1 tabindex="-1" data-clave-foco="titulo-hoy">${formatearFechaLarga(hoy)}</h1><div class="subtitulo">Lo que toca hoy y lo que viene</div>`,
    // No es otro formulario: abre el del cajón con el foco en el título
    acciones: '<button type="button" class="boton boton-primario" data-accion="nueva-tarea">Añadir tarea</button>',
    cuerpo: `${avisosDeSecciones(datos, hoy)}<div class="rejilla rejilla-hoy">${bloquesPorSubpestana[subpestana]().join('')}</div>`
  };
}

registrarSeccion({ id: 'hoy', titulo: 'Hoy', orden: 1, cajonAbierto: true, vista: vistaHoy, subpestanas: SUBPESTANAS_HOY,
  enganches: { alPintar: alPintarTablero } });
registrarAcciones({
  'confirmar-foco': () => confirmarFoco(),
  'elegir-otro-foco': () => empezarElegirFoco(),
  'cancelar-elegir-foco': () => cancelarElegirFoco(),
  'confirmar-hecha': responderSiLaHice,
  'confirmar-no': responderNoLaHiceDesdeBoton,
  'alternar-habito': alternarHabitoDesdeBoton,
  'copiar-para-hoy': copiarAParaHoyDesdeBoton,
  'quitar-para-hoy': quitarDeParaHoyDesdeBoton,
  'cambiar-semana': cambiarSemanaTablero
});
registrarCambio('select[data-dias-proximos]', cambiarDiasProximos);
registrarFormularios({
  'form-foco': guardarFocoElegido,
  'form-bandeja': guardarNotaBandeja
});
