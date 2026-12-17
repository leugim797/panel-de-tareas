/* ----- Página Hogar ----- */

// Cuánto tiempo se ve «Borrado «X» · Deshacer» en la fila de «Platos retirados»; pasado, la fila se va y el borrado queda firme
const DURACION_DESHACER_PLATO_MS = 10 * MS_POR_SEGUNDO;

// Lo que el usuario está haciendo en Hogar (no se guarda)
const estadoHogar = {
  platosBorrados: new Map(),   // id del plato → { nombre, registro, temporizador } de las filas con «Deshacer» a la vista
  retiradosAbiertos: new Set(), // Con 'retirados' dentro, «Platos retirados» sigue abierto al repintar (ver apuntarSiQuedaAbierto)
  lunesVisible: null,          // Lunes de la semana que enseña el menú; null = la de hoy
  huecoEscribiendo: null,      // «fecha|comida» del hueco donde se escribe «Otro plato…»
  ingredientesAbiertos: null,  // «fecha|comida» del hueco con los ingredientes desplegados
  platoAbierto: null,          // id del plato abierto en «Mis platos»
  quitandoIngredientes: false, // true = los ingredientes salen con «✕» para quitarlos
  tareaEditando: null,         // id de la tarea del hogar que se está editando
  textoCopiaManual: null,      // texto de la compra si el navegador no dejó copiarlo solo
  mesBalance: null,            // Mes que enseña el balance («AAAA-MM»); null = el de hoy
  movimientoEditando: null     // «coleccion|id» del ingreso o gasto que se está editando
};

// Devuelve las 7 fechas de la semana que enseña el menú.
function obtenerSemanaMenu() {
  return calcularSemana(estadoHogar.lunesVisible || obtenerHoy());
}

// Recibe una fecha y una comida; devuelve la clave que identifica ese hueco («2026-11-02|cena»).
function claveHueco(fecha, comida) {
  return `${fecha}|${comida}`;
}

// Recibe las fechas de una semana y devuelve un texto como «Del 2 al 8 de noviembre».
function formatearRangoSemana(semana) {
  const [lunes, domingo] = [semana[0], semana[POSICION_DOMINGO]];
  const diaYMes = (fecha) => formatearFechaLarga(fecha).split(' ').slice(1).join(' ');  // «2 de noviembre»
  if (lunes.slice(0, 7) === domingo.slice(0, 7)) return `Del ${Number(lunes.slice(8))} al ${diaYMes(domingo)}`;
  return `Del ${diaYMes(lunes)} al ${diaYMes(domingo)}`;
}

// Recibe la tarea que se edita; devuelve su formulario (título, fecha, repetición, guardar/cancelar/borrar).
function htmlEditarTarea(tarea) {
  const prefijo = `editar-${tarea.id}`;
  return `
    <li class="fila-tarea">
      <form class="formulario editar-tarea" data-formulario="editar-tarea" data-tarea-editar="${escaparHTML(tarea.id)}" novalidate>
        <div class="campo">
          <label for="${prefijo}-titulo">Título</label>
          <input type="text" id="${prefijo}-titulo" name="titulo" value="${escaparHTML(tarea.titulo)}" autocomplete="off"
            data-clave-foco="${prefijo}-titulo" aria-describedby="${prefijo}-error-titulo">
          <p class="error-campo" id="${prefijo}-error-titulo" data-error="titulo" hidden></p>
        </div>
        <label class="casilla">
          <input type="checkbox" name="conFecha" ${tarea.fecha ? 'checked' : ''}>
          <span>Con fecha</span>
        </label>
        <div class="campo" data-campo-fecha ${tarea.fecha ? '' : 'hidden'}>
          <label for="${prefijo}-fecha">Fecha</label>
          <input type="date" id="${prefijo}-fecha" name="fecha" value="${escaparHTML(tarea.fecha || '')}">
        </div>
        ${htmlCamposRepetir(prefijo, tarea.repetir || null)}
        <div class="botones">
          <button type="submit" class="boton boton-primario">Guardar</button>
          <button type="button" class="boton" data-accion="cancelar-editar-tarea">Cancelar</button>
          ${htmlBotonBorrarODescartar(tarea)}
        </div>
      </form>
    </li>`;
}

// Recibe las tareas del hogar pendientes y hoy; devuelve el bloque «Tareas del hogar» con su formulario.
function htmlBloqueTareasHogar(tareas, hoy) {
  const filas = tareas.map((tarea) => tarea.id === estadoHogar.tareaEditando
    ? htmlEditarTarea(tarea)
    : htmlFilaTarea(tarea, hoy, { editable: true, quitable: true })).join('');
  return `
    <section class="tarjeta" aria-labelledby="titulo-tareas-hogar">
      <div class="tarjeta-cabecera">
        <h2 id="titulo-tareas-hogar">Tareas del hogar</h2>
        <span class="apagado">${tareas.length}</span>
      </div>
      <p class="apagado">Una lista simple. Una tarea solo se repite si le pones una repetición; al marcarla, vuelve con la nueva fecha. Las demás desaparecen al completarlas.</p>
      <ul class="lista-tareas" data-lista="hogar">${filas || '<li class="lista-vacia">No hay tareas del hogar pendientes.</li>'}</ul>
      <form class="formulario" id="form-tarea-hogar" novalidate>
        <div class="campo">
          <label for="hogar-titulo">Nueva tarea</label>
          <input type="text" id="hogar-titulo" name="titulo" autocomplete="off" data-clave-foco="hogar-titulo" aria-describedby="hogar-error-titulo">
          <p class="error-campo" id="hogar-error-titulo" data-error="titulo" hidden></p>
        </div>
        ${htmlCamposRepetir('hogar', null)}
        <button type="submit" class="boton boton-primario">Añadir tarea</button>
      </form>
      <p class="apagado">Entran en la lista única de tareas con la categoría «Hogar» y salen en Hoy cuando les toca.</p>
    </section>`;
}

// Recibe un plato, los artículos de la compra y un origen (para que los id no se repitan);
// devuelve el panel de ingredientes: pincharlos los añade a la compra, y se pueden añadir o quitar.
function htmlPanelIngredientes(plato, articulos, origen) {
  const chips = plato.ingredientes.map((ingrediente) => {
    const clave = `ing-${origen}-${normalizarNombre(ingrediente)}`;
    if (estadoHogar.quitandoIngredientes) {
      return `<button type="button" class="chip-ingrediente quitar" data-accion="quitar-ingrediente" data-plato-id="${escaparHTML(plato.id)}"
        data-ingrediente="${escaparHTML(ingrediente)}" data-clave-foco="${escaparHTML(clave)}"
        aria-label="Quitar ${escaparHTML(ingrediente)} del plato">✕ ${escaparHTML(ingrediente)}</button>`;
    }
    if (estaEnLaCompra(ingrediente, articulos)) {
      return `<span class="chip-ingrediente en-lista">${ICONO_HECHO}${escaparHTML(ingrediente)} <span class="apagado">en la lista</span></span>`;
    }
    return `<button type="button" class="chip-ingrediente" data-accion="ingrediente-a-compra" data-ingrediente="${escaparHTML(ingrediente)}"
      data-clave-foco="${escaparHTML(clave)}" aria-label="Añadir ${escaparHTML(ingrediente)} a la lista de la compra">+ ${escaparHTML(ingrediente)}</button>`;
  }).join('');
  const prefijo = `ingrediente-${origen}`;
  return `
    <div class="panel-ingredientes">
      <p class="panel-ingredientes-titulo">Ingredientes de ${escaparHTML(plato.nombre)}</p>
      <p class="apagado">${plato.ingredientes.length ? 'Pincha un ingrediente que no tengas en casa y pasa a la lista de la compra.' : 'Este plato aún no tiene ingredientes.'}</p>
      ${chips ? `<div class="chips-ingredientes">${chips}</div>` : ''}
      <form class="formulario-en-linea" data-formulario="ingrediente-plato" data-plato-id="${escaparHTML(plato.id)}" novalidate>
        <div class="campo">
          <label for="${prefijo}">Añadir un ingrediente a este plato</label>
          <input type="text" id="${prefijo}" name="ingrediente" autocomplete="off" data-clave-foco="${prefijo}">
        </div>
        <button type="submit" class="boton">Añadir</button>
      </form>
      <div class="botones">
        ${plato.ingredientes.length ? `<button type="button" class="boton" data-accion="alternar-quitar-ingredientes" data-clave-foco="alternar-quitar-${origen}">${estadoHogar.quitandoIngredientes ? 'Terminar de quitar' : 'Quitar ingredientes'}</button>` : ''}
      </div>
      <p class="apagado">Los cambios se guardan en el plato, no solo en esta semana.</p>
    </div>`;
}

// Recibe un hueco del menú, los platos activos y los platos por id; devuelve las <option> de su desplegable.
function htmlOpcionesHueco(hueco, platosActivos, platosPorId) {
  const opcion = (valor, texto, elegida) => `<option value="${escaparHTML(valor)}"${elegida ? ' selected' : ''}>${escaparHTML(texto)}</option>`;
  const opciones = [opcion(VALOR_SIN_PLANEAR, 'Sin planear', !hueco)];
  // Un plato retirado o escrito a mano solo sale como opción en el hueco que ya lo tiene
  if (hueco && hueco.platoId && !platosActivos.some((plato) => plato.id === hueco.platoId)) {
    opciones.push(opcion(PREFIJO_VALOR_PLATO + hueco.platoId, `${nombreDeHueco(hueco, platosPorId)} (retirado)`, true));
  }
  if (hueco && hueco.texto) opciones.push(opcion(VALOR_TEXTO_ACTUAL, hueco.texto, true));
  for (const plato of platosActivos) {
    opciones.push(opcion(PREFIJO_VALOR_PLATO + plato.id, plato.nombre, hueco && hueco.platoId === plato.id));
  }
  opciones.push(opcion(VALOR_OTRO_PLATO, 'Otro plato…', false));
  return opciones.join('');
}

// Recibe la fecha, la comida, el hueco y los datos; devuelve la casilla del menú:
// desplegable, «Ingredientes», campo de «Otro plato…» y el panel de ingredientes si está abierto.
function htmlCasillaMenu(fecha, comida, hueco, { platosActivos, platosPorId, articulos }) {
  const clave = claveHueco(fecha, comida.id);
  const idCampo = `menu-${fecha}-${comida.id}`;
  const plato = hueco && hueco.platoId ? platosPorId[hueco.platoId] : null;
  const abierto = estadoHogar.ingredientesAbiertos === clave;
  const botonIngredientes = plato
    ? `<button type="button" class="boton" data-accion="ver-ingredientes" data-hueco="${clave}" data-clave-foco="ingredientes-${clave}"
        aria-expanded="${abierto}" aria-label="Ingredientes de ${escaparHTML(plato.nombre)}">Ingredientes</button>`
    : '';
  const etiquetaNuevo = hueco && hueco.nuevo ? '<span class="etiqueta-nuevo">(nuevo)</span>' : '';
  const formularioOtro = estadoHogar.huecoEscribiendo === clave ? `
    <form class="formulario-en-linea" data-formulario="plato-otro" data-hueco="${clave}" novalidate>
      <div class="campo">
        <label for="${idCampo}-otro">Nombre del plato</label>
        <input type="text" id="${idCampo}-otro" name="texto" autocomplete="off" data-clave-foco="otro-${clave}">
      </div>
      <button type="submit" class="boton boton-primario">Guardar</button>
      <button type="button" class="boton" data-accion="cancelar-plato-otro">Cancelar</button>
    </form>` : '';
  return `
    <div class="casilla-menu">
      <span class="casilla-menu-etiqueta" aria-hidden="true">${comida.nombre}</span>
      <label class="solo-lector" for="${idCampo}">${comida.nombre} del ${escaparHTML(formatearFechaLarga(fecha).toLowerCase())}</label>
      <div class="casilla-menu-fila">
        <select id="${idCampo}" data-hueco="${clave}" data-clave-foco="select-${clave}">${htmlOpcionesHueco(hueco, platosActivos, platosPorId)}</select>
        ${botonIngredientes}
      </div>
      ${etiquetaNuevo}
      ${formularioOtro}
      ${abierto && plato ? htmlPanelIngredientes(plato, articulos, clave.replace('|', '-')) : ''}
    </div>`;
}

// Recibe los platos nuevos por decidir; devuelve el aviso con «Añadir a mis platos» y «Descartar».
function htmlAvisoPlatosNuevos(nuevos) {
  if (nuevos.length === 0) return '';
  const filas = nuevos.map((texto) => `
    <div class="aviso-plato-nuevo">
      <p>Plato nuevo esta semana: <strong>${escaparHTML(texto)}</strong>. ¿Pasa a tu lista de platos?</p>
      <div class="botones">
        <button type="button" class="boton boton-info" data-accion="plato-nuevo-anadir" data-texto="${escaparHTML(texto)}">Añadir a mis platos</button>
        <button type="button" class="boton" data-accion="plato-nuevo-descartar" data-texto="${escaparHTML(texto)}">Descartar</button>
      </div>
    </div>`).join('');
  return `<div class="avisos-platos-nuevos" role="group" aria-label="Platos nuevos por decidir">${filas}</div>`;
}

// Recibe todos los datos y hoy; devuelve el bloque «Menú de la semana».
function htmlBloqueMenu(datos, hoy) {
  const semana = obtenerSemanaMenu();
  const menu = menuDeLaSemana(datos.menu, semana);
  const platosPorId = Object.fromEntries(datos.platos.map((plato) => [plato.id, plato]));  // id → plato
  const contexto = { platosActivos: ordenarPorNombre(datos.platos.filter((plato) => !plato.retirado)), platosPorId, articulos: datos.compra };
  const filas = semana.map((fecha) => `
    <li class="menu-dia${fecha === hoy ? ' es-hoy' : ''}">
      <span class="menu-dia-nombre">${escaparHTML(formatearFechaCorta(fecha))}${fecha === hoy ? ' · hoy' : ''}</span>
      ${COMIDAS_DEL_DIA.map((comida) => htmlCasillaMenu(fecha, comida, menu[fecha] ? menu[fecha][comida.id] : null, contexto)).join('')}
    </li>`).join('');
  const nuevos = tocaDecidirPlatosNuevos(semana, hoy) ? platosNuevosPorDecidir(datos.menu, semana) : [];
  const apuntadosSiguiente = contarPlatosApuntados(datos.menu, semana.map((fecha) => sumarDias(fecha, DIAS_POR_SEMANA)));
  const textoSiguiente = apuntadosSiguiente === 0 ? 'nada apuntado todavía'
    : `${apuntadosSiguiente} ${apuntadosSiguiente === 1 ? 'plato apuntado' : 'platos apuntados'}`;
  return `
    <section class="tarjeta tarjeta-ancha" aria-labelledby="titulo-menu" data-plegable="menu-semana">
      <h2 id="titulo-menu" tabindex="-1" data-clave-foco="titulo-menu">Menú de la semana</h2>
      <div class="navegacion-semana">
        <button type="button" class="boton" data-accion="semana-anterior" data-clave-foco="menu-semana-anterior" aria-label="Semana anterior" aria-keyshortcuts="ArrowLeft" title="Semana anterior (flecha izquierda)">‹ Anterior</button>
        <span class="navegacion-semana-texto" aria-live="polite">${escaparHTML(formatearRangoSemana(semana))}</span>
        <button type="button" class="boton" data-accion="semana-siguiente" data-clave-foco="menu-semana-siguiente" aria-label="Semana siguiente" aria-keyshortcuts="ArrowRight" title="Semana siguiente (flecha derecha)">Siguiente ›</button>
        <button type="button" class="boton" data-accion="semana-actual">Esta semana</button>
      </div>
      <p class="apagado">Apunta un plato en el hueco que quieras, cuando quieras, aunque la semana quede a medias.</p>
      ${htmlAvisoPlatosNuevos(nuevos)}
      <div class="menu-cabecera" aria-hidden="true"><span></span>${COMIDAS_DEL_DIA.map((comida) => `<span>${comida.nombre}</span>`).join('')}</div>
      <ol class="menu-semana">${filas}</ol>
      <p class="apagado">Semana siguiente: ${textoSiguiente}.</p>
      <div class="botones">
        <button type="button" class="boton" data-accion="copiar-semana-pasada">Copiar la semana pasada</button>
        <button type="button" class="boton" data-accion="limpiar-semana">Limpiar la semana</button>
      </div>
    </section>`;
}

// Recibe los artículos de la compra; devuelve el bloque «Lista de la compra».
function htmlBloqueCompra(articulos) {
  const filas = articulos.map((articulo) => `
    <li class="fila-compra">
      <label class="casilla${articulo.marcado ? ' marcado' : ''}">
        <input type="checkbox" data-compra-id="${escaparHTML(articulo.id)}" ${articulo.marcado ? 'checked' : ''}>
        <span>${escaparHTML(articulo.texto)}</span>
      </label>
      <button type="button" class="boton boton-icono" data-accion="quitar-compra" data-compra-quitar="${escaparHTML(articulo.id)}"
        aria-label="Quitar ${escaparHTML(articulo.texto)}" title="Quitar">✕</button>
    </li>`).join('');
  const copiaManual = estadoHogar.textoCopiaManual === null ? '' : `
    <div class="copia-manual">
      <label for="texto-copia-manual">El navegador no dejó copiar solo. Selecciona este texto y cópialo:</label>
      <textarea id="texto-copia-manual" readonly rows="6" data-clave-foco="texto-copia-manual">${escaparHTML(estadoHogar.textoCopiaManual)}</textarea>
      <button type="button" class="boton" data-accion="copia-manual-hecha">Ya la he copiado</button>
    </div>`;
  return `
    <section class="tarjeta" aria-labelledby="titulo-compra">
      <div class="tarjeta-cabecera">
        <h2 id="titulo-compra">Lista de la compra</h2>
        <span class="apagado">${articulos.length} ${articulos.length === 1 ? 'artículo' : 'artículos'}</span>
      </div>
      <p class="apagado">Apunta lo que quieras (también lo básico) y suma ingredientes desde el menú. Cuando vayas a comprar, cópiala a Keep.</p>
      <ul class="lista-compra" data-lista="compra">${filas || '<li class="lista-vacia">La lista está vacía.</li>'}</ul>
      <form class="formulario-en-linea" id="form-compra" novalidate>
        <div class="campo">
          <label for="compra-texto">Nuevo artículo</label>
          <input type="text" id="compra-texto" name="texto" autocomplete="off" data-clave-foco="compra-texto">
        </div>
        <button type="submit" class="boton">Añadir</button>
      </form>
      <button type="button" class="boton boton-primario" data-accion="copiar-compra" data-clave-foco="copiar-compra">Copiar lista</button>
      ${copiaManual}
    </section>`;
}

// Recibe una fila de «Platos retirados» ({ id, nombre, borrado }); devuelve su <li>: con «Recuperar» y «Borrar para
// siempre», o, si se acaba de borrar, con el aviso «Borrado» y su «Deshacer» ahí mismo (role="status").
function htmlFilaPlatoRetirado({ id, nombre, borrado }) {
  const idSeguro = escaparHTML(id);
  const nombreSeguro = escaparHTML(nombre);
  if (borrado) {
    return `
        <li class="plato-borrado" role="status" data-fila-retirada="${idSeguro}">
          <span>Borrado «${nombreSeguro}»</span>
          <button type="button" class="boton" data-accion="deshacer-borrar-plato" data-plato-id="${idSeguro}"
            data-clave-foco="deshacer-plato-${idSeguro}" aria-label="Deshacer el borrado de «${nombreSeguro}»">Deshacer</button></li>`;
  }
  return `
        <li data-fila-retirada="${idSeguro}"><span>${nombreSeguro}</span>
          <span class="acciones-plato-retirado">
          <button type="button" class="boton" data-accion="recuperar-plato" data-plato-id="${idSeguro}">Recuperar</button>
          <button type="button" class="boton" data-accion="borrar-plato" data-plato-id="${idSeguro}" data-clave-foco="borrar-plato-${idSeguro}"
            aria-label="Borrar para siempre «${nombreSeguro}»">Borrar para siempre</button></span></li>`;
}

// Recibe los platos y los artículos de la compra; devuelve el bloque «Mis platos».
function htmlBloqueMisPlatos(platos, articulos) {
  const activos = ordenarPorNombre(platos.filter((plato) => !plato.retirado));
  const retirados = ordenarPorNombre(platos.filter((plato) => plato.retirado));
  const botones = activos.map((plato) => `
    <button type="button" class="boton-plato" data-accion="abrir-plato" data-plato-id="${escaparHTML(plato.id)}"
      data-clave-foco="plato-${escaparHTML(plato.id)}" aria-expanded="${estadoHogar.platoAbierto === plato.id}">${escaparHTML(plato.nombre)}</button>`).join('');
  const abierto = activos.find((plato) => plato.id === estadoHogar.platoAbierto);
  const panel = abierto ? `
    <div class="plato-abierto">
      ${htmlPanelIngredientes(abierto, articulos, 'plato')}
      <button type="button" class="boton" data-accion="retirar-plato" data-plato-id="${escaparHTML(abierto.id)}">Retirar de mis platos</button>
    </div>` : '';
  // Los platos retirados y los recién borrados (con su «Deshacer») van juntos, por orden de nombre
  const filasRetirados = ordenarPorNombre([
    ...retirados.map((plato) => ({ id: plato.id, nombre: plato.nombre, borrado: false })),
    ...[...estadoHogar.platosBorrados].map(([id, borrado]) => ({ id, nombre: borrado.nombre, borrado: true }))
  ]);
  const listaRetirados = filasRetirados.length ? `
    <details class="platos-retirados"${estadoHogar.retiradosAbiertos.has('retirados') || estadoHogar.platosBorrados.size ? ' open' : ''}>
      <summary class="resumen-plegable" data-accion="alternar-platos-retirados" data-clave-foco="platos-retirados">Platos retirados (${filasRetirados.length})</summary>
      <ul>${filasRetirados.map(htmlFilaPlatoRetirado).join('')}
      </ul>
    </details>` : '';
  return `
    <section class="tarjeta" aria-labelledby="titulo-platos" data-plegable="mis-platos">
      <div class="tarjeta-cabecera">
        <h2 id="titulo-platos" tabindex="-1" data-clave-foco="titulo-platos">Mis platos</h2>
        <span class="apagado">${activos.length} de unos ${PLATOS_ORIENTATIVOS}</span>
      </div>
      <p class="apagado">Tu memoria de platos. Pincha uno para ver o cambiar sus ingredientes cuando quieras. El número es orientativo, no un tope.</p>
      <div class="lista-platos">${botones || '<span class="apagado">Aún no tienes platos.</span>'}</div>
      ${panel}
      <form class="formulario" id="form-nuevo-plato" novalidate>
        <div class="campo">
          <label for="plato-nombre">Nuevo plato</label>
          <input type="text" id="plato-nombre" name="nombre" autocomplete="off" data-clave-foco="plato-nombre" aria-describedby="plato-error">
        </div>
        <div class="campo">
          <label for="plato-ingredientes">Ingredientes (separados por comas, opcional)</label>
          <input type="text" id="plato-ingredientes" name="ingredientes" autocomplete="off">
        </div>
        <p class="error-campo" id="plato-error" hidden></p>
        <button type="submit" class="boton">Añadir plato</button>
      </form>
      ${listaRetirados}
    </section>`;
}

/* ----- Página Hogar: acciones de los botones y formularios ----- */

// Recibe el formulario «Nueva tarea» de Hogar: valida y guarda una tarea con categoría Hogar fija.
async function enviarTareaHogar(formulario) {
  const datos = {
    titulo: formulario.elements.titulo.value,
    categoria: CATEGORIA_HOGAR,
    fecha: null,
    repetir: leerRepeticionDelFormulario(formulario),
    esDeClase: false
  };
  const primerCampoErroneo = mostrarErroresFormulario(formulario, validarDatosTarea(datos));
  if (primerCampoErroneo) {
    primerCampoErroneo.focus();
    return;
  }
  const tarea = await crearTarea(datos);
  claveFocoPendiente = 'hogar-titulo';
  mostrarNotificacion(`Tarea añadida: «${tarea.titulo}».`);
}

// Recibe el botón «Editar» de una tarea y abre su formulario de edición.
function empezarEditarTarea(boton) {
  estadoHogar.tareaEditando = boton.dataset.tareaEditar;
  claveFocoPendiente = `editar-${estadoHogar.tareaEditando}-titulo`;
  programarRepintado();
}

// Cierra el formulario de edición sin guardar.
function cancelarEditarTarea() {
  claveFocoPendiente = `editar-${estadoHogar.tareaEditando}`;
  estadoHogar.tareaEditando = null;
  programarRepintado();
}

// Recibe el formulario de edición: valida y guarda los cambios de la tarea.
async function guardarEdicionTarea(formulario) {
  const campos = formulario.elements;
  const cambios = {
    titulo: campos.titulo.value,
    fecha: campos.conFecha.checked ? campos.fecha.value : null,
    repetir: leerRepeticionDelFormulario(formulario)
  };
  const tarea = await store.get(COLECCION_TAREAS, formulario.dataset.tareaEditar);
  const primerCampoErroneo = mostrarErroresFormulario(formulario, validarDatosTarea({ ...tarea, ...cambios }));
  if (primerCampoErroneo) {
    primerCampoErroneo.focus();
    return;
  }
  claveFocoPendiente = `editar-${tarea.id}`;
  estadoHogar.tareaEditando = null;
  await editarTarea(tarea.id, cambios);
  mostrarNotificacion('Tarea guardada.');
}

// Recibe cuántas semanas moverse (-1, +1) y cambia la semana del menú.
function moverSemanaMenu(semanas) {
  estadoHogar.lunesVisible = sumarDias(obtenerSemanaMenu()[0], semanas * DIAS_POR_SEMANA);
  estadoHogar.ingredientesAbiertos = null;
  estadoHogar.huecoEscribiendo = null;
  claveFocoPendiente = semanas < 0 ? 'menu-semana-anterior' : 'menu-semana-siguiente';  // el foco sigue en la flecha usada
  programarRepintado();
}
// Atajo ← / →: con el foco dentro de la tarjeta del menú cambia de semana
registrarAtajoPeriodo('[data-plegable="menu-semana"]', () => moverSemanaMenu(-1), () => moverSemanaMenu(1));

// Vuelve el menú a la semana de hoy.
function volverASemanaActual() {
  estadoHogar.lunesVisible = null;
  programarRepintado();
}

// Recibe el desplegable de un hueco del menú que ha cambiado y guarda el plato elegido.
async function alCambiarPlatoDelMenu(desplegable) {
  const [fecha, comida] = desplegable.dataset.hueco.split('|');
  const valor = desplegable.value;
  if (valor === VALOR_TEXTO_ACTUAL) return;
  if (valor === VALOR_OTRO_PLATO) {
    estadoHogar.huecoEscribiendo = desplegable.dataset.hueco;
    claveFocoPendiente = `otro-${desplegable.dataset.hueco}`;
    programarRepintado();
    return;
  }
  estadoHogar.huecoEscribiendo = null;
  const hueco = valor === VALOR_SIN_PLANEAR ? null : { platoId: valor.slice(PREFIJO_VALOR_PLATO.length) };
  await guardarHuecoMenu(fecha, comida, hueco);
}

// Recibe el formulario «Otro plato…» y guarda el plato escrito en su hueco.
async function guardarPlatoOtro(formulario) {
  const texto = formulario.elements.texto.value.trim();
  if (!texto) {
    formulario.elements.texto.focus();
    return;
  }
  const [fecha, comida] = formulario.dataset.hueco.split('|');
  claveFocoPendiente = `select-${formulario.dataset.hueco}`;
  estadoHogar.huecoEscribiendo = null;
  await guardarHuecoMenu(fecha, comida, crearHuecoDesdeTexto(texto, await store.list(COLECCION_PLATOS)));
}

// Cierra el campo «Otro plato…» sin guardar (el hueco se queda como estaba).
function cancelarPlatoOtro() {
  claveFocoPendiente = `select-${estadoHogar.huecoEscribiendo}`;
  estadoHogar.huecoEscribiendo = null;
  programarRepintado();
}

// Recibe el botón «Ingredientes» de un hueco y despliega (o pliega) sus ingredientes.
function alternarIngredientesHueco(boton) {
  const clave = boton.dataset.hueco;
  estadoHogar.ingredientesAbiertos = estadoHogar.ingredientesAbiertos === clave ? null : clave;
  estadoHogar.quitandoIngredientes = false;
  programarRepintado();
}

// Recibe el botón de un ingrediente y lo añade a la lista de la compra (nada se añade solo).
async function anadirIngredienteACompra(boton) {
  const ingrediente = boton.dataset.ingrediente;
  claveFocoPendiente = 'copiar-compra';
  await anadirACompra(ingrediente);
  mostrarNotificacion(`${ingrediente}: en la lista de la compra.`);
}

// Recibe el formulario de un panel de ingredientes y añade el ingrediente escrito al plato.
async function guardarIngredienteNuevo(formulario) {
  const campo = formulario.elements.ingrediente;
  claveFocoPendiente = campo.dataset.claveFoco;
  const anadido = await anadirIngredienteAPlato(formulario.dataset.platoId, campo.value);
  if (!anadido && campo.value.trim()) mostrarNotificacion('Ese ingrediente ya está en el plato.');
}

// Recibe el botón «✕» de un ingrediente y lo quita del plato.
async function quitarIngredienteDesdeBoton(boton) {
  await quitarIngredienteDePlato(boton.dataset.platoId, boton.dataset.ingrediente);
}

// Cambia los ingredientes entre «pinchar para la compra» y «✕ para quitar del plato».
function alternarQuitarIngredientes(boton) {
  estadoHogar.quitandoIngredientes = !estadoHogar.quitandoIngredientes;
  claveFocoPendiente = boton.dataset.claveFoco;
  programarRepintado();
}

// Recibe el botón de un plato nuevo y la decisión; lo añade a «Mis platos» o lo descarta.
async function decidirPlatoNuevoDesdeBoton(boton, decision) {
  const texto = boton.dataset.texto;
  await decidirPlatoNuevo(texto, obtenerSemanaMenu(), decision);
  mostrarNotificacion(decision === 'anadir' ? `«${texto}» ya está en tus platos.` : `«${texto}» no se guarda en tus platos.`);
}

// Rellena los huecos vacíos de la semana con lo de la semana pasada.
async function copiarSemanaPasadaDesdeBoton() {
  const rellenados = await copiarSemanaPasada(obtenerSemanaMenu());
  mostrarNotificacion(rellenados ? `Copiados ${rellenados} platos de la semana pasada.` : 'No había nada que copiar en los huecos vacíos.');
}

// Tras confirmar, borra todo lo planeado en la semana que se ve.
async function limpiarSemanaDesdeBoton() {
  const semana = obtenerSemanaMenu();
  const limpiar = await pedirConfirmacion({
    titulo: 'Limpiar la semana',
    texto: `Se quitarán todos los platos apuntados ${formatearRangoSemana(semana).toLowerCase()}.`,
    aceptar: 'Limpiar'
  });
  if (!limpiar) return;
  await limpiarSemana(semana);
  mostrarNotificacion('Semana limpia.');
}

// Recibe el formulario de la compra y añade el artículo escrito.
async function enviarArticuloCompra(formulario) {
  claveFocoPendiente = 'compra-texto';
  const articulo = await anadirACompra(formulario.elements.texto.value);
  if (!articulo) formulario.elements.texto.focus();
}

// Recibe el botón «✕» de un artículo y lo quita de la lista.
async function quitarArticuloDesdeBoton(boton) {
  claveFocoPendiente = 'compra-texto';
  await quitarDeCompra(boton.dataset.compraQuitar);
}

// Copia la lista de la compra y pregunta qué hacer con ella (o enseña el texto si no se pudo copiar).
async function copiarListaCompra() {
  const articulos = await store.list(COLECCION_COMPRA);
  if (articulos.length === 0) {
    mostrarNotificacion('La lista está vacía: no hay nada que copiar.');
    return;
  }
  const texto = textoDeLaCompra(articulos);
  if (await copiarAlPortapapeles(texto)) {
    await preguntarQueHacerTrasCopiar();
    return;
  }
  estadoHogar.textoCopiaManual = texto;
  claveFocoPendiente = 'texto-copia-manual';
  programarRepintado();
}

// Pregunta qué hacer con la lista tras copiarla: vaciarla, quitar solo lo marcado o dejarla.
async function preguntarQueHacerTrasCopiar() {
  estadoHogar.textoCopiaManual = null;
  const respuesta = await preguntarOpciones({
    titulo: 'Lista copiada',
    texto: 'Ya puedes pegarla en Keep. ¿Qué hago con la lista?',
    opciones: [
      { valor: 'marcados', texto: 'Quitar solo lo marcado' },
      { valor: 'todo', texto: 'Vaciar la lista', primario: true }
    ],
    textoCancelar: 'Dejarla como está'
  });
  claveFocoPendiente = 'copiar-compra';
  if (respuesta === 'todo') await vaciarCompra();
  else if (respuesta === 'marcados') await vaciarCompra({ soloMarcados: true });
  programarRepintado();
}

// Recibe el botón de un plato de «Mis platos» y abre (o cierra) su panel de ingredientes.
function alternarPlatoAbierto(boton) {
  const platoId = boton.dataset.platoId;
  estadoHogar.platoAbierto = estadoHogar.platoAbierto === platoId ? null : platoId;
  estadoHogar.quitandoIngredientes = false;
  programarRepintado();
}

// Recibe el botón «Retirar» de un plato y lo retira de «Mis platos» (no se borra).
async function retirarPlatoDesdeBoton(boton) {
  const plato = await store.get(COLECCION_PLATOS, boton.dataset.platoId);
  estadoHogar.platoAbierto = null;
  claveFocoPendiente = 'plato-nombre';
  await cambiarPlatoRetirado(plato.id, true);
  mostrarNotificacion(`«${plato.nombre}» retirado. Los menús pasados lo conservan.`);
}

// Recibe el botón «Recuperar» de un plato retirado y lo devuelve a «Mis platos».
async function recuperarPlatoDesdeBoton(boton) {
  claveFocoPendiente = `plato-${boton.dataset.platoId}`;
  await cambiarPlatoRetirado(boton.dataset.platoId, false);
}

// Recibe el botón «Borrar para siempre» de un plato retirado: lo borra al momento (sin cuadro del navegador) y su fila
// pasa a «Borrado «X» · Deshacer» durante DURACION_DESHACER_PLATO_MS. Los menús pasados y el de hoy conservan su nombre;
// los días que vienen se vacían. Cada fila lleva su propio temporizador, así que se pueden borrar varios a la vez.
async function borrarPlatoDesdeBoton(boton) {
  const plato = await store.get(COLECCION_PLATOS, boton.dataset.platoId);
  if (!plato) return;
  // La fila se apunta antes de borrar: el repintado que provoca el borrado ya debe encontrarla
  const borrado = { nombre: plato.nombre, registro: null, temporizador: null };
  estadoHogar.platosBorrados.set(plato.id, borrado);
  claveFocoPendiente = `deshacer-plato-${plato.id}`;
  borrado.registro = await borrarPlatoParaSiempre(plato.id);
  if (!borrado.registro) {
    estadoHogar.platosBorrados.delete(plato.id);
    return;
  }
  borrado.temporizador = setTimeout(() => caducarDeshacerPlato(plato.id), DURACION_DESHACER_PLATO_MS);
}

// Recibe el id de un plato cuya fila «Borrado» ha caducado: la quita (el borrado ya era firme). Si el foco estaba en
// ella, pasa al siguiente plato retirado o, si no hay, a «Platos retirados» (o al título de «Mis platos» si ya no queda ninguno).
function caducarDeshacerPlato(platoId) {
  const fila = buscar(`[data-fila-retirada="${CSS.escape(platoId)}"]`);
  if (fila && fila.contains(document.activeElement)) {
    const siguiente = fila.nextElementSibling;
    claveFocoPendiente = siguiente ? buscar('[data-clave-foco]', siguiente).dataset.claveFoco
      : (fila.previousElementSibling ? 'platos-retirados' : 'titulo-platos');
  }
  estadoHogar.platosBorrados.delete(platoId);
  if (leerRuta().pagina === 'hogar') pintarPagina();
}

// Recibe el botón «Deshacer» de una fila «Borrado»: devuelve el plato y lo que cambió el borrado, y deja el foco en su
// «Borrar para siempre».
async function deshacerBorradoDesdeFila(boton) {
  const platoId = boton.dataset.platoId;
  const borrado = estadoHogar.platosBorrados.get(platoId);
  if (!borrado || !borrado.registro) return;
  clearTimeout(borrado.temporizador);
  estadoHogar.platosBorrados.delete(platoId);
  claveFocoPendiente = `borrar-plato-${platoId}`;
  await deshacerBorradoDePlato(borrado.registro);
  mostrarNotificacion(`«${borrado.nombre}» ha vuelto a tus platos retirados.`);
}

// Recibe el <summary> de «Platos retirados»; apunta si queda abierto.
function alternarPlatosRetirados(resumen) {
  apuntarSiQuedaAbierto(resumen, estadoHogar.retiradosAbiertos, 'retirados');
}

// Recibe el formulario «Nuevo plato» y lo crea con sus ingredientes (opcionales).
async function enviarNuevoPlato(formulario) {
  const error = buscar('#plato-error');
  try {
    const plato = await crearPlato(formulario.elements.nombre.value, separarPorComas(formulario.elements.ingredientes.value));
    claveFocoPendiente = 'plato-nombre';
    mostrarNotificacion(`«${plato.nombre}» añadido a tus platos.`);
  } catch (problema) {
    error.textContent = problema.message;
    error.hidden = false;
    formulario.elements.nombre.setAttribute('aria-invalid', 'true');
    formulario.elements.nombre.focus();
  }
}

// Partes de Hogar (ver 36-subpestanas.js): lo de cada día, la comida, los platos y el dinero.
const SUBPESTANAS_HOGAR = [
  // Avisos de Tareas: las pendientes del hogar con la fecha ya pasada (las que salen en rojo)
  { id: 'tareas', titulo: 'Tareas', avisos: (datos, hoy) => ordenarPendientes(datos.tasks).filter((tarea) => tarea.categoria === CATEGORIA_HOGAR && estaVencida(tarea, hoy)).length },
  { id: 'menu', titulo: 'Menú y compra' },
  { id: 'platos', titulo: 'Platos' },
  { id: 'balance', titulo: 'Balance' }
];

// Recibe los datos y la subpestaña abierta; devuelve la página Hogar ({ cabecera, acciones, cuerpo }).
async function vistaHogar(datos, id, subpestana) {
  const hoy = obtenerHoy();
  const mesBalance = obtenerMesBalance();
  // La primera vez que se abre el mes actual (o uno futuro) se copian sus gastos fijos
  if (await asegurarFijosDelMes(mesBalance)) datos = await leerDatosParaPintar();
  const tareasHogar = ordenarPendientes(datos.tasks).filter((tarea) => tarea.categoria === CATEGORIA_HOGAR);
  // Cada subpestaña reparte sus bloques (los de DECISIONES.md · Página Hogar); el aviso de revisión va siempre arriba
  const bloquesPorSubpestana = {
    tareas: () => htmlBloqueTareasHogar(tareasHogar, hoy),
    menu: () => `<div class="rejilla">${htmlBloqueMenu(datos, hoy)}${htmlBloqueCompra(datos.compra)}</div>`,
    platos: () => htmlBloqueMisPlatos(datos.platos, datos.compra),
    balance: () => htmlBloqueBalance(datos, mesBalance, hoy)
  };
  return {
    cabecera: '<h1 tabindex="-1" data-clave-foco="titulo-hogar">Hogar</h1><div class="subtitulo">Tareas, menú, compra y balance del mes</div>',
    // Lleva al formulario de movimiento, que está en la subpestaña Balance
    acciones: '<button type="button" class="boton boton-primario" data-accion="ir-a-movimiento">Añadir movimiento</button>',
    cuerpo: htmlAvisoRevisionHogar(datos, hoy) + bloquesPorSubpestana[subpestana]()
  };
}

// Recibe el id de la tarea que desaparece; si se estaba editando aquí, cierra el formulario y lleva el foco al título.
function cerrarEdicionEnHogar(tareaId) {
  if (estadoHogar.tareaEditando !== tareaId) return;
  estadoHogar.tareaEditando = null;
  claveFocoPendiente = 'hogar-titulo';
}

registrarSeccion({
  id: 'hogar', titulo: 'Hogar', orden: 4, vista: vistaHogar, subpestanas: SUBPESTANAS_HOGAR,
  paraHoy: {
    resumen: htmlResumenHogar,
    // Si es la primera vez que se abre el mes, se copian sus gastos fijos (los cuenta el resumen)
    prepararAntesDePintar: () => asegurarFijosDelMes(obtenerMesActual())
  },
  copia: { convertirDesdeVersion: convertirCopiaAntiguaDeHogar },
  enganches: { alQuitarTarea: cerrarEdicionEnHogar }
});
registrarAcciones({
  // Tareas del hogar
  'editar-tarea': empezarEditarTarea,
  'cancelar-editar-tarea': () => cancelarEditarTarea(),
  // Menú y platos
  'semana-anterior': () => moverSemanaMenu(-1),
  'semana-siguiente': () => moverSemanaMenu(1),
  'semana-actual': () => volverASemanaActual(),
  'cancelar-plato-otro': () => cancelarPlatoOtro(),
  'ver-ingredientes': alternarIngredientesHueco,
  'ingrediente-a-compra': anadirIngredienteACompra,
  'quitar-ingrediente': quitarIngredienteDesdeBoton,
  'alternar-quitar-ingredientes': alternarQuitarIngredientes,
  'plato-nuevo-anadir': (boton) => decidirPlatoNuevoDesdeBoton(boton, 'anadir'),
  'plato-nuevo-descartar': (boton) => decidirPlatoNuevoDesdeBoton(boton, 'descartar'),
  'copiar-semana-pasada': () => copiarSemanaPasadaDesdeBoton(),
  'limpiar-semana': () => limpiarSemanaDesdeBoton(),
  'abrir-plato': alternarPlatoAbierto,
  'retirar-plato': retirarPlatoDesdeBoton,
  'recuperar-plato': recuperarPlatoDesdeBoton,
  'borrar-plato': borrarPlatoDesdeBoton,
  'deshacer-borrar-plato': deshacerBorradoDesdeFila,
  'alternar-platos-retirados': alternarPlatosRetirados,
  // Compra
  'quitar-compra': quitarArticuloDesdeBoton,
  'copiar-compra': () => copiarListaCompra(),
  'copia-manual-hecha': () => preguntarQueHacerTrasCopiar()
});
registrarFormularios({
  'form-tarea-hogar': enviarTareaHogar,
  'editar-tarea': guardarEdicionTarea,
  'plato-otro': guardarPlatoOtro,
  'ingrediente-plato': guardarIngredienteNuevo,
  'form-compra': enviarArticuloCompra,
  'form-nuevo-plato': enviarNuevoPlato
});
registrarCambio('select[data-hueco]', alCambiarPlatoDelMenu);
registrarCambio('input[data-compra-id]', (casilla) => alternarArticuloCompra(casilla.dataset.compraId));
