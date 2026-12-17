/* =====================================================================
   REPINTADO
   Cargar el ejemplo hace cientos de cambios seguidos; en vez de repintar
   en cada uno, se pide un repintado para el próximo fotograma
   (requestAnimationFrame) y los demás avisos se ignoran hasta entonces.
   ===================================================================== */
let repintadoProgramado = false;

// Programa un repintado de cabecera y página (solo uno, aunque se llame muchas veces seguidas).
function programarRepintado() {
  if (repintadoProgramado) return;
  repintadoProgramado = true;
  requestAnimationFrame(async () => {
    repintadoProgramado = false;
    await Promise.all([pintarCabecera(), pintarPagina(), pintarCajon()]);
  });
}

/* =====================================================================
   EVENTOS Y ARRANQUE
   Se escucha en document (delegación de eventos) porque el contenido se
   vuelve a pintar y los botones se crean de nuevo cada vez. Qué hace cada
   botón, formulario o casilla lo registra cada fichero (ver 05-utilidades-interfaz.js).
   ===================================================================== */

// Recibe el elemento pulsado y cierra los menús desplegables que deban cerrarse.
function cerrarMenusSegunClic(elementoPulsado) {
  cerrarMenuMasSegunClic(elementoPulsado);
  // Elegir una opción (botón o enlace) cierra su menú
  const opcion = elementoPulsado.closest('.desplegable-panel a, .desplegable-panel [data-accion]');
  if (opcion) opcion.closest('details').removeAttribute('open');
  // Pulsar fuera de un menú abierto también lo cierra
  buscarTodos('details.desplegable[open]').forEach((menu) => {
    if (!menu.contains(elementoPulsado)) menu.removeAttribute('open');
  });
}

document.addEventListener('click', (evento) => {
  cerrarMenusSegunClic(evento.target);
  const boton = evento.target.closest('[data-accion]');
  if (!boton) return;
  const accion = ACCIONES[boton.dataset.accion];
  if (accion) accion(boton);
  else console.error(`No hay ninguna acción registrada para «${boton.dataset.accion}».`);
});

document.addEventListener('keydown', (evento) => {
  // Las teclas registradas con registrarTecla (por ejemplo, las flechas entre las columnas de una gráfica)
  // Si alguna la atiende (lo dice con preventDefault), lo de abajo no se hace con esa misma tecla
  const yaAtendida = evento.defaultPrevented;
  for (const { selector, alPulsar } of TECLAS) {
    if (evento.target.matches && evento.target.matches(selector)) alPulsar(evento.target, evento);
  }
  if (!yaAtendida && evento.defaultPrevented) return;
  // Un <textarea> con data-enter-envia envía su formulario con Intro; Mayús+Intro sigue haciendo un salto de línea.
  // isComposing: mientras se escribe con un método de entrada (acentos, otros alfabetos), Intro es de ese método
  if (evento.key === 'Enter' && !evento.shiftKey && !evento.isComposing && evento.target.matches
    && evento.target.matches('textarea[data-enter-envia]') && evento.target.form) {
    evento.preventDefault();
    evento.target.form.requestSubmit();
    return;
  }
  if (evento.key !== 'Escape') return;
  // Un campo con data-accion-escape hace esa acción con Escape (por ejemplo, «Ahora no» en la línea del diario)
  const conEscape = evento.target.closest && evento.target.closest('[data-accion-escape]');
  if (conEscape && ACCIONES[conEscape.dataset.accionEscape]) {
    // Sin preventDefault, si la acción abre un diálogo en esta misma pulsación (con los datos en memoria, todo va en
    // la misma tarea), el navegador lo cerraría enseguida con este mismo Escape
    evento.preventDefault();
    ACCIONES[conEscape.dataset.accionEscape](conEscape);
    return;
  }
  const menuAbierto = buscar('details.desplegable[open]');
  if (menuMasAbierto()) {
    mostrarMenuMas(false);
    buscar('#boton-mas').focus();
  } else if (menuAbierto) {
    menuAbierto.removeAttribute('open');
    buscar('summary', menuAbierto).focus();
  } else if (!buscar('#cajon').hidden && !buscar('#dialogo').open && (esMovil() || buscar('#cajon').contains(document.activeElement))) {
    // En escritorio el cajón es un panel fijo: Escape solo lo cierra si el foco está dentro, para no quitarlo sin querer
    mostrarCajon(false);
  }
});

document.addEventListener('submit', (evento) => {
  // Los formularios que se repiten en la página (uno por fila) se identifican por data-formulario
  const gestionar = FORMULARIOS[evento.target.dataset.formulario || evento.target.id];
  if (!gestionar) return;
  evento.preventDefault();  // Sin esto el navegador recargaría la página
  gestionar(evento.target);
});

// Con cada letra escrita (o borrada) en un campo registrado con registrarEntrada
document.addEventListener('input', (evento) => {
  for (const { selector, alEscribir } of ENTRADAS) {
    if (evento.target.matches(selector)) alEscribir(evento.target);
  }
});

// Un <details> que se cierra cierra los de dentro (37-tarjetas-plegables.js). El evento toggle no sube por la
// página como un clic: se escucha en la fase de captura (el true del final), que sí pasa por document.
document.addEventListener('toggle', alCambiarDesplegable, true);

document.addEventListener('change', (evento) => {
  const elemento = evento.target;
  for (const { selector, alCambiar } of CAMBIOS) {
    if (elemento.matches(selector)) alCambiar(elemento);
  }
  // En los formularios de tareas y movimientos, unos campos aparecen o desaparecen según otros
  if (elemento.form) actualizarCamposFormulario(elemento.form);
});

// «Sincronizar ahora»: con conector lee solo; sin él, lleva a Estudios para pegar o subir los datos
buscar('#boton-sincronizar').addEventListener('click', () => sincronizarSecciones());

buscar('#pestana-cajon').addEventListener('click', () => mostrarCajon(true));
buscar('#abrir-hoja').addEventListener('click', () => mostrarCajon(true));
buscar('#cerrar-cajon').addEventListener('click', () => mostrarCajon(false));
buscar('#fondo-hoja').addEventListener('click', () => mostrarCajon(false));
// Al cruzar el ancho de móvil (girar la pantalla, cambiar el tamaño), el cajón vuelve a su estado por defecto
consultaMovil.addEventListener('change', () => {
  const { pagina, id } = leerRuta();
  colocarCajonSegunPagina(pagina, subpestanaActivaDeLaPagina(pagina, id));
});

window.addEventListener('hashchange', programarRepintado);
store.onChange(programarRepintado);

pintarMenuSecciones();  // Antes de medir las barras: el menú de páginas es parte de ellas
vigilarPartesFijas();
vigilarFundidoCajon();
prepararFormularioNuevaTarea();
prepararCalendarioYFiltros();
// Antes de pintar nada, los datos antiguos de este navegador pasan al formato actual
migrarDatosGuardados().then(programarRepintado);
