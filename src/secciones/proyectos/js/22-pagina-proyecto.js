/* ----- Página Proyectos: vista de un proyecto (#proyectos/<id>) ----- */

// Lo que el usuario está haciendo en la vista del proyecto (no se guarda)
const estadoProyecto = {
  editandoDatos: false,       // Formulario de nombre y descripción abierto
  editandoPaso: null,         // id del paso que se está editando
  descartandoPaso: null,      // id del paso al que se le está poniendo el motivo para descartarlo
  propuestaDiario: null       // { pasoId, texto, clic } al marcar un paso: línea propuesta para el diario (clic: ver crearClicPaso)
};
// Atributo con el id del paso que se está arrastrando (para reordenar con el ratón en el PC)
const TIPO_DATO_ARRASTRE = 'text/plain';

// Devuelve el id del proyecto que se está viendo (sale de la dirección #proyectos/<id>).
function proyectoVisible() {
  return leerRuta().id;
}

// Recibe un paso pendiente con fecha y hoy; devuelve su fecha: azul, o roja con icono si está vencida. También la
// usan los pasos del tablero (21-pagina-proyectos.js).
function htmlFechaPasoPendiente(paso, hoy) {
  const fecha = describirFechaTarea(paso.fecha, hoy);
  return fecha.vencida
    ? `<span class="fecha-vencida">${ICONO_AVISO}${escaparHTML(fecha.texto)}</span>`
    : `<span class="fecha-tarea">${escaparHTML(fecha.texto)}</span>`;
}

// Recibe un paso y hoy; devuelve el texto de detalle de su fila (fecha, hecho, añadido…) en HTML.
function htmlDetallesPaso(paso, hoy) {
  const partes = [];
  if (paso.hecho && paso.fechaHecho) {
    partes.push(`<span class="hecho-texto">${ICONO_HECHO}Hecho · ${escaparHTML(formatearFechaCorta(paso.fechaHecho))}</span>`);
  }
  if (paso.fecha && !paso.hecho) partes.push(htmlFechaPasoPendiente(paso, hoy));
  if (paso.fecha && paso.hecho) partes.push(`<span class="apagado">Para el ${escaparHTML(formatearFechaCorta(paso.fecha))}</span>`);
  if (paso.añadidoEl) partes.push(`<span class="apagado">Añadido el ${escaparHTML(formatearFechaCorta(paso.añadidoEl))}</span>`);
  return partes.join('');
}

// Recibe un paso; devuelve su formulario de edición (texto y fecha opcional).
function htmlEditarPaso(paso) {
  const prefijo = `paso-${paso.id}`;
  return `
    <form class="formulario" data-formulario="editar-paso" data-paso="${escaparHTML(paso.id)}" novalidate>
      <div class="campo">
        <label for="${prefijo}-texto">Paso</label>
        <input type="text" id="${prefijo}-texto" name="texto" value="${escaparHTML(paso.texto)}" autocomplete="off"
          data-clave-foco="${prefijo}-texto" aria-describedby="${prefijo}-error">
        <p class="error-campo" id="${prefijo}-error" data-error="texto" hidden></p>
      </div>
      <label class="casilla"><input type="checkbox" name="conFecha" ${paso.fecha ? 'checked' : ''}><span>Con fecha</span></label>
      <div class="campo" data-campo-fecha ${paso.fecha ? '' : 'hidden'}>
        <label for="${prefijo}-fecha">Fecha del paso</label>
        <input type="date" id="${prefijo}-fecha" name="fecha" value="${escaparHTML(paso.fecha || '')}">
      </div>
      <div class="botones">
        <button type="submit" class="boton boton-primario">Guardar</button>
        <button type="button" class="boton" data-accion="cancelar-editar-paso">Cancelar</button>
      </div>
    </form>`;
}

// Recibe un paso; devuelve el formulario para descartarlo con un motivo opcional.
function htmlDescartarPaso(paso) {
  return `
    <form class="formulario-en-linea" data-formulario="descartar-paso" data-paso="${escaparHTML(paso.id)}" novalidate>
      <div class="campo">
        <label for="motivo-${escaparHTML(paso.id)}">Motivo (opcional)</label>
        <input type="text" id="motivo-${escaparHTML(paso.id)}" name="motivo" autocomplete="off" data-clave-foco="motivo-${escaparHTML(paso.id)}">
      </div>
      <button type="submit" class="boton boton-primario">Descartar</button>
      <button type="button" class="boton" data-accion="cancelar-descartar-paso">Cancelar</button>
    </form>`;
}

// Recibe un paso, su posición entre los vigentes, cuántos hay y hoy; devuelve su fila de la hoja de ruta.
// «Subir» y «Bajar» siempre (teclado y móvil); en el PC la fila también se puede arrastrar.
function htmlPasoProyecto(paso, posicion, total, hoy) {
  if (estadoProyecto.editandoPaso === paso.id) return `<li class="paso-proyecto editando">${htmlEditarPaso(paso)}</li>`;
  const id = escaparHTML(paso.id);
  const texto = escaparHTML(paso.texto);
  // aria-disabled (y no disabled) para que el botón no pierda el foco al llegar arriba o abajo
  const boton = (accion, etiqueta, nombreAccesible, desactivado) => `
    <button type="button" class="boton" data-accion="${accion}" data-paso="${id}" data-clave-foco="${accion}-${id}"
      aria-label="${nombreAccesible} «${texto}»" ${desactivado ? 'aria-disabled="true"' : ''}>${etiqueta}</button>`;
  return `
    <li class="paso-proyecto${paso.hecho ? ' hecho' : ''}" draggable="true" data-paso-arrastrable="${id}">
      <label class="casilla">
        <input type="checkbox" data-paso-marcar="${id}" data-clave-foco="marcar-${id}" ${paso.hecho ? 'checked' : ''}>
        <span>
          <span class="fila-tarea-titulo">${texto}</span>
          <span class="fila-tarea-detalles">${htmlDetallesPaso(paso, hoy)}</span>
        </span>
      </label>
      <div class="botones botones-paso">
        ${boton('subir-paso', '↑ Subir', 'Subir', posicion === 0)}
        ${boton('bajar-paso', '↓ Bajar', 'Bajar', posicion === total - 1)}
        ${boton('editar-paso', 'Editar', 'Editar', false)}
        ${boton('descartar-paso', 'Descartar', 'Descartar', false)}
      </div>
      ${estadoProyecto.descartandoPaso === paso.id ? htmlDescartarPaso(paso) : ''}
    </li>`;
}

const CLAVE_CAMPO_LINEA_DIARIO = 'linea-diario';

// Devuelve el aviso «Has marcado X. ¿Añado una línea al diario?» (o '' si no hay propuesta). El campo y el botón, los
// mismos que en el tablero (htmlCampoLineaDiario, 21-pagina-proyectos.js).
function htmlPropuestaDiario() {
  const propuesta = estadoProyecto.propuestaDiario;
  if (!propuesta) return '';
  return `
    <div class="propuesta-diario">
      <p>Has marcado un paso. ¿Añado una línea al diario?</p>
      <form class="formulario-en-linea linea-diario" data-formulario="propuesta-diario" novalidate>${htmlCampoLineaDiario({
        id: CLAVE_CAMPO_LINEA_DIARIO, etiqueta: 'Línea para el diario', texto: propuesta.texto, accionEscape: 'descartar-propuesta-diario' })}
        <button type="submit" class="boton boton-info">Añadir al diario</button>
        <button type="button" class="boton" data-accion="descartar-propuesta-diario">Ahora no</button>
      </form>
    </div>`;
}

// Recibe los pasos del proyecto (ordenados) y hoy; devuelve la hoja de ruta con su formulario y los descartados.
function htmlHojaDeRuta(pasos, hoy) {
  const vigentes = pasosVigentes(pasos);
  const descartados = pasos.filter((paso) => paso.descartado);
  const filas = vigentes.map((paso, posicion) => htmlPasoProyecto(paso, posicion, vigentes.length, hoy)).join('');
  const listaDescartados = descartados.length === 0 ? '' : `
    <div class="pasos-descartados">
      <h3>Pasos descartados (${descartados.length})</h3>
      <ul>${descartados.map((paso) => `
        <li>
          <span><span class="tachado">${escaparHTML(paso.texto)}</span>
            <span class="apagado">Descartado el ${escaparHTML(formatearFechaCorta(paso.descartadoEl))}${paso.motivo ? ` · «${escaparHTML(paso.motivo)}»` : ''}</span></span>
          <button type="button" class="boton" data-accion="restaurar-paso" data-paso="${escaparHTML(paso.id)}"
            data-clave-foco="restaurar-${escaparHTML(paso.id)}" aria-label="Restaurar «${escaparHTML(paso.texto)}»">Restaurar</button>
        </li>`).join('')}</ul>
    </div>`;
  return `
    <section class="tarjeta tarjeta-ancha" aria-labelledby="titulo-hoja-ruta" data-plegable="hoja-ruta">
      <div class="tarjeta-cabecera"><h2 id="titulo-hoja-ruta">Hoja de ruta</h2><span class="chip">${NOMBRE_ROADMAP}</span></div>
      <p class="apagado">El avance sale de las casillas de los pasos vigentes (los descartados no cuentan). Puedes añadir, editar, reordenar y descartar pasos en cualquier momento.</p>
      <ol class="lista-pasos" data-lista="pasos">${filas || '<li class="lista-vacia">Sin pasos todavía. Añade el primero.</li>'}</ol>
      ${htmlPropuestaDiario()}
      <form class="formulario" id="form-nuevo-paso" novalidate>
        <div class="campo">
          <label for="nuevo-paso-texto">Nuevo paso</label>
          <input type="text" id="nuevo-paso-texto" name="texto" autocomplete="off" data-clave-foco="nuevo-paso-texto" aria-describedby="nuevo-paso-error">
          <p class="error-campo" id="nuevo-paso-error" data-error="texto" hidden></p>
        </div>
        <label class="casilla"><input type="checkbox" name="conFecha"><span>Con fecha</span></label>
        <div class="campo" data-campo-fecha hidden>
          <label for="nuevo-paso-fecha">Fecha del paso</label>
          <input type="date" id="nuevo-paso-fecha" name="fecha">
        </div>
        <button type="submit" class="boton">Añadir paso</button>
      </form>
      ${listaDescartados}
    </section>`;
}

// Recibe las entradas del diario del proyecto y hoy; devuelve el bloque «Diario».
function htmlDiarioProyecto(entradas, hoy) {
  // Cada entrada lleva «Editar» y «Borrar» (ver 25-pagina-proyectos-seguimiento.js)
  const lista = entradas.map(htmlEntradaDiario).join('');
  return `
    <section class="tarjeta" aria-labelledby="titulo-diario" data-plegable="diario-proyecto">
      <div class="tarjeta-cabecera"><h2 id="titulo-diario">Diario</h2><span class="chip">${NOMBRE_DIARIO}</span></div>
      <form class="formulario" id="form-diario" novalidate>
        <div class="campo">
          <label for="diario-texto">Nueva entrada</label>
          <textarea id="diario-texto" name="texto" rows="3" data-clave-foco="diario-texto" aria-describedby="diario-error"></textarea>
          <p class="error-campo" id="diario-error" data-error="texto" hidden></p>
        </div>
        <div class="campo">
          <label for="diario-fecha">Fecha</label>
          <input type="date" id="diario-fecha" name="fecha" value="${hoy}">
        </div>
        <button type="submit" class="boton">Añadir entrada</button>
      </form>
      <ul class="lista-diario">${lista || '<li class="lista-vacia">Aún no hay entradas.</li>'}</ul>
    </section>`;
}

// Recibe el proyecto, sus pasos y sus entradas; devuelve el bloque «Ficheros del proyecto» (exportar, importar, ver).
function htmlFicherosProyecto(proyecto, pasos, entradas) {
  const vigentes = pasosVigentes(pasos);
  const anadidos = vigentes.filter((paso) => paso.añadidoEl).length;
  const descartados = pasos.length - vigentes.length;
  return `
    <section class="tarjeta" aria-labelledby="titulo-ficheros">
      <h2 id="titulo-ficheros">Ficheros del proyecto</h2>
      <p class="apagado">Se generan con cada cambio. Expórtalos o importa un .md editado fuera.</p>
      <div class="fichero-md">
        <div><strong>${NOMBRE_ROADMAP}</strong><span class="apagado">${vigentes.length} pasos vigentes · ${anadidos} añadidos · ${descartados} descartados</span></div>
        <div class="botones">
          <button type="button" class="boton" data-accion="exportar-roadmap">Exportar</button>
          <button type="button" class="boton" data-accion="importar-roadmap">Importar</button>
        </div>
      </div>
      <div class="fichero-md">
        <div><strong>${NOMBRE_DIARIO}</strong><span class="apagado">${entradas.length} ${entradas.length === 1 ? 'entrada' : 'entradas'}</span></div>
        <div class="botones">
          <button type="button" class="boton" data-accion="exportar-diario">Exportar</button>
          <button type="button" class="boton" data-accion="importar-diario">Importar</button>
        </div>
      </div>
      <div class="zona-soltar" data-zona-soltar>O arrastra aquí un ${NOMBRE_ROADMAP} o un ${NOMBRE_DIARIO}</div>
      <details><summary class="resumen-plegable">Ver ${NOMBRE_ROADMAP}</summary><pre class="vista-md">${escaparHTML(generarRoadmap(proyecto, pasos))}</pre></details>
      <details><summary class="resumen-plegable">Ver ${NOMBRE_DIARIO}</summary><pre class="vista-md">${escaparHTML(generarDiario(proyecto, entradas))}</pre></details>
      <p class="apagado">Al marcar el proyecto como Terminado se ofrece descargar el paquete final: la hoja de ruta real (hechos, añadidos y descartados, con fechas) y el diario completo.</p>
    </section>`;
}

// Recibe el proyecto; devuelve el bloque «Enlaces» con sus tres direcciones y el formulario para cambiarlas.
function htmlEnlacesProyecto(proyecto) {
  const enlaces = enlacesDeProyecto(proyecto);
  const campos = ENLACES_PROYECTO.map((enlace) => {
    const direccion = enlaces[enlace.id] && validarURL(enlaces[enlace.id]);
    return `
      <div class="campo">
        <label for="enlace-proyecto-${enlace.id}">${escaparHTML(enlace.nombre)}</label>
        ${direccion ? `<a href="${escaparHTML(direccion)}" target="_blank" rel="noopener" class="enlace-proyecto">${escaparHTML(direccion)}</a>` : ''}
        <input type="url" id="enlace-proyecto-${enlace.id}" name="${enlace.id}" value="${escaparHTML(enlaces[enlace.id] || '')}"
          placeholder="https://…" inputmode="url" autocomplete="off">
      </div>`;
  }).join('');
  return `
    <section class="tarjeta" aria-labelledby="titulo-enlaces-proyecto">
      <h2 id="titulo-enlaces-proyecto">Enlaces</h2>
      <form class="formulario" id="form-enlaces-proyecto" novalidate>
        ${campos}
        <button type="submit" class="boton">Guardar enlaces</button>
      </form>
    </section>`;
}

// Recibe el proyecto, los datos y hoy; devuelve el bloque de datos: estado, vínculo con Estudios y avance.
function htmlDatosProyecto(proyecto, datos, pasos, hoy) {
  const estados = ESTADOS_PROYECTO.map((estado) =>
    `<option value="${estado.id}"${estado.id === proyecto.estado ? ' selected' : ''}>${estado.nombre}</option>`).join('');
  // Se puede vincular cualquier tarea de Estudios pendiente (y la que ya esté vinculada, aunque esté hecha)
  const tareasEstudios = ordenarPendientes(datos.tasks).filter((tarea) => tarea.categoria === CATEGORIA_ESTUDIOS);
  const vinculada = datos.tasks.find((tarea) => tarea.id === proyecto.tareaEstudiosId);
  if (vinculada && !tareasEstudios.includes(vinculada)) tareasEstudios.unshift(vinculada);
  const opcionesEstudios = ['<option value="">Sin vincular</option>'].concat(tareasEstudios.map((tarea) =>
    `<option value="${escaparHTML(tarea.id)}"${tarea.id === proyecto.tareaEstudiosId ? ' selected' : ''}>${escaparHTML(tarea.titulo)}${tarea.fecha ? ` (${escaparHTML(formatearFechaCorta(tarea.fecha))})` : ''}</option>`)).join('');
  const formularioDatos = estadoProyecto.editandoDatos ? `
    <form class="formulario" id="form-datos-proyecto" novalidate>
      <div class="campo">
        <label for="datos-nombre">Nombre</label>
        <input type="text" id="datos-nombre" name="titulo" value="${escaparHTML(proyecto.nombre)}" autocomplete="off" data-clave-foco="datos-nombre" aria-describedby="datos-error">
        <p class="error-campo" id="datos-error" data-error="titulo" hidden></p>
      </div>
      <div class="campo">
        <label for="datos-descripcion">Descripción (opcional)</label>
        <input type="text" id="datos-descripcion" name="descripcion" value="${escaparHTML(proyecto.descripcion || '')}" autocomplete="off">
      </div>
      <div class="botones">
        <button type="submit" class="boton boton-primario">Guardar</button>
        <button type="button" class="boton" data-accion="cancelar-editar-datos-proyecto">Cancelar</button>
      </div>
    </form>`
    : '<button type="button" class="boton" data-accion="editar-datos-proyecto" data-clave-foco="editar-datos-proyecto">Editar nombre y descripción</button>';
  return `
    <section class="tarjeta" aria-label="Datos del proyecto">
      <div class="campos-en-linea">
        <div class="campo">
          <label for="estado-proyecto">Estado</label>
          <select id="estado-proyecto" data-estado-proyecto data-clave-foco="estado-proyecto">${estados}</select>
        </div>
        <div class="campo">
          <label for="vinculo-estudios">Vinculado a Estudios</label>
          <select id="vinculo-estudios" data-vinculo-estudios data-clave-foco="vinculo-estudios">${opcionesEstudios}</select>
        </div>
      </div>
      ${htmlVinculoEstudios(describirVinculoEstudios(vinculada, hoy))}
      ${htmlBarraAvance(calcularAvance(pasos), proyecto.nombre)}
      <p class="apagado">Actualizado ${escaparHTML(describirHaceCuanto(diasSinActividad(proyecto, hoy)))}</p>
      ${htmlEtiquetaInactivo(proyecto, hoy)}
      ${formularioDatos}
    </section>`;
}

// Recibe los datos y el id; devuelve la vista del proyecto (o «no encontrado»).
function vistaProyecto(datos, id) {
  const proyecto = datos.proyectos.find((candidato) => candidato.id === id);
  if (!proyecto) {
    return {
      cabecera: '<div><a class="volver" href="#proyectos">← Proyectos</a><h1>Proyecto no encontrado</h1></div>',
      cuerpo: '<section class="tarjeta"><p>Este proyecto no existe o se ha borrado.</p></section>'
    };
  }
  const hoy = obtenerHoy();
  const pasos = pasosDelProyecto(datos.pasos, proyecto.id);
  const entradas = entradasDelDiario(datos.diario, proyecto.id);
  return {
    cabecera: `<div><a class="volver" href="#proyectos">← Proyectos</a><h1>${escaparHTML(proyecto.nombre)}</h1>
      ${proyecto.descripcion ? `<div class="subtitulo">${escaparHTML(proyecto.descripcion)}</div>` : ''}</div>`,
    cuerpo: [
      htmlDatosProyecto(proyecto, datos, pasos, hoy),
      `<div class="rejilla">${htmlHojaDeRuta(pasos, hoy)}${htmlDiarioProyecto(entradas, hoy)}</div>`,
      `<div class="rejilla">${htmlFicherosProyecto(proyecto, pasos, entradas)}${htmlEnlacesProyecto(proyecto)}</div>`,
      htmlHueco('Publicar en GitHub', ETAPA_PUBLICAR_GITHUB, 'Preparar el paquete de este proyecto (README, .gitignore y comprobaciones).')
    ].join('')
  };
}

/* ----- Vista de proyecto: acciones de los pasos ----- */

// Recibe el botón «Subir» o «Bajar» y cuántas posiciones moverse (-1 o +1); mueve el paso.
async function moverPasoDesdeBoton(boton, desplazamiento) {
  if (boton.getAttribute('aria-disabled') === 'true') return;  // Ya está arriba (o abajo) del todo
  const pasoId = boton.dataset.paso;
  const paso = await store.get(COLECCION_PASOS, pasoId);
  const vigentes = pasosVigentes(pasosDelProyecto(await store.list(COLECCION_PASOS), paso.proyectoId));
  const posicion = vigentes.findIndex((vigente) => vigente.id === pasoId);
  claveFocoPendiente = boton.dataset.claveFoco;  // El foco se queda en el mismo botón del paso movido
  await reordenarPaso(pasoId, posicion + desplazamiento);
}

// Recibe la casilla de un paso en la vista del proyecto; lo marca o desmarca.
// Al marcarlo (M-06, paso d, como en el tablero): «Paso hecho» con «Deshacer» y la línea para el diario, con el foco
// en ella; si era el último, la pregunta de terminar va DESPUÉS del diario. Si había otra línea abierta, se contesta
// antes como «Ahora no». Al desmarcarlo con la casilla, solo vuelve a pendiente (sin aviso, como antes).
async function alMarcarPasoProyecto(casilla) {
  const pasoId = casilla.dataset.pasoMarcar;
  if (!casilla.checked) {
    const propuesta = estadoProyecto.propuestaDiario;
    if (propuesta && propuesta.pasoId === pasoId) estadoProyecto.propuestaDiario = null;
    await marcarPaso(pasoId, false);
    // Su clic ya no espera nada; como el paso vuelve a estar pendiente, su evento no se borra
    if (propuesta && propuesta.pasoId === pasoId) soltarClicPaso(propuesta.clic);
    return;
  }
  await contestarPropuestaDiario(null);
  const paso = await marcarPaso(pasoId, true);
  if (!paso) return;
  const clic = crearClicPaso(paso, {
    esperando: true,   // La línea del diario (y, después, quizá la pregunta de terminar)
    antesDeDeshacer: () => {
      if (estadoProyecto.propuestaDiario && estadoProyecto.propuestaDiario.pasoId === paso.id) estadoProyecto.propuestaDiario = null;
    },
    despuesDeDeshacer: () => {
      claveFocoPendiente = `marcar-${paso.id}`;   // El foco, a su casilla
      programarRepintado();
    }
  });
  estadoProyecto.propuestaDiario = { pasoId: paso.id, texto: proponerLineaDiario(paso), clic };
  avisarClicPaso(clic);
  claveFocoPendiente = 'linea-diario';
  programarRepintado();
}

// Recibe lo que se guarda en el diario (null = «Ahora no»); contesta la línea abierta (si la hay). Después, si era el
// último paso, «¿Lo das por terminado?». El foco: tras guardar, a «Nueva entrada» del diario; con «Ahora no», a «Nuevo
// paso» (como antes); tras los diálogos, se vuelve a llevar allí (el diálogo lo devolvería a un sitio repintado).
async function contestarPropuestaDiario(texto) {
  const propuesta = estadoProyecto.propuestaDiario;
  if (!propuesta) return;
  estadoProyecto.propuestaDiario = null;
  const { clic } = propuesta;
  const destino = texto !== null ? 'diario-texto' : 'nuevo-paso-texto';
  try {
    if (texto !== null) {
      await apuntarEntradaDelClic(clic, texto);
      avisarClicPaso(clic);
    }
    claveFocoPendiente = destino;
    await pintarPagina();
    if (await preguntarTerminarEnClic(clic)) {
      avisarClicPaso(clic);
      claveFocoPendiente = destino;
      await pintarPagina();
    }
  } finally {
    soltarClicPaso(clic);   // Ya no queda nada por contestar de este clic (M-08)
  }
}

// Recibe el formulario de la línea propuesta y la añade al diario del proyecto (vacía, el foco se queda en el campo).
async function guardarPropuestaDiario(formulario) {
  const texto = formulario.elements.texto.value;
  if (!texto.trim()) {
    formulario.elements.texto.focus();
    return;
  }
  await contestarPropuestaDiario(texto);
}

// Quita la propuesta de línea para el diario sin añadir nada.
function descartarPropuestaDiario() {
  return contestarPropuestaDiario(null);
}

// Recibe un formulario con un campo «texto» y otro de fecha opcional; devuelve { texto, fecha }.
function leerTextoYFecha(formulario) {
  const campos = formulario.elements;
  return { texto: campos.texto.value, fecha: campos.conFecha && campos.conFecha.checked ? campos.fecha.value : null };
}

// Recibe el formulario «Nuevo paso» y lo añade al final de la hoja de ruta.
async function enviarNuevoPaso(formulario) {
  const datos = leerTextoYFecha(formulario);
  const primerCampoErroneo = mostrarErroresFormulario(formulario, datos.texto.trim() ? [] : [{ campo: 'texto', mensaje: 'Escribe el paso.' }]);
  if (primerCampoErroneo) {
    primerCampoErroneo.focus();
    return;
  }
  claveFocoPendiente = 'nuevo-paso-texto';
  await anadirPaso(proyectoVisible(), datos);
}

// Recibe el botón «Editar» de un paso y abre su formulario.
function empezarEditarPaso(boton) {
  estadoProyecto.editandoPaso = boton.dataset.paso;
  claveFocoPendiente = `paso-${boton.dataset.paso}-texto`;
  programarRepintado();
}

// Cierra el formulario de edición del paso sin guardar.
function cancelarEditarPaso() {
  claveFocoPendiente = `editar-paso-${estadoProyecto.editandoPaso}`;
  estadoProyecto.editandoPaso = null;
  programarRepintado();
}

// Recibe el formulario de edición de un paso y guarda texto y fecha.
async function guardarEdicionPaso(formulario) {
  const datos = leerTextoYFecha(formulario);
  const primerCampoErroneo = mostrarErroresFormulario(formulario, datos.texto.trim() ? [] : [{ campo: 'texto', mensaje: 'El paso no puede quedar vacío.' }]);
  if (primerCampoErroneo) {
    primerCampoErroneo.focus();
    return;
  }
  claveFocoPendiente = `editar-paso-${formulario.dataset.paso}`;
  estadoProyecto.editandoPaso = null;
  await editarPaso(formulario.dataset.paso, datos);
}

// Recibe el botón «Descartar» de un paso y abre el campo del motivo.
function empezarDescartarPaso(boton) {
  estadoProyecto.descartandoPaso = boton.dataset.paso;
  claveFocoPendiente = `motivo-${boton.dataset.paso}`;
  programarRepintado();
}

// Cierra el campo del motivo sin descartar.
function cancelarDescartarPaso() {
  claveFocoPendiente = `descartar-paso-${estadoProyecto.descartandoPaso}`;
  estadoProyecto.descartandoPaso = null;
  programarRepintado();
}

// Recibe el formulario del motivo y descarta el paso.
async function confirmarDescartarPaso(formulario) {
  estadoProyecto.descartandoPaso = null;
  claveFocoPendiente = `restaurar-${formulario.dataset.paso}`;
  await descartarPaso(formulario.dataset.paso, formulario.elements.motivo.value);
}

// Recibe el botón «Restaurar» de un paso descartado y lo devuelve a la hoja de ruta.
async function restaurarPasoDesdeBoton(boton) {
  claveFocoPendiente = `marcar-${boton.dataset.paso}`;
  await restaurarPaso(boton.dataset.paso);
}

/* ----- Vista de proyecto: datos, diario, enlaces y ficheros ----- */

// Recibe el id de un proyecto y el del paso que se acaba de completar. Si era el último paso vigente,
// pregunta si se termina el proyecto (nunca cambia el estado solo): «Terminar proyecto» lo pasa a
// Terminado y ofrece el paquete final; «Todavía no» lo deja como está y no se vuelve a avisar hasta
// que se complete otro paso.
// Devuelve qué se contestó (RESPUESTA_TERMINADO o RESPUESTA_TODAVIA_NO), o null si no hacía falta preguntar.
async function ofrecerTerminarProyecto(proyectoId, pasoId) {
  if (!(await hayQuePreguntarTerminar(proyectoId, pasoId))) return null;
  const proyecto = await store.get(COLECCION_PROYECTOS, proyectoId);
  const respuesta = await preguntarOpciones({
    titulo: 'Todos los pasos hechos',
    texto: `Has completado todos los pasos de «${proyecto.nombre}». ¿Lo das por terminado? Si no, puedes seguir añadiendo pasos.`,
    opciones: [{ valor: 'terminar', texto: 'Terminar proyecto', primario: true }],
    textoCancelar: 'Todavía no'
  });
  if (respuesta !== 'terminar') {
    await apuntarTodaviaNoTerminar(proyectoId, pasoId);
    return RESPUESTA_TODAVIA_NO;
  }
  await ofrecerPaqueteFinal(await cambiarEstadoProyecto(proyectoId, ESTADO_TERMINADO));
  return RESPUESTA_TERMINADO;
}

// Recibe el desplegable de estado; cambia el estado y, si es Terminado, ofrece el paquete final.
async function alCambiarEstadoProyecto(desplegable) {
  const proyecto = await cambiarEstadoProyecto(proyectoVisible(), desplegable.value);
  if (proyecto && proyecto.estado === ESTADO_TERMINADO) await ofrecerPaqueteFinal(proyecto);
}

// Recibe un proyecto recién terminado y pregunta si se descarga su paquete final (ROADMAP.md y DIARIO.md).
async function ofrecerPaqueteFinal(proyecto) {
  const respuesta = await preguntarOpciones({
    titulo: 'Proyecto terminado',
    texto: `¿Descargo el paquete final de «${proyecto.nombre}»? Son la hoja de ruta real (hechos, añadidos y descartados, con fechas) y el diario completo.`,
    opciones: [{ valor: true, texto: `Descargar ${NOMBRE_ROADMAP} y ${NOMBRE_DIARIO}`, primario: true }],
    textoCancelar: 'Ahora no'
  });
  if (respuesta === true) await descargarPaqueteFinal(proyecto.id);
}

// Recibe el id de un proyecto y descarga sus dos ficheros .md.
async function descargarPaqueteFinal(proyectoId) {
  await exportarRoadmap(proyectoId);
  await exportarDiario(proyectoId);
}

// Recibe el desplegable del vínculo con Estudios y lo guarda (vacío = sin vincular).
async function alCambiarVinculoEstudios(desplegable) {
  await editarProyecto(proyectoVisible(), { tareaEstudiosId: desplegable.value });
}

// Abre el formulario de nombre y descripción.
function empezarEditarDatosProyecto() {
  estadoProyecto.editandoDatos = true;
  claveFocoPendiente = 'datos-nombre';
  programarRepintado();
}

// Cierra el formulario de nombre y descripción sin guardar.
function cancelarEditarDatosProyecto() {
  estadoProyecto.editandoDatos = false;
  claveFocoPendiente = 'editar-datos-proyecto';
  programarRepintado();
}

// Recibe el formulario de nombre y descripción y los guarda.
async function guardarDatosProyecto(formulario) {
  const nombre = formulario.elements.titulo.value;
  const primerCampoErroneo = mostrarErroresFormulario(formulario, nombre.trim() ? [] : [{ campo: 'titulo', mensaje: 'El proyecto necesita un nombre.' }]);
  if (primerCampoErroneo) {
    primerCampoErroneo.focus();
    return;
  }
  estadoProyecto.editandoDatos = false;
  claveFocoPendiente = 'editar-datos-proyecto';
  await editarProyecto(proyectoVisible(), { nombre: nombre.trim(), descripcion: formulario.elements.descripcion.value.trim() });
}

// Recibe el formulario del diario y añade la entrada.
async function enviarEntradaDiario(formulario) {
  const texto = formulario.elements.texto.value;
  const primerCampoErroneo = mostrarErroresFormulario(formulario, texto.trim() ? [] : [{ campo: 'texto', mensaje: 'Escribe algo en la entrada.' }]);
  if (primerCampoErroneo) {
    primerCampoErroneo.focus();
    return;
  }
  claveFocoPendiente = 'diario-texto';
  await anadirEntradaDiario(proyectoVisible(), texto, formulario.elements.fecha.value || obtenerHoy());
}

// Recibe el formulario de enlaces del proyecto; guarda los válidos (http/https) y avisa del primero que no lo sea.
async function guardarEnlacesProyecto(formulario) {
  const enlaces = {};
  for (const enlace of ENLACES_PROYECTO) {
    const campo = formulario.elements[enlace.id];
    const valor = campo.value.trim();
    const direccion = valor ? validarURL(valor) : '';
    campo.setAttribute('aria-invalid', String(direccion === null));
    if (direccion === null) {
      campo.focus();
      mostrarNotificacion('Revisa la dirección marcada: debe empezar por https:// o http://.');
      return;
    }
    if (direccion) enlaces[enlace.id] = direccion;
  }
  await editarProyecto(proyectoVisible(), { enlaces });
  mostrarNotificacion('Enlaces guardados.');
}

// Recibe el id de un proyecto y descarga su ROADMAP.md.
async function exportarRoadmap(proyectoId = proyectoVisible()) {
  const proyecto = await store.get(COLECCION_PROYECTOS, proyectoId);
  const pasos = pasosDelProyecto(await store.list(COLECCION_PASOS), proyectoId);
  await descargarFichero(NOMBRE_ROADMAP, generarRoadmap(proyecto, pasos), 'text/markdown');
}

// Recibe el id de un proyecto y descarga su DIARIO.md.
async function exportarDiario(proyectoId = proyectoVisible()) {
  const proyecto = await store.get(COLECCION_PROYECTOS, proyectoId);
  const entradas = entradasDelDiario(await store.list(COLECCION_DIARIO), proyectoId);
  await descargarFichero(NOMBRE_DIARIO, generarDiario(proyecto, entradas), 'text/markdown');
}

// Recibe el id del proyecto y el texto de un ROADMAP.md; enseña las tres listas
// (nuevos, cambios de estado, ya no están) y, si se acepta, aplica los cambios.
async function importarRoadmapDesdeTexto(proyectoId, texto) {
  const leidos = leerRoadmap(texto);
  if (leidos.length === 0) {
    mostrarNotificacion('No he encontrado pasos en el fichero (líneas «- [ ] …» o «- [x] …»).');
    return;
  }
  const vigentes = pasosVigentes(pasosDelProyecto(await store.list(COLECCION_PASOS), proyectoId));
  const comparacion = compararRoadmap(vigentes, leidos);
  const { nuevos, cambios, yaNoEstan } = comparacion;
  if (nuevos.length + cambios.length + yaNoEstan.length === 0) {
    mostrarNotificacion(`El ${NOMBRE_ROADMAP} ya coincide con la hoja de ruta.`);
    return;
  }
  const aplicar = await preguntarOpciones({
    titulo: `Importar ${NOMBRE_ROADMAP}`,
    texto: 'Esto es lo que cambiará. Los que ya no están se descartan (no se borran: se pueden restaurar).',
    secciones: [
      { titulo: 'Nuevos', elementos: nuevos.map((paso) => paso.texto + (paso.hecho ? ' (hecho)' : '')) },
      { titulo: 'Cambios de estado', elementos: cambios.map(({ paso, hecho }) => `${paso.texto}: pasa a ${hecho ? 'hecho' : 'pendiente'}`) },
      { titulo: 'Ya no están', elementos: yaNoEstan.map((paso) => paso.texto) }
    ],
    opciones: [{ valor: true, texto: 'Aplicar cambios', primario: true }]
  });
  if (aplicar !== true) return;
  await aplicarImportacionRoadmap(proyectoId, comparacion);
  mostrarNotificacion(`${NOMBRE_ROADMAP} importado.`);
}

// Recibe el id del proyecto y el texto de un DIARIO.md; añade solo las entradas nuevas (tras confirmar).
async function importarDiarioDesdeTexto(proyectoId, texto) {
  const existentes = entradasDelDiario(await store.list(COLECCION_DIARIO), proyectoId);
  const nuevas = entradasNuevasDelDiario(existentes, leerDiario(texto));
  if (nuevas.length === 0) {
    mostrarNotificacion(`El ${NOMBRE_DIARIO} no trae entradas nuevas.`);
    return;
  }
  const aplicar = await preguntarOpciones({
    titulo: `Importar ${NOMBRE_DIARIO}`,
    texto: 'Solo se añaden las entradas que aún no están.',
    secciones: [{ titulo: 'Entradas nuevas', elementos: nuevas.map((entrada) => `${entrada.fecha} · ${entrada.texto}`) }],
    opciones: [{ valor: true, texto: 'Añadir entradas', primario: true }]
  });
  if (aplicar !== true) return;
  for (const entrada of nuevas) await anadirEntradaDiario(proyectoId, entrada.texto, entrada.fecha);
  mostrarNotificacion(`${nuevas.length === 1 ? 'Añadida 1 entrada' : `Añadidas ${nuevas.length} entradas`} al diario.`);
}

// Pide un .md y lo importa como ROADMAP.md o DIARIO.md, según «tipo».
async function importarMarkdownDesdeBoton(tipo) {
  const fichero = await pedirFicheroTexto('.md,text/markdown,text/plain');
  if (!fichero) return;
  if (tipo === NOMBRE_DIARIO) await importarDiarioDesdeTexto(proyectoVisible(), fichero.texto);
  else await importarRoadmapDesdeTexto(proyectoVisible(), fichero.texto);
}

/* ----- Vista de proyecto: arrastrar (reordenar pasos y soltar ficheros .md) ----- */

// Al empezar a arrastrar un paso, se guarda su id en el arrastre.
document.addEventListener('dragstart', (evento) => {
  const fila = evento.target.closest && evento.target.closest('[data-paso-arrastrable]');
  if (!fila) return;
  evento.dataTransfer.setData(TIPO_DATO_ARRASTRE, fila.dataset.pasoArrastrable);
  evento.dataTransfer.effectAllowed = 'move';
});

// Para poder soltar, el navegador exige cancelar «dragover» donde se acepta
document.addEventListener('dragover', (evento) => {
  if (evento.target.closest && evento.target.closest('[data-paso-arrastrable], [data-zona-soltar]')) evento.preventDefault();
});

// Al soltar: un fichero en la zona → importarlo; un paso sobre otro → ponerlo en su sitio.
document.addEventListener('drop', async (evento) => {
  const zona = evento.target.closest && evento.target.closest('[data-zona-soltar]');
  if (zona && evento.dataTransfer.files.length > 0) {
    evento.preventDefault();
    const fichero = evento.dataTransfer.files[0];
    const texto = await fichero.text();
    // Se decide por el nombre: si dice «diario» es el diario; si no, la hoja de ruta
    if (/diario/i.test(fichero.name)) await importarDiarioDesdeTexto(proyectoVisible(), texto);
    else await importarRoadmapDesdeTexto(proyectoVisible(), texto);
    return;
  }
  const destino = evento.target.closest && evento.target.closest('[data-paso-arrastrable]');
  const pasoId = evento.dataTransfer.getData(TIPO_DATO_ARRASTRE);
  if (!destino || !pasoId || destino.dataset.pasoArrastrable === pasoId) return;
  evento.preventDefault();
  const filas = buscarTodos('[data-paso-arrastrable]');
  await reordenarPaso(pasoId, filas.indexOf(destino));
});

/* ----- Pasos con fecha en Hoy y en el cajón (su casilla lleva data-paso-id) ----- */

// Recibe la casilla de un paso de proyecto (en Hoy o en el cajón): lo marca hecho y ofrece «Deshacer».
function alMarcarCasillaPaso(casilla) {
  return marcarPasoConAviso(casilla.dataset.pasoId);
}

// Recibe el id de un paso: lo marca hecho, pregunta si se termina el proyecto si era el último y ofrece «Deshacer»
// (el común: también devuelve el proyecto a En curso). La usan Hoy y el cajón, sin diario.
async function marcarPasoConAviso(pasoId) {
  const paso = await marcarPaso(pasoId, true);
  if (!paso) return;
  const clic = crearClicPaso(paso);
  await preguntarTerminarEnClic(clic);
  avisarClicPaso(clic);
}

/* ----- Un clic que marca un paso y su «Deshacer» (M-06, paso d) -----
   Lo que sale de marcar un paso (en el tablero, la página del proyecto, Hoy o el cajón) se apunta en un «clic», solo
   en memoria, mientras dura su aviso. «Deshacer» devuelve todo lo de ese clic, y solo eso:
   - el paso vuelve a pendiente;
   - la entrada del diario que se guardó se borra, buscándola por su id; si se ha cambiado en otro dispositivo (el
     texto o la fecha ya no son los que se guardaron), no se borra y el aviso lo dice;
   - si el proyecto se dio por terminado, vuelve a En curso (si sigue terminado: si en otro dispositivo se le cambió
     el estado, no se toca);
   - si se contestó «Todavía no», se quita esa marca (si no, al volver a marcar ese paso ya no preguntaría).
   No se deshace: el paquete final si se descargó, ni «Actualizado hoy» (la actividad del proyecto).
   M-08: cuando ya no se puede deshacer, se borra el evento del paso en el calendario «Panel de tareas». Eso es cuando
   se cumplen las dos cosas: su aviso se ha ido sin pulsar «Deshacer» (se acaba su tiempo, se pulsa la × o lo sustituye
   otro aviso) y ya no queda nada por contestar de ese clic (la línea del diario y la pregunta de terminar). Si se
   contestan después de irse el aviso, se borra al contestar. Con «Deshacer» no se borra nada. */

const RESPUESTA_TERMINADO = 'terminado';
const RESPUESTA_TODAVIA_NO = 'todavia-no';
const TEXTO_ENTRADA_BORRADA = 'Se ha borrado la entrada del diario.';
const TEXTO_ENTRADA_CAMBIADA = 'La entrada del diario se ha cambiado en otro dispositivo: no la he borrado.';

// Recibe el paso recién marcado y, opcionales, qué hacer antes y después de deshacerlo (cerrar una línea del diario
// abierta, llevar el foco a su casilla) y si queda algo por contestar (esperando: true en el tablero y en la página
// del proyecto, que abren la línea del diario); devuelve el clic. alCerrarAviso es siempre la misma función para el
// mismo clic: así, cuando su aviso vuelve a salir, el núcleo sabe que es el mismo (ver mostrarNotificacion).
function crearClicPaso(paso, { antesDeDeshacer = () => {}, despuesDeDeshacer = () => {}, esperando = false } = {}) {
  const clic = { pasoId: paso.id, proyectoId: paso.proyectoId, texto: paso.texto, entrada: null, terminado: false, todaviaNo: false,
    antesDeDeshacer, despuesDeDeshacer, esperando, avisoCerrado: false, deshecho: false, eventoPedido: false };
  clic.alCerrarAviso = () => {
    clic.avisoCerrado = true;
    borrarEventoSiYaNoSeDeshace(clic);
  };
  return clic;
}

// Recibe un clic cuya línea del diario y pregunta de terminar ya se han contestado (o cerrado); deja de esperar y, si
// su aviso ya se fue, borra el evento del paso.
function soltarClicPaso(clic) {
  if (!clic) return;
  clic.esperando = false;
  borrarEventoSiYaNoSeDeshace(clic);
}

// Recibe un clic; si ya no se puede deshacer (su aviso se fue y no queda nada por contestar), borra el evento de su
// paso del calendario, una sola vez. No espera a que termine ni avisa si falla (ver borrarPasoDelCalendario).
function borrarEventoSiYaNoSeDeshace(clic) {
  if (!clic.avisoCerrado || clic.esperando || clic.deshecho || clic.eventoPedido) return;
  clic.eventoPedido = true;
  borrarPasoDelCalendario(clic.pasoId, { terminadoEnElClic: clic.terminado });
}

// Recibe un clic; devuelve el texto de su aviso, con lo que ha pasado hasta ahora.
function textoAvisoClicPaso(clic) {
  const base = clic.entrada ? `Paso hecho y apuntado en el diario: «${clic.texto}».` : `Paso hecho: «${clic.texto}».`;
  return clic.terminado ? `${base} Proyecto terminado.` : base;
}

// Recibe un clic; enseña (o vuelve a enseñar, con la cuenta atrás desde el principio) su aviso con «Deshacer».
function avisarClicPaso(clic) {
  clic.avisoCerrado = false;
  mostrarNotificacion(textoAvisoClicPaso(clic), { texto: 'Deshacer', alPulsar: () => deshacerClicPaso(clic) }, { alCerrar: clic.alCerrarAviso });
}

// Recibe un clic y lo que se escribió; apunta la entrada en el diario y la guarda en el clic (id, texto y fecha, para
// reconocerla al deshacer).
async function apuntarEntradaDelClic(clic, texto) {
  const entrada = await anadirEntradaDiario(clic.proyectoId, texto, obtenerHoy());
  clic.entrada = { id: entrada.id, texto: entrada.texto, fecha: entrada.fecha };
}

// Recibe un clic; si su paso era el último, pregunta si se termina el proyecto y lo apunta en el clic. Devuelve true si
// se preguntó.
async function preguntarTerminarEnClic(clic) {
  const respuesta = await ofrecerTerminarProyecto(clic.proyectoId, clic.pasoId);
  if (respuesta === RESPUESTA_TERMINADO) clic.terminado = true;
  if (respuesta === RESPUESTA_TODAVIA_NO) clic.todaviaNo = true;
  return respuesta !== null;
}

// Recibe un clic y deshace todo lo que salió de él (ver arriba). Avisa de lo hecho.
async function deshacerClicPaso(clic) {
  clic.deshecho = true;
  clic.antesDeDeshacer();
  const partes = [`«${clic.texto}» vuelve a estar pendiente.`];
  await marcarPaso(clic.pasoId, false);
  if (clic.entrada) {
    const actual = await store.get(COLECCION_DIARIO, clic.entrada.id);
    if (actual && (actual.texto !== clic.entrada.texto || actual.fecha !== clic.entrada.fecha)) {
      partes.push(TEXTO_ENTRADA_CAMBIADA);
    } else if (actual) {
      await store.remove(COLECCION_DIARIO, clic.entrada.id);
      partes.push(TEXTO_ENTRADA_BORRADA);
    }
  }
  const proyecto = await store.get(COLECCION_PROYECTOS, clic.proyectoId);
  if (proyecto && clic.terminado && proyecto.estado === ESTADO_TERMINADO) {
    await cambiarEstadoProyecto(clic.proyectoId, ESTADO_EN_CURSO);
    partes.push(`«${proyecto.nombre}» vuelve a estar en curso.`);
  }
  if (proyecto && clic.todaviaNo && proyecto.todaviaNoTerminarConPaso === clic.pasoId) {
    await store.update(COLECCION_PROYECTOS, clic.proyectoId, { todaviaNoTerminarConPaso: null });
  }
  await clic.despuesDeDeshacer();
  mostrarNotificacion(partes.join(' '));
}

registrarAcciones({
  'subir-paso': (boton) => moverPasoDesdeBoton(boton, -1),
  'bajar-paso': (boton) => moverPasoDesdeBoton(boton, 1),
  'editar-paso': empezarEditarPaso,
  'cancelar-editar-paso': () => cancelarEditarPaso(),
  'descartar-paso': empezarDescartarPaso,
  'cancelar-descartar-paso': () => cancelarDescartarPaso(),
  'restaurar-paso': restaurarPasoDesdeBoton,
  'descartar-propuesta-diario': () => descartarPropuestaDiario(),
  'editar-datos-proyecto': () => empezarEditarDatosProyecto(),
  'cancelar-editar-datos-proyecto': () => cancelarEditarDatosProyecto(),
  'exportar-roadmap': () => exportarRoadmap(),
  'exportar-diario': () => exportarDiario(),
  'importar-roadmap': () => importarMarkdownDesdeBoton(NOMBRE_ROADMAP),
  'importar-diario': () => importarMarkdownDesdeBoton(NOMBRE_DIARIO)
});
registrarFormularios({
  'form-nuevo-paso': enviarNuevoPaso,
  'editar-paso': guardarEdicionPaso,
  'descartar-paso': confirmarDescartarPaso,
  'propuesta-diario': guardarPropuestaDiario,
  'form-datos-proyecto': guardarDatosProyecto,
  'form-diario': enviarEntradaDiario,
  'form-enlaces-proyecto': guardarEnlacesProyecto
});
registrarCambio('input[data-paso-marcar]', alMarcarPasoProyecto);
// Lo escrito en la línea del diario se apunta con cada letra (un repintado no lo borra) y el campo crece con el texto
registrarEntrada(`#${CLAVE_CAMPO_LINEA_DIARIO}`, (campo) => {
  if (estadoProyecto.propuestaDiario) estadoProyecto.propuestaDiario.texto = campo.value;
  ajustarAlturaLineaDiario(campo);
});
// Casilla de un paso de proyecto con fecha (en el cajón o en Hoy)
registrarCambio('input[data-paso-id]', (casilla) => {
  if (casilla.checked) alMarcarCasillaPaso(casilla);
});
registrarCambio('select[data-estado-proyecto]', alCambiarEstadoProyecto);
registrarCambio('select[data-vinculo-estudios]', alCambiarVinculoEstudios);
