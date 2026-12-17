/* ----- Página Proyectos: seguimiento (inactividad, metas, pasos por semana, revisión) ----- */

// Lo que el usuario está haciendo en el seguimiento (no se guarda)
const estadoSeguimiento = {
  creandoMeta: false,          // Formulario «Añadir meta» abierto
  editandoMeta: null,          // id de la meta que se está editando
  filtroSemanas: null,         // id del proyecto de la gráfica de pasos (null = todos)
  editandoEntrada: null,       // id de la entrada del diario que se está editando
  viendoRevisiones: false      // Lista de revisiones anteriores desplegada
};

/* ----- Inactividad ----- */

// Recibe los datos y hoy; devuelve un aviso por cada proyecto En curso parado N días o más (Ajustes).
function htmlAvisosInactividad(datos, hoy) {
  return listarProyectosInactivos(datos.proyectos, hoy).map((proyecto) => {
    const id = escaparHTML(proyecto.id);
    return `
      <section class="aviso" aria-label="Aviso de inactividad: ${escaparHTML(proyecto.nombre)}">
        ${ICONO_AVISO}
        <div class="aviso-contenido">
          <p><strong>«${escaparHTML(proyecto.nombre)}» lleva ${diasSinActividad(proyecto, hoy)} días sin avances.</strong>
            Salta el aviso a los ${valorAjuste('diasInactividad')} días sin actividad. Decide si lo pausas o lo retomas.</p>
          <div class="botones">
            <button type="button" class="boton" data-accion="pausar-proyecto" data-proyecto="${id}">Pausar proyecto</button>
            <button type="button" class="boton boton-primario" data-accion="retomar-proyecto" data-proyecto="${id}">Retomar y elegir paso</button>
          </div>
        </div>
      </section>`;
  }).join('');
}

// Recibe un proyecto y hoy; devuelve la etiqueta «Inactivo N días» de su tarjeta (o '' si no lo está).
function htmlEtiquetaInactivo(proyecto, hoy) {
  if (!estaInactivo(proyecto, hoy)) return '';
  return `<span class="etiqueta-inactivo">${ICONO_AVISO}Inactivo ${diasSinActividad(proyecto, hoy)} días</span>`;
}

/* ----- Metas ----- */

// Recibe una meta (o null si es nueva) y los datos; devuelve su formulario: texto, proyectos y pasos vinculados.
function htmlFormularioMeta(meta, datos) {
  const proyectoIds = meta ? meta.proyectoIds || [] : [];
  const pasoIds = meta ? meta.pasoIds || [] : [];
  const prefijo = meta ? `meta-${meta.id}` : 'meta-nueva';
  const casillasProyectos = ordenarPorNombre(datos.proyectos).map((proyecto) => `
    <label class="casilla"><input type="checkbox" name="proyectoIds" value="${escaparHTML(proyecto.id)}" ${proyectoIds.includes(proyecto.id) ? 'checked' : ''}>
      <span>${escaparHTML(proyecto.nombre)}</span></label>`).join('');
  const pasosPorProyecto = ordenarPorNombre(datos.proyectos).map((proyecto) => {
    const vigentes = pasosVigentes(pasosDelProyecto(datos.pasos, proyecto.id));
    if (vigentes.length === 0) return '';
    const abierto = vigentes.some((paso) => pasoIds.includes(paso.id));
    return `
      <details ${abierto ? 'open' : ''}><summary class="resumen-plegable">Pasos de «${escaparHTML(proyecto.nombre)}»</summary>
        ${vigentes.map((paso) => `
          <label class="casilla"><input type="checkbox" name="pasoIds" value="${escaparHTML(paso.id)}" ${pasoIds.includes(paso.id) ? 'checked' : ''}>
            <span>${escaparHTML(paso.texto)}</span></label>`).join('')}
      </details>`;
  }).join('');
  return `
    <form class="formulario" data-formulario="meta" ${meta ? `data-meta="${escaparHTML(meta.id)}"` : ''} novalidate>
      <div class="campo">
        <label for="${prefijo}-texto">Meta</label>
        <input type="text" id="${prefijo}-texto" name="texto" value="${escaparHTML(meta ? meta.texto : '')}" autocomplete="off"
          data-clave-foco="${prefijo}-texto" aria-describedby="${prefijo}-error">
        <p class="error-campo" id="${prefijo}-error" data-error="texto" hidden></p>
      </div>
      <fieldset class="grupo-opciones"><legend>Proyectos vinculados</legend>${casillasProyectos || '<p class="apagado">Aún no hay proyectos.</p>'}</fieldset>
      <fieldset class="grupo-opciones"><legend>O pasos concretos (opcional)</legend>${pasosPorProyecto || '<p class="apagado">Aún no hay pasos.</p>'}</fieldset>
      <p class="apagado">Si eliges pasos, el avance sale de ellos; si no, de los proyectos.</p>
      <div class="botones">
        <button type="submit" class="boton boton-primario">${meta ? 'Guardar meta' : 'Añadir meta'}</button>
        <button type="button" class="boton" data-accion="cancelar-meta">Cancelar</button>
      </div>
    </form>`;
}

// Recibe una meta y los datos; devuelve su fila con el avance calculado (o su formulario si se edita).
function htmlMeta(meta, datos) {
  if (estadoSeguimiento.editandoMeta === meta.id) return `<li class="meta">${htmlFormularioMeta(meta, datos)}</li>`;
  const avance = calcularAvanceMeta(meta, datos.proyectos, datos.pasos);
  const nombres = datos.proyectos.filter((proyecto) => (meta.proyectoIds || []).includes(proyecto.id)).map((proyecto) => proyecto.nombre);
  const id = escaparHTML(meta.id);
  return `
    <li class="meta">
      <div class="meta-cabecera">
        <span class="meta-texto">${escaparHTML(meta.texto)}</span>
        <span class="avance-texto">${escaparHTML(avance.texto)}</span>
      </div>
      <div class="barra-avance" role="progressbar" aria-label="Avance de la meta «${escaparHTML(meta.texto)}»"
        aria-valuemin="0" aria-valuemax="${PORCENTAJE_COMPLETO}" aria-valuenow="${avance.porcentaje}"><span style="width: ${avance.porcentaje}%"></span></div>
      <p class="apagado">${escaparHTML(avance.detalle)}</p>
      ${nombres.length ? `<div class="chips-meta">${nombres.map((nombre) => `<span class="chip">${escaparHTML(nombre)}</span>`).join('')}</div>` : ''}
      <div class="botones">
        <button type="button" class="boton" data-accion="editar-meta" data-meta="${id}" data-clave-foco="editar-meta-${id}" aria-label="Editar la meta «${escaparHTML(meta.texto)}»">Editar</button>
        <button type="button" class="boton" data-accion="borrar-meta" data-meta="${id}" aria-label="Borrar la meta «${escaparHTML(meta.texto)}»">Borrar</button>
      </div>
    </li>`;
}

// Recibe los datos; devuelve el bloque «Metas».
function htmlBloqueMetas(datos) {
  const metas = [...datos.metas].sort((a, b) => a.texto.localeCompare(b.texto, 'es'));
  return `
    <section class="tarjeta" aria-labelledby="titulo-metas">
      <h2 id="titulo-metas">Metas</h2>
      <p class="apagado">Se calculan solas desde los proyectos o pasos vinculados.</p>
      <ul class="lista-metas">${metas.map((meta) => htmlMeta(meta, datos)).join('') || '<li class="lista-vacia">Aún no hay metas.</li>'}</ul>
      ${estadoSeguimiento.creandoMeta
        ? htmlFormularioMeta(null, datos)
        : '<button type="button" class="boton" data-accion="nueva-meta" data-clave-foco="nueva-meta">Añadir meta</button>'}
    </section>`;
}

/* ----- Pasos completados por semana ----- */

// Recibe los datos y hoy; devuelve el bloque «Pasos completados» con su filtro por proyecto.
function htmlBloquePasosPorSemana(datos, hoy) {
  const filtro = estadoSeguimiento.filtroSemanas;
  const semanas = contarPasosPorSemana(datos.pasos, hoy, valorAjuste('semanasGraficaPasos'), filtro);
  const [anterior, actual] = semanas.slice(-2).map((semana) => semana.cantidad);
  const boton = (proyectoId, nombre) => `
    <button type="button" class="boton-filtro" data-accion="filtrar-semanas" data-proyecto="${escaparHTML(proyectoId || '')}"
      data-clave-foco="filtro-semanas-${escaparHTML(proyectoId || 'todos')}" aria-pressed="${(filtro || '') === (proyectoId || '')}">${escaparHTML(nombre)}</button>`;
  const filas = semanas.map((semana, posicion) =>
    `<tr><th scope="row">Semana del ${escaparHTML(etiquetaSemana(semana.lunes))}${posicion === semanas.length - 1 ? ' (en curso)' : ''}</th><td>${semana.cantidad}</td></tr>`).join('');
  return `
    <section class="tarjeta" aria-labelledby="titulo-pasos-semana">
      <h2 id="titulo-pasos-semana">Pasos completados</h2>
      <p class="apagado">Por semana. La barra suave es la semana en curso.</p>
      <div class="filtros" role="group" aria-label="Filtrar por proyecto">
        ${boton(null, 'Todos')}${ordenarPorNombre(datos.proyectos).map((proyecto) => boton(proyecto.id, proyecto.nombre)).join('')}
      </div>
      <p>Esta semana: ${actual}. La anterior: ${anterior}.</p>
      ${htmlGraficaBarras(semanas.map((semana) => semana.cantidad), semanas.map((semana) => etiquetaSemana(semana.lunes)), { posicionSuave: semanas.length - 1 })}
      <div class="solo-lector"><table><caption>Pasos completados por semana</caption><tbody>${filas}</tbody></table></div>
    </section>`;
}

/* ----- Revisión semanal ----- */

// Recibe los datos y hoy; devuelve el bloque «Revisión semanal»: el formulario con el borrador
// (o la revisión de esta semana, si ya está guardada) y las revisiones anteriores.
function htmlBloqueRevision(datos, hoy) {
  const semana = calcularSemana(hoy);
  const grupos = pasosHechosEnSemana(datos.pasos, datos.proyectos, semana);
  const guardada = revisionDeLaSemana(datos.diario, semana);
  const nombreDia = nombreDiaDeRevision('diaRevisionProyectos');
  const fechaRevision = fechaDelDiaEnSemana(semana, valorAjuste('diaRevisionProyectos'));
  // Si el día de revisión de esta semana ya pasó sin hacerla, se dice «pendiente desde»
  const cuando = `${hoy > fechaRevision ? 'Pendiente desde el' : 'Toca el'} ${nombreDia} ${Number(fechaRevision.slice(8, 10))}`;
  const etiqueta = esDiaDeRevision('diaRevisionProyectos', hoy) && !guardada ? `<span class="etiqueta-toca-hoy">Toca hoy · ${nombreDia}</span>`
    : `<span class="apagado">${guardada ? 'Hecha esta semana' : cuando}</span>`;
  const contenido = guardada
    ? `<p>Revisión de esta semana guardada el ${escaparHTML(formatearFechaCorta(guardada.fecha))} en el diario general.</p>
       <ul class="lista-diario">${htmlEntradaDiario(guardada)}</ul>`
    : `<p>${escaparHTML(resumirSemanaDeProyectos(grupos))}</p>
       <form class="formulario" id="form-revision" novalidate>
         <div class="campo">
           <label for="revision-avanzado">${PARTES_REVISION[0].titulo} <span class="apagado">(borrador con tus pasos, editable)</span></label>
           <textarea id="revision-avanzado" name="avanzado" rows="4" data-clave-foco="revision-avanzado" aria-describedby="revision-error">${escaparHTML(generarBorradorRevision(grupos))}</textarea>
         </div>
         <div class="campo">
           <label for="revision-bloquea">${PARTES_REVISION[1].titulo}</label>
           <textarea id="revision-bloquea" name="bloquea" rows="2"></textarea>
         </div>
         <div class="campo">
           <label for="revision-prioridad">${PARTES_REVISION[2].titulo}</label>
           <textarea id="revision-prioridad" name="prioridad" rows="2"></textarea>
         </div>
         <p class="error-campo" id="revision-error" data-error="texto" hidden></p>
         <button type="submit" class="boton boton-primario">Guardar revisión</button>
       </form>`;
  const anteriores = listarRevisiones(datos.diario).filter((entrada) => !guardada || entrada.id !== guardada.id);
  const listaAnteriores = estadoSeguimiento.viendoRevisiones
    ? `<ul class="lista-diario">${anteriores.map(htmlEntradaDiario).join('') || '<li class="lista-vacia">Aún no hay revisiones anteriores.</li>'}</ul>`
    : '';
  return `
    <section class="tarjeta" aria-labelledby="titulo-revision">
      <div class="tarjeta-cabecera"><h2 id="titulo-revision" tabindex="-1">Revisión semanal</h2>${etiqueta}</div>
      ${contenido}
      <button type="button" class="boton" data-accion="ver-revisiones" data-clave-foco="ver-revisiones" aria-expanded="${estadoSeguimiento.viendoRevisiones}">
        ${estadoSeguimiento.viendoRevisiones ? 'Ocultar anteriores' : `Ver anteriores (${anteriores.length})`}</button>
      ${listaAnteriores}
      <p class="apagado">Se guarda en el diario general.</p>
    </section>`;
}

/* ----- Diario: entradas con «Editar» y «Borrar» (también las revisiones) ----- */

// Recibe una entrada del diario; devuelve su fila con «Editar» y «Borrar» (o su formulario si se edita).
function htmlEntradaDiario(entrada) {
  const id = escaparHTML(entrada.id);
  if (estadoSeguimiento.editandoEntrada === entrada.id) {
    return `
      <li class="entrada-diario editando">
        <form class="formulario" data-formulario="editar-entrada" data-entrada="${id}" novalidate>
          <div class="campo">
            <label for="entrada-${id}-texto">Texto</label>
            <textarea id="entrada-${id}-texto" name="texto" rows="${entrada.tipo === TIPO_ENTRADA_REVISION ? 8 : 3}"
              data-clave-foco="entrada-${id}-texto" aria-describedby="entrada-${id}-error">${escaparHTML(entrada.texto)}</textarea>
            <p class="error-campo" id="entrada-${id}-error" data-error="texto" hidden></p>
          </div>
          <div class="campo">
            <label for="entrada-${id}-fecha">Fecha</label>
            <input type="date" id="entrada-${id}-fecha" name="fecha" value="${escaparHTML(entrada.fecha)}">
          </div>
          <div class="botones">
            <button type="submit" class="boton boton-primario">Guardar</button>
            <button type="button" class="boton" data-accion="cancelar-editar-entrada">Cancelar</button>
          </div>
        </form>
      </li>`;
  }
  return `
    <li class="entrada-diario">
      <span class="entrada-diario-fecha">${escaparHTML(formatearFechaCorta(entrada.fecha))}</span>
      <span class="entrada-diario-texto">${escaparHTML(entrada.texto)}</span>
      <span class="botones">
        <button type="button" class="boton" data-accion="editar-entrada" data-entrada="${id}" data-clave-foco="editar-entrada-${id}"
          aria-label="Editar la entrada del ${escaparHTML(formatearFechaCorta(entrada.fecha))}">Editar</button>
        <button type="button" class="boton" data-accion="borrar-entrada" data-entrada="${id}"
          aria-label="Borrar la entrada del ${escaparHTML(formatearFechaCorta(entrada.fecha))}">Borrar</button>
      </span>
    </li>`;
}

/* ----- Hoy: aviso del día de revisión y resumen de Proyectos ----- */

// Recibe los datos y hoy; el día de revisión (domingo por defecto), si aún no se ha hecho, devuelve el aviso de la revisión semanal.
function htmlAvisoRevisionEnHoy(datos, hoy) {
  if (!esDiaDeRevision('diaRevisionProyectos', hoy)) return '';
  const semana = calcularSemana(hoy);
  if (revisionDeLaSemana(datos.diario, semana)) return '';
  const grupos = pasosHechosEnSemana(datos.pasos, datos.proyectos, semana);
  return `
    <section class="aviso aviso-toca-hoy" aria-labelledby="titulo-aviso-revision">
      ${ICONO_AVISO}
      <div class="aviso-contenido">
        <h2 id="titulo-aviso-revision">Hoy es ${nombreDiaDeRevision('diaRevisionProyectos')}: toca la revisión semanal <span class="etiqueta-toca-hoy">Toca hoy</span></h2>
        <p>${escaparHTML(resumirSemanaDeProyectos(grupos))} El borrador ya está preparado con tus pasos.</p>
        <button type="button" class="boton boton-primario" data-accion="empezar-revision">Empezar la revisión</button>
      </div>
    </section>`;
}

// Recibe los datos y hoy; devuelve el resumen de Proyectos para Hoy: cuántos en curso, el más
// reciente con su siguiente paso y avance, y cuántos están inactivos.
function htmlResumenProyectos(datos, hoy) {
  const enCurso = datos.proyectos.filter((proyecto) => proyecto.estado === ESTADO_EN_CURSO);
  const inactivos = listarProyectosInactivos(datos.proyectos, hoy).length;
  let contenido = '<p class="apagado">Ningún proyecto en curso.</p>';
  if (enCurso.length > 0) {
    // El que se ha movido más recientemente es el que más probablemente toca seguir
    const principal = [...enCurso].sort((a, b) => (b.ultimaActividad || '').localeCompare(a.ultimaActividad || ''))[0];
    const pasos = pasosDelProyecto(datos.pasos, principal.id);
    const siguiente = siguientePaso(pasos);
    contenido = `
      <p class="apagado">${enCurso.length === 1 ? 'Uno en curso' : `${enCurso.length} en curso`}</p>
      <p class="cifra-resumen-texto">${escaparHTML(siguiente ? `Siguiente: ${siguiente.texto}` : 'Sin pasos pendientes')}</p>
      <p class="apagado">${escaparHTML(principal.nombre)} · ${calcularAvance(pasos).porcentaje} %</p>
      ${inactivos ? `<p class="fecha-atencion">${ICONO_AVISO}${inactivos === 1 ? '1 proyecto inactivo' : `${inactivos} proyectos inactivos`}</p>` : ''}`;
  }
  return `
    <section class="tarjeta" aria-labelledby="titulo-resumen-proyectos">
      <h2 id="titulo-resumen-proyectos">Proyectos</h2>
      ${contenido}
      <a class="volver" href="#proyectos">Ir a Proyectos</a>
    </section>`;
}

/* ----- Acciones ----- */

// Recibe el botón «Pausar proyecto» del aviso de inactividad y lo pasa a En pausa.
async function pausarProyectoDesdeBoton(boton) {
  const proyecto = await cambiarEstadoProyecto(boton.dataset.proyecto, ESTADO_EN_PAUSA);
  claveFocoPendiente = 'nuevo-proyecto';
  mostrarNotificacion(`«${proyecto.nombre}» en pausa.`);
}

// Recibe el botón «Retomar y elegir paso»: cuenta como actividad y abre el proyecto con el foco en su siguiente paso.
async function retomarProyectoDesdeBoton(boton) {
  const proyectoId = boton.dataset.proyecto;
  const siguiente = await retomarProyecto(proyectoId);
  claveFocoPendiente = siguiente ? `marcar-${siguiente.id}` : 'nuevo-paso-texto';
  location.hash = `#proyectos/${encodeURIComponent(proyectoId)}`;
}

// Abre el formulario «Añadir meta».
function empezarNuevaMeta() {
  estadoSeguimiento.creandoMeta = true;
  estadoSeguimiento.editandoMeta = null;
  claveFocoPendiente = 'meta-nueva-texto';
  programarRepintado();
}

// Recibe el botón «Editar» de una meta y abre su formulario.
function empezarEditarMeta(boton) {
  estadoSeguimiento.editandoMeta = boton.dataset.meta;
  estadoSeguimiento.creandoMeta = false;
  claveFocoPendiente = `meta-${boton.dataset.meta}-texto`;
  programarRepintado();
}

// Cierra el formulario de meta (nueva o editada) sin guardar.
function cancelarMeta() {
  claveFocoPendiente = estadoSeguimiento.editandoMeta ? `editar-meta-${estadoSeguimiento.editandoMeta}` : 'nueva-meta';
  estadoSeguimiento.creandoMeta = false;
  estadoSeguimiento.editandoMeta = null;
  programarRepintado();
}

// Recibe el formulario de una meta y la guarda (nueva o editada).
async function guardarMetaDesdeFormulario(formulario) {
  const marcados = (nombre) => buscarTodos(`input[name="${nombre}"]:checked`, formulario).map((casilla) => casilla.value);
  const datos = { texto: formulario.elements.texto.value, proyectoIds: marcados('proyectoIds'), pasoIds: marcados('pasoIds') };
  const primerCampoErroneo = mostrarErroresFormulario(formulario, validarMeta(datos));
  if (primerCampoErroneo) {
    primerCampoErroneo.focus();
    return;
  }
  const metaId = formulario.dataset.meta;
  const meta = metaId ? await editarMeta(metaId, datos) : await crearMeta(datos);
  estadoSeguimiento.creandoMeta = false;
  estadoSeguimiento.editandoMeta = null;
  claveFocoPendiente = `editar-meta-${meta.id}`;
  programarRepintado();
  mostrarNotificacion(metaId ? 'Meta guardada.' : `Meta añadida: «${meta.texto}».`);
}

// Recibe el botón «Borrar» de una meta; la borra y ofrece «Deshacer».
async function borrarMetaDesdeBoton(boton) {
  const meta = await store.get(COLECCION_METAS, boton.dataset.meta);
  if (!meta) return;
  claveFocoPendiente = 'nueva-meta';
  await store.remove(COLECCION_METAS, meta.id);
  mostrarNotificacion(`Meta borrada: «${meta.texto}».`, {
    texto: 'Deshacer',
    alPulsar: async () => {
      await store.set(COLECCION_METAS, meta.id, meta);
      mostrarNotificacion('Meta recuperada.');
    }
  });
}

// Recibe el botón de filtro de la gráfica de pasos y aplica su proyecto (vacío = todos).
function filtrarPasosPorSemana(boton) {
  estadoSeguimiento.filtroSemanas = boton.dataset.proyecto || null;
  claveFocoPendiente = boton.dataset.claveFoco;
  programarRepintado();
}

// Recibe el formulario de la revisión semanal y la guarda en el diario general.
async function enviarRevisionSemanal(formulario) {
  const respuestas = Object.fromEntries(PARTES_REVISION.map(({ campo }) => [campo, formulario.elements[campo].value]));
  const vacia = !componerTextoRevision(respuestas);
  const error = buscar('#revision-error', formulario);
  error.hidden = !vacia;
  if (vacia) {
    error.textContent = 'Escribe al menos una de las tres partes.';
    formulario.elements.avanzado.focus();
    return;
  }
  await guardarRevisionSemanal(respuestas);
  claveFocoPendiente = 'ver-revisiones';
  mostrarNotificacion('Revisión semanal guardada en el diario general.');
}

// Abre o cierra la lista de revisiones anteriores.
function alternarRevisionesAnteriores() {
  estadoSeguimiento.viendoRevisiones = !estadoSeguimiento.viendoRevisiones;
  claveFocoPendiente = 'ver-revisiones';
  programarRepintado();
}

// Desde el aviso de Hoy: va a Seguimiento con el foco en la revisión.
function empezarRevisionDesdeHoy() {
  irASubpestana('proyectos', 'seguimiento', 'revision-avanzado');
}

// Recibe el botón «Editar» de una entrada del diario y abre su formulario.
function empezarEditarEntrada(boton) {
  estadoSeguimiento.editandoEntrada = boton.dataset.entrada;
  claveFocoPendiente = `entrada-${boton.dataset.entrada}-texto`;
  programarRepintado();
}

// Cierra el formulario de la entrada sin guardar.
function cancelarEditarEntrada() {
  claveFocoPendiente = `editar-entrada-${estadoSeguimiento.editandoEntrada}`;
  estadoSeguimiento.editandoEntrada = null;
  programarRepintado();
}

// Recibe el formulario de una entrada del diario y guarda texto y fecha.
async function guardarEdicionEntrada(formulario) {
  const texto = formulario.elements.texto.value;
  const primerCampoErroneo = mostrarErroresFormulario(formulario, texto.trim() ? [] : [{ campo: 'texto', mensaje: 'La entrada no puede quedar vacía.' }]);
  if (primerCampoErroneo) {
    primerCampoErroneo.focus();
    return;
  }
  claveFocoPendiente = `editar-entrada-${formulario.dataset.entrada}`;
  estadoSeguimiento.editandoEntrada = null;
  await editarEntradaDiario(formulario.dataset.entrada, { texto, fecha: formulario.elements.fecha.value });
  mostrarNotificacion('Entrada guardada.');
}

// Recibe el botón «Borrar» de una entrada; la borra y ofrece «Deshacer».
async function borrarEntradaDesdeBoton(boton) {
  const entrada = await borrarEntradaDiario(boton.dataset.entrada);
  if (!entrada) return;
  mostrarNotificacion(`Entrada del ${formatearFechaCorta(entrada.fecha)} borrada.`, {
    texto: 'Deshacer',
    alPulsar: async () => {
      await restaurarEntradaDiario(entrada);
      mostrarNotificacion('Entrada recuperada.');
    }
  });
}

registrarAcciones({
  'pausar-proyecto': pausarProyectoDesdeBoton,
  'retomar-proyecto': retomarProyectoDesdeBoton,
  'nueva-meta': () => empezarNuevaMeta(),
  'editar-meta': empezarEditarMeta,
  'cancelar-meta': () => cancelarMeta(),
  'borrar-meta': borrarMetaDesdeBoton,
  'filtrar-semanas': filtrarPasosPorSemana,
  'ver-revisiones': () => alternarRevisionesAnteriores(),
  'empezar-revision': () => empezarRevisionDesdeHoy(),
  'editar-entrada': empezarEditarEntrada,
  'cancelar-editar-entrada': () => cancelarEditarEntrada(),
  'borrar-entrada': borrarEntradaDesdeBoton
});
registrarFormularios({
  'meta': guardarMetaDesdeFormulario,
  'form-revision': enviarRevisionSemanal,
  'editar-entrada': guardarEdicionEntrada
});
