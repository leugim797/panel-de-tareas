/* =====================================================================
   PÁGINAS: secciones, rutas, piezas comunes y pintado de la página activa.
   Cada sección (Hoy, Estudios, Proyectos, Hogar…) se registra en su propio
   fichero con registrarSeccion(); de ahí salen el menú, las rutas y el
   título de la pestaña. Ajustes no es una sección: es del núcleo.
   ===================================================================== */
// Página → { titulo, cajonAbierto }. Las secciones se añaden solas al registrarse.
const PAGINAS = {
  // No sale en el menú de páginas: se llega desde el enlace «Ajustes» de la barra de navegación (#ajustes/<grupo>)
  // Sus grupos son subpestañas (36-subpestanas.js); GRUPOS_AJUSTES viene de 06-ajustes.js, que se carga antes
  ajustes: { titulo: 'Ajustes', cajonAbierto: false, subpestanas: GRUPOS_AJUSTES.map(({ id, nombre }) => ({ id, titulo: nombre })) }
};
// Sección → lo que ha registrado ({ id, titulo, orden, cajonAbierto, vista, paraHoy, enganches })
const SECCIONES = {};

// Recibe lo que declara una sección y la registra. Es el contrato entre el núcleo y cada sección:
// - id, titulo, orden (sitio en el menú: 1 = la primera), cajonAbierto (al entrar) y vista (datos, id, subpestana) → HTML.
// - subpestanas (opcional): [{ id, titulo, cajonCerrado?, avisos? }], las partes de la página (ver 36-subpestanas.js). El núcleo pinta la barra y el
//     panel; la vista recibe la activa como tercer argumento y devuelve solo el contenido de esa. Sin ellas, todo igual.
//     cajonCerrado: true hace que el cajón se cierre al entrar en esa parte (como cajonAbierto, sin guardarse).
//     avisos(datos, hoy) → cuántas cosas piden atención en esa parte (número): el núcleo pinta «⚠ N» en su pestaña; 0 o sin avisos, nada.
// - detalle (opcional, con subpestanas): true si la página también tiene una vista de detalle en #pagina/<id>. Si el id de la
//     ruta no es una subpestaña, se pinta sin barra ni panel, la vista recibe (datos, id, null) y no se recuerda ninguna parte.
// - paraHoy (opcional), lo que la sección ofrece a la página Hoy (y al cajón, al contador y al foco):
//     resumen(datos, hoy) → HTML de su tarjeta en «Resúmenes»;
//     avisos(datos, hoy) → HTML de sus avisos arriba de Hoy ('' si no hay);
//     prepararAntesDePintar() → promesa: cambia datos antes de pintar Hoy; true si ha cambiado algo;
//     colecciones: las que necesita elementosConFecha;
//     elementosConFecha(datos) → lo suyo que va con las tareas (ver 07-tareas.js, «Elementos de las secciones»).
// - calendario (opcional), lo que envía al calendario «Panel de tareas» (ver 40-calendario.js):
//     colecciones: las que necesita eventos; eventos(datos, hoy) → [{ clave, descripcion, titulo, fecha }].
//     tituloDeTarea(tarea, datos) → su título en el calendario, o null para usar el de la tarea;
//     extrasDeTareas(datos) → Map id de tarea → campos que se añaden a su evento;
//     alTerminarEnvio(resultado, datos) → promesa: después de cada envío (con lo que devolvió el conector).
// - ajustes (opcional), lo que añade a la página Ajustes:
//     bloques: { grupo: (datos, ajustes) → HTML } que van debajo de los ajustes de ese grupo;
//     enFuentes(ajustes) → HTML que va en el formulario de Fuentes, bajo «Tu nombre en el Excel».
// - copia (opcional): convertirDesdeVersion(colecciones, version) → colecciones con lo suyo pasado de «version» a
//     «version» + 1, al importar una copia de una versión anterior o al migrar los datos guardados. El núcleo la
//     llama una vez por versión (1, 2…), así que cada sección solo convierte el paso que le toca.
// - enganches (opcional), avisos del núcleo a los que la sección responde:
//     prepararDatos(datos) → datos: antes de pintar (por ejemplo, apartar tareas que no se enseñan);
//     ocultarTarea(tarea) → true si no sale en las listas, el cajón, el contador ni el foco;
//     marcasEnResumen(tarea, datos) → textos que acompañan a la tarea en el resumen .md (datos ya preparados);
//     alQuitarTarea(tareaId): una tarea se borra o se descarta (por ejemplo, para cerrar su edición);
//     limpiarAlBorrarTarea(tareaId, cambiar) → promesa: una tarea tuya se borra; la sección quita lo que apuntaba
//       a ella usando cambiar(coleccion, documento, cambiado | null), que lo apunta para «Deshacer»;
//     alRestaurarAjustes(): «Restaurar todo» en Ajustes (por ejemplo, para olvidar un borrador);
//     sincronizar() → promesa: el botón «Sincronizar ahora» de la cabecera;
//     alPintar(contenido): la página se acaba de pintar (o repintar), con las tarjetas plegables ya preparadas y
//       antes de devolver el foco (por ejemplo, para volver a aplicar un filtro que se hace en la página).
//     alCerrarDesplegables(contenedor): se ha plegado una tarjeta o cerrado un <details>, y lo de dentro se cierra;
//       la sección olvida los desplegables de dentro que recordaba abiertos;
//     alAbrirTarjeta(tarjeta): se ha abierto una tarjeta plegable con su flecha, con todo lo de dentro cerrado (por
//       ejemplo, para que un buscador con texto vuelva a abrir los grupos con resultados).
// Avisa en la consola si ya había una sección con ese id.
function registrarSeccion({ id, titulo, orden, cajonAbierto = false, vista, subpestanas = null, detalle = false, paraHoy = {}, calendario = {}, ajustes = {},
  copia = {}, enganches = {} }) {
  if (SECCIONES[id] || PAGINAS[id]) console.error(`La sección «${id}» ya estaba registrada.`);
  SECCIONES[id] = { id, titulo, orden, cajonAbierto, vista, subpestanas, detalle, paraHoy, calendario, ajustes, copia, enganches };
  PAGINAS[id] = { titulo, cajonAbierto, subpestanas, detalle };
  registrarVista(id, vista);
}

// Devuelve las secciones registradas en el orden del menú.
function seccionesEnOrden() {
  return Object.values(SECCIONES).sort((a, b) => a.orden - b.orden);
}

/* ----- Lo que el núcleo pide a todas las secciones (en el orden del menú) ----- */

// Deja que cada sección prepare sus datos antes de pintar Hoy, una tras otra. Devuelve true si alguna cambió algo
// (entonces hay que volver a leer los datos).
async function prepararSeccionesParaHoy() {
  let cambiado = false;
  for (const seccion of seccionesEnOrden()) {
    if (seccion.paraHoy.prepararAntesDePintar && await seccion.paraHoy.prepararAntesDePintar()) cambiado = true;
  }
  return cambiado;
}

// Recibe los datos y hoy; devuelve la lista de los resúmenes que dan las secciones para Hoy (HTML).
function resumenesDeSecciones(datos, hoy) {
  return seccionesEnOrden().filter((seccion) => seccion.paraHoy.resumen).map((seccion) => seccion.paraHoy.resumen(datos, hoy));
}

// Recibe los datos y hoy; devuelve los avisos que dan las secciones para lo alto de Hoy, juntos (HTML).
function avisosDeSecciones(datos, hoy) {
  return seccionesEnOrden().filter((seccion) => seccion.paraHoy.avisos).map((seccion) => seccion.paraHoy.avisos(datos, hoy)).join('');
}

// Recibe el id de una tarea que desaparece (borrada o descartada) y se lo dice a cada sección.
function avisarSeccionesAlQuitarTarea(tareaId) {
  seccionesEnOrden().forEach((seccion) => seccion.enganches.alQuitarTarea?.(tareaId));
}

// Recibe los datos leídos y devuelve los que se pintan, después de que cada sección haga lo suyo (prepararDatos).
function prepararDatosDeSecciones(datos) {
  return seccionesEnOrden().reduce((preparados, seccion) =>
    (seccion.enganches.prepararDatos ? seccion.enganches.prepararDatos(preparados) : preparados), datos);
}

// Recibe una tarea; devuelve true si alguna sección la aparta de las listas (ocultarTarea).
function tareaOcultaPorSecciones(tarea) {
  return seccionesEnOrden().some((seccion) => seccion.enganches.ocultarTarea?.(tarea));
}

// Recibe una tarea y los datos ya preparados; devuelve las marcas que le ponen las secciones en el resumen .md.
function marcasEnResumenDeSecciones(tarea, datos) {
  return seccionesEnOrden().flatMap((seccion) => seccion.enganches.marcasEnResumen?.(tarea, datos) || []);
}

// «Sincronizar ahora» de la cabecera: cada sección que sabe sincronizar lo hace, una tras otra.
async function sincronizarSecciones() {
  for (const seccion of seccionesEnOrden()) {
    if (seccion.enganches.sincronizar) await seccion.enganches.sincronizar();
  }
}

// «Restaurar todo» en Ajustes: se lo dice a cada sección.
function avisarSeccionesAlRestaurarAjustes() {
  seccionesEnOrden().forEach((seccion) => seccion.enganches.alRestaurarAjustes?.());
}

// Recibe un grupo de Ajustes, los datos y los ajustes; devuelve los bloques que añaden las secciones a ese grupo.
function bloquesDeAjustesDeSecciones(grupo, datos, ajustes) {
  return seccionesEnOrden().filter((seccion) => seccion.ajustes.bloques?.[grupo])
    .map((seccion) => seccion.ajustes.bloques[grupo](datos, ajustes)).join('');
}

// Recibe los ajustes; devuelve lo que las secciones ponen en el formulario de Fuentes (HTML).
function htmlDeSeccionesEnFuentes(ajustes) {
  return seccionesEnOrden().filter((seccion) => seccion.ajustes.enFuentes).map((seccion) => seccion.ajustes.enFuentes(ajustes)).join('');
}

// Recibe las colecciones de una copia y la versión de la que se parte; devuelve las colecciones después de que cada
// sección convierta lo suyo de esa versión a la siguiente (copia.convertirDesdeVersion).
function convertirColeccionesDeSecciones(colecciones, version) {
  return seccionesEnOrden().reduce((convertidas, seccion) =>
    (seccion.copia.convertirDesdeVersion ? seccion.copia.convertirDesdeVersion(convertidas, version) : convertidas), colecciones);
}

// Recibe el id de una tarea tuya que se borra y la función cambiar de borrarTareaPropia; cada sección, una tras otra,
// quita lo que apuntaba a ella.
async function limpiarSeccionesAlBorrarTarea(tareaId, cambiar) {
  for (const seccion of seccionesEnOrden()) {
    if (seccion.enganches.limpiarAlBorrarTarea) await seccion.enganches.limpiarAlBorrarTarea(tareaId, cambiar);
  }
}

// Lee la dirección (#pagina/id) y devuelve { pagina, id }. Si la página no existe, va a la inicial.
function leerRuta() {
  const [pagina = PAGINA_INICIAL, id = null] = decodeURIComponent(location.hash.slice(1)).split('/');
  return PAGINAS[pagina] ? { pagina, id } : { pagina: PAGINA_INICIAL, id: null };
}

// Devuelve el HTML del aviso «Aún no hay datos» con el botón «Cargar ejemplo».
function htmlEstadoVacio() {
  return `
    <section class="tarjeta">
      <div class="vacio">
        <p>Aún no hay datos. Carga el ejemplo para ver cómo queda o importa una copia.</p>
        <button type="button" class="boton boton-primario" data-accion="cargar-ejemplo">Cargar ejemplo</button>
      </div>
    </section>`;
}

// Recibe un título, la etapa en que llega y un texto; devuelve una tarjeta vacía «Llega en la Etapa N».
// Se usa en lugar de inventar datos para lo que depende de etapas posteriores.
function htmlHueco(titulo, etapa, texto) {
  return `
    <section class="tarjeta hueco">
      <h2>${escaparHTML(titulo)}</h2>
      <p class="apagado">${escaparHTML(texto)}</p>
      <span class="etiqueta-etapa">Llega en la Etapa ${etapa}</span>
    </section>`;
}

// Devuelve el HTML del aviso de que los datos no se guardan (o '' si sí se guardan).
// Dentro de claude.ai, si falta la base compartida, avisa de que los datos quedan solo en este navegador.
function htmlAvisoDatosNoSeGuardan() {
  if (origenDatos === ORIGEN_NAVEGADOR_SIN_BASE) {
    return `
    <section class="aviso" role="alert">${ICONO_AVISO}
      <div class="aviso-contenido">
        <p><strong>No hay base de datos compartida.</strong> Los datos se guardan solo en este navegador y no se verán en tus otros dispositivos. Recarga la página; si sigue igual, descarga una copia.</p>
      </div>
    </section>`;
  }
  if (datosSeGuardan) return '';
  return `
    <section class="aviso" role="alert">${ICONO_AVISO}
      <div class="aviso-contenido">
        <p><strong>Los datos no se guardarán.</strong> Este navegador no permite guardar datos en la página (modo privado o datos de sitios bloqueados). Descarga una copia antes de cerrar.</p>
      </div>
    </section>`;
}

// Página → función que la pinta. Cada página se registra en su fichero con registrarVista().
// Cada vista recibe (datos, id, subpestana) y devuelve { cabecera, acciones?, cuerpo } en HTML (subpestana: null si no tiene).
const VISTAS = {};

// Recibe el nombre de una página y su función de vista; la registra.
function registrarVista(pagina, vista) {
  VISTAS[pagina] = vista;
}

// Recibe la página activa y marca su enlace en la barra de navegación (aria-current): las cuatro páginas y Ajustes.
function marcarPaginaEnMenu(pagina) {
  buscarTodos('.cabecera a[data-pagina]').forEach((enlace) => {
    if (enlace.dataset.pagina === pagina) enlace.setAttribute('aria-current', 'page');
    else enlace.removeAttribute('aria-current');
  });
}

// Recibe el contenido recién pintado de otra página: lleva la vista arriba del todo y el foco a su título (h1),
// sin desplazar (si el foco se pusiera antes de subir, la página saltaría). Así el lector de pantalla anuncia la
// página nueva y quien usa teclado empieza desde arriba. 'instant': sube de golpe aunque el navegador suavice el desplazamiento.
function irAlPrincipioDeLaPagina(contenido) {
  window.scrollTo({ top: 0, left: 0, behavior: 'instant' });
  const titulo = buscar('h1', contenido);
  if (!titulo) {
    contenido.focus({ preventScroll: true });
    return;
  }
  titulo.setAttribute('tabindex', '-1');  // Un título no recibe el foco si no lleva tabindex
  titulo.focus({ preventScroll: true });
}

// Tope del escalón de entrada: con muchas tarjetas, las últimas no tardan más de esto en aparecer
const MAX_ESCALONES_ENTRADA = 8;

// Recibe el contenido recién pintado, la página y si es una página distinta de la anterior. Pone la página (el CSS
// saca de ahí el color de sección --sec) y, solo al cambiar de página, la clase «entrando» que activa la animación de
// entrada: un repintado por cambio de datos no la repite. Cada tarjeta lleva su turno --n para escalonarse.
function prepararEntradaDePagina(contenido, pagina, esPaginaNueva) {
  contenido.dataset.pagina = pagina;
  contenido.classList.toggle('entrando', esPaginaNueva);
  buscarTodos('.tarjeta', contenido).forEach((tarjeta, posicion) => {
    tarjeta.style.setProperty('--n', Math.min(posicion, MAX_ESCALONES_ENTRADA));
  });
}

let rutaAnterior = null;
let paginaAnterior = null;   // Para saber si la ruta nueva solo cambia de subpestaña dentro de la misma página
let subpestanaAnterior = null;   // null si la anterior era un detalle o una página sin partes: pasar de un detalle a una parte sí lleva al título
// Si una acción hace desaparecer el botón pulsado, indica aquí (data-clave-foco) a dónde llevar el foco tras repintar
let claveFocoPendiente = null;
let focoPendienteEsperando = false;   // true si el destino estaba desactivado y se espera a que se active
// Cuántos pintados de la página se han empezado. Leer los datos es asíncrono: si un pintado viejo (por ejemplo el de
// Hoy al arrancar) termina después de uno nuevo (Estudios, porque has cambiado de página), no debe pisarlo.
let pintadosEmpezados = 0;

// Pinta la página que indica la dirección. Si se ha cambiado de página, coloca el cajón y el foco.
async function pintarPagina() {
  const esteNumero = ++pintadosEmpezados;
  const contenido = buscar('#contenido');
  const recuerdo = recordarFoco(contenido);
  const { pagina, id } = leerRuta();
  const datos = await leerDatosParaPintar();  // Sin las tareas descartadas (ver 35-borrar-y-descartar.js)
  // Los cálculos leen los ajustes de la copia en memoria: se refresca antes de pintar (por si llegó una copia importada)
  actualizarAjustesEnMemoria(documentoDeAjustes(datos.ajustes));
  const subpestana = subpestanaActivaDeLaPagina(pagina, id);   // null si la página no se divide en partes
  const vista = await VISTAS[pagina](datos, id, subpestana);
  const mostrarVacio = pagina !== 'ajustes' && !(await hayDatosGuardados());
  if (esteNumero !== pintadosEmpezados) return;   // Mientras leía, empezó otro pintado más nuevo: ese manda
  const desplazamientoAntes = window.scrollY;     // Para dejar la página donde estaba si es un repintado (ver abajo)
  contenido.innerHTML = `
    ${htmlAvisoDatosNoSeGuardan()}
    <div class="titulo-pagina"><div>${vista.cabecera}</div>${vista.acciones || ''}</div>${subpestana ? htmlSubpestanas(pagina, subpestana, contarAvisosDeSubpestanas(pagina, datos, obtenerHoy())) : ''}
    ${mostrarVacio ? htmlEstadoVacio() : ''}
    ${subpestana ? htmlPanelDeSubpestana(subpestana, vista.cuerpo) : vista.cuerpo}`;
  // Con subpestañas, la ruta es la subpestaña abierta: «#ajustes» y «#ajustes/fuentes» son lo mismo
  const ruta = `${pagina}/${subpestana ?? id}`;
  const soloCambiaSubpestana = subpestana !== null && subpestanaAnterior !== null && pagina === paginaAnterior && ruta !== rutaAnterior;
  if (subpestana) recordarSubpestana(pagina, subpestana);
  if (subpestana) mostrarSubpestanaActiva(contenido);
  prepararEntradaDePagina(contenido, pagina, ruta !== rutaAnterior);
  prepararTarjetasPlegables(contenido);
  seccionesEnOrden().forEach((seccion) => seccion.enganches.alPintar?.(contenido));
  // Los botones de leer, según haya ahora una lectura en marcha (la vista se construyó antes del último await)
  aplicarEstadoBotonesDeLectura(contenido);

  marcarPaginaEnMenu(pagina);
  document.title = `${PAGINAS[pagina].titulo} · Mi panel`;

  // Solo al cambiar de página o de subpestaña (no al repintar por un cambio de datos)
  if (ruta !== rutaAnterior) {
    // La página nueva empieza arriba, con el foco en su título, salvo que la acción que trajo aquí
    // pidiera otro sitio («Retomar», «Empezar la revisión», «Sincronizar ahora»…)
    if (claveFocoPendiente && !focoPendienteEsperando) {
      restaurarFoco(contenido, { clave: claveFocoPendiente });
    } else if (soloCambiaSubpestana) {
      // Cambiar de subpestaña no es cambiar de página: el foco se queda donde estaba y no se salta al título
      restaurarFoco(contenido, recuerdo, { desplazar: false });
    } else if (rutaAnterior !== null) {
      irAlPrincipioDeLaPagina(contenido);
    }
    claveFocoPendiente = null;   // Lo que esperaba a un botón de la página anterior ya no vale
    focoPendienteEsperando = false;
    rutaAnterior = ruta;
    paginaAnterior = pagina;
    subpestanaAnterior = subpestana;
    colocarCajonSegunPagina(pagina, subpestana);
    preseleccionarCategoria(pagina);
    return;
  }
  // Repintado en la misma página: la página se queda donde estaba (aunque al cambiar el contenido el navegador la
  // haya movido) y el foco vuelve a donde estaba, o a donde se pidió
  if (window.scrollY !== desplazamientoAntes) window.scrollTo({ top: desplazamientoAntes, left: 0, behavior: 'instant' });
  if (claveFocoPendiente) {
    // Si el destino es un botón desactivado («Revisión completa» mientras lee), la clave se guarda para el repintado
    // en que vuelva a activarse: si no, el foco se quedaba en el cuerpo de la página
    // Cuando por fin se activa, el foco vuelve sin mover la página: puede que te hayas desplazado mientras tanto
    if (restaurarFoco(contenido, { clave: claveFocoPendiente }, { desplazar: !focoPendienteEsperando })) {
      claveFocoPendiente = null;
      focoPendienteEsperando = false;
    } else {
      focoPendienteEsperando = true;
    }
  } else {
    // Sin destino pedido, el repintado es por un cambio de datos: el foco vuelve sin mover la página (I-02)
    restaurarFoco(contenido, recuerdo, { desplazar: false });
  }
}



/* ----- Gráfica de barras (Hoy, Estudios y Proyectos) ----- */

// Recibe los valores (null = aún no ha llegado: sale un guion), sus etiquetas y, opcionalmente, la posición de una
// barra que se pinta suave (la semana en curso) y el detalle (ver htmlColumnasDeGrafica); devuelve el dibujo SVG.
// El SVG se oculta a los lectores de pantalla: cada gráfica lleva al lado una tabla con los mismos datos.
function htmlGraficaBarras(valores, etiquetas, { posicionSuave = null, detalle = null } = {}) {
  const maximo = Math.max(1, ...valores.filter((valor) => valor !== null));
  const anchoColumna = GRAFICA.ancho / valores.length;
  const base = GRAFICA.margenArriba + GRAFICA.altoBarras;
  const columnas = valores.map((valor, posicion) => {
    const centro = anchoColumna * posicion + anchoColumna / 2;
    const etiqueta = `<text x="${centro}" y="${base + 22}" class="grafica-etiqueta">${escaparHTML(etiquetas[posicion])}</text>`;
    if (valor === null) {
      return `${etiqueta}<text x="${centro}" y="${base - 6}" class="grafica-valor apagado-svg">–</text>`;
    }
    const alto = (valor / maximo) * GRAFICA.altoBarras;
    const clase = posicion === posicionSuave ? 'grafica-barra suave' : 'grafica-barra';
    return `
      <rect x="${centro - GRAFICA.anchoBarra / 2}" y="${base - alto}" width="${GRAFICA.anchoBarra}" height="${alto}" rx="4" class="${clase}"></rect>
      <text x="${centro}" y="${base - alto - 6}" class="grafica-valor">${valor}</text>${etiqueta}`;
  }).join('');
  return conColumnasDeGrafica(`
    <svg class="grafica" viewBox="0 0 ${GRAFICA.ancho} ${GRAFICA.alto}" aria-hidden="true" focusable="false">
      <line x1="0" y1="${base}" x2="${GRAFICA.ancho}" y2="${base}" class="grafica-eje"></line>
      ${columnas}
    </svg>`, detalle);
}

// Recibe dos series (abajo, en sólido; arriba, en suave), sus etiquetas y, opcionalmente, el detalle (ver
// htmlColumnasDeGrafica); devuelve barras apiladas en SVG (por ejemplo, entregas hechas y pendientes por semana).
// Encima de cada barra va el total.
function htmlGraficaApilada(valoresAbajo, valoresArriba, etiquetas, { detalle = null } = {}) {
  const totales = valoresAbajo.map((valor, posicion) => valor + valoresArriba[posicion]);
  const maximo = Math.max(1, ...totales);
  const anchoColumna = GRAFICA.ancho / totales.length;
  const base = GRAFICA.margenArriba + GRAFICA.altoBarras;
  const columnas = totales.map((total, posicion) => {
    const centro = anchoColumna * posicion + anchoColumna / 2;
    const x = centro - GRAFICA.anchoBarra / 2;
    const altoAbajo = (valoresAbajo[posicion] / maximo) * GRAFICA.altoBarras;
    const altoArriba = (valoresArriba[posicion] / maximo) * GRAFICA.altoBarras;
    return `
      <rect x="${x}" y="${base - altoAbajo}" width="${GRAFICA.anchoBarra}" height="${altoAbajo}" class="grafica-barra"></rect>
      <rect x="${x}" y="${base - altoAbajo - altoArriba}" width="${GRAFICA.anchoBarra}" height="${altoArriba}" class="grafica-barra-pendiente"></rect>
      <text x="${centro}" y="${base - altoAbajo - altoArriba - 6}" class="grafica-valor">${total}</text>
      <text x="${centro}" y="${base + 22}" class="grafica-etiqueta">${escaparHTML(etiquetas[posicion])}</text>`;
  }).join('');
  return conColumnasDeGrafica(`
    <svg class="grafica" viewBox="0 0 ${GRAFICA.ancho} ${GRAFICA.alto}" aria-hidden="true" focusable="false">
      <line x1="0" y1="${base}" x2="${GRAFICA.ancho}" y2="${base}" class="grafica-eje"></line>
      ${columnas}
    </svg>`, detalle);
}

/* ----- Detalle de cada barra (M-09) -----
   Cada columna de la gráfica (todo su alto, no solo la barra: así se puede pulsar aunque mida 0) es un botón encima
   del dibujo. Pulsarla (ratón, dedo, Intro o Espacio) la elige y la sección enseña debajo qué cuenta esa barra
   (htmlDetalleDeGrafica); volver a pulsarla lo cierra. La sección guarda cuál está elegida y la pasa al pintar.
   `detalle` = { id, accion, nombreGrupo, valores, nombres, elegida, posicionInicial }:
   - id: nombre corto y único de la gráfica (para las claves del foco y el id del detalle);
   - accion: el data-accion de la sección que se llama al pulsar (con valorTrasPulsarColumna sabe qué queda elegido);
   - nombreGrupo: el nombre del grupo de columnas para el lector de pantalla;
   - valores: un texto por columna (por ejemplo, el lunes de su semana), que va en data-valor;
   - nombres: el nombre de cada columna para el lector de pantalla («Semana del 9 nov: 2 hechas, 3 pendientes»);
   - elegida: la posición de la columna elegida, o null si no hay ninguna;
   - posicionInicial: la columna a la que se llega con el tabulador si no hay ninguna elegida (por defecto, la última).
   Teclado: la gráfica es un solo paso del tabulador y las flechas se mueven entre columnas («tabindex móvil»: solo
   una columna tiene tabindex="0"; las demás, "-1", que se pueden enfocar pero el tabulador se las salta). */

// Recibe el dibujo SVG y el detalle (o null); devuelve el dibujo tal cual o, con detalle, con sus columnas encima.
function conColumnasDeGrafica(svg, detalle) {
  if (!detalle) return svg;
  return `<div class="grafica-con-columnas">${svg}${htmlColumnasDeGrafica(detalle)}</div>`;
}

// Recibe el detalle; devuelve los botones de las columnas, uno por valor.
function htmlColumnasDeGrafica({ id, accion, nombreGrupo, valores, nombres, elegida, posicionInicial = valores.length - 1 }) {
  const conTabulador = elegida ?? posicionInicial;
  const botones = valores.map((valor, posicion) => `
    <button type="button" class="grafica-columna" data-columna-grafica data-grafica="${escaparHTML(id)}" data-accion="${escaparHTML(accion)}"
      data-valor="${escaparHTML(valor)}" data-alternar data-clave-foco="${escaparHTML(claveFocoDeColumna(id, valor))}"
      aria-pressed="${posicion === elegida}" aria-controls="detalle-${escaparHTML(id)}" tabindex="${posicion === conTabulador ? 0 : -1}"
      aria-label="${escaparHTML(nombres[posicion])}"></button>`).join('');
  return `<div class="grafica-columnas" role="group" aria-label="${escaparHTML(nombreGrupo)}">${botones}</div>`;
}

// Recibe el id de la gráfica y el valor de una columna; devuelve la clave del foco de esa columna.
function claveFocoDeColumna(id, valor) {
  return `${id}-columna-${valor}`;
}

// Recibe { id, accion, valores, elegida, titulo, contenido, textoVacio, textoAnterior, textoSiguiente }; devuelve lo
// que va debajo de la gráfica: el detalle de la columna elegida (título, el contenido que pinta la sección y los botones
// «‹ anterior», «siguiente ›» y «Cerrar», de 44 px: con muchas columnas en el móvil, cada una mide menos), o, si no hay
// ninguna elegida, la línea que invita a elegir una.
function htmlDetalleDeGrafica({ id, accion, valores, elegida, titulo, contenido, textoVacio, textoAnterior, textoSiguiente }) {
  if (elegida === null) return `<p class="apagado detalle-grafica-vacio" id="detalle-${escaparHTML(id)}">${escaparHTML(textoVacio)}</p>`;
  // En la primera y la última, «anterior» o «siguiente» siguen ahí (con aria-disabled, que se puede enfocar: I-12)
  const botonIr = (posicion, texto, clave) => {
    const existe = posicion >= 0 && posicion < valores.length;
    return `<button type="button" class="boton" data-accion="${escaparHTML(accion)}" data-grafica="${escaparHTML(id)}"
      ${existe ? `data-valor="${escaparHTML(valores[posicion])}"` : 'aria-disabled="true"'} data-clave-foco="${escaparHTML(id)}-${clave}">${texto}</button>`;
  };
  return `
    <section class="detalle-grafica" id="detalle-${escaparHTML(id)}" aria-labelledby="titulo-detalle-${escaparHTML(id)}">
      <h3 id="titulo-detalle-${escaparHTML(id)}">${escaparHTML(titulo)}</h3>
      ${contenido}
      <div class="botones">
        ${botonIr(elegida - 1, `‹ ${escaparHTML(textoAnterior)}`, 'anterior')}
        ${botonIr(elegida + 1, `${escaparHTML(textoSiguiente)} ›`, 'siguiente')}
        <button type="button" class="boton" data-accion="${escaparHTML(accion)}" data-grafica="${escaparHTML(id)}" data-valor="${escaparHTML(valores[elegida])}"
          data-alternar data-clave-foco="${escaparHTML(id)}-cerrar">Cerrar</button>
      </div>
    </section>`;
}

// Recibe un botón; devuelve true si está desactivado con aria-disabled (se sigue pudiendo enfocar, pero no hace nada).
function botonDesactivado(boton) {
  return boton.getAttribute('aria-disabled') === 'true';
}

// Recibe el botón pulsado (una columna, «anterior», «siguiente» o «Cerrar») y el valor elegido hasta ahora; devuelve el
// que queda elegido (null = ninguno) y pide el foco: en la columna si se ha cerrado el detalle (el botón «Cerrar» ya no
// estará), y si no, en el mismo botón. Un botón con aria-disabled no cambia nada.
function valorTrasPulsarColumna(boton, elegido) {
  if (botonDesactivado(boton)) return elegido;
  const valor = boton.dataset.valor;
  const nuevo = 'alternar' in boton.dataset && valor === elegido ? null : valor;
  claveFocoPendiente = nuevo === null ? claveFocoDeColumna(boton.dataset.grafica, valor) : boton.dataset.claveFoco;
  return nuevo;
}

// Recibe la columna con el foco y el evento de la tecla. ← y → van a la de al lado, Inicio y Fin a la primera y a la
// última. Si hay una elegida, la elegida pasa a ser la nueva (así el detalle sigue al foco); si no, solo se mueve el foco.
function moverEntreColumnas(columna, evento) {
  const columnas = buscarTodos('[data-columna-grafica]', columna.parentElement);
  const posicion = columnas.indexOf(columna);
  const destinos = { ArrowLeft: posicion - 1, ArrowRight: posicion + 1, Home: 0, End: columnas.length - 1 };
  if (!(evento.key in destinos)) return;
  evento.preventDefault();   // Sin esto, Inicio y Fin moverían también la página
  const destino = columnas[Math.max(0, Math.min(columnas.length - 1, destinos[evento.key]))];
  if (destino === columna) return;
  columnas.forEach((otra) => { otra.tabIndex = otra === destino ? 0 : -1; });
  destino.focus();
  if (columnas.some((otra) => otra.getAttribute('aria-pressed') === 'true')) destino.click();
}

registrarTecla('[data-columna-grafica]', moverEntreColumnas);
