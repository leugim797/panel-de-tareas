/* =====================================================================
   CAJÓN DERECHO (en móvil, hoja inferior)
   ===================================================================== */
const consultaMovil = window.matchMedia(CONSULTA_MOVIL);

// Devuelve true si la pantalla tiene ancho de móvil.
function esMovil() {
  return consultaMovil.matches;
}

// Abre (true) o cierra (false) el cajón. Con moverFoco lleva el foco al cajón o al botón que lo abre.
function mostrarCajon(abierto, { moverFoco = true } = {}) {
  if (!abierto && notaEnClasificacion) cancelarClasificacion({ moverFoco: false });
  buscar('#cajon').hidden = !abierto;
  buscar('#pestana-cajon').hidden = abierto;
  // Con el cajón cerrado, el contenido reserva a la derecha el sitio de la pestaña (ver CSS)
  buscar('.disposicion').classList.toggle('cajon-cerrado', !abierto);
  buscar('#pestana-cajon').setAttribute('aria-expanded', String(abierto));
  buscar('#abrir-hoja').setAttribute('aria-expanded', String(abierto));
  buscar('#fondo-hoja').hidden = !(abierto && esMovil());
  if (!moverFoco) return;
  if (abierto) buscar('#cajon-titulo').focus();
  else (esMovil() ? buscar('#abrir-hoja') : buscar('#pestana-cajon')).focus();
}

// Recibe una página y su subpestaña abierta (o null); deja el cajón como le toca: abierto en Hoy (en PC), cerrado en el
// resto y en móvil, y cerrado en las subpestañas que lo piden (cajonCerrado: true). Es solo la posición de entrada:
// no se guarda como preferencia, así que al volver a otra parte de Hoy el cajón se abre de nuevo.
function colocarCajonSegunPagina(pagina, subpestana = null) {
  const subpestanaPideCerrado = Boolean(PAGINAS[pagina].subpestanas?.find((parte) => parte.id === subpestana)?.cajonCerrado);
  mostrarCajon(PAGINAS[pagina].cajonAbierto && !esMovil() && !subpestanaPideCerrado, { moverFoco: false });
}

// Abre el cajón con el foco en el título de «Nueva tarea» (lo usa el botón «Añadir tarea» de Hoy).
// Recibe opcionalmente un título para dejarlo escrito (al clasificar una nota de la bandeja).
function abrirFormularioNuevaTarea({ titulo = null } = {}) {
  mostrarCajon(true, { moverFoco: false });
  const campoTitulo = buscar('#nueva-titulo');
  if (titulo !== null) campoTitulo.value = titulo;
  campoTitulo.focus();
  campoTitulo.scrollIntoView({ block: 'center' });
}

/* ----- Cajón: lista de pendientes ----- */

// Recibe una tarea y la fecha de hoy; devuelve el HTML de su fila con casilla para marcarla hecha.
// Toda la fila es la etiqueta de la casilla: así el objetivo táctil es grande y el lector de
// pantalla lee título, fecha y categoría al llegar a la casilla.
// Con { editable: true } añade el botón «Editar» (en la página Hogar) y con { quitable: true }, «Borrar» o
// «Descartar» (en el cajón y en Hogar; ver 35-borrar-y-descartar.js). Hoy añade lo suyo a «Para hoy» con
// detalleExtra y accionesExtra (HTML ya escapado) y, con hecha: true, enseña la tarea marcada y sin posibilidad de
// cambiarla (en lugar de su fecha sale «Hecha»).
// Si es un elemento de una sección (un paso de proyecto…), lleva su casilla y su chip (ver «Elementos de las
// secciones» en 07-tareas.js) y no se borra aquí.
function htmlFilaTarea(tarea, hoy, { editable = false, quitable = false, hecha = false, detalleExtra = '', accionesExtra = '' } = {}) {
  const fecha = describirFechaTarea(tarea.fecha, hoy);
  // Por confirmar: no es «vencida» ni se marca aquí; se responde en Hoy (ver estaPorConfirmar en 07-tareas.js)
  const porConfirmar = estaPorConfirmar(tarea, hoy);
  const htmlFecha = hecha
    ? `<span class="fecha-hecha">${ICONO_HECHO}Hecha</span>`
    : porConfirmar
    ? `<span class="fecha-tarea">${escaparHTML(formatearFechaCorta(tarea.fecha))}</span><span class="fecha-atencion">${ICONO_AVISO}Por confirmar</span>`
    : fecha.vencida
    ? `<span class="fecha-vencida">${ICONO_AVISO}${escaparHTML(fecha.texto)}</span>`
    : `<span class="${tarea.fecha ? 'fecha-tarea' : ''}">${escaparHTML(fecha.texto)}</span>`;
  const htmlRepeticion = tarea.repetir ? `<span>${escaparHTML(describirRepeticion(tarea.repetir))}</span>` : '';
  const botonEditar = editable
    ? `<button type="button" class="boton" data-accion="editar-tarea" data-tarea-editar="${escaparHTML(tarea.id)}"
        data-clave-foco="editar-${escaparHTML(tarea.id)}" aria-label="Editar «${escaparHTML(tarea.titulo)}»">Editar</button>`
    : '';
  const botonQuitar = quitable && !tarea.casilla ? htmlBotonBorrarODescartar(tarea) : '';
  const conAcciones = Boolean(botonEditar || botonQuitar || accionesExtra);
  return `
    <li class="fila-tarea${conAcciones ? ' con-acciones' : ''}${hecha ? ' fila-hecha' : ''}">
      <${porConfirmar ? 'div' : 'label'} class="casilla">
        ${porConfirmar ? '' : `<input type="checkbox" ${tarea.casilla ? `${tarea.casilla.atributo}="${escaparHTML(tarea.casilla.valor)}"` : `data-tarea-id="${escaparHTML(tarea.id)}"`}${hecha ? ' checked disabled' : ''}>`}
        <span>
          <span class="fila-tarea-titulo">${escaparHTML(tarea.titulo)}</span>
          <span class="fila-tarea-detalles">
            ${htmlFecha}
            <span class="chip">${escaparHTML(tarea.etiqueta || nombreCategoria(tarea.categoria))}</span>
            ${htmlRepeticion}${detalleExtra}
          </span>
        </span>
      </${porConfirmar ? 'div' : 'label'}>
      ${conAcciones ? `<div class="acciones-fila">${botonEditar}${botonQuitar}${accionesExtra}</div>` : ''}
    </li>`;
}

/* ----- Conservar el foco al repintar -----
   Repintar con innerHTML crea elementos nuevos y el foco se perdería (problema para
   quien usa teclado o lector de pantalla). Antes de repintar se apunta qué tenía el foco
   y después se devuelve al elemento equivalente. */

// Recibe un contenedor y devuelve cómo encontrar después el elemento que tiene el foco, o null.
// - Si el elemento tiene data-clave-foco, se recuerda esa clave.
// - Si es una casilla de una lista de tareas (data-lista), se recuerda su posición en la lista.
function recordarFoco(contenedor) {
  const activo = document.activeElement;
  if (!activo || !contenedor.contains(activo)) return null;
  if (activo.dataset.claveFoco) return { clave: activo.dataset.claveFoco };
  const lista = activo.closest('[data-lista]');
  const posicion = lista ? buscarTodos('input', lista).indexOf(activo) : -1;
  if (posicion >= 0) return { lista: lista.dataset.lista, posicion };
  return null;
}

// Recibe el contenedor y lo que devolvió recordarFoco; vuelve a poner el foco donde corresponde.
// Con desplazar = false el foco vuelve sin mover la página (para repintados por cambios de datos).
// Devuelve false si el destino existe pero está desactivado (un botón de leer mientras dura la lectura): un botón
// desactivado no puede recibir el foco, así que hay que volver a intentarlo cuando se active (ver pintarPagina).
function restaurarFoco(contenedor, recuerdo, { desplazar = true } = {}) {
  if (!recuerdo) return true;
  if (recuerdo.clave) {
    // CSS.escape protege la clave por si tiene caracteres especiales para un selector
    const elemento = buscar(`[data-clave-foco="${CSS.escape(recuerdo.clave)}"]`, contenedor);
    if (elemento && elemento.disabled) return false;
    abrirTarjetaQueContiene(elemento);  // Si está en una tarjeta plegada, se abre (37-tarjetas-plegables.js)
    if (elemento && elemento !== document.activeElement) elemento.focus({ preventScroll: !desplazar });
    return true;
  }
  const lista = buscar(`[data-lista="${recuerdo.lista}"]`, contenedor);
  if (lista) enfocarCasillaCercana(lista, recuerdo.posicion, { desplazar });
  return true;
}

// Recibe una lista y una posición; pone el foco en la casilla de esa posición
// (al marcar una tarea, la siguiente ocupa su sitio), en la última si ya no hay tantas,
// o en el título de su sección si la lista se ha quedado vacía.
function enfocarCasillaCercana(lista, posicion, { desplazar = true } = {}) {
  const casillas = buscarTodos('input:not(:disabled)', lista);  // Una casilla ya marcada y bloqueada (Para hoy) no recibe el foco
  if (casillas.length > 0) {
    casillas[Math.min(posicion, casillas.length - 1)].focus({ preventScroll: !desplazar });
    return;
  }
  const titulo = buscar('h2, h3', lista.closest('section'));
  if (!titulo) return;
  titulo.setAttribute('tabindex', '-1');
  titulo.focus({ preventScroll: !desplazar });
}

/* ----- Cajón: calendario y filtros ----- */

// Lo que el usuario ha elegido en el cajón (no se guarda: al recargar vuelve a empezar)
const estadoCajon = {
  mesVisible: null,               // «AAAA-MM»; null = el mes de hoy
  filtro: FILTRO_INICIAL,
  diaElegido: null                // «AAAA-MM-DD» si se ha pulsado un día del calendario
};

// Devuelve el mes que enseña el calendario («AAAA-MM»).
function obtenerMesVisible() {
  return estadoCajon.mesVisible || obtenerHoy().slice(0, 7);
}

// Recibe el resumen de un día ({ examenes, otras } o nada) y devuelve un texto como «1 examen y 2 tareas».
function describirResumenDia(resumen) {
  if (!resumen) return 'sin tareas';
  const partes = [];
  if (resumen.examenes) partes.push(`${resumen.examenes} ${resumen.examenes === 1 ? 'examen' : 'exámenes'}`);
  if (resumen.otras) partes.push(`${resumen.otras} ${resumen.otras === 1 ? 'tarea' : 'tareas'}`);
  return partes.join(' y ');
}

// Recibe una fecha, la de hoy y el resumen de ese día; devuelve el botón del día en el calendario.
function htmlDiaCalendario(fecha, hoy, resumen) {
  const esHoy = fecha === hoy;
  const etiqueta = `${formatearFechaLarga(fecha)}${esHoy ? ', hoy' : ''}: ${describirResumenDia(resumen)}`;
  const senales = [
    resumen && resumen.examenes ? '<span class="senal senal-examen"></span>' : '',
    resumen && resumen.otras ? '<span class="senal senal-fecha"></span>' : ''
  ].join('');
  return `
    <button type="button" class="dia-calendario${esHoy ? ' es-hoy' : ''}" data-accion="elegir-dia" data-dia="${fecha}"
      data-clave-foco="dia-${fecha}" aria-pressed="${estadoCajon.diaElegido === fecha}" aria-label="${escaparHTML(etiqueta)}">
      <span aria-hidden="true">${Number(fecha.slice(8, 10))}</span>
      <span class="senales-dia" aria-hidden="true">${senales}</span>
    </button>`;
}

// Recibe las tareas pendientes y pinta el calendario del mes visible.
function pintarCalendario(pendientes) {
  const mes = obtenerMesVisible();
  const hoy = obtenerHoy();
  const resumenPorDia = resumirPendientesPorDia(pendientes);
  buscar('#titulo-calendario').textContent = formatearMes(mes);
  buscar('#calendario-dias').innerHTML = calcularSemanasDelMes(mes).map((semana) =>
    `<tr>${semana.map((fecha) =>
      `<td>${fecha ? htmlDiaCalendario(fecha, hoy, resumenPorDia[fecha]) : ''}</td>`).join('')}</tr>`
  ).join('');
}

// Pinta los botones de filtro (marcando el elegido) y el aviso de «día elegido» con «Quitar filtro».
function pintarFiltros() {
  buscarTodos('#filtros-pendientes [data-filtro]').forEach((boton) => {
    const elegido = !estadoCajon.diaElegido && boton.dataset.filtro === estadoCajon.filtro;
    boton.setAttribute('aria-pressed', String(elegido));
  });
  buscar('#filtro-dia').hidden = !estadoCajon.diaElegido;
  if (estadoCajon.diaElegido) {
    buscar('#texto-filtro-dia').textContent = `Solo el ${formatearFechaCorta(estadoCajon.diaElegido)}`;
  }
}

// Recibe las tareas pendientes y pinta la lista del cajón con el filtro elegido.
function pintarListaPendientes(pendientes) {
  const hoy = obtenerHoy();
  const visibles = filtrarPendientes(pendientes, estadoCajon.filtro, estadoCajon.diaElegido);
  buscar('#numero-pendientes').textContent = visibles.length;
  buscar('#lista-pendientes').innerHTML = visibles.length
    ? visibles.map((tarea) => htmlFilaTarea(tarea, hoy, { quitable: true })).join('')
    : '<li class="lista-vacia">No hay nada pendiente aquí.</li>';
}

// Pinta todo lo que cambia en el cajón (calendario, filtros y lista) sin perder el foco.
async function pintarCajon() {
  const cajon = buscar('#cajon');
  const recuerdo = recordarFoco(cajon);
  const pendientes = ordenarPendientes(await leerTareasYPasos());
  pintarCalendario(pendientes);
  pintarFiltros();
  pintarListaPendientes(pendientes);
  // El cajón se repinta con cada cambio de datos: el foco vuelve sin mover la página (I-02)
  restaurarFoco(cajon, recuerdo, { desplazar: false });
}

/* ----- Fundido del panel lateral ----- */
// El panel no enseña su barra de desplazamiento: un fundido arriba o abajo avisa de que queda contenido.
const MARGEN_FUNDIDO_PX = 1;  // Holgura para los redondeos del navegador al comparar posiciones

// Pone (o quita) data-mas-arriba y data-mas-abajo en el cajón según se pueda desplazar hacia cada lado.
function actualizarFundidoCajon() {
  const cajon = buscar('#cajon');
  const queda = cajon.scrollHeight - cajon.clientHeight - cajon.scrollTop;
  cajon.toggleAttribute('data-mas-arriba', cajon.scrollTop > MARGEN_FUNDIDO_PX);
  cajon.toggleAttribute('data-mas-abajo', queda > MARGEN_FUNDIDO_PX);
}

// Vuelve a mirar el fundido al desplazar el cajón y cuando cambia el alto del cajón o de alguna de sus secciones
// (nuevas tareas, otro mes, el formulario abierto, el tamaño del texto…).
function vigilarFundidoCajon() {
  const cajon = buscar('#cajon');
  cajon.addEventListener('scroll', actualizarFundidoCajon, { passive: true });
  const observador = new ResizeObserver(actualizarFundidoCajon);
  [cajon, ...cajon.children].forEach((elemento) => observador.observe(elemento));
  actualizarFundidoCajon();
}

// Crea los botones fijos del cajón a partir de las constantes (cabecera del calendario y filtros).
function prepararCalendarioYFiltros() {
  buscar('#calendario-dias-semana').innerHTML = LETRAS_DIAS_SEMANA.map((letra, indice) =>
    `<th scope="col"><abbr title="${NOMBRES_DIAS_SEMANA[indice]}">${letra}</abbr></th>`).join('');
  buscar('#filtros-pendientes').innerHTML = FILTROS_PENDIENTES.map((filtro) =>
    `<button type="button" class="boton-filtro" data-accion="filtrar-pendientes" data-filtro="${filtro.id}"
      data-clave-foco="filtro-${filtro.id}" aria-pressed="false">${escaparHTML(filtro.nombre)}</button>`).join('');
}

// Recibe cuántos meses moverse (-1 o +1) y cambia el mes del calendario.
function moverMesCalendario(meses) {
  estadoCajon.mesVisible = sumarMesesAMes(obtenerMesVisible(), meses);
  pintarCajon();
}

// Atajo ← / →: cambia de mes y deja el foco en la flecha usada (el día enfocado puede no existir en el mes nuevo).
function pasarMesConTeclado(meses) {
  moverMesCalendario(meses);
  buscar(`[data-accion="${meses < 0 ? 'mes-anterior' : 'mes-siguiente'}"]`).focus();
}
registrarAtajoPeriodo('#calendario-cajon', () => pasarMesConTeclado(-1), () => pasarMesConTeclado(1));

// Vuelve el calendario al mes de hoy.
function volverAlMesActual() {
  estadoCajon.mesVisible = null;
  pintarCajon();
}

// Recibe el botón de filtro pulsado y aplica su filtro (quita el filtro por día, si lo había).
function elegirFiltroPendientes(boton) {
  estadoCajon.filtro = boton.dataset.filtro;
  estadoCajon.diaElegido = null;
  pintarCajon();
}

// Recibe el botón de un día: muestra solo los pendientes de ese día (o quita el filtro si ya estaba elegido).
function elegirDiaCalendario(boton) {
  const dia = boton.dataset.dia;
  estadoCajon.diaElegido = estadoCajon.diaElegido === dia ? null : dia;
  pintarCajon();
}

// Quita el filtro por día y vuelve al filtro de botones que hubiera.
function quitarFiltroDia() {
  estadoCajon.diaElegido = null;
  pintarCajon();
  buscar(`[data-clave-foco="filtro-${estadoCajon.filtro}"]`).focus();
}

// Recibe la casilla marcada: marca su tarea como hecha y ofrece «Deshacer».
async function alMarcarCasillaTarea(casilla) {
  const tarea = await store.get(COLECCION_TAREAS, casilla.dataset.tareaId);
  const registro = await marcarTareaHecha(casilla.dataset.tareaId);
  if (!registro) return;
  const tareaActualizada = await store.get(COLECCION_TAREAS, registro.tareaId);
  const texto = tarea.repetir
    ? `«${tarea.titulo}» hecha. Vuelve el ${formatearFechaCorta(tareaActualizada.fecha)}.`
    : `«${tarea.titulo}» hecha.`;
  mostrarNotificacion(texto, {
    texto: 'Deshacer',
    alPulsar: async () => {
      await deshacerTareaHecha(registro);
      mostrarNotificacion(`«${tarea.titulo}» vuelve a estar pendiente.`);
    }
  });
}

registrarAcciones({
  'nueva-tarea': () => abrirFormularioNuevaTarea(),
  'mes-anterior': () => moverMesCalendario(-1),
  'mes-siguiente': () => moverMesCalendario(1),
  'mes-actual': () => volverAlMesActual(),
  'filtrar-pendientes': elegirFiltroPendientes,
  'elegir-dia': elegirDiaCalendario,
  'quitar-filtro-dia': () => quitarFiltroDia()
});
// Casilla de una tarea (en el cajón, en Hoy o en Hogar): marcarla la da por hecha
registrarCambio('input[data-tarea-id]', (casilla) => {
  if (casilla.checked) alMarcarCasillaTarea(casilla);
});
