/* ----- Página Ajustes › Estudios: asignaturas (crear, editar y quitar) ----- */

// Lo que el usuario está haciendo con las asignaturas (no se guarda)
const estadoAsignaturasAjustes = {
  editando: null       // id de la asignatura que se edita, ASIGNATURA_NUEVA si se está creando una, o null
};
const ASIGNATURA_NUEVA = 'nueva';

// Recibe la asignatura que se edita (o null si es nueva); devuelve su formulario: nombre, nombre completo
// y nombres en el Excel y en Canvas.
function htmlFormularioAsignatura(asignatura) {
  const id = asignatura ? escaparHTML(asignatura.id) : ASIGNATURA_NUEVA;
  const valores = asignatura || {};
  const campo = (nombre, etiqueta, valor, ayuda = '') => `
    <div class="campo">
      <label for="asignatura-${nombre}-${id}">${etiqueta}</label>
      <input type="text" id="asignatura-${nombre}-${id}" name="${nombre}" value="${escaparHTML(valor || '')}" autocomplete="off"
        data-clave-foco="asignatura-${nombre}-${id}" aria-describedby="${ayuda ? `asignatura-ayuda-${nombre}-${id} ` : ''}asignatura-error-${id}">
      ${ayuda ? `<p class="ayuda" id="asignatura-ayuda-${nombre}-${id}">${ayuda}</p>` : ''}
    </div>`;
  return `
    <form class="formulario formulario-asignatura" data-formulario="asignatura" data-asignatura="${id}" novalidate>
      ${campo('nombre', 'Nombre (corto, el que se ve en el panel)', valores.nombre)}
      ${campo('nombreCompleto', 'Nombre completo (opcional)', valores.nombreCompleto, 'El de Canvas; también sirve para reconocerla.')}
      ${campo('aliasExcel', 'Nombres en el Excel', (valores.aliasExcel || []).join(', '), 'Separados por comas, tal como salen en la hoja Agenda.')}
      ${campo('aliasCanvas', 'Nombres en Canvas', (valores.aliasCanvas || []).join(', '), 'Separados por comas, tal como salen en el curso de Canvas.')}
      <p class="error-campo" id="asignatura-error-${id}" data-error="asignatura" hidden></p>
      <div class="oferta-mover-alias" data-oferta-mover hidden></div>
      <div class="botones">
        <button type="submit" class="boton boton-primario">${asignatura ? 'Guardar asignatura' : 'Añadir asignatura'}</button>
        <button type="button" class="boton" data-accion="cancelar-asignatura">Cancelar</button>
      </div>
    </form>`;
}

// Recibe una asignatura y cuántas tareas tiene; devuelve su fila con sus nombres, «Editar» y «Quitar»
// (o su formulario, si se está editando).
function htmlFilaAsignaturaAjustes(asignatura, tareas) {
  const id = escaparHTML(asignatura.id);
  const editando = estadoAsignaturasAjustes.editando === asignatura.id;
  const detalles = [
    asignatura.nombreCompleto,
    (asignatura.aliasExcel || []).length ? `Excel: ${asignatura.aliasExcel.join(', ')}` : '',
    (asignatura.aliasCanvas || []).length ? `Canvas: ${asignatura.aliasCanvas.join(', ')}` : '',
    tareas === 1 ? '1 tarea' : `${tareas} tareas`
  ].filter(Boolean).join(' · ');
  return `
    <li class="fila-asignatura-ajustes">
      <div class="fila-asignatura-ajustes-texto"><strong>${escaparHTML(asignatura.nombre)}</strong><span class="apagado">${escaparHTML(detalles)}</span></div>
      <div class="botones">
        <button type="button" class="boton" data-accion="editar-asignatura" data-asignatura="${id}" data-clave-foco="editar-asignatura-${id}"
          aria-expanded="${editando}" aria-label="Editar ${escaparHTML(asignatura.nombre)}">Editar</button>
        <button type="button" class="boton" data-accion="quitar-asignatura" data-asignatura="${id}"
          aria-label="Quitar ${escaparHTML(asignatura.nombre)}">Quitar</button>
      </div>
      ${editando ? htmlFormularioAsignatura(asignatura) : ''}
    </li>`;
}

// Recibe las asignaturas y las tareas; devuelve la tarjeta «Asignaturas» de Ajustes › Estudios.
function htmlAsignaturasAjustes(asignaturas, tareas) {
  const creando = estadoAsignaturasAjustes.editando === ASIGNATURA_NUEVA;
  const filas = asignaturas.map((asignatura) => htmlFilaAsignaturaAjustes(asignatura, contarTareasDeAsignatura(asignatura.id, tareas))).join('');
  return `
    <section class="tarjeta" aria-labelledby="titulo-asignaturas-ajustes" data-plegable="asignaturas-ajustes">
      <div class="tarjeta-cabecera"><h2 id="titulo-asignaturas-ajustes">Asignaturas</h2>
        <button type="button" class="boton" data-accion="nueva-asignatura" data-clave-foco="nueva-asignatura"
          aria-expanded="${creando}">${creando ? 'Cerrar' : '+ Añadir asignatura'}</button></div>
      <p class="apagado">Con estos nombres se reconoce cada asignatura al leer el Excel o Canvas. Al guardar, las tareas «sin asignatura» que ya la nombran se asignan solas.
        Quitar una asignatura no borra sus tareas: quedan «sin asignatura» con el nombre que traían.</p>
      ${creando ? htmlFormularioAsignatura(null) : ''}
      <ul class="lista-asignaturas-ajustes">${filas || '<li class="lista-vacia">Aún no hay asignaturas. Añade la primera con «+ Añadir asignatura».</li>'}</ul>
    </section>`;
}

/* ----- Asignaturas: acciones ----- */

// Abre (o cierra) el formulario de una asignatura nueva.
function alternarNuevaAsignatura() {
  const abrir = estadoAsignaturasAjustes.editando !== ASIGNATURA_NUEVA;
  estadoAsignaturasAjustes.editando = abrir ? ASIGNATURA_NUEVA : null;
  claveFocoPendiente = abrir ? `asignatura-nombre-${ASIGNATURA_NUEVA}` : 'nueva-asignatura';
  programarRepintado();
}

// Recibe el botón «Editar» de una asignatura y abre (o cierra) su formulario.
function empezarEditarAsignatura(boton) {
  const asignatura = boton.dataset.asignatura;
  estadoAsignaturasAjustes.editando = estadoAsignaturasAjustes.editando === asignatura ? null : asignatura;
  claveFocoPendiente = estadoAsignaturasAjustes.editando ? `asignatura-nombre-${asignatura}` : boton.dataset.claveFoco;
  programarRepintado();
}

// Recibe el id de la asignatura (o ASIGNATURA_NUEVA); devuelve la clave de foco del botón que abrió su formulario.
function claveFocoDeAsignatura(asignaturaId) {
  return asignaturaId === ASIGNATURA_NUEVA ? 'nueva-asignatura' : `editar-asignatura-${asignaturaId}`;
}

// Cierra el formulario de la asignatura sin guardar.
function cancelarAsignatura() {
  claveFocoPendiente = claveFocoDeAsignatura(estadoAsignaturasAjustes.editando);
  estadoAsignaturasAjustes.editando = null;
  programarRepintado();
}

// Recibe el formulario y el resultado de guardarAsignatura cuando no se pudo guardar; devuelve { campo, mensaje }
// para el error. Si el problema es un nombre guardado en otra asignatura (o uno en uso que se quiere quitar), ofrece
// debajo «Moverlo de A a B» (44-mover-alias.js).
async function describirErrorAsignatura(formulario, resultado) {
  const asignaturaId = formulario.dataset.asignatura === ASIGNATURA_NUEVA ? null : formulario.dataset.asignatura;
  mostrarOfertaMoverAlias(formulario, '');
  if (resultado.choque) {
    const mover = await ofrecerMoverDesdeChoque(formulario, resultado.choque, asignaturaId);
    return { campo: 'nombre', mensaje: `«${resultado.choque.alias}» ya es un nombre de ${resultado.choque.otra.nombre}. Un mismo nombre no puede servir para dos asignaturas.${mover}` };
  }
  if (resultado.enUso) return { campo: 'nombre', mensaje: await ofrecerMoverDesdeEnUso(formulario, resultado.enUso, asignaturaId) };
  return { campo: 'nombre', mensaje: (resultado.errores[0] || { mensaje: 'No se ha podido guardar.' }).mensaje };
}

// Recibe el formulario de una asignatura (nueva o existente) y la guarda si no hay errores.
async function enviarAsignatura(formulario) {
  const campos = formulario.elements;
  const asignaturaId = formulario.dataset.asignatura;
  const resultado = await guardarAsignatura(asignaturaId === ASIGNATURA_NUEVA ? null : asignaturaId, {
    nombre: campos.nombre.value, nombreCompleto: campos.nombreCompleto.value,
    aliasExcel: separarPorComas(campos.aliasExcel.value), aliasCanvas: separarPorComas(campos.aliasCanvas.value)
  });
  if (!resultado.ok) {
    const { campo, mensaje } = await describirErrorAsignatura(formulario, resultado);
    mostrarErrorEnLinea(formulario, campos[campo], mensaje);
    return;
  }
  estadoAsignaturasAjustes.editando = null;
  claveFocoPendiente = `editar-asignatura-${resultado.asignatura.id}`;
  programarRepintado();
  const asignadas = resultado.asignadas ? `; ${resultado.asignadas === 1 ? 'asignada 1 tarea que estaba' : `asignadas ${resultado.asignadas} tareas que estaban`} sin asignatura` : '';
  mostrarNotificacion(`${asignaturaId === ASIGNATURA_NUEVA ? 'Asignatura añadida' : 'Asignatura guardada'}: «${resultado.asignatura.nombre}»${asignadas}.`);
}

// Recibe el botón «Quitar» de una asignatura; pregunta y la quita. Sus tareas quedan «sin asignatura».
async function confirmarQuitarAsignatura(boton) {
  const asignatura = await store.get(COLECCION_ASIGNATURAS, boton.dataset.asignatura);
  if (!asignatura) return;
  const tareas = contarTareasDeAsignatura(asignatura.id, await store.list(COLECCION_TAREAS));
  const texto = tareas === 0
    ? `«${asignatura.nombre}» no tiene tareas. Se quitará con sus nombres en el Excel y en Canvas.`
    : `«${asignatura.nombre}» tiene ${tareas === 1 ? '1 tarea' : `${tareas} tareas`}. No se borran: quedarán «sin asignatura» con el nombre con que vinieron del Excel o de Canvas, y podrás asignarlas a otra. Sus notas se conservan, sin asignatura.`;
  if (!(await pedirConfirmacion({ titulo: 'Quitar asignatura', texto, aceptar: 'Quitar' }))) return;
  if (estadoAsignaturasAjustes.editando === asignatura.id) estadoAsignaturasAjustes.editando = null;
  // Si Estudios estaba filtrado por ella, el filtro se quita
  if (estadoEstudios.asignatura === asignatura.id) estadoEstudios.asignatura = null;
  if (estadoEstudios.editandoAlias === asignatura.id) estadoEstudios.editandoAlias = null;
  claveFocoPendiente = 'nueva-asignatura';
  const quitada = await quitarAsignatura(asignatura.id);
  mostrarNotificacion(`Asignatura quitada: «${asignatura.nombre}»${quitada.tareas ? `; ${quitada.tareas === 1 ? '1 tarea queda' : `${quitada.tareas} tareas quedan`} sin asignatura` : ''}.`);
}

registrarAcciones({
  'nueva-asignatura': () => alternarNuevaAsignatura(),
  'editar-asignatura': empezarEditarAsignatura,
  'cancelar-asignatura': () => cancelarAsignatura(),
  'quitar-asignatura': confirmarQuitarAsignatura
});
registrarFormularios({ 'asignatura': enviarAsignatura });
