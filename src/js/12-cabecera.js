/* =====================================================================
   NAVEGACIÓN: barra lateral (PC) o barras superior e inferior (móvil), con el estado de la copia,
   de las fuentes y el contador. Los enlaces (Aula virtual…) se editan y se abren en Ajustes (17-pagina-ajustes.js).
   ===================================================================== */

// Recibe cuántos días han pasado (o null si nunca) y devuelve «nunca», «hoy», «ayer» o «hace N días».
// Se usa para la última copia y para la última actividad de un proyecto.
function describirHaceCuanto(dias) {
  if (dias === null) return 'nunca';
  if (dias <= 0) return 'hoy';
  if (dias === 1) return 'ayer';
  return `hace ${dias} días`;
}

// Recibe la fecha de la última copia y pinta el texto y el botón (naranja con aviso si toca hacer copia).
function pintarEstadoCopia(ultimaCopia) {
  const dias = ultimaCopia ? contarDiasEntre(ultimaCopia, obtenerHoy()) : null;
  const antiguedad = describirHaceCuanto(dias);
  // «A partir de» N días, como las fuentes (DECISIONES.md · Ajustes: paso 5d)
  const necesitaCopia = dias === null || dias >= valorAjuste('diasAvisoCopia');

  const texto = buscar('#texto-copia');
  if (necesitaCopia) texto.innerHTML = `<span class="aviso-copia">${ICONO_AVISO}Última copia: ${antiguedad}</span>`;
  else texto.textContent = `Última copia: ${antiguedad}`;
  // En móvil el botón es solo un icono: el mismo aviso va dentro de su panel
  const textoPanel = buscar('#texto-copia-panel');
  textoPanel.textContent = `Última copia: ${antiguedad}`;
  textoPanel.classList.toggle('necesita-copia-texto', necesitaCopia);

  const botonCopia = buscar('#menu-copia summary');
  botonCopia.setAttribute('aria-label', `Copia de seguridad. Última copia: ${antiguedad}`);
  botonCopia.title = `Copia de seguridad · última copia: ${antiguedad}`;
  botonCopia.classList.toggle('necesita-copia', necesitaCopia);
}

// Pinta si el Excel está conectado (punto, texto accesible y estado del botón de sincronizar).
async function pintarEstadoFuentes() {
  const estado = await fuentes.estado();
  const conectado = estado.excel.disponible;
  const texto = conectado ? 'Excel conectado' : 'Excel sin conectar';
  buscar('#texto-sync').textContent = texto;
  buscar('#estado-sync').title = texto;
  buscar('#punto-sync').classList.toggle('punto-azul', conectado);
  buscar('#boton-sincronizar').setAttribute('aria-disabled', String(!conectado));
}

// Pinta el número de tareas sin hacer en la pestaña del cajón (PC) y en el botón del cajón de la barra superior (móvil).
async function pintarContadorPendientes() {
  // Cuentan también los pasos de proyectos con fecha
  const pendientes = (await leerTareasYPasos()).filter((tarea) => !tarea.hecha).length;
  buscarTodos('[data-contador-pendientes]').forEach((contador) => {
    contador.textContent = pendientes;
    contador.hidden = pendientes === 0;
    contador.setAttribute('aria-label', `${pendientes} pendientes`);
  });
}

// Sangría de los enlaces del menú: la misma que tenían escritos a mano en pagina.html, para que el HTML no cambie
const SANGRIA_MENU = '\n    ';
const SANGRIA_FIN_MENU = '\n  ';

// Rellena el menú de páginas con un enlace por sección, en el orden en que se registraron (registrarSeccion). Se pinta
// una vez, al arrancar: las secciones no cambian mientras la página está abierta. El texto va en su <span> para que el
// CSS le ponga el «> » del tema Informático delante sin tocar el punto de color.
function pintarMenuSecciones() {
  const enlaces = seccionesEnOrden().map((seccion) =>
    `<a href="#${seccion.id}" data-pagina="${seccion.id}"><span class="texto-pagina">${escaparHTML(seccion.titulo)}</span></a>`);
  buscar('.menu-principal').innerHTML = `${SANGRIA_MENU}${enlaces.join(SANGRIA_MENU)}${SANGRIA_FIN_MENU}`;
}

/* ----- «Más» (móvil): Ajustes y tamaño del texto -----
   En PC están siempre a la vista en la barra lateral; en móvil se esconden tras el botón «Más» de la barra superior. */
const CLASE_MAS_ABIERTO = 'mas-abierto';

// Devuelve true si el panel «Más» está abierto (solo se abre en móvil).
function menuMasAbierto() {
  return buscar('.cabecera').classList.contains(CLASE_MAS_ABIERTO);
}

// Recibe true/false y abre o cierra el panel «Más», con su botón al día para lectores de pantalla.
function mostrarMenuMas(abierto) {
  buscar('.cabecera').classList.toggle(CLASE_MAS_ABIERTO, abierto);
  buscar('#boton-mas').setAttribute('aria-expanded', String(abierto));
}

// Recibe el elemento pulsado y cierra «Más» si se pulsó fuera, o en el enlace a Ajustes. A− y A+ lo dejan abierto
// para poder pulsarlos varias veces.
function cerrarMenuMasSegunClic(elementoPulsado) {
  if (!menuMasAbierto()) return;
  const estaDentro = elementoPulsado.closest('#panel-mas, #boton-mas');
  if (!estaDentro || elementoPulsado.closest('#panel-mas a')) mostrarMenuMas(false);
}

registrarAcciones({ 'alternar-mas': () => mostrarMenuMas(!menuMasAbierto()) });

/* ----- Altos de las partes fijas (barra superior y barra inferior del móvil) -----
   El CSS necesita saber cuánto miden para que el cajón ocupe lo que queda de pantalla y para que lo
   enfocado no quede tapado (scroll-padding). No se escriben a mano porque cambian con el tamaño del
   texto y con el ancho. Se miden de verdad y se guardan en variables CSS; ResizeObserver avisa cada vez que
   uno de ellos cambia de tamaño. En PC la barra lateral no tapa nada por arriba ni por abajo: los dos valen 0. */

// Mide la barra superior y la inferior (solo en móvil) y deja sus altos en --alto-cabecera-fija y --alto-barra-inferior.
function medirPartesFijas() {
  const raiz = document.documentElement.style;
  raiz.setProperty('--alto-cabecera-fija', `${esMovil() ? buscar('.cabecera').offsetHeight : 0}px`);
  raiz.setProperty('--alto-barra-inferior', `${esMovil() ? buscar('.menu-principal').offsetHeight : 0}px`);
}

// Vuelve a medir cuando cambia el tamaño de la barra superior o de la inferior; al cruzar el ancho de móvil, cierra «Más».
function vigilarPartesFijas() {
  const observador = new ResizeObserver(medirPartesFijas);
  ['.cabecera', '.menu-principal'].forEach((selector) => observador.observe(buscar(selector)));
  consultaMovil.addEventListener('change', () => { mostrarMenuMas(false); medirPartesFijas(); });
  medirPartesFijas();
}

// Pinta todas las partes de la navegación que dependen de los datos.
async function pintarCabecera() {
  const { ultimaCopia } = await leerAjustes();
  pintarEstadoCopia(ultimaCopia);
  await pintarEstadoFuentes();
  await pintarContadorPendientes();
}

