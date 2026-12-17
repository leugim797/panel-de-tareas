/* ----- Página Proyectos: tablero ----- */

// Lo que el usuario está haciendo en el tablero (no se guarda)
const estadoTablero = {
  creando: false              // true mientras se ve el formulario «Nuevo proyecto»
};
// Etapa del plan en la que llega «Publicar en GitHub» (la 10, cierre, desde el nuevo orden del 7 nov)
const ETAPA_PUBLICAR_GITHUB = 10;
// Pasos desde el tablero (M-06): cuántos pendientes se ven como mucho y en qué columnas sale la flecha
const PASOS_EN_TABLERO = 5;
const ESTADOS_CON_PASOS_EN_TABLERO = [ESTADO_EN_CURSO, ESTADO_EN_PAUSA];
// Ids de los proyectos con «Pasos pendientes» abierto: solo en memoria (un repintado no lo cierra; al recargar, plegado)
const pasosTableroAbiertos = new Set();
// La línea del diario abierta bajo un paso recién marcado en el tablero (M-06, paso c): solo una a la vez y solo en
// memoria. Guarda lo escrito para que un repintado (un cambio que llega del otro dispositivo) no lo borre.
// pasoId null = no hay ninguna abierta; posicion = el sitio del paso en la lista (para el foco al contestar).
const diarioTablero = { pasoId: null, proyectoId: null, texto: '', posicion: 0, clic: null };
const CLAVE_CAMPO_DIARIO_TABLERO = 'diario-tablero-texto';

// Recibe la tarea de Estudios vinculada (o nada) y hoy; devuelve { texto, atencion } para el vínculo
// («Estudios: Trabajo Evaluable (Revista) · Vie 6 nov · en 5 días»). Sin tarea, null.
function describirVinculoEstudios(tarea, hoy) {
  if (!tarea) return null;
  if (tarea.hecha) return { texto: `Estudios: ${tarea.titulo} · hecha`, atencion: false };
  if (!tarea.fecha) return { texto: `Estudios: ${tarea.titulo} · sin fecha`, atencion: false };
  const dias = contarDiasEntre(hoy, tarea.fecha);
  return {
    texto: `Estudios: ${tarea.titulo} · ${formatearFechaCorta(tarea.fecha)} · ${describirCuentaAtras(dias)}`,
    atencion: dias < 0   // Vencida: rojo (con icono)
  };
}

// Recibe el avance { hechos, total, porcentaje } y el nombre del proyecto; devuelve la barra verde con su texto.
function htmlBarraAvance(avance, nombre) {
  const palabraPasos = avance.total === 1 ? 'paso' : 'pasos';
  const texto = avance.total === 0 ? 'Sin pasos todavía' : `${avance.hechos} de ${avance.total} ${palabraPasos} · ${avance.porcentaje} %`;
  return `
    <div class="avance-proyecto">
      <div class="barra-avance" role="progressbar" aria-label="Avance de ${escaparHTML(nombre)}"
        aria-valuemin="0" aria-valuemax="${PORCENTAJE_COMPLETO}" aria-valuenow="${avance.porcentaje}">
        <span style="width: ${avance.porcentaje}%"></span>
      </div>
      <span class="avance-texto">${escaparHTML(texto)}</span>
    </div>`;
}

// Recibe el vínculo con Estudios ({ texto, atencion } o null); devuelve su línea (azul, o roja con icono si vence).
function htmlVinculoEstudios(vinculo) {
  if (!vinculo) return '';
  return vinculo.atencion
    ? `<p class="fecha-vencida">${ICONO_AVISO}${escaparHTML(vinculo.texto)}</p>`
    : `<p class="fecha-tarea">${escaparHTML(vinculo.texto)}</p>`;
}

/* ----- Pasos pendientes en el tablero (M-06) ----- */

// Recibe el id de un proyecto y una posición de su lista; devuelve la clave de foco de la casilla que está ahí. Va por
// posición y no por paso: al marcar uno, la clave pasa a la casilla que ocupa su sitio (también si el cambio llega
// de otro dispositivo).
function claveCasillaTablero(proyectoId, posicion) {
  return `paso-tablero-${proyectoId}-${posicion}`;
}

/* ----- La línea del diario tras marcar un paso (tablero y página del proyecto, M-06) -----
   Las dos usan el mismo campo: un <textarea> que baja de línea y crece con el texto, de 44 px hasta
   ALTO_MAXIMO_LINEA_DIARIO_PX (después se desplaza por dentro). Intro guarda y Mayús+Intro hace un salto de línea
   (data-enter-envia); Escape es «Ahora no» (data-accion-escape). El botón de guardar va en azul, como los demás que no
   avisan de nada: el naranja es «atención». */

const ALTO_MAXIMO_LINEA_DIARIO_PX = 160;   // Unas 6 líneas

// Recibe { id, etiqueta, texto, accionEscape }; devuelve el campo de la línea del diario con su etiqueta.
function htmlCampoLineaDiario({ id, etiqueta, texto, accionEscape }) {
  return `
            <div class="campo">
              <label for="${id}">${escaparHTML(etiqueta)}</label>
              <textarea id="${id}" name="texto" rows="1" class="campo-linea-diario" data-clave-foco="${id}"
                data-enter-envia data-accion-escape="${accionEscape}">${escaparHTML(texto)}</textarea>
            </div>`;
}

// Recibe el campo de una línea del diario; le da la altura de su texto (como mucho ALTO_MAXIMO_LINEA_DIARIO_PX). Se
// llama con cada letra y después de pintar (enganche alPintar).
function ajustarAlturaLineaDiario(campo) {
  if (!campo) return;
  campo.style.height = 'auto';   // Primero sin altura, para que scrollHeight mida solo el texto
  campo.style.height = `${Math.min(campo.scrollHeight + campo.offsetHeight - campo.clientHeight, ALTO_MAXIMO_LINEA_DIARIO_PX)}px`;
}

// Devuelve la línea del diario que va debajo del paso recién marcado en el tablero: el campo (con lo propuesto o lo
// ya escrito), «Guardar» y «Ahora no» (los tres de 44 px).
function htmlLineaDiarioTablero() {
  return `
          <form class="formulario-en-linea linea-diario diario-tablero" data-formulario="diario-tablero" novalidate>${htmlCampoLineaDiario({
            id: CLAVE_CAMPO_DIARIO_TABLERO, etiqueta: 'Entrada del diario', texto: diarioTablero.texto, accionEscape: 'ahora-no-diario-tablero' })}
            <button type="submit" class="boton boton-info">Guardar</button>
            <button type="button" class="boton" data-accion="ahora-no-diario-tablero">Ahora no</button>
          </form>`;
}

// Recibe un paso, su posición en la lista y hoy; devuelve su fila: la casilla (44 px) con el texto y, si tiene, la
// fecha. El paso recién marcado sigue en su sitio, marcado, con la línea del diario debajo, hasta que se contesta.
function htmlPasoTablero(paso, posicion, hoy) {
  const conDiario = paso.id === diarioTablero.pasoId;
  return `
        <li class="paso-tablero">
          <label class="casilla">
            <input type="checkbox" data-paso-tablero="${escaparHTML(paso.id)}" data-posicion="${posicion}"
              data-clave-foco="${escaparHTML(claveCasillaTablero(paso.proyectoId, posicion))}" aria-label="Hecho: «${escaparHTML(paso.texto)}»"${
              conDiario ? ' checked disabled' : ''}>
            <span>
              <span class="fila-tarea-titulo">${escaparHTML(paso.texto)}</span>
              ${paso.fecha && !conDiario ? `<span class="fila-tarea-detalles">${htmlFechaPasoPendiente(paso, hoy)}</span>` : ''}
            </span>
          </label>${conDiario ? htmlLineaDiarioTablero() : ''}
        </li>`;
}

// Recibe un proyecto, sus pasos y hoy; devuelve «Pasos pendientes (N)», plegado salvo que se dejara abierto, con los
// PASOS_EN_TABLERO primeros pendientes (en el orden de la hoja de ruta) y, si hay más, el enlace al proyecto. Sin
// pendientes, o en Terminados, no sale (''). Las casillas van en una lista (data-lista): al marcar una, el foco pasa a
// la que ocupa su sitio, también si el cambio llega de otro dispositivo.
function htmlPasosTablero(proyecto, pasos, hoy) {
  const vigentes = pasosVigentes(pasos);
  const pendientes = vigentes.filter((paso) => !paso.hecho);
  // En la lista, los pendientes y, en su sitio, el recién marcado que espera la línea del diario
  const enLista = vigentes.filter((paso) => !paso.hecho || paso.id === diarioTablero.pasoId);
  if (!enLista.length || !ESTADOS_CON_PASOS_EN_TABLERO.includes(proyecto.estado)) return '';
  const id = escaparHTML(proyecto.id);
  const masPasos = pendientes.length > PASOS_EN_TABLERO ? `
        <a class="ver-pasos-tablero" href="#proyectos/${encodeURIComponent(proyecto.id)}">Ver los ${pendientes.length} pendientes en el proyecto</a>` : '';
  return `
      <details class="pasos-tablero" data-pasos-tablero="${id}"${pasosTableroAbiertos.has(proyecto.id) ? ' open' : ''}>
        <summary class="resumen-plegable" data-accion="alternar-pasos-tablero" data-clave-foco="pasos-tablero-${id}">${ICONO_PLEGAR}<span>Pasos pendientes (${pendientes.length})</span></summary>
        <ol class="lista-pasos-tablero" data-lista="pasos-tablero-${id}">${enLista.slice(0, PASOS_EN_TABLERO).map((paso, posicion) => htmlPasoTablero(paso, posicion, hoy)).join('')}
        </ol>${masPasos}
      </details>`;
}

// Recibe la casilla de un paso del tablero: lo marca hecho, enseña «Paso hecho» con «Deshacer» y abre debajo la línea
// del diario, con el foco en su campo. No bloquea: si se marca otro paso, la línea anterior se contesta como «Ahora no».
async function alMarcarPasoTablero(casilla) {
  if (!casilla.checked) return;
  await contestarDiarioTablero(null);
  const paso = await marcarPaso(casilla.dataset.pasoTablero, true);
  if (!paso) return;
  // Su sitio en la lista sale de los datos, no de la casilla: si se acaba de contestar otra línea, la página se ha
  // repintado y esa casilla ya no está
  const posicion = pasosVigentes(pasosDelProyecto(await store.list(COLECCION_PASOS), paso.proyectoId))
    .filter((otro) => !otro.hecho || otro.id === paso.id).findIndex((otro) => otro.id === paso.id);
  const clic = crearClicPaso(paso, {
    esperando: true,   // La línea del diario (y, después, quizá la pregunta de terminar)
    antesDeDeshacer: () => { if (diarioTablero.pasoId === paso.id) diarioTablero.pasoId = null; },
    despuesDeDeshacer: () => llevarFocoAlPasoDelTablero(paso)
  });
  Object.assign(diarioTablero, { pasoId: paso.id, proyectoId: paso.proyectoId, texto: proponerLineaDiario(paso), posicion, clic });
  avisarClicPaso(clic);
  claveFocoPendiente = CLAVE_CAMPO_DIARIO_TABLERO;
  programarRepintado();
}

// Recibe un paso que acaba de volver a pendiente («Deshacer»); abre «Pasos pendientes» de su proyecto y lleva el foco a
// su casilla (si queda entre las que se ven; si no, al «Pasos pendientes»).
async function llevarFocoAlPasoDelTablero(paso) {
  pasosTableroAbiertos.add(paso.proyectoId);
  const pendientes = pasosVigentes(pasosDelProyecto(await store.list(COLECCION_PASOS), paso.proyectoId)).filter((otro) => !otro.hecho);
  const posicion = pendientes.findIndex((otro) => otro.id === paso.id);
  claveFocoPendiente = posicion >= 0 && posicion < PASOS_EN_TABLERO
    ? claveCasillaTablero(paso.proyectoId, posicion) : `pasos-tablero-${paso.proyectoId}`;
  programarRepintado();
}

// Recibe lo que se guarda en el diario (null = «Ahora no»); contesta la línea abierta (si la hay). El paso sale de la
// lista y el foco va a la casilla que ocupa su sitio (o a la anterior si era la última; sin ninguna, al nombre del
// proyecto). Después, si era el último paso, «¿Lo das por terminado?» (el diario va primero).
async function contestarDiarioTablero(texto) {
  const linea = { ...diarioTablero };   // Copia: lo de después no depende de que llegue otra línea
  if (!linea.pasoId) return;
  diarioTablero.pasoId = null;
  try {
    await contestarLineaDelTablero(linea, texto);
  } finally {
    soltarClicPaso(linea.clic);   // Ya no queda nada por contestar de este clic (M-08)
  }
}

// Recibe la línea del diario que se acaba de cerrar ({ pasoId, proyectoId, posicion, clic }) y lo que se guarda (null
// = «Ahora no»); hace lo de contestarDiarioTablero.
async function contestarLineaDelTablero({ pasoId, proyectoId, posicion, clic }, texto) {
  const paso = await store.get(COLECCION_PASOS, pasoId);
  if (texto !== null && paso) {
    await apuntarEntradaDelClic(clic, texto);
    avisarClicPaso(clic);   // El mismo aviso, con la cuenta atrás desde el principio: «Deshacer» borra también la entrada
  }
  const quedan = pasosVigentes(pasosDelProyecto(await store.list(COLECCION_PASOS), proyectoId)).filter((otro) => !otro.hecho);
  const enLista = Math.min(quedan.length, PASOS_EN_TABLERO);
  claveFocoPendiente = enLista ? claveCasillaTablero(proyectoId, Math.min(posicion, enLista - 1)) : `proyecto-${proyectoId}`;
  await pintarPagina();
  if (enLista || !paso || !paso.hecho) return;
  // Era el último: «¿Lo das por terminado?» (y el paquete final). Mientras el diálogo está abierto, la página se repinta
  // (el estado cambia) y el diálogo devolvería el foco al enlace viejo, que ya no está: se lleva otra vez al nombre del
  // proyecto, en la columna en la que haya quedado
  if (await preguntarTerminarEnClic(clic)) avisarClicPaso(clic);
  claveFocoPendiente = `proyecto-${proyectoId}`;
  await pintarPagina();
}

// Recibe el formulario de la línea del diario; guarda lo escrito (si está vacío, el foco se queda en el campo).
async function guardarDiarioTablero(formulario) {
  const texto = formulario.elements.texto.value;
  if (!texto.trim()) {
    formulario.elements.texto.focus();
    return;
  }
  await contestarDiarioTablero(texto);
}

// Recibe el <summary> de «Pasos pendientes»; apunta si queda abierto.
function alternarPasosTablero(resumen) {
  apuntarSiQuedaAbierto(resumen, pasosTableroAbiertos, resumen.parentElement.dataset.pasosTablero);
}

// Recibe un proyecto, todos los datos y hoy; devuelve su tarjeta del tablero.
function htmlTarjetaProyecto(proyecto, datos, hoy) {
  const pasos = pasosDelProyecto(datos.pasos, proyecto.id);
  const avance = calcularAvance(pasos);
  const siguiente = siguientePaso(pasos);
  const textoSiguiente = avance.total === 0 ? 'Añade su primer paso'
    : siguiente ? `Siguiente: ${siguiente.texto}` : 'Todos los pasos hechos';
  const tareaEstudios = datos.tasks.find((tarea) => tarea.id === proyecto.tareaEstudiosId);
  return `
    <article class="tarjeta-proyecto">
      <h3><a href="#proyectos/${encodeURIComponent(proyecto.id)}" data-clave-foco="proyecto-${escaparHTML(proyecto.id)}">${escaparHTML(proyecto.nombre)}</a></h3>
      <p class="apagado">${escaparHTML(textoSiguiente)}</p>
      ${htmlBarraAvance(avance, proyecto.nombre)}
      <p class="apagado">Actualizado ${escaparHTML(describirHaceCuanto(diasSinActividad(proyecto, hoy)))}</p>
      ${htmlEtiquetaInactivo(proyecto, hoy)}
      ${htmlVinculoEstudios(describirVinculoEstudios(tareaEstudios, hoy))}
      ${htmlPasosTablero(proyecto, pasos, hoy)}
    </article>`;
}

// Textos de cada columna del tablero cuando está vacía
const TABLERO_VACIO = {
  [ESTADO_EN_CURSO]: 'Ningún proyecto en curso. Crea uno con «Nuevo proyecto».',
  [ESTADO_EN_PAUSA]: 'Ningún proyecto en pausa. Lo pausas tú, o tras el aviso de inactividad.',
  [ESTADO_TERMINADO]: 'Aún no has terminado ningún proyecto.'
};

// Recibe los datos y hoy; devuelve el tablero con sus tres columnas (En curso, En pausa, Terminados).
function htmlTablero(datos, hoy) {
  const columnas = ESTADOS_PROYECTO.map((estado) => {
    const proyectos = ordenarPorNombre(datos.proyectos.filter((proyecto) => proyecto.estado === estado.id));
    return `
      <section class="tarjeta columna-tablero" aria-labelledby="columna-${estado.id}">
        <div class="tarjeta-cabecera">
          <h2 id="columna-${estado.id}">${estado.columna}</h2>
          <span class="apagado">${proyectos.length}</span>
        </div>
        ${proyectos.length
          ? proyectos.map((proyecto) => htmlTarjetaProyecto(proyecto, datos, hoy)).join('')
          : `<p class="apagado">${TABLERO_VACIO[estado.id]}</p>`}
      </section>`;
  }).join('');
  return `<div class="rejilla tablero">${columnas}</div>`;
}

// Devuelve el formulario «Nuevo proyecto».
function htmlFormularioNuevoProyecto() {
  return `
    <section class="tarjeta" aria-labelledby="titulo-nuevo-proyecto">
      <h2 id="titulo-nuevo-proyecto">Nuevo proyecto</h2>
      <form class="formulario" id="form-nuevo-proyecto" novalidate>
        <div class="campo">
          <label for="proyecto-nombre">Nombre</label>
          <input type="text" id="proyecto-nombre" name="titulo" autocomplete="off" data-clave-foco="proyecto-nombre" aria-describedby="proyecto-error-nombre">
          <p class="error-campo" id="proyecto-error-nombre" data-error="titulo" hidden></p>
        </div>
        <div class="campo">
          <label for="proyecto-descripcion">Descripción (opcional)</label>
          <input type="text" id="proyecto-descripcion" name="descripcion" autocomplete="off">
        </div>
        <div class="botones">
          <button type="submit" class="boton boton-primario">Crear proyecto</button>
          <button type="button" class="boton" data-accion="cancelar-nuevo-proyecto">Cancelar</button>
        </div>
      </form>
    </section>`;
}

// Partes de Proyectos (ver 36-subpestanas.js): el tablero y el seguimiento. La vista de un proyecto (#proyectos/<id>) no es una parte.
const SUBPESTANAS_PROYECTOS = [
  // Avisos del Tablero: proyectos en curso parados (los mismos del aviso de inactividad)
  { id: 'tablero', titulo: 'Tablero', avisos: (datos, hoy) => listarProyectosInactivos(datos.proyectos, hoy).length },
  { id: 'seguimiento', titulo: 'Seguimiento' }
];

// Recibe los datos, el id de un proyecto (si la dirección lo lleva) y la subpestaña abierta; devuelve la página Proyectos
// o la vista del proyecto (sin barra de partes).
async function vistaProyectos(datos, id, subpestana) {
  if (!subpestana) return vistaProyecto(datos, id);   // Sin parte abierta, la ruta es #proyectos/<id>
  const hoy = obtenerHoy();
  const enCurso = datos.proyectos.filter((proyecto) => proyecto.estado === ESTADO_EN_CURSO).length;
  // Reparto de DECISIONES.md; el aviso de inactividad va siempre arriba
  const bloquesPorSubpestana = {
    tablero: () => (estadoTablero.creando ? htmlFormularioNuevoProyecto() : '') + htmlTablero(datos, hoy),
    seguimiento: () => `<div class="rejilla">${htmlBloqueMetas(datos)}${htmlBloquePasosPorSemana(datos, hoy)}${htmlBloqueRevision(datos, hoy)}</div>`
      + htmlHueco('Publicar en GitHub', ETAPA_PUBLICAR_GITHUB, 'Elegir un proyecto y preparar su paquete.')
  };
  return {
    cabecera: `<h1>Proyectos</h1><div class="subtitulo">${enCurso === 1 ? 'Uno en curso' : `${enCurso} en curso`}</div>`,
    acciones: '<button type="button" class="boton boton-primario" data-accion="nuevo-proyecto" data-clave-foco="nuevo-proyecto">Nuevo proyecto</button>',
    cuerpo: htmlAvisosInactividad(datos, hoy) + bloquesPorSubpestana[subpestana]()
  };
}

/* ----- Página Proyectos: acciones del tablero ----- */

// Enseña el formulario «Nuevo proyecto» con el foco en el nombre.
// El formulario está en el Tablero: desde Seguimiento se cambia de parte (al repintar, el foco va al nombre).
function empezarNuevoProyecto() {
  estadoTablero.creando = true;
  const ruta = leerRuta();
  if (ruta.pagina === 'proyectos' && subpestanaActivaDeLaPagina('proyectos', ruta.id) === 'tablero') {
    claveFocoPendiente = 'proyecto-nombre';
    programarRepintado();
  } else {
    irASubpestana('proyectos', 'tablero', 'proyecto-nombre');
  }
}

// Cierra el formulario «Nuevo proyecto» sin crear nada.
function cancelarNuevoProyecto() {
  estadoTablero.creando = false;
  claveFocoPendiente = 'nuevo-proyecto';
  programarRepintado();
}

// Recibe el formulario «Nuevo proyecto»: crea el proyecto y abre su vista.
async function enviarNuevoProyecto(formulario) {
  const nombre = formulario.elements.titulo.value;
  const errores = nombre.trim() ? [] : [{ campo: 'titulo', mensaje: 'Escribe el nombre del proyecto.' }];
  const primerCampoErroneo = mostrarErroresFormulario(formulario, errores);
  if (primerCampoErroneo) {
    primerCampoErroneo.focus();
    return;
  }
  const proyecto = await crearProyecto({ nombre, descripcion: formulario.elements.descripcion.value });
  estadoTablero.creando = false;
  location.hash = `#proyectos/${encodeURIComponent(proyecto.id)}`;
  mostrarNotificacion(`Proyecto creado: «${proyecto.nombre}». Añade sus pasos.`);
}

registrarSeccion({
  id: 'proyectos', titulo: 'Proyectos', orden: 3, vista: vistaProyectos, subpestanas: SUBPESTANAS_PROYECTOS, detalle: true,
  paraHoy: {
    resumen: htmlResumenProyectos,
    avisos: htmlAvisoRevisionEnHoy,                // «Toca la revisión semanal» arriba de Hoy
    colecciones: [COLECCION_PASOS, COLECCION_PROYECTOS],
    elementosConFecha: elementosConFechaDeProyectos  // Los pasos con fecha van con las tareas
  },
  calendario: { colecciones: [COLECCION_PASOS, COLECCION_PROYECTOS], eventos: eventosDeCalendarioDeProyectos },
  enganches: {
    limpiarAlBorrarTarea: quitarVinculoDeProyectos,
    // La línea del diario (del tablero o de la página del proyecto), recién pintada: crece con el texto que ya tenía
    alPintar: (contenido) => buscarTodos('textarea.campo-linea-diario', contenido).forEach(ajustarAlturaLineaDiario)
  }
});
registrarAcciones({
  'nuevo-proyecto': () => empezarNuevoProyecto(),
  'cancelar-nuevo-proyecto': () => cancelarNuevoProyecto(),
  'alternar-pasos-tablero': alternarPasosTablero,
  'ahora-no-diario-tablero': () => contestarDiarioTablero(null)
});
registrarCambio('input[data-paso-tablero]', alMarcarPasoTablero);
registrarFormularios({ 'diario-tablero': guardarDiarioTablero });
// Lo escrito se apunta en memoria con cada letra: un repintado no lo borra
registrarEntrada(`#${CLAVE_CAMPO_DIARIO_TABLERO}`, (campo) => {
  diarioTablero.texto = campo.value;
  ajustarAlturaLineaDiario(campo);
});
registrarFormularios({ 'form-nuevo-proyecto': enviarNuevoProyecto });
