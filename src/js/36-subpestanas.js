/* =====================================================================
   SUBPESTAÑAS
   Componente común de las páginas que se dividen en partes (Ajustes y, las secciones que lo declaren con
   `subpestanas` en registrarSeccion). El núcleo pinta la barra (role="tablist") y envuelve el cuerpo de la vista en
   un role="tabpanel"; la vista solo pinta el contenido de la subpestaña activa, que recibe como tercer argumento.

   Ruta: #pagina/subpestana (p. ej. #ajustes/hogar). Sin subpestaña en la ruta, se abre la última elegida en este
   dispositivo o, si no hay ninguna válida, la primera. Lo elegido se guarda con guardarPreferenciaDeDispositivo
   (clave «panel-dispositivo:subpestana:<pagina>»): como el tamaño del texto, nunca en el Store ni en la copia.
   ===================================================================== */

const PREFERENCIA_SUBPESTANA = 'subpestana:';
const ID_PANEL_SUBPESTANA = 'panel-subpestana';
const TECLAS_SUBPESTANAS = ['ArrowLeft', 'ArrowRight', 'Home', 'End'];

/* ----- Datos ----- */

// Recibe una página; devuelve sus subpestañas [{ id, titulo }] o null si no se divide en partes.
function subpestanasDeLaPagina(pagina) {
  return PAGINAS[pagina]?.subpestanas || null;
}

// Recibe la página y el id de la ruta; devuelve la subpestaña que se abre (la de la ruta, si existe; si no, la recordada
// en este dispositivo; si no, la primera) o null si la página no tiene subpestañas. Si la página declara `detalle` y el id
// no es una subpestaña, es una vista de detalle (#proyectos/<id>): null, sin barra y sin tocar lo recordado.
function subpestanaActivaDeLaPagina(pagina, id) {
  const subpestanas = subpestanasDeLaPagina(pagina);
  if (!subpestanas) return null;
  const existe = (candidata) => subpestanas.some((subpestana) => subpestana.id === candidata);
  if (existe(id)) return id;
  if (id && PAGINAS[pagina].detalle) return null;
  const recordada = leerPreferenciaDeDispositivo(`${PREFERENCIA_SUBPESTANA}${pagina}`);
  return existe(recordada) ? recordada : subpestanas[0].id;
}

// Recibe la página y la subpestaña abierta; la recuerda en este dispositivo (solo si cambia).
function recordarSubpestana(pagina, subpestana) {
  const nombre = `${PREFERENCIA_SUBPESTANA}${pagina}`;
  if (leerPreferenciaDeDispositivo(nombre) !== subpestana) guardarPreferenciaDeDispositivo(nombre, subpestana);
}

/* ----- Interfaz ----- */

// Recibe la página, los datos y hoy; devuelve { idSubpestana: N } con lo que pide atención en cada parte (solo las que
// declaran `avisos`). Un número que no es un entero positivo cuenta como 0.
function contarAvisosDeSubpestanas(pagina, datos, hoy) {
  const avisos = {};
  for (const subpestana of subpestanasDeLaPagina(pagina) || []) {
    const cuantos = subpestana.avisos ? subpestana.avisos(datos, hoy) : 0;
    avisos[subpestana.id] = Number.isInteger(cuantos) && cuantos > 0 ? cuantos : 0;
  }
  return avisos;
}

// Recibe cuántos avisos tiene una parte; devuelve su contador «⚠ N» (o '' si no hay). Naranja = atención. Se ve con el
// icono y el número (no solo color); el lector oye el texto oculto y no el símbolo.
function htmlAvisosDeSubpestana(cuantos) {
  if (!cuantos) return '';
  const texto = `${cuantos} ${cuantos === 1 ? 'pendiente' : 'pendientes'} de atención`;
  return ` <span class="aviso-subpestana"><span aria-hidden="true">${ICONO_AVISO}${cuantos}</span><span class="solo-lector">${texto}</span></span>`;
}

// Recibe la página, la subpestaña activa y los avisos de cada parte; devuelve la barra de pestañas. Solo la activa entra
// con Tab (tabindex móvil); las flechas mueven entre ellas.
function htmlSubpestanas(pagina, activa, avisos = {}) {
  const pestanas = subpestanasDeLaPagina(pagina).map((subpestana) => `
    <button type="button" role="tab" id="subpestana-${escaparHTML(subpestana.id)}" class="subpestana" data-accion="elegir-subpestana"
      data-subpestana="${escaparHTML(subpestana.id)}" data-clave-foco="subpestana-${escaparHTML(subpestana.id)}"
      aria-selected="${subpestana.id === activa}" aria-controls="${ID_PANEL_SUBPESTANA}"
      tabindex="${subpestana.id === activa ? 0 : -1}">${escaparHTML(subpestana.titulo)}${htmlAvisosDeSubpestana(avisos[subpestana.id])}</button>`).join('');
  return `<div class="subpestanas" role="tablist" aria-label="Partes de ${escaparHTML(PAGINAS[pagina].titulo)}">${pestanas}</div>`;
}

// Recibe el contenedor ya pintado: centra la pestaña activa en la barra si esta se desplaza en horizontal (en un móvil
// estrecho las últimas quedarían fuera de la pantalla). Solo toca el scrollLeft de la barra: scrollIntoView movería
// también la página en vertical y el foco que cuida pintarPagina. El navegador recorta el valor a los extremos.
function mostrarSubpestanaActiva(contenedor) {
  const barra = buscar('.subpestanas', contenedor);
  const activa = barra && buscar('[role="tab"][aria-selected="true"]', barra);
  if (!activa) return;
  const cajaBarra = barra.getBoundingClientRect();
  const cajaActiva = activa.getBoundingClientRect();
  const centroActiva = cajaActiva.left - cajaBarra.left + barra.scrollLeft + cajaActiva.width / 2;
  barra.scrollLeft = centroActiva - barra.clientWidth / 2;
}

// Recibe la subpestaña activa y el cuerpo que ha pintado la vista; devuelve el cuerpo dentro de su panel.
function htmlPanelDeSubpestana(activa, cuerpo) {
  return `<div role="tabpanel" id="${ID_PANEL_SUBPESTANA}" class="panel-subpestana" aria-labelledby="subpestana-${escaparHTML(activa)}">${cuerpo}</div>`;
}

// Recibe la pestaña pulsada: abre esa subpestaña cambiando la ruta. Pide que el foco se quede en la pestaña
// (si no, al cambiar de ruta iría al título de la página).
function elegirSubpestana(pestana) {
  const { pagina } = leerRuta();
  if (pestana.getAttribute('aria-selected') === 'true') return;
  claveFocoPendiente = pestana.dataset.claveFoco;
  location.hash = `#${pagina}/${pestana.dataset.subpestana}`;
}

// Salto a una parte de otra página (o de la misma) con el foco en un elemento concreto. Recibe la página, la subpestaña
// y la data-clave-foco del elemento. Si ya estás en esa parte, solo lleva el foco (restaurarFoco abre antes la tarjeta
// plegada que lo contiene y desplaza); si no, deja la clave en claveFocoPendiente y cambia la ruta: al pintar, pintarPagina
// la usa en lugar de llevar el foco al título.
function irASubpestana(pagina, subpestana, claveFoco) {
  const ruta = leerRuta();
  if (ruta.pagina === pagina && subpestanaActivaDeLaPagina(pagina, ruta.id) === subpestana) {
    restaurarFoco(buscar('#contenido'), { clave: claveFoco });
    return;
  }
  claveFocoPendiente = claveFoco;
  location.hash = `#${pagina}/${subpestana}`;
}

// Recibe la pestaña con el foco y la tecla. ← y → van a la de al lado (dando la vuelta), Inicio y Fin a la primera y a
// la última; la pestaña a la que se llega se abre (activación automática).
function moverEntreSubpestanas(pestana, evento) {
  if (!TECLAS_SUBPESTANAS.includes(evento.key)) return;
  evento.preventDefault();   // Inicio y Fin moverían también la página
  const pestanas = buscarTodos('[role="tab"][data-subpestana]', pestana.parentElement);
  const posicion = pestanas.indexOf(pestana);
  const destinos = {
    ArrowLeft: (posicion - 1 + pestanas.length) % pestanas.length,
    ArrowRight: (posicion + 1) % pestanas.length,
    Home: 0,
    End: pestanas.length - 1
  };
  const destino = pestanas[destinos[evento.key]];
  if (destino === pestana) return;
  destino.focus();
  destino.click();
}

registrarAcciones({ 'elegir-subpestana': elegirSubpestana });
registrarTecla('[role="tab"][data-subpestana]', moverEntreSubpestanas);
